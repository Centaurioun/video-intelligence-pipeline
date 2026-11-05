from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "validate_canonical_history_manifest.py"
MANIFEST_PATH = REPO_ROOT / "docs" / "testing" / "POST_MEGA17_CANONICAL_HISTORY_TEST_MANIFEST.json"
ORACLE_PATH = REPO_ROOT / "tests" / "contracts" / "canonical_history_expected_nodeids.json"
EXPECTED_ORACLE_SHA256 = "8248fbf704f0ebba5e877a26106ab9e8b77a9b7a92fd5695a7f4e2820002b016"
EXPECTED_POST_TASK1_MAIN_SHA = "269cbaacfb8e5dfb1689025372c148c6b615aed8"
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "canonical-history-regressions.yml"
GATE0_WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "gate0-broad-synthetic-regressions.yml"
GATE2_WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "gate2-receipt-report-regressions.yml"


def _module():
    if not SCRIPT_PATH.is_file():
        pytest.fail("canonical history validator CLI has not been implemented")
    spec = importlib.util.spec_from_file_location("canonical_history_manifest_validator", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _bind_workflow_blob(monkeypatch, validator, blob: str) -> None:
    original = validator._run_git
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    target = f"{head}:.github/workflows/canonical-history-regressions.yml"

    def run_git(root, *args):
        if args == ("rev-parse", target):
            return blob.encode("ascii")
        return original(root, *args)

    monkeypatch.setattr(validator, "_run_git", run_git)


def _runner_module():
    path = REPO_ROOT / "scripts" / "run_canonical_history_lane.py"
    spec = importlib.util.spec_from_file_location("canonical_history_lane_runner", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _plugin_module():
    path = REPO_ROOT / "scripts" / "canonical_history_pytest_plugin.py"
    spec = importlib.util.spec_from_file_location("canonical_history_pytest_plugin_under_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _canonical_oracle_bytes(node_ids: list[str]) -> bytes:
    return (json.dumps(sorted(node_ids), ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def _oracle_node_ids() -> list[str]:
    assert ORACLE_PATH.is_file(), "independent canonical-history oracle is missing"
    node_ids = json.loads(ORACLE_PATH.read_text(encoding="utf-8"))
    assert isinstance(node_ids, list)
    assert all(isinstance(node_id, str) for node_id in node_ids)
    return node_ids


def _dependency_facts() -> dict[str, Any]:
    packages = sorted({
        f"{dist.metadata['Name'].lower().replace('_', '-')}=={dist.version}"
        for dist in importlib.metadata.distributions()
        if dist.metadata.get("Name")
    })
    digest = hashlib.sha256((json.dumps(packages, separators=(",", ":")) + "\n").encode("utf-8")).hexdigest()
    pytest_version = next(item.partition("==")[2] for item in packages if item.startswith("pytest=="))
    return {"installed_dependencies": packages, "installed_dependencies_sha256": digest, "pytest_version": f"pytest {pytest_version}"}


def _manifest() -> dict[str, Any]:
    assert MANIFEST_PATH.is_file(), "canonical-history manifest is missing"
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _copy_manifest(tmp_path: Path, manifest: dict[str, Any]) -> Path:
    path = tmp_path / "manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def _git_fixture_commit(tmp_path: Path) -> tuple[Path, str]:
    root = tmp_path / "git-fixture"
    root.mkdir()
    commands = [
        ["git", "init", "--quiet", str(root)],
        ["git", "-C", str(root), "config", "user.name", "Test Fixture"],
        ["git", "-C", str(root), "config", "user.email", "fixture@example.invalid"],
    ]
    for command in commands:
        subprocess.run(command, check=True, capture_output=True, text=True)
    (root / "fixture.txt").write_text("fixture\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(root), "add", "fixture.txt"], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(root), "commit", "--quiet", "-m", "fixture"],
        check=True,
        capture_output=True,
        env={**os.environ, "GIT_AUTHOR_DATE": "2000-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2000-01-01T00:00:00Z"},
    )
    commit = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    return root, commit


def _validation_error(manifest: dict[str, Any], tmp_path: Path) -> None:
    validator = _module()
    with pytest.raises(validator.ManifestValidationError):
        validator.validate_manifest(_copy_manifest(tmp_path, manifest), REPO_ROOT)


def test_oracle_is_independently_pinned_and_canonical() -> None:
    node_ids = _oracle_node_ids()
    assert len(node_ids) == 33
    assert node_ids == sorted(node_ids)
    assert len(node_ids) == len(set(node_ids))
    assert hashlib.sha256(_canonical_oracle_bytes(node_ids)).hexdigest() == EXPECTED_ORACLE_SHA256


def test_manifest_matches_independent_oracle_and_preserves_provenance() -> None:
    validator = _module()
    manifest = _manifest()
    assert set(validator.validate_manifest(MANIFEST_PATH, REPO_ROOT)) == set(_oracle_node_ids())
    assert manifest["lane_id"] == "canonical-history"
    assert manifest["owner_repository"] == "Centaurioun/video-intelligence-pipeline"
    assert manifest["canonical_base_sha"] == "bee314b92981b9ae7ea38d83fe2dbae120c474e4"
    assert manifest["oracle_provenance"] == {
        "repository": "Centaurioun/video-intelligence-pipeline-2",
        "design_path": "docs/ai-studio-tasks/POST_MEGA17_TEST_LANE_SEPARATION_DESIGN.md",
        "design_commit": "5b713e9452e447701af49fa04cca89dffe473b5a",
        "design_blob": "7fae19f14c03e09e838a79b3837f6eee86f64722",
        "section": "5.3",
    }
    assert {node["prior_status"] for node in manifest["nodes"]} == {"UNRESOLVED"}


def test_manifest_node_order_is_not_semantically_significant(tmp_path: Path) -> None:
    validator = _module()
    manifest = _manifest()
    manifest["nodes"] = list(reversed(manifest["nodes"]))
    assert set(validator.validate_manifest(_copy_manifest(tmp_path, manifest), REPO_ROOT)) == set(_oracle_node_ids())


@pytest.mark.parametrize("mutation", ["missing", "extra", "substitution", "duplicate"])
def test_manifest_rejects_wrong_node_identity_set(mutation: str, tmp_path: Path) -> None:
    manifest = _manifest()
    if mutation == "missing":
        manifest["nodes"].pop()
    elif mutation == "extra":
        manifest["nodes"].append(dict(manifest["nodes"][0]))
        manifest["nodes"][-1]["node_id"] = "tests/not_authorized.py::test_foreign"
    elif mutation == "substitution":
        manifest["nodes"][0]["node_id"] = "tests/not_authorized.py::test_foreign"
    else:
        manifest["nodes"].append(dict(manifest["nodes"][0]))
    _validation_error(manifest, tmp_path)


def test_manifest_rejects_32_and_34_node_lists(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["nodes"] = manifest["nodes"][:-1]
    _validation_error(manifest, tmp_path / "thirty-two")
    manifest = _manifest()
    manifest["nodes"].append(dict(manifest["nodes"][0], node_id="tests/foreign.py::test_extra"))
    _validation_error(manifest, tmp_path / "thirty-four")


def test_manifest_rejects_noncanonical_owner_and_source_path(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["nodes"][0]["owner_repository"] = "Centaurioun/video-intelligence-pipeline-2"
    _validation_error(manifest, tmp_path / "owner")
    manifest = _manifest()
    manifest["nodes"][0]["test_path"] = "../outside.py"
    _validation_error(manifest, tmp_path / "path")


def test_manifest_rejects_altered_test_source_blob(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["nodes"][0]["test_source_blob"] = "0" * 40
    _validation_error(manifest, tmp_path)


def test_manifest_rejects_missing_pinned_object(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["git_object_catalog"].append({"object_id": "f" * 40, "object_type": "blob"})
    _validation_error(manifest, tmp_path)


def test_git_object_preflight_rejects_an_object_absent_from_local_database() -> None:
    validator = _module()
    with pytest.raises(validator.ManifestValidationError):
        validator._object_type(REPO_ROOT, "f" * 40, "blob", label="missing-object-test")


def test_manifest_rejects_non_string_required_git_object_entry(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["nodes"][0]["required_git_objects"].append(
        {"object_id": manifest["canonical_base_sha"], "object_type": "blob"}
    )
    _validation_error(manifest, tmp_path)


def test_git_object_type_check_rejects_actual_commit_as_blob() -> None:
    validator = _module()
    with pytest.raises(validator.ManifestValidationError, match="expected blob, found 'commit'"):
        validator._object_type(REPO_ROOT, validator.CANONICAL_BASE_SHA, "blob", label="wrong-type-test")


def test_git_object_type_check_ignores_replacement_for_missing_object(tmp_path: Path) -> None:
    validator = _module()
    fixture_root, commit = _git_fixture_commit(tmp_path)
    missing_oid = "f" * 40
    subprocess.run(
        ["git", "-C", str(fixture_root), "update-ref", f"refs/replace/{missing_oid}", commit],
        check=True,
        capture_output=True,
    )
    raw_git_env = os.environ.copy()
    raw_git_env.pop("GIT_NO_REPLACE_OBJECTS", None)
    pre_fix = subprocess.run(
        ["git", "-C", str(fixture_root), "cat-file", "-t", missing_oid],
        check=True,
        capture_output=True,
        text=True,
        env=raw_git_env,
    )
    assert pre_fix.stdout.strip() == "commit"

    with pytest.raises(validator.ManifestValidationError, match="git cat-file -t"):
        validator._object_type(fixture_root, missing_oid, "commit", label="missing-object-test")
    validator._object_type(fixture_root, commit, "commit", label="legitimate-object-test")


def test_git_tree_lookup_ignores_replacement_for_missing_tree(tmp_path: Path) -> None:
    validator = _module()
    fixture_root, commit = _git_fixture_commit(tmp_path)
    tree_oid = subprocess.run(
        ["git", "-C", str(fixture_root), "rev-parse", "HEAD^{tree}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    missing_tree_oid = "e" * 40
    subprocess.run(
        ["git", "-C", str(fixture_root), "update-ref", f"refs/replace/{missing_tree_oid}", tree_oid],
        check=True,
        capture_output=True,
    )
    raw_git_env = os.environ.copy()
    raw_git_env.pop("GIT_NO_REPLACE_OBJECTS", None)
    pre_fix = subprocess.run(
        ["git", "-C", str(fixture_root), "ls-tree", "-z", missing_tree_oid, "--", "fixture.txt"],
        check=True,
        capture_output=True,
        env=raw_git_env,
    )
    assert b"fixture.txt" in pre_fix.stdout

    with pytest.raises(validator.ManifestValidationError, match="git ls-tree"):
        validator._tree_child(fixture_root, missing_tree_oid, "fixture.txt", label="missing-tree-test")
    validator._tree_child(fixture_root, tree_oid, "fixture.txt", label="legitimate-tree-test")


def test_git_dependency_preflight_rejects_replaced_missing_object(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    validator = _module()
    fixture_root, commit = _git_fixture_commit(tmp_path)
    missing_oid = "f" * 40
    subprocess.run(
        ["git", "-C", str(fixture_root), "update-ref", f"refs/replace/{missing_oid}", commit],
        check=True,
        capture_output=True,
    )
    monkeypatch.setattr(validator, "EXPECTED_GIT_OBJECTS", {missing_oid: "commit"})

    with pytest.raises(validator.ManifestValidationError, match="git cat-file -t"):
        validator._validate_git_objects(fixture_root, [{"object_id": missing_oid, "object_type": "commit"}])


@pytest.mark.parametrize("schema_version", [True, False, 1.0, "1", None, -1, 2])
def test_manifest_rejects_non_exact_schema_version_type_or_value(schema_version: Any, tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["schema_version"] = schema_version
    _validation_error(manifest, tmp_path)


def test_manifest_rejects_invalid_or_missing_archive_ref(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["ref_catalog"][0]["canonical_ref"] = "refs/remotes/origin/archive/history/not-a-real-ref"
    _validation_error(manifest, tmp_path)


def test_git_ref_preflight_rejects_a_missing_ref() -> None:
    validator = _module()
    with pytest.raises(validator.ManifestValidationError):
        validator._run_git(REPO_ROOT, "show-ref", "--verify", "--hash", "refs/remotes/origin/archive/history/not-a-real-ref")


def test_manifest_rejects_altered_artifact_digest_and_missing_artifact(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["artifact_catalog"]["A04-BASE"][0]["object_id"] = "0" * 40
    _validation_error(manifest, tmp_path / "digest")
    manifest = _manifest()
    manifest["artifact_catalog"]["A04-BASE"].pop()
    _validation_error(manifest, tmp_path / "missing")


def test_manifest_rejects_traversal_in_pinned_artifact_path(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["artifact_catalog"]["A04-BASE"][0]["path"] = "../outside"
    _validation_error(manifest, tmp_path)


def test_manifest_rejects_missing_required_dependency_assignment(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["nodes"][0]["required_refs"] = []
    _validation_error(manifest, tmp_path)


def test_manifest_rejects_unknown_fields_and_resolved_status(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest["unexpected"] = True
    _validation_error(manifest, tmp_path / "unknown-root")
    manifest = _manifest()
    manifest["nodes"][0]["unexpected"] = True
    _validation_error(manifest, tmp_path / "unknown-node")
    manifest = _manifest()
    manifest["nodes"][0]["prior_status"] = "PASS"
    _validation_error(manifest, tmp_path / "status")


def test_manifest_rejects_malformed_or_modified_oracle(tmp_path: Path) -> None:
    original = ORACLE_PATH.read_text(encoding="utf-8")
    corrupted = tmp_path / "tests" / "contracts" / ORACLE_PATH.name
    corrupted.parent.mkdir(parents=True)
    nodes = json.loads(original)
    nodes[0] = "tests/substituted.py::test_changed"
    corrupted.write_text(json.dumps(nodes) + "\n", encoding="utf-8")
    validator = _module()
    with pytest.raises(validator.ManifestValidationError):
        validator._read_oracle(corrupted)


def test_manifest_cli_emits_only_validated_node_ids() -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--manifest",
            str(MANIFEST_PATH.relative_to(REPO_ROOT)),
            "--repo-root",
            str(REPO_ROOT),
            "--emit-nodeids",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == _oracle_node_ids()
    assert result.stderr == ""


def test_manifest_cli_fails_closed_without_emitting_selection(tmp_path: Path) -> None:
    invalid = _manifest()
    invalid["nodes"].pop()
    path = _copy_manifest(tmp_path, invalid)
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--manifest", str(path), "--repo-root", str(REPO_ROOT), "--emit-nodeids"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert result.stdout == ""
    assert result.stderr


def test_history_workflow_contract() -> None:
    assert WORKFLOW_PATH.is_file(), "canonical-history workflow has not been implemented"
    workflow = WORKFLOW_PATH.read_text(encoding="utf-8")
    assert "pull_request:" in workflow and "workflow_dispatch:" in workflow
    assert "actions: read" in workflow and "contents: read" in workflow
    assert "github.event_name == 'pull_request' && github.sha || ''" in workflow
    assert "fetch-depth: 0" in workflow
    assert "python-version: ['3.11', '3.14']" in workflow
    runner = (REPO_ROOT / "scripts" / "run_canonical_history_lane.py").read_text(encoding="utf-8")
    assert "validate_manifest" in runner and "validate_canonical_history_manifest" in runner
    assert "canonical-history-junit.xml" in workflow
    assert "canonical-history-receipt.json" in workflow
    assert "canonical-history-junit.xml" in workflow
    assert "shell: bash" in workflow
    assert "subprocess.run(args" in runner
    assert "pytest -q tests/gate0" not in workflow
    assert "pytest -q tests/gate2" not in workflow
    assert "fetch-depth: 0" in workflow
    assert GATE0_WORKFLOW_PATH.read_bytes() == subprocess.check_output(
        ["git", "show", "HEAD:.github/workflows/gate0-broad-synthetic-regressions.yml"], cwd=REPO_ROOT
    )
    assert GATE2_WORKFLOW_PATH.read_bytes() == subprocess.check_output(
        ["git", "show", "HEAD:.github/workflows/gate2-receipt-report-regressions.yml"], cwd=REPO_ROOT
    )


def test_execution_receipt_requires_exact_interpreter_bound_results(monkeypatch) -> None:
    validator = _module()
    expected = _oracle_node_ids()
    workflow_sha = subprocess.check_output(["git", "hash-object", str(WORKFLOW_PATH)], cwd=REPO_ROOT, text=True).strip()
    checkout_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    checkout_tree_sha = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=REPO_ROOT, text=True).strip()
    _bind_workflow_blob(monkeypatch, validator, workflow_sha)
    receipt = {
        "workflow_path": ".github/workflows/canonical-history-regressions.yml",
        "repository": "Centaurioun/video-intelligence-pipeline",
        "canonical_base_sha": "bee314b92981b9ae7ea38d83fe2dbae120c474e4",
        "python_version": "3.14.9",
        "expected_nodeids": expected,
        "collected_nodeids": expected,
        "node_results": {node_id: "PASS" for node_id in expected},
        "workflow_sha": workflow_sha,
        "checkout_sha": checkout_sha,
        "checkout_tree_sha": checkout_tree_sha,
        "manifest_sha256": hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest(),
        "oracle_sha256": hashlib.sha256(ORACLE_PATH.read_bytes()).hexdigest(),
        "lockfile_sha256": hashlib.sha256((REPO_ROOT / "requirements/gate0.lock").read_bytes()).hexdigest(),
        **_dependency_facts(),
        "run_id": "1234",
        "job_id": "5678",
        "failures": 0,
        "errors": 0,
        "skips": 0,
        "deselected": 0,
        "executed_count": 33,
        "pytest_exit_code": 0,
        "junit_present": True,
        "junit_consistent": True,
        "collection_error": False,
        "runner_started": True,
        "event_name": "workflow_dispatch",
        "candidate_sha": checkout_sha,
    }
    result = validator.validate_execution_receipt(receipt, expected_python="3.14")
    assert result.disposition == "PASS", result.blockers

    receipt["workflow_sha"] = "f" * 40
    _bind_workflow_blob(monkeypatch, validator, receipt["workflow_sha"])
    mismatch = validator.validate_execution_receipt(receipt, expected_python="3.14")
    assert "working-tree workflow differs from checkout commit" in mismatch.blockers
    receipt["workflow_sha"] = workflow_sha
    _bind_workflow_blob(monkeypatch, validator, workflow_sha)

    for field, value in (
        ("collected_nodeids", expected[:-1]),
        ("node_results", {**receipt["node_results"], expected[0]: "SKIP"}),
        ("skips", 1),
        ("deselected", 1),
        ("failures", 1),
        ("errors", 1),
        ("pytest_exit_code", 1),
        ("workflow_sha", None),
        ("workflow_sha", "f" * 40),
        ("installed_dependencies_sha256", "0" * 64),
        ("workflow_path", ".github/workflows/gate0-broad-synthetic-regressions.yml"),
        ("repository", "Centaurioun/video-intelligence-pipeline-2"),
        ("junit_present", False),
        ("junit_consistent", False),
        ("collection_error", True),
        ("runner_started", False),
        ("executed_count", 32),
        ("run_id", None),
        ("installed_dependencies", [item for item in receipt["installed_dependencies"] if not item.startswith("pillow==")]),
    ):
        invalid = {**receipt, field: value}
        assert validator.validate_execution_receipt(invalid, expected_python="3.14").disposition != "PASS", field

    assert validator.validate_execution_receipt(receipt, expected_python="3.11").disposition != "PASS"


def test_execution_receipt_rejects_stale_pr_and_unexecuted_nodes(monkeypatch) -> None:
    validator = _module()
    expected = _oracle_node_ids()
    _bind_workflow_blob(monkeypatch, validator, subprocess.check_output(["git", "hash-object", str(WORKFLOW_PATH)], cwd=REPO_ROOT, text=True).strip())
    receipt = {
        "workflow_path": ".github/workflows/canonical-history-regressions.yml",
        "repository": "Centaurioun/video-intelligence-pipeline",
        "canonical_base_sha": "bee314b92981b9ae7ea38d83fe2dbae120c474e4",
        "python_version": "3.11.15",
        "expected_nodeids": expected,
        "collected_nodeids": expected,
        "node_results": {node_id: "PASS" for node_id in expected},
        "workflow_sha": subprocess.check_output(["git", "hash-object", str(WORKFLOW_PATH)], cwd=REPO_ROOT, text=True).strip(),
        "checkout_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip(),
        "checkout_tree_sha": subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=REPO_ROOT, text=True).strip(),
        "manifest_sha256": hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest(),
        "oracle_sha256": hashlib.sha256(ORACLE_PATH.read_bytes()).hexdigest(),
        "lockfile_sha256": hashlib.sha256((REPO_ROOT / "requirements/gate0.lock").read_bytes()).hexdigest(),
        **_dependency_facts(),
        "run_id": "1234", "job_id": "5678", "failures": 0, "errors": 0,
        "skips": 0, "deselected": 0, "executed_count": 33, "pytest_exit_code": 0,
        "junit_present": True, "junit_consistent": True, "collection_error": False,
        "runner_started": True, "event_name": "pull_request",
        "pr_base_sha": "a" * 40, "pr_head_sha": "b" * 40, "candidate_sha": "b" * 40,
        "pr_merge_sha": "c" * 40,
    }
    result = validator.validate_execution_receipt(receipt, expected_python="3.11")
    assert result.disposition == "BLOCKED"
    assert "stale or mismatched PR base SHA" in result.blockers
    assert "PR merge checkout identity mismatch" in result.blockers


def test_run_identity_accepts_exact_post_task1_main_base(tmp_path: Path, monkeypatch) -> None:
    validator = _module()
    root, head_sha, merge_sha, tree_sha = _synthetic_pr_merge(tmp_path)
    _write_pull_request_event(tmp_path, _pull_request_event(head_sha), monkeypatch)
    monkeypatch.setenv("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA", merge_sha)
    receipt = {
        "event_name": "pull_request", "run_id": "1234",
        "pr_number": 265,
        "pr_base_repository": "Centaurioun/video-intelligence-pipeline", "pr_base_ref": "main",
        "pr_base_sha": EXPECTED_POST_TASK1_MAIN_SHA,
        "pr_head_repository": "Centaurioun/video-intelligence-pipeline",
        "pr_head_ref": "codex/canonical-history-task2-20261105",
        "pr_head_sha": head_sha, "candidate_sha": head_sha,
        "pr_merge_sha": merge_sha, "checkout_sha": merge_sha, "checkout_tree_sha": tree_sha,
    }

    assert validator._validate_run_identity(receipt, root) == []


def _pull_request_event(head_sha: str, *, base_sha: str = EXPECTED_POST_TASK1_MAIN_SHA) -> dict[str, Any]:
    return {
        "number": 265,
        "pull_request": {
            "base": {
                "sha": base_sha,
                "ref": "main",
                "repo": {"full_name": "Centaurioun/video-intelligence-pipeline"},
            },
            "head": {
                "sha": head_sha,
                "ref": "codex/canonical-history-task2-20261105",
                "repo": {"full_name": "Centaurioun/video-intelligence-pipeline"},
            },
        },
    }


def _write_pull_request_event(tmp_path: Path, payload: dict[str, Any], monkeypatch) -> None:
    event_path = tmp_path / "pull_request_event.json"
    event_path.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    monkeypatch.setenv("GITHUB_RUN_ID", "1234")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("pr_number", 264),
        ("pr_base_repository", "attacker/fork"),
        ("pr_base_ref", "codex/canonical-history-task1-20261105"),
        ("pr_head_repository", "attacker/fork"),
        ("pr_head_ref", "attacker-branch"),
    ],
)
def test_run_identity_rejects_forged_pull_request_context(
    field: str, value: Any, tmp_path: Path, monkeypatch
) -> None:
    validator = _module()
    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    _write_pull_request_event(tmp_path, _pull_request_event(head_sha), monkeypatch)
    receipt = {
        "event_name": "pull_request",
        "run_id": "1234",
        "pr_number": 265,
        "pr_base_repository": "Centaurioun/video-intelligence-pipeline",
        "pr_base_ref": "main",
        "pr_base_sha": EXPECTED_POST_TASK1_MAIN_SHA,
        "pr_head_repository": "Centaurioun/video-intelligence-pipeline",
        "pr_head_ref": "codex/canonical-history-task2-20261105",
        "pr_head_sha": head_sha,
        "candidate_sha": head_sha,
        "pr_merge_sha": head_sha,
        "checkout_sha": head_sha,
    }
    receipt[field] = value

    blockers = validator._validate_run_identity(receipt, REPO_ROOT)

    assert "pull_request receipt differs from GitHub event identity" in blockers


def _synthetic_pr_merge(tmp_path: Path, *, reverse_parents: bool = False) -> tuple[Path, str, str, str]:
    root = tmp_path / ("pr-merge-reversed" if reverse_parents else "pr-merge")
    root.mkdir()
    subprocess.run(["git", "init", "--quiet", str(root)], check=True, capture_output=True)
    for revision in (EXPECTED_POST_TASK1_MAIN_SHA, "5acfc076287555d669de7da9ccb044d48c132301"):
        subprocess.run(
            ["git", "-C", str(root), "fetch", "--quiet", "--no-tags", str(REPO_ROOT), revision],
            check=True,
            capture_output=True,
        )
    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    subprocess.run(
        ["git", "-C", str(root), "fetch", "--quiet", "--no-tags", str(REPO_ROOT), head_sha],
        check=True,
        capture_output=True,
    )
    subprocess.run(["git", "-C", str(root), "config", "user.name", "Receipt Fixture"], check=True)
    subprocess.run(["git", "-C", str(root), "config", "user.email", "receipt-fixture@example.invalid"], check=True)
    tree_sha = subprocess.check_output(["git", "-C", str(root), "rev-parse", f"{head_sha}^{{tree}}"], text=True).strip()
    parents = (head_sha, EXPECTED_POST_TASK1_MAIN_SHA) if reverse_parents else (EXPECTED_POST_TASK1_MAIN_SHA, head_sha)
    merge_sha = subprocess.check_output(
        ["git", "-C", str(root), "commit-tree", tree_sha, "-p", parents[0], "-p", parents[1], "-m", "synthetic pull request merge"],
        text=True,
        env={**os.environ, "GIT_AUTHOR_NAME": "Receipt Fixture", "GIT_AUTHOR_EMAIL": "receipt-fixture@example.invalid", "GIT_COMMITTER_NAME": "Receipt Fixture", "GIT_COMMITTER_EMAIL": "receipt-fixture@example.invalid"},
    ).strip()
    return root, head_sha, merge_sha, tree_sha


@pytest.mark.parametrize("reverse_parents", [False, True])
def test_run_identity_checks_actual_pull_request_merge_parents(
    reverse_parents: bool, tmp_path: Path, monkeypatch
) -> None:
    validator = _module()
    root, head_sha, merge_sha, tree_sha = _synthetic_pr_merge(tmp_path, reverse_parents=reverse_parents)
    _write_pull_request_event(tmp_path, _pull_request_event(head_sha), monkeypatch)
    monkeypatch.setenv("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA", merge_sha)
    receipt = {
        "event_name": "pull_request",
        "run_id": "1234",
        "pr_number": 265,
        "pr_base_repository": "Centaurioun/video-intelligence-pipeline",
        "pr_base_ref": "main",
        "pr_base_sha": EXPECTED_POST_TASK1_MAIN_SHA,
        "pr_head_repository": "Centaurioun/video-intelligence-pipeline",
        "pr_head_ref": "codex/canonical-history-task2-20261105",
        "pr_head_sha": head_sha,
        "candidate_sha": head_sha,
        "pr_merge_sha": merge_sha,
        "checkout_sha": merge_sha,
        "checkout_tree_sha": tree_sha,
    }

    blockers = validator._validate_run_identity(receipt, root)

    if reverse_parents:
        assert "PR merge commit parents do not match base and head" in blockers
    else:
        assert blockers == []


def test_run_identity_rejects_reused_stale_base_receipt(tmp_path: Path, monkeypatch) -> None:
    validator = _module()
    root, head_sha, merge_sha, tree_sha = _synthetic_pr_merge(tmp_path)
    old_base = "5acfc076287555d669de7da9ccb044d48c132301"
    _write_pull_request_event(tmp_path, _pull_request_event(head_sha, base_sha=old_base), monkeypatch)
    monkeypatch.setenv("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA", merge_sha)
    receipt = {
        "event_name": "pull_request", "run_id": "1234",
        "pr_number": 265,
        "pr_base_repository": "Centaurioun/video-intelligence-pipeline", "pr_base_ref": "main",
        "pr_base_sha": old_base,
        "pr_head_repository": "Centaurioun/video-intelligence-pipeline",
        "pr_head_ref": "codex/canonical-history-task2-20261105",
        "pr_head_sha": head_sha, "candidate_sha": head_sha,
        "pr_merge_sha": merge_sha, "checkout_sha": merge_sha, "checkout_tree_sha": tree_sha,
    }

    blockers = validator._validate_run_identity(receipt, root)

    assert "stale or mismatched PR base SHA" in blockers


@pytest.mark.parametrize(
    ("field", "value", "expected_blocker"),
    [
        ("checkout_sha", "5acfc076287555d669de7da9ccb044d48c132301", "PR merge checkout identity mismatch"),
        ("checkout_tree_sha", "f" * 40, "PR merge checkout tree identity mismatch"),
    ],
)
def test_run_identity_rejects_wrong_checkout_identity(
    field: str, value: str, expected_blocker: str, tmp_path: Path, monkeypatch
) -> None:
    validator = _module()
    root, head_sha, merge_sha, tree_sha = _synthetic_pr_merge(tmp_path)
    _write_pull_request_event(tmp_path, _pull_request_event(head_sha), monkeypatch)
    monkeypatch.setenv("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA", merge_sha)
    receipt = {
        "event_name": "pull_request", "run_id": "1234",
        "pr_number": 265,
        "pr_base_repository": "Centaurioun/video-intelligence-pipeline", "pr_base_ref": "main",
        "pr_base_sha": EXPECTED_POST_TASK1_MAIN_SHA,
        "pr_head_repository": "Centaurioun/video-intelligence-pipeline",
        "pr_head_ref": "codex/canonical-history-task2-20261105",
        "pr_head_sha": head_sha, "candidate_sha": head_sha,
        "pr_merge_sha": merge_sha, "checkout_sha": merge_sha, "checkout_tree_sha": tree_sha,
    }
    receipt[field] = value

    blockers = validator._validate_run_identity(receipt, root)

    assert expected_blocker in blockers


def test_run_identity_rejects_reused_workflow_run_id(tmp_path: Path, monkeypatch) -> None:
    validator = _module()
    root, head_sha, merge_sha, tree_sha = _synthetic_pr_merge(tmp_path)
    _write_pull_request_event(tmp_path, _pull_request_event(head_sha), monkeypatch)
    monkeypatch.setenv("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA", merge_sha)
    monkeypatch.setenv("GITHUB_RUN_ID", "9876")
    receipt = {
        "event_name": "pull_request", "run_id": "1234",
        "pr_number": 265,
        "pr_base_repository": "Centaurioun/video-intelligence-pipeline", "pr_base_ref": "main",
        "pr_base_sha": EXPECTED_POST_TASK1_MAIN_SHA,
        "pr_head_repository": "Centaurioun/video-intelligence-pipeline",
        "pr_head_ref": "codex/canonical-history-task2-20261105",
        "pr_head_sha": head_sha, "candidate_sha": head_sha,
        "pr_merge_sha": merge_sha, "checkout_sha": merge_sha, "checkout_tree_sha": tree_sha,
    }

    blockers = validator._validate_run_identity(receipt, root)

    assert "receipt run ID does not match current GitHub run" in blockers


@pytest.mark.parametrize("field", ["pr_base_sha", "pr_merge_sha"])
def test_run_identity_blocks_non_string_object_ids_without_crashing(
    field: str, tmp_path: Path, monkeypatch
) -> None:
    validator = _module()
    root, head_sha, merge_sha, tree_sha = _synthetic_pr_merge(tmp_path)
    _write_pull_request_event(tmp_path, _pull_request_event(head_sha), monkeypatch)
    monkeypatch.setenv("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA", merge_sha)
    receipt = {
        "event_name": "pull_request", "run_id": "1234",
        "pr_number": 265,
        "pr_base_repository": "Centaurioun/video-intelligence-pipeline", "pr_base_ref": "main",
        "pr_base_sha": EXPECTED_POST_TASK1_MAIN_SHA,
        "pr_head_repository": "Centaurioun/video-intelligence-pipeline",
        "pr_head_ref": "codex/canonical-history-task2-20261105",
        "pr_head_sha": head_sha, "candidate_sha": head_sha,
        "pr_merge_sha": merge_sha, "checkout_sha": merge_sha, "checkout_tree_sha": tree_sha,
    }
    receipt[field] = 7

    blockers = validator._validate_run_identity(receipt, root)

    assert f"{field} missing or malformed" in blockers


def test_runner_receipt_copies_github_pull_request_identity(tmp_path: Path, monkeypatch) -> None:
    runner = _runner_module()
    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    merge_sha = "d" * 40
    _write_pull_request_event(tmp_path, _pull_request_event(head_sha), monkeypatch)
    monkeypatch.setenv("GITHUB_REPOSITORY", "Centaurioun/video-intelligence-pipeline")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "pull_request")
    monkeypatch.setenv("GITHUB_EVENT_PULL_REQUEST_BASE_SHA", EXPECTED_POST_TASK1_MAIN_SHA)
    monkeypatch.setenv("GITHUB_EVENT_PULL_REQUEST_HEAD_SHA", head_sha)
    monkeypatch.setenv("GITHUB_EVENT_PULL_REQUEST_MERGE_SHA", merge_sha)
    monkeypatch.setattr(runner, "_github_job_id", lambda: "5678")

    receipt = runner._metadata(REPO_ROOT, "3.11.15")

    assert receipt["pr_number"] == 265
    assert receipt["pr_base_repository"] == "Centaurioun/video-intelligence-pipeline"
    assert receipt["pr_base_ref"] == "main"
    assert receipt["pr_base_sha"] == EXPECTED_POST_TASK1_MAIN_SHA
    assert receipt["pr_head_repository"] == "Centaurioun/video-intelligence-pipeline"
    assert receipt["pr_head_ref"] == "codex/canonical-history-task2-20261105"
    assert receipt["pr_head_sha"] == head_sha
    assert receipt["pr_merge_sha"] == merge_sha


def test_execution_receipt_rejects_missing_or_duplicate_node_ids() -> None:
    validator = _module()
    expected = _oracle_node_ids()
    assert validator.validate_execution_receipt({"expected_nodeids": expected[:-1]}, expected_python="3.11").disposition != "PASS"
    assert validator.validate_execution_receipt({"collected_nodeids": [*expected, expected[0]]}, expected_python="3.11").disposition != "PASS"
    assert validator.validate_execution_receipt({"installed_dependencies": ["pytest==8.3.3", "pytest==8.3.3"]}, expected_python="3.11").disposition != "PASS"


def test_execution_receipt_rejects_missing_receipt_and_pr_head_mismatch(monkeypatch) -> None:
    validator = _module()
    assert validator.validate_execution_receipt(None, expected_python="3.11").disposition == "BLOCKED"
    expected = _oracle_node_ids()
    _bind_workflow_blob(monkeypatch, validator, subprocess.check_output(["git", "hash-object", str(WORKFLOW_PATH)], cwd=REPO_ROOT, text=True).strip())
    receipt = {
        "workflow_path": ".github/workflows/canonical-history-regressions.yml",
        "repository": "Centaurioun/video-intelligence-pipeline", "python_version": "3.11.15",
        "canonical_base_sha": "bee314b92981b9ae7ea38d83fe2dbae120c474e4",
        "expected_nodeids": expected, "collected_nodeids": expected,
        "node_results": {node_id: "PASS" for node_id in expected},
        "workflow_sha": subprocess.check_output(["git", "hash-object", str(WORKFLOW_PATH)], cwd=REPO_ROOT, text=True).strip(),
        "checkout_sha": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip(),
        "checkout_tree_sha": subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=REPO_ROOT, text=True).strip(),
        "manifest_sha256": hashlib.sha256(MANIFEST_PATH.read_bytes()).hexdigest(),
        "oracle_sha256": hashlib.sha256(ORACLE_PATH.read_bytes()).hexdigest(),
        "lockfile_sha256": hashlib.sha256((REPO_ROOT / "requirements/gate0.lock").read_bytes()).hexdigest(),
        **_dependency_facts(),
        "run_id": "1234", "job_id": "5678", "failures": 0, "errors": 0, "skips": 0,
        "deselected": 0, "executed_count": 33, "pytest_exit_code": 0, "junit_present": True,
        "junit_consistent": True, "collection_error": False, "runner_started": True,
        "event_name": "pull_request", "pr_base_sha": EXPECTED_POST_TASK1_MAIN_SHA,
        "pr_head_sha": "a" * 40, "candidate_sha": "b" * 40, "pr_merge_sha": "c" * 40,
    }
    result = validator.validate_execution_receipt(receipt, expected_python="3.11")
    assert "stale or mismatched PR base SHA" not in result.blockers
    assert "PR head and candidate SHA mismatch" in result.blockers


def test_runner_blocks_replaced_missing_object_before_pytest(tmp_path: Path, monkeypatch) -> None:
    runner = _runner_module()
    validator = sys.modules["validate_canonical_history_manifest"]
    fixture_root, commit = _git_fixture_commit(tmp_path)
    missing_oid = "f" * 40
    subprocess.run(
        ["git", "-C", str(fixture_root), "update-ref", f"refs/replace/{missing_oid}", commit],
        check=True,
        capture_output=True,
    )
    monkeypatch.setattr(validator, "EXPECTED_GIT_OBJECTS", {missing_oid: "commit"})

    def validate_replaced_dependency(_manifest, _repo_root):
        validator._validate_git_objects(fixture_root, [{"object_id": missing_oid, "object_type": "commit"}])
        return []

    pytest_was_run = False

    def record_pytest_invocation(_execution):
        nonlocal pytest_was_run
        pytest_was_run = True

    monkeypatch.setattr(runner, "validate_manifest", validate_replaced_dependency)
    monkeypatch.setattr(runner, "_run_selected_nodes", record_pytest_invocation)
    junit = tmp_path / "blocked" / "canonical-history-junit.xml"
    receipt_path = tmp_path / "blocked" / "canonical-history-receipt.json"

    status = runner.execute(REPO_ROOT, MANIFEST_PATH, junit, receipt_path)

    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert status == 2
    assert pytest_was_run is False
    assert receipt["disposition"] == "BLOCKED"
    assert receipt["runner_started"] is False
    assert "manifest/dependency preflight failed" in receipt["blockers"][0]
    assert ET_parse(junit).get("tests") == "0"


def test_runner_writes_blocked_receipt_and_junit_before_pytest_on_dependency_failure(tmp_path: Path, monkeypatch) -> None:
    runner = _runner_module()
    monkeypatch.setenv("CANONICAL_HISTORY_INSTALL_OUTCOME", "failure")
    junit = tmp_path / "canonical-history-junit.xml"
    receipt = tmp_path / "canonical-history-receipt.json"
    status = runner.execute(REPO_ROOT, MANIFEST_PATH, junit, receipt)
    payload = json.loads(receipt.read_text(encoding="utf-8"))
    assert status != 0
    assert payload["disposition"] == "BLOCKED"
    assert payload["runner_started"] is False
    assert "pytest was not invoked" in payload["blockers"][0]
    assert junit.is_file()
    assert ET_parse(junit).get("tests") == "0"


def test_runner_keeps_failed_pytest_execution_blocked(tmp_path: Path, monkeypatch) -> None:
    runner = _runner_module()
    original_run = subprocess.run

    def run(args, *positional, **options):
        if args[:3] == [sys.executable, "-m", "pytest"] and "--version" in args:
            return subprocess.CompletedProcess(args, 0, stdout="pytest 8.3.3\n", stderr="")
        if args[:3] == [sys.executable, "-m", "pytest"]:
            return subprocess.CompletedProcess(args, 1, stdout="", stderr="test failure")
        return original_run(args, *positional, **options)

    monkeypatch.setattr(runner.subprocess, "run", run)
    monkeypatch.setenv("CANONICAL_HISTORY_INSTALL_OUTCOME", "success")
    junit = tmp_path / "failed-run" / "canonical-history-junit.xml"
    receipt_path = tmp_path / "failed-run" / "canonical-history-receipt.json"

    status = runner.execute(REPO_ROOT, MANIFEST_PATH, junit, receipt_path)

    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert status != 0
    assert receipt["expected_nodeids"] == _oracle_node_ids()
    assert receipt["runner_started"] is True
    assert receipt["pytest_exit_code"] == 1
    assert receipt["disposition"] == "BLOCKED"
    assert receipt["junit_consistent"] is False


def test_pytest_plugin_preserves_collection_and_phase_failures() -> None:
    plugin = _plugin_module().CanonicalHistoryPlugin()
    node_id = "tests/example.py::test_example"
    plugin.pytest_collection_finish(SimpleNamespace(items=[SimpleNamespace(nodeid=node_id)]))
    plugin.pytest_deselected([object(), object()])
    plugin.pytest_collectreport(SimpleNamespace(failed=True))

    reports = (
        SimpleNamespace(nodeid=node_id, when="call", passed=True, skipped=False, failed=False),
        SimpleNamespace(nodeid=node_id, when="teardown", passed=False, skipped=False, failed=True),
    )
    for report in reports:
        plugin.pytest_runtest_logreport(report)

    assert plugin.collected == [node_id]
    assert plugin.results == {node_id: "ERROR"}
    assert plugin.deselected == 2
    assert plugin.collection_error is True


@pytest.mark.parametrize(
    ("phase", "passed", "skipped", "failed", "expected"),
    (
        ("call", True, False, False, "PASS"),
        ("call", False, True, False, "SKIP"),
        ("call", False, False, True, "FAIL"),
        ("setup", False, True, False, "SKIP"),
        ("setup", False, False, True, "ERROR"),
        ("teardown", False, False, True, "ERROR"),
    ),
)
def test_pytest_plugin_maps_each_report_phase_to_its_outcome(
    phase: str, passed: bool, skipped: bool, failed: bool, expected: str
) -> None:
    plugin = _plugin_module().CanonicalHistoryPlugin()
    node_id = "tests/example.py::test_example"

    plugin.pytest_runtest_logreport(
        SimpleNamespace(nodeid=node_id, when=phase, passed=passed, skipped=skipped, failed=failed)
    )

    assert plugin.results == {node_id: expected}


def test_junit_parser_rejects_missing_malformed_and_incomplete_reports(tmp_path: Path) -> None:
    runner = _runner_module()
    missing = runner._parse_junit(tmp_path / "missing.xml")
    assert missing == (False, {}, 0, 0, 0, False)

    malformed_path = tmp_path / "malformed.xml"
    malformed_path.write_text("<testsuite>", encoding="utf-8")
    malformed = runner._parse_junit(malformed_path)
    assert malformed == (False, {}, 0, 0, 0, False)

    node_ids = _oracle_node_ids()
    entries = []
    for node_id in node_ids:
        test_path, name = node_id.split("::", 1)
        classname = test_path.removesuffix(".py").replace("/", ".")
        entries.append(f'<testcase classname="{classname}" name="{name}" />')
    incomplete_path = tmp_path / "incomplete-summary.xml"
    incomplete_path.write_text(
        f'<testsuite tests="33" failures="0" errors="0">{"".join(entries)}</testsuite>',
        encoding="utf-8",
    )
    present, results, failures, errors, skips, consistent = runner._parse_junit(incomplete_path)
    assert present is True
    assert len(results) == 33
    assert (failures, errors, skips, consistent) == (0, 0, 0, False)


def ET_parse(path: Path):
    import xml.etree.ElementTree as ET

    return ET.parse(path).getroot()


def test_junit_node_results_are_reconciled_by_exact_node_id(tmp_path: Path) -> None:
    runner = _runner_module()
    node_ids = _oracle_node_ids()
    entries = []
    for node_id in node_ids:
        test_path, name = node_id.split("::", 1)
        classname = test_path.removesuffix(".py").replace("/", ".")
        entries.append(f'<testcase classname="{classname}" name="{name}" />')
    junit = tmp_path / "results.xml"
    junit.write_text(
        f'<testsuite tests="33" failures="0" errors="0" skipped="0">{"".join(entries)}</testsuite>',
        encoding="utf-8",
    )
    present, results, failures, errors, skips, consistent = runner._parse_junit(junit)
    assert present and results == {node_id: "PASS" for node_id in node_ids}
    assert (failures, errors, skips, consistent) == (0, 0, 0, True)
    junit.write_text(
        f'<testsuite tests="34" failures="0" errors="0" skipped="0">{"".join(entries)}{entries[0]}</testsuite>',
        encoding="utf-8",
    )
    present, results, failures, errors, skips, consistent = runner._parse_junit(junit)
    assert present and not consistent
    junit.write_text(
        f'<testsuite tests="33" failures="1" errors="0" skipped="0">{"".join(entries)}</testsuite>',
        encoding="utf-8",
    )
    present, results, failures, errors, skips, consistent = runner._parse_junit(junit)
    assert present and not consistent
    junit.write_text(
        f'<testsuite tests="33" failures="0" errors="0" skipped="1">{"".join(entries[:-1])}{entries[-1].replace(" />", "><skipped /></testcase>")}</testsuite>',
        encoding="utf-8",
    )
    present, results, failures, errors, skips, consistent = runner._parse_junit(junit)
    assert present and results[node_ids[-1]] == "SKIP" and skips == 1 and consistent
