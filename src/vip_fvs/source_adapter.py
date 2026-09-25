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
from typing import TYPE_CHECKING, Any

from gate0.canonical_json import canonical_bytes
from gate0.contracts.types import ArtifactEnvelope, record_digest
from gate0.identity import digest_bytes, opaque_id
from gate0.inventory import (
    InventoryPayload,
    ProbeEvidence,
    RevisionRef,
    SourceOccurrence,
    build_inventory,
)
from gate0.policy import PolicyDecision, PolicyDenied, PolicyUseContext, require_allow
from gate0.stages.inventory import inventory
from .real_source_probe import ProbeFailure, probe_real_source
from .review_bundle import load_review_bundle

if TYPE_CHECKING:  # pragma: no cover - typing-only import, never a runtime cycle
    from .real_source_service import RealSourcePreparationResult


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


_BIND = "SOURCE_BINDING"
_REVISION_REF_FIELDS = ("revision_id", "content_id", "locator",
                        "selected_stream_index", "selection_source")
_REFUSAL_MESSAGES = {
    "PREPARED_INVALID": (
        "SOURCE_BINDING_PREPARED_INVALID: prepared must be the sealed "
        "Root-G RealSourcePreparationResult"
    ),
    "POLICY_INVALID": (
        "SOURCE_BINDING_POLICY_INVALID: policy must be an effective Gate-0 "
        "ALLOW/DISCOVER PolicyDecision; a Root-G authorization object is not policy"
    ),
    "INVENTORY_INVALID": "SOURCE_BINDING_INVENTORY_INVALID",
    "BUNDLE_UNREADABLE": "SOURCE_BINDING_BUNDLE_UNREADABLE",
    "BUNDLE_SOURCE_INVALID": "SOURCE_BINDING_BUNDLE_SOURCE_INVALID",
    "SOURCE_UNREADABLE": "SOURCE_BINDING_SOURCE_UNREADABLE",
    "SOURCE_SHA_MISMATCH": "SOURCE_BINDING_SOURCE_SHA_MISMATCH",
    "SOURCE_BYTE_COUNT_MISMATCH": "SOURCE_BINDING_SOURCE_BYTE_COUNT_MISMATCH",
    "REVISION_INVALID": (
        "SOURCE_BINDING_REVISION_INVALID: revision must stay a logical "
        "identifier and is never normalized from or into a content digest"
    ),
    "REVISION_MISMATCH": "SOURCE_BINDING_REVISION_MISMATCH",
    "CONTENT_ID_MISMATCH": "SOURCE_BINDING_CONTENT_ID_MISMATCH",
    "LOCATOR_MISMATCH": "SOURCE_BINDING_LOCATOR_MISMATCH",
    "SELECTED_STREAM_MISMATCH": "SOURCE_BINDING_SELECTED_STREAM_MISMATCH",
    "PROBE_REF_MISMATCH": "SOURCE_BINDING_PROBE_REF_MISMATCH",
    "PROBE_ARTIFACT_UNREADABLE": "SOURCE_BINDING_PROBE_ARTIFACT_UNREADABLE",
    "PROBE_DIGEST_MISMATCH": "SOURCE_BINDING_PROBE_DIGEST_MISMATCH",
    "TIMEBASE_MISMATCH": "SOURCE_BINDING_TIMEBASE_MISMATCH",
    "INVENTORY_RECORD_MISMATCH": "SOURCE_BINDING_INVENTORY_RECORD_MISMATCH",
    "DISCOVERY_RECORD_MISMATCH": "SOURCE_BINDING_DISCOVERY_RECORD_MISMATCH",
    "RECORD_DIGEST_MISMATCH": "SOURCE_BINDING_RECORD_DIGEST_MISMATCH",
    "INVENTORY_DIGEST_MISMATCH": "SOURCE_BINDING_INVENTORY_DIGEST_MISMATCH",
    "POLICY_REF_MISMATCH": "SOURCE_BINDING_POLICY_REF_MISMATCH",
    "CUSTODY_NOT_PRESERVED": "SOURCE_BINDING_CUSTODY_NOT_PRESERVED",
    "ENVELOPE_INVALID": "SOURCE_BINDING_ENVELOPE_INVALID",
}


def _refuse_binding(reason: str) -> None:
    """Fail closed with a stable, non-fabricating DEF-8 refusal reason."""
    raise ValueError(_REFUSAL_MESSAGES[reason])


def _dunder(value: Any, name: str, default: Any = None) -> Any:
    """Read an attribute without advertising one: ``None`` never gains a field."""
    try:
        return object.__getattribute__(value, name)
    except (AttributeError, TypeError):
        return default


def _bundle_source(bundle: Any) -> dict[str, Any]:
    """Return the sealed bundle's own source block, never a caller-crafted dict."""
    try:
        payload = bundle.payload
    except (AttributeError, TypeError, ValueError):
        _refuse_binding("BUNDLE_SOURCE_INVALID")
    source = payload.get("source") if isinstance(payload, dict) else None
    if not isinstance(source, dict):
        _refuse_binding("BUNDLE_SOURCE_INVALID")
    return source


def _validate_record(record: Any) -> dict[str, Any]:
    """Validate one Gate-0 record envelope and recompute its own digest.

    A caller-authored or tampered envelope must not be able to certify itself:
    the declared ``record_digest`` is recomputed from the record body.
    """
    if not isinstance(record, dict) or set(record) != {
        "record_id", "record_type", "record_schema_version", "record_digest", "payload"
    }:
        _refuse_binding("RECORD_DIGEST_MISMATCH")
    try:
        expected = record_digest({**record, "record_digest": ""})
    except (ValueError, TypeError):
        _refuse_binding("RECORD_DIGEST_MISMATCH")
    if record.get("record_digest") != expected:
        _refuse_binding("RECORD_DIGEST_MISMATCH")
    if not isinstance(record.get("payload"), dict):
        _refuse_binding("RECORD_DIGEST_MISMATCH")
    return record


def _recompute_inventory_digest(inventory: InventoryPayload) -> str:
    return digest_bytes(canonical_bytes({
        "source_records": [dict(record) for record in inventory.source_records],
        "discovery_records": [dict(record) for record in inventory.discovery_records],
        "policy_decision_id": inventory.policy_decision.policy_decision_id,
    }))


def bind_prepared_real_source(
    prepared: "RealSourcePreparationResult",
    *,
    inventory: InventoryPayload,
    policy: PolicyDecision,
    inventory_envelope: ArtifactEnvelope | None = None,
) -> SourceBinding:
    """Cross-bind one measured Root-G preparation to canonical Gate-0 authority.

    This is a cross-binding seam only.  It fabricates nothing:

    * no ``PolicyDecision`` is minted and a Root-G authorization object is never
      reinterpreted as Gate-0 policy;
    * no inventory is minted (``inventory_source`` is never called here);
    * revision identifiers are never normalized, and a content digest is never
      turned into a revision (or the reverse);
    * ``SourceBinding`` fields and every K public signature are unchanged.

    The sealed ReviewBundle is re-read from ``prepared.bundle_path`` rather than
    trusted from the caller's object, the live source bytes are rehashed, the
    canonical probe artifact is reverified, and Gate-0 record/inventory digests
    are recomputed before any binding is returned.  The finished binding is
    passed through the normal K use-time path so later policy rechecks still
    apply.
    """
    if prepared is None or _dunder(prepared, "bundle_path") is None or _dunder(prepared, "probe") is None:
        _refuse_binding("PREPARED_INVALID")
    bundle_path = _dunder(prepared, "bundle_path")
    probe = _dunder(prepared, "probe")

    try:
        bundle = load_review_bundle(bundle_path)
    except (OSError, ValueError, TypeError):
        _refuse_binding("BUNDLE_UNREADABLE")
    source = _bundle_source(bundle)

    revision_id = source.get("source_revision_id")
    declared_source_sha256 = source.get("source_sha256")
    declared_byte_count = source.get("source_byte_count")
    declared_stream_index = source.get("selected_stream_index")
    declared_timebase = source.get("timebase")
    declared_probe_ref = source.get("probe_artifact_ref")
    declared_probe_digest = source.get("probe_digest")
    if (type(revision_id) is not str or not revision_id.strip()
            or re.fullmatch(r"[0-9a-fA-F]{64}", revision_id)):
        _refuse_binding("REVISION_INVALID")
    if type(declared_source_sha256) is not str or not re.fullmatch(r"[0-9a-f]{64}", declared_source_sha256):
        _refuse_binding("BUNDLE_SOURCE_INVALID")
    if type(declared_byte_count) is not int or declared_byte_count < 0:
        _refuse_binding("BUNDLE_SOURCE_INVALID")
    if type(declared_stream_index) is not int or isinstance(declared_stream_index, bool) or declared_stream_index < 0:
        _refuse_binding("BUNDLE_SOURCE_INVALID")
    if (not isinstance(declared_timebase, dict)
            or set(declared_timebase) != {"num", "den"}
            or type(declared_timebase["num"]) is not int
            or type(declared_timebase["den"]) is not int
            or declared_timebase["num"] <= 0 or declared_timebase["den"] <= 0):
        _refuse_binding("BUNDLE_SOURCE_INVALID")

    # The live probe binding must still describe exactly the sealed bundle.
    probe_stream_index = _dunder(probe, "selected_stream_index")
    probe_revision_id = _dunder(probe, "source_revision_id")
    probe_sha256 = _dunder(probe, "source_sha256")
    probe_byte_count = _dunder(probe, "source_byte_count")
    probe_timebase_num = _dunder(probe, "timebase_num")
    probe_timebase_den = _dunder(probe, "timebase_den")
    probe_artifact_ref = _dunder(probe, "probe_artifact_ref")
    canonical_probe_ref = _dunder(probe, "canonical_probe_artifact_ref")
    probe_digest = _dunder(probe, "probe_digest")
    if probe_revision_id != revision_id:
        _refuse_binding("REVISION_MISMATCH")
    if declared_timebase != {"num": probe_timebase_num, "den": probe_timebase_den}:
        _refuse_binding("TIMEBASE_MISMATCH")
    if declared_stream_index != probe_stream_index:
        _refuse_binding("SELECTED_STREAM_MISMATCH")
    if (not isinstance(probe_artifact_ref, str) or not probe_artifact_ref
            or declared_probe_ref != probe_artifact_ref
            or canonical_probe_ref != probe_artifact_ref):
        _refuse_binding("PROBE_REF_MISMATCH")
    if not isinstance(declared_probe_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", declared_probe_digest):
        _refuse_binding("BUNDLE_SOURCE_INVALID")
    if probe_digest != declared_probe_digest:
        _refuse_binding("PROBE_DIGEST_MISMATCH")
    try:
        canonical_probe_bytes = Path(canonical_probe_ref).read_bytes()
    except OSError:
        _refuse_binding("PROBE_ARTIFACT_UNREADABLE")
    if hashlib.sha256(canonical_probe_bytes).hexdigest() != declared_probe_digest:
        _refuse_binding("PROBE_DIGEST_MISMATCH")

    # Rehash the live source rather than trusting the prepared summary or probe.
    source_path = _dunder(probe, "source_path")
    if source_path is None:
        _refuse_binding("PREPARED_INVALID")
    source_path = Path(source_path)
    if not source_path.is_file():
        _refuse_binding("SOURCE_UNREADABLE")
    try:
        live_bytes = source_path.read_bytes()
    except OSError:
        _refuse_binding("SOURCE_UNREADABLE")
    live_sha256 = hashlib.sha256(live_bytes).hexdigest()
    if live_sha256 != declared_source_sha256 or live_sha256 != probe_sha256:
        _refuse_binding("SOURCE_SHA_MISMATCH")
    if len(live_bytes) != declared_byte_count or len(live_bytes) != probe_byte_count:
        _refuse_binding("SOURCE_BYTE_COUNT_MISMATCH")

    if not isinstance(policy, PolicyDecision):
        _refuse_binding("POLICY_INVALID")
    if (policy.decision != "ALLOW" or policy.purpose != "DISCOVER"
            or policy.effective_at_use is not True):
        _refuse_binding("POLICY_INVALID")
    if not isinstance(inventory, InventoryPayload):
        _refuse_binding("INVENTORY_INVALID")
    if inventory.policy_decision != policy:
        _refuse_binding("POLICY_REF_MISMATCH")
    if revision_id not in policy.revision_scope:
        _refuse_binding("POLICY_INVALID")

    source_records = inventory.source_records
    discovery_records = inventory.discovery_records
    revision_refs = inventory.revision_refs
    if (not isinstance(source_records, tuple) or not isinstance(discovery_records, tuple)
            or not isinstance(revision_refs, tuple) or not source_records or not discovery_records):
        _refuse_binding("INVENTORY_INVALID")
    for record in source_records:
        _validate_record(record)
    for record in discovery_records:
        _validate_record(record)
    if _recompute_inventory_digest(inventory) != inventory.inventory_digest:
        _refuse_binding("INVENTORY_DIGEST_MISMATCH")

    matching_refs = [ref for ref in revision_refs if _dunder(ref, "revision_id") == revision_id]
    if len(matching_refs) != 1:
        _refuse_binding("REVISION_MISMATCH")
    revision_ref = matching_refs[0]

    matching_sources = [
        record for record in source_records
        if record["payload"].get("revision_id") == revision_id
    ]
    if len(matching_sources) != 1:
        _refuse_binding("INVENTORY_RECORD_MISMATCH")
    source_record = matching_sources[0]["payload"]

    matching_discovery = [
        record for record in discovery_records
        if record["payload"].get("policy_decision_id") == policy.policy_decision_id
    ]
    if len(matching_discovery) != 1:
        _refuse_binding("DISCOVERY_RECORD_MISMATCH")

    if (source_record.get("content_digest") != live_sha256
            or source_record.get("locator") != str(source_path)
            or source_record.get("byte_count") != len(live_bytes)
            or source_record.get("digest_algorithm") != "sha256"):
        _refuse_binding("INVENTORY_RECORD_MISMATCH")
    if source_record.get("custody", {}).get("state") != "PRESERVED":
        _refuse_binding("CUSTODY_NOT_PRESERVED")
    if source_record.get("content_id") != _dunder(revision_ref, "content_id"):
        _refuse_binding("CONTENT_ID_MISMATCH")
    if _dunder(revision_ref, "locator") != str(source_path):
        _refuse_binding("LOCATOR_MISMATCH")
    if _dunder(revision_ref, "selected_stream_index") != declared_stream_index:
        _refuse_binding("SELECTED_STREAM_MISMATCH")

    if inventory_envelope is not None:
        if not isinstance(inventory_envelope, ArtifactEnvelope):
            _refuse_binding("ENVELOPE_INVALID")
        if (inventory_envelope.policy_decision_id != policy.policy_decision_id
                or inventory_envelope.availability_status != "AVAILABLE"
                or inventory_envelope.artifact_type != "source_manifest.json"):
            _refuse_binding("ENVELOPE_INVALID")
        if not inventory_envelope.binds({
            "records": [dict(record) for record in source_records],
            "revision_ids": [revision_id],
            "revision_refs": [
                {field: _dunder(ref, field) for field in _REVISION_REF_FIELDS}
                for ref in revision_refs
            ],
            "inventory_digest": inventory.inventory_digest,
        }):
            _refuse_binding("ENVELOPE_INVALID")

    binding = SourceBinding(
        revision_ref=revision_ref,
        source_path=source_path,
        source_sha256=live_sha256,
        inventory=inventory,
        policy_decision_ref=policy.policy_decision_id,
        custody_state="PRESERVED",
        inventory_envelope=inventory_envelope,
    )
    return order_source_bindings((binding,))[0]
