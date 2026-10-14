import hashlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from vip_v2_portfolio.journal import (
    AppendOnlyJournal,
    JournalConflict,
    JournalCorrupt,
    JournalPublishError,
    RefSnapshot,
)


class FakeGitRefStore:
    supports_atomic_expected_head = True

    def __init__(self):
        self._refs = {}
        self.fail_publish = False
        self.publish_barrier = None
        self._lock = threading.Lock()

    def read(self, ref):
        return self._refs.get(ref, RefSnapshot(head=None, content=b""))

    def publish(self, ref, *, expected_head, new_head, content):
        if self.publish_barrier is not None:
            self.publish_barrier.wait(timeout=5)
        if self.fail_publish:
            raise OSError("injected publish failure")
        with self._lock:
            current = self.read(ref)
            if current.head != expected_head:
                return False
            self._refs[ref] = RefSnapshot(head=new_head, content=content)
            return True


def test_competing_same_head_writers_only_publish_one_successor():
    store = FakeGitRefStore()
    store.publish_barrier = threading.Barrier(2)
    journals = [AppendOnlyJournal(store, "refs/test/journal") for _ in range(2)]

    def append(journal, kind):
        try:
            return journal.append({"kind": kind}, expected_head=None)
        except JournalConflict:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        heads = list(pool.map(lambda pair: append(*pair), zip(journals, ("one", "two"))))

    assert sum(head is not None for head in heads) == 1
    assert store.read("refs/test/journal").head in heads
    assert len(journals[0].entries()) == 1


def test_replay_rejects_sequence_gap_previous_hash_and_noncanonical_json():
    store = FakeGitRefStore()
    journal = AppendOnlyJournal(store, "refs/test/journal")
    journal.append({"kind": "one"}, expected_head=None)
    valid = store.read("refs/test/journal")
    rows = [json.loads(line) for line in valid.content.splitlines()]

    for mutate in (
        lambda row: row.update(sequence=2),
        lambda row: row.update(previous_hash="f" * 64),
    ):
        altered = [dict(row) for row in rows]
        mutate(altered[0])
        content = b"".join(
            json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"
            for row in altered
        )
        store._refs["refs/test/journal"] = RefSnapshot(hashlib.sha256(content).hexdigest(), content)
        with pytest.raises(JournalCorrupt):
            journal.entries()

    noncanonical = valid.content.replace(b'"kind":"one"', b'"kind": "one"')
    store._refs["refs/test/journal"] = RefSnapshot(hashlib.sha256(noncanonical).hexdigest(), noncanonical)
    with pytest.raises(JournalCorrupt):
        journal.entries()


def test_failed_publish_preserves_prior_snapshot():
    store = FakeGitRefStore()
    journal = AppendOnlyJournal(store, "refs/test/journal")
    head = journal.append({"kind": "one"}, expected_head=None)
    before = store.read("refs/test/journal")
    store.fail_publish = True

    with pytest.raises(JournalPublishError):
        journal.append({"kind": "two"}, expected_head=head)

    assert store.read("refs/test/journal") == before
    assert len(journal.entries()) == 1


def test_payload_is_canonical_utf8_and_hash_is_content_addressed():
    store = FakeGitRefStore()
    journal = AppendOnlyJournal(store, "refs/test/journal")
    head = journal.append({"label": "café", "kind": "started"}, expected_head=None)
    snapshot = store.read("refs/test/journal")
    assert snapshot.content.endswith(b"\n")
    assert "café".encode("utf-8") in snapshot.content
    assert head == hashlib.sha256(snapshot.content).hexdigest()


def test_append_validates_and_builds_from_one_snapshot_read():
    store = FakeGitRefStore()
    journal = AppendOnlyJournal(store, "refs/test/journal")
    journal.append({"kind": "one"}, expected_head=None)
    original_read = store.read
    expected = original_read("refs/test/journal").head
    calls = []

    def counted(ref):
        calls.append(ref)
        return original_read(ref)

    def publish_without_read_helper(ref, *, expected_head, new_head, content):
        current = store._refs.get(ref, RefSnapshot(head=None, content=b""))
        if current.head != expected_head:
            return False
        store._refs[ref] = RefSnapshot(head=new_head, content=content)
        return True

    store.read = counted
    store.publish = publish_without_read_helper
    journal.append({"kind": "two"}, expected_head=expected)
    assert calls == ["refs/test/journal"]


def test_non_string_payload_keys_are_rejected_before_store_mutation():
    store = FakeGitRefStore()
    journal = AppendOnlyJournal(store, "refs/test/journal")
    before = store.read("refs/test/journal")

    with pytest.raises(JournalCorrupt, match="keys must be strings"):
        journal.append({1: "a", "1": "b"}, expected_head=None)

    assert store.read("refs/test/journal") == before

    with pytest.raises(JournalCorrupt, match="keys must be strings"):
        journal.append({"nested": ({1: "a", "1": "b"},)}, expected_head=None)

    assert store.read("refs/test/journal") == before
