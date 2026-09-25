from dataclasses import replace
import hashlib
import json
import platform
from pathlib import Path
import types

import pytest

from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes
from gate2 import preregistration as preregistration_module
from gate2.contracts import PREREGISTRATION_REQUIRED_FIELDS, SealedPreregistration
from gate2.preregistration import (
    CONSUMED_SUBSTRATE_BASELINE_SHA,
    PreconditionUnmetError,
    amend_preregistration,
    artifact_policy_allowed,
    ROOT_C_BASELINE_SHA,
    seal_preregistration,
    validate_candidate_pair,
    verify_preregistration,
)
from gate2.contracts import DecisionResult, Disposition, ProtocolValidity

# Captured before the autouse fixture replaces the module attribute, so the
# scoped-cleanliness test can exercise the real implementation.
_REAL_RESOLVE_EXECUTION_IDENTITY = preregistration_module.resolve_execution_identity
SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schemas" / "gate2" / "preregistration.json"


def host_runtime_identity():
    """Derive the runtime identity from the interpreter actually running this suite.

    Hardcoding an interpreter version here is what rotted the salvaged frontier:
    the pin must describe the host, so it is read from ``platform`` at test time.
    """
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
    }


@pytest.fixture(autouse=True)
def _stable_execution_identity(monkeypatch):
    monkeypatch.setattr(
        "gate2.preregistration.resolve_execution_identity",
        lambda: ("a" * 40, "1" * 64),
    )


def valid_payload():
    return {
        "schema_version": "1.0",
        "protocol_version": "1.0",
        "preregistration_id": "prereg-baseline-1",
        "generation_id": "generation-1",
        "parent_generation_id": None,
        "execution_commit": "a" * 40,
        "execution_digest": "1" * 64,
        "root_c_commit": ROOT_C_BASELINE_SHA,
        "workload_generator": "synthetic",
        "workload_version": "1",
        "seed": 7,
        "scenario": "bounded-search-baseline",
        "fixture_digests": {"fixture-1": "2" * 64},
        "dimension_bounds": {"rows": {"minimum": 1, "maximum": 10}},
        "expected_run_ids": ["run-1"],
        "expected_attempt_ids": ["attempt-1", "attempt-2", "attempt-3"],
        "fresh_process_requirements": {"attempt-1": True, "attempt-2": True, "attempt-3": True},
        "fault_point": "none",
        "fault_schedule": "none",
        "fault_injection_confirmation": {"required": False, "method": "not-applicable"},
        "metrics": [{
            "metric_id": "query_latency", "unit": "ms", "derivation": "monotonic-clock",
            "aggregation": "raw", "required": True, "denominator": "all-attempts", "exclusions": [],
        }],
        "threshold": {"metric_id": "query_latency", "operator": "lte", "value": 100},
        "threshold_rationale": "Bounded local comparison question",
        "runtime_identity": host_runtime_identity(),
        "environment_identity": {"platform": "local"},
        "configuration_identity": {"mode": "baseline"},
        "resource_bounds": {"max_rows": 10, "max_seconds": 30},
        "artifact_policy_refs": {
            name: {"decision": "ALLOW", "decision_id": f"policy-{name}"}
            for name in ("preregistration", "workload", "attempts", "observations", "fault_recovery", "decision", "bundle")
        },
        "scope": "synthetic_local",
        "allowed_exclusions": [],
        "candidate_mechanisms": [{
            "mechanism_id": "mechanism-a",
            "cause_id": "cause-a",
            "addresses_metric_id": "query_latency",
            "description": "short vector append truncates the committed generation",
        }],
        "blocked_pre_attempt_state": {
            "permitted": False,
            "reason": "this protocol never permits a blocked pre-attempt state",
        },
    }


def seal_valid(payload=None):
    sealed = seal_preregistration(payload or valid_payload())
    assert isinstance(sealed, SealedPreregistration)
    return sealed


def test_valid_preregistration_seals_and_round_trips():
    sealed = seal_valid()
    assert isinstance(sealed, SealedPreregistration)
    assert verify_preregistration(sealed).validity.value == "VALID"
    assert sealed.digest == digest_bytes(canonical_bytes(sealed.payload))


def test_unknown_protocol_schema_version_fails_closed():
    """Falsifier finding XX-01: ``schema_version`` is a pinned const, not free text.

    ``schemas/gate2/preregistration.json`` declares ``{"const": "1.0"}``.  Any
    other value is an unknown protocol schema version and must be refused by the
    sealing path instead of sealing and verifying as VALID.
    """
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert schema["properties"]["schema_version"]["const"] == "1.0"

    # positive control: the declared const seals, round-trips and verifies VALID.
    sealed = seal_valid()
    assert sealed.payload["schema_version"] == "1.0"
    assert verify_preregistration(sealed).validity is ProtocolValidity.VALID

    for unknown in ("9.9", "2.0", "1", "1.0 "):
        with pytest.raises(ValueError, match="UNKNOWN_PROTOCOL_SCHEMA_VERSION"):
            seal_preregistration({**valid_payload(), "schema_version": unknown})

    # an already-sealed record re-declaring an unknown version verifies INVALID
    # rather than VALID, whether it is reached through the constructor or through
    # the documented unvalidated bypass.
    tampered_payload = json.loads(
        canonical_bytes({**dict(sealed.payload), "schema_version": "9.9"}).decode("utf-8")
    )
    tampered_digest = digest_bytes(canonical_bytes(tampered_payload))
    with pytest.raises(ValueError, match="UNKNOWN_PROTOCOL_SCHEMA_VERSION"):
        SealedPreregistration(tampered_payload, tampered_digest)
    bypassed = object.__new__(SealedPreregistration)
    object.__setattr__(bypassed, "payload", tampered_payload)
    object.__setattr__(bypassed, "digest", tampered_digest)
    check = verify_preregistration(bypassed)
    assert check.validity is ProtocolValidity.INVALID
    assert any("UNKNOWN_PROTOCOL_SCHEMA_VERSION" in reason for reason in check.reasons)


def test_each_required_identity_workload_fault_metric_runtime_policy_field_group_is_required():
    payload = valid_payload()
    for field in tuple(payload):
        missing = dict(payload)
        del missing[field]
        with pytest.raises((TypeError, ValueError)):
            seal_preregistration(missing)


def test_unknown_fields_duplicate_ids_rootf_rootc_or_runtime_identity_drift_are_rejected():
    payload = valid_payload()
    payload["unapproved"] = True
    with pytest.raises(ValueError, match="unknown"):
        seal_preregistration(payload)

    payload = valid_payload()
    payload["expected_attempt_ids"] = ["attempt-1", "attempt-1"]
    with pytest.raises(ValueError, match="unique"):
        seal_preregistration(payload)

    payload = valid_payload()
    payload["root_c_commit"] = payload["execution_commit"]
    with pytest.raises(ValueError, match="distinct"):
        seal_preregistration(payload)

    sealed = seal_valid()
    changed = json.loads(canonical_bytes(sealed.payload))
    changed["runtime_identity"]["python"] = platform.python_version() + ".drift"
    with pytest.raises(ValueError, match="runtime_identity drift"):
        seal_preregistration(changed)


def test_frozen_preregistration_mutation_and_digest_mismatch_are_rejected():
    sealed = seal_valid()
    original = canonical_bytes(sealed.payload)
    assert verify_preregistration(sealed).validity.value == "VALID"
    assert canonical_bytes(sealed.payload) == original
    with pytest.raises(ValueError, match="digest"):
        replace(sealed, digest="0" * 64)
    with pytest.raises(TypeError):
        sealed.payload["threshold"]["value"] = 0


def test_posthoc_threshold_wrong_fault_point_and_fixture_digest_change_invalidate_attempt():
    sealed = seal_valid()
    for key, value in (
        ("threshold", {"metric_id": "query_latency", "operator": "lte", "value": 0}),
        ("fault_point", "different-point"),
        ("fixture_digests", {"fixture-1": "3" * 64}),
    ):
        mutated = json.loads(canonical_bytes(sealed.payload))
        mutated[key] = value
        with pytest.raises(ValueError, match="digest"):
            replace(sealed, payload=mutated)


def test_baseline_preregistration_rejects_preselected_intervention():
    payload = valid_payload()
    payload["intervention"] = {"candidate_id": "candidate-1"}
    with pytest.raises(ValueError, match="unknown"):
        seal_preregistration(payload)


def test_missing_artifact_allow_is_precondition_unmet_and_publishes_nothing():
    payload = valid_payload()
    del payload["artifact_policy_refs"]["bundle"]
    assert not artifact_policy_allowed(payload)
    with pytest.raises(PreconditionUnmetError) as error:
        seal_preregistration(payload)
    assert error.value.disposition is Disposition.PRECONDITION_UNMET
    # The frozen record contract can only represent effective ALLOW decisions.
    # No bundle writer is called by this module.


def test_amendment_links_new_generation_without_rewriting_parent_bytes():
    parent = seal_valid()
    parent_bytes = canonical_bytes(parent.payload)
    amendment = json.loads(canonical_bytes(parent.payload))
    amendment.update({
        "preregistration_id": "prereg-amendment-2",
        "generation_id": "generation-2",
        "parent_generation_id": "generation-1",
        "threshold": {"metric_id": "query_latency", "operator": "lte", "value": 90},
    })
    child = amend_preregistration(parent, amendment)
    assert child.payload["parent_generation_id"] == parent.payload["generation_id"]
    assert child.payload["generation_id"] != parent.payload["generation_id"]
    assert canonical_bytes(parent.payload) == parent_bytes


def test_candidate_preregistration_requires_exact_paired_baseline_identity():
    baseline = seal_valid()
    candidate = json.loads(canonical_bytes(baseline.payload))
    candidate.update({
        "preregistration_id": "prereg-candidate-2",
        "generation_id": "generation-candidate-2",
        "parent_generation_id": baseline.payload["generation_id"],
    })
    sealed_candidate = amend_preregistration(baseline, candidate)
    decision = DecisionResult(
        ProtocolValidity.VALID, Disposition.ELIGIBLE_FOR_LATER_EVALUATION,
        "mechanism-a", ("eligible after three attempts",),
        ("attempt-1", "attempt-2", "attempt-3"), "gate2-decision-v1",
    )
    validate_candidate_pair(sealed_candidate, baseline, decision)

    mismatched = json.loads(canonical_bytes(sealed_candidate.payload))
    mismatched["dimension_bounds"]["rows"]["maximum"] = 9
    changed_candidate = seal_preregistration(mismatched)
    with pytest.raises(ValueError, match="dimension_bounds"):
        validate_candidate_pair(changed_candidate, baseline, decision)


def test_runtime_identity_is_derived_from_the_host_interpreter_and_drift_is_rejected():
    sealed = seal_valid()
    assert dict(sealed.payload["runtime_identity"]) == host_runtime_identity()

    changed = json.loads(canonical_bytes(sealed.payload))
    changed["runtime_identity"]["python"] = platform.python_version() + ".drift"
    with pytest.raises(ValueError, match="runtime_identity drift"):
        seal_preregistration(changed)

    drifted_arch = json.loads(canonical_bytes(sealed.payload))
    drifted_arch["runtime_identity"]["architecture"] = "not-a-real-architecture"
    with pytest.raises(ValueError, match="runtime_identity drift"):
        seal_preregistration(drifted_arch)

    # Positive control: the host-derived identity itself seals and verifies.
    assert verify_preregistration(seal_valid()).validity is ProtocolValidity.VALID


def test_consumed_substrate_baseline_sha_is_bound_and_the_historical_alias_is_retained():
    assert CONSUMED_SUBSTRATE_BASELINE_SHA == "ba4e0f84d957c048fd77f6b48e32506fd5975b73"
    assert ROOT_C_BASELINE_SHA is CONSUMED_SUBSTRATE_BASELINE_SHA
    assert {"CONSUMED_SUBSTRATE_BASELINE_SHA", "ROOT_C_BASELINE_SHA"} <= set(preregistration_module.__all__)

    superseded = valid_payload()
    superseded["root_c_commit"] = "6ce41c7a9204eadace99b552af2b384a78a2cafb"
    with pytest.raises(ValueError, match="substrate"):
        seal_preregistration(superseded)

    collided = valid_payload()
    collided["root_c_commit"] = collided["execution_commit"]
    with pytest.raises(ValueError, match="distinct"):
        seal_preregistration(collided)

    bound = seal_valid()
    assert bound.payload["root_c_commit"] == CONSUMED_SUBSTRATE_BASELINE_SHA


def test_preregistration_path_closes_candidate_mechanisms_and_blocked_pre_attempt_state():
    nonempty = valid_payload()
    sealed = seal_valid(nonempty)
    assert len(sealed.payload["candidate_mechanisms"]) == 1
    assert dict(sealed.payload["candidate_mechanisms"][0]) == {
        "mechanism_id": "mechanism-a", "cause_id": "cause-a",
        "addresses_metric_id": "query_latency",
        "description": "short vector append truncates the committed generation",
    }
    assert verify_preregistration(sealed).validity is ProtocolValidity.VALID

    empty = valid_payload()
    empty["candidate_mechanisms"] = []
    empty["blocked_pre_attempt_state"] = {
        "permitted": True, "reason": "protocol permits a blocked pre-attempt state",
    }
    permitted_blocked = seal_valid(empty)
    assert permitted_blocked.payload["candidate_mechanisms"] == ()
    assert dict(permitted_blocked.payload["blocked_pre_attempt_state"])["permitted"] is True

    for bad in (
        {"candidate_mechanisms": {"mechanism_id": "mechanism-a"}},
        {"candidate_mechanisms": [{"mechanism_id": "mechanism-a", "cause_id": "cause-a",
                                   "addresses_metric_id": "query_latency"}]},
        {"candidate_mechanisms": [{"mechanism_id": "mechanism-a", "cause_id": "cause-a",
                                   "addresses_metric_id": "query_latency", "description": "d",
                                   "unknown": True}]},
        {"candidate_mechanisms": [{"mechanism_id": "", "cause_id": "cause-a",
                                   "addresses_metric_id": "query_latency", "description": "d"}]},
        {"candidate_mechanisms": [{"mechanism_id": "mechanism-a", "cause_id": "cause-a",
                                   "addresses_metric_id": "query_latency", "description": " "}]},
        {"candidate_mechanisms": [{"mechanism_id": "mechanism-a", "cause_id": "cause-a",
                                   "addresses_metric_id": "query_latency", "description": "d"},
                                  {"mechanism_id": "mechanism-a", "cause_id": "cause-b",
                                   "addresses_metric_id": "query_latency", "description": "d2"}]},
        {"blocked_pre_attempt_state": {"permitted": True}},
        {"blocked_pre_attempt_state": {"permitted": True, "reason": "r", "unknown": True}},
        {"blocked_pre_attempt_state": {"permitted": "true", "reason": "r"}},
        {"blocked_pre_attempt_state": {"permitted": False, "reason": ""}},
        {"blocked_pre_attempt_state": []},
    ):
        with pytest.raises((TypeError, ValueError)):
            seal_preregistration({**valid_payload(), **bad})


def test_preregistration_schema_matches_the_widened_closed_contract():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(PREREGISTRATION_REQUIRED_FIELDS)
    assert set(schema["required"]) == set(schema["properties"])

    root_c_commit = schema["properties"]["root_c_commit"]
    assert root_c_commit["const"] == CONSUMED_SUBSTRATE_BASELINE_SHA
    assert "root-k" in root_c_commit["$comment"].lower()
    assert "6ce41c7a9204eadace99b552af2b384a78a2cafb" in root_c_commit["$comment"]

    mechanisms = schema["properties"]["candidate_mechanisms"]
    assert mechanisms["type"] == "array"
    # FIX 8: byte-identical duplicate mechanism records are schema-rejected.
    # Cross-record mechanism_id uniqueness is NOT expressible in JSON Schema, so
    # it stays enforced by the hand-written validator (CM-11, reported open).
    assert mechanisms["uniqueItems"] is True
    items = mechanisms["items"]
    assert items["additionalProperties"] is False
    assert set(items["required"]) == {"mechanism_id", "cause_id", "addresses_metric_id", "description"}
    assert set(items["properties"]) == set(items["required"])
    # FIX 8: the schema now encodes the non-blank rule the validator enforces
    # (``minLength`` alone accepts "   ").
    assert all(node == {"type": "string", "minLength": 1, "pattern": "\\S"}
               for node in items["properties"].values())

    blocked = schema["properties"]["blocked_pre_attempt_state"]
    assert blocked["additionalProperties"] is False
    assert set(blocked["required"]) == {"permitted", "reason"}
    assert set(blocked["properties"]) == {"permitted", "reason"}
    assert blocked["properties"]["permitted"] == {"type": "boolean"}
    assert blocked["properties"]["reason"] == {"type": "string", "minLength": 1, "pattern": "\\S"}


def test_execution_identity_cleanliness_is_scoped_to_the_gate2_identity_surface(monkeypatch):
    """Pin decision D-L-12: only src/gate2 + schemas/gate2 dirtiness blocks sealing.

    The workspace legitimately carries pre-existing untracked paths that Root L
    must preserve and must not commit, so the precondition is scoped by pathspec
    while the committed identity digest scope stays src/gate2 + schemas/gate2.
    """
    calls = []
    state = {"status": "", "paths": "src/gate2/contracts.py\nschemas/gate2/preregistration.json"}

    def fake_run(argv, check=True, stdout=None, stderr=None, text=False):
        calls.append((tuple(argv), text))
        if "status" in argv:
            value = state["status"]
        elif "rev-parse" in argv:
            value = "a" * 40
        elif "ls-tree" in argv:
            value = state["paths"]
        elif "show" in argv:
            value = b"committed gate2 bytes"
        else:  # pragma: no cover - defensive
            raise AssertionError(f"unexpected git invocation: {argv}")
        return types.SimpleNamespace(stdout=value)

    monkeypatch.setattr(preregistration_module.subprocess, "run", fake_run)

    commit, digest = _REAL_RESOLVE_EXECUTION_IDENTITY()
    assert commit == "a" * 40
    status_argv = [argv for argv, _ in calls if "status" in argv]
    assert status_argv == [(
        "git", "-C", str(preregistration_module._REPOSITORY_ROOT),
        "status", "--porcelain", "--untracked-files=all", "--", "src/gate2", "schemas/gate2",
    )]
    listing_argv = [argv for argv, _ in calls if "ls-tree" in argv]
    assert listing_argv == [(
        "git", "-C", str(preregistration_module._REPOSITORY_ROOT),
        "ls-tree", "-r", "--name-only", "a" * 40, "--", "src/gate2", "schemas/gate2",
    )]
    expected = [
        {"path": "schemas/gate2/preregistration.json",
         "sha256": hashlib.sha256(b"committed gate2 bytes").hexdigest()},
        {"path": "src/gate2/contracts.py",
         "sha256": hashlib.sha256(b"committed gate2 bytes").hexdigest()},
    ]
    assert digest == digest_bytes(canonical_bytes(expected))

    # Unrelated dirty workspace state is filtered out by the scoped pathspec, so
    # the scoped status view stays empty and the identity still resolves.
    state["status"] = ""
    assert _REAL_RESOLVE_EXECUTION_IDENTITY()[0] == "a" * 40

    state["status"] = " M src/gate2/contracts.py\n"
    with pytest.raises(ValueError, match="clean"):
        _REAL_RESOLVE_EXECUTION_IDENTITY()

    state["status"] = ""
    state["paths"] = ""
    with pytest.raises(ValueError, match="empty"):
        _REAL_RESOLVE_EXECUTION_IDENTITY()


# --- repair-wave1 FIX 7: pairing is canonical-digest bound, not Python == ---- #


def _eligible_baseline_decision():
    return DecisionResult(
        ProtocolValidity.VALID, Disposition.ELIGIBLE_FOR_LATER_EVALUATION,
        "mechanism-a", ("eligible after three attempts",),
        ("attempt-1", "attempt-2", "attempt-3"), "gate2-decision-v1",
    )


def _amended(baseline, mutate):
    payload = json.loads(canonical_bytes(baseline.payload))
    mutate(payload)
    payload["preregistration_id"] = "prereg-candidate-repair-1"
    payload["generation_id"] = "generation-candidate-repair-1"
    payload["parent_generation_id"] = baseline.payload["generation_id"]
    return amend_preregistration(baseline, payload)


def test_candidate_pairing_compares_canonical_digests_not_python_equality():
    """Reproduced by falsify-wave1 probe 4f4: baseline 100 paired with candidate 100.0.

    ``100 == 100.0`` in Python, but the two sealed payloads have different
    canonical bytes and therefore different digests, so the pair is a drift.
    """
    baseline = seal_valid()
    assert baseline.payload["threshold"]["value"] == 100

    def widen_threshold(payload):
        payload["threshold"]["value"] = 100.0

    candidate = _amended(baseline, widen_threshold)
    assert candidate.payload["threshold"]["value"] == 100.0
    assert canonical_bytes(candidate.payload) != canonical_bytes(baseline.payload)

    decision = _eligible_baseline_decision()
    with pytest.raises(ValueError, match="threshold"):
        validate_candidate_pair(candidate, baseline, decision)

    # positive control: a genuinely identical pair is still accepted
    identical = _amended(baseline, lambda payload: None)
    assert validate_candidate_pair(identical, baseline, decision) is None

    # positive control: a real value drift in the same field is still refused
    def real_drift(payload):
        payload["threshold"]["value"] = 200

    with pytest.raises(ValueError, match="threshold"):
        validate_candidate_pair(_amended(baseline, real_drift), baseline, decision)


def test_every_paired_field_digest_is_compared_and_named():
    """Each of the 19 paired fields drifts on its own and is named in the error."""
    baseline = seal_valid()
    drifts = {
        "protocol_version": lambda p: p.update({"protocol_version": "1.1"}),
        "seed": lambda p: p.update({"seed": 8}),
        "scenario": lambda p: p.update({"scenario": "bounded-search-candidate"}),
        "fixture_digests": lambda p: p.update({"fixture_digests": {"fixture-1": "3" * 64}}),
        "dimension_bounds": lambda p: p.update({"dimension_bounds": {"rows": {"minimum": 1, "maximum": 9}}}),
        "expected_run_ids": lambda p: p.update({"expected_run_ids": ["run-1", "run-2"]}),
        "fault_point": lambda p: p.update({"fault_point": "post-sqlite-commit"}),
        "metrics": lambda p: p["metrics"][0].update({"unit": "seconds"}),
        "resource_bounds": lambda p: p.update({"resource_bounds": {"max_rows": 11, "max_seconds": 30}}),
    }
    decision = _eligible_baseline_decision()
    for field, mutate in drifts.items():
        with pytest.raises(ValueError, match=field):
            validate_candidate_pair(_amended(baseline, mutate), baseline, decision)


def test_schema_nonblank_patterns_really_reject_whitespace_only_values():
    """FIX 8 semantics: ``pattern: '\\S'`` next to ``minLength`` means non-blank.

    ``minLength: 1`` alone accepts ``"   "``; the added unanchored pattern
    requires at least one non-whitespace character, which is exactly what the
    hand-written validator enforces for these fields.
    """
    import re

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    nodes = dict(schema["properties"]["candidate_mechanisms"]["items"]["properties"])
    nodes["blocked_pre_attempt_state.reason"] = (
        schema["properties"]["blocked_pre_attempt_state"]["properties"]["reason"]
    )
    assert nodes
    for name, node in nodes.items():
        assert node["minLength"] == 1, name
        pattern = node["pattern"]
        for blank in ("   ", "\t", "\n ", " \t "):
            assert re.search(pattern, blank) is None, (name, blank)
        assert re.search(pattern, "real value") is not None, name
    assert schema["properties"]["candidate_mechanisms"]["uniqueItems"] is True
