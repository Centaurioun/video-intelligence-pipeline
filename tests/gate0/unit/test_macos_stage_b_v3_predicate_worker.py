"""Task 7 — v3 worker-integrity and outer↔worker envelope binding predicate.

Revision-9 plan, Task 7.

The predicate checks that the OUTER receipt and the embedded worker receipt are
the same envelope: namespace, run id, success status, the immutable-identity
pair, the asserted stage, all five network rows, and the filesystem binding.
It deliberately reads **no** lifecycle object -- ``lifecycle`` is OUTER-only and
belongs to the Task 9 predicate.
"""
from __future__ import annotations

import pytest

from gate0.feasibility.macos_stage_b_v3_predicates import predicate_worker_integrity

ALL_FIVE_ROWS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped",
                 "hostname_resolver_shaped")


def test_clean_worker_envelope_is_satisfied(make_v3_receipt):
    assert predicate_worker_integrity(make_v3_receipt())[0] == "SATISFIED"


def test_worker_integrity_never_requires_worker_level_lifecycle(make_v3_receipt):
    receipt = make_v3_receipt()
    assert "lifecycle" not in receipt["worker_receipt"]
    assert predicate_worker_integrity(receipt)[0] == "SATISFIED"


@pytest.mark.parametrize("mutate,code", [
    (lambda r: r["worker_receipt"].__setitem__("schema_version", "stage-b-worker.v2"),
     "INVALID_WORKER_SCHEMA_VERSION"),
    (lambda r: r["worker_receipt"].__setitem__("run_id", "other"), "WORKER_RUN_ID_MISMATCH"),
    (lambda r: r["worker_receipt"].__setitem__("status", "NEEDS_WORK"),
     "WORKER_RECEIPT_NOT_SUCCEEDED"),
    (lambda r: r["worker_receipt"].pop("immutable_identity_before"), "MISSING_REQUIRED_FIELDS"),
    (lambda r: r["worker_receipt"]["immutable_identity_after"].__setitem__("python_executable", "b" * 64),
     "WORKER_IMMUTABLE_IDENTITY_CHANGED"),
    (lambda r: r["worker_receipt"].__setitem__("asserted_stage", "TRANSPORT"),
     "ASSERTED_STAGE_BINDING_MISMATCH"),
    (lambda r: r["network"]["probes"].pop("dns_udp"), "NETWORK_ROW_BINDING_MISMATCH:dns_udp"),
    (lambda r: r["network"]["probes"]["loopback_tcp"].__setitem__("transmitted_bytes", 7),
     "NETWORK_ROW_BINDING_MISMATCH:loopback_tcp"),
    (lambda r: r.pop("filesystem"), "FILESYSTEM_WORKER_BINDING_MISMATCH"),
])
def test_worker_integrity_denials(mutate, code, make_v3_receipt):
    receipt = make_v3_receipt()
    mutate(receipt)
    status, _detail, failure_code = predicate_worker_integrity(receipt)
    assert status == "FAILED"
    assert failure_code == code
