#!/usr/bin/env python3
"""CLI wrapper to construct the immutable G01 six-root selection manifest.

This CLI requires six explicit immutable selection inputs and six explicit
immutable history inputs in the mandatory Frozen Core order:
    1 H3-A07
    2 H3-B05
    3 H3-C05
    4 H3-D05
    5 H3-E05
    6 H3-F03

It performs no Atlas lookup, branch-tip resolution, directory scanning,
timestamp winning, or "latest" discovery. All inputs are caller-supplied.
Manifest validation is delegated directly to ``g01_root_selection``.
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from scripts import g01_root_candidate_handoff as handoff_core
from scripts import g01_root_selection as selection_core

ROOT_TASK_IDS = selection_core.ROOT_TASK_IDS


class CliValidationError(ValueError):
    """Raised when CLI argument parsing or input loading fails."""


def _parse_task_binding(entry: str, param_name: str) -> tuple[str, Path]:
    if "=" not in entry:
        raise CliValidationError(f"{param_name} must be in TASK_ID=PATH format, got: {entry!r}")
    task_id, path_str = entry.split("=", 1)
    task_id = task_id.strip()
    path_str = path_str.strip()
    if not task_id or not path_str:
        raise CliValidationError(f"{param_name} must have non-empty TASK_ID and PATH, got: {entry!r}")
    path = Path(path_str).resolve()
    if not path.is_file():
        raise CliValidationError(f"{param_name} target is not an existing file: {path_str}")
    return task_id, path


def _load_json_file(path: Path) -> dict[str, Any]:
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise CliValidationError(f"could not read file {path}: {exc}") from exc
    try:
        data = handoff_core.parse_canonical_json(content)
    except Exception as exc:
        raise CliValidationError(f"failed to parse canonical JSON from {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise CliValidationError(f"content of {path} must be a JSON object")
    return data


def _process_history_input(data: dict[str, Any]) -> dict[str, Any]:
    history = dict(data)
    records = history.get("records")
    if isinstance(records, list):
        processed_records = []
        for rec in records:
            item = dict(rec)
            raw_bytes = item.get("bytes")
            if isinstance(raw_bytes, str):
                item["bytes"] = raw_bytes.encode("utf-8")
            processed_records.append(item)
        history["records"] = processed_records
    repos = history.get("repositories")
    if isinstance(repos, dict):
        history["repositories"] = {k: Path(v).resolve() for k, v in repos.items()}
    cand_repo = history.get("candidate_repository")
    if cand_repo:
        history["candidate_repository"] = Path(cand_repo).resolve()
    return history


def _validate_ordered_bindings(
    raw_bindings: list[str],
    param_name: str,
) -> list[tuple[str, Path]]:
    if len(raw_bindings) != len(ROOT_TASK_IDS):
        raise CliValidationError(
            f"exactly six {param_name} arguments required; got {len(raw_bindings)}"
        )
    parsed = [_parse_task_binding(arg, param_name) for arg in raw_bindings]
    task_order = tuple(task_id for task_id, _ in parsed)
    if task_order != ROOT_TASK_IDS:
        raise CliValidationError(
            f"{param_name} inputs must match frozen root order {ROOT_TASK_IDS}; got {task_order}"
        )
    return parsed


def _write_atomic(target_path: Path, data: bytes) -> None:
    if target_path.exists():
        if target_path.is_file():
            existing = target_path.read_bytes()
            if existing == data:
                return
            raise CliValidationError(
                f"conflicting destination file already exists: {target_path}"
            )
        raise CliValidationError(
            f"destination already exists and is not a regular file: {target_path}"
        )

    target_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_fd, tmp_file = tempfile.mkstemp(
        prefix=".tmp_selection_manifest_",
        dir=str(target_path.parent),
    )
    try:
        with os.fdopen(tmp_fd, "wb") as f:
            f.write(data)
        os.replace(tmp_file, target_path)
    except BaseException:
        try:
            if os.path.exists(tmp_file):
                os.unlink(tmp_file)
        except OSError:
            pass
        raise


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        allow_abbrev=False,
    )
    parser.add_argument(
        "--selection",
        action="append",
        required=True,
        help="Explicit immutable selection input in TASK_ID=PATH format (repeated 6 times in frozen order)",
    )
    parser.add_argument(
        "--history",
        action="append",
        required=True,
        help="Explicit immutable history input in TASK_ID=PATH format (repeated 6 times in frozen order)",
    )
    parser.add_argument(
        "--approved-target-identity",
        required=True,
        help="Explicit approved integration target identity",
    )
    parser.add_argument(
        "--created-by",
        required=True,
        help="Deterministic actor or lane creating the manifest",
    )
    parser.add_argument(
        "--created-at",
        required=True,
        help="Explicit caller-supplied deterministic ISO timestamp",
    )
    parser.add_argument(
        "--repository-revision",
        required=True,
        help="Explicit caller-supplied repository revision commit SHA",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Destination path for canonical selection manifest output",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        args = parse_arguments(argv)

        parsed_selections = _validate_ordered_bindings(args.selection, "--selection")
        parsed_histories = _validate_ordered_bindings(args.history, "--history")

        selections: list[dict[str, Any]] = []
        for task_id, path in parsed_selections:
            data = _load_json_file(path)
            if data.get("task_id") != task_id:
                raise CliValidationError(
                    f"selection file {path} has task_id {data.get('task_id')!r}, expected {task_id!r}"
                )
            selections.append(data)

        histories: list[dict[str, Any]] = []
        for task_id, path in parsed_histories:
            data = _load_json_file(path)
            if data.get("task_id") != task_id:
                raise CliValidationError(
                    f"history file {path} has task_id {data.get('task_id')!r}, expected {task_id!r}"
                )
            histories.append(_process_history_input(data))

        manifest = selection_core.build_selection_manifest(
            selections,
            histories=histories,
            approved_target_identity=args.approved_target_identity,
            created_by=args.created_by,
            created_at=args.created_at,
            repository_revision=args.repository_revision,
        )

        canonical_bytes = selection_core.selection_manifest_bytes(manifest)

        _write_atomic(Path(args.output).resolve(), canonical_bytes)
        return 0
    except (CliValidationError, selection_core.SelectionValidationError) as exc:
        print(f"G01_ROOT_SELECTION_CLI_ERROR: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"G01_ROOT_SELECTION_CLI_ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
