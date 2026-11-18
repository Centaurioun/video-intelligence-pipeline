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
