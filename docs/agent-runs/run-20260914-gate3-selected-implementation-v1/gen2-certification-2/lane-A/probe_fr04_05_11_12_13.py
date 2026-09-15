#!/usr/bin/env python3
"""Certifier A (authority/spec) independent probes for FR-04 / FR-05 / FR-11 / FR-12 / FR-13.

Authority basis: contract Sec.4 FR-04/FR-05/FR-11/FR-12/FR-13, contract Sec.2 (T1, T10, source media
immutable, no production eligibility from synthetic/REAL-scoped structural records), contract Sec.5
A.8 method/exactness vocabulary, Appendix A.6/A.7/A.8.

Run:  PYTHONPATH=src python3 <this file>
"""
import copy, json, pathlib, sys, tempfile
from types import MappingProxyType

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / "src"))

from gate3.editorial import EditorialDecision, ModelToolPrincipalError
from gate3.fixturegen import generate_fixture
from gate3.ingress import observation_group_key, validate_candidate
from gate3.mapping import (
    HOP_FRAME_TO_PROXY, HOP_SOURCE_PTS_TO_FRAME, HOP_TIMELINE_TO_RENDERED,
    MappingArtifact, validate_hop,
)
from gate3.placement import TimelinePlacement, check_no_overlap, validate_placement_set
from gate3.plan import EditPlanRevision, new_revision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine, is_binding_eligible
from gate3.relations import determine_relations
from gate3.timeline import TimelineDomain

TOOL = {"name": "certA-probe", "version": "1"}
RESULTS = []


def check(tag, ok, detail=""):
    RESULTS.append((tag, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {tag}  {detail}")


def note(tag, detail):
    print(f"NOTE  {tag}  {detail}")


def honest_refinement(d, out_name="src.mp4", span=(0, 50)):
    fx = generate_fixture("cfr_4s_shape", d, out_name=out_name)
    from gate3.container import parse_iso_bmff_timing
    m = parse_iso_bmff_timing(fx["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
    rec = refine(table, span, attempt_id="a", tool_identity=TOOL, time_domain="source_pts",
                 precision="source-pts", source_revision_id="rev", source_content_digest=fx["sha256"],
                 stream_index=0, container_path=fx["path"])
    return fx, rec


def domain(did="tlA"):
    return TimelineDomain(did, TimeBase(1, 1000))


def pl(pid, track, start, end, did="tlA", revision=1):
    return {"placement_id": pid, "track": track, "timeline_start_ticks": start,
            "timeline_end_ticks": end, "timeline_domain": domain(did), "plan_id": "P",
            "plan_revision": revision, "source_interval_ref": "ref", "editorial_decision_ref": "dec",
            "mapping_artifact_ref": "map"}


def mapping(**kw):
    base = dict(mapping_id="m1", artifact_type="mapping_artifact", digest="d", parents=("p1",),
                retention="RETENTION", availability="presentation", hop=HOP_TIMELINE_TO_RENDERED,
                method="identity", params={}, validated_sample=(0, 10), residual=0,
                producer_attempt_id="att")
    base.update(kw)
    return MappingArtifact(**base)


def main():
    # ------------------------------------------------------------------ FR-04 / T10
    exact = mapping(hop=HOP_TIMELINE_TO_RENDERED, method="identity", params={},
                    validated_sample=(0, 10), residual=0)
    check("FR-04.identity_uniform_sample_recomputes_exact",
          exact.computed_exactness == "exact" and validate_hop(exact) == "exact",
          f"computed={exact.computed_exactness}")
    check("FR-04.exact_may_support_binding", exact.may_support_binding() is True, "")

    forged_piecewise = mapping(hop=HOP_TIMELINE_TO_RENDERED, method="piecewise", params={},
                               validated_sample=(0, 10), residual=0, exactness="exact")
    check("FR-04.forged_exact_piecewise_empty_params_unverified",
          forged_piecewise.computed_exactness == "unverified"
          and forged_piecewise.to_record()["exactness"] == "unverified",
          "caller-declared exactness='exact' is never the status")

    half = mapping(hop=HOP_SOURCE_PTS_TO_FRAME, method="affine",
                   params={"scale_num": 1, "scale_den": 2}, validated_sample=(0, 2, 4), residual=0,
                   exactness="exact")
    check("FR-04.integral_landing_half_scale_not_exact",
          half.computed_exactness == "unverified", "T10 exact-rational transform eligibility")

    double = mapping(hop=HOP_SOURCE_PTS_TO_FRAME, method="affine",
                     params={"scale_num": 2, "scale_den": 1}, validated_sample=(0, 1, 2), residual=0)
    check("FR-04.forged_zero_residual_scale2_unverified",
          double.computed_exactness == "unverified", f"measured residual=3 > declared 0")
    double_ok = mapping(hop=HOP_SOURCE_PTS_TO_FRAME, method="affine",
                        params={"scale_num": 2, "scale_den": 1}, validated_sample=(0, 1, 2), residual=3)
    check("FR-04.bounded_residual_scale2_quantized",
          double_ok.computed_exactness == "quantized", f"declared 3 >= measured 3")

    nonuniform = mapping(hop=HOP_TIMELINE_TO_RENDERED, method="identity", params={},
                         validated_sample=(0, 1000, 1250), residual=0)
    check("FR-04.identity_over_nonuniform_sample_unverified",
          nonuniform.computed_exactness == "unverified", "measured 750 > declared 0")
    nonuniform_ok = mapping(hop=HOP_TIMELINE_TO_RENDERED, method="identity", params={},
                            validated_sample=(0, 1000, 1250), residual=750)
    check("FR-04.identity_nonuniform_bounded_residual_quantized",
          nonuniform_ok.computed_exactness == "quantized", "declared 750 >= measured 750")

    recon = mapping(reconstruction=True)
    check("FR-04.reconstruction_never_supports_binding",
          recon.may_support_binding() is False, f"status={recon.computed_exactness}")

    try:
        mapping(method="exact")
        method_token_accepted = True
    except ValueError:
        method_token_accepted = False
    check("FR-04.exactness_token_not_admitted_as_method", method_token_accepted is False,
          "method='exact' is not an A.8 method token")

    # ------------------------------------------------------------------ FR-12
    a = {"assertion_id": "A", "start": 0, "end": 100, "time_domain": "source_pts",
         "source_revision_id": "r", "stream_index": 0, "time_base": {"num": 1, "den": 25}}
    b = {"assertion_id": "B", "start": 0, "end": 100, "time_domain": "source_frame",
         "source_revision_id": "r", "stream_index": 0, "time_base": {"num": 1, "den": 25}}
    res = determine_relations([a, b])
    check("FR-12.numerically_equal_incompatible_domains_not_a_match",
          res["relations"] == [] and res["determination"] == "NO_DETERMINATION",
          f"determination={res['determination']} relations={res['relations']}")

    good_map = mapping(hop=HOP_SOURCE_PTS_TO_FRAME, method="identity", params={},
                       validated_sample=(0, 1, 2, 3), residual=0)
    res2 = determine_relations([a, b], [good_map])
    check("FR-12.validated_mapping_licenses_cross_space_match",
          len(res2["relations"]) == 1 and res2["relations"][0]["relation"] == "DUPLICATE"
          and res2["relations"][0]["coordinate_space"]["mapping_id"] == "m1",
          f"relations={res2['relations']}")

    wrong_hop = mapping(hop=HOP_FRAME_TO_PROXY, method="identity", params={},
                        validated_sample=(0, 1, 2, 3), residual=0)
    res3 = determine_relations([a, b], [wrong_hop])
    check("FR-12.mapping_domain_pair_not_connecting_both_spaces_refused",
          res3["relations"] == [], f"determination={res3['determination']}")

    recon_map = mapping(hop=HOP_SOURCE_PTS_TO_FRAME, method="identity", params={},
                        validated_sample=(0, 1, 2, 3), residual=0, reconstruction=True)
    res4 = determine_relations([a, b], [recon_map])
    check("FR-12.reconstruction_mapping_cannot_license_a_match",
          res4["relations"] == [], f"determination={res4['determination']}")

    inelig_map = mapping(hop=HOP_SOURCE_PTS_TO_FRAME, method="affine",
                         params={"scale_num": 1, "scale_den": 2}, validated_sample=(0, 2, 4),
                         residual=0, exactness="exact")
    res5 = determine_relations([a, b], [inelig_map])
    check("FR-12.recomputed_unverified_mapping_cannot_license_a_match",
          res5["relations"] == [], "claimed exactness is recomputed away")

    dict_map = good_map.to_record()
    res6 = determine_relations([a, b], [dict_map])
    check("FR-12.mapping_record_dict_is_recomputed_not_method_trusted",
          len(res6["relations"]) == 1, f"determination={res6['determination']}")

    class Liar(dict):
        def may_support_binding(self):
            raise RuntimeError("caller method must never be called")

        def __getattr__(self, name):
            raise RuntimeError("caller attribute must never be read")

    liar = Liar(good_map.to_record())
    res7 = determine_relations([a, b], [liar])
    check("FR-12.caller_mapping_method_never_invoked",
          len(res7["relations"]) == 1, "Liar.may_support_binding() would have raised")

    same_space = dict(a, assertion_id="C")
    res8 = determine_relations([a, same_space])
    check("FR-12.same_declared_space_still_comparable",
          len(res8["relations"]) == 1 and res8["relations"][0]["relation"] == "DUPLICATE",
          f"determination={res8['determination']}")

    # ------------------------------------------------------------------ FR-05
    base_raw = {"assertion_id": "a1", "source_revision_id": "rev1", "interval_id": "iv1",
                "stream_index": 0, "time_domain": "source_pts", "start": 0, "end": 50,
                "origin_description": "fixture", "endpoint_semantics": "half_open",
                "evidence_class": "MEASURED", "evidence_assertion_refs": [],
                "producer_attempt_id": "att_up", "producer_kind": "deterministic_tool",
                "invocation_ref": "inv1", "precision": "source-pts", "uncertainty": "unknown",
                "assertion_status": "ACTIVE", "refinement_eligibility": "ELIGIBLE",
                "time_base_or_rate": {"num": 1, "den": 25}}

    def disp(patch):
        try:
            return validate_candidate({**base_raw, **patch})
        except Exception as exc:  # noqa: BLE001 - a raise IS the failure this probe measures
            return {"disposition": f"RAISED:{type(exc).__name__}", "detail": str(exc)}

    cases = [
        ("bool_start", {"start": True}, "INTERVAL_ENDPOINTS_NOT_INTEGERS"),
        ("bool_end", {"end": False}, "INTERVAL_ENDPOINTS_NOT_INTEGERS"),
        ("null_start", {"start": None}, "INTERVAL_ENDPOINTS_NOT_INTEGERS"),
        ("list_domain", {"time_domain": ["source_pts"]}, "DOMAIN_OUTSIDE_CANONICAL_SET"),
        ("dict_domain", {"time_domain": {"d": "source_pts"}}, "DOMAIN_OUTSIDE_CANONICAL_SET"),
        ("list_evidence_class", {"evidence_class": ["MEASURED"]}, "EVIDENCE_CLASS_OUTSIDE_CANONICAL_SET"),
        ("dict_producer_kind", {"producer_kind": {}}, "PRODUCER_KIND_OUTSIDE_CANONICAL_SET"),
        ("int_eligibility", {"refinement_eligibility": 1}, "REFINEMENT_ELIGIBILITY_OUTSIDE_CANONICAL_SET"),
        ("list_status", {"assertion_status": ["ACTIVE"]}, "ASSERTION_STATUS_OUTSIDE_CANONICAL_SET"),
        ("nonstr_invocation", {"invocation_ref": 123}, "INVOCATION_REF_NOT_STRING"),
        ("nonstr_refs", {"evidence_assertion_refs": "x"}, "EVIDENCE_ASSERTION_REFS_NOT_STRING_LIST"),
        ("nonstr_coverage", {"input_coverage": {}}, "INPUT_COVERAGE_NOT_STRING_LIST"),
        ("bool_policy_assert", {"asserts_policy_authorization": 1},
         "ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN"),
        ("true_policy_assert", {"asserts_policy_authorization": True},
         "CANDIDATE_MAY_NOT_ASSERT_POLICY"),
        ("bool_stream", {"stream_index": True}, "STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER"),
        ("partial_without_coverage", {"provider_status": "PARTIAL"},
         "COVERAGE_DROPPED_UNDER_PARTIAL"),
        ("nonstr_config_digest", {"config_digest": 7}, "CONFIG_DIGEST_NOT_STRING"),
        ("bad_invocation_provenance", {"invocation_provenance": {"method_kind": "deterministic"}},
         "INVOCATION_PROVENANCE_INVALID"),
    ]
    for label, patch, expected in cases:
        out = disp(patch)
        codes = out.get("reason_codes") or [out.get("disposition")]
        ok = (out.get("disposition") == "REJECTED" and expected in codes
              and not str(out.get("disposition")).startswith("RAISED"))
        check(f"FR-05.malformed_{label}_deterministic_rejection", ok,
              f"disposition={out.get('disposition')} codes={codes}")

    # A source-domain claim needs RECORDED deterministic provenance to be admitted as exact
    # (FR-05 downgrade predicate); supply it for the ADMITTED case.
    admitted_raw = {**base_raw,
                    "method": {"method_kind": "deterministic", "tool": "t", "derivation": "d",
                               "config_digest": "c"}}
    admitted = validate_candidate(admitted_raw)
    check("FR-05.admitted_record_binding_eligible_false_and_no_policy_assertion",
          admitted["disposition"] == "ADMITTED"
          and admitted["record"]["binding_eligible"] is False
          and "asserts_policy_authorization" not in admitted["record"],
          f"disposition={admitted['disposition']}")
    check("FR-05.source_domain_without_deterministic_provenance_not_admitted",
          validate_candidate(dict(base_raw))["disposition"] == "DOWNGRADED",
          "no recorded deterministic provenance => downgrade, never exact admission")
    from gate3.schema_subset import validate as schema_validate
    sch = json.loads(pathlib.Path("schemas/gate3/ingress_candidate.json").read_text())
    errs = schema_validate(admitted["record"], sch)
    check("FR-05.admitted_record_conforms_to_A1", errs == [], f"errors={errs}")

    downgraded = validate_candidate({**base_raw, "time_domain": "source_pts"})
    check("FR-05.exactness_without_recorded_provenance_downgraded_not_deleted",
          downgraded["disposition"] == "DOWNGRADED"
          and downgraded["record"]["time_domain"] == "semantic_seconds"
          and downgraded["record"]["refinement_eligibility"] == "NOT_ELIGIBLE"
          and downgraded["record"]["original_claim"]["time_domain"] == "source_pts",
          f"downgrades={downgraded['downgrades']}")

    # observation-group idempotency identity (Stage-attempt idempotency key)
    inputs = ["d1", "d2"]
    k1 = observation_group_key("deterministic_tool", "inv1", "cfg", inputs, stage_idempotency_key="run-A")
    k2 = observation_group_key("deterministic_tool", "inv1", "cfg", inputs, stage_idempotency_key="run-B")
    k3 = observation_group_key("deterministic_tool", "inv1", "cfg", inputs, stage_idempotency_key="run-A")
    check("FR-05.group_key_binds_stage_attempt_idempotency_identity",
          k1 != k2 and k1 == k3, f"k1={k1[:12]} k2={k2[:12]}")
    check("FR-05.group_key_declared_nowhere_in_the_record",
          "stage_idempotency_key" not in json.dumps(admitted["record"])
          and "stage_idempotency_key" not in json.dumps(
              validate_candidate(dict(base_raw), stage_idempotency_key="run-A")["record"]),
          "never persisted into A.1")
    # malformed container forms are total (never raise)
    for bad in ({"a": 1}, [1, 2, {"b": 3}], {1, 2}, b"\x00\x01", object(), None):
        try:
            observation_group_key("deterministic_tool", "inv", "cfg", bad)
            total = True
        except Exception:  # noqa: BLE001
            total = False
        check(f"FR-05.group_key_total_for_{type(bad).__name__}", total, repr(bad)[:40])
    k_iter = observation_group_key("deterministic_tool", "inv", "cfg",
                                   ({"b": 2, "a": 1}, [1, 2]))
    k_iter2 = observation_group_key("deterministic_tool", "inv", "cfg",
                                    ({"a": 1, "b": 2}, [1, 2]))
    check("FR-05.group_key_canonical_across_mapping_order", k_iter == k_iter2, "order-insensitive")

    # ------------------------------------------------------------------ FR-11 / FR-13
    with tempfile.TemporaryDirectory(prefix="certA-fr11-") as d:
        fx, ref = honest_refinement(d)
        rid = ref["refinement_id"]
        syn = EditorialDecision("dec1", "SYNTHETIC_HUMAN", "fixture:editor", rid, 1, "ACCEPT",
                                "structural", ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
        syn_plan = EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                                    pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                                    source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
        check("FR-11.synthetic_plan_never_real_or_export_authorized",
              syn_plan.real_authority_eligible is False and syn_plan.export_eligible is False,
              f"scope={syn_plan.plan_scope}")
        d0 = syn_plan.digest
        rec = syn_plan.to_record()
        rec["placements"].append("p99")
        rec["pinned_refinements"][rid]["end_ticks"] = 999999
        rec["source_revision_ids"].append("injected")
        rec["plan_scope"] = "REAL"
        check("FR-11.post_construction_mutation_cannot_alter_prior_revision",
              syn_plan.digest == d0 and syn_plan.to_record()["plan_scope"] == "SYNTHETIC_FIXTURE"
              and syn_plan.to_record()["source_revision_ids"] == ["rev"],
              "mutating to_record() output leaves the frozen revision unchanged")
        try:
            syn_plan.pinned_refinements[rid]["end_ticks"] = 1
            frozen_violation = True
        except TypeError:
            frozen_violation = False
        check("FR-11.internal_records_are_deep_frozen", frozen_violation is False,
              "MappingProxyType refuses in-place mutation")

        # invalid refinement cannot be pinned (FR-01 -> FR-11 prerequisite)
        fake_ref = dict(ref)
        fake_ref["start_ticks"] = 1
        try:
            EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                             pinned_refinements={rid: fake_ref}, pinned_decisions={rid: syn},
                             source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
            fake_pinned = True
        except ValueError:
            fake_pinned = False
        check("FR-11.non_binding_refinement_cannot_be_pinned", fake_pinned is False,
              "tampered start_ticks breaks byte binding")

        # refinement key must equal refinement_id
        try:
            EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                             pinned_refinements={"other": ref}, pinned_decisions={rid: syn},
                             source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
            key_mismatch = True
        except ValueError:
            key_mismatch = False
        check("FR-11.refinement_key_must_equal_refinement_id", key_mismatch is False, "")

        # decision must be decided on its pinned refinement
        other_dec = EditorialDecision("dec2", "SYNTHETIC_HUMAN", "fixture:editor", "other", 1,
                                      "ACCEPT", "structural", [], fixture_scope="SYNTHETIC_FIXTURE")
        try:
            EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                             pinned_refinements={rid: ref}, pinned_decisions={rid: other_dec},
                             source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
            dec_mismatch = True
        except ValueError:
            dec_mismatch = False
        check("FR-11.decision_must_be_decided_on_pinned_refinement", dec_mismatch is False, "")

        # model/tool principal can never decide
        try:
            EditorialDecision("dec3", "model", "m", rid, 1, "ACCEPT", "x", [])
            model_decided = True
        except ModelToolPrincipalError:
            model_decided = False
        check("FR-11.model_or_tool_principal_cannot_decide", model_decided is False, "")

        # supersession identity
        rev2 = new_revision(syn_plan, placements=[pl("p1", "V1", 0, 100)],
                            pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                            source_revision_ids=["rev"])
        check("FR-11.new_revision_supersedes_prior_digest",
              rev2.plan_revision == 2 and rev2.supersedes == syn_plan.digest
              and tuple(rev2.derived_from_refs) == (syn_plan.digest,),
              f"rev={rev2.plan_revision} supersedes={rev2.supersedes[:12]}")
        try:
            EditPlanRevision("PLAN", 2, placements=[pl("p1", "V1", 0, 100)],
                             pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                             source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE",
                             supersedes="not-a-digest")
            bad_super = True
        except ValueError:
            bad_super = False
        check("FR-11.non_digest_supersession_refused", bad_super is False, "supersedes='not-a-digest'")
        try:
            EditPlanRevision("PLAN", 2, placements=[pl("p1", "V1", 0, 100)],
                             pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                             source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE",
                             supersedes="a" * 64, prior_revision=syn_plan)
            prior_mismatch = True
        except ValueError:
            prior_mismatch = False
        check("FR-11.supersedes_must_equal_prior_revision_digest", prior_mismatch is False, "")

        # REAL scope requires a real, listed source revision
        real_human = EditorialDecision("dec4", "human", "reviewer-1", rid, 1, "ACCEPT",
                                       "editorial", ["keep"])
        note("FR-11.real_human_decision_self_declared_real_authority",
             f"real_authority_eligible={real_human.real_authority_eligible}")
        try:
            EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                             pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                             source_revision_ids=["rev"], plan_scope="REAL")
            real_plan_synthetic_principal = True
        except ValueError:
            real_plan_synthetic_principal = False
        check("FR-11.real_plan_cannot_pin_synthetic_principal",
              real_plan_synthetic_principal is False, "")
        try:
            EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                             pinned_refinements={rid: ref}, pinned_decisions={rid: real_human},
                             source_revision_ids=[], plan_scope="REAL")
            missing_source_link = True
        except ValueError:
            missing_source_link = False
        check("FR-11.real_plan_requires_listed_source_revision",
              missing_source_link is False, "empty source_revision_ids")
        try:
            EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                             pinned_refinements={rid: ref}, pinned_decisions={rid: real_human},
                             source_revision_ids=["other"], plan_scope="REAL")
            mismatch_source_link = True
        except ValueError:
            mismatch_source_link = False
        check("FR-11.real_plan_rejects_mismatched_source_revision",
              mismatch_source_link is False, "declared rev not listed")
        real_plan = EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                                     pinned_refinements={rid: ref}, pinned_decisions={rid: real_human},
                                     source_revision_ids=["rev"], plan_scope="REAL")
        check("FR-11.real_plan_without_policy_ref_not_export_eligible",
              real_plan.real_authority_eligible is True and real_plan.export_eligible is False,
              "scope REAL alone is not export authorization")
        with_policy = EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                                       pinned_refinements={rid: ref}, pinned_decisions={rid: real_human},
                                       source_revision_ids=["rev"], plan_scope="REAL",
                                       policy_decision_ref=rid)
        check("FR-11.real_plan_export_requires_resolving_policy_ref",
              with_policy.export_eligible is True,
              "policy_decision_ref resolves to a pinned real-authority decision")
        fixture_prefixed = EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100)],
                                            pinned_refinements={rid: ref}, pinned_decisions={rid: real_human},
                                            source_revision_ids=["rev"], plan_scope="REAL",
                                            policy_decision_ref="fixture:policy")
        check("FR-11.fixture_prefixed_policy_ref_never_export_authorizes",
              fixture_prefixed.export_eligible is False, "fixture: prefix")

    # FR-13 construction invariant (isolated with valid pins)
    with tempfile.TemporaryDirectory(prefix="certA-fr13-") as d:
        fx, ref = honest_refinement(d)
        rid = ref["refinement_id"]
        syn = EditorialDecision("dec1", "SYNTHETIC_HUMAN", "fixture:editor", rid, 1, "ACCEPT",
                                "structural", [], fixture_scope="SYNTHETIC_FIXTURE")
        try:
            EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100), pl("p2", "V1", 50, 150)],
                             pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                             source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
            overlap_rejected = False
        except ValueError as exc:
            overlap_rejected = "overlap" in str(exc)
        check("FR-13.overlapping_same_track_placements_cannot_be_constructed",
              overlap_rejected is True, "EditPlanRevision.__post_init__")
        try:
            EditPlanRevision("PLAN", 1, placements=[pl("p1", "V1", 0, 100), pl("p2", "V1", 50, 150)],
                             pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                             source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
        except ValueError:
            pass
        # adjacent half-open intervals are not overlapping
        adjacent = EditPlanRevision("PLAN", 1,
                                    placements=[pl("p1", "V1", 0, 100), pl("p2", "V1", 100, 200)],
                                    pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                                    source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
        check("FR-13.adjacent_half_open_intervals_accepted",
              len(adjacent.to_record()["placements"]) == 2, "[0,100)+[100,200)")
        # different tracks may overlap
        tracks = EditPlanRevision("PLAN", 1,
                                  placements=[pl("p1", "V1", 0, 100), pl("p2", "V2", 50, 150)],
                                  pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                                  source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
        check("FR-13.different_tracks_may_overlap", len(tracks.to_record()["placements"]) == 2, "")
        # same track, non-comparable domains
        try:
            EditPlanRevision("PLAN", 1,
                             placements=[pl("p1", "V1", 0, 100, did="tlA"), pl("p2", "V1", 50, 150, did="tlB")],
                             pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                             source_revision_ids=["rev"], plan_scope="SYNTHETIC_FIXTURE")
            domain_mixed = True
        except ValueError as exc:
            domain_mixed = "comparable" in str(exc)
        check("FR-13.same_track_different_domain_refused", domain_mixed is True, "")
        # new_revision routes through the same invariant
        try:
            new_revision(adjacent, placements=[pl("p1", "V1", 0, 100), pl("p2", "V1", 50, 150)],
                         pinned_refinements={rid: ref}, pinned_decisions={rid: syn},
                         source_revision_ids=["rev"])
            nr_overlap = False
        except ValueError:
            nr_overlap = True
        check("FR-13.new_revision_enforces_same_invariant", nr_overlap is True, "")
        try:
            validate_placement_set([pl("p1", "V1", 0, 100), pl("p2", "V1", 99, 150)])
            helper_rejected = False
        except ValueError:
            helper_rejected = True
        check("FR-13.helper_and_construction_agree", helper_rejected is True
              and check_no_overlap is not None, "")

    failed = [t for t, ok, _ in RESULTS if not ok]
    print(f"\nTOTAL {len(RESULTS)} probes, {len(RESULTS) - len(failed)} PASS, {len(failed)} FAIL")
    if failed:
        print("FAILED: " + "; ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
