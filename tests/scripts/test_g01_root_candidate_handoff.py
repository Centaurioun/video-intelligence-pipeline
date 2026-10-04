from __future__ import annotations

import copy
import hashlib
import importlib
import json
import subprocess
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
HANDOFF_SCHEMA = json.loads((ROOT / "schemas/orchestration/g01-root-candidate-handoff.v1.schema.json").read_text())
ROOT_TASKS = ("H3-A07", "H3-B05", "H3-C05", "H3-D05", "H3-E05", "H3-F03")


def _core():
    try:
        return importlib.import_module("scripts.g01_root_candidate_handoff")
    except ModuleNotFoundError as exc:
        if exc.name in {"scripts.g01_root_candidate_handoff", "scripts"}:
            pytest.fail("behavioral RED: G01 handoff validator/core is not implemented")
        raise


def evidence_ref(label: str = "evidence", *, blob: str = "a" * 40, revision: str = "b" * 40, digest: str = "c" * 64):
    return {
        "locator": {"type": "GIT_BLOB", "object_id": blob, "path": f"evidence/{label}.json"},
        "source_identity": "synthetic-repository",
        "source_revision": revision,
        "sha256": digest,
    }


def valid_handoff() -> dict:
    task = "H3-A07"
    generation = f"g01-root-generation/{task}/00000001"
    ref = evidence_ref
    return {
        "schema_version": "g01-root-candidate-handoff.v1",
        "artifact_kind": "G01_ROOT_CANDIDATE_HANDOFF",
        "generation_id": generation,
        "generation_ordinal": 1,
        "task_id": task,
        "candidate_sha": "1" * 40,
        "tree_sha": "2" * 40,
        "base_sha": "3" * 40,
        "changed_paths": ["src/example.py"],
        "owner": "synthetic-owner",
        "allowed_mechanical_action": "NONE",
        "created_by": "synthetic-controller",
        "created_at": "2026-10-04T10:00:00Z",
        "disposition_ref": ref("disposition"),
        "prior_ledger_head_sha": None,
        "prior_publication_checkpoint_ref": ref("empty-checkpoint"),
        "stale_base": {"target_identity": "approved-target", "status": "CURRENT", "compared_integration_head_sha": "3" * 40, "comparison_procedure": "EXACT_SHA_EQUALITY", "evidence_ref": ref("stale-base")},
        "feature_review": {"status": "NOT_OBSERVED", "candidate_sha": "1" * 40, "tree_sha": "2" * 40, "generation_id": generation, "ref": ref("feature-review"), "sha256": "e" * 64},
        "consumed_contracts": [{"contract_id": "contract-launch", "fingerprint": "f" * 40}],
        "produced_contracts": [],
        "contract_snapshot_refs": {"consumed": {"contracts": [{"contract_id": "contract-launch", "fingerprint": "f" * 40}], "snapshot_ref": ref("consumed-snapshot")}, "produced": {"contracts": [], "snapshot_ref": ref("produced-empty-snapshot")}},
        "problems": [], "deltas": [], "problem_delta_inventory_ref": ref("problem-delta-inventory"),
        "terminal_receipt_refs": [ref("terminal-receipt")], "evidence_refs": [ref("candidate-identity"), ref("supporting-evidence")],
        "supersedes": None,
        "history": {"prior_generation_id": None, "prior_handoff_ref": None, "supersession_reason": None},
    }


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True, capture_output=True).stdout.strip()


def put_json(repo: Path, path: str, value: dict, *, identity: str = "synthetic-repository") -> tuple[dict, bytes]:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    raw = _core().canonical_json_bytes(value)
    target.write_bytes(raw)
    git(repo, "add", path)
    git(repo, "commit", "-qm", f"evidence {path}")
    revision = git(repo, "rev-parse", "HEAD")
    blob = git(repo, "rev-parse", f"{revision}:{path}")
    return ({"locator": {"type": "GIT_BLOB", "object_id": blob, "path": path}, "source_identity": identity, "source_revision": revision, "sha256": hashlib.sha256(raw).hexdigest()}, raw)


_HISTORY_CONTEXT = {}


def two_generation_history(tmp_path: Path):
    repo = tmp_path / "root-ledger"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Synthetic Test")
    git(repo, "config", "user.email", "synthetic@example.invalid")
    git(repo, "config", "commit.gpgsign", "false")
    (repo / "src").mkdir()
    (repo / "src/example.py").write_text("base\n")
    git(repo, "add", "src/example.py")
    git(repo, "commit", "-qm", "base")
    (repo / "src/example.py").write_text("candidate one\n")
    git(repo, "commit", "-qam", "candidate one")
    second, second_record, checkpoints, repositories, repo, first_record = fully_resolvable_successor(repo)
    records = [first_record, second_record]
    _HISTORY_CONTEXT[id(records)] = (repositories, repo, checkpoints[-1]["ref"])
    return records, checkpoints


def history_context(records):
    return {"repositories": _HISTORY_CONTEXT[id(records)][0], "candidate_repository": _HISTORY_CONTEXT[id(records)][1], "pinned_checkpoint_ref": _HISTORY_CONTEXT[id(records)][2]}


def fully_resolvable_genesis(repo: Path):
    core = _core()
    candidate, base = git(repo, "rev-list", "--parents", "-n", "1", "HEAD").split()
    tree = git(repo, "rev-parse", f"{candidate}^{{tree}}")
    task = "H3-A07"
    generation = f"g01-root-generation/{task}/00000001"
    controller = repo.parent / f"{repo.name}-controller"
    controller.mkdir()
    git(controller, "init", "-q")
    git(controller, "config", "user.name", "Synthetic Controller")
    git(controller, "config", "user.email", "controller@example.invalid")
    git(controller, "config", "commit.gpgsign", "false")
    (controller / "controller.txt").write_text("controller base\n")
    git(controller, "add", "controller.txt")
    git(controller, "commit", "-qm", "controller base")
    empty_checkpoint = core.empty_checkpoint(task)
    cp0_ref, _ = put_json(controller, "evidence/checkpoint-empty.json", empty_checkpoint, identity=str(controller.resolve()))
    stale_doc = {"task_id": task, "generation_id": generation, "target_identity": "approved-target", "base_sha": base, "compared_integration_head_sha": base, "comparison_procedure": "EXACT_SHA_EQUALITY", "status": "CURRENT"}
    stale_ref, _ = put_json(repo, "evidence/stale-base.json", stale_doc)
    review_doc = {"task_id": task, "generation_id": generation, "candidate_sha": candidate, "tree_sha": tree, "status": "NOT_OBSERVED"}
    review_ref, _ = put_json(repo, "evidence/feature-review.json", review_doc)
    consumed = [{"contract_id": "contract-launch", "fingerprint": "f" * 40}]
    consumed_ref, _ = put_json(repo, "evidence/contracts-consumed.json", {"task_id": task, "generation_id": generation, "contracts": consumed})
    produced_ref, _ = put_json(repo, "evidence/contracts-produced-empty.json", {"task_id": task, "generation_id": generation, "contracts": []})
    inventory_ref, _ = put_json(repo, "evidence/problem-delta-inventory.json", {"task_id": task, "generation_id": generation, "problems": [], "deltas": []})
    disposition_ref, _ = put_json(repo, "evidence/disposition.json", {"action": "NONE"})
    receipt_ref, _ = put_json(repo, "evidence/terminal-receipt.json", {"receipt": "synthetic"})
    candidate_ref, _ = put_json(repo, "evidence/candidate-identity.json", {"candidate_sha": candidate, "tree_sha": tree})
    supporting_ref, _ = put_json(repo, "evidence/supporting.json", {"evidence": "synthetic"})
    doc = valid_handoff()
    doc.update(candidate_sha=candidate, tree_sha=tree, base_sha=base, changed_paths=["src/example.py"], disposition_ref=disposition_ref, prior_publication_checkpoint_ref=cp0_ref)
    doc["stale_base"] = {"target_identity": "approved-target", "status": "CURRENT", "compared_integration_head_sha": base, "comparison_procedure": "EXACT_SHA_EQUALITY", "evidence_ref": stale_ref}
    doc["feature_review"] = {"status": "NOT_OBSERVED", "candidate_sha": candidate, "tree_sha": tree, "generation_id": generation, "ref": review_ref, "sha256": review_ref["sha256"]}
    doc["contract_snapshot_refs"] = {"consumed": {"contracts": consumed, "snapshot_ref": consumed_ref}, "produced": {"contracts": [], "snapshot_ref": produced_ref}}
    doc["problem_delta_inventory_ref"] = inventory_ref
    doc["terminal_receipt_refs"] = [receipt_ref]
    doc["evidence_refs"] = sorted([candidate_ref, supporting_ref], key=lambda ref: (ref["locator"]["object_id"], ref["locator"]["path"], ref["source_identity"], ref["source_revision"], ref["sha256"]))
    handoff_bytes = core.canonical_json_bytes(doc)
    git(repo, "reset", "--hard", candidate)
    publication = core.commit_handoff_artifact(
        repo, f"{generation}/handoff.json", handoff_bytes,
        expected_candidate_sha=candidate, expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"),
    )
    accepted_head = publication["handoff_commit_sha"]
    handoff_ref = {"locator": {"type": "GIT_BLOB", "object_id": publication["handoff_blob_sha"], "path": f"{generation}/handoff.json"}, "source_identity": "synthetic-repository", "source_revision": accepted_head, "sha256": hashlib.sha256(handoff_bytes).hexdigest()}
    checkpoint1 = {"task_id": task, "generation_id": generation, "candidate_sha": candidate, "tree_sha": tree, "handoff_commit_sha": accepted_head, "root_ledger_head_sha": accepted_head, "prior_checkpoint_identity": core.canonical_json_digest(cp0_ref), "prior_history_head_sha": None, "handoff_digest": hashlib.sha256(handoff_bytes).hexdigest()}
    cp1_ref, _ = put_json(controller, "evidence/checkpoint-accepted-1.json", checkpoint1, identity=str(controller.resolve()))
    record = {"handoff": doc, "bytes": handoff_bytes, "ledger_head_sha": accepted_head, "handoff_ref": handoff_ref}
    checkpoints = [{"checkpoint": empty_checkpoint, "ref": cp0_ref}, {"checkpoint": checkpoint1, "ref": cp1_ref}]
    return doc, record, checkpoints, {"synthetic-repository": repo, str(controller.resolve()): controller}


@pytest.fixture
def synthetic_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Synthetic Test")
    git(repo, "config", "user.email", "synthetic@example.invalid")
    git(repo, "config", "commit.gpgsign", "false")
    (repo / "src").mkdir()
    (repo / "src/example.py").write_text("before\n")
    git(repo, "add", "src/example.py")
    git(repo, "commit", "-qm", "base")
    (repo / "src/example.py").write_text("after\n")
    git(repo, "commit", "-qam", "candidate")
    return repo


def test_canonical_json_round_trip_and_digest_are_stable():
    core = _core()
    value = {"z": [3, {"b": True, "a": "é"}], "a": 1}
    raw = core.canonical_json_bytes(value)
    assert raw == b'{"a":1,"z":[3,{"a":"\xc3\xa9","b":true}]}'
    assert core.parse_canonical_json(raw) == value
    assert core.canonical_json_bytes(core.parse_canonical_json(raw)) == raw
    assert core.canonical_json_digest(value) == hashlib.sha256(raw).hexdigest()
    for invalid in ({"nan": float("nan")}, {"infinity": float("inf")}, {1: "non-string key"}, {"set": {1, 2}}):
        with pytest.raises(ValueError):
            core.canonical_json_bytes(invalid)


@pytest.mark.parametrize("raw", [b'{"b":2,"a":1}', b'{ "a":1}', b'{"a":1}\n', b'{"x":NaN}', b'{"x":Infinity}', b'{"a":1,"a":2}'])
def test_noncanonical_or_non_json_source_bytes_are_rejected(raw: bytes):
    with pytest.raises(ValueError):
        _core().parse_canonical_json(raw)


@pytest.mark.parametrize(("task", "generation", "ordinal"), [("H3-A07", "g01-root-generation/H3-B05/00000001", 1), ("H3-A07", "g01-root-generation/H3-A07/00000001", 0), ("H3-A07", "g01-root-generation/H3-A07/-000001", -1), ("H3-A07", "g01-root-generation/H3-A07/00000001", True), ("H3-A07", "g01-root-generation/H3-A07/00000002", 1)])
def test_generation_task_ordinal_binding_rejects_invalid_values(task: str, generation: str, ordinal):
    doc = valid_handoff()
    doc.update(task_id=task, generation_id=generation, generation_ordinal=ordinal)
    with pytest.raises((ValueError, TypeError)):
        _core().validate_generation_identity(doc)


def test_only_frozen_root_set_is_accepted():
    doc = valid_handoff()
    doc["task_id"] = "H3-X99"
    with pytest.raises(ValueError):
        _core().validate_generation_identity(doc)


def test_feature_review_must_bind_exact_candidate_tree_and_generation():
    doc = valid_handoff()
    doc["feature_review"]["generation_id"] = "g01-root-generation/H3-A07/00000002"
    with pytest.raises(ValueError):
        _core().validate_handoff_semantics(doc)


def test_stale_base_is_current_only_for_exact_sha_equality():
    core = _core()
    doc = valid_handoff()
    core.validate_stale_base(doc)
    for relation in ("ancestor", "descendant", "divergent", "unrelated"):
        changed = copy.deepcopy(doc)
        changed["stale_base"]["compared_integration_head_sha"] = "4" * 40
        changed["stale_base"]["status"] = "CURRENT"
        with pytest.raises(ValueError):
            core.validate_stale_base(changed)
        changed["stale_base"]["status"] = "STALE"
        assert core.validate_stale_base(changed) == "STALE"


def test_stale_base_ancestor_descendant_divergent_and_unrelated_are_all_stale(synthetic_repo: Path):
    base = git(synthetic_repo, "rev-parse", "HEAD")
    git(synthetic_repo, "switch", "-c", "divergent")
    (synthetic_repo / "divergent.txt").write_text("divergent\n")
    git(synthetic_repo, "add", "divergent.txt")
    git(synthetic_repo, "commit", "-qm", "divergent")
    divergent = git(synthetic_repo, "rev-parse", "HEAD")
    git(synthetic_repo, "switch", "-q", "-")
    (synthetic_repo / "src/example.py").write_text("descendant\n")
    git(synthetic_repo, "commit", "-qam", "descendant")
    descendant = git(synthetic_repo, "rev-parse", "HEAD")
    git(synthetic_repo, "switch", "--orphan", "unrelated-stale-test", "-q")
    (synthetic_repo / "unrelated.txt").write_text("unrelated\n")
    git(synthetic_repo, "add", "unrelated.txt")
    git(synthetic_repo, "commit", "-qm", "unrelated")
    unrelated = git(synthetic_repo, "rev-parse", "HEAD")
    doc = valid_handoff()
    doc["base_sha"] = descendant
    for head in (base, descendant, divergent, unrelated):
        doc["stale_base"]["compared_integration_head_sha"] = head
        doc["stale_base"]["status"] = "CURRENT" if head == descendant else "STALE"
        assert _core().validate_stale_base(doc) == doc["stale_base"]["status"]


def test_contract_snapshots_are_sorted_unique_and_exactly_equal():
    core = _core()
    doc = valid_handoff()
    core.validate_contract_snapshots(doc)
    doc["contract_snapshot_refs"]["consumed"]["contracts"].append({"contract_id": "contract-launch", "fingerprint": "0" * 40})
    with pytest.raises(ValueError):
        core.validate_contract_snapshots(doc)


def test_candidate_commit_tree_and_changed_paths_are_verified(synthetic_repo: Path):
    core = _core()
    candidate, base = git(synthetic_repo, "rev-list", "--parents", "-n", "1", "HEAD").split()
    tree = git(synthetic_repo, "rev-parse", f"{candidate}^{{tree}}")
    doc = valid_handoff()
    doc.update(candidate_sha=candidate, tree_sha=tree, base_sha=base, changed_paths=["src/example.py"])
    assert core.verify_candidate_identity(doc, synthetic_repo) == ["src/example.py"]
    for invalid in ("0" * 40, "main"):
        bad = copy.deepcopy(doc)
        bad["candidate_sha"] = invalid
        with pytest.raises(ValueError):
            core.verify_candidate_identity(bad, synthetic_repo)
    bad = copy.deepcopy(doc)
    bad["tree_sha"] = "0" * 40
    with pytest.raises(ValueError):
        core.verify_candidate_identity(bad, synthetic_repo)
    for paths in (["missing.py", "src/example.py"], ["src/example.py", "src/example.py"], ["z.py", "a.py"]):
        bad = copy.deepcopy(doc)
        bad["changed_paths"] = paths
        with pytest.raises(ValueError):
            core.verify_candidate_identity(bad, synthetic_repo)


def test_unresolvable_immutable_evidence_ref_fails_closed(tmp_path: Path):
    with pytest.raises(ValueError):
        _core().resolve_evidence_ref(evidence_ref(), {"synthetic-repository": tmp_path})


def test_immutable_git_blob_ref_resolves_exact_bytes_and_digest(synthetic_repo: Path):
    ref, raw = put_json(synthetic_repo, "evidence/source.json", {"value": "immutable"})
    assert _core().resolve_evidence_ref(ref, {"synthetic-repository": synthetic_repo}) == raw
    bad = copy.deepcopy(ref)
    bad["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        _core().resolve_evidence_ref(bad, {"synthetic-repository": synthetic_repo})
    bad = copy.deepcopy(ref)
    bad["source_revision"] = "main"
    with pytest.raises(ValueError):
        _core().resolve_evidence_ref(bad, {"synthetic-repository": synthetic_repo})
    bad = copy.deepcopy(ref)
    bad["locator"]["path"] = "src/example.py"
    with pytest.raises(ValueError):
        _core().resolve_evidence_ref(bad, {"synthetic-repository": synthetic_repo})


def test_full_validator_checks_canonical_handoff_and_explicit_empty_snapshots(synthetic_repo: Path):
    core = _core()
    doc, record, checkpoints, repositories = fully_resolvable_genesis(synthetic_repo)
    core.validate_handoff(doc, record["bytes"], repositories, history=[record], checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"], candidate_repository=synthetic_repo)
    assert doc["problems"] == [] and doc["deltas"] == []
    assert doc["contract_snapshot_refs"]["produced"]["contracts"] == []


def test_full_validator_rejects_evidence_and_snapshot_substitution(synthetic_repo: Path):
    core = _core()
    doc, record, checkpoints, repositories = fully_resolvable_genesis(synthetic_repo)
    bad_bytes = record["bytes"] + b"\n"
    with pytest.raises(ValueError):
        core.validate_handoff(doc, bad_bytes, repositories, history=[record], checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"], candidate_repository=synthetic_repo)
    for field in ("stale_base", "feature_review", "problem_delta_inventory_ref"):
        changed = copy.deepcopy(doc)
        if field == "stale_base":
            changed[field]["target_identity"] = "substituted-target"
        elif field == "feature_review":
            changed[field]["sha256"] = "9" * 64
        else:
            changed[field]["sha256"] = "8" * 64
        raw = core.canonical_json_bytes(changed)
        with pytest.raises(ValueError):
            core.validate_handoff(changed, raw, repositories, history=[{**record, "handoff": changed, "bytes": raw}], checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"], candidate_repository=synthetic_repo)
    changed = copy.deepcopy(doc)
    changed["contract_snapshot_refs"]["produced"]["snapshot_ref"]["sha256"] = "a" * 64
    raw = core.canonical_json_bytes(changed)
    with pytest.raises(ValueError):
        core.validate_handoff(changed, raw, repositories, history=[{**record, "handoff": changed, "bytes": raw}], checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"], candidate_repository=synthetic_repo)
    changed = copy.deepcopy(doc)
    changed["stale_base"]["compared_integration_head_sha"] = "4" * 40
    changed["stale_base"]["status"] = "STALE"
    raw = core.canonical_json_bytes(changed)
    with pytest.raises(ValueError):
        core.validate_handoff(changed, raw, repositories, history=[{**record, "handoff": changed, "bytes": raw}], checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"], candidate_repository=synthetic_repo)


def test_full_problem_delta_inventory_binds_exact_bytes_scope_and_explicit_empty_state(synthetic_repo: Path):
    core = _core()
    doc, record, checkpoints, repositories = fully_resolvable_genesis(synthetic_repo)
    task, generation = doc["task_id"], doc["generation_id"]
    problem = {"task_id": task, "generation_id": generation, "problem_id": "P-2026-001", "detail": "synthetic"}
    problem_ref, problem_bytes = put_json(synthetic_repo, "evidence/problem.json", problem)
    delta = {"task_id": task, "generation_id": generation, "delta_id": "D-2026-001", "detail": "synthetic"}
    delta_ref, delta_bytes = put_json(synthetic_repo, "evidence/delta.json", delta)
    doc["problems"] = [{"problem_id": problem["problem_id"], "ref": problem_ref, "sha256": hashlib.sha256(problem_bytes).hexdigest()}]
    doc["deltas"] = [{"delta_id": delta["delta_id"], "ref": delta_ref, "sha256": hashlib.sha256(delta_bytes).hexdigest()}]
    inventory_ref, _ = put_json(synthetic_repo, "evidence/problem-delta-inventory-full.json", {"task_id": task, "generation_id": generation, "problems": [{"problem_id": problem["problem_id"], "sha256": hashlib.sha256(problem_bytes).hexdigest()}], "deltas": [{"delta_id": delta["delta_id"], "sha256": hashlib.sha256(delta_bytes).hexdigest()}]})
    doc["problem_delta_inventory_ref"] = inventory_ref
    raw = core.canonical_json_bytes(doc)
    git(synthetic_repo, "reset", "--hard", doc["candidate_sha"])
    publication = core.commit_handoff_artifact(synthetic_repo, f"{generation}/handoff.json", raw, expected_candidate_sha=doc["candidate_sha"], expected_candidate_branch=git(synthetic_repo, "symbolic-ref", "HEAD"))
    ledger_head = publication["handoff_commit_sha"]
    handoff_ref = {"locator": {"type": "GIT_BLOB", "object_id": publication["handoff_blob_sha"], "path": f"{generation}/handoff.json"}, "source_identity": "synthetic-repository", "source_revision": ledger_head, "sha256": hashlib.sha256(raw).hexdigest()}
    controller = repositories[checkpoints[0]["ref"]["source_identity"]]
    checkpoint = {"task_id": task, "generation_id": generation, "candidate_sha": doc["candidate_sha"], "tree_sha": doc["tree_sha"], "handoff_commit_sha": ledger_head, "root_ledger_head_sha": ledger_head, "prior_checkpoint_identity": core.canonical_json_digest(checkpoints[0]["ref"]), "prior_history_head_sha": None, "handoff_digest": hashlib.sha256(raw).hexdigest()}
    checkpoint_ref, _ = put_json(controller, "evidence/checkpoint-accepted-full-inventory.json", checkpoint, identity=str(controller.resolve()))
    record = {"handoff": doc, "bytes": raw, "ledger_head_sha": ledger_head, "handoff_ref": handoff_ref}
    checkpoints = [checkpoints[0], {"checkpoint": checkpoint, "ref": checkpoint_ref}]
    core.validate_handoff(doc, raw, repositories, history=[record], checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"], candidate_repository=synthetic_repo)

    substituted = copy.deepcopy(doc)
    alternate_problem = {**problem, "detail": "changed exact bytes, stable ID reused"}
    alternate_ref, _ = put_json(synthetic_repo, "evidence/problem-alternate.json", alternate_problem)
    substituted["problems"][0]["ref"] = alternate_ref
    subraw = core.canonical_json_bytes(substituted)
    with pytest.raises(ValueError):
        core.validate_handoff(substituted, subraw, repositories, history=[{**record, "handoff": substituted, "bytes": subraw}], checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"], candidate_repository=synthetic_repo)

    substituted_delta = copy.deepcopy(doc)
    alternate_delta = {**delta, "detail": "changed exact bytes, stable ID reused"}
    alternate_delta_ref, _ = put_json(synthetic_repo, "evidence/delta-alternate.json", alternate_delta)
    substituted_delta["deltas"][0]["ref"] = alternate_delta_ref
    subraw = core.canonical_json_bytes(substituted_delta)
    with pytest.raises(ValueError):
        core.validate_handoff(substituted_delta, subraw, repositories, history=[{**record, "handoff": substituted_delta, "bytes": subraw}], checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"], candidate_repository=synthetic_repo)

    wrong_scope = copy.deepcopy(doc)
    wrong_delta = {**delta, "task_id": "H3-B05"}
    wrong_delta_ref, wrong_delta_bytes = put_json(synthetic_repo, "evidence/delta-wrong-root.json", wrong_delta)
    wrong_scope["deltas"][0] = {"delta_id": delta["delta_id"], "ref": wrong_delta_ref, "sha256": hashlib.sha256(wrong_delta_bytes).hexdigest()}
    wrong_inv, _ = put_json(synthetic_repo, "evidence/inventory-wrong-root-delta.json", {"task_id": task, "generation_id": generation, "problems": [{"problem_id": problem["problem_id"], "sha256": hashlib.sha256(problem_bytes).hexdigest()}], "deltas": [{"delta_id": delta["delta_id"], "sha256": hashlib.sha256(wrong_delta_bytes).hexdigest()}]})
    wrong_scope["problem_delta_inventory_ref"] = wrong_inv
    wrong_raw = core.canonical_json_bytes(wrong_scope)
    with pytest.raises(ValueError):
        core.validate_handoff(wrong_scope, wrong_raw, repositories, history=[{**record, "handoff": wrong_scope, "bytes": wrong_raw}], checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"], candidate_repository=synthetic_repo)
def test_candidate_sha_tree_and_changed_paths_reject_all_substitutions(synthetic_repo: Path):
    core = _core()
    candidate, base = git(synthetic_repo, "rev-list", "--parents", "-n", "1", "HEAD").split()
    tree = git(synthetic_repo, "rev-parse", f"{candidate}^{{tree}}")
    doc = valid_handoff()
    doc.update(candidate_sha=candidate, tree_sha=tree, base_sha=base, changed_paths=["src/example.py"])
    core.verify_candidate_identity(doc, synthetic_repo)
    for paths in (["missing.py", "src/example.py"], ["src/example.py", "src/example.py"], ["z.py", "a.py"]):
        bad = copy.deepcopy(doc)
        bad["changed_paths"] = paths
        with pytest.raises(ValueError):
            core.verify_candidate_identity(bad, synthetic_repo)


def test_candidate_must_descend_from_declared_base(synthetic_repo: Path):
    core = _core()
    candidate, base = git(synthetic_repo, "rev-list", "--parents", "-n", "1", "HEAD").split()
    git(synthetic_repo, "switch", "--orphan", "unrelated-base-candidate", "-q")
    (synthetic_repo / "unrelated.py").write_text("unrelated\n")
    git(synthetic_repo, "add", "unrelated.py")
    git(synthetic_repo, "commit", "-qm", "unrelated candidate")
    unrelated = git(synthetic_repo, "rev-parse", "HEAD")
    tree = git(synthetic_repo, "rev-parse", f"{unrelated}^{{tree}}")
    changed = git(synthetic_repo, "diff", "--name-only", "--no-renames", base, unrelated).splitlines()
    doc = valid_handoff()
    doc.update(base_sha=base, candidate_sha=unrelated, tree_sha=tree, changed_paths=changed)
    with pytest.raises(ValueError):
        core.verify_candidate_identity(doc, synthetic_repo)


def test_problem_delta_sort_unique_and_scope_checks():
    core = _core()
    doc = valid_handoff()
    doc["problems"] = [{"problem_id": "P-2", "ref": evidence_ref("p2"), "sha256": "2" * 64}, {"problem_id": "P-1", "ref": evidence_ref("p1"), "sha256": "1" * 64}]
    with pytest.raises(ValueError):
        core.validate_handoff_semantics(doc)
    doc["problems"] = [doc["problems"][1], {"problem_id": "P-1", "ref": evidence_ref("alternate-p1"), "sha256": "3" * 64}]
    with pytest.raises(ValueError):
        core.validate_handoff_semantics(doc)
    doc["problems"] = []
    doc["deltas"] = [{"delta_id": "D-2", "ref": evidence_ref("wrong-root-delta"), "sha256": "1" * 64}, {"delta_id": "D-1", "ref": evidence_ref("later-delta"), "sha256": "2" * 64}]
    with pytest.raises(ValueError):
        core.validate_handoff_semantics(doc)


def test_full_two_generation_history_and_checkpoint_chain_are_valid(tmp_path: Path):
    core = _core()
    records, checkpoints = two_generation_history(tmp_path)
    core.validate_history("H3-A07", records, accepted_checkpoint=checkpoints[-1]["checkpoint"], checkpoint_chain=checkpoints, **history_context(records))


def test_history_requires_authenticated_git_ledger_and_checkpoint_sources(tmp_path: Path):
    core = _core()
    records, checkpoints = two_generation_history(tmp_path)
    with pytest.raises(ValueError):
        core.validate_history("H3-A07", records, accepted_checkpoint=checkpoints[-1]["checkpoint"], checkpoint_chain=checkpoints)


def test_idempotency_shortcut_validates_the_proposed_handoff_first(tmp_path: Path):
    core = _core()
    records, checkpoints = two_generation_history(tmp_path)
    accepted = checkpoints[-1]["checkpoint"]
    invalid = copy.deepcopy(records[-1]["handoff"])
    invalid["generation_ordinal"] = True
    with pytest.raises(ValueError):
        core.validate_next_generation(records, invalid, accepted, checkpoints, proposal_bytes=core.canonical_json_bytes(invalid), **history_context(records))


def test_prior_ledger_head_must_be_in_candidate_ancestry(synthetic_repo: Path):
    core = _core()
    candidate, base = git(synthetic_repo, "rev-list", "--parents", "-n", "1", "HEAD").split()
    tree = git(synthetic_repo, "rev-parse", f"{candidate}^{{tree}}")
    doc = valid_handoff()
    doc.update(candidate_sha=base, base_sha=candidate, tree_sha=tree, changed_paths=["src/example.py"])
    with pytest.raises(ValueError):
        core.verify_candidate_identity(doc, synthetic_repo)


@pytest.mark.parametrize("mutation", ["gap", "reuse", "fork", "wrong_predecessor", "wrong_prior_root", "wrong_root", "supersedes", "ledger_head", "checkpoint", "truncated", "substituted_bytes", "cycle"])
def test_full_history_rejects_gaps_forks_rollback_and_binding_substitution(mutation: str, tmp_path: Path):
    core = _core()
    records, checkpoints = two_generation_history(tmp_path)
    context = history_context(records)
    if mutation == "gap":
        records[1]["handoff"]["generation_id"] = "g01-root-generation/H3-A07/00000003"
        records[1]["handoff"]["generation_ordinal"] = 3
        records[1]["bytes"] = core.canonical_json_bytes(records[1]["handoff"])
    elif mutation == "reuse":
        records[1]["handoff"] = copy.deepcopy(records[0]["handoff"])
        records[1]["bytes"] = core.canonical_json_bytes(records[1]["handoff"])
    elif mutation == "fork":
        fork = copy.deepcopy(records[1])
        fork["handoff"]["generation_id"] = "g01-root-generation/H3-A07/00000003"
        fork["handoff"]["generation_ordinal"] = 3
        fork["handoff"]["feature_review"]["generation_id"] = fork["handoff"]["generation_id"]
        fork["handoff"]["prior_publication_checkpoint_ref"] = checkpoints[2]["ref"]
        fork["bytes"] = core.canonical_json_bytes(fork["handoff"])
        records.append(fork)
    elif mutation == "wrong_predecessor":
        records[1]["handoff"]["history"]["prior_generation_id"] = "g01-root-generation/H3-A07/00000009"
        records[1]["bytes"] = core.canonical_json_bytes(records[1]["handoff"])
    elif mutation == "wrong_prior_root":
        records[1]["handoff"]["history"]["prior_generation_id"] = "g01-root-generation/H3-B05/00000001"
        records[1]["bytes"] = core.canonical_json_bytes(records[1]["handoff"])
    elif mutation == "wrong_root":
        records[1]["handoff"]["task_id"] = "H3-B05"
        records[1]["handoff"]["generation_id"] = "g01-root-generation/H3-B05/00000002"
        records[1]["handoff"]["history"]["prior_generation_id"] = "g01-root-generation/H3-B05/00000001"
        records[1]["handoff"]["feature_review"]["generation_id"] = records[1]["handoff"]["generation_id"]
        records[1]["bytes"] = core.canonical_json_bytes(records[1]["handoff"])
    elif mutation == "supersedes":
        records[1]["handoff"]["supersedes"] = evidence_ref("other-predecessor")
        records[1]["bytes"] = core.canonical_json_bytes(records[1]["handoff"])
    elif mutation == "ledger_head":
        records[1]["handoff"]["prior_ledger_head_sha"] = "6" * 40
        records[1]["bytes"] = core.canonical_json_bytes(records[1]["handoff"])
    elif mutation == "checkpoint":
        records[1]["handoff"]["prior_publication_checkpoint_ref"] = evidence_ref("replacement-checkpoint")
        records[1]["bytes"] = core.canonical_json_bytes(records[1]["handoff"])
    elif mutation == "truncated":
        records = records[:1]
    elif mutation == "substituted_bytes":
        records[1]["bytes"] += b" "
    elif mutation == "cycle":
        records[1]["handoff"]["history"]["prior_generation_id"] = records[1]["handoff"]["generation_id"]
        records[1]["bytes"] = core.canonical_json_bytes(records[1]["handoff"])
    with pytest.raises(ValueError):
        core.validate_history("H3-A07", records, accepted_checkpoint=checkpoints[-1]["checkpoint"], checkpoint_chain=checkpoints, **context)


def test_contract_reorder_duplicate_snapshot_missing_and_extra_are_rejected():
    core = _core()
    doc = valid_handoff()
    two = [{"contract_id": "contract-a", "fingerprint": "1" * 40}, {"contract_id": "contract-b", "fingerprint": "2" * 40}]
    doc["consumed_contracts"] = two
    doc["contract_snapshot_refs"]["consumed"]["contracts"] = copy.deepcopy(two)
    core.validate_contract_snapshots(doc)
    for contracts in ([two[1], two[0]], [two[0], {"contract_id": "contract-a", "fingerprint": "3" * 40}], [two[0]], [*two, {"contract_id": "contract-c", "fingerprint": "4" * 40}]):
        bad = copy.deepcopy(doc)
        bad["contract_snapshot_refs"]["consumed"]["contracts"] = contracts
        with pytest.raises(ValueError):
            core.validate_contract_snapshots(bad)


def test_feature_review_tree_and_candidate_substitution_are_rejected():
    core = _core()
    for key, value in (("candidate_sha", "4" * 40), ("tree_sha", "5" * 40), ("generation_id", "g01-root-generation/H3-A07/00000002")):
        bad = valid_handoff()
        bad["feature_review"][key] = value
        with pytest.raises(ValueError):
            core.validate_handoff_semantics(bad)


def test_stale_base_status_rejects_non_equality_as_current_and_bad_procedure():
    core = _core()
    doc = valid_handoff()
    for altered in ("ancestor", "descendant", "divergent", "unrelated"):
        bad = copy.deepcopy(doc)
        bad["stale_base"]["compared_integration_head_sha"] = "4" * 40
        bad["stale_base"]["status"] = "CURRENT"
        with pytest.raises(ValueError):
            core.validate_stale_base(bad)
    bad = copy.deepcopy(doc)
    bad["stale_base"]["comparison_procedure"] = "ANCESTRY"
    with pytest.raises(ValueError):
        core.validate_stale_base(bad)


def test_exact_tuple_controls_idempotency_and_reclosure():
    core = _core()
    original = valid_handoff()
    assert core.idempotency_tuple(original) == core.idempotency_tuple(copy.deepcopy(original))
    for field, mutation in (("disposition_ref", evidence_ref("different")), ("feature_review", {**original["feature_review"], "ref": evidence_ref("different-review"), "sha256": "9" * 64}), ("stale_base", {**original["stale_base"], "evidence_ref": evidence_ref("different")}), ("problems", [{"problem_id": "P1", "ref": evidence_ref("p1"), "sha256": "1" * 64}]), ("deltas", [{"delta_id": "D1", "ref": evidence_ref("d1"), "sha256": "1" * 64}])):
        changed = copy.deepcopy(original)
        changed[field] = mutation
        assert changed["candidate_sha"] == original["candidate_sha"]
        assert core.idempotency_tuple(changed) != core.idempotency_tuple(original)


def test_history_requires_genesis_contiguous_predecessors_and_checkpoints():
    core = _core()
    first = valid_handoff()
    first_record = {"handoff": first, "bytes": core.canonical_json_bytes(first), "ledger_head_sha": "7" * 40}
    accepted = {"task_id": "H3-A07", "generation_id": first["generation_id"], "candidate_sha": first["candidate_sha"], "tree_sha": first["tree_sha"], "handoff_commit_sha": "7" * 40, "root_ledger_head_sha": "7" * 40}
    chain = [{"checkpoint": core.empty_checkpoint("H3-A07"), "ref": first["prior_publication_checkpoint_ref"]}, {"checkpoint": accepted, "ref": evidence_ref("accepted-checkpoint") }]
    with pytest.raises(ValueError):
        core.validate_history("H3-A07", [first_record], accepted_checkpoint=accepted, checkpoint_chain=chain)


def test_competing_closures_cannot_claim_same_next_ordinal_but_exact_retry_is_idempotent(synthetic_repo: Path):
    core = _core()
    first = valid_handoff()
    changed = copy.deepcopy(first)
    changed["disposition_ref"] = evidence_ref("changed-disposition")
    with pytest.raises(ValueError):
        core.validate_competing_closures([], [first, changed])
    first, record, checkpoints, repositories = fully_resolvable_genesis(synthetic_repo)
    assert core.validate_competing_closures(
        [record], [first, copy.deepcopy(first)], accepted_checkpoint=checkpoints[-1]["checkpoint"],
        checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"],
        repositories=repositories, candidate_repository=synthetic_repo,
    ) == "IDEMPOTENT_RETRY"


def test_changed_same_sha_closure_is_not_collapsed_as_an_idempotent_retry(tmp_path: Path):
    core = _core()
    records, checkpoints = two_generation_history(tmp_path)
    record = records[0]
    accepted = checkpoints[1]["checkpoint"]
    changed = copy.deepcopy(records[1]["handoff"])
    changed["disposition_ref"] = evidence_ref("new-disposition")
    context = history_context(records)
    context["pinned_checkpoint_ref"] = checkpoints[1]["ref"]
    with pytest.raises(ValueError):
        core.validate_next_generation([record], changed, accepted, checkpoints[:2], proposal_bytes=core.canonical_json_bytes(changed), **context)


@pytest.mark.parametrize("history", [[], [valid_handoff(), valid_handoff()]])
def test_history_rollback_and_duplicate_ordinal_are_rejected(history, tmp_path: Path):
    records, checkpoints = two_generation_history(tmp_path)
    invalid = [] if not history else [records[0], records[0]]
    with pytest.raises(ValueError):
        _core().validate_history("H3-A07", invalid, accepted_checkpoint=checkpoints[-1]["checkpoint"], checkpoint_chain=checkpoints, **history_context(records))


def test_explicit_empty_history_checkpoint_is_a_valid_genesis_state(tmp_path: Path):
    core = _core()
    repo = tmp_path / "controller"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Synthetic Controller")
    git(repo, "config", "user.email", "controller@example.invalid")
    git(repo, "config", "commit.gpgsign", "false")
    empty = core.empty_checkpoint("H3-A07")
    ref, _ = put_json(repo, "checkpoints/empty.json", empty, identity="synthetic-controller")
    core.validate_history("H3-A07", [], accepted_checkpoint=empty, checkpoint_chain=[{"checkpoint": empty, "ref": ref}], pinned_checkpoint_ref=ref, repositories={"synthetic-controller": repo}, candidate_repository=repo)


def test_schema_gate_uses_real_draft_2020_12_validator():
    Draft202012Validator.check_schema(HANDOFF_SCHEMA)
    assert list(Draft202012Validator(HANDOFF_SCHEMA).iter_errors(valid_handoff())) == []


def test_accepted_checkpoint_pin_rejects_rollback_to_new_empty_genesis(tmp_path: Path):
    core = _core()
    records, checkpoints = two_generation_history(tmp_path)
    repositories, candidate_repo = history_context(records)["repositories"], history_context(records)["candidate_repository"]
    empty = core.empty_checkpoint("H3-A07")
    controller = repositories["synthetic-repository"]
    empty_ref, _ = put_json(controller, "checkpoints/rollback-empty.json", empty)
    with pytest.raises(ValueError):
        core.validate_history(
            "H3-A07", [], accepted_checkpoint=empty,
            checkpoint_chain=[{"checkpoint": empty, "ref": empty_ref}],
            repositories=repositories, candidate_repository=candidate_repo,
            pinned_checkpoint_ref=checkpoints[-1]["ref"],
        )


def test_same_closure_with_altered_generation_is_not_an_idempotent_retry(tmp_path: Path):
    core = _core()
    records, _ = two_generation_history(tmp_path)
    changed_generation = copy.deepcopy(records[-1]["handoff"])
    changed_generation["generation_id"] = "g01-root-generation/H3-A07/00000003"
    changed_generation["generation_ordinal"] = 3
    changed_generation["feature_review"]["generation_id"] = changed_generation["generation_id"]
    with pytest.raises(ValueError):
        core.validate_competing_closures(records, [changed_generation, copy.deepcopy(changed_generation)])


def test_changed_next_generation_verifies_candidate_and_immutable_evidence(tmp_path: Path):
    core = _core()
    records, checkpoints = two_generation_history(tmp_path)
    proposal = copy.deepcopy(records[-1]["handoff"])
    proposal["generation_id"] = "g01-root-generation/H3-A07/00000003"
    proposal["generation_ordinal"] = 3
    proposal["candidate_sha"] = "0" * 40
    proposal["feature_review"]["generation_id"] = proposal["generation_id"]
    proposal["feature_review"]["candidate_sha"] = proposal["candidate_sha"]
    proposal["history"]["prior_generation_id"] = records[-1]["handoff"]["generation_id"]
    proposal["history"]["prior_handoff_ref"] = records[-1]["handoff_ref"]
    proposal["supersedes"] = records[-1]["handoff_ref"]
    proposal["prior_ledger_head_sha"] = records[-1]["ledger_head_sha"]
    proposal["prior_publication_checkpoint_ref"] = checkpoints[-1]["ref"]
    with pytest.raises(ValueError):
        core.validate_next_generation(
            records, proposal, checkpoints[-1]["checkpoint"], checkpoints,
            proposal_bytes=core.canonical_json_bytes(proposal), **history_context(records),
        )


def test_exact_accepted_generation_retry_is_idempotent(synthetic_repo: Path):
    core = _core()
    proposal, record, checkpoints, repositories = fully_resolvable_genesis(synthetic_repo)
    assert core.validate_next_generation(
        [record], proposal, checkpoints[-1]["checkpoint"], checkpoints,
        proposal_bytes=record["bytes"], pinned_checkpoint_ref=checkpoints[-1]["ref"],
        repositories=repositories, candidate_repository=synthetic_repo,
    ) == "IDEMPOTENT_RETRY"


def fully_resolvable_successor(repo: Path):
    core = _core()
    first, first_record, checkpoints, repositories = fully_resolvable_genesis(repo)
    prior_head = first_record["ledger_head_sha"]
    prior_ref = first_record["handoff_ref"]
    prior_checkpoint_ref = checkpoints[-1]["ref"]
    generation = "g01-root-generation/H3-A07/00000002"
    (repo / "src/example.py").write_text("synthetic successor\n")
    git(repo, "commit", "-qam", "successor candidate")
    candidate = git(repo, "rev-parse", "HEAD")
    tree = git(repo, "rev-parse", f"{candidate}^{{tree}}")
    changed = git(repo, "diff", "--name-only", "--no-renames", prior_head, candidate).splitlines()
    base = first["base_sha"]
    stale = {"task_id": "H3-A07", "generation_id": generation, "target_identity": "approved-target", "base_sha": prior_head, "compared_integration_head_sha": base, "comparison_procedure": "EXACT_SHA_EQUALITY", "status": "STALE"}
    stale_ref, _ = put_json(repo, "evidence/stale-base-2.json", stale)
    review = {"task_id": "H3-A07", "generation_id": generation, "candidate_sha": candidate, "tree_sha": tree, "status": "NOT_OBSERVED"}
    review_ref, _ = put_json(repo, "evidence/feature-review-2.json", review)
    consumed = first["consumed_contracts"]
    consumed_ref, _ = put_json(repo, "evidence/contracts-consumed-2.json", {"task_id": "H3-A07", "generation_id": generation, "contracts": consumed})
    produced = first["produced_contracts"]
    produced_ref, _ = put_json(repo, "evidence/contracts-produced-2.json", {"task_id": "H3-A07", "generation_id": generation, "contracts": produced})
    inventory_ref, _ = put_json(repo, "evidence/problem-delta-inventory-2.json", {"task_id": "H3-A07", "generation_id": generation, "problems": [], "deltas": []})
    proposal = copy.deepcopy(first)
    proposal.update(generation_id=generation, generation_ordinal=2, candidate_sha=candidate, tree_sha=tree, base_sha=prior_head, changed_paths=changed, prior_ledger_head_sha=prior_head, prior_publication_checkpoint_ref=prior_checkpoint_ref, supersedes=prior_ref)
    proposal["history"] = {"prior_generation_id": first["generation_id"], "prior_handoff_ref": prior_ref, "supersession_reason": "next verified closure"}
    proposal["stale_base"] = {"target_identity": stale["target_identity"], "status": stale["status"], "compared_integration_head_sha": stale["compared_integration_head_sha"], "comparison_procedure": stale["comparison_procedure"], "evidence_ref": stale_ref}
    proposal["feature_review"] = {"status": "NOT_OBSERVED", "candidate_sha": candidate, "tree_sha": tree, "generation_id": generation, "ref": review_ref, "sha256": review_ref["sha256"]}
    proposal["contract_snapshot_refs"] = {"consumed": {"contracts": consumed, "snapshot_ref": consumed_ref}, "produced": {"contracts": produced, "snapshot_ref": produced_ref}}
    proposal["problem_delta_inventory_ref"] = inventory_ref
    proposal_bytes = core.canonical_json_bytes(proposal)
    git(repo, "reset", "--hard", candidate)
    publication = core.commit_handoff_artifact(repo, f"{generation}/handoff.json", proposal_bytes, expected_candidate_sha=candidate, expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"))
    next_head = publication["handoff_commit_sha"]
    proposal_ref = {"locator": {"type": "GIT_BLOB", "object_id": publication["handoff_blob_sha"], "path": f"{generation}/handoff.json"}, "source_identity": "synthetic-repository", "source_revision": next_head, "sha256": hashlib.sha256(proposal_bytes).hexdigest()}
    controller = repositories[prior_checkpoint_ref["source_identity"]]
    checkpoint2 = {"task_id": "H3-A07", "generation_id": generation, "candidate_sha": candidate, "tree_sha": tree, "handoff_commit_sha": next_head, "root_ledger_head_sha": next_head, "prior_checkpoint_identity": core.canonical_json_digest(prior_checkpoint_ref), "prior_history_head_sha": prior_head, "handoff_digest": hashlib.sha256(proposal_bytes).hexdigest()}
    checkpoint2_ref, _ = put_json(controller, "evidence/checkpoint-accepted-2.json", checkpoint2, identity=str(controller.resolve()))
    record2 = {"handoff": proposal, "bytes": proposal_bytes, "ledger_head_sha": next_head, "handoff_ref": proposal_ref}
    chain = [*checkpoints, {"checkpoint": checkpoint2, "ref": checkpoint2_ref}]
    return proposal, record2, chain, repositories, repo, first_record


def test_next_generation_requires_exact_accepted_predecessor_and_checkpoint_refs(synthetic_repo: Path):
    core = _core()
    proposal, _, checkpoints, repositories, repo, first_record = fully_resolvable_successor(synthetic_repo)
    duplicate_checkpoint = copy.deepcopy(checkpoints[1]["checkpoint"])
    alternate_ref, _ = put_json(repo, "evidence/checkpoint-accepted-1-copy.json", duplicate_checkpoint)
    proposal["prior_publication_checkpoint_ref"] = alternate_ref
    raw = core.canonical_json_bytes(proposal)
    with pytest.raises(ValueError):
        core.validate_next_generation(
            [first_record], proposal, checkpoints[1]["checkpoint"], checkpoints[:2],
            proposal_bytes=raw, pinned_checkpoint_ref=checkpoints[1]["ref"],
            repositories=repositories, candidate_repository=repo,
        )


def test_next_generation_candidate_must_descend_from_accepted_ledger_head(synthetic_repo: Path, tmp_path: Path):
    core = _core()
    proposal, _, checkpoints, repositories, repo, first_record = fully_resolvable_successor(synthetic_repo)
    base = first_record["handoff"]["base_sha"]
    branch = tmp_path / "stale-candidate"
    git(repo, "worktree", "add", "--detach", str(branch), base)
    git(branch, "config", "user.name", "Synthetic Test")
    git(branch, "config", "user.email", "synthetic@example.invalid")
    git(branch, "config", "commit.gpgsign", "false")
    (branch / "src/example.py").write_text("stale branch candidate\n")
    git(branch, "commit", "-qam", "stale branch candidate")
    stale_candidate = git(branch, "rev-parse", "HEAD")
    stale_tree = git(branch, "rev-parse", f"{stale_candidate}^{{tree}}")
    proposal["candidate_sha"] = stale_candidate
    proposal["tree_sha"] = stale_tree
    proposal["base_sha"] = base
    proposal["changed_paths"] = git(repo, "diff", "--name-only", "--no-renames", base, stale_candidate).splitlines()
    proposal["feature_review"].update(candidate_sha=stale_candidate, tree_sha=stale_tree)
    review = {"task_id": "H3-A07", "generation_id": proposal["generation_id"], "candidate_sha": stale_candidate, "tree_sha": stale_tree, "status": "NOT_OBSERVED"}
    review_ref, _ = put_json(repo, "evidence/stale-branch-review.json", review)
    proposal["feature_review"].update(ref=review_ref, sha256=review_ref["sha256"])
    stale = {"task_id": "H3-A07", "generation_id": proposal["generation_id"], "target_identity": "approved-target", "base_sha": base, "compared_integration_head_sha": base, "comparison_procedure": "EXACT_SHA_EQUALITY", "status": "CURRENT"}
    stale_ref, _ = put_json(repo, "evidence/stale-branch-base.json", stale)
    proposal["stale_base"].update(status="CURRENT", compared_integration_head_sha=base, evidence_ref=stale_ref)
    with pytest.raises(ValueError):
        core.validate_next_generation(
            [first_record], proposal, checkpoints[1]["checkpoint"], checkpoints[:2],
            proposal_bytes=core.canonical_json_bytes(proposal), pinned_checkpoint_ref=checkpoints[1]["ref"],
            repositories=repositories, candidate_repository=repo,
        )


def test_race_retry_rejects_modified_document_with_the_same_tuple(synthetic_repo: Path):
    core = _core()
    proposal, record, checkpoints, repositories = fully_resolvable_genesis(synthetic_repo)
    modified = copy.deepcopy(proposal)
    modified["owner"] = "different-owner"
    with pytest.raises(ValueError):
        core.validate_competing_closures(
            [record], [modified], accepted_checkpoint=checkpoints[-1]["checkpoint"],
            checkpoint_chain=checkpoints, pinned_checkpoint_ref=checkpoints[-1]["ref"],
            repositories=repositories, candidate_repository=synthetic_repo,
        )


def test_history_revalidates_every_prior_generation_evidence_binding(synthetic_repo: Path):
    core = _core()
    first, record, checkpoints, repositories = fully_resolvable_genesis(synthetic_repo)
    first["feature_review"]["sha256"] = "0" * 64
    raw = core.canonical_json_bytes(first)
    handoff_ref, committed_bytes = put_json(synthetic_repo, "ledger/H3-A07-00000001-invalid-review-digest.json", first)
    ledger_head = handoff_ref["source_revision"]
    checkpoint = {"task_id": "H3-A07", "generation_id": first["generation_id"], "candidate_sha": first["candidate_sha"], "tree_sha": first["tree_sha"], "handoff_commit_sha": ledger_head, "root_ledger_head_sha": ledger_head, "prior_checkpoint_identity": core.canonical_json_digest(checkpoints[0]["ref"]), "prior_history_head_sha": None, "handoff_digest": hashlib.sha256(committed_bytes).hexdigest()}
    controller = repositories[checkpoints[0]["ref"]["source_identity"]]
    checkpoint_ref, _ = put_json(controller, "evidence/checkpoint-invalid-review-history.json", checkpoint, identity=str(controller.resolve()))
    invalid_record = {"handoff": first, "bytes": committed_bytes, "ledger_head_sha": ledger_head, "handoff_ref": handoff_ref}
    chain = [checkpoints[0], {"checkpoint": checkpoint, "ref": checkpoint_ref}]
    with pytest.raises(ValueError):
        core.validate_history(
            "H3-A07", [invalid_record], accepted_checkpoint=checkpoint,
            checkpoint_chain=chain, pinned_checkpoint_ref=checkpoint_ref,
            repositories=repositories, candidate_repository=synthetic_repo,
        )
