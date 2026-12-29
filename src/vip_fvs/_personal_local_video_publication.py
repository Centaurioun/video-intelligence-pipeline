"""Verified completion publication and query-scoped Personal Local sessions."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import time
from types import MappingProxyType
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes

from ._personal_local_video_attempts import (
    _AttemptPinRef,
    _PinnedConsentContext,
    _require_reserved_attempt_state,
    _require_verified_observed_output,
    _validate_pinned_consent_context,
)
from ._personal_local_video_fs import (
    _locked_attempt_directory,
    _read_regular_file_at,
    _write_once_at,
)
from ._personal_local_video_gates import (
    PersonalLocalConstructionGate,
    PersonalLocalExecutionAccounting,
    PersonalLocalQueryEvidence,
    _PERSONAL_LOCAL_GATE_SEAL,
    _PERSONAL_LOCAL_QUERY_SEAL,
)
from ._personal_local_video_records import (
    PersonalLocalAttemptRecord,
    PersonalLocalCompletionReceipt,
    PersonalLocalConsentRecord,
    PersonalLocalContractError,
    PersonalLocalStartupConfig,
    PersonalLocalWorkloadPreview,
    _RESOURCE_OBSERVATION_METRIC_KEYS,
    _is_nonnegative_strict_int,
    _is_positive_strict_int,
    _parse_timestamp,
)

@dataclass(frozen=True)
class _CompletionPublicationRequest:
    consent_ctx: _PinnedConsentContext
    attempt_ref: _AttemptPinRef
    completion: PersonalLocalCompletionReceipt
    observed_output: Any
    paths: Any
    independently_pinned_identity: Any
    prepared_windows: Any
    execution_session: Any
    query_evidence: Any
    finished_at: str


def _require_completion_input_types(req: _CompletionPublicationRequest) -> None:
    if type(req.consent_ctx.preview) is not PersonalLocalWorkloadPreview:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_INPUT_TYPE_INVALID")
    if type(req.consent_ctx.consent) is not PersonalLocalConsentRecord:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_INPUT_TYPE_INVALID")
    if type(req.completion) is not PersonalLocalCompletionReceipt:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_INPUT_TYPE_INVALID")


def _completion_matches_preview_and_output(req: _CompletionPublicationRequest) -> bool:
    comp = req.completion
    obs = req.observed_output
    prev = req.consent_ctx.preview
    attempt_id = req.attempt_ref.attempt_id
    expected_pairs = (
        (comp.attempt_id, attempt_id),
        (obs.attempt_id, attempt_id),
        (comp.consent_sha256, req.consent_ctx.consent.sha256),
        (comp.source_identity, prev.source_identity),
        (obs.source_identity, prev.source_identity),
        (comp.source_revision_id, prev.source_revision_id),
        (obs.source_revision_id, prev.source_revision_id),
        (comp.source_sha256, prev.source_sha256),
        (obs.source_sha256, prev.source_sha256),
        (comp.workload_manifest_sha256, prev.workload_manifest_sha256),
        (obs.workload_manifest_sha256, prev.workload_manifest_sha256),
        (comp.artifact_inventory_sha256, obs.artifact_inventory_sha256),
        (comp.temporal_binding_sha256, prev.temporal_binding_sha256),
        (comp.execution_accounting["persisted_window_count"], obs.persisted_window_count),
        (comp.technical_commitments, prev.technical_commitments),
    )
    if any(actual != expected for actual, expected in expected_pairs):
        return False
    acc = comp.execution_accounting
    total_attempts = acc["build_encoding_attempts"] + acc["query_encoding_attempts"]
    return total_attempts <= prev.encoding_budget and comp.encoded_input_count <= prev.encoding_budget


def _validate_completion_resource_and_wall_limits(req: _CompletionPublicationRequest) -> None:
    prev = req.consent_ctx.preview
    ceilings = prev.resource_ceilings
    observations = req.completion.resource_observations
    if observations["classification"] == "SAMPLED":
        exceeded = any(
            observations[name] is not None and observations[name] > ceilings[f"max_{name}"]
            for name in _RESOURCE_OBSERVATION_METRIC_KEYS
        )
        if exceeded:
            raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_RESOURCE_CEILING_EXCEEDED")
    if req.completion.execution_accounting["elapsed_wall_clock_ms"] > prev.max_wall_clock_seconds * 1000:
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_EXECUTION_ACCOUNTING_INVALID")


def _validate_completion_publication_preconditions(req: _CompletionPublicationRequest) -> None:
    _require_verified_observed_output(req.observed_output)
    _require_completion_input_types(req)
    _validate_pinned_consent_context(req.consent_ctx)
    req.completion.validate_independently(expected_sha256=req.completion.sha256)
    req.consent_ctx.consent.require_preview(req.consent_ctx.preview)
    _parse_timestamp(req.finished_at, "PERSONAL_LOCAL_ATTEMPT_TERMINAL_TIME_INVALID")
    if not _completion_matches_preview_and_output(req):
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_OUTPUT_MISMATCH")
    _validate_completion_resource_and_wall_limits(req)


def _reopen_and_verify_output_unchanged(req: _CompletionPublicationRequest) -> Any:
    from .ordinary_v2_output_evidence import inspect_sealed_personal_local_output

    ctx = req.consent_ctx
    ref = req.attempt_ref
    fresh_output = inspect_sealed_personal_local_output(
        req.paths,
        independently_pinned_identity=req.independently_pinned_identity,
        prepared_windows=req.prepared_windows,
        startup=ctx.startup,
        preview=ctx.preview,
        consent=ctx.consent,
        attempt_id=ref.attempt_id,
        expected_startup_sha256=ctx.expected_startup_sha256,
        expected_preview_sha256=ctx.expected_preview_sha256,
        expected_consent_sha256=ctx.expected_consent_sha256,
        expected_attempt_sha256=ref.expected_attempt_sha256,
        output_lock_held=True,
    )
    if fresh_output._payload_sha256 != req.observed_output._payload_sha256:
        raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_CHANGED_AFTER_INSPECTION")
    return fresh_output


def _query_evidence_matches_output(
    req: _CompletionPublicationRequest,
    fresh_output: Any,
) -> bool:
    ev = req.query_evidence
    if type(ev) is not PersonalLocalQueryEvidence:
        return False
    ident = req.independently_pinned_identity
    expected_pairs = (
        (ev.attempt_id, req.attempt_ref.attempt_id),
        (ev.reservation_sha256, req.attempt_ref.expected_attempt_sha256),
        (ev.generation_id, ident.video_generation_id),
        (ev.revision_id, ident.video_revision_id),
        (ev.artifact_inventory_sha256, fresh_output.artifact_inventory_sha256),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _verify_attempt_journal_for_completion(
    directory_fd: int,
    req: _CompletionPublicationRequest,
) -> None:
    ref = req.attempt_ref
    reservation_raw = _read_regular_file_at(directory_fd, "reservation.json")
    reservation = PersonalLocalAttemptRecord.from_canonical_bytes(
        reservation_raw, expected_sha256=ref.expected_attempt_sha256,
    )
    if (
        reservation.consent_sha256 != req.consent_ctx.consent.sha256
        or reservation.preview_sha256 != req.consent_ctx.preview.sha256
    ):
        raise PersonalLocalContractError("PERSONAL_LOCAL_COMPLETION_ATTEMPT_MISMATCH")
    claim_raw = _read_regular_file_at(directory_fd, "constructor-claim.json")
    claim = json.loads(claim_raw.decode("utf-8"))
    expected_claim = {
        "schema_id": "vip.personal-local.constructor-claim.v1",
        "attempt_id": ref.attempt_id,
        "reservation_sha256": ref.expected_attempt_sha256,
    }
    if claim != expected_claim or canonical_bytes(claim) != claim_raw:
        raise PersonalLocalContractError("PERSONAL_LOCAL_CONSTRUCTOR_CLAIM_INVALID")


def _write_completion_and_succeeded_terminal(
    directory_fd: int,
    req: _CompletionPublicationRequest,
) -> None:
    req.execution_session._require_before_deadline()
    _write_once_at(
        directory_fd,
        "completion.json",
        req.completion.to_canonical_bytes(),
        duplicate_code="PERSONAL_LOCAL_COMPLETION_ALREADY_PUBLISHED",
    )
    req.execution_session._require_before_deadline()
    terminal = {
        "schema_id": "vip.personal-local.attempt-terminal.v1",
        "attempt_id": req.attempt_ref.attempt_id,
        "disposition": "SUCCEEDED",
        "reservation_sha256": req.attempt_ref.expected_attempt_sha256,
        "finished_at": req.finished_at,
        "completion_sha256": req.completion.sha256,
    }
    _write_once_at(
        directory_fd,
        "terminal.json",
        canonical_bytes(terminal),
        duplicate_code="PERSONAL_LOCAL_ATTEMPT_TERMINAL",
    )


def _publish_verified_completion_locked(
    directory_fd: int,
    req: _CompletionPublicationRequest,
) -> None:
    _require_reserved_attempt_state(req.attempt_ref, "PERSONAL_LOCAL_ATTEMPT_TERMINAL")
    fresh_output = _reopen_and_verify_output_unchanged(req)
    if type(req.execution_session) is not PersonalLocalSession:
        raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
    if not _query_evidence_matches_output(req, fresh_output):
        raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_OUTPUT_BINDING_MISMATCH")
    req.execution_session.require_publication_evidence(
        query_evidence=req.query_evidence,
        execution_accounting=req.completion.execution_accounting,
    )
    _verify_attempt_journal_for_completion(directory_fd, req)
    _write_completion_and_succeeded_terminal(directory_fd, req)


def publish_personal_local_completion(
    *,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    completion: PersonalLocalCompletionReceipt,
    observed_output: object,
    paths: object = None,
    independently_pinned_identity: object = None,
    prepared_windows: object = None,
    execution_session: object = None,
    query_evidence: object = None,
    finished_at: str,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
    expected_attempt_sha256: str,
) -> None:
    """Publish success only after the independent sealed-output verifier has reopened artifacts."""
    from persistent_local_index.storage import WriterLock

    req = _CompletionPublicationRequest(
        consent_ctx=_PinnedConsentContext(
            startup=startup,
            preview=preview,
            consent=consent,
            expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
            expected_consent_sha256=expected_consent_sha256,
        ),
        attempt_ref=_AttemptPinRef(
            startup=startup,
            attempt_id=attempt_id,
            expected_startup_sha256=expected_startup_sha256,
            expected_attempt_sha256=expected_attempt_sha256,
        ),
        completion=completion,
        observed_output=observed_output,
        paths=paths,
        independently_pinned_identity=independently_pinned_identity,
        prepared_windows=prepared_windows,
        execution_session=execution_session,
        query_evidence=query_evidence,
        finished_at=finished_at,
    )
    _validate_completion_publication_preconditions(req)
    with _locked_attempt_directory(startup, attempt_id) as directory_fd:
        with WriterLock.existing_shared(paths.lock):  # type: ignore[union-attr]
            _publish_verified_completion_locked(directory_fd, req)


@dataclass(frozen=True)
class _SessionInitSpec:
    startup: PersonalLocalStartupConfig
    preview: PersonalLocalWorkloadPreview
    consent: PersonalLocalConsentRecord
    runtime: Any
    accounting: PersonalLocalExecutionAccounting
    construction_gate: PersonalLocalConstructionGate
    expected_startup_sha256: str
    expected_preview_sha256: str
    snapshot: object
    output_revalidator: object
    verified_output: object


def _is_claimed_gate_for_accounting(
    gate: object,
    accounting: object,
) -> bool:
    # Resolve the public binding at call time for instrumented workflows.
    from . import personal_local_video as video

    if type(accounting) is not video.PersonalLocalExecutionAccounting:
        return False
    if type(gate) is not PersonalLocalConstructionGate or gate._seal is not _PERSONAL_LOCAL_GATE_SEAL:
        return False
    return gate._claimed is True and gate._accounting is accounting


def _gate_and_runtime_match_session_spec(spec: _SessionInitSpec) -> bool:
    gate = spec.construction_gate
    if not _is_claimed_gate_for_accounting(gate, spec.accounting):
        return False
    expected_digests = (
        (gate._preview.sha256, spec.preview.sha256),
        (gate._consent.sha256, spec.consent.sha256),
        (gate._startup.sha256, spec.startup.sha256),
    )
    if any(actual != expected for actual, expected in expected_digests):
        return False
    if getattr(spec.runtime.profile, "representation_kind", "VIDEO_WINDOW") != "VIDEO_WINDOW":
        return False
    expected_fp = spec.preview.technical_commitments["modality_profile"]["video_fingerprint"]
    return spec.runtime.profile.profile_fingerprint == expected_fp


def _validate_session_init_spec(spec: _SessionInitSpec) -> None:
    from .local_semantic import CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime

    if spec.verified_output is not None:
        _require_verified_observed_output(spec.verified_output)
    _validate_pinned_consent_context(
        _PinnedConsentContext(
            startup=spec.startup,
            preview=spec.preview,
            consent=spec.consent,
            expected_startup_sha256=spec.expected_startup_sha256,
            expected_preview_sha256=spec.expected_preview_sha256,
            expected_consent_sha256=spec.consent.sha256,
        )
    )
    if type(spec.runtime) not in (CheckedRealEG2Runtime, CheckedSyntheticEG2Runtime):
        raise PersonalLocalContractError("PERSONAL_LOCAL_CHECKED_RUNTIME_REQUIRED")
    if not _gate_and_runtime_match_session_spec(spec):
        raise PersonalLocalContractError("PERSONAL_LOCAL_RUNTIME_PREVIEW_MISMATCH")
    if spec.output_revalidator is not None and not callable(spec.output_revalidator):
        raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_REVALIDATOR_INVALID")


def _resolve_session_query_snapshot(bound_snapshot: object, supplied_snapshot: object) -> Any:
    if bound_snapshot is not None:
        if supplied_snapshot is not None and supplied_snapshot is not bound_snapshot:
            raise PersonalLocalContractError("PERSONAL_LOCAL_SESSION_SNAPSHOT_MISMATCH")
        return bound_snapshot
    if supplied_snapshot is None:
        raise PersonalLocalContractError("PERSONAL_LOCAL_SESSION_SNAPSHOT_REQUIRED")
    return supplied_snapshot


def _resolve_session_query_parameters(
    preview: PersonalLocalWorkloadPreview,
    query: str | None,
    top_k: int | None,
) -> tuple[str, int]:
    value = preview.query if query is None else query
    limit = preview.top_k if top_k is None else top_k
    if type(value) is not str or value != preview.query:
        raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_PREVIEW_MISMATCH")
    if not _is_positive_strict_int(limit) or limit > preview.top_k:
        raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_PREVIEW_MISMATCH")
    return value, limit


def _build_session_query_evidence_payload(
    session: PersonalLocalSession,
    query_and_counts: tuple[str, int, int],
    snapshot: Any,
) -> dict[str, Any]:
    query_text, top_k, hit_count = query_and_counts
    reservation = session._construction_gate._reservation
    return {
        "query_sha256": hashlib.sha256(query_text.encode("utf-8")).hexdigest(),
        "runtime_identity": session._runtime.profile.profile_fingerprint,
        "runtime_object_id": id(session._runtime),
        "top_k": top_k,
        "hit_count": hit_count,
        "attempt_id": reservation.attempt_id,
        "reservation_sha256": reservation.sha256,
        "generation_id": snapshot.generation_id if snapshot is not None else "",
        "revision_id": snapshot.revision_id if snapshot is not None else "",
        "artifact_inventory_sha256": getattr(session._verified_output, "artifact_inventory_sha256", ""),
    }


def _session_query_evidence_is_consistent(
    session: PersonalLocalSession,
    query_evidence: PersonalLocalQueryEvidence,
    execution_accounting: object,
) -> bool:
    if not isinstance(execution_accounting, Mapping):
        return False
    if session._verified_output is None or session._snapshot is None:
        return False
    expected_record = _build_session_query_evidence_payload(
        session,
        (session._preview.query, query_evidence.top_k, query_evidence.hit_count),
        session._snapshot,
    )
    expected_digest = hashlib.sha256(canonical_bytes(expected_record)).hexdigest()
    expected_pairs = (
        (query_evidence._payload_sha256, expected_digest),
        (query_evidence.runtime_identity, session._runtime.profile.profile_fingerprint),
        (query_evidence.runtime_object_id, id(session._runtime)),
        (session._verified_output.attempt_id, session._construction_gate._reservation.attempt_id),
        (query_evidence.artifact_inventory_sha256, session._verified_output.artifact_inventory_sha256),
        (query_evidence.generation_id, session._snapshot.generation_id),
        (query_evidence.revision_id, session._snapshot.revision_id),
    )
    return all(actual == expected for actual, expected in expected_pairs)


def _publication_accounting_matches_live_counters(
    execution_accounting: Mapping[str, Any],
    issued: Mapping[str, int] | None,
    current: Mapping[str, int],
    persisted: object,
) -> bool:
    if issued is None or dict(execution_accounting) != dict(issued) or set(execution_accounting) != set(current):
        return False
    if any(execution_accounting[k] != current[k] for k in current if k != "elapsed_wall_clock_ms"):
        return False
    elapsed = execution_accounting.get("elapsed_wall_clock_ms")
    if not _is_nonnegative_strict_int(elapsed) or elapsed > current["elapsed_wall_clock_ms"]:
        return False
    return _live_publication_counters_valid(current, persisted)


def _live_publication_counters_valid(current: Mapping[str, int], persisted: object) -> bool:
    if current["physical_constructor_entries"] != 1:
        return False
    if (current["query_encoding_attempts"], current["query_encoding_successes"]) != (1, 1):
        return False
    return current["build_encoding_successes"] == persisted


class PersonalLocalSession:
    """One-runtime BUILD/query facade over shared technical and ranking operations."""

    __slots__ = (
        "_preview", "_startup", "_runtime", "_accounting", "_deadline", "_query_issued",
        "_query_evidence", "_snapshot", "_output_revalidator", "_completion_accounting",
        "_construction_gate", "_verified_output",
    )

    def __init__(
        self,
        *,
        startup: PersonalLocalStartupConfig,
        preview: PersonalLocalWorkloadPreview,
        consent: PersonalLocalConsentRecord,
        runtime: object,
        accounting: PersonalLocalExecutionAccounting,
        construction_gate: PersonalLocalConstructionGate,
        expected_startup_sha256: str,
        expected_preview_sha256: str,
        snapshot: object = None,
        output_revalidator: object = None,
        verified_output: object = None,
    ) -> None:
        spec = _SessionInitSpec(
            startup=startup,
            preview=preview,
            consent=consent,
            runtime=runtime,
            accounting=accounting,
            construction_gate=construction_gate,
            expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256,
            snapshot=snapshot,
            output_revalidator=output_revalidator,
            verified_output=verified_output,
        )
        _validate_session_init_spec(spec)
        object.__setattr__(self, "_preview", preview)
        object.__setattr__(self, "_startup", startup)
        object.__setattr__(self, "_runtime", runtime)
        object.__setattr__(self, "_accounting", accounting)
        object.__setattr__(self, "_deadline", accounting.started_monotonic + preview.max_wall_clock_seconds)
        object.__setattr__(self, "_query_issued", False)
        object.__setattr__(self, "_query_evidence", None)
        object.__setattr__(self, "_snapshot", snapshot)
        object.__setattr__(self, "_output_revalidator", output_revalidator)
        object.__setattr__(self, "_completion_accounting", None)
        object.__setattr__(self, "_construction_gate", construction_gate)
        object.__setattr__(self, "_verified_output", verified_output)

    def __setattr__(self, name: str, value: object) -> None:
        del name, value
        raise AttributeError("Personal Local sessions are immutable")

    def encode_build_window(self, window: object) -> object:
        self._require_before_deadline()
        self._accounting.reserve_build_encoding(budget=self._preview.encoding_budget)
        self._require_before_deadline()
        batch = self._runtime.encode_video_windows((window,))
        self._require_before_deadline()
        if len(batch.receipts) != 1 or batch.vectors.shape[0] != 1:
            raise PersonalLocalContractError("PERSONAL_LOCAL_BUILD_ENCODING_RESULT_INVALID")
        self._accounting.build_success()
        return batch

    def query(
        self,
        snapshot: object = None,
        *,
        query: str | None = None,
        top_k: int | None = None,
    ) -> tuple[object, PersonalLocalQueryEvidence]:
        from .video_retrieval import search_video_window_snapshot

        if self._query_issued:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_ALREADY_EXECUTED")
        active_snapshot = _resolve_session_query_snapshot(self._snapshot, snapshot)
        value, limit = _resolve_session_query_parameters(self._preview, query, top_k)
        self._require_before_deadline()
        self._accounting.reserve_query_encoding(budget=self._preview.encoding_budget)
        self._require_before_deadline()
        result = search_video_window_snapshot(
            snapshot=active_snapshot,
            runtime=self._runtime,
            query=value,
            top_k=limit,
            revalidate=self._revalidate,
            on_query_success=self._query_success_before_deadline,
        )
        self._require_before_deadline()
        object.__setattr__(self, "_query_issued", True)
        record = _build_session_query_evidence_payload(
            self, (value, limit, len(result.hits)), active_snapshot,
        )
        evidence = PersonalLocalQueryEvidence(
            **record,
            _payload_sha256=hashlib.sha256(canonical_bytes(record)).hexdigest(),
            _seal=_PERSONAL_LOCAL_QUERY_SEAL,
        )
        object.__setattr__(self, "_query_evidence", evidence)
        return result, evidence

    def execution_accounting(self, *, persisted_window_count: int) -> Mapping[str, int]:
        """Issue one immutable completion snapshot after the bounded query."""
        if not self._query_issued:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
        previous = self._completion_accounting
        if previous is not None:
            if previous["persisted_window_count"] != persisted_window_count:
                raise PersonalLocalContractError("PERSONAL_LOCAL_EXECUTION_ACCOUNTING_MISMATCH")
            return previous
        current = self._accounting.completion_snapshot(persisted_window_count=persisted_window_count)
        self._require_before_deadline()
        immutable = MappingProxyType(current)
        object.__setattr__(self, "_completion_accounting", immutable)
        return immutable

    def require_publication_evidence(
        self,
        *,
        query_evidence: object,
        execution_accounting: object,
    ) -> None:
        """Bind successful publication to this session's completed query and live counters."""
        if type(query_evidence) is not PersonalLocalQueryEvidence or not self._query_issued:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
        if query_evidence is not self._query_evidence or query_evidence._seal is not _PERSONAL_LOCAL_QUERY_SEAL:
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_NOT_ACCEPTED")
        if not _session_query_evidence_is_consistent(self, query_evidence, execution_accounting):
            raise PersonalLocalContractError("PERSONAL_LOCAL_QUERY_EVIDENCE_INVALID")
        assert isinstance(execution_accounting, Mapping)
        persisted = execution_accounting.get("persisted_window_count")
        current = self._accounting.completion_snapshot(persisted_window_count=persisted)  # type: ignore[arg-type]
        if not _publication_accounting_matches_live_counters(
            execution_accounting, self._completion_accounting, current, persisted,
        ):
            raise PersonalLocalContractError("PERSONAL_LOCAL_EXECUTION_ACCOUNTING_MISMATCH")

    def _query_success_before_deadline(self, count: int) -> None:
        self._require_before_deadline()
        self._accounting.query_success(count)

    def _require_before_deadline(self) -> None:
        if time.monotonic() > self._deadline:
            raise PersonalLocalContractError("PERSONAL_LOCAL_WORKFLOW_DEADLINE_EXCEEDED")

    def _revalidate(self) -> None:
        self._require_before_deadline()
        if self._output_revalidator is not None:
            self._output_revalidator()


def open_personal_local_video_session(
    *,
    paths: object,
    independently_pinned_identity: object,
    prepared_windows: object,
    startup: PersonalLocalStartupConfig,
    preview: PersonalLocalWorkloadPreview,
    consent: PersonalLocalConsentRecord,
    attempt_id: str,
    runtime: object,
    accounting: PersonalLocalExecutionAccounting,
    construction_gate: PersonalLocalConstructionGate,
    expected_startup_sha256: str,
    expected_preview_sha256: str,
    expected_consent_sha256: str,
    expected_attempt_sha256: str,
) -> PersonalLocalSession:
    """Open a query-scoped session only after freshly reopening its reserved Personal Local artifacts."""
    from .ordinary_v2_output_evidence import (
        inspect_sealed_personal_local_output,
        read_personal_local_video_snapshot,
    )

    snapshot, observed = read_personal_local_video_snapshot(
        paths,
        independently_pinned_identity=independently_pinned_identity,
        prepared_windows=prepared_windows,
        startup=startup,
        preview=preview,
        consent=consent,
        attempt_id=attempt_id,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        expected_consent_sha256=expected_consent_sha256,
        expected_attempt_sha256=expected_attempt_sha256,
    )

    def revalidate_output() -> None:
        current = inspect_sealed_personal_local_output(
            paths, independently_pinned_identity=independently_pinned_identity,
            prepared_windows=prepared_windows, startup=startup, preview=preview, consent=consent,
            attempt_id=attempt_id, expected_startup_sha256=expected_startup_sha256,
            expected_preview_sha256=expected_preview_sha256, expected_consent_sha256=expected_consent_sha256,
            expected_attempt_sha256=expected_attempt_sha256,
        )
        if current._payload_sha256 != observed._payload_sha256:
            raise PersonalLocalContractError("PERSONAL_LOCAL_OUTPUT_CHANGED_AFTER_SESSION_OPEN")

    return PersonalLocalSession(
        startup=startup,
        preview=preview,
        consent=consent,
        runtime=runtime,
        accounting=accounting,
        construction_gate=construction_gate,
        expected_startup_sha256=expected_startup_sha256,
        expected_preview_sha256=expected_preview_sha256,
        snapshot=snapshot,
        output_revalidator=revalidate_output,
        verified_output=observed,
    )
