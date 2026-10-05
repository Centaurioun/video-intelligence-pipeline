"""Pure construction and validation for the immutable six-root G01 selection.

This module consumes caller-supplied immutable root histories. It performs no
branch, directory, Atlas, timestamp, or "latest" discovery and publishes no
files. Each history input uses the record/checkpoint structures accepted by
``g01_root_candidate_handoff.validate_history``.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator

from scripts import g01_root_candidate_handoff as handoff_core


ROOT_TASK_IDS = handoff_core.ROOT_TASK_IDS
SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas/orchestration/g01-root-selection-manifest.v1.schema.json"


class SelectionValidationError(ValueError):
    """Raised when the pinned six-root selection cannot be proven exactly."""


def canonical_json_bytes(value: Any) -> bytes:
    """Use the single canonical JSON serializer shared with Milestones B/C."""
    return handoff_core.canonical_json_bytes(value)


def canonical_json_digest(value: Any) -> str:
    return handoff_core.canonical_json_digest(value)


def parse_canonical_json(source: bytes | bytearray | memoryview | str) -> Any:
    return handoff_core.parse_canonical_json(source)


def _schema_validate(manifest: Mapping[str, Any]) -> None:
    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(
            schema, format_checker=Draft202012Validator.FORMAT_CHECKER
        ).validate(manifest)
    except Exception as exc:
        raise SelectionValidationError(
            f"selection does not satisfy frozen Draft 2020-12 schema: {exc}"
        ) from exc


def _selection_identity(selection: Mapping[str, Any], task_id: str) -> None:
    if selection.get("task_id") != task_id:
        raise SelectionValidationError(
            f"selection order/task mismatch: expected {task_id}, got {selection.get('task_id')!r}"
        )
    generation = selection.get("generation_id")
    ordinal = selection.get("generation_ordinal")
    if type(ordinal) is not int or ordinal < 1:
        raise SelectionValidationError(f"{task_id} generation_ordinal must be a positive integer")
    expected = f"g01-root-generation/{task_id}/{ordinal:08d}"
    if generation != expected:
        raise SelectionValidationError(
            f"{task_id} generation_id and generation_ordinal do not agree"
        )


def _validate_snapshot(
    selection: Mapping[str, Any],
    snapshot: Mapping[str, Any],
    task_id: str,
    approved_target_identity: str,
) -> set[str]:
    if snapshot.get("task_id") != task_id:
        raise SelectionValidationError(f"history snapshot is not for {task_id}")
    records = snapshot.get("records")
    checkpoint_chain = snapshot.get("checkpoint_chain")
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)) or not records:
        raise SelectionValidationError(f"{task_id} requires its complete non-empty pinned history")
    if not isinstance(checkpoint_chain, Sequence) or isinstance(checkpoint_chain, (str, bytes)):
        raise SelectionValidationError(f"{task_id} requires an explicit immutable checkpoint chain")
    if len(checkpoint_chain) != len(records) + 1:
        raise SelectionValidationError(f"{task_id} checkpoint chain is incomplete")

    pinned_checkpoint_ref = snapshot.get("pinned_checkpoint_ref")
    accepted_checkpoint = snapshot.get("accepted_checkpoint")
    if not isinstance(pinned_checkpoint_ref, Mapping):
        raise SelectionValidationError(f"{task_id} requires an independent immutable checkpoint pin")
    if pinned_checkpoint_ref != selection.get("controller_checkpoint_ref"):
        raise SelectionValidationError(f"{task_id} selected checkpoint differs from its independent pin")
    if checkpoint_chain[-1].get("ref") != pinned_checkpoint_ref:
        raise SelectionValidationError(f"{task_id} checkpoint pin does not match the supplied chain tail")
    if checkpoint_chain[-1].get("checkpoint") != accepted_checkpoint:
        raise SelectionValidationError(f"{task_id} accepted checkpoint is not the exact pinned chain tail")

    selected_record = records[-1]
    handoff = selected_record.get("handoff")
    selected_ref = selected_record.get("handoff_ref")
    selected_head = selected_record.get("ledger_head_sha")
    if not isinstance(handoff, Mapping) or not isinstance(selected_ref, Mapping):
        raise SelectionValidationError(f"{task_id} history tail lacks an immutable handoff record")
    if handoff.get("task_id") != task_id:
        raise SelectionValidationError(f"{task_id} history tail contains a wrong-root handoff")
    if selection.get("handoff_ref") != selected_ref:
        raise SelectionValidationError(f"{task_id} selection does not name the exact history-tail handoff")
    if selection.get("root_ledger_head_sha") != selected_head:
        raise SelectionValidationError(f"{task_id} selection does not pin the exact ledger history head")
    if selection.get("artifact_revision") != selected_ref.get("source_revision"):
        raise SelectionValidationError(f"{task_id} artifact_revision differs from the immutable handoff revision")
    if selection.get("artifact_revision") != selected_head:
        raise SelectionValidationError(f"{task_id} artifact revision is not the resulting ledger-head commit")
    if selection.get("generation_id") != handoff.get("generation_id") or selection.get("generation_ordinal") != handoff.get("generation_ordinal"):
        raise SelectionValidationError(f"{task_id} selection generation differs from the history-tail handoff")
    if handoff.get("stale_base", {}).get("target_identity") != approved_target_identity:
        raise SelectionValidationError(f"{task_id} handoff does not bind the common approved target identity")
    # Historical stale-base evidence is authenticated by validate_history and is
    # interpreted only with the frozen exact-equality rule; no mutable target is read.

    try:
        handoff_core.validate_history(
            task_id,
            records,
            accepted_checkpoint=accepted_checkpoint,
            checkpoint_chain=checkpoint_chain,
            pinned_checkpoint_ref=pinned_checkpoint_ref,
            repositories=snapshot.get("repositories"),
            candidate_repository=snapshot.get("candidate_repository"),
        )
    except handoff_core.HandoffValidationError as exc:
        raise SelectionValidationError(f"{task_id} complete history validation failed: {exc}") from exc

    generation_ids: set[str] = set()
    for record in records:
        item = record["handoff"]
        generation_id = item["generation_id"]
        if generation_id in generation_ids:
            raise SelectionValidationError(f"{task_id} history reuses generation ID {generation_id}")
        generation_ids.add(generation_id)
    return generation_ids


def _validate_explicit_inputs(
    selections: Sequence[Mapping[str, Any]],
    histories: Sequence[Mapping[str, Any]],
    *,
    approved_target_identity: str,
) -> None:
    if not isinstance(selections, Sequence) or isinstance(selections, (str, bytes)):
        raise SelectionValidationError("six explicit selection entries are required")
    if not isinstance(histories, Sequence) or isinstance(histories, (str, bytes)):
        raise SelectionValidationError("six explicit pinned root histories are required")
    if len(selections) != len(ROOT_TASK_IDS):
        raise SelectionValidationError("selection must contain exactly six root entries")
    if len(histories) != len(ROOT_TASK_IDS):
        raise SelectionValidationError("exactly six pinned root histories are required")
    if not isinstance(approved_target_identity, str) or not approved_target_identity:
        raise SelectionValidationError("an explicit approved integration-target identity is required")

    task_ids = [entry.get("task_id") if isinstance(entry, Mapping) else None for entry in selections]
    if tuple(task_ids) != ROOT_TASK_IDS:
        raise SelectionValidationError(
            f"root selection must preserve the mandatory order {ROOT_TASK_IDS!r}; got {task_ids!r}"
        )
    history_tasks = [entry.get("task_id") if isinstance(entry, Mapping) else None for entry in histories]
    if tuple(history_tasks) != ROOT_TASK_IDS:
        raise SelectionValidationError(
            f"root histories must preserve the mandatory order {ROOT_TASK_IDS!r}; got {history_tasks!r}"
        )

    global_generation_ids: set[str] = set()
    for task_id, selection, snapshot in zip(ROOT_TASK_IDS, selections, histories, strict=True):
        _selection_identity(selection, task_id)
        ids = _validate_snapshot(selection, snapshot, task_id, approved_target_identity)
        overlap = global_generation_ids.intersection(ids)
        if overlap:
            raise SelectionValidationError(
                f"generation IDs must be globally unique across all six histories: {sorted(overlap)!r}"
            )
        global_generation_ids.update(ids)


def build_selection_manifest(
    selections: Sequence[Mapping[str, Any]],
    *,
    histories: Sequence[Mapping[str, Any]],
    approved_target_identity: str,
    created_by: str,
    created_at: str,
    repository_revision: str,
) -> dict[str, Any]:
    """Validate explicit immutable root inputs and construct the frozen manifest.

    ``histories`` must contain each root's complete handoff records, complete
    controller checkpoint chain, independently obtained accepted-checkpoint pin,
    evidence repositories, and candidate repository. History extent is the
    caller-pinned ``root_ledger_head_sha``; symbolic branch names are unsupported.
    """
    try:
        _validate_explicit_inputs(
            selections, histories, approved_target_identity=approved_target_identity
        )
        manifest = {
            "schema_version": "g01-root-selection-manifest.v1",
            "artifact_kind": "G01_ROOT_SELECTION_MANIFEST",
            "created_by": created_by,
            "created_at": created_at,
            "repository_revision": repository_revision,
            "selections": [copy.deepcopy(dict(entry)) for entry in selections],
        }
        _schema_validate(manifest)
        canonical_json_bytes(manifest)
        return manifest
    except SelectionValidationError:
        raise
    except (handoff_core.HandoffValidationError, KeyError, TypeError, ValueError) as exc:
        raise SelectionValidationError(str(exc)) from exc


def validate_selection_manifest(
    manifest: Mapping[str, Any],
    *,
    histories: Sequence[Mapping[str, Any]],
    approved_target_identity: str,
) -> None:
    """Validate an existing immutable manifest against its exact pinned inputs."""
    try:
        _schema_validate(manifest)
        selections = manifest["selections"]
        _validate_explicit_inputs(
            selections, histories, approved_target_identity=approved_target_identity
        )
        canonical_json_bytes(manifest)
    except SelectionValidationError:
        raise
    except (handoff_core.HandoffValidationError, KeyError, TypeError, ValueError) as exc:
        raise SelectionValidationError(str(exc)) from exc


def selection_manifest_bytes(manifest: Mapping[str, Any]) -> bytes:
    """Serialize a validated manifest canonically without a trailing newline."""
    _schema_validate(manifest)
    _validate_manifest_semantics(manifest)
    return canonical_json_bytes(manifest)


def _validate_manifest_semantics(manifest: Mapping[str, Any]) -> None:
    selections = manifest.get("selections")
    if not isinstance(selections, Sequence) or isinstance(selections, (str, bytes)):
        raise SelectionValidationError("selection manifest requires an ordered selection array")
    if len(selections) != 6 or tuple(item.get("task_id") for item in selections) != ROOT_TASK_IDS:
        raise SelectionValidationError("selection manifest must contain exactly the six ordered G01 roots")
    seen: set[str] = set()
    for task_id, item in zip(ROOT_TASK_IDS, selections, strict=True):
        _selection_identity(item, task_id)
        if item["generation_id"] in seen:
            raise SelectionValidationError("generation IDs must be globally unique across selected roots")
        seen.add(item["generation_id"])
        if item["artifact_revision"] != item["handoff_ref"]["source_revision"]:
            raise SelectionValidationError(f"{task_id} artifact revision differs from its handoff source revision")
        if item["root_ledger_head_sha"] != item["handoff_ref"]["source_revision"]:
            raise SelectionValidationError(f"{task_id} ledger head differs from its handoff source revision")


def parse_selection_manifest(source: bytes | bytearray | memoryview | str) -> dict[str, Any]:
    """Parse only canonical UTF-8 JSON that conforms to the frozen manifest."""
    try:
        manifest = parse_canonical_json(source)
        if not isinstance(manifest, dict):
            raise SelectionValidationError("selection manifest must be a JSON object")
        _schema_validate(manifest)
        _validate_manifest_semantics(manifest)
        return manifest
    except SelectionValidationError:
        raise
    except (handoff_core.HandoffValidationError, TypeError, ValueError) as exc:
        raise SelectionValidationError(str(exc)) from exc


def selection_manifest_digest(manifest: Mapping[str, Any]) -> str:
    return hashlib.sha256(selection_manifest_bytes(manifest)).hexdigest()
