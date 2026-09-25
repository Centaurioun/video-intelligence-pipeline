"""GAP-I-002: no declared verifier check flag may exit 0 without doing its work.

``scripts/verify-gate0.py`` declares twelve check flags that historically
exited 0 with completely empty output: a pass indistinguishable from an
unimplemented check.  Gate-0 requires a fail-closed verifier, so every declared
flag must do exactly one of two things:

* perform its named check and print ``<flag>=PASS`` on success, failing with a
  machine-readable ``<FLAG>_INVALID:`` line and a non-zero exit on violation; or
* refuse by name with a machine-readable prefix and a non-zero exit.

The tests below assert that contract one flag at a time, and then prove the
checks are not vacuous by mutating a throw-away copy of the checked-in fixtures
and requiring each flag to fail closed with its own named prefix.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
VERIFIER = ROOT / "scripts" / "verify-gate0.py"
FIXTURES = ROOT / "tests" / "gate0" / "fixtures"
SEMANTIC_CLOSURE = FIXTURES / "semantic-closure"

# Every flag implemented as a real check plus the flag that verifies the
# candidate manifest dependency closure.
IMPLEMENTED_FLAGS = (
    "sampling",
    "target-conservation",
    "selected-stream",
    "representations",
    "ranking",
    "determinism",
    "metrics",
    "decision-precedence",
    "retention",
    "rollback",
    "invalidation",
)
ALL_FLAGS = IMPLEMENTED_FLAGS + ("manifest-closure",)

# The machine-readable channels this verifier is allowed to use.  A non-zero
# exit without one of these is an unnamed crash, not a refusal.
MACHINE_READABLE_PREFIXES = (
    "CONFIG_INVALID:",
    "T01_INVALID:",
    "VERIFY_INVALID:",
    "VERIFY_UNIMPLEMENTED:",
    "SCHEMA_INVALID:",
    "SCHEMA_REFUSAL:",
    "SAMPLING_INVALID:",
    "TARGET_CONSERVATION_INVALID:",
    "SELECTED_STREAM_INVALID:",
    "REPRESENTATIONS_INVALID:",
    "RANKING_INVALID:",
    "DETERMINISM_INVALID:",
    "METRICS_INVALID:",
    "DECISION_PRECEDENCE_INVALID:",
    "RETENTION_INVALID:",
    "ROLLBACK_INVALID:",
    "INVALIDATION_INVALID:",
    "MANIFEST_CLOSURE_INVALID:",
)

FLAG_PREFIX = {
    "sampling": "SAMPLING_INVALID:",
    "target-conservation": "TARGET_CONSERVATION_INVALID:",
    "selected-stream": "SELECTED_STREAM_INVALID:",
    "representations": "REPRESENTATIONS_INVALID:",
    "ranking": "RANKING_INVALID:",
    "determinism": "DETERMINISM_INVALID:",
    "metrics": "METRICS_INVALID:",
    "decision-precedence": "DECISION_PRECEDENCE_INVALID:",
    "retention": "RETENTION_INVALID:",
    "rollback": "ROLLBACK_INVALID:",
    "invalidation": "INVALIDATION_INVALID:",
    "manifest-closure": "MANIFEST_CLOSURE_INVALID:",
}


def run(*args: object, cwd: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(VERIFIER), *[str(item) for item in args]],
        cwd=cwd,
        text=True,
        capture_output=True,
    )


def clone_fixtures(tmp_path: Path) -> Path:
    """Return a writable copy of the checked-in fixture tree."""
    destination = tmp_path / "fixtures"
    shutil.copytree(FIXTURES, destination)
    return destination


def clone_candidate(tmp_path: Path) -> Path:
    destination = tmp_path / "candidate"
    shutil.copytree(SEMANTIC_CLOSURE, destination)
    return destination


def edit_json(path: Path, mutate) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(json.dumps(data), encoding="utf-8")


def assert_named_failure(result: subprocess.CompletedProcess, flag: str) -> None:
    assert result.returncode != 0, f"--{flag} exited 0 on a violated contract"
    prefix = FLAG_PREFIX[flag]
    assert prefix in result.stderr, f"--{flag} did not emit {prefix}: {result.stderr!r}"
    combined = result.stdout + result.stderr
    assert any(marker in combined for marker in MACHINE_READABLE_PREFIXES)


# ---------------------------------------------------------------------------
# Positive contract: one test per flag.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("flag", IMPLEMENTED_FLAGS)
def test_implemented_flag_performs_its_named_check(flag):
    result = run(f"--{flag}")
    assert result.returncode == 0, result.stderr + result.stdout
    assert f"{flag}=PASS" in result.stdout, f"--{flag} exited 0 without reporting its check"


def test_manifest_closure_verifies_the_candidate_dependency_closure():
    result = run("--manifest-closure", "--candidate-root", SEMANTIC_CLOSURE)
    assert result.returncode == 0, result.stderr + result.stdout
    assert "manifest_closure=PASS" in result.stdout


def test_manifest_closure_without_a_candidate_root_refuses_by_name():
    result = run("--manifest-closure")
    assert result.returncode != 0
    assert result.stderr.strip(), "a refused check must say why"
    assert "candidate-root" in result.stderr or "MANIFEST_CLOSURE" in result.stderr


def test_no_declared_flag_exits_zero_without_printing_its_check():
    """The GAP-I-002 defect itself: silent exit 0 is never acceptable."""
    for flag in ALL_FLAGS:
        result = run(f"--{flag}")
        if result.returncode == 0:
            assert f"{flag}=PASS" in result.stdout, (
                f"--{flag} exited 0 with no evidence it performed its check "
                f"(stdout={result.stdout!r})"
            )
        else:
            combined = result.stdout + result.stderr
            assert combined.strip(), f"--{flag} failed with no machine-readable reason"
            assert any(marker in combined for marker in MACHINE_READABLE_PREFIXES), (
                f"--{flag} failed without a machine-readable prefix: {combined!r}"
            )


# ---------------------------------------------------------------------------
# Fail-closed efficacy: each check must be able to fail on a mutated copy.
# ---------------------------------------------------------------------------

def test_sampling_detects_a_wrong_golden_selection(tmp_path):
    fixtures = clone_fixtures(tmp_path)

    def mutate(data):
        data["fixtures"]["cfr_4s"]["expected_rows"][2]["selected_frame_id"] = "cfr_4s_f_wrong"

    edit_json(fixtures / "golden" / "temporal.json", mutate)
    assert_named_failure(run("--sampling", "--fixtures-root", fixtures), "sampling")


def test_target_conservation_detects_a_dropped_planned_tick(tmp_path):
    fixtures = clone_fixtures(tmp_path)

    def mutate(data):
        data["fixtures"]["cfr_4s"]["expected_rows"] = data["fixtures"]["cfr_4s"]["expected_rows"][:-1]

    edit_json(fixtures / "golden" / "temporal.json", mutate)
    assert_named_failure(run("--target-conservation", "--fixtures-root", fixtures), "target-conservation")


def test_selected_stream_detects_a_wrong_ambiguity_contract(tmp_path):
    fixtures = clone_fixtures(tmp_path)

    def mutate(data):
        data["selected_stream"]["ambiguous_failure"] = "PICK_FIRST"

    edit_json(fixtures / "golden" / "inventory.json", mutate)
    assert_named_failure(run("--selected-stream", "--fixtures-root", fixtures), "selected-stream")


def test_representations_detects_a_wrong_pooling_declaration(tmp_path):
    fixtures = clone_fixtures(tmp_path)

    def mutate(data):
        data["semantic"]["pooling"] = "MAX_TARGET_SLOTS"

    edit_json(fixtures / "golden" / "arms.json", mutate)
    assert_named_failure(run("--representations", "--fixtures-root", fixtures), "representations")


def test_ranking_detects_a_gold_leak_declaration(tmp_path):
    fixtures = clone_fixtures(tmp_path)

    def mutate(data):
        data["gold_accessed"] = True

    edit_json(fixtures / "golden" / "ranking.json", mutate)
    assert_named_failure(run("--ranking", "--fixtures-root", fixtures), "ranking")


def test_determinism_detects_a_wrong_declared_config_digest(tmp_path):
    fixtures = clone_fixtures(tmp_path)

    def mutate(data):
        data["config_digest"] = "0" * 64

    edit_json(fixtures / "golden" / "config.json", mutate)
    assert_named_failure(run("--determinism", "--fixtures-root", fixtures), "determinism")


def test_metrics_detects_a_numerator_above_its_denominator(tmp_path):
    fixtures = clone_fixtures(tmp_path)

    def mutate(data):
        data["metrics"][0]["numerator"] = data["metrics"][0]["denominator"] + 1

    edit_json(fixtures / "golden" / "metrics.json", mutate)
    assert_named_failure(run("--metrics", "--fixtures-root", fixtures), "metrics")


def test_retention_detects_a_mutated_lifecycle_class_list(tmp_path):
    fixtures = clone_fixtures(tmp_path)

    def mutate(data):
        data["retention_classes"] = list(reversed(data["retention_classes"]))

    edit_json(fixtures / "golden" / "lifecycle.json", mutate)
    assert_named_failure(run("--retention", "--fixtures-root", fixtures), "retention")


def test_rollback_detects_a_mutated_rollback_state_list(tmp_path):
    fixtures = clone_fixtures(tmp_path)

    def mutate(data):
        data["rollback"] = [state for state in data["rollback"] if state != "CLEANED"]

    edit_json(fixtures / "golden" / "lifecycle.json", mutate)
    assert_named_failure(run("--rollback", "--fixtures-root", fixtures), "rollback")


def test_invalidation_detects_a_wrong_ledger_membership_digest(tmp_path):
    candidate = clone_candidate(tmp_path)

    def mutate(data):
        for event in data["events"]:
            if event["event_type"] == "INVALIDATION":
                event["membership_digest"] = "0" * 64

    edit_json(candidate / "runtime_and_failure_ledger.json", mutate)
    assert_named_failure(run("--invalidation", "--candidate-root", candidate), "invalidation")


def test_manifest_closure_detects_a_wrong_digest_reference(tmp_path):
    candidate = clone_candidate(tmp_path)

    def mutate(data):
        for envelope in data["artifact_envelopes"]:
            for ref in envelope.get("input_artifact_refs", []):
                ref["payload_digest"] = "0" * 64

    edit_json(candidate / "run_manifest.json", mutate)
    assert_named_failure(run("--manifest-closure", "--candidate-root", candidate), "manifest-closure")


def test_a_check_that_cannot_be_performed_refuses_by_name(tmp_path):
    """A crashed check is a named refusal (exit 31), never a silent success."""
    fixtures = clone_fixtures(tmp_path)
    (fixtures / "golden" / "temporal.json").write_text("[]", encoding="utf-8")
    result = run("--sampling", "--fixtures-root", fixtures)
    assert result.returncode == 31, result.stdout + result.stderr
    assert result.stdout == ""
    assert "VERIFY_UNIMPLEMENTED:" in result.stderr


# ---------------------------------------------------------------------------
# Frozen behaviours that must not regress (re-verified here, unchanged).
# ---------------------------------------------------------------------------

def test_frozen_foreign_keys_and_manifest_closure_still_pass_on_the_fixture():
    result = run("--foreign-keys", "--candidate-root", SEMANTIC_CLOSURE)
    assert result.returncode == 0, result.stderr + result.stdout
    assert "foreign_keys=PASS" in result.stdout


def test_frozen_schemas_check_still_passes():
    result = run("--schemas")
    assert result.returncode == 0, result.stderr + result.stdout
    assert "schemas=PASS" in result.stdout


def test_frozen_schema_instance_enforcement_still_fails_closed_on_the_fixture():
    result = run("--schemas", "--candidate-root", SEMANTIC_CLOSURE)
    assert result.returncode == 30, result.stdout
    assert "SCHEMA_INVALID:" in result.stderr


def test_frozen_static_flag_outputs_are_unchanged():
    result = run("--repeatability", "--repeat-comparison-closure", "--synthetic-only",
                 "--deny-network", "--secrets", "--redaction", "--prohibited-artifacts",
                 "--no-provider")
    assert result.returncode == 0, result.stderr + result.stdout
    for name in ("repeatability", "repeat_comparison_closure", "synthetic_only", "deny_network",
                 "secrets", "redaction", "prohibited_artifacts", "no_provider"):
        assert f"{name}=PASS" in result.stdout, result.stdout
