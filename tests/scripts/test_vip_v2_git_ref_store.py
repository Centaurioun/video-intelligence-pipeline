import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
from threading import Barrier
from uuid import uuid4

import pytest

from vip_v2_portfolio.git_ref_store import GitRefStore
from vip_v2_portfolio.journal import AppendOnlyJournal, JournalConflict, RefSnapshot


SCRATCH_REPOSITORY = Path("/tmp/vipv2-f4-cas-20261013-01.git")


def _git(*args: str, input: bytes | None = None, check: bool = True) -> bytes:
    result = subprocess.run(
        ["git", "-C", os.fspath(SCRATCH_REPOSITORY), *args],
        input=input,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=check,
    )
    return result.stdout.strip()


@pytest.fixture
def ref_name():
    return f"refs/vipv2-f4-test/{uuid4().hex}"


def test_reads_absent_ref_as_empty_content_and_null_head(ref_name):
    store = GitRefStore(SCRATCH_REPOSITORY)

    assert store.read(ref_name) == RefSnapshot(head=None, content=b"")


def test_append_publishes_canonical_content_and_expected_parent(ref_name):
    store = GitRefStore(SCRATCH_REPOSITORY)
    journal = AppendOnlyJournal(store, ref_name)

    head = journal.append({"kind": "test"}, expected_head=None)
    snapshot = store.read(ref_name)
    commit = _git("rev-parse", ref_name).decode()

    assert snapshot.head == hashlib.sha256(snapshot.content).hexdigest() == head
    assert snapshot.content.endswith(b"\n")
    assert _git("show", f"{commit}:journal.jsonl") == snapshot.content.rstrip(b"\n")
    assert _git("rev-list", "--parents", "-n", "1", commit).decode().split() == [commit]


def test_stale_writer_is_rejected_after_another_writer_advances_ref(ref_name):
    first_store = GitRefStore(SCRATCH_REPOSITORY)
    first_journal = AppendOnlyJournal(first_store, ref_name)
    first_head = first_journal.append({"kind": "first"}, expected_head=None)

    stale_store = GitRefStore(SCRATCH_REPOSITORY)
    stale_snapshot = stale_store.read(ref_name)
    assert stale_snapshot.head == first_head

    current_store = GitRefStore(SCRATCH_REPOSITORY)
    current_journal = AppendOnlyJournal(current_store, ref_name)
    second_head = current_journal.append({"kind": "second"}, expected_head=first_head)

    stale_content = stale_snapshot.content + b'{"stale":true}\n'
    assert stale_store.publish(
        ref_name,
        expected_head=first_head,
        new_head=hashlib.sha256(stale_content).hexdigest(),
        content=stale_content,
    ) is False

    assert first_store.read(ref_name).head == second_head
    assert [entry["payload"]["kind"] for entry in first_journal.entries()] == ["first", "second"]


def test_two_contenders_from_same_head_publish_exactly_one_successor(ref_name):
    initializer = GitRefStore(SCRATCH_REPOSITORY)
    AppendOnlyJournal(initializer, ref_name).append({"kind": "base"}, expected_head=None)
    expected_head = initializer.read(ref_name).head
    barrier = Barrier(2)

    def contender(kind):
        store = GitRefStore(SCRATCH_REPOSITORY)
        snapshot = store.read(ref_name)
        assert snapshot.head == expected_head
        content = snapshot.content + f'{{"kind":"{kind}"}}\n'.encode()
        barrier.wait(timeout=5)
        return store.publish(
            ref_name,
            expected_head=expected_head,
            new_head=hashlib.sha256(content).hexdigest(),
            content=content,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(contender, ("left", "right")))

    assert sum(result is True for result in results) == 1
    assert sum(result is False for result in results) == 1
    snapshot = GitRefStore(SCRATCH_REPOSITORY).read(ref_name)
    rows = [json.loads(line) for line in snapshot.content.splitlines()]
    assert rows[0]["payload"]["kind"] == "base"
    assert rows[1]["kind"] in {"left", "right"}


def test_store_refuses_content_hash_mismatch_without_advancing_ref(ref_name):
    store = GitRefStore(SCRATCH_REPOSITORY)
    store.read(ref_name)

    assert store.publish(
        ref_name,
        expected_head=None,
        new_head="0" * 64,
        content=b"not-the-declared-content-hash",
    ) is False
    assert _git("show-ref", "--verify", "--hash", ref_name, check=False) == b""
