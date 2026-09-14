# L04 — Normative Appendix-A Schemas / Conformance (FR-10)

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `L04-normative-schemas` |
| Role | read-only discovery (separate-context child; no nested delegation) |
| Branch | `disc/L04-normative-schemas` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L04-normative-schemas` |
| Exact base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` (verified `git rev-parse HEAD`) |
| FR scope | FR-10 (MAJOR) — normative Appendix-A schema/conformance restoration |
| Write mode | memo only; no production/test/schema edit |
| Network | not used; no subagents |

## 2. Scope / question

Compare all twelve `schemas/gate3/*.json` (required/optional sets, closed vocabularies,
conditionals, record shape) against frozen authority (approved design + implementation-plan
Appendix A.1–A.12 + A.13 normative test module); characterise `src/gate3/schema_subset.py`;
identify the canonical contract blob mechanism and digest; produce the FR dependency order;
and supply empirically-RED conformance test designs plus a negative matrix.

## 3. Authority read

**FR-10 acceptance, verbatim** (`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:108-112`):

> ### FR-10 — Normative Appendix-A schema/conformance restoration
> **Severity:** MAJOR
> **Affected:** `schemas/gate3/*.json`, `schema_subset.py`, schema/contract tests.
> **Required result:** required/optional fields, vocabularies, conditionals and record shapes
> match frozen authority including repaired record shapes.
> **Acceptance:** normative positive examples validate and required negative matrix fails
> deterministically; canonical contract blob is unchanged.

Binding constraints cited: `schemas/gate3/AGENTS.md:8-11` ("Restore Gate-3 Appendix-A record
shapes; do not invent new architecture or silently rename frozen fields", "Schema changes must
have positive and negative conformance tests", "Repaired FR-03/04/06/08/11/14 record shapes
must be reflected consistently"); contract §3 evidence classes
`MEASURED|MATCHED|VISUALLY_OBSERVED|AUDIO_OBSERVED|EDITORIAL_INFERENCE` with `NOT_OBSERVED` a
state marker (contract:44-48); contract §6 line 167 "FR-10 must reflect repaired record shapes
from FR-03/04/06/08/11/14".

**Frozen normative schema bodies:** `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md`
§"Appendix A — Task 26 schema bodies (NORMATIVE; supersedes Task 26's shorthand)" lines
**7761–8127** (A.1–A.12), normative test module **A.13** lines **8129–8407**; canonical
vocabulary preamble lines 7769–7779. Reconciliation:
`reference/FINAL_RECONCILIATION.79b8b526.md:289-299` (`STATIC_REPAIR_REQUIRED`; "Candidate A's
schemas/tests are materially thinned/drifted"; "Candidate B contribution: none").

### Canonical contract blob authority

- Mechanism A (test form, plan Task 29 line 4915-4917):
  `subprocess.run(["git","hash-object","docs/architecture/CANONICAL_CONTRACTS.md"])`.
- Mechanism B (verifier self-check form, plan lines 5361-5368):
  `hashlib.sha1(b"blob " + str(p.stat().st_size).encode() + b"\0" + p.read_bytes()).hexdigest()`.
- **Observed digest `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`** — three independent
  computations agree exactly (`git hash-object` == hand-rolled SHA-1-over-git-blob ==
  `git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md`); file size 9755 bytes.
  Distinct from plain SHA-256 `87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa`.
- **MUST NOT change:** the bytes of `docs/architecture/CANONICAL_CONTRACTS.md` (hence blob
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`), and its §2/§3/§4 contract content
  (evidence classes, namespaced statuses, typed interval envelope). Companion blobs Task 29
  also pins: proposal `351a03d896d1b0171b6c66b3e6713d4791e62de3`, design spec
  `0e2a5a2b9669cd362360de7b936a458e214838fe`.
- **NOT_OBSERVED at base:** grep of `src/`, `tests/`, `scripts/` for
  `canonical_contract_blob|hash-object|hash_object` returns nothing. FR-10's acceptance phrase
  "canonical contract blob is unchanged" has **no enforcement surface today** — the Task 29
  test `test_canonical_contract_blob_is_unchanged` is absent from the current 7-line
  `tests/gate3/test_contract_compat.py`, and `MANDATORY_VERIFIER_CHECKS` in
  `src/gate3/verify.py:6` has only three entries (no blob check).

## 4. Observed current state

### 4.1 Commands run (exact)

```
cd <worktree>
git rev-parse HEAD                                     # ce4208037ea50c04984562f5e91af4e64a9f2ae2
python3 /tmp/l04/deep3.py                              # authority↔current structural diff (APPENDIX A parsed from plan)
PYTHONPATH=src python3 /tmp/l04/probe_pos.py           # authority-admitted positives vs current schemas
PYTHONPATH=src python3 /tmp/l04/probe_neg.py           # authority-invalid negatives vs current schemas
PYTHONPATH=src python3 /tmp/l04/probe_cond.py          # conditional matrix
PYTHONPATH=src python3 -m unittest discover -s /tmp/l04 -p 'a13_test_schemas.py' -v   # normative A.13 module
PYTHONPATH=src python3 -m unittest tests.gate3.test_schemas tests.gate3.test_contract_compat
git hash-object docs/architecture/CANONICAL_CONTRACTS.md
```

Probes live only under `/tmp/l04/` (never in the repo). Baseline of the **current** repo test
modules is green: `Ran 5 tests ... OK`.

### 4.2 Summary counts

- **37 atomic schema discrepancies** across **9 of 12** schema files. Clean against Appendix A:
  `prerevision.json`, `fixture_attestation.json`, `run_manifest.json`.
- 1 validator capability gap (`minItems` unsupported but authority-required).
- 1 normative-test regression (A.13's 18-test module replaced by a 3-test module).
- 1 producer-signature drift blocking A.13 (`PreRevisionRecord`).

### 4.3 Per-schema discrepancy table

| # | Schema | Field / construct | Current state (file:line) | Authority state (plan line) | Direction |
| --- | --- | --- | --- | --- | --- |
| 1 | ingress_candidate | `invocation_provenance.rank` | absent (`schemas/gate3/ingress_candidate.json:98-134`) | `{"type":["integer","null"]}` (7830) | missing property |
| 2 | ingress_candidate | `invocation_provenance.score` | absent (same) | `{"type":["number","null"]}` (7831) | missing property |
| 3 | ingress_candidate | `stream_index.minimum` | `0` (193) | none — `{"type":"integer"}` (7803) | extra keyword (over-strict) |
| 4 | refinement | `method` | `{"type":"object"}` (26-28) | `additionalProperties:false`, `required:[tool,derivation,retained_enumeration]`, `tool:object`,`derivation:string`,`retained_enumeration:boolean` (7883-7886) | missing conditional/structure |
| 5 | refinement | `time_base` | `{"type":"object"}` (61-63) | `additionalProperties:false`, `required:[num,den]`, both integer (7881-7882) | missing structure |
| 6 | refinement | `frame_ordinal_basis` | `{"type":["object","null"]}` (20-25) | `additionalProperties:false`, `ordering` `const "presentation"`, `dedupe_policy` `const "RETENTION"` (7887-7888) | missing structure + wrong vocabulary missing |
| 7 | refinement | `supersedes` | absent | `{"type":"string"}` (7893) | missing property |
| 8 | refinement | `superseded_by` | absent | `{"type":"string"}` (7893) | missing property |
| 9 | editorial_decision | `decision_wall_clock_utc` | absent (`editorial_decision.json:4-53`) | `{"type":"string"}` (7918) | missing property |
| 10 | editorial_decision | `supersedes` | absent | `{"type":"string"}` (7919) | missing property |
| 11 | editorial_decision | `superseded_by` | absent | `{"type":"string"}` (7919) | missing property |
| 12 | presentation_manifest | `ordering_policy.minLength` | absent (17-19) | `minLength:1` (7935) | missing keyword |
| 13 | presentation_manifest | `tie_break_policy.minLength` | absent (29-31) | `minLength:1` (7936) | missing keyword |
| 14 | edit_plan_revision | `producer_attempt_ref` | absent (`edit_plan_revision.json:4-53`) | `{"type":"string"}` (7962) | missing property |
| 15 | edit_plan_revision | `policy_decision_ref` | absent | `{"type":"string"}` (7962) | missing property |
| 16 | timeline_placement | `timeline_domain` | `{"type":"object"}` (32-34) | `additionalProperties:false`, `required:[domain_id,time_base]`, nested `time_base` `required:[num,den]` (7983-7988) | missing structure |
| 17 | timeline_placement | `source_interval_ref.minLength` | absent (29-31) | `minLength:1` (7978) | missing keyword |
| 18 | timeline_placement | `editorial_decision_ref.minLength` | absent (5-7) | `minLength:1` (7979) | missing keyword |
| 19 | timeline_placement | `mapping_artifact_ref.minLength` | absent (11-13) | `minLength:1` (7982) | missing keyword |
| 20 | mapping_artifact | `digest_algorithm` | absent (`mapping_artifact.json:4-73`) | `{"type":"string"}` (8006) | missing property |
| 21 | mapping_artifact | `params` | absent | `{"type":"object"}` (8014) | missing property |
| 22 | mapping_artifact | `parent_artifact_digest` | absent | `{"type":"string"}` (8019) | missing property |
| 23 | mapping_artifact | `from_domain` | absent | canonical `time_domain` enum (8020) | missing property + vocabulary |
| 24 | mapping_artifact | `to_domain` | absent | canonical `time_domain` enum (8021) | missing property + vocabulary |
| 25 | mapping_artifact | `digest.minLength` | absent (11-13) | `minLength:1` (8005) | missing keyword |
| 26 | mapping_artifact | `parents.minItems` | absent (46-51) | `minItems:1` (8007) | missing keyword (**validator cannot enforce**) |
| 27 | mapping_artifact | `producer_attempt_id.minLength` | absent (52-54) | `minLength:1` (8008) | missing keyword |
| 28 | mapping_artifact | `retention.minLength` | absent (64-66) | `minLength:1` (8009) | missing keyword |
| 29 | mapping_artifact | `availability.minLength` | absent (8-10) | `minLength:1` (8010) | missing keyword |
| 30 | qc_report | `checks[]` items | `{"type":"array"}` — items unconstrained (31-33) | items object `additionalProperties:false`, `required:[check,result,evidence_class]`, `check:string`, `result` enum `PASS|FAIL|NOT_RUN`, `evidence_class` canonical enum (8037-8041) | missing structure + vocabulary |
| 31 | qc_report | `render_artifact_ref` | absent (27-63) | `{"type":"string"}` (8044) | missing property |
| 32 | verifier_attestation | `residual` | absent (`verifier_attestation.json:4-70`) | `{"type":["integer","null"]}` (8078) | missing property |
| 33 | verifier_attestation | `tool_and_runtime_identity` | absent | `{"type":"object"}` (8079) | missing property |
| 34 | verifier_attestation | `verifier_attempt_id.minLength` | absent (64-66) | `minLength:1` (8069) | missing keyword |
| 35 | cross-cutting | `minItems` keyword | no branch in `schema_subset.py` (whole file 1-41) | authority A.8 uses it (8007) | validator gap → silently ignored |
| 36 | cross-cutting | normative A.13 module | `tests/gate3/test_schemas.py` is 17 lines / **3** tests | plan A.13 = 18 named tests (8129-8407) | missing conformance suite |
| 37 | cross-cutting | `PreRevisionRecord` signature | `revision_resolution` required positional (`src/gate3/prerevision.py:6`) | A.13 calls `PreRevisionRecord("pr1", occurrence_ref="drive://x")` (8376) | producer drift blocking A.13 |

### 4.4 `src/gate3/schema_subset.py` — implementation and silent ignores

`validate(instance, schema, path="$")` returns a list of error strings; `_validate` walks the
instance/schema pair. **Supported** (branch, line): `type` incl. type-list + bool-excluded
int/number (9-15, 19-22); `const` (23); `enum` (24); `minLength` for `str` (25); `minimum` for
non-bool `int` (26); `allOf` with `if`/`then` (27-30); `required` (32-33);
`additionalProperties: false` (35-37); `properties` (38-39); `items` (40-41). Line 18
(`if not isinstance(schema,dict): return`) means a non-dict schema silently passes.

**Silently ignored** (no branch anywhere): `minItems`, `maxItems`, `uniqueItems`, `pattern`,
`maxLength`, `maximum`, `exclusiveMinimum/Maximum`, `multipleOf`, `format`, `oneOf`, `anyOf`,
`not`, `$ref`/`$defs`, `patternProperties`, `propertyNames`, `dependentRequired`,
`minProperties`, `maxProperties`, `else` (line 29 applies only `then`), and **top-level
`if`/`then`** (recognised only when nested inside `allOf`, line 27). Empirically confirmed:
`{"type":"object","properties":{"xs":{"type":"array","minItems":1,...},"s":{"type":"string","pattern":"..."}}}`
against `{"xs":[],"s":"ZZZ"}` returns `[]`; a `$ref`-only subschema returns `[]`; a `oneOf`-only
subschema returns `[]`.

Plan Task 26 (lines 355-361) declares the intended support set as exactly
`type, required, properties, additionalProperties, enum, const, items, minLength, minimum,
allOf with if/then`. **The only authority-required keyword outside that declared set is
`minItems` (A.8 `parents`)** — an internal inconsistency in the frozen authority that FR-10 must
resolve by adding `minItems` to the validator (minimal extension) rather than by weakening A.8.

Crucially, the current validator **does** enforce nested `additionalProperties`/`required`
because `_validate` recurses through `properties`/`items` at any depth — so the 37 discrepancies
are schema-content defects, not validator-blindness, except #35.

## 5. Gap analysis per schema

- **ingress_candidate (#1-3):** structurally complete vs A.1 except `invocation_provenance.rank`
  / `score`. This is not cosmetic: design §6 requires provider rank/score to be preserved as
  *invocation-scoped provenance*, and `src/gate3/ingress.py:79` already records the downgrade
  code `RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE` — but
  `INVOCATION_PROVENANCE_SHAPE` (`ingress.py:20,31,34`) omits rank/score and `_valid_provenance`
  requires *exact* key equality, so the design's downgrade is currently **unrepresentable**.
  FR-05 owns the producer; FR-10 owns the A.1 property. `stream_index.minimum` is stricter than
  authority and matches FR-05's non-negative reject predicate: recommend **keep and record** the
  deliberate deviation, do not silently delete.
- **refinement (#4-8):** the worst file — `method`, `time_base`, `frame_ordinal_basis` are
  unconstrained objects. `frame_ordinal_basis` is the T2/FR-02 surface: authority pins
  `ordering="presentation"` and `dedupe_policy="RETENTION"`; today
  `{"ordering":"decode_order","dedupe_policy":"DROP_DUPLICATES"}` validates. `method.retained_
  enumeration` is the design §9 requirement that a `source_frame` binding needs a retained
  presentation-order enumeration. The runtime producer
  (`src/gate3/refinement.py:55-62`) already emits the authority shape, so tightening is
  producer-compatible (it emits `frame_ordinal_basis: None` for `source_pts`, which authority's
  `["object","null"]` admits).
- **editorial_decision (#9-11) / edit_plan_revision (#14-15):** missing supersession/provenance
  identity (`supersedes`, `superseded_by`, `decision_wall_clock_utc`, `producer_attempt_ref`,
  `policy_decision_ref`). Authority A.4/A.6 admit them; current `additionalProperties:false`
  therefore **rejects** any FR-11-repaired record. These are hard cross-FR blockers, not
  preferences.
- **presentation_manifest (#12-13):** design §12 requires a durable ordering and tie-break
  policy; `minLength:1` is the only enforcement that they are non-empty. No FR owns this file.
- **timeline_placement (#16-19):** `timeline_domain` unconstrained → T11 domain identity
  (`domain_id` + rational `time_base`) is unenforced; `{}` validates today. The producer
  (`src/gate3/placement.py:12`) already emits the full shape.
- **mapping_artifact (#20-29):** the largest field loss. `params`, `digest_algorithm`,
  `parent_artifact_digest`, `from_domain`, `to_domain` are A.8-admitted; `from_domain`/
  `to_domain` carry the canonical `time_domain` enum and are the FR-12 comparability metadata.
  All `minLength`/`minItems` guards are missing, so empty `digest`/`retention`/`availability`/
  `producer_attempt_id` and `parents:[]` validate.
- **qc_report (#30-31):** the conditional (technical `PASS` ⇒ `verifier_attestation_ref`) is
  **present and works** (observed: `["$: missing required 'verifier_attestation_ref'"]` without,
  `[]` with). What is missing is the per-check closed record — `checks` has no `items` schema,
  so FR-14's "every deterministic support item consumed for technical PASS is independently
  admissibly verified" has no structural carrier: arbitrary/empty/extra-key check objects and
  out-of-vocabulary `result` tokens all validate.
- **verifier_attestation (#32-34):** missing `tool_and_runtime_identity` (design §11
  "tool_and_runtime_identity"; contract FR-06 "runtime/tool identity") and `residual` (design §11
  "residual / tolerance (if any)"). The runtime producer
  (`src/gate3/verify.py:30`) emits neither, so these are FR-06 producer+verifier changes; A.10
  admits both as optional properties.
- **prerevision / fixture_attestation / run_manifest (0 diffs):** byte-shape conformant to A.2 /
  A.11 / A.12. `run_manifest` is nonetheless FR-08-owned; `prerevision` is FR-11-owned and has
  the producer-signature drift (#37) that breaks the normative A.13 module.

## 6. RED test design

### 6.1 Test file / ownership

`tests/gate3/test_schemas.py` (FR-10 owns it per `FINAL_RECONCILIATION.79b8b526.md:295`) plus
`tests/gate3/test_contract_compat.py` for the blob guard. Step 1 of FR-10 is to restore the
**normative A.13 module verbatim** (plan 8129-8407, 18 tests). Observed: A.13 extracted verbatim
to `/tmp/l04/a13_test_schemas.py` and run against current schemas gives **17 ok / 1 ERROR** —
proving A.13 alone is *insufficient*, because it only compares top-level required-key sets and
token vocabularies and is blind to every nested-shape/keyword discrepancy (#4-#34). FR-10 must
add the nested cases below on top of A.13.

### 6.2 Designed tests (positive)

| Test file | Function | Payload | Exact assertion | Pre-fix failure mode |
| --- | --- | --- | --- | --- |
| `tests/gate3/test_schemas.py` | `test_A10_attestation_admits_runtime_identity_and_residual` | valid A.10 record + `"residual":0` + `"tool_and_runtime_identity":{"tool":"ffprobe","runtime":"py3.12"}` | `self.assertEqual(validate(rec, schema("verifier_attestation")), [])` | two `additional property ... not admitted` errors |
| same | `test_A8_mapping_admits_params_domains_and_digest_algorithm` | valid A.8 record + `digest_algorithm`,`params`,`from_domain":"timeline_time"`,`to_domain":"rendered_output"`,`parent_artifact_digest` | `assertEqual(..., [])` | five `additional property ... not admitted` errors |
| same | `test_A6_plan_admits_producer_and_policy_refs` | valid A.6 record + `producer_attempt_ref`,`policy_decision_ref` | `assertEqual(..., [])` | two additional-property errors |
| same | `test_A4_decision_admits_supersession_and_wall_clock` | valid A.4 record + `supersedes`,`superseded_by`,`decision_wall_clock_utc` | `assertEqual(..., [])` | three additional-property errors |
| same | `test_A3_refinement_admits_supersession` | valid A.3 record + `supersedes`,`superseded_by` | `assertEqual(..., [])` | two additional-property errors |
| same | `test_A9_qc_admits_render_artifact_ref` | valid A.9 record + `render_artifact_ref` | `assertEqual(..., [])` | one additional-property error |
| same | `test_A1_ingress_admits_invocation_rank_and_score` | valid A.1 record with `invocation_provenance` incl. `"rank":1,"score":0.9` | `assertEqual(..., [])` | two additional-property errors on `.invocation_provenance` |
| same | `test_A3_authority_shaped_producer_output_validates` | `gate3.refinement.refine(...)` live output over a `PtsTable` | `assertEqual(validate(record, schema("refinement")), [])` after tightening | pre-fix passes vacuously; must be paired with the negatives below |

### 6.3 Designed tests (negative matrix — four classes)

| Class | Test file / function | Payload | Assertion | Current (pre-fix) |
| --- | --- | --- | --- | --- |
| missing required (nested) | `test_A3_refinement_method_requires_tool_derivation_retained_enumeration` | valid A.3 with `"method":{}` | `assertEqual(validate(...), [])` → **must** become `assertIn("missing required 'tool'", "".join(errs))` i.e. non-empty | **FALSE-ACCEPT** (empty list) |
| missing required (nested) | `test_A3_refinement_time_base_requires_num_and_den` | valid A.3 with `"time_base":{}` | errors non-empty | **FALSE-ACCEPT** |
| missing required (nested) | `test_A7_timeline_domain_requires_domain_id_and_time_base` | valid A.7 with `"timeline_domain":{}` | errors non-empty | **FALSE-ACCEPT** |
| missing required (nested) | `test_A9_qc_check_requires_check_result_evidence_class` | valid A.9 with `"checks":[{}]` | errors non-empty | **FALSE-ACCEPT** |
| extra field | `test_A9_qc_check_item_closes_unknown_fields` | `"checks":[{"check":"T1","result":"PASS","evidence_class":"MEASURED","extra":1}]` | errors non-empty | **FALSE-ACCEPT** |
| extra field (control) | `test_A9_qc_report_closes_unknown_fields` | valid A.9 + `"zzz":1` | errors non-empty | correctly RED already |
| invalid vocabulary token | `test_A9_qc_check_result_uses_closed_vocabulary` | `"checks":[{"check":"T1","result":"TOTALLY_BOGUS","evidence_class":"MEASURED"}]` | errors non-empty | **FALSE-ACCEPT** |
| invalid vocabulary token | `test_A3_frame_ordinal_basis_pins_T2_presentation_retention` | valid A.3 with `time_domain="source_frame"`, `"frame_ordinal_basis":{"ordering":"decode_order","dedupe_policy":"DROP_DUPLICATES"}` | errors non-empty | **FALSE-ACCEPT** |
| invalid vocabulary token (control) | `test_A1_time_domain_uses_canonical_vocabulary_only` | valid A.1 with `time_domain":"invented"` | errors non-empty | correctly RED already |
| conditional violation (control) | `test_A9_technical_pass_requires_attestation_ref` | `{qc_scope:"technical",edit_qc_status:"PASS"}` w/o ref | errors non-empty | correctly RED already |
| conditional violation (control) | `test_A1_source_domain_requires_time_base_or_rate` | `time_domain:"source_pts"` w/o `time_base_or_rate` | errors non-empty | correctly RED already |
| conditional violation (control) | `test_A1_mapped_domain_requires_mapping_artifact_ref` | `time_domain:"proxy_time"` w/o `mapping_artifact_ref` | errors non-empty | correctly RED already |
| empty-string guards | `test_A8_A5_A10_nonempty_identity_fields` | A.8 `digest:"","retention":"","availability":"","producer_attempt_id":""`; A.5 `ordering_policy:"",tie_break_policy:""`; A.10 `verifier_attempt_id:""` | errors non-empty | **FALSE-ACCEPT** (5 mapping + 2 presentation + 1 attestation) |
| minItems (validator gap) | `test_A8_mapping_parents_requires_at_least_one_parent` | valid A.8 with `"parents":[]` | errors non-empty | **FALSE-ACCEPT** — requires `minItems` support in `schema_subset.py`, not only the schema keyword |
| conditional (FR-10 must not regress) | `test_A3_frame_ordinal_basis_null_admitted_for_source_pts` | valid A.3 `time_domain:"source_pts"`, `"frame_ordinal_basis":null` | `assertEqual(..., [])` | passes pre-fix; guards against over-tightening |

### 6.4 OBSERVED failure text (empirical, base SHA `ce420803…`)

Positive cases — `PYTHONPATH=src python3 /tmp/l04/probe_pos.py`:

```
[REJECTED-BY-CURRENT-SCHEMA (RED)] A.10 verifier_attestation: authority-admitted tool_and_runtime_identity+residual
        $: additional property 'residual' not admitted
        $: additional property 'tool_and_runtime_identity' not admitted
[REJECTED-BY-CURRENT-SCHEMA (RED)] A.8 mapping_artifact: authority-admitted params/from_domain/to_domain/digest_algorithm/parent_artifact_digest
        $: additional property 'digest_algorithm' not admitted
        $: additional property 'params' not admitted
        $: additional property 'from_domain' not admitted
        $: additional property 'to_domain' not admitted
        $: additional property 'parent_artifact_digest' not admitted
[REJECTED-BY-CURRENT-SCHEMA (RED)] A.6 edit_plan_revision: authority-admitted producer_attempt_ref+policy_decision_ref
        $: additional property 'producer_attempt_ref' not admitted
        $: additional property 'policy_decision_ref' not admitted
[REJECTED-BY-CURRENT-SCHEMA (RED)] A.4 editorial_decision: authority-admitted supersedes/superseded_by/decision_wall_clock_utc
        $: additional property 'supersedes' not admitted
        $: additional property 'superseded_by' not admitted
        $: additional property 'decision_wall_clock_utc' not admitted
[REJECTED-BY-CURRENT-SCHEMA (RED)] A.3 refinement: authority-admitted supersedes/superseded_by
        $: additional property 'supersedes' not admitted
        $: additional property 'superseded_by' not admitted
[REJECTED-BY-CURRENT-SCHEMA (RED)] A.9 qc_report: authority-admitted render_artifact_ref
        $: additional property 'render_artifact_ref' not admitted
[REJECTED-BY-CURRENT-SCHEMA (RED)] A.1 ingress_candidate: authority-admitted invocation_provenance rank/score
        $.invocation_provenance: additional property 'rank' not admitted
        $.invocation_provenance: additional property 'score' not admitted

POSITIVE-CASE RED COUNT: 7/7
```

Negative matrix — `PYTHONPATH=src python3 /tmp/l04/probe_neg.py`:

```
== NEGATIVE MATRIX: authority-invalid payloads the current validator ADMITS ==
[FALSE-ACCEPT / RED] A.3 refinement.method={} (authority requires tool+derivation+retained_enumeration)
[FALSE-ACCEPT / RED] A.3 refinement.method missing retained_enumeration
[FALSE-ACCEPT / RED] A.3 refinement.time_base={} (authority requires num+den, no extras)
[FALSE-ACCEPT / RED] A.3 refinement.frame_ordinal_basis invalid T2 ordering/dedupe
[FALSE-ACCEPT / RED] A.7 timeline_placement.timeline_domain={} (authority requires domain_id+time_base)
[FALSE-ACCEPT / RED] A.7 timeline_placement.timeline_domain.time_base={}
[FALSE-ACCEPT / RED] A.7 timeline_placement.source_interval_ref='' (authority minLength 1)
[FALSE-ACCEPT / RED] A.7 timeline_placement.mapping_artifact_ref='' (authority minLength 1)
[FALSE-ACCEPT / RED] A.7 timeline_placement.editorial_decision_ref='' (authority minLength 1)
[FALSE-ACCEPT / RED] A.9 qc_report.checks[0].result='TOTALLY_BOGUS' (authority enum)
[FALSE-ACCEPT / RED] A.9 qc_report.checks[0]={} (authority required check+result+evidence_class)
[FALSE-ACCEPT / RED] A.9 qc_report.checks[0] missing evidence_class
[FALSE-ACCEPT / RED] A.9 qc_report.checks[0] extra field
[FALSE-ACCEPT / RED] A.8 mapping_artifact.parents=[] (authority minItems 1)
[FALSE-ACCEPT / RED] A.8 mapping_artifact.digest='' (authority minLength 1)
[FALSE-ACCEPT / RED] A.8 mapping_artifact.retention='' (authority minLength 1)
[FALSE-ACCEPT / RED] A.8 mapping_artifact.availability='' (authority minLength 1)
[FALSE-ACCEPT / RED] A.8 mapping_artifact.producer_attempt_id='' (authority minLength 1)
[FALSE-ACCEPT / RED] A.5 presentation_manifest.ordering_policy='' (authority minLength 1)
[FALSE-ACCEPT / RED] A.5 presentation_manifest.tie_break_policy='' (authority minLength 1)
[FALSE-ACCEPT / RED] A.10 verifier_attestation.verifier_attempt_id='' (authority minLength 1)

NEGATIVE FALSE-ACCEPT RED COUNT: 21/21

== CONTROL: conditional already enforced ==
qc_report technical PASS without verifier_attestation_ref -> ["$: missing required 'verifier_attestation_ref'"]
qc_report technical PASS WITH  verifier_attestation_ref -> []

== CONTROL: missing-required / extra-field already enforced ==
qc_report missing artifact_id -> ["$: missing required 'artifact_id'"]
qc_report extra field -> ["$: additional property 'zzz' not admitted"]

== CONTROL: schema_subset silently ignores minItems/maxItems/pattern/$ref/oneOf ==
minItems=1 violated, pattern violated -> []
$ref-only subschema -> []
oneOf-only subschema  -> []
```

Normative A.13 module — `PYTHONPATH=src python3 -m unittest discover -s /tmp/l04 -p 'a13_test_schemas.py' -v`:

```
Ran 18 tests in 0.261s
FAILED (errors=1)

ERROR: test_representative_RUNTIME_records_conform_to_their_schemas (a13_test_schemas.TestSchemas...)
  File "/tmp/l04/a13_test_schemas.py", line 245, in test_representative_RUNTIME_records_conform_to_their_schemas
    prerevision = PreRevisionRecord("pr1", occurrence_ref="drive://x").to_record()
TypeError: PreRevisionRecord.__init__() missing 1 required positional argument: 'revision_resolution'
```

## 7. Write-collision file list (per schema file → owning FR)

Every schema file is inside FR-10's declared affected set, so all twelve are shared surfaces.

| Path | Other FR(s) that also own it (contract §4 / reconciliation) | Collision risk |
| --- | --- | --- |
| `schemas/gate3/ingress_candidate.json` | FR-05 (`ingress.py`, ingress schema/tests) | HIGH — rank/score property needs FR-05 producer change |
| `schemas/gate3/prerevision.json` | FR-11 (`prerevision.py`, related schemas) | HIGH |
| `schemas/gate3/refinement.json` | FR-01, FR-02, FR-03 (refinement schema/tests) | HIGH |
| `schemas/gate3/editorial_decision.json` | FR-11 (`editorial.py`, related schemas) | HIGH |
| `schemas/gate3/edit_plan_revision.json` | FR-11 (`plan.py`), FR-13 (`plan.py`) | HIGH |
| `schemas/gate3/timeline_placement.json` | FR-13, FR-15 (`placement.py`, related schemas) | MEDIUM |
| `schemas/gate3/mapping_artifact.json` | FR-04 (mapping schema), FR-12 (admissible mapping metadata), FR-15 | HIGH |
| `schemas/gate3/qc_report.json` | FR-14 (verifier/QC schema/tests), FR-15 (`qc.py`) | HIGH |
| `schemas/gate3/verifier_attestation.json` | FR-06 (attestation schema), FR-15 | HIGH |
| `schemas/gate3/run_manifest.json` | FR-08 (run-manifest schema/tests) | MEDIUM (shape conformant today) |
| `schemas/gate3/presentation_manifest.json` | none | LOW — FR-10 exclusive |
| `schemas/gate3/fixture_attestation.json` | none named (design §14) | LOW — FR-10 exclusive |
| `src/gate3/schema_subset.py` | none | LOW — FR-10 exclusive |
| `tests/gate3/test_schemas.py` | none other | LOW — FR-10 exclusive |
| `tests/gate3/test_contract_compat.py` | FR-06 (contract tests) | MEDIUM — blob guard shared with FR-06 |

## 8. Candidate-B observations

Candidate B SHA `5a983d1487a879751b594fb59d53a317614d8092` is present locally
(`git cat-file -t` → `commit`), but **not inspected file-by-file** in this lane (read scope
limited to the L04 worktree; no network). Authority rulings that bound B's use here:
contract §5 (lines 152, 156) — "B2 adversarial matrix | TEST_ONLY | supplement A's stronger
normative historical regression" and "current B M-8 validator | REJECT | do not port unchanged";
reconciliation line 299 — FR-10 "Candidate B contribution: none". Conclusion: **do not port any
B schema file or B validator**; at most B's mutation-battery cases may be *transcribed* into the
FR-10 negative matrix as test inputs (not as validator code). Verified base-SHA blob for
`schemas/gate3/ingress_candidate.json` = `e7512e41a402fe9c984279cc26e7651ff47885de` as a
B-comparison anchor if a later lane inspects B.

## 9. Risks / NOT_OBSERVED

- **Authority ordering tension (RISK, high).** Contract §6 line 167 and §"FR-10 must reflect
  repaired record shapes from FR-03/04/06/08/11/14" place FR-10 *after* those FRs, while the
  reconciliation repair order (lines 435-449) places **FR-10 in Phase P2**, before FR-06/08/11/14.
  Recommended resolution: FR-10 restores `schemas/gate3/*.json` to the **already-frozen**
  A.1–A.12 bodies immediately (P2), because A.1–A.12 already admit the fields FR-06/08/11/14 need
  (`tool_and_runtime_identity`, `residual`, `supersedes`/`superseded_by`, `producer_attempt_ref`,
  `policy_decision_ref`, per-check record); then re-open FR-10 for a **final reconciliation pass**
  after FR-06/08/11/14 land to absorb any shape those producers add beyond Appendix A. Otherwise
  those FRs will hit `additionalProperties:false` rejections of their own honest output (already
  proven today by the 7/7 positive RED cases).
- **`minItems` authority/validator inconsistency (RISK, high).** A.8 requires `minItems:1` while
  plan Task 26's declared validator subset (line 358-361) omits `minItems`; restoring A.8 verbatim
  without extending `schema_subset.py` leaves `parents:[]` admitted and the FR-10 acceptance
  ("required negative matrix fails deterministically") unmet.
- **A.13 sufficiency (RISK, medium).** A.13 passes 17/18 today. Restoring A.13 alone cannot close
  FR-10; the nested-shape cases in §6.3 are required. The 1 error is producer drift (#37), so
  FR-10 cannot even run A.13 until FR-11 restores
  `PreRevisionRecord(record_id, occurrence_ref, revision_resolution="PENDING")`.
- **Blob enforcement absent (RISK, medium).** "canonical contract blob is unchanged" is currently
  unenforced; FR-10/FR-06 must add both the Task 29 test and the verifier self-check. Note
  `docs/superpowers/plans/...implementation.md` itself is NOT blob-pinned and may drift from
  Appendix A — FR-10 should read Appendix A from the pinned design/plan revision, not from a
  moving plan file.
- **NOT_OBSERVED:** real-media/protected-media execution, provider/model behavior, Candidate B
  schema contents, and runtime behaviour of any repaired schema. No network used. No schema,
  production or test file was modified by this lane. `stream_index.minimum` (#3) is a
  stricter-than-authority deviation whose retention is a deliberate owner/main-agent decision,
  not a lane ruling.

## 10. Handoff

- **Verdict:** `STATIC_REPAIR_REQUIRED` (confirms reconciliation line 139/293-299). FR-10 is real
  and materially larger than a field-list diff: 37 atomic discrepancies in 9/12 schema files, one
  validator capability gap, one missing 18-test normative module, and one blocking producer drift.
- **Highest-value first moves for the FR-10 writer:** (1) restore the A.13 module verbatim and
  fix the `PreRevisionRecord` signature with FR-11; (2) extend `schema_subset.py` with `minItems`;
  (3) restore A.1–A.12 bodies verbatim; (4) add the seven positive-admission tests and the four
  negative-matrix classes in §6 before touching producers; (5) add the contract-blob test to
  `tests/gate3/test_contract_compat.py`.
- **Cross-FR dependencies to sequence:** FR-11 must fix `prerevision.py` signature before A.13 can
  run; FR-05 must widen `INVOCATION_PROVENANCE_SHAPE` for A.1 rank/score to be *reachable*; FR-06
  must emit `tool_and_runtime_identity`/`residual`; FR-04/FR-12 must emit `from_domain`/
  `to_domain`/`params` if mapping comparability uses them; FR-14 must keep `checks` items
  conformant; FR-08 keeps `run_manifest.json` pinned.
- **Dependency-ordered FR-10 change list:** (i) `src/gate3/schema_subset.py` — add `minItems`
  [FR-10 only, no dependency]; (ii) `presentation_manifest.json`, `fixture_attestation.json`,
  `timeline_placement.json` [no producer-shape dependency, FR-13/FR-15 informational];
  (iii) `ingress_candidate.json` [after FR-05]; (iv) `refinement.json` [after FR-01/FR-02/FR-03];
  (v) `mapping_artifact.json` [after FR-04/FR-12]; (vi) `verifier_attestation.json` [after FR-06];
  (vii) `run_manifest.json` [after FR-08]; (viii) `edit_plan_revision.json`,
  `editorial_decision.json`, `prerevision.json` [after FR-11]; (ix) `qc_report.json`
  [after FR-14]; (x) final FR-10 reconciliation pass after FR-06/08/11/14 before FR-15.
- **Memo commit:** this file only. Probes remain at `/tmp/l04/` (throwaway).
