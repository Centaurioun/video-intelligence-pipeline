from __future__ import annotations

from dataclasses import replace
import hashlib

import numpy as np
import pytest

from gate0.canonical_json import canonical_json_bytes
from persistent_local_index.video_persistence import (
    AdmissionDecision,
    AdmissionTrustExpectation,
    VideoBuildSpec,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    open_video_revision,
    publish_video_admission,
    read_admitted_video_revision,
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


@pytest.mark.parametrize(
    "start,end,frame_pts,expected_schema",
    (
        (0, 2, (0,), 1),
        (-3003, 6006, (-3003, 0, 1500, 4500), 2),
        (-6006, -1500, (-6006, -3003), 2),
    ),
)
def test_signed_pts_persists_and_reads_without_changing_legacy_v1_identity(
    tmp_path, start, end, frame_pts, expected_schema,
):
    template = VideoBuildSpec.synthetic_fixture(window_start_pts=start)
    original = template.expected_coverage[0]
    frames = tuple(
        OrderedVideoFrame(f"frame-{i}", pts, f"{i + 1:064x}", None)
        for i, pts in enumerate(frame_pts)
    )
    window = OrderedVideoWindow(
        source_sha256=original["source_sha256"],
        stream_index=original["stream_index"],
        start_pts=start,
        end_pts_exclusive=end,
        timebase_num=original["timebase_num"],
        timebase_den=original["timebase_den"],
        construction_id=original["construction_id"],
        sampling_policy_id=original["sampling_policy_id"],
        sampling_policy_version=original["sampling_policy_version"],
        frames=frames,
    )
    fingerprint = ordered_video_window_fingerprint(window)
    binding = dict(original["occurrence_bindings"][0])
    binding["temporal_binding_sha256"] = temporal_binding_sha256(
        window_fingerprint=fingerprint,
        occurrence_id=binding["occurrence_id"],
        source_revision_id=binding["source_revision_id"],
        source_sha256=window.source_sha256,
        authorization_ref=binding["authorization_ref"],
        stream_index=window.stream_index,
        start_pts=start,
        end_pts_exclusive=end,
        timebase_num=window.timebase_num,
        timebase_den=window.timebase_den,
    )
    expected = {
        **original,
        "window_fingerprint": fingerprint,
        "start_pts": start,
        "end_pts_exclusive": end,
        "occurrence_bindings": (binding,),
    }
    spec = replace(template, expected_coverage=(expected,))
    identity = build_video_identity(spec)
    assert identity.generation["video_storage_schema_version"] == expected_schema

    paths = video_revision_paths(
        tmp_path / "index", identity.video_generation_id, identity.video_revision_id,
    )
    receipt = ProcessorReceipt(
        window_fingerprint=fingerprint,
        frame_ids=tuple(frame.frame_id for frame in frames),
        decoded_input_sha256s=tuple(frame.decoded_input_sha256 for frame in frames),
        retained_frame_count=len(frames),
        output_frame_ids=None,
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    vector = np.asarray([1.0, 0.0], dtype=np.float32)
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(store, window, receipt, (binding,), vector)
        begin_video_finalization(store)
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
        "trusted_authorization_ref": "signed-pts-synthetic-test",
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
        AdmissionDecision("ADMITTED", "signed-pts-synthetic-test"),
        trust,
    )

    persisted = read_admitted_video_revision(paths, trust)
    record = persisted.records[0]
    assert (record.metadata["start_pts"], record.metadata["end_pts_exclusive"]) == (start, end)
    assert tuple(frame["pts"] for frame in record.metadata["frames"]) == frame_pts
    assert (persisted.expected_coverage[0]["start_pts"],
            persisted.expected_coverage[0]["end_pts_exclusive"]) == (start, end)
    assert persisted.expected_coverage[0]["window_fingerprint"] == fingerprint
