from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from persistent_local_index import video_persistence as vp
from persistent_local_index.video_persistence import (
    VideoBuildSpec,
    _sha256_file,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    open_video_revision,
    recover_video_revision,
    resume_video_finalization,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    ordered_video_window_fingerprint,
)


def _make_window_entry(template_window: dict, ordinal: int, occ_entries: tuple[dict, ...]):
    start = ordinal * 10
    end = start + 10
    frame = OrderedVideoFrame(f"f-{ordinal}", start, f"{ordinal + 1:064x}", None)
    window = OrderedVideoWindow(
        source_sha256=template_window["source_sha256"],
        stream_index=template_window["stream_index"],
        start_pts=start,
        end_pts_exclusive=end,
        timebase_num=template_window["timebase_num"],
        timebase_den=template_window["timebase_den"],
        construction_id=template_window["construction_id"],
        sampling_policy_id=template_window["sampling_policy_id"],
        sampling_policy_version=template_window["sampling_policy_version"],
        frames=(frame,),
    )
    fingerprint = ordered_video_window_fingerprint(window)
    bindings = tuple(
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
                start_pts=start,
                end_pts_exclusive=end,
                timebase_num=window.timebase_num,
                timebase_den=window.timebase_den,
            ),
        }
        for occ in occ_entries
    )
    expected = {
        **template_window,
        "expected_ordinal": ordinal,
        "window_fingerprint": fingerprint,
        "start_pts": start,
        "end_pts_exclusive": end,
        "occurrence_bindings": bindings,
    }
    receipt = ProcessorReceipt(
        window_fingerprint=fingerprint,
        frame_ids=(frame.frame_id,),
        decoded_input_sha256s=(frame.decoded_input_sha256,),
        retained_frame_count=1,
        output_frame_ids=None,
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    angle = float(ordinal + 1) * 0.25
    vec = np.asarray([np.cos(angle), np.sin(angle)], dtype=np.float32)
    return expected, (window, receipt, bindings, vec)


def _build_multi_window_fixture(root: Path, count: int):
    template = VideoBuildSpec.synthetic_fixture()
    occ_a = dict(template.declared_inventory[0])
    occ_b = {
        **occ_a,
        "inventory_ordinal": 1,
        "occurrence_id": "occ-b",
        "source_revision_id": "rev-b",
    }
    inventory = (occ_a, occ_b)
    expected_rows = []
    window_inputs = []
    for ordinal in range(count):
        if ordinal == 0:
            occs = (occ_a, occ_b)
        elif ordinal % 2 == 0:
            occs = (occ_a,)
        else:
            occs = (occ_b,)
        expected, item = _make_window_entry(template.expected_coverage[0], ordinal, occs)
        expected_rows.append(expected)
        window_inputs.append(item)
    spec = replace(template, declared_inventory=inventory, expected_coverage=tuple(expected_rows))
    identity = build_video_identity(spec)
    paths = video_revision_paths(root, identity.video_generation_id, identity.video_revision_id)
    return identity, paths, window_inputs


def _occurrence_statuses(conn) -> dict[str, str]:
    rows = conn.execute(
        "SELECT subject_id, status FROM video_execution_outcomes WHERE subject_kind='OCCURRENCE'"
    ).fetchall()
    return {row["subject_id"]: row["status"] for row in rows}


def test_o1_lookup_maps_and_occurrence_completion_parity(tmp_path: Path):
    identity, paths, items = _build_multi_window_fixture(tmp_path / "idx", count=6)
    occ_a_id = identity.declared_inventory[0]["occurrence_id"]
    with open_video_revision(paths, identity, create=True) as store:
        assert len(store.expected_by_fingerprint) == 6
        assert store.last_expected_ordinal_by_occurrence == {occ_a_id: 4, "occ-b": 5}

        bad_window = replace(
            items[0][0],
            start_pts=999,
            end_pts_exclusive=1009,
            frames=(replace(items[0][0].frames[0], pts=999),),
        )
        bad_fp = ordered_video_window_fingerprint(bad_window)
        bad_receipt = replace(items[0][1], window_fingerprint=bad_fp)
        with pytest.raises(ValueError, match="VIDEO_WINDOW_NOT_EXPECTED"):
            append_video_window(store, bad_window, bad_receipt, items[0][2], items[0][3])

        for ordinal, (window, receipt, bindings, vec) in enumerate(items):
            assert append_video_window(store, window, receipt, bindings, vec) == ordinal
            statuses = _occurrence_statuses(store.connection)
            assert statuses[occ_a_id] == ("COMMITTED" if ordinal >= 4 else "PENDING")
            assert statuses["occ-b"] == ("COMMITTED" if ordinal >= 5 else "PENDING")
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    assert seal["committed_window_count"] == 6


def test_coalesced_mirror_sync_intervals_and_close_flush(tmp_path: Path, monkeypatch):
    writes: list[tuple[int, int]] = []
    real_write = vp._write_committed_mirror

    def _recording_write(paths, identity, rows, committed_bytes):
        writes.append((rows, committed_bytes))
        return real_write(paths, identity, rows, committed_bytes)

    monkeypatch.setattr(vp, "_write_committed_mirror", _recording_write)

    identity, paths, items = _build_multi_window_fixture(tmp_path / "idx-k3", count=7)
    with open_video_revision(paths, identity, create=True) as store:
        assert store.mirror_sync_interval == 64
        store.mirror_sync_interval = 3
        for window, receipt, bindings, vec in items:
            append_video_window(store, window, receipt, bindings, vec)
        assert [row_count for row_count, _ in writes] == [3, 6, 7]
        begin_video_finalization(store)
        assert [row_count for row_count, _ in writes] == [3, 6, 7]
    assert [row_count for row_count, _ in writes] == [3, 6, 7]

    writes.clear()
    identity2, paths2, items2 = _build_multi_window_fixture(tmp_path / "idx-close", count=5)
    with open_video_revision(paths2, identity2, create=True) as store:
        for window, receipt, bindings, vec in items2[:2]:
            append_video_window(store, window, receipt, bindings, vec)
        assert writes == []
    assert [row_count for row_count, _ in writes] == [2]
    mirror = json.loads(paths2.committed_mirror.read_text(encoding="utf-8"))
    assert mirror["committed_window_count"] == 2


@pytest.mark.parametrize("bad_interval", (0, -5, True, "64"))
def test_invalid_mirror_sync_interval_rejected(tmp_path: Path, bad_interval):
    identity, paths, items = _build_multi_window_fixture(tmp_path / "idx-bad", count=2)
    with open_video_revision(paths, identity, create=True) as store:
        store.mirror_sync_interval = bad_interval
        with pytest.raises(ValueError, match="VIDEO_MIRROR_SYNC_INTERVAL_INVALID"):
            append_video_window(store, *items[0])


@pytest.mark.parametrize("crash_ordinal", (0, 2))
def test_stale_mirror_recovery_after_crash_with_coalesced_interval(tmp_path: Path, crash_ordinal: int):
    identity, paths, items = _build_multi_window_fixture(tmp_path / f"idx-crash-{crash_ordinal}", count=5)

    def _crash_on_commit(stage: str) -> None:
        if stage == "sqlite_committed":
            raise RuntimeError("SIMULATED_CRASH_AFTER_SQLITE_COMMIT")

    with pytest.raises(RuntimeError, match="SIMULATED_CRASH_AFTER_SQLITE_COMMIT"):
        with open_video_revision(paths, identity, create=True) as store:
            store.mirror_sync_interval = 64
            for ordinal, item in enumerate(items):
                if ordinal == crash_ordinal:
                    store.fault_hook = _crash_on_commit
                append_video_window(store, *item)

    if crash_ordinal == 0:
        assert not paths.committed_mirror.exists()
    else:
        stale = json.loads(paths.committed_mirror.read_text(encoding="utf-8"))
        assert stale["committed_window_count"] == crash_ordinal

    with open_video_revision(paths, identity, create=False) as store:
        recovered_rows, recovered_bytes = recover_video_revision(store)
        assert recovered_rows == crash_ordinal + 1
        assert recovered_bytes == (crash_ordinal + 1) * 8
        repaired = json.loads(paths.committed_mirror.read_text(encoding="utf-8"))
        assert repaired["committed_window_count"] == crash_ordinal + 1
        for item in items[crash_ordinal + 1:]:
            append_video_window(store, *item)
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    assert seal["committed_window_count"] == 5


@pytest.mark.parametrize("size", (0, 123, 1024 * 1024, 2 * 1024 * 1024 + 37))
def test_sha256_file_matches_full_read_bytes(tmp_path: Path, size: int):
    target = tmp_path / f"payload-{size}.bin"
    payload = (b"vip-stream-hash!" * ((size // 16) + 1))[:size]
    target.write_bytes(payload)
    assert _sha256_file(target) == hashlib.sha256(payload).hexdigest()


def test_seal_finalization_streams_database_and_vectors_without_read_bytes(tmp_path: Path, monkeypatch):
    identity, paths, items = _build_multi_window_fixture(tmp_path / "idx-stream", count=4)
    with open_video_revision(paths, identity, create=True) as store:
        for item in items:
            append_video_window(store, *item)
        begin_video_finalization(store)

    real_read_bytes = Path.read_bytes
    expected_db_sha = hashlib.sha256(real_read_bytes(paths.database)).hexdigest()
    expected_vec_sha = hashlib.sha256(real_read_bytes(paths.vectors)).hexdigest()
    forbidden = {paths.database, paths.vectors}

    def _guarded_read_bytes(self: Path) -> bytes:
        if self in forbidden:
            raise AssertionError(f"Unexpected full-file read_bytes() on {self.name}")
        return real_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", _guarded_read_bytes)
    seal = resume_video_finalization(paths, identity)
    assert seal["sqlite_file_sha256"] == expected_db_sha
    assert seal["vector_file_sha256"] == expected_vec_sha
