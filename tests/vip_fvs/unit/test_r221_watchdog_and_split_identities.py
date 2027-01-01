"""Process watchdog, git identity timeout, and split-module identity coverage tests."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pytest

from vip_fvs import eg2_qualification as eq
from vip_fvs._implementation_sources import BUILD_MODULES, QUALIFICATION, READ_MODULES
from vip_fvs.eg2_qualification import run_with_process_watchdog
from vip_fvs.ordinary_v2_build import _REQUIRED_BUILD_IMPLEMENTATIONS
from vip_fvs.personal_local_search import _QUERY_IMPLEMENTATION_MODULES
from vip_fvs.personal_local_video import (
    _PERSONAL_LOCAL_IMPLEMENTATION_PATHS,
    current_personal_local_application_implementation_sha256,
)


def test_timeout_preserves_partial_output_and_reaps_child(tmp_path):
    root = tmp_path / "evidence"
    with pytest.raises(TimeoutError, match="EG2_WATCHDOG_PROCESS_TIMEOUT"):
        run_with_process_watchdog(
            [sys.executable, "-c", "import time; print('ready', flush=True); time.sleep(10)"],
            timeout_seconds=0.5,
            work_root=root,
            campaign_id="vip-op06-b12",
        )
    assert (root / "stdout.partial.log").read_text().strip() == "ready"


def test_watchdog_allows_slow_valid_child_and_rejects_invalid_timeouts(tmp_path: Path):
    completed = run_with_process_watchdog(
        [sys.executable, "-c", "import time; time.sleep(0.03); print('ok')"],
        timeout_seconds=0.5,
        work_root=tmp_path / "slow-valid",
        campaign_id="vip-op06-b12",
    )
    assert completed.returncode == 0
    assert completed.stdout.strip() == "ok"

    for bad_timeout in (0, -1.0, True, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="EG2_WATCHDOG_TIMEOUT_INVALID"):
            run_with_process_watchdog(
                [sys.executable, "-c", "print('never')"],
                timeout_seconds=bad_timeout,  # type: ignore[arg-type]
                work_root=tmp_path / f"bad-{bad_timeout}",
                campaign_id="vip-op06-b12",
            )


def test_candidate_git_identity_bounds_subprocesses_and_fails_on_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    commit = "a" * 40
    tree = "b" * 40
    release = {"candidate_commit": commit, "candidate_tree": tree}
    record = {"source_commit": commit, "source_tree": tree}
    real_check_output = subprocess.check_output
    real_check_call = subprocess.check_call
    seen_timeouts: list[tuple[str, object]] = []

    def fake_check_output(cmd, *args, **kwargs):
        seen_timeouts.append(("check_output", kwargs.get("timeout")))
        return f"{tree}\n" if "HEAD^{tree}" in cmd else f"{commit}\n"

    def fake_check_call(cmd, *args, **kwargs):
        seen_timeouts.append(("check_call", kwargs.get("timeout")))
        return 0

    monkeypatch.setattr(eq.subprocess, "check_output", fake_check_output)
    monkeypatch.setattr(eq.subprocess, "check_call", fake_check_call)
    assert eq._verify_candidate_git_identity(tmp_path, release, record) == commit
    assert seen_timeouts == [
        ("check_output", 15.0),
        ("check_output", 15.0),
        ("check_call", 15.0),
    ]

    monkeypatch.setattr(
        eq.subprocess,
        "check_output",
        lambda cmd, *a, **k: real_check_output(
            [sys.executable, "-c", f"import time; time.sleep(0.03); print({(tree if 'HEAD^{tree}' in cmd else commit)!r})"],
            text=True,
            timeout=k.get("timeout"),
        ),
    )
    monkeypatch.setattr(
        eq.subprocess,
        "check_call",
        lambda cmd, *a, **k: real_check_call(
            [sys.executable, "-c", "import time; time.sleep(0.03)"],
            timeout=k.get("timeout"),
        ),
    )
    assert eq._verify_candidate_git_identity(tmp_path, release, record, timeout=0.5) == commit

    monkeypatch.setattr(
        eq.subprocess,
        "check_output",
        lambda cmd, *a, **k: real_check_output(
            [sys.executable, "-c", "import time; time.sleep(2)"],
            text=True,
            timeout=k.get("timeout"),
        ),
    )
    with pytest.raises(ValueError, match="EG2_CANDIDATE_GIT_TIMEOUT"):
        eq._verify_candidate_git_identity(tmp_path, release, record, timeout=0.05)

    monkeypatch.setattr(eq.subprocess, "check_output", fake_check_output)
    monkeypatch.setattr(
        eq.subprocess,
        "check_call",
        lambda cmd, *a, **k: real_check_call(
            [sys.executable, "-c", "import time; time.sleep(2)"],
            timeout=k.get("timeout"),
        ),
    )
    with pytest.raises(ValueError, match="EG2_CANDIDATE_GIT_TIMEOUT"):
        eq._verify_candidate_git_identity(tmp_path, release, record, timeout=0.05)


def test_split_modules_are_bound_to_build_and_personal_identities():
    root = Path(__file__).resolve().parents[3]
    for prefix in ("src/vip_fvs/_eg2_qualification_", "src/vip_fvs/_ordinary_v2_evidence_",
                   "experiments/persistent_local_index/_video_persistence_"):
        modules = {p.relative_to(root).as_posix() for p in root.glob(prefix + "*.py")}
        assert modules
        assert modules <= _REQUIRED_BUILD_IMPLEMENTATIONS
        assert modules.issubset(_PERSONAL_LOCAL_IMPLEMENTATION_PATHS)
        if "_eg2_" not in prefix:
            assert modules.issubset(_QUERY_IMPLEMENTATION_MODULES)


def test_personal_application_commitment_tracks_split_sources(tmp_path):
    for name in _PERSONAL_LOCAL_IMPLEMENTATION_PATHS:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(name.encode())
    before = current_personal_local_application_implementation_sha256(tmp_path)
    for name in BUILD_MODULES:
        path = tmp_path / name
        path.write_bytes(b"mutation")
        assert current_personal_local_application_implementation_sha256(tmp_path) != before, name
        path.write_bytes(name.encode())
    assert current_personal_local_application_implementation_sha256(tmp_path) == before


def test_split_runtime_and_session_have_complete_identity_coverage():
    root = Path(__file__).resolve().parents[3]
    for group in ("pilot_runtime", "local_v2_session", "personal_local_video"):
        paths = {p.relative_to(root).as_posix() for p in root.glob(f"src/vip_fvs/_{group}_*.py")}
        assert paths
        paths.add(f"src/vip_fvs/{group}.py")
        assert paths <= _REQUIRED_BUILD_IMPLEMENTATIONS
        assert paths.issubset(_PERSONAL_LOCAL_IMPLEMENTATION_PATHS)
        assert paths.issubset(READ_MODULES if group == "personal_local_video" else QUALIFICATION)


def test_personal_search_identity_covers_authorization_and_gate():
    root = Path(__file__).resolve().parents[3]
    helpers = {p.relative_to(root).as_posix() for p in root.glob("src/vip_fvs/_personal_local_search_*.py")}
    assert helpers
    assert helpers.issubset(_QUERY_IMPLEMENTATION_MODULES)
