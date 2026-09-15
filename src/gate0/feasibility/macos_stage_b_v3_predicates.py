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
from collections.abc import Mapping
from typing import Any

from gate0.feasibility.macos_stage_b_contract import WORKER_SCHEMA_VERSION_V3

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
