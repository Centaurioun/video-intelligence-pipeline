"""Certifier C / gen2-certification-2 / lane C -- PROBE C3.

Item 3: the complete synthetic chain
  source -> refinement -> decision -> plan -> placement -> render -> mapping ->
  reverse mapping -> verifier -> technical QC -> receipt
executed end to end, with the explicit checks that the chain
  (a) never obtains production/export authority, and
  (b) has its synthetic scope checked (not merely self-declared).

Run:  PYTHONPATH=src python3 <this file>     (from the repository root)
"""
from __future__ import annotations
import json, pathlib, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))

from gate3.attestation import build_fixture_attestation
from gate3.container import parse_iso_bmff_timing
from gate3.discriminating import REPORT_NAME, build_discriminating_report
from gate3.editorial import EditorialDecision
from gate3.evidence import may_consume_for_binding, may_consume_for_pass
from gate3.fixturegen import generate_fixture
from gate3.mapping import HOP_TIMELINE_TO_RENDERED, validate_hop
from gate3.placement import TimelinePlacement
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import is_binding_eligible, refine
from gate3.render_adapter import SyntheticRenderAdapter
from gate3.runmanifest import build_run_manifest, persist_run_manifest
from gate3.schema_subset import validate as schema_validate
from gate3.timeline import TimelineDomain
from gate3.verify import run_verification

CERT_SHA = "a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932"
ATTEMPT = "c3-attempt"
TOOL = {"name": "certC", "version": "1"}
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  :: {detail}" if detail else ""))
    return bool(ok)


def refuses(fn):
    try:
        fn()
        return False
    except (ValueError, TypeError):
        return True


def main():
    with tempfile.TemporaryDirectory(prefix="certC-c3-") as td:
        d = pathlib.Path(td)
        ev = d / "evidence"
        ev.mkdir(parents=True, exist_ok=True)

        # ---- 1. synthetic source bytes (in-repo fixture, no real media) ----
        control = generate_fixture("cfr_4s_shape", d, out_name="c3.mp4")
        fixture = generate_fixture("vfr_nonuniform", d, out_name="c3-vfr.mp4")
        measured = parse_iso_bmff_timing(control["path"])
        check("source is a synthetic in-repo ISO-BMFF fixture",
              pathlib.Path(control["path"]).read_bytes()[4:8] == b"ftyp" and
              "cfr_4s_shape" == control["fixture"])

        # ---- 2. source -> refinement ----
        table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
        refinement = refine(table, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL,
                            time_domain="source_pts", precision="source-pts",
                            source_revision_id="c3-rev", source_content_digest=control["sha256"],
                            stream_index=0, container_path=control["path"])
        check("refinement is authoritatively binding-eligible", is_binding_eligible(refinement))
        check("refinement validates against refinement.json",
              not schema_validate(refinement, json.loads(
                  (ROOT / "schemas/gate3/refinement.json").read_text())))

        # ---- 3. refinement -> editorial decision ----
        decision = EditorialDecision("c3_dec", "SYNTHETIC_HUMAN", "fixture:editor",
                                     refinement["refinement_id"], 1, "ACCEPT",
                                     "certC synthetic chain", ["keep"],
                                     fixture_scope="SYNTHETIC_FIXTURE")
        check("synthetic decision carries NO real editorial authority",
              decision.real_authority_eligible is False and decision.fixture_scope == "SYNTHETIC_FIXTURE")
        check("a model/tool principal cannot decide", refuses(
            lambda: EditorialDecision("x", "model", "m1", refinement["refinement_id"], 1,
                                      "ACCEPT", "r", [])))

        # ---- 4. decision -> plan -> placement ----
        placement = TimelinePlacement(
            "c3_p1", "C3_PLAN", 1, source_interval_ref=refinement["refinement_id"],
            editorial_decision_ref="c3_dec", track="V1", order_index=1,
            timeline_start_ticks=0, timeline_end_ticks=50, mapping_artifact_ref="map_pending",
            timeline_domain=TimelineDomain("tlA", TimeBase(1, 1000)))
        plan = EditPlanRevision("C3_PLAN", 1, placements=[placement.to_record()],
                                pinned_refinements={refinement["refinement_id"]: dict(refinement)},
                                pinned_decisions={refinement["refinement_id"]: decision},
                                source_revision_ids=["c3-rev"], plan_scope="SYNTHETIC_FIXTURE")
        plan_rec = plan.to_record()
        check("plan record placements == A.6 id strings", plan_rec["placements"] == ["c3_p1"])
        check("plan record validates against edit_plan_revision.json",
              not schema_validate(plan_rec, json.loads(
                  (ROOT / "schemas/gate3/edit_plan_revision.json").read_text())))
        check("synthetic plan is NOT real-authority eligible and NOT export eligible",
              plan.real_authority_eligible is False and plan.export_eligible is False)
        check("REAL-scoped plan cannot pin a SYNTHETIC_HUMAN fixture decision", refuses(
            lambda: EditPlanRevision("RP", 1, placements=[placement.to_record()],
                                     pinned_refinements={refinement["refinement_id"]: dict(refinement)},
                                     pinned_decisions={refinement["refinement_id"]: decision},
                                     source_revision_ids=["c3-rev"], plan_scope="REAL")))
        # export authority cannot be forged by naming a non-resolving policy ref
        check("a REAL plan with a non-resolving policy_decision_ref is not export eligible",
              _real_plan_export_probe(refinement, decision, placement) is False)

        # ---- 5. render + mapping ----
        adapter = SyntheticRenderAdapter()
        out = adapter.render(plan_rec, placement_records=[placement.to_record()],
                             out_path=str(d / "rendered.bin"))
        artifact = out["artifact"]
        mapping = out["mapping"]
        check("render produced an attributable artifact (own bytes re-measured)",
              adapter.verify_rendered_output(artifact) is True)
        check("render artifact is synthetic and never production eligible",
              artifact["production_eligible"] is False and
              artifact["scope"] == "SYNTHETIC_FIXTURE" and
              artifact["production_renderer_selected"] is False and
              artifact["render_kind"] == "SYNTHETIC_TEST_HARNESS")
        check("mapping hop is timeline_to_rendered with recomputed T10 status",
              mapping.hop == HOP_TIMELINE_TO_RENDERED and
              validate_hop(mapping) in ("exact", "quantized"),
              f"hop={mapping.hop} status={validate_hop(mapping)}")
        check("mapping parents reach the plan's placement id (R-02.g.3 traceability)",
              "c3_p1" in mapping.parents, str(mapping.parents))
        check("mapping artifact record validates against mapping_artifact.json",
              not schema_validate(mapping.to_record(), json.loads(
                  (ROOT / "schemas/gate3/mapping_artifact.json").read_text())))

        # ---- 6. reverse mapping ----
        back = adapter.resolve_output_frame(out, 10)
        check("reverse resolution returns the source interval",
              back["coordinate_domain"] == "rendered_output" and tuple(back["source_interval"]) == (0, 50)
              and back["placement_id"] == "c3_p1", json.dumps(back, default=str))
        lying = dict(out)
        lying["mapping"] = _lying_mapping(mapping)
        check("a mapping that contradicts the rendered segments is refused",
              refuses(lambda: adapter.resolve_output_frame(lying, 10)))

        # ---- 7. independent verifier ----
        report = run_verification(evidence_dir=str(ev), subjects=[refinement],
                                  container_path=control["path"], attempt_id=ATTEMPT)
        att = report["attestation"]
        check("verifier reaches AGREE and is independent of the producer",
              att["agreement"] == "AGREE" and att["independent_of_producer"] is True)
        check("verifier attestation validates against verifier_attestation.json",
              not schema_validate(att, json.loads(
                  (ROOT / "schemas/gate3/verifier_attestation.json").read_text())))
        check("verifier re-derived the source bytes from the named input",
              att["observations"][0]["source_bytes_match"] is True and
              att["named_input_digest"] == control["sha256"])
        same_path = run_verification(evidence_dir=str(d / "evidence-samepath"), subjects=[
            dict(refinement, method={**refinement["method"],
                                     "tool": {"name": att["verifier_entry_point_id"], "version": "1"}})],
            container_path=control["path"], attempt_id=ATTEMPT)
        check("same-path producer/verifier identity fails closed",
              same_path["attestation"]["independent_of_producer"] is False and
              same_path["attestation"]["agreement"] == "DISAGREE")

        # ---- 8. technical QC ----
        qc = QCReport("c3_qc", artifact_id=artifact["artifact_id"], qc_scope="technical",
                      checks=[{"check": "rendered_output_attribution", "result": "PASS",
                               "evidence_class": "MEASURED"}],
                      supporting_evidence_refs=[refinement["refinement_id"]],
                      verifier_attestation=att,
                      support_records={refinement["refinement_id"]: dict(refinement)},
                      source_content_digest=control["sha256"])
        check("technical QC PASSes over the attested subject", qc.status == "PASS", qc.status)
        check("technical QC record validates against qc_report.json",
              not schema_validate(qc.to_record(), json.loads(
                  (ROOT / "schemas/gate3/qc_report.json").read_text())))
        check("OBSERVATION: QC status is driven by the consumed support set, not by `artifact_id` "
              "(no authority clause binds artifact_id to subject_assertion_refs)",
              QCReport("c3_x", "art_unrelated", "technical",
                       checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                       supporting_evidence_refs=[refinement["refinement_id"]],
                       verifier_attestation=att,
                       support_records={refinement["refinement_id"]: dict(refinement)},
                       source_content_digest=control["sha256"]).status == "PASS")
        check("a technical QC with NO admissible support record is BLOCKED",
              QCReport("c3_x2", "art_unrelated", "technical",
                       checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                       supporting_evidence_refs=[refinement["refinement_id"]],
                       verifier_attestation=att,
                       source_content_digest=control["sha256"]).status == "BLOCKED")
        check("an EDITORIAL qc report never reaches PASS",
              QCReport("c3_e", "art", "editorial").status == "BLOCKED")
        check("one unverified support blocks a technical PASS",
              QCReport("c3_u", artifact["artifact_id"], "technical",
                       checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                       supporting_evidence_refs=[refinement["refinement_id"], "r_unverified"],
                       verifier_attestation=att,
                       support_records={refinement["refinement_id"]: dict(refinement)},
                       source_content_digest=control["sha256"]).status == "BLOCKED")

        # ---- 9. receipt ----
        (ev / "container-measurement.json").write_text(json.dumps(measurement_record(measured),
                                                                 indent=2, sort_keys=True))
        (ev / "lease-evidence.json").write_text(json.dumps({
            "ceilings": {"wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1},
            "observed_wall_clock_seconds": 1.0, "observed_peak_disk_mib": 1.0,
            "observed_max_heavy_children": 1, "configured_concurrency": 1,
            "resource_failure": None}))
        build_discriminating_report(control_path=control["path"], fixture_path=fixture["path"],
                                    verifier_attempt_id=ATTEMPT, out_dir=str(ev))
        manifest = build_run_manifest(run_id="c3", attempt_id=ATTEMPT,
                                      idempotency_key="gate3-synthetic-implementation-suite",
                                      input_revision_refs=[CERT_SHA], policy_decision_refs=[],
                                      profile_config_digests=[],
                                      tool_runtime_observations={"modules_executed": 73,
                                                                 "tests_passed": 73},
                                      output_artifact_digests=[], failures=[],
                                      resource_evidence_ref=str(ev / "lease-evidence.json"))
        persist_run_manifest(manifest, ev / "run-manifest.json")
        check("persisted manifest inventory is complete and recompute-verified",
              not _inventory_errors(manifest))
        rc = build_receipt(candidate_sha=CERT_SHA,
                           suite_command="bash scripts/run-gate3-suite.sh", passed=73,
                           verifier_report_path=str(ev / "verification-report.json"),
                           container_measurement_path=str(ev / "container-measurement.json"),
                           resource_evidence_path=str(ev / "lease-evidence.json"),
                           subject_ref=refinement["refinement_id"],
                           discriminating_report_path=str(ev / REPORT_NAME),
                           expected_verifier_attempt_id=ATTEMPT,
                           control_container_path=control["path"],
                           fixture_container_path=fixture["path"],
                           run_manifest_path=str(ev / "run-manifest.json"))
        check("honest synthetic chain is M3 claimable", rc["m3_would_be_claimable"] is True,
              json.dumps(rc["m3_blocked_by"]) + " " + json.dumps(rc["evidence_errors"][:4]))
        check("receipt maturity stays M1_CONTRACTED (no self-promotion)",
              rc["maturity_claimed"] == "M1_CONTRACTED" and
              "owner promotion" in rc["promotion_requires"])
        check("receipt declares production/provider/media non-claims",
              any("production renderer" in x for x in rc["non_claims"]) and
              any("protected-media" in x for x in rc["NOT_OBSERVED"]) and
              any("provider/cloud" in x for x in rc["NOT_OBSERVED"]) and
              any("model" in x for x in rc["NOT_OBSERVED"]))
        check("receipt carries no production/export authority field",
              not any(k in rc for k in ("production_eligible", "export_eligible", "m4_claimable")))

        # negative receipt axes
        rc_bad_sha = build_receipt(candidate_sha="deadbeef", suite_command="s", passed=73,
                                   verifier_report_path=str(ev / "verification-report.json"),
                                   container_measurement_path=str(ev / "container-measurement.json"),
                                   resource_evidence_path=str(ev / "lease-evidence.json"),
                                   subject_ref=refinement["refinement_id"],
                                   discriminating_report_path=str(ev / REPORT_NAME),
                                   expected_verifier_attempt_id=ATTEMPT,
                                   control_container_path=control["path"],
                                   fixture_container_path=fixture["path"],
                                   run_manifest_path=str(ev / "run-manifest.json"))
        check("receipt blocks a wrong candidate SHA",
              rc_bad_sha["m3_would_be_claimable"] is False and
              "CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA" in rc_bad_sha["evidence_errors"])
        rc_fake_pass = build_receipt(candidate_sha=CERT_SHA, suite_command="s", passed=10 ** 6,
                                     verifier_report_path=str(ev / "verification-report.json"),
                                     container_measurement_path=str(ev / "container-measurement.json"),
                                     resource_evidence_path=str(ev / "lease-evidence.json"),
                                     subject_ref=refinement["refinement_id"],
                                     discriminating_report_path=str(ev / REPORT_NAME),
                                     expected_verifier_attempt_id=ATTEMPT,
                                     control_container_path=control["path"],
                                     fixture_container_path=fixture["path"],
                                     run_manifest_path=str(ev / "run-manifest.json"))
        check("receipt blocks an impossible fake pass count",
              rc_fake_pass["m3_would_be_claimable"] is False and
              any(("PASS_COUNT_EXCEEDS_MODULES_EXECUTED" in e or
                   "PASS_COUNT_NOT_ATTRIBUTABLE" in e) for e in rc_fake_pass["evidence_errors"]),
              json.dumps(rc_fake_pass["evidence_errors"][:3]))
        inert = dict(manifest, output_artifact_digests=[])
        (ev / "inert-manifest.json").write_text(json.dumps(inert))
        rc_no_inv = build_receipt(candidate_sha=CERT_SHA, suite_command="s", passed=73,
                                  verifier_report_path=str(ev / "verification-report.json"),
                                  container_measurement_path=str(ev / "container-measurement.json"),
                                  resource_evidence_path=str(ev / "lease-evidence.json"),
                                  subject_ref=refinement["refinement_id"],
                                  discriminating_report_path=str(ev / REPORT_NAME),
                                  expected_verifier_attempt_id=ATTEMPT,
                                  control_container_path=control["path"],
                                  fixture_container_path=fixture["path"],
                                  run_manifest_path=str(ev / "inert-manifest.json"))
        check("receipt blocks an absent load-bearing inventory",
              rc_no_inv["m3_would_be_claimable"] is False and
              "RUN_MANIFEST_INVENTORY_ABSENT" in rc_no_inv["evidence_errors"])
        thin = {"render_failure": None, "observed_max_heavy_children": 1}
        (ev / "thin-resource.json").write_text(json.dumps(thin))
        rc_thin = build_receipt(candidate_sha=CERT_SHA, suite_command="s", passed=73,
                                verifier_report_path=str(ev / "verification-report.json"),
                                container_measurement_path=str(ev / "container-measurement.json"),
                                resource_evidence_path=str(ev / "thin-resource.json"),
                                subject_ref=refinement["refinement_id"],
                                discriminating_report_path=str(ev / REPORT_NAME),
                                expected_verifier_attempt_id=ATTEMPT,
                                control_container_path=control["path"],
                                fixture_container_path=fixture["path"],
                                run_manifest_path=str(ev / "run-manifest.json"))
        check("receipt blocks non-substantive resource evidence",
              rc_thin["m3_would_be_claimable"] is False and
              any("RESOURCE_EVIDENCE_NOT_SUBSTANTIVE" in e for e in rc_thin["evidence_errors"]),
              json.dumps(rc_thin["evidence_errors"][:3]))

        # ---- synthetic scope is CHECKED ----
        fixture_att = build_fixture_attestation(control["fixture"], "DETERMINISTIC_TOOL",
                                                control["fixture"], control["sha256"], ["oracle://recipe"])
        check("fixture attestation bars real authority by const, not by flag",
              fixture_att["production_eligible"] is False and
              fixture_att["real_authority_eligible"] is False)
        check("real-source bytes are not admitted as a synthetic render source",
              refuses(lambda: __import__("gate3.render_adapter", fromlist=["render_synthetic"])
                      .render_synthetic(source_path=_non_fixture(d), out_path=str(d / "z.bin"),
                                        placement={"placement_id": "p", "timeline_start_ticks": 0,
                                                   "timeline_end_ticks": 10},
                                        mapping_artifact_ref="m", producer_attempt_id="a")))
        check("may_consume_for_binding refuses a merely structural record",
              may_consume_for_binding({"refinement_id": "r", "produced_by_gate3_refinement_attempt": True,
                                       "evidence_class": "MEASURED", "time_domain": "source_pts",
                                       "method": {"retained_enumeration": True}}) is False)
        check("may_consume_for_pass refuses a stripped byte authority",
              may_consume_for_pass(dict(refinement, validation_results=[]), att,
                                   source_content_digest=control["sha256"]) is False)

    print("\n=== SUMMARY ===")
    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"checks={len(RESULTS)} failed={len(bad)}")
    for n in bad:
        print(f"  FAILED: {n}")
    return 1 if bad else 0


def _non_fixture(d):
    p = pathlib.Path(d) / "not-a-fixture.bin"
    p.write_bytes(b"\x00" * 32)
    return str(p)


def _lying_mapping(mapping):
    from gate3.mapping import MappingArtifact
    return MappingArtifact(mapping_id="map_lie", artifact_type="mapping_artifact", digest="d" * 16,
                           parents=("p",), retention="RETAIN", availability="AVAILABLE",
                           hop=HOP_TIMELINE_TO_RENDERED, method="piecewise",
                           params={"segments": [{"rendered": [0, 50], "timeline": [999, 1049]}]},
                           validated_sample=(10,), residual=0, producer_attempt_id="att")


def _real_plan_export_probe(refinement, decision, placement):
    """A REAL plan whose policy_decision_ref resolves to nothing must not be export eligible."""
    from gate3.editorial import EditorialDecision as ED
    from gate3.plan import EditPlanRevision as EPR
    real = ED("real_dec", "human", "reviewer:alice", refinement["refinement_id"], 1,
              "ACCEPT", "real editorial decision", ["keep"])
    p = EPR("RP", 1, placements=[placement.to_record()],
            pinned_refinements={refinement["refinement_id"]: dict(refinement)},
            pinned_decisions={refinement["refinement_id"]: real},
            source_revision_ids=["c3-rev"], plan_scope="REAL",
            policy_decision_ref="no-such-pinned-decision")
    return p.export_eligible


def _inventory_errors(manifest):
    from gate3.receipt import manifest_inventory_errors
    return manifest_inventory_errors(manifest)


if __name__ == "__main__":
    raise SystemExit(main())
