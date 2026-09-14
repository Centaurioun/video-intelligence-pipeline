# Root Ruling R-12 — A.13 fixture-consistency corrections (two breaks, one ruling)

**Owner:** Gate-3 root controller (Root Epoch 1)
**Status:** BINDING. Applied by the root as a root-reserved integration edit.
**Trigger:** the ROOT independently reproduced a cross-FR break at integration and found a second,
forward-looking break that W1 and W4 had not reported.

## R-12.a — The contradiction, stated precisely

Appendix A.13's `test_representative_RUNTIME_records_conform_to_their_schemas` is normative and its
assertion is, for each of eight records:

```python
self.assertEqual(v(record, schema(name)), [])
```

It is **not** asserting link validity; it is asserting that a *representative runtime record* validates
against its schema. Its own header states the rationale: *"Section 12F: schema/task agreement is proved
with REPRESENTATIVE RUNTIME OUTPUTS, not merely by parsing the schema files."*

But A.13's fixture constructs two things a real runtime no longer produces:

1. **Break 1 (present).** It pins `pinned_refinements={"ref_1": dict(refinement)}` and
   `pinned_decisions={"ref_1": decision}` with `decision.decided_on_refinement="ref_1"`, while
   `refinement["refinement_id"]` is `ref_8f77b6cd6aacf13b`. FR-11's mandated *"exact
   decision/refinement/source links"* requires the pin key to equal the refinement id, so
   `EditPlanRevision.__post_init__` correctly raises
   `ValueError: refinement key must equal refinement_id`. This was observed by W4 and reproduced
   independently by the root with W4's change applied.

2. **Break 2 (forward, unreported).** It builds the refinement as
   `refine(table, (0, 50), ..., source_content_digest="d1", stream_index=0)` over a **hand-built**
   `PtsTable` with a **caller-declared** digest and **no `container_path`**. FR-01 requires that this
   cannot produce a binding-eligible record, so once W2 lands `refine()` returns a `{"blocked": ...}`
   dict and A.13 will error again — differently. The root found this while reading A.13's fixture to
   adjudicate Break 1.

So A.13's fixture, not A.13's contract, is inconsistent with two mandated repairs.

## R-12.b — Ruling: correct the FIXTURE, change no assertion

The correction is confined to **fixture construction**. Every one of A.13's assertions — including the
`assertEqual(v(record, schema(name)), [])` loop and all seventeen other tests — stays byte-identical.
This is not a weakening: it makes the fixture *actually representative*, which is what the test's own
name and rationale require. A link-invalid or non-byte-bound construction is not a representative
runtime output, and A.13's own sibling test
(`test_producers_refuse_to_emit_a_record_their_own_schema_rejects`) establishes the principle that
producers must refuse records that violate their invariants.

Explicitly **rejected** alternatives:

- relaxing FR-11's link validation so A.13 passes — forbidden: it would undo R-02.h/R11's mandated
  repair and violate *"mismatched links/supersession reject"*;
- relaxing FR-01's byte binding so A.13's caller-declared digest binds — forbidden by FR-01's
  acceptance clause and frozen invariants;
- deleting or xfailing A.13's representative-runtime test — forbidden by contract §8.

## R-12.c — The applied edit (both copies)

A.13 exists in two files, so the correction is applied identically to both:

- `tests/gate3/test_schemas.py` (FR-10's normative acceptance module, W1's verbatim A.13 replacement);
- `tests/gate3/test_fr10_appendix_a_conformance.py` (R10's RED module, which embeds A.13 verbatim).

Changes, in this order inside `test_representative_RUNTIME_records_conform_to_their_schemas`:

1. build the refinement from **real named bytes** using the existing pure-stdlib generator:

   ```python
   with scratch_dir("a13") as d:
       fixture = generate_fixture("cfr_4s_shape", d, out_name="a13.mp4")
       measured = parse_iso_bmff_timing(fixture["path"])
       table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
       refinement = refine(table, (0, 50), attempt_id="att", tool_identity={"name": "t"},
                           time_domain="source_pts", precision="source-pts",
                           source_revision_id="rev1", source_content_digest=fixture["sha256"],
                           stream_index=0, container_path=fixture["path"])
   ```

   Note `cfr_4s_shape` is a CFR recipe whose PTS are `(0, 13, 25, 38, 50, 63, 75, 88)` and therefore
   **contains 50**, so the interval `(0, 50)` remains a plain PTS-member interval and needs no tail
   handling. `cfr_4s_shape` carries no `ctts`, so presentation order equals decode order.

2. derive the link keys from the produced record so the record is link-consistent:

   ```python
   rid = refinement["refinement_id"]
   decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", rid, 1,
                                "ACCEPT", "structural conformance", ["keep"],
                                fixture_scope="SYNTHETIC_FIXTURE")
   edit_plan = EditPlanRevision("PLAN_1", 1, placements=["p1"],
                                pinned_refinements={rid: dict(refinement)},
                                pinned_decisions={rid: decision},
                                source_revision_ids=["rev1"],
                                plan_scope="SYNTHETIC_FIXTURE").to_record()
   ```

3. add the two imports A.13 already needs elsewhere in the module:
   `from gate3.fixturegen import generate_fixture, scratch_dir` and
   `from gate3.container import parse_iso_bmff_timing`.

4. add a short header comment in both files recording that the A.13 fixture was corrected under R-12
   for link-consistency and byte-boundness, that no assertion changed, and that the derivation is
   R-01.b (the unrelated `PreRevisionRecord` signature defect, now fixed by W4).

`self.assertEqual(v(record, schema(name)), [])` and the record tuple
`("ingress_candidate", "refinement", "mapping_artifact", "timeline_placement", "qc_report",
"prerevision", "editorial_decision", "edit_plan_revision")` are untouched.

## R-12.d — A stale sub-claim in W4's report, rejected

W4's handoff also stated that `schemas/gate3/edit_plan_revision.json` *"still lacks A.6's optional
`policy_decision_ref`/`producer_attempt_ref`"*. **That is stale** — W4 read the schema at its own base
`f6b4df2`, before W1's restoration. The root's independent `properties` gate, run on the integrated
tree, reports `PASS` for `edit_plan_revision` against the full A.6 property set *including* both of
those names. No action is taken on that sub-claim. This is exactly why the root re-runs its own gates
rather than trusting a lane's report of state outside its own writable scope.

## R-12.e — Non-claims

The A.13 correction closes no FR by itself. FR-10's literal closure still requires the whole A.13
module to exit 0, which needs W1 (integrated), W4 (integrated) and W2 (pending, for Break 2's
byte-bound path to actually work). The root verifies that on the integrated SHA.
