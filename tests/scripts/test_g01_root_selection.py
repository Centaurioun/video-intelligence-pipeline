from __future__ import annotations

import copy
import hashlib
import importlib
from pathlib import Path

import pytest

from test_g01_root_candidate_handoff import git, put_json


ROOT_TASKS = ("H3-A07", "H3-B05", "H3-C05", "H3-D05", "H3-E05", "H3-F03")
TARGET_IDENTITY = "approved-target"


def _core():
    try:
        return importlib.import_module("scripts.g01_root_selection")
    except ModuleNotFoundError as exc:
        if exc.name in {"scripts.g01_root_selection", "scripts"}:
            pytest.fail("behavioral RED: G01 six-root selection core is not implemented")
        raise


def _repo(path: Path, name: str, email: str) -> Path:
    path.mkdir()
    git(path, "init", "-q")
    git(path, "config", "user.name", name)
    git(path, "config", "user.email", email)
    git(path, "config", "commit.gpgsign", "false")
    return path


def _one_generation(
    tmp_path: Path,
    task: str,
    *,
    target_identity: str = TARGET_IDENTITY,
    stale_status: str = "CURRENT",
    compared_head_override: str | None = None,
) -> dict:
    tmp_path.mkdir(parents=True, exist_ok=True)
    handoff_core = importlib.import_module("scripts.g01_root_candidate_handoff")
    repo = _repo(tmp_path / f"{task}-root", "Synthetic root", "root@example.invalid")
    (repo / "src").mkdir()
    (repo / "src/candidate.txt").write_text("base\n", encoding="utf-8")
    git(repo, "add", "src/candidate.txt")
    git(repo, "commit", "-qm", "base")
    base = git(repo, "rev-parse", "HEAD")
    (repo / "src/candidate.txt").write_text("candidate\n", encoding="utf-8")
    git(repo, "commit", "-qam", "candidate")
    candidate = git(repo, "rev-parse", "HEAD")
    tree = git(repo, "rev-parse", f"{candidate}^{{tree}}")
    ordinal = 1
    generation = f"g01-root-generation/{task}/{ordinal:08d}"

    controller = _repo(tmp_path / f"{task}-controller", "Synthetic controller", "controller@example.invalid")
    (controller / "controller.txt").write_text("controller base\n", encoding="utf-8")
    git(controller, "add", "controller.txt")
    git(controller, "commit", "-qm", "controller base")
    empty = handoff_core.empty_checkpoint(task)
    empty_ref, _ = put_json(controller, "evidence/checkpoint-empty.json", empty, identity=str(controller.resolve()))

    def evidence(path: str, value: dict):
        return put_json(repo, path, value)

    compared_head = compared_head_override or (base if stale_status == "CURRENT" else "f" * 40)
    stale = {"task_id": task, "generation_id": generation, "target_identity": target_identity, "base_sha": base, "compared_integration_head_sha": compared_head, "comparison_procedure": "EXACT_SHA_EQUALITY", "status": stale_status}
    stale_ref, _ = evidence("evidence/stale-base.json", stale)
    review = {"task_id": task, "generation_id": generation, "candidate_sha": candidate, "tree_sha": tree, "status": "NOT_OBSERVED"}
    review_ref, review_raw = evidence("evidence/feature-review.json", review)
    consumed = [{"contract_id": "contract-launch", "fingerprint": "f" * 40}]
    consumed_ref, _ = evidence("evidence/contracts-consumed.json", {"task_id": task, "generation_id": generation, "contracts": consumed})
    produced_ref, _ = evidence("evidence/contracts-produced-empty.json", {"task_id": task, "generation_id": generation, "contracts": []})
    inventory_ref, _ = evidence("evidence/problem-delta-inventory.json", {"task_id": task, "generation_id": generation, "problems": [], "deltas": []})
    disposition_ref, _ = evidence("evidence/disposition.json", {"action": "NONE"})
    receipt_ref, _ = evidence("evidence/terminal-receipt.json", {"receipt": "synthetic fixture"})
    candidate_ref, _ = evidence("evidence/candidate-identity.json", {"candidate_sha": candidate, "tree_sha": tree})
    supporting_ref, _ = evidence("evidence/supporting.json", {"fixture": True})

    document = {
        "schema_version": "g01-root-candidate-handoff.v1", "artifact_kind": "G01_ROOT_CANDIDATE_HANDOFF",
        "generation_id": generation, "generation_ordinal": ordinal, "task_id": task,
        "candidate_sha": candidate, "tree_sha": tree, "base_sha": base,
        "changed_paths": ["src/candidate.txt"], "owner": "synthetic-fixture-owner",
        "allowed_mechanical_action": "NONE", "created_by": "synthetic-fixture-controller", "created_at": "2026-10-05T10:00:00Z",
        "disposition_ref": disposition_ref, "prior_ledger_head_sha": None,
        "prior_publication_checkpoint_ref": empty_ref,
        "stale_base": {"target_identity": target_identity, "status": stale_status, "compared_integration_head_sha": compared_head, "comparison_procedure": "EXACT_SHA_EQUALITY", "evidence_ref": stale_ref},
        "feature_review": {"status": "NOT_OBSERVED", "candidate_sha": candidate, "tree_sha": tree, "generation_id": generation, "ref": review_ref, "sha256": hashlib.sha256(review_raw).hexdigest()},
        "consumed_contracts": consumed, "produced_contracts": [],
        "contract_snapshot_refs": {"consumed": {"contracts": consumed, "snapshot_ref": consumed_ref}, "produced": {"contracts": [], "snapshot_ref": produced_ref}},
        "problems": [], "deltas": [], "problem_delta_inventory_ref": inventory_ref,
        "terminal_receipt_refs": [receipt_ref],
        "evidence_refs": sorted([candidate_ref, supporting_ref], key=lambda r: (r["locator"]["object_id"], r["locator"]["path"], r["source_identity"], r["source_revision"], r["sha256"])),
        "supersedes": None, "history": {"prior_generation_id": None, "prior_handoff_ref": None, "supersession_reason": None},
    }
    raw = handoff_core.canonical_json_bytes(document)
    git(repo, "reset", "--hard", candidate)
    publication = handoff_core.commit_handoff_artifact(repo, f"{generation}/handoff.json", raw, expected_candidate_sha=candidate, expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"))
    ledger_head = publication["handoff_commit_sha"]
    handoff_ref = {"locator": {"type": "GIT_BLOB", "object_id": publication["handoff_blob_sha"], "path": f"{generation}/handoff.json"}, "source_identity": "synthetic-repository", "source_revision": ledger_head, "sha256": hashlib.sha256(raw).hexdigest()}
    checkpoint = {"task_id": task, "generation_id": generation, "candidate_sha": candidate, "tree_sha": tree, "handoff_commit_sha": ledger_head, "root_ledger_head_sha": ledger_head, "prior_checkpoint_identity": handoff_core.canonical_json_digest(empty_ref), "prior_history_head_sha": None, "handoff_digest": hashlib.sha256(raw).hexdigest()}
    checkpoint_ref, _ = put_json(controller, "evidence/checkpoint-accepted-1.json", checkpoint, identity=str(controller.resolve()))
    checkpoints = [{"checkpoint": empty, "ref": empty_ref}, {"checkpoint": checkpoint, "ref": checkpoint_ref}]
    record = {"handoff": document, "bytes": raw, "ledger_head_sha": ledger_head, "handoff_ref": handoff_ref}
    return {
        "selection": {"task_id": task, "generation_id": generation, "generation_ordinal": ordinal, "handoff_ref": handoff_ref, "root_ledger_head_sha": ledger_head, "controller_checkpoint_ref": checkpoint_ref, "artifact_revision": ledger_head},
        "history": {"task_id": task, "records": [record], "accepted_checkpoint": checkpoint, "checkpoint_chain": checkpoints, "pinned_checkpoint_ref": checkpoint_ref, "repositories": {"synthetic-repository": repo, str(controller.resolve()): controller}, "candidate_repository": repo},
    }


@pytest.fixture(scope="module")
def six_roots(tmp_path_factory):
    tmp_path = tmp_path_factory.mktemp("synthetic-g01-six-root-fixtures")
    return [_one_generation(tmp_path, task) for task in ROOT_TASKS]


def _build(items, *, target_identity=TARGET_IDENTITY):
    return _core().build_selection_manifest(
        [copy.deepcopy(item["selection"]) for item in items],
        histories=[copy.deepcopy(item["history"]) for item in items],
        approved_target_identity=target_identity,
        created_by="synthetic-fixture-selector",
        created_at="2026-10-05T12:00:00Z",
        repository_revision="d" * 40,
    )


def test_exact_six_ordered_roots_construct_canonical_immutable_manifest(six_roots):
    core = _core()
    manifest = _build(six_roots)
    assert [row["task_id"] for row in manifest["selections"]] == list(ROOT_TASKS)
    encoded = core.selection_manifest_bytes(manifest)
    assert encoded == core.canonical_json_bytes(manifest)
    assert not encoded.endswith(b"\n")
    assert core.parse_selection_manifest(encoded) == manifest
    assert core.selection_manifest_digest(manifest) == hashlib.sha256(encoded).hexdigest()
    core.validate_selection_manifest(
        manifest,
        histories=[copy.deepcopy(item["history"]) for item in six_roots],
        approved_target_identity=TARGET_IDENTITY,
    )
    for bad_number in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            core.canonical_json_bytes({"invalid": bad_number})


@pytest.mark.parametrize("mutation", ["missing", "extra", "duplicate", "wrong_root", "wrong_order"])
def test_root_set_is_closed_and_input_order_is_not_repaired(six_roots, mutation):
    items = copy.deepcopy(six_roots)
    if mutation == "missing":
        items.pop()
    elif mutation == "extra":
        items.append(copy.deepcopy(items[-1]))
        items[-1]["selection"]["task_id"] = "H3-X99"
    elif mutation == "duplicate":
        items[-1]["selection"]["task_id"] = items[0]["selection"]["task_id"]
    elif mutation == "wrong_root":
        items[2]["selection"]["task_id"] = "H3-X99"
    else:
        items[2], items[3] = items[3], items[2]
    with pytest.raises((ValueError, TypeError)):
        _build(items)


def test_selected_handoff_must_be_unique_unsuperseded_leaf(six_roots):
    items = copy.deepcopy(six_roots)
    root = items[0]
    record = copy.deepcopy(root["history"]["records"][0])
    record["handoff"]["generation_id"] = "g01-root-generation/H3-A07/00000002"
    root["history"]["records"].append(record)
    with pytest.raises((ValueError, TypeError)):
        _build(items)


def test_valid_later_superseding_leaf_is_selected_but_old_leaf_is_refused(six_roots, tmp_path):
    helper = importlib.import_module("test_g01_root_candidate_handoff")
    records, checkpoints = helper.two_generation_history(tmp_path)
    context = helper.history_context(records)
    latest = records[-1]
    later = {
        "selection": {
            "task_id": "H3-A07",
            "generation_id": latest["handoff"]["generation_id"],
            "generation_ordinal": latest["handoff"]["generation_ordinal"],
            "handoff_ref": latest["handoff_ref"],
            "root_ledger_head_sha": latest["ledger_head_sha"],
            "controller_checkpoint_ref": checkpoints[-1]["ref"],
            "artifact_revision": latest["handoff_ref"]["source_revision"],
        },
        "history": {
            "task_id": "H3-A07",
            "records": records,
            "accepted_checkpoint": checkpoints[-1]["checkpoint"],
            "checkpoint_chain": checkpoints,
            "pinned_checkpoint_ref": context["pinned_checkpoint_ref"],
            "repositories": context["repositories"],
            "candidate_repository": context["candidate_repository"],
        },
    }
    items = copy.deepcopy(six_roots)
    items[0] = later
    manifest = _build(items)
    assert manifest["selections"][0]["generation_ordinal"] == 2

    superseded = copy.deepcopy(later)
    first = records[0]
    superseded["selection"].update(
        generation_id=first["handoff"]["generation_id"],
        generation_ordinal=1,
        handoff_ref=first["handoff_ref"],
        root_ledger_head_sha=first["ledger_head_sha"],
        artifact_revision=first["handoff_ref"]["source_revision"],
    )
    items[0] = superseded
    with pytest.raises((ValueError, TypeError)):
        _build(items)


def test_global_generation_collision_is_rejected(six_roots):
    items = copy.deepcopy(six_roots)
    items[1]["selection"]["generation_id"] = items[0]["selection"]["generation_id"]
    items[1]["history"]["records"][0]["handoff"]["generation_id"] = items[0]["selection"]["generation_id"]
    with pytest.raises((ValueError, TypeError)):
        _build(items)


def test_target_mismatch_and_historical_stale_base_rules(six_roots, tmp_path):
    items = copy.deepcopy(six_roots)
    other = _one_generation(tmp_path, "H3-E05", target_identity="other-approved-target")
    items[4] = other
    with pytest.raises((ValueError, TypeError)):
        _build(items)
    items = copy.deepcopy(six_roots)
    items[0] = _one_generation(tmp_path / "stale", "H3-A07", stale_status="STALE")
    stale_manifest = _build(items)
    assert stale_manifest["selections"][0]["task_id"] == "H3-A07"
    assert items[0]["history"]["records"][0]["handoff"]["stale_base"]["status"] == "STALE"


def test_stale_base_exact_equality_mismatch_is_rejected(six_roots, tmp_path):
    items = copy.deepcopy(six_roots)
    items[0] = _one_generation(tmp_path, "H3-A07", stale_status="CURRENT", compared_head_override="0" * 40)
    with pytest.raises((ValueError, TypeError)):
        _build(items)


@pytest.mark.parametrize("mutation", ["ledger", "checkpoint", "handoff_digest", "artifact_revision", "feature_review"])
def test_exact_immutable_bindings_refuse_substitution(six_roots, mutation):
    items = copy.deepcopy(six_roots)
    selection = items[0]["selection"]
    if mutation == "ledger":
        selection["root_ledger_head_sha"] = "e" * 40
    elif mutation == "checkpoint":
        selection["controller_checkpoint_ref"]["sha256"] = "e" * 64
    elif mutation == "handoff_digest":
        selection["handoff_ref"]["sha256"] = "e" * 64
    elif mutation == "artifact_revision":
        selection["artifact_revision"] = "e" * 40
    else:
        record = items[0]["history"]["records"][0]
        record["handoff"]["feature_review"]["candidate_sha"] = "e" * 40
        record["bytes"] = importlib.import_module("scripts.g01_root_candidate_handoff").canonical_json_bytes(record["handoff"])
    with pytest.raises((ValueError, TypeError)):
        _build(items)


def test_selected_ref_cannot_be_substituted_from_a_neighboring_root(six_roots):
    items = copy.deepcopy(six_roots)
    items[2]["selection"]["handoff_ref"] = copy.deepcopy(items[1]["selection"]["handoff_ref"])
    with pytest.raises((ValueError, TypeError)):
        _build(items)


def test_branch_name_and_mutable_latest_are_not_history_boundaries(six_roots):
    items = copy.deepcopy(six_roots)
    items[0]["history"]["pinned_checkpoint_ref"] = "refs/heads/latest"
    with pytest.raises((ValueError, TypeError)):
        _build(items)
    with pytest.raises(TypeError):
        _core().build_selection_manifest(
            [item["selection"] for item in six_roots],
            histories=[item["history"] for item in six_roots],
            approved_target_identity=TARGET_IDENTITY,
            created_by="synthetic-fixture-selector",
            created_at="2026-10-05T12:00:00Z",
            repository_revision="d" * 40,
            latest=True,
        )
    items = copy.deepcopy(six_roots)
    items[0]["selection"]["root_ledger_head_sha"] = "main"
    with pytest.raises((ValueError, TypeError)):
        _build(items)


def test_post_selection_history_advancement_does_not_refresh_old_manifest(six_roots):
    core = _core()
    original = _build(six_roots)
    original_bytes = core.selection_manifest_bytes(original)
    original_digest = core.selection_manifest_digest(original)
    root_repo = Path(six_roots[0]["history"]["candidate_repository"])
    (root_repo / "later.txt").write_text("later synthetic history\n", encoding="utf-8")
    git(root_repo, "add", "later.txt")
    git(root_repo, "commit", "-qm", "later unrelated history advancement")
    assert core.selection_manifest_bytes(original) == original_bytes
    assert core.selection_manifest_digest(original) == original_digest
    assert _build(six_roots) == original
