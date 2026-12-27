from pathlib import Path
import subprocess
import sys
import os
import time

import pytest

from scripts.vip_benchmarks import op05_f22_resource_monitor as monitor
from scripts.vip_benchmarks.op05_f22_resource_monitor import _rss_bytes, _tree_bytes


def test_tree_bytes_counts_files_and_ignores_directories(tmp_path: Path) -> None:
    (tmp_path / "clips").mkdir()
    (tmp_path / "clips" / "a.mp4").write_bytes(b"12345")
    (tmp_path / "index.bin").write_bytes(b"abc")

    assert _tree_bytes(tmp_path) == 8


def test_tree_bytes_rejects_symlinks(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.write_text("data", encoding="utf-8")
    link = tmp_path / "link"
    try:
        link.symlink_to(target)
    except (NotImplementedError, OSError):
        pytest.skip("symlinks unavailable")

    with pytest.raises(ValueError, match="SYMLINK_IN_TEMP_TREE"):
        _tree_bytes(tmp_path)


def test_rss_bytes_parses_kib_and_handles_missing_process(monkeypatch) -> None:
    class Result:
        returncode = 0
        stdout = "  1234\n"

    monkeypatch.setattr(
        "scripts.vip_benchmarks.op05_f22_resource_monitor.subprocess.run",
        lambda *args, **kwargs: Result(),
    )
    assert _rss_bytes(42) == 1234 * 1024

    class Missing:
        returncode = 1
        stdout = ""

    monkeypatch.setattr(
        "scripts.vip_benchmarks.op05_f22_resource_monitor.subprocess.run",
        lambda *args, **kwargs: Missing(),
    )
    assert _rss_bytes(42) is None


def test_run_monitor_rejects_iterations_above_bound() -> None:
    with pytest.raises(ValueError, match="between 1 and 5"):
        monitor.run_monitor(iterations=6)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"timeout_seconds": 301}, "timeout_seconds must be between 1 and 300"),
        ({"interval_ms": 1001}, "interval_ms must be between 1 and 1000"),
    ],
)
def test_run_monitor_rejects_unbounded_timing_options(kwargs, message) -> None:
    with pytest.raises(ValueError, match=message):
        monitor.run_monitor(**kwargs)


def test_sleep_for_sample_never_exceeds_remaining_deadline(monkeypatch) -> None:
    slept: list[float] = []
    monkeypatch.setattr(monitor.time, "sleep", slept.append)

    monitor._sleep_for_sample(deadline=15.0, interval_seconds=1.0, now=14.8)

    assert slept == pytest.approx([0.2])


def test_public_command_contains_no_local_paths() -> None:
    rendered = " ".join(monitor._public_command(5, 10, 60))
    assert not rendered.startswith("/")
    assert "harness-result.json" not in rendered
    assert rendered == (
        "<python> scripts/vip_benchmarks/op05_f22_resource_monitor.py --iterations 5 "
        "--interval-ms 10 --timeout-seconds 60 --json-out <output.json>"
    )


def test_monitor_exception_terminates_and_reaps_child(monkeypatch) -> None:
    children: list[subprocess.Popen[str]] = []
    real_popen = subprocess.Popen

    def fake_popen(*_args, **_kwargs):
        proc = real_popen(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
        )
        children.append(proc)
        return proc

    monkeypatch.setattr(monitor.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(monitor, "_rss_bytes", lambda _pid: (_ for _ in ()).throw(RuntimeError("sample failure")))

    with pytest.raises(RuntimeError, match="sample failure"):
        monitor.run_monitor(iterations=1, timeout_seconds=10)

    assert len(children) == 1
    assert children[0].poll() is not None
    assert children[0].returncode is not None


def test_timeout_terminates_and_reaps_child(monkeypatch) -> None:
    children: list[subprocess.Popen[str]] = []
    real_popen = subprocess.Popen

    def fake_popen(*_args, **_kwargs):
        proc = real_popen(
            [sys.executable, "-c", "import time; time.sleep(30)"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True,
        )
        children.append(proc)
        return proc

    monkeypatch.setattr(monitor.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(monitor, "_rss_bytes", lambda _pid: None)

    with pytest.raises(TimeoutError, match="F22_GENERATED_HARNESS_TIMEOUT"):
        monitor.run_monitor(iterations=1, interval_ms=10, timeout_seconds=1)

    assert len(children) == 1
    assert children[0].poll() is not None
    assert children[0].returncode is not None


@pytest.mark.skipif(os.name != "posix", reason="process-group cleanup is POSIX-specific")
def test_terminate_process_group_kills_descendant_after_leader_exits(tmp_path: Path) -> None:
    marker = tmp_path / "descendant-survived"
    child_code = (
        "import time; from pathlib import Path; time.sleep(1); "
        f"Path({str(marker)!r}).write_text('alive')"
    )
    parent_code = "import subprocess,sys; subprocess.Popen([sys.executable, '-c', sys.argv[1]]);"
    proc = subprocess.Popen(
        [sys.executable, "-c", parent_code, child_code],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
    )
    proc.wait(timeout=5)

    monitor._terminate_process_tree(proc, grace_seconds=0.1)
    time.sleep(1.1)

    assert not marker.exists()
