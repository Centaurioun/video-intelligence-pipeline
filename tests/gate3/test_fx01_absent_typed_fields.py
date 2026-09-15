"""FX-1 residual (lane R6): an authority-required typed provenance field that is ABSENT must never
be treated as agreement.

Lane: R6-fx1-residual (owner-authorized bounded remediation generation 1, kind GREEN; authored its
own RED first).
Run: run-20260914-gate3-selected-implementation-v1.
Base SHA of this lane's worktree: ec59280d9699c33c11e449a9d272fa2732f391a3.

Authority
---------
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:90-94` (FR-07, BLOCKER):

    ### FR-07 - Exact receipt candidate/run/suite/evidence binding
    **Required result:** receipt consumes exact persisted run manifest for exact selected
    candidate/attempt and derives completeness/success from attributable evidence.
    **Acceptance:** wrong SHA, fake pass count, missing/mismatched manifest, absent measurement
    path, exact B2 wrong-byte attack, tampered strings/digests all block claimability.

Residual inherited from lane R1 (`lanes/R1-receipt-fr07.md` section 9 item 3):

    The derivation check `stream_identity_matches == (claimed_stream_index == measured_stream_index)`
    (and the analogous digest derivation) is what closes FX-1 attack D.  It is tolerant of *absent*
    typed fields (`None == None` counts as consistent), so a forger who omits `claimed_stream_index`
    and `declared_source_digest` entirely while declaring the summary booleans true is not caught by
    the derivation term alone.

Owner ruling (this lane's packet), three states per authority-required typed field:

    1. present and equal   -> acceptable;
    2. present and unequal -> fail closed (already covered);
    3. absent              -> fail closed, with its OWN distinct axis name so absence is
                              diagnosable.  Absence must never be treated as agreement.

Fields covered (minimum required set): `claimed_stream_index`, `declared_source_digest`,
`measured_source_digest`, `measured_stream_index`, and the derivation booleans
`source_bytes_match`, `stream_identity_matches`.

Observed pre-fix behaviour (throwaway probe, `/tmp/probe_r6_absent.py`, quoted in the lane memo):
omitting BOTH digest fields (summary booleans left True) yielded
`m3_would_be_claimable=True, m3_blocked_by=None, evidence_errors=[]`; omitting BOTH stream fields
together with the persisted measurement's `stream_index` yielded the same.  Single-field omission
failed closed but under the generic `..._NOT_VERIFIED` / `MEASUREMENT_STREAM_INDEX_MISMATCH` axes,
so absence was not diagnosable as absence.

No existing test was weakened, skipped or edited by this lane.
"""
import copy
import json
import pathlib
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import REPORT_NAME, build_discriminating_report
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.lease import DISK_CEILING_MIB, MAX_CONCURRENCY, WALL_CLOCK_CEILING_SECONDS
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record, verifier_observation_errors
from gate3.runmanifest import build_module_execution_records, build_run_manifest
from gate3.refinement import refine
from gate3.verify import run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

#: The executed-module inventory the authoritative runner persists (`scripts/run-gate3-suite.sh:8`
#: runs exactly `p.stem for p in tests/gate3/test_*.py`).  Task 20 / FR-07 derives completeness and
#: success from the persisted per-module execution records, so an honest chain must carry them.
_EXECUTED_MODULES = sorted(p.stem for p in (REPO_ROOT / "tests" / "gate3").glob("test_*.py"))

#: The STABLE logical-run label, a distinct typed domain from the per-run REVISION identity.  The
#: fixture previously set the label to the revision SHA; FR-07/BLOCKER-7 requires the domains
#: separate, so the honest fixture records the runner-conventional label instead.
LOGICAL_RUN_LABEL = "fx01-absent-typed-fields-suite"

SELECTED_CANDIDATE_SHA = "1ef3d1c81d42cb9a1600b5b77bac6c758be12331"
ATTEMPT_ID = "r6-absent-attempt"
TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}

# The distinct absence axis this lane adds, one per authority-required typed field.
ABSENCE_AXES = {
    "source_bytes_match": "ATTESTATION_OBSERVATION_SOURCE_BYTES_MATCH_ABSENT",
    "stream_identity_matches": "ATTESTATION_OBSERVATION_STREAM_IDENTITY_MATCHES_ABSENT",
    "declared_source_digest": "ATTESTATION_OBSERVATION_DECLARED_SOURCE_DIGEST_ABSENT",
    "measured_source_digest": "ATTESTATION_OBSERVATION_MEASURED_SOURCE_DIGEST_ABSENT",
    "claimed_stream_index": "ATTESTATION_OBSERVATION_CLAIMED_STREAM_INDEX_ABSENT",
    "measured_stream_index": "ATTESTATION_OBSERVATION_MEASURED_STREAM_INDEX_ABSENT",
}
REQUIRED_TYPED_FIELDS = tuple(ABSENCE_AXES)


# --------------------------------------------------------------------------- harness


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


def _honest_chain(work_dir):
    """An otherwise honest, fully bound chain over the selected candidate."""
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
        source_revision_id="r6-absent-revision",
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
    _write_json(work / "container-measurement.json", measurement_record(measurement))
    _write_json(work / "resource-evidence.json", _resource_evidence())
    fixture = generate_fixture("vfr_nonuniform", work, out_name="fixture.mp4")
    build_discriminating_report(
        control_path=selected["path"],
        fixture_path=fixture["path"],
        verifier_attempt_id=ATTEMPT_ID,
        out_dir=str(work),
    )
    # ROOT-AUTHORIZED FIXTURE RE-AUTHORING (gen-2, ledger D2). Assertions unchanged. The manifest is
    # now produced by the authoritative producer: FR-07/FR-08 require the run's REVISION identity
    # (`input_revision_refs`) and a complete recompute-verified `output_artifact_digests` inventory,
    # which `run_manifest.json` (Appendix A.12) makes REQUIRED. The hand-written shorthand omitted
    # both, i.e. it encoded exactly the defect BLOCKER-6/7 closed.
    _write_json(
        work / "run-manifest.json",
        build_run_manifest(
            run_id="fx01-absent-typed-fields",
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
        ),
    )
    # Task 20 / FR-07: persist the DERIVATION source (the per-module execution records) through the
    # shipped Task 19 producer and pass it into the receipt.  The positive control is UNCHANGED; it
    # now exercises the new authority path instead of bypassing it.
    _write_json(
        work / "module-execution-records.json",
        build_module_execution_records(
            run_id="fx01-absent-typed-fields",
            attempt_id=ATTEMPT_ID,
            idempotency_key=LOGICAL_RUN_LABEL,
            candidate_revision=SELECTED_CANDIDATE_SHA,
            records=[{"module": module, "phase": "B", "executed": True,
                      "returncode": 0, "outcome": "PASS"} for module in _EXECUTED_MODULES],
        ),
    )
    report = json.loads((work / "verification-report.json").read_text())
    return {
        "work": work,
        "selected": selected,
        "measurement": measurement,
        "refinement": refinement,
        "report": report,
        "base": {
            "candidate_sha": SELECTED_CANDIDATE_SHA,
            "suite_command": "bash scripts/run-gate3-suite.sh",
            "passed": len(_EXECUTED_MODULES),
            "verifier_report_path": str(work / "verification-report.json"),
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


def _mutated_report(chain, name, mutate):
    document = copy.deepcopy(chain["report"])
    mutate(document["attestation"])
    path = chain["work"] / name
    _write_json(path, document)
    return str(path)


def _drop_field(field):
    """Remove `field` from every observation (the field is absent, not null, not false)."""

    def mutate(attestation):
        for observation in attestation["observations"]:
            observation.pop(field, None)

    return mutate


def _drop_fields(*fields):
    def mutate(attestation):
        for observation in attestation["observations"]:
            for field in fields:
                observation.pop(field, None)

    return mutate


def _outcome_vocabulary(receipt):
    return [receipt.get("m3_blocked_by")] + [str(e) for e in (receipt.get("evidence_errors") or [])]


def _assert_not_claimable(case, receipt, required_axes, *, attack):
    """Absent => fail closed AND every required absence axis is reported."""
    case.assertFalse(
        receipt["m3_would_be_claimable"],
        f"{attack}: receipt must not be claimable; m3_blocked_by={receipt.get('m3_blocked_by')!r} "
        f"evidence_errors={receipt.get('evidence_errors')!r}",
    )
    vocabulary = _outcome_vocabulary(receipt)
    for axis in required_axes:
        case.assertTrue(
            any(str(entry).startswith(axis) for entry in vocabulary),
            f"{attack}: absence is not diagnosable; expected axis {axis!r} in {vocabulary}",
        )


# --------------------------------------------------------------------------- RED regressions


class TestFx01AbsentTypedFields(unittest.TestCase):
    """Absence is never agreement: one permanent regression per authority-required typed field."""

    # ------------------------------------------------------------ positive controls
    def test_honest_bound_chain_with_all_typed_fields_present_is_claimable(self):
        """Control: present-and-equal / present-and-true still claims."""
        with scratch_dir("r6-absent-honest") as d:
            chain = _honest_chain(d)
            observation = chain["report"]["attestation"]["observations"][0]
            for field in REQUIRED_TYPED_FIELDS:
                self.assertIsNotNone(
                    observation.get(field),
                    f"setup: honest observation must carry a non-null {field}",
                )
            receipt = build_receipt(**chain["base"])
            self.assertTrue(
                receipt["m3_would_be_claimable"],
                f"honest bound chain was rejected: m3_blocked_by={receipt.get('m3_blocked_by')!r} "
                f"evidence_errors={receipt.get('evidence_errors')!r}",
            )
            self.assertIsNone(receipt["m3_blocked_by"])

    def test_explicitly_restated_present_and_equal_typed_fields_still_claim(self):
        """Control: the fix must reject ABSENCE, not a re-statement of the honest values."""
        with scratch_dir("r6-absent-restated") as d:
            chain = _honest_chain(d)

            def restate(attestation):
                for observation in attestation["observations"]:
                    observation["source_bytes_match"] = True
                    observation["stream_identity_matches"] = True
                    observation["declared_source_digest"] = observation["measured_source_digest"]
                    observation["claimed_stream_index"] = observation["measured_stream_index"]

            path = _mutated_report(chain, "report-restated.json", restate)
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            self.assertTrue(
                receipt["m3_would_be_claimable"],
                f"present-and-equal typed fields were rejected: "
                f"m3_blocked_by={receipt.get('m3_blocked_by')!r} "
                f"evidence_errors={receipt.get('evidence_errors')!r}",
            )

    # ------------------------------------------------ one regression per required field
    def test_absent_declared_source_digest_fails_closed_and_is_diagnosable(self):
        with scratch_dir("r6-absent-declared-digest") as d:
            chain = _honest_chain(d)
            path = _mutated_report(chain, "report.json", _drop_field("declared_source_digest"))
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                (ABSENCE_AXES["declared_source_digest"],),
                attack="observation omits declared_source_digest",
            )

    def test_absent_measured_source_digest_fails_closed_and_is_diagnosable(self):
        with scratch_dir("r6-absent-measured-digest") as d:
            chain = _honest_chain(d)
            path = _mutated_report(chain, "report.json", _drop_field("measured_source_digest"))
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                (ABSENCE_AXES["measured_source_digest"],),
                attack="observation omits measured_source_digest",
            )

    def test_absent_claimed_stream_index_fails_closed_and_is_diagnosable(self):
        with scratch_dir("r6-absent-claimed-stream") as d:
            chain = _honest_chain(d)
            path = _mutated_report(chain, "report.json", _drop_field("claimed_stream_index"))
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                (ABSENCE_AXES["claimed_stream_index"],),
                attack="observation omits claimed_stream_index",
            )

    def test_absent_measured_stream_index_fails_closed_and_is_diagnosable(self):
        with scratch_dir("r6-absent-measured-stream") as d:
            chain = _honest_chain(d)
            path = _mutated_report(chain, "report.json", _drop_field("measured_stream_index"))
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                (ABSENCE_AXES["measured_stream_index"],),
                attack="observation omits measured_stream_index",
            )

    def test_absent_source_bytes_match_fails_closed_and_is_diagnosable(self):
        with scratch_dir("r6-absent-source-bytes-bool") as d:
            chain = _honest_chain(d)
            path = _mutated_report(chain, "report.json", _drop_field("source_bytes_match"))
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                (ABSENCE_AXES["source_bytes_match"],),
                attack="observation omits source_bytes_match",
            )

    def test_absent_stream_identity_matches_fails_closed_and_is_diagnosable(self):
        with scratch_dir("r6-absent-stream-identity-bool") as d:
            chain = _honest_chain(d)
            path = _mutated_report(chain, "report.json", _drop_field("stream_identity_matches"))
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                (ABSENCE_AXES["stream_identity_matches"],),
                attack="observation omits stream_identity_matches",
            )

    # ------------------------------------- the reproduced `None == None` claimable holes
    def test_absent_digest_pair_is_never_treated_as_agreement(self):
        """Pre-fix REPRODUCED hole: omitting BOTH digest fields left `m3_would_be_claimable=True`."""
        with scratch_dir("r6-absent-digest-pair") as d:
            chain = _honest_chain(d)
            path = _mutated_report(
                chain,
                "report.json",
                _drop_fields("declared_source_digest", "measured_source_digest"),
            )
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                (
                    ABSENCE_AXES["declared_source_digest"],
                    ABSENCE_AXES["measured_source_digest"],
                ),
                attack="observation omits declared AND measured source digest",
            )

    def test_absent_stream_pair_is_never_treated_as_agreement(self):
        """Pre-fix REPRODUCED hole: omitting both stream fields plus the persisted measurement's
        `stream_index` left `m3_would_be_claimable=True` (`None == None` on every stream term)."""
        with scratch_dir("r6-absent-stream-pair") as d:
            chain = _honest_chain(d)
            path = _mutated_report(
                chain,
                "report.json",
                _drop_fields("claimed_stream_index", "measured_stream_index"),
            )
            measurement = json.loads(
                pathlib.Path(chain["base"]["container_measurement_path"]).read_text()
            )
            measurement.pop("stream_index", None)
            measurement_path = chain["work"] / "measurement-no-stream.json"
            _write_json(measurement_path, measurement)
            receipt = build_receipt(
                **{
                    **chain["base"],
                    "verifier_report_path": path,
                    "container_measurement_path": str(measurement_path),
                }
            )
            _assert_not_claimable(
                self,
                receipt,
                (
                    ABSENCE_AXES["claimed_stream_index"],
                    ABSENCE_AXES["measured_stream_index"],
                ),
                attack="observation omits claimed AND measured stream index",
            )

    def test_null_valued_typed_field_is_absent_not_agreement(self):
        """`{"declared_source_digest": null}` is absence, not a matching `None == None`."""
        with scratch_dir("r6-absent-null-digest") as d:
            chain = _honest_chain(d)

            def nullify(attestation):
                for observation in attestation["observations"]:
                    observation["declared_source_digest"] = None
                    observation["measured_source_digest"] = None

            path = _mutated_report(chain, "report.json", nullify)
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                (
                    ABSENCE_AXES["declared_source_digest"],
                    ABSENCE_AXES["measured_source_digest"],
                ),
                attack="observation records null (not absent, not equal) digests",
            )


class TestFx01AbsentTypedFieldsDerivationSemantics(unittest.TestCase):
    """The derivation term itself must implement the owner's three states per field."""

    @staticmethod
    def _observation(**overrides):
        observation = {
            "refinement_id": "ref",
            "source_bytes_match": True,
            "stream_identity_matches": True,
            "endpoints_are_pts_members": True,
            "declared_source_digest": "d" * 64,
            "measured_source_digest": "d" * 64,
            "claimed_stream_index": 0,
            "measured_stream_index": 0,
        }
        observation.update(overrides)
        return observation

    def _errors(self, observation):
        return verifier_observation_errors(
            {"observations": [observation]}, subject_ref="ref", stream_index=None
        )

    def test_state_1_present_and_equal_is_accepted(self):
        self.assertEqual(
            self._errors(self._observation()),
            [],
            "present-and-equal typed fields must not raise a derivation error",
        )

    def test_state_2_present_and_unequal_fails_closed_without_an_absence_axis(self):
        errors = self._errors(
            self._observation(claimed_stream_index=7, measured_stream_index=0)
        )
        self.assertTrue(
            any(e.startswith("ATTESTATION_OBSERVATION_INCONSISTENT:STREAM_IDENTITY_NOT_VERIFIED")
                for e in errors),
            errors,
        )
        self.assertFalse(
            any("_ABSENT" in e for e in errors),
            f"a present-but-unequal value must not be reported as absent: {errors}",
        )

    def test_state_3_absent_fails_closed_with_its_own_axis(self):
        observation = self._observation()
        observation.pop("claimed_stream_index")
        observation.pop("measured_stream_index")
        errors = self._errors(observation)
        self.assertTrue(
            any(e.startswith(ABSENCE_AXES["claimed_stream_index"]) for e in errors),
            f"absent claimed_stream_index is not diagnosable: {errors}",
        )
        self.assertTrue(
            any(e.startswith(ABSENCE_AXES["measured_stream_index"]) for e in errors),
            f"absent measured_stream_index is not diagnosable: {errors}",
        )

    def test_absent_digest_pair_is_not_agreement(self):
        observation = self._observation()
        observation.pop("declared_source_digest")
        observation.pop("measured_source_digest")
        errors = self._errors(observation)
        self.assertTrue(
            any(e.startswith(ABSENCE_AXES["declared_source_digest"]) for e in errors),
            f"absent declared_source_digest is not diagnosable: {errors}",
        )
        self.assertTrue(
            any(e.startswith(ABSENCE_AXES["measured_source_digest"]) for e in errors),
            f"absent measured_source_digest is not diagnosable: {errors}",
        )
        self.assertTrue(
            any(e.startswith("ATTESTATION_OBSERVATION_INCONSISTENT:SOURCE_BYTES_NOT_VERIFIED")
                for e in errors),
            f"an absent declared/measured digest pair must also fail the derivation term: {errors}",
        )


if __name__ == "__main__":
    unittest.main()
