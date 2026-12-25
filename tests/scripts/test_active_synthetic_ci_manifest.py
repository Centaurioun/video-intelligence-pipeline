"""Unit and contract tests for ACTIVE_SYNTHETIC_CI_MANIFEST.json and its fail-closed auditor."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from audit_active_synthetic_ci_manifest import (
    VALID_TIERS,
    audit_manifest,
    discover_active_test_modules,
    list_shard_modules,
)

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json"
SCRIPT = ROOT / "scripts/audit_active_synthetic_ci_manifest.py"
WORKFLOW = ROOT / ".github/workflows/active-synthetic-regressions.yml"


def _copy_minimal_repo(tmp_path: Path, test_files: list[str], modules: list[dict]) -> tuple[Path, Path]:
    for rel in test_files:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("def test_placeholder():\n    assert True\n", encoding="utf-8")

    manifest_path = tmp_path / "docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "lane_id": "active-synthetic-regressions",
        "owner_repository": "Centaurioun/video-intelligence-pipeline",
        "canonical_base_sha": "4dda87bdc4e90d2b30cfb23280e91827d7b2ae50",
        "python_versions": ["3.11", "3.14"],
        "excluded_prefixes": ["tests/gate3/"],
        "tiers": {tier: {"description": tier} for tier in VALID_TIERS},
        "shards": {
            "fast-shard": {"tier": "linux-synthetic-fast"},
            "media-shard": {"tier": "linux-synthetic-media"},
        },
        "modules": sorted(modules, key=lambda item: item["test_path"]),
    }
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return tmp_path, manifest_path


def test_repository_manifest_passes_audit_with_zero_drift() -> None:
    errors, summary = audit_manifest(ROOT, MANIFEST)
    assert errors == [], f"Manifest audit failed: {errors}"
    assert summary["unclassified"] == []
    assert summary["dangling"] == []
    assert summary["total_discovered"] == summary["total_manifest_modules"]
    assert summary["total_discovered"] >= 219
    assert summary["tier_counts"]["linux-synthetic-fast"] > 0
    assert summary["tier_counts"]["linux-synthetic-media"] > 0
    assert summary["tier_counts"]["macos-native"] > 0
    assert summary["tier_counts"]["manual-qualification"] > 0


def test_parked_gate3_modules_are_excluded_from_active_discovery() -> None:
    discovered = discover_active_test_modules(ROOT, ("tests/gate3/",))
    assert not any(path.startswith("tests/gate3/") for path in discovered)


def test_unlisted_active_test_file_causes_audit_to_fail_closed(tmp_path: Path) -> None:
    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=[
            "tests/vip_fvs/unit/test_alpha.py",
            "tests/vip_fvs/integration/test_media.py",
            "tests/vip_fvs/adversarial/test_new_unclassified.py",
            "tests/gate3/test_parked_ignored.py",
        ],
        modules=[
            {"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
            {
                "test_path": "tests/vip_fvs/integration/test_media.py",
                "tier": "linux-synthetic-media",
                "shard": "media-shard",
            },
        ],
    )

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "audit", "--repo-root", str(repo), "--manifest", str(manifest_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    assert "tests/vip_fvs/adversarial/test_new_unclassified.py" in proc.stderr
    assert "tests/gate3/test_parked_ignored.py" not in proc.stderr


def test_dangling_manifest_entry_causes_audit_to_fail_closed(tmp_path: Path) -> None:
    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=[
            "tests/vip_fvs/unit/test_alpha.py",
            "tests/vip_fvs/integration/test_media.py",
        ],
        modules=[
            {"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
            {
                "test_path": "tests/vip_fvs/integration/test_media.py",
                "tier": "linux-synthetic-media",
                "shard": "media-shard",
            },
            {
                "test_path": "tests/vip_fvs/unit/test_deleted_module.py",
                "tier": "linux-synthetic-fast",
                "shard": "fast-shard",
            },
        ],
    )
    errors, summary = audit_manifest(repo, manifest_path)
    assert errors
    assert summary["dangling"] == ["tests/vip_fvs/unit/test_deleted_module.py"]


def test_parked_gate3_entry_in_manifest_fails_closed(tmp_path: Path) -> None:
    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=[
            "tests/vip_fvs/unit/test_alpha.py",
            "tests/vip_fvs/integration/test_media.py",
            "tests/gate3/test_parked.py",
        ],
        modules=[
            {"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
            {
                "test_path": "tests/vip_fvs/integration/test_media.py",
                "tier": "linux-synthetic-media",
                "shard": "media-shard",
            },
            {"test_path": "tests/gate3/test_parked.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
        ],
    )
    errors, _ = audit_manifest(repo, manifest_path)
    assert any("excluded/parked path" in err for err in errors)


def test_non_linux_tier_requires_rationale_and_null_shard(tmp_path: Path) -> None:
    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=[
            "tests/vip_fvs/unit/test_alpha.py",
            "tests/vip_fvs/integration/test_media.py",
            "tests/vip_fvs/unit/test_macos_only.py",
        ],
        modules=[
            {"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
            {
                "test_path": "tests/vip_fvs/integration/test_media.py",
                "tier": "linux-synthetic-media",
                "shard": "media-shard",
            },
            {"test_path": "tests/vip_fvs/unit/test_macos_only.py", "tier": "macos-native", "shard": "fast-shard"},
        ],
    )
    errors, _ = audit_manifest(repo, manifest_path)
    assert any("must have shard=null" in err for err in errors)
    assert any("requires a non-empty rationale" in err for err in errors)


def test_list_shard_resolves_all_repository_shards() -> None:
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    total_sharded = 0
    for shard_id in payload["shards"]:
        errors, paths = list_shard_modules(ROOT, MANIFEST, shard_id)
        assert errors == [], f"list-shard failed for {shard_id}: {errors}"
        assert paths == sorted(paths)
        assert len(paths) > 0
        total_sharded += len(paths)

    linux_total = sum(
        1 for entry in payload["modules"] if entry["tier"] in ("linux-synthetic-fast", "linux-synthetic-media")
    )
    assert total_sharded == linux_total


def test_tiered_workflow_enforces_guardrails_and_references_all_shards() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    for forbidden in ("continue-on-error", "xfail", "|| true", "--ignore="):
        assert forbidden not in text, f"Forbidden failure-masking construct found in workflow: {forbidden}"

    for required in (
        "python-version: ['3.11', '3.14']",
        "pull_request:",
        "push:",
        "workflow_dispatch:",
        "scripts/audit_active_synthetic_ci_manifest.py audit",
        "scripts/audit_active_synthetic_ci_manifest.py list-shard",
        "requirements/gate0.lock",
        "jsonschema==4.26.0",
        "apt-get install -y --no-install-recommends ffmpeg",
        "native/source-authority",
        "swift test",
        "tests/vip_fvs/unit/test_source_authority_macos_adapter.py",
    ):
        assert required in text, f"Missing required workflow directive: {required}"

    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for shard_id in payload["shards"]:
        assert shard_id in text, f"Manifest shard {shard_id!r} is not wired into active-synthetic-regressions.yml"
