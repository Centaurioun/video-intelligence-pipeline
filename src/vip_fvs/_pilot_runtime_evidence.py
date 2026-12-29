"""Qualification receipt, preflight, and technical identity evidence helpers."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Mapping

from .eg2_candidate_identity import EG2CandidatePrecallBinding
from .eg2_model_loader import _build_direct_modality_eg2_profiles
from .local_semantic import DirectModalityEG2Identity
from ._pilot_runtime_types import (
    PilotRuntimeError,
    VerifiedEG2TechnicalIdentity,
    _EG2_TECHNICAL_IDENTITY_SEAL,
    _canonical,
    _digest,
    _plain,
)


_EXPECTED_RECEIPT_FIELDS = (
    ("schema_id", "vip07.real-eg2-direct-modality-qualification-receipt.v2"),
    ("campaign_id", "vip07-r223-eg2-shared-retrieval-007"),
    ("disposition", "QUALIFIED_REAL_EG2"),
    ("operational_scope", "SYNTHETIC_ONLY"),
    ("internal_model_consumption", "NOT_OBSERVED"),
)

_REQUIRED_BINDING_IDENTITY_KEYS = (
    "model_revision",
    "model_inventory_sha256",
    "weights_sha256",
    "processor_digest",
    "tokenizer_inventory_sha256",
    "runtime_lock_sha256",
    "package_set_sha256",
    "lexical_interpreter_sha256",
    "runtime_identity",
    "effective_modality_config_sha256",
)

_EXPECTED_DIRECT_PROMPT = {
    "name": "Retrieval-query",
    "task": "search result",
    "text": "task: search result | query: ",
}

_LIVE_TO_RECORD_IDENTITY_MAP = (
    ("model_revision", "model_revision"),
    ("model_inventory_sha256", "model_inventory_sha256"),
    ("weights_sha256", "weights_sha256"),
    ("processor_digest", "processor_sha256"),
    ("tokenizer_inventory_sha256", "tokenizer_inventory_sha256"),
    ("effective_modality_config_sha256", "effective_modality_config_sha256"),
    ("runtime_lock_sha256", "runtime_lock_sha256"),
    ("runtime_identity", "runtime_id"),
    ("package_set_sha256", "package_set_sha256"),
    ("lexical_interpreter_sha256", "interpreter_sha256"),
    ("source_implementation_digests", "qualified_implementation_sha256"),
    ("point_profile_fingerprint", "point_profile_fingerprint"),
    ("video_profile_fingerprint", "video_window_profile_fingerprint"),
)


def pilot_preconstruction_snapshot_digest(snapshot: object) -> str:
    """Canonical digest of the immutable authenticated retrieval snapshot."""
    return hashlib.sha256(
        _canonical(
            {
                "generation_id": snapshot.generation_id,
                "revision_id": snapshot.revision_id,
                "video_space_id": snapshot.video_space_id,
                "records": [_plain(record.metadata) for record in snapshot.records],
                "vectors_sha256": [hashlib.sha256(vector).hexdigest() for vector in snapshot.vectors],
            }
        )
    ).hexdigest()


def _read_receipt_json(
    path: str | Path,
    expected_raw_sha256: str,
    expected_canonical_sha256: str,
) -> dict[str, object]:
    source = Path(path)
    if source.is_symlink() or not source.is_file():
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_PATH_INVALID")
    raw = source.read_bytes()
    if not _digest(expected_raw_sha256) or hashlib.sha256(raw).hexdigest() != expected_raw_sha256:
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_RAW_DIGEST_MISMATCH")
    try:
        receipt = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_INVALID") from exc
    if not isinstance(receipt, dict):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_INVALID")
    if (
        not _digest(expected_canonical_sha256)
        or hashlib.sha256(_canonical(receipt)).hexdigest() != expected_canonical_sha256
    ):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_CANONICAL_DIGEST_MISMATCH")
    return receipt


def _validate_receipt_acceptance(receipt: Mapping[str, object]) -> None:
    if any(receipt.get(key) != expected for key, expected in _EXPECTED_RECEIPT_FIELDS):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_NOT_ACCEPTED_R223")
    if receipt.get("is_qualified_real_eg2") is not True or receipt.get("is_test_double") is not False:
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_NOT_ACCEPTED_R223")
    predicates = receipt.get("qualification_predicates")
    if not isinstance(predicates, dict) or predicates.get("failed_predicate_ids") != []:
        raise PilotRuntimeError("PILOT_QUALIFICATION_PREDICATES_INVALID")
    inner = predicates.get("predicates")
    if not isinstance(inner, dict) or not inner or any(value is not True for value in inner.values()):
        raise PilotRuntimeError("PILOT_QUALIFICATION_PREDICATES_INVALID")


def _load_qualification_receipt(
    path: str | Path,
    *,
    expected_raw_sha256: str,
    expected_canonical_sha256: str,
) -> dict[str, object]:
    receipt = _read_receipt_json(path, expected_raw_sha256, expected_canonical_sha256)
    _validate_receipt_acceptance(receipt)
    return receipt


def _verify_receipt_inventory(
    receipt: Mapping[str, object],
    record: Mapping[str, object],
) -> None:
    for key in _REQUIRED_BINDING_IDENTITY_KEYS:
        if not record.get(key):
            raise PilotRuntimeError("PILOT_BINDING_RUNTIME_IDENTITY_INCOMPLETE")
    inv = receipt.get("artifact_inventory")
    if not isinstance(inv, list) or not inv:
        raise PilotRuntimeError("PILOT_QUALIFICATION_ARTIFACT_INVENTORY_MISSING")
    if hashlib.sha256(_canonical(inv)).hexdigest() != record["model_inventory_sha256"]:
        raise PilotRuntimeError("PILOT_QUALIFICATION_ARTIFACT_INVENTORY_MISMATCH")


def _receipt_identity(
    receipt: Mapping[str, object],
    binding: EG2CandidatePrecallBinding,
    profiles: tuple[object, object],
) -> None:
    record = binding.canonical_record()
    operational = record.get("schema_id") == "vip07.eg2-operational-pilot-binding.v1"
    qualification = (
        record.get("operational_execution", {}).get("qualification_evidence", {})
        if operational
        else {}
    )
    expected_profiles = {
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
    }
    expected = {
        "candidate_binding_sha256": (
            qualification.get("historical_binding_sha256") if operational else binding.sha256
        ),
        "model_loads": 1,
        "model_loaded": True,
        "profile_id": record["point_profile_id"],
        "profile_fingerprint": expected_profiles["point_profile_fingerprint"],
    }
    if any(receipt.get(key) != value for key, value in expected.items()):
        raise PilotRuntimeError("PILOT_QUALIFICATION_RECEIPT_IDENTITY_MISMATCH")
    receipt_profiles = receipt.get("profiles")
    if not isinstance(receipt_profiles, dict) or any(
        receipt_profiles.get(key) != value for key, value in expected_profiles.items()
    ):
        raise PilotRuntimeError("PILOT_QUALIFICATION_PROFILE_PAIR_MISMATCH")
    if any(record.get(key) != value for key, value in expected_profiles.items()):
        raise PilotRuntimeError("PILOT_BINDING_PROFILE_PAIR_MISMATCH")
    _verify_receipt_inventory(receipt, record)


def _operational_expected_values(record: Mapping[str, object]) -> dict[str, object]:
    """Freeze every operational binding value except release-derived claims."""
    expected = {key: value for key, value in record.items() if key != "operational_execution"}
    execution = record.get("operational_execution")
    if not isinstance(execution, Mapping):
        raise PilotRuntimeError("PILOT_OPERATIONAL_BINDING_INVALID")
    for section, fields in execution.items():
        if section == "release":
            continue
        if not isinstance(fields, Mapping):
            raise PilotRuntimeError("PILOT_OPERATIONAL_BINDING_INVALID")
        for key, value in fields.items():
            expected[f"operational_execution.{section}.{key}"] = value
    return expected


def _load_verified_preflight(
    preflight_path: str | Path,
    expected_preflight_sha256: str,
) -> tuple[dict[str, object], dict[str, object]]:
    preflight_file = Path(preflight_path)
    if preflight_file.is_symlink() or not preflight_file.is_file():
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_INVALID")
    preflight_raw = preflight_file.read_bytes()
    if hashlib.sha256(preflight_raw).hexdigest() != expected_preflight_sha256:
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_DIGEST_MISMATCH")
    try:
        preflight = json.loads(preflight_raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_INVALID") from exc
    if type(preflight) is not dict:
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_NOT_MATCHED")
    checks = preflight.get("checks")
    if (
        preflight.get("schema_id") != "vip07.r233-live-identity-preflight.v1"
        or preflight.get("all_checks_pass") is not True
        or type(checks) is not dict
        or not checks
        or any(value is not True for value in checks.values())
    ):
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_NOT_MATCHED")
    evidence = preflight.get("historical_qualification")
    live = preflight.get("live_identity")
    if type(evidence) is not dict or type(live) is not dict:
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_PREFLIGHT_INVALID")
    return evidence, live


def _load_verified_binding(
    binding_path: str | Path,
    evidence: Mapping[str, object],
) -> EG2CandidatePrecallBinding:
    binding_file = Path(binding_path)
    if binding_file.is_symlink() or not binding_file.is_file():
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_PATH_INVALID")
    binding_raw = binding_file.read_bytes()
    if hashlib.sha256(binding_raw).hexdigest() != evidence.get("candidate_binding_file_sha256"):
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_FILE_DIGEST_MISMATCH")
    binding = EG2CandidatePrecallBinding.from_json(binding_raw)
    if binding.sha256 != evidence.get("candidate_binding_sha256"):
        raise PilotRuntimeError("PILOT_PRECALL_BINDING_DIGEST_MISMATCH")
    return binding


def _build_direct_identity(
    record: Mapping[str, object],
    live: Mapping[str, object],
) -> DirectModalityEG2Identity:
    if any(record.get(rec_key) != live.get(live_key) for rec_key, live_key in _LIVE_TO_RECORD_IDENTITY_MAP):
        raise PilotRuntimeError("PILOT_LIVE_IDENTITY_BINDING_MISMATCH")
    prompt = live.get("prompt_identity")
    if type(prompt) is not dict or prompt != _EXPECTED_DIRECT_PROMPT:
        raise PilotRuntimeError("PILOT_DIRECT_MODALITY_PROMPT_MISMATCH")
    return DirectModalityEG2Identity(
        representation_id=record["point_profile_id"],
        representation_version=2,
        model_revision=record["model_revision"],
        model_inventory_sha256=record["model_inventory_sha256"],
        weights_sha256=record["weights_sha256"],
        processor_identity="EmbeddingGemma2Processor",
        processor_digest=record["processor_digest"],
        tokenizer_inventory_sha256=record["tokenizer_inventory_sha256"],
        effective_modality_config_sha256=record["effective_modality_config_sha256"],
        runtime_lock_sha256=record["runtime_lock_sha256"],
        runtime_identity=record["runtime_identity"],
        package_set_sha256=record["package_set_sha256"],
        lexical_interpreter_sha256=record["lexical_interpreter_sha256"],
        encoder_contract_id="vip07-real-eg2-point-direct-modality-contract-v2",
        encoder_implementation_sha256=record["source_implementation_digests"]["model_loader"],
        prompt_name=prompt["name"],
        prompt_task=prompt["task"],
        prompt_text=prompt["text"],
        route_contract_id="vip07-eg2-direct-modality-route-v2",
        preprocessing_policy_id="vip07-real-eg2-point-direct-modality-preprocessing-v2",
        capability_kind="POINT",
    )


def verify_qualified_technical_identity(
    *,
    preflight_path: str | Path,
    expected_preflight_sha256: str,
    receipt_path: str | Path,
    binding_path: str | Path,
) -> VerifiedEG2TechnicalIdentity:
    """Reconcile the pinned model-free live record with native R223 receipt evidence."""
    evidence, live = _load_verified_preflight(preflight_path, expected_preflight_sha256)
    expected_raw = evidence.get("receipt_raw_sha256")
    expected_canonical = evidence.get("receipt_canonical_sha256")
    binding = _load_verified_binding(binding_path, evidence)
    record = binding.canonical_record()
    receipt = _load_qualification_receipt(
        receipt_path,
        expected_raw_sha256=expected_raw,
        expected_canonical_sha256=expected_canonical,
    )
    direct = _build_direct_identity(record, live)
    profiles = _build_direct_modality_eg2_profiles(direct)
    if tuple(p.profile_fingerprint for p in profiles) != (
        record["point_profile_fingerprint"],
        record["video_profile_fingerprint"],
    ):
        raise PilotRuntimeError("PILOT_PROFILE_FINGERPRINTS_MISMATCH")
    _receipt_identity(receipt, binding, profiles)
    technical = {
        "receipt_raw_sha256": expected_raw,
        "receipt_canonical_sha256": expected_canonical,
        "candidate_binding_sha256": binding.sha256,
        "point_profile_fingerprint": profiles[0].profile_fingerprint,
        "video_profile_fingerprint": profiles[1].profile_fingerprint,
        "model_revision": record["model_revision"],
        "model_inventory_sha256": record["model_inventory_sha256"],
        "weights_sha256": record["weights_sha256"],
        "processor_digest": record["processor_digest"],
        "tokenizer_inventory_sha256": record["tokenizer_inventory_sha256"],
        "effective_modality_config_sha256": record["effective_modality_config_sha256"],
        "runtime_lock_sha256": record["runtime_lock_sha256"],
        "runtime_identity": record["runtime_identity"],
        "package_set_sha256": record["package_set_sha256"],
        "source_implementation_digests": record["source_implementation_digests"],
        "historical_source_commit": evidence.get("source_commit"),
        "historical_source_tree": evidence.get("source_tree"),
    }
    return VerifiedEG2TechnicalIdentity(
        hashlib.sha256(_canonical(technical)).hexdigest(),
        expected_raw,
        expected_canonical,
        binding.sha256,
        profiles[0].profile_fingerprint,
        profiles[1].profile_fingerprint,
        profiles[1].dimension,
        profiles,
        _seal=_EG2_TECHNICAL_IDENTITY_SEAL,
    )
