"""Target 5: D-L-3 candidate_mechanisms + D-L-4 blocked_pre_attempt_state, and
SCHEMA <-> HAND-WRITTEN VALIDATOR agreement.

Every case is evaluated three ways:
  schema    -- schemas/gate2/preregistration.json via the lane's hand-written
               subset evaluator (jsonschema is NOT installed; see jsonschema_min)
  frozen    -- gate2.contracts._validate_preregistration_payload (SealedPreregistration path)
  full path -- gate2.preregistration.seal_preregistration (the public sealing API)
"""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from harness import emit, record, valid_payload  # noqa: E402

import jsonschema_min  # noqa: E402

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
SCHEMA = json.loads((REPO / "schemas/gate2/preregistration.json").read_text(encoding="utf-8"))


def schema_ok(payload):
    ok, why = jsonschema_min.validate(SCHEMA, payload)
    return ok, why


def frozen_ok(payload):
    from gate2.contracts import _validate_preregistration_payload
    try:
        _validate_preregistration_payload(copy.deepcopy(payload))
        return True, ""
    except BaseException as exc:  # noqa: BLE001
        return False, f"{type(exc).__name__}: {exc}"


def full_ok(payload):
    from gate2.preregistration import seal_preregistration
    try:
        seal_preregistration(copy.deepcopy(payload))
        return True, ""
    except BaseException as exc:  # noqa: BLE001
        return False, f"{type(exc).__name__}: {exc}"


def set_path(path, value):
    def mutate(payload):
        node = payload
        for part in path[:-1]:
            node = node[part]
        node[path[-1]] = value
    return mutate


def del_path(path):
    def mutate(payload):
        node = payload
        for part in path[:-1]:
            node = node[part]
        del node[path[-1]]
    return mutate


MECH = ["candidate_mechanisms", 0]
BLOCK = ["blocked_pre_attempt_state"]


def uppercase_metric_id_everywhere(payload):
    payload["metrics"][0]["metric_id"] = "QueryLatency"
    payload["threshold"]["metric_id"] = "QueryLatency"

CASES = [
    # (label, mutator, expectation)
    ("CM-01 valid single mechanism", None, "accept"),
    ("CM-02 empty list (documented legal)", set_path(["candidate_mechanisms"], []), "accept"),
    ("CM-03 non-list: object", set_path(["candidate_mechanisms"], {"mechanism_id": "m"}), "reject"),
    ("CM-04 non-list: string", set_path(["candidate_mechanisms"], "mechanism-a"), "reject"),
    ("CM-05 non-list: null", set_path(["candidate_mechanisms"], None), "reject"),
    ("CM-06 field missing (description)", del_path(MECH + ["description"]), "reject"),
    ("CM-07 unknown extra key", set_path(MECH + ["unknown"], True), "reject"),
    ("CM-08 empty-string mechanism_id", set_path(MECH + ["mechanism_id"], ""), "reject"),
    ("CM-09 whitespace-only mechanism_id", set_path(MECH + ["mechanism_id"], "   "), "reject"),
    ("CM-10 whitespace-only description", set_path(MECH + ["description"], " "), "reject"),
    ("CM-11 duplicate mechanism_id", set_path(["candidate_mechanisms"], [
        {"mechanism_id": "m", "cause_id": "c1", "addresses_metric_id": "query_latency", "description": "d1"},
        {"mechanism_id": "m", "cause_id": "c2", "addresses_metric_id": "query_latency", "description": "d2"},
    ]), "reject"),
    ("CM-12 non-string mechanism_id (int)", set_path(MECH + ["mechanism_id"], 1), "reject"),
    ("CM-13 item is null", set_path(["candidate_mechanisms"], [None]), "reject"),
    ("CM-14 addresses_metric_id not preregistered (documented looseness L-1)",
     set_path(MECH + ["addresses_metric_id"], "no-such-metric"), "accept"),
    ("CM-15 two distinct mechanisms", set_path(["candidate_mechanisms"], [
        {"mechanism_id": "m1", "cause_id": "c1", "addresses_metric_id": "query_latency", "description": "d1"},
        {"mechanism_id": "m2", "cause_id": "c2", "addresses_metric_id": "query_latency", "description": "d2"},
    ]), "accept"),
    ("CM-16 duplicate identical mechanism records", set_path(["candidate_mechanisms"], [
        {"mechanism_id": "m", "cause_id": "c", "addresses_metric_id": "query_latency", "description": "d"},
        {"mechanism_id": "m", "cause_id": "c", "addresses_metric_id": "query_latency", "description": "d"},
    ]), "reject"),
    ("BP-01 valid permitted=True", set_path(BLOCK, {"permitted": True, "reason": "r"}), "accept"),
    ("BP-02 valid permitted=False", set_path(BLOCK, {"permitted": False, "reason": "r"}), "accept"),
    ("BP-03 missing reason", del_path(BLOCK + ["reason"]), "reject"),
    ("BP-04 missing permitted", del_path(BLOCK + ["permitted"]), "reject"),
    ("BP-05 unknown extra key", set_path(BLOCK, {"permitted": True, "reason": "r", "extra": 1}), "reject"),
    ("BP-06 non-bool permitted: 'true'", set_path(BLOCK, {"permitted": "true", "reason": "r"}), "reject"),
    ("BP-07 non-bool permitted: 1", set_path(BLOCK, {"permitted": 1, "reason": "r"}), "reject"),
    ("BP-08 non-bool permitted: null", set_path(BLOCK, {"permitted": None, "reason": "r"}), "reject"),
    ("BP-09 empty reason", set_path(BLOCK, {"permitted": True, "reason": ""}), "reject"),
    ("BP-10 whitespace-only reason", set_path(BLOCK, {"permitted": True, "reason": "   "}), "reject"),
    ("BP-11 non-string reason (int)", set_path(BLOCK, {"permitted": True, "reason": 5}), "reject"),
    ("BP-12 not an object: list", set_path(BLOCK, []), "reject"),
    # --- pre-existing closed-contract fields, same divergence sweep --------
    ("XX-01 schema_version const '1.0' vs '9.9'", set_path(["schema_version"], "9.9"), "reject"),
    ("XX-02 preregistration_id pattern (uppercase/space)",
     set_path(["preregistration_id"], "Prereg Baseline 1"), "reject"),
    ("XX-03 metric_id pattern (uppercase, both id sites)",
     uppercase_metric_id_everywhere, "reject"),
    ("XX-04 dimension_bounds key pattern ('9rows')",
     set_path(["dimension_bounds"], {"9rows": {"minimum": 1, "maximum": 2}}), "reject"),
    ("XX-05 resource_bounds key pattern ('max seconds')",
     set_path(["resource_bounds"], {"max seconds": 30}), "reject"),
    ("XX-06 fixture_digests key pattern (empty key)",
     set_path(["fixture_digests"], {"": "2" * 64}), "reject"),
    ("XX-07 identifier value non-string (seed ok, attempt id int)",
     set_path(["expected_attempt_ids"], ["attempt-1", 2, "attempt-3"]), "reject"),
    ("XX-08 threshold.metric_id not preregistered",
     set_path(["threshold", "metric_id"], "other_metric"), "reject"),
    ("XX-09 dimension bounds maximum < minimum",
     set_path(["dimension_bounds"], {"rows": {"minimum": 10, "maximum": 1}}), "reject"),
    ("XX-10 fresh_process_requirements missing an expected attempt",
     set_path(["fresh_process_requirements"], {"attempt-1": True}), "reject"),
    ("XX-11 metrics array with duplicate identical objects",
     set_path(["metrics"], [valid_payload()["metrics"][0]] * 2), "reject"),
    ("XX-12 execution_digest pattern (truncated)",
     set_path(["execution_digest"], "abc"), "reject"),
    ("XX-13 execution_commit pattern (not 40 hex)",
     set_path(["execution_commit"], "not-a-sha"), "reject"),
    ("XX-14 artifact_policy_refs missing a governed type",
     set_path(["artifact_policy_refs"], {"preregistration": {"decision": "ALLOW", "decision_id": "p"}}), "reject"),
    ("XX-15 identity map NOT_OBSERVED object (documented legal)",
     set_path(["environment_identity"], {"platform": {"availability": "NOT_OBSERVED", "reason": "no probe"}}), "accept"),
    ("XX-16 identity map NOT_OBSERVED with blank reason",
     set_path(["environment_identity"], {"platform": {"availability": "NOT_OBSERVED", "reason": "  "}}), "reject"),
]

rows = []
for label, mutate, expectation in CASES:
    payload = valid_payload()
    if mutate is not None:
        mutate(payload)
    s_ok, s_why = schema_ok(payload)
    f_ok, f_why = frozen_ok(payload)
    p_ok, p_why = full_ok(payload)
    diverges = (s_ok != f_ok) or (s_ok != p_ok) or (f_ok != p_ok)
    rows.append({
        "case": label,
        "expectation": expectation,
        "schema": [s_ok, s_why],
        "frozen_validator": [f_ok, f_why],
        "full_seal_path": [p_ok, p_why],
        "diverges": diverges,
        "validator_weaker_than_schema": (not s_ok) and p_ok,
        "validator_stricter_than_schema": s_ok and (not p_ok),
        "expectation_met_by_schema": (s_ok == (expectation == "accept")),
        "expectation_met_by_full_path": (p_ok == (expectation == "accept")),
    })

for row in rows:
    verdict = "HOLDS"
    if row["validator_weaker_than_schema"]:
        verdict = "DIVERGENCE_UNDER_VALIDATION"
    elif row["diverges"]:
        verdict = "DIVERGENCE_validator_stricter"
    elif not row["expectation_met_by_full_path"]:
        verdict = "DEFECT_expectation_unmet"
    record(row["case"], row["expectation"],
           json.dumps({"schema": row["schema"], "frozen": row["frozen_validator"],
                       "full": row["full_seal_path"]}, sort_keys=True),
           verdict)

def seal_and_verify(payload):
    from gate2.preregistration import seal_preregistration, verify_preregistration
    sealed = seal_preregistration(copy.deepcopy(payload))
    check = verify_preregistration(sealed)
    return sealed.digest, check.validity.value, list(check.reasons)


for row in rows:
    if not row["validator_weaker_than_schema"]:
        continue
    payload = valid_payload()
    mutator = dict((c[0], c[1]) for c in CASES)[row["case"]]
    if mutator is not None:
        mutator(payload)
    try:
        digest, validity, reasons = seal_and_verify(payload)
        row["seal_verify"] = {"digest": digest, "validity": validity, "reasons": reasons}
    except BaseException as exc:  # noqa: BLE001
        row["seal_verify"] = f"{type(exc).__name__}: {exc}"

under = [r for r in rows if r["validator_weaker_than_schema"]]
stricter = [r for r in rows if r["validator_stricter_than_schema"]]
full_doc = {
    "probe_file": "p5_fields_schema.py",
    "results": rows,
    "summary": {
        "cases": len(rows),
        "validator_weaker_than_schema": [r["case"] for r in under],
        "validator_stricter_than_schema": [r["case"] for r in stricter],
        "expectation_unmet_by_schema": [r["case"] for r in rows if not r["expectation_met_by_schema"]],
        "expectation_unmet_by_full_path": [r["case"] for r in rows if not r["expectation_met_by_full_path"]],
        "evaluator_caveat": "schema side uses jsonschema_min.py (hand-written subset), NOT the official jsonschema library",
    },
}
Path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p5_fields_schema.out.json")).write_text(
    json.dumps(full_doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
for row in rows:
    print(f"{row['case'][:56]:58s} schema={'OK ' if row['schema'][0] else 'REJ'} "
          f"frozen={'OK ' if row['frozen_validator'][0] else 'REJ'} "
          f"full={'OK ' if row['full_seal_path'][0] else 'REJ'} diverges={row['diverges']} "
          f"expect={row['expectation']}")
print(f"# p5_fields_schema.py: {len(rows)} cases, under-validation={len(under)}, "
      f"validator-stricter={len(stricter)}")
print(f"# under-validation (validator weaker than schema): {[r['case'] for r in under]}")
print(f"# validator-stricter (schema under-specified): {[r['case'] for r in stricter]}")
sys.exit(0)
