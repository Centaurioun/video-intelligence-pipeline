"""Dependency-free, verification-local checks of bounded T2 refusal invariants."""

import copy
import datetime
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "docs/agent-runs/run-20261005-h3-b05-trust-license-implementation"
SCHEMA = json.loads((RUN / "source-trust-root.schema.json").read_text())
RECORD = json.loads((RUN / "source-trust-root-record.json").read_text())


def matches_type(value, expected):
    tests = {"object": lambda x: isinstance(x, dict), "array": lambda x: isinstance(x, list),
             "string": lambda x: isinstance(x, str), "boolean": lambda x: isinstance(x, bool),
             "integer": lambda x: isinstance(x, int) and not isinstance(x, bool),
             "number": lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
             "null": lambda x: x is None}
    expected = expected if isinstance(expected, list) else [expected]
    return any(tests[t](value) for t in expected)


def valid(value, rule, root=SCHEMA):
    """Evaluate the keywords used by this schema, without installing a validator."""
    if "$ref" in rule:
        target = root
        for part in rule["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        return valid(value, target, root)
    if "type" in rule and not matches_type(value, rule["type"]):
        return False
    if "const" in rule and value != rule["const"]:
        return False
    if "enum" in rule and value not in rule["enum"]:
        return False
    if "pattern" in rule and isinstance(value, str) and not re.search(rule["pattern"], value):
        return False
    if rule.get("format") == "date-time" and value is not None:
        try:
            datetime.datetime.fromisoformat(value.removesuffix("Z") + "+00:00" if value.endswith("Z") else value)
        except (ValueError, AttributeError):
            return False
    if isinstance(value, dict):
        if not set(rule.get("required", [])).issubset(value):
            return False
        if rule.get("additionalProperties") is False and set(value) - set(rule.get("properties", {})):
            return False
        for key, child_rule in rule.get("properties", {}).items():
            if key in value and not valid(value[key], child_rule, root):
                return False
    if isinstance(value, list):
        if len(value) < rule.get("minItems", 0):
            return False
        if rule.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in value}) != len(value):
            return False
        if "items" in rule and any(not valid(x, rule["items"], root) for x in value):
            return False
        for sub in rule.get("allOf", []):
            if "contains" in sub and not any(valid(x, sub["contains"], root) for x in value):
                return False
            if "contains" not in sub and not valid(value, sub, root):
                return False
    if "allOf" in rule and not isinstance(value, list):
        if any(not valid(value, sub, root) for sub in rule["allOf"]):
            return False
    if "oneOf" in rule and sum(valid(value, sub, root) for sub in rule["oneOf"]) != 1:
        return False
    return True


def accepts(value):
    return valid(value, SCHEMA)


probes = {
    "legitimate_pending_record": lambda x: x,
    "broader_purpose": lambda x: x.update(purpose="PRODUCTION_DEPLOYMENT"),
    "production_authority_true": lambda x: x["authority"].update(production=True),
    "deployment_authority_true": lambda x: x["authority"].update(deployment=True),
    "redistribution_authority_true": lambda x: x["authority"].update(redistribution=True),
    "download_authority_true": lambda x: x["authority"].update(absent_byte_download=True),
    "protected_media_authority_true": lambda x: x["authority"].update(protected_media=True),
    "malformed_revision": lambda x: x.update(immutable_revision="main"),
    "malformed_digest": lambda x: x["artifact_digest"].update(value="xyz"),
    "wildcard_candidate_binding": lambda x: x["candidate_identity"].update(candidate_id="*"),
    "historical_evidence_promoted_to_current": lambda x: x["acquisition_receipt"].update(
        evidence_time_scope="CURRENT_BYTE_VERIFICATION"),
    "cryptographic_publisher_claim": lambda x: x["non_claims"].remove("CRYPTOGRAPHIC_PUBLISHER_ATTESTATION"),
    "repository_namespace_sufficient": lambda x: x["repository"].update(namespace_alone_sufficient=True),
}

outcomes = {}
for name, mutate in probes.items():
    candidate = copy.deepcopy(RECORD)
    mutate(candidate)
    outcomes[name] = accepts(candidate) is (name == "legitimate_pending_record")

result = {"probe_type": "DEPENDENCY_FREE_T2_POLICY_INVARIANT_PROBES",
          "jsonschema_draft_2020_12_validator": "UNAVAILABLE_NOT_INSTALLED",
          "outcomes": outcomes,
          "all_pass": all(outcomes.values())}
target = Path(__file__).with_name("refusal-probes.json")
target.write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
if not result["all_pass"]:
    raise SystemExit(1)
