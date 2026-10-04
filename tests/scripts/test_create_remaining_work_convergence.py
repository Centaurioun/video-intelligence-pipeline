from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from itertools import combinations
from pathlib import Path

import pytest

from test_remaining_work_convergence import ROOT_TASK_IDS, matrix_fixture


def _writer_module():
    path = Path(__file__).resolve().parents[2] / "scripts" / "create-remaining-work-convergence.py"
    spec = importlib.util.spec_from_file_location("create_remaining_work_convergence", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return result.stdout.strip()


def _committed_ref(repo: Path, path: str, value: object) -> dict:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(payload)
    _git(repo, "add", "--", path)
    staged_diff = subprocess.run(
        ["git", "-C", str(repo), "diff", "--cached", "--quiet", "--", path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    if staged_diff.returncode == 1:
        _git(repo, "commit", "-q", "-m", f"synthetic evidence {Path(path).name}")
    else:
        assert staged_diff.returncode == 0, staged_diff.stderr
        assert _git(repo, "cat-file", "-e", f"HEAD:{path}") == ""
    revision = _git(repo, "rev-parse", "HEAD")
    blob = _git(repo, "rev-parse", f"{revision}:{path}")
    assert _git(repo, "cat-file", "blob", blob) == payload.decode("utf-8")
    return {
        "locator": {"type": "GIT_BLOB", "object_id": blob, "path": path},
        "source_identity": f"synthetic:{path}",
        "source_revision": revision,
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def test_committed_ref_reuses_unchanged_committed_blob(matrix_fixture):
    repo = matrix_fixture["repo"]
    path = "writer-input/repeated.json"
    value = {"synthetic": "evidence"}

    first = _committed_ref(repo, path, value)
    committed = _git(repo, "rev-parse", "HEAD")
    second = _committed_ref(repo, path, value)

    assert first == second
    assert first["source_revision"] == committed
    assert _git(repo, "rev-parse", "HEAD") == committed
    assert _git(repo, "cat-file", "blob", second["locator"]["object_id"]) == '{"synthetic":"evidence"}'


def _inputs(matrix_fixture, *, candidates=None, pairs=None, adjudications=None, constraints=None):
    repo = matrix_fixture["repo"]
    document = matrix_fixture["document"]
    candidates = document["candidates"] if candidates is None else candidates
    pairs = document["pairwise"] if pairs is None else pairs
    adjudications = document["adjudications"] if adjudications is None else adjudications
    constraints = document["integration_order"]["constraints"] if constraints is None else constraints
    return {
        "candidate_records": [
            _committed_ref(repo, f"writer-input/candidates/{i:02d}.json", row)
            for i, row in enumerate(candidates)
        ],
        "pair_records": [
            _committed_ref(repo, f"writer-input/pairs/{i:02d}.json", row)
            for i, row in enumerate(pairs)
        ],
        "adjudications": [
            _committed_ref(repo, f"writer-input/adjudications/{i:02d}.json", row)
            for i, row in enumerate(adjudications)
        ],
        "constraints": [
            _committed_ref(repo, f"writer-input/constraints/{i:02d}.json", row)
            for i, row in enumerate(constraints)
        ],
        "frozen_core_ref": document["frozen_core"]["ref"],
        "repo_root": repo,
    }


def _build(tmp_path, matrix_fixture, **changes):
    writer = _writer_module()
    inputs = _inputs(matrix_fixture, **changes)
    output = tmp_path / "new-parent" / "matrix.json"
    document = writer.build_matrix_document(**inputs)
    return document, output, inputs


def _write(tmp_path, matrix_fixture, **changes):
    writer = _writer_module()
    inputs = _inputs(matrix_fixture, **changes)
    output = tmp_path / "new-parent" / "matrix.json"
    document = writer.write_matrix(output_path=output, **inputs)
    return document, output, inputs


def _assert_code(call, expected: str) -> None:
    from scripts.remaining_work_convergence import ConvergenceMatrixError

    with pytest.raises(ConvergenceMatrixError) as caught:
        call()
    assert caught.value.code == expected


def test_one_missing_root_is_refused_before_output_creation(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    rows = matrix_fixture["document"]["candidates"][:-1]
    inputs = _inputs(matrix_fixture, candidates=rows)
    output = tmp_path / "not-created" / "matrix.json"
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "CANDIDATE_ROOT_SET_MISMATCH")
    assert not output.parent.exists()


def test_duplicate_root_is_refused_before_output_creation(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    rows = list(matrix_fixture["document"]["candidates"])
    rows[-1] = {**rows[-1], "task_id": rows[0]["task_id"]}
    inputs = _inputs(matrix_fixture, candidates=rows)
    output = tmp_path / "not-created" / "matrix.json"
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "CANDIDATE_ROOT_SET_MISMATCH")
    assert not output.parent.exists()


def test_branch_name_without_immutable_candidate_is_refused(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    inputs = _inputs(matrix_fixture)
    inputs["candidate_records"][0] = "refs/heads/H3-A07"
    output = tmp_path / "not-created" / "matrix.json"
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "WRITER_INPUT_INVALID")
    assert not output.parent.exists()


def test_candidate_evidence_mismatch_is_refused_before_output_creation(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    rows = list(matrix_fixture["document"]["candidates"])
    rows[0] = {**rows[0], "changed_paths": ["synthetic/forged-path.txt"]}
    inputs = _inputs(matrix_fixture, candidates=rows)
    output = tmp_path / "not-created" / "matrix.json"
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "CANDIDATE_EVIDENCE_MISMATCH")
    assert not output.parent.exists()


def test_incomplete_fifteen_pair_set_is_refused_before_output_creation(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    inputs = _inputs(matrix_fixture, pairs=matrix_fixture["document"]["pairwise"][:-1])
    output = tmp_path / "not-created" / "matrix.json"
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "PAIR_VECTOR_MISMATCH")
    assert not output.parent.exists()


def test_unresolved_pair_adjudication_is_refused_before_output_creation(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    adjudications = matrix_fixture["document"]["adjudications"][:-1]
    inputs = _inputs(matrix_fixture, adjudications=adjudications)
    output = tmp_path / "not-created" / "matrix.json"
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "ADJUDICATION_COVERAGE_INVALID")
    assert not output.parent.exists()


def test_invalid_integration_order_constraint_is_refused_before_output_creation(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    constraints = [dict(matrix_fixture["document"]["integration_order"]["constraints"][0])]
    constraints[0]["before_task_id"] = constraints[0]["after_task_id"]
    inputs = _inputs(matrix_fixture, constraints=constraints)
    output = tmp_path / "not-created" / "matrix.json"
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "INTEGRATION_ORDER_INVALID")
    assert not output.parent.exists()


def test_existing_output_with_another_digest_is_never_overwritten(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    inputs = _inputs(matrix_fixture)
    output = tmp_path / "matrix.json"
    output.write_bytes(b"existing bytes")
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "OUTPUT_EXISTS")
    assert output.read_bytes() == b"existing bytes"


def test_same_digest_idempotent_write_returns_existing_canonical_artifact(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    inputs = _inputs(matrix_fixture)
    output = tmp_path / "matrix.json"
    first = write_matrix(output_path=output, **inputs)
    before = output.read_bytes()
    second = write_matrix(output_path=output, **inputs)
    assert second == first
    assert output.read_bytes() == before


def test_successful_write_has_canonical_bytes_and_full_verifier_accepts(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    from scripts.remaining_work_convergence_canonical import canonical_json_bytes, compute_matrix_digest
    from scripts.remaining_work_convergence_pairs import verify_complete_matrix

    inputs = _inputs(matrix_fixture)
    output = tmp_path / "matrix.json"
    document = write_matrix(output_path=output, **inputs)
    raw = output.read_bytes()
    assert raw == canonical_json_bytes(document)
    assert document["matrix_digest"] == compute_matrix_digest(document)
    assert [row["task_id"] for row in document["candidates"]] == ROOT_TASK_IDS
    assert len(document["pairwise"]) == len(list(combinations(ROOT_TASK_IDS, 2))) == 15
    assert verify_complete_matrix(document, raw, matrix_fixture["repo"]) is None


def test_writer_invokes_full_verifier_before_atomic_commit(tmp_path, matrix_fixture, monkeypatch):
    writer = _writer_module()

    calls = []
    original = writer.verify_complete_matrix

    def recording_verifier(*args, **kwargs):
        calls.append((args, kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(writer, "verify_complete_matrix", recording_verifier)
    inputs = _inputs(matrix_fixture)
    output = tmp_path / "matrix.json"
    writer.write_matrix(output_path=output, **inputs)
    assert len(calls) >= 1
    assert calls[-1][0][1] == output.read_bytes()
