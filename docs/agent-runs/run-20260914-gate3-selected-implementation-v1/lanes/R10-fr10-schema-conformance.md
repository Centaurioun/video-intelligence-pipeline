# Lane R10-fr10-schema-conformance

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R10-fr10-schema-conformance` |
| Kind | **RED** (tests only; no production/schema edit) |
| FR scope | FR-10 (MAJOR) — normative Appendix-A schema/conformance restoration, **phase-1 FRONT** per root R-03.1 |
| Branch | `red/R10-fr10-schema-conformance` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R10-fr10-schema-conformance` |
| Exact base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` (verified `git rev-parse HEAD`) |
| Head SHA (deliverable commit) | `e78f0de297b2b2246dfd1b07a2ac6c253be96300` — "red(gate3): FR-10 phase-1 RED conformance matrix (R10)" |
| Network / subagents | none used; no nested delegation |

## 2. Scope and question answered

I was asked, as the phase-1 FRONT RED lane for FR-10, to author a new test-only module that
(a) carries the normative Appendix A.13 test **verbatim**, (b) restores — as observed RED — the
positive-admission gap (authority-admitted records the current schemas reject), (c) restores the
negative conformance gap (authority-invalid records the current validator falsely accepts),
(d) isolates the cross-cutting `minItems` validator capability gap, and (e) asserts the canonical
closed vocabularies including the `NOT_OBSERVED`-is-not-an-`edit_qc_status` rule. I did **not**
edit any schema, any production file, or `tests/gate3/test_schemas.py`; I did not implement
GREEN; I did not touch the canonical-contract blob surface (`tests/gate3/test_contract_compat.py`
is outside my two writable paths).

## 3. Authority read

Files read at base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:

- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (all;
  §4 RED requirements, §6 memo format).
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-01-appendix-a13-baseline-probe.md`
  (all; A.13 = `Ran 18 tests ... FAILED (errors=1)`, `PreRevisionRecord` cross-FR ownership
  R-01.c).
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-03-fr10-sequencing-correction.md`
  (all; **R-03.1 binds this lane**: "one FR-10-FRONT lane restores the twelve
  `schemas/gate3/*.json` files to the **verbatim** Appendix A.1–A.12 bodies"; my RED lane is the
  phase-1 front, and the A.13 replacement of `test_schemas.py` is a GREEN step not mine).
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L04-normative-schemas.md`
  (all; 37 atomic discrepancies, 7/7 positive RED, 21/21 negative false-accept, `minItems` gap).
- `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §3, §4 (FR-10), §6, §8.
- `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` **Appendix A**
  lines 7761–8127 (A.1–A.12 bodies) and **A.13** lines 8129–8407.
- `tests/gate3/AGENTS.md`, `schemas/gate3/AGENTS.md`.

**FR-10 acceptance, verbatim** (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:108-112` at base SHA):

> ### FR-10 — Normative Appendix-A schema/conformance restoration
> **Severity:** MAJOR
> **Affected:** `schemas/gate3/*.json`, `schema_subset.py`, schema/contract tests.
> **Required result:** required/optional fields, vocabularies, conditionals and record shapes
> match frozen authority including repaired record shapes.
> **Acceptance:** normative positive examples validate and required negative matrix fails
> deterministically; canonical contract blob is unchanged.

**Binding schema rule, verbatim** (`schemas/gate3/AGENTS.md:8-11`):

> - Restore Gate-3 Appendix-A record shapes; do not invent new architecture or silently rename frozen fields.
> - Required/optional fields, vocabularies, conditionals, provenance fields and evidence states must match governing authority.
> - Schema changes must have positive and negative conformance tests.
> - Repaired FR-03/04/06/08/11/14 record shapes must be reflected consistently.

**Canonical evidence classes** (contract §3): `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`,
`AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is a state marker, not an evidence class.
Appendix A preamble line 7775: `edit_qc_status`: `DRAFT | REFINED | REVIEWED | RENDERED | PASS |
REVISE | BLOCKED` (NOT_OBSERVED is **not** a value).

## 4. Observed facts

All commands run from the lane worktree with `PYTHONPATH=src` unless stated.

### 4.1 Base-state invariance vs L04's probe base

```
$ git diff --stat ce4208037ea50c04984562f5e91af4e64a9f2ae2..HEAD -- schemas/ src/gate3/schema_subset.py tests/gate3/
(empty)
```

L04 measured at `ce420803…`; that SHA and this lane's base `1ef3d1c…` differ only in
`docs/agent-runs/**` (14 files). Every L04 schema/subset/test measurement therefore transfers
unchanged to this base. `git status --short` at start: clean.

### 4.2 A.13 verbatim extraction and baseline

```
$ sed -n '8132,8406p' docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md > /tmp/r10/a13_body.py
$ wc -l -c /tmp/r10/a13_body.py
     275   16917 /tmp/r10/a13_body.py
$ sha1sum /tmp/r10/a13_body.py
8da8fe60b744d7ad084184db258c54a2bb956963  /tmp/r10/a13_body.py
$ cp /tmp/r10/a13_body.py /tmp/r10/tests/test_schemas_a13.py && touch /tmp/r10/tests/__init__.py
$ PYTHONPATH=src python3 -m unittest discover -s /tmp/r10/tests -t /tmp/r10 -p 'test_schemas_a13.py' -v
Ran 18 tests in 0.227s
FAILED (errors=1)
ERROR: test_representative_RUNTIME_records_conform_to_their_schemas
  File "/tmp/r10/tests/test_schemas_a13.py", line 245, in test_representative_RUNTIME_records_conform_to_their_schemas
    prerevision = PreRevisionRecord("pr1", occurrence_ref="drive://x").to_record()
TypeError: PreRevisionRecord.__init__() missing 1 required positional argument: 'revision_resolution'
```

This reproduces root R-01 exactly. `src/gate3/prerevision.py:6` declares
`record_id:str; occurrence_ref:str; revision_resolution:str; …` (no default) while
`__post_init__` (line 8) requires `revision_resolution=="PENDING"`.

### 4.3 Composed module and byte-identity of the A.13 prefix

```
$ cat /tmp/r10/a13_body.py /tmp/r10/additions.py > tests/gate3/test_fr10_appendix_a_conformance.py
$ wc -l -c tests/gate3/test_fr10_appendix_a_conformance.py
     750   42046 tests/gate3/test_fr10_appendix_a_conformance.py
$ head -c 16917 tests/gate3/test_fr10_appendix_a_conformance.py | diff - /tmp/r10/a13_body.py
(clean)  → A13-PREFIX-BYTE-IDENTICAL
```

The first 16917 bytes / 275 lines of the new module are the plan text, unedited. Its
`if __name__ == "__main__": unittest.main()` trailer therefore sits mid-module and is inert under
`python3 -m unittest` (the lane command); verified by the run below.

### 4.4 RED run

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr10_appendix_a_conformance -v
...
Ran 58 tests in 0.286s
FAILED (failures=33, errors=1)
```
`grep -c "^FAIL: "` → **33**; `grep -c "^ERROR: "` → **1**; `grep -c " \.\.\. ok$"` → **24**.

The single error is the A.13 `PreRevisionRecord` error, byte-identical to §4.2 and R-01:

```
ERROR: test_representative_RUNTIME_records_conform_to_their_schemas (tests.gate3.test_fr10_appendix_a_conformance.TestSchemas.test_representative_RUNTIME_records_conform_to_their_schemas)
Traceback (most recent call last):
  File ".../tests/gate3/test_fr10_appendix_a_conformance.py", line 245, in test_representative_RUNTIME_records_conform_to_their_schemas
    prerevision = PreRevisionRecord("pr1", occurrence_ref="drive://x").to_record()
TypeError: PreRevisionRecord.__init__() missing 1 required positional argument: 'revision_resolution'
```

### 4.5 Observed false-reject text for the seven positive cases

`PYTHONPATH=src python3 /tmp/r10/probe.py` (probe only, under `/tmp`; the module reproduces these
assertions):

```
[RED-expected] A.1 ingress rank/score: ["$.invocation_provenance: additional property 'rank' not admitted", "$.invocation_provenance: additional property 'score' not admitted"]
[RED-expected] A.3 refinement supersedes/superseded_by: ["$: additional property 'supersedes' not admitted", "$: additional property 'superseded_by' not admitted"]
[RED-expected] A.4 editorial wall_clock/supersedes/superseded_by: ["$: additional property 'decision_wall_clock_utc' not admitted", "$: additional property 'supersedes' not admitted", "$: additional property 'superseded_by' not admitted"]
[RED-expected] A.6 plan producer_attempt_ref/policy_decision_ref: ["$: additional property 'producer_attempt_ref' not admitted", "$: additional property 'policy_decision_ref' not admitted"]
[RED-expected] A.8 mapping digest_algorithm/params/parent_artifact_digest/from_domain/to_domain: ["$: additional property 'digest_algorithm' not admitted", "$: additional property 'params' not admitted", "$: additional property 'parent_artifact_digest' not admitted", "$: additional property 'from_domain' not admitted", "$: additional property 'to_domain' not admitted"]
[RED-expected] A.9 qc render_artifact_ref: ["$: additional property 'render_artifact_ref' not admitted"]
[RED-expected] A.10 attestation residual/tool_and_runtime_identity: ["$: additional property 'residual' not admitted", "$: additional property 'tool_and_runtime_identity' not admitted"]
POS RED count: 7 / 7
```

### 4.6 Observed false-accept text for the negative matrix

All 25 negative payloads returned `[]` from `gate3.schema_subset.validate` (i.e. every one is a
FALSE-ACCEPT / RED). Representative current sub-schema evidence:

| schema:line | current | authority | probe result |
| --- | --- | --- | --- |
| `schemas/gate3/refinement.json:26` | `"method":{"type":"object"}` | A.3 7883-7886 closed object, required tool+derivation+retained_enumeration | `method={}` → `[]` |
| `schemas/gate3/refinement.json:61` | `"time_base":{"type":"object"}` | A.3 7881-7882 required num+den, closed | `time_base={}` → `[]` |
| `schemas/gate3/refinement.json:20` | `"frame_ordinal_basis":{"type":["object","null"]}` | A.3 7887-7888 consts `presentation`/`RETENTION` | invalid ordering/dedupe → `[]` |
| `schemas/gate3/timeline_placement.json:32` | `"timeline_domain":{"type":"object"}` | A.7 7983-7988 required domain_id + nested rational time_base | `{}` and `{"time_base":{}}` → `[]` |
| `schemas/gate3/qc_report.json:31` | `"checks":{"type":"array"}` (items unconstrained) | A.9 8037-8041 closed items, required check+result+evidence_class, result enum PASS/FAIL/NOT_RUN | `[{}]`, missing fields, extra key, bogus token → `[]` |
| `schemas/gate3/mapping_artifact.json:46` | `"parents":{"type":"array","items":{"type":"string"}}` | A.8 8007 `minItems:1` | `parents=[]` → `[]` |
| `schemas/gate3/presentation_manifest.json:17` | `"ordering_policy":{"type":"string"}` | A.5 7935 `minLength:1` | `""` → `[]` |

`src/gate3/schema_subset.py` (41 lines) has **no** `minItems` branch (`grep -n minItems
src/gate3/schema_subset.py` → no output). A synthetic schema
`{"properties":{"parents":{"type":"array","items":{"type":"string"},"minItems":1}},"required":["parents"]}`
against `{"parents":[]}` returns `[]` — the keyword is silently ignored, not merely absent from
the schema file. `qc_report` with `edit_qc_status="NOT_OBSERVED"` already returns
`"$.edit_qc_status: 'NOT_OBSERVED' not in enum [...]"` (correctly rejected today).

### 4.7 Suite-wide effect

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 137 tests in 0.381s
FAILED (failures=33, errors=1, skipped=1)

$ PYTHONPATH=src python3 -m unittest $(ls tests/gate3/test_*.py | grep -v test_fr10 | sed 's|/|.|g; s|\.py$||')
Ran 79 tests in 0.085s
OK (skipped=1)
```

Every one of the 34 non-passing tests is inside `test_fr10_appendix_a_conformance`; the
pre-existing 79-test Gate-3 surface is unchanged and green.

## 5. Analysis

1. **OBSERVED — A.13 is necessary but not sufficient.** Extracted verbatim it gives 17 ok / 1
   error on this base. It compares only top-level `required` sets, top-level token vocabularies and
   a few `const` pins; it is blind to all nested-shape gaps. The 33 additional failures in my
   module are exactly the nested/keyword surface A.13 cannot see.
2. **OBSERVED — the positive gap is real and is false-rejection, not drift.** Seven schemas reject
   records that A.1–A.12 admit, always as `additional property … not admitted`, because the current
   files are `additionalProperties:false` with a thinned `properties` map. Five schemas
   (`prerevision`, `presentation_manifest`, `timeline_placement`, `fixture_attestation`,
   `run_manifest`) have no authority-admitted-and-currently-rejected payload; their positive
   conformance is asserted as `ALREADY_PASSES` guards instead.
3. **OBSERVED — the negative gap is 25 cases, all false-accept today.** Nested `required`, nested
   `additionalProperties:false`, closed `enum` tokens, `minLength` and `minItems` are all
   unenforced because the content is absent from the schema files (24 cases) or because the
   validator lacks the keyword (1 case, `minItems`).
4. **OBSERVED — the `minItems` gap is two-layered.** Restoring A.8 verbatim still admits
   `parents:[]` unless `src/gate3/schema_subset.py` gains a `minItems` branch. My module asserts both
   layers separately (payload-level negative + synthetic capability test) so GREEN cannot pass by
   doing only one.
5. **OBSERVED — the vocabulary closure is already correct.** `edit_qc_status` is the exact
   canonical 7-token set (no `NOT_OBSERVED`), all canonically-named `enum`s are subsets of the
   frozen vocabularies, and no schema invents a token. These are `ALREADY_PASSES` guards: GREEN
   must not regress them.
6. **INFERENCE (labelled) — GREEN must not use A.13 alone.** Because A.13 passes 17/18 today,
   "A.13 green" would not demonstrate FR-10 acceptance. The FR-10 phase-1 GREEN step must satisfy
   this module's 33 additional assertions plus the FR-11-owned A.13 error.

## 6. Deliverable detail

### 6.1 New module: `tests/gate3/test_fr10_appendix_a_conformance.py`

Composed as `sed -n '8132,8406p' <plan>` (verbatim A.13, 275 lines / 16917 bytes /
sha1 `8da8fe60b744d7ad084184db258c54a2bb956963`) followed by the FR-10 RED additions. The A.13
prefix is byte-identical (`head -c 16917 | diff` clean). A.13's 18 assertions are unmodified,
including the `PreRevisionRecord` call that errors and the `subprocess`/`pathlib` imports.

Test classes added after the A.13 class:

| Class | Tests | Observed status at base |
| --- | --- | --- |
| `TestSchemas` (verbatim A.13) | 18 | 17 ok; **1 ERROR** (`PreRevisionRecord` signature) |
| `TestFr10PositiveRestorationMatrix` | 10 | **7 RED** (false-reject), 3 ALREADY_PASSES |
| `TestFr10NegativeConformanceMatrix` | 25 | **25 RED** (false-accept) |
| `TestFr10CrossCuttingCapability` | 1 | **1 RED** (`minItems` unsupported) |
| `TestFr10CanonicalVocabularyClosure` | 2 | 2 ALREADY_PASSES |
| `TestFr10OverTighteningGuards` | 2 | 2 ALREADY_PASSES |

Command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr10_appendix_a_conformance -v`
Observed: `Ran 58 tests in 0.286s` / `FAILED (failures=33, errors=1)`; 24 ok.

**Counts:** positive-admitted-but-rejected **7** (one each for A.1, A.3, A.4, A.6, A.8, A.9, A.10);
negative-invalid-but-accepted **25** (A.3 ×6, A.7 ×6, A.9 ×5, A.8 ×5, A.5 ×2, A.10 ×1);
cross-cutting capability **1**; A.13 error **1**; total intended RED units **34**.

### 6.2 Positive restoration matrix (assert `validate(payload, schema) == []`)

`test_A1_ingress_admits_invocation_provenance_rank_and_score`,
`test_A3_refinement_admits_supersedes_and_superseded_by`,
`test_A4_editorial_decision_admits_supersession_and_wall_clock`,
`test_A6_edit_plan_revision_admits_producer_and_policy_refs`,
`test_A8_mapping_artifact_admits_params_domains_and_digest_algorithm`,
`test_A9_qc_report_admits_render_artifact_ref`,
`test_A10_verifier_attestation_admits_residual_and_tool_runtime_identity`.
Each uses a minimal record satisfying the current schema plus exactly the authority-admitted
property/ies; observed error is the `additional property … not admitted` list in §4.5.

### 6.3 Negative conformance matrix (assert non-empty error list)

Nested required: `A3_refinement_method_requires_tool_derivation_retained_enumeration`,
`A3_refinement_method_missing_retained_enumeration`,
`A3_refinement_time_base_requires_num_and_den`,
`A7_timeline_domain_requires_domain_id_and_time_base`,
`A7_timeline_domain_time_base_requires_num_and_den`,
`A9_qc_check_requires_check_result_evidence_class`,
`A9_qc_check_missing_evidence_class`, `A9_qc_check_missing_result`.
Nested extra field: `A3_refinement_method_closes_unknown_fields`,
`A3_refinement_time_base_closes_unknown_fields`,
`A7_timeline_domain_closes_unknown_fields`, `A9_qc_check_item_closes_unknown_fields`.
Invalid vocabulary / conditional / pinned shape:
`A3_frame_ordinal_basis_pins_T2_presentation_and_RETENTION`,
`A9_qc_check_result_uses_closed_vocabulary`.
Empty-string guards: `A8_mapping_digest_is_nonempty`, `A8_mapping_retention_is_nonempty`,
`A8_mapping_availability_is_nonempty`, `A8_mapping_producer_attempt_id_is_nonempty`,
`A5_ordering_policy_is_nonempty`, `A5_tie_break_policy_is_nonempty`,
`A10_verifier_attempt_id_is_nonempty`, `A7_source_interval_ref_is_nonempty`,
`A7_editorial_decision_ref_is_nonempty`, `A7_mapping_artifact_ref_is_nonempty`.
`minItems`: `A8_mapping_parents_requires_at_least_one_parent`.

### 6.4 Cross-cutting capability RED

`TestFr10CrossCuttingCapability.test_schema_subset_enforces_minItems_required_by_A8_parents`
asserts a synthetic `minItems:1` subschema rejects `{"parents": []}`. Observed today: `validate`
returns `[]`.

### 6.5 Canonical vocabulary closure

`test_not_observed_is_not_an_edit_qc_status_value` (exact 7-token enum, `NOT_OBSERVED` absent,
`qc_report` payload with `edit_qc_status="NOT_OBSERVED"` rejected) and
`test_closed_vocabularies_are_the_canonical_twelve` (frozen `CANONICAL_STATUS` /
`CANONICAL_DOMAINS` equality plus the A.13 subset sweep). Both ALREADY_PASSES.

### 6.6 Explicit `ALREADY_PASSES` (not RED evidence)

- A.13's 17 passing tests, including `test_required_key_sets_are_exact`,
  `test_canonical_vocabularies_are_not_extended_or_contradicted`,
  `test_edit_qc_status_uses_canonical_values_only`, `test_no_gate3_schema_invents_a_token`,
  `test_qc_technical_pass_conditionally_requires_an_attestation_ref`,
  `test_ingress_conditional_requirements_follow_canonical_contracts_section_4`,
  `test_producers_refuse_to_emit_a_record_their_own_schema_rejects`.
- `A2_prerevision`, `A11_fixture_attestation`, `A12_run_manifest` authority-shaped positives.
- `A3_frame_ordinal_basis_valid_T2_shape_is_admitted`,
  `A3_frame_ordinal_basis_null_is_admitted_for_source_pts` (over-tightening guards).
- Both `TestFr10CanonicalVocabularyClosure` tests.

These 24 are reported as ALREADY_PASSES; they are guards against GREEN over-tightening or
vocabulary drift and must remain green.

### 6.7 Cross-FR items reproduced (not workarounds)

- **FR-11 owns the A.13 error.** `src/gate3/prerevision.py:6` must default
  `revision_resolution` (root R-01.c). My module keeps the verbatim failing call and does not
  touch `prerevision.py`; FR-10 cannot be declared green until FR-11 lands.
- **FR-10 owns `schema_subset.py:minItems`** (R-03.1 point 2).
- Downstream producers that a verbatim restoration may newly reject were **not** exercised here;
  reporting them is R-03.1 point 3, a GREEN-lane obligation (my RED module only asserts against
  schema/validator surfaces, not producer records, except the verbatim A.13 runtime test).

## 7. Owned paths actually changed

- `tests/gate3/test_fr10_appendix_a_conformance.py` (new; 750 lines / 42046 bytes)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R10-fr10-schema-conformance.md`
  (this memo)

Nothing else: `git status --short` before commit showed only the untracked test module; no schema,
no `src/**`, and not `tests/gate3/test_schemas.py` were modified. All probe scratch lives under
`/tmp/r10/`.

## 8. Candidate-B mapping

Per contract §5 and `FINAL_RECONCILIATION.79b8b526.md:299` ("FR-10 Candidate B contribution:
none"): **REJECT** for any B schema file and the B M-8 validator ("current B M-8 validator |
REJECT | do not port unchanged"); at most **TEST_ONLY** transcription of B adversarial payloads
into this negative matrix. No B source was read or ported; all payloads here are derived from
frozen Appendix A and the L04 inventory. No `src/gate3_challenger_b/**` or
`tests/gate3_challenger_b/**` path was created.

## 9. Risks / NOT_OBSERVED

- **`stream_index.minimum` over-stricter than authority (L04 #3) — NOT_OBSERVED ruling.** A.1
  line 7803 declares `{"type":"integer"}` with no minimum; the current
  `schemas/gate3/ingress_candidate.json` adds `minimum:0`. R-02/R-03 contain no ruling
  (`grep -n -i "stream_index\|minItems\|minimum" R-02-cross-fr-rulings.md` → no output). I
  deliberately did **not** assert that a negative `stream_index` must validate: that would force
  deletion of a stricter guard owned jointly with FR-05. Owner decision required; recorded as
  NOT_OBSERVED, not silently resolved.
- **Canonical-contract blob guard — NOT_OBSERVED in this lane.** FR-10 acceptance names
  "canonical contract blob is unchanged", but the Task 29 blob test is absent from
  `tests/gate3/test_contract_compat.py` and `test_contract_compat.py` is outside my two writable
  paths. Blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` was not re-verified by this lane and is
  not asserted in my module. Residual FR-10 acceptance surface for the GREEN/owner step.
- **GREEN risk.** Restoring A.1–A.12 verbatim may newly reject honest producer output
  (R-03.1 point 3 names `refinement.py` `frame_ordinal_basis` and `mapping.py` missing `params`).
  My RED module does not fix or mask those; they must be reported by the GREEN lane, not absorbed
  by weakening this module.
- **NOT_OBSERVED:** real/protected media, provider/model behavior, Candidate-B internals, and
  runtime behavior of any restored schema. No network; no subagents; no production code executed
  beyond the schema/validator surfaces above.
- **No fabrication:** every count, error string and command in this memo was captured from an
  actual run on base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`.

## 10. Handoff

- **Status:** complete (RED module authored, empirically observed failing for the intended
  authority-derived reasons, memo committed).
- **Verdict:** `RED_ESTABLISHED` — FR-10 phase-1 has **34** intended pre-fix failures on the exact
  base SHA: 7 false-rejects + 25 false-accepts + 1 `minItems` capability + 1 cross-FR FR-11 error;
  24 ALREADY_PASSES guards recorded.
- **Blockers:** none for this lane. FR-10 phase-1 GREEN cannot reach green until FR-11 defaults
  `PreRevisionRecord.revision_resolution` (A.13 error) and `schema_subset.py` gains `minItems`.
- **Recommended next action (root):** hand this module to the FR-10 phase-1 FRONT GREEN lane as
  its acceptance suite, together with the R-03.1 authorized writes
  (`schemas/gate3/*.json`, `src/gate3/schema_subset.py`, `tests/gate3/test_schemas.py` A.13
  replacement); require the GREEN lane to also report every producer record the verbatim
  restoration newly rejects, and do not let GREEN drop the `test_schemas.py` replacement or the
  `minItems` branch.
- **Memo commit:** `e78f0de297b2b2246dfd1b07a2ac6c253be96300` ("red(gate3): FR-10 phase-1 RED conformance
  matrix (R10)"). The only later commit on this branch is this memo-only SHA-recording follow-up,
  whose SHA is the lane's final head as reported in the lane chat handoff.
