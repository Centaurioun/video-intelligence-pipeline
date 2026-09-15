"""Certifier C / gen2-certification-2 / lane C -- PROBE C1.

Item 1: producer / schema / consumer agreement.
  (a) For every Gate-3 Appendix record shape: the normative schema exists, is closed
      (`additionalProperties: false`), and a *freshly produced* runtime record validates.
  (b) FR-03 tail fields (`extent_state`, `last_frame_extent`, `tail_measurement_ref`) are
      published in `schemas/gate3/refinement.json` as OPTIONAL properties with NO enum/const,
      and `additionalProperties` is still false (an unknown property is still rejected).
  (c) A producer that drops the tail fields breaks binding eligibility (they cannot be
      silently stripped).
  (d) Consumer agreement: the tail record is consumed by verify/qc/plan without loss.

Run:  PYTHONPATH=src python3 <this file>     (from the repository root)
Writes nothing outside a scratch temp dir.
"""
from __future__ import annotations
import json, pathlib, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))

from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.fixturegen import generate_fixture
from gate3.ingress import validate_candidate
from gate3.mapping import HOP_TIMELINE_TO_RENDERED, MappingArtifact
from gate3.placement import TimelinePlacement
from gate3.plan import EditPlanRevision
from gate3.prerevision import PreRevisionRecord
from gate3.presentation import build_presentation_manifest
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, is_structurally_eligible, refine
from gate3.runmanifest import build_run_manifest
from gate3.schema_subset import validate as schema_validate
from gate3.timeline import TimelineDomain
from gate3.verify import run_verification
from gate3.attestation import build_fixture_attestation

SCHEMA_DIR = ROOT / "schemas" / "gate3"
TAIL_FIELDS = ("extent_state", "last_frame_extent", "tail_measurement_ref")
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  :: {detail}" if detail else ""))
    return bool(ok)


def schema(name):
    return json.loads((SCHEMA_DIR / f"{name}.json").read_text())


def main():
    with tempfile.TemporaryDirectory(prefix="certC-c1-") as d:
        d = pathlib.Path(d)
        fx = generate_fixture("cfr_4s_shape", d, out_name="c1.mp4")
        m = parse_iso_bmff_timing(fx["path"])
        table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
        pts = tuple(m["pts_ticks"])
        tail_end = m["duration_ts"]

        # ---------------- (a) the twelve Appendix record shapes ----------------
        admitted = validate_candidate({
            "assertion_id": "a1", "source_revision_id": "rev1", "interval_id": "iv1",
            "stream_index": 0, "time_domain": "source_pts", "start": 0, "end": 50,
            "origin_description": "fixture", "endpoint_semantics": "half_open",
            "evidence_class": "MEASURED", "evidence_assertion_refs": [],
            "producer_attempt_id": "att_up", "producer_kind": "deterministic_tool",
            "invocation_ref": "inv1", "precision": "source-pts", "uncertainty": "unknown",
            "assertion_status": "ACTIVE", "refinement_eligibility": "ELIGIBLE",
            "time_base_or_rate": {"num": 1, "den": m["media_timescale"]}})["record"]

        # A NON-tail refinement (the ordinary shape) and a TAIL refinement (FR-03 shape).
        plain = refine(table, (pts[0], pts[-1]), attempt_id="c1-plain",
                       tool_identity={"name": "certC", "version": "1"},
                       time_domain="source_pts", precision="source-pts",
                       source_revision_id="rev1", source_content_digest=fx["sha256"],
                       stream_index=m["stream_index"], container_path=fx["path"])
        tail = refine(table, (pts[0], tail_end), attempt_id="c1-tail",
                      tool_identity={"name": "certC", "version": "1"},
                      time_domain="source_pts", precision="source-pts",
                      source_revision_id="rev1", source_content_digest=fx["sha256"],
                      stream_index=m["stream_index"], container_path=fx["path"])

        decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor",
                                     plain["refinement_id"], 1, "ACCEPT",
                                     "certC structural conformance", ["keep"],
                                     fixture_scope="SYNTHETIC_FIXTURE")
        placement = TimelinePlacement(
            "p1", "PLAN_1", 1, source_interval_ref=plain["refinement_id"],
            editorial_decision_ref="d1", track="V1", order_index=1,
            timeline_start_ticks=0, timeline_end_ticks=100,
            mapping_artifact_ref="map1",
            timeline_domain=TimelineDomain("tlA", TimeBase(1, 1000))).to_record()
        mapping = MappingArtifact(
            mapping_id="m1", artifact_type="mapping_artifact", digest="d" * 8, parents=[plain["refinement_id"]],
            retention="RETAIN", availability="AVAILABLE", hop=HOP_TIMELINE_TO_RENDERED,
            method="identity", params={}, validated_sample=(0, 100), residual=0,
            producer_attempt_id="att").to_record()
        qc = QCReport("q1", artifact_id="a1", qc_scope="technical",
                      checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]).to_record()
        editorial = decision.to_record()
        plan = EditPlanRevision("PLAN_1", 1, placements=[placement],
                                pinned_refinements={plain["refinement_id"]: dict(plain)},
                                pinned_decisions={plain["refinement_id"]: decision},
                                source_revision_ids=["rev1"],
                                plan_scope="SYNTHETIC_FIXTURE").to_record()
        prerevision = PreRevisionRecord("pr1", occurrence_ref="drive://x").to_record()
        vrep = run_verification(evidence_dir=str(d / "verify"), subjects=[plain],
                                container_path=fx["path"], attempt_id="c1-att")
        verifier = vrep["attestation"]
        manifest = build_run_manifest(
            run_id="c1", attempt_id="att", idempotency_key="idem",
            input_revision_refs=["rev1"], policy_decision_refs=[], profile_config_digests=[],
            tool_runtime_observations={"modules_executed": 1, "tests_passed": 1},
            output_artifact_digests=[], failures=[], resource_evidence_ref="res.json")

        producers = {
            "ingress_candidate": admitted,
            "prerevision": prerevision,
            "refinement": plain,
            "refinement_tail": tail,
            "editorial_decision": editorial,
            "edit_plan_revision": plan,
            "timeline_placement": placement,
            "mapping_artifact": mapping,
            "qc_report": qc,
            "verifier_attestation": verifier,
            "run_manifest": manifest,
        }
        producers["fixture_attestation"] = build_fixture_attestation(
            fx["fixture"], "DETERMINISTIC_TOOL", fx["fixture"], fx["sha256"], ["oracle://recipe"])
        producers["presentation_manifest"] = build_presentation_manifest(
            shown=["r1"], visible_scores={"r1": 1.0}, ordering_policy="score_desc",
            tie_break_policy="lexicographic")
        # every one of the twelve Appendix shapes is covered
        assert set(producers) >= {"ingress_candidate", "prerevision", "refinement",
                                  "editorial_decision", "presentation_manifest",
                                  "edit_plan_revision", "timeline_placement", "mapping_artifact",
                                  "qc_report", "verifier_attestation", "fixture_attestation",
                                  "run_manifest"}

        for name, record in producers.items():
            base = "refinement" if name == "refinement_tail" else name
            doc = schema(base)
            errs = schema_validate(record, doc)
            check(f"schema[{name}] closed", doc.get("additionalProperties") is False)
            check(f"schema[{name}] runtime record validates", not errs, "; ".join(errs[:3]))

        # unknown property must still be rejected after the FR-03 delta
        for name in ("refinement", "edit_plan_revision", "timeline_placement", "mapping_artifact"):
            doc = schema(name)
            bad = dict(producers["refinement" if name == "refinement" else
                                   {"edit_plan_revision": "edit_plan_revision",
                                    "timeline_placement": "timeline_placement",
                                    "mapping_artifact": "mapping_artifact"}[name]])
            bad["certC_unknown_property"] = 1
            errs = schema_validate(bad, doc)
            check(f"schema[{name}] rejects unknown property",
                  any("additional property" in e for e in errs), "; ".join(errs[:2]))

        # ---------------- (b) FR-03 tail fields in the schema ----------------
        rdoc = schema("refinement")
        props = rdoc["properties"]
        for f in TAIL_FIELDS:
            node = props.get(f)
            check(f"refinement.json publishes optional property {f!r}", isinstance(node, dict))
            if not isinstance(node, dict):
                continue
            check(f"  {f!r} is NOT required",
                  f not in set(rdoc.get("required", [])))
            check(f"  {f!r} has no enum/const loosening authority",
                  "enum" not in node and "const" not in node, json.dumps(node, sort_keys=True))
        check("refinement.json additionalProperties still false",
              rdoc.get("additionalProperties") is False)
        check("refinement.json required set unchanged by the delta",
              set(rdoc["required"]) == {
                  "refinement_id", "attempt_id", "source_revision_id", "source_content_digest",
                  "stream_index", "evidence_class", "time_domain", "precision", "start_ticks",
                  "end_ticks", "endpoint_semantics", "time_base", "method", "method_kind",
                  "replay_availability", "produced_by_gate3_refinement_attempt"})

        # ---------------- (c) producer emits them; stripping breaks binding ----------------
        check("tail producer emits end_is_stream_tail", tail.get("end_is_stream_tail") is True)
        for f in TAIL_FIELDS:
            check(f"tail producer emits {f!r}", f in tail, repr(tail.get(f)))
        check("tail producer emits uncertainty state",
              isinstance(tail.get("uncertainty"), list) and len(tail["uncertainty"]) == 2)
        check("tail record validates against refinement.json", not schema_validate(tail, rdoc))
        check("non-tail record (no tail fields) still valid + binding",
              not schema_validate(plain, rdoc) and is_binding_eligible(plain))
        check("tail record is binding eligible", is_binding_eligible(tail))

        for f in TAIL_FIELDS:
            stripped = {k: v for k, v in tail.items() if k != f}
            check(f"STRIPPING {f!r} breaks structural eligibility",
                  is_structurally_eligible(stripped) is False)
            check(f"STRIPPING {f!r} breaks BINDING eligibility",
                  is_binding_eligible(stripped) is False)
            check(f"STRIPPING {f!r} still SCHEMA-VALID (schema cannot be the guard)",
                  not schema_validate(stripped, rdoc))
        # a producer that strips all three AND the uncertainty record
        gutted = {k: v for k, v in tail.items()
                  if k not in TAIL_FIELDS and k != "uncertainty"}
        check("gutted tail (all FR-03 fields removed) is not binding eligible",
              is_binding_eligible(gutted) is False)

        # the tail fields cannot be forged into binding either
        forged = dict(tail)
        forged["extent_state"] = "OBSERVED_EXACT"          # not in TAIL_EXTENT_STATES
        check("forged extent_state token cannot bind", is_binding_eligible(forged) is False)
        forged2 = dict(tail); forged2["tail_measurement_ref"] = ""
        check("empty tail_measurement_ref cannot bind", is_binding_eligible(forged2) is False)

        # FINDING C1 residual: `last_frame_extent` is inert in the authoritative predicate, so a
        # contradictory NUMERIC extent still binds a DERIVED_NOT_OBSERVED tail.
        contrad = dict(tail); contrad["last_frame_extent"] = 12
        check("contradictory numeric last_frame_extent on a NOT_OBSERVED tail still binds",
              is_binding_eligible(contrad) is True,
              "expected True on the shipped predicate -> recorded as FINDING C1 (MINOR, inert field)")
        check("producer's honest value at a tail is None (absence == honest value)",
              tail["last_frame_extent"] is None,
              "so omitting the key is observationally equivalent to the honest emission")

        # ---------------- (d) consumers accept the tail subject ----------------
        vrep2 = run_verification(evidence_dir=str(d / "verify-tail"), subjects=[tail],
                                 container_path=fx["path"], attempt_id="c1-att-tail")
        att2 = vrep2["attestation"]
        check("verifier AGREEs on the tail subject", att2["agreement"] == "AGREE",
              json.dumps({k: att2[k] for k in ("agreement", "independent_of_producer")}))
        obs = att2["observations"][0]
        check("verifier re-derived the tail end",
              obs.get("tail_matches_measured_tail") is True and obs.get("derived_tail_end_ticks") == tail_end,
              json.dumps({k: obs.get(k) for k in ("tail_matches_measured_tail", "derived_tail_end_ticks")}))
        qc_tail = QCReport("qtail", artifact_id="a1", qc_scope="technical",
                           checks=[{"check": "tail", "result": "PASS", "evidence_class": "MEASURED"}],
                           supporting_evidence_refs=[tail["refinement_id"]],
                           verifier_attestation=att2,
                           support_records={tail["refinement_id"]: dict(tail)},
                           source_content_digest=fx["sha256"])
        check("technical QC PASSes on the tail subject", qc_tail.status == "PASS", qc_tail.status)
        plan_tail = EditPlanRevision("PLAN_T", 1, placements=[placement],
                                     pinned_refinements={tail["refinement_id"]: dict(tail)},
                                     pinned_decisions={tail["refinement_id"]:
                                                       EditorialDecision("dt", "SYNTHETIC_HUMAN",
                                                                         "fixture:editor",
                                                                         tail["refinement_id"], 1,
                                                                         "ACCEPT", "tail", ["keep"],
                                                                         fixture_scope="SYNTHETIC_FIXTURE")},
                                     source_revision_ids=["rev1"], plan_scope="SYNTHETIC_FIXTURE")
        check("plan chain consumes the tail refinement",
              plan_tail.to_record()["placements"] == ["p1"])

    print("\n=== SUMMARY ===")
    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"checks={len(RESULTS)} failed={len(bad)}")
    for n in bad:
        print(f"  FAILED: {n}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
