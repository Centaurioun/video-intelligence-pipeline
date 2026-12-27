"""Synthetic-only pilot retrieval over an already-authenticated snapshot."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import json
import math
import re
from typing import Callable, Mapping

from pathlib import Path

from persistent_local_index.video_persistence import (
    ActualPilotAdmissionTrustExpectation,
    AdmissionTrustExpectation,
    AdmittedVideoRevisionHandle,
    AdmittedVideoRevisionSnapshot,
    _ADMITTED_VIDEO_HANDLE_SEAL,
    open_actual_pilot_video_revision_handle,
    open_admitted_video_revision_handle,
    open_personal_local_video_revision_handle,
    read_admitted_video_revision,
    read_actual_pilot_video_revision,
    video_revision_paths,
)

_DEFAULT_READ_ADMITTED_VIDEO_REVISION = read_admitted_video_revision
_DEFAULT_READ_ACTUAL_PILOT_VIDEO_REVISION = read_actual_pilot_video_revision


def _is_admitted_video_source(snapshot: object) -> bool:
    if type(snapshot) is AdmittedVideoRevisionSnapshot:
        return True
    return (
        type(snapshot) is AdmittedVideoRevisionHandle
        and snapshot._seal is _ADMITTED_VIDEO_HANDLE_SEAL
        and not snapshot.is_closed
    )


def _snapshot_window_count(snapshot: object) -> int:
    if isinstance(snapshot, AdmittedVideoRevisionHandle):
        return snapshot.window_count
    return len(snapshot.records)


def _snapshot_window_fingerprints(snapshot: object) -> tuple[str, ...]:
    if isinstance(snapshot, AdmittedVideoRevisionHandle):
        return snapshot.window_fingerprints()
    return tuple(record.metadata.get("window_fingerprint") for record in snapshot.records)


def _snapshot_source_sha256s(snapshot: object) -> set[str]:
    if isinstance(snapshot, AdmittedVideoRevisionHandle):
        return set(snapshot.source_sha256s())
    return {record.metadata.get("source_sha256") for record in snapshot.records}


def _snapshot_asset_ids(snapshot: object) -> tuple[tuple[str, str], ...]:
    if isinstance(snapshot, AdmittedVideoRevisionHandle):
        return snapshot.source_occurrence_asset_ids()
    return tuple(
        (record.metadata.get("source_sha256"), binding.source_revision_id)
        for record in snapshot.records for binding in record.occurrence_bindings
    )

from .local_semantic import CheckedSyntheticEG2Runtime
from .pilot_authority import (
    PilotAuthority, PilotBudgetSnapshot, PilotRetrievalAuthority, PilotRunBudget,
)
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

    def close(self) -> None:
        close_fn = getattr(self.snapshot, "close", None)
        if callable(close_fn):
            close_fn()

    def __enter__(self) -> "AuthenticatedPilotVideoSnapshot":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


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
    if read_admitted_video_revision is _DEFAULT_READ_ADMITTED_VIDEO_REVISION:
        snapshot = open_admitted_video_revision_handle(paths, trust)
    else:
        snapshot = read_admitted_video_revision(paths, trust)
    return AuthenticatedPilotVideoSnapshot(
        snapshot, authority.digest, admission_digest, _seal=AuthenticatedPilotVideoSnapshot._SEAL,
    )


def authenticate_actual_pilot_video_snapshot(
    index_root: str | Path,
    authority: PilotRetrievalAuthority,
    admission_trust: ActualPilotAdmissionTrustExpectation,
) -> AuthenticatedPilotVideoSnapshot:
    """Read only the exact pilot-admitted REAL_EG2 index named by RETRIEVAL."""
    from .pilot_authority import _VERIFIED_AUTHORITY_SEAL

    if (type(authority) is not PilotRetrievalAuthority or authority._seal is not _VERIFIED_AUTHORITY_SEAL
            or authority.test_only
            or type(admission_trust) is not ActualPilotAdmissionTrustExpectation):
        raise ValueError("ACTUAL_PILOT_VERIFIED_RETRIEVAL_AUTHORITY_REQUIRED")
    payload = authority.payload
    try:
        sealed = payload["sealed_index"]
        inventory = payload["artifact_inventory"]
        generation_id, revision_id = sealed["generation_id"], sealed["revision_id"]
        admission_digest = payload["pilot_admission_receipt_sha256"]
    except (KeyError, TypeError) as exc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_INDEX_COMMITMENT_MISSING") from exc
    if (admission_trust.video_generation_id, admission_trust.video_revision_id,
            admission_trust.admission_receipt_sha256) != (generation_id, revision_id, admission_digest):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_ADMISSION_SCOPE_MISMATCH")
    paths = video_revision_paths(Path(index_root), generation_id, revision_id)
    if read_actual_pilot_video_revision is _DEFAULT_READ_ACTUAL_PILOT_VIDEO_REVISION:
        snapshot = open_actual_pilot_video_revision_handle(paths, admission_trust)
    else:
        snapshot = read_actual_pilot_video_revision(paths, admission_trust)
    try:
        expected_admission_commitment = (
            hashlib.sha256(paths.admission_receipt.read_bytes()).hexdigest()
            if paths.admission_receipt.is_file()
            else admission_digest
        )
        expected_commitments = {
            **dict(inventory),
            "admission": expected_admission_commitment,
        }
        if (snapshot.generation_id != generation_id or snapshot.revision_id != revision_id
                or snapshot.video_space_id != sealed["space_id"]
                or dict(snapshot.artifact_commitments) != expected_commitments
                or snapshot.seal.get("immutable_manifest_sha256") != sealed["immutable_manifest_sha256"]):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_SEALED_OUTPUT_MISMATCH")
        return AuthenticatedPilotVideoSnapshot(
            snapshot, authority.digest, admission_digest, _seal=AuthenticatedPilotVideoSnapshot._SEAL,
        )
    except BaseException:
        if isinstance(snapshot, AdmittedVideoRevisionHandle):
            snapshot.close()
        raise


def authenticate_personal_local_video_snapshot(
    index_root: str | Path,
    authority: object,
    admission_trust: object,
):
    """Authenticate the explicitly pinned personal-local admitted generation."""
    from persistent_local_index.video_persistence import read_personal_local_video_revision, video_revision_paths
    from .personal_local_retrieval import (
        AuthenticatedPersonalLocalVideoSnapshot, PersonalLocalAdmissionTrustExpectation,
        PersonalLocalRetrievalAuthority, _SEAL as _PERSONAL_RETRIEVAL_SEAL,
    )

    if (type(authority) is not PersonalLocalRetrievalAuthority
            or authority._seal is not _PERSONAL_RETRIEVAL_SEAL
            or authority.mode != "PERSONAL_LOCAL"
            or type(admission_trust) is not PersonalLocalAdmissionTrustExpectation):
        raise ValueError("PERSONAL_LOCAL_RETRIEVAL_CAPABILITY_REQUIRED")
    if (authority.generation_id, authority.revision_id, authority.admission_receipt_sha256) != (
        admission_trust.video_generation_id, admission_trust.video_revision_id,
        admission_trust.admission_receipt_sha256,
    ):
        raise ValueError("PERSONAL_LOCAL_INDEX_SCOPE_MISMATCH")
    paths = video_revision_paths(Path(index_root), authority.generation_id, authority.revision_id)
    snapshot = open_personal_local_video_revision_handle(paths, admission_trust)
    try:
        if (snapshot.generation_id, snapshot.revision_id, snapshot.video_space_id, snapshot.runtime_identity) != (
            authority.generation_id, authority.revision_id, authority.video_space_id,
            authority.profile_fingerprint,
        ):
            raise ValueError("PERSONAL_LOCAL_INDEX_IDENTITY_MISMATCH")
        return AuthenticatedPersonalLocalVideoSnapshot(
            snapshot, authority.admission_receipt_sha256,
            _seal=AuthenticatedPersonalLocalVideoSnapshot._SNAPSHOT_SEAL,
        )
    except BaseException:
        snapshot.close()
        raise


def retrieve_personal_local_video_windows(
    authenticated_snapshot: object,
    text_runtime: object,
    query: str,
    authority: object,
    *,
    top_k: int = 10,
):
    """Run the shared embedding/scoring path without pilot authority or budgets."""
    import math
    import numpy as np
    from .personal_local_retrieval import (
        AuthenticatedPersonalLocalVideoSnapshot, PersonalLocalRetrievalAuthority,
        PersonalLocalRetrievalResult, _SEAL as _PERSONAL_RETRIEVAL_SEAL,
    )
    from .video_retrieval import _require_compatible_snapshot, _score_video_window_snapshot

    if (type(authenticated_snapshot) is not AuthenticatedPersonalLocalVideoSnapshot
            or type(authority) is not PersonalLocalRetrievalAuthority
            or authority._seal is not _PERSONAL_RETRIEVAL_SEAL):
        raise ValueError("PERSONAL_LOCAL_RETRIEVAL_INPUTS_REQUIRED")
    if type(query) is not str or not query.strip() or type(top_k) is not int or not 1 <= top_k <= 100:
        raise ValueError("PERSONAL_LOCAL_QUERY_INVALID")
    snapshot = authenticated_snapshot.snapshot
    if (authenticated_snapshot.admission_receipt_sha256 != authority.admission_receipt_sha256
            or (snapshot.generation_id, snapshot.revision_id, snapshot.video_space_id,
                snapshot.runtime_identity) != (authority.generation_id, authority.revision_id,
                                                authority.video_space_id, authority.profile_fingerprint)):
        raise ValueError("PERSONAL_LOCAL_INDEX_SCOPE_MISMATCH")
    runtime_identity = getattr(text_runtime.profile, "runtime_identity", None)
    profile_fingerprint = getattr(text_runtime.profile, "profile_fingerprint", None)
    if (runtime_identity != authority.runtime_identity
            or profile_fingerprint != authority.profile_fingerprint):
        raise ValueError("PERSONAL_LOCAL_RUNTIME_IDENTITY_MISMATCH")
    _require_compatible_snapshot(snapshot, authority.generation_id, authority.revision_id, text_runtime)
    batch = text_runtime.embed_texts((query,))
    if type(batch) not in (tuple, list, np.ndarray) or len(batch) != 1:
        raise ValueError("PERSONAL_LOCAL_QUERY_EMBEDDING_INVALID")
    try:
        vector = batch[0]
        if len(vector) == 0 or not all(math.isfinite(float(value)) for value in vector):
            raise ValueError("PERSONAL_LOCAL_QUERY_EMBEDDING_INVALID")
    except (TypeError, ValueError, OverflowError) as exc:
        if isinstance(exc, ValueError) and str(exc) == "PERSONAL_LOCAL_QUERY_EMBEDDING_INVALID":
            raise
        raise ValueError("PERSONAL_LOCAL_QUERY_EMBEDDING_INVALID")
    hits = _score_video_window_snapshot(snapshot, vector, text_runtime.profile, top_k)
    return PersonalLocalRetrievalResult(
        hashlib.sha256(query.encode("utf-8", "strict")).hexdigest(),
        snapshot.generation_id, snapshot.revision_id, snapshot.video_space_id,
        profile_fingerprint, hits,
    )


def retrieve_actual_pilot_video_windows(
    authenticated_snapshot: AuthenticatedPilotVideoSnapshot,
    runtime: PilotRuntime,
    query: str,
    authority: PilotRetrievalAuthority,
    *,
    top_k: int = 10,
) -> PilotRetrievalResult:
    """Revalidate authority, run the shared session, and persist final phase evidence."""
    from .pilot_execution import (
        PilotAttemptError, read_completed_build_checkpoint_identity,
        write_terminal_phase_evidence,
    )

    def terminal_evidence(outcome: str, reason_code: str | None, result: PilotRetrievalResult | None) -> None:
        from . import pilot_authority

        if (type(runtime) is not PilotRuntime or type(authority) is not PilotRetrievalAuthority
                or authority._seal is not pilot_authority._VERIFIED_AUTHORITY_SEAL
                or authority.test_only
                or runtime.run_budget is not authority.run_budget
                or authority.build_authority.run_budget is not authority.run_budget
                or type(runtime.operational_release) is not pilot_authority.VerifiedPilotOperationalRelease
                or runtime.operational_release.test_only
                or runtime.operational_release is not authority.operational_release
                or runtime.operational_release is not authority.build_authority.operational_release):
            return
        release = getattr(runtime, "operational_release", None)
        payload = getattr(release, "payload", None)
        if not isinstance(payload, Mapping):
            return
        namespace = payload.get("evidence_namespace")
        attempt_id = payload.get("attempt_id")
        if type(namespace) is not str or type(attempt_id) is not str:
            return
        try:
            _build_payload, checkpoint_digest = read_completed_build_checkpoint_identity(
                namespace, attempt_id=attempt_id,
            )
        except PilotAttemptError as exc:
            if "MISSING" in str(exc):
                return
            raise
        budget = authority.run_budget.snapshot()
        budget_record = {
            "authority_id": budget.authority_id,
            "authority_sha256": budget.authority_sha256,
            "limits": dict(budget.limits),
            "query_invocations": budget.query_invocations,
            "asset_count": budget.asset_count,
            "window_count": budget.window_count,
            "elapsed_seconds": budget.elapsed_seconds,
            "refusal_count": budget.refusal_count,
            "refusal_reasons": list(budget.refusal_reasons),
            "terminal": budget.terminal,
            "stop_reason": budget.stop_reason,
        }
        summary = None
        if result is not None:
            ranked = [{"rank": hit.rank, "window_fingerprint": hit.window_fingerprint}
                      for hit in result.hits]
            ranked_bytes = json.dumps(
                ranked, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False,
            ).encode("ascii")
            summary = {
                "retrieval_authority_sha256": result.authority_sha256,
                "query_sha256": result.query_sha256,
                "generation_id": result.generation_id,
                "revision_id": result.revision_id,
                "hit_count": len(result.hits),
                "ranked_windows_sha256": hashlib.sha256(ranked_bytes).hexdigest(),
            }
        write_terminal_phase_evidence(
            namespace, attempt_id=attempt_id, build_checkpoint_sha256=checkpoint_digest,
            outcome=outcome, reason_code=reason_code, budget_snapshot=budget_record,
            retrieval_summary=summary,
        )

    try:
        result = _retrieve_actual_pilot_video_windows(
            authenticated_snapshot, runtime, query, authority, top_k=top_k,
        )
    except BaseException as exc:
        try:
            candidate_reason = exc.args[0] if exc.args else None
            reason_code = (
                candidate_reason[:96]
                if type(candidate_reason) is str and 0 < len(candidate_reason) <= 96
                and all(char.isupper() or char.isdigit() or char in "_:-" for char in candidate_reason)
                else "RETRIEVAL_OPERATION_FAILED"
            )
            terminal_evidence("RETRIEVAL_FAILED", reason_code, None)
        except Exception as evidence_error:
            raise PilotAttemptError("TERMINAL_PHASE_EVIDENCE_WRITE_FAILED") from evidence_error
        raise
    terminal_evidence("RETRIEVAL_COMPLETED", None, result)
    return result


def _retrieve_actual_pilot_video_windows(
    authenticated_snapshot: AuthenticatedPilotVideoSnapshot,
    runtime: PilotRuntime,
    query: str,
    authority: PilotRetrievalAuthority,
    *,
    top_k: int = 10,
) -> PilotRetrievalResult:
    """Revalidate exact pinned RETRIEVAL authority and query the same live BUILD session."""
    from . import pilot_authority
    from .local_semantic import CheckedRealEG2Runtime
    from .pilot_runtime import PilotRuntime as SealedPilotRuntime, VerifiedPilotBuildPreconstruction

    if (type(authenticated_snapshot) is not AuthenticatedPilotVideoSnapshot
            or type(runtime) is not SealedPilotRuntime
            or type(authority) is not PilotRetrievalAuthority
            or authority._seal is not pilot_authority._VERIFIED_AUTHORITY_SEAL
            or authority.test_only):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_INPUTS_REQUIRED")
    try:
        current = pilot_authority.revalidate_pinned_pilot_retrieval_authority(authority)
    except Exception as exc:
        authority.run_budget.terminate("RETRIEVAL_AUTHORITY_REVALIDATION_FAILED")
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_NO_LONGER_VALID") from exc
    if (current.digest != authority.digest or current.build_authority is not authority.build_authority
            or current.run_budget is not authority.run_budget
            or current.trust_config_sha256 != authority.trust_config_sha256
            or authenticated_snapshot.authority_sha256 != authority.digest
            or authenticated_snapshot.admission_receipt_sha256
            != authority.payload.get("pilot_admission_receipt_sha256")):
        authority.run_budget.terminate("RETRIEVAL_AUTHORITY_CHANGED")
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_CHANGED")
    if (runtime.phase_build_authority is not authority.build_authority
            or runtime.run_budget is not authority.run_budget
            or type(runtime.operational_release) is not pilot_authority.VerifiedPilotOperationalRelease
            or runtime.operational_release.digest != authority.operational_release.digest
            or type(runtime.preconstruction_result) is not VerifiedPilotBuildPreconstruction
            or type(runtime.point_runtime) is not CheckedRealEG2Runtime
            or type(runtime.video_runtime) is not CheckedRealEG2Runtime
            or runtime.point_runtime.is_test_double or runtime.video_runtime.is_test_double):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_RUNTIME_SESSION_MISMATCH")
    snapshot = authenticated_snapshot.snapshot
    if (not _is_admitted_video_source(snapshot)
            or authenticated_snapshot.admission_receipt_sha256
            != authority.payload["pilot_admission_receipt_sha256"]):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHENTICATED_SNAPSHOT_REQUIRED")
    payload = authority.payload
    try:
        expected_query = payload["queries"]["query_sha256"]
        generation = payload["sealed_index"]["generation_id"]
        revision = payload["sealed_index"]["revision_id"]
        space_id = payload["sealed_index"]["space_id"]
        expected_windows = tuple(payload["planned_index"]["window_fingerprints"])
        expected_sources = {asset["source_sha256"] for asset in payload["corpus"]["assets"]}
    except (KeyError, TypeError) as exc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc
    if (type(query) is not str or not query
            or hashlib.sha256(query.encode("utf-8")).hexdigest() != expected_query
            or (snapshot.generation_id, snapshot.revision_id, snapshot.video_space_id)
            != (generation, revision, space_id)
            or _snapshot_window_fingerprints(snapshot) != expected_windows
            or _snapshot_source_sha256s(snapshot) != expected_sources):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_QUERY_OR_CORPUS_SCOPE_MISMATCH")
    video_runtime = runtime.video_runtime
    _require_compatible_snapshot(snapshot, generation, revision, video_runtime)
    if type(top_k) is not int or top_k <= 0:
        raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")
    budget = authority.run_budget
    query_digest = hashlib.sha256(query.encode("utf-8")).hexdigest()
    try:
        budget.check_runtime("before-actual-retrieval-handoff")
        from .pilot_execution import read_stage_c_telemetry
        if not isinstance(runtime.stage_c_telemetry_path, Path):
            raise ValueError("STAGE_C_TELEMETRY_PATH_MISSING")
        telemetry = read_stage_c_telemetry(runtime.stage_c_telemetry_path)
        ceilings = runtime.operational_release.payload["resource_ceilings"]
        prior_inputs = sum(telemetry[key] for key in ("image_inputs", "video_inputs", "text_inputs"))
        if (telemetry["model_loads"] != 1 or telemetry["video_inputs"] != len(expected_windows)
                or telemetry["terminal_stopped"] is not False or telemetry["is_test_double"] is not False
                or prior_inputs + 1 > ceilings["max_encoded_inputs"]
                or telemetry["resource_snapshots"][-1]["elapsed_seconds"] > ceilings["max_wall_clock_seconds"]):
            budget.terminate("ACTUAL_RETRIEVAL_RESOURCE_CEILING_EXCEEDED")
            raise ValueError("ACTUAL_RETRIEVAL_RESOURCE_CEILING_EXCEEDED")
    except Exception as exc:
        budget.terminate("ACTUAL_RETRIEVAL_HANDOFF_INVALID")
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_HANDOFF_INVALID") from exc
    budget.reserve_query(query_digest)
    try:
        query_batch = video_runtime.embed_texts((query,))
        budget.check_runtime("after-actual-query-encoding")
        telemetry = read_stage_c_telemetry(runtime.stage_c_telemetry_path)
        encoded_inputs = sum(telemetry[key] for key in ("image_inputs", "video_inputs", "text_inputs"))
        samples = telemetry["resource_snapshots"]
        ceilings = runtime.operational_release.payload["resource_ceilings"]
        if (telemetry["model_loads"] != 1 or telemetry["terminal_stopped"] is not False
                or encoded_inputs > ceilings["max_encoded_inputs"]
                or samples[-1]["elapsed_seconds"] > ceilings["max_wall_clock_seconds"]
                or max(sample["peak_rss_bytes"] for sample in samples) > ceilings["max_rss_bytes"]
                or max(sample["mps_driver_bytes"] for sample in samples) > ceilings["max_mps_driver_bytes"]
                or max(sample["temp_bytes"] for sample in samples) > ceilings["max_temp_bytes"]):
            budget.terminate("ACTUAL_RETRIEVAL_RESOURCE_CEILING_EXCEEDED")
            raise ValueError("ACTUAL_RETRIEVAL_RESOURCE_CEILING_EXCEEDED")
        hits = _score_video_window_snapshot(snapshot, query_batch[0], video_runtime.profile, top_k)
        budget.check_runtime("after-actual-ranking")
    except BaseException:
        budget.abort_query()
        raise
    budget.finish_query()
    return PilotRetrievalResult(
        run_id=authority.authority_id, query_sha256=query_digest,
        generation_id=snapshot.generation_id, revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id,
        profile_fingerprint=video_runtime.profile.profile_fingerprint,
        authority_sha256=authority.digest, hits=hits,
        budget=budget.snapshot(), execution_budget=budget,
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
    if not _is_admitted_video_source(snapshot):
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
    if _snapshot_window_count(snapshot) == 0:
        raise ValueError("PILOT_RETRIEVAL_CORPUS_SCOPE_MISMATCH")
    row_sources = _snapshot_source_sha256s(snapshot)
    row_windows = _snapshot_window_fingerprints(snapshot)
    if (row_sources != set(corpus_scope["source_sha256s"])
            or row_windows != index_scope["window_fingerprints"]
            or len(row_windows) != len(set(row_windows))):
        raise ValueError("PILOT_RETRIEVAL_CORPUS_SCOPE_MISMATCH")
    asset_ids = _snapshot_asset_ids(snapshot)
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
    if not _is_admitted_video_source(snapshot):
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


_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_HARD_MAX_OPEN_QUERY_CHARS = 1024
_MAX_OPEN_QUERY_TOP_K = 100


def _validate_open_query_text(query: object, *, max_query_chars: int) -> str:
    """Validate bounded multilingual natural-language query text and return UTF-8 SHA-256."""
    if type(query) is not str:
        raise ValueError("ACTUAL_PILOT_QUERY_INVALID")
    try:
        encoded = query.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError("ACTUAL_PILOT_QUERY_INVALID") from exc
    if not query.strip():
        raise ValueError("ACTUAL_PILOT_QUERY_INVALID")
    for ch in query:
        code_point = ord(ch)
        if code_point == 0 or code_point == 0x7F or (code_point < 0x20 and ch not in ("\t", "\n", "\r")):
            raise ValueError("ACTUAL_PILOT_QUERY_INVALID")
    if len(query) > max_query_chars or len(encoded) > max_query_chars * 4:
        raise ValueError("ACTUAL_PILOT_QUERY_TOO_LONG")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class HistoricalBuildEvidence:
    """Immutable record of historical BUILD admission/seal evidence (separate from retrieval telemetry)."""

    generation_id: str
    revision_id: str
    video_space_id: str
    admission_receipt_sha256: str
    seal_receipt_sha256: str
    immutable_manifest_sha256: str
    output_evidence_sha256: str
    build_authority_sha256: str
    historical_video_inputs: int
    artifact_commitments: Mapping[str, str]
    decision: str = "ACTUAL_PILOT_ONLY_ADMITTED"


@dataclass(frozen=True)
class StandaloneRetrievalSessionTelemetry:
    """Current standalone RETRIEVAL-session telemetry; never fabricates historical video_inputs."""

    model_loads: int
    video_inputs: int
    image_inputs: int
    text_query_inputs: int
    is_test_double: bool
    terminal_stopped: bool
    elapsed_seconds: float
    peak_rss_bytes: int
    mps_driver_bytes: int
    temp_bytes: int


def verify_historical_build_evidence(
    authenticated_snapshot: AuthenticatedPilotVideoSnapshot,
    authority: PilotRetrievalAuthority,
    *,
    historical_build_evidence: HistoricalBuildEvidence,
) -> HistoricalBuildEvidence:
    """Verify historical BUILD admission/seal/manifest/output commitments against the authenticated snapshot."""
    from . import pilot_authority

    if (
        type(authenticated_snapshot) is not AuthenticatedPilotVideoSnapshot
        or type(authority) is not PilotRetrievalAuthority
        or authority._seal is not pilot_authority._VERIFIED_AUTHORITY_SEAL
        or authority.test_only
    ):
        raise ValueError("ACTUAL_PILOT_VERIFIED_RETRIEVAL_AUTHORITY_REQUIRED")
    if type(historical_build_evidence) is not HistoricalBuildEvidence:
        raise ValueError("ACTUAL_PILOT_HISTORICAL_BUILD_EVIDENCE_REQUIRED")
    snapshot = authenticated_snapshot.snapshot
    if not _is_admitted_video_source(snapshot):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHENTICATED_SNAPSHOT_REQUIRED")
    if (
        not isinstance(snapshot.seal, Mapping)
        or not snapshot.seal
        or not isinstance(snapshot.artifact_commitments, Mapping)
        or not snapshot.artifact_commitments
        or _snapshot_window_count(snapshot) == 0
    ):
        raise ValueError("ACTUAL_PILOT_GENERATION_UNSEALED_OR_PARTIAL")
    payload = authority.payload
    try:
        sealed = payload["sealed_index"]
        inventory = payload["artifact_inventory"]
        expected_windows = tuple(payload["planned_index"]["window_fingerprints"])
        admission_digest = payload["pilot_admission_receipt_sha256"]
    except (KeyError, TypeError) as exc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc
    if (
        historical_build_evidence.decision != "ACTUAL_PILOT_ONLY_ADMITTED"
        or type(historical_build_evidence.seal_receipt_sha256) is not str
        or _HEX64.fullmatch(historical_build_evidence.seal_receipt_sha256) is None
        or type(historical_build_evidence.output_evidence_sha256) is not str
        or _HEX64.fullmatch(historical_build_evidence.output_evidence_sha256) is None
        or type(historical_build_evidence.immutable_manifest_sha256) is not str
        or _HEX64.fullmatch(historical_build_evidence.immutable_manifest_sha256) is None
        or type(historical_build_evidence.build_authority_sha256) is not str
        or _HEX64.fullmatch(historical_build_evidence.build_authority_sha256) is None
        or type(historical_build_evidence.historical_video_inputs) is not int
        or historical_build_evidence.historical_video_inputs <= 0
    ):
        raise ValueError("ACTUAL_PILOT_HISTORICAL_BUILD_EVIDENCE_MISMATCH")
    expected_inventory = dict(inventory)
    snapshot_commitments = dict(snapshot.artifact_commitments)
    if (
        historical_build_evidence.generation_id != snapshot.generation_id
        or historical_build_evidence.generation_id != sealed.get("generation_id")
        or historical_build_evidence.revision_id != snapshot.revision_id
        or historical_build_evidence.revision_id != sealed.get("revision_id")
        or historical_build_evidence.video_space_id != snapshot.video_space_id
        or historical_build_evidence.video_space_id != sealed.get("space_id")
        or historical_build_evidence.admission_receipt_sha256 != authenticated_snapshot.admission_receipt_sha256
        or historical_build_evidence.admission_receipt_sha256 != admission_digest
        or historical_build_evidence.immutable_manifest_sha256 != snapshot.seal.get("immutable_manifest_sha256")
        or historical_build_evidence.immutable_manifest_sha256 != sealed.get("immutable_manifest_sha256")
        or historical_build_evidence.build_authority_sha256 != authority.build_authority_sha256
        or dict(historical_build_evidence.artifact_commitments) != snapshot_commitments
        or {k: v for k, v in snapshot_commitments.items() if k != "admission"} != expected_inventory
        or "admission" not in snapshot_commitments
        or historical_build_evidence.historical_video_inputs != len(expected_windows)
        or _snapshot_window_count(snapshot) != len(expected_windows)
    ):
        raise ValueError("ACTUAL_PILOT_HISTORICAL_BUILD_EVIDENCE_MISMATCH")
    if (
        "seal_receipt_sha256" in snapshot.seal
        and snapshot.seal.get("seal_receipt_sha256") != historical_build_evidence.seal_receipt_sha256
    ):
        raise ValueError("ACTUAL_PILOT_HISTORICAL_BUILD_EVIDENCE_MISMATCH")
    if (
        "output_evidence_sha256" in snapshot.seal
        and snapshot.seal.get("output_evidence_sha256") != historical_build_evidence.output_evidence_sha256
    ):
        raise ValueError("ACTUAL_PILOT_HISTORICAL_BUILD_EVIDENCE_MISMATCH")
    return historical_build_evidence


def retrieve_actual_pilot_video_windows_standalone(
    authenticated_snapshot: AuthenticatedPilotVideoSnapshot,
    text_runtime: object,
    query: str,
    authority: PilotRetrievalAuthority,
    *,
    historical_build_evidence: HistoricalBuildEvidence,
    session_telemetry: StandaloneRetrievalSessionTelemetry,
    expected_runtime_identity: str | None = None,
    top_k: int = 10,
    now_utc: datetime | None = None,
) -> PilotRetrievalResult:
    """Standalone post-BUILD RETRIEVAL over an admitted generation without a live BUILD runtime.

    Explicitly separates verified historical BUILD evidence from current
    retrieval-session telemetry (model_loads == 1, video_inputs == 0,
    text_query_inputs >= 0 before encoding) and never fabricates historical
    video inputs or a live BUILD PilotRuntime.
    """
    from . import pilot_authority
    from .local_semantic import CheckedRealEG2Runtime

    if (
        type(authenticated_snapshot) is not AuthenticatedPilotVideoSnapshot
        or type(authority) is not PilotRetrievalAuthority
        or authority._seal is not pilot_authority._VERIFIED_AUTHORITY_SEAL
        or authority.test_only
        or type(authority.operational_release) is not pilot_authority.VerifiedPilotOperationalRelease
        or authority.operational_release.test_only
    ):
        raise ValueError("ACTUAL_PILOT_STANDALONE_RETRIEVAL_INPUTS_REQUIRED")
    if (
        type(text_runtime) is not CheckedRealEG2Runtime
        or getattr(text_runtime, "is_test_double", True) is not False
        or getattr(text_runtime, "fake", False) is True
    ):
        raise ValueError("ACTUAL_PILOT_FAKE_RUNTIME_REFUSED")
    if expected_runtime_identity is not None:
        current_rt_id = getattr(text_runtime.profile, "runtime_identity", None)
        if type(current_rt_id) is not str or not current_rt_id or current_rt_id != expected_runtime_identity:
            raise ValueError("ACTUAL_PILOT_RUNTIME_IDENTITY_MISMATCH")

    # Revalidate current pinned RETRIEVAL authority before every query.
    refreshed_policy = None
    assert_no_emergency_stop_fn = None
    if authority.payload.get("authority_mode") == "LOCAL_POLICY":
        from .local_policy_authority import (
            assert_no_emergency_stop,
            load_pinned_local_policy_authority,
            require_local_policy_operation,
        )
        assert_no_emergency_stop_fn = assert_no_emergency_stop
        try:
            policy_path = authority.payload.get("local_policy_path")
            policy_sha256 = authority.trust_config_sha256
            refreshed_policy = load_pinned_local_policy_authority(
                policy_path,
                policy_sha256,
                now_utc=now_utc,
            )
            require_local_policy_operation(refreshed_policy, "RETRIEVAL")
        except ValueError as exc:
            if str(exc) == "LOCAL_POLICY_EXPIRED":
                authority.run_budget.terminate("LOCAL_POLICY_EXPIRED")
                raise
            authority.run_budget.terminate("RETRIEVAL_AUTHORITY_REVALIDATION_FAILED")
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_NO_LONGER_VALID") from exc
        except Exception as exc:
            authority.run_budget.terminate("RETRIEVAL_AUTHORITY_REVALIDATION_FAILED")
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_NO_LONGER_VALID") from exc
        # Pre-query EMERGENCY_STOP check outside any generic exception remapper.
        try:
            assert_no_emergency_stop(refreshed_policy)
        except ValueError:
            authority.run_budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
            raise
        if (
            authenticated_snapshot.authority_sha256 != authority.digest
            or authenticated_snapshot.admission_receipt_sha256
            != authority.payload.get("pilot_admission_receipt_sha256")
        ):
            authority.run_budget.terminate("RETRIEVAL_AUTHORITY_CHANGED")
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_CHANGED")
    else:
        try:
            current = pilot_authority.revalidate_pinned_pilot_retrieval_authority(authority)
        except Exception as exc:
            authority.run_budget.terminate("RETRIEVAL_AUTHORITY_REVALIDATION_FAILED")
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_NO_LONGER_VALID") from exc
        if (
            current.digest != authority.digest
            or current.run_budget is not authority.run_budget
            or current.trust_config_sha256 != authority.trust_config_sha256
            or authenticated_snapshot.authority_sha256 != authority.digest
            or authenticated_snapshot.admission_receipt_sha256
            != authority.payload.get("pilot_admission_receipt_sha256")
        ):
            authority.run_budget.terminate("RETRIEVAL_AUTHORITY_CHANGED")
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_CHANGED")

    # Verify historical BUILD evidence (admission, seal, manifest, output_evidence, build_authority).
    verify_historical_build_evidence(
        authenticated_snapshot, authority, historical_build_evidence=historical_build_evidence,
    )

    snapshot = authenticated_snapshot.snapshot
    payload = authority.payload
    queries_block = payload.get("queries")
    is_open_query = (
        payload.get("authority_mode") == "LOCAL_POLICY"
        and isinstance(queries_block, Mapping)
        and queries_block.get("mode") == "OPEN_QUERY_LOCAL_POLICY"
    )
    if (
        not is_open_query
        and isinstance(queries_block, Mapping)
        and queries_block.get("mode") == "OPEN_QUERY_LOCAL_POLICY"
    ):
        raise ValueError("OPEN_QUERY_REQUIRES_LOCAL_POLICY")

    try:
        generation = payload["sealed_index"]["generation_id"]
        revision = payload["sealed_index"]["revision_id"]
        space_id = payload["sealed_index"]["space_id"]
        expected_windows = tuple(payload["planned_index"]["window_fingerprints"])
        expected_sources = {asset["source_sha256"] for asset in payload["corpus"]["assets"]}
        ceilings = authority.operational_release.payload["resource_ceilings"]
    except (KeyError, TypeError) as exc:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc

    if is_open_query:
        if (
            set(queries_block) != {"mode", "max_query_chars"}
            or type(queries_block["max_query_chars"]) is not int
            or not 1 <= queries_block["max_query_chars"] <= _HARD_MAX_OPEN_QUERY_CHARS
            or getattr(authority.run_budget, "allow_open_queries", False) is not True
            or authority.run_budget.query_sha256 is not None
        ):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
        query_digest = _validate_open_query_text(
            query, max_query_chars=queries_block["max_query_chars"],
        )
        if (
            (snapshot.generation_id, snapshot.revision_id, snapshot.video_space_id)
            != (generation, revision, space_id)
            or _snapshot_window_fingerprints(snapshot) != expected_windows
            or _snapshot_source_sha256s(snapshot) != expected_sources
        ):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_QUERY_OR_CORPUS_SCOPE_MISMATCH")
        _require_compatible_snapshot(snapshot, generation, revision, text_runtime)
        if type(top_k) is not int or not 1 <= top_k <= _MAX_OPEN_QUERY_TOP_K:
            raise ValueError("ACTUAL_PILOT_TOP_K_INVALID")
    else:
        try:
            expected_query = payload["queries"]["query_sha256"]
        except (KeyError, TypeError) as exc:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID") from exc
        if getattr(authority.run_budget, "allow_open_queries", False) is not False:
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
        if (
            type(query) is not str
            or not query
            or hashlib.sha256(query.encode("utf-8")).hexdigest() != expected_query
            or (snapshot.generation_id, snapshot.revision_id, snapshot.video_space_id)
            != (generation, revision, space_id)
            or _snapshot_window_fingerprints(snapshot) != expected_windows
            or _snapshot_source_sha256s(snapshot) != expected_sources
        ):
            raise ValueError("ACTUAL_PILOT_RETRIEVAL_QUERY_OR_CORPUS_SCOPE_MISMATCH")
        query_digest = hashlib.sha256(query.encode("utf-8")).hexdigest()
        _require_compatible_snapshot(snapshot, generation, revision, text_runtime)
        if type(top_k) is not int or top_k <= 0:
            raise ValueError("VIDEO_RETRIEVAL_TOP_K_INVALID")

    # Validate current standalone retrieval-session telemetry against resource ceilings.
    # Historical video_inputs MUST remain 0 in current retrieval telemetry.
    if type(session_telemetry) is not StandaloneRetrievalSessionTelemetry:
        raise ValueError("ACTUAL_PILOT_STANDALONE_TELEMETRY_REQUIRED")
    if (
        session_telemetry.model_loads != 1
        or ceilings.get("max_model_loads") != 1
        or session_telemetry.video_inputs != 0
        or session_telemetry.image_inputs != 0
        or type(session_telemetry.text_query_inputs) is not int
        or session_telemetry.text_query_inputs < 0
        or session_telemetry.is_test_double is not False
        or session_telemetry.terminal_stopped is not False
        or not math.isfinite(session_telemetry.elapsed_seconds)
        or session_telemetry.elapsed_seconds < 0
        or session_telemetry.text_query_inputs + 1 > ceilings["max_encoded_inputs"]
        or session_telemetry.elapsed_seconds > ceilings["max_wall_clock_seconds"]
        or session_telemetry.peak_rss_bytes > ceilings["max_rss_bytes"]
        or session_telemetry.mps_driver_bytes > ceilings["max_mps_driver_bytes"]
        or session_telemetry.temp_bytes > ceilings["max_temp_bytes"]
    ):
        authority.run_budget.terminate("ACTUAL_RETRIEVAL_RESOURCE_CEILING_EXCEEDED")
        raise ValueError("ACTUAL_PILOT_STANDALONE_RESOURCE_CEILING_EXCEEDED")

    budget = authority.run_budget
    budget.check_runtime("before-standalone-actual-retrieval")
    budget.reserve_query(query_digest)
    try:
        # Pre-encode EMERGENCY_STOP check outside any generic exception remapper.
        if refreshed_policy is not None and assert_no_emergency_stop_fn is not None:
            try:
                assert_no_emergency_stop_fn(refreshed_policy)
            except ValueError:
                budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
                raise
        query_batch = text_runtime.embed_texts((query,))
        # Post-encode EMERGENCY_STOP check outside any generic exception remapper.
        if refreshed_policy is not None and assert_no_emergency_stop_fn is not None:
            try:
                assert_no_emergency_stop_fn(refreshed_policy)
            except ValueError:
                budget.terminate("LOCAL_POLICY_EMERGENCY_STOP_ACTIVE")
                raise
        budget.check_runtime("after-standalone-actual-query-encoding")
        hits = _score_video_window_snapshot(snapshot, query_batch[0], text_runtime.profile, top_k)
        budget.check_runtime("after-standalone-actual-ranking")
    except BaseException:
        budget.abort_query()
        raise
    budget.finish_query()
    return PilotRetrievalResult(
        run_id=authority.authority_id,
        query_sha256=query_digest,
        generation_id=snapshot.generation_id,
        revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id,
        profile_fingerprint=text_runtime.profile.profile_fingerprint,
        authority_sha256=authority.digest,
        hits=hits,
        budget=budget.snapshot(),
        execution_budget=budget,
    )


__all__ = ["AuthenticatedPilotVideoSnapshot", "HistoricalBuildEvidence", "PilotRetrievalResult",
           "StandaloneRetrievalSessionTelemetry",
           "authenticate_pilot_video_snapshot", "retrieve_pilot_video_windows",
           "validate_pilot_snapshot_scope", "authenticate_actual_pilot_video_snapshot",
           "retrieve_actual_pilot_video_windows", "verify_historical_build_evidence",
           "retrieve_actual_pilot_video_windows_standalone"]
