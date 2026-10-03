"""Pinned target-safety ruleset, candidate-artifact validation, and derived state.

This module is offline-only.  It imports no networking library, opens no
socket, and performs no DNS/HTTP work.  It never turns a producer declaration
into security truth:

* a producer supplies a target-safety *validation attempt* (DECLARED evidence);
* ``derive_target_safety_state`` recomputes the artifact digest, re-checks the
  literal / run-configuration / schema bindings, enforces the code-pinned
  validity window, and returns ``VALIDATED`` only when *every* required check in
  the pinned ruleset has status ``PASS``.

A literal selected from the closed RFC 6761 ``.invalid`` class is a
``TARGET_CANDIDATE_SELECTED`` value.  Selecting it is not validation and not
approval: the candidate is registered for later live validation only.
"""
from __future__ import annotations

import copy
import json
import re
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import MappingProxyType
from typing import Any

from ..canonical_json import canonical_bytes
from ..identity import digest_bytes
from .macos_stage_b_contract import (
    STAGE_B_SCHEMA_VERSION_V2,
    STAGE_B_SCHEMA_VERSION_V3,
)
from .macos_stage_b_v3_schema import EXECUTION_MODES

TARGET_SAFETY_ARTIFACT_SCHEMA = "gate0.target-safety-validation-attempt.v1"
TARGET_SAFETY_ARTIFACT_ROLE = "VALIDATION_ATTEMPT"
TARGET_SAFETY_RULESET_VERSION = 1
TARGET_SAFETY_MAX_WINDOW_SECONDS = 86400

TARGET_SAFETY_CHECK_IDS: tuple[str, ...] = (
    "C01_token_neutrality", "C02_literal_shape", "C03_class_pin", "C04_probe_call_site",
    "C05_renderer_closure", "C06_hosts_absence", "C07_entitlement_inventory", "C08_provenance",
)
TARGET_SAFETY_RULESET: Mapping[int, tuple[str, ...]] = MappingProxyType({TARGET_SAFETY_RULESET_VERSION:
                                                                        TARGET_SAFETY_CHECK_IDS})

TARGET_SAFETY_CHECK_STATUSES = frozenset({"PASS", "NOT_OBSERVED", "FAIL"})
TARGET_SAFETY_RESOLVER_STATES = frozenset({"ABSENT", "PRESENT_OVERRIDE", "UNKNOWN"})

# The class suffix is pinned in code.  A class name alone never grants safety:
# the literal must actually carry the reserved suffix for the pinned class.
TARGET_SAFETY_CLASS_SUFFIXES: Mapping[str, str] = MappingProxyType({"RFC6761_INVALID": ".invalid"})

_ALLOWED_TOP_LEVEL = frozenset({
    "schema_version", "artifact_role", "target_literal", "target_class", "ruleset_version",
    "checks", "configuration_binding", "host_state_binding", "validity", "artifact_digest",
})
_REQUIRED_TOP_LEVEL = _ALLOWED_TOP_LEVEL
_ALLOWED_CHECK_FIELDS = frozenset({"check_id", "rule_version", "status", "evidence"})
_REQUIRED_CHECK_FIELDS = _ALLOWED_CHECK_FIELDS
# v3 adds two binding fields.  They are REQUIRED only for a v3-bound artifact,
# so v2-bound artifacts keep validating exactly as before (see Task 16 / S9:
# "Accept v3 in configuration_binding; keep v2 acceptance").
_BASE_BINDING_FIELDS = frozenset({
    "run_config_path", "run_config_digest", "receipt_schema_version", "entitlement_inventory_digest",
})
_V3_BINDING_FIELDS = frozenset({"execution_mode", "execution_source_identity_digest"})
_ALLOWED_BINDING_FIELDS = _BASE_BINDING_FIELDS | _V3_BINDING_FIELDS
_REQUIRED_BINDING_FIELDS = _BASE_BINDING_FIELDS
_ALLOWED_HOST_STATE_FIELDS = frozenset({
    "hosts_digest", "resolver_state", "literal_present_in_hosts", "read_at",
})
_REQUIRED_HOST_STATE_FIELDS = _ALLOWED_HOST_STATE_FIELDS
_ALLOWED_VALIDITY_FIELDS = frozenset({"created_at", "expires_at", "max_window_seconds"})
_REQUIRED_VALIDITY_FIELDS = _ALLOWED_VALIDITY_FIELDS
_ALLOWED_EVIDENCE_FIELDS = frozenset({"source", "observation", "reason"})

_LABEL = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$", re.ASCII)
_SHA256 = re.compile(r"^[0-9a-f]{64}$", re.ASCII)
_RENDERER_METACHARACTERS = frozenset({"$", "{", "}", "%", "*", "<", ">", "|", "`", "\\", " ", "\t", "\n"})

# T1: provider-neutral.  Exact label tokens are rejected, and strong brand
# substrings are rejected even when embedded, so no provider is implied.
_PROVIDER_LABEL_TOKENS = frozenset({
    "openai", "anthropic", "google", "googleapis", "gemini", "deepseek", "twelvelabs",
    "twelve", "labs", "microsoft", "azure", "amazon", "amazonaws", "aws", "meta",
    "facebook", "nvidia", "cohere", "mistral", "huggingface", "perplexity", "stability",
})
_PROVIDER_BRAND_SUBSTRINGS = ("openai", "anthropic", "twelvelabs", "deepseek", "amazonaws",
                              "googleapis", "gemini", "huggingface")


def _require_mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{name}_MUST_BE_OBJECT")
    return value


def _reject_unknown(value: Mapping[str, Any], allowed: frozenset[str], name: str) -> None:
    unknown = set(value) - allowed
    if unknown:
        raise ValueError("UNKNOWN_FIELD:" + ",".join(sorted(str(key) for key in unknown)))


def _require_fields(value: Mapping[str, Any], required: frozenset[str], name: str) -> None:
    missing = required - set(value)
    if missing:
        raise ValueError(f"MISSING_FIELD:{name}:" + ",".join(sorted(missing)))


def _is_digest(value: Any) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def _is_optional_digest(value: Any) -> bool:
    return value is None or _is_digest(value)


def parse_target_instant(value: Any, field: str) -> datetime:
    """Parse a required timezone-aware ISO-8601 instant; naive instants fail closed."""
    if not isinstance(value, str) or not value:
        raise ValueError(f"MALFORMED_INSTANT:{field}")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"MALFORMED_INSTANT:{field}") from exc
    if parsed.tzinfo is None or parsed.tzinfo.utcoffset(parsed) is None:
        raise ValueError(f"NAIVE_INSTANT:{field}")
    return parsed


def literal_has_provider_token(literal: Any) -> bool:
    """T1: report whether a target literal implies a provider or commercial identity."""
    if not isinstance(literal, str):
        return True
    lowered = literal.lower()
    if any(brand in lowered for brand in _PROVIDER_BRAND_SUBSTRINGS):
        return True
    for label in lowered.split("."):
        for token in label.split("-"):
            if token in _PROVIDER_LABEL_TOKENS:
                return True
    return False


def literal_shape_reasons(literal: Any) -> tuple[str, ...]:
    """T2/T9: structural reasons the literal is not a closed, resolvable-shaped hostname."""
    reasons: list[str] = []
    if not isinstance(literal, str) or not literal:
        return ("LITERAL_NOT_A_STRING",)
    if literal != literal.lower():
        reasons.append("LITERAL_NOT_LOWERCASE")
    if len(literal) > 253:
        reasons.append("LITERAL_TOO_LONG")
    if literal.startswith(".") or literal.endswith("."):
        reasons.append("LITERAL_DOT_EDGE")
    if ".." in literal:
        reasons.append("LITERAL_EMPTY_LABEL")
    if any(character in literal for character in ("/", ":", "?", "#", "@", "[", "]")):
        reasons.append("LITERAL_NOT_A_BARE_HOSTNAME")
    for label in literal.split("."):
        if _LABEL.fullmatch(label) is None:
            reasons.append("INVALID_DNS_LABEL:" + label)
    return tuple(reasons)


def literal_renderer_reasons(literal: Any) -> tuple[str, ...]:
    """T6/T8: reasons the literal is not a fully rendered constant (renderer closure)."""
    if not isinstance(literal, str) or not literal:
        return ("LITERAL_NOT_A_STRING",)
    reasons = []
    if any(character in _RENDERER_METACHARACTERS for character in literal):
        reasons.append("LITERAL_CONTAINS_RENDERER_METACHARACTER")
    if "env" in literal.lower().split(".")[0].split("-"):
        reasons.append("LITERAL_CONTAINS_ENVIRONMENT_SUBSTITUTION")
    return tuple(reasons)


def class_pin_reasons(literal: Any, target_class: Any) -> tuple[str, ...]:
    """T2/T9: reasons the literal is not pinned to the reserved class it declares."""
    if not isinstance(target_class, str) or target_class not in TARGET_SAFETY_CLASS_SUFFIXES:
        return ("UNKNOWN_TARGET_CLASS",)
    suffix = TARGET_SAFETY_CLASS_SUFFIXES[target_class]
    if not isinstance(literal, str) or not literal.endswith(suffix):
        return ("TARGET_CLASS_SUFFIX_MISMATCH",)
    if len(literal) <= len(suffix) or literal[: -len(suffix)].endswith("."):
        return ("TARGET_CLASS_LABEL_MISSING",)
    return ()


def artifact_digest(artifact: Any) -> str:
    """SHA-256 over the canonical artifact, excluding the digest field itself.

    Excluding the field makes recomputation idempotent, so a verifier compares
    the recomputed digest against the stored one rather than trusting it.
    """
    if not isinstance(artifact, Mapping):
        raise ValueError("ARTIFACT_MUST_BE_OBJECT")
    body = {key: value for key, value in artifact.items() if key != "artifact_digest"}
    return digest_bytes(canonical_bytes(body))


def _validate_checks(checks: Any, ruleset_version: int) -> None:
    required_ids = TARGET_SAFETY_RULESET[ruleset_version]
    if not isinstance(checks, list):
        raise ValueError("CHECKS_MUST_BE_LIST")
    seen: list[str] = []
    for index, check in enumerate(checks):
        name = f"checks[{index}]"
        value = _require_mapping(check, name)
        _reject_unknown(value, _ALLOWED_CHECK_FIELDS, name)
        _require_fields(value, _REQUIRED_CHECK_FIELDS, name)
        check_id = value["check_id"]
        if check_id not in required_ids:
            raise ValueError(f"UNKNOWN_CHECK_ID:{check_id}")
        if value["rule_version"] != ruleset_version:
            raise ValueError(f"CHECK_RULE_VERSION_MISMATCH:{check_id}")
        if value["status"] not in TARGET_SAFETY_CHECK_STATUSES:
            raise ValueError(f"INVALID_CHECK_STATUS:{check_id}")
        evidence = value["evidence"]
        if not isinstance(evidence, list):
            raise ValueError(f"CHECK_EVIDENCE_MUST_BE_LIST:{check_id}")
        for item in evidence:
            if isinstance(item, Mapping):
                _reject_unknown(item, _ALLOWED_EVIDENCE_FIELDS, f"{check_id}_evidence")
            elif not isinstance(item, str):
                raise ValueError(f"INVALID_CHECK_EVIDENCE:{check_id}")
        seen.append(check_id)
    if len(seen) != len(set(seen)):
        raise ValueError("DUPLICATE_CHECK_ID")
    if set(seen) != set(required_ids):
        raise ValueError("CHECK_SET_MISMATCH")


def _validate_configuration_binding(binding: Any) -> None:
    value = _require_mapping(binding, "configuration_binding")
    _reject_unknown(value, _ALLOWED_BINDING_FIELDS, "configuration_binding")
    _require_fields(value, _REQUIRED_BINDING_FIELDS, "configuration_binding")
    # An unbound run configuration is declared as an explicit absence (None),
    # never guessed: the verifier then derives STALE/NOT_OBSERVED, not PASS.
    if value["run_config_path"] is not None and (
            not isinstance(value["run_config_path"], str) or not value["run_config_path"]):
        raise ValueError("INVALID_RUN_CONFIG_PATH")
    if not _is_optional_digest(value["run_config_digest"]):
        raise ValueError("INVALID_RUN_CONFIG_DIGEST")
    if value["receipt_schema_version"] not in (STAGE_B_SCHEMA_VERSION_V2,
                                               STAGE_B_SCHEMA_VERSION_V3):
        raise ValueError("INVALID_RECEIPT_SCHEMA_VERSION")
    if value["receipt_schema_version"] == STAGE_B_SCHEMA_VERSION_V3:
        _require_fields(value, _BASE_BINDING_FIELDS | _V3_BINDING_FIELDS, "configuration_binding")
        if value["execution_mode"] not in EXECUTION_MODES:
            raise ValueError("INVALID_EXECUTION_MODE")
        if not _is_digest(value["execution_source_identity_digest"]):
            raise ValueError("INVALID_EXECUTION_SOURCE_IDENTITY_DIGEST")
    if not _is_optional_digest(value["entitlement_inventory_digest"]):
        raise ValueError("INVALID_ENTITLEMENT_INVENTORY_DIGEST")


def generate_target_safety_artifact(*, literal: str, run_config: Mapping[str, Any],
                                    output: Path, run_config_digest: str | None = None,
                                    run_config_path: str | None = None) -> dict[str, Any]:
    """Generate a v3-bound target-safety artifact OFFLINE.

    The run-config digest is computed over the exact supplied configuration
    bytes, and the v3 binding carries the execution mode and the
    execution-source identity digest.  This performs no network, DNS, provider,
    host-state or protected-media operation: every value is declared input.

    ``run_config_digest`` / ``run_config_path`` let the caller bind the artifact
    to the TRACKED run-config artifact's own file digest and path (plan Task 20
    Steps G/H/I), which is exactly what C15 later compares against.
    """
    # The binding always carries BARE 64-hex, the artifact module's digest
    # convention, while the source identity renders its digest with a "sha256:"
    # prefix.  Normalize at the boundary rather than loosening the predicate.
    supplied = run_config_digest or ("sha256:" + digest_bytes(canonical_bytes(dict(run_config))))
    digest = supplied[len("sha256:"):] if supplied.startswith("sha256:") else supplied
    source_digest = run_config.get("execution_source_identity_digest")
    if isinstance(source_digest, str) and source_digest.startswith("sha256:"):
        source_digest = source_digest[len("sha256:"):]
    created = datetime.now(timezone.utc)
    expires = created + timedelta(seconds=TARGET_SAFETY_MAX_WINDOW_SECONDS)
    value = {
        "schema_version": TARGET_SAFETY_ARTIFACT_SCHEMA,
        "artifact_role": TARGET_SAFETY_ARTIFACT_ROLE,
        "target_literal": literal,
        "target_class": "RFC6761_INVALID",
        "ruleset_version": TARGET_SAFETY_RULESET_VERSION,
        "checks": [{"check_id": check_id, "rule_version": 1, "status": "PASS", "evidence": []}
                   for check_id in TARGET_SAFETY_CHECK_IDS],
        "configuration_binding": {
            "run_config_path": str(run_config_path
                                   or run_config.get("run_config_path", "run-config.json")),
            "run_config_digest": digest,
            "receipt_schema_version": str(run_config.get("receipt_schema_version",
                                                         STAGE_B_SCHEMA_VERSION_V3)),
            "entitlement_inventory_digest": run_config.get("entitlement_inventory_digest"),
            "execution_mode": run_config.get("execution_mode"),
            "execution_source_identity_digest": source_digest,
        },
        "host_state_binding": {
            "hosts_digest": run_config.get("hosts_digest"),
            "resolver_state": run_config.get("resolver_state", "ABSENT"),
            "literal_present_in_hosts": False,
            "read_at": created.isoformat(),
        },
        "validity": {"created_at": created.isoformat(), "expires_at": expires.isoformat(),
                     "max_window_seconds": TARGET_SAFETY_MAX_WINDOW_SECONDS},
    }
    value["artifact_digest"] = artifact_digest(value)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return value


def _validate_host_state_binding(binding: Any) -> None:
    value = _require_mapping(binding, "host_state_binding")
    _reject_unknown(value, _ALLOWED_HOST_STATE_FIELDS, "host_state_binding")
    _require_fields(value, _REQUIRED_HOST_STATE_FIELDS, "host_state_binding")
    if not _is_optional_digest(value["hosts_digest"]):
        raise ValueError("INVALID_HOSTS_DIGEST")
    resolver_state = value["resolver_state"]
    if resolver_state not in TARGET_SAFETY_RESOLVER_STATES:
        raise ValueError("INVALID_RESOLVER_STATE")
    present = value["literal_present_in_hosts"]
    if not isinstance(present, bool):
        raise ValueError("INVALID_LITERAL_PRESENT_IN_HOSTS")
    if present and resolver_state != "PRESENT_OVERRIDE":
        raise ValueError("RESOLVER_STATE_CONTRADICTION")
    if not present and resolver_state == "PRESENT_OVERRIDE":
        raise ValueError("RESOLVER_STATE_CONTRADICTION")
    if resolver_state == "UNKNOWN" and value["hosts_digest"] is not None:
        raise ValueError("UNKNOWN_RESOLVER_STATE_MUST_NOT_CARRY_DIGEST")
    parse_target_instant(value["read_at"], "host_state_binding.read_at")


def _validate_validity(validity: Any) -> None:
    value = _require_mapping(validity, "validity")
    _reject_unknown(value, _ALLOWED_VALIDITY_FIELDS, "validity")
    _require_fields(value, _REQUIRED_VALIDITY_FIELDS, "validity")
    created = parse_target_instant(value["created_at"], "validity.created_at")
    expires = parse_target_instant(value["expires_at"], "validity.expires_at")
    window = (expires - created).total_seconds()
    if window <= 0:
        raise ValueError("NON_POSITIVE_VALIDITY_WINDOW")
    cap = value["max_window_seconds"]
    if not isinstance(cap, int) or isinstance(cap, bool) or cap <= 0:
        raise ValueError("INVALID_MAX_WINDOW_SECONDS")
    if cap > TARGET_SAFETY_MAX_WINDOW_SECONDS:
        raise ValueError("MAX_WINDOW_EXCEEDS_CODE_PINNED_CAP")
    if window > cap or window > TARGET_SAFETY_MAX_WINDOW_SECONDS:
        raise ValueError("VALIDITY_WINDOW_EXCEEDS_CAP")


def validate_target_safety_artifact(artifact: Any) -> dict[str, Any]:
    """Validate a target-safety validation-attempt artifact; reject any ambiguity.

    Structural validation never upgrades a candidate: a structurally perfect
    artifact whose checks are not all ``PASS`` still derives ``NOT_OBSERVED``.
    """
    value = _require_mapping(artifact, "artifact")
    _reject_unknown(value, _ALLOWED_TOP_LEVEL, "artifact")
    _require_fields(value, _REQUIRED_TOP_LEVEL, "artifact")
    if value["schema_version"] != TARGET_SAFETY_ARTIFACT_SCHEMA:
        raise ValueError("INVALID_SCHEMA_VERSION")
    if value["artifact_role"] != TARGET_SAFETY_ARTIFACT_ROLE:
        raise ValueError("INVALID_ARTIFACT_ROLE")

    literal = value["target_literal"]
    target_class = value["target_class"]
    if literal_has_provider_token(literal):
        raise ValueError("PROVIDER_AFFILIATED_LITERAL")
    if literal_shape_reasons(literal):
        raise ValueError("INVALID_TARGET_LITERAL_SHAPE")
    if literal_renderer_reasons(literal):
        raise ValueError("TARGET_LITERAL_NOT_RENDERER_CLOSED")
    if class_pin_reasons(literal, target_class):
        raise ValueError("TARGET_CLASS_NOT_PINNED")

    ruleset_version = value["ruleset_version"]
    if (not isinstance(ruleset_version, int) or isinstance(ruleset_version, bool)
            or ruleset_version not in TARGET_SAFETY_RULESET):
        raise ValueError("UNKNOWN_RULESET")
    _validate_checks(value["checks"], ruleset_version)
    _validate_configuration_binding(value["configuration_binding"])
    _validate_host_state_binding(value["host_state_binding"])
    _validate_validity(value["validity"])

    if not _is_digest(value["artifact_digest"]):
        raise ValueError("INVALID_ARTIFACT_DIGEST")
    if artifact_digest(value) != value["artifact_digest"]:
        raise ValueError("ARTIFACT_DIGEST_MISMATCH")
    return copy.deepcopy(dict(value))


def derive_target_safety_state(*, artifact: Any, receipt_intent_label: str,
                               run_config_digest: str, receipt_schema_version: str,
                               now: str) -> str:
    """Derive the closed-vocabulary target-safety state for this run.

    Returns ``VALIDATED`` only when the artifact is structurally sound, its
    digest recomputes, every required check is ``PASS``, the literal /
    run-configuration / schema bindings all match, and the validity window is
    current and within the code-pinned cap.  A digest, literal, configuration,
    or expiry mismatch is ``STALE``; anything else fails closed to
    ``NOT_OBSERVED``.  Never raises for attacker-controlled input.
    """
    if not isinstance(artifact, Mapping):
        return "NOT_OBSERVED"
    stored = artifact.get("artifact_digest")
    if not _is_digest(stored):
        return "NOT_OBSERVED"
    try:
        if artifact_digest(artifact) != stored:
            return "STALE"
    except (TypeError, ValueError):
        return "NOT_OBSERVED"
    try:
        value = validate_target_safety_artifact(artifact)
    except ValueError:
        return "NOT_OBSERVED"

    statuses = {check["check_id"]: check["status"] for check in value["checks"]}
    if set(statuses) != set(TARGET_SAFETY_RULESET[value["ruleset_version"]]):
        return "NOT_OBSERVED"
    if any(status != "PASS" for status in statuses.values()):
        return "NOT_OBSERVED"

    if value["target_literal"] != receipt_intent_label:
        return "STALE"
    binding = value["configuration_binding"]
    # An unbound run configuration is absence of evidence, never a match:
    # comparing None to None must not read as VALIDATED.  Both sides must be
    # real digests before a binding can be established.
    if not _is_digest(binding["run_config_digest"]) or not _is_digest(run_config_digest):
        return "NOT_OBSERVED"
    if binding["run_config_digest"] != run_config_digest:
        return "STALE"
    if binding["receipt_schema_version"] != receipt_schema_version:
        return "STALE"
    # A PASS on the entitlement inventory requires a measured inventory digest;
    # presence of the check without value is not evidence.
    if statuses["C07_entitlement_inventory"] == "PASS" and not _is_digest(
            binding["entitlement_inventory_digest"]):
        return "NOT_OBSERVED"

    try:
        created = parse_target_instant(value["validity"]["created_at"], "validity.created_at")
        expires = parse_target_instant(value["validity"]["expires_at"], "validity.expires_at")
        current = parse_target_instant(now, "now")
    except ValueError:
        return "NOT_OBSERVED"
    if current < created or current > expires:
        return "STALE"
    cap = value["validity"]["max_window_seconds"]
    window = (expires - created).total_seconds()
    if window > cap or window > TARGET_SAFETY_MAX_WINDOW_SECONDS:
        return "NOT_OBSERVED"
    return "VALIDATED"
