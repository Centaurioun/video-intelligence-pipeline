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
