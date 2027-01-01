"""Unit tests for private config path verification during production startup."""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import _personal_delivery_jobs as jobs
from vip_fvs.eg2_candidate_identity import _PINNED_MODEL
from vip_fvs.personal_delivery import _release_moment_opener
from vip_fvs.personal_moment import MomentOpener

_MAX_BYTES = 256 * 1024


def _runtime_payload(tmp_path: Path, revision: str | None = None) -> str:
    rev = _PINNED_MODEL["model_revision"] if revision is None else revision
    payload = {
        "authority": "PERSONAL_LOCAL",
        "allowed_root": str(tmp_path / "media"),
        "allow_mcp_frame_disclosure": False,
        "models": [{"path": str(tmp_path / "model"), "revision": rev}],
    }
    return json.dumps(payload)


def _playback_payload() -> str:
    return json.dumps({"playback_library_ids": ["lib-1"]})


def _make_private_workspace(tmp_path: Path) -> tuple[Path, Path]:
    (tmp_path / "model").mkdir(exist_ok=True)
    workspace = tmp_path / "ws"
    config = workspace / "config"
    config.mkdir(parents=True, mode=0o700)
    config.chmod(0o700)

    runtime_file = config / "runtime.json"
    runtime_file.write_text(_runtime_payload(tmp_path), encoding="utf-8")
    runtime_file.chmod(0o600)

    playback_file = config / "playback.json"
    playback_file.write_text(_playback_payload(), encoding="utf-8")
    playback_file.chmod(0o600)

    helper = workspace / "application" / "bin" / "VIPMomentPlayer"
    helper.parent.mkdir(parents=True)
    helper.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    helper.chmod(0o700)
    return workspace, helper


def _assert_all_surfaces_reject(workspace: Path, helper: Path) -> None:
    with pytest.raises(ValueError, match="PRIVATE_CONFIG_REQUIRED"):
        jobs.load_production_config_and_settings(workspace)
    assert _release_moment_opener(workspace, workspace) is None
    opener = MomentOpener(workspace / "config" / "playback.json", helper)
    assert opener.permitted() == frozenset()


def test_private_configs_load_and_preserve_revision_check(tmp_path: Path) -> None:
    workspace, helper = _make_private_workspace(tmp_path)
    settings, config, allowed = jobs.load_production_config_and_settings(workspace)
    assert settings["authority"] == "PERSONAL_LOCAL"
    assert config.authority == "PERSONAL_LOCAL"
    assert allowed == tmp_path / "media"

    opener = _release_moment_opener(workspace, workspace)
    assert opener is not None
    assert opener.helper == helper
    assert opener.permitted() == frozenset({"lib-1"})

    runtime_file = workspace / "config" / "runtime.json"
    runtime_file.write_text(_runtime_payload(tmp_path, revision="wrong"), encoding="utf-8")
    runtime_file.chmod(0o600)
    with pytest.raises(ValueError, match="MODEL_REVISION_MISMATCH"):
        jobs.load_production_config_and_settings(workspace)


def test_symlinked_config_dir_is_rejected(tmp_path: Path) -> None:
    workspace, helper = _make_private_workspace(tmp_path)
    real_config = tmp_path / "real_config"
    (workspace / "config").rename(real_config)
    (workspace / "config").symlink_to(real_config, target_is_directory=True)
    _assert_all_surfaces_reject(workspace, helper)


def test_symlinked_config_files_are_rejected(tmp_path: Path) -> None:
    workspace, helper = _make_private_workspace(tmp_path)
    for name in ("runtime.json", "playback.json"):
        target = tmp_path / f"outside_{name}"
        cfg = workspace / "config" / name
        cfg.rename(target)
        cfg.symlink_to(target)
    _assert_all_surfaces_reject(workspace, helper)


@pytest.mark.parametrize("kind", ["dir", "fifo"])
def test_non_regular_config_files_are_rejected(tmp_path: Path, kind: str) -> None:
    workspace, helper = _make_private_workspace(tmp_path)
    for name in ("runtime.json", "playback.json"):
        cfg = workspace / "config" / name
        cfg.unlink()
        if kind == "dir":
            cfg.mkdir(mode=0o700)
            cfg.chmod(0o700)
        else:
            os.mkfifo(cfg, mode=0o600)
            cfg.chmod(0o600)
    _assert_all_surfaces_reject(workspace, helper)


@pytest.mark.parametrize("bad_mode", [0o750, 0o705, 0o755])
def test_permissive_config_dir_mode_is_rejected(tmp_path: Path, bad_mode: int) -> None:
    workspace, helper = _make_private_workspace(tmp_path)
    (workspace / "config").chmod(bad_mode)
    _assert_all_surfaces_reject(workspace, helper)


@pytest.mark.parametrize("bad_mode", [0o640, 0o604, 0o644])
def test_permissive_config_file_mode_is_rejected(tmp_path: Path, bad_mode: int) -> None:
    workspace, helper = _make_private_workspace(tmp_path)
    for name in ("runtime.json", "playback.json"):
        (workspace / "config" / name).chmod(bad_mode)
    _assert_all_surfaces_reject(workspace, helper)


@pytest.mark.parametrize("target", ["dir", "file"])
def test_wrong_owner_uid_is_rejected_via_fstat(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    target: str,
) -> None:
    workspace, helper = _make_private_workspace(tmp_path)
    real_fstat = os.fstat
    foreign_uid = os.getuid() + 1

    def fake_fstat(fd: int):
        info = real_fstat(fd)
        is_dir = stat.S_ISDIR(info.st_mode)
        if is_dir != (target == "dir"):
            return info
        return SimpleNamespace(
            st_mode=info.st_mode,
            st_uid=foreign_uid,
            st_size=info.st_size,
        )

    monkeypatch.setattr(jobs.os, "fstat", fake_fstat)
    _assert_all_surfaces_reject(workspace, helper)


def test_oversize_config_file_is_rejected(tmp_path: Path) -> None:
    workspace, helper = _make_private_workspace(tmp_path)
    oversize_runtime = _runtime_payload(tmp_path) + (" " * (_MAX_BYTES + 1))
    oversize_playback = _playback_payload() + (" " * (_MAX_BYTES + 1))

    runtime_file = workspace / "config" / "runtime.json"
    runtime_file.write_text(oversize_runtime, encoding="utf-8")
    runtime_file.chmod(0o600)

    playback_file = workspace / "config" / "playback.json"
    playback_file.write_text(oversize_playback, encoding="utf-8")
    playback_file.chmod(0o600)

    _assert_all_surfaces_reject(workspace, helper)


def test_exact_256kib_config_file_is_allowed(tmp_path: Path) -> None:
    workspace, _ = _make_private_workspace(tmp_path)
    base = _playback_payload()
    exact = base + (" " * (_MAX_BYTES - len(base.encode("utf-8"))))
    playback_file = workspace / "config" / "playback.json"
    playback_file.write_text(exact, encoding="utf-8")
    playback_file.chmod(0o600)

    opener = _release_moment_opener(workspace, workspace)
    assert opener is not None
    assert opener.permitted() == frozenset({"lib-1"})
