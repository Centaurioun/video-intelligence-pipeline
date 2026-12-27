from __future__ import annotations

import importlib.util
from dataclasses import replace

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    resume_video_finalization,
    build_video_identity,
    open_video_revision,
    video_revision_paths,
)
from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory
from vip_fvs.personal_library_jobs import ExecutionObservation, JobStore
from vip_fvs.personal_library_registry import LibraryId
from vip_fvs.personal_model_client import PersonalModelExecutionClient
from vip_fvs.personal_model_controller import PersonalModelController
from vip_fvs.personal_model_guardian import WorkerGuardian
from personal_library_examples import RELEASE, _generated_video_spec


def _video_worker(connection, pid_path: str):
    from pathlib import Path
    import os

    Path(pid_path).write_text(str(os.getpid()))
    connection.send({"kind": "ready"})
    while True:
        request = connection.recv()
        if request.get("kind") == "close":
            return
        if request.get("operation") == "EMBED_VIDEOS":
            count = len(request["video_payloads"])
            connection.send({"kind": "result", "result": {"vectors": [[0.6, 0.8] for _ in range(count)]}})
        else:
            connection.send({"kind": "result", "result": {"vectors": [[0.6, 0.8]]}})


@pytest.fixture
def sealed_job(tmp_path):
    assert importlib.util.find_spec("vip_fvs.personal_library_indexing") is not None, \
        "CP05-E shared-owner indexing adapter is missing"
    from vip_fvs.personal_library_indexing import VideoWindowUnit, execute_video_index_job

    library_id = "lib_" + "a" * 32
    LibraryId(library_id)
    source_root = tmp_path / "library"
    source_root.mkdir()
    source_path = source_root / "clip.mp4"
    source_path.write_bytes(b"generated source fixture; never decoded")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    entry = inventory.entries[0]
    spec, window, bindings = _generated_video_spec(entry, b"generated encoded frame")
    identity = build_video_identity(spec)
    revision_paths = video_revision_paths(tmp_path / "index", identity.video_generation_id,
                                          identity.video_revision_id)

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(library_id, unit_ids=(identity.expected_coverage[0]["window_fingerprint"],))
    from vip_fvs.personal_library_indexing import live_index_execution

    guardian = WorkerGuardian(tmp_path / "owner.lock", _video_worker, (str(tmp_path / "worker.pid"),))
    controller = PersonalModelController(tmp_path / "owner.sock", guardian, RELEASE)
    try:
        with live_index_execution(jobs, job.job_id, tmp_path / "owner.sock", RELEASE) as live:
            client = live.client
            unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=bindings)
            with open_video_revision(revision_paths, identity, create=True) as store:
                result = execute_video_index_job(
                    inventory_root=inventory_root, inventory=inventory, job_store=jobs,
                    job_id=job.job_id, execution_owner=live, video_store=store,
                    units=(unit,), client=client, batch_size=1,
                )
                row = store.require_writer().execute(
                    "SELECT window_fingerprint FROM video_windows ORDER BY vector_row_id"
                ).fetchall()
                assert len(row) == 1
                assert row[0][0] == unit.fingerprint
            assert revision_paths.finalization_intent.exists()
            assert result.state == "RUNNING"
            assert hasattr(jobs, "checkpoint_refs")
            assert jobs.checkpoint_refs(job.job_id) == {
                unit.fingerprint: f"{identity.immutable_manifest_sha256}:0:{unit.fingerprint}"}
            from vip_fvs.personal_library_indexing import finish_video_index_job
            from unittest.mock import patch
            from vip_fvs.personal_library_indexing import IndexingError
            wrong = replace(revision_paths, database=tmp_path / "other.sqlite")
            with pytest.raises(IndexingError, match="JOB_SEAL_PATH"):
                finish_video_index_job(wrong, identity, inventory_root, inventory, jobs, job.job_id, live)
            with patch("persistent_local_index.video_persistence.resume_video_finalization",
                       side_effect=OSError("seal interrupted")):
                with pytest.raises(OSError, match="seal interrupted"):
                    finish_video_index_job(revision_paths, identity, inventory_root, inventory,
                                           jobs, job.job_id, live)
            assert jobs.get(job.job_id).state == "RUNNING"
            result = finish_video_index_job(revision_paths, identity, inventory_root, inventory,
                                            jobs, job.job_id, live)
            seal = resume_video_finalization(revision_paths, identity)
            assert seal["coverage_state"] == "COMPLETE"
            assert result.state == "COMPLETE"
            assert result.completed_unit_ids == (unit.fingerprint,)
            assert source_path.read_bytes() == b"generated source fixture; never decoded"
            assert int((tmp_path / "worker.pid").read_text()) > 0
        yield tmp_path / "index", inventory_root, inventory, jobs, job.job_id, identity, revision_paths
    finally:
        controller.close()
        guardian.close()
        jobs.close()


def test_cancellation_after_owner_response_discards_uncommitted_generated_window(tmp_path):
    assert importlib.util.find_spec("vip_fvs.personal_library_indexing") is not None
    from vip_fvs.personal_library_indexing import IndexingCancelled, VideoWindowUnit, execute_video_index_job

    library_id = "lib_" + "b" * 32
    source_root = tmp_path / "library"
    source_root.mkdir()
    source_path = source_root / "clip.mp4"
    source_path.write_bytes(b"generated source fixture")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    entry = inventory.entries[0]
    spec, window, bindings = _generated_video_spec(entry, b"generated frame")
    identity = build_video_identity(spec)
    revision_paths = video_revision_paths(tmp_path / "index", identity.video_generation_id,
                                          identity.video_revision_id)
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(library_id, unit_ids=(identity.expected_coverage[0]["window_fingerprint"],))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-generated-index-2")

    class ActiveGeneratedOwner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

    cancellation_observations = iter((False, True))
    guardian = WorkerGuardian(tmp_path / "owner.lock", _video_worker, (str(tmp_path / "worker.pid"),))
    controller = PersonalModelController(tmp_path / "owner.sock", guardian, RELEASE)
    client = PersonalModelExecutionClient(tmp_path / "owner.sock", RELEASE, client_id="library-index")
    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            with pytest.raises(IndexingCancelled, match="AFTER_OWNER_RESPONSE"):
                execute_video_index_job(
                    inventory_root=inventory_root, inventory=inventory, job_store=jobs,
                    job_id=job.job_id, execution_owner=ActiveGeneratedOwner(), video_store=store,
                    units=(VideoWindowUnit(entry, window, bindings),), client=client,
                    cancellation_requested=lambda: next(cancellation_observations, True),
                )
            assert store.require_writer().execute("SELECT count(*) FROM video_windows").fetchone()[0] == 0
        assert jobs.get(job.job_id).completed_units == 0
        assert source_path.read_bytes() == b"generated source fixture"
    finally:
        client.close()
        controller.close()
        guardian.close()
        jobs.close()

@pytest.mark.parametrize("fault", ["payload", "ownership", "mutation", "checkpoint", "timeout"])
def test_index_refuses_unverified_work(tmp_path, fault):
    from vip_fvs.personal_library_indexing import VideoWindowUnit, execute_video_index_job
    from vip_fvs.personal_model_client import PersonalModelExecutionError

    root = InventoryRoot.create(tmp_path, "lib_" + "c" * 32)
    source = tmp_path / "generated.mp4"
    source.write_bytes(b"source")
    inventory = scan_inventory(root)
    entry = inventory.entries[0]
    spec, window, bindings = _generated_video_spec(entry, b"frame")
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path / "derived", identity.video_generation_id,
                                 identity.video_revision_id)
    if fault == "payload":
        window = replace(window, frames=(replace(window.frames[0], payload=b"other"),))
    unit = VideoWindowUnit(entry, window, bindings)
    jobs = JobStore(tmp_path / "job.sqlite")
    job = jobs.create_job(root.library_id, unit_ids=(unit.fingerprint,))
    jobs.transition(job.job_id, "RUNNING", execution_id="live")
    if fault == "checkpoint":
        jobs.checkpoint(job.job_id, unit.fingerprint, artifact_ref="foreign")
    calls = []

    class Owner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, not (calls and fault == "ownership"))

        def embed_videos(self, videos, *, timeout):
            calls.append(videos)
            if fault == "mutation":
                source.write_bytes(b"changed")
            if fault == "timeout":
                raise PersonalModelExecutionError("DEADLINE_EXCEEDED")
            return [[1., 0.]]

    try:
        with open_video_revision(paths, identity, create=True) as store:
            with pytest.raises(RuntimeError, match={
                "payload": "FRAME_DIGEST", "ownership": "OWNERSHIP", "mutation": "SOURCE_REVISION",
                "checkpoint": "CHECKPOINT", "timeout": "DEADLINE"}[fault]):
                execute_video_index_job(inventory_root=root, inventory=inventory, job_store=jobs,
                    job_id=job.job_id, execution_owner=Owner(), video_store=store, units=(unit,), client=Owner())
            assert len(calls) == int(fault not in ("payload", "checkpoint"))
            assert paths.vectors.stat().st_size == 0
            assert not paths.finalization_intent.exists()
            if fault in ("timeout", "ownership"):
                assert jobs.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"
    finally:
        jobs.close()


def test_live_binding_owns_one_attempt_and_refuses_replacement(tmp_path):
    from vip_fvs import personal_library_indexing as indexing
    from vip_fvs.personal_library_jobs import JobError

    jobs = JobStore(tmp_path / "live.db")
    library = "lib_" + "d" * 32
    job = jobs.create_job(library, unit_ids=("window",))
    assert hasattr(indexing, "live_index_execution")
    with indexing.live_index_execution(jobs, job.job_id, tmp_path / "owner.sock", RELEASE) as live:
        assert live.inspect(job.job_id, live.execution_id).running
        assert not live.inspect("other", live.execution_id).authority_confirmed
        assert live.library_id == library
        with pytest.raises(JobError, match="UNRESOLVED"):
            with indexing.live_index_execution(jobs, job.job_id, tmp_path / "owner.sock", RELEASE):
                pytest.fail("second owner")
    assert not live.inspect(job.job_id, live.execution_id).authority_confirmed
    assert jobs.get(job.job_id).state == "INTERRUPTED_UNCERTAIN"
    with pytest.raises(JobError, match="UNRESOLVED"):
        jobs.create_job(library, unit_ids=("window",))
    jobs.close()


def test_generated_index_job_uses_shared_owner_and_seals_source_bound_window(sealed_job):
    _, _, _, jobs, job_id, _, _ = sealed_job
    assert jobs.get(job_id).state == "COMPLETE"


def test_publication_recovery_and_unresolved_execution(sealed_job, monkeypatch):
    from vip_fvs import personal_library_publication as pub
    from vip_fvs.personal_library_jobs import JobError
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    publish = lambda snapshot, prior: pub.publish(index, root, snapshot, jobs, job_id, identity,
                                                   expected_current=prior)
    first = publish(inventory, None)
    assert first.coverage_state == "COMPLETE"
    (root.path / "note.txt").write_bytes(b"unsupported")
    partial = scan_inventory(root)
    with pytest.raises(ValueError, match="INVENTORY_CHANGED"):
        publish(inventory, first.sha256)
    with monkeypatch.context() as patch:
        def interrupt(*args):
            raise InterruptedError
        patch.setattr(pub, "_switch", interrupt)
        with pytest.raises(InterruptedError):
            publish(partial, first.sha256)
    assert pub.reopen(index, root.library_id) == first
    second = publish(partial, first.sha256)
    assert second.coverage_state == "PARTIAL"
    assert second.excluded_occurrences[0][1] == "UNSUPPORTED_FORMAT"
    with pytest.raises(ValueError, match="STALE"):
        publish(partial, first.sha256)
    assert pub.reopen(index, root.library_id, first.sha256) == first
    other = jobs.create_job(root.library_id, unit_ids=("u",))
    jobs.transition(other.job_id, "RUNNING", execution_id="lost")
    jobs.transition(other.job_id, "INTERRUPTED_UNCERTAIN")
    with pytest.raises(JobError, match="UNRESOLVED"):
        publish(partial, second.sha256)
    assert pub.reopen(index, root.library_id) == second
    assert pub.completed_generation(index, root.library_id, jobs)[0] == second


def test_invalid_seal_and_artifact_corruption_block_visibility(sealed_job):
    from vip_fvs import personal_library_publication as pub
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    receipt = paths.seal_receipt.read_bytes()
    paths.seal_receipt.write_bytes(b"{}")
    with pytest.raises(ValueError):
        pub.publish(index, root, inventory, jobs, job_id, identity, expected_current=None)
    with pytest.raises(FileNotFoundError):
        pub.reopen(index, root.library_id)
    paths.seal_receipt.write_bytes(receipt)
    pub.publish(index, root, inventory, jobs, job_id, identity, expected_current=None)
    paths.vectors.write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        pub.reopen(index, root.library_id)


def test_post_switch_interruption_and_changed_evidence(sealed_job, monkeypatch):
    from vip_fvs import personal_library_publication as pub
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    args = index, root, inventory, jobs, job_id, identity
    switch = pub._switch
    def interrupt(*args):
        switch(*args)
        raise InterruptedError
    with monkeypatch.context() as patch:
        patch.setattr(pub, "_switch", interrupt)
        with pytest.raises(InterruptedError):
            pub.publish(*args, expected_current=None)
    current = pub.reopen(index, root.library_id)
    scan = pub.scan_inventory
    def change(*args, **kwargs):
        result = scan(*args, **kwargs)
        paths.seal_receipt.write_bytes(b"{}")
        return result
    monkeypatch.setattr(pub, "scan_inventory", change)
    with pytest.raises(ValueError, match="ARTIFACT"):
        pub.publish(*args, expected_current=current.sha256)


def test_generated_search_checks_durable_completion_and_native_time(sealed_job, tmp_path):
    from vip_fvs import personal_library_publication as pub
    from vip_fvs.personal_model_client import PersonalModelExecutionClient
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    (root.path / "note.txt").write_bytes(b"unsupported")
    manifest = pub.publish(index, root, scan_inventory(root), jobs, job_id, identity, expected_current=None)
    client = PersonalModelExecutionClient(tmp_path / "owner.sock", RELEASE, client_id="reader")
    unbound = PersonalModelExecutionClient(tmp_path / "owner.sock", RELEASE, client_id="unbound")
    client.runtime_identity = identity.runtime_identity
    client.video_space_id = identity.video_space_id
    client.space = dict(identity.space)
    lost = JobStore(tmp_path / "lost.sqlite")
    try:
        with pytest.raises(ValueError, match="JOB_MISMATCH"):
            pub.search(index, root.library_id, lost, client, "clip", top_k=1)
        with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
            pub.search(index, root.library_id, jobs, unbound, "clip", top_k=1)
        assert pub.reopen(index, root.library_id) == manifest
        results = pub.search(index, root.library_id, jobs, client, "clip", top_k=1)
        assert results["generation"] == manifest.sha256
        assert results["coverage"] == "PARTIAL" and results["excluded"] == 1
        hit, = results["hits"]
        assert hit["occurrence_id"] == inventory.entries[0].occurrence_id
        assert hit["score"] == pytest.approx(1)
        for key in ("start_pts", "end_pts_exclusive", "timebase_num", "timebase_den"):
            assert type(hit[key]) is int and hit[key] == identity.expected_coverage[0][key]
    finally:
        lost.close()
        unbound.close()
        client.close()


def test_concurrent_publisher_and_failed_write_leave_current(sealed_job, monkeypatch):
    from vip_fvs import personal_library_publication as pub
    index, root, inventory, jobs, job_id, identity, paths = sealed_job
    args = index, root, inventory, jobs, job_id, identity
    current = pub.publish(*args, expected_current=None)
    with pub.WriterLock(index / root.library_id / ".publisher.lock"):
        with pytest.raises((OSError, RuntimeError)):
            pub.publish(*args, expected_current=current.sha256)
    def fail(fd):
        raise OSError("disk full")
    monkeypatch.setattr(pub.os, "fsync", fail)
    with pytest.raises(OSError, match="disk full"):
        pub.publish(*args, expected_current=current.sha256)
    assert pub.reopen(index, root.library_id) == current


def test_multi_window_indexing_hashes_source_os_not_ows(tmp_path, monkeypatch):
    from vip_fvs import personal_library_indexing as indexing
    from vip_fvs.personal_library_indexing import VideoWindowUnit, execute_video_index_job
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow

    library_id = "lib_" + "6" * 32
    source_root = tmp_path / "library"
    source_root.mkdir()
    source_path = source_root / "clip.mp4"
    source_path.write_bytes(b"single source with multiple windows")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    entry = inventory.entries[0]

    # Build 3 distinct windows referencing the same source occurrence.
    spec, base_window, bindings = _generated_video_spec(entry, b"frame-0")
    units = []
    expected_coverage = []
    for idx in range(3):
        payload = f"frame-{idx}".encode()
        import hashlib
        digest = hashlib.sha256(payload).hexdigest()
        frame = OrderedVideoFrame(
            frame_id=f"f-{idx}",
            pts=idx * 1000,
            decoded_input_sha256=digest,
            payload=payload,
        )
        window = replace(
            base_window,
            start_pts=idx * 1000,
            end_pts_exclusive=(idx + 1) * 1000,
            frames=(frame,),
        )
        from persistent_local_index.video_persistence import temporal_binding_sha256
        win_bindings = tuple(
            {
                **dict(b),
                "temporal_binding_sha256": temporal_binding_sha256(
                    window_fingerprint=unit_fp,
                    occurrence_id=b["occurrence_id"],
                    source_revision_id=b["source_revision_id"],
                    source_sha256=window.source_sha256,
                    authorization_ref=b["authorization_ref"],
                    stream_index=window.stream_index,
                    start_pts=window.start_pts,
                    end_pts_exclusive=window.end_pts_exclusive,
                    timebase_num=window.timebase_num,
                    timebase_den=window.timebase_den,
                ),
            }
            for b in bindings
            for unit_fp in [VideoWindowUnit(entry=entry, window=window, occurrence_bindings=bindings).fingerprint]
        )
        unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=win_bindings)
        units.append(unit)
        cov = dict(spec.expected_coverage[0])
        cov["expected_ordinal"] = idx
        cov["window_fingerprint"] = unit.fingerprint
        cov["start_pts"] = window.start_pts
        cov["end_pts_exclusive"] = window.end_pts_exclusive
        cov["occurrence_bindings"] = list(win_bindings)
        expected_coverage.append(cov)
    spec = replace(spec, expected_coverage=tuple(expected_coverage))
    identity = build_video_identity(spec)
    revision_paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(library_id, unit_ids=tuple(u.fingerprint for u in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-os-hash")

    rev_calls = 0
    stat_calls = 0
    real_rev = indexing.verify_source_revision
    real_stat = indexing.verify_source_stat

    def counted_rev(*args, **kwargs):
        nonlocal rev_calls
        rev_calls += 1
        return real_rev(*args, **kwargs)

    def counted_stat(*args, **kwargs):
        nonlocal stat_calls
        stat_calls += 1
        return real_stat(*args, **kwargs)

    monkeypatch.setattr(indexing, "verify_source_revision", counted_rev)
    monkeypatch.setattr(indexing, "verify_source_stat", counted_stat)

    class Owner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

        def embed_videos(self, videos, *, timeout):
            return [[0.6, 0.8] for _ in videos]

    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            execute_video_index_job(
                inventory_root=inventory_root,
                inventory=inventory,
                job_store=jobs,
                job_id=job.job_id,
                execution_owner=Owner(),
                video_store=store,
                units=tuple(units),
                client=Owner(),
                batch_size=1,
            )
    finally:
        jobs.close()

    # O(S): full-file SHA-256 verification called strictly twice (1× admission + 1× pre-seal), not W=3 times per loop.
    assert rev_calls == 2
    assert stat_calls > 0


def _multi_window_indexing_setup(tmp_path, library_id: str, window_count: int):
    import hashlib
    from persistent_local_index.video_persistence import temporal_binding_sha256
    from vip_fvs.eg2_runtime import OrderedVideoFrame
    from vip_fvs.personal_library_indexing import VideoWindowUnit

    source_root = tmp_path / "library"
    source_root.mkdir()
    (source_root / "clip.mp4").write_bytes(b"multi-window source fixture")
    inventory_root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(inventory_root)
    entry = inventory.entries[0]
    spec, base_window, bindings = _generated_video_spec(entry, b"frame-0")
    units = []
    expected_coverage = []
    for idx in range(window_count):
        payload = f"frame-{idx}".encode()
        frame = OrderedVideoFrame(
            frame_id=f"f-{idx}",
            pts=idx * 1000,
            decoded_input_sha256=hashlib.sha256(payload).hexdigest(),
            payload=payload,
        )
        window = replace(
            base_window,
            start_pts=idx * 1000,
            end_pts_exclusive=(idx + 1) * 1000,
            frames=(frame,),
        )
        unit_fp = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=bindings).fingerprint
        win_bindings = tuple(
            {
                **dict(b),
                "temporal_binding_sha256": temporal_binding_sha256(
                    window_fingerprint=unit_fp,
                    occurrence_id=b["occurrence_id"],
                    source_revision_id=b["source_revision_id"],
                    source_sha256=window.source_sha256,
                    authorization_ref=b["authorization_ref"],
                    stream_index=window.stream_index,
                    start_pts=window.start_pts,
                    end_pts_exclusive=window.end_pts_exclusive,
                    timebase_num=window.timebase_num,
                    timebase_den=window.timebase_den,
                ),
            }
            for b in bindings
        )
        unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=win_bindings)
        units.append(unit)
        cov = dict(spec.expected_coverage[0])
        cov["expected_ordinal"] = idx
        cov["window_fingerprint"] = unit.fingerprint
        cov["start_pts"] = window.start_pts
        cov["end_pts_exclusive"] = window.end_pts_exclusive
        cov["occurrence_bindings"] = list(win_bindings)
        expected_coverage.append(cov)
    identity = build_video_identity(replace(spec, expected_coverage=tuple(expected_coverage)))
    revision_paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    job = jobs.create_job(library_id, unit_ids=tuple(u.fingerprint for u in units))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-segment")
    return inventory_root, inventory, jobs, job, identity, revision_paths, tuple(units)


def test_mid_segment_cancellation_discards_buffered_windows_and_resumes_cleanly(tmp_path, monkeypatch):
    from persistent_local_index.video_persistence import VideoBuildSession
    from vip_fvs import personal_library_indexing as indexing
    from vip_fvs.personal_library_indexing import IndexingCancelled, execute_video_index_job

    inventory_root, inventory, jobs, job, identity, revision_paths, units = _multi_window_indexing_setup(
        tmp_path, "lib_" + "e" * 32, 5
    )
    monkeypatch.setattr(
        indexing, "VideoBuildSession", lambda store: VideoBuildSession(store, max_windows=2)
    )

    class Owner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

        def embed_videos(self, videos, *, timeout):
            return [[0.6, 0.8] for _ in videos]

    # Cancel on batch 4 (after windows 0-1 flushed+checkpointed and window 2 is staged mid-segment).
    embed_calls = 0

    class CancellingOwner(Owner):
        def embed_videos(self, videos, *, timeout):
            nonlocal embed_calls
            embed_calls += 1
            return super().embed_videos(videos, timeout=timeout)

    owner = CancellingOwner()
    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            with pytest.raises(IndexingCancelled):
                execute_video_index_job(
                    inventory_root=inventory_root,
                    inventory=inventory,
                    job_store=jobs,
                    job_id=job.job_id,
                    execution_owner=owner,
                    video_store=store,
                    units=units,
                    client=owner,
                    batch_size=1,
                    cancellation_requested=lambda: embed_calls >= 4,
                )
            committed = {
                row[0]
                for row in store.require_writer().execute("SELECT window_fingerprint FROM video_windows")
            }
            assert committed == {units[0].fingerprint, units[1].fingerprint}
            assert set(jobs.get(job.job_id).completed_unit_ids) == committed
        # Resume without cancellation: must not raise JOB_CHECKPOINT_WITHOUT_COMMITTED_WINDOW
        with open_video_revision(revision_paths, identity, create=False) as store:
            result = execute_video_index_job(
                inventory_root=inventory_root,
                inventory=inventory,
                job_store=jobs,
                job_id=job.job_id,
                execution_owner=Owner(),
                video_store=store,
                units=units,
                client=Owner(),
                batch_size=1,
            )
            assert result.completed_units == 5
        seal = resume_video_finalization(revision_paths, identity)
        assert seal["committed_window_count"] == 5
    finally:
        jobs.close()


@pytest.mark.parametrize("fault_point", ["vector_fsynced", "sqlite_committed"])
def test_mid_segment_crash_prevents_orphan_job_checkpoints_and_resumes(tmp_path, monkeypatch, fault_point):
    from persistent_local_index.video_persistence import VideoBuildSession
    from vip_fvs import personal_library_indexing as indexing
    from vip_fvs.personal_library_indexing import execute_video_index_job

    inventory_root, inventory, jobs, job, identity, revision_paths, units = _multi_window_indexing_setup(
        tmp_path, "lib_" + "f" * 32, 4
    )
    monkeypatch.setattr(
        indexing, "VideoBuildSession", lambda store: VideoBuildSession(store, max_windows=2)
    )

    class Owner:
        def inspect(self, job_id, execution_id):
            return ExecutionObservation(True, job_id, execution_id, running=True)

        def embed_videos(self, videos, *, timeout):
            return [[0.6, 0.8] for _ in videos]

    flushes = 0

    def crash_on_second_segment(stage: str) -> None:
        nonlocal flushes
        if stage == "vector_fsynced":
            flushes += 1
        if stage == fault_point and flushes == 2:
            raise RuntimeError(f"CRASH_{fault_point}")

    try:
        with open_video_revision(revision_paths, identity, create=True) as store:
            store.fault_hook = crash_on_second_segment
            with pytest.raises(RuntimeError, match=f"CRASH_{fault_point}"):
                execute_video_index_job(
                    inventory_root=inventory_root,
                    inventory=inventory,
                    job_store=jobs,
                    job_id=job.job_id,
                    execution_owner=Owner(),
                    video_store=store,
                    units=units,
                    client=Owner(),
                    batch_size=1,
                )
        # Job checkpoints must never exceed durably committed windows
        assert set(jobs.get(job.job_id).completed_unit_ids) == {
            units[0].fingerprint,
            units[1].fingerprint,
        }
        # Resume recovers vector tail or stale mirror and catches up checkpoints cleanly
        with open_video_revision(revision_paths, identity, create=False) as store:
            result = execute_video_index_job(
                inventory_root=inventory_root,
                inventory=inventory,
                job_store=jobs,
                job_id=job.job_id,
                execution_owner=Owner(),
                video_store=store,
                units=units,
                client=Owner(),
                batch_size=1,
            )
            assert result.completed_units == 4
        seal = resume_video_finalization(revision_paths, identity)
        assert seal["committed_window_count"] == 4
    finally:
        jobs.close()

