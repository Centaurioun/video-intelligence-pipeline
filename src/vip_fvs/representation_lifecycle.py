"""Pre-index decisions that keep reuse separate from indexing and activation."""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass
from enum import StrEnum
from typing import Callable, Mapping

from gate0.inventory import InventoryPayload, validate_inventory_authorization
from gate0.policy import PolicyDecision, PolicyDenied, resolve_policy_use_time
from persistent_local_index.model_space import (
    GenerationSpec, SemanticSpace, generation_id_for, semantic_space_id,
)
from persistent_local_index.storage import WriterLock
from .representation_admission import RepresentationEvidence, _verified_complete
from .source_adapter import (
    MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes,
    _manifest_body, recover_occurrence_id_from_inventory_payload,
)
import hashlib


class AdmissionAction(StrEnum):
    REUSE_EXACT = "REUSE_EXACT"
    BUILD_SEPARATE_CANDIDATE = "BUILD_SEPARATE_CANDIDATE"
    ADAPTATION_REQUIRES_QUALIFICATION = "ADAPTATION_REQUIRES_QUALIFICATION"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    REFUSED = "REFUSED"


@dataclass(frozen=True)
class PreIndexRequest:
    spec: GenerationSpec
    manifest: MultiSourceManifest
    source: SourceManifestEntry
    inventory_payload: InventoryPayload
    sample_pts: int
    timebase_num: int
    timebase_den: int
    authorization: PolicyDecision


@dataclass(frozen=True)
class AdmissionPlan:
    action: AdmissionAction
    reason: str
    candidate: RepresentationEvidence | None = None


@dataclass(frozen=True)
class PreIndexExecution:
    plan: AdmissionPlan
    candidate: RepresentationEvidence | None


def _request_is_valid(request: PreIndexRequest) -> bool:
    if (not isinstance(request, PreIndexRequest)
            or not isinstance(request.spec, GenerationSpec)
            or not isinstance(request.manifest, MultiSourceManifest)
            or not isinstance(request.source, SourceManifestEntry)
            or type(request.inventory_payload) is not InventoryPayload
            or not isinstance(request.authorization, PolicyDecision)):
        return False
    if request.source not in request.manifest.entries:
        return False
    try:
        digest = hashlib.sha256(_canonical_manifest_bytes(
            _manifest_body(request.manifest.entries))).hexdigest()
        if digest != request.manifest.manifest_digest:
            return False
        if recover_occurrence_id_from_inventory_payload(
                request.source, request.inventory_payload) != request.source.occurrence_id:
            return False
        if request.authorization != request.inventory_payload.policy_decision:
            return False
        validate_inventory_authorization(
            (request.source.revision_id,), request.authorization,
            now=resolve_policy_use_time())
        if (request.source.policy_decision_ref != request.authorization.policy_decision_id
                or request.authorization.decision != "ALLOW"
                or not request.authorization.effective_at_use):
            return False
        if (isinstance(request.sample_pts, bool) or not isinstance(request.sample_pts, int)
                or request.sample_pts < 0
                or isinstance(request.timebase_num, bool) or not isinstance(request.timebase_num, int)
                or request.timebase_num <= 0
                or isinstance(request.timebase_den, bool) or not isinstance(request.timebase_den, int)
                or request.timebase_den <= 0):
            return False
        spec = request.spec
        space_id = semantic_space_id(spec.space)
        generation_id = generation_id_for(
            space_id=space_id, schema_version=spec.schema_version,
            sampling_policy_id=spec.sampling_policy_id,
            sampling_policy_version=spec.sampling_policy_version,
            sampling_interval_seconds=spec.sampling_interval_seconds,
            selected_stream_policy=spec.selected_stream_policy,
            provenance_contract_version=spec.provenance_contract_version)
        return space_id == spec.space_id and generation_id == spec.generation_id
    except (AttributeError, KeyError, TypeError, ValueError, PolicyDenied):
        return False


def _trusted_candidate(
    evidence: RepresentationEvidence,
    verifier: Callable[[object], bool],
) -> bool:
    if not callable(verifier) or not evidence.generation_paths:
        return False
    paths = evidence.generation_paths
    root_lock_path = paths.root.parent / ".creation.lock"
    if paths.lock.is_symlink():
        return False
    root_context = nullcontext()
    if evidence.spec is not None and evidence.spec.schema_version == 2:
        if root_lock_path.is_symlink():
            return False
        root_context = WriterLock.existing_shared(root_lock_path)
    try:
        from .attestation_trust import AttestationTrustEvidence
        with root_context, WriterLock.existing_shared(paths.lock):
            verified = _verified_complete(evidence)
            if verified is None:
                return False
            space_id = verified.receipt.get("space_id")
            if not isinstance(space_id, str):
                return False
            trust_evidence = AttestationTrustEvidence(
                verified.attestation_sha256, verified.reviewer_identity,
                verified.generation_id, space_id)
            return verifier(trust_evidence) is True
    except Exception:
        return False


def evaluate_preindex_request(
    request: PreIndexRequest,
    existing_candidates: tuple[RepresentationEvidence, ...],
    *,
    attestation_trust_verifier: Callable[[object], bool],
) -> AdmissionPlan:
    """Choose a reuse/build path without indexing, mutation or activation."""
    if not _request_is_valid(request):
        return AdmissionPlan(AdmissionAction.REFUSED, "REQUEST_IDENTITY_OR_AUTHORIZATION_INVALID")
    for candidate in existing_candidates:
        if not _trusted_candidate(candidate, attestation_trust_verifier):
            return AdmissionPlan(AdmissionAction.INSUFFICIENT_EVIDENCE,
                                 "EXISTING_CANDIDATE_PROVENANCE_INCOMPLETE")
        assert candidate.spec and candidate.source
        if candidate.spec != request.spec:
            continue
        old, new = candidate.source, request.source
        timing_matches = (candidate.sample_pts, candidate.timebase_num, candidate.timebase_den,
                          old.selected_stream_index) == (
                              request.sample_pts, request.timebase_num, request.timebase_den,
                              new.selected_stream_index)
        if (old.source_sha256 == new.source_sha256 and timing_matches
                and old.revision_id == new.revision_id
                and old.occurrence_id == new.occurrence_id):
            return AdmissionPlan(AdmissionAction.REUSE_EXACT,
                                 "VERIFIED_SOURCE_SAMPLE_AND_GENERATION_MATCH", candidate)
        if (old.source_sha256 == new.source_sha256 and timing_matches
                and old.occurrence_id != new.occurrence_id):
            return AdmissionPlan(AdmissionAction.ADAPTATION_REQUIRES_QUALIFICATION,
                                 "NEW_OCCURRENCE_REQUIRES_SEPARATE_QUALIFICATION", candidate)
    return AdmissionPlan(AdmissionAction.BUILD_SEPARATE_CANDIDATE,
                         "NO_VERIFIED_EXACT_REUSE_CANDIDATE")


def execute_preindex_request(
    request: PreIndexRequest,
    existing_candidates: tuple[RepresentationEvidence, ...],
    build_candidate: Callable[[PreIndexRequest], RepresentationEvidence],
    *,
    attestation_trust_verifier: Callable[[object], bool],
) -> PreIndexExecution:
    """Reuse a verified candidate or invoke the separate-build callback once."""
    plan = evaluate_preindex_request(request, existing_candidates,
                                     attestation_trust_verifier=attestation_trust_verifier)
    if plan.action == AdmissionAction.REUSE_EXACT:
        return PreIndexExecution(plan, plan.candidate)
    if plan.action != AdmissionAction.BUILD_SEPARATE_CANDIDATE:
        return PreIndexExecution(plan, None)
    built = build_candidate(request)
    if (not _trusted_candidate(built, attestation_trust_verifier) or built.spec != request.spec
            or built.source != request.source
            or (built.sample_pts, built.timebase_num, built.timebase_den) !=
               (request.sample_pts, request.timebase_num, request.timebase_den)):
        raise ValueError("BUILT_CANDIDATE_DOES_NOT_MATCH_REQUEST")
    return PreIndexExecution(plan, built)
