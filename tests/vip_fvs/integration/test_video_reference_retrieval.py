"""Frozen composed acceptance contract for P3 VIDEO_REFERENCE retrieval.

This module is signed/frozen at the P3-A checkpoint. Later work must add
supplementary tests in separately owned modules rather than editing this file.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from typing import Any, Mapping

import numpy as np
from PIL import Image

from persistent_local_index import video_persistence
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
from persistent_local_index.storage import WriterLock
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    VideoEmbeddingBatch,
    ordered_video_window_fingerprint,
)
from vip_fvs.local_semantic import CheckedSyntheticEG2Runtime, SyntheticEG2Profile
from vip_fvs.query_modality import QueryModality
from vip_fvs.reference_admission import (
    RegisteredReferenceEntry,
    ReferenceFrameSpec,
    ServerReferenceRegistry,
    TrustedServerStartupContext,
    compute_registry_snapshot_sha256,
    compute_video_reference_manifest_sha256,
)
from vip_fvs.visual_rag_contracts import RationalTimebase


def _canonical_json(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")


def _make_png(path: Path, color: tuple[int, int, int]) -> tuple[str, str]:
    image = Image.new("RGB", (8, 8), color=color)
    raw_image = BytesIO()
    image.save(raw_image, format="PNG")
    encoded = raw_image.getvalue()
    path.write_bytes(encoded)
    return hashlib.sha256(encoded).hexdigest(), hashlib.sha256(image.tobytes()).hexdigest()


def _build_admitted_target(index_root: Path, runtime: CheckedSyntheticEG2Runtime):
    template = VideoBuildSpec.synthetic_fixture()
    build_spec = runtime.bind_video_build_spec(template)
    identity = build_video_identity(build_spec)
    paths = video_revision_paths(
        index_root, identity.video_generation_id, identity.video_revision_id
    )

    if identity.expected_coverage:
        expected = identity.expected_coverage[0]
        window = OrderedVideoWindow(
            source_sha256=expected["source_sha256"],
            stream_index=expected["stream_index"],
            start_pts=expected["start_pts"],
            end_pts_exclusive=expected["end_pts_exclusive"],
            timebase_num=expected["timebase_num"],
            timebase_den=expected["timebase_den"],
            construction_id=expected["construction_id"],
            sampling_policy_id=expected["sampling_policy_id"],
            sampling_policy_version=expected["sampling_policy_version"],
            frames=(OrderedVideoFrame("frame-0", expected["start_pts"], "b" * 64, None),),
        )
        fingerprint = ordered_video_window_fingerprint(window)
        assert fingerprint == expected["window_fingerprint"]
        candidate_receipt = ProcessorReceipt(
            window_fingerprint=fingerprint,
            frame_ids=("frame-0",),
            decoded_input_sha256s=("b" * 64,),
            retained_frame_count=1,
            output_frame_ids=("frame-0",),
            evidence_scope="forward_bound",
            processor_tensor_sha256="c" * 64,
            model_consumed_tensor_sha256="c" * 64,
        )
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(
            store,
            window,
            candidate_receipt,
            identity.expected_coverage[0]["occurrence_bindings"],
            np.asarray([1.0, 0.0], dtype=np.float32),
        )
        begin_video_finalization(store)

    seal = resume_video_finalization(paths, identity)
    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(
            b"VIP07:VIDEO-SEAL-RECEIPT:v1\0" + _canonical_json(seal)
        ).hexdigest(),
        "immutable_manifest_sha256": identity.immutable_manifest_sha256,
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": "p3-synthetic-admission",
    }
    expected_admission_digest = hashlib.sha256(
        b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\0" + _canonical_json(admission)
    ).hexdigest()
    trust = AdmissionTrustExpectation(
        identity.video_generation_id,
        identity.video_revision_id,
        expected_admission_digest,
    )
    publish_video_admission(
        paths,
        seal,
        AdmissionDecision("ADMITTED", "p3-synthetic-admission"),
        trust,
    )
    return paths, identity, build_spec, expected_admission_digest


def _make_reference_fixture(tmp_path: Path):
    query_calls: list[tuple[OrderedVideoWindow, ...]] = []
    encode_callbacks: list[Any] = []
    profile = SyntheticEG2Profile(
        profile_id="p3-synthetic-video-reference-profile-v1",
        model_identity="p3-synthetic-model-v1",
        processor_identity="p3-synthetic-processor-v1",
        encoder_contract_id="p3-synthetic-video-window-v1",
        preprocessing_id="p3-synthetic-preprocess-v1",
        dimension=2,
        normalization_tolerance=1e-6,
    )

    def encode_video(windows):
        submitted = tuple(windows)
        query_calls.append(submitted)
        for callback in tuple(encode_callbacks):
            callback()
        receipts = tuple(
            ProcessorReceipt(
                window_fingerprint=ordered_video_window_fingerprint(window),
                frame_ids=tuple(frame.frame_id for frame in window.frames),
                decoded_input_sha256s=tuple(
                    frame.decoded_input_sha256 for frame in window.frames
                ),
                retained_frame_count=len(window.frames),
                output_frame_ids=tuple(frame.frame_id for frame in window.frames),
                evidence_scope="preflight",
                processor_tensor_sha256=None,
                model_consumed_tensor_sha256=None,
            )
            for window in submitted
        )
        return VideoEmbeddingBatch(
            vectors=np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(submitted), 1)),
            receipts=receipts,
        )

    runtime = CheckedSyntheticEG2Runtime(
        profile=profile,
        text_encoder=lambda queries: np.tile(
            np.asarray([[1.0, 0.0]], dtype=np.float32), (len(queries), 1)
        ),
        video_encoder=encode_video,
    )
    index_root = tmp_path / "index"
    paths, identity, build_spec, admission_digest = _build_admitted_target(index_root, runtime)

    reference_root = tmp_path / "registered-reference"
    reference_root.mkdir()
    frame_specs: list[ReferenceFrameSpec] = []
    original_reference_files: dict[Path, bytes] = {}
    for ordinal, (pts, color) in enumerate(((10, (10, 20, 30)), (20, (40, 50, 60)))):
        relative_path = f"query-frame-{ordinal}.png"
        path = reference_root / relative_path
        encoded_sha, _decoded_sha = _make_png(path, color)
        original_reference_files[path] = path.read_bytes()
        frame_specs.append(
            ReferenceFrameSpec(
                frame_id=f"query-frame-{ordinal}",
                relative_path=relative_path,
                expected_sha256=encoded_sha,
                pts=pts,
            )
        )

    manifest_sha256 = compute_video_reference_manifest_sha256(
        source_sha256="2" * 64,
        source_revision_id="query-source-revision-9",
        stream_index=1,
        timebase=RationalTimebase(1, 1000),
        start_pts=0,
        end_pts_exclusive=30,
        sampling_policy_id=profile.sampling_policy_id,
        sampling_policy_version=profile.sampling_policy_version,
        occurrence_id="query-occurrence-9",
        construction_id=profile.window_construction_id,
        frames=tuple(frame_specs),
    )
    entry = RegisteredReferenceEntry(
        reference_id="p3-video-reference-9",
        modality=QueryModality.VIDEO_REFERENCE,
        relative_path=frame_specs[0].relative_path,
        expected_sha256=frame_specs[0].expected_sha256,
        source_revision_id="query-source-revision-9",
        provenance_ref="p3-query-provenance-9",
        authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
        expected_manifest_sha256=manifest_sha256,
        stream_index=1,
        timebase=RationalTimebase(1, 1000),
        start_pts=0,
        end_pts_exclusive=30,
        sampling_policy_id=profile.sampling_policy_id,
        sampling_policy_version=profile.sampling_policy_version,
        frames=tuple(frame_specs),
        source_sha256="2" * 64,
        occurrence_id="query-occurrence-9",
        construction_id=profile.window_construction_id,
    )
    registry = ServerReferenceRegistry(
        allowed_roots={"root_0": reference_root},
        entries={entry.reference_id: entry},
    )
    expected_registry_commitment = compute_registry_snapshot_sha256(registry)
    startup_context = TrustedServerStartupContext(
        operational_domain="SYNTHETIC_ONLY",
        expected_registry_snapshot_sha256=expected_registry_commitment,
        # P1's existing VIDEO_REFERENCE compatibility field is profile_id.
        expected_runtime_implementation_id=profile.profile_id,
        expected_profile_fingerprint=profile.profile_fingerprint,
        expected_space_id=identity.video_space_id,
        expected_generation_id=identity.video_generation_id,
        expected_video_revision_id=identity.video_revision_id,
        allow_video_reference=True,
        video_build_spec=build_spec,
    )
    return {
        "admission_digest": admission_digest,
        "build_spec": build_spec,
        "encode_callbacks": encode_callbacks,
        "identity": identity,
        "index_root": index_root,
        "original_reference_files": original_reference_files,
        "paths": paths,
        "profile": profile,
        "query_calls": query_calls,
        "registry": registry,
        "registry_commitment": expected_registry_commitment,
        "runtime": runtime,
        "startup_context": startup_context,
    }


def _make_service_context(fixture: Mapping[str, Any]):
    from vip_fvs import video_serving

    assert callable(getattr(video_serving, "search_by_video_reference", None)), (
        "P3 service operation search_by_video_reference is not implemented"
    )
    context_type = getattr(video_serving, "VideoReferenceServingContext", None)
    assert context_type is not None, "P3 VideoReferenceServingContext is not implemented"
    return context_type(
        registry=fixture["registry"],
        runtime=fixture["runtime"],
        startup_context=fixture["startup_context"],
        video_build_spec=fixture["build_spec"],
        index_root=fixture["index_root"],
        expected_admission_receipt_sha256=fixture["admission_digest"],
    )


def _instrument_admitted_reader(monkeypatch):
    calls: list[tuple[object, object]] = []
    actual_reader = video_persistence.read_admitted_video_revision

    def counted_reader(paths, expected_trust):
        calls.append((paths, expected_trust))
        return actual_reader(paths, expected_trust)

    monkeypatch.setattr(video_persistence, "read_admitted_video_revision", counted_reader)
    return calls


def test_admitted_video_reference_uses_one_consumption_and_one_captured_revision(
    tmp_path: Path, monkeypatch,
) -> None:
    from vip_fvs import video_serving

    fixture = _make_reference_fixture(tmp_path)
    read_calls = _instrument_admitted_reader(monkeypatch)
    context = _make_service_context(fixture)

    result = video_serving.search_by_video_reference(
        context, "p3-video-reference-9", top_k=10
    )

    assert len(fixture["query_calls"]) == 1
    assert len(fixture["query_calls"][0]) == 1
    assert len(fixture["query_calls"][0][0].frames) == 2
    assert len(read_calls) == 1
    assert read_calls[0][0] == fixture["paths"]
    assert read_calls[0][1].video_generation_id == fixture["identity"].video_generation_id
    assert read_calls[0][1].video_revision_id == fixture["identity"].video_revision_id
    assert read_calls[0][1].expected_admission_receipt_sha256 == fixture["admission_digest"]

    query = result["query_provenance"]
    assert query["query_modality"] == "VIDEO_REFERENCE"
    assert query["reference_id"] == "p3-video-reference-9"
    assert query["query_media_sha256"] == fixture["registry"].entries[
        "p3-video-reference-9"
    ].expected_sha256
    assert query["source_revision_id"] == "query-source-revision-9"
    assert query["ordered_frame_pts"] == (10, 20)
    assert query["original_query"] is None
    assert query["rrf_score"] is None
    assert query["processor_receipt"]["evidence_scope"] == "preflight"

    assert len(result["hits"]) == 1
    hit = result["hits"][0]
    expected_candidate = fixture["identity"].expected_coverage[0]
    assert hit["score"] == 1.0
    assert hit["generation_id"] == fixture["identity"].video_generation_id
    assert hit["revision_id"] == fixture["identity"].video_revision_id
    assert hit["source_sha256"] == expected_candidate["source_sha256"]
    assert hit["source_sha256"] != query["source_sha256"]
    assert hit["occurrence_bindings"][0]["source_revision_id"] == "synthetic-source-revision-0"
    assert (
        hit["start_pts"], hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"]
    ) == (0, 2, 1, 30)
    assert hit["processor_receipt"]["evidence_scope"] == "forward_bound"
    assert hit["processor_receipt"] != query["processor_receipt"]

    rendered = repr(result)
    assert str(tmp_path) not in rendered
    assert fixture["registry_commitment"] not in rendered
    assert fixture["admission_digest"] not in rendered
    assert all(path.read_bytes() == data for path, data in fixture["original_reference_files"].items())
    assert all("embedding" not in key.lower() and "vector_bytes" not in key.lower()
               for key in _all_mapping_keys(result))


def test_admitted_video_reference_scores_captured_snapshot_after_unlocked_target_mutation(
    tmp_path: Path, monkeypatch,
) -> None:
    from vip_fvs import video_serving

    fixture = _make_reference_fixture(tmp_path)
    read_calls = _instrument_admitted_reader(monkeypatch)
    original_vectors = fixture["paths"].vectors.read_bytes()

    def mutate_after_capture() -> None:
        # The reader must return its immutable bytes and release the cooperative lock
        # before P1 encoding starts. Mutating this temporary fixture then must not
        # change the vector already captured for scoring or cause a second read.
        with WriterLock(fixture["paths"].lock):
            fixture["paths"].vectors.write_bytes(b"\xff" + original_vectors[1:])

    fixture["encode_callbacks"].append(mutate_after_capture)
    context = _make_service_context(fixture)
    result = video_serving.search_by_video_reference(
        context, "p3-video-reference-9", top_k=10
    )

    assert len(read_calls) == 1
    assert fixture["paths"].vectors.read_bytes() != original_vectors
    assert len(fixture["query_calls"]) == 1
    assert len(result["hits"]) == 1
    assert result["hits"][0]["score"] == 1.0
    assert result["hits"][0]["source_sha256"] == "a" * 64


def _all_mapping_keys(value: object) -> set[str]:
    if isinstance(value, Mapping):
        keys = {str(key) for key in value}
        for nested in value.values():
            keys.update(_all_mapping_keys(nested))
        return keys
    if isinstance(value, (tuple, list)):
        keys: set[str] = set()
        for nested in value:
            keys.update(_all_mapping_keys(nested))
        return keys
    return set()
