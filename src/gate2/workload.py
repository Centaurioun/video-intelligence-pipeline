"""Deterministic synthetic workload fixtures for Gate 2.

Fixtures derive from one declared seed.  They never read media, never call a
Gate-0 stage body, and never sleep: synthetic cost is an integer unit count, not
wall-clock time.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass

from gate0.identity import digest_json

DIMENSIONS = (
    "jobs",
    "stages",
    "artifact_bytes",
    "cost_units",
    "fault_position",
    "concurrency",
    "repetitions",
)

from gate2 import MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT  # single authority


class WorkloadError(ValueError):
    """The requested workload exceeds an authorized dimension."""


@dataclass(frozen=True)
class WorkloadSpec:
    jobs: int
    stages: int
    artifact_bytes: int
    cost_units: int
    fault_position: int
    seed: int
    concurrency: int = 1
    repetitions: int = 2

    def __post_init__(self) -> None:
        # An invalid spec must not be constructible, so it cannot be serialized or
        # passed around before anybody validates it.
        self.validate()

    def validate(self) -> None:
        for name in ("jobs", "stages", "artifact_bytes", "cost_units", "repetitions"):
            if getattr(self, name) < 1:
                raise WorkloadError(f"{name} must be >= 1")
        if self.concurrency < 1:
            raise WorkloadError("concurrency must be >= 1")
        if self.fault_position < 0 or self.fault_position >= self.stages:
            raise WorkloadError("fault_position must index a declared stage")
        if self.concurrency > MAX_CONCURRENCY_WITHOUT_NEW_MEASUREMENT:
            raise WorkloadError(
                "concurrency above the resource-policy ceiling requires a new accepted measurement"
            )

    def to_dict(self) -> dict[str, int]:
        return {name: getattr(self, name) for name in DIMENSIONS}


@dataclass(frozen=True)
class SyntheticStage:
    stage_index: int
    cost_units: int
    artifact: bytes

    @property
    def artifact_digest(self) -> str:
        return hashlib.sha256(self.artifact).hexdigest()


@dataclass(frozen=True)
class SyntheticJob:
    job_index: int
    stages: tuple[SyntheticStage, ...]


@dataclass(frozen=True)
class SyntheticFixture:
    spec: WorkloadSpec
    jobs: tuple[SyntheticJob, ...]
    scaling_law: str
    uses_wall_clock: bool = False

    @property
    def fixture_digest(self) -> str:
        return digest_json(self.to_dict())

    def to_dict(self) -> dict[str, object]:
        return {
            "spec": self.spec.to_dict(),
            "scaling_law": self.scaling_law,
            "uses_wall_clock": self.uses_wall_clock,
            "jobs": [
                {
                    "job_index": job.job_index,
                    "stages": [
                        {
                            "stage_index": stage.stage_index,
                            "cost_units": stage.cost_units,
                            "artifact_digest": stage.artifact_digest,
                        }
                        for stage in job.stages
                    ],
                }
                for job in self.jobs
            ],
        }


def generate(spec: WorkloadSpec) -> SyntheticFixture:
    spec.validate()
    rng = random.Random(spec.seed)
    jobs: list[SyntheticJob] = []
    for job_index in range(spec.jobs):
        stages = tuple(
            SyntheticStage(
                stage_index=stage_index,
                cost_units=spec.cost_units * (stage_index + 1),
                artifact=bytes(rng.randrange(256) for _ in range(spec.artifact_bytes)),
            )
            for stage_index in range(spec.stages)
        )
        jobs.append(SyntheticJob(job_index=job_index, stages=stages))
    return SyntheticFixture(
        spec=spec,
        jobs=tuple(jobs),
        scaling_law="linear_in_jobs_times_stages_times_artifact_bytes",
    )
