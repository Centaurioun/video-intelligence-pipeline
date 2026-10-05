"""Verification-local contract checks for the frozen T3 notice interface."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "docs/agent-runs/run-20261005-h3-b05-trust-license-implementation"
schema = json.loads((BASE / "license-disposition.schema.json").read_text())
record = json.loads((BASE / "license-disposition-record.json").read_text())
notice_schema = schema["$defs"]["notice"]
allowed = {"FULFILLED", "UNFULFILLED", "NOT_APPLICABLE"}


def valid(applicability, requirement_status, fulfillment_status):
    if fulfillment_status is not None and fulfillment_status not in allowed:
        return False
    if applicability == "NOT_APPLICABLE":
        return fulfillment_status == "NOT_APPLICABLE"
    if applicability == "APPLICABLE" and requirement_status == "OBSERVED":
        return fulfillment_status in {"FULFILLED", "UNFULFILLED"}
    return fulfillment_status is None

cases = {
    "applicable_fulfilled": valid("APPLICABLE", "OBSERVED", "FULFILLED"),
    "applicable_unfulfilled": valid("APPLICABLE", "OBSERVED", "UNFULFILLED"),
    "not_applicable_pair": valid("NOT_APPLICABLE", "NOT_APPLICABLE", "NOT_APPLICABLE"),
    "not_observed_rejected": not valid("APPLICABLE", "OBSERVED", "NOT_OBSERVED"),
    "unresolved_value_rejected": not valid("APPLICABLE", "UNRESOLVED", "UNRESOLVED"),
    "unresolved_null": valid("UNRESOLVED", "UNRESOLVED", None),
    "unresolved_never_implies_fulfilled": not valid("UNRESOLVED", "UNRESOLVED", "FULFILLED"),
    "known_unfulfilled_distinguishable_for_blocking": (
        "UNFULFILLED" in notice_schema["properties"]["fulfillment_status"]["oneOf"][1]["enum"]
        and "not fulfilled blocks" in record["required_notices"]["blocking_rule"]
    ),
}
assert all(cases.values()), cases

owner = schema["properties"]["owner_disposition"]
owner_fields = owner["required"]
owner_states = owner["properties"]["status"]["enum"]
approved = {
    "status": "APPROVED_FOR_EXACT_LOCAL_PURPOSE",
    "owner_decision_ref": "decision:synthetic",
    "owner_id": "owner:synthetic",
    "owner_authority_evidence_ref": "evidence:synthetic",
    "decision_timestamp_utc": "2026-10-05T12:00:00Z",
    "candidate_identity_sha256": "a" * 64,
    "purpose": "LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION",
}
assert len(owner_fields) == 7 and set(approved) == set(owner_fields)
assert approved["status"] in owner_states
assert re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?Z", approved["decision_timestamp_utc"])
assert re.fullmatch(owner["properties"]["decision_timestamp_utc"]["pattern"], approved["decision_timestamp_utc"])

candidate = schema["properties"]["candidate"]["allOf"]
assert record["candidate"]["candidate_identity_status"] == "NOT_OBSERVED"
assert record["candidate"]["candidate_identity_sha256"] is None
assert schema["properties"]["authority_boundary"]["properties"]["global_license_clearance"]["const"] is False
assert record["authority_boundary"]["global_license_clearance"] is False
assert record["training_data_rule"]["unknown_alone_blocks"] is False
assert "KNOWN_APPLICABLE_PROHIBITION" in record["training_data_rule"]["blocking_conditions"]
assert "A known applicable prohibition blocks this exact purpose." in record["known_restrictions"]["blocking_rule"]

# Hash/status relationship: matching forms accepted; mismatch or missing digest rejected.
def candidate_hash_valid(status, digest):
    return (status == "OBSERVED" and isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest)) or (status in {"NOT_OBSERVED", "UNRESOLVED"} and digest is None)

def owner_candidate_binding_matches(candidate_digest, owner_digest):
    return candidate_digest is not None and owner_digest == candidate_digest

cases["candidate_hash_mismatch_distinguishable"] = (
    not candidate_hash_valid("OBSERVED", None)
    and not candidate_hash_valid("NOT_OBSERVED", "a" * 64)
    and owner_candidate_binding_matches("a" * 64, "a" * 64)
    and not owner_candidate_binding_matches("a" * 64, "b" * 64)
)
assert cases["candidate_hash_mismatch_distinguishable"]
assert len(owner_states) == 5
print(json.dumps({"status": "PASS", "cases": cases, "owner_states": owner_states, "owner_fields": owner_fields}, indent=2))
