from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from vip_runtime.build_release import ALLOWLIST_EXACT, ReleaseBuildError, build_release
from vip_runtime.runtime_release import _locked_dependencies

REPO_ROOT = Path(__file__).resolve().parents[2]
_PIN_RE = re.compile(r"^\s*([A-Za-z0-9_.-]+)==([^\\\s;]+)")
_HASH_RE = re.compile(r"^\s*--hash=sha256:([0-9a-f]{64})(?:\s*\\)?\s*$")


def git(root: Path, *args: str) -> str:
    # Temporary fixture commits must not invoke a developer's signing agent or hooks.
    result = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True,
        env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull},
    )
    return result.stdout.strip()


def fixture_repo(root: Path, *, include_eg2_input: bool = True) -> tuple[str, str]:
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
        "requirements/vip-eg2-mps-py313-darwin-arm64-v2.in": "torch==0\n",
        "requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock": "torch==0\n",
        "src/vip_fvs/fixtures/secret.py": "DO_NOT_SHIP = True\n",
        "src/vip_fvs/tests/test_only.py": "DO_NOT_SHIP = True\n",
        "tests/private.json": "{}\n",
        "video.mp4": "not media\n",
    }.items():
        if not include_eg2_input and name == "requirements/vip-eg2-mps-py313-darwin-arm64-v2.in":
            continue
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
    assert os.access(tmp_path / "release/launchers/vip-runtime.sh", os.X_OK)
    assert not os.access(shipped, os.X_OK)
    assert shipped.read_text(encoding="utf-8") == "MCP = True\n"
    assert manifest["source_commit"] == commit
    assert manifest["source_tree"] == tree
    assert manifest["files"]["application/src/vip_fvs/mcp_server.py"] == hashlib.sha256(b"MCP = True\n").hexdigest()
    assert "application/requirements/vip-eg2-mps-py313-darwin-arm64-v2.in" in manifest["files"]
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


def test_missing_eg2_direct_requirements_fails_release_build(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    commit, tree = fixture_repo(repo, include_eg2_input=False)

    with pytest.raises(ReleaseBuildError, match="vip-eg2-mps-py313-darwin-arm64-v2.in"):
        build_release(repo, commit, tree, tmp_path / "release")


def _normalize_dist(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _parse_pinned_versions(path: Path) -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _PIN_RE.match(line)
        if match:
            pins[_normalize_dist(match.group(1))] = match.group(2)
    return pins


def _parse_lockfile_hashes(path: Path) -> dict[str, list[str]]:
    """Parse pinned packages and their associated --hash=sha256: digests."""
    entries: dict[str, list[str]] = {}
    current_pkg: str | None = None
    in_continuation = False
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            if not in_continuation:
                current_pkg = None
            continue
        if in_continuation:
            hash_match = _HASH_RE.match(raw_line)
            assert hash_match, f"{path.name}: expected --hash=sha256: continuation line, got: {raw_line!r}"
            assert current_pkg is not None
            entries[current_pkg].append(hash_match.group(1))
            in_continuation = stripped.endswith("\\")
            continue
        pin_match = _PIN_RE.match(raw_line)
        assert pin_match, f"{path.name}: unexpected non-pin line: {raw_line!r}"
        current_pkg = f"{_normalize_dist(pin_match.group(1))}=={pin_match.group(2)}"
        assert current_pkg not in entries, f"{path.name}: duplicate pin {current_pkg}"
        entries[current_pkg] = []
        in_continuation = stripped.endswith("\\")
    assert not in_continuation, f"{path.name}: dangling trailing backslash at EOF"
    return entries


def test_runtime_manifest_and_allowlist_requirement_files_exist() -> None:
    manifest_path = REPO_ROOT / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    runtime = manifest["runtime"]
    assert {runtime["direct_requirements"], runtime["lock_path"]} <= set(ALLOWLIST_EXACT)

    referenced_paths = {
        runtime["direct_requirements"],
        runtime["lock_path"],
        *(p for p in ALLOWLIST_EXACT if p.endswith((".in", ".lock"))),
    }
    for rel_path in sorted(referenced_paths):
        full_path = REPO_ROOT / rel_path
        assert full_path.is_file(), f"Missing requirement file referenced by manifest/allowlist: {rel_path}"

    direct_pins = _parse_pinned_versions(REPO_ROOT / runtime["direct_requirements"])
    lock_pins = _parse_pinned_versions(REPO_ROOT / runtime["lock_path"])
    assert hashlib.sha256((REPO_ROOT / runtime["lock_path"]).read_bytes()).hexdigest() == runtime["lock_sha256"]
    manifest_packages = {_normalize_dist(k): v for k, v in runtime["packages"].items()}

    assert set(direct_pins) == {"sentence-transformers", "safetensors", "huggingface-hub", "pillow", "torchvision"}
    for dist, version in direct_pins.items():
        assert manifest_packages.get(dist) == version, (
            f"EG2 direct pin {dist}=={version} mismatches manifest package {manifest_packages.get(dist)!r}"
        )
        assert lock_pins.get(dist) == version, (
            f"EG2 direct pin {dist}=={version} mismatches lockfile version {lock_pins.get(dist)!r}"
        )


def _assert_lockfile_has_sha256_hashes(lock_path: Path) -> None:
    entries = _parse_lockfile_hashes(lock_path)
    assert entries, f"{lock_path.name} has no pinned packages"
    missing_hashes = [pkg for pkg, hashes in entries.items() if not hashes]
    assert not missing_hashes, f"{lock_path.name} has packages without SHA-256 hashes {missing_hashes}"


def test_non_frozen_lockfiles_have_sha256_hashes_and_parse_in_locked_dependencies() -> None:
    requirements_dir = REPO_ROOT / "requirements"
    non_frozen_locks = sorted(
        path for path in requirements_dir.glob("*.lock") if path.name != "gate0.lock"
    )
    lock_names = {path.name for path in non_frozen_locks}
    assert {"ci-synthetic.lock", "vip04-mcp.lock", "vip-eg2-mps-py313-darwin-arm64-v2.lock"} <= lock_names

    for lock_path in non_frozen_locks:
        _assert_lockfile_has_sha256_hashes(lock_path)

    mcp_pins = _parse_pinned_versions(requirements_dir / "vip04-mcp.lock")
    assert len(mcp_pins) == 28

    dependencies = _locked_dependencies(REPO_ROOT)
    resolved = {item["distribution"]: item["version"] for item in dependencies}
    eg2_pins = _parse_pinned_versions(requirements_dir / "vip-eg2-mps-py313-darwin-arm64-v2.lock")
    expected: dict[str, str | None] = {name: None for name in mcp_pins}
    expected.update(eg2_pins)
    expected.update({name: mcp_pins[name] for name in ("mcp", "mcp-types")})
    assert resolved == expected


def test_mac_install_uses_only_hashed_mcp_additions(tmp_path: Path) -> None:
    guide = (REPO_ROOT / "docs/ai/INSTALL_MAC.md").read_text(encoding="utf-8")
    commands = [line for line in guide.splitlines() if line.startswith("uv pip install ")]
    assert len(commands) == 2
    assert all("--require-hashes" in command.split() for command in commands)
    assert "vip-eg2-mps-py313-darwin-arm64-v2.lock" in commands[0]
    assert '--no-deps -r "$ENVROOT/mcp-additions.txt"' in commands[1]
    assert '"$PY" -I -B scripts/vip_mcp_additions.py > "$ENVROOT/mcp-additions.txt"' in guide

    output = tmp_path / "mcp-additions.txt"
    with output.open("w", encoding="utf-8") as stream:
        subprocess.run([sys.executable, "-I", "-B", "scripts/vip_mcp_additions.py"],
                       cwd=REPO_ROOT, stdout=stream, check=True, timeout=10)
    requirements = REPO_ROOT / "requirements"
    eg2 = _parse_pinned_versions(requirements / "vip-eg2-mps-py313-darwin-arm64-v2.lock")
    mcp = _parse_lockfile_hashes(requirements / "vip04-mcp.lock")
    expected = {pin: hashes for pin, hashes in mcp.items() if pin.split("==")[0] not in eg2}
    assert expected and all(expected.values())
    assert _parse_lockfile_hashes(output) == expected


def test_additions_use_normalized_names_and_reject_incomplete_pins(tmp_path: Path) -> None:
    from vip_mcp_additions import mcp_additions

    digest = "--hash=sha256:" + "a" * 64
    eg2 = tmp_path / "vip-eg2-mps-py313-darwin-arm64-v2.lock"
    eg2.write_text(f"Overlap_Package==3 {digest}\n", encoding="utf-8")
    mcp = tmp_path / "vip04-mcp.lock"
    pins = f"overlap-package==2 {digest}\nmcp==1 {digest}\n"
    mcp.write_text(pins, encoding="utf-8")
    assert mcp_additions(tmp_path) == [f"mcp==1 {digest}"]

    for bad in ("other==2", "other==2 --hash=sha256:bad", f"other==2 {digest} \\",
                f"MCP==2 {digest}", "--extra-index-url example"):
        mcp.write_text(pins + bad + "\n", encoding="utf-8")
        with pytest.raises(ValueError, match="vip04-mcp.lock"):
            mcp_additions(tmp_path)
