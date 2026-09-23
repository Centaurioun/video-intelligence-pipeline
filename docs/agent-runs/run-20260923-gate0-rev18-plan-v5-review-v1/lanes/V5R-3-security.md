# V5R-3 — Gate-0 Revision-18 Plan V5 Census / Oracle / Adversarial Security Review

Date: 2026-09-23

Lane: `V5R-3`  
Role: `PLAN_V5_CENSUS_ORACLE_ADVERSARIAL_SECURITY`

## 1. Frozen subject and authority

Reviewed exactly:

- plan review subject: `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`
- plan path: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v5.md`
- plan blob: `7df69992b520def485eb4a1cda6b7f0fe8982fdd`
- approved Revision-18 subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- Revision-18 spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- binding v4 convergence commit: `218ab8df5611a375f13a5e26a534d35de85bae4a`
- binding v4 convergence blob: `676ae0262ec648bfd447acd050090708ec94dc2a`
- moderator v5 intake commit: `797f85117b968aec2381db96275dba882cef30c6`
- moderator v5 intake blob: `69ed16b091865c8008d4476a5e8546f918fd116d`

The supplied plan/spec/convergence/intake blobs were independently resolved and matched exactly. This lane was created from the exact frozen review subject. No author-side PASS claim was treated as certification.

## 2. Verdict

`LANE_VERDICT = BLOCKED`

Material findings:

- `V5R3-F01` — V5-12 remains semantically underbound for normative adversarial row `REV18-ADV-160`: the frozen deterministic case is “callable `measurer` parameter added to production boundary,” but the supposedly concrete mutation program uses `INSERT_SOURCE_FORM(..., value="UNKNOWN")`. The plan never freezes what source form `UNKNOWN` means.

No nonblocking findings. No architecture-decision findings.

V5-10 and V5-11 are closed by v5. V5-12 is not fully closed because all 316 rows must have concrete independently checkable mutation semantics.

## 3. V5-10 — stable-census expectation separation

**CLOSED = YES**

Independent machine parsing of §8.3 established:

- exactly 21 `StableCensusConstructionSpec` records;
- exactly 21 separate `StableCensusExpectation` records;
- exact IDs `CENSUS-01..21` in order for both manifests;
- construction fields are exactly case/builder/subactions/governing callable/probe-observer identity and contain no expected success/failure/trace fields.

The callable manifest makes the execution/comparison split explicit:

- `execute_stable_census_construction(spec: StableCensusConstructionSpec) -> tuple[StableCensusObservation, ...]`;
- `compare_stable_census(observations, expectation) -> bool`.

Thus a normal execution-side `return expected` attack is unavailable through the declared signature without illicit access to the separate expectation store.

CENSUS-19 is separately frozen with four subactions:

- `INSERT`
- `REMOVE`
- `RENAME`
- `KIND_CHANGE`

Each expected subcase requires `FRESH_FIXTURE=1`, the exact action, `GOVERNING_CALL:capture_stable_census`, `MUTATION_OBSERVED=1`, and `RESULT:DEPENDENCY_INVENTORY_DERIVATION_INVALID`. §8.3 additionally requires fresh builder invocation and one real production census call per subaction and explicitly rejects a combined mutation or reused fixture.

The exact test inventory includes anti-cheat families for:

- no-op executor;
- synthesized trace;
- omitted governing callable;
- no mutation.

Task 3 also requires each individual CENSUS-19 subcase to have `governing_call_count == 1` and `mutation_observed is True`.

## 4. V5-11 — oracle request/expectation separation and mechanism closure

**CLOSED = YES**

Independent machine parsing of §8.7 established:

- exactly 30 `OracleInspectionRequest` records;
- exactly 30 separate `OracleInspectionExpectation` records;
- exact request/expectation ID sequence `A01–A07/B01–B16/C01–C07`;
- request fields contain domain/id/paths/mechanism/forbidden property only and no expected result.

`OracleInspectionObservation` contains actual inspection data (`matches`, `reachable_symbols`, `import_resolution`, `import_succeeded`) rather than an expected enum. The inspector signature accepts only `OracleInspectionRequest`; only `compare_oracle_observation` receives the expectation. The ordinary `return expected` attack therefore is not available through the declared inspector signature without illicit access.

All 12 mechanism families are plan-owned:

`AST_SIGNATURE`, `AST_CALL`, `TEXT_SCHEMA`, `AST_ASSIGNMENT`, `AST_CONSTRUCTOR`, `AST_IMPORT`, `PATH_ABSENCE`, `PACKAGE_MANIFEST`, `DEPENDENCY_MANIFEST`, `IMPORT_RESOLUTION`, `REEXPORT_GRAPH`, and `CALL_REACHABILITY_GRAPH`.

The local-structure mechanisms inspect forbidden surface existence; reachability-dependent properties use graph logic. In particular, the four prior-review problem records now use:

- B03 → `CALL_REACHABILITY_GRAPH`
- B09 → `CALL_REACHABILITY_GRAPH`
- B10 → `CALL_REACHABILITY_GRAPH`
- B11 → `CALL_REACHABILITY_GRAPH`

The graph mechanism is defined to build import, definition and call edges from production entrypoints through local modules and to match only when a selector/helper can reach, select, replace or intercept N4a behavior.

The test inventory parameterizes a positive synthetic falsifier over all 12 mechanism families and requires a concrete observed forbidden match. A separate anti-echo meta-test replaces the inspector with one that always reports absence and requires external comparison to fail. Count/ID equality alone therefore is not the acceptance condition.

## 5. V5-12 — 316 concrete adversarial mutation programs

**CLOSED = NO**

### Mechanical/provenance checks that pass

Independent parsing and recomputation established:

- construction count = 316;
- expectation count = 316;
- row IDs are exactly `REV18-ADV-001..316`, in order;
- duplicate construction IDs = 0;
- duplicate expectation IDs = 0;
- every construction has all required fields:
  - normative row hash;
  - domain;
  - builder id;
  - closed action kind;
  - non-empty typed `FixtureMutationOp` tuple;
  - governing callable id;
  - probe id;
  - post-mutation invariant;
- no construction record contains an `expected*` field;
- no `mutation.REV18-ADV-NNN` placeholder occurs;
- all post-mutation `expected_state_sha256` values independently reproduce from canonical JSON of the exact `action_args` under the §8.9 law.

The execution interface is correctly expectation-separated:

neutral builder → typed mutation ops → direct pre-call read-back/invariant → probe installation → governing callable → actual observation → external comparator.

Builder/action/mutation observer/probe/governing executor signatures do not accept `AdversarialExpectation`. The test inventory includes stage-replacement falsifiers for builder, action, mutation observer, governing-call executor and result probe, and single-field mutation tests for builder id, action kind, action args, callable id, probe id, post-mutation invariant and expected result.

### Normative row binding checks that pass

The normative table was independently parsed from exact spec blob `21e651503bff6dc2b369ad45923d16a3af8adf1c` and contained exactly 316 data rows.

For all 316 rows, not merely first/last samples:

- plan row order matches normative table order;
- plan domain exactly equals the normative Domain cell;
- the row hash independently reproduces as SHA-256 of UTF-8 `trimmed_domain + NUL + trimmed_case + NUL + trimmed_required_outcome`;
- expectation `expected_detail` exactly equals the trimmed normative Required outcome cell.

Representative semantic samples were checked across M1R roots, native container/slice, inventory, load-command structural grammar and Mach-O Header64 and aligned with the normative deterministic case.

### V5R3-F01 — row 160 is still not a concrete frozen mutation

- **id:** `V5R3-F01`
- **class:** MATERIAL / ADVERSARIAL MUTATION SEMANTIC UNDERBINDING
- **exact v5 location:** §8.9 opcode law for `INSERT_SOURCE_FORM` (around lines 7893–7912) and construction record `REV18-ADV-160` (around lines 13502–13526) of plan blob `7df69992b520def485eb4a1cda6b7f0fe8982fdd`.
- **governing Revision-18/convergence evidence:** exact Rev18 spec blob `21e651503bff6dc2b369ad45923d16a3af8adf1c`, adversarial matrix row at spec line 2452: “callable `measurer` parameter added to production boundary” → “row 5 negative scan fails”; binding convergence V5-12 requires concrete closed action kind + typed action arguments whose mutation semantics are independently checkable and forbids implementation-owned reinterpretation/placeholders.
- **adversarial construction:** row 160 freezes:
  `{"opcode":"INSERT_SOURCE_FORM","target":"oracle.surface","value":"UNKNOWN","aux":null}`.
  But the opcode contract says `INSERT_SOURCE_FORM` inserts “the exact synthetic AST/import/package forbidden-form fixture named by value.” No v5 machine block or helper contract defines `UNKNOWN` as the exact AST/source form “callable measurer parameter added to production boundary.” An implementation must therefore invent that mapping. It can choose any source form for `UNKNOWN`—including a different forbidden form that happens to yield `STATIC_REJECT`—and still satisfy row identity/hash, the action-args hash/read-back invariant, real governing-call execution and the external expected outcome. The post-mutation observer proves only that the symbolic value `UNKNOWN` was installed, not that the normative callable-parameter mutation occurred.
- **consequence:** v5 does not provide independently checkable concrete mutation semantics for all 316 rows. Exact provenance binding is intact, but the substantive deterministic-case binding fails at row 160, so V5-12 cannot close.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision is required.

This is not a hash/provenance mismatch and does not reopen Revision-18 architecture. It is a plan-level mechanical closure defect.

## 6. Security/provenance regression

No new contradictory v5 evidence was found for the previously accepted closures. Regression disposition:

- VerifiedRepositoryContext raw-root selector: **PASS** — production keeps one fixed private zero-argument module-root discovery leaf; `verify_repository_context(authority, evaluation_commit)` exposes no raw-root/config/env/DI selector.
- AnchoredS1 provenance: **PASS** — exact S1 is resolved from verified S7/Git and wrapped in a registered `AnchoredS1Handle`.
- Exact-instance opaque-handle validation: **PASS** — registered instance identity, parent context, generation, lifecycle and consumption state remain mandatory; copied guard/token is insufficient.
- Deterministic empty-origin build environment: **PASS** — starts from `env: dict[str,str] = {}` and adds only the seven approved variables.
- M1R one-argument classifier: **PASS** — exactly `data: bytes`.
- RR18-2-N01 0/1/2/3 with zero parser calls: **PASS** — retained as an exact Task-3 RED family and final verification invariant.
- Exact native serialization: **PASS** — §8.4 preserves format token/NUL/count/row encoding, sort law, duplicate rejection and no terminal separator.
- Exact 32-hop precedence: **PASS** — hop-limit check at 32 precedes repeat/cycle evaluation; 31/32/33 and competing-hop-cycle cases remain explicit.
- Mach-O 8/54/43: **PASS** — Header64=8, numeric policy=54, accepted structural=43 with production-parser exercise.
- Exact five-field N4a primitive: **PASS** — exact ordered five-field `N4ABoundaryPrimitive` remains frozen.
- P20 exact two-key closed set: **PASS** — only `requirements_blob_sha256` and `cms_signature_blob_sha256`.
- Row21 retained-only/no-reobservation: **PASS** — production consumes `RetainedRow21Inputs`; five forbidden production call sites are patched to counters and required to remain zero.
- Capability/event honesty: **PASS** — synthetic filesystem/runtime/signed-image/repository fixtures remain capability fixtures only.
- NOT_OBSERVED baseline: **PASS** — `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`.
- Generation B block: **PASS** — `GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`, and the orchestrator cannot enter Generation B while baseline remains NOT_OBSERVED.

These regression PASS results do not override `V5R3-F01`.

## 7. Activity and mutation honesty

`PLAN_MUTATED=NO`  
`IMPLEMENTATION_CODE_MUTATED=NO`  
`PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO`  
`HOST_SCAN_EXECUTED=NO`  
`OTOOL_FILE_HOMEBREW_PIP_EXECUTED=NO`  
`BUILD_SIGN_EXECUTED=NO`  
`GENERATION_B_EXECUTED=NO`  
`LIVE_STAGE_B_EXECUTED=NO`  
`PROVIDER_MODEL_ACTIVITY=NO`  
`PROTECTED_MEDIA_TOUCHED=NO`  
`RUNTIME_ACTIVITY_EXECUTED=NO`

The only repository write in this lane is this authorized review memo.
