from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest


def _two_window_spec():
    from dataclasses import replace

    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint,
    )
    from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256

    spec = VideoBuildSpec.synthetic_fixture()
    occurrence = spec.declared_inventory[0]
    window = OrderedVideoWindow(
        source_sha256=occurrence["source_sha256"], stream_index=0, start_pts=2,
        end_pts_exclusive=4, timebase_num=1, timebase_den=30,
        construction_id="synthetic-window-v1", sampling_policy_id="synthetic-sampling-v1",
        sampling_policy_version=1,
        frames=(OrderedVideoFrame("frame-1", 2, "c" * 64, None),),
    )
    fingerprint = ordered_video_window_fingerprint(window)
    binding = {
        "occurrence_id": occurrence["occurrence_id"],
        "source_revision_id": occurrence["source_revision_id"],
        "authorization_ref": occurrence["authorization_ref"],
    }
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=fingerprint, source_sha256=occurrence["source_sha256"],
        stream_index=0, start_pts=2, end_pts_exclusive=4, timebase_num=1,
        timebase_den=30, **binding,
    )
    second = {
        "expected_ordinal": 1, "window_fingerprint": fingerprint,
        "source_sha256": occurrence["source_sha256"], "stream_index": 0,
        "start_pts": 2, "end_pts_exclusive": 4, "timebase_num": 1,
        "timebase_den": 30, "construction_id": "synthetic-window-v1",
        "sampling_policy_id": "synthetic-sampling-v1", "sampling_policy_version": 1,
        "occurrence_bindings": (binding,),
    }
    return replace(spec, expected_coverage=(*spec.expected_coverage, second))


def _append_expected_window(store, spec, ordinal):
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
    from persistent_local_index.video_persistence import append_video_window

    expected = spec.expected_coverage[ordinal]
    frame_id = f"frame-{ordinal}"
    frame_sha = ("b" if ordinal == 0 else "c") * 64
    window = OrderedVideoWindow(
        source_sha256=expected["source_sha256"], stream_index=expected["stream_index"],
        start_pts=expected["start_pts"], end_pts_exclusive=expected["end_pts_exclusive"],
        timebase_num=expected["timebase_num"], timebase_den=expected["timebase_den"],
        construction_id=expected["construction_id"], sampling_policy_id=expected["sampling_policy_id"],
        sampling_policy_version=expected["sampling_policy_version"],
        frames=(OrderedVideoFrame(frame_id, expected["start_pts"], frame_sha, None),),
    )
    receipt = ProcessorReceipt(
        expected["window_fingerprint"], (frame_id,), (frame_sha,), 1, None,
        "preflight", None, None,
    )
    return append_video_window(store, window, receipt, expected["occurrence_bindings"],
                               np.asarray([1.0, 0.0], dtype=np.float32))


def test_canonical_json_bytes_uses_frozen_utf8_encoding():
    from persistent_local_index.video_persistence import canonical_json_bytes

    assert canonical_json_bytes({"z": [1, True], "a": "é"}) == b'{"a":"\\u00e9","z":[1,true]}'


def test_canonical_json_bytes_rejects_nonfinite_numbers():
    from persistent_local_index.video_persistence import canonical_json_bytes

    with pytest.raises(ValueError):
        canonical_json_bytes({"not_finite": float("nan")})


def test_video_revision_paths_keep_video_namespace_separate(tmp_path: Path):
    import importlib

    module = importlib.import_module("persistent_local_index.video_persistence")
    video_revision_paths = getattr(module, "video_revision_paths", None)
    assert callable(video_revision_paths), "video revision path API must be available"
    paths = video_revision_paths(
        tmp_path,
        "a" * 64,
        "123e4567-e89b-42d3-a456-426614174000",
    )
    assert paths.root == tmp_path / "video_generations" / ("a" * 64) / "123e4567-e89b-42d3-a456-426614174000"
    assert paths.manifest.name == "manifest.json"
    assert paths.database.name == "index.sqlite"
    assert paths.vectors.name == "vectors.f32"


def test_video_revision_paths_reject_path_traversal(tmp_path: Path):
    import importlib

    module = importlib.import_module("persistent_local_index.video_persistence")
    video_revision_paths = getattr(module, "video_revision_paths", None)
    assert callable(video_revision_paths), "video revision path API must be available"
    with pytest.raises(ValueError):
        video_revision_paths(tmp_path, "../image", "123e4567-e89b-42d3-a456-426614174000")


def test_video_schema_has_exact_nine_tables_and_two_indexes(tmp_path: Path):
    import importlib

    module = importlib.import_module("persistent_local_index.video_persistence")
    VideoBuildSpec = getattr(module, "VideoBuildSpec", None)
    build_video_identity = getattr(module, "build_video_identity", None)
    open_video_revision = getattr(module, "open_video_revision", None)
    video_revision_paths = getattr(module, "video_revision_paths", None)
    assert callable(VideoBuildSpec), "synthetic video build specification must be available"
    assert callable(build_video_identity), "video identity API must be available"
    assert callable(open_video_revision), "video revision open API must be available"
    assert callable(video_revision_paths), "video revision path API must be available"
    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        actual_tables = {
            row[0]
            for row in store.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        actual_indexes = {
            row[0]
            for row in store.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index' AND name NOT LIKE 'sqlite_%'"
            )
        }
    assert actual_tables == {
        "video_generation_state",
        "video_source_inventory",
        "video_expected_windows",
        "video_expected_occurrences",
        "video_execution_outcomes",
        "video_windows",
        "video_window_frames",
        "video_window_occurrences",
        "video_processor_receipts",
    }
    assert actual_indexes == {"video_execution_subject_idx", "video_occurrence_source_idx"}


def test_sqlite_integer_overflow_is_refused_before_creating_anything(tmp_path: Path):
    import importlib

    module = importlib.import_module("persistent_local_index.video_persistence")
    VideoBuildSpec = getattr(module, "VideoBuildSpec", None)
    build_video_identity = getattr(module, "build_video_identity", None)
    assert callable(VideoBuildSpec), "synthetic video build specification must be available"
    assert callable(build_video_identity), "video identity API must be available"
    spec = VideoBuildSpec.synthetic_fixture(window_start_pts=2**63)
    with pytest.raises(ValueError):
        build_video_identity(spec)
    assert list(tmp_path.iterdir()) == []


def test_boolean_is_not_accepted_as_sqlite_integer_before_creating_anything(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity

    with pytest.raises(ValueError):
        build_video_identity(VideoBuildSpec.synthetic_fixture(window_start_pts=True))
    assert list(tmp_path.iterdir()) == []


def test_duplicate_json_keys_are_rejected_on_trusted_record_parse():
    from persistent_local_index.video_persistence import parse_canonical_json

    with pytest.raises(ValueError):
        parse_canonical_json(b'{"schema_id":"vip07.video-space.v1","schema_id":"other"}')


def test_canonical_json_parser_rejects_duplicate_keys():
    import importlib

    module = importlib.import_module("persistent_local_index.video_persistence")
    parser = getattr(module, "parse_canonical_json", None)
    assert callable(parser), "canonical record parser must be available"
    with pytest.raises(ValueError):
        parser(b'{"schema_id":"vip07.video-space.v1","schema_id":"other"}')


def test_synthetic_identity_and_manifest_match_independent_golden_digests():
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity

    source_sha = "a" * 64
    decoded_sha = "b" * 64
    window = OrderedVideoWindow(
        source_sha256=source_sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=2,
        timebase_num=1,
        timebase_den=30,
        construction_id="synthetic-window-v1",
        sampling_policy_id="synthetic-sampling-v1",
        sampling_policy_version=1,
        frames=(OrderedVideoFrame("frame-0", 0, decoded_sha, None),),
    )
    window_fingerprint = ordered_video_window_fingerprint(window)
    assert window_fingerprint == "d1c975b41f1787b44de7c027d5342051f403770122ef3af49a56fd46127a39d5"
    spec = VideoBuildSpec(
        space={
            "schema_id": "vip07.video-space.v1",
            "model_identity": "synthetic-model-v1",
            "processor_identity": "synthetic-processor-v1",
            "representation_kind": "VIDEO_WINDOW",
            "encoder_contract_id": "synthetic-encoder-v1",
            "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
            "dimension": 2,
            "dtype": "<f4",
            "normalization_tolerance": 1e-6,
        },
        policy={
            "schema_id": "vip07.video-policy.v1",
            "window_construction_id": "synthetic-window-v1",
            "sampling_policy_id": "synthetic-sampling-v1",
            "sampling_policy_version": 1,
            "preprocessing_id": "synthetic-preprocess-v1",
            "stream_selection_policy_id": "synthetic-stream-v1",
            "source_time_policy_id": "source-pts-v1",
        },
        runtime_identity="synthetic-runtime-v1",
        declared_inventory=(
            {
                "inventory_ordinal": 0,
                "occurrence_id": "synthetic-occurrence-0",
                "source_revision_id": "synthetic-source-revision-0",
                "source_sha256": source_sha,
                "authorization_ref": "synthetic-authorization-0",
            },
        ),
        expected_coverage=(
            {
                "expected_ordinal": 0,
                "window_fingerprint": window_fingerprint,
                "source_sha256": source_sha,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 2,
                "timebase_num": 1,
                "timebase_den": 30,
                "construction_id": "synthetic-window-v1",
                "sampling_policy_id": "synthetic-sampling-v1",
                "sampling_policy_version": 1,
                "occurrence_bindings": (
                    {
                        "occurrence_id": "synthetic-occurrence-0",
                        "source_revision_id": "synthetic-source-revision-0",
                        "authorization_ref": "synthetic-authorization-0",
                        "temporal_binding_sha256": "bb482a8799ad6eff368ec9ad79c863479b33aad1df6c19f122ad660c85bb3ab1",
                    },
                ),
            },
        ),
        revision_id="123e4567-e89b-42d3-a456-426614174000",
    )
    identity = build_video_identity(spec)
    assert identity.video_space_id == "9b895125053949038a75c4d4e553765498c35fe5a7f20d7fa50c173fd227144c"
    assert identity.video_policy_id == "107d4ed2e019542aa47c74d518747f7af49bf3292b63619489ba2f5299812589"
    assert identity.declared_inventory_sha256 == "29641550060492bf5e8fb14c2ecab1a037e25fb08472537bce8654f4e75e1c82"
    assert identity.expected_coverage_sha256 == "3102856a124e93048f5013bb52fd64102b0a7dc4e25329ce5a6d69897d5d9203"
    assert identity.video_generation_id == "f880e0fd19186ab23efd87216bd7f8cb1f05526d82e4b52a49b0340ce56c8f4e"
    assert identity.immutable_manifest_sha256 == "b9a772f61bd2e44c10f883af7871f0738396b89913e6d3d9c46ca658d98ee597"


def test_append_video_window_snapshots_valid_float32_and_commits_one_prefix(tmp_path: Path):
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, build_video_identity, open_video_revision,
        video_revision_paths,
    )

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    source_sha = "a" * 64
    window = OrderedVideoWindow(
        source_sha256=source_sha, stream_index=0, start_pts=0, end_pts_exclusive=2,
        timebase_num=1, timebase_den=30, construction_id="synthetic-window-v1",
        sampling_policy_id="synthetic-sampling-v1", sampling_policy_version=1,
        frames=(OrderedVideoFrame("frame-0", 0, "b" * 64, None),),
    )
    fingerprint = spec.expected_coverage[0]["window_fingerprint"]
    receipt = ProcessorReceipt(
        window_fingerprint=fingerprint, frame_ids=("frame-0",),
        decoded_input_sha256s=("b" * 64,), retained_frame_count=1, output_frame_ids=None,
        evidence_scope="preflight", processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    vector = np.asarray([1.0, 0.0], dtype=np.float32)
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], vector)
        vector[:] = 0
    assert paths.vectors.read_bytes() == np.asarray([1.0, 0.0], dtype="<f4").tobytes()
    with sqlite3.connect(paths.database) as conn:
        state = conn.execute("SELECT committed_window_count, committed_vector_bytes FROM video_generation_state").fetchone()
        assert state == (1, 8)
        assert conn.execute("SELECT status,vector_row_id FROM video_execution_outcomes WHERE subject_kind='WINDOW'").fetchone() == ("COMMITTED", 0)


@pytest.mark.parametrize("commit_first", [True, False], ids=["committed-then-raises", "raises-before-commit"])
def test_append_video_window_reestablishes_authority_after_commit_exception(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, commit_first: bool,
):
    import persistent_local_index.video_persistence as persistence
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = persistence.VideoBuildSpec.synthetic_fixture()
    identity = persistence.build_video_identity(spec)
    paths = persistence.video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    window = OrderedVideoWindow(
        source_sha256="a" * 64, stream_index=0, start_pts=0, end_pts_exclusive=2,
        timebase_num=1, timebase_den=30, construction_id="synthetic-window-v1",
        sampling_policy_id="synthetic-sampling-v1", sampling_policy_version=1,
        frames=(OrderedVideoFrame("frame-0", 0, "b" * 64, None),),
    )
    receipt = ProcessorReceipt(
        window_fingerprint=spec.expected_coverage[0]["window_fingerprint"],
        frame_ids=("frame-0",), decoded_input_sha256s=("b" * 64,), retained_frame_count=1,
        output_frame_ids=None, evidence_scope="preflight", processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    original_connect = sqlite3.connect
    should_raise = False
    read_only_probes = []

    class CommitExceptionConnection(sqlite3.Connection):
        def execute(self, sql, parameters=(), /):
            nonlocal should_raise
            if sql == "COMMIT" and should_raise:
                should_raise = False
                if commit_first:
                    super().execute(sql, parameters)
                raise sqlite3.OperationalError("injected uncertain COMMIT outcome")
            return super().execute(sql, parameters)

    with persistence.open_video_revision(paths, identity, create=True) as store:
        store.connection.close()

        def connect(database, *args, **kwargs):
            if str(database).startswith("file:") and "mode=ro" in str(database):
                probe = original_connect(database, *args, **kwargs)
                read_only_probes.append(probe)
                return probe
            kwargs["factory"] = CommitExceptionConnection
            return original_connect(database, *args, **kwargs)

        monkeypatch.setattr(persistence.sqlite3, "connect", connect)
        store.connection = connect(paths.database)
        should_raise = True

        if commit_first:
            assert persistence.append_video_window(
                store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"],
                np.asarray([1.0, 0.0], dtype=np.float32),
            ) == 0
            assert len(read_only_probes) == 1
            with original_connect(paths.database) as db:
                assert db.execute("SELECT committed_window_count,committed_vector_bytes FROM video_generation_state").fetchone() == (1, 8)
                assert db.execute("SELECT window_fingerprint FROM video_windows WHERE vector_row_id=0").fetchone() == (spec.expected_coverage[0]["window_fingerprint"],)
                assert db.execute("SELECT status,vector_row_id FROM video_execution_outcomes WHERE subject_kind='WINDOW'").fetchone() == ("COMMITTED", 0)
            assert paths.committed_mirror.read_bytes() == persistence.canonical_json_bytes({
                "video_generation_id": identity.video_generation_id,
                "video_revision_id": identity.video_revision_id,
                "committed_window_count": 1,
                "committed_vector_bytes": 8,
            })
            assert paths.vectors.read_bytes() == np.asarray([1.0, 0.0], dtype="<f4").tobytes()
        else:
            with pytest.raises(ValueError, match="VIDEO_COMMIT_OUTCOME_UNRESOLVED"):
                persistence.append_video_window(
                    store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"],
                    np.asarray([1.0, 0.0], dtype=np.float32),
                )
            assert len(read_only_probes) == 1
            with original_connect(paths.database) as db:
                assert db.execute("SELECT committed_window_count,committed_vector_bytes FROM video_generation_state").fetchone() == (0, 0)
                assert db.execute("SELECT COUNT(*) FROM video_windows").fetchone()[0] == 0
            assert not paths.committed_mirror.exists()
            assert paths.vectors.read_bytes() == np.asarray([1.0, 0.0], dtype="<f4").tobytes()

    if not commit_first:
        with persistence.open_video_revision(paths, identity, create=False) as reopened:
            assert persistence.recover_video_revision(reopened) == (0, 0)
        assert paths.vectors.read_bytes() == b""
        assert not paths.committed_mirror.exists()
        with original_connect(paths.database) as db:
            assert db.execute("SELECT committed_window_count,committed_vector_bytes FROM video_generation_state").fetchone() == (0, 0)
            assert db.execute("SELECT status,vector_row_id FROM video_execution_outcomes WHERE subject_kind='WINDOW'").fetchone() == ("PENDING", None)


def test_recover_video_revision_truncates_only_aligned_uncommitted_tail(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, build_video_identity, open_video_revision, recover_video_revision,
        video_revision_paths,
    )

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        paths.vectors.write_bytes(b"x" * 16)
        assert recover_video_revision(store) == (0, 0)
    assert paths.vectors.read_bytes() == b""


@pytest.mark.parametrize(
    "mirror,accepted",
    [
        (b'{"committed_vector_bytes":0,"committed_window_count":0,"video_generation_id":"' + b"f" * 64 + b'","video_revision_id":"123e4567-e89b-42d3-a456-426614174000"}', True),
        (b'{"committed_vector_bytes":8,"committed_window_count":1,"video_generation_id":"' + b"f" * 64 + b'","video_revision_id":"123e4567-e89b-42d3-a456-426614174000"}', False),
        (b'{"committed_vector_bytes":8,"committed_window_count":0,"video_generation_id":"' + b"f" * 64 + b'","video_revision_id":"123e4567-e89b-42d3-a456-426614174000"}', False),
        (b"not-json", False),
    ],
    ids=["exact", "ahead", "inconsistent", "malformed"],
)
def test_recovery_classifies_mirror_without_repairing_invalid_states(tmp_path: Path, mirror: bytes, accepted: bool):
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity, open_video_revision, recover_video_revision, video_revision_paths

    identity = build_video_identity(VideoBuildSpec.synthetic_fixture())
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    # Bind the test cases to this fixture's generation identity.
    mirror = mirror.replace(b"f" * 64, identity.video_generation_id.encode())
    mirror = mirror.replace(b"123e4567-e89b-42d3-a456-426614174000", identity.video_revision_id.encode())
    with open_video_revision(paths, identity, create=True) as store:
        paths.committed_mirror.write_bytes(mirror)
        if accepted:
            assert recover_video_revision(store) == (0, 0)
        else:
            with pytest.raises(ValueError, match="MIRROR|JSON"):
                recover_video_revision(store)
        assert paths.committed_mirror.read_bytes() == mirror


@pytest.mark.parametrize("tail,expected", [(b"x" * 7, ValueError), (b"x" * 9, ValueError)])
def test_recover_video_revision_refuses_short_or_unaligned_bytes(tmp_path: Path, tail: bytes, expected):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, build_video_identity, open_video_revision, recover_video_revision,
        video_revision_paths,
    )

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        with sqlite3.connect(paths.database) as conn:
            conn.execute("UPDATE video_generation_state SET committed_window_count=1,committed_vector_bytes=8")
        paths.vectors.write_bytes(tail)
        with pytest.raises(expected):
            recover_video_revision(store)
    assert paths.vectors.read_bytes() == tail


def test_recover_video_revision_refuses_corrupt_committed_prefix_before_truncation(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, build_video_identity, open_video_revision,
        recover_video_revision, video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
        with paths.vectors.open("ab") as handle:
            handle.write(b"x" * 8)
        with paths.vectors.open("r+b") as handle:
            handle.seek(0)
            handle.write(b"corrupt!")
        before = paths.vectors.read_bytes()
        with pytest.raises(ValueError, match="CORRUPT"):
            recover_video_revision(store)
        assert paths.vectors.read_bytes() == before


def test_recovery_validates_frame_evidence_before_truncating_aligned_tail(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, append_video_window, build_video_identity, open_video_revision, recover_video_revision, video_revision_paths
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
        with sqlite3.connect(paths.database) as db:
            db.execute("UPDATE video_window_frames SET pts=1 WHERE vector_row_id=0")
        with paths.vectors.open("ab") as handle:
            handle.write(b"tailtail")
        before = paths.vectors.read_bytes()
        with pytest.raises(ValueError, match="COMMITTED"):
            recover_video_revision(store)
        assert paths.vectors.read_bytes() == before


def test_recovery_refuses_orphaned_committed_evidence_before_truncating_tail(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity, open_video_revision, recover_video_revision, video_revision_paths

    identity = build_video_identity(VideoBuildSpec.synthetic_fixture())
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        with sqlite3.connect(paths.database) as db:
            db.execute("INSERT INTO video_window_frames VALUES (9,0,'orphan',0,?)", ("b" * 64,))
        paths.vectors.write_bytes(b"tailtail")
        with pytest.raises(ValueError, match="ORPHAN_EVIDENCE"):
            recover_video_revision(store)
        assert paths.vectors.read_bytes() == b"tailtail"


def test_append_video_window_refuses_physical_tail_without_overwriting_it(tmp_path: Path):
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, build_video_identity, open_video_revision,
        video_revision_paths,
    )

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        paths.vectors.write_bytes(b"orphaned")
        window = OrderedVideoWindow(
            source_sha256="a" * 64, stream_index=0, start_pts=0, end_pts_exclusive=2,
            timebase_num=1, timebase_den=30, construction_id="synthetic-window-v1",
            sampling_policy_id="synthetic-sampling-v1", sampling_policy_version=1,
            frames=(OrderedVideoFrame("frame-0", 0, "b" * 64, None),),
        )
        receipt = ProcessorReceipt(
            window_fingerprint=spec.expected_coverage[0]["window_fingerprint"], frame_ids=("frame-0",),
            decoded_input_sha256s=("b" * 64,), retained_frame_count=1, output_frame_ids=None,
            evidence_scope="preflight", processor_tensor_sha256=None, model_consumed_tensor_sha256=None,
        )
        with pytest.raises(ValueError, match="RECOVERY"):
            append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
    assert paths.vectors.read_bytes() == b"orphaned"


def test_process_exit_after_vector_fsync_recovers_uncommitted_row(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, build_video_identity, video_revision_paths,
    )

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    code = r'''
import os, sys
import numpy as np
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
from persistent_local_index.video_persistence import VideoBuildSpec, append_video_window, build_video_identity, open_video_revision, video_revision_paths
root=sys.argv[1]
spec=VideoBuildSpec.synthetic_fixture(); identity=build_video_identity(spec)
paths=video_revision_paths(__import__('pathlib').Path(root), identity.video_generation_id, identity.video_revision_id)
with open_video_revision(paths, identity, create=True) as store:
    def die(event):
        if event == 'vector_fsynced': os._exit(71)
    store.fault_hook=die
    window=OrderedVideoWindow('a'*64,0,0,2,1,30,'synthetic-window-v1','synthetic-sampling-v1',1,(OrderedVideoFrame('frame-0',0,'b'*64,None),))
    receipt=ProcessorReceipt(spec.expected_coverage[0]['window_fingerprint'],('frame-0',),('b'*64,),1,None,'preflight',None,None)
    append_video_window(store,window,receipt,spec.expected_coverage[0]['occurrence_bindings'],np.asarray([1,0],dtype=np.float32))
'''
    env = dict(__import__("os").environ, PYTHONPATH="experiments:src")
    result = subprocess.run([sys.executable, "-c", code, str(tmp_path)], cwd=Path(__file__).parents[3], env=env, timeout=10)
    assert result.returncode == 71
    assert paths.vectors.stat().st_size == 8
    with sqlite3.connect(paths.database) as conn:
        assert conn.execute("SELECT committed_window_count,committed_vector_bytes FROM video_generation_state").fetchone() == (0, 0)
    from persistent_local_index.video_persistence import open_video_revision, recover_video_revision
    with open_video_revision(paths, identity, create=False) as store:
        assert recover_video_revision(store) == (0, 0)
    assert paths.vectors.read_bytes() == b""


def test_process_exit_after_commit_leaves_sqlite_authoritative(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity, video_revision_paths

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    code = r'''
import os, sys
import numpy as np
from pathlib import Path
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
from persistent_local_index.video_persistence import VideoBuildSpec, append_video_window, build_video_identity, open_video_revision, video_revision_paths
spec=VideoBuildSpec.synthetic_fixture(); identity=build_video_identity(spec)
paths=video_revision_paths(Path(sys.argv[1]), identity.video_generation_id, identity.video_revision_id)
with open_video_revision(paths, identity, create=True) as store:
    def die(event):
        if event == 'sqlite_committed': os._exit(72)
    store.fault_hook=die
    window=OrderedVideoWindow('a'*64,0,0,2,1,30,'synthetic-window-v1','synthetic-sampling-v1',1,(OrderedVideoFrame('frame-0',0,'b'*64,None),))
    receipt=ProcessorReceipt(spec.expected_coverage[0]['window_fingerprint'],('frame-0',),('b'*64,),1,None,'preflight',None,None)
    append_video_window(store,window,receipt,spec.expected_coverage[0]['occurrence_bindings'],np.asarray([1,0],dtype=np.float32))
'''
    env = dict(__import__("os").environ, PYTHONPATH="experiments:src")
    result = subprocess.run([sys.executable, "-c", code, str(tmp_path)], cwd=Path(__file__).parents[3], env=env, timeout=10)
    assert result.returncode == 72
    with sqlite3.connect(paths.database) as conn:
        assert conn.execute("SELECT committed_window_count,committed_vector_bytes FROM video_generation_state").fetchone() == (1, 8)
        assert conn.execute("SELECT status,vector_row_id FROM video_execution_outcomes WHERE subject_kind='WINDOW'").fetchone() == ("COMMITTED", 0)


def test_two_window_process_exit_after_second_commit_repairs_stale_mirror(tmp_path: Path):
    import os

    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity, video_revision_paths

    spec = _two_window_spec()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    code = r'''
import os, sys
from pathlib import Path
from test_video_persistence import _two_window_spec, _append_expected_window
from persistent_local_index.video_persistence import build_video_identity, open_video_revision, video_revision_paths
spec=_two_window_spec(); identity=build_video_identity(spec)
paths=video_revision_paths(Path(sys.argv[1]),identity.video_generation_id,identity.video_revision_id)
with open_video_revision(paths,identity,create=True) as store:
    def stop_after_second_commit(phase):
        if phase == "sqlite_committed" and store.connection.execute("SELECT committed_window_count FROM video_generation_state").fetchone()[0] == 2:
            os._exit(74)
    store.fault_hook=stop_after_second_commit
    _append_expected_window(store,spec,0)
    _append_expected_window(store,spec,1)
'''
    env = dict(__import__("os").environ, PYTHONPATH="experiments:src:experiments/persistent_local_index/tests")
    result = subprocess.run([sys.executable, "-c", code, str(tmp_path)], cwd=Path(__file__).parents[3], env=env, timeout=10)
    assert result.returncode == 74
    assert paths.committed_mirror.read_bytes() == b'{"committed_vector_bytes":8,"committed_window_count":1,"video_generation_id":"' + identity.video_generation_id.encode() + b'","video_revision_id":"' + identity.video_revision_id.encode() + b'"}'
    from persistent_local_index.video_persistence import open_video_revision, recover_video_revision
    with open_video_revision(paths, identity, create=False) as store:
        assert recover_video_revision(store) == (2, 16)
    assert paths.committed_mirror.read_bytes() == b'{"committed_vector_bytes":16,"committed_window_count":2,"video_generation_id":"' + identity.video_generation_id.encode() + b'","video_revision_id":"' + identity.video_revision_id.encode() + b'"}'


def test_finalization_requires_complete_coverage_and_publishes_monotonic_intent(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, begin_video_finalization, build_video_identity,
        open_video_revision, video_revision_paths,
    )

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        with pytest.raises(ValueError, match="COVERAGE"):
            begin_video_finalization(store)
        assert not paths.finalization_intent.exists()


def test_malformed_finalization_intent_blocks_append_and_recovery(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, build_video_identity, open_video_revision, recover_video_revision,
        video_revision_paths,
    )

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        paths.finalization_intent.write_bytes(b"not-json")
        with pytest.raises(ValueError, match="FINALIZATION"):
            recover_video_revision(store)
    assert paths.finalization_intent.read_bytes() == b"not-json"


def test_begin_finalization_publishes_marker_only_after_complete_append(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, begin_video_finalization, build_video_identity,
        open_video_revision, video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
        marker = begin_video_finalization(store)
        assert marker["schema_id"] == "vip07.video-finalization-intent.v1"
        assert paths.finalization_intent.read_bytes()


def test_finalization_refuses_corrupt_committed_vector_before_intent(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, begin_video_finalization, build_video_identity, open_video_revision, video_revision_paths

    spec = _two_window_spec()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        _append_expected_window(store, spec, 0)
        _append_expected_window(store, spec, 1)
        with paths.vectors.open("r+b") as vector_file:
            vector_file.write(b"corrupt!")
        with pytest.raises(ValueError, match="CORRUPT"):
            begin_video_finalization(store)
    assert not paths.finalization_intent.exists()
    assert not paths.seal_receipt.exists()


def test_incomplete_two_window_coverage_cannot_be_admitted_even_with_matching_trust(tmp_path: Path):
    import hashlib

    import persistent_local_index.video_persistence as persistence

    spec = _two_window_spec()
    identity = persistence.build_video_identity(spec)
    paths = persistence.video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with persistence.open_video_revision(paths, identity, create=True) as store:
        _append_expected_window(store, spec, 0)
        _append_expected_window(store, spec, 1)
        persistence.begin_video_finalization(store)
    seal = persistence.resume_video_finalization(paths, identity)
    db = sqlite3.connect(paths.database)
    try:
        db.execute("DELETE FROM video_processor_receipts WHERE vector_row_id=1")
        db.execute("DELETE FROM video_window_frames WHERE vector_row_id=1")
        db.execute("DELETE FROM video_window_occurrences WHERE vector_row_id=1")
        db.execute("DELETE FROM video_windows WHERE vector_row_id=1")
        db.execute("UPDATE video_execution_outcomes SET status='PENDING',vector_row_id=NULL WHERE subject_kind='WINDOW' AND subject_id=?", (spec.expected_coverage[1]["window_fingerprint"],))
        db.execute("UPDATE video_execution_outcomes SET status='PENDING' WHERE subject_kind='OCCURRENCE'")
        db.execute("UPDATE video_generation_state SET committed_window_count=1,committed_vector_bytes=8")
        db.commit()
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        db.execute("PRAGMA journal_mode=DELETE")
    finally:
        db.close()
    paths.vectors.write_bytes(paths.vectors.read_bytes()[:8])
    paths.committed_mirror.unlink()
    with sqlite3.connect(f"file:{paths.database}?mode=ro&immutable=1", uri=True) as db:
        db.row_factory = sqlite3.Row
        seal["logical_records_sha256"] = persistence._logical_records_sha256(db)
    seal["sqlite_file_sha256"] = hashlib.sha256(paths.database.read_bytes()).hexdigest()
    seal["vector_file_sha256"] = hashlib.sha256(paths.vectors.read_bytes()).hexdigest()
    seal["committed_window_count"] = 1
    seal["committed_vector_bytes"] = 8
    paths.seal_receipt.write_bytes(persistence.canonical_json_bytes(seal))
    decision = persistence.AdmissionDecision("ADMITTED", "synthetic-trust-anchor")
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": persistence._domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", persistence.canonical_json_bytes(seal)),
        "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE", "decision": "ADMITTED",
        "trusted_authorization_ref": decision.trusted_authorization_ref,
    }
    trust = persistence.AdmissionTrustExpectation(
        identity.video_generation_id, identity.video_revision_id,
        persistence._admission_receipt_sha256(admission),
    )
    with pytest.raises(ValueError, match="COVERAGE|COMPLETE"):
        persistence.publish_video_admission(paths, seal, decision, trust)
    paths.admission_receipt.write_bytes(persistence.canonical_json_bytes(admission))
    with pytest.raises(ValueError, match="COVERAGE|COMPLETE"):
        persistence.verify_admitted_video_revision(paths, trust)


def test_interrupted_finalization_revalidates_vector_evidence_before_seal(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, begin_video_finalization, build_video_identity, open_video_revision, resume_video_finalization, video_revision_paths

    spec = _two_window_spec()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        _append_expected_window(store, spec, 0)
        _append_expected_window(store, spec, 1)
        begin_video_finalization(store)
    with paths.vectors.open("r+b") as vector_file:
        vector_file.write(b"corrupt!")
    with pytest.raises(ValueError, match="CORRUPT"):
        resume_video_finalization(paths, identity)
    assert not paths.seal_receipt.exists()


def test_existing_seal_is_recognized_only_when_full_contract_matches(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, begin_video_finalization, build_video_identity, canonical_json_bytes, open_video_revision, resume_video_finalization, video_revision_paths

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        _append_expected_window(store, spec, 0)
        begin_video_finalization(store)
    receipt = resume_video_finalization(paths, identity)
    receipt["coverage_state"] = "PARTIAL"
    paths.seal_receipt.write_bytes(canonical_json_bytes(receipt))
    with pytest.raises(ValueError, match="SEAL"):
        resume_video_finalization(paths, identity)


def test_ordinary_open_refuses_revision_after_finalization_marker(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, build_video_identity, open_video_revision, video_revision_paths,
    )

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True):
        paths.finalization_intent.write_bytes(b"{}")
    with pytest.raises(ValueError, match="FINALIZATION"):
        with open_video_revision(paths, identity, create=False):
            pass


def test_seal_requires_marker_and_publishes_detached_receipt_once(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, begin_video_finalization, build_video_identity,
        open_video_revision, resume_video_finalization, video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
        begin_video_finalization(store)
    sealed = resume_video_finalization(paths, identity)
    sealed_bytes = paths.seal_receipt.read_bytes()
    assert sealed["coverage_state"] == "COMPLETE"
    assert resume_video_finalization(paths, identity) == sealed
    assert paths.seal_receipt.read_bytes() == sealed_bytes


def test_process_exit_after_finalization_intent_resumes_without_payload_change(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity, video_revision_paths

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    code = r'''
import os, sys
import numpy as np
from pathlib import Path
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
from persistent_local_index.video_persistence import VideoBuildSpec, append_video_window, begin_video_finalization, build_video_identity, open_video_revision, video_revision_paths
spec=VideoBuildSpec.synthetic_fixture(); identity=build_video_identity(spec)
paths=video_revision_paths(Path(sys.argv[1]),identity.video_generation_id,identity.video_revision_id)
with open_video_revision(paths,identity,create=True) as store:
    window=OrderedVideoWindow('a'*64,0,0,2,1,30,'synthetic-window-v1','synthetic-sampling-v1',1,(OrderedVideoFrame('frame-0',0,'b'*64,None),))
    receipt=ProcessorReceipt(spec.expected_coverage[0]['window_fingerprint'],('frame-0',),('b'*64,),1,None,'preflight',None,None)
    append_video_window(store,window,receipt,spec.expected_coverage[0]['occurrence_bindings'],np.asarray([1,0],dtype=np.float32))
    begin_video_finalization(store)
    os._exit(73)
'''
    env = dict(__import__("os").environ, PYTHONPATH="experiments:src")
    result = subprocess.run([sys.executable, "-c", code, str(tmp_path)], cwd=Path(__file__).parents[3], env=env, timeout=10)
    assert result.returncode == 73
    before_vectors = paths.vectors.read_bytes()
    before_manifest = paths.manifest.read_bytes()
    db = sqlite3.connect(f"file:{paths.database}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        from persistent_local_index.video_persistence import _logical_records_sha256
        before_logical = _logical_records_sha256(db)
    finally:
        db.close()
    from persistent_local_index.video_persistence import (
        append_video_window, open_video_revision, recover_video_revision, resume_video_finalization,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
    with pytest.raises(ValueError, match="FINALIZATION"):
        with open_video_revision(paths, identity, create=False):
            pass
    with open_video_revision(paths, identity, create=False, _allow_finalization=True) as store:
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        with pytest.raises(ValueError, match="FINALIZATION"):
            append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
        with pytest.raises(ValueError, match="FINALIZATION"):
            recover_video_revision(store)
    sealed = resume_video_finalization(paths, identity)
    assert sealed["coverage_state"] == "COMPLETE"
    assert paths.vectors.read_bytes() == before_vectors
    assert paths.manifest.read_bytes() == before_manifest
    assert sealed["logical_records_sha256"] == before_logical


def test_writer_lock_remains_held_after_database_close_until_seal_publication(tmp_path: Path, monkeypatch):
    import persistent_local_index.video_persistence as persistence
    from persistent_local_index.storage import WriterLock
    from persistent_local_index.video_persistence import VideoBuildSpec, append_video_window, begin_video_finalization, build_video_identity, open_video_revision, resume_video_finalization, video_revision_paths
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
        begin_video_finalization(store)
    original = persistence._write_new_file
    observed = []
    def check_lock(path, payload):
        if path == paths.seal_receipt:
            assert not store.active
            with pytest.raises(RuntimeError, match="CONCURRENT_WRITER"):
                with WriterLock(paths.lock):
                    pass
            observed.append(True)
        return original(path, payload)
    monkeypatch.setattr(persistence, "_write_new_file", check_lock)
    resume_video_finalization(paths, identity)
    assert observed == [True]


def test_readonly_admission_rejects_untrusted_digest_without_mutation(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        AdmissionDecision, AdmissionTrustExpectation, VideoBuildSpec, append_video_window,
        begin_video_finalization, build_video_identity, open_video_revision,
        publish_video_admission, resume_video_finalization, verify_admitted_video_revision,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": __import__("hashlib").sha256(b"VIP07:VIDEO-SEAL-RECEIPT:v1\0" + __import__("json").dumps(seal, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": "synthetic-trust-anchor",
    }
    expected_digest = __import__("hashlib").sha256(b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\0" + __import__("json").dumps(admission, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    wrong = AdmissionTrustExpectation(identity.video_generation_id, identity.video_revision_id, "0" * 64)
    with pytest.raises(ValueError, match="TRUST"):
        publish_video_admission(paths, seal, AdmissionDecision("ADMITTED", "synthetic-trust-anchor"), wrong)
    entries_before = sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in paths.root.iterdir())
    with pytest.raises(ValueError, match="MISSING"):
        verify_admitted_video_revision(paths, wrong)
    entries_after = sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in paths.root.iterdir())
    assert entries_after == entries_before
    trust = AdmissionTrustExpectation(identity.video_generation_id, identity.video_revision_id, expected_digest)
    publish_video_admission(paths, seal, AdmissionDecision("ADMITTED", "synthetic-trust-anchor"), trust)
    entries_before = sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in paths.root.iterdir())
    assert verify_admitted_video_revision(paths, trust)["decision"] == "ADMITTED"
    entries_after = sorted((p.name, p.stat().st_size, p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None) for p in paths.root.iterdir())
    assert entries_after == entries_before
    import uuid
    with pytest.raises(ValueError, match="PATH_IDENTITY"):
        verify_admitted_video_revision(paths, AdmissionTrustExpectation(identity.video_generation_id, str(uuid.uuid4()), expected_digest))
    original_seal_bytes = paths.seal_receipt.read_bytes()
    original_admission_bytes = paths.admission_receipt.read_bytes()
    original_database_bytes = paths.database.read_bytes()
    original_vector_bytes = paths.vectors.read_bytes()
    paths.admission_receipt.write_bytes(b"conflicting-receipt")
    with pytest.raises(ValueError, match="CONFLICT"):
        publish_video_admission(paths, seal, AdmissionDecision("ADMITTED", "synthetic-trust-anchor"), trust)
    assert paths.admission_receipt.read_bytes() == b"conflicting-receipt"
    from persistent_local_index.video_persistence import _admission_receipt_sha256, _domain_sha, _logical_records_sha256, canonical_json_bytes
    def forge_admission(seal_value, admission_value):
        paths.seal_receipt.write_bytes(canonical_json_bytes(seal_value))
        admission_value["seal_receipt_sha256"] = _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\0", canonical_json_bytes(seal_value))
        admission_value["logical_records_sha256"] = seal_value["logical_records_sha256"]
        admission_bytes = canonical_json_bytes(admission_value)
        paths.admission_receipt.write_bytes(admission_bytes)
        return AdmissionTrustExpectation(identity.video_generation_id, identity.video_revision_id, _admission_receipt_sha256(admission_value))

    seal = __import__("json").loads(original_seal_bytes)
    admission = __import__("json").loads(original_admission_bytes)
    wrong_policy = dict(seal, policy_id="f" * 64)
    forged_trust = forge_admission(wrong_policy, dict(admission))
    with pytest.raises(ValueError, match="SEAL_IDENTITY"):
        verify_admitted_video_revision(paths, forged_trust)
    wrong_mode = dict(seal, qualification_mode="REAL_EG2")
    forged_trust = forge_admission(wrong_mode, dict(admission))
    with pytest.raises(ValueError, match="SEAL_RECEIPT_INVALID"):
        verify_admitted_video_revision(paths, forged_trust)

    paths.seal_receipt.write_bytes(original_seal_bytes)
    paths.admission_receipt.write_bytes(original_admission_bytes)
    db = sqlite3.connect(paths.database)
    try:
        db.execute("UPDATE video_expected_windows SET start_pts=1 WHERE expected_ordinal=0")
        db.commit()
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        db.execute("PRAGMA journal_mode=DELETE")
    finally:
        db.close()
    seal = __import__("json").loads(original_seal_bytes)
    admission = __import__("json").loads(original_admission_bytes)
    db = sqlite3.connect(f"file:{paths.database}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    try:
        seal["logical_records_sha256"] = _logical_records_sha256(db)
    finally:
        db.close()
    seal["sqlite_file_sha256"] = __import__("hashlib").sha256(paths.database.read_bytes()).hexdigest()
    forged_trust = forge_admission(seal, admission)
    with pytest.raises(ValueError, match="TEMPORAL_BINDING"):
        verify_admitted_video_revision(paths, forged_trust)

    paths.database.write_bytes(original_database_bytes)
    paths.vectors.write_bytes(original_vector_bytes + b"x")
    seal = __import__("json").loads(original_seal_bytes)
    seal["vector_file_sha256"] = __import__("hashlib").sha256(paths.vectors.read_bytes()).hexdigest()
    admission = __import__("json").loads(original_admission_bytes)
    forged_trust = forge_admission(seal, admission)
    with pytest.raises(ValueError, match="SEALED_STATE|SEALED_VECTOR_LENGTH"):
        verify_admitted_video_revision(paths, forged_trust)


@pytest.mark.parametrize("dtype", [np.float16, np.float64, np.int32])
def test_append_video_window_rejects_non_float32_before_mutation(tmp_path: Path, dtype):
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
    from persistent_local_index.video_persistence import (
        VideoBuildSpec, append_video_window, build_video_identity, open_video_revision,
        video_revision_paths,
    )

    spec = VideoBuildSpec.synthetic_fixture()
    expected = spec.expected_coverage[0]
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    window = OrderedVideoWindow(
        source_sha256=expected["source_sha256"], stream_index=expected["stream_index"],
        start_pts=expected["start_pts"], end_pts_exclusive=expected["end_pts_exclusive"],
        timebase_num=expected["timebase_num"], timebase_den=expected["timebase_den"],
        construction_id=expected["construction_id"], sampling_policy_id=expected["sampling_policy_id"],
        sampling_policy_version=expected["sampling_policy_version"],
        frames=(OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
    )
    receipt = ProcessorReceipt(
        expected["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None,
        "preflight", None, None,
    )
    bindings = expected["occurrence_bindings"]
    materialized_tables = (
        "video_execution_outcomes", "video_windows", "video_window_frames",
        "video_window_occurrences", "video_processor_receipts",
    )

    def persisted_evidence(conn):
        return tuple(tuple(conn.execute(f"SELECT * FROM {table} ORDER BY rowid")) for table in materialized_tables)

    with open_video_revision(paths, identity, create=True) as store:
        vector_bytes = paths.vectors.read_bytes()
        with sqlite3.connect(paths.database) as conn:
            state_before = conn.execute(
                "SELECT committed_window_count, committed_vector_bytes FROM video_generation_state"
            ).fetchone()
            evidence_before = persisted_evidence(conn)
        with pytest.raises(ValueError, match="^VIDEO_VECTOR_MUST_BE_FLOAT32$"):
            append_video_window(store, window, receipt, bindings, np.asarray([1, 0], dtype=dtype))
        assert paths.vectors.read_bytes() == vector_bytes
        with sqlite3.connect(paths.database) as conn:
            assert conn.execute(
                "SELECT committed_window_count, committed_vector_bytes FROM video_generation_state"
            ).fetchone() == state_before == (0, 0)
            assert persisted_evidence(conn) == evidence_before

        append_video_window(store, window, receipt, bindings, np.asarray([1, 0], dtype=np.float32))
    assert paths.vectors.read_bytes() == np.asarray([1, 0], dtype="<f4").tobytes()
    with sqlite3.connect(paths.database) as conn:
        assert conn.execute(
            "SELECT committed_window_count, committed_vector_bytes FROM video_generation_state"
        ).fetchone() == (1, 8)
        assert conn.execute(
            "SELECT status, vector_row_id FROM video_execution_outcomes WHERE subject_kind='WINDOW'"
        ).fetchone() == ("COMMITTED", 0)


def test_append_rejects_wrong_vector_length_before_mutation(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, append_video_window, build_video_identity, open_video_revision, video_revision_paths
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        with pytest.raises(ValueError, match="SHAPE"):
            append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1.0], dtype=np.float32))
    assert paths.vectors.read_bytes() == b""
    with sqlite3.connect(paths.database) as conn:
        assert conn.execute("SELECT committed_window_count,committed_vector_bytes FROM video_generation_state").fetchone() == (0, 0)


def test_logical_records_digest_binds_nested_expected_occurrence_bindings(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, _logical_records_sha256, build_video_identity, open_video_revision, video_revision_paths

    identity = build_video_identity(_two_window_spec())
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        before = _logical_records_sha256(store.connection)
        store.connection.execute("UPDATE video_expected_occurrences SET authorization_ref='changed-authorization'")
        after = _logical_records_sha256(store.connection)
    assert before != after


def test_policy_version_must_match_expected_windows():
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity
    from dataclasses import replace

    spec = VideoBuildSpec.synthetic_fixture()
    wrong_policy_version = replace(spec, expected_coverage=({**spec.expected_coverage[0], "sampling_policy_version": 2},))
    with pytest.raises(ValueError, match="POLICY|VERSION"):
        build_video_identity(wrong_policy_version)


def test_duplicate_declared_occurrence_identity_fails_preflight():
    from dataclasses import replace

    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity

    spec = VideoBuildSpec.synthetic_fixture()
    duplicate = dict(spec.declared_inventory[0], inventory_ordinal=1)
    with pytest.raises(ValueError, match="DUPLICATE|OCCURRENCE"):
        build_video_identity(replace(spec, declared_inventory=(spec.declared_inventory[0], duplicate)))
    duplicate_window = dict(spec.expected_coverage[0], expected_ordinal=1)
    with pytest.raises(ValueError, match="DUPLICATE|FINGERPRINT"):
        build_video_identity(replace(spec, expected_coverage=(spec.expected_coverage[0], duplicate_window)))


def test_unavailable_outcome_is_refused_before_vector_append(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, append_video_window, build_video_identity, open_video_revision, video_revision_paths
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        store.connection.execute("UPDATE video_execution_outcomes SET status='UNAVAILABLE' WHERE subject_kind='WINDOW'")
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        before_vectors = paths.vectors.read_bytes()
        with pytest.raises(ValueError, match="OUTCOME"):
            append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
        assert paths.vectors.read_bytes() == before_vectors


def test_invalid_committed_byte_geometry_is_refused_before_vector_append(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, append_video_window, build_video_identity, open_video_revision, video_revision_paths
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        store.connection.execute("UPDATE video_generation_state SET committed_vector_bytes=?", (2**63 - 1,))
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None, "preflight", None, None)
        with pytest.raises(ValueError, match="COMMITTED_BYTES_NOT_ROW_ALIGNED"):
            append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
    assert paths.vectors.read_bytes() == b""


def test_receipt_nested_fields_require_exact_member_types_before_mutation(tmp_path: Path):
    from persistent_local_index.video_persistence import VideoBuildSpec, append_video_window, build_video_identity, open_video_revision, video_revision_paths
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    class StringSubclass(str):
        pass

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        window = OrderedVideoWindow("a" * 64, 0, 0, 2, 1, 30, "synthetic-window-v1", "synthetic-sampling-v1", 1,
                                   (OrderedVideoFrame("frame-0", 0, "b" * 64, None),))
        receipt = ProcessorReceipt(spec.expected_coverage[0]["window_fingerprint"], (StringSubclass("frame-0"),), ("b" * 64,), 1, None, "preflight", None, None)
        with pytest.raises(ValueError, match="RECEIPT"):
            append_video_window(store, window, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.asarray([1, 0], dtype=np.float32))
    assert paths.vectors.read_bytes() == b""


def _f68_persisted_snapshot(store):
    tables = (
        "video_generation_state", "video_source_inventory", "video_expected_windows",
        "video_expected_occurrences", "video_execution_outcomes", "video_windows",
        "video_window_frames", "video_window_occurrences", "video_processor_receipts",
    )
    mirror = store.paths.committed_mirror
    return (
        store.paths.vectors.read_bytes(),
        mirror.read_bytes() if mirror.exists() else None,
        tuple(tuple(tuple(row) for row in store.connection.execute(
            f"SELECT * FROM {table} ORDER BY rowid")) for table in tables),
    )


def test_f68_ordered_append_restart_complete_admission(tmp_path):
    import hashlib
    from persistent_local_index.video_persistence import (
        AdmissionDecision, AdmissionTrustExpectation, begin_video_finalization,
        build_video_identity, open_video_revision, publish_video_admission,
        recover_video_revision, resume_video_finalization, verify_admitted_video_revision,
        video_revision_paths, append_video_window,
    )
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, ordered_video_window_fingerprint,
    )

    spec = _two_window_spec()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        before = _f68_persisted_snapshot(store)
        with pytest.raises(ValueError, match="^VIDEO_WINDOW_OUT_OF_ORDER$"):
            _append_expected_window(store, spec, 1)
        assert _f68_persisted_snapshot(store) == before
        assert _append_expected_window(store, spec, 0) == 0
        assert paths.vectors.read_bytes() == np.array([1, 0], dtype="<f4").tobytes()
        assert tuple(store.connection.execute("SELECT committed_window_count,committed_vector_bytes FROM video_generation_state").fetchone()) == (1, 8)
        before = _f68_persisted_snapshot(store)
        with pytest.raises(ValueError, match="^VIDEO_WINDOW_OUTCOME_NOT_PENDING$"):
            _append_expected_window(store, spec, 0)
        assert _f68_persisted_snapshot(store) == before
        unknown = OrderedVideoWindow("a" * 64, 0, 4, 6, 1, 30,
            "synthetic-window-v1", "synthetic-sampling-v1", 1,
            (OrderedVideoFrame("unknown", 4, "d" * 64, None),))
        receipt = ProcessorReceipt(ordered_video_window_fingerprint(unknown),
            ("unknown",), ("d" * 64,), 1, None, "preflight", None, None)
        with pytest.raises(ValueError, match="^VIDEO_WINDOW_NOT_EXPECTED$"):
            append_video_window(store, unknown, receipt, spec.expected_coverage[0]["occurrence_bindings"], np.array([1, 0], dtype="<f4"))
        assert _f68_persisted_snapshot(store) == before
    with open_video_revision(paths, identity, create=False) as store:
        assert recover_video_revision(store) == (1, 8)
        assert _f68_persisted_snapshot(store) == before
        assert _append_expected_window(store, spec, 1) == 1
        assert tuple(tuple(row) for row in store.connection.execute(
            "SELECT vector_row_id,window_fingerprint FROM video_windows ORDER BY vector_row_id"
        )) == tuple((i, item["window_fingerprint"]) for i, item in enumerate(spec.expected_coverage))
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    assert seal["coverage_state"] == "COMPLETE"
    assert seal["committed_window_count"] == 2
    payload_before = tuple(path.read_bytes() for path in (paths.database, paths.vectors, paths.manifest))
    def canonical(value):
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1", "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(b"VIP07:VIDEO-SEAL-RECEIPT:v1\0" + canonical(seal)).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"], "coverage_state": "COMPLETE",
        "decision": "ADMITTED", "trusted_authorization_ref": "f68-synthetic-trust",
    }
    trust = AdmissionTrustExpectation(identity.video_generation_id, identity.video_revision_id,
        hashlib.sha256(b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\0" + canonical(admission)).hexdigest())
    publish_video_admission(paths, seal, AdmissionDecision("ADMITTED", "f68-synthetic-trust"), trust)
    result = verify_admitted_video_revision(paths, trust)
    assert result["decision"] == "ADMITTED" and result["coverage_state"] == "COMPLETE"
    assert tuple(path.read_bytes() for path in (paths.database, paths.vectors, paths.manifest)) == payload_before


def test_read_admitted_video_revision_returns_authenticated_window_vectors(tmp_path: Path):
    import hashlib

    from persistent_local_index.video_persistence import (
        AdmissionDecision, AdmissionTrustExpectation, VideoBuildSpec, append_video_window,
        begin_video_finalization, build_video_identity, open_video_revision,
        publish_video_admission, resume_video_finalization, video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        expected = spec.expected_coverage[0]
        window = OrderedVideoWindow(
            expected["source_sha256"], expected["stream_index"], expected["start_pts"],
            expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"],
            expected["construction_id"], expected["sampling_policy_id"],
            expected["sampling_policy_version"],
            (OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
        )
        receipt = ProcessorReceipt(
            expected["window_fingerprint"], ("frame-0",), ("b" * 64,), 1,
            None, "preflight", None, None,
        )
        append_video_window(
            store, window, receipt, expected["occurrence_bindings"],
            np.asarray([1.0, 0.0], dtype=np.float32),
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    canonical = lambda value: json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode()
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(
            b"VIP07:VIDEO-SEAL-RECEIPT:v1\0" + canonical(seal)
        ).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": "reader-synthetic-trust",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id, identity.video_revision_id,
        hashlib.sha256(
            b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\0" + canonical(admission)
        ).hexdigest(),
    )
    publish_video_admission(
        paths, seal, AdmissionDecision("ADMITTED", "reader-synthetic-trust"), trust
    )

    from persistent_local_index import video_persistence

    reader = getattr(video_persistence, "read_admitted_video_revision", None)
    assert callable(reader), "admitted reader must expose validated window records and vectors"
    payload_before = tuple(path.read_bytes() for path in (paths.database, paths.vectors, paths.manifest))
    snapshot = reader(paths, trust)
    assert snapshot.generation_id == identity.video_generation_id
    assert snapshot.revision_id == identity.video_revision_id
    assert len(snapshot.records) == 1
    assert snapshot.records[0].vector_row_id == 0
    assert snapshot.records[0].metadata["window_fingerprint"] == expected["window_fingerprint"]
    assert snapshot.records[0].metadata["start_pts"] == expected["start_pts"]
    assert snapshot.vectors == (np.asarray([1.0, 0.0], dtype="<f4").tobytes(),)
    assert type(snapshot.records) is tuple and type(snapshot.vectors) is tuple
    with pytest.raises(TypeError):
        snapshot.records[0].metadata["start_pts"] = -1
    assert tuple(path.read_bytes() for path in (paths.database, paths.vectors, paths.manifest)) == payload_before
    assert not any(Path(str(paths.database) + suffix).exists() for suffix in ("-wal", "-shm", "-journal"))


def _admitted_reader_fixture(tmp_path: Path):
    import hashlib

    from persistent_local_index.video_persistence import (
        AdmissionDecision, AdmissionTrustExpectation, VideoBuildSpec, append_video_window,
        begin_video_finalization, build_video_identity, open_video_revision,
        publish_video_admission, resume_video_finalization, video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        expected = spec.expected_coverage[0]
        window = OrderedVideoWindow(
            expected["source_sha256"], expected["stream_index"], expected["start_pts"],
            expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"],
            expected["construction_id"], expected["sampling_policy_id"],
            expected["sampling_policy_version"],
            (OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
        )
        receipt = ProcessorReceipt(
            expected["window_fingerprint"], ("frame-0",), ("b" * 64,), 1,
            None, "preflight", None, None,
        )
        append_video_window(
            store, window, receipt, expected["occurrence_bindings"],
            np.asarray([1.0, 0.0], dtype=np.float32),
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)
    canonical = lambda value: json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode()
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(
            b"VIP07:VIDEO-SEAL-RECEIPT:v1\0" + canonical(seal)
        ).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": "reader-synthetic-trust",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id, identity.video_revision_id,
        hashlib.sha256(
            b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\0" + canonical(admission)
        ).hexdigest(),
    )
    publish_video_admission(
        paths, seal, AdmissionDecision("ADMITTED", "reader-synthetic-trust"), trust
    )
    return paths, trust, identity


def test_admitted_video_reader_rejects_wrong_trust_and_snapshot_over_limit(tmp_path: Path, monkeypatch):
    from dataclasses import replace

    from persistent_local_index import video_persistence

    paths, trust, _ = _admitted_reader_fixture(tmp_path)
    before = tuple(path.read_bytes() for path in (
        paths.manifest, paths.database, paths.vectors, paths.seal_receipt, paths.admission_receipt,
    ))
    wrong = replace(trust, admission_receipt_sha256="0" * 64)
    with pytest.raises(ValueError, match="TRUST_DIGEST_MISMATCH"):
        video_persistence.read_admitted_video_revision(paths, wrong)
    monkeypatch.setattr(video_persistence, "MAX_ADMITTED_VIDEO_SNAPSHOT_BYTES", 1)
    with pytest.raises(ValueError, match="SNAPSHOT_LIMIT_EXCEEDED"):
        video_persistence.read_admitted_video_revision(paths, trust)
    assert before == tuple(path.read_bytes() for path in (
        paths.manifest, paths.database, paths.vectors, paths.seal_receipt, paths.admission_receipt,
    ))


def test_admitted_video_reader_detects_vector_replacement_after_validation_starts(tmp_path: Path, monkeypatch):
    import os

    from persistent_local_index import video_persistence

    paths, trust, _ = _admitted_reader_fixture(tmp_path)
    original_verify = video_persistence._verify_admitted_video_revision_snapshot
    replaced = False

    def replace_after_authentication(*args, **kwargs):
        nonlocal replaced
        result = original_verify(*args, **kwargs)
        if kwargs.get("database_fd") is not None and not replaced:
            replacement = paths.root / "replacement.tmp"
            replacement.write_bytes(paths.vectors.read_bytes() + b"x")
            os.replace(replacement, paths.vectors)
            replaced = True
        return result

    monkeypatch.setattr(
        video_persistence, "_verify_admitted_video_revision_snapshot", replace_after_authentication
    )
    with pytest.raises(ValueError, match="SNAPSHOT_FILE_CHANGED"):
        video_persistence.read_admitted_video_revision(paths, trust)
    assert replaced


def test_admitted_video_reader_refuses_missing_payload_without_repair(tmp_path: Path):
    from persistent_local_index import video_persistence

    paths, trust, _ = _admitted_reader_fixture(tmp_path)
    paths.vectors.unlink()
    with pytest.raises(ValueError, match="VIDEO_REVISION_INCOMPLETE"):
        video_persistence.read_admitted_video_revision(paths, trust)
    assert not paths.vectors.exists()


@pytest.mark.parametrize("payload_name", ["database", "vectors"])
def test_admitted_video_reader_rejects_corrupt_authenticated_payload(tmp_path: Path, payload_name):
    from persistent_local_index import video_persistence

    paths, trust, _ = _admitted_reader_fixture(tmp_path)
    payload_path = paths.database if payload_name == "database" else paths.vectors
    original = payload_path.read_bytes()
    payload_path.write_bytes(original + b"corruption")
    with pytest.raises(ValueError, match="VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH"):
        video_persistence.read_admitted_video_revision(paths, trust)
    assert payload_path.read_bytes() == original + b"corruption"


def test_unsealed_video_revision_is_not_read_or_repaired(tmp_path: Path):
    from persistent_local_index.video_persistence import (
        AdmissionTrustExpectation, VideoBuildSpec, build_video_identity,
        open_video_revision, video_revision_paths,
    )
    from persistent_local_index import video_persistence

    identity = build_video_identity(VideoBuildSpec.synthetic_fixture())
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True):
        pass
    before = tuple(sorted(path.name for path in paths.root.iterdir()))
    trust = AdmissionTrustExpectation(identity.video_generation_id, identity.video_revision_id, "0" * 64)
    with pytest.raises(ValueError, match="VIDEO_ADMISSION_RECEIPT_MISSING"):
        video_persistence.read_admitted_video_revision(paths, trust)
    assert tuple(sorted(path.name for path in paths.root.iterdir())) == before


def test_admitted_video_reader_detects_vector_mutation_during_consumption(tmp_path: Path, monkeypatch):
    import os

    from persistent_local_index import video_persistence

    paths, trust, _ = _admitted_reader_fixture(tmp_path)
    original_check = video_persistence._ensure_admitted_payloads_unchanged
    mutated = False

    def mutate_before_final_consistency_check(*args, **kwargs):
        nonlocal mutated
        replacement = paths.root / "vector-replacement.tmp"
        replacement.write_bytes(paths.vectors.read_bytes() + b"x")
        os.replace(replacement, paths.vectors)
        mutated = True
        return original_check(*args, **kwargs)

    monkeypatch.setattr(
        video_persistence, "_ensure_admitted_payloads_unchanged", mutate_before_final_consistency_check
    )
    with pytest.raises(ValueError, match="SNAPSHOT_FILE_CHANGED"):
        video_persistence.read_admitted_video_revision(paths, trust)
    assert mutated


def test_f68_malformed_committed_mapping_refuses_recovery(tmp_path):
    from persistent_local_index.video_persistence import (
        build_video_identity, open_video_revision, recover_video_revision, video_revision_paths,
    )
    spec = _two_window_spec()
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
        assert _append_expected_window(store, spec, 0) == 0
        # Deliberately corrupt a synthetic row association, leaving its evidence intact.
        store.connection.execute("UPDATE video_windows SET window_fingerprint=? WHERE vector_row_id=0",
                                 (spec.expected_coverage[1]["window_fingerprint"],))
        before = _f68_persisted_snapshot(store)
        with pytest.raises(ValueError, match="^VIDEO_COMMITTED_RECEIPT_FIELDS_INVALID$"):
            recover_video_revision(store)
        assert _f68_persisted_snapshot(store) == before
