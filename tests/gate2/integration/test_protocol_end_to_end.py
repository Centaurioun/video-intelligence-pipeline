"""Task-10 integration acceptance: the complete deterministic preregistered synthetic protocol.

This module exercises the whole frozen Gate-2 chain end to end, in the declared
order, on synthetic-local state only::

    seal_preregistration -> build_workload -> observe (fresh subprocess)
        -> faults / evaluate_recovery -> reconcile_attempts -> derive_disposition
        -> write_bundle -> verify_bundle

It is an integration *acceptance* test authored after its dependencies exist, so
no pre-implementation RED is claimed anywhere.  ``run_protocol`` below is a
TEST-LOCAL composer, not a product function and not a CLI: it calls only frozen
public APIs and it never writes outside the caller's temporary roots.

Scope discipline (binding):

* ``synthetic_local`` only.  Every "media" file is a tiny literal byte string
  written by ``tests/gate2/rootc_fixtures.py`` and the three Root-C media seams
  are replaced by deterministic fakes inside each child process.  No FFmpeg, no
  real decode, no model runtime, no network, no archive material is touched.
* ``process_id`` is a DECLARED deterministic identity (D-L-7), never a live pid.
  Genuine fresh-process execution is proven by running every declared attempt in
  its own ``subprocess`` and comparing the observed parent/child pid
  relationship; the observed pids never enter a durable artifact, which is what
  keeps the bundle bytes reproducible.
* Three attempts demonstrate REPEATABILITY only.  No failure-rate, statistical,
  production, archive-scale, or SLA claim is made here, in comments, or in any
  produced artifact.

Every node names its one-line falsifier (see the module report), so none of them
is satisfied by an always-accepting verifier or an always-failing reducer.
"""
from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence, Tuple

import pytest

from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes
from gate2.artifacts import (
    EXPECTED_BUNDLE_PATHS,
    BundleSource,
    derive_bundle_digest,
    write_bundle,
)
from gate2.contracts import (
    AttemptRecord,
    AttemptTerminalState,
    Availability,
    DecisionResult,
    Disposition,
    FaultEvent,
    FaultSpec,
    MetricObservation,
    ProtocolValidity,
    RecoveryAssessment,
    Scope,
    SealedPreregistration,
    VerificationReport,
)
from gate2.decision import DECISION_DOCUMENT_FIELDS, boundary_direction, derive_disposition
from gate2.faults import (
    HARNESS_FAILED_INJECTION_POINT,
    InjectionKind,
    InjectionRecord,
    validate_fault_rows,
)
from gate2.measurement import AccountingError, reconcile_attempts
from gate2.preregistration import (
    CONSUMED_SUBSTRATE_BASELINE_SHA,
    seal_preregistration,
    verify_preregistration,
    resolve_execution_identity,
)
from gate2.recovery import evaluate_recovery, recovery_assessment_document
from gate2.verify import verified_bundle_digest, verify_bundle
from gate2.workload import WorkloadSpec, build_workload, workload_document

# --------------------------------------------------------------------------- #
# Frozen repository locations and declared synthetic parameters
# --------------------------------------------------------------------------- #
REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPOSITORY_ROOT / "src"
EXPERIMENTS_DIR = REPOSITORY_ROOT / "experiments"
FIXTURE_HELPER = Path(__file__).resolve().parents[1] / "rootc_fixtures.py"

#: The declared synthetic workload envelope.  ``source_count``/``sample_count``/
#: ``committed_rows`` are pinned by ``WORKLOAD_REQUESTS`` below so the declared
#: workload shape is comparable with what the real synthetic run commits.
BASE_BOUNDS = (
    ("source_count", 1, 4), ("fixture_bytes", 0, 256), ("source_revision", 0, 4),
    ("source_order", 0, 3), ("sampling_interval_ms", 1, 100), ("sample_count", 0, 8),
    ("vector_dimension", 1, 8), ("committed_rows", 0, 8), ("committed_bytes", 0, 4096),
    ("active_proportion_pct", 0, 100), ("query_count", 1, 4), ("top_k", 1, 4),
    ("tie_count", 0, 4), ("fault_repetitions", 1, 3), ("observation_repetitions", 1, 3),
)
WORKLOAD_REQUESTS = {"source_count": 2, "sample_count": 1, "committed_rows": 2}

SEED = 7
RUN_ID = "run-1"
ATTEMPT_IDS = ("attempt-1", "attempt-2", "attempt-3")
PROCESS_IDS = ("proc-attempt-1", "proc-attempt-2", "proc-attempt-3")

METRIC_ID = "committed_sample_rows"
METRIC_UNIT = "rows"
METRIC_DERIVATION = "rootc-observe-committed-rows"
#: The uncrossed (clean) and crossed preregistered boundaries.  ``lte 3`` is
#: UNCROSSED by the observed 2 committed rows; ``lte 1`` is CROSSED by it.
THRESHOLD_CLEAN = {"metric_id": METRIC_ID, "operator": "lte", "value": 3}
THRESHOLD_CROSSED = {"metric_id": METRIC_ID, "operator": "lte", "value": 1}

#: The one declared injection point this harness can prove it executed: a
#: test-only SQLite trigger that aborts the real ``samples`` INSERT (the
#: HARNESSED SQLITE_TRANSACTION_ABORT boundary).
ABORT_POINT = "storage.append_source_segment.sqlite_transaction"
#: A different declared point in the same write-boundary family, used only to
#: express a fault observed at a point the preregistration did not declare.
OTHER_POINT = "storage.append_source_segment.vector_payload"
FAULT_ID = "fault-synthetic-append-1"
FAULT_CLASS = "SQLITE_TRANSACTION_ABORT"

MECHANISM_ID = "mechanism-a"
#: The candidate cause must name a REAL recovery-oracle predicate: the closed
#: predicate vocabulary is the only causal evidence the reducer can classify, so
#: an invented cause id can never reach ELIGIBLE_FOR_LATER_EVALUATION.
CAUSE_ID = "after_query_path_available"

#: Tokens that would assert adoption/promotion/infrastructure and must never
#: appear in a produced artifact (terminal invariant #2).
FORBIDDEN_CLAIM_TOKENS = (
    "adopt", "promot", "redis", "kafka", "ann-service", "ann_service",
    "production", "deploy", "implemented", "enabled",
)
FORBIDDEN_CLAIM_KEYS = frozenset(FORBIDDEN_CLAIM_TOKENS) | {
    "adopted", "adoption", "promoted", "promotion", "approval", "approved",
}
VALIDITY_VALUES = frozenset({"VALID", "INVALID"})
TERMINAL_VALUES = frozenset({"COMPLETED", "FAILED", "OMITTED", "EXCLUDED"})


# --------------------------------------------------------------------------- #
# The fresh-process attempt program (test-local; never a product entry point)
# --------------------------------------------------------------------------- #
#: argv[1] is a JSON plan file.  The program installs the shared deterministic
#: media seams (reusing ``rootc_fixtures.py`` UNMODIFIED through a three-line
#: ``setattr`` shim), runs the declared synthetic re-index, observes the result
#: read-only through ``gate2.rootc_observe``, and -- when the plan declares a
#: fault -- builds the typed fault record and recovery assessment with the frozen
#: ``gate2.faults`` / ``gate2.recovery`` APIs.  Everything it touches lives under
#: the plan's temporary roots.
_ATTEMPT_PROGRAM = r'''
import importlib.util
import json
import os
import sys
from pathlib import Path

plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))


class _PlanSeams:
    """Minimal ``monkeypatch`` stand-in: the helper only calls ``setattr``."""

    def setattr(self, target, name, value):
        setattr(target, name, value)


_helper_spec = importlib.util.spec_from_file_location(
    "rootc_fixtures", plan["fixture_helper"])
_helper = importlib.util.module_from_spec(_helper_spec)
sys.modules["rootc_fixtures"] = _helper
_helper_spec.loader.exec_module(_helper)

from persistent_local_index import indexer, storage
from gate2 import faults
from gate2.contracts import FaultSpec
from gate2.recovery import evaluate_recovery, recovery_assessment_document
from gate2.rootc_observe import observe_generation
from vip_fvs.retrieval_adapter import fake_image_embedder

ABORT_POINT = "storage.append_source_segment.sqlite_transaction"
state_root = Path(plan["state_root"])
index_root = Path(plan["index_root"])
state_root.mkdir(parents=True, exist_ok=True)
_helper.write_sources(state_root)
_helper.install_media_seams(_PlanSeams())
live = _helper.live_spec()
storage.open_or_create_generation(index_root, live)
before = observe_generation(index_root, live)


def _generation():
    return storage.generation_paths(index_root / "generations" / live.generation_id)


def _arm_abort_trigger():
    conn = storage.connect_db(_generation())
    try:
        with conn:
            conn.execute(
                "CREATE TRIGGER test_abort_samples BEFORE INSERT ON samples"
                " BEGIN SELECT RAISE(ABORT,'TEST_SQLITE_ABORT'); END"
            )
    finally:
        conn.close()


def _disarm_abort_trigger():
    conn = storage.connect_db(_generation())
    try:
        with conn:
            conn.execute("DROP TRIGGER test_abort_samples")
    finally:
        conn.close()


def _index(suffix):
    return indexer.index_inputs(
        state_root / (suffix + ".mp4"), index_root, live, fake_image_embedder,
        source_revision_id="rev-" + suffix)


mode = plan["mode"]
result = {
    "attempt_id": plan["attempt_id"],
    "pid": os.getpid(),
    "ppid": os.getppid(),
    "mode": mode,
    "before": {"committed_rows": before.committed_rows,
               "committed_bytes": before.committed_bytes,
               "query_available": before.query_result is not None},
    "aborted": None,
    "resumed": 0,
    "fault_rows": [],
}

if mode in ("injected", "failed"):
    _arm_abort_trigger()
    aborted = _index("a")
    result["aborted"] = aborted.failed
    result["abort_indexed"] = aborted.indexed
    if mode == "injected":
        _disarm_abort_trigger()
        result["resumed"] = _index("a").indexed + _index("b").indexed
elif mode in ("plain", "unconfirmed", "harness_failure"):
    result["resumed"] = _index("a").indexed + _index("b").indexed
else:
    raise SystemExit("UNKNOWN_ATTEMPT_MODE:" + str(mode))

after = observe_generation(index_root, live)
result["after"] = {"committed_rows": after.committed_rows,
                   "committed_bytes": after.committed_bytes,
                   "query_available": after.query_result is not None,
                   "hits": len(after.hits)}
result["generation_id"] = after.generation_id

if mode != "plain":
    spec = FaultSpec(
        fault_id=plan["fault_id"], fault_class=plan["fault_class"],
        injection_point=plan["injection_point"], schedule="once",
        restart_boundary=None, repetitions=1)
    event_id, run_id, attempt_id = plan["event_id"], plan["run_id"], plan["attempt_id"]
    if mode == "injected":
        outcome = faults.inject_declared_fault(
            spec, event_id=event_id, run_id=run_id, attempt_id=attempt_id,
            injection_point=ABORT_POINT,
            evidence=(
                "test-only SQLite trigger test_abort_samples aborted the real samples"
                " INSERT (RAISE(ABORT,'TEST_SQLITE_ABORT')); the observed committed"
                " authority stayed (" + str(result["before"]["committed_rows"]) + ","
                + str(result["before"]["committed_bytes"]) + ") while the trigger existed"))
    elif mode == "failed":
        outcome = faults.inject_declared_fault(
            spec, event_id=event_id, run_id=run_id, attempt_id=attempt_id,
            injection_point=ABORT_POINT,
            evidence=(
                "test-only SQLite trigger test_abort_samples aborted the real samples"
                " INSERT and was left armed, so the attempt has no committed prefix"))
    elif mode == "unconfirmed":
        outcome = faults.record_unobserved(
            spec, event_id=event_id, run_id=run_id, attempt_id=attempt_id,
            injection_point=ABORT_POINT,
            reason="the declared samples-INSERT point was not armed in this attempt")
    else:
        outcome = faults.record_harness_failure(
            spec, event_id=event_id, run_id=run_id, attempt_id=attempt_id,
            reason="the declared samples-INSERT point was never reached")
    assessment = evaluate_recovery(
        spec, outcome.event,
        result["before"], result["after"], injection=outcome.record)
    result["fault_rows"] = [
        faults.fault_event_document(outcome.event),
        faults.injection_record_document(outcome.record),
        recovery_assessment_document(assessment),
    ]

sys.stdout.write(json.dumps(result, sort_keys=True) + "\n")
'''


# --------------------------------------------------------------------------- #
# Declarative run plan
# --------------------------------------------------------------------------- #
#: Child-process modes.  ``omitted`` starts NO process at all; every other mode
#: starts one fresh interpreter.
OMITTED = "omitted"
MODES = ("plain", "injected", "failed", "unconfirmed", "harness_failure", OMITTED)


@dataclass(frozen=True)
class AttemptPlan:
    """One declared protocol attempt and the synthetic execution it declares."""

    attempt_id: str
    process_id: str
    mode: str = "plain"
    terminal_state: AttemptTerminalState = AttemptTerminalState.COMPLETED
    validity: ProtocolValidity = ProtocolValidity.VALID
    observation: str = "observed"        # observed | not_observed
    reason: str = ""

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"undeclared attempt mode {self.mode!r}")

    @property
    def executes(self) -> bool:
        return self.mode != OMITTED


@dataclass(frozen=True)
class ProtocolRun:
    """Everything one composed protocol run produced, for exact assertions."""

    sealed: SealedPreregistration
    seal_check_validity: ProtocolValidity
    workload: Mapping[str, Any]
    attempt_records: Tuple[AttemptRecord, ...]
    observations: Tuple[MetricObservation, ...]
    assessments: Tuple[RecoveryAssessment, ...]
    faults: Tuple[FaultEvent, ...]
    accounting: Any
    decision: DecisionResult
    bundle_root: Path
    report: VerificationReport
    children: Tuple[Mapping[str, Any], ...] = ()
    derived_bundle_digest: str = ""
    verified_digest: str = ""


# --------------------------------------------------------------------------- #
# Declared synthetic preregistration payload
# --------------------------------------------------------------------------- #
def _host_runtime_identity() -> dict:
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
    }


def _policy_refs() -> dict:
    return {
        name: {"decision": "ALLOW", "decision_id": f"policy-{name}"}
        for name in ("preregistration", "workload", "attempts", "observations",
                     "fault_recovery", "decision", "bundle")
    }


def _workload_fixture_digest(label: str, scenario: str, seed: int = SEED) -> str:
    """The deterministic fixture identity the declared workload will materialize.

    Sealing must precede the run, so the fixture digest is derived from the SAME
    declared workload parameters (workload id, seed, scenario, bounds, requests)
    that ``run_protocol`` will pass to ``build_workload``; no run output is
    consulted.  ``run_protocol`` derives the same workload id from the
    preregistered ``preregistration_id``.
    """
    spec = WorkloadSpec(
        workload_id=f"wl-prereg-e2e-{label}", generator="gate2.synthetic.rootc",
        generator_version="1.0", seed=seed, scenario=scenario,
        dimension_bounds=BASE_BOUNDS,
    )
    return build_workload(spec, dict(WORKLOAD_REQUESTS)).identity_digest


def preregistration_payload(
    *,
    label: str,
    scenario: str = "unchanged_reindex",
    attempt_ids: Sequence[str] = ATTEMPT_IDS,
    threshold: Mapping[str, Any] = None,
    fault_point: str = "none",
    confirmation_required: bool = False,
    candidate_mechanisms: Iterable[Mapping[str, Any]] = None,
    fresh_process_requirements: Mapping[str, bool] = None,
) -> dict:
    """One closed preregistration payload bound to the REAL committed identity."""
    commit, digest = resolve_execution_identity()
    mechanisms = [{
        "mechanism_id": MECHANISM_ID,
        "cause_id": CAUSE_ID,
        "addresses_metric_id": METRIC_ID,
        "description": "the recovered committed prefix keeps the query path available",
    }] if candidate_mechanisms is None else list(candidate_mechanisms)
    return {
        "schema_version": "1.0",
        "protocol_version": "1.0",
        "preregistration_id": f"prereg-e2e-{label}",
        "generation_id": f"generation-e2e-{label}",
        "parent_generation_id": None,
        "execution_commit": commit,
        "execution_digest": digest,
        "root_c_commit": CONSUMED_SUBSTRATE_BASELINE_SHA,
        "workload_generator": "gate2.synthetic.rootc",
        "workload_version": "1.0",
        "seed": SEED,
        "scenario": scenario,
        "fixture_digests": {
            "synthetic-workload-fixture": _workload_fixture_digest(label, scenario),
        },
        "dimension_bounds": {"rows": {"minimum": 1, "maximum": 10}},
        "expected_run_ids": [RUN_ID],
        "expected_attempt_ids": list(attempt_ids),
        "fresh_process_requirements": (
            {attempt_id: True for attempt_id in attempt_ids}
            if fresh_process_requirements is None else dict(fresh_process_requirements)
        ),
        "fault_point": fault_point,
        "fault_schedule": "declared-once",
        "fault_injection_confirmation": {
            "required": confirmation_required,
            "method": "declared-injection-evidence",
        },
        "metrics": [{
            "metric_id": METRIC_ID, "unit": METRIC_UNIT, "derivation": METRIC_DERIVATION,
            "aggregation": "raw", "required": True, "denominator": "all-attempts",
            "exclusions": [],
        }],
        "threshold": dict(threshold or THRESHOLD_CLEAN),
        "threshold_rationale": "Bounded local synthetic comparison question",
        "runtime_identity": _host_runtime_identity(),
        "environment_identity": {"platform": "local"},
        "configuration_identity": {"mode": "synthetic-protocol"},
        "resource_bounds": {"max_rows": 10, "max_seconds": 30},
        "artifact_policy_refs": _policy_refs(),
        "scope": "synthetic_local",
        "allowed_exclusions": [],
        "candidate_mechanisms": mechanisms,
        "blocked_pre_attempt_state": {
            "permitted": True,
            "reason": "the frozen protocol permits a blocked pre-attempt state",
        },
    }


def default_attempts(attempt_ids: Sequence[str] = ATTEMPT_IDS) -> Tuple[AttemptPlan, ...]:
    return tuple(
        AttemptPlan(attempt_id=attempt_id, process_id=f"proc-{attempt_id}")
        for attempt_id in attempt_ids
    )


# --------------------------------------------------------------------------- #
# run_protocol: the test-local composer of the frozen public APIs
# --------------------------------------------------------------------------- #
def _child_environment(hash_seed: int) -> dict:
    return {
        **os.environ,
        "PYTHONPATH": f"{SRC_DIR}:{EXPERIMENTS_DIR}",
        "PYTHONHASHSEED": str(hash_seed),
    }


def _run_child(plan: Mapping[str, Any], work_dir: Path, hash_seed: int) -> Mapping[str, Any]:
    """Execute one DECLARED fresh-process attempt and return its typed report."""
    work_dir.mkdir(parents=True, exist_ok=True)
    plan_path = work_dir / "attempt-plan.json"
    plan_path.write_bytes(canonical_bytes(dict(plan)))
    completed = subprocess.run(
        [sys.executable, "-c", _ATTEMPT_PROGRAM, str(plan_path)],
        cwd=str(REPOSITORY_ROOT), env=_child_environment(hash_seed),
        capture_output=True, text=True, timeout=300,
    )
    if completed.returncode != 0:
        raise AssertionError(
            f"the declared fresh-process attempt {plan['attempt_id']} failed:"
            f" exit={completed.returncode} stderr={completed.stderr[-2000:]}"
        )
    lines = [line for line in completed.stdout.splitlines() if line.strip()]
    if not lines:
        raise AssertionError(f"attempt {plan['attempt_id']} produced no report on stdout")
    return json.loads(lines[-1])


def _fault_plan(attempt_id: str, mode: str) -> dict:
    return {
        "fault_id": FAULT_ID,
        "fault_class": FAULT_CLASS,
        "injection_point": ABORT_POINT,
        "event_id": f"event-{attempt_id}",
    }


def run_protocol(
    preregistration: Any,
    bundle_root: Path,
    *,
    work_root: Optional[Path] = None,
    attempts: Optional[Sequence[AttemptPlan]] = None,
    scenario: str = "unchanged_reindex",
    fault_spec: Optional[FaultSpec] = None,
    requests: Optional[Mapping[str, int]] = None,
    hash_seed: int = 0,
    producer_id: str = "gate2-synthetic-producer",
    producer_version: str = "1.0",
    bundle_id: str = "bundle-e2e-1",
) -> ProtocolRun:
    """Compose seal -> workload -> observe -> fault/recovery -> reconcile -> decide.

    -> write -> verify.  ``preregistration`` may be a closed payload mapping (it
    is sealed here) or an already-sealed record.  ``attempts`` defaults to the
    preregistered attempt ids, each executed as its own declared fresh process.

    Test-local by construction: it is not imported by product code, it writes
    only under ``work_root`` and ``bundle_root``, and every step below is a call
    into a frozen public API.
    """
    # ---- 1. seal --------------------------------------------------------- #
    if isinstance(preregistration, SealedPreregistration):
        sealed = preregistration
    else:
        sealed = seal_preregistration(preregistration)
    seal_check = verify_preregistration(sealed)
    payload = sealed.payload

    # ---- 2. build the declared workload ---------------------------------- #
    workload_spec = WorkloadSpec(
        workload_id=f"wl-{payload['preregistration_id']}",
        generator=payload["workload_generator"],
        generator_version=payload["workload_version"],
        seed=payload["seed"],
        scenario=payload["scenario"],
        dimension_bounds=BASE_BOUNDS,
    )
    workload = workload_document(
        build_workload(workload_spec, dict(requests or WORKLOAD_REQUESTS)))

    plans = tuple(default_attempts(tuple(payload["expected_attempt_ids"]))
                  if attempts is None else tuple(attempts))
    if tuple(plan.attempt_id for plan in plans) != tuple(payload["expected_attempt_ids"]):
        raise ValueError("the attempt plan must conserve the preregistered attempt population")

    work_root = Path(work_root) if work_root is not None else (
        Path(bundle_root).parent / (Path(bundle_root).name + "-state"))
    run_id = payload["expected_run_ids"][0]
    fixture_digest = sorted(payload["fixture_digests"].values())[0]

    # ---- 3. observe: one fresh declared process per executed attempt ------ #
    records: list = []
    observations: list = []
    faults: list = []
    assessments: list = []
    children: list = []
    for plan in plans:
        child: Optional[Mapping[str, Any]] = None
        if plan.executes:
            child_plan = {
                "attempt_id": plan.attempt_id,
                "mode": plan.mode,
                "fixture_helper": str(FIXTURE_HELPER),
                "state_root": str(work_root / plan.attempt_id / "state"),
                "index_root": str(work_root / plan.attempt_id / "index"),
                "run_id": run_id,
                **_fault_plan(plan.attempt_id, plan.mode),
            }
            child = _run_child(child_plan, work_root / plan.attempt_id, hash_seed)
            children.append(child)
        records.append(AttemptRecord(
            run_id=run_id, attempt_id=plan.attempt_id, process_id=plan.process_id,
            terminal_state=plan.terminal_state, validity=plan.validity,
        ))

        observed_value: Optional[float] = None
        if child is not None and child["after"]["committed_rows"] is not None:
            observed_value = float(child["after"]["committed_rows"])
        if plan.observation == "observed" and observed_value is None:
            raise AssertionError(
                f"attempt {plan.attempt_id} declared an observed cell but the fresh"
                " process reported no committed rows")
        if plan.observation == "observed":
            observations.append(MetricObservation(
                metric_id=METRIC_ID, unit=METRIC_UNIT, value=observed_value,
                derivation=METRIC_DERIVATION, source_digest=fixture_digest,
                run_id=run_id, attempt_id=plan.attempt_id, evidence_class=None,
                availability=Availability.OBSERVED,
            ))
        else:
            if not plan.reason.strip():
                raise ValueError("a NOT_OBSERVED cell requires a non-blank reason")
            observations.append(MetricObservation(
                metric_id=METRIC_ID, unit=METRIC_UNIT, value=None,
                derivation=METRIC_DERIVATION, source_digest=fixture_digest,
                run_id=run_id, attempt_id=plan.attempt_id, evidence_class=None,
                availability=Availability.NOT_OBSERVED, reason=plan.reason,
            ))

        # ---- 4. faults / recovery, re-derived from the child's real facts -- #
        if child is not None and child["fault_rows"]:
            rows = validate_fault_rows(
                sorted(child["fault_rows"], key=lambda row: row["record_id"]))
            event_row = next(row for row in rows if row["record_kind"] == "FAULT_EVENT")
            record_row = next(row for row in rows if row["record_kind"] == "INJECTION_RECORD")
            assessment_row = next(
                row for row in rows if row["record_kind"] == "RECOVERY_ASSESSMENT")
            event = FaultEvent(
                event_row["event_id"], event_row["fault_id"], event_row["run_id"],
                event_row["attempt_id"], event_row["injection_point"], event_row["confirmed"],
            )
            injection = InjectionRecord(
                record_id=record_row["record_id"], event_id=record_row["event_id"],
                fault_id=record_row["fault_id"], fault_class=record_row["fault_class"],
                injection_point=record_row["injection_point"],
                kind=InjectionKind(record_row["kind"]), confirmed=record_row["confirmed"],
                evidence=record_row["evidence"], reason=record_row["reason"],
            )
            spec = fault_spec if fault_spec is not None else FaultSpec(
                fault_id=FAULT_ID, fault_class=FAULT_CLASS, injection_point=ABORT_POINT,
                schedule="once", restart_boundary=None, repetitions=1,
            )
            # Independent parent-side re-derivation of the child's assessment.
            rederived = evaluate_recovery(
                spec, event, dict(child["before"]), dict(child["after"]), injection=injection)
            if dict(recovery_assessment_document(rederived)) != dict(assessment_row):
                raise AssertionError(
                    f"attempt {plan.attempt_id}: the child's recovery assessment is not"
                    " reproducible from its own observed facts")
            faults.append(event)
            assessments.append(rederived)

    # ---- 5. reconcile attempts ------------------------------------------- #
    accounting = reconcile_attempts(sealed, tuple(records), tuple(observations)).accounting

    # ---- 6. derive the single closed disposition -------------------------- #
    decision = derive_disposition(sealed, accounting, tuple(assessments))

    # ---- 7. write the governed bundle ------------------------------------ #
    source = BundleSource(
        bundle_id=bundle_id,
        preregistration_id=payload["preregistration_id"],
        run_id=run_id,
        attempt_records=tuple(records),
        metric_observations=tuple(observations),
        artifact_refs=(),
        scope=Scope.SYNTHETIC_LOCAL,
        preregistration=sealed,
        workload=workload,
        faults=tuple(faults),
        recovery=tuple(assessments),
        decision=decision,
        producer_id=producer_id,
        producer_version=producer_version,
    )
    write_bundle(source, Path(bundle_root))

    # ---- 8. verify the serialized bytes ---------------------------------- #
    report = verify_bundle(Path(bundle_root))
    return ProtocolRun(
        sealed=sealed,
        seal_check_validity=seal_check.validity,
        workload=workload,
        attempt_records=tuple(records),
        observations=tuple(observations),
        assessments=tuple(assessments),
        faults=tuple(faults),
        accounting=accounting,
        decision=decision,
        bundle_root=Path(bundle_root),
        report=report,
        children=tuple(children),
        derived_bundle_digest=derive_bundle_digest(Path(bundle_root)),
        verified_digest=verified_bundle_digest(Path(bundle_root)),
    )


def _post_hoc_sealed(payload: Mapping[str, Any]) -> SealedPreregistration:
    """TEST-ONLY: model a threshold fixed AFTER the attempts already ran.

    ``seal_preregistration`` correctly refuses a threshold that does not bind a
    numeric preregistered bound, so the only way to present the frozen reducer
    and the independent verifier with a *published* post-hoc threshold is a
    self-consistent record built through the record's own unvalidated
    construction seam -- the same seam ``tests/gate2/unit/test_decision.py`` uses
    for its level-1 and level-2 probes.  The digest is recomputed so the seal
    consistency check cannot be what refuses it.
    """
    mutated = json.loads(canonical_bytes(dict(payload)))
    mutated["threshold"] = {"metric_id": METRIC_ID, "operator": "lte",
                            "value": "not-a-preregistered-number"}
    record = object.__new__(SealedPreregistration)
    object.__setattr__(record, "payload", mutated)
    object.__setattr__(record, "digest", digest_bytes(canonical_bytes(mutated)))
    return record


# --------------------------------------------------------------------------- #
# Read-back helpers (every assertion below reads the bundle back from DISK)
# --------------------------------------------------------------------------- #
def _member_bytes(root: Path, name: str) -> bytes:
    return (Path(root) / name).read_bytes()


def _seven_digests(root: Path) -> dict:
    return {name: digest_bytes(_member_bytes(root, name)) for name in EXPECTED_BUNDLE_PATHS}


def _rows(root: Path, name: str) -> list:
    raw = _member_bytes(root, name)
    return [] if raw == b"" else [json.loads(line) for line in raw.decode("utf-8").splitlines()]


def _codes(report: VerificationReport) -> set:
    return {failure.split(":", 1)[0] for failure in report.failures}


def _scope_values(value: Any) -> list:
    found: list = []
    if isinstance(value, Mapping):
        for key, item in value.items():
            if key == "scope":
                found.append(item)
            found.extend(_scope_values(item))
    elif isinstance(value, (list, tuple)):
        for item in value:
            found.extend(_scope_values(item))
    return found


def _claim_keys_and_strings(value: Any) -> Tuple[list, list]:
    keys: list = []
    strings: list = []
    if isinstance(value, Mapping):
        for key, item in value.items():
            keys.append(str(key))
            keys.extend(_claim_keys_and_strings(item)[0])
            strings.extend(_claim_keys_and_strings(item)[1])
    elif isinstance(value, (list, tuple)):
        for item in value:
            sub_keys, sub_strings = _claim_keys_and_strings(item)
            keys.extend(sub_keys)
            strings.extend(sub_strings)
    elif isinstance(value, str):
        strings.append(value)
    return keys, strings


def _assert_no_adoption_or_infrastructure_claim(root: Path) -> None:
    """Terminal invariant #2: no adoption/promotion/infrastructure claim anywhere."""
    texts = {}
    scope_positions: list = []
    for name in EXPECTED_BUNDLE_PATHS:
        raw = _member_bytes(root, name)
        text = raw.decode("utf-8").lower()
        for token in FORBIDDEN_CLAIM_TOKENS:
            assert token not in text, f"{name}: forbidden claim token {token!r}"
        if name.endswith(".jsonl"):
            value = [json.loads(line) for line in raw.decode("utf-8").splitlines()] if raw else []
        else:
            value = json.loads(raw.decode("utf-8"))
        texts[name] = value
        scope_positions.extend(_scope_values(value))
    for name, value in texts.items():
        keys, _strings = _claim_keys_and_strings(value)
        leaked = sorted({key.lower() for key in keys} & FORBIDDEN_CLAIM_KEYS)
        assert leaked == [], f"{name}: forbidden claim keys {leaked}"
    # every structural scope value anywhere is the exact closed literal
    assert scope_positions, "no structural scope position was serialized"
    assert set(scope_positions) == {"synthetic_local"}, sorted(set(scope_positions))
    for name in ("preregistration.json", "workload.json", "bundle.json"):
        assert _scope_values(texts[name]), f"{name}: missing structural scope position"
    # the frozen report type has no adoption/export/promotion field to set
    assert {field.name for field in
            VerificationReport.__dataclass_fields__.values()} == {
        "valid", "protocol_validity", "recomputed_disposition",
        "eligible_candidate_id", "failures",
    }
    assert "ADOPTED" not in {member.value for member in Disposition}


def _assert_lineage_from_disk(root: Path, expected_ids: Sequence[str],
                              expected_states: Mapping[str, str],
                              expected_validity: Mapping[str, str]) -> list:
    """Attempt/failure lineage conservation, recomputed from the serialized rows."""
    rows = _rows(root, "attempts.jsonl")
    assert rows, "attempts.jsonl must never be empty in a published bundle"
    assert all(row["record_kind"] == "ATTEMPT" for row in rows)
    attempt_ids = [row["attempt_id"] for row in rows]
    assert len(attempt_ids) == len(set(attempt_ids)) == len(expected_ids)
    assert set(attempt_ids) == set(expected_ids)
    assert attempt_ids == sorted(attempt_ids), "rows must be canonically ordered"
    for row in rows:
        assert row["terminal_state"] in TERMINAL_VALUES
        assert row["validity"] in VALIDITY_VALUES
        assert row["terminal_state"] == expected_states[row["attempt_id"]]
        assert row["validity"] == expected_validity[row["attempt_id"]]
    return rows


# =========================================================================== #
# Node 1 -- MANDATORY POSITIVE CONTROL
# =========================================================================== #
def test_end_to_end_valid_clean_negative_bundle_is_reproducible(tmp_path):
    """Two independent run/roots are byte-identical and the verifier ACCEPTS.

    Falsifier: an always-refusing verifier, a non-canonical serializer, or any
    live pid/temp path/iteration-order dependence in a written byte.
    """
    payload = preregistration_payload(label="clean", threshold=THRESHOLD_CLEAN)
    first = run_protocol(payload, tmp_path / "first", work_root=tmp_path / "first-state",
                         hash_seed=0)
    second = run_protocol(payload, tmp_path / "second", work_root=tmp_path / "second-state",
                          hash_seed=1)

    # -- the acceptance positive control ----------------------------------- #
    assert first.report.valid is True, first.report.failures
    assert first.report.failures == ()
    assert first.report.protocol_validity is ProtocolValidity.VALID
    assert first.report.recomputed_disposition is Disposition.NO_DEFICIT_OBSERVED
    assert first.report.eligible_candidate_id is None
    assert first.decision.disposition is Disposition.NO_DEFICIT_OBSERVED
    assert first.seal_check_validity is ProtocolValidity.VALID
    assert second.report.valid is True, second.report.failures

    # -- determinism: the seven files, byte for byte, across roots/seeds ---- #
    assert sorted(path.name for path in Path(first.bundle_root).iterdir()) == \
        sorted(EXPECTED_BUNDLE_PATHS)
    for name in EXPECTED_BUNDLE_PATHS:
        assert _member_bytes(first.bundle_root, name) == _member_bytes(second.bundle_root, name), name
    assert _seven_digests(first.bundle_root) == _seven_digests(second.bundle_root)
    assert first.derived_bundle_digest == second.derived_bundle_digest
    assert first.verified_digest == second.derived_bundle_digest
    assert first.report == second.report

    # the manifest stores no digest of itself (D-L-6)
    manifest = json.loads(_member_bytes(first.bundle_root, "bundle.json").decode("utf-8"))
    assert not ({"digest", "record_digest", "manifest_digest", "bundle_digest", "self_digest"}
                & set(manifest))

    # no temporary path leaked into a durable artifact
    for name in EXPECTED_BUNDLE_PATHS:
        assert str(tmp_path) not in _member_bytes(first.bundle_root, name).decode("utf-8"), name

    # -- exact attempt-id lineage, read back from disk ---------------------- #
    rows = _assert_lineage_from_disk(
        first.bundle_root, ATTEMPT_IDS,
        {attempt_id: "COMPLETED" for attempt_id in ATTEMPT_IDS},
        {attempt_id: "VALID" for attempt_id in ATTEMPT_IDS},
    )
    assert [row["attempt_id"] for row in rows] == list(ATTEMPT_IDS)
    assert [row["process_id"] for row in rows] == list(PROCESS_IDS)
    cells = _rows(first.bundle_root, "observations.jsonl")
    assert {row["attempt_id"] for row in cells} == set(ATTEMPT_IDS)
    assert all(row["availability"] == "OBSERVED" for row in cells)
    assert {row["value"] for row in cells} == {2.0}

    # -- the declared workload really drove the observed run ---------------- #
    assert first.workload["identity_digest"] == \
        payload["fixture_digests"]["synthetic-workload-fixture"]
    assert first.workload["generation"]["committed_rows"] == 2
    assert first.workload["sources"] and len(first.workload["sources"]) == 2
    assert {child["after"]["committed_rows"] for child in first.children} == {2}
    assert {child["after"]["query_available"] for child in first.children} == {True}

    _assert_no_adoption_or_infrastructure_claim(first.bundle_root)


# =========================================================================== #
# Node 2 -- three fresh attempts can only reach LATER-EVALUATION eligibility
# =========================================================================== #
def test_three_fresh_process_attempts_can_only_reach_later_evaluation_eligibility(tmp_path):
    """Best reachable disposition is ELIGIBLE_FOR_LATER_EVALUATION, never adoption.

    Falsifier: an always-refusing verifier (no eligible outcome is reachable at
    all), or any artifact field asserting a mechanism was adopted/implemented/
    enabled/promoted rather than merely eligible for a later evaluation.
    """
    assert boundary_direction("lte") == boundary_direction(THRESHOLD_CROSSED["operator"])
    payload = preregistration_payload(
        label="eligible",
        scenario="failed_write",
        threshold=THRESHOLD_CROSSED,
        fault_point=ABORT_POINT,
        confirmation_required=True,
    )
    run = run_protocol(
        payload, tmp_path / "eligible", work_root=tmp_path / "eligible-state",
        attempts=(
            AttemptPlan("attempt-1", "proc-attempt-1", mode="injected"),
            AttemptPlan("attempt-2", "proc-attempt-2", mode="injected"),
            AttemptPlan("attempt-3", "proc-attempt-3", mode="injected"),
        ),
        fault_spec=FaultSpec(
            fault_id=FAULT_ID, fault_class=FAULT_CLASS, injection_point=ABORT_POINT,
            schedule="once", restart_boundary=None, repetitions=1),
    )

    # -- fresh-process evidence (three distinct declared fresh processes) --- #
    assert len(run.children) == 3
    assert len({child["pid"] for child in run.children}) == 3
    assert all(child["pid"] != os.getpid() for child in run.children)
    assert all(child["ppid"] == os.getpid() for child in run.children)
    assert len({record.process_id for record in run.attempt_records}) == 3

    # -- all three attempts genuinely crossed the SAME declared direction --- #
    directions = {boundary_direction(payload["threshold"]["operator"])}
    assert len(directions) == 1
    assert {child["after"]["committed_rows"] for child in run.children} == {2}
    assert all(2.0 > payload["threshold"]["value"] for _ in run.children)
    assert {assessment.observed_fault_point for assessment in run.assessments} == {ABORT_POINT}
    assert all(assessment.injection_confirmed for assessment in run.assessments)
    assert all(assessment.invariant_preserved for assessment in run.assessments)

    # -- the best reachable terminal --------------------------------------- #
    assert run.decision.disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert run.decision.eligible_candidate_id == MECHANISM_ID
    assert set(run.decision.supporting_attempt_ids) == set(ATTEMPT_IDS)
    assert run.report.valid is True, run.report.failures
    assert run.report.recomputed_disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    assert run.report.eligible_candidate_id == MECHANISM_ID

    # -- eligibility is NOT adoption --------------------------------------- #
    _assert_no_adoption_or_infrastructure_claim(run.bundle_root)
    decision_row = json.loads(_member_bytes(run.bundle_root, "decision.json").decode("utf-8"))
    assert set(decision_row) == set(DECISION_DOCUMENT_FIELDS)
    assert decision_row["disposition"] == "ELIGIBLE_FOR_LATER_EVALUATION"
    assert decision_row["eligible_candidate_id"] == MECHANISM_ID
    assert not ({"adopted", "approved", "implemented", "enabled", "promoted",
                 "production_ready"} & set(decision_row))
    assert "ELIGIBLE_FOR_LATER_EVALUATION" in {member.value for member in Disposition}
    assert "ADOPTED" not in {member.value for member in Disposition}
    for name in EXPECTED_BUNDLE_PATHS:
        text = _member_bytes(run.bundle_root, name).decode("utf-8")
        for token in ("adopt", "promot", "implemented", "enabled"):
            assert token not in text.lower(), (name, token)


# =========================================================================== #
# Node 3 -- invalid / incomplete attempts never become a clean negative
# =========================================================================== #
def test_invalid_or_incomplete_end_to_end_attempt_never_becomes_clean_negative(tmp_path):
    """INVALID_PROTOCOL for drift/post-hoc/wrong-point/harness-failure; INSUFFICIENT
    EVIDENCE for a missing REQUIRED observation; an unconfirmed injection is never
    scored as an observed fault.  NEITHER may become NO_DEFICIT_OBSERVED.

    Falsifier: a reducer/verifier that maps any of these six arrangements onto
    NO_DEFICIT_OBSERVED, or that scores an unconfirmed injection as observed.
    """
    leg_summary = {}

    # -- (a) declared fresh-process IDENTITY DRIFT: two attempts share one ---- #
    # declared fresh-process identity, so neither can be a decisive independent
    # attempt.  The boundary direction here is the CLEAN one, so a run that
    # ignored identity would claim NO_DEFICIT_OBSERVED.
    drift = run_protocol(
        preregistration_payload(label="drift", threshold=THRESHOLD_CLEAN),
        tmp_path / "drift", work_root=tmp_path / "drift-state",
        attempts=(
            AttemptPlan("attempt-1", "proc-shared", mode="plain"),
            AttemptPlan("attempt-2", "proc-shared", mode="plain"),
            AttemptPlan("attempt-3", "proc-attempt-3", mode="plain"),
        ),
    )
    assert drift.decision.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert drift.decision.reasons[0].startswith("INSUFFICIENT_INDEPENDENCE")
    assert drift.report.recomputed_disposition is Disposition.INVALID_PROTOCOL
    assert "CLAIMED_VALIDITY_DIFFERS_FROM_RECOMPUTATION" in _codes(drift.report)
    assert drift.decision.disposition is not Disposition.NO_DEFICIT_OBSERVED
    assert drift.report.recomputed_disposition is not Disposition.NO_DEFICIT_OBSERVED
    leg_summary["identity_drift"] = (
        "producer INSUFFICIENT_EVIDENCE / verifier INVALID_PROTOCOL")

    # -- (b) POST-HOC THRESHOLD: the sealed boundary binds no numeric bound --- #
    post_hoc = run_protocol(
        _post_hoc_sealed(preregistration_payload(label="posthoc", threshold=THRESHOLD_CLEAN)),
        tmp_path / "posthoc", work_root=tmp_path / "posthoc-state",
    )
    assert post_hoc.seal_check_validity is ProtocolValidity.INVALID
    assert post_hoc.decision.disposition is Disposition.INVALID_PROTOCOL
    assert post_hoc.decision.reasons[0].startswith("INVALID_POSTHOC_THRESHOLD")
    assert post_hoc.report.recomputed_disposition is Disposition.INVALID_PROTOCOL
    assert "INVALID_POSTHOC_THRESHOLD" in _codes(post_hoc.report)
    assert post_hoc.report.recomputed_disposition is not Disposition.NO_DEFICIT_OBSERVED
    leg_summary["post_hoc_threshold"] = "INVALID_POSTHOC_THRESHOLD / INVALID_PROTOCOL"

    # -- (c) WRONG FAULT POINT: a real injection at a point the preregistration
    #        did not declare ------------------------------------------------ #
    wrong_point = run_protocol(
        preregistration_payload(
            label="wrongpoint", scenario="failed_write", threshold=THRESHOLD_CLEAN,
            fault_point=OTHER_POINT, confirmation_required=True),
        tmp_path / "wrongpoint", work_root=tmp_path / "wrongpoint-state",
        attempts=(
            AttemptPlan("attempt-1", "proc-attempt-1", mode="injected"),
            AttemptPlan("attempt-2", "proc-attempt-2", mode="injected"),
            AttemptPlan("attempt-3", "proc-attempt-3", mode="injected"),
        ),
    )
    assert {assessment.observed_fault_point for assessment in wrong_point.assessments} == {ABORT_POINT}
    assert wrong_point.decision.disposition is Disposition.INVALID_PROTOCOL
    assert wrong_point.decision.reasons[0].startswith("INVALID_WRONG_FAULT_POINT")
    assert wrong_point.report.recomputed_disposition is Disposition.INVALID_PROTOCOL
    assert "INVALID_WRONG_FAULT_POINT" in _codes(wrong_point.report)
    assert wrong_point.report.recomputed_disposition is not Disposition.NO_DEFICIT_OBSERVED
    leg_summary["wrong_fault_point"] = "INVALID_WRONG_FAULT_POINT / INVALID_PROTOCOL"

    # -- (d) HARNESS FAILURE: the declared point was never proven to execute -- #
    harness_failure = run_protocol(
        preregistration_payload(
            label="harness", scenario="failed_write", threshold=THRESHOLD_CLEAN,
            fault_point=ABORT_POINT, confirmation_required=True),
        tmp_path / "harness", work_root=tmp_path / "harness-state",
        attempts=(
            AttemptPlan("attempt-1", "proc-attempt-1", mode="harness_failure"),
            AttemptPlan("attempt-2", "proc-attempt-2", mode="harness_failure"),
            AttemptPlan("attempt-3", "proc-attempt-3", mode="harness_failure"),
        ),
    )
    assert all(assessment.harness_failed for assessment in harness_failure.assessments)
    assert harness_failure.decision.disposition is Disposition.INVALID_PROTOCOL
    assert harness_failure.decision.reasons[0].startswith("INVALID_HARNESS_MALFUNCTION")
    assert harness_failure.report.recomputed_disposition is Disposition.INVALID_PROTOCOL
    assert "INVALID_HARNESS_MALFUNCTION" in _codes(harness_failure.report)
    assert harness_failure.report.recomputed_disposition is not Disposition.NO_DEFICIT_OBSERVED
    leg_summary["harness_failure"] = "INVALID_HARNESS_MALFUNCTION / INVALID_PROTOCOL"

    # -- (d2) the same harness-failure event really is at the reserved marker - #
    harness_rows = _rows(harness_failure.bundle_root, "fault_recovery.jsonl")
    event_rows = [row for row in harness_rows if row["record_kind"] == "FAULT_EVENT"]
    assert event_rows
    assert {row["injection_point"] for row in event_rows} == {HARNESS_FAILED_INJECTION_POINT}
    assert all(row["confirmed"] is False for row in event_rows)
    assert all(row["injection_confirmed"] is False for row in harness_rows
               if row["record_kind"] == "RECOVERY_ASSESSMENT")

    # -- (e) a missing REQUIRED observation is an honest omission ----------- #
    # The canonical representation of "required observation missing" is a
    # reasoned NOT_OBSERVED cell on an OMITTED attempt: the attempt is retained,
    # the omission is explicit, and BOTH reducers agree on INSUFFICIENT_EVIDENCE.
    incomplete = run_protocol(
        preregistration_payload(label="incomplete", threshold=THRESHOLD_CLEAN),
        tmp_path / "incomplete", work_root=tmp_path / "incomplete-state",
        attempts=(
            AttemptPlan("attempt-1", "proc-attempt-1", mode="plain"),
            AttemptPlan("attempt-2", "proc-attempt-2", mode="plain"),
            AttemptPlan("attempt-3", "proc-attempt-3", mode="omitted",
                        terminal_state=AttemptTerminalState.OMITTED,
                        observation="not_observed",
                        reason="the required synthetic observation was not obtained"),
        ),
    )
    assert incomplete.decision.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert incomplete.decision.disposition is not Disposition.NO_DEFICIT_OBSERVED
    assert incomplete.report.recomputed_disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert incomplete.report.recomputed_disposition is not Disposition.NO_DEFICIT_OBSERVED
    omitted_rows = _rows(incomplete.bundle_root, "observations.jsonl")
    omitted_cell = next(row for row in omitted_rows if row["attempt_id"] == "attempt-3")
    assert omitted_cell["availability"] == "NOT_OBSERVED"
    assert omitted_cell["value"] is None and omitted_cell["reason"].strip()
    leg_summary["missing_required_observation"] = "INSUFFICIENT_EVIDENCE"

    # the producer refuses a *dropped* required cell outright, which is exactly
    # why the reasoned NOT_OBSERVED cell above is the canonical representation
    with pytest.raises(AccountingError):
        reconcile_attempts(
            incomplete.sealed,
            incomplete.attempt_records,
            tuple(row for row in incomplete.observations if row.attempt_id != "attempt-3"),
        )
    # -- (f) an UNCONFIRMED injection is never an observed fault ------------ #
    unconfirmed = run_protocol(
        preregistration_payload(
            label="unconfirmed", scenario="failed_write", threshold=THRESHOLD_CLEAN,
            fault_point=ABORT_POINT, confirmation_required=True),
        tmp_path / "unconfirmed", work_root=tmp_path / "unconfirmed-state",
        attempts=(
            AttemptPlan("attempt-1", "proc-attempt-1", mode="unconfirmed"),
            AttemptPlan("attempt-2", "proc-attempt-2", mode="unconfirmed"),
            AttemptPlan("attempt-3", "proc-attempt-3", mode="unconfirmed"),
        ),
    )
    assert all(assessment.injection_confirmed is False for assessment in unconfirmed.assessments)
    assert all(assessment.availability is Availability.NOT_OBSERVED
               for assessment in unconfirmed.assessments)
    assert all(assessment.predicate_results == () for assessment in unconfirmed.assessments)
    assert all(assessment.observed_fault_point is None for assessment in unconfirmed.assessments)
    assert unconfirmed.decision.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert unconfirmed.decision.disposition is not Disposition.NO_DEFICIT_OBSERVED
    assert unconfirmed.report.recomputed_disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert "RECOVERY_NOT_OBSERVED" in _codes(unconfirmed.report)
    assessment_rows = [row for row in _rows(unconfirmed.bundle_root, "fault_recovery.jsonl")
                       if row["record_kind"] == "RECOVERY_ASSESSMENT"]
    assert assessment_rows
    for row in assessment_rows:
        assert row["injection_confirmed"] is False
        assert row["availability"] == "NOT_OBSERVED"
        assert row["observed_fault_point"] is None
        assert row["predicate_results"] == []
    leg_summary["unconfirmed_injection"] = "INSUFFICIENT_EVIDENCE, never an observed fault"

    # -- (g) no arrangement above became a clean negative ------------------- #
    for label, run in (("identity_drift", drift), ("post_hoc_threshold", post_hoc),
                       ("wrong_fault_point", wrong_point), ("harness_failure", harness_failure),
                       ("missing_required_observation", incomplete),
                       ("unconfirmed_injection", unconfirmed)):
        assert run.report.recomputed_disposition is not Disposition.NO_DEFICIT_OBSERVED, label
        assert run.decision.disposition is not Disposition.NO_DEFICIT_OBSERVED, label
        decision_row = json.loads(
            _member_bytes(run.bundle_root, "decision.json").decode("utf-8"))
        assert decision_row["disposition"] != "NO_DEFICIT_OBSERVED", label
        _assert_no_adoption_or_infrastructure_claim(run.bundle_root)
    assert len(leg_summary) == 6


# =========================================================================== #
# Node 3b -- FINDING F1 aligned behaviour (mandatory; was the stale xfail pin)
# =========================================================================== #
def test_completed_attempt_with_an_honest_not_observed_required_cell_is_insufficient(tmp_path):
    """The COMPLETED counterpart of node 3(e): honest omission, not protocol invalidity.

    FINDING F1, now FIXED: this node was a non-strict xfail reporting the
    producer/verifier divergence.  It is now a MANDATORY assertion of the aligned
    behaviour -- the same treatment the stale DEF-4 pin received.  The producer
    reading is pinned by
    tests/gate2/unit/test_decision.py::test_required_not_observed_and_invalid_attempt_cannot_be_negative:
    for a COMPLETED attempt whose REQUIRED cell is an honest, reasoned
    NOT_OBSERVED row, the attempt stays VALID, the protocol stays VALID, and the
    disposition is INSUFFICIENT_EVIDENCE.  verify.py must recompute exactly that
    instead of deriving the attempt INVALID and returning INVALID_PROTOCOL.
    """
    run = run_protocol(
        preregistration_payload(label="completedomission", threshold=THRESHOLD_CLEAN),
        tmp_path / "completedomission", work_root=tmp_path / "completedomission-state",
        attempts=(
            AttemptPlan("attempt-1", "proc-attempt-1", mode="plain"),
            AttemptPlan("attempt-2", "proc-attempt-2", mode="plain"),
            AttemptPlan("attempt-3", "proc-attempt-3", mode="plain",
                        observation="not_observed",
                        reason="the required synthetic observation was not obtained"),
        ),
    )
    cell = next(row for row in _rows(run.bundle_root, "observations.jsonl")
                if row["attempt_id"] == "attempt-3")
    assert cell["availability"] == "NOT_OBSERVED" and cell["value"] is None
    # the attempt is retained and still declared VALID: honest omission is an
    # availability status, not a validity defect
    attempt_row = next(row for row in _rows(run.bundle_root, "attempts.jsonl")
                       if row["attempt_id"] == "attempt-3")
    assert attempt_row["terminal_state"] == "COMPLETED"
    assert attempt_row["validity"] == "VALID"
    assert run.decision.disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert run.report.recomputed_disposition is Disposition.INSUFFICIENT_EVIDENCE
    assert run.report.recomputed_disposition is not Disposition.NO_DEFICIT_OBSERVED
    assert run.report.protocol_validity is ProtocolValidity.VALID
    assert run.report.recomputed_disposition is not Disposition.INVALID_PROTOCOL
    assert run.report.valid is True, run.report.failures


# =========================================================================== #
# Node 4 -- every attempt and failure remains in the bundle
# =========================================================================== #
def test_every_attempt_and_failure_remains_in_bundle(tmp_path):
    """Every preregistered attempt id appears exactly once with its terminal state,
    and failed/invalid/omitted attempts are RETAINED -- proven by reading the
    serialized bundle back from disk, not from in-memory state.

    Falsifier: a producer that drops a failed or omitted attempt, or that lets a
    repeated run lose a row.
    """
    payload = preregistration_payload(
        label="lineage", scenario="failed_write", threshold=THRESHOLD_CLEAN,
        fault_point=ABORT_POINT)
    plans = (
        AttemptPlan("attempt-1", "proc-attempt-1", mode="plain"),
        AttemptPlan("attempt-2", "proc-attempt-2", mode="failed",
                    terminal_state=AttemptTerminalState.FAILED,
                    validity=ProtocolValidity.INVALID,
                    observation="not_observed",
                    reason="the declared synthetic append aborted before any committed row"),
        AttemptPlan("attempt-3", "proc-attempt-3", mode="omitted",
                    terminal_state=AttemptTerminalState.OMITTED,
                    validity=ProtocolValidity.INVALID,
                    observation="not_observed",
                    reason="the declared third attempt was omitted by the protocol"),
    )
    expected_states = {plan.attempt_id: plan.terminal_state.value for plan in plans}
    expected_validity = {plan.attempt_id: plan.validity.value for plan in plans}

    first = run_protocol(payload, tmp_path / "lineage", work_root=tmp_path / "lineage-state",
                         attempts=plans)
    # the failed attempt genuinely failed in its own fresh process
    failed_child = next(child for child in first.children if child["attempt_id"] == "attempt-2")
    assert failed_child["aborted"] == 1
    assert failed_child["after"]["committed_rows"] == 0

    # -- lineage, read back from disk -------------------------------------- #
    rows = _assert_lineage_from_disk(first.bundle_root, ATTEMPT_IDS,
                                     expected_states, expected_validity)
    assert {row["terminal_state"] for row in rows} == {"COMPLETED", "FAILED", "OMITTED"}
    cells = {row["attempt_id"]: row for row in _rows(first.bundle_root, "observations.jsonl")}
    assert set(cells) == set(ATTEMPT_IDS)
    assert cells["attempt-1"]["availability"] == "OBSERVED"
    for attempt_id in ("attempt-2", "attempt-3"):
        assert cells[attempt_id]["availability"] == "NOT_OBSERVED"
        assert cells[attempt_id]["value"] is None
        assert cells[attempt_id]["reason"].strip()
    # the terminal run-level classification is INVALID_PROTOCOL, so no artifact
    # rescues the retained failures into an outcome claim
    assert first.decision.disposition is Disposition.INVALID_PROTOCOL
    assert first.report.recomputed_disposition is Disposition.INVALID_PROTOCOL
    assert first.report.protocol_validity is ProtocolValidity.INVALID
    assert first.report.valid is True, first.report.failures
    assert first.report.recomputed_disposition is not Disposition.NO_DEFICIT_OBSERVED

    # -- terminal invariant #1: lineage conserved across a REPEATED run ---- #
    repeated = run_protocol(payload, tmp_path / "lineage-repeat",
                            work_root=tmp_path / "lineage-repeat-state",
                            attempts=plans, hash_seed=1)
    repeated_rows = _assert_lineage_from_disk(repeated.bundle_root, ATTEMPT_IDS,
                                              expected_states, expected_validity)
    assert repeated_rows == rows, "a repeated run must conserve the exact failure lineage"
    assert _member_bytes(repeated.bundle_root, "attempts.jsonl") == \
        _member_bytes(first.bundle_root, "attempts.jsonl")
    assert _member_bytes(repeated.bundle_root, "observations.jsonl") == \
        _member_bytes(first.bundle_root, "observations.jsonl")
    assert repeated.derived_bundle_digest == first.derived_bundle_digest
    assert repeated.report == first.report

    _assert_no_adoption_or_infrastructure_claim(first.bundle_root)


# =========================================================================== #
# Terminal invariant #2, stated once over every artifact this module produces
# =========================================================================== #
def test_no_adoption_or_infrastructure_claim_leaks_into_any_produced_artifact(tmp_path):
    """Scan serialized bytes for adoption/promotion/infrastructure claims: none.

    Falsifier: any produced artifact asserting a mechanism was adopted,
    implemented, enabled, promoted, or served by redis/kafka/an ann-service.
    """
    eligible = run_protocol(
        preregistration_payload(
            label="invariant", scenario="failed_write", threshold=THRESHOLD_CROSSED,
            fault_point=ABORT_POINT, confirmation_required=True),
        tmp_path / "invariant", work_root=tmp_path / "invariant-state",
        attempts=(
            AttemptPlan("attempt-1", "proc-attempt-1", mode="injected"),
            AttemptPlan("attempt-2", "proc-attempt-2", mode="injected"),
            AttemptPlan("attempt-3", "proc-attempt-3", mode="injected"),
        ),
    )
    assert eligible.report.recomputed_disposition is Disposition.ELIGIBLE_FOR_LATER_EVALUATION
    _assert_no_adoption_or_infrastructure_claim(eligible.bundle_root)
    # the scope is the exact closed literal in every structural position
    for name in EXPECTED_BUNDLE_PATHS:
        raw = _member_bytes(eligible.bundle_root, name)
        assert b"production" not in raw
        assert b"archive" not in raw
    manifest = json.loads(_member_bytes(eligible.bundle_root, "bundle.json").decode("utf-8"))
    assert manifest["scope"] == "synthetic_local"
    assert {entry["path"] for entry in manifest["artifacts"]} == set(EXPECTED_BUNDLE_PATHS[:-1])
    assert manifest["run_id"] == RUN_ID
    assert manifest["preregistration_id"] == eligible.sealed.payload["preregistration_id"]
