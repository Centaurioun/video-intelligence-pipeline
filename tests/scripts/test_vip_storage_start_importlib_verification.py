from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import vip_runtime.launch as launch_mod

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _restore_process_state():
    saved_path = list(sys.path)
    saved_vip_runtime = {
        k: v
        for k, v in sys.modules.items()
        if k == "vip_runtime" or k.startswith("vip_runtime.")
    }
    saved_umask = os.umask(0o077)
    try:
        yield
    finally:
        sys.path[:] = saved_path
        for key in [
            k for k in sys.modules if k == "vip_runtime" or k.startswith("vip_runtime.")
        ]:
            sys.modules.pop(key, None)
        sys.modules.update(saved_vip_runtime)
        os.umask(saved_umask)


def _load_copied_storage_start(workspace: Path, release_dir: str, sha256: str):
    storage = workspace / "storage"
    storage.mkdir(parents=True, exist_ok=True)
    start_py = storage / "start.py"
    shutil.copyfile(REPO_ROOT / "scripts/vip_storage_start.py", start_py)
    (storage / "release.json").write_text(
        json.dumps({"directory": release_dir, "sha256": sha256}), encoding="utf-8"
    )
    spec = importlib.util.spec_from_file_location("vip_storage_start_verify_test", start_py)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _assert_storage_refusal(module, capsys, code: str) -> None:
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert json.loads(captured.err) == {"error_code": code}


def _stage_verified_storage_release(
    workspace: Path,
    release_name: str,
    runtime_release_source: str,
) -> tuple[Path, bytes]:
    rel = workspace / "runtime/releases" / release_name
    launchers = rel / "launchers/vip_runtime"
    launchers.mkdir(parents=True, exist_ok=True)
    rel.chmod(0o700)
    (rel / "launchers").chmod(0o700)
    launchers.chmod(0o700)
    runtime_bytes = runtime_release_source.encode("utf-8")
    init_path = launchers / "__init__.py"
    init_path.write_bytes(b"")
    init_path.chmod(0o600)
    runtime_path = launchers / "runtime_release.py"
    runtime_path.write_bytes(runtime_bytes)
    runtime_path.chmod(0o600)
    manifest = json.dumps(
        {
            "release": release_name,
            "files": {
                "launchers/vip_runtime/__init__.py": hashlib.sha256(b"").hexdigest(),
                "launchers/vip_runtime/runtime_release.py": hashlib.sha256(
                    runtime_bytes
                ).hexdigest(),
            },
        }
    ).encode("utf-8")
    manifest_path = rel / "release-manifest.json"
    manifest_path.write_bytes(manifest)
    manifest_path.chmod(0o600)
    return rel, manifest


def _stage_sentinel_storage_start(tmp_path: Path):
    workspace = tmp_path.resolve()
    sentinel = workspace / "ran.marker"
    rel, manifest = _stage_verified_storage_release(
        workspace,
        "rel-1",
        f"from pathlib import Path\nPath({str(sentinel)!r}).write_text('ran')\n"
        "def resolve_release(ws, r):\n    raise RuntimeError('STORAGE_INTERPRETER_MISMATCH')\n",
    )
    mod = _load_copied_storage_start(
        workspace, "rel-1", hashlib.sha256(manifest).hexdigest()
    )
    return workspace, rel, sentinel, mod


def test_storage_start_rejects_shadow_module_and_launcher_tampering(tmp_path, capsys):
    _workspace, rel, sentinel, mod = _stage_sentinel_storage_start(tmp_path)

    # Shadow module launchers/json.py must fail closed before any launcher code runs.
    shadow = rel / "launchers/json.py"
    shadow.write_text("raise AssertionError('shadow')\n", encoding="utf-8")
    shadow.chmod(0o600)
    _assert_storage_refusal(mod, capsys, "STORAGE_RELEASE_MISMATCH")
    assert not sentinel.exists()
    shadow.unlink()

    # Group-writable launcher file must fail closed.
    runtime_file = rel / "launchers/vip_runtime/runtime_release.py"
    runtime_file.chmod(0o664)
    _assert_storage_refusal(mod, capsys, "STORAGE_RELEASE_MISMATCH")
    assert not sentinel.exists()
    runtime_file.chmod(0o600)

    # Symlink inside launchers/ must fail closed.
    link_path = rel / "launchers/evil.py"
    link_path.symlink_to(runtime_file)
    _assert_storage_refusal(mod, capsys, "STORAGE_RELEASE_MISMATCH")
    assert not sentinel.exists()
    link_path.unlink()


def test_storage_start_rejects_non_private_or_symlinked_pin(tmp_path, capsys):
    workspace, _rel, sentinel, mod = _stage_sentinel_storage_start(tmp_path)

    # Group-readable release.json must fail closed.
    pin_path = workspace / "storage/release.json"
    pin_path.chmod(0o644)
    _assert_storage_refusal(mod, capsys, "STORAGE_RELEASE_MISMATCH")
    assert not sentinel.exists()
    pin_path.chmod(0o600)

    # Symlinked release.json must fail closed.
    real_pin = workspace / "real_release.json"
    real_pin.write_bytes(pin_path.read_bytes())
    real_pin.chmod(0o600)
    pin_path.unlink()
    pin_path.symlink_to(real_pin)
    _assert_storage_refusal(mod, capsys, "STORAGE_RELEASE_MISMATCH")
    assert not sentinel.exists()


def test_storage_start_executes_verified_descriptor_bytes_after_disk_swap(tmp_path):
    workspace = tmp_path.resolve()
    rel, manifest = _stage_verified_storage_release(
        workspace,
        "rel-1",
        "PROVENANCE = 'from-verified-descriptor'\n",
    )
    mod = _load_copied_storage_start(
        workspace, "rel-1", hashlib.sha256(manifest).hexdigest()
    )
    verified_rel, verified_bytes = mod._verify_pinned_release(
        workspace / "storage", workspace
    )
    assert verified_rel == rel
    # Mutate file on disk after descriptor verification to prove loader uses verified bytes.
    (rel / "launchers/vip_runtime/runtime_release.py").write_text(
        "PROVENANCE = 'mutated-on-disk'\n", encoding="utf-8"
    )
    loaded = mod._load_verified_runtime_release(verified_rel, verified_bytes)
    assert loaded.PROVENANCE == "from-verified-descriptor"
    assert str(rel / "launchers") not in sys.path


def _stage_launch_delivery_workspace(tmp_path: Path):
    workspace = tmp_path.resolve()
    config_dir = workspace / "config"
    config_dir.mkdir(mode=0o700)
    release = workspace / "runtime/releases/rel-1"
    release.mkdir(mode=0o700, parents=True)
    manifest = release / "release-manifest.json"
    manifest.write_bytes(b'{"release_id":"rel-1"}\n')
    manifest.chmod(0o600)

    tool = workspace / "tool"
    tool.write_bytes(b"#!/bin/sh\n")
    tool.chmod(0o700)
    tool_sha = hashlib.sha256(tool.read_bytes()).hexdigest()
    runtime = SimpleNamespace(
        python_executable=tool, ffmpeg_path=tool, ffprobe_path=tool
    )

    cfg = config_dir / "runtime.json"
    cfg_payload = json.dumps(
        {
            "delivery_pins": {
                "manifest": launch_mod.manifest_digest(release),
                "python": tool_sha,
                "ffmpeg": tool_sha,
                "ffprobe": tool_sha,
            }
        }
    )
    cfg.write_text(cfg_payload, encoding="utf-8")
    cfg.chmod(0o600)
    return workspace, release, manifest, cfg, cfg_payload, runtime


def test_launch_private_config_checks_reject_symlinks_wide_modes_and_oversized_files(
    tmp_path,
):
    workspace, release, manifest, cfg, cfg_payload, runtime = (
        _stage_launch_delivery_workspace(tmp_path)
    )
    launch_mod.verify_delivery(workspace, release, runtime)

    # Group-readable config/runtime.json must fail closed.
    cfg.chmod(0o644)
    with pytest.raises(ValueError, match="PRIVATE_CONFIG_REQUIRED"):
        launch_mod.verify_delivery(workspace, release, runtime)
    cfg.chmod(0o600)

    # Group-readable release-manifest.json must fail closed.
    manifest.chmod(0o644)
    with pytest.raises(ValueError, match="PRIVATE_CONFIG_REQUIRED"):
        launch_mod.manifest_digest(release)
    manifest.chmod(0o600)

    # Oversized config/runtime.json must fail closed.
    cfg.write_bytes(b" " * (256 * 1024 + 10))
    with pytest.raises(ValueError, match="PRIVATE_CONFIG_REQUIRED"):
        launch_mod.verify_delivery(workspace, release, runtime)
    cfg.write_text(cfg_payload, encoding="utf-8")

    # Symlinked config/runtime.json must fail closed.
    real_cfg = workspace / "real_runtime.json"
    real_cfg.write_text(cfg_payload, encoding="utf-8")
    real_cfg.chmod(0o600)
    cfg.unlink()
    cfg.symlink_to(real_cfg)
    with pytest.raises(ValueError, match="PRIVATE_CONFIG_REQUIRED"):
        launch_mod.verify_delivery(workspace, release, runtime)
