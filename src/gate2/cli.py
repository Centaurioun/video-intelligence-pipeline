"""Gate-2 command boundary: seal, run, decide, evidence, maturity."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from gate2.decision import DeficitClass, Disposition, decide
from gate2.evidence import collect_evidence
from gate2.measure import Measurement
from gate2.maturity import MaturityError, evaluate_maturity
from gate2.runner import BINDINGS, run_synthetic_protocol
from gate2.verify import EVIDENCE_KEYS, EvidenceBundle, evaluate_bundle
from gate2.workload import WorkloadSpec

REPO_ROOT = Path(__file__).resolve().parents[2]


def _sealed():
    from gate2.protocol import ProtocolInputs
    return ProtocolInputs(
        workload_identity={"jobs": 3, "stages": 3, "artifact_bytes": 32},
        configuration_identity={"config_digest": "a" * 64, "tool_environment_digest": "b" * 64,
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": 41, "repetitions": 2, "concurrency": 1},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds={"duplicate_work_count": 0},
        classification_rule={"duplicate_work_count": "C4-concurrency"},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth", "decision": "ALLOW"},
        bindings=BINDINGS,
    ).seal()


def cmd_seal(_args: argparse.Namespace) -> int:
    print(json.dumps(_sealed().to_dict(), sort_keys=True, indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    spec = WorkloadSpec(jobs=args.jobs, stages=args.stages, artifact_bytes=32, cost_units=2,
                        fault_position=1, seed=args.seed)
    print(json.dumps(run_synthetic_protocol(spec), sort_keys=True, indent=2))
    return 0


def cmd_decide(_args: argparse.Namespace) -> int:
    result = decide(
        bounds={"duplicate_work_count": 0},
        observations={"duplicate_work_count": Measurement.measured(
            metric_id="duplicate_work_count", value=0, unit="count",
            derivation="synthetic ledger with no duplicate work")},
        classification={"duplicate_work_count": DeficitClass.C4},
    )
    print(json.dumps(result.to_dict(), sort_keys=True, indent=2))
    return 0


def cmd_evidence(_args: argparse.Namespace) -> int:
    present = collect_evidence(REPO_ROOT)
    print(json.dumps({key: present.get(key, False) for key in EVIDENCE_KEYS}, sort_keys=True, indent=2))
    return 0


def cmd_maturity(args: argparse.Namespace) -> int:
    present = collect_evidence(REPO_ROOT)
    try:
        if args.request_maturity is None:
            report = evaluate_bundle(EvidenceBundle(present=present))
        else:
            from gate2.maturity import CriterionResult
            from gate2.verify import M2_EVIDENCE, M3_EVIDENCE
            results = {criterion: CriterionResult(
                criterion, bool(present.get(key, False)),
                f"{key}={'present' if present.get(key, False) else 'missing'}")
                for criterion, key in {**M2_EVIDENCE, **M3_EVIDENCE}.items()}
            report = evaluate_maturity(results, requested_maturity=args.request_maturity)
    except MaturityError as exc:
        print(f"MaturityError: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report.to_dict(), sort_keys=True, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gate2")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("seal").set_defaults(func=cmd_seal)
    sub.add_parser("decide").set_defaults(func=cmd_decide)
    sub.add_parser("evidence").set_defaults(func=cmd_evidence)

    run = sub.add_parser("run")
    run.add_argument("--seed", type=int, default=41)
    run.add_argument("--jobs", type=int, default=3)
    run.add_argument("--stages", type=int, default=3)
    run.set_defaults(func=cmd_run)

    maturity = sub.add_parser("maturity")
    maturity.add_argument("--request-maturity", default=None)
    maturity.set_defaults(func=cmd_maturity)

    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
