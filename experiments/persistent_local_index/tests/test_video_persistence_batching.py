from __future__ import annotations

from dataclasses import replace
import hashlib
import sqlite3
import uuid

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    VideoBuildSpec,
    _logical_records_sha256,
    append_video_window,
    append_video_windows,
    begin_video_finalization,
    build_video_identity,
    open_video_revision,
    parse_canonical_json,
    recover_video_revision,
    resume_video_finalization,
    stream_file_sha256,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    ordered_video_window_fingerprint,
)


def _make_multi_window_fixture(
    window_count: int = 5,
    *,
    revision_id: str | None = None,
):
    """Build a deterministic multi-window, multi-occurrence synthetic video spec."""
    template = VideoBuildSpec.synthetic_fixture()
    dimension = int(template.space["dimension"])
    base_inv = dict(template.declared_inventory[0])
    occ_a = {
        **base_inv,
        "inventory_ordinal": 0,
        "occurrence_id": "occ-alpha",
        "source_revision_id": "rev-alpha-1",
    }
    occ_b = {
        **base_inv,
        "inventory_ordinal": 1,
        "occurrence_id": "occ-beta",
        "source_revision_id": "rev-beta-1",
    }
    declared_inventory = (occ_a, occ_b)
    base_cov = dict(template.expected_coverage[0])

    windows: list[OrderedVideoWindow] = []
    receipts: list[ProcessorReceipt] = []
    bindings_list: list[tuple[dict[str, object], ...]] = []
    vectors: list[np.ndarray] = []
    expected_coverage: list[dict[str, object]] = []

    for ordinal in range(window_count):
        start_pts = ordinal * 10
        end_pts = start_pts + 10
        frame = OrderedVideoFrame(
            frame_id=f"frame-{ordinal}-0",
            pts=start_pts,
            decoded_input_sha256=f"{ordinal + 1:064x}",
            payload=None,
        )
        window = OrderedVideoWindow(
            source_sha256=base_inv["source_sha256"],
            stream_index=base_cov["stream_index"],
            start_pts=start_pts,
            end_pts_exclusive=end_pts,
            timebase_num=base_cov["timebase_num"],
            timebase_den=base_cov["timebase_den"],
            construction_id=base_cov["construction_id"],
            sampling_policy_id=base_cov["sampling_policy_id"],
            sampling_policy_version=base_cov["sampling_policy_version"],
            frames=(frame,),
        )
        fp = ordered_video_window_fingerprint(window)
        # First half of windows belong to occ-alpha, second half to occ-beta,
        # and middle window (ordinal == 1) belongs to both.
        occs_for_window = []
        if ordinal <= max(1, window_count // 2):
            occs_for_window.append(occ_a)
        if ordinal >= 1:
            occs_for_window.append(occ_b)
        win_bindings = tuple(
            {
                "occurrence_id": occ["occurrence_id"],
                "source_revision_id": occ["source_revision_id"],
                "authorization_ref": occ["authorization_ref"],
                "temporal_binding_sha256": temporal_binding_sha256(
                    window_fingerprint=fp,
                    occurrence_id=occ["occurrence_id"],
                    source_revision_id=occ["source_revision_id"],
                    source_sha256=window.source_sha256,
                    authorization_ref=occ["authorization_ref"],
                    stream_index=window.stream_index,
                    start_pts=start_pts,
                    end_pts_exclusive=end_pts,
                    timebase_num=window.timebase_num,
                    timebase_den=window.timebase_den,
                ),
            }
            for occ in occs_for_window
        )
        expected_coverage.append({
            **base_cov,
            "expected_ordinal": ordinal,
            "window_fingerprint": fp,
            "start_pts": start_pts,
            "end_pts_exclusive": end_pts,
            "occurrence_bindings": win_bindings,
        })
        receipt = ProcessorReceipt(
            window_fingerprint=fp,
            frame_ids=(frame.frame_id,),
            decoded_input_sha256s=(frame.decoded_input_sha256,),
            retained_frame_count=1,
            output_frame_ids=None,
            evidence_scope="preflight",
            processor_tensor_sha256=None,
            model_consumed_tensor_sha256=None,
        )
        raw_vec = np.arange(1, dimension + 1, dtype=np.float64) + float(ordinal + 1)
        vec = (raw_vec / np.linalg.norm(raw_vec)).astype(np.float32)
        windows.append(window)
        receipts.append(receipt)
        bindings_list.append(win_bindings)
        vectors.append(vec)

    spec = replace(
        template,
        revision_id=revision_id or template.revision_id,
        declared_inventory=declared_inventory,
        expected_coverage=tuple(expected_coverage),
    )
    identity = build_video_identity(spec)
    items = tuple(zip(windows, receipts, bindings_list, vectors, strict=True))
    return spec, identity, items


def test_append_video_windows_matches_single_window_byte_for_byte(tmp_path):
    rev_id = str(uuid.uuid4())
    spec, identity, items = _make_multi_window_fixture(window_count=5, revision_id=rev_id)
    dim = int(spec.space["dimension"])

    single_paths = video_revision_paths(
        tmp_path / "single", identity.video_generation_id, identity.video_revision_id
    )
    batch_paths = video_revision_paths(
        tmp_path / "batched", identity.video_generation_id, identity.video_revision_id
    )

    with open_video_revision(single_paths, identity, create=True) as store:
        for window, receipt, bindings, vector in items:
            append_video_window(store, window, receipt, bindings, vector)
        begin_video_finalization(store)
    single_seal = resume_video_finalization(single_paths, identity)

    with open_video_revision(batch_paths, identity, create=True) as store:
        assert len(store.expected_by_fingerprint) == 5
        assert store.last_expected_ordinal_by_occurrence == {"occ-alpha": 2, "occ-beta": 4}
        assert append_video_windows(store, ()) == ()
        assert append_video_windows(store, items[:3]) == (0, 1, 2)
        # After ordinal 2 commits, occ-alpha is COMMITTED while occ-beta is still PENDING.
        outcomes = dict(
            store.require_writer().execute(
                "SELECT subject_id, status FROM video_execution_outcomes WHERE subject_kind='OCCURRENCE'"
            ).fetchall()
        )
        assert outcomes == {"occ-alpha": "COMMITTED", "occ-beta": "PENDING"}
        assert append_video_windows(store, items[3:]) == (3, 4)
        outcomes_after = dict(
            store.require_writer().execute(
                "SELECT subject_id, status FROM video_execution_outcomes WHERE subject_kind='OCCURRENCE'"
            ).fetchall()
        )
        assert outcomes_after == {"occ-alpha": "COMMITTED", "occ-beta": "COMMITTED"}
        begin_video_finalization(store)
    batch_seal = resume_video_finalization(batch_paths, identity)

    assert batch_paths.vectors.read_bytes() == single_paths.vectors.read_bytes()
    assert batch_paths.committed_mirror.read_bytes() == single_paths.committed_mirror.read_bytes()
    assert batch_seal["logical_records_sha256"] == single_seal["logical_records_sha256"]
    assert batch_seal["vector_file_sha256"] == single_seal["vector_file_sha256"]
    assert batch_seal["committed_window_count"] == single_seal["committed_window_count"] == 5
    assert batch_seal["committed_vector_bytes"] == single_seal["committed_vector_bytes"] == 5 * dim * 4

    single_db = sqlite3.connect(f"file:{single_paths.database}?mode=ro&immutable=1", uri=True)
    batch_db = sqlite3.connect(f"file:{batch_paths.database}?mode=ro&immutable=1", uri=True)
    single_db.row_factory = sqlite3.Row
    batch_db.row_factory = sqlite3.Row
    try:
        assert _logical_records_sha256(batch_db) == _logical_records_sha256(single_db)
    finally:
        single_db.close()
        batch_db.close()


def test_append_video_windows_validation_failure_on_last_item_leaves_disk_untouched(tmp_path):
    spec, identity, items = _make_multi_window_fixture(window_count=4)
    dim = int(spec.space["dimension"])
    paths = video_revision_paths(
        tmp_path / "atomic", identity.video_generation_id, identity.video_revision_id
    )

    with open_video_revision(paths, identity, create=True) as store:
        assert append_video_windows(store, items[:1]) == (0,)
        before_vectors = paths.vectors.read_bytes()
        before_mirror = paths.committed_mirror.read_bytes()
        before_rows = store.require_writer().execute("SELECT count(*) FROM video_windows").fetchone()[0]
        assert before_rows == 1

        # Corrupt the vector of the last item in a 3-item batch (unnormalized vector).
        bad_window, bad_receipt, bad_bindings, _ = items[3]
        bad_batch = (
            items[1],
            items[2],
            (bad_window, bad_receipt, bad_bindings, np.zeros(dim, dtype=np.float32)),
        )
        with pytest.raises(ValueError, match="VIDEO_VECTOR_NORM_INVALID"):
            append_video_windows(store, bad_batch)

        assert paths.vectors.read_bytes() == before_vectors
        assert paths.committed_mirror.read_bytes() == before_mirror
        assert store.require_writer().execute("SELECT count(*) FROM video_windows").fetchone()[0] == 1
        state = store.require_writer().execute(
            "SELECT committed_window_count, committed_vector_bytes FROM video_generation_state WHERE singleton=1"
        ).fetchone()
        assert tuple(state) == (1, dim * 4)


def test_append_video_windows_fault_hook_vector_fsynced_recovers_multi_window_tail(tmp_path):
    spec, identity, items = _make_multi_window_fixture(window_count=4)
    dim = int(spec.space["dimension"])
    paths = video_revision_paths(
        tmp_path / "crash-vec", identity.video_generation_id, identity.video_revision_id
    )

    with open_video_revision(paths, identity, create=True) as store:
        assert append_video_windows(store, items[:1]) == (0,)

        def crash_after_vector_fsync(stage: str) -> None:
            if stage == "vector_fsynced":
                raise RuntimeError("SIMULATED_CRASH_AFTER_VECTOR_FSYNC")

        store.fault_hook = crash_after_vector_fsync
        with pytest.raises(RuntimeError, match="SIMULATED_CRASH_AFTER_VECTOR_FSYNC"):
            append_video_windows(store, items[1:4])

    # Uncommitted 3-window vector tail must be on disk; SQLite still has 1 row.
    assert paths.vectors.stat().st_size == 4 * dim * 4

    with open_video_revision(paths, identity, create=False) as store:
        recovered_rows, recovered_bytes = recover_video_revision(store)
        assert (recovered_rows, recovered_bytes) == (1, dim * 4)
        assert paths.vectors.stat().st_size == dim * 4
        assert append_video_windows(store, items[1:4]) == (1, 2, 3)
        begin_video_finalization(store)

    seal = resume_video_finalization(paths, identity)
    assert seal["committed_window_count"] == 4
    assert seal["coverage_state"] == "COMPLETE"


def test_append_video_windows_fault_hook_sqlite_committed_repairs_stale_mirror(tmp_path):
    spec, identity, items = _make_multi_window_fixture(window_count=4)
    dim = int(spec.space["dimension"])
    paths = video_revision_paths(
        tmp_path / "crash-sql", identity.video_generation_id, identity.video_revision_id
    )

    with open_video_revision(paths, identity, create=True) as store:
        assert append_video_windows(store, items[:1]) == (0,)

        def crash_after_sqlite_commit(stage: str) -> None:
            if stage == "sqlite_committed":
                raise RuntimeError("SIMULATED_CRASH_AFTER_SQLITE_COMMIT")

        store.fault_hook = crash_after_sqlite_commit
        with pytest.raises(RuntimeError, match="SIMULATED_CRASH_AFTER_SQLITE_COMMIT"):
            append_video_windows(store, items[1:3])

    # Mirror is still stale at 1 row while SQLite and vectors.f32 have 3 rows.
    stale_mirror = parse_canonical_json(paths.committed_mirror.read_bytes())
    assert stale_mirror["committed_window_count"] == 1

    with open_video_revision(paths, identity, create=False) as store:
        recovered_rows, recovered_bytes = recover_video_revision(store)
        assert (recovered_rows, recovered_bytes) == (3, 3 * dim * 4)
        repaired_mirror = parse_canonical_json(paths.committed_mirror.read_bytes())
        assert repaired_mirror["committed_window_count"] == 3
        assert repaired_mirror["committed_vector_bytes"] == 3 * dim * 4
        assert append_video_windows(store, items[3:]) == (3,)
        begin_video_finalization(store)

    seal = resume_video_finalization(paths, identity)
    assert seal["committed_window_count"] == 4
    assert seal["coverage_state"] == "COMPLETE"


def test_stream_file_sha256_matches_full_read_across_sizes(tmp_path):
    fixtures = {
        "empty.bin": b"",
        "small.bin": b"hello vip streaming sha256",
        "multi_mib.bin": (bytes(range(256)) * 10240) + b"tail-bytes",  # 2.5 MiB + 10 bytes
    }
    for name, payload in fixtures.items():
        path = tmp_path / name
        path.write_bytes(payload)
        expected = hashlib.sha256(payload).hexdigest()
        assert stream_file_sha256(path) == expected
        assert stream_file_sha256(path, chunk_size=4096) == expected

    with pytest.raises(ValueError, match="SHA256_CHUNK_SIZE_INVALID"):
        stream_file_sha256(tmp_path / "empty.bin", chunk_size=0)
