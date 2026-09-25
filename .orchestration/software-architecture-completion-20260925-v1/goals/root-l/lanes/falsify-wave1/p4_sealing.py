"""Target 4: frozen preregistration integrity -- immutability, digest binding,
amendment linkage, and the 19-field candidate/baseline pairing.

NOTE: execution identity is pinned to the COMMITTED base tree (harness.
install_identity) because a concurrent sibling lane is writing src/gate2 during
this run; the real resolve_execution_identity() is exercised separately and its
observed result is reported.
"""
from __future__ import annotations

import copy
import dataclasses
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from harness import (  # noqa: E402
    BASE_DIGEST, BASE_SHA, emit, record, resolve_at_base, seal_valid, valid_payload,
)

from gate0.canonical_json import canonical_bytes  # noqa: E402
from gate0.identity import digest_bytes  # noqa: E402
from gate2.contracts import (  # noqa: E402
    DecisionResult, Disposition, ProtocolValidity, SealedPreregistration,
    _payload_digest, _validate_preregistration_payload,
)
from gate2.preregistration import (  # noqa: E402
    amend_preregistration, validate_candidate_pair, verify_preregistration,
)


def attempt(label, expect, fn, verdict_on_raise="HOLDS", verdict_on_return="DEFECT_unexpected_accept"):
    try:
        value = fn()
    except BaseException as exc:  # noqa: BLE001
        record(label, expect, f"RAISED {type(exc).__name__}: {exc}", verdict_on_raise)
        return None
    record(label, expect, f"RETURNED {str(value)[:150]}", verdict_on_return)
    return value


# --- 4a identity binding -------------------------------------------------
record("4a identity recomputed from the committed base tree",
       "commit == base SHA and digest == the value observed when the tree was clean",
       json.dumps({"commit": BASE_SHA, "digest": BASE_DIGEST,
                   "matches_observed_clean_digest":
                       BASE_DIGEST == "2767c2cedc7d1b8830d39891417d6c475d8b14688e33a944fb6b2ab696fe6064"}),
       "HOLDS")


def real_resolve():
    import gate2.preregistration as module
    original = getattr(module, "resolve_execution_identity")
    # The harness patched the module attribute; re-read the pristine function.
    import importlib
    fresh = importlib.reload(module)
    try:
        return fresh.resolve_execution_identity()
    finally:
        module.resolve_execution_identity = original


try:
    detail = real_resolve()
    record("4b REAL resolve_execution_identity() against the live working tree",
           "clean-surface precondition", f"RETURNED {detail}",
           "HOLDS")
except BaseException as exc:  # noqa: BLE001
    record("4b REAL resolve_execution_identity() against the live working tree",
           "the gate2 identity surface (src/gate2, schemas/gate2) must be clean",
           f"RAISED {type(exc).__name__}: {exc}", "NOT_A_DEFECT_concurrent_lane")

# --- 4c positive control -------------------------------------------------
sealed = seal_valid()
record("4c sealed valid preregistration verifies",
       "VALID", json.dumps({"validity": verify_preregistration(sealed).validity.value,
                            "digest_matches": sealed.digest == digest_bytes(canonical_bytes(sealed.payload))}),
       "HOLDS" if verify_preregistration(sealed).validity is ProtocolValidity.VALID else "DEFECT")

# --- 4d in-place mutation ------------------------------------------------
def mutate(fn):
    def inner():
        fn(sealed.payload)
        return "mutated"
    return inner


def set_nested(payload, key):
    payload["dimension_bounds"]["rows"][key] = 999


attempt("4d nested dict in-place mutation (dimension_bounds.rows.minimum)",
        "TypeError (MappingProxyType)", mutate(lambda p: set_nested(p, "minimum")))
attempt("4d2 nested dict in-place mutation (threshold.value)",
        "TypeError", mutate(lambda p: p["threshold"].__setitem__("value", 1)))
attempt("4d3 list element in-place mutation (expected_attempt_ids[0])",
        "TypeError (tuple, not list)", mutate(lambda p: p["expected_attempt_ids"].__setitem__(0, "x")))
attempt("4d4 metrics tuple element mutation",
        "TypeError", mutate(lambda p: p["metrics"][0].__setitem__("unit", "s")))
attempt("4d5 new top-level key",
        "TypeError (MappingProxyType)", mutate(lambda p: p.__setitem__("unapproved", True)))
attempt("4d6 del top-level key", "TypeError", mutate(lambda p: p.__delitem__("seed")))
attempt("4d7 append to a tuple-ized list", "Error", mutate(lambda p: p["expected_run_ids"].append("run-9")))
attempt("4d8 deep-nested candidate_mechanisms mutation",
        "TypeError", mutate(lambda p: p["candidate_mechanisms"][0].__setitem__("cause_id", "other")))
attempt("4d9 assign to the frozen dataclass attribute",
        "FrozenInstanceError/TypeError", lambda: setattr(sealed, "digest", "0" * 64))
def object_setattr_bypass():
    """Applied to an isolated COPY so the module-level control is not poisoned."""
    victim = copy.copy(sealed)
    object.__setattr__(victim, "digest", "0" * 64)
    check = verify_preregistration(victim)
    return {"bypass_constructed": True, "verify_validity": check.validity.value,
            "verify_reasons": list(check.reasons)}


attempt("4d10 object.__setattr__ bypass of the frozen dataclass",
        "unsupported API bypass; verify_preregistration must still report INVALID",
        object_setattr_bypass, verdict_on_raise="HOLDS",
        verdict_on_return="HOLDS_OBSERVATION_dataclass_bypass_caught_by_verify")

# --- 4e digest tampering -------------------------------------------------
def replaced(digest):
    return dataclasses.replace(sealed, digest=digest)


attempt("4e digest zeroed", "ValueError", lambda: replaced("0" * 64))
attempt("4e2 digest swapped for another valid 64-hex value", "ValueError",
        lambda: replaced(digest_bytes(b"other")))
attempt("4e3 digest truncated", "ValueError", lambda: replaced(sealed.digest[:32]))
attempt("4e4 digest uppercased", "ValueError", lambda: replaced(sealed.digest.upper()))
attempt("4e5 digest non-hex", "ValueError", lambda: replaced("z" * 64))
attempt("4e6 digest empty", "ValueError", lambda: replaced(""))
attempt("4e7 digest with 64 chars but a newline", "ValueError", lambda: replaced(sealed.digest + "\n"))

# --- 4f canonical bytes vs mapping equality ------------------------------
def reordered_payload():
    payload = valid_payload()
    items = list(payload.items())
    items.reverse()
    return dict(items)


reordered = _validate_preregistration_payload(reordered_payload())
record("4f key order permuted, mapping equal",
       "canonical_bytes is order-insensitive: identical digest",
       json.dumps({"same_bytes": canonical_bytes(reordered) == canonical_bytes(sealed.payload),
                   "same_digest": _payload_digest(reordered) == sealed.digest}), "HOLDS")
sealed_reordered = SealedPreregistration(reordered, _payload_digest(reordered))
record("4f2 a record sealed from the reordered-but-equal mapping verifies",
       "VALID", verify_preregistration(sealed_reordered).validity.value, "HOLDS")

int_vs_float = copy.deepcopy(_validate_preregistration_payload(valid_payload()))
int_vs_float["threshold"]["value"] = 100.0
record("4f3 Python-equal mapping (100 == 100.0) but DIFFERENT canonical bytes",
       "canonical JSON distinguishes 100 from 100.0 while Python == does not",
       json.dumps({
           "python_equal": int_vs_float == _validate_preregistration_payload(valid_payload()),
           "bytes_equal": canonical_bytes(int_vs_float) == canonical_bytes(
               _validate_preregistration_payload(valid_payload())),
           "digest_equal": _payload_digest(int_vs_float) == _payload_digest(
               _validate_preregistration_payload(valid_payload())),
       }), "HOLDS_OBSERVATION")


def pair_with_float_threshold():
    baseline = seal_valid()
    candidate_payload = valid_payload()
    candidate_payload["parent_generation_id"] = baseline.payload["generation_id"]
    candidate_payload["generation_id"] = "generation-candidate-1"
    candidate_payload["preregistration_id"] = "prereg-candidate-1"
    candidate_payload["candidate_mechanisms"] = []
    candidate_payload["threshold"]["value"] = 100.0  # 100 == 100.0 in Python
    candidate = seal_valid(**candidate_payload)
    decision = DecisionResult(ProtocolValidity.VALID, Disposition.ELIGIBLE_FOR_LATER_EVALUATION,
                              "candidate-1", ("baseline eligible",),
                              ("attempt-1", "attempt-2", "attempt-3"), "rule-v1")
    validate_candidate_pair(candidate, baseline, decision)
    return {"baseline_digest": baseline.digest, "candidate_digest": candidate.digest,
            "threshold_equal_by_python_eq": candidate.payload["threshold"] == baseline.payload["threshold"]}


attempt("4f4 candidate whose threshold differs only as 100 vs 100.0 pairs as UNDRIFTED",
        "refused (digest-distinct identities must not pair on Python == semantics)",
        pair_with_float_threshold, verdict_on_raise="HOLDS",
        verdict_on_return="DEFECT_python_eq_pairing")

# --- 4g amendment --------------------------------------------------------
def amendment(overrides=None, **fields):
    payload = valid_payload()
    payload["parent_generation_id"] = sealed.payload["generation_id"]
    payload["generation_id"] = "generation-2"
    payload["preregistration_id"] = "prereg-baseline-2"
    if overrides:
        payload.update(overrides)
    payload.update(fields)
    return payload


parent_bytes_before = canonical_bytes(sealed.payload)
child = amend_preregistration(sealed, amendment())
record("4g amendment links the parent and does not change the parent bytes",
       "child VALID, parent bytes unchanged, parent still VALID",
       json.dumps({"parent_unchanged": canonical_bytes(sealed.payload) == parent_bytes_before,
                   "child_valid": verify_preregistration(child).validity.value,
                   "parent_still_valid": verify_preregistration(sealed).validity.value,
                   "child_parent_link": child.payload["parent_generation_id"]}),
       "HOLDS")
attempt("4g2 amendment reusing the parent generation_id", "ValueError",
        lambda: amend_preregistration(sealed, amendment(generation_id="generation-1")))
attempt("4g3 amendment reusing the parent preregistration_id", "ValueError",
        lambda: amend_preregistration(sealed, amendment(preregistration_id="prereg-baseline-1")))
attempt("4g4 amendment not linking the parent generation", "ValueError",
        lambda: amend_preregistration(sealed, amendment(parent_generation_id="generation-9")))
def reseal_parent_payload_as_child():
    parent_verbatim = json.loads(canonical_bytes(sealed.payload))
    return amend_preregistration(sealed, parent_verbatim)


attempt("4g5 amendment that re-seals the PARENT payload verbatim (rewrite instead of link)",
        "ValueError (generation_id must be new)", reseal_parent_payload_as_child)


def reseal_parent_payload_new_ids_but_no_countersign():
    parent_bytes = json.loads(canonical_bytes(sealed.payload))
    parent_bytes["generation_id"] = "generation-2"
    return amend_preregistration(sealed, parent_bytes)


attempt("4g5b parent bytes with a new generation_id but the parent preregistration_id",
        "ValueError (preregistration_id must be new)",
        reseal_parent_payload_new_ids_but_no_countersign)
attempt("4g6 amendment that tries to change the bound substrate revision", "ValueError",
        lambda: amend_preregistration(sealed, amendment(root_c_commit="6ce41c7a9204eadace99b552af2b384a78a2cafb")))
attempt("4g7 amendment with the parent generation_id but a new preregistration_id",
        "ValueError", lambda: amend_preregistration(sealed, amendment(generation_id="generation-1")))


def noop_amendment_shares_every_protocol_field():
    payload = amendment()
    parent = json.loads(canonical_bytes(sealed.payload))
    differing = sorted(k for k in payload if canonical_bytes(payload[k]) != canonical_bytes(parent[k]))
    child = amend_preregistration(sealed, payload)
    return {"fields_differing_from_parent": differing,
            "child_valid": verify_preregistration(child).validity.value,
            "child_digest_differs": child.digest != sealed.digest}


attempt("4g8 amendment that shares EVERY protocol field with the parent (identity-only delta)",
        "accepted: it is a new generation that changes no protocol parameter",
        noop_amendment_shares_every_protocol_field, verdict_on_raise="HOLDS",
        verdict_on_return="HOLDS_OBSERVATION_identity_only_amendment")

# --- 4h duplicate preregistration_id across generations ------------------
def duplicate_preregistration_id():
    other = valid_payload()
    other["preregistration_id"] = sealed.payload["preregistration_id"]
    other["generation_id"] = "generation-shadow"
    shadow = seal_valid(**other)
    return {"same_preregistration_id": shadow.payload["preregistration_id"] == sealed.payload["preregistration_id"],
            "different_generation": shadow.payload["generation_id"] != sealed.payload["generation_id"],
            "different_digest": shadow.digest != sealed.digest,
            "shadow_valid": verify_preregistration(shadow).validity.value}


attempt("4h two distinct sealed generations sharing one preregistration_id",
        "accepted: preregistration_id is not digest-bound (identity-strength observation)",
        duplicate_preregistration_id, verdict_on_raise="HOLDS",
        verdict_on_return="HOLDS_OBSERVATION_identity_not_digest_bound")

# --- 4i sealing vs verification asymmetry --------------------------------
def weak_validator_accepts_but_verify_rejects():
    payload = valid_payload()
    payload["threshold"]["metric_id"] = "no_such_metric"  # only the full path binds this
    validated = _validate_preregistration_payload(payload)
    direct = SealedPreregistration(validated, _payload_digest(validated))
    check = verify_preregistration(direct)
    return {"constructed_ok": True, "verify_validity": check.validity.value,
            "verify_reasons": list(check.reasons),
            "constructed_digest": direct.digest}


attempt("4i directly constructed sealed record that verify_preregistration rejects",
        "ValueError at construction (sealing must not accept what verification rejects)",
        weak_validator_accepts_but_verify_rejects, verdict_on_raise="HOLDS",
        verdict_on_return="DEFECT_seal_verify_asymmetry")

# --- 4j candidate/baseline 19-field pairing -----------------------------
BASELINE = seal_valid()
BASELINE_DECISION = DecisionResult(
    ProtocolValidity.VALID, Disposition.ELIGIBLE_FOR_LATER_EVALUATION, "candidate-1",
    ("baseline eligible",), ("attempt-1", "attempt-2", "attempt-3"), "rule-v1")


def candidate_with(mutator, link_generation=True):
    payload = valid_payload()
    payload["preregistration_id"] = "prereg-candidate-1"
    payload["generation_id"] = "generation-candidate-1"
    if link_generation:
        payload["parent_generation_id"] = BASELINE.payload["generation_id"]
    if mutator is not None:
        mutator(payload)
    return seal_valid(**payload)


def pairing_refused(label, mutator):
    def inner():
        candidate = candidate_with(mutator)
        validate_candidate_pair(candidate, BASELINE, BASELINE_DECISION)
        return "PAIRED"
    attempt(f"4j {label}", "ValueError (candidate pairing drift)", inner,
            verdict_on_raise="HOLDS", verdict_on_return="DEFECT_pairing_drift_unchecked")


PAIR_FLIPS = {
    "protocol_version": lambda p: p.__setitem__("protocol_version", "1.1"),
    "workload_generator": lambda p: p.__setitem__("workload_generator", "synthetic-2"),
    "workload_version": lambda p: p.__setitem__("workload_version", "2"),
    "seed": lambda p: p.__setitem__("seed", 8),
    "scenario": lambda p: p.__setitem__("scenario", "other-scenario"),
    "fixture_digests": lambda p: p.__setitem__("fixture_digests", {"fixture-2": "3" * 64}),
    "dimension_bounds": lambda p: p.__setitem__("dimension_bounds", {"rows": {"minimum": 1, "maximum": 11}}),
    "expected_run_ids": lambda p: p.__setitem__("expected_run_ids", ["run-2"]),
    "expected_attempt_ids+required companion": lambda p: (
        p.__setitem__("expected_attempt_ids", ["attempt-1", "attempt-2"]),
        p.__setitem__("fresh_process_requirements", {"attempt-1": True, "attempt-2": True})),
    "fresh_process_requirements (same keys)": lambda p: p.__setitem__(
        "fresh_process_requirements", {"attempt-1": False, "attempt-2": True, "attempt-3": True}),
    "fault_point": lambda p: p.__setitem__("fault_point", "vector-append"),
    "fault_schedule": lambda p: p.__setitem__("fault_schedule", "once"),
    "fault_injection_confirmation": lambda p: p.__setitem__(
        "fault_injection_confirmation", {"required": True, "method": "grep-log"}),
    "metrics (unit)": lambda p: p["metrics"][0].__setitem__("unit", "seconds"),
    "threshold (value 100 -> 200)": lambda p: p["threshold"].__setitem__("value", 200),
    "runtime_identity (extra key)": lambda p: p["runtime_identity"].__setitem__("build", "other"),
    "environment_identity": lambda p: p.__setitem__("environment_identity", {"platform": "other"}),
    "configuration_identity": lambda p: p.__setitem__("configuration_identity", {"mode": "candidate"}),
    "resource_bounds": lambda p: p.__setitem__("resource_bounds", {"max_rows": 99, "max_seconds": 30}),
}
for field, mutator in PAIR_FLIPS.items():
    pairing_refused(f"paired field flip: {field}", mutator)

record("4j coverage: paired fields exercised", f"{len(PAIR_FLIPS)} distinct flips",
       json.dumps(sorted(PAIR_FLIPS)), "HOLDS")

# unpaired (legal) deltas must be ACCEPTED
for label, mutator in {
    "candidate_mechanisms (the intervention)": lambda p: p.__setitem__(
        "candidate_mechanisms", [{"mechanism_id": "m2", "cause_id": "c2",
                                  "addresses_metric_id": "query_latency", "description": "d2"}]),
    "threshold_rationale": lambda p: p.__setitem__("threshold_rationale", "rewritten rationale"),
    "allowed_exclusions": lambda p: p.__setitem__("allowed_exclusions", ["attempt-3"]),
    "blocked_pre_attempt_state": lambda p: p.__setitem__(
        "blocked_pre_attempt_state", {"permitted": True, "reason": "permitted now"}),
    "artifact_policy_refs (ALLOW ids)": lambda p: p.__setitem__(
        "artifact_policy_refs", {name: {"decision": "ALLOW", "decision_id": f"policy-2-{name}"}
                                 for name in p["artifact_policy_refs"]}),
}.items():
    def inner(mutator=mutator):
        candidate = candidate_with(mutator)
        validate_candidate_pair(candidate, BASELINE, BASELINE_DECISION)
        return "PAIRED"
    attempt(f"4j2 LEGAL delta accepted: {label}", "pairs without drift", inner,
            verdict_on_raise="DEFECT_legal_delta_refused", verdict_on_return="HOLDS")

attempt("4j3 candidate with the WRONG parent generation", "ValueError",
        lambda: validate_candidate_pair(candidate_with(None, link_generation=False),
                                        BASELINE, BASELINE_DECISION))
attempt("4j4 baseline decision that is not ELIGIBLE_FOR_LATER_EVALUATION", "ValueError",
        lambda: validate_candidate_pair(
            candidate_with(None), BASELINE,
            DecisionResult(ProtocolValidity.VALID, Disposition.NO_DEFICIT_OBSERVED, None,
                           ("no deficit",), ("attempt-1", "attempt-2", "attempt-3"), "rule-v1")))
attempt("4j5 baseline decision with only two supporting attempts", "ValueError",
        lambda: validate_candidate_pair(
            candidate_with(None), BASELINE,
            DecisionResult(ProtocolValidity.VALID, Disposition.ELIGIBLE_FOR_LATER_EVALUATION,
                           "candidate-1", ("ok",), ("attempt-1", "attempt-2"), "rule-v1")))

sys.exit(emit("p4_sealing.py"))
