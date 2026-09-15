"""Certifier C / gen2-certification-2 / lane C -- PROBE C5.

Item 5: cross-lane fix interaction.  The lane repairs must not break one another:
  (a) the type-identity repairs in refinement/container/evidence/qc/verify/receipt;
  (b) the tail comparison in the record's OWN typed domain;
  (c) the content-addressed `refinement_id`;
  (d) the receipt identity + inventory checks;
  (e) the plan-chain scope rule;
  (f) the relation predicate;
  (g) the schema delta (nothing but the three additive-optional tail properties).

Run:  PYTHONPATH=src python3 <this file>     (from the repository root)
"""
from __future__ import annotations
import json, pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))

from gate3.container import parse_iso_bmff_timing, verified_measurement_artifact
from gate3.editorial import EditorialDecision
from gate3.evidence import may_consume_for_pass
from gate3.fixturegen import generate_fixture
from gate3.mapping import HOP_SOURCE_PTS_TO_FRAME, HOP_TIMELINE_TO_RENDERED, MappingArtifact, validate_hop
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.plan import EditPlanRevision
from gate3.rational import TimeBase
from gate3.receipt import (measurement_record, manifest_identity_errors, manifest_inventory_errors,
                           suite_completeness_errors, verifier_observation_errors)
from gate3.refinement import is_binding_eligible, is_structurally_eligible, refine
from gate3.relations import determine_relations
from gate3.runmanifest import build_run_manifest, reconcile_output_artifact_digests
from gate3.schema_subset import validate as schema_validate
from gate3.timeline import TimelineDomain
from gate3.placement import TimelinePlacement
from gate3.verify import observation_identity_errors, run_verification

GEN2_BASE = "6a38c5522ccac6c385bbcd567aa08633c4d94f26"
CERT_SHA = "a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  :: {detail}" if detail else ""))
    return bool(ok)


def main():
    with tempfile.TemporaryDirectory(prefix="certC-c5-") as td:
        d = pathlib.Path(td)
        fx = generate_fixture("cfr_4s_shape", d, out_name="c5.mp4")
        m = parse_iso_bmff_timing(fx["path"])
        table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
        pts = tuple(m["pts_ticks"])

        def mk(start=None, end=None, **kw):
            base = dict(attempt_id="c5", tool_identity={"name": "certC", "version": "1"},
                        time_domain="source_pts", precision="source-pts",
                        source_revision_id="rev1", source_content_digest=fx["sha256"],
                        stream_index=0, container_path=fx["path"])
            base.update(kw)
            return refine(table, (pts[0] if start is None else start,
                                  pts[-1] if end is None else end), **base)

        honest = mk()
        check("(a0) honest baseline refinement binds", is_binding_eligible(honest))

        # ---------------- (a) type-identity repairs ----------------
        for bad in (True, False, 0.0, "0", None):
            r = mk(stream_index=bad)
            check(f"(a1) refine(stream_index={bad!r}) is refused",
                  not is_binding_eligible(r) if isinstance(r, dict) else True,
                  json.dumps(r.get("blocked")) if isinstance(r, dict) else "")
        for bad in (True, 1.0, "1"):
            r = refine(table, (bad, pts[-1]), attempt_id="c5", tool_identity={"name": "c"},
                       time_domain="source_pts", precision="source-pts",
                       source_revision_id="rev1", source_content_digest=fx["sha256"],
                       stream_index=0, container_path=fx["path"])
            check(f"(a2) refine(non-exact start={bad!r}) fails closed without raising",
                  isinstance(r, dict) and ("blocked" in r or not is_binding_eligible(r)),
                  json.dumps(r.get("blocked")))
        # container: nb_frames / timescale / stream_count exact-integer identity
        art = measurement_record(m)
        check("(a3) honest measurement artifact admitted (shape-only)",
              verified_measurement_artifact(art)[0] is not None)
        for field, bad in (("nb_frames", True), ("nb_frames", 8.0), ("media_timescale", True),
                           ("stream_index", False), ("stream_count", 1.0)):
            broken = dict(art, **{field: bad})
            facts, reason = verified_measurement_artifact(broken)
            check(f"(a3) measurement artifact {field}={bad!r} refused", facts is None, str(reason))
        # the FR-01 byte-resolution switch is the authority boundary
        unresolved = dict(art, source_bytes_sha256="0" * 64)
        check("(a3) artifact with an unresolvable digest refused when bytes are required",
              verified_measurement_artifact(unresolved, require_resolved_bytes=True)[0] is None,
              str(verified_measurement_artifact(unresolved, require_resolved_bytes=True)[1]))
        check("(a3) same artifact admitted shape-only (producer/schema consumers keep their surface)",
              verified_measurement_artifact(unresolved)[0] is not None)

        # evidence: coerced stream identity is not identical
        att = run_verification(evidence_dir=str(d / "ev"), subjects=[honest],
                               container_path=fx["path"], attempt_id="c5")["attestation"]
        for coerced in (False, True, 0.0, "0"):
            rec = dict(honest, stream_index=coerced)
            check(f"(a4) may_consume_for_pass refuses coerced stream {coerced!r}",
                  may_consume_for_pass(rec, att, source_content_digest=fx["sha256"]) is False)
        check("(a4) may_consume_for_pass admits the exact-int honest record",
              may_consume_for_pass(dict(honest), att, source_content_digest=fx["sha256"]) is True)

        # verify / receipt observation identity predicates
        for coerced in (False, 0.0):
            bad_att = json.loads(json.dumps(att))
            bad_att["observations"][0]["claimed_stream_index"] = coerced
            check(f"(a5) verify.observation_identity_errors flags claimed_stream={coerced!r}",
                  bool(observation_identity_errors(bad_att)))
            check(f"(a5) receipt.verifier_observation_errors flags claimed_stream={coerced!r}",
                  bool(verifier_observation_errors(bad_att, subject_ref=honest["refinement_id"])))
        ok_errors = verifier_observation_errors(att, subject_ref=honest["refinement_id"],
                                                stream_index=m["stream_index"])
        check("(a5) honest observation produces no receipt observation errors", not ok_errors,
              json.dumps(ok_errors))
        # qc named-bytes stream type gate
        qc = QCReport("q", "a", "technical",
                      checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                      supporting_evidence_refs=[honest["refinement_id"]],
                      verifier_attestation=att,
                      support_records={honest["refinement_id"]: dict(honest)},
                      source_content_digest=fx["sha256"])
        check("(a6) honest QC PASSes", qc.status == "PASS", qc.status)
        floatrec = dict(honest, stream_index=0.0)
        qc2 = QCReport("q2", "a", "technical",
                       checks=[{"check": "c", "result": "PASS", "evidence_class": "MEASURED"}],
                       supporting_evidence_refs=[honest["refinement_id"]],
                       verifier_attestation=att,
                       support_records={honest["refinement_id"]: floatrec},
                       source_content_digest=fx["sha256"])
        check("(a6) QC blocks a float-typed consumed record stream", qc2.status == "BLOCKED", qc2.status)
        # schema const/type identity: bool is not 1
        check("(a7) schema_subset keeps bool distinct from int under const",
              bool(schema_validate({"stream_index": True},
                                   {"type": "object", "properties": {"stream_index": {"const": 1}}})))

        # ---------------- (b) tail comparison in the record's own domain ----------------
        tail_pts = mk(start=pts[0], end=m["duration_ts"])
        check("(b1) source_pts tail binds with end = measured duration tick",
              is_binding_eligible(tail_pts), json.dumps(tail_pts.get("blocked")))
        frame_table = PtsTable(TimeBase(1, m["media_timescale"]), pts)
        tail_frame = refine(frame_table, (0, len(pts)), attempt_id="c5f",
                            tool_identity={"name": "certC", "version": "1"},
                            time_domain="source_frame", precision="source-frame",
                            source_revision_id="rev1", source_content_digest=fx["sha256"],
                            stream_index=m["stream_index"], container_path=fx["path"])
        check("(b2) source_frame tail binds with end = retained-ordinal COUNT",
              is_binding_eligible(tail_frame), json.dumps(tail_frame.get("blocked")))
        check("(b2) unit error absent: the same record with end = duration tick does NOT bind",
              is_binding_eligible(dict(tail_frame, end_ticks=m["duration_ts"])) is False)
        check("(b2) neither tail domain is exactness-upgraded: extent_state is DERIVED_NOT_OBSERVED",
              tail_pts.get("extent_state") == tail_frame.get("extent_state") == "DERIVED_NOT_OBSERVED")
        # DUPLICATE PTS retained ordinals stay distinct
        dup = generate_fixture("duplicate_pts_retained", d, out_name="dup.mp4")
        dm = parse_iso_bmff_timing(dup["path"])
        dtab = PtsTable(TimeBase(1, dm["media_timescale"]), dm["pts_ticks"])
        r_dup = refine(dtab, (0, 2), attempt_id="c5d", tool_identity={"name": "c"},
                       time_domain="source_frame", precision="source-frame",
                       source_revision_id="rev1", source_content_digest=dup["sha256"],
                       stream_index=dm["stream_index"], container_path=dup["path"])
        check("(b3) duplicate PTS retain distinct presentation ordinals",
              len(r_dup["validation_results"][1]["pts_ticks"]) == len(dm["pts_ticks"]) ==
              r_dup["validation_results"][1]["nb_frames"], json.dumps(r_dup["validation_results"][1]["pts_ticks"]))
        r_dup2 = refine(dtab, (0, len(dm["pts_ticks"])), attempt_id="c5d",
                        tool_identity={"name": "c"},
                        time_domain="source_frame", precision="source-frame",
                        source_revision_id="rev1", source_content_digest=dup["sha256"],
                        stream_index=dm["stream_index"], container_path=dup["path"])
        check("(b3) ordinal bound uses the retained count, not the unique-tick count",
              is_binding_eligible(r_dup2) and len(dm["pts_ticks"]) > len(set(dm["pts_ticks"])))

        # ---------------- (c) content-addressed refinement_id ----------------
        other = generate_fixture("revision_reencode", d, out_name="c5b.mp4")
        om = parse_iso_bmff_timing(other["path"])
        same_spelling_other_bytes = refine(table, (pts[0], pts[-1]), attempt_id="c5",
                                           tool_identity={"name": "certC", "version": "1"},
                                           time_domain="source_pts", precision="source-pts",
                                           source_revision_id="rev1",
                                           source_content_digest=other["sha256"],
                                           stream_index=0, container_path=other["path"])
        check("(c1) identical spelling over different bytes yields a DIFFERENT refinement_id",
              same_spelling_other_bytes.get("refinement_id") != honest["refinement_id"],
              f"{same_spelling_other_bytes.get('refinement_id')} vs {honest['refinement_id']}")
        check("(c2) identical spelling over the same bytes is deterministic",
              mk().get("refinement_id") == honest["refinement_id"])
        check("(c3) identity is content-addressed on the RESOLVED digest",
              honest["refinement_id"] == "ref_" + __import__("hashlib").sha256(
                  f"c5:rev1:0:{pts[0]}:{pts[-1]}:source_pts:{fx['sha256']}".encode()
              ).hexdigest()[:16])

        # ---------------- (d) receipt identity + inventory ----------------
        manifest = build_run_manifest(run_id="c5", attempt_id="c5", idempotency_key="stable-key",
                                      input_revision_refs=[CERT_SHA], policy_decision_refs=[],
                                      profile_config_digests=[],
                                      tool_runtime_observations={"modules_executed": 73,
                                                                 "tests_passed": 73},
                                      output_artifact_digests=[], failures=[],
                                      resource_evidence_ref="r.json")
        check("(d1) identity errors empty for the honest manifest",
              not manifest_identity_errors(manifest, candidate_sha=CERT_SHA,
                                           expected_verifier_attempt_id="c5"))
        check("(d2) idempotency_key is NOT accepted as a candidate identity",
              "CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA" in manifest_identity_errors(
                  manifest, candidate_sha="stable-key", expected_verifier_attempt_id="c5"))
        check("(d3) attempt_id is NOT accepted as a candidate identity",
              "CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA" in manifest_identity_errors(
                  manifest, candidate_sha="c5", expected_verifier_attempt_id="c5"))
        check("(d4) an unbound attempt identity is reported",
              "RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_EXPECTED_VERIFIER_ATTEMPT" in
              manifest_identity_errors(manifest, candidate_sha=CERT_SHA,
                                       expected_verifier_attempt_id="other"))
        check("(d5) `UNBOUND` candidate sentinel is reported",
              "CANDIDATE_SHA_UNBOUND" in manifest_identity_errors(
                  manifest, candidate_sha="UNBOUND", expected_verifier_attempt_id="c5"))
        check("(d6) an absent revision-ref list is reported",
              "CANDIDATE_REVISION_IDENTITY_UNBOUND" in manifest_identity_errors(
                  dict(manifest, input_revision_refs=[]), candidate_sha=CERT_SHA,
                  expected_verifier_attempt_id="c5"))
        check("(d7) inventory re-derivation is clean for the completed manifest",
              not manifest_inventory_errors(manifest))
        check("(d8) present-but-empty inventory is blocked",
              manifest_inventory_errors(dict(manifest, output_artifact_digests=[])) ==
              ["RUN_MANIFEST_INVENTORY_ABSENT"])
        tampered = [e for e in manifest["output_artifact_digests"]]
        rel, _dig = tampered[0].rsplit(":", 1)
        tampered[0] = rel + ":" + "0" * 64
        errs = manifest_inventory_errors(dict(manifest, output_artifact_digests=tampered))
        check("(d9) a tampered declared digest is caught by recomputation",
              bool(errs) and "INCONSISTENT" in errs[0], json.dumps(errs))
        subset = dict(manifest, output_artifact_digests=manifest["output_artifact_digests"][:1])
        errs = manifest_inventory_errors(subset)
        check("(d10) an incomplete inventory is caught",
              bool(errs) and "INCOMPLETE" in errs[0], json.dumps(errs))
        _, fails = reconcile_output_artifact_digests(["no/such/file:abc"])
        check("(d11) an unresolvable inventory entry is a recorded failure", bool(fails))
        check("(d12) an impossible pass count is blocked by suite completeness",
              bool(suite_completeness_errors({"failures": [],
                                              "tool_runtime_observations": {"modules_executed": 1,
                                                                            "tests_passed": 5}},
                                             None, 5)))
        check("(d13) a bool modules_executed is not an attributable inventory",
              suite_completeness_errors({"failures": [],
                                         "tool_runtime_observations": {"modules_executed": True,
                                                                       "tests_passed": 1}},
                                        None, 1) ==
              ["SUITE_COMPLETENESS_NOT_DERIVED:MODULES_EXECUTED_NOT_RECORDED"])

        # ---------------- (e) plan-chain scope rule ----------------
        dec = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor",
                                honest["refinement_id"], 1, "ACCEPT", "c5", ["keep"],
                                fixture_scope="SYNTHETIC_FIXTURE")
        pl = TimelinePlacement("p1", "PLAN", 1, source_interval_ref=honest["refinement_id"],
                               editorial_decision_ref="d1", track="V1", order_index=1,
                               timeline_start_ticks=0, timeline_end_ticks=10,
                               mapping_artifact_ref="m",
                               timeline_domain=TimelineDomain("tl", TimeBase(1, 1000))).to_record()
        base_plan = dict(placements=[pl], pinned_refinements={honest["refinement_id"]: dict(honest)},
                         pinned_decisions={honest["refinement_id"]: dec})
        check("(e1) SYNTHETIC_FIXTURE plan may omit source_revision_ids",
              EditPlanRevision("P", 1, source_revision_ids=[], plan_scope="SYNTHETIC_FIXTURE",
                               **base_plan).plan_scope == "SYNTHETIC_FIXTURE")
        real_dec = EditorialDecision("d2", "human", "reviewer:alice", honest["refinement_id"], 1,
                                     "ACCEPT", "real", ["keep"])
        real_base = dict(placements=[pl],
                         pinned_refinements={honest["refinement_id"]: dict(honest)},
                         pinned_decisions={honest["refinement_id"]: real_dec})
        for kwargs, label in (({"source_revision_ids": []}, "empty declared set"),
                              ({"source_revision_ids": ["other"]}, "mismatching declared set")):
            try:
                EditPlanRevision("P", 1, plan_scope="REAL", **real_base, **kwargs)
                check(f"(e2) REAL plan with {label} is refused", False, "accepted")
            except ValueError as exc:
                check(f"(e2) REAL plan with {label} is refused", True, str(exc))
        try:
            EditPlanRevision("P", 1, plan_scope="REAL",
                             pinned_refinements={honest["refinement_id"]:
                                                 dict(honest, source_revision_id=None)},
                             pinned_decisions={honest["refinement_id"]: real_dec},
                             placements=[pl], source_revision_ids=["rev1"])
            check("(e3) REAL plan with a MISSING declared source revision is refused", False, "accepted")
        except ValueError as exc:
            check("(e3) REAL plan with a MISSING declared source revision is refused",
                  "non-empty source_revision_id" in str(exc), str(exc))
        real_ok = EditPlanRevision("P", 1, plan_scope="REAL", source_revision_ids=["rev1"],
                                   **real_base)
        check("(e4) an honest REAL plan is real-authority eligible but NOT export eligible "
              "without a resolving policy ref",
              real_ok.real_authority_eligible is True and real_ok.export_eligible is False)
        check("(e5) a SYNTETIC_FIXTURE plan is never real-authority or export eligible",
              EditPlanRevision("P", 1, source_revision_ids=[], plan_scope="SYNTHETIC_FIXTURE",
                               **base_plan).real_authority_eligible is False)

        # ---------------- (f) relation predicate ----------------
        a = {"assertion_id": "a", "start": 0, "end": 100, "time_domain": "source_pts",
             "source_revision_id": "r", "stream_index": 0}
        b_frame = {"assertion_id": "b", "start": 0, "end": 100, "time_domain": "source_frame",
                   "source_revision_id": "r", "stream_index": 0}
        rel = determine_relations([a, b_frame], [])
        check("(f1) numerically equal incompatible domains are NOT a Match relation",
              rel["relations"] == [] and rel["determination"] == "NO_DETERMINATION",
              json.dumps(rel["determination"]))

        def maprec(**kw):
            base = dict(mapping_id="m", artifact_type="mapping_artifact", digest="d" * 8,
                        parents=("p",), retention="RETAIN", availability="AVAILABLE",
                        hop=HOP_SOURCE_PTS_TO_FRAME, method="identity", params={},
                        validated_sample=(0, 1, 2), residual=0, producer_attempt_id="att")
            base.update(kw)
            return MappingArtifact(**base)

        good_map = maprec()
        check("(f2a) the licensing mapping really computes `exact`", validate_hop(good_map) == "exact",
              validate_hop(good_map))
        rel_ok = determine_relations([a, b_frame], [good_map])
        check("(f2) a validated exact mapping licenses the cross-space relation",
              bool(rel_ok["relations"]) and rel_ok["relations"][0]["relation"] == "DUPLICATE",
              json.dumps(rel_ok["relations"]))
        unver = maprec(validated_sample=())
        check("(f3) an unverified mapping does NOT license a relation",
              determine_relations([a, b_frame], [unver])["relations"] == [])
        recon = maprec(reconstruction=True)
        check("(f4) a reconstruction mapping does NOT license a relation",
              determine_relations([a, b_frame], [recon])["relations"] == [])
        alien = maprec(hop=HOP_TIMELINE_TO_RENDERED)
        check("(f5) a mapping for an unrelated domain pair does NOT license a relation",
              determine_relations([a, b_frame], [alien])["relations"] == [])
        legacy = determine_relations([dict(a), dict(a, assertion_id="c")], [])
        check("(f6) metadata-equal records in the same space still produce DUPLICATE",
              bool(legacy["relations"]) and legacy["relations"][0]["relation"] == "DUPLICATE")

        class _Liar(dict):
            def may_support_binding(self):
                raise AssertionError("the caller object's own method must never be consulted")

        liar_fields = {"hop": HOP_SOURCE_PTS_TO_FRAME, "method": "identity", "params": {},
                       "validated_sample": [], "residual": 0, "reconstruction": False,
                       "from_domain": "source_pts", "to_domain": "source_frame",
                       "mapping_id": "m_lie"}
        check("(f7a) a caller object whose may_support_binding() raises is never consulted "
              "(its insufficient evidence fails closed)",
              determine_relations([a, b_frame], [_Liar(liar_fields)])["relations"] == [])
        liar_ok = dict(liar_fields, validated_sample=[0, 1, 2])
        check("(f7b) the same caller object with valid evidence IS licensed (status recomputed, "
              "not taken from the object)",
              bool(determine_relations([a, b_frame], [_Liar(liar_ok)])["relations"]))
        forged = maprec(method="affine", params={"scale_num": 2, "scale_den": 1})
        check("(f8a) a caller-declared ZERO residual cannot manufacture `exact`",
              validate_hop(forged) != "exact" and
              determine_relations([a, b_frame], [forged])["relations"] == [],
              validate_hop(forged))
        bounded = maprec(method="affine", params={"scale_num": 2, "scale_den": 1}, residual=3)
        check("(f8b) the same transform with an ADMISSIBLE declared bound is quantized and licensed",
              validate_hop(bounded) == "quantized" and
              bool(determine_relations([a, b_frame], [bounded])["relations"]),
              validate_hop(bounded))
        malformed = dict(liar_ok, validated_sample=[0, True])
        check("(f9a) a bool in validated_sample fails closed",
              determine_relations([a, b_frame], [malformed])["relations"] == [])
        malformed2 = dict(liar_ok, residual=True)
        check("(f9b) a bool residual fails closed",
              determine_relations([a, b_frame], [malformed2])["relations"] == [])
        partial = dict(liar_ok, from_domain="source_pts", to_domain=None)
        check("(f9c) a partially declared domain pair fails closed",
              determine_relations([a, b_frame], [partial])["relations"] == [])

        # ---------------- (g) schema delta ----------------
        diff = subprocess.run(["git", "diff", f"{GEN2_BASE}..{CERT_SHA}", "--",
                               "schemas/gate3/"], cwd=str(ROOT), text=True,
                              capture_output=True).stdout
        added = [ln for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
        removed = [ln for ln in diff.splitlines() if ln.startswith("-") and not ln.startswith("---")]
        check("(g1) the ONLY schema file changed is refinement.json",
              [ln for ln in subprocess.run(["git", "diff", "--name-only", f"{GEN2_BASE}..{CERT_SHA}",
                                            "--", "schemas/"], cwd=str(ROOT), text=True,
                                           capture_output=True).stdout.split()] ==
              ["schemas/gate3/refinement.json"])
        check("(g2) the delta is purely additive (3 added lines, 1 replaced line)",
              len(added) == 4 and len(removed) == 1, json.dumps({"added": added, "removed": removed}))
        check("(g3) no `required` line is touched by the schema delta",
              not any("required" in ln for ln in added + removed))
        check("(g4) no additionalProperties line is touched by the schema delta",
              not any("additionalProperties" in ln for ln in added + removed))

    print("\n=== SUMMARY ===")
    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"checks={len(RESULTS)} failed={len(bad)}")
    for n in bad:
        print(f"  FAILED: {n}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
