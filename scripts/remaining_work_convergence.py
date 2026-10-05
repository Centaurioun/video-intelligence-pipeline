"""Semantic identity and immutable-evidence validation for G01 matrices."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from pathlib import Path

from jsonschema import Draft202012Validator

from scripts.remaining_work_convergence_canonical import (
    canonical_json_bytes,
    compute_matrix_digest,
)
from scripts.remaining_work_convergence_evidence import (
    GitEvidenceError,
    _run_git,
    require_commit,
    verify_evidence_ref,
)
from scripts.remaining_work_convergence_git import resolve_candidate_identity
from scripts import g01_root_selection as selection_core
from scripts import g01_root_candidate_handoff as handoff_core


ROOT_TASK_IDS = (
    "H3-A07",
    "H3-B05",
    "H3-C05",
    "H3-D05",
    "H3-E05",
    "H3-F03",
)
_SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "schemas"
    / "orchestration"
    / "convergence-matrix.v1.schema.json"
)


class ConvergenceMatrixError(ValueError):
    """Stable, categorized refusal for an invalid convergence matrix."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


def _refuse(code: str, message: str) -> None:
    raise ConvergenceMatrixError(code, message)


def _schema_validate(document: object) -> None:
    try:
        schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
        errors = list(Draft202012Validator(schema).iter_errors(document))
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        _refuse("SCHEMA_INVALID", f"unable to validate matrix schema: {exc}")
    if errors:
        error = min(
            errors,
            key=lambda item: (tuple(str(part) for part in item.absolute_path), item.message),
        )
        location = ".".join(str(part) for part in error.absolute_path) or "$"
        _refuse("SCHEMA_INVALID", f"matrix schema violation at {location}: {error.message}")


def _as_task_ref(evidence_ref: Mapping[str, object]) -> dict[str, object]:
    """Adapt the matrix's closed locator envelope to Task 3's helper API."""

    locator = evidence_ref.get("locator")
    if not isinstance(locator, Mapping):
        raise GitEvidenceError("evidence reference requires a typed immutable locator")
    if locator.get("type") != "GIT_BLOB":
        raise GitEvidenceError("evidence must use an immutable GIT_BLOB locator")
    return {
        "locator": {
            "type": "git_blob",
            "path": locator.get("path"),
            "blob_sha": locator.get("object_id"),
        },
        "source_revision": evidence_ref.get("source_revision"),
        "sha256": evidence_ref.get("sha256"),
    }


def _verified_bytes(repo_root: Path, evidence_ref: Mapping[str, object]) -> bytes:
    task_ref = _as_task_ref(evidence_ref)
    verify_evidence_ref(repo_root, task_ref)
    locator = evidence_ref["locator"]
    assert isinstance(locator, Mapping)
    return _run_git(repo_root, "cat-file", "blob", str(locator["object_id"]))


def _json_artifact(data: bytes, label: str) -> Mapping[str, object]:
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        _refuse("EVIDENCE_INVALID", f"{label} must be committed UTF-8 JSON: {exc}")
    if not isinstance(value, Mapping):
        _refuse("EVIDENCE_INVALID", f"{label} must contain a JSON object")
    return value


def _receipt_ref(candidate: Mapping[str, object]) -> Mapping[str, object]:
    refs = candidate.get("evidence_refs")
    assert isinstance(refs, list)
    matches = [
        ref
        for ref in refs
        if isinstance(ref, Mapping)
        and isinstance(ref.get("locator"), Mapping)
        and str(ref["locator"].get("path", "")).rsplit("/", 1)[-1] == "terminal-receipt.json"
    ]
    if len(matches) != 1:
        _refuse(
            "CANDIDATE_EVIDENCE_MISSING",
            f"{candidate.get('task_id')} requires exactly one immutable terminal-receipt.json reference",
        )
    return matches[0]


def _check_equal(actual: object, expected: object, code: str, label: str) -> None:
    if actual != expected:
        _refuse(code, f"{label} does not match its immutable evidence")


def _selection_manifest_for_matrix(
    candidates: Sequence[Mapping[str, object]],
    evidence_cache: Mapping[tuple[object, ...], bytes],
) -> Mapping[str, object]:
    shared_ref: Mapping[str, object] | None = None
    for candidate in candidates:
        matches = []
        for ref in candidate["evidence_refs"]:  # type: ignore[index]
            if not isinstance(ref, Mapping):
                continue
            raw = evidence_cache.get(_evidence_cache_key(ref))
            if raw is None:
                continue
            try:
                value = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            if isinstance(value, Mapping) and value.get("artifact_kind") == "G01_ROOT_SELECTION_MANIFEST":
                matches.append((ref, raw))
        if len(matches) != 1:
            _refuse("SELECTION_MANIFEST_MISSING", "each candidate must reference exactly one selection manifest")
        ref, raw = matches[0]
        if shared_ref is None:
            shared_ref = ref
        elif dict(ref) != dict(shared_ref):
            _refuse("SELECTION_MANIFEST_MISMATCH", "all six candidates must bind the same exact selection manifest")
        try:
            selection_core.parse_selection_manifest(raw)
        except selection_core.SelectionValidationError as exc:
            _refuse("SELECTION_MANIFEST_INVALID", str(exc))
    assert shared_ref is not None
    raw = evidence_cache[_evidence_cache_key(shared_ref)]
    return selection_core.parse_selection_manifest(raw)


def _selected_handoff(
    repo_root: Path,
    candidate: Mapping[str, object],
    selection: Mapping[str, object],
    evidence_cache: Mapping[tuple[object, ...], bytes],
) -> Mapping[str, object]:
    handoff_ref = selection.get("handoff_ref")
    checkpoint_ref = selection.get("controller_checkpoint_ref")
    refs = candidate.get("evidence_refs")
    if not isinstance(handoff_ref, Mapping) or not isinstance(checkpoint_ref, Mapping) or not isinstance(refs, list):
        _refuse("SELECTION_HANDOFF_MISMATCH", "selected handoff/checkpoint refs are malformed")
    for selected_ref in (handoff_ref, checkpoint_ref):
        if not any(isinstance(ref, Mapping) and dict(ref) == dict(selected_ref) for ref in refs):
            _refuse("SELECTION_HANDOFF_MISMATCH", "candidate does not carry its exact selected handoff and checkpoint refs")
    _check_equal(selection.get("task_id"), candidate["task_id"], "CANDIDATE_TASK_MISMATCH", "selected root task")
    _check_equal(selection.get("generation_id"), candidate["candidate_generation"], "CANDIDATE_GENERATION_MISMATCH", "selected generation")
    _check_equal(selection.get("root_ledger_head_sha"), handoff_ref.get("source_revision"), "SELECTION_HANDOFF_MISMATCH", "selected ledger head")
    _check_equal(selection.get("artifact_revision"), handoff_ref.get("source_revision"), "SELECTION_HANDOFF_MISMATCH", "selected artifact revision")
    handoff = _binding_json(repo_root, handoff_ref, f"{candidate['task_id']} selected handoff", evidence_cache)
    handoff_raw = evidence_cache[_evidence_cache_key(handoff_ref)]
    validate_handoff_document(handoff, handoff_raw, f"{candidate['task_id']} selected handoff")
    checkpoint = _binding_json(repo_root, checkpoint_ref, f"{candidate['task_id']} selected checkpoint", evidence_cache)
    _check_equal(checkpoint.get("task_id"), candidate["task_id"], "SELECTION_CHECKPOINT_MISMATCH", "checkpoint task")
    _check_equal(checkpoint.get("generation_id"), selection.get("generation_id"), "SELECTION_CHECKPOINT_MISMATCH", "checkpoint generation")
    _check_equal(checkpoint.get("root_ledger_head_sha"), selection.get("root_ledger_head_sha"), "SELECTION_CHECKPOINT_MISMATCH", "checkpoint ledger head")
    _check_equal(checkpoint.get("handoff_digest"), handoff_ref.get("sha256"), "SELECTION_CHECKPOINT_MISMATCH", "checkpoint handoff digest")
    _check_equal(handoff.get("task_id"), candidate["task_id"], "SELECTION_HANDOFF_MISMATCH", "handoff task")
    _check_equal(handoff.get("generation_id"), selection.get("generation_id"), "SELECTION_HANDOFF_MISMATCH", "handoff generation")
    return handoff


def validate_handoff_document(
    handoff: Mapping[str, object], raw: bytes, label: str
) -> None:
    """Require the selected record's exact bytes to satisfy frozen handoff v1."""
    try:
        parsed = handoff_core.parse_canonical_json(raw)
        if dict(parsed) != dict(handoff):
            raise handoff_core.HandoffValidationError("parsed handoff differs from selected object")
        handoff_core._schema_validate(parsed)
        handoff_core.validate_handoff_semantics(parsed)
    except (handoff_core.HandoffValidationError, KeyError, TypeError, ValueError) as exc:
        _refuse("SELECTION_HANDOFF_INVALID", f"{label} violates frozen handoff contract: {exc}")


def _evidence_cache_key(evidence_ref: Mapping[str, object]) -> tuple[object, ...]:
    locator = evidence_ref.get("locator")
    assert isinstance(locator, Mapping)
    return (
        locator.get("type"),
        locator.get("path"),
        locator.get("object_id"),
        evidence_ref.get("source_revision"),
        evidence_ref.get("sha256"),
    )


def _verify_all_evidence_refs(
    repo_root: Path, document: Mapping[str, object]
) -> dict[tuple[object, ...], bytes]:
    """Validate all non-Frozen-Core refs and cache exact committed bytes."""

    refs: list[Mapping[str, object]] = []
    candidates = document["candidates"]
    assert isinstance(candidates, list)
    for candidate in candidates:
        assert isinstance(candidate, Mapping)
        review = candidate["feature_review"]
        stale = candidate["stale_base"]
        assert isinstance(review, Mapping) and isinstance(stale, Mapping)
        refs.extend([review["ref"], stale["evidence_ref"]])  # type: ignore[list-item]
        refs.extend(candidate["evidence_refs"])  # type: ignore[arg-type]
        refs.extend(problem["ref"] for problem in candidate["problems"])  # type: ignore[index]
        refs.extend(delta["ref"] for delta in candidate["deltas"])  # type: ignore[index]
    for pair in document["pairwise"]:  # type: ignore[union-attr]
        refs.extend(pair["supporting_evidence_refs"])  # type: ignore[index]
    for adjudication in document["adjudications"]:  # type: ignore[union-attr]
        refs.extend(adjudication["evidence_refs"])  # type: ignore[index]
    for constraint in document["integration_order"]["constraints"]:  # type: ignore[index]
        refs.extend(constraint["evidence_refs"])

    cache: dict[tuple[object, ...], bytes] = {}
    for evidence_ref in refs:
        if not isinstance(evidence_ref, Mapping):
            _refuse("EVIDENCE_INVALID", "evidence reference must be an object")
        key = _evidence_cache_key(evidence_ref)
        if key in cache:
            continue
        try:
            exact_bytes = _verified_bytes(repo_root, evidence_ref)
        except (GitEvidenceError, OSError, ValueError) as exc:
            _refuse("EVIDENCE_INVALID", str(exc))
        cache[key] = exact_bytes
    return cache


def _binding_json(
    repo_root: Path,
    evidence_ref: Mapping[str, object],
    label: str,
    evidence_cache: Mapping[tuple[object, ...], bytes],
) -> Mapping[str, object]:
    try:
        exact_bytes = evidence_cache.get(_evidence_cache_key(evidence_ref))
        if exact_bytes is None:
            exact_bytes = _verified_bytes(repo_root, evidence_ref)
        return _json_artifact(exact_bytes, label)
    except (GitEvidenceError, OSError, ValueError) as exc:
        _refuse("EVIDENCE_INVALID", str(exc))


def _verify_receipt_evidence_collection(
    task_id: str,
    candidate_items: Sequence[Mapping[str, object]],
    receipt: Mapping[str, object],
    keys: tuple[str, ...],
    id_field: str,
    ids_key: str,
    code: str,
    label: str,
) -> None:
    receipt_ids = receipt.get(ids_key)
    candidate_ids = [item[id_field] for item in candidate_items]
    if receipt_ids is not None:
        _check_equal(receipt_ids, candidate_ids, code, f"{task_id} {label} IDs")

    receipt_items = None
    for key in keys:
        if key in receipt:
            receipt_items = receipt[key]
            break

    if not candidate_items:
        if receipt_items is not None:
            _check_equal(receipt_items, [], code, f"{task_id} {label} evidence")
        return

    if not isinstance(receipt_items, Sequence) or isinstance(receipt_items, (str, bytes, bytearray)):
        _refuse(code, f"{task_id} receipt must bind {label} immutable evidence references/digests")

    if len(receipt_items) != len(candidate_items):
        _refuse(code, f"{task_id} receipt {label} count does not match candidate {label} count")

    for cand_item, rec_item in zip(candidate_items, receipt_items):
        if not isinstance(rec_item, Mapping):
            _refuse(code, f"{task_id} receipt {label} entry must be an object")
        _check_equal(rec_item.get(id_field), cand_item[id_field], code, f"{task_id} {label} identity")

        rec_sha = rec_item.get("sha256")
        rec_ref = rec_item.get("ref")
        if rec_sha is None and rec_ref is None:
            _refuse(code, f"{task_id} receipt {label} entry must bind an immutable ref or sha256")

        if rec_sha is not None:
            _check_equal(rec_sha, cand_item["sha256"], code, f"{task_id} {label} digest binding")
        if rec_ref is not None:
            _check_equal(rec_ref, cand_item["ref"], code, f"{task_id} {label} reference binding")


def _verify_candidate_bindings(
    repo_root: Path,
    candidate: Mapping[str, object],
    evidence_cache: Mapping[tuple[object, ...], bytes],
    selection: Mapping[str, object],
) -> None:
    task_id = str(candidate["task_id"])
    receipt_ref = _receipt_ref(candidate)
    receipt = _binding_json(repo_root, receipt_ref, f"{task_id} terminal receipt", evidence_cache)

    _check_equal(receipt.get("task_id"), task_id, "CANDIDATE_TASK_MISMATCH", f"{task_id} receipt task_id")
    _check_equal(receipt.get("candidate_sha"), candidate["candidate_sha"], "CANDIDATE_EVIDENCE_MISMATCH", f"{task_id} candidate_sha")
    _check_equal(receipt.get("tree_sha"), candidate["tree_sha"], "CANDIDATE_EVIDENCE_MISMATCH", f"{task_id} tree_sha")
    handoff = _selected_handoff(repo_root, candidate, selection, evidence_cache)
    matrix_refs = candidate.get("evidence_refs")
    if not isinstance(matrix_refs, list):
        _refuse("SELECTION_HANDOFF_MISMATCH", f"{task_id} candidate evidence_refs are malformed")
    carried_refs = {json.dumps(ref, sort_keys=True, separators=(",", ":")) for ref in matrix_refs if isinstance(ref, Mapping)}
    for handoff_ref in handoff_core._all_refs(handoff):
        if json.dumps(handoff_ref, sort_keys=True, separators=(",", ":")) not in carried_refs:
            _refuse("SELECTION_HANDOFF_MISMATCH", f"{task_id} matrix omits an immutable reference carried by the selected handoff")
    for source_field, matrix_field, code in (
        ("generation_id", "candidate_generation", "CANDIDATE_GENERATION_MISMATCH"),
        ("candidate_sha", "candidate_sha", "CANDIDATE_EVIDENCE_MISMATCH"),
        ("tree_sha", "tree_sha", "CANDIDATE_EVIDENCE_MISMATCH"),
        ("base_sha", "base_sha", "STALE_BASE_MISMATCH"),
        ("changed_paths", "changed_paths", "CANDIDATE_EVIDENCE_MISMATCH"),
        ("consumed_contracts", "consumed_contracts", "CONTRACT_FINGERPRINT_MISMATCH"),
        ("produced_contracts", "produced_contracts", "CONTRACT_FINGERPRINT_MISMATCH"),
        ("problems", "problems", "PROBLEM_EVIDENCE_MISMATCH"),
        ("deltas", "deltas", "DELTA_EVIDENCE_MISMATCH"),
        ("owner", "owner", "CANDIDATE_EVIDENCE_MISMATCH"),
        ("allowed_mechanical_action", "allowed_mechanical_action", "CANDIDATE_EVIDENCE_MISMATCH"),
    ):
        _check_equal(handoff.get(source_field), candidate[matrix_field], code, f"{task_id} selected handoff {source_field}")
    stale = handoff.get("stale_base")
    review = handoff.get("feature_review")
    if not isinstance(stale, Mapping) or not isinstance(review, Mapping):
        _refuse("SELECTION_HANDOFF_MISMATCH", f"{task_id} selected handoff lacks review or stale-base snapshot")
    selected_review = review
    _check_equal(stale.get("status"), candidate["stale_base"]["status"], "STALE_BASE_MISMATCH", f"{task_id} stale status")  # type: ignore[index]
    _check_equal(stale.get("compared_integration_head_sha"), candidate["compared_integration_head_sha"], "STALE_BASE_MISMATCH", f"{task_id} compared head")
    snapshots = handoff.get("contract_snapshot_refs")
    if not isinstance(snapshots, Mapping):
        _refuse("CONTRACT_FINGERPRINT_MISMATCH", f"{task_id} handoff lacks contract snapshot references")
    for key, field in (("consumed", "consumed_contracts"), ("produced", "produced_contracts")):
        snapshot = snapshots.get(key)
        if not isinstance(snapshot, Mapping) or snapshot.get("contracts") != candidate[field]:
            _refuse("CONTRACT_FINGERPRINT_MISMATCH", f"{task_id} {key} contract snapshot differs from matrix")
        snapshot_ref = snapshot.get("snapshot_ref")
        if not isinstance(snapshot_ref, Mapping) or not any(isinstance(ref, Mapping) and dict(ref) == dict(snapshot_ref) for ref in candidate["evidence_refs"]):  # type: ignore[index]
            _refuse("CONTRACT_FINGERPRINT_MISMATCH", f"{task_id} {key} contract snapshot ref is not carried by the matrix")
        snapshot_artifact = _binding_json(repo_root, snapshot_ref, f"{task_id} {key} contract snapshot", evidence_cache)
        _check_equal(snapshot_artifact.get("contracts"), snapshot.get("contracts"), "CONTRACT_FINGERPRINT_MISMATCH", f"{task_id} {key} contract snapshot bytes")

    feature_review = candidate["feature_review"]
    assert isinstance(feature_review, Mapping)
    review_ref = feature_review["ref"]
    assert isinstance(review_ref, Mapping)
    review = _binding_json(repo_root, review_ref, f"{task_id} feature review", evidence_cache)
    for field in ("task_id", "candidate_sha", "tree_sha", "candidate_generation"):
        _check_equal(
            review.get(field),
            candidate["candidate_generation"] if field == "candidate_generation" else candidate[field],
            "REVIEW_GENERATION_MISMATCH",
            f"{task_id} feature review {field}",
        )
    matrix_review = candidate["feature_review"]
    assert isinstance(matrix_review, Mapping)
    for source_field, matrix_field in (("status", "status"), ("ref", "ref"), ("sha256", "sha256")):
        actual = review.get("status") if source_field == "status" else review_ref if source_field == "ref" else review_ref.get("sha256")
        _check_equal(actual, matrix_review.get(matrix_field), "REVIEW_EVIDENCE_MISMATCH", f"{task_id} feature review {source_field}")
        _check_equal(selected_review.get(source_field), matrix_review.get(matrix_field), "REVIEW_EVIDENCE_MISMATCH", f"{task_id} selected review {source_field}")
    _check_equal(review.get("status"), feature_review["status"], "REVIEW_EVIDENCE_MISMATCH", f"{task_id} feature review status")
    _check_equal(feature_review["sha256"], review_ref["sha256"], "REVIEW_EVIDENCE_MISMATCH", f"{task_id} feature review digest")

    stale_base = candidate["stale_base"]
    assert isinstance(stale_base, Mapping)
    stale_ref = stale_base["evidence_ref"]
    assert isinstance(stale_ref, Mapping)
    stale = _binding_json(repo_root, stale_ref, f"{task_id} stale-base evidence", evidence_cache)
    for field in ("task_id", "candidate_sha", "candidate_generation", "base_sha", "compared_integration_head_sha", "status"):
        expected = stale_base.get(field) if field in {"status", "compared_integration_head_sha"} else candidate.get(field)
        _check_equal(stale.get(field), expected, "STALE_BASE_MISMATCH", f"{task_id} stale-base {field}")
    _check_equal(stale_base["compared_integration_head_sha"], candidate["compared_integration_head_sha"], "STALE_BASE_MISMATCH", f"{task_id} compared head")

    for field, identifier, code, label in (
        ("problems", "problem_id", "PROBLEM_EVIDENCE_MISMATCH", "Problem"),
        ("deltas", "delta_id", "DELTA_EVIDENCE_MISMATCH", "contract delta"),
    ):
        for item in candidate[field]:  # type: ignore[index]
            evidence_ref = item["ref"]
            artifact = _binding_json(repo_root, evidence_ref, f"{task_id} {label} evidence", evidence_cache)
            _check_equal(artifact.get(identifier), item[identifier], code, f"{task_id} {label} identity")
            _check_equal(artifact.get("task_id"), task_id, code, f"{task_id} {label} task_id")
            _check_equal(artifact.get("candidate_generation"), candidate["candidate_generation"], code, f"{task_id} {label} candidate_generation")
            _check_equal(item["sha256"], evidence_ref["sha256"], code, f"{task_id} {label} digest binding")

    for contract in [*candidate["consumed_contracts"], *candidate["produced_contracts"]]:  # type: ignore[index]
        fingerprint = str(contract["fingerprint"])
        try:
            object_type = _run_git(repo_root, "cat-file", "-t", fingerprint).decode("ascii").strip()
        except GitEvidenceError as exc:
            _refuse("CONTRACT_FINGERPRINT_MISMATCH", f"{task_id} contract fingerprint is not an immutable Git object: {exc}")
        if object_type != "blob":
            _refuse("CONTRACT_FINGERPRINT_MISMATCH", f"{task_id} contract fingerprint must identify a Git blob")


def verify_matrix_identity_and_evidence(
    document: Mapping[str, object],
    raw_bytes: bytes,
    repo_root: Path,
) -> None:
    """Verify Task 4 root, candidate identity, evidence, digest, and bytes."""

    _schema_validate(document)
    if document["root_task_ids"] != list(ROOT_TASK_IDS):
        _refuse("ROOT_SET_MISMATCH", "root_task_ids must equal the exact ordered six-root vector")

    candidates = document["candidates"]
    assert isinstance(candidates, list)
    candidate_task_ids = [candidate["task_id"] for candidate in candidates]  # type: ignore[index]
    if candidate_task_ids != list(ROOT_TASK_IDS):
        _refuse("CANDIDATE_ROOT_SET_MISMATCH", "candidates must contain exactly one candidate per root in root order")

    repo_root = Path(repo_root)
    for candidate in candidates:
        assert isinstance(candidate, Mapping)
        try:
            identity = resolve_candidate_identity(repo_root, candidate)
            require_commit(repo_root, candidate["base_sha"], "base_sha")
            require_commit(repo_root, candidate["compared_integration_head_sha"], "compared_integration_head_sha")
        except (GitEvidenceError, OSError, ValueError) as exc:
            _refuse("CANDIDATE_IDENTITY_INVALID", str(exc))
        if identity.task_id != candidate["task_id"]:
            _refuse("CANDIDATE_TASK_MISMATCH", f"candidate identity task_id does not match {candidate['task_id']}")

    # Resolve every ordinary evidence reference to its exact committed blob.
    evidence_cache = _verify_all_evidence_refs(repo_root, document)

    selection_manifest = _selection_manifest_for_matrix(candidates, evidence_cache)
    selections = selection_manifest.get("selections")
    if not isinstance(selections, list) or len(selections) != len(ROOT_TASK_IDS):
        _refuse("SELECTION_MANIFEST_INVALID", "selection manifest must contain the exact six-root vector")

    # The candidate receipt, review, stale-base proof, Problems, deltas, and
    # contract fingerprints are all cross-bound to the selected immutable generation.
    for candidate, selection in zip(candidates, selections, strict=True):
        assert isinstance(candidate, Mapping)
        assert isinstance(selection, Mapping)
        _verify_candidate_bindings(repo_root, candidate, evidence_cache, selection)

    frozen_core = document["frozen_core"]
    assert isinstance(frozen_core, Mapping)
    frozen_ref = frozen_core["ref"]
    assert isinstance(frozen_ref, Mapping)
    try:
        frozen_bytes = _verified_bytes(repo_root, frozen_ref)
    except (GitEvidenceError, OSError, ValueError) as exc:
        _refuse("FROZEN_CORE_INVALID", str(exc))
    actual_frozen_digest = hashlib.sha256(frozen_bytes).hexdigest()
    if frozen_core["sha256"] != actual_frozen_digest:
        _refuse("FROZEN_CORE_DIGEST_MISMATCH", "frozen_core.sha256 does not match the referenced immutable bytes")

    try:
        actual_matrix_digest = compute_matrix_digest(document)
    except (TypeError, ValueError) as exc:
        _refuse("MATRIX_DIGEST_MISMATCH", f"matrix cannot be canonically digested: {exc}")
    if document["matrix_digest"] != actual_matrix_digest:
        _refuse("MATRIX_DIGEST_MISMATCH", "matrix_digest does not match the canonical document digest")

    try:
        expected_raw_bytes = canonical_json_bytes(document)
    except (TypeError, ValueError) as exc:
        _refuse("NONCANONICAL_BYTES", f"matrix cannot be serialized canonically: {exc}")
    if not isinstance(raw_bytes, bytes) or raw_bytes != expected_raw_bytes:
        _refuse("NONCANONICAL_BYTES", "raw_bytes must exactly equal canonical UTF-8 JSON including matrix_digest")
    return None
