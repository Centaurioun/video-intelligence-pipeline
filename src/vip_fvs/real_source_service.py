"""Bounded local preparation service for an explicitly authorized source.

This module stops at the editorial hand-off.  A semantic hit is a ``MATCHED``
locator only; source-native timing is retained as a measured/refined record and
the returned bundle contains no editorial decision or edit plan.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

import gate3.authority as _gate3_authority

from ._real_source_temporal import (
    RealSourcePreparationRefusal,
    _display_presentation,
    _frame_presentation_pts,
    _locator_timebase,
    _observed_pts,
    _refuse,
    _source_pts_interval,
    _value,
)
from ._real_source_validation import (
    _candidate_from_hit,
    _enforce_synthetic_preflight_refusal,
    _measured_timebase,
    _sha,
    _validate_prepare_authorization,
    _verified_authoritative_refinement_scope,
)
from .corpus_admission import AdmissionBinding, SyntheticPreflightContext
from .local_semantic import CheckedLocalSemanticRuntime, retrieve_local_semantic
from persistent_local_index.model_space import semantic_space_id
from .real_source_probe import (DEFAULT_PROBE_TIMEOUT_SECONDS, RealSourceProbeBinding,
                                assert_source_unchanged, probe_real_source)
from .refinement_adapter import refine_retrieval_candidate
from .review_bundle import ReviewBundle, save_review_bundle
from .source_snapshot import SourceSnapshotStore, VerifiedSourceSnapshot


@dataclass(frozen=True)
class RealSourceRequest:
    source_path: Path
    query: str
    authorization: Any
    runtime: CheckedLocalSemanticRuntime
    index_root: Path
    output_root: Path
    run_dir: Path
    source_revision_id: str
    attempt_id: str
    model_root: Path | None = None
    source_snapshot_root: Path | None = None
    max_source_bytes: int | None = None
    max_store_bytes: int | None = None
    preverified_snapshot: VerifiedSourceSnapshot | None = None
    selected_stream_index: int | None = None
    top_k: int = 1
    policy_identity: str = "real-source-local-only"
    # The measured probe boundary deliberately does not resolve PATH.  Callers
    # must provide the executable identity (and may inject a runner in tests).
    probe_executable: Path = Path("/usr/bin/ffprobe")
    # `None` is reserved for the explicit local-pilot CLI opt-in. Ordinary
    # service callers retain the finite FFprobe deadline.
    probe_timeout_seconds: float | None = DEFAULT_PROBE_TIMEOUT_SECONDS
    probe_runner: Any = None
    # Optional explicit adapter seam for deterministic generated-fixture tests.
    refinement_adapter: Any = None
    # Synthetic P1 evidence is an opt-in refusal signal at this REAL boundary;
    # it is never authority to read or prepare real media.
    synthetic_preflight: SyntheticPreflightContext | None = None
    admission_bindings: tuple[AdmissionBinding, ...] | None = None


@dataclass(frozen=True)
class RealSourcePreparationResult:
    bundle: ReviewBundle
    bundle_path: Path
    probe: RealSourceProbeBinding
    snapshot: VerifiedSourceSnapshot


_COMPLETE_INDEX_DISPOSITIONS = frozenset(
    {"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"}
)


@dataclass(frozen=True)
class _RecoveryManifestPair:
    previous: Any
    current: Any


@dataclass(frozen=True)
class _RecoveryIndexConfig:
    index_root: Path
    engine: Any
    semantic_space: Any
    image_embedder: Any
    authorize_source: Any


def _validate_recovery_manifest_binding(
    index_root: Path,
    manifests: _RecoveryManifestPair,
    spec: Any,
    journal: Any,
) -> Any:
    from .multi_source_index import (
        _check_manifest_binding,
        _ValidatedRecoveryContext,
    )

    same_digest = journal.previous_manifest_digest == journal.current_manifest_digest
    recovery_context = _ValidatedRecoveryContext(
        index_root=Path(index_root),
        previous_manifest=manifests.previous,
        current_manifest=manifests.current,
        generation_id=spec.generation_id,
        space_id=spec.space_id,
        allow_unbound_initial_generation=same_digest or not manifests.previous.entries,
    )
    _check_manifest_binding(
        index_root,
        manifests.previous,
        spec.generation_id,
        spec.space_id,
        recovery_context=recovery_context,
    )
    return recovery_context


def _validate_single_entry_index_result(
    result: Any,
    expected_manifest_digest: str,
    spec: Any,
) -> Any:
    expected_identity = (
        expected_manifest_digest,
        spec.generation_id,
        spec.space_id,
    )
    actual_identity = (
        result.manifest_digest,
        result.generation_id,
        result.space_id,
    )
    if actual_identity != expected_identity:
        raise ValueError("ENGINE_RESULT_IDENTITY_MISMATCH")
    if len(result.results) != 1:
        raise ValueError("ENGINE_RESULT_CARDINALITY_MISMATCH")
    item = result.results[0]
    if item.error is not None or item.disposition not in _COMPLETE_INDEX_DISPOSITIONS:
        raise ValueError("SOURCE_INDEX_NOT_COMPLETE")
    return item


def _index_single_recovery_entry(
    entry: Any,
    config: _RecoveryIndexConfig,
    spec: Any,
    recovery_context: Any,
) -> Any:
    import json

    from .multi_source_index import index_multi_source_manifest
    from .source_adapter import MultiSourceManifest

    # Delegate each indexed entry through the same accepted one-entry manifest
    # operation used by C03. It performs writer-tail reconciliation itself.
    body = {
        "locator": str(entry.source_path),
        "revision_id": entry.revision_id,
        "source_sha256": entry.source_sha256,
    }
    digest = hashlib.sha256(
        json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    one = MultiSourceManifest((entry,), digest)
    result = index_multi_source_manifest(
        one,
        index_root=Path(config.index_root),
        engine=config.engine,
        semantic_space=config.semantic_space,
        image_embedder=config.image_embedder,
        authorize_source=config.authorize_source,
        _defer_manifest_binding=True,
        _recovery_context=recovery_context,
    )
    return _validate_single_entry_index_result(result, one.manifest_digest, spec)


def _build_recovery_index_entry_callback(
    config: _RecoveryIndexConfig,
    spec: Any,
    recovery_context: Any,
) -> Any:
    def _index_entry(entry: Any) -> Any:
        return _index_single_recovery_entry(entry, config, spec, recovery_context)

    return _index_entry


def resume_multi_source_reconciliation(
    journal_path: str | Path,
    previous_manifest: Any,
    current_manifest: Any,
    *,
    index_root: Path,
    engine: Any,
    semantic_space: Any,
    image_embedder: Any,
    authorize_source: Any,
    synthetic_attestations: Sequence[Mapping[str, Any]] | None = None,
    synthetic_authorizations: Sequence[Mapping[str, Any]] | None = None,
) -> Any:
    """Resume a manifest pair through the existing SQLite-authoritative writer APIs.

    The journal validates its manifest/generation/space binding before this
    function invokes the established multi-source index and exact-removal path.
    Those writers retain responsibility for reconciling uncommitted vector tails.
    """
    from .multi_source_recovery import start_or_resume

    spec = engine.build_generation_spec(semantic_space)
    journal = start_or_resume(
        journal_path,
        previous_manifest,
        current_manifest,
        generation_id=spec.generation_id,
        space_id=spec.space_id,
        synthetic_attestations=synthetic_attestations,
        synthetic_authorizations=synthetic_authorizations,
        authorize_source=authorize_source,
        preflight_output_root=Path(index_root),
    )
    manifests = _RecoveryManifestPair(
        previous=previous_manifest,
        current=current_manifest,
    )
    recovery_context = _validate_recovery_manifest_binding(
        index_root, manifests, spec, journal,
    )
    config = _RecoveryIndexConfig(
        index_root=index_root,
        engine=engine,
        semantic_space=semantic_space,
        image_embedder=image_embedder,
        authorize_source=authorize_source,
    )
    index_entry = _build_recovery_index_entry_callback(config, spec, recovery_context)

    from persistent_local_index.indexer import remove_source_location

    journal.run(
        index_entry,
        lambda locator: remove_source_location(Path(index_root), spec, Path(locator)),
    )
    if all(item.state == "COMPLETE" for item in journal.operations):
        from .multi_source_index import _bind_completed_manifest

        _bind_completed_manifest(
            current_manifest, index_root, spec.generation_id, spec.space_id,
        )
    return journal


def _source_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _refinement_id_filename(value: Any) -> str:
    """Return ``value`` only when it is safe as a single artifact filename.

    ``refinement_id`` becomes a path component when the authoritative record is
    persisted, so an unvalidated value could write outside ``output_root`` before
    the bundle is ever validated.  Accepted form is one bare filename segment of
    ASCII letters, digits, dot, underscore and hyphen, which excludes separators,
    traversal, leading dots and empty names.  No sanitization is performed: an
    unsafe identifier refuses rather than being rewritten.
    """
    if type(value) is not str or not value:
        raise _refuse("AUTHORITATIVE_REFINEMENT_ID_UNSAFE")
    if len(value) > 128 or value.startswith(".") or ".." in value:
        raise _refuse("AUTHORITATIVE_REFINEMENT_ID_UNSAFE")
    if re.fullmatch(r"[A-Za-z0-9._-]+", value) is None:
        raise _refuse("AUTHORITATIVE_REFINEMENT_ID_UNSAFE")
    return value


def _canonical_refinement_bytes(record: Mapping[str, Any]) -> bytes:
    """Serialize the authoritative record before anything is written.

    Uses Gate-3's canonical JSON so the persisted bytes keep exactly the
    serialization the evidence digest is computed over.  A record carrying a
    value that cannot be serialized refuses with a named Root G code instead of
    escaping as a raw ``TypeError``/``ValueError`` from the JSON encoder.
    """
    try:
        return (_gate3_authority.canonical_json(record) + "\n").encode("utf-8")
    except Exception as exc:
        raise _refuse(f"AUTHORITATIVE_REFINEMENT_NOT_SERIALIZABLE:{type(exc).__name__}") from exc


def _validate_real_source_retrieval(
    retrieved: Any, runtime: CheckedLocalSemanticRuntime,
) -> tuple[Any, tuple[Any, ...]]:
    if _value(retrieved, "space_id", None) != semantic_space_id(runtime.semantic_space):
        raise _refuse("RETRIEVAL_SEMANTIC_SPACE_ID_MISMATCH")
    generation_id = _value(retrieved, "generation_id", None)
    if not isinstance(generation_id, str) or not generation_id.strip():
        raise _refuse("RETRIEVAL_GENERATION_ID_INVALID")
    return retrieved, tuple(retrieved.hits)


def _retrieve_real_source_hits(
    request: RealSourceRequest, probe: RealSourceProbeBinding,
) -> tuple[Any, tuple[Any, ...]]:
    request.index_root.mkdir(parents=True, exist_ok=True)
    request.output_root.mkdir(parents=True, exist_ok=True)
    try:
        retrieved = retrieve_local_semantic(
            probe, request.query, request.index_root, runtime=request.runtime,
            top_k=request.top_k, invocation_ref=f"fvs:real:{request.attempt_id}",
        )
        retrieved, hits = _validate_real_source_retrieval(retrieved, request.runtime)
    except RealSourcePreparationRefusal:
        raise
    except (OSError, ValueError, RuntimeError) as exc:
        raise _refuse(f"SEMANTIC_RETRIEVAL_FAILED:{type(exc).__name__}:{exc}") from exc
    assert_source_unchanged(probe)
    return retrieved, hits


def _require_measured_authoritative_evidence_class(authoritative_evidence_class: Any) -> str:
    if type(authoritative_evidence_class) is not str or authoritative_evidence_class != "MEASURED":
        raise _refuse("AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH")
    return authoritative_evidence_class


def prepare_real_source(request: RealSourceRequest) -> RealSourcePreparationResult:
    """Probe, retrieve, and prepare one sealed editorial-review bundle."""
    _enforce_synthetic_preflight_refusal(request)
    if request.authorization is None or isinstance(request.authorization, (str, bytes, Path)):
        raise _refuse("AUTHORIZATION_REQUIRED")
    if not isinstance(request.query, str) or not request.query.strip():
        raise _refuse("QUERY_REQUIRED")
    if not isinstance(request.runtime, CheckedLocalSemanticRuntime) or request.runtime.fake:
        raise _refuse("REAL_CHECKED_RUNTIME_REQUIRED")
    source = Path(request.source_path)
    if not source.is_file():
        raise _refuse("LOCAL_SOURCE_REQUIRED")
    _validate_prepare_authorization(request, source)
    from .pilot_authorization import (
        EMPTY_INDEX_DIGEST,
        index_digest as canonical_index_digest,
        query_digest as canonical_query_digest,
    )
    started_empty_index = _value(request.authorization, "index_digest", None) == EMPTY_INDEX_DIGEST
    if request.top_k < 1:
        raise _refuse("INVALID_TOP_K")
    if request.source_snapshot_root is None or request.max_source_bytes is None or request.max_store_bytes is None:
        raise _refuse("SOURCE_SNAPSHOT_QUOTAS_REQUIRED")
    try:
        snapshot_store = SourceSnapshotStore(
            request.source_snapshot_root,
            max_source_bytes=request.max_source_bytes,
            max_store_bytes=request.max_store_bytes,
        )
        if request.preverified_snapshot is None:
            snapshot = snapshot_store.capture(
                source,
                expected_sha256=str(_value(request.authorization, "source_sha256", "")),
                authorization_id=str(_value(request.authorization, "authorization_id", "")),
                source_revision_id=request.source_revision_id,
            )
        else:
            snapshot = request.preverified_snapshot
            snapshot_store.verify(snapshot)
            if (snapshot.source_locator != str(source)
                    or snapshot.sha256 != str(_value(request.authorization, "source_sha256", ""))
                    or snapshot.authorization_id != str(_value(request.authorization, "authorization_id", ""))
                    or snapshot.source_revision_id != request.source_revision_id):
                raise _refuse("PREVERIFIED_SNAPSHOT_AUTHORIZATION_BINDING_MISMATCH")
    except (OSError, TypeError, ValueError) as exc:
        raise _refuse(f"SOURCE_SNAPSHOT_REFUSED:{exc}") from exc
    try:
        probe = probe_real_source(
            snapshot.snapshot_path, source_locator=str(source), snapshot_evidence=snapshot.as_evidence(),
            selected_stream_index=request.selected_stream_index,
            source_revision_id=request.source_revision_id, policy_identity=request.policy_identity,
            run_dir=request.run_dir,
            executable=request.probe_executable, runner=request.probe_runner,
            timeout_seconds=request.probe_timeout_seconds,
        )
        if (probe.source_path != snapshot.snapshot_path
                or probe.source_sha256 != snapshot.sha256
                or probe.source_byte_count != snapshot.byte_count
                or probe.source_locator != str(source)
                or dict(probe.snapshot_evidence or {}) != snapshot.as_evidence()):
            raise _refuse("SOURCE_PROBE_SNAPSHOT_BINDING_MISMATCH")
        assert_source_unchanged(probe)
        retrieved, hits = _retrieve_real_source_hits(request, probe)
    except RealSourcePreparationRefusal:
        raise
    except Exception as exc:
        if isinstance(exc, AssertionError):
            raise
        raise _refuse(f"REAL_SOURCE_PREPARATION_FAILED:{type(exc).__name__}:{exc}") from exc

    if not hits:
        raise _refuse("NO_SEMANTIC_MATCH")
    candidate = _candidate_from_hit(hits[0], probe, request.attempt_id)
    # Publish only endpoints observed in the measured frame-presentation table,
    # then cross the approved Gate-3 refinement adapter.  The compact ReviewBundle
    # summary below is never itself the binding authority.
    source_pts = _source_pts_interval(hits[0], probe)
    adapter = request.refinement_adapter or refine_retrieval_candidate
    try:
        refined = adapter(
            hits[0], source_path=probe.source_path,
            source_revision_id=probe.source_revision_id,
            requested_pts=(source_pts["start"], source_pts["end"]),
            stream_index=probe.selected_stream_index,
            selected_stream_index=probe.selected_stream_index,
            attempt_id=request.attempt_id,
            stage_idempotency_key=f"real-source:{request.attempt_id}",
            tool_identity={"name": "vip_fvs.real_source_service", "version": "v3"},
            snapshot_evidence=snapshot.as_evidence(),
            probe_artifact_path=probe.canonical_probe_artifact_ref,
            probe_digest=probe.probe_digest,
        )
    except Exception as exc:
        raise _refuse(f"AUTHORITATIVE_REFINEMENT_FAILED:{type(exc).__name__}:{exc}") from exc
    authoritative = dict(getattr(refined, "measured_refinement", {}) or {})
    if not authoritative or not bool(getattr(refined, "binding_eligible", False)):
        raise _refuse("AUTHORITATIVE_REFINEMENT_NOT_BINDING_ELIGIBLE")
    authoritative_evidence_class, tb = _verified_authoritative_refinement_scope(
        authoritative, probe, source_pts
    )
    authoritative_evidence_class = _require_measured_authoritative_evidence_class(
        authoritative_evidence_class
    )
    # Complete every read, normalization and serialization this publication needs
    # BEFORE the first byte is written.  A field only dereferenced after the write
    # would leave a partial artifact on disk and escape as a raw KeyError, and a
    # value only rejected by ReviewBundle would leave a partial artifact and
    # escape as a raw ValueError.
    refinement_id = _refinement_id_filename(authoritative.get("refinement_id"))
    evidence_digest = authoritative.get("evidence_digest")
    if type(evidence_digest) is not str or not evidence_digest:
        raise _refuse("AUTHORITATIVE_REFINEMENT_EVIDENCE_DIGEST_MISSING")
    refinement_record = dict(authoritative)
    # Persist the validated plain timebase so the artifact can never carry a
    # declaration that differs from the validated/bundled one.
    refinement_record["time_base"] = dict(tb)
    refinement_record["source_probe_artifact_ref"] = probe.canonical_probe_artifact_ref
    refinement_record["source_probe_digest"] = probe.probe_digest
    # Final evidence rebinding.  `time_base` is evidence-bearing and was just
    # normalized, so the record that will actually be persisted must still satisfy
    # Gate-3's own evidence projection.  The producer's digest is verified, never
    # recomputed or replaced: a mismatch is a refusal.  This runs after all
    # evidence-bearing normalization and before any serialization or write, so a
    # record whose persisted projection disagrees with its declared digest can
    # never produce a publishable-but-unplannable artifact.  The source-probe
    # fields above are not part of the projection and do not affect this check.
    # The verifier canonicalizes the projection, so an unserializable projected
    # value must surface as this module's named refusal rather than escaping as a
    # raw encoder error.
    try:
        digest_check = _gate3_authority.assert_evidence_digest(
            _gate3_authority.RECORD_KIND_REFINEMENT, refinement_record,
        )
    except Exception as exc:
        raise _refuse(f"AUTHORITATIVE_REFINEMENT_NOT_SERIALIZABLE:{type(exc).__name__}") from exc
    if not isinstance(digest_check, str) or digest_check != evidence_digest:
        raise _refuse("AUTHORITATIVE_REFINEMENT_EVIDENCE_DIGEST_MISMATCH")
    refinement_bytes = _canonical_refinement_bytes(refinement_record)
    compact_refinement = {
        "refinement_id": refinement_id, "status": "MEASURED",
        "source_revision_id": probe.source_revision_id, "selected_stream_index": probe.selected_stream_index,
        "source_pts_interval": source_pts, "timebase": tb, "attempt_id": request.attempt_id,
        "evidence_class": authoritative_evidence_class,
    }
    # Re-check the owner-scoped authorization immediately before publication;
    # source/query/runtime/index scope must still be current after retrieval and
    # refinement work has completed. When prepare-real started with an empty
    # pre-build index root, index initialization during this run is expected.
    _validate_prepare_authorization(request, source, verify_index_digest=not started_empty_index)
    refinement_path = request.output_root / "refinement" / f"{refinement_id}.json"
    artifact_ref_length = len(str(refinement_path))
    if artifact_ref_length == 0 or artifact_ref_length > 256:
        raise _refuse("AUTHORITATIVE_REFINEMENT_ARTIFACT_REF_TOO_LONG")
    refinement_path.parent.mkdir(parents=True, exist_ok=True)
    if refinement_path.exists() and refinement_path.read_bytes() != refinement_bytes:
        raise _refuse("AUTHORITATIVE_REFINEMENT_ARTIFACT_CONFLICT")
    refinement_path.write_bytes(refinement_bytes)
    refinement = {
        **compact_refinement,
        "evidence_artifact_ref": str(refinement_path),
        "evidence_digest": evidence_digest,
    }
    semantic_space = request.runtime.semantic_space
    model_identity = str(getattr(semantic_space, "model_identity", "unknown"))
    retrieved_space_id = str(_value(retrieved, "space_id", ""))
    retrieved_generation_id = str(_value(retrieved, "generation_id", ""))
    resolved_index = request.index_root.expanduser().resolve(strict=False)
    manifest_candidate = (
        resolved_index / "generations" / retrieved_generation_id / "manifest.json"
        if retrieved_generation_id
        else None
    )
    bundle_index_digest = canonical_index_digest(
        request.index_root,
        generation_id=(
            retrieved_generation_id
            if manifest_candidate is not None and manifest_candidate.is_file()
            else None
        ),
    )
    payload = {
        "bundle_id": f"bundle:{request.attempt_id}", "run_id": request.attempt_id,
        "created_at": "1970-01-01T00:00:00Z", "review_status": "AWAITING_EDITORIAL_DECISION",
        "source": {"source_revision_id": probe.source_revision_id, "source_sha256": probe.source_sha256,
                   "source_byte_count": probe.source_byte_count, "selected_stream_index": probe.selected_stream_index,
                   "timebase": tb, "probe_artifact_ref": probe.probe_artifact_ref, "probe_digest": probe.probe_digest,
                   "source_locator": snapshot.source_locator, "snapshot": snapshot.as_evidence()},
        "authorization": {"discovery_policy_ref": str(_value(request.authorization, "discovery_policy_ref", request.policy_identity)),
                           "refinement_policy_ref": str(_value(request.authorization, "refinement_policy_ref", request.policy_identity)),
                           "policy_digest": str(_value(request.authorization, "policy_digest", _sha({"policy": request.policy_identity}))),
                           "scope_digest": str(_value(request.authorization, "scope_digest", _sha({"source": probe.source_sha256})))},
        "query": {"query_id": f"query:{request.attempt_id}", "text": request.query, "digest": canonical_query_digest(request.query)},
        "generation": {"attempt_id": request.attempt_id, "generation_id": retrieved_generation_id,
                        "semantic_space_id": retrieved_space_id,
                        "model_identity": model_identity, "model_revision": str(getattr(semantic_space, "frozen_revision", retrieved_generation_id)),
                        "weights_digest": str(getattr(semantic_space, "weights_sha256", "0" * 64)),
                        "processor_digest": str(getattr(semantic_space, "processor_digest", "0" * 64)),
                        "index_ref": str(request.index_root), "index_digest": bundle_index_digest,
                        "input_digest": probe.source_sha256},
        "candidate": candidate, "refinement": refinement,
        "presentation": _display_presentation(source_pts, tb),
        "dependency_digest": "0" * 64, "decision": None,
    }
    bundle = ReviewBundle.create(payload, run_id=request.attempt_id, bundle_id=payload["bundle_id"], created_at=payload["created_at"])
    path = save_review_bundle(bundle, request.output_root / "review-bundle.json")
    return RealSourcePreparationResult(bundle=bundle, bundle_path=path, probe=probe, snapshot=snapshot)


__all__ = ["RealSourcePreparationRefusal", "RealSourceRequest", "RealSourcePreparationResult", "prepare_real_source"]
