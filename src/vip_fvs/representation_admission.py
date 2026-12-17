"""Fail-closed compatibility decisions for evidence-backed representations.

This module classifies reuse; it never changes an index or certifies a model.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import hashlib
import sqlite3

from persistent_local_index.generation_provenance import (
    VerifiedGenerationAttestation, verify_generation_attestation,
)
from persistent_local_index.model_space import (GenerationSpec, SemanticSpace,
    canonical_json, generation_id_for, semantic_space_id)
from persistent_local_index.storage import GenerationPaths
from gate0.inventory import InventoryPayload
from .source_adapter import (MultiSourceManifest, SourceManifestEntry,
    _canonical_manifest_bytes, _manifest_body,
    recover_occurrence_id_from_inventory_payload)


class AdmissionDisposition(StrEnum):
    VERIFIED_REUSE = "VERIFIED_REUSE"
    EVIDENCE_PRESERVING_ADAPTATION = "EVIDENCE_PRESERVING_ADAPTATION"
    INCOMPATIBLE = "INCOMPATIBLE"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    SEPARATE_QUALIFICATION = "SEPARATE_QUALIFICATION"


@dataclass(frozen=True)
class RepresentationEvidence:
    spec: GenerationSpec | None
    manifest: MultiSourceManifest | None
    source: SourceManifestEntry | None
    inventory_payload: InventoryPayload | None
    generation_paths: GenerationPaths | None
    expected_attestation_sha256: str | None
    sample_row_id: int | None
    sample_pts: int | None
    timebase_num: int | None
    timebase_den: int | None


@dataclass(frozen=True)
class AdmissionDecision:
    disposition: AdmissionDisposition
    reason: str


def _verified_complete(
    evidence: RepresentationEvidence,
) -> VerifiedGenerationAttestation | None:
    spec, manifest, source, payload, paths = (evidence.spec, evidence.manifest,
        evidence.source, evidence.inventory_payload, evidence.generation_paths)
    if (not isinstance(spec, GenerationSpec) or not isinstance(manifest, MultiSourceManifest)
            or not isinstance(source, SourceManifestEntry)
            or type(payload) is not InventoryPayload
            or not isinstance(paths, GenerationPaths)
            or not isinstance(evidence.expected_attestation_sha256, str)
            or not isinstance(evidence.sample_row_id, int)
            or isinstance(evidence.sample_row_id, bool)
            or paths.root.name != spec.generation_id):
        return None
    if source not in manifest.entries:
        return None
    try:
        if recover_occurrence_id_from_inventory_payload(source, payload) != source.occurrence_id:
            return None
    except (AttributeError, KeyError, TypeError, ValueError):
        return None
    try:
        manifest_digest = hashlib.sha256(
            _canonical_manifest_bytes(_manifest_body(manifest.entries))).hexdigest()
    except (AttributeError, KeyError, TypeError, ValueError):
        return None
    if manifest_digest != manifest.manifest_digest:
        return None
    if not isinstance(spec.space, SemanticSpace):
        return None
    try:
        space_id = semantic_space_id(spec.space)
        generation_id = generation_id_for(space_id=space_id, schema_version=spec.schema_version,
            sampling_policy_id=spec.sampling_policy_id,
            sampling_policy_version=spec.sampling_policy_version,
            sampling_interval_seconds=spec.sampling_interval_seconds,
            selected_stream_policy=spec.selected_stream_policy,
            provenance_contract_version=spec.provenance_contract_version)
    except (TypeError, ValueError, AttributeError):
        return None
    if space_id != spec.space_id or generation_id != spec.generation_id:
        return None
    try:
        attestation = verify_generation_attestation(paths, evidence.expected_attestation_sha256)
    except (OSError, ValueError, TypeError, sqlite3.Error):
        return None
    if attestation.generation_id != generation_id:
        return None
    receipt = attestation.receipt
    receipt_digest = hashlib.sha256(canonical_json(receipt).encode("utf-8")).hexdigest()
    if (not isinstance(attestation.receipt_sha256, str)
            or attestation.receipt_sha256 != receipt_digest
            or receipt.get("generation_id") != generation_id
            or receipt.get("space_id") != space_id
            or receipt.get("model_identity") != spec.space.model_identity
            or receipt.get("model_revision") != spec.space.frozen_revision
            or receipt.get("weights_sha256") != spec.space.weights_sha256
            or receipt.get("processor_digest") != spec.space.processor_digest
            or receipt.get("image_preprocessing_digest") != spec.space.image_preprocessing_digest
            or receipt.get("sampling_policy_id") != spec.sampling_policy_id
            or receipt.get("sampling_policy_version") != spec.sampling_policy_version
            or receipt.get("sampling_interval_seconds") != spec.sampling_interval_seconds
            or receipt.get("selected_stream_policy") != spec.selected_stream_policy
            or source.source_sha256 not in receipt.get("source_sha256s", ())):
        return None
    if (isinstance(evidence.sample_pts, bool) or not isinstance(evidence.sample_pts, int)
            or evidence.sample_pts < 0
            or isinstance(evidence.timebase_num, bool) or not isinstance(evidence.timebase_num, int)
            or evidence.timebase_num <= 0
            or isinstance(evidence.timebase_den, bool) or not isinstance(evidence.timebase_den, int)
            or evidence.timebase_den <= 0
            or source.selected_stream_index < 0):
        return None
    try:
        conn = sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            row = conn.execute(
                "SELECT s.source_sha256,s.stream_index,s.pts,s.timebase_num,s.timebase_den,"
                "o.state "
                "FROM samples s JOIN source_objects o USING(source_sha256) WHERE s.row_id=?",
                (evidence.sample_row_id,),
            ).fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        return None
    if not (row is not None and row["state"] == "COMPLETE"
        and row["source_sha256"] == source.source_sha256
        and row["stream_index"] == source.selected_stream_index
        and row["pts"] == evidence.sample_pts
        and row["timebase_num"] == evidence.timebase_num
        and row["timebase_den"] == evidence.timebase_den):
        return None
    return attestation


def _complete(evidence: RepresentationEvidence) -> bool:
    return _verified_complete(evidence) is not None


def decide_representation_admission(existing: RepresentationEvidence,
                                    requested: RepresentationEvidence) -> AdmissionDecision:
    """Classify existing evidence; attestation digests must be trusted out of band.

    The canonical verifier checks artifact integrity, not reviewer identity.
    """
    if not _complete(existing) or not _complete(requested):
        return AdmissionDecision(AdmissionDisposition.INSUFFICIENT_EVIDENCE,
                                 "REQUIRED_PROVENANCE_MISSING_OR_UNVERIFIED")
    old_spec, new_spec = existing.spec, requested.spec
    assert old_spec is not None and new_spec is not None
    if old_spec.space != new_spec.space:
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE,
                                 "SEMANTIC_SPACE_IDENTITY_DIFFERS")
    if old_spec != new_spec:
        return AdmissionDecision(AdmissionDisposition.SEPARATE_QUALIFICATION,
                                 "GENERATION_OR_SAMPLING_POLICY_DIFFERS")
    old, new = existing.source, requested.source
    assert old is not None and new is not None
    same_timing = (existing.sample_pts, existing.timebase_num, existing.timebase_den,
                   old.selected_stream_index) == (requested.sample_pts, requested.timebase_num,
                   requested.timebase_den, new.selected_stream_index)
    if (old.source_sha256 == new.source_sha256 and same_timing
            and (old.revision_id, old.occurrence_id) != (new.revision_id, new.occurrence_id)):
        return AdmissionDecision(AdmissionDisposition.EVIDENCE_PRESERVING_ADAPTATION,
                                 "IDENTICAL_CONTENT_AND_NATIVE_TIMING_NEW_OCCURRENCE")
    if (old.revision_id == new.revision_id and old.occurrence_id == new.occurrence_id
            and old.source_sha256 == new.source_sha256 and same_timing):
        return AdmissionDecision(AdmissionDisposition.VERIFIED_REUSE,
                                 "EXACT_SOURCE_AND_GENERATION_EVIDENCE_MATCH")
    if old.source_sha256 != new.source_sha256:
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE,
                                 "SOURCE_CONTENT_IDENTITY_DIFFERS")
    return AdmissionDecision(AdmissionDisposition.INSUFFICIENT_EVIDENCE,
                             "SOURCE_REVISION_OCCURRENCE_OR_TIMING_DIFFERS")


@dataclass(frozen=True)
class RealEG2RepresentationEvidence:
    profile: object
    expected_profile_fingerprint: str
    expected_campaign_id: str = ""
    expected_receipt_sha256: str = ""
    qualification_receipt: dict[str, object] | None = None
    is_test_double: bool = False
    expected_candidate_binding_sha256: str | None = None


def decide_real_eg2_representation_admission(
    evidence: RealEG2RepresentationEvidence,
) -> AdmissionDecision:
    """Fail-closed admission for REAL_EG2 representations; requires trusted receipt digest."""
    from .local_semantic import RealEG2Profile

    if evidence.is_test_double:
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "TEST_DOUBLE_CANNOT_QUALIFY")
    if type(evidence.profile) is not RealEG2Profile:
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_PROFILE_REQUIRED")
    if evidence.profile.profile_fingerprint != evidence.expected_profile_fingerprint:
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_PROFILE_FINGERPRINT_MISMATCH")
    receipt = evidence.qualification_receipt
    if not isinstance(receipt, dict):
        return AdmissionDecision(AdmissionDisposition.INSUFFICIENT_EVIDENCE, "QUALIFICATION_RECEIPT_MISSING")
    versioned_profile = evidence.profile.representation_identity is not None
    if versioned_profile:
        expected_binding = evidence.expected_candidate_binding_sha256
        profiles = receipt.get("profiles")
        expected_profile_key = ("point_profile_fingerprint" if evidence.profile.representation_kind == "POINT"
                                else "video_profile_fingerprint")
        indexes = receipt.get("expected_index_identities")
        persistence = receipt.get("persistence_evidence")
        receipt_digest_valid = (
            isinstance(evidence.expected_receipt_sha256, str)
            and len(evidence.expected_receipt_sha256) == 64
            and hashlib.sha256(canonical_json(receipt).encode("utf-8")).hexdigest()
            == evidence.expected_receipt_sha256
        )
        if (
            receipt.get("schema_id") != "vip07.real-eg2-direct-modality-qualification-receipt.v2"
            or receipt.get("candidate_binding_sha256") != expected_binding
            or not isinstance(expected_binding, str) or len(expected_binding) != 64
            or receipt.get("operational_scope") != "SYNTHETIC_ONLY"
            or receipt.get("campaign_id") != evidence.expected_campaign_id
            or not isinstance(profiles, dict)
            or profiles.get(expected_profile_key) != evidence.expected_profile_fingerprint
            or profiles.get("point_profile_fingerprint") == profiles.get("video_profile_fingerprint")
            or not isinstance(indexes, dict) or not isinstance(persistence, dict)
            or any(indexes.get(key) != persistence.get(key) for key in (
                "point_generation_id", "video_generation_id", "video_revision_id",
            ))
            or not receipt_digest_valid
        ):
            return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_V2_BINDING_MISMATCH")
        return AdmissionDecision(
            AdmissionDisposition.INSUFFICIENT_EVIDENCE,
            "SYNTHETIC_ONLY_NOT_REAL_MEDIA_AUTHORITY",
        )
    if receipt.get("is_test_double") is True:
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "TEST_DOUBLE_CANNOT_QUALIFY")
    if receipt.get("is_qualified_real_eg2") is not True:
        return AdmissionDecision(AdmissionDisposition.INSUFFICIENT_EVIDENCE, "REAL_EG2_NOT_QUALIFIED")
    expected_schema = (
        "vip07.real-eg2-direct-modality-qualification-receipt.v2"
        if versioned_profile else "vip07.real-eg2-qualification-receipt.v1"
    )
    if (
        receipt.get("schema_id") != expected_schema
        or receipt.get("disposition") != "QUALIFIED_REAL_EG2"
        or not isinstance(evidence.expected_campaign_id, str)
        or not evidence.expected_campaign_id
        or receipt.get("campaign_id") != evidence.expected_campaign_id
        or receipt.get("qualification_mode") != "REAL_EG2"
        or receipt.get("model_loads") != 1
        or receipt.get("model_loaded") is not True
        or type(receipt.get("encoded_inputs")) is not int
        or receipt.get("encoded_inputs", 0) <= 0
        or not isinstance(receipt.get("artifact_inventory"), list)
        or not receipt.get("artifact_inventory")
        or not receipt.get("processor_observations")
        or not isinstance(receipt.get("persistence_evidence"), dict)
        or not isinstance(receipt.get("retrieval_evidence"), dict)
        or not isinstance(receipt.get("profiles"), dict)
        or not receipt.get("resource_snapshots")
        or not isinstance(receipt.get("input_ledger"), list)
    ):
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_RECEIPT_MISMATCH")
    if receipt.get("schema_id") == "vip07.real-eg2-direct-modality-qualification-receipt.v2":
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_RECEIPT_VERSION_MISMATCH")
    retrieval_ev = receipt["retrieval_evidence"]
    profiles = receipt["profiles"]
    expected_profile_key = (
        "point_profile_fingerprint"
        if evidence.profile.representation_kind == "POINT"
        else "video_profile_fingerprint"
    )
    if (
        type(retrieval_ev.get("point_hit_count")) is not int
        or retrieval_ev.get("point_hit_count", 0) <= 0
        or type(retrieval_ev.get("video_hit_count")) is not int
        or retrieval_ev.get("video_hit_count", 0) <= 0
        or retrieval_ev.get("incompatible_synthetic_read_refused") is not True
        or retrieval_ev.get("incompatible_profile_read_refused") is not True
        or not profiles.get("point_profile_fingerprint")
        or not profiles.get("video_profile_fingerprint")
        or profiles.get("point_profile_fingerprint") == profiles.get("video_profile_fingerprint")
    ):
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_ACCEPTANCE_PREDICATES_FAILED")
    if (
        profiles.get(expected_profile_key) != evidence.expected_profile_fingerprint
        or receipt.get("profile_fingerprint") != profiles.get("point_profile_fingerprint")
    ):
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_PROFILE_RECEIPT_MISMATCH")
    artifact_inventory = receipt["artifact_inventory"]
    if not all(isinstance(entry, dict) for entry in artifact_inventory):
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_ARTIFACT_INVENTORY_MISMATCH")
    observed_inventory_sha256 = hashlib.sha256(
        canonical_json(artifact_inventory).encode("utf-8")
    ).hexdigest()
    if (
        not isinstance(evidence.profile.artifact_inventory_sha256, str)
        or len(evidence.profile.artifact_inventory_sha256) != 64
        or observed_inventory_sha256 != evidence.profile.artifact_inventory_sha256
    ):
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_ARTIFACT_INVENTORY_MISMATCH")
    by_path = {entry.get("path"): entry for entry in artifact_inventory}
    weights_entry = by_path.get("model.safetensors")
    proc_entry = by_path.get("processor_config.json")
    if (
        not isinstance(weights_entry, dict)
        or weights_entry.get("observed_sha256") != evidence.profile.weights_sha256
        or not isinstance(proc_entry, dict)
        or proc_entry.get("observed_sha256") != evidence.profile.processor_digest
    ):
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_ARTIFACT_COMMITMENT_MISMATCH")
    executed_ops = {
        entry.get("operation")
        for entry in receipt["input_ledger"]
        if isinstance(entry, dict) and entry.get("status") == "EXECUTED"
    }
    if not {"text", "image", "video"}.issubset(executed_ops):
        return AdmissionDecision(AdmissionDisposition.INSUFFICIENT_EVIDENCE, "REAL_EG2_EXECUTION_INCOMPLETE")
    if (not isinstance(evidence.expected_receipt_sha256, str)
            or len(evidence.expected_receipt_sha256) != 64):
        return AdmissionDecision(AdmissionDisposition.INSUFFICIENT_EVIDENCE, "EXPECTED_RECEIPT_DIGEST_REQUIRED")
    observed_digest = hashlib.sha256(canonical_json(receipt).encode("utf-8")).hexdigest()
    if observed_digest != evidence.expected_receipt_sha256:
        return AdmissionDecision(AdmissionDisposition.INCOMPATIBLE, "REAL_EG2_RECEIPT_DIGEST_MISMATCH")
    return AdmissionDecision(
        AdmissionDisposition.VERIFIED_REUSE,
        "EXACT_REAL_EG2_QUALIFICATION_MATCH",
    )
