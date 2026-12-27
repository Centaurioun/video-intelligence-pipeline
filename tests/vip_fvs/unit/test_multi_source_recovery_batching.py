"""Unit tests for MultiSourceRunJournal UNCHANGED batching, delta WAL, checkpoint batching, and compaction."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

import pytest

from vip_fvs._multi_source_wal import (
    JournalWalWriter,
    WAL_SCHEMA,
    canonical_json_bytes,
    encode_wal_record,
    wal_path_for,
)
from vip_fvs.multi_source_recovery import (
    JournalRefusal,
    MultiSourceRunJournal,
    SCHEMA,
    start_or_resume,
)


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


def _count_wal_appends(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str | None]]:
    calls: list[tuple[str, str, str | None]] = []
    original_append = JournalWalWriter.append

    def wrapped(
        self: JournalWalWriter,
        operation_id: str,
        state: str,
        error: str | None,
    ) -> int:
        calls.append((operation_id, state, error))
        return original_append(self, operation_id, state, error)

    monkeypatch.setattr(JournalWalWriter, "append", wrapped)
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


def test_unchanged_batch_persists_once_for_1000_videos(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    entries = _make_entries("vid", 1000)
    old = _Manifest("old-1000", *entries)
    new = _Manifest("new-1000", *entries)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    persist_calls = _count_persists(monkeypatch)
    wal_appends = _count_wal_appends(monkeypatch)

    index_calls: list[str] = []
    remove_calls: list[str] = []
    journal.run(lambda e: index_calls.append(str(e.source_path)), lambda loc: remove_calls.append(loc))

    assert len(persist_calls) == 1
    assert wal_appends == []
    assert not wal_path_for(path).exists()
    assert index_calls == []
    assert remove_calls == []
    assert all(op.state == "COMPLETE" and op.error is None for op in journal.operations)

    # Verify canonical JSON schema and bytes on disk
    raw_bytes = path.read_bytes()
    assert raw_bytes == json.dumps(journal.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    parsed = json.loads(raw_bytes.decode("utf-8"))
    assert parsed["schema"] == SCHEMA
    assert len(parsed["operations"]) == 1000
    assert all(op["state"] == "COMPLETE" and op["error"] is None for op in parsed["operations"])

    # Resuming an already-complete journal performs 0 additional _persist calls
    persist_calls.clear()
    resumed = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    resumed.run(lambda e: index_calls.append(str(e.source_path)), lambda loc: remove_calls.append(loc))
    assert len(persist_calls) == 0


def test_first_pass_50_added_elides_pending_rewrites_and_preserves_crash_durability(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    added = _make_entries("added", 50)
    old = _Manifest("empty")
    new = _Manifest("new-50", *added)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    persist_calls = _count_persists(monkeypatch)
    wal_appends = _count_wal_appends(monkeypatch)

    indexed: list[str] = []
    journal.run(lambda e: indexed.append(str(e.source_path)) or "INDEXED", lambda _loc: None)

    assert len(indexed) == 50
    assert len(wal_appends) == 50
    assert len(persist_calls) == 1
    assert not wal_path_for(path).exists()
    assert all(op.state == "COMPLETE" and op.error is None for op in journal.operations)

    # Verify mid-batch crash leaves interrupted and remaining operations as PENDING on disk
    crash_path = tmp_path / "journal_crash.json"
    crash_journal = start_or_resume(crash_path, old, new, generation_id="g1", space_id="s1")
    crash_persists = _count_persists(monkeypatch)
    crash_appends = _count_wal_appends(monkeypatch)
    seen = 0

    def crash_on_25(entry: _Entry) -> str:
        nonlocal seen
        seen += 1
        if seen == 25:
            raise SystemExit("simulated crash mid-batch")
        return "INDEXED"

    with pytest.raises(SystemExit, match="simulated crash mid-batch"):
        crash_journal.run(crash_on_25, lambda _loc: None)

    # 24 completed operations appended to WAL and compacted once in finally; 25th stays PENDING
    assert len(crash_appends) == 24
    assert len(crash_persists) == 1
    assert not wal_path_for(crash_path).exists()
    reloaded = start_or_resume(crash_path, old, new, generation_id="g1", space_id="s1")
    states = [op.state for op in reloaded.operations]
    assert states.count("COMPLETE") == 24
    assert states.count("PENDING") == 26
    assert reloaded.operations[24].state == "PENDING"
    assert reloaded.operations[24].error is None

    # Resume finishes remaining 26 operations with 26 WAL appends and 1 final compaction
    crash_persists.clear()
    crash_appends.clear()
    reloaded.run(lambda _e: "INDEXED", lambda _loc: None)
    assert len(crash_appends) == 26
    assert len(crash_persists) == 1
    assert not wal_path_for(crash_path).exists()
    assert all(op.state == "COMPLETE" for op in reloaded.operations)


def test_mixed_unchanged_and_added_persists_at_most_k_plus_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    unchanged = _make_entries("same", 200)
    added = _make_entries("new", 50)
    old = _Manifest("old-mixed", *unchanged)
    new = _Manifest("new-mixed", *unchanged, *added)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    persist_calls = _count_persists(monkeypatch)
    wal_appends = _count_wal_appends(monkeypatch)

    journal.run(lambda _e: "INDEXED", lambda _loc: None)

    assert len(wal_appends) == 50
    assert len(persist_calls) == 1
    assert not wal_path_for(path).exists()
    assert all(op.state == "COMPLETE" and op.error is None for op in journal.operations)


def test_failed_and_deferred_replay_persists_pending_before_callback(tmp_path: Path) -> None:
    old = _Manifest(
        "old-replay",
        _Entry("A", "a" * 64, "r1"),
        _Entry("gone", "b" * 64, "r2"),
    )
    new = _Manifest(
        "new-replay",
        _Entry("A", "c" * 64, "r3"),
        _Entry("added", "b" * 64, "r4"),
    )
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    with pytest.raises(RuntimeError, match="transient failure"):
        journal.run(
            lambda _e: (_ for _ in ()).throw(RuntimeError("transient failure")),
            lambda _loc: None,
        )
    assert not wal_path_for(path).exists()

    reloaded = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    by_locator_before = {op.locator: (op.state, op.error) for op in reloaded.operations}
    assert by_locator_before["A"][0] == "FAILED"
    assert by_locator_before["added"][0] == "FAILED"
    assert by_locator_before["gone"] == ("DEFERRED", "DEFERRED_REPLACEMENT_FAILED")

    observed_disk_states_in_callback: dict[str, tuple[str, str | None]] = {}

    def read_durable_state(locator: str) -> tuple[str, str | None]:
        assert wal_path_for(path).exists()
        replayed = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
        rec = next(item for item in replayed.operations if item.locator == locator)
        return rec.state, rec.error

    def replay_index(entry: _Entry) -> str:
        loc = str(entry.source_path)
        observed_disk_states_in_callback[loc] = read_durable_state(loc)
        return "INDEXED"

    def replay_remove(locator: str) -> None:
        observed_disk_states_in_callback[locator] = read_durable_state(locator)

    reloaded.run(replay_index, replay_remove)

    # Every replayed FAILED/DEFERRED operation must have durably recorded PENDING (error=None) BEFORE callback
    assert observed_disk_states_in_callback["A"] == ("PENDING", None)
    assert observed_disk_states_in_callback["added"] == ("PENDING", None)
    assert observed_disk_states_in_callback["gone"] == ("PENDING", None)
    assert not wal_path_for(path).exists()
    assert all(op.state == "COMPLETE" and op.error is None for op in reloaded.operations)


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
    # Pre-fail the replacement index ops on disk so only the removal phase runs.
    for op in journal.operations:
        if op.action == "ADDED":
            op.state, op.error = "FAILED", "RuntimeError:boom"
    journal._persist()

    persist_calls = _count_persists(monkeypatch)
    records = {op.operation_id: op for op in journal.operations}
    from vip_fvs.multi_source_lifecycle import plan_multi_source_reconciliation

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


def test_simulated_hard_crash_skipping_finally_replays_uncommitted_window_idempotently(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    added = _make_entries("hard", 50)
    old, new = _Manifest("empty-hard"), _Manifest("new-hard", *added)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1", checkpoint_batch_size=16)
    side_effects: set[str] = set()
    executions: list[str] = []
    original_flush = MultiSourceRunJournal._flush_dirty
    original_finalize = MultiSourceRunJournal._finalize_wal
    hard_killed = False

    def kill_after_24(entry: _Entry) -> str:
        nonlocal hard_killed
        loc = str(entry.source_path)
        executions.append(loc)
        side_effects.add(loc)
        if len(executions) == 24:
            # Simulate SIGKILL: drop pending dirty flush and compaction in finally.
            hard_killed = True
            raise SystemExit("simulated SIGKILL")
        return "INDEXED"

    def skip_finally_flush(self: MultiSourceRunJournal) -> None:
        if hard_killed:
            return
        original_flush(self)

    def skip_finally_finalize(self: MultiSourceRunJournal, writer: JournalWalWriter) -> None:
        if hard_killed:
            writer.close()
            self._wal_writer = None
            return
        original_finalize(self, writer)

    monkeypatch.setattr(MultiSourceRunJournal, "_flush_dirty", skip_finally_flush)
    monkeypatch.setattr(MultiSourceRunJournal, "_finalize_wal", skip_finally_finalize)
    with pytest.raises(SystemExit, match="simulated SIGKILL"):
        journal.run(kill_after_24, lambda _loc: None)

    monkeypatch.setattr(MultiSourceRunJournal, "_flush_dirty", original_flush)
    monkeypatch.setattr(MultiSourceRunJournal, "_finalize_wal", original_finalize)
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
        path, old, new, generation_id="g1", space_id="s1",
        checkpoint_batch_size=100, checkpoint_interval_seconds=5.0,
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


def test_scale_1000_ops_500_mutating_writes_linear_bytes_and_persists_at_most_twice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    unchanged = _make_entries("keep", 500)
    added = _make_entries("add", 250)
    removed = _make_entries("drop", 250)
    old = _Manifest("old-1000-mix", *unchanged, *removed)
    new = _Manifest("new-1000-mix", *unchanged, *added)
    path = tmp_path / "journal.json"

    persist_calls = _count_persists(monkeypatch)
    dir_fsyncs = 0
    wal_bytes = 0
    original_fsync_dir = __import__("vip_fvs._multi_source_wal", fromlist=["fsync_dir"]).fsync_dir
    original_encode = encode_wal_record

    def track_dir_fsync(directory: Path) -> None:
        nonlocal dir_fsyncs
        dir_fsyncs += 1
        return original_fsync_dir(directory)

    def track_encode(seq: int, op_id: str, state: str, error: str | None) -> bytes:
        nonlocal wal_bytes
        line = original_encode(seq, op_id, state, error)
        wal_bytes += len(line)
        return line

    monkeypatch.setattr("vip_fvs._multi_source_wal.fsync_dir", track_dir_fsync)
    monkeypatch.setattr("vip_fvs.multi_source_recovery.fsync_dir", track_dir_fsync)
    monkeypatch.setattr("vip_fvs._multi_source_wal.encode_wal_record", track_encode)

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    snapshot_bytes = path.stat().st_size
    journal.run(lambda _e: "INDEXED", lambda _loc: None)

    assert len(persist_calls) == 2
    assert dir_fsyncs == 3  # initial snapshot + WAL creation + final compaction
    assert not wal_path_for(path).exists()
    total_bytes = (snapshot_bytes * 2) + wal_bytes
    quadratic_floor = snapshot_bytes * 500
    assert total_bytes < quadratic_floor // 50
    assert path.read_bytes() == json.dumps(
        journal.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def test_truncated_uncommitted_wal_tail_replays_cleanly_and_resumes(tmp_path: Path) -> None:
    entries = _make_entries("item", 4)
    old = _Manifest("empty")
    new = _Manifest("four", *entries)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    wal = wal_path_for(path)
    line1 = encode_wal_record(1, journal.operations[0].operation_id, "COMPLETE", None)
    line2 = encode_wal_record(2, journal.operations[1].operation_id, "COMPLETE", None)
    torn_tail = encode_wal_record(3, journal.operations[2].operation_id, "COMPLETE", None)[:-17]
    wal.write_bytes(line1 + line2 + torn_tail)

    replayed = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    assert [op.state for op in replayed.operations] == ["COMPLETE", "COMPLETE", "PENDING", "PENDING"]

    called: list[str] = []
    replayed.run(lambda e: called.append(str(e.source_path)) or "INDEXED", lambda _loc: None)
    assert len(called) == 2
    assert not wal.exists()
    assert all(op.state == "COMPLETE" for op in replayed.operations)


_FIELD_MUTATIONS: dict[str, tuple[str, object, bool]] = {
    "schema_mismatch": ("schema", "vip_fvs.other.v9", True),
    "unknown_operation_id": ("operation_id", "0" * 64, True),
    "invalid_state": ("state", "UNKNOWN", True),
    "invalid_error_type": ("error", 123, True),
    "extra_key": ("extra", True, False),
    "sha_mismatch": ("record_sha256", "f" * 64, False),
    "bool_seq": ("seq", True, True),
}


def _tampered_wal_payload(case: str, op_id: str) -> bytes:
    raw_cases = {
        "invalid_json": b"{not-json\n",
        "blank_line": b"\n",
        "non_monotonic_seq": encode_wal_record(1, op_id, "COMPLETE", None)
        + encode_wal_record(1, op_id, "PENDING", None),
        "zero_seq": encode_wal_record(0, op_id, "COMPLETE", None),
    }
    if case in raw_cases:
        return raw_cases[case]
    valid = json.loads(encode_wal_record(1, op_id, "COMPLETE", None).decode("utf-8"))
    key, value, rehash = _FIELD_MUTATIONS[case]
    valid[key] = value
    if rehash:
        body = {k: valid[k] for k in ("schema", "seq", "operation_id", "state", "error")}
        valid["record_sha256"] = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
    return json.dumps(valid, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"


@pytest.mark.parametrize(
    "case",
    [
        "invalid_json",
        "blank_line",
        "schema_mismatch",
        "unknown_operation_id",
        "invalid_state",
        "invalid_error_type",
        "extra_key",
        "sha_mismatch",
        "non_monotonic_seq",
        "zero_seq",
        "bool_seq",
    ],
)
def test_corrupt_committed_wal_fails_closed_before_callbacks(tmp_path: Path, case: str) -> None:
    entries = _make_entries("item", 2)
    old = _Manifest("empty")
    new = _Manifest("two", *entries)
    path = tmp_path / "journal.json"
    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")

    wal_path_for(path).write_bytes(_tampered_wal_payload(case, journal.operations[0].operation_id))
    with pytest.raises(JournalRefusal):
        start_or_resume(path, old, new, generation_id="g1", space_id="s1")


def test_orphan_wal_without_base_snapshot_fails_closed(tmp_path: Path) -> None:
    entries = _make_entries("item", 1)
    old = _Manifest("empty")
    new = _Manifest("one", *entries)
    path = tmp_path / "journal.json"
    wal_path_for(path).write_bytes(b"{}\n")
    with pytest.raises(JournalRefusal, match="orphan journal wal"):
        start_or_resume(path, old, new, generation_id="g1", space_id="s1")


def test_mid_run_compaction_triggers_when_wal_entries_exceed_threshold(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entries = _make_entries("mid", 10)
    old = _Manifest("empty")
    new = _Manifest("ten", *entries)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    monkeypatch.setattr(MultiSourceRunJournal, "_wal_compaction_threshold", lambda _self: 4)
    persist_calls = _count_persists(monkeypatch)

    journal.run(lambda _e: "INDEXED", lambda _loc: None)
    # 10 transitions with threshold 4: mid-run compact at entry 5, mid-run compact at entry 10 (5th after reset), 0 extra in finally
    assert len(persist_calls) == 2
    assert not wal_path_for(path).exists()
    assert all(op.state == "COMPLETE" for op in journal.operations)


@pytest.mark.parametrize(
    "malformed_state",
    [
        pytest.param(["COMPLETE"], id="array"),
        pytest.param({"state": "COMPLETE"}, id="object"),
        pytest.param(None, id="null"),
        pytest.param(123, id="number"),
        pytest.param(True, id="boolean"),
    ],
)
def test_malformed_wal_state_types_fail_closed_with_journal_refusal(
    tmp_path: Path, malformed_state: object
) -> None:
    entries = _make_entries("item", 2)
    old = _Manifest("empty")
    new = _Manifest("two", *entries)
    path = tmp_path / "journal.json"
    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")

    body = {
        "schema": WAL_SCHEMA,
        "seq": 1,
        "operation_id": journal.operations[0].operation_id,
        "state": malformed_state,
        "error": None,
    }
    record = dict(
        body,
        record_sha256=hashlib.sha256(canonical_json_bytes(body)).hexdigest(),
    )
    wal_path_for(path).write_bytes(canonical_json_bytes(record) + b"\n")

    with pytest.raises(JournalRefusal, match="invalid wal operation state"):
        start_or_resume(path, old, new, generation_id="g1", space_id="s1")


_ABRUPT_EXIT_CODE = 99
_ABRUPT_EXIT_CHILD_SCRIPT = """
import hashlib
import os
from pathlib import Path
import sys

from vip_fvs.multi_source_recovery import start_or_resume


class _Entry:
    def __init__(self, locator: str, digest: str, revision: str):
        self.source_path = Path(locator)
        self.source_sha256 = digest
        self.revision_id = revision


class _Manifest:
    def __init__(self, label: str, *entries: _Entry):
        self.entries = tuple(entries)
        self.manifest_digest = hashlib.sha256(label.encode("utf-8")).hexdigest()


entries = [
    _Entry(
        f"/archive/abrupt_{idx:04d}.mp4",
        hashlib.sha256(f"abrupt:{idx}".encode("utf-8")).hexdigest(),
        f"r1:{idx}",
    )
    for idx in range(6)
]
old = _Manifest("empty")
new = _Manifest("abrupt-6", *entries)
journal = start_or_resume(Path(sys.argv[1]), old, new, generation_id="g1", space_id="s1")
seen = 0


def index_then_abort(_entry: _Entry) -> str:
    global seen
    seen += 1
    if seen == 4:
        os._exit(99)
    return "INDEXED"


journal.run(index_then_abort, lambda _loc: None)
"""


def _run_abrupt_exit_child(journal_path: Path) -> subprocess.CompletedProcess[str]:
    repo_root = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    pythonpath_parts = [str(repo_root), str(repo_root / "src"), str(repo_root / "experiments")]
    existing = env.get("PYTHONPATH")
    if existing:
        pythonpath_parts.append(existing)
    env["PYTHONPATH"] = os.pathsep.join(pythonpath_parts)
    return subprocess.run(
        [sys.executable, "-c", _ABRUPT_EXIT_CHILD_SCRIPT, str(journal_path)],
        env=env,
        timeout=15,
        check=False,
        capture_output=True,
        text=True,
    )


def _read_wal_seq_states(wal_path: Path) -> list[tuple[int, str]]:
    raw_wal = wal_path.read_bytes()
    assert raw_wal.endswith(b"\n")
    pairs: list[tuple[int, str]] = []
    for line in raw_wal.splitlines():
        rec = json.loads(line.decode("utf-8"))
        pairs.append((rec["seq"], rec["state"]))
    return pairs


def _op_states(journal: MultiSourceRunJournal) -> list[str]:
    return [op.state for op in journal.operations]


def test_abrupt_process_exit_preserves_wal_and_resumes_cleanly(tmp_path: Path) -> None:
    """Verify abrupt process termination (os._exit) leaves committed WAL records that replay cleanly."""
    entries = _make_entries("abrupt", 6)
    old = _Manifest("empty")
    new = _Manifest("abrupt-6", *entries)
    path = tmp_path / "journal.json"

    proc = _run_abrupt_exit_child(path)
    assert proc.returncode == _ABRUPT_EXIT_CODE, proc.stderr

    wal = wal_path_for(path)
    assert wal.exists()
    assert _read_wal_seq_states(wal) == [(1, "COMPLETE"), (2, "COMPLETE"), (3, "COMPLETE")]

    snapshot = json.loads(path.read_text(encoding="utf-8"))
    assert [op["state"] for op in snapshot["operations"]] == ["PENDING"] * 6

    resumed = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    assert _op_states(resumed) == ["COMPLETE"] * 3 + ["PENDING"] * 3

    replayed_locators: list[str] = []

    def record_index(entry: _Entry) -> str:
        replayed_locators.append(str(entry.source_path))
        return "INDEXED"

    resumed.run(record_index, lambda _loc: None)
    assert replayed_locators == [str(e.source_path) for e in entries[3:]]
    assert not wal.exists()
    assert _op_states(resumed) == ["COMPLETE"] * 6
