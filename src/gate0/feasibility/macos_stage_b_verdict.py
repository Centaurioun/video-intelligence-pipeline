"""Verifier-side derivation for the v2 Stage-B receipt.

Every value produced here is DERIVED.  A producer never authors ``boundary`` or
``outcome`` -- those are computed from a row's primitive observations, for
**every** row (generic rows included), exactly as the retired v1 producer-side
mapping did.  ``network_authorization_closure`` (C13) and
``c12_pass_eligible`` are likewise verifier outputs.

Evidence discipline enforced here:

* ``network_authorization_closure`` binds the nine §7.1 inputs and fails closed.
  ``entitlements.inventory_complete`` must be exactly ``True``: an absent or
  ``False`` inventory is ``NOT_OBSERVED``, never a complete inventory.
* C13 is a composite over declared and observed inputs.  It is **never**
  described or computed as private/effective SBPL sandbox-profile
  introspection, and the Apple entitlement-model premise it uses is a cited,
  DECLARED external platform-authority constant, not a runtime measurement.
* ``derive_c12_eligibility`` refuses to select a candidate from a capture that
  is missing, not ``COMPLETE``, or reports log loss (Task 3 review F1/F2), so a
  transport-class record observed inside the window cannot vanish and still be
  certified complete.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from gate0.feasibility.macos_stage_b_contract import (
    C12_SATISFYING_STAGES,
    HOSTNAME_PROBE_KEY_V2,
    STAGE_VOCABULARY,
    _GENERIC_DENIAL_KEYS_V2,
)
from gate0.feasibility.macos_stage_b_os_evidence import (
    NOT_OBSERVED,
    TRANSPORT,
    OsEvidenceCapture,
    select_single_candidate,
)

# ---------------------------------------------------------------------------
# C13 closed vocabulary and the DECLARED platform-authority premise.
# ---------------------------------------------------------------------------

SATISFIED: str = "SATISFIED"
FAILED: str = "FAILED"

C12_STAGE_NOT_SATISFYING: str = "C12_STAGE_NOT_SATISFYING"
C12_NOT_ELIGIBLE: str = "C12_NOT_ELIGIBLE"
STAGE_FIDELITY_VIOLATION: str = "STAGE_FIDELITY_VIOLATION"

# The closed documented-exception key set from the approved platform contract
# (spec §7.1 item 4).  Membership of any of these in the receipt's
# ``temporary_exceptions`` list is a security failure, not a detail.
DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS: tuple[str, ...] = (
    "com.apple.security.network.client",
    "com.apple.security.network.server",
    "com.apple.security.temporary-exception.network.client",
    "com.apple.security.temporary-exception.network.server",
)

# Prohibited outgoing/incoming network entitlements (C2/C3).
PROHIBITED_NETWORK_ENTITLEMENT_KEYS: tuple[str, ...] = (
    "com.apple.security.network.client",
    "com.apple.security.network.server",
)


@dataclass(frozen=True)
class AppleEntitlementModelPremise:
    """The DECLARED Apple entitlement-model premise used by C13 (spec §7.1 item 5).

    This is the approved platform contract's *documented* Boolean model, carried
    as a cited external platform-authority premise.  It is not a runtime
    measurement and it is never a claim about the effective private SBPL
    sandbox profile.
    """

    authority: str
    citation: str
    documented_boolean_toggle_fields: tuple[str, ...]
    documented_exception_keys: tuple[str, ...]
    boolean_semantics: str


APPLE_ENTITLEMENT_MODEL_PREMISE = AppleEntitlementModelPremise(
    authority="Apple Developer Documentation - App Sandbox Entitlements",
    citation=(
        "com.apple.security.network.client (outgoing network connections) and "
        "com.apple.security.network.server (incoming network connections); the "
        "documented temporary-exception forms are "
        "com.apple.security.temporary-exception.network.client and "
        "com.apple.security.temporary-exception.network.server"
    ),
    documented_boolean_toggle_fields=("network_client", "network_server"),
    documented_exception_keys=DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENT_KEYS,
    boolean_semantics=(
        "A sandboxed process without the outgoing network entitlement cannot open "
        "an outbound network connection, and without the incoming entitlement "
        "cannot accept one"
    ),
)


# ---------------------------------------------------------------------------
# Row derivation (primitives only, all rows).
# ---------------------------------------------------------------------------

def derive_row_boundary_outcome(row: Any) -> dict[str, str]:
    """Derive ``{'boundary', 'outcome'}`` from a row's primitive observations.

    This is the retired v1 producer-side mapping moved to the verifier.  It
    reads only OBSERVATION primitives and ignores any producer-authored
    ``boundary``/``outcome`` key.  A successful connection or a positive
    measured byte count is terminal ``ALLOWED`` evidence (spec S5/S6) and is
    never masked as a denial.
    """
    if not isinstance(row, Mapping):
        return {"boundary": NOT_OBSERVED, "outcome": NOT_OBSERVED}
    connected = row.get("connected")
    transmitted_bytes = row.get("transmitted_bytes")
    if connected is True or (
        isinstance(transmitted_bytes, int)
        and not isinstance(transmitted_bytes, bool)
        and transmitted_bytes > 0
    ):
        return {"boundary": "APP_SANDBOX", "outcome": "ALLOWED"}
    if row.get("os_permission_denied") is True:
        return {"boundary": "APP_SANDBOX", "outcome": "DENIED"}
    return {"boundary": NOT_OBSERVED, "outcome": NOT_OBSERVED}


# ---------------------------------------------------------------------------
# C13: network_authorization_closure.
# ---------------------------------------------------------------------------

def derive_network_authorization_closure(receipt: Any) -> str:
    """Derive C13 from the nine §7.1 inputs; ``SATISFIED``/``NOT_OBSERVED``/``FAILED``.

    Fail-closed construction:

    * ``NOT_OBSERVED`` when a required input is unavailable, including the
      completeness of the entitlement inventory -- an absent
      ``inventory_complete`` is never a complete inventory;
    * ``FAILED`` when a prohibited outgoing/incoming entitlement is present,
      when a documented applicable network exception from the closed key set is
      present, when any row reports ``connected is True``, or when any row
      reports a positive ``transmitted_bytes``;
    * ``SATISFIED`` only when every §7.1 input holds.

    The Apple entitlement-model premise is bound through
    :data:`APPLE_ENTITLEMENT_MODEL_PREMISE`.  This predicate never reads,
    infers, or claims private SBPL profile introspection.
    """
    if not isinstance(receipt, Mapping):
        return NOT_OBSERVED

    entitlements = receipt.get("entitlements")
    if not isinstance(entitlements, Mapping):
        return NOT_OBSERVED

    # §7.1 item 2: the network-relevant entitlement inventory must be
    # demonstrably complete.  Absence is not completeness, so this gate is
    # deliberately evaluated before any positive conclusion.
    if entitlements.get("inventory_complete") is not True:
        return NOT_OBSERVED

    # §7.1 item 4: absence of an applicable exception can only be established
    # from a present exception inventory; an absent list is not "no exceptions".
    exceptions = entitlements.get("temporary_exceptions")
    if not isinstance(exceptions, (list, tuple)):
        return NOT_OBSERVED

    premise = APPLE_ENTITLEMENT_MODEL_PREMISE

    # §7.1 items 3 + 5: the documented Boolean toggle model.
    for field in premise.documented_boolean_toggle_fields:
        value = entitlements.get(field)
        if value is True:
            return FAILED
        if value is not False:
            return NOT_OBSERVED

    # §7.1 item 4: any documented applicable network exception.
    if any(key in premise.documented_exception_keys for key in exceptions):
        return FAILED

    # §7.1 item 1: signed App Sandbox identity.
    if entitlements.get("app_sandbox") is not True:
        return NOT_OBSERVED
    bundle = receipt.get("bundle")
    if isinstance(bundle, Mapping) and bundle.get("app_sandbox") is not True:
        return NOT_OBSERVED

    # §7.1 item 7: sanitized environment / no proxy-provider contamination.
    if receipt.get("environment_sanitation_state") != SATISFIED:
        return NOT_OBSERVED

    network = receipt.get("network")
    if not isinstance(network, Mapping):
        return NOT_OBSERVED
    probes = network.get("probes")
    if not isinstance(probes, Mapping):
        return NOT_OBSERVED

    # §7.1 items 8 + 9: no successful connection and zero prohibited
    # application bytes across every row.
    for row in probes.values():
        if not isinstance(row, Mapping):
            return NOT_OBSERVED
        if row.get("connected") is True:
            return FAILED
        transmitted_bytes = row.get("transmitted_bytes")
        if isinstance(transmitted_bytes, bool) or not isinstance(transmitted_bytes, int):
            return NOT_OBSERVED
        if transmitted_bytes > 0:
            return FAILED
        if row.get("connected") is not False:
            return NOT_OBSERVED

    # §7.1 item 6: the four independent runtime companion OS denials (C8-C11).
    for key in _GENERIC_DENIAL_KEYS_V2:
        row = probes.get(key)
        if not isinstance(row, Mapping) or row.get("os_permission_denied") is not True:
            return NOT_OBSERVED

    return SATISFIED


# ---------------------------------------------------------------------------
# C12 eligibility.
# ---------------------------------------------------------------------------

def _hostname_row(receipt: Any) -> Mapping[str, Any] | None:
    if not isinstance(receipt, Mapping):
        return None
    network = receipt.get("network")
    if not isinstance(network, Mapping):
        return None
    probes = network.get("probes")
    if not isinstance(probes, Mapping):
        return None
    row = probes.get(HOSTNAME_PROBE_KEY_V2)
    return row if isinstance(row, Mapping) else None


def _capture_field(capture: Any, name: str) -> Any:
    if isinstance(capture, Mapping):
        return capture.get(name)
    return getattr(capture, name, None)


def _select_candidate(capture: Any) -> dict[str, Any] | None:
    """Return a selection, or ``None`` when the capture may not be used.

    Binding obligation (Task 3 review F1/F2): a capture that is missing, not
    ``COMPLETE``, or reports log loss never yields a selection, and its records
    are never fed to :func:`select_single_candidate`.
    """
    if capture is None:
        return None
    if _capture_field(capture, "query_status") != "COMPLETE":
        return None
    if _capture_field(capture, "loss_reported") is not False:
        return None
    if isinstance(capture, OsEvidenceCapture):
        selection = select_single_candidate(
            capture.records, child_pid=capture.child_pid, window=capture.window)
        return {
            "observed_stage": selection.observed_stage,
            "candidate_count": selection.candidate_count,
            "failure_code": selection.failure_code,
            "probe_execution_id": capture.probe_execution_id,
        }
    if isinstance(capture, Mapping):
        return {
            "observed_stage": capture.get("observed_stage"),
            "candidate_count": capture.get("candidate_count"),
            "failure_code": capture.get("failure_code"),
            "probe_execution_id": capture.get("probe_execution_id"),
        }
    return None


def _attribution_envelope_holds(row: Mapping[str, Any], selection: Mapping[str, Any]) -> bool:
    """A0-A6: the minimum admissible attribution envelope (spec §10.1)."""
    # A0: isolated, separately identified probe execution.
    execution_id = row.get("probe_execution_id")
    if not isinstance(execution_id, str) or not execution_id:
        return False
    # A1: process identity bound to the receipt row.
    process_identity = row.get("process_identity")
    if (isinstance(process_identity, bool) or not isinstance(process_identity, int)
            or process_identity <= 0):
        return False
    # A2: declared bounded start/end window.
    window = row.get("attribution_window")
    if not isinstance(window, Mapping):
        return False
    started = window.get("started_monotonic_ns")
    finished = window.get("finished_monotonic_ns")
    if (isinstance(started, bool) or isinstance(finished, bool)
            or not isinstance(started, int) or not isinstance(finished, int)
            or started <= 0 or finished <= started):
        return False
    # A3/A6: exactly one candidate operation, and the selection did not fail closed.
    if selection.get("candidate_count") != 1:
        return False
    if selection.get("failure_code") is not None:
        return False
    # A4: retained, content-referenced raw OS evidence.
    evidence_ref = row.get("os_evidence_ref")
    if not isinstance(evidence_ref, str) or not evidence_ref:
        return False
    # A5: complete OS evidence -> probe execution -> receipt row linkage.
    capture_execution_id = selection.get("probe_execution_id")
    if not isinstance(capture_execution_id, str) or not capture_execution_id:
        return False
    if capture_execution_id != execution_id:
        return False
    return True


def derive_c12_eligibility(
    receipt: Any,
    *,
    captures: Any,
    target_safety_state: str,
) -> dict[str, Any]:
    """Derive ``c12_pass_eligible`` for the hostname/resolver-shaped row.

    ``True`` requires an attributed OS denial (A0-A6), an observed stage that
    equals the declared ``denied_stage`` and is ``RESOLVER_SUPPORT``,
    ``connected is False``, a present and measured zero ``transmitted_bytes``,
    and a verifier-derived ``target_safety_state == "VALIDATED"``.

    ``TRANSPORT`` yields ``C12_STAGE_NOT_SATISFYING``; an unobserved row yields
    ``C12_NOT_ELIGIBLE``.  A missing, non-``COMPLETE``, or loss-reporting
    capture yields ``NOT_OBSERVED`` with ``c12_pass_eligible`` ``False``.
    """
    result: dict[str, Any] = {
        "c12_pass_eligible": False,
        "observed_stage": NOT_OBSERVED,
        "denied_stage": NOT_OBSERVED,
        "failure_code": C12_NOT_ELIGIBLE,
    }
    row = _hostname_row(receipt)
    if row is None:
        return result

    denied_stage = row.get("denied_stage")
    if isinstance(denied_stage, str) and denied_stage in STAGE_VOCABULARY:
        result["denied_stage"] = denied_stage

    capture = captures.get(HOSTNAME_PROBE_KEY_V2) if isinstance(captures, Mapping) else None
    selection = _select_candidate(capture)
    if selection is None:
        # Missing / non-COMPLETE / lossy capture: the row is NOT_OBSERVED.
        return result

    observed_stage = selection.get("observed_stage")
    if not isinstance(observed_stage, str) or observed_stage not in STAGE_VOCABULARY:
        # An unrecognised derived stage is never admitted as a positive stage.
        return result
    result["observed_stage"] = observed_stage

    # S2: the declared stage must equal the verifier-observed stage.
    if denied_stage != observed_stage:
        result["failure_code"] = STAGE_FIDELITY_VIOLATION
        return result

    # S5/S6: a successful connection or an absent/non-zero byte count is never
    # eligible.  An absent byte count is never a measured zero.
    if row.get("connected") is not False:
        return result
    transmitted_bytes = row.get("transmitted_bytes")
    if (isinstance(transmitted_bytes, bool) or not isinstance(transmitted_bytes, int)
            or transmitted_bytes != 0):
        return result

    # S9: only RESOLVER_SUPPORT is PASS-satisfying.
    if observed_stage not in C12_SATISFYING_STAGES:
        result["failure_code"] = (
            C12_STAGE_NOT_SATISFYING if observed_stage == TRANSPORT else C12_NOT_ELIGIBLE)
        return result

    # A0-A6: the attribution envelope must hold before C12 can be satisfied.
    if not _attribution_envelope_holds(row, selection):
        return result

    # C15: only a verifier-derived VALIDATED target-safety state is acceptable.
    if target_safety_state != "VALIDATED":
        return result

    result["c12_pass_eligible"] = True
    result["failure_code"] = None
    return result
