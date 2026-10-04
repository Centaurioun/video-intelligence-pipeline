from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from test_create_remaining_work_convergence import _inputs, _writer_module
from test_remaining_work_convergence import matrix_fixture


SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "verify-remaining-work-convergence.py"


def _seal(document: dict) -> bytes:
    from scripts.remaining_work_convergence_canonical import canonical_json_bytes, compute_matrix_digest

    document["matrix_digest"] = compute_matrix_digest(document)
    return canonical_json_bytes(document)


def _valid_matrix(tmp_path, matrix_fixture) -> tuple[Path, bytes]:
    write_matrix = _writer_module().write_matrix
    output = tmp_path / "valid" / "matrix.json"
    write_matrix(output_path=output, **_inputs(matrix_fixture))
    return output, output.read_bytes()


def _run(matrix_path: Path, repo_root: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SCRIPT.parents[1]) + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--matrix", str(matrix_path), "--repo-root", str(repo_root)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        check=False,
    )


def _failure_code(result: subprocess.CompletedProcess, expected: str) -> None:
    assert result.returncode == 2
    receipt = json.loads(result.stderr)
    assert receipt["error_code"] == expected
    assert receipt["status"] == "BLOCKED"
    assert isinstance(receipt["message"], str) and receipt["message"]
    assert result.stdout == ""


def test_valid_artifact_prints_only_stable_ordered_identities(tmp_path, matrix_fixture):
    path, original = _valid_matrix(tmp_path, matrix_fixture)
    result = _run(path, matrix_fixture["repo"])
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert list(report) == ["matrix_digest", "candidates"]
    assert report["matrix_digest"] == json.loads(original)["matrix_digest"]
    assert report["candidates"] == [
        {"task_id": row["task_id"], "candidate_sha": row["candidate_sha"], "tree_sha": row["tree_sha"]}
        for row in matrix_fixture["document"]["candidates"]
    ]
    assert result.stderr == ""
    assert path.read_bytes() == original


def test_malformed_json_fails_without_modifying_input(tmp_path, matrix_fixture):
    path = tmp_path / "malformed.json"
    raw = b'{"unfinished":'
    path.write_bytes(raw)
    result = _run(path, matrix_fixture["repo"])
    _failure_code(result, "JSON_INVALID")
    assert path.read_bytes() == raw


def test_schema_failure_fails_without_modifying_input(tmp_path, matrix_fixture):
    path, _ = _valid_matrix(tmp_path, matrix_fixture)
    document = json.loads(path.read_bytes())
    document["unexpected"] = True
    raw = _seal(document)
    path.write_bytes(raw)
    result = _run(path, matrix_fixture["repo"])
    _failure_code(result, "SCHEMA_INVALID")
    assert path.read_bytes() == raw


def test_semantic_root_candidate_failure_fails_without_modifying_input(tmp_path, matrix_fixture):
    path, _ = _valid_matrix(tmp_path, matrix_fixture)
    document = json.loads(path.read_bytes())
    document["root_task_ids"][0] = "H3-Z99"
    raw = _seal(document)
    path.write_bytes(raw)
    result = _run(path, matrix_fixture["repo"])
    _failure_code(result, "SCHEMA_INVALID")
    assert path.read_bytes() == raw


def test_pair_and_adjudication_failure_fails_without_modifying_input(tmp_path, matrix_fixture):
    path, _ = _valid_matrix(tmp_path, matrix_fixture)
    document = json.loads(path.read_bytes())
    document["pairwise"][0]["adjudication_id"] = "missing-adjudication"
    raw = _seal(document)
    path.write_bytes(raw)
    result = _run(path, matrix_fixture["repo"])
    _failure_code(result, "ADJUDICATION_REFERENCE_INVALID")
    assert path.read_bytes() == raw


def test_invalid_digest_fails_without_modifying_input(tmp_path, matrix_fixture):
    path, _ = _valid_matrix(tmp_path, matrix_fixture)
    document = json.loads(path.read_bytes())
    document["matrix_digest"] = "0" * 64
    raw = json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    path.write_bytes(raw)
    result = _run(path, matrix_fixture["repo"])
    _failure_code(result, "MATRIX_DIGEST_MISMATCH")
    assert path.read_bytes() == raw


def test_candidate_commit_mismatch_fails_without_modifying_input(tmp_path, matrix_fixture):
    path, _ = _valid_matrix(tmp_path, matrix_fixture)
    document = json.loads(path.read_bytes())
    document["candidates"][0]["candidate_sha"] = matrix_fixture["base_sha"]
    raw = _seal(document)
    path.write_bytes(raw)
    result = _run(path, matrix_fixture["repo"])
    _failure_code(result, "CANDIDATE_IDENTITY_INVALID")
    assert path.read_bytes() == raw


@pytest.mark.parametrize(
    "suffix",
    [b" ", b"\n"],
    ids=["trailing-space", "trailing-newline"],
)
def test_noncanonical_bytes_fail_without_modifying_input(tmp_path, matrix_fixture, suffix):
    path, canonical = _valid_matrix(tmp_path, matrix_fixture)
    raw = canonical + suffix
    path.write_bytes(raw)
    result = _run(path, matrix_fixture["repo"])
    _failure_code(result, "NONCANONICAL_BYTES")
    assert path.read_bytes() == raw


def test_immutable_evidence_mismatch_fails_without_modifying_input(tmp_path, matrix_fixture):
    path, _ = _valid_matrix(tmp_path, matrix_fixture)
    document = json.loads(path.read_bytes())
    ref = document["candidates"][0]["evidence_refs"][0]
    ref["sha256"] = "0" * 64
    raw = _seal(document)
    path.write_bytes(raw)
    result = _run(path, matrix_fixture["repo"])
    _failure_code(result, "EVIDENCE_INVALID")
    assert path.read_bytes() == raw


def test_verifier_input_remains_byte_identical_after_success_and_failure(tmp_path, matrix_fixture):
    path, original = _valid_matrix(tmp_path, matrix_fixture)
    result = _run(path, matrix_fixture["repo"])
    assert result.returncode == 0
    assert path.read_bytes() == original

    bad = tmp_path / "bad.json"
    invalid = b"not json"
    bad.write_bytes(invalid)
    failed = _run(bad, matrix_fixture["repo"])
    assert failed.returncode == 2
    assert bad.read_bytes() == invalid
