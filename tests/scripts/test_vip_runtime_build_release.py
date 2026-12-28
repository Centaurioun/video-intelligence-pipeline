from __future__ import annotations

from collections.abc import Iterable
import hashlib
import json
import re
import subprocess
from pathlib import Path

import pytest

from vip_runtime.build_release import ALLOWLIST_EXACT, ReleaseBuildError, build_release
from vip_runtime.runtime_release import _locked_dependencies

REPO_ROOT = Path(__file__).resolve().parents[2]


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


def _child_values(value: object) -> Iterable[object]:
    if isinstance(value, dict):
        return value.values()
    if isinstance(value, list):
        return value
    return ()


def _iter_requirement_paths(value: object) -> list[str]:
    if isinstance(value, str) and value.endswith((".in", ".lock")):
        return [value]
    paths: list[str] = []
    for item in _child_values(value):
        paths.extend(_iter_requirement_paths(item))
    return paths


def _parse_logical_lock_entries(lock_path: Path) -> list[str]:
    entries: list[str] = []
    buffer: list[str] = []
    for raw_line in lock_path.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            if buffer:
                entries.append(" ".join(buffer))
                buffer = []
            continue
        if stripped.endswith("\\"):
            buffer.append(stripped[:-1].rstrip())
        else:
            buffer.append(stripped)
            entries.append(" ".join(buffer))
            buffer = []
    if buffer:
        entries.append(" ".join(buffer))
    return entries


def test_runtime_config_and_allowlist_requirement_paths_exist() -> None:
    runtime_config_path = REPO_ROOT / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json"
    runtime_config = json.loads(runtime_config_path.read_text(encoding="utf-8"))
    assert runtime_config["runtime"].get("direct_requirements") is None

    config_req_paths = _iter_requirement_paths(runtime_config)
    assert config_req_paths, "Expected at least one .in/.lock reference in EG2 runtime config"
    for rel_path in config_req_paths:
        target = REPO_ROOT / rel_path
        assert target.parent == REPO_ROOT / "requirements", f"Expected path under requirements/: {rel_path}"
        assert target.is_file(), f"Dangling requirement path in runtime config: {rel_path}"

    allowlist_req_paths = [
        path for path in ALLOWLIST_EXACT if path.startswith("requirements/") or path.endswith((".in", ".lock"))
    ]
    assert allowlist_req_paths, "Expected requirement files in ALLOWLIST_EXACT"
    assert "requirements/vip-eg2-mps-py313-darwin-arm64-v2.in" not in ALLOWLIST_EXACT
    for rel_path in allowlist_req_paths:
        target = REPO_ROOT / rel_path
        assert target.parent == REPO_ROOT / "requirements", f"Expected path under requirements/: {rel_path}"
        assert target.is_file(), f"Dangling requirement path in ALLOWLIST_EXACT: {rel_path}"


def test_non_frozen_lockfiles_have_sha256_hashes_and_parse_cleanly() -> None:
    requirements_dir = REPO_ROOT / "requirements"
    non_frozen_locks = sorted(
        path for path in requirements_dir.glob("*.lock") if path.name != "gate0.lock"
    )
    lock_names = {path.name for path in non_frozen_locks}
    assert {
        "ci-synthetic.lock",
        "vip-eg2-mps-py313-darwin-arm64-v2.lock",
        "vip04-mcp.lock",
    }.issubset(lock_names)

    parsed_by_lock: dict[str, dict[str, str]] = {}
    for lock_path in non_frozen_locks:
        entries = _parse_logical_lock_entries(lock_path)
        assert entries, f"Lockfile is empty: {lock_path.name}"
        pinned: dict[str, str] = {}
        for entry in entries:
            pin_match = re.match(r"^([A-Za-z0-9_.-]+)==([^\s;]+)", entry)
            assert pin_match is not None, f"Unexpected non-pinned entry in {lock_path.name}: {entry}"
            hashes = re.findall(r"--hash=sha256:[0-9a-f]{64}", entry)
            assert hashes, f"Missing --hash=sha256 digest for {pin_match.group(0)} in {lock_path.name}"
            normalized = re.sub(r"[-_.]+", "-", pin_match.group(1)).lower()
            pinned[normalized] = pin_match.group(2)
        parsed_by_lock[lock_path.name] = pinned

    assert len(parsed_by_lock["vip04-mcp.lock"]) == 28

    locked = _locked_dependencies(REPO_ROOT)
    locked_map = {item["distribution"]: item["version"] for item in locked}
    for name in parsed_by_lock["vip04-mcp.lock"]:
        assert name in locked_map, f"Missing MCP lock distribution in _locked_dependencies: {name}"
    assert locked_map["mcp"] == parsed_by_lock["vip04-mcp.lock"]["mcp"]
    assert locked_map["mcp-types"] == parsed_by_lock["vip04-mcp.lock"]["mcp-types"]
    for name, version in parsed_by_lock["vip-eg2-mps-py313-darwin-arm64-v2.lock"].items():
        assert locked_map.get(name) == version, f"EG2 lock version mismatch for {name}"

