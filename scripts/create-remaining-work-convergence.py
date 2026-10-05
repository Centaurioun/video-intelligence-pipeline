#!/usr/bin/env python3
"""Create a G01 matrix from one immutable, committed evidence manifest."""

from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import sys
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.remaining_work_convergence import (
    ConvergenceMatrixError,
    ROOT_TASK_IDS,
    _verified_bytes,
)
from scripts.remaining_work_convergence_canonical import canonical_json_bytes, compute_matrix_digest
from scripts.remaining_work_convergence_evidence import _run_git, require_commit
from scripts.remaining_work_convergence_pairs import verify_complete_matrix
from scripts import g01_root_selection as selection_core


def _fail(code: str, message: str) -> None:
    raise ConvergenceMatrixError(code, message)


def _load_committed_record(repo_root: Path, reference: object, label: str) -> Mapping[str, object]:
    if not isinstance(reference, Mapping):
        _fail("WRITER_INPUT_INVALID", f"{label} must be a typed immutable Git evidence reference")
    try:
        raw = _verified_bytes(repo_root, reference)
        value = json.loads(
            raw.decode("utf-8"),
            parse_constant=lambda item: _fail("WRITER_EVIDENCE_INVALID", f"non-finite JSON value: {item}"),
            object_pairs_hook=_unique_object,
        )
    except ConvergenceMatrixError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, OSError, ValueError) as exc:
        _fail("WRITER_EVIDENCE_INVALID", f"{label} is not valid committed UTF-8 JSON: {exc}")
    if not isinstance(value, Mapping):
        _fail("WRITER_EVIDENCE_INVALID", f"{label} must contain a JSON object")
    return value


def _load_records(repo_root: Path, references: object, label: str) -> list[Mapping[str, object]]:
    if not isinstance(references, Sequence) or isinstance(references, (str, bytes, bytearray)):
        _fail("WRITER_INPUT_INVALID", f"{label} must be a sequence of committed evidence references")
    return [_load_committed_record(repo_root, reference, f"{label}[{index}]") for index, reference in enumerate(references)]


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _validate_selection_manifest(
    repo_root: Path, manifest: Mapping[str, object], manifest_ref: Mapping[str, object]
) -> list[Mapping[str, object]]:
    """Validate the frozen selection contract and return its sole root vector."""
    try:
        raw = _verified_bytes(Path(repo_root), manifest_ref)
        parsed = selection_core.parse_selection_manifest(raw)
    except (ConvergenceMatrixError, selection_core.SelectionValidationError, OSError, ValueError) as exc:
        _fail("SELECTION_MANIFEST_INVALID", f"committed selection manifest is invalid: {exc}")
    if dict(manifest) != parsed:
        _fail("SELECTION_MANIFEST_INVALID", "selection object differs from its exact committed bytes")
    selections = parsed.get("selections")
    if not isinstance(selections, list):
        _fail("SELECTION_MANIFEST_INVALID", "selection manifest has no ordered selections")
    return selections


def _selection_candidates(
    repo_root: Path, selection_manifest_ref: Mapping[str, object]
) -> list[dict[str, object]]:
    manifest = _load_committed_record(repo_root, selection_manifest_ref, "selection_manifest")
    try:
        raw = _verified_bytes(repo_root, selection_manifest_ref)
        parsed = selection_core.parse_selection_manifest(raw)
    except (ConvergenceMatrixError, selection_core.SelectionValidationError, OSError, ValueError) as exc:
        _fail("SELECTION_MANIFEST_INVALID", f"committed selection manifest is invalid: {exc}")
    if dict(manifest) != parsed:
        _fail("SELECTION_MANIFEST_INVALID", "selection object differs from its exact committed bytes")
    selections = _validate_selection_manifest(repo_root, parsed, selection_manifest_ref)
    rows: list[dict[str, object]] = []
    for task_id, selection in zip(ROOT_TASK_IDS, selections, strict=True):
        if selection.get("task_id") != task_id:
            _fail("SELECTION_MANIFEST_INVALID", "selection roots are missing, extra, or reordered")
        handoff_ref = selection["handoff_ref"]
        checkpoint_ref = selection["controller_checkpoint_ref"]
        if not isinstance(handoff_ref, Mapping) or not isinstance(checkpoint_ref, Mapping):
            _fail("SELECTION_MANIFEST_INVALID", f"{task_id} selection refs are malformed")
        handoff = _load_committed_record(repo_root, handoff_ref, f"{task_id} selected handoff")
        generation = selection["generation_id"]
        for field, expected in (("task_id", task_id), ("generation_id", generation),
                                ("candidate_sha", handoff.get("candidate_sha")),
                                ("tree_sha", handoff.get("tree_sha"))):
            if handoff.get(field) != expected:
                _fail("SELECTION_HANDOFF_MISMATCH", f"{task_id} selected handoff {field} differs from selection")
        if selection.get("root_ledger_head_sha") != handoff_ref.get("source_revision"):
            _fail("SELECTION_HANDOFF_MISMATCH", f"{task_id} selected ledger head differs from exact handoff revision")
        review = handoff.get("feature_review")
        stale = handoff.get("stale_base")
        if not isinstance(review, Mapping) or not isinstance(stale, Mapping):
            _fail("SELECTION_HANDOFF_MISMATCH", f"{task_id} selected handoff lacks review or stale-base evidence")
        evidence_refs = [selection_manifest_ref, handoff_ref, checkpoint_ref]
        evidence_refs.extend(handoff.get("evidence_refs", []))
        evidence_refs.extend(handoff.get("terminal_receipt_refs", []))
        evidence_refs.extend(handoff.get("contract_snapshot_refs", {}).get(key, {}).get("snapshot_ref")
                             for key in ("consumed", "produced"))
        evidence_refs.extend([review.get("ref"), stale.get("evidence_ref")])
        evidence_refs.extend(item.get("ref") for item in handoff.get("problems", []))
        evidence_refs.extend(item.get("ref") for item in handoff.get("deltas", []))
        if any(not isinstance(ref, Mapping) for ref in evidence_refs):
            _fail("SELECTION_HANDOFF_MISMATCH", f"{task_id} selected handoff has incomplete immutable evidence refs")
        unique_refs = {json.dumps(ref, sort_keys=True, separators=(",", ":")): dict(ref) for ref in evidence_refs}  # type: ignore[arg-type]
        ordered_refs = [unique_refs[key] for key in sorted(unique_refs)]
        rows.append({
            "task_id": task_id,
            "candidate_sha": handoff["candidate_sha"],
            "tree_sha": handoff["tree_sha"],
            "candidate_generation": generation,
            "base_sha": handoff["base_sha"],
            "feature_review": {"status": review["status"], "ref": review["ref"], "sha256": review["sha256"]},
            "changed_paths": handoff["changed_paths"],
            "consumed_contracts": handoff["consumed_contracts"],
            "produced_contracts": handoff["produced_contracts"],
            "stale_base": {"status": stale["status"], "compared_integration_head_sha": stale["compared_integration_head_sha"], "evidence_ref": stale["evidence_ref"]},
            "compared_integration_head_sha": stale["compared_integration_head_sha"],
            "problems": handoff["problems"],
            "deltas": handoff["deltas"],
            "evidence_refs": ordered_refs,
            "owner": handoff["owner"],
            "allowed_mechanical_action": handoff["allowed_mechanical_action"],
        })
    return rows


def build_matrix_document(
    selection_manifest_ref: Mapping[str, object],
    pair_records: Sequence[Mapping[str, object]],
    adjudications: Sequence[Mapping[str, object]],
    constraints: Sequence[Mapping[str, object]],
    frozen_core_ref: Mapping[str, object],
    repo_root: Path,
) -> dict[str, object]:
    """Build and fully verify a canonical matrix from committed JSON record refs.

    Every sequence item is an immutable evidence reference to a committed JSON
    object. Pair, adjudication, and constraint rows are materialized by reading
    those exact Git blobs; callers cannot substitute mutable branch or path data.
    """

    root = Path(repo_root)
    candidates = _selection_candidates(root, selection_manifest_ref)
    pairs = _load_records(root, pair_records, "pair_records")
    expected_pair_count = len(ROOT_TASK_IDS) * (len(ROOT_TASK_IDS) - 1) // 2
    if len(pairs) != expected_pair_count:
        _fail("PAIR_VECTOR_MISMATCH", "pair evidence must contain the exact 15-root-pair vector")
    adjudication_rows = _load_records(root, adjudications, "adjudications")
    constraint_rows = _load_records(root, constraints, "constraints")
    if not isinstance(frozen_core_ref, Mapping):
        _fail("WRITER_INPUT_INVALID", "frozen_core_ref must be immutable committed evidence")

    document: dict[str, object] = {
        "schema_version": "convergence-matrix.v1",
        "artifact_kind": "G01_CONVERGENCE_MATRIX",
        "frozen_core": {"ref": dict(frozen_core_ref), "sha256": frozen_core_ref.get("sha256")},
        "root_task_ids": list(ROOT_TASK_IDS),
        "candidates": [dict(row) for row in candidates],
        "pairwise": [dict(row) for row in pairs],
        "adjudications": [dict(row) for row in adjudication_rows],
        "integration_order": {"constraints": [dict(row) for row in constraint_rows]},
        "matrix_digest": "",
    }
    try:
        document["matrix_digest"] = compute_matrix_digest(document)
        raw = canonical_json_bytes(document)
    except (TypeError, ValueError) as exc:
        _fail("MATRIX_DIGEST_MISMATCH", f"matrix cannot be canonically serialized: {exc}")
    verify_complete_matrix(document, raw, root)
    return document


def write_matrix(
    *,
    selection_manifest_ref: Mapping[str, object],
    pair_records: Sequence[Mapping[str, object]],
    adjudications: Sequence[Mapping[str, object]],
    constraints: Sequence[Mapping[str, object]],
    frozen_core_ref: Mapping[str, object],
    repo_root: Path,
    output_path: Path,
) -> dict[str, object]:
    """Verify all inputs, then atomically create output without replacing it."""

    document = build_matrix_document(
        selection_manifest_ref,
        pair_records,
        adjudications,
        constraints,
        frozen_core_ref,
        repo_root,
    )
    raw = canonical_json_bytes(document)
    # Reverify the exact bytes immediately before any output-directory mutation.
    verify_complete_matrix(document, raw, Path(repo_root))

    destination = Path(output_path)
    if destination.exists():
        try:
            existing = destination.read_bytes()
        except OSError as exc:
            _fail("OUTPUT_READ_FAILED", str(exc))
        if existing == raw:
            return document
        _fail("OUTPUT_EXISTS", "output already exists with different canonical bytes; choose a new attempt path")

    parent = destination.parent
    try:
        parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        _fail("OUTPUT_CREATE_FAILED", str(exc))

    temporary_path: Path | None = None
    try:
        fd, temporary_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=parent)
        temporary_path = Path(temporary_name)
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            # Hard-link creation is atomic and fails if destination already exists.
            os.link(temporary_path, destination)
        except FileExistsError:
            existing = destination.read_bytes()
            if existing == raw:
                return document
            _fail("OUTPUT_EXISTS", "output already exists with different canonical bytes; choose a new attempt path")
        try:
            directory_fd = os.open(parent, os.O_RDONLY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except OSError:
            # The exclusive final link already exists; directory fsync support is
            # platform-dependent and does not change its verified contents.
            pass
        return document
    except ConvergenceMatrixError:
        raise
    except OSError as exc:
        code = "OUTPUT_EXISTS" if exc.errno == errno.EEXIST else "OUTPUT_CREATE_FAILED"
        _fail(code, str(exc))
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass


def _read_manifest(repo_root: Path, revision: str, path: str) -> Mapping[str, object]:
    commit = require_commit(repo_root, revision, "input_commit")
    if not isinstance(path, str) or not path or path.startswith("/") or ".." in path.split("/"):
        _fail("WRITER_INPUT_INVALID", "input_path must be repository-relative")
    try:
        blob = _run_git(repo_root, "rev-parse", "--verify", f"{commit}:{path}").decode("ascii").strip()
        if _run_git(repo_root, "cat-file", "-t", blob).decode("ascii").strip() != "blob":
            _fail("WRITER_INPUT_INVALID", "input_path must resolve to a committed blob")
        raw = _run_git(repo_root, "cat-file", "blob", blob)
        value = json.loads(raw.decode("utf-8"), parse_constant=lambda item: _fail("WRITER_INPUT_INVALID", f"non-finite JSON value: {item}"), object_pairs_hook=_unique_object)
    except ConvergenceMatrixError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, OSError, ValueError) as exc:
        _fail("WRITER_INPUT_INVALID", f"committed evidence manifest is invalid: {exc}")
    if not isinstance(value, Mapping):
        _fail("WRITER_INPUT_INVALID", "committed evidence manifest must be a JSON object")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--input-commit", required=True)
    parser.add_argument("--input-path", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        manifest = _read_manifest(args.repo_root, args.input_commit, args.input_path)
        write_matrix(
            selection_manifest_ref=manifest["selection_manifest_ref"],
            pair_records=manifest["pair_records"],
            adjudications=manifest["adjudications"],
            constraints=manifest["constraints"],
            frozen_core_ref=manifest["frozen_core_ref"],
            repo_root=args.repo_root,
            output_path=args.output,
        )
        return 0
    except ConvergenceMatrixError as exc:
        print(
            json.dumps(
                {"error_code": exc.code, "message": exc.message, "status": "BLOCKED"},
                separators=(",", ":"),
            ),
            file=sys.stderr,
        )
        return 2
    except (KeyError, TypeError, ValueError, OSError) as exc:
        print(
            json.dumps(
                {"error_code": "WRITER_INPUT_INVALID", "message": str(exc), "status": "BLOCKED"},
                separators=(",", ":"),
            ),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
