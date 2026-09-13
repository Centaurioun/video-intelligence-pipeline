# Gate-2 Lane D — Evidence-to-Mechanism Decision Rules and Maturity/Exit Criteria

**Run / lane:** `run-20260913-gate2-wp1` / lane `D`
**Work package:** G2-WP1 — measurement, failure-injection, recovery & mechanism-selection design
**Gate / maturity at entry:** Gate 2 — Reliability / Scale / `M1_CONTRACTED`
**Write mode:** exclusive ownership of this one memo only; no git mutation, no commits, no caches, no installs, no network
**Verdict carried by this lane:** design of decision rules only — **no mechanism in the Section 3 list is recommended, preselected, required, or adopted**

## Lane preflight tuple

Verified read-only (`git rev-parse --show-toplevel`, `pwd -P`, `git rev-parse --abbrev-ref HEAD`, `git rev-parse HEAD`) before this memo was written. `head_sha == base_sha` and the branch matches, so the lane proceeded; no mismatch required repair and no mutation was performed.

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
branch=controller/gate2/portfolio-v1
base_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
head_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate2-wp1/lanes/D-evidence-to-mechanism-decision-rules.md
```

## Lane preflight — frozen authority envelope verified, nothing changed

| Item | Frozen value | Verification performed | Result |
| --- | --- | --- | --- |
| `CANONICAL_AUTHORITY_SHA` (`origin/main`) | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | `git rev-parse origin/main` | matches |
| `CONTROLLER_BASE_SHA` (`controller/gate2/portfolio-v1` HEAD) | `89ae0cf5c1feaaecc7b59434860d7f6f6e11f460` | `git rev-parse HEAD`, `git rev-parse --abbrev-ref HEAD` | matches |
| `GATE_EXECUTION_BASE_SHA` | `2d9981c1de62b77df6b095aadbc72439a86356a3` | `git merge-base HEAD origin/main`; object type `commit` | matches |
| `SHARED_CONTRACT_BLOB` (`docs/architecture/CANONICAL_CONTRACTS.md`) | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `git hash-object` at HEAD and `git rev-parse origin/main:<path>` | identical at both |
| Gate-2 maturity | `M1_CONTRACTED` | `docs/gates/gate2/COORDINATOR_STATE.md:13` | matches |
| Reliability / scale deficit | `NOT_OBSERVED` | `docs/gates/gate2/COORDINATOR_STATE.md:14` | matches |

Read-only observations that shape this memo's evidence boundary:

- **R1.** `docs/portfolio/portfolio-v1/resource-policy-v2.yaml` is **absent** from this controller worktree HEAD; it exists at `origin/main` and was read read-only via `git show`. This is an availability observation, **not** an evidence class.
- **R2.** The controller branch is 2 commits past the merge-base and `origin/main` is 10 commits past it; canonical `main` is intentionally not merged into this branch. Authority is read from `origin/main` blobs.
- **R3.** `schemas/gate0/metrics.json` carries only benchmark/quality fields (`numerator`, `denominator`, version digests, `benchmark_status`, `validity`); it has **no** duration, throughput, concurrency, or resource field.
- **R4.** `schemas/gate0/runtime_and_failure_ledger.json` carries discrete events (`FAILURE`, `RETRY`, `EGRESS_BLOCKED`, `INVALIDATION`, `ROLLBACK`, `TOMBSTONE`, `SECRET_SCAN`) with byte counts and identities, but **no** duration, rate, queue-depth, or cache-efficiency field.
- **R5.** `src/gate0/failure.py:64` builds the idempotency key from `(run_id, stage, input_digest, config_digest, tool_environment_digest)`; `target_set_digest` is stored on the record but is **not** an input to that key.
- **R6.** `src/gate0/failure.py:111-117` asserts target conservation `planned == succeeded + failed + omitted + quarantined`; `:120-123` asserts source bytes are unchanged.
- **R7.** `resource-policy-v2.yaml` predeclares `max_concurrent_without_new_measurement: 1` for heavy local and ffmpeg/model exec, and `writer_expansion.requirement: MEASURED_ACCEPTED_MILESTONE_THROUGHPUT_WITHOUT_UNACCEPTABLE_CONTENTION_OR_REWORK`. It declares **no numeric** "unacceptable contention" threshold.
- **R8.** `docs/gate0/implementation-receipt.md:37-38` states that the T11 acceptance test "is a projection over checked-in contracts and synthetic inputs. It does not claim that real runtime execution occurred."
- **R9.** `docs/project/01_CURRENT_STATE_AND_HANDOFF.md:159` records that `errno=8` (resolver failure) "must not be silently relabeled as `APP_SANDBOX / DENIED`", and `:161-164` records that an unauthorized provider-transport probe occurred and is **not** an authorized measurement.

---

## 1. Formalised preregistered decision procedure

Governing chain, made explicit and ordered:
**simple configuration × exact authorized workload × exact deterministic fault/capacity protocol → reproducible measured deficit → causal deficit classification → smallest missing mechanism considered.**
Nothing in this section asserts that any link in that chain currently holds. Today the chain is broken at its first link for lack of a frozen authorized workload.

### 1.1 Declared inputs (all must exist and be digest-named before execution)

| ID | Input | Required form |
| --- | --- | --- |
| `I1` | Authorized workload identity | exact target-set digest, exact input revision set, declared total population |
| `I2` | Simple configuration under test | config digest + tool/runtime/environment digest |
| `I3` | Deterministic fault/capacity protocol | exact injection points, parameters, seed, repetition count `N` |
| `I4` | Metric definitions | `metric_id`, `population_id`, `numerator`, `denominator`, `calculation_version` (mirroring the `metrics.json` metric shape) |
| `I5` | Preregistered thresholds | numeric deficit bound, deadline, contention bound, amplification bound |
| `I6` | Classification rule | mapping from measurement pattern to exactly one class in Section 2 |
| `I7` | Evidence-class declaration | one canonical class per claim (Section 4) |
| `I8` | Run/attempt identity | `run_id`, idempotency key, `attempt_id`, `retry_of` |
| `I9` | Authority | currently effective `ALLOW` `policy_decision_id` per governed input; discovery authorization where applicable |
| `I10` | Freeze record | digest over `I1`–`I9`, recorded **before** the first attempt |

### 1.2 Required preconditions (any failure blocks the run, not the conclusion)

- `P1` The configuration under test is the **simplest admissible design**, and contains none of the Section 3 mechanisms.
- `P2` The workload is exact, bounded, and authorized; protected/archive media is out of bounds absent separate explicit authority.
- `P3` The protocol is deterministic and repeatable: identical `I1`–`I5` produce an identical result digest.
- `P4` Every governed input has a currently effective `ALLOW` decision validated **at dispatch**, not at planning time (`CANONICAL_CONTRACTS.md` §5).
- `P5` All thresholds are numeric, non-placeholder, and frozen; they are never edited inside a run — the D28 discipline ("Freeze these values before a scored run and never change them inside that run") is applied to Gate-2 thresholds by analogy.
- `P6` The upstream dependency set is frozen: Gate-0 terminal state, and any Gate-1 representation/arm choice the workload depends on (D15 is still `REVERSIBLE`, so this is currently unsatisfied).
- `P7` The measurement producer is a **deterministic tool**; no model or human judgment sits in the measurement path.
- `P8` Heavy local exec concurrency is ≤ the resource-policy bound (`max_concurrent_without_new_measurement: 1`) unless a prior measurement explicitly raised it, so contention is not silently conflated with latency.

### 1.3 Ordered procedure

| Step | Action | Fail-closed behavior |
| --- | --- | --- |
| `S0` | Re-verify `I10` freeze digest and every precondition `P1`–`P8`. | Any mismatch or unmet precondition halts before measurement → `T2`, `T3`, or `T7`. |
| `S1` | Execute the frozen protocol against the frozen simple configuration, `N` preregistered repetitions. | Aborted attempts are recorded as outputs, never as absent rows (`CANONICAL_CONTRACTS.md` §6). |
| `S2` | Admissibility check: policy/identity integrity of the run (D29). | Policy or identity violation → `T2`; the run is **invalid** and yields no deficit inference. |
| `S3` | Protocol-validity check: coverage completeness, digest binding, well-formed mapping/origin/time-base/uncertainty evidence. | Malformed or partial evidence → `T3` (`INVALID_PROTOCOL`), which cannot yield `PASS` or a deficit claim (`CANONICAL_CONTRACTS.md` §3). |
| `S4` | Conservation and presence check: `planned == succeeded + failed + omitted + quarantined`; every declared output digest present or exactly rebuildable; every rollback legal under the `failure.py:21` transition map. | A conservation break is itself the candidate durability measurement, not an error to suppress. |
| `S5` | Evaluate the preregistered decision rule: is the preregistered deficit bound crossed? | Not crossed → `T1` **NO_DEFICIT_OBSERVED**. Crossed → continue. |
| `S6` | Reproduce: repeat the frozen run. | Crossing does not reproduce → `T4`; no deficit is claimed. |
| `S7` | Causally classify using Section 2: test each candidate class's *establishing* pattern **and** its *false-suggestion* pattern. | Establishing pattern absent → that class is `NOT_OBSERVED` (status), not established. |
| `S8` | Identify the **smallest missing mechanism**: the minimal addition whose removal is exactly the falsified simpler assumption. | No listed mechanism corresponds → `T6`. |
| `S9` | Emit a machine-readable disposition naming one mechanism as eligible for later evaluation. | Emission is **not** authority to adopt (`T8`). |

### 1.4 Terminal branches (every branch is a legitimate result)

| Branch | Meaning | Consequence |
| --- | --- | --- |
| `T1` `NO_DEFICIT_OBSERVED` | The simpler design met the preregistered bound under the frozen workload and protocol. | **The mechanism is NOT justified.** All nine Section 3 branches close for this workload/protocol/config. |
| `T2` `RUN_INVALID_POLICY_OR_IDENTITY` | A policy or identity failure occurred (D29). | Run invalidates; a new versioned run is required. No deficit inference. |
| `T3` `PROTOCOL_INVALID` | Coverage, binding, or evidence-shape defect. | No deficit inference; correct and re-preregister. |
| `T4` `DEFICIT_NOT_REPRODUCED` | Crossing observed once but not on repetition. | No deficit claim; treat as an observability or environment-attribution question. |
| `T5` `CLASSIFICATION_AMBIGUOUS` | Two or more classes survive their falsification tests. | No mechanism selection; sharpen the protocol, do not skip to mechanism choice. |
| `T6` `NO_MECHANISM_MAPPED` | A deficit exists but no Section 3 mechanism addresses it. | No mechanism justified; the gap may be observability, workload scope, or authorization. |
| `T7` `INSUFFICIENT_OBSERVABILITY` | The artifact contract cannot carry the required fact even when available. | Only admissible next step is observability work — **not** mechanism work. |
| `T8` `MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION` | Deficit measured, reproducible, classified, and mapped. | The named mechanism may be **evaluated** later; adoption still requires separate authority and a second preregistered comparison of simple vs candidate. |

### 1.5 What must be frozen before the run (preregistration)

Frozen and digest-recorded prior to the first attempt: `I1` workload identity; `I2` configuration and tool-environment digests; `I3` injection points, parameters, seed, and `N`; `I4` metric definitions with `calculation_version`; `I5` every numeric threshold; `I6` the classification mapping; `I7` the evidence class asserted for each claim; `I8` run/attempt identity and idempotency keys; `I9` policy decisions; `I10` the freeze digest itself. Also frozen: the stopping rule, the repetition count, and the exact list of observations that would **close** each mechanism branch (§1.6). Post-hoc threshold edits, arm switching mid-run, silent dropping of failed windows, and relabeling of unattributed failures are prohibited — the last two are the exact failure modes D29 and the `errno=8` precedent were written to prevent.

### 1.6 Falsifiability: the observations that close each mechanism branch

The procedure is falsifiable because every branch terminates on a named observation, and because `T1` closes all mechanism branches at once. The specific closing observations:

| Mechanism | Observation that closes the branch (mechanism NOT justified) |
| --- | --- |
| persistence | After the preregistered interruption, every `SUCCEEDED` attempt's declared outputs remain present or exactly rebuildable from retained inputs and recipes. |
| cache | Measured repeated-work share over identical logical idempotency keys is at or below the preregistered bound. |
| queue | Serial execution of the frozen workload completes within the preregistered deadline with zero coverage loss. |
| scheduler | Every declared target is attempted and makespan is within the preregistered bound of the serial baseline. |
| retry/backoff | No retryable transient failure class recurs across the preregistered repetition set. |
| lease | No duplicate execution of one idempotency key is observed at the declared concurrency. |
| vector persistence | Index/representation rebuild share is at or below the preregistered bound under the D16 disposable-index baseline. |
| Drive materialization | Measured coverage shortfall attributable to unavailable bytes is exactly zero. |
| proxy lifecycle | Orphan/leak count is zero after the preregistered lifecycle protocol and proxy regeneration share is at or below bound. |

A procedure with post-hoc thresholds, or one that reinterprets `T1` as "the deficit was hidden", would be unfalsifiable. Preregistration is what makes `T1` binding rather than negotiable.

---

## 2. Causal deficit classification taxonomy

**Canonical anchors.** The five classes are `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE` (`CANONICAL_CONTRACTS.md` §2; D07). `NOT_OBSERVED` is a **status field**, not a class (`CANONICAL_CONTRACTS.md` §2, §3 `assertion_status`; D08). A review decision may accept an assertion for a named use but **does not promote its class** (§2). Every class below is an *interpretation over* `MEASURED` evidence; the classification itself is `EDITORIAL_INFERENCE` unless the mapping rule `I6` was preregistered, in which case the mapping is a deterministic application of a frozen rule to `MEASURED` inputs.

**C2.1 Capacity.** *Definition:* a declared resource quantity (bytes, heavy-exec slots, storage, memory) exceedance while correctness is preserved. *Establishes:* a deterministic measurement of the named resource against a preregistered bound with complete coverage and conservation intact. *Falsely suggests:* a slowdown with no named resource and no declared bound — e.g. a resolver `errno=8` read as a sandbox capacity denial (`01_CURRENT_STATE…:159`), or one slow run. *Distinguish:* require the resource to be named, measured, and bounded; if not, record the class `NOT_OBSERVED`. Capacity is about a bound; latency is about time.

**C2.2 Latency.** *Definition:* time-to-complete for a defined unit exceeds a preregistered deadline while resources remain within bounds. *Establishes:* `N` preregistered repetitions with a named clock, defined unit, declared population, and environment digest, showing the distribution crossing the deadline. *Falsely suggests:* a cold start, a one-off artifact build, debug logging, or a single sample presented as a distribution; also unplanned inline probes. *Distinguish:* preregistered deadline + defined unit + `N` ≥ preregistered repetitions + no concurrent heavy exec (`P8`). No sub-second or frame-accurate figure is fabricated (AGENTS.md 7).

**C2.3 Durability / data-loss.** *Definition:* an admitted `SUCCEEDED` attempt's declared output is absent or unrebuildable after a preregistered interruption. *Establishes:* crash/restart at preregistered injection points, then conservation (`failure.py:111`) **and** presence-or-exact-rebuildability of each declared digest (`CANONICAL_CONTRACTS.md` §6). *Falsely suggests:* bytes deleted because policy expired — which is *declared rebuildability unavailability* with a retained tombstone (§6), not loss; or an omitted target treated as an absent row instead of an explicit omission (§6: "Failures and omissions are outputs, not absent rows"). *Distinguish:* silent absence without an explicit omission/rollback event is the only durable-loss signature; absence **with** a legal transition (`AVAILABLE→QUARANTINED→CLEANUP_PENDING→{CLEANED,TOMBSTONED}`, `failure.py:21`) is declared, accounted unavailability.

**C2.4 Concurrency / consistency.** *Definition:* ≥2 executors interleave on one logical unit or shared projection producing divergent state. *Establishes:* measured duplicate execution of one idempotency key, or a rebuilt projection whose digest differs from the recorded current state, under a preregistered concurrent protocol. *Falsely suggests:* two attempts sharing `input_digest` but differing in `config_digest`/`tool_environment_digest` are legitimately distinct attempts; a `retry_of` chain misread as duplication. *Distinguish:* compare the full key inputs from `failure.py:64`. Note R5: `target_set_digest` is not among them, so two attempts over different target sets can share a key — that observation is a candidate consistency finding but remains `EDITORIAL_INFERENCE` until measured against the establishing pattern.

**C2.5 Recovery-time.** *Definition:* the work, elapsed time, or attempt count needed to return to a declared state after interruption exceeds a preregistered bound. *Establishes:* a preregistered interruption plus measured attempt/event counts and duration to reach the legal target state, repeated `N` times. *Falsely suggests:* the wall clock of a full cold rebuild that is not attributable to recovery; or counting a fresh run as recovery — D29 requires a new versioned run after invalidation, so a re-run is not recovery. *Distinguish:* recovery is defined by target state and counted events/attempts, not by seconds alone; the interruption must be preregistered.

**C2.6 Failure-amplification.** *Definition:* one fault produces superlinear growth in failed/omitted/quarantined targets or in retry attempts. *Establishes:* deterministic comparison of conservation counts across a fault-free run and a preregistered single-fault run with an identical `planned` denominator, yielding an amplification factor against a preregistered bound. *Falsely suggests:* a policy/identity failure that invalidates the whole run and therefore trivially "amplifies" — that is invalidation, not amplification (D29); or an unbounded retry loop that is a configuration choice rather than an observed property. *Distinguish:* require the fault to be non-invalidating (resource/quality class per D29) and require the denominator to be identical across arms.

**C2.7 Observability.** *Definition:* the preregistered decision rule cannot be evaluated because no artifact field can carry the required quantity even when the fact is available. *Establishes:* a deterministic audit showing the required quantity has no carrier in the frozen artifact set, R3 and R4 being the current concrete instances. *Falsely suggests:* a missing value that is actually `NOT_OBSERVED` availability; or an operator simply not having looked. *Distinguish:* `NOT_OBSERVED` = the fact is unavailable; observability deficit = the contract cannot carry it even when available. Observability is a meta-class about decidability of the evidence apparatus, so it terminates at `T7` and never justifies a mechanism.

**Discrimination summary.** Capacity vs latency: bound versus time. Durability vs declared unavailability: unaccounted absence versus a legal retention transition. Consistency vs legitimate distinct attempts: the full idempotency key. Amplification vs invalidation: D29 class of the triggering fault. Observability vs `NOT_OBSERVED`: missing carrier versus missing fact.

---

## 3. Per-mechanism justification table

**How to read this table.** Every row is a *conditional*: it states the minimal measured pattern that would justify **later evaluation**, never adoption, and only after the named simpler alternative has been **demonstrably falsified** under the Section 1 procedure. The evidence-class column is deliberately `MEASURED` for every row: a reliability-deficit justification that would carry any other class is by construction inadmissible. **No mechanism in this table is justified today.**

| Mechanism | Deficiency it would address | Minimal measured evidence pattern justifying LATER EVALUATION | Simpler alternative that must first be demonstrably falsified | Evidence class | Adoption status today |
| --- | --- | --- | --- | --- | --- |
| persistence | Attempt/results records lost across interruption; no durable ledger to rebuild from | In a valid run, a `SUCCEEDED` attempt's declared output is absent after a preregistered interruption **and** not exactly rebuildable from retained inputs/recipes, with conservation broken | Rebuildable projections from retained artifacts + run manifest (`CANONICAL_CONTRACTS.md` §6), i.e. exact rebuildability shown unavailable | `MEASURED` | **NOT justified today** — no interruption protocol has been run against a frozen authorized workload |
| cache | Identical logical work recomputed, dominating the declared budget | Deterministic measurement of repeated work over identical idempotency keys exceeding a preregistered share, with the cache key bound to the idempotency key + config digest | Recompute plus rebuildable projections; must fail the preregistered repeated-work bound | `MEASURED` | **NOT justified today** — repeated-work share is `NOT_OBSERVED` |
| queue | Arrival demand exceeds deterministic service capacity; work lost on interruption | Measured arrival rate exceeding deterministic service rate under the frozen workload, with contention/rework above the preregistered bound (note resource policy already caps unmeasured concurrency at 1) | Serial execution `SERIAL_OR_EXPLICIT_LEASE`; must miss a preregistered deadline with zero coverage loss | `MEASURED` | **NOT justified today** — no rate measurement exists; contention threshold is undeclared (R7) |
| scheduler | Ordering/priority starvation; a declared target never attempted while later targets finish | Measured starvation of a declared target in the frozen workload, or a makespan regression attributable to ordering against the deterministic serial baseline | Deterministic declaration order / single serial loop; must be shown to fail the preregistered ordering bound | `MEASURED` | **NOT justified today** — no starvation or makespan measurement exists |
| retry/backoff | A transient failure class becomes permanent without retry, or retries amplify failure | Measured recurrence of a transient failure class where a retry **as a new attempt** (`CANONICAL_CONTRACTS.md` §1) succeeds, plus measured amplification if retry is unbounded | Fail-closed single attempt plus a new versioned run (the current `retry_of`/`sealed` attempt model) | `MEASURED` | **NOT justified today** — no transient failure class has been measured |
| lease | ≥2 writers duplicate or contend on one logical unit without explicit lease | Measured duplicate execution of one idempotency key by ≥2 executors, or contention/rework above the preregistered bound, under the declared concurrency | Serialize heavy local exec per resource policy (`max_concurrent_without_new_measurement: 1`) | `MEASURED` | **NOT justified today** — declared concurrency is 1 and no duplication has been observed |
| vector persistence | Index/representation rebuild cost dominates the frozen workload | `MEASURED` rebuild-time share above the preregistered bound with `space_id`/`representation_id`/index-build digest fixed — i.e. D16's stated trigger "Measured capacity or latency need" actually firing | Disposable local index artifacts, rebuilt from retained representations (D16, D06); side-by-side rebuild with explicit promotion (D17) | `MEASURED` | **NOT justified today** — D22 rejects a vector service for Gate 0; no rebuild-share measurement exists |
| Drive materialization | Source bytes unavailable locally, producing a coverage gap in the declared workload | `MEASURED` coverage shortfall attributable to unavailable bytes, **together with** a currently effective `ALLOW` policy decision for that materialization (policy is a precondition, not evidence) | Local bounded corpus under discovery authorization plus local read (`CANONICAL_CONTRACTS.md` §5) | `MEASURED` (the shortfall); the underlying absence is a `NOT_OBSERVED` availability state | **NOT justified today** — D22 rejects a Drive materializer for Gate 0; no coverage measurement or materialization authorization exists |
| proxy lifecycle | Repeated proxy/derivative generation cost, orphaned processes, unbounded derivative growth | Measured orphan/leak count > 0 after a preregistered lifecycle protocol, or proxy regeneration share above bound — with cleanup and tombstone/provenance behavior recorded | Ephemeral local derivation with measured lifecycle completion and retained tombstone/provenance (§6; `failure.py` `Tombstone`) | `MEASURED` | **NOT justified today** — no proxy service exists (D22); no lifecycle protocol has been run |

**Reading constraints.** (a) No row authorizes implementation; a row reaching `T8` permits only a later preregistered evaluation with a simple-vs-candidate comparison. (b) No row may be satisfied by architecture argument, provider documentation, a design rationale, or this memo — those are `EDITORIAL_INFERENCE` (Section 4). (c) No row may be satisfied by a synthetic result presented as a production outcome (R8). (d) No row may be satisfied by an unplanned observation such as the recorded unauthorized provider-transport incident (R9). (e) The absence of a measurement carrier (R3, R4) is an observability observation that terminates at `T7`; it is not itself a deficiency of any mechanism.

---

## 4. Evidence-class discipline for Gate 2

### 4.1 The five canonical classes mapped onto reliability/scale evidence

| Class | Canonical meaning and non-grant (`CANONICAL_CONTRACTS.md` §2) | Gate-2 role |
| --- | --- | --- |
| `MEASURED` | "Deterministic measurement/calculation against named bytes/stream with derivation"; does not grant proof of a semantic action or editorial suitability | The **only** class that can establish a reliability/scale deficit or its absence. Note the non-grant: a `MEASURED` throughput number does not by itself grant architecture permission — the preregistered rule (`I6`) must still fire |
| `MATCHED` | Comparison/similarity relation with method, inputs, score, uncertainty; does not grant canonicality, deletion, exclusion, or a cut | May at most relate two runs (e.g. a repeatability comparison). It cannot establish a deficit, and it cannot authorize excluding a repeated unit from work |
| `VISUALLY_OBSERVED` | Content claim grounded in identified frames/video observed by a model or person; does not grant exhaustive coverage, deterministic timing, or correctness beyond stated coverage | Not a reliability measurement. An observed UI stall or an observed orphan process is not a latency or leak measurement, and it grants no deterministic timing |
| `AUDIO_OBSERVED` | ASR/acoustic/human-listening claim with identified audio/channel/coverage; does not grant visual grounding, deterministic transcript truth, or edit timing | Out of scope for Gate-2 reliability claims; it cannot carry a deficit or a schedule/latency assertion |
| `EDITORIAL_INFERENCE` | Preference, recommendation, rubric score, or interpretation linked to inputs; does not grant factual, technical, policy, or export permission | The class of every unscored mechanism preference, including "this will not scale", "we need a queue", and every statement in this memo that is a design rule rather than a measurement |

### 4.2 When a Gate-2 reliability measurement is `MEASURED` versus `EDITORIAL_INFERENCE`

A reliability claim is `MEASURED` only if **all five** conditions hold: `M1` the producer is a deterministic tool (not a model, not a person); `M2` the subject artifacts are named with content digests; `M3` the derivation is stated, including a `calculation_version`; `M4` input coverage is stated (declared population vs attempted) with conservation accounted; `M5` re-execution reproduces the same digest, or the discrepancy is attributed to a named preregistered cause. If any condition fails, the claim is **not** `MEASURED`. If it is a preference, recommendation, interpretation, or rule-of-thumb, it is `EDITORIAL_INFERENCE`. If the underlying fact is simply absent, the correct output is the `NOT_OBSERVED` status — never a class and never a negative measurement.

### 4.3 `NOT_OBSERVED` is an availability/status marker, never an evidence class

Confirmed twice over: `CANONICAL_CONTRACTS.md` §2 states `NOT_OBSERVED` "describes missing availability, not a class"; D08 (`FROZEN_NOW`, no reconsideration trigger) makes `NOT_OBSERVED`, uncertainty, supersession, and review **fields/states**. It appears in the `assertion_status` namespace (`PLANNED`-adjacent value set in §3), alongside `ACTIVE`, `UNCERTAIN`, `SUPERSEDED`. Consequences for Gate 2: an unmeasured latency is `NOT_OBSERVED`, not "no latency deficit"; a missing schema field is `NOT_OBSERVED` availability, not evidence of a missing mechanism; and no `NOT_OBSERVED` row may be counted toward, or against, any Section 3 mechanism.

### 4.4 Rules preventing evidence-strength inflation

- **A1** A design rationale, architecture argument, provider document, or this memo is **not** `MEASURED`. "Do not silently upgrade evidence strength" (charter §2).
- **A2** A synthetic result is **not** a production or archive outcome (R8).
- **A3** A `SUCCEEDED` stage status is not technical evidence for an assertion; a stage does not become evidence by succeeding (`CANONICAL_CONTRACTS.md` §3).
- **A4** A review `ACCEPTED` decision does not promote a class (`CANONICAL_CONTRACTS.md` §2).
- **A5** An unplanned observation is not preregistered evidence; the recorded unauthorized provider-transport probe (R9) cannot support any deficit claim.
- **A6** A run with `INVALID_PROTOCOL` cannot yield `PASS` or a deficit claim (§3); a policy/identity failure invalidates the run (D29).
- **A7** A single sample, anecdote, or screenshot is not `MEASURED`.
- **A8** An unreproduced result is not `MEASURED` until the discrepancy is attributed (step `S6`).
- **A9** Do not relabel an unattributed failure as an attributed one — the `errno=8` rule (R9) generalizes: absence of attribution is `NOT_OBSERVED`, not a classified deficit.
- **A10** A maturity state (`M1`–`M5`) and a benchmark status are status markers, not evidence classes.

---

## 5. Exit criteria

All criteria below are reversible, synthetic, local-only, and carry **no production SLA**. Each is phrased so a verifier can decide it with a command or a named artifact. None is satisfied today.

### 5.1 `M2_SCAFFOLDED`

- [ ] `M2-1` A Gate-2-scoped, **reversible** preregistration artifact exists at a declared path, and a validator exits `0` on it and non-zero on a fixture with a missing threshold or missing digest. This must not require shared-contract mutation: `git hash-object docs/architecture/CANONICAL_CONTRACTS.md` still returns `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- [ ] `M2-2` The Section 1 inputs `I1`–`I10` are each represented by an explicit, digest-named field; a placeholder scan (`TODO`/`TBD`/`XXX`) over the artifact exits non-zero if any remains.
- [ ] `M2-3` A deterministic fault/capacity protocol is documented with injection points, parameters, seed, and `N`, and a local harness re-run twice produces byte-identical output digests.
- [ ] `M2-4` A Gate-2 measurement carrier exists that can express the quantities R3/R4 lack (duration, throughput, conservation, coverage) **without** altering the frozen Gate-0 schemas; `git diff origin/main -- schemas/` is empty.
- [ ] `M2-5` A verifier mode for the preregistration fails closed when the freeze digest (`I10`) or any precondition `P1`–`P8` is unmet, and its exit codes are deterministic.
- [ ] `M2-6` The dependency set contains none of the Section 3 mechanisms; a targeted absence check over the lock/dependency files returns no match.
- [ ] `M2-7` All artifacts are local-only. Egress evidence shows `transmitted_bytes == 0` for every `EGRESS_BLOCKED` event (`runtime_and_failure_ledger.json:33`), and no protected media was read.
- [ ] `M2-8` The Section 1.6 closing-observation table is recorded as machine-readable branch-closure conditions, one per mechanism.

### 5.2 `M3_SYNTHETIC_READY`

- [ ] `M3-1` The frozen protocol has been executed at least `N ≥ 2` times against **synthetic fixtures only**, with identical result digests recorded as artifacts.
- [ ] `M3-2` At least one complete terminal branch has been exercised end-to-end through the disposition emitter, **including `T1 NO_DEFICIT_OBSERVED`**, proving the "no deficit → not justified" path is reachable and not merely declared.
- [ ] `M3-3` A synthetic case violates `planned == succeeded + failed + omitted + quarantined` and is observed to fail closed, proving conservation is enforced rather than asserted.
- [ ] `M3-4` Each Section 2 class has at least one synthetic positive case and at least one false-suggestion discrimination case; the `errno=8` versus attributed-denial distinction is one of them.
- [ ] `M3-5` The decision procedure emits a machine-readable disposition for all nine mechanisms, each with an explicit `adoption: false` field.
- [ ] `M3-6` Every threshold is numeric and non-placeholder; the placeholder scan of `M2-2` still passes.
- [ ] `M3-7` A scope receipt states in the artifact itself that synthetic results are not production outcomes, mirroring `docs/gate0/implementation-receipt.md:37-38`.
- [ ] `M3-8` No production SLA, availability target, or capacity guarantee appears in any Gate-2 artifact; a forbidden-claim scan returns no match.

### 5.3 Recommended current pre-deficit ceiling

- **Claimable today: `M1_CONTRACTED`.** This lane produces design rules, not scaffolding artifacts, so no `M2` criterion can be true yet; the observed maturity in `COORDINATOR_STATE.md` is still the accurate state.
- **Highest reachable before any deficit evidence: `M3_SYNTHETIC_READY`.** `M2` and `M3` are reversible, synthetic, local-only, and require no authorized real workload — they are preparable under D23's "smallest missing mechanism" discipline without presupposing any mechanism, because their object is the *measurement apparatus*, not a mechanism.
- **`M4_OUTCOME_GATED_READY` is not claimable and must not be claimed**, for three independently sufficient reasons: (i) no **frozen exact authorized workload** exists, so no outcome can be gated; (ii) no **frozen upstream dependency set** exists — Gate-1 representation/arm choices remain `REVERSIBLE` (D15) and Gate-0's terminal state is still `NEEDS_WORK`, so the workload's inputs are not stable; (iii) no **executable preregistered outcome protocol** exists, since this lane designs the procedure rather than executing it. Additionally, D23 conditions any Gate-2 mechanism on a predeclared test *first demonstrating that the simpler design is deficient*; with the deficit `NOT_OBSERVED`, no outcome gate has fired and no mechanism is owed.

---

## 6. What remains impossible / unauthorized before evidence

| Structurally undecidable today | Why it is undecidable now | World-state change that would make it decidable |
| --- | --- | --- |
| Whether any reliability or scale deficit exists | No frozen authorized workload and no preregistered protocol; deficit `NOT_OBSERVED` | A frozen `I1` workload, frozen `I2` configuration, frozen `I3` protocol, and one valid executed run |
| Whether the simpler design is deficient (D23's condition) | D23 requires a predeclared test that has not been predeclared for Gate 2 | The `M2`/`M3` apparatus plus an executed preregistered test |
| Which mechanism is the smallest missing one | Depends on a deficit existing and being classified | `T8` reached from a valid, reproducible, classified deficit |
| Whether concurrency above 1 is justified | Resource policy predeclares `max_concurrent_without_new_measurement: 1`; no new measurement exists | A measurement explicitly raising the declared bound |
| Whether "unacceptable contention" is exceeded | The resource policy states the requirement but declares no numeric threshold (R7) | A preregistered numeric contention threshold |
| Whether a measured quantity can even be recorded | The frozen Gate-0 schemas carry no duration/throughput/resource field (R3, R4) | A Gate-2-scoped reversible carrier that leaves the shared contract blob unchanged |
| Whether recovery semantics behave as designed | Only synthetic lifecycle evidence exists; host enforcement is `NOT_OBSERVED` | An authorized host-level execution under a preregistered interruption protocol |
| Whether archive-scale behavior exists | Protected/archive media is outside current authority | Separate explicit authorization for protected media |
| Whether Drive materialization is needed | No source-availability measurement and no materialization authorization (D22) | An authorized coverage measurement plus a currently effective `ALLOW` decision |
| Whether proxy lifecycle leaks occur | No proxy service exists (D22 rejects it for Gate 0) | An authorized proxy path, then a preregistered lifecycle protocol. A mechanism's *absence* must never be reported as its *deficiency* |
| Whether retry/backoff helps | No measured transient failure class | A measured transient class with retry-as-new-attempt outcomes |
| Whether `M4` readiness is achievable | Requires all three `M4` preconditions at once | All three `M4` preconditions simultaneously satisfied |

**Unauthorized regardless of evidence:** shared-contract mutation; adopting or preselecting any Section 3 mechanism; gate promotion; provider/cloud inference; protected media; writes outside this lane's memo path; running the verifier or pytest from this lane.

---

## 7. `NOT_OBSERVED` list

Recorded as availability/status states, **not** as evidence classes and not as negative measurements (D08; `CANONICAL_CONTRACTS.md` §2).

1. Gate-2 reliability deficit — `NOT_OBSERVED` (`COORDINATOR_STATE.md:14`).
2. Gate-2 scale outcome — `NOT_OBSERVED`.
3. A frozen, exact, authorized Gate-2 workload (`I1`) — `NOT_OBSERVED`.
4. A deterministic Gate-2 fault/capacity protocol (`I3`) — `NOT_OBSERVED`.
5. Numeric preregistered Gate-2 thresholds (`I5`) — `NOT_OBSERVED`.
6. A Gate-2 metric definition set (`I4`) for duration/throughput/concurrency — `NOT_OBSERVED`.
7. A Gate-2 measurement carrier able to express those quantities — `NOT_OBSERVED` (schema gap R3/R4).
8. A numeric "unacceptable contention" threshold — `NOT_OBSERVED` (R7 declares the requirement, not a value).
9. Any measured repeated-work, rebuild-share, reload, or regeneration figure — `NOT_OBSERVED`.
10. Any measured duplicate idempotency-key execution — `NOT_OBSERVED`.
11. Any measured transient failure class — `NOT_OBSERVED`.
12. Any measured orphan/leak count — `NOT_OBSERVED`.
13. Any measured coverage shortfall attributable to unavailable source bytes — `NOT_OBSERVED`.
14. Real-archive/media execution; host process-boundary enforcement; model/provider feasibility — `NOT_OBSERVED` (`docs/gate0/implementation-receipt.md:5-10`, `:91-95`).
15. Gate-2 `M2`/`M3` exit-criteria satisfaction — `NOT_OBSERVED`.
16. Any production SLA, availability target, or capacity guarantee for Gate 2 — `NOT_OBSERVED`.
17. Whether any Section 3 mechanism is justified — `NOT_OBSERVED` for all nine; none is adopted.
18. `resource-policy-v2.yaml` in this controller worktree — absent from HEAD; present at `origin/main` (availability observation R1).
19. Frozen upstream dependency set for a Gate-2 outcome gate — `NOT_OBSERVED` (D15 `REVERSIBLE`; Gate-0 terminal state `NEEDS_WORK`).
20. Effective child-model identity for this lane — `NOT_OBSERVED` per the run ledger's recorded limitation; no per-spawn override was exposed.

**Evidence boundary of this memo.** This memo is a design artifact. It contains no Gate-2 measurement, no synthetic run, and no production observation. Its own assertions are `EDITORIAL_INFERENCE` over the cited canonical documents and read-only repository facts, except where it quotes a digest or line-level repository observation that was verified by command in the preflight table and R1–R9. Nothing here adopts, preselects, or recommends a mechanism, promotes a gate, or mutates a shared contract.
