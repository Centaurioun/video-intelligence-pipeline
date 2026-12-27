from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
import sys
import types
import uuid

import numpy as np
import pytest

from persistent_local_index import video_persistence
from persistent_local_index.video_persistence import (
    build_video_identity,
    temporal_binding_sha256,
)
from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
from test_ordinary_v2_build_authority import _build_scope, _release, _source_rights, _trust
from vip_fvs import eg2_model_loader
from vip_fvs.eg2_candidate_identity import OrdinaryV2BuildPrecallBinding
from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
from vip_fvs.eg2_runtime import (
    EG2ResourceSnapshot,
    OrderedVideoFrame,
    ordered_video_window_fingerprint,
)
from vip_fvs.ordinary_v2_build import (
    OrdinaryV2BuildDenied,
    _build_prepared_video_revision_for_test,
)
from vip_fvs.ordinary_v2_build_authority import _reserve_ordinary_v2_build_for_test
from vip_fvs.source_authority.contracts import GrantContractError


class _FakeModule:
    def __init__(self):
        self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
        self.processor = object()
        self.auto_model = object()


class _FakeModel:
    def __init__(self):
        self.module = _FakeModule()

    def __getitem__(self, index):
        assert index == 0
        return self.module


class _FakeConstructor:
    def __new__(cls, *_args, **_kwargs):
        return _FakeModel()


class _FakeTorch:
    bfloat16 = object()

    class mps:
        @staticmethod
        def synchronize():
            pass

        @staticmethod
        def current_allocated_memory():
            return 1

        @staticmethod
        def driver_allocated_memory():
            return 1

    class backends:
        class mps:
            @staticmethod
            def is_available():
                return True


@dataclass(frozen=True)
class _ScopeInputs:
    spec: object
    identity: object
    windows: tuple[object, ...]
    direct_identity: object
    profiles: tuple[object, ...]
    output_root: str
    max_encoded_inputs: int


def _patch_fake_torch(monkeypatch) -> None:
    monkeypatch.setitem(
        sys.modules,
        "torch",
        types.SimpleNamespace(
            zeros=lambda shape: np.zeros(shape),
            ones=lambda shape: np.ones(shape),
        ),
    )


def _build_window_and_coverage(base_window, base_cov: dict[str, object], ordinal: int):
    start_pts = ordinal * 10
    end_pts = start_pts + 10
    frame = OrderedVideoFrame(
        frame_id=f"frame-{ordinal}",
        pts=start_pts,
        decoded_input_sha256=f"{ordinal + 1:064x}",
        payload=base_window.frames[0].payload,
    )
    window = replace(
        base_window,
        start_pts=start_pts,
        end_pts_exclusive=end_pts,
        frames=(frame,),
    )
    fp = ordered_video_window_fingerprint(window)
    win_bindings = tuple(
        {
            **dict(binding),
            "temporal_binding_sha256": temporal_binding_sha256(
                window_fingerprint=fp,
                occurrence_id=binding["occurrence_id"],
                source_revision_id=binding["source_revision_id"],
                source_sha256=window.source_sha256,
                authorization_ref=binding["authorization_ref"],
                stream_index=window.stream_index,
                start_pts=start_pts,
                end_pts_exclusive=end_pts,
                timebase_num=window.timebase_num,
                timebase_den=window.timebase_den,
            ),
        }
        for binding in base_cov["occurrence_bindings"]
    )
    coverage = {
        **base_cov,
        "expected_ordinal": ordinal,
        "window_fingerprint": fp,
        "start_pts": start_pts,
        "end_pts_exclusive": end_pts,
        "occurrence_bindings": win_bindings,
    }
    return window, coverage


def _build_multi_window_spec(tmp_path, window_count: int):
    _record, model_root, direct_identity, profiles, base_window, _old_identity = (
        _fixed_fake_runtime_inputs(tmp_path)
    )
    _point_spec, base_spec, _base_identity = prepare_direct_modality_index_identities(
        point_profile=profiles[0],
        video_profile=profiles[1],
        window=base_window,
        video_revision_id=str(uuid.uuid4()),
    )
    base_cov = dict(base_spec.expected_coverage[0])
    built = [_build_window_and_coverage(base_window, base_cov, ordinal) for ordinal in range(window_count)]
    windows = tuple(pair[0] for pair in built)
    spec = replace(base_spec, expected_coverage=tuple(pair[1] for pair in built))
    return spec, build_video_identity(spec), windows, (model_root, direct_identity, profiles)


def _build_ordinary_v2_scope(rights, trust, inputs: _ScopeInputs):
    base_scope = _build_scope(rights.envelope_sha256, trust.status_sha256)
    direct = inputs.direct_identity
    return replace(
        base_scope,
        source_id=rights.payload.scope.source_id,
        source_revision=rights.payload.scope.source_revision,
        source_sha256=rights.payload.scope.source_sha256,
        window_fingerprints=tuple(entry["window_fingerprint"] for entry in inputs.spec.expected_coverage),
        prepared_frame_ids=tuple(frame.frame_id for w in inputs.windows for frame in w.frames),
        generation_id=inputs.identity.video_generation_id,
        revision_id=inputs.identity.video_revision_id,
        output_root=inputs.output_root,
        max_encoded_inputs=inputs.max_encoded_inputs,
        model_revision=direct.model_revision,
        model_inventory_sha256=direct.model_inventory_sha256,
        weights_sha256=direct.weights_sha256,
        processor_digest=direct.processor_digest,
        runtime_lock_sha256=direct.runtime_lock_sha256,
        package_set_sha256=direct.package_set_sha256,
        effective_modality_config_sha256=direct.effective_modality_config_sha256,
        point_profile_fingerprint=inputs.profiles[0].profile_fingerprint,
        video_profile_fingerprint=inputs.profiles[1].profile_fingerprint,
    )


def _multi_window_ordinary_v2_fixture(
    monkeypatch,
    tmp_path,
    *,
    window_count: int,
    max_encoded_inputs: int,
):
    _patch_fake_torch(monkeypatch)
    spec, identity, windows, runtime_bits = _build_multi_window_spec(tmp_path, window_count)
    model_root, direct_identity, profiles = runtime_bits
    inventory = identity.declared_inventory[0]
    rights = _source_rights(
        monkeypatch,
        source_revision=inventory["source_revision_id"],
        source_sha256=inventory["source_sha256"],
    )
    trust = _trust("ORDINARY_V2_BUILD", monkeypatch)
    scope = _build_ordinary_v2_scope(
        rights,
        trust,
        _ScopeInputs(
            spec=spec,
            identity=identity,
            windows=windows,
            direct_identity=direct_identity,
            profiles=profiles,
            output_root=str(tmp_path / "index"),
            max_encoded_inputs=max_encoded_inputs,
        ),
    )
    release, _trust_snapshot, _rights, _scope = _release(monkeypatch, rights=rights, scope=scope)
    reservation = _reserve_ordinary_v2_build_for_test(
        release,
        reservation_root=tmp_path / "loader-reservations",
        now_utc=datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
    )
    binding = OrdinaryV2BuildPrecallBinding.from_verified_authority(release, reservation)
    fixture = (model_root, direct_identity, profiles, release, reservation, binding, scope)
    return spec, identity, windows, fixture


def test_ordinary_v2_build_batches_windows_clamped_to_max_encoded_inputs(monkeypatch, tmp_path):
    monkeypatch.setattr(
        eg2_model_loader,
        "sample_local_mps_resources",
        lambda *_a, **_k: EG2ResourceSnapshot(
            elapsed_seconds=0.01,
            peak_rss_bytes=1,
            mps_allocated_bytes=1,
            mps_driver_bytes=1,
            temp_bytes=1,
        ),
    )
    spec, _identity, windows, fixture = _multi_window_ordinary_v2_fixture(
        monkeypatch, tmp_path, window_count=5, max_encoded_inputs=5,
    )
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture

    batch_sizes_committed: list[int] = []
    real_append_windows = video_persistence.append_video_windows

    def tracked_append_windows(store, batch_items):
        batch_tuple = tuple(batch_items)
        batch_sizes_committed.append(len(batch_tuple))
        return real_append_windows(store, batch_tuple)

    monkeypatch.setattr(video_persistence, "append_video_windows", tracked_append_windows)
    receipt = _build_prepared_video_revision_for_test(
        model_root=model_root,
        direct_identity=direct_identity,
        profiles=profiles,
        release=release,
        reservation=reservation,
        binding=binding,
        expected_scope=scope,
        video_spec=spec,
        windows=windows,
        sentence_transformer_cls=_FakeConstructor,
        torch_module=_FakeTorch(),
        index_root=tmp_path / "index",
        window_batch_size=3,
    )
    assert batch_sizes_committed == [3, 2]
    assert receipt.seal_receipt["committed_window_count"] == 5
    assert receipt.seal_receipt["coverage_state"] == "COMPLETE"


def test_ordinary_v2_build_rejects_over_budget_before_encoding(monkeypatch, tmp_path):
    with pytest.raises(GrantContractError, match="input ceiling is insufficient"):
        _multi_window_ordinary_v2_fixture(
            monkeypatch, tmp_path / "contract", window_count=3, max_encoded_inputs=2,
        )

    spec, _identity, windows, fixture = _multi_window_ordinary_v2_fixture(
        monkeypatch, tmp_path / "runtime", window_count=3, max_encoded_inputs=3,
    )
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture
    object.__setattr__(scope, "max_encoded_inputs", 2)
    object.__setattr__(release.payload.scope, "max_encoded_inputs", 2)

    class _ForbidConstructor:
        def __new__(cls, *_args, **_kwargs):
            raise AssertionError("constructor must not run when budget is exceeded")

    with pytest.raises(OrdinaryV2BuildDenied, match="FIXTURE_SIGNED_BUDGET_INVALID"):
        _build_prepared_video_revision_for_test(
            model_root=model_root,
            direct_identity=direct_identity,
            profiles=profiles,
            release=release,
            reservation=reservation,
            binding=binding,
            expected_scope=scope,
            video_spec=spec,
            windows=windows,
            sentence_transformer_cls=_ForbidConstructor,
            torch_module=None,
            index_root=tmp_path / "runtime" / "index",
            window_batch_size=4,
        )
