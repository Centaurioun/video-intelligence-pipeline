# R4-tail-schema — gen2 RED verification lane (tail state / refinement schema conformance)

- **Lane id:** R4-tail-schema (gen2, RED verification / refinement-schema conformance)
- **Branch:** `gen2/R4-tail-schema`
- **Base SHA (exact):** `6a38c5522ccac6c385bbcd567aa08633c4d94f26`
- **Head SHA:** substantive lane commit `97df8c95172f8171049ea175397e6727781208d1`
  (`gen2(r4): RED tail/schema conformance verification`) — it carries this memo plus
  `tests/gate3/test_gen2_r4_tail_schema_conformance.py`. The branch tip after the follow-up commit that
  records this SHA is reported in the lane handoff message. See §Handoff SHA.
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/lanes/R4-tail-schema`
- **Claims verified:** R4-A = `ROOT_ADJUDICATION.md` BLOCKER-8 (FR-03 + FR-10); R4-B = MAJOR-4 (FR-10 + FR-15)
- **Files created:** exactly two (listed in §6). No other file was modified; `schemas/gate3/refinement.json`
  and every production module are untouched (confirmed by `git status --short` before/after).

## 1. Verdicts

| Claim | Defect | Verdict |
| --- | --- | --- |
| **R4-A** | `schemas/gate3/refinement.json` (`additionalProperties: false`) omits `extent_state` / `last_frame_extent` / `tail_measurement_ref` that `refinement.py:372-374` emits on **every** stream-tail record | **REPRODUCED** (FR-03 + FR-10). The **schema** is the wrong side; the producer is authority-correct. |
| **R4-B** | A.6 types `placements` items as `string`, the real chain persists placement **records**, and `render_adapter.py:107-109` cannot consume the A.6 string form | **REPRODUCED** (FR-10 + FR-15). A.6 is authority-correct; the **producer** (`plan.py`) and the **consumer** (`render_adapter.py`) are the wrong sides. |

Both are reproduced independently from a clean `git status --short` at the exact base SHA, using only
synthetic in-repo fixtures and the repo's own `src/gate3/schema_subset.py` validator. No network,
model, provider, protected/archive or real media was used.

## 2. Authority-precedence analysis

### 2.1 R4-A — which side is wrong: the SCHEMA (omission), not the producer

Higher-authority text, verbatim:

1. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:25` (§2 frozen invariants):
   `T5 duration=end-start, last-frame extent separate;`
2. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:66-70` (§4 FR-03):
   > `### FR-03 — Tail uncertainty and derivation state`
   > `**Severity:** MAJOR`
   > `**Affected:** `temporal.py`, `refinement.py`, refinement schema/tests.`
   > `**Required result:** explicit tail marker, measured derivation, uncertainty/assertion state and measurement references remain distinct from last-frame extent.`
   > `**Acceptance:** tail records cannot silently upgrade to binding exactness without admissible measured end-boundary evidence.`
   (Note line 68: the **refinement schema** is an FR-03-owned affected path.)
3. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:108-112` (§4 FR-10):
   > `**Required result:** required/optional fields, vocabularies, conditionals and record shapes match frozen authority including repaired record shapes.`
   > `**Acceptance:** normative positive examples validate and required negative matrix fails deterministically; canonical contract blob is unchanged.`
   and `:167` (§6): `FR-10 must reflect repaired record shapes from FR-03/04/06/08/11/14.`
4. The **binding root ruling that owns this exact question** —
   `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-07-fr03-tail-schema-and-a3-clarifications.md:19-40`
   (R-07.b, "BINDING on W2 (FR-01/02/03), W14 (FR-10 tail) and the root"):
   > `| `extent_state` | not declared | **W14 adds an additive optional property** `{"type":"string"}` (no enum, per R-07.a). |`
   > `| `last_frame_extent` | not declared | **W14 adds** `{"type":["integer","null"]}` — the T5 name, nullable, and explicitly distinct from interval duration. |`
   > `| `tail_measurement_ref` | not declared | **W14 adds** `{"type":"string"}`. |`
   > `W14 must keep A.13's `test_required_key_sets_are_exact` green: these are **properties only**, never new `required` keys (R-02.f.2). The contract's FR-03 affected list explicitly includes the refinement schema, so this additive delta is authorized.`
   R-07.a (same file, lines 6-17) additionally forbids pinning the new state tokens in `enum`/`const`
   because A.13's token vocabulary (`test_no_gate3_schema_invents_a_token`) is a frozen constant.
5. Frozen design naming the quantities —
   `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md:154-157` (T1):
   > `A measured extent is admissible only when it is derived deterministically from container facts (`duration_ts` / `nb_frames` consistent with the enumerated PTS sequence), and it must be recorded with its derivation and marked **derived-not-observed**.`
   and `:196-198` (T5):
   > `The last included frame's own display extent is **not** added; where that extent is knowable it is recorded separately as `last_frame_extent` and is `UNCERTAIN` at a stream tail (see T1).`
6. `schemas/gate3/AGENTS.md:9-11`:
   > `- Required/optional fields, vocabularies, conditionals, provenance fields and evidence states must match governing authority.`
   > `- Schema changes must have positive and negative conformance tests.`
   > `- Repaired FR-03/04/06/08/11/14 record shapes must be reflected consistently.`
7. Root adjudication of the defect —
   `.../static-recertification-1/root/ROOT_ADJUDICATION.md:236-250` (BLOCKER-8):
   > `... while `refinement.py:371-374` adds all three to every stream-tail interval. The emitted record is therefore schema-invalid ... This was a *recorded, deferred* residual (`R-07.b`: the fields are "not yet published in `schemas/gate3/refinement.json`", "additive-optional schema work reserved to FR-10's TAIL phase"), and the FR-10 TAIL phase never published them.`
   Board entry `:309`: `| FR-03 | MAJOR | BLOCKER-8 (tail record absent from its normative schema) | **NOT_MET** |`;
   `:316`: `| FR-10 | MAJOR | BLOCKER-8 (tail fields unpublished), MAJOR-4 (`placements` type incoherence) | **NOT_MET** |`.
8. Deferred-residual origin (`R-07.b`) also recorded in
   `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/W2-fr010203-temporal.md:471-474`:
   > `**RISK (schema timing):** until W14 publishes `extent_state`, `last_frame_extent` and `tail_measurement_ref`, a refinement record emitted for a tail violates the current `additionalProperties: false` schema. No currently-passing schema test reaches that record ...`
   and the exact producer field contract at `:418-433`.

**Are the three fields referenced elsewhere as normative?** Yes — they are load-bearing at the *runtime*
binding predicate, not decorative:

- `src/gate3/refinement.py:11-12` module authority: *"FR-03: a derived tail carries its `extent_state`,
  derivation and measurement reference, and cannot bind without admissible measured end-boundary evidence."*
- `src/gate3/refinement.py:42` `TAIL_EXTENT_STATES=("DERIVED_NOT_OBSERVED",)`.
- `src/gate3/refinement.py:166-180` `_tail_evidence_ok()` **requires** `record["extent_state"] in
  TAIL_EXTENT_STATES` and a non-empty string `record["tail_measurement_ref"]` (plus a matching
  `uncertainty` item), else `is_structurally_eligible`/`is_binding_eligible` return `False`.
- `src/gate3/refinement.py:372-374` (producer), `:375-382` (the tail `uncertainty` items).
- `tests/gate3/test_fr03_tail_state.py:192-320, 322-336` assert the fields.
- `tests/gate3/test_schemas.py:30-32` pins the refinement *required* set (which must stay unchanged),
  and `:241-248,281-286` validates a real `refine()` output against `refinement.json` — but only for a
  **non-tail** interval `(0,50)` on `cfr_4s_shape`, which is why the gap survived.

**Finding (R4-A):** the three properties are **normative fields the schema forgot**, not "producer
fields that authority does not permit". The producer is correct; `schemas/gate3/refinement.json` is the
wrong side. The repair is **schema-side additive** (R-07.b types, no `enum`/`const`, no new `required`).

### 2.2 R4-B — which side is wrong: the PRODUCER (`plan.py`) and the CONSUMER (`render_adapter.py`); A.6 is correct

Higher-authority text, verbatim:

1. Normative Appendix A.6 body —
   `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:7943-7957`:
   > `### A.6 `schemas/gate3/edit_plan_revision.json``
   > `Immutable; pins refined intervals **and** live editorial decisions.`
   > `    "placements": {"type":"array","items":{"type":"string"}},`
   shipped as `schemas/gate3/edit_plan_revision.json:12`, with `"additionalProperties": false` at `:3`.
2. Normative Appendix A.7 body — the record that **owns the timeline interval**,
   `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:7967-7982`:
   > `### A.7 `schemas/gate3/timeline_placement.json``
   > `"required": ["placement_id","plan_id","plan_revision","source_interval_ref","editorial_decision_ref","track","order_index","timeline_start_ticks","timeline_end_ticks","mapping_artifact_ref","timeline_domain","playback_speed","transition"]`
   So every placement record is keyed to an exact `plan_id`/`plan_revision`; the plan's `placements`
   is the list of those ids. The timeline ticks do **not** belong in the A.6 record.
3. Frozen record model —
   `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md:347-348`:
   > `| `L3` edit-plan revision | profile `g3.plan`; immutable, versioned; pins source revisions, refined intervals and live decisions | a revision is a new record; N+1 supersedes |`
   > `| `L4` timeline placement | profile `g3.placement`; `timeline_time` tick interval + resolved mapping artifact | immutable within a revision |`
   and `docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md:297-298` to the same effect.
4. `schemas/gate3/AGENTS.md:8,11`:
   > `- Restore Gate-3 Appendix-A record shapes; do not invent new architecture or silently rename frozen fields.`
   > `- Repaired FR-03/04/06/08/11/14 record shapes must be reflected consistently.`
5. Contract FR-10 (`:108-112`) requires record shapes to **match frozen authority**; unlike FR-03,
   **no ruling analogous to R-07.b authorizes changing A.6's `placements` type**. (R-07.b is the
   precedent for how a frozen-shape delta gets authorized; no such authorization exists here.)
6. Contract FR-13 (`:126-130`):
   > `**Required result:** same-track no-overlap is enforced by construction/validation, not an optional helper call.`
   > `**Acceptance:** overlapping same-track placements cannot produce a valid plan.`
7. Contract FR-15 (`:138-142`) and RT-03 (`:246-247`):
   > `**Required result:** synthetic/non-production render emits attributable mapping and reverse resolution; full chain executes source refinement → decision → plan → placement → render → mapping → reverse mapping → verifier → technical QC → receipt.`
   > `### RT-03 — Full synthetic Task-35/36 chain` / `Execute fixture → refinement → synthetic decision → plan → placement → render → mapping → reverse resolution → verifier → technical QC → receipt.`
8. Root adjudication `ROOT_ADJUDICATION.md:272` (MAJOR-4):
   > `A.6 types `placements` items as `string`; `plan.py` passes through whatever was pinned, so the real chain builds dict placements that A.6 rejects; `render_adapter.py:107-109` requires dict segments and therefore cannot consume the A.6-conformant string form. The FR-15 chain links them only by a literal id.`
   Board entry `:316` (FR-10 NOT_MET) and `:321` (FR-15 NOT_MET).

**What each side actually does/produces (code read + execution, §3):**

- `schemas/gate3/edit_plan_revision.json:12` — `items: {"type":"string"}` (A.6 frozen shape).
- `src/gate3/plan.py:84` — `"placements":_thaw(self.placements)` is a **verbatim pass-through**;
  `__post_init__` (`:39,43`) freezes and calls `validate_placement_set(self.placements)`.
- `src/gate3/placement.py:23-32` — `placement_interval()` returns `None` for a bare id string
  (`"e.g. a bare placement-id string"`), so `validate_placement_set(["p1","p2"])` is a **no-op**:
  FR-13's no-overlap is only enforceable while the construction path can see the L4 records.
- `src/gate3/render_adapter.py:32` — `_require(isinstance(placement,dict),"unrecognized placement shape")`;
  `:107-109` — `placements=plan.get("placements")` … `for segment in placements:_checked_placement(segment)`.
  The A.6-conformant string form is therefore **refused**.
- `tests/gate3/test_fr15_full_chain.py:325-333` builds the FR-15 plan with `placements=["p1"]` (i.e. the
  A.6 string form), but at `:366` renders a **separately hand-built dict**
  `adapter.render({"placements": [_plan_segment()], "plan_scope": "SYNTHETIC_FIXTURE"})`; the A.6 plan
  record is never consumed by the renderer, and the two are linked only by the literal id `"p1"`.
- `tests/gate3/test_fr11_plan_chain.py:141-142,160-164` and
  `tests/gate3/test_fr13_no_overlap_invariant.py:62-70,143-148` pass real L4 placement records/objects so
  that FR-13 is enforceable — the accepted plan-chain construction path.
- `tests/gate3/test_schemas.py:276-280` (A.13) persists the plan with `placements=["p1"]` and validates
  it against A.6 (clean).

**Finding (R4-B):** A.6 is **not** wrong. The producer (`plan.py`) emits a record its own normative
schema rejects, and the consumer (`render_adapter.py`) cannot consume the schema-conformant record.
The authority-consistent repair is **producer-side + consumer-side, with A.6 unchanged**: the plan must
persist placement-id strings (A.6), while the construction path keeps validating the real L4 records so
that FR-13 does not become vacuous, and the renderer must resolve those ids against the L4 records it
is given. A schema-side loosening (`items` → object/union) is **not** authority-supported and would also
break A.13's `test_required_key_sets_are_exact`-adjacent normative shape checks. Patching only one side
(only the schema, or only the renderer, or a producer that simply rejects records and forfeits FR-13)
does not satisfy FR-10 + FR-13 + FR-15 together — which is exactly why the generation-2 "no one-sided
patch" rule applies here.

## 3. Exact minimal reproduction

All commands from the worktree root with `PYTHONPATH=src`. Python 3.14.7, darwin/arm64.
Probe scripts live in `/tmp` (not committed) and use only synthetic in-repo fixtures.

### 3.1 R4-A probe (`/tmp/r4_probe.py`, verbatim observed output)

```
TAIL refine blocked?: None
TAIL end_is_stream_tail: True
TAIL binding eligible: True
TAIL refine keys: ['attempt_id', 'end_is_stream_tail', 'end_ticks', 'endpoint_semantics', 'evidence_class', 'extent_state', 'frame_ordinal_basis', 'last_frame_extent', 'method', 'method_kind', 'precision', 'produced_by_gate3_refinement_attempt', 'refinement_id', 'replay_availability', 'source_content_digest', 'source_revision_id', 'start_ticks', 'stream_index', 'tail_measurement_ref', 'time_base', 'time_domain', 'uncertainty', 'validation_results']
TAIL schema errors: [
  "$: additional property 'extent_state' not admitted",
  "$: additional property 'last_frame_extent' not admitted",
  "$: additional property 'tail_measurement_ref' not admitted"
]
  producer field 'extent_state': present=True value='DERIVED_NOT_OBSERVED' declared_in_schema=False
  producer field 'last_frame_extent': present=True value=None declared_in_schema=False
  producer field 'tail_measurement_ref': present=True value='C2_tail_measurement_reference:85c2eeb3b7603974eaa9c76ce6523f549478f35a10a3c314669a39a1f77a0726' declared_in_schema=False
NONTAIL end_is_stream_tail: False
NONTAIL schema errors: []
SOURCE_FRAME tail blocked?: None end_is_stream_tail: True
SOURCE_FRAME tail schema errors: ["$: additional property 'extent_state' not admitted", "$: additional property 'last_frame_extent' not admitted", "$: additional property 'tail_measurement_ref' not admitted"]
PLAN accepts tail refinement: True
PLAN pinned tail schema errors: ["$: additional property 'extent_state' not admitted", "$: additional property 'last_frame_extent' not admitted", "$: additional property 'tail_measurement_ref' not admitted"]
negative control (unknown prop on non-tail): ["$: additional property 'bogus_extra_field' not admitted"]
```

Minimal reproduction: build PTS `(0,13,25,38)` / media_timescale `25` / last-frame extent `12`
(`build_mp4` → `duration_ts == 50`), `refine(table,(13,50),container_path=...)`; the end tick `50` is not
a retained PTS member, so `end_is_stream_tail=True` and the three fields appear. Validate with
`gate3.schema_subset.validate(record, schemas/gate3/refinement.json)`. Non-tail (`(0,38)`) and a
`source_pts` non-tail validate cleanly; the `source_frame` tail fails identically. The tail record is a
**live** path: `EditPlanRevision` pins it and `to_record()` re-exports the same three errors.

### 3.2 R4-B probe (same script, verbatim observed output)

```
refinement blocked?: None tail?: False
DICT plan placements[0] type: dict
DICT plan schema errors: ["$.placements[0]: expected ['string'], got dict"]
MINI-DICT plan schema errors: ["$.placements[0]: expected ['string'], got dict"]
STRING plan schema errors: []
FR-13 overlap over RECORDS: refused -> same-track placements overlap
FR-13 overlap over STRING ids: silently accepted (invariant vacuous)
adapter.render(DICT plan): ACCEPTED artifact= render_fe4670e47e83449f
adapter.render(A.6 STRING plan): REFUSED -> unrecognized placement shape
FR-15 chain plan placements: ['p1'] | renderer segment id: p1 | link is a literal id only: True
```

(i) authority requires strings (A.6/A.7/design L3-L4); (ii) the real FR-11/FR-13 chain persists L4
placement records (dict/`TimelinePlacement`) and the renderer requires dicts; (iii) a record produced by
the real chain fails A.6 with `$.placements[0]: expected ['string'], got dict` (or `got TimelinePlacement`
for the object form), while the string form validates cleanly and is refused by the renderer.

## 4. Regression module and RED evidence

New file: `tests/gate3/test_gen2_r4_tail_schema_conformance.py` (17 tests: **6 RED** on the unfixed base,
11 permanent positive/negative guards that are green on the base and must stay green).

Command:

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r4_tail_schema_conformance -v
```

Verbatim summary (captured to `/tmp/r4_red.txt`):

```
Ran 17 tests in 0.009s

FAILED (failures=6)
```

The six RED failures (verbatim `FAIL:` lines):

```
FAIL: test_derived_tail_record_conforms_to_the_normative_refinement_schema (....R4ATailRecordSchemaConformance.test_derived_tail_record_conforms_to_the_normative_refinement_schema)
FAIL: test_ill_typed_tail_state_values_are_rejected (....R4ATailRecordSchemaConformance.test_ill_typed_tail_state_values_are_rejected)
FAIL: test_source_frame_tail_record_also_conforms (....R4ATailRecordSchemaConformance.test_source_frame_tail_record_also_conforms)
FAIL: test_tail_state_is_declared_after_the_repair_as_typed_optional_properties (....R4ATailRecordSchemaConformance.test_tail_state_is_declared_after_the_repair_as_typed_optional_properties)
FAIL: test_real_chain_plan_with_L4_placement_records_conforms_to_A6 (....R4BPlanPlacementConformance.test_real_chain_plan_with_L4_placement_records_conforms_to_A6)
FAIL: test_render_consumer_accepts_the_A6_conformant_plan (....R4BPlanPlacementConformance.test_render_consumer_accepts_the_A6_conformant_plan)
```

Verbatim RED reasons (abridged tails of the assertion messages):

```
AssertionError: Lists differ: [] != ["$: additional property 'extent_state' not admitted",
  "$: additional property 'last_frame_extent' not admitted",
  "$: additional property 'tail_measurement_ref' not admitted"] : FR-03/FR-10 + R-07.b: `refine()` emits an authority-required stream-tail record that `schemas/gate3/refinement.json` (`additionalProperties: false`) rejects. ...
AssertionError: 'extent_state' not found in {'refinement_id': {'type': 'string'}, ...} : FR-03/FR-10 + R-07.b: `extent_state` is not a declared property of schemas/gate3/refinement.json, so the producer's tail record is schema-invalid. R-07.b requires `extent_state` to admit the JSON types ['string'].
AssertionError: Lists differ: [] != [TimelinePlacement(placement_id='p1', plan_id='R4B_PLAN', ...)] : FR-10 + A.6 (normative Appendix A.6 body line 7957: "placements": {"type":"array","items":{"type":"string"}}): `EditPlanRevision.to_record()` passes whatever was pinned through verbatim (plan.py:84), so the real chain persists a non-string placement element that its own normative schema rejects. ...
AssertionError: FR-15 required result: the synthetic render step must consume the A.6-conformant plan (`placements` = placement-id strings) by resolving each id to its L4 timeline-placement record, which owns the timeline ticks. render_adapter.py:107-109 currently requires dict segments and refuses the A.6 form: ValueError: unrecognized placement shape
```

Full-suite regression (no pre-existing test touched):

```
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 503 tests in 2.605s

FAILED (failures=6, skipped=1)
```

The only failures are the six RED cases above; the single skip is pre-existing.

### 4.1 Positive controls (must stay green; cannot be won by loosening)

- `test_non_tail_refinement_record_still_validates_cleanly` — a real non-tail `refine()` output carries
  **none** of the three fields and validates `[]`; proves the repair must publish them as *optional*
  properties, never as `required`.
- `test_optional_lifecycle_fields_still_validate`, `test_A6_conformant_plan_with_string_placement_ids_validates`,
  `test_render_consumer_still_accepts_the_checked_dict_segment_form` — honest records keep validating /
  rendering after the repair.
- `test_tail_record_is_binding_eligible_independently_of_the_schema_gap` — the tail record really binds.

### 4.2 Anti-loosening / anti-field-dropping negatives (fail if the repair cheats)

- `test_unknown_property_is_still_rejected_after_the_repair` — asserts
  `refinement.json["additionalProperties"] is False` **and** that a tail record with
  `r4_unknown_probe_field` still yields `"$: additional property 'r4_unknown_probe_field' not admitted"`.
  **Fails if `additionalProperties` is set to `true`.**
- `test_A6_placement_element_type_is_not_loosened` — asserts A.6 `placements` is exactly
  `{"type":"array","items":{"type":"string"}}`, `additionalProperties is False`, the required set is
  unchanged, and a dict element still yields `$.placements[0]: expected ['string'], got dict`.
  **Fails if A.6 is loosened to admit objects.**
- `test_producer_still_emits_the_authority_required_tail_fields` — asserts the producer emits
  `extent_state == "DERIVED_NOT_OBSERVED"`, `last_frame_extent is None`, a `tail_measurement_ref`
  carrying the named-bytes digest, **and** that stripping the three fields makes
  `is_binding_eligible` `False`. **Fails if the producer stops emitting an authority-required field.**
- `test_tail_state_tokens_are_not_pinned_in_schema_vocabulary` — R-07.a: `DERIVED_NOT_OBSERVED` /
  `UNCERTAIN` must never be pinned as `const`/`enum` (A.13's token vocabulary is frozen).
  **Fails if a naive repair pins the token.**
- `test_ill_typed_tail_state_values_are_rejected` — ill-typed `extent_state=7`,
  `last_frame_extent="UNCERTAIN"`, `tail_measurement_ref=None` stay rejected.
- `test_FR13_no_overlap_is_not_forfeited_by_the_A6_projection` — overlapping same-track L4 records must
  still raise at plan construction and from `validate_placement_set`.
  **Fails if a producer repair makes FR-13 vacuous by accepting/rejecting only bare id strings.**
- `test_render_consumer_still_refuses_an_unresolvable_placement` — a string id with no resolvable L4
  record must fail closed.

### 4.3 RED→GREEN satisfiability check (in-memory simulation, no repo change)

Simulated the proposed repairs and re-ran the module (`/tmp/r4_green_sim.py`, `/tmp/r4_guard_sim.py`):
`Ran 17 tests ... OK` (0 failures / 0 errors), and every guard in §4.2 was confirmed to *fire* under the
corresponding wrong repair (`additionalProperties=true` → guard 1 fires; A.6 loosened → guard 2 fires;
producer field dropped → guard 3 fires). So the module is a genuine RED on the base and a genuine GREEN
target that cannot be satisfied by loosening or dropping.

## 5. PROPOSED GREEN DIRECTION (not performed)

### 5.1 R4-A (schema-side only)

Add to `schemas/gate3/refinement.json` `"properties"` — **additive optional properties only**, no
`required` change, no `enum`/`const` (R-07.a), no `additionalProperties` change:

```json
"extent_state": {"type":"string"},
"last_frame_extent": {"type":["integer","null"]},
"tail_measurement_ref": {"type":"string"}
```

Do **not** touch `src/gate3/refinement.py`: the producer fields are authority-required (FR-03 + T5 +
R-07.b) and load-bearing for `_tail_evidence_ok`. Accompanying negatives already exist in §4.2.

Risk to consumers: none expected — the fields are additive and `verify.py`/`plan.py`/receipt already
tolerate/pin the records (`ROOT_ADJUDICATION.md:240` records the tail record flowing through FR-11).
`tests/gate3/test_schemas.py` stays green because the required-key set is unchanged and the A.13 token
union is not extended (R-07.a). `canonical contract blob` is untouched (FR-10 acceptance).

### 5.2 R4-B (producer + consumer; A.6 schema unchanged)

- **`src/gate3/plan.py`** — keep validating the real L4 placement records at construction (FR-13 must
  stay enforceable), but make `to_record()` persist the **A.6-conformant projection**: a list of
  `placement_id` strings (accept a `Mapping` element's `placement_id` and an L4 record's
  `placement_id`; reject an element that carries no placement identity). `digest` must be computed over
  the same projection. No schema change to `schemas/gate3/edit_plan_revision.json`.
- **`src/gate3/render_adapter.py`** — accept an A.6-conformant plan whose `placements` are id strings by
  resolving each id against the supplied L4 `timeline_placement` records (proposed explicit keyword
  `placement_records=<sequence>`; the module already forwards `**kwargs`), building the same checked
  dict segments as today. Keep refusing: a bare string that resolves to nothing, a malformed/non-mapping
  record, an inverted/degenerate interval, and production scope.
- **FR-15 chain** — the chain must render the **actual** `EditPlanRevision.to_record()` (the A.6 record)
  together with its L4 records, replacing the hand-built dict at
  `tests/gate3/test_fr15_full_chain.py:366`; the link stops being "a literal id only".
- **Reject the schema-side alternative** (`items` → object / `["string","object"]`): no ruling analogous
  to R-07.b authorizes it, `schemas/gate3/AGENTS.md:8` forbids inventing shapes, and it would admit the
  duplicate-data form. If the owner instead rules A.6 must carry objects, that is a normative change and
  must be recorded as an explicit ruling before implementation, with its own negative matrix.

Risk to consumers: `plan.py` digest changes for plans whose placements were dicts (any test asserting a
literal digest string must be re-derived, not weakened); `render_adapter.resolve_output_frame` still
resolves through `out["segments"]`; `receipt.py` consumes plan/placement refs, not the placement element
type, so no change expected; `verify.py` FR-11/FR-13 paths must be re-run.

### 5.3 Gen2 one-sided rule

- R4-A: a **one-sided schema-side** repair is the *correct* one here because a binding ruling
  (R-07.b) explicitly assigns the delta to the schema and the producer is authority-correct.
- R4-B: a one-sided patch is insufficient in every direction (schema-only loosening contradicts A.6;
  renderer-only leaves the producer emitting schema-invalid records; producer-only narrowing to strings
  forfeits FR-13). Producer **and** consumer must change together.

## 6. Files created

1. `tests/gate3/test_gen2_r4_tail_schema_conformance.py`
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R4-tail-schema.md` (this memo)

Nothing else was created or modified. `schemas/gate3/refinement.json`,
`schemas/gate3/edit_plan_revision.json`, `src/gate3/plan.py`, `src/gate3/render_adapter.py` and all
existing tests are untouched (`git status --short` shows only the two paths above before commit).

## 7. NOT_OBSERVED / limitations

- `RT-01`–`RT-04` runtime matrix **NOT executed** (out of lane scope; §12 forbids patching during runtime).
- `scripts/verify-gate3.py`, `receipt.py` and the end-to-end `verify.py` chain were **not** re-run against
  a repaired tree; consumer risk in §5 is a code read, not a measurement.
- The proposed `placement_records=` keyword name is a **proposed interface**, not derived authority; the
  RED test accepts any of `placement_records` / `resolved_placements` / `timeline_placements` /
  `placements` so the implementer is not forced onto one spelling.
- Whether the owner will instead authorize an A.6 normative change is **NOT_OBSERVED**; this lane found
  no such ruling at the base SHA.
- Only two synthetic fixtures were used (`build_mp4` PTS `(0,13,25,38)` and
  `generate_fixture("cfr_4s_shape")`); no real/protected media, provider or model was touched.
- A.13's `test_no_gate3_schema_invents_a_token` was not re-run under the simulated repaired schema
  (the simulation patches the in-memory doc only); §4.2's token guard is the in-lane proxy, and R-07.a is
  the governing rule.

## 8. Handoff SHA

Branch `gen2/R4-tail-schema`, base `6a38c5522ccac6c385bbcd567aa08633c4d94f26`.

- Substantive lane commit (this memo + the test module):
  `97df8c95172f8171049ea175397e6727781208d1` — `gen2(r4): RED tail/schema conformance verification`.
- This section was amended by a follow-up commit that only records the above SHA; the final branch tip
  is reported in the lane handoff message.
