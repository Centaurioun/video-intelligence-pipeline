"""Model-free integration tests for the complete P1.3 qualification campaign (C-R01..C-R12)."""
from __future__ import annotations

import hashlib
import io
import json
import sys
import numpy as np
from PIL import Image
import pytest

from vip_fvs.eg2_model_loader import (
    EG2_REQUIRED_ARTIFACTS,
    load_controlled_local_eg2_runtime,
)
from vip_fvs.eg2_qualification import run_bounded_eg2_qualification
from vip_fvs.eg2_runtime import (
    EG2ResourceLimits,
    EG2ResourceSnapshot,
    OrderedVideoFrame,
    OrderedVideoWindow,
)
from vip_fvs.representation_admission import (
    AdmissionDisposition,
    RealEG2RepresentationEvidence,
    decide_real_eg2_representation_admission,
)


def _fake_st_factory():
    recorded_calls = []

    class _FakeProcessor:
        def __call__(self, *, images=None, videos=None, text=None, do_sample_frames=None, add_timestamps=None, return_tensors=None, **kwargs):
            recorded_calls.append(("processor", bool(videos), do_sample_frames, add_timestamps, dict(kwargs)))
            if videos is not None:
                return {
                    "input_ids": np.zeros((1, 144), dtype=np.int64),
                    "num_frames_per_video": [len(videos[0])],
                }
            return {"input_ids": np.zeros((len(images or []), 260), dtype=np.int64)}

    class _FakeTransformerModule:
        def __init__(self):
            self.processor = _FakeProcessor()

    class _FakeSentenceTransformer:
        def __init__(self, model_root, *, device, local_files_only, model_kwargs):
            recorded_calls.append(("init", str(model_root), device, local_files_only, dict(model_kwargs)))
            self._mod = _FakeTransformerModule()

        def __getitem__(self, idx):
            assert idx == 0
            return self._mod

        def encode_query(self, queries, **kwargs):
            recorded_calls.append(("encode_query", list(queries), dict(kwargs)))
            vec = np.zeros((len(queries), 768), dtype=np.float32)
            vec[:, 0] = 1.0
            return vec

        def encode(self, inputs, **kwargs):
            recorded_calls.append(("encode", inputs, dict(kwargs)))
            vec = np.zeros((len(inputs), 768), dtype=np.float32)
            vec[:, 0] = 1.0
            return vec

    return _FakeSentenceTransformer, recorded_calls


def test_direct_modality_preflight_binds_sys_for_runtime_identity_checks():
    import vip_fvs.eg2_qualification as qual_mod

    assert qual_mod._run_direct_modality_attempt.__globals__["sys"] is sys


def test_r221_execution_logs_are_binding_digest_scoped(tmp_path):
    from vip_fvs.eg2_qualification import _r221_execution_log_paths

    first = _r221_execution_log_paths(tmp_path, "a" * 64)
    second = _r221_execution_log_paths(tmp_path, "b" * 64)
    assert first == (tmp_path / f"attempt-007-{'a' * 64}.stdout.log",
                     tmp_path / f"attempt-007-{'a' * 64}.stderr.log")
    assert first[0] != second[0]
    assert first[1] != second[1]


def test_direct_modality_subprocess_propagates_mode_and_fails_closed(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    binding = tmp_path / "binding.json"
    binding.write_text("{}", encoding="utf-8")
    release = tmp_path / "release.json"
    release.write_text(json.dumps({
        "schema_id": "vip07.r221-execution-release.v1",
        "execution_mode": "actual-qualification",
        "binding_sha256": "0" * 64,
        "candidate_commit": "0" * 40,
        "candidate_tree": "0" * 40,
        "command": [],
        "expected_binding_values": {},
    }), encoding="utf-8")
    release.chmod(0o444)
    env = os.environ.copy()
    env.update({
        "PYTHONPATH": os.pathsep.join((str(Path.cwd() / "src"), str(Path.cwd() / "experiments"))),
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    result = subprocess.run([
        sys.executable, "-m", "vip_fvs.eg2_qualification",
        "--representation-version", "direct-modality-v2",
        "--model-root", str(tmp_path / "model"),
        "--work-root", str(tmp_path / "attempt-007"),
        "--campaign-id", "vip07-r223-eg2-shared-retrieval-007",
        "--timeout-seconds", "60",
        "--precall-binding", str(binding),
        "--expected-binding-sha256", "0" * 64,
        "--execution-release", str(release),
        "--execution-mode", "preflight-only",
    ], env=env, capture_output=True, text=True, check=False)
    assert result.returncode != 0
    assert "R221_EXECUTION_RELEASE_INVALID_OR_MODE_MISMATCH" in result.stderr
    assert not (tmp_path / "attempt-007").exists()


def test_model_entry_capture_serializes_scalar_and_nested_tensors_before_mutation():
    import torch
    from types import SimpleNamespace
    from vip_fvs.eg2_model_loader import _call_with_model_entry_capture

    class _Backbone:
        def forward(self, **kwargs):
            kwargs["pixel_values_videos"].add_(10)
            return kwargs

    class _Model:
        def __init__(self):
            self.backbone = _Backbone()

        def __getitem__(self, index):
            assert index == 0
            return SimpleNamespace(auto_model=self.backbone)

    payload = {
        "num_frames_per_video": torch.tensor([4], dtype=torch.int64),
        "scalar_metadata": torch.tensor(7, dtype=torch.int64),
        "nested": ({"one_dimensional": torch.tensor([1, 2], dtype=torch.int64)},),
        "pixel_values_videos": torch.arange(8, dtype=torch.float32).reshape(4, 2),
        "video_position_ids": torch.arange(16, dtype=torch.int64).reshape(4, 2, 2),
        "bf16": torch.arange(4, dtype=torch.bfloat16),
        "empty": torch.empty((0, 2), dtype=torch.float32),
        "noncontiguous": torch.arange(12, dtype=torch.float32).reshape(3, 4).T,
    }
    original_pixels = payload["pixel_values_videos"].clone()
    expected_hash = hashlib.sha256(
        original_pixels.reshape(-1).view(torch.uint8).numpy().tobytes()
    ).hexdigest()
    observations = []
    model = _Model()

    result = _call_with_model_entry_capture(
        model, lambda: model.backbone.forward(**payload), observations,
        video_context={
            "window_fingerprint": "a" * 64,
            "expected_frame_count": 4,
            "tensors": {key: payload[key].clone() for key in (
                "num_frames_per_video", "pixel_values_videos", "video_position_ids",
            )},
        },
    )

    assert result["pixel_values_videos"] is payload["pixel_values_videos"]
    assert torch.equal(payload["pixel_values_videos"], original_pixels + 10)
    assert len(observations) == 1
    summary = observations[0]["arguments"]["keyword"]
    assert summary["num_frames_per_video"]["shape"] == [1]
    assert summary["num_frames_per_video"]["row_sha256"] == [
        hashlib.sha256(torch.tensor(4, dtype=torch.int64).reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()
    ]
    assert summary["scalar_metadata"]["shape"] == []
    assert summary["scalar_metadata"]["row_sha256"] == []
    correspondence = observations[0]["video_correspondence"]
    assert correspondence["matched"] is True
    assert correspondence["window_fingerprint"] == "a" * 64
    assert correspondence["observed_frame_counts"] == [4]
    assert correspondence["tensors"]["pixel_values_videos"]["expected_row_sha256"] == \
        correspondence["tensors"]["pixel_values_videos"]["observed_row_sha256"]
    assert summary["pixel_values_videos"]["sha256"] == expected_hash
    assert summary["pixel_values_videos"]["row_sha256"] == [
        hashlib.sha256(row.contiguous().reshape(-1).view(torch.uint8).numpy().tobytes()).hexdigest()
        for row in original_pixels
    ]
    assert summary["bf16"]["dtype"] == "torch.bfloat16"
    assert summary["empty"]["shape"] == [0, 2]
    assert summary["noncontiguous"]["shape"] == [4, 3]


def test_video_entry_observer_rejects_reordered_pixel_rows():
    import torch
    from types import SimpleNamespace
    from vip_fvs.eg2_model_loader import _call_with_model_entry_capture

    class Backbone:
        def forward(self, **kwargs):
            return kwargs

    class Model:
        def __init__(self):
            self.backbone = Backbone()

        def __getitem__(self, _index):
            return SimpleNamespace(auto_model=self.backbone)

    model = Model()
    args = {
        "num_frames_per_video": torch.tensor([2]),
        "pixel_values_videos": torch.tensor([[1.0], [2.0]]),
        "video_position_ids": torch.tensor([[[0]], [[1]]]),
    }
    expected = {key: value.clone() for key, value in args.items()}
    expected["pixel_values_videos"] = expected["pixel_values_videos"].flip(0)
    observations = []
    with pytest.raises(ValueError, match="EG2_VIDEO_ENTRY_ORDER_OR_VALUE_MISMATCH:pixel_values_videos"):
        _call_with_model_entry_capture(
            model, lambda: model.backbone.forward(**args), observations,
            video_context={"window_fingerprint": "b" * 64, "expected_frame_count": 2,
                           "tensors": expected},
        )
    assert observations[0]["video_correspondence"]["matched"] is False
    assert observations[0]["arguments"]["keyword"]["pixel_values_videos"]["row_sha256"]


def test_video_processor_expected_tensors_are_cloned_before_model_processing():
    import torch
    from types import SimpleNamespace
    from vip_fvs.eg2_model_loader import (
        _call_with_model_entry_capture,
        _snapshot_expected_video_tensors,
    )

    class Backbone:
        def forward(self, **kwargs):
            return kwargs

    class Model:
        def __init__(self):
            self.backbone = Backbone()

        def __getitem__(self, _index):
            return SimpleNamespace(auto_model=self.backbone)

    processor_output = {
        "num_frames_per_video": torch.tensor([2]),
        "pixel_values_videos": torch.tensor([[1.0], [2.0]]),
        "video_position_ids": torch.tensor([[[0]], [[1]]]),
    }
    snapshot = _snapshot_expected_video_tensors(processor_output, torch)
    processor_output["pixel_values_videos"].add_(5)
    assert torch.equal(snapshot["pixel_values_videos"], torch.tensor([[1.0], [2.0]]))

    observations = []
    model = Model()
    with pytest.raises(ValueError, match="EG2_VIDEO_ENTRY_ORDER_OR_VALUE_MISMATCH:pixel_values_videos"):
        _call_with_model_entry_capture(
            model,
            lambda: (
                processor_output["pixel_values_videos"].add_(5),
                model.backbone.forward(**processor_output),
            )[1],
            observations,
            video_context={"window_fingerprint": "c" * 64, "expected_frame_count": 2,
                           "tensors": snapshot},
        )
    assert observations[0]["video_correspondence"]["matched"] is False
def test_complete_model_free_campaign_with_fake_sentence_transformer(tmp_path):
    # C-R09: loader enumerates pooling and normalize module configs too (12 artifacts)
    rel_paths = {p for p, _ in EG2_REQUIRED_ARTIFACTS}
    assert "1_Pooling/config.json" in rel_paths
    assert "2_Normalize/config.json" in rel_paths

    fake_st_cls, calls = _fake_st_factory()
    proc_obs = []

    class _FakeTorch:
        bfloat16 = "bfloat16"

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    buf = io.BytesIO()
    Image.new("RGB", (224, 224), color=(128, 64, 32)).save(buf, format="PNG")
    img_bytes = buf.getvalue()
    img_sha = hashlib.sha256(img_bytes).hexdigest()
    frame = OrderedVideoFrame("f0", 10, img_sha, object())
    window = OrderedVideoWindow(
        source_sha256=img_sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=20,
        timebase_num=1,
        timebase_den=30,
        construction_id="real-eg2-window-v1",
        sampling_policy_id="real-eg2-sampling-v1",
        sampling_policy_version=1,
        frames=(frame,),
    )

    inventory = [
        {
            "path": p,
            "expected_sha256": exp,
            "observed_sha256": exp or ("1" * 64),
            "matched_prior_commitment": exp is not None,
            "upstream_authenticity_established": False,
        }
        for p, exp in EG2_REQUIRED_ARTIFACTS
    ]
    inv_sha = hashlib.sha256(
        json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    work_root = tmp_path / "fresh_qual_run"
    receipt = run_bounded_eg2_qualification(
        campaign_id="camp-c-r01",
        work_root=work_root,
        artifact_verifier=lambda: inventory,
        loader=lambda: load_controlled_local_eg2_runtime(
            model_root=tmp_path,
            model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
            weights_sha256="1" * 64,
            processor_digest="2" * 64,
            processor_observations_out=proc_obs,
            artifact_inventory_sha256=inv_sha,
            _sentence_transformer_cls=fake_st_cls,
            _torch_module=_FakeTorch,
            _offline_override_for_test=True,
        ),
        queries=("arabesque", "pirouette"),
        images=(img_bytes,),
        windows=(window,),
        processor_observer=lambda: proc_obs,
        resource_sampler=lambda: EG2ResourceSnapshot(
            elapsed_seconds=0.5,
            peak_rss_bytes=1024,
            mps_allocated_bytes=1024,
            mps_driver_bytes=2048,
            temp_bytes=512,
        ),
        limits=EG2ResourceLimits(),
        allow_nonqualifying_test_double=True,
    )

    # C-R01: all 6 encoder invocations (2 text + 1 image + 1 video + 1 point retrieval + 1 video retrieval) counted
    assert receipt["encoded_inputs"] == 6
    # C-R02: model.encode for video received approved processing_kwargs
    video_encode_calls = [c for c in calls if c[0] == "encode" and isinstance(c[1][0], dict) and "video" in c[1][0]]
    assert len(video_encode_calls) == 1
    assert video_encode_calls[0][2]["processing_kwargs"] == {
        "video": {
            "do_sample_frames": False,
            "max_frames": 1,
            "max_soft_tokens": 140,
            "add_timestamps": False,
        }
    }
    assert video_encode_calls[0][2]["normalize_embeddings"] is False
    assert video_encode_calls[0][2]["show_progress_bar"] is False

    # C-R03 & C-R04: measured num_frames_per_video recorded as preflight
    assert any(obs.get("measured_num_frames_per_video") == 1 and obs.get("evidence_scope") == "preflight" for obs in receipt["processor_observations"])

    # C-R05: model-free campaign succeeds mechanically but is labeled nonqualifying & refused by admission
    assert receipt["disposition"] == "MODEL_FREE_CAMPAIGN_VALIDATED"
    assert receipt["is_qualified_real_eg2"] is False
    assert receipt["is_test_double"] is True
    assert "required_v2_negative_probe_set_complete" not in receipt["qualification_predicates"]["predicates"]

    # C-R06 & C-R07 & C-R08: non-zero actual candidate counts and specific refusals verified
    assert receipt["retrieval_evidence"]["point_hit_count"] == 1
    assert receipt["retrieval_evidence"]["video_hit_count"] == 1
    assert set(receipt["operation_embedding_evidence"]) == {"initial_text", "image", "video"}
    assert receipt["retrieval_evidence"]["incompatible_synthetic_read_refused"] is True
    assert receipt["retrieval_evidence"]["incompatible_profile_read_refused"] is True

    # C-R11: resource enforcement limitations accurately represented
    assert receipt["resource_enforcement"]["mps_memory"] == "sampled_pre_post_operation_not_continuous_os_interrupt"

    # Admission must refuse MODEL_FREE_CAMPAIGN_VALIDATED
    adm = decide_real_eg2_representation_admission(
        RealEG2RepresentationEvidence(
            profile=None,
            expected_profile_fingerprint=receipt["profile_fingerprint"],
            expected_campaign_id="camp-c-r01",
            expected_receipt_sha256="0" * 64,
            qualification_receipt=receipt,
            is_test_double=True,
        )
    )
    assert adm.disposition == AdmissionDisposition.INCOMPATIBLE


def test_direct_modality_v2_full_path_is_model_free_and_nonqualifying(tmp_path, monkeypatch):
    """Exercise historical downstream model-free characterization after real retirement refusal."""
    from dataclasses import replace
    from vip_fvs.eg2_candidate_identity import EG2CandidatePrecallBinding
    from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
    from vip_fvs.eg2_runtime import ProcessorReceipt, VideoEmbeddingBatch, ordered_video_window_fingerprint
    from vip_fvs.local_semantic import DirectModalityEG2Identity, resolve_real_eg2_runtime
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.eg2_model_loader import _build_real_eg2_profiles
    from vip_fvs.video_retrieval import rank_provisional_real_eg2_video_windows
    from persistent_local_index.video_persistence import AdmissionTrustExpectation, video_revision_paths

    record = __import__("tests.vip_fvs.unit.test_eg2_candidate_identity", fromlist=["_record"])._record()
    identity = DirectModalityEG2Identity(
        record["point_profile_id"], 2, record["model_revision"], record["model_inventory_sha256"],
        record["weights_sha256"], "EmbeddingGemma2Processor", record["processor_digest"],
        record["tokenizer_inventory_sha256"], record["effective_modality_config_sha256"],
        record["runtime_lock_sha256"], record["runtime_identity"], record["package_set_sha256"],
        record["lexical_interpreter_sha256"], "vip07-real-eg2-point-direct-modality-contract-v2",
        "d" * 64, "Retrieval-query", "search result", "task: search result | query: ",
        "vip07-eg2-direct-modality-route-v2", "vip07-real-eg2-point-direct-modality-preprocessing-v2", "POINT",
    )
    point_profile, video_profile = _build_direct_modality_eg2_profiles(identity)
    historical_identity = DirectModalityEG2Identity(
        "vip07-real-eg2-point-direct-modality-v2", 2,
        "f9972ac22e696a105c482202646979e33e4b5a1e",
        "2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50",
        "197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
        "EmbeddingGemma2Processor", "168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
        "6a3339cb670785c1c3107342f9d82bc56895a4efe27bab7c87732b7bbf4eb753",
        "67e097ea8b5057adf58d6e7b639d9ae81c6a0839df89cd31901c8b72509fc5f2",
        "f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b",
        "eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b",
        "84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b",
        "747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01",
        "vip07-real-eg2-point-direct-modality-contract-v2",
        "2f6f7be6243199f95d55f22181fa25cdcd58d4d4d060342e2f9241666a6c82b3",
        "Retrieval-query", "search result", "task: search result | query: ",
        "vip07-eg2-direct-modality-route-v2",
        "vip07-real-eg2-point-direct-modality-preprocessing-v2", "POINT",
    )
    _, historical_video_profile = _build_direct_modality_eg2_profiles(historical_identity)
    historical_point_profile, _ = _build_direct_modality_eg2_profiles(historical_identity)
    assert historical_point_profile.profile_fingerprint == "92e14dca9cf186049b29ba1964bcd01a5c754720ac550102c4b61aa7eedd2754"
    assert historical_video_profile.profile_fingerprint == "b2f9f5baa81332b4ced3e859b863496dae1740933e52448ed9f58a5f5832c51f"
    _, historical_p13_video_profile = _build_real_eg2_profiles(
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79",
        processor_digest="168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c",
        artifact_inventory_sha256="2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50",
    )
    make_vectors = lambda count: np.tile(np.eye(1, 768, 0, dtype=np.float32), (count, 1))
    point_runtime = resolve_real_eg2_runtime(
        profile=point_profile, text_encoder=lambda texts: make_vectors(len(texts)),
        video_encoder=lambda windows: None, image_encoder=lambda images: make_vectors(len(images)),
    )
    def encode_video(windows):
        rows = make_vectors(len(windows))
        receipts = tuple(ProcessorReceipt(
            window_fingerprint=ordered_video_window_fingerprint(window),
            frame_ids=tuple(frame.frame_id for frame in window.frames),
            decoded_input_sha256s=tuple(frame.decoded_input_sha256 for frame in window.frames),
            retained_frame_count=len(window.frames), output_frame_ids=tuple(frame.frame_id for frame in window.frames),
            evidence_scope="preflight", processor_tensor_sha256=None, model_consumed_tensor_sha256=None,
        ) for window in windows)
        return VideoEmbeddingBatch(rows, receipts)
    video_runtime = resolve_real_eg2_runtime(
        profile=video_profile, text_encoder=lambda texts: make_vectors(len(texts)), video_encoder=encode_video,
    )
    image = Image.new("RGB", (8, 8), color=(12, 34, 56))
    image_out = io.BytesIO(); image.save(image_out, format="PNG"); image_bytes = image_out.getvalue()
    frame_sha = hashlib.sha256(image_bytes).hexdigest()
    window = OrderedVideoWindow(
        source_sha256=frame_sha, stream_index=0, start_pts=0, end_pts_exclusive=1,
        timebase_num=1, timebase_den=1, construction_id=video_profile.window_construction_id,
        sampling_policy_id=video_profile.sampling_policy_id, sampling_policy_version=video_profile.sampling_policy_version,
        frames=(OrderedVideoFrame("synthetic-frame", 0, frame_sha, image),),
    )
    revision = record["video_revision_id"]
    prepared = prepare_direct_modality_index_identities(
        point_profile=point_profile, video_profile=video_profile, window=window, video_revision_id=revision,
    )
    point_spec, _, video_ident = prepared
    record.update({
        "point_profile_fingerprint": point_profile.profile_fingerprint,
        "video_profile_fingerprint": video_profile.profile_fingerprint,
        "point_space_id": point_spec.space_id, "point_generation_id": point_spec.generation_id,
        "video_space_id": video_ident.video_space_id, "video_generation_id": video_ident.video_generation_id,
        "video_revision_id": video_ident.video_revision_id,
        "expected_coverage_sha256": video_ident.expected_coverage_sha256,
    })
    binding = EG2CandidatePrecallBinding.from_mapping(record)
    expected_values = dict(record)
    proc_obs = [{"modality": "video", "window_fingerprint": ordered_video_window_fingerprint(window),
                 "input_frames": 1, "measured_num_frames_per_video": 1}]
    tensor_rows = {name: {"shape": [1] if name == "num_frames_per_video" else [1, 1],
                          "expected_row_sha256": ["a" * 64], "observed_row_sha256": ["a" * 64]}
                   for name in ("num_frames_per_video", "pixel_values_videos", "video_position_ids")}
    entry_obs = [{"scope": "model_entry_arguments", "video_correspondence": {
        "window_fingerprint": ordered_video_window_fingerprint(window), "expected_frame_count": 1,
        "observed_frame_counts": [1], "matched": True, "tensors": tensor_rows,
    }}]
    from vip_fvs.eg2_candidate_identity import validate_trusted_precall_binding as production_validator
    from vip_fvs import eg2_candidate_identity as candidate_identity
    import vip_fvs.eg2_model_loader as model_loader

    work_root = tmp_path / "v2-run"
    load_invocations = []
    loader_tripwires = []

    def fixed_model_free_loader():
        load_invocations.append("test-local-model-free-runtime")
        return point_runtime, video_runtime

    qualification_args = dict(
        campaign_id=binding.campaign_id, work_root=work_root,
        artifact_verifier=lambda: [{"source": "deterministic_test_double"}],
        loader=fixed_model_free_loader,
        queries=("synthetic retrieval query",), images=(image,), image_bytes=image_bytes, windows=(window,),
        processor_observer=lambda: proc_obs,
        resource_sampler=lambda: EG2ResourceSnapshot(.1, 1024, 1024, 2048, 512),
        allow_nonqualifying_test_double=True,
        precall_binding=binding, expected_binding_digest=binding.sha256,
        expected_binding_values=expected_values, precomputed_index_identities=prepared,
        expected_point_generation_id=point_spec.generation_id,
        expected_video_revision_id=video_ident.video_revision_id,
        model_entry_observations=entry_obs,
    )
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_RETIRED"):
        run_bounded_eg2_qualification(**qualification_args)
    assert load_invocations == []
    assert not work_root.exists()

    def historical_replay_validator(candidate_binding, *, expected_digest, expected_values, before_load=None):
        if candidate_binding is not binding or expected_digest != binding.sha256 or expected_values is not qualification_args["expected_binding_values"]:
            raise AssertionError("historical replay fixture received an unexpected binding")
        try:
            production_validator(
                candidate_binding, expected_digest=expected_digest,
                expected_values=expected_values, before_load=before_load,
            )
        except ValueError as exc:
            if str(exc) != "EG2_PRECALL_BINDING_RETIRED":
                raise
        else:
            raise AssertionError("historical SYNTHETIC_ONLY binding unexpectedly remained executable")
        return candidate_binding

    def actual_loader_tripwire(*_args, **_kwargs):
        loader_tripwires.append("actual-loader-called")
        raise AssertionError("historical characterization reached actual model loader")

    monkeypatch.setattr(candidate_identity, "validate_trusted_precall_binding", historical_replay_validator)
    monkeypatch.setattr(model_loader, "load_controlled_local_eg2_runtime", actual_loader_tripwire)
    receipt = run_bounded_eg2_qualification(**qualification_args)
    assert load_invocations == ["test-local-model-free-runtime"]
    assert loader_tripwires == []
    assert receipt["disposition"] == "MODEL_FREE_CAMPAIGN_VALIDATED"
    assert receipt["is_qualified_real_eg2"] is False and receipt["is_test_double"] is True
    assert receipt["qualification_predicates"]["failed_predicate_ids"] == []
    assert receipt["retrieval_evidence"]["point_hit_count"] == 1
    assert receipt["retrieval_evidence"]["video_hit_count"] == 1
    assert receipt["retrieval_evidence"]["point_query_vector"]["profile_fingerprint"] == point_profile.profile_fingerprint
    assert receipt["retrieval_evidence"]["incompatible_profile_read_outcome"] == "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"
    probes = receipt["retrieval_evidence"]["negative_probe_results"]
    assert set(probes) == {
        "invalid_outer_profile_id", "valid_alternative_video_profile",
        "point_runtime_against_video_generation", "correct_profile_against_wrong_generation",
        "historical_p13_profile_against_v2_generation", "provisional_generation_against_normal_admission",
    }
    assert all(result["actual_outcome"] == "REFUSED" for result in probes.values())
    assert probes["invalid_outer_profile_id"]["actual_refusal_code"] == "REAL_EG2_PROFILE_INCOMPATIBLE"
    assert probes["historical_p13_profile_against_v2_generation"]["actual_refusal_code"] == "VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"
    assert probes["provisional_generation_against_normal_admission"]["boundary"] == "normal_video_admission"
    vector_artifact = receipt["retrieval_evidence"]["video_query_vector_artifact"]
    raw_vector = (tmp_path / "v2-run" / "query_vectors" / "video_window_query.float32").read_bytes()
    assert hashlib.sha256(raw_vector).hexdigest() == vector_artifact["sha256"]
    replay_vector = np.frombuffer(raw_vector, dtype="<f4").reshape(vector_artifact["shape"])
    assert replay_vector.dtype == np.dtype("float32")
    assert vector_artifact["profile_fingerprint"] == video_profile.profile_fingerprint
    replay_paths = video_revision_paths(
        tmp_path / "v2-run" / "video_index", video_ident.video_generation_id, video_ident.video_revision_id,
    )
    replay_trust = AdmissionTrustExpectation(
        video_generation_id=video_ident.video_generation_id,
        video_revision_id=video_ident.video_revision_id,
        admission_receipt_sha256=receipt["retrieval_evidence"]["video_admission_receipt_sha256"],
        provisional_qualification=True, expected_qualification_mode="REAL_EG2",
    )
    tripwire_calls = []
    historical_runtime = resolve_real_eg2_runtime(
        profile=historical_p13_video_profile,
        text_encoder=lambda _texts: tripwire_calls.append("text"),
        video_encoder=lambda _windows: tripwire_calls.append("video"),
    )
    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_CONTROLLED_REAL_RUNTIME_REQUIRED"):
        rank_provisional_real_eg2_video_windows(
            replay_paths, video_ident.video_generation_id, video_ident.video_revision_id,
            replay_trust, historical_runtime, "synthetic retrieval query", top_k=1,
            query_vector=replay_vector, allow_test_double_for_model_free_harness=False,
        )
    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"):
        rank_provisional_real_eg2_video_windows(
            replay_paths, video_ident.video_generation_id, video_ident.video_revision_id,
            replay_trust, historical_runtime, "synthetic retrieval query", top_k=1,
            query_vector=replay_vector, allow_test_double_for_model_free_harness=True,
        )
    assert tripwire_calls == []
    before_encoder_calls = []
    replay_runtime = replace(video_runtime, text_encoder=lambda texts: before_encoder_calls.append(texts))
    replay = rank_provisional_real_eg2_video_windows(
        replay_paths, video_ident.video_generation_id, video_ident.video_revision_id,
        replay_trust, replay_runtime, "synthetic retrieval query", top_k=1,
        query_vector=replay_vector, allow_test_double_for_model_free_harness=True,
    )
    assert before_encoder_calls == []
    assert [(hit.window_fingerprint, hit.score) for hit in replay.hits] == [
        (hit["window_fingerprint"], hit["score"]) for hit in receipt["retrieval_evidence"]["video_hits"]
    ]
    admission = decide_real_eg2_representation_admission(RealEG2RepresentationEvidence(
        profile=video_profile, expected_profile_fingerprint=video_profile.profile_fingerprint,
        expected_campaign_id=binding.campaign_id, expected_receipt_sha256="0" * 64,
        qualification_receipt=receipt, is_test_double=True,
    ))
    assert admission.disposition == AdmissionDisposition.INCOMPATIBLE

    broken_entry_obs = [{**entry_obs[0], "video_correspondence": {
        **entry_obs[0]["video_correspondence"], "matched": False,
    }}]
    with pytest.raises(ValueError, match="REAL_EG2_VIDEO_ENTRY_FRAME_COUNT_OR_MATCH_MISMATCH"):
        run_bounded_eg2_qualification(
            campaign_id=binding.campaign_id, work_root=tmp_path / "v2-late-failure",
            artifact_verifier=lambda: [{"source": "deterministic_test_double"}],
            loader=lambda: (point_runtime, video_runtime),
            queries=("synthetic retrieval query",), images=(image,), image_bytes=image_bytes, windows=(window,),
            processor_observer=lambda: proc_obs,
            resource_sampler=lambda: EG2ResourceSnapshot(.1, 1024, 1024, 2048, 512),
            allow_nonqualifying_test_double=True,
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=expected_values, precomputed_index_identities=prepared,
            expected_point_generation_id=point_spec.generation_id,
            expected_video_revision_id=video_ident.video_revision_id,
            model_entry_observations=broken_entry_obs,
        )
    failure = json.loads((tmp_path / "v2-late-failure" / "eg2_failure_receipt.json").read_text())
    assert failure["persistence_evidence"]["point_generation_id"] == point_spec.generation_id
    assert failure["retrieval_evidence"]["point_hits"][0]["source_sha256"]
    assert failure["retrieval_evidence"]["video_hits"][0]["window_fingerprint"] == ordered_video_window_fingerprint(window)
    assert failure["retrieval_evidence"]["video_query_vector"]["shape"] == [1, 768]
    assert failure["operation_embedding_evidence"]["video"]["profile_fingerprint"] == video_profile.profile_fingerprint
    assert failure["qualification_predicates"]["failed_predicate_ids"] == ["video_entry_correspondence_valid"]

    import persistent_local_index.video_persistence as video_persistence
    original_append = video_persistence.append_video_window
    def fail_video_append(*args, **kwargs):
        raise RuntimeError("R224_INJECTED_BETWEEN_POINT_AND_VIDEO")
    monkeypatch.setattr(video_persistence, "append_video_window", fail_video_append)
    with pytest.raises(RuntimeError, match="R224_INJECTED_BETWEEN_POINT_AND_VIDEO"):
        run_bounded_eg2_qualification(
            campaign_id=binding.campaign_id, work_root=tmp_path / "v2-between-stages",
            artifact_verifier=lambda: [{"source": "deterministic_test_double"}],
            loader=lambda: (point_runtime, video_runtime),
            queries=("synthetic retrieval query",), images=(image,), image_bytes=image_bytes, windows=(window,),
            processor_observer=lambda: proc_obs,
            resource_sampler=lambda: EG2ResourceSnapshot(.1, 1024, 1024, 2048, 512),
            allow_nonqualifying_test_double=True,
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=expected_values, precomputed_index_identities=prepared,
            expected_point_generation_id=point_spec.generation_id,
            expected_video_revision_id=video_ident.video_revision_id,
            model_entry_observations=entry_obs,
        )
    monkeypatch.setattr(video_persistence, "append_video_window", original_append)
    partial = json.loads((tmp_path / "v2-between-stages" / "eg2_failure_receipt.json").read_text())
    assert partial["completed_stages"]["point_persistence"] is True
    assert partial["completed_stages"]["point_retrieval"] is True
    assert "video_persistence" not in partial["completed_stages"]
    assert partial["persistence_evidence"]["point_generation_id"] == point_spec.generation_id
    assert partial["retrieval_evidence"]["point_hits"][0]["source_sha256"] == frame_sha
    partial_vector = partial["retrieval_evidence"]["point_query_vector_artifact"]
    partial_raw = (tmp_path / "v2-between-stages" / "query_vectors" / "point_query.float32").read_bytes()
    assert hashlib.sha256(partial_raw).hexdigest() == partial_vector["sha256"]

    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    original_point_query = PersistentLocalSemanticIndexEngine.query
    def return_wrong_point_pts(self, *args, **kwargs):
        result = original_point_query(self, *args, **kwargs)
        return {query_key: tuple(replace(hit, pts=hit.pts + 1) for hit in hits)
                for query_key, hits in result.items()}
    monkeypatch.setattr(PersistentLocalSemanticIndexEngine, "query", return_wrong_point_pts)
    with pytest.raises(ValueError, match="REAL_EG2_POINT_RETRIEVAL_IDENTITY_INVALID"):
        run_bounded_eg2_qualification(
            campaign_id=binding.campaign_id, work_root=tmp_path / "v2-wrong-point-temporal",
            artifact_verifier=lambda: [{"source": "deterministic_test_double"}],
            loader=lambda: (point_runtime, video_runtime),
            queries=("synthetic retrieval query",), images=(image,), image_bytes=image_bytes, windows=(window,),
            processor_observer=lambda: proc_obs,
            resource_sampler=lambda: EG2ResourceSnapshot(.1, 1024, 1024, 2048, 512),
            allow_nonqualifying_test_double=True,
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=expected_values, precomputed_index_identities=prepared,
            expected_point_generation_id=point_spec.generation_id,
            expected_video_revision_id=video_ident.video_revision_id,
            model_entry_observations=entry_obs,
        )
    monkeypatch.setattr(PersistentLocalSemanticIndexEngine, "query", original_point_query)
    point_mismatch = json.loads((tmp_path / "v2-wrong-point-temporal" / "eg2_failure_receipt.json").read_text())
    point_check = point_mismatch["retrieval_evidence"]["point_retrieval_identity_check"]
    assert point_check["expected"]["pts"] == 10
    assert point_check["observed"]["pts"] == 11
    assert "point_retrieval" not in point_mismatch["completed_stages"]

    import vip_fvs.video_retrieval as video_retrieval
    original_video_rank = video_retrieval.rank_provisional_real_eg2_video_windows
    def return_wrong_video_start_pts(*args, **kwargs):
        result = original_video_rank(*args, **kwargs)
        return replace(result, hits=tuple(replace(hit, start_pts=hit.start_pts + 1) for hit in result.hits))
    monkeypatch.setattr(video_retrieval, "rank_provisional_real_eg2_video_windows", return_wrong_video_start_pts)
    with pytest.raises(ValueError, match="REAL_EG2_VIDEO_RETRIEVAL_IDENTITY_INVALID"):
        run_bounded_eg2_qualification(
            campaign_id=binding.campaign_id, work_root=tmp_path / "v2-wrong-video-temporal",
            artifact_verifier=lambda: [{"source": "deterministic_test_double"}],
            loader=lambda: (point_runtime, video_runtime),
            queries=("synthetic retrieval query",), images=(image,), image_bytes=image_bytes, windows=(window,),
            processor_observer=lambda: proc_obs,
            resource_sampler=lambda: EG2ResourceSnapshot(.1, 1024, 1024, 2048, 512),
            allow_nonqualifying_test_double=True,
            precall_binding=binding, expected_binding_digest=binding.sha256,
            expected_binding_values=expected_values, precomputed_index_identities=prepared,
            expected_point_generation_id=point_spec.generation_id,
            expected_video_revision_id=video_ident.video_revision_id,
            model_entry_observations=entry_obs,
        )
    monkeypatch.setattr(video_retrieval, "rank_provisional_real_eg2_video_windows", original_video_rank)
    video_mismatch = json.loads((tmp_path / "v2-wrong-video-temporal" / "eg2_failure_receipt.json").read_text())
    video_check = video_mismatch["retrieval_evidence"]["video_retrieval_identity_check"]
    assert video_check["expected"]["start_pts"] == 0
    assert video_check["observed"]["start_pts"] == 1
    assert video_mismatch["completed_stages"]["video_persistence"] is True
    assert "video_retrieval" not in video_mismatch["completed_stages"]


def test_terminal_failure_writes_attributable_failure_receipt(tmp_path):
    # C-R10: terminal failure produces attributable failure receipt
    work_root = tmp_path / "fail_run"
    with pytest.raises(ValueError, match="EG2_MPS_MEMORY_LIMIT_EXCEEDED"):
        run_bounded_eg2_qualification(
            campaign_id="camp-fail",
            work_root=work_root,
            artifact_verifier=lambda: [],
            loader=lambda: None,
            queries=("arabesque",),
            images=(b"png",),
            windows=(),
            processor_observer=lambda: [],
            resource_sampler=lambda: EG2ResourceSnapshot(
                elapsed_seconds=0.1,
                peak_rss_bytes=1024,
                mps_allocated_bytes=1024,
                mps_driver_bytes=9 * 1024**3,
                temp_bytes=0,
            ),
            limits=EG2ResourceLimits(),
            allow_nonqualifying_test_double=True,
        )
    fail_receipt = json.loads((work_root / "eg2_failure_receipt.json").read_text(encoding="utf-8"))
    assert fail_receipt["campaign_id"] == "camp-fail"
    assert fail_receipt["terminal_stopped"] is True
    assert "EG2_MPS_MEMORY_LIMIT_EXCEEDED" in fail_receipt["stop_reason"]


def test_processor_retention_mapping_and_refusal_on_missing_evidence(tmp_path):
    from collections.abc import Mapping

    class _MappingResult(Mapping):
        def __init__(self, data):
            self._data = data

        def __getitem__(self, k):
            return self._data[k]

        def __iter__(self):
            return iter(self._data)

        def __len__(self):
            return len(self._data)

    # F-T01 & F-T02: mapping-like processor result works; missing num_frames_per_video refuses BEFORE encode
    class _MissingRetentionST:
        def __init__(self, *_, **__):
            self.encode_called = False
            class _Mod:
                class _Proc:
                    def __call__(self, *, images=None, videos=None, text=None, **kwargs):
                        if videos is not None:
                            return _MappingResult({"input_ids": np.zeros((1, 144), dtype=np.int64)})
                        return _MappingResult({"input_ids": np.zeros((1, 260), dtype=np.int64)})
                processor = _Proc()
            self._mod = _Mod()

        def __getitem__(self, idx):
            return self._mod

        def encode_query(self, queries, **_):
            return np.ones((len(queries), 768), dtype=np.float32)

        def encode(self, inputs, **_):
            self.encode_called = True
            return np.ones((len(inputs), 768), dtype=np.float32)

    class _FakeTorch:
        bfloat16 = "bfloat16"
        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    obs = []
    _, vid_rt = load_controlled_local_eg2_runtime(
        model_root=tmp_path,
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_observations_out=obs,
        _sentence_transformer_cls=_MissingRetentionST,
        _torch_module=_FakeTorch,
        _offline_override_for_test=True,
    )
    frame = OrderedVideoFrame("f0", 10, "a" * 64, object())
    window = OrderedVideoWindow("b" * 64, 0, 0, 20, 1, 30, "real-eg2-window-v1", "real-eg2-sampling-v1", 1, (frame,))
    with pytest.raises(ValueError, match="EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID"):
        vid_rt.encode_video_windows((window,))


def test_existing_work_root_refuses_and_watchdog_terminates_stalled_process(tmp_path):
    import sys
    from vip_fvs.eg2_qualification import run_with_process_watchdog

    # F-T04: existing work_root refuses without modifying existing file
    existing = tmp_path / "existing_root"
    existing.mkdir()
    sentinel = existing / "keep.txt"
    sentinel.write_text("untouched", encoding="utf-8")
    with pytest.raises(ValueError, match="EG2_WORK_ROOT_ALREADY_EXISTS"):
        run_bounded_eg2_qualification(
            campaign_id="camp-existing",
            work_root=existing,
            artifact_verifier=lambda: [],
            loader=lambda: None,
            queries=("arabesque",),
            images=(b"x",),
            windows=(),
            processor_observer=lambda: [],
            resource_sampler=lambda: EG2ResourceSnapshot(0.1, 1024, 1024, 1024, 0),
            limits=EG2ResourceLimits(),
            allow_nonqualifying_test_double=True,
        )
    assert sentinel.read_text(encoding="utf-8") == "untouched"

    # F-T07: independent process watchdog terminates stalled child and writes failure receipt
    wd_root = tmp_path / "watchdog_run"
    with pytest.raises(TimeoutError, match="EG2_WATCHDOG_PROCESS_TIMEOUT"):
        run_with_process_watchdog(
            [sys.executable, "-c", "import time; time.sleep(10)"],
            timeout_seconds=0.2,
            work_root=wd_root,
            campaign_id="camp-watchdog",
        )
    wd_receipt = json.loads((wd_root / "eg2_failure_receipt.json").read_text(encoding="utf-8"))
    assert wd_receipt["stop_reason"] == "EG2_WATCHDOG_PROCESS_TIMEOUT"
    assert wd_receipt["terminal_stopped"] is True


def test_executable_main_pathway_model_free_produces_nonqualifying_receipt(tmp_path, monkeypatch):
    import vip_fvs.eg2_model_loader as loader_mod
    import vip_fvs.eg2_qualification as qual_mod

    fake_st_cls, _ = _fake_st_factory()

    class _FakeTorch:
        bfloat16 = "bfloat16"

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    inventory = [
        {
            "path": p,
            "expected_sha256": exp,
            "observed_sha256": exp or ("1" * 64),
            "matched_prior_commitment": exp is not None,
            "upstream_authenticity_established": False,
        }
        for p, exp in EG2_REQUIRED_ARTIFACTS
    ]
    monkeypatch.setattr(loader_mod, "verify_eg2_artifact_inventory", lambda _root: inventory)
    monkeypatch.setattr(
        loader_mod,
        "sample_local_mps_resources",
        lambda _start, _work: EG2ResourceSnapshot(0.2, 1024, 1024, 2048, 512),
    )
    orig_load = loader_mod.load_controlled_local_eg2_runtime
    monkeypatch.setattr(
        loader_mod,
        "load_controlled_local_eg2_runtime",
        lambda **kw: orig_load(
            **kw,
            _sentence_transformer_cls=fake_st_cls,
            _torch_module=_FakeTorch,
            _offline_override_for_test=True,
        ),
    )
    orig_run = qual_mod.run_bounded_eg2_qualification
    monkeypatch.setattr(
        qual_mod,
        "run_bounded_eg2_qualification",
        lambda **kw: orig_run(**{**kw, "allow_nonqualifying_test_double": True}),
    )

    work_root = tmp_path / "cli_run"
    monkeypatch.setattr(
        sys,
        "argv",
        ["vip_fvs.eg2_qualification", "--supervised-child", "--model-root", str(tmp_path), "--work-root", str(work_root), "--campaign-id", "camp-cli"],
    )
    assert qual_mod._main() == 0
    cli_receipt = json.loads((work_root / "eg2_qualification_receipt.json").read_text(encoding="utf-8"))
    assert cli_receipt["disposition"] == "MODEL_FREE_CAMPAIGN_VALIDATED"
    assert cli_receipt["is_qualified_real_eg2"] is False
    assert cli_receipt["encoded_inputs"] == 6
    # X-T06: resource snapshots include before/after retrieval checks (>= 10 snapshots)
    assert len(cli_receipt["resource_snapshots"]) >= 10


def test_retention_validation_accepts_torch_tensor_and_rejects_malformed_counts():
    import torch
    from vip_fvs.eg2_model_loader import _validate_retention_count

    # X-T01: genuine CPU integer PyTorch tensor, numpy int array, and Python int list accepted
    assert _validate_retention_count(torch.tensor([4], dtype=torch.int64), 4) == 4
    assert _validate_retention_count(np.array([4], dtype=np.int64), 4) == 4
    assert _validate_retention_count([4], 4) == 4

    # X-T02 & X-T03: fractional, textual, boolean, wrong count, multiple counts, and None refused
    for bad in (
        None,
        [4.9],
        ["4"],
        [True],
        [3],
        [4, 4],
        np.array([4.5], dtype=np.float32),
        torch.tensor([4.0], dtype=torch.float32),
        torch.tensor([True], dtype=torch.bool),
        torch.tensor([4, 4], dtype=torch.int64),
    ):
        with pytest.raises(ValueError, match="EG2_PROCESSOR_RETENTION_EVIDENCE_INVALID"):
            _validate_retention_count(bad, 4)


def test_main_uses_supervised_watchdog_and_retrieval_checks_resources(tmp_path, monkeypatch):
    import vip_fvs.eg2_qualification as qual_mod

    # X-T04: _main() without --supervised-child invokes run_with_process_watchdog
    called = {}

    def _fake_watchdog(cmd, *, timeout_seconds, work_root, campaign_id, env=None):
        called["cmd"] = list(cmd)
        called["timeout_seconds"] = timeout_seconds
        called["work_root"] = work_root
        called["campaign_id"] = campaign_id
        class _Res:
            returncode = 0
            stdout = ""
            stderr = ""
        return _Res()

    monkeypatch.setattr(qual_mod, "run_with_process_watchdog", _fake_watchdog)
    work_root = tmp_path / "supervised_cli"
    monkeypatch.setattr(
        sys,
        "argv",
        ["vip_fvs.eg2_qualification", "--model-root", str(tmp_path), "--work-root", str(work_root), "--campaign-id", "camp-sup"],
    )
    assert qual_mod._main() == 0
    assert "--supervised-child" in called["cmd"]
    assert called["timeout_seconds"] == 60.0
    assert called["campaign_id"] == "camp-sup"


def test_direct_modality_loader_requires_trusted_binding_before_model_constructor(tmp_path):
    import json
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.local_semantic import DirectModalityEG2Identity

    def digest(text):
        return hashlib.sha256(text.encode()).hexdigest()

    modality = {"text": {"enabled": True}, "message": {"enabled": True}}
    (tmp_path / "sentence_bert_config.json").write_text(json.dumps({"modality_config": modality}))
    prompt = "task: search result | query: "
    (tmp_path / "config_sentence_transformers.json").write_text(json.dumps({
        "prompts": {"Retrieval-query": prompt},
    }))
    tokenizer_bytes = b"synthetic-tokenizer-inventory"
    (tmp_path / "tokenizer.json").write_bytes(tokenizer_bytes)
    effective_digest = hashlib.sha256(json.dumps(
        {"text": modality["text"]}, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    tokenizer_entries = [{"path": "tokenizer.json", "sha256": hashlib.sha256(tokenizer_bytes).hexdigest()}]
    tokenizer_digest = hashlib.sha256(json.dumps(
        tokenizer_entries, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    identity = DirectModalityEG2Identity(
        "vip07-real-eg2-point-direct-modality-v2", 2,
        "f9972ac22e696a105c482202646979e33e4b5a1e", digest("inventory"), digest("weights"),
        "EmbeddingGemma2Processor", digest("processor"), tokenizer_digest, effective_digest,
        digest("lock"), "eg2-v2-runtime", digest("package-set"), digest("interpreter"),
        "point-contract", digest("encoder"), "Retrieval-query", "search result", prompt,
        "direct-route-v2", "point-policy-v2", "POINT",
    )
    profiles = _build_direct_modality_eg2_profiles(identity)
    constructor_calls = []

    class _NoLoad:
        def __init__(self, *_args, **_kwargs):
            constructor_calls.append(True)

    class _Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    loader_args = dict(
            model_root=tmp_path,
            model_revision=identity.model_revision,
            weights_sha256=identity.weights_sha256,
            processor_digest=identity.processor_digest,
            processor_observations_out=[],
            artifact_inventory_sha256=identity.model_inventory_sha256,
            representation_version="direct-modality-v2",
            direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(p.profile_fingerprint for p in profiles),
            _sentence_transformer_cls=_NoLoad,
            _torch_module=_Torch(),
            _offline_override_for_test=True,
    )
    with pytest.raises(ValueError, match="EG2_MODEL_ENTRY_OBSERVER_REQUIRED"):
        load_controlled_local_eg2_runtime(**loader_args)
    with pytest.raises(ValueError, match="EG2_PRECALL_BINDING_REQUIRED"):
        load_controlled_local_eg2_runtime(**loader_args, model_entry_observations_out=[])
    assert constructor_calls == []


def test_model_entry_capture_commits_positional_tensor_before_model_mutation():
    import torch

    from vip_fvs.eg2_model_loader import _call_with_model_entry_capture

    tensor = torch.arange(6, dtype=torch.float32).reshape(2, 3)
    expected = hashlib.sha256(tensor.contiguous().view(torch.uint8).numpy().tobytes()).hexdigest()
    calls = []

    class _Backbone:
        def forward(self, value):
            calls.append(True)
            value.zero_()
            return value

    class _Wrapper:
        def __init__(self):
            self.auto_model = _Backbone()

        def __getitem__(self, index):
            assert index == 0
            return self

    model = _Wrapper()
    observations = []
    result = _call_with_model_entry_capture(
        model, lambda: model.auto_model.forward(tensor), observations,
    )

    assert calls == [True]
    assert result is tensor
    assert torch.count_nonzero(tensor) == 0
    assert observations[0]["positional_argument_count"] == 1
    assert observations[0]["arguments"]["positional"][0]["sha256"] == expected
