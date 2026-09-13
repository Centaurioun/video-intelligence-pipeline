"""One synthetic Gate-2 protocol run, end to end, on fixtures only.

Executes design steps S0-S9 explicitly so each step is observable.  The run never
touches media, never egresses, never sleeps and never adopts a mechanism.
Identity surfaces are separated from runtime observations so reproducibility is
decidable.
"""
from __future__ import annotations

import time
from typing import Any

from gate0.identity import digest_json
from gate2.branch_closure import branch_closure_register
from gate2.decision import DeficitClass, Disposition, decide
from gate2.experiments import EXPERIMENTS, run_experiment
from gate2.measure import Measurement, MeasurementSet
from gate2.metaguard import check_clean_negative_reachable
from gate2.model import Attempt, JobLedger, LogicalJob, rebuild_projection
from gate2.protocol import ProtocolInputs, check_preconditions
from gate2.workload import SyntheticFixture, WorkloadSpec, generate

STEP_IDS = ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "S9")

IDENTITY_SURFACES = (
    "fixture_digest",
    "freeze_digest",
    "projection_digest",
    "disposition_digest",
    "measurement_set_digest",
    "attempt_id_vector",
)

NON_IDENTITY_OBSERVATIONS = ("synthetic_cost_units", "wall_clock_seconds")

BINDINGS = {
    "shared_contract_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
    "approved_design_blob": "0fee9ae94c1640e665edd98ac11305838fd099ec",
}

BOUNDS = {"duplicate_work_count": 0}


def _protocol_inputs(spec: WorkloadSpec, fixture: SyntheticFixture,
                     *, policy_decision: str,
                     upstream_bindings_frozen: bool) -> ProtocolInputs:
    return ProtocolInputs(
        workload_identity=spec.to_dict(),
        configuration_identity={"config_digest": digest_json(spec.to_dict()),
                                "tool_environment_digest": digest_json(BINDINGS),
                                "producer": "deterministic_tool"},
        fault_capacity_protocol={"fault_class": "a", "boundary": "before_stage_start",
                                 "seed": spec.seed, "repetitions": spec.repetitions,
                                 "concurrency": spec.concurrency},
        metric_definitions={"metric_id": "duplicate_work_count", "population_id": "targets"},
        experiment_bounds=dict(BOUNDS),
        classification_rule={"duplicate_work_count": DeficitClass.C4.value},
        evidence_class_declaration={"duplicate_work_count": "MEASURED"},
        run_attempt_identity={"run_id": "run_gate2_synth_1",
                              "attempt_id": "attempt_gate2_synth_1"},
        policy_authority={"policy_decision_id": "policy_gate2_synth",
                          "decision": policy_decision},
        bindings=BINDINGS,
        upstream_bindings_frozen=upstream_bindings_frozen,
    )


def _build_ledger(fixture: SyntheticFixture, spec: WorkloadSpec) -> JobLedger:
    ledger = JobLedger(planned=spec.jobs * spec.stages)
    for job in fixture.jobs:
        for stage in job.stages:
            logical = LogicalJob(
                run_id="run_gate2_synth_1",
                stage=f"stage_{stage.stage_index}",
                input_digest=digest_json({"job": job.job_index, "stage": stage.stage_index}),
                config_digest=digest_json(spec.to_dict()),
                tool_environment_digest=digest_json(BINDINGS),
                target_set_digest=digest_json({"artifact": stage.artifact_digest}),
            )
            ledger.record(Attempt.for_job(logical, stage_status="SUCCEEDED"))
    return ledger


def run_synthetic_protocol(spec: WorkloadSpec, *, policy_decision: str = "ALLOW",
                           protocol_valid: bool = True,
                           upstream_bindings_frozen: bool = True) -> dict[str, Any]:
    """Execute S0-S9 once and return the run record."""
    steps: list[dict[str, str]] = []
    started = time.perf_counter()

    # S0 - freeze digest and preconditions.
    fixture = generate(spec)
    sealed = _protocol_inputs(spec, fixture, policy_decision=policy_decision,
                              upstream_bindings_frozen=upstream_bindings_frozen).seal()
    preconditions = check_preconditions(sealed)
    steps.append({"step": "S0", "outcome": f"freeze={sealed.freeze_digest[:12]} "
                                           f"met={','.join(preconditions.met)} "
                                           f"unmet={','.join(preconditions.unmet)}"})

    # S1 - execute the frozen protocol N times, recording measurements.
    measurements = MeasurementSet()
    for _ in range(spec.repetitions):
        cost = sum(stage.cost_units for job in fixture.jobs for stage in job.stages)
        measurements.add(Measurement.measured(metric_id="synthetic_cost_units", value=cost,
                                              unit="units",
                                              derivation="sum of fixture stage cost_units"))
    ledger = _build_ledger(fixture, spec)
    measurements.add(Measurement.measured(
        metric_id="duplicate_work_count", value=ledger.duplicate_work_count(), unit="count",
        derivation="ledger.duplicate_work_count()"))
    steps.append({"step": "S1", "outcome": f"repetitions={spec.repetitions} "
                                           f"attempts={len(ledger.attempts)}"})

    # S2 - admissibility (policy and identity).
    steps.append({"step": "S2", "outcome": f"policy={policy_decision}"})

    # S3 - protocol validity.
    steps.append({"step": "S3", "outcome": f"protocol_valid={protocol_valid}"})

    # S4 - conservation and presence.
    steps.append({"step": "S4", "outcome": f"conservation_holds={ledger.conservation_holds()} "
                                           f"orphans={len(ledger.orphan_files())} "
                                           f"inconsistent={len(ledger.inconsistent_artifacts())}"})

    # S5 - evaluate the preregistered bound.
    crossing = ledger.duplicate_work_count() > BOUNDS["duplicate_work_count"]
    steps.append({"step": "S5", "outcome": f"crossing={crossing}"})

    # S6 - reproduce the measurement section identically.
    repeat = MeasurementSet()
    for _ in range(spec.repetitions):
        cost = sum(stage.cost_units for job in fixture.jobs for stage in job.stages)
        repeat.add(Measurement.measured(metric_id="synthetic_cost_units", value=cost,
                                        unit="units",
                                        derivation="sum of fixture stage cost_units"))
    reproduced = (repeat.to_dict()["measurement_set_digest"]
                  == MeasurementSet(measurements.measured()[:spec.repetitions]).to_dict()
                  ["measurement_set_digest"])
    steps.append({"step": "S6", "outcome": f"reproduced={reproduced}"})

    # S7 - classify using the frozen mapping.
    steps.append({"step": "S7", "outcome": "classification_rule=frozen"})

    # S8 - identify the smallest missing mechanism.
    steps.append({"step": "S8", "outcome": "smallest_mechanism=derived_after_classification"})

    # S9 - emit the disposition.
    disposition = decide(
        bounds=BOUNDS,
        observations={"duplicate_work_count": next(
            m for m in measurements.measured() if m.metric_id == "duplicate_work_count")},
        classification={"duplicate_work_count": DeficitClass.C4},
        unmet_preconditions=preconditions.unmet,
        policy_decision=policy_decision,
        crossing_reproduced=reproduced,
        protocol_valid=protocol_valid,
    )
    steps.append({"step": "S9", "outcome": f"disposition={disposition.disposition.value}"})

    experiment_outcomes = [run_experiment(
        experiment.experiment_id, fixture,
        limb="b" if experiment.experiment_id == "T6" else None,
    ) for experiment in EXPERIMENTS]

    projection_before = rebuild_projection(ledger)
    records_before = ledger.records_digest()
    projection_after = rebuild_projection(ledger)

    guard = check_clean_negative_reachable(
        declared_dispositions=[member.value for member in Disposition],
        bounds=BOUNDS,
        observations_are_complete=bool(measurements.measured()),
    )

    return {
        "steps": steps,
        "repetitions": spec.repetitions,
        "preconditions": {"met": list(preconditions.met), "unmet": list(preconditions.unmet)},
        "identity": {
            "fixture_digest": fixture.fixture_digest,
            "freeze_digest": sealed.freeze_digest,
            "projection_digest": projection_before["projection_digest"],
            "disposition_digest": disposition.to_dict()["disposition_digest"],
            "measurement_set_digest": measurements.to_dict()["measurement_set_digest"],
            "attempt_id_vector": sorted(a.attempt_id for a in ledger.attempts),
        },
        "observations": {
            "synthetic_cost_units": sum(stage.cost_units
                                        for job in fixture.jobs for stage in job.stages),
            "wall_clock_seconds": time.perf_counter() - started,
        },
        "measurements": {"synthetic_cost_units": measurements.summarize("synthetic_cost_units")},
        "experiment_outcomes": [outcome.to_dict() for outcome in experiment_outcomes],
        "disposition": disposition.to_dict(),
        "metaguard": {"reachable": guard.reachable, "reason": guard.reason},
        "branch_closure": list(branch_closure_register()),
        "rebuild": {
            "projection_digest": projection_after["projection_digest"],
            "records_unchanged": ledger.records_digest() == records_before,
            "markers": projection_after["markers"],
        },
    }
