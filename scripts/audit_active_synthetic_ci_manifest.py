#!/usr/bin/env python3
"""Fail-closed auditor and shard resolver for ACTIVE_SYNTHETIC_CI_MANIFEST.json.

Scans ``tests/**/test_*.py`` and ``experiments/persistent_local_index/tests/test_*.py``
(excluding configured parked prefixes such as ``tests/gate3/``) and verifies 1:1
coverage against the versioned JSON manifest.
Exits non-zero on any unclassified active test module, dangling manifest path,
duplicate entry, parked path inclusion, invalid or inconsistent tier/shard/
workflow assignment, empty shard, or missing rationale for non-sharded tiers.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _active_synthetic_ci_manifest_rules import (
    COLLECTION_OUTCOME_KEYS,
    OUTCOME_SCHEMA_VERSION,
    REQUIRED_TEST_ROOTS,
    TERMINAL_ITEM_OUTCOME_KEYS,
    VALID_TIERS,
    check_coverage_and_shards,
    check_header,
    collect_manifest_paths,
    has_prefix,
    parse_dedicated_workflows,
    parse_excluded_prefixes,
    parse_shards,
    validate_outcome_record,
)

DEFAULT_MANIFEST_REL = "docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json"
PERSISTENT_INDEX_TESTS_REL = Path("experiments/persistent_local_index/tests")
_PLUGIN_MODULE = "audit_active_synthetic_ci_manifest"
_CALL_OUTCOME_MAP: dict[tuple[str, bool], str] = {
    ("failed", False): "failed",
    ("failed", True): "failed",
    ("skipped", False): "skipped",
    ("skipped", True): "xfailed",
    ("passed", False): "passed",
    ("passed", True): "xpassed",
}


def _is_active_test_file(
    repo_root: Path,
    path: Path,
    excluded_prefixes: tuple[str, ...],
) -> str | None:
    if not path.is_file():
        return None
    rel = path.relative_to(repo_root).as_posix()
    return None if has_prefix(rel, excluded_prefixes) else rel


def _discover_root_modules(
    repo_root: Path,
    root_dir: Path,
    excluded_prefixes: tuple[str, ...],
) -> list[str]:
    return [
        rel
        for path in sorted(root_dir.rglob("test_*.py"))
        if (rel := _is_active_test_file(repo_root, path, excluded_prefixes)) is not None
    ]


def discover_active_test_modules(
    repo_root: Path,
    excluded_prefixes: tuple[str, ...],
    required_roots: tuple[str, ...] = REQUIRED_TEST_ROOTS,
) -> list[str]:
    """Return sorted POSIX-relative paths of all active non-parked test_*.py files."""
    discovered: list[str] = []
    for root_rel in required_roots:
        root_dir = repo_root / root_rel
        if not root_dir.is_dir():
            raise FileNotFoundError(f"required test root missing: {root_rel} ({root_dir})")
        discovered.extend(_discover_root_modules(repo_root, root_dir, excluded_prefixes))
    return sorted(discovered)


def _discover_required_roots(
    repo_root: Path,
    excluded_prefixes: tuple[str, ...],
    summary: dict[str, Any],
    errors: list[str],
) -> list[str]:
    discovered: list[str] = []
    for root_rel in REQUIRED_TEST_ROOTS:
        root_dir = repo_root / root_rel
        if not root_dir.is_dir():
            summary["missing_roots"].append(root_rel)
            errors.append(f"required test root missing: {root_rel} ({root_dir})")
            continue
        root_modules = _discover_root_modules(repo_root, root_dir, excluded_prefixes)
        summary["root_module_counts"][root_rel] = len(root_modules)
        if not root_modules:
            summary["empty_roots"].append(root_rel)
            errors.append(f"required test root is empty (no active test_*.py modules discovered): {root_rel}")
        else:
            discovered.extend(root_modules)
    return sorted(discovered)


def _load_manifest_payload(manifest_path: Path) -> tuple[dict[str, Any] | None, list[str]]:
    if not manifest_path.is_file():
        return None, [f"manifest file not found: {manifest_path}"]
    try:
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"failed to parse manifest JSON: {exc}"]
    if not isinstance(payload, dict):
        return None, ["manifest root must be a JSON object"]
    return payload, []


def _initial_summary(manifest_path: Path) -> dict[str, Any]:
    return {
        "manifest_path": manifest_path.as_posix(),
        "total_discovered": 0,
        "total_manifest_modules": 0,
        "tier_counts": {tier: 0 for tier in VALID_TIERS},
        "shard_counts": {},
        "root_module_counts": {},
        "missing_roots": [],
        "empty_roots": [],
        "unclassified": [],
        "dangling": [],
    }


def _audit_loaded_manifest(
    repo_root: Path,
    manifest_path: Path,
) -> tuple[list[str], dict[str, Any], dict[str, Any] | None]:
    summary = _initial_summary(manifest_path)
    payload, errors = _load_manifest_payload(manifest_path)
    if payload is None:
        return errors, summary, None

    check_header(payload, errors)
    excluded_prefixes = parse_excluded_prefixes(payload, errors)
    valid_shards = parse_shards(payload, errors)
    summary["shard_counts"] = {shard_id: 0 for shard_id in valid_shards}
    valid_workflows = parse_dedicated_workflows(repo_root, payload, errors)

    modules_raw = payload.get("modules")
    if not isinstance(modules_raw, list):
        errors.append("modules must be a JSON list")
        return errors, summary, payload

    discovered = _discover_required_roots(repo_root, excluded_prefixes, summary, errors)
    if summary["missing_roots"]:
        return errors, summary, payload

    summary["total_discovered"] = len(discovered)
    context = {
        "excluded_prefixes": excluded_prefixes,
        "valid_shards": valid_shards,
        "valid_workflows": valid_workflows,
        "tier_counts": summary["tier_counts"],
        "shard_counts": summary["shard_counts"],
    }
    manifest_paths = collect_manifest_paths(modules_raw, context, errors)
    summary["total_manifest_modules"] = len(manifest_paths)
    check_coverage_and_shards(discovered, manifest_paths, summary, errors)
    return errors, summary, payload


def audit_manifest(repo_root: Path, manifest_path: Path) -> tuple[list[str], dict[str, Any]]:
    """Validate manifest integrity and 1:1 active test coverage.

    Returns ``(errors, summary)``. An empty ``errors`` list indicates a clean pass.
    """
    errors, summary, _ = _audit_loaded_manifest(repo_root, manifest_path)
    return errors, summary


def _resolve_shard_paths(payload: dict[str, Any], shard_id: str) -> list[str]:
    return sorted(entry["test_path"] for entry in payload["modules"] if entry.get("shard") == shard_id)


def _find_missing_paths(repo_root: Path, paths: list[str]) -> list[str]:
    return [f"resolved shard path missing on disk: {rel}" for rel in paths if not (repo_root / rel).is_file()]


def list_shard_modules(repo_root: Path, manifest_path: Path, shard_id: str) -> tuple[list[str], list[str]]:
    """Audit manifest fail-closed and return ``(errors, test_paths)`` for ``shard_id``.

    Resolves paths from the single validated manifest snapshot returned by
    ``_audit_loaded_manifest`` (no second disk read) and assumes an immutable
    repository checkout between audit and pytest execution.
    """
    errors, _, payload = _audit_loaded_manifest(repo_root, manifest_path)
    if errors:
        return errors, []
    assert payload is not None
    if shard_id not in payload.get("shards", {}):
        return [f"unknown shard id: {shard_id!r}"], []
    paths = _resolve_shard_paths(payload, shard_id)
    if not paths:
        return [f"shard {shard_id!r} resolved to zero test modules"], []
    missing_errors = _find_missing_paths(repo_root, paths)
    return (missing_errors, []) if missing_errors else ([], paths)


def _write_text_atomically(output_file: Path, content: str) -> None:
    output_file.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".shard-list-", dir=str(output_file.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, output_file)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def _write_lines_atomically(output_file: Path, lines: list[str]) -> None:
    _write_text_atomically(output_file, "\n".join(lines) + "\n")


@dataclass(frozen=True)
class _OutcomeContext:
    shard_id: str
    selected_modules: list[str]
    repo_root: Path


def _strip_plugin_tokens(tokens: list[str]) -> list[str]:
    cleaned: list[str] = []
    idx = 0
    plugin_pair = ["-p", _PLUGIN_MODULE]
    while idx < len(tokens):
        if tokens[idx : idx + 2] == plugin_pair:
            idx += 2
            continue
        token = tokens[idx]
        if token != f"-p{_PLUGIN_MODULE}":
            cleaned.append(token)
        idx += 1
    return cleaned


def _clean_pytest_addopts_env() -> None:
    raw = os.environ.get("PYTEST_ADDOPTS")
    if not raw:
        return
    try:
        cleaned = _strip_plugin_tokens(shlex.split(raw))
    except ValueError:
        return
    if cleaned:
        os.environ["PYTEST_ADDOPTS"] = shlex.join(cleaned)
    else:
        os.environ.pop("PYTEST_ADDOPTS", None)


def _read_selected_modules_file(path: Path) -> tuple[list[str], list[str]]:
    if not path.is_file():
        return [], [f"selected modules file not found: {path}"]
    try:
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except OSError as exc:
        return [], [f"failed to read selected modules file: {exc}"]
    if not lines:
        return [], [f"selected modules file is empty: {path}"]
    if len(set(lines)) != len(lines):
        return [], [f"selected modules file contains duplicate paths: {path}"]
    return lines, []


def _rel_module_path(repo_root: Path, raw_path: Path | str | None) -> str | None:
    if raw_path is None:
        return None
    candidate = Path(str(raw_path)).resolve()
    if candidate.suffix != ".py":
        return None
    for base in (repo_root, Path.cwd().resolve()):
        try:
            return candidate.relative_to(base).as_posix()
        except ValueError:
            continue
    return None


class _OutcomeAccountingPlugin:
    """Native pytest plugin recording module coverage, collection events, and item outcomes."""

    def __init__(self, summary_file: Path, ctx: _OutcomeContext) -> None:
        self.summary_file = summary_file
        self.ctx = ctx
        self.scheduled_nodeids: list[str] = []
        self.deselected = 0
        self.collection_counts = {key: 0 for key in COLLECTION_OUTCOME_KEYS}
        self.item_outcomes: dict[str, str] = {}
        self.teardown_error_nodeids: set[str] = set()
        self.collected_modules: set[str] = set()
        self.reported_modules: set[str] = set()

    def pytest_deselected(self, items: list[Any]) -> None:
        self.deselected += len(items)

    def pytest_collection_finish(self, session: Any) -> None:
        self.scheduled_nodeids = [item.nodeid for item in session.items]
        for item in session.items:
            rel = _rel_module_path(self.ctx.repo_root, getattr(item, "path", None))
            if rel is not None:
                self.collected_modules.add(rel)

    def pytest_collectreport(self, report: Any) -> None:
        if report.failed:
            self.collection_counts["collection_errors"] += 1
        elif report.skipped:
            key = "collection_xfailed" if getattr(report, "wasxfail", None) else "collection_skipped"
            self.collection_counts[key] += 1
        else:
            return
        raw = getattr(report, "fspath", None) or str(report.nodeid).split("::", maxsplit=1)[0]
        rel = _rel_module_path(self.ctx.repo_root, raw)
        if rel is not None:
            self.reported_modules.add(rel)

    def _record_call_report(self, report: Any, wasxfail: bool) -> None:
        outcome = _CALL_OUTCOME_MAP.get((getattr(report, "outcome", None), wasxfail))
        if outcome is not None:
            self.item_outcomes[report.nodeid] = outcome

    def _record_setup_report(self, report: Any, wasxfail: bool) -> None:
        if report.failed:
            self.item_outcomes[report.nodeid] = "setup_errors"
        elif report.skipped:
            self.item_outcomes[report.nodeid] = "xfailed" if wasxfail else "skipped"

    def pytest_runtest_logreport(self, report: Any) -> None:
        wasxfail = bool(getattr(report, "wasxfail", None))
        if report.when == "call":
            self._record_call_report(report, wasxfail)
        elif report.when == "setup":
            self._record_setup_report(report, wasxfail)
        elif report.when == "teardown" and report.failed:
            self.teardown_error_nodeids.add(report.nodeid)

    def _tally_terminal_outcomes(self) -> dict[str, int]:
        tallies = {key: 0 for key in TERMINAL_ITEM_OUTCOME_KEYS}
        tallies["deselected"] = self.deselected
        for nodeid in self.scheduled_nodeids:
            tallies[self.item_outcomes.get(nodeid, "not_run")] += 1
        return tallies

    def _build_payload(self, exitstatus: int) -> dict[str, Any]:
        observed = self.collected_modules | self.reported_modules
        omitted = sorted(path for path in self.ctx.selected_modules if path not in observed)
        terminal = self._tally_terminal_outcomes()
        return {
            "schema_version": OUTCOME_SCHEMA_VERSION,
            "module_coverage": {
                "shard_id": self.ctx.shard_id,
                "selected_modules": self.ctx.selected_modules,
                "selected_module_count": len(self.ctx.selected_modules),
                "collected_modules": sorted(self.collected_modules),
                "collected_module_count": len(self.collected_modules),
                "reported_modules": sorted(self.reported_modules),
                "omitted_modules": omitted,
            },
            "collection_outcomes": dict(self.collection_counts),
            "test_outcomes": {
                "collected": len(self.scheduled_nodeids) + self.deselected,
                **terminal,
                "teardown_errors": len(self.teardown_error_nodeids),
                "pytest_exit_code": exitstatus,
            },
        }

    def pytest_sessionfinish(self, session: Any, exitstatus: int) -> None:
        payload = self._build_payload(int(exitstatus))
        _write_text_atomically(self.summary_file, json.dumps(payload, indent=2, sort_keys=True) + "\n")


def pytest_configure(config: Any) -> None:
    """Register shard outcome accounting when invoked via -p with VIP_OUTCOME_SUMMARY_FILE."""
    _clean_pytest_addopts_env()
    summary_raw = os.environ.pop("VIP_OUTCOME_SUMMARY_FILE", "").strip()
    selected_raw = os.environ.pop("VIP_SELECTED_MODULES_FILE", "").strip()
    shard_id = os.environ.pop("VIP_SHARD_ID", "").strip()
    if not summary_raw:
        return
    selected_modules: list[str] = []
    if selected_raw:
        selected_modules, _ = _read_selected_modules_file(Path(selected_raw))
    repo_root = Path(str(getattr(config, "rootpath", Path.cwd()))).resolve()
    ctx = _OutcomeContext(shard_id=shard_id, selected_modules=selected_modules, repo_root=repo_root)
    config.pluginmanager.register(_OutcomeAccountingPlugin(Path(summary_raw), ctx), name="vip_shard_outcome_accounting")


@dataclass(frozen=True)
class OutcomeVerifyRequest:
    repo_root: Path
    manifest_path: Path
    shard_id: str
    selected_modules_file: Path
    outcomes_file: Path
    pytest_exit_code: int


def _load_outcome_json(outcomes_file: Path) -> tuple[Any | None, list[str]]:
    if not outcomes_file.is_file():
        return None, [f"outcome accounting file not found: {outcomes_file}"]
    try:
        raw = outcomes_file.read_text(encoding="utf-8")
    except OSError as exc:
        return None, [f"failed to read outcome accounting file: {exc}"]
    if not raw.strip():
        return None, [f"outcome accounting file is empty: {outcomes_file}"]
    try:
        return json.loads(raw), []
    except json.JSONDecodeError as exc:
        return None, [f"malformed outcome accounting JSON: {exc}"]


def _check_selected_matches_manifest(
    payload: dict[str, Any] | None,
    shard_id: str,
    selected_modules: list[str],
    errors: list[str],
) -> None:
    if payload is None:
        return
    if shard_id not in payload.get("shards", {}):
        errors.append(f"unknown shard id: {shard_id!r}")
        return
    expected_shard_paths = _resolve_shard_paths(payload, shard_id)
    if sorted(selected_modules) != expected_shard_paths:
        errors.append("selected modules file does not match manifest shard assignment")


def verify_shard_outcomes(req: OutcomeVerifyRequest) -> tuple[list[str], dict[str, Any]]:
    """Validate pytest outcome accounting fail-closed alongside manifest audit status."""
    errors: list[str] = []
    manifest_errors, manifest_summary, payload = _audit_loaded_manifest(req.repo_root, req.manifest_path)
    errors.extend(manifest_errors)
    selected_modules, sel_errors = _read_selected_modules_file(req.selected_modules_file)
    errors.extend(sel_errors)
    if not manifest_errors and not sel_errors:
        _check_selected_matches_manifest(payload, req.shard_id, selected_modules, errors)
    record, load_errors = _load_outcome_json(req.outcomes_file)
    errors.extend(load_errors)
    if record is not None and not sel_errors:
        errors.extend(validate_outcome_record(record, req.shard_id, selected_modules, req.pytest_exit_code))
    report = {
        "ok": req.pytest_exit_code == 0 and not errors,
        "shard_id": req.shard_id,
        "pytest_exit_code": req.pytest_exit_code,
        "module_coverage": record.get("module_coverage") if isinstance(record, dict) else None,
        "collection_outcomes": record.get("collection_outcomes") if isinstance(record, dict) else None,
        "test_outcomes": record.get("test_outcomes") if isinstance(record, dict) else None,
        "manifest_audit": {
            "unclassified_modules": manifest_summary["unclassified"],
            "dangling_modules": manifest_summary["dangling"],
            "missing_roots": manifest_summary["missing_roots"],
            "empty_roots": manifest_summary["empty_roots"],
        },
        "errors": errors,
    }
    return errors, report


def _run_verify_outcomes_cli(req: OutcomeVerifyRequest) -> int:
    errors, report = verify_shard_outcomes(req)
    print(json.dumps(report, indent=2, sort_keys=True))
    if errors:
        _emit_stderr_lines(errors, prefix="ERROR: ")
    if req.pytest_exit_code != 0:
        return req.pytest_exit_code
    return 1 if errors else 0


def _emit_stderr_lines(lines: list[str], prefix: str = "") -> None:
    for line in lines:
        print(f"{prefix}{line}", file=sys.stderr)


def _run_audit_cli(repo_root: Path, manifest_path: Path, as_json: bool) -> int:
    errors, summary = audit_manifest(repo_root, manifest_path)
    if as_json:
        print(json.dumps({"ok": not errors, "errors": errors, "summary": summary}, indent=2, sort_keys=True))
        return 1 if errors else 0
    if errors:
        print("ACTIVE SYNTHETIC CI MANIFEST AUDIT FAILED:", file=sys.stderr)
        _emit_stderr_lines(errors, prefix="  - ")
        return 1
    print(
        f"PASS: {summary['total_manifest_modules']}/{summary['total_discovered']} active test modules "
        f"classified (tiers={summary['tier_counts']}, shards={summary['shard_counts']})"
    )
    return 0


def _run_list_shard_cli(
    repo_root: Path,
    manifest_path: Path,
    shard_id: str,
    output_file: Path | None,
) -> int:
    errors, paths = list_shard_modules(repo_root, manifest_path, shard_id)
    if errors:
        _emit_stderr_lines(errors, prefix="ERROR: ")
        return 1
    if output_file is not None:
        _write_lines_atomically(output_file, paths)
        return 0
    print("\n".join(paths))
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json and resolve CI shard test lists."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Verify 1:1 active test coverage against the manifest.")
    p_audit.add_argument("--repo-root", type=Path, default=Path("."))
    p_audit.add_argument("--manifest", type=Path, default=None)
    p_audit.add_argument("--json", action="store_true", help="Emit machine-readable JSON summary.")

    p_shard = sub.add_parser("list-shard", help="Audit manifest and emit sorted test paths for a shard.")
    p_shard.add_argument("--repo-root", type=Path, default=Path("."))
    p_shard.add_argument("--manifest", type=Path, default=None)
    p_shard.add_argument("--shard", required=True, help="Shard identifier declared in manifest.shards.")
    p_shard.add_argument(
        "--output-file",
        type=Path,
        default=None,
        help="Atomically write validated shard paths to this file instead of stdout.",
    )

    p_verify = sub.add_parser("verify-outcomes", help="Validate pytest outcome accounting fail-closed.")
    p_verify.add_argument("--repo-root", type=Path, default=Path("."))
    p_verify.add_argument("--manifest", type=Path, default=None)
    p_verify.add_argument("--shard", required=True, help="Shard identifier declared in manifest.shards.")
    p_verify.add_argument("--selected-modules-file", type=Path, required=True)
    p_verify.add_argument("--outcomes-file", type=Path, required=True)
    p_verify.add_argument("--pytest-exit-code", type=int, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    repo_root = args.repo_root.resolve()
    manifest_path = args.manifest.resolve() if args.manifest is not None else (repo_root / DEFAULT_MANIFEST_REL)
    if args.command == "audit":
        return _run_audit_cli(repo_root, manifest_path, args.json)
    if args.command == "list-shard":
        return _run_list_shard_cli(repo_root, manifest_path, args.shard, args.output_file)
    req = OutcomeVerifyRequest(
        repo_root=repo_root,
        manifest_path=manifest_path,
        shard_id=args.shard,
        selected_modules_file=args.selected_modules_file.resolve(),
        outcomes_file=args.outcomes_file.resolve(),
        pytest_exit_code=args.pytest_exit_code,
    )
    return _run_verify_outcomes_cli(req)


if __name__ == "__main__":
    raise SystemExit(main())
