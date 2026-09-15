"""FR-07 RED — exact receipt candidate/run/suite/evidence binding.

Lane: R07-fr07-receipt-claimability (kind RED, tests only).
Run: run-20260914-gate3-selected-implementation-v1.
Base SHA: 1ef3d1c81d42cb9a1600b5b77bac6c758be12331.

FR-07 binding acceptance (SELECTED_CANDIDATE_EXECUTION_CONTRACT.md, FR-07):
  "wrong SHA, fake pass count, missing/mismatched manifest, absent measurement path, exact B2
   wrong-byte attack, tampered strings/digests all block claimability."
FR-07 required result:
  "receipt consumes exact persisted run manifest for exact selected candidate/attempt and derives
   completeness/success from attributable evidence."

Assertions are on `build_receipt`'s OUTCOME fields only (`m3_would_be_claimable`, `m3_blocked_by`,
`evidence_errors`) because `src/gate3/receipt.py` `build_receipt` is jointly owned by FR-06/07/08/09/15
(root ruling R-02.a).

INTERFACE_ASSUMED (documented, per lane packet; see the lane memo for the full list):
  * an unclaimable receipt must report the attacked binding axis in `m3_blocked_by` or
    `evidence_errors` — blocking "for some unrelated reason" is not sufficient evidence that the
    wrong SHA / unattributable pass count / unbound B2 evidence / inconsistent resource record was
    actually detected;
  * `candidate_sha='UNBOUND'` and the git null oid must be rejected as unbound caller scalars;
  * suite completeness must come from a persisted, attributable suite record, never a caller int;
  * the B2 control container must be the selected candidate's measured container bytes
    (cross-check against the persisted container measurement),
  * the B2 report must carry an exact attempt binding;
  * resource consistency must be recomputed against the recorded ceilings.

This module deliberately does NOT author the six dependency-blocked cases (missing/mismatched run
manifest, manifest digest recompute, B2 digests in the manifest inventory, technical-QC/round-trip
evidence, receipt schema validation, self-consistent attestation forgery). They are recorded in the
lane memo as BLOCKED_ON(FR-06/08/09/10/14/15) with their intended assertions.
"""
import ast
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import sys
import unittest
from unittest import mock

from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import REPORT_NAME, build_discriminating_report
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.lease import DISK_CEILING_MIB, MAX_CONCURRENCY, WALL_CLOCK_CEILING_SECONDS
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import refine
from gate3.verify import run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

# A real, reachable 40-hex commit identity, used as the honest "selected candidate" scalar.
SELECTED_CANDIDATE_SHA = "1ef3d1c81d42cb9a1600b5b77bac6c758be12331"
# The git null object id: syntactically 40-hex but bound to nothing (FR-07 "wrong SHA").
WRONG_CANDIDATE_SHA = "0" * 40
ATTEMPT_ID = "fr07-attempt"
TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}

# Authority-derived binding axes. The first entry of each tuple is the canonical assumed name; the
# remaining entries are admissible synonyms for the same clause, so a GREEN owner is not forced into
# one spelling while the receipt is still required to report the attacked axis.
WRONG_SHA_AXIS = (
    "CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA",
    "CANDIDATE_SHA_NOT_BOUND",
    "RUN_MANIFEST_FILE_ABSENT",
    "NO_RUN_MANIFEST",
    "RUN_MANIFEST_REQUIRED",
)
UNBOUND_SHA_AXIS = ("CANDIDATE_SHA_UNBOUND", "CANDIDATE_SHA_NOT_BOUND")
SUITE_AXIS = (
    "SUITE_COMPLETENESS_NOT_DERIVED",
    "SUITE_EVIDENCE_ABSENT",
    "SUITE_COMPLETENESS_UNATTRIBUTABLE",
    "RUN_MANIFEST_FILE_ABSENT",
    "NO_RUN_MANIFEST",
)
B2_BINDING_AXIS = (
    "DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE",
    "DISCRIMINATING_EVIDENCE_NOT_BOUND_TO_SELECTED_CANDIDATE",
    "DISCRIMINATING_CONTROL_NOT_SELECTED_CANDIDATE",
    "B2_CONTROL_NOT_SELECTED_CANDIDATE",
)
B2_ATTEMPT_AXIS = (
    "B2_EVIDENCE_ATTEMPT_UNBOUND",
    "DISCRIMINATING_ATTEMPT_UNBOUND",
    "B2_ATTEMPT_NOT_BOUND",
    "DISCRIMINATING_ATTEMPT_NOT_BOUND",
)
RESOURCE_AXIS = (
    "RESOURCE_EVIDENCE_SELF_INCONSISTENT",
    "RESOURCE_FAILURE",
    "RESOURCE_CONSISTENCY_VIOLATION",
    "RESOURCE_CEILING_EXCEEDED",
)
MEASUREMENT_AXIS = ("CONTAINER_MEASUREMENT_FILE_ABSENT", "NO_CONTAINER_MEASUREMENT")
DIGEST_TAMPER_AXIS = ("NAMED_INPUT_DIGEST_MISMATCH", "VERIFIER_REPORT_INVALID")
ATTEMPT_MISMATCH_AXIS = ("WRONG_RUN_ATTEMPT", "NO_DISCRIMINATING_VFR")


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


def _write_json(path, payload):
    pathlib.Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True))


def _outcome_vocabulary(receipt):
    """Every binding reason `build_receipt` reported, independent of which gate fired first."""
    return [receipt.get("m3_blocked_by")] + list(receipt.get("evidence_errors") or [])


def _assert_not_claimable(case, receipt, expected_names, *, attack):
    case.assertFalse(
        receipt["m3_would_be_claimable"],
        f"{attack}: receipt must not be claimable; "
        f"m3_blocked_by={receipt.get('m3_blocked_by')!r} evidence_errors={receipt.get('evidence_errors')!r}",
    )
    vocabulary = _outcome_vocabulary(receipt)
    case.assertTrue(
        any(name in vocabulary for name in expected_names),
        f"{attack}: receipt blocked without reporting the attacked binding axis; "
        f"expected one of {list(expected_names)} in {vocabulary}",
    )


def _build_honest_chain(work_dir):
    """Honest persisted chain for the selected candidate, plus the attack fixtures.

    Recipe mirrors tests/gate3/test_receipt.py:12-14 (root-reserved, unedited) so the only variable
    between the honest baseline and each attack is the attacked axis.
    """
    work = pathlib.Path(work_dir)
    selected = generate_fixture("cfr_4s_shape", work, out_name="selected-candidate.mp4")
    measurement = parse_iso_bmff_timing(selected["path"])
    table = PtsTable(TimeBase(1, measurement["media_timescale"]), measurement["pts_ticks"])
    refinement = refine(
        table,
        (0, 50),
        attempt_id=ATTEMPT_ID,
        tool_identity=TOOL,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id="fr07-revision",
        source_content_digest=selected["sha256"],
        stream_index=0,
        container_path=selected["path"],
    )
    run_verification(
        evidence_dir=str(work),
        subjects=[refinement],
        container_path=selected["path"],
        attempt_id=ATTEMPT_ID,
    )
    _write_json(work / "container-measurement.json", measurement_record(measurement))
    _write_json(work / "resource-evidence.json", _resource_evidence())

    # ROOT REPAIR (R1-reported vacuous case). Previously this chain passed NO run manifest, so every
    # receipt blocked incidentally with RUN_MANIFEST_FILE_ABSENT — a member of this module's own
    # SUITE_AXIS tuple — which made the fake-pass case green without ever exercising the binding.
    # The chain now persists an HONEST manifest so the attacked axis is the real one.
    _write_json(work / "run-manifest.json", {
        "run_id": "fr07-run",
        "idempotency_key": SELECTED_CANDIDATE_SHA,
        "attempt_id": ATTEMPT_ID,
        "input_revision_refs": [SELECTED_CANDIDATE_SHA],
        "failures": [],
        "tool_runtime_observations": {"modules_executed": 7, "tests_passed": 1},
    })

    # Attack fixture: a resource record whose self-declared `resource_failure` is null while every
    # observed value breaches the authoritative ceiling recorded in the same record.
    _write_json(
        work / "resource-evidence-inconsistent.json",
        _resource_evidence(wall=9999.0, disk=9999.0, children=7),
    )

    # Attack fixture: one-sided persisted digest tamper (measurement file only).
    tampered_measurement = measurement_record(measurement)
    tampered_measurement["source_bytes_sha256"] = "f" * 64
    _write_json(work / "container-measurement-tampered.json", tampered_measurement)

    fixture = generate_fixture("vfr_nonuniform", work, out_name="fixture.mp4")
    build_discriminating_report(
        control_path=selected["path"],
        fixture_path=fixture["path"],
        verifier_attempt_id=ATTEMPT_ID,
        out_dir=str(work),
    )

    # Attack fixture: a fully self-consistent B2 evidence pair over a DIFFERENT control candidate.
    other_control = generate_fixture("cfr_30000_1001", work, out_name="other-control.mp4")
    other_out = work / "b2-other-candidate"
    build_discriminating_report(
        control_path=other_control["path"],
        fixture_path=fixture["path"],
        verifier_attempt_id=ATTEMPT_ID,
        out_dir=str(other_out),
    )

    return {
        "selected": selected,
        "fixture": fixture,
        "other_control": other_control,
        "other_report_path": str(other_out / REPORT_NAME),
        "refinement": refinement,
        "base": {
            "candidate_sha": SELECTED_CANDIDATE_SHA,
            "suite_command": "bash scripts/run-gate3-suite.sh",
            "passed": 1,
            "verifier_report_path": str(work / "verification-report.json"),
            "container_measurement_path": str(work / "container-measurement.json"),
            "resource_evidence_path": str(work / "resource-evidence.json"),
            "subject_ref": refinement["refinement_id"],
            "discriminating_report_path": str(work / REPORT_NAME),
            "expected_verifier_attempt_id": ATTEMPT_ID,
            "control_container_path": selected["path"],
            "fixture_container_path": fixture["path"],
            "run_manifest_path": str(work / "run-manifest.json"),
        },
    }


def _load_entry_point():
    """Import scripts/make-gate3-receipt.py in-process (production-shaped path)."""
    path = REPO_ROOT / "scripts" / "make-gate3-receipt.py"
    spec = importlib.util.spec_from_file_location("fr07_make_gate3_receipt", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestFr07ReceiptClaimability(unittest.TestCase):
    # ---------------------------------------------------------------- RED: candidate identity
    def test_wrong_selected_candidate_sha_blocks_claimability(self):
        with scratch_dir("fr07-wrong-sha") as d:
            chain = _build_honest_chain(d)
            rc = build_receipt(**{**chain["base"], "candidate_sha": WRONG_CANDIDATE_SHA})
            _assert_not_claimable(
                self, rc, WRONG_SHA_AXIS, attack="wrong selected candidate SHA (git null oid)"
            )

    def test_unbound_sentinel_candidate_sha_blocks_claimability(self):
        with scratch_dir("fr07-unbound-sha") as d:
            chain = _build_honest_chain(d)
            rc = build_receipt(**{**chain["base"], "candidate_sha": "UNBOUND"})
            _assert_not_claimable(
                self, rc, UNBOUND_SHA_AXIS, attack="candidate_sha='UNBOUND' sentinel"
            )

    def test_production_shaped_entry_point_unbound_sha_blocks_claimability(self):
        """L07's live false-GREEN path: `make-gate3-receipt.py --candidate-sha UNBOUND --passed 1`."""
        with scratch_dir("fr07-entry-point") as d:
            work = pathlib.Path(d)
            evidence = work / "docs" / "gate3" / "evidence"
            evidence.mkdir(parents=True, exist_ok=True)
            _write_json(evidence / "lease-evidence.json", _resource_evidence())
            # `gate3.verify.scan_gate_sources()` resolves "src/gate3" relative to cwd; symlink the
            # real sources so ownership/independence checks run honestly and nothing is written
            # inside the repository.
            os.symlink(REPO_ROOT / "src", work / "src")
            module = _load_entry_point()
            captured = io.StringIO()
            with contextlib.chdir(work), mock.patch.object(
                sys,
                "argv",
                ["make-gate3-receipt.py", "--candidate-sha", "UNBOUND", "--passed", "1"],
            ), contextlib.redirect_stdout(captured):
                exit_code = module.main()
            outcome = json.loads(captured.getvalue())
            self.assertNotEqual(
                exit_code,
                0,
                f"make-gate3-receipt.py must exit non-zero for candidate_sha='UNBOUND'; "
                f"outcome={outcome!r}",
            )
            _assert_not_claimable(
                self, outcome, UNBOUND_SHA_AXIS, attack="make-gate3-receipt.py --candidate-sha UNBOUND"
            )

    # ---------------------------------------------------------------- RED: suite completeness
    def test_fake_pass_count_without_attributable_suite_evidence_blocks_claimability(self):
        with scratch_dir("fr07-fake-pass") as d:
            chain = _build_honest_chain(d)
            rc = build_receipt(**{**chain["base"], "passed": 10**6})
            _assert_not_claimable(
                self,
                rc,
                SUITE_AXIS,
                attack="caller pass count 10**6 with no attributable suite evidence",
            )

    # ---------------------------------------------------------------- RED: B2 run/attempt binding
    def test_b2_evidence_not_bound_to_selected_candidate_blocks_claimability(self):
        """Self-consistent B2 evidence over a DIFFERENT control candidate must not be reusable.

        This pins FR-07's remaining binding gap, not the already-closed classification check in the
        root-reserved tests/gate3/test_m3_discriminating_vfr.py:37-62. The other-candidate pair is
        honest and the B2 report verifies on its own bytes; only its relation to the selected
        candidate's persisted container measurement is missing.
        """
        with scratch_dir("fr07-b2-unbound-candidate") as d:
            chain = _build_honest_chain(d)
            rc = build_receipt(
                **{
                    **chain["base"],
                    "discriminating_report_path": chain["other_report_path"],
                    "control_container_path": chain["other_control"]["path"],
                }
            )
            _assert_not_claimable(
                self,
                rc,
                B2_BINDING_AXIS,
                attack="B2 evidence over a control container that is not the selected candidate",
            )

    def test_b2_attempt_binding_omitted_blocks_claimability(self):
        with scratch_dir("fr07-b2-unbound-attempt") as d:
            chain = _build_honest_chain(d)
            rc = build_receipt(**{**chain["base"], "expected_verifier_attempt_id": None})
            _assert_not_claimable(
                self,
                rc,
                B2_ATTEMPT_AXIS,
                attack="B2 attempt binding omitted (expected_verifier_attempt_id=None)",
            )

    # ---------------------------------------------------------------- RED: resource consistency
    def test_self_inconsistent_resource_evidence_blocks_claimability(self):
        with scratch_dir("fr07-resource-inconsistent") as d:
            chain = _build_honest_chain(d)
            rc = build_receipt(
                **{
                    **chain["base"],
                    "resource_evidence_path": str(
                        pathlib.Path(d) / "resource-evidence-inconsistent.json"
                    ),
                }
            )
            _assert_not_claimable(
                self,
                rc,
                RESOURCE_AXIS,
                attack="resource evidence breaching every ceiling while declaring resource_failure=null",
            )

    # ------------------------------------------------- ALREADY_PASSES: fail-closed regression locks
    def test_absent_measurement_path_blocks_claimability(self):
        """Already fail-closed at base; locked as an FR-07 regression guard."""
        with scratch_dir("fr07-absent-measurement") as d:
            chain = _build_honest_chain(d)
            rc = build_receipt(
                **{
                    **chain["base"],
                    "container_measurement_path": str(pathlib.Path(d) / "absent-measurement.json"),
                }
            )
            _assert_not_claimable(
                self, rc, MEASUREMENT_AXIS, attack="absent container measurement path"
            )

    def test_one_sided_persisted_digest_tamper_blocks_claimability(self):
        """Already fail-closed at base (one-sided half of the digest clause)."""
        with scratch_dir("fr07-one-sided-digest-tamper") as d:
            chain = _build_honest_chain(d)
            rc = build_receipt(
                **{
                    **chain["base"],
                    "container_measurement_path": str(
                        pathlib.Path(d) / "container-measurement-tampered.json"
                    ),
                }
            )
            _assert_not_claimable(
                self, rc, DIGEST_TAMPER_AXIS, attack="one-sided persisted measurement digest tamper"
            )

    def test_b2_attempt_mismatch_blocks_claimability(self):
        """Already fail-closed at base; shows the supplied-attempt check works, isolating the gap
        proved by test_b2_attempt_binding_omitted_blocks_claimability."""
        with scratch_dir("fr07-b2-attempt-mismatch") as d:
            chain = _build_honest_chain(d)
            rc = build_receipt(**{**chain["base"], "expected_verifier_attempt_id": "other-attempt"})
            _assert_not_claimable(
                self, rc, ATTEMPT_MISMATCH_AXIS, attack="B2 report attempt != selected attempt"
            )

    # --------------------------------------- ALREADY_PASSES: Candidate-B REJECT structural guard
    def test_no_parallel_candidate_b_receipt_authority(self):
        """Contract §5 row 'B2 implementation as parallel authority | REJECT'.

        Candidate B's `bind_receipt_evidence` / `build_receipt` must never appear as a second
        canonical receipt-authority entry point.
        """
        self.assertFalse(
            (REPO_ROOT / "src" / "gate3_challenger_b").exists(),
            "forbidden Candidate-B production namespace present under src/",
        )
        self.assertFalse(
            (REPO_ROOT / "tests" / "gate3_challenger_b").exists(),
            "forbidden Candidate-B test namespace present under tests/",
        )
        owners = []
        for root in ("src", "scripts"):
            for path in sorted((REPO_ROOT / root).rglob("*.py")):
                tree = ast.parse(path.read_text(), filename=str(path))
                for node in tree.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in {
                        "build_receipt",
                        "bind_receipt_evidence",
                    }:
                        owners.append(f"{path.relative_to(REPO_ROOT)}:{node.name}")
        self.assertEqual(owners, ["src/gate3/receipt.py:build_receipt"], owners)


if __name__ == "__main__":
    unittest.main()
