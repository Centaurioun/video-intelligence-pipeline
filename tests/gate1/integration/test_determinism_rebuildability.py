"""Gate-1 determinism V06 and rebuildability/retention boundary V07.

RED-first. V06 proves two executions of the same frozen input are identity
identical and that volatile observations never enter identity. V07 proves that
authorized retention is refused as an exact-rebuild claim and that the permitted
tombstone carries provenance without leaking locators or secrets.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from gate1.artifacts import (
    ARTIFACT_FILENAMES,
    EXACT_REBUILD_AVAILABLE,
    EXACT_REBUILD_UNAVAILABLE,
    identity_digest_map,
    rebuildability_status,
)
from gate1.synthetic import apply_retention_tombstone, run_synthetic_fixture
from gate1.verify import VerificationError, verify_path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "positive"
INPUT = FIXTURES / "input"
PRODUCED = FIXTURES / "produced"
AUTHORITY_SHA = "b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4"

PERMITTED_TOMBSTONE_FIELDS = {
    "artifact_id",
    "artifact_type",
    "payload_digest",
    "producer_ref",
    "availability",
    "rebuildability",
}

FORBIDDEN_TOMBSTONE_SUBSTRINGS = (
    "/",
    "\\",
    "locator",
    "file_path",
    "source_path",
    "environment",
    "env_",
    "token",
    "secret",
    "credential",
    "password",
    "api_key",
    "request_body",
    "headers",
)


def _read(root: Path, name: str) -> Any:
    text = (root / name).read_text(encoding="utf-8")
    if name.endswith(".jsonl"):
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def _write(root: Path, name: str, payload: Any) -> None:
    (root / name).write_text(
        json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8"
    )


def _write_jsonl(root: Path, name: str, rows: list) -> None:
    (root / name).write_text(
        "".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in rows),
        encoding="utf-8",
    )


def _run(tmp_path: Path, name: str) -> Path:
    return run_synthetic_fixture(INPUT, tmp_path / name, execution_authority_sha=AUTHORITY_SHA)


# --------------------------------------------------------------------------- #
# V06 - deterministic identity across repeated runs
# --------------------------------------------------------------------------- #

def test_v06_two_runs_of_the_same_frozen_input_are_identity_identical(tmp_path):
    first = _run(tmp_path, "run-a")
    second = _run(tmp_path, "run-b")
    assert identity_digest_map(first) == identity_digest_map(second)


def test_v06_run_id_frozen_digest_status_and_ranks_are_reproduced(tmp_path):
    first = _run(tmp_path, "run-a")
    second = _run(tmp_path, "run-b")
    manifest_a = _read(first, "run_manifest.json")
    manifest_b = _read(second, "run_manifest.json")
    assert manifest_a["run_id"] == manifest_b["run_id"]
    assert manifest_a["frozen_protocol_digest"] == manifest_b["frozen_protocol_digest"]
    assert manifest_a["contract_digest"] == manifest_b["contract_digest"]
    assert _read(first, "ranked_candidates.jsonl") == _read(second, "ranked_candidates.jsonl")
    report_a = _read(first, "benchmark_report.json")
    report_b = _read(second, "benchmark_report.json")
    assert report_a == report_b
    assert report_a["benchmark_status"] == "PASS"
    assert report_a["primary_value"] == pytest.approx(0.5)


def test_v06_distinct_output_paths_do_not_enter_identity(tmp_path):
    first = _run(tmp_path, "nested/deeply/run-a")
    second = _run(tmp_path, "run-b")
    assert identity_digest_map(first) == identity_digest_map(second)
    assert (first / "run_manifest.json").read_bytes() == (second / "run_manifest.json").read_bytes()


def test_v06_execution_authority_sha_is_provenance_not_scientific_identity(tmp_path):
    first = run_synthetic_fixture(INPUT, tmp_path / "auth-a", execution_authority_sha=AUTHORITY_SHA)
    second = run_synthetic_fixture(INPUT, tmp_path / "auth-b",
                                   execution_authority_sha="1" * 40)
    assert (_read(first, "run_manifest.json")["frozen_protocol_digest"]
            == _read(second, "run_manifest.json")["frozen_protocol_digest"])
    assert (_read(first, "run_manifest.json")["run_id"]
            == _read(second, "run_manifest.json")["run_id"])
    # The authority SHA is still recorded as provenance.
    assert _read(second, "run_manifest.json")["execution_authority_sha"] == "1" * 40


def test_v06_volatile_resource_observations_are_excluded_from_identity(tmp_path):
    root = _run(tmp_path, "volatile")
    before = identity_digest_map(root)["embedding_results.jsonl"]

    rows = _read(root, "embedding_results.jsonl")
    rows[0]["envelope"]["wall_time_ms"] = 1234.5
    _write_jsonl(root, "embedding_results.jsonl", rows)

    after = identity_digest_map(root)["embedding_results.jsonl"]
    assert after == before, "a volatile resource observation must not change identity"


def test_v06_complete_run_is_exactly_rebuildable(tmp_path):
    root = _run(tmp_path, "complete")
    assert rebuildability_status(root) == EXACT_REBUILD_AVAILABLE
    verify_path(root, mode="SYNTHETIC")


# --------------------------------------------------------------------------- #
# V07 - retention and the tombstone boundary
# --------------------------------------------------------------------------- #

def test_v07_retention_refuses_the_exact_rebuild_claim(tmp_path):
    root = _run(tmp_path, "retained")
    apply_retention_tombstone(root, "embedding_results.jsonl")
    assert not (root / "embedding_results.jsonl").exists()
    assert rebuildability_status(root) == EXACT_REBUILD_UNAVAILABLE


def test_v07_post_retention_root_is_not_a_valid_complete_run(tmp_path):
    root = _run(tmp_path, "retained")
    apply_retention_tombstone(root, "embedding_results.jsonl")
    with pytest.raises(VerificationError):
        verify_path(root, mode="SYNTHETIC")


def test_v07_tombstone_retains_only_permitted_fields(tmp_path):
    root = _run(tmp_path, "tombstone")
    ledger = apply_retention_tombstone(root, "embedding_results.jsonl")
    tombstones = ledger["tombstones"]
    assert len(tombstones) == 1
    assert set(tombstones[0]) == PERMITTED_TOMBSTONE_FIELDS


def test_v07_tombstone_leaks_no_locator_path_or_secret(tmp_path):
    root = _run(tmp_path, "tombstone")
    ledger = apply_retention_tombstone(root, "embedding_results.jsonl")
    text = json.dumps(ledger["tombstones"][0]).lower()
    for forbidden in FORBIDDEN_TOMBSTONE_SUBSTRINGS:
        assert forbidden not in text, f"tombstone leaks {forbidden!r}"


def test_v07_tombstone_records_the_removed_payload_digest(tmp_path):
    root = _run(tmp_path, "tombstone")
    digest = identity_digest_map(root)["embedding_results.jsonl"]
    ledger = apply_retention_tombstone(root, "embedding_results.jsonl")
    recorded = ledger["tombstones"][0]["payload_digest"]
    assert len(recorded) == 64
    assert all(character in "0123456789abcdef" for character in recorded)
    assert recorded != digest, "the tombstone digest covers the removed artifact bytes"


def test_v07_tombstone_is_preserved_in_retained_provenance_evidence(tmp_path):
    root = _run(tmp_path, "tombstone")
    apply_retention_tombstone(root, "embedding_results.jsonl")
    ledger = _read(root, "failure_ledger.json")
    assert ledger["tombstones"][0]["availability"] == "REMOVED_BY_RETENTION"
    assert ledger["run_id"], "retained provenance stays run-bound after retention"


def test_v07_retention_requires_an_existing_artifact(tmp_path):
    root = _run(tmp_path, "retained")
    with pytest.raises(Exception):
        apply_retention_tombstone(root, "comparison_contract.json.nonexistent")
