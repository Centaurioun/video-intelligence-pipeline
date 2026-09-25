import json
import subprocess
import sys

from gate0.repeat import compare_replays, frozen_input_digest, repeat_projection
from gate0.launcher_attestation import encode_attestation
from gate0.stages.preflight import SandboxAttestation


def _run(tmp_path, **changes):
    run = tmp_path / "run-1"
    run.mkdir()
    manifest = {
        "run_id": "run-1",
        "status": "REPORTED",
        "source_revision_ids": ["rev-1"],
        "sample_manifest_digest": "b" * 64,
        "representation_digests": ["c" * 64],
        "ranking_digest": "d" * 64,
        "metrics_digest": "e" * 64,
        "config_digest": "f" * 64,
        "ranked_candidates": [{"candidate_id": "cand-1", "score": 1.0}],
        "runtime": {"python_version": "3.11.9", "timing_ms": 1},
    }
    manifest["frozen_input"] = {key: manifest[key] for key in
                                 ("source_revision_ids", "sample_manifest_digest",
                                  "representation_digests", "ranking_digest",
                                  "metrics_digest", "config_digest")}
    manifest["frozen_input_digests"] = {
        mode: frozen_input_digest(mode, manifest) for mode in ("frozen-index", "full-pipeline")
    }
    manifest["frozen_input_digest"] = manifest["frozen_input_digests"]["frozen-index"]
    manifest.update(changes)
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return run


# --- TEST-ONLY synthetic repeat executors (never importable product code) ---
#
# These stand in for the authorized real mode executor that Root-I production
# does not have. They are passed through the keyword-only `repeat_executor`
# seam of `gate0.cli._repeat`, which no CLI argument, config key or environment
# variable can reach.

def synthetic_executor(*, mode, predecessor, run_dir, config_path, input_root):
    """An honest independent repeat attempt: identity unchanged.

    Only an observation-only field (`runtime.timing_ms`) differs, so the
    canonical identity projection is byte-identical and the sealed comparison
    must measure EQUAL -- while the observation identity is distinct.
    """
    produced = json.loads(json.dumps(predecessor))
    produced["runtime"] = {**produced.get("runtime", {}), "timing_ms": 999}
    return produced


def mutation_executor(*, mode, predecessor, run_dir, config_path, input_root):
    """A tampered repeat attempt: `ranked_candidates` identity drifts."""
    produced = synthetic_executor(mode=mode, predecessor=predecessor, run_dir=run_dir,
                                  config_path=config_path, input_root=input_root)
    produced["ranked_candidates"][0]["candidate_id"] = "tampered"
    return produced


def test_repeat_projection_ignores_runtime_observations_but_keeps_identity():
    left = {"candidate_id": "c", "score": 0.5, "runtime": {"timing_ms": 1}}
    right = {"candidate_id": "c", "score": 0.5, "runtime": {"timing_ms": 99}}
    assert repeat_projection(left) == repeat_projection(right)
    assert compare_replays(left, {**right, "candidate_id": "different"}).equal is False


def test_frozen_input_digest_is_ordered_and_mode_bound():
    base = {"source_revision_ids": ["rev"], "sample_manifest_digest": "a" * 64,
            "representation_digests": ["b" * 64], "ranking_digest": "c" * 64,
            "metrics_digest": "d" * 64, "config_digest": "e" * 64}
    assert frozen_input_digest("frozen-index", base) != frozen_input_digest("full-pipeline", base)


def test_repeat_cli_rejects_digest_binding_and_wrong_reported_run(tmp_path):
    run = _run(tmp_path)
    output_root = tmp_path
    command = [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
               "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
               "--output-root", str(output_root), "--run-id", "run-1", "--mode", "frozen-index",
               "--predecessor-run-id", "run-1", "--frozen-input-digest", "0" * 64]
    result = subprocess.run(command, cwd=__file__.split("/tests/")[0], text=True, capture_output=True)
    assert result.returncode == 20


def test_repeat_cli_without_executor_cannot_replay_predecessor_bytes(tmp_path):
    """SUPERSEDED (Root-I final closure, APPROACH_A).

    This test previously accepted a "fresh process replay" in which the
    production CLI compared the predecessor manifest against a second read of
    the SAME manifest and returned rc 0 / `equal: true`. That is the V3-002
    single-record self-comparison the owner-approved architecture rejects: a
    persisted file is not an independently produced repeat attempt. The
    production CLI now has no authorized executor, so it fails closed by name
    and appends nothing. The measured software path is exercised through the
    injected synthetic executor below.
    """
    run = _run(tmp_path)
    digest = frozen_input_digest("frozen-index", json.loads((run / "run_manifest.json").read_text()))
    manifest = json.loads((run / "run_manifest.json").read_text())
    manifest["frozen_input_digest"] = digest
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    command = [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
               "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
               "--output-root", str(tmp_path), "--run-id", "run-1", "--mode", "frozen-index",
               "--predecessor-run-id", "run-1", "--frozen-input-digest", digest]
    result = subprocess.run(command, cwd=__file__.split("/tests/")[0], text=True, capture_output=True)
    assert result.returncode == 20, result.stdout
    payload = json.loads(result.stdout)
    assert payload["status"] == "COMPARISON_NOT_PERFORMED"
    assert payload["equal"] is None
    assert payload["evidence_state"] == "NOT_OBSERVED"
    assert payload["reason"] == "REPEAT_EXECUTOR_UNAVAILABLE"
    updated = json.loads((run / "run_manifest.json").read_text())
    assert not updated.get("repeat_comparisons")
    assert not updated.get("attempts")
    assert not updated.get("stage_transitions")


def test_repeat_cli_rejects_unreported_status(tmp_path):
    run = _run(tmp_path, status="SUCCEEDED")
    digest = frozen_input_digest("frozen-index", json.loads((run / "run_manifest.json").read_text()))
    command = [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
               "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
               "--output-root", str(tmp_path), "--run-id", "run-1", "--mode", "frozen-index",
               "--predecessor-run-id", "run-1", "--frozen-input-digest", digest]
    result = subprocess.run(command, cwd=__file__.split("/tests/")[0], text=True, capture_output=True)
    assert result.returncode == 20


def test_repeat_cli_rejects_top_level_identity_tampering(tmp_path):
    run = _run(tmp_path)
    manifest = json.loads((run / "run_manifest.json").read_text())
    manifest["source_revision_ids"] = ["tampered"]
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    command = [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
               "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
               "--output-root", str(tmp_path), "--run-id", "run-1", "--mode", "frozen-index",
               "--predecessor-run-id", "run-1", "--frozen-input-digest", manifest["frozen_input_digest"]]
    result = subprocess.run(command, cwd=__file__.split("/tests/")[0], text=True, capture_output=True)
    assert result.returncode == 20


def test_repeat_cli_full_pipeline_without_executor_also_fails_closed(tmp_path):
    """SUPERSEDED (Root-I final closure, APPROACH_A).

    The previous expectation (rc 0 and a persisted full-pipeline comparison
    derived from the same manifest) encoded single-record self-comparison for
    the second mode too. Both modes now share the one production refusal; the
    honest full-pipeline measured path is pinned through the injected executor.
    """
    run = _run(tmp_path)
    manifest = json.loads((run / "run_manifest.json").read_text())
    digest = manifest["frozen_input_digests"]["full-pipeline"]
    command = [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
               "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
               "--output-root", str(tmp_path), "--run-id", "run-1", "--mode", "full-pipeline",
               "--predecessor-run-id", "run-1", "--frozen-input-digest", digest]
    result = subprocess.run(command, cwd=__file__.split("/tests/")[0], text=True, capture_output=True)
    assert result.returncode == 20, result.stdout
    payload = json.loads(result.stdout)
    assert payload["mode"] == "full-pipeline"
    assert payload["status"] == "COMPARISON_NOT_PERFORMED"
    assert payload["reason"] == "REPEAT_EXECUTOR_UNAVAILABLE"
    updated = json.loads((run / "run_manifest.json").read_text())
    assert not updated.get("repeat_comparisons")
    assert not updated.get("stage_transitions")


def test_repeat_cli_rejects_malformed_comparison_records(tmp_path):
    run = _run(tmp_path, repeat_comparisons=["not-a-record"])
    manifest = json.loads((run / "run_manifest.json").read_text())
    command = [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
               "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
               "--output-root", str(tmp_path), "--run-id", "run-1", "--mode", "frozen-index",
               "--predecessor-run-id", "run-1", "--frozen-input-digest", manifest["frozen_input_digest"]]
    result = subprocess.run(command, cwd=__file__.split("/tests/")[0], text=True, capture_output=True)
    assert result.returncode == 20


def test_repeat_cli_rejects_partial_mode_comparison_map(tmp_path):
    run = _run(tmp_path)
    manifest = json.loads((run / "run_manifest.json").read_text())
    manifest["repeat_comparisons"] = [{"mode": "frozen-index", "equal": True}]
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    digest = manifest["frozen_input_digests"]["full-pipeline"]
    command = [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
               "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
               "--output-root", str(tmp_path), "--run-id", "run-1", "--mode", "full-pipeline",
               "--predecessor-run-id", "run-1", "--frozen-input-digest", digest]
    result = subprocess.run(command, cwd=__file__.split("/tests/")[0], text=True, capture_output=True)
    assert result.returncode == 20


# --- I5b additions: the production repeat path is MEASURED -----------------

def test_repeat_cli_injected_executor_is_idempotent_and_keeps_one_record(tmp_path):
    """SUPERSEDED (Root-I final closure, APPROACH_A) and re-driven through the seam.

    The old test drove the production CLI twice and expected the single-record
    re-measurement to return rc 0. The measured software path is now the
    injected executor route, so the same idempotency property is pinned there:
    the first run appends exactly one sealed measured comparison for the mode;
    the second run returns that sealed comparison WITHOUT invoking the executor
    and WITHOUT appending rows.
    """
    from gate0 import cli

    run = _run(tmp_path)
    digest = json.loads((run / "run_manifest.json").read_text())["frozen_input_digest"]
    argv = ["--run", str(run), "--config", "config/gate0/default.json",
            "--input-root", str(tmp_path), "--output-root", str(tmp_path), "--run-id", "run-1",
            "--mode", "frozen-index", "--predecessor-run-id", "run-1",
            "--frozen-input-digest", digest]
    invocations = []

    def counting_executor(**kwargs):
        invocations.append(kwargs["mode"])
        return synthetic_executor(**kwargs)

    first = cli._repeat(argv, repeat_executor=counting_executor)
    assert first == 0
    updated = json.loads((run / "run_manifest.json").read_text())
    assert len(updated["repeat_comparisons"]) == 1
    assert len(updated["attempts"]) == 1
    assert len(updated["stage_transitions"]) == 2
    assert invocations == ["frozen-index"]

    second = cli._repeat(argv, repeat_executor=counting_executor)
    assert second == 0
    assert invocations == ["frozen-index"], "the sealed repeat was re-executed"
    updated_again = json.loads((run / "run_manifest.json").read_text())
    assert updated_again["repeat_comparisons"] == updated["repeat_comparisons"]
    assert updated_again["attempts"] == updated["attempts"]
    assert updated_again["stage_transitions"] == updated["stage_transitions"]
    record = updated_again["repeat_comparisons"][0]
    # The emitted identity is the re-derived one, not a bare caller echo.
    assert record["observed_input_digest"] == digest
    assert record["expected_input_digest"] == digest
    assert record["equal"] is True
    assert record["evidence_state"] == "MEASURED"
    # R7 DEFECT 1: the predecessor observation identity is an opaque id derived
    # from the predecessor run identity. The earlier pin
    # (`"predecessor:run-1"`) violated `$defs.id` (`^[a-z0-9][a-z0-9_-]{0,127}$`)
    # and was never validated against the row's own registered schema.
    assert record["expected_observation_id"].startswith("predecessor_")
    assert ":" not in record["expected_observation_id"]
    assert record["observed_observation_id"] == record["attempt_id"]
    assert record["expected_observation_id"] != record["observed_observation_id"]
    assert record["expected_projection_digest"] == record["observed_projection_digest"]


def test_repeat_cli_refusal_appends_no_comparison_attempt_or_transition(tmp_path, capsys):
    """A non-EQUAL MEASURED comparison refuses without mutating the record.

    Driven through the injected mutation executor (the measured software path)
    so the original assertion -- `equal` is False, nothing appended -- survives
    the supersession of the production single-record route.
    """
    from gate0 import cli

    run = _run(tmp_path)
    manifest = json.loads((run / "run_manifest.json").read_text())
    rc = cli._repeat(["--run", str(run), "--config", "config/gate0/default.json",
                      "--input-root", str(tmp_path), "--output-root", str(tmp_path),
                      "--run-id", "run-1", "--mode", "frozen-index",
                      "--predecessor-run-id", "run-1",
                      "--frozen-input-digest", manifest["frozen_input_digest"]],
                     repeat_executor=mutation_executor)
    assert rc == 20
    unchanged = json.loads((run / "run_manifest.json").read_text())
    assert not unchanged.get("repeat_comparisons")
    assert not unchanged.get("attempts")
    assert not unchanged.get("stage_transitions")
    payload = json.loads(capsys.readouterr().out)
    assert payload["equal"] is False
    assert payload["status"] == "DIFFERENT"
    assert payload["first_difference"] == "$.ranked_candidates[0].candidate_id"


def test_cli_rejects_unknown_or_out_of_order_stage():
    result = subprocess.run([sys.executable, "-m", "gate0.cli", "bogus"],
                            cwd=__file__.split("/tests/")[0], text=True, capture_output=True)
    assert result.returncode == 40


def test_cli_blocks_nonrepeat_stage_until_durable_predecessor(tmp_path):
    run = tmp_path / "run-1"; run.mkdir()
    (run / "run_manifest.json").write_text(json.dumps({"run_id": "run-1", "stage_transitions": []}), encoding="utf-8")
    result = subprocess.run([sys.executable, "-m", "gate0.cli", "inventory", "--run", str(run),
                             "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
                             "--output-root", str(tmp_path), "--run-id", "run-1"],
                            cwd=__file__.split("/tests/")[0], text=True, capture_output=True)
    assert result.returncode == 20
    assert json.loads(result.stdout)["reason"] == "STAGE_PREDECESSOR"


def _synthetic_marker_config(tmp_path):
    """The SUPERSEDED production affordance: a NON-canonical config.

    It carries the local/synthetic transport marker in the *config* itself
    (``interpreter_version = "synthetic"``), which the frozen Gate-0 config
    schema rejects: ``interpreter_version`` is an enum whose only member is
    ``"3.11.9"``.  The old boundary read this file raw and accepted it as
    sandbox identity authority; V2-002 closes exactly that.
    """
    pathlib = __import__("pathlib")
    root = pathlib.Path(__file__).resolve().parents[3]
    config = json.loads((root / "config/gate0/default.json").read_text(encoding="utf-8"))
    marker_bwrap = tmp_path / "marker-bwrap"
    marker_bwrap.write_text("#!/bin/sh\necho marker-bwrap\n", encoding="utf-8"); marker_bwrap.chmod(0o755)
    marker_interpreter = tmp_path / "marker-python"
    marker_interpreter.write_text("#!/bin/sh\necho marker-python\n", encoding="utf-8"); marker_interpreter.chmod(0o755)
    config["sandbox"] = {**config["sandbox"],
                         "bwrap_path": str(marker_bwrap), "bwrap_version": "synthetic",
                         "bwrap_digest": "0" * 64,
                         "interpreter_path": str(marker_interpreter),
                         "interpreter_version": "synthetic", "interpreter_digest": "0" * 64}
    config_path = tmp_path / "config-hermetic-synthetic.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return config_path, config["sandbox"]


def _synthetic_marker_attestation(sandbox):
    return encode_attestation(SandboxAttestation(
        sandbox["bwrap_path"], sandbox["bwrap_version"], sandbox["bwrap_digest"],
        sandbox["interpreter_path"], sandbox["interpreter_version"], sandbox["interpreter_digest"],
        tuple(sandbox["read_only_mounts"]), tuple(sandbox["writable_mounts"]),
        bool(sandbox["clearenv"]), bool(sandbox["net_unshared"]),
        bool(sandbox["child_network_sentinel"]), sandbox["argv_digest"], sandbox["mount_policy_digest"]))


def test_cli_preflight_refuses_the_synthetic_marker_config_and_persists_nothing(tmp_path):
    """[SUPERSEDED TEST] Production persistence for a synthetic-marker config.

    This test used to be
    ``test_cli_preflight_binds_attestation_and_four_child_sentinels`` and pinned
    ``status = NOT_OBSERVED`` + a persisted ``manifest["sandbox"]`` + four child
    sentinel ledger events for a caller-supplied config whose
    ``interpreter_version`` is the non-canonical ``"synthetic"`` marker.

    That expectation encoded the V2-002 defect: the caller's config became
    sandbox identity authority without passing the canonical Gate-0 config
    contract.  Production now refuses it by name through the canonical loader
    and persists NOTHING -- no sandbox block and no sentinel events.  The honest
    hermetic proof moves to the DIRECT keyword-only helper seam below.
    """
    config_path, sandbox = _synthetic_marker_config(tmp_path)
    run = tmp_path / "run-1"; run.mkdir()
    transition = {"transition_id": "transition-label", "run_id": "run-1", "attempt_id": "attempt-label",
                  "stage": "label", "from_status": "RUNNING", "to_status": "SUCCEEDED"}
    manifest = {"run_id": "run-1", "stage_transitions": [transition], "policy_decision_ids": ["policy_process"]}
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (run / "runtime_and_failure_ledger.json").write_text(
        json.dumps({"schema_version": "gate0.runtime_and_failure_ledger.v1", "events": []}), encoding="utf-8")
    env = {**__import__("os").environ,
           "GATE0_SANDBOX_ATTESTATION_JSON": _synthetic_marker_attestation(sandbox),
           "GATE0_CHILD_NETWORK_SENTINEL": "1"}

    result = subprocess.run([sys.executable, "-m", "gate0.cli", "preflight", "--run", str(run),
                             "--config", str(config_path), "--input-root", str(tmp_path),
                             "--output-root", str(tmp_path), "--run-id", "run-1"],
                            cwd=__file__.split("/tests/")[0], text=True, capture_output=True, env=env)

    assert result.returncode == 20, (result.returncode, result.stdout, result.stderr)
    assert "Traceback" not in result.stderr, result.stderr
    assert json.loads(result.stdout) == {"command": "preflight", "status": "BLOCKED_PREREQUISITE",
                                         "reason": "SANDBOX_CONFIG"}
    bound = json.loads((run / "run_manifest.json").read_text())
    ledger = json.loads((run / "runtime_and_failure_ledger.json").read_text())
    assert "sandbox" not in bound
    assert ledger["events"] == []


def test_direct_hermetic_probe_seam_proves_hermetic_behaviour_without_weakening_production(tmp_path):
    """The sanctioned replacement for the superseded production affordance.

    ``hermetic_binary_probe`` is a keyword-only, default-``None`` injection seam
    on ``gate0.launcher_attestation.attestation_identity_refusal``.  A DIRECT
    helper call with a test-owned witness lets a hermetic fixture prove the
    software path while ``gate0.cli`` never passes the seam, so production
    acceptance is unchanged.
    """
    import inspect

    from gate0 import cli
    from gate0.launcher_attestation import attestation_identity_refusal

    pathlib = __import__("pathlib")
    root = pathlib.Path(__file__).resolve().parents[3]
    sandbox = {**json.loads((root / "config/gate0/default.json").read_text(encoding="utf-8"))["sandbox"],
               "bwrap_path": str(tmp_path / "hermetic-bwrap-not-on-disk"),
               "bwrap_version": "1.0.0", "bwrap_digest": "b" * 64,
               "interpreter_path": str(tmp_path / "hermetic-python-not-on-disk"),
               "interpreter_version": "3.11.9", "interpreter_digest": "c" * 64}
    attestation = SandboxAttestation(
        sandbox["bwrap_path"], sandbox["bwrap_version"], sandbox["bwrap_digest"],
        sandbox["interpreter_path"], sandbox["interpreter_version"], sandbox["interpreter_digest"],
        tuple(sandbox["read_only_mounts"]), tuple(sandbox["writable_mounts"]),
        bool(sandbox["clearenv"]), bool(sandbox["net_unshared"]),
        bool(sandbox["child_network_sentinel"]), sandbox["argv_digest"], sandbox["mount_policy_digest"])
    witness = {sandbox["bwrap_path"]: (sandbox["bwrap_version"], sandbox["bwrap_digest"]),
               sandbox["interpreter_path"]: (sandbox["interpreter_version"], sandbox["interpreter_digest"])}

    # PRODUCTION (no seam): the configured binaries are absent on this host.
    assert attestation_identity_refusal(attestation, sandbox) == "SANDBOX_BINARY_IDENTITY"
    # HERMETIC (explicit seam): the software path binds and is accepted.
    assert attestation_identity_refusal(
        attestation, sandbox, hermetic_binary_probe=lambda path: witness[str(path)]) is None
    # LEASE: production never names or passes the seam.
    seam = inspect.signature(attestation_identity_refusal).parameters["hermetic_binary_probe"]
    assert seam.kind is inspect.Parameter.KEYWORD_ONLY and seam.default is None
    assert "hermetic_binary_probe" not in inspect.getsource(cli)


# ======================================================================
# FINAL CLOSURE — Task 1 Step 3: production has no repeat executor
#
# At this Root-I software stage the ordinary production CLI is not authorized
# to run real model/archive work, so no authorized real repeat executor exists.
# The production path must therefore fail closed with a named refusal and must
# NOT append a successful comparison, attempt or transition. A predecessor's
# own bytes may never be replayed into a fabricated success.
# ======================================================================


def test_production_repeat_without_executor_fails_closed_with_named_refusal(tmp_path):
    run = _run(tmp_path)
    digest = frozen_input_digest("frozen-index", json.loads((run / "run_manifest.json").read_text()))
    manifest = json.loads((run / "run_manifest.json").read_text())
    manifest["frozen_input_digest"] = digest
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    before = json.loads((run / "run_manifest.json").read_text())

    command = [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
               "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
               "--output-root", str(tmp_path), "--run-id", "run-1", "--mode", "frozen-index",
               "--predecessor-run-id", "run-1", "--frozen-input-digest", digest]
    result = subprocess.run(command, cwd=__file__.split("/tests/")[0], text=True,
                            capture_output=True)

    assert result.returncode == 20, result.stderr + result.stdout
    payload = json.loads(result.stdout)
    assert payload["command"] == "repeat"
    assert payload["status"] == "COMPARISON_NOT_PERFORMED"
    assert payload["equal"] is None
    assert payload["evidence_state"] == "NOT_OBSERVED"
    assert payload["reason"] == "REPEAT_EXECUTOR_UNAVAILABLE"

    after = json.loads((run / "run_manifest.json").read_text())
    assert after.get("repeat_comparisons", []) == before.get("repeat_comparisons", []) == []
    assert after.get("attempts", []) == before.get("attempts", []) == []
    assert after.get("stage_transitions", []) == before.get("stage_transitions", []) == []


def test_repeat_executor_seam_is_keyword_only_default_none_and_absent_from_main(tmp_path):
    """No CLI flag, config key or environment variable may activate the seam."""
    import inspect

    from gate0 import cli

    signature = inspect.signature(cli._repeat)
    assert "repeat_executor" in signature.parameters
    parameter = signature.parameters["repeat_executor"]
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
    assert parameter.default is None
    assert "repeat_executor" not in inspect.getsource(cli.main)

    # No CLI argument string can name the seam.
    option_strings = {option for action in cli._repeat_parser()._actions
                      for option in action.option_strings}
    assert option_strings == {"--run", "--config", "--input-root", "--output-root",
                              "--run-id", "--mode", "--predecessor-run-id",
                              "--frozen-input-digest"}
    assert not any("executor" in option or "callable" in option for option in option_strings)

    # No config key can name a callable, and the shipped config names none.
    root = __import__("pathlib").Path(__file__).resolve().parents[3]
    config_text = (root / "config/gate0/default.json").read_text(encoding="utf-8")
    assert "repeat_executor" not in config_text
    config = json.loads(config_text)
    def keys(value):
        if isinstance(value, dict):
            for key, item in value.items():
                yield key
                yield from keys(item)
        elif isinstance(value, list):
            for item in value:
                yield from keys(item)
    assert not [key for key in keys(config)
                if any(token in key.lower() for token in
                       ("executor", "callable", "entrypoint", "entry_point", "hook"))]

    # No environment variable can supply the seam: the repeat body never reads
    # the environment, and an attacker-named dotted path is inert.
    repeat_source = inspect.getsource(cli._repeat)
    assert "os.environ" not in repeat_source
    assert "getenv" not in repeat_source
    run = _run(tmp_path)
    digest = json.loads((run / "run_manifest.json").read_text())["frozen_input_digest"]
    result = subprocess.run(
        [sys.executable, "-m", "gate0.cli", "repeat", "--run", str(run),
         "--config", "config/gate0/default.json", "--input-root", str(tmp_path),
         "--output-root", str(tmp_path), "--run-id", "run-1", "--mode", "frozen-index",
         "--predecessor-run-id", "run-1", "--frozen-input-digest", digest],
        cwd=__file__.split("/tests/")[0], text=True, capture_output=True,
        env={**__import__("os").environ,
             "GATE0_REPEAT_EXECUTOR": "gate0.cli:repeat_executor",
             "REPEAT_EXECUTOR": "tests.gate0.integration.test_cli_repeatability:synthetic_executor"})
    assert result.returncode == 20, result.stdout
    assert json.loads(result.stdout)["reason"] == "REPEAT_EXECUTOR_UNAVAILABLE"


# ======================================================================
# FINAL CLOSURE — Task 3 Step 7/8: the injected synthetic executor is the
# measured software path; the production CLI cannot activate it.
# ======================================================================


def _executor_argv(tmp_path, run, digest, *, mode="frozen-index"):
    return ["--run", str(run), "--config", "config/gate0/default.json",
            "--input-root", str(tmp_path), "--output-root", str(tmp_path),
            "--run-id", "run-1", "--mode", mode, "--predecessor-run-id", "run-1",
            "--frozen-input-digest", digest]


def test_repeat_cli_honest_independent_executor_measures_equal(tmp_path, capsys):
    """An independently produced observation with the same identity is EQUAL."""
    from gate0 import cli

    run = _run(tmp_path)
    digest = json.loads((run / "run_manifest.json").read_text())["frozen_input_digest"]

    rc = cli._repeat(_executor_argv(tmp_path, run, digest), repeat_executor=synthetic_executor)

    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "EQUAL"
    assert payload["equal"] is True
    assert payload["evidence_state"] == "MEASURED"
    assert payload["first_difference"] is None
    record = json.loads((run / "run_manifest.json").read_text())["repeat_comparisons"][0]
    assert record["expected_input_digest"] == digest
    assert record["observed_input_digest"] == digest
    # R7 DEFECT 1: opaque, colon-free predecessor identity.
    assert record["expected_observation_id"].startswith("predecessor_")
    assert ":" not in record["expected_observation_id"]
    assert record["observed_observation_id"] == record["attempt_id"]
    assert record["expected_projection_digest"] == record["observed_projection_digest"]
    assert len(record["expected_projection_digest"]) == 64


def test_repeat_cli_honest_executor_measures_equal_for_full_pipeline(tmp_path, capsys):
    """Both modes are separate attempts through the same sealed boundary."""
    from gate0 import cli

    run = _run(tmp_path)
    digest = json.loads((run / "run_manifest.json").read_text())["frozen_input_digests"]["full-pipeline"]

    rc = cli._repeat(_executor_argv(tmp_path, run, digest, mode="full-pipeline"),
                     repeat_executor=synthetic_executor)

    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "full-pipeline"
    assert payload["equal"] is True
    updated = json.loads((run / "run_manifest.json").read_text())
    assert updated["repeat_comparisons"][-1]["mode"] == "full-pipeline"
    assert len(updated["stage_transitions"]) == 2


def test_repeat_cli_executor_exception_is_a_named_fail_closed_refusal(tmp_path, capsys):
    """An executor failure is a named refusal, never a traceback."""
    from gate0 import cli

    run = _run(tmp_path)
    digest = json.loads((run / "run_manifest.json").read_text())["frozen_input_digest"]

    def broken_executor(**kwargs):
        raise RuntimeError("boom")

    rc = cli._repeat(_executor_argv(tmp_path, run, digest), repeat_executor=broken_executor)

    assert rc == 20
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "COMPARISON_NOT_PERFORMED"
    assert payload["equal"] is None
    assert payload["evidence_state"] == "NOT_OBSERVED"
    assert payload["reason"] == "REPEAT_EXECUTOR_FAILED"
    updated = json.loads((run / "run_manifest.json").read_text())
    assert not updated.get("repeat_comparisons")
    assert not updated.get("attempts")
    assert not updated.get("stage_transitions")


def test_repeat_cli_executor_self_declared_verdict_is_not_authority(tmp_path, capsys):
    """An executor cannot vote `equal: true`; its record is only an observation."""
    from gate0 import cli

    run = _run(tmp_path)
    digest = json.loads((run / "run_manifest.json").read_text())["frozen_input_digest"]

    def voting_executor(**kwargs):
        produced = mutation_executor(**kwargs)
        produced["equal"] = True
        produced["status"] = "EQUAL"
        produced["evidence_state"] = "MEASURED"
        return produced

    rc = cli._repeat(_executor_argv(tmp_path, run, digest), repeat_executor=voting_executor)

    assert rc == 20
    payload = json.loads(capsys.readouterr().out)
    assert payload["equal"] is False
    assert payload["status"] == "DIFFERENT"
    assert payload["first_difference"] == "$.ranked_candidates[0].candidate_id"
    assert not json.loads((run / "run_manifest.json").read_text()).get("repeat_comparisons")


def test_repeat_cli_idempotency_does_not_trust_a_stale_sealed_record(tmp_path, capsys):
    """A stored `equal: true` row whose references are stale is re-measured.

    The first sealed run is edited so its referenced projection digest no longer
    describes the predecessor baseline. A stored equality literal is not
    authority, so the executor runs again instead of the row being returned.
    """
    from gate0 import cli

    run = _run(tmp_path)
    manifest = json.loads((run / "run_manifest.json").read_text())
    digest = manifest["frozen_input_digest"]
    argv = _executor_argv(tmp_path, run, digest)

    assert cli._repeat(argv, repeat_executor=synthetic_executor) == 0
    capsys.readouterr()

    sealed = json.loads((run / "run_manifest.json").read_text())
    sealed["repeat_comparisons"][0]["expected_projection_digest"] = "0" * 64
    (run / "run_manifest.json").write_text(json.dumps(sealed), encoding="utf-8")

    invocations = []

    def counting_executor(**kwargs):
        invocations.append(kwargs["mode"])
        return synthetic_executor(**kwargs)

    rc = cli._repeat(argv, repeat_executor=counting_executor)

    assert rc == 0
    assert invocations == ["frozen-index"], "a stale sealed row was trusted"
    repaired = json.loads((run / "run_manifest.json").read_text())["repeat_comparisons"][0]
    assert repaired["expected_projection_digest"] != "0" * 64
    assert repaired["expected_projection_digest"] == repaired["observed_projection_digest"]


def test_repeat_cli_idempotency_does_not_trust_a_missing_attempt_row(tmp_path, capsys):
    """A sealed row with no surviving referenced attempt is not authority."""
    from gate0 import cli

    run = _run(tmp_path)
    digest = json.loads((run / "run_manifest.json").read_text())["frozen_input_digest"]
    argv = _executor_argv(tmp_path, run, digest)

    assert cli._repeat(argv, repeat_executor=synthetic_executor) == 0
    capsys.readouterr()

    sealed = json.loads((run / "run_manifest.json").read_text())
    sealed["attempts"] = []
    sealed["stage_transitions"] = []
    (run / "run_manifest.json").write_text(json.dumps(sealed), encoding="utf-8")

    invocations = []

    def counting_executor(**kwargs):
        invocations.append(kwargs["mode"])
        return synthetic_executor(**kwargs)

    rc = cli._repeat(argv, repeat_executor=counting_executor)

    assert rc == 0
    assert invocations == ["frozen-index"], "a sealed row without its attempt was trusted"


def test_repeat_cli_idempotency_does_not_trust_a_row_without_the_persisted_observation(tmp_path, capsys):
    """R7 DEFECT 2: the sealed row is checked against the ATTEMPT's observation.

    A genuine first run persists the repeat-attempt observation identity. Editing
    only that persisted identity (leaving the row's own projection digests equal
    to the predecessor's recomputable baseline) makes the row non-authoritative:
    it is re-measured instead of returned.
    """
    from gate0 import cli

    run = _run(tmp_path)
    digest = json.loads((run / "run_manifest.json").read_text())["frozen_input_digest"]
    argv = _executor_argv(tmp_path, run, digest)

    assert cli._repeat(argv, repeat_executor=synthetic_executor) == 0
    capsys.readouterr()

    sealed = json.loads((run / "run_manifest.json").read_text())
    assert sealed["repeat_comparisons"], "the first measured run persisted no comparison"
    attempt = sealed["attempts"][0]
    # Strip ONLY the persisted attempt-side observation identity.
    attempt["output_artifact_refs"] = []
    (run / "run_manifest.json").write_text(json.dumps(sealed), encoding="utf-8")

    invocations = []

    def counting_executor(**kwargs):
        invocations.append(kwargs["mode"])
        return synthetic_executor(**kwargs)

    rc = cli._repeat(argv, repeat_executor=counting_executor)

    assert rc == 0
    assert invocations == ["frozen-index"], "a row without a persisted observation was trusted"
    repaired = json.loads((run / "run_manifest.json").read_text())
    assert repaired["repeat_comparisons"][0]["observed_projection_digest"] == \
        repaired["attempts"][0]["output_artifact_refs"][0]["payload_digest"]


# --- R9 DEFECT 2 / V-REPEAT-002: MEASURED EQUAL must be internally coherent ---

def test_sealed_row_with_contradictory_measured_echo_is_not_trusted(tmp_path, capsys):
    """A MEASURED EQUAL row whose own echoed evidence contradicts it is not sealed.

    The CLI previously returned rc 0 / `status: EQUAL` / `evidence_state:
    MEASURED` for a persisted row whose `observed_input_digest` disagreed with
    the expected digest and which carried a `first_difference` locus -- an EQUAL
    that named a difference. Idempotency must re-measure (or fail closed)
    instead of echoing the contradiction.
    """
    from gate0 import cli

    run = _run(tmp_path)
    digest = json.loads((run / "run_manifest.json").read_text())["frozen_input_digest"]
    argv = _executor_argv(tmp_path, run, digest)

    assert cli._repeat(argv, repeat_executor=synthetic_executor) == 0
    capsys.readouterr()

    tampered = json.loads((run / "run_manifest.json").read_text())
    row = tampered["repeat_comparisons"][0]
    row["observed_input_digest"] = "0" * 64
    row["first_difference"] = "$.ranked_candidates[0].score"
    (run / "run_manifest.json").write_text(json.dumps(tampered), encoding="utf-8")

    invocations = []

    def raising_executor(**kwargs):
        invocations.append(kwargs["mode"])
        raise RuntimeError("no honest executor available")

    rc = cli._repeat(argv, repeat_executor=raising_executor)
    payload = json.loads(capsys.readouterr().out)

    assert rc == 20
    assert invocations == ["frozen-index"], "a contradictory sealed row was trusted"
    assert payload["status"] == "COMPARISON_NOT_PERFORMED"
    assert payload["reason"] == "REPEAT_EXECUTOR_FAILED"
    assert payload["equal"] is None
    assert payload["evidence_state"] == "NOT_OBSERVED"
    assert payload.get("observed_input_digest") is None
    assert payload.get("first_difference") is None


def test_write_side_guard_refuses_a_non_conformant_predecessor_revision_id(tmp_path, capsys):
    """R9 / V-REPEAT-004: refuse BEFORE persisting a schema-violating row.

    A predecessor whose declared ``source_revision_ids`` are not ``$defs.id``
    opaque ids used to yield rc 0 and a persisted ``$defs.repeat``-violating row
    (the cited write-side guard checked only "list of strings"). The guard now
    validates every element, so the producer refuses by name and appends nothing.
    """
    from gate0 import cli

    # A *self-consistent* predecessor whose declared revision ids are simply not
    # `$defs.id` opaque ids, so the earlier provenance checks all pass and only
    # the write-side row guard can refuse it.
    run = tmp_path / "run-1"
    run.mkdir()
    manifest = {
        "run_id": "run-1", "status": "REPORTED",
        "source_revision_ids": ["rev:1", "REV-2"],
        "sample_manifest_digest": "b" * 64,
        "representation_digests": ["c" * 64],
        "ranking_digest": "d" * 64, "metrics_digest": "e" * 64, "config_digest": "f" * 64,
        "ranked_candidates": [{"candidate_id": "cand-1", "score": 1.0}],
        "runtime": {"python_version": "3.11.9", "timing_ms": 1},
    }
    manifest["frozen_input"] = {key: manifest[key] for key in (
        "source_revision_ids", "sample_manifest_digest", "representation_digests",
        "ranking_digest", "metrics_digest", "config_digest")}
    manifest["frozen_input_digests"] = {
        mode: frozen_input_digest(mode, manifest) for mode in ("frozen-index", "full-pipeline")}
    manifest["frozen_input_digest"] = manifest["frozen_input_digests"]["frozen-index"]
    (run / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    argv = _executor_argv(tmp_path, run, manifest["frozen_input_digest"])

    rc = cli._repeat(argv, repeat_executor=synthetic_executor)
    payload = json.loads(capsys.readouterr().out)

    assert rc == 20
    assert payload["status"] == "COMPARISON_NOT_PERFORMED"
    assert payload["equal"] is None
    assert payload["reason"] == "REPEAT_COMPARISON_SOURCE_REVISIONS_INVALID"
    unchanged = json.loads((run / "run_manifest.json").read_text())
    assert not unchanged.get("repeat_comparisons")
    assert not unchanged.get("attempts")
    assert not unchanged.get("stage_transitions")
