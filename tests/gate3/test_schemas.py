# tests/gate3/test_schemas.py
import atexit, contextlib, shutil, tempfile, unittest, json, pathlib, subprocess

SCHEMAS = pathlib.Path("schemas/gate3")


@contextlib.contextmanager
def _durable_scratch(name="gate3"):
    """A scratch dir that survives its `with` block.

    FX-2: FR-01 binding authority is re-measured from the named bytes, and this module's A.13
    fixture constructs its plan *after* the fixture block closes, so the fixture bytes must
    outlive it (a `TemporaryDirectory` would already be deleted).  Assertions are unchanged.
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
