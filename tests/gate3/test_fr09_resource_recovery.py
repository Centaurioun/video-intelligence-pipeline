"""FR-09 RED module: resource consistency, whole-suite timing, lease ownership, stale-owner recovery.

Lane: R09-fr09-resource-recovery (kind RED, tests only).
EXACT BASE SHA: 1ef3d1c81d42cb9a1600b5b77bac6c758be12331

Authority (SELECTED_CANDIDATE_EXECUTION_CONTRACT.md 4/FR-09):
  Required result: resource consistency is recomputed; authoritative timing covers whole suite
  including final phase; lease records ownership/attempt and bounded stale-owner recovery while
  preserving concurrency=1.
  Acceptance: inconsistent resource evidence blocks; ceiling violations become negative evidence;
  live lease blocks; dead stale owner recovers deterministically.

Observed base-SHA defect points (read-only):
  src/gate3/receipt.py:38  -- the resource gate reads ONLY res.get('resource_failure'); every
                              observed_* / configured_concurrency / ceilings value is ignored, so
                              wall=9999, disk=9000, resource_failure=None is accepted as claimable
                              on an otherwise honest chain.
  src/gate3/lease.py:14-18 -- the lock file is created EMPTY; there is no pid/owner/attempt, and a
                              pre-existing lock raises RuntimeError('lease held') unconditionally,
                              so a provably dead owner is never recovered.
  src/gate3/lease.py:27-34 -- evidence() records a wall clock that is only 'completed' after
                              release and records no phase/whole-suite completion fact;
                              scripts/run-gate3-suite.sh:26 closes the authoritative artifact before
                              phase C runs at :30. The runner is a single-writer artifact owned by
                              FR-08/root (R-02.a), so the same gap is expressed here at the public
                              Lease API level.

INTERFACE_ASSUMED markers (recorded in the lane memo section 9):
  IA-1 receipt.build_receipt outcome fields: evidence_errors (list[str]), m3_blocked_by
       (str | None), m3_would_be_claimable (bool). These are public dict keys today
       (receipt.py:43) and are asserted, not invented.
  IA-2 the recomputed resource failure carries at least one error code whose text names the
       RESOURCE evidence surface plus its failure mode (INCONSISTENT / CONTRADICT / CEILING).
       This module matches case-insensitively so GREEN may choose the exact code string.
  IA-3 the declared failure for a ceiling overage names the ceiling it violated (WALL / DISK /
       CONCURRENCY) -- the names already used by lease.evidence() today.
  IA-4 the lease lock is a JSON object carrying owner_pid (int) and attempt_id (str), and at least
       one of run_id/acquired_at. GREEN may nest these; this module searches the whole object.
  IA-5 Lease.evidence() gains owner_pid / attempt_id / lock_path attribution plus a whole-suite
       completion fact, named here 'suite_completed' (bool) with a 'phases' list.
  IA-6 Lease(..., attempt_id=..., run_id=...) keyword support and phase_enter/phase_exit tracking.
  IA-7 receipt.build_receipt's persisted-json hook stays named gate3.receipt.load_persisted_json.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import tempfile
import time
import unittest
from unittest import mock

from gate3.lease import (
    DISK_CEILING_MIB,
    MAX_CONCURRENCY,
    WALL_CLOCK_CEILING_SECONDS,
    Lease,
)
from gate3.runmanifest import build_module_execution_records, build_run_manifest
from gate3.receipt import build_receipt, measurement_record

#: The executed-module inventory the authoritative runner persists (`scripts/run-gate3-suite.sh:8`
#: runs exactly `p.stem for p in tests/gate3/test_*.py`).  Task 20 / FR-07 derives completeness and
#: success from the persisted per-module execution records, so an honest chain must carry them.
_EXECUTED_MODULES = sorted(
    p.stem
    for p in (pathlib.Path(__file__).resolve().parents[2] / "tests" / "gate3").glob("test_*.py")
)

_DSH_INCONSISTENT = re.compile(r"RESOURCE.*(INCONSIST|CONTRADICT|CEILING)", re.IGNORECASE)
_DSH_WALL = re.compile(r"WALL.*(EXCEED|CEIL|VIOLAT)", re.IGNORECASE)
_DSH_DISK = re.compile(r"DISK.*(EXCEED|CEIL|VIOLAT)", re.IGNORECASE)
_DSH_CONCURRENCY = re.compile(r"CONCURREN.*(EXCEED|CEIL|VIOLAT)", re.IGNORECASE)


def _lock_path() -> pathlib.Path:
    return pathlib.Path(tempfile.gettempdir()) / "gate3-heavy-lease.lock"


def _lock_candidates():
    """Every path a run could leave a gate3 lease lock under."""
    out = [_lock_path(), pathlib.Path("/tmp") / "gate3-heavy-lease.lock"]
    for root in (tempfile.gettempdir(), "/tmp"):
        try:
            out.extend(sorted(pathlib.Path(root).glob("gate3-heavy-lease*")))
        except OSError:
            pass
    return {p for p in out}


def _remove_stray_locks() -> None:
    """Safety net: never leave a real gate3 lease lock behind."""
    for path in _lock_candidates():
        try:
            if path.is_file():
                path.unlink()
        except OSError:
            pass


def _pid_is_provably_dead(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    except OSError:
        return False
    return False


def _nonexistent_pid() -> int:
    """Reserve a pid number that is provably not a live process on this host."""
    pid = os.fork()
    if pid == 0:
        os._exit(7)
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass
    if _pid_is_provably_dead(pid):
        return pid
    see = pathlib.Path(f"/proc/{pid}/stat")
    if see.is_file():
        return 0
    pathlib.Path("/proc/self/stat").read_bytes()
    live = set()
    for entry in pathlib.Path("/proc").iterdir():
        name = entry.name
        if name.isdigit():
            live.add(int(name))
    for candidate in range(4194303, 4194303 - 4096, -1):
        if candidate not in live:
            return candidate
    raise RuntimeError("could not reserve a nonexistent pid")


def _find_key(obj, key):
    """Return the first value for *key* anywhere in a nested JSON container."""
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for value in obj.values():
            found = _find_key(value, key)
            if found is not None:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = _find_key(value, key)
            if found is not None:
                return found
    return None


def _looks_like_lock_record(record, attempt_id: str) -> bool:
    return (
        isinstance(record, dict)
        and isinstance(_find_key(record, "owner_pid"), int)
        and _find_key(record, "attempt_id") == attempt_id
    )


def _lease_lock_path(lease) -> pathlib.Path | None:
    """Where does this lease actually keep its lock? Prefer its own public evidence."""
    try:
        with lease:
            ev = lease.evidence()
        found = _find_key(ev, "lock_path")
        if isinstance(found, str) and found:
            return pathlib.Path(found)
    except Exception:
        pass
    for attr in ("lock_path", "_lock_path", "lock_file"):
        found = getattr(lease, attr, None)
        if isinstance(found, str) and found:
            return pathlib.Path(found)
        if isinstance(found, pathlib.Path):
            return found
    return _lock_path()


def _attempt_lease(test, **kwargs) -> Lease:
    """Construct a Lease that records ownership/attempt identity (FR-09 required interface)."""
    try:
        return Lease(**kwargs)
    except TypeError as exc:
        test.fail(f"lease API does not accept ownership/attempt identity: {exc!r}")


def _seed_stale_lock(target: pathlib.Path, *, pid: int, attempt_id: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(
            {
                "owner_pid": pid,
                "attempt_id": attempt_id,
                "run_id": "dead-run",
                "acquired_at": time.time() - WALL_CLOCK_CEILING_SECONDS * 10,
            }
        )
    )


def _policy_ceilings() -> dict:
    return {
        "wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS,
        "disk_mib": DISK_CEILING_MIB,
        "concurrency": MAX_CONCURRENCY,
    }


def _resource_record(*, wall, disk, children, configured=None, failure=None, ceilings=None) -> dict:
    """A structurally complete lease-evidence-shaped resource record."""
    return {
        "observed_wall_clock_seconds": wall,
        "observed_peak_disk_mib": disk,
        "observed_max_heavy_children": children,
        "configured_concurrency": MAX_CONCURRENCY if configured is None else configured,
        "ceilings": _policy_ceilings() if ceilings is None else ceilings,
        "resource_failure": failure,
    }


def _measured_resource(evidence_dir, phase="B") -> dict:
    """Take a real, honest resource record from the canonical producer (a released Lease)."""
    lease = Lease(evidence_dir=evidence_dir, watched_dir=evidence_dir)
    with lease:
        try:
            lease.phase_enter(phase)
            lease.phase_exit(phase)
        except AttributeError:
            pass
        lease.sample_disk()
    return lease.evidence()


def _honest_chain(scratch) -> dict:
    """Build an otherwise honest receipt chain; return its build_receipt kwargs."""
    from gate3.container import parse_iso_bmff_timing
    from gate3.discriminating import REPORT_NAME, build_discriminating_report
    from gate3.fixturegen import generate_fixture
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.refinement import refine
    from gate3.verify import run_verification

    tool = {"name": "g3", "version": "0.1"}
    work = pathlib.Path(scratch)
    control = generate_fixture("cfr_4s_shape", work, out_name="c.mp4")
    measurement = parse_iso_bmff_timing(control["path"])
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), measurement["pts_ticks"])
    refinement = refine(
        table,
        (0, 50),
        attempt_id="a",
        tool_identity=tool,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id="rev",
        source_content_digest=control["sha256"],
        stream_index=0,
        container_path=control["path"],
    )
    run_verification(
        evidence_dir=str(work),
        subjects=[refinement],
        container_path=control["path"],
        attempt_id="a",
    )
    (work / "measurement.json").write_text(json.dumps(measurement_record(measurement)))
    fixture = generate_fixture("vfr_nonuniform", work, out_name="v.mp4")
    build_discriminating_report(
        control_path=control["path"],
        fixture_path=fixture["path"],
        verifier_attempt_id="a",
        out_dir=str(work),
    )
    resource = _measured_resource(work, phase="B")
    # FR-07-A plumbing: candidate identity is bound through a persisted run manifest.
    # ROOT-AUTHORIZED FIXTURE RE-AUTHORING (gen-2, ledger D2). Assertions unchanged. The manifest is
    # produced by the authoritative producer because FR-07/FR-08 require the run's REVISION identity
    # (`input_revision_refs`) and a complete recompute-verified `output_artifact_digests` inventory,
    # which `run_manifest.json` (Appendix A.12) makes REQUIRED; the hand-written shorthand omitted
    # both, i.e. it encoded the defect BLOCKER-6/7 closed.
    (work / "run-manifest.json").write_text(json.dumps(build_run_manifest(
        run_id="fr09-resource-recovery", attempt_id="a",
        idempotency_key="fr09-resource-recovery-suite",
        input_revision_refs=["x"], policy_decision_refs=[], profile_config_digests=[],
        tool_runtime_observations={"modules_executed": len(_EXECUTED_MODULES),
                                   "tests_passed": len(_EXECUTED_MODULES)},
        output_artifact_digests=[], failures=[],
        resource_evidence_ref="lease-evidence.json"), indent=2, sort_keys=True))
    # Task 20 / FR-07: persist the DERIVATION source (the per-module execution records) at the
    # canonical relative path and pass it into the receipt.  Assertions are UNCHANGED; the honest
    # control now exercises the new authority path instead of bypassing it.
    (work / "module-execution-records.json").write_text(json.dumps(
        build_module_execution_records(
            run_id="fr09-resource-recovery", attempt_id="a",
        idempotency_key="fr09-resource-recovery-suite",
            candidate_revision="x",
            records=[{"module": module, "phase": "B", "executed": True,
                      "returncode": 0, "outcome": "PASS"} for module in _EXECUTED_MODULES],
        ), indent=2, sort_keys=True))
    into_receipt = {
        "run_manifest_path": str(work / "run-manifest.json"),
        "candidate_sha": "x",
        "suite_command": "suite",
        "passed": len(_EXECUTED_MODULES),
        "verifier_report_path": str(work / "verification-report.json"),
        "container_measurement_path": str(work / "measurement.json"),
        "resource_evidence_path": str(work / "lease-evidence.json"),
        "subject_ref": refinement["refinement_id"],
        "discriminating_report_path": str(work / REPORT_NAME),
        "expected_verifier_attempt_id": "a",
        "control_container_path": control["path"],
        "fixture_container_path": fixture["path"],
        "module_execution_path": str(work / "module-execution-records.json"),
    }
    return into_receipt, measurement, resource


def _build_receipt_with_resources(into_receipt, measurement, resource) -> dict:
    """Run build_receipt with an exact per-test resource record, bypassing only its JSON load."""
    import gate3.receipt as receipt_module

    real_loader = receipt_module.load_persisted_json

    def fake_loader(path, *, kind):
        if kind == "CONTAINER_MEASUREMENT":
            return dict(measurement), []
        if kind == "RESOURCE_EVIDENCE":
            return dict(resource), []
        return real_loader(path, kind=kind)

    with mock.patch.object(receipt_module, "load_persisted_json", fake_loader):
        return build_receipt(**into_receipt)


def _runner_source() -> str:
    """Read-only: the authoritative runner's embedded python (single-writer, R-02.a)."""
    text = pathlib.Path("scripts/run-gate3-suite.sh").read_text()
    lines = []
    inside = False
    for line in text.splitlines():
        if not inside:
            if "<<" in line and "PY" in line:
                inside = True
            continue
        if line.strip() == "PY":
            break
        lines.append(line)
    return "\n".join(lines)


def _runner_phase_c_position():
    """(authoritative_close_match, final_phase_call_match) in the runner's python."""
    body = _runner_source()
    return re.search(r"lease\.evidence\s*\(", body), re.search(r"run\s*\(\s*phase_c\b", body)


def _resource_errors(receipt) -> list:
    """Every recomputed-resource error code, in order."""
    return [str(e) for e in (receipt.get("evidence_errors") or []) if _DSH_INCONSISTENT.search(str(e))]


class TestFr09ResourceConsistency(unittest.TestCase):
    """FR-09: inconsistent resource evidence blocks; ceiling violations are negative evidence."""

    def setUp(self):
        self._scratch = tempfile.TemporaryDirectory(prefix="fr09-res-")
        self.addCleanup(self._scratch.cleanup)
        self._into_receipt, self._measurement, self._resource = _honest_chain(self._scratch.name)

    def _receipt(self, resource: dict) -> dict:
        return _build_receipt_with_resources(self._into_receipt, self._measurement, resource)

    def _resource_blocks(self, resource: dict, expect) -> dict:
        receipt = self._receipt(resource)
        errors = _resource_errors(receipt)
        self.assertTrue(
            errors,
            f"resource inconsistency was accepted: m3_blocked_by={receipt.get('m3_blocked_by')!r} "
            f"m3_would_be_claimable={receipt.get('m3_would_be_claimable')!r} "
            f"evidence_errors={receipt.get('evidence_errors')!r}",
        )
        self.assertFalse(receipt.get("m3_would_be_claimable"))
        self.assertIsNotNone(receipt.get("m3_blocked_by"))
        self.assertRegex(errors[0], expect)
        return receipt

    def test_honest_baseline_chain_is_claimable(self):
        """Positive control: the honest chain with an honest resource record stays claimable."""
        receipt = self._receipt(self._resource)
        self.assertEqual(
            _resource_errors(receipt), [], "honest in-budget resource record was called inconsistent"
        )
        self.assertTrue(receipt.get("m3_would_be_claimable"), receipt.get("evidence_errors"))
        self.assertIsNone(receipt.get("m3_blocked_by"))

    def test_inconsistent_resource_evidence_blocks(self):
        """wall=9999 / disk=9000 / resource_failure=None on an honest chain must block."""
        receipt = self._resource_blocks(
            _resource_record(
                wall=WALL_CLOCK_CEILING_SECONDS * 33.33,
                disk=float(DISK_CEILING_MIB) * 35.0,
                children=1,
                failure=None,
            ),
            _DSH_INCONSISTENT,
        )
        self.assertEqual(receipt.get("m3_blocked_by"), "RESOURCE_FAILURE")

    def test_declared_ceilings_contradicting_policy_are_rejected(self):
        """A written blob may not declare its own (inflated) ceilings."""
        self._resource_blocks(
            _resource_record(
                wall=WALL_CLOCK_CEILING_SECONDS + 1.0,
                disk=0.0,
                children=1,
                failure=None,
                ceilings={
                    "wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS * 100,
                    "disk_mib": DISK_CEILING_MIB * 100,
                    "concurrency": MAX_CONCURRENCY,
                },
            ),
            _DSH_INCONSISTENT,
        )

    def test_configured_concurrency_above_authority_ceiling_is_rejected(self):
        self._resource_blocks(
            _resource_record(
                wall=1.0,
                disk=0.0,
                children=MAX_CONCURRENCY + 2,
                configured=MAX_CONCURRENCY + 2,
                failure=None,
            ),
            _DSH_INCONSISTENT,
        )

    def test_wall_clock_overage_is_negative_evidence(self):
        over = WALL_CLOCK_CEILING_SECONDS + 5.0
        lease = Lease(evidence_dir=tempfile.mkdtemp(prefix="fr09-le-"), watched_dir="/tmp")
        with lease:
            pass
        lease._peak_disk_mib = 0.0
        lease._released_at = lease._acquired_at + over
        ev = lease.evidence()
        self.assertIsNotNone(
            ev.get("resource_failure"),
            f"wall-clock overage produced no negative evidence in the lease record: {ev!r}",
        )
        self.assertRegex(str(ev.get("resource_failure")), _DSH_WALL)
        self._resource_blocks(
            _resource_record(wall=over, disk=0.0, children=1, failure=None), _DSH_WALL
        )

    def test_disk_overage_is_negative_evidence(self):
        over = float(DISK_CEILING_MIB) + 1.0
        lease = Lease(evidence_dir=tempfile.mkdtemp(prefix="fr09-le-"))
        with lease:
            pass
        lease._peak_disk_mib = over
        ev = lease.evidence()
        self.assertIsNotNone(
            ev.get("resource_failure"),
            f"disk overage produced no negative evidence in the lease record: {ev!r}",
        )
        self.assertRegex(str(ev.get("resource_failure")), _DSH_DISK)
        self._resource_blocks(
            _resource_record(wall=1.0, disk=over, children=1, failure=None), _DSH_DISK
        )

    def test_concurrency_overage_is_negative_evidence(self):
        lease = Lease(evidence_dir=tempfile.mkdtemp(prefix="fr09-le-"))
        with lease:
            lease.heavy_child_enter()
            lease.heavy_child_enter()
        ev = lease.evidence()
        self.assertIsNotNone(
            ev.get("resource_failure"),
            f"concurrency overage produced no negative evidence in the lease record: {ev!r}",
        )
        self.assertRegex(str(ev.get("resource_failure")), _DSH_CONCURRENCY)
        self._resource_blocks(
            _resource_record(wall=1.0, disk=0.0, children=MAX_CONCURRENCY + 1, failure=None),
            _DSH_CONCURRENCY,
        )


class TestFr09WholeSuiteTiming(unittest.TestCase):
    """FR-09: authoritative timing spans the whole suite including the final phase."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="fr09-tm-")
        self.addCleanup(self._tmp.cleanup)

    def test_lease_evidence_cannot_claim_completed_timing_while_held(self):
        lease = Lease(evidence_dir=self._tmp.name, watched_dir=self._tmp.name)
        with lease:
            with self.assertRaises(Exception):
                lease.observed_wall_clock_seconds
            inside = lease.evidence()
            self.assertIsNot(
                inside.get("suite_completed"),
                True,
                "Lease.evidence() reported completed whole-suite timing while work was still "
                "inside the lease",
            )
        after = lease.evidence()
        self.assertIs(
            after.get("suite_completed"),
            True,
            "released lease evidence does not record whole-suite completion",
        )

    def test_lease_evidence_spans_the_final_phase(self):
        lease = Lease(evidence_dir=self._tmp.name, watched_dir=self._tmp.name)
        with lease:
            try:
                lease.phase_enter("B")
                lease.phase_exit("B")
                lease.phase_enter("C")
                time.sleep(0.02)
                lease.phase_exit("C")
            except AttributeError:
                self.fail(
                    "Lease has no phase-tracking API; the authoritative artifact cannot span "
                    "the final phase (run-gate3-suite.sh:26 closes before phase C at :30)"
                )
        ev = lease.evidence()
        phases = ev.get("phases")
        self.assertIsInstance(phases, list, "lease evidence records no phase inventory")
        self.assertIn("C", [str(p) for p in phases])
        self.assertIs(ev.get("suite_completed"), True)
        self.assertGreaterEqual(
            float(ev.get("observed_wall_clock_seconds") or 0.0),
            0.02,
            "authoritative wall clock does not cover the final phase's execution",
        )

    def test_runner_keeps_final_phase_inside_authoritative_close(self):
        """Read-only check of the single-writer runner (R-02.a): phase C must run first."""
        runner = pathlib.Path("scripts/run-gate3-suite.sh")
        self.assertTrue(runner.is_file(), "authoritative runner is absent")
        self.assertIn("phase_c", runner.read_text(), "runner no longer runs a final phase")
        close, final_phase = _runner_phase_c_position()
        self.assertIsNotNone(close, "runner has no lease.evidence() authoritative close")
        self.assertIsNotNone(final_phase, "runner has no final-phase invocation")
        self.assertLess(
            final_phase.start(),
            close.start(),
            "the authoritative lease evidence is closed before the final phase runs "
            "(run-gate3-suite.sh:26 closes while phase C runs at :30), so it covers neither "
            "the final phase's wall clock nor its concurrency accounting",
        )


class TestFr09LeaseOwnership(unittest.TestCase):
    """FR-09: ownership/attempt identity and concurrency=1 admission."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="fr09-lock-")
        self.addCleanup(self._tmp.cleanup)
        self._preexisting = {p: p.read_bytes() for p in _lock_candidates() if p.is_file()}

    def tearDown(self):
        for p in _lock_candidates():
            if p in self._preexisting:
                continue
            if p.is_file():
                p.unlink()

    def test_lock_records_owner_and_attempt_identity(self):
        lease = _attempt_lease(
            self,
            evidence_dir=self._tmp.name,
            watched_dir=self._tmp.name,
            attempt_id="fr09-attempt",
            run_id="fr09-run",
        )
        with lease:
            lock = _lock_path()
            self.assertTrue(lock.is_file(), "lease acquired without a lock record")
            raw = lock.read_text()
            record = None
            if raw.strip():
                try:
                    record = json.loads(raw)
                except json.JSONDecodeError:
                    record = None
            self.assertTrue(
                _looks_like_lock_record(record, "fr09-attempt"),
                f"lock file carries no owner/attempt identity: {raw!r}",
            )
            self.assertTrue(
                _find_key(record, "run_id") or _find_key(record, "acquired_at"),
                f"lock record names no run or acquisition time: {record!r}",
            )

    def test_lease_evidence_names_owner_and_attempt(self):
        lease = _attempt_lease(
            self,
            evidence_dir=self._tmp.name,
            watched_dir=self._tmp.name,
            attempt_id="fr09-attempt",
            run_id="fr09-run",
        )
        with lease:
            pass
        ev = lease.evidence()
        self.assertEqual(
            _find_key(ev, "owner_pid"), os.getpid(), "lease evidence does not record its owner pid"
        )
        self.assertEqual(_find_key(ev, "attempt_id"), "fr09-attempt")
        self.assertTrue(_find_key(ev, "lock_path"), "lease evidence does not record its lock path")

    def test_live_owner_blocks_second_acquisition(self):
        """Positive control: concurrency=1 -- a live owner must still block."""
        lease = Lease(evidence_dir=self._tmp.name, watched_dir=self._tmp.name)
        with lease:
            second = Lease(evidence_dir=self._tmp.name, watched_dir=self._tmp.name)
            with self.assertRaises(RuntimeError):
                second.__enter__()

    def test_dead_stale_owner_recovers_deterministically(self):
        pid = _nonexistent_pid()
        self.assertTrue(_pid_is_provably_dead(pid), "setup failed: chosen pid is live")
        probe = _attempt_lease(
            self,
            evidence_dir=self._tmp.name,
            watched_dir=self._tmp.name,
            attempt_id="fr09-probe",
        )
        lock = _lease_lock_path(probe)
        _seed_stale_lock(lock, pid=pid, attempt_id="dead-owner")
        lease = _attempt_lease(
            self,
            evidence_dir=self._tmp.name,
            watched_dir=self._tmp.name,
            attempt_id="recovered-attempt",
        )
        try:
            with lease:
                pass
        except RuntimeError as exc:
            self.fail(f"dead stale owner lock is never recovered: {exc!r}")
        self.assertTrue(lock.is_file(), "recovery removed the lock without re-recording ownership")
        raw = lock.read_text()
        self.assertTrue(
            _looks_like_lock_record(json.loads(raw), "recovered-attempt"),
            f"recovered lock does not record the new owner/attempt: {raw!r}",
        )
        self.assertEqual(_find_key(json.loads(raw), "owner_pid"), os.getpid())


def tearDownModule():
    _remove_stray_locks()
