"""Gate-2 synthetic job / attempt / projection model.

A TEST MODEL.  It expresses the approved Gate-2 abstract predicates so they can
be exercised deterministically.  It never replaces or amends Gate-0
implementation; every place where Gate-0 behaviour is parked carries an explicit
``UPSTREAM_PARKED_*`` marker.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from gate0.identity import digest_bytes, digest_json, opaque_id
from gate2.faults import LEGAL_RETENTION

TERMINAL_STATUSES = frozenset({"SUCCEEDED", "PARTIAL", "FAILED", "CANCELLED", "BLOCKED"})
TRANSIENT_ERROR_CLASS = "TRANSIENT_IO"
EXEMPT_FILES = frozenset({"run_manifest.json", "runtime_and_failure_ledger.json"})


@dataclass(frozen=True)
class LogicalJob:
    run_id: str
    stage: str
    input_digest: str
    config_digest: str
    tool_environment_digest: str
    target_set_digest: str

    @property
    def idempotency_key(self) -> str:
        """The logical job identity, separate from any attempt identity.

        The key formula deliberately excludes ``target_set_digest``: the approved
        decision AR-5A leaves the idempotency-key formula unchanged and compares
        the target set separately in retry eligibility.
        """
        joined = b"".join(
            len(part.encode("utf-8")).to_bytes(8, "big") + part.encode("utf-8")
            for part in (self.run_id, self.stage, self.input_digest,
                         self.config_digest, self.tool_environment_digest)
        )
        return digest_bytes(joined)


@dataclass(frozen=True)
class Attempt:
    attempt_id: str
    job: LogicalJob
    retry_of: str | None = None
    stage_status: str = "PLANNED"
    error_class: str | None = None
    sealed: bool = True
    markers: tuple[str, ...] = ()

    @property
    def idempotency_key(self) -> str:
        return self.job.idempotency_key

    @classmethod
    def for_job(cls, job: LogicalJob, *, retry_of: str | None = None,
                stage_status: str = "PLANNED", error_class: str | None = None,
                attempt_id: str | None = None,
                markers: Iterable[str] = ()) -> "Attempt":
        issued = attempt_id or opaque_id(
            "attempt", {"key": job.idempotency_key, "retry_of": retry_of or "none"}
        )
        collected = tuple(markers)
        if retry_of is not None:
            collected = collected + ("UPSTREAM_PARKED_DEP-2",)
        return cls(attempt_id=issued, job=job, retry_of=retry_of,
                   stage_status=stage_status, error_class=error_class, markers=collected)

    def is_legal_retry_of(self, previous: "Attempt") -> bool:
        """The approved retry predicate: one un-chained retry, unchanged identity."""
        return (
            previous.sealed
            and previous.retry_of is None
            and previous.error_class == TRANSIENT_ERROR_CLASS
            and self.error_class == TRANSIENT_ERROR_CLASS
            and self.retry_of == previous.attempt_id
            and self.idempotency_key == previous.idempotency_key
            and self.job.target_set_digest == previous.job.target_set_digest
        )

    def to_dict(self) -> dict[str, object]:
        """Gate-2 serialization retains every field (contrast the parked Gate-0 DEP-3)."""
        return {
            "attempt_id": self.attempt_id,
            "idempotency_key": self.idempotency_key,
            "retry_of": self.retry_of,
            "stage_status": self.stage_status,
            "error_class": self.error_class,
            "sealed": self.sealed,
            "target_set_digest": self.job.target_set_digest,
            "run_id": self.job.run_id,
            "stage": self.job.stage,
            "markers": list(self.markers),
        }


@dataclass
class JobLedger:
    planned: int
    attempts: list[Attempt] = field(default_factory=list)
    files: set[str] = field(default_factory=set)
    claimed: set[str] = field(default_factory=set)
    inconsistent: set[str] = field(default_factory=set)
    # R-2 support: retained artifact digests, fresh re-hashes, rebuildable names
    # and per-attempt artifact references.
    artifacts: dict[str, str] = field(default_factory=dict)
    rehashed: dict[str, str] = field(default_factory=dict)
    rebuildable: set[str] = field(default_factory=set)
    artifact_refs: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # R-5 support: the projection digest captured at materialization time.
    recorded_projection_digest: str | None = None
    # R-6 support: the retention chain actually taken.
    retention_chain: list[str] = field(default_factory=list)

    def record(self, attempt: Attempt) -> None:
        self.attempts.append(attempt)

    def declare_file(self, name: str) -> None:
        self.files.add(name)

    def claim(self, name: str) -> None:
        self.claimed.add(name)

    def declare_inconsistent(self, name: str) -> None:
        self.inconsistent.add(name)

    def retain_artifact(self, name: str, digest: str) -> None:
        """Register an artifact's recorded digest."""
        self.artifacts[name] = digest

    def rehash_artifact(self, name: str, digest: str) -> None:
        """Record a fresh recomputation of an artifact's bytes."""
        self.rehashed[name] = digest

    def declare_rebuildable(self, name: str) -> None:
        self.rebuildable.add(name)

    def reference_artifact(self, attempt_id: str, name: str) -> None:
        self.artifact_refs[attempt_id] = tuple(
            self.artifact_refs.get(attempt_id, ())) + (name,)

    def advance_retention(self, status: str) -> None:
        self.retention_chain.append(status)

    def materialize(self) -> str:
        """Capture the current-state projection digest at materialization time."""
        self.recorded_projection_digest = rebuild_projection(self)["projection_digest"]
        return self.recorded_projection_digest

    def terminal_attempts(self) -> tuple[Attempt, ...]:
        return tuple(a for a in self.attempts if a.stage_status in TERMINAL_STATUSES)

    def counts(self) -> dict[str, int]:
        counts = {status: 0 for status in TERMINAL_STATUSES}
        counts["OMITTED"] = 0
        for attempt in self.terminal_attempts():
            counts[attempt.stage_status] += 1
        return counts

    def conservation_holds(self) -> bool:
        return sum(self.counts().values()) == self.planned

    def has_incomplete_work(self) -> bool:
        return self.conservation_holds() and self.counts()["SUCCEEDED"] < self.planned

    def duplicate_work_count(self) -> int:
        by_key: dict[str, set[str]] = {}
        legal: set[str] = set()
        for attempt in self.attempts:
            if attempt.stage_status not in {"SUCCEEDED", "PARTIAL"}:
                continue
            by_key.setdefault(attempt.idempotency_key, set()).add(attempt.attempt_id)
            if attempt.retry_of is not None:
                legal.add(attempt.attempt_id)
        duplicates = 0
        for key in by_key:
            ordered = [a for a in self.attempts
                       if a.idempotency_key == key
                       and a.stage_status in {"SUCCEEDED", "PARTIAL"}]
            for index, attempt in enumerate(ordered):
                if index == 0 or attempt.attempt_id in legal:
                    continue
                duplicates += 1
        return duplicates

    def orphan_files(self) -> tuple[str, ...]:
        return tuple(sorted(self.files - self.claimed - EXEMPT_FILES))

    def inconsistent_artifacts(self) -> tuple[str, ...]:
        return tuple(sorted(self.inconsistent))

    def records_digest(self) -> str:
        return digest_json([attempt.to_dict() for attempt in self.attempts])


def rebuild_projection(ledger: JobLedger) -> dict[str, object]:
    """Rebuild disposable current state from retained records only."""
    projection = {
        "planned": ledger.planned,
        "counts": ledger.counts(),
        "conservation_holds": ledger.conservation_holds(),
        "duplicate_work_count": ledger.duplicate_work_count(),
        "terminal_attempt_ids": sorted(a.attempt_id for a in ledger.terminal_attempts()),
        "markers": ["UPSTREAM_PARKED_DEP-4"],
    }
    projection["projection_digest"] = digest_json(
        {key: value for key, value in projection.items() if key != "markers"}
    )
    return projection


def recovery_predicates(ledger: JobLedger) -> dict[str, bool]:
    """Design section 7 predicates R-1..R-6, as Gate-2-model booleans."""
    terminal = ledger.terminal_attempts()
    pairs = [(a.job.run_id, a.attempt_id, a.job.stage) for a in terminal]
    r1 = len(pairs) == len(set(pairs))

    # R-2: every SUCCEEDED attempt's referenced artifacts are retained and re-hash
    # to their recorded digests, or are declared exactly rebuildable.
    r2 = True
    for attempt in terminal:
        if attempt.stage_status != "SUCCEEDED":
            continue
        for name in ledger.artifact_refs.get(attempt.attempt_id, ()):
            if name in ledger.rebuildable:
                continue
            recorded = ledger.artifacts.get(name)
            observed = ledger.rehashed.get(name)
            if recorded is None or observed is None or recorded != observed:
                r2 = False

    # R-3: every non-successful terminal attempt carries its error record, so the
    # fault is an output row rather than an absent one.  A clean ledger satisfies
    # this vacuously.
    faults = [a for a in terminal if a.stage_status != "SUCCEEDED"]
    r3 = all(a.error_class is not None for a in faults)
    r4 = ledger.conservation_holds()

    # R-5: a fresh rebuild must equal the projection recorded at materialization,
    # and materialization must actually have happened.  This is falsifiable: a
    # retained record mutated after materialization changes the fresh digest.
    fresh = rebuild_projection(ledger)["projection_digest"]
    r5 = (ledger.recorded_projection_digest is not None
          and fresh == ledger.recorded_projection_digest)

    # R-6: every retention transition actually taken is legal under the closed map.
    # A chain must start at AVAILABLE, which is the same precondition injector (j)
    # applies: the two readers of LEGAL_RETENTION agree on well-formedness.
    chain = ledger.retention_chain
    r6 = ((not chain or chain[0] == "AVAILABLE")
          and all(after in LEGAL_RETENTION.get(before, set())
                  for before, after in zip(chain, chain[1:])))

    return {"R-1": r1, "R-2": r2, "R-3": r3, "R-4": r4, "R-5": r5, "R-6": r6}


def detect_referential_divergence(attempts: Iterable[Attempt],
                                 referenced_attempt_ids: Iterable[str]) -> tuple[str, ...]:
    """Fault class (m): a transition naming an attempt that does not exist.

    Gate 2 can detect this in its own model.  Validating it in Gate-0 is parked
    as DEP-10 and is not repaired here.
    """
    known = {attempt.attempt_id for attempt in attempts}
    return tuple(sorted(set(referenced_attempt_ids) - known))
