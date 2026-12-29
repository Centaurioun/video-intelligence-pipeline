"""Test-only operational fake constructor harness for pilot runtime verification."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from functools import partial
import hashlib
import json
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

import numpy as np

from .eg2_candidate_identity import EG2CandidatePrecallBinding
from .eg2_model_loader import (
    _build_direct_modality_eg2_profiles,
    load_controlled_local_eg2_runtime,
    verify_eg2_model_bundle,
)
from .local_semantic import DirectModalityEG2Identity
from ._pilot_runtime_types import (
    PilotRuntimeError,
    TestOnlyOperationalFakeResult,
    _TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
)


@dataclass(frozen=True)
class _FakeHarnessInputs:
    binding: object
    expected_values: object
    operational_release: object
    model_root: str | Path
    direct_modality_identity: object
    ordered_windows: object


@dataclass(frozen=True)
class _FakeTransformerSpec:
    fixed_torch: type
    fixed_processor: type
    real_torch: object
    reservation_marker: Path
    record: Mapping[str, object]
    workload: Mapping[str, object]
    profile_dimension: int


@dataclass(frozen=True)
class _FakeHarnessState:
    counters: dict[str, int]
    constructed_models: list[object]
    processor_observations: list[dict[str, object]]
    model_entry_observations: list[dict[str, object]]


def _is_valid_fake_frame(frame: object, ordered_frame_type: type, tensor_type: type) -> bool:
    if type(frame) is not ordered_frame_type:
        return False
    payload = frame.payload
    if type(payload) is not tensor_type:
        return False
    return payload.device.type == "cpu" and not payload.requires_grad


def _validate_fake_window(window: object, ordered_window_type: type, ordered_frame_type: type, tensor_type: type) -> None:
    if type(window) is not ordered_window_type:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_FRAME_FIXTURE_INVALID")
    if not all(_is_valid_fake_frame(frame, ordered_frame_type, tensor_type) for frame in window.frames):
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_FRAME_FIXTURE_INVALID")


def _validate_fake_windows(ordered_windows: object, real_torch: object) -> None:
    from .eg2_runtime import OrderedVideoFrame, OrderedVideoWindow

    if type(ordered_windows) is not tuple or not ordered_windows:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_WINDOWS_REQUIRED")
    for window in ordered_windows:
        _validate_fake_window(window, OrderedVideoWindow, OrderedVideoFrame, real_torch.Tensor)


def _validate_fake_release_proof(operational_release: object) -> None:
    from . import pilot_authority

    if type(operational_release) is not pilot_authority.VerifiedPilotOperationalRelease:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_PROOF_REQUIRED")
    proof_status = pilot_authority.verify_operational_release_snapshot(operational_release)
    if proof_status.get("test_only") is not True:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_PROOF_REQUIRED")


def _validate_fake_constructor_inputs(inputs: _FakeHarnessInputs) -> tuple[Path, object]:
    if type(inputs.binding) is not EG2CandidatePrecallBinding:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_BINDING_REQUIRED")
    if type(inputs.expected_values) is not dict:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_EXPECTED_VALUES_INVALID")
    _validate_fake_release_proof(inputs.operational_release)
    if type(inputs.direct_modality_identity) is not DirectModalityEG2Identity:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_IDENTITY_INVALID")
    import torch as real_torch

    model_root_path = Path(inputs.model_root)
    if model_root_path.is_symlink() or not model_root_path.is_dir():
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_MODEL_FIXTURE_INVALID")
    _validate_fake_windows(inputs.ordered_windows, real_torch)
    return model_root_path, real_torch


def _verify_fake_reservation_marker(
    reservation_marker: Path,
    record: Mapping[str, object],
    workload: Mapping[str, object],
) -> None:
    if reservation_marker.is_symlink() or not reservation_marker.is_file():
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_RESERVATION_NOT_CONSUMED")
    try:
        consumed = json.loads(reservation_marker.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_RESERVATION_INVALID") from exc
    checks = (
        consumed.get("attempt_id") == record["attempt_id"],
        consumed.get("reservation_id") == workload["reservation_id"],
        consumed.get("workload_sha256") == workload["workload_sha256"],
        consumed.get("release_sha256") == record["operational_execution"]["release"]["release_sha256"],
        consumed.get("evidence_namespace") == workload["evidence_namespace"],
    )
    if not all(checks):
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_RESERVATION_MISMATCH")


def _make_fixed_torch(real_torch: object) -> type:
    class FixedTorch:
        bfloat16 = object()
        Tensor = real_torch.Tensor
        float16 = real_torch.float16
        float32 = real_torch.float32
        equal = staticmethod(real_torch.equal)

        class mps:
            @staticmethod
            def current_allocated_memory() -> int:
                return 0

            @staticmethod
            def driver_allocated_memory() -> int:
                return 0

        class backends:
            class mps:
                @staticmethod
                def is_available() -> bool:
                    return True

    return FixedTorch


def _validate_processor_call_args(
    videos: list[list[object]],
    text: list[str],
    options: tuple[object, ...],
) -> list[object]:
    if len(videos) != 1 or not videos[0]:
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_PROCESSOR_ARGUMENTS_INVALID")
    frames = videos[0]
    do_sample_frames, add_timestamps, max_frames, max_soft_tokens, return_tensors = options
    checks = (
        text == ["<|video|>"],
        do_sample_frames is False,
        add_timestamps is False,
        max_frames == len(frames),
        max_soft_tokens == 140,
        return_tensors == "pt",
    )
    if not all(checks):
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_PROCESSOR_ARGUMENTS_INVALID")
    return frames


def _make_fixed_processor() -> type:
    class FixedProcessor:
        last_output: Mapping[str, object]

        def __call__(
            self,
            *,
            videos: list[list[object]],
            text: list[str],
            do_sample_frames: bool,
            add_timestamps: bool,
            max_frames: int,
            max_soft_tokens: int,
            return_tensors: str,
        ) -> Mapping[str, object]:
            import torch

            frames = _validate_processor_call_args(
                videos,
                text,
                (do_sample_frames, add_timestamps, max_frames, max_soft_tokens, return_tensors),
            )
            pixels = torch.stack(tuple(torch.as_tensor(frame, dtype=torch.float32) for frame in frames))
            self.last_output = {
                "input_ids": torch.ones((1, 1), dtype=torch.int64),
                "num_frames_per_video": torch.tensor([len(frames)], dtype=torch.int64),
                "pixel_values_videos": pixels,
                "video_position_ids": torch.arange(len(frames), dtype=torch.int64),
            }
            return self.last_output

    return FixedProcessor


def _unit_vector(dimension: int) -> np.ndarray:
    vector = np.zeros((1, dimension), dtype=np.float32)
    vector[0, 0] = 1.0
    return vector


def _make_fake_sentence_transformer(spec: _FakeTransformerSpec, state: _FakeHarnessState) -> type:
    class FixedAutoModel:
        def forward(self, **_model_inputs: object) -> object:
            return None

    class FixedSentenceTransformer:
        def __init__(self, _path: str, **kwargs: object) -> None:
            expected_kwargs = {
                "device": "mps",
                "local_files_only": True,
                "model_kwargs": {"torch_dtype": spec.fixed_torch.bfloat16},
            }
            if kwargs != expected_kwargs:
                raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_LOADER_ARGUMENTS_INVALID")
            _verify_fake_reservation_marker(spec.reservation_marker, spec.record, spec.workload)
            state.counters["constructor_calls"] += 1
            state.constructed_models.append(self)
            self.module = type("FixedModule", (), {})()
            self.module.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.module.processor = spec.fixed_processor()
            self.module.auto_model = FixedAutoModel()

        def encode(self, _inputs: object, **_kwargs: object) -> object:
            batch = self.module.processor.last_output
            self.module.auto_model.forward(
                num_frames_per_video=batch["num_frames_per_video"],
                pixel_values_videos=batch["pixel_values_videos"],
                video_position_ids=batch["video_position_ids"],
            )
            state.counters["fake_encode_calls"] += 1
            return _unit_vector(spec.profile_dimension)

        def encode_query(self, _queries: object, **_kwargs: object) -> object:
            self.module.auto_model.forward(
                input_ids=spec.real_torch.ones((1, 1), dtype=spec.real_torch.int64)
            )
            return _unit_vector(spec.profile_dimension)

        def __getitem__(self, index: int) -> object:
            if index != 0:
                raise IndexError(index)
            return self.module

    return FixedSentenceTransformer


def _find_closure_model(video_runtime: object, constructed_models: list[object]) -> object | None:
    if not constructed_models:
        return None
    target = constructed_models[0]
    for cell in video_runtime.video_encoder.__closure__ or ():
        if cell.cell_contents is target:
            return cell.cell_contents
    return None


def _verify_fake_constructor_result(
    point_runtime: object,
    video_runtime: object,
    state: _FakeHarnessState,
    ordered_windows: tuple[object, ...],
) -> None:
    from .local_semantic import CheckedRealEG2Runtime

    encoder_model = _find_closure_model(video_runtime, state.constructed_models)
    video_obs = [row for row in state.processor_observations if row.get("modality") == "video"]
    model_video_obs = [
        row
        for row in state.model_entry_observations
        if row.get("video_correspondence", {}).get("matched") is True
    ]
    checks = (
        state.counters["constructor_calls"] == 1,
        state.counters["fake_encode_calls"] == len(ordered_windows),
        len(video_obs) == len(ordered_windows),
        len(model_video_obs) == len(ordered_windows),
        len(state.constructed_models) == 1,
        encoder_model is not None,
        type(point_runtime) is CheckedRealEG2Runtime,
        type(video_runtime) is CheckedRealEG2Runtime,
        point_runtime is not video_runtime,
        point_runtime.video_encoder is video_runtime.video_encoder,
        point_runtime.is_test_double is True,
        video_runtime.is_test_double is True,
    )
    if not all(checks):
        raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_CONSTRUCTOR_COUNT_INVALID")


def _build_reservation_marker_path(reservation_dir: str | Path, workload: Mapping[str, object]) -> Path:
    digest = hashlib.sha256(str(workload["reservation_id"]).encode("utf-8")).hexdigest()
    return Path(reservation_dir) / f"operational-{digest}.consumed.json"


def _load_fake_runtime_pair(
    inputs: _FakeHarnessInputs,
    model_root_path: Path,
    transformer_spec: _FakeTransformerSpec,
    state: _FakeHarnessState,
) -> tuple[object, object]:
    profiles = _build_direct_modality_eg2_profiles(inputs.direct_modality_identity)
    record = transformer_spec.record
    fixed_st = _make_fake_sentence_transformer(transformer_spec, state)
    verified_bundle = verify_eg2_model_bundle(
        model_root_path, _allow_unpinned_digests_for_test=True,
    )
    return load_controlled_local_eg2_runtime(
        model_root=model_root_path,
        model_revision=str(record["model_revision"]),
        weights_sha256=str(record["weights_sha256"]),
        processor_digest=str(record["processor_digest"]),
        processor_observations_out=state.processor_observations,
        verified_model_bundle=verified_bundle,
        artifact_inventory_sha256=str(record["model_inventory_sha256"]),
        representation_version="direct-modality-v2",
        direct_modality_identity=inputs.direct_modality_identity,
        expected_profile_fingerprints=(profiles[0].profile_fingerprint, profiles[1].profile_fingerprint),
        precall_binding=inputs.binding,
        expected_binding_digest=inputs.binding.sha256,
        expected_binding_values=inputs.expected_values,
        model_entry_observations_out=state.model_entry_observations,
        _sentence_transformer_cls=fixed_st,
        _torch_module=transformer_spec.fixed_torch(),
        _offline_override_for_test=True,
    )


def _prepare_fake_transformer_spec(
    binding: EG2CandidatePrecallBinding,
    direct_modality_identity: DirectModalityEG2Identity,
    reservation_dir: str | Path,
    real_torch: object,
) -> _FakeTransformerSpec:
    profiles = _build_direct_modality_eg2_profiles(direct_modality_identity)
    record = binding.canonical_record()
    workload = record["operational_execution"]["source_workload"]
    return _FakeTransformerSpec(
        fixed_torch=_make_fixed_torch(real_torch),
        fixed_processor=_make_fixed_processor(),
        real_torch=real_torch,
        reservation_marker=_build_reservation_marker_path(reservation_dir, workload),
        record=record,
        workload=workload,
        profile_dimension=profiles[1].dimension,
    )


def run_test_only_operational_fake_constructor(
    *,
    binding: EG2CandidatePrecallBinding,
    expected_values: Mapping[str, object],
    operational_release: object,
    reservation_dir: str | Path,
    model_root: str | Path,
    direct_modality_identity: DirectModalityEG2Identity,
    ordered_windows: tuple[object, ...],
) -> TestOnlyOperationalFakeResult:
    """Exercise the frozen loader using only this harness's fixed test doubles."""
    from . import eg2_candidate_identity, pilot_authority

    inputs = _FakeHarnessInputs(
        binding=binding,
        expected_values=expected_values,
        operational_release=operational_release,
        model_root=model_root,
        direct_modality_identity=direct_modality_identity,
        ordered_windows=ordered_windows,
    )
    model_root_path, real_torch = _validate_fake_constructor_inputs(inputs)
    state = _FakeHarnessState({"constructor_calls": 0, "fake_encode_calls": 0}, [], [], [])
    transformer_spec = _prepare_fake_transformer_spec(
        binding, direct_modality_identity, reservation_dir, real_torch,
    )
    status_revalidator = partial(pilot_authority.revalidate_operational_release_status, operational_release)
    consume_reservation = partial(pilot_authority.consume_operational_reservation, reservation_dir=str(reservation_dir))
    try:
        with eg2_candidate_identity.operational_release_scope(
            binding,
            status_revalidator=status_revalidator,
            consume_reservation=consume_reservation,
            now_utc=lambda: datetime.now(timezone.utc),
            _test_only_harness_token=_TEST_ONLY_FAKE_CONSTRUCTOR_SCOPE_TOKEN,
        ):
            point_runtime, video_runtime = _load_fake_runtime_pair(
                inputs, model_root_path, transformer_spec, state,
            )
        video_batch = video_runtime.encode_video_windows(ordered_windows)
    except Exception as exc:
        if state.counters["constructor_calls"]:
            raise PilotRuntimeError("PILOT_OPERATIONAL_TEST_CONSTRUCTOR_BOUNDARY_BROKEN") from exc
        raise
    _verify_fake_constructor_result(point_runtime, video_runtime, state, ordered_windows)
    return TestOnlyOperationalFakeResult(
        constructor_calls=state.counters["constructor_calls"],
        point_runtime=point_runtime,
        video_runtime=video_runtime,
        shared_loader_pair=True,
        processor_observations=tuple(MappingProxyType(dict(row)) for row in state.processor_observations),
        model_entry_observations=tuple(MappingProxyType(dict(row)) for row in state.model_entry_observations),
        video_batch=video_batch,
    )
