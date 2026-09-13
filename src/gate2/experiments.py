"""Falsification experiments T1-T9 from the approved design section 10.1.

A PASS licenses nothing.  A FAIL licenses exactly what the design's own FAIL limb
says it licenses - which is frequently NOT the mechanism the experiment is named
after.  A FAIL on T4 does not license a durable queue; it licenses a digest-bound
successor attempt.  T8 can never license materialization.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from gate0.identity import digest_json
from gate2.workload import SyntheticFixture


@dataclass(frozen=True)
class FalsificationExperiment:
    experiment_id: str
    owner: str
    fixture_kind: str
    oracle: str
    licensed_on_fail: str
    limb_conditional: bool = False
    limb_outcomes: tuple[tuple[str, str], ...] = ()


EXPERIMENTS: tuple[FalsificationExperiment, ...] = (
    FalsificationExperiment("T1", "gate2.persistence", "partitioned_workspace",
                            "every interruption leaves a verifier-accepted state or an explicit gap",
                            "persistence"),
    FalsificationExperiment("T2", "gate2.cache", "identical_inputs_repeated",
                            "warm within reported variance of cold on the same arm", "cache"),
    FalsificationExperiment("T3", "gate2.queue", "poisoned_item_injected",
                            "per-item isolation and target conservation hold",
                            "NO_MECHANISM_MAPPED"),
    FalsificationExperiment("T4", "gate2.scheduler", "serial_workload_bounded",
                            "the serial implementation completes within the declared session",
                            "DIGEST_BOUND_SUCCESSOR_ATTEMPT"),
    FalsificationExperiment("T5", "gate2.retry", "sealed_fault_schedule",
                            "the existing single digest-bound retry suffices", "retry-backoff"),
    FalsificationExperiment("T6", "gate2.lease", "heavy_exec_overlap_observed",
                            "no overlap and blocking within the preregistered budget",
                            "lease", limb_conditional=True,
                            limb_outcomes=(("a", "ENFORCE_EXISTING_SERIAL_RULE"), ("b", "lease"))),
    FalsificationExperiment("T7", "gate2.vector", "disposable_index_rebuild",
                            "latency and rebuild time within their declared thresholds",
                            "vector-persistence"),
    FalsificationExperiment("T8", "gate2.drive", "local_fixture_only",
                            "every declared dimension is exercisable locally",
                            "NOT_NEEDED_BY_GATE2"),
    FalsificationExperiment("T9", "gate2.proxy", "source_native_decode_cost",
                            "source-native-only within the declared threshold", "proxy-lifecycle"),
)

LICENSE_IS_A_MECHANISM: tuple[str, ...] = (
    "persistence", "cache", "queue", "scheduler", "retry-backoff", "lease",
    "vector-persistence", "drive-materialization", "proxy-lifecycle",
)

_BY_ID = {experiment.experiment_id: experiment for experiment in EXPERIMENTS}

# Machine-readable per-mechanism branch closure: the design's 10.1 condition that
# closes each mechanism's branch, named by the experiment that carries it.
MECHANISM_CLOSURE: dict[str, str] = {
    "persistence": "T1",
    "cache": "T2",
    "queue": "T3",
    "scheduler": "T4",
    "retry-backoff": "T5",
    "lease": "T6",
    "vector-persistence": "T7",
    "drive-materialization": "T8",
    "proxy-lifecycle": "T9",
}


def mechanism_closure_conditions(closure: dict[str, str] | None = None,
                                 experiments: tuple[FalsificationExperiment, ...] | None = None,
                                 ) -> dict[str, dict[str, str]]:
    """Join each mechanism to the experiment oracle that closes its branch.

    Returns only the mechanisms whose closure condition is genuinely recorded, so
    an incomplete map or a missing experiment yields a short result and the caller
    can fail closed.
    """
    mapping = MECHANISM_CLOSURE if closure is None else closure
    registry = {e.experiment_id: e for e in (EXPERIMENTS if experiments is None else experiments)}
    records: dict[str, dict[str, str]] = {}
    for mechanism, experiment_id in mapping.items():
        experiment = registry.get(experiment_id)
        if experiment is None or not experiment.oracle:
            continue
        records[mechanism] = {
            "experiment_id": experiment_id,
            "oracle": experiment.oracle,
            "licensed_on_fail": experiment.licensed_on_fail,
        }
    return records


@dataclass(frozen=True)
class ExperimentOutcome:
    experiment_id: str
    result: Literal["PASS", "FAIL"]
    licensed_on_fail_points_to: str | None
    adoption: bool
    artifact_digest: str

    def to_dict(self) -> dict[str, object]:
        return {
            "experiment_id": self.experiment_id,
            "result": self.result,
            "licensed_on_fail_points_to": self.licensed_on_fail_points_to,
            "adoption": self.adoption,
            "artifact_digest": self.artifact_digest,
        }


def run_experiment(experiment_id: str, fixture: SyntheticFixture, *,
                   simpler_design_pass: bool = True,
                   limb: str | None = None) -> ExperimentOutcome:
    experiment = _BY_ID[experiment_id]
    result: Literal["PASS", "FAIL"] = "PASS" if simpler_design_pass else "FAIL"

    licensed: str | None = None
    if result == "FAIL":
        if experiment.limb_conditional:
            if limb is None:
                raise ValueError(
                    f"{experiment_id} is limb-conditional; a limb is required to decide the licence")
            outcomes = dict(experiment.limb_outcomes)
            if limb not in outcomes:
                raise ValueError(f"unknown limb {limb!r} for {experiment_id}")
            licensed = outcomes[limb]
        else:
            licensed = experiment.licensed_on_fail

    artifact = {
        "experiment_id": experiment_id,
        "fixture_digest": fixture.fixture_digest,
        "result": result,
        "limb": limb,
        "licensed": licensed,
    }
    return ExperimentOutcome(experiment_id, result, licensed, False, digest_json(artifact))
