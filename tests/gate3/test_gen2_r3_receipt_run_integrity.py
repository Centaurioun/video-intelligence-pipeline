"""Gen-2 RED lane R3 — receipt / run-manifest / resource integrity.

Lane: R3-receipt-run (kind RED, tests only).
Run: run-20260914-gate3-selected-implementation-v1 (generation 2).
Branch: gen2/R3-receipt-run.
Exact base SHA: 6a38c5522ccac6c385bbcd567aa08633c4d94f26.

Authority (verbatim)
--------------------
``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`` §4:

* FR-07 (BLOCKER) required result "receipt consumes exact persisted run manifest for exact
  selected candidate/attempt and derives completeness/success from attributable evidence";
  acceptance "wrong SHA, fake pass count, missing/mismatched manifest, absent measurement path,
  exact B2 wrong-byte attack, tampered strings/digests all block claimability".
* FR-08 (MAJOR) acceptance "any load-bearing mutation changes/fails inventory; fresh process
  recomputes persisted manifest and resolves artifacts".
* FR-09 (MAJOR) required result "resource consistency is recomputed"; acceptance "inconsistent
  resource evidence blocks; ceiling violations become negative evidence".

``docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/root/
ROOT_ADJUDICATION.md`` §4 records the four defects re-verified here:

* BLOCKER-5 — ``receipt.py:98-128`` (``suite_completeness_errors``) adopts the persisted
  manifest's OWN ``tests_passed`` as the attribution source, never checks the runner's own
  invariant ``tests_passed <= modules_executed`` (``scripts/run-gate3-suite.sh:49``), and
  consults no independent execution record.  Root reproduction: ``{modules_executed: 47,
  tests_passed: 1000000}`` with ``passed=1000000`` yields ``m3_would_be_claimable=true``.
* BLOCKER-6 — ``receipt.py:139-151`` consumes only
  ``idempotency_key``/``attempt_id``/``input_revision_refs``/``failures``/
  ``tool_runtime_observations``; ``output_artifact_digests`` is never read and
  ``runmanifest.reconcile_output_artifact_digests`` (``runmanifest.py:70-98``) is never invoked,
  so a manifest whose inventory contradicts the on-disk bytes — or omits the inventory key
  entirely — stays claimable.
* BLOCKER-7 — ``receipt.py:149`` builds the accepted candidate identity set as
  ``[idempotency_key, attempt_id] + input_revision_refs``.  ``idempotency_key`` is a stable
  logical-run label (the authoritative runner sets it to the constant
  ``gate3-synthetic-implementation-suite``) and ``attempt_id`` is a per-execution unique id;
  neither is a candidate revision SHA.  The manifest's ``attempt_id`` is also never compared with
  ``expected_verifier_attempt_id``.
* MAJOR-1 — resource evidence that is empty/absent in substance (``{}`` /
  ``{"resource_failure": null}``) is admitted; the receipt's ``NO_RESOURCE_EVIDENCE`` gate only
  checks that the file parsed, and ``lease.py:49-77`` skips unobserved fields by design.

Assertions are on ``build_receipt``'s OUTCOME fields only (``m3_would_be_claimable``,
``m3_blocked_by``, ``evidence_errors``) because ``src/gate3/receipt.py`` is jointly owned by
FR-06/07/08/09/15.  Every attack is applied to an otherwise-honest, fully-bound and internally
consistent persisted chain, so the only variable between the positive control and each attack is
the attacked axis.  Manifests are produced and persisted through the shipped primitives
(``build_run_manifest`` / ``persist_run_manifest``) and one exploit class is additionally driven
through the shipped CLI entry point ``scripts/make-gate3-receipt.py``.

INTERFACE_ASSUMED (recorded so GREEN is not forced into one spelling):

* the attacked axis must be *named* in ``m3_blocked_by``/``evidence_errors`` — blocking "for some
  unrelated reason" is not evidence that the wrong pass count / inventory / identity was actually
  detected.  Axis matching is substring-based over a synonym tuple;
* the exact selected candidate revision is the manifest's ``input_revision_refs`` entry (and the
  authoritative runner additionally records it as
  ``tool_runtime_observations.candidate_revision``, ``run-gate3-suite.sh:49``);
* ``tests_passed <= modules_executed`` is the authoritative runner's own invariant
  (``run-gate3-suite.sh:49`` sets both from one execution record);
* an honest manifest with a complete, recompute-consistent load-bearing inventory stays claimable.
"""
from __future__ import annotations

import contextlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import REPORT_NAME, build_discriminating_report
from gate3.fixturegen import generate_fixture
from gate3.lease import DISK_CEILING_MIB, MAX_CONCURRENCY, WALL_CLOCK_CEILING_SECONDS
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import refine
from gate3.runmanifest import (
    COLLECTION_REL_PATH,
    build_module_execution_records,
    build_run_manifest,
    persist_run_manifest,
)
from gate3.verify import run_verification

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SHIPPED_ENTRY_POINT = REPO_ROOT / "scripts" / "make-gate3-receipt.py"

# ---------------------------------------------------------------------------------------------
# R-P10 RE-SHAPE (root ruling): the pre-remediation expectation of this lane was "a PASS without
# per-module records".  That expectation WAS the admitted MAJOR-A2 residual -- receipt
# completeness/success were derived from the manifest's own caller-authored aggregate scalars, so a
# consistent fabricated aggregate was claimable.  Task 20 now derives completeness and success from
# the persisted per-module execution records, so every positive control below constructs a REAL
# attempt-bound collection through the shipped producer
# (`gate3.runmanifest.build_module_execution_records`) plus the `expected_modules` inventory, and
# the pre-remediation expectation is preserved as an explicit, documented NEGATIVE CONTROL that now
# asserts refusal.  No assertion was deleted, weakened, skipped or marked expectedFailure, and the
# new obligation is never relaxed.
# ---------------------------------------------------------------------------------------------

#: The git revision this lane certifies against; a real, reachable candidate identity.
SELECTED_CANDIDATE_SHA = "6a38c5522ccac6c385bbcd567aa08633c4d94f26"
#: The authoritative runner's constant logical-run label (run-gate3-suite.sh:49).  It is an
#: idempotency key, never a candidate revision.
IDEMPOTENCY_KEY = "gate3-synthetic-implementation-suite"
#: The single canonical run attempt identity (run manifest / attestation / B2 / lease).
ATTEMPT_ID = "r3-gen2-attempt"
OTHER_ATTEMPT_ID = "a-different-run-attempt"
#: The shipped entry point hardcodes this run attempt for the attestation and the B2 report
#: (``scripts/make-gate3-receipt.py:22``), so an honest CLI chain must name it in the manifest.
CLI_ATTEMPT_ID = "receipt-attempt"
TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}

SUITE_AXIS = (
    "SUITE_COMPLETENESS_NOT_DERIVED",
    "SUITE_EVIDENCE_ABSENT",
    "SUITE_COMPLETENESS_UNATTRIBUTABLE",
    "MODULES_EXECUTED",
    "PASS_COUNT",
    "RUN_MANIFEST_FILE_ABSENT",
    "NO_RUN_MANIFEST",
)
INVENTORY_AXIS = (
    "OUTPUT_ARTIFACT_DIGEST",
    "DIGEST_MISMATCH",
    "DIGEST_UNVERIFIABLE",
    "DIGEST_MALFORMED",
    "LOAD_BEARING",
    "INVENTORY",
    "RUN_MANIFEST_DIGEST",
    "RUN_MANIFEST_INCOMPLETE",
)
CANDIDATE_AXIS = (
    "CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA",
    "CANDIDATE_SHA_NOT_BOUND",
    "CANDIDATE_IDENTITY_UNBOUND",
    "CANDIDATE_SHA_UNBOUND",
    "CANDIDATE_REVISION",
    "RUN_MANIFEST_CANDIDATE",
)
ATTEMPT_AXIS = (
    "RUN_MANIFEST_ATTEMPT",
    "MANIFEST_ATTEMPT",
    "ATTEMPT_ID_NOT_BOUND",
    "ATTEMPT_NOT_BOUND",
    "ATTEMPT_IDENTITY",
    "ATTEMPT_BINDING",
    "RUN_ATTEMPT",
)
RESOURCE_AXIS = ("RESOURCE",)

_STATE: dict = {}


def _honest_resource_evidence():
    """The authoritative ``gate3.lease.Lease.evidence()`` shape, in budget, no failure."""
    return {
        "observed_wall_clock_seconds": 1.0,
        "observed_peak_disk_mib": 1.0,
        "observed_max_heavy_children": 1,
        "configured_concurrency": MAX_CONCURRENCY,
        "ceilings": {
            "wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS,
            "disk_mib": DISK_CEILING_MIB,
            "concurrency": MAX_CONCURRENCY,
        },
        "resource_failure": None,
    }


def _write_json(path, payload):
    pathlib.Path(path).write_text(json.dumps(payload, indent=2, sort_keys=True))


def _outcome_text(receipt):
    parts = [receipt.get("m3_blocked_by")] + list(receipt.get("evidence_errors") or [])
    return " | ".join(str(p) for p in parts if p is not None)


def _assert_claimable(case, receipt, *, context):
    """Positive control: an honest, fully-bound, consistent persisted chain stays claimable."""
    case.assertTrue(
        receipt.get("m3_would_be_claimable"),
        f"{context}: the honest baseline chain must remain claimable, but the receipt blocked it; "
        f"blocked_by={receipt.get('m3_blocked_by')!r} "
        f"evidence_errors={receipt.get('evidence_errors')!r}",
    )
    case.assertIsNone(receipt.get("m3_blocked_by"), context)
    case.assertEqual(receipt.get("evidence_errors"), [], context)


def _assert_not_claimable(case, receipt, expected_axes, *, attack):
    """The attack must block AND the attacked axis must be named (no incidental blocking)."""
    case.assertFalse(
        receipt.get("m3_would_be_claimable"),
        f"{attack}: receipt must not be claimable; m3_blocked_by={receipt.get('m3_blocked_by')!r} "
        f"evidence_errors={receipt.get('evidence_errors')!r}",
    )
    observed = _outcome_text(receipt)
    case.assertTrue(
        any(axis in observed for axis in expected_axes),
        f"{attack}: receipt blocked without reporting the attacked binding axis; expected one of "
        f"{list(expected_axes)} in {observed!r}",
    )


def _module_inventory(root=REPO_ROOT):
    """The executed-module inventory the authoritative runner persists: `tests/gate3/test_*.py`.

    `scripts/run-gate3-suite.sh:8` executes exactly `p.stem for p in tests/gate3/test_*.py`, and
    `build_run_manifest` persists that complete load-bearing inventory into
    `output_artifact_digests` (FR-08).  Task 20 recovers the executed-module set from that same
    persisted inventory, so an honest control's collection MUST cover exactly this set.
    """
    return sorted(p.stem for p in (pathlib.Path(root) / "tests" / "gate3").glob("test_*.py"))


def _honest_module_collection(work, *, run_id, attempt_id, idempotency_key, candidate_revision):
    """Build and persist a REAL attempt-bound per-module execution collection (Task 19 producer).

    Every module in the runner's inventory is recorded as `PASS` with returncode 0, so the honest
    baseline has a genuinely executed, internally consistent record set.  This does not relax the
    new obligation: the records are produced by `runmanifest.build_module_execution_records` and
    carry the attempt-bound `record_digest` and `evidence_digest`.
    """
    modules = _module_inventory()
    records = [
        {"module": module, "phase": "B", "executed": True, "returncode": 0, "outcome": "PASS"}
        for module in modules
    ]
    document = build_module_execution_records(
        run_id=run_id,
        attempt_id=attempt_id,
        idempotency_key=idempotency_key,
        candidate_revision=candidate_revision,
        records=records,
    )
    collection_path = pathlib.Path(work) / COLLECTION_REL_PATH
    collection_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(collection_path, document)
    return document, set(modules)


def _build_honest_chain(work):
    """Honest persisted chain for the selected candidate (technique per test_fr07/test_fr09)."""
    work = pathlib.Path(work)
    with contextlib.chdir(REPO_ROOT):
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
            source_revision_id="r3-gen2-revision",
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
        _write_json(work / "resource-evidence.json", _honest_resource_evidence())
        fixture = generate_fixture("vfr_nonuniform", work, out_name="fixture.mp4")
        build_discriminating_report(
            control_path=selected["path"],
            fixture_path=fixture["path"],
            verifier_attempt_id=ATTEMPT_ID,
            out_dir=str(work),
        )
        # Task 20 / FR-07 (Spec §17): the per-module execution records are the DERIVATION source for
        # completeness/success, so the honest baseline must actually persist them.  The aggregate
        # observations are then the runner's own honest projections OF those records, not a
        # caller-authored scalar that manufactures claimability.
        collection, expected_modules = _honest_module_collection(
            work,
            run_id="gate3-synthetic-implementation",
            attempt_id=ATTEMPT_ID,
            idempotency_key=IDEMPOTENCY_KEY,
            candidate_revision=SELECTED_CANDIDATE_SHA,
        )
        # FR-08 producer: attempt identity is explicit, the idempotency label is the runner's
        # constant, the candidate revision is the input revision ref, and the load-bearing
        # inventory is COMPLETE and recompute-consistent on disk.
        manifest = build_run_manifest(
            run_id="gate3-synthetic-implementation",
            attempt_id=ATTEMPT_ID,
            idempotency_key=IDEMPOTENCY_KEY,
            input_revision_refs=[SELECTED_CANDIDATE_SHA],
            policy_decision_refs=[],
            profile_config_digests=[],
            tool_runtime_observations={
                "modules_executed": len(expected_modules),
                "tests_passed": len(expected_modules),
                "candidate_revision": SELECTED_CANDIDATE_SHA,
            },
            output_artifact_digests=[],
            failures=[],
            resource_evidence_ref=str(work / "resource-evidence.json"),
        )
        persist_run_manifest(manifest, work / "run-manifest.json")
    base = {
        "candidate_sha": SELECTED_CANDIDATE_SHA,
        "suite_command": "bash scripts/run-gate3-suite.sh",
        "passed": len(expected_modules),
        "verifier_report_path": str(work / "verification-report.json"),
        "container_measurement_path": str(work / "container-measurement.json"),
        "resource_evidence_path": str(work / "resource-evidence.json"),
        "subject_ref": refinement["refinement_id"],
        "discriminating_report_path": str(work / REPORT_NAME),
        "expected_verifier_attempt_id": ATTEMPT_ID,
        "control_container_path": selected["path"],
        "fixture_container_path": fixture["path"],
        "run_manifest_path": str(work / "run-manifest.json"),
        "module_execution_path": str(work / COLLECTION_REL_PATH),
    }
    return base, manifest


def _persist_variant(name, manifest):
    """Persist an attacked manifest through the shipped atomic-persistence primitive."""
    path = pathlib.Path(_STATE["work"]) / f"run-manifest-{name}.json"
    persist_run_manifest(manifest, path)
    return str(path)


def _base_with(**overrides):
    return {**_STATE["base"], **overrides}


def _manifest_variant(**overrides):
    return {**_STATE["manifest"], **overrides}


def setUpModule():
    tmp = tempfile.TemporaryDirectory(prefix="gate3-r3-gen2-")
    _STATE["tmp"] = tmp
    _STATE["work"] = pathlib.Path(tmp.name)
    _STATE["base"], _STATE["manifest"] = _build_honest_chain(_STATE["work"])


def tearDownModule():
    _STATE.pop("tmp").cleanup()


# --------------------------------------------------------------------------- R3-A (BLOCKER-5)
class TestR3ASuitePassCountAttribution(unittest.TestCase):
    """FR-07 / BLOCKER-5: a fake pass count must not be attributable to nothing.

    The runner's own invariant (``run-gate3-suite.sh:49``) is
    ``tests_passed = modules_executed - failed_modules <= modules_executed``.  A persisted manifest
    that violates it is internally arithmetically inconsistent, so this is not merely a
    forgery-resistance boundary (adjudication BLOCKER-5).
    """

    def test_root_reproduction_fake_pass_count_blocks_claimability(self):
        """BLOCKER-5 root reproduction: 47 modules executed, 1000000 tests passed."""
        manifest = _manifest_variant(
            tool_runtime_observations={"modules_executed": 47, "tests_passed": 1000000}
        )
        receipt = build_receipt(
            **_base_with(
                run_manifest_path=_persist_variant("a-root", manifest),
                passed=1000000,
            )
        )
        _assert_not_claimable(
            self,
            receipt,
            SUITE_AXIS,
            attack="fake pass count tests_passed=10**6 against modules_executed=47",
        )

    def test_pass_count_one_above_modules_executed_blocks_claimability(self):
        """Boundary variant: the smallest violation of the runner's own invariant."""
        manifest = _manifest_variant(
            tool_runtime_observations={"modules_executed": 47, "tests_passed": 48}
        )
        receipt = build_receipt(
            **_base_with(run_manifest_path=_persist_variant("a-boundary", manifest), passed=48)
        )
        _assert_not_claimable(
            self,
            receipt,
            SUITE_AXIS,
            attack="pass count 48 > modules_executed 47 (runner invariant violated by one)",
        )

    def test_non_integer_modules_executed_does_not_authorise_a_pass_count(self):
        """Adversarial variant of my own: a type-confused count must not satisfy the invariant."""
        manifest = _manifest_variant(
            tool_runtime_observations={"modules_executed": "47", "tests_passed": 1000000}
        )
        receipt = build_receipt(
            **_base_with(run_manifest_path=_persist_variant("a-string", manifest), passed=1000000)
        )
        _assert_not_claimable(
            self,
            receipt,
            SUITE_AXIS,
            attack="modules_executed is the string '47' while tests_passed=10**6",
        )

    def test_absent_modules_executed_blocks_claimability(self):
        """Already fail-closed at base; locked as an FR-07 suite-attribution regression guard."""
        manifest = _manifest_variant(
            tool_runtime_observations={"tests_passed": 1000000}
        )
        receipt = build_receipt(
            **_base_with(run_manifest_path=_persist_variant("a-absent", manifest), passed=1000000)
        )
        _assert_not_claimable(
            self,
            receipt,
            SUITE_AXIS,
            attack="modules_executed absent while tests_passed=10**6",
        )

    def test_honest_suite_record_stays_claimable(self):
        """Positive control: the honest runner-shaped manifest (1 passed of 47 modules)."""
        _assert_claimable(
            self,
            build_receipt(**_base_with()),
            context="honest persisted run manifest (modules_executed=47, tests_passed=1, passed=1)",
        )


# --------------------------------------------------------------------------- R3-B (BLOCKER-6)
class TestR3BLoadBearingDigestInventory(unittest.TestCase):
    """FR-07 + FR-08 / BLOCKER-6: the manifest's load-bearing digest inventory must be re-verified.

    ``runmanifest.reconcile_output_artifact_digests`` exists to recompute-verify every
    caller-declared digest and to fail closed on an unresolvable entry; the receipt never invokes
    it, so the attribution the inventory exists to provide is discarded at claim time.
    """

    def test_forged_load_bearing_inventory_digest_blocks_claimability(self):
        """BLOCKER-6 root reproduction: a contradicting digest for a load-bearing source file."""
        forged = "src/gate3/refinement.py:" + "0" * 64
        manifest = _manifest_variant(
            output_artifact_digests=[
                e
                for e in _STATE["manifest"]["output_artifact_digests"]
                if not e.startswith("src/gate3/refinement.py:")
            ]
            + [forged]
        )
        receipt = build_receipt(**_base_with(run_manifest_path=_persist_variant("b-forged", manifest)))
        _assert_not_claimable(
            self,
            receipt,
            INVENTORY_AXIS,
            attack="manifest inventory declares a forged sha256 for the load-bearing "
            "src/gate3/refinement.py",
        )

    def test_absent_output_artifact_digests_key_blocks_claimability(self):
        """BLOCKER-6 second half: the inventory key is absent entirely."""
        manifest = {
            k: v
            for k, v in _STATE["manifest"].items()
            if k != "output_artifact_digests"
        }
        receipt = build_receipt(**_base_with(run_manifest_path=_persist_variant("b-absent", manifest)))
        _assert_not_claimable(
            self,
            receipt,
            INVENTORY_AXIS,
            attack="run manifest carries no output_artifact_digests inventory at all",
        )

    def test_present_but_empty_inventory_key_blocks_claimability(self):
        """Adversarial variant of my own: present-but-empty is not a complete inventory (FR-08)."""
        manifest = _manifest_variant(output_artifact_digests=[])
        receipt = build_receipt(**_base_with(run_manifest_path=_persist_variant("b-empty", manifest)))
        _assert_not_claimable(
            self,
            receipt,
            INVENTORY_AXIS,
            attack="output_artifact_digests present but empty (incomplete load-bearing inventory)",
        )

    def test_inventory_entry_with_absent_path_blocks_claimability(self):
        """Adversarial variant of my own: an unresolvable entry must fail closed."""
        manifest = _manifest_variant(
            output_artifact_digests=list(_STATE["manifest"]["output_artifact_digests"])
            + ["src/gate3/no_such_module.py:" + "0" * 64]
        )
        receipt = build_receipt(
            **_base_with(run_manifest_path=_persist_variant("b-no-path", manifest))
        )
        _assert_not_claimable(
            self,
            receipt,
            INVENTORY_AXIS,
            attack="inventory declares a digest for a load-bearing path that does not exist",
        )

    def test_complete_recompute_consistent_inventory_stays_claimable(self):
        """Positive control: the honest complete inventory (built by the FR-08 producer)."""
        _assert_claimable(
            self,
            build_receipt(**_base_with()),
            context="honest run manifest with a complete, recompute-consistent inventory",
        )


# --------------------------------------------------------------------------- R3-C (BLOCKER-7)
class TestR3CCandidateAndAttemptIdentity(unittest.TestCase):
    """FR-07 / BLOCKER-7: candidate identity is a revision, and the manifest attempt is bound.

    Required result: "receipt consumes exact persisted run manifest for **exact selected
    candidate/attempt**".  ``idempotency_key`` is a stable logical-run label and ``attempt_id`` is
    a per-execution unique id (``runmanifest.py:146``); neither is a candidate revision SHA.
    """

    def test_idempotency_key_is_not_a_candidate_identity(self):
        """BLOCKER-7 reproduction: the runner's constant logical-run label accepted as the SHA."""
        receipt = build_receipt(**_base_with(candidate_sha=IDEMPOTENCY_KEY))
        _assert_not_claimable(
            self,
            receipt,
            CANDIDATE_AXIS,
            attack="candidate_sha=idempotency_key ('gate3-synthetic-implementation-suite')",
        )

    def test_manifest_attempt_id_is_not_a_candidate_identity(self):
        """BLOCKER-7 reproduction: the per-execution attempt id accepted as the SHA."""
        receipt = build_receipt(**_base_with(candidate_sha=ATTEMPT_ID))
        _assert_not_claimable(
            self,
            receipt,
            CANDIDATE_AXIS,
            attack="candidate_sha=manifest attempt_id",
        )

    def test_collapsed_attempt_and_idempotency_identities_are_not_a_candidate_identity(self):
        """Adversarial variant of my own: attempt_id == idempotency_key is still not a revision."""
        collapsed = "collapsed-identity-label"
        manifest = _manifest_variant(attempt_id=collapsed, idempotency_key=collapsed)
        receipt = build_receipt(
            **_base_with(
                run_manifest_path=_persist_variant("c-collapsed", manifest),
                candidate_sha=collapsed,
            )
        )
        _assert_not_claimable(
            self,
            receipt,
            CANDIDATE_AXIS,
            attack="candidate_sha where manifest attempt_id == idempotency_key",
        )

    def test_manifest_attempt_not_bound_to_expected_attempt_blocks_claimability(self):
        """BLOCKER-7 reproduction: manifest attempt_id never compared to the expected attempt.

        The attestation and the B2 report both carry ``ATTEMPT_ID``; only the manifest names a
        different run, and the receipt still claims the exact candidate/attempt.
        """
        manifest = _manifest_variant(attempt_id=OTHER_ATTEMPT_ID)
        receipt = build_receipt(**_base_with(run_manifest_path=_persist_variant("c-attempt", manifest)))
        _assert_not_claimable(
            self,
            receipt,
            ATTEMPT_AXIS,
            attack="manifest attempt_id != attestation/B2 expected_verifier_attempt_id",
        )

    def test_candidate_sha_prefix_of_the_real_revision_blocks_claimability(self):
        """Fail-closed lock: a truncated revision is not the exact selected candidate."""
        receipt = build_receipt(**_base_with(candidate_sha=SELECTED_CANDIDATE_SHA[:12]))
        _assert_not_claimable(
            self,
            receipt,
            CANDIDATE_AXIS,
            attack="candidate_sha is a 12-hex prefix of the real selected revision",
        )

    def test_exact_input_revision_ref_stays_claimable(self):
        """Positive control: the exact persisted candidate revision ref stays claimable."""
        _assert_claimable(
            self,
            build_receipt(**_base_with()),
            context="candidate_sha == the manifest's exact input_revision_refs revision",
        )


# ------------------------------------------------------------------- R3-C via the shipped CLI
class TestR3CShippedEntryPointIdentity(unittest.TestCase):
    """BLOCKER-7 through the SHIPPED entry point ``scripts/make-gate3-receipt.py``.

    The library API alone is not sufficient evidence: the same identity confusion must be closed on
    the production path, where the shipped CLI now READS the run attempt from the persisted manifest
    (Task 22 / MAJOR-A1, Spec §19.3) instead of hardcoding one.

    R-P10 re-shape: the honest workspace persists a real attempt-bound per-module execution
    collection through the Task 19 producer, at the canonical
    ``runmanifest.COLLECTION_REL_PATH`` the authoritative runner uses, and the honest ``--passed``
    value is the inventory's own module count.

    R-P25 re-shape (root-authorized): the honest-chain control below was a Task-20 interim stand-in control whose
    assertion was "the CLI does not consume that artifact yet (Task 22 owns the wiring)".  Task 22
    wired ``module_execution_path`` into the production path and closed ``MAJOR-A1``, so that
    placeholder expectation is the superseded under-specification and the control is restored to its
    POSITIVE form.  The fail-closed coverage it could have masked is retained explicitly by the
    refusal controls in this class: the foreign-attempt manifest control below, plus the added
    absent-collection and absent/empty-manifest-attempt controls.
    """

    def _workspace(self, work, **manifest_overrides):
        """Honest CLI workspace; returns the honest executed-module count."""
        work = pathlib.Path(work)
        for link in ("src", "schemas", "scripts", "tests"):
            target = work / link
            if not target.exists():
                target.symlink_to(REPO_ROOT / link)
        (work / "docs" / "architecture").mkdir(parents=True, exist_ok=True)
        contract = work / "docs" / "architecture" / "CANONICAL_CONTRACTS.md"
        if not contract.exists():
            contract.symlink_to(REPO_ROOT / "docs" / "architecture" / "CANONICAL_CONTRACTS.md")
        evidence = work / "docs" / "gate3" / "evidence"
        evidence.mkdir(parents=True, exist_ok=True)
        _write_json(evidence / "lease-evidence.json", _honest_resource_evidence())
        # Task 20 / FR-07: the DERIVATION source, at the exact canonical path the runner persists.
        _honest_module_collection(
            work,
            run_id="gate3-synthetic-implementation",
            attempt_id=CLI_ATTEMPT_ID,
            idempotency_key=IDEMPOTENCY_KEY,
            candidate_revision=SELECTED_CANDIDATE_SHA,
        )
        collection_path = work / COLLECTION_REL_PATH
        assert collection_path.is_file(), (
            f"honest module-execution collection was not persisted at {collection_path}"
        )
        modules = _module_inventory()
        with contextlib.chdir(work):
            manifest = build_run_manifest(
                run_id="gate3-synthetic-implementation",
                attempt_id=CLI_ATTEMPT_ID,
                idempotency_key=IDEMPOTENCY_KEY,
                input_revision_refs=[SELECTED_CANDIDATE_SHA],
                policy_decision_refs=[],
                profile_config_digests=[],
                tool_runtime_observations={
                    "modules_executed": len(modules),
                    "tests_passed": len(modules),
                    "candidate_revision": SELECTED_CANDIDATE_SHA,
                },
                output_artifact_digests=[],
                failures=[],
                resource_evidence_ref=str(evidence / "lease-evidence.json"),
            )
        manifest.update(manifest_overrides)
        persist_run_manifest(manifest, work / "docs" / "gate3" / "run-manifest.json")
        return len(modules)

    def _run(self, work, argv):
        proc = subprocess.run(
            [sys.executable, str(SHIPPED_ENTRY_POINT)] + argv,
            cwd=str(work),
            capture_output=True,
            text=True,
            timeout=300,
        )
        try:
            return proc, json.loads(proc.stdout)
        except Exception:
            self.fail(
                "shipped entry point did not emit a JSON outcome: "
                f"argv={argv!r} rc={proc.returncode} stdout={proc.stdout[-800:]!r} "
                f"stderr={proc.stderr[-800:]!r}"
            )

    def _cli_attack(self, argv, expected_axes, *, attack, **manifest_overrides):
        with tempfile.TemporaryDirectory(prefix="gate3-r3-cli-") as d:
            modules = self._workspace(d, **manifest_overrides)
            argv = [str(modules) if a == "%MODULES%" else a for a in argv]
            proc, receipt = self._run(d, argv)
        self.assertNotEqual(
            proc.returncode,
            0,
            f"{attack}: shipped entry point exited 0 for an unattributable identity; "
            f"argv={argv!r} outcome={receipt!r}",
        )
        _assert_not_claimable(self, receipt, expected_axes, attack=f"{attack} [argv={argv!r}]")

    def test_honest_chain_through_shipped_entry_point_is_claimable(self):
        """POSITIVE CONTROL (R-P25 re-shape) -- this control was a Task-20 placeholder for the
        pending CLI wiring; Task 22 closes ``MAJOR-A1`` by passing ``module_execution_path`` into
        ``build_receipt``, so the honest CLI chain is POSITIVELY claimable end-to-end.

        The placeholder's "REFUSED pending CLI wiring" expectation encoded the superseded
        under-specification (completeness could only be derived once the collection was consumed).
        Every other assertion of the original control is preserved: the workspace still constructs
        the real attempt-bound collection at the canonical ``runmanifest.COLLECTION_REL_PATH`` and
        ``--passed`` is the inventory's own module count.
        """
        modules = _module_inventory()
        argv = ["--candidate-sha", SELECTED_CANDIDATE_SHA, "--passed", str(len(modules))]
        with tempfile.TemporaryDirectory(prefix="gate3-r3-cli-") as d:
            self._workspace(d)
            proc, receipt = self._run(d, argv)
        self.assertEqual(proc.returncode, 0, f"argv={argv!r} outcome={receipt!r}")
        self.assertTrue(
            receipt["m3_would_be_claimable"],
            f"R-P25: the honest shipped-CLI chain must be positively claimable; outcome={receipt!r}",
        )
        self.assertIsNone(receipt["m3_blocked_by"], receipt)
        self.assertEqual(receipt["evidence_errors"], [], receipt)

    def test_shipped_entry_point_refuses_when_the_module_execution_collection_is_absent(self):
        """FAIL-CLOSED (R-P25): the manifest and attempt are honest, but the completeness DERIVATION
        source is absent.  The shipped entry point must refuse, and must NAME the specific
        module-evidence token rather than merely being non-claimable."""
        modules = _module_inventory()
        argv = ["--candidate-sha", SELECTED_CANDIDATE_SHA, "--passed", str(len(modules))]
        with tempfile.TemporaryDirectory(prefix="gate3-r3-cli-") as d:
            self._workspace(d)
            absented = pathlib.Path(d) / COLLECTION_REL_PATH
            absented.unlink()
            self.assertFalse(absented.exists(), "the derivation source must really be absent")
            proc, receipt = self._run(d, argv)
        self.assertNotEqual(proc.returncode, 0, f"argv={argv!r} outcome={receipt!r}")
        self.assertFalse(receipt["m3_would_be_claimable"], receipt)
        self.assertEqual(receipt["m3_blocked_by"], "SUITE_COMPLETENESS_NOT_DERIVED", receipt)
        self.assertIn(
            "SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT",
            [str(e) for e in receipt["evidence_errors"]],
            receipt,
        )

    def test_shipped_entry_point_refuses_an_absent_or_empty_manifest_attempt(self):
        """FAIL-CLOSED (R-P25 / Spec §19.3): the CLI never invents a run attempt.  A manifest whose
        ``attempt_id`` is absent or empty must refuse with the specific named token, not with a
        generic non-claimability."""
        modules = _module_inventory()
        argv = ["--candidate-sha", SELECTED_CANDIDATE_SHA, "--passed", str(len(modules))]
        for override in ({"attempt_id": None}, {"attempt_id": "   "}):
            with self.subTest(manifest_override=override):
                with tempfile.TemporaryDirectory(prefix="gate3-r3-cli-") as d:
                    self._workspace(d, **override)
                    proc, receipt = self._run(d, argv)
                self.assertNotEqual(proc.returncode, 0, f"outcome={receipt!r}")
                self.assertFalse(receipt["m3_would_be_claimable"], receipt)
                self.assertEqual(
                    receipt["m3_blocked_by"], "RUN_MANIFEST_ATTEMPT_IDENTITY_ABSENT", receipt
                )
                self.assertIn(
                    "RUN_MANIFEST_ATTEMPT_IDENTITY_ABSENT",
                    [str(e) for e in receipt["evidence_errors"]],
                    receipt,
                )

    def test_shipped_entry_point_rejects_idempotency_key_as_candidate(self):
        """BLOCKER-7 exploit: ``--candidate-sha gate3-synthetic-implementation-suite``."""
        self._cli_attack(
            ["--candidate-sha", IDEMPOTENCY_KEY, "--passed", "%MODULES%"],
            CANDIDATE_AXIS,
            attack="make-gate3-receipt.py --candidate-sha <runner idempotency_key>",
        )

    def test_shipped_entry_point_rejects_manifest_attempt_id_as_candidate(self):
        """BLOCKER-7 exploit: ``--candidate-sha <manifest attempt_id>``."""
        self._cli_attack(
            ["--candidate-sha", CLI_ATTEMPT_ID, "--passed", "%MODULES%"],
            CANDIDATE_AXIS,
            attack="make-gate3-receipt.py --candidate-sha <manifest attempt_id>",
        )

    def test_shipped_entry_point_rejects_unbound_manifest_attempt(self):
        """BLOCKER-7 exploit: manifest attempt_id differs from the attestation/B2 attempt."""
        self._cli_attack(
            ["--candidate-sha", SELECTED_CANDIDATE_SHA, "--passed", "%MODULES%"],
            ATTEMPT_AXIS,
            attack="make-gate3-receipt.py with manifest attempt_id != attestation attempt",
            attempt_id=OTHER_ATTEMPT_ID,
        )


# --------------------------------------------------------------------------- R3-D (MAJOR-1)
class TestR3DResourceEvidenceSubstance(unittest.TestCase):
    """FR-09 / MAJOR-1: recompute resource consistency rather than trust a caller declaration.

    ``lease.py:49-77`` deliberately skips unobserved fields, so an empty or absent-in-substance
    document is admitted vacuously: nothing is recomputed, the record declares nothing, and the
    receipt's ``NO_RESOURCE_EVIDENCE`` gate only checks that the file parsed.  This is a MAJOR, not
    a blocker: a record carrying contradicting non-empty values IS already blocked, so the reached
    defect is the *absence-of-evidence-treated-as-absence-of-violation* boundary.
    """

    def _resource_attack(self, name, payload, *, attack):
        path = pathlib.Path(_STATE["work"]) / f"resource-{name}.json"
        _write_json(path, payload)
        receipt = build_receipt(**_base_with(resource_evidence_path=str(path)))
        _assert_not_claimable(self, receipt, RESOURCE_AXIS, attack=attack)

    def test_empty_resource_evidence_object_blocks_claimability(self):
        """MAJOR-1 root reproduction: the whole resource document is ``{}``."""
        self._resource_attack(
            "empty", {}, attack="resource evidence is the empty object {} (nothing observed)"
        )

    def test_null_only_resource_failure_field_blocks_claimability(self):
        """MAJOR-1 root reproduction: ``{"resource_failure": null}`` and nothing else."""
        self._resource_attack(
            "null-failure",
            {"resource_failure": None},
            attack="resource evidence carries only resource_failure=null",
        )

    def test_declared_ceilings_without_observations_blocks_claimability(self):
        """Adversarial variant of my own: a self-declared ceilings blob is not an observation."""
        self._resource_attack(
            "ceilings-only",
            {
                "ceilings": {
                    "wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS,
                    "disk_mib": DISK_CEILING_MIB,
                    "concurrency": MAX_CONCURRENCY,
                },
                "resource_failure": None,
            },
            attack="resource evidence declares ceilings but observes nothing",
        )

    def test_ceiling_violation_in_resource_evidence_blocks_claimability(self):
        """Fail-closed lock: a non-empty contradicting record is already blocked (no over-relax)."""
        self._resource_attack(
            "over-ceiling",
            {
                "observed_wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS * 33.33,
                "observed_peak_disk_mib": float(DISK_CEILING_MIB) * 35.0,
                "observed_max_heavy_children": 1,
                "configured_concurrency": MAX_CONCURRENCY,
                "resource_failure": None,
            },
            attack="resource evidence breaches every ceiling while declaring resource_failure=null",
        )

    def test_honest_resource_evidence_stays_claimable(self):
        """Positive control: the honest, in-budget, fully-observed lease record."""
        _assert_claimable(
            self,
            build_receipt(**_base_with()),
            context="honest complete in-budget resource evidence",
        )


if __name__ == "__main__":
    unittest.main()
