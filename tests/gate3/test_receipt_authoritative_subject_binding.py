"""Root-M final A-prime closure: authoritative receipt/QC subject-binding locks (Tasks 1-3).

Lane ``agent/root-m/W1-a-prime-core``, authorized continuation start
``32a587a0e1e00ecedc213a4b51afb6a9629efb42``.  Owner-approved design blob
``1b09a5361ca4efc18654d4a22e3045d64a01177c``; owner-approved plan blob
``829dce4682cf2eb4abf92ae96057f1556a305068``.

The frozen architecture this module locks is::

    A_PRIME = CANONICALLY_REVALIDATED . BYTE_BOUND . AUTHORITATIVE_REFINEMENT
              . CROSS_BOUND_TO_ATTESTATION

Three task blocks live here (one per commit of the W1 lane):

1. the A-prime RECEIPT threat contract.  ``build_receipt`` must only report
   ``m3_would_be_claimable=True`` when the verifier observation's subject interval is cross-bound to a
   canonically revalidated, byte-bound authoritative refinement record supplied by the caller.
   RED at the unmodified head: the honest fixture below reaches ``m3_would_be_claimable=True`` with
   ``evidence_errors == []`` while a rehashed *wrong-but-valid* observation interval is accepted, and
   the new ``authoritative_subject_record`` input does not exist at all.
2. the canonical refinement subject-identity primitive
   ``gate3.refinement.canonical_refinement_id`` (must reproduce the producer's persisted
   ``ref_<16 hex>`` identity exactly; must fail closed on malformed input).
3. the neutral authoritative observation-binding primitive
   ``gate3.evidence.authoritative_observation_binding`` (independently recomputed evidence identity
   or a fail-closed ``None``; never raises; never calls a caller-supplied method/resolver).

Everything is built from IN-REPO PRODUCERS only -- ``gate3.fixturegen.build_mp4`` /
``build_recipe``, ``gate3.container.parse_iso_bmff_timing``, ``gate3.pts.PtsTable``,
``gate3.rational.TimeBase``, ``gate3.refinement.refine``, ``gate3.verify.run_verification`` /
``build_verifier_attestation_from_re_derivation``, ``gate3.discriminating.build_discriminating_report``,
``gate3.receipt.measurement_record`` and ``gate3.runmanifest``.  No evidence digest is hand-authored
anywhere; the only place the producer's identity formula is written out is the deliberately labelled
TEST-LOCAL transcription ``_producer_identity`` used to *express an attack* (plan Task 1 Step 4) and
to *prove producer equivalence* (plan Task 2 Step 3).

The one non-producer ingredient is the synthetic repository root the accepted full-receipt scaffolds
already use (``test_third_continuation_falsification._full_receipt`` /
``test_gate3_qc_receipt_negative_controls._synthetic_manifest_root``): the FR-07/FR-08 manifest and
module-execution cross-checks resolve against ``pathlib.Path.cwd()``, so a private root makes the
expected executed-module inventory deterministic instead of dependent on which Gate-3 modules the
repository happens to hold.  The verifier report itself is produced by the REAL
``gate3.verify.run_verification`` in the real repository root before the synthetic root is entered.

All media is locally generated synthetic ISO-BMFF under ``tmp_path``; no protected/archive media,
provider, model, network or production-render path is touched.
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import subprocess
import sys

import pytest

from gate3 import authority
from gate3 import runmanifest
from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import build_discriminating_report
from gate3.fixturegen import build_mp4, build_recipe
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record, verify_verifier_report
from gate3.refinement import is_binding_eligible, refine
from gate3.verify import (
    build_verifier_attestation_from_re_derivation,
    observation_identity_errors,
    run_verification,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

ATTEMPT_ID = "attempt-w1-ap-1"
RUN_ID = "run-w1-ap-1"
IDEMPOTENCY_KEY = "w1-ap-logical-run"
CANDIDATE_SHA = "a" * 40
TOOL_IDENTITY = {"tool": "gate3-synthetic-fixture-w1-ap", "version": "synthetic"}

ATTESTATION = authority.RECORD_KIND_ATTESTATION
REFINEMENT = authority.RECORD_KIND_REFINEMENT
MATCHED = authority.RECORD_KIND_MATCHED

#: The A-prime receipt axes this lane pins (plan Task 1 Step 2/3).
AXIS_SUBJECT_AUTHORITY_NOT_BOUND = "SUBJECT_AUTHORITY_NOT_BOUND"
AXIS_SUBJECT_AUTHORITY_INTERVAL_MISMATCH = "SUBJECT_AUTHORITY_INTERVAL_MISMATCH"
#: Every refusal of the supplied authoritative record must name the ``SUBJECT_AUTHORITY`` family, so
#: the successor receipt lane can pick the exact per-cause suffix without this module encoding a
#: speculative axis name (plan Task 4 Step 3: "SUBJECT_AUTHORITY_NOT_BOUND or
#: SUBJECT_AUTHORITY_INVALID according to the exact cause").
AXIS_SUBJECT_AUTHORITY_PREFIX = "SUBJECT_AUTHORITY"

#: An identity sentinel: never ``==`` a value a lying subclass could intercept.
_ABSENT = object()

#: The four exact observation interval fields (the M-R2/W-C endpoint identity).
INTERVAL_FIELDS = ("time_domain", "start_ticks", "end_ticks", "end_is_stream_tail")


# --------------------------------------------------------------------------- adversarial types
class _LyingStr(str):
    """A ``str`` SUBCLASS whose equality lies in BOTH directions."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    __hash__ = str.__hash__


class _LyingInt(int):
    """An ``int`` SUBCLASS whose equality lies in BOTH directions."""

    def __eq__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return True

    def __ne__(self, other):  # pragma: no cover - the lock is that this is never consulted
        return False

    __hash__ = int.__hash__


def _canonical_refinement_id(**kwargs):
    """The Task-2 primitive, imported FUNCTION-LOCALLY.

    A module-level import of a symbol that does not exist yet would break collection of this whole
    module and destroy the Task-1 RED evidence; a function-local import keeps each lock's RED
    failure attributable to its own primitive.
    """
    from gate3.refinement import canonical_refinement_id

    return canonical_refinement_id(**kwargs)


def _identity_kwargs(record: dict) -> dict:
    """The producer's identity preimage fields, taken from the record under test."""
    return {
        "attempt_id": record["attempt_id"],
        "source_revision_id": record["source_revision_id"],
        "stream_index": record["stream_index"],
        "start_ticks": record["start_ticks"],
        "end_ticks": record["end_ticks"],
        "time_domain": record["time_domain"],
        "source_content_digest": record["source_content_digest"],
    }


# ============================================================================================
# TEST-LOCAL transcription of the frozen producer identity formula (plan Task 1 Step 4 /
# Task 2 Step 1).  This is NOT a product implementation: it exists so an attack can be expressed
# ("recompute the canonical-looking subject ID") and so producer equivalence can be proven against
# the formula as it stood BEFORE the Task-2 refactor.
# ============================================================================================
def _producer_identity(*, attempt_id, source_revision_id, stream_index, start_ticks, end_ticks,
                       time_domain, source_content_digest) -> str:
    preimage = (f"{attempt_id}:{source_revision_id}:{stream_index}:{start_ticks}:{end_ticks}"
                f":{time_domain}:{source_content_digest}")
    return "ref_" + hashlib.sha256(preimage.encode()).hexdigest()[:16]


# ============================================================================================
# Honest producers
# ============================================================================================
def _write_cfr(directory, *, name="source.mp4", deltas=(40, 40, 40, 40)) -> pathlib.Path:
    path = pathlib.Path(directory) / name
    path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=deltas))
    return path


def _honest_refinement(container, *, attempt_id=ATTEMPT_ID, revision="rev-w1-ap-1",
                       start=None, end=None, time_domain="source_pts",
                       precision="source-pts") -> tuple[dict, dict]:
    """``(measurement, record)`` from the real refinement producer over real synthetic bytes."""
    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(pts))
    record = refine(
        table,
        (pts[0] if start is None else start, pts[-1] if end is None else end),
        attempt_id=attempt_id,
        tool_identity=TOOL_IDENTITY,
        time_domain=time_domain,
        precision=precision,
        source_revision_id=revision,
        source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"],
        container_path=str(container),
    )
    assert is_binding_eligible(record) is True, record
    return measured, record


def _bare_report(ap, attestation: dict) -> dict:
    """The persisted verifier report envelope carrying ``attestation`` (mirrors ``_bare_attestation``).

    The envelope's mandatory checks are the real producer's own ``checks`` list; only the
    attestation payload is swapped, so a mutation under test is never confounded by an unrelated
    report-level axis.
    """
    report = dict(ap["report"])
    report["attestation"] = attestation
    return report


def _persist_report(ap, report: dict, name: str) -> str:
    path = pathlib.Path(ap["evidence_dir"]) / name
    path.write_text(json.dumps(report, indent=2, sort_keys=True))
    return str(path)


def _mutate_first_observation(attestation: dict, mutate) -> dict:
    """Rewrite observation 0, keeping ``observed_result`` mirroring ``observations``."""
    observations = []
    for index, item in enumerate(attestation.get("observations") or []):
        rewritten = dict(item)
        if index == 0:
            mutate(rewritten)
        observations.append(rewritten)
    return dict(attestation, observations=observations, observed_result=list(observations))


def _rehash_attestation(attestation: dict) -> dict:
    """Case B: recompute ONLY the declared attestation identity so it agrees with the mutation."""
    rewritten = dict(attestation)
    rewritten["evidence_digest"] = authority.evidence_digest(ATTESTATION, rewritten)
    return rewritten


# ============================================================================================
# The honest full-receipt fixture (real producers + the accepted synthetic-root manifest scaffold)
# ============================================================================================
def _build_synthetic_root(root: pathlib.Path, module_path: pathlib.Path) -> None:
    for relative in ("tests/gate3", "src/gate3", "schemas/gate3", "scripts"):
        (root / relative).mkdir(parents=True, exist_ok=True)
    (root / "src/gate3/w1_ap_module.py").write_text("# synthetic gate-3 module\n")
    (root / "schemas/gate3/w1_ap_schema.json").write_text("{}\n")
    (root / "scripts/w1-ap-run.sh").write_text("#!/bin/sh\n")
    module_path.write_text("# synthetic gate-3 module executed by the FR-07 evidence scaffold\n")


@pytest.fixture
def ap(tmp_path, monkeypatch):
    """One FULLY HONEST receipt fixture: real bytes, real refinement, real verifier, real quota.

    At the unmodified head the built receipt is claimable with ``evidence_errors == []`` (see
    ``test_receipt_missing_authority_is_not_claimable``, whose RED output is exactly that), which is
    what makes the A-prime subject-authority gate the ONLY variable in this module.
    """
    work = tmp_path / "work"
    work.mkdir()
    container = _write_cfr(work)
    measurement, record = _honest_refinement(container)

    # (1) the REAL verifier producer, run in the real repository root: `scan_gate_sources("src/gate3")`
    # and the canonical-contract blob self-check are cwd-relative.
    monkeypatch.chdir(REPO_ROOT)
    verification_dir = work / "verification"
    report = run_verification(evidence_dir=str(verification_dir), subjects=[record],
                              container_path=str(container), attempt_id=ATTEMPT_ID)
    assert report["verification_verdict"] == "PASS", report.get("mandatory_check_failures")
    attestation = report["attestation"]
    assert attestation["agreement"] == "AGREE"
    assert attestation["observations"][0]["observed_evidence_ref"] == authority.evidence_digest(
        REFINEMENT, record)

    # (2) the synthetic repository root the FR-07/FR-08 cross-checks resolve against.
    root = tmp_path / "repo-root"
    module_path = root / "tests/gate3/test_w1_ap_synthetic.py"
    _build_synthetic_root(root, module_path)
    monkeypatch.chdir(root)

    evidence_dir = root / "evidence"
    evidence_dir.mkdir()
    report_path = evidence_dir / "verification-report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True))
    measurement_path = evidence_dir / "container-measurement.json"
    measurement_path.write_text(json.dumps(measurement_record(measurement), indent=2, sort_keys=True))
    # The resource-evidence shape the accepted receipt scaffolds use (mirrors
    # `lease.Lease.evidence()` without acquiring the process-global lease lock, which a concurrent
    # sibling root in the shared repository could hold).
    lease_path = evidence_dir / "lease-evidence.json"
    lease_path.write_text(json.dumps({
        "observed_wall_clock_seconds": 0.5,
        "observed_peak_disk_mib": 0.0,
        "configured_concurrency": 1,
        "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
        "resource_failure": None,
        "owner_pid": 1,
        "attempt_id": ATTEMPT_ID,
        "run_id": RUN_ID,
        "suite_completed": True,
    }, indent=2, sort_keys=True))

    axis_dir = evidence_dir / "axis"
    axis_dir.mkdir()
    fixture_vfr = root / "fixture-vfr.mp4"
    fixture_vfr.write_bytes(build_recipe("vfr_nonuniform"))
    build_discriminating_report(control_path=str(container), fixture_path=str(fixture_vfr),
                                verifier_attempt_id=ATTEMPT_ID, out_dir=str(axis_dir))

    # The FR-07 module execution record names the module this scaffold genuinely executes.
    completed = subprocess.run([sys.executable, str(module_path)], capture_output=True, text=True,
                               check=False)
    collection = runmanifest.build_module_execution_records(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        candidate_revision=CANDIDATE_SHA,
        records=[{"module": module_path.stem, "phase": "w1-ap", "executed": True,
                  "returncode": completed.returncode,
                  "outcome": "PASS" if completed.returncode == 0 else "FAILED",
                  "stdout": completed.stdout, "stderr": completed.stderr}])
    totals = runmanifest.derive_module_totals(collection)
    assert totals["modules_passed"] == 1, totals
    collection_path = evidence_dir / "module-execution-records.json"
    runmanifest.persist_run_manifest(collection, collection_path)

    manifest_path = evidence_dir / "run-manifest.json"
    manifest = runmanifest.build_run_manifest(
        run_id=RUN_ID, attempt_id=ATTEMPT_ID, idempotency_key=IDEMPOTENCY_KEY,
        input_revision_refs=[CANDIDATE_SHA], policy_decision_refs=["decision-w1-ap-1"],
        profile_config_digests=[],
        tool_runtime_observations={"modules_executed": totals["modules_executed"],
                                   "tests_passed": totals["modules_passed"]},
        output_artifact_digests=[], failures=[],
        resource_evidence_ref=str(lease_path))
    runmanifest.persist_run_manifest(manifest, manifest_path)

    return {
        "tmp": tmp_path,
        "root": root,
        "container": container,
        "fixture_vfr": fixture_vfr,
        "measurement": measurement,
        "record": record,
        "report": report,
        "attestation": attestation,
        "evidence_dir": evidence_dir,
        "report_path": report_path,
        "measurement_path": measurement_path,
        "lease_path": lease_path,
        "discriminating_path": axis_dir / "discriminating-vfr-report.json",
        "manifest_path": manifest_path,
        "collection_path": collection_path,
        "totals": totals,
    }


def _receipt_kwargs(ap, *, verification_report_path=None) -> dict:
    return {
        "candidate_sha": CANDIDATE_SHA,
        "suite_command": "pytest tests/gate3 -q (W1 A-prime subject-binding lock)",
        "passed": ap["totals"]["modules_passed"],
        "verifier_report_path": str(verification_report_path or ap["report_path"]),
        "container_measurement_path": str(ap["measurement_path"]),
        "resource_evidence_path": str(ap["lease_path"]),
        "subject_ref": ap["record"]["refinement_id"],
        "expected_verifier_attempt_id": ATTEMPT_ID,
        "discriminating_report_path": str(ap["discriminating_path"]),
        "control_container_path": str(ap["container"]),
        "fixture_container_path": str(ap["fixture_vfr"]),
        "run_manifest_path": str(ap["manifest_path"]),
        "module_execution_path": str(ap["collection_path"]),
    }


def _receipt_with_authority(ap, authoritative_subject_record, *, verification_report_path=None):
    """Call the Task-4 receipt input.  RED at the head: the keyword does not exist yet."""
    return build_receipt(**_receipt_kwargs(ap, verification_report_path=verification_report_path),
                         authoritative_subject_record=authoritative_subject_record)


def _evidence_errors(receipt: dict) -> list:
    """The receipt's accumulated error vocabulary (surfaced as ``evidence_errors``).

    Plan Task 1 Step 2 writes ``receipt["errors"]``; the receipt's accumulated error list has always
    been the public ``evidence_errors`` key (``receipt.py`` ``"evidence_errors":errors``), and Task 4
    Step 3 requires the authority errors to be included in that same accumulated list.  Asserting on
    a non-existent key would be a KeyError rather than a behavioural lock, so the accumulated list is
    read here.
    """
    return list(receipt.get("evidence_errors") or [])


def _has_authority_axis(errors) -> bool:
    return any(AXIS_SUBJECT_AUTHORITY_PREFIX in str(error) for error in errors or [])


# ============================================================================================
# TASK 1 -- the A-prime RED receipt threat contract
# ============================================================================================
def test_receipt_missing_authority_is_not_claimable(ap):
    """(1) Omission of the authoritative subject record must fail closed, not claim.

    RED at the unmodified head: no such gate exists, so this honest receipt is
    ``m3_would_be_claimable=True`` with ``evidence_errors == []``.
    """
    receipt = build_receipt(**_receipt_kwargs(ap))

    assert receipt["m3_would_be_claimable"] is False, _evidence_errors(receipt)
    assert AXIS_SUBJECT_AUTHORITY_NOT_BOUND in _evidence_errors(receipt)


def test_receipt_wrong_valid_member_interval_with_attestation_rehash_is_refused(ap):
    """(2) A rehashed observation interval of DIFFERENT BUT VALID measured PTS members is refused.

    The M3-OPEN-2 defect: the receipt independently rederives endpoint MEMBERSHIP (M-R2) but never
    binds the observation interval to the authoritative refinement interval, so rewriting
    ``(0, 120)`` to ``(40, 80)`` -- both real presentation-PTS members -- and recomputing the
    attestation evidence digest survives every receipt seam.
    """
    record = ap["record"]
    measured = ap["measurement"]
    pts = list(measured["pts_ticks"])
    wrong_start, wrong_end = pts[1], pts[2]
    assert (wrong_start, wrong_end) != (record["start_ticks"], record["end_ticks"])

    forged = _rehash_attestation(_mutate_first_observation(
        ap["attestation"], lambda o: o.update({"start_ticks": wrong_start, "end_ticks": wrong_end})))
    observation = forged["observations"][0]
    # Guard: the forgery is genuinely a different, still-valid interval, and the self-rehash is
    # consistent, so neither M-R2 membership nor the M3-R1 digest axis can be the refusal.
    assert observation["endpoints_are_pts_members"] is True
    assert (observation["start_ticks"], observation["end_ticks"]) != (record["start_ticks"],
                                                                     record["end_ticks"])
    assert authority.is_refusal(authority.assert_evidence_digest(ATTESTATION, forged)) is False
    accepted, errors = verify_verifier_report(
        _bare_report(ap, forged), subject_ref=record["refinement_id"],
        source_content_digest=measured["source_bytes_sha256"],
        stream_index=measured["stream_index"], expected_verifier_attempt_id=ATTEMPT_ID)
    assert errors == [], errors
    assert accepted is not None

    report_path = _persist_report(ap, _bare_report(ap, forged), "wrong-interval-report.json")
    receipt = _receipt_with_authority(ap, record, verification_report_path=report_path)

    assert receipt["m3_would_be_claimable"] is False, _evidence_errors(receipt)
    assert any(AXIS_SUBJECT_AUTHORITY_INTERVAL_MISMATCH in str(e)
               for e in _evidence_errors(receipt)), _evidence_errors(receipt)


def test_receipt_refinement_interval_rewrite_with_stale_subject_id_is_refused(ap):
    """(3) Refinement interval rewrite + refinement digest rehash + STALE ``refinement_id``.

    The forgery is fully self-consistent as evidence (its declared refinement digest IS the
    recomputation) but its stored subject id is no longer the canonical rederivation, so it cannot
    be authority for the subject it claims to be.
    """
    record = ap["record"]
    pts = list(ap["measurement"]["pts_ticks"])
    forged = dict(record, start_ticks=pts[1], end_ticks=pts[2])
    forged["evidence_digest"] = authority.evidence_digest(REFINEMENT, forged)

    assert forged["refinement_id"] == record["refinement_id"], "the stored subject id is STALE"
    assert authority.is_refusal(authority.assert_evidence_digest(REFINEMENT, forged)) is False
    canonical = _producer_identity(
        attempt_id=forged["attempt_id"], source_revision_id=forged["source_revision_id"],
        stream_index=forged["stream_index"], start_ticks=forged["start_ticks"],
        end_ticks=forged["end_ticks"], time_domain=forged["time_domain"],
        source_content_digest=forged["source_content_digest"])
    assert canonical != forged["refinement_id"], "the rewritable interval must move the identity"

    receipt = _receipt_with_authority(ap, forged)

    assert receipt["m3_would_be_claimable"] is False, _evidence_errors(receipt)
    assert _has_authority_axis(_evidence_errors(receipt)), _evidence_errors(receipt)
    assert AXIS_SUBJECT_AUTHORITY_NOT_BOUND not in _evidence_errors(receipt)


def test_receipt_recomputed_alternate_subject_cannot_impersonate_the_selected_subject(ap):
    """(4) Interval rewrite + RECOMPUTED canonical subject id + recomputed digest, against the
    ORIGINAL caller ``subject_ref`` and the ORIGINAL attestation subject.

    The alternate record is internally irreproachable -- canonical id, canonical digest, byte-bound
    -- and that is exactly why the refusal must come from the cross-binding between the SELECTED
    caller/attestation subject and the supplied authority.
    """
    record = ap["record"]
    pts = list(ap["measurement"]["pts_ticks"])
    forged = dict(record, start_ticks=pts[1], end_ticks=pts[2])
    forged["refinement_id"] = _producer_identity(
        attempt_id=forged["attempt_id"], source_revision_id=forged["source_revision_id"],
        stream_index=forged["stream_index"], start_ticks=forged["start_ticks"],
        end_ticks=forged["end_ticks"], time_domain=forged["time_domain"],
        source_content_digest=forged["source_content_digest"])
    forged["evidence_digest"] = authority.evidence_digest(REFINEMENT, forged)

    assert forged["refinement_id"] != record["refinement_id"]
    assert is_binding_eligible(forged) is True, forged
    assert authority.is_refusal(authority.assert_evidence_digest(REFINEMENT, forged)) is False

    receipt = _receipt_with_authority(ap, forged)

    assert receipt["m3_would_be_claimable"] is False, _evidence_errors(receipt)
    assert _has_authority_axis(_evidence_errors(receipt)), _evidence_errors(receipt)


def test_receipt_alternate_byte_source_authority_is_refused(ap):
    """(5) A second FULLY VALID refinement over DIFFERENT synthetic container bytes.

    It is genuine binding authority -- for other bytes.  Receipt-side byte/stream identity is a
    separate mandatory predicate from subject identity, so it can never satisfy this receipt.
    """
    work = ap["tmp"] / "alternate"
    work.mkdir()
    other = _write_cfr(work, name="other.mp4", deltas=(50, 50, 50, 50))
    other_measured, other_record = _honest_refinement(other, attempt_id="attempt-w1-ap-alt",
                                                      revision="rev-w1-ap-alt")
    assert other_measured["source_bytes_sha256"] != ap["measurement"]["source_bytes_sha256"]
    assert is_binding_eligible(other_record) is True

    receipt = _receipt_with_authority(ap, other_record)

    assert receipt["m3_would_be_claimable"] is False, _evidence_errors(receipt)
    assert _has_authority_axis(_evidence_errors(receipt)), _evidence_errors(receipt)


def test_receipt_honest_authoritative_record_reaches_claimability(ap):
    """POSITIVE CONTROL: the honest authoritative refinement keeps the receipt claimable.

    RED at the head for the interface reason (``authoritative_subject_record`` does not exist), and
    GREEN after Task 4.  Without this control the negative locks above could rot into vacuous
    "always non-claimable" assertions.
    """
    receipt = _receipt_with_authority(ap, ap["record"])

    assert receipt["m3_would_be_claimable"] is True, _evidence_errors(receipt)
    assert receipt["m3_blocked_by"] is None
    assert _evidence_errors(receipt) == []



# ============================================================================================
# TASK 2 -- one canonical refinement subject-identity primitive
# ============================================================================================
def test_canonical_refinement_id_reproduces_the_real_producer_identity(ap):
    """The helper must return the producer's OWN persisted ``ref_<16 hex>`` identity."""
    record = ap["record"]
    expected = _producer_identity(**_identity_kwargs(record))
    assert record["refinement_id"] == expected

    identity = _canonical_refinement_id(**_identity_kwargs(record))

    assert type(identity) is str
    assert identity == record["refinement_id"] == expected
    assert identity.startswith("ref_") and len(identity) == 20
    assert set(identity[len("ref_"):]) <= set("0123456789abcdef")


IDENTITY_MUTATIONS = (
    ("start_ticks", lambda r: dict(r, start_ticks=r["start_ticks"] + 40)),
    ("end_ticks", lambda r: dict(r, end_ticks=r["end_ticks"] + 40)),
    ("source_content_digest", lambda r: dict(r, source_content_digest="b" * 64)),
    ("stream_index", lambda r: dict(r, stream_index=r["stream_index"] + 1)),
    ("time_domain", lambda r: dict(r, time_domain="source_frame")),
    ("attempt_id", lambda r: dict(r, attempt_id=r["attempt_id"] + "-other")),
    ("source_revision_id", lambda r: dict(r, source_revision_id=r["source_revision_id"] + "-other")),
)


@pytest.mark.parametrize("label,mutate", IDENTITY_MUTATIONS, ids=[m[0] for m in IDENTITY_MUTATIONS])
def test_canonical_refinement_id_moves_with_every_identity_field(ap, label, mutate):
    """Every preimage field is identity-bearing: changing it must move the canonical id."""
    record = ap["record"]
    other = mutate(record)

    assert _canonical_refinement_id(**_identity_kwargs(other)) == _producer_identity(
        **_identity_kwargs(other)), label
    assert _canonical_refinement_id(**_identity_kwargs(other)) != record["refinement_id"], label


CANONICAL_REFUSAL_CASES = (
    pytest.param({"stream_index": True}, id="stream_index_bool"),
    pytest.param({"stream_index": 0.0}, id="stream_index_float"),
    pytest.param({"stream_index": _LyingInt(0)}, id="stream_index_int_subclass"),
    pytest.param({"stream_index": "0"}, id="stream_index_string"),
    pytest.param({"start_ticks": False}, id="start_ticks_bool"),
    pytest.param({"start_ticks": 0.0}, id="start_ticks_float"),
    pytest.param({"start_ticks": _LyingInt(0)}, id="start_ticks_int_subclass"),
    pytest.param({"end_ticks": True}, id="end_ticks_bool"),
    pytest.param({"end_ticks": 120.0}, id="end_ticks_float"),
    pytest.param({"end_ticks": _LyingInt(120)}, id="end_ticks_int_subclass"),
    pytest.param({"attempt_id": None}, id="attempt_id_none"),
    pytest.param({"attempt_id": ""}, id="attempt_id_empty"),
    pytest.param({"attempt_id": _LyingStr("attempt-w1-ap-1")}, id="attempt_id_str_subclass"),
    pytest.param({"source_revision_id": None}, id="revision_none"),
    pytest.param({"source_revision_id": ""}, id="revision_empty"),
    pytest.param({"source_revision_id": _LyingStr("rev-w1-ap-1")}, id="revision_str_subclass"),
    pytest.param({"time_domain": None}, id="time_domain_none"),
    pytest.param({"time_domain": ""}, id="time_domain_empty"),
    pytest.param({"time_domain": _LyingStr("source_pts")}, id="time_domain_str_subclass"),
    pytest.param({"source_content_digest": None}, id="digest_none"),
    pytest.param({"source_content_digest": ""}, id="digest_empty"),
    pytest.param({"source_content_digest": _LyingStr("a" * 64)}, id="digest_str_subclass"),
)


@pytest.mark.parametrize("mutation", CANONICAL_REFUSAL_CASES)
def test_canonical_refinement_id_fails_closed_on_malformed_input(ap, mutation):
    """Exact-type discipline: a bool/float/subclass/missing identity field is never an identity."""
    kwargs = dict(_identity_kwargs(ap["record"]), **mutation)

    assert _canonical_refinement_id(**kwargs) is None, mutation


HONEST_IDENTITY_MATRIX = ("cfr_half_open", "cfr_stream_tail", "vfr_half_open",
                          "rational_30000_1001", "duplicate_pts_retained", "source_frame_ordinal")


@pytest.mark.parametrize("case", HONEST_IDENTITY_MATRIX)
def test_canonical_refinement_id_is_producer_equivalent_over_the_honest_matrix(tmp_path, case):
    """PRODUCER EQUIVALENCE: ``refine()`` still mints the frozen identity for every honest shape.

    The expected value is the TEST-LOCAL transcription of the producer formula as it stood before
    the Task-2 refactor, so this matrix fails if the shared helper ever migrates refinement identity.
    """
    if case == "rational_30000_1001":
        container = tmp_path / "rational.mp4"
        container.write_bytes(build_recipe("cfr_30000_1001"))
    elif case == "duplicate_pts_retained":
        container = tmp_path / "duplicate.mp4"
        container.write_bytes(build_recipe("duplicate_pts_retained"))
    elif case == "vfr_half_open":
        container = tmp_path / "vfr.mp4"
        container.write_bytes(build_recipe("vfr_nonuniform"))
    else:
        container = tmp_path / "cfr.mp4"
        container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40, 40)))

    measured = parse_iso_bmff_timing(container)
    pts = list(measured["pts_ticks"])
    tail = case == "cfr_stream_tail"
    ordinal = case == "source_frame_ordinal"
    _measured, record = _honest_refinement(
        container,
        start=pts[0],
        end=measured["duration_ts"] if tail else (2 if ordinal else pts[1]),
        time_domain="source_frame" if ordinal else "source_pts",
        precision="source-frame" if ordinal else "source-pts")

    assert is_binding_eligible(record) is True, record
    assert record["refinement_id"] == _producer_identity(**_identity_kwargs(record)), case
    assert _canonical_refinement_id(**_identity_kwargs(record)) == record["refinement_id"], case


def test_non_binding_refusal_identity_path_is_unchanged_and_the_strict_helper_refuses(ap):
    """The non-binding refusal path keeps its INLINE preimage (plan Task 2 Step 2/3).

    ``_non_binding_record`` intentionally admits values the strict canonical helper refuses, so its
    persisted identity must NOT migrate: a refused request still identifies exactly the subject the
    caller asked for.
    """
    measured = ap["measurement"]
    pts = list(measured["pts_ticks"])
    table = PtsTable(TimeBase(1, measured["media_timescale"]), tuple(pts))
    requested = (pts[0] + 0.5, pts[1])
    refused = refine(table, requested, attempt_id=ATTEMPT_ID, tool_identity=TOOL_IDENTITY,
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id="rev-w1-ap-1",
                     source_content_digest=measured["source_bytes_sha256"],
                     stream_index=measured["stream_index"], container_path=str(ap["container"]))

    assert refused["blocked"] == "REQUESTED_ENDPOINTS_NOT_EXACT_INTEGERS"
    assert refused["produced_by_gate3_refinement_attempt"] is False
    assert refused["refinement_id"] == _producer_identity(
        attempt_id=ATTEMPT_ID, source_revision_id="rev-w1-ap-1",
        stream_index=measured["stream_index"], start_ticks=requested[0], end_ticks=requested[1],
        time_domain="source_pts", source_content_digest=measured["source_bytes_sha256"])
    assert _canonical_refinement_id(
        attempt_id=ATTEMPT_ID, source_revision_id="rev-w1-ap-1",
        stream_index=measured["stream_index"], start_ticks=requested[0], end_ticks=requested[1],
        time_domain="source_pts", source_content_digest=measured["source_bytes_sha256"]) is None


# ============================================================================================
# TASK 3 -- the neutral authoritative observation-binding primitive
# ============================================================================================
class _ExplodingResolver:
    """A caller-supplied resolver whose every access is a test failure.

    The primitive must never call a caller-supplied method/resolver: a record's own
    ``_origin_resolver`` / ``_admitted_mapping_digests`` keys are consumption inputs of the QC
    MATCHED PASS path (``evidence.may_consume_for_pass``), never authority for this primitive.
    """

    def get(self, *_args, **_kwargs):
        raise AssertionError("the primitive must never consult a caller-supplied resolver")

    def __getitem__(self, _key):
        raise AssertionError("the primitive must never consult a caller-supplied resolver")

    def __contains__(self, _key):
        raise AssertionError("the primitive must never consult a caller-supplied resolver")


def _authoritative_binding(record, attestation, *, source_content_digest, expected_subject_ref=None):
    """The Task-3 primitive, imported FUNCTION-LOCALLY (see ``_canonical_refinement_id``)."""
    from gate3.evidence import authoritative_observation_binding

    return authoritative_observation_binding(record, attestation,
                                             source_content_digest=source_content_digest,
                                             expected_subject_ref=expected_subject_ref)


@pytest.fixture
def bound(tmp_path):
    """One honest refinement subject plus its honest producer attestation (no receipt scaffold)."""
    container = _write_cfr(tmp_path, name="bound.mp4")
    measured, record = _honest_refinement(container, attempt_id="attempt-w1-ap-bound",
                                          revision="rev-w1-ap-bound")
    attestation = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id="attempt-w1-ap-bound")
    assert attestation["agreement"] == "AGREE", attestation["observations"]
    assert attestation["observations"][0]["observed_evidence_ref"] == authority.evidence_digest(
        REFINEMENT, record)
    return {"container": container, "measurement": measured, "record": record,
            "attestation": attestation, "digest": measured["source_bytes_sha256"]}


def _matched_record(digest) -> dict:
    """A MATCHED support record whose match is attributable (mirrors the accepted QC fixtures)."""
    mapping_digest = "c" * 64
    return {
        "refinement_id": "ref-w1-ap-matched-1",
        "evidence_class": "MATCHED",
        "method_kind": "deterministic",
        "replay_availability": "replayable",
        "source_content_digest": digest,
        "stream_index": 0,
        "match_relation_ref": "match:rel-w1-ap-1",
        "mapping_artifact_ref": "mapping:w1-ap-1",
        "mapping_evidence_digest": mapping_digest,
        "subjects": ["subject-w1-ap-a", "subject-w1-ap-b"],
        "relation": "same-source-interval",
        "coordinate_space_key": "source_pts",
        "subject_origins": [
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:w1-ap-a"},
            {"kind": authority.ORIGIN_NAMED_BYTES, "ref": "named:w1-ap-b"},
        ],
        "origin": {"kind": authority.ORIGIN_MATCH_RELATION, "ref": "match:rel-w1-ap-1"},
        "_origin_resolver": {
            (authority.ORIGIN_NAMED_BYTES, "named:w1-ap-a"): "d" * 64,
            (authority.ORIGIN_NAMED_BYTES, "named:w1-ap-b"): "e" * 64,
            (authority.ORIGIN_MATCH_RELATION, "match:rel-w1-ap-1"): "f" * 64,
        },
        "_admitted_mapping_digests": {mapping_digest},
    }


def _retarget_matched(bound, record, reference):
    """Re-target the honest observation at a MATCHED subject carrying ``reference``."""
    forged = _mutate_first_observation(bound["attestation"], lambda o: (
        o.__setitem__("refinement_id", record["refinement_id"]),
        o.__setitem__("observed_evidence_ref", reference)))
    forged["subject_assertion_refs"] = [record["refinement_id"]]
    return _rehash_attestation(forged)


# ------------------------------------------------------------------ honest identity
def test_authoritative_binding_returns_the_recomputed_refinement_identity(bound):
    """The honest refinement's independently recomputed evidence identity, with and without a pin."""
    record = bound["record"]
    expected = authority.evidence_digest(REFINEMENT, record)
    assert record["evidence_digest"] == expected

    assert _authoritative_binding(record, bound["attestation"],
                                  source_content_digest=bound["digest"]) == expected
    assert _authoritative_binding(record, bound["attestation"],
                                  source_content_digest=bound["digest"],
                                  expected_subject_ref=record["refinement_id"]) == expected
    # An UNPINNED call is the same question the QC consuming seam asks; a record that declares no
    # digest at all is still identified by the RECOMPUTATION (the accepted M3-R2 positive control).
    undeclared = {key: value for key, value in record.items() if key != "evidence_digest"}
    assert _authoritative_binding(undeclared, bound["attestation"],
                                  source_content_digest=bound["digest"]) == expected


def test_authoritative_binding_never_consults_a_caller_supplied_resolver(bound):
    """The record's own resolver/admitted-mapping keys are NOT authority for this primitive."""
    record = dict(bound["record"], _origin_resolver=_ExplodingResolver(),
                  _admitted_mapping_digests=_ExplodingResolver())
    expected = authority.evidence_digest(REFINEMENT, record)

    assert _authoritative_binding(record, bound["attestation"],
                                  source_content_digest=bound["digest"]) == expected


# ------------------------------------------------------------------ subject identity refusals
def test_authoritative_binding_refuses_a_stale_canonical_subject_id(bound):
    """Interval rewrite + refinement rehash while the STORED subject id stays behind."""
    record = bound["record"]
    pts = list(bound["measurement"]["pts_ticks"])
    forged = dict(record, start_ticks=pts[1], end_ticks=pts[2])
    forged["evidence_digest"] = authority.evidence_digest(REFINEMENT, forged)

    assert forged["refinement_id"] == record["refinement_id"]
    assert _authoritative_binding(forged, bound["attestation"],
                                  source_content_digest=bound["digest"]) is None


@pytest.mark.parametrize("expected", [
    pytest.param("ref_" + "0" * 16, id="other_canonical_looking_ref"),
    pytest.param("", id="empty"),
    pytest.param(0, id="int"),
    pytest.param(True, id="bool"),
    pytest.param(_LyingStr("ref_0123456789abcdef"), id="str_subclass"),
], ids=lambda value: None)
def test_authoritative_binding_refuses_a_wrong_expected_subject_ref(bound, expected):
    """When the caller pins a subject, the record's own subject identity must equal it exactly."""
    assert _authoritative_binding(bound["record"], bound["attestation"],
                                  source_content_digest=bound["digest"],
                                  expected_subject_ref=expected) is None


def test_authoritative_binding_expected_subject_ref_none_is_no_expectation(bound):
    """``expected_subject_ref=None`` means "no pin", never "match the literal None"."""
    record = bound["record"]
    assert _authoritative_binding(record, bound["attestation"], source_content_digest=bound["digest"],
                                  expected_subject_ref=None) == authority.evidence_digest(
        REFINEMENT, record)


def test_authoritative_binding_refuses_a_fully_recomputed_alternate_subject(bound):
    """A canonical-looking alternate subject id still cannot be the SELECTED subject.

    The alternate record is INTERNALLY irreproachable -- canonical subject id, canonical evidence
    digest, binding-eligible bytes, the same source and the same interval -- so only the caller's
    pinned SELECTION can refuse it.
    """
    record = bound["record"]
    forged = dict(record, source_revision_id=record["source_revision_id"] + "-alternate")
    forged["refinement_id"] = _producer_identity(**_identity_kwargs(forged))
    forged["evidence_digest"] = authority.evidence_digest(REFINEMENT, forged)
    assert forged["refinement_id"] != record["refinement_id"]
    assert is_binding_eligible(forged) is True, forged

    # Pinned to the ORIGINALLY selected subject it is refused on the caller's own selection ...
    assert _authoritative_binding(forged, bound["attestation"],
                                  source_content_digest=bound["digest"],
                                  expected_subject_ref=record["refinement_id"]) is None
    # ... and even when an attestation is re-targeted at the ALTERNATE subject, the unpinned call
    # identifies that alternate subject and never the originally selected one.
    retargeted = _rehash_attestation(_mutate_first_observation(
        bound["attestation"], lambda o: o.__setitem__("refinement_id", forged["refinement_id"])))
    assert _authoritative_binding(forged, retargeted,
                                  source_content_digest=bound["digest"]) == forged["evidence_digest"]
    # A subject-key change alone does NOT move the evidence identity (``source_revision_id`` is not
    # part of the refinement evidence projection): the SELECTED SUBJECT is what the pin protects, and
    # that is exactly why the receipt side must cross-bind caller/stored/attestation subject ids IN
    # ADDITION to the evidence identity.
    assert forged["evidence_digest"] == record["evidence_digest"]
    assert _authoritative_binding(forged, retargeted, source_content_digest=bound["digest"],
                                  expected_subject_ref=record["refinement_id"]) is None


# ------------------------------------------------------------------ record evidence identity
DECLARED_DIGEST_REFUSALS = (
    pytest.param("0" * 64, id="valid_shape_wrong"),
    pytest.param("z" * 64, id="non_hex_64"),
    pytest.param("A" * 64, id="uppercase_hex_64"),
    pytest.param("0" * 63, id="short_63"),
    pytest.param(0, id="int"),
    pytest.param(_LyingStr("0" * 64), id="str_subclass"),
)


@pytest.mark.parametrize("declared", DECLARED_DIGEST_REFUSALS)
def test_authoritative_binding_refuses_a_mismatched_or_malformed_declared_digest(bound, declared):
    """A declared ``evidence_digest`` is a CHECK on the recomputation, never an assertion."""
    forged = dict(bound["record"], evidence_digest=declared)

    assert _authoritative_binding(forged, bound["attestation"],
                                  source_content_digest=bound["digest"]) is None


#: Adversarial values placed INSIDE an evidence-bearing field of the refinement projection.
#: ``authority.canonical_json`` refuses NaN/Infinity (``ValueError``) and cannot serialize
#: ``bytes``/``set``/arbitrary objects (``TypeError``), so the recomputation is genuinely impossible.
UNCOMPUTABLE_IDENTITY_CASES = (
    pytest.param("time_base", {"num": float("nan"), "den": 1000}, id="time_base_nan"),
    pytest.param("time_base", {"num": float("inf"), "den": 1000}, id="time_base_pos_inf"),
    pytest.param("time_base", {"num": float("-inf"), "den": 1000}, id="time_base_neg_inf"),
    pytest.param("time_base", {"num": b"raw", "den": 1000}, id="time_base_bytes"),
    pytest.param("time_base", {"num": {1, 2}, "den": 1000}, id="time_base_set"),
    pytest.param("time_base", {"num": object(), "den": 1000}, id="time_base_object"),
    pytest.param("endpoint_semantics", b"raw", id="endpoint_semantics_bytes"),
)


@pytest.mark.parametrize("field,value", [(c.values[0], c.values[1]) for c in UNCOMPUTABLE_IDENTITY_CASES],
                         ids=[c.id for c in UNCOMPUTABLE_IDENTITY_CASES])
def test_authoritative_binding_never_raises_on_an_uncomputable_identity(bound, field, value):
    """An identity that CANNOT be recomputed is refused closed -- never a traceback."""
    forged = dict(bound["record"], **{field: value})

    assert _authoritative_binding(forged, bound["attestation"],
                                  source_content_digest=bound["digest"]) is None


# ------------------------------------------------------------------ byte authority / source
@pytest.mark.parametrize("mutation", [
    pytest.param({"validation_results": []}, id="byte_binding_entry_removed"),
    pytest.param({"produced_by_gate3_refinement_attempt": False}, id="not_produced_by_refinement"),
    pytest.param({"evidence_class": "VISUALLY_OBSERVED"}, id="not_measured_or_matched"),
    pytest.param({"evidence_class": None}, id="evidence_class_absent"),
    pytest.param({"evidence_class": "measured"}, id="evidence_class_wrong_case"),
], ids=lambda value: None)
def test_authoritative_binding_refuses_a_non_binding_or_wrong_kind_record(bound, mutation):
    """MEASURED refinement authority requires the sanctioned byte-authority predicate."""
    forged = dict(bound["record"], **mutation)

    assert _authoritative_binding(forged, bound["attestation"],
                                  source_content_digest=bound["digest"]) is None


def test_authoritative_binding_refuses_a_wrong_source_digest(bound):
    """An identity OF other bytes is not an identity of the receipt's bytes."""
    other = "b" * 64
    assert other != bound["digest"]

    assert _authoritative_binding(bound["record"], bound["attestation"],
                                  source_content_digest=other) is None
    assert _authoritative_binding(dict(bound["record"], source_content_digest=other),
                                  bound["attestation"],
                                  source_content_digest=bound["digest"]) is None


# ------------------------------------------------------------------ observation isolation
def test_authoritative_binding_refuses_a_missing_matching_observation(bound):
    """No observation names the consumed subject -> no identity."""
    other = _rehash_attestation(_mutate_first_observation(
        bound["attestation"], lambda o: o.__setitem__("refinement_id", "ref-not-this-subject")))
    empty = _rehash_attestation(dict(bound["attestation"], observations=[], observed_result=[]))
    no_list = dict(bound["attestation"], observations=None)

    assert _authoritative_binding(bound["record"], other, source_content_digest=bound["digest"]) is None
    assert _authoritative_binding(bound["record"], empty, source_content_digest=bound["digest"]) is None
    assert _authoritative_binding(bound["record"], no_list, source_content_digest=bound["digest"]) is None


def test_authoritative_binding_refuses_a_duplicate_matching_observation(bound):
    """EXACTLY ONE observation may identify the consumed subject (no duplicate laundering)."""
    duplicated = copy.deepcopy(bound["attestation"])
    duplicated["observations"] = [dict(duplicated["observations"][0]),
                                  dict(duplicated["observations"][0])]
    duplicated["observed_result"] = [dict(o) for o in duplicated["observations"]]
    duplicated = _rehash_attestation(duplicated)

    assert _authoritative_binding(bound["record"], duplicated,
                                  source_content_digest=bound["digest"]) is None


@pytest.mark.parametrize("reference", [
    pytest.param("0" * 64, id="well_shaped_not_the_identity"),
    pytest.param("z" * 64, id="non_hex_64"),
    pytest.param("A" * 64, id="uppercase_64"),
    pytest.param(None, id="none"),
    pytest.param(0, id="int"),
    pytest.param(_LyingStr("0" * 64), id="str_subclass"),
    pytest.param(_LyingStr("short"), id="str_subclass_short"),
], ids=lambda value: None)
def test_authoritative_binding_refuses_a_wrong_observed_evidence_ref(bound, reference):
    """The declared reference must BE the independently recomputed identity, of exact type."""
    forged = _rehash_attestation(_mutate_first_observation(
        bound["attestation"], lambda o: o.__setitem__("observed_evidence_ref", reference)))

    assert _authoritative_binding(bound["record"], forged,
                                  source_content_digest=bound["digest"]) is None


def test_authoritative_binding_refuses_an_absent_observed_evidence_ref(bound):
    forged = _rehash_attestation(_mutate_first_observation(
        bound["attestation"], lambda o: o.pop("observed_evidence_ref", None)))

    assert _authoritative_binding(bound["record"], forged,
                                  source_content_digest=bound["digest"]) is None


# ------------------------------------------------------------------ exact interval identity
INTERVAL_MISMATCHES = (
    ("start_ticks", 40, None),
    ("end_ticks", 40, None),
    ("time_domain", "source_frame", None),
    ("time_domain", 7, None),
    ("time_domain", _LyingStr("source_pts"), None),
    ("end_is_stream_tail", True, None),
    ("end_is_stream_tail", 0, None),
    ("end_is_stream_tail", 1, None),
    ("end_is_stream_tail", "yes", None),
    ("start_ticks", False, None),
    ("start_ticks", 0.0, None),
    ("start_ticks", _LyingInt(0), None),
    ("end_ticks", 120.0, None),
    ("end_ticks", _LyingInt(120), None),
    ("start_ticks", None, None),
)


@pytest.mark.parametrize("field,value", [(c[0], c[1]) for c in INTERVAL_MISMATCHES],
                         ids=[f"{c[0]}={c[1]!r}" for c in INTERVAL_MISMATCHES])
def test_authoritative_binding_refuses_any_interval_identity_mismatch(bound, field, value):
    """The observation interval must BE the authoritative record's interval, exactly typed."""
    forged = _rehash_attestation(_mutate_first_observation(
        bound["attestation"], lambda o: o.__setitem__(field, value)))

    assert _authoritative_binding(bound["record"], forged,
                                  source_content_digest=bound["digest"]) is None


RECORD_ENDPOINT_MUTATIONS = (
    ("start_ticks", False),
    ("start_ticks", 0.0),
    ("start_ticks", _LyingInt(0)),
    ("end_ticks", 120.0),
    ("end_ticks", _LyingInt(120)),
    ("stream_index", True),
    ("stream_index", 0.0),
    ("time_domain", _LyingStr("source_pts")),
)


@pytest.mark.parametrize("field,value", RECORD_ENDPOINT_MUTATIONS,
                         ids=[f"{f}={v!r}" for f, v in RECORD_ENDPOINT_MUTATIONS])
def test_authoritative_binding_refuses_non_exact_record_identity_types(bound, field, value):
    """A non-exact record-side identity component cannot mint a canonical subject."""
    forged = dict(bound["record"], **{field: value})

    assert _authoritative_binding(forged, bound["attestation"],
                                  source_content_digest=bound["digest"]) is None


# ------------------------------------------------------------------ MATCHED kind preservation
def test_authoritative_binding_preserves_matched_kind_semantics(bound):
    """MATCHED is admitted on its OWN evidence identity and carries no interval/byte proofs.

    Parent adjudication A-prime-1: the primitive performs KIND-SPECIFIC proofs, so the accepted
    MATCHED positive control has to keep working.  A MATCHED record can therefore never BE refinement
    interval authority: it returns the MATCHED identity (never the REFINEMENT one), which is exactly
    why the successor receipt lane additionally requires ``evidence_class == "MEASURED"``.
    """
    record = _matched_record(bound["digest"])
    matched_identity = authority.evidence_digest(MATCHED, record)
    refinement_identity = authority.evidence_digest(REFINEMENT, record)
    assert matched_identity != refinement_identity, "the projections must diverge for this lock"
    assert "evidence_digest" not in record
    attestation = _retarget_matched(bound, record, matched_identity)

    assert _authoritative_binding(record, attestation,
                                  source_content_digest=bound["digest"]) == matched_identity
    assert _authoritative_binding(record, attestation, source_content_digest=bound["digest"],
                                  expected_subject_ref=record["refinement_id"]) == matched_identity
    # The MATCHED record is NOT identified with any refinement evidence identity.
    assert _authoritative_binding(record, attestation,
                                  source_content_digest=bound["digest"]) != refinement_identity
    # This is not an implementation artifact of the interval equality: the MATCHED record carries no
    # byte-bound interval at all, so no refinement-authority proof could ever be satisfied by it.
    assert not [field for field in INTERVAL_FIELDS if field in record]


def test_authoritative_binding_matched_refusals_are_kind_preserving(bound):
    """MATCHED keeps the accepted ref/identity/expected-subject discipline and nothing more."""
    record = _matched_record(bound["digest"])
    matched_identity = authority.evidence_digest(MATCHED, record)

    assert _authoritative_binding(record, _retarget_matched(bound, record, "0" * 64),
                                  source_content_digest=bound["digest"]) is None
    assert _authoritative_binding(record, _retarget_matched(bound, record, matched_identity),
                                  source_content_digest=bound["digest"],
                                  expected_subject_ref="ref_" + "0" * 16) is None
    assert _authoritative_binding(dict(record, evidence_digest="0" * 64),
                                  _retarget_matched(bound, record, matched_identity),
                                  source_content_digest=bound["digest"]) is None
    assert _authoritative_binding(record, _retarget_matched(bound, record, matched_identity),
                                  source_content_digest="b" * 64) is None
    # The MATCHED resolver keys are deliberately NOT authority: the primitive returns the identity
    # even when they are poisoned (the QC PASS path remains the place that consumes them).
    poisoned = dict(record, _origin_resolver=_ExplodingResolver(),
                    _admitted_mapping_digests=_ExplodingResolver())
    assert _authoritative_binding(poisoned, _retarget_matched(bound, record, matched_identity),
                                  source_content_digest=bound["digest"]) == matched_identity


# ------------------------------------------------------------------ never raises
NON_RECORD_CASES = (
    pytest.param(None, id="none"),
    pytest.param([], id="list"),
    pytest.param("record", id="string"),
    pytest.param(0, id="int"),
    pytest.param(object(), id="object"),
)


@pytest.mark.parametrize("record", NON_RECORD_CASES)
def test_authoritative_binding_never_raises_on_a_non_record(bound, record):
    assert _authoritative_binding(record, bound["attestation"],
                                  source_content_digest=bound["digest"]) is None


NON_ATTESTATION_CASES = (
    pytest.param(None, id="none"),
    pytest.param({}, id="empty"),
    pytest.param("attestation", id="string"),
    pytest.param(0, id="int"),
    pytest.param({"observations": "not-a-list"}, id="observations_not_a_list"),
    pytest.param({"observations": [None, 5, "x"]}, id="observations_not_objects"),
    pytest.param({"observations": [{}]}, id="observation_without_subject"),
)


@pytest.mark.parametrize("attestation", NON_ATTESTATION_CASES)
def test_authoritative_binding_never_raises_on_a_malformed_attestation(bound, attestation):
    assert _authoritative_binding(bound["record"], attestation,
                                  source_content_digest=bound["digest"]) is None


def test_authoritative_binding_never_raises_on_a_lying_subclass_identity(bound):
    """A record whose own identity components lie can never return an identity -- and never raises."""
    lying = dict(bound["record"], attempt_id=_LyingStr(bound["record"]["attempt_id"]),
                 stream_index=_LyingInt(bound["record"]["stream_index"]))

    assert _authoritative_binding(lying, bound["attestation"],
                                  source_content_digest=bound["digest"]) is None


# ============================================================================================
# TASK 5 STEP 4 -- the frozen Root-N caller-convergence delta, proven by DIRECT CALL
# ============================================================================================
COORDINATOR_PATH = REPO_ROOT / "src/vip_fvs/coordinator.py"
#: The EXACT one-line Root-N convergence delta (prompt §14 / design §17), recorded durably in
#: ``.orchestration/.../goals/root-m/handoff.json`` as ``ROOT_N_M_RECEIPT_AUTHORITY_WIRING``.
ROOT_N_WIRING_DELTA = {"authoritative_subject_record": "authoritative", "no_new_resolver": True}


def _coordinator_call_facts() -> dict:
    """Static facts about the READ-ONLY K-owned caller, parsed from the real source.

    Never copied, so this module cannot drift from the caller the frozen Root-N patch is written
    against.  It proves the two plan-Task-5-Step-2 claims directly from the AST:

    * the coordinator's ``build_receipt`` keyword shape (which Root-N's patch must fit into);
    * that the coordinator ALREADY possesses the intended record as the local variable
      ``authoritative`` -- it passes ``authoritative["refinement_id"]`` as the receipt
      ``subject_ref`` and already supplies ``authoritative`` to ``QCReport.support_records``,
      so no new resolver, path lookup or persistence read is required.
    """
    import ast

    def mentions_name(node, name):
        return any(isinstance(child, ast.Name) and child.id == name
                   for child in ast.walk(node))

    def is_subscript_of(node, name, key):
        return (isinstance(node, ast.Subscript)
                and isinstance(node.value, ast.Name) and node.value.id == name
                and isinstance(node.slice, ast.Constant) and node.slice.value == key)

    source = COORDINATOR_PATH.read_text()
    keywords = None
    support_records_uses_authoritative = False
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "build_receipt":
            keywords = {kw.arg: kw.value for kw in node.keywords if kw.arg}
        if isinstance(node, ast.keyword) and node.arg == "support_records":
            support_records_uses_authoritative = mentions_name(node.value, "authoritative")
    assert keywords is not None, f"no build_receipt call found in {COORDINATOR_PATH}"
    return {
        "keyword_names": set(keywords),
        "subject_ref_is_authoritative_refinement_id": is_subscript_of(
            keywords.get("subject_ref"), "authoritative", "refinement_id"),
        # Root N convergence: the receipt call must pass the caller's EXISTING local variable
        # ``authoritative`` directly.  A bare ``ast.Name`` is required: any attribute access,
        # subscript, call, or lookup expression would mean a new resolver/path/persistence read.
        "authoritative_subject_record_is_bare_local_name": (
            isinstance(keywords.get("authoritative_subject_record"), ast.Name)
            and keywords["authoritative_subject_record"].id == "authoritative"),
        "authoritative_subject_record_expression": (
            ast.dump(keywords["authoritative_subject_record"])
            if "authoritative_subject_record" in keywords else None),
        # Structural proof that the supplied value is not produced by any lookup/resolver: every
        # attribute/name reachable inside the added keyword value must be resolver-free.
        "authoritative_subject_record_reaches_no_resolver": (
            "authoritative_subject_record" in keywords
            and all("resolv" not in (getattr(node, "attr", None) or node.id).lower()
                    for node in ast.walk(keywords["authoritative_subject_record"])
                    if isinstance(node, (ast.Attribute, ast.Name)))),
        "support_records_uses_authoritative": support_records_uses_authoritative,
        "source": source,
        "authoritative_is_measured_refinement": "authoritative = dict(refined.measured_refinement)"
                                               in source,
    }


def _root_n_call(ap, authoritative) -> dict:
    """``build_receipt`` with the coordinator's OWN keyword shape plus the frozen Root-N delta.

    The keyword set/order mirrors ``src/vip_fvs/coordinator.py:300-308`` verbatim; only the values
    differ (this fixture's synthetic producers instead of the slice's).  ``authoritative`` is the
    coordinator's local variable name for exactly this measured refinement record, which it already
    passes into ``QCReport.support_records`` -- no resolver, no path lookup, no persistence read.
    """
    return build_receipt(
        candidate_sha=CANDIDATE_SHA, suite_command="synthetic-local-fvs",
        passed=ap["totals"]["modules_passed"],
        verifier_report_path=str(ap["report_path"]),
        container_measurement_path=str(ap["measurement_path"]),
        resource_evidence_path=str(ap["lease_path"]),
        subject_ref=authoritative["refinement_id"],
        discriminating_report_path=str(ap["discriminating_path"]),
        expected_verifier_attempt_id=ATTEMPT_ID,
        control_container_path=str(ap["container"]),
        fixture_container_path=str(ap["fixture_vfr"]),
        run_manifest_path=str(ap["manifest_path"]),
        module_execution_path=str(ap["collection_path"]),
        out_dir=str(ap["tmp"] / "root-n-out"),
        # ---- the frozen Root-N convergence delta: ONE added keyword, nothing else ----
        authoritative_subject_record=authoritative,
    )


def test_root_n_call_shape_direct_call_reaches_claimability(ap):
    """DIRECT-CALL POSITIVE INTEGRATION PROOF for the frozen Root-N call shape.

    ``src/vip_fvs/coordinator.py`` is READ-ONLY in Root M, so the direct call below is the proof of
    the call shape Root N wires into it: the coordinator's EXACT keyword shape, with the single added
    ``authoritative_subject_record=authoritative`` keyword, over a complete honest producer chain.
    It must reach ``m3_would_be_claimable is True`` with ``m3_blocked_by is None`` and
    ``evidence_errors == []``.

    Root-N convergence (this epoch): the same call shape WITHOUT the added keyword is asserted in the
    same test to be fail-closed, which separates "the Root-M API works" from "the K-owned caller
    supplies its already-held authoritative record" (plan Task 5 Step 4 / Root-N Task 8 Step 1).
    """
    authoritative = ap["record"]

    # (0) The caller really is the frozen one: the coordinator's own build_receipt keyword shape is
    # a subset of the new signature (so Root-N's patch fits), and after the Root-N repair the new
    # semantic input IS supplied.  The supplied value must be the coordinator's EXISTING local
    # variable ``authoritative`` -- a bare name, never a resolver, path lookup or persistence read.
    import inspect

    facts = _coordinator_call_facts()
    assert "authoritative_subject_record" in facts["keyword_names"]
    assert facts["keyword_names"] <= set(inspect.signature(build_receipt).parameters), (
        facts["keyword_names"] - set(inspect.signature(build_receipt).parameters))
    assert facts["authoritative_subject_record_is_bare_local_name"] is True, (
        facts["authoritative_subject_record_expression"])
    assert facts["subject_ref_is_authoritative_refinement_id"] is True
    assert facts["support_records_uses_authoritative"] is True
    assert facts["authoritative_is_measured_refinement"] is True
    assert ROOT_N_WIRING_DELTA == {"authoritative_subject_record": "authoritative",
                                   "no_new_resolver": True}
    # The supplier of the argument is the CALLER's own frozen keyword shape.  The evidence that the
    # repair added no resolver/reload/reconstruction is structural: the added value is the bare
    # local name and reaches no resolver-like name, and exactly one receipt call carries it.
    assert facts["authoritative_subject_record_reaches_no_resolver"] is True
    assert facts["source"].count("authoritative_subject_record") == 1, (
        "exactly one receipt call may carry the authoritative subject record")
    # ... and the coordinator already possesses this exact record: it is the measured refinement
    # whose `refinement_id` the caller passes as `subject_ref` (coordinator.py:304) and which it
    # already supplies to QCReport.support_records.
    assert authoritative["evidence_class"] == "MEASURED"
    assert is_binding_eligible(authoritative) is True
    assert _authoritative_binding(
        authoritative, ap["attestation"],
        source_content_digest=ap["measurement"]["source_bytes_sha256"],
        expected_subject_ref=authoritative["refinement_id"]) == authority.evidence_digest(
        REFINEMENT, authoritative)

    # (1) FAIL-CLOSED without the frozen Root-N keyword: diagnostic receipt, non-claimable, and the
    # authority gate names itself.  No exception, no false CLAIMABLE state.
    unwired = build_receipt(
        candidate_sha=CANDIDATE_SHA, suite_command="synthetic-local-fvs",
        passed=ap["totals"]["modules_passed"],
        verifier_report_path=str(ap["report_path"]),
        container_measurement_path=str(ap["measurement_path"]),
        resource_evidence_path=str(ap["lease_path"]),
        subject_ref=authoritative["refinement_id"],
        discriminating_report_path=str(ap["discriminating_path"]),
        expected_verifier_attempt_id=ATTEMPT_ID,
        control_container_path=str(ap["container"]),
        fixture_container_path=str(ap["fixture_vfr"]),
        run_manifest_path=str(ap["manifest_path"]),
        module_execution_path=str(ap["collection_path"]),
        out_dir=str(ap["tmp"] / "root-n-unwired-out"),
    )
    assert unwired["m3_would_be_claimable"] is False
    assert unwired["m3_blocked_by"] == "SUBJECT_AUTHORITY_NOT_BOUND"
    assert _evidence_errors(unwired) == ["SUBJECT_AUTHORITY_NOT_BOUND"]

    # (2) POSITIVE: the frozen Root-N call shape reaches claimability.
    receipt = _root_n_call(ap, authoritative)

    assert receipt["m3_would_be_claimable"] is True, _evidence_errors(receipt)
    assert receipt["m3_blocked_by"] is None
    assert _evidence_errors(receipt) == []
    assert receipt["subject_authority_errors"] == []
    assert receipt["subject_authority_advisory_errors"] == []
    assert receipt["claimed_subject_ref"] == authoritative["refinement_id"]
    assert receipt["container_source_sha256"] == ap["measurement"]["source_bytes_sha256"]
