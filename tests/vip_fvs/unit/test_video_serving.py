"""Direct unit tests for shared ordered-video serving and public projection."""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

from vip_fvs.local_semantic import (
    SyntheticEG2Profile,
    resolve_synthetic_eg2_runtime,
)
from vip_fvs.public_projection import json_safe_value
from vip_fvs.video_serving import search_admitted_video


_VALID_SHA256 = "a" * 64
_VALID_UUID4 = "12345678-1234-4123-8123-123456789abc"
_PROFILE = SyntheticEG2Profile(
    profile_id="vip07-query-video-synthetic-v1",
    model_identity="vip07-query-video-model-synthetic-v1",
    processor_identity="vip07-query-video-processor-synthetic-v1",
    encoder_contract_id="vip07-query-video-encoder-contract-v1",
    preprocessing_id="vip07-query-video-preprocessing-v1",
    dimension=768,
    normalization_tolerance=1e-6,
    runtime_identity="vip07-query-video-runtime-v1",
)


def _make_runtime(*, text_encoder=None):
    return resolve_synthetic_eg2_runtime(
        profile=_PROFILE,
        text_encoder=text_encoder or (lambda texts: [[1.0, 0.0] for _ in texts]),
        video_encoder=lambda windows: [[1.0, 0.0] for _ in windows],
    )


def _video_reference_context(*, enabled: bool = True):
    from pathlib import Path

    from vip_fvs.query_modality import QueryModality
    from vip_fvs.reference_admission import (
        ServerReferenceRegistry,
        TrustedServerStartupContext,
    )
    from vip_fvs.video_serving import VideoReferenceServingContext

    runtime = _make_runtime()
    spec = None
    startup = TrustedServerStartupContext(
        operational_domain="SYNTHETIC_ONLY",
        expected_registry_snapshot_sha256=_VALID_SHA256,
        expected_runtime_implementation_id=_PROFILE.profile_id,
        expected_profile_fingerprint=_PROFILE.profile_fingerprint,
        expected_space_id=_VALID_SHA256,
        expected_generation_id=_VALID_SHA256,
        expected_video_revision_id=_VALID_UUID4,
        allow_video_reference=enabled,
        video_build_spec=spec,
    )
    registry = ServerReferenceRegistry(allowed_roots={}, entries={})
    return VideoReferenceServingContext(
        registry=registry,
        runtime=runtime,
        startup_context=startup,
        video_build_spec=spec,
        index_root=Path("/tmp/vip-video-reference-test-index"),
        expected_admission_receipt_sha256=_VALID_SHA256,
    )


@pytest.mark.parametrize("top_k", [True, False, 0, 101, 1.5, "10"])
def test_video_reference_rejects_invalid_top_k_before_any_io(top_k):
    from vip_fvs.video_serving import search_by_video_reference

    context = _video_reference_context()
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        search_by_video_reference(context, "registered-video-reference", top_k=top_k)


def test_video_reference_refuses_disabled_modality_before_lookup_or_encoder():
    from vip_fvs.video_serving import search_by_video_reference

    context = _video_reference_context(enabled=False)
    with pytest.raises(ValueError, match="VIDEO_REFERENCE_DISABLED"):
        search_by_video_reference(context, "registered-video-reference")


def test_video_reference_refuses_unknown_reference_before_media_work():
    from vip_fvs.video_serving import search_by_video_reference

    context = _video_reference_context()
    with pytest.raises(ValueError, match="REFERENCE_NOT_REGISTERED"):
        search_by_video_reference(context, "unknown-video-reference")


def test_video_reference_public_projection_hides_trust_commitments(tmp_path):
    import importlib.util

    from vip_fvs.video_serving import search_by_video_reference

    repo_root = Path(__file__).resolve().parents[3]
    integration_path = repo_root / "tests/vip_fvs/integration/test_video_reference_retrieval.py"
    spec = importlib.util.spec_from_file_location("p3_reference_projection_fixture", integration_path)
    fixture_module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(fixture_module)

    fixture = fixture_module._make_reference_fixture(tmp_path)
    result = search_by_video_reference(
        fixture_module._make_service_context(fixture), "p3-video-reference-9", top_k=10
    )

    rendered = repr(result)
    assert fixture["registry_commitment"] not in rendered
    assert fixture["admission_digest"] not in rendered
    assert str(tmp_path) not in rendered
    assert result["query_media_sha256"] == fixture["registry"].entries[
        "p3-video-reference-9"
    ].expected_sha256
    assert result["query_provenance"]["processor_receipt"]["evidence_scope"] == "preflight"


def test_video_reference_query_provenance_keeps_query_coordinates_and_digest_domains_separate(tmp_path):
    import importlib.util

    from vip_fvs.video_serving import search_by_video_reference

    repo_root = Path(__file__).resolve().parents[3]
    integration_path = repo_root / "tests/vip_fvs/integration/test_video_reference_retrieval.py"
    spec = importlib.util.spec_from_file_location("p3_reference_provenance_fixture", integration_path)
    fixture_module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(fixture_module)
    fixture = fixture_module._make_reference_fixture(tmp_path)
    context = fixture_module._make_service_context(fixture)
    result = search_by_video_reference(context, "p3-video-reference-9")
    entry = fixture["registry"].entries["p3-video-reference-9"]
    ordered_reference_media_sha256 = hashlib.sha256(
        "".join(frame.expected_sha256 for frame in entry.frames).encode("ascii")
    ).hexdigest()

    provenance = result["query_provenance"]
    assert provenance["query_media_sha256"] == entry.expected_sha256
    assert provenance["ordered_reference_media_sha256"] == ordered_reference_media_sha256
    assert provenance["ordered_reference_media_sha256"] != entry.expected_sha256
    assert provenance["query_stream_index"] == entry.stream_index
    assert provenance["query_timebase_num"] == entry.timebase.num
    assert provenance["query_timebase_den"] == entry.timebase.den
    assert provenance["query_start_pts"] == entry.start_pts
    assert provenance["query_end_pts_exclusive"] == entry.end_pts_exclusive
    assert "reference_id" not in result
    assert provenance["reference_id"] == "p3-video-reference-9"


def test_video_reference_symlink_index_root_refuses_before_snapshot_or_encoding(tmp_path, monkeypatch):
    import importlib.util
    import persistent_local_index.video_persistence as video_persistence

    from vip_fvs.video_serving import search_by_video_reference

    repo_root = Path(__file__).resolve().parents[3]
    integration_path = repo_root / "tests/vip_fvs/integration/test_video_reference_retrieval.py"
    spec = importlib.util.spec_from_file_location("p3_reference_root_fixture", integration_path)
    fixture_module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(fixture_module)
    fixture = fixture_module._make_reference_fixture(tmp_path)
    context = fixture_module._make_service_context(fixture)
    real_root = Path(context.index_root)
    symlink_root = tmp_path / "index-root-link"
    symlink_root.symlink_to(real_root, target_is_directory=True)
    object.__setattr__(context, "index_root", symlink_root)
    snapshot_calls = []
    monkeypatch.setattr(
        video_persistence,
        "read_admitted_video_revision",
        lambda *args, **kwargs: snapshot_calls.append((args, kwargs)),
    )

    with pytest.raises(ValueError, match="INDEX_ROOT_SYMLINK_REFUSED"):
        search_by_video_reference(context, "p3-video-reference-9")
    assert snapshot_calls == []


def test_video_reference_rejects_preflight_receipt_window_fingerprint_mismatch_before_scoring(
    tmp_path, monkeypatch
):
    import importlib.util
    from dataclasses import replace

    import vip_fvs.reference_admission as reference_admission
    import vip_fvs.video_serving as video_serving
    import vip_fvs.video_retrieval as video_retrieval

    repo_root = Path(__file__).resolve().parents[3]
    integration_path = repo_root / "tests/vip_fvs/integration/test_video_reference_retrieval.py"
    spec = importlib.util.spec_from_file_location("p3_reference_receipt_fixture", integration_path)
    fixture_module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(fixture_module)
    fixture = fixture_module._make_reference_fixture(tmp_path)
    context = fixture_module._make_service_context(fixture)
    original = reference_admission.prepare_and_consume_reference_query

    def bad_receipt(*args, **kwargs):
        prepared = original(*args, **kwargs)
        return replace(prepared, processor_receipt=replace(
            prepared.processor_receipt, window_fingerprint="f" * 64
        ))

    monkeypatch.setattr(reference_admission, "prepare_and_consume_reference_query", bad_receipt)
    score_calls = []
    monkeypatch.setattr(
        video_retrieval, "_score_video_window_snapshot",
        lambda *args, **kwargs: score_calls.append((args, kwargs)),
    )
    with pytest.raises(ValueError, match="REFERENCE_ADMISSION_FAILED"):
        video_serving.search_by_video_reference(context, "p3-video-reference-9")
    assert score_calls == []


def test_w1_r01_shared_serving_imports_independently_of_cli():
    repo_root = Path(__file__).resolve().parents[3]
    repo_pythonpath = os.pathsep.join(
        str(path) for path in (repo_root / "src", repo_root / "experiments", repo_root / "scripts")
    )
    inherited_pythonpath = os.environ.get("PYTHONPATH")
    child_pythonpath = os.pathsep.join(
        value for value in (repo_pythonpath, inherited_pythonpath) if value
    )
    env = dict(os.environ, PYTHONPATH=child_pythonpath)
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys, vip_fvs.video_serving, vip_fvs.public_projection; "
                "assert 'vip_fvs.cli' not in sys.modules, 'vip_fvs.cli must not be imported'"
            ),
        ],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout


def test_w1_f01_cli_json_safe_value_uses_single_shared_implementation():
    import vip_fvs.cli as cli

    assert cli._json_safe_value is json_safe_value


def test_w1_r02_direct_shared_service_refuses_non_directory_index_root(tmp_path):
    file_root = tmp_path / "not_a_dir"
    file_root.write_text("file", encoding="utf-8")
    runtime = _make_runtime()

    with pytest.raises(ValueError, match="INDEX_ROOT_NOT_DIRECTORY"):
        search_admitted_video(
            index_root=file_root,
            generation_id=_VALID_SHA256,
            revision_id=_VALID_UUID4,
            admission_receipt_sha256=_VALID_SHA256,
            runtime=runtime,
            query="a dancer turns",
        )


def test_w1_r02_direct_shared_service_refuses_nul_byte_index_root():
    runtime = _make_runtime()

    with pytest.raises(ValueError, match="INDEX_ROOT_PATH_NUL_REFUSED"):
        search_admitted_video(
            index_root=Path("/tmp/bad\x00root"),
            generation_id=_VALID_SHA256,
            revision_id=_VALID_UUID4,
            admission_receipt_sha256=_VALID_SHA256,
            runtime=runtime,
            query="a dancer turns",
        )


def test_w1_r03_direct_shared_service_refuses_symlink_index_root(tmp_path):
    real_dir = tmp_path / "real_dir"
    real_dir.mkdir()
    symlink_root = tmp_path / "symlink_root"
    symlink_root.symlink_to(real_dir)
    runtime = _make_runtime()

    with pytest.raises(ValueError, match="INDEX_ROOT_SYMLINK_REFUSED"):
        search_admitted_video(
            index_root=symlink_root,
            generation_id=_VALID_SHA256,
            revision_id=_VALID_UUID4,
            admission_receipt_sha256=_VALID_SHA256,
            runtime=runtime,
            query="a dancer turns",
        )


def test_w1_r04_invalid_root_refused_before_ranking_or_embedding(monkeypatch, tmp_path):
    import vip_fvs.video_retrieval as video_retrieval

    file_root = tmp_path / "not_a_dir"
    file_root.write_text("file", encoding="utf-8")

    embed_calls = []
    runtime = _make_runtime(
        text_encoder=lambda texts: (
            embed_calls.append(tuple(texts))
            or (_ for _ in ()).throw(AssertionError("embedding must not run"))
        )
    )
    monkeypatch.setattr(
        video_retrieval,
        "rank_admitted_video_windows",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("ranking must not run")
        ),
    )

    with pytest.raises(ValueError, match="INDEX_ROOT_NOT_DIRECTORY"):
        search_admitted_video(
            index_root=file_root,
            generation_id=_VALID_SHA256,
            revision_id=_VALID_UUID4,
            admission_receipt_sha256=_VALID_SHA256,
            runtime=runtime,
            query="a dancer turns",
        )
    assert embed_calls == []


def test_w1_r05_shared_public_projection_preserves_refusal_behavior():
    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"source_time_policy_id": "relative\\private-policy.txt"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"unexpected_field": "ok"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"source_sha256": "not-a-sha256"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"authorization_ref": "real-authorization-1"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"schema_id": "unknown.schema.v1"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"evidence_scope": "unbounded"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"pts": "100"})

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        json_safe_value({"occurrence_id": None})

    assert json_safe_value({
        "occurrence_id": "occ-1",
        "source_sha256": _VALID_SHA256,
        "decoded_input_sha256": None,
        "pts": 1200,
        "authorization_ref": "synthetic-authorization-001",
        "schema_id": "vip07.video-policy.v1",
        "evidence_scope": "forward_bound",
    }) == {
        "occurrence_id": "occ-1",
        "source_sha256": _VALID_SHA256,
        "decoded_input_sha256": None,
        "pts": 1200,
        "authorization_ref": "synthetic-authorization-001",
        "schema_id": "vip07.video-policy.v1",
        "evidence_scope": "forward_bound",
    }


def test_real_eg2_video_admission_and_serving_separates_qualification_and_provisional(tmp_path):
    import numpy as np
    from persistent_local_index.video_persistence import (
        AdmissionDecision as VideoAdmissionDecision,
        AdmissionTrustExpectation,
        VideoBuildSpec,
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        publish_real_eg2_video_admission,
        read_admitted_video_revision,
        record_provisional_real_eg2_qualification,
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
    from vip_fvs.local_semantic import RealEG2Profile, resolve_real_eg2_runtime
    from vip_fvs.representation_admission import (
        AdmissionDecision as RepAdmissionDecision,
        AdmissionDisposition,
    )

    video_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-video-contract-v1",
        preprocessing_id="vip07-real-eg2-video-140t-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256="3" * 64,
        representation_kind="VIDEO_WINDOW",
    )

    def _build_sealed_real_video(subdir: str):
        return _build_sealed_real_video_for_profile(subdir, video_profile)

    def _build_sealed_real_video_for_profile(subdir: str, target_profile):
        window = OrderedVideoWindow(
            source_sha256="e" * 64,
            stream_index=0,
            start_pts=0,
            end_pts_exclusive=10,
            timebase_num=1,
            timebase_den=30,
            construction_id=target_profile.window_construction_id,
            sampling_policy_id=target_profile.sampling_policy_id,
            sampling_policy_version=target_profile.sampling_policy_version,
            frames=(OrderedVideoFrame("f0", 1, "a" * 64, None),),
        )
        wf = ordered_video_window_fingerprint(window)
        tb = temporal_binding_sha256(
            window_fingerprint=wf,
            occurrence_id="occ-1",
            source_revision_id="rev-1",
            source_sha256="e" * 64,
            authorization_ref="synthetic-authorization-001",
            stream_index=0,
            start_pts=0,
            end_pts_exclusive=10,
            timebase_num=1,
            timebase_den=30,
        )
        spec = VideoBuildSpec(
            runtime_identity=target_profile.profile_fingerprint,
            space={
                "schema_id": "vip07.video-space.v1",
                "representation_kind": "VIDEO_WINDOW",
                "model_identity": target_profile.model_identity,
                "processor_identity": target_profile.processor_identity,
                "encoder_contract_id": target_profile.encoder_contract_id,
                "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
                "dimension": 768,
                "dtype": "<f4",
                "normalization_tolerance": 1e-6,
            },
            policy={
                "schema_id": "vip07.video-policy.v1",
                "window_construction_id": target_profile.window_construction_id,
                "sampling_policy_id": target_profile.sampling_policy_id,
                "sampling_policy_version": target_profile.sampling_policy_version,
                "preprocessing_id": target_profile.preprocessing_id,
                "stream_selection_policy_id": target_profile.stream_selection_policy_id,
                "source_time_policy_id": target_profile.source_time_policy_id,
            },
            declared_inventory=[
                {
                    "inventory_ordinal": 0,
                    "occurrence_id": "occ-1",
                    "source_revision_id": "rev-1",
                    "source_sha256": "e" * 64,
                    "authorization_ref": "synthetic-authorization-001",
                }
            ],
            expected_coverage=[
                {
                    "expected_ordinal": 0,
                    "window_fingerprint": wf,
                    "source_sha256": "e" * 64,
                    "stream_index": 0,
                    "start_pts": 0,
                    "end_pts_exclusive": 10,
                    "timebase_num": 1,
                    "timebase_den": 30,
                    "construction_id": video_profile.window_construction_id,
                    "sampling_policy_id": video_profile.sampling_policy_id,
                    "sampling_policy_version": video_profile.sampling_policy_version,
                    "occurrence_bindings": [
                        {
                            "occurrence_id": "occ-1",
                            "source_revision_id": "rev-1",
                            "authorization_ref": "synthetic-authorization-001",
                            "temporal_binding_sha256": tb,
                        }
                    ],
                }
            ],
            qualification_mode="REAL_EG2",
        )
        identity = build_video_identity(spec)
        root = tmp_path / subdir
        paths = video_revision_paths(root, identity.video_generation_id, identity.video_revision_id)
        vec = np.zeros((1, 768), dtype=np.float32)
        vec[0, 0] = 1.0
        receipt_obj = ProcessorReceipt(
            window_fingerprint=wf,
            frame_ids=("f0",),
            decoded_input_sha256s=("a" * 64,),
            retained_frame_count=1,
            output_frame_ids=("f0",),
            evidence_scope="preflight",
            processor_tensor_sha256=None,
            model_consumed_tensor_sha256=None,
        )
        with open_video_revision(paths, identity, create=True) as store:
            append_video_window(
                store, window, receipt_obj, spec.expected_coverage[0]["occurrence_bindings"], vec[0]
            )
            begin_video_finalization(store)
        seal = resume_video_finalization(paths, identity)
        return root, paths, identity, seal

    # 1. Provisional qualification generation cannot enter ordinary serving
    prov_root, prov_paths, prov_id, prov_seal = _build_sealed_real_video("prov_vid")
    _, prov_digest = record_provisional_real_eg2_qualification(
        prov_paths, prov_seal, trusted_authorization_ref="p13-qual"
    )
    with pytest.raises(ValueError):
        read_admitted_video_revision(
            prov_paths,
            AdmissionTrustExpectation(
                prov_id.video_generation_id,
                prov_id.video_revision_id,
                prov_digest,
                expected_qualification_mode="REAL_EG2",
            ),
        )

    # 2. Explicit real-EG2 generation admission requires representation-bound RealEG2RepresentationEvidence (IC-01, IC-02)
    import hashlib
    import json
    from persistent_local_index.model_space import canonical_json
    from vip_fvs.representation_admission import RealEG2RepresentationEvidence

    real_root, real_paths, real_id, real_seal = _build_sealed_real_video("real_vid")
    point_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-point-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-point-contract-v1",
        preprocessing_id="vip07-real-eg2-image-224-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256="3" * 64,
        representation_kind="POINT",
    )
    inv_list = [
        {"path": "model.safetensors", "observed_sha256": "1" * 64},
        {"path": "processor_config.json", "observed_sha256": "2" * 64},
    ]
    inv_sha = hashlib.sha256(canonical_json(inv_list).encode("utf-8")).hexdigest()
    bound_video_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-video-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-video-contract-v1",
        preprocessing_id="vip07-real-eg2-video-140t-v1",
        prompt_name="Retrieval-query",
        artifact_inventory_sha256=inv_sha,
        representation_kind="VIDEO_WINDOW",
    )
    # Rebuild generation bound to bound_video_profile.profile_fingerprint
    real_root, real_paths, real_id, real_seal = _build_sealed_real_video_for_profile("real_vid_bound", bound_video_profile)
    qual_receipt = {
        "schema_id": "vip07.real-eg2-qualification-receipt.v1",
        "campaign_id": "camp-vid-adm-1",
        "disposition": "QUALIFIED_REAL_EG2",
        "qualification_mode": "REAL_EG2",
        "is_qualified_real_eg2": True,
        "is_test_double": False,
        "profile_fingerprint": point_profile.profile_fingerprint,
        "profiles": {
            "point_profile_fingerprint": point_profile.profile_fingerprint,
            "video_profile_fingerprint": bound_video_profile.profile_fingerprint,
        },
        "model_loads": 1,
        "model_loaded": True,
        "encoded_inputs": 6,
        "artifact_inventory": inv_list,
        "processor_observations": [{"modality": "video", "evidence_scope": "preflight"}],
        "persistence_evidence": {"point_generation_id": "g1", "video_generation_id": "g2"},
        "retrieval_evidence": {
            "point_hit_count": 1,
            "video_hit_count": 1,
            "incompatible_synthetic_read_refused": True,
            "incompatible_profile_read_refused": True,
        },
        "resource_snapshots": [{"elapsed_seconds": 1.0, "peak_rss_bytes": 100, "mps_allocated_bytes": 100, "mps_driver_bytes": 100, "temp_bytes": 100}],
        "input_ledger": [
            {"operation": "text", "status": "EXECUTED"},
            {"operation": "image", "status": "EXECUTED"},
            {"operation": "video", "status": "EXECUTED"},
        ],
    }
    qual_receipt_sha = hashlib.sha256(canonical_json(qual_receipt).encode("utf-8")).hexdigest()

    # Generic unbound enum decision or test-double evidence must refuse (IC-01)
    bad_ev = RealEG2RepresentationEvidence(
        profile=bound_video_profile,
        expected_profile_fingerprint=bound_video_profile.profile_fingerprint,
        expected_campaign_id="camp-vid-adm-1",
        expected_receipt_sha256=qual_receipt_sha,
        qualification_receipt=qual_receipt,
        is_test_double=True,
    )
    with pytest.raises(ValueError, match="REAL_EG2_REPRESENTATION_NOT_VERIFIED"):
        publish_real_eg2_video_admission(
            real_paths,
            real_seal,
            VideoAdmissionDecision(decision="ADMITTED", trusted_authorization_ref="auth-real-1"),
            AdmissionTrustExpectation(
                real_id.video_generation_id,
                real_id.video_revision_id,
                "0" * 64,
                expected_qualification_mode="REAL_EG2",
            ),
            representation_evidence=bad_ev,
            expected_profile_fingerprint=bound_video_profile.profile_fingerprint,
        )

    # Wrong representation (POINT evidence for VIDEO_WINDOW generation) must refuse (IC-02)
    wrong_rep_ev = RealEG2RepresentationEvidence(
        profile=point_profile,
        expected_profile_fingerprint=point_profile.profile_fingerprint,
        expected_campaign_id="camp-vid-adm-1",
        expected_receipt_sha256=qual_receipt_sha,
        qualification_receipt=qual_receipt,
        is_test_double=False,
    )
    with pytest.raises(ValueError, match="REAL_EG2_VIDEO_WINDOW_PROFILE_REQUIRED"):
        publish_real_eg2_video_admission(
            real_paths,
            real_seal,
            VideoAdmissionDecision(decision="ADMITTED", trusted_authorization_ref="auth-real-1"),
            AdmissionTrustExpectation(
                real_id.video_generation_id,
                real_id.video_revision_id,
                None,
                expected_qualification_mode="REAL_EG2",
            ),
            representation_evidence=wrong_rep_ev,
            expected_profile_fingerprint=bound_video_profile.profile_fingerprint,
        )

    good_ev = RealEG2RepresentationEvidence(
        profile=bound_video_profile,
        expected_profile_fingerprint=bound_video_profile.profile_fingerprint,
        expected_campaign_id="camp-vid-adm-1",
        expected_receipt_sha256=qual_receipt_sha,
        qualification_receipt=qual_receipt,
        is_test_double=False,
    )
    receipt, digest = publish_real_eg2_video_admission(
        real_paths,
        real_seal,
        VideoAdmissionDecision(decision="ADMITTED", trusted_authorization_ref="auth-real-1"),
        AdmissionTrustExpectation(
            real_id.video_generation_id,
            real_id.video_revision_id,
            None,
            expected_qualification_mode="REAL_EG2",
        ),
        representation_evidence=good_ev,
        expected_profile_fingerprint=bound_video_profile.profile_fingerprint,
    )
    assert receipt["decision"] == "ADMITTED"
    assert receipt["qualification_mode"] == "REAL_EG2"
    assert receipt["qualification_receipt_sha256"] == qual_receipt_sha

    # PA-F02 / IC-03: admission receipt with mismatched valid 64-hex profile_fingerprint must refuse
    from persistent_local_index.video_persistence import _admission_receipt_sha256
    mismatch_root, mismatch_paths, mismatch_id, mismatch_seal = _build_sealed_real_video_for_profile("mismatch_vid", bound_video_profile)
    _, mismatch_digest = publish_real_eg2_video_admission(
        mismatch_paths,
        mismatch_seal,
        VideoAdmissionDecision(decision="ADMITTED", trusted_authorization_ref="auth-real-1"),
        AdmissionTrustExpectation(
            mismatch_id.video_generation_id,
            mismatch_id.video_revision_id,
            None,
            expected_qualification_mode="REAL_EG2",
        ),
        representation_evidence=good_ev,
        expected_profile_fingerprint=bound_video_profile.profile_fingerprint,
    )
    tampered_adm = json.loads(mismatch_paths.admission_receipt.read_text(encoding="utf-8"))
    tampered_adm["profile_fingerprint"] = "f" * 64
    mismatch_paths.admission_receipt.write_text(json.dumps(tampered_adm, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    tampered_digest = _admission_receipt_sha256(tampered_adm)
    with pytest.raises(ValueError, match="VIDEO_REAL_EG2_PROFILE_FINGERPRINT_MISMATCH"):
        read_admitted_video_revision(
            mismatch_paths,
            AdmissionTrustExpectation(
                mismatch_id.video_generation_id,
                mismatch_id.video_revision_id,
                tampered_digest,
                expected_qualification_mode="REAL_EG2",
            ),
        )
    video_profile = bound_video_profile

    # 3. Test-double CheckedRealEG2Runtime is refused by default normal serving (PA-15)
    def _q_vec(texts):
        arr = np.zeros((len(list(texts)), 768), dtype=np.float32)
        arr[:, 0] = 1.0
        return arr

    rt_double = resolve_real_eg2_runtime(
        profile=video_profile,
        text_encoder=_q_vec,
        video_encoder=lambda w: (_ for _ in ()).throw(AssertionError("unexpected")),
        is_test_double=True,
    )
    with pytest.raises(ValueError, match="REAL_EG2_CONTROLLED_RUNTIME_REQUIRED"):
        search_admitted_video(
            index_root=real_root,
            generation_id=real_id.video_generation_id,
            revision_id=real_id.video_revision_id,
            admission_receipt_sha256=digest,
            runtime=rt_double,
            query="a dancer turns",
        )

    # 4. Explicit model-free control-flow check exercises REAL_EG2 retrieval mechanics
    res = search_admitted_video(
        index_root=real_root,
        generation_id=real_id.video_generation_id,
        revision_id=real_id.video_revision_id,
        admission_receipt_sha256=digest,
        runtime=rt_double,
        query="a dancer turns",
        _allow_test_double_control_flow=True,
    )
    assert res["status"] == "OK"
    assert len(res["hits"]) == 1
    assert res["hits"][0]["profile_fingerprint"] == video_profile.profile_fingerprint

    # 5. Synthetic runtime cannot read REAL_EG2 generation
    with pytest.raises(ValueError):
        search_admitted_video(
            index_root=real_root,
            generation_id=real_id.video_generation_id,
            revision_id=real_id.video_revision_id,
            admission_receipt_sha256=digest,
            runtime=_make_runtime(),
            query="a dancer turns",
        )


def test_personal_local_playback_link_preserves_native_temporal_coordinates():
    from vip_fvs.video_serving import build_personal_local_playback_link

    hit = {
        "representation_kind": "VIDEO_WINDOW", "source_sha256": "a" * 64,
        "stream_index": 2, "start_pts": 90000, "end_pts_exclusive": 99000,
        "timebase_num": 1, "timebase_den": 90000,
        "occurrence_bindings": [{"occurrence_id": "occ-1", "source_revision_id": "rev-1",
                                 "source_sha256": "a" * 64}],
    }
    link = build_personal_local_playback_link(hit)
    assert link["source_revision_id"] == "rev-1"
    assert (link["stream_index"], link["start_pts"], link["end_pts_exclusive"],
            link["timebase_num"], link["timebase_den"]) == (2, 90000, 99000, 1, 90000)
    assert link["seek_available"] is False
    assert link["player_seek_start_seconds"] is None

    mapping = {
        "source_identity": "occ-1", "source_revision_id": "rev-1", "source_sha256": "a" * 64,
        "stream_index": 2, "start_pts": 90000, "end_pts_exclusive": 99000,
        "timebase_num": 1, "timebase_den": 90000,
        "player_seek_start_seconds": 4.0, "player_seek_end_seconds": 4.1,
    }
    mapped = build_personal_local_playback_link(hit, player_mapping=mapping)
    assert mapped["seek_available"] is True
    assert mapped["player_seek_start_seconds"] == 4.0
    assert mapped["start_pts"] == 90000
    changed = {**mapping, "source_revision_id": "different-revision"}
    assert build_personal_local_playback_link(hit, player_mapping=changed)["seek_available"] is False


def test_personal_local_projection_preserves_digest_source_revision_without_changing_strict():
    from persistent_local_index.video_persistence import VideoWindowOccurrence
    from vip_fvs.video_retrieval import VideoWindowSearchHit, VideoWindowSearchResult
    from vip_fvs.video_serving import (
        build_personal_local_playback_link,
        project_personal_local_video_window_search_result,
        project_video_window_search_result,
    )

    source_revision_id = "sha256:" + "c" * 64
    binding = VideoWindowOccurrence(
        occurrence_id="occ-1", source_revision_id=source_revision_id,
        authorization_ref="private-local-auth-ref",
        temporal_binding_sha256="d" * 64,
    )
    hit = VideoWindowSearchHit(
        rank=1, score=0.9, generation_id="generation-1", revision_id="revision-1",
        video_space_id="space-1", profile_fingerprint="f" * 64, vector_row_id=0,
        expected_ordinal=0, window_fingerprint="a" * 64, source_sha256="b" * 64,
        stream_index=2, start_pts=90000, end_pts_exclusive=99000,
        timebase_num=1, timebase_den=90000, occurrence_bindings=(binding,), frames=(),
        policy={}, processor_receipt={},
    )
    result = VideoWindowSearchResult(
        query="find source moment", generation_id="generation-1", revision_id="revision-1",
        video_space_id="space-1", profile_fingerprint="f" * 64, hits=(hit,),
    )

    personal = project_personal_local_video_window_search_result(result)
    projected_hit = personal["hits"][0]
    assert projected_hit["occurrence_bindings"][0]["source_revision_id"] == source_revision_id
    assert "authorization_ref" not in projected_hit["occurrence_bindings"][0]
    playback = build_personal_local_playback_link(projected_hit)
    assert playback["source_revision_id"] == source_revision_id
    assert (playback["stream_index"], playback["start_pts"], playback["end_pts_exclusive"],
            playback["timebase_num"], playback["timebase_den"]) == (2, 90000, 99000, 1, 90000)
    assert playback["seek_available"] is False

    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        project_video_window_search_result(result)

    from dataclasses import replace
    for unsafe_revision in (
        "sha256:" + "C" * 64,
        "sha256:" + "c" * 63,
        "https://example.test/revision",
        "../revision",
        "revision\nforged",
    ):
        unsafe_hit = replace(hit, occurrence_bindings=(replace(binding, source_revision_id=unsafe_revision),))
        unsafe_result = replace(result, hits=(unsafe_hit,))
        with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
            project_personal_local_video_window_search_result(unsafe_result)
