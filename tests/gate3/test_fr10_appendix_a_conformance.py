# tests/gate3/test_schemas.py
import atexit, contextlib, shutil, tempfile, unittest, json, pathlib, subprocess

SCHEMAS = pathlib.Path("schemas/gate3")


@contextlib.contextmanager
def _durable_scratch(name="gate3"):
    """A scratch dir that survives its `with` block.

    FX-2: FR-01 binding authority is re-measured from the named bytes, and the A.13 fixture
    constructs its plan *after* the fixture block closes, so the fixture bytes must outlive it
    (a `TemporaryDirectory` would already be deleted).  Assertions are unchanged.
    """
    d = tempfile.mkdtemp(prefix=f"gate3-{name}-")
    atexit.register(shutil.rmtree, d, ignore_errors=True)
    yield d

REQUIRED = ("ingress_candidate","prerevision","refinement","editorial_decision",
            "presentation_manifest","edit_plan_revision","timeline_placement",
            "mapping_artifact","qc_report","verifier_attestation","fixture_attestation","run_manifest")

# The exact required-key set that distinguishes each schema (load-bearing structure).
EXPECTED_REQUIRED = {
 "ingress_candidate": {"assertion_id","source_revision_id","interval_id","stream_index","time_domain",
   "origin_description","start","end","endpoint_semantics","evidence_assertion_refs",
   "producer_attempt_id","evidence_class","producer_kind","invocation_ref","precision","uncertainty",
   "assertion_status","refinement_eligibility","observation_group_key","binding_eligible"},
 "prerevision": {"record_id","occurrence_ref","revision_resolution"},
 "refinement": {"refinement_id","attempt_id","source_revision_id","source_content_digest","stream_index",
   "evidence_class","time_domain","precision","start_ticks","end_ticks","endpoint_semantics","time_base",
   "method","method_kind","replay_availability","produced_by_gate3_refinement_attempt"},
 "editorial_decision": {"decision_id","principal_kind","principal_ref","decided_on_refinement",
   "decided_on_revision","decision_class","rationale","options_considered"},
 "presentation_manifest": {"shown","order","visible_scores","ordering_policy","tie_break_policy","scores_authority"},
 "edit_plan_revision": {"plan_id","plan_revision","digest","placements","pinned_refinements",
   "pinned_decisions","source_revision_ids","plan_scope"},
 "timeline_placement": {"placement_id","plan_id","plan_revision","source_interval_ref",
   "editorial_decision_ref","track","order_index","timeline_start_ticks","timeline_end_ticks",
   "mapping_artifact_ref","timeline_domain","playback_speed","transition"},
 "mapping_artifact": {"mapping_id","artifact_type","digest","parents","producer_attempt_id","retention",
   "availability","hop","method","mapping_form","validated_sample","residual","reconstruction"},
 "qc_report": {"report_id","artifact_id","qc_scope","edit_qc_status","checks","supporting_evidence_refs"},
 "verifier_attestation": {"attestation_id","subject_assertion_refs","verifier_entry_point_id",
   "verifier_attempt_id","producing_entry_point_ids","named_inputs","named_input_digest",
   "method","configuration_digest","observed_result","agreement","independent_of_producer","NOT_OBSERVED"},
 "fixture_attestation": {"fixture_id","fixture_scope","principal_kind","production_eligible",
   "real_authority_eligible","generated_from_recipe_ref","recipe_digest","oracle_refs","NOT_OBSERVED"},
 "run_manifest": {"run_id","attempt_id","idempotency_key","input_revision_refs","policy_decision_refs",
   "profile_config_digests","tool_runtime_observations","output_artifact_digests","failures"},
}

CANONICAL_DOMAINS = {"semantic_seconds","technical_window","matched_offset","source_pts","source_frame",
                     "proxy_time","timeline_time","rendered_output"}
CANONICAL_STATUS = {"DRAFT","REFINED","REVIEWED","RENDERED","PASS","REVISE","BLOCKED"}
# Canonical vocabularies from the IMMUTABLE contract. A schema may USE these; it may never
# add to them. Enforced separately by test_canonical_vocabularies_are_not_extended.
CANONICAL_VOCABULARIES = {
 "time_domain": CANONICAL_DOMAINS,
 "edit_qc_status": CANONICAL_STATUS,
 "evidence_class": {"MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE"},
 "producer_kind": {"human","deterministic_tool","model","comparison_method"},
 "assertion_status": {"ACTIVE","UNCERTAIN","NOT_OBSERVED","SUPERSEDED"},
 "provider_status": {"SUCCESS","PARTIAL","FAILED","UNSUPPORTED","ESCALATED"},
 "refinement_eligibility": {"ELIGIBLE","NOT_ELIGIBLE","BLOCKED"},
 "method_kind": {"deterministic","model_scored","human_judged"},
 "precision": {"semantic-window","source-pts","source-frame","timeline-rational","rendered-output"},
 "qc_scope": {"technical","editorial"},
}

# Gate-3-LOCAL closed vocabularies DECLARED by Appendix A. Adding a token here is a deliberate
# decision; that is the point of the closed-world check.
G3_LOCAL_TOKENS = {
 "SYNTHETIC_FIXTURE","SYNTHETIC_HUMAN","DETERMINISTIC_TOOL","REAL","NONE",
 "AGREE","DISAGREE","FAIL","NOT_RUN",                     # QC check / verifier agreement results
 "1.0","HARD_CUT","half_open",                            # timeline placement pins
 "RETENTION","presentation",                              # mapping retention / frame ordering
 "mapping_artifact","exact","affine","piecewise","piecewise_segments","frame_list",
 "quantized","identity","unverified",                     # A.8 mapping form / method
 "source_pts_to_frame","frame_to_proxy","proxy_to_timeline","timeline_to_rendered",  # A.8 hops
}

# Cross-gate tokens accepted verbatim from Gate-0/1/2 decision vocabulary.
CROSS_GATE_TOKENS = {"PENDING","ACCEPT","REJECT","MODIFY","ALLOW","DENY","EFFECTIVE","REVOKED","EXPIRED"}


def _schema_tokens(doc):
    """Every string value a schema pins via `const` or `enum`."""
    out, stack = set(), [doc]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if isinstance(node.get("const"), str):
                out.add(node["const"])
            if isinstance(node.get("enum"), list):
                out.update(v for v in node["enum"] if isinstance(v, str))
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return out


class TestSchemas(unittest.TestCase):
    def test_all_twelve_exist_parse_and_close_unknown_fields(self):
        for name in REQUIRED:
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            self.assertIs(doc.get("additionalProperties"), False, f"{name} must set additionalProperties=false")
            self.assertTrue(doc.get("title","").startswith("gate3."), f"{name} needs a gate3.* title")

    def test_required_key_sets_are_exact(self):
        for name, keys in EXPECTED_REQUIRED.items():
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            self.assertEqual(set(doc["required"]), keys, f"{name} required-key set drifted")

    def test_canonical_domain_enum_is_exact_and_not_extended(self):
        doc = json.loads((SCHEMAS / "ingress_candidate.json").read_text())
        self.assertEqual(set(doc["properties"]["time_domain"]["enum"]), CANONICAL_DOMAINS)

    def test_edit_qc_status_uses_canonical_values_only(self):
        doc = json.loads((SCHEMAS / "qc_report.json").read_text())
        enum = set(doc["properties"]["edit_qc_status"]["enum"])
        self.assertEqual(enum, CANONICAL_STATUS)
        self.assertNotIn("NOT_OBSERVED", enum)   # availability marker, not a status value

    def test_verifier_attestation_requires_computed_independence_fields(self):
        doc = json.loads((SCHEMAS / "verifier_attestation.json").read_text())
        self.assertIn("agreement", doc["required"])
        self.assertIn("independent_of_producer", doc["required"])
        self.assertIn("producing_entry_point_ids", doc["required"])

    def test_fixture_attestation_bars_real_authority(self):
        doc = json.loads((SCHEMAS / "fixture_attestation.json").read_text())
        self.assertEqual(doc["properties"]["fixture_scope"]["const"], "SYNTHETIC_FIXTURE")
        self.assertIs(doc["properties"]["production_eligible"]["const"], False)
        self.assertIs(doc["properties"]["real_authority_eligible"]["const"], False)

    def test_ingress_cannot_be_binding_eligible(self):
        doc = json.loads((SCHEMAS / "ingress_candidate.json").read_text())
        self.assertIs(doc["properties"]["binding_eligible"]["const"], False)

    def test_refinement_is_the_only_binding_eligible_producer_shape(self):
        doc = json.loads((SCHEMAS / "refinement.json").read_text())
        self.assertEqual(doc["properties"]["evidence_class"]["const"], "MEASURED")
        self.assertEqual(set(doc["properties"]["time_domain"]["enum"]), {"source_pts","source_frame"})
        self.assertIs(doc["properties"]["produced_by_gate3_refinement_attempt"]["const"], True)

    def test_timeline_placement_pins_initial_scope(self):
        doc = json.loads((SCHEMAS / "timeline_placement.json").read_text())
        self.assertEqual(doc["properties"]["playback_speed"]["const"], "1.0")
        self.assertEqual(doc["properties"]["transition"]["const"], "HARD_CUT")

    def test_no_placeholder_text_in_any_schema(self):
        for name in REQUIRED:
            text = (SCHEMAS / f"{name}.json").read_text()
            for bad in ("TBD","TODO","FIXME"):
                self.assertNotIn(bad, text)

    def test_editorial_options_considered_is_array_of_strings(self):
        doc = json.loads((SCHEMAS / "editorial_decision.json").read_text())
        self.assertEqual(doc["properties"]["options_considered"]["items"], {"type": "string"})

    def test_qc_technical_pass_conditionally_requires_an_attestation_ref(self):
        doc = json.loads((SCHEMAS / "qc_report.json").read_text())
        # BLK-2: A.9's `required` is a JSON ARRAY (Python list). Compare set to set so the
        # check is order-insensitive but type-consistent; comparing a list to a set can never
        # succeed. The same rule applies to every order-insensitive required-key check below.
        self.assertEqual(set(doc["required"]), set(EXPECTED_REQUIRED["qc_report"]))
        # A real JSON-Schema conditional -- NOT a prose string in a `const`.
        then_required = set()
        for clause in doc.get("allOf", []):
            cond = clause.get("if", {}).get("properties", {}).get("edit_qc_status", {})
            if cond.get("const") == "PASS":
                then_required |= set(clause["then"]["required"])
        self.assertEqual(then_required, {"verifier_attestation_ref"})
        # ...and the runtime consumer agrees.
        from gate3.qc import QCReport
        unverified = QCReport("qa", artifact_id="a", qc_scope="technical",
                              checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}])
        self.assertNotEqual(unverified.status, "PASS")

    def test_ingress_conditional_requirements_follow_canonical_contracts_section_4(self):
        doc = json.loads((SCHEMAS / "ingress_candidate.json").read_text())
        self.assertIn("stream_index", doc["required"])
        by_domain = {}
        for clause in doc.get("allOf", []):
            domains = clause.get("if", {}).get("properties", {}).get("time_domain", {}).get("enum")
            if domains:
                by_domain[frozenset(domains)] = set(clause["then"]["required"])
        self.assertEqual(by_domain.get(frozenset({"source_pts", "source_frame"})),
                         {"time_base_or_rate"})
        self.assertEqual(by_domain.get(frozenset({"proxy_time", "timeline_time", "rendered_output"})),
                         {"mapping_artifact_ref"})

    def test_no_gate3_schema_invents_a_token(self):
        allowed = (set().union(*CANONICAL_VOCABULARIES.values())
                   | G3_LOCAL_TOKENS | CROSS_GATE_TOKENS)
        for name in REQUIRED:
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            for token in _schema_tokens(doc):
                self.assertIn(token, allowed, f"{name} invents token {token!r}")

    def test_canonical_vocabularies_are_not_extended_or_contradicted(self):
        for name in REQUIRED:
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            for field, canonical in CANONICAL_VOCABULARIES.items():
                node = doc.get("properties", {}).get(field)
                if isinstance(node, dict) and "enum" in node:
                    extra = set(node["enum"]) - canonical
                    self.assertFalse(extra, f"{name}.{field} extends canonical vocabulary: {sorted(extra)}")

    def test_representative_RUNTIME_records_conform_to_their_schemas(self):
        # Section 12F: schema/task agreement is proved with REPRESENTATIVE RUNTIME OUTPUTS,
        # not merely by parsing the schema files. Each producer below is an earlier task.
        from gate3.schema_subset import validate as v
        from gate3.ingress import validate_candidate
        from gate3.refinement import refine
        from gate3.mapping import HOP_TIMELINE_TO_RENDERED, MappingArtifact
        from gate3.placement import TimelinePlacement
        from gate3.qc import QCReport
        from gate3.rational import TimeBase
        from gate3.pts import PtsTable
        from gate3.timeline import TimelineDomain
        from gate3.fixturegen import generate_fixture
        from gate3.container import parse_iso_bmff_timing

        def schema(name):
            return json.loads((SCHEMAS / f"{name}.json").read_text())

        admitted = validate_candidate({
            "assertion_id": "a1", "source_revision_id": "rev1", "interval_id": "iv1",
            "stream_index": 0, "time_domain": "source_pts", "start": 0, "end": 50,
            "origin_description": "fixture", "endpoint_semantics": "half_open",
            "evidence_class": "MEASURED", "evidence_assertion_refs": [],
            "producer_attempt_id": "att_up", "producer_kind": "deterministic_tool",
            "invocation_ref": "inv1", "precision": "source-pts", "uncertainty": "unknown",
            "assertion_status": "ACTIVE", "refinement_eligibility": "ELIGIBLE",
            "time_base_or_rate": {"num": 1, "den": 25}})["record"]
        # R-12 root correction: the fixture is built from REAL named bytes so the record is a
        # genuinely representative runtime output (FR-01/T8). No assertion in this module changed;
        # only this construction did. See root/R-12-a13-fixture-consistency.md.
        with _durable_scratch("a13") as _a13d:
            _a13fx = generate_fixture("cfr_4s_shape", _a13d, out_name="a13.mp4")
            _a13m = parse_iso_bmff_timing(_a13fx["path"])
            table = PtsTable(TimeBase(1, _a13m["media_timescale"]), _a13m["pts_ticks"])
            refinement = refine(table, (0, 50), attempt_id="att", tool_identity={"name": "t"},
                                time_domain="source_pts", precision="source-pts",
                                source_revision_id="rev1", source_content_digest=_a13fx["sha256"],
                                stream_index=0, container_path=_a13fx["path"])
        mapping = MappingArtifact(
            mapping_id="m1", artifact_type="mapping_artifact", digest="d", parents=["p1"],
            retention="RETENTION", availability="presentation", hop=HOP_TIMELINE_TO_RENDERED,
            method="identity", params={}, validated_sample=(0,), residual=0,
            producer_attempt_id="att").to_record()
        placement = TimelinePlacement(
            "p1", "PLAN_1", 1, source_interval_ref="ref_1", editorial_decision_ref="d1",
            track="V1", order_index=1, timeline_start_ticks=0, timeline_end_ticks=100,
            mapping_artifact_ref="map1",
            timeline_domain=TimelineDomain("tlA", TimeBase(1, 1000))).to_record()
        qc = QCReport("q1", artifact_id="a1", qc_scope="technical",
                      checks=[{"check": "T1", "result": "PASS",
                               "evidence_class": "MEASURED"}]).to_record()
        # M9: A.2 / A.4 / A.6 now have REAL runtime producers. Validate their actual projections
        # against the real schema files rather than a handwritten stand-in record.
        from gate3.editorial import EditorialDecision
        from gate3.plan import EditPlanRevision
        from gate3.prerevision import PreRevisionRecord
        prerevision = PreRevisionRecord("pr1", occurrence_ref="drive://x").to_record()
        # R-12 root correction: pin keys and decided_on_refinement are derived from the produced
        # record so the fixture is link-consistent with FR-11's exact-cross-link requirement.
        # No assertion in this module changed; only this construction did.
        _a13rid = refinement["refinement_id"]
        decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", _a13rid, 1,
                                     "ACCEPT", "structural conformance", ["keep"],
                                     fixture_scope="SYNTHETIC_FIXTURE")
        editorial = decision.to_record()
        edit_plan = EditPlanRevision(
            "PLAN_1", 1, placements=["p1"],
            pinned_refinements={_a13rid: dict(refinement)},
            pinned_decisions={_a13rid: decision},
            source_revision_ids=["rev1"], plan_scope="SYNTHETIC_FIXTURE",
            pinned_evidence_digests={_a13rid: refinement["evidence_digest"]}).to_record()
        for name, record in (("ingress_candidate", admitted), ("refinement", refinement),
                             ("mapping_artifact", mapping), ("timeline_placement", placement),
                             ("qc_report", qc), ("prerevision", prerevision),
                             ("editorial_decision", editorial), ("edit_plan_revision", edit_plan)):
            with self.subTest(schema=name, record=record):
                self.assertEqual(v(record, schema(name)), [])

    def test_producers_refuse_to_emit_a_record_their_own_schema_rejects(self):
        # M9 section 5.4: where a producer owns a schema-constrained value, enforce it at the
        # producer instead of relying on a later schema test.
        from gate3.prerevision import PreRevisionRecord
        with self.assertRaises(ValueError):
            PreRevisionRecord("pr1", occurrence_ref="x", revision_resolution="RESOLVED").to_record()

    def test_schemas_are_pure_data_no_executable_content(self):
        for name in REQUIRED:
            subprocess.run(["python3","-c","import json,sys;json.load(open(sys.argv[1]))",
                            str(SCHEMAS / f"{name}.json")], check=True)

if __name__ == "__main__":
    unittest.main()


# ===========================================================================
# FR-10 RED additions — Lane R10-fr10-schema-conformance
# Run: run-20260914-gate3-selected-implementation-v1
# Base SHA: 1ef3d1c81d42cb9a1600b5b77bac6c758be12331
#
# Everything ABOVE this banner is lines 8132-8406 of
#   docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md
# extracted verbatim (the body of the ```python fence opened at 8131 and
# closed at 8407). It is NOT edited; A.13's 18 assertions are intact. Its
# `if __name__ == "__main__": unittest.main()` trailer therefore sits
# mid-module and is inert under `python3 -m unittest` (the lane command).
#
# Why this section exists: A.13 is necessary but NOT sufficient. It compares
# only (a) top-level `required` key sets, (b) top-level token vocabularies and
# (c) a handful of `const` pins. It is blind to every NESTED record-shape and
# keyword discrepancy. L04 measured 37 atomic discrepancies across 9 of the 12
# schema files; A.13 passes 17/18 today. This section carries the matrix:
#   * positive restoration matrix  — authority-admitted payloads the current
#     schemas reject (7 cases, one per affected schema);
#   * negative conformance matrix  — authority-invalid payloads the current
#     validator falsely accepts (nested required/extra/enum/conditional/
#     minLength cases);
#   * cross-cutting capability     — `minItems` (A.8 `parents`);
#   * canonical-vocabulary closure — A.13's own checks plus the explicit
#     "NOT_OBSERVED is not an edit_qc_status value" assertion.
#
# Authority: Appendix A lines 7761-8127 (A.1-A.12 bodies) and A.13 lines
# 8129-8407, read at the lane's exact base SHA. Do not soften any assertion.
# ===========================================================================

from gate3.schema_subset import validate


def _schema(name):
    """Load one frozen schema document from schemas/gate3/<name>.json."""
    return json.loads((SCHEMAS / f"{name}.json").read_text())


# --- Payload builders ------------------------------------------------------
# Each builder returns a minimal record that the corresponding Appendix-A body
# ADMITS. Overrides inject exactly one authority-relevant delta so the
# positive/negative cases differ only by the construct under test.

def _ingress(**over):
    payload = {
        "assertion_id": "a1", "source_revision_id": "rev1", "interval_id": "iv1",
        "stream_index": 0, "time_domain": "source_pts",
        "origin_description": "fixture", "start": 0, "end": 50,
        "endpoint_semantics": "half_open", "evidence_assertion_refs": [],
        "producer_attempt_id": "att_up", "evidence_class": "MEASURED",
        "producer_kind": "deterministic_tool", "invocation_ref": "inv1",
        "precision": "source-pts", "uncertainty": "unknown",
        "assertion_status": "ACTIVE", "refinement_eligibility": "ELIGIBLE",
        "observation_group_key": "grp1", "binding_eligible": False,
        "time_base_or_rate": {"num": 1, "den": 25},
        "invocation_provenance": {"method_kind": "deterministic", "tool": "ffprobe",
                                  "derivation": "enumerate_presentation_order",
                                  "config_digest": "cd1"},
    }
    payload.update(over)
    return payload


def _refinement(**over):
    payload = {
        "refinement_id": "r1", "attempt_id": "att", "source_revision_id": "rev1",
        "source_content_digest": "d1", "stream_index": 0,
        "evidence_class": "MEASURED", "time_domain": "source_pts",
        "precision": "source-pts", "start_ticks": 0, "end_ticks": 50,
        "endpoint_semantics": "half_open", "time_base": {"num": 1, "den": 25},
        "method": {"tool": {"name": "t"}, "derivation": "enumerate",
                   "retained_enumeration": True},
        "method_kind": "deterministic", "replay_availability": "replayable",
        "produced_by_gate3_refinement_attempt": True,
    }
    payload.update(over)
    return payload


def _editorial(**over):
    payload = {
        "decision_id": "d1", "principal_kind": "SYNTHETIC_HUMAN",
        "principal_ref": "fixture:editor", "decided_on_refinement": "ref_1",
        "decided_on_revision": 1, "decision_class": "ACCEPT",
        "rationale": "structural conformance", "options_considered": ["keep"],
    }
    payload.update(over)
    return payload


def _plan(**over):
    payload = {
        "plan_id": "PLAN_1", "plan_revision": 1, "digest": "dg1",
        "placements": ["p1"], "pinned_refinements": {}, "pinned_decisions": {},
        "source_revision_ids": ["rev1"], "plan_scope": "SYNTHETIC_FIXTURE",
    }
    payload.update(over)
    return payload


def _mapping(**over):
    payload = {
        "mapping_id": "m1", "artifact_type": "mapping_artifact", "digest": "d1",
        "parents": ["p1"], "producer_attempt_id": "att", "retention": "RETENTION",
        "availability": "presentation", "hop": "timeline_to_rendered",
        "method": "identity", "mapping_form": "affine", "validated_sample": [0],
        "residual": 0, "reconstruction": True,
    }
    payload.update(over)
    return payload


def _qc(**over):
    payload = {
        "report_id": "q1", "artifact_id": "a1", "qc_scope": "editorial",
        "edit_qc_status": "REVIEWED",
        "checks": [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
        "supporting_evidence_refs": [],
    }
    payload.update(over)
    return payload


def _attestation(**over):
    payload = {
        "attestation_id": "va1", "subject_assertion_refs": ["a1"],
        "verifier_entry_point_id": "vp1", "verifier_attempt_id": "vatt",
        "producing_entry_point_ids": ["pp1"], "named_inputs": ["fx1"],
        "named_input_digest": "nd1", "method": "recompute",
        "configuration_digest": "cd1", "observed_result": {"ok": True},
        "agreement": "AGREE", "independent_of_producer": True, "NOT_OBSERVED": [],
    }
    payload.update(over)
    return payload


def _presentation(**over):
    payload = {
        "shown": ["r1"], "order": ["r1"], "visible_scores": {},
        "ordering_policy": "rank_desc", "tie_break_policy": "refinement_id_asc",
        "scores_authority": "NONE",
    }
    payload.update(over)
    return payload


def _placement(**over):
    payload = {
        "placement_id": "p1", "plan_id": "PLAN_1", "plan_revision": 1,
        "source_interval_ref": "ref_1", "editorial_decision_ref": "d1",
        "track": "V1", "order_index": 1, "timeline_start_ticks": 0,
        "timeline_end_ticks": 100, "mapping_artifact_ref": "map1",
        "timeline_domain": {"domain_id": "tlA", "time_base": {"num": 1, "den": 1000}},
        "playback_speed": "1.0", "transition": "HARD_CUT",
    }
    payload.update(over)
    return payload


# --- 1. Positive restoration matrix ---------------------------------------
# Appendix A admits each payload; the current schemas reject it. Observed RED
# today: `additional property ... not admitted`. After the FR-10 phase-1
# verbatim restoration these must validate to [].

class TestFr10PositiveRestorationMatrix(unittest.TestCase):
    """Authority-admitted records the CURRENT schemas reject (false rejects)."""

    def test_A1_ingress_admits_invocation_provenance_rank_and_score(self):
        # A.1 lines 7830-7831: invocation_provenance.rank {"type":["integer","null"]},
        # .score {"type":["number","null"]}. Design section 6 requires provider
        # rank/score to be preserved as invocation-scoped provenance.
        payload = _ingress(invocation_provenance={
            "method_kind": "deterministic", "tool": "twelvelabs",
            "derivation": "provider_rank", "config_digest": "cd1",
            "rank": 1, "score": 0.9})
        self.assertEqual(validate(payload, _schema("ingress_candidate")), [],
                         "A.1 admits invocation_provenance.rank/score; current schema rejects them")

    def test_A3_refinement_admits_supersedes_and_superseded_by(self):
        # A.3 line 7893: supersedes {"type":"string"}, superseded_by {"type":"string"}.
        payload = _refinement(supersedes="r0", superseded_by="r2")
        self.assertEqual(validate(payload, _schema("refinement")), [],
                         "A.3 admits supersession identity; current schema rejects it")

    def test_A4_editorial_decision_admits_supersession_and_wall_clock(self):
        # A.4 lines 7918-7919: decision_wall_clock_utc, supersedes, superseded_by.
        payload = _editorial(decision_wall_clock_utc="2026-09-14T00:00:00Z",
                             supersedes="d0", superseded_by="d2")
        self.assertEqual(validate(payload, _schema("editorial_decision")), [],
                         "A.4 admits supersession identity and wall clock; current schema rejects them")

    def test_A6_edit_plan_revision_admits_producer_and_policy_refs(self):
        # A.6 line 7962: producer_attempt_ref, policy_decision_ref.
        payload = _plan(producer_attempt_ref="att1", policy_decision_ref="pol1")
        self.assertEqual(validate(payload, _schema("edit_plan_revision")), [],
                         "A.6 admits producer/policy provenance refs; current schema rejects them")

    def test_A8_mapping_artifact_admits_params_domains_and_digest_algorithm(self):
        # A.8 lines 8006, 8014, 8019-8021: digest_algorithm, params,
        # parent_artifact_digest, from_domain, to_domain (canonical time_domain enum).
        payload = _mapping(digest_algorithm="sha1", params={},
                           parent_artifact_digest="pd1",
                           from_domain="timeline_time", to_domain="rendered_output")
        self.assertEqual(validate(payload, _schema("mapping_artifact")), [],
                         "A.8 admits mapping comparability metadata; current schema rejects it")

    def test_A9_qc_report_admits_render_artifact_ref(self):
        # A.9 line 8044: render_artifact_ref {"type":"string"}.
        payload = _qc(render_artifact_ref="rend1")
        self.assertEqual(validate(payload, _schema("qc_report")), [],
                         "A.9 admits render_artifact_ref; current schema rejects it")

    def test_A10_verifier_attestation_admits_residual_and_tool_runtime_identity(self):
        # A.10 lines 8078-8079: residual, tool_and_runtime_identity.
        payload = _attestation(residual=0,
                               tool_and_runtime_identity={"tool": "ffprobe",
                                                          "runtime": "cpython-3.14.7"})
        self.assertEqual(validate(payload, _schema("verifier_attestation")), [],
                         "A.10 admits residual/tool_and_runtime_identity; current schema rejects them")

    # The remaining five schema files are already conformant for every
    # authority-admitted payload, so they carry no RED case. They are asserted
    # positively here as ALREADY_PASSES guards so the matrix covers all twelve.

    def test_A2_prerevision_authority_shaped_payload_is_admitted(self):
        payload = {"record_id": "pr1", "occurrence_ref": "drive://x",
                   "revision_resolution": "PENDING"}
        self.assertEqual(validate(payload, _schema("prerevision")), [])

    def test_A11_fixture_attestation_authority_shaped_payload_is_admitted(self):
        payload = {"fixture_id": "fx1", "fixture_scope": "SYNTHETIC_FIXTURE",
                   "principal_kind": "SYNTHETIC_HUMAN", "production_eligible": False,
                   "real_authority_eligible": False,
                   "generated_from_recipe_ref": "rec1", "recipe_digest": "rd1",
                   "oracle_refs": [], "NOT_OBSERVED": []}
        self.assertEqual(validate(payload, _schema("fixture_attestation")), [])

    def test_A12_run_manifest_authority_shaped_payload_is_admitted(self):
        payload = {"run_id": "run1", "attempt_id": "att1", "idempotency_key": "ik1",
                   "input_revision_refs": [], "policy_decision_refs": [],
                   "profile_config_digests": [], "tool_runtime_observations": {},
                   "output_artifact_digests": [], "failures": []}
        self.assertEqual(validate(payload, _schema("run_manifest")), [])


# --- 2. Negative conformance matrix ---------------------------------------
# Appendix A rejects each payload; the current validator returns [] today.
# Classes covered: nested missing required, nested extra field, invalid
# vocabulary token, conditional/nested-shape violation, empty-string guards.

class TestFr10NegativeConformanceMatrix(unittest.TestCase):
    """Authority-invalid records the CURRENT validator falsely accepts."""

    # --- A.3 refinement (nested method / time_base / frame_ordinal_basis) ---

    def test_A3_refinement_method_requires_tool_derivation_retained_enumeration(self):
        # A.3 lines 7883-7886: method is a CLOSED object requiring all three.
        payload = _refinement(method={})
        self.assertTrue(validate(payload, _schema("refinement")),
                        "A.3 requires method.{tool,derivation,retained_enumeration}; empty method was admitted")

    def test_A3_refinement_method_missing_retained_enumeration(self):
        payload = _refinement(method={"tool": {"name": "t"}, "derivation": "enumerate"})
        self.assertTrue(validate(payload, _schema("refinement")),
                        "A.3 requires method.retained_enumeration; its absence was admitted")

    def test_A3_refinement_method_closes_unknown_fields(self):
        payload = _refinement(method={"tool": {}, "derivation": "enumerate",
                                      "retained_enumeration": True, "zzz": 1})
        self.assertTrue(validate(payload, _schema("refinement")),
                        "A.3 method sets additionalProperties=false; extra key was admitted")

    def test_A3_refinement_time_base_requires_num_and_den(self):
        payload = _refinement(time_base={})
        self.assertTrue(validate(payload, _schema("refinement")),
                        "A.3 requires time_base.{num,den}; empty time_base was admitted")

    def test_A3_refinement_time_base_closes_unknown_fields(self):
        payload = _refinement(time_base={"num": 1, "den": 25, "zzz": 1})
        self.assertTrue(validate(payload, _schema("refinement")),
                        "A.3 time_base sets additionalProperties=false; extra key was admitted")

    def test_A3_frame_ordinal_basis_pins_T2_presentation_and_RETENTION(self):
        # A.3 lines 7887-7888 + frozen invariant T2: ordering const "presentation",
        # dedupe_policy const "RETENTION". Decode order must never masquerade.
        payload = _refinement(time_domain="source_frame", precision="source-frame",
                              frame_ordinal_basis={"ordering": "decode_order",
                                                   "dedupe_policy": "DROP_DUPLICATES"})
        self.assertTrue(validate(payload, _schema("refinement")),
                        "A.3 pins frame_ordinal_basis ordering/dedupe_policy; invalid vocabulary was admitted")

    # --- A.7 timeline_placement (nested timeline_domain + minLength guards) ---

    def test_A7_timeline_domain_requires_domain_id_and_time_base(self):
        payload = _placement(timeline_domain={})
        self.assertTrue(validate(payload, _schema("timeline_placement")),
                        "A.7 requires timeline_domain.{domain_id,time_base}; empty object was admitted")

    def test_A7_timeline_domain_time_base_requires_num_and_den(self):
        payload = _placement(timeline_domain={"domain_id": "tlA", "time_base": {}})
        self.assertTrue(validate(payload, _schema("timeline_placement")),
                        "A.7 requires timeline_domain.time_base.{num,den}; empty time_base was admitted")

    def test_A7_timeline_domain_closes_unknown_fields(self):
        payload = _placement(timeline_domain={"domain_id": "tlA",
                                              "time_base": {"num": 1, "den": 1000},
                                              "zzz": 1})
        self.assertTrue(validate(payload, _schema("timeline_placement")),
                        "A.7 timeline_domain sets additionalProperties=false; extra key was admitted")

    def test_A7_source_interval_ref_is_nonempty(self):
        payload = _placement(source_interval_ref="")
        self.assertTrue(validate(payload, _schema("timeline_placement")),
                        "A.7 sets source_interval_ref minLength 1; empty string was admitted")

    def test_A7_editorial_decision_ref_is_nonempty(self):
        payload = _placement(editorial_decision_ref="")
        self.assertTrue(validate(payload, _schema("timeline_placement")),
                        "A.7 sets editorial_decision_ref minLength 1; empty string was admitted")

    def test_A7_mapping_artifact_ref_is_nonempty(self):
        payload = _placement(mapping_artifact_ref="")
        self.assertTrue(validate(payload, _schema("timeline_placement")),
                        "A.7 sets mapping_artifact_ref minLength 1; empty string was admitted")

    # --- A.9 qc_report (per-check closed record + closed result vocabulary) ---

    def test_A9_qc_check_result_uses_closed_vocabulary(self):
        # A.9 lines 8037-8041: result enum PASS|FAIL|NOT_RUN.
        payload = _qc(checks=[{"check": "T1", "result": "TOTALLY_BOGUS",
                               "evidence_class": "MEASURED"}])
        self.assertTrue(validate(payload, _schema("qc_report")),
                        "A.9 closes checks[].result to PASS|FAIL|NOT_RUN; bogus token was admitted")

    def test_A9_qc_check_requires_check_result_evidence_class(self):
        payload = _qc(checks=[{}])
        self.assertTrue(validate(payload, _schema("qc_report")),
                        "A.9 requires checks[].{check,result,evidence_class}; empty check was admitted")

    def test_A9_qc_check_missing_evidence_class(self):
        payload = _qc(checks=[{"check": "T1", "result": "PASS"}])
        self.assertTrue(validate(payload, _schema("qc_report")),
                        "A.9 requires checks[].evidence_class; its absence was admitted")

    def test_A9_qc_check_missing_result(self):
        payload = _qc(checks=[{"check": "T1", "evidence_class": "MEASURED"}])
        self.assertTrue(validate(payload, _schema("qc_report")),
                        "A.9 requires checks[].result; its absence was admitted")

    def test_A9_qc_check_item_closes_unknown_fields(self):
        payload = _qc(checks=[{"check": "T1", "result": "PASS",
                               "evidence_class": "MEASURED", "extra": 1}])
        self.assertTrue(validate(payload, _schema("qc_report")),
                        "A.9 checks[] items set additionalProperties=false; extra key was admitted")

    # --- A.8 mapping_artifact (minItems / minLength identity guards) ---

    def test_A8_mapping_parents_requires_at_least_one_parent(self):
        # A.8 line 8007: parents minItems 1. ALSO a validator capability gap:
        # schema_subset.py has no `minItems` branch (see capability tests).
        payload = _mapping(parents=[])
        self.assertTrue(validate(payload, _schema("mapping_artifact")),
                        "A.8 sets parents minItems 1; empty parents array was admitted")

    def test_A8_mapping_digest_is_nonempty(self):
        payload = _mapping(digest="")
        self.assertTrue(validate(payload, _schema("mapping_artifact")),
                        "A.8 sets digest minLength 1; empty string was admitted")

    def test_A8_mapping_retention_is_nonempty(self):
        payload = _mapping(retention="")
        self.assertTrue(validate(payload, _schema("mapping_artifact")),
                        "A.8 sets retention minLength 1; empty string was admitted")

    def test_A8_mapping_availability_is_nonempty(self):
        payload = _mapping(availability="")
        self.assertTrue(validate(payload, _schema("mapping_artifact")),
                        "A.8 sets availability minLength 1; empty string was admitted")

    def test_A8_mapping_producer_attempt_id_is_nonempty(self):
        payload = _mapping(producer_attempt_id="")
        self.assertTrue(validate(payload, _schema("mapping_artifact")),
                        "A.8 sets producer_attempt_id minLength 1; empty string was admitted")

    # --- A.5 presentation_manifest (nonempty policy guards) ---

    def test_A5_ordering_policy_is_nonempty(self):
        payload = _presentation(ordering_policy="")
        self.assertTrue(validate(payload, _schema("presentation_manifest")),
                        "A.5 sets ordering_policy minLength 1; empty string was admitted")

    def test_A5_tie_break_policy_is_nonempty(self):
        payload = _presentation(tie_break_policy="")
        self.assertTrue(validate(payload, _schema("presentation_manifest")),
                        "A.5 sets tie_break_policy minLength 1; empty string was admitted")

    # --- A.10 verifier_attestation (nonempty attempt identity guard) ---

    def test_A10_verifier_attempt_id_is_nonempty(self):
        payload = _attestation(verifier_attempt_id="")
        self.assertTrue(validate(payload, _schema("verifier_attestation")),
                        "A.10 sets verifier_attempt_id minLength 1; empty string was admitted")


# --- 3. Positive over-tightening guards (ALREADY_PASSES) -------------------

class TestFr10OverTighteningGuards(unittest.TestCase):
    """Authority-admitted shapes that must STAY admitted after restoration."""

    def test_A3_frame_ordinal_basis_valid_T2_shape_is_admitted(self):
        payload = _refinement(time_domain="source_frame", precision="source-frame",
                              frame_ordinal_basis={"ordering": "presentation",
                                                   "dedupe_policy": "RETENTION"})
        self.assertEqual(validate(payload, _schema("refinement")), [])

    def test_A3_frame_ordinal_basis_null_is_admitted_for_source_pts(self):
        # A.3 type ["object","null"]: the source_pts producer emits None.
        payload = _refinement(time_domain="source_pts", precision="source-pts",
                              frame_ordinal_basis=None)
        self.assertEqual(validate(payload, _schema("refinement")), [])


# --- 4. Cross-cutting validator capability RED ----------------------------

class TestFr10CrossCuttingCapability(unittest.TestCase):
    """schema_subset.py must be able to enforce the keywords A.1-A.12 use."""

    def test_schema_subset_enforces_minItems_required_by_A8_parents(self):
        # A.8 line 8007 is the ONLY authority-required keyword outside Task 26's
        # declared validator subset (plan lines 355-361). Without a `minItems`
        # branch the restored A.8 still silently admits parents=[] and FR-10's
        # "required negative matrix fails deterministically" is unmet.
        schema = {"type": "object", "additionalProperties": False,
                  "properties": {"parents": {"type": "array",
                                             "items": {"type": "string"},
                                             "minItems": 1}},
                  "required": ["parents"]}
        self.assertTrue(validate({"parents": []}, schema),
                        "schema_subset.validate must enforce minItems:1 (A.8 mapping_artifact.parents)")


# --- 5. Canonical vocabulary closure --------------------------------------

class TestFr10CanonicalVocabularyClosure(unittest.TestCase):
    """A.13's closure checks plus the explicit NOT_OBSERVED exclusion."""

    def test_not_observed_is_not_an_edit_qc_status_value(self):
        # Authority line 7775 and contract section 3: NOT_OBSERVED is an
        # availability/state marker, never an edit_qc_status value.
        doc = _schema("qc_report")
        enum = set(doc["properties"]["edit_qc_status"]["enum"])
        self.assertEqual(enum, CANONICAL_STATUS)
        self.assertNotIn("NOT_OBSERVED", enum)
        self.assertTrue(validate(_qc(edit_qc_status="NOT_OBSERVED"), doc),
                        "qc_report.edit_qc_status must reject NOT_OBSERVED")

    def test_closed_vocabularies_are_the_canonical_twelve(self):
        # Every schema's `<field>.enum` for a canonical field must be a SUBSET
        # of the frozen vocabulary (A.13 checks this); additionally the
        # canonical vocabularies themselves must not have grown.
        self.assertEqual(CANONICAL_STATUS,
                         {"DRAFT", "REFINED", "REVIEWED", "RENDERED", "PASS", "REVISE", "BLOCKED"})
        self.assertEqual(CANONICAL_DOMAINS,
                         {"semantic_seconds", "technical_window", "matched_offset",
                          "source_pts", "source_frame", "proxy_time", "timeline_time",
                          "rendered_output"})
        for name in REQUIRED:
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            for field, canonical in CANONICAL_VOCABULARIES.items():
                node = doc.get("properties", {}).get(field)
                if isinstance(node, dict) and "enum" in node:
                    self.assertFalse(set(node["enum"]) - canonical,
                                     f"{name}.{field} extends canonical vocabulary")
