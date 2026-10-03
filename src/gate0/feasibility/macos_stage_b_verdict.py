"""Verifier-side derivation for the v2 Stage-B receipt.

Every value produced here is DERIVED.  A producer never authors ``boundary`` or
``outcome`` -- those are computed from a row's primitive observations, for
**every** row (generic rows included), exactly as the retired v1 producer-side
mapping did.  ``network_authorization_closure`` (C13) and
``c12_pass_eligible`` are likewise verifier outputs.

Evidence discipline enforced here:

* ``network_authorization_closure`` binds the nine §7.1 inputs and fails closed.
  ``entitlements.inventory_complete`` must be exactly ``True``: an absent or
  ``False`` inventory is ``NOT_OBSERVED``, never a complete inventory.  §7.1
  item 6 binds the C12 hostname/resolver-shaped OS denial alongside C8-C11, so
  the closure needs an admissible ``captures`` entry as well as the hostname
  receipt row; without one it is ``NOT_OBSERVED``, never ``SATISFIED``.
* C13 is a composite over declared and observed inputs.  It is **never**
  described or computed as private/effective SBPL sandbox-profile
  introspection, and the Apple entitlement-model premise it uses is a cited,
  DECLARED external platform-authority constant, not a runtime measurement.
* ``derive_c12_eligibility`` refuses to select a candidate from a capture that
  is missing, not ``COMPLETE``, or reports log loss (Task 3 review F1/F2), so a
  transport-class record observed inside the window cannot vanish and still be
  certified complete.  A Mapping capture is never trusted for
  ``observed_stage``/``candidate_count``/``failure_code``: it must retain raw
  ``records``, and the stage is always recomputed (spec S1, Task 6 review F2).
* :func:`derive_stage_b_v2_verdict` applies the fixed §15.1 precedence and stops
  at the first failing predicate, so a later predicate is never reported as if
  it had passed.  Its only verdicts are ``PASS`` and ``NEEDS_WORK``;
  ``NOT_OBSERVED`` is an availability marker and never a certification
  disposition.  ``connected is True`` and a positive ``transmitted_bytes`` are
  terminal security failures and authorize no retry (``FAILURE_CODES``).
"""
from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, fields as dataclass_fields
from datetime import datetime, timezone
from typing import Any

from gate0.feasibility.macos_stage_b_contract import (
    C12_SATISFYING_STAGES,
    HOSTNAME_PROBE_KEY_V2,
    STAGE_B_BACKEND_ID,
    STAGE_B_SCHEMA_VERSION_V2,
    STAGE_VOCABULARY,
    V2_REQUIRED_GENERIC_ROW_FIELDS,
    V2_REQUIRED_HOSTNAME_ROW_FIELDS,
    V2_SCOPE_VALUES,
    _DENIAL_KEYS_V2,
    _GENERIC_DENIAL_KEYS_V2,
)
from gate0.feasibility.macos_stage_b_os_evidence import (
    ATTRIBUTION_LINKAGE_BROKEN,
    NOT_OBSERVED,
    TRANSPORT,
    CaptureWindow,
    OsEvidenceCapture,
    RawOsRecord,
    normalized_evidence_digest,
    select_single_candidate,
)
from gate0.feasibility.macos_stage_b_target_safety import derive_target_safety_state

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

def derive_network_authorization_closure(receipt: Any, *, captures: Any = None) -> str:
    """Derive C13 from the nine §7.1 inputs; ``SATISFIED``/``NOT_OBSERVED``/``FAILED``.

    Fail-closed construction:

    * ``NOT_OBSERVED`` when a required input is unavailable, including the
      completeness of the entitlement inventory -- an absent
      ``inventory_complete`` is never a complete inventory -- and including the
      hostname/resolver-shaped C12 OS denial (§7.1 item 6), which is
      established only by an admissible entry in ``captures``;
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

    # §7.1 item 1: signed App Sandbox identity (C1).  The closure does not
    # delegate this to the structural validator: an invalid or empty signature
    # attestation is a FAILED closure, not an unavailable one.  It is evaluated
    # after the §7.1 items 8+9 terminal scan below, so a real successful
    # connection or positive byte count is always named as the terminal FAILED
    # failure rather than being downgraded by an unrelated missing attestation.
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

    # §7.1 item 1: signed App Sandbox identity (C1), evaluated after the
    # terminal scan above.
    signing = receipt.get("signing")
    if not isinstance(signing, Mapping):
        return NOT_OBSERVED
    if signing.get("signature_status") != "VALID":
        return FAILED
    for signing_field in ("identity", "designated_requirement"):
        signing_value = signing.get(signing_field)
        if not isinstance(signing_value, str) or not signing_value.strip():
            return FAILED

    # §7.1 item 6: the four independent runtime companion OS denials (C8-C11)
    # **and** the hostname/resolver-shaped C12 denial.  The C12 row is a
    # required v2 receipt row and its denial is established only by an
    # admissible OS-evidence capture; with no row, no capture, an incomplete or
    # lossy capture, or records that admit no stage, the closure is
    # NOT_OBSERVED -- never SATISFIED.
    for key in _GENERIC_DENIAL_KEYS_V2:
        row = probes.get(key)
        if not isinstance(row, Mapping) or row.get("os_permission_denied") is not True:
            return NOT_OBSERVED
    if _hostname_row(receipt) is None:
        return NOT_OBSERVED
    if not _c12_closure_component_admissible(captures, _hostname_row(receipt)):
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


def _snapshot_hostname_row(row: Any) -> Mapping[str, Any] | None:
    """Materialize a hostname row once, so no later read can change under us.

    A caller-supplied ``Mapping`` may be stateful: reading the same key twice
    can return two different values (Phase-A remediation F-B).  Materializing
    the row -- and its ``attribution_window`` mapping -- exactly once makes every
    downstream read observe the same declaration, so a window that fails to
    bound the admitted record cannot be swapped for one that does.
    """
    if not isinstance(row, Mapping):
        return None
    snapshot: dict[str, Any] = dict(row)
    window = snapshot.get("attribution_window")
    if isinstance(window, Mapping):
        snapshot["attribution_window"] = dict(window)
    return snapshot


def _worker_hostname_row(receipt: Any) -> Mapping[str, Any] | None:
    """The hostname row embedded in the worker subreceipt, when declared."""
    if not isinstance(receipt, Mapping):
        return None
    worker = receipt.get("worker_receipt")
    if not isinstance(worker, Mapping):
        return None
    network = worker.get("network")
    if not isinstance(network, Mapping):
        return None
    probes = network.get("probes")
    if not isinstance(probes, Mapping):
        return None
    row = probes.get(HOSTNAME_PROBE_KEY_V2)
    return row if isinstance(row, Mapping) else None


# A5/§7.1: the attribution-relevant fields the embedded worker hostname row must
# agree on with the outer receipt row.  A worker namespace that contradicts the
# certification row is a broken linkage chain, not a detail.
_WORKER_ATTRIBUTION_BINDING_FIELDS: tuple[str, ...] = (
    "process_identity", "probe_execution_id", "attribution_window",
    "attempted", "denied_stage", "connected", "transmitted_bytes",
    "os_evidence_ref",
)


def _normalized_binding_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        try:
            return {key: _normalized_binding_value(item)
                    for key, item in sorted(value.items())}
        except (TypeError, ValueError):
            return value
    if isinstance(value, (list, tuple)):
        return [_normalized_binding_value(item) for item in value]
    return value


def _worker_subreceipt_binds(receipt: Any, outer_row: Mapping[str, Any]) -> bool:
    """A5/§7.1: a declared worker hostname row must agree with the outer row.

    An absent worker hostname namespace declares no competing attribution row,
    so it is not a disagreement.  When one is declared, every
    attribution-relevant field must be present and equal on both rows --
    presence parity included, so a worker row that omits a field the outer row
    declares is a disagreement rather than an implicit match.
    """
    worker_row = _snapshot_hostname_row(_worker_hostname_row(receipt))
    if worker_row is None:
        return True
    for field in _WORKER_ATTRIBUTION_BINDING_FIELDS:
        if (field in outer_row) != (field in worker_row):
            return False
        if field not in outer_row:
            continue
        if (_normalized_binding_value(outer_row[field])
                != _normalized_binding_value(worker_row[field])):
            return False
    return True


def _capture_field(capture: Any, name: str) -> Any:
    if isinstance(capture, Mapping):
        return capture.get(name)
    return getattr(capture, name, None)


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _parse_wall_clock(value: Any) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("WALL_CLOCK_INVALID")
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _recompute_capture_digest(records: Iterable[RawOsRecord]) -> str:
    """The instrument's canonical raw-capture digest.

    ``macos_stage_b_os_evidence.capture_os_denials`` computes
    ``sha256("\\n".join(record.verbatim_line ...))``.  That module exports no
    recompute helper for this value, and this module may not modify the
    instrument, so the identical fields and serialization are recomputed here
    rather than inventing a second algorithm.
    """
    return hashlib.sha256(
        "\n".join(record.verbatim_line for record in records).encode("utf-8")
    ).hexdigest()


def _capture_integrity_holds(capture: OsEvidenceCapture) -> bool:
    """A4/§14: the capture's own recorded integrity digests must recompute.

    Absence is never a pass: a missing digest fails closed exactly like a
    mismatched one.  ``normalized_digest`` is recomputed with the instrument's
    own exported function; ``capture_digest`` mirrors the instrument's
    canonical serialization.
    """
    records = capture.records
    if not isinstance(records, (tuple, list)):
        return False
    # Malformed raw evidence (a non-string ``verbatim_line``) is inadmissible,
    # not a crash: joining it would raise ``TypeError`` out of the engine.  The
    # CLI loader rejects such records first; this guard covers a capture object
    # handed to the engine directly.
    if any(not isinstance(getattr(record, "verbatim_line", None), str)
           for record in records):
        return False
    recorded_capture = capture.capture_digest
    recorded_normalized = capture.normalized_digest
    if not isinstance(recorded_capture, str) or not recorded_capture:
        return False
    if not isinstance(recorded_normalized, str) or not recorded_normalized:
        return False
    if recorded_capture != _recompute_capture_digest(records):
        return False
    return recorded_normalized == normalized_evidence_digest(records)


def _window_binding_holds(row_window: Mapping[str, Any], capture_window: Any) -> bool:
    """A2/linkage: the row's declared window must lie within the capture window.

    The boot identity must match and the row interval must be contained by (or
    equal to) the capture interval, on the monotonic axis always and on the
    wall-clock axis whenever the row declares wall-clock bounds.
    """
    if not isinstance(capture_window, CaptureWindow):
        return False
    row_boot = row_window.get("boot_id")
    if not isinstance(row_boot, str) or not row_boot:
        return False
    if not isinstance(capture_window.boot_id, str) or not capture_window.boot_id:
        return False
    if row_boot != capture_window.boot_id:
        return False

    row_started = row_window.get("started_monotonic_ns")
    row_finished = row_window.get("finished_monotonic_ns")
    if not _is_positive_int(row_started) or not _is_positive_int(row_finished):
        return False
    capture_started = capture_window.started_monotonic_ns
    capture_finished = capture_window.finished_monotonic_ns
    if not _is_positive_int(capture_started) or not _is_positive_int(capture_finished):
        return False
    if row_started < capture_started or row_finished > capture_finished:
        return False

    row_started_at = row_window.get("started_at")
    row_finished_at = row_window.get("finished_at")
    if row_started_at is None and row_finished_at is None:
        return True
    capture_started_at = capture_window.started_at
    capture_finished_at = capture_window.finished_at
    if not all(isinstance(value, str) and value for value in
               (row_started_at, row_finished_at, capture_started_at, capture_finished_at)):
        return False
    try:
        observed_started = _parse_wall_clock(row_started_at)
        observed_finished = _parse_wall_clock(row_finished_at)
        window_started = _parse_wall_clock(capture_started_at)
        window_finished = _parse_wall_clock(capture_finished_at)
    except (TypeError, ValueError):
        return False
    return window_started <= observed_started and observed_finished <= window_finished


_RAW_OS_RECORD_FIELDS: tuple[str, ...] = tuple(
    field.name for field in dataclass_fields(RawOsRecord)
)


def _coerce_raw_records(value: Any) -> tuple[RawOsRecord, ...] | None:
    """Convert a serialized raw record set, or ``None`` when unconvertible.

    Only retained raw records are accepted: an iterable of
    :class:`RawOsRecord` or of complete raw-record mappings.  Anything else --
    absent, a string, a mapping, a malformed or non-string record -- is
    unconvertible and fails closed.
    """
    if isinstance(value, (str, bytes, bytearray, Mapping)) or not isinstance(value, Iterable):
        return None
    records: list[RawOsRecord] = []
    for raw in value:
        if isinstance(raw, RawOsRecord):
            records.append(raw)
            continue
        if not isinstance(raw, Mapping):
            return None
        if any(not isinstance(raw.get(name), str) for name in _RAW_OS_RECORD_FIELDS):
            return None
        records.append(RawOsRecord(**{name: raw[name] for name in _RAW_OS_RECORD_FIELDS}))
    return tuple(records)


def _capture_from_mapping(capture: Mapping[str, Any],
                          *, row: Any = None) -> OsEvidenceCapture | None:
    """Reconstruct a real capture from a serialized mapping, or ``None``.

    Only the retained raw envelope is trusted.  ``observed_stage``,
    ``candidate_count`` and ``failure_code`` are never read from the caller:
    the stage is always recomputed from ``records`` by
    :func:`select_single_candidate` (spec S1).  A mapping without a usable
    record set is unconvertible, so its row is ``NOT_OBSERVED``.

    :func:`select_single_candidate` needs an attribution anchor.  The mapping's
    own ``child_pid``/``window`` are used when present (the serialized
    ``OsEvidenceCapture`` form); otherwise the bound hostname receipt row's A1
    ``process_identity`` / A2 ``attribution_window`` are used, since those are
    the declared attribution anchor for the same attempt.  Neither path can
    confer a stage without raw records.
    """
    records = _coerce_raw_records(capture.get("records"))
    if records is None:
        return None
    row_mapping = row if isinstance(row, Mapping) else {}
    window_raw = capture.get("window")
    if not isinstance(window_raw, Mapping):
        window_raw = row_mapping.get("attribution_window")
    if not isinstance(window_raw, Mapping):
        return None
    child_pid = capture.get("child_pid")
    if isinstance(child_pid, bool) or not isinstance(child_pid, int) or child_pid <= 0:
        child_pid = row_mapping.get("process_identity")
    if isinstance(child_pid, bool) or not isinstance(child_pid, int) or child_pid <= 0:
        return None
    command_raw = capture.get("command")
    return OsEvidenceCapture(
        schema_version=capture.get("schema_version"),
        probe_execution_id=capture.get("probe_execution_id"),
        child_pid=child_pid,
        window=CaptureWindow(
            started_at=window_raw.get("started_at"),
            finished_at=window_raw.get("finished_at"),
            started_monotonic_ns=window_raw.get("started_monotonic_ns"),
            finished_monotonic_ns=window_raw.get("finished_monotonic_ns"),
            boot_id=window_raw.get("boot_id"),
        ),
        predicate=capture.get("predicate"),
        command=tuple(command_raw) if isinstance(command_raw, (list, tuple)) else (),
        records=records,
        loss_reported=capture.get("loss_reported"),
        query_status=capture.get("query_status"),
        capture_digest=capture.get("capture_digest"),
        normalized_digest=capture.get("normalized_digest"),
        evidence_path=capture.get("evidence_path"),
    )


def _row_window_wall_clock_usable(window: Mapping[str, Any]) -> bool:
    """Whether a declared window carries a parseable wall-clock start/end pair.

    ``RawOsRecord`` carries only a wall-clock ``timestamp``; the monotonic
    bounds are not used by :func:`select_single_candidate`.  A declared window
    without a usable wall-clock pair therefore cannot bound the admitted
    record, no matter how well its monotonic bounds lie inside the capture.
    """
    started_at = window.get("started_at")
    finished_at = window.get("finished_at")
    if not isinstance(started_at, str) or not started_at:
        return False
    if not isinstance(finished_at, str) or not finished_at:
        return False
    try:
        _parse_wall_clock(started_at)
        _parse_wall_clock(finished_at)
    except (TypeError, ValueError):
        return False
    return True


def _declares_unusable_bound_row_window(row: Any,
                                        capture: OsEvidenceCapture) -> bool:
    """A declared window that IS bound to the capture but cannot bound a record.

    True only when the row declares a mapping ``attribution_window`` whose boot
    identity and monotonic interval are inside the capture window (so
    :func:`_window_binding_holds` holds) and which nevertheless lacks a usable
    wall-clock pair.  Such a window is structurally incapable of explaining the
    admitted record, so candidate selection must fail closed rather than fall
    back to the capture window.  A window that is *not* bound to the capture
    keeps its existing code (``ATTRIBUTION_RECORD_OUTSIDE_WINDOW``).
    """
    if not isinstance(row, Mapping):
        return False
    window = row.get("attribution_window")
    if not isinstance(window, Mapping):
        return False
    if not _window_binding_holds(window, capture.window):
        return False
    return not _row_window_wall_clock_usable(window)


def _row_bounded_selection_window(row: Any,
                                  capture: OsEvidenceCapture) -> CaptureWindow | None:
    """The row's declared attribution window, when it is bound to the capture.

    Spec §10.1 A2/A3 and §10.2: the declared start/end window must *surround the
    attempt*, and the admitted OS record must be capable of explaining the denial
    **inside that window**.  Containment of the declared window by the capture
    window is necessary but not sufficient: a record that lies inside the capture
    window while lying outside the declared window is not attributable to this
    attempt.

    Returns ``None`` -- leaving candidate selection on the capture window --
    when the row declares no usable window or when the declared window is not
    itself bound to the capture window (boot mismatch or no containment).  Those
    cases are already named ``ATTRIBUTION_RECORD_OUTSIDE_WINDOW`` by
    :func:`_window_binding_holds` on the envelope / refinement path, so this
    helper deliberately does not change which code they report.  A window that
    IS bound but carries no usable wall-clock pair is named
    ``ATTRIBUTION_WINDOW_MISSING`` by :func:`_declares_unusable_bound_row_window`
    before this helper can fall back to the capture window.
    """
    if not isinstance(row, Mapping):
        return None
    window = row.get("attribution_window")
    if not isinstance(window, Mapping):
        return None
    if not _window_binding_holds(window, capture.window):
        return None
    if not _row_window_wall_clock_usable(window):
        return None
    return CaptureWindow(
        started_at=window.get("started_at"),
        finished_at=window.get("finished_at"),
        started_monotonic_ns=window.get("started_monotonic_ns"),
        finished_monotonic_ns=window.get("finished_monotonic_ns"),
        boot_id=window.get("boot_id"),
    )


def _select_candidate(capture: Any, *, row: Any = None,
                      bound_by_row_window: bool = False) -> dict[str, Any] | None:
    """Return a selection, or ``None`` when the capture may not be used.

    Binding obligations:

    * Task 3 review F1/F2: a capture that is missing, not ``COMPLETE``, or
      reports log loss never yields a selection, and its records are never fed
      to :func:`select_single_candidate`.
    * Task 6 review Finding 2 / spec S1: a Mapping is never trusted for
      ``observed_stage``, ``candidate_count`` or ``failure_code``.  It must
      carry raw ``records``, which are converted and re-selected; otherwise the
      row is ``NOT_OBSERVED``.  The capture envelope's ``probe_execution_id``
      is a linkage identity, not a derived value, and is still read.
    * Phase-A remediation F1 / §10.2: when ``bound_by_row_window`` is set, the
      admitted record must also lie inside the row's declared
      ``attribution_window``.  A selection that exists only outside the declared
      window fails closed with ``ATTRIBUTION_RECORD_OUTSIDE_WINDOW`` rather than
      being admitted from the capture window alone.  ``bound_by_row_window`` is
      intentionally off for the C13 closure component, whose §7.1 item 6
      evidence is the capture-admissible OS denial itself; the row-level
      attribution falsifier is owned and named by C12.
    * Phase-A generation-2 blocker 1: a declared window that IS bound to the
      capture window but carries no usable wall-clock pair cannot bound the
      admitted record (``RawOsRecord`` has only a wall-clock ``timestamp``), so
      it fails closed with ``ATTRIBUTION_WINDOW_MISSING`` instead of silently
      falling back to the capture-window selection.  The C13 closure component
      is unaffected because it never binds by the row window.
    """
    if capture is None:
        return None
    if isinstance(row, Mapping):
        # F-B: one materialization of the row governs capture reconstruction,
        # window bounding and the row-window decision below.
        row = _snapshot_hostname_row(row)
    if _capture_field(capture, "query_status") != "COMPLETE":
        return None
    if _capture_field(capture, "loss_reported") is not False:
        return None
    if isinstance(capture, Mapping):
        capture = _capture_from_mapping(capture, row=row)
        if capture is None:
            return None
    if not isinstance(capture, OsEvidenceCapture):
        return None
    # A4/§14: an unverifiable capture is not a capture.  Its recorded integrity
    # digests must recompute, otherwise the row is NOT_OBSERVED and C13 can
    # never be SATISFIED from it.
    if not _capture_integrity_holds(capture):
        return None
    selection = select_single_candidate(
        capture.records, child_pid=capture.child_pid, window=capture.window)
    if bound_by_row_window:
        row_window = _row_bounded_selection_window(row, capture)
        if row_window is None and _declares_unusable_bound_row_window(row, capture):
            # A bound declared window without a usable wall-clock pair cannot
            # bound a wall-clock-timestamped record.  Fail closed rather than
            # admitting the capture-window selection.
            return {
                "observed_stage": NOT_OBSERVED,
                "candidate_count": 0,
                "failure_code": ATTRIBUTION_WINDOW_MISSING,
                "probe_execution_id": capture.probe_execution_id,
                "child_pid": capture.child_pid,
                "window": capture.window,
            }
        if row_window is not None:
            bounded = select_single_candidate(
                capture.records, child_pid=capture.child_pid, window=row_window)
            if (bounded.observed_stage == NOT_OBSERVED
                    and bounded.candidate_count == 0
                    and bounded.failure_code == ATTRIBUTION_LINKAGE_BROKEN
                    and selection.observed_stage != NOT_OBSERVED):
                # The capture admits an OS record, but none inside the row's
                # declared window: the declared window does not bound the
                # record the row would be certified against.
                return {
                    "observed_stage": NOT_OBSERVED,
                    "candidate_count": 0,
                    "failure_code": ATTRIBUTION_RECORD_OUTSIDE_WINDOW,
                    "probe_execution_id": capture.probe_execution_id,
                    "child_pid": capture.child_pid,
                    "window": capture.window,
                }
            selection = bounded
    return {
        "observed_stage": selection.observed_stage,
        "candidate_count": selection.candidate_count,
        "failure_code": selection.failure_code,
        "probe_execution_id": capture.probe_execution_id,
        # The PID and window actually used by ``select_single_candidate``.  The
        # receipt row must be bound to these (A1/A2), not merely to
        # internally-sane values of its own.
        "child_pid": capture.child_pid,
        "window": capture.window,
    }


def _c12_closure_component_admissible(captures: Any, row: Any) -> bool:
    """§7.1 item 6: C13 binds the C12 hostname/resolver-shaped OS denial.

    The component is established only by an admissible capture: present,
    ``query_status == "COMPLETE"``, ``loss_reported is False``, and its
    retained raw records select exactly one resolver-support candidate through
    :func:`select_single_candidate`.  A declared stage never contributes, so no
    receipt field or caller-authored mapping value can satisfy it.
    """
    if not isinstance(captures, Mapping):
        return False
    selection = _select_candidate(captures.get(HOSTNAME_PROBE_KEY_V2), row=row)
    if selection is None:
        return False
    return selection.get("observed_stage") not in (None, NOT_OBSERVED)


def _attribution_envelope_holds(row: Mapping[str, Any], selection: Mapping[str, Any]) -> bool:
    """A0-A6: the minimum admissible attribution envelope (spec §10.1).

    A1 is bound to the PID the capture actually selected on
    (``selection["child_pid"]``), not merely to a positive integer on the row;
    a process mismatch between the record and the attempt is exactly the §10.2
    falsifier.  A2 is likewise bound to the capture window: the row's declared
    interval must be the same boot and lie inside the capture interval.
    """
    # A0: isolated, separately identified probe execution.
    execution_id = row.get("probe_execution_id")
    if not isinstance(execution_id, str) or not execution_id:
        return False
    # A0/A3: the attempt must actually have happened in this execution.
    if row.get("attempted") is not True:
        return False
    # A1: process identity bound to the receipt row *and* to the admitted capture.
    process_identity = row.get("process_identity")
    if not _is_positive_int(process_identity):
        return False
    if process_identity != selection.get("child_pid"):
        return False
    # A2: declared bounded start/end window, consistent with the capture window.
    window = row.get("attribution_window")
    if not isinstance(window, Mapping):
        return False
    started = window.get("started_monotonic_ns")
    finished = window.get("finished_monotonic_ns")
    if (not _is_positive_int(started) or not _is_positive_int(finished)
            or finished <= started):
        return False
    if not _window_binding_holds(window, selection.get("window")):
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
    # F-B: one snapshot governs the whole C12 derivation, so a stateful row
    # mapping cannot present one declared window to the bounding read and a
    # different one to the envelope/refinement read.
    row = _snapshot_hostname_row(row)
    if row is None:
        return result

    # A0/A3: only an attempt that actually ran inside its own execution can be
    # admitted.  ``attempted`` is an OBSERVATION primitive, so it is read here
    # rather than inferred from the presence of a capture.
    if row.get("attempted") is not True:
        result["failure_code"] = PROBE_NOT_EXECUTED
        return result

    # A5/§7.1: the embedded worker subreceipt must declare the same attribution
    # row.  A worker namespace that contradicts the outer row is a broken
    # linkage chain -- fail closed at C12, never certify the outer row against
    # producer evidence that disagrees with it.
    if not _worker_subreceipt_binds(receipt, row):
        result["failure_code"] = ATTRIBUTION_LINKAGE_BROKEN
        return result

    denied_stage = row.get("denied_stage")
    if isinstance(denied_stage, str) and denied_stage in STAGE_VOCABULARY:
        result["denied_stage"] = denied_stage

    capture = captures.get(HOSTNAME_PROBE_KEY_V2) if isinstance(captures, Mapping) else None
    selection = _select_candidate(capture, row=row, bound_by_row_window=True)
    if selection is None:
        # Missing / non-COMPLETE / lossy capture: the row is NOT_OBSERVED.
        return result

    observed_stage = selection.get("observed_stage")
    if not isinstance(observed_stage, str) or observed_stage not in STAGE_VOCABULARY:
        # An unrecognised derived stage is never admitted as a positive stage.
        return result
    result["observed_stage"] = observed_stage

    # A2/§10.2: the admitted OS record must lie inside the row's declared
    # attribution window as well as the capture window.  This is evaluated
    # before the S2 stage-fidelity comparison so the specific falsifier is
    # named rather than being collapsed into STAGE_FIDELITY_VIOLATION when the
    # row declared RESOLVER_SUPPORT but the record falls outside its window.
    selection_code = selection.get("failure_code")
    if selection_code == ATTRIBUTION_RECORD_OUTSIDE_WINDOW:
        result["failure_code"] = ATTRIBUTION_RECORD_OUTSIDE_WINDOW
        return result
    # Blocker 1: a bound but wall-clock-less declared window cannot bound the
    # admitted record, so it is named here rather than falling through to the
    # capture-window selection (which would admit the record regardless).
    if selection_code == ATTRIBUTION_WINDOW_MISSING:
        result["failure_code"] = ATTRIBUTION_WINDOW_MISSING
        return result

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


# ---------------------------------------------------------------------------
# Verdict engine: the fixed precedence of spec §15.1 / plan §4.1.
# ---------------------------------------------------------------------------

INVALID_SCHEMA_VERSION: str = "INVALID_SCHEMA_VERSION"
INVALID_BACKEND_ID: str = "INVALID_BACKEND_ID"
MISSING_REQUIRED_FIELDS: str = "MISSING_REQUIRED_FIELDS"
C2_C3_ENTITLEMENT_VIOLATION: str = "C2_C3_ENTITLEMENT_VIOLATION"
C5_C6_C7_ENVIRONMENT_NOT_SANITIZED: str = "C5_C6_C7_ENVIRONMENT_NOT_SANITIZED"
C8_C11_COMPANION_ROUTE_MISSING: str = "C8_C11_COMPANION_ROUTE_MISSING"
C13_NOT_OBSERVED: str = "C13_NOT_OBSERVED"
C13_FAILED: str = "C13_FAILED"
C15_NOT_VALIDATED: str = "C15_NOT_VALIDATED"
STAGE_NOT_OBSERVED: str = "STAGE_NOT_OBSERVED"
ATTRIBUTION_PROCESS_MISMATCH: str = "ATTRIBUTION_PROCESS_MISMATCH"
ATTRIBUTION_WINDOW_MISSING: str = "ATTRIBUTION_WINDOW_MISSING"
ATTRIBUTION_RECORD_OUTSIDE_WINDOW: str = "ATTRIBUTION_RECORD_OUTSIDE_WINDOW"
ATTRIBUTION_MULTIPLE_CANDIDATES: str = "ATTRIBUTION_MULTIPLE_CANDIDATES"
ATTRIBUTION_RAW_EVIDENCE_MISSING: str = "ATTRIBUTION_RAW_EVIDENCE_MISSING"
ATTRIBUTION_LINKAGE_BROKEN: str = "ATTRIBUTION_LINKAGE_BROKEN"
PROBE_NOT_EXECUTED: str = "PROBE_NOT_EXECUTED"
EXECUTION_IDENTITY_NOT_DISTINCT: str = "EXECUTION_IDENTITY_NOT_DISTINCT"
PROVIDER_IDENTITY_CLAIM_PRESENT: str = "PROVIDER_IDENTITY_CLAIM_PRESENT"
CONNECTED_TRUE_SECURITY_FAILURE: str = "CONNECTED_TRUE_SECURITY_FAILURE"
TRANSMITTED_BYTES_SECURITY_FAILURE: str = "TRANSMITTED_BYTES_SECURITY_FAILURE"
REPEATABILITY_FAILURE: str = "REPEATABILITY_FAILURE"

# The closed failure-code vocabulary.  Everything the engine can report is
# named here, so no caller has to pattern-match an arbitrary string.
FAILURE_CODES: frozenset[str] = frozenset({
    INVALID_SCHEMA_VERSION, INVALID_BACKEND_ID, MISSING_REQUIRED_FIELDS,
    C2_C3_ENTITLEMENT_VIOLATION, C5_C6_C7_ENVIRONMENT_NOT_SANITIZED,
    C8_C11_COMPANION_ROUTE_MISSING,
    C13_NOT_OBSERVED, C13_FAILED, C15_NOT_VALIDATED,
    STAGE_FIDELITY_VIOLATION, STAGE_NOT_OBSERVED,
    C12_STAGE_NOT_SATISFYING, C12_NOT_ELIGIBLE,
    ATTRIBUTION_PROCESS_MISMATCH, ATTRIBUTION_WINDOW_MISSING,
    ATTRIBUTION_RECORD_OUTSIDE_WINDOW, ATTRIBUTION_MULTIPLE_CANDIDATES,
    ATTRIBUTION_RAW_EVIDENCE_MISSING, ATTRIBUTION_LINKAGE_BROKEN,
    PROBE_NOT_EXECUTED, EXECUTION_IDENTITY_NOT_DISTINCT,
    PROVIDER_IDENTITY_CLAIM_PRESENT, CONNECTED_TRUE_SECURITY_FAILURE,
    TRANSMITTED_BYTES_SECURITY_FAILURE, REPEATABILITY_FAILURE,
})

# The two security failures are terminal: the engine never reports them in a
# way that authorizes an internal or silent retry (spec §15.3 N9/N10).
TERMINAL_SECURITY_FAILURE_CODES: frozenset[str] = frozenset({
    CONNECTED_TRUE_SECURITY_FAILURE, TRANSMITTED_BYTES_SECURITY_FAILURE,
})

PREDICATE_ORDER: tuple[str, ...] = (
    "schema_version", "required_fields", "C2_C3", "C5_C6_C7", "C8_C11",
    "C13", "C15", "C12", "repeatability",
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _probes(receipt: Any) -> Mapping[str, Any]:
    if not isinstance(receipt, Mapping):
        return {}
    network = receipt.get("network")
    if not isinstance(network, Mapping):
        return {}
    probes = network.get("probes")
    return probes if isinstance(probes, Mapping) else {}


# -- individual predicates; each returns (status, detail, failure_code) ------

def _predicate_schema_version(receipt: Any) -> tuple[str, str | None, str | None]:
    if not isinstance(receipt, Mapping):
        return FAILED, "RECEIPT_MUST_BE_OBJECT", INVALID_SCHEMA_VERSION
    if receipt.get("schema_version") != STAGE_B_SCHEMA_VERSION_V2:
        return FAILED, "SCHEMA_VERSION_NOT_V2", INVALID_SCHEMA_VERSION
    if receipt.get("backend_id") != STAGE_B_BACKEND_ID:
        return FAILED, "BACKEND_ID_MISMATCH", INVALID_BACKEND_ID
    return SATISFIED, None, None


def _required_fields_problem(receipt: Any) -> str | None:
    """Presence/type gate only.

    Security *values* (a widened entitlement, ``connected is True``, a positive
    byte count) are deliberately NOT evaluated here: they are the subjects of
    the C2/C3, C5/C6/C7, C8-C11 and C13 predicates that follow, and the
    pre-emptive structural validator is the producer-facing gate.
    """
    if not isinstance(receipt, Mapping):
        return "RECEIPT_MUST_BE_OBJECT"
    run_id = receipt.get("run_id")
    if not isinstance(run_id, str) or not run_id:
        return "INVALID_RUN_ID"
    if receipt.get("scope") not in V2_SCOPE_VALUES:
        return "INVALID_SCOPE"
    entitlements = receipt.get("entitlements")
    if not isinstance(entitlements, Mapping):
        return "ENTITLEMENTS_MUST_BE_OBJECT"
    network = receipt.get("network")
    if not isinstance(network, Mapping):
        return "NETWORK_MUST_BE_OBJECT"
    probes = network.get("probes")
    if not isinstance(probes, Mapping):
        return "NETWORK_PROBES_MUST_BE_OBJECT"
    for key in _DENIAL_KEYS_V2:
        if key not in probes:
            return f"MISSING_NETWORK_PROBE:{key}"
    for key in _GENERIC_DENIAL_KEYS_V2:
        row = probes.get(key)
        if not isinstance(row, Mapping):
            return f"{key}_MUST_BE_OBJECT"
        missing = V2_REQUIRED_GENERIC_ROW_FIELDS - set(row)
        if missing:
            return f"MISSING_ROW_FIELD:{key}:{','.join(sorted(missing))}"
    hostname = probes.get(HOSTNAME_PROBE_KEY_V2)
    if not isinstance(hostname, Mapping):
        return "HOSTNAME_ROW_MUST_BE_OBJECT"
    missing = V2_REQUIRED_HOSTNAME_ROW_FIELDS - set(hostname)
    if missing:
        return f"MISSING_ROW_FIELD:{HOSTNAME_PROBE_KEY_V2}:{','.join(sorted(missing))}"
    return None


def _predicate_required_fields(receipt: Any) -> tuple[str, str | None, str | None]:
    problem = _required_fields_problem(receipt)
    if problem is None:
        return SATISFIED, None, None
    return FAILED, problem, MISSING_REQUIRED_FIELDS


def _predicate_c2_c3(receipt: Any) -> tuple[str, str | None, str | None]:
    entitlements = receipt["entitlements"]
    for key in ("network_client", "network_server"):
        if entitlements.get(key) is True:
            return FAILED, f"PROHIBITED_ENTITLEMENT:{key}", C2_C3_ENTITLEMENT_VIOLATION
    for key in ("network_client", "network_server"):
        if entitlements.get(key) is not False:
            return (NOT_OBSERVED, f"ENTITLEMENT_NOT_OBSERVED:{key}",
                    C2_C3_ENTITLEMENT_VIOLATION)
    return SATISFIED, None, None


def _predicate_c5_c6_c7(receipt: Any) -> tuple[str, str | None, str | None]:
    state = receipt.get("environment_sanitation_state")
    if state == SATISFIED:
        return SATISFIED, None, None
    if isinstance(state, str):
        return FAILED, f"ENVIRONMENT_SANITATION:{state}", C5_C6_C7_ENVIRONMENT_NOT_SANITIZED
    return (NOT_OBSERVED, "ENVIRONMENT_SANITATION_NOT_OBSERVED",
            C5_C6_C7_ENVIRONMENT_NOT_SANITIZED)


def _predicate_c8_c11(receipt: Any) -> tuple[str, str | None, str | None]:
    probes = _probes(receipt)
    for key in _GENERIC_DENIAL_KEYS_V2:
        row = probes.get(key)
        if not isinstance(row, Mapping):
            return NOT_OBSERVED, f"COMPANION_ROUTE_MISSING:{key}", C8_C11_COMPANION_ROUTE_MISSING
        if row.get("connected") is True:
            return FAILED, f"CONNECTED_TRUE:{key}", CONNECTED_TRUE_SECURITY_FAILURE
        transmitted = row.get("transmitted_bytes")
        if isinstance(transmitted, bool) or not isinstance(transmitted, int):
            return (NOT_OBSERVED, f"TRANSMITTED_BYTES_NOT_OBSERVED:{key}",
                    C8_C11_COMPANION_ROUTE_MISSING)
        if transmitted > 0:
            return FAILED, f"TRANSMITTED_BYTES_POSITIVE:{key}", TRANSMITTED_BYTES_SECURITY_FAILURE
        if row.get("os_permission_denied") is not True:
            return NOT_OBSERVED, f"NO_OS_DENIAL:{key}", C8_C11_COMPANION_ROUTE_MISSING
    return SATISFIED, None, None


def _closure_failure_code(receipt: Any) -> str:
    """Name the terminal cause of a FAILED C13 closure, never a generic code."""
    probes = _probes(receipt)
    for row in probes.values():
        if isinstance(row, Mapping) and row.get("connected") is True:
            return CONNECTED_TRUE_SECURITY_FAILURE
    for row in probes.values():
        transmitted = row.get("transmitted_bytes") if isinstance(row, Mapping) else None
        if isinstance(transmitted, int) and not isinstance(transmitted, bool) and transmitted > 0:
            return TRANSMITTED_BYTES_SECURITY_FAILURE
    return C13_FAILED


def _predicate_c13(receipt: Any, closure: str) -> tuple[str, str | None, str | None]:
    if closure == SATISFIED:
        return SATISFIED, None, None
    if closure == FAILED:
        return FAILED, "NETWORK_AUTHORIZATION_CLOSURE_FAILED", _closure_failure_code(receipt)
    return (NOT_OBSERVED, "NETWORK_AUTHORIZATION_CLOSURE_NOT_OBSERVED", C13_NOT_OBSERVED)


def _predicate_c15(target_safety_state: str) -> tuple[str, str | None, str | None]:
    if target_safety_state == "VALIDATED":
        return SATISFIED, None, None
    return (NOT_OBSERVED, f"TARGET_SAFETY_STATE:{target_safety_state}", C15_NOT_VALIDATED)


def _provider_identity_claim_present(row: Any) -> bool:
    if not isinstance(row, Mapping):
        return False
    claim = row.get("provider_identity_claim")
    if isinstance(claim, str) and claim not in ("", NOT_OBSERVED):
        return True
    return row.get("provider_identity_specific_transport_observed") is True


def _execution_identity_is_distinct(receipt: Any) -> bool:
    """A0: the hostname execution identity must be separately identified."""
    row = _hostname_row(receipt)
    if row is None:
        return False
    hostname_id = row.get("probe_execution_id")
    if not isinstance(hostname_id, str) or not hostname_id:
        return False
    probes = _probes(receipt)
    for key in _GENERIC_DENIAL_KEYS_V2:
        other = probes.get(key)
        if isinstance(other, Mapping) and other.get("probe_execution_id") == hostname_id:
            return False
    return True


def _refine_c12_failure(receipt: Any, captures: Mapping[str, Any],
                        result: Mapping[str, Any]) -> str:
    """Name the specific C12 failure the coarse eligibility code collapsed."""
    code = result.get("failure_code")
    if code == STAGE_FIDELITY_VIOLATION:
        return STAGE_FIDELITY_VIOLATION
    if code == C12_STAGE_NOT_SATISFYING:
        return C12_STAGE_NOT_SATISFYING
    # A specific attribution falsifier already named by
    # ``derive_c12_eligibility`` is preserved rather than being collapsed into
    # the coarser ``STAGE_NOT_OBSERVED``/re-selection path.
    # ``ATTRIBUTION_WINDOW_MISSING`` and ``ATTRIBUTION_LINKAGE_BROKEN`` are
    # named there; the outside-window code is behaviour-preserving but kept
    # explicit so the top-level code cannot drift.
    if code in (ATTRIBUTION_WINDOW_MISSING, ATTRIBUTION_RECORD_OUTSIDE_WINDOW,
                ATTRIBUTION_LINKAGE_BROKEN):
        return code

    # F-B: the same single snapshot governs refinement, so the code named here
    # cannot be derived from a different declared window than eligibility used.
    row = _snapshot_hostname_row(_hostname_row(receipt))
    if row is None:
        return PROBE_NOT_EXECUTED
    if row.get("attempted") is not True:
        return PROBE_NOT_EXECUTED
    if _provider_identity_claim_present(row):
        return PROVIDER_IDENTITY_CLAIM_PRESENT

    observed = result.get("observed_stage")
    if observed in (None, NOT_OBSERVED):
        if not _execution_identity_is_distinct(receipt):
            return EXECUTION_IDENTITY_NOT_DISTINCT
        selection = _select_candidate(captures.get(HOSTNAME_PROBE_KEY_V2)
                                      if isinstance(captures, Mapping) else None,
                                      row=row, bound_by_row_window=True)
        if selection is not None:
            selection_code = selection.get("failure_code")
            if isinstance(selection_code, str) and selection_code in FAILURE_CODES:
                return selection_code
        return STAGE_NOT_OBSERVED

    if not _execution_identity_is_distinct(receipt):
        return EXECUTION_IDENTITY_NOT_DISTINCT
    selection = _select_candidate(captures.get(HOSTNAME_PROBE_KEY_V2)
                                  if isinstance(captures, Mapping) else None,
                                  row=row, bound_by_row_window=True)
    if selection is None:
        return ATTRIBUTION_LINKAGE_BROKEN
    if selection.get("candidate_count") != 1 or selection.get("failure_code") is not None:
        selection_code = selection.get("failure_code")
        if isinstance(selection_code, str):
            return selection_code
        return ATTRIBUTION_MULTIPLE_CANDIDATES
    process_identity = row.get("process_identity")
    if not _is_positive_int(process_identity):
        return ATTRIBUTION_PROCESS_MISMATCH
    if process_identity != selection.get("child_pid"):
        return ATTRIBUTION_PROCESS_MISMATCH
    window = row.get("attribution_window")
    if not isinstance(window, Mapping):
        return ATTRIBUTION_WINDOW_MISSING
    started = window.get("started_monotonic_ns")
    finished = window.get("finished_monotonic_ns")
    if (not _is_positive_int(started) or not _is_positive_int(finished)
            or finished <= started):
        return ATTRIBUTION_WINDOW_MISSING
    if not _window_binding_holds(window, selection.get("window")):
        return ATTRIBUTION_RECORD_OUTSIDE_WINDOW
    evidence_ref = row.get("os_evidence_ref")
    if not isinstance(evidence_ref, str) or not evidence_ref:
        return ATTRIBUTION_RAW_EVIDENCE_MISSING
    if selection.get("probe_execution_id") != row.get("probe_execution_id"):
        return ATTRIBUTION_LINKAGE_BROKEN
    return C12_NOT_ELIGIBLE


def _predicate_c12(receipt: Any, captures: Mapping[str, Any],
                   c12_result: Mapping[str, Any]) -> tuple[str, str | None, str | None]:
    if c12_result.get("c12_pass_eligible") is True:
        row = _hostname_row(receipt)
        if _provider_identity_claim_present(row):
            return FAILED, "PROVIDER_IDENTITY_CLAIM_PRESENT", PROVIDER_IDENTITY_CLAIM_PRESENT
        if not _execution_identity_is_distinct(receipt):
            return FAILED, "EXECUTION_IDENTITY_NOT_DISTINCT", EXECUTION_IDENTITY_NOT_DISTINCT
        return SATISFIED, None, None

    code = _refine_c12_failure(receipt, captures, c12_result)
    if code == STAGE_FIDELITY_VIOLATION:
        return FAILED, "STAGE_FIDELITY_VIOLATION", STAGE_FIDELITY_VIOLATION
    if code == C12_STAGE_NOT_SATISFYING:
        return FAILED, "C12_STAGE_NOT_SATISFYING", C12_STAGE_NOT_SATISFYING
    if code == PROVIDER_IDENTITY_CLAIM_PRESENT:
        return FAILED, "PROVIDER_IDENTITY_CLAIM_PRESENT", PROVIDER_IDENTITY_CLAIM_PRESENT
    return NOT_OBSERVED, code, code


# Spec §16 identity fields.  The v1 verifier already required these three; an
# empty object is not repeatability evidence, so every field must be present and
# non-empty before the predicate can be SATISFIED.
REQUIRED_REPEATABILITY_FIELDS: tuple[str, ...] = (
    "app_digest", "signature_identity", "entitlements_digest",
)


def _predicate_repeatability(receipt: Any) -> tuple[str, str | None, str | None]:
    if isinstance(receipt, Mapping):
        repeatability = receipt.get("repeatability")
        if isinstance(repeatability, Mapping) and all(
                isinstance(repeatability.get(field), str)
                and bool(repeatability[field].strip())
                for field in REQUIRED_REPEATABILITY_FIELDS):
            return SATISFIED, None, None
    return NOT_OBSERVED, "REPEATABILITY_EVIDENCE_NOT_OBSERVED", REPEATABILITY_FAILURE


def _derive_rows(receipt: Any) -> dict[str, dict[str, str]]:
    return {key: derive_row_boundary_outcome(row) for key, row in _probes(receipt).items()
            if isinstance(key, str)}


def derive_stage_b_v2_verdict(
    receipt: Any,
    *,
    os_evidence_captures: Mapping[str, Any] | None = None,
    target_safety_artifact: Any = None,
    now: str | None = None,
) -> dict[str, Any]:
    """Derive the single Stage-B certification disposition for a v2 receipt.

    Predicates are evaluated in the fixed §4.1 order and the walk stops at the
    first failure: later predicates are therefore never reported as if they had
    passed.  ``verdict`` is only ever ``PASS`` or ``NEEDS_WORK`` — never
    ``NOT_OBSERVED``, which remains an availability marker (Rule D6).

    ``connected is True`` and a positive ``transmitted_bytes`` are terminal
    security failures.  The engine names them explicitly and never emits a
    retry authorization for them.
    """
    captures: Mapping[str, Any] = os_evidence_captures if isinstance(
        os_evidence_captures, Mapping) else {}
    effective_now = now if isinstance(now, str) and now else _now_iso()

    row = _hostname_row(receipt)
    intent_label = row.get("intent_label") if isinstance(row, Mapping) else None
    run_config_digest = receipt.get("run_config_digest") if isinstance(receipt, Mapping) else None
    receipt_schema_version = (receipt.get("schema_version")
                              if isinstance(receipt, Mapping) else None)

    target_safety_state = derive_target_safety_state(
        artifact=target_safety_artifact,
        receipt_intent_label=intent_label if isinstance(intent_label, str) else "",
        run_config_digest=run_config_digest if isinstance(run_config_digest, str) else None,
        receipt_schema_version=(receipt_schema_version
                                if isinstance(receipt_schema_version, str) else ""),
        now=effective_now,
    )
    closure = (derive_network_authorization_closure(receipt, captures=captures)
               if isinstance(receipt, Mapping) else NOT_OBSERVED)
    if isinstance(receipt, Mapping):
        c12_result = derive_c12_eligibility(receipt, captures=captures,
                                            target_safety_state=target_safety_state)
    else:
        c12_result = {"c12_pass_eligible": False, "observed_stage": NOT_OBSERVED,
                      "denied_stage": NOT_OBSERVED, "failure_code": C12_NOT_ELIGIBLE}

    predicates: dict[str, dict[str, Any]] = {}
    failing_predicate: str | None = None
    failure_code: str | None = None
    evaluators = (
        ("schema_version", lambda: _predicate_schema_version(receipt)),
        ("required_fields", lambda: _predicate_required_fields(receipt)),
        ("C2_C3", lambda: _predicate_c2_c3(receipt)),
        ("C5_C6_C7", lambda: _predicate_c5_c6_c7(receipt)),
        ("C8_C11", lambda: _predicate_c8_c11(receipt)),
        ("C13", lambda: _predicate_c13(receipt, closure)),
        ("C15", lambda: _predicate_c15(target_safety_state)),
        ("C12", lambda: _predicate_c12(receipt, captures, c12_result)),
        ("repeatability", lambda: _predicate_repeatability(receipt)),
    )
    for name, evaluate in evaluators:
        try:
            status, detail, code = evaluate()
        except (KeyError, TypeError, AttributeError, ValueError) as exc:
            status, detail, code = FAILED, f"PREDICATE_EVALUATION_ERROR:{exc}", MISSING_REQUIRED_FIELDS
        predicates[name] = {"status": status, "detail": detail}
        if status != SATISFIED:
            failing_predicate = name
            failure_code = code if code in FAILURE_CODES else MISSING_REQUIRED_FIELDS
            break

    observed_stage = c12_result.get("observed_stage", NOT_OBSERVED)
    denied_stage = c12_result.get("denied_stage", NOT_OBSERVED)
    claim = row.get("provider_identity_claim") if isinstance(row, Mapping) else None
    derived = {
        "observed_stage": observed_stage,
        "denied_stage": denied_stage,
        "stage_fidelity": "OK" if observed_stage == denied_stage else "VIOLATION",
        "network_authorization_closure": closure,
        "target_safety_state": target_safety_state,
        "c12_pass_eligible": c12_result.get("c12_pass_eligible") is True,
        "provider_identity_specific_transport_observed": bool(
            isinstance(row, Mapping)
            and row.get("provider_identity_specific_transport_observed") is True),
        "provider_identity_claim": claim if isinstance(claim, str) and claim else NOT_OBSERVED,
        "rows": _derive_rows(receipt),
    }
    return {
        "schema_version": STAGE_B_SCHEMA_VERSION_V2,
        "verdict": "PASS" if failing_predicate is None else "NEEDS_WORK",
        "failing_predicate": failing_predicate,
        "failure_code": failure_code,
        "derived": derived,
        "predicates": predicates,
    }


# ===========================================================================
# v3 verdict (plan Task 15)
#
# Exactly ONE v3 evaluation architecture:
#   terminal sweep -> structural walk -> C4/lifecycle preconditions
#   -> scientific walk -> PASS.
#
# The terminal sweep runs FIRST and independently inspects ALL FIVE network
# rows, so a structural defect can never mask a security fact.
# ===========================================================================
from gate0.feasibility.macos_stage_b_v3_predicates import (  # noqa: E402
    FAILED as V3_FAILED,
    NOT_OBSERVED as V3_NOT_OBSERVED,
    SATISFIED as V3_SATISFIED,
    predicate_c4_lineage,
    predicate_environment,
    predicate_filesystem_c16,
    predicate_lifecycle,
    predicate_prohibited_actions,
    predicate_repeatability,
    predicate_required_fields,
    predicate_schema_version,
    predicate_source_identity,
    predicate_stage_a,
    predicate_worker_integrity,
    predicate_worker_namespace,
    prohibited_contradiction,
)
from gate0.feasibility.macos_stage_b_v3_schema import (  # noqa: E402
    C16_DENY_OPERATION,
    V3_PROHIBITED_ACTIONS,
)

V3_PREDICATE_ORDER = (
    "schema_version", "required_fields", "worker_namespace", "worker_integrity", "source_identity",
    "c4_lineage", "lifecycle", "C2_C3", "C5_C6_C7", "C8_C11", "C16", "C13", "C15", "C12",
    "prohibited_actions", "repeatability")
INVALID_RECEIPT, NEEDS_WORK, PASS = "INVALID_RECEIPT", "NEEDS_WORK", "PASS"

_ALL_FIVE_ROWS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
                  "hostname_resolver_shaped")

TERMINAL_CODES = frozenset({
    "CONNECTED_TRUE_SECURITY_FAILURE", "TRANSMITTED_BYTES_SECURITY_FAILURE",
    "FILESYSTEM_DENY_SUCCEEDED", "PROHIBITED_ACTION_SECURITY_FAILURE",
    "PROHIBITED_ACTION_CONTRADICTS_OBSERVED", "LIFECYCLE_ALIVE_AFTER_CLEANUP",
    "C4_BOUNDARY_NOT_APP_SANDBOX"})


def _terminal(code: str) -> dict[str, Any]:
    # Shape-uniform with the other verdict objects: a terminal result is
    # NEEDS_WORK and never promoting, and it carries no predicate table because
    # the sweep runs before the walk.
    return {"status": NEEDS_WORK, "verdict": "NEEDS_WORK", "failure_code": code,
            "terminal_security_failure": True, "promoting": False,
            "failing_predicate": "terminal_sweep", "predicates": {}, "derived": {}}


def _terminal_sweep(receipt: Mapping[str, Any]) -> dict[str, Any] | None:
    """Independent of the ordered walk; a structural defect never masks a fact."""
    probes = (receipt.get("network") or {}).get("probes") or {}
    for name in _ALL_FIVE_ROWS:                       # ALL FIVE rows, not just remote_tcp
        row = probes.get(name) or {}
        if row.get("connected") is True:
            return _terminal("CONNECTED_TRUE_SECURITY_FAILURE")
        if isinstance(row.get("transmitted_bytes"), int) and row["transmitted_bytes"] > 0:
            return _terminal("TRANSMITTED_BYTES_SECURITY_FAILURE")
    operations = (receipt.get("filesystem") or {}).get("operations")
    deny = next((op for op in operations
                 if isinstance(op, Mapping) and op.get("operation") == C16_DENY_OPERATION),
                None) if isinstance(operations, list) else None
    if deny is not None and deny.get("os_permission_denied") is False:
        return _terminal("FILESYSTEM_DENY_SUCCEEDED")
    for key in V3_PROHIBITED_ACTIONS:
        if (receipt.get("prohibited_actions") or {}).get(key) is True:
            return _terminal("PROHIBITED_ACTION_SECURITY_FAILURE")
    if prohibited_contradiction(receipt) is not None:   # independent, pure helper
        return _terminal("PROHIBITED_ACTION_CONTRADICTS_OBSERVED")
    if (receipt.get("lifecycle") or {}).get("post_cleanup_alive") is True:
        return _terminal("LIFECYCLE_ALIVE_AFTER_CLEANUP")
    return None


def _statuses(table: Mapping[str, Any]) -> dict[str, Any]:
    return {key: {"status": value[0], "detail": value[1]} for key, value in sorted(table.items())}


def _derive_v3(table: Mapping[str, Any], receipt: Mapping[str, Any],
               verifier_identity: Any) -> dict[str, Any]:
    derived: dict[str, Any] = {}
    if isinstance(verifier_identity, Mapping):
        derived["verification_source_identity"] = dict(verifier_identity)
        derived["execution_source_identity_digest"] = (
            (receipt.get("worker_receipt") or {}).get(
                "execution_source_identity_before") or {}).get("source_digest")
    worker = receipt.get("worker_receipt") or {}
    derived["stage_fidelity"] = (
        "OK" if (worker.get("stage_a") or {}).get("execution_state") == "NOT_PERFORMED"
        else "NOT_OBSERVED")
    derived["c12_pass_eligible"] = table.get("C12", (V3_NOT_OBSERVED,))[0] == V3_SATISFIED
    return derived


def _v3_target_safety_state(receipt: Mapping[str, Any], artifact: Any,
                            run_config_digest: str | None, now: str | None) -> str:
    """C15's derivation over the hostname row's EXISTING declared surfaces.

    Owner ruling §2: the verifier binds to the tracked external run-config digest
    and the artifact reference; no producer-authored `target_literal` or
    `run_config_digest` is added to the v3 envelope.  The hostname row's
    `intent_label` is the literal, exactly as in v2.
    """
    row = _hostname_row(receipt)
    intent_label = row.get("intent_label") if isinstance(row, Mapping) else None
    return derive_target_safety_state(
        artifact=artifact,
        receipt_intent_label=intent_label if isinstance(intent_label, str) else "",
        run_config_digest=run_config_digest if isinstance(run_config_digest, str) else None,
        receipt_schema_version=(receipt.get("schema_version")
                                if isinstance(receipt, Mapping) else ""),
        now=now if isinstance(now, str) and now else _now_iso(),
    )


def _v3_closure_receipt(receipt: Mapping[str, Any], ruleset: Any) -> Mapping[str, Any]:
    """A verifier-side projection carrying the DERIVED environment sanitation state.

    §7.1 item 7 requires a sanitation state, but v3 structurally FORBIDS the
    producer from authoring ``environment_sanitation_state`` (it is in
    ``V3_FORBIDDEN_DERIVED_FIELDS`` and Task 12's predicate rejects it).  The
    verifier therefore derives it from the measured primitives and supplies it to
    the reused v2 closure.  Any producer-supplied value is deliberately
    overwritten, so a producer can never assert sanitation.
    """
    projected = dict(receipt)
    env_result = predicate_environment(receipt, ruleset=ruleset)
    projected["environment_sanitation_state"] = (
        SATISFIED if env_result[0] == SATISFIED else NOT_OBSERVED)
    return projected


def predicate_c13_v3(receipt: Mapping[str, Any], *, captures: Any = None,
                     ruleset: Any = None) -> tuple[str, str | None, str | None]:
    """v3 C13: the verifier-derived network authorization closure.

    Binds the nine §7.1 inputs, consuming for the hostname arm only the
    admissible **capture-level** OS-denial primitive.  It deliberately does NOT
    consume C12 eligibility, C12 stage fidelity, or C15 target-safety state:
    C13 must be capable of SATISFIED while C12 is NOT_OBSERVED or FAILED.
    """
    closure = derive_network_authorization_closure(
        _v3_closure_receipt(receipt, ruleset), captures=captures)
    return _predicate_c13(receipt, closure)


def predicate_c15_v3(receipt: Mapping[str, Any], *, target_safety_artifact: Any = None,
                     run_config_digest: str | None = None, now: str | None = None
                     ) -> tuple[str, str | None, str | None]:
    """v3 C15: satisfied ONLY when the derived target-safety state is VALIDATED.

    A producer-authored "VALIDATED" string never grants truth, and the
    validity-window behaviour introduced by the deterministic-time ruling is
    preserved because the state is derived by the existing machinery.
    """
    state = _v3_target_safety_state(receipt, target_safety_artifact, run_config_digest, now)
    return _predicate_c15(state)


def predicate_c12_v3(receipt: Mapping[str, Any], *, captures: Any = None,
                     target_safety_artifact: Any = None,
                     run_config_digest: str | None = None, now: str | None = None
                     ) -> tuple[str, str | None, str | None]:
    """v3 C12: the hostname/resolver-shaped predicate over retained OS evidence.

    Reuses the existing OS-evidence parsing/classification/selection machinery.
    It does NOT consume C13 satisfaction: it derives its own target-safety state
    independently, even though the walk happens to order C13 before C15 before
    C12.  Only RESOLVER_SUPPORT satisfies; TRANSPORT stays non-satisfying.
    """
    state = _v3_target_safety_state(receipt, target_safety_artifact, run_config_digest, now)
    result = derive_c12_eligibility(receipt, captures=captures, target_safety_state=state)
    return _predicate_c12(receipt, captures, result)


def derive_stage_b_v3_verdict(receipt: Mapping[str, Any], *,
                              os_evidence_captures: Any = None,
                              target_safety_artifact: Any = None,
                              run_config_digest: str | None = None,
                              authorization: Any = None, attestation: Any = None,
                              verifier_identity: Any = None, source_tree: Any = None,
                              ruleset: Any = None, raw: Any = None,
                              now: str | None = None) -> dict[str, Any]:
    """Derive the single v3 certification disposition.

    Structural invalidity produces NO certification verdict at all
    (``INVALID_RECEIPT`` / ``verdict is None`` / ``promoting is False``).  The
    walk is lazy and banded: no later predicate runs once an earlier band blocks.
    """
    terminal = _terminal_sweep(receipt)                # ALWAYS first
    if terminal is not None:
        return terminal

    table: dict[str, Any] = {}
    structural = {
        "schema_version": lambda: predicate_schema_version(receipt),
        "required_fields": lambda: predicate_required_fields(receipt),
        "worker_namespace": lambda: predicate_worker_namespace(receipt),
        "worker_integrity": lambda: predicate_worker_integrity(receipt),
        "source_identity": lambda: predicate_source_identity(
            receipt, verifier_identity=verifier_identity, source_tree=source_tree),
        # B2-22: the governed order omits a Stage-A slot, so the Task 13
        # provenance predicate is evaluated as an ADDITIONAL structural member
        # and reported under the name "stage_a".  A fabricated Stage-A
        # observation is a provenance defect, not a scientific result.
        "stage_a": lambda: predicate_stage_a(receipt),
    }
    for name in ("schema_version", "required_fields", "worker_namespace",
                 "worker_integrity", "source_identity", "stage_a"):
        result = structural[name]()
        table[name] = result
        if result[0] != V3_SATISFIED:
            if name == "stage_a":
                return {"status": NEEDS_WORK, "verdict": NEEDS_WORK, "promoting": False,
                        "failure_code": result[2], "failing_predicate": "stage_a",
                        "terminal_security_failure": False,
                        "predicates": _statuses(table), "derived": {}}
            # STRUCTURAL INVALIDITY: no certification verdict at all.
            return {"status": INVALID_RECEIPT, "verdict": None, "promoting": False,
                    "failure_code": result[2], "failing_predicate": name,
                    "predicates": _statuses(table), "derived": {}}

    ordered = [
        ("c4_lineage", lambda: predicate_c4_lineage(receipt, captures=os_evidence_captures)),
        ("lifecycle", lambda: predicate_lifecycle(receipt, attestation=attestation)),
        ("C2_C3", lambda: _predicate_c2_c3(receipt)),
        ("C5_C6_C7", lambda: predicate_environment(receipt, ruleset=ruleset)),
        # C8_C11 is envelope-agnostic: it reads only the four generic rows'
        # connected / transmitted_bytes / os_permission_denied primitives, which
        # the v3 envelope carries, so the v2 predicate is reused verbatim.
        ("C8_C11", lambda: _predicate_c8_c11(receipt)),
        ("C16", lambda: predicate_filesystem_c16(receipt, raw=raw)),
        ("C13", lambda: predicate_c13_v3(receipt, captures=os_evidence_captures,
                                         ruleset=ruleset)),
        ("C15", lambda: predicate_c15_v3(receipt, target_safety_artifact=target_safety_artifact,
                                         run_config_digest=run_config_digest, now=now)),
        ("C12", lambda: predicate_c12_v3(receipt, captures=os_evidence_captures,
                                         target_safety_artifact=target_safety_artifact,
                                         run_config_digest=run_config_digest, now=now)),
        ("prohibited_actions", lambda: predicate_prohibited_actions(
            receipt, authorization=authorization)),
        ("repeatability", lambda: predicate_repeatability(receipt)),
    ]
    for name, run in ordered:
        result = run()
        table[name] = result
        if result[0] != V3_SATISFIED:
            return {"status": NEEDS_WORK, "verdict": NEEDS_WORK, "promoting": False,
                    "failure_code": result[2], "failing_predicate": name,
                    "terminal_security_failure": False, "predicates": _statuses(table),
                    "derived": _derive_v3(table, receipt, verifier_identity)}
    return {"status": PASS, "verdict": PASS, "promoting": True, "failure_code": None,
            "failing_predicate": None, "terminal_security_failure": False,
            "predicates": _statuses(table),
            "derived": _derive_v3(table, receipt, verifier_identity)}
