from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from vip_runtime.build_release import ReleaseBuildError, build_release


def git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)
    return result.stdout.strip()


def fixture_repo(root: Path) -> tuple[str, str]:
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "user.name", "Test")
    for name, content in {
        "src/vip_fvs/mcp_server.py": "MCP = True\n",
        "src/vip_fvs/bridge.py": "BRIDGE = True\n",
        "src/gate0/canonical_json.py": "def canonical(): return True\n",
        "src/gate3/authority.py": "AUTHORITY = True\n",
        "experiments/persistent_local_index/__init__.py": "\n",
        "scripts/vip_runtime/launch.py": "print('launcher')\n",
        "scripts/vip_runtime/runtime_release.py": "RELEASE = True\n",
        "scripts/vip_runtime/launchers/vip-runtime.sh": "#!/bin/sh\n",
        "schemas/gate0/config.json": "{}\n",
        "config/runtime/eg2-mps-py313-darwin-arm64-v2.json": "{}\n",
        "requirements/vip04-mcp.lock": "mcp==0\n",
        "requirements/vip04-mcp.in": "mcp==0\n",
        "requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock": "torch==0\n",
        "src/vip_fvs/fixtures/secret.py": "DO_NOT_SHIP = True\n",
        "src/vip_fvs/tests/test_only.py": "DO_NOT_SHIP = True\n",
        "tests/private.json": "{}\n",
        "video.mp4": "not media\n",
    }.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "fixture")
    return git(root, "rev-parse", "HEAD"), git(root, "rev-parse", "HEAD^{tree}")


def test_release_reads_exact_commit_and_hashes_files(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    commit, tree = fixture_repo(repo)
    (repo / "src/vip_fvs/mcp_server.py").write_text("WORKTREE CONTENT\n", encoding="utf-8")

    manifest = build_release(repo, commit, tree, tmp_path / "release")

    shipped = tmp_path / "release/application/src/vip_fvs/mcp_server.py"
    assert shipped.read_text(encoding="utf-8") == "MCP = True\n"
    assert manifest["source_commit"] == commit
    assert manifest["source_tree"] == tree
    assert manifest["files"]["application/src/vip_fvs/mcp_server.py"] == hashlib.sha256(b"MCP = True\n").hexdigest()
    assert "application/src/vip_fvs/fixtures/secret.py" not in manifest["files"]
    assert "application/src/vip_fvs/tests/test_only.py" not in manifest["files"]


def test_same_commit_has_byte_identical_manifest(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    commit, tree = fixture_repo(repo)
    first = build_release(repo, commit, tree, tmp_path / "one")
    second = build_release(repo, commit, tree, tmp_path / "two")
    assert first == second
    assert (tmp_path / "one/release-manifest.json").read_bytes() == (tmp_path / "two/release-manifest.json").read_bytes()


def test_source_tree_mismatch_does_not_create_destination(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    commit, _ = fixture_repo(repo)
    destination = tmp_path / "release"
    with pytest.raises(ReleaseBuildError, match="source tree mismatch"):
        build_release(repo, commit, "0" * 40, destination)
    assert not destination.exists()


def test_nonempty_destination_remains_untouched(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    commit, tree = fixture_repo(repo)
    destination = tmp_path / "release"
    destination.mkdir()
    sentinel = destination / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")
    with pytest.raises(ReleaseBuildError, match="destination"):
        build_release(repo, commit, tree, destination)
    assert sentinel.read_text(encoding="utf-8") == "keep"


def test_file_inventory_is_sorted(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    commit, tree = fixture_repo(repo)
    manifest = build_release(repo, commit, tree, tmp_path / "release")
    assert list(manifest["files"]) == sorted(manifest["files"])
    assert json.loads((tmp_path / "release/release-manifest.json").read_text()) == manifest


def test_credential_like_source_is_rejected(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    commit, tree = fixture_repo(repo)
    target = repo / "src/vip_fvs/credential.py"
    synthetic_token = "sk" + "-" + ("1" * 30)
    target.write_text(f"TOKEN = '{synthetic_token}'\n", encoding="utf-8")
    git(repo, "add", "src/vip_fvs/credential.py")
    git(repo, "commit", "-qm", "add credential fixture")
    commit = git(repo, "rev-parse", "HEAD")
    tree = git(repo, "rev-parse", "HEAD^{tree}")

    with pytest.raises(ReleaseBuildError, match="credential-like material"):
        build_release(repo, commit, tree, tmp_path / "release")
