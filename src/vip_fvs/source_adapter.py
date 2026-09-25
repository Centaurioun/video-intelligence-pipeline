"""Local/synthetic source identity and Gate-0 inventory boundary.

The adapter deliberately keeps the logical revision handle separate from the
observed byte digest.  It delegates inventory validation and publication to
Gate-0, so source bytes remain read-only and all policy/custody records retain
their native contracts.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
from typing import Any

from gate0.contracts.types import ArtifactEnvelope
from gate0.identity import digest_bytes, opaque_id
from gate0.inventory import InventoryPayload, ProbeEvidence, RevisionRef, SourceOccurrence
from gate0.policy import PolicyDecision, PolicyDenied, PolicyUseContext, require_allow
from gate0.stages.inventory import inventory
from .real_source_probe import ProbeFailure, probe_real_source


@dataclass(frozen=True)
class SourceBinding:
    """Immutable source identity passed from Gate-0 to later FVS adapters."""

    revision_ref: RevisionRef
    source_path: Path
    source_sha256: str
    inventory: InventoryPayload
    policy_decision_ref: str
    custody_state: str
    inventory_envelope: ArtifactEnvelope | None = None

    @property
    def revision_id(self) -> str:
        return self.revision_ref.revision_id

    def to_dict(self) -> dict[str, Any]:
        """Return a provenance-safe summary without copying source bytes."""
        return {
            "revision_ref": {
                "revision_id": self.revision_ref.revision_id,
                "content_id": self.revision_ref.content_id,
                "locator": self.revision_ref.locator,
                "selected_stream_index": self.revision_ref.selected_stream_index,
                "selection_source": self.revision_ref.selection_source,
            },
            "source_path": str(self.source_path),
            "source_sha256": self.source_sha256,
            "inventory_digest": self.inventory.inventory_digest,
            "policy_decision_ref": self.policy_decision_ref,
            "custody_state": self.custody_state,
            "inventory_envelope": self.inventory_envelope.to_dict() if self.inventory_envelope else None,
        }


def source_binding_order_key(binding: SourceBinding) -> tuple[bytes, bytes]:
    """Stable UTF-8 ordering for multi-source orchestration."""
    return (binding.revision_id.encode("utf-8"), str(binding.source_path).encode("utf-8"))


def recheck_source_policy(binding: SourceBinding) -> None:
    """Re-evaluate one binding's discovery authorization at the moment of use.

    The decision is a live gate, never a boolean cached on the binding: the
    clock is read here, so an authorization that expires or is revoked between
    two uses of the same frozen binding is refused on the later use.  A batch
    validated once up front can outlive its authorization across many sources,
    so the use-time recheck must also be repeated immediately before each
    source is consumed.
    """
    policy = getattr(binding.inventory, "policy_decision", None)
    if policy is None or not all(hasattr(policy, name) for name in (
        "decision", "effective_at_use", "purpose", "revision_scope", "policy_decision_id"
    )) or policy.decision != "ALLOW" or not policy.effective_at_use:
        raise ValueError("SOURCE_POLICY_NOT_EFFECTIVE_ALLOW")
    if policy.purpose != "DISCOVER" or binding.revision_id not in policy.revision_scope:
        raise ValueError("SOURCE_POLICY_REVISION_MISMATCH")
    if binding.policy_decision_ref != policy.policy_decision_id:
        raise ValueError("SOURCE_POLICY_REFERENCE_MISMATCH")
    try:
        require_allow(PolicyUseContext(
            revision_id=binding.revision_id,
            operation="DISCOVER",
            purpose="DISCOVER",
            artifact_type="source_manifest",
            provider_model_boundary=policy.provider_model_boundary,
            retention_class=policy.retention_class,
            now=datetime.now(timezone.utc).isoformat(),
            expected_egress_manifest_digest=policy.egress_manifest_digest,
            discovery_decision=policy,
            processing_decision=None,
        ))
    except PolicyDenied as exc:
        raise ValueError(f"SOURCE_POLICY_NOT_EFFECTIVE_ALLOW:{exc}") from exc


def order_source_bindings(bindings: tuple[SourceBinding, ...] | list[SourceBinding]) -> tuple[SourceBinding, ...]:
    """Validate a complete multi-source binding set and return stable order.

    Ambiguous aliases are rejected because the persisted index identifies sample
    rows by content digest and resolves their location-scoped revision through
    source_locations.  Distinct revisions over identical bytes cannot be
    attributed to one hit without changing that accepted storage contract.
    """
    if not isinstance(bindings, (tuple, list)) or not bindings:
        raise ValueError("INVALID_SOURCE_BINDINGS")
    if any(not isinstance(binding, SourceBinding) for binding in bindings):
        raise ValueError("INVALID_SOURCE_BINDING")
    ordered = tuple(sorted(bindings, key=source_binding_order_key))
    revisions: set[str] = set()
    digests: set[str] = set()
    paths: set[str] = set()
    for binding in ordered:
        revision = binding.revision_id
        path = Path(binding.source_path)
        path_key = str(path)
        if not isinstance(revision, str) or not revision.strip() or re.fullmatch(r"[0-9a-fA-F]{64}", revision):
            raise ValueError("INVALID_LOGICAL_SOURCE_REVISION")
        if revision in revisions:
            raise ValueError("DUPLICATE_SOURCE_REVISION")
        if path_key in paths:
            raise ValueError("DUPLICATE_SOURCE_LOCATION")
        if not path.is_file():
            raise ValueError(f"SOURCE_UNREADABLE:{path}")
        try:
            observed_digest = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as exc:
            raise ValueError(f"SOURCE_UNREADABLE:{path}") from exc
        if not isinstance(binding.source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", binding.source_sha256):
            raise ValueError("INVALID_SOURCE_DIGEST")
        if observed_digest != binding.source_sha256:
            raise ValueError(f"SOURCE_DIGEST_MISMATCH:{path}")
        if observed_digest in digests:
            raise ValueError("AMBIGUOUS_DUPLICATE_CONTENT")

        inventory = binding.inventory
        recheck_source_policy(binding)
        if binding.custody_state != "PRESERVED":
            raise ValueError("SOURCE_CUSTODY_NOT_PRESERVED")
        inventory_refs = getattr(inventory, "revision_refs", None)
        source_records = getattr(inventory, "source_records", None)
        if not isinstance(inventory_refs, tuple) or not isinstance(source_records, tuple):
            raise ValueError("SOURCE_INVENTORY_INVALID")
        matching_refs = [ref for ref in inventory_refs if ref.revision_id == revision]
        if len(matching_refs) != 1 or matching_refs[0] != binding.revision_ref:
            raise ValueError("SOURCE_REVISION_BINDING_MISMATCH")
        matching_records = [
            record.get("payload", {}) for record in source_records
            if record.get("payload", {}).get("revision_id") == revision
        ]
        if len(matching_records) != 1:
            raise ValueError("SOURCE_INVENTORY_RECORD_MISMATCH")
        record = matching_records[0]
        if (
            record.get("content_digest") != observed_digest
            or record.get("locator") != path_key
            or record.get("content_id") != binding.revision_ref.content_id
            or binding.revision_ref.locator != path_key
        ):
            raise ValueError("SOURCE_INVENTORY_IDENTITY_MISMATCH")
        revisions.add(revision)
        digests.add(observed_digest)
        paths.add(path_key)
    return ordered


def _synthetic_probe() -> ProbeEvidence:
    """Provide the minimal local probe required for a synthetic source.

    This is structural probe evidence, not a claim about a decoded media
    stream. Real media probing remains outside Gate-0/FVS scope.
    """
    return ProbeEvidence(
        ffprobe_json={"streams": [{"index": 0, "codec_type": "video"}]},
        time_base=(1, 1),
        probe_ref="synthetic_probe",
    )


def inventory_source(
    source_path: str | Path,
    run_dir: str | Path,
    policy: PolicyDecision,
    *,
    occurrence_id: str | None = None,
    revision_id: str | None = None,
    content_id: str | None = None,
    selected_stream_index: int = 0,
    now: str = "1970-01-01T00:00:00Z",
) -> SourceBinding:
    """Inventory one local source under an already-issued discovery policy.

    The source is opened only for hashing and Gate-0 inventory.  No copy,
    rewrite, canonicalization, or deletion is performed on the source path.
    """
    path = Path(source_path)
    if not path.is_file():
        raise ValueError("SOURCE_UNREADABLE")
    source_sha256 = digest_bytes(path.read_bytes())

    if revision_id is None:
        if len(policy.revision_scope) != 1:
            raise ValueError("REVISION_ID_REQUIRED_FOR_MULTI_SCOPE_POLICY")
        revision_id = policy.revision_scope[0]
    if re.fullmatch(r"[0-9a-fA-F]{64}", str(revision_id)):
        raise ValueError("revision identifier must remain a logical revision, not a content digest")
    if revision_id not in policy.revision_scope:
        raise ValueError("REVISION_OUTSIDE_POLICY_SCOPE")
    content_id = content_id or opaque_id("content", {"path": str(path), "digest": source_sha256})
    occurrence_id = occurrence_id or opaque_id("occurrence", {"revision": revision_id, "path": str(path)})
    occurrence = SourceOccurrence(occurrence_id, revision_id, content_id, path)
    payload = inventory(
        occurrences=(occurrence,),
        probe_by_revision={revision_id: _synthetic_probe()},
        authorization=policy,
        output_root=Path(run_dir),
        selected_stream_index=selected_stream_index,
        now=now,
    ).payload
    revision_ref = payload.revision_refs[0]
    manifest_payload = {"records": list(payload.source_records), "revision_ids": [revision_id]}
    envelope = ArtifactEnvelope.create(
        "source_manifest.json",
        manifest_payload,
        producer_attempt_id=opaque_id("attempt", {"source": source_sha256, "revision": revision_id}),
        policy_decision_id=policy.policy_decision_id,
        retention_class="SOURCE_REFERENCE",
        created_at=now,
    )
    return SourceBinding(
        revision_ref=revision_ref,
        source_path=path,
        source_sha256=source_sha256,
        inventory=payload,
        policy_decision_ref=policy.policy_decision_id,
        custody_state="PRESERVED",
        inventory_envelope=envelope,
    )
