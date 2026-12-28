from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import sqlite3

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    AdmissionDecision,
    AdmissionTrustExpectation,
    VideoBuildSpec,
    _validate_committed_prefix,
    _validate_seal_payload,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    open_video_revision,
    publish_video_admission,
    read_admitted_video_revision,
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
from gate0.canonical_json import canonical_json_bytes


class _CrashInjected(RuntimeError):
    """Synthetic process crash injected at a persistence fault hook."""


def _ordered_window(ordinal, source_sha, base_expected):
    start_pts = ordinal * 100
    end_pts = start_pts + 2
    frame = OrderedVideoFrame(
        f"frame-{ordinal}",
        start_pts,
        f"{ordinal + 1:064x}",
        None,
    )
    window = OrderedVideoWindow(
        source_sha256=source_sha,
        stream_index=base_expected["stream_index"],
        start_pts=start_pts,
        end_pts_exclusive=end_pts,
        timebase_num=base_expected["timebase_num"],
        timebase_den=base_expected["timebase_den"],
        construction_id=base_expected["construction_id"],
        sampling_policy_id=base_expected["sampling_policy_id"],
        sampling_policy_version=base_expected["sampling_policy_version"],
        frames=(frame,),
    )
    return window, frame


def _two_window_fixture():
    template = VideoBuildSpec.synthetic_fixture(window_start_pts=0)
    base_expected = dict(template.expected_coverage[0])
    source_sha = base_expected["source_sha256"]
    declared = dict(template.declared_inventory[0])

    windows: list[OrderedVideoWindow] = []
    receipts: list[ProcessorReceipt] = []
    bindings_per_window: list[tuple[dict[str, object], ...]] = []
    expected_coverage: list[dict[str, object]] = []

    for ordinal in range(2):
        window, frame = _ordered_window(ordinal, source_sha, base_expected)
        start_pts, end_pts = window.start_pts, window.end_pts_exclusive
        fingerprint = ordered_video_window_fingerprint(window)
        binding = {
            "occurrence_id": declared["occurrence_id"],
            "source_revision_id": declared["source_revision_id"],
            "authorization_ref": declared["authorization_ref"],
            "temporal_binding_sha256": temporal_binding_sha256(
                window_fingerprint=fingerprint,
                occurrence_id=declared["occurrence_id"],
                source_revision_id=declared["source_revision_id"],
                source_sha256=source_sha,
                authorization_ref=declared["authorization_ref"],
                stream_index=window.stream_index,
                start_pts=start_pts,
                end_pts_exclusive=end_pts,
                timebase_num=window.timebase_num,
                timebase_den=window.timebase_den,
            ),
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
        expected = {
            **base_expected,
            "expected_ordinal": ordinal,
            "window_fingerprint": fingerprint,
            "start_pts": start_pts,
            "end_pts_exclusive": end_pts,
            "occurrence_bindings": (binding,),
        }
        windows.append(window)
        receipts.append(receipt)
        bindings_per_window.append((binding,))
        expected_coverage.append(expected)

    spec = replace(template, expected_coverage=tuple(expected_coverage))
    identity = build_video_identity(spec)
    return identity, windows, receipts, bindings_per_window


def _seal_and_admit(paths, identity):
    seal = resume_video_finalization(paths, identity)
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(
            b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + canonical_json_bytes(seal)
        ).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": "recovery-test",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id,
        identity.video_revision_id,
        hashlib.sha256(
            b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\x00" + canonical_json_bytes(admission)
        ).hexdigest(),
    )
    publish_video_admission(
        paths,
        seal,
        AdmissionDecision("ADMITTED", "recovery-test"),
        trust,
    )
    return seal, trust


@pytest.mark.parametrize("crash_after_committed_windows", [0, 1])
def test_boundary_1_vector_tail_truncation_recovers_committed_prefix(
    tmp_path, crash_after_committed_windows
):
    identity, windows, receipts, bindings = _two_window_fixture()
    paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )
    row_width = identity.space["dimension"] * 4
    vectors = (
        np.asarray([1.0, 0.0], dtype=np.float32),
        np.asarray([0.0, 1.0], dtype=np.float32),
    )

    def _crash_on_vector_fsynced(stage: str) -> None:
        if stage == "vector_fsynced":
            raise _CrashInjected("crash after vector fsync before sqlite commit")

    with open_video_revision(paths, identity, create=True) as store:
        for idx in range(crash_after_committed_windows):
            append_video_window(
                store, windows[idx], receipts[idx], bindings[idx], vectors[idx]
            )
        store.fault_hook = _crash_on_vector_fsynced
        with pytest.raises(_CrashInjected):
            append_video_window(
                store,
                windows[crash_after_committed_windows],
                receipts[crash_after_committed_windows],
                bindings[crash_after_committed_windows],
                vectors[crash_after_committed_windows],
            )

    expected_committed_bytes = crash_after_committed_windows * row_width
    assert paths.vectors.stat().st_size == expected_committed_bytes + row_width

    with open_video_revision(paths, identity, create=False) as store:
        rows, committed_bytes = recover_video_revision(store)
        assert (rows, committed_bytes) == (
            crash_after_committed_windows,
            expected_committed_bytes,
        )
        assert paths.vectors.stat().st_size == expected_committed_bytes
        for idx in range(crash_after_committed_windows, 2):
            append_video_window(
                store, windows[idx], receipts[idx], bindings[idx], vectors[idx]
            )
        begin_video_finalization(store)

    _, trust = _seal_and_admit(paths, identity)
    snapshot = read_admitted_video_revision(paths, trust)
    assert len(snapshot.records) == 2
    assert np.allclose(np.frombuffer(snapshot.vectors[0], dtype="<f4"), vectors[0])
    assert np.allclose(np.frombuffer(snapshot.vectors[1], dtype="<f4"), vectors[1])


def test_boundary_1_refuses_unaligned_tail_and_short_vector_file(tmp_path):
    identity, windows, receipts, bindings = _two_window_fixture()
    paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )
    row_width = identity.space["dimension"] * 4
    v0 = np.asarray([1.0, 0.0], dtype=np.float32)

    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(store, windows[0], receipts[0], bindings[0], v0)

    # Append unaligned tail bytes -> refuse VIDEO_VECTOR_TAIL_NOT_ROW_ALIGNED.
    with paths.vectors.open("ab") as handle:
        handle.write(b"\x01\x02\x03")
    with open_video_revision(paths, identity, create=False) as store:
        with pytest.raises(ValueError, match="VIDEO_VECTOR_TAIL_NOT_ROW_ALIGNED"):
            recover_video_revision(store)

    # Truncate below committed bytes -> refuse VIDEO_VECTOR_SHORTER_THAN_COMMITTED.
    with paths.vectors.open("r+b") as handle:
        handle.truncate(row_width - 1)
    with open_video_revision(paths, identity, create=False) as store:
        with pytest.raises(ValueError, match="VIDEO_VECTOR_SHORTER_THAN_COMMITTED"):
            recover_video_revision(store)


def test_boundary_1_refuses_non_empty_sqlite_sidecars(tmp_path):
    identity, windows, receipts, bindings = _two_window_fixture()
    paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )
    v0 = np.asarray([1.0, 0.0], dtype=np.float32)

    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(store, windows[0], receipts[0], bindings[0], v0)

    # Non-empty -journal sidecar remaining after checkpoint -> refused.
    sidecar_journal = paths.database.with_name(paths.database.name + "-journal")
    with open_video_revision(paths, identity, create=False) as store:
        sidecar_journal.write_bytes(b"unrecovered-journal-bytes")
        try:
            with pytest.raises(
                ValueError, match="VIDEO_SQLITE_SIDECAR_REQUIRES_REESTABLISHMENT"
            ):
                recover_video_revision(store)
        finally:
            sidecar_journal.unlink(missing_ok=True)

    # Non-empty -wal when a second connection holds an active WAL snapshot:
    # either checkpoint reports busy (VIDEO_SQLITE_RECOVERY_CHECKPOINT_FAILED)
    # or non-empty -wal remains (VIDEO_SQLITE_SIDECAR_REQUIRES_REESTABLISHMENT).
    with open_video_revision(paths, identity, create=False) as store:
        store.connection.execute("PRAGMA wal_autocheckpoint=0")
        store.connection.execute("BEGIN IMMEDIATE")
        store.connection.execute(
            "UPDATE video_execution_outcomes SET reason_code='HOLD' WHERE outcome_ordinal=0"
        )
        store.connection.execute("COMMIT")
        ro_conn = sqlite3.connect(str(paths.database), isolation_level=None)
        try:
            ro_conn.execute("BEGIN")
            ro_conn.execute("SELECT count(*) FROM video_windows").fetchone()
            store.connection.execute("BEGIN IMMEDIATE")
            store.connection.execute(
                "UPDATE video_execution_outcomes SET reason_code=NULL WHERE outcome_ordinal=0"
            )
            store.connection.execute("COMMIT")
            wal_path = paths.database.with_name(paths.database.name + "-wal")
            assert wal_path.exists() and wal_path.stat().st_size > 0
            with pytest.raises(
                ValueError,
                match="VIDEO_SQLITE_RECOVERY_CHECKPOINT_FAILED|VIDEO_SQLITE_SIDECAR_REQUIRES_REESTABLISHMENT",
            ):
                recover_video_revision(store)
        finally:
            ro_conn.rollback()
            ro_conn.close()

    # Also verify non-empty -wal remaining after a (0, 0, 0) checkpoint
    # triggers VIDEO_SQLITE_SIDECAR_REQUIRES_REESTABLISHMENT directly.
    wal_path = paths.database.with_name(paths.database.name + "-wal")

    class _NoopCheckpointConnection:
        def __init__(self, real_conn):
            self._real = real_conn

        def execute(self, sql, *args, **kwargs):
            if sql == "PRAGMA wal_checkpoint(TRUNCATE)":
                class _Row:
                    def fetchone(self):
                        return (0, 0, 0)
                return _Row()
            return self._real.execute(sql, *args, **kwargs)

    with open_video_revision(paths, identity, create=False) as store:
        real_conn = store.connection
        store.connection = _NoopCheckpointConnection(real_conn)
        wal_path.write_bytes(b"stale-wal-bytes")
        try:
            with pytest.raises(
                ValueError, match="VIDEO_SQLITE_SIDECAR_REQUIRES_REESTABLISHMENT"
            ):
                recover_video_revision(store)
        finally:
            store.connection = real_conn
            wal_path.unlink(missing_ok=True)


@pytest.mark.parametrize("crash_on_window_index", [0, 1])
def test_boundary_2_db_before_mirror_restores_mirror_without_duplication(
    tmp_path, crash_on_window_index
):
    identity, windows, receipts, bindings = _two_window_fixture()
    paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )
    row_width = identity.space["dimension"] * 4
    vectors = (
        np.asarray([1.0, 0.0], dtype=np.float32),
        np.asarray([0.0, 1.0], dtype=np.float32),
    )

    def _crash_after_sqlite_commit(stage: str) -> None:
        if stage == "sqlite_committed":
            raise _CrashInjected("crash after sqlite commit before mirror write")

    with open_video_revision(paths, identity, create=True) as store:
        for idx in range(crash_on_window_index):
            append_video_window(
                store, windows[idx], receipts[idx], bindings[idx], vectors[idx]
            )
        store.fault_hook = _crash_after_sqlite_commit
        with pytest.raises(_CrashInjected):
            append_video_window(
                store,
                windows[crash_on_window_index],
                receipts[crash_on_window_index],
                bindings[crash_on_window_index],
                vectors[crash_on_window_index],
            )

    expected_rows = crash_on_window_index + 1
    expected_bytes = expected_rows * row_width
    if crash_on_window_index == 0:
        assert not paths.committed_mirror.exists()
    else:
        stale = json.loads(paths.committed_mirror.read_text())
        assert stale["committed_window_count"] == 1
        assert stale["committed_vector_bytes"] == row_width

    with open_video_revision(paths, identity, create=False) as store:
        rows, committed_bytes = recover_video_revision(store)
        assert (rows, committed_bytes) == (expected_rows, expected_bytes)
        assert paths.committed_mirror.is_file()
        restored = json.loads(paths.committed_mirror.read_text())
        assert restored == {
            "video_generation_id": identity.video_generation_id,
            "video_revision_id": identity.video_revision_id,
            "committed_window_count": expected_rows,
            "committed_vector_bytes": expected_bytes,
        }
        # Appending remaining windows (if any) succeeds without duplicating committed ones.
        for idx in range(expected_rows, 2):
            append_video_window(
                store, windows[idx], receipts[idx], bindings[idx], vectors[idx]
            )
        begin_video_finalization(store)

    seal, trust = _seal_and_admit(paths, identity)
    assert seal["committed_window_count"] == 2
    snapshot = read_admitted_video_revision(paths, trust)
    assert len(snapshot.records) == 2


def test_boundary_2_corrupt_or_stale_mirror_rejected_outside_recovery(tmp_path):
    identity, windows, receipts, bindings = _two_window_fixture()
    paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id
    )
    row_width = identity.space["dimension"] * 4
    vectors = (
        np.asarray([1.0, 0.0], dtype=np.float32),
        np.asarray([0.0, 1.0], dtype=np.float32),
    )

    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(store, windows[0], receipts[0], bindings[0], vectors[0])
        append_video_window(store, windows[1], receipts[1], bindings[1], vectors[1])

    original_mirror = paths.committed_mirror.read_bytes()

    # Stale mirror (from window 0) rejected during finalization (outside recovery).
    stale_payload = canonical_json_bytes({
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": identity.video_revision_id,
        "committed_window_count": 1,
        "committed_vector_bytes": row_width,
    })
    paths.committed_mirror.write_bytes(stale_payload)
    with open_video_revision(paths, identity, create=False) as store:
        with pytest.raises(ValueError, match="VIDEO_COMMITTED_MIRROR_INVALID"):
            begin_video_finalization(store)

    # Corrupt non-JSON mirror rejected deterministically both outside & inside recovery.
    paths.committed_mirror.write_bytes(b"{corrupt")
    with open_video_revision(paths, identity, create=False) as store:
        with pytest.raises(ValueError, match="CANONICAL_JSON_PARSE_FAILED"):
            begin_video_finalization(store)
        with pytest.raises(ValueError, match="CANONICAL_JSON_PARSE_FAILED"):
            recover_video_revision(store)

    # Wrong revision / malformed mirror schema rejected deterministically.
    bad_schema_mirror = canonical_json_bytes({
        "video_generation_id": identity.video_generation_id,
        "video_revision_id": "00000000-0000-4000-8000-000000000000",
        "committed_window_count": 2,
        "committed_vector_bytes": 2 * row_width,
    })
    paths.committed_mirror.write_bytes(bad_schema_mirror)
    with open_video_revision(paths, identity, create=False) as store:
        with pytest.raises(ValueError, match="VIDEO_COMMITTED_MIRROR_INVALID"):
            _validate_committed_prefix(store, 2, 2 * row_width, allow_stale_mirror=False)

    # Restore valid mirror -> finalization & seal validation succeed.
    paths.committed_mirror.write_bytes(original_mirror)
    with open_video_revision(paths, identity, create=False) as store:
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    _validate_seal_payload(paths, identity, seal)
