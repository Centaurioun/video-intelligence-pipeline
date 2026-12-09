"""Trusted, closed-schema pre-call binding for the versioned EG2 candidate."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
from typing import Callable, Mapping


_TOP_LEVEL_FIELDS = frozenset({
    "schema_id", "task_id", "campaign_id", "operational_scope", "resource_ceilings",
    "source_commit", "source_tree", "source_implementation_digests", "model_revision",
    "model_inventory_sha256", "weights_sha256", "processor_digest",
    "tokenizer_inventory_sha256", "runtime_lock_sha256", "package_set_sha256",
    "lexical_interpreter", "lexical_interpreter_sha256", "runtime_identity",
    "environment_prefix", "model_root", "python_version", "platform", "device", "weight_dtype",
    "effective_modality_config_sha256", "point_profile_id", "point_profile_fingerprint",
    "video_profile_id", "video_profile_fingerprint", "point_space_id",
    "point_generation_id", "point_revision_id", "point_config_sha256", "video_space_id",
    "video_generation_id", "video_revision_id", "video_config_sha256",
    "fixture_inventory_sha256", "expected_coverage_sha256", "command", "output_root",
    "attempt_id",
})
_RESOURCE_FIELDS = frozenset({
    "max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes",
    "max_mps_driver_bytes", "max_temp_bytes",
})
_DIGEST_FIELDS = frozenset({
    "model_inventory_sha256", "weights_sha256", "processor_digest",
    "tokenizer_inventory_sha256", "runtime_lock_sha256", "package_set_sha256",
    "lexical_interpreter_sha256", "effective_modality_config_sha256",
    "point_profile_fingerprint", "video_profile_fingerprint", "point_space_id",
    "point_generation_id", "point_config_sha256", "video_space_id", "video_generation_id",
    "video_config_sha256", "fixture_inventory_sha256", "expected_coverage_sha256",
})
_REQUIRED_LIMITS = {
    "max_model_loads": 1,
    "max_encoded_inputs": 16,
    "max_wall_clock_seconds": 60,
    "max_rss_bytes": 6 * 1024**3,
    "max_mps_driver_bytes": 8 * 1024**3,
    "max_temp_bytes": 64 * 1024**2,
}
_PINNED_MODEL = {
    "model_revision": "f9972ac22e696a105c482202646979e33e4b5a1e",
    "model_inventory_sha256": "2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50",
    "weights_sha256": "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
    "processor_digest": "168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
    "runtime_lock_sha256": "f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b",
    "package_set_sha256": "84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b",
    "runtime_identity": "eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b",
    "lexical_interpreter": "/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python",
    "lexical_interpreter_sha256": "747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01",
    "environment_prefix": "/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000",
    "model_root": "/Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors",
    "python_version": "3.13.18",
    "platform": "darwin-arm64",
    "device": "mps",
    "weight_dtype": "bfloat16",
}
_SOURCE_IMPLEMENTATIONS = {
    "local_semantic", "model_loader", "qualification", "observer",
}


def _is_digest(value: object, *, length: int = 64) -> bool:
    return (isinstance(value, str) and len(value) == length
            and all(character in "0123456789abcdef" for character in value))


def _reject_duplicate_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:DUPLICATE_KEY")
        result[key] = value
    return result


def _canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


@dataclass(frozen=True)
class EG2CandidatePrecallBinding:
    """An immutable canonical commitment; the digest is trusted out of band."""

    _canonical_payload: str

    @classmethod
    def from_mapping(cls, value: object) -> "EG2CandidatePrecallBinding":
        if not isinstance(value, dict) or set(value) != _TOP_LEVEL_FIELDS:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:SCHEMA_FIELDS")
        legacy_identity = (
            value.get("task_id"), value.get("campaign_id"), value.get("attempt_id"),
            value.get("output_root"),
        ) == (
            "VIP07-R221-OBSERVER-AND-EXECUTION-CONTROL-REMEDIATION",
            "vip07-r221-eg2-shared-retrieval-006", "attempt-006",
            "/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006",
        )
        r223_identity = (
            value.get("task_id"), value.get("campaign_id"), value.get("attempt_id"),
            value.get("output_root"),
        ) == (
            "VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE",
            "vip07-r223-eg2-shared-retrieval-007", "attempt-007",
            "/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007",
        )
        if (value.get("schema_id") != "vip07.eg2-candidate-precall-binding.v3"
                or not (legacy_identity or r223_identity)
                or value.get("operational_scope") != "SYNTHETIC_ONLY"):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:AUTHORITY")
        if any(value.get(name) != pinned for name, pinned in _PINNED_MODEL.items()):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:PINNED_MODEL_OR_RUNTIME")
        limits = value.get("resource_ceilings")
        if (not isinstance(limits, dict) or set(limits) != _RESOURCE_FIELDS
                or limits != _REQUIRED_LIMITS):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:RESOURCE_CEILINGS")
        if not _is_digest(value.get("source_commit"), length=40):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:SOURCE_COMMIT")
        if not _is_digest(value.get("source_tree"), length=40):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:SOURCE_TREE")
        source_digests = value.get("source_implementation_digests")
        if (not isinstance(source_digests, dict) or set(source_digests) != _SOURCE_IMPLEMENTATIONS
                or any(not _is_digest(digest) for digest in source_digests.values())):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:SOURCE_IMPLEMENTATION_DIGESTS")
        if (value.get("point_profile_id") != "vip07-real-eg2-point-direct-modality-v2"
                or value.get("video_profile_id") != "vip07-real-eg2-video-direct-modality-v2"):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:PROFILE_PAIR")
        if any(not _is_digest(value.get(name)) for name in _DIGEST_FIELDS):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:DIGEST")
        for name in ("model_revision", "lexical_interpreter", "runtime_identity", "point_revision_id",
                     "video_revision_id", "output_root", "campaign_id", "environment_prefix",
                     "model_root", "python_version", "platform", "device", "weight_dtype"):
            if not isinstance(value.get(name), str) or not value[name].strip():
                raise ValueError(f"EG2_PRECALL_BINDING_INVALID:{name.upper()}")
        if not isinstance(value.get("command"), list) or not value["command"] or any(
            not isinstance(part, str) or not part for part in value["command"]
        ):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:COMMAND")
        mode_index = value["command"].index("--execution-mode") if "--execution-mode" in value["command"] else -1
        command_mode = value["command"][mode_index + 1] if 0 <= mode_index < len(value["command"]) - 1 else None
        expected_evidence_parent = (
            "/Users/yusuf/VIP-Workspace/evidence/vip07_r223_shared_retrieval/attempt-007"
            if r223_identity else "/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006"
        )
        if (value["command"][0] != value["lexical_interpreter"]
                or value["output_root"] != expected_evidence_parent
                or value["command"][1:4] != ["-m", "vip_fvs.eg2_qualification", "--representation-version"]
                or "direct-modality-v2" not in value["command"]
                or value["command"].count("--execution-mode") != 1
                or command_mode not in {"preflight-only", "actual-qualification"}
                or "--precall-binding" not in value["command"]
                or "--execution-release" not in value["command"]):
            raise ValueError("EG2_PRECALL_BINDING_INVALID:EXECUTION")
        return cls(_canonical_json(value))

    @classmethod
    def from_json(cls, raw: str | bytes) -> "EG2CandidatePrecallBinding":
        try:
            value = json.loads(raw, object_pairs_hook=_reject_duplicate_pairs,
                               parse_constant=lambda _value: (_ for _ in ()).throw(
                                   ValueError("EG2_PRECALL_BINDING_INVALID:NONFINITE")))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError("EG2_PRECALL_BINDING_INVALID:JSON") from exc
        return cls.from_mapping(value)

    def canonical_record(self) -> dict[str, object]:
        return json.loads(self._canonical_payload)

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self._canonical_payload.encode("ascii")).hexdigest()

    @property
    def campaign_id(self) -> str:
        return str(self.canonical_record()["campaign_id"])


def load_trusted_precall_binding(path: str | Path, *, expected_digest: str) -> EG2CandidatePrecallBinding:
    """Read a regular non-symlink binding and verify its externally supplied digest."""
    source = Path(path)
    if source.is_symlink() or not source.is_file():
        raise ValueError("EG2_PRECALL_BINDING_PATH_INVALID")
    binding = EG2CandidatePrecallBinding.from_json(source.read_bytes())
    if not _is_digest(expected_digest) or binding.sha256 != expected_digest:
        raise ValueError("EG2_PRECALL_BINDING_DIGEST_MISMATCH")
    return binding


def validate_mode_bound_release(
    binding: EG2CandidatePrecallBinding, *, requested_mode: str, release_mode: object,
) -> None:
    """Require CLI, immutable binding command, and release to agree on the mode."""
    if requested_mode not in {"preflight-only", "actual-qualification"}:
        raise ValueError("EG2_EXECUTION_MODE_INVALID")
    command = binding.canonical_record()["command"]
    try:
        mode_index = command.index("--execution-mode")
        bound_mode = command[mode_index + 1]
    except (ValueError, IndexError) as exc:
        raise ValueError("EG2_EXECUTION_MODE_BINDING_MISMATCH") from exc
    if command.count("--execution-mode") != 1 or bound_mode != requested_mode or release_mode != requested_mode:
        raise ValueError("EG2_EXECUTION_MODE_BINDING_MISMATCH")


def validate_trusted_precall_binding(
    binding: EG2CandidatePrecallBinding,
    *,
    expected_digest: str,
    expected_values: Mapping[str, object],
    before_load: Callable[[], object] | None = None,
) -> EG2CandidatePrecallBinding:
    """Compare trusted expected values before optionally crossing a load boundary."""
    if type(binding) is not EG2CandidatePrecallBinding:
        raise ValueError("EG2_PRECALL_BINDING_INVALID:TYPE")
    record = binding.canonical_record()
    if (record.get("task_id"), record.get("campaign_id"), record.get("attempt_id")) != (
        "VIP07-R223-QUALIFICATION-PREDICATE-AND-EVIDENCE-CLOSURE",
        "vip07-r223-eg2-shared-retrieval-007",
        "attempt-007",
    ):
        raise ValueError("EG2_PRECALL_BINDING_RETIRED")
    if not _is_digest(expected_digest) or binding.sha256 != expected_digest:
        raise ValueError("EG2_PRECALL_BINDING_DIGEST_MISMATCH")
    if not isinstance(expected_values, Mapping) or set(expected_values) - _TOP_LEVEL_FIELDS:
        raise ValueError("EG2_PRECALL_BINDING_INVALID:EXPECTED_FIELDS")
    if any(record.get(name) != expected for name, expected in expected_values.items()):
        raise ValueError("EG2_PRECALL_BINDING_MISMATCH")
    if before_load is not None:
        before_load()
    return binding
