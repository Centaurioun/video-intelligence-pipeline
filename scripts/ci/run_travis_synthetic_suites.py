"""Run each existing synthetic CI suite with independent log attribution."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable, Sequence


PRESERVED_HISTORY_COMMITS = (
    "d3d7a4611e375317e651049bceb345fe0d879744",
    "bf7e68e856cc64ddc5ca86be8172331320f77e74",
)

SUITES: dict[str, tuple[str, ...]] = {
    "synthetic-smoke": (
        "tests/gate0/unit/test_canonical_json.py",
        "tests/gate0/unit/test_config_freeze_d1.py",
        "tests/gate1/compat/test_three_arm_compat.py",
        "tests/gate2/unit/test_faults.py",
        "tests/gate3/test_fvs_synthetic.py",
        "tests/gate3/test_stream_namespace_safety.py",
        "tests/vip_fvs/unit/test_source_snapshot_temporal_single_read.py",
        "tests/vip_fvs/unit/test_source_snapshot_temporal_v2.py",
        "tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py",
        "tests/scripts/test_preflight_remaining_work_launch.py",
        "tests/vip_fvs/unit/test_corpus_separation.py",
        "tests/vip_fvs/unit/test_pilot_authorization.py",
        "tests/vip_fvs/unit/test_corpus_admission.py",
        "tests/vip_fvs/integration/test_cli_acceptance.py::test_index_local_cli_rejects_invalid_synthetic_preflight_before_runtime_or_source_read",
        "tests/vip_fvs/integration/test_cli_acceptance.py::test_run_cli_rejects_invalid_synthetic_preflight_before_service_or_output",
        "tests/vip_fvs/integration/test_cli_acceptance.py::test_prepare_real_cli_rejects_invalid_synthetic_preflight_before_real_dispatch",
        "tests/vip_fvs/integration/test_cli_acceptance.py::test_checked_synthetic_attestation_cannot_admit_real_index_cli_before_runtime",
        "tests/vip_fvs/integration/test_cli_acceptance.py::test_preview_real_cli_forwards_plan_bound_synthetic_context_before_adapter",
        "tests/vip_fvs/unit/test_coordinator.py::test_direct_run_rejects_forged_synthetic_preflight_before_source_read",
        "tests/vip_fvs/unit/test_coordinator.py::test_direct_index_local_rejects_forged_synthetic_preflight_before_engine",
        "tests/vip_fvs/unit/test_coordinator.py::test_direct_run_rechecks_source_digest_after_preflight_before_output",
        "tests/vip_fvs/unit/test_real_source_service.py::test_real_service_never_treats_synthetic_preflight_as_real_admission",
        "tests/vip_fvs/integration/test_multi_source_indexing.py::test_opt_in_preflight_rejects_late_binding_before_spec_source_read_or_index",
        "tests/vip_fvs/integration/test_multi_source_indexing.py::test_opt_in_preflight_digest_checks_whole_batch_before_engine_spec",
        "tests/vip_fvs/integration/test_multi_source_indexing.py::test_opt_in_preflight_rejects_noncanonical_manifest_digest_before_entry_checks",
        "tests/vip_fvs/integration/test_multi_source_indexing.py::test_opt_in_preflight_rechecks_all_source_bytes_after_generation_spec_before_index",
        "tests/vip_fvs/integration/test_multi_source_lifecycle.py::test_opt_in_reconciliation_checks_all_source_bytes_before_spec_or_removal",
        "tests/vip_fvs/integration/test_multi_source_lifecycle.py::test_opt_in_reconciliation_rechecks_batch_after_generation_spec_before_removal",
        "tests/vip_fvs/integration/test_multi_source_recovery.py::test_opt_in_resume_refuses_stale_batch_before_journal_creation",
        "tests/vip_fvs/integration/test_multi_source_recovery.py::test_opt_in_replay_rechecks_digest_before_journal_or_callbacks",
        "tests/vip_fvs/integration/test_real_preview_cli.py::test_synthetic_preview_preflight_validates_then_refuses_before_any_effect",
        "tests/vip_fvs/integration/test_real_preview_cli.py::test_synthetic_preview_opt_in_requires_both_ephemeral_inputs",
        "tests/vip_fvs/integration/test_real_preview_cli.py::test_synthetic_preview_preflight_rejects_mismatched_preview_authorization_before_effect",
        "tests/vip_fvs/integration/test_real_preview_cli.py::test_synthetic_preview_preflight_rejects_changed_preview_authorization_digest",
        "tests/vip_fvs/integration/test_real_preview_cli.py::test_synthetic_preview_preflight_rejects_stale_or_forged_binding_before_effect",
        "tests/vip_fvs/integration/test_real_preview_cli.py::test_preflight_data_cannot_be_silently_ignored_without_opt_in",
        "tests/vip_fvs/integration/test_real_preview_cli.py::test_legacy_preview_adapter_opt_out_keeps_missing_authorization_refusal",
    ),
    "gate0-d1": (
        "tests/gate0/media/test_authorized_local_d1_declaration.py",
        "tests/gate0/unit/test_authorized_local_d1_label_seams.py",
        "tests/gate0/unit/test_authorized_local_d1_model_seam.py",
        "tests/gate0/unit/test_authorized_local_d1_refusal.py",
        "tests/gate0/unit/test_config_freeze_d1.py",
        "tests/gate0/unit/test_reviewer_envelope_d1.py",
        "tests/gate0/unit/test_config.py",
        "tests/gate0/unit/test_identity.py",
        "tests/gate0/unit/test_launcher_attestation.py",
        "tests/gate0/unit/test_canonical_json.py",
    ),
    "gate0-broad": ("tests/gate0",),
    "gate2-report": ("tests/gate2",),
}


def verify_preserved_history(
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> bool:
    """Fail closed unless both frozen historical commits exist locally."""
    missing = []
    for commit in PRESERVED_HISTORY_COMMITS:
        # Preserve the source workflows' type-agnostic Git-object check: the
        # first frozen identity is a blob, while the second is a commit.
        command = ["git", "cat-file", "-e", commit]
        try:
            result = run(command, check=False)
        except OSError as error:
            print(f"History check error for {commit}: {error}")
            missing.append(commit)
            continue
        if result.returncode:
            print(f"Missing required historical commit: {commit}")
            missing.append(commit)
        else:
            print(f"Historical commit verified: {commit}")
    if missing:
        print("FAIL: required preserved Git history is unavailable")
        return False
    return True


def run_suites(
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    python_executable: str = sys.executable,
) -> int:
    if not verify_preserved_history(run=run):
        return 2

    environment = os.environ.copy()
    environment["PYTHONPATH"] = "src:experiments:scripts"
    failures = 0
    for suite_name, selectors in SUITES.items():
        command: Sequence[str] = (
            python_executable,
            "-m",
            "pytest",
            "-q",
            *selectors,
        )
        print(f"\n=== Suite: {suite_name} ===", flush=True)
        try:
            result = run(command, env=environment, check=False)
            return_code = result.returncode
        except OSError as error:
            print(f"Could not start {suite_name}: {error}")
            return_code = 127
        if return_code:
            failures += 1
            print(f"{suite_name}: FAIL (exit {return_code})")
        else:
            print(f"{suite_name}: PASS")

    if failures:
        print(f"Overall result: FAIL ({failures} suite(s) failed)")
        return 1
    print("Overall result: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_suites())
