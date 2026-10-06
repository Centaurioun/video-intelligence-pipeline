"""Fail-closed structural checks for the versioned processor-binding contract."""
from __future__ import annotations

import hashlib
import base64
import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Sequence

from .canonical import canonical_json_bytes, record_digest
from .schema_validation import validate_instance
from .types import ArtifactInventoryEntry, AuthenticatorVerifier, ManifestComponent, ManifestRuntimeProjection

_HEX = re.compile(r"^[0-9a-f]{64}$")
_COMPONENTS = ("repository_adapter", "preprocessing", "normalization", "transformers_processor", "transformers_image_processor", "transformers_tokenizer", "tokenizers", "sentencepiece", "pillow", "numpy", "torch", "torchvision")
_RUNTIME_MAP = {"transformers":"transformers_processor", "torch":"torch", "pillow":"pillow", "tokenizers":"tokenizers", "sentencepiece":"sentencepiece", "torchvision":"torchvision"}

@dataclass(frozen=True)
class ProcessorBindingValidation:
    status: str
    processor_binding_digest: str | None
    reasons: tuple[str, ...]


def compute_artifact_inventory_digest(inventory: Sequence[ArtifactInventoryEntry]) -> str:
    paths: set[str] = set()
    values: list[dict[str, object]] = []
    for item in inventory:
        path = PurePosixPath(item.path)
        if not item.path or path.is_absolute() or ".." in path.parts or "\\" in item.path:
            raise ValueError("INVALID_INVENTORY_PATH")
        if item.path in paths:
            raise ValueError("DUPLICATE_INVENTORY_PATH")
        if type(item.byte_size) is not int or item.byte_size < 0:
            raise ValueError("INVALID_INVENTORY_BYTE_SIZE")
        if not _HEX.fullmatch(item.sha256):
            raise ValueError("INVALID_INVENTORY_DIGEST")
        paths.add(item.path)
        values.append({"relative_path": item.path, "byte_size": item.byte_size, "sha256": item.sha256})
    values.sort(key=lambda entry: str(entry["relative_path"]))
    return hashlib.sha256(b"b05:artifact-inventory:v1\n" + canonical_json_bytes(values)).hexdigest()


def map_manifest_runtime_component(inventory: Sequence[ManifestComponent], projection: ManifestRuntimeProjection) -> ManifestComponent:
    ids: set[str] = set()
    for component in inventory:
        if not component.component_id or component.component_id in ids:
            raise ValueError("DUPLICATE_OR_EMPTY_COMPONENT_ID")
        ids.add(component.component_id)
    matches = [component for component in inventory if component.component_id == projection.selected_component_id]
    if len(matches) != 1:
        raise ValueError("MANIFEST_COMPONENT_ID_NOT_UNIQUE")
    component = matches[0]
    expected = (component.name, component.version, component.manifest_runtime_revision, component.implementation_digest)
    actual = (projection.name, projection.version, projection.revision, projection.implementation_digest)
    if any(not value or value == "NOT_OBSERVED" for value in expected + actual):
        raise ValueError("MANIFEST_RUNTIME_INPUT_NOT_OBSERVED")
    if expected != actual:
        raise ValueError("MANIFEST_RUNTIME_COMPONENT_MISMATCH")
    return component


def validate_processor_binding(payload: object, *, authenticator_verifier: AuthenticatorVerifier | None = None) -> ProcessorBindingValidation:
    if not isinstance(payload, dict):
        return ProcessorBindingValidation("FAIL", None, ("INVALID_ROOT",))
    if payload.get("schema") != "h3-b05-processor-binding.v1" or type(payload.get("schema_version")) is not int or payload.get("schema_version") != 1:
        return ProcessorBindingValidation("FAIL", None, ("UNSUPPORTED_PROCESSOR_BINDING_VERSION",))
    validated = validate_instance(payload, "h3-b05-processor-binding.v1")
    if validated.status != "VALID":
        return ProcessorBindingValidation("FAIL", None, ("PROCESSOR_SCHEMA_INVALID",))
    if payload["processor_load_policy"] != {"local_files_only": True, "trust_remote_code": False}:
        return ProcessorBindingValidation("FAIL", None, ("UNSAFE_PROCESSOR_LOAD_POLICY",))
    image = payload["image_contract"]
    if image["do_resize"]:
        return ProcessorBindingValidation("FAIL", None, ("RESIZE_SEMANTICS_UNRESOLVED",))
    if image["size"] is not None or image["resample"] != "NOT_APPLICABLE" or image["resample_vocabulary_status"] != "NOT_APPLICABLE":
        return ProcessorBindingValidation("FAIL", None, ("DISABLED_RESIZE_CONDITIONAL_MISMATCH",))
    if image["do_rescale"] and (not isinstance(image["rescale_factor"], (int, float)) or isinstance(image["rescale_factor"], bool) or not math_isfinite(image["rescale_factor"])):
        return ProcessorBindingValidation("FAIL", None, ("INVALID_RESCALE_FACTOR",))
    if not image["do_rescale"] and image["rescale_factor"] != "NOT_APPLICABLE":
        return ProcessorBindingValidation("FAIL", None, ("DISABLED_RESCALE_CONDITIONAL_MISMATCH",))
    tokenizer = payload["tokenizer_contract"]
    if not tokenizer["padding"] and tokenizer["pad_to_multiple_of"] is not None:
        return ProcessorBindingValidation("FAIL", None, ("DISABLED_PADDING_CONDITIONAL_MISMATCH",))
    components = payload["implementation_closure"]["components"]
    present: list[dict[str, object]] = []
    execution_ids: set[str] = set()
    for component in components.values():
        if component["presence"] == "ABSENT":
            if any(component[key] is not None for key in ("package_identity", "exact_version", "distribution_build_identity", "manifest_runtime_revision", "implementation_digest", "execution_evidence", "incomplete_reason")) or component["closure_status"] != "NOT_APPLICABLE" or component["use_state"] != "NOT_USED" or component["artifact_inventory"]:
                return ProcessorBindingValidation("FAIL", None, ("ABSENT_COMPONENT_CONDITIONAL_MISMATCH",))
            continue
        present.append(component)
        for field in ("package_identity", "exact_version", "distribution_build_identity"):
            if not isinstance(component[field], str) or not component[field]:
                return ProcessorBindingValidation("FAIL", None, ("PRESENT_COMPONENT_FIELD_MISSING",))
        if not isinstance(component["implementation_digest"], str) or not _HEX.fullmatch(component["implementation_digest"]):
            return ProcessorBindingValidation("FAIL", None, ("PRESENT_COMPONENT_DIGEST_INVALID",))
        if component["use_state"] != "USED":
            return ProcessorBindingValidation("NOT_OBSERVED", None, ("PRESENT_COMPONENT_USE_NOT_OBSERVED",))
        if component["closure_status"] == "EXACT_VERSION_FALLBACK_INCOMPLETE":
            return ProcessorBindingValidation("NOT_OBSERVED", None, ("EXACT_VERSION_FALLBACK_INCOMPLETE",))
        envelope = component["execution_evidence"]
        if envelope is not None:
            auth = envelope.get("authenticator")
            if envelope.get("schema") != "b05-same-execution-evidence.v1" or not isinstance(envelope.get("execution_id"), str) or not envelope["execution_id"] or envelope.get("use_state") != "USED" or not isinstance(auth, dict) or set(auth) != {"scheme", "key_id", "signature"}:
                return ProcessorBindingValidation("FAIL", None, ("EXECUTION_ENVELOPE_INVALID",))
            if any(envelope.get(k) != component.get(field) for k, field in (("package_identity","package_identity"),("exact_version","exact_version"),("distribution_build_identity","distribution_build_identity"))):
                return ProcessorBindingValidation("FAIL", None, ("EXECUTION_ENVELOPE_MISMATCH",))
            try:
                base64.urlsafe_b64decode(auth["signature"] + "=" * (-len(auth["signature"]) % 4))
            except (TypeError, ValueError):
                return ProcessorBindingValidation("FAIL", None, ("EXECUTION_SIGNATURE_ENCODING_INVALID",))
            expected_inventory_digest = _component_inventory_digest(component["artifact_inventory"])
            if envelope.get("artifact_inventory_digest") != expected_inventory_digest:
                return ProcessorBindingValidation("FAIL", None, ("ARTIFACT_INVENTORY_DIGEST_MISMATCH",))
            execution_ids.add(envelope["execution_id"])
        if component["closure_status"] != "CLOSURE_COMPLETE" or component["execution_evidence"] is None:
            continue
    if len(execution_ids) > 1:
        return ProcessorBindingValidation("FAIL", None, ("EXECUTION_ID_MISMATCH",))
    for key, component_key in _RUNTIME_MAP.items():
        component = components[component_key]
        observed = payload["runtime_compatibility"][key]
        if component["presence"] == "ABSENT" and observed is not None:
            return ProcessorBindingValidation("FAIL", None, ("RUNTIME_VERSION_MISMATCH",))
        if component["presence"] == "PRESENT" and observed != component["exact_version"]:
            return ProcessorBindingValidation("FAIL", None, ("RUNTIME_VERSION_MISMATCH",))
    if payload["runtime_compatibility"]["python"] is not None:
        return ProcessorBindingValidation("FAIL", None, ("PYTHON_VERSION_SOURCE_NOT_AUTHORIZED",))
    projection = payload["implementation_closure"]["manifest_runtime_projection"]
    selected = components.get(projection["selected_component_id"])
    if selected is None or selected["presence"] != "PRESENT" or selected["manifest_runtime_revision"] != projection["revision"] or selected["implementation_digest"] != projection["implementation_digest"] or selected["exact_version"] != projection["version"]:
        return ProcessorBindingValidation("FAIL", None, ("MANIFEST_RUNTIME_PROJECTION_MISMATCH",))
    if authenticator_verifier is None or not present or any(component["closure_status"] != "CLOSURE_COMPLETE" for component in present):
        return ProcessorBindingValidation("NOT_OBSERVED", record_digest("processor_binding", payload), ("AUTHENTICATED_CLOSURE_NOT_OBSERVED", "PYTHON_VERSION_NOT_OBSERVED"))
    return ProcessorBindingValidation("NOT_OBSERVED", record_digest("processor_binding", payload), ("AUTHENTICATOR_VERIFIER_CONTRACT_NOT_GOVERNED",))


def _component_inventory_digest(inventory: list[dict[str, object]]) -> str:
    paths = [item.get("relative_path") for item in inventory]
    if any(not isinstance(path, str) or not path for path in paths) or len(paths) != len(set(paths)) or paths != sorted(paths):
        return ""
    if any(type(item.get("byte_size")) is not int or item["byte_size"] < 0 or not isinstance(item.get("sha256"), str) or not _HEX.fullmatch(item["sha256"]) for item in inventory):
        return ""
    return hashlib.sha256(b"b05:artifact-inventory:v1\n" + canonical_json_bytes(inventory)).hexdigest()


def math_isfinite(value: int | float) -> bool:
    import math
    return math.isfinite(value)
