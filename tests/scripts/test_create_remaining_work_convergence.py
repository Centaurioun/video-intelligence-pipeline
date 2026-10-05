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
    selections = []
    for i, row in enumerate(candidates):
        task_id = row["task_id"]
        generation = row["candidate_generation"]
        refs = matrix_fixture["task_refs"][task_id]
        contract_ref = _committed_ref(repo, f"writer-input/contracts/{task_id}.json", {"task_id": task_id, "contracts": row["consumed_contracts"]})
        produced_ref = _committed_ref(repo, f"writer-input/produced/{task_id}.json", {"task_id": task_id, "contracts": []})
        handoff = {
            "schema_version": "g01-root-candidate-handoff.v1", "artifact_kind": "G01_ROOT_CANDIDATE_HANDOFF",
            "task_id": task_id, "generation_id": generation, "generation_ordinal": 1, "candidate_sha": row["candidate_sha"],
            "tree_sha": row["tree_sha"], "base_sha": row["base_sha"], "changed_paths": row["changed_paths"],
            "owner": row["owner"], "allowed_mechanical_action": "NONE", "created_by": "synthetic-test", "created_at": "2026-10-05T00:00:00Z",
            "disposition_ref": refs["receipt"], "prior_ledger_head_sha": None, "prior_publication_checkpoint_ref": refs["stale"],
            "consumed_contracts": row["consumed_contracts"], "produced_contracts": row["produced_contracts"],
            "contract_snapshot_refs": {"consumed": {"contracts": row["consumed_contracts"], "snapshot_ref": contract_ref}, "produced": {"contracts": [], "snapshot_ref": produced_ref}},
            "feature_review": {"status": row["feature_review"]["status"], "candidate_sha": row["candidate_sha"], "tree_sha": row["tree_sha"], "generation_id": generation, "ref": row["feature_review"]["ref"], "sha256": row["feature_review"]["sha256"]},
            "stale_base": {"target_identity": "synthetic-target", "status": row["stale_base"]["status"], "compared_integration_head_sha": row["compared_integration_head_sha"], "comparison_procedure": "EXACT_SHA_EQUALITY", "evidence_ref": row["stale_base"]["evidence_ref"]},
            "problems": row["problems"], "deltas": row["deltas"], "problem_delta_inventory_ref": refs["receipt"],
            "evidence_refs": sorted([refs["receipt"], refs["review"], refs["stale"]], key=lambda ref: (ref["locator"]["object_id"], ref["locator"]["path"], ref["source_identity"], ref["source_revision"], ref["sha256"])),
            "terminal_receipt_refs": [refs["receipt"]],
            "supersedes": None, "history": {"prior_generation_id": None, "prior_handoff_ref": None, "supersession_reason": None},
        }
        handoff_ref = _committed_ref(repo, f"writer-input/handoffs/{task_id}.json", handoff)
        checkpoint_ref = _committed_ref(repo, f"writer-input/checkpoints/{task_id}.json", {"task_id": task_id, "generation_id": generation, "root_ledger_head_sha": handoff_ref["source_revision"], "handoff_digest": handoff_ref["sha256"]})
        selections.append({"task_id": task_id, "generation_id": generation, "generation_ordinal": 1, "handoff_ref": handoff_ref, "root_ledger_head_sha": handoff_ref["source_revision"], "controller_checkpoint_ref": checkpoint_ref, "artifact_revision": handoff_ref["source_revision"]})
    selection_manifest = {"schema_version": "g01-root-selection-manifest.v1", "artifact_kind": "G01_ROOT_SELECTION_MANIFEST", "created_by": "synthetic-test", "created_at": "2026-10-05T00:00:00Z", "repository_revision": matrix_fixture["base_sha"], "selections": selections}
    selection_manifest_ref = _committed_ref(repo, "writer-input/selection-manifest.json", selection_manifest)
    return {
        "selection_manifest_ref": selection_manifest_ref,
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
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "SELECTION_MANIFEST_INVALID")
    assert not output.parent.exists()


def test_duplicate_root_is_refused_before_output_creation(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    rows = list(matrix_fixture["document"]["candidates"])
    rows[-1] = {**rows[-1], "task_id": rows[0]["task_id"]}
    inputs = _inputs(matrix_fixture, candidates=rows)
    output = tmp_path / "not-created" / "matrix.json"
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "SELECTION_MANIFEST_INVALID")
    assert not output.parent.exists()


def test_branch_name_without_immutable_candidate_is_refused(tmp_path, matrix_fixture):
    write_matrix = _writer_module().write_matrix
    inputs = _inputs(matrix_fixture)
    inputs["selection_manifest_ref"] = "refs/heads/H3-A07"
    output = tmp_path / "not-created" / "matrix.json"
    _assert_code(lambda: write_matrix(output_path=output, **inputs), "WRITER_INPUT_INVALID")
    assert not output.parent.exists()


def test_writer_manifest_has_no_independent_candidate_record_source(tmp_path, matrix_fixture):
    """A candidate_records list beside selection evidence must not override selection."""
    writer = _writer_module()
    manifest = {
        "schema_version": "g01-root-selection-manifest.v1",
        "artifact_kind": "G01_ROOT_SELECTION_MANIFEST",
        "created_by": "synthetic-test",
        "created_at": "2026-10-05T00:00:00Z",
        "repository_revision": matrix_fixture["base_sha"],
        "selections": [],
        "candidate_records": [{"task_id": "H3-A07"}],
    }
    path = "writer-input/selection-with-substitute-candidates.json"
    ref = _committed_ref(matrix_fixture["repo"], path, manifest)
    with pytest.raises(writer.ConvergenceMatrixError) as caught:
        writer._validate_selection_manifest(matrix_fixture["repo"], manifest, ref)
    assert caught.value.code == "SELECTION_MANIFEST_INVALID"


def test_selected_handoff_rejects_fields_outside_frozen_contract():
    writer = _writer_module()
    from test_g01_root_candidate_handoff import valid_handoff
    from scripts import g01_root_candidate_handoff as handoff_core

    handoff = valid_handoff()
    handoff["unrecognized_latest_hint"] = "generation-99"
    raw = handoff_core.canonical_json_bytes(handoff)
    with pytest.raises(writer.ConvergenceMatrixError) as caught:
        writer._validate_handoff_document(handoff, raw, "H3-A07 selected handoff")
    assert caught.value.code == "SELECTION_HANDOFF_INVALID"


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
