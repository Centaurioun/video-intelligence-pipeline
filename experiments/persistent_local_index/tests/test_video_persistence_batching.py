from __future__ import annotations

from dataclasses import dataclass, replace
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


@dataclass(frozen=True)
class _FixtureTemplate:
    dimension: int
    base_inv: dict[str, object]
    base_cov: dict[str, object]
    occurrences: tuple[dict[str, object], dict[str, object]]


def _build_occurrences(base_inv: dict[str, object]) -> tuple[dict[str, object], dict[str, object]]:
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
    return occ_a, occ_b


def _window_occurrences(
    occurrences: tuple[dict[str, object], dict[str, object]],
    ordinal: int,
    window_count: int,
) -> list[dict[str, object]]:
    occ_a, occ_b = occurrences
    selected: list[dict[str, object]] = []
    if ordinal <= max(1, window_count // 2):
        selected.append(occ_a)
    if ordinal >= 1:
        selected.append(occ_b)
    return selected


def _build_window_bindings(
    window: OrderedVideoWindow,
    fingerprint: str,
    occs: list[dict[str, object]],
) -> tuple[dict[str, object], ...]:
    return tuple(
        {
            "occurrence_id": occ["occurrence_id"],
            "source_revision_id": occ["source_revision_id"],
            "authorization_ref": occ["authorization_ref"],
            "temporal_binding_sha256": temporal_binding_sha256(
                window_fingerprint=fingerprint,
                occurrence_id=occ["occurrence_id"],
                source_revision_id=occ["source_revision_id"],
                source_sha256=window.source_sha256,
                authorization_ref=occ["authorization_ref"],
                stream_index=window.stream_index,
                start_pts=window.start_pts,
                end_pts_exclusive=window.end_pts_exclusive,
                timebase_num=window.timebase_num,
                timebase_den=window.timebase_den,
            ),
        }
        for occ in occs
    )


def _build_ordered_window(tpl: _FixtureTemplate, ordinal: int) -> tuple[OrderedVideoWindow, OrderedVideoFrame]:
    start_pts = ordinal * 10
    frame = OrderedVideoFrame(
        frame_id=f"frame-{ordinal}-0",
        pts=start_pts,
        decoded_input_sha256=f"{ordinal + 1:064x}",
        payload=None,
    )
    window = OrderedVideoWindow(
        source_sha256=tpl.base_inv["source_sha256"],
        stream_index=tpl.base_cov["stream_index"],
        start_pts=start_pts,
        end_pts_exclusive=start_pts + 10,
        timebase_num=tpl.base_cov["timebase_num"],
        timebase_den=tpl.base_cov["timebase_den"],
        construction_id=tpl.base_cov["construction_id"],
        sampling_policy_id=tpl.base_cov["sampling_policy_id"],
        sampling_policy_version=tpl.base_cov["sampling_policy_version"],
        frames=(frame,),
    )
    return window, frame


def _build_window_entry(
    tpl: _FixtureTemplate,
    ordinal: int,
    window_count: int,
):
    window, frame = _build_ordered_window(tpl, ordinal)
    fp = ordered_video_window_fingerprint(window)
    occs = _window_occurrences(tpl.occurrences, ordinal, window_count)
    win_bindings = _build_window_bindings(window, fp, occs)
    coverage = {
        **tpl.base_cov,
        "expected_ordinal": ordinal,
        "window_fingerprint": fp,
        "start_pts": window.start_pts,
        "end_pts_exclusive": window.end_pts_exclusive,
        "occurrence_bindings": win_bindings,
    }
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
    raw_vec = np.arange(1, tpl.dimension + 1, dtype=np.float64) + float(ordinal + 1)
    vec = (raw_vec / np.linalg.norm(raw_vec)).astype(np.float32)
    return (window, receipt, win_bindings, vec), coverage


def _make_multi_window_fixture(
    window_count: int = 5,
    *,
    revision_id: str | None = None,
):
    """Build a deterministic multi-window, multi-occurrence synthetic video spec."""
    template = VideoBuildSpec.synthetic_fixture()
    base_inv = dict(template.declared_inventory[0])
    tpl = _FixtureTemplate(
        dimension=int(template.space["dimension"]),
        base_inv=base_inv,
        base_cov=dict(template.expected_coverage[0]),
        occurrences=_build_occurrences(base_inv),
    )
    built = [_build_window_entry(tpl, ordinal, window_count) for ordinal in range(window_count)]
    items = tuple(pair[0] for pair in built)
    expected_coverage = tuple(pair[1] for pair in built)
    spec = replace(
        template,
        revision_id=revision_id or template.revision_id,
        declared_inventory=tpl.occurrences,
        expected_coverage=expected_coverage,
    )
    return spec, build_video_identity(spec), items


def _run_single_window_seal(paths, identity, items):
    with open_video_revision(paths, identity, create=True) as store:
        for window, receipt, bindings, vector in items:
            append_video_window(store, window, receipt, bindings, vector)
        begin_video_finalization(store)
    return resume_video_finalization(paths, identity)


def _query_occurrence_outcomes(store) -> dict[str, str]:
    rows = store.require_writer().execute(
        "SELECT subject_id, status FROM video_execution_outcomes WHERE subject_kind='OCCURRENCE'"
    ).fetchall()
    return dict(rows)


def _assert_logical_records_match(single_paths, batch_paths) -> None:
    single_db = sqlite3.connect(f"file:{single_paths.database}?mode=ro&immutable=1", uri=True)
    batch_db = sqlite3.connect(f"file:{batch_paths.database}?mode=ro&immutable=1", uri=True)
    single_db.row_factory = sqlite3.Row
    batch_db.row_factory = sqlite3.Row
    try:
        assert _logical_records_sha256(batch_db) == _logical_records_sha256(single_db)
    finally:
        single_db.close()
        batch_db.close()


def _make_crash_hook(target_stage: str, message: str):
    def _hook(stage: str) -> None:
        if stage == target_stage:
            raise RuntimeError(message)

    return _hook


def test_append_video_windows_matches_single_window_byte_for_byte(tmp_path):
    spec, identity, items = _make_multi_window_fixture(window_count=5, revision_id=str(uuid.uuid4()))
    dim = int(spec.space["dimension"])
    single_paths = video_revision_paths(
        tmp_path / "single", identity.video_generation_id, identity.video_revision_id
    )
    batch_paths = video_revision_paths(
        tmp_path / "batched", identity.video_generation_id, identity.video_revision_id
    )
    single_seal = _run_single_window_seal(single_paths, identity, items)

    with open_video_revision(batch_paths, identity, create=True) as store:
        assert len(store.expected_by_fingerprint) == 5
        assert store.last_expected_ordinal_by_occurrence == {"occ-alpha": 2, "occ-beta": 4}
        assert append_video_windows(store, ()) == ()
        assert append_video_windows(store, items[:3]) == (0, 1, 2)
        assert _query_occurrence_outcomes(store) == {"occ-alpha": "COMMITTED", "occ-beta": "PENDING"}
        assert append_video_windows(store, items[3:]) == (3, 4)
        assert _query_occurrence_outcomes(store) == {"occ-alpha": "COMMITTED", "occ-beta": "COMMITTED"}
        begin_video_finalization(store)
    batch_seal = resume_video_finalization(batch_paths, identity)

    assert batch_paths.vectors.read_bytes() == single_paths.vectors.read_bytes()
    assert batch_paths.committed_mirror.read_bytes() == single_paths.committed_mirror.read_bytes()
    assert batch_seal["logical_records_sha256"] == single_seal["logical_records_sha256"]
    assert batch_seal["vector_file_sha256"] == single_seal["vector_file_sha256"]
    assert batch_seal["committed_window_count"] == single_seal["committed_window_count"] == 5
    assert batch_seal["committed_vector_bytes"] == single_seal["committed_vector_bytes"] == 5 * dim * 4
    _assert_logical_records_match(single_paths, batch_paths)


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
        assert store.require_writer().execute("SELECT count(*) FROM video_windows").fetchone()[0] == 1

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
        store.fault_hook = _make_crash_hook("vector_fsynced", "SIMULATED_CRASH_AFTER_VECTOR_FSYNC")
        with pytest.raises(RuntimeError, match="SIMULATED_CRASH_AFTER_VECTOR_FSYNC"):
            append_video_windows(store, items[1:4])

    assert paths.vectors.stat().st_size == 4 * dim * 4

    with open_video_revision(paths, identity, create=False) as store:
        assert recover_video_revision(store) == (1, dim * 4)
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
        store.fault_hook = _make_crash_hook("sqlite_committed", "SIMULATED_CRASH_AFTER_SQLITE_COMMIT")
        with pytest.raises(RuntimeError, match="SIMULATED_CRASH_AFTER_SQLITE_COMMIT"):
            append_video_windows(store, items[1:3])

    stale_mirror = parse_canonical_json(paths.committed_mirror.read_bytes())
    assert stale_mirror["committed_window_count"] == 1

    with open_video_revision(paths, identity, create=False) as store:
        assert recover_video_revision(store) == (3, 3 * dim * 4)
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
        "multi_mib.bin": (bytes(range(256)) * 10240) + b"tail-bytes",
    }
    for name, payload in fixtures.items():
        path = tmp_path / name
        path.write_bytes(payload)
        expected = hashlib.sha256(payload).hexdigest()
        assert stream_file_sha256(path) == expected
        assert stream_file_sha256(path, chunk_size=4096) == expected

    with pytest.raises(ValueError, match="SHA256_CHUNK_SIZE_INVALID"):
        stream_file_sha256(tmp_path / "empty.bin", chunk_size=0)
