"""Task 5 census oracles — the Darwin libproc descendant census.

Revision-9 plan, Task 5 Step 3 (R5-1/R5-2, R6-1/R6-2/R6-4, R7-1/R7-3/R7-4,
R8-1/R8-2/R8-3, R9-1).

This module holds the direct census/ABI oracles.  It calls
``_observe_final_descendants`` **only** with an injected
``FakeProcListchildpids``: it never loads real libproc and never calls
``run_worker``.  That isolation is R9-4's requirement, and it is why the census
tests live apart from the worker tests.

Plan-text correction (recorded in the run ledger as B2-12): the plan's
``FakeProcListchildpids.__call__`` consults ``self.full_pids``, an attribute its
own ``__init__`` never defines, so the literal fake raises ``AttributeError`` on
every successful path.  ``always_full_pids`` already returns early, so the
reference was dead leftover state; it is removed here.  ``fill_until_pids`` and
``always_full_pids`` remain deliberately **distinct** behaviours (R9-1).
"""
from __future__ import annotations

import ctypes
import errno

import pytest

from gate0.feasibility.macos_stage_b_worker import _observe_final_descendants


class FakeProcListchildpids:
    """Deterministic, recursion-safe stand-in for the bound libproc function.

    It implements the REAL three-argument ABI and proves both halves: a
    BYTE-count buffer size comes in, and a PID count goes out.
    """

    def __init__(self, *, children_by_pid=None, default_callback=None, fail_pids=None,
                 fill_until_pids=None, always_full_pids=None):
        self.children_by_pid = dict(children_by_pid or {})
        self.default_callback = default_callback or (lambda pid, cap: [])
        self.fail_pids = dict(fail_pids or {})       # pid -> errno
        # R9-1: TWO DISTINCT behaviours, never one state.
        #   fill_until_pids  -> fills only the FIRST (64-entry) buffer, then fits
        #   always_full_pids -> count == capacity at EVERY capacity (truncation only)
        self.fill_until_pids = set(fill_until_pids or ())
        self.always_full_pids = set(always_full_pids or ())
        self.first_capacity = 64
        self.calls = []                              # (pid, buffersize_bytes)

    def __call__(self, ppid, buffer, buffersize_bytes):
        # R8-1: the production caller passes plain Python ints.
        assert isinstance(ppid, int), type(ppid)
        assert isinstance(buffersize_bytes, int), type(buffersize_bytes)
        self.calls.append((ppid, buffersize_bytes))
        item_size = ctypes.sizeof(ctypes.c_int32)
        assert buffersize_bytes % item_size == 0
        capacity = buffersize_bytes // item_size

        if ppid in self.fail_pids:
            ctypes.set_errno(self.fail_pids[ppid])
            return -1

        if ppid in self.always_full_pids:
            return capacity                      # never fits: truncation only

        children = self.children_by_pid.get(ppid)
        if children is None:
            children = self.default_callback(ppid, capacity)
        if ppid in self.fill_until_pids and capacity == self.first_capacity:
            count = capacity                     # first buffer fills to capacity
        else:
            count = len(children)                # the retry buffer fits the children
        assert count <= capacity, "fake would overflow the supplied buffer"
        for i, value in enumerate(children[:count]):
            buffer[i] = value
        return count                             # PID COUNT, never bytes


def test_census_passes_a_byte_count_buffer_size():
    fake = FakeProcListchildpids()
    _observe_final_descendants(4242, proc_listchildpids=fake)
    ppid, buffersize_bytes = fake.calls[0]
    assert ppid == 4242
    assert buffersize_bytes == 64 * ctypes.sizeof(ctypes.c_int32) == 256


@pytest.mark.parametrize("children,expected_pids", [
    ([], []),
    ([111], [111]),
    ([111, 222, 333], [111, 222, 333]),
])
def test_census_uses_the_pid_count_directly(children, expected_pids):
    fake = FakeProcListchildpids(children_by_pid={4242: children})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "OBSERVED"
    assert obj["descendant_pids"] == expected_pids
    if len(children) == 3:                      # R7-4 F: never divided down to zero
        assert len(obj["descendant_pids"]) == 3


def test_census_error_primitive_on_negative_result():
    fake = FakeProcListchildpids(fail_pids={4242: errno.EPERM})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert obj["descendant_pids"] is None
    assert "PROC_LISTCHILDPIDS_ERRNO" in obj["error_primitive"]


def test_full_buffer_grows_the_root_call_and_only_root_sizes_are_asserted():
    # R9-1 A: FIT-AFTER-GROWTH.  Root 4242 fills only the first 64-entry buffer;
    # the 128-entry retry fits and writes the configured 64 children.  Every
    # child is a leaf returning zero.
    children = list(range(1, 65))
    fake = FakeProcListchildpids(children_by_pid={4242: children},
                                 default_callback=lambda pid, cap: [],
                                 fill_until_pids={4242})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    root_sizes = [size for pid, size in fake.calls if pid == 4242]
    assert root_sizes == [256, 512]
    assert obj["observation_state"] == "OBSERVED"
    assert obj["descendant_pids"] == sorted(children)
    child_sizes = [size for pid, size in fake.calls if pid != 4242]
    assert child_sizes and all(size == 256 for size in child_sizes)


def test_census_count_exceeding_capacity_fails_closed():
    class OvercountingFake(FakeProcListchildpids):
        def __call__(self, ppid, buffer, buffersize_bytes):
            self.calls.append((ppid, buffersize_bytes))
            return 9999                          # count > capacity

    obj = _observe_final_descendants(4242, proc_listchildpids=OvercountingFake())
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert "PROC_LISTCHILDPIDS_COUNT_EXCEEDS_BUFFER" in obj["error_primitive"]


def test_census_bounded_repeated_full_result_is_truncated():
    # R9-1 B: ALWAYS-FULL.  count == capacity at every capacity, so only bounded
    # truncation can terminate.
    fake = FakeProcListchildpids(always_full_pids={4242})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert "PROC_LISTCHILDPIDS_TRUNCATED" in obj["error_primitive"]
    assert obj["descendant_pids"] is None


def test_recursive_child_failure_propagates():
    fake = FakeProcListchildpids(children_by_pid={4242: [500]},
                                 fail_pids={500: errno.EACCES})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert obj["descendant_pids"] is None
    assert "pid=500" in obj["error_primitive"]


def test_recursive_grandchild_failure_propagates():
    fake = FakeProcListchildpids(children_by_pid={4242: [500], 500: [600]},
                                 fail_pids={600: errno.ENOENT})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "NOT_OBSERVED"
    assert "pid=600" in obj["error_primitive"]


def test_an_empty_census_is_admissible_only_when_observed():
    """R5-2: an empty list is valid ONLY when the observation itself completed."""
    fake = FakeProcListchildpids(children_by_pid={4242: []})
    obj = _observe_final_descendants(4242, proc_listchildpids=fake)
    assert obj["observation_state"] == "OBSERVED"
    assert obj["descendant_pids"] == []
    assert obj["observation_digest"]
    assert obj["observed_after_all_spawns"] is True
