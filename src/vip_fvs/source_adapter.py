"""Local/synthetic source identity and Gate-0 inventory boundary.

The adapter deliberately keeps the logical revision handle separate from the
observed byte digest.  It delegates inventory validation and publication to
Gate-0, so source bytes remain read-only and all policy/custody records retain
their native contracts.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

from gate0.contracts.types import ArtifactEnvelope
from gate0.identity import digest_bytes, opaque_id
from gate0.inventory import InventoryPayload, ProbeEvidence, RevisionRef, SourceOccurrence
from gate0.policy import PolicyDecision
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
