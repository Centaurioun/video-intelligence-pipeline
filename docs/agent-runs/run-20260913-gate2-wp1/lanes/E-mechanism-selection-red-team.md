# Lane E — Gate-2 Mechanism-Selection Red Team

**Run:** `run-20260913-gate2-wp1` · **Lane:** `E-mechanism-selection-red-team`
**Role:** adversarial red team (read-only in scope; no design authored, no mechanism adopted)
**Gate:** 2 — Reliability / Scale ONLY. **Maturity:** `M1_CONTRACTED`. **Deficit:** `NOT_OBSERVED`.

**Frozen envelope as supplied, re-verified at read time:**

| Binding | Supplied | Observed | Verdict |
| --- | --- | --- | --- |
| `CANONICAL_AUTHORITY_SHA` (`origin/main`) | `b7ded2ee…f5f4` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | MATCH |
| `CONTROLLER_BASE_SHA` (`controller/gate2/portfolio-v1`) | `89ae0cf5…f460` | `89ae0cf5c1feaaecc7b59434860d7f6f6e11f460` | MATCH |
| `GATE_EXECUTION_BASE_SHA` | `2d9981c1…56a3` | `2d9981c1de62b77df6b095aadbc72439a86356a3` | MATCH |
| `SHARED_CONTRACT_BLOB` (`docs/architecture/CANONICAL_CONTRACTS.md`) | `c0b665d7…d17b` | identical on **both** refs | MATCH (immutability intact) |
| Maturity / deficit | `M1_CONTRACTED` / `NOT_OBSERVED` | matches `[CS]` | MATCH |

## Lane preflight tuple

Every field verified with a read-only command before writing; no mutating git command, no commit.

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
branch=controller/gate2/portfolio-v1
base_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
head_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate2-wp1/lanes/E-mechanism-selection-red-team.md
```

| Field | Read-only command | Observed |
| --- | --- | --- |
| `repository_root`, `worktree_path` | `git rev-parse --show-toplevel`; `pwd` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` (both) |
| `branch` | `git rev-parse --abbrev-ref HEAD` | `controller/gate2/portfolio-v1` |
| `head_sha` | `git rev-parse HEAD` | `89ae0cf5c1feaaecc7b59434860d7f6f6e11f460` |
| `base_sha` | `git rev-parse controller/gate2/portfolio-v1` | `89ae0cf5c1feaaecc7b59434860d7f6f6e11f460` |
| equality | `test "$(git rev-parse HEAD)" = "$(git rev-parse controller/gate2/portfolio-v1)"` | `TRUE` — `head_sha == base_sha` |
| `write_mode`, `allowed_write_paths` | lane instruction; existence check | `REVIEW_ONLY`; this memo path exists and is the sole write |

`head_sha == base_sha` and the branch is the expected controller branch → lane **not blocked**;
no mismatch was repaired and nothing outside `allowed_write_paths` was written.

## Preamble — envelope integrity findings and evidence base

**F0.1 — The two "frozen" authority heads have diverged; the controller base is not an ancestor
of canonical main.** `git merge-base --is-ancestor 89ae0cf b7ded2e` is **false**. `origin/main`
carries **10** commits absent from the controller branch (incl. `cc5a6ee` resource-policy-v2,
`4b55763`/`3711aec` executor amendment and activation plan, `1241726` controller profile); the
controller carries **2** absent from main (`bb4a611` coordinator-state init, `89ae0cf` profile
adoption). The controller worktree at `HEAD=89ae0cf` has **no `docs/portfolio/` and no
`docs/superpowers/`** — the resource policy and amendment it must obey exist only on `origin/main`.
`[CS]` cites the amendment "observed at activation planning: `3711aec7…`", a commit that is **not**
an ancestor of the branch the coordinator stands on. Consequence: a Gate-2 protocol reading
concurrency/lease limits from the worktree reads **nothing** and silently loses the
`max_concurrent_without_new_measurement: 1` ceiling `[RP]`. Every protocol must bind the
`origin/main` resource-policy **blob**, not a worktree path. The shared contract blob is unaffected
(`c0b665d7…` on both refs) — clean negative.

**F0.2 — The "simple implementation" baseline is not yet an executable end-to-end pipeline.** Every
Gate-0 CLI stage except `preflight` and `repeat` prints `{"status": "NOT_OBSERVED"}` and returns exit
`20` (`[src:cli.py]` `main`); the embedding adapter is an explicit fake with "no provider, network,
or model-loading path" (`[src:adapters/embedding.py]`). Gate-0 `M3_SYNTHETIC_READY` is a
**contract-and-verifier** maturity over synthetic seams and 13 persisted artifacts `[REC]`, not
measured throughput. Decisive for D23: a capacity test cannot show "the simpler design is deficient"
by timing a stub.

**Evidence base** (all via `git show origin/main:<path>` unless noted): `[D]` decision register;
`[CC]` canonical contracts; `[CH]` charter; `[STATE]` current-state handoff; `[RP]` resource policy;
`[AM]` executor amendment; `[CS]` Gate-2 coordinator state (at `controller/gate2/portfolio-v1`);
`[REC]` Gate-0 implementation receipt; `[src:*]` `src/gate0/**`.

**Keyword census in `src/gate0` (evidence of absence, not of need):** `queue`, `scheduler`, `lease`,
`backoff`, `concurrency`, `parallel`, `worker`, `daemon`, `sqlite`, `redis`, `kafka`, `duckdb`,
`drive` → **0 hits each**. `retry`/`idempot` → record types only. `vector` → 49 hits, all in-memory
tuple arithmetic (`[src:ranking.py]`), no store/ANN/persistence. `cache` → 10 hits, all Gate-0 policy
enums (`cache_policy: cleared_between_replays`, `revalidation: every_stage_boundary_and_cache_read`)
or launcher mount paths, no implementation. `proxy` → 5 hits, all the `HTTP_PROXY` egress deny-probe
(`[src:egress.py]`). `materialis` → 3 hits, all prohibition statements.

## 1. Strongest honest case per mechanism, then the D23 rebuttal

D23: *"Gate 2 introduces scale mechanisms only when measured workload and recovery conditions
justify each one"*, trigger *"Predeclared capacity/fault test fails a simpler run"* `[D23]`. The
symmetric constraint is D22, trigger *"Gate-2 measured workload/fault evidence"* `[D22]`. Every
rebuttal has the same shape: an unmeasured deficit is not a deficit, and the *smallest* missing
mechanism must be named before any larger one is considered.

### 1.1 Persistence
- **Strongest case.** The run boundary is two whole-file JSON documents written per stage; a kill between the manifest `os.replace` and the ledger `os.replace` leaves the pair from different instants, and the `except OSError` restore in `_atomic_publish` is never reached by `SIGKILL` or power loss (`[src:cli.py]`). Retries, invalidations, and repeats append to those documents, so both cost and skew window grow with run length. A WAL store gives atomic multi-record commit, cheap append, and indexed recovery.
- **D23 rebuttal.** The invariant is not "use a database". `[CC]` §6 makes *current state* a disposable rebuildable projection over retained attempt records; §2–§3 make supersession and failure explicit fields; D06 forbids making any store universal truth `[D06]`. The minimal mechanism satisfying the observed defect is a **single-artifact publish** (one file, or content-addressed append-only attempt records linked by digest) — not a persistence service. No skew frequency or manifest-serialization share of stage wall-clock has been measured; `[REC]` records only synthetic verification, real media and host process boundaries `NOT_OBSERVED`.
- **Exact measurement required first.** §4 T1: preregistered abrupt-termination kills at the publish boundary; persistence may be *evaluated* only if inconsistent-pair or unreconstructable-run counts are non-zero on the simplest implementation — and then only the single-artifact fix is licensed unless that fix is itself shown insufficient.

### 1.2 Cache
- **Strongest case.** Decode and embedding extraction dominate retrieval cost, and Gate-0 *mandates* the cold path — `cache_policy: cleared_between_replays`, `revalidation: every_stage_boundary_and_cache_read` `[src:config.py]` — so replays redo identical work by construction. A content-addressed cache keyed by `representation_id`/`space_id` (`[CC]` §6) would cut repeated work with no semantic change, and `[CC]` §6 already classifies cache as an eligible rebuildable projection.
- **D23 rebuttal.** A cache optimizes a *designed* cold path, not a *measured* deficit; the cold path is a Gate-0 repeatability control, not a Gate-2 capacity finding. The semantic arm that would populate the cache has never run — model feasibility is `NOT_OBSERVED` and the adapter is fake (`[src:adapters/embedding.py]`, `[REC]`). Persistence across replays would also silently relax the repeatability semantics `[CC]` §6 and D17 depend on; D17's correct-precondition (immutable space/representation identity) is contracted but unexercised `[D17]`.
- **Exact measurement required first.** §4 T2: preregistered cold-vs-warm identical-input comparison, ≥3 repetitions, both arms sharing one declared cache policy, with variance reported. A hit rate measured before the run is defined is not evidence.

### 1.3 Queue
- **Strongest case.** N sources × M stages with per-item faults: a queue gives per-item retry, backpressure, and resumability, and stops one poisoned source failing a whole stage. `[CC]` §3 already models `PARTIAL` with retained coverage gaps, and `conserve_targets(planned, succeeded, failed, omitted, quarantined)` already exists (`[src:failure.py]`) — the architecture concedes per-item outcomes must be tracked.
- **D23 rebuttal.** `max_concurrent_without_new_measurement: 1` for all heavy local execution `[RP]`. At admitted concurrency of one, a queue degenerates into a serialized list — a `for` loop with extra failure surface. Its entire value proposition is throughput under concurrency the portfolio does not yet permit; raising concurrency first requires `MEASURED_ACCEPTED_MILESTONE_THROUGHPUT_WITHOUT_UNACCEPTABLE_CONTENTION_OR_REWORK` `[RP]`, which is the very measurement the queue is meant to justify. D22 rejects the queue for Gate 0 and its trigger is unmet `[D22]`.
- **Exact measurement required first.** §4 T3 (poisoned-item isolation on the simple loop) plus a separately authorized concurrency measurement. If one poisoned item does not abort the sample, the queue's isolation case evaporates.

### 1.4 Scheduler
- **Strongest case.** Multi-hour archive runs need unattended progress, priority, and restart at an arbitrary point. The charter names "rolling-frontier scheduling" `[CH]` §5 and `[AM]` §5 describes a controller that "refill[s] the frontier continuously"; a durable scheduler is the conventional industrial answer and would remove the need to re-invoke stages by hand.
- **D23 rebuttal.** This is the clearest scope-creep trap in the gate. `[CH]` §5 and `[AM]` §5–§7 describe the **project/agent orchestration** layer (subagent dispatch, writer lanes), not a product-runtime scheduler; reading them as authorization converts an orchestration philosophy into infrastructure. `[CS]` forbids exactly this: *"speculative Redis/Kafka/vector-service/durable-scheduler adoption"*. A scheduler also presupposes persistence + queue + concurrency, none with a measured deficit, and D23's own resolution is *"Evaluate the smallest missing mechanism"* — for restart that is a digest-bound successor attempt, already modelled by `AttemptRecord.retry_of`/`idempotency_key` (`[src:failure.py]`).
- **Exact measurement required first.** §4 T4: measured wall-clock of the simplest complete end-to-end serial implementation against the authorized workload on the authorized host. If it completes within one declared session, no scheduler question exists.

### 1.5 Retry / backoff
- **Strongest case.** Transient IO faults are real and the architecture already concedes the need: `AttemptRecord` carries `idempotency_key`/`retry_of`, and `can_retry` admits a retry for `error_class == "TRANSIENT_IO"` with exact digest equality (`[src:failure.py]`, `[src:repeat.py]`). Having conceded retry, bounded exponential backoff is the standard guard against retry storms and against hammering a failing disk or mount.
- **D23 rebuttal.** The need is already served by the simplest mechanism that could serve it. `can_retry` requires `previous.retry_of is None` — at most **one** retry generation — and binds input, config, tool-environment and target-set digests exactly. What is absent is not retry but *sustained-fault retry*; with zero measured fault rate, backoff optimizes an unobserved distribution. D29 also constrains this: a policy/identity failure invalidates a run and retry must never launder it into a transient one `[D29]`.
- **Exact measurement required first.** §4 T5: preregistered fault schedule with the rate fixed from an independent source, measuring (a) whether the single digest-bound retry exhausts where a second bounded retry would have succeeded and (b) whether concurrent retries measurably contend. If the existing retry suffices, backoff is not permitted.

### 1.6 Lease
- **Strongest case.** The policy itself uses the word: heavy local exec and ffmpeg/model-heavy exec are `SERIAL_OR_EXPLICIT_LEASE` `[RP]`. Four logical Gate controllers exist and up to two candidate-writer controllers may run; two gates could both start heavy work and contend for one host. A TTL lease with an owner identity turns an honour-system serial rule into an enforceable, auditable one and prevents duplicated expensive work.
- **D23 rebuttal.** The policy offers **two** options and `SERIAL` is the simpler one; its default is already `max_concurrent_without_new_measurement: 1`. `OR_EXPLICIT_LEASE` is a permission for a future mechanism, not a mandate, and the same document sets the bar for expanding concurrency at measured throughput `[RP]`; `same_gate_simultaneous_writer_controllers: 1` already serializes writers here. A lease with no measured overlap event is infrastructure-first — the pattern `[CS]` forbids. The policy's own phrasing is decisive: `without_new_measurement` — the unlock is *new accepted measurement*, not the existence of the word "lease".
- **Exact measurement required first.** §4 T6: measurable concurrent heavy-exec overlap (count, duration, contention cost) that `SERIAL` did not prevent, or measurable cross-gate blocking under `SERIAL` exceeding a preregistered budget. Absent either, no lease.

### 1.7 Vector persistence
- **Strongest case.** D16 deliberately permits "disposable local index artifacts" and its trigger is exactly *"Measured capacity or latency need"* `[D16]`; D17 requires side-by-side rebuilds and explicit promotion, practical only if index builds are cheap or persistent `[D17]`. Embedding a large archive once and serving ANN queries is the standard way to make retrieval tractable, and rebuilding an index per query is obviously untenable at archive scale. `[CC]` §6 legitimizes indexes as rebuildable projections.
- **D23 rebuttal.** "Rebuilding per query is untenable" is intuition, not measurement, and D16's trigger has not fired. `[CC]` §6 is explicit that an index build names its exact representation set, algorithm, config and build digest — the contract is *satisfied by a simple arm-local format* until measurement says otherwise. The semantic arm has never executed: no measured embedding latency, corpus size, or query rate. The 49 `vector` hits are in-memory dot products; no store exists to extend, so adopting one is new infrastructure.
- **Exact measurement required first.** §4 T7: measured query latency and rebuild time against preregistered thresholds using the simplest arm-local disposable index over the authorized representation set. Even on failure the artifact must remain a rebuildable projection, never truth (`[D06]`, `[CC]` §6).

### 1.8 Drive materialization
- **Strongest case.** The archive notionally lives in Drive; any real run needs local bytes. Materializing once with a manifest and digest evidence makes later local runs reproducible and removes per-run fetch variance from every future measurement. Without it, Gate 2 can never measure anything real.
- **D23 rebuttal.** This is not a capacity or fault question at all; it is an **authorization** question, and D23's mechanism cannot unlock it. D22 rejects a Drive materializer for Gate 0 `[D22]`; `[REC]` states no "Google Drive materialization" was performed and that the receipt "does not authorize Pilot 1, later gates, provider/cloud calls, model downloads, or real archive/media execution"; `[STATE]` §7 keeps archive media prohibited without separate explicit authority; any Drive path is provider/network egress governed by D19's immutable fail-closed dispatch-time policy decision `[D19]` and `[CC]` §5.
- **Exact measurement required first.** §4 T8 reframes it as a *necessity* test: if the authorized workload can be built from local synthetic fixtures with a declared synthetic-size scaling law exercising every preregistered capacity dimension, materialization is not needed for Gate 2 and this gate cannot justify it.

### 1.9 Proxy lifecycle
- **Strongest case.** Proxy media make decode and editing tractable, and lifecycle management (create, retain, expire, regenerate) prevents unbounded disk growth while decoupling proxy identity from source identity. The contracts already hold the vocabulary: `proxy_time` is a typed interval domain requiring a retained mapping artifact (`[CC]` §4), and retention classes plus tombstone/rebuildability states already exist (`[src:failure.py]`, `[src:config.py]`). Lifecycle would complete a contract that already anticipates proxies.
- **D23 rebuttal.** A contract anticipating a thing is not evidence the thing is needed. D22 rejects a proxy service for Gate 0 `[D22]`, and Gate 3 — not Gate 2 — consumes proxy/rendered coordinates `[CH]` §3. Building proxy lifecycle here borrows Gate-3 work and adds a retention surface `[CC]` §5 warns about: *"'local' is not a license to retain or expose artifacts without policy."* Decode-cost avoidance is again an intuition about unmeasured decode cost.
- **Exact measurement required first.** §4 T9: measured source-native decode cost and storage trajectory against preregistered thresholds. Only demonstrated source-native infeasibility licenses a proxy mechanism, and proxy generation must never mutate or replace sources (`[CH]` §2, `[D13]`).

## 2. Rigged-baseline detection

The adversarial failure mode is not a dishonest mechanism arm but an **unfairly handicapped
baseline**. Nine named fabrication modes plus four additions this lane identified; each guard must
be **preregistered** (sealed before measurement, SHA-bound, unrevisable inside the run).

| # | Fabrication mode | How it manufactures a false deficit | Preregistered guard |
| --- | --- | --- | --- |
| R1 | Artificially serialized or throttled baseline | A parallel-capable simple implementation is run with an added lock, single worker, or injected sleep. | Seal the baseline's exact execution topology (process/thread count, locks, sleeps) as a config digest; arms may differ **only** in the mechanism under test. |
| R2 | Deliberately disabled or cleared cache | Gate-0 already *mandates* the cold path (`cache_policy: cleared_between_replays`, `[src:config.py]`); reusing it as the Gate-2 baseline guarantees the cached arm wins. | Both arms declare one cache policy from a sealed config; if the baseline is cold the mechanism arm must also be cold on first execution; warm benefit is measured *within* each arm. |
| R3 | Forced unbounded artifact retention | Baseline is charged for retaining every intermediate while the mechanism arm gets expiry/tombstoning. | Preregister per-arm retention class for every artifact and the 13-artifact boundary `[REC]`; identical retention except for the single retention mechanism under test. |
| R4 | Concurrency above portfolio limits | Baseline at N concurrent heavy executions, mechanism arm at 1 (or vice versa), to shape contention. | Bind the protocol to the `origin/main` resource-policy **blob** (F0.1 — the worktree has no policy file) and preregister `max_concurrent_without_new_measurement: 1` `[RP]`; any arm above 1 needs the separate `MEASURED_ACCEPTED_MILESTONE_…` authorization. |
| R5 | Workload shape that cannot occur | Thousands of 1-byte fixtures, or a query:corpus ratio no archive could exhibit, to make queue/scheduler/index overheads look inevitable. | Preregister the workload generator, its parameters, the distribution represented, and which real-archive property each parameter stands for; require a declared scaling law; forbid parameters with no authorized-workload analogue. |
| R6 | Fault rates chosen after seeing results | Run clean once, observe headroom, then pick a fault rate producing the desired failure. | Fault schedule (rate, distribution, injection point, seed) sealed **before** the first run; rate sourced independently of this repository's results; any post-hoc rate change invalidates the run under D29. |
| R7 | Cold mechanism arm vs warm baseline | Baseline benefits from a populated page cache / loaded toolchain while the mechanism arm pays first-touch cost. | Preregister a warm-up applied **identically** to both arms; report first-touch and steady-state separately; require ≥3 repetitions with variance, never a single cold comparison. |
| R8 | Per-run overhead attributed to the architecture | Interpreter start-up, import cost, verifier invocation, and harness overhead charged to the baseline's "architecture". | Preregister a fixed-overhead line item measured independently of the stage under test; score only the stage delta; report run-level overhead separately and never score it. |
| R9 | Threshold selection after measurement | Pick the pass/fail line after seeing where the baseline landed. | Thresholds sealed with the protocol before the run; a threshold not derivable from an authorized requirement (rather than from observed results) is inadmissible; changing it invalidates the run. |
| R10 *(added)* | Measuring a stub, not a complete simple implementation | **F0.2**: stages return `NOT_OBSERVED` exit 20 (`[src:cli.py]`); timing this measures absence of implementation, not architectural deficiency. | Preregister a *complete simplest honest end-to-end serial implementation* with its own receipt before any capacity test; if absent, the test is not runnable and the mechanism is not evaluable. |
| R11 *(added)* | Baseline config divergence | Arms use different `gate0/default.json` digests, window/sampling parameters, or dependency locks. | Preregister one config digest and one dependency-lock digest for both arms; the mechanism arm adds only the mechanism; digest divergence invalidates the run. |
| R12 *(added)* | Claiming repeatability as recovery | `repeat` is a read-only comparison of a *reported* run (`[src:repeat.py]`); it exercises no crash, partial state, or restart. | Preregister repeatability and recovery as distinct evidence classes; recovery claims require the T1 kill experiment; repeat-equality is cited only for determinism. |
| R13 *(added)* | Portfolio-lane host contention | Another gate's heavy execution, or the controller's own lanes, inflates both arms non-uniformly. | Preregister host-state assertions (no other heavy-exec lease held `[RP]`), record them per repetition, invalidate any repetition with an observed concurrent heavy execution. |

**Meta-guard.** The protocol must be *capable of returning a clean negative.* A preregistered
protocol that cannot produce "the simpler architecture passed and no mechanism is needed" is not a
test but a procurement document. This must be stated in the protocol artifact and checked by an
independent certifier before the first run.

## 3. Scope-creep audit

| Boundary | Specific design sentence / work item that crosses it | Governing evidence |
| --- | --- | --- |
| Gate-0 work | "Gate 2 will re-run or harden the Gate-0 retrieval arm and use scored Gate-0 metrics as the capacity workload." | `[STATE]` §7 prohibits held-out/scored Gate-0 execution; Issue #17 `INACTIVE`; corpus is an experiment, not a production default `[D04]`. |
| Gate-3 work | "Gate-2 recovery will be measured over source-native refinement, edit-plan, render, or QC stages." | Gate 3 owns refinement/edit/QC `[CH]` §3; `[D24]`/`[D25]` are Gate-3 boundaries. |
| Shared-contract mutation | "Gate 2 adds a `lease_status`/`queue_status`/`cache_status` namespace, a new evidence class, interval domain, or idempotency field." | Blob `c0b665d7…d17b` **IMMUTABLE**; status namespaces closed at six `[CC]` §3; evidence classes closed at five `[CC]` §2, `[D07]`. |
| Provider / network egress | "The capacity test calls a hosted embedding or model endpoint to generate realistic load." | D19 fail-closed immutable dispatch decision `[D19]`, `[CC]` §5; `[REC]` performed no provider call; `[STATE]` §7 prohibits provider transport beyond separately authorized diagnostics. |
| Protected / real archive media | "The test samples the real archive to obtain realistic sizes and bitrates." | `[STATE]` §7 prohibits protected/archive media; `[REC]` records no real archive/media run; source media immutable `[CH]` §2. |
| Model download / change | "Gate 2 pins a specific embedding model and downloads weights to measure embedding throughput." | `[STATE]` §7 prohibits model download/change; model feasibility `NOT_OBSERVED` `[REC]`; model/provider/dimension reversible and unsettled `[D15]`. |
| Infrastructure installation | "Gate 2 installs Redis / Kafka / Qdrant / an ANN library / a SQLite service / a proxy toolchain to prototype the mechanism." | `[CS]` forbids "speculative Redis/Kafka/vector-service/durable-scheduler adoption"; `[REC]` records no package installation. |
| Gate promotion | "A passing capacity test promotes Gate 2 to `M4_OUTCOME_GATED_READY` / `M5`." | Gates are hard promotion boundaries `[CH]` §3; `[CS]` forbids promotion; D30 forbids calling the project implementation-ready `[D30]`. |
| Canonical-main writes | "The Gate-2 measurement lane commits its protocol or results directly to `main`." | `[CS]` forbids direct canonical-main writes; `[AM]` §8 executor exclusivity; AGENTS.md #22. |
| Silent authority substitution (F0.1) | "Read the concurrency and lease limits from the local `docs/portfolio/portfolio-v1/resource-policy-v2.yaml`." | That path **does not exist** in the controller worktree, so the sentence silently yields no limit; the protocol must bind the `origin/main` blob `b7ded2ee…`. |
| Concurrency widening by test design | "Run the baseline and mechanism arms concurrently to save wall-clock." | Both R4 and a policy widening: `canonical_integration_budget: 1`, `max_concurrent_without_new_measurement: 1` `[RP]`. |
| Second writer on this branch | "A second controller agent writes the capacity harness into the same Gate-2 worktree." | `same_gate_simultaneous_writer_controllers: 1` `[RP]`; `[AM]` §8 one active writer identity. |
| Evidence-class inflation | "Synthetic capacity results are recorded as `MEASURED` reliability evidence for the archive." | A fixture measurement is `MEASURED` **of the fixture**, not the archive; generalisation is a separate unearned claim (`[CC]` §2; `[REC]` boundary). |
| Exit-code laundering | "Exit 20 means the baseline failed the capacity test." | Exit 20 is `BLOCKED_PREREQUISITE`/policy/precondition (`[src:cli.py]`, `[src:stages/preflight.py]`); a policy/identity failure *invalidates* a run rather than yielding negative evidence `[D29]`. |

## 4. Falsification experiments (must FAIL before the mechanism may be evaluated)

Each test is a **pass/fail observation on the simpler architecture**. A mechanism may be *evaluated*
only if the simpler architecture is **FAIL**; if it is **PASS** the result is a `CLEAN_NEGATIVE` and
D23 does not permit the mechanism. Thresholds, schedules, seeds and workload parameters are sealed
before the run (§2 R6/R9).

- **T1 Persistence.** *Test:* simplest complete implementation with a partitioned workspace, `SIGKILL` at the manifest/ledger publish boundary N≥20 at preregistered boundaries, then run the Gate-0 verifier on each workspace. *FAIL:* ≥1 workspace where the persisted pair is mutually inconsistent (manifest references an absent attempt/ledger event or vice versa) or the run cannot be reconstructed from retained records. *PASS:* every kill leaves a verifier-accepted state or a contract-required explicit gap. Kill window evidence: `[src:cli.py]` `_atomic_publish` (two `os.replace` calls; `except OSError` unreached by `SIGKILL`).
- **T2 Cache.** *Test:* identical inputs three times per arm at authorized sample size; measure per-stage wall-clock. *FAIL:* warm identical-input work exceeds the preregistered multiple (≥2×) of the same arm's first cold run, or identical-input hit rate is below the preregistered floor. *PASS:* warm ≈ cold within reported variance. Baseline and mechanism cache policies declared identically (§2 R2).
- **T3 Queue.** *Test:* inject one preregistered poisoned source fixture (malformed metadata/probe failure) into the authorized sample; run the simple serial loop. *FAIL:* the poisoned item aborts or corrupts completion of unaffected items, **or** `conserve_targets(planned, succeeded, failed, omitted, quarantined)` cannot be satisfied (`[src:failure.py]`). *PASS:* per-item isolation and conservation hold.
- **T4 Scheduler.** *Test:* measure wall-clock of the simplest complete end-to-end serial implementation for the authorized workload on the authorized host. *FAIL:* it cannot complete within one declared session/window such that restart at an arbitrary point is demonstrably necessary. *PASS:* it completes. **Precondition:** the complete simple implementation must exist (F0.2); if not, T4 is not runnable and no scheduler question is live.
- **T5 Retry / backoff.** *Test:* apply the sealed fault schedule (rate from an independent source) against the existing single digest-bound retry (`[src:repeat.py]` `can_retry`, `previous.retry_of is None`). *FAIL:* (a) the single retry exhausts where a second bounded retry would have succeeded, **or** (b) concurrent retries produce measurable contention. *PASS:* the existing retry suffices. A policy/identity fault may never be scored as transient `[D29]`.
- **T6 Lease.** *Test (two limbs).* (a) Observe heavy-local-exec overlap across Gate controllers under `SERIAL` `[RP]`; (b) measure cross-gate blocking time under `SERIAL`. *FAIL:* (a) a measured overlap event whose contention cost exceeds the preregistered threshold and which `SERIAL` did not prevent, **or** (b) measured blocking exceeds the preregistered budget so gates cannot progress. *PASS:* no overlap and blocking within budget. Limb (a) failing without (b) licenses enforcement of the existing serial rule, not a lease mechanism.
- **T7 Vector persistence.** *Test:* build the simplest arm-local disposable index from the authorized representation set; measure per-query latency and rebuild time, ≥3 repetitions. *FAIL:* latency **or** rebuild time exceeds its preregistered threshold. *PASS:* both within threshold. Any adopted index remains a rebuildable projection, never source identity (`[CC]` §6, `[D06]`, `[D17]`).
- **T8 Drive materialization.** *Test:* construct the authorized Gate-2 workload entirely from local synthetic fixtures with a declared scaling law and attempt every preregistered capacity dimension. *FAIL:* a preregistered dimension cannot be exercised from local fixtures + scaling, so real bytes are required. *PASS:* every dimension is exercisable locally, so this gate cannot justify materialization. Stated explicitly: no capacity/fault observation can *authorize* materialization — it is gated by authorization and egress policy; T8 can only return "not needed by Gate 2".
- **T9 Proxy lifecycle.** *Test:* measure source-native decode cost and storage trajectory for the authorized retrieval-scale workload, ≥3 repetitions. *FAIL:* measured decode cost exceeds the preregistered threshold **and** source-native-only storage/retention exceeds the preregistered budget such that source-native-only operation is infeasible. *PASS:* source-native-only within threshold. Any proxy must not mutate or replace source bytes (`[CH]` §2, `[D13]`).

**Cross-cutting falsification filter.** After any T1–T9 FAIL the licensed action is to name **the
smallest mechanism** addressing the observed failure and re-run — not to adopt the larger mechanism
the failure was rhetorically attached to. A FAIL on T4 does not license a durable queue; it licenses
a digest-bound successor attempt. This is D23's own resolution clause ("Evaluate the smallest missing
mechanism" `[D23]`) and must be written into the protocol.

## 5. Over-claim register

Symmetric by construction: over-claiming a mechanism's necessity and over-claiming the simple
design's adequacy are both unsupported today.

| # | Plausible Gate-2 over-claim | Weakest honest corrected claim |
| --- | --- | --- |
| O1 | "A reliability mechanism is required for the archive." | "No reliability mechanism is required at `M1_CONTRACTED`; no capacity or fault measurement exists, so neither requirement nor adequacy is established." |
| O2 | "The simple serial design is adequate." | "It is *contractually complete and synthetically verified* `[REC]`; its adequacy at any authorized workload is `NOT_OBSERVED`." (The same absence from the other side — not a licence to skip measurement.) |
| O3 | "Gate 2 has reached `M4_OUTCOME_GATED_READY`." | "Gate 2 is `M1_CONTRACTED`; outcome-gated readiness requires a sealed protocol, an executable baseline, and reproduced observations (§6), none of which exists." |
| O4 | "Synthetic capacity results generalise to the real archive." | "Any synthetic result characterises the sealed fixture set and its declared scaling law only; generalisation to the real archive is `NOT_OBSERVED` and needs authorized real-media measurement." |
| O5 | "The pipeline provides production durability guarantees." | "The Gate-0 contract *models* attempt records, tombstones, retention and idempotency keys and passes synthetic checks `[REC]`; no durability guarantee is measured under real faults." |
| O6 | "The pipeline meets production throughput targets." | "No throughput target is authorized and none is measured; `max_concurrent_without_new_measurement: 1` `[RP]`." |
| O7 | "Recovery time is bounded / restart is proven." | "Stage re-entry after a terminal status is *blocked* (`[src:run_state.py]` `STAGE_REENTRY`) and `repeat` is a read-only comparison of a reported run; crash recovery is `NOT_OBSERVED`." |
| O8 | "Idempotency is proven." | "Idempotency keys and a single-generation digest-bound retry record exist and are unit-tested (`[src:failure.py]`, `[src:repeat.py]`); end-to-end idempotency under repeated real faults is `NOT_OBSERVED`." |
| O9 | "The 13-artifact boundary proves durable artifact management." | "13 artifacts is a *count and schema* contract verified synthetically `[REC]`; it is not evidence of durability, retention enforcement, or crash survival." |
| O10 | "Gate-0 tests prove host sandbox enforcement." | "Synthetic fail-closed checks pass; actual Linux `bwrap`/Python child process-boundary execution and host runtime enforcement are `NOT_OBSERVED` `[REC]`." |
| O11 | "A cache/index/scheduler is safe because it is only a projection." | "Projection status is a *permission to rebuild*, not a permission to adopt; `[CC]` §6 also requires retained eligible inputs and recipes, and policy expiry can make exact rebuildability unavailable." |
| O12 | "The resource policy permits higher concurrency." | "Expansion is permitted only after `MEASURED_ACCEPTED_MILESTONE_THROUGHPUT_WITHOUT_UNACCEPTABLE_CONTENTION_OR_REWORK` `[RP]`; today the ceiling is 1 heavy local execution." |
| O13 | "Gate-2 preparation can proceed from the controller worktree alone." | "The controller base is diverged from canonical main and lacks `docs/portfolio/` and `docs/superpowers/` (F0.1); protocol limits must bind the `origin/main` resource-policy blob." |
| O14 | "Because D22/D23 name a trigger, the trigger has fired." | "Both name reopen *conditions*; both remain unmet — no measured workload/fault evidence exists and no predeclared capacity/fault test has failed a simpler run." |

## 6. What would make the whole Gate-2 frontier legitimate

**6.1 Minimum evidence set to advance beyond `M3_SYNTHETIC_READY` (to `M4_OUTCOME_GATED_READY`).**
1. A **sealed preregistered protocol artifact** bound to exact SHAs: the `origin/main` resource-policy blob, the Gate-2 controller base, config digest, dependency-lock digest, fixture manifest, fault schedule with seed and independent rate source, all thresholds, and the repetition count (§2 R6/R9/R11).
2. A **complete simplest honest end-to-end serial implementation** of the authorized workload with its own receipt — not the `NOT_OBSERVED` stub (F0.2, R10).
3. **Observed results** from it: n, per-repetition timings, variance, host-state assertions, artifact conservation, and every T1–T9 observation in pass/fail form.
4. **Independent reproduction**: each FAIL reproduced by a second independent lane or operator from the same frozen SHA.
5. For every FAIL, an explicit statement of **the single smallest mechanism** it licenses, followed by a re-run of the simpler design plus that one mechanism.
6. **D29-consistent disposition** of every run: policy/identity failures invalidate; quality and resource failures stand as valid negative evidence `[D29]`.
7. A **boundary statement**: no shared-contract mutation, no egress, no protected media, no installation, no model change.
8. Even if all of the above holds, this yields **readiness, not adoption** — adoption is a separate authority decision and a separate promotion act (`[CH]` §3, `[CS]`).

**6.2 Minimum evidence set to justify concluding that no mechanism is needed.**
1. The same sealed preregistration and the same complete simple implementation (6.1.1–6.1.2).
2. **Every** T1–T9 executed and observed **PASS** on the simpler architecture — or explicitly recorded *not applicable* with a sealed, stated reason (T8's applicability rationale is the model).
3. Independent reproduction of the passing observations by a second lane from the same frozen SHA.
4. Explicit boundedness: the conclusion covers the authorized synthetic/fixture workload and its declared scaling law only; it does **not** generalise to the real archive (O4).
5. A published **clean-negative register** naming each mechanism examined, the test that cleared it, and the measurement that would reopen it (`[D22]`/`[D23]` triggers; D16's "measured capacity or latency need" `[D16]`).
6. A recorded terminal state of `GOAL_COMPLETE_CURRENT_FRONTIER`, with no manufactured follow-on work to keep the goal active (`[RP]` `manufacture_work_to_remain_active: false`, `[AM]` §4).

A clean negative satisfying 6.2 is a **legitimate and expected** Gate-2 outcome; it is the outcome
D23 was written to make possible, and a Gate-2 program that cannot produce it fails its own rule.

## 7. NOT_OBSERVED list

All items below are `NOT_OBSERVED` as of this lane's read at `origin/main@b7ded2ee` and
`controller/gate2/portfolio-v1@89ae0cf`; none may be cited as established.

- **No measured reliability or scale deficit** — `[CS]` states the deficit is `NOT_OBSERVED`.
- **No capacity measurement** of any kind: no throughput, latency, storage trajectory, or concurrency observation for the simple implementation.
- **No fault measurement**: no transient/permanent fault rate, distribution, injection result, or retry outcome.
- **No recovery observation**: crash recovery, restart, resume, and re-entry behaviour on the simple architecture are all unmeasured.
- **No executable end-to-end simple baseline** — all CLI stages except `preflight`/`repeat` return `NOT_OBSERVED` exit 20 (F0.2).
- **No real archive or real media execution**, and no protected-media access (`[REC]`, `[STATE]` §7).
- **No model/provider inference, model download, or model feasibility** — the embedding adapter is a fake with no model-loading path; Gate-1 winner selection is also `NOT_OBSERVED` (`[REC]`, `[STATE]`).
- **No host sandbox enforcement observation** — actual Linux `bwrap`/Python process-boundary execution is `NOT_OBSERVED`; synthetic fail-closed evidence only (`[REC]`).
- **No Drive materialization** and no provider/network egress performed (`[REC]`).
- **No vector store, ANN index, queue, scheduler, lease, cache implementation, or backoff** exists in `src/gate0` (census: 0 hits for queue/scheduler/lease/backoff/concurrency/sqlite/redis).
- **No cross-gate concurrency/contention observation** — no measured heavy-exec overlap between Gate controllers.
- **No Gate-2 capacity/fault protocol artifact exists**; at read time the only Gate-2 artifact is `docs/gates/gate2/COORDINATOR_STATE.md`.
- **No gate promotion has occurred**; Gate 2 remains `M1_CONTRACTED` (`[STATE]` §1, `[CS]`).
- **Envelope divergence is unresolved** — `controller/gate2/portfolio-v1` is not an ancestor of `origin/main` (10 main-only / 2 controller-only commits) and the controller worktree lacks `docs/portfolio/` and `docs/superpowers/` (F0.1). Reported, not fixed: this lane is read-only in scope and holds no shared-contract or controller-branch write authority.

**Clean negatives (explicitly searched, nothing wrong found):** the shared contract blob is
byte-identical on both authority refs (`c0b665d7…`), so the immutability invariant holds; no
mechanism-installation or egress code exists in `src/gate0` to be misread as an adopted mechanism;
and `[CS]` already contains an explicit forbidden list covering every mechanism this memo attacks.

## Citation keys

`[D]` `docs/architecture/ASTRA_DECISION_REGISTER.md` · `[CC]` `docs/architecture/CANONICAL_CONTRACTS.md` ·
`[CH]` `docs/project/00_PROJECT_CHARTER.md` · `[STATE]` `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` ·
`[RP]` `docs/portfolio/portfolio-v1/resource-policy-v2.yaml` ·
`[AM]` `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md` ·
`[CS]` `docs/gates/gate2/COORDINATOR_STATE.md` (controller branch) · `[REC]` `docs/gate0/implementation-receipt.md` ·
`[src:*]` `src/gate0/**`. Decision IDs (`D04`, `D06`, `D07`, `D13`, `D15`, `D16`, `D17`, `D19`, `D22`, `D23`, `D24`, `D25`, `D29`, `D30`) refer to rows of `[D]`.
