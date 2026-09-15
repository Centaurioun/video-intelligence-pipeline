"""v3 predicates for the Gate-0 Stage-B envelope (plan Tasks 7–14).

Each predicate is a pure function over retained primitives.  None of them
performs network, DNS, provider, model, media or child-process activity: they
consume the receipt, the verifier's own tree, and retained OS evidence only, so
a certification decision can never itself become an experiment.

A predicate returns ``(status, detail, failure_code)``:

* ``SATISFIED``  -- the requirement is met;
* ``FAILED``     -- the requirement is definitively violated;
* ``NOT_OBSERVED`` -- the evidence needed to decide is absent.

The distinction between ``FAILED`` and ``NOT_OBSERVED`` matters: absence of
evidence is never treated as a violation, and a violation is never downgraded to
an absence.
"""
from __future__ import annotations

import errno
import hashlib
from collections.abc import Mapping
from typing import Any

from gate0.canonical_json import canonical_bytes
from gate0.feasibility.macos_stage_b_contract import (
    ENVIRONMENT_ALLOWLIST_V3,
    PROHIBITED_ENV_CREDENTIAL_KEYS_V3,
    PROHIBITED_ENV_PROXY_KEYS_V3,
    STAGE_B_SCHEMA_VERSION_V3,
    WORKER_SCHEMA_VERSION_V3,
)
from gate0.feasibility.macos_stage_b_source_identity import (
    VERIFIER_SCOPE_ID,
    source_identity_digest,
)
from gate0.feasibility.macos_stage_b_v3_schema import (
    C16_DENY_OPERATION,
    CENSUS_METHOD,
    PROTECTED_PATH_PREFIXES,
    STAGE_A_ALLOWED_WHEN_NOT_PERFORMED,
    V3_AUTHORIZATION_CLOSED_ACTIONS,
    V3_LIFECYCLE_FIELDS,
    V3_PROHIBITED_ACTIONS,
    V3_WORKER_REQUIRED_FIELDS,
    VERIFIER_KNOWN_MODULES,
)

SATISFIED, FAILED, NOT_OBSERVED = "SATISFIED", "FAILED", "NOT_OBSERVED"
Result = tuple[str, str | None, str | None]
APP_SANDBOX_BOUNDARIES = frozenset({"APP_SANDBOX"})
DENIAL_ERRNOS_OK = frozenset({errno.EPERM, errno.EACCES})

_ALL_FIVE_ROWS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
                  "hostname_resolver_shaped")

# Fields bound between an outer row and its embedded worker row.
_ROW_BINDING_FIELDS = ("probe_execution_id", "process_identity", "attempted",
                       "connected", "transmitted_bytes", "denied_stage")

# Worker fields required before any binding comparison can be meaningful.
_WORKER_BINDING_REQUIRED = ("run_id", "status", "asserted_stage",
                            "immutable_identity_before", "immutable_identity_after",
                            "network", "filesystem")


def _satisfied() -> Result:
    return (SATISFIED, None, None)


def _failed(code: str, detail: str | None = None) -> Result:
    return (FAILED, detail, code)


def _not_observed(code: str, detail: str | None = None) -> Result:
    return (NOT_OBSERVED, detail, code)


# ---------------------------------------------------------------------------
# Task 7 — worker integrity and outer<->worker envelope binding
# ---------------------------------------------------------------------------

def predicate_worker_integrity(receipt: Mapping[str, Any]) -> Result:
    """Bind the outer envelope to its embedded worker receipt.

    Reads no lifecycle and no filesystem path: worker-level ``lifecycle`` is
    deliberately not required, because ``lifecycle`` is an OUTER object.
    """
    worker = receipt.get("worker_receipt")
    if not isinstance(worker, Mapping):
        return _failed("MISSING_REQUIRED_FIELDS", "worker_receipt")
    if worker.get("schema_version") != WORKER_SCHEMA_VERSION_V3:
        return _failed("INVALID_WORKER_SCHEMA_VERSION", str(worker.get("schema_version")))
    for field in _WORKER_BINDING_REQUIRED:
        if field not in worker:
            return _failed("MISSING_REQUIRED_FIELDS", field)
    if worker.get("run_id") != receipt.get("run_id"):
        return _failed("WORKER_RUN_ID_MISMATCH", str(worker.get("run_id")))
    if worker.get("status") != "SUCCEEDED":
        return _failed("WORKER_RECEIPT_NOT_SUCCEEDED", str(worker.get("status")))
    if worker.get("immutable_identity_before") != worker.get("immutable_identity_after"):
        return _failed("WORKER_IMMUTABLE_IDENTITY_CHANGED")

    inner_probes = worker.get("network", {}).get("probes") if isinstance(
        worker.get("network"), Mapping) else None
    outer_probes = receipt.get("network", {}).get("probes") if isinstance(
        receipt.get("network"), Mapping) else None
    if not isinstance(inner_probes, Mapping) or not isinstance(outer_probes, Mapping):
        return _failed("NETWORK_ROW_BINDING_MISMATCH:network")

    # `asserted_stage` must be carried verbatim into every worker row.  This is
    # checked against the WORKER's own rows so that a removed outer row is still
    # reported as a row-binding defect rather than as a stage mismatch.
    asserted_stage = worker.get("asserted_stage")
    for name in _ALL_FIVE_ROWS:
        row = inner_probes.get(name)
        if not isinstance(row, Mapping) or row.get("denied_stage") != asserted_stage:
            return _failed("ASSERTED_STAGE_BINDING_MISMATCH", name)

    for name in _ALL_FIVE_ROWS:
        outer_row, inner_row = outer_probes.get(name), inner_probes.get(name)
        if not isinstance(outer_row, Mapping) or not isinstance(inner_row, Mapping):
            return _failed(f"NETWORK_ROW_BINDING_MISMATCH:{name}")
        for field in _ROW_BINDING_FIELDS:
            if outer_row.get(field) != inner_row.get(field):
                return _failed(f"NETWORK_ROW_BINDING_MISMATCH:{name}")

    if not isinstance(receipt.get("filesystem"), Mapping) or \
            receipt.get("filesystem") != worker.get("filesystem"):
        return _failed("FILESYSTEM_WORKER_BINDING_MISMATCH")
    return _satisfied()


# ---------------------------------------------------------------------------
# Task 8 — C4 lineage, derived from primitives and retained OS evidence
# ---------------------------------------------------------------------------

def predicate_c4_lineage(receipt: Mapping[str, Any],
                         *, captures: Mapping[Any, Any] | None = None) -> Result:
    """Derive C4 state and boundary from primitives, never from producer claims.

    The lineage is ``runner-attested direct child == worker_pid ==
    probe_parent_pid``, with ``probe_child_pid`` and ``probe_execution_id`` bound
    to the hostname row.  The boundary comes from a retained OS record keyed by
    ``probe_child_pid``; ``child_inheritance.observed`` and
    ``child_inheritance.boundary`` are deliberately never read.
    """
    worker = receipt.get("worker_receipt")
    if not isinstance(worker, Mapping):
        return _failed("C4_PRIMITIVE_MISSING:worker_receipt")
    c4 = worker.get("child_inheritance")
    if not isinstance(c4, Mapping):
        return _failed("C4_PRIMITIVE_MISSING:child_inheritance")
    for field in ("worker_pid", "probe_parent_pid", "probe_child_pid", "probe_execution_id"):
        if field not in c4:
            return _failed(f"C4_PRIMITIVE_MISSING:{field}")

    lifecycle = receipt.get("lifecycle")
    attested = lifecycle.get("child_pid") if isinstance(lifecycle, Mapping) else None
    worker_pid = c4.get("worker_pid")
    if attested != worker_pid or c4.get("probe_parent_pid") != worker_pid:
        return _failed("C4_LINEAGE_MISMATCH", "worker/probe_parent")

    row = None
    network = receipt.get("network")
    if isinstance(network, Mapping) and isinstance(network.get("probes"), Mapping):
        row = network["probes"].get("hostname_resolver_shaped")
    if not isinstance(row, Mapping):
        return _failed("C4_LINEAGE_MISMATCH", "hostname_row")
    if row.get("process_identity") != c4.get("probe_child_pid"):
        return _failed("C4_LINEAGE_MISMATCH", "probe_child_pid")
    if row.get("probe_execution_id") != c4.get("probe_execution_id"):
        return _failed("C4_LINEAGE_MISMATCH", "probe_execution_id")

    entitlements = receipt.get("entitlements")
    if isinstance(entitlements, Mapping) and entitlements.get("inherit") is True:
        return _failed("C4_CONTRADICTS_ENTITLEMENT_INHERIT")

    record = None
    if isinstance(captures, Mapping):
        record = captures.get(c4.get("probe_child_pid"))
    if not isinstance(record, Mapping) or not record.get("records"):
        return _failed("C4_BOUNDARY_EVIDENCE_ABSENT", str(c4.get("probe_child_pid")))
    if record.get("boundary") not in APP_SANDBOX_BOUNDARIES:
        return _failed("C4_BOUNDARY_NOT_APP_SANDBOX", str(record.get("boundary")))
    return _satisfied()


# ---------------------------------------------------------------------------
# Task 9 — outer lifecycle closure
# ---------------------------------------------------------------------------
def _canonical_digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def predicate_lifecycle(receipt: Mapping[str, Any], *, attestation: Any = None) -> Result:
    """Enforce OUTER lifecycle closure over the runner's attestation.

    ``lifecycle`` is read from the receipt top level, never from the worker
    receipt.  A bare ``orphaned_child_pids == []`` is insufficient: the governed
    census method must be present, the attestation digest is RECOMPUTED, and the
    recorded ``child_pid`` must be the runner's direct child (the Python worker),
    not the dedicated probe child.
    """
    lifecycle = receipt.get("lifecycle")
    if not isinstance(lifecycle, Mapping):
        return _failed("LIFECYCLE_EVIDENCE_MISSING", "lifecycle")
    unknown = set(lifecycle) - V3_LIFECYCLE_FIELDS
    if unknown:
        return _failed("LIFECYCLE_EVIDENCE_MISSING", sorted(unknown)[0])
    for field in ("exit_status", "termination_reason", "post_cleanup_alive", "child_pid"):
        if field not in lifecycle:
            return _failed("LIFECYCLE_EVIDENCE_MISSING", field)

    if lifecycle.get("exit_status") != 0:
        return _failed("LIFECYCLE_EXIT_STATUS_NONZERO", str(lifecycle.get("exit_status")))
    if lifecycle.get("termination_reason") != "completed":
        return _failed("LIFECYCLE_TERMINATION_NOT_COMPLETED",
                       str(lifecycle.get("termination_reason")))
    if lifecycle.get("post_cleanup_alive") is True:
        return _failed("LIFECYCLE_ALIVE_AFTER_CLEANUP")

    if lifecycle.get("orphaned_child_pids") is None:
        return _failed("ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED", "not_observed")
    if lifecycle.get("orphaned_child_pids") != []:
        return _failed("ORPHAN_CHILD_EVIDENCE_NOT_OBSERVED",
                       str(lifecycle.get("orphaned_child_pids")))
    if lifecycle.get("census_method") != CENSUS_METHOD:
        return _failed("ORPHAN_CENSUS_METHOD_MISSING", str(lifecycle.get("census_method")))

    worker = receipt.get("worker_receipt")
    c4 = worker.get("child_inheritance") if isinstance(worker, Mapping) else None
    c4 = c4 if isinstance(c4, Mapping) else {}
    if lifecycle.get("child_pid") != c4.get("worker_pid"):
        return _failed("LIFECYCLE_PROCESS_IDENTITY_MISMATCH", "direct_child")
    if c4.get("probe_child_pid") is not None and \
            lifecycle.get("child_pid") == c4.get("probe_child_pid"):
        return _failed("LIFECYCLE_PROCESS_IDENTITY_MISMATCH", "probe_child")

    if attestation is None or not lifecycle.get("attestation_digest"):
        return _failed("LIFECYCLE_ATTESTATION_UNBOUND")
    if lifecycle["attestation_digest"] != _canonical_digest(attestation):
        return _failed("LIFECYCLE_ATTESTATION_UNBOUND", "digest")
    return _satisfied()


# ---------------------------------------------------------------------------
# Task 10 — typed filesystem C16 deny closure
# ---------------------------------------------------------------------------

def predicate_filesystem_c16(receipt: Mapping[str, Any],
                             *, raw: Mapping[str, Any] | None = None) -> Result:
    """Enforce the typed deny operation and recompute its raw evidence digest.

    A producer-authored ``{"allow": ..., "deny": ...}`` conclusion is not
    evidence: only a typed operation primitive for ``deny_root_read`` counts, and
    the retained raw evidence behind it must re-digest to the recorded value.
    """
    filesystem = receipt.get("filesystem")
    if not isinstance(filesystem, Mapping) or not isinstance(filesystem.get("operations"), list):
        return _failed("FILESYSTEM_NOT_TYPED_PRIMITIVES", "operations")
    deny = next((op for op in filesystem["operations"]
                 if isinstance(op, Mapping) and op.get("operation") == C16_DENY_OPERATION), None)
    if deny is None:
        return _failed("FILESYSTEM_DENY_OPERATION_MISSING", C16_DENY_OPERATION)
    if deny.get("os_permission_denied") is not True:
        return _failed("FILESYSTEM_DENY_SUCCEEDED", str(deny.get("os_permission_denied")))
    errno_value = deny.get("errno")
    if errno_value is not None and errno_value not in DENIAL_ERRNOS_OK:
        return _failed("FILESYSTEM_DENIAL_CLASS_MISMATCH", str(errno_value))
    reference = deny.get("raw_evidence_ref")
    digest = deny.get("raw_evidence_digest")
    if not reference or not digest:
        return _failed("FILESYSTEM_RAW_EVIDENCE_MISSING", str(reference))
    payload = (raw or {}).get(reference)
    if payload is None:
        return _failed("FILESYSTEM_RAW_EVIDENCE_MISSING", str(reference))
    if isinstance(payload, str):
        payload = payload.encode("utf-8")
    if hashlib.sha256(payload).hexdigest() != digest:
        return _failed("FILESYSTEM_RAW_EVIDENCE_DIGEST_MISMATCH", str(reference))
    return _satisfied()


# ---------------------------------------------------------------------------
# Task 11 — prohibited-action closure (never performing a prohibition)
# ---------------------------------------------------------------------------

def prohibited_contradiction(receipt: Mapping[str, Any]) -> str | None:
    """PURE helper shared by the terminal sweep and the prohibited predicate.

    Consumes retained primitives, configuration and authorization only.  It
    performs NO network activity and NO protected-media read, and returns a
    stable code or ``None``.
    """
    pa = receipt.get("prohibited_actions") or {}
    probes = (receipt.get("network") or {}).get("probes") or {}
    if pa.get("provider_cloud") is False and any(
            isinstance(probes.get(name), Mapping) and probes[name].get("connected") is True
            for name in _ALL_FIVE_ROWS):
        return "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
    worker = receipt.get("worker_receipt") or {}
    if pa.get("model_mutation") is False and \
            worker.get("immutable_identity_before") != worker.get("immutable_identity_after"):
        return "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
    if pa.get("protected_media") is False and any(
            str(path).startswith(PROTECTED_PATH_PREFIXES)
            for path in (receipt.get("run_config") or {}).get("configured_paths", [])):
        return "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
    if pa.get("mps_cuda") is False and receipt.get("execution_mode") == \
            "STAGE_B_NETWORK_EVIDENCE_ONLY" and \
            (worker.get("stage_a") or {}).get("execution_state") != "NOT_PERFORMED":
        return "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
    return None


def predicate_prohibited_actions(receipt: Mapping[str, Any],
                                 *, authorization: Any = None) -> Result:
    """Close the eight prohibited actions without performing any of them.

    The producer's booleans are DECLARED veto-only: any ``True`` is a security
    failure, a missing or non-boolean key is not closed, and a declared ``False``
    that a retained primitive contradicts is a contradiction.  The four keys with
    no runtime observable are closed by digest-verified authorization references.
    """
    pa = receipt.get("prohibited_actions")
    if not isinstance(pa, Mapping):
        return _failed("PROHIBITED_ACTION_NOT_CLOSED:prohibited_actions")
    for key in V3_PROHIBITED_ACTIONS:
        if key not in pa or not isinstance(pa[key], bool):
            return _failed(f"PROHIBITED_ACTION_NOT_CLOSED:{key}")
    for key in V3_PROHIBITED_ACTIONS:
        if pa[key] is True:
            return _failed("PROHIBITED_ACTION_SECURITY_FAILURE", key)

    if not isinstance(authorization, Mapping):
        return _failed("PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED", "authorization")
    references = authorization.get("references")
    evidence = authorization.get("evidence")
    if not isinstance(references, Mapping) or not isinstance(evidence, Mapping):
        return _failed("PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED", "references")
    for key in V3_AUTHORIZATION_CLOSED_ACTIONS:
        entry = references.get(key)
        if not isinstance(entry, Mapping):
            return _failed("PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED", key)
        payload = evidence.get(entry.get("ref"))
        if payload is None:
            return _failed("PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED", key)
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        if hashlib.sha256(payload).hexdigest() != entry.get("digest"):
            return _failed("PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED", key)

    if prohibited_contradiction(receipt) is not None:
        return _failed("PROHIBITED_ACTION_CONTRADICTS_OBSERVED")
    return _satisfied()


# ---------------------------------------------------------------------------
# Task 12 — environment closure C5/C6/C7
# ---------------------------------------------------------------------------
ENV_OBSERVATION_SCHEMA = "stage-b-environment-observation.v1"
ENV_ALLOWLIST_ID = "stage-b-env-allowlist.v1"
ENV_PROHIBITED_RULE_SET_ID = "stage-b-env-prohibited.v1"

#: The contract-owned default rule set.  Derived from the v2 allowlist and
#: never mutating it.
DEFAULT_ENV_RULESET: dict[str, Any] = {
    "allowlist": ENVIRONMENT_ALLOWLIST_V3,
    "allowlist_id": ENV_ALLOWLIST_ID,
    "prohibited_rule_set_id": ENV_PROHIBITED_RULE_SET_ID,
    "prohibited": PROHIBITED_ENV_PROXY_KEYS_V3 | PROHIBITED_ENV_CREDENTIAL_KEYS_V3,
}


def predicate_environment(receipt: Mapping[str, Any],
                          *, ruleset: Mapping[str, Any] | None = None) -> Result:
    """Close the environment by allowlist over the MEASURED key set.

    A producer-authored sanitation conclusion is rejected outright; sanitation
    is derived from the observed keys, the declared scan scope, the run-id echo
    and the governed rule-set identifiers.
    """
    worker = receipt.get("worker_receipt")
    env = worker.get("environment") if isinstance(worker, Mapping) else None
    if not isinstance(env, Mapping):
        return _failed("ENVIRONMENT_EVIDENCE_NOT_OBSERVED", "environment")
    if "environment_sanitation_state" in receipt or \
            "environment_sanitation_state" in env:
        return _failed("PRODUCER_ENVIRONMENT_SANITATION_STATE", "environment_sanitation_state")

    keys, values = env.get("keys"), env.get("values")
    if not isinstance(keys, list) or not isinstance(values, Mapping):
        return _failed("ENVIRONMENT_EVIDENCE_NOT_OBSERVED", "keys/values")
    if env.get("key_count") != len(keys) or set(values) != set(keys):
        return _failed("ENVIRONMENT_EVIDENCE_NOT_OBSERVED", "key_count")

    rules = ruleset if isinstance(ruleset, Mapping) else DEFAULT_ENV_RULESET
    allowlist = rules.get("allowlist") or ENVIRONMENT_ALLOWLIST_V3
    for key in sorted(str(k) for k in keys):
        if key not in allowlist:
            return _failed(f"C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:{key}", key)

    scan_scope = env.get("scan_scope_keys")
    if not isinstance(scan_scope, list) or sorted(scan_scope) != sorted(keys):
        return _failed("C5_C6_C7_ENVIRONMENT_SCAN_SCOPE_MISMATCH", "scan_scope_keys")
    if env.get("run_id_observed") != receipt.get("run_id"):
        return _failed("C5_C6_C7_ENVIRONMENT_RUN_ID_MISMATCH", str(env.get("run_id_observed")))
    if env.get("allowlist_id") != rules.get("allowlist_id"):
        return _failed("C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:allowlist_id",
                       str(env.get("allowlist_id")))
    if env.get("prohibited_rule_set_id") != rules.get("prohibited_rule_set_id"):
        return _failed("C5_C6_C7_ENVIRONMENT_NOT_SANITIZED:prohibited_rule_set_id",
                       str(env.get("prohibited_rule_set_id")))
    if env.get("observation_schema") != ENV_OBSERVATION_SCHEMA:
        return _failed("ENVIRONMENT_EVIDENCE_NOT_OBSERVED", "observation_schema")
    return _satisfied()


# ---------------------------------------------------------------------------
# Task 13 — Stage-A provenance
# ---------------------------------------------------------------------------

def predicate_stage_a(receipt: Mapping[str, Any]) -> Result:
    """Discriminate Stage-A provenance from a Stage-A observation.

    In network-only mode the block may carry the allowlisted provenance fields
    only, and ``current_run_observation`` must be false; a fabricated
    ``model``/``ffmpeg``/``image``/``text``/… observation is rejected by name.  In
    Stage-A mode the block must be ``PERFORMED`` and run-linked by a receipt
    digest -- a historical candidate SHA is never current-run linkage.
    """
    worker = receipt.get("worker_receipt")
    if not isinstance(worker, Mapping):
        return _failed("STAGE_A_EXECUTION_STATE_INVALID", "worker_receipt")
    mode = worker.get("execution_mode") or receipt.get("execution_mode")
    stage_a = worker.get("stage_a")
    if not isinstance(stage_a, Mapping):
        return _failed("STAGE_A_EXECUTION_STATE_INVALID", "stage_a")
    state = stage_a.get("execution_state")

    if mode == "STAGE_B_NETWORK_EVIDENCE_ONLY":
        if state != "NOT_PERFORMED":
            return _failed("STAGE_A_EXECUTION_STATE_INVALID", str(state))
        if stage_a.get("current_run_observation") is not False:
            return _failed("STAGE_A_EXECUTION_STATE_INVALID", "current_run_observation")
        for key in sorted(stage_a):
            if key not in STAGE_A_ALLOWED_WHEN_NOT_PERFORMED:
                return _failed(f"STAGE_A_FABRICATED_OBSERVATION:{key}", key)
        return _satisfied()

    if mode == "STAGE_A_AND_STAGE_B":
        if state != "PERFORMED":
            return _failed("STAGE_A_EXECUTION_STATE_INVALID", str(state))
        if stage_a.get("current_run_observation") is not True:
            return _failed("STAGE_A_CURRENT_RUN_LINKAGE_MISSING", "current_run_observation")
        if not stage_a.get("stage_a_receipt_digest"):
            return _failed("STAGE_A_CURRENT_RUN_LINKAGE_MISSING", "stage_a_receipt_digest")
        return _satisfied()

    return _failed("STAGE_A_EXECUTION_STATE_INVALID", str(mode))


# ---------------------------------------------------------------------------
# Task 14 — executed-source binding and the distinct verifier identity
# ---------------------------------------------------------------------------
VERIFIER_SOURCE_SCHEMA = "stage-b-execution-source.v1"


def build_verifier_identity(source_tree: Mapping[str, Any]) -> dict[str, Any]:
    """Emit the VERIFIER's own source identity.

    Distinct by construction: the scope id is the verifier closure, never the
    executed sandbox scope, and the module list names the verifier's own
    governed modules rather than the producer's.
    """
    declared = source_tree.get("verifier_modules")
    if not isinstance(declared, Mapping):
        declared = {name: {"path": name, "sha256": "NOT_OBSERVED"}
                    for name in sorted(VERIFIER_KNOWN_MODULES)}
    modules = [{"module": name, "path": entry.get("path"), "sha256": entry.get("sha256")}
               for name, entry in sorted(declared.items())]
    identity: dict[str, Any] = {
        "source_schema": source_tree.get("source_schema", VERIFIER_SOURCE_SCHEMA),
        "module_scope_id": VERIFIER_SCOPE_ID,
        "repo_root": source_tree.get("repo_root"),
        "modules": modules,
    }
    identity["source_digest"] = "sha256:" + hashlib.sha256(canonical_bytes({
        "source_schema": identity["source_schema"],
        "module_scope_id": identity["module_scope_id"],
        "modules": identity["modules"]})).hexdigest()
    return identity


def predicate_source_identity(receipt: Mapping[str, Any],
                              *, verifier_identity: Any = None,
                              source_tree: Any = None) -> Result:
    """Bind every executed-source field to the verifier's own tree.

    The recorded digests are RECOMPUTED rather than trusted, the before/after
    pair must agree, dirty scope / stale bytecode / unexpected modules each fail
    distinctly, and a distinct verifier identity is required -- an unavailable
    one prevents PASS outright.
    """
    worker = receipt.get("worker_receipt")
    before = worker.get("execution_source_identity_before") if isinstance(worker, Mapping) else None
    after = worker.get("execution_source_identity_after") if isinstance(worker, Mapping) else None
    if not isinstance(before, Mapping) or not isinstance(after, Mapping):
        return _failed("EXECUTION_SOURCE_IDENTITY_MISMATCH", "absent")
    if not isinstance(source_tree, Mapping):
        return _failed("EXECUTION_SOURCE_IDENTITY_MISMATCH", "source_tree")
    if not isinstance(verifier_identity, Mapping) or \
            verifier_identity.get("module_scope_id") != VERIFIER_SCOPE_ID:
        return _failed("VERIFIER_SOURCE_IDENTITY_UNAVAILABLE")
    if before != after:
        return _failed("EXECUTION_SOURCE_IDENTITY_MISMATCH", "before_after_drift")
    if before.get("source_schema") != source_tree.get("source_schema"):
        return _failed("EXECUTION_SOURCE_IDENTITY_MISMATCH", "source_schema")
    if before.get("module_scope_id") != source_tree.get("module_scope_id"):
        return _failed("EXECUTION_SOURCE_IDENTITY_MISMATCH", "module_scope_id")
    if before.get("source_digest") != source_identity_digest(before):
        return _failed("EXECUTION_SOURCE_IDENTITY_MISMATCH", "source_digest")

    expected = source_tree.get("modules") or {}
    actual = {entry.get("module"): {"path": entry.get("path"), "sha256": entry.get("sha256")}
              for entry in before.get("modules") or []}
    if actual != {name: dict(value) for name, value in expected.items()}:
        return _failed("EXECUTION_SOURCE_IDENTITY_MISMATCH", "modules")

    if before.get("git_dirty_in_scope"):
        return _failed("EXECUTION_SOURCE_DIRTY")
    for name in before.get("unexpected_modules") or []:
        return _failed(f"EXECUTION_SOURCE_UNEXPECTED_MODULE:{name}", str(name))
    if before.get("pycache_present"):
        return _failed("EXECUTION_SOURCE_STALE_BYTECODE")
    return _satisfied()


# ---------------------------------------------------------------------------
# Task 15 — structural band predicates
# ---------------------------------------------------------------------------

def predicate_schema_version(receipt: Mapping[str, Any]) -> Result:
    if receipt.get("schema_version") != STAGE_B_SCHEMA_VERSION_V3:
        return _failed("INVALID_SCHEMA_VERSION", str(receipt.get("schema_version")))
    return _satisfied()


def predicate_required_fields(receipt: Mapping[str, Any]) -> Result:
    worker = receipt.get("worker_receipt")
    if not isinstance(worker, Mapping):
        return _failed("MISSING_REQUIRED_FIELDS", "worker_receipt")
    for field in sorted(V3_WORKER_REQUIRED_FIELDS):
        if field not in worker:
            return _failed(f"WORKER_REQUIRED_FIELD_MISSING:{field}", field)
    return _satisfied()


def predicate_worker_namespace(receipt: Mapping[str, Any]) -> Result:
    worker = receipt.get("worker_receipt")
    if not isinstance(worker, Mapping):
        return _failed("INVALID_WORKER_SCHEMA_VERSION", "worker_receipt")
    if worker.get("schema_version") != WORKER_SCHEMA_VERSION_V3:
        return _failed("INVALID_WORKER_SCHEMA_VERSION", str(worker.get("schema_version")))
    return _satisfied()


# ---------------------------------------------------------------------------
# Task 15 — repeatability surface, and the C-group predicates pending a v3
# re-expression.
#
# IMPORTANT (B2-22): no task body in revision 9 defines a v3 body for C2_C3,
# C8_C11, C13, C15, C12 or repeatability, and the v2 engine's private
# equivalents evaluate v2-shaped fields a v3 envelope does not carry.  They are
# therefore FAIL-CLOSED with a named code rather than being fabricated as
# SATISFIED -- the v3 walk cannot reach PASS until they are genuinely
# implemented, and no producer can obtain a false certification in the meantime.
# ---------------------------------------------------------------------------
V3_PENDING_SCIENTIFIC_PREDICATES = ("C2_C3", "C8_C11", "C13", "C15", "C12")


def _pending(name: str) -> Result:
    return _not_observed(f"V3_SCIENTIFIC_PREDICATE_PENDING:{name}", name)


def predicate_c2_c3(receipt: Mapping[str, Any]) -> Result:
    return _pending("C2_C3")


def predicate_c8_c11(receipt: Mapping[str, Any]) -> Result:
    return _pending("C8_C11")


def predicate_c13(receipt: Mapping[str, Any], *, captures: Any = None) -> Result:
    return _pending("C13")


def predicate_c15(receipt: Mapping[str, Any], *, target_safety_artifact: Any = None) -> Result:
    return _pending("C15")


def predicate_c12(receipt: Mapping[str, Any], *, captures: Any = None) -> Result:
    return _pending("C12")


def predicate_repeatability(receipt: Mapping[str, Any]) -> Result:
    """The v3 receipt must carry the repeatability identity surface.

    Full two-receipt comparison is Task 17; a missing or empty identity surface
    is NOT_OBSERVED rather than satisfied.
    """
    identity = receipt.get("repeatability")
    if not isinstance(identity, Mapping) or not identity:
        return _not_observed("REPEATABILITY_EVIDENCE_NOT_OBSERVED", "repeatability")
    for field in ("app_digest", "signature_identity", "entitlements_digest"):
        if not identity.get(field):
            return _not_observed("REPEATABILITY_EVIDENCE_NOT_OBSERVED", field)
    return _satisfied()
