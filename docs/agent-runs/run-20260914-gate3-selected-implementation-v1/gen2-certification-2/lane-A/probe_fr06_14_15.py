#!/usr/bin/env python3
"""Certifier A (probe) — FR-06 verifier attestation, FR-14 technical-QC coverage, FR-15 full chain.

Authority basis: contract Sec.4 FR-06/FR-14/FR-15, contract Sec.2 (measurement-first/render-second,
separate independent verifier, technical and editorial QC remain distinct, no production eligibility
from synthetic), Appendix A.9/A.10.

Run (from the repository root):  PYTHONPATH=src python3 <this file>
"""
import copy, json, os, pathlib, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / "src"))

from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.evidence import is_verifier_produced, may_consume_for_pass, subject_identity
from gate3.fixturegen import generate_fixture
from gate3.mapping import HOP_TIMELINE_TO_RENDERED, MappingArtifact, validate_hop
from gate3.placement import TimelinePlacement
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.refinement import refine, is_binding_eligible
from gate3.receipt import build_receipt
from gate3.render_adapter import SyntheticRenderAdapter, render_synthetic, verify_rendered_output
from gate3.timeline import TimelineDomain
from gate3.verify import (
    CONTRACT_BLOB, VERIFIER_ID, build_verifier_attestation_from_re_derivation,
    canonical_contract_blob_digest, mandatory_checks_passed, observation_identity_errors,
    run_verification,
)

TOOL = {"name": "certA-probe", "version": "1"}
ATT = "certA-attempt"
RESULTS = []


def check(tag, ok, detail=""):
    RESULTS.append((tag, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {tag}  {detail}")


def note(tag, detail):
    print(f"NOTE  {tag}  {detail}")


def build_subject(d, out_name="src.mp4", span=(0, 50)):
    fx = generate_fixture("cfr_4s_shape", d, out_name=out_name)
    m = parse_iso_bmff_timing(fx["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
    rec = refine(table, span, attempt_id=ATT, tool_identity=TOOL, time_domain="source_pts",
                 precision="source-pts", source_revision_id="rev", source_content_digest=fx["sha256"],
                 stream_index=0, container_path=fx["path"])
    return fx, m, rec


def main():
    # ================================================================= FR-06
    with tempfile.TemporaryDirectory(prefix="certA-fr06-") as d:
        fx, m, ref = build_subject(d)
        rep = run_verification(evidence_dir=d, subjects=[ref], container_path=fx["path"], attempt_id=ATT)
        ok, fails = mandatory_checks_passed(rep)
        att = rep["attestation"]
        check("FR-06.honest_verification_passes_mandatory_checks",
              ok is True and fails == [] and rep["verification_verdict"] == "PASS",
              f"checks={[c['result'] for c in rep['checks']]}")
        check("FR-06.independence_computed_agree",
              att["agreement"] == "AGREE" and att["independent_of_producer"] is True,
              f"verifier={att['verifier_entry_point_id']} producers={att['producing_entry_point_ids']}")
        check("FR-06.runtime_identity_present", isinstance(att.get("tool_and_runtime_identity"), dict)
              and att["tool_and_runtime_identity"], f"{att['tool_and_runtime_identity']}")
        check("FR-06.attestation_carries_complete_A10_required_set",
              all(f in att for f in (
                  "attestation_id", "verifier_attempt_id", "verifier_entry_point_id",
                  "producing_entry_point_ids", "named_inputs", "named_input_digest", "method",
                  "configuration_digest", "observations", "observed_result", "subject_assertion_refs",
                  "agreement", "independent_of_producer", "tool_and_runtime_identity", "residual",
                  "NOT_OBSERVED")), f"keys={sorted(att)}")
        check("FR-06.contract_blob_self_check_matches",
              canonical_contract_blob_digest() == CONTRACT_BLOB,
              f"blob={canonical_contract_blob_digest()}")

        # same-path producer/verifier
        fx2, m2, ref_same = build_subject(d, out_name="same.mp4")
        ref_same["method"]["tool"] = {"name": VERIFIER_ID, "version": "0"}
        rep_same = run_verification(evidence_dir=d, subjects=[ref_same], container_path=fx2["path"],
                                    attempt_id=ATT)
        att_same = rep_same["attestation"]
        check("FR-06.same_path_producer_verifier_fails_closed",
              att_same["agreement"] == "DISAGREE" and att_same["independent_of_producer"] is False
              and mandatory_checks_passed(rep_same)[0] is False,
              f"agreement={att_same['agreement']}")

        # attestation that names the verifier among its own producers
        bad = copy.deepcopy(att)
        bad["producing_entry_point_ids"] = list(bad["producing_entry_point_ids"]) + [VERIFIER_ID]
        bad_rep = dict(rep, attestation=bad)
        check("FR-06.verifier_named_as_its_own_producer_fails",
              mandatory_checks_passed(bad_rep)[0] is False and is_verifier_produced(bad) is False,
              "")

        # contradictory verifier identity between report and attestation
        contradictory = copy.deepcopy(att)
        contradictory["verifier_entry_point_id"] = "some.other.verifier"
        check("FR-06.contradictory_verifier_identity_fails",
              mandatory_checks_passed(dict(rep, attestation=contradictory))[0] is False, "")

        # missing runtime identity
        no_runtime = copy.deepcopy(att)
        no_runtime.pop("tool_and_runtime_identity", None)
        check("FR-06.missing_runtime_identity_fails",
              mandatory_checks_passed(dict(rep, attestation=no_runtime))[0] is False, "")

        # forged named_input_digest: the consumption predicate re-hashes the named input bytes.
        forged_digest = copy.deepcopy(att)
        forged_digest["named_input_digest"] = "f" * 64
        from gate3.receipt import verify_verifier_report as _vvr
        fd_att, fd_errors = _vvr(dict(rep, attestation=forged_digest), subject_ref=ref["refinement_id"],
                                 source_content_digest=fx["sha256"], stream_index=0,
                                 expected_verifier_attempt_id=ATT)
        check("FR-06.forged_named_input_digest_fails_closed",
              is_verifier_produced(forged_digest) is False and fd_att is None
              and "ATTESTATION_INVALID" in fd_errors,
              f"is_verifier_produced=False errors={fd_errors}")
        note("FR-06.self_check_helper_scope",
             "mandatory_checks_passed() does not itself re-hash named inputs; the digest attack is "
             "blocked by is_verifier_produced()/verify_verifier_report(), the seams that consume a "
             "PERSISTED report. run_verification() (the only producer) computes the digest itself.")

        # absent named input
        absent_input = copy.deepcopy(att)
        absent_input["named_inputs"] = [str(pathlib.Path(d) / "absent.mp4")]
        check("FR-06.absent_named_input_fails",
              is_verifier_produced(absent_input) is False, "")

        # observation whose own typed fields record a stream-identity failure
        tampered_obs = copy.deepcopy(att)
        tampered_obs["observations"][0]["measured_stream_index"] = 3
        check("FR-06.observation_identity_failure_detected",
              observation_identity_errors(tampered_obs) != []
              and mandatory_checks_passed(dict(rep, attestation=tampered_obs))[0] is False,
              f"{observation_identity_errors(tampered_obs)[:2]}")

        # contradictory summary boolean
        liar_obs = copy.deepcopy(att)
        liar_obs["observations"][0]["source_bytes_match"] = True
        liar_obs["observations"][0]["declared_source_digest"] = "a" * 64
        check("FR-06.summary_boolean_contradicting_its_own_fields_detected",
              mandatory_checks_passed(dict(rep, attestation=liar_obs))[0] is False, "")

        # wrong subject coverage (FR-06 acceptance: "wrong subject/digest/stream ... fail closed")
        from gate3.evidence import attestation_covers
        from gate3.receipt import verify_verifier_report
        wrong_subject = copy.deepcopy(att)
        wrong_subject["subject_assertion_refs"] = ["some-other-subject"]
        att_ok, subj_errors = verify_verifier_report(
            dict(rep, attestation=wrong_subject), subject_ref=ref["refinement_id"],
            source_content_digest=fx["sha256"], stream_index=0, expected_verifier_attempt_id=ATT)
        check("FR-06.wrong_subject_fails_closed",
              att_ok is None and "SUBJECT_NOT_COVERED" in subj_errors
              and attestation_covers(wrong_subject, ref, fx["sha256"]) is False,
              f"errors={subj_errors}")

        # wrong stream: the attestation is valid but no longer covers this subject's stream
        wrong_stream_att = copy.deepcopy(att)
        wrong_stream_att["observations"][0]["measured_stream_index"] = 2
        att_ok2, stream_errors = verify_verifier_report(
            dict(rep, attestation=wrong_stream_att), subject_ref=ref["refinement_id"],
            source_content_digest=fx["sha256"], stream_index=0, expected_verifier_attempt_id=ATT)
        check("FR-06.wrong_stream_fails_closed",
              att_ok2 is None and any("STREAM_IDENTITY" in e for e in stream_errors),
              f"errors={stream_errors[:3]}")

        # contract self-check from a non-repository cwd must fail closed
        cwd = os.getcwd()
        try:
            os.chdir(tempfile.mkdtemp(prefix="certA-fr06-cwd-"))
            rep_elsewhere = run_verification(evidence_dir=d, subjects=[ref], container_path=fx["path"],
                                             attempt_id=ATT)
        finally:
            os.chdir(cwd)
        contract_check = [c["result"] for c in rep_elsewhere["checks"]
                          if c["check"] == "canonical_contract_blob_unchanged"]
        check("FR-06.contract_self_check_fails_closed_outside_repo",
              contract_check == ["FAIL"], f"result={contract_check}")

    # ================================================================= FR-14
    with tempfile.TemporaryDirectory(prefix="certA-fr14-") as d:
        fx, m, ref = build_subject(d)
        rep = run_verification(evidence_dir=d, subjects=[ref], container_path=fx["path"], attempt_id=ATT)
        att = rep["attestation"]
        rid = ref["refinement_id"]
        good = QCReport("q1", artifact_id="rendered-1", qc_scope="technical",
                        checks=[{"check": "rendered_output_attribution", "result": "PASS",
                                 "evidence_class": "MEASURED"}],
                        supporting_evidence_refs=[rid], verifier_attestation=att,
                        support_records={rid: ref}, source_content_digest=fx["sha256"])
        check("FR-14.fully_verified_support_passes", good.status == "PASS", f"status={good.status}")
        check("FR-14.technical_pass_record_requires_attestation_ref",
              good.to_record()["edit_qc_status"] == "PASS"
              and good.to_record().get("verifier_attestation_ref") == att["attestation_id"], "")

        stripped = copy.deepcopy(ref)
        for entry in stripped["validation_results"]:
            if isinstance(entry, dict) and entry.get("check") == "C2_named_byte_binding":
                entry.pop("byte_authority", None)
        mixed = QCReport("q2", artifact_id="rendered-1", qc_scope="technical",
                         checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                         supporting_evidence_refs=[rid, rid + "_unverified"],
                         verifier_attestation=att,
                         support_records={rid: ref, rid + "_unverified": stripped},
                         source_content_digest=fx["sha256"])
        check("FR-14.one_verified_plus_one_unverified_cannot_pass",
              mixed.status == "BLOCKED", f"status={mixed.status}")

        only_unverified = QCReport("q3", artifact_id="rendered-1", qc_scope="technical",
                                   checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                                   supporting_evidence_refs=[rid], verifier_attestation=att,
                                   support_records={rid: stripped},
                                   source_content_digest=fx["sha256"])
        check("FR-14.unverified_byte_authority_support_cannot_pass",
              only_unverified.status == "BLOCKED", f"status={only_unverified.status}")

        cross_bytes = QCReport("q4", artifact_id="rendered-1", qc_scope="technical",
                               checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                               supporting_evidence_refs=[rid], verifier_attestation=att,
                               support_records={rid: ref}, source_content_digest="9" * 64)
        check("FR-14.contradicting_source_digest_cannot_pass",
              cross_bytes.status == "BLOCKED", f"status={cross_bytes.status}")

        no_refs = QCReport("q5", artifact_id="rendered-1", qc_scope="technical",
                           checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                           verifier_attestation=att, support_records={rid: ref},
                           source_content_digest=fx["sha256"])
        check("FR-14.no_supporting_refs_cannot_pass", no_refs.status == "BLOCKED", "")

        editorial = QCReport("q6", artifact_id="rendered-1", qc_scope="editorial",
                             checks=[{"check": "c", "result": "PASS",
                                      "evidence_class": "EDITORIAL_INFERENCE"}],
                             supporting_evidence_refs=[rid], verifier_attestation=att,
                             support_records={rid: ref}, source_content_digest=fx["sha256"])
        check("FR-14.synthetic_editorial_authority_remains_blocked",
              editorial.status == "BLOCKED", "editorial scope never auto-passes")
        no_att = QCReport("q7", artifact_id="rendered-1", qc_scope="technical",
                          checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                          supporting_evidence_refs=[rid], support_records={rid: ref},
                          source_content_digest=fx["sha256"])
        check("FR-14.technical_pass_without_verifier_attestation_blocked",
              no_att.status == "BLOCKED", "")
        disagreement = copy.deepcopy(att)
        disagreement["agreement"] = "DISAGREE"
        dis = QCReport("q8", artifact_id="rendered-1", qc_scope="technical",
                       checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                       supporting_evidence_refs=[rid], verifier_attestation=disagreement,
                       support_records={rid: ref}, source_content_digest=fx["sha256"])
        check("FR-14.disagreeing_attestation_cannot_support_pass",
              dis.status == "BLOCKED", "")
        try:
            QCReport("q9", artifact_id="a", qc_scope="technical",
                     checks=[{"check": "c", "result": "PASS",
                              "evidence_class": "EDITORIAL_INFERENCE"}])
            nonmeasured_ok = True
        except ValueError:
            nonmeasured_ok = False
        check("FR-14.technical_check_cannot_claim_nonmeasured_class",
              nonmeasured_ok is False, "")

        # may_consume_for_pass predicate-level checks
        check("FR-14.matched_support_not_forced_through_measured_predicate",
              may_consume_for_pass(
                  {"evidence_class": "MATCHED", "method_kind": "deterministic",
                   "replay_availability": "replayable", "source_content_digest": fx["sha256"],
                   "refinement_id": rid, "stream_index": 0},
                  att, source_content_digest=fx["sha256"]) is True,
              "MATCHED support is digest+coverage bound, not MEASURED-shape bound")

    # ================================================================= FR-15
    with tempfile.TemporaryDirectory(prefix="certA-fr15-") as d:
        fx, m, ref = build_subject(d)
        rid = ref["refinement_id"]
        dec = EditorialDecision("dec", "SYNTHETIC_HUMAN", "fixture:editor", rid, 1, "ACCEPT",
                                "structural", ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
        placement = TimelinePlacement("p1", "PLAN", 1, source_interval_ref="iv1",
                                      editorial_decision_ref="dec", track="V1", order_index=1,
                                      timeline_start_ticks=0, timeline_end_ticks=50,
                                      mapping_artifact_ref="map1",
                                      timeline_domain=TimelineDomain("tlA", TimeBase(1, 1000)))
        plan = EditPlanRevision("PLAN", 1, placements=[placement],
                                pinned_refinements={rid: ref}, pinned_decisions={rid: dec},
                                source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
        precord = plan.to_record()
        adapter = SyntheticRenderAdapter()
        out = adapter.render(precord, out_path=str(pathlib.Path(d) / "rendered.bin"),
                             placement_records=[placement])
        check("FR-15.synthetic_render_chain_executes",
              out["scope"] == "SYNTHETIC_FIXTURE" and pathlib.Path(out["path"]).is_file()
              and verify_rendered_output(out["artifact"]) is True,
              f"digest={out['digest'][:16]} segments={out['segments']}")
        check("FR-15.render_mapping_is_computed_not_declared",
              validate_hop(out["mapping"]) in ("exact", "quantized")
              and out["mapping"].to_record()["exactness"] == validate_hop(out["mapping"]),
              f"exactness={validate_hop(out['mapping'])}")
        back = adapter.resolve_output_frame(out, 10)
        check("FR-15.reverse_resolution_reaches_source_interval",
              back["coordinate_domain"] == "rendered_output" and back["timeline_interval"] == (0, 50)
              and back["placement_id"] == "p1",
              f"back={back}")
        check("FR-15.rendered_artifact_never_production_eligible",
              out["artifact"]["production_eligible"] is False, "")

        # render refuses a production-scoped plan
        try:
            adapter.render({**precord, "plan_scope": "REAL"},
                           out_path=str(pathlib.Path(d) / "bad.bin"), placement_records=[placement])
            prod_refused = False
        except ValueError as exc:
            prod_refused = "production" in str(exc)
        check("FR-15.production_scoped_plan_refused_by_synthetic_adapter", prod_refused, "")

        # render refuses non-fixture source bytes
        bogus = pathlib.Path(d) / "bogus.bin"
        bogus.write_bytes(b"not-a-container")
        try:
            render_synthetic(source_path=str(bogus), out_path=str(pathlib.Path(d) / "x.bin"),
                             placement={"start": 0, "end": 50}, mapping_artifact_ref="m",
                             producer_attempt_id="a")
            nonfixture_refused = False
        except ValueError:
            nonfixture_refused = True
        check("FR-15.non_fixture_source_bytes_refused", nonfixture_refused, "")

        # tampered rendered bytes fail re-measurement
        art = dict(out["artifact"])
        pathlib.Path(art["path"]).write_bytes(b"tampered")
        try:
            verify_rendered_output(art)
            tamper_refused = False
        except ValueError:
            tamper_refused = True
        check("FR-15.tampered_rendered_bytes_fail_closed", tamper_refused, "")

        # A.6 id resolution: unknown id and partial record both refuse
        for label, kwargs in (("unknown_id", {"placement_records": []}),
                              ("partial_record", {"placement_records": [
                                  {"placement_id": "p1", "timeline_start_ticks": 0,
                                   "timeline_end_ticks": 50}]})):
            try:
                adapter.render({**precord, "placements": ["p1"]},
                               out_path=str(pathlib.Path(d) / f"{label}.bin"), **kwargs)
                refused = False
            except ValueError:
                refused = True
            check(f"FR-15.a6_id_resolution_refuses_{label}", refused, "")

        # contradicting mapping is refused on reverse resolution
        bad_out = copy.deepcopy(out)
        bad_map = copy.deepcopy(out["mapping"].to_record())
        bad_map["params"] = {"segments": [{"rendered": [0, 100], "timeline": [5, 55]}]}
        bad_out["mapping"] = bad_map
        try:
            adapter.resolve_output_frame(bad_out, 50)
            contradiction_refused = False
        except ValueError:
            contradiction_refused = True
        check("FR-15.contradicting_mapping_refused_on_reverse_resolution",
              contradiction_refused, "")

        # verifier -> technical QC -> receipt over the same chain
        rep = run_verification(evidence_dir=d, subjects=[ref], container_path=fx["path"], attempt_id=ATT)
        qc = QCReport("q", artifact_id=out["artifact_id"], qc_scope="technical",
                      checks=[{"check": "rendered_output_attribution", "result": "PASS",
                               "evidence_class": "MEASURED"}],
                      supporting_evidence_refs=[rid], verifier_attestation=rep["attestation"],
                      support_records={rid: ref}, source_content_digest=fx["sha256"])
        check("FR-15.chain_reaches_technical_qc_pass", qc.status == "PASS", f"status={qc.status}")
        check("FR-15.chain_remains_synthetic_end_to_end",
              out["artifact"]["scope"] == "SYNTHETIC_FIXTURE"
              and plan.real_authority_eligible is False and plan.export_eligible is False
              and dec.real_authority_eligible is False, "")

    failed = [t for t, ok, _ in RESULTS if not ok]
    print(f"\nTOTAL {len(RESULTS)} probes, {len(RESULTS) - len(failed)} PASS, {len(failed)} FAIL")
    if failed:
        print("FAILED: " + "; ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
