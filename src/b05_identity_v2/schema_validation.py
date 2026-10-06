"""Stable Draft 2020-12 validation against only the local v2 schema registry."""
from __future__ import annotations

import json
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Mapping

from .types import SchemaValidatorUnavailable, SchemaViolation, ValidationResult

_SCHEMA_DIR = Path(__file__).resolve().parents[2] / "schemas" / "b05-identity-processor-v2"
_SCHEMA_NAMES = {
    "b05-candidate-subject.v2": "subject-identity.v2.json",
    "h3-b05-processor-binding.v1": "processor-binding.v1.json",
    "h3-b05-source-trust-root-record.v2": "source-trust-root.v2.json",
    "h3-b05-license-disposition-record.v2": "license-disposition.v2.json",
    "b05-admission-candidate-identity.v2": "admission-candidate-identity.v2.json",
    "b05-owner-attestation.v2": "owner-attestation.v2.json",
    "b05-admission-gate-result.v2": "admission-gate-result.v2.json",
    "b05-admission-aggregation.v2": "admission-aggregation.v2.json",
    "b05-pre-identity-refusal.v2": "pre-identity-refusal.v2.json",
    "b05-identity-processor-preflight.v2": "identity-processor-preflight.v2.json",
    "b05-identity-processor-verifier-input.v2": "identity-processor-verifier-input.v2.json",
    "b05-identity-processor-verifier-result.v2": "identity-processor-verifier-result.v2.json",
    "b05-admission-preflight.v2": "admission-preflight.v2.json",
    "b05-admission-request.v2": "admission-request.v2.json",
    "b05-admission-result.v2": "admission-result.v2.json",
}


def validate_instance(instance: object, schema_id: str) -> ValidationResult:
    if schema_id not in _SCHEMA_NAMES:
        raise KeyError(f"unregistered schema ID: {schema_id}")
    try:
        from jsonschema import Draft202012Validator, FormatChecker
        installed_version = version("jsonschema")
    except (ImportError, PackageNotFoundError) as exc:
        raise SchemaValidatorUnavailable("jsonschema==4.26.0 is required for validation") from exc
    if installed_version != "4.26.0":
        raise SchemaValidatorUnavailable(f"jsonschema==4.26.0 required, found {installed_version}")
    schema = json.loads((_SCHEMA_DIR / _SCHEMA_NAMES[schema_id]).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    failures = tuple(sorted((SchemaViolation("SCHEMA_VIOLATION", tuple(e.absolute_path), tuple(e.absolute_schema_path), e.message) for e in validator.iter_errors(instance)), key=lambda x: (tuple(map(str, x.instance_path)), tuple(map(str, x.schema_path)))))
    return ValidationResult("INVALID" if failures else "VALID", schema_id, failures)
