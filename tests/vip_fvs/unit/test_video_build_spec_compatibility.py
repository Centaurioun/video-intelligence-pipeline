from __future__ import annotations

from dataclasses import replace
from types import MappingProxyType
from collections.abc import Mapping

import pytest

from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity, canonical_json_bytes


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
