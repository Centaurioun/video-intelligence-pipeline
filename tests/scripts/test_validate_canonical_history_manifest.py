from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "validate_canonical_history_manifest.py"
MANIFEST_PATH = REPO_ROOT / "docs" / "testing" / "POST_MEGA17_CANONICAL_HISTORY_TEST_MANIFEST.json"
ORACLE_PATH = REPO_ROOT / "tests" / "contracts" / "canonical_history_expected_nodeids.json"
EXPECTED_ORACLE_SHA256 = "8248fbf704f0ebba5e877a26106ab9e8b77a9b7a92fd5695a7f4e2820002b016"


def _module():
    if not SCRIPT_PATH.is_file():
        pytest.fail("canonical history validator CLI has not been implemented")
    spec = importlib.util.spec_from_file_location("canonical_history_manifest_validator", SCRIPT_PATH)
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
