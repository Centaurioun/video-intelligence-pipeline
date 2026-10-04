"""Shared Stage-B v2 fixture factories for the Gate-0 C2 test suite (Task 8).

This is the repository's only pytest configuration file.  It exists as a
``conftest.py`` rather than a plain helper module because the repository has no
``__init__.py`` files and no packaging metadata: pytest inserts each test file's
own directory into ``sys.path``, so a module living at ``tests/gate0/`` would not
be importable from both ``tests/gate0/unit`` and ``tests/gate0/integration``.
``PYTHONPATH=src`` remains mandatory and unaffected.

Two hardened gates shape every factory below:

* **C13 binds C8-C12.**  ``derive_network_authorization_closure(receipt,
  captures=...)`` is ``NOT_OBSERVED`` unless the four generic companion rows are
  OS-denied *and* an admissible hostname capture exists.  A mapping that merely
  declares ``observed_stage``/``candidate_count`` is not a capture.  Every
  capture factory here therefore carries complete raw-record entries (or real
  :class:`RawOsRecord` values) that ``select_single_candidate`` can re-select
  from the raw records themselves.
* **The v2 envelope is complete.**  ``worker_receipt.schema_version`` is
  ``stage-b-worker.v2``, ``bundle.app_sandbox`` is ``True``, ``signing`` carries
  a valid status plus identity and designated requirement, ``run_config_digest``
  is a real 64-hex SHA-256 (never the plan's non-digest placeholder),
  ``process_identity`` is an integer or ``None``, and no producer-authored
  DERIVED field appears at the receipt top level or in a probe row.

The five required fixture classes are ``v2_pass_candidate``,
``v2_c15_not_observed``, ``v2_c13_not_observed``, ``v2_c12_stage_case`` and
``target_safety_artifact``.  The supporting capture/row fixtures are shared so
the Task 5/6/7 files could migrate their local duplicates onto one source.
"""
from __future__ import annotations

from dataclasses import fields as dataclass_fields
import builtins
import copy
import hashlib
import json
import socket
import subprocess
import sys

import pytest

from gate0.canonical_json import canonical_bytes
from gate0.feasibility.macos_stage_b_source_identity import (
    VERIFIER_SCOPE_ID,
    source_identity_digest,
)
from gate0.feasibility.macos_stage_b_contract import (
    CERTIFIED_STAGE_A_CANDIDATE_SHA,
    ENVIRONMENT_ALLOWLIST_V3,
    HOSTNAME_PROBE_KEY_V2,
    PROHIBITED_ENV_CREDENTIAL_KEYS_V3,
    PROHIBITED_ENV_PROXY_KEYS_V3,
    STAGE_B_SCHEMA_VERSION_V2,
    STAGE_B_SCHEMA_VERSION_V3,
    WORKER_SCHEMA_VERSION_V2,
)
from gate0.feasibility.macos_stage_b_v3_schema import (
    CENSUS_METHOD,
    V3_PROHIBITED_ACTIONS,
)
from gate0.feasibility.macos_stage_b_os_evidence import (
    CaptureWindow,
    OsEvidenceCapture,
    RawOsRecord,
    normalized_evidence_digest,
)
from gate0.feasibility.macos_stage_b_target_safety import (
    TARGET_SAFETY_ARTIFACT_ROLE,
    TARGET_SAFETY_ARTIFACT_SCHEMA,
    TARGET_SAFETY_CHECK_IDS,
    TARGET_SAFETY_RULESET_VERSION,
    artifact_digest,
)

# ---------------------------------------------------------------------------
# Pinned values shared by every factory.
# ---------------------------------------------------------------------------

LITERAL = "stage-b-synthetic-resolver-probe.invalid"
NOW = "2026-09-13T12:00:00+00:00"
EXPIRES = "2026-09-14T12:00:00+00:00"

# A real SHA-256: the C15 binding compares digests, so a non-digest placeholder
# can never derive VALIDATED (plan Task 8 Step 1).
RUN_CONFIG_DIGEST = "a" * 64

HOSTNAME = HOSTNAME_PROBE_KEY_V2
GENERIC_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
ALL_PROBE_KEYS = GENERIC_KEYS + (HOSTNAME,)

RUN_ID = "run-1"
EXECUTION_ID = f"{RUN_ID}:{HOSTNAME}"
CHILD_PID = 7001

WINDOW_START = "2026-09-13T12:00:00+00:00"
WINDOW_END = "2026-09-13T12:00:01+00:00"
WINDOW_STARTED_MONOTONIC_NS = 1
WINDOW_FINISHED_MONOTONIC_NS = 2_000_000_000
BOOT_ID = "BOOT-1"
RECORD_TIMESTAMP = "2026-09-13T12:00:00.500000+00:00"

RESOLVER_TARGET = "/private/var/run/mDNSResponder"
SECOND_RESOLVER_TARGET = "remote:*:53"
TRANSPORT_TARGET = "remote:203.0.113.9:443"

SEMANTIC_ROLE = "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH"
OS_EVIDENCE_REF = "evidence/hostname.ndjson"
TARGET_SAFETY_REF = "docs/gate0/target-safety/x.json"

# §16 repeatability evidence.  An empty mapping is not evidence: the run-level
# identity fields must be present and non-empty for the predicate to be
# SATISFIED.  The values are synthetic but real, non-empty identities.
REPEATABILITY = {
    "app_digest": "9" * 64,
    "signature_identity": "Apple Development: synthetic",
    "entitlements_digest": "8" * 64,
}

# C1/§7.1 item 1: a signed App Sandbox identity must be attested.  Any minimal
# receipt used in a closure/C13 oracle carries this, because an absent or empty
# attestation is NOT_OBSERVED (or FAILED) rather than a passing closure.
SIGNING = {
    "signature_status": "VALID",
    "identity": "Apple Development: synthetic",
    "designated_requirement": "anchor apple generic",
}

# ---------------------------------------------------------------------------
# v3 pinned identities (plan Task 1 scaffolding, plan lines 46-54 and 1651-1659).
#
# These are the already-approved signing identity, the approved designated
# requirement form, and the baseline rendered entitlement-policy digest.  They
# are consumed by ``make_v3_receipt`` and by the Task 16/20 binding oracles.
# They are discovery/fail-closed values, never a grant of signing authority.
# ---------------------------------------------------------------------------
APPROVED_CN = "Apple Development: yiseri@gmail.com (67CW4SFWPM)"
DR_FORM = ('identifier "org.centaurioun.video-intelligence-pipeline.gate0.stageb" '
           'and anchor apple generic and certificate leaf[subject.CN]')
BASELINE_ENTITLEMENT_SHA = "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4"

# Task 15/C15: the externally retained, tracked v3 run-config digest.  Owner
# ruling §2: this is a VERIFIER-side binding to an external tracked value, never
# a producer-authored envelope field.
V3_RUN_CONFIG_DIGEST = "d" * 64

# ---------------------------------------------------------------------------
# Task 9: the runner attestation and its canonical digest.
#
# The v3 lifecycle predicate RECOMPUTES the attestation digest rather than
# trusting the producer's recorded value, so the fixture's recorded digest is
# derived from the same canonical serialization the predicate uses.
# ---------------------------------------------------------------------------
ATTESTATION = {
    "attestation_schema": "stage-b-runner-attestation.v3",
    "bundle_identifier": "org.centaurioun.video-intelligence-pipeline.gate0.stageb",
    "child_pid": 100,
    "child_exit_status": 0,
}


def canonical_digest(value) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def make_attestation() -> dict:
    return copy.deepcopy(ATTESTATION)


# ---------------------------------------------------------------------------
# Task 10: retained raw evidence for the C16 deny operation.
#
# The verifier RECOMPUTES the raw evidence digest from the retained bytes, so the
# fixture's recorded digest is derived from the same serialization the worker
# writes.  A digest that no retained payload can produce would make the C16
# oracle unsatisfiable, exactly as with the attestation digest (B2-19).
# ---------------------------------------------------------------------------
RAW_DENIAL_REF = "evidence/deny.txt"
RAW_DENIAL_PAYLOAD = {"operation": "deny_root_read", "outcome": "DENIED", "errno": 1}


def raw_evidence_bytes(payload) -> bytes:
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")


RAW_DENIAL_DIGEST = hashlib.sha256(raw_evidence_bytes(RAW_DENIAL_PAYLOAD)).hexdigest()


@pytest.fixture
def raw_denial():
    """The retained raw evidence, keyed by the reference the receipt records."""
    return {RAW_DENIAL_REF: raw_evidence_bytes(RAW_DENIAL_PAYLOAD)}


# ---------------------------------------------------------------------------
# Task 11: digest-verified authorization references for the four prohibited
# actions that have no runtime observable.
# ---------------------------------------------------------------------------

def _authorization_evidence(key: str) -> bytes:
    return raw_evidence_bytes({"authorization": key, "state": "NOT_PERFORMED"})


AUTHORIZATION = {
    "authorization_schema": "stage-b-v3-authorization.v1",
    "references": {
        key: {"ref": f"docs/gate0/authorizations/{key}.json",
              "digest": hashlib.sha256(_authorization_evidence(key)).hexdigest()}
        for key in ("issue17", "gate_promotion", "network_extension", "system_filtering")},
    "evidence": {
        f"docs/gate0/authorizations/{key}.json": _authorization_evidence(key)
        for key in ("issue17", "gate_promotion", "network_extension", "system_filtering")},
}


@pytest.fixture
def authorization():
    return copy.deepcopy(AUTHORIZATION)


# ---------------------------------------------------------------------------
# Task 12: the contract-owned v3 environment rule set.
# ---------------------------------------------------------------------------

@pytest.fixture
def env_rules():
    return {"allowlist": ENVIRONMENT_ALLOWLIST_V3,
            "allowlist_id": "stage-b-env-allowlist.v1",
            "prohibited_rule_set_id": "stage-b-env-prohibited.v1",
            "prohibited": PROHIBITED_ENV_PROXY_KEYS_V3 | PROHIBITED_ENV_CREDENTIAL_KEYS_V3}


# ---------------------------------------------------------------------------
# Task 14: the verifier's own expected source tree, and its distinct identity.
# ---------------------------------------------------------------------------

@pytest.fixture
def source_tree():
    return {"source_schema": "stage-b-execution-source.v1",
            "module_scope_id": "stage-b-gate0-network-only-closure.v1",
            "repo_root": "/repo", "git_commit_sha": "0" * 40,
            "modules": {"gate0.feasibility.macos_stage_b_worker":
                        {"path": "src/gate0/feasibility/macos_stage_b_worker.py",
                         "sha256": "9" * 64}}}


@pytest.fixture
def verifier_identity():
    return {"source_schema": "stage-b-execution-source.v1",
            "module_scope_id": VERIFIER_SCOPE_ID,
            "repo_root": "/repo",
            "modules": [{"module": "scripts/verify-stage-b-sandbox.py",
                         "path": "scripts/verify-stage-b-sandbox.py", "sha256": "1" * 64}],
            "source_digest": "sha256:" + "1" * 64}


# ---------------------------------------------------------------------------
# Task 11/15: an I/O spy proving a pure predicate performs no operation.
# ---------------------------------------------------------------------------

class IoSpy:
    def __init__(self):
        self.opened: list[str] = []
        self.socket_calls = 0


@pytest.fixture
def io_spy(monkeypatch):
    """Records filesystem/network activity; performs none of its own."""
    spy = IoSpy()
    real_open = builtins.open

    def recording_open(*args, **kwargs):
        spy.opened.append(str(args[0]) if args else "")
        return real_open(*args, **kwargs)

    real_socket = socket.socket

    def recording_socket(*args, **kwargs):
        spy.socket_calls += 1
        return real_socket(*args, **kwargs)

    monkeypatch.setattr(builtins, "open", recording_open)
    monkeypatch.setattr(socket, "socket", recording_socket)
    return spy


# ---------------------------------------------------------------------------
# Task 15: the complete evidence bundle for the v3 verdict walk.
# ---------------------------------------------------------------------------

@pytest.fixture
def full_v3_evidence(os_records, raw_denial, authorization,
                     attestation, verifier_identity, source_tree, env_rules):
    return {"os_evidence_captures": os_records,
            "target_safety_artifact": make_target_safety_artifact(
                config_digest=V3_RUN_CONFIG_DIGEST,
                schema_version=STAGE_B_SCHEMA_VERSION_V3),
            "run_config_digest": V3_RUN_CONFIG_DIGEST,
            "raw": raw_denial, "authorization": authorization, "attestation": attestation,
            "verifier_identity": verifier_identity, "source_tree": source_tree,
            "ruleset": env_rules, "now": "2026-09-13T22:30:00+00:00"}


# ---------------------------------------------------------------------------
# Task 16: v3 assembler inputs and the prospective run configuration.
# ---------------------------------------------------------------------------

@pytest.fixture
def v3_worker_receipt(make_v3_receipt):
    return make_v3_receipt()["worker_receipt"]


@pytest.fixture
def runner_attestation(attestation):
    """The runner attestation carrying the OUTER lifecycle observation."""
    value = copy.deepcopy(attestation)
    value["lifecycle"] = {"exit_status": 0, "termination_reason": "completed",
                          "post_cleanup_alive": False, "child_pid": 100,
                          "orphaned_child_pids": [], "census_method": CENSUS_METHOD,
                          "attestation_ref": "r1"}
    return value


@pytest.fixture
def v3_run_config(tmp_path):
    root = tmp_path / "v3run"
    return {"run_id": "r1", "execution_mode": "STAGE_B_NETWORK_EVIDENCE_ONLY",
            "asserted_stage": "RESOLVER_SUPPORT",
            "repo_root": str(root / "repo"), "python_executable": sys.executable,
            "output_root": str(root / "out"), "deny_root": str(root / "deny"),
            "worker_receipt": str(root / "out" / "worker.json"),
            "runner_attestation": str(root / "out" / "runner.json"),
            "loopback_port": 1, "proxy_port": 2,
            "target_literal": "stage-b-synthetic-resolver-probe.invalid",
            "execution_source_identity_digest": "sha256:" + "c" * 64}


# ---------------------------------------------------------------------------
# Task 17: run-variant perturbation for the repeatability oracle.
# ---------------------------------------------------------------------------

@pytest.fixture
def vary_run_variant():
    """Perturb ONLY the explicitly run-variant surface (PIDs and ports).

    Every lineage-consistency relationship is preserved, so a clean pair must
    remain repeatable: this is a legitimate second execution, not a divergence.
    """
    def _vary(receipt):
        c4 = receipt["worker_receipt"]["child_inheritance"]
        c4["worker_pid"] = 700
        c4["probe_parent_pid"] = 700
        c4["probe_child_pid"] = 800
        receipt["lifecycle"]["child_pid"] = 700
        for row in receipt["network"]["probes"].values():
            # Only perturb rows that ALREADY carry the key: adding it would be a
            # structural divergence, not a run-variant difference.
            if "process_identity" in row:
                row["process_identity"] = 800
        receipt["loopback_port"] = 45999
        receipt["proxy_port"] = 46000
        return receipt
    return _vary


@pytest.fixture
def vary_env_variant():
    """Perturb only the allowlisted environment values that track the run root."""
    def _vary(receipt):
        values = receipt["worker_receipt"]["environment"]["values"]
        values["XDG_CACHE_HOME"] = "/repo/run-2/cache"
        return receipt
    return _vary

_RAW_RECORD_FIELD_NAMES: tuple[str, ...] = tuple(
    field.name for field in dataclass_fields(RawOsRecord)
)


# ---------------------------------------------------------------------------
# Capture integrity digests (A4/§14).
#
# A capture is inadmissible unless BOTH recorded digests recompute over the
# retained raw records.  ``normalized_digest`` is always recomputed with the
# instrument's own exported function rather than a second implementation;
# ``capture_digest`` mirrors the instrument's canonical
# ``sha256("\n".join(record.verbatim_line ...))`` serialization.
# ---------------------------------------------------------------------------

def _as_raw_records(records) -> tuple[RawOsRecord, ...]:
    """Coerce retained raw records (serialized or real) for digest computation."""
    coerced: list[RawOsRecord] = []
    for record in records:
        if isinstance(record, RawOsRecord):
            coerced.append(record)
        else:
            coerced.append(RawOsRecord(
                **{name: record[name] for name in _RAW_RECORD_FIELD_NAMES}))
    return tuple(coerced)


def capture_digests(records) -> tuple[str, str]:
    """Return ``(capture_digest, normalized_digest)`` for a raw-record set."""
    coerced = _as_raw_records(records)
    capture_digest = hashlib.sha256(
        "\n".join(record.verbatim_line for record in coerced).encode("utf-8")
    ).hexdigest()
    return capture_digest, normalized_evidence_digest(coerced)


def seal_capture(capture: dict) -> dict:
    """Recompute and record both integrity digests on a serialized capture.

    A test that mutates ``records`` after construction must call this: the
    verifier recomputes both digests itself and refuses an unverifiable capture,
    so a stale digest makes the record set unreachable rather than admissible.
    """
    capture["capture_digest"], capture["normalized_digest"] = capture_digests(
        capture["records"])
    return capture


# ---------------------------------------------------------------------------
# Pure factory functions.
# ---------------------------------------------------------------------------

def make_generic_row(key: str) -> dict:
    """Producer-authored generic row: OBSERVATION primitives only.

    No ``boundary``/``outcome`` is ever authored here; those are DERIVED by the
    verifier for every row, generic rows included.
    """
    return {
        "probe_execution_id": f"{RUN_ID}:{key}", "attempted": True,
        "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
        "os_permission_denied": True, "errno_observed": 1,
    }


def make_hostname_row(**overrides) -> dict:
    """Producer-authored hostname/resolver-shaped row (DECLARED + OBSERVATION)."""
    row = {
        "probe_execution_id": EXECUTION_ID, "attempted": True,
        "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
        "os_permission_denied": True, "errno_observed": 8,
        "semantic_role": SEMANTIC_ROLE, "intent_label": LITERAL,
        "process_identity": CHILD_PID,
        "attribution_window": {
            "started_monotonic_ns": WINDOW_STARTED_MONOTONIC_NS,
            "finished_monotonic_ns": WINDOW_FINISHED_MONOTONIC_NS,
            "started_at": WINDOW_START, "finished_at": WINDOW_END,
            "boot_id": BOOT_ID,
        },
        "os_evidence_ref": OS_EVIDENCE_REF, "denied_stage": "RESOLVER_SUPPORT",
        "target_safety_validation_ref": TARGET_SAFETY_REF,
    }
    row.update(overrides)
    return row


def make_probes(**hostname_overrides) -> dict:
    probes = {key: make_generic_row(key) for key in GENERIC_KEYS}
    probes[HOSTNAME] = make_hostname_row(**hostname_overrides)
    return probes


def make_v2_receipt(*, hostname_overrides: dict | None = None, **receipt_overrides) -> dict:
    """A structurally complete v2 envelope with a PASS-shaped hostname row.

    The row is only *shaped* for PASS: the observed stage always comes from the
    caller's admissible capture, never from this receipt.
    """
    receipt = {
        "schema_version": STAGE_B_SCHEMA_VERSION_V2, "status": "SUCCEEDED",
        "backend_id": "macos_app_sandbox_v1", "run_id": RUN_ID,
        "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
        "scope": "SYNTHETIC_ONLY",
        "worker_receipt": {"schema_version": WORKER_SCHEMA_VERSION_V2},
        "network": {"probes": make_probes(**(hostname_overrides or {}))},
        "bundle": {"app_sandbox": True},
        "signing": dict(SIGNING),
        "entitlements": {"app_sandbox": True, "network_client": False,
                         "network_server": False, "inherit": False,
                         "inventory_complete": True, "temporary_exceptions": []},
        "runtime_identity": {}, "model": {}, "ffmpeg": {},
        "filesystem": {"allow": {}, "deny": {}},
        "child_inheritance": {"observed": True, "boundary": "APP_SANDBOX"},
        "lifecycle": {}, "repeatability": dict(REPEATABILITY),
        "prohibited_actions": {},
        "environment_sanitation_state": "SATISFIED",
        "run_config_digest": RUN_CONFIG_DIGEST,
    }
    receipt.update(receipt_overrides)
    return receipt


def make_raw_record(*, record_id: str = "r1", target: str = RESOLVER_TARGET,
                    child_pid: int = CHILD_PID,
                    timestamp: str = RECORD_TIMESTAMP) -> dict:
    """A retained raw macOS unified-log record in serialized form."""
    return {
        "record_id": record_id, "timestamp": timestamp, "sender": "kernel",
        "subsystem": "com.apple.sandbox.reporting", "category": "violation",
        "event_message": (f"Sandbox: Python({child_pid}) deny(1) "
                          f"network-outbound {target}"),
        "verbatim_line": "verbatim",
    }


def make_capture(*, query_status: str = "COMPLETE", loss_reported: bool = False,
                 probe_execution_id: str = EXECUTION_ID,
                 records: list | None = None,
                 child_pid: int = CHILD_PID) -> dict:
    """A serialized capture mapping that retains RAW records.

    ``observed_stage``/``candidate_count``/``failure_code`` are deliberately
    absent: the verifier re-selects the stage from ``records`` (spec S1), so a
    mapping that declares a stage without records is not a capture at all.
    """
    retained = ([make_raw_record(child_pid=child_pid)] if records is None
                else list(records))
    capture_digest, normalized_digest = capture_digests(retained)
    return {
        "schema_version": "stage-b-os-evidence.v1",
        "query_status": query_status, "loss_reported": loss_reported,
        "probe_execution_id": probe_execution_id, "child_pid": child_pid,
        "window": {"started_at": WINDOW_START, "finished_at": WINDOW_END,
                   "started_monotonic_ns": WINDOW_STARTED_MONOTONIC_NS,
                   "finished_monotonic_ns": WINDOW_FINISHED_MONOTONIC_NS,
                   "boot_id": BOOT_ID},
        "predicate": 'subsystem == "com.apple.sandbox.reporting"',
        "command": ["/usr/bin/log", "show"],
        "records": retained,
        "capture_digest": capture_digest, "normalized_digest": normalized_digest,
        "evidence_path": OS_EVIDENCE_REF,
    }


def make_declared_stage_capture(*, observed_stage: str = "RESOLVER_SUPPORT",
                                candidate_count: int = 1, failure_code=None) -> dict:
    """A mapping that declares its own DERIVED values and retains no records."""
    return {"query_status": "COMPLETE", "loss_reported": False,
            "observed_stage": observed_stage, "candidate_count": candidate_count,
            "failure_code": failure_code, "probe_execution_id": EXECUTION_ID}


def make_os_capture(*, query_status: str = "COMPLETE", loss_reported: bool = False,
                    target: str = RESOLVER_TARGET,
                    child_pid: int = CHILD_PID) -> OsEvidenceCapture:
    """A real ``OsEvidenceCapture`` whose records select one resolver candidate."""
    window = CaptureWindow(WINDOW_START, WINDOW_END, WINDOW_STARTED_MONOTONIC_NS,
                           WINDOW_FINISHED_MONOTONIC_NS, BOOT_ID)
    record = RawOsRecord(
        "r1", RECORD_TIMESTAMP, "kernel", "com.apple.sandbox.reporting", "violation",
        f"Sandbox: Python({child_pid}) deny(1) network-outbound {target}", "verbatim",
    )
    capture_digest, normalized_digest = capture_digests((record,))
    return OsEvidenceCapture(
        schema_version="stage-b-os-evidence.v1", probe_execution_id=EXECUTION_ID,
        child_pid=child_pid, window=window, predicate="predicate",
        command=("/usr/bin/log",), records=(record,), loss_reported=loss_reported,
        query_status=query_status, capture_digest=capture_digest,
        normalized_digest=normalized_digest, evidence_path=OS_EVIDENCE_REF,
    )


def _target_safety_binding(config_digest: str, schema_version: str) -> dict:
    """The artifact's configuration binding.

    A v3 binding additionally carries the execution mode and the
    execution-source identity digest, which the Task-16 v3 acceptance rule makes
    mandatory (they stay optional for v2, so v2 artifacts validate unchanged).
    """
    binding = {"run_config_path": "config.json",
               "run_config_digest": config_digest,
               "receipt_schema_version": schema_version,
               "entitlement_inventory_digest": "b" * 64}
    if schema_version == STAGE_B_SCHEMA_VERSION_V3:
        binding["execution_mode"] = "STAGE_B_NETWORK_EVIDENCE_ONLY"
        # NOTE: the target-safety module's digest predicate requires a BARE
        # 64-hex sha256, while source identities are rendered with a "sha256:"
        # prefix.  The generator normalizes at the boundary.
        binding["execution_source_identity_digest"] = "c" * 64
    return binding


def make_target_safety_artifact(*, label: str = LITERAL,
                                config_digest: str = RUN_CONFIG_DIGEST,
                                status: str = "PASS",
                                schema_version: str = STAGE_B_SCHEMA_VERSION_V2) -> dict:
    """A digest-valid, unexpired artifact bound to the literal and config digest.

    All eight pinned checks are ``status`` (``PASS`` by default), the run-config
    binding carries a real 64-hex digest matching the receipt, the literal is the
    synthetic RFC 6761 ``.invalid`` candidate, and the validity window is current
    at ``NOW`` and within the code-pinned cap.
    """
    checks = [{"check_id": cid, "rule_version": 1, "status": status, "evidence": []}
              for cid in TARGET_SAFETY_CHECK_IDS]
    value = {
        "schema_version": TARGET_SAFETY_ARTIFACT_SCHEMA,
        "artifact_role": TARGET_SAFETY_ARTIFACT_ROLE, "target_literal": label,
        "target_class": "RFC6761_INVALID",
        "ruleset_version": TARGET_SAFETY_RULESET_VERSION, "checks": checks,
        "configuration_binding": _target_safety_binding(config_digest, schema_version),
        "host_state_binding": {"hosts_digest": "c" * 64, "resolver_state": "ABSENT",
                               "literal_present_in_hosts": False, "read_at": NOW},
        "validity": {"created_at": NOW, "expires_at": EXPIRES,
                     "max_window_seconds": 86400},
    }
    value["artifact_digest"] = artifact_digest(value)
    return value


def make_c12_stage_receipt(*, record_stage: str, asserted_stage: str,
                           errno: int | None = None) -> dict:
    """Class D: every earlier predicate valid; only the stage outcome varies.

    The *observed* stage still comes from the caller's capture; this only toggles
    the DECLARED ``denied_stage`` and the primitive observations.
    """
    receipt = make_v2_receipt()
    row = receipt["network"]["probes"][HOSTNAME]
    row["denied_stage"] = asserted_stage
    row["errno_observed"] = errno
    row["os_permission_denied"] = record_stage != "NOT_OBSERVED"
    return receipt


def make_stage_capture(record_stage: str) -> dict:
    """A raw-record capture whose selection class matches ``record_stage``.

    ``select_single_candidate`` only ever admits ``RESOLVER_SUPPORT``; a
    transport-class record or an empty record set fails closed as
    ``NOT_OBSERVED``.  ``TRANSPORT`` is therefore represented by a
    transport-class record, proving that it is refused rather than admitted.
    """
    if record_stage == "TRANSPORT":
        return make_capture(records=[make_raw_record(target=TRANSPORT_TARGET)])
    if record_stage == "NOT_OBSERVED":
        return make_capture(records=[])
    return make_capture()


# ---------------------------------------------------------------------------
# Fixtures: the shared factory surface.
# ---------------------------------------------------------------------------

@pytest.fixture
def v2_receipt_builder():
    """The base v2 envelope builder, before any fixture-class labelling."""
    return make_v2_receipt


@pytest.fixture
def v2_generic_row():
    return make_generic_row


@pytest.fixture
def v2_hostname_row():
    return make_hostname_row


@pytest.fixture
def v2_raw_record():
    return make_raw_record


@pytest.fixture
def v2_capture():
    """A COMPLETE, lossless, raw-record-bearing capture mapping."""
    return make_capture


@pytest.fixture
def v2_declared_stage_capture():
    return make_declared_stage_capture


@pytest.fixture
def v2_os_capture():
    return make_os_capture


@pytest.fixture
def v2_pass_candidate():
    """Class A -- COMPLETE_PASS_CANDIDATE: C13 SATISFIED, C12 eligible.

    ``build(**hostname_overrides)`` mutates only the hostname row, mirroring the
    Task 7 local helper.  A ``stage`` override is refused: use
    ``v2_c12_stage_case`` so the stage is isolated deliberately.
    """
    def build(**hostname_overrides):
        if "asserted_stage" in hostname_overrides or "stage" in hostname_overrides:
            raise ValueError("use v2_c12_stage_case for stage overrides")
        return make_v2_receipt(hostname_overrides=hostname_overrides)
    return build


@pytest.fixture
def v2_c15_not_observed():
    """Class B -- all earlier predicates valid; only C15 is missing.

    The caller supplies no target-safety artifact (or an invalid one); the
    receipt itself is the complete PASS candidate.
    """
    def build(**hostname_overrides):
        return make_v2_receipt(hostname_overrides=hostname_overrides)
    return build


@pytest.fixture
def v2_c13_not_observed():
    """Class C -- incomplete entitlement/platform basis; C13 fails before C15."""
    def build():
        return make_v2_receipt(entitlements={
            "app_sandbox": True, "network_client": False,
            "network_server": False, "inherit": False,
            "temporary_exceptions": [], "inventory_complete": False})
    return build


@pytest.fixture
def v2_c12_stage_case():
    """Class D -- every earlier predicate valid; isolates only the stage outcome."""
    return make_c12_stage_receipt


@pytest.fixture
def v2_stage_capture():
    """The raw-record capture matching ``v2_c12_stage_case(record_stage=...)``."""
    return make_stage_capture


@pytest.fixture
def target_safety_artifact():
    """A digest-valid, unexpired, all-checks-PASS artifact bound to the receipt."""
    return make_target_safety_artifact


# ---------------------------------------------------------------------------
# Task 19: the v2 engine's evaluation inputs.
#
# The v2 walk takes captures keyed by the hostname probe row, exactly as the
# existing v2 oracles do.
# ---------------------------------------------------------------------------

@pytest.fixture
def v2_evidence(v2_capture, target_safety_artifact):
    return {"captures": {"hostname_resolver_shaped": v2_capture()},
            "artifact": target_safety_artifact()}


# ---------------------------------------------------------------------------
# v3 envelope factory (plan Task 1 scaffolding, plan lines 2213-2299).
#
# Schema-complete v3 envelope: no worker-level ``lifecycle``; ``child_inheritance``
# carrying only the four C4 primitives; ``asserted_stage`` present;
# ``execution_mode`` set; a typed ``filesystem.operations`` list containing
# ``deny_root_read``; an ``environment`` primitive object; a two-map
# ``immutable_identity``; and both ``execution_source_identity_*`` maps.
#
# The C4 primitives are mutually consistent (worker == probe parent, probe child
# distinct) so that a clean envelope derives SATISFIED without a caller override.
# ---------------------------------------------------------------------------

@pytest.fixture
def make_v3_receipt():
    def _make(*, mode="STAGE_B_NETWORK_EVIDENCE_ONLY", asserted_stage="RESOLVER_SUPPORT",
              run_id="r1", **overrides):
        # The v3 rows mirror the REAL worker's output: generic rows come from
        # ``make_generic_row`` and the hostname row from ``make_hostname_row``, so
        # the verifier's existing OS-evidence parsing, attribution-envelope and C12
        # machinery apply unchanged (owner ruling §§3-5: reuse, do not create a
        # parallel classifier).  Only ``denied_stage`` is v3-specific.
        c4 = {"worker_pid": 100, "probe_parent_pid": 100, "probe_child_pid": CHILD_PID,
              "probe_execution_id": EXECUTION_ID}
        # NOTE: the hostname row's probe_execution_id must stay the capture's own
        # EXECUTION_ID, or the A1-A6 attribution envelope cannot bind row to
        # selected record and C12 reports ATTRIBUTION_LINKAGE_BROKEN.
        rows = make_probes()
        for key in GENERIC_KEYS:
            rows[key]["denied_stage"] = asserted_stage
        rows[HOSTNAME]["denied_stage"] = asserted_stage
        source = {"source_schema": "stage-b-execution-source.v1",
                  "module_scope_id": "stage-b-gate0-network-only-closure.v1",
                  "repo_root": "/repo",
                  "modules": [{"module": "gate0.feasibility.macos_stage_b_worker",
                               "path": "src/gate0/feasibility/macos_stage_b_worker.py",
                               "sha256": "9" * 64}],
                  "unexpected_modules": [],
                  "git_commit_sha": "0" * 40,
                  "git_dirty_in_scope": False, "python_implementation": "CPython",
                  "python_version": "3.11.9", "python_executable": "/repo/.venv/bin/python",
                  "sys_path": [], "pythonpath_entries": ["/repo/src"], "pycache_present": False,
                  "third_party_in_scope": False,
                  "third_party_lock": {"path": "requirements/gate0-macos-stage-a.lock",
                                       "sha256": "0" * 64}}
        # The aggregate digest is DERIVED, never a placeholder: the Task 14
        # predicate recomputes it (same defect class as B2-19/B2-20).
        source["source_digest"] = source_identity_digest(source)
        worker = {
            "schema_version": "stage-b-worker.v3", "run_id": run_id, "status": "SUCCEEDED",
            "execution_mode": mode, "asserted_stage": asserted_stage,
            "immutable_identity_before": {"python_executable": "a" * 64},
            "immutable_identity_after": {"python_executable": "a" * 64},
            "child_inheritance": c4, "network": {"probes": copy.deepcopy(rows)},
            "environment": {"observation_schema": "stage-b-environment-observation.v1",
                            "observed_at": "WORKER_START_BEFORE_PROBE",
                            "measurement_source": "PROCESS_ENVIRON",
                            "allowlist_id": "stage-b-env-allowlist.v1",
                            "prohibited_rule_set_id": "stage-b-env-prohibited.v1",
                            "key_count": 2, "keys": ["PYTHONPATH", "XDG_CACHE_HOME"],
                            "values": {"PYTHONPATH": "/repo/src",
                                       "XDG_CACHE_HOME": "/repo/run-1/cache"},
                            "identity_value_digest": "sha256:" + "b" * 64,
                            "prohibited_variables_observed": [],
                            "scan_scope_keys": ["PYTHONPATH", "XDG_CACHE_HOME"],
                            "run_id_observed": run_id,
                            "pythonpath_entries": ["/repo/src"]},
            "filesystem": {"operations": [
                {"operation_id": "op-1", "operation": "deny_root_read",
                 "process_identity": 200, "os_permission_denied": True, "errno": 1,
                 "returncode": None, "raw_evidence_ref": RAW_DENIAL_REF,
                 "raw_evidence_digest": RAW_DENIAL_DIGEST}]},
            "execution_source_identity_before": source,
            "execution_source_identity_after": dict(source),
            "stage_a": ({"execution_state": "NOT_PERFORMED", "current_run_observation": False,
                         "historical_certified_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA}
                        if mode == "STAGE_B_NETWORK_EVIDENCE_ONLY" else
                        {"execution_state": "PERFORMED", "current_run_observation": True,
                         "stage_a_receipt_digest": "d" * 64}),
            "final_descendant_observation": {
                "observation_schema": "stage-b-descendant-census.v1",
                "observation_state": "OBSERVED", "census_method": CENSUS_METHOD,
                "worker_pid": 100, "descendant_pids": [], "error_primitive": None,
                "observed_after_all_spawns": True, "observation_digest": "e" * 64},
        }
        receipt = {
            "schema_version": "stage-b-app-sandbox.v3", "run_id": run_id, "status": "SUCCEEDED",
            "execution_mode": mode, "loopback_port": 1, "proxy_port": 2, "certified_stage_a_candidate_sha": CERTIFIED_STAGE_A_CANDIDATE_SHA,
            "signing": {"signature_status": "VALID", "identity": APPROVED_CN,
                        "designated_requirement": DR_FORM},
            "bundle": {"app_sandbox": True},
            "entitlements": {"app_sandbox": True, "network_client": False,
                             "network_server": False, "inherit": False,
                             "inventory_complete": True, "temporary_exceptions": []},
            "prohibited_actions": {k: False for k in V3_PROHIBITED_ACTIONS},
            "network": {"probes": rows},
            "filesystem": worker["filesystem"],
            "lifecycle": {"exit_status": 0, "termination_reason": "completed",
                          "post_cleanup_alive": False, "child_pid": c4["worker_pid"],
                          "orphaned_child_pids": [], "census_method": CENSUS_METHOD,
                          "attestation_ref": run_id, "attestation_digest": canonical_digest(ATTESTATION)},
            "repeatability": {"app_digest": "a" * 64, "signature_identity": APPROVED_CN,
                              "entitlements_digest": BASELINE_ENTITLEMENT_SHA},
            "worker_receipt": worker,
        }
        receipt.update(overrides)
        return receipt
    return _make


# ---------------------------------------------------------------------------
# Deterministic historical-time seam (owner ruling, 2026-09-15).
#
# The frozen v1/v2 fixtures pin a target-safety validity window of
# ``[2026-09-13T12:00:00Z, 2026-09-14T12:00:00Z]`` with a 86400 s cap.  Those
# bytes are frozen by Global Constraint 3 and by the owner prompt §11, so once
# the wall clock passed ``expires_at`` the historical v2 CLI oracles derived
# ``TARGET_SAFETY_STATE:STALE`` and 25 nodes failed.  That is a **harness
# determinism defect, not a product regression**: no code changed between the
# plan's measured-baseline commit and the controller head.
#
# This seam is TEST-ONLY and lives only in this non-frozen harness file.  It
# supplies the verifier's ALREADY-SUPPORTED explicit ``--now`` argument when a
# subprocess invocation targets ``scripts/verify-stage-b-sandbox.py`` and the
# caller did not supply one, so historical evidence is replayed at its original
# evaluation instant.
#
# It changes no frozen byte and no production semantics:
# ``verify_v2_receipt`` still treats ``now=None`` as the wall clock, and
# ``tests/gate0/unit/test_stage_b_historical_time_replay.py`` proves BOTH the
# deterministic replay PASS and the wall-clock STALE behaviour.
# ---------------------------------------------------------------------------

PINNED_HISTORICAL_NOW = "2026-09-13T12:00:00+00:00"
_VERIFIER_SCRIPT_NAME = "verify-stage-b-sandbox.py"

# Captured at import, before any patching, so a test can deliberately exercise
# the unmodified wall-clock path.
REAL_SUBPROCESS_RUN = subprocess.run


def _argv_with_pinned_now(argv):
    """Return ``argv`` with a deterministic ``--now`` appended, or unchanged.

    Narrow by construction: only a ``verify-stage-b-sandbox.py`` invocation that
    did not already choose its own evaluation instant is affected.  Every other
    subprocess call, including the v1 driver and any worker/probe child, passes
    through completely untouched.
    """
    if not isinstance(argv, (list, tuple)) or not argv:
        return argv
    if "--now" in argv:
        return argv
    if not any(str(part).endswith(_VERIFIER_SCRIPT_NAME) for part in argv):
        return argv
    return [*argv, "--now", PINNED_HISTORICAL_NOW]


@pytest.fixture(autouse=True)
def _deterministic_historical_time(monkeypatch):
    """Replay historical verifier evidence at its pinned evaluation instant."""
    def pinned_run(*args, **kwargs):
        if args:
            args = (_argv_with_pinned_now(args[0]), *args[1:])
        return REAL_SUBPROCESS_RUN(*args, **kwargs)

    monkeypatch.setattr(subprocess, "run", pinned_run)
    return pinned_run


@pytest.fixture
def wall_clock_subprocess_run():
    """The real ``subprocess.run``, bypassing the deterministic-time seam.

    Used only to prove that wall-clock evaluation of an expired artifact still
    derives ``TARGET_SAFETY_STATE:STALE``.
    """
    return REAL_SUBPROCESS_RUN


# ---------------------------------------------------------------------------
# Task 8: retained OS-evidence captures, keyed by the dedicated probe child PID.
#
# The v3 C4 predicate derives the boundary from a retained OS record keyed by
# ``probe_child_pid`` rather than from any producer-authored claim.  A capture
# with no retained raw record is the "absent" case, never a satisfying one.
# ---------------------------------------------------------------------------

@pytest.fixture
def os_records():
    """Retained OS evidence serving BOTH v3 verifier consumers.

    Keyed by the dedicated probe child PID for the Task-8 C4 boundary lookup, and
    by the hostname probe key for the C13/C12 closure machinery, which consumes
    only the admissible **capture-level** OS-denial primitive (owner ruling §3).
    One retained evidence set, two verifier readers — no producer envelope change.
    """
    return {CHILD_PID: {"capture_id": "cap-1",
                        "probe_execution_id": EXECUTION_ID,
                        "boundary": "APP_SANDBOX",
                        "records": [{"record_id": "r1", "pid": CHILD_PID,
                                     "probe_execution_id": EXECUTION_ID,
                                     "denial_class": "APP_SANDBOX_DENIED"}]},
            HOSTNAME: copy.deepcopy(make_capture())}


@pytest.fixture
def attestation():
    """The runner attestation whose canonical digest the lifecycle must be bound to."""
    return make_attestation()


# ---------------------------------------------------------------------------
# Task 9: signed-run selection gate.
#
# The live signed-app nodes in
# ``tests/gate0/integration/test_macos_stage_b_v2_sandbox.py`` carry the
# ``requires_signed_app`` marker.  They are selected ONLY by the explicit
# ``--run-signed-app`` flag and are otherwise *deselected* -- not skipped -- so a
# run without the flag never collects them as passing and never reports them as
# a silently-satisfied skip.  These hooks live in this file because the
# repository has no ``__init__.py`` files: a second ``conftest.py`` anywhere in
# the tree resolves to the same ``conftest`` module name and displaces the
# shared fixture module for every test that does ``import conftest``.
# ---------------------------------------------------------------------------

SIGNED_APP_MARKER = "requires_signed_app"


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--run-signed-app", action="store_true", default=False,
        help="run the live signed Stage-B app nodes (requires the built signed bundle).",
    )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        f"{SIGNED_APP_MARKER}: live signed Stage-B app execution; selected only by --run-signed-app",
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if config.getoption("--run-signed-app"):
        return
    deselected = [item for item in items if item.get_closest_marker(SIGNED_APP_MARKER) is not None]
    if not deselected:
        return
    for item in deselected:
        items.remove(item)
    config.hook.pytest_deselected(items=deselected)
