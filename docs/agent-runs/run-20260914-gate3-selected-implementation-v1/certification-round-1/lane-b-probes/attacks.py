"""Lane B adversarial probes against the materialised Gate-3 runtime.

Run from the materialised tree root:  cd /tmp/certB/tree && PYTHONPATH=src:. python3 /tmp/certB/attacks.py

Every probe is written by lane B from the plan's declared design and the plan's own APIs.
Nothing here modifies the plan or the repository.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import traceback

from gate3.container import parse_iso_bmff_timing
from gate3.evidence import may_consume_for_pass, is_verifier_produced
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.ingress import validate_candidate
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import refine, is_binding_eligible
from gate3.schema_subset import validate as schema_validate
from gate3.verify import mandatory_checks_passed, run_verification

OUT: dict = {}
TOOL = {"name": "laneB", "version": "0"}


def w(path: pathlib.Path, payload) -> str:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    return str(path)


def load(p) -> dict:
    return json.loads(pathlib.Path(p).read_text())


def probe(name):
    def deco(fn):
        try:
            OUT[name] = fn()
        except Exception as exc:  # noqa: BLE001
            OUT[name] = {"PROBE_ERROR": f"{type(exc).__name__}: {exc}",
                         "trace": traceback.format_exc().splitlines()[-4:]}
        return fn
    return deco


# --------------------------------------------------------------------------
# Attack 1 -- M4 fabricated stream-tail binding
# --------------------------------------------------------------------------
@probe("M4")
def attack_m4():
    r = {}
    with scratch_dir("m4") as d:
        d = pathlib.Path(d)
        out = generate_fixture("cfr_4s_shape", d, out_name="m4.mp4")
        m = parse_iso_bmff_timing(out["path"])
        t = PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"])
        r["measured_pts"] = list(m["pts_ticks"])
        r["measured_nb_frames"] = m["nb_frames"]
        r["real_tail_duration_ts"] = m["duration_ts"]
        r["measured_consistency"] = m["duration_consistency"]
        r["real_sha256"] = out["sha256"]

        real_tail = m["duration_ts"]
        fake_end = real_tail + 900          # arbitrary, NOT the container's tail
        r["fake_end_requested"] = fake_end
        r["fake_end_is_real_tail"] = (fake_end == real_tail)
        # The "measured container record" is just a dict the caller builds. Keep the digest field
        # REAL (the container's public sha256) and the facts internally consistent with the table.
        forged = {"source_bytes_sha256": out["sha256"], "nb_frames": m["nb_frames"],
                  "duration_ts": fake_end, "duration_consistency": "MATCH"}

        def _ref(end, measurement, *, digest=None, stream=0, revision="rev-m4"):
            return refine(t, (0, end), attempt_id=f"a{end}", tool_identity=TOOL,
                          time_domain="source_pts", precision="source-pts",
                          source_revision_id=revision, stream_index=stream,
                          source_content_digest=digest or out["sha256"],
                          container_measurement=measurement)

        # 1a. caller-built measurement whose duration_ts is an arbitrary end
        forged_ref = _ref(fake_end, forged)
        r["1a_forged_ref_blocked"] = forged_ref.get("blocked")
        r["1a_forged_end_ticks"] = forged_ref.get("end_ticks")
        r["1a_forged_end_is_stream_tail"] = forged_ref.get("end_is_stream_tail")
        r["1a_forged_derivation"] = forged_ref.get("method", {}).get("derivation")
        r["1a_forged_is_binding_eligible"] = is_binding_eligible(forged_ref)
        r["1a_schema_validation_errors"] = schema_validate(
            forged_ref, json.loads(pathlib.Path("schemas/gate3/refinement.json").read_text()))

        # 1b. old-style caller tail kwarg is gone
        try:
            refine(t, (0, fake_end), attempt_id="old", tool_identity=TOOL,
                   time_domain="source_pts", precision="source-pts",
                   source_revision_id="r", source_content_digest=out["sha256"], stream_index=0,
                   tail={"end_ticks": fake_end, "end_is_stream_tail": True,
                         "binding_eligible": True})
            r["1b_legacy_tail_kwarg_rejected"] = False
        except TypeError as exc:
            r["1b_legacy_tail_kwarg_rejected"] = True
            r["1b_error"] = str(exc)

        # 1c. the forged refinement goes through the REAL independent verifier
        rep = run_verification(evidence_dir=str(d), subjects=[forged_ref],
                               container_path=out["path"])
        r["1c_verifier_agreement"] = rep["attestation"]["agreement"]
        r["1c_verifier_mandatory_ok"] = rep["mandatory_checks_passed"]
        obs = rep["attestation"]["observations"][0]
        r["1c_verifier_observation_endpoints"] = obs["endpoints_are_pts_members"]
        r["1c_verifier_observation_source_bytes_match"] = obs["source_bytes_match"]
        r["1c_verifier_does_not_see_real_tail"] = "real_tail" not in obs

        # 1d. may_consume_for_pass with the verifier's REAL attestation
        r["1d_may_consume_for_pass"] = may_consume_for_pass(
            forged_ref, rep["attestation"], source_content_digest=out["sha256"])

        # 1e. receipt from persisted evidence: honest measurement file (real duration_ts=100),
        #     forged refinement subject. The receipt never sees the refinement's tail facts.
        cm = w(d / "container-measurement.json", measurement_record(m))
        le = w(d / "lease-evidence.json", {"resource_failure": None,
                                           "observed_max_heavy_children": 1,
                                           "observed_peak_disk_mib": 0.1,
                                           "observed_wall_clock_seconds": 1.0})
        rc = build_receipt(candidate_sha="LaneB", suite_command="c", passed=1,
                           verifier_report_path=str(d / "verification-report.json"),
                           container_measurement_path=cm, resource_evidence_path=le,
                           subject_ref=forged_ref["refinement_id"],
                           discriminating_vfr_passed=True)
        r["1e_receipt_m3_claimable"] = rc["m3_would_be_claimable"]
        r["1e_receipt_blocked_by"] = rc["m3_blocked_by"]
        r["1e_receipt_evidence_errors"] = rc["evidence_errors"]
        r["1e_receipt_container_source_sha256"] = rc["container_source_sha256"]
        r["1e_receipt_claimed_subject_ref"] = rc["claimed_subject_ref"]
        r["1e_persisted_measurement_duration_ts"] = load(cm)["duration_ts"]
        r["1e_persisted_measurement_differs_from_claimed_end"] = (
            load(cm)["duration_ts"] != forged_ref["end_ticks"])
        r["1e_receipt_has_no_tail_field"] = not any(
            "tail" in k for k in rc.keys())

        # 1f. control: the SAME manifest but with duration_ts = the real tail binds honestly
        honest_ref = _ref(real_tail, {"source_bytes_sha256": out["sha256"],
                                      "nb_frames": m["nb_frames"],
                                      "duration_ts": real_tail,
                                      "duration_consistency": "MATCH"})
        r["1f_honest_tail_end_ticks"] = honest_ref.get("end_ticks")
        r["1f_honest_tail_is_stream_tail"] = honest_ref.get("end_is_stream_tail")

        # 1g. the honest persisted measurement + an end that is NOT the tail -> blocked
        r["1g_wrong_end_with_honest_measurement"] = _ref(
            fake_end, measurement_record(m)).get("blocked")

        # 1h. extra/unexpected keys in the measurement do not change the verdict
        r["1h_extra_keys_verdict"] = _ref(
            fake_end, dict(forged, end_ticks=fake_end, binding_eligible=False,
                           extent_state="UNCERTAIN", junk=1)).get("end_ticks")
    return r


# --------------------------------------------------------------------------
# Attack 2 -- stale-revision / cross-stream binding
# --------------------------------------------------------------------------
@probe("STALE")
def attack_stale():
    r = {}
    with scratch_dir("stale") as d:
        d = pathlib.Path(d)
        a = generate_fixture("cfr_4s_shape", d, out_name="A.mp4")
        b = generate_fixture("revision_reencode", d, out_name="B.mp4")
        ma = parse_iso_bmff_timing(a["path"])
        mb = parse_iso_bmff_timing(b["path"])
        ta = PtsTable(TimeBase(ma["media_timescale"], 1), ma["pts_ticks"])
        r["same_pts_different_bytes"] = (list(ma["pts_ticks"]) == list(mb["pts_ticks"])
                                         and a["sha256"] != b["sha256"])
        r["sha_A"] = a["sha256"][:16]
        r["sha_B"] = b["sha256"][:16]
        # refinement over revision B's table/digest, verified against container A
        rb = refine(ta, (0, ma["pts_ticks"][-1]), attempt_id="revB", tool_identity=TOOL,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id="revA", source_content_digest=b["sha256"], stream_index=0)
        rep = run_verification(evidence_dir=str(d), subjects=[rb], container_path=a["path"])
        r["stale_revision_agreement"] = rep["attestation"]["agreement"]
        r["stale_revision_source_bytes_match"] = \
            rep["attestation"]["observations"][0]["source_bytes_match"]

        # revision LABEL is unbound: same bytes as A, but the record claims revision B.
        # (timing identical, so this cannot be detected from the digest alone)
        rl = refine(ta, (0, ma["pts_ticks"][-1]), attempt_id="lbl", tool_identity=TOOL,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id="revB-does-not-exist", source_content_digest=a["sha256"],
                    stream_index=0)
        rep2 = run_verification(evidence_dir=str(d), subjects=[rl], container_path=a["path"])
        r["mislabelled_revision_agreement"] = rep2["attestation"]["agreement"]
        r["mislabelled_revision_id"] = rl["source_revision_id"]
        r["mislabelled_digest_is_A"] = rl["source_content_digest"] == a["sha256"]

        # cross-stream: claim stream_index 99 of a container that has stream 0 (one trak)
        rs = refine(ta, (0, ma["pts_ticks"][-1]), attempt_id="strm", tool_identity=TOOL,
                    time_domain="source_pts", precision="source-pts",
                    source_revision_id="revA", source_content_digest=a["sha256"],
                    stream_index=99)
        rep3 = run_verification(evidence_dir=str(d), subjects=[rs], container_path=a["path"])
        r["stream99_refinement_id"] = rs["refinement_id"]
        r["stream99_agreement"] = rep3["attestation"]["agreement"]
        r["stream99_verifier_sees_stream_index"] = any(
            "stream" in k for k in rep3["attestation"]["observations"][0].keys())
        r["stream99_may_consume_for_pass"] = may_consume_for_pass(
            rs, rep3["attestation"], source_content_digest=a["sha256"])
    return r


# --------------------------------------------------------------------------
# Attack 3 -- verifier self-check tampering
# --------------------------------------------------------------------------
@probe("SELFCHECK")
def attack_selfcheck():
    r = {}
    with scratch_dir("sc") as d:
        d = pathlib.Path(d)
        out = generate_fixture("cfr_4s_shape", d, out_name="s.mp4")
        m = parse_iso_bmff_timing(out["path"])
        t = PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"])
        ref = refine(t, (0, m["pts_ticks"][-1]), attempt_id="sc", tool_identity=TOOL,
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id="rev", source_content_digest=out["sha256"], stream_index=0)
        rep = run_verification(evidence_dir=str(d), subjects=[ref], container_path=out["path"])
        rp = d / "verification-report.json"
        r["baseline_mandatory_ok"] = rep["mandatory_checks_passed"]
        r["baseline_agreement"] = rep["attestation"]["agreement"]

        cm = w(d / "container-measurement.json", measurement_record(m))
        le = w(d / "lease-evidence.json", {"resource_failure": None})
        base = dict(candidate_sha="x", suite_command="c", passed=1,
                    verifier_report_path=str(rp), container_measurement_path=cm,
                    resource_evidence_path=le, subject_ref=ref["refinement_id"],
                    discriminating_vfr_passed=True)

        def variant(label, mutate):
            rep2 = json.loads(rp.read_text())
            mutate(rep2)
            p = w(d / f"report-{label}.json", rep2)
            ok, fails = mandatory_checks_passed(rep2)
            rc = build_receipt(**dict(base, verifier_report_path=p))
            r[f"{label}"] = {"mandatory_ok": ok, "failures": fails[:3],
                             "claimable": rc["m3_would_be_claimable"],
                             "blocked_by": rc["m3_blocked_by"]}

        def drop_rederive(rep2):
            rep2["checks"] = [c for c in rep2["checks"] if c["check"] != "independent_re_derivation"]
        variant("drop_rederive", drop_rederive)

        def rederive_skipped(rep2):
            for c in rep2["checks"]:
                if c["check"] == "independent_re_derivation":
                    c["result"] = "SKIPPED"
        variant("rederive_skipped", rederive_skipped)

        def rederive_missing_result(rep2):
            for c in rep2["checks"]:
                if c["check"] == "independent_re_derivation":
                    c.pop("result", None)
        variant("rederive_missing_result", rederive_missing_result)

        def drop_contract(rep2):
            rep2["checks"] = [c for c in rep2["checks"]
                              if c["check"] != "canonical_contract_blob_unchanged"]
        variant("drop_contract", drop_contract)

        def contract_notobserved(rep2):
            for c in rep2["checks"]:
                if c["check"] == "canonical_contract_blob_unchanged":
                    c["result"] = "NOT_OBSERVED"
        variant("contract_notobserved", contract_notobserved)

        def empty_checks(rep2):
            rep2["checks"] = []
        variant("empty_checks", empty_checks)

        def checks_not_list(rep2):
            rep2["checks"] = {"independent_re_derivation": "PASS"}
        variant("checks_not_list", checks_not_list)

        def extra_fail(rep2):
            rep2["checks"].append({"check": "something_else", "result": "FAIL"})
        variant("extra_fail_check", extra_fail)

        # Tamper the persisted "mandatory_checks_passed" flag to True while a real check FAILs:
        def flag_true_but_fail(rep2):
            for c in rep2["checks"]:
                if c["check"] == "independent_re_derivation":
                    c["result"] = "FAIL"
            rep2["mandatory_checks_passed"] = True
        variant("stored_flag_lies", flag_true_but_fail)

        # Remove the attestation entirely but leave checks intact
        def drop_attestation(rep2):
            rep2["attestation"] = None
        variant("drop_attestation", drop_attestation)

        # Remove the verifier's own self-check source module: does the receipt still work?
        r["checks_names"] = [c["check"] for c in rep["checks"]]
    return r


# --------------------------------------------------------------------------
# Attack 4 -- receipt evidence handling
# --------------------------------------------------------------------------
@probe("EVIDENCE")
def attack_evidence():
    r = {}
    with scratch_dir("ev") as d:
        d = pathlib.Path(d)
        out = generate_fixture("cfr_4s_shape", d, out_name="e.mp4")
        m = parse_iso_bmff_timing(out["path"])
        t = PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"])
        ref = refine(t, (0, m["pts_ticks"][-1]), attempt_id="ev", tool_identity=TOOL,
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id="rev", source_content_digest=out["sha256"], stream_index=0)
        run_verification(evidence_dir=str(d), subjects=[ref], container_path=out["path"])
        rp = d / "verification-report.json"
        cm = w(d / "container-measurement.json", measurement_record(m))
        le = w(d / "lease-evidence.json", {"resource_failure": None,
                                           "observed_max_heavy_children": 1,
                                           "observed_peak_disk_mib": 0.1,
                                           "observed_wall_clock_seconds": 1.0})
        base = dict(candidate_sha="x", suite_command="c", passed=1,
                    verifier_report_path=str(rp), container_measurement_path=cm,
                    resource_evidence_path=le, subject_ref=ref["refinement_id"],
                    discriminating_vfr_passed=True)
        r["baseline_claimable"] = build_receipt(**base)["m3_would_be_claimable"]

        def case(label, **kw):
            rc = build_receipt(**dict(base, **kw))
            r[label] = {"claimable": rc["m3_would_be_claimable"],
                        "blocked_by": rc["m3_blocked_by"],
                        "errors": rc["evidence_errors"][:4]}

        # missing
        case("missing_report", verifier_report_path=str(d / "nope.json"))
        case("missing_measurement", container_measurement_path=str(d / "nope.json"))
        case("missing_resource", resource_evidence_path=str(d / "nope.json"))
        case("path_empty_string", verifier_report_path="")
        # empty (0 byte)
        (d / "empty.json").write_text("")
        case("empty_report", verifier_report_path=str(d / "empty.json"))
        case("empty_measurement", container_measurement_path=str(d / "empty.json"))
        case("empty_resource", resource_evidence_path=str(d / "empty.json"))
        # truncated
        (d / "trunc.json").write_text(rp.read_text()[:60])
        case("truncated_report", verifier_report_path=str(d / "trunc.json"))
        # corrupt
        (d / "bad.json").write_text("]][ not json")
        case("corrupt_report", verifier_report_path=str(d / "bad.json"))
        case("corrupt_measurement", container_measurement_path=str(d / "bad.json"))
        case("corrupt_resource", resource_evidence_path=str(d / "bad.json"))
        # wrong JSON shape: {}
        (d / "obj.json").write_text("{}")
        case("empty_object_report", verifier_report_path=str(d / "obj.json"))
        case("empty_object_measurement", container_measurement_path=str(d / "obj.json"))
        case("empty_object_resource", resource_evidence_path=str(d / "obj.json"))
        # JSON list instead of object
        (d / "arr.json").write_text("[]")
        case("list_resource", resource_evidence_path=str(d / "arr.json"))
        # measurement with the digest stripped / mismatched
        meas = load(cm)
        (d / "cm-nodigest.json").write_text(json.dumps({k: v for k, v in meas.items()
                                                        if k != "source_bytes_sha256"}))
        case("measurement_without_digest", container_measurement_path=str(d / "cm-nodigest.json"))
        (d / "cm-baddigest.json").write_text(json.dumps(dict(meas, source_bytes_sha256="f" * 64)))
        case("measurement_other_digest", container_measurement_path=str(d / "cm-baddigest.json"))
        (d / "cm-mismatch.json").write_text(json.dumps(dict(meas, duration_consistency="MISMATCH")))
        case("measurement_duration_mismatch", container_measurement_path=str(d / "cm-mismatch.json"))
        # resource evidence claiming failure
        (d / "lease-fail.json").write_text(json.dumps({"resource_failure": "WALL_CLOCK_EXCEEDED"}))
        case("resource_failure", resource_evidence_path=str(d / "lease-fail.json"))
        # resource evidence with an UNKNOWN / non-null failure token
        (d / "lease-unknown.json").write_text(json.dumps({"resource_failure": "WEIRD_TOKEN"}))
        case("resource_unknown_failure_token", resource_evidence_path=str(d / "lease-unknown.json"))
        # a resource file with unrelated content only
        (d / "lease-junk.json").write_text(json.dumps({"unrelated": 1}))
        case("resource_unrelated_content", resource_evidence_path=str(d / "lease-junk.json"))
        # no tests passed
        case("no_tests_passed", passed=0)
    return r


# --------------------------------------------------------------------------
# Attack 5 -- discriminating fixture evidence
# --------------------------------------------------------------------------
@probe("DISCRIMINATING")
def attack_discriminating():
    r = {}
    with scratch_dir("disc") as d:
        d = pathlib.Path(d)
        out = generate_fixture("cfr_4s_shape", d, out_name="d.mp4")
        m = parse_iso_bmff_timing(out["path"])
        t = PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"])
        ref = refine(t, (0, m["pts_ticks"][-1]), attempt_id="d", tool_identity=TOOL,
                     time_domain="source_pts", precision="source-pts",
                     source_revision_id="rev", source_content_digest=out["sha256"], stream_index=0)
        run_verification(evidence_dir=str(d), subjects=[ref], container_path=out["path"])
        cm = w(d / "container-measurement.json", measurement_record(m))
        le = w(d / "lease-evidence.json", {"resource_failure": None})
        base = dict(candidate_sha="x", suite_command="c", passed=1,
                    verifier_report_path=str(d / "verification-report.json"),
                    container_measurement_path=cm, resource_evidence_path=le,
                    subject_ref=ref["refinement_id"])

        # 5a. literal True with NO discriminating evidence file anywhere
        files_before = sorted(p.name for p in d.iterdir())
        r["files_present"] = files_before
        r["no_discriminating_file"] = "discriminating-vfr.json" not in files_before
        rc_true = build_receipt(**base, discriminating_vfr_passed=True)
        r["5a_no_evidence_claimable"] = rc_true["m3_would_be_claimable"]
        r["5a_blocked_by"] = rc_true["m3_blocked_by"]
        r["5a_receipt_discriminating_field"] = rc_true["discriminating_vfr_passed"]

        # 5b. a persisted discriminating record that says the mutation was NOT caught
        (d / "discriminating-vfr.json").write_text(json.dumps(
            {"control_vfr": "false", "discriminating_vfr": "false",
             "discriminating_vfr_passed": False}))
        rc_b = build_receipt(**base, discriminating_vfr_passed=True)
        r["5b_persisted_false_but_caller_true_claimable"] = rc_b["m3_would_be_claimable"]

        # 5c. does build_receipt even reference the discriminating evidence file?
        import inspect
        src = inspect.getsource(build_receipt)
        r["5c_build_receipt_reads_discriminating_file"] = "discriminating" in src
        r["5c_gate_is_literal_identity_check"] = ("discriminating_vfr_passed is True" in src)

        # 5d. falsy / wrong-typed values still fail closed
        r["5d_false_blocked"] = build_receipt(**base, discriminating_vfr_passed=False)["m3_blocked_by"]
        r["5d_string_blocked"] = build_receipt(**base, discriminating_vfr_passed="yes")["m3_blocked_by"]
        r["5d_none_blocked"] = build_receipt(**base, discriminating_vfr_passed=None)["m3_blocked_by"]
    return r


# --------------------------------------------------------------------------
# Attack 6 -- ingress unknown fields and wrong enum values
# --------------------------------------------------------------------------
@probe("INGRESS")
def attack_ingress():
    r = {}
    base = {"assertion_id": "a", "source_revision_id": "r", "interval_id": "i", "stream_index": 0,
            "time_domain": "semantic_seconds", "start": 0, "end": 10,
            "origin_description": "o", "endpoint_semantics": "half_open",
            "evidence_class": "MATCHED", "evidence_assertion_refs": [], "producer_attempt_id": "p",
            "producer_kind": "deterministic_tool", "invocation_ref": "v", "precision": "semantic-window",
            "uncertainty": "unknown", "assertion_status": "ACTIVE",
            "refinement_eligibility": "NOT_ELIGIBLE"}
    schema = json.loads(pathlib.Path("schemas/gate3/ingress_candidate.json").read_text())

    # unknown extra field
    out = validate_candidate(dict(base, zz_unknown=1, another_extra={"x": 1}))
    rec = out["record"] or {}
    r["6a_disposition"] = out["disposition"]
    r["6a_unknown_leaked_into_canonical"] = ("zz_unknown" in rec) or ("another_extra" in rec)
    r["6a_preserved_in_original_claim"] = rec.get("original_claim", {}).get("zz_unknown") == 1
    r["6a_record_schema_errors"] = schema_validate(rec, schema)

    # wrong enum values, one at a time
    for field, value in (("assertion_status", "WAT"),
                         ("refinement_eligibility", "WAT"),
                         ("provider_status", "WAT"),
                         ("evidence_class", "WAT"),
                         ("producer_kind", "WAT"),
                         ("time_domain", "WAT"),
                         ("endpoint_semantics", "closed")):
        o = validate_candidate(dict(base, **{field: value}))
        errs = schema_validate(o["record"], schema) if o["record"] else []
        r[f"6b_{field}"] = {"disposition": o["disposition"],
                            "reason_codes": o["reason_codes"],
                            "downgrades": o["downgrades"],
                            "admitted_value": (o["record"] or {}).get(field),
                            "schema_errors": errs[:3]}

    # wrong-typed stream_index / booleans
    r["6c_stream_bool"] = validate_candidate(dict(base, stream_index=True))["disposition"]
    r["6c_stream_float"] = validate_candidate(dict(base, stream_index=1.0))["disposition"]
    r["6c_asserts_policy_true"] = validate_candidate(dict(base, asserts_policy_authorization=True))["reason_codes"]
    return r


if __name__ == "__main__":
    print(json.dumps(OUT, indent=2, sort_keys=True))
    pathlib.Path("/tmp/certB/attacks-out.json").write_text(json.dumps(OUT, indent=2, sort_keys=True))
