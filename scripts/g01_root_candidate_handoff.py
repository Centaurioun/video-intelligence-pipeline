"""Pure validation primitives for immutable G01 root-candidate handoffs.

This module deliberately contains no publication, locking, ref mutation, or push
logic.  Evidence readers resolve only objects already present in caller-supplied
local repositories.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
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


def _validate_checkpoint_document(checkpoint: Mapping[str, Any], task: str, record: Mapping[str, Any] | None) -> None:
    if record is None:
        _validate_empty_checkpoint(checkpoint, task)
        return
    handoff, _, head, _ = _record_parts(record)
    expected = {"task_id": task, "generation_id": handoff["generation_id"], "candidate_sha": handoff["candidate_sha"], "tree_sha": handoff["tree_sha"], "root_ledger_head_sha": head}
    if checkpoint.get("history_state") == "EMPTY":
        raise HandoffValidationError("non-empty history cannot be rolled back to an empty checkpoint")
    _match_embedded(checkpoint, expected, "controller checkpoint")
    if checkpoint.get("handoff_commit_sha") != handoff.get("handoff_commit_sha", head):
        raise HandoffValidationError("controller checkpoint handoff commit does not bind the accepted handoff")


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
            _validate_checkpoint_document(checkpoint, task_id, records[expected_ordinal - 2] if expected_ordinal > 1 else None)
            next_checkpoint_record = chain[expected_ordinal]
            next_checkpoint = next_checkpoint_record.get("checkpoint")
            if not isinstance(next_checkpoint, Mapping):
                raise HandoffValidationError("resulting controller checkpoint is missing")
            _validate_checkpoint_document(next_checkpoint, task_id, record)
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
    _validate_checkpoint_document(accepted_checkpoint, task_id, records[-1])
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
