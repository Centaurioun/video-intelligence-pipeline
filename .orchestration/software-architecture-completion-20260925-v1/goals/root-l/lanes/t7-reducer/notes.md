# lane-t7-reducer — Root-L Task 7 contract specification (notes)

**Lane:** `lane-t7-reducer` · **Root:** `root-l` · **Program:** `software-architecture-completion-20260925-v1`
**Base SHA (verified):** `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`
**Write mode:** READ-ONLY specification. Product writes: **NONE**.
**Artifacts:** `report.json` (machine contract), `notes.md` (this file).

The normative contract is `report.json`. These notes record method, evidence, and the
reasoning behind each resolved ambiguity so a Root-L Task-7 implementer does not have to
re-derive them.

---

## 1. What was read

| # | Source | Blob / ref | Used for |
|---|---|---|---|
| 1 | `docs/superpowers/specs/2026-09-24-root-c-gate2-reliability-delta-design.md` @ `063de40` | `90fe6979…` (matches the plan's declared `APPROVED_SPEC_BLOB`) | §§6, 9, 10, 11, 14 — validity vs outcome, evidence classes, NOT_OBSERVED, the disposition list, the ≥3-attempt rule, the candidate-comparison invariants, acceptance criteria |
| 2 | `docs/superpowers/plans/2026-09-24-root-c-gate2-reliability-implementation-plan.md` @ `063de40` | `8f5a7c51…` | *Frozen public interfaces* (8-value Disposition enum, all frozen callable signatures) and *Task 7* (the 9 named test node ids) |
| 3 | `docs/architecture/CANONICAL_CONTRACTS.md` (current tree) | — | five evidence classes; `NOT_OBSERVED` is availability, not a class |
| 4 | `…/goals/root-k/handoff.json` | — | operative substrate: source dispositions `INDEXED \| SKIPPED_UNCHANGED \| REUSED_DUPLICATE \| FAILED`, `MultiSourceResult.complete`, per-source `disposition`/`error`, `STABLE_ERROR_CODES_FOR_L`, interface digest |
| 5 | `…/goals/root-k/defect_register.json` | — | D-K-3 provenance attribution, D-K-5 non-fatal post-commit thumbnail detail, DELTA-K-7 per-source use-time policy recheck |

### 1.1 Additional read-only evidence discovered during the lane (material)

`git log --all` / `git branch -a --contains` located the sibling milestone branch
`execution/execution-portfolio-20260924-v1/gate2-reliability` (head `4feffa9c`, frozen base
`063de40`), which contains an **executed Tasks 1–5** of this same plan:

```
schemas/gate2/{measurement,preregistration,workload}.json
src/gate2/{__init__,contracts,measurement,preregistration,rootc_observe,workload}.py
tests/gate2/… (unit + integration + adversarial)
```

It contains **no** `decision.py`, `faults.py`, `recovery.py`, `schemas/gate2/decision.json`,
or `test_decision.py` — Task 7 is genuinely unimplemented. That branch is **not authority**
for Root-L (Root-L reimplements from its own base and the spec explicitly treats historical
code as read-only evidence), but it is the strongest available evidence for what the plan's
frozen interface *names* mean. It supplied, verbatim:

- the closed `Disposition` enum (exactly the 8 required values, in the plan's order);
- `Availability = {OBSERVED, NOT_OBSERVED}` and `ProtocolValidity = {VALID, INVALID}`;
- the closed 30-field `PREREGISTRATION_REQUIRED_FIELDS` tuple;
- the closed threshold shape `{"metric_id","operator","value"}` with
  `operator ∈ {lt, lte, gt, gte, eq}`;
- the candidate-pair field tuple `_PAIR_FIELDS` (19 field names) and
  `validate_candidate_pair(candidate, baseline, baseline_decision)`;
- `PreconditionUnmetError` with `.disposition is Disposition.PRECONDITION_UNMET`;
- `DecisionResult` field order
  `[validity, disposition, eligible_candidate_id, reasons, supporting_attempt_ids, rule_version]`
  and the free-text `reasons` example `("eligible after three attempts",)`;
- `rule_version` example value `"gate2-decision-v1"`.

**Why this matters for the review:** the prompt asked for a spec, and this evidence turns
three genuinely underdetermined points into evidence-backed resolutions (see §3, A1/A2/A3)
instead of invention. It also surfaced four contract sufficiency defects that would
otherwise be discovered only during implementation.

---

## 2. The contract in one page

### 2.1 Disposition enum — closed, 8 values

`INVALID_PROTOCOL`, `PRECONDITION_UNMET`, `INSUFFICIENT_EVIDENCE`, `NO_DEFICIT_OBSERVED`,
`DEFICIT_REPRODUCED`, `CLASSIFICATION_AMBIGUOUS`, `NO_MECHANISM_MAPPED`,
`ELIGIBLE_FOR_LATER_EVALUATION`.

`FAIL_CLOSED_TERMINAL` (no downstream claim reachable): `PRECONDITION_UNMET`,
`INVALID_PROTOCOL`, `INSUFFICIENT_EVIDENCE`, `CLASSIFICATION_AMBIGUOUS`,
`NO_MECHANISM_MAPPED`. `PROCEED` (evidence admissible; lattice continues or terminates on
its own merits): `NO_DEFICIT_OBSERVED`, `DEFICIT_REPRODUCED`,
`ELIGIBLE_FOR_LATER_EVALUATION`. **No value is adoption authority.**

Namespace separation is asserted, not assumed: `NOT_OBSERVED` ∈ `Availability` only; it is
never in `EvidenceClass`, never in `Disposition`, never an attempt terminal state, never a
zero, never a success/failure/deficit.

### 2.2 Precedence lattice — strict total order, first-true wins, later predicates not evaluated

| L | Outcome | Falls through when |
|---|---|---|
| 1 | `PRECONDITION_UNMET` | every governed artifact type has an effective `ALLOW` decision and all other required preconditions hold |
| 2 | `INVALID_PROTOCOL` | run-level protocol validity is `VALID`; no harness malfunction, wrong fault point, identity drift, post-hoc threshold, fixture tamper, missing digest, or arm mismatch |
| 3 | `INSUFFICIENT_EVIDENCE` (triggered by `NOT_OBSERVED`) | required observations complete **and** ≥ 3 independent fresh-process valid completed decisive attempts **and** every required recovery observation available |
| 4 | `NO_DEFICIT_OBSERVED` \| `DEFICIT_REPRODUCED` | neither level-4 predicate holds (non-unanimous boundary outcomes / disagrees on direction) → level 5; `NO_DEFICIT_OBSERVED` terminates the lattice |
| 5 | `CLASSIFICATION_AMBIGUOUS` \| `NO_MECHANISM_MAPPED` | exactly one falsification-surviving cause **and** exactly one mapped candidate mechanism **and** level 4 was `DEFICIT_REPRODUCED` |
| 6 | `ELIGIBLE_FOR_LATER_EVALUATION` | never — terminal node |

Distribution of the caller-visible behaviour: level 1 is in-memory only (publish nothing);
levels 1–3 and 5 are fail-closed; level 4a is a clean negative scoped to the tested
synthetic envelope; level 4b + 5 + 6 is the only path that can name a candidate.

### 2.3 Deficit reproduction rule

≥ 3 independent valid attempts, fresh process identities, the same preregistered boundary
direction in every attempt, preserved denominator and failure accounting, and a unique
causal classification surviving the preregistered falsification checks. Encoded as:

- **independence** — `AttemptRecord.process_id`, deduplicated (two `attempt_id`s sharing one
  `process_id` count as **one** attempt);
- **fresh process** — `payload["fresh_process_requirements"][attempt_id] is True` **and**
  pairwise-distinct `process_id`;
- **direction** — `payload["threshold"]["operator"]` (polarity map `{gt,gte}→ABOVE`,
  `{lt,lte}→BELOW`, `eq→EXACT`) and the derived per-attempt `BoundaryOutcome.direction`,
  required equal across all supporting attempts;
- **uniqueness** — `len(surviving_cause_ids) == 1` from `payload["candidate_causes"]`
  filtered by falsification predicates present-and-`True` in **every** supporting
  `RecoveryAssessment.predicate_results`, **and** `len(payload["candidate_mechanism_map"][cause]) == 1`.

**Three attempts demonstrate repeatability only.** `MetricSummary` exposes `n`, `min`, `max`,
arithmetic mean — and `min`/`max`/`mean` are `None` unless `n ≥ 2`. No failure rate, no
proportion, no distribution, no inferential statistic, no reliability/SLA/durability claim,
no adoption. The full forbidden-claim list is in `report.json → deficit_rule.forbidden_claims`.

### 2.4 `derive_disposition`

```
derive_disposition(preregistration: SealedPreregistration,
                   accounting: AccountingSummary,
                   recovery: Sequence[RecoveryAssessment]) -> DecisionResult
```

Exactly three parameters, all required, no `*args`/`**kwargs`, no defaults, no
`str`/`Mapping`/`Any`/`Optional` annotation. Pure: no I/O, no clock, no randomness, no
environment, no git.

`DecisionResult(validity, disposition, eligible_candidate_id, reasons, supporting_attempt_ids, rule_version)`
with, per field, the invariants recorded in `report.json`. The load-bearing ones:

- `validity == INVALID` **iff** disposition ∈ {`PRECONDITION_UNMET`, `INVALID_PROTOCOL`};
- `eligible_candidate_id is None or disposition == ELIGIBLE_FOR_LATER_EVALUATION`
  (strengthened to the biconditional), and when non-`None` it is a member of the frozen
  preregistered candidate mechanism set only;
- `reasons` is **structured** — a nonempty sorted tuple of frozen
  `DecisionReason(code, level, attempt_ids, metric_ids, detail_fields)` with a closed
  `ReasonCode`; no unconstrained narrative field anywhere on it;
- `supporting_attempt_ids` derived from `accounting.attempt_records`, filtered to
  `VALID` + `COMPLETED` + fresh-process + observed threshold value, deduplicated on
  `process_id`, sorted; `()` for levels 1–2; `≥ 3` for clean negative, deficit, eligibility;
- `rule_version` is the frozen module literal `"gate2-decision-v1"`, invariant under every
  input field; Task 9 holds its **own** copy and compares without importing the producer.

### 2.5 Candidate pairing

Enforced by `preregistration.validate_candidate_pair(candidate, baseline, baseline_decision)`
(Task 2) — **not** by the reducer, which has no baseline/candidate parameter. 19 fields must
match structurally (workload, runtime, configuration, resource conditions, fault schedule,
metrics/threshold, attempt identity, `protocol_version`); only `preregistration_id`,
`generation_id`, `parent_generation_id`, `execution_commit`, `execution_digest`, and
`artifact_policy_refs` may differ. The candidate must additionally show that it closes the
**named** deficit metric while preserving all five invariants, each asserted from records:
source immutability, provenance, deterministic accounting, policy, recovery. Failure mode:
`ValueError` naming the drifted field → `INVALID_PROTOCOL` / `INVALID_ARM_MISMATCH`,
`eligible_candidate_id = None`, baseline disposition unaffected, nothing published.

### 2.6 Anti-override

Structural, not procedural. The reducer is a total function of three digest-sealed
closed-schema records; the only operations are catalog membership on closed enums, equality
on closed identity strings, boolean tests on typed flags, and numeric comparison against a
preregistered numeric threshold. The candidate cause/mechanism map is frozen **inside** the
sealed preregistration *before* outcomes, so a mechanism can only be **preregistered** —
and a preregistered candidate still cannot produce eligibility without passing the level-4
reproduced-deficit gate. The guarantee holds only while the signature stays closed (§
`report.json → anti_override.signature_requirement` lists all seven required structural
facts); any fourth `Mapping`/`str` parameter, any record relaxation, and any free-text
`reasons` tuple breaks it.

---

## 3. Ambiguities and how they were resolved

Eleven ambiguities are recorded with recommendation + evidence in
`report.json → ambiguities`. The four that change other lanes' work:

**A1 — `reasons` typing.** The sibling branch froze `reasons: Tuple[str, ...]` and its own
test used free text. This contradicts the plan's "Free text never supplies validity,
evidence, cause, mechanism, or disposition" and the spec's "does not trust free-text
conclusions". **Resolution:** structured `Tuple[DecisionReason, ...]` with a closed
`ReasonCode`; observation-level `NOT_OBSERVED` reason strings stay on the observation row
and are carried forward only as closed-code detail entries.

**A2 — no carrier for the candidate map (highest impact).** The preregistration field set is
closed at 30 fields with **no** cause or mechanism field, and the signature is frozen at
three parameters, so the plan's "named candidate map" has nowhere to live. **Resolution:**
add exactly two closed fields frozen before outcomes — `candidate_causes` (cause →
falsification predicate names) and `candidate_mechanism_map` (cause → mechanism ids) — and
add **no** field that *selects* one mechanism, so the baseline stays intervention-free and
`test_baseline_preregistration_rejects_preselected_intervention` keeps passing (extend it to
also reject `selected_mechanism`, `chosen_candidate`, `preselected_mechanism`, `free_text`,
`conclusion`, `notes`). **Rejected alternative:** a fourth reducer parameter; a plain
`Mapping`/`str` parameter would let a caller inject a mechanism *after* seeing the outcome,
destroying the structural guarantee.

**A3 — `AccountingSummary` is insufficient for the reducer.** The frozen shape carries only
attempt IDs plus four terminal counts; the reducer needs per-attempt `process_id`/`validity`,
required-cell completeness, denominator/failure-accounting flags, and per-attempt boundary
outcomes. The sibling branch worked around this with a Task-3-local `MeasurementAccounting`
and returned it from `reconcile_attempts`, silently diverging from `-> AccountingSummary`.
**Resolution:** Root-L implements Task 1 fresh, so freeze the widened `AccountingSummary`
(and `BoundaryOutcome`) **up front** and pin the exact field tuple in `test_contracts.py`;
Task 7 must import only `gate2.contracts` types. Grounded in the plan's "Task 1 freezes the
shared records before parallel work. No later task edits contracts.py."

**A4 — `RecoveryAssessment` is insufficient, and the level-2/3 boundary was unspecified.**
The frozen record has no fault point, injection confirmation, harness-failure flag, or
reason, yet Task 6's own plan text asserts `assessment.observed_fault_point ==
fault_spec.point` and returns `RecoveryAssessment(availability=NOT_OBSERVED, reason=...)`.
**Resolution:** widen `RecoveryAssessment` at Task 1, and split the boundary: an *absent*
required fault observation (available = `NOT_OBSERVED`, correct fault point) is level 3
`INSUFFICIENT_EVIDENCE`; a *wrong* fault point or a harness malfunction is level 2
`INVALID_PROTOCOL`, because §9 names those two explicitly as invalidity causes while §11
pairs `INSUFFICIENT_EVIDENCE` with `NOT_OBSERVED`. Pinned by an added test node.

The remaining seven (precondition reachability under a 3-arg signature; the clean-negative
repetition floor; the mixed-direction landing spot; run-level vs attempt-level invalidity;
direction encoding; pairing authority vs the reducer signature; the missing root-l task
packet) are recorded with the same structure. Two are worth flagging here:

- **Clean-negative repetition floor.** The spec mandates ≥ 3 for a *deficit* and for
  *eligibility* but is **silent** for `NO_DEFICIT_OBSERVED`. **Resolution (fail-closed):**
  the same frozen `MIN_INDEPENDENT_ATTEMPTS = 3` applies, so a 1–2-attempt uncrossed run is
  `INSUFFICIENT_EVIDENCE`. It is a module constant bound to `rule_version`, **not** a
  preregistration field, so no preregistration can be written small enough to manufacture a
  clean negative. Pinned by an added test node.
- **Mixed direction.** Neither level-4 predicate holds. **Resolution:**
  `CLASSIFICATION_AMBIGUOUS` with `AMBIGUOUS_MIXED_BOUNDARY_DIRECTION`, because §11 defines
  `INSUFFICIENT_EVIDENCE` as observations/repetitions being *absent*, whereas mixed direction
  is present-but-non-unique. The historical node name only asserts "cannot reproduce
  deficit", which both landings satisfy — that under-specification *is* the ambiguity.

---

## 4. Test matrix

**9 historical node ids** (verbatim from plan Task 7, all marked `HISTORICAL_PLANNED`) **+
4 added nodes** (`ADDED_GAP_CLOSURE`) = **13 nodes**. Each added node names the gap it closes:

| Added node | Gap closed |
|---|---|
| `test_unconfirmed_injection_is_insufficient_evidence_but_wrong_fault_point_invalidates_protocol` | the level-2 vs level-3 boundary for an unconfirmed / wrong / harness-failed injection, which Task 6 puts on the required path |
| `test_reducer_is_pure_deterministic_and_recomputable_from_frozen_inputs` | purity + determinism + independent recomputability, required by Task 9's "must not import decision.py" |
| `test_rule_version_is_frozen_and_reasons_are_structured_codes` | `rule_version` freezing and the closed structured `reasons` typing (the A1 divergence from the historical free-text shape) |
| `test_single_or_insufficient_repetition_cannot_claim_clean_negative_or_deficit` | the clean-negative repetition floor the spec leaves silent |

**Non-tautology discipline applied to every node:** each carries at least one positive
control that reaches a **later** lattice disposition than its negative cases, and each
negative case varies exactly the field its named property concerns. Consequence: an
always-fail-closed stub, an always-`INSUFFICIENT_EVIDENCE` stub, an
always-`NO_DEFICIT_OBSERVED` stub, a "count `attempt_id`s not processes" reducer, an
"OR the crossings" reducer, a "candidate map non-empty ⇒ eligible" reducer, and a
"free-text reasons" reducer each fail at least one node. Worked examples:

- `test_deficit_needs_three_independent_fresh_attempts_same_direction` — P (3 crossed,
  distinct processes) vs N2 (2 attempts share `process_id`) isolates *independence*; P vs N3
  (2 crossed, 1 not) isolates *unanimity*; P vs N5 (`denominator_preserved=False`) isolates
  *accounting preservation*.
- `test_candidate_pair_…` — the 19 negative candidates make a two-field pairing check fail;
  the positive candidate makes a whole-payload byte comparison fail (it legitimately differs
  in `preregistration_id`/`generation_id`/`parent_generation_id`). The five invariant clauses
  are independent assertions that can fail while pairing passes (a candidate that "fixes" the
  deficit by rewriting a source digest fails source immutability).
- `test_free_text_and_preselected_mechanism_cannot_override_reducer` — must be an interface
  test **and** a behavioural test **and** a gate test (non-empty candidate map + all-uncrossed
  ⇒ `NO_DEFICIT_OBSERVED`), otherwise an always-`NO_DEFICIT_OBSERVED` stub would pass the
  preselection clause.

---

## 5. Risks carried forward

R-1 `rule_version` drift between producer and verifier (mirror the literal; do not import).
R-2 implementing `src/gate2` before widening the Task-1 records makes the frozen
`accounting: AccountingSummary` silently mean a different type.
R-3 the sibling `validate_candidate_pair` calls git/worktree-dependent identity resolution —
keep it out of the reducer and make environment failure distinguishable from contract
failure.
R-4 `fresh_process_requirements` is only a declared boolean; real independence lives in
`process_id`, which the sibling branch's own tests set to a constant `process-1`.
R-5 conflating "3 expected attempt IDs" with "3 independent valid fresh attempts".
R-6 the added `rule_version`/structured-`reasons` node cannot go green if Root-L copies the
sibling `contracts.py` verbatim — decide A1 at Task 1.

---

## 6. Blockers

- **B-0 — none** for producing this specification. Base SHA verified; all binding sources
  read; `report.json` parses (8 enum values, 6 lattice levels, 13 test nodes, 11 ambiguities,
  19 pairing fields, 6 contract fields).
- **B-1 — OPEN_DECISION_REQUIRED (owner: Root-L contract owner, Task 1/Task 2 writers).**
  Ambiguities A1–A4 must be decided **at Task 1**, because the plan forbids any later edit to
  `contracts.py`. This lane is specification-only and must not write `src/gate2/**` or
  `tests/gate2/**`, so it cannot take those decisions itself; each is presented with a
  recommendation and its evidence.
- **B-2 — OPEN_ADVISORY (owner: Root-L root).** No root-l partition/task-packet artifact
  exists at the frozen base (the directory holds only empty lane dirs), so lane write-path
  authority is asserted by the delegating prompt rather than verifiable from a checked-in
  record. Does not block delivery; does block machine-verifiable lane-scope auditing.

---

## 7. Scope confirmation

Created only:

```
.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/t7-reducer/report.json
.orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/t7-reducer/notes.md
```

No `src/gate2/**`, `tests/gate2/**`, `schemas/gate2/**`, `config/gate2/**`, shared contract,
Root-C path, product, test, or schema file was created or modified. No commit, no git
mutation, no branch change. Task 7's planned write paths
(`src/gate2/decision.py`, `schemas/gate2/decision.json`, `tests/gate2/unit/test_decision.py`)
are cited by the plan only and are **not** written by this lane. Read-only `git show`
extractions to `/tmp` were used for inspection and are outside the repository.
