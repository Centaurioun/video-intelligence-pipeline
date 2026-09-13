"""Gate-1 whole-state synthetic readiness (M3) end-to-end certification.

This suite exercises the complete protocol surface in one place: the ten-file
closure, the frozen evidence boundary, deterministic identity, the retention
boundary, the schema namespace, and the prohibited-scope scan.

The only synthetic result asserted here is the fixture result recorded by the
owner-approved plan: Arm A Hit@1 = 0.5, Arm B Hit@1 = 1.0, delta = +0.5. That is
TEST FIXTURE EVIDENCE ONLY. It is not a real model result, a provider result, a
Gate-1 winner, archive-performance evidence, or a production metric default.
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
from gate1.synthetic import SyntheticRunError, apply_retention_tombstone, run_synthetic_fixture
from gate1.verify import (
    VerificationError,
    verify_path,
    verify_schemas,
    verify_synthetic_only,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "positive"
INPUT = FIXTURES / "input"
PRODUCED = FIXTURES / "produced"
REPO_ROOT = Path(__file__).resolve().parents[3]

AUTHORITY_SHA = "b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4"
SPEC_SHA = "d39fad8412b904d7d79cad8e15688bd4b348991f"
CONTRACT_BLOB = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
GATE0_CONTINUATION_BASE = "865c55c30147eb5320a80b70344f6201f98332f8"

RECEIPT_BOUNDARY = {
    "spec_sha": SPEC_SHA,
    "execution_authority_sha": AUTHORITY_SHA,
    "canonical_contract_blob": CONTRACT_BLOB,
    "execution_mode": "SYNTHETIC",
    "real_benchmark_executed": False,
    "provider_calls": 0,
    "network_egress_bytes": 0,
    "protected_media_used": False,
    "model_download_or_change": False,
    "winner_observed": False,
    "real_model_provider_claims": "NOT_OBSERVED",
    "gate0_terminal_sha": None,
    "gate_promotion": False,
}

PROHIBITED_RUNTIME_DIRS = (
    "models", "model_weights", "media", "videos", "proxies", "renders",
    "qdrant_storage", "cache", "caches", "output", "outputs",
)
CREDENTIAL_FILES = (".env", ".env.local", ".env.production", "credentials.json")


def _read(root: Path, name: str) -> Any:
    text = (root / name).read_text(encoding="utf-8")
    if name.endswith(".jsonl"):
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def _run(tmp_path: Path, name: str = "e2e") -> Path:
    return run_synthetic_fixture(INPUT, tmp_path / name, execution_authority_sha=AUTHORITY_SHA)


# --------------------------------------------------------------------------- #
# Whole-state execution
# --------------------------------------------------------------------------- #

def test_m3_end_to_end_run_produces_and_verifies_the_exact_closure(tmp_path):
    output = _run(tmp_path)
    assert {path.name for path in output.iterdir()} == set(ARTIFACT_FILENAMES)
    verify_path(output, mode="SYNTHETIC")


def test_m3_fixture_result_is_the_owner_approved_synthetic_value(tmp_path):
    report = _read(_run(tmp_path), "benchmark_report.json")
    assert report["arm_values"] == {"arm-a": 0.5, "arm-b": 1.0}
    assert report["primary_value"] == pytest.approx(0.5)
    assert report["validity"] == "VALID"
    assert report["benchmark_status"] == "PASS"


def test_m3_receipt_declares_the_complete_evidence_boundary(tmp_path):
    receipt = _read(_run(tmp_path), "synthetic_receipt.json")
    assert set(receipt) == set(RECEIPT_BOUNDARY)
    for field, expected in RECEIPT_BOUNDARY.items():
        assert receipt[field] == expected, f"receipt {field} must be {expected!r}"


def test_m3_run_is_distinct_in_identity_from_any_other_authority(tmp_path):
    output = _run(tmp_path)
    manifest = _read(output, "run_manifest.json")
    assert manifest["spec_sha"] == SPEC_SHA
    assert manifest["canonical_contract_blob"] == CONTRACT_BLOB
    assert manifest["run_id"] == f"syn-{manifest['frozen_protocol_digest'][:16]}"


# --------------------------------------------------------------------------- #
# Determinism, rebuildability, retention
# --------------------------------------------------------------------------- #

def test_m3_determinism_holds_end_to_end(tmp_path):
    assert identity_digest_map(_run(tmp_path, "one")) == identity_digest_map(_run(tmp_path, "two"))


def test_m3_complete_run_is_exactly_rebuildable(tmp_path):
    assert rebuildability_status(_run(tmp_path)) == EXACT_REBUILD_AVAILABLE


def test_m3_retention_refuses_exact_rebuildability(tmp_path):
    output = _run(tmp_path)
    apply_retention_tombstone(output, "embedding_results.jsonl")
    assert rebuildability_status(output) == EXACT_REBUILD_UNAVAILABLE
    with pytest.raises(VerificationError):
        verify_path(output, mode="SYNTHETIC")


def test_m3_committed_produced_root_is_a_verifiable_complete_run():
    assert rebuildability_status(PRODUCED) == EXACT_REBUILD_AVAILABLE
    verify_path(PRODUCED, mode="SYNTHETIC")


# --------------------------------------------------------------------------- #
# Scope, schema namespace, and prohibited surfaces
# --------------------------------------------------------------------------- #

def test_m3_schema_namespace_closes_over_the_ten_artifacts():
    verify_schemas(REPO_ROOT / "schemas" / "gate1")


def test_m3_synthetic_scan_finds_no_provider_or_model_surface():
    verify_synthetic_only(REPO_ROOT)


@pytest.mark.parametrize("name", PROHIBITED_RUNTIME_DIRS)
def test_m3_no_prohibited_runtime_directory_exists(name):
    assert not (REPO_ROOT / name).exists(), f"prohibited runtime directory {name} present"


@pytest.mark.parametrize("name", CREDENTIAL_FILES)
def test_m3_no_credential_file_exists(name):
    assert not (REPO_ROOT / name).exists(), f"credential file {name} present"


def test_m3_canonical_shared_contract_is_not_owned_by_gate1():
    """The Gate-1 namespace must not restate the canonical contract."""
    marker = "docs/architecture/CANONICAL_CONTRACTS.md"
    for path in sorted((REPO_ROOT / "src" / "gate1").rglob("*.py")):
        assert marker not in path.read_text(encoding="utf-8")


# --------------------------------------------------------------------------- #
# Real-execution prerequisite remains unsatisfied
# --------------------------------------------------------------------------- #

def test_m3_real_mode_still_refuses_the_gate0_continuation_base(tmp_path):
    """Real Gate-1 execution must fail closed until a valid Gate-0 receipt exists."""
    output = _run(tmp_path)
    contract = _read(output, "comparison_contract.json")
    assert contract["dependency_refs"]["gate0_terminal_sha"] is None
    assert contract["dependency_refs"]["gate0_dependency_state"] == (
        "EXACT_GATE0_TERMINAL_EVIDENCE_SHA_NOT_YET_AVAILABLE"
    )

    # Tamper the emitted contract to bind the Gate-0 continuation base and assert
    # the verifier refuses it.
    import shutil

    tampered = tmp_path / "tampered-real"
    shutil.copytree(output, tampered)
    contract = _read(tampered, "comparison_contract.json")
    contract["execution_mode"] = "REAL"
    contract["dependency_refs"]["gate0_terminal_sha"] = GATE0_CONTINUATION_BASE
    (tampered / "comparison_contract.json").write_text(
        json.dumps(contract, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    manifest = _read(tampered, "run_manifest.json")
    manifest["execution_mode"] = "REAL"
    (tampered / "run_manifest.json").write_text(
        json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    with pytest.raises(VerificationError):
        verify_path(tampered, mode="REAL")


def test_m3_runner_refuses_to_overwrite_an_existing_run(tmp_path):
    _run(tmp_path, "occupied")
    with pytest.raises(SyntheticRunError):
        run_synthetic_fixture(INPUT, tmp_path / "occupied", execution_authority_sha=AUTHORITY_SHA)
