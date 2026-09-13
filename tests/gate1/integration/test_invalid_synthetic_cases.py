"""Gate-1 invalid protocol matrix I01-I10.

Every case applies exactly one mutation and must fail closed at the earliest
authoritative layer: the comparison validator (ContractError), the ranker
(RankingError), or the artifact verifier (VerificationError).

Input-level cases mutate a clone of the positive input and are rejected before
or during the run. Artifact-level cases mutate a clone of the committed produced
root and are rejected by the verifier; these cover defects that cannot be
expressed as a well-formed input at all (a tampered digest, a payload whose
space disagrees with its arm, a report that claims PASS while invalid).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Callable

import pytest

from gate1.contracts.validator import ContractError
from gate1.ranking import RankingError
from gate1.synthetic import run_synthetic_fixture
from gate1.verify import VerificationError, verify_path

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "positive"
INPUT = FIXTURES / "input"
PRODUCED = FIXTURES / "produced"
AUTHORITY_SHA = "b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4"


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n",
                    encoding="utf-8")


def _edit_json(root: Path, name: str, mutate: Callable[[Any], None]) -> None:
    payload = _read_json(root / name)
    mutate(payload)
    _write_json(root / name, payload)


def _edit_jsonl(root: Path, name: str, mutate: Callable[[list], None]) -> None:
    path = root / name
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]
    mutate(rows)
    path.write_text("".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n"
                            for row in rows), encoding="utf-8")


def _input_clone(tmp_path: Path, name: str) -> Path:
    destination = tmp_path / name
    shutil.copytree(INPUT, destination)
    return destination


def _run_rejected(tmp_path: Path, name: str, mutate: Callable[[Path], None]) -> None:
    """Mutate the input, then assert the run is rejected before producing output."""
    source = _input_clone(tmp_path, name)
    mutate(source)
    with pytest.raises(ContractError):
        run_synthetic_fixture(source, tmp_path / f"{name}-out",
                              execution_authority_sha=AUTHORITY_SHA)


def _tampered_root(tmp_path: Path, name: str, mutate: Callable[[Path], None]) -> Path:
    destination = tmp_path / name
    shutil.copytree(PRODUCED, destination)
    mutate(destination)
    return destination


# --------------------------------------------------------------------------- #
# Input-level cases: rejected by the comparison validator
# --------------------------------------------------------------------------- #

def test_i01_second_material_axis_change_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        def edit(rows: list) -> None:
            for row in rows:
                if row["arm_id"] == "arm-b":
                    row["window_profile_digest"] = "e" * 64
        _edit_jsonl(root, "capability_descriptors.jsonl", edit)

    _run_rejected(tmp_path, "i01", mutate)


def test_i02_pinned_control_removed_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        _edit_json(root, "comparison_contract.json",
                   lambda payload: payload["pinned_controls"].pop("metric"))

    _run_rejected(tmp_path, "i02", mutate)


def test_i02_pinned_control_altered_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        _edit_json(root, "comparison_contract.json",
                   lambda payload: payload["pinned_controls"].__setitem__("metric", "dot"))

    _run_rejected(tmp_path, "i02b", mutate)


def test_i03_source_disjointness_violation_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        _edit_json(root, "run_manifest.json", lambda payload: payload.__setitem__(
            "source_partitions",
            {"development": ["syn-src-shared"], "evaluation": ["syn-src-shared"]},
        ))

    _run_rejected(tmp_path, "i03", mutate)


def test_i04_judgments_in_ranking_inputs_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        def edit(payload: dict) -> None:
            payload["ranking_input_artifacts"] = sorted(
                set(payload["ranking_input_artifacts"]) | {"judgments.jsonl"}
            )
        _edit_json(root, "run_manifest.json", edit)

    _run_rejected(tmp_path, "i04", mutate)


@pytest.mark.parametrize("decision", ["DENY", "EXPIRED", "REVOKED"])
def test_i07_ineligible_policy_is_rejected(tmp_path, decision):
    def mutate(root: Path) -> None:
        def edit(rows: list) -> None:
            rows[0]["decision"] = decision
        _edit_jsonl(root, "policy_decisions.jsonl", edit)

    _run_rejected(tmp_path, f"i07-{decision.lower()}", mutate)


def test_i08_synthetic_descriptor_claiming_a_resolved_backend_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        def edit(rows: list) -> None:
            rows[0]["resolved_backend"] = "concrete-backend"
        _edit_jsonl(root, "capability_descriptors.jsonl", edit)

    _run_rejected(tmp_path, "i08", mutate)


def test_i05_b_dimension_mismatch_is_rejected_by_the_ranker(tmp_path):
    """A candidate vector of a different width cannot be scored against a query."""
    source = _input_clone(tmp_path, "i05b")
    payload = _read_json(source / "vectors.json")
    for row in payload["vectors"]:
        if row["arm_id"] == "arm-a" and row["key"] == "c1":
            row["vector"] = [1.0, 0.0, 0.0]
    _write_json(source / "vectors.json", payload)
    with pytest.raises(RankingError):
        run_synthetic_fixture(source, tmp_path / "i05b-out",
                              execution_authority_sha=AUTHORITY_SHA)


# --------------------------------------------------------------------------- #
# Artifact-level cases: rejected by the verifier
# --------------------------------------------------------------------------- #

def test_i05_candidate_space_disagreeing_with_its_arm_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        def edit(rows: list) -> None:
            for row in rows:
                if row["payload"]["candidate_id"] == "c1" and row["envelope"]["arm_id"] == "arm-b":
                    row["payload"]["space_id"] = "space-synthetic-arm-a"
        _edit_jsonl(root, "embedding_results.jsonl", edit)

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i05", mutate), mode="SYNTHETIC")


def test_i06_missing_config_digest_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        def edit(rows: list) -> None:
            rows[0].pop("config_digest")
        _edit_jsonl(root, "capability_descriptors.jsonl", edit)

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i06", mutate), mode="SYNTHETIC")


def test_i06_corrupt_reference_digest_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        _edit_json(root, "run_manifest.json",
                   lambda payload: payload.__setitem__("contract_digest", "0" * 64))

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i06b", mutate), mode="SYNTHETIC")


def test_i06_dangling_artifact_reference_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        def edit(rows: list) -> None:
            rows[0]["representation_id"] = "rep-does-not-exist"
        _edit_jsonl(root, "ranked_candidates.jsonl", edit)

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i06c", mutate), mode="SYNTHETIC")


@pytest.mark.parametrize(
    "field,value",
    [
        ("tie_rule", "different-tie-rule"),
        ("retry_policy", "ALLOW_ONE_RETRY"),
        ("primary_metric", {"metric_id": "query_macro_hit_at_1", "k": 1, "min_delta": 0.1,
                            "require_complete_coverage": True}),
    ],
)
def test_i09_post_freeze_contract_mutation_is_rejected(tmp_path, field, value):
    def mutate(root: Path) -> None:
        _edit_json(root, "comparison_contract.json",
                   lambda payload: payload.__setitem__(field, value))

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, f"i09-{field}", mutate), mode="SYNTHETIC")


def test_i09_post_freeze_descriptor_mutation_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        def edit(rows: list) -> None:
            rows[0]["space_id"] = "space-tampered"
        _edit_jsonl(root, "capability_descriptors.jsonl", edit)

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i09d", mutate), mode="SYNTHETIC")


def test_i09_post_freeze_source_partition_mutation_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        _edit_json(root, "run_manifest.json", lambda payload: payload["source_partitions"].__setitem__(
            "evaluation", ["syn-src-other"]
        ))

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i09s", mutate), mode="SYNTHETIC")


def test_i09_post_freeze_fault_mutation_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        _edit_json(root, "run_manifest.json",
                   lambda payload: payload.__setitem__("synthetic_fault", "RESOURCE_OPERABILITY"))

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i09f", mutate), mode="SYNTHETIC")


def test_i10_pass_with_false_validity_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        def edit(payload: dict) -> None:
            payload["validity"] = "INVALID_PROTOCOL"
            payload["benchmark_status"] = "PASS"
        _edit_json(root, "benchmark_report.json", edit)

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i10", mutate), mode="SYNTHETIC")


def test_i10_missing_required_failure_record_is_rejected(tmp_path):
    """A required failure/coverage record cannot simply be absent."""
    def mutate(root: Path) -> None:
        (root / "failure_ledger.json").unlink()

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i10b", mutate), mode="SYNTHETIC")


def test_i10_failure_state_disagreeing_with_the_report_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        _edit_json(root, "failure_ledger.json",
                   lambda payload: payload.__setitem__("event_type", "RESOURCE_OPERABILITY"))

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i10c", mutate), mode="SYNTHETIC")


def test_i08_envelope_claiming_a_resolved_backend_is_rejected(tmp_path):
    def mutate(root: Path) -> None:
        def edit(rows: list) -> None:
            rows[0]["envelope"]["resolved_backend"] = "concrete-backend"
        _edit_jsonl(root, "embedding_results.jsonl", edit)

    with pytest.raises(VerificationError):
        verify_path(_tampered_root(tmp_path, "i08b", mutate), mode="SYNTHETIC")


# --------------------------------------------------------------------------- #
# The valid cases must remain valid alongside the invalid matrix
# --------------------------------------------------------------------------- #

def test_the_positive_fixture_still_runs_while_the_matrix_is_rejected(tmp_path):
    output = run_synthetic_fixture(INPUT, tmp_path / "still-valid",
                                   execution_authority_sha=AUTHORITY_SHA)
    verify_path(output, mode="SYNTHETIC")
    assert _read_json(output / "benchmark_report.json")["benchmark_status"] == "PASS"
