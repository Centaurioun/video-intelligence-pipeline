# Root Ruling R-07 — FR-03 tail-state schema home; A.3 clarifications for FR-01/FR-02

**Owner:** Gate-3 root controller (Root Epoch 1)
**Status:** BINDING on W2 (FR-01/02/03), W14 (FR-10 tail) and the root.

## R-07.a — The token vocabulary is CLOSED; new state fields must not be `enum`/`const`

Appendix A.13's `test_no_gate3_schema_invents_a_token` walks every `const` and `enum` string value in
all twelve schemas and requires each to be in
`CANONICAL_VOCABULARIES ∪ G3_LOCAL_TOKENS ∪ CROSS_GATE_TOKENS`. That union is a **frozen constant**
in the acceptance test: it does not include `DERIVED_NOT_OBSERVED`, `UNCERTAIN` or any other new
tail-state token.

**Ruling:** a new schema property carrying a state value must be typed **without `enum` or `const`**
(for example `{"type":"string"}`). The admissible value set stays documented and enforced at runtime
(by FR-03's producer and `is_binding_eligible`), not pinned in schema vocabulary. Adding a token to
the frozen set is not permitted, because it would mean editing the normative acceptance test.

## R-07.b — FR-03's schema home

R03 reported it needs `extent_state`, `last_frame_extent`, a measurement reference, and a normative
`uncertainty` item shape. The root read Appendix A.3 (implementation plan lines 7861-7895):

| FR-03 need | Appendix A.3 status | Ruling |
| --- | --- | --- |
| `uncertainty` | **already declared** as `{"type":"array"}` with unconstrained items | **No schema change.** FR-03 records the tail derivation/measurement detail as `uncertainty` array items. |
| `validation_results` | **already declared** as `{"type":"array"}` | available for derivation evidence |
| `method.tail_measurement` (R03's idea) | **NOT admissible** — A.3's `method` is `additionalProperties: false` with `required:["tool","derivation","retained_enumeration"]` and exactly those three properties | **Rejected.** Do not nest new keys in `method`. |
| `extent_state` | not declared | **W14 adds an additive optional property** `{"type":"string"}` (no enum, per R-07.a). |
| `last_frame_extent` | not declared | **W14 adds** `{"type":["integer","null"]}` — the T5 name, nullable, and explicitly distinct from interval duration. |
| `tail_measurement_ref` | not declared | **W14 adds** `{"type":"string"}`. |

W14 must keep A.13's `test_required_key_sets_are_exact` green: these are **properties only**, never
new `required` keys (R-02.f.2). The contract's FR-03 affected list explicitly includes the refinement
schema, so this additive delta is authorized.

FR-03's RED asserts observable outcomes only (absence of a state, absence of a measurement reference,
absence of a distinct `last_frame_extent`), so W2 remains free to choose the exact field names above;
W14 must publish the same names W2 consumes. The root pairs W2 and W14 on this and verifies both in
the same run.

## R-07.c — A.3 already enforces T2 for FR-02; no new field is needed

Appendix A.3 declares `frame_ordinal_basis` as an object with
`ordering: {"const":"presentation"}` and `dedupe_policy: {"const":"RETENTION"}`, and
`stream_index: {"type":"integer","minimum":0}`.

**Rulings:**

1. W1's verbatim restoration of A.3 makes T2's ordering/dedupe guarantee **schema-enforced**, not
   merely conventional. FR-02's GREEN inherits that enforcement and must not weaken it.
2. `stream_index` **is** the explicit selected-stream identity FR-02 requires; no new "selected
   stream" field is authorized. FR-02's work is to make the reported `stream_index` provably the
   *selected* stream actually measured from named bytes (and to fail closed when the container has
   unsupported/ambiguous timing), not to add a field.
3. Unsupported `ctts` / edit-list-origin / ambiguous multi-track cases fail closed by **refusing to
   emit a binding-eligible record** — they do not need schema vocabulary.
4. FR-02's duplicate-PTS requirement is satisfied by the retained-enumeration ordinal basis
   (`RETENTION` + `presentation`), which the restored schema pins.

## R-07.d — What FR-01 and FR-02 must NOT do to schemas

Neither FR-01 nor FR-02 adds, removes or renames a schema property or a `required` key. Every field
they need (`source_content_digest`, `stream_index`, `start_ticks`, `end_ticks`, `end_is_stream_tail`,
`time_base`, `method`, `frame_ordinal_basis`, `uncertainty`, `validation_results`,
`produced_by_gate3_refinement_attempt`) is already declared by Appendix A.3. If W2 believes otherwise,
it raises a gap to the root instead of editing `schemas/gate3/refinement.json` — W1 owns that file,
then W14.

## R-07.e — Non-claims

No authority added. Every rule is derived from the frozen Appendix A.3/A.8/A.13 bodies, contract
§4 FR-01/FR-02/FR-03 required results and acceptance clauses, and frozen invariants T2/T5.
