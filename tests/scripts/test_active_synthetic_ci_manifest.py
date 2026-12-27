"""Unit and contract tests for ACTIVE_SYNTHETIC_CI_MANIFEST.json and its fail-closed auditor."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from audit_active_synthetic_ci_manifest import (
    REQUIRED_TEST_ROOTS,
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
) -> tuple[Path, Path]:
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
        "python_versions": ["3.11", "3.14"],
        "excluded_prefixes": ["tests/gate3/"],
        "tiers": {tier: {"description": tier} for tier in VALID_TIERS},
        "shards": {
            "fast-shard": {"tier": "linux-synthetic-fast"},
            "media-shard": {"tier": "linux-synthetic-media"},
        },
        "dedicated_workflows": dedicated_workflows or {},
        "modules": modules,
    }
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return tmp_path, manifest_path


def _base_valid_files() -> list[str]:
    return [
        "experiments/persistent_local_index/tests/test_pli_alpha.py",
        "tests/vip_fvs/integration/test_media.py",
        "tests/vip_fvs/unit/test_alpha.py",
    ]


def _base_valid_modules() -> list[dict]:
    return [
        {
            "test_path": "experiments/persistent_local_index/tests/test_pli_alpha.py",
            "tier": "linux-synthetic-media",
            "shard": "media-shard",
        },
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


@pytest.mark.parametrize(
    "case",
    [
        (
            [
                "tests/vip_fvs/adversarial/test_new_unclassified.py",
                "tests/gate3/test_parked_ignored.py",
            ],
            "tests/vip_fvs/adversarial/test_new_unclassified.py",
            ("tests/gate3/test_parked_ignored.py",),
        ),
        (
            ["experiments/persistent_local_index/tests/test_unclassified_pli.py"],
            "experiments/persistent_local_index/tests/test_unclassified_pli.py",
            (),
        ),
    ],
    ids=["active_tests_root", "persistent_local_index_root"],
)
def test_unlisted_active_test_file_causes_audit_to_fail_closed(
    tmp_path: Path,
    case: tuple[list[str], str, tuple[str, ...]],
) -> None:
    extra_files, expected_unlisted, expected_absent = case
    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=[*_base_valid_files(), *extra_files],
        modules=_base_valid_modules(),
    )
    proc = _run_script("audit", "--repo-root", str(repo), "--manifest", str(manifest_path))
    assert proc.returncode == 1
    assert expected_unlisted in proc.stderr
    for absent in expected_absent:
        assert absent not in proc.stderr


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
    modules = sorted(_base_valid_modules() + extra_modules, key=lambda item: item["test_path"])
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=_base_valid_files() + extra_files, modules=modules)
    errors, _ = audit_manifest(repo, manifest_path)
    for expected in expected_substrings:
        assert any(expected in err for err in errors), f"Missing {expected!r} in {errors}"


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
            *_base_valid_files(),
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
            [
                "experiments/persistent_local_index/tests/test_pli_alpha.py",
                "tests/vip_fvs/unit/test_alpha.py",
            ],
            [
                {
                    "test_path": "experiments/persistent_local_index/tests/test_pli_alpha.py",
                    "tier": "linux-synthetic-fast",
                    "shard": "fast-shard",
                },
                {"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
            ],
            "fast-shard",
            "zero assigned test modules",
        ),
        (
            _base_valid_files(),
            _base_valid_modules(),
            "nonexistent-shard",
            "unknown shard id",
        ),
        (
            [
                "experiments/persistent_local_index/tests/test_pli_alpha.py",
                "tests/vip_fvs/unit/test_alpha.py",
            ],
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
        "scripts/audit_active_synthetic_ci_manifest.py verify-outcomes",
        "VIP_OUTCOME_SUMMARY_FILE",
        'PYTEST_ADDOPTS="-p audit_active_synthetic_ci_manifest"',
        "--output-file",
        "ffmpeg -version",
        "ffprobe -version",
    ):
        assert required in text, f"Missing required workflow directive: {required}"

    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for shard_id in payload["shards"]:
        assert shard_id in text, f"Manifest shard {shard_id!r} is not wired into active-synthetic-regressions.yml"


def test_persistent_local_index_discovery_and_manifest_classification() -> None:
    discovered = discover_active_test_modules(ROOT, ("tests/gate3/",))
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest_paths = [entry["test_path"] for entry in payload["modules"]]
    assert len(manifest_paths) == len(set(manifest_paths))
    assert set(discovered) == set(manifest_paths)

    pli_prefix = "experiments/persistent_local_index/tests/"
    pli_discovered = {path for path in discovered if path.startswith(pli_prefix)}
    pli_entries = {entry["test_path"]: entry for entry in payload["modules"] if entry["test_path"].startswith(pli_prefix)}
    assert pli_discovered
    assert pli_discovered == set(pli_entries)

    expected_shard = sorted(path for path, entry in pli_entries.items() if entry.get("shard") == "persistent-local-index")
    errors, shard_paths = list_shard_modules(ROOT, MANIFEST, "persistent-local-index")
    assert errors == [], f"persistent-local-index list-shard failed: {errors}"
    assert shard_paths == expected_shard
    assert len(shard_paths) > 0
    assert "experiments/persistent_local_index/tests/" not in payload.get("out_of_scope_roots", {})

    manual_cases = (
        ("experiments/persistent_local_index/tests/test_siglip2_session.py", "550"),
        ("experiments/persistent_local_index/tests/test_embedding.py", "embedding.py"),
    )
    for manual_test, expected_detail in manual_cases:
        assert manual_test in pli_discovered
        assert manual_test not in shard_paths
        entry = pli_entries[manual_test]
        assert entry["tier"] == "manual-qualification"
        assert entry["shard"] is None
        assert "import torch" in entry["rationale"]
        assert expected_detail in entry["rationale"]


def test_persistent_local_index_job_wiring_in_workflow() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    job_marker = "  linux-persistent-local-index:"
    assert job_marker in text
    job_section = text.split(job_marker, maxsplit=1)[1]
    for required in (
        "needs: manifest-audit",
        "runs-on: ubuntu-latest",
        "python-version: ['3.11', '3.14']",
        "uses: ./.github/actions/ensure-ffmpeg",
        "requirements/ci-synthetic.lock",
        "PYTHONPATH: src:experiments:scripts",
        "VIP_REQUIRE_FFMPEG: '1'",
        "OPENBLAS_NUM_THREADS: '1'",
        "--shard persistent-local-index",
        "--output-file",
        'PYTEST_ADDOPTS="-p audit_active_synthetic_ci_manifest"',
        'python -m pytest -q -rs "${shard_tests[@]}"',
        "verify-outcomes",
    ):
        assert required in job_section, f"Missing {required!r} in linux-persistent-local-index job"
    assert job_section.index("uses: ./.github/actions/ensure-ffmpeg") < job_section.index("python -m pytest")


@pytest.mark.parametrize(
    ("new_path", "tier", "shard"),
    [
        ("experiments/persistent_local_index/tests/test_future_classified.py", "linux-synthetic-media", "media-shard"),
        ("tests/vip_fvs/unit/test_future_fast.py", "linux-synthetic-fast", "fast-shard"),
    ],
    ids=["new_pli_module", "new_tests_module"],
)
def test_newly_added_classified_module_passes_without_fixed_count(
    tmp_path: Path,
    new_path: str,
    tier: str,
    shard: str,
) -> None:
    modules = sorted(
        [*_base_valid_modules(), {"test_path": new_path, "tier": tier, "shard": shard}],
        key=lambda item: item["test_path"],
    )
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=[*_base_valid_files(), new_path], modules=modules)
    errors, summary = audit_manifest(repo, manifest_path)
    assert errors == [], errors
    assert summary["missing_roots"] == []
    assert summary["empty_roots"] == []
    _, shard_paths = list_shard_modules(repo, manifest_path, shard)
    assert new_path in shard_paths


@pytest.mark.parametrize(
    "case",
    [
        *[(root, False, "required test root missing") for root in REQUIRED_TEST_ROOTS],
        *[(root, True, "required test root is empty") for root in REQUIRED_TEST_ROOTS],
    ],
    ids=["missing_tests_root", "missing_pli_root", "empty_tests_root", "empty_pli_root"],
)
def test_missing_and_empty_required_roots_fail_distinctly(
    tmp_path: Path,
    case: tuple[str, bool, str],
) -> None:
    root_rel, create_empty_dir, expected_err = case
    prefix = f"{root_rel}/"
    remaining_files = [path for path in _base_valid_files() if not path.startswith(prefix)]
    remaining_modules = [entry for entry in _base_valid_modules() if not entry["test_path"].startswith(prefix)]
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=remaining_files, modules=remaining_modules)
    if create_empty_dir:
        (repo / root_rel).mkdir(parents=True, exist_ok=True)
    errors, summary = audit_manifest(repo, manifest_path)
    assert any(expected_err in err and root_rel in err for err in errors)
    if create_empty_dir:
        assert summary["missing_roots"] == []
        assert summary["empty_roots"] == [root_rel]
        assert summary["root_module_counts"][root_rel] == 0
    else:
        assert summary["missing_roots"] == [root_rel]
        assert summary["empty_roots"] == []
        with pytest.raises(FileNotFoundError, match=root_rel):
            discover_active_test_modules(repo, ("tests/gate3/",))


def test_zero_module_execution_shard_and_manual_torch_exclusion_in_fixture(tmp_path: Path) -> None:
    modules = sorted(
        [
            {
                "test_path": "experiments/persistent_local_index/tests/test_pli_alpha.py",
                "tier": "linux-synthetic-fast",
                "shard": "fast-shard",
            },
            {
                "test_path": "experiments/persistent_local_index/tests/test_torch_manual.py",
                "tier": "manual-qualification",
                "shard": None,
                "rationale": "Direct import torch requires manual qualification.",
            },
            {"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
        ],
        key=lambda item: item["test_path"],
    )
    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=[entry["test_path"] for entry in modules],
        modules=modules,
    )
    errors, summary = audit_manifest(repo, manifest_path)
    assert summary["shard_counts"]["media-shard"] == 0
    assert any("shard 'media-shard' has zero assigned test modules" in err for err in errors)
    list_errors, shard_paths = list_shard_modules(repo, manifest_path, "fast-shard")
    assert list_errors and shard_paths == []


@dataclass(frozen=True)
class _OutcomeProbeResult:
    pytest_rc: int
    verify_proc: subprocess.CompletedProcess[str]
    report: dict


def _run_outcome_probe(
    repo: Path,
    manifest_path: Path,
    pytest_args: list[str],
    selected_paths: list[str] | None = None,
) -> _OutcomeProbeResult:
    shard_file = repo / "selected.txt"
    outcome_file = repo / "outcomes.json"
    if selected_paths is None:
        list_proc = _run_list_shard(repo, manifest_path, "fast-shard", shard_file)
        assert list_proc.returncode == 0, list_proc.stderr
        targets = shard_file.read_text(encoding="utf-8").splitlines()
    else:
        shard_file.write_text("\n".join(selected_paths) + "\n", encoding="utf-8")
        targets = selected_paths

    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "scripts")
    env["VIP_SHARD_ID"] = "fast-shard"
    env["VIP_SELECTED_MODULES_FILE"] = str(shard_file)
    env["VIP_OUTCOME_SUMMARY_FILE"] = str(outcome_file)
    env["PYTEST_ADDOPTS"] = "-p audit_active_synthetic_ci_manifest"
    pytest_proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-rs", *pytest_args, *targets],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    verify_proc = _run_script(
        "verify-outcomes",
        "--repo-root",
        str(repo),
        "--manifest",
        str(manifest_path),
        "--shard",
        "fast-shard",
        "--selected-modules-file",
        str(shard_file),
        "--outcomes-file",
        str(outcome_file),
        "--pytest-exit-code",
        str(pytest_proc.returncode),
    )
    return _OutcomeProbeResult(pytest_proc.returncode, verify_proc, json.loads(verify_proc.stdout))


def _write_outcome_fixture(tmp_path: Path, extra_fast_files: dict[str, str]) -> tuple[Path, Path]:
    modules = sorted(
        [
            *_base_valid_modules(),
            *[
                {"test_path": rel, "tier": "linux-synthetic-fast", "shard": "fast-shard"}
                for rel in extra_fast_files
            ],
        ],
        key=lambda item: item["test_path"],
    )
    repo, manifest_path = _copy_minimal_repo(
        tmp_path,
        test_files=[*_base_valid_files(), *extra_fast_files],
        modules=modules,
    )
    for rel, body in extra_fast_files.items():
        (repo / rel).write_text(body, encoding="utf-8")
    return repo, manifest_path


def test_outcome_accounting_separates_module_coverage_from_mixed_test_outcomes(tmp_path: Path) -> None:
    mixed_body = (
        "import pytest\n\n"
        "def test_pass() -> None:\n    assert True\n\n"
        "@pytest.mark.skip(reason='platform skip')\n"
        "def test_skip() -> None:\n    assert True\n\n"
        "@pytest.mark.xfail(reason='known bug')\n"
        "def test_xfail() -> None:\n    assert False\n\n"
        "@pytest.mark.xfail(reason='fixed bug', strict=False)\n"
        "def test_xpass() -> None:\n    assert True\n"
    )
    repo, manifest_path = _write_outcome_fixture(tmp_path, {"tests/vip_fvs/unit/test_mixed.py": mixed_body})
    result = _run_outcome_probe(repo, manifest_path, [])
    assert result.pytest_rc == 0
    assert result.verify_proc.returncode == 0, result.verify_proc.stderr
    assert result.report["ok"] is True
    assert result.report["module_coverage"]["selected_module_count"] == 2
    assert result.report["module_coverage"]["omitted_modules"] == []
    outcomes = result.report["test_outcomes"]
    assert outcomes["collected"] == 5
    assert outcomes["passed"] == 2
    assert outcomes["skipped"] == 1
    assert outcomes["xfailed"] == 1
    assert outcomes["xpassed"] == 1
    assert outcomes["failed"] == 0
    assert outcomes["errors"] == 0
    assert outcomes["deselected"] == 0


@pytest.mark.parametrize(
    ("body", "expected_rc", "expected_counts"),
    [
        ("def test_boom() -> None:\n    assert False\n", 1, {"failed": 1, "errors": 0, "collection_errors": 0}),
        (
            "import pytest\n\n@pytest.fixture\ndef broken():\n    raise RuntimeError('setup')\n\n"
            "def test_s(broken) -> None:\n    assert True\n",
            1,
            {"failed": 0, "errors": 1, "setup_errors": 1, "teardown_errors": 0},
        ),
        (
            "import pytest\n\n@pytest.fixture\ndef bad_td():\n    yield\n    raise RuntimeError('td')\n\n"
            "def test_t(bad_td) -> None:\n    assert True\n",
            1,
            {"passed": 2, "failed": 0, "errors": 1, "teardown_errors": 1, "setup_errors": 0},
        ),
        ("def broken_syntax(:\n", 2, {"failed": 0, "errors": 1, "collection_errors": 1}),
    ],
    ids=["call_failure", "setup_error", "teardown_error", "collection_error"],
)
def test_outcome_accounting_distinguishes_call_failures_from_phase_errors(
    tmp_path: Path,
    body: str,
    expected_rc: int,
    expected_counts: dict[str, int],
) -> None:
    repo, manifest_path = _write_outcome_fixture(tmp_path, {"tests/vip_fvs/unit/test_err.py": body})
    result = _run_outcome_probe(repo, manifest_path, [])
    assert result.pytest_rc == expected_rc
    assert result.verify_proc.returncode == expected_rc
    assert result.report["ok"] is False
    for key, value in expected_counts.items():
        assert result.report["test_outcomes"][key] == value, result.report


def test_outcome_accounting_fails_closed_on_unexpected_deselection_and_omission(tmp_path: Path) -> None:
    repo, manifest_path = _write_outcome_fixture(
        tmp_path,
        {"tests/vip_fvs/unit/test_extra.py": "def test_keep() -> None:\n    assert True\n"},
    )
    deselected = _run_outcome_probe(repo, manifest_path, ["-k", "test_keep"])
    assert deselected.pytest_rc == 0
    assert deselected.verify_proc.returncode == 1
    assert deselected.report["test_outcomes"]["deselected"] == 1
    assert "unexpected pytest deselection" in deselected.verify_proc.stderr

    shard_file = repo / "selected_omitted.txt"
    outcome_file = repo / "outcomes_omitted.json"
    shard_file.write_text("tests/vip_fvs/unit/test_alpha.py\ntests/vip_fvs/unit/test_extra.py\n", encoding="utf-8")
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "scripts")
    env["VIP_SHARD_ID"] = "fast-shard"
    env["VIP_SELECTED_MODULES_FILE"] = str(shard_file)
    env["VIP_OUTCOME_SUMMARY_FILE"] = str(outcome_file)
    env["PYTEST_ADDOPTS"] = "-p audit_active_synthetic_ci_manifest"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/vip_fvs/unit/test_alpha.py"],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    verify = _run_script(
        "verify-outcomes",
        "--repo-root",
        str(repo),
        "--manifest",
        str(manifest_path),
        "--shard",
        "fast-shard",
        "--selected-modules-file",
        str(shard_file),
        "--outcomes-file",
        str(outcome_file),
        "--pytest-exit-code",
        "0",
    )
    assert verify.returncode == 1
    assert "omitted from pytest execution" in verify.stderr


@pytest.mark.parametrize(
    "case",
    [
        (None, 0, 1, "outcome accounting file not found"),
        (None, 2, 2, "outcome accounting file not found"),
        ("{bad json", 0, 1, "malformed outcome accounting JSON"),
        ('{"schema_version": 1, "module_coverage": {}, "test_outcomes": {}}', 0, 1, "test_outcomes.deselected"),
    ],
    ids=["missing_on_pass", "missing_preserves_nonzero", "malformed_json", "incomplete_schema"],
)
def test_verify_outcomes_fails_closed_on_missing_or_malformed_accounting(
    tmp_path: Path,
    case: tuple[str | None, int, int, str],
) -> None:
    raw_content, pytest_rc, expected_rc, expected_err = case
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=_base_valid_files(), modules=_base_valid_modules())
    shard_file = repo / "selected.txt"
    shard_file.write_text("tests/vip_fvs/unit/test_alpha.py\n", encoding="utf-8")
    outcome_file = repo / "outcomes.json"
    if raw_content is not None:
        outcome_file.write_text(raw_content, encoding="utf-8")
    proc = _run_script(
        "verify-outcomes",
        "--repo-root",
        str(repo),
        "--manifest",
        str(manifest_path),
        "--shard",
        "fast-shard",
        "--selected-modules-file",
        str(shard_file),
        "--outcomes-file",
        str(outcome_file),
        "--pytest-exit-code",
        str(pytest_rc),
    )
    assert proc.returncode == expected_rc
    assert expected_err in proc.stderr
