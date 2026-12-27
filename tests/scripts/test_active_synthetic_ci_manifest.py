"""Unit and contract tests for ACTIVE_SYNTHETIC_CI_MANIFEST.json and its fail-closed auditor."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from _active_synthetic_ci_manifest_rules import OUTCOME_SCHEMA_VERSION, validate_outcome_record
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

_BASE_VALID_MODULES: tuple[dict, ...] = (
    {
        "test_path": "experiments/persistent_local_index/tests/test_pli_alpha.py",
        "tier": "linux-synthetic-media",
        "shard": "media-shard",
    },
    {"test_path": "tests/vip_fvs/integration/test_media.py", "tier": "linux-synthetic-media", "shard": "media-shard"},
    {"test_path": "tests/vip_fvs/unit/test_alpha.py", "tier": "linux-synthetic-fast", "shard": "fast-shard"},
)
_BASE_VALID_FILES: tuple[str, ...] = tuple(entry["test_path"] for entry in _BASE_VALID_MODULES)


def _copy_minimal_repo(
    tmp_path: Path,
    test_files: list[str] | dict[str, str],
    modules: list[dict],
    dedicated_workflows: dict | None = None,
) -> tuple[Path, Path]:
    default_body = "def test_placeholder():\n    assert True\n"
    items = test_files.items() if isinstance(test_files, dict) else ((rel, default_body) for rel in test_files)
    for rel, body in items:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")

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
        "--repo-root", str(repo),
        "--manifest", str(manifest_path),
        "--shard", shard_id,
        "--output-file", str(out_file),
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
        test_files=[*_BASE_VALID_FILES, *extra_files],
        modules=list(_BASE_VALID_MODULES),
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
    modules = sorted([*_BASE_VALID_MODULES, *extra_modules], key=lambda item: item["test_path"])
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=[*_BASE_VALID_FILES, *extra_files], modules=modules)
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

    modules = [
        *_BASE_VALID_MODULES,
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
            *_BASE_VALID_FILES,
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
                "experiments/persistent_local_index/tests/test_torch_manual.py",
                "tests/vip_fvs/unit/test_alpha.py",
            ],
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
            "fast-shard",
            "shard 'media-shard' has zero assigned test modules",
        ),
        (
            list(_BASE_VALID_FILES),
            list(_BASE_VALID_MODULES),
            "nonexistent-shard",
            "unknown shard id",
        ),
        (
            [
                "experiments/persistent_local_index/tests/test_pli_alpha.py",
                "tests/vip_fvs/unit/test_alpha.py",
            ],
            list(_BASE_VALID_MODULES),
            "media-shard",
            "dangling manifest entry",
        ),
    ],
    ids=["empty_shard_with_manual_torch", "unknown_shard", "missing_path"],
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
        "list-shard", "--repo-root", str(ROOT), "--manifest", str(MANIFEST), "--shard", "linux-synthetic-media",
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
        'python -m pytest -q -rs "${shard_tests[@]}"',
        "verify-outcomes",
    ):
        assert required in job_section, f"Missing {required!r} in linux-persistent-local-index job"
    assert job_section.index("uses: ./.github/actions/ensure-ffmpeg") < job_section.index("python -m pytest")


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
        [*_BASE_VALID_MODULES, {"test_path": new_path, "tier": tier, "shard": shard}],
        key=lambda item: item["test_path"],
    )
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=[*_BASE_VALID_FILES, new_path], modules=modules)
    errors, summary = audit_manifest(repo, manifest_path)
    assert errors == [], errors
    assert summary["missing_roots"] == []
    assert summary["empty_roots"] == []
    _, shard_paths = list_shard_modules(repo, manifest_path, shard)
    assert new_path in shard_paths


@pytest.mark.parametrize(
    "case",
    [
        ("tests", False, "required test root missing"),
        ("experiments/persistent_local_index/tests", False, "required test root missing"),
        ("tests", True, "required test root is empty"),
        ("experiments/persistent_local_index/tests", True, "required test root is empty"),
    ],
    ids=["missing_tests_root", "missing_pli_root", "empty_tests_root", "empty_pli_root"],
)
def test_missing_and_empty_required_roots_fail_distinctly(
    tmp_path: Path,
    case: tuple[str, bool, str],
) -> None:
    root_rel, create_empty_dir, expected_err = case
    prefix = f"{root_rel}/"
    remaining_files = [path for path in _BASE_VALID_FILES if not path.startswith(prefix)]
    remaining_modules = [entry for entry in _BASE_VALID_MODULES if not entry["test_path"].startswith(prefix)]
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


def _run_outcome_probe(
    repo: Path,
    manifest_path: Path,
    pytest_args: list[str],
    run_targets: list[str] | None = None,
) -> tuple[int, subprocess.CompletedProcess[str], dict]:
    shard_file = repo / "selected.txt"
    outcome_file = repo / "outcomes.json"
    list_proc = _run_list_shard(repo, manifest_path, "fast-shard", shard_file)
    assert list_proc.returncode == 0, list_proc.stderr
    targets = run_targets if run_targets is not None else shard_file.read_text(encoding="utf-8").splitlines()

    env = {
        **os.environ,
        "PYTHONPATH": str(ROOT / "scripts"),
        "VIP_SHARD_ID": "fast-shard",
        "VIP_SELECTED_MODULES_FILE": str(shard_file),
        "VIP_OUTCOME_SUMMARY_FILE": str(outcome_file),
        "PYTEST_ADDOPTS": "-p audit_active_synthetic_ci_manifest",
    }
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
        "--repo-root", str(repo),
        "--manifest", str(manifest_path),
        "--shard", "fast-shard",
        "--selected-modules-file", str(shard_file),
        "--outcomes-file", str(outcome_file),
        "--pytest-exit-code", str(pytest_proc.returncode),
    )
    return pytest_proc.returncode, verify_proc, json.loads(verify_proc.stdout)


@pytest.mark.parametrize(
    "case",
    [
        (
            "import pytest\n\n"
            "def test_pass() -> None:\n    assert True\n\n"
            "@pytest.mark.skip(reason='platform skip')\n"
            "def test_skip() -> None:\n    assert True\n\n"
            "@pytest.mark.xfail(reason='known bug')\n"
            "def test_xfail() -> None:\n    assert False\n\n"
            "@pytest.mark.xfail(reason='fixed bug', strict=False)\n"
            "def test_xpass() -> None:\n    assert True\n",
            0,
            True,
            {"collection_errors": 0, "collection_skipped": 0, "collection_xfailed": 0},
            {
                "collected": 5, "passed": 2, "skipped": 1, "xfailed": 1, "xpassed": 1,
                "failed": 0, "setup_errors": 0, "not_run": 0, "teardown_errors": 0, "deselected": 0,
            },
        ),
        (
            "def test_boom() -> None:\n    assert False\n",
            1,
            False,
            {"collection_errors": 0, "collection_skipped": 0},
            {"collected": 2, "passed": 1, "failed": 1, "setup_errors": 0, "teardown_errors": 0, "not_run": 0},
        ),
        (
            "import pytest\n\n@pytest.fixture\ndef broken():\n    raise RuntimeError('setup')\n\n"
            "def test_s(broken) -> None:\n    assert True\n",
            1,
            False,
            {"collection_errors": 0, "collection_skipped": 0},
            {"collected": 2, "passed": 1, "failed": 0, "setup_errors": 1, "teardown_errors": 0, "not_run": 0},
        ),
        (
            "import pytest\n\n@pytest.fixture\ndef bad_td():\n    yield\n    raise RuntimeError('td')\n\n"
            "def test_t(bad_td) -> None:\n    assert True\n",
            1,
            False,
            {"collection_errors": 0, "collection_skipped": 0},
            {"collected": 2, "passed": 2, "failed": 0, "setup_errors": 0, "teardown_errors": 1, "not_run": 0},
        ),
        (
            "import pytest\n\n@pytest.fixture\ndef bad_td():\n    yield\n    raise RuntimeError('td')\n\n"
            "def test_fail_and_td(bad_td) -> None:\n    assert False\n",
            1,
            False,
            {"collection_errors": 0, "collection_skipped": 0},
            {"collected": 2, "passed": 1, "failed": 1, "setup_errors": 0, "teardown_errors": 1, "not_run": 0},
        ),
        (
            "import pytest\n\n@pytest.fixture\ndef outer_td():\n    yield\n    raise RuntimeError('outer td')\n\n"
            "@pytest.fixture\ndef inner_setup(outer_td):\n    raise RuntimeError('inner setup')\n\n"
            "def test_setup_and_td(inner_setup) -> None:\n    assert True\n",
            1,
            False,
            {"collection_errors": 0, "collection_skipped": 0},
            {"collected": 2, "passed": 1, "failed": 0, "setup_errors": 1, "teardown_errors": 1, "not_run": 0},
        ),
        (
            "def broken_syntax(:\n",
            2,
            False,
            {"collection_errors": 1, "collection_skipped": 0, "collection_xfailed": 0},
            {"collected": 1, "passed": 0, "failed": 0, "setup_errors": 0, "teardown_errors": 0, "not_run": 1},
        ),
        (
            "import pytest\npytest.skip('optional dep missing', allow_module_level=True)\n",
            0,
            True,
            {"collection_errors": 0, "collection_skipped": 1, "collection_xfailed": 0},
            {"collected": 1, "passed": 1, "skipped": 0, "xfailed": 0, "failed": 0, "setup_errors": 0, "not_run": 0},
        ),
    ],
    ids=[
        "mixed_outcomes",
        "call_failure",
        "setup_error",
        "pass_and_teardown_overlap",
        "call_fail_and_teardown_overlap",
        "setup_fail_and_teardown_overlap",
        "collection_error",
        "collection_skip_separation",
    ],
)
def test_outcome_accounting_separates_module_coverage_and_phase_outcomes(
    tmp_path: Path,
    case: tuple[str, int, bool, dict[str, int], dict[str, int]],
) -> None:
    body, expected_rc, expected_ok, expected_collection, expected_counts = case
    extra_rel = "tests/vip_fvs/unit/test_probe.py"
    files = {**{rel: "def test_placeholder():\n    assert True\n" for rel in _BASE_VALID_FILES}, extra_rel: body}
    modules = sorted(
        [*_BASE_VALID_MODULES, {"test_path": extra_rel, "tier": "linux-synthetic-fast", "shard": "fast-shard"}],
        key=lambda item: item["test_path"],
    )
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=files, modules=modules)
    pytest_rc, verify_proc, report = _run_outcome_probe(repo, manifest_path, [])
    assert pytest_rc == expected_rc
    assert verify_proc.returncode == expected_rc, verify_proc.stderr
    assert report["ok"] is expected_ok
    assert report["errors"] == [], report
    assert report["module_coverage"]["selected_module_count"] == 2
    assert report["module_coverage"]["omitted_modules"] == []
    for key, value in expected_collection.items():
        assert report["collection_outcomes"][key] == value, report
    for key, value in expected_counts.items():
        assert report["test_outcomes"][key] == value, report


@pytest.mark.parametrize(
    "case",
    [
        (
            ["tests/a.py"],
            0,
            {"test_outcomes": {"collected": 1, "passed": 0}},
            "item outcome conservation violation",
        ),
        (
            ["tests/a.py"],
            0,
            {"schema_version": 1},
            "unsupported outcome schema_version",
        ),
        (
            ["tests/a.py"],
            0,
            {"test_outcomes": {"not_run": None}},
            "test_outcomes.not_run must be a non-negative integer",
        ),
        (
            ["tests/a.py"],
            0,
            {"test_outcomes": {"passed": 0, "failed": 1}},
            "contradictory successful record",
        ),
        (
            ["tests/a.py"],
            0,
            {"test_outcomes": {"teardown_errors": 1}},
            "contradictory successful record",
        ),
        (
            ["tests/a.py"],
            0,
            {"collection_outcomes": {"collection_errors": 1}},
            "contradictory successful record",
        ),
        (
            ["tests/a.py"],
            1,
            {"test_outcomes": {"teardown_errors": 2, "pytest_exit_code": 1}},
            "teardown_errors (2) exceeds executed items",
        ),
        (
            ["tests/a.py", "tests/b.py"],
            0,
            {"module_coverage": {"collected_modules": ["tests/a.py"], "collected_module_count": 1, "omitted_modules": []}},
            "disagrees with derived omissions",
        ),
        (
            ["tests/a.py"],
            0,
            {"module_coverage": {"omitted_modules": ["tests/a.py"]}},
            "disagrees with derived omissions",
        ),
        (
            ["tests/a.py"],
            0,
            {
                "module_coverage": {"collected_modules": ["tests/a.py", "tests/extra.py"], "collected_module_count": 2},
                "test_outcomes": {"collected": 2, "passed": 2},
            },
            "unexpected observed modules",
        ),
        (
            ["tests/a.py"],
            0,
            {
                "module_coverage": {"collected_modules": ["tests/a.py", "tests/a.py"], "collected_module_count": 2},
                "test_outcomes": {"collected": 2, "passed": 2},
            },
            "contains duplicate module entries",
        ),
        (
            ["tests/a.py"],
            0,
            {"module_coverage": {"collected_modules": [""], "reported_modules": "bad"}},
            "must be a list of non-empty strings",
        ),
        (
            ["tests/a.py", "tests/b.py"],
            0,
            {"test_outcomes": {"collected": 1, "passed": 1}},
            "inconsistent item/module totals",
        ),
        (
            ["tests/a.py"],
            0,
            {"module_coverage": {"reported_modules": ["tests/a.py"]}},
            "exceeds collection events",
        ),
    ],
    ids=[
        "collected_1_all_zero_exit_0",
        "legacy_schema_v1",
        "missing_outcome_category",
        "exit_0_with_failed",
        "exit_0_with_teardown_error",
        "exit_0_with_collection_error",
        "teardown_exceeds_executed",
        "forged_empty_omissions",
        "incorrect_nonempty_omissions",
        "unexpected_observed_module",
        "duplicate_collected_module",
        "malformed_module_coverage",
        "inconsistent_item_module_totals",
        "reported_modules_exceed_collection_events",
    ],
)
def test_validate_outcome_record_rejects_adversarial_records(
    case: tuple[list[str], int, dict, str],
) -> None:
    expected_modules, exit_code, overrides, expected_err = case
    record: dict = {
        "schema_version": OUTCOME_SCHEMA_VERSION,
        "module_coverage": {
            "shard_id": "fast-shard",
            "selected_modules": list(expected_modules),
            "selected_module_count": len(expected_modules),
            "collected_modules": list(expected_modules),
            "collected_module_count": len(expected_modules),
            "reported_modules": [],
            "omitted_modules": [],
        },
        "collection_outcomes": {"collection_errors": 0, "collection_skipped": 0, "collection_xfailed": 0},
        "test_outcomes": {
            "collected": len(expected_modules),
            "passed": len(expected_modules),
            "skipped": 0,
            "xfailed": 0,
            "xpassed": 0,
            "failed": 0,
            "setup_errors": 0,
            "not_run": 0,
            "deselected": 0,
            "teardown_errors": 0,
            "pytest_exit_code": exit_code,
        },
    }
    for section, patch in overrides.items():
        if isinstance(patch, dict) and isinstance(record.get(section), dict):
            record[section].update(patch)
        else:
            record[section] = patch
    errors = validate_outcome_record(record, "fast-shard", expected_modules, exit_code)
    assert any(expected_err in err for err in errors), f"Expected {expected_err!r} in {errors}"


def test_outcome_accounting_fails_closed_on_unexpected_deselection_and_omission(tmp_path: Path) -> None:
    extra_rel = "tests/vip_fvs/unit/test_extra.py"
    files = {
        **{rel: "def test_placeholder():\n    assert True\n" for rel in _BASE_VALID_FILES},
        extra_rel: "def test_keep() -> None:\n    assert True\n",
    }
    modules = sorted(
        [*_BASE_VALID_MODULES, {"test_path": extra_rel, "tier": "linux-synthetic-fast", "shard": "fast-shard"}],
        key=lambda item: item["test_path"],
    )
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=files, modules=modules)

    desel_rc, desel_verify, desel_report = _run_outcome_probe(repo, manifest_path, ["-k", "test_keep"])
    assert desel_rc == 0
    assert desel_verify.returncode == 1
    assert desel_report["test_outcomes"]["deselected"] == 1
    assert "unexpected pytest deselection" in desel_verify.stderr

    omit_rc, omit_verify, omit_report = _run_outcome_probe(
        repo,
        manifest_path,
        [],
        run_targets=["tests/vip_fvs/unit/test_alpha.py"],
    )
    assert omit_rc == 0
    assert omit_verify.returncode == 1
    assert omit_report["module_coverage"]["omitted_modules"] == [extra_rel]
    assert "omitted from pytest execution" in omit_verify.stderr


@pytest.mark.parametrize(
    "case",
    [
        (None, 0, 1, "outcome accounting file not found"),
        (None, 2, 2, "outcome accounting file not found"),
        ("{bad json", 0, 1, "malformed outcome accounting JSON"),
        ('{"schema_version": 2, "module_coverage": {}, "collection_outcomes": {}, "test_outcomes": {}}', 0, 1, "test_outcomes.deselected"),
    ],
    ids=["missing_on_pass", "missing_preserves_nonzero", "malformed_json", "incomplete_schema"],
)
def test_verify_outcomes_fails_closed_on_missing_or_malformed_accounting(
    tmp_path: Path,
    case: tuple[str | None, int, int, str],
) -> None:
    raw_content, pytest_rc, expected_rc, expected_err = case
    repo, manifest_path = _copy_minimal_repo(tmp_path, test_files=list(_BASE_VALID_FILES), modules=list(_BASE_VALID_MODULES))
    shard_file = repo / "selected.txt"
    shard_file.write_text("tests/vip_fvs/unit/test_alpha.py\n", encoding="utf-8")
    outcome_file = repo / "outcomes.json"
    if raw_content is not None:
        outcome_file.write_text(raw_content, encoding="utf-8")
    proc = _run_script(
        "verify-outcomes",
        "--repo-root", str(repo),
        "--manifest", str(manifest_path),
        "--shard", "fast-shard",
        "--selected-modules-file", str(shard_file),
        "--outcomes-file", str(outcome_file),
        "--pytest-exit-code", str(pytest_rc),
    )
    assert proc.returncode == expected_rc
    assert expected_err in proc.stderr
