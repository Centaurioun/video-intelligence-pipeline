"""Inventory stage orchestration and atomic local publication seam."""
from __future__ import annotations

from pathlib import Path
import tempfile
import json
from typing import Any, Mapping

from gate0.canonical_json import canonical_bytes, canonical_jsonl_bytes
from gate0.inventory import InventoryPayload, SourceOccurrence, ProbeEvidence, build_inventory
from gate0.policy import PolicyDecision


def inventory(*, occurrences: tuple[SourceOccurrence, ...] | list[SourceOccurrence], probe_by_revision: Mapping[str, ProbeEvidence], authorization: PolicyDecision, output_root: Path | None = None, attempt_id: str = "attempt_inventory", selected_stream_index: int | None = None, now: str = "1970-01-01T00:00:00Z") -> "InventoryResult":
    payload = build_inventory(occurrences, probe_by_revision, authorization, selected_stream_index, now=now)
    if output_root is not None:
        output_root = Path(output_root)
        output_root.parent.mkdir(parents=True, exist_ok=True)
        # Policy is serialized first; discovery artifacts are published only
        # after all foreign-key checks have completed.
        policy_record = {"record_id": authorization.policy_decision_id, "record_type": "policy_decision", "record_schema_version": "gate0.v1", "record_digest": "", "payload": authorization.to_dict()}
        from gate0.contracts.types import record_digest
        policy_record["record_digest"] = record_digest(policy_record)
        policy_bytes = canonical_jsonl_bytes([policy_record])
        source_bytes = canonical_bytes({"records": list(payload.source_records), "revision_ids": [o.revision_id for o in occurrences]})
        auth_bytes = canonical_jsonl_bytes(payload.discovery_records)
        # Stage all files outside the destination, then rename the complete
        # set. A failed write cannot expose a partial discovery artifact set.
        with tempfile.TemporaryDirectory(prefix="gate0-inventory-", dir=output_root.parent) as staging:
            staging_path = Path(staging)
            (staging_path / "policy_decisions.jsonl").write_bytes(policy_bytes)
            (staging_path / "source_manifest.json").write_bytes(source_bytes)
            (staging_path / "discovery_authorizations.jsonl").write_bytes(auth_bytes)
            output_root.mkdir(parents=True, exist_ok=True)
            for name in ("policy_decisions.jsonl", "source_manifest.json", "discovery_authorizations.jsonl"):
                (staging_path / name).replace(output_root / name)
    return InventoryResult("SUCCEEDED", 0, attempt_id, (), (), payload)


class InventoryResult:
    def __init__(self, stage_status: str, exit_code: int, attempt_id: str, output_artifact_refs: tuple[object, ...], failure_refs: tuple[str, ...], payload: InventoryPayload):
        self.stage_status, self.exit_code, self.attempt_id = stage_status, exit_code, attempt_id
        self.output_artifact_refs, self.failure_refs, self.payload = output_artifact_refs, failure_refs, payload


def _atomic_write(path: Path, payload: bytes) -> None:
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_bytes(payload)
    temporary.replace(path)
