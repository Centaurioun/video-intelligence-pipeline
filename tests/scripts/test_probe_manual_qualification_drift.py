"""Unit and workflow-contract tests for probe_manual_qualification_drift.py."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from audit_active_synthetic_ci_manifest import VALID_TIERS
from probe_manual_qualification_drift import (
    ProbeConfig,
    probe_manual_qualification_modules,
)

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/probe_manual_qualification_drift.py"
WORKFLOW = ROOT / ".github/workflows/active-synthetic-regressions.yml"


def _build_fixture_repo(
    tmp_path: Path,
    files: dict[str, str],
    modules: list[dict[str, object]],
) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    for rel, body in files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    manifest_path = repo / "docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "lane_id": "active-synthetic-regressions",
        "owner_repository": "Centaurioun/video-intelligence-pipeline",
        "python_versions": ["3.11", "3.14"],
        "excluded_prefixes": ["tests/gate3/"],
        "tiers": {tier: {"description": tier} for tier in VALID_TIERS},
        "shards": {"fast-shard": {"tier": "linux-synthetic-fast"}},
        "dedicated_workflows": {},
        "modules": sorted(modules, key=lambda item: str(item["test_path"])),
    }
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return repo, manifest_path


def _run_probe_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_probe_reports_zero_drift_when_manual_modules_fail(tmp_path: Path) -> None:
    repo, manifest = _build_fixture_repo(
        tmp_path,
        files={
            "tests/test_fast.py": "def test_ok():\n    assert True\n",
            "tests/test_blocked.py": "def test_blocked():\n    assert False\n",
        },
        modules=[
            {
                "test_path": "tests/test_fast.py",
                "tier": "linux-synthetic-fast",
                "shard": "fast-shard",
            },
            {
                "test_path": "tests/test_blocked.py",
                "tier": "manual-qualification",
                "shard": None,
                "rationale": "Expected failure under synthetic lock.",
            },
        ],
    )
    proc = _run_probe_cli(
        "--repo-root",
        str(repo),
        "--manifest",
        str(manifest),
        "--basetemp-parent",
        str(tmp_path),
        "--json",
    )
    assert proc.returncode == 0, proc.stderr
    report = json.loads(proc.stdout)
    assert report["total_probed"] == 1
    assert report["drift_detected"] is False
    assert report["unexpected_passes"] == []
    assert [m["test_path"] for m in report["expected_failures"]] == [
        "tests/test_blocked.py"
    ]


def test_probe_isolates_import_errors_and_flags_unexpected_pass(
    tmp_path: Path,
) -> None:
    repo, manifest = _build_fixture_repo(
        tmp_path,
        files={
            "tests/test_fast.py": "def test_ok():\n    assert True\n",
            "tests/test_broken_import.py": "import nonexistent_optional_pkg_xyz\n",
            "tests/test_now_passing.py": "def test_runs():\n    assert True\n",
        },
        modules=[
            {
                "test_path": "tests/test_fast.py",
                "tier": "linux-synthetic-fast",
                "shard": "fast-shard",
            },
            {
                "test_path": "tests/test_broken_import.py",
                "tier": "manual-qualification",
                "shard": None,
                "rationale": "Missing optional package.",
            },
            {
                "test_path": "tests/test_now_passing.py",
                "tier": "manual-qualification",
                "shard": None,
                "rationale": "Stale exclusion.",
            },
        ],
    )
    proc = _run_probe_cli(
        "--repo-root",
        str(repo),
        "--manifest",
        str(manifest),
        "--basetemp-parent",
        str(tmp_path),
    )
    assert proc.returncode == 1
    assert "[UNEXPECTED PASS] tests/test_now_passing.py" in proc.stdout
    assert "tests/test_broken_import.py" in proc.stdout


def test_probe_uses_private_0700_basetemp_ancestors(tmp_path: Path) -> None:
    permission_check_test = (
        "import os\n"
        "from pathlib import Path\n\n"
        "def test_basetemp_ancestors_safe(tmp_path: Path) -> None:\n"
        "    current = Path(tmp_path.anchor)\n"
        "    for part in tmp_path.parts[1:]:\n"
        "        current = current / part\n"
        "        info = current.lstat()\n"
        "        assert (info.st_mode & 0o022) == 0\n"
        "    probe_root = next(\n"
        "        p for p in tmp_path.parents if p.name.startswith('vip-drift-probe-')\n"
        "    )\n"
        "    assert (probe_root.lstat().st_mode & 0o077) == 0\n"
    )
    repo, manifest = _build_fixture_repo(
        tmp_path,
        files={
            "tests/test_fast.py": "def test_ok():\n    assert True\n",
            "tests/test_private_tmp.py": permission_check_test,
        },
        modules=[
            {
                "test_path": "tests/test_fast.py",
                "tier": "linux-synthetic-fast",
                "shard": "fast-shard",
            },
            {
                "test_path": "tests/test_private_tmp.py",
                "tier": "manual-qualification",
                "shard": None,
                "rationale": "Requires private basetemp.",
            },
        ],
    )
    errors, report = probe_manual_qualification_modules(
        ProbeConfig(
            repo_root=repo,
            manifest_path=manifest,
            basetemp_parent=tmp_path,
        )
    )
    assert errors == []
    assert report["drift_detected"] is True
    assert [m["test_path"] for m in report["unexpected_passes"]] == [
        "tests/test_private_tmp.py"
    ]


def test_probe_fails_closed_on_invalid_manifest(tmp_path: Path) -> None:
    bad_manifest = tmp_path / "bad.json"
    bad_manifest.write_text("{not-json", encoding="utf-8")
    proc = _run_probe_cli(
        "--repo-root",
        str(tmp_path),
        "--manifest",
        str(bad_manifest),
        "--basetemp-parent",
        str(tmp_path),
    )
    assert proc.returncode == 1
    assert "failed to parse manifest JSON" in proc.stderr


def test_workflow_wires_private_basetemp_and_non_pr_drift_probe() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "schedule:" in text
    assert "  manual-tier-drift-probe:\n" in text
    probe_section = text.split("  manual-tier-drift-probe:\n", 1)[1]
    expected_if = (
        "if: github.event_name == 'schedule' "
        "|| github.event_name == 'workflow_dispatch'"
    )
    assert expected_if in probe_section
    assert "scripts/probe_manual_qualification_drift.py" in probe_section

    _, after_fast = text.split("  linux-synthetic-fast:\n", 1)
    fast_section, after_media = after_fast.split("  linux-synthetic-media:\n", 1)
    media_section = after_media.split("  linux-persistent-local-index:\n", 1)[0]
    for section in (fast_section, media_section):
        assert "chmod 0700" in section
        assert '--basetemp "$pytest_basetemp"' in section
