import os
from pathlib import Path
import subprocess
from uuid import uuid4

import pytest

from vip_v2_portfolio.git_ref_store import GitRefStore
from vip_v2_portfolio.journal import AppendOnlyJournal, JournalConflict
from vip_v2_portfolio.lease_registry import LeaseClaim, LeaseRegistry, LeaseRegistryError


def _git(repository: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", "-C", os.fspath(repository), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return result.stdout.strip()


@pytest.fixture
def registry_and_ref(tmp_path):
    repository = tmp_path / "scratch.git"
    subprocess.run(["git", "init", "--bare", os.fspath(repository)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    ref = f"refs/vipv2-f4-lease-test/{uuid4().hex}"
    store = GitRefStore(repository)
    journal = AppendOnlyJournal(store, ref)
    return LeaseRegistry(journal), journal, ref, repository


def test_lease_transition_and_journal_event_share_one_atomic_commit(registry_and_ref):
    registry, journal, ref, repository = registry_and_ref
    claim = LeaseClaim("LIGHTWEIGHT_CPU_TEST", "lease-1", "worker-1", "attempt-1")

    new_head = registry.acquire(claim, expected_head=None)
    entries = journal.entries()
    commit = _git(repository, "rev-parse", ref).decode()

    assert entries[-1]["payload"]["action"] == "acquire"
    assert entries[-1]["payload"]["leases"] == {
        claim.resource_key: claim.as_payload()
    }
    assert registry.snapshot() == {claim.resource_key: claim.as_payload()}
    assert GitRefStore(repository).read(ref).head == new_head
    assert _git(repository, "ls-tree", "--name-only", commit) == b"journal.jsonl"


def test_stale_expected_head_cannot_publish_a_lease(registry_and_ref):
    registry, journal, ref, repository = registry_and_ref
    first = LeaseClaim("CPU-1", "lease-1", "worker-1", "attempt-1")
    first_head = registry.acquire(first, expected_head=None)
    second = LeaseClaim("CPU-2", "lease-2", "worker-2", "attempt-2")

    with pytest.raises(JournalConflict):
        registry.acquire(second, expected_head=None)

    assert registry.snapshot() == {first.resource_key: first.as_payload()}
    assert GitRefStore(repository).read(ref).head == first_head
    assert len(journal.entries()) == 1


def test_active_resource_cannot_be_acquired_twice(registry_and_ref):
    registry, _, ref, repository = registry_and_ref
    first = LeaseClaim("CPU-1", "lease-1", "worker-1", "attempt-1")
    registry.acquire(first, expected_head=None)

    with pytest.raises(LeaseRegistryError, match="already has an active lease"):
        registry.acquire(
            LeaseClaim("CPU-1", "lease-2", "worker-2", "attempt-2"),
            expected_head=GitRefStore(repository).read(ref).head,
        )


def test_malformed_non_string_claim_fields_are_refused(registry_and_ref):
    registry, _, _, _ = registry_and_ref

    with pytest.raises(LeaseRegistryError, match="non-empty strings"):
        registry.acquire(
            LeaseClaim(7, "lease-1", "worker-1", "attempt-1"),
            expected_head=None,
        )


def test_release_requires_exact_claim_and_is_journalled(registry_and_ref):
    registry, journal, ref, repository = registry_and_ref
    claim = LeaseClaim("CPU-1", "lease-1", "worker-1", "attempt-1")
    head = registry.acquire(claim, expected_head=None)

    with pytest.raises(LeaseRegistryError, match="does not match"):
        registry.release(
            LeaseClaim("CPU-1", "other-lease", "worker-1", "attempt-1"),
            expected_head=head,
        )

    released_head = registry.release(claim, expected_head=head)
    assert registry.snapshot() == {}
    assert journal.entries()[-1]["payload"]["action"] == "release"
    assert GitRefStore(repository).read(ref).head == released_head
