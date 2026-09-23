from __future__ import annotations

import hashlib

from gate0.policy import PolicyDecision
from vip_fvs.source_adapter import SourceBinding, inventory_source


def _policy(revision: str = "rev_synthetic") -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id="policy_fvs_source",
        revision_scope=(revision,),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )


def test_inventory_source_records_digest_and_preserves_bytes(tmp_path):
    source = tmp_path / "synthetic.mp4"
    source.write_bytes(b"synthetic source bytes")
    before = source.read_bytes()

    binding = inventory_source(source, tmp_path / "run", _policy())

    assert isinstance(binding, SourceBinding)
    assert binding.source_path == source
    assert binding.source_sha256 == hashlib.sha256(before).hexdigest()
    assert binding.revision_ref.revision_id
    assert binding.revision_ref.content_id
    assert binding.revision_ref.revision_id != binding.source_sha256
    assert binding.policy_decision_ref == "policy_fvs_source"
    assert binding.custody_state == "PRESERVED"
    assert binding.inventory.revision_refs[0] == binding.revision_ref
    assert binding.inventory.source_records[0]["payload"]["custody"]["state"] == "PRESERVED"
    assert source.read_bytes() == before
    assert (tmp_path / "run" / "source_manifest.json").exists()


def test_digest_is_separate_from_logical_revision(tmp_path):
    source = tmp_path / "clip.bin"
    source.write_bytes(b"same bytes")
    binding = inventory_source(source, tmp_path / "run", _policy())

    record = binding.inventory.source_records[0]["payload"]
    assert record["revision_id"] == binding.revision_ref.revision_id
    assert record["content_digest"] == binding.source_sha256
    assert "source_sha256" not in binding.revision_ref.__dict__
