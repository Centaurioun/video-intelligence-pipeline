# G2.1.3 — Requirements and Authority Map (Representative Workload Profile)

**Run ID:** `2026-10-25-g2-1-3-representative-workload-profile`
**Lane:** `gate2-requirements` — read-only requirements/authority mapping. No product writes.
**Scope:** WBS `G2.1.3` and the Gate-2 reliability/measurement contract it must satisfy. `G2.1.4` / `G2.2.x` are cited only where they gate `G2.1.3` or are gated by it.
**Baseline:** this isolated worktree, branch `docs/g2-1-3-representative-workload-profile-20261025`, HEAD `eaa90f3b984bae84f97f0cb229521378b24b7717` (verified by `git rev-parse HEAD`; matches the pinned base).
**Status:** `REQUIREMENTS_MAPPED_NOT_EXECUTED` — every statement below is a reading of committed WBS text, code, schemas and agent-run evidence. No archive, media, model, host measurement, provider call, or Gate action occurred in this lane.
**Write class:** docs-only; exactly one file written (this file). No commits, no pushes, no network, no protected/archive/model access.

## 0. Authority inventory — where G2.1.3's obligations actually live

Finding (checked at this baseline with `git ls-files docs | grep -i gate2`): **there is no standalone `docs/audits/GATE2_*.md` Gate-2 specification in this worktree.** Gate-2 authority is distributed across the WBS, frozen task packets, executable code/schemas, and committed agent-run evidence. A G2.1.3 lane must therefore cite all of the carriers below, not a single spec document.

| Carrier | Path | Role for G2.1.3 | Availability |
|---|---|---|---|
| Four-Gate WBS §5 Gate-2, §2 notation, §7 rules, §8 launch packets | `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` | Binding tracker, subitem text, dependency/authorization codes, acceptance/checkmark rules | PRESENT |
| Gate-2 checkpoint paragraph | same file, line 23 | Dated checkpoint: `BR-1` validity limit; no general queue/cache/ANN mandate | PRESENT |
| Reliability execution report + evidence bundle | `docs/agent-runs/2026-10-25-gate2-reliability-execution/` (`gate2-reliability-execution-report.md`, `evidence/run-v2/`, `evidence/run-v2-confirmation/`, `evidence/BUNDLE_MANIFEST.json`) | Executed synthetic run; frozen workload identity; measured metric contract; explicit `NOT_OBSERVED` declaration | PRESENT |
| First-wave readiness memo (prior G2.1.3/G2.1.4 attempt) | `docs/agent-runs/2026-10-25-four-gate-first-wave/gate2-readiness.md` | `PROFILE_TEMPLATE_READY` template; what was deliberately left `NOT_OBSERVED` | PRESENT |
| Measurement/preregistration/decision contract (code) | `src/gate2/runner.py`, `preregistration.py`, `measure.py`, `decision.py`, `verify.py`, `faults.py`, `recovery.py` | Metric definitions/bounds, freeze digest, BR-1…BR-9, C1…C7, fault classes, NOT_OBSERVED tuple | PRESENT |
| Machine schemas | `schemas/gate2/measurement.json`, `preregistration.json`, `disposition.json`, `verification-evidence.v2.json` | Evidence-class enum, `NOT_OBSERVED` row shape, required identity fields, adoption/promotion constants | PRESENT |
| Frozen H3 task packets | `.orchestration/remaining-work/prompts/H3-F01/core.md`, `H3-F02/core.md`, `H3-F03/core.md` | F01 = measurement/preregistration mechanics; F02 = workload/fault/recovery apparatus; F03 = decision/verifier/disposition; each states prohibited scope | PRESENT |
| Architecture constraints | `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md:178,226-231`; `docs/architecture/ASTRA_DECISION_REGISTER.md:35-36` (D22/D23); `docs/research/astra/01-gates.md:33` | When scale/reliability mechanisms may be added (only after a measured deficit) | PRESENT |
| Canonical status/evidence taxonomy | `docs/architecture/CANONICAL_CONTRACTS.md:75,77,79`; `AGENTS.md:46-49,67-68` | `PARTIAL`/`PASS` semantics; five assertion classes; `NOT_OBSERVED` is a status, not a class | PRESENT |
| Independent Gate-2 final review | cited as `docs/agent-runs/2026-10-24-gate2-final-review/FINAL_REPORT.md` at `docs/agent-runs/2026-10-24-gate2-errata/ERRATA_REPORT.md:12-15` | Original independent review language that drove the errata | **ABSENT** from this worktree (neither `docs/agent-runs/2026-10-24-gate2-final-review/` nor `docs/audits/2026-10-24-gate2-final-review/` exists) — review obligations are recoverable only via `ERRATA_REPORT.md` / `ERRATA_MATRIX.json`, so a G2.1.3 lane must not claim to have read the original review |
| Authorizations directory | `docs/authorizations/2026-09-21-kolaj-1-uzun-local-semantic-pilot.json` | Shows the shape of a bounded source/model/stage authorization envelope; **is not** a G2.2.2 `A` grant | PRESENT |
| Reading-order / precedence rule | `docs/INDEX.md:43` ("Current verified repository evidence and explicit user authorization always supersede a stale handoff summary.") | Evidence-precedence rule | PRESENT |

---

## 1. Verbatim requirement block

### 1.1 Gate-2 outcome and checkpoint constraints

> **Outcome:** measure realistic indexing/search/restart workloads, then introduce *only proven necessary* reliability and scale mechanisms.
> — `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:173`

> **Gate 2:** measured and repeatable synthetic local workload with journal restart recovered; `BR-1` decision is valid **only for the frozen synthetic run** and adds no general queue/cache/ANN mandate. G2.1.4 local-synthetic environment and G2.2.1 checkmarked below; real archive scale remains not observed.
> — `...WBS.md:23`

> **Next product frontier:** … G2 owner-scoped representative real V1 workload after authorization …
> — `...WBS.md:26`

> This WBS refines scheduling only. It does **not** silently amend the frozen `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, ADR-0002, approved Gate-local specifications, or higher-authority project policy. … A Gate-1 real benchmark follows an accepted validity-bearing Gate-0 result and new frozen held-out evidence; real rendering/editing and model download/runtime are never authorized by checkbox readiness alone.
> — `...WBS.md:32`

### 1.2 The three G2.1.3 subitems (verbatim)

> - [ ] **G2.1.3 — Representative workload profile [P]**
>   - [ ] Capture expected archive counts, lengths, codec variety, storage, concurrency and operator usage.
>   - [ ] Specify indexing, query, interruption, resume, repeatability, cache and failure workloads.
>   - [ ] Freeze accepted metrics and workload identity without inventing representative production statistics.
> — `...WBS.md:178-181`

Notation applying to these lines (`...WBS.md:38-45`):

> **P** = parallel eligible *after* any named predecessors, shared-contract freeze, exclusive writer ownership, and resources. (`:38`)
> **READY** means dependencies, design/implementation authorization, owner, environment and resource constraints are all satisfied; not merely that a task has no arrows. (`:43`)
> No task promotes its own evidence class. Allowed assertion classes: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is a state marker only. (`:45`)

### 1.3 Scheduling, dependency and acceptance rules that bind the profile

> `[x]` = implementation or scoped existing artifact verified on main at the checkpoint. **Not** a claim of live, production, real-archive or Gate-acceptance proof. / `[ ]` = deliverable not yet demonstrated as complete. — `...WBS.md:36-37`
> **A** = fresh explicit authorization for the specified model, media, provider, host, Gate or production action. — `...WBS.md:41`
> **C** = conditional work only if measured evidence justifies the mechanism. — `...WBS.md:42`
> 6. **Execution simulation:** first launch G0.1.4/G0.2.2, G1.1.4, G2.1.3/G2.1.4, G3.1.5/G3.2.1; unblock downstream tasks from verified outputs, not optimistic handoffs. — `...WBS.md:54`
> | `VIP-G2-WORKLOAD` | `G2.1.3`, `G2.1.4` | synthetic G2.2.1 | read-only inputs; synthetic work only if scoped | — `...WBS.md:317`
> - **G2:** representative workload proposal separated into known user facts, assumed estimates and `NOT_OBSERVED`; measurement schema and synthetic-case coverage map. — `...WBS.md:336`
> **Checkmark policy:** `[x]` only after verifying the exact outcome on a cited immutable commit with relevant test/report/runtime evidence. No automatic checkmark from PR existence or agent terminal prose. — `...WBS.md:339`
> 5. Use scoped technical deliverables instead of ceremony-only documents. When a task reveals no missing product functionality, mark it **VERIFIED_NO_CHANGE** with evidence; do not manufacture code. — `...WBS.md:328`
> 7. Historical/synthetic claims remain scoped: `M3_SYNTHETIC_READY` is not live scale proof or automatic Gate promotion. — `...WBS.md:330`

Downstream items that consume G2.1.3 (`...WBS.md:186-194`):

> - [x] **G2.2.1 — Synthetic baseline [D: G2.1]** — bounded synthetic scale-v2 workload executed twice on the development host; evidence in merged PR #161, not representative archive-scale proof.
> - [ ] **G2.2.2 — Bounded real V1 workload [D: G2.1 + accepted exact source/runtime/host; A]**
>   - [ ] Run authorized source inventory/index/query without mutating source bytes.
>   - [ ] Measure cold/warm resource use and interrupted recovery; preserve complete attempts and failures.
> - [ ] **G2.2.3 — Selected-model workload [D: G1.4 + G2.2.2; A]**

Mechanism conditionality (`...WBS.md:199-203`): cache/batching, durable checkpoints/recovery/queueing and ANN/vector service are each admissible **only if** a measured bottleneck, measured interruption/throughput need, or genuinely insufficient exact local search warrants it; workloads are re-run after each change with correctness and source/representation identities preserved.

### 1.4 Gate-2 reliability/measurement contract (executable carriers)

G2.1.3 metrics and workload identity must be expressible in — and must not contradict — the existing contract below.

**Decision vocabulary** (`src/gate2/decision.py`):

- `DeficitClass` `C1` capacity, `C2` latency, `C3` durability, `C4` concurrency, `C5` recovery-time, `C6` failure-amplification, `C7` observability — `decision.py:24-31`.
- `Disposition` `BR-1` NO_DEFICIT_OBSERVED, `BR-2` RUN_INVALID_POLICY_OR_IDENTITY, `BR-3` PROTOCOL_INVALID, `BR-4` DEFICIT_NOT_REPRODUCED, `BR-5` CLASSIFICATION_AMBIGUOUS, `BR-6` NO_MECHANISM_MAPPED, `BR-7` INSUFFICIENT_OBSERVABILITY, `BR-8` MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION, `BR-9` PRECONDITION_UNMET — `decision.py:34-43`.
- `MECHANISM_BY_CLASS` (`decision.py:51-59`) maps classes to candidate mechanisms; `REQUIRED_MEASURED_PATTERN` (`decision.py:61-71`) states, per mechanism, what must actually be observed (e.g. persistence = a SUCCEEDED attempt's declared output absent after a preregistered interruption and not exactly rebuildable, with conservation broken).
- Every `DecisionResult` is forced to `production_eligible=False`, `gate_promotion=False`, `mechanism_adopted=False` — `decision.py:92-94`; `schemas/gate2/disposition.json` pins those three fields to `false` and `scope` to `synthetic/generated`.
- Known limitation relevant to how profile language may be worded: `MECHANISM_BY_CLASS` maps `C1` and `C7` to **no** mechanism, so a capacity/observability deficit cannot be converted into an adopted mechanism (`docs/agent-runs/2026-10-25-gate2-reliability-execution/gate2-reliability-execution-report.md:187`; D3 open spec question at `:294-295`).

**Failure taxonomy** (`src/gate2/faults.py`): classes `A` before-stage-start … `M` referential-divergence — `faults.py:16-29`; capability split `UNREACHABLE = {D_RETRY_FAILED_JOB, G_PROJECTION_REBUILD}` (`:37`), `NOT_YET_HARNESSED = {B_DURING_ATTEMPT, C_PARTIAL_ARTIFACT}` (`:38`), remainder `HARNESSED` (`:39`). An unavailable injector can never score `PASS` (`H3-F02/core.md:22,108`).

**Frozen synthetic workload identity** (`src/gate2/runner.py`): `CONFIGURATION_ID`, `RECEIPT_IDENTITY` (`:60-61`); `FROZEN_SEED = 20261025`, `FROZEN_DIMENSIONS` jobs 6 / stages 4 / artifact_bytes 65536 / cost_units 400 / fault_position 2 / concurrency 1 / repetitions 3 (`:70-78`); `TOTAL_ARTIFACT_BYTES = 1572864` (`:79-83`); `INTERRUPTION_MODE = "after_side_effect_before_completion"` (`:84`).

**Nine declared metrics with units and preregistered max bounds** (`runner.py:86-170`; executed values in `gate2-reliability-execution-report.md:97-107`):

| metric_id | unit | max bound |
|---|---|---|
| `fixture_generation_wall_time` | ms | 30000 |
| `stage_execution_wall_time` | ms | 30000 |
| `restart_recovery_wall_time` | ms | 30000 |
| `peak_rss_bytes` | bytes | 200000000 |
| `disk_space_growth_bytes` | bytes | 8000000 |
| `artifact_integrity_mismatches` | artifacts | 0 |
| `restart_duplicate_writes` | writes | 0 |
| `restart_idempotent_replays` | applications | jobs×stages (=24) |
| `repeatability_digest_mismatches` | digests | 0 |

**Declared `NOT_OBSERVED` scope in the contract itself** (`runner.py:179-186`): "archive reliability", "archive scale", "protected media", "provider/model behavior", "production performance", "storage hardware flush beyond fsync". `SAFETY` flags are all `False` (`runner.py:173-177`). The `_source_binding` records head/tree/merge-base/worktree-clean/expected-head/source digest and refuses a stale base (`runner.py:216-238`).

**Preregistration contract** (`schemas/gate2/preregistration.json`, `gate2.preregistration.v1`): requires `workload_identity`, `configuration_identity`, `run_attempt_identity`, `policy_authority`, `baseline`, `contract_fingerprints`, `freeze_digest` (plus seed, repetitions, events, metrics with name/unit/aggregation, rules with rule_id/threshold, resource class, storage/index); identifiers reject `null/none/todo/tbd/xxx/placeholder/changeme/unknown/example` and all-zero digests. Consumed fingerprints include `gate2_protocol_candidate` and `gate2_measure_candidate` (see `H3-F01/core.md:34-45`); a changed consumed fingerprint invalidates the packet until reconciled (`:47`).

**Measurement contract** (`schemas/gate2/measurement.json`, `gate2.measurement.v1`): requires `schema_version`, `measured`, `not_observed`, `measurement_set_digest`; each measured row requires `metric_id`, `unit`, `value`, `evidence_class`, `derivation`; `evidence_class` enum is the five classes; each `NOT_OBSERVED` row carries `status="NOT_OBSERVED"` and `derivation="not measured"`.

**Verification-evidence v2** (`schemas/gate2/verification-evidence.v2.json`): `reason_provenance.state` ∈ {`MEASURED`,`UNAVAILABLE`,`INFERRED`} with reason codes {`OBSERVED`,`SOURCE_UNAVAILABLE`,`CONTEXT_INFERENCE`}; `status` ∈ {`MEASURED`,`NOT_OBSERVED`}; if `MEASURED` then `evidence_class` must be `MEASURED`.

### 1.5 Architecture/admission constraints

> Gate 2 starts only with a measured capacity/recovery deficit.
> — `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md:178`

> Gate 2 may add durable queue/event projection only after a predeclared workload/fault test shows the simple run cannot meet capacity, restart, change-detection, or recovery targets. Add vector persistence, leases, backoff, Drive materialization, proxy lifecycle, or cache controls only to solve an observed deficit.
> — `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md:226-231`

> D22 … `REJECTED_FOR_NOW` … gate: `Gate-2 measured workload/fault evidence`; authority: `One bounded run and artifacts`.
> D23 … `DEFERRED_TO_GATE` … progression: `Predeclared capacity/fault test fails a simpler run` → `Evaluate the smallest missing mechanism`.
> — `docs/architecture/ASTRA_DECISION_REGISTER.md:35-36` (table cells; ellipses stand for omitted columns)

> G-03: Gate 2 reliability separate from Gate 3 editing/QC; scale and precise editing independent evidence requirements; neither automatically unlocks the other or the complete product.
> — `docs/research/astra/01-gates.md:33`

> Generated/synthetic evidence may establish apparatus behavior but never a real archive reliability/scale outcome. The harness is not a daemon, queue, scheduler service, source of truth, or replacement for product recovery/provenance. — `H3-F02/core.md:99-101`

---

## 2. Acceptance-language analysis

### 2.1 "Freeze accepted metrics and workload identity without inventing representative production statistics"

Operationally this decomposes into five separate obligations:

1. **Identity before observation.** Workload/config/fixture/fault-schedule digests, dependency/candidate heads and metric bounds must exist in a preregistration *before* the run; the verifier rejects changed freeze digest, dependency head, workload/config/fault identity, metric unit/bound/repetition, evidence class or decision digest (`H3-F03/core.md:110`; `H3-F01/core.md:102`). Environment observations (timing, RSS, disk) are *not* reproducible identity and must be labelled as observations (`docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/host-and-real-v1-prerequisites.md:96` rule (a)).
2. **"Freeze" = a deterministic, digest-bound artifact**, not prose: the freeze digest covers workload identity, configuration identity, dependency generations, metric definitions, numeric bounds, classification rules, run/attempt identity, policy authority and resource-policy identity (`H3-F01/core.md:19-26`).
3. **"Accepted metrics" = named metrics with unit, derivation, aggregation, repetition count, bound and evidence class.** No acceptance is implied by merely naming a metric; and "a decision/disposition label cannot stand in for measurement and a single sample cannot silently claim distribution evidence" (`H3-F01/core.md:101`).
4. **"Workload identity"** must cover at least: `run_id`, `attempt_id`, scope (`SYNTHETIC|AUTHORIZED_LOCAL_REAL`), `source_set_digest`, `model_space_id`, `workload_config_digest`, host identity + evidence state, start/end, interruption event, recovery identity, failure class, rebuildable flag, evidence class (`docs/agent-runs/2026-10-25-four-gate-first-wave/gate2-readiness.md:29`). That structure is explicitly "**a planning schema, not an adopted production data format**; existing Gate-2 contract must be checked before code writes" (`gate2-readiness.md:29`).
5. **"Without inventing representative production statistics"** means: no number may be presented as a production/archive statistic unless it was measured on authenticated material or supplied as an owner fact. Unknown fields are emitted as `NOT_OBSERVED` with a reason, never zero or a guess (`gate2-readiness.md:20` "measure rather than guess"; `host-and-real-v1-prerequisites.md:96` rule (c); `H3-F02/core.md:21-22`).

### 2.2 Which evidence classes may be used

- Exactly five assertion classes are permitted: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE` (`AGENTS.md:46-49`; `...WBS.md:45`; `schemas/gate2/measurement.json`).
- `NOT_OBSERVED` is **not** an evidence class; it is an availability/status marker (`AGENTS.md:48-49`; `schemas/gate2/measurement.json` requires `status=NOT_OBSERVED` + `derivation="not measured"`).
- No task promotes its own evidence class (`...WBS.md:45`); a synthetic/executed run cannot upgrade an archive claim (`gate2-reliability-execution-report.md:12-18`).
- Assumed estimates may be recorded only as explicitly-labelled assumptions/estimates (see §2.4); they are at most `EDITORIAL_INFERENCE` and never `MEASURED`.
- A provider/stage success is not assertion truth, and benchmark `PASS` exists only after validity and a named metric rule (`docs/architecture/CANONICAL_CONTRACTS.md:75,79`).

### 2.3 What must be labelled `NOT_OBSERVED` for G2.1.3

From the prior G2.1.3 template (`gate2-readiness.md:19-27`), the executed-run bundle (`gate2-reliability-execution-report.md:137-141`), the contract tuple (`runner.py:179-186`) and the real-V1 checklist (`host-and-real-v1-prerequisites.md:75-77`):

- archive source count / source minutes / bytes; codec/container/stream mix and VFR prevalence;
- real-host MPS capacity and any authentic model runtime behaviour;
- cold vs warm ingest/query latency, index disk growth and peak RSS on real material;
- real interruption/restart/recovery outcome; throughput and queue saturation;
- storage-hardware durability beyond process-level `fsync`;
- final Gate-1 selected representation/vector geometry (pending G1.4);
- operator concurrency / operator usage.

And, unless separately re-observed, the historical persistent-index Attempt-4 320k numbers are "historical context/oracle constraints only, never fresh current-pipeline outcome evidence" (`H3-F03/core.md:24`).

### 2.4 Known user facts vs assumed estimates vs `NOT_OBSERVED`

`...WBS.md:336` requires the profile proposal to be *separated into* known user facts, assumed estimates and `NOT_OBSERVED`. Consequences for acceptance wording:

- The three buckets must be visibly distinct columns/sections; a mixed table is not acceptable evidence.
- A number in the "assumed estimate" bucket cannot be cited later as an archive measurement, and must not be described as "representative".
- The profile may be accepted as a *profile artifact* while the representative-statistics claim stays unaccepted; that is precisely the `PARTIAL` semantics of `stage_status` — "A terminal attempt records execution only. `PARTIAL` retains coverage gaps." (`docs/architecture/CANONICAL_CONTRACTS.md:75`).
- The profile also owes a **measurement schema** and a **synthetic-case coverage map** (`...WBS.md:336`) — i.e. it must state which synthetic cases cover which workload/fault classes, and which fault classes remain `NOT_YET_HARNESSED`/`UNREACHABLE` (`faults.py:37-39`).

### 2.5 Code-level caveats that constrain acceptance wording

Disclosed limitations from the Gate-2 errata/final review chain:

- **R-3:** only the declared `max` bound is enforced; the `min` is decorative, and negative measured values can verify as within-bound (`docs/agent-runs/2026-10-24-gate2-errata/ERRATA_MATRIX.json` finding R-3, citing `src/gate2/verify.py:317-319,381-382`; `src/gate2/decision.py:261`). A G2.1.3 metric contract must not rely on `min` enforcement to make an acceptance claim.
- **R-2:** verification proves internal consistency plus git-object provenance, not observation authenticity; a self-consistent in-bound rewrite still verifies (`ERRATA_MATRIX.json` finding R-2). Observation values need external anchoring before being described as trustworthy observations.
- **R-5:** recovery-digest rebuild is HEAD-coupled (`ERRATA_MATRIX.json` finding R-5; also `GATE2_CONVERGENCE_REPORT.md` §11).
- **R-6:** a 101-repetition within-bound run was reclassified `BR-1`→`BR-3`, i.e. repetition/protocol bounds can invalidate an apparently clean negative (`ERRATA_MATRIX.json` finding R-6).
- p95 must state a quantile convention; cold vs warm must be labelled separately, never averaged; `fsync` ≠ full hardware flush; macOS `ru_maxrss` is **bytes**; `psutil` is absent so per-child RSS sampling is unavailable (`host-and-real-v1-prerequisites.md:57-66`).
- Distribution claims require ≥2 identical-spec repetitions (`host-and-real-v1-prerequisites.md:96`); one sample cannot silently claim a distribution (`H3-F01/core.md:101`).

---

## 3. Dependency / authorization map

Authorization codes are `...WBS.md:38-43` (`P`/`S`/`D`/`A`/`C`; `READY`). "Synthetic-closable" means closable with committed synthetic evidence plus owner facts, with **no** protected/archive/model access.

| G2.1.3 obligation | What closes it | Synthetic-closable? | Needs authentic data / `A`? | Codes |
|---|---|---|---|---|
| **Subitem 1** — capture expected archive counts, lengths, codec variety, storage, concurrency, operator usage (`:179`) | Owner-provided facts for the three-way split; `NOT_OBSERVED` for everything else | **Partly**: can be closed as an explicitly-labelled *profile* (facts/estimates/`NOT_OBSERVED`), and the schema/coverage map can be closed synthetically | **Yes** for any real count/minute/codec/storage/operator-concurrency value: requires owner-designated inventory; protected/excerpt access needs separate exact authorization (`H3-F02/core.md:129`; `gate3-readiness.md:29`) | `[P]`; not itself `A`-flagged, but real values depend on an `A`-scoped inventory → upstream of `G2.2.2 [A]` (`:190`) |
| **Subitem 2** — specify indexing, query, interruption, resume, repeatability, cache and failure workloads (`:180`) | Written workload catalogue mapped to executable metric ids, fault classes and coverage map | **Yes** — specification + mapping to the existing apparatus | No; cache *deficit* workloads must remain unmapped/`NOT_OBSERVED` because `C1`/`C7` map to no mechanism (`decision.py:51-59`; report `:187`) | `C` for cache/queue/ANN mechanisms (`:199-203`) |
| **Subitem 3** — freeze accepted metrics and workload identity without inventing production statistics (`:181`) | Preregistration-style freeze artifact (identity digests, metric ids/units/bounds/repetitions/evidence classes) + `NOT_OBSERVED` declarations | **Yes for the freeze artifact**; "accepted" is a controller/Owner acceptance act, not a self-claim | No for the artifact; production-statistic claims remain unaccepted | `[P]`; acceptance not implied by checkbox (`:36`, `:339`) |
| **G2.1.4** measurement environment (`:182`) | Already satisfied for the synthetic host (`:183-184`; `gate2-reliability-execution-report.md:74-83,237-240`) | Yes (already done) | Real-host MPS observation remains `NOT_OBSERVED` | `[P]` |
| **G2.2.2** bounded real V1 workload (`:190-192`) | Authorized inventory + frozen provenance + accepted host window + run | **No** | **Yes — explicit `A`** plus `D: G2.1 + accepted exact source/runtime/host` | `[D + A]` |
| **G2.2.3** selected-model workload (`:193-194`) | Requires G1.4 model decision + G2.2.2 | No | `A` | `[D + A]` |
| **G2.3.x** attribution/fixes (`:197-203`) | Requires measured G2.2 deficits | No | No mechanism until a measured deficit exists | `D` then `C` |
| **G2.4.1-2.4.4** reliability acceptance evidence (`:206-209`) | Requires the above | No | Partly (authentic workload required for a representative claim) | `D` |
| **G2.4.5** Gate-2 acceptance (`:210`) | Separate Gate decision | No | **Yes** ("separately from synthetic maturity") | `[D + A]` |

**Closable / not-closable verdict**

- Closable with synthetic evidence + already-authorized inputs: subitem 2 in full; subitem 3 as a freeze artifact awaiting acceptance; the measurement schema and synthetic-case coverage map (`:336`); G2.1.4 (already closed for the synthetic host).
- Not closable synthetically: subitem 1's real archive counts/lengths/codecs/storage/operator concurrency; any representative-production claim; G2.2.2/G2.2.3/G2.3/G2.4.
- Therefore G2.1.3 as a whole is at most **`PARTIAL`** at this baseline, matching the executed-run recommendation: "Recommend `PARTIAL`, not `[x]`" (`gate2-reliability-execution-report.md:231-236`).

---

## 4. Prohibitions (verbatim + line refs)

### 4.1 Architecture / mechanism preselection

> To add vector persistence, leases, backoff, Drive materialization, proxy lifecycle, or cache controls only to solve an observed deficit. — `ASTRA_ARCHITECTURE_DECISION_PACKAGE.md:229-231`
> mechanism adoption or preselection of ANN/vector database, cache service, durable queue, daemon, distributed scheduler, or proxy infrastructure. — `.orchestration/remaining-work/prompts/H3-F01/core.md:130`; identical bullet at `H3-F02/core.md:134` and `H3-F03/core.md:137`
> The harness is not a daemon, queue, scheduler service, source of truth, or replacement for product recovery/provenance. — `H3-F02/core.md:101`
> No ANN/vector database, cache service, queue, daemon, distributed scheduler, proxy service, or other reliability mechanism is selected by this task. — `H3-F03/core.md:101`
> `BR-1` decision … adds no general queue/cache/ANN mandate. — `...WBS.md:23`

### 4.2 Data access / source integrity

> real rendering/editing and model download/runtime are never authorized by checkbox readiness alone. — `...WBS.md:32`
> protected/archive-media traversal, decode, indexing, retrieval, editing, or QC without separate exact authorization. — `H3-F02/core.md:129`
> source mutation, rewrite, canonicalization, deletion, or destructive cleanup. — `H3-F02/core.md:137`
> Never commit API keys, credentials, model weights, large media, caches, or vector stores. — `AGENTS.md:56-57`
> Preserve source media and never automatically delete, rewrite, canonicalize, demote, exclude, or scheduler-skip media because of a duplicate/match result. — `AGENTS.md:54-55`
> Codec/container/stream mix, VFR prevalence: `NOT_OBSERVED`; measure rather than guess. — `gate2-readiness.md:20`

### 4.3 Model / provider

> provider/cloud inference, provider transport, or unrelated network egress. — `H3-F02/core.md:130`
> model/checkpoint/weights download or silent model/runtime substitution. — `H3-F02/core.md:131`
> Preserve provider neutrality. Local, DeepSeek, Gemini, and TwelveLabs are capability/benchmark roles to be evaluated at their named gates, not settled production dependencies. — `AGENTS.md:43-44`
> `MODEL_MPS` … `model_download_for_calibration_authorized: false` — cited at `host-and-real-v1-prerequisites.md:48` (from `docs/portfolio/portfolio-v1/resource-policy-v5.yaml:84-89`)

### 4.4 Gate promotion / evidence inflation

> real Gate-2 workload outcome, M4 readiness, Gate promotion, or archive-scale readiness claims. — `H3-F02/core.md:133`
> F03 creates bounded synthetic/generated evidence only and cannot claim real Gate-2 outcome, M4 readiness, production readiness, or Gate promotion. — `H3-F03/core.md:103`
> Archive, model, provider, and production behaviour remain **NOT_OBSERVED**. — `gate2-reliability-execution-report.md:18`
> BR-1 here must not be promoted to a Gate-2 acceptance or production claim. — `gate2-reliability-execution-report.md:226-227`
> `production_eligible`, `gate_promotion`, `mechanism_adopted` — all `const false`. — `schemas/gate2/disposition.json`
> When evidence is absent, write `NOT_OBSERVED` rather than guessing. Current public documentation is not runtime validation. — `AGENTS.md:67-68`

### 4.5 Schema / contract mutation

> This WBS refines scheduling only. It does **not** silently amend the frozen … contracts. — `...WBS.md:32`
> **This is a planning schema, not an adopted production data format**; existing Gate-2 contract must be checked before code writes. — `gate2-readiness.md:29`
> If a consumed-contract fingerprint differs from this Frozen Core, stop as `DIRTY_BY_CONTRACT_DELTA`. — `H3-F01/core.md:120` / `H3-F02/core.md:124` / `H3-F03/core.md:127`
The F01 deliverable list requires rejecting nulls, placeholders, unknown keys, stale fingerprints, requested outcome, and mechanism/adoption preselection (`H3-F01/core.md:19-26`).

### 4.6 Owner-frozen backup

> **Owner-frozen pre-integration main backup (DO NOT TOUCH):** `backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe@17edacbe64983ae284f09a8386377200bf538ec3`. Do not commit/merge/rebase/reset/rename/delete/move it without a new express Owner decision. — `...WBS.md:15`; restated `gate2-reliability-execution-report.md:10`

### 4.7 Git / process (also binding this lane)

> destructive Git: hard reset, git clean, force push, reflog/prune/destructive worktree cleanup. — `H3-F02/core.md:138`
> canonical-main integration or merge. — `H3-F02/core.md:128`
> Before a push, run the workspace verifier and secret audit; never use force-push to make the repository fit a plan. — `AGENTS.md:94-95`
> Do not fabricate `AUTHORIZED_CURRENT`, `PASS`, a grant, or an Owner Witness; report the control as DISABLED. — `AGENTS.md:192` (ADR-0003; media/PTS/evidence/secrets/provider/protected-archive/production/merge protections remain in force)

---

## 5. Documentation conventions

**Placement.** New Gate-2 planning/analysis artifacts belong in `docs/agent-runs/<YYYY-MM-DD>-<slug>/` with `lanes/<topic>.md` memos, not in `docs/audits/` or `docs/architecture/` unless an actual contract/specification is being adopted or amended. Precedents: `docs/agent-runs/2026-10-25-four-gate-first-wave/` (flat Gate memos + specs), `docs/agent-runs/2026-10-25-gate2-reliability-execution/` (`gate2-reliability-execution-report.md` + `lanes/*.md` + `evidence/`). Older run dirs use `run-YYYYMMDD-<slug>`; current convention is date-first (`docs/INDEX.md:187-188` documents the `ledger.md` + lane-memo durable-detail convention). A *specification* that would change an adopted data format must not be placed here as if it were adopted (`gate2-readiness.md:29`), and amending frozen contracts requires an explicit decision (`...WBS.md:32`).

**Front matter.** House style is H1 title followed by bold labelled lines, typically some of: `**Run ID:**`, `**Instance:**`, `**Goal:**`, `**Role:**`, `**Executor route:**`, `**Write class:**`, `**Scope:**`, `**Baseline:**` (exact base SHA + branch), `**Status:**`. Examples: `gate3-pilot-input-spec.md:1-5` (`**Status:** `SPECIFIED_NOT_OBSERVED`` with "every claim below is a reading of committed code/WBS text; no authentic source, preview, or export exists"); `gate2-readiness.md:1-5` (`**Status:** `PROFILE_TEMPLATE_READY`, true archive workload and host measurements `NOT_OBSERVED``); `2026-10-25-gate1-v2-representation-execution/README.md` (§1 identity table `Binding | Value | Class` with `MEASURED` per row).

**Body conventions.** Evidence claims carry `file:line` or blob SHA; tables label rows `MEASURED`/`NOT_OBSERVED`; a "not a promotion" disclaimer appears near the top of Gate-2 reports (`ERRATA_REPORT.md:14-15`; `GATE2_CONVERGENCE_REPORT.md` header); lanes end with a `## HANDOFF` block listing exactly what was/was not written (`host-and-real-v1-prerequisites.md:98-104`).

**Authorization artifacts.** A fresh `A` grant is recorded as its own file under `docs/authorizations/` (shape example: `docs/authorizations/2026-09-21-kolaj-1-uzun-local-semantic-pilot.json` — source path + `source_sha256`, model root/revision/weights digest, runtime root, index/output roots, `allowed_stages`). A G2.1.3/G2.2.2 lane may *describe* the needed envelope but must not manufacture such a file.

**Precedence.** `docs/INDEX.md:43` — verified repository evidence and explicit user authorization supersede stale handoff text; `docs/INDEX.md:201` — no reading order/handoff authorizes real-archive execution, model downloads, provider calls, egress, later-Gate execution, destructive cleanup, or production promotion.

---

## 6. Checkbox recommendation language

The repo's actual idioms:

- Evidence-bearing checkmark: `- [x] **G2.2.1 — …** — bounded synthetic scale-v2 workload executed twice …; evidence in merged PR #161, not representative archive-scale proof.` plus sub-bullets ending `Evidence: …` (`...WBS.md:187-189`).
- Partial/deliberately-unchecked idiom: `- [ ] **G2.1.3 — Representative workload profile [P]**` with sub-bullets left `[ ]` (`...WBS.md:178-181`), and prose recommendations such as "partially satisfied … Recommend `PARTIAL`, not `[x]`" (`gate2-reliability-execution-report.md:231-236`).
- The repo does **not** use `[~]` or `[x]`-with-caveat. `[x]` is reserved for "implementation or scoped existing artifact verified on main" and "not a claim of live, production, real-archive or Gate-acceptance proof" (`...WBS.md:36`); `[ ]` covers proposed/pending/blocked/partially implemented (`:37`).
- Recommendation strings this lane can support verbatim:
  - `- [ ] **G2.1.3 — Representative workload profile [P]**` with an added evidence line: `PARTIAL (synthetic profile only): frozen workload identity, metric contract and synthetic-case coverage map recorded at <commit>; real archive counts/lengths/codecs/storage/operator concurrency remain NOT_OBSERVED and require owner-provided inventory.`
  - `- [x]` for `G2.1.4` only if the cited commit/receipt actually shows the host/OS/storage/primitive/lease evidence (`gate2-reliability-execution-report.md:237-240`).
  - `- [x]` for `G2.2.1` only after the integration controller verifies the exact commit (`...WBS.md:339`; report `:241-246`).
- Never: mark `G2.1.3` `[x]`, add `PARTIAL` to the checkbox glyph, or claim the profile is "representative" while the archive facts are `NOT_OBSERVED`.

---

## 7. G2.2.2 blocker/authorization checklist (as far as the WBS/spec states it)

`G2.2.2` is `[D: G2.1 + accepted exact source/runtime/host; A]` (`...WBS.md:190`), where `A` = "fresh explicit authorization for the specified model, media, provider, host, Gate or production action" (`...WBS.md:41`) and `READY` additionally requires owner + environment + resources (`...WBS.md:43`).

Required before any G2.2.2 execution:

1. **Authorized source inventory** — owner-designated, already-local, **non-protected** excerpts with explicit stream + digest + separate candidate/attempt output dirs; source immutable (`docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-readiness.md:29`; `...WBS.md:191` "without mutating source bytes"). Inventory content is `NOT_OBSERVED`; do not invent counts/minutes/bytes/codec mix (`gate2-readiness.md:19-20`; `host-and-real-v1-prerequisites.md:72`).
2. **Immutable source identity / no-follow / digest binding** — `SourceSnapshotStore` + `_open_regular_nofollow` (`src/vip_fvs/source_snapshot.py:206,234,279`); no-follow/digest proof policy per `...WBS.md:36` and `gate3-readiness.md:29-31`.
3. **Accepted exact host + storage target** — the recorded synthetic host plus an isolated run directory; re-record `statvfs` at run start; never write into source directories (`host-and-real-v1-prerequisites.md:74`).
4. **Frozen V1 model/representation provenance** — `google/siglip-base-patch16-224` revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, processor digest `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`, preprocessing digest `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`, 768-D float32/L2, SemanticSpace `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a` (`h3`-checked at `host-and-real-v1-prerequisites.md:75`; local 778 MB bundle not re-hashed ⇒ digest match `NOT_OBSERVED`, `gate2-reliability-execution-report.md:259-264`).
5. **Explicit fresh `A` approval** for the exact media/model/host/read-write envelope; protected/archive work needs separate approval; not granted by any checkbox (`host-and-real-v1-prerequisites.md:76`; `...WBS.md:32,41`).
6. **Accepted runtime/host declaration and a bounded execution window under resource-policy v5 leases** (`gate2-reliability-execution-report.md:265-266`; v5 `HEAVY_CPU` `ADAPTIVE_MEASURED_LEASE` initial 2, calibrate 3, fallback 1 — `host-and-real-v1-prerequisites.md:46,52-53`).
7. **Metric/identity contract extended to real scope** — the existing measurement/preregistration contract accepts `scope=SYNTHETIC|AUTHORIZED_LOCAL_REAL` as a *proposal* only (`gate2-readiness.md:29`); any adoption into an actual data format is a contract change requiring its own decision (`...WBS.md:32`).
8. **Written down, not implied** — cold/warm labels, quantile convention, resource-class/concurrency declaration, complete attempts/failures preserved (`...WBS.md:192`), and the full `NOT_OBSERVED` list retained until measured.

**Before that checklist completes, everything listed in §2.3 stays `NOT_OBSERVED`; file G2.2.2 work is not READY.**

**Citation-drift note (verified in this baseline).** `host-and-real-v1-prerequisites.md:69` cites `WBS:165` for the G2.2.2 gating text, but at this baseline line 165 is G1.4.2 content; the G2.2.2 requirement is at `...WBS.md:190`. The same memo cites `WBS:22` for the `A` definition and `WBS:34` for the no-follow/digest policy, which at this baseline are `...WBS.md:41` and `...WBS.md:36`. Those memo lines are stale cross-references, not different requirements. Also, `docs/agent-runs/2026-10-24-gate2-final-review/FINAL_REPORT.md` (cited at `ERRATA_REPORT.md:12-15`) is absent from this worktree; its obligations are visible only through `ERRATA_REPORT.md`/`ERRATA_MATRIX.json`, so a G2.1.3 lane must not claim to have read the original final review.

---

## HANDOFF

- File: `docs/agent-runs/2026-10-25-g2-1-3-representative-workload-profile/lanes/gate2-requirements-map.md` (this lane's only write).
- No commits, no pushes, no network, no archive/media/model access; base/HEAD `eaa90f3b984bae84f97f0cb229521378b24b7717`.
- Headline: G2.1.3's synthetic-closable content is the workload catalogue (subitem 2 + coverage map) and a freeze artifact (subitem 3) — both already partly satisfied by the frozen `gate2-synthetic-scale-v2` contract; its real-archive facts (subitem 1) remain `NOT_OBSERVED` and gated by a fresh `A` that also gates G2.2.2.
- `NOT_AUTHORIZED` remains: any protected/archive/model/provider/production action, any mechanism adoption, any Gate-2 promotion, anything touching the Owner-frozen backup.
