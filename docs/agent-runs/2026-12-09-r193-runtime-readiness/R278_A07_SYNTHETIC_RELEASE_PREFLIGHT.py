#!/usr/bin/env python3
"""Reproducible, model-free R278 release-binding falsification check.

This fixture uses synthetic canonical records only.  It compares independent
release values to startup, preview, and launch arguments before dispatch.
It does not read private workload material or call the Personal Local app.
"""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy


FIELDS = (
    "execution_candidate_sha256", "attempt_id", "attempt_namespace",
    "output_root", "workload_sha256", "temporal_commitments_sha256",
    "query", "top_k", "application_commitment", "runtime_commitment",
    "constructor_ceiling", "encoding_ceiling", "deadline_seconds",
    "resource_ceilings", "retention_policy",
)


def canonical_bytes(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def pinned(payload: dict) -> dict:
    return {"payload": payload, "sha256": hashlib.sha256(canonical_bytes(payload)).hexdigest()}


def validate_pin(record: dict) -> dict:
    if type(record) is not dict or type(record.get("payload")) is not dict:
        raise ValueError("record shape invalid")
    digest = hashlib.sha256(canonical_bytes(record["payload"])).hexdigest()
    if record.get("sha256") != digest:
        raise ValueError("record digest invalid")
    return record["payload"]


def preflight(release: dict, startup: dict, preview: dict, launch: dict,
              counters: dict[str, int]) -> None:
    """Refuse before either constructor or workload dispatch can be entered."""
    independent = validate_pin(release)
    records = (validate_pin(startup), validate_pin(preview), launch)
    for key in FIELDS:
        expected = independent.get(key)
        if expected is None:
            raise ValueError(f"independent release field absent: {key}")
        if any(record.get(key) != expected for record in records):
            raise ValueError(f"release binding mismatch: {key}")
    # This point is the sole hand-off location to controlled construction and
    # dispatch; the executable fixture records those entries as test counters.
    counters["constructor_entries"] += 1
    counters["handler_dispatches"] += 1


def run() -> None:
    # Independent release expectation is authored first.  Startup/preview are
    # separately pinned records; launch arguments are a separate mapping.
    release_values = {
        "execution_candidate_sha256": "a" * 64,
        "attempt_id": "attempt-001", "attempt_namespace": "attempts",
        "output_root": "/synthetic/r278/attempt-001/output",
        "workload_sha256": "b" * 64, "temporal_commitments_sha256": "c" * 64,
        "query": "synthetic source moment", "top_k": 3,
        "application_commitment": "d" * 64, "runtime_commitment": "e" * 64,
        "constructor_ceiling": 1, "encoding_ceiling": 4,
        "deadline_seconds": 180,
        "resource_ceilings": {"rss_bytes": 8_589_934_592,
                              "mps_bytes": 12_884_901_888,
                              "temp_bytes": 33_554_432},
        "retention_policy": {"days": 14, "automatic_deletion": False},
    }
    release = pinned(release_values)
    startup = pinned(deepcopy(release_values))
    preview = pinned(deepcopy(release_values))
    launch = deepcopy(release_values)

    positive = {"constructor_entries": 0, "handler_dispatches": 0}
    preflight(release, startup, preview, launch, positive)
    assert positive == {"constructor_entries": 1, "handler_dispatches": 1}

    # Required regression: both actual records agree, carry valid digests, but
    # contradict the independently specified release namespace.
    bad_startup_values = deepcopy(release_values)
    bad_preview_values = deepcopy(release_values)
    bad_startup_values["attempt_namespace"] = "attempt-001"
    bad_preview_values["attempt_namespace"] = "attempt-001"
    negative = {"constructor_entries": 0, "handler_dispatches": 0}
    try:
        preflight(release, pinned(bad_startup_values), pinned(bad_preview_values),
                  deepcopy(release_values), negative)
    except ValueError as exc:
        assert "attempt_namespace" in str(exc)
    else:
        raise AssertionError("release/startup namespace mismatch was accepted")
    assert negative == {"constructor_entries": 0, "handler_dispatches": 0}
    print("PASS: matching release/startup/preview/launch; constructor=1 dispatch=1")
    print("PASS: independently mismatched namespace refused; constructor=0 dispatch=0")


if __name__ == "__main__":
    run()
