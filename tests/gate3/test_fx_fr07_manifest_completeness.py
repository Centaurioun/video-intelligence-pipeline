"""FR-07 manifest completeness RED/GREEN — attributable suite completeness and the shipped
manifest binding.

Lane: R1-receipt-fr07 (remediation generation 1, kind RED+GREEN).
Run: run-20260914-gate3-selected-implementation-v1.
Base SHA of this lane's worktree: 0596a792fa36009be7366fa98a73ccb543cebbd3.

Authority (verbatim, `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:90-94`):

    ### FR-07 — Exact receipt candidate/run/suite/evidence binding
    **Severity:** BLOCKER
    **Affected:** `receipt.py`, `scripts/make-gate3-receipt.py`, receipt tests.
    **Required result:** receipt consumes exact persisted run manifest for exact selected
    candidate/attempt and derives completeness/success from attributable evidence.
    **Acceptance:** wrong SHA, fake pass count, missing/mismatched manifest, absent measurement
    path, exact B2 wrong-byte attack, tampered strings/digests all block claimability.

Two confirmed FR-07 blockers are exercised here.

D2 (certifier A, `certification-round-1/memos/C-A-authority-spec.md:71`) — an unattributable
`passed` scalar is accepted.  The receipt is asked to derive suite completeness from *attributable*
evidence: the persisted manifest's `failures` must be empty and
`tool_runtime_observations.modules_executed` must be recorded, cross-checked against the
attestation's `expected_total_tests` when present.  A caller scalar must never be sufficient on its
own, and a caller scalar that overstates what the attributable evidence supports must block.

VACUOUS TEST IN THE READ-ONLY FR-07 MODULE (reported, not edited).
`tests/gate3/test_fr07_receipt_claimability.py:281-290`
(`test_fake_pass_count_without_attributable_suite_evidence_blocks_claimability`) passes its base
chain without `run_manifest_path`, so the receipt already blocks with `RUN_MANIFEST_FILE_ABSENT`,
which is a member of that test's `SUITE_AXIS` synonym tuple (`:76-82`).  The case therefore passes
without ever exercising the fake-pass path, and it stayed green both before and after this lane's
D2 fix.  The genuine regression for D2 lives in this module
(`test_manifest_recording_failures_blocks_claimability` and
`test_caller_pass_count_exceeding_expected_total_tests_blocks_claimability`), and the read-only
module must be repaired by the root.

D3 (certifier A, `certification-round-1/memos/C-A-authority-spec.md:72`) — the shipped entry point
never binds the manifest.  `scripts/make-gate3-receipt.py:19` called `build_receipt` without
`run_manifest_path`, and `scripts/run-gate3-suite.sh:43` recorded `input_revision_refs=[]`, so "the
receipt consumes the exact persisted run manifest" was unreachable in production.  This module
asserts the repaired production shape: the runner records the selected candidate revision and the
entry point locates and passes the persisted manifest by default, staying fail-closed when it is
absent.
"""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import re
import sys
import unittest
from unittest import mock

from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import REPORT_NAME, build_discriminating_report
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.lease import DISK_CEILING_MIB, MAX_CONCURRENCY, WALL_CLOCK_CEILING_SECONDS
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.runmanifest import build_module_execution_records, build_run_manifest
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import refine
from gate3.verify import run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

#: The executed-module inventory the authoritative runner persists (`scripts/run-gate3-suite.sh:8`
#: runs exactly `p.stem for p in tests/gate3/test_*.py`).  Task 20 / FR-07 derives completeness and
#: success from the persisted per-module execution records, so an honest chain must carry them.
_EXECUTED_MODULES = sorted(p.stem for p in (REPO_ROOT / "tests" / "gate3").glob("test_*.py"))


SELECTED_CANDIDATE_SHA = "1ef3d1c81d42cb9a1600b5b77bac6c758be12331"
ATTEMPT_ID = "fxfr07-attempt"
TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}
#: Honest attributable bound the audit trail may carry: the number of tests the verifier expected.
#: Task 20 / FR-07: the honest bound is the suite's REAL executed-module count -- the same inventory
#: the derivation source covers -- so the honest positive control stays internally consistent.
EXPECTED_TOTAL_TESTS = len(_EXECUTED_MODULES)

#: The STABLE logical-run label, a distinct typed domain from the per-run REVISION identity.  The
#: honest fixtures previously set the label to the revision SHA; FR-07/BLOCKER-7 requires the
#: domains separate, so honest fixtures record the runner-conventional label instead.
LOGICAL_RUN_LABEL = "fx-fr07-manifest-completeness-suite"


def _module_execution_collection(*, attempt_id, idempotency_key, run_id):
    """REAL attempt-bound per-module execution collection, via the shipped Task 19 producer."""
    return build_module_execution_records(
        run_id=run_id,
        attempt_id=attempt_id,
        idempotency_key=idempotency_key,
        candidate_revision=SELECTED_CANDIDATE_SHA,
        records=[{"module": module, "phase": "B", "executed": True,
                  "returncode": 0, "outcome": "PASS"} for module in _EXECUTED_MODULES],
    )

SUITE_AXIS = (
    "SUITE_COMPLETENESS_NOT_DERIVED",
    "SUITE_COMPLETENESS_UNATTRIBUTABLE",
    "SUITE_EVIDENCE_ABSENT",
    "RUN_MANIFEST_FILE_ABSENT",
    "NO_RUN_MANIFEST",
)
BINDING_AXIS = ("RUN_MANIFEST_FILE_ABSENT", "CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA", "CANDIDATE_SHA_UNBOUND")


def _write_json(path, payload):
    pathlib.Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True))


def _resource_evidence():
    return {
        "observed_wall_clock_seconds": 1.0,
        "observed_peak_disk_mib": 1.0,
        "observed_max_heavy_children": MAX_CONCURRENCY,
        "configured_concurrency": MAX_CONCURRENCY,
        "ceilings": {
            "wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS,
            "disk_mib": DISK_CEILING_MIB,
            "concurrency": MAX_CONCURRENCY,
        },
        "resource_failure": None,
    }


def _outcome_vocabulary(receipt):
    return [receipt.get("m3_blocked_by")] + [str(e) for e in (receipt.get("evidence_errors") or [])]


def _assert_not_claimable(case, receipt, axis_names, *, attack):
    case.assertFalse(
        receipt["m3_would_be_claimable"],
        f"{attack}: receipt must not be claimable; m3_blocked_by={receipt.get('m3_blocked_by')!r} "
        f"evidence_errors={receipt.get('evidence_errors')!r}",
    )
    vocabulary = _outcome_vocabulary(receipt)
    case.assertTrue(
        any(str(v).startswith(name) for v in vocabulary for name in axis_names),
        f"{attack}: receipt blocked without reporting the attacked suite/binding axis; expected one "
        f"of {list(axis_names)} in {vocabulary}",
    )


def _honest_chain(work_dir, *, expected_total_tests=None, manifest=None):
    """An otherwise honest, fully bound chain plus its persisted run manifest.

    `expected_total_tests` is written into the verifier attestation (the attributable cross-check
    source) and `manifest` replaces the default honest run-manifest body.
    """
    work = pathlib.Path(work_dir)
    selected = generate_fixture("cfr_4s_shape", work, out_name="selected.mp4")
    measurement = parse_iso_bmff_timing(selected["path"])
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), measurement["pts_ticks"])
    refinement = refine(
        table,
        (0, 50),
        attempt_id=ATTEMPT_ID,
        tool_identity=TOOL,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id="fxfr07-revision",
        source_content_digest=selected["sha256"],
        stream_index=0,
        container_path=selected["path"],
    )
    assert "blocked" not in refinement, f"setup failed: honest refinement blocked: {refinement}"
    run_verification(
        evidence_dir=str(work),
        subjects=[refinement],
        container_path=selected["path"],
        attempt_id=ATTEMPT_ID,
    )
    report_path = work / "verification-report.json"
    if expected_total_tests is not None:
        document = json.loads(report_path.read_text())
        document["attestation"]["expected_total_tests"] = expected_total_tests
        _write_json(report_path, document)
    _write_json(work / "container-measurement.json", measurement_record(measurement))
    _write_json(work / "resource-evidence.json", _resource_evidence())
    fixture = generate_fixture("vfr_nonuniform", work, out_name="fixture.mp4")
    build_discriminating_report(
        control_path=selected["path"],
        fixture_path=fixture["path"],
        verifier_attempt_id=ATTEMPT_ID,
        out_dir=str(work),
    )
    # ROOT-AUTHORIZED FIXTURE RE-AUTHORING (gen-2, ledger D2). Assertions unchanged. The honest
    # manifest is produced by the authoritative producer: FR-07/FR-08 require the run's REVISION
    # identity and a complete recompute-verified `output_artifact_digests` inventory, which
    # `run_manifest.json` (Appendix A.12) makes REQUIRED. The hand-written shorthand omitted the
    # inventory, i.e. it encoded exactly the defect BLOCKER-6 closed.
    honest_manifest = build_run_manifest(
        run_id="fx-fr07-manifest-completeness",
        attempt_id=ATTEMPT_ID,
        idempotency_key=LOGICAL_RUN_LABEL,
        input_revision_refs=[SELECTED_CANDIDATE_SHA],
        policy_decision_refs=[],
        profile_config_digests=[],
        tool_runtime_observations={"modules_executed": len(_EXECUTED_MODULES),
                                   "tests_passed": len(_EXECUTED_MODULES)},
        output_artifact_digests=[],
        failures=[],
        resource_evidence_ref="resource-evidence.json",
    )
    _write_json(work / "run-manifest.json", honest_manifest if manifest is None else manifest)
    # Task 20 / FR-07: persist the DERIVATION source (the per-module execution records) through the
    # shipped Task 19 producer and pass it into the receipt.  The positive controls below are
    # UNCHANGED; they now exercise the new authority path instead of bypassing it.
    _write_json(
        work / "module-execution-records.json",
        _module_execution_collection(
            attempt_id=ATTEMPT_ID,
            idempotency_key=LOGICAL_RUN_LABEL,
            run_id="fx-fr07-manifest-completeness",
        ),
    )
    return {
        "work": work,
        "selected": selected,
        "refinement": refinement,
        "base": {
            "candidate_sha": SELECTED_CANDIDATE_SHA,
            "suite_command": "bash scripts/run-gate3-suite.sh",
            "passed": len(_EXECUTED_MODULES),
            "verifier_report_path": str(report_path),
            "container_measurement_path": str(work / "container-measurement.json"),
            "resource_evidence_path": str(work / "resource-evidence.json"),
            "subject_ref": refinement["refinement_id"],
            "discriminating_report_path": str(work / REPORT_NAME),
            "expected_verifier_attempt_id": ATTEMPT_ID,
            "control_container_path": selected["path"],
            "fixture_container_path": fixture["path"],
            "run_manifest_path": str(work / "run-manifest.json"),
            "module_execution_path": str(work / "module-execution-records.json"),
        },
    }


def _load_entry_point():
    path = REPO_ROOT / "scripts" / "make-gate3-receipt.py"
    spec = importlib.util.spec_from_file_location("fxfr07_make_gate3_receipt", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestAttributableSuiteCompleteness(unittest.TestCase):
    """D2: suite completeness is derived from attributable evidence, never from a caller scalar."""

    # --------------------------------------------------------------- positive controls
    def test_honest_manifest_with_attributable_evidence_is_claimable(self):
        with scratch_dir("fxfr07-honest") as d:
            chain = _honest_chain(d, expected_total_tests=EXPECTED_TOTAL_TESTS)
            receipt = build_receipt(**chain["base"])
            self.assertTrue(
                receipt["m3_would_be_claimable"],
                f"honest attributable suite evidence was rejected: "
                f"m3_blocked_by={receipt.get('m3_blocked_by')!r} "
                f"evidence_errors={receipt.get('evidence_errors')!r}",
            )

    def test_honest_manifest_without_expected_total_tests_is_claimable(self):
        """The attestation cross-check is conditional: absent `expected_total_tests` must not block
        an otherwise honest manifest."""
        with scratch_dir("fxfr07-honest-no-total") as d:
            chain = _honest_chain(d)
            receipt = build_receipt(**chain["base"])
            self.assertTrue(receipt["m3_would_be_claimable"], receipt.get("evidence_errors"))

    # ------------------------------------------------------- RED: attributable evidence missing
    def test_manifest_recording_failures_blocks_claimability(self):
        """The persisted manifest's `failures` must be EMPTY; a non-empty list is attributable
        evidence that the run did not complete cleanly."""
        with scratch_dir("fxfr07-manifest-failures") as d:
            chain = _honest_chain(
                d,
                manifest={
                    "idempotency_key": SELECTED_CANDIDATE_SHA,
                    "failures": [{"module": "tests.gate3.test_smoke", "kind": "FAILED"}],
                    "tool_runtime_observations": {"modules_executed": 47, "tests_passed": 1},
                },
            )
            receipt = build_receipt(**chain["base"])
            _assert_not_claimable(
                self,
                receipt,
                SUITE_AXIS,
                attack="honest manifest whose failures list records a failed module",
            )

    def test_caller_pass_count_exceeding_expected_total_tests_blocks_claimability(self):
        """A caller scalar must never be sufficient on its own: `passed=10**6` over an honest
        manifest whose attestation records `expected_total_tests` is an unsupported claim."""
        with scratch_dir("fxfr07-oversized-pass") as d:
            chain = _honest_chain(d, expected_total_tests=EXPECTED_TOTAL_TESTS)
            receipt = build_receipt(**{**chain["base"], "passed": 10**6})
            _assert_not_claimable(
                self,
                receipt,
                SUITE_AXIS,
                attack="caller pass count 10**6 with honest manifest and expected_total_tests=12",
            )

    def test_unattributable_scalar_cannot_ride_on_a_single_module_record(self):
        """A manifest recording only one executed module cannot support an oversized pass claim."""
        with scratch_dir("fxfr07-oversized-pass-single-module") as d:
            chain = _honest_chain(d, expected_total_tests=1)
            receipt = build_receipt(**{**chain["base"], "passed": 10**6})
            _assert_not_claimable(
                self,
                receipt,
                SUITE_AXIS,
                attack="caller pass count 10**6 with expected_total_tests=1",
            )

    # ------------------------------------------------- ALREADY_PASSES: fail-closed regression locks
    def test_manifest_without_modules_executed_blocks_claimability(self):
        """Lock: no attributable module inventory is already fail-closed at the base SHA."""
        with scratch_dir("fxfr07-no-modules") as d:
            chain = _honest_chain(
                d,
                manifest={"idempotency_key": SELECTED_CANDIDATE_SHA, "failures": []},
            )
            receipt = build_receipt(**chain["base"])
            _assert_not_claimable(
                self,
                receipt,
                SUITE_AXIS,
                attack="manifest with an empty tool_runtime_observations record",
            )

    def test_caller_scalar_without_any_manifest_blocks_claimability(self):
        """Lock: the vacuous-read-only-module path. A caller scalar with no persisted manifest is
        already blocked at the base SHA, which is exactly why the read-only FR-07 case proves
        nothing."""
        with scratch_dir("fxfr07-no-manifest") as d:
            chain = _honest_chain(d)
            receipt = build_receipt(**{**chain["base"], "passed": 10**6, "run_manifest_path": None})
            _assert_not_claimable(
                self,
                receipt,
                SUITE_AXIS,
                attack="caller pass count 10**6 with no persisted run manifest at all",
            )

    def test_zero_passing_tests_blocks_claimability(self):
        with scratch_dir("fxfr07-zero-pass") as d:
            chain = _honest_chain(d, expected_total_tests=EXPECTED_TOTAL_TESTS)
            receipt = build_receipt(**{**chain["base"], "passed": 0})
            _assert_not_claimable(
                self, receipt, SUITE_AXIS + ("NO_TESTS_PASSED",), attack="caller pass count 0"
            )


class TestShippedEntryPointBindsManifest(unittest.TestCase):
    """D3: the production path must genuinely consume the persisted run manifest."""

    def _production_workspace(self, work, *, manifest=True, candidate=SELECTED_CANDIDATE_SHA):
        """A repository-shaped scratch workspace with the runner's persisted outputs."""
        work = pathlib.Path(work)
        evidence = work / "docs" / "gate3" / "evidence"
        evidence.mkdir(parents=True, exist_ok=True)
        _write_json(evidence / "lease-evidence.json", _resource_evidence())
        # `gate3.verify` resolves "src/gate3" and "docs/architecture/CANONICAL_CONTRACTS.md"
        # relative to cwd; symlink the real bytes so verification is honest and nothing is written
        # inside the repository.
        os.symlink(REPO_ROOT / "src", work / "src")
        os.symlink(REPO_ROOT / "docs" / "architecture", work / "docs" / "architecture")
        # The FR-08 load-bearing inventory spans every `runmanifest.LOAD_BEARING_SURFACES` entry
        # (`src/gate3`, `tests/gate3`, `schemas/gate3`, `scripts`). The authoritative runner records
        # those paths relative to the repository root, so the scratch workspace must expose the same
        # relative paths for the receipt's inventory re-derivation to resolve them.
        os.symlink(REPO_ROOT / "tests", work / "tests")
        os.symlink(REPO_ROOT / "schemas", work / "schemas")
        os.symlink(REPO_ROOT / "scripts", work / "scripts")
        if manifest:
            # ROOT-AUTHORIZED FIXTURE RE-AUTHORING (gen-2, ledger D2). Assertions unchanged. The
            # manifest is produced by the authoritative producer because FR-07/FR-08 require the
            # run's REVISION identity, a run `attempt_id` cross-bound to the verifier attempt, and a
            # complete recompute-verified `output_artifact_digests` inventory -- all REQUIRED by
            # `run_manifest.json` (Appendix A.12). The hand-written shorthand omitted the inventory
            # and the attempt identity, i.e. it encoded exactly the defect BLOCKER-6/7 closed.
            #
            # The load-bearing paths are recorded relative to the REPOSITORY root that actually
            # produced them (that is what `run-gate3-suite.sh` writes), while the symlinks above let
            # the same relative paths resolve from this scratch workspace too -- so the inventory
            # re-derivation is satisfied from either cwd rather than relying on the fixture's cwd.
            _write_json(
                work / "docs" / "gate3" / "run-manifest.json",
                build_run_manifest(
                    run_id="fx-fr07-entry-point",
                    # `scripts/make-gate3-receipt.py` owns its verifier/B2 attempt identity
                    # (`receipt-attempt`); BLOCKER-7 cross-binds the manifest's run attempt to the
                    # verifier attempt the receipt expects, so the persisted manifest must carry
                    # that same identity rather than an unrelated label.
                    attempt_id="receipt-attempt",
                    idempotency_key="gate3-synthetic-implementation-suite",
                    input_revision_refs=[candidate],
                    policy_decision_refs=[],
                    profile_config_digests=[],
                    tool_runtime_observations={"modules_executed": len(_EXECUTED_MODULES),
                                               "tests_passed": len(_EXECUTED_MODULES)},
                    output_artifact_digests=[],
                    failures=[],
                    resource_evidence_ref=str(evidence / "lease-evidence.json"),
                ),
            )
            # Task 20 / FR-07: persist the DERIVATION source where the shipped entry point can
            # consume it once Task 22 wires `module_execution_path` into the production path.
            _write_json(
                evidence / "module-execution-records.json",
                _module_execution_collection(
                    attempt_id="receipt-attempt",
                    idempotency_key="gate3-synthetic-implementation-suite",
                    run_id="fx-fr07-entry-point",
                ),
            )
        return work

    def _run_entry_point(self, work, argv):
        module = _load_entry_point()
        captured = io.StringIO()
        with contextlib.chdir(work), mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(
            captured
        ):
            exit_code = module.main()
        return exit_code, json.loads(captured.getvalue())

    def test_entry_point_consumes_the_persisted_run_manifest_by_default(self):
        """POSITIVE CONTROL (R-P25 re-shape) — the manifest-binding half is PRESERVED and asserted
        positively, and the pre-remediation half (claimability without module records) is restored
        now that Task 22 closes MAJOR-A1.

        This control was a Task-20 interim stand-in control: completeness/success DERIVE from the persisted
        per-module execution records and ``scripts/make-gate3-receipt.py`` did not yet pass
        ``module_execution_path`` (Task 22 owned that production wiring), so it asserted refusal on
        the module-evidence axis.  Task 22 has landed that wiring, so the placeholder expectation is
        the superseded under-specification and the control is restored to its POSITIVE form: the
        shipped entry point binds the persisted run manifest AND derives completeness from the
        persisted derivation source, reaching a positively claimable M3 receipt.  The manifest-binding
        evidence is still checked positively — no binding-axis failure may be reported (the original
        defect, ``RUN_MANIFEST_FILE_ABSENT``).  The fail-closed coverage this re-shape could have
        masked is retained by the three refusal controls added below (absent manifest, absent
        collection, absent/empty or foreign-attempt manifest).
        """
        with scratch_dir("fxfr07-entry-point") as d:
            work = self._production_workspace(d)
            exit_code, outcome = self._run_entry_point(work, self._entry_point_argv())
            errors = [str(e) for e in (outcome.get("evidence_errors") or [])]
            # The manifest IS bound (the original defect stays closed) ...
            self.assertFalse(
                any(axis in errors for axis in BINDING_AXIS),
                f"the entry point reported a manifest-binding failure despite the persisted "
                f"manifest being present: {errors}",
            )
            # ... and the honest chain is now POSITIVELY claimable end-to-end.
            self.assertEqual(exit_code, 0, f"outcome={outcome!r}")
            self.assertTrue(outcome["m3_would_be_claimable"], outcome)
            self.assertIsNone(outcome["m3_blocked_by"], outcome)
            self.assertEqual(errors, [], outcome)
            self.assertTrue(
                (work / "docs" / "gate3" / "evidence" / "module-execution-records.json").is_file(),
                "the real DERIVATION source must be persisted and consumed by the entry point",
            )

    @staticmethod
    def _entry_point_argv():
        """The honest shipped-entry-point invocation (default evidence dir and manifest path)."""
        return [
            "make-gate3-receipt.py",
            "--candidate-sha",
            SELECTED_CANDIDATE_SHA,
            "--passed",
            str(len(_EXECUTED_MODULES)),
        ]

    def test_entry_point_refuses_when_the_module_execution_collection_is_absent(self):
        """FAIL-CLOSED (R-P25): manifest and attempt are honest, the DERIVATION source is absent.
        The entry point must refuse and name the SPECIFIC module-evidence token."""
        with scratch_dir("fxfr07-entry-point-absent-collection") as d:
            work = self._production_workspace(d)
            absented = work / "docs" / "gate3" / "evidence" / "module-execution-records.json"
            absented.unlink()
            self.assertFalse(absented.exists(), "the derivation source must really be absent")
            exit_code, outcome = self._run_entry_point(work, self._entry_point_argv())
            errors = [str(e) for e in (outcome.get("evidence_errors") or [])]
            self.assertNotEqual(exit_code, 0, f"outcome={outcome!r}")
            self.assertFalse(outcome["m3_would_be_claimable"], outcome)
            self.assertEqual(outcome["m3_blocked_by"], "SUITE_COMPLETENESS_NOT_DERIVED", outcome)
            self.assertIn(
                "SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT", errors, outcome
            )

    def test_entry_point_refuses_an_absent_or_empty_manifest_attempt(self):
        """FAIL-CLOSED (R-P25 / Spec §19.3): an absent or empty ``attempt_id`` must refuse with the
        specific named token — the entry point never invents a run attempt."""
        for mutation in ("absent", "empty"):
            with self.subTest(mutation=mutation):
                with scratch_dir(f"fxfr07-entry-point-attempt-{mutation}") as d:
                    work = self._production_workspace(d)
                    target = work / "docs" / "gate3" / "run-manifest.json"
                    document = json.loads(target.read_text())
                    if mutation == "absent":
                        document.pop("attempt_id", None)
                    else:
                        document["attempt_id"] = ""
                    _write_json(target, document)
                    exit_code, outcome = self._run_entry_point(work, self._entry_point_argv())
                    self.assertNotEqual(exit_code, 0, f"outcome={outcome!r}")
                    self.assertFalse(outcome["m3_would_be_claimable"], outcome)
                    self.assertEqual(
                        outcome["m3_blocked_by"], "RUN_MANIFEST_ATTEMPT_IDENTITY_ABSENT", outcome
                    )
                    self.assertIn(
                        "RUN_MANIFEST_ATTEMPT_IDENTITY_ABSENT",
                        [str(e) for e in (outcome.get("evidence_errors") or [])],
                        outcome,
                    )

    def test_entry_point_refuses_a_foreign_attempt_manifest(self):
        """FAIL-CLOSED (R-P25 / Spec §19.2): a manifest attempt that does not match the persisted
        collection's attempt must refuse — the two components must name the SAME persisted run
        identity."""
        with scratch_dir("fxfr07-entry-point-foreign-attempt") as d:
            work = self._production_workspace(d)
            manifest_path = work / "docs" / "gate3" / "run-manifest.json"
            document = json.loads(manifest_path.read_text())
            document["attempt_id"] = "foreign-run-attempt"
            _write_json(manifest_path, document)
            exit_code, outcome = self._run_entry_point(work, self._entry_point_argv())
            errors = [str(e) for e in (outcome.get("evidence_errors") or [])]
            self.assertNotEqual(exit_code, 0, f"outcome={outcome!r}")
            self.assertFalse(outcome["m3_would_be_claimable"], outcome)
            self.assertEqual(outcome["m3_blocked_by"], "SUITE_COMPLETENESS_NOT_DERIVED", outcome)
            self.assertIn("MODULE_EXECUTION_ATTEMPT_ID_NOT_BOUND_TO_RUN_ATTEMPT", errors, outcome)

    def test_entry_point_stays_fail_closed_without_a_persisted_manifest(self):
        """Lock: with no persisted manifest the shipped path must still block."""
        with scratch_dir("fxfr07-entry-point-absent") as d:
            work = self._production_workspace(d, manifest=False)
            exit_code, outcome = self._run_entry_point(
                work,
                [
                    "make-gate3-receipt.py",
                    "--candidate-sha",
                    SELECTED_CANDIDATE_SHA,
                    "--passed",
                    "1",
                ],
            )
            self.assertNotEqual(exit_code, 0, outcome)
            _assert_not_claimable(
                self,
                outcome,
                BINDING_AXIS,
                attack="make-gate3-receipt.py with no persisted run manifest",
            )


class TestRunnerRecordsSelectedCandidate(unittest.TestCase):
    """D3: the authoritative runner must record the selected candidate identity in the manifest.

    This is a source-level lock (like the FR-08 staging lock).  The runner is deliberately NOT
    executed from a test: it runs every module in `tests/gate3`, so invoking it from inside the
    suite would recurse.
    """

    def _runner_source(self):
        return (REPO_ROOT / "scripts" / "run-gate3-suite.sh").read_text()

    def test_runner_no_longer_records_an_empty_input_revision_set(self):
        source = self._runner_source()
        self.assertNotIn(
            "input_revision_refs=[]",
            source,
            "FR-07 D3: scripts/run-gate3-suite.sh still records input_revision_refs=[], so the "
            "persisted run manifest names no selected candidate and the receipt binding is "
            "unreachable in production",
        )

    def test_runner_records_the_candidate_revision_from_git(self):
        source = self._runner_source()
        self.assertRegex(
            source,
            r"rev-parse",
            "FR-07 D3: scripts/run-gate3-suite.sh does not resolve a candidate revision, so it "
            "cannot record the selected candidate identity in the run manifest",
        )
        self.assertRegex(
            source,
            r"input_revision_refs\s*=\s*\[(?!\s*\])",
            "FR-07 D3: scripts/run-gate3-suite.sh does not pass a non-empty input_revision_refs "
            "sequence to build_run_manifest",
        )


if __name__ == "__main__":
    unittest.main()
