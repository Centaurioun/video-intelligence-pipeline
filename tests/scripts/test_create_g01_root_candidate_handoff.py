from __future__ import annotations

import hashlib
import importlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest


def core():
    return importlib.import_module("scripts.g01_root_candidate_handoff")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, text=True, capture_output=True).stdout.strip()


def init_repo(repo: Path, content: str = "base\n") -> str:
    repo.mkdir(parents=True)
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Synthetic Publisher")
    git(repo, "config", "user.email", "publisher@example.invalid")
    git(repo, "config", "commit.gpgsign", "false")
    (repo / "candidate.txt").write_text(content)
    git(repo, "add", "candidate.txt")
    git(repo, "commit", "-qm", "candidate")
    return git(repo, "rev-parse", "HEAD")


def verified_genesis(tmp_path: Path):
    fixtures = importlib.import_module("test_g01_root_candidate_handoff")
    repo = tmp_path / "root-candidate"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.name", "Synthetic Publisher")
    git(repo, "config", "user.email", "publisher@example.invalid")
    git(repo, "config", "commit.gpgsign", "false")
    (repo / "src").mkdir()
    (repo / "src/example.py").write_text("base\n")
    git(repo, "add", "src/example.py")
    git(repo, "commit", "-qm", "base")
    (repo / "src/example.py").write_text("before\n")
    git(repo, "commit", "-qam", "candidate base")
    doc, record, checkpoints, repositories = fixtures.fully_resolvable_genesis(repo)
    candidate = doc["candidate_sha"]
    target_head = doc["stale_base"]["compared_integration_head_sha"]
    git(repo, "branch", "approved-target", target_head)
    git(repo, "reset", "--hard", candidate)
    controller = tmp_path / "controller"
    init_repo(controller)
    empty_ref, _ = fixtures.put_json(
        controller, "checkpoints/empty-history.json", checkpoints[0]["checkpoint"],
        identity=str(controller.resolve()),
    )
    checkpoints = [{"checkpoint": checkpoints[0]["checkpoint"], "ref": empty_ref}]
    doc["prior_publication_checkpoint_ref"] = empty_ref
    repositories = {**repositories, str(controller.resolve()): controller}
    return doc, record, checkpoints, repositories, repo, controller


def publish_genesis(doc, record, checkpoints, repositories, repo, controller, *, history=None, **overrides):
    core_mod = core()
    target = doc["stale_base"]["compared_integration_head_sha"]
    arguments = {
        "accepted_checkpoint": checkpoints[0]["checkpoint"],
        "checkpoint_chain": checkpoints[:1],
        "pinned_checkpoint_ref": checkpoints[0]["ref"],
        "repositories": repositories,
        "candidate_repository": repo,
        "controller_repo": controller,
        "goal_id": "synthetic-goal",
        "run_lane_id": "run-synthetic/lane-publisher",
        "created_at": "2026-10-05T10:00:00Z",
        "approved_target_identity": doc["stale_base"]["target_identity"],
        "approved_target_ref": "refs/heads/approved-target",
        "resolve_target": lambda: target,
        "push_authorized": False,
    }
    arguments.update(overrides)
    return core_mod.publish_handoff(repo, doc, history or [], **arguments)


def test_lock_is_per_root_under_shared_git_common_dir_and_never_expires(tmp_path: Path):
    repo = tmp_path / "root"
    init_repo(repo)
    common = core()._git_common_dir(repo)
    lock = core().acquire_publication_lock(
        repo,
        "H3-A07",
        run_lane_id="run-1/lane-1",
        expected_prior_ledger_head=None,
        idempotency_tuple_digest="a" * 64,
        created_at="2026-10-05T10:00:00Z",
    )
    lock_path = common / "g01-handoff-locks/H3-A07.lock"
    assert lock.path == lock_path
    record = json.loads((lock_path / "lock.json").read_text())
    assert record == {
        "task_id": "H3-A07",
        "run_lane_id": "run-1/lane-1",
        "expected_prior_ledger_head": None,
        "idempotency_tuple_digest": "a" * 64,
        "created_at": "2026-10-05T10:00:00Z",
    }
    os.utime(lock_path, (1, 1))
    with pytest.raises(core().HandoffLockError, match="already exists"):
        core().acquire_publication_lock(
            repo, "H3-A07", run_lane_id="run-2/lane-2",
            expected_prior_ledger_head=None, idempotency_tuple_digest="b" * 64,
            created_at="2026-10-05T12:00:00Z",
        )
    assert lock_path.exists()
    lock.release()
    assert not lock_path.exists()


def test_lock_is_shared_by_worktrees_and_released_only_by_owner(tmp_path: Path):
    repo = tmp_path / "root"
    init_repo(repo)
    git(repo, "branch", "publisher-two")
    second = tmp_path / "worktree-two"
    git(repo, "worktree", "add", "-q", str(second), "publisher-two")
    first_lock = core().acquire_publication_lock(
        repo, "H3-C05", run_lane_id="run/a", expected_prior_ledger_head=None,
        idempotency_tuple_digest="c" * 64, created_at="now",
    )
    with pytest.raises(core().HandoffLockError):
        core().acquire_publication_lock(
            second, "H3-C05", run_lane_id="run/b", expected_prior_ledger_head=None,
            idempotency_tuple_digest="d" * 64, created_at="later",
        )
    first_lock.release()


def test_two_publishers_racing_for_the_same_root_cannot_both_acquire_an_ordinal_lock(tmp_path: Path):
    repo = tmp_path / "root"
    init_repo(repo)

    def contend(index):
        try:
            lock = core().acquire_publication_lock(
                repo, "H3-B05", run_lane_id=f"run-{index}/lane-{index}",
                expected_prior_ledger_head=None,
                idempotency_tuple_digest=str(index) * 64, created_at=f"t{index}",
            )
            return ("ACQUIRED", lock)
        except core().HandoffLockError:
            return ("CONTENDED", None)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(contend, (1, 2)))
    assert sorted(status for status, _ in results) == ["ACQUIRED", "CONTENDED"]
    for status, lock in results:
        if status == "ACQUIRED":
            lock.release()


def test_idempotency_uses_all_six_tuple_fields_not_candidate_sha_alone():
    handoff = {
        "task_id": "H3-A07", "candidate_sha": "1" * 40,
        "tree_sha": "2" * 40, "base_sha": "3" * 40,
        "disposition_ref": {"sha256": "4" * 64},
        "evidence_refs": [{"locator": {"type": "GIT_BLOB", "object_id": "a" * 40, "path": "evidence/a.json"}, "source_identity": "repo", "source_revision": "b" * 40, "sha256": "5" * 64}],
    }
    other_disposition = {**handoff, "disposition_ref": {"sha256": "6" * 64}}
    other_evidence = {**handoff, "evidence_refs": [{"locator": {"type": "GIT_BLOB", "object_id": "c" * 40, "path": "evidence/c.json"}, "source_identity": "repo", "source_revision": "b" * 40, "sha256": "7" * 64}]}
    assert core().publisher_idempotency_tuple(handoff) == core().publisher_idempotency_tuple(dict(handoff))
    assert core().publisher_idempotency_tuple(handoff) != core().publisher_idempotency_tuple(other_disposition)
    assert core().publisher_idempotency_tuple(handoff) != core().publisher_idempotency_tuple(other_evidence)


def test_append_checkpoint_is_created_once_and_binds_published_handoff(tmp_path: Path):
    controller = tmp_path / "controller"
    init_repo(controller)
    checkpoint = {
        "task_id": "H3-A07", "generation_id": "g01-root-generation/H3-A07/00000001",
        "candidate_sha": "1" * 40, "tree_sha": "2" * 40,
        "handoff_commit_sha": "3" * 40, "root_ledger_head_sha": "3" * 40,
        "prior_checkpoint_identity": None, "handoff_digest": "4" * 64,
    }
    path = ".orchestration/goals/goal-1/publication-checkpoints/H3-A07/00000001.json"
    ref = core().append_controller_checkpoint(controller, path, checkpoint)
    assert json.loads((controller / path).read_bytes()) == checkpoint
    assert ref["source_revision"] == git(controller, "rev-parse", "HEAD")
    assert core().append_controller_checkpoint(controller, path, checkpoint) == ref
    assert hashlib.sha256((controller / path).read_bytes()).hexdigest() == ref["sha256"]


def test_target_movement_aborts_before_handoff_ref_is_created(tmp_path: Path):
    repo = tmp_path / "root"
    base = init_repo(repo)
    calls = []

    def resolve_target():
        calls.append(len(calls))
        return "f" * 40

    with pytest.raises(core().HandoffPublicationError, match="target moved"):
        core().require_target_unchanged_before_publish(resolve_target, base)
    assert len(calls) == 1
    assert not (repo / "handoffs").exists()


def test_local_only_mode_is_explicit_and_never_claims_remote_durability():
    result = core().durability_result(push_authorized=False, pushed=False, verified=False)
    assert result == "LOCAL_ONLY_NOT_REMOTE_DURABLE"
    with pytest.raises(core().HandoffPublicationError, match="remote durability"):
        core().durability_result(push_authorized=True, pushed=False, verified=False)


def test_remote_compare_and_swap_rejects_advanced_replaced_and_non_fast_forward_tips(tmp_path: Path):
    bare = tmp_path / "remote.git"
    bare.mkdir()
    git(bare, "init", "--bare", "-q")
    repo = tmp_path / "root"
    first = init_repo(repo)
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "-u", "origin", "HEAD:refs/heads/root")
    git(bare, "update-ref", "refs/heads/root", "0" * 40)
    with pytest.raises(core().HandoffPublicationError):
        core().check_remote_tip(repo, "origin", "refs/heads/root", expected_tip=first)


def test_remote_pushurl_must_match_the_single_fetch_url_before_publication(tmp_path: Path):
    fetch_remote = tmp_path / "fetch.git"
    push_remote = tmp_path / "push.git"
    for bare in (fetch_remote, push_remote):
        bare.mkdir()
        git(bare, "init", "--bare", "-q")
    repo = tmp_path / "root"
    tip = init_repo(repo)
    git(repo, "remote", "add", "origin", str(fetch_remote))
    git(repo, "push", "-q", "origin", f"{tip}:refs/heads/root")
    git(repo, "config", "remote.origin.pushurl", str(push_remote))

    with pytest.raises(core().HandoffPublicationError, match="fetch and push endpoints"):
        core().check_remote_tip(repo, "origin", "refs/heads/root", expected_tip=tip)
    assert subprocess.run(["git", "--git-dir", str(push_remote), "show-ref", "--verify", "refs/heads/root"], capture_output=True).returncode != 0


def test_remote_endpoint_is_pinned_across_fetch_push_and_verification(tmp_path: Path, monkeypatch):
    fetch_remote = tmp_path / "fetch.git"
    replacement_remote = tmp_path / "replacement.git"
    for bare in (fetch_remote, replacement_remote):
        bare.mkdir()
        git(bare, "init", "--bare", "-q")
    repo = tmp_path / "root"
    candidate = init_repo(repo)
    git(repo, "remote", "add", "origin", str(fetch_remote))
    git(repo, "push", "-q", "origin", f"{candidate}:refs/heads/root")
    (repo / "candidate.txt").write_text("published\n")
    git(repo, "commit", "-qam", "handoff")
    resulting = git(repo, "rev-parse", "HEAD")
    original_run = core().subprocess.run
    redirected = []

    def redirect_remote_before_push(args, *positional, **kwargs):
        if isinstance(args, (list, tuple)) and "push" in args and not redirected:
            git(repo, "remote", "set-url", "origin", str(replacement_remote))
            redirected.append(True)
        return original_run(args, *positional, **kwargs)

    monkeypatch.setattr(core().subprocess, "run", redirect_remote_before_push)
    assert core().push_and_verify(
        repo, "origin", "refs/heads/root", expected_prior_tip=candidate,
        resulting_tip=resulting,
    ) == resulting
    assert redirected == [True]
    assert git(fetch_remote, "rev-parse", "refs/heads/root") == resulting
    assert subprocess.run(["git", "--git-dir", str(replacement_remote), "show-ref", "--verify", "refs/heads/root"], capture_output=True).returncode != 0


def test_approved_target_ref_rejects_symbolic_branch_refs(tmp_path: Path):
    repo = tmp_path / "root"
    target = init_repo(repo)
    git(repo, "branch", "real-target", target)
    git(repo, "symbolic-ref", "refs/heads/approved-target", "refs/heads/real-target")

    with pytest.raises(core().HandoffPublicationError, match="symbolic"):
        core().validate_approved_target_ref(repo, "refs/heads/approved-target")


def test_approved_target_identity_is_canonically_bound_to_exact_ref(tmp_path: Path):
    repo = tmp_path / "root"
    target = init_repo(repo)
    git(repo, "branch", "other-target", target)

    with pytest.raises(core().HandoffPublicationError, match="identity.*ref"):
        core().validate_approved_target_ref(
            repo, "refs/heads/other-target", expected_identity="approved-target"
        )


def test_remote_replacement_with_ancestor_between_check_and_push_loses_exact_cas(tmp_path: Path, monkeypatch):
    bare = tmp_path / "remote.git"
    bare.mkdir()
    git(bare, "init", "--bare", "-q")
    repo = tmp_path / "root"
    init_repo(repo)
    (repo / "candidate.txt").write_text("candidate\n")
    git(repo, "commit", "-qam", "candidate")
    expected = git(repo, "rev-parse", "HEAD")
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "origin", f"{expected}:refs/heads/root")
    (repo / "candidate.txt").write_text("published\n")
    git(repo, "commit", "-qam", "published handoff")
    resulting = git(repo, "rev-parse", "HEAD")
    ancestor = git(repo, "rev-parse", f"{expected}^")
    original_run = core().subprocess.run
    raced = []

    def race_before_push(args, *positional, **kwargs):
        if isinstance(args, (list, tuple)) and "push" in args and not raced:
            assert "--no-force" in args
            assert f"--force-with-lease=refs/heads/root:{expected}" in args
            original_run(["git", "-C", str(bare), "update-ref", "refs/heads/root", ancestor, expected], check=True, capture_output=True)
            raced.append(True)
        return original_run(args, *positional, **kwargs)

    monkeypatch.setattr(core().subprocess, "run", race_before_push)
    with pytest.raises(core().HandoffPublicationError, match="push failed"):
        core().push_and_verify(repo, "origin", "refs/heads/root", expected_prior_tip=expected, resulting_tip=resulting)
    assert raced == [True]
    assert git(bare, "rev-parse", "refs/heads/root") == ancestor


@pytest.mark.parametrize("remote_state", ["advanced", "replaced"])
def test_remote_cas_rejects_advanced_or_replaced_branch_without_reallocating_ordinal(tmp_path: Path, remote_state: str):
    bare = tmp_path / "remote.git"
    bare.mkdir()
    git(bare, "init", "--bare", "-q")
    repo = tmp_path / "root"
    first = init_repo(repo)
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "origin", f"{first}:refs/heads/root")
    alternate = tmp_path / "alternate"
    init_repo(alternate, "alternate\n")
    git(alternate, "remote", "add", "origin", str(bare))
    alternate_tip = git(alternate, "rev-parse", "HEAD")
    if remote_state == "advanced":
        git(alternate, "fetch", "-q", "origin", "refs/heads/root")
        git(alternate, "reset", "--hard", "FETCH_HEAD")
        (alternate / "candidate.txt").write_text("advanced\n")
        git(alternate, "commit", "-qam", "remote advancement")
        alternate_tip = git(alternate, "rev-parse", "HEAD")
    git(alternate, "push", "-q", "origin", f"{alternate_tip}:refs/heads/replacement")
    git(bare, "update-ref", "refs/heads/root", alternate_tip)
    with pytest.raises(core().HandoffPublicationError, match="tip mismatch"):
        core().check_remote_tip(repo, "origin", "refs/heads/root", expected_tip=first)
    assert git(bare, "rev-parse", "refs/heads/root") == alternate_tip


def test_unsafe_non_fast_forward_push_is_refused_before_remote_mutation(tmp_path: Path):
    bare = tmp_path / "remote.git"
    bare.mkdir()
    git(bare, "init", "--bare", "-q")
    repo = tmp_path / "root"
    first = init_repo(repo)
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "origin", f"{first}:refs/heads/root")
    unrelated = tmp_path / "unrelated"
    other_tip = init_repo(unrelated, "different history\n")
    with pytest.raises(core().HandoffPublicationError, match="not a fast-forward"):
        core().push_and_verify(repo, "origin", "refs/heads/root", expected_prior_tip=first, resulting_tip=other_tip)
    assert git(bare, "rev-parse", "refs/heads/root") == first


def test_handoff_commit_preserves_candidate_sha_and_tree(tmp_path: Path):
    repo = tmp_path / "root"
    candidate = init_repo(repo)
    tree = git(repo, "rev-parse", f"{candidate}^{{tree}}")
    handoff_path = "g01-root-generation/H3-A07/00000001/handoff.json"
    result = core().commit_handoff_artifact(repo, handoff_path, b'{"synthetic":true}', expected_candidate_sha=git(repo, "rev-parse", "HEAD"), expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"))
    assert result["candidate_sha"] == candidate
    assert result["candidate_tree_sha"] == tree
    assert git(repo, "rev-parse", "HEAD") == result["handoff_commit_sha"]
    assert git(repo, "show", f"{result['handoff_commit_sha']}^:candidate.txt") == "base"


def test_cli_requires_an_explicit_canonical_pinned_publication_envelope(tmp_path: Path):
    root = Path(__file__).resolve().parents[2]
    cli = root / "scripts/create-g01-root-candidate-handoff.py"
    help_result = subprocess.run([sys.executable, str(cli), "--help"], capture_output=True, text=True)
    assert help_result.returncode == 0
    assert "--input" in help_result.stdout
    incomplete = tmp_path / "input.json"
    incomplete.write_text("{}")
    rejected = subprocess.run([sys.executable, str(cli), "--input", str(incomplete)], capture_output=True, text=True)
    assert rejected.returncode == 2
    assert "missing required fields" in rejected.stderr


def test_verified_genesis_publication_commits_handoff_then_append_only_checkpoint(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    result = publish_genesis(doc, record, checkpoints, repositories, repo, controller)
    assert result["status"] == "PUBLISHED"
    assert result["durability"] == "LOCAL_ONLY_NOT_REMOTE_DURABLE"
    assert result["generation_id"] == "g01-root-generation/H3-A07/00000001"
    assert git(repo, "rev-parse", "HEAD") == result["handoff_commit_sha"]
    assert git(repo, "rev-parse", f"{result['handoff_commit_sha']}^") == doc["candidate_sha"]
    assert result["checkpoint_ref"]["locator"]["path"].endswith("/H3-A07/00000001.json")
    assert not (repo / ".orchestration").exists()
    assert core().append_controller_checkpoint(controller, result["checkpoint_ref"]["locator"]["path"], result["checkpoint"]) == result["checkpoint_ref"]


def test_publisher_identical_retry_returns_exact_accepted_handoff_without_new_ordinal(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    first = publish_genesis(doc, record, checkpoints, repositories, repo, controller)
    accepted_record = {"handoff": doc, "bytes": core().canonical_json_bytes(doc), "ledger_head_sha": first["handoff_commit_sha"], "handoff_ref": {"locator": {"type": "GIT_BLOB", "object_id": first["handoff_blob_sha"], "path": f"g01-root-generation/H3-A07/00000001/handoff.json"}, "source_identity": "synthetic-repository", "source_revision": first["handoff_commit_sha"], "sha256": first["handoff_digest"]}}
    checkpoint_doc = first["checkpoint"]
    checkpoint_record = {"checkpoint": checkpoint_doc, "ref": first["checkpoint_ref"]}
    retry_repositories = {**repositories, first["checkpoint_ref"]["source_identity"]: controller}
    retries = publish_genesis(
        doc, record, [*checkpoints[:1], checkpoint_record], retry_repositories, repo, controller,
        history=[accepted_record],
        accepted_checkpoint=checkpoint_doc, checkpoint_chain=[*checkpoints[:1], checkpoint_record],
        pinned_checkpoint_ref=first["checkpoint_ref"],
    )
    assert retries["status"] == "IDEMPOTENT_RETRY"
    assert retries["handoff_commit_sha"] == first["handoff_commit_sha"]
    assert len(git(repo, "ls-tree", "-r", "--name-only", "HEAD", "--", "g01-root-generation/H3-A07").splitlines()) == 1
    assert accepted_record["ledger_head_sha"] == first["handoff_commit_sha"]


def test_remote_durable_idempotent_retry_rechecks_exact_accepted_remote_tip(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    remote = tmp_path / "assigned.git"
    remote.mkdir()
    git(remote, "init", "--bare", "-q")
    git(repo, "remote", "add", "assigned", str(remote))
    git(repo, "push", "-q", "assigned", f"{doc['candidate_sha']}:refs/heads/root")
    first = publish_genesis(
        doc, record, checkpoints, repositories, repo, controller,
        push_authorized=True, remote="assigned", remote_ref="refs/heads/root",
        expected_remote_tip=doc["candidate_sha"],
    )
    accepted_record = {
        "handoff": doc, "bytes": core().canonical_json_bytes(doc),
        "ledger_head_sha": first["handoff_commit_sha"],
        "handoff_ref": {"locator": {"type": "GIT_BLOB", "object_id": first["handoff_blob_sha"], "path": "g01-root-generation/H3-A07/00000001/handoff.json"}, "source_identity": "synthetic-repository", "source_revision": first["handoff_commit_sha"], "sha256": first["handoff_digest"]},
    }
    checkpoint_record = {"checkpoint": first["checkpoint"], "ref": first["checkpoint_ref"]}
    retry_repositories = {**repositories, first["checkpoint_ref"]["source_identity"]: controller}
    replacement_tip = git(repo, "rev-parse", f"{doc['candidate_sha']}^")
    git(remote, "update-ref", "refs/heads/root", replacement_tip)

    with pytest.raises(core().HandoffPublicationError, match="tip mismatch"):
        publish_genesis(
            doc, record, [*checkpoints[:1], checkpoint_record], retry_repositories,
            repo, controller, history=[accepted_record],
            accepted_checkpoint=first["checkpoint"],
            checkpoint_chain=[*checkpoints[:1], checkpoint_record],
            pinned_checkpoint_ref=first["checkpoint_ref"],
            push_authorized=True, remote="assigned", remote_ref="refs/heads/root",
            expected_remote_tip=doc["candidate_sha"],
        )


def test_remote_durable_idempotent_retry_rejects_replaced_endpoint_with_copied_tip(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    first_remote = tmp_path / "assigned.git"
    replacement_remote = tmp_path / "replacement.git"
    for bare in (first_remote, replacement_remote):
        bare.mkdir()
        git(bare, "init", "--bare", "-q")
    git(repo, "remote", "add", "assigned", str(first_remote))
    git(repo, "push", "-q", "assigned", f"{doc['candidate_sha']}:refs/heads/root")
    first = publish_genesis(
        doc, record, checkpoints, repositories, repo, controller,
        push_authorized=True, remote="assigned", remote_ref="refs/heads/root",
        expected_remote_tip=doc["candidate_sha"],
    )
    accepted_record = {
        "handoff": doc, "bytes": core().canonical_json_bytes(doc),
        "ledger_head_sha": first["handoff_commit_sha"],
        "handoff_ref": {"locator": {"type": "GIT_BLOB", "object_id": first["handoff_blob_sha"], "path": "g01-root-generation/H3-A07/00000001/handoff.json"}, "source_identity": "synthetic-repository", "source_revision": first["handoff_commit_sha"], "sha256": first["handoff_digest"]},
    }
    checkpoint_record = {"checkpoint": first["checkpoint"], "ref": first["checkpoint_ref"]}
    retry_repositories = {**repositories, first["checkpoint_ref"]["source_identity"]: controller}
    git(repo, "remote", "set-url", "assigned", str(replacement_remote))
    git(repo, "push", "-q", "assigned", f"{first['handoff_commit_sha']}:refs/heads/root")

    with pytest.raises(core().HandoffPublicationError, match="binding"):
        publish_genesis(
            doc, record, [*checkpoints[:1], checkpoint_record], retry_repositories,
            repo, controller, history=[accepted_record],
            accepted_checkpoint=first["checkpoint"],
            checkpoint_chain=[*checkpoints[:1], checkpoint_record],
            pinned_checkpoint_ref=first["checkpoint_ref"],
            push_authorized=True, remote="assigned", remote_ref="refs/heads/root",
            expected_remote_tip=doc["candidate_sha"],
        )


def test_target_movement_at_immediate_prepublication_resolution_leaves_repo_unchanged(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    expected = doc["stale_base"]["compared_integration_head_sha"]
    calls = []

    def moved_target():
        calls.append(True)
        return expected if len(calls) == 1 else "f" * 40

    with pytest.raises(core().HandoffPublicationError, match="immediately before publication"):
        publish_genesis(doc, record, checkpoints, repositories, repo, controller, resolve_target=moved_target)
    assert len(calls) == 2
    assert git(repo, "rev-parse", "HEAD") == doc["candidate_sha"]
    assert not (repo / "g01-root-generation").exists()


def test_candidate_branch_advance_before_handoff_commit_is_rejected_without_publication(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    candidate = doc["candidate_sha"]
    original_commit = core().commit_handoff_artifact

    def advance_then_commit(*args, **kwargs):
        (repo / "raced.txt").write_text("raced\n")
        git(repo, "add", "raced.txt")
        git(repo, "commit", "-qm", "concurrent branch advance")
        return original_commit(*args, **kwargs)

    core().commit_handoff_artifact = advance_then_commit
    try:
        with pytest.raises(core().HandoffPublicationError, match="candidate tip changed"):
            publish_genesis(doc, record, checkpoints, repositories, repo, controller)
    finally:
        core().commit_handoff_artifact = original_commit
    assert git(repo, "rev-parse", "HEAD") != candidate
    assert git(repo, "ls-tree", "-r", "--name-only", "HEAD", "--", "g01-root-generation/H3-A07").splitlines() == []


def test_target_ref_is_locked_through_root_publication(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    target = doc["stale_base"]["compared_integration_head_sha"]
    attempts = []

    def target_update_attempt():
        if not attempts:
            attempts.append(None)
        else:
            result = subprocess.run(
                ["git", "-C", str(repo), "update-ref", "refs/heads/approved-target", doc["candidate_sha"], target],
                capture_output=True,
                text=True,
            )
            attempts.append(result.returncode)
            if result.returncode:
                assert "cannot lock ref" in result.stderr.lower()
        return git(repo, "rev-parse", "refs/heads/approved-target")

    result = publish_genesis(
        doc, record, checkpoints, repositories, repo, controller,
        resolve_target=target_update_attempt,
    )
    assert result["status"] == "PUBLISHED"
    assert attempts == [None, 128]
    assert git(repo, "rev-parse", "refs/heads/approved-target") == target


def test_approved_target_is_revalidated_after_lock_acquisition(tmp_path: Path, monkeypatch):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    git(repo, "branch", "other-target", doc["stale_base"]["compared_integration_head_sha"])
    original_open = core().os.open
    switched = []

    def replace_target_before_lock_open(path, flags, mode=0o777, *, dir_fd=None):
        if str(path).endswith("refs/heads/approved-target.lock") and not switched:
            (repo / ".git/refs/heads/approved-target").unlink()
            git(repo, "symbolic-ref", "refs/heads/approved-target", "refs/heads/other-target")
            switched.append(True)
        return original_open(path, flags, mode, dir_fd=dir_fd)

    monkeypatch.setattr(core().os, "open", replace_target_before_lock_open)
    with pytest.raises(core().HandoffPublicationError, match="symbolic"):
        publish_genesis(doc, record, checkpoints, repositories, repo, controller)
    assert switched == [True]
    assert git(repo, "rev-parse", "HEAD") == doc["candidate_sha"]
    assert not (repo / "g01-root-generation").exists()


def test_branch_switch_to_same_candidate_cannot_redirect_handoff_publication(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    intended_branch = git(repo, "symbolic-ref", "HEAD")
    git(repo, "branch", "other-root-lane", doc["candidate_sha"])
    original_commit = core().commit_handoff_artifact

    def switch_then_commit(*args, **kwargs):
        git(repo, "checkout", "-q", "other-root-lane")
        return original_commit(*args, **kwargs)

    core().commit_handoff_artifact = switch_then_commit
    try:
        with pytest.raises(core().HandoffPublicationError, match="branch changed"):
            publish_genesis(doc, record, checkpoints, repositories, repo, controller)
    finally:
        core().commit_handoff_artifact = original_commit
    assert git(repo, "rev-parse", "refs/heads/other-root-lane") == doc["candidate_sha"]
    assert git(repo, "rev-parse", intended_branch) == doc["candidate_sha"]
    assert git(repo, "ls-tree", "-r", "--name-only", "HEAD", "--", "g01-root-generation/H3-A07").splitlines() == []


@pytest.mark.parametrize("field", ["handoff_digest", "prior_checkpoint_identity", "prior_history_head_sha"])
def test_history_rejects_checkpoint_with_mismatched_binding_digest(tmp_path: Path, field: str):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    first = publish_genesis(doc, record, checkpoints, repositories, repo, controller)
    accepted_record = {
        "handoff": doc,
        "bytes": core().canonical_json_bytes(doc),
        "ledger_head_sha": first["handoff_commit_sha"],
        "handoff_ref": {
            "locator": {"type": "GIT_BLOB", "object_id": first["handoff_blob_sha"], "path": "g01-root-generation/H3-A07/00000001/handoff.json"},
            "source_identity": "synthetic-repository",
            "source_revision": first["handoff_commit_sha"],
            "sha256": first["handoff_digest"],
        },
    }
    bad_checkpoint = {**first["checkpoint"], field: "0" * 64}
    bad_ref, _ = importlib.import_module("test_g01_root_candidate_handoff").put_json(
        controller,
        "checkpoints/bad-accepted-checkpoint.json",
        bad_checkpoint,
        identity=str(controller.resolve()),
    )
    bad_record = {"checkpoint": bad_checkpoint, "ref": bad_ref}
    bad_repositories = {**repositories, str(controller.resolve()): controller}
    with pytest.raises(core().HandoffValidationError, match="prior history head" if field == "prior_history_head_sha" else field.replace("_", " ")):
        publish_genesis(
            doc, record, checkpoints, bad_repositories, repo, controller,
            history=[accepted_record], accepted_checkpoint=bad_checkpoint,
            checkpoint_chain=[*checkpoints[:1], bad_record], pinned_checkpoint_ref=bad_ref,
        )


def test_controller_checkpoint_cannot_be_written_to_root_execution_branch(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    with pytest.raises(core().HandoffPublicationError, match="outside the root execution branch"):
        publish_genesis(doc, record, checkpoints, repositories, repo, repo)
    assert git(repo, "rev-parse", "HEAD") == doc["candidate_sha"]
    assert not (repo / "g01-root-generation").exists()


def test_controller_checkpoint_append_lock_blocks_competing_worktree_writer(tmp_path: Path):
    _, _, _, _, _, controller = verified_genesis(tmp_path)
    relative = ".orchestration/goals/synthetic-goal/publication-checkpoints/H3-A07/00000001.json"
    checkpoint = {"task_id": "H3-A07", "generation_id": "g01-root-generation/H3-A07/00000001"}
    lock_key = hashlib.sha256(relative.encode("utf-8")).hexdigest()
    lock = core()._git_common_dir(controller) / "g01-publication-checkpoint-locks" / f"{lock_key}.lock"
    lock.mkdir(parents=True)
    (lock / "lock.json").write_text('{"owner":"concurrent synthetic writer"}')

    with pytest.raises(core().HandoffLockError, match="already locked"):
        core().append_controller_checkpoint(controller, relative, checkpoint)

    assert not (controller / relative).exists()
    assert lock.exists()


def test_publisher_rejects_rolled_back_controller_checkpoint_branch_before_root_commit(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    git(controller, "reset", "--hard", "HEAD^")
    with pytest.raises(core().HandoffPublicationError, match="controller history.*prior checkpoint"):
        publish_genesis(doc, record, checkpoints, repositories, repo, controller)
    assert git(repo, "rev-parse", "HEAD") == doc["candidate_sha"]
    assert not (repo / "g01-root-generation").exists()


def test_revision_expression_cannot_bypass_approved_target_ref_lock(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    with pytest.raises(core().HandoffPublicationError, match="literal.*branch ref"):
        publish_genesis(
            doc, record, checkpoints, repositories, repo, controller,
            approved_target_ref="refs/heads/approved-target^",
        )
    assert git(repo, "rev-parse", "HEAD") == doc["candidate_sha"]
    assert not (repo / "g01-root-generation").exists()


@pytest.mark.parametrize("malformation", ["wrong_path", "descendant_commit"])
def test_history_rejects_noncanonical_or_non_direct_handoff_ledger_record(tmp_path: Path, malformation: str):
    doc, _, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    expected_branch = git(repo, "symbolic-ref", "HEAD")
    canonical = "g01-root-generation/H3-A07/00000001/handoff.json"
    path = "g01-root-generation/H3-A07/00000001/alternate.json" if malformation == "wrong_path" else canonical
    publication = core().commit_handoff_artifact(
        repo, path, core().canonical_json_bytes(doc),
        expected_candidate_sha=doc["candidate_sha"], expected_candidate_branch=expected_branch,
    )
    ledger_head = publication["handoff_commit_sha"]
    if malformation == "descendant_commit":
        git(repo, "read-tree", "HEAD")
        (repo / "unrelated.txt").write_text("extra ledger mutation\n")
        git(repo, "add", "unrelated.txt")
        git(repo, "commit", "-qm", "unrelated ledger mutation")
        ledger_head = git(repo, "rev-parse", "HEAD")
    record = {
        "handoff": doc,
        "bytes": core().canonical_json_bytes(doc),
        "ledger_head_sha": ledger_head,
        "handoff_ref": {
            "locator": {"type": "GIT_BLOB", "object_id": publication["handoff_blob_sha"], "path": path},
            "source_identity": "synthetic-repository", "source_revision": ledger_head,
            "sha256": hashlib.sha256(core().canonical_json_bytes(doc)).hexdigest(),
        },
    }
    cp0 = checkpoints[0]
    checkpoint = {
        "task_id": "H3-A07", "generation_id": doc["generation_id"],
        "candidate_sha": doc["candidate_sha"], "tree_sha": doc["tree_sha"],
        "handoff_commit_sha": ledger_head, "root_ledger_head_sha": ledger_head,
        "prior_checkpoint_identity": core().canonical_json_digest(cp0["ref"]),
        "prior_history_head_sha": None,
        "handoff_digest": hashlib.sha256(record["bytes"]).hexdigest(),
    }
    cp_ref, _ = importlib.import_module("test_g01_root_candidate_handoff").put_json(
        controller, "checkpoints/canonical-ledger-test.json", checkpoint,
        identity=str(controller.resolve()),
    )
    repos = {**repositories, str(controller.resolve()): controller}
    with pytest.raises(core().HandoffValidationError, match="canonical|direct child"):
        core().validate_history(
            "H3-A07", [record], accepted_checkpoint=checkpoint,
            checkpoint_chain=[cp0, {"checkpoint": checkpoint, "ref": cp_ref}],
            pinned_checkpoint_ref=cp_ref, repositories=repos, candidate_repository=repo,
        )


def test_unapproved_target_identity_is_rejected_before_publication(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    with pytest.raises(core().HandoffPublicationError, match="identity differs"):
        publish_genesis(doc, record, checkpoints, repositories, repo, controller, approved_target_identity="unapproved-target")
    assert git(repo, "rev-parse", "HEAD") == doc["candidate_sha"]
    assert not (repo / "g01-root-generation").exists()


def test_unsafe_goal_id_is_rejected_before_root_publication(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)

    with pytest.raises(core().HandoffPublicationError):
        publish_genesis(doc, record, checkpoints, repositories, repo, controller, goal_id="../escape")
    assert git(repo, "rev-parse", "HEAD") == doc["candidate_sha"]
    assert not (repo / "g01-root-generation").exists()
    assert not (controller.parent / "publication-checkpoints").exists()


def test_multiple_uncheckpointed_successors_are_left_untouched_for_controller_disposition(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    first = core().commit_handoff_artifact(repo, "g01-root-generation/H3-A07/00000001/handoff.json", core().canonical_json_bytes(doc), expected_candidate_sha=git(repo, "rev-parse", "HEAD"), expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"))
    second_doc = {**doc, "generation_id": "g01-root-generation/H3-A07/00000002", "generation_ordinal": 2}
    second = core().commit_handoff_artifact(repo, "g01-root-generation/H3-A07/00000002/handoff.json", core().canonical_json_bytes(second_doc), expected_candidate_sha=git(repo, "rev-parse", "HEAD"), expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"))
    with pytest.raises(core().HandoffPublicationError, match="controller disposition"):
        publish_genesis(doc, record, checkpoints, repositories, repo, controller)
    assert git(repo, "rev-parse", "HEAD") == second["handoff_commit_sha"]
    assert git(repo, "show", f"{first['handoff_commit_sha']}:g01-root-generation/H3-A07/00000001/handoff.json") == core().canonical_json_bytes(doc).decode()
    assert not (controller / ".orchestration/goals/synthetic-goal/publication-checkpoints/H3-A07/00000001.json").exists()


@pytest.mark.parametrize("crash_window", ["after_handoff_before_push", "after_push_before_checkpoint", "after_handoff_before_checkpoint_local_only"])
def test_recovery_reuses_one_exact_uncheckpointed_handoff_without_advancing_ordinal(tmp_path: Path, crash_window: str):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    remote = tmp_path / "assigned-root.git"
    bare = crash_window != "after_handoff_before_checkpoint_local_only"
    if bare:
        remote.mkdir()
        git(remote, "init", "--bare", "-q")
        git(repo, "remote", "add", "assigned", str(remote))
        candidate = doc["candidate_sha"]
        git(repo, "push", "-q", "assigned", f"{candidate}:refs/heads/root")
    handoff_path = "g01-root-generation/H3-A07/00000001/handoff.json"
    remote_binding = core().remote_binding_digest(str(remote.resolve()), "refs/heads/root") if bare else None
    publication = core().commit_handoff_artifact(
        repo, handoff_path, core().canonical_json_bytes(doc),
        expected_candidate_sha=git(repo, "rev-parse", "HEAD"),
        expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"),
        remote_binding_sha256=remote_binding,
    )
    if crash_window == "after_push_before_checkpoint":
        git(repo, "push", "-q", "assigned", f"{publication['handoff_commit_sha']}:refs/heads/root")
    options = {}
    if bare:
        options = {"push_authorized": True, "remote": "assigned", "remote_ref": "refs/heads/root", "expected_remote_tip": doc["candidate_sha"]}
    recovered = publish_genesis(doc, record, checkpoints, repositories, repo, controller, **options)
    assert recovered["status"] == "PUBLISHED"
    assert recovered["handoff_commit_sha"] == publication["handoff_commit_sha"]
    assert recovered["durability"] == ("REMOTE_DURABLE" if bare else "LOCAL_ONLY_NOT_REMOTE_DURABLE")
    assert len(git(repo, "ls-tree", "-r", "--name-only", "HEAD", "--", "g01-root-generation/H3-A07").splitlines()) == 1


def test_recovery_rechecks_locked_target_before_remote_push_or_checkpoint(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    remote = tmp_path / "assigned-root.git"
    remote.mkdir()
    git(remote, "init", "--bare", "-q")
    git(repo, "remote", "add", "assigned", str(remote))
    git(repo, "push", "-q", "assigned", f"{doc['candidate_sha']}:refs/heads/root")
    handoff_path = "g01-root-generation/H3-A07/00000001/handoff.json"
    binding = core().remote_binding_digest(str(remote.resolve()), "refs/heads/root")
    publication = core().commit_handoff_artifact(
        repo, handoff_path, core().canonical_json_bytes(doc),
        expected_candidate_sha=git(repo, "rev-parse", "HEAD"),
        expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"),
        remote_binding_sha256=binding,
    )
    target = doc["stale_base"]["compared_integration_head_sha"]
    target_calls = []

    def move_after_preflight():
        target_calls.append(True)
        return target if len(target_calls) == 1 else "f" * 40

    with pytest.raises(core().HandoffPublicationError, match="immediately before publication"):
        publish_genesis(
            doc, record, checkpoints, repositories, repo, controller,
            push_authorized=True, remote="assigned", remote_ref="refs/heads/root",
            expected_remote_tip=doc["candidate_sha"], resolve_target=move_after_preflight,
        )
    assert len(target_calls) == 2
    assert git(remote, "rev-parse", "refs/heads/root") == doc["candidate_sha"]
    assert git(repo, "rev-parse", "HEAD") == publication["handoff_commit_sha"]
    assert not (controller / ".orchestration/goals/synthetic-goal/publication-checkpoints/H3-A07/00000001.json").exists()


def test_recovery_rejects_exact_handoff_with_candidate_tree_mutation(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    candidate = doc["candidate_sha"]
    handoff_path = "g01-root-generation/H3-A07/00000001/handoff.json"
    index = tmp_path / "malicious-index"
    env = dict(os.environ, GIT_INDEX_FILE=str(index))
    subprocess.run(["git", "-C", str(repo), "read-tree", candidate], env=env, check=True, capture_output=True)
    altered = subprocess.run(
        ["git", "-C", str(repo), "hash-object", "-w", "--stdin"],
        input=b"tampered candidate bytes\n", check=True, capture_output=True,
    ).stdout.decode().strip()
    handoff_blob = subprocess.run(
        ["git", "-C", str(repo), "hash-object", "-w", "--stdin"],
        input=core().canonical_json_bytes(doc), check=True, capture_output=True,
    ).stdout.decode().strip()
    subprocess.run(["git", "-C", str(repo), "update-index", "--add", "--cacheinfo", f"100644,{altered},src/example.py"], env=env, check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "update-index", "--add", "--cacheinfo", f"100644,{handoff_blob},{handoff_path}"], env=env, check=True, capture_output=True)
    tree = subprocess.run(["git", "-C", str(repo), "write-tree"], env=env, check=True, capture_output=True, text=True).stdout.strip()
    malicious = subprocess.run(["git", "-C", str(repo), "commit-tree", tree, "-p", candidate, "-m", "malicious publication"], check=True, capture_output=True, text=True).stdout.strip()
    branch = git(repo, "symbolic-ref", "HEAD")
    git(repo, "update-ref", branch, malicious, candidate)

    with pytest.raises(core().HandoffPublicationError, match="candidate tree"):
        publish_genesis(doc, record, checkpoints, repositories, repo, controller)
    assert git(repo, "rev-parse", "HEAD") == malicious
    assert not (controller / ".orchestration/goals/synthetic-goal/publication-checkpoints/H3-A07/00000001.json").exists()


def test_recovery_rejects_changed_push_endpoint_even_when_fetch_remote_has_handoff(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    fetch_remote = tmp_path / "assigned-root.git"
    push_remote = tmp_path / "other-root.git"
    for bare in (fetch_remote, push_remote):
        bare.mkdir()
        git(bare, "init", "--bare", "-q")
    git(repo, "remote", "add", "assigned", str(fetch_remote))
    git(repo, "push", "-q", "assigned", f"{doc['candidate_sha']}:refs/heads/root")
    handoff_path = "g01-root-generation/H3-A07/00000001/handoff.json"
    publication = core().commit_handoff_artifact(
        repo, handoff_path, core().canonical_json_bytes(doc),
        expected_candidate_sha=git(repo, "rev-parse", "HEAD"),
        expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"),
    )
    git(repo, "push", "-q", "assigned", f"{publication['handoff_commit_sha']}:refs/heads/root")
    git(repo, "config", "remote.assigned.pushurl", str(push_remote))

    with pytest.raises(core().HandoffPublicationError, match="fetch and push endpoints"):
        publish_genesis(
            doc, record, checkpoints, repositories, repo, controller,
            push_authorized=True, remote="assigned", remote_ref="refs/heads/root",
            expected_remote_tip=doc["candidate_sha"],
        )
    assert not (controller / ".orchestration/goals/synthetic-goal/publication-checkpoints/H3-A07/00000001.json").exists()


def test_recovery_rejects_replaced_endpoint_even_when_it_contains_pending_handoff(tmp_path: Path):
    doc, record, checkpoints, repositories, repo, controller = verified_genesis(tmp_path)
    original_remote = tmp_path / "assigned-root.git"
    replacement_remote = tmp_path / "replacement-root.git"
    for bare in (original_remote, replacement_remote):
        bare.mkdir()
        git(bare, "init", "--bare", "-q")
    git(repo, "remote", "add", "assigned", str(original_remote))
    git(repo, "push", "-q", "assigned", f"{doc['candidate_sha']}:refs/heads/root")
    binding = core().remote_binding_digest(str(original_remote.resolve()), "refs/heads/root")
    handoff_path = "g01-root-generation/H3-A07/00000001/handoff.json"
    publication = core().commit_handoff_artifact(
        repo, handoff_path, core().canonical_json_bytes(doc),
        expected_candidate_sha=git(repo, "rev-parse", "HEAD"),
        expected_candidate_branch=git(repo, "symbolic-ref", "HEAD"),
        remote_binding_sha256=binding,
    )
    git(repo, "push", "-q", "assigned", f"{publication['handoff_commit_sha']}:refs/heads/root")
    git(repo, "remote", "set-url", "assigned", str(replacement_remote))
    git(repo, "push", "-q", "assigned", f"{publication['handoff_commit_sha']}:refs/heads/root")

    with pytest.raises(core().HandoffPublicationError, match="binding"):
        publish_genesis(
            doc, record, checkpoints, repositories, repo, controller,
            push_authorized=True, remote="assigned", remote_ref="refs/heads/root",
            expected_remote_tip=doc["candidate_sha"],
        )
    assert not (controller / ".orchestration/goals/synthetic-goal/publication-checkpoints/H3-A07/00000001.json").exists()
