"""Synthetic-only pilot retrieval over an already-authenticated snapshot."""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from typing import Callable

from pathlib import Path

from persistent_local_index.video_persistence import (
    AdmissionTrustExpectation,
    AdmittedVideoRevisionSnapshot,
    read_admitted_video_revision,
    video_revision_paths,
)

from .local_semantic import CheckedSyntheticEG2Runtime
from .pilot_authority import PilotAuthority, PilotBudgetSnapshot, PilotRunBudget
from .pilot_runtime import PilotRuntime
from .video_retrieval import (
    VideoWindowSearchHit,
    _require_compatible_snapshot,
    _score_video_window_snapshot,
)


@dataclass(frozen=True)
class PilotRetrievalResult:
    run_id: str
    query_sha256: str
    generation_id: str
    revision_id: str
    video_space_id: str
    profile_fingerprint: str
    authority_sha256: str
    hits: tuple[VideoWindowSearchHit, ...]
    budget: PilotBudgetSnapshot
    execution_budget: PilotRunBudget = field(repr=False, compare=False)


class AuthenticatedPilotVideoSnapshot:
    """Opaque snapshot issued only after the sealed-index reader verifies it."""

    __slots__ = ("snapshot", "authority_sha256", "admission_receipt_sha256")
    _SEAL = object()

    def __init__(self, snapshot, authority_sha256, admission_receipt_sha256, *, _seal=None):
        if _seal is not self._SEAL:
            raise TypeError("AuthenticatedPilotVideoSnapshot is reader-issued")
        object.__setattr__(self, "snapshot", snapshot)
        object.__setattr__(self, "authority_sha256", authority_sha256)
        object.__setattr__(self, "admission_receipt_sha256", admission_receipt_sha256)

    def __setattr__(self, _name, _value):
        raise AttributeError("AuthenticatedPilotVideoSnapshot is immutable")


def authenticate_pilot_video_snapshot(
    index_root: str | Path,
    authority: PilotAuthority,
) -> AuthenticatedPilotVideoSnapshot:
    """Authenticate an exact synthetic test snapshot through the existing sealed-index reader.

    R228 intentionally cannot accept REAL_EG2 or provisional qualification
    admission as a real-pilot index capability.
    """
    if type(authority) is not PilotAuthority:
        raise ValueError("PILOT_RETRIEVAL_VERIFIED_AUTHORITY_REQUIRED")
    index = authority.index
    try:
        generation = index["video_window_generation_id"]
        revision = index["video_window_revision_id"]
        admission_digest = index["admission_receipt_sha256"]
    except (KeyError, TypeError) as exc:
        raise ValueError("PILOT_RETRIEVAL_INDEX_COMMITMENT_MISSING") from exc
    # R228 has no pilot-specific real-index admission receipt. A qualified model
    # or ordinary REAL_EG2 admission cannot be repurposed as that capability.
    paths = video_revision_paths(Path(index_root), generation, revision)
    trust = AdmissionTrustExpectation(
        generation, revision, admission_digest,
        expected_qualification_mode="SYNTHETIC",
    )
    snapshot = read_admitted_video_revision(paths, trust)
    return AuthenticatedPilotVideoSnapshot(
        snapshot, authority.digest, admission_digest, _seal=AuthenticatedPilotVideoSnapshot._SEAL,
    )


def validate_pilot_snapshot_scope(
    authenticated_snapshot: AuthenticatedPilotVideoSnapshot,
    authority: PilotAuthority,
    video_profile: object,
    query: str,
) -> None:
    """Check exact sealed snapshot membership and representation before model construction."""
    if type(authenticated_snapshot) is not AuthenticatedPilotVideoSnapshot:
        raise ValueError("PILOT_RETRIEVAL_AUTHENTICATED_SNAPSHOT_REQUIRED")
    if type(authority) is not PilotAuthority:
        raise ValueError("PILOT_RETRIEVAL_VERIFIED_AUTHORITY_REQUIRED")
    if (type(query) is not str or not query
            or hashlib.sha256(query.encode("utf-8")).hexdigest() != authority.queries["query_sha256"]):
        raise ValueError("PILOT_RETRIEVAL_QUERY_SCOPE_MISMATCH")
    if authenticated_snapshot.authority_sha256 != authority.digest:
        raise ValueError("PILOT_RETRIEVAL_AUTHORITY_SNAPSHOT_MISMATCH")
    index_scope, corpus_scope = authority.index, authority.corpus
    if authenticated_snapshot.admission_receipt_sha256 != index_scope["admission_receipt_sha256"]:
        raise ValueError("PILOT_RETRIEVAL_ADMISSION_DIGEST_MISMATCH")
    snapshot = authenticated_snapshot.snapshot
    if type(snapshot) is not AdmittedVideoRevisionSnapshot:
        raise ValueError("PILOT_RETRIEVAL_AUTHENTICATED_SNAPSHOT_REQUIRED")
    if (snapshot.generation_id != index_scope["video_window_generation_id"]
            or snapshot.revision_id != index_scope["video_window_revision_id"]
            or snapshot.video_space_id != index_scope["video_space_id"]):
        raise ValueError("PILOT_RETRIEVAL_INDEX_SCOPE_MISMATCH")
    if (getattr(video_profile, "profile_fingerprint", None) != index_scope["video_profile_fingerprint"]
            or snapshot.runtime_identity != index_scope["video_profile_fingerprint"]):
        raise ValueError("PILOT_RETRIEVAL_RUNTIME_SCOPE_MISMATCH")
    expected_d01 = getattr(video_profile, "d01_fingerprint",
                           "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176")
    space_expected = {
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": getattr(video_profile, "model_identity", None),
        "processor_identity": getattr(video_profile, "processor_identity", None),
        "encoder_contract_id": getattr(video_profile, "encoder_contract_id", None),
        "d01_fingerprint": expected_d01,
        "dimension": getattr(video_profile, "dimension", None),
        "dtype": "<f4",
        "normalization_tolerance": getattr(video_profile, "normalization_tolerance", None),
    }
    policy_expected = {
        "window_construction_id": getattr(video_profile, "window_construction_id", None),
        "sampling_policy_id": getattr(video_profile, "sampling_policy_id", None),
        "sampling_policy_version": getattr(video_profile, "sampling_policy_version", None),
        "preprocessing_id": getattr(video_profile, "preprocessing_id", None),
        "stream_selection_policy_id": getattr(video_profile, "stream_selection_policy_id", None),
        "source_time_policy_id": getattr(video_profile, "source_time_policy_id", None),
    }
    if any(snapshot.space.get(key) != value for key, value in space_expected.items()):
        raise ValueError("PILOT_RETRIEVAL_RUNTIME_SCOPE_MISMATCH")
    if any(snapshot.policy.get(key) != value for key, value in policy_expected.items()):
        raise ValueError("PILOT_RETRIEVAL_RUNTIME_SCOPE_MISMATCH")
    if not snapshot.records:
        raise ValueError("PILOT_RETRIEVAL_CORPUS_SCOPE_MISMATCH")
    row_sources = tuple(record.metadata.get("source_sha256") for record in snapshot.records)
    row_windows = tuple(record.metadata.get("window_fingerprint") for record in snapshot.records)
    if (set(row_sources) != set(corpus_scope["source_sha256s"])
            or row_windows != index_scope["window_fingerprints"]
            or len(row_windows) != len(set(row_windows))):
        raise ValueError("PILOT_RETRIEVAL_CORPUS_SCOPE_MISMATCH")
    asset_ids = tuple(
        (record.metadata.get("source_sha256"), binding.source_revision_id)
        for record in snapshot.records for binding in record.occurrence_bindings
    )
    if any(type(source) is not str or type(revision) is not str or not revision
           for source, revision in asset_ids) or not asset_ids:
        raise ValueError("PILOT_RETRIEVAL_ASSET_IDENTITY_MISSING")
    try:
        authority.run_budget.bind_assets(asset_ids)
    except ValueError as exc:
        raise ValueError(str(exc)) from exc


def _retrieve_pilot_video_windows(
    authenticated_snapshot: AuthenticatedPilotVideoSnapshot,
    runtime: CheckedSyntheticEG2Runtime | PilotRuntime,
    query: str,
    authority: PilotAuthority,
    *,
    authority_revalidator: Callable[[PilotAuthority], PilotAuthority],
    top_k: int = 10,
) -> PilotRetrievalResult:
    """Revalidate, scope-check and score one authority-bound captured snapshot.

    All authority, runtime, index and corpus checks precede query encoding. The
    captured snapshot comes only from ``authenticate_pilot_video_snapshot``;
    this function performs no persistence reads or writes.
    """
    if type(authenticated_snapshot) is not AuthenticatedPilotVideoSnapshot:
        raise ValueError("PILOT_RETRIEVAL_AUTHENTICATED_SNAPSHOT_REQUIRED")
    if type(authority) is not PilotAuthority:
        raise ValueError("PILOT_RETRIEVAL_VERIFIED_AUTHORITY_REQUIRED")
    if not callable(authority_revalidator):
        raise ValueError("PILOT_RETRIEVAL_AUTHORITY_REVALIDATOR_REQUIRED")
    try:
        current_authority = authority_revalidator(authority)
    except Exception as exc:
        if type(authority.run_budget) is PilotRunBudget:
            authority.run_budget.terminate("AUTHORITY_REVALIDATION_FAILED")
        raise ValueError("PILOT_RETRIEVAL_AUTHORITY_NO_LONGER_VALID") from exc
    if (type(current_authority) is not PilotAuthority
            or current_authority.digest != authority.digest
            or current_authority.authority_id != authority.authority_id
            or current_authority.run_budget is not authority.run_budget):
        authority.run_budget.terminate("AUTHORITY_CHANGED")
        raise ValueError("PILOT_RETRIEVAL_AUTHORITY_CHANGED")
    if type(runtime) is CheckedSyntheticEG2Runtime:
        video_runtime = runtime
    elif type(runtime) is PilotRuntime:
        if runtime.authority_sha256 != authority.digest:
            raise ValueError("PILOT_RETRIEVAL_RUNTIME_AUTHORITY_MISMATCH")
        if runtime.run_budget is not authority.run_budget:
            raise ValueError("PILOT_RETRIEVAL_RUNTIME_BUDGET_MISMATCH")
        video_runtime = runtime.video_runtime
        from .pilot_runtime import VerifiedPilotPreconstruction, pilot_preconstruction_snapshot_digest
        if (type(runtime.preconstruction_result) is not VerifiedPilotPreconstruction
                or runtime.preconstruction_result.authority_sha256 != authority.digest
                or runtime.preconstruction_result.snapshot_sha256
                != pilot_preconstruction_snapshot_digest(authenticated_snapshot.snapshot)):
            raise ValueError("PILOT_RETRIEVAL_STARTUP_SNAPSHOT_MISMATCH")
    else:
        raise ValueError("PILOT_RETRIEVAL_SYNTHETIC_RUNTIME_REQUIRED")
    try:
        query_scope = authority.queries["query_sha256"]
        index_scope = authority.index
        run_id = authority.authority_id
    except (AttributeError, KeyError, TypeError) as exc:
        raise ValueError("PILOT_RETRIEVAL_VERIFIED_AUTHORITY_REQUIRED") from exc
    profile = getattr(video_runtime, "profile", None)
    embed_texts = getattr(video_runtime, "embed_texts", None)
    if profile is None or not callable(embed_texts):
        raise ValueError("PILOT_RETRIEVAL_RUNTIME_SCOPE_MISMATCH")
    validate_pilot_snapshot_scope(authenticated_snapshot, authority, profile, query)
    snapshot = authenticated_snapshot.snapshot
    if type(snapshot) is not AdmittedVideoRevisionSnapshot:
        raise ValueError("PILOT_RETRIEVAL_AUTHENTICATED_SNAPSHOT_REQUIRED")
    if type(query) is not str or not query:
        raise ValueError("PILOT_RETRIEVAL_QUERY_INVALID")
    query_digest = hashlib.sha256(query.encode("utf-8")).hexdigest()
    if query_digest != query_scope:
        raise ValueError("PILOT_RETRIEVAL_QUERY_SCOPE_MISMATCH")
    if (snapshot.generation_id != index_scope["video_window_generation_id"]
            or snapshot.revision_id != index_scope["video_window_revision_id"]
            or snapshot.video_space_id != index_scope["video_space_id"]):
        raise ValueError("PILOT_RETRIEVAL_INDEX_SCOPE_MISMATCH")
    _require_compatible_snapshot(
        snapshot, index_scope["video_window_generation_id"], index_scope["video_window_revision_id"], video_runtime,
    )
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")

    budget = authority.run_budget
    if type(budget) is not PilotRunBudget:
        raise ValueError("PILOT_RETRIEVAL_RUN_BUDGET_REQUIRED")
    try:
        budget.reserve_query(query_digest)
    except ValueError as exc:
        raise ValueError(str(exc)) from exc
    try:
        query_batch = embed_texts((query,))
        budget.check_runtime("after-query-encoding")
        hits = _score_video_window_snapshot(snapshot, query_batch[0], profile, top_k)
        budget.check_runtime("after-ranking")
    except BaseException:
        budget.abort_query()
        raise
    budget.finish_query()
    return PilotRetrievalResult(
        run_id=run_id,
        query_sha256=query_digest,
        generation_id=snapshot.generation_id,
        revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id,
        profile_fingerprint=profile.profile_fingerprint,
        authority_sha256=authority.digest,
        hits=hits,
        budget=budget.snapshot(),
        execution_budget=budget,
    )


def retrieve_pilot_video_windows(
    authenticated_snapshot: AuthenticatedPilotVideoSnapshot,
    runtime: CheckedSyntheticEG2Runtime | PilotRuntime,
    query: str,
    authority: PilotAuthority,
    *,
    authority_revalidator: Callable[[PilotAuthority], PilotAuthority],
    top_k: int = 10,
) -> PilotRetrievalResult:
    """Record pre-reservation refusals and preserve the run-scoped accounting."""
    budget = getattr(authority, "run_budget", None)
    before = budget.snapshot().refusal_count if type(budget) is PilotRunBudget else None
    try:
        return _retrieve_pilot_video_windows(
            authenticated_snapshot, runtime, query, authority,
            authority_revalidator=authority_revalidator, top_k=top_k,
        )
    except Exception as exc:
        if type(budget) is PilotRunBudget and budget.snapshot().refusal_count == before:
            reason = exc.args[0] if exc.args and type(exc.args[0]) is str else "RETRIEVAL_FAILED"
            budget.record_refusal(reason)
        raise


__all__ = ["AuthenticatedPilotVideoSnapshot", "PilotRetrievalResult",
           "authenticate_pilot_video_snapshot", "retrieve_pilot_video_windows",
           "validate_pilot_snapshot_scope"]
