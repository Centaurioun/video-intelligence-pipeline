"""Unit tests for MultiSourceRunJournal UNCHANGED batching and PENDING rewrite elision."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from vip_fvs.multi_source_recovery import MultiSourceRunJournal, SCHEMA, start_or_resume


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


def test_unchanged_batch_persists_once_for_1000_videos(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    entries = _make_entries("vid", 1000)
    old = _Manifest("old-1000", *entries)
    new = _Manifest("new-1000", *entries)
    path = tmp_path / "journal.json"

    journal = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    persist_calls = _count_persists(monkeypatch)

    index_calls: list[str] = []
    remove_calls: list[str] = []
    journal.run(lambda e: index_calls.append(str(e.source_path)), lambda loc: remove_calls.append(loc))

    assert len(persist_calls) == 1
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

    indexed: list[str] = []
    journal.run(lambda e: indexed.append(str(e.source_path)) or "INDEXED", lambda _loc: None)

    assert len(indexed) == 50
    assert len(persist_calls) == 1
    assert not journal.transition_log_path.exists()
    assert all(op.state == "COMPLETE" and op.error is None for op in journal.operations)

    # Verify mid-batch crash leaves interrupted and remaining operations as PENDING on disk
    crash_path = tmp_path / "journal_crash.json"
    crash_journal = start_or_resume(crash_path, old, new, generation_id="g1", space_id="s1")
    crash_persists = _count_persists(monkeypatch)
    seen = 0

    def crash_on_25(entry: _Entry) -> str:
        nonlocal seen
        seen += 1
        if seen == 25:
            raise SystemExit("simulated crash mid-batch")
        return "INDEXED"

    with pytest.raises(SystemExit, match="simulated crash mid-batch"):
        crash_journal.run(crash_on_25, lambda _loc: None)

    # 24 completed operations persisted in sidecar without mid-run full snapshot rewrites
    assert len(crash_persists) == 0
    assert crash_journal.transition_log_path.exists()
    reloaded = start_or_resume(crash_path, old, new, generation_id="g1", space_id="s1")
    states = [op.state for op in reloaded.operations]
    assert states.count("COMPLETE") == 24
    assert states.count("PENDING") == 26
    assert reloaded.operations[24].state == "PENDING"
    assert reloaded.operations[24].error is None

    # Resume finishes remaining 26 operations and compacts with a single _persist call
    crash_persists.clear()
    reloaded.run(lambda _e: "INDEXED", lambda _loc: None)
    assert len(crash_persists) == 1
    assert not reloaded.transition_log_path.exists()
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

    journal.run(lambda _e: "INDEXED", lambda _loc: None)

    assert len(persist_calls) == 1
    assert not journal.transition_log_path.exists()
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

    reloaded = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
    by_locator_before = {op.locator: (op.state, op.error) for op in reloaded.operations}
    assert by_locator_before["A"][0] == "FAILED"
    assert by_locator_before["added"][0] == "FAILED"
    assert by_locator_before["gone"] == ("DEFERRED", "DEFERRED_REPLACEMENT_FAILED")

    observed_disk_states_in_callback: dict[str, tuple[str, str | None]] = {}

    def read_disk_state(locator: str) -> tuple[str, str | None]:
        recovered = start_or_resume(path, old, new, generation_id="g1", space_id="s1")
        rec = next(item for item in recovered.operations if item.locator == locator)
        return rec.state, rec.error

    def replay_index(entry: _Entry) -> str:
        loc = str(entry.source_path)
        observed_disk_states_in_callback[loc] = read_disk_state(loc)
        return "INDEXED"

    def replay_remove(locator: str) -> None:
        observed_disk_states_in_callback[locator] = read_disk_state(locator)

    reloaded.run(replay_index, replay_remove)

    # Every replayed FAILED/DEFERRED operation must have persisted PENDING (error=None) BEFORE callback
    assert observed_disk_states_in_callback["A"] == ("PENDING", None)
    assert observed_disk_states_in_callback["added"] == ("PENDING", None)
    assert observed_disk_states_in_callback["gone"] == ("PENDING", None)
    assert all(op.state == "COMPLETE" and op.error is None for op in reloaded.operations)
