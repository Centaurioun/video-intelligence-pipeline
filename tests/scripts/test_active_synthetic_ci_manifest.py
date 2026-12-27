"""Unit and contract tests for ACTIVE_SYNTHETIC_CI_MANIFEST.json and its fail-closed auditor."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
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


def _copy_minimal_repo(
    tmp_path: Path,
    test_files: list[str],
    modules: list[dict],
    dedicated_workflows: dict | None = None,
    *,
    excluded_prefixes: list[str] | None = None,
    out_of_scope_roots: dict[str, str] | None = None,
    shards: dict[str, dict] | None = None,
) -> tuple[Path, Path]:
    for rel in test_files:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("def test_placeholder():\n    assert True\n", encoding="utf-8")

    if excluded_prefixes is None:
        (tmp_path / "tests/gate3").mkdir(parents=True, exist_ok=True)

    manifest_path = tmp_path / "docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 1,
        "lane_id": "active-synthetic-regressions",
        "owner_repository": "Centaurioun/video-intelligence-pipeline",
        "python_versions": ["3.11", "3.14"],
        "excluded_prefixes": excluded_prefixes if excluded_prefixes is not None else ["tests/gate3/"],
        "tiers": {tier: {"description": tier} for tier in VALID_TIERS},
        "shards": shards
        if shards is not None
        else {
            "fast-shard": {"tier": "linux-synthetic-fast"},
            "media-shard": {"tier": "linux-synthetic-media"},
        },
        "dedicated_workflows": dedicated_workflows or {},
        "modules": modules,
    }
    if out_of_scope_roots is not None:
        payload["out_of_scope_roots"] = out_of_scope_roots
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return tmp_path, manifest_path


def _base_valid_modules() -> list[dict]:
    return [
        {"test_path": "tests/vip_fvs/integration/test_media.py", "tier": "linux-synthetic-media", "shard": "media-shard"},
        {"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
    ]


def _run_script(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _run_list_shard(
    repo: Path,
    manifest_path: Path,
    shard_id: str,
    out_file: Path,
) -> subprocess.CompletedProcess[str]:
    return _run_script(
        "list-shard",
        "--repo-root",
        str(repo),
        "--manifest",
        str(manifest_path),
        "--shard",
        shard_id,
        "--output-file",
        str(out_file),
    )


def test_repository_manifest_passes_audit_with_zero_drift() -> None:
    errors, summary = audit_manifest(ROOT, MANIFEST)
    assert errors == [], f"Manifest audit failed: {errors}"
    assert summary["unclassified"] == []
    assert summary["dangling"] == []
    assert summary["total_discovered"] > 0
    assert summary["total_discovered"] == summary["total_manifest_modules"]
    assert summary["tier_counts"]["linux-synthetic-fast"] > 0
    assert summary["tier_counts"]["linux-synthetic-media"] > 0
    assert summary["tier_counts"]["linux-dedicated-workflow"] > 0
    assert summary["tier_counts"]["manual-qualification"] > 0


def test_parked_gate3_modules_are_excluded_from_active_discovery() -> None:
    discovered = discover_active_test_modules(ROOT, ("tests/gate3/",))
    assert discovered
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
        modules=_base_valid_modules(),
    )
    proc = _run_script("audit", "--repo-root", str(repo), "--manifest", str(manifest_path))
    assert proc.returncode == 1
    assert "tests/vip_fvs/adversarial/test_new_unclassified.py" in proc.stderr
    assert "tests/gate3/test_parked_ignored.py" not in proc.stderr


@pytest.mark.parametrize(
    ("extra_files", "extra_modules", "expected_substrings"),
    [
        (
            [],
            [{"test_path": "tests/vip_fvs/unit/test_deleted_module.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"}],
            ["dangling manifest entry", "tests/vip_fvs/unit/test_deleted_module.py"],
        ),
        (
            [],
            [{"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"}],
            ["duplicate test_path"],
        ),
        (
            ["tests/vip_fvs/unit/test_bad_tier.py", "tests/gate3/test_parked.py"],
            [
                {"test_path": "tests/gate3/test_parked.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
                {"test_path": "tests/vip_fvs/unit/test_bad_tier.py", "tier": "unapproved-tier", "shard": None},
            ],
            ["excluded/parked path", "invalid tier"],
        ),
    ],
    ids=["dangling_entry", "duplicate_entry", "parked_path_and_invalid_tier"],
)
def test_manifest_structural_violations_fail_closed(
    tmp_path: Path,
    extra_files: list[str],
    extra_modules: list[dict],
    expected_substrings: list[str],
) -> None:
    base_files = ["tests/vip_fvs/unit/test_alpha.py", "tests/vip_fvs/integration/test_media.py"]
    modules = sorted(_base_valid_modules() + extra_modules, key=lambda item: item["test_path"])
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=base_files + extra_files, modules=modules)
    errors, _ = audit_manifest(repo, manifest_path)
    for expected in expected_substrings:
        assert any(expected in err for err in errors), f"Missing {expected!r} in {errors}"


@pytest.mark.parametrize(
    ("repo_kwargs", "expected_substrings"),
    [
        (
            {
                "shards": {
                    "fast-shard": {
                        "tier": "linux-synthetic-fast",
                        "description": "tests/adversarial, (tests/vip_fvs/unit).",
                    },
                    "media-shard": {
                        "tier": "linux-synthetic-media",
                        "description": "tests/vip_fvs/integration.",
                    },
                },
            },
            ["shard 'fast-shard' description references missing path: tests/adversarial"],
        ),
        (
            {
                "excluded_prefixes": ["tests/missing_parked/"],
            },
            ["excluded_prefixes references missing path: tests/missing_parked/"],
        ),
        (
            {
                "out_of_scope_roots": {
                    "experiments/missing_root/tests/": "Non-existent out-of-scope test root.",
                },
            },
            ["out_of_scope_roots references missing path: experiments/missing_root/tests/"],
        ),
        (
            {
                "dedicated_workflows": {
                    ".github/workflows/gate0-broad.yml": {
                        "covered_prefix": "tests/missing_gate0/",
                        "expected_command": "python -m pytest -q tests/gate0",
                    }
                },
            },
            [
                "dedicated workflow '.github/workflows/gate0-broad.yml' covered_prefix "
                "references missing path: tests/missing_gate0/"
            ],
        ),
    ],
    ids=[
        "missing_shard_description_dir",
        "missing_excluded_prefix_dir",
        "missing_out_of_scope_root_dir",
        "missing_dedicated_workflow_covered_prefix",
    ],
)
def test_manifest_missing_metadata_paths_fail_closed(
    tmp_path: Path,
    repo_kwargs: dict,
    expected_substrings: list[str],
) -> None:
    if "dedicated_workflows" in repo_kwargs:
        wf_file = tmp_path / ".github/workflows/gate0-broad.yml"
        wf_file.parent.mkdir(parents=True, exist_ok=True)
        wf_file.write_text("run: python -m pytest -q tests/gate0\n", encoding="utf-8")

    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=["tests/vip_fvs/unit/test_alpha.py", "tests/vip_fvs/integration/test_media.py"],
        modules=_base_valid_modules(),
        **repo_kwargs,
    )
    errors, _ = audit_manifest(repo, manifest_path)
    for expected in expected_substrings:
        assert any(expected in err for err in errors), f"Missing {expected!r} in {errors}"

    shard_errors, shard_paths = list_shard_modules(repo, manifest_path, "fast-shard")
    assert shard_paths == []
    for expected in expected_substrings:
        assert any(expected in err for err in shard_errors), f"Missing {expected!r} in {shard_errors}"


def test_manifest_valid_metadata_paths_pass(tmp_path: Path) -> None:
    (tmp_path / "experiments/local_exp/tests").mkdir(parents=True, exist_ok=True)
    (tmp_path / "tests/gate0").mkdir(parents=True, exist_ok=True)
    wf_file = tmp_path / ".github/workflows/gate0-broad.yml"
    wf_file.parent.mkdir(parents=True, exist_ok=True)
    wf_file.write_text("run: python -m pytest -q tests/gate0\n", encoding="utf-8")

    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=["tests/vip_fvs/unit/test_alpha.py", "tests/vip_fvs/integration/test_media.py"],
        modules=_base_valid_modules(),
        out_of_scope_roots={"experiments/local_exp/tests/": "Valid out-of-scope root."},
        shards={
            "fast-shard": {
                "tier": "linux-synthetic-fast",
                "description": "Covers (tests/vip_fvs/unit), and tests/vip_fvs/unit/test_alpha.py.",
            },
            "media-shard": {
                "tier": "linux-synthetic-media",
                "description": "Covers tests/vip_fvs/integration.",
            },
        },
        dedicated_workflows={
            ".github/workflows/gate0-broad.yml": {
                "covered_prefix": "tests/gate0/",
                "expected_command": "python -m pytest -q tests/gate0",
            }
        },
    )
    errors, _ = audit_manifest(repo, manifest_path)
    assert errors == []
    shard_errors, shard_paths = list_shard_modules(repo, manifest_path, "fast-shard")
    assert shard_errors == []
    assert shard_paths == ["tests/vip_fvs/unit/test_alpha.py"]


@pytest.mark.parametrize(
    ("raw_text", "expected_error"),
    [
        ("{not valid json", "failed to parse manifest JSON"),
        ("[]", "manifest root must be a JSON object"),
        ('{"schema_version": 1}', "missing required top-level key"),
    ],
    ids=["invalid_json", "non_object_root", "missing_required_keys"],
)
def test_malformed_manifest_fails_closed_without_writing_output(
    tmp_path: Path,
    raw_text: str,
    expected_error: str,
) -> None:
    manifest_path = tmp_path / "bad-manifest.json"
    manifest_path.write_text(raw_text, encoding="utf-8")
    out_file = tmp_path / "shard.txt"
    proc = _run_list_shard(tmp_path, manifest_path, "fast-shard", out_file)
    assert proc.returncode == 1
    assert expected_error in proc.stderr
    assert not out_file.exists()


def test_unauthorized_shard_and_workflow_assignments_fail_closed(tmp_path: Path) -> None:
    wf_file = tmp_path / ".github/workflows/gate0-broad.yml"
    wf_file.parent.mkdir(parents=True, exist_ok=True)
    wf_file.write_text("run: python -m pytest -q tests/gate0\n", encoding="utf-8")

    modules = _base_valid_modules() + [
        {"test_path": "tests/vip_fvs/unit/test_wrong_shard.py", "tier": "linux-synthetic-fast", "shard": "media-shard"},
        {"test_path": "tests/vip_fvs/unit/test_macos_only.py", "tier": "macos-native", "shard": "fast-shard"},
        {
            "test_path": "tests/vip_fvs/unit/test_wrong_wf.py",
            "tier": "linux-dedicated-workflow",
            "shard": None,
            "workflow": ".github/workflows/gate0-broad.yml",
            "rationale": "out of prefix",
        },
    ]
    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=[
            "tests/vip_fvs/unit/test_alpha.py",
            "tests/vip_fvs/integration/test_media.py",
            "tests/vip_fvs/unit/test_wrong_shard.py",
            "tests/vip_fvs/unit/test_macos_only.py",
            "tests/vip_fvs/unit/test_wrong_wf.py",
        ],
        modules=sorted(modules, key=lambda item: item["test_path"]),
        dedicated_workflows={
            ".github/workflows/gate0-broad.yml": {
                "covered_prefix": "tests/gate0/",
                "expected_command": "python -m pytest -q tests/gate0",
            }
        },
    )
    errors, _ = audit_manifest(repo, manifest_path)
    assert any("belongs to tier" in err for err in errors)
    assert any("must have shard=null" in err for err in errors)
    assert any("requires a non-empty rationale" in err for err in errors)
    assert any("outside covered_prefix" in err for err in errors)


@pytest.mark.parametrize(
    "case",
    [
        (
            ["tests/vip_fvs/unit/test_alpha.py"],
            [{"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"}],
            "fast-shard",
            "zero assigned test modules",
        ),
        (
            ["tests/vip_fvs/unit/test_alpha.py", "tests/vip_fvs/integration/test_media.py"],
            _base_valid_modules(),
            "nonexistent-shard",
            "unknown shard id",
        ),
        (
            ["tests/vip_fvs/unit/test_alpha.py"],
            _base_valid_modules(),
            "media-shard",
            "dangling manifest entry",
        ),
    ],
    ids=["empty_shard", "unknown_shard", "missing_path"],
)
def test_empty_unknown_and_missing_path_shards_fail_closed_without_writing_output(
    tmp_path: Path,
    case: tuple[list[str], list[dict], str, str],
) -> None:
    test_files, modules, shard_id, expected_stderr = case
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=test_files, modules=modules)
    out_file = tmp_path / "shard.txt"
    proc = _run_list_shard(repo, manifest_path, shard_id, out_file)
    assert proc.returncode == 1
    assert expected_stderr in proc.stderr
    assert not out_file.exists()


def test_list_shard_output_file_resolves_all_repository_shards(tmp_path: Path) -> None:
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    total_sharded = 0
    for shard_id in payload["shards"]:
        errors, paths = list_shard_modules(ROOT, MANIFEST, shard_id)
        assert errors == [], f"list-shard failed for {shard_id}: {errors}"
        assert paths == sorted(paths)
        assert len(paths) > 0
        out_file = tmp_path / f"{shard_id}.txt"
        proc = _run_list_shard(ROOT, MANIFEST, shard_id, out_file)
        assert proc.returncode == 0, proc.stderr
        assert out_file.read_text(encoding="utf-8").splitlines() == paths
        total_sharded += len(paths)

    linux_sharded_total = sum(
        1 for entry in payload["modules"] if entry["tier"] in ("linux-synthetic-fast", "linux-synthetic-media")
    )
    assert total_sharded == linux_sharded_total
    stdout_proc = _run_script(
        "list-shard",
        "--repo-root",
        str(ROOT),
        "--manifest",
        str(MANIFEST),
        "--shard",
        "linux-synthetic-media",
    )
    assert stdout_proc.returncode == 0, stdout_proc.stderr
    assert stdout_proc.stderr == ""
    media_paths = stdout_proc.stdout.splitlines()
    assert media_paths == sorted(media_paths)
    assert "tests/vip_fvs/integration/test_real_source_prepare.py" in media_paths


@pytest.mark.parametrize(
    ("selector_body", "expect_ok"),
    [
        ("import sys; sys.exit(1)", False),
        ("import sys; open(sys.argv[1], 'w').write('tests/a.py\\n'); sys.exit(1)", False),
        ("import sys; open(sys.argv[1], 'w').write(''); sys.exit(0)", False),
        ("import sys; open(sys.argv[1], 'w').write('tests/missing.py\\n'); sys.exit(0)", False),
        ("import sys; open(sys.argv[1], 'w').write('tests/a.py\\n'); sys.exit(0)", True),
    ],
    ids=["failed", "partial_before_fail", "empty_list", "missing_module", "valid_selection"],
)
def test_workflow_shell_selection_guard_blocks_invalid_selections(
    tmp_path: Path,
    selector_body: str,
    expect_ok: bool,
) -> None:
    valid_test = tmp_path / "tests/a.py"
    valid_test.parent.mkdir(parents=True, exist_ok=True)
    valid_test.write_text("def test_ok():\n    assert True\n", encoding="utf-8")

    selector = tmp_path / "selector.py"
    selector.write_text(selector_body + "\n", encoding="utf-8")
    pytest_marker = tmp_path / "pytest_ran.txt"

    shell_script = (
        "set -euo pipefail\n"
        'shard_list_file="$(mktemp)"\n'
        'trap \'rm -f "$shard_list_file"\' EXIT\n'
        f'"{sys.executable}" "{selector}" "$shard_list_file"\n'
        'test -s "$shard_list_file"\n'
        'mapfile -t shard_tests < "$shard_list_file"\n'
        'test "${#shard_tests[@]}" -gt 0\n'
        'for test_path in "${shard_tests[@]}"; do\n'
        '  test -f "$test_path"\n'
        "done\n"
        f'printf "%s\\n" "${{shard_tests[@]}}" > "{pytest_marker}"\n'
    )
    proc = subprocess.run(
        ["bash", "-c", shell_script],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    if expect_ok:
        assert proc.returncode == 0, proc.stderr
        assert pytest_marker.read_text(encoding="utf-8").splitlines() == ["tests/a.py"]
    else:
        assert proc.returncode != 0
        assert not pytest_marker.exists()


def test_tiered_workflow_enforces_guardrails_and_references_all_shards() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    for forbidden in (
        "continue-on-error",
        "xfail",
        "|| true",
        "--ignore=",
        "< <(",
        "run_macos_native",
        "macos-latest",
        "swift test",
        "pull_request_target",
        "numpy>=",
        "pillow>=",
    ):
        assert forbidden not in text, f"Forbidden construct found in workflow: {forbidden}"

    for required in (
        "contents: read",
        "python-version: ['3.11', '3.14']",
        "pull_request:",
        "push:",
        "workflow_dispatch:",
        "requirements/ci-synthetic.lock",
        "python -m pip list",
        "scripts/audit_active_synthetic_ci_manifest.py audit",
        "scripts/audit_active_synthetic_ci_manifest.py list-shard",
        "--output-file",
        "ffmpeg -version",
        "ffprobe -version",
    ):
        assert required in text, f"Missing required workflow directive: {required}"

    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for shard_id in payload["shards"]:
        assert shard_id in text, f"Manifest shard {shard_id!r} is not wired into active-synthetic-regressions.yml"
