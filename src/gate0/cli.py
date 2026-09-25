"""Minimal Gate-0 command boundary, including read-only repeat."""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

from gate0.identity import opaque_id
from gate0.failure import AttemptRecord
from gate0.stages.lifecycle import advance_stage
from gate0.stages.report import (
    COMPARISON_NOT_PERFORMED,
    DIFFERENT,
    EQUAL,
    ReplayComparisonOutcome,
    measure_repeat_comparison,
)
from gate0.run_state import stage_order_decision


def _load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise ValueError("MALFORMED_MANIFEST")
    if not isinstance(value, dict):
        raise ValueError("MALFORMED_MANIFEST")
    return value


def _atomic_publish(manifest_path: Path, ledger_path: Path, manifest: dict, ledger: dict) -> None:
    """Publish the two boundary artifacts together, restoring the first on failure."""
    original_manifest = manifest_path.read_bytes()
    original_ledger = ledger_path.read_bytes()
    temp_manifest = temp_ledger = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=manifest_path.parent,
                                        prefix=".manifest-", suffix=".tmp", delete=False) as h:
            temp_manifest = Path(h.name); h.write(json.dumps(manifest, sort_keys=True, indent=2) + "\n"); h.flush(); os.fsync(h.fileno())
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=ledger_path.parent,
                                        prefix=".ledger-", suffix=".tmp", delete=False) as h:
            temp_ledger = Path(h.name); h.write(json.dumps(ledger, sort_keys=True, indent=2) + "\n"); h.flush(); os.fsync(h.fileno())
        os.replace(temp_manifest, manifest_path); temp_manifest = None
        os.replace(temp_ledger, ledger_path); temp_ledger = None
    except OSError:
        if temp_manifest: temp_manifest.unlink(missing_ok=True)
        if temp_ledger: temp_ledger.unlink(missing_ok=True)
        try:
            manifest_path.write_bytes(original_manifest)
        except OSError:
            pass
        raise


SYNTHETIC_BINARY_VERSION_MARKER = "synthetic"
NOT_OBSERVED_BINARY_VERSION_MARKER = "NOT_OBSERVED"
BINARY_IDENTITY_REFUSAL = "SANDBOX_BINARY_IDENTITY"
BINARY_IDENTITY_NOT_OBSERVED_REFUSAL = "SANDBOX_BINARY_IDENTITY_NOT_OBSERVED"
BINARY_IDENTITY_MIXED_REFUSAL = "SANDBOX_BINARY_IDENTITY_MIXED"


def _binary_identity_refusal(attestation, sandbox_config: dict) -> str | None:
    """Bind each declared binary to config, then re-observe the real ones.

    The local/synthetic transport marker is scoped PER BINARY: the one binary
    that carries it keeps the pre-existing shape-only binding, while the other
    binary must still bind to ``config.sandbox`` and, when it declares a real
    observation, be re-observed on this host. Path/version/digest mismatches, a
    mixed synthetic/real claim, and a never-observed declaration are named,
    fail-closed refusals instead of silent acceptance.
    """
    from gate0.launcher_attestation import attestation_identity_refusal
    try:
        return attestation_identity_refusal(attestation, sandbox_config)
    except (AttributeError, KeyError, TypeError, ValueError):
        return BINARY_IDENTITY_REFUSAL


def _preflight_binding(run: Path, config_path: Path, run_id: str) -> tuple[int, dict[str, object]]:
    """Validate child attestation and persist its deny-boundary evidence."""
    from gate0.launcher_attestation import decode_attestation, sentinel_ledger_events
    try:
        manifest_path, ledger_path = run / "run_manifest.json", run / "runtime_and_failure_ledger.json"
        manifest = _load_json(manifest_path)
        ledger = _load_json(ledger_path)
        config = _load_json(config_path)
        sandbox_config = config["sandbox"]
        # The sandbox block is consumed as a mapping; a config whose `sandbox` is
        # a string/list is refused by name at the boundary instead of raising an
        # uncaught `AttributeError` out of the `.get` calls below.  This is a
        # shape refusal: nothing is persisted and no attestation is accepted.
        if not isinstance(sandbox_config, dict):
            raise ValueError("SANDBOX_ATTESTATION")
        attestation_json = os.environ.get("GATE0_SANDBOX_ATTESTATION_JSON")
        if not attestation_json or os.environ.get("GATE0_CHILD_NETWORK_SENTINEL") != "1":
            raise ValueError("SANDBOX_ATTESTATION")
        attestation = decode_attestation(attestation_json)
        observed = attestation.to_dict()
        # Host binary identity is observed at the boundary and may be NOT_OBSERVED;
        # policy shape and digests remain config-bound.
        for key in ("read_only_mounts", "writable_mounts", "clearenv", "net_unshared",
                    "child_network_sentinel", "argv_digest", "mount_policy_digest"):
            if observed.get(key) != sandbox_config.get(key):
                raise ValueError("SANDBOX_ATTESTATION")
        # A self-declared sandbox is not an observation: each declared binary
        # identity must bind to config.sandbox and a real declaration must be
        # re-observed on this host before the attestation is persisted. This
        # refusal returns before any manifest/ledger mutation.
        refusal = _binary_identity_refusal(attestation, sandbox_config)
        if refusal is not None:
            return 20, {"command": "preflight", "status": "BLOCKED_PREREQUISITE", "reason": refusal}
        policy_ids = manifest.get("policy_decision_ids")
        policy_id = policy_ids[-1] if isinstance(policy_ids, list) and policy_ids else "policy_unknown"
        attempt_id = "attempt_preflight"
        events = []
        for event in sentinel_ledger_events(run_id=run_id, attempt_id=attempt_id,
                 policy_decision_id=policy_id, egress_manifest_digest=config["policy"]["egress_manifest_digest"],
                 now="1970-01-01T00:00:00Z"):
            row = event.copy()
            row.update({"event_type": "EGRESS_BLOCKED", "affected_refs": [],
                        "reason": "child network denied", "occurred_at": "1970-01-01T00:00:00Z"})
            events.append(row)
        current = ledger.get("events")
        if not isinstance(current, list):
            raise ValueError("EGRESS_SENTINEL")
        ledger["events"] = [*current, *events]
        manifest["sandbox"] = observed
        _atomic_publish(manifest_path, ledger_path, manifest, ledger)
        return 20, {"command": "preflight", "status": "NOT_OBSERVED", "evidence_state": "NOT_OBSERVED"}
    except (KeyError, TypeError, ValueError, OSError, json.JSONDecodeError):
        return 20, {"command": "preflight", "status": "BLOCKED_PREREQUISITE", "reason": "SANDBOX_ATTESTATION"}


def _repeat_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--run", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--input-root", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--mode", choices=("frozen-index", "full-pipeline"), required=True)
    parser.add_argument("--predecessor-run-id", required=True)
    parser.add_argument("--frozen-input-digest", required=True)
    return parser


def _stage_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(add_help=False)
    for name in ("run", "config", "input-root", "output-root", "run-id"):
        parser.add_argument(f"--{name}", required=True)
    return parser


COMPARISON_RECORD_FIELDS = {"comparison_id", "attempt_id", "mode", "expected_input_digest",
                            "observed_input_digest", "equal", "evidence_state",
                            "source_revision_ids", "metrics_digest", "created_at",
                            "first_difference"}


def _persisted_replay_record(manifest_path: Path) -> dict | None:
    """The persisted replay record: a FRESH read of the bytes on disk.

    The repeat path re-observes the persisted record rather than trusting an
    in-memory or previously written ``equal: true`` assertion; a record that is
    no longer a readable mapping is simply absent.
    """
    try:
        persisted = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return persisted if isinstance(persisted, dict) else None


def _outcome_payload(mode: str, run_id: str, outcome: ReplayComparisonOutcome) -> dict[str, object]:
    """Project a MEASURED outcome onto the CLI's machine-readable vocabulary."""
    evidence = outcome.evidence
    return {
        "command": "repeat",
        "mode": mode,
        "run_id": run_id,
        "status": outcome.state,
        "equal": outcome.equal,
        "evidence_state": outcome.evidence_state,
        "expected_input_digest": None if evidence is None else evidence.expected_input_digest,
        "observed_input_digest": None if evidence is None else evidence.observed_input_digest,
        "first_difference": outcome.first_difference,
        "reason": outcome.reason,
    }


def _repeat(argv: list[str]) -> int:
    # argparse accepts repeated options; the exact contract permits each once.
    names = {"--mode", "--predecessor-run-id", "--frozen-input-digest", "--run", "--config", "--input-root", "--output-root", "--run-id"}
    if any(argv.count(name) != 1 for name in names):
        return 40
    try:
        args = _repeat_parser().parse_args(argv)
    except SystemExit:
        return 40
    digest = args.frozen_input_digest
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        return 20
    run = Path(args.run).resolve()
    output_root = Path(args.output_root).resolve()
    if args.predecessor_run_id != args.run_id or run != output_root / args.run_id:
        return 20
    manifest_path = run / "run_manifest.json"
    # `_load_json` enforces a JSON *object*: valid JSON that is not an object
    # (`[]`, `"text"`, `5`) is the same named MALFORMED_MANIFEST refusal as
    # invalid JSON, never an uncaught `AttributeError` from `.get` below.
    try:
        manifest = _load_json(manifest_path)
    except ValueError:
        return 20
    if manifest.get("run_id") != args.predecessor_run_id or manifest.get("status") != "REPORTED":
        return 20
    # The persisted record must be internally consistent BEFORE it is measured:
    # its declared top-level identity fields must agree with the persisted
    # `frozen_input` provenance sub-record. A rewritten `frozen_input` alone
    # (the attacker recomputes the digest claims to match their tampered bytes,
    # but the declared identity still names the original artifacts) is a
    # self-inconsistent record and is refused here. Consistency is still
    # MEASURED below: this check establishes that the record is well-formed, not
    # that it is repeatable.
    #
    # The refusal is EMITTED, not silent.  The sealed closure decides the
    # projection -- a mapping whose declared identity disagrees with the
    # persisted `frozen_input` measures DIFFERENT with the differing key, and
    # provenance that is absent or not a mapping is the named
    # COMPARISON_NOT_PERFORMED -- so the machine-readable evidence is not
    # discarded and the exit code stays the non-EQUAL 20 of every other refusal.
    frozen = manifest.get("frozen_input")
    consistent = isinstance(frozen, dict) and all(
        manifest.get(key) == frozen.get(key) for key in
        ("source_revision_ids", "sample_manifest_digest", "representation_digests",
         "ranking_digest", "metrics_digest", "config_digest")
    )
    if not consistent:
        expected_record = dict(manifest)
        expected_record["frozen_input_digest"] = digest
        if frozen is None:
            # No persisted provenance at all (absent or null): hand the closure an
            # absent record so it refuses by name instead of re-deriving a
            # top-level-only identity that could measure EQUAL.
            expected_record = None
        refusal = measure_repeat_comparison(mode=args.mode, expected_record=expected_record,
                                            observed_record=_persisted_replay_record(manifest_path),
                                            claimed_input_digest=digest)
        if refusal.state == EQUAL:  # unreachable: the guard above refuses every EQUAL shape
            refusal = measure_repeat_comparison(mode=args.mode, expected_record=None,
                                                observed_record=None, claimed_input_digest=digest)
        print(json.dumps(_outcome_payload(args.mode, args.run_id, refusal), sort_keys=True))
        return 20
    comparisons = manifest.get("repeat_comparisons", [])
    if not isinstance(comparisons, list):
        return 20
    for comparison in comparisons:
        if not isinstance(comparison, dict) or set(comparison) != COMPARISON_RECORD_FIELDS:
            return 20
    # No digest comparison happens here: the caller's --frozen-input-digest is a
    # CLAIM, and whether it agrees with the persisted bytes (or with the
    # record's own persisted `frozen_input_digests` claim) is DECIDED by the
    # measurement boundary below, which re-derives both identities from the
    # persisted frozen_input bytes. Deciding it here would suppress the measured
    # evidence for a refused comparison.
    #
    # MEASURED boundary: the outcome is produced only by the sealed closure.
    # The persisted record is re-read from disk so its evidence is a fresh
    # observation of the bytes, not a stored assertion. There is deliberately no
    # "stored record already says equal" short-circuit: a persisted
    # `equal: true` is an assertion, not a measurement, so every invocation
    # re-measures.
    expected_record = dict(manifest)
    expected_record["frozen_input_digest"] = digest
    observed_record = _persisted_replay_record(manifest_path)
    outcome = measure_repeat_comparison(mode=args.mode, expected_record=expected_record,
                                        observed_record=observed_record,
                                        claimed_input_digest=digest)
    payload = _outcome_payload(args.mode, args.run_id, outcome)
    if outcome.state != EQUAL:
        # A comparison that was not MEASURED EQUAL appends no comparison, no
        # attempt and no stage transition; the evidence (including
        # COMPARISON_NOT_PERFORMED / DIFFERENT) is still emitted.
        print(json.dumps(payload, sort_keys=True))
        return 20
    evidence = outcome.evidence
    comparison = {
        "comparison_id": opaque_id("comparison", {"run_id": args.run_id, "mode": args.mode, "digest": digest}),
        "attempt_id": opaque_id("attempt", {"run_id": args.run_id, "stage": "repeat", "digest": digest}),
        "mode": args.mode,
        "expected_input_digest": evidence.expected_input_digest,
        "observed_input_digest": evidence.observed_input_digest,
        "equal": outcome.equal, "evidence_state": outcome.evidence_state,
        "source_revision_ids": manifest.get("source_revision_ids", []),
        "metrics_digest": manifest.get("metrics_digest", "0" * 64),
        "created_at": "1970-01-01T00:00:00Z", "first_difference": outcome.first_difference,
    }
    if set(comparison) != COMPARISON_RECORD_FIELDS:
        return 20
    config_digest = manifest.get("config_digest")
    target_set_digest = manifest.get("sample_manifest_digest")
    tool_environment_digest = manifest.get("runtime", {}).get("tool_environment_digest", "0" * 64)
    if not all(isinstance(value, str) and len(value) == 64 for value in (config_digest, target_set_digest, tool_environment_digest)):
        return 20
    attempt = AttemptRecord.create(args.run_id, "repeat", digest, config_digest, tool_environment_digest,
                                   target_set_digest, attempt_id=comparison["attempt_id"], stage_status="SUCCEEDED", exit_code=0)
    try:
        running = advance_stage(args.run_id, attempt.attempt_id, "repeat", "PLANNED", "RUNNING", digest, config_digest)
        terminal = advance_stage(args.run_id, attempt.attempt_id, "repeat", "RUNNING", "SUCCEEDED", digest, config_digest)
    except ValueError:
        return 20
    # One measured record per mode: a re-measured mode replaces its stale
    # record (and its deterministically identified attempt/transitions) instead
    # of accumulating duplicates.
    existing_comparisons = [row for row in comparisons if row.get("mode") != args.mode]
    known_attempts = {row.get("attempt_id") for row in manifest.get("attempts", [])
                      if isinstance(row, dict)}
    known_transitions = {row.get("transition_id") for row in manifest.get("stage_transitions", [])
                         if isinstance(row, dict)}
    manifest["attempts"] = [*manifest.get("attempts", [])] if attempt.attempt_id in known_attempts \
        else [*manifest.get("attempts", []), attempt.to_dict()]
    manifest["stage_transitions"] = [*manifest.get("stage_transitions", []),
                                     *[row.to_dict() for row in (running, terminal)
                                       if row.transition_id not in known_transitions]]
    manifest["repeat_comparisons"] = [*existing_comparisons, comparison]
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=run, prefix=".repeat-", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, manifest_path)
    except OSError:
        if "temporary" in locals():
            temporary.unlink(missing_ok=True)
        return 40
    print(json.dumps(payload, sort_keys=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    values = list(sys.argv[1:] if argv is None else argv)
    legal = ("prepare", "inventory", "split", "label", "preflight", "extract", "embed", "rank", "evaluate", "report", "repeat")
    if not values or values[0] not in legal:
        return 40
    if values[0] != "repeat":
        if any(flag in values[1:] for flag in ("--stage", "--repeat", "--mode")):
            return 40
        try:
            args = _stage_parser().parse_args(values[1:])
        except SystemExit:
            return 40
        run = Path(args.run).resolve()
        output_root = Path(args.output_root).resolve()
        if run != output_root / args.run_id:
            return 20
        manifest = None
        if values[0] != "prepare":
            try:
                manifest = _load_json(run / "run_manifest.json")
            except ValueError:
                return 20
        try:
            decision = stage_order_decision(values[0], manifest)
        except ValueError:
            return 40
        if not decision.allowed:
            print(json.dumps({"command": values[0], "status": "BLOCKED_PREREQUISITE",
                              "reason": decision.reason, "predecessor": decision.predecessor}, sort_keys=True))
            return 20
        if values[0] == "preflight":
            code, projection = _preflight_binding(run, Path(args.config), args.run_id)
            print(json.dumps(projection, sort_keys=True))
            return code
        print(json.dumps({"command": values[0], "status": "NOT_OBSERVED", "evidence_state": "NOT_OBSERVED"}, sort_keys=True))
        return 20
    return _repeat(values[1:])


if __name__ == "__main__":
    raise SystemExit(main())
