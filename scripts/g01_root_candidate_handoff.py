"""Validation and serialized publication mechanics for immutable G01 handoffs."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator


ROOT_TASK_IDS = ("H3-A07", "H3-B05", "H3-C05", "H3-D05", "H3-E05", "H3-F03")
_GENERATION = re.compile(r"g01-root-generation/(H3-(?:A07|B05|C05|D05|E05|F03))/([0-9]{8})\Z")
_GIT_ID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas/orchestration/g01-root-candidate-handoff.v1.schema.json"


class HandoffValidationError(ValueError):
    """Raised when an immutable handoff or its history cannot be proven."""


class HandoffPublicationError(HandoffValidationError):
    """Raised when an append-only publication cannot be completed safely."""


class HandoffLockError(HandoffPublicationError):
    """Raised when a per-root publication lock already exists or is malformed."""


def _reject_constant(value: str) -> None:
    raise HandoffValidationError(f"non-JSON numeric constant: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise HandoffValidationError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _validate_json_value(value: Any, path: str = "$") -> None:
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise HandoffValidationError(f"non-finite number at {path}")
        return
    if type(value) is list:
        for index, child in enumerate(value):
            _validate_json_value(child, f"{path}[{index}]")
        return
    if type(value) is dict:
        for key, child in value.items():
            if type(key) is not str:
                raise HandoffValidationError(f"non-string object key at {path}")
            _validate_json_value(child, f"{path}.{key}")
        return
    raise HandoffValidationError(f"non-JSON value {type(value).__name__} at {path}")


def canonical_json_bytes(value: Any) -> bytes:
    """Return the approved UTF-8 canonical JSON representation, without LF."""
    _validate_json_value(value)
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise HandoffValidationError(f"value cannot be serialized as canonical JSON: {exc}") from exc


def canonical_json_digest(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def parse_canonical_json(source: bytes | bytearray | memoryview | str) -> Any:
    """Parse JSON while refusing duplicate keys and any non-canonical source bytes."""
    if isinstance(source, str):
        try:
            raw = source.encode("utf-8", errors="strict")
        except UnicodeEncodeError as exc:
            raise HandoffValidationError("source is not valid UTF-8") from exc
    elif isinstance(source, (bytes, bytearray, memoryview)):
        raw = bytes(source)
    else:
        raise HandoffValidationError("canonical JSON source must be bytes or text")
    try:
        text = raw.decode("utf-8", errors="strict")
        value = json.loads(text, parse_constant=_reject_constant, object_pairs_hook=_unique_object)
    except HandoffValidationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise HandoffValidationError(f"invalid JSON source: {exc}") from exc
    _validate_json_value(value)
    if canonical_json_bytes(value) != raw:
        raise HandoffValidationError("source bytes are valid JSON but are not canonical")
    return value


def _git(repo: str | Path, *args: str, binary: bool = False) -> str | bytes:
    try:
        result = subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise HandoffValidationError(f"local Git resolution failed ({' '.join(args)}): {exc}") from exc
    if binary:
        return result.stdout
    try:
        return result.stdout.decode("ascii").strip()
    except UnicodeDecodeError as exc:
        raise HandoffValidationError("Git returned a non-ASCII object identifier") from exc


def _full_object(repo: str | Path, object_id: str, expected_type: str) -> str:
    if type(object_id) is not str or not _GIT_ID.fullmatch(object_id):
        raise HandoffValidationError(f"expected a full immutable Git object ID, got {object_id!r}")
    actual_type = _git(repo, "cat-file", "-t", object_id)
    if actual_type != expected_type:
        raise HandoffValidationError(f"Git object {object_id} has type {actual_type}, expected {expected_type}")
    actual_id = _git(repo, "rev-parse", "--verify", "--end-of-options", object_id)
    if actual_id != object_id:
        raise HandoffValidationError(f"Git object ID did not resolve exactly: {object_id}")
    return actual_id


def _commit_path_blob(repo: str | Path, revision: str, path: str) -> str:
    _full_object(repo, revision, "commit")
    if not path or path.startswith("/") or "\\" in path or any(part in ("", ".", "..") for part in path.split("/")):
        raise HandoffValidationError(f"not a normalized repository-relative path: {path!r}")
    value = _git(repo, "rev-parse", "--verify", "--end-of-options", f"{revision}:{path}")
    return _full_object(repo, value, "blob")


def resolve_evidence_ref(ref: Mapping[str, Any], repositories: Mapping[str, str | Path]) -> bytes:
    """Resolve a schema-shaped immutable ref from a local repo keyed by identity.

    source_revision must be a full commit in that source repository, and the
    named path in that commit must resolve to locator.object_id as a blob.  The
    blob bytes must match the ref SHA-256.  No branch, tag, URL, or network lookup
    is used.
    """
    try:
        locator = ref["locator"]
        identity = ref["source_identity"]
        revision = ref["source_revision"]
        declared_oid = locator["object_id"]
        path = locator["path"]
        declared_digest = ref["sha256"]
    except (KeyError, TypeError) as exc:
        raise HandoffValidationError("malformed immutable evidence ref") from exc
    if locator.get("type") not in ("GIT_BLOB", "REPOSITORY_ARTIFACT"):
        raise HandoffValidationError("unsupported immutable locator type")
    if type(identity) is not str or identity not in repositories:
        raise HandoffValidationError(f"immutable source identity is not locally resolvable: {identity!r}")
    if type(declared_digest) is not str or not _SHA256.fullmatch(declared_digest):
        raise HandoffValidationError("malformed evidence SHA-256")
    repo = repositories[identity]
    found_blob = _commit_path_blob(repo, revision, path)
    if found_blob != declared_oid:
        raise HandoffValidationError("immutable locator object_id does not match the named path at source_revision")
    content = _git(repo, "cat-file", "blob", declared_oid, binary=True)
    assert isinstance(content, bytes)
    if hashlib.sha256(content).hexdigest() != declared_digest:
        raise HandoffValidationError("immutable evidence SHA-256 mismatch")
    return content


def _schema_validate(document: Mapping[str, Any]) -> None:
    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(document)
    except Exception as exc:
        if isinstance(exc, HandoffValidationError):
            raise
        raise HandoffValidationError(f"handoff does not satisfy frozen Draft 2020-12 schema: {exc}") from exc


def validate_generation_identity(document: Mapping[str, Any]) -> tuple[str, int]:
    try:
        task = document["task_id"]
        generation = document["generation_id"]
        ordinal = document["generation_ordinal"]
    except (KeyError, TypeError) as exc:
        raise HandoffValidationError("missing task/generation identity") from exc
    if type(task) is not str or task not in ROOT_TASK_IDS:
        raise HandoffValidationError(f"task_id is outside the frozen G01 root set: {task!r}")
    if type(ordinal) is not int or ordinal <= 0:
        raise HandoffValidationError("generation_ordinal must be a positive JSON integer (boolean is not an integer here)")
    match = _GENERATION.fullmatch(generation) if type(generation) is str else None
    if not match:
        raise HandoffValidationError("generation_id does not have the exact G01 task/8-digit ordinal form")
    if match.group(1) != task or int(match.group(2)) != ordinal:
        raise HandoffValidationError("task_id, generation_id task, and generation_ordinal do not agree")
    return task, ordinal


def _sorted_unique(values: Sequence[Any], key, description: str) -> None:
    keys = [key(value) for value in values]
    if keys != sorted(keys):
        raise HandoffValidationError(f"{description} are not in required ascending order")
    if len(keys) != len(set(keys)):
        raise HandoffValidationError(f"{description} contain a repeated stable ID")


def validate_stale_base(document: Mapping[str, Any]) -> str:
    stale = document["stale_base"]
    expected = "CURRENT" if document["base_sha"] == stale["compared_integration_head_sha"] else "STALE"
    if stale["comparison_procedure"] != "EXACT_SHA_EQUALITY" or stale["status"] != expected:
        raise HandoffValidationError("stale_base status must be derived only from exact SHA equality")
    return expected


def validate_contract_snapshots(document: Mapping[str, Any]) -> None:
    for side in ("consumed", "produced"):
        normalized = document[f"{side}_contracts"]
        snapshot = document["contract_snapshot_refs"][side]["contracts"]
        _sorted_unique(normalized, lambda item: item["contract_id"], f"{side} contract IDs")
        _sorted_unique(snapshot, lambda item: item["contract_id"], f"{side} snapshot contract IDs")
        if snapshot != normalized:
            raise HandoffValidationError(f"{side} contract snapshot is not exactly equal to the handoff contracts")


def validate_handoff_semantics(document: Mapping[str, Any]) -> None:
    task, ordinal = validate_generation_identity(document)
    review = document["feature_review"]
    if (review["candidate_sha"], review["tree_sha"], review["generation_id"]) != (document["candidate_sha"], document["tree_sha"], document["generation_id"]):
        raise HandoffValidationError("feature review does not bind the exact candidate/tree/generation")
    if review["status"] not in ("PASS", "NEEDS_WORK", "PENDING", "NOT_OBSERVED"):
        raise HandoffValidationError("unsupported feature-review status")
    validate_stale_base(document)
    validate_contract_snapshots(document)
    _sorted_unique(document["problems"], lambda item: item["problem_id"], "problem IDs")
    _sorted_unique(document["deltas"], lambda item: item["delta_id"], "delta IDs")
    paths = document["changed_paths"]
    if paths != sorted(paths) or len(paths) != len(set(paths)):
        raise HandoffValidationError("changed_paths must be unique and strictly ascending")
    ref_key = lambda ref: (ref["locator"]["object_id"], ref["locator"]["path"], ref["source_identity"], ref["source_revision"], ref["sha256"])
    for field in ("terminal_receipt_refs", "evidence_refs"):
        refs = document[field]
        keys = [ref_key(ref) for ref in refs]
        if keys != sorted(keys) or len(keys) != len(set(keys)):
            raise HandoffValidationError(f"{field} must be unique and sorted by the frozen immutable-ref key")
    action = document["allowed_mechanical_action"]
    if isinstance(action, Mapping):
        if action["paths"] != sorted(action["paths"]) or len(action["paths"]) != len(set(action["paths"])):
            raise HandoffValidationError("mechanical-action paths must be unique and sorted")
        for field in ("input_refs", "supporting_evidence_refs"):
            keys = [ref_key(ref) for ref in action[field]]
            if keys != sorted(keys) or len(keys) != len(set(keys)):
                raise HandoffValidationError(f"mechanical-action {field} must be unique and sorted")
        output_paths = [item["path"] for item in action["expected_output_digests"]]
        if output_paths != sorted(output_paths) or len(output_paths) != len(set(output_paths)):
            raise HandoffValidationError("mechanical-action outputs must be unique and sorted by path")
    if ordinal == 1:
        if document["prior_ledger_head_sha"] is not None or document["supersedes"] is not None:
            raise HandoffValidationError("generation 1 must be the genesis record")
        if document["history"] != {"prior_generation_id": None, "prior_handoff_ref": None, "supersession_reason": None}:
            raise HandoffValidationError("generation 1 history fields must use exact genesis null semantics")
    else:
        expected_prior = f"g01-root-generation/{task}/{ordinal - 1:08d}"
        if document["history"]["prior_generation_id"] != expected_prior:
            raise HandoffValidationError("history does not name the exact immediate same-root predecessor")
        if document["history"]["prior_handoff_ref"] != document["supersedes"]:
            raise HandoffValidationError("prior_handoff_ref and supersedes must be the exact same immutable ref")
        if not document["prior_ledger_head_sha"]:
            raise HandoffValidationError("later generations require the exact prior ledger head")


def verify_candidate_identity(document: Mapping[str, Any], repository: str | Path) -> list[str]:
    candidate = _full_object(repository, document["candidate_sha"], "commit")
    base = _full_object(repository, document["base_sha"], "commit")
    ancestry = subprocess.run(["git", "-C", str(repository), "merge-base", "--is-ancestor", base, candidate], capture_output=True)
    if ancestry.returncode != 0:
        raise HandoffValidationError("declared base commit is not an ancestor of candidate commit")
    actual_tree = _git(repository, "rev-parse", "--verify", "--end-of-options", f"{candidate}^{{tree}}")
    _full_object(repository, actual_tree, "tree")
    if actual_tree != document["tree_sha"]:
        raise HandoffValidationError("candidate commit tree differs from declared tree_sha")
    try:
        output = _git(repository, "diff", "--name-only", "--no-renames", "-z", base, candidate, binary=True)
        actual_paths = output.decode("utf-8", errors="strict").rstrip("\x00").split("\x00") if output else []
    except UnicodeDecodeError as exc:
        raise HandoffValidationError("candidate changed path is not valid UTF-8") from exc
    if actual_paths != sorted(actual_paths) or len(actual_paths) != len(set(actual_paths)):
        raise HandoffValidationError("Git returned an unexpected changed-path sequence")
    declared = document["changed_paths"]
    if declared != sorted(declared) or len(declared) != len(set(declared)):
        raise HandoffValidationError("changed_paths must be unique and strictly ascending")
    if declared != actual_paths:
        raise HandoffValidationError(f"changed_paths differ from verified Git relationship: declared={declared!r}, actual={actual_paths!r}")
    return actual_paths


def _all_refs(value: Any):
    if type(value) is dict:
        if {"locator", "source_identity", "source_revision", "sha256"}.issubset(value):
            yield value
        else:
            for child in value.values():
                yield from _all_refs(child)
    elif type(value) is list:
        for child in value:
            yield from _all_refs(child)


def _json_evidence(ref: Mapping[str, Any], repositories: Mapping[str, str | Path]) -> tuple[dict[str, Any], bytes]:
    raw = resolve_evidence_ref(ref, repositories)
    try:
        value = json.loads(raw.decode("utf-8"), parse_constant=_reject_constant, object_pairs_hook=_unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HandoffValidationError(f"referenced evidence is not valid UTF-8 JSON: {exc}") from exc
    if type(value) is not dict:
        raise HandoffValidationError("referenced semantic evidence must be a JSON object")
    return value, raw


def _scope_matches(value: Mapping[str, Any], task_id: str, generation_id: str, label: str) -> None:
    embedded_task = value.get("task_id", value.get("root_task_id"))
    if embedded_task != task_id or ("task_id" in value and "root_task_id" in value and value["task_id"] != value["root_task_id"]):
        raise HandoffValidationError(f"{label} evidence has the wrong root/task scope")
    if "generation_id" in value and value["generation_id"] != generation_id:
        raise HandoffValidationError(f"{label} evidence has the wrong generation scope")


def _validate_embedded_evidence(document: Mapping[str, Any], repositories: Mapping[str, str | Path]) -> None:
    task, _ = validate_generation_identity(document)
    generation = document["generation_id"]
    stale, _ = _json_evidence(document["stale_base"]["evidence_ref"], repositories)
    _scope_matches(stale, task, generation, "stale-base")
    expected_stale = {"task_id": task, "generation_id": generation, "target_identity": document["stale_base"]["target_identity"], "base_sha": document["base_sha"], "compared_integration_head_sha": document["stale_base"]["compared_integration_head_sha"], "comparison_procedure": document["stale_base"]["comparison_procedure"], "status": document["stale_base"]["status"]}
    _match_embedded(stale, expected_stale, "stale-base")

    review, review_raw = _json_evidence(document["feature_review"]["ref"], repositories)
    _scope_matches(review, task, generation, "feature-review")
    expected_review = {"task_id": task, "generation_id": generation, "candidate_sha": document["candidate_sha"], "tree_sha": document["tree_sha"], "status": document["feature_review"]["status"]}
    _match_embedded(review, expected_review, "feature-review")
    if hashlib.sha256(review_raw).hexdigest() != document["feature_review"]["sha256"] or document["feature_review"]["sha256"] != document["feature_review"]["ref"]["sha256"]:
        raise HandoffValidationError("feature-review content digest mismatch")

    for side in ("consumed", "produced"):
        snap_ref = document["contract_snapshot_refs"][side]["snapshot_ref"]
        snapshot, _ = _json_evidence(snap_ref, repositories)
        _scope_matches(snapshot, task, generation, f"{side} contract snapshot")
        if snapshot.get("contracts") != document[f"{side}_contracts"]:
            raise HandoffValidationError(f"{side} contract snapshot evidence differs from the enclosing handoff")

    problems_expected = []
    for item in document["problems"]:
        if item["sha256"] != item["ref"]["sha256"]:
            raise HandoffValidationError("Problem entry and immutable ref digests differ")
        value, raw = _json_evidence(item["ref"], repositories)
        _scope_matches(value, task, generation, "Problem")
        if value.get("problem_id") != item["problem_id"] or hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise HandoffValidationError("Problem stable ID or exact-byte digest mismatch")
        problems_expected.append({"problem_id": item["problem_id"], "sha256": item["sha256"]})
    deltas_expected = []
    for item in document["deltas"]:
        if item["sha256"] != item["ref"]["sha256"]:
            raise HandoffValidationError("delta entry and immutable ref digests differ")
        value, raw = _json_evidence(item["ref"], repositories)
        _scope_matches(value, task, generation, "delta")
        if value.get("delta_id") != item["delta_id"] or hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise HandoffValidationError("delta stable ID or exact-byte digest mismatch")
        deltas_expected.append({"delta_id": item["delta_id"], "sha256": item["sha256"]})
    inventory, _ = _json_evidence(document["problem_delta_inventory_ref"], repositories)
    _scope_matches(inventory, task, generation, "Problem/delta inventory")
    if inventory.get("problems") != problems_expected or inventory.get("deltas") != deltas_expected:
        raise HandoffValidationError("Problem/delta inventory does not prove the complete exact inventory (including empty sets)")

    checkpoint, _ = _json_evidence(document["prior_publication_checkpoint_ref"], repositories)
    if checkpoint.get("task_id", checkpoint.get("root_task_id")) != task:
        raise HandoffValidationError("controller checkpoint is for a different root")
    ordinal = document["generation_ordinal"]
    if ordinal == 1:
        _validate_empty_checkpoint(checkpoint, task)
    else:
        if checkpoint.get("generation_id") != document["history"]["prior_generation_id"]:
            raise HandoffValidationError("prior controller checkpoint is not for the immediate predecessor")
        if checkpoint.get("root_ledger_head_sha") != document["prior_ledger_head_sha"]:
            raise HandoffValidationError("prior controller checkpoint ledger head disagrees with the handoff")
        previous_handoff = _prior_handoff(document, repositories)
        if checkpoint.get("candidate_sha") != previous_handoff.get("candidate_sha"):
            raise HandoffValidationError("prior controller checkpoint candidate identity disagrees with predecessor")
        if checkpoint.get("tree_sha") != previous_handoff.get("tree_sha"):
            raise HandoffValidationError("prior controller checkpoint tree identity disagrees with predecessor")
        if checkpoint.get("handoff_commit_sha") != document["prior_ledger_head_sha"]:
            raise HandoffValidationError("prior controller checkpoint does not bind its exact accepted handoff commit")


def _match_embedded(actual: Mapping[str, Any], expected: Mapping[str, Any], label: str) -> None:
    for key, value in expected.items():
        if actual.get(key) != value:
            raise HandoffValidationError(f"{label} evidence field {key!r} does not bind the enclosing handoff")


def _validate_empty_checkpoint(checkpoint: Mapping[str, Any], task_id: str) -> None:
    if checkpoint.get("task_id", checkpoint.get("root_task_id")) != task_id:
        raise HandoffValidationError("empty-history checkpoint is for a different root")
    if checkpoint.get("history_state") != "EMPTY" or any(checkpoint.get(key) is not None for key in ("generation_id", "candidate_sha", "tree_sha", "handoff_commit_sha", "root_ledger_head_sha")):
        raise HandoffValidationError("generation 1 requires an explicit immutable empty-history checkpoint")


def _prior_handoff(document: Mapping[str, Any], repositories: Mapping[str, str | Path]) -> Mapping[str, Any]:
    """Resolve and schema-validate the exact predecessor handoff bytes."""
    prior = document["history"]["prior_handoff_ref"]
    previous, raw = _json_evidence(prior, repositories)
    if parse_canonical_json(raw) != previous:
        raise HandoffValidationError("predecessor handoff bytes are not canonical")
    _schema_validate(previous)
    validate_handoff_semantics(previous)
    return previous


def validate_handoff(
    document: Mapping[str, Any],
    source_bytes: bytes,
    repositories: Mapping[str, str | Path],
    *,
    history: Sequence[Mapping[str, Any]],
    checkpoint_chain: Sequence[Mapping[str, Any]],
    pinned_checkpoint_ref: Mapping[str, Any],
    candidate_repository: str | Path,
) -> None:
    """Validate canonical handoff bytes, frozen schema, evidence, and full history."""
    parsed = parse_canonical_json(source_bytes)
    if parsed != document:
        raise HandoffValidationError("parsed source bytes are not the supplied handoff object")
    _schema_validate(document)
    validate_handoff_semantics(document)
    verify_candidate_identity(document, candidate_repository)
    refs = {canonical_json_bytes(ref) for ref in _all_refs(document)}
    for raw_ref in refs:
        ref = json.loads(raw_ref)
        content = resolve_evidence_ref(ref, repositories)
        if hashlib.sha256(content).hexdigest() != ref["sha256"]:
            raise HandoffValidationError("referenced source bytes failed digest verification")
    _validate_embedded_evidence(document, repositories)
    accepted = checkpoint_chain[-1].get("checkpoint") if checkpoint_chain else None
    validate_history(document["task_id"], history, accepted_checkpoint=accepted, checkpoint_chain=checkpoint_chain, pinned_checkpoint_ref=pinned_checkpoint_ref, repositories=repositories, candidate_repository=candidate_repository)


def empty_checkpoint(task_id: str) -> dict[str, Any]:
    if task_id not in ROOT_TASK_IDS:
        raise HandoffValidationError("unknown root task for empty-history checkpoint")
    return {"task_id": task_id, "history_state": "EMPTY", "generation_id": None, "candidate_sha": None, "tree_sha": None, "handoff_commit_sha": None, "root_ledger_head_sha": None}


def _record_parts(record: Mapping[str, Any]) -> tuple[Mapping[str, Any], bytes, str, Mapping[str, Any] | None]:
    handoff = record.get("handoff")
    raw = record.get("bytes")
    ledger_head = record.get("ledger_head_sha")
    ref = record.get("handoff_ref")
    if not isinstance(handoff, Mapping) or not isinstance(raw, (bytes, bytearray)) or type(ledger_head) is not str or not _GIT_ID.fullmatch(ledger_head):
        raise HandoffValidationError("history record is missing handoff bytes or exact resulting ledger head")
    if ref is not None and not isinstance(ref, Mapping):
        raise HandoffValidationError("history handoff_ref must be an immutable ref")
    return handoff, bytes(raw), ledger_head, ref


def _validate_checkpoint_document(checkpoint: Mapping[str, Any], task: str, record: Mapping[str, Any] | None, prior_checkpoint_ref: Mapping[str, Any] | None = None) -> None:
    if record is None:
        _validate_empty_checkpoint(checkpoint, task)
        return
    handoff, raw, head, _ = _record_parts(record)
    expected = {"task_id": task, "generation_id": handoff["generation_id"], "candidate_sha": handoff["candidate_sha"], "tree_sha": handoff["tree_sha"], "root_ledger_head_sha": head}
    if checkpoint.get("history_state") == "EMPTY":
        raise HandoffValidationError("non-empty history cannot be rolled back to an empty checkpoint")
    _match_embedded(checkpoint, expected, "controller checkpoint")
    if checkpoint.get("handoff_commit_sha") != handoff.get("handoff_commit_sha", head):
        raise HandoffValidationError("controller checkpoint handoff commit does not bind the accepted handoff")
    if checkpoint.get("handoff_digest") != hashlib.sha256(raw).hexdigest():
        raise HandoffValidationError("controller checkpoint handoff digest does not bind exact accepted handoff bytes")
    expected_prior_history_head = handoff.get("prior_ledger_head_sha")
    if checkpoint.get("prior_history_head_sha") != expected_prior_history_head:
        raise HandoffValidationError("controller checkpoint prior history head does not bind the immediate preceding ledger head")
    if prior_checkpoint_ref is not None and checkpoint.get("prior_checkpoint_identity") != canonical_json_digest(prior_checkpoint_ref):
        raise HandoffValidationError("controller checkpoint prior checkpoint identity does not bind preceding checkpoint")


def validate_history(
    task_id: str,
    records: Sequence[Mapping[str, Any]],
    *,
    accepted_checkpoint: Mapping[str, Any] | None,
    checkpoint_chain: Sequence[Mapping[str, Any]] | None = None,
    pinned_checkpoint_ref: Mapping[str, Any] | None = None,
    repositories: Mapping[str, str | Path] | None = None,
    candidate_repository: str | Path | None = None,
) -> None:
    """Validate the complete one-based history and independent accepted checkpoint.

    Each record is {handoff, bytes, ledger_head_sha, handoff_ref}. A checkpoint
    chain is [empty-checkpoint, checkpoint-after-generation-1, ...]. The caller
    must obtain pinned_checkpoint_ref from trusted controller state independently
    of this proposed chain; the chain tail must match it. Each handoff's prior
    checkpoint ref must name the exact preceding entry.
    """
    if task_id not in ROOT_TASK_IDS:
        raise HandoffValidationError("history root is outside the frozen G01 set")
    chain = list(checkpoint_chain or [])
    if repositories is None or candidate_repository is None:
        raise HandoffValidationError("history validation requires immutable evidence repositories and candidate repository")
    if not chain:
        raise HandoffValidationError("complete immutable controller checkpoint chain is required")
    if not isinstance(pinned_checkpoint_ref, Mapping):
        raise HandoffValidationError("an external immutable accepted-checkpoint pin is required")
    if chain[-1].get("ref") != pinned_checkpoint_ref:
        raise HandoffValidationError("checkpoint chain tail does not match the externally pinned accepted checkpoint")
    if not records:
        if accepted_checkpoint is None or len(chain) != 1:
            raise HandoffValidationError("empty history requires its exact pinned genesis checkpoint")
        _validate_empty_checkpoint(accepted_checkpoint, task_id)
        if chain[0].get("checkpoint") != accepted_checkpoint:
            raise HandoffValidationError("history rollback or checkpoint chain mismatch")
        ref = chain[0].get("ref")
        if not isinstance(ref, Mapping):
            raise HandoffValidationError("empty-history checkpoint lacks an immutable evidence ref")
        raw = resolve_evidence_ref(ref, repositories)
        if parse_canonical_json(raw) != accepted_checkpoint:
            raise HandoffValidationError("empty-history checkpoint bytes differ from pinned content")
        return
    if chain and len(chain) != len(records) + 1:
        raise HandoffValidationError("checkpoint chain is incomplete or contains hidden history")
    if chain:
        empty = chain[0].get("checkpoint")
        if not isinstance(empty, Mapping):
            raise HandoffValidationError("checkpoint chain lacks its explicit empty-history genesis")
        _validate_empty_checkpoint(empty, task_id)
        checkpoint_repository_identity = None
        checkpoint_previous_revision = None
        for checkpoint_record in chain:
            ref = checkpoint_record.get("ref")
            checkpoint = checkpoint_record.get("checkpoint")
            if not isinstance(ref, Mapping) or not isinstance(checkpoint, Mapping):
                raise HandoffValidationError("checkpoint chain entry lacks immutable ref or checkpoint object")
            raw = resolve_evidence_ref(ref, repositories)
            if parse_canonical_json(raw) != checkpoint:
                raise HandoffValidationError("checkpoint chain object differs from exact referenced bytes")
            identity = ref["source_identity"]
            revision = ref["source_revision"]
            if checkpoint_repository_identity is None:
                checkpoint_repository_identity = identity
            elif identity != checkpoint_repository_identity:
                raise HandoffValidationError("controller checkpoint chain changes immutable source identity")
            _full_object(repositories[identity], revision, "commit")
            if checkpoint_previous_revision is not None:
                ancestry = subprocess.run(["git", "-C", str(repositories[identity]), "merge-base", "--is-ancestor", checkpoint_previous_revision, revision], capture_output=True)
                if ancestry.returncode != 0:
                    raise HandoffValidationError("controller checkpoint chain is rolled back or divergent")
            checkpoint_previous_revision = revision
    previous: Mapping[str, Any] | None = None
    previous_ref: Mapping[str, Any] | None = None
    seen_ids: set[str] = set()
    children: dict[str, str] = {}
    for expected_ordinal, record in enumerate(records, 1):
        handoff, raw, ledger_head, handoff_ref = _record_parts(record)
        if not isinstance(handoff_ref, Mapping):
            raise HandoffValidationError("each accepted generation requires its immutable handoff ref")
        resolved_handoff, resolved_bytes = _json_evidence(handoff_ref, repositories)
        if resolved_bytes != raw or resolved_handoff != handoff:
            raise HandoffValidationError("accepted handoff bytes do not match their immutable ledger ref")
        if handoff_ref["source_revision"] != ledger_head:
            raise HandoffValidationError("handoff source revision is not the exact resulting root ledger head")
        _full_object(candidate_repository, ledger_head, "commit")
        verify_candidate_identity(handoff, candidate_repository)
        canonical_path = f"g01-root-generation/{task_id}/{expected_ordinal:08d}/handoff.json"
        if handoff_ref.get("locator", {}).get("path") != canonical_path:
            raise HandoffValidationError("accepted handoff ref does not use its canonical generation ledger path")
        direct_parent = _git(candidate_repository, "rev-parse", f"{ledger_head}^")
        if direct_parent != handoff["candidate_sha"]:
            raise HandoffValidationError("accepted handoff ledger commit is not the direct child of its exact candidate")
        if previous is not None:
            previous_head = _record_parts(records[expected_ordinal - 2])[2]
            ancestry = subprocess.run(["git", "-C", str(candidate_repository), "merge-base", "--is-ancestor", previous_head, ledger_head], capture_output=True)
            if ancestry.returncode != 0:
                raise HandoffValidationError("root ledger history is rolled back or divergent")
        if parse_canonical_json(raw) != handoff:
            raise HandoffValidationError("history contains noncanonical or substituted handoff bytes")
        _schema_validate(handoff)
        validate_handoff_semantics(handoff)
        for evidence_ref in _all_refs(handoff):
            resolve_evidence_ref(evidence_ref, repositories)
        _validate_embedded_evidence(handoff, repositories)
        if handoff["task_id"] != task_id or handoff["generation_ordinal"] != expected_ordinal:
            raise HandoffValidationError("history has a root mismatch, missing generation, gap, or reused ordinal")
        generation_id = handoff["generation_id"]
        if generation_id in seen_ids:
            raise HandoffValidationError("history reuses a generation ID")
        seen_ids.add(generation_id)
        if expected_ordinal == 1:
            if handoff["history"]["prior_generation_id"] is not None or handoff["history"]["prior_handoff_ref"] is not None or handoff["supersedes"] is not None or handoff["prior_ledger_head_sha"] is not None:
                raise HandoffValidationError("generation 1 is not a valid genesis")
        else:
            assert previous is not None
            prior_id = previous["generation_id"]
            if handoff["history"]["prior_generation_id"] != prior_id:
                raise HandoffValidationError("history forks or skips the exact immediate predecessor")
            if handoff["prior_ledger_head_sha"] != _record_parts(records[expected_ordinal - 2])[2]:
                raise HandoffValidationError("prior ledger head does not match the previous accepted record")
            _full_object(candidate_repository, handoff["prior_ledger_head_sha"], "commit")
            ancestry = subprocess.run(["git", "-C", str(candidate_repository), "merge-base", "--is-ancestor", handoff["prior_ledger_head_sha"], handoff["candidate_sha"]], capture_output=True)
            if ancestry.returncode != 0:
                raise HandoffValidationError("prior accepted ledger head is not in candidate ancestry")
            if handoff["history"]["prior_handoff_ref"] != previous_ref or handoff["supersedes"] != previous_ref:
                raise HandoffValidationError("prior handoff/supersedes does not bind exact predecessor bytes")
            if prior_id in children:
                raise HandoffValidationError("history contains two successors for one predecessor")
            children[prior_id] = generation_id
            prev_obj, prev_bytes = _json_evidence(handoff["history"]["prior_handoff_ref"], repositories)
            if prev_bytes != _record_parts(records[expected_ordinal - 2])[1] or prev_obj != previous:
                raise HandoffValidationError("predecessor immutable bytes differ from the accepted history record")
        if chain:
            checkpoint_record = chain[expected_ordinal - 1]
            checkpoint = checkpoint_record.get("checkpoint")
            if not isinstance(checkpoint, Mapping):
                raise HandoffValidationError("checkpoint record is malformed")
            expected_ref = checkpoint_record.get("ref")
            if handoff["prior_publication_checkpoint_ref"] != expected_ref:
                raise HandoffValidationError("handoff does not reference the exact preceding accepted checkpoint")
            _validate_checkpoint_document(
                checkpoint, task_id, records[expected_ordinal - 2] if expected_ordinal > 1 else None,
                chain[expected_ordinal - 2].get("ref") if expected_ordinal > 1 else None,
            )
            next_checkpoint_record = chain[expected_ordinal]
            next_checkpoint = next_checkpoint_record.get("checkpoint")
            if not isinstance(next_checkpoint, Mapping):
                raise HandoffValidationError("resulting controller checkpoint is missing")
            _validate_checkpoint_document(next_checkpoint, task_id, record, expected_ref)
            ref = next_checkpoint_record.get("ref")
            if not isinstance(ref, Mapping):
                raise HandoffValidationError("checkpoint chain entry lacks immutable evidence ref")
            checkpoint_bytes = resolve_evidence_ref(ref, repositories)
            if parse_canonical_json(checkpoint_bytes) != next_checkpoint:
                raise HandoffValidationError("checkpoint bytes differ from the supplied checkpoint object")
        previous = handoff
        previous_ref = handoff_ref
    if accepted_checkpoint is None:
        raise HandoffValidationError("history has no independently accepted controller checkpoint")
    _validate_checkpoint_document(accepted_checkpoint, task_id, records[-1], chain[-2].get("ref") if len(chain) > 1 else None)
    if chain and chain[-1].get("checkpoint") != accepted_checkpoint:
        raise HandoffValidationError("accepted checkpoint is not the complete history tail")


def closure_evidence_set_digest(handoff: Mapping[str, Any]) -> str:
    """Digest the exact sorted supporting-ref set, excluding history and disposition."""
    evidence_fields = {key: value for key, value in handoff.items() if key not in {"disposition_ref", "prior_publication_checkpoint_ref", "supersedes", "history"}}
    refs = {canonical_json_bytes(ref): ref for ref in _all_refs(evidence_fields)}
    ordered = [refs[key] for key in sorted(refs)]
    return canonical_json_digest(ordered)


def idempotency_tuple(handoff: Mapping[str, Any]) -> tuple[Any, ...]:
    return (handoff["task_id"], handoff["candidate_sha"], handoff["tree_sha"], handoff["base_sha"], canonical_json_bytes(handoff["disposition_ref"]), closure_evidence_set_digest(handoff))


def validate_competing_closures(
    history: Sequence[Mapping[str, Any]],
    proposals: Sequence[Mapping[str, Any]],
    *,
    accepted_checkpoint: Mapping[str, Any] | None = None,
    checkpoint_chain: Sequence[Mapping[str, Any]] | None = None,
    pinned_checkpoint_ref: Mapping[str, Any] | None = None,
    repositories: Mapping[str, str | Path] | None = None,
    candidate_repository: str | Path | None = None,
) -> str:
    """Pure state-boundary race simulation; no lock or write is performed."""
    if not proposals:
        raise HandoffValidationError("at least one proposed closure is required")
    if history:
        prior = history[-1]["handoff"]
        next_ordinal = prior["generation_ordinal"] + 1
        task = prior["task_id"]
    else:
        task = proposals[0]["task_id"]
        next_ordinal = 1
    for proposal in proposals:
        _schema_validate(proposal)
        validate_handoff_semantics(proposal)
    if history:
        if accepted_checkpoint is None or checkpoint_chain is None or pinned_checkpoint_ref is None or repositories is None or candidate_repository is None:
            raise HandoffValidationError("race evaluation with accepted history requires authenticated checkpoint and Git sources")
        validate_history(history[-1]["handoff"]["task_id"], history, accepted_checkpoint=accepted_checkpoint, checkpoint_chain=checkpoint_chain, pinned_checkpoint_ref=pinned_checkpoint_ref, repositories=repositories, candidate_repository=candidate_repository)
    exact = [idempotency_tuple(item) for item in proposals]
    if len(set(exact)) == 1:
        if history and exact[0] == idempotency_tuple(history[-1]["handoff"]):
            accepted = history[-1]["handoff"]
            if any((item["generation_id"], item["generation_ordinal"]) != (accepted["generation_id"], accepted["generation_ordinal"]) for item in proposals):
                raise HandoffValidationError("an idempotent retry must preserve the accepted generation identity")
            accepted_bytes = _record_parts(history[-1])[1]
            if any(canonical_json_bytes(item) != accepted_bytes for item in proposals):
                raise HandoffValidationError("an idempotent retry must preserve the exact accepted handoff bytes")
            return "IDEMPOTENT_RETRY"
        if not history:
            return "SAME_PROPOSED_CLOSURE"
    for proposal in proposals:
        found_task, ordinal = validate_generation_identity(proposal)
        if found_task != task or ordinal != next_ordinal:
            raise HandoffValidationError("competing proposal does not claim the single next per-root ordinal")
    if len(set(exact)) > 1:
        raise HandoffValidationError("distinct closures cannot both claim the same next ordinal from one accepted history")
    return "SAME_PROPOSED_CLOSURE"


def validate_next_generation(history: Sequence[Mapping[str, Any]], proposal: Mapping[str, Any], accepted_checkpoint: Mapping[str, Any], checkpoint_chain: Sequence[Mapping[str, Any]], *, proposal_bytes: bytes | None = None, pinned_checkpoint_ref: Mapping[str, Any] | None = None, repositories: Mapping[str, str | Path] | None = None, candidate_repository: str | Path | None = None) -> str:
    """Fully validate proposal evidence against accepted state before disposition."""
    _schema_validate(proposal)
    validate_handoff_semantics(proposal)
    if proposal_bytes is None:
        raise HandoffValidationError("canonical source bytes are required for a proposed handoff")
    if repositories is None or candidate_repository is None or pinned_checkpoint_ref is None:
        raise HandoffValidationError("proposal validation requires immutable repositories and the external checkpoint pin")
    validate_handoff(proposal, proposal_bytes, repositories, history=history, checkpoint_chain=checkpoint_chain, pinned_checkpoint_ref=pinned_checkpoint_ref, candidate_repository=candidate_repository)
    if history and idempotency_tuple(history[-1]["handoff"]) == idempotency_tuple(proposal):
        accepted = history[-1]["handoff"]
        if (proposal["generation_id"], proposal["generation_ordinal"]) != (accepted["generation_id"], accepted["generation_ordinal"]):
            raise HandoffValidationError("an idempotent retry must preserve the accepted generation identity")
        if proposal_bytes != _record_parts(history[-1])[1]:
            raise HandoffValidationError("idempotent retry bytes must exactly match the accepted closure")
        return "IDEMPOTENT_RETRY"
    if history:
        accepted_handoff, _, accepted_ledger_head, accepted_handoff_ref = _record_parts(history[-1])
        exact_tail_bindings = (
            proposal["prior_publication_checkpoint_ref"] == pinned_checkpoint_ref
            and proposal["prior_ledger_head_sha"] == accepted_ledger_head
            and proposal["history"]["prior_generation_id"] == accepted_handoff["generation_id"]
            and proposal["history"]["prior_handoff_ref"] == accepted_handoff_ref
            and proposal["supersedes"] == accepted_handoff_ref
        )
        if not exact_tail_bindings:
            raise HandoffValidationError("new generation does not bind the exact accepted history and checkpoint tail")
        ancestry = subprocess.run(["git", "-C", str(candidate_repository), "merge-base", "--is-ancestor", accepted_ledger_head, proposal["candidate_sha"]], capture_output=True)
        if ancestry.returncode != 0:
            raise HandoffValidationError("new candidate does not descend from the exact accepted root ledger head")
    elif proposal["prior_publication_checkpoint_ref"] != pinned_checkpoint_ref:
        raise HandoffValidationError("genesis proposal must bind the exact externally pinned empty checkpoint")
    expected = len(history) + 1
    task, ordinal = validate_generation_identity(proposal)
    if ordinal != expected:
        raise HandoffValidationError("changed closure must use the next unused ordinal after complete accepted history")
    return proposal["generation_id"]


@dataclass
class PublicationLock:
    path: Path
    record_bytes: bytes
    _released: bool = False

    def release(self) -> None:
        if self._released:
            return
        try:
            record_path = self.path / "lock.json"
            if record_path.read_bytes() != self.record_bytes:
                raise HandoffLockError("publication lock ownership record changed; refusing release")
            record_path.unlink()
            self.path.rmdir()
            self._released = True
        except FileNotFoundError:
            raise HandoffLockError("publication lock disappeared before owner release")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.release()


def _git_common_dir(repo: str | Path) -> Path:
    raw = _git(repo, "rev-parse", "--git-common-dir")
    path = Path(raw)
    if not path.is_absolute():
        path = Path(repo).resolve() / path
    return path.resolve()


def acquire_publication_lock(
    repo: str | Path,
    task_id: str,
    *,
    run_lane_id: str,
    expected_prior_ledger_head: str | None,
    idempotency_tuple_digest: str,
    created_at: str,
) -> PublicationLock:
    """Create an owner-released per-root lock shared by every linked worktree.

    Locks have no timeout. A stale-looking directory is still owned until a
    controller records a recovery disposition and explicitly removes it.
    """
    if task_id not in ROOT_TASK_IDS:
        raise HandoffLockError("publication lock task is outside the frozen G01 root set")
    if not run_lane_id or not idempotency_tuple_digest or not created_at:
        raise HandoffLockError("publication lock requires run/lane, tuple digest, and creation time")
    locks = _git_common_dir(repo) / "g01-handoff-locks"
    lock_path = locks / f"{task_id}.lock"
    locks.mkdir(parents=True, exist_ok=True)
    try:
        lock_path.mkdir()
    except FileExistsError as exc:
        raise HandoffLockError(f"publication lock already exists: {lock_path}") from exc
    record = {
        "task_id": task_id,
        "run_lane_id": run_lane_id,
        "expected_prior_ledger_head": expected_prior_ledger_head,
        "idempotency_tuple_digest": idempotency_tuple_digest,
        "created_at": created_at,
    }
    raw = canonical_json_bytes(record)
    try:
        fd = os.open(lock_path / "lock.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        # The directory is deliberately left behind if lock creation is partial:
        # only explicit controller recovery may remove an abandoned lock.
        raise
    return PublicationLock(lock_path, raw)


def publisher_idempotency_tuple(handoff: Mapping[str, Any]) -> tuple[Any, ...]:
    """Return the frozen six-field identity, including supporting evidence bytes."""
    if not {"task_id", "candidate_sha", "tree_sha", "base_sha", "disposition_ref"}.issubset(handoff):
        raise HandoffPublicationError("idempotency tuple is missing a required closure field")
    return (
        handoff["task_id"], handoff["candidate_sha"], handoff["tree_sha"],
        handoff["base_sha"], canonical_json_bytes(handoff["disposition_ref"]),
        closure_evidence_set_digest(handoff),
    )


def publisher_idempotency_digest(handoff: Mapping[str, Any]) -> str:
    values = publisher_idempotency_tuple(handoff)
    serializable = [value.decode("utf-8") if isinstance(value, bytes) else value for value in values]
    return hashlib.sha256(canonical_json_bytes(serializable)).hexdigest()


def require_target_unchanged_before_publish(resolve_target, expected_head: str) -> str:
    """Resolve the governed integration target again at the publication boundary."""
    current = resolve_target()
    if current != expected_head:
        raise HandoffPublicationError(f"approved integration target moved: expected {expected_head}, observed {current}")
    return current


def durability_result(*, push_authorized: bool, pushed: bool, verified: bool) -> str:
    if not push_authorized:
        if pushed or verified:
            raise HandoffPublicationError("remote durability cannot be claimed without assigned-branch push authority")
        return "LOCAL_ONLY_NOT_REMOTE_DURABLE"
    if not pushed or not verified:
        raise HandoffPublicationError("remote durability requires a non-force push and exact post-fetch verification")
    return "REMOTE_DURABLE"


def _remote_endpoint(repo: str | Path, remote: str, *, push: bool) -> str:
    args = ["git", "-C", str(repo), "remote", "get-url"]
    if push:
        args.append("--push")
    args.extend(["--all", remote])
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        raise HandoffPublicationError(f"could not resolve designated remote {'push' if push else 'fetch'} endpoint")
    endpoints = result.stdout.splitlines()
    if len(endpoints) != 1:
        raise HandoffPublicationError(f"designated remote must have exactly one {'push' if push else 'fetch'} endpoint")
    endpoint = endpoints[0]
    # Normalize local paths while retaining the exact transport URL for non-local
    # endpoints. Git itself resolves aliases such as insteadOf before reporting.
    if "://" not in endpoint and not re.match(r"^[^/]+@[^:]+:", endpoint):
        endpoint = str(Path(endpoint).expanduser().resolve())
    return endpoint


def _require_same_remote_endpoints(repo: str | Path, remote: str) -> None:
    fetch_endpoint = _remote_endpoint(repo, remote, push=False)
    push_endpoint = _remote_endpoint(repo, remote, push=True)
    if fetch_endpoint != push_endpoint:
        raise HandoffPublicationError("designated remote fetch and push endpoints differ")


def _resolve_remote_endpoint(repo: str | Path, remote: str) -> str:
    """Resolve once and return the immutable endpoint used for a whole operation."""
    fetch_endpoint = _remote_endpoint(repo, remote, push=False)
    push_endpoint = _remote_endpoint(repo, remote, push=True)
    if fetch_endpoint != push_endpoint:
        raise HandoffPublicationError("designated remote fetch and push endpoints differ")
    return fetch_endpoint


def remote_binding_digest(endpoint: str, remote_ref: str) -> str:
    """Hash the assigned endpoint and branch without persisting URL credentials."""
    return hashlib.sha256(canonical_json_bytes([endpoint, remote_ref])).hexdigest()


def _commit_remote_binding_digest(repo: str | Path, commit: str) -> str | None:
    message = _git(repo, "show", "-s", "--format=%B", commit)
    matches = re.findall(r"^G01-Remote-Binding-SHA256: ([0-9a-f]{64})$", message, flags=re.MULTILINE)
    if len(matches) > 1:
        raise HandoffPublicationError("publication commit contains ambiguous remote binding metadata")
    return matches[0] if matches else None


def _read_remote_tip(repo: str | Path, endpoint: str, remote_ref: str) -> str:
    fetched = subprocess.run(["git", "-C", str(repo), "fetch", "--no-tags", endpoint, remote_ref], capture_output=True, text=True)
    if fetched.returncode:
        raise HandoffPublicationError(f"could not fetch designated remote branch {remote_ref}: {fetched.stderr.strip()}")
    result = subprocess.run(["git", "-C", str(repo), "ls-remote", "--heads", endpoint, remote_ref], capture_output=True, text=True)
    if result.returncode:
        raise HandoffPublicationError("could not resolve designated remote branch")
    rows = result.stdout.splitlines()
    if len(rows) != 1:
        raise HandoffPublicationError("designated remote branch is missing or ambiguous")
    return rows[0].split()[0]


def _check_remote_tip_endpoint(repo: str | Path, endpoint: str, remote_ref: str, expected_tip: str) -> str:
    observed = _read_remote_tip(repo, endpoint, remote_ref)
    if observed != expected_tip:
        raise HandoffPublicationError(f"remote branch tip mismatch: expected {expected_tip}, observed {observed}")
    return observed


def check_remote_tip(repo: str | Path, remote: str, remote_ref: str, *, expected_tip: str) -> str:
    """Fetch and require exact remote CAS predecessor; ancestry alone is insufficient."""
    if not remote_ref.startswith("refs/heads/") or not expected_tip:
        raise HandoffPublicationError("remote CAS requires an explicit branch ref and expected prior tip")
    endpoint = _resolve_remote_endpoint(repo, remote)
    return _check_remote_tip_endpoint(repo, endpoint, remote_ref, expected_tip)


def _push_and_verify_endpoint(repo: str | Path, endpoint: str, remote_ref: str, *, expected_prior_tip: str, resulting_tip: str) -> str:
    _check_remote_tip_endpoint(repo, endpoint, remote_ref, expected_prior_tip)
    ancestor = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", expected_prior_tip, resulting_tip], capture_output=True)
    if ancestor.returncode:
        raise HandoffPublicationError("resulting handoff commit is not a fast-forward descendant of expected remote tip")
    # The explicit lease supplies server-side expected-old CAS. The preceding
    # ancestry proof restricts the requested update to a fast-forward from the
    # leased tip; a replacement with an older ancestor cannot silently win.
    pushed = subprocess.run([
        "git", "-C", str(repo), "push", "--porcelain",
        f"--force-with-lease={remote_ref}:{expected_prior_tip}",
        "--no-force",
        endpoint, f"{resulting_tip}:{remote_ref}",
    ], capture_output=True, text=True)
    if pushed.returncode:
        raise HandoffPublicationError(f"non-force remote push failed; refetch and reconcile without allocating another ordinal: {pushed.stderr.strip()}")
    rows = subprocess.run(["git", "-C", str(repo), "ls-remote", "--heads", endpoint, remote_ref], capture_output=True, text=True, check=True).stdout.splitlines()
    if len(rows) != 1 or rows[0].split()[0] != resulting_tip:
        raise HandoffPublicationError("remote branch advanced, was replaced, or did not retain the exact published handoff tip")
    return resulting_tip


def push_and_verify(repo: str | Path, remote: str, remote_ref: str, *, expected_prior_tip: str, resulting_tip: str) -> str:
    endpoint = _resolve_remote_endpoint(repo, remote)
    return _push_and_verify_endpoint(
        repo, endpoint, remote_ref,
        expected_prior_tip=expected_prior_tip, resulting_tip=resulting_tip,
    )


def validate_approved_target_ref(repo: str | Path, ref: str, *, expected_identity: str | None = None) -> str:
    """Require an exact, literal local branch ref (no revision expressions)."""
    if not isinstance(ref, str) or not ref.startswith("refs/heads/"):
        raise HandoffPublicationError("approved integration target must be a literal fully qualified branch ref")
    result = subprocess.run(["git", "-C", str(repo), "check-ref-format", ref], capture_output=True, text=True)
    if result.returncode:
        raise HandoffPublicationError("approved integration target must be a literal fully qualified branch ref")
    symbolic = subprocess.run(["git", "-C", str(repo), "symbolic-ref", "--quiet", ref], capture_output=True, text=True)
    if symbolic.returncode == 0:
        raise HandoffPublicationError("approved integration target must not be a symbolic branch ref")
    if expected_identity is not None and ref.removeprefix("refs/heads/") != expected_identity:
        raise HandoffPublicationError("approved integration-target identity does not canonically match the exact branch ref")
    return ref


def commit_handoff_artifact(repo: str | Path, relative_path: str, handoff_bytes: bytes, *, expected_candidate_sha: str, expected_candidate_branch: str, remote_binding_sha256: str | None = None) -> dict[str, str]:
    """Commit one new blob atop the exact candidate without touching its files/index."""
    path = Path(relative_path)
    if path.is_absolute() or ".." in path.parts or not relative_path.startswith("g01-root-generation/"):
        raise HandoffPublicationError("handoff artifact path is outside the frozen generation ledger")
    candidate = _git(repo, "rev-parse", "HEAD")
    if candidate != expected_candidate_sha:
        raise HandoffPublicationError("candidate tip changed before handoff publication; controller disposition required")
    branch = _git(repo, "symbolic-ref", "HEAD")
    if branch != expected_candidate_branch:
        raise HandoffPublicationError("candidate branch changed before handoff publication; controller disposition required")
    if not re.fullmatch(r"[0-9a-f]{40,64}", candidate):
        raise HandoffPublicationError("candidate tip is not a full Git object ID")
    existing = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{candidate}:{relative_path}"], capture_output=True)
    if existing.returncode == 0:
        raise HandoffPublicationError("handoff path already exists; ordinal reuse is prohibited")
    blob = subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"], input=handoff_bytes, capture_output=True, check=True).stdout.decode().strip()
    index_path = Path(tempfile.mkstemp(prefix="g01-handoff-index-")[1])
    index_path.unlink()
    env = dict(os.environ, GIT_INDEX_FILE=str(index_path))
    try:
        subprocess.run(["git", "-C", str(repo), "read-tree", candidate], env=env, check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "update-index", "--add", "--cacheinfo", f"100644,{blob},{relative_path}"], env=env, check=True, capture_output=True)
        tree = subprocess.run(["git", "-C", str(repo), "write-tree"], env=env, check=True, capture_output=True, text=True).stdout.strip()
        if remote_binding_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", remote_binding_sha256):
            raise HandoffPublicationError("remote binding digest must be a lowercase SHA-256")
        message = f"Publish G01 root handoff {path}"
        if remote_binding_sha256 is not None:
            message += f"\n\nG01-Remote-Binding-SHA256: {remote_binding_sha256}"
        commit = subprocess.run(["git", "-C", str(repo), "commit-tree", tree, "-p", candidate, "-m", message], input="", check=True, capture_output=True, text=True).stdout.strip()
        branch = _git(repo, "symbolic-ref", "HEAD")
        if branch != expected_candidate_branch:
            raise HandoffPublicationError("candidate branch changed during handoff commit creation")
        updated = subprocess.run(["git", "-C", str(repo), "update-ref", branch, commit, candidate], capture_output=True, text=True)
        if updated.returncode:
            raise HandoffPublicationError("candidate branch moved during handoff commit creation")
    finally:
        index_path.unlink(missing_ok=True)
    if _git(repo, "rev-parse", f"{commit}^") != candidate:
        raise HandoffPublicationError("handoff publication commit is not a direct child of the candidate")
    return {
        "candidate_sha": candidate,
        "candidate_tree_sha": _git(repo, "rev-parse", f"{candidate}^{{tree}}"),
        "handoff_commit_sha": commit,
        "handoff_tree_sha": tree,
        "handoff_blob_sha": blob,
    }


@contextmanager
def _lock_approved_target_ref(repo: str | Path, ref: str, *, expected_identity: str | None = None):
    """Hold Git's per-ref lock so cooperating Git ref updates cannot race publication."""
    validate_approved_target_ref(repo, ref, expected_identity=expected_identity)
    lock_ref = Path(_git(repo, "rev-parse", "--git-path", f"{ref}.lock"))
    if not lock_ref.is_absolute():
        lock_ref = Path(repo).resolve() / lock_ref
    lock_ref.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock_ref, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise HandoffPublicationError("approved integration target ref is already locked") from exc
    os.close(fd)
    try:
        # The ref may have changed between the preflight validation and lock
        # acquisition. Re-resolve its direct-ref form while the lock is held.
        validate_approved_target_ref(repo, ref, expected_identity=expected_identity)
        yield
    finally:
        lock_ref.unlink(missing_ok=True)


def append_controller_checkpoint(
    controller_repo: str | Path, relative_path: str, checkpoint: Mapping[str, Any], *,
    expected_prior_checkpoint_revision: str | None = None,
    expected_controller_branch: str | None = None,
) -> dict[str, Any]:
    """Serialize append-only checkpoint updates across linked controller worktrees."""
    lock_key = hashlib.sha256(relative_path.encode("utf-8")).hexdigest()
    lock_path = _git_common_dir(controller_repo) / "g01-publication-checkpoint-locks" / f"{lock_key}.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        lock_path.mkdir()
    except FileExistsError as exc:
        raise HandoffLockError("controller checkpoint append is already locked; explicit recovery required") from exc
    raw_lock = canonical_json_bytes({
        "path": relative_path,
        "expected_prior_checkpoint_head": _git(controller_repo, "rev-parse", "HEAD"),
    })
    fd = os.open(lock_path / "lock.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw_lock)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        return _append_controller_checkpoint_locked(
            controller_repo, relative_path, checkpoint,
            expected_prior_checkpoint_revision=expected_prior_checkpoint_revision,
            expected_controller_branch=expected_controller_branch,
        )
    finally:
        (lock_path / "lock.json").unlink(missing_ok=True)
        lock_path.rmdir()


def _append_controller_checkpoint_locked(
    controller_repo: str | Path, relative_path: str, checkpoint: Mapping[str, Any], *,
    expected_prior_checkpoint_revision: str | None,
    expected_controller_branch: str | None,
) -> dict[str, Any]:
    """Append canonical checkpoint bytes to controller history using O_EXCL."""
    path = Path(relative_path)
    if path.is_absolute() or ".." in path.parts or len(path.parts) != 6 or path.parts[0:2] != (".orchestration", "goals") or path.parts[3:5] != ("publication-checkpoints", checkpoint.get("task_id")) or path.suffix != ".json":
        raise HandoffPublicationError("controller checkpoint path does not follow the frozen convention")
    full = Path(controller_repo) / path
    full.parent.mkdir(parents=True, exist_ok=True)
    head_before = _git(controller_repo, "rev-parse", "HEAD")
    if expected_controller_branch is not None and _git(controller_repo, "symbolic-ref", "HEAD") != expected_controller_branch:
        raise HandoffPublicationError("controller branch changed before checkpoint append")
    if expected_prior_checkpoint_revision is not None:
        _full_object(controller_repo, expected_prior_checkpoint_revision, "commit")
        ancestry = subprocess.run(["git", "-C", str(controller_repo), "merge-base", "--is-ancestor", expected_prior_checkpoint_revision, head_before], capture_output=True)
        if ancestry.returncode:
            raise HandoffPublicationError("controller history does not descend from the pinned prior checkpoint")
    raw = canonical_json_bytes(checkpoint)
    already_committed = subprocess.run(["git", "-C", str(controller_repo), "cat-file", "-e", f"{head_before}:{path.as_posix()}"], capture_output=True)
    if already_committed.returncode == 0:
        existing = subprocess.run(["git", "-C", str(controller_repo), "show", f"{head_before}:{path.as_posix()}"], capture_output=True, check=True).stdout
        if existing != raw:
            raise HandoffPublicationError("controller checkpoint ordinal exists with different bytes; controller disposition required")
        revision = head_before
        blob = _git(controller_repo, "rev-parse", f"{revision}:{path.as_posix()}")
        return {"locator": {"type": "GIT_BLOB", "object_id": blob, "path": path.as_posix()}, "source_identity": str(Path(controller_repo).resolve()), "source_revision": revision, "sha256": hashlib.sha256(raw).hexdigest()}
    if full.exists():
        if not full.is_file() or full.read_bytes() != raw:
            raise HandoffPublicationError("uncommitted checkpoint path exists with different bytes; controller disposition required")
    else:
        fd = os.open(full, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    index_path = Path(tempfile.mkstemp(prefix="g01-checkpoint-index-")[1])
    index_path.unlink()
    env = dict(os.environ, GIT_INDEX_FILE=str(index_path))
    try:
        subprocess.run(["git", "-C", str(controller_repo), "read-tree", head_before], env=env, check=True, capture_output=True)
        blob_id = subprocess.run(["git", "-C", str(controller_repo), "hash-object", "-w", "--stdin"], input=raw, check=True, capture_output=True).stdout.decode().strip()
        subprocess.run(["git", "-C", str(controller_repo), "update-index", "--add", "--cacheinfo", f"100644,{blob_id},{path.as_posix()}"], env=env, check=True, capture_output=True)
        tree_id = subprocess.run(["git", "-C", str(controller_repo), "write-tree"], env=env, check=True, capture_output=True, text=True).stdout.strip()
        revision = subprocess.run(["git", "-C", str(controller_repo), "commit-tree", tree_id, "-p", head_before, "-m", f"Accept G01 handoff checkpoint {path.parts[-1]}"], check=True, capture_output=True, text=True).stdout.strip()
        branch = _git(controller_repo, "symbolic-ref", "HEAD")
        if expected_controller_branch is not None and branch != expected_controller_branch:
            raise HandoffPublicationError("controller branch changed during checkpoint append")
        updated = subprocess.run(["git", "-C", str(controller_repo), "update-ref", branch, revision, head_before], capture_output=True, text=True)
        if updated.returncode:
            raise HandoffPublicationError("controller history advanced during checkpoint append; file is preserved for recovery")
    finally:
        index_path.unlink(missing_ok=True)
    blob = _git(controller_repo, "rev-parse", f"{revision}:{path.as_posix()}")
    return {"locator": {"type": "GIT_BLOB", "object_id": blob, "path": path.as_posix()}, "source_identity": str(Path(controller_repo).resolve()), "source_revision": revision, "sha256": hashlib.sha256(raw).hexdigest()}


def _validate_controller_checkpoint_base(controller_repo: str | Path, prior_revision: str, expected_branch: str) -> None:
    if _git(controller_repo, "symbolic-ref", "HEAD") != expected_branch:
        raise HandoffPublicationError("controller branch changed from the pinned checkpoint lane")
    _full_object(controller_repo, prior_revision, "commit")
    current_head = _git(controller_repo, "rev-parse", "HEAD")
    ancestry = subprocess.run(["git", "-C", str(controller_repo), "merge-base", "--is-ancestor", prior_revision, current_head], capture_output=True)
    if ancestry.returncode:
        raise HandoffPublicationError("controller history does not descend from the pinned prior checkpoint")


def publish_handoff(
    repo: str | Path,
    handoff: Mapping[str, Any],
    history: Sequence[Mapping[str, Any]],
    *,
    accepted_checkpoint: Mapping[str, Any],
    checkpoint_chain: Sequence[Mapping[str, Any]],
    pinned_checkpoint_ref: Mapping[str, Any],
    repositories: Mapping[str, str | Path],
    candidate_repository: str | Path,
    controller_repo: str | Path,
    goal_id: str,
    run_lane_id: str,
    created_at: str,
    approved_target_identity: str,
    approved_target_ref: str,
    resolve_target,
    push_authorized: bool = False,
    remote: str | None = None,
    remote_ref: str | None = None,
    expected_remote_tip: str | None = None,
) -> dict[str, Any]:
    """Validate, serialize, publish, remotely CAS-check, then checkpoint one closure.

    ``handoff`` is the exact already-verified closure proposal whose ordinal is
    expected to follow the supplied complete history. Recovery reuses the one
    exact uncheckpointed record if publication committed before interruption.
    """
    task = handoff.get("task_id")
    if task not in ROOT_TASK_IDS:
        raise HandoffPublicationError("publisher task is outside the frozen root set")
    if (
        not isinstance(goal_id, str) or not goal_id or goal_id in {".", ".."}
        or Path(goal_id).is_absolute() or Path(goal_id).name != goal_id
        or "/" in goal_id or "\\" in goal_id
    ):
        raise HandoffPublicationError("controller goal ID must be one safe path component")
    if approved_target_identity != handoff.get("stale_base", {}).get("target_identity"):
        raise HandoffPublicationError("approved integration-target identity differs from the verified handoff")
    validate_approved_target_ref(repo, approved_target_ref, expected_identity=approved_target_identity)
    remote_endpoint = None
    remote_binding = None
    if push_authorized:
        if not remote or not remote_ref or not expected_remote_tip or not remote_ref.startswith("refs/heads/"):
            raise HandoffPublicationError("assigned push authority requires designated remote, branch, and expected prior tip")
        if expected_remote_tip != handoff["candidate_sha"]:
            raise HandoffPublicationError("remote tip must equal the exact candidate being closed")
        # Bind all preflight, push, recovery and verification commands to this
        # resolved endpoint; never consult the mutable remote name again.
        remote_endpoint = _resolve_remote_endpoint(repo, remote)
        remote_binding = remote_binding_digest(remote_endpoint, remote_ref)
    root_common, controller_common = _git_common_dir(repo), _git_common_dir(controller_repo)
    root_branch = _git(repo, "symbolic-ref", "HEAD")
    controller_branch = _git(controller_repo, "symbolic-ref", "HEAD")
    if root_common == controller_common and root_branch == controller_branch:
        raise HandoffPublicationError("controller checkpoint must be committed outside the root execution branch")
    proposal_bytes = canonical_json_bytes(handoff)
    tuple_digest = publisher_idempotency_digest(handoff)
    expected_prior = history[-1]["ledger_head_sha"] if history else None
    lock = acquire_publication_lock(
        repo, task, run_lane_id=run_lane_id,
        expected_prior_ledger_head=expected_prior,
        idempotency_tuple_digest=tuple_digest, created_at=created_at,
    )
    try:
        validate_history(task, history, accepted_checkpoint=accepted_checkpoint, checkpoint_chain=checkpoint_chain, pinned_checkpoint_ref=pinned_checkpoint_ref, repositories=repositories, candidate_repository=candidate_repository)
        _validate_controller_checkpoint_base(
            controller_repo, pinned_checkpoint_ref["source_revision"], controller_branch,
        )
        generation_id = validate_next_generation(
            history, handoff, accepted_checkpoint, checkpoint_chain,
            proposal_bytes=proposal_bytes, pinned_checkpoint_ref=pinned_checkpoint_ref,
            repositories=repositories, candidate_repository=candidate_repository,
        )
        ordinal = validate_generation_identity(handoff)[1]
        if history and idempotency_tuple(history[-1]["handoff"]) == idempotency_tuple(handoff):
            accepted_handoff, accepted_bytes, accepted_head, accepted_ref = _record_parts(history[-1])
            if accepted_bytes != proposal_bytes:
                raise HandoffPublicationError("accepted idempotency tuple does not resolve to exact handoff bytes")
            if push_authorized:
                if accepted_checkpoint.get("remote_binding_sha256") != remote_binding:
                    raise HandoffPublicationError("accepted checkpoint remote binding differs from the designated endpoint")
                _check_remote_tip_endpoint(repo, remote_endpoint, remote_ref, accepted_head)
            return {
                "status": "IDEMPOTENT_RETRY", "generation_id": generation_id,
                "handoff": accepted_handoff, "handoff_commit_sha": accepted_head,
                "root_ledger_head_sha": accepted_head,
                "handoff_digest": hashlib.sha256(accepted_bytes).hexdigest(),
                "handoff_ref": accepted_ref, "checkpoint": accepted_checkpoint,
                "checkpoint_ref": pinned_checkpoint_ref,
                "durability": accepted_checkpoint.get("durability", "LOCAL_ONLY_NOT_REMOTE_DURABLE"),
            }
        target_head = handoff["stale_base"]["compared_integration_head_sha"]
        if resolve_target() != target_head:
            raise HandoffPublicationError("approved integration target moved before publication; restart closure verification")
        with _lock_approved_target_ref(
            repo, approved_target_ref, expected_identity=approved_target_identity,
        ):
            if resolve_target() != target_head:
                raise HandoffPublicationError("approved integration target moved immediately before publication; restart closure verification")
            generation_path = f"g01-root-generation/{task}/{ordinal:08d}/handoff.json"
            handoff_digest = hashlib.sha256(proposal_bytes).hexdigest()
            current_head = _git(repo, "rev-parse", "HEAD")

            # A crash after the publication commit leaves exactly one candidate-path
            # successor. Revalidate that exact tuple and checkpoint it in place.
            if current_head != handoff["candidate_sha"]:
                paths = _git(repo, "ls-tree", "-r", "--name-only", current_head, "--", f"g01-root-generation/{task}").splitlines()
                generation_paths = [name for name in paths if name.endswith("/handoff.json") and name.startswith(f"g01-root-generation/{task}/")]
                records_with_bytes = []
                for name in generation_paths:
                    raw = subprocess.run(["git", "-C", str(repo), "show", f"{current_head}:{name}"], check=True, capture_output=True).stdout
                    doc = parse_canonical_json(raw)
                    records_with_bytes.append((name, raw, doc))
                pending = [(name, raw, doc) for name, raw, doc in records_with_bytes if publisher_idempotency_tuple(doc) == publisher_idempotency_tuple(handoff)]
                expected_paths = len(history) + 1
                if len(generation_paths) != expected_paths or len(pending) != 1 or pending[0][0] != generation_path:
                    raise HandoffPublicationError("publication history or pending tuple mismatch; controller disposition required")
                name, raw, recovered = pending[0]
                if raw != proposal_bytes:
                    raise HandoffPublicationError("pending handoff bytes differ from the exact idempotency tuple proposal")
                if _git(repo, "rev-parse", f"{current_head}^") != handoff["candidate_sha"]:
                    raise HandoffPublicationError("uncheckpointed handoff is not the direct successor of the exact candidate")
                changes = _git(
                    repo, "diff-tree", "--no-commit-id", "--no-renames", "--name-status", "-r",
                    handoff["candidate_sha"], current_head,
                ).splitlines()
                if changes != [f"A\t{generation_path}"]:
                    raise HandoffPublicationError("recovered publication changed the candidate tree beyond adding its handoff")
                tree_entry = subprocess.run(
                    ["git", "-C", str(repo), "ls-tree", current_head, "--", generation_path],
                    check=True, capture_output=True, text=True,
                ).stdout.splitlines()
                if len(tree_entry) != 1 or not tree_entry[0].startswith("100644 blob ") or not tree_entry[0].endswith(f"\t{generation_path}"):
                    raise HandoffPublicationError("recovered handoff must be one regular immutable blob")
                validate_next_generation(
                    history, recovered, accepted_checkpoint, checkpoint_chain,
                    proposal_bytes=raw, pinned_checkpoint_ref=pinned_checkpoint_ref,
                    repositories=repositories, candidate_repository=candidate_repository,
                )
                published = {"candidate_sha": handoff["candidate_sha"], "candidate_tree_sha": handoff["tree_sha"], "handoff_commit_sha": current_head, "handoff_blob_sha": _git(repo, "rev-parse", f"{current_head}:{name}")}
                if push_authorized:
                    if _commit_remote_binding_digest(repo, current_head) != remote_binding:
                        raise HandoffPublicationError("pending handoff remote binding differs from the designated endpoint")
                    remote_tip = _read_remote_tip(repo, remote_endpoint, remote_ref)
                    if remote_tip == expected_remote_tip:
                        _push_and_verify_endpoint(repo, remote_endpoint, remote_ref, expected_prior_tip=expected_remote_tip, resulting_tip=current_head)
                    elif remote_tip != current_head:
                        raise HandoffPublicationError("remote tip mismatch during exact recovery; controller disposition required")
            else:
                if push_authorized:
                    _check_remote_tip_endpoint(repo, remote_endpoint, remote_ref, expected_remote_tip)
                published = commit_handoff_artifact(
                    repo, generation_path, proposal_bytes,
                    expected_candidate_sha=handoff["candidate_sha"],
                    expected_candidate_branch=root_branch,
                    remote_binding_sha256=remote_binding,
                )
                if published["candidate_sha"] != handoff["candidate_sha"] or published["candidate_tree_sha"] != handoff["tree_sha"]:
                    raise HandoffPublicationError("publication commit changed the candidate identity described by the handoff")
                if push_authorized:
                    _push_and_verify_endpoint(repo, remote_endpoint, remote_ref, expected_prior_tip=expected_remote_tip, resulting_tip=published["handoff_commit_sha"])

            durability = durability_result(push_authorized=push_authorized, pushed=push_authorized, verified=push_authorized)
            checkpoint = {
                "task_id": task, "generation_id": generation_id,
                "candidate_sha": handoff["candidate_sha"], "tree_sha": handoff["tree_sha"],
                "handoff_commit_sha": published["handoff_commit_sha"],
                "root_ledger_head_sha": published["handoff_commit_sha"],
                "prior_checkpoint_identity": canonical_json_digest(pinned_checkpoint_ref),
                "prior_history_head_sha": expected_prior,
                "handoff_digest": handoff_digest,
                "remote_binding_sha256": remote_binding,
                "durability": durability,
            }
            checkpoint_path = f".orchestration/goals/{goal_id}/publication-checkpoints/{task}/{ordinal:08d}.json"
            checkpoint_ref = append_controller_checkpoint(
                controller_repo, checkpoint_path, checkpoint,
                expected_prior_checkpoint_revision=pinned_checkpoint_ref["source_revision"],
                expected_controller_branch=controller_branch,
            )
            return {
                "status": "PUBLISHED", "generation_id": generation_id,
                "handoff": handoff, **published, "handoff_digest": handoff_digest,
                "root_ledger_head_sha": published["handoff_commit_sha"],
                "checkpoint": checkpoint, "checkpoint_ref": checkpoint_ref,
                "durability": durability,
            }
    finally:
        lock.release()
