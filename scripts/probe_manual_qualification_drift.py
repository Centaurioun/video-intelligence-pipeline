#!/usr/bin/env python3
"""Empirically probe manual-qualification modules for coverage drift.

Reads ``docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json`` (validating it
fail-closed via ``audit_active_synthetic_ci_manifest``), runs each remaining
``manual-qualification`` module in a separate ``pytest`` subprocess with a
private ``0o700`` ``--basetemp`` directory outside world-writable ``/tmp``,
and emits a structured summary of any module that passes unexpectedly.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from audit_active_synthetic_ci_manifest import (
    DEFAULT_MANIFEST_REL,
    audit_manifest,
)

DEFAULT_TIMEOUT_SECONDS = 120


@dataclass(frozen=True)
class ProbeConfig:
    repo_root: Path
    manifest_path: Path
    basetemp_parent: Path | None = None
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS


@dataclass(frozen=True)
class ModuleProbeResult:
    test_path: str
    rationale: str
    returncode: int | None
    unexpected_pass: bool
    summary: str


def _is_safe_ancestor(path: Path) -> bool:
    try:
        info = path.lstat()
    except OSError:
        return False
    is_dir = stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode)
    is_owned = info.st_uid in (0, os.getuid())
    return is_dir and is_owned and (info.st_mode & 0o022) == 0


def _has_safe_ancestors(directory: Path) -> bool:
    current = Path(directory.anchor)
    for part in directory.parts[1:]:
        current = current / part
        if not _is_safe_ancestor(current):
            return False
    return True


def _candidate_basetemp_parents(repo_root: Path) -> tuple[Path, ...]:
    candidates: list[Path] = []
    runner_temp = os.environ.get("RUNNER_TEMP")
    if runner_temp:
        candidates.append(Path(runner_temp))
    candidates.extend((Path.home(), repo_root.parent))
    return tuple(candidates)


def _validate_requested_parent(requested_parent: Path) -> Path:
    resolved = requested_parent.resolve()
    if not _has_safe_ancestors(resolved):
        raise ValueError(
            f"basetemp parent has unsafe ancestor permissions: {resolved}"
        )
    return resolved


def _find_default_parent(repo_root: Path) -> Path:
    for candidate in _candidate_basetemp_parents(repo_root):
        resolved = candidate.resolve()
        if _has_safe_ancestors(resolved):
            return resolved
    raise ValueError("unable to locate a non-world-writable basetemp parent")


def resolve_private_basetemp_parent(
    repo_root: Path,
    requested_parent: Path | None,
) -> Path:
    if requested_parent is not None:
        return _validate_requested_parent(requested_parent)
    return _find_default_parent(repo_root)


def _load_manual_qualification_entries(
    repo_root: Path,
    manifest_path: Path,
) -> tuple[list[str], list[dict[str, str]]]:
    errors, _ = audit_manifest(repo_root, manifest_path)
    if errors:
        return errors, []
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = [
        {
            "test_path": item["test_path"],
            "rationale": str(item.get("rationale", "")),
        }
        for item in payload["modules"]
        if item.get("tier") == "manual-qualification"
    ]
    return [], sorted(entries, key=lambda item: item["test_path"])


def _build_probe_env(repo_root: Path) -> dict[str, str]:
    env = dict(os.environ)
    paths = [
        str(repo_root / "src"),
        str(repo_root / "experiments"),
        str(repo_root / "scripts"),
    ]
    existing = env.get("PYTHONPATH")
    if existing:
        paths.append(existing)
    env["PYTHONPATH"] = os.pathsep.join(paths)
    return env


def _extract_summary_line(stdout: str, stderr: str) -> str:
    lines = stdout.strip().splitlines() or stderr.strip().splitlines()
    return lines[-1].strip() if lines else "(no output)"


def _probe_single_module(
    entry: dict[str, str],
    basetemp: Path,
    config: ProbeConfig,
    env: dict[str, str],
) -> ModuleProbeResult:
    test_path = entry["test_path"]
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-rs",
        test_path,
        "--basetemp",
        str(basetemp),
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=config.repo_root,
            env=env,
            capture_output=True,
            text=True,
            timeout=config.timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return ModuleProbeResult(
            test_path=test_path,
            rationale=entry["rationale"],
            returncode=None,
            unexpected_pass=False,
            summary=f"timed out after {config.timeout_seconds}s",
        )
    return ModuleProbeResult(
        test_path=test_path,
        rationale=entry["rationale"],
        returncode=proc.returncode,
        unexpected_pass=proc.returncode == 0,
        summary=_extract_summary_line(proc.stdout, proc.stderr),
    )


def _create_private_root(parent: Path) -> Path:
    root = Path(tempfile.mkdtemp(prefix="vip-drift-probe-", dir=str(parent)))
    os.chmod(root, 0o700)
    return root


def _build_report(
    manifest_path: Path,
    results: list[ModuleProbeResult],
) -> dict[str, Any]:
    unexpected = [asdict(r) for r in results if r.unexpected_pass]
    expected = [asdict(r) for r in results if not r.unexpected_pass]
    return {
        "manifest_path": manifest_path.as_posix(),
        "total_probed": len(results),
        "drift_detected": bool(unexpected),
        "unexpected_passes": unexpected,
        "expected_failures": expected,
    }


def probe_manual_qualification_modules(
    config: ProbeConfig,
) -> tuple[list[str], dict[str, Any]]:
    """Audit manifest and probe every manual-qualification module in isolation."""
    errors, entries = _load_manual_qualification_entries(
        config.repo_root,
        config.manifest_path,
    )
    if errors:
        return errors, {}
    parent = resolve_private_basetemp_parent(
        config.repo_root,
        config.basetemp_parent,
    )
    private_root = _create_private_root(parent)
    env = _build_probe_env(config.repo_root)
    try:
        results = [
            _probe_single_module(
                entry,
                private_root / f"mod-{idx:03d}",
                config,
                env,
            )
            for idx, entry in enumerate(entries, start=1)
        ]
    finally:
        shutil.rmtree(private_root, ignore_errors=True)
    return [], _build_report(config.manifest_path, results)


def _format_text_report(report: dict[str, Any]) -> str:
    unexpected = report["unexpected_passes"]
    expected = report["expected_failures"]
    header = (
        f"MANUAL-QUALIFICATION DRIFT PROBE: probed={report['total_probed']} "
        f"unexpected_passes={len(unexpected)} expected_failures={len(expected)}"
    )
    lines = [header]
    for item in unexpected:
        lines.append(
            f"  [UNEXPECTED PASS] {item['test_path']} :: {item['summary']}"
        )
    for item in expected:
        lines.append(
            f"  [expected fail rc={item['returncode']}] "
            f"{item['test_path']} :: {item['summary']}"
        )
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Probe remaining manual-qualification modules in isolated pytest "
            "subprocesses using a private 0o700 --basetemp directory."
        )
    )
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--manifest", type=Path, default=None)
    parser.add_argument("--basetemp-parent", type=Path, default=None)
    parser.add_argument(
        "--timeout-seconds",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON report.",
    )
    return parser


def _resolve_config(args: argparse.Namespace) -> ProbeConfig:
    repo_root = args.repo_root.resolve()
    manifest_path = (
        args.manifest.resolve()
        if args.manifest is not None
        else (repo_root / DEFAULT_MANIFEST_REL)
    )
    return ProbeConfig(
        repo_root=repo_root,
        manifest_path=manifest_path,
        basetemp_parent=args.basetemp_parent,
        timeout_seconds=args.timeout_seconds,
    )


def _emit_errors(errors: list[str]) -> int:
    for err in errors:
        print(f"ERROR: {err}", file=sys.stderr)
    return 1


def _emit_report(report: dict[str, Any], as_json: bool) -> int:
    output = (
        json.dumps(report, indent=2, sort_keys=True)
        if as_json
        else _format_text_report(report)
    )
    print(output)
    return 1 if report["drift_detected"] else 0


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    config = _resolve_config(args)
    try:
        errors, report = probe_manual_qualification_modules(config)
    except ValueError as exc:
        return _emit_errors([str(exc)])
    if errors:
        return _emit_errors(errors)
    return _emit_report(report, args.json)


if __name__ == "__main__":
    raise SystemExit(main())
