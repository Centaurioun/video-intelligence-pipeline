"""Isolated packaging, install, restart, and rollback rehearsal tests (F24)."""

from __future__ import annotations

import hashlib
import json
import os
import plistlib
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from vip_runtime import build_release as builder  # noqa: E402
from vip_runtime import launch, runtime_release  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        # Fixture commits must never invoke the user's signing agent or hooks.
        env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull},
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _make_executable(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    os.chmod(path, 0o755)


def _create_rehearsal_repo(repo: Path) -> list[tuple[str, str]]:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "rehearsal@example.invalid")
    _git(repo, "config", "user.name", "Rehearsal")

    # Copy actual vip_runtime scripts from the worktree.
    for rel in (
        "scripts/vip_runtime/__init__.py",
        "scripts/vip_runtime/build_release.py",
        "scripts/vip_runtime/runtime_release.py",
        "scripts/vip_runtime/launch.py",
        "scripts/vip_runtime/launchers/vip-runtime.sh",
    ):
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, dst)
        if rel.endswith(".sh"):
            os.chmod(dst, 0o755)

    # Copy real terminology catalog + ballet_terminology_v1.json from the worktree.
    for rel in (
        "src/vip_fvs/query_modality.py",
        "src/vip_fvs/terminology_catalog.py",
        "src/vip_fvs/data/ballet_terminology_v1.json",
    ):
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO_ROOT / rel, dst)

    def write_files(version: str) -> tuple[str, str]:
        entrypoint_body = (
            "import json, os, pathlib, sys\n"
            "from vip_fvs import terminology_catalog\n"
            "if __name__ == '__main__':\n"
            "    res = terminology_catalog.resolve_terms('arabesk')\n"
            "    print(json.dumps({\n"
            f"        'version': '{version}',\n"
            "        'module': __name__ if '__spec__' not in globals() or __spec__ is None else __spec__.name,\n"
            "        'file': str(pathlib.Path(__file__).resolve()),\n"
            "        'cwd': os.getcwd(),\n"
            "        'safe_path': sys.flags.safe_path,\n"
            "        'dont_write_bytecode': sys.flags.dont_write_bytecode,\n"
            "        'sys_path': list(sys.path),\n"
            "        'env_pythonpath': os.environ.get('PYTHONPATH'),\n"
            "        'argv': sys.argv[1:],\n"
            "        'catalog_version': terminology_catalog.CATALOG_VERSION,\n"
            "        'canonical_terms': list(res.canonical_terms),\n"
            "    }, sort_keys=True))\n"
        )
        files = {
            "src/vip_fvs/__init__.py": f"__version__ = '{version}'\n",
            "src/vip_fvs/bridge.py": entrypoint_body,
            "src/vip_fvs/mcp_server.py": entrypoint_body,
            "src/vip_fvs/personal_local_model_worker.py": "WORKER = True\n",
            "src/vip_fvs/source_adapter.py": "ADAPTER = True\n",
            "src/vip_fvs/data/unrelated_scratch.json": "{\"ignore\": true}\n",
            "src/gate0/canonical_json.py": "def canonical(): return True\n",
            "src/gate3/authority.py": "AUTHORITY = True\n",
            "experiments/persistent_local_index/__init__.py": "\n",
            "schemas/gate0/config.json": "{}\n",
            "config/runtime/eg2-mps-py313-darwin-arm64-v2.json": "{}\n",
            "requirements/vip04-mcp.in": "# stdlib rehearsal\n",
            "requirements/vip04-mcp.lock": "# stdlib rehearsal\n",
            "requirements/vip-eg2-mps-py313-darwin-arm64-v2.in": "# stdlib rehearsal\n",
            "requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock": "# stdlib rehearsal\n",
            "tests/ignored.py": "DO_NOT_SHIP = True\n",
        }
        for rel, content in files.items():
            target = repo / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        _git(repo, "add", ".")
        _git(repo, "commit", "-qm", f"release {version}")
        return _git(repo, "rev-parse", "HEAD"), _git(repo, "rev-parse", "HEAD^{tree}")

    return [write_files("v1"), write_files("v2")]


def _setup_isolated_workspace(tmp_path: Path) -> dict[str, Path]:
    workspace = tmp_path / "vip_workspace"
    fake_home = tmp_path / "fake_home"
    fake_home.mkdir(parents=True, exist_ok=True)
    (workspace / "runtime/releases").mkdir(parents=True, exist_ok=True)
    config_dir = workspace / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(config_dir, 0o700)
    (workspace / "personal").mkdir(parents=True, exist_ok=True)
    (workspace / "indexes").mkdir(parents=True, exist_ok=True)

    python_exe = Path(sys.executable).absolute()
    (workspace / "config/python-executable").write_text(str(python_exe) + "\n", encoding="utf-8")

    bin_dir = tmp_path / "bin"
    ffmpeg = bin_dir / "ffmpeg"
    ffprobe = bin_dir / "ffprobe"
    _make_executable(ffmpeg, "#!/bin/sh\nexit 0\n")
    _make_executable(ffprobe, "#!/bin/sh\nexit 0\n")

    # Realistic user data: SQLite collections database + MCP client config.
    collections_db = workspace / "indexes/collections.sqlite3"
    conn = sqlite3.connect(collections_db)
    try:
        conn.execute(
            "CREATE TABLE collections (id TEXT PRIMARY KEY, title TEXT NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE window_references (id TEXT PRIMARY KEY, collection_id TEXT NOT NULL, start_pts INTEGER NOT NULL)"
        )
        conn.execute("INSERT INTO collections (id, title) VALUES ('col-1', 'Ballet Rehearsal')")
        conn.execute("INSERT INTO window_references (id, collection_id, start_pts) VALUES ('win-1', 'col-1', 90000)")
        conn.commit()
    finally:
        conn.close()

    mcp_config = workspace / "config/mcp-client.json"
    mcp_config.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "vip-discovery": {
                        "command": "/bin/sh",
                        "args": [str(workspace / "runtime/current/launchers/vip-runtime.sh"), "mcp"],
                        "env": {"VIP_WORKSPACE": str(workspace)},
                    }
                }
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    runtime_config = {
        "python_executable": str(python_exe),
        "dependencies": [{"module": "sqlite3"}, {"module": "json"}],
        "models": [],
        "ffmpeg_path": str(ffmpeg),
        "ffprobe_path": str(ffprobe),
        "user_data_paths": {
            "collections_db": str(collections_db),
            "mcp_config": str(mcp_config),
        },
        "delivery_pins": {
            "manifest": "0" * 64,
            "python": _sha256_bytes(python_exe.read_bytes()),
            "ffmpeg": _sha256_bytes(ffmpeg.read_bytes()),
            "ffprobe": _sha256_bytes(ffprobe.read_bytes()),
        },
    }
    runtime_json = workspace / "config/runtime.json"
    runtime_json.write_text(
        json.dumps(runtime_config, indent=2) + "\n", encoding="utf-8"
    )
    os.chmod(runtime_json, 0o600)

    return {
        "workspace": workspace,
        "fake_home": fake_home,
        "python_exe": python_exe,
        "collections_db": collections_db,
        "mcp_config": mcp_config,
        "mps_lock": workspace / "personal/mps.lock",
    }


def _launch_surface(workspace: Path, fake_home: Path, *args: str) -> str:
    env = {
        "HOME": str(fake_home),
        "VIP_WORKSPACE": str(workspace),
        "PATH": "/usr/bin:/bin",
        "LANG": "en_US.UTF-8",
        "PYTHONPATH": "/nonexistent/must_be_stripped",
    }
    proc = subprocess.run(
        ["/bin/sh", str(workspace / "runtime/current/launchers/vip-runtime.sh"), *args],
        cwd=workspace,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, f"launcher {args} failed: stdout={proc.stdout!r} stderr={proc.stderr!r}"
    return proc.stdout


def test_full_packaging_install_restart_and_rollback_rehearsal(tmp_path: Path) -> None:
    repo = tmp_path / "source_repo"
    (commit_v1, tree_v1), (commit_v2, tree_v2) = _create_rehearsal_repo(repo)
    ws = _setup_isolated_workspace(tmp_path)
    workspace = ws["workspace"]
    fake_home = ws["fake_home"]
    python_exe = ws["python_exe"]
    collections_db = ws["collections_db"]
    mcp_config = ws["mcp_config"]
    mps_lock = ws["mps_lock"]

    expected_db_bytes = collections_db.read_bytes()
    expected_mcp_bytes = mcp_config.read_bytes()
    expected_terminology_sha = _sha256_bytes(
        (REPO_ROOT / "src/vip_fvs/data/ballet_terminology_v1.json").read_bytes()
    )

    # 1. Build + activate v1 release.
    stage_v1 = workspace / "runtime/releases/.stage-v1"
    manifest_v1 = builder.build_release(repo, commit_v1, tree_v1, stage_v1)
    assert manifest_v1["files"]["application/src/vip_fvs/data/ballet_terminology_v1.json"] == expected_terminology_sha
    assert "application/src/vip_fvs/data/unrelated_scratch.json" not in manifest_v1["files"]
    assert "application/tests/ignored.py" not in manifest_v1["files"]

    r1 = runtime_release.activate_release(
        workspace, stage_v1, python_executable=python_exe, mps_lock_path=mps_lock
    )
    assert (workspace / "runtime/current").resolve() == r1.resolve()
    resolved_v1 = runtime_release.resolve_current(workspace)
    assert resolved_v1.release_id == manifest_v1["release_id"]
    launch.verify_delivery(workspace, r1, resolved_v1)

    info_v1 = json.loads(_launch_surface(workspace, fake_home, "info"))
    assert info_v1["release_id"] == manifest_v1["release_id"]
    for surface in ("desktop", "mcp"):
        payload = json.loads(_launch_surface(workspace, fake_home, surface))
        assert payload["version"] == "v1"
        assert Path(payload["file"]).resolve().is_relative_to(r1.resolve())
        assert "arabesque" in payload["canonical_terms"]

    # 2. Build + activate v2 release (upgrade), verify restart picks up v2.
    stage_v2 = workspace / "runtime/releases/.stage-v2"
    manifest_v2 = builder.build_release(repo, commit_v2, tree_v2, stage_v2)
    r2 = runtime_release.activate_release(
        workspace, stage_v2, python_executable=python_exe, mps_lock_path=mps_lock
    )
    assert r1.is_dir() and r2.is_dir()
    assert (workspace / "runtime/current").resolve() == r2.resolve()
    resolved_v2 = runtime_release.resolve_current(workspace)
    assert resolved_v2.release_id == manifest_v2["release_id"]
    launch.verify_delivery(workspace, r2, resolved_v2)

    info_v2 = json.loads(_launch_surface(workspace, fake_home, "info"))
    assert info_v2["release_id"] == manifest_v2["release_id"]
    for surface in ("desktop", "mcp"):
        payload = json.loads(_launch_surface(workspace, fake_home, surface))
        assert payload["version"] == "v2"
        assert Path(payload["file"]).resolve().is_relative_to(r2.resolve())
        assert "arabesque" in payload["canonical_terms"]

    # Verify user data & MCP config preserved after upgrade.
    assert collections_db.read_bytes() == expected_db_bytes
    assert mcp_config.read_bytes() == expected_mcp_bytes

    # 3. Rollback to v1, verify restart picks up v1 and user data remains intact.
    rolled = runtime_release.rollback_release(workspace, r1.name, mps_lock_path=mps_lock)
    assert rolled == r1.resolve()
    assert (workspace / "runtime/current").resolve() == r1.resolve()
    assert r2.is_dir()
    resolved_back = runtime_release.resolve_current(workspace)
    assert resolved_back.release_id == manifest_v1["release_id"]
    launch.verify_delivery(workspace, r1, resolved_back)

    for surface in ("desktop", "mcp"):
        payload = json.loads(_launch_surface(workspace, fake_home, surface))
        assert payload["version"] == "v1"
        assert Path(payload["file"]).resolve().is_relative_to(r1.resolve())
        assert "arabesque" in payload["canonical_terms"]

    assert collections_db.read_bytes() == expected_db_bytes
    assert mcp_config.read_bytes() == expected_mcp_bytes
    conn = sqlite3.connect(collections_db)
    try:
        rows = conn.execute("SELECT id, title FROM collections").fetchall()
        win_rows = conn.execute("SELECT id, start_pts FROM window_references").fetchall()
    finally:
        conn.close()
    assert rows == [("col-1", "Ballet Rehearsal")]
    assert win_rows == [("win-1", 90000)]

    # A valid release and working interpreter do not excuse a stale delivery pin.
    config_path = workspace / "config/runtime.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["delivery_pins"]["python"] = "0" * 64
    config_path.write_text(json.dumps(config), encoding="utf-8")
    os.chmod(config_path, 0o600)
    with pytest.raises(ValueError, match="qualified python executable"):
        launch.verify_delivery(workspace, r1, resolved_back)


def test_build_release_closure_includes_worktree_and_m1b_surfaces(tmp_path: Path) -> None:
    tracked = subprocess.check_output(
        [
            "git",
            "-C",
            str(REPO_ROOT),
            "ls-tree",
            "-r",
            "--name-only",
            "HEAD",
            "--",
            "src/vip_fvs/",
            "src/gate0/",
            "src/gate1/",
            "src/gate2/",
            "src/gate3/",
            "experiments/persistent_local_index/",
        ],
        text=True,
    ).splitlines()
    for path in tracked:
        if path.startswith("experiments/persistent_local_index/tests/"):
            assert not builder._allowed(path), f"test file should be excluded: {path}"
        else:
            assert builder._allowed(path), f"runtime source file unexpectedly excluded: {path}"

    assert builder._allowed("src/vip_fvs/data/ballet_terminology_v1.json")
    assert not builder._allowed("src/vip_fvs/data/other_unpinned.json")

    # Verify M1B paths that will land before final integration are also allowlisted.
    for m1b_path in (
        "src/vip_fvs/bridge.py",
        "src/vip_fvs/mcp_server.py",
        "src/vip_fvs/mcp_tools.py",
        "src/vip_fvs/personal_delivery.py",
        "src/vip_fvs/personal_library_management.py",
        "src/vip_fvs/personal_preview_adapter.py",
        "src/vip_fvs/collections.py",
        "src/vip_fvs/desktop_workspace.py",
        "src/vip_fvs/discovery_service.py",
        "src/vip_fvs/multi_query.py",
        "src/vip_fvs/hybrid_retrieval.py",
        "src/vip_fvs/hybrid_product_serving.py",
        "requirements/vip04-mcp.in",
        "requirements/vip04-mcp.lock",
    ):
        assert builder._allowed(m1b_path), f"M1B path excluded by build_release allowlist: {m1b_path}"

    # Verify fail-closed guard if terminology_catalog.py is present without ballet_terminology_v1.json.
    repo = tmp_path / "broken_repo"
    _create_rehearsal_repo(repo)
    (repo / "src/vip_fvs/data/ballet_terminology_v1.json").unlink()
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "drop ballet terminology json")
    commit = _git(repo, "rev-parse", "HEAD")
    tree = _git(repo, "rev-parse", "HEAD^{tree}")
    with pytest.raises(builder.ReleaseBuildError, match="ballet_terminology_v1.json"):
        builder.build_release(repo, commit, tree, tmp_path / "out")


def test_rehearsal_binds_eg2_profile_qualification_and_trust_sources(tmp_path: Path) -> None:
    from vip_fvs._implementation_sources import QUALIFICATION, qualification_digest

    repo = tmp_path / "source_repo"
    _create_rehearsal_repo(repo)
    profile = "config/runtime/eg2-mps-py313-darwin-arm64-v2.json"
    inputs = (
        profile,
        "requirements/vip-eg2-mps-py313-darwin-arm64-v2.in",
        "requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock",
        "requirements/vip04-mcp.in",
        "requirements/vip04-mcp.lock",
        "scripts/vip-eg2-direct-modality-qualification.py",
        "src/vip_fvs/local_v2_session.py",
        "src/vip_fvs/eg2_model_loader.py",
        "src/vip_fvs/eg2_qualification.py",
        "src/vip_fvs/_implementation_sources.py",
        "src/vip_fvs/pilot_trust_config.py",
        "src/vip_fvs/local_v2_authority.py",
        *QUALIFICATION,
    )
    for path in inputs:
        shutil.copyfile(REPO_ROOT / path, repo / path)
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "package current runtime inputs")
    commit = _git(repo, "rev-parse", "HEAD")
    tree = _git(repo, "rev-parse", "HEAD^{tree}")
    workspace = _setup_isolated_workspace(tmp_path)["workspace"]
    stage = workspace / "runtime/releases/.stage-profile"
    manifest = builder.build_release(repo, commit, tree, stage)
    _, application = runtime_release._validate_release(stage.resolve())
    for path in inputs:
        assert manifest["files"][f"application/{path}"] == _sha256_bytes((REPO_ROOT / path).read_bytes())
    runtime = json.loads((application / profile).read_text(encoding="utf-8"))["runtime"]
    assert manifest["files"]["application/" + runtime["lock_path"]] == runtime["lock_sha256"]
    assert qualification_digest(application) == qualification_digest(REPO_ROOT)

    # Resolve only altered releases. Integrity must fail before any environment probe.
    for path in (runtime["direct_requirements"], "src/vip_fvs/_eg2_artifact_io.py",
                 "src/vip_fvs/_preview_auth_io.py", "src/vip_fvs/pilot_trust_config.py"):
        shipped = application / path
        original = shipped.read_bytes()
        shipped.write_bytes(original + b"\n")
        with pytest.raises(runtime_release.RuntimeResolutionError, match="hash mismatch") as error:
            runtime_release.resolve_release(workspace, stage)
        assert path in str(error.value)
        shipped.write_bytes(original)


@pytest.mark.parametrize("missing", ["_eg2_artifact_io.py", "_preview_auth_io.py"])
def test_build_rejects_incomplete_eg2_loader_io(tmp_path: Path, missing: str) -> None:
    repo = tmp_path / "source_repo"
    _create_rehearsal_repo(repo)
    for name in ("eg2_model_loader.py", "_eg2_artifact_io.py", "_preview_auth_io.py"):
        if name != missing:
            path = Path("src/vip_fvs") / name
            shutil.copyfile(REPO_ROOT / path, repo / path)
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "incomplete EG2 loader")
    commit = _git(repo, "rev-parse", "HEAD")
    tree = _git(repo, "rev-parse", "HEAD^{tree}")
    with pytest.raises(builder.ReleaseBuildError, match=missing):
        builder.build_release(repo, commit, tree, tmp_path / "out")
    assert not (tmp_path / "out/release-manifest.json").exists()


def test_local_v2_requires_the_pinned_observer(tmp_path: Path) -> None:
    repo = tmp_path / "source_repo"
    _create_rehearsal_repo(repo)
    rel = "src/vip_fvs/local_v2_session.py"
    shutil.copyfile(REPO_ROOT / rel, repo / rel)
    _git(repo, "add", rel)
    _git(repo, "commit", "-qm", "Local V2 without observer")
    with pytest.raises(builder.ReleaseBuildError, match="vip-eg2-direct-modality-qualification"):
        builder.build_release(repo, "HEAD", _git(repo, "rev-parse", "HEAD^{tree}"), tmp_path / "out")


def test_build_app_sh_and_plist_contract_checks(tmp_path: Path) -> None:
    build_app = REPO_ROOT / "apps/macos/VIPDesktop/build_app.sh"
    stage_b = REPO_ROOT / "scripts/stage-b-build-app.sh"
    info_plist = REPO_ROOT / "apps/macos/VIPDesktop/Resources/Info.plist"

    sh_syntax = subprocess.run(["/bin/sh", "-n", str(build_app)], capture_output=True, text=True)
    assert sh_syntax.returncode == 0, sh_syntax.stderr
    bash_syntax = subprocess.run(["/bin/bash", "-n", str(stage_b)], capture_output=True, text=True)
    assert bash_syntax.returncode == 0, bash_syntax.stderr

    help_probe = subprocess.run(
        ["/bin/sh", str(build_app), "--help"],
        capture_output=True,
        text=True,
    )
    assert help_probe.returncode == 2
    assert "Unknown option: --help" in help_probe.stderr

    raw_plist = info_plist.read_text(encoding="utf-8")
    assert "VIPDiscoveryQualification" not in raw_plist
    parsed = plistlib.loads(info_plist.read_bytes())
    assert parsed["CFBundleName"] == "VIP Discovery"
    assert parsed["CFBundleDisplayName"] == "VIP Discovery"
    assert parsed["CFBundleExecutable"] == "VIPDesktop"
    assert "VIPDiscoveryWorkspace" not in parsed

    script_text = build_app.read_text(encoding="utf-8")
    for token in (
        "--workspace",
        "--out",
        "--codesign-identity",
        "--entitlements",
        "--no-entitlements",
        "VIPDesktop.entitlements",
        "PlistBuddy",
        ":VIPDiscoveryWorkspace",
        'codesign --force --sign "$SIGN_ID" --deep "$APP_BUNDLE"',
        'codesign --verify --deep --strict "$APP_BUNDLE"',
    ):
        assert token in script_text

    app_entitlements = REPO_ROOT / "apps/macos/VIPDesktop/Resources/VIPDesktop.entitlements"
    helper_entitlements = REPO_ROOT / "apps/macos/VIPDesktop/Resources/VIPDesktopHelper.entitlements"
    assert app_entitlements.is_file()
    assert helper_entitlements.is_file()
    app_ent = plistlib.loads(app_entitlements.read_bytes())
    assert app_ent["com.apple.security.app-sandbox"] is True
    assert app_ent["com.apple.security.files.bookmarks.app-scope"] is True
    assert app_ent["com.apple.security.files.user-selected.read-write"] is True
    for forbidden in (
        "com.apple.security.network.client",
        "com.apple.security.network.server",
        "com.apple.security.files.downloads.read-only",
        "com.apple.security.files.downloads.read-write",
        "com.apple.security.files.movies.read-only",
        "com.apple.security.files.movies.read-write",
        "com.apple.security.files.pictures.read-only",
        "com.apple.security.files.pictures.read-write",
        "com.apple.security.cs.disable-library-validation",
    ):
        assert forbidden not in app_ent
    assert not any(k.startswith("com.apple.security.temporary-exception.") for k in app_ent)
    helper_ent = plistlib.loads(helper_entitlements.read_bytes())
    assert helper_ent["com.apple.security.app-sandbox"] is True
    assert helper_ent["com.apple.security.inherit"] is True

    # Isolated PlistBuddy VIPDiscoveryWorkspace injection check inside tmp_path.
    plist_copy = tmp_path / "Info.plist"
    shutil.copyfile(info_plist, plist_copy)
    isolated_workspace = str(tmp_path / "vip_workspace")
    subprocess.run(
        ["/usr/libexec/PlistBuddy", "-c", "Delete :VIPDiscoveryWorkspace", str(plist_copy)],
        check=False,
        capture_output=True,
    )
    subprocess.run(
        ["/usr/libexec/PlistBuddy", "-c", f"Add :VIPDiscoveryWorkspace string {isolated_workspace}", str(plist_copy)],
        check=True,
        capture_output=True,
    )
    injected = plistlib.loads(plist_copy.read_bytes())
    assert injected["VIPDiscoveryWorkspace"] == isolated_workspace


def test_desktop_and_mcp_launch_harden_chdir_safe_path_no_bytecode_and_env_isolation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "source_repo"
    (commit_v1, tree_v1), _v2 = _create_rehearsal_repo(repo)
    ws = _setup_isolated_workspace(tmp_path)
    workspace = ws["workspace"]
    fake_home = ws["fake_home"]
    python_exe = ws["python_exe"]
    mps_lock = ws["mps_lock"]

    stage_v1 = workspace / "runtime/releases/.stage-v1"
    builder.build_release(repo, commit_v1, tree_v1, stage_v1)
    r1 = runtime_release.activate_release(
        workspace, stage_v1, python_executable=python_exe, mps_lock_path=mps_lock
    )

    caller_cwd = tmp_path / "poisoned_cwd"
    poison_pythonpath = tmp_path / "poisoned_pythonpath"
    for poison_root, tag in (
        (caller_cwd, "POISONED_CWD_SHADOW_IMPORTED"),
        (poison_pythonpath, "POISONED_PYTHONPATH_SHADOW_IMPORTED"),
    ):
        pkg = poison_root / "vip_fvs"
        pkg.mkdir(parents=True)
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        for mod in ("bridge.py", "mcp_server.py"):
            (pkg / mod).write_text(f"raise RuntimeError('{tag}')\n", encoding="utf-8")

    env = {
        "HOME": str(fake_home),
        "VIP_WORKSPACE": str(workspace),
        "PATH": "/usr/bin:/bin",
        "LANG": "en_US.UTF-8",
        "PYTHONPATH": f"{poison_pythonpath}{os.pathsep}{caller_cwd}",
    }
    launcher_sh = workspace / "runtime/current/launchers/vip-runtime.sh"
    for surface, expected_module in (("desktop", "vip_fvs.bridge"), ("mcp", "vip_fvs.mcp_server")):
        proc = subprocess.run(
            ["/bin/sh", str(launcher_sh), surface, "--probe", "value"],
            cwd=caller_cwd,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert proc.returncode == 0, f"{surface} failed: stdout={proc.stdout!r} stderr={proc.stderr!r}"
        payload = json.loads(proc.stdout)
        assert payload["module"] == expected_module
        assert payload["cwd"] == str(r1.resolve())
        assert payload["cwd"] != str(caller_cwd.resolve())
        assert payload["safe_path"] == 1
        assert payload["dont_write_bytecode"] == 1
        assert payload["argv"] == ["--probe", "value"]
        assert "" not in payload["sys_path"]
        assert str(caller_cwd.resolve()) not in payload["sys_path"]
        assert str(poison_pythonpath.resolve()) not in payload["sys_path"]
        assert str(poison_pythonpath) not in (payload["env_pythonpath"] or "")
        assert str(caller_cwd) not in (payload["env_pythonpath"] or "")
        assert Path(payload["file"]).resolve().is_relative_to(r1.resolve())

    assert list(r1.rglob("__pycache__")) == []
    assert list(r1.rglob("*.pyc")) == []

    # Direct launch.main verification of os.chdir(release_path) + ["-P", "-B", "-m", module]
    import importlib.util

    installed_launch_py = r1 / "launchers/vip_runtime/launch.py"
    monkeypatch.syspath_prepend(str(installed_launch_py.parent))
    spec = importlib.util.spec_from_file_location("installed_launch_rehearsal", installed_launch_py)
    assert spec is not None and spec.loader is not None
    installed_launch = importlib.util.module_from_spec(spec)
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    spec.loader.exec_module(installed_launch)

    monkeypatch.setenv("VIP_WORKSPACE", str(workspace))
    for surface, expected_module in (("desktop", "vip_fvs.bridge"), ("mcp", "vip_fvs.mcp_server")):
        chdir_calls: list[Path] = []
        exec_calls: list[tuple[str, list[str], dict[str, str]]] = []
        monkeypatch.setattr(installed_launch.os, "chdir", lambda p: chdir_calls.append(Path(p)))
        monkeypatch.setattr(
            installed_launch.os,
            "execve",
            lambda exe, cmd, child_env: exec_calls.append((exe, list(cmd), dict(child_env))),
        )
        rc = installed_launch.main([surface, "--sample", "arg"])
        assert rc == 127
        assert chdir_calls == [r1.resolve()]
        assert len(exec_calls) == 1
        exe, cmd, child_env = exec_calls[0]
        assert exe == str(python_exe)
        assert cmd == [str(python_exe), "-P", "-B", "-m", expected_module, "--sample", "arg"]
        assert str(poison_pythonpath) not in child_env.get("PYTHONPATH", "")
        assert child_env.get("PYTHONDONTWRITEBYTECODE") == "1"


def test_local_v2_release_requires_independent_pin_and_intact_files(tmp_path):
    from vip_fvs import local_v2_session as session

    repo = tmp_path / "repo"
    (commit, tree), _ = _create_rehearsal_repo(repo)
    release = tmp_path / "release"
    builder.build_release(repo, commit, tree, release)
    manifest = release / "release-manifest.json"
    pin = _sha256_bytes(manifest.read_bytes())
    root = release / "application"
    assert session._release_identity(root, pin) == (commit, tree)
    with pytest.raises(session.LocalV2SessionError):
        session._release_identity(root, "0" * 64)
    (root / "src/vip_fvs/bridge.py").write_text("changed")
    with pytest.raises(session.LocalV2SessionError):
        session._release_identity(root, pin)


def test_local_v2_startup_pin_is_versioned_and_closed():
    from vip_fvs import local_v2_authority as authority

    doc = {field: ("a" * 64 if field.endswith("sha256") else "/fixture/" + field)
           for field in authority._STARTUP_CONFIG_FIELDS}
    doc.update(schema_id=authority._STARTUP_CONFIG_SCHEMA,
               reservation_root=str(authority._RESERVATION_ROOT))
    doc["reservation_root_sha256"] = _sha256_bytes(
        authority._RESERVATION_ROOT_DOMAIN + authority.canonical_bytes(doc["reservation_root"])
    )

    def load():
        raw = authority.canonical_bytes(doc)
        return authority.load_local_v2_startup_config(raw, expected_config_sha256=_sha256_bytes(raw))

    assert load().release_manifest_sha256 is None
    doc["release_manifest_sha256"] = "b" * 64
    with pytest.raises(authority.LocalV2AuthorityDenied):
        load()
    doc["schema_id"] = "vip_fvs.local_v2_startup_config.v2"
    assert load().release_manifest_sha256 == "b" * 64
    doc["release_manifest_sha256"] = "invalid"
    with pytest.raises(authority.LocalV2AuthorityDenied):
        load()
    del doc["release_manifest_sha256"]
    with pytest.raises(authority.LocalV2AuthorityDenied):
        load()
