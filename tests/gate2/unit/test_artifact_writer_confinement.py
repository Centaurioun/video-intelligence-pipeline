import hashlib
import subprocess
import sys
import time

import pytest

from gate2 import runner


def test_atomic_writer_does_not_follow_preexisting_temp_symlink(tmp_path):
    target = tmp_path / "stage.bin"
    sentinel = tmp_path / "outside.bin"
    sentinel.write_bytes(b"outside")
    target.with_name(target.name + ".tmp").symlink_to(sentinel)

    runner._write_atomic(tmp_path, target, b"replacement")

    assert sentinel.read_bytes() == b"outside"
    assert target.read_bytes() == b"replacement"


def test_atomic_writer_replaces_symlink_target_without_touching_destination(tmp_path):
    target = tmp_path / "stage.bin"
    sentinel = tmp_path / "outside.bin"
    sentinel.write_bytes(b"outside")
    target.symlink_to(sentinel)

    runner._write_atomic(tmp_path, target, b"stage")

    assert target.read_bytes() == b"stage"
    assert not target.is_symlink()
    assert sentinel.read_bytes() == b"outside"


def test_executor_refuses_artifact_directory_symlink_escape(tmp_path):
    repetition_dir = tmp_path / "rep"
    outside = tmp_path / "outside"
    repetition_dir.mkdir()
    outside.mkdir()
    (repetition_dir / "artifacts").symlink_to(outside, target_is_directory=True)
    fixture = runner.workload.generate(runner.workload.WorkloadSpec(
        jobs=1, stages=1, artifact_bytes=16, cost_units=1, seed=1,
        fault_position=0, f01_sha="1" * 40, c04_sha="2" * 40,
        e05_sha="3" * 40, config_digest="4" * 64,
    ))
    journal = runner.StageJournal(repetition_dir / "journal.jsonl")
    executor = runner._Executor(fixture, repetition_dir, journal)

    with pytest.raises((runner.RunRefusal, OSError)):
        executor._apply(0, 0)

    assert list(outside.iterdir()) == []
    assert not (repetition_dir / "journal.jsonl").exists()


def test_atomic_writer_keeps_directory_pinned_if_path_is_replaced(tmp_path, monkeypatch):
    repetition_dir = tmp_path / "rep"
    artifact_dir = repetition_dir / "artifacts"
    outside = tmp_path / "outside"
    artifact_dir.mkdir(parents=True)
    outside.mkdir()
    sentinel = outside / "stage.bin"
    sentinel.write_bytes(b"outside")
    original_replace = runner.os.replace
    replaced = False

    def swap_directory_then_replace(source, destination, **kwargs):
        nonlocal replaced
        if not replaced:
            artifact_dir.rename(repetition_dir / "artifacts-original")
            artifact_dir.symlink_to(outside, target_is_directory=True)
            replaced = True
        return original_replace(source, destination, **kwargs)

    monkeypatch.setattr(runner.os, "replace", swap_directory_then_replace)
    runner._write_atomic(repetition_dir, artifact_dir / "stage.bin", b"stage")

    assert sentinel.read_bytes() == b"outside"
    assert (repetition_dir / "artifacts-original" / "stage.bin").read_bytes() == b"stage"


def test_writer_refuses_lexical_path_outside_repetition_root(tmp_path):
    repetition_dir = tmp_path / "rep"
    repetition_dir.mkdir()

    with pytest.raises(runner.RunRefusal, match="escapes repetition"):
        runner._write_atomic(repetition_dir, tmp_path / "outside.bin", b"stage")


def test_restart_replay_repairs_linked_matching_artifact(tmp_path):
    repetition_dir = tmp_path / "rep"
    repetition_dir.mkdir()
    fixture = runner.workload.generate(runner.workload.WorkloadSpec(
        jobs=1, stages=1, artifact_bytes=16, cost_units=1, seed=1,
        fault_position=0, f01_sha="1" * 40, c04_sha="2" * 40,
        e05_sha="3" * 40, config_digest="4" * 64,
    ))
    artifact = fixture.jobs[0].stages[0].artifact
    target = runner._artifact_path(repetition_dir, 0, 0)
    target.parent.mkdir(parents=True)
    sentinel = tmp_path / "outside.bin"
    sentinel.write_bytes(artifact)
    target.symlink_to(sentinel)
    journal = runner.StageJournal(repetition_dir / "journal.jsonl")
    journal.append_artifact(
        0, 0, hashlib.sha256(artifact).hexdigest(),
        runner.stage_work_digest(artifact, 0, 0, fixture.jobs[0].stages[0].cost_units),
        len(artifact),
    )
    executor = runner._Executor(fixture, repetition_dir, journal)

    executor._apply(0, 0)

    assert executor.idempotent_replays == 0
    assert executor.repairs == 1
    assert not target.is_symlink()
    assert target.read_bytes() == artifact
    assert sentinel.read_bytes() == artifact


def test_verifier_does_not_accept_linked_matching_artifact(tmp_path):
    repetition_dir = tmp_path / "rep"
    repetition_dir.mkdir()
    artifact = b"generated-stage"
    target = runner._artifact_path(repetition_dir, 0, 0)
    target.parent.mkdir(parents=True)
    sentinel = tmp_path / "outside.bin"
    sentinel.write_bytes(artifact)
    target.symlink_to(sentinel)
    journal = runner.StageJournal(repetition_dir / "journal.jsonl")
    journal.append_artifact(0, 0, hashlib.sha256(artifact).hexdigest(), "5" * 64,
                            len(artifact))
    journal.append_complete(0, 0)

    result = runner.verify_persisted_artifacts(repetition_dir)

    assert result["verified"] is False
    assert result["mismatches"] == 1
    assert sentinel.read_bytes() == artifact


def test_git_helper_times_out_on_hung_child_and_refuses_run(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_git = bin_dir / "git"
    fake_git.write_text(f"#!{sys.executable}\nimport time\ntime.sleep(1.0)\n", encoding="utf-8")
    fake_git.chmod(0o700)
    monkeypatch.setenv("PATH", f"{bin_dir}")
    monkeypatch.setattr(runner, "_GIT_TIMEOUT_SECONDS", 0.05, raising=False)

    started = time.monotonic()
    with pytest.raises(runner.RunRefusal, match="timed out"):
        runner._git(tmp_path, "rev-parse", "HEAD")
    assert time.monotonic() - started < 0.5


def test_source_binding_does_not_swallow_merge_base_timeout(tmp_path, monkeypatch):
    seen_timeouts: list[float | None] = []

    def fake_run(cmd, **kwargs):
        seen_timeouts.append(kwargs.get("timeout"))
        subcmd = cmd[3]
        if subcmd == "merge-base":
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=kwargs.get("timeout", 15.0))
        return subprocess.CompletedProcess(cmd, 0, stdout="deadbeef\n" if subcmd == "rev-parse" else "", stderr="")

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    with pytest.raises(runner.RunRefusal, match="timed out"):
        runner._source_binding(tmp_path, None)
    assert seen_timeouts == [15.0, 15.0, 15.0, 15.0]


def test_dependency_binding_times_out_on_is_ancestor_check(tmp_path, monkeypatch):
    seen_timeouts: list[float | None] = []

    def fake_run(cmd, **kwargs):
        seen_timeouts.append(kwargs.get("timeout"))
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=kwargs.get("timeout", 15.0))

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    with pytest.raises(runner.RunRefusal, match="timed out"):
        runner._dependency_binding(tmp_path, {"F01": {"sha": "1" * 40, "tree": "2" * 40}})
    assert seen_timeouts == [15.0]


@pytest.mark.parametrize("bad_timeout", [0, -1.0, float("nan"), float("inf"), True])
def test_git_helper_rejects_invalid_timeout(tmp_path, bad_timeout):
    with pytest.raises(runner.RunRefusal, match="invalid git timeout"):
        runner._git(tmp_path, "rev-parse", "HEAD", timeout=bad_timeout)


def test_cli_run_refuses_on_git_timeout_without_creating_output(tmp_path, monkeypatch, capsys):
    from gate2.cli import main

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_git = bin_dir / "git"
    fake_git.write_text(f"#!{sys.executable}\nimport time\ntime.sleep(1.0)\n", encoding="utf-8")
    fake_git.chmod(0o700)
    monkeypatch.setenv("PATH", f"{bin_dir}")
    monkeypatch.setattr(runner, "_GIT_TIMEOUT_SECONDS", 0.05, raising=False)

    out_dir = tmp_path / "cli-timeout"
    started = time.monotonic()
    rc = main(["run", "--out", str(out_dir)])
    elapsed = time.monotonic() - started

    err = capsys.readouterr().err
    assert rc == 2
    assert "gate2: " in err
    assert "timed out" in err
    assert elapsed < 0.5
    assert not out_dir.exists()
