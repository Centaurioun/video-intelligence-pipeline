from __future__ import annotations

import copy
import subprocess
from itertools import combinations
from pathlib import Path

import pytest
from test_remaining_work_convergence import matrix_fixture, seal

ROOT_TASK_IDS = ["H3-A07", "H3-B05", "H3-C05", "H3-D05", "H3-E05", "H3-F03"]
APPROVED_DISPOSITIONS = {
    "NO_OVERLAP",
    "MECHANICAL_ORDER_ONLY",
    "CONTRACT_RECONCILIATION_REQUIRED",
    "VERIFY_BLOCKED",
    "REPAIR_BLOCKED",
    "PARKED_AUTHORITY",
}


def evidence_ref(label: str = "fixture") -> dict:
    return {
        "locator": {"type": "GIT_BLOB", "object_id": "a" * 40, "path": f"evidence/{label}.json"},
        "source_identity": f"synthetic:{label}",
        "source_revision": "b" * 40,
        "sha256": "c" * 64,
    }


def pair_row(a: str, b: str, index: int) -> dict:
    return {
        "task_id_a": a,
        "task_id_b": b,
        "path_overlap": [],
        "shared_contract_overlap": [],
        "git_ancestry_relation": "UNRELATED",
        "dependency_generation_relationship": "INDEPENDENT",
        "git_conflict_status": {"status": "NOT_OBSERVED", "reason": "synthetic Git comparison unavailable"},
        "semantic_contract_conflict_status": {"status": "NOT_OBSERVED", "reason": "synthetic contract comparison unavailable"},
        "supporting_evidence_refs": [evidence_ref(f"pair-{index:02d}")],
        "adjudication_id": f"adjudication-{index:02d}",
    }


def adjudication(a: str, b: str, index: int) -> dict:
    return {
        "adjudication_id": f"adjudication-{index:02d}",
        "subject_task_ids": [a, b],
        "disposition": "NO_OVERLAP",
        "owner_id": "synthetic-owner",
        "allowed_mechanical_action": "NONE",
        "problem_ids": [],
        "delta_ids": [],
        "evidence_refs": [evidence_ref(f"adjudication-{index:02d}")],
    }


def pair_document() -> dict:
    pairs = list(combinations(ROOT_TASK_IDS, 2))
    return {
        "root_task_ids": ROOT_TASK_IDS.copy(),
        "candidates": [
            {
                "task_id": task_id,
                "problems": [{"problem_id": f"problem-{task_id}"}],
                "deltas": [{"delta_id": f"delta-{task_id}"}],
                "consumed_contracts": [{"contract_id": "contract-shared", "fingerprint": "d" * 40}],
                "produced_contracts": [],
            }
            for task_id in ROOT_TASK_IDS
        ],
        "pairwise": [pair_row(a, b, i) for i, (a, b) in enumerate(pairs)],
        "adjudications": [adjudication(a, b, i) for i, (a, b) in enumerate(pairs)],
        "integration_order": {"constraints": []},
    }


def validate_pairs(document: dict) -> None:
    from scripts.remaining_work_convergence_pairs import validate_pairwise_and_adjudications

    validate_pairwise_and_adjudications(document)


def validate_order(document: dict) -> None:
    from scripts.remaining_work_convergence_pairs import validate_integration_order

    validate_integration_order(document)


def assert_code(call, expected: str) -> None:
    from scripts.remaining_work_convergence import ConvergenceMatrixError

    with pytest.raises(ConvergenceMatrixError) as caught:
        call()
    assert caught.value.code == expected
    assert str(caught.value)


def test_exact_canonical_fifteen_pairs_and_scoped_adjudications_are_accepted():
    assert validate_pairs(pair_document()) is None


@pytest.mark.parametrize(
    "mutation",
    [
        pytest.param(lambda d: d["pairwise"].pop(), id="missing-pair"),
        pytest.param(lambda d: d["pairwise"].__setitem__(1, copy.deepcopy(d["pairwise"][0])), id="duplicate-pair"),
        pytest.param(lambda d: d["pairwise"][0].update(task_id_a=ROOT_TASK_IDS[1], task_id_b=ROOT_TASK_IDS[0]), id="reversed-endpoints"),
        pytest.param(lambda d: d["pairwise"].reverse(), id="wrong-canonical-order"),
        pytest.param(lambda d: d["pairwise"].append(pair_row("H3-A07", "H3-Z99", 99)), id="extra-non-root-pair"),
        pytest.param(lambda d: d["pairwise"][0].update(task_id_b=ROOT_TASK_IDS[0]), id="duplicate-task-ids"),
    ],
)
def test_pair_vector_must_equal_exact_lexicographic_combinations(mutation):
    document = pair_document()
    mutation(document)
    assert_code(lambda: validate_pairs(document), "PAIR_VECTOR_MISMATCH")


def test_pair_rows_with_noncanonical_endpoint_normalization_are_refused():
    document = pair_document()
    document["pairwise"][0]["task_id_a"] = "H3-Z99"
    document["pairwise"][0]["task_id_b"] = "H3-A07"
    assert_code(lambda: validate_pairs(document), "PAIR_VECTOR_MISMATCH")


@pytest.mark.parametrize(
    "mutation",
    [
        pytest.param(lambda row: row["git_conflict_status"].pop("reason"), id="missing-not-observed-reason"),
        pytest.param(lambda row: row.update(supporting_evidence_refs=[]), id="missing-pair-evidence"),
        pytest.param(lambda row: row["semantic_contract_conflict_status"].update(reason="  "), id="blank-not-observed-reason"),
    ],
)
def test_not_observed_pair_status_requires_reason_and_immutable_evidence(mutation):
    document = pair_document()
    mutation(document["pairwise"][0])
    assert_code(lambda: validate_pairs(document), "PAIR_EVIDENCE_INVALID")


def test_unknown_adjudication_reference_is_refused():
    document = pair_document()
    document["pairwise"][0]["adjudication_id"] = "unknown-adjudication"
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_REFERENCE_INVALID")


def test_absent_adjudication_is_refused():
    document = pair_document()
    document["adjudications"].pop()
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_COVERAGE_INVALID")


def test_duplicate_adjudication_id_is_refused():
    document = pair_document()
    document["adjudications"][1]["adjudication_id"] = document["adjudications"][0]["adjudication_id"]
    document["adjudications"].sort(key=lambda item: item["adjudication_id"])
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_ID_INVALID")


def test_reordered_adjudications_are_refused_with_stable_boundary():
    document = pair_document()
    document["adjudications"].reverse()

    assert_code(lambda: validate_pairs(document), "ADJUDICATION_ID_INVALID")


def test_unsupported_disposition_is_refused():
    document = pair_document()
    document["adjudications"][0]["disposition"] = "AUTO_MERGE"
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_INVALID")


def test_adjudication_with_unknown_root_is_refused():
    document = pair_document()
    document["adjudications"][0]["subject_task_ids"] = ["H3-A07", "H3-Z99"]
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_SCOPE_INVALID")


def test_unhashable_adjudication_root_is_refused_with_stable_error():
    document = pair_document()
    document["adjudications"][0]["subject_task_ids"] = ["H3-A07", ["H3-B05"]]
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_SCOPE_INVALID")


def test_unhashable_candidate_task_id_is_refused_with_stable_error():
    document = pair_document()
    document["candidates"][0]["task_id"] = []
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_REFERENCE_INVALID")


def test_unhashable_disposition_is_refused_with_stable_error():
    document = pair_document()
    document["adjudications"][0]["disposition"] = []
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_INVALID")


def test_adjudication_scope_must_match_its_pair():
    document = pair_document()
    document["adjudications"][0]["subject_task_ids"] = [ROOT_TASK_IDS[0], ROOT_TASK_IDS[2]]
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_SCOPE_INVALID")


def test_missing_owner_is_refused():
    document = pair_document()
    del document["adjudications"][0]["owner_id"]
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_INVALID")


def test_mechanical_order_only_requires_a_bounded_action():
    document = pair_document()
    document["adjudications"][0]["disposition"] = "MECHANICAL_ORDER_ONLY"
    document["adjudications"][0]["allowed_mechanical_action"] = "NONE"
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_ACTION_INVALID")


def test_missing_adjudication_evidence_is_refused():
    document = pair_document()
    document["adjudications"][0]["evidence_refs"] = []
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_EVIDENCE_INVALID")


@pytest.mark.parametrize(
    ("field", "key"),
    [("problem_ids", "problem-H3-A07"), ("delta_ids", "delta-H3-A07")],
)
def test_duplicate_problem_or_delta_ids_are_refused(field, key):
    document = pair_document()
    document["adjudications"][0][field] = [key, key]
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_REFERENCE_INVALID")


@pytest.mark.parametrize(
    ("field", "value"),
    [("problem_ids", "missing-problem"), ("delta_ids", "missing-delta")],
)
def test_unknown_problem_or_delta_id_is_refused(field, value):
    document = pair_document()
    document["adjudications"][0][field] = [value]
    assert_code(lambda: validate_pairs(document), "ADJUDICATION_REFERENCE_INVALID")


def test_no_overlap_is_refused_when_pair_records_path_overlap():
    document = pair_document()
    document["pairwise"][0]["path_overlap"] = ["src/shared.py"]
    assert_code(lambda: validate_pairs(document), "NO_OVERLAP_CONTRADICTED")


def test_no_overlap_is_refused_when_pair_records_shared_contract_overlap():
    document = pair_document()
    document["pairwise"][0]["shared_contract_overlap"] = [
        {"contract_id": "contract-shared", "fingerprint": "d" * 40}
    ]
    assert_code(lambda: validate_pairs(document), "NO_OVERLAP_CONTRADICTED")


def _git(repo: Path, *args: str, check: bool = True):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _commit_branch(repo: Path, branch: str, base: str, path: str, content: str) -> None:
    _git(repo, "switch", "-q", "-c", branch, base)
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", "--", path)
    _git(repo, "commit", "-q", "-m", branch)


def _synthetic_repo(path: Path) -> str:
    _git(path, "init", "-q")
    _git(path, "config", "user.name", "Synthetic G01 test")
    _git(path, "config", "user.email", "g01-test@example.invalid")
    (path / "shared.txt").write_text("base\n", encoding="utf-8")
    _git(path, "add", "--", "shared.txt")
    _git(path, "commit", "-q", "-m", "base")
    return _git(path, "rev-parse", "HEAD").stdout.strip()


def test_clean_merge_does_not_make_recorded_contract_overlap_no_overlap(tmp_path):
    repo = tmp_path / "clean-merge"
    repo.mkdir()
    base = _synthetic_repo(repo)
    _commit_branch(repo, "candidate-a", base, "a.txt", "A\n")
    _commit_branch(repo, "candidate-b", base, "b.txt", "B\n")
    merge = _git(repo, "merge-tree", "--write-tree", "candidate-a", "candidate-b", check=False)
    assert merge.returncode == 0

    document = pair_document()
    row = document["pairwise"][0]
    row["git_conflict_status"] = {
        "status": "CLEAN_MERGE",
        "reason": f"synthetic merge-tree produced {merge.stdout.splitlines()[0]}",
    }
    row["semantic_contract_conflict_status"] = {
        "status": "NOT_OBSERVED",
        "reason": "synthetic semantic comparison intentionally omitted",
    }
    document["candidates"][0]["consumed_contracts"][0]["fingerprint"] = "e" * 40
    document["candidates"][1]["consumed_contracts"][0]["fingerprint"] = "f" * 40
    row["shared_contract_overlap"] = [{"contract_id": "contract-shared", "fingerprint": "d" * 40}]

    # The clean merge-tree result cannot clear the independently recorded overlap.
    assert_code(lambda: validate_pairs(document), "NO_OVERLAP_CONTRADICTED")


def test_pair_validation_preserves_explicit_semantic_status_when_git_conflicts(tmp_path):
    repo = tmp_path / "text-conflict"
    repo.mkdir()
    base = _synthetic_repo(repo)
    _commit_branch(repo, "candidate-a", base, "shared.txt", "from A\n")
    _commit_branch(repo, "candidate-b", base, "shared.txt", "from B\n")
    merge = _git(repo, "merge-tree", "--write-tree", "candidate-a", "candidate-b", check=False)
    assert merge.returncode != 0
    assert "shared.txt" in merge.stdout

    document = pair_document()
    row = document["pairwise"][0]
    row["path_overlap"] = ["shared.txt"]
    row["git_conflict_status"] = {"status": "TEXTUAL_CONFLICT", "reason": "synthetic merge-tree conflict"}
    row["semantic_contract_conflict_status"] = {
        "status": "NOT_OBSERVED",
        "reason": "textual conflict is not semantic contract evidence",
    }
    document["adjudications"][0]["disposition"] = "REPAIR_BLOCKED"

    assert validate_pairs(document) is None
    assert row["semantic_contract_conflict_status"]["status"] == "NOT_OBSERVED"


def test_mutable_path_only_evidence_is_refused():
    document = pair_document()
    document["pairwise"][0]["supporting_evidence_refs"][0] = {"path": "evidence/current.json"}
    assert_code(lambda: validate_pairs(document), "PAIR_EVIDENCE_INVALID")


def constraint(identifier: str, before: str, after: str) -> dict:
    return {
        "constraint_id": identifier,
        "before_task_id": before,
        "after_task_id": after,
        "reason": "synthetic precedence evidence",
        "related_pair_id": "adjudication-00",
        "evidence_refs": [evidence_ref(f"order-{identifier}")],
    }


def order_document(constraints: list[dict] | None = None) -> dict:
    return {
        "root_task_ids": ROOT_TASK_IDS.copy(),
        "adjudications": [{"adjudication_id": f"adjudication-{i:02d}"} for i in range(15)],
        "integration_order": {"constraints": [] if constraints is None else constraints},
    }


@pytest.mark.parametrize(
    "constraints",
    [
        pytest.param([constraint("c1", "H3-A07", "H3-Z99")], id="unknown-endpoint"),
        pytest.param([constraint("c1", "H3-A07", [])], id="unhashable-endpoint"),
        pytest.param([constraint("c1", "H3-A07", "H3-A07")], id="self-edge"),
        pytest.param(
            [constraint("c1", "H3-A07", "H3-B05"), constraint("c2", "H3-A07", "H3-B05")],
            id="duplicate-edge",
        ),
        pytest.param(
            [constraint("z-last", "H3-A07", "H3-B05"), constraint("a-first", "H3-B05", "H3-C05")],
            id="unsorted-constraints",
        ),
        pytest.param(
            [constraint("c1", "H3-A07", "H3-B05"), constraint("c2", "H3-B05", "H3-A07")],
            id="directed-cycle",
        ),
    ],
)
def test_invalid_precedence_constraints_are_refused(constraints):
    assert_code(lambda: validate_order(order_document(constraints)), "INTEGRATION_ORDER_INVALID")


def test_precedence_constraint_requires_immutable_evidence():
    item = constraint("c1", "H3-A07", "H3-B05")
    item["evidence_refs"] = []
    assert_code(lambda: validate_order(order_document([item])), "INTEGRATION_ORDER_EVIDENCE_INVALID")


def test_valid_partial_order_leaves_unrelated_roots_unordered():
    constraints = [
        constraint("order-01", "H3-A07", "H3-B05"),
        constraint("order-02", "H3-C05", "H3-D05"),
    ]
    assert validate_order(order_document(constraints)) is None


def test_verify_complete_matrix_uses_task4_then_task5(matrix_fixture):
    from scripts.remaining_work_convergence_pairs import verify_complete_matrix
    from test_remaining_work_convergence import seal

    document = matrix_fixture["document"]
    raw_bytes = seal(document)
    assert verify_complete_matrix(document, raw_bytes, matrix_fixture["repo"]) is None


def test_verify_complete_matrix_runs_task4_identity_verification_first(matrix_fixture):
    from scripts.remaining_work_convergence import ConvergenceMatrixError
    from scripts.remaining_work_convergence_canonical import canonical_json_bytes
    from scripts.remaining_work_convergence_pairs import verify_complete_matrix
    from test_remaining_work_convergence import seal

    document = copy.deepcopy(matrix_fixture["document"])
    document["pairwise"].pop()
    raw_bytes = seal(document)
    assert_code(lambda: verify_complete_matrix(document, raw_bytes, matrix_fixture["repo"]), "SCHEMA_INVALID")
    assert ConvergenceMatrixError.__name__ == "ConvergenceMatrixError"
    assert raw_bytes == canonical_json_bytes(document)


def test_verify_complete_matrix_resolves_mechanical_action_evidence(matrix_fixture):
    from scripts.remaining_work_convergence import ConvergenceMatrixError
    from scripts.remaining_work_convergence_pairs import verify_complete_matrix
    from test_remaining_work_convergence import seal

    document = copy.deepcopy(matrix_fixture["document"])
    invalid_ref = evidence_ref("action-evidence-does-not-exist")
    document["adjudications"][0]["allowed_mechanical_action"] = {
        "action_id": "synthetic-action",
        "operation": "copy an exact recorded path",
        "paths": ["src/module.py"],
        "input_refs": [invalid_ref],
        "expected_output_digests": [{"path": "src/module.py", "sha256": "d" * 64}],
        "supporting_evidence_refs": [invalid_ref],
    }
    raw_bytes = seal(document)
    with pytest.raises(ConvergenceMatrixError) as caught:
        verify_complete_matrix(document, raw_bytes, matrix_fixture["repo"])
    assert caught.value.code == "ADJUDICATION_ACTION_EVIDENCE_INVALID"
