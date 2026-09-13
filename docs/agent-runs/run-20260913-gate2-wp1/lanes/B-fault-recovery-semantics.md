# Lane B — Deterministic Fault and Recovery Semantics for Gate-2 Synthetic Fault Injection

## Lane preflight tuple

Verified read-only at lane start with `git rev-parse --show-toplevel`, `git rev-parse --abbrev-ref HEAD`,
and `git rev-parse HEAD` (no mutating git command was issued):

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
branch=controller/gate2/portfolio-v1
base_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
head_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate2-wp1/lanes/B-fault-recovery-semantics.md
```

`head_sha == base_sha` and `branch == controller/gate2/portfolio-v1`: preflight satisfied, no mismatch,
no BLOCKED condition.

**Lane:** B (Gate-2 WP1, discovery) · **Write mode:** exclusive ownership of this single file
**Gate:** 2 (Reliability / Scale) only · **Mode:** read-only in scope, one-shot
**Frozen envelope verified at lane start:** `origin/main = b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`;
worktree HEAD = `controller/gate2/portfolio-v1 = 89ae0cf5c1feaaecc7b59434860d7f6f6e11f460`;
`GATE_EXECUTION_BASE_SHA = 2d9981c1de62b77df6b095aadbc72439a86356a3` (commit exists);
`CANONICAL_CONTRACTS.md` blob at `origin/main = c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
Gate-2 maturity `M1_CONTRACTED`; reliability/scale deficit `NOT_OBSERVED`.

**Standing constraints honoured by this memo.**
Everything in §1–§4 is a **lane proposal**, not contract text. `CANONICAL_CONTRACTS.md` is treated as
immutable and this memo does **not** propose editing, redefining, or reinterpreting it. Where the
implemented Gate-0 code and the frozen contract text point in different directions (see §3.1), the
memo records the tension as an observation and leaves adjudication to the Gate-2 owner. Under D23 no
new mechanism is proposed anywhere in this memo: §2 defines only *test injections* and *observables*;
§4 defines only *harness determinism rules*. Nothing here authorizes a queue, lease, scheduler,
durable log, cache hierarchy, vector service, proxy, or Drive materialization.

**Scope note that governs the whole memo.** The only executable Gate-0 path is
`src/gate0/cli.py::main`; for every non-`repeat` stage except `preflight` it prints
`NOT_OBSERVED` and returns exit `20` **without calling the stage body** (`cli.py:241-242`). Stage bodies
in `src/gate0/stages/` are library seams reached only from tests. This single fact determines most of
§3 and is the reason several requested classes are structurally unreachable rather than merely untested.

---

## 1. Operational definitions (lane proposals, not contract)

Each definition is written to be falsifiable: the "deciding predicate" is the exact thing that must be
observed to conclude the term holds. Predicates name real symbols so they can become harness assertions.

| # | Term | Proposed definition | Deciding predicate (what must be observed) |
| --- | --- | --- | --- |
| 1 | **Job** | A caller-declared, bounded unit of pipeline work executed under exactly one `run_id` with one frozen input/config envelope, aimed at one terminal run status. | A run directory exists at `<output_root>/<run_id>` and `run_manifest.json` parses as an object whose `run_id` equals the directory name; the CLI's own identity rule `run == output_root / run_id` holds (`cli.py:221`, `cli.py:128`). |
| 2 | **Logical job identity** | The dependency-free identity of the *work*, independent of which attempt performed it, reduced to the tuple `(run_id, stage, input_digest, config_digest, tool_environment_digest)`. | `repeat.idempotency_key(...)` (`repeat.py:13`) evaluated over the attempt's five recorded digests yields the attempt's recorded `idempotency_key`, byte-for-byte. Two attempts with equal keys are the same logical job. |
| 3 | **Attempt identity** | The identity of one *execution* of a logical job, opaque, distinct from the logical key and from content digests. | An `AttemptRecord.attempt_id` exists and is derivable from `opaque_id("attempt", {key, retry_of})` (`failure.py:67-68`); two attempts of the same logical job have different `attempt_id` values while sharing one `idempotency_key`. |
| 4 | **Retry** | A **new** attempt for the same logical job, sealed, explicitly linked to the prior attempt, with unchanged input/config/tool/target digests and unchanged error class. | `repeat.can_retry(previous, candidate) is True` (`repeat.py:21`), which requires `previous.sealed`, `candidate.retry_of == previous.attempt_id`, `previous.retry_of is None`, `previous.error_class == "TRANSIENT_IO"`, equal digests, equal `run_id` and `stage`. At most one retry per logical job (no chaining). |
| 5 | **Resume** | Continuing an interrupted job from persisted state **without** re-running stages that already hold a terminal `SUCCEEDED` row, when the predecessor chain admits the next stage. | `run_state.stage_order_decision(S, manifest).allowed is True` for the intended next stage `S`, with a terminal `SUCCEEDED` row present for `STAGE_PREDECESSOR[S]` and **no terminal row for `S` itself** (`run_state.py:70-73`). |
| 6 | **Restart** | Re-execution of a job from an empty predecessor state (no accepted stage history), i.e. treating the durable run state as absent. | `stage_order_decision("prepare", manifest).allowed is True`, which by `run_state.py:64-68` requires zero valid transition rows (a `RUNNING`-only row still yields `STAGE_HISTORY`, i.e. blocked). |
| 7 | **Successful recovery** | The post-fault state is consistent, fully accounted for, and advanceable by a declared operation. | (i) exactly one terminal transition per `(run_id, attempt_id, stage)`; (ii) every `SUCCEEDED` attempt's referenced artifacts exist and re-hash to their recorded digests; (iii) the fault itself is present as an *output row* (a failure/retry/invalidation event, or an explicit `BLOCKED` reason) rather than an absent row; (iv) a fresh read-only replay returns `EQUAL`. |
| 8 | **Failed recovery** | The post-fault state cannot be advanced by any declared operation, or the available operations would silently accept an inconsistent state. | For the stage recovery intends to run, `stage_order_decision(...)` returns `allowed=False` with reason `STAGE_REENTRY` or `STAGE_PREDECESSOR`, **and** no `can_retry`-satisfying attempt record exists, **and** no declared restart path is available for the same `run_id`. |
| 9 | **Duplicate work** | The same logical job reaching a success-terminal state more than once, or the same bytes being produced twice under different artifact identities for one target. | `count(distinct attempt_id WHERE idempotency_key = k AND stage_status ∈ {SUCCEEDED, PARTIAL}) ≥ 2` for some `k`; or two artifact envelopes with distinct `artifact_id` but equal `payload_digest` at the same `(stage, target)` join. |
| 10 | **Incomplete work** | Planned targets not accounted for by any terminal outcome class. | `failure.conserve_targets(planned, succeeded, failed, omitted, quarantined)` (`failure.py:111`) returns `True` (equality) **and** `succeeded < planned`: the residual must appear explicitly as `failed`, `omitted`, or `quarantined`. Incomplete work is therefore *not* simply `succeeded < planned`; unaccounted residual is a conservation violation, a distinct and worse condition. |
| 11 | **Orphan artifact** | A durable file inside the run directory that no attempt claims and no envelope references. | `set(files in run dir) − set(basenames referenced by attempt.output_artifact_refs ∪ artifact_envelopes) − {run_manifest.json, runtime_and_failure_ledger.json} ≠ ∅`. Gate-0's own temp prefixes are `.manifest-`, `.ledger-` (`cli.py:35,38`) and `.repeat-` (`cli.py:193`), so these are the expected orphan shapes. |
| 12 | **Inconsistent artifact** | An artifact, or a manifest/ledger pair, that fails a declared closed validation. | Any `_fail(...)` raised by `contracts/validator.py::validate_artifact_set` — e.g. "duplicate artifact envelope id" (`:157`, `:237`), "incomplete child network sentinel protocol group" (`:319`), "sentinel attempt is not joined to preflight attempt" (`:322`) — or a re-hashed byte digest that differs from the recorded digest. |
| 13 | **Rebuildable projection** | A derived view whose every field is a deterministic function of retained immutable records, with no field originating outside its inputs. | A declared recipe exists; applied twice to the same retained records it yields byte-identical output; and the projection's field set is a subset of the union of its input records' fields. `repeat.repeat_projection` (`repeat.py:28`) is the only demonstrated instance of the *filtering* half of this predicate; the *reconstruction* half has no Gate-0 entrypoint (§3.4). |

---

## 2. Deterministic fault taxonomy

Injection mechanisms below use only local tooling and never wall-clock timing: injected exception,
sentinel/barrier file, environment switch, malformed on-disk state, or process termination gated on a
**declared barrier handshake** (never "kill after N seconds"). The last column names the evidence class
of the *proving* observable per AGENTS.md #6; `NOT_OBSERVED` is an availability status and appears only
as a status marker, never as a class.

| Class | Injection point (exact boundary) | Deterministic injection mechanism | Expected contract-compliant observable | Observable that PROVES correct recovery | Observable indicating silent corruption / false success | Evidence class |
| --- | --- | --- | --- | --- | --- | --- |
| **(a)** Interruption before stage start | `cli.py:224-236`: between manifest load and the stage-order gate decision; and `run_state.py:70-73` for the blocked case. | Fixture run dir whose `stage_transitions` omit the immediate predecessor's `SUCCEEDED` row (no exception needed). | Exit `20`, stdout JSON with `status=BLOCKED_PREREQUISITE`, `reason=STAGE_PREDECESSOR` or `STAGE_HISTORY`; manifest bytes unchanged. | Manifest byte-identical before/after; no new `attempts`, `stage_transitions`, or ledger events. | Exit `0`/`NOT_OBSERVED`-with-side-effect, or any appended transition row for a stage that never ran. | MEASURED (exit code + byte comparison) |
| **(b)** Interruption during an attempt | The three real in-process side-effect boundaries only: `_atomic_publish` (`cli.py:28-49`), the `repeat` single-file publish (`cli.py:192-201`), and `preflight` attestation binding (`cli.py:52-91`). | External shim on `PYTHONPATH` (e.g. `sitecustomize`-style module) that raises a sentinel exception at the *Nth* `os.replace` / `os.fsync` call; **or** malformed-input state that makes the call raise natively (see (c)). No Gate-0 source edit. | Exit `20`; the paired artifacts are either both-old or restored; the run dir is parseable by `_load_json`. | Both `run_manifest.json` and `runtime_and_failure_ledger.json` parse and pass `validate_artifact_set`; no temp file survives. | A parseable manifest paired with a stale ledger, or exit `0` while one of the pair was never replaced. | MEASURED (exit code, file digest, schema validation) |
| **(c)** Failure after partial artifact creation | `_atomic_publish`: between `os.replace(temp_manifest, …)` (`cli.py:40`) and `os.replace(temp_ledger, …)` (`cli.py:41`); and `repeat`: between temp write + `fsync` and `os.replace` (`cli.py:193-198`). | Two declared sub-modes. **C1 (live):** shim raises after the first `os.replace` (hard-stop verified by barrier handshake). **C2 (offline synthesis):** copy a recorded run dir and truncate it at the declared barrier state — this reproduces the *state*, not the interruption. | C1: manifest advanced, ledger not; C2: same shape from fixture. Either way the pair is detectably inconsistent and no code path may claim success. | The inconsistency is *detected* (validator `_fail`, or `_load_json` raising `MALFORMED_MANIFEST` → exit `20`), not silently accepted. | Exit `0` with a manifest/ledger pair whose digests disagree; a partially written JSON that still parses (truncation inside a string value). | MEASURED (pair digest comparison; validator verdict) |
| **(d)** Retry of a failed logical job | `run_state.py:70-71` (`STAGE_REENTRY`) reached from `cli.py:230-236`. | Fixture manifest containing a `FAILED` terminal row for stage `S` plus a `SUCCEEDED` row for `STAGE_PREDECESSOR[S]`; then invoke `S` again. | Exit `20`, `reason=STAGE_REENTRY`, `predecessor` reported. **Retry inside the same `run_id` is not reachable** (§3.1). | The block is explicit and names the rule; the `FAILED` row is preserved (failure-as-output) rather than rewritten. | A second terminal row appearing for `S` in one run; or a `FAILED` row disappearing after re-invocation. | MEASURED (exit + reason + row count) |
| **(e)** Repeated submission of the same idempotency key | `repeat`: duplicate-comparison early return (`cli.py:157-165`). Non-`repeat` stages: `stage_order_decision` at `cli.py:230`. | Invoke the identical CLI argv twice against the same fixture run dir, in two fresh processes. | `repeat`: exit `0`, `status=EQUAL`, **no** new `attempts`/`stage_transitions`/`repeat_comparisons`. Stage: exit `20` blocked, **no** mutation. | Post-second-call manifest digest equals post-first-call digest (true idempotency, not duplication). | A second comparison row, a second transition pair, or a second attempt for identical inputs — duplicate work by §1.9. | MEASURED + MATCHED (equal-digest comparison) |
| **(f)** Reconstruction of current state after restart | `stage_order_decision` is a pure function of `manifest["stage_transitions"]`; restart = new process reading the same bytes. | Read-only: launch a fresh interpreter and re-evaluate the decision for all ten stages against a fixture manifold; also re-run `repeat` in a fresh process. | Identical decision vector (allowed/reason) in both processes; `repeat` returns `EQUAL`. | Decision vectors are byte-equal across processes; the projection is a function of retained records only. | Any decision that differs across processes for unchanged bytes (undeclared nondeterminism). | MATCHED (two-observation comparison, known uncertainty) |
| **(g)** Missing / incomplete disposable projection | `repeat`: `manifest.get("repeat_comparisons", [])` (`cli.py:153`) and the closed-set check at `cli.py:156-159`. | Synthesize a manifest with `repeat_comparisons` absent, non-list, or partial-record; and separately, delete a non-identity runtime observation such as `runtime.timing_ms`. | Absent/non-list/partial → exit `20`. Deleting a runtime-only field → `repeat_projection` (`repeat.py:25-34`) still compares `EQUAL`. | Exit `20` for structural loss; `EQUAL` proves the projection is genuinely disposable for identity. | `EQUAL` returned while `repeat_comparisons` is malformed — a false success on a damaged projection. | MEASURED (exit) + MATCHED (equality after projection) |
| **(h)** Interrupted recovery itself | Two real recovery paths: the `except OSError` restore at `cli.py:42-49`, and the non-advancing `CLEANUP_PENDING` branch at `failure.py:32-34`. | Make the restore target unusable deterministically: `manifest_path` is a directory, or the ledger replace target is a directory named `runtime_and_failure_ledger.json`. Then run `preflight`. | Exit `20`; `manifest_path.write_bytes(...)` (`cli.py:46`) raises, is swallowed by `except OSError: pass` (`:47-48`), and the original `OSError` re-raises. | The recovery failure is *visible* as a non-zero exit and an unparseable/absent manifest, never as an accepted state. | A run dir left in a state that a later invocation accepts as valid; a recovery receipt claiming success while the pair is inconsistent. | MEASURED (exit + post-state parseability) |
| **(i)** *Added* — manifest corrupted/truncated at rest | `_load_json` (`cli.py:18-25`) and the malformed-manifest branch (`run_state.py:40-45`, `:50-61`). | Write truncated JSON, a non-object root, a missing `run_id`/`stage_transitions`, a duplicate `transition_id`, a foreign `run_id` row, or an unknown `to_status`. | Exit `20` (or `40` for an unknown stage, `cli.py:231-232`) with a categorical reason; never a partial acceptance. | Every corruption variant is rejected, and rejection is monotone: no variant yields `allowed=True`. | A malformed row being skipped and the surviving rows still yielding `allowed=True` on a damaged manifest. | MEASURED (exit + reason) |
| **(j)** *Added* — invalidation/quarantine after a successful attempt | `failure.invalidation_event` (`failure.py:97`), `rollback_status` (`:27`), `rollback_event` (`:103`); ledger `event_type` enum includes `INVALIDATION`/`ROLLBACK`/`TOMBSTONE`. | Pure-callable injection: construct the event sequence `AVAILABLE→QUARANTINED→CLEANUP_PENDING→{CLEANED|TOMBSTONED}` and the illegal-skip variants. | Legal chains advance exactly one step; illegal skips raise `ValueError("illegal rollback transition")`; `membership_digest` is sorted/closed and rejects duplicates. | Illegal transitions are rejected and a failed cleanup leaves `CLEANUP_PENDING` (no false terminal state). | A success-terminal or `CLEANED` state reached without the legal chain; a tombstone exposing raw media or a path locator. | MEASURED (callable verdict) + EDITORIAL_INFERENCE only for any "design deficient" conclusion |
| **(k)** *Added* — frozen-identity drift between observations | `repeat.frozen_input_digest` (`repeat.py:70`) and the binding checks at `cli.py:137-152`. | Mutate one frozen field (`source_revision_ids`, `sample_manifest_digest`, `representation_digests`, `ranking_digest`, `metrics_digest`, `config_digest`) or supply a mismatched `mode`, then replay. | Exit `20`: `frozen_input_digest(mode, manifest)` no longer equals the supplied and stored digests. | Drift is *detected*; no comparison row is written for a drifted input. | An `EQUAL` verdict computed across drifted inputs — a false success that would let an identity change pass as a replay. | MEASURED (exit) + MATCHED (digest comparison) |
| **(l)** *Added* — concurrent duplicate writer on one `run_id` | No lock exists; `resource-policy-v2.yaml` fixes `same_gate_simultaneous_writer_controllers: 1`. | Out of envelope: two simultaneous CLI processes on one run dir would be required. | Not applicable under current policy. | **Not testable.** | Two interleaved `os.replace` sequences could produce a lost update; unobserved and untested. | NOT_OBSERVED (status) — see §3.5 |

**Notes on the taxonomy.** (i)–(k) are added because each is a real failure family present in Gate-0 code
with real decision logic, yet none is covered by (a)–(h): (i) is corruption delivered by the filesystem
rather than by a stage, (j) is post-success invalidation with its own state machine, and (k) is identity
drift that would poison every digest-bound comparison. (l) is listed for completeness and explicitly
**not** to be used as evidence for a lease or writer-arbitration mechanism (prohibited, and D22/D23).

---

## 3. Structural survivability analysis

Question: which classes can be exercised **against the current Gate-0 code path without modifying Gate-0
source**, and which need Gate-2-owned scaffolding or are structurally unreachable today?

| Class | Exercisable today, no source edit? | Basis |
| --- | --- | --- |
| (a) before stage start | **YES** | Entirely manifest-fixture driven; the block happens before any stage body (`cli.py:224-236`). |
| (b) during an attempt | **NO — needs external shim** | No non-`repeat` stage body executes via the CLI; the only in-process side effects are in `_atomic_publish`, the repeat publish, and preflight binding. Injecting inside them requires a `PYTHONPATH` shim or barrier-gated termination. |
| (c) after partial artifact creation | **PARTIAL** | Live injection needs the same shim (C1). The *resulting state* can be reproduced offline by state synthesis (C2), which tests recovery-from-state but is not fault injection. |
| (d) retry of a failed logical job | **NO — structurally blocked** | `run_state.py:70-71` returns `STAGE_REENTRY` for any terminal row of that stage; see §3.1. |
| (e) repeated same idempotency key | **YES** | Two fresh CLI processes; `repeat` has an explicit duplicate-comparison early return (`cli.py:157-165`). |
| (f) reconstruction after restart | **YES (read-only half)** | `stage_order_decision` is pure over `stage_transitions`; a fresh process reproduces the decision vector. |
| (g) missing/incomplete projection | **PARTIAL** | Structural-loss detection is testable; genuine *rebuild* has no entrypoint (§3.4). |
| (h) interrupted recovery | **YES** | Deterministic filesystem state injection (make the restore target a directory) drives the `cli.py:42-49` handler. |
| (i) corrupted manifest at rest | **YES** | `_load_json` + `stage_order_decision` malformed branches are fully reachable from fixtures. |
| (j) post-success invalidation | **YES (callable level only)** | `failure.py` functions are pure and importable; no runtime trigger exists. |
| (k) frozen-identity drift | **YES** | `repeat` CLI binding checks are reachable from fixtures. |
| (l) concurrent writer | **NO — out of envelope** | Single-writer policy; no lock exists to test. |

### 3.1 Class (d): can a failed stage be retried as a new attempt in the same `run_id`?

**No. Clean negative result, verified in two places.**

1. `stage_order_decision` blocks on *any* terminal row for the stage, independent of `attempt_id`:
   `if any(row["stage"] == stage and row["to_status"] in _TERMINAL_STATUSES for row in parsed):
   return _blocked(..., "STAGE_REENTRY")` (`run_state.py:70-71`). `_TERMINAL_STATUSES` includes
   `FAILED`, `PARTIAL`, `BLOCKED`, and `CANCELLED` (`run_state.py:11`). The rule is keyed on the
   **stage**, not on the attempt, so a brand-new `attempt_id` with a valid `retry_of` link changes
   nothing: the gate refuses before the stage is invoked (`cli.py:233-236`, exit `20`).
2. `prepare` is stricter still: any non-empty valid history yields `STAGE_HISTORY` (`run_state.py:64-68`),
   so even the run-init stage cannot be re-entered to bootstrap a retry.

The retry *contract* nevertheless exists in code: `AttemptRecord.create(..., retry_of=...)` records the
link and `repeat.can_retry` (`repeat.py:21`) is a satisfiable predicate — but it is a pure function with
**no production caller**. `grep` over `src/` finds `can_retry` used only by
`tests/gate0/unit/test_failure_retention.py`. So the observable status of class (d) is:
*representable as a record, unreachable as an operation.*

Consequences for Gate-2:
- **The only same-`run_id` re-execution path that the code actually permits is resume after an
  interruption that left no terminal row.** A stage with only a `RUNNING` row is *not* blocked by
  `STAGE_REENTRY` (line 70 filters on terminal statuses only), so re-invocation is allowed once the
  predecessor has `SUCCEEDED`. Gate-0's crash semantics are therefore **resume-not-retry**.
- Because a recorded `FAILED` row is terminal and blocks re-entry, and because D29 requires failures to
  be preserved as outputs, a *recorded* transient failure permanently blocks its stage inside that run
  while an *unrecorded* interruption is recoverable. That inversion is the sharpest reliability
  question this lane found, and it is a **semantics** question, not a scale question — it must not be
  cited as D23 evidence for a new mechanism.
- The frozen contract row for *Stage attempt* states "Retries are new attempts." This lane observes a
  divergence between that statement and the implemented `STAGE_REENTRY` rule. Per the envelope, this
  memo does **not** propose changing `CANONICAL_CONTRACTS.md`; it records the divergence so the Gate-2
  owner can state which reading governs and capture it as a Gate-2 semantics decision.
- Because `can_retry` also requires `run_id` equality, a retry cannot be moved to a fresh `run_id` to
  escape `STAGE_REENTRY` either — `can_retry` would then return `False`. There is currently no
  contract-satisfying route to a second attempt of a failed logical job.
- `error_class="TRANSIENT_IO"` is the sole retryable class, and **no production code produces it**
  (`grep`: only the unit test). Retryability classification is therefore also `NOT_OBSERVED` at runtime.

### 3.2 What "duplicate work" can actually look like in Gate-0

`attempt_id` is seeded by `{key, retry_of}` (`failure.py:67`), so two attempts of one logical job always
differ in id while sharing `idempotency_key` — duplicates are *detectable* by key equality. But
`StageLifecycle.advance` de-duplicates only on `(run_id, attempt_id, stage)` (`lifecycle.py:57-58`), not
on the logical key, and no persisted enforcer of key-uniqueness exists. Combined with §3.1, a
`SUCCEEDED` duplicate cannot arise through the CLI today; it could only arrive as synthesized state, in
which case the honest verdict is *detected-by-inspection, not prevented-by-design*.

### 3.3 Where recovery receipts actually live (class (h) detail)

`_atomic_publish` reads `original_manifest` **and** `original_ledger` (`cli.py:30-31`) but the `except`
branch restores **only** the manifest, via a non-atomic `manifest_path.write_bytes(...)` (`cli.py:46`);
`original_ledger` is read and never used. Two consequences:
- the ledger needs no restore (it is replaced second, so a first-replace failure leaves it original);
- the *restore itself is not atomic* — a second interruption during `write_bytes` can leave a truncated
  manifest, i.e. an interrupted recovery producing corrupted state. This is the precise (h) target and
  is reachable deterministically without editing Gate-0 source.

### 3.4 The projection question (class (g) and §1.13)

Gate-0 keeps `stage_transitions`, `attempts`, `artifact_envelopes`, and `repeat_comparisons` **inside the
same `run_manifest.json`** that the contract calls the record surface. There is no `rebuild` command, no
append-only event log, and no secondary projection store. So:
- the *filtering* predicate of rebuildability is demonstrated (`repeat_projection` drops
  `runtime|host|rss|timing|timing_ms|thermal|temperature`, `repeat.py:25`, and
  `test_repeat_projection_ignores_runtime_observations_but_keeps_identity` exercises it);
- the *reconstruction* predicate — regenerate the view from retained records by a deterministic recipe
  — has **no Gate-0 entrypoint** and is `NOT_OBSERVED`. Deleting the "projection" here means deleting
  records, which degenerates class (g) into a manifest-corruption test (class (i)). Reported honestly:
  class (g) is only partially meaningful against Gate-0.

### 3.5 Negative results to record rather than paper over

- No stage body is executable from the CLI for `prepare, inventory, split, label, extract, embed, rank,
  evaluate, report` — all return `NOT_OBSERVED`/`20` by design (`cli.py:241-242`). Fault injection for
  those stages cannot be "live" today.
- The `repeat` path is the only fully executable, artifact-mutating Gate-0 operation reachable from the
  CLI (`cli.py:114-204`), and it requires `manifest["status"] == "REPORTED"` plus a pre-bound
  `frozen_input_digest`.
- `preflight` is the only stage with a runtime binding path (`_preflight_binding`), and it depends on
  `GATE0_SANDBOX_ATTESTATION_JSON` plus `GATE0_CHILD_NETWORK_SENTINEL=1`; without them it returns
  `BLOCKED_PREREQUISITE` (`cli.py:62-63`, `:91`). Fault cells touching (b)/(c)/(h) must therefore be
  labelled *harness-scoped synthetic*: the shim changes the runtime, so the evidence is not a Gate-0
  native runtime observation even though no Gate-0 file was edited.

---

## 4. Determinism requirements for the fault-injection harness

Rules a Gate-2 fault harness must satisfy to be reproducible. These are harness rules only.

| # | Rule | Required artefact / check |
| --- | --- | --- |
| D1 | **Declared barriers only.** Every injection names one exact boundary: file, symbol, and the ordinal occurrence of the intercepted operation. | Barrier register row: `{cell_id, file, symbol, ordinal, sub-mode C1/C2}`. |
| D2 | **No wall-clock dependence.** No `sleep`, no elapsed-time timeout, no `SIGALRM`, no "kill after N seconds", no thread races. | Harness source audit: absence of `sleep`/`alarm`/`timeout`; termination only via injected exception or barrier handshake. |
| D3 | **Barrier handshake for any process termination.** A kill is legal only after the harness process has recorded that the barrier was reached (sentinel file + second process read). | Two-phase sentinel file with recorded digest; kill decision reads the sentinel, not a clock. |
| D4 | **Seeded inputs.** All fixtures generated from an explicitly recorded seed; generator identity and output digest recorded. No `random` without a fixed seed, no `datetime.now()`, no PID/temp-name entropy in compared fields. | Fixture manifest: `{seed, generator_digest, fixture_digest}`. |
| D5 | **Frozen time.** Every `now` argument is pinned to a literal. `report.render_gate_decision` uses `datetime.now(timezone.utc)` (`report.py:60`), so any cell touching it must pass `decided_at` explicitly. | Recorded literal timestamps; `datetime.now` absent from compared surfaces. |
| D6 | **Frozen config digest.** Each cell records `config_digest`, `dependency_lock_digest`, `tool_environment_digest`, and `PYTHONHASHSEED=0` / `PYTHONDONTWRITEBYTECODE=1`. Any harness change altering effective config bumps the digest and invalidates cross-cell comparability. | Cell record digest binding; digest-diff report between cells. |
| D7 | **Declared repetition count with variance reporting.** Propose `R=3` for state/projection cells and `R=1` for pure-predicate cells; report the per-cell outcome vector in full. | Variance table: exit codes, statuses, and post-state digests per repetition; `σ > 0` ⇒ verdict `NOT_REPRODUCIBLE`, never averaged away. |
| D8 | **Byte-level post-state comparison.** Compare `run_manifest.json`, `runtime_and_failure_ledger.json`, and directory listings by digest, not by semantic inspection. | Before/after digest pairs and sorted file listings. |
| D9 | **One cell = one fresh fixture copy.** A cell that mutates its fixture is invalid; the fixture digest is recorded pre-cell. | Cell isolation record. |
| D10 | **Closed evidence chain per cell.** `{cell_id, class, fixture_digest, barrier, seed, config_digest, repetition, exit_code, stdout, post_state_digest, evidence_class}` with the cell's own record digest. | Cell receipt; missing field ⇒ cell `INVALID_PROTOCOL`. |
| D11 | **No new mechanism is on trial.** Cells assert only observable behaviour of the *existing* design. A cell may not be scored as "needs a durable queue/lease/scheduler." | Verdict schema restricted to `HELD | VIOLATED | UNREACHABLE | NOT_OBSERVED`. |
| D12 | **Honest unreachability.** Cells for classes (b)/(c-live)/(d)/(g-rebuild)/(l) must be recorded as `UNREACHABLE` with the structural reason, not silently dropped and not scored as passing. | Unreachability register keyed to §3 rows. |

---

## 5. NOT_OBSERVED list (real failure behaviour with no runtime evidence)

- Execution of any stage body `prepare → report` through the CLI: every such invocation returns
  `NOT_OBSERVED`/exit `20` (`cli.py:241-242`); the stage modules are library seams exercised only by tests.
- Any real crash, `SIGKILL`, power-loss, or fsync-loss behaviour of any Gate-0 stage or of
  `_atomic_publish`/the `repeat` publish.
- Any real artifact being partially created, and therefore any real orphan or inconsistent artifact.
- Real throughput, latency, memory, thermal, or contention behaviour; no capacity measurement of any kind.
- Real media decode / FFmpeg / sampler behaviour and the ArtifactSet of a real partial extraction.
- Model or provider inference failure modes, and the production existence of `TRANSIENT_IO` (the literal
  appears only in a unit test).
- Runtime-triggered invalidation, quarantine, rollback, or tombstone creation; only pure callables exist.
- Rebuild of current state from retained records by a declared recipe; no `rebuild` entrypoint exists.
- Durable append-only logging and any recovery that reads one.
- Recovery under a second concurrent recovery, and any two-writer interaction on one `run_id`.
- Host sandbox/network enforcement at runtime: `bwrap`/`python3.11` are absent in this environment, and
  the Gate-0 receipt already records host enforcement as `NOT_OBSERVED`
  (`docs/gate0/implementation-receipt.md:28,34,62,91-94`).
- Whether any class above can produce *silent* corruption in a real run; every corruption observable in
  §2 is currently argued from code structure, not from observed runtime behaviour.
- Whether the (§3.1) recorded-failure deadlock and the contract's "retries are new attempts" statement
  are intended to differ; no owner decision is on record.
