"""R4 (gen2) RED — tail-state schema conformance (BLOCKER-8) and A.6 placements coherence (MAJOR-4).

Lane: R4-tail-schema.  Base SHA: ``6a38c5522ccac6c385bbcd567aa08633c4d94f26``.

Authority for R4-A (tail record shape)
--------------------------------------
``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`` §4 FR-03 (lines 66-70):
Required result "explicit tail marker, measured derivation, uncertainty/assertion state and
measurement references remain distinct from last-frame extent"; **Affected** (line 68)
"``temporal.py``, ``refinement.py``, **refinement schema**/tests".  §4 FR-10 (lines 108-112):
"required/optional fields, vocabularies, conditionals and record shapes match frozen authority
including repaired record shapes"; §6 (line 167): "FR-10 must reflect repaired record shapes from
FR-03/04/06/08/11/14".

``docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-07-fr03-tail-schema-and-a3-clarifications.md``
R-07.b (BINDING on W2/W14/root; lines 29-35) rules the schema home explicitly: ``extent_state``
-> W14 adds ``{"type":"string"}``; ``last_frame_extent`` -> W14 adds ``{"type":["integer","null"]}``;
``tail_measurement_ref`` -> W14 adds ``{"type":"string"}``; "these are **properties only**, never
new ``required`` keys"; "The contract's FR-03 affected list explicitly includes the refinement
schema, so this additive delta is authorized."  R-07.a (lines 6-17) forbids pinning the new state
tokens in ``enum``/``const`` because A.13's token vocabulary is a frozen constant.

The frozen design names the quantities: T1 (``docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md``
lines 154-157) "recorded with its derivation and marked **derived-not-observed**"; T5 (lines 196-198)
"the last included frame's own display extent ... is recorded separately as ``last_frame_extent``
and is ``UNCERTAIN`` at a stream tail".  Therefore the SCHEMA omits authority-required properties;
the producer is correct.

Authority for R4-B (A.6 ``placements``)
---------------------------------------
``schemas/gate3/edit_plan_revision.json:12`` and the normative Appendix A.6 body
(``docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`` line 7957):
``"placements": {"type":"array","items":{"type":"string"}}``.  A.6's own caption (line 7944) says
the plan "pins refined intervals **and** live editorial decisions" — those are ``pinned_refinements``
and ``pinned_decisions``.  A.7 ``timeline_placement`` is the record that owns the timeline interval
(``plan_id``/``plan_revision``/``track``/``timeline_start_ticks``/``timeline_end_ticks``/
``mapping_artifact_ref``; plan lines 7967-7992), and the frozen record model
(``docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md`` lines 347-348) makes L3
the plan revision and L4 the placement.  ``schemas/gate3/AGENTS.md:8`` forbids inventing shapes.
So A.6's string ids are authority-correct; the producer/consumer are wrong.  This module asserts
that, and guards against "repairing" the seam by loosening A.6.
"""
import inspect
import json
import pathlib
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.editorial import EditorialDecision
from gate3.fixturegen import build_mp4, generate_fixture, sample_deltas_from_pts, scratch_dir
from gate3.mapping import HOP_TIMELINE_TO_RENDERED
from gate3.placement import TimelinePlacement, validate_placement_set
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import TAIL_DERIVATION, is_binding_eligible, refine
from gate3.render_adapter import SyntheticRenderAdapter
from gate3.schema_subset import validate as validate_instance
from gate3.timeline import TimelineDomain

REPO = pathlib.Path(__file__).resolve().parents[2]
SCHEMAS = REPO / "schemas" / "gate3"
TOOL = {"name": "gate3-r4-probe", "version": "0.1"}

# The exact A.13 required-key sets these two schemas must keep (test_schemas.EXPECTED_REQUIRED).
REFINEMENT_REQUIRED = {
    "refinement_id", "attempt_id", "source_revision_id", "source_content_digest", "stream_index",
    "evidence_class", "time_domain", "precision", "start_ticks", "end_ticks", "endpoint_semantics",
    "time_base", "method", "method_kind", "replay_availability",
    "produced_by_gate3_refinement_attempt",
}
EDIT_PLAN_REQUIRED = {
    "plan_id", "plan_revision", "digest", "placements", "pinned_refinements", "pinned_decisions",
    "source_revision_ids", "plan_scope",
}

# The three FR-03 tail fields R-07.b assigns to the refinement schema (typing is authority-exact).
R07B_TAIL_PROPERTIES = {
    "extent_state": frozenset({"string"}),
    "last_frame_extent": frozenset({"integer", "null"}),
    "tail_measurement_ref": frozenset({"string"}),
}
R4_TAIL_PROPERTY_NAMES = tuple(R07B_TAIL_PROPERTIES)
# R-07.a: the new state tokens must never be pinned as schema vocabulary.
FORBIDDEN_PINNED_TOKENS = ("DERIVED_NOT_OBSERVED", "UNCERTAIN")

# R4-A fixture: PTS (0,13,25,38) with a 12-tick last-frame extent -> duration_ts 50 at timescale 25.
PTS_TICKS = (0, 13, 25, 38)
LAST_FRAME_EXTENT_TICKS = 12
MEDIA_TIMESCALE = 25
DURATION_TS = 50
START_TICK = 13

# Candidate keyword names a repaired render consumer may use to receive the resolved L4 records.
_CONSUMER_KWARGS = ("placement_records", "resolved_placements", "timeline_placements", "placements")
# FOLLOW-UP (adversarial review repair): the names a resolver may accept as a RECORD source once the
# ambiguous ``placements`` alias -- the plan's OWN A.6 id list -- is removed. See
# ``R4BResolverAuthorityTests``.
_RECORD_KWARGS = ("placement_records", "resolved_placements", "timeline_placements")


def _a7_mapping(placement_id="p1", plan_id="PL", plan_revision=1, start=0, end=50, **override):
    """A genuine, A.7-COMPLETE ``timeline_placement`` mapping (never a partial probe object).

    A minimal ``{placement_id, timeline_start_ticks, timeline_end_ticks}`` object is deliberately NOT
    produced here: it is not a timeline placement, and resolving an A.6 id from one would manufacture
    a rendered interval for an id the plan pinned elsewhere.
    """
    record = {
        "placement_id": placement_id, "plan_id": plan_id, "plan_revision": plan_revision,
        "source_interval_ref": "ref", "editorial_decision_ref": "dec", "track": "V1",
        "order_index": 1, "timeline_start_ticks": start, "timeline_end_ticks": end,
        "mapping_artifact_ref": "map1",
        "timeline_domain": {"domain_id": "tlA", "time_base": {"num": 1, "den": 1000}},
        "playback_speed": "1.0", "transition": "HARD_CUT", "endpoint_semantics": "half_open",
    }
    record.update(override)
    return record


def _schema(name):
    return json.loads((SCHEMAS / f"{name}.json").read_text())


def _tail_refinement(measured, table, container_path):
    return refine(
        table,
        (START_TICK, DURATION_TS),
        attempt_id="r4-att",
        tool_identity=TOOL,
        time_domain="source_pts",
        precision="source-pts",
        source_revision_id="r4-rev",
        source_content_digest=measured["source_bytes_sha256"],
        stream_index=0,
        container_path=container_path,
    )


def _tokens(doc):
    """Every string value a schema pins via ``const``/``enum`` (A.13's own walk)."""
    out, stack = set(), [doc]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if isinstance(node.get("const"), str):
                out.add(node["const"])
            if isinstance(node.get("enum"), list):
                out.update(x for x in node["enum"] if isinstance(x, str))
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return out


def _declared_types(node):
    """The JSON types a schema node admits, as a frozenset (``type`` may be a list)."""
    declared = node.get("type") if isinstance(node, dict) else None
    if isinstance(declared, str):
        return frozenset({declared})
    if isinstance(declared, list):
        return frozenset(declared)
    return frozenset()


class TailSchemaBase(unittest.TestCase):
    def build_tail_fixture(self, directory):
        deltas = sample_deltas_from_pts(PTS_TICKS, LAST_FRAME_EXTENT_TICKS)
        path = pathlib.Path(directory) / "r4_tail.mp4"
        path.write_bytes(build_mp4(media_timescale=MEDIA_TIMESCALE, sample_deltas=deltas))
        measured = parse_iso_bmff_timing(str(path))
        table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
        return str(path), measured, table


class R4ATailRecordSchemaConformance(TailSchemaBase):
    """BLOCKER-8: the producer's tail record must satisfy its own normative schema."""

    def test_derived_tail_record_conforms_to_the_normative_refinement_schema(self):
        with scratch_dir("r4a_tail_schema") as directory:
            path, measured, table = self.build_tail_fixture(directory)
            record = _tail_refinement(measured, table, path)
            self.assertNotIn("blocked", record, msg=f"admissible tail refine blocked: {record}")
            self.assertTrue(record["end_is_stream_tail"])
            errors = validate_instance(record, _schema("refinement"))
            self.assertEqual(
                [],
                errors,
                msg=(
                    "FR-03/FR-10 + R-07.b: `refine()` emits an authority-required stream-tail record "
                    "that `schemas/gate3/refinement.json` (`additionalProperties: false`) rejects. "
                    "R-07.b rules the schema must publish `extent_state` {\"type\":\"string\"}, "
                    "`last_frame_extent` {\"type\":[\"integer\",\"null\"]} and `tail_measurement_ref` "
                    f"{{\"type\":\"string\"}} as additive optional properties. observed errors={errors}"
                ),
            )

    def test_tail_record_is_binding_eligible_independently_of_the_schema_gap(self):
        with scratch_dir("r4a_tail_binding") as directory:
            path, measured, table = self.build_tail_fixture(directory)
            record = _tail_refinement(measured, table, path)
            self.assertEqual(record["method"]["derivation"], TAIL_DERIVATION)
            self.assertTrue(
                is_binding_eligible(record),
                msg=(
                    "the tail record is a live binding-eligible producer output (FR-01/FR-03), so the "
                    "schema gap is a real integrated path, not a dead branch"
                ),
            )

    def test_tail_state_is_declared_after_the_repair_as_typed_optional_properties(self):
        doc = _schema("refinement")
        props = doc["properties"]
        for field, expected_types in R07B_TAIL_PROPERTIES.items():
            self.assertIn(
                field,
                props,
                msg=(
                    f"FR-03/FR-10 + R-07.b: `{field}` is not a declared property of "
                    "schemas/gate3/refinement.json, so the producer's tail record is schema-invalid. "
                    f"R-07.b requires `{field}` to admit the JSON types {sorted(expected_types)}."
                ),
            )
            node = props.get(field)
            self.assertEqual(
                _declared_types(node),
                expected_types,
                msg=(
                    f"R-07.b types `{field}` to admit exactly {sorted(expected_types)}; observed node "
                    f"{node!r}. A pinned `enum`/`const` is additionally forbidden by R-07.a."
                ),
            )
            self.assertNotIn("enum", node or {})
            self.assertNotIn("const", node or {})
        self.assertEqual(
            set(doc["required"]),
            REFINEMENT_REQUIRED,
            msg=(
                "R-07.b: the three tail fields are PROPERTIES ONLY; A.13's "
                "`test_required_key_sets_are_exact` must stay green"
            ),
        )

    def test_ill_typed_tail_state_values_are_rejected(self):
        doc = _schema("refinement")
        with scratch_dir("r4a_types") as directory:
            deltas = sample_deltas_from_pts(PTS_TICKS, LAST_FRAME_EXTENT_TICKS)
            path = pathlib.Path(directory) / "r4_types.mp4"
            path.write_bytes(build_mp4(media_timescale=MEDIA_TIMESCALE, sample_deltas=deltas))
            measured = parse_iso_bmff_timing(str(path))
            table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
            base = dict(
                _tail_refinement(measured, table, str(path)),
                extent_state="DERIVED_NOT_OBSERVED", last_frame_extent=None,
                tail_measurement_ref="C2_tail_measurement_reference:" + "0" * 64,
            )
            self.assertEqual(
                [],
                validate_instance(base, doc),
                msg="the producer's exact typed tail values must be admitted after the repair",
            )
            for field, bad in (("extent_state", 7), ("last_frame_extent", "UNCERTAIN"),
                               ("tail_measurement_ref", None)):
                with self.subTest(field=field, bad=bad):
                    self.assertNotEqual(
                        [],
                        validate_instance(dict(base, **{field: bad}), doc),
                        msg=(
                            f"R-07.b types `{field}` {sorted(R07B_TAIL_PROPERTIES[field])}; the "
                            f"ill-typed value {bad!r} must stay rejected"
                        ),
                    )

    def test_tail_state_tokens_are_not_pinned_in_schema_vocabulary(self):
        doc = _schema("refinement")
        pinned = _tokens(doc)
        for token in FORBIDDEN_PINNED_TOKENS:
            self.assertNotIn(
                token,
                pinned,
                msg=(
                    f"R-07.a: A.13's token vocabulary is a frozen constant that does not contain "
                    f"{token!r}; a new state property must be typed without `enum`/`const`"
                ),
            )

    def test_source_frame_tail_record_also_conforms(self):
        with scratch_dir("r4a_sf_tail") as directory:
            path, measured, table = self.build_tail_fixture(directory)
            record = refine(
                table,
                (0, len(table.ticks)),
                attempt_id="r4-sf",
                tool_identity=TOOL,
                time_domain="source_frame",
                precision="source-frame",
                source_revision_id="r4-rev",
                source_content_digest=measured["source_bytes_sha256"],
                stream_index=0,
                container_path=path,
            )
            self.assertNotIn("blocked", record, msg=f"admissible source_frame tail blocked: {record}")
            self.assertTrue(record["end_is_stream_tail"])
            errors = validate_instance(record, _schema("refinement"))
            self.assertEqual(
                [],
                errors,
                msg=(
                    "FR-03/FR-10: the schema gap also breaks the source_frame binding domain, not "
                    f"only source_pts. observed errors={errors}"
                ),
            )


class R4ATailPositiveControls(TailSchemaBase):
    """Anti-over-rejection controls that must survive the repair unchanged."""

    def test_non_tail_refinement_record_still_validates_cleanly(self):
        with scratch_dir("r4a_nontail") as directory:
            deltas = sample_deltas_from_pts(PTS_TICKS, LAST_FRAME_EXTENT_TICKS)
            path = pathlib.Path(directory) / "r4_nontail.mp4"
            path.write_bytes(build_mp4(media_timescale=MEDIA_TIMESCALE, sample_deltas=deltas))
            measured = parse_iso_bmff_timing(str(path))
            table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
            record = refine(
                table,
                (0, PTS_TICKS[-1]),
                attempt_id="r4-nontail",
                tool_identity=TOOL,
                time_domain="source_pts",
                precision="source-pts",
                source_revision_id="r4-rev",
                source_content_digest=measured["source_bytes_sha256"],
                stream_index=0,
                container_path=str(path),
            )
            self.assertFalse(record["end_is_stream_tail"])
            for field in R07B_TAIL_PROPERTIES:
                self.assertNotIn(
                    field,
                    record,
                    msg=(
                        "a non-tail record carries no tail state; the repair must therefore publish "
                        "the three fields as OPTIONAL properties, never as `required` keys"
                    ),
                )
            self.assertEqual(
                [],
                validate_instance(record, _schema("refinement")),
                msg="honest non-tail refinement record must keep validating after the FR-10 repair",
            )

    def test_optional_lifecycle_fields_still_validate(self):
        with scratch_dir("r4a_optional") as directory:
            deltas = sample_deltas_from_pts(PTS_TICKS, LAST_FRAME_EXTENT_TICKS)
            path = pathlib.Path(directory) / "r4_opt.mp4"
            path.write_bytes(build_mp4(media_timescale=MEDIA_TIMESCALE, sample_deltas=deltas))
            measured = parse_iso_bmff_timing(str(path))
            table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
            record = refine(
                table,
                (0, PTS_TICKS[-1]),
                attempt_id="r4-opt",
                tool_identity=TOOL,
                time_domain="source_pts",
                precision="source-pts",
                source_revision_id="r4-rev",
                source_content_digest=measured["source_bytes_sha256"],
                stream_index=0,
                container_path=str(path),
            )
            record = dict(record, supersedes="a" * 64)
            self.assertEqual([], validate_instance(record, _schema("refinement")))

    def test_unknown_property_is_still_rejected_after_the_repair(self):
        with scratch_dir("r4a_unknown") as directory:
            deltas = sample_deltas_from_pts(PTS_TICKS, LAST_FRAME_EXTENT_TICKS)
            path = pathlib.Path(directory) / "r4_unknown.mp4"
            path.write_bytes(build_mp4(media_timescale=MEDIA_TIMESCALE, sample_deltas=deltas))
            measured = parse_iso_bmff_timing(str(path))
            table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
            record = _tail_refinement(measured, table, str(path))
            doc = _schema("refinement")
            # The repair must be additive only: the closed-world property is not loosened.
            self.assertIs(
                doc["additionalProperties"],
                False,
                msg=(
                    "FR-10 acceptance: a record shape is restored by publishing authority fields, NOT "
                    "by setting `additionalProperties` permissive; the closed-world check must stay"
                ),
            )
            errors = validate_instance(dict(record, r4_unknown_probe_field="x"), doc)
            self.assertIn(
                "$: additional property 'r4_unknown_probe_field' not admitted",
                errors,
                msg=(
                    "a genuinely unknown field must still be rejected after the FR-03/FR-10 repair; "
                    f"observed errors={errors}"
                ),
            )

    def test_producer_still_emits_the_authority_required_tail_fields(self):
        with scratch_dir("r4a_producer") as directory:
            path, measured, table = self.build_tail_fixture(directory)
            record = _tail_refinement(measured, table, path)
            self.assertEqual(record["extent_state"], "DERIVED_NOT_OBSERVED")
            self.assertIsNone(record["last_frame_extent"])
            self.assertTrue(record["tail_measurement_ref"].startswith("C2_tail_measurement_reference:"))
            self.assertIn(measured["source_bytes_sha256"], record["tail_measurement_ref"])
            # ...and dropping them (the tempting "make the schema pass" repair) must not bind.
            stripped = {k: v for k, v in record.items() if k not in R07B_TAIL_PROPERTIES}
            self.assertFalse(
                is_binding_eligible(stripped),
                msg=(
                    "FR-03 acceptance: a tail record with no admissible measured end-boundary evidence "
                    "marker must not become binding-eligible; the producer fields are load-bearing and "
                    "must not be deleted to satisfy the schema"
                ),
            )


class R4BPlanPlacementConformance(unittest.TestCase):
    """MAJOR-4: A.6 ``placements`` coherence across schema, producer and render consumer."""

    def build_chain(self, directory):
        generated = generate_fixture("cfr_4s_shape", directory, out_name="r4b.mp4")
        measured = parse_iso_bmff_timing(generated["path"])
        table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
        refinement = refine(
            table,
            (0, 50),
            attempt_id="r4b-att",
            tool_identity=TOOL,
            time_domain="source_pts",
            precision="source-pts",
            source_revision_id="r4b-rev",
            source_content_digest=generated["sha256"],
            stream_index=0,
            container_path=generated["path"],
        )
        self.assertNotIn("blocked", refinement, msg=f"chain refinement blocked: {refinement}")
        self.assertFalse(refinement["end_is_stream_tail"], msg="control expects a non-tail interval")
        decision = EditorialDecision(
            "r4b-dec", "SYNTHETIC_HUMAN", "fixture:editor", refinement["refinement_id"], 1,
            "ACCEPT", "gen2 R4-B chain fixture", ["keep"], fixture_scope="SYNTHETIC_FIXTURE",
        )
        return generated, refinement, decision

    @staticmethod
    def _placement(placement_id, start, end, *, track="V1", order=1):
        return TimelinePlacement(
            placement_id, "R4B_PLAN", 1, "r4b-ref", "r4b-dec", track, order, start, end,
            "map1", TimelineDomain("tlA", TimeBase(1, 1000)),
        )

    def _plan(self, places, refinement, decision):
        # Task 13 Step 5 (spec §16): the authority pin is the pair (refinement_id,
        # evidence_digest).  The digest is the identity the authoritative producer (``refine``)
        # recorded; no assertion changes -- only this construction did.
        return EditPlanRevision(
            "R4B_PLAN", 1, places,
            pinned_refinements={refinement["refinement_id"]: dict(refinement)},
            pinned_decisions={refinement["refinement_id"]: decision},
            source_revision_ids=["r4b-rev"], plan_scope="SYNTHETIC_FIXTURE",
            pinned_evidence_digests={
                refinement["refinement_id"]: refinement["evidence_digest"]},
        )

    def test_A6_conformant_plan_with_string_placement_ids_validates(self):
        with scratch_dir("r4b_string") as directory:
            _, refinement, decision = self.build_chain(directory)
            record = self._plan(["p1"], refinement, decision).to_record()
            self.assertEqual(["p1"], record["placements"])
            self.assertEqual(
                [],
                validate_instance(record, _schema("edit_plan_revision")),
                msg="the A.6-conformant string-placement plan record must validate",
            )

    def test_real_chain_plan_with_L4_placement_records_conforms_to_A6(self):
        with scratch_dir("r4b_records") as directory:
            _, refinement, decision = self.build_chain(directory)
            # The certified FR-11/FR-13 construction path (test_fr11_plan_chain.py:160-164,
            # test_fr13_no_overlap_invariant.py:62-70) passes real L4 placement records so that
            # FR-13 same-track no-overlap is enforceable at construction.
            record = self._plan([self._placement("p1", 0, 50)], refinement, decision).to_record()
            non_string = [p for p in record["placements"] if not isinstance(p, str)]
            self.assertEqual(
                [],
                non_string,
                msg=(
                    "FR-10 + A.6 (normative Appendix A.6 body line 7957: "
                    "\"placements\": {\"type\":\"array\",\"items\":{\"type\":\"string\"}}): "
                    "`EditPlanRevision.to_record()` passes whatever was pinned through verbatim "
                    "(plan.py:84), so the real chain persists a non-string placement element that its "
                    "own normative schema rejects. A.6 is frozen authority; the producer must project "
                    f"the L4 records to their placement ids. observed elements={non_string!r}"
                ),
            )
            errors = validate_instance(record, _schema("edit_plan_revision"))
            self.assertEqual(
                [],
                errors,
                msg=(
                    "FR-10 acceptance: the real chain's persisted plan record must validate against "
                    f"its normative schema. observed errors={errors}"
                ),
            )

    def test_render_consumer_accepts_the_A6_conformant_plan(self):
        with scratch_dir("r4b_render") as directory:
            _, refinement, decision = self.build_chain(directory)
            places = [self._placement("p1", 0, 50)]
            a6_record = self._plan(["p1"], refinement, decision).to_record()
            adapter = SyntheticRenderAdapter()
            signature = inspect.signature(adapter.render)
            accepts_kwargs = any(
                p.kind is inspect.Parameter.VAR_KEYWORD for p in signature.parameters.values()
            )
            out = None
            for name in _CONSUMER_KWARGS:
                if name in signature.parameters or accepts_kwargs:
                    try:
                        out = adapter.render(a6_record, **{name: list(places)})
                    except ValueError as exc:
                        self.fail(
                            "FR-15 required result: the synthetic render step must consume the "
                            "A.6-conformant plan (`placements` = placement-id strings) by resolving "
                            "each id to its L4 timeline-placement record, which owns the timeline "
                            "ticks. render_adapter.py:107-109 currently requires dict segments and "
                            f"refuses the A.6 form: ValueError: {exc}"
                        )
                    break
            self.assertIsNotNone(
                out,
                msg=(
                    "FR-15: the render consumer exposes no way to resolve an A.6-conformant "
                    "string-placement plan against the L4 placement records; the two are linked only "
                    f"by a literal id. accepted keyword names checked={_CONSUMER_KWARGS!r}"
                ),
            )
            self.assertEqual(out["mapping"].hop, HOP_TIMELINE_TO_RENDERED)
            resolved = adapter.resolve_output_frame(out, 10)
            self.assertEqual(resolved["timeline_interval"], (0, 50))
            self.assertEqual(resolved["placement_id"], "p1")

    def test_render_consumer_still_accepts_the_checked_dict_segment_form(self):
        with scratch_dir("r4b_dict_control") as directory:
            self.build_chain(directory)
            segment = {
                "placement_id": "p1", "timeline_start_ticks": 0, "timeline_end_ticks": 50,
                "source_interval": (0, 50),
            }
            out = SyntheticRenderAdapter().render(
                {"placements": [segment], "plan_scope": "SYNTHETIC_FIXTURE"}
            )
            self.assertEqual(out["mapping"].hop, HOP_TIMELINE_TO_RENDERED)
            self.assertEqual(out["artifact"]["production_eligible"], False)

    def test_render_consumer_still_refuses_an_unresolvable_placement(self):
        with scratch_dir("r4b_unresolvable") as directory:
            _, refinement, decision = self.build_chain(directory)
            a6_record = self._plan(["ghost"], refinement, decision).to_record()
            adapter = SyntheticRenderAdapter()
            with self.assertRaises(ValueError):
                adapter.render(a6_record, placement_records=[])

    def test_A6_placement_element_type_is_not_loosened(self):
        doc = _schema("edit_plan_revision")
        self.assertIs(
            doc["additionalProperties"],
            False,
            msg="A.6 keeps the closed-world check; the placements seam is not repaired by loosening",
        )
        self.assertEqual(
            doc["properties"]["placements"],
            {"type": "array", "items": {"type": "string"}},
            msg=(
                "A.6 (normative Appendix A.6 body line 7957) types `placements` items as string. "
                "No ruling analogous to R-07.b authorizes changing this frozen Appendix-A shape, and "
                "schemas/gate3/AGENTS.md:8/11 requires Appendix-A shapes to be restored and repaired "
                "FR shapes to be reflected consistently — not invented. Repair the producer/consumer."
            ),
        )
        offending = dict(
            self._base_plan_record(), placements=[{"placement_id": "p1", "track": "V1"}]
        )
        errors = validate_instance(offending, doc)
        self.assertIn(
            "$.placements[0]: expected ['string'], got dict",
            errors,
            msg=(
                "a dict placement element must remain A.6-invalid after the repair; observed "
                f"errors={errors}"
            ),
        )
        self.assertEqual(set(doc["required"]), EDIT_PLAN_REQUIRED)

    def _base_plan_record(self):
        """A minimal, honest, schema-conformant plan record used only as a mutation base."""
        return {
            "plan_id": "R4B_PLAN", "plan_revision": 1, "digest": "d" * 64,
            "plan_scope": "SYNTHETIC_FIXTURE", "placements": [],
            "pinned_refinements": {}, "pinned_decisions": {}, "source_revision_ids": [],
        }

    def test_FR13_no_overlap_is_not_forfeited_by_the_A6_projection(self):
        with scratch_dir("r4b_fr13") as directory:
            _, refinement, decision = self.build_chain(directory)
            overlapping = [self._placement("a", 0, 50), self._placement("b", 25, 75, order=2)]
            with self.assertRaises(
                ValueError,
                msg=(
                    "FR-13 required result: same-track no-overlap is enforced by construction, not an "
                    "optional helper call. A producer repair that simply requires string ids and stops "
                    "seeing the L4 records would make FR-13 vacuous."
                ),
            ):
                self._plan(overlapping, refinement, decision)
            # ...and the helper must still detect the same overlap for the L4 record set.
            with self.assertRaises(ValueError):
                validate_placement_set(overlapping)


class R4BResolverAuthorityTests(unittest.TestCase):
    """FOLLOW-UP — adversarial review repair: the A.6 id resolver must not be a false-authority seam.

    The first repair resolved an A.6 placement-id string from ANY object carrying a
    ``placement_id``/``timeline_start_ticks``/``timeline_end_ticks`` triple, and never cross-bound the
    supplied records to the plan. Three defects followed:

    (1) ``PLACEMENT_RECORD_KWARGS`` also accepted ``placements``, which is the plan's OWN A.6 id list,
        so ``render(record, placements=record["placements"])`` aliased the id list as the record set
        and made an id "resolve" to itself (refused, but for a reason with no authority meaning).
    (2) An A.7-INCOMPLETE object (missing ``plan_id``/``track``/``order_index``/``timeline_domain``/
        ``mapping_artifact_ref``/the ``*_ref`` fields) still resolved and RENDERED, so a caller could
        manufacture a rendered timeline interval for an id the plan pinned to a different interval.
    (3) Nothing cross-bound a supplied record to the plan, so a record whose ``plan_id``/
        ``plan_revision`` contradicted the plan being rendered was silently accepted.

    FR-15 requires an ATTRIBUTABLE reverse mapping, so each of the three is now a permanent regression
    below, together with positive controls proving the repair cannot be gamed by blanket refusal.
    """

    PLAN_ID = "PL"
    PLAN_REVISION = 1

    @staticmethod
    def _plan(placements=("p1",), **override):
        """A minimal synthetic plan record carrying the A.6 id list and its own plan identity."""
        record = {
            "plan_id": R4BResolverAuthorityTests.PLAN_ID,
            "plan_revision": R4BResolverAuthorityTests.PLAN_REVISION,
            "plan_scope": "SYNTHETIC_FIXTURE",
            "placements": list(placements),
        }
        record.update(override)
        return record

    def test_ambiguous_placements_keyword_is_refused_as_a_record_source(self):
        """Finding 1: the plan's own id list must never be usable as the record set."""
        record = self._plan()
        adapter = SyntheticRenderAdapter()
        for name in _RECORD_KWARGS:
            with self.subTest(keyword=name):
                self.assertNotEqual(
                    name,
                    "placements",
                    msg=(
                        "finding 1 regression: ``placements`` is the plan's OWN A.6 id list; accepting "
                        "it as a record source lets an id resolve to itself and is ambiguous by name"
                    ),
                )
        # The concrete exploit: passing the id list AS the record source must not render.
        with self.assertRaises(ValueError):
            adapter.render(record, placements=record["placements"])

    def test_A7_incomplete_record_cannot_be_resolved_into_a_rendered_interval(self):
        """Finding 2: only a well-formed A.7 placement may back an A.6 id."""
        adapter = SyntheticRenderAdapter()
        # The exact minimal object the review used: it carries ticks but is not an A.7 placement.
        minimal = {"placement_id": "p1", "timeline_start_ticks": 0, "timeline_end_ticks": 1}
        with self.assertRaises(
            ValueError,
            msg=(
                "finding 2 regression: an A.7-incomplete object resolved and rendered, manufacturing a "
                "timeline interval (0,1) for an id the plan never pinned to it"
            ),
        ):
            adapter.render(self._plan(), placement_records=[minimal])
        # ...and it is specifically each missing A.7 identity field that must be load-bearing.
        for missing in ("plan_id", "plan_revision", "source_interval_ref", "editorial_decision_ref",
                        "track", "order_index", "mapping_artifact_ref", "timeline_domain"):
            with self.subTest(missing=missing):
                incomplete = _a7_mapping()
                del incomplete[missing]
                with self.assertRaises(
                    ValueError,
                    msg=f"an A.7 record missing {missing!r} must not resolve an A.6 id",
                ):
                    adapter.render(self._plan(), placement_records=[incomplete])

    def test_record_contradicting_the_plan_identity_is_refused(self):
        """Finding 3: a resolved record must be one THIS plan pinned."""
        adapter = SyntheticRenderAdapter()
        for override in ({"plan_id": "SOME_OTHER_PLAN"},
                         {"plan_revision": self.PLAN_REVISION + 1}):
            with self.subTest(override=override):
                with self.assertRaises(
                    ValueError,
                    msg=(
                        "finding 3 regression: a placement whose plan identity contradicts the plan "
                        "being rendered was silently accepted, so the reverse mapping was unattributable"
                    ),
                ):
                    adapter.render(self._plan(), placement_records=[_a7_mapping(**override)])

    def test_genuine_A7_record_and_placement_model_still_resolve(self):
        """Positive control: the repair must not be gameable by refusing everything."""
        adapter = SyntheticRenderAdapter()
        for label, record in (
            ("A.7 mapping", _a7_mapping()),
            ("TimelinePlacement", TimelinePlacement(
                "p1", self.PLAN_ID, self.PLAN_REVISION, "ref", "dec", "V1", 1, 0, 50, "map1",
                TimelineDomain("tlA", TimeBase(1, 1000)),
            )),
        ):
            with self.subTest(form=label):
                out = adapter.render(self._plan(), placement_records=[record])
                self.assertEqual(out["mapping"].hop, HOP_TIMELINE_TO_RENDERED)
                resolved = adapter.resolve_output_frame(out, 10)
                self.assertEqual(resolved["timeline_interval"], (0, 50))
                self.assertEqual(resolved["placement_id"], "p1")
                # FR-15 attributable reverse mapping: the pinned refinement stays cross-linked.
                self.assertEqual(resolved["source_interval_ref"], "ref")

    def test_plan_identity_is_compared_only_when_the_plan_record_declares_it(self):
        """A partial plan record must not be over-rejected on a key it legitimately omits."""
        adapter = SyntheticRenderAdapter()
        partial = {"plan_scope": "SYNTHETIC_FIXTURE", "placements": ["p1"]}
        out = adapter.render(partial, placement_records=[_a7_mapping(plan_id="ANY", plan_revision=7)])
        self.assertEqual(adapter.resolve_output_frame(out, 10)["placement_id"], "p1")


if __name__ == "__main__":
    unittest.main()
