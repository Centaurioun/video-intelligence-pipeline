from __future__ import annotations

import hashlib
import json

import numpy as np

from persistent_local_index.video_persistence import (
    AdmissionDecision,
    AdmissionTrustExpectation,
    VideoBuildSpec,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    open_video_revision,
    publish_video_admission,
    resume_video_finalization,
    video_revision_paths,
)
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt
from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime


def test_video_retrieval_reads_real_trusted_admitted_synthetic_revision(tmp_path):
    from vip_fvs.video_retrieval import rank_admitted_video_windows

    profile = SyntheticEG2Profile(
        profile_id="vip07-eg2-synthetic-persistence-v1",
        model_identity="synthetic-eg2-model-v1",
        processor_identity="synthetic-eg2-processor-v1",
        encoder_contract_id="synthetic-eg2-joint-window-v1",
        preprocessing_id="synthetic-eg2-preprocess-v1",
        dimension=2,
        normalization_tolerance=1e-6,
    )
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=lambda queries: np.tile(
            np.asarray([[1.0, 0.0]], dtype=np.float32), (len(queries), 1)
        ),
        video_encoder=lambda _windows: None,
    )
    spec = runtime.bind_video_build_spec(VideoBuildSpec.synthetic_fixture())
    identity = build_video_identity(spec)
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
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
    with open_video_revision(paths, identity, create=True) as store:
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
        "trusted_authorization_ref": "retrieval-synthetic-trust",
    }
    trust = AdmissionTrustExpectation(
        identity.video_generation_id,
        identity.video_revision_id,
        hashlib.sha256(
            b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\0" + canonical(admission)
        ).hexdigest(),
    )
    publish_video_admission(
        paths, seal, AdmissionDecision("ADMITTED", "retrieval-synthetic-trust"), trust
    )

    result = rank_admitted_video_windows(
        paths, identity.video_generation_id, identity.video_revision_id,
        trust, runtime, "a synthetic query", top_k=5,
    )

    assert len(result.hits) == 1
    hit = result.hits[0]
    assert hit.score == 1.0
    assert hit.generation_id == identity.video_generation_id
    assert hit.revision_id == identity.video_revision_id
    assert hit.profile_fingerprint == profile.profile_fingerprint
    assert hit.video_space_id == identity.video_space_id
    assert hit.source_sha256 == expected["source_sha256"]
    assert hit.occurrence_bindings[0].occurrence_id == expected["occurrence_bindings"][0]["occurrence_id"]
    assert (hit.start_pts, hit.end_pts_exclusive, hit.timebase_num, hit.timebase_den) == (
        expected["start_pts"], expected["end_pts_exclusive"],
        expected["timebase_num"], expected["timebase_den"],
    )
    assert hit.evidence_class == "MATCHED" and hit.binding_eligible is False
