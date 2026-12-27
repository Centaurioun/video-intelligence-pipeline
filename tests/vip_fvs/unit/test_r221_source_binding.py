from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from vip_fvs.eg2_candidate_identity import (
    B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
    B12SyntheticQualificationPrecallBinding,
    _B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID,
    b12_synthetic_qualification_loader_scope,
    consume_b12_synthetic_qualification_claim,
    validate_b12_synthetic_qualification_claim_ready,
)
from vip_fvs.eg2_qualification import _verify_candidate_source_implementation_digests


def test_candidate_source_digest_binding_accepts_exact_bytes_and_rejects_mutation(tmp_path: Path):
    paths = {
        "local_semantic": "src/vip_fvs/local_semantic.py",
        "model_loader": "src/vip_fvs/eg2_model_loader.py",
        "qualification": "src/vip_fvs/eg2_qualification.py",
        "observer": "scripts/vip-eg2-direct-modality-qualification.py",
    }
    expected = {}
    for name, relative in paths.items():
        source = tmp_path / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        data = f"fixture:{name}\n".encode()
        source.write_bytes(data)
        expected[name] = hashlib.sha256(data).hexdigest()

    observed = _verify_candidate_source_implementation_digests(tmp_path, expected)
    assert observed == expected

    observer = tmp_path / paths["observer"]
    observer.write_bytes(b"changed observer\n")
    with pytest.raises(ValueError, match="EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH"):
        _verify_candidate_source_implementation_digests(tmp_path, expected)
    observer.unlink()
    with pytest.raises(ValueError, match="EG2_CANDIDATE_IMPLEMENTATION_UNAVAILABLE"):
        _verify_candidate_source_implementation_digests(tmp_path, expected)


def _b12_binding_and_authority(tmp_path: Path):
    authority = {
        "release_id": "test-release",
        "attempt_id": "test-attempt",
        "model_revision": "model-revision",
        "weights_sha256": "1" * 64,
        "processor_digest": "2" * 64,
        "model_inventory_sha256": "3" * 64,
    }
    authority_raw = json.dumps(authority, sort_keys=True, separators=(",", ":")).encode()
    authority_sha256 = hashlib.sha256(authority_raw).hexdigest()
    authority_path = tmp_path / "authority.json"
    authority_path.write_bytes(authority_raw)
    marker_path = tmp_path / "attempt.marker"
    binding = B12SyntheticQualificationPrecallBinding(
        schema_id=B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
        release_id="test-release",
        attempt_id="test-attempt",
        authority_binding_sha256=authority_sha256,
        harness_sha256="4" * 64,
        model_revision="model-revision",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        model_inventory_sha256="3" * 64,
        representation_version="direct-modality-v2",
        point_profile_fingerprint="5" * 64,
        video_profile_fingerprint="6" * 64,
        workload_id=_B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID,
        real_media=False,
        persistent_index=False,
        network_egress=False,
        containment_profile_sha256="7" * 64,
        max_rss_bytes=6 * 1024**3,
        max_mps_bytes=8 * 1024**3,
        max_scratch_bytes=64 * 1024**2,
        deadline_seconds=60,
        attempt_marker_path=str(marker_path),
    )
    expected_runtime = {
        "expected_model_revision": binding.model_revision,
        "expected_weights_sha256": binding.weights_sha256,
        "expected_processor_digest": binding.processor_digest,
        "expected_inventory_sha256": binding.model_inventory_sha256,
        "expected_point_fingerprint": binding.point_profile_fingerprint,
        "expected_video_fingerprint": binding.video_profile_fingerprint,
    }
    return binding, authority_path, authority_sha256, expected_runtime


def test_b12_one_shot_authority_is_consumed_once_and_refuses_restart_replay(tmp_path: Path):
    binding, authority_path, authority_sha256, runtime = _b12_binding_and_authority(tmp_path)

    with b12_synthetic_qualification_loader_scope(
        binding=binding,
        authority_binding_path=authority_path,
        expected_trusted_binding_sha256=authority_sha256,
        release_payload={"release_id": binding.release_id, "attempt_id": binding.attempt_id},
    ):
        assert validate_b12_synthetic_qualification_claim_ready(binding, **runtime) is binding
        assert consume_b12_synthetic_qualification_claim(binding, **runtime) is binding
        assert json.loads(Path(binding.attempt_marker_path).read_text()) == {
            "schema_id": "vip07.b12-synthetic-qualification-claim.v1",
            "release_id": binding.release_id,
            "attempt_id": binding.attempt_id,
            "authority_binding_sha256": binding.authority_binding_sha256,
            "binding_sha256": binding.sha256,
        }
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ALREADY_CLAIMED"):
            consume_b12_synthetic_qualification_claim(binding, **runtime)

    with b12_synthetic_qualification_loader_scope(
        binding=binding,
        authority_binding_path=authority_path,
        expected_trusted_binding_sha256=authority_sha256,
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ATTEMPT_ALREADY_CLAIMED"):
            validate_b12_synthetic_qualification_claim_ready(binding, **runtime)


def test_b12_authority_mismatch_fails_closed_before_claim_marker(tmp_path: Path):
    binding, authority_path, authority_sha256, runtime = _b12_binding_and_authority(tmp_path)
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_RELEASE_MISMATCH"):
        with b12_synthetic_qualification_loader_scope(
            binding=binding,
            authority_binding_path=authority_path,
            expected_trusted_binding_sha256=authority_sha256,
            release_payload={"release_id": "different-release", "attempt_id": binding.attempt_id},
        ):
            validate_b12_synthetic_qualification_claim_ready(binding, **runtime)
    assert not Path(binding.attempt_marker_path).exists()
