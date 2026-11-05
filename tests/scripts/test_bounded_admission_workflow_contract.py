"""The PR #258 candidate carries its source, tests, workflow, and receipt steps."""
from __future__ import annotations

import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/python-synthetic-smoke.yml"
EXPECTED_ORIGINAL_SMOKE_BLOCK_SHA256 = (
    "65d561498cfe64554f4cbb7bb55fbb0824d1d3bb28a462b3f300bb337237af7a"
)
EXPECTED_NODE_IDS_SHA256 = (
    "4fd239a941011e352cd3e28d7f1413d36881f009a7bae9c3d6255e86ac7fec3f"
)


def _workflow_text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_candidate_contains_bounded_admission_source_and_expected_node_baseline() -> None:
    required = (
        "src/vip_fvs/_bounded_admission_fs.py",
        "src/vip_fvs/bounded_admission.py",
        "tests/vip_fvs/unit/test_bounded_admission.py",
        "tests/contracts/bounded_admission_expected_nodeids.json",
        "scripts/bounded_admission_receipt.py",
        "scripts/_bounded_admission/__init__.py",
        "scripts/_bounded_admission/contract.py",
        "scripts/_bounded_admission/junit.py",
        "scripts/_bounded_admission/identity.py",
        "scripts/_bounded_admission/validation.py",
        "scripts/_bounded_admission/execution.py",
    )
    missing = [path for path in required if not (ROOT / path).is_file()]
    assert not missing, f"PR #258 candidate is missing required paths: {missing}"

    import json

    node_ids = json.loads((ROOT / "tests/contracts/bounded_admission_expected_nodeids.json").read_text(encoding="utf-8"))
    canonical = (json.dumps(node_ids, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    assert hashlib.sha256(canonical).hexdigest() == EXPECTED_NODE_IDS_SHA256
    assert len(node_ids) == len(set(node_ids))


def test_python_matrix_keeps_both_supported_interpreters() -> None:
    assert "python-version: ['3.11', '3.14']" in _workflow_text()


def test_existing_synthetic_smoke_selection_is_unchanged() -> None:
    text = _workflow_text()
    marker = "      - name: Run deterministic local-only contract and timing tests"
    assert marker in text
    original = text.split(marker, 1)[1].split("\n      - name:", 1)[0]
    digest = hashlib.sha256(original.encode("utf-8")).hexdigest()
    assert digest == EXPECTED_ORIGINAL_SMOKE_BLOCK_SHA256


def test_pr258_has_explicit_focused_test_and_receipt_generation_and_verification() -> None:
    text = _workflow_text()
    required = (
        "Verify PR #258 bounded-admission workflow contract",
        "Generate PR #258 bounded-admission evidence",
        "Verify PR #258 bounded-admission receipt",
        "Upload PR #258 bounded-admission evidence",
        "tests/vip_fvs/unit/test_bounded_admission.py",
        "bounded-admission-junit.xml",
        "bounded-admission-receipt.json",
        "python scripts/bounded_admission_receipt.py run",
        "python scripts/bounded_admission_receipt.py verify",
        "github.event.pull_request.number == 258",
        "PR_MERGE_SHA: ${{ github.sha }}",
        "if-no-files-found: error",
    )
    missing = [value for value in required if value not in text]
    assert not missing, f"PR #258 focused workflow contract is incomplete: {missing}"


def test_focused_admission_job_does_not_mask_failures_or_skip_missing_source() -> None:
    text = _workflow_text()
    for forbidden in ("continue-on-error", "xfail", "if [ -f", "|| true", "--ignore="):
        assert forbidden not in text


def test_task2_canonical_history_job_is_scoped_to_its_own_pull_request() -> None:
    text = (ROOT / ".github/workflows/canonical-history-regressions.yml").read_text(encoding="utf-8")
    assert "if: ${{ github.event_name != 'pull_request' || github.event.pull_request.number == 265 }}" in text
    assert "  workflow_dispatch:\n" in text


def test_receipt_facade_keeps_run_and_verify_cli_actions(tmp_path: Path) -> None:
    import json
    import os
    import subprocess
    import sys

    script = ROOT / "scripts/bounded_admission_receipt.py"
    junit = tmp_path / "bounded-admission-junit.xml"
    receipt_path = tmp_path / "bounded-admission-receipt.json"
    env = os.environ.copy()
    for name in (
        "GITHUB_REPOSITORY", "GITHUB_EVENT_NAME", "PR_NUMBER", "PR_SOURCE_HEAD_SHA",
        "PR_BASE_SHA", "PR_MERGE_SHA", "GITHUB_SHA", "GITHUB_REF",
        "EXPECTED_PYTHON_VERSION", "GITHUB_RUN_ID", "GITHUB_JOB_ID", "LOGICAL_JOB_KEY",
    ):
        env.pop(name, None)

    run = subprocess.run(
        [sys.executable, str(script), "run", "--repo-root", str(ROOT), "--junit", str(junit),
         "--receipt", str(receipt_path)],
        env=env, capture_output=True, text=True, check=False,
    )
    assert run.returncode == 1
    payload = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert payload["status"] == "BLOCKED"
    assert payload["test_execution_status"] == "NOT RUN"

    verify = subprocess.run(
        [sys.executable, str(script), "verify", "--repo-root", str(ROOT), "--junit", str(junit),
         "--receipt", str(receipt_path)],
        env=env, capture_output=True, text=True, check=False,
    )
    assert verify.returncode == 1
    assert "verification context blocked" in verify.stderr
