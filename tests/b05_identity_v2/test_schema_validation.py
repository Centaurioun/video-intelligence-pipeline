import json
from pathlib import Path

from b05_identity_v2.schema_validation import validate_instance
from b05_identity_v2.types import SchemaValidatorUnavailable

ROOT = Path(__file__).resolve().parents[2] / "schemas" / "b05-identity-processor-v2"
SCHEMAS = sorted(ROOT.glob("*.json"))


def _sample(schema, root=None):
    root = root or schema
    if "$ref" in schema:
        target = schema["$ref"]
        if target.startswith("#/$defs/"):
            schema = root["$defs"][target.rsplit("/", 1)[1]]
        else:
            raise AssertionError(f"external reference is forbidden: {target}")
    if "oneOf" in schema:
        base = {key: _sample(value, root) for key, value in schema.get("properties", {}).items() if key in schema.get("required", [])}
        branch = _sample(schema["oneOf"][0], root)
        if isinstance(base, dict) and isinstance(branch, dict):
            base.update(branch)
            return base
        return branch
    if "anyOf" in schema:
        return _sample(schema["anyOf"][0], root)
    if "const" in schema:
        return schema["const"]
    if "enum" in schema:
        return schema["enum"][0]
    if "allOf" in schema and schema.get("type") != "array":
        combined = {key: _sample(value, root) for key, value in schema.get("properties", {}).items() if key in schema.get("required", [])}
        for branch in schema["allOf"]:
            if "if" in branch and "then" in branch:
                condition = branch["if"].get("properties", {})
                matches = all(combined.get(key) == rule.get("const") for key, rule in condition.items())
                if matches:
                    for key, rule in branch["then"].get("properties", {}).items():
                        combined[key] = _sample(rule, root)
                    nested = branch["then"].get("if")
                    if nested:
                        nested_matches = all(combined.get(key) == rule.get("const") for key, rule in nested.get("properties", {}).items())
                        selected = branch["then"].get("then" if nested_matches else "else", {})
                        for key, rule in selected.get("properties", {}).items():
                            combined[key] = _sample(rule, root)
            else:
                extra = _sample(branch, root)
                if isinstance(extra, dict): combined.update(extra)
        return combined
    if "properties" in schema:
        return {key: _sample(value, root) for key, value in schema.get("properties", {}).items() if key in schema.get("required", [])}
    typ = schema.get("type")
    if isinstance(typ, list):
        typ = next((v for v in typ if v != "null"), "null")
    if typ == "object":
        return {key: _sample(value, root) for key, value in schema.get("properties", {}).items() if key in schema.get("required", [])}
    if typ == "array":
        count = schema.get("minItems", 0)
        item_schema = schema.get("items", {})
        if schema.get("allOf"):
            required_values = [branch["contains"]["const"] for branch in schema["allOf"] if isinstance(branch, dict) and "contains" in branch and "const" in branch["contains"]]
            if required_values:
                return required_values
        if schema.get("uniqueItems") and isinstance(item_schema.get("enum"), list):
            return item_schema["enum"][:count]
        return [_sample(item_schema, root) for _ in range(count)]
    if typ == "string":
        if schema.get("format") == "date-time":
            return "2026-01-01T00:00:00Z"
        if schema.get("format") == "date":
            return "2026-01-01"
        if schema.get("pattern", "").startswith("^h3-b05-source-trust-root-"):
            return "h3-b05-source-trust-root-synthetic-record"
        if schema.get("pattern", "").startswith("^license-disposition:"):
            return "license-disposition:synthetic/demo@" + "a" * 40 + ":record"
        pattern = schema.get("pattern", "")
        if "[0-9a-f]{64}" in pattern:
            return "a" * 64
        if "[0-9a-f]{40}" in pattern:
            return "a" * 40
        return "x"
    if typ == "integer":
        return max(schema.get("minimum", 1), 1)
    if typ == "number":
        return 1.0
    if typ == "boolean":
        return True
    return None


def test_every_registered_schema_accepts_and_rejects_representative_instances():
    assert len(SCHEMAS) == 15
    for path in SCHEMAS:
        schema = json.loads(path.read_text())
        name = path.stem
        instance = _sample(schema)
        valid = validate_instance(instance, schema["title"])
        assert valid.status == "VALID", (name, valid.errors)
        invalid = dict(instance)
        invalid["unexpected_key"] = True
        assert validate_instance(invalid, schema["title"]).status == "INVALID", name


def test_unknown_schema_id_is_not_resolved_from_untrusted_input():
    try:
        validate_instance({}, "https://attacker.invalid/schema")
    except KeyError:
        assert True
    else:
        raise AssertionError("unregistered schema ID accepted")


def test_integer_schema_rejects_boolean():
    schema = json.loads((ROOT / "processor-binding.v1.json").read_text())
    instance = _sample(schema)
    instance["schema_version"] = True
    result = validate_instance(instance, "h3-b05-processor-binding.v1")
    assert result.status == "INVALID"


def _owner_attestation(status="APPROVED_FOR_EXACT_LOCAL_PURPOSE"):
    schema = json.loads((ROOT / "owner-attestation.v2.json").read_text())
    instance = _sample(schema)
    instance["status"] = status
    instance["decision_timestamp_utc"] = None if status in {"PENDING", "UNRESOLVED"} else "2026-01-01T00:00:00Z"
    return instance


def test_approved_attestation_requires_timestamp():
    value = _owner_attestation(); value["decision_timestamp_utc"] = None
    assert validate_instance(value, "b05-owner-attestation.v2").status == "INVALID"


def test_approved_attestation_requires_authority_ref():
    value = _owner_attestation(); value.pop("owner_decision_ref")
    assert validate_instance(value, "b05-owner-attestation.v2").status == "INVALID"


def test_declined_attestation_requires_timestamp():
    value = _owner_attestation("DECLINED"); value["decision_timestamp_utc"] = None
    assert validate_instance(value, "b05-owner-attestation.v2").status == "INVALID"


def test_declined_attestation_requires_authority_ref():
    value = _owner_attestation("DECLINED"); value.pop("owner_decision_ref")
    assert validate_instance(value, "b05-owner-attestation.v2").status == "INVALID"


def test_revoked_attestation_requires_timestamp():
    value = _owner_attestation("REVOKED"); value["decision_timestamp_utc"] = None
    assert validate_instance(value, "b05-owner-attestation.v2").status == "INVALID"


def test_revoked_attestation_requires_authority_ref():
    value = _owner_attestation("REVOKED"); value.pop("owner_decision_ref")
    assert validate_instance(value, "b05-owner-attestation.v2").status == "INVALID"


def test_pending_attestation_allows_null_timestamp():
    assert validate_instance(_owner_attestation("PENDING"), "b05-owner-attestation.v2").status == "VALID"


def test_unresolved_attestation_allows_null_timestamp():
    assert validate_instance(_owner_attestation("UNRESOLVED"), "b05-owner-attestation.v2").status == "VALID"


def test_pending_attestation_accepts_valid_timestamp():
    value = _owner_attestation("PENDING"); value["decision_timestamp_utc"] = "2026-01-01T00:00:00Z"
    assert validate_instance(value, "b05-owner-attestation.v2").status == "VALID"


def test_unresolved_attestation_accepts_valid_timestamp():
    value = _owner_attestation("UNRESOLVED"); value["decision_timestamp_utc"] = "2026-01-01T00:00:00Z"
    assert validate_instance(value, "b05-owner-attestation.v2").status == "VALID"


def test_attestation_rejects_unknown_key():
    value = _owner_attestation(); value["unexpected"] = True
    assert validate_instance(value, "b05-owner-attestation.v2").status == "INVALID"


def test_all_utc_timestamp_fields_reject_non_utc_offsets_and_accept_zero_offset():
    targets=[("owner-attestation.v2.json","b05-owner-attestation.v2","decision_timestamp_utc"),
             ("source-trust-root.v2.json","h3-b05-source-trust-root-record.v2","decision_timestamp_utc"),
             ("admission-gate-result.v2.json","b05-admission-gate-result.v2","evaluated_at_utc"),
             ("admission-aggregation.v2.json","b05-admission-aggregation.v2","evaluated_at_utc")]
    for filename,schema_id,field in targets:
        schema=json.loads((ROOT/filename).read_text()); sample=_sample(schema)
        sample[field]="2026-01-01T01:00:00+01:00"
        assert validate_instance(sample,schema_id).status=="INVALID", (filename,"non-UTC offset accepted")
        sample[field]="2026-01-01T00:00:00+00:00"
        assert validate_instance(sample,schema_id).status=="VALID", (filename,"UTC zero offset rejected")


def test_gate_rejects_unknown_check_key():
    schema = json.loads((ROOT / "admission-gate-result.v2.json").read_text())
    value = _sample(schema); value["checks"]["unexpected"] = True
    assert validate_instance(value, "b05-admission-gate-result.v2").status == "INVALID"


def test_format_checker_rejects_invalid_timestamp():
    value = _owner_attestation(); value["decision_timestamp_utc"] = "not-a-timestamp"
    assert validate_instance(value, "b05-owner-attestation.v2").status == "INVALID"


def test_pinned_validator_version_is_available():
    from importlib.metadata import version
    assert version("jsonschema") == "4.26.0"
