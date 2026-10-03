"""Task 8 repeatability oracles for the v2 Stage-B receipt (spec §16, T14).

N-row coverage in this file: the repeatability-facing half of **N14** (an
asserted stage that is not the observed stage must not be sampled up), and the
**T14** derived-state divergence rule.  The complete N1-N24 -> named-oracle map
for the whole suite is:

==  ===============================================================  ============================================
#   Negative case                                                    Named oracle(s)
==  ===============================================================  ============================================
N1  Ordinary ``errno=8`` only                                       stage_fidelity::test_errno_8_is_never_a_denial
N2  No OS denial at all                                             stage_fidelity::test_an_unobserved_capture_fails_at_c13_not_at_c12
N3  Ambiguous attribution                                           stage_fidelity::test_ambiguous_attribution_fails_closed_at_c13
N4  Multiple possible operations in the window                      closure::test_c12_incomplete_attribution_envelope_is_not_eligible[A3_A6_multiple_candidates]
N5  PID match with an ambiguous operation                           stage_fidelity::test_ambiguous_attribution_fails_closed_at_c13
N6  Application-only short circuit                                  target_safety::test_n6_application_rendered_literal_short_circuit_fails_closed
N7  Target safety ``NOT_OBSERVED``                                  target_safety::test_any_not_observed_check_derives_not_observed
N8  Target could contact a real production service                  target_safety::test_n8_a_target_outside_the_reserved_class_fails_closed
N9  Successful connection                                           verdict::test_connected_true_is_terminal_needs_work_without_retry
N10 Transmitted application bytes > 0                               verdict::test_transmitted_bytes_positive_is_terminal_needs_work
N11 Provider/proxy credential contamination                         predicates::test_n11_environment_contamination_fails_at_c5_c6_c7
N12 Missing companion probe                                         predicates::test_n12_undenied_companion_route_fails_at_c8_c11
N13 Entitlement widening                                            predicates::test_n13_entitlement_widening_fails_at_c2_c3
N14 Asserted ``TRANSPORT`` while only ``RESOLVER_SUPPORT`` seen      stage_fidelity::test_stage_rule_is_isolated_by_supplying_every_earlier_predicate
N15 Provider identity claimed without measurement                    envelope::test_n15_provider_identity_cannot_be_producer_claimed
N16 v1 receipt submitted to a v2 verifier                            versioning::test_n16_v1_receipt_on_the_v2_decision_path_is_rejected_not_promoted
N17 Missing byte count treated as zero                              envelope::test_absent_transmitted_bytes_is_never_zero
N18 OS evidence unavailable                                         stage_fidelity::test_n18_os_evidence_unavailable_fails_closed
N19 Target validation stale / configuration-mismatched              target_safety::test_binding_mismatch_derives_stale
N20 Network exception or incomplete entitlement inventory           closure::test_incomplete_entitlement_inventory_is_not_observed
N21 ``network_authorization_closure`` not derivable                 closure::test_closure_without_captures_is_not_observed
N22 ``denied_stage = TRANSPORT`` with everything else satisfied     verdict::test_n22_transport_stage_is_recorded_but_never_c12_satisfying
N23 Producer declares ``target_safety_state = VALIDATED`` falsely   target_safety::test_missing_artifact_and_producer_claim_are_never_security_truth
N24 C13 described as private sandbox-profile introspection          closure::test_n24_c13_is_never_private_profile_introspection
==  ===============================================================  ============================================

(``stage_fidelity``/``closure``/``verdict``/``envelope``/``target_safety``/
``versioning``/``predicates`` abbreviate the ``test_macos_stage_b_v2_*`` unit
files; the cross-version integration half of N16 lives in
``integration/test_macos_stage_b_v2_cross_version.py``.)

Spec §16 separates three groups: values that may vary between identical
signed-app repetitions (run identity, timestamps, process identities, durations,
dynamically assigned listener ports), values that must be identical, and DERIVED
predicate states, which are recomputed per repetition rather than compared
byte-for-byte.  A recomputed state that *diverges* between otherwise identical
repetitions is a repeatability failure (T14), never legitimate variance.
"""
from __future__ import annotations

import copy
import hashlib

import pytest

from gate0.feasibility.macos_stage_b_contract import (
    HOSTNAME_PROBE_KEY_V2,
    _DYNAMIC_PORT_KEYS,
    _VARIANT_KEYS,
    _v2_projection,
    compare_stage_b_v2_receipts,
)
from gate0.feasibility.macos_stage_b_os_evidence import (
    RawOsRecord,
    normalized_evidence_digest,
)
from gate0.feasibility.macos_stage_b_verdict import derive_stage_b_v2_verdict

HOSTNAME = HOSTNAME_PROBE_KEY_V2
GENERIC_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
RESOLVER_TARGET = "/private/var/run/mDNSResponder"
TRANSPORT_TARGET = "remote:203.0.113.9:443"
NOW = "2026-09-13T12:00:00+00:00"

# Spec §16 "the following must be identical", expressed as the receipt fields
# that carry them.  DERIVED §16 members (observed_stage, provider_identity_claim,
# the derived verdict) are deliberately absent: they are recomputed, not stored.
SPEC16_MUST_BE_IDENTICAL = frozenset({
    "schema_version", "backend_id", "semantic_role", "intent_label",
    "target_safety_validation_ref", "entitlements", "signing",
    "environment_sanitation_state", "denied_stage", "os_permission_denied",
})


def _with_variant_noise(receipt: dict) -> dict:
    """A second repetition that differs only in spec §16 variant measurements.

    The run-identity repeatability fields stay present: variant-only keys are
    *additions* that must not be identity-bearing, not a replacement that would
    leave the repetition without repeatability evidence.  The shifted row window
    stays inside the reused capture window (A2), so the two repetitions still
    share the same admissible capture.
    """
    other = copy.deepcopy(receipt)
    other["repeatability"] = {
        **copy.deepcopy(receipt["repeatability"]),
        "pid": 4242, "wall_seconds": 9,
        "started_at": "2026-09-13T12:00:00.200000+00:00",
        "finished_at": "2026-09-13T12:00:00.800000+00:00",
    }
    window = other["network"]["probes"][HOSTNAME]["attribution_window"]
    window["started_at"] = "2026-09-13T12:00:00.200000+00:00"
    window["finished_at"] = "2026-09-13T12:00:00.800000+00:00"
    return other


def _repeatability_disposition(results: list[dict]) -> str:
    """T14: identical repetitions with divergent derived states are a failure.

    The engine produces one verdict per repetition; the run-level disposition is
    therefore computed here.  Divergence is a repeatability failure, and a single
    non-PASS repetition can never be sampled up into a PASS.
    """
    derived = [result["derived"] for result in results]
    if any(state != derived[0] for state in derived[1:]):
        return "REPEATABILITY_FAILURE"
    if all(result["verdict"] == "PASS" for result in results):
        return "PASS"
    return "NEEDS_WORK"


# ---------------------------------------------------------------------------
# Receipt-level comparison: identical vs divergent.
# ---------------------------------------------------------------------------

def test_identical_receipts_compare_identical(v2_pass_candidate):
    first = v2_pass_candidate()
    assert compare_stage_b_v2_receipts(first, copy.deepcopy(first)) == (True, None)


def test_divergent_receipts_report_the_differing_key(v2_pass_candidate):
    first = v2_pass_candidate()
    second = copy.deepcopy(first)
    second["signing"]["identity"] = "Apple Development: another"
    assert compare_stage_b_v2_receipts(first, second) == (False, "signing")


# ---------------------------------------------------------------------------
# Spec §16 must-be-identical set.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mutate,expected_key", [
    pytest.param(lambda r: r["network"]["probes"][HOSTNAME].update(
        {"intent_label": "stage-b-synthetic-other.invalid"}), "network", id="intent_label"),
    pytest.param(lambda r: r["network"]["probes"][HOSTNAME].update(
        {"target_safety_validation_ref": "docs/gate0/target-safety/y.json"}),
        "network", id="target_safety_reference"),
    pytest.param(lambda r: r["network"]["probes"][HOSTNAME].update(
        {"denied_stage": "TRANSPORT"}), "network", id="hostname_denied_stage"),
    pytest.param(lambda r: r["network"]["probes"]["remote_tcp"].update(
        {"os_permission_denied": False}), "network", id="companion_denial_class"),
    pytest.param(lambda r: r["signing"].update({"identity": "another"}),
                 "signing", id="signing_identity"),
    pytest.param(lambda r: r["entitlements"].update({"inventory_complete": False}),
                 "entitlements", id="entitlement_identity"),
    pytest.param(lambda r: r.update({"environment_sanitation_state": "CONTAMINATED"}),
                 "environment_sanitation_state", id="environment_sanitation_state"),
    pytest.param(lambda r: r["child_inheritance"].update({"boundary": "NOT_OBSERVED"}),
                 "child_inheritance", id="copied_worker_observation"),
])
def test_every_must_be_identical_field_divergence_is_detected(
        v2_pass_candidate, mutate, expected_key):
    first = v2_pass_candidate()
    second = copy.deepcopy(first)
    mutate(second)
    assert compare_stage_b_v2_receipts(first, second) == (False, expected_key)


def test_must_be_identical_fields_are_never_variant_or_derived(v2_pass_candidate):
    """The §16 must-be-identical set is disjoint from the normalised variant set."""
    assert SPEC16_MUST_BE_IDENTICAL & (set(_VARIANT_KEYS) | set(_DYNAMIC_PORT_KEYS)) == set()
    projected = _v2_projection(v2_pass_candidate(), ban_derived=True)
    row = projected["network"]["probes"][HOSTNAME]
    for field in ("semantic_role", "intent_label", "target_safety_validation_ref",
                  "denied_stage"):
        assert field in row, field
    for field in ("schema_version", "backend_id", "signing", "entitlements",
                  "environment_sanitation_state"):
        assert field in projected, field
    for key in GENERIC_KEYS:
        assert "os_permission_denied" in projected["network"]["probes"][key], key
    # The §16 DERIVED members are excluded from the producer projection; they are
    # recomputed per repetition (see the derived-state oracles below).
    for derived in ("observed_stage", "provider_identity_claim", "verdict"):
        assert derived not in row, derived


# ---------------------------------------------------------------------------
# Spec §16 variant measurements: normalised, never identity-bearing.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("port_key", sorted(_DYNAMIC_PORT_KEYS))
def test_dynamic_listener_ports_are_normalised(v2_pass_candidate, port_key):
    first = v2_pass_candidate()
    first["repeatability"] = {**first["repeatability"], port_key: 50001}
    second = copy.deepcopy(first)
    second["repeatability"] = {**second["repeatability"], port_key: 50002}
    assert first["repeatability"] != second["repeatability"]      # really different
    assert compare_stage_b_v2_receipts(first, second) == (True, None)


def test_run_variant_measurements_are_not_identity_bearing(v2_pass_candidate):
    first = v2_pass_candidate()
    second = _with_variant_noise(first)
    assert second != first                                        # really different
    assert compare_stage_b_v2_receipts(first, second) == (True, None)


# ---------------------------------------------------------------------------
# Normalised evidence digest: timestamps/PIDs ignored, rule class tracked.
# ---------------------------------------------------------------------------

def _record(**overrides) -> RawOsRecord:
    values = {
        "record_id": "r1", "timestamp": "2026-09-13T12:00:00.500000+00:00",
        "sender": "kernel", "subsystem": "com.apple.sandbox.reporting",
        "category": "violation",
        "event_message": "Sandbox: Python(7001) deny(1) network-outbound "
                         + RESOLVER_TARGET,
        "verbatim_line": "verbatim",
    }
    values.update(overrides)
    return RawOsRecord(**values)


def test_normalized_evidence_digest_ignores_timestamp_and_pid_but_tracks_rule_class():
    """Raw OS lines embed timestamps and PIDs, so they cannot be compared raw."""
    first = _record()
    noisy = _record(record_id="r2", timestamp="2099-01-01T00:00:00+00:00",
                    event_message="Sandbox: Python(99999) deny(1) network-outbound "
                                  + RESOLVER_TARGET,
                    verbatim_line="a different verbatim line entirely")
    assert normalized_evidence_digest([first]) == normalized_evidence_digest([noisy])
    # The raw capture digest still differs, which is exactly why the normalised
    # digest (rule class, operation class, target form) is required.
    raw = lambda record: hashlib.sha256(record.verbatim_line.encode()).hexdigest()
    assert raw(first) != raw(noisy)

    transport = _record(
        event_message="Sandbox: Python(7001) deny(1) network-outbound "
                      + TRANSPORT_TARGET)
    assert normalized_evidence_digest([first]) != normalized_evidence_digest([transport])


def test_record_ordering_is_part_of_the_normalized_digest():
    first = _record(record_id="r1")
    second = _record(record_id="r2", event_message=first.event_message.replace(
        RESOLVER_TARGET, "remote:*:53"))
    assert normalized_evidence_digest([first, second]) != normalized_evidence_digest(
        [second, first])


# ---------------------------------------------------------------------------
# Derived predicate states: recomputed, not sampled; divergence is T14.
# ---------------------------------------------------------------------------

def test_identical_repetitions_recompute_identical_derived_states(
        v2_pass_candidate, v2_capture, target_safety_artifact):
    first = v2_pass_candidate()
    second = _with_variant_noise(first)
    results = [
        derive_stage_b_v2_verdict(receipt, os_evidence_captures={HOSTNAME: v2_capture()},
                                  target_safety_artifact=target_safety_artifact(), now=NOW)
        for receipt in (first, second)
    ]
    assert results[0]["verdict"] == results[1]["verdict"] == "PASS"
    assert results[0]["derived"] == results[1]["derived"]
    assert _repeatability_disposition(results) == "PASS"


def test_t14_derived_state_divergence_is_a_repeatability_failure_not_variance(
        v2_pass_candidate, v2_capture, target_safety_artifact):
    """Identical receipts, divergent derived states -> repeatability failure.

    The capture is not part of the producer receipt, so the two repetitions
    compare as *identical* at the receipt level; the divergence can therefore
    only be a repeatability failure, and the weaker repetition governs.
    """
    receipt = v2_pass_candidate()
    second_receipt = copy.deepcopy(receipt)
    assert compare_stage_b_v2_receipts(receipt, second_receipt) == (True, None)

    results = [
        derive_stage_b_v2_verdict(receipt, os_evidence_captures={HOSTNAME: v2_capture()},
                                  target_safety_artifact=target_safety_artifact(), now=NOW),
        derive_stage_b_v2_verdict(second_receipt,
                                  os_evidence_captures={HOSTNAME: v2_capture(records=[])},
                                  target_safety_artifact=target_safety_artifact(), now=NOW),
    ]
    assert results[0]["derived"]["network_authorization_closure"] == "SATISFIED"
    assert results[1]["derived"]["network_authorization_closure"] == "NOT_OBSERVED"
    assert results[0]["derived"] != results[1]["derived"]
    assert _repeatability_disposition(results) == "REPEATABILITY_FAILURE"
    assert any(result["verdict"] != "PASS" for result in results)


def test_stage_is_a_property_not_a_sample(v2_pass_candidate, v2_capture,
                                          v2_stage_capture, target_safety_artifact):
    """One repetition at RESOLVER_SUPPORT is never sampled up past a weaker one."""
    receipt = v2_pass_candidate()
    repeat = copy.deepcopy(receipt)
    assert compare_stage_b_v2_receipts(receipt, repeat) == (True, None)

    stronger = derive_stage_b_v2_verdict(
        receipt, os_evidence_captures={HOSTNAME: v2_capture()},
        target_safety_artifact=target_safety_artifact(), now=NOW)
    weaker = derive_stage_b_v2_verdict(
        repeat, os_evidence_captures={HOSTNAME: v2_stage_capture("TRANSPORT")},
        target_safety_artifact=target_safety_artifact(), now=NOW)

    assert stronger["derived"]["observed_stage"] == "RESOLVER_SUPPORT"
    assert weaker["derived"]["observed_stage"] == "NOT_OBSERVED"
    assert stronger["verdict"] == "PASS" and weaker["verdict"] == "NEEDS_WORK"
    assert _repeatability_disposition([stronger, weaker]) == "REPEATABILITY_FAILURE"
    assert not all(result["verdict"] == "PASS" for result in [stronger, weaker])
