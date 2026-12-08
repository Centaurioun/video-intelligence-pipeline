from __future__ import annotations

from dataclasses import replace
from types import MappingProxyType
from collections.abc import Mapping

import pytest

from persistent_local_index.video_persistence import (
    VideoBuildSpec,
    build_video_identity,
    canonical_json_bytes,
    temporal_binding_sha256,
)


def _freeze(value: object) -> object:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    return value


def _thaw(value: object) -> object:
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return tuple(_thaw(item) for item in value)
    if isinstance(value, list):
        return [_thaw(item) for item in value]
    return value


def _recursively_immutable(spec: VideoBuildSpec) -> VideoBuildSpec:
    return replace(
        spec,
        space=_freeze(spec.space),
        policy=_freeze(spec.policy),
        declared_inventory=_freeze(spec.declared_inventory),
        expected_coverage=_freeze(spec.expected_coverage),
    )


def test_recursively_immutable_build_spec_preserves_identity_and_authority():
    mutable = VideoBuildSpec.synthetic_fixture()
    before_identity = build_video_identity(mutable)
    mutable_expected_bytes = canonical_json_bytes(list(mutable.expected_coverage))

    immutable = _recursively_immutable(mutable)
    before = _thaw(immutable)
    after_identity = build_video_identity(immutable)

    assert after_identity == before_identity
    assert after_identity.expected_coverage_sha256 == before_identity.expected_coverage_sha256
    assert canonical_json_bytes(list(after_identity.expected_coverage)) == mutable_expected_bytes
    assert _thaw(immutable) == before
    binding = immutable.expected_coverage[0]["occurrence_bindings"][0]
    assert isinstance(immutable.expected_coverage[0], MappingProxyType)
    assert isinstance(binding, MappingProxyType)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda spec: replace(spec, space={**spec.space, 1: "invalid-key"}),
        lambda spec: replace(
            spec,
            declared_inventory=({**spec.declared_inventory[0], "source_sha256": b"invalid-type"},),
        ),
        lambda spec: replace(
            spec,
            space={**spec.space, "normalization_tolerance": float("nan")},
        ),
    ],
    ids=["non-string-key", "unsupported-value-type", "nonfinite-number"],
)
def test_invalid_build_spec_json_values_are_rejected(mutate):
    with pytest.raises(ValueError):
        build_video_identity(mutate(VideoBuildSpec.synthetic_fixture()))


def test_altered_inventory_and_temporal_binding_remain_refused():
    spec = VideoBuildSpec.synthetic_fixture()
    altered_inventory = replace(
        spec,
        declared_inventory=({**spec.declared_inventory[0], "source_sha256": "c" * 64},),
    )
    with pytest.raises(ValueError, match="EXPECTED_OCCURRENCE_AUTHORIZATION_MISMATCH"):
        build_video_identity(altered_inventory)

    window = dict(spec.expected_coverage[0])
    binding = dict(window["occurrence_bindings"][0])
    binding["temporal_binding_sha256"] = "0" * 64
    window["occurrence_bindings"] = (binding,)
    with pytest.raises(ValueError, match="TEMPORAL_BINDING_MISMATCH"):
        build_video_identity(replace(spec, expected_coverage=(window,)))


def test_append_malformed_nested_binding_keeps_original_error_category_and_refuses_write(tmp_path):
    import numpy as np

    from persistent_local_index.video_persistence import (
        append_video_window,
        open_video_revision,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt

    spec = VideoBuildSpec.synthetic_fixture()
    expected = spec.expected_coverage[0]
    identity = build_video_identity(spec)
    paths = video_revision_paths(tmp_path, identity.video_generation_id, identity.video_revision_id)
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
    receipt = ProcessorReceipt(
        expected["window_fingerprint"], ("frame-0",), ("b" * 64,), 1, None,
        "preflight", None, None,
    )
    malformed_binding = {
        **expected["occurrence_bindings"][0],
        "authorization_ref": MappingProxyType({"nested": "immutable"}),
    }

    with open_video_revision(paths, identity, create=True) as store:
        vector_bytes_before = paths.vectors.read_bytes()
        state_before = tuple(store.connection.execute(
            "SELECT committed_window_count, committed_vector_bytes FROM video_generation_state"
        ).fetchone())
        with pytest.raises(ValueError, match="^CANONICAL_JSON_VALUE_INVALID$"):
            append_video_window(
                store,
                window,
                receipt,
                (malformed_binding,),
                np.asarray([1.0, 0.0], dtype=np.float32),
            )
        assert paths.vectors.read_bytes() == vector_bytes_before == b""
        assert tuple(store.connection.execute(
            "SELECT committed_window_count, committed_vector_bytes FROM video_generation_state"
        ).fetchone()) == state_before == (0, 0)


def test_temporal_binding_malformed_nested_value_keeps_original_error_category():
    spec = VideoBuildSpec.synthetic_fixture()
    window = spec.expected_coverage[0]
    binding = window["occurrence_bindings"][0]

    with pytest.raises(ValueError, match="^CANONICAL_JSON_VALUE_INVALID$"):
        temporal_binding_sha256(
            window_fingerprint=window["window_fingerprint"],
            occurrence_id=binding["occurrence_id"],
            source_revision_id=binding["source_revision_id"],
            source_sha256=window["source_sha256"],
            authorization_ref=MappingProxyType({"nested": "immutable"}),
            stream_index=window["stream_index"],
            start_pts=window["start_pts"],
            end_pts_exclusive=window["end_pts_exclusive"],
            timebase_num=window["timebase_num"],
            timebase_den=window["timebase_den"],
        )
