"""Task 9 end-to-end regressions absent from the A05 test surface."""
from __future__ import annotations

import dataclasses
import hashlib
import json

import pytest

pytest_plugins = ("tests.gate0.unit.test_evidence_seal",)

from gate0.feasibility import macos_stage_b_evidence_boundary as boundary_mod
from gate0.feasibility import macos_stage_b_evidence_git as git_mod
from gate0.feasibility.macos_stage_b_evidence_constants import (
    EvidenceDagError, N4ABoundaryPrimitive, N4ASealHandoff,
)
from tests.gate0.unit.test_evidence_seal import _seal_module


def test_reconstructed_value_equal_handoff_refuses_without_consuming_original(n4b_case):
    original = n4b_case["handoff"]
    reconstructed = dataclasses.replace(original)
    assert reconstructed == original
    assert reconstructed is not original

    with pytest.raises(EvidenceDagError):
        _seal_module().seal_n4b(n4b_case["s7"], reconstructed)

    record = boundary_mod._REGISTRY[id(n4b_case["capability"])]
    assert record[4] is False
    assert record[6][0]() is original
    result = _seal_module().seal_n4b(n4b_case["s7"], original)
    assert result.parent_s7_commit_sha == n4b_case["s7"].commit_sha


def test_cross_context_application_projection_pair_refuses_without_claim(n4b_case):
    # Each source app/handoff is independently registered under its own valid context.
    from tests.gate0.unit.test_evidence_boundary import _direct_n4a_handoff

    other_context, _other_primitive, _other_capability, other_handoff = (
        _direct_n4a_handoff(boundary_mod, generation=n4b_case["context"].generation_identity)
    )
    boundary_mod._bind_n4a_handoff(_other_capability, other_handoff)
    mixed = N4ASealHandoff(
        n4b_case["handoff"].measured_primitive,
        n4b_case["capability"],
        other_handoff.projection,
        other_handoff.source_application,
    )
    with pytest.raises(EvidenceDagError):
        boundary_mod._claim_n4a_handoff(mixed)

    original_record = boundary_mod._REGISTRY[id(n4b_case["capability"])]
    other_record = boundary_mod._REGISTRY[id(other_handoff.capability)]
    assert original_record[4] is other_record[4] is False
    assert other_context is not n4b_case["context"]
    assert _seal_module().seal_n4b(
        n4b_case["s7"], n4b_case["handoff"],
    ).parent_s7_commit_sha == n4b_case["s7"].commit_sha


def test_slot_poisoning_cannot_change_n4b_primitive_bytes(n4b_case):
    capability = n4b_case["capability"]
    handoff = n4b_case["handoff"]
    record = boundary_mod._REGISTRY[id(capability)]
    poison = N4ABoundaryPrimitive(
        "N4A_BOUNDARY_V1", "f" * 64, 999, "e" * 64, 777,
    )
    assert poison != handoff.measured_primitive
    with boundary_mod._REGISTRY_LOCK:
        assert boundary_mod._REGISTRY[id(capability)][6][0]() is handoff
        boundary_mod._REGISTRY[id(capability)] = (
            *record[:5], poison, *record[6:],
        )

    result = _seal_module().seal_n4b(n4b_case["s7"], handoff)
    identity_bytes = git_mod.read_blob_at(result.commit_sha, "S9/identity.json")
    identity = json.loads(identity_bytes.decode("utf-8"))
    roots = {
        f"roots.{name}": f"/synthetic/{name}"
        for name in (
            "worktree", "worktree_src", "python", "python_runtime", "model",
            "synthetic", "ffmpeg", "ffprobe", "output",
        )
    }
    source_s1_bytes = json.dumps(
        {"roots": roots, "tool_dependency_roots": [], "python_dependency_roots": []},
        sort_keys=True, separators=(",", ":"),
    ).encode()
    expected = {
        "format": "N4A_BOUNDARY_PRIMITIVE_V1",
        "renderer_input_sha256": hashlib.sha256(source_s1_bytes).hexdigest(),
        "renderer_input_octets": len(source_s1_bytes),
        "signer_entitlements_sha256": hashlib.sha256(
            b"synthetic entitlement bytes",
        ).hexdigest(),
        "signer_entitlements_octets": len(b"synthetic entitlement bytes"),
    }
    assert identity_bytes == handoff.projection.canonical_identity_json_bytes
    assert identity["n4a_boundary_primitive"] == expected
    assert expected == {
        "format": handoff.measured_primitive.format,
        "renderer_input_sha256": handoff.measured_primitive.renderer_input_sha256,
        "renderer_input_octets": handoff.measured_primitive.renderer_input_octets,
        "signer_entitlements_sha256": handoff.measured_primitive.signer_entitlements_sha256,
        "signer_entitlements_octets": handoff.measured_primitive.signer_entitlements_octets,
    }
