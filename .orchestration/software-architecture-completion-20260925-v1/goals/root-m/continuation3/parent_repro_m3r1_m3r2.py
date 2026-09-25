"""Parent-run reproduction of M3-R1 (attestation evidence-digest binding) and
M3-R2 (observed_evidence_ref must BE the consumed support identity) at the
authorized third-continuation start SHA be2fdf1e.

Run from the Root-M worktree:
  PYTHONPATH=src:experiments:. <repo-venv>/python \
    .orchestration/software-architecture-completion-20260925-v1/goals/root-m/continuation3/parent_repro_m3r1_m3r2.py

Uses ONLY locally generated synthetic media (gate3.fixturegen). Read-only: it writes
nothing outside tempfile.mkdtemp() and prints observations.
"""
from __future__ import annotations

import json, pathlib, sys, tempfile

from gate3 import authority
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.receipt import verify_verifier_report
from gate3.refinement import refine
from gate3.verify import build_verifier_attestation_from_re_derivation, run_verification

ATTEMPT = "att-third-continuation-probe"
TOOL = {"tool": "third-continuation-probe", "version": "1"}


def _fixture():
    d = pathlib.Path(tempfile.mkdtemp(prefix="m3-parent-"))
    container = d / "source.mp4"
    container.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    m = parse_iso_bmff_timing(container)
    record = refine(
        PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"])), (0, 80),
        attempt_id=ATTEMPT, tool_identity=TOOL, time_domain="source_pts", precision="source-pts",
        source_revision_id="rev-probe-1", source_content_digest=m["source_bytes_sha256"],
        stream_index=m["stream_index"], container_path=str(container))
    return d, container, m, record


def m3r1_receipt_path() -> int:
    """M3-R1 on the RECEIPT consumption path."""
    d, container, m, record = _fixture()
    report = run_verification(evidence_dir=str(d / "ev"), subjects=[record],
                              container_path=str(container), attempt_id=ATTEMPT)
    att = report["attestation"]
    recomputed = authority.evidence_digest(authority.RECORD_KIND_ATTESTATION, att)
    print("== M3-R1 receipt path ==")
    print("  honest declared digest == recomputation:", att.get("evidence_digest") == recomputed)
    print("  authority.assert_evidence_digest(honest):",
          authority.assert_evidence_digest(authority.RECORD_KIND_ATTESTATION, att) == att["evidence_digest"])

    def verdict(mutate, rehash=False):
        a = json.loads(json.dumps(att))
        mutate(a)
        if rehash:
            a["evidence_digest"] = authority.evidence_digest(authority.RECORD_KIND_ATTESTATION, a)
        r = dict(report); r["attestation"] = a
        accepted, errors = verify_verifier_report(
            r, subject_ref=record["refinement_id"], source_content_digest=m["source_bytes_sha256"],
            stream_index=m["stream_index"], expected_verifier_attempt_id=ATTEMPT)
        return accepted is not None, errors

    failures = 0
    cases = [
        ("honest (positive control)", lambda a: None, False),
        ("evidence_digest deleted", lambda a: a.pop("evidence_digest", None), False),
        ("evidence_digest=None", lambda a: a.update(evidence_digest=None), False),
        ("evidence_digest=7 (int)", lambda a: a.update(evidence_digest=7), False),
        ("evidence_digest='0'*64", lambda a: a.update(evidence_digest="0" * 64), False),
        ("evidence_digest='abc'", lambda a: a.update(evidence_digest="abc"), False),
        ("method mutated, no rehash", lambda a: a.update(method="other-method"), False),
        ("method mutated + rehash", lambda a: a.update(method="other-method"), True),
        ("configuration_digest mutated", lambda a: a.update(configuration_digest="tampered"), False),
        ("configuration_digest + rehash", lambda a: a.update(configuration_digest="tampered"), True),
        ("tool_and_runtime_identity mutated",
         lambda a: a["tool_and_runtime_identity"].update(platform="tampered"), False),
        ("tool_and_runtime_identity + rehash",
         lambda a: a["tool_and_runtime_identity"].update(platform="tampered"), True),
        ("observed_result mutated", lambda a: a.update(observed_result=[{"refinement_id": "x"}]), False),
        ("end_ticks mutated (also bound by M-R2)",
         lambda a: a["observations"][0].update(end_ticks=999999), False),
    ]
    for label, mutate, rehash in cases:
        accepted, errors = verdict(mutate, rehash)
        axis = [e for e in errors if "DIGEST" in e]
        print(f"  {label:42s} accepted={accepted!s:5s} digest_axis={axis}")
        if label != "honest (positive control)" and accepted:
            failures += 1
    print(f"  -> variants still ACCEPTED at this head (excl. control): {failures}")
    return failures


def m3r2_and_qc_side_m3r1() -> int:
    """M3-R2 plus M3-R1 on the QC consumption path."""
    d, container, m, record = _fixture()
    att = build_verifier_attestation_from_re_derivation(
        subjects=[record], container_path=str(container), attempt_id=ATTEMPT)
    ref = record["refinement_id"]
    identity = authority.evidence_digest(authority.RECORD_KIND_REFINEMENT, record)

    def status(a):
        return QCReport(report_id="q", artifact_id="a", qc_scope="technical",
                        checks=[{"name": "artifact-readable", "result": "PASS",
                                 "evidence_class": "MEASURED"}],
                        supporting_evidence_refs=[ref], verifier_attestation=a,
                        support_records={ref: record},
                        source_content_digest=m["source_bytes_sha256"]).status

    print("== M3-R2 observed_evidence_ref + M3-R1 QC path ==")
    print("  recomputed support identity :", identity)
    print("  honest observed_evidence_ref:", att["observations"][0].get("observed_evidence_ref"))
    print("  honest equal                :", att["observations"][0]["observed_evidence_ref"] == identity)
    print("  honest QC status (control)  :", status(att))
    failures = 0
    ref_cases = [("arbitrary 64-hex 'a'*64", "a" * 64), ("other valid hex 'b'*64", "b" * 64),
                 ("uppercase identity hex", identity.upper()), ("64 NON-hex chars 'z'*64", "z" * 64),
                 ("63 hex chars", "a" * 63), ("65 hex chars", "a" * 65)]
    for label, value in ref_cases:
        a = json.loads(json.dumps(att)); a["observations"][0]["observed_evidence_ref"] = value
        s = status(a)
        print(f"  M3-R2 {label:32s} -> QC status = {s}")
        if s == "PASS":
            failures += 1
    a = json.loads(json.dumps(att)); a["observations"][0].pop("observed_evidence_ref", None)
    print(f"  M3-R2 {'missing ref':32s} -> QC status = {status(a)}")
    for label, value in [("deleted", "__DEL__"), ("'0'*64", "0" * 64), ("None", None), ("7 (int)", 7)]:
        a = json.loads(json.dumps(att))
        if value == "__DEL__":
            a.pop("evidence_digest", None)
        else:
            a["evidence_digest"] = value
        s = status(a)
        print(f"  M3-R1 digest {label:24s} -> QC status = {s}")
        if s == "PASS":
            failures += 1
    print(f"  -> QC-side fail-open observations at this head: {failures}")
    return failures


if __name__ == "__main__":
    r1 = m3r1_receipt_path()
    r2 = m3r2_and_qc_side_m3r1()
    print()
    print("SUMMARY at be2fdf1e: M3-R1 receipt fail-open variants =", r1,
          "| M3-R2/QC-side fail-open observations =", r2)
    sys.exit(0)
