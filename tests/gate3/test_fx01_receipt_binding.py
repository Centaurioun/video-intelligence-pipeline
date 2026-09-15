"""FX-1 RED/GREEN — a receipt must not be claimable over an attestation that records its own
verification failure.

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

FX-1 (certifier B, `certification-round-1/memos/C-B-adversarial-falsegreen.md:23-40`) and the
root's exploit verification (`ledger.md` §17) both record that the frozen code returns
`m3_would_be_claimable: true` / `m3_blocked_by: null` for an attestation whose observations record
`source_bytes_match is False`, `stream_identity_matches is False`, or a `measured_stream_index`
the named bytes do not have, and for an attestation that names a foreign `verifier_attempt_id`.

Owner requirement for this lane (remediation generation 1, D1): `build_receipt` must not treat
`agreement == "AGREE"` as sufficient.  Every observation's `source_bytes_match`,
`stream_identity_matches` and (where applicable) `tail_matches_measured_tail` must be truthy; each
observation's `measured_stream_index` must equal the persisted measurement's stream; and the
observed summary booleans must be *derived* from the observation's own typed fields rather than
trusted as self-declaration (a plain truthiness test leaves FX-1's stream forgery open, because a
forger tampers the summary boolean and the typed fields consistently).

RESOLVED (lane R9, RR-1 + RR-6): the owner requirement that "the attestation's
`verifier_attempt_id` must equal the expected attempt when one is supplied" is now ENFORCED in
`src/gate3/receipt.py`, and this module's honest chain supplies the run attempt to the producer, so
`test_attestation_attempt_is_bound_to_the_run_attempt` asserts the binding itself.  No existing test
assertion was weakened, skipped or deleted.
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
from gate3.receipt import build_receipt, measurement_record
from gate3.runmanifest import build_module_execution_records, build_run_manifest
from gate3.refinement import refine
from gate3.verify import run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

#: The executed-module inventory the authoritative runner persists (`scripts/run-gate3-suite.sh:8`
#: runs exactly `p.stem for p in tests/gate3/test_*.py`).  Task 20 / FR-07 derives completeness and
#: success from the persisted per-module execution records, so an honest chain must carry them.
_EXECUTED_MODULES = sorted(
    p.stem for p in (REPO_ROOT / "tests" / "gate3").glob("test_*.py")
)

#: The STABLE logical-run label (`runmanifest.build_run_manifest`'s `idempotency_key`), which is a
#: distinct typed domain from the per-run REVISION identity (`input_revision_refs`).  The fixture
#: previously set the label to the revision SHA, which conflated the two domains; FR-07/BLOCKER-7
#: requires them separate, so the honest fixture records the runner-conventional label instead.
LOGICAL_RUN_LABEL = "fx01-receipt-binding-suite"

# The honest "selected candidate" scalar and the run/refinement attempt identity.
SELECTED_CANDIDATE_SHA = "1ef3d1c81d42cb9a1600b5b77bac6c758be12331"
ATTEMPT_ID = "fx01-attempt"
TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}

# Axis names this lane's receipt must report.  The observation axis is emitted with a stable
# prefix and a per-finding suffix, so a prefix match is the honest test.
OBSERVATION_AXIS = ("ATTESTATION_OBSERVATION_INCONSISTENT",)
STREAM_AXIS = ("MEASUREMENT_STREAM_INDEX_MISMATCH",)
STREAM_FORGERY_AXIS = OBSERVATION_AXIS + STREAM_AXIS


def _write_json(path, payload):
    pathlib.Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True))


def _resource_evidence(*, wall=1.0, disk=1.0, children=MAX_CONCURRENCY, failure=None):
    """Persisted resource evidence in the authoritative `gate3.lease.Lease.evidence()` shape."""
    return {
        "observed_wall_clock_seconds": wall,
        "observed_peak_disk_mib": disk,
        "observed_max_heavy_children": children,
        "configured_concurrency": MAX_CONCURRENCY,
        "ceilings": {
            "wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS,
            "disk_mib": DISK_CEILING_MIB,
            "concurrency": MAX_CONCURRENCY,
        },
        "resource_failure": failure,
    }


def _outcome_vocabulary(receipt):
    return [receipt.get("m3_blocked_by")] + [str(e) for e in (receipt.get("evidence_errors") or [])]


def _assert_not_claimable(case, receipt, axis_prefixes, *, attack):
    case.assertFalse(
        receipt["m3_would_be_claimable"],
        f"{attack}: receipt must not be claimable; m3_blocked_by={receipt.get('m3_blocked_by')!r} "
        f"evidence_errors={receipt.get('evidence_errors')!r}",
    )
    vocabulary = _outcome_vocabulary(receipt)
    case.assertTrue(
        any(str(v).startswith(prefix) for v in vocabulary for prefix in axis_prefixes),
        f"{attack}: receipt blocked without reporting the attacked binding axis; expected one of "
        f"{list(axis_prefixes)} in {vocabulary}",
    )


def _honest_chain(work_dir):
    """An otherwise honest, fully bound chain over the selected candidate.

    The run manifest is honest (`failures` empty, `modules_executed` recorded) and names the
    selected candidate, so candidate identity and suite completeness are the axes under test only
    when a case deliberately attacks them.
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
        source_revision_id="fx01-revision",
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
    # ROOT-AUTHORIZED FIXTURE RE-AUTHORING (gen-2, ledger D2). Assertion unchanged. The manifest is
    # now produced by the authoritative producer: FR-07/FR-08 require the run's REVISION identity
    # (`input_revision_refs`) and a complete recompute-verified `output_artifact_digests` inventory,
    # which `run_manifest.json` (Appendix A.12) makes REQUIRED. The previous hand-written
    # shorthand omitted both, i.e. it encoded exactly the defect BLOCKER-6/7 closed.
    _write_json(
        work / "run-manifest.json",
        build_run_manifest(
            run_id="fx01-receipt-binding",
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
    # Task 20 / FR-07: completeness and success are DERIVED from the persisted per-module execution
    # records, so the honest chain persists a REAL attempt-bound collection through the shipped
    # producer.  The positive control below is UNCHANGED; it now exercises the new authority path
    # instead of bypassing it, and the attacks below remain the only variable.
    _write_json(
        work / "module-execution-records.json",
        build_module_execution_records(
            run_id="fx01-receipt-binding",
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
    """Persist a copy of the honest verifier report with `mutate(attestation)` applied."""
    document = copy.deepcopy(chain["report"])
    mutate(document["attestation"])
    path = chain["work"] / name
    _write_json(path, document)
    return str(path)


def _flip(attestation, field, value):
    for observation in attestation["observations"]:
        observation[field] = value


class TestFx01ReceiptBinding(unittest.TestCase):
    # --------------------------------------------------------------- positive control
    def test_honest_bound_chain_is_claimable(self):
        """Control: the untouched honest chain must stay claimable, so the attacks below are the
        only variable."""
        with scratch_dir("fx01-honest") as d:
            chain = _honest_chain(d)
            receipt = build_receipt(**chain["base"])
            self.assertTrue(
                receipt["m3_would_be_claimable"],
                f"honest bound chain was rejected: m3_blocked_by={receipt.get('m3_blocked_by')!r} "
                f"evidence_errors={receipt.get('evidence_errors')!r}",
            )
            self.assertIsNone(receipt["m3_blocked_by"])

    # -------------------------------------------------- RED: observation outcome contradictions
    def test_observation_recording_source_bytes_failure_blocks_claimability(self):
        """FX-1 attack C: `source_bytes_match=False` while `agreement` stays `AGREE`."""
        with scratch_dir("fx01-source-bytes") as d:
            chain = _honest_chain(d)
            path = _mutated_report(
                chain, "report-source-bytes.json", lambda a: _flip(a, "source_bytes_match", False)
            )
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                OBSERVATION_AXIS,
                attack="attestation observation records source_bytes_match=False",
            )

    def test_observation_recording_stream_identity_failure_blocks_claimability(self):
        """FX-1 attack C: `stream_identity_matches=False` while `agreement` stays `AGREE`."""
        with scratch_dir("fx01-stream-identity") as d:
            chain = _honest_chain(d)
            path = _mutated_report(
                chain,
                "report-stream-identity.json",
                lambda a: _flip(a, "stream_identity_matches", False),
            )
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                OBSERVATION_AXIS,
                attack="attestation observation records stream_identity_matches=False",
            )

    def test_observation_recording_tail_failure_blocks_claimability(self):
        """FX-1 attack C: `tail_matches_measured_tail=False` while `agreement` stays `AGREE`."""
        with scratch_dir("fx01-tail") as d:
            chain = _honest_chain(d)
            path = _mutated_report(
                chain,
                "report-tail.json",
                lambda a: _flip(a, "tail_matches_measured_tail", False),
            )
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                OBSERVATION_AXIS,
                attack="attestation observation records tail_matches_measured_tail=False",
            )

    def test_observation_recording_endpoint_failure_blocks_claimability(self):
        """FX-1 attack C variant: `endpoints_are_pts_members=False` with `agreement == AGREE`."""
        with scratch_dir("fx01-endpoints") as d:
            chain = _honest_chain(d)
            path = _mutated_report(
                chain,
                "report-endpoints.json",
                lambda a: _flip(a, "endpoints_are_pts_members", False),
            )
            receipt = build_receipt(**{**chain["base"], "verifier_report_path": path})
            _assert_not_claimable(
                self,
                receipt,
                OBSERVATION_AXIS,
                attack="attestation observation records endpoints_are_pts_members=False",
            )

    def test_observation_summary_boolean_contradicting_its_own_typed_fields_blocks_claimability(self):
        """FX-1 attack D: an internally inconsistent observation must not ride on its summary bit.

        The honest observation carries `claimed_stream_index == measured_stream_index == 0` and
        `stream_identity_matches is True`.  Here the attacker tampers `measured_stream_index` to a
        stream the named bytes do not have and leaves the summary boolean at `True`; a receipt that
        only tests the summary boolean for truthiness accepts this, which is FX-1's core
        self-declaration defect.
        """
        with scratch_dir("fx01-stream-forgery") as d:
            chain = _honest_chain(d)

            def mutate(attestation):
                for observation in attestation["observations"]:
                    observation["measured_stream_index"] = 1

            path = _mutated_report(chain, "report-stream-forgery.json", mutate)
            measurement = json.loads(
                pathlib.Path(chain["base"]["container_measurement_path"]).read_text()
            )
            measurement["stream_index"] = 1
            _write_json(chain["work"] / "measurement-stream1.json", measurement)
            receipt = build_receipt(
                **{
                    **chain["base"],
                    "verifier_report_path": path,
                    "container_measurement_path": str(chain["work"] / "measurement-stream1.json"),
                }
            )
            _assert_not_claimable(
                self,
                receipt,
                STREAM_FORGERY_AXIS,
                attack="observation summary boolean contradicts its own claimed/measured stream",
            )

    # ------------------------------------------------- ALREADY_PASSES: fail-closed regression locks
    def test_observation_stream_disagreeing_with_persisted_measurement_blocks_claimability(self):
        """Lock: a declared stream the persisted measurement does not carry already fails closed."""
        with scratch_dir("fx01-stream-declared") as d:
            chain = _honest_chain(d)
            measurement = json.loads(
                pathlib.Path(chain["base"]["container_measurement_path"]).read_text()
            )
            measurement["stream_index"] = 1
            _write_json(chain["work"] / "measurement-stream1-only.json", measurement)
            receipt = build_receipt(
                **{
                    **chain["base"],
                    "container_measurement_path": str(chain["work"] / "measurement-stream1-only.json"),
                }
            )
            _assert_not_claimable(
                self,
                receipt,
                STREAM_AXIS,
                attack="persisted measurement declares a stream the observation did not measure",
            )

    def test_attestation_attempt_is_bound_to_the_run_attempt(self):
        """D1(c) closed: the honest attestation records the run attempt, not a minted identity."""
        with scratch_dir("fx01-attempt-identity") as d:
            chain = _honest_chain(d)
            attestation_attempt = chain["report"]["attestation"]["verifier_attempt_id"]
            self.assertEqual(
                attestation_attempt,
                chain["base"]["expected_verifier_attempt_id"],
                "the producer must record the caller/run-supplied attempt identity verbatim",
            )


if __name__ == "__main__":
    unittest.main()
