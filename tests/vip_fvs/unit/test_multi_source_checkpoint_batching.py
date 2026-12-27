"""Unit tests for MultiSourceRunJournal bounded checkpoint batching and adaptive flush intervals."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import pytest

from vip_fvs._multi_source_wal import JournalWalWriter, wal_path_for
from vip_fvs.multi_source_lifecycle import plan_multi_source_reconciliation
from vip_fvs.multi_source_recovery import MultiSourceRunJournal, start_or_resume


class _Entry:
    def __init__(self, locator: str, digest: str, revision: str):
        self.source_path = Path(locator)
        self.source_sha256 = digest
        self.revision_id = revision


class _Manifest:
    def __init__(self, label: str, *entries: _Entry):
        self.entries = tuple(entries)
        self.manifest_digest = hashlib.sha256(label.encode("utf-8")).hexdigest()


def _make_entries(prefix: str, count: int, *, revision: str = "r1") -> list[_Entry]:
    return [
        _Entry(
            f"/archive/{prefix}_{idx:04d}.mp4",
            hashlib.sha256(f"{prefix}:{idx}".encode("utf-8")).hexdigest(),
            f"{revision}:{idx}",
        )
        for idx in range(count)
    ]


def _count_persists(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    calls: list[int] = []
    original_persist = MultiSourceRunJournal._persist

    def wrapped(self: MultiSourceRunJournal) -> None:
        calls.append(len(self.operations))
        return original_persist(self)

    monkeypatch.setattr(MultiSourceRunJournal, "_persist", wrapped)
    return calls


def _count_wal_flushes(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    calls: list[int] = []
    original_flush = JournalWalWriter.flush

    def wrapped(self: JournalWalWriter) -> None:
        if self._pending:
            calls.append(len(self._pending))
        return original_flush(self)

    monkeypatch.setattr(JournalWalWriter, "flush", wrapped)
    return calls


def test_batched_checkpoint_size_16_flushes_wal_at_most_ceil_k_over_b(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    added = _make_entries("batch_add", 50)
    old, new = _Manifest("empty-default"), _Manifest("new-50-default", *added)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=16)
    assert journal.checkpoint_batch_size == 16
    persist_calls = _count_persists(monkeypatch)
    wal_flushes = _count_wal_flushes(monkeypatch)

    journal.run(lambda _e: "INDEXED", lambda _loc: None)

    assert len(wal_flushes) == math.ceil(50 / 16)
    assert len(persist_calls) == 1
    assert not wal_path_for(path).exists()
    assert all(op.state == "COMPLETE" and op.error is None for op in journal.operations)

    # Mixed 200 UNCHANGED + 50 ADDED: 4 WAL flushes + 1 final compaction
    unchanged = _make_entries("same_default", 200)
    mixed_path = tmp_path / "journal_mixed.json"
    mixed = start_or_resume(
        mixed_path,
        _Manifest("old-mixed-d", *unchanged),
        _Manifest("new-mixed-d", *unchanged, *added),
        generation_id="g1",
        space_id="s1",
        checkpoint_batch_size=16,
    )
    persist_calls.clear()
    wal_flushes.clear()
    mixed.run(lambda _e: "INDEXED", lambda _loc: None)
    assert len(wal_flushes) == math.ceil(50 / 16)
    assert len(persist_calls) == 1


def _pre_fail_added_ops(journal: MultiSourceRunJournal) -> None:
    for op in journal.operations:
        if op.action == "ADDED":
            op.state, op.error = "FAILED", "RuntimeError:boom"
    journal._persist()


def test_removal_sweep_200_deferred_persists_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old_entries = _make_entries("old_loc", 200)
    # Replacements share identical content digests at new locators; failing their index defers all 200 removals.
    new_entries = [
        _Entry(f"/archive/moved_{idx:04d}.mp4", entry.source_sha256, f"r2:{idx}")
        for idx, entry in enumerate(old_entries)
    ]
    old, new = _Manifest("old-def-200", *old_entries), _Manifest("new-def-200", *new_entries)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=16)
    _pre_fail_added_ops(journal)

    persist_calls = _count_persists(monkeypatch)
    records = {op.operation_id: op for op in journal.operations}
    plan = plan_multi_source_reconciliation(old, new)
    errors = journal._run_removal_operations(plan.operations, records, lambda _loc: None)

    assert errors == []
    assert len(persist_calls) == 1
    deferred_ops = [op for op in journal.operations if op.action == "REMOVED"]
    assert len(deferred_ops) == 200
    assert all(op.state == "DEFERRED" and op.error == "DEFERRED_REPLACEMENT_FAILED" for op in deferred_ops)

    # Re-running removal sweep while still deferred performs 0 additional _persist calls.
    persist_calls.clear()
    journal._run_removal_operations(plan.operations, records, lambda _loc: None)
    assert len(persist_calls) == 0


def test_replay_50_failed_persists_pending_once_before_any_callback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    added = _make_entries("fail50", 50)
    old, new = _Manifest("empty-f50"), _Manifest("new-f50", *added)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=16)
    with pytest.raises(RuntimeError, match="transient"):
        journal.run(lambda _e: (_ for _ in ()).throw(RuntimeError("transient")), lambda _loc: None)

    reloaded = start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=16)
    assert all(op.state == "FAILED" for op in reloaded.operations)

    wal_flushes = _count_wal_flushes(monkeypatch)
    persist_calls = _count_persists(monkeypatch)
    flushes_before_first_callback: list[int] = []
    observed_disk_states: list[tuple[str, str | None]] = []

    def replay_index(entry: _Entry) -> str:
        if not flushes_before_first_callback:
            flushes_before_first_callback.append(len(wal_flushes))
        replayed = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
        rec = next(item for item in replayed.operations if item.locator == str(entry.source_path))
        observed_disk_states.append((rec.state, rec.error))
        return "INDEXED"

    reloaded.run(replay_index, lambda _loc: None)

    assert flushes_before_first_callback == [1]
    assert len(observed_disk_states) == 50
    assert all(state == ("PENDING", None) for state in observed_disk_states)
    # 1 upfront PENDING flush + ceil(50 / 16) completion flushes
    assert len(wal_flushes) == 1 + math.ceil(50 / 16)
    assert len(persist_calls) == 1
    assert all(op.state == "COMPLETE" and op.error is None for op in reloaded.operations)


@pytest.mark.parametrize("exc_type", [SystemExit, KeyboardInterrupt])
def test_mid_batch_interrupt_flushes_in_finally_and_resumes_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exc_type: type[BaseException]
) -> None:
    added = _make_entries("stop", 50)
    old, new = _Manifest("empty-stop"), _Manifest("new-stop", *added)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=16)
    wal_flushes = _count_wal_flushes(monkeypatch)
    persist_calls = _count_persists(monkeypatch)
    seen = 0

    def stop_on_25(_entry: _Entry) -> str:
        nonlocal seen
        seen += 1
        if seen == 25:
            raise exc_type("simulated stop")
        return "INDEXED"

    with pytest.raises(exc_type):
        journal.run(stop_on_25, lambda _loc: None)

    # 1st WAL checkpoint at op 16, 2nd WAL flush in finally for ops 17..24, 1 compaction persist
    assert len(wal_flushes) == 2
    assert len(persist_calls) == 1
    reloaded = start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=16)
    assert [op.state for op in reloaded.operations].count("COMPLETE") == 24
    assert [op.state for op in reloaded.operations].count("PENDING") == 26

    replayed: list[str] = []
    reloaded.run(lambda e: replayed.append(str(e.source_path)) or "INDEXED", lambda _loc: None)
    assert len(replayed) == 26
    assert all(op.state == "COMPLETE" for op in reloaded.operations)


def _install_hard_kill_hooks(monkeypatch: pytest.MonkeyPatch, flag: list[bool]) -> None:
    original_flush = MultiSourceRunJournal._flush_dirty
    original_finalize = MultiSourceRunJournal._finalize_wal

    def skip_finally_flush(self: MultiSourceRunJournal) -> None:
        if not flag[0]:
            original_flush(self)

    def skip_finally_finalize(self: MultiSourceRunJournal, writer: JournalWalWriter) -> None:
        if flag[0]:
            writer.close()
            self._wal_writer = None
            return
        original_finalize(self, writer)

    monkeypatch.setattr(MultiSourceRunJournal, "_flush_dirty", skip_finally_flush)
    monkeypatch.setattr(MultiSourceRunJournal, "_finalize_wal", skip_finally_finalize)


def test_simulated_hard_crash_skipping_finally_replays_uncommitted_window_idempotently(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    added = _make_entries("hard", 50)
    old, new = _Manifest("empty-hard"), _Manifest("new-hard", *added)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=16)
    side_effects: set[str] = set()
    executions: list[str] = []
    hard_killed = [False]
    _install_hard_kill_hooks(monkeypatch, hard_killed)

    def kill_after_24(entry: _Entry) -> str:
        loc = str(entry.source_path)
        executions.append(loc)
        side_effects.add(loc)
        if len(executions) == 24:
            # Simulate SIGKILL: drop pending dirty flush and compaction in finally.
            hard_killed[0] = True
            raise SystemExit("simulated SIGKILL")
        return "INDEXED"

    with pytest.raises(SystemExit, match="simulated SIGKILL"):
        journal.run(kill_after_24, lambda _loc: None)

    monkeypatch.undo()
    reloaded = start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=16)
    # Only the first WAL checkpoint (16 ops) reached disk; ops 17..24 (8 <= B-1) remain PENDING.
    assert [op.state for op in reloaded.operations].count("COMPLETE") == 16
    assert [op.state for op in reloaded.operations].count("PENDING") == 34

    replayed: list[str] = []

    def idempotent_index(entry: _Entry) -> str:
        loc = str(entry.source_path)
        replayed.append(loc)
        side_effects.add(loc)
        return "INDEXED"

    reloaded.run(idempotent_index, lambda _loc: None)
    assert len(replayed) == 34
    assert len(side_effects) == 50
    assert all(op.state == "COMPLETE" for op in reloaded.operations)


def test_checkpoint_interval_seconds_flushes_when_elapsed_exceeds_threshold(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import vip_fvs.multi_source_recovery as recovery_mod

    now = [100.0]
    monkeypatch.setattr(recovery_mod.time, "monotonic", lambda: now[0])

    added = _make_entries("timed", 10)
    old, new = _Manifest("empty-timed"), _Manifest("new-timed", *added)
    path = tmp_path / "journal.json"

    journal = start_or_resume(
        path,
        old,
        new,
        generation_id="g1",
        space_id="s1",
        checkpoint_batch_size=100,
        checkpoint_interval_seconds=5.0,
    )
    wal_flushes = _count_wal_flushes(monkeypatch)
    persist_calls = _count_persists(monkeypatch)

    def slow_index(_entry: _Entry) -> str:
        now[0] += 2.0
        return "INDEXED"

    journal.run(slow_index, lambda _loc: None)
    # Op 3 reaches elapsed=6.0 (>=5.0 -> flush #1), op 6 reaches +6.0 (flush #2),
    # op 9 reaches +6.0 (flush #3), op 10 flushes in finally (#4).
    assert len(wal_flushes) == 4
    assert len(persist_calls) == 1
    assert all(op.state == "COMPLETE" for op in journal.operations)


@pytest.mark.parametrize("bad_batch", [0, -1, -16, True, False, 1.5, "16"])
def test_invalid_checkpoint_batch_size_raises_value_error(tmp_path: Path, bad_batch: object) -> None:
    old, new = _Manifest("e1"), _Manifest("e2")
    path = tmp_path / "journal.json"
    with pytest.raises(ValueError, match="checkpoint_batch_size"):
        start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=bad_batch)  # type: ignore[arg-type]
    assert not path.exists()


@pytest.mark.parametrize("bad_interval", [-0.1, -5, float("nan"), float("inf"), float("-inf"), True, "1.0"])
def test_invalid_checkpoint_interval_raises_value_error(tmp_path: Path, bad_interval: object) -> None:
    old, new = _Manifest("e1"), _Manifest("e2")
    path = tmp_path / "journal.json"
    with pytest.raises(ValueError, match="checkpoint_interval_seconds"):
        start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_interval_seconds=bad_interval)  # type: ignore[arg-type]
    assert not path.exists()
