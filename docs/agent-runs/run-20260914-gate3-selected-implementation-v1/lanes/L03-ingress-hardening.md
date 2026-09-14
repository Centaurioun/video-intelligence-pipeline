# L03 — Ingress Hardening (FR-05) Discovery Memo

**Mode:** READ-ONLY discovery. No production/test/schema edits. Only this memo is written.

## 1. Lane identity

| Field | Value |
| --- | --- |
| RUN ID | `run-20260914-gate3-selected-implementation-v1` |
| LANE ID | `L03-ingress-hardening` |
| Branch | `disc/L03-ingress-hardening` |
| Exact base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L03-ingress-hardening` |
| FR scope | FR-05 (MAJOR) — ingress constrained fields + observation-group idempotency |
| Writable paths | `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L03-ingress-hardening.md` only |
| Probes | `/tmp/l03/{probe,probe2,probe_b,red_probe}.py` (throwaway, outside repo) |

## 2. Scope / question
Answer five questions for FR-05 with observed current behaviour and RED test designs: (A) Candidate
A's canonical ingress model; (B) which constrained-field paths raise Python exceptions instead of a
deterministic disposition (bool endpoints, list/dict enum shapes, `None`, nested containers,
NaN/Inf); (C) what the "Stage-attempt idempotency identity" is and whether it is in the observation
grouping key; (D) what the "original M-8 attack" is and whether it requires an exception-free
deterministic disposition; (E) Candidate-B TEST_ONLY extraction. For (B), "which paths can raise" is
answered both at the `validate_candidate` boundary and for the bare `observation_group_key` helper it
calls.

## 3. Authority read

`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:78-82` — **FR-05 verbatim**:

> ### FR-05 — Ingress constrained fields and observation-group idempotency
> **Severity:** MAJOR
> **Affected:** `ingress.py`, ingress schema/tests.
> **Required result:** preserve A's canonical ingress model; include Stage-attempt idempotency
> identity in observation grouping; malformed scalar/container forms reject deterministically
> without exceptions.
> **Acceptance:** original M-8 attacks, bool endpoints, and list/dict enum-shaped inputs produce
> deterministic dispositions and never `TypeError`.

Binding adoption row (`:154`): `| M-8 mutation battery | TEST_ONLY | extend with Cold list/dict enum cases |`.
`FINAL_RECONCILIATION.79b8b526.md:229-239` (FR-05 root defect / remedy / acceptance) and
`:381-382` agree: A is the canonical host; B's standalone validator "can throw on unhashable
enum-shaped malformed values"; B validator `REJECT` unchanged. Authority hierarchy used:
A's `src/gate3/ingress.py` is the canonical host (never B's `src/gate3_challenger_b/`); B is
TEST_ONLY input only.

## 4. Observed current behaviour (MEASURED at base SHA)

### 4.1 Candidate A's canonical ingress model (Question A)

Three-stage engine in `src/gate3/ingress.py`; dispositions are exactly
`("ADMITTED","REJECTED","DOWNGRADED")` `:10`; never binding-eligible (`:92`). Docstring `:1-5`:
"Reject malformed/canonical-invalid input first… An ingress candidate is never binding-eligible."

1. **`reject_predicate(raw)` `:42-70` — reject first.** Accumulates `reason_codes` (sorted, set-deduped):
   required-field presence `:45-46`; integer/bool endpoints `:47-49`; `DEGENERATE_INTERVAL` `:50`;
   `endpoint_semantics=="half_open"` `:51`; closed vocabularies for `time_domain`/`evidence_class`/
   `producer_kind`/`assertion_status`/`refinement_eligibility`/`provider_status` `:52-57`;
   `COVERAGE_DROPPED_UNDER_PARTIAL` `:58`; `stream_index` non-negative int `:59-60`;
   list-of-string shapes for `evidence_assertion_refs` `:61-62` and `input_coverage` `:63-64`;
   `config_digest` string `:65-66`; `method` provenance validity `:67-68`;
   `CANDIDATE_MAY_NOT_ASSERT_POLICY` `:69`.
2. **`_downgrade_predicate(raw)` `:72-81` — downgrade second, original claim preserved.**
   Downgrades (not rejects) exactness-without-deterministic-provenance, source-domain-without-time-base,
   mapped-domain-without-mapping-artifact, unrecognised precision, rank/score, omitted uncertainty.
3. **`validate_candidate(raw)` `:83-100` — disposition + record.** `REJECTED` with `record=None` `:85`;
   else filters `A1_REQUIRED_FIELDS|A1_OPTIONAL_FIELDS` `:87-88`; normalizes provenance `:89-90`;
   forces `binding_eligible=False` `:92`; derives the group key `:93`; preserves `original_claim`
   whenever anything was normalized/downgraded/stripped `:95-96`; on downgrade coerces to
   `semantic_seconds`/`semantic-window`/`UNCERTAIN`/`NOT_ELIGIBLE` `:97-99`.

### 4.2 Malformed-input disposition/exception matrix (Question B) — 50 cases

Probe `/tmp/l03/probe.py`, base SHA `ce42080`, `PYTHONPATH=src`, Python 3.14. **Headline: 50 cases
measured, `validate_candidate` raised ZERO exceptions — 0 currently raise.**

| Case(s) | Malformed input | Observed disposition / reason_codes |
| --- | --- | --- |
| C01–C04 | `start=True`, `end=False`, both bool | `REJECTED:INTERVAL_ENDPOINTS_NOT_INTEGERS` |
| C05–C11 | list/dict-shaped `provider_status`, `time_domain`, `evidence_class`, `producer_kind`, `assertion_status`, `refinement_eligibility` | `REJECTED:<FIELD>_OUTSIDE_CANONICAL_SET` (C07 `DOMAIN_…`) |
| C13 | `endpoint_semantics=['half_open']` | `REJECTED:ABSENT_ENDPOINT_SEMANTICS` |
| C14/C15 | `method.method_kind` list / dict | `REJECTED:INVOCATION_PROVENANCE_INVALID` |
| C16–C20 | `provider_status=None`; refs `None`; `config_digest=None`/`input_coverage=None` → `ADMITTED`; `uncertainty=None` → `DOWNGRADED` | as listed (`C17` adds `MISSING_…`; `C20` `OMITTED_UNCERTAINTY_DEFAULTED_TO_UNKNOWN`) |
| C21–C27 | `input_coverage` valid list / list-of-dict/int / dict(str,int keys) | `ADMITTED` (C21); else `REJECTED:INPUT_COVERAGE_NOT_STRING_LIST` |
| C28–C30 | refs dict / list-of-dict / list-of-list | `REJECTED:EVIDENCE_ASSERTION_REFS_NOT_STRING_LIST` |
| C31–C35 | `start=NaN`, `end=Inf`, NaN/nested-dict/list-of-list in coverage | `REJECTED:INTERVAL_ENDPOINTS_NOT_INTEGERS` / `INPUT_COVERAGE_NOT_STRING_LIST` |
| C37–C40 | `start` dict/list; `stream_index` bool/list | `REJECTED:INTERVAL_ENDPOINTS_NOT_INTEGERS` / `STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER` |
| C44–C50 | `method` string/list; `method_kind={}`; `provider_status=['PARTIAL']`+coverage; `input_coverage=('a','b')`; `[True]` in refs/coverage | `REJECTED:INVOCATION_PROVENANCE_INVALID` / `PROVIDER_STATUS_OUTSIDE_CANONICAL_SET` / `…_NOT_STRING_LIST` |

**Already correct (do not need repair):** every list/dict enum-shaped case (C05–C11, C14, C15), bool
endpoints (C01–C04), `None` (C16–C20), nested containers (C22–C30, C33–C35), `NaN`/`Inf` (C31–C32).
Consistent with FR-05's acceptance line — A's validator is already exception-free; the
reconciliation's "unhashable enum-shaped inputs can raise" defect (`:382`) belongs to **B's**. 

### 4.3 The reachable exception that remains — `invocation_ref` (Question B, real defect)

`producer_kind` and `invocation_ref` are the **only** two payload participants at `ingress.py:25`
(`"|".join([producer_kind,invocation_ref,config_digest,*sorted(input_digests)])`) that
`reject_predicate` never type-checks: `producer_kind` is caught by
`PRODUCER_KIND_OUTSIDE_CANONICAL_SET` `:54`, but **`invocation_ref` has no type guard anywhere**.
MEASURED (`/tmp/l03/red_probe.py`, 14 cases) — every non-string container/object raises:

| `invocation_ref=` | Observed |
| --- | --- |
| `['v']` | `TypeError: sequence item 1: expected str instance, list found` |
| `{'k':'v'}` | `TypeError: sequence item 1: expected str instance, dict found` |
| `{'v'}` | `TypeError: sequence item 1: expected str instance, set found` |
| `('v',)` | `TypeError: sequence item 1: expected str instance, tuple found` |
| `b'v'` | `TypeError: sequence item 1: expected str instance, bytes found` |
| `frozenset(['v'])`, `object()`, `1j`, `slice(1)`, `lambda`, `range(2)`, generator | `TypeError: sequence item 1: expected str instance, <type> found` |

Note `producer_kind=['model']` does **not** raise (caught at `:54`), so the list/dict
**enum-shaped** attack on `producer_kind`/`provider_status`/`method_kind` is genuinely safe; the
analogous **required free-text** field `invocation_ref` is not. The exception escapes
`validate_candidate` itself — it is not caught anywhere.

Extended adversarial sweep (`/tmp/l03/probe2.py`, 310 field×type cases): 27 exceptions — the 14
above plus 9 `RuntimeError: eq called` from a caller-supplied class whose `__eq__` raises (NOT a
required repair) plus 4 bare-helper raises. Strictly: **14 of 310 extended cases raise through
`validate_candidate`, 0 of 50 primary cases raise.** Bare `observation_group_key` raises on
`['v']`/`{'k':'v'}`/`{'v'}` → `TypeError: sequence item 1: …`; `None` → `TypeError: sequence item 2:
expected str instance, NoneType found`; mixed `["a",1]` → `TypeError: '<' not supported between
instances of 'int' and 'str'` (from `sorted`).

### 4.4 Stage-attempt idempotency identity and the grouping key (Question C)

**Definition.** The canonical Stage-attempt record is
`docs/implementation-spec-v1.1.md:323`: `attempt | attempt_id S, run_id S, stage E,
idempotency_key S, input_digest S, config_digest S, … retry_of O, …`. The **logical**
Stage-attempt idempotency identity is the `idempotency_key` (a retry shares it; `attempt_id` is
unique per execution and `retry_of` links the chain). Gate-3 locally it is
`schemas/gate3/run_manifest.json:23` (string, required `:63`), built at `src/gate3/runmanifest.py:5`.
`G3_WP1_ARCHITECTURE_PROPOSAL.md:174-176` requires the group key to be "bound to the canonical
Stage-attempt idempotency key of §1/§6"; re-ingestion is "a new attempt whose key links to the prior
attempt, never a silent accumulation".

**Current state — MISSING.** `observation_group_key` (`ingress.py:24-26`) digests only
`producer_kind | invocation_ref | config_digest | sorted(input_digests)`; `validate_candidate:93`
passes only those four. `producer_attempt_id` exists in `A1_REQUIRED_FIELDS` `:21` and in the schema
(`ingress_candidate.json:159-161`), but it is the only attempt-ish field (`probe2`: `A1 fields
mentioning idempot/attempt: ['producer_attempt_id']`). MEASURED: three retries
(`producer_attempt_id=attempt-1/2/3`) with identical logical identity produce **1 distinct group
key**; a caller-supplied `idempotency_key` is not admitted and does not affect the key.

**Where it must be included.** In the payload at `ingress.py:25-26` and the call site at `:93`,
sourced from the canonical Stage `idempotency_key`. **Constraint:** include the *logical idempotency*
identity but NOT `producer_attempt_id` (that would make retries look like separate observations and
contradict "retries sharing logical Stage idempotency collapse to one observation group"). Preserve
the existing correct behaviour: `invocation_ref`, `config_digest`, and order-insensitive
`sorted(input_digests)` already differentiate correctly (differing values → different keys; swapped
coverage order → same key).

### 4.5 Original M-8 attack and the exception-free requirement (Question D)

The "original M-8 attack" is B's certified six-mutation battery
(`docs/experiments/gate3-cross-audit/CHALLENGER_B_FINDINGS.md:38-59`, TEST_ONLY per
`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:154`), reproduced at
`tests/gate3_challenger_b/test_ingress.py:19-36`:

1. `invocation_provenance.method_kind='bogus'`; 2. `provider_status=None`;
3. `invocation_provenance={}`; 4. `evidence_assertion_refs=[1,2]`;
5. string `start`/`end`; 6. `config_digest=123`; plus boolean endpoint `:39-41`.

**Yes — exception-free deterministic disposition is explicitly required.** B's test fails the case
rather than raising (`self.fail(f'validator raised {type(exc).__name__}')` `:27-29`), B's findings
`:57` falsifier is "the validator raises instead of returning deterministic errors", and FR-05
acceptance makes it binding for A ("never `TypeError`"). MEASURED against A at base SHA: all six
mutations + bool endpoints produce deterministic `REJECTED` dispositions, so this requirement is
**already satisfied** for the original six. G5 below is reported for completeness only: FR-05's
acceptance enumerates M-8/bool/list-dict-enum and does not require `precision` or `time_base_or_rate`
container rejection; `asserts_policy_authorization` truthiness (`:69`) is the documented
falsy-means-not-asserted design. Do **not** widen FR-05 to these without controller authorization.

## 5. Gap analysis

| # | Gap | Evidence | Status |
| --- | --- | --- | --- |
| G1 | `observation_group_key` omits the Stage-attempt idempotency identity | `ingress.py:24-26,93`; 3 retries → 1 key | **OPEN (RED)** |
| G2 | `invocation_ref` is never type-checked; non-string container → `TypeError` escapes `validate_candidate` | `ingress.py:44,93,25`; 14 measured escapes | **OPEN (RED)** |
| G3 | Bare `observation_group_key` raises `TypeError` for malformed/`None`/mixed inputs | 4 measured raises | **OPEN (RED)** |
| G4 | ORIGINAL six M-8 mutations + bool endpoints + list/dict enum-shaped inputs are already deterministic | §4.2 | **ALREADY CORRECT — guard only** |
| G5 | Non-blocking: `precision=['semantic-window']` (C12) → `DOWNGRADED` (coerced) not `REJECTED`; `time_base_or_rate=[1,2]` (C36) / `asserts_policy_authorization=[]` (C41) → `ADMITTED` | `/tmp/l03/probe_out.txt` | **NOTED, outside FR-05 scope** |

## 6. RED test design

Target file `tests/gate3/test_ingress.py` (add to class `T`, reusing its `BASE` at `:4-11`).
Command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_ingress -v`. Expected disposition for
every malformed case: `REJECTED` (+ reason code), and **no exception may escape**. Observed at base
SHA from the exact candidate bodies in `/tmp/l03/test_red_candidate.py`:
**Ran 8 tests → FAILED (failures=11)**.

| # | Test function | Exact malformed input | Expected deterministic disposition | OBSERVED at base |
| --- | --- | --- | --- | --- |
| R1 | `test_invocation_ref_malformed_container_rejects_without_typeerror` | `invocation_ref` ∈ `['v']`, `{'k':'v'}`, `{'v'}`, `('v',)`, `b'v'` | `REJECTED`, `INVOCATION_REF_NOT_STRING`, no raise | **FAIL ×5** — `TypeError: sequence item 1: expected str instance, list/dict/set/tuple/bytes found` |
| R2 | `test_producer_kind_malformed_container_rejects_without_typeerror` | `producer_kind` ∈ `['model']`, `{'k':'model'}`, `{'model'}`, `('model',)`, `b'model'` | `REJECTED`, no raise | **ok** (guard) |
| R3 | `test_observation_group_key_never_raises_for_admitted_scalar_types` | `observation_group_key('model', v, '', [])`, `v` ∈ `['v']`,`{'k':'v'}`,`{'v'}`,`b'v'`,`None` | returns a str, no raise | **FAIL ×5** — `TypeError: sequence item 1/2: expected str instance, …` |
| R4 | `test_retries_sharing_logical_stage_idempotency_collapse_to_one_group` | two records, same `stage_idempotency_key`, `producer_attempt_id` `attempt-1`/`attempt-2` | identical `record['observation_group_key']` | **ok** (key ignores attempts; must stay green) |
| R5 | `test_distinct_logical_stage_idempotency_yields_distinct_group` | same record, `stage_idempotency_key` `IDEM-stage-1` vs `IDEM-stage-2` | different `observation_group_key` | **FAIL** — `AssertionError` (keys equal) |
| R6 | `test_bool_endpoints_reject_without_typeerror` | `start=True`; `end=False`; both bool | `REJECTED`, `INTERVAL_ENDPOINTS_NOT_INTEGERS` | **ok** (guard) |
| R7 | `test_cold_list_dict_enum_provider_status_rejects_without_typeerror` | `provider_status` ∈ `['SUCCESS']`,`{'k':'SUCCESS'}`,`{'SUCCESS'}`,`('SUCCESS',)`,`None`,`b'SUCCESS'` | `REJECTED`, no raise | **ok** (guard) |
| R8 | `test_cold_list_dict_enum_method_kind_rejects_without_typeerror` | `method.method_kind` ∈ `['deterministic']`,`{'k':'deterministic'}`,`{'deterministic'}`,`None` | `REJECTED`, no raise | **ok** (guard) |

**RED set (currently failing, must drive the fix): R1, R3, R5.**
**Guard set (currently green, must remain green): R2, R4, R6, R7, R8.**
R4/R5 are the two halves of the single FR-05 idempotency acceptance sentence.

**Fix constraint discovered by probing (important for GREEN):** R5's input `stage_idempotency_key`
is **not admitted by the frozen A.1 record schema** —
`validate(dict(record, stage_idempotency_key='IDEM-1'), schemas/gate3/ingress_candidate.json)`
returns `["$: additional property 'stage_idempotency_key' not admitted"]` (`additionalProperties:
false`; no idempotency property). Since `tests/gate3/test_schemas.py:9-12` asserts
`validate_candidate(raw)['record']` has **zero** schema errors, any fix that materializes the
identity *inside* the record requires a simultaneous `ingress_candidate.json` change (FR-10
territory, see §7). A fix that only extends `observation_group_key(..., stage_idempotency_key=...)`
and passes the key from a caller/top-level argument avoids the schema edit and keeps
`test_schemas.test_a1_runtime` green. `observation_group_key` has exactly one call site
(`ingress.py:93`) and no existing test, so a backward-compatible keyword-only addition is low-risk.
**Decision belongs to the controller.**

## 7. Write-collision file list

| Path | Owner | Collision |
| --- | --- | --- |
| `src/gate3/ingress.py` | this FR-05 writer | exclusive |
| `tests/gate3/test_ingress.py` | this FR-05 writer | exclusive |
| `schemas/gate3/ingress_candidate.json` | **FR-10** (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:110`) | **HIGH** — FR-10 owns `schemas/gate3/*.json`; if the idempotency identity is materialized as a record field this file must change and FR-10 "may also touch" it. Coordinate; never two writers on it. |
| `src/gate3/schema_subset.py`, `tests/gate3/test_schemas.py` | FR-10 | `schema_subset.py:24` `inst not in schema["enum"]` is an unhashable-membership site FR-10 should review; `test_schemas.py:9-12` asserts A.1 record schema-validity and breaks if a record field is added without the schema |
| `schemas/gate3/run_manifest.json`, `src/gate3/runmanifest.py`, `scripts/run-gate3-suite.sh` | FR-08/FR-09 | read-only here; `run-gate3-suite.sh:34` hard-codes `attempt_id='sandbox-linux'`, `idempotency_key='sandbox-linux'` (FR-08 root defect) — the canonical Stage idempotency identity is *currently a hard-coded literal*, so an FR-05 fix must define its input rather than assume a real derived key exists |

## 8. Candidate-B TEST_ONLY extraction

Source inspected read-only: `origin/experiment/gate3-challenger-b-v1` @
`5a983d1487a879751b594fb59d53a317614d8092` (parent `50fa58344c77188cb240b77e49a7c974c6a5b2cc`).
`git diff --stat` → 17 files, +1085; tests live at `tests/gate3_challenger_b/` (not `tests/gate3`);
`git diff … -- tests/gate3` is empty (exit 0, no output).

**What B has (present):** `tests/gate3_challenger_b/test_ingress.py` — 3 tests / 8 cases:
honest baseline `:15-16`; the six reproduced mutations `:19-36` (asserts deterministic non-empty
errors AND `except Exception: self.fail(...)` so a raise is a failure); bool endpoint `:39-41`.
Validator: `src/gate3_challenger_b/ingress.py` `validate_m8_constraints`.

**What B is missing (the "Cold list/dict enum cases"):** no case passes a **list-shaped or
dict-shaped** enum value to `provider_status` or `invocation_provenance.method_kind`; no group-key/
idempotency case at all; no `invocation_ref` container case. MEASURED against B's validator
(`/tmp/l03/probe_b.py`) — the six original mutations return deterministic errors, but:

```
provider_status=['SUCCESS']            RAISES TypeError: cannot use 'list' as a set element (unhashable type: 'list')
provider_status={'v':'SUCCESS'}        RAISES TypeError: cannot use 'dict' as a set element (unhashable type: 'dict')
inv.method_kind=['deterministic']      RAISES TypeError: cannot use 'list' as a set element (unhashable type: 'list')
inv.method_kind={'k':'deterministic'}  RAISES TypeError: cannot use 'dict' as a set element (unhashable type: 'dict')
provider_status=[1,2]                  RAISES TypeError: cannot use 'list' as a set element (unhashable type: 'list')
bool start=True                        ok  ['START_NOT_INTEGER']
```

The defect is `elif provider_status not in PROVIDER_STATUSES` / `if method_kind not in METHOD_KINDS`
— set membership hashes the operand. This is the exact reconciliation finding
(`:382`, "unhashable enum-shaped inputs can raise").

**Extraction for our RED packet (TEST_ONLY input, never authority):** (1) adopt B's test *shape*
(`try/except → self.fail` plus `assertTrue(any(e.startswith(…)))` reason-code prefix); (2) B's case
list is insufficient — extend with the Cold cases, which on **A** already pass and therefore add
regression value only (R7/R8); (3) B's *validator* is `REJECT`ed unchanged by the contract (`:155`)
and by the MEASURED evidence above — do not port `validate_m8_constraints`, `METHOD_KINDS`, or
`PROVIDER_STATUSES` as a second authority path; (4) B's battery does **not** cover `invocation_ref`
at all, so it cannot find G2 — our R1 is new evidence not present in B.

## 9. Risks / NOT_OBSERVED

- **NOT_OBSERVED:** target-runtime (macOS/Python 3.14.7 + FFmpeg) execution; this lane ran only
  pure-Python in-process probes at base SHA `ce42080`. B's findings likewise mark target replay
  `RUNTIME_REVALIDATION_REQUIRED`.
- **NOT_OBSERVED:** whether any downstream consumer (projection/dedupe) counts rows inside one group;
  no consumer of `observation_group_key` exists in `src/` beyond its producer (grep: 2 hits, both in
  `ingress.py`). G1 is therefore a *contract* gap with no observed runtime consequence yet — severity
  rests on the acceptance sentence, not on a demonstrated miscount.
- **`WeirdEq`** `RuntimeError: eq called` cases depend on caller-supplied classes whose `__eq__`
  raises; not required repairs, excluded from RED.
- **NaN/Inf** are already `REJECTED` because `isinstance(x,int)` is False; no NaN-specific branch is
  needed (`bool(nan)` is True at `:69`, so a NaN policy assertion also rejects).
- **Schema-blocked design choice (R5):** see §6 — an in-record idempotency field collides with FR-10's
  `ingress_candidate.json`; R5 as written uses a `stage_idempotency_key` input argument, and if the
  controller instead materializes a record field then R5 and `test_schemas.test_a1_runtime` must
  change together.
- **Non-blocking G5** is reported as observed behaviour, not as an FR-05 requirement.
- **Read-only lane:** no test was weakened/skipped/xfailed; the temporary probe test file was deleted
  (`tests/gate3/_tmp_red.py` no longer exists).

## 10. Handoff

- **Status:** discovery complete. Verdict: `FR-05_RED_SET_CONFIRMED_NEEDS_GREEN`.
- **RED set:** R1 (`invocation_ref` containers escape as `TypeError`), R3 (bare `observation_group_key`
  raises), R5 (missing Stage-attempt idempotency identity in grouping). At base `ce42080`:
  `Ran 8 tests … FAILED (failures=11)`.
- **Already-correct set (guards only):** original six M-8 mutations, bool endpoints, list/dict
  enum-shaped `provider_status`/`method_kind` — FR-05's literal acceptance line is substantially met;
  the genuine residual defects are the `invocation_ref` gap and the grouping-identity gap.
- **Controller decisions needed:** (1) whether the Stage idempotency identity is passed as a keyword
  argument to `observation_group_key` (no schema edit) or materialized as an `ingress_candidate.json`
  record field (coordinate with FR-10); (2) confirmation that its canonical source is FR-08's
  run-manifest `idempotency_key` (currently a hard-coded literal in `scripts/run-gate3-suite.sh:34`).
- **Writable artifact:** this memo only. No production/test/schema file changed.
