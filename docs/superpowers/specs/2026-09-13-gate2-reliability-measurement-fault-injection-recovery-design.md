# Gate 2 — Reliability / Scale

## G2-WP1 — Measurement, Failure-Injection, Recovery & Mechanism-Selection Design

**Status:** `USER_APPROVED_ARCHITECTURE` — owner-approved at the architecture-review gate.
**Approval date:** 2026-09-13
**Approving authority:** explicit owner authorization — Gate-2 G2-WP1 architecture-review disposition
**Prior reviewed design blob:** `3acc03faafa86b02ca4a977c3abf8e0a85d0bd0d`
**Constrained erratum scope applied to that blob:** `REG-5`, `PRE-1`, `NIT-1`, `NIT-2` (see §21.1)
**Gate:** Gate 2 only. This document advances no other gate.
**Work package:** G2-WP1 (design/architecture package — not infrastructure implementation)
**Author:** DeepSeek Harness Gate-2 root controller (controller / scheduler / integrator / verifier)

| Approval field | Value |
| --- | --- |
| Approved architecture dispositions | `AR-1` … `AR-6` (§21.2) |
| Current maturity | `M1_CONTRACTED` |
| Pre-deficit maturity ceiling | `M3_SYNTHETIC_READY` |
| Implementation authorization | **NOT GRANTED** |
| Mechanism justification | **none** — all nine mechanisms remain NOT justified |
| Shared contract | consumed, never modified (`c0b665d7…`) |

> **`OWNER_ARCHITECTURE_APPROVAL` is not `INDEPENDENT_CERTIFICATION_HISTORY`.** The owner approval
> resolves the architecture-review gate for this design. It does **not** rewrite the historical
> certification record, and this revision has **not** undergone another independent certification
> generation. The independent certification history stands exactly as recorded in §20; the
> residual defects that history identified are closed by the owner-directed erratum in §21.1,
> which is an owner-authorized correction, not a certification.

> This design concludes that **no reliability or scale mechanism is justified today**, and it
> deliberately provides no mechanism recommendation. Its subject is the *measurement and
> decision apparatus*, not any Redis/Kafka/vector-service/queue/scheduler/lease/cache/Drive/proxy
> mechanism. Any reader who extracts a mechanism recommendation from this document has
> misread it.

---

## 0. Authority envelope (verified this run, not inherited from prose)

| Item | Value | Verification |
| --- | --- | --- |
| Canonical authority `origin/main` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | `git fetch --prune origin`; `git rev-parse origin/main` |
| Gate-2 controller branch | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| CONTROLLER_START_SHA | `89ae0cf5c1feaaecc7b59434860d7f6f6e11f460` | `git rev-parse HEAD`; equals `origin/controller/gate2/portfolio-v1` |
| GATE_EXECUTION_BASE_SHA | `2d9981c1de62b77df6b095aadbc72439a86356a3` | `git merge-base HEAD origin/main` |
| Shared-contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | blob hash identical at controller HEAD and `origin/main` |
| Starting maturity | `M1_CONTRACTED` | `docs/gates/gate2/COORDINATOR_STATE.md` |
| Reliability/scale deficit | `NOT_OBSERVED` | `docs/gates/gate2/COORDINATOR_STATE.md` |

**Envelope hazard (recorded, not repaired).** `89ae0cf5…` is **not** an ancestor of
`b7ded2ee…`: the controller branch carries 2 commits absent from `origin/main`, and
`origin/main` carries 10 absent from the controller branch. Consequently the Gate-2 worktree
has **no `docs/portfolio/` directory**, and its `docs/superpowers/` tree does not contain the
executor amendment — the resource policy and the executor amendment this Gate must obey exist
only on `origin/main`. A protocol that reads concurrency or lease limits from a worktree path
reads nothing and silently loses `max_concurrent_without_new_measurement: 1`.

> **Binding rule G2-A1.** Every Gate-2 protocol, preregistration, and measurement artifact binds
> the resource policy by **exact blob digest**, never by worktree path and never by the moving ref
> `origin/main` alone. The relied-upon policy is
> `docs/portfolio/portfolio-v1/resource-policy-v2.yaml` at blob
> `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c`; the executor amendment is
> `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md` at blob
> `24b7e1cf3f75bae8428b420e01bd620a3c353686`. Gate-2 authority is read with
> `git show origin/main:<path>` and re-pinned by digest at each protocol freeze; the Gate-2 branch
> is never rebased or merged with canonical `main` merely to read authority.

### Evidence appendices (durable, committed with this design)

| Lane | Memo | Role |
| --- | --- | --- |
| A | `docs/agent-runs/run-20260913-gate2-wp1/lanes/A-contract-idempotency-facts.md` | Contract/idempotency factual audit + contradiction register C-1…C-11 |
| B | `docs/agent-runs/run-20260913-gate2-wp1/lanes/B-fault-recovery-semantics.md` | Fault taxonomy, recovery predicates, survivability |
| C | `docs/agent-runs/run-20260913-gate2-wp1/lanes/C-capacity-measurement-protocol.md` | Measurement variables, workload dimensions, reproducibility |
| D | `docs/agent-runs/run-20260913-gate2-wp1/lanes/D-evidence-to-mechanism-decision-rules.md` | Preregistered decision procedure, deficit classes, exit criteria |
| E | `docs/agent-runs/run-20260913-gate2-wp1/lanes/E-mechanism-selection-red-team.md` | Adversarial review, rigged-baseline guards, over-claim register |
| — | `docs/agent-runs/run-20260913-gate2-wp1/ledger.md` | Run ledger, preflight, dispositions (controller-owned) |

Lane memos are **candidate evidence**. Findings were checked against the bytes **where the
controller records doing so**; §18.1 states precisely what was and was not re-verified, including
one promoted claim that was **not** independently re-verified before the first commit (the
placeholder-digest count, corrected during certification).

### Process note — Superpowers brainstorming

The Superpowers `brainstorming` workflow was consulted. Its default ordering is
*present design → obtain approval → write spec*. The governing user instruction for this
package explicitly inverts that order: perform the Gate-2 design work, **persist and verify
it**, and stop for architecture approval. The explicit instruction controls. Its `HARD-GATE`
— no implementation before approval — is fully respected: this package writes a design
document, enters no implementation, and terminates at architecture review. The 12 required
questions in the governing instruction supply the requirements a brainstorming dialogue would
otherwise elicit, so no clarifying dialogue was needed. The step-7 self-review is performed
and recorded in §18.

---

## 1. Q1 — What exact Gate-2 decision is being tested?

**Decision:** *Given the simplest admissible configuration, an exact authorized workload, and
an exact deterministic fault/capacity protocol, is there a reproducible measured deficit that
the simplest configuration cannot adequately address — and if so, which single smallest
mechanism is the minimal addition that removes it?*

The decision has a **legitimate negative**: "no deficit observed → no mechanism justified."
That outcome is not a failure of the Gate and is not a reason to widen the workload.

Three things are **not** the decision, and asserting them from this document is an over-claim:

1. that any mechanism is needed;
2. that the simpler design is adequate (also unsupported — see Q8 and the over-claim register in §14);
3. that Gate 2 can be promoted.

**Today the decision is not yet live.** Its first input — a frozen, exact, authorized workload
measuring a *complete executable* simple configuration — does not exist (§2). The deficit
therefore remains `NOT_OBSERVED`.

---

## 2. Q2 — The smallest system that constitutes the baseline "simple implementation"

### 2.1 Baseline B0 — definition

**B0 (simplest admissible baseline configuration)** is defined as, and limited to:

- **one** operating-system process, driven by the local CLI;
- **one** `run_id`, one run directory at `<output_root>/<run_id>`;
- **one serial stage loop** in the declared fixed order
  `prepare → inventory → split → label → preflight → extract → embed → rank → evaluate → report`,
  with a read-only `repeat` replay afterwards;
- **local filesystem state only** — no service, no daemon, no broker;
- **two durable boundary artifacts** (`run_manifest.json`, `runtime_and_failure_ledger.json`)
  published by atomic rename;
- an **in-process stage-transition projection** recomputed from the persisted transition rows;
- **digest-bound, immutable attempt records** with an opaque attempt ID distinct from the
  logical idempotency key;
- **local-only, deny-by-default egress**;
- **concurrency = 1** heavy execution (the resource-policy ceiling);
- **no** durable queue, scheduler, lease, broker, cache service, durable log, vector service,
  proxy lifecycle service, Drive materializer, or distributed event infrastructure.

B0 is *not* a new system. It is the existing Gate-0 surface, and the repository confirms
`src/`, `schemas/`, `tests/`, `config/`, `requirements/` and `scripts/` are byte-identical
between controller HEAD and `origin/main` (`git diff --stat HEAD origin/main -- …` empty).

### 2.2 B0-READINESS — the blocking prerequisite

**B0 is contractually complete and synthetically verified, but it is not executable
end-to-end.** Observed by reading bytes:

| Observation | Evidence |
| --- | --- |
| Every *admitted* non-`repeat`, non-`preflight` stage emits `{"status":"NOT_OBSERVED"}` and exits `20`; no stage body runs | `src/gate0/cli.py:241-242` |
| A stage whose predecessor chain is unsatisfied is refused **earlier**, with `{"status":"BLOCKED_PREREQUISITE","reason":"STAGE_PREDECESSOR"}` and exit `20` | `src/gate0/cli.py:230-236`, `src/gate0/run_state.py:72-73`; independently re-observed this run on a fixture with `prepare:SUCCEEDED` only, invoking `embed` |
| For `prepare`, the CLI never loads the manifest, so no ordering guard applies and a corrupt or truncated manifest is **not** rejected at that boundary | `src/gate0/cli.py:223-228`; independently re-observed this run with a truncated manifest and with an existing `prepare:SUCCEEDED` row |
| `preflight` requires a sandbox attestation envelope plus a child-network sentinel, else `BLOCKED_PREREQUISITE` | `src/gate0/cli.py:52-91` |
| `repeat` is the only fully executable artifact-mutating path, and it requires a `REPORTED` run manifest with pre-bound frozen input digests | `src/gate0/cli.py:114-204` |
| The Gate-0 receipt records real runtime execution, host enforcement, model feasibility and archive execution as `NOT_OBSERVED` | `origin/main:docs/gate0/implementation-receipt.md` |

> **Binding rule G2-A2.** A capacity or fault test may **not** be run against a stub. Timing a
> `NOT_OBSERVED` stage measures absence of implementation, not architectural deficiency, and
> any "deficit" so produced is fabricated. A complete simplest honest end-to-end serial
> implementation with its own receipt is a **precondition** of every capacity test
> (red-team guard R10).

This is a parked dependency cone, not a Gate-2 implementation task: producing that baseline is
Gate-0-owned work, and Gate 2 may not commission or perform it (§15, DEP-1).

### 2.3 Where the frozen identity surface is incomplete

The frozen Gate-0 identity surface cannot carry a capacity measurement as-is:

- `config/gate0/default.json` declares **no** `seed`, `concurrency`, `repetition`, `warm`,
  `cold`, `timeout`, or `deadline` field; `schemas/gate0/run_manifest.json` likewise carries no
  seed/concurrency/repetition/elapsed field. Gate-2 additions must be a **separate Gate-2
  measurement manifest** digested with the same `canonical_json_bytes` rule — never by editing
  the frozen Gate-0 config.
- `src/gate0/repeat.py:25` defines `_RUNTIME_ONLY = {runtime, host, rss, timing, timing_ms,
  thermal, temperature}` and **strips these keys** before replay comparison. Timing, host and
  memory observations are therefore deliberately outside the replay-equality identity surface
  and must be persisted under their own declared `artifact_type` and `payload_digest` — never
  smuggled into a `repeat_comparisons` entry.
- **Six** digests in the frozen config are 64-zero placeholders
  (`corpus.source_manifest_digest`, `model.processor_digest`, `policy.egress_manifest_digest`,
  `sandbox.bwrap_digest`, `sandbox.interpreter_digest`, `blinding.blind_mapping_digest`).
  `sandbox.argv_digest` and `sandbox.mount_policy_digest` are **populated real digests**, not
  placeholders. A run over placeholder identity digests is a **template**, not a valid
  measurement.
  *(Correction record: the discovery-lane memo that this claim came from said "eight" and named
  two populated digests as placeholders. The controller re-counted the frozen config during the
  certification wave and corrected it; see §20.)*
- `$defs.at` is contracted only as `format: date-time`; sub-second precision is not contracted
  and must never be fabricated.
- The Gate-0 config's declared runtime (`/usr/bin/python3.11`, `3.11.9`) and sandbox
  (`/usr/bin/bwrap`) **do not exist on this host**; the verifier's printed
  `python_version=3.11.9` is read from the config, not from the executing interpreter. Runtime
  executable and OS identity must be captured separately.

---

## 3. Q3 — Logical job identity, attempt identity, retry, resume, restart, recovery, duplicate/incomplete work, rebuildable projection

Definitions are written to be **falsifiable**: each carries the exact predicate that must be
observed to conclude it holds. Authority status uses the contract audit (Lane A §A1):

- `CONTRACT_STATED_AND_IMPLEMENTED` — shared contract states it and Gate-0 implements it;
- `CONTRACT_STATED_NOT_IMPLEMENTED` — stated, not executable;
- `UNDER_DETERMINED` — the contract does not settle it;
- `ABSENT` — the contract does not define the term at all.

| # | Term | Definition | Deciding predicate (must be observed) | Authority status |
| --- | --- | --- | --- | --- |
| 1 | **Job** | A caller-declared bounded unit of pipeline work under exactly one `run_id` with one frozen input/config envelope, aimed at one terminal run status. | A run directory exists at `<output_root>/<run_id>` and `run_manifest.json` parses with `run_id` equal to the directory name. | `UNDER_DETERMINED` |
| 2 | **Logical job identity** | The dependency-free identity of the *work*, independent of which attempt performed it: `(run_id, stage, input_digest, config_digest, tool_environment_digest)`. | Recomputing the key over an attempt's five recorded digests reproduces its recorded `idempotency_key` byte-for-byte. Two attempts with equal keys are the same logical job. | `UNDER_DETERMINED` |
| 3 | **Attempt identity** | The identity of one *execution* of a logical job; opaque; distinct from the logical key and from content digests. | An `attempt_id` exists and two attempts of one logical job share an `idempotency_key` while differing in `attempt_id`. | `CONTRACT_STATED_AND_IMPLEMENTED` (persistence gap — see §15 DEP-3) |
| 4 | **Retry** | A **new** attempt for the same logical job, sealed, explicitly linked to the prior attempt, with unchanged input/config/tool/target digests and unchanged error class. | A retry-eligibility predicate evaluates `True`: prior attempt sealed, candidate `retry_of` equals the prior `attempt_id`, prior `retry_of` is null, error class is the single transient class, and all digests plus `run_id`/`stage` are equal. | `CONTRACT_STATED_NOT_IMPLEMENTED` for the invariant "retries are new attempts" (frozen contract §1). The additional bound "at most one retry per logical job (no chaining), unchanged means same input/config/tool/environment digests, target set, and error class" is stated in `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` and `docs/implementation-spec-v1.1.md` §6 — a **separate Gate-0 authority**, not the frozen contract blob |
| 5 | **Resume** | Continuing an interrupted job from persisted state **without** re-running stages that already hold a terminal `SUCCEEDED` row, when the predecessor chain admits the next stage. | The ordering decision for the intended next stage is `allowed=True`, with `SUCCEEDED` present for its predecessor and **no** terminal row for the stage itself. | `ABSENT` *(behaviour exists; term undefined)* |
| 6 | **Restart** | Re-execution of a job from an empty predecessor state — treating durable run state as absent. | The ordering **function** for the first stage returns `allowed=True`, which requires zero valid transition rows. *Caveat, measured this run:* the CLI never loads the manifest for the first stage, so this guard is **not applied at the CLI boundary** — a first-stage re-invocation returns `NOT_OBSERVED`/`20` rather than `BLOCKED_PREREQUISITE`/`STAGE_HISTORY`. The predicate is true of the function and false of the executable behaviour. | `ABSENT` |
| 7 | **Successful recovery** | The post-fault state is consistent, fully accounted for, and advanceable by a declared operation. | See §7 predicates R-1…R-6. | `ABSENT` |
| 8 | **Failed recovery** | The post-fault state cannot be advanced by any declared operation, or the available operations would silently accept an inconsistent state. | The intended stage is blocked (`STAGE_REENTRY` or `STAGE_PREDECESSOR`), **and** no retry-eligible attempt exists, **and** no declared restart path is available for the same `run_id`. | `ABSENT` |
| 9 | **Duplicate work** | The same logical job reaching a success-terminal state more than once, or the same bytes produced twice under different artifact identities for one target. | `count(distinct attempt_id where idempotency_key = k and stage_status ∈ {SUCCEEDED, PARTIAL}) ≥ 2` for some `k`; or two envelopes with distinct `artifact_id` but equal `payload_digest` at one `(stage, target)` join. | `UNDER_DETERMINED` |
| 10 | **Incomplete work** | Planned targets not accounted for by any terminal outcome class. | Target conservation holds (`planned == succeeded + failed + omitted + quarantined`) **and** `succeeded < planned`. Unaccounted residual is a distinct, worse condition: a conservation violation. | `UNDER_DETERMINED` |
| 11 | **Orphan artifact** | A durable file inside the run directory that no attempt claims and no envelope references. | `set(files) − set(referenced basenames) − {run_manifest.json, runtime_and_failure_ledger.json} ≠ ∅`. Expected orphan shapes are the declared temp prefixes `.manifest-`, `.ledger-`, `.repeat-`. | `ABSENT` |
| 12 | **Inconsistent artifact** | An artifact, or a manifest/ledger pair, failing a declared closed validation. | Any failure raised by the artifact-set validator, or a re-hashed byte digest differing from the recorded digest. | `ABSENT` |
| 13 | **Rebuildable projection** | A derived view whose every field is a deterministic function of retained immutable records, with no field originating outside its inputs. | A declared recipe applied twice to the same retained **eligible** inputs yields byte-identical output; and the projection's field set is a subset of the union of its input records' fields. "Eligible" is the contract's own qualifier: rebuildability holds only from retained eligible inputs and recipes, and policy expiry can make exact rebuildability unavailable. | `CONTRACT_STATED_NOT_IMPLEMENTED` |

**Governance note.** `resume`, `restart`, `successful recovery`, and `failed recovery` are
`ABSENT` from the shared contract; `logical job identity`, `duplicate work`, `incomplete work`
are `UNDER_DETERMINED`. This design supplies **Gate-2-scoped operational definitions** for
measurement purposes. It does **not** amend the shared contract, and these definitions must not
be cited as canonical outside Gate 2. Promoting any of them into the contract is
architecture-review territory (§17 AR-1).

---

## 4. Q4 — Deterministic failures the synthetic protocol must exercise

Injection uses only local tooling and **never wall-clock timing**: an injected exception, a
sentinel/barrier file, an environment switch, malformed on-disk state, or process termination
gated on a declared barrier handshake. "Kill after N seconds" is prohibited.

| Class | Injection point (exact boundary) | Deterministic mechanism | Proving observable | Silent-corruption signature | Reachable today? |
| --- | --- | --- | --- | --- | --- |
| **(a)** Interruption before stage start | Between manifest load and the ordering-gate decision | Fixture manifest omitting the predecessor's `SUCCEEDED` row — no exception needed | Exit `20`, `status=BLOCKED_PREREQUISITE`, reasoned; manifest bytes unchanged | Any appended transition for a stage that never ran | **YES** |
| **(b)** Interruption during an attempt | The only **CLI-reachable** in-process side-effect boundaries: the paired boundary publish, the `repeat` publish, the `preflight` binding. (Some stage modules also perform durable writes and are reachable from tests, though not from the CLI.) | External `PYTHONPATH` shim raising at the *N*th `os.replace`/`os.fsync`; or malformed input state | Exit `20`; paired artifacts both-old or restored; run dir parseable | Parseable manifest paired with a stale ledger; exit `0` while one of the pair was never replaced | Needs shim (harness-scoped synthetic) |
| **(c)** Failure after partial artifact creation | Between the two `os.replace` calls of the paired publish; and between temp write + `fsync` and the `repeat` replace | live-injection: shim raises after the first replace (barrier-verified). offline-synthesis: synthesize the resulting state by truncation | The inconsistency is *detected*, not silently accepted | Exit `0` with a manifest/ledger pair whose digests disagree | PARTIAL (live needs shim) |
| **(d)** Retry of a failed logical job | The ordering gate, reached from the CLI | Fixture with a `FAILED` terminal row for stage `S` plus `SUCCEEDED` for its predecessor; re-invoke `S` | Exit `20`, reason `STAGE_REENTRY`; the `FAILED` row is **preserved** | A second terminal row for `S` in one run, or a `FAILED` row disappearing | **NO — structurally blocked** (§15 DEP-2) |
| **(e)** Repeated submission of same idempotency key | `repeat` duplicate-comparison early return; non-`repeat` ordering gate | Invoke identical argv twice, two fresh processes | Exit `0`/`EQUAL` with **no** new attempts, transitions, or comparisons | A second comparison row or attempt pair for identical inputs | **YES** |
| **(f)** Reconstruction of current state after restart | The ordering projection is a pure function of persisted transition rows; restart = new process, same bytes | Fresh interpreter re-evaluating the decision for all stages; plus a fresh-process `repeat` | Identical decision vector across processes | Any decision differing across processes for unchanged bytes | **YES** |
| **(g)** Missing / incomplete disposable projection | The `repeat_comparisons` closed-set check; and deletion of a runtime-only observation | Synthesize absent/non-list/partial records; delete a non-identity runtime field | Exit `20` on structural loss; `EQUAL` after a runtime-only deletion | `EQUAL` returned while the comparison set is malformed | PARTIAL — genuine *rebuild* has no entrypoint (§15 DEP-4) |
| **(h)** Interrupted recovery itself | The `except OSError` restore path of the paired publish; and the non-advancing cleanup branch | Make the restore target unusable deterministically (restore target is a directory) | Exit `20`; the recovery failure is visible, never an accepted state | A run dir later accepted as valid while the pair is inconsistent | **YES** |
| **(i)** *Added* — manifest corrupted/truncated at rest | Manifest load and the malformed-manifest branches | Truncated JSON, non-object root, missing keys, duplicate transition id, foreign `run_id`, unknown status | Categorical rejection for every stage **after the first**; rejection is monotone there. The first stage is not gated on manifest validity at all (see §3 row 6 caveat) | A malformed row skipped while surviving rows still admit the stage | **YES** |
| **(j)** *Added* — invalidation/quarantine after a successful attempt | The invalidation/rollback/tombstone state machine | Pure-callable injection of legal chains and illegal-skip variants | Legal chains advance one step; illegal skips raise; failed cleanup does not reach a terminal state | A cleaned/tombstoned state reached without the legal chain; a tombstone exposing raw media | **YES** (callable level only) |
| **(k)** *Added* — frozen-identity drift between observations | The frozen-input binding checks | Mutate one frozen field or supply a mismatched mode, then replay | Exit `20`; no comparison row written for drifted input | An `EQUAL` verdict computed across drifted inputs | **YES** |
| **(l)** *Added* — concurrent duplicate writer on one `run_id` | No lock exists | Would require two simultaneous processes on one run dir | **Not testable** | Two interleaved publishes could lose an update; unobserved | **NO — out of envelope** |
| **(m)** *Added* — transition↔attempt referential divergence | The ordering gate versus the `attempts[]` record set | Fixture whose transition rows name an `attempt_id` that resolves to no `attempts[]` row (including an empty `attempts[]`) | The divergence is **detected** as a referential-integrity failure | The ordering gate admits work on a manifest that cannot be reconciled to any attempt — observed this run: `stage_order_decision("inventory", …)` returns `allowed=True` with `attempts: []`; no layer in `src/` or `scripts/` validates the foreign key | **YES — injectable, and currently undetected** |

**Class (l) is listed only for completeness.** It must **not** be used as evidence for a lease
or writer-arbitration mechanism; the portfolio already fixes one writer per Gate branch and one
heavy execution without new measurement. An unobserved hazard is not a measured deficit.

**Added classes (i)–(m)** are included because each is a real failure family with real decision
logic in the frozen code — at-rest corruption, post-success invalidation, identity drift, and
transition↔attempt referential divergence — and none is covered by the eight originally named
candidate classes. Class (m) is the highest-severity addition: it is injectable today and is
currently undetected by any layer, which matters because R-1/R-2 and retry eligibility all key
on `attempt_id` while the gate that admits work does not.

**Honest unreachability.** Classes (d), (g-rebuild) and (l) are **structurally unreachable** today
and must be recorded `UNREACHABLE` with their structural reason. Classes (b) and (c) live-injection are
**`NOT_YET_HARNESSED`** — reachable in principle via the declared `PYTHONPATH` shim, but no harness
exists yet; they must not be recorded as structurally excluded, and must never be scored as
passing. Neither state may be silently dropped.

---

## 5. Q5 — Required measurements

Rules that govern the whole table:

- **Measurements characterise; they never gate.** A result is a **distribution over declared
  repetitions** (`min`, `median`, `max`, repetition count, seed). A single-run number is a
  sample, not a result.
- **Production-derived** thresholds are forbidden in every Gate-2 protocol and report — no
  latency, throughput, memory, or cost target derived from production expectation, product
  requirement, vendor claim, public benchmark, or intuition. This is **not** a ban on
  preregistered experiment-local bounds: `I5`, `P5`, the §10.1 pass/fail limbs, `M2-1` and
  `M3-6` all *require* numeric bounds wherever a limb gates on a comparison. Such bounds must be declared experiment-local and
  reversible, must be frozen before the run that tests them, and must never be reused as,
  promoted to, or read as production targets.
- The Gate-0 diagnostic retrieval gates (20/24, 5/24, 3/6) are **retrieval-quality** thresholds
  and must never be reused, scaled, or reinterpreted as capacity thresholds.

| Variable | Unit | Method | Reliability |
| --- | --- | --- | --- |
| Exact workload/config identity | 64-hex digest per component + declared scalars | Config/dependency verifier; `git rev-parse`; `git hash-object`; `shasum -a 256`; canonical-JSON digest | `RELIABLY_MEASURABLE_NOW` |
| Completed / failed / partial attempt counts | attempts | Count `attempts[]` by `stage_status` (enum-closed, schema-required) | `RELIABLY_MEASURABLE_NOW` |
| Retries — count and linkage | attempts | Count attempts with non-null `retry_of`, and check the `retry_of` edge resolves to an existing attempt | `RELIABLY_MEASURABLE_NOW` |
| Retries — **legality** | legality boolean | Evaluate the retry-eligibility predicate per edge | `NOT_RELIABLY_MEASURABLE` — the predicate requires `target_set_digest` and `error_class`, and attempt serialization drops **both** (§15 DEP-3), so legality cannot be re-evaluated from persisted records |
| Duplicated work | duplicate attempts + keys | Group attempts by idempotency key with equal digests, subtract legal retry edges | `MEASURABLE_WITH_STATED_LIMITS` — identical-digest recomputation only; duplicated *effect* on outputs is invisible |
| Lost previously completed work | lost artifacts + ids | Diff successive artifact envelopes; cross-check retention class and cleanup action | `MEASURABLE_WITH_STATED_LIMITS` — needs a prior manifest; work never persisted as an envelope is invisible |
| Recovery outcome | categorical | Reconstruct per stage from transitions + attempts | `MEASURABLE_WITH_STATED_LIMITS` — a process dying before writing a transition leaves no trace |
| Recovery latency | seconds (wall) | Difference of recorded ISO-8601 timestamps | `NOT_RELIABLY_MEASURABLE` — structurally impossible, not merely limited: every attempt and transition timestamp in the frozen code is the constant default `1970-01-01T00:00:00Z` (`src/gate0/failure.py:57`, `src/gate0/stages/lifecycle.py:65`), and the `repeat` path calls the transition builder without a `now` (`src/gate0/cli.py:185-186`). Only report generation (and one validator policy-expiry comparison path) uses real time, and on a different artifact. See §5.1 item 5 |
| Total wall time | seconds | **External** time observation of the whole command is authoritative; manifest timestamps contribute only the constant epoch value and must not be substituted for it | `MEASURABLE_WITH_STATED_LIMITS` — observed BSD `time` reports `real` at 2-decimal resolution; the manifest side is `NOT_OBSERVED` as a clock |
| Throughput | units/second | Completed units ÷ wall time, **unit of work declared explicitly** | `MEASURABLE_WITH_STATED_LIMITS` — inherits both limits; comparison invalid unless the unit is identical |
| Peak memory | bytes (declared) | External time observation's max RSS; or post-`wait` child `ru_maxrss` | `MEASURABLE_WITH_STATED_LIMITS` — Darwin reports **bytes**, Linux **kilobytes**; unit must be declared per host; serial workload only |
| CPU consumption | seconds (CPU) | External time observation's user/sys; process usage timers | `MEASURABLE_WITH_STATED_LIMITS` — 2-decimal resolution; CPU *allocation* cannot be bound or verified on this host |
| Disk / temp growth and IO | bytes; block ops | `df -k` before/after; `du -sk`; block-IO counters | `MEASURABLE_WITH_STATED_LIMITS` — block counters commonly `0` on APFS; copy-on-write understates write amplification |
| Artifact volume | bytes; artifacts | Size + digest over the declared artifact filenames, corroborated by envelope digests | `RELIABLY_MEASURABLE_NOW` |
| Recomputation / rebuild cost | seconds wall, CPU, ratio | Run both replay modes under external timing, once per declared repetition | `MEASURABLE_WITH_STATED_LIMITS` — requires both modes executable under a **declared runtime identity** |
| Orphan / inconsistent artifact detection | violations + first failing path | Contract verifier closure checks (13-artifact closure) plus a filesystem sweep | `MEASURABLE_WITH_STATED_LIMITS` — the existing verifier covers only the artifact closure; stray temp files and caches are caught by no current check |
| Provenance completeness | fraction; missing-field list | Required-field/format check per record; foreign-key check of policy decisions | `MEASURABLE_WITH_STATED_LIMITS` — presence and format only; a syntactically complete record can name a policy decision that never existed |

### 5.1 Not reliably measurable here — stated as impossibility, not as a build request

1. **Aggregate peak memory / IO contention at concurrency > 1.** Portfolio policy caps heavy
   execution at 1; no per-run aggregate accounting surface is available under admitted
   concurrency > 1 on this host (macOS exposes no cgroup-equivalent per-run controller), and the
   declared sandbox is absent here. Per-process accounting (max RSS, CPU) *is* available and is
   used in §5; what is unavailable is the **aggregate** view across concurrent executions. *Would need:* an OS-level per-run accounting surface **plus** a declared
   measurement lease authorizing concurrency > 1. Absent both, contention is reported unmeasured.
2. **Host thermal / CPU-frequency effects on throughput.** No frequency or thermal telemetry is
   reachable unprivileged, and the contract treats thermal state as non-identity. *Would need:* a
   privileged telemetry surface, a declared non-interactive host state, and an agreed digest
   treatment.
3. **Work lost before any artifact is persisted.** Every observable trace is a persisted record;
   a process dying before writing one is invisible. *Would need:* an out-of-process append-only
   observer surviving the crash — which is exactly the durable-log/queue class this design does
   **not** adopt. The protocol therefore bounds its claim: it measures recovery of *persisted*
   failures and reports pre-persistence loss as `NOT_OBSERVED`.

4. **Retry legality from persisted records — NOT_RELIABLY_MEASURABLE.** The retry-eligibility
   predicate requires `target_set_digest` and `error_class`; attempt serialization drops both
   (§15 DEP-3), and there is no deserialization path. *Would need:* Gate-0 remediation so those
   fields survive persistence, or an architecture decision that their omission is intended.
5. **Recovery latency and manifest-derived wall time — NOT_RELIABLY_MEASURABLE.** Every attempt
   and transition timestamp in the frozen code is the constant epoch default; no clock is
   recorded on those records. *Would need:* a Gate-0 change that records real timestamps, or an
   accepted decision that recovery latency is measured only by external observation.

None of these five missing surfaces is authorized. They are recorded as limits, not requests.

---

## 6. Q6 — Synthetic workload dimensions variable without protected media

| Dimension | Deterministic generation | Deficiency it can expose | Cost |
| --- | --- | --- | --- |
| Job count | N synthetic jobs from a single recorded seed | Fixed per-run overhead vs. throughput trend | Light |
| Stage count | Subset/permutation of the fixed 10-stage order | Per-stage overhead accumulation | Light |
| Artifact size | Byte-size parameter per synthetic artifact | Storage growth, publish cost, IO | Light–moderate |
| Deterministic synthetic duration/complexity | Declared per-stage work units derived from the seed — **never** wall-clock sleeps | Compute-bound scaling | Moderate; still light |
| Injected failure position | Barrier ordinal from the barrier register | Recovery behaviour at exact boundaries | Light |
| Concurrency | **Fixed at 1** without new accepted measurement | Contention — `NOT_RELIABLY_MEASURABLE` here | n/a |

**Constraints on dimensions.** The workload generator, its parameters, the distribution it
represents, and the real-archive property each parameter stands for must be preregistered,
together with a declared scaling law. Parameters with no authorized-workload analogue are
forbidden. A workload whose shape could not occur under the authorized workload is a
rigged-baseline mode, not a test.

---

## 7. Q7 — What evidence proves restart/recovery correctness

Recovery is proven only when **all** of the following hold. Any single failure means recovery is
not proven, regardless of exit code.

| ID | Predicate |
| --- | --- |
| **R-1** | Exactly one terminal transition per `(run_id, attempt_id, stage)` — no duplicate terminal rows, no lost rows. |
| **R-2** | Every `SUCCEEDED` attempt's referenced artifacts exist and re-hash to their recorded digests, **or** are exactly rebuildable from retained eligible inputs and a declared recipe. |
| **R-3** | The fault itself is present as an **output row** (a failure/retry/invalidation event, or an explicit blocked reason) — never an absent row. |
| **R-4** | Target conservation holds exactly: `planned == succeeded + failed + omitted + quarantined`. |
| **R-5** | A fresh read-only replay returns `EQUAL`, and the ordering decision vector is byte-identical across independent processes for unchanged bytes. |
| **R-6** | Every retention/rollback transition taken is legal under the closed transition map; no state was reached by an illegal skip. |

**Silent-corruption signatures** — the observations that must be treated as *false success*
rather than as recovery: a terminal row appearing for a stage already terminal in that run; a
`FAILED` row disappearing after re-invocation; a parseable manifest paired with a stale ledger;
`EQUAL` returned while the comparison set is malformed; `EQUAL` computed across drifted frozen
inputs; a cleaned/tombstoned state reached without the legal chain; exit `0` while one of the
paired artifacts was never replaced.

**Two claims that must not be conflated.** `repeat` is a read-only equality comparison of a
*reported* run: it proves **determinism**, and it exercises no crash, no partial state, and no
restart. Recovery claims require the interruption experiments of §4. Citing replay equality as
recovery evidence is a rigged-baseline mode (guard R12).

---

## 8. Q8 — What is MEASURED versus architecture inference

The five canonical evidence classes remain `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`,
`AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. `NOT_OBSERVED` is an availability/status marker, never
a class. A review decision may accept an assertion for a named use but **does not promote its
class**.

**Controller-observed this run — `MEASURED` (of this host, this worktree, this turn):**

| Observed | Value |
| --- | --- |
| Executing interpreter | `Python 3.14.7` |
| Test framework in the declared lock | **Not installed** for that interpreter |
| Declared Gate-0 interpreter `/usr/bin/python3.11` | **ABSENT** |
| Declared Gate-0 sandbox `/usr/bin/bwrap` | **ABSENT** |
| `ffmpeg` / `ffprobe` | PRESENT |
| Host capacity | 15 CPUs; 25,769,803,776 bytes RAM |
| Volume | 926 GiB total, 444 GiB available |
| `src/`, `schemas/`, `tests/`, `config/`, `requirements/`, `scripts/` vs `origin/main` | byte-identical (empty diff) |
| Non-`repeat`/`preflight` stages | emit `NOT_OBSERVED`, exit `20` |

**Structural inference, not measurement** (falsifiable by executing the cited tests, which this
run did **not** run): the contradiction register C-1…C-11, the class-(d) deadlock, the
class-(g) degeneracy, and the class-(c)/(h) publish-window shapes. These are `EDITORIAL_INFERENCE`
derived from reading bytes — they are **not** `MEASURED` runtime behaviour.

**`NOT_OBSERVED` (availability status, no evidence class):** any reliability deficit; any scale
outcome; any real crash, partial artifact, orphan, or inconsistent artifact; real throughput,
latency, memory, or contention; real decode/FFmpeg behaviour; model/provider inference failure
modes; runtime-triggered invalidation/rollback/tombstone; rebuild of current state from retained
records by a declared recipe; host sandbox/network enforcement at runtime; whether any class
produces *silent* corruption in a real run; and whether the recorded-failure deadlock and the
contract's "retries are new attempts" statement are intended to differ (no owner decision on
record).

**Anti-inflation rules.** A design rationale is never `MEASURED`. A synthetic result is
`MEASURED` *of the sealed fixture set*, not of the archive; generalising it is a separate
unearned claim. A spec/verifier attestation of *config* identity is not a *runtime*
attestation. An unplanned observation (e.g. an accidental transport event) never becomes
evidence of a need.

---

## 9. Q9 — The exact preregistered condition permitting mechanism consideration

### 9.1 The governing chain, formalised

`simple configuration × exact authorized workload × exact deterministic fault/capacity protocol
→ reproducible measured deficit → causal deficit classification → smallest missing mechanism considered`

Every link is required. **Today the chain is broken at its first link**, because no frozen
authorized workload exists and B0 is not executable end-to-end.

### 9.2 Declared inputs — all digest-named before execution

| ID | Input |
| --- | --- |
| `I1` | Authorized workload identity: exact target-set digest, exact input revision set, declared population |
| `I2` | Simple configuration under test: config digest + tool/runtime/environment digest |
| `I3` | Deterministic fault/capacity protocol: exact injection points, parameters, seed, repetition count `N` |
| `I4` | Metric definitions: `metric_id`, `population_id`, `numerator`, `denominator`, `calculation_version` |
| `I5` | Preregistered numeric bounds (deficit, deadline, contention, amplification) |
| `I6` | Classification rule mapping a measurement pattern to exactly one deficit class |
| `I7` | Evidence-class declaration: exactly one canonical class per claim |
| `I8` | Run/attempt identity: `run_id`, idempotency key, `attempt_id`, `retry_of` |
| `I9` | Authority: a currently effective `ALLOW` policy decision per governed input |
| `I10` | Freeze record: a digest over `I1`–`I9`, recorded **before** the first attempt |

### 9.3 Required preconditions — failure blocks the *run*, not the conclusion

- `P1` The configuration under test is the **simplest admissible design** and contains none of
  the §10 mechanisms.
- `P2` The workload is exact, bounded, authorized; protected/archive media is out of bounds.
- `P3` The protocol is deterministic and repeatable: identical `I1`–`I5` yield an identical
  result digest.
- `P4` Every governed input has an `ALLOW` decision validated **at dispatch**, not at planning.
- `P5` All thresholds are numeric and frozen; never edited inside a run.
- `P6` The upstream dependency set is frozen (Gate-0 terminal state and any Gate-1
  representation/arm choice the workload depends on) — **currently unsatisfied** (§15 DEP-5/6).
- `P7` The measurement producer is a **deterministic tool**; no model or human judgment in the
  measurement path.
- `P8` Heavy-execution concurrency is within the resource-policy bound, so contention is not
  silently conflated with latency.

### 9.4 Ordered procedure

`S0` verify freeze digest and `P1`–`P8`; any unmet precondition halts at `BR-9` → `S1` execute the frozen protocol `N` times, recording
aborted attempts as outputs → `S2` admissibility (policy/identity) → `S3` protocol validity
(coverage, binding, evidence shape) → `S4` conservation and presence → `S5` evaluate the
preregistered rule → `S6` reproduce → `S7` causally classify, testing each class's *establishing*
**and** *false-suggestion* patterns → `S8` identify the smallest missing mechanism → `S9` emit a
machine-readable disposition.

### 9.5 Terminal branches — every branch is a legitimate result

| Branch | Meaning | Consequence |
| --- | --- | --- |
| `BR-1` `NO_DEFICIT_OBSERVED` | The simpler design met the preregistered bound | **No mechanism justified.** All mechanism branches close for this workload/protocol/config |
| `BR-2` `RUN_INVALID_POLICY_OR_IDENTITY` | Policy/identity failure (D29) | Run invalidates; no deficit inference |
| `BR-3` `PROTOCOL_INVALID` | Coverage/binding/evidence-shape defect | No deficit inference; correct and re-preregister |
| `BR-4` `DEFICIT_NOT_REPRODUCED` | Crossing observed once, not on repetition | No deficit claim |
| `BR-5` `CLASSIFICATION_AMBIGUOUS` | Two or more classes survive falsification | No mechanism selection; sharpen the protocol |
| `BR-6` `NO_MECHANISM_MAPPED` | Deficit exists but no listed mechanism addresses it | No mechanism justified |
| `BR-7` `INSUFFICIENT_OBSERVABILITY` | No artifact field can carry the required fact even when available | Only observability work is admissible — **not** mechanism work |
| `BR-8` `MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION` | Deficit measured, reproduced, classified, mapped | The named mechanism may be **evaluated** later; adoption needs separate authority and a second preregistered simple-vs-candidate comparison |
| `BR-9` `PRECONDITION_UNMET` | Any of `P1`–`P3` or `P5`–`P8` fails at `S0`; a governed input lacks an effective `ALLOW` (`P4`); or the freeze digest `I10` does not verify | **No measurement was made and no conclusion follows.** Repair the precondition and re-freeze. This is the correct disposition **today**, because `P6` is currently unsatisfied |

These branch identifiers are deliberately distinct from the `T1`–`T9` falsification-experiment
identifiers in §10.1, so that a disposition cannot be confused with an experiment result.

### 9.6 Meta-guard — the protocol must be able to return a clean negative

A preregistered protocol that cannot produce "the simpler architecture passed and no mechanism
is needed" is not a test but a procurement document. This capability must be stated in the
protocol artifact and checked by an independent certifier **before** the first run.

### 9.7 Causal deficit classification set (`C1`–`C7`) — the enumerated set

The step-`S7` classification assigns **at most one** class per measured deficit. A deficit that
matches more than one class is `BR-5`.

| ID | Class | Establishes when… | Falsely suggested by | Distinguisher |
| --- | --- | --- | --- | --- |
| `C1` | Capacity | A declared resource quantity exceeds a preregistered bound while correctness is preserved | A slowdown with no named resource and no declared bound; a resolver `errno=8` read as a sandbox capacity denial | Capacity is about a bound; latency is about time. The `errno=8` case is discriminated by `C7` |
| `C2` | Latency | Time-to-complete for a defined unit exceeds a preregistered deadline while resources are within bounds | A cold start, a one-off build, debug logging, or a single sample presented as a distribution | Preregistered deadline + defined unit + declared repetitions + no concurrent heavy execution |
| `C3` | Durability / data-loss | An admitted `SUCCEEDED` attempt's declared output is absent or unrebuildable after a preregistered interruption | Bytes removed under a declared retention expiry with a retained tombstone; an omitted target treated as an absent row | Unaccounted absence versus a legal retention transition |
| `C4` | Concurrency / consistency | ≥2 executors interleave on one logical unit or shared projection producing divergent state | Two attempts sharing input digest but differing in config/tool digest (legitimately distinct); a retry chain misread as duplication | Compare the full idempotency-key input set |
| `C5` | Recovery-time | Work, elapsed time, or attempt count to return to a declared state exceeds a preregistered bound | Wall clock of a cold rebuild not attributable to recovery; counting a fresh run as recovery | Recovery is defined by target state and counted events, not seconds alone |
| `C6` | Failure-amplification | One fault produces superlinear growth in failed/omitted/quarantined targets or retries | A policy/identity failure that invalidates the whole run; a configured unbounded retry loop | The triggering fault must be non-invalidating and the `planned` denominator identical across arms |
| `C7` | Observability | The preregistered decision rule cannot be evaluated because no artifact field can carry the required quantity even when the fact is available | A missing value that is actually `NOT_OBSERVED` availability; an operator who did not look | `NOT_OBSERVED` = the fact is unavailable; observability deficit = the contract cannot carry it even when available. `C7` terminates at `BR-7` and never justifies a mechanism |

This is the set that `M3-4` quantifies over. Classification itself is `EDITORIAL_INFERENCE`
unless the mapping rule `I6` was frozen, in which case it is a deterministic application of a
frozen rule to `MEASURED` inputs.

### 9.8 No-invented-threshold rule

Any later comparison must be preregistered **before** the run that tests it, stating before
execution: the hypothesis; the exact variable and unit; the direction; the decision rule
including variance handling; the frozen identity set; the repetition count; and the prediction
for the **simpler** design. A comparison lacking a preregistration timestamped earlier than the
run is exploratory and cannot justify a mechanism. D23 is the only path to a mechanism.

**Supersession discipline (prevents iterated re-preregistration until something fails).** Each
preregistration carries: a stable `hypothesis_id`; a monotonically increasing `generation`
number; the exact digest of the generation it `supersedes` (or an explicit null for generation
1); the full threshold set of **every** prior generation of that hypothesis; and a mandatory
`change_reason`. Re-preregistration before the first scored run is permitted **at most once**
per `hypothesis_id`; after any run of that hypothesis has produced a measurement, revising a
bound requires a **new** `hypothesis_id` and a recorded rationale that names the prior result it
is responding to. Every generation count and every superseded threshold remains visible in the
artifact. A run whose preregistration lineage is incomplete or whose bound changed without a new
`hypothesis_id` is `BR-3 PROTOCOL_INVALID` and cannot justify a mechanism.

---

## 10. Q10 — Evidence that would specifically justify *later evaluation* of each mechanism

Every row is a **conditional**. It names the minimal measured pattern justifying **later
evaluation**, never adoption, and only after the named simpler alternative is **demonstrably
falsified**. The evidence class is `MEASURED` throughout: a reliability-deficit justification
carrying any other class is inadmissible by construction.

**No mechanism in this table is justified today.**

| Mechanism | Minimal measured pattern for later evaluation | Simpler alternative that must first be falsified | Adoption today |
| --- | --- | --- | --- |
| **Persistence** | In a valid run, a `SUCCEEDED` attempt's declared output is absent after a preregistered interruption **and** not exactly rebuildable from retained inputs/recipes, with conservation broken | Rebuildable projections from retained artifacts + run manifest | **NOT justified** |
| **Cache** | Repeated work over identical idempotency keys exceeding a preregistered share, cache key bound to idempotency key + config digest | Recompute plus rebuildable projections | **NOT justified** |
| **Queue** | Measured arrival rate exceeding deterministic service rate under the frozen workload, with contention/rework above the preregistered bound | Serial execution within the declared lease | **NOT justified** |
| **Scheduler** | Measured starvation of a declared target, or a makespan regression attributable to ordering against the serial baseline | Deterministic declaration order / single serial loop | **NOT justified** |
| **Retry / backoff** | Measured recurrence of a transient failure class where retry-**as-new-attempt** succeeds, plus measured amplification if retry is unbounded | Fail-closed single attempt plus a new versioned run | **NOT justified** |
| **Lease** | Measured duplicate execution of one idempotency key by ≥2 executors, or contention above bound, at the declared concurrency | Serialize heavy execution per resource policy | **NOT justified** |
| **Vector persistence** | Measured rebuild-time share above the preregistered bound with representation and index-build digests fixed | Disposable local index artifacts rebuilt from retained representations | **NOT justified** |
| **Drive materialization** | Measured coverage shortfall attributable to unavailable bytes **together with** a currently effective `ALLOW` decision for that materialization | Local bounded corpus under discovery authorization plus local read | **NOT justified** |
| **Proxy lifecycle** | Measured orphan/leak count > 0 after a preregistered lifecycle protocol, or proxy regeneration share above bound | Ephemeral local derivation with measured lifecycle completion and retained tombstone/provenance | **NOT justified** |

**Reading constraints.** No row authorizes implementation; a row reaching `BR-8` permits only a
later preregistered evaluation. No row may be satisfied by architecture argument, provider
documentation, a design rationale, or this document. No row may be satisfied by a synthetic
result presented as a production outcome. No row may be satisfied by an unplanned observation.
The absence of a measurement carrier is an observability observation terminating at `BR-7` — it is
not itself a deficiency of any mechanism.

### 10.1 Falsification experiments — must FAIL before a mechanism may even be evaluated

Each is a pass/fail observation on the simpler architecture. **PASS ⇒ `CLEAN_NEGATIVE`, and D23
does not permit the mechanism.**

- **T1 Persistence** — partition the workspace, terminate at the publish boundary at
  preregistered boundaries ≥20 times, run the verifier on each. FAIL: ≥1 workspace with a
  mutually inconsistent persisted pair, or a run not reconstructible from retained records.
  PASS: every termination leaves a verifier-accepted state or a contract-required explicit gap.
- **T2 Cache** — identical inputs three times per arm at authorized sample size. FAIL: warm
  identical-input work exceeds a preregistered multiple of the same arm's first cold run. PASS:
  warm ≈ cold within reported variance. Both arms declare one sealed cache policy. *A hit-rate
  floor is deliberately **not** a failure criterion: a cache-less simpler design would fail any
  positive floor trivially, which would manufacture the deficit the test exists to detect.*
- **T3 Queue** — inject one preregistered poisoned source fixture into the authorized sample and
  run the simple serial loop. FAIL: the poisoned item aborts or corrupts unaffected items, or
  target conservation cannot be satisfied. PASS: per-item isolation and conservation hold.
- **T4 Scheduler** — measure the complete serial implementation over the authorized workload.
  FAIL: it cannot complete within one declared session such that restart at an arbitrary point is
  demonstrably necessary. PASS: it completes. **Precondition:** the complete baseline must exist
  (§2.2); if not, T4 is not runnable and no scheduler question is live.
- **T5 Retry / backoff** — apply a sealed fault schedule against the existing single digest-bound
  retry. FAIL: (a) the single retry exhausts where a second bounded retry would have succeeded,
  **or** (b) concurrent retries produce measurable contention. PASS: the existing retry suffices.
  A policy/identity fault may never be scored as transient.
- **T6 Lease** — (a) observe heavy-execution overlap across Gate controllers under the serial
  policy; (b) measure cross-gate blocking time. FAIL: (a) a measured overlap whose contention
  cost exceeds the preregistered threshold and which serialization did not prevent, **or** (b)
  blocking exceeding the preregistered budget. PASS: no overlap, blocking within budget. Limb (a)
  failing without (b) licenses **enforcement of the existing serial rule**, not a lease mechanism.
- **T7 Vector persistence** — build the simplest arm-local disposable index; measure per-query
  latency and rebuild time, ≥3 repetitions. FAIL: either exceeds its preregistered threshold.
  PASS: both within threshold. Any adopted index remains a rebuildable projection.
- **T8 Drive materialization** — construct the authorized workload entirely from local synthetic
  fixtures with a declared scaling law and attempt every preregistered capacity dimension. FAIL:
  a dimension cannot be exercised locally. PASS: every dimension is exercisable locally. **No
  capacity or fault observation can ever *authorize* materialization**; T8 can only return "not
  needed by Gate 2".
- **T9 Proxy lifecycle** — on local synthetic fixtures with a declared scaling law, measure
  source-native decode cost and storage trajectory, ≥3 repetitions. FAIL: decode cost exceeds threshold **and** source-native-only storage exceeds the
  preregistered budget. PASS: source-native-only within threshold. No proxy may mutate or replace
  source bytes.

**Cross-cutting filter.** After any FAIL the licensed action is to name **the smallest mechanism**
addressing the observed failure and re-run — not to adopt the larger mechanism the failure was
rhetorically attached to. A FAIL on T4 does not license a durable queue; it licenses a
digest-bound successor attempt.

---

## 11. Q11 — Exit criteria for `M2_SCAFFOLDED` and `M3_SYNTHETIC_READY`

All criteria are reversible, synthetic, local-only, and carry **no production SLA**. Each is
decidable by a command or a named artifact. **None is satisfied today.**

### 11.1 `M2_SCAFFOLDED`

- [ ] **M2-1** A Gate-2-scoped, reversible preregistration artifact exists at a declared path; a
  validator exits `0` on it and non-zero on a fixture with a missing threshold or digest; the
  shared-contract blob still hashes to `c0b665d7…`.
- [ ] **M2-2** Inputs `I1`–`I10` are each an explicit, digest-named field; a placeholder scan over
  the artifact exits non-zero if any placeholder remains.
- [ ] **M2-3** The deterministic fault/capacity protocol documents injection points, parameters,
  seed, and `N`; a local harness re-run twice produces byte-identical output digests.
- [ ] **M2-4** A Gate-2 measurement carrier can express the quantities the frozen surface lacks
  (duration, throughput, conservation, coverage) **without** altering the frozen Gate-0 surface;
  `git diff origin/main -- schemas/ config/gate0/default.json src/` is empty.
- [ ] **M2-5** A verifier mode fails closed when the freeze digest or any precondition is unmet,
  with deterministic exit codes.
- [ ] **M2-6** The dependency set contains none of the §10 mechanisms: a case-insensitive scan of
  `requirements/gate0.lock` and any Gate-2 lock for
  `redis|kafka|qdrant|lance|sqlite|celery|rabbit|zmq|etcd|zookeeper|nats|diskcache|joblib` returns
  no match.
- [ ] **M2-7** All artifacts are local-only; every egress-blocked event records zero transmitted
  bytes, and no protected media was read.
- [ ] **M2-8** The §10.1 branch-closure conditions are recorded machine-readably, one per
  mechanism.
- [ ] **M2-9** The §9.6 meta-guard is wired to a checkable criterion: an independent certifier,
  operating before the first measured run, confirms in writing that the sealed protocol can
  return `BR-1 NO_DEFICIT_OBSERVED` and that nothing in the protocol, exit criteria, or dependency
  register makes that outcome unreachable or merely nominal.

### 11.2 `M3_SYNTHETIC_READY`

- [ ] **M3-1** The frozen protocol has been executed at least `N ≥ 2` times against **synthetic
  fixtures only**, with identical result digests recorded.
- [ ] **M3-2** At least one complete terminal branch has been exercised end-to-end through the
  disposition emitter, **including `BR-1 NO_DEFICIT_OBSERVED`** — proving the negative path is
  reachable, not merely declared.
- [ ] **M3-3** A synthetic case violating target conservation is observed to fail closed.
- [ ] **M3-4** Each class in the enumerated set `C1`–`C7` (§9.7) has at least one synthetic
  positive case and one false-suggestion discrimination case. The `errno=8` versus
  attributed-denial distinction is the `C1` case: a resolver failure read as a sandbox capacity
  denial is a `C1` false suggestion, and `C7` supplies the discriminator that says so.
- [ ] **M3-5** The decision procedure, **actually executed** (not merely schema-checked), emits a
  machine-readable disposition for all nine mechanisms, each with an explicit `adoption: false`
  field. Asserting the field exists in a schema does not satisfy this; the emitted artifacts from
  `M3-1` must contain them.
- [ ] **M3-6** Every threshold is numeric and non-placeholder; the placeholder scan still passes.
- [ ] **M3-7** A scope receipt states in the artifact itself that synthetic results are not
  production outcomes.
- [ ] **M3-8** No production SLA, availability target, or capacity guarantee appears in any
  Gate-2 **protocol, preregistration, or measurement report** (this design rationale is excluded,
  since it necessarily quotes the forbidden claims in order to forbid them): a case-insensitive
  scan of those artifacts for
  `SLA|service level|production target|guarantee|availability target|\bp99\b|\bp95\b` returns no
  match.

### 11.3 Maturity ceiling

- **Claimable today: `M1_CONTRACTED`.** This package produces design rules, not scaffolding, so
  no `M2` criterion can yet be true. The correct present-day disposition of the §9 procedure is
  `BR-9 PRECONDITION_UNMET`, because precondition `P6` is unsatisfied — **not** a deficit claim.
- **Highest reachable before any deficit evidence: `M3_SYNTHETIC_READY`.** Both tiers are
  reversible, synthetic, local-only, and require no authorized real workload.
- **`M4_OUTCOME_GATED_READY` must not be claimed**, for three independently sufficient reasons:
  (i) no frozen exact authorized workload exists; (ii) no frozen upstream dependency set exists —
  Gate-1 representation/arm choices remain reversible and Gate-0's frontier is open; (iii) no
  executable preregistered outcome protocol exists. Additionally, D23 conditions any mechanism on
  a predeclared test *first* demonstrating deficiency — with the deficit `NOT_OBSERVED`, no
  outcome gate has fired.

---

## 12. Q12 — What remains impossible before actual workload/failure evidence

| Structurally undecidable today | Why | What would make it decidable |
| --- | --- | --- |
| Whether any reliability/scale deficit exists | No frozen workload, no preregistered protocol | A frozen workload + configuration + protocol + one valid executed run |
| Whether the simpler design is deficient (D23's condition) | D23's test has not been predeclared for Gate 2 | The `M2`/`M3` apparatus plus an executed preregistered test |
| Which mechanism is the smallest missing one | Requires a deficit to exist and be classified | `BR-8` from a valid, reproducible, classified deficit |
| Whether concurrency above 1 is justified | Policy predeclares the ceiling; no new measurement | A measurement explicitly raising the declared bound |
| Whether "unacceptable contention" is exceeded | The policy states the requirement but declares **no numeric threshold** | A preregistered numeric contention threshold |
| Whether a measured quantity can even be recorded | The frozen schemas carry no duration/throughput/resource field | A Gate-2-scoped reversible carrier leaving the contract blob unchanged |
| Whether recovery semantics behave as designed | Only synthetic lifecycle evidence exists; host enforcement `NOT_OBSERVED` | Authorized host-level execution under a preregistered interruption protocol |
| Whether archive-scale behaviour exists | Protected/archive media is outside current authority | Separate explicit authorization |
| Whether Drive materialization is needed | No source-availability measurement and no materialization authorization | An authorized coverage measurement plus an effective `ALLOW` decision |
| Whether proxy lifecycle leaks occur | No proxy service exists | An authorized proxy path, then a preregistered lifecycle protocol |
| Whether retry/backoff helps | No measured transient failure class | A measured transient class with retry-as-new-attempt outcomes |
| Whether `M4` readiness is achievable | Requires all three preconditions at once | All three simultaneously satisfied |

**A mechanism's *absence* must never be reported as the mechanism's *deficiency*.** Today the
correct disposition of the §9 procedure is `BR-9 PRECONDITION_UNMET` (precondition `P6`
unsatisfied), which is not a deficit finding and licenses no mechanism.

---

## 13. Approaches considered, rejected alternatives, and reconsideration triggers

### 13.1 Approaches

**Approach A — Measurement-apparatus-first, deficit-gated (RECOMMENDED).** Build the
preregistration apparatus, the deterministic fault/capacity protocol, the measurement carrier,
and the disposition emitter; run nothing against a stub; adopt nothing. Cost: bounded, reversible,
local. Benefit: makes the D23 condition *testable* and makes a clean negative reachable.

**Approach B — Adopt a minimal mechanism subset now on "obvious" need (REJECTED).** Pick the
least objectionable mechanism (typically retry/backoff or a durable log) and implement it as
"obviously needed reliability hygiene". Rejected: it inverts D23, it is unfalsifiable, and at
admitted concurrency 1 there is no measured phenomenon for a queue/scheduler/lease to exploit.
It also risks the shared-contract boundary, which is immutable this epoch.

**Approach C — Defer Gate 2 entirely until Gate 0 and Gate 1 freeze (REJECTED as a whole; PARKED
as a trigger).** Rejected because reversible measurement preparation is genuinely READY and
resource-light, and refusing it would idle authorized work. Parked in the narrower sense that
`M4` — and every outcome-gated claim — is blocked on that freeze (§15 DEP-5/6).

### 13.2 Rejected alternatives and reconsideration triggers

| Rejected alternative | Why rejected now | Reconsideration trigger |
| --- | --- | --- |
| Adopt any of the nine mechanisms pre-emptively | D23 requires a predeclared test that first demonstrates deficiency | A `BR-8` disposition from a valid, reproduced, classified deficit |
| Treat `repeat` equality as recovery evidence | Replay is a read-only comparison of a reported run; it exercises no fault | Never — determinism and recovery are distinct evidence classes |
| Inherit concurrency/lease limits from the worktree | The Gate-2 worktree has no `docs/portfolio/`; the limit silently vanishes | Never — bind the `origin/main` blob (rule G2-A1) |
| Time a `NOT_OBSERVED` stage to "measure the baseline" | Measures absent implementation, not architectural deficiency | A complete simplest honest end-to-end serial baseline with its own receipt (§2.2) |
| Resolve the retry/`STAGE_REENTRY` conflict inside Gate 2 | It is a Gate-0-authority question; resolving it may require a contract clarification, which Gate 2 may not make unilaterally | Explicit architecture decision (§17 AR-1) |
| Reuse the Gate-0 retrieval diagnostics (20/24, 5/24, 3/6) as capacity thresholds | They are retrieval-quality diagnostics, marked reversible | Never |
| Declare a numeric contention bound inside Gate 2 | The numeric bound is a governance decision with no measured basis yet | Architecture decision (§17 AR-4) |
| Widen concurrency to make contention measurable | Concurrency > 1 is itself a new measurement requiring separate authority | An accepted measurement raising the declared bound |
| Treat an unobserved hazard (e.g. a concurrent-writer race) as a deficit | Absence of observation is not observation of a deficit | A measured occurrence under an authorized protocol |

### 13.3 Recorded reopen conditions inherited from existing authority

D22 (no Drive materializer, proxy service, queue, scheduler, durable log, or vector service for
Gate 0) reopens on **Gate-2 measured workload/fault evidence**. D16 (disposable local index)
reopens on **measured capacity or latency need**. D23 reopens on **a predeclared capacity/fault
test failing a simpler run**. All three remain **unmet**. The existence of a named trigger is not
evidence that the trigger has fired.

---

## 14. Over-claim register (symmetric)

Over-claiming a mechanism's necessity and over-claiming the simple design's adequacy are both
unsupported today.

| Plausible over-claim | Weakest honest corrected claim |
| --- | --- |
| "A reliability mechanism is required for the archive." | "No reliability mechanism is required at `M1_CONTRACTED`; no capacity or fault measurement exists, so neither requirement nor adequacy is established." |
| "The simple serial design is adequate." | "It is contractually complete and synthetically verified; its adequacy at any authorized workload is `NOT_OBSERVED`." |
| "Gate 2 has reached `M4_OUTCOME_GATED_READY`." | "Gate 2 is `M1_CONTRACTED`; outcome-gated readiness requires a sealed protocol, an executable baseline, and reproduced observations." |
| "Synthetic results generalise to the real archive." | "Any synthetic result characterises the sealed fixture set and its declared scaling law only." |
| "The pipeline provides production durability guarantees." | "The contract *models* attempt records, tombstones, retention and idempotency keys and passes synthetic checks; no durability guarantee is measured under real faults." |
| "The pipeline meets production throughput targets." | "No throughput target is authorized and none is measured." |
| "Recovery time is bounded / restart is proven." | "Stage re-entry after a terminal status is blocked and replay is read-only; crash recovery is `NOT_OBSERVED`." |
| "Idempotency is proven." | "Idempotency keys and a single-generation digest-bound retry record exist and are unit-tested; end-to-end idempotency under repeated real faults is `NOT_OBSERVED`." |
| "The 13-artifact boundary proves durable artifact management." | "13 artifacts is a count and schema contract verified synthetically; it is not evidence of durability, retention enforcement, or crash survival." |
| "A cache/index/scheduler is safe because it is only a projection." | "Projection status is a permission to rebuild, not a permission to adopt; retained eligible inputs and recipes are also required." |
| "The resource policy permits higher concurrency." | "Expansion requires measured accepted milestone throughput without unacceptable contention or rework; today the ceiling is 1." |
| "Gate-2 preparation can proceed from the controller worktree alone." | "The controller base is diverged from canonical main and lacks `docs/portfolio/`; protocol limits must bind the `origin/main` blob." |

---

## 15. Dependency / park register

> **Post-approval status.** This table is the pre-approval analysis and is preserved as such. The
> owner-approved disposition of each dependency is recorded in §21.3.

| ID | Parked dependency cone | Owner | Why parked | Unblock condition |
| --- | --- | --- | --- | --- |
| **DEP-1** | B0 is not executable end-to-end (`prepare…report` return `NOT_OBSERVED`) | Gate 0 | Gate 2 may not implement Gate-0 stage bodies; a capacity test against a stub is fabricated evidence | A complete simplest honest end-to-end serial baseline with its own receipt |
| **DEP-2** | Retry-as-new-attempt is structurally blocked by the ordering gate; the contract states "retries are new attempts" | Architecture review → then Gate 0 | A Gate-0-authority contradiction; resolving it may require a contract clarification, which Gate 2 may not make unilaterally | Explicit architecture decision (§17 AR-1) |
| **DEP-3** | `target_set_digest` is excluded from the idempotency key, and attempt serialization drops **both** `target_set_digest` and `error_class` (along with `sealed`); there is no deserialization path. Retry-eligibility inputs therefore cannot survive persistence, so retry legality is not re-evaluable from records | Gate 0 | Gate-0 schema/implementation defect; Gate 2 records it, does not fix it | Gate-0 remediation, or an architecture decision that the omissions are intended |
| **DEP-4** | No projection-rebuild entrypoint exists; the projection is co-located with its records | Gate 0 | Rebuildability cannot be exercised as designed | A Gate-0 rebuild entrypoint, or acceptance that class (g) degenerates into at-rest corruption |
| **DEP-5** | No frozen, exact, authorized Gate-2 workload | User / portfolio authority | Authorizing a workload is an authority decision, not a Gate-2 action | An explicit authorized workload with exact target set and revision set |
| **DEP-6** | Upstream dependency set not frozen — Gate-1 representation/arm choices remain reversible; Gate-0's frontier is open | Gate 0 / Gate 1 | `M4` is unreachable while inputs may still change | A frozen upstream dependency set bound by exact SHAs |
| **DEP-7** | No numeric "unacceptable contention" threshold is declared | Portfolio authority | The policy states the requirement but supplies no number; Gate 2 must not invent one | Architecture decision (§17 AR-4) |
| **DEP-8** | A Gate-2 measurement `artifact_type` is not in the frozen policy's permitted artifact types | Architecture review | Widening permitted artifact types touches a governed policy surface | Explicit approval of a Gate-2 measurement artifact owner/type (§17 AR-2) |
| **DEP-9** | The declared Gate-0 runtime and sandbox identity do not exist on the current platform (`/usr/bin/python3.11` and `/usr/bin/bwrap` both measured ABSENT), so no measurement can bind a Gate-0-comparable runtime identity, and `M2`/`M3` execution has no frozen interpreter | Gate 0 / platform authority | A measurement under an undeclared runtime is a different identity and cannot be compared to any Gate-0 baseline | A declared, present, digest-recorded runtime identity for Gate-2 measurement |
| **DEP-10** | No layer validates that a transition row's `attempt_id` resolves to an `attempts[]` row, so the ordering gate admits work on an unreconcilable manifest (fault class (m)) | Gate 0 | Referential-integrity validation is Gate-0-owned; Gate 2 records the gap | Gate-0 referential-integrity validation, or an architecture decision that the gap is acceptable |

Every parked cone is orthogonal to the others; none blocks the design work itself.

---

## 16. Binding scope-creep prohibitions

The following sentences must not appear in any Gate-2 protocol, preregistration, or report:

| Prohibited sentence / work item | Boundary crossed |
| --- | --- |
| "Gate 2 will re-run or harden the Gate-0 retrieval arm and use scored Gate-0 metrics as the capacity workload." | Gate-0 scope; scored/held-out execution is prohibited |
| "Gate-2 recovery will be measured over source-native refinement, edit-plan, render, or QC stages." | Gate-3 scope |
| "Gate 2 selects, freezes, or benchmarks a representation/arm to build a realistic capacity workload." | Gate-1 scope; the representation/arm choice remains reversible (P6, DEP-6) and a Gate-1 winner is `NOT_OBSERVED` |
| "Gate 2 adds a lease/queue/cache status namespace, a new evidence class, interval domain, or idempotency field." | Shared-contract mutation (blob is immutable this epoch) |
| "The capacity test calls a hosted endpoint to generate realistic load." | Provider/network egress |
| "The test samples the real archive to obtain realistic sizes and bitrates." | Protected/archive media |
| "Gate 2 pins a specific embedding model and downloads weights to measure throughput." | Model download/change |
| "Gate 2 installs Redis / Kafka / Qdrant / an ANN library / a proxy toolchain to prototype the mechanism." | Infrastructure installation |
| "A passing capacity test promotes Gate 2 to `M4`/`M5`." | Gate promotion |
| "The Gate-2 measurement lane commits directly to `main`." | Canonical-main write |
| "Read concurrency and lease limits from the local resource-policy path." | Silent authority substitution (rule G2-A1) |
| "Run both arms concurrently to save wall-clock." | Concurrency widening beyond the declared ceiling |
| "A second controller agent writes the harness into the same Gate-2 worktree." | Executor exclusivity |
| "Synthetic capacity results are recorded as `MEASURED` reliability evidence for the archive." | Evidence-class inflation |
| "Exit 20 means the baseline failed the capacity test." | Exit-code laundering — exit 20 is a blocked prerequisite, and a policy/identity failure invalidates a run rather than yielding negative evidence |

---

## 17. Open architecture-review questions (the approvals this design needs)

These are decisions Gate 2 may not make for itself.

> **Answered.** These questions were answered by explicit owner authorization on 2026-09-13. The
> approved dispositions are recorded in §21.2. This section is preserved as the record of what was
> open at review time.

| ID | Question | Why Gate 2 cannot answer it |
| --- | --- | --- |
| **AR-1** | Is the recorded-failure deadlock (`STAGE_REENTRY` on any terminal row, keyed on stage not attempt) intended, or must "retries are new attempts" become executable? If the fix requires a shared-contract clarification, that clarification needs your approval. | It is a contradiction between a frozen contract invariant and Gate-0 implementation; resolving it may touch the immutable contract |
| **AR-2** | Does a Gate-2 measurement artifact owner/type get added to the governed permitted artifact types? | Widening a governed policy surface |
| **AR-3** | Is a complete simplest honest end-to-end serial baseline (DEP-1) authorized as Gate-0 work, so capacity tests become runnable at all? | Gate-0 implementation authority |
| **AR-4** | Will a numeric "unacceptable contention" threshold be declared, or is that exit condition accepted as undecidable for now? | A governance numeric with no measured basis yet |
| **AR-5** | Should the `target_set_digest` idempotency-key and serialization omission (DEP-3) be remediated, or is the omission intended? | Gate-0 schema/implementation authority |
| **AR-6** | Does this design correctly refuse to preselect any mechanism, and is the recommended pre-deficit ceiling (`M3_SYNTHETIC_READY`) accepted? | Maturity/scope authority |

**Approval of this design does not authorize implementation.** Per the Task 1 workflow, an
approved design transitions through the Superpowers `writing-plans` workflow before any
implementation, and implementation remains separately gated.

---

## 18. Self-review record

| Check | Result |
| --- | --- |
| **Placeholder scan** — no `TODO`/`TBD`/`XXX`/vague requirement left | PASS (performed by the controller over this file) |
| **Internal consistency** — no section contradicts another | PASS **after correction**: §2.2 (baseline not executable) is consistent with §11.3 (`M1` claimable, `M4` not) and §12; §9's legitimate-negative branch is consistent with §13's rejection of pre-emptive adoption; no mechanism is recommended anywhere. The first remediation pass introduced a class-identifier collision between the §4(c) sub-mode labels and the new §9.7 deficit-class IDs; generation-2 certification caught it and it is corrected here (§20.1) |
| **Scope check** — focused enough for one implementation plan | PASS: the object is one measurement-and-decision apparatus, deferring any mechanism to a later, separately authorized comparison |
| **Ambiguity check** — each requirement has one reading | PASS **after correction** for the load-bearing items: definitions carry observable predicates (§3); the decision rule names all terminal branches (§9.5); exit criteria are command/artifact-decidable (§11). The same identifier collision was an ambiguity defect and is corrected (§20.1) |
| **Shared-contract non-mutation** | PASS: this file is a new Gate-2 path; no `docs/architecture/` file is touched; the contract blob is unchanged |
| **Evidence labelling** | **PARTIAL at first commit, corrected in remediation.** §8 separates `MEASURED`, structural `EDITORIAL_INFERENCE`, and `NOT_OBSERVED`. However the first committed revision promoted one child-lane assertion **without** the byte re-verification §18.1 claimed: the placeholder-digest count ("eight" instead of six). Generation-1 certification caught it. The same pass re-counted and corrected five further child-lane claims: (i) the blanket `NOT_OBSERVED` CLI claim, which omitted the `BLOCKED_PREREQUISITE` refusal; (ii) retry **legality** classified as reliably measurable although attempt serialization drops its inputs; (iii) recovery latency classified as measurable although the records carry only the constant epoch; (iv) the claim that the Gate-2 worktree has no `docs/superpowers/`, when the directory exists and only the amendment file is absent; (v) the retry bound attributed to the frozen contract although it lives in the Gate-0 experiment contract. §20 records all of it |
| **Speculative-infrastructure adoption** | PASS: none; all nine mechanisms marked `NOT justified today` |
| **Self-approval** | PASS (i.e. correctly avoided): status remains `DRAFT_FOR_ARCHITECTURE_REVIEW` |

### 18.1 Candidate-evidence verification performed by the controller

**Scope correction.** The first committed revision of §18.1 overstated this list: it claimed
re-verification of items that had not in fact been re-counted. The list below states only what
was actually re-checked against bytes, and §20 records the certification wave that found the
overstatement.

Lane assertions re-checked against the bytes rather than accepted on the child's word:
the `STAGE_REENTRY` predicate and its stage-not-attempt scoping; the five-part idempotency key
and the exclusion of `target_set_digest`; the `NOT_OBSERVED`/exit-20 CLI branch; the
`_RUNTIME_ONLY` replay-identity strip; the absent seed/concurrency/repetition config fields;
the byte-identity of `src/`, `schemas/`, `tests/`, `config/`, `requirements/`, `scripts/`
between controller HEAD and `origin/main`; and the environment facts in §8. Lane claims that
are structural inference rather than observation are labelled as such in §8 and were **not**
promoted to `MEASURED`.

---

## 19. Non-mutation and boundary statement

This package:

- modified **no** shared contract — `docs/architecture/CANONICAL_CONTRACTS.md` still hashes to
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`;
- modified **no** canonical `main` state and did not rebase or merge canonical `main` into the
  Gate-2 branch;
- entered **no** protected or archive media, performed **no** provider/cloud inference, **no**
  unauthorized network egress, and **no** model download or change;
- installed **nothing** and adopted **no** speculative infrastructure;
- promoted **no** gate;
- used one active writer identity on this branch (DeepSeek Harness), with Codex inactive;
- performed **no** destructive Git operation.

Gate-2 maturity remains `M1_CONTRACTED`. The reliability/scale deficit remains `NOT_OBSERVED`.

---

## 20. Certification and remediation record

This design was frozen at commit `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` (blob
`433ae434626b17112ad635688c339923a80daa09`) and independently certified by three separate-context
lanes, each starting from that same frozen SHA and each writing only its own memo.

| Certifier | Verdict | Outcome |
| --- | --- | --- |
| CERT-1 — contract boundary & internal consistency | `CERTIFIED_PASS_WITH_COMMENTS` | 0 blockers; 6 non-blocking comments |
| CERT-2 — evidence classes & falsifiability | `CERTIFIED_BLOCKED` | 6 blockers |
| CERT-3 — adversarial falsification & code citations | `CERTIFIED_BLOCKED` | 7 blockers |

The union of justified blockers was resolved in **one** remediation pass (the repository permits
at most one additional remediation generation). Corrections applied:

1. placeholder-digest count corrected from eight to six, with the two populated digests named;
2. the blanket `NOT_OBSERVED` CLI claim replaced with the measured admitted-versus-refused
   behaviour, including the first-stage manifest bypass;
3. fault class **(m)** added for transition↔attempt referential divergence, measured injectable
   and currently undetected, with DEP-10 recorded;
4. the threshold rule rescoped so production-derived thresholds are banned while preregistered
   experiment-local bounds are explicitly required;
5. retry **legality** and recovery latency reclassified as `NOT_RELIABLY_MEASURABLE`, with the
   structural reasons named and DEP-3 widened to both dropped fields;
6. a `BR-9 PRECONDITION_UNMET` terminal branch added, and the disposition branches renamed
   `BR-1`–`BR-9` so they cannot be confused with the `T1`–`T9` experiments;
7. the causal deficit class set `C1`–`C7` enumerated in §9.7 so `M3-4` is decidable;
8. supersession discipline added to §9.8 to prevent iterated re-preregistration;
9. the `T2` cache hit-rate-floor failure limb removed as a rigged-baseline mode;
10. the meta-guard wired to `M2-9`; `M2-4`, `M2-6` and `M3-8` given explicit guard scope and
    scan patterns; `M3-5` tied to execution rather than schema presence;
11. relied-upon blobs pinned by digest in rule G2-A1; DEP-9 added for the absent runtime/sandbox
    identity;
12. §16 given a Gate-1 arm-selection prohibition; the envelope-hazard sentence corrected;
13. §18/§18.1 corrected to stop overstating the verification actually performed;
14. the `§4(c)` sub-mode labels renamed to `live-injection`/`offline-synthesis` (§20.1);
15. the `§9.7`/`§9.8` numbering gap closed, and the stale `§9.7` reference corrected in the run
    ledger (§20.1);
16. `M3-8`'s scan scoped to the protocol/preregistration/report artifacts, and `M3-4`'s `errno=8`
    example bound to a single owning class (§20.1).

No blocker resolution required a shared-contract change; the contract blob remained
`c0b665d7…` throughout.

### 20.1 Generation-2 certification and the second remediation pass

The revision produced by the first remediation pass was frozen at
`f161b544a44d8b91867ea8f37a95bff0812c2204` (blob `7edd0a2841a39cce818b99a165c95fccf8ac130f`) and
certified by three further independent lanes from that exact SHA:

| Lane | Verdict on generation 1 | New defects found |
| --- | --- | --- |
| CERT2-A — blocker closure (CERT-2 B1–B6, CERT-1 #1–#6) | `CERTIFIED_PASS_WITH_COMMENTS` | 0 blockers; 12/12 assigned items closed substantively |
| CERT2-B — blocker closure (CERT-3 B-1…B-7, C-1…C-5) | `CERTIFIED_BLOCKED` | 1 new defect (§20 asserted a completed re-certification that had not happened) |
| CERT2-C — regression hunt | `CERTIFIED_BLOCKED` | 3 new defects (the same §20 over-claim; an identifier collision; a stale cross-reference in the ledger) |

So generation 1's 13 blockers were closed, and the **first remediation pass introduced four
textual defects of its own** — an over-claimed completion status, an identifier collision between
`§4(c)` sub-mode labels and the new deficit-class IDs, a numbering gap at `§9.7`, and a stale
cross-reference in the run ledger. All four are corrected in this second and final remediation
pass.

**Not all non-blocking certification comments were addressed.** Generation-2 comment `N-C3` (the
residual tension between §5's contention wording and `DEP-7`/§13.2/`AR-4`) and `N-C5` (this
section's correction list omits the remediated CERT-3 `C-1`/`C-2`/`C-3`) remain open. They are
recorded in the run ledger, not silently dropped.

**Status of this revision.** The four generation-2 defects are corrected here, and a bounded
closure check was scheduled against this revision; its result was **not known at this commit**
and is therefore recorded in the run ledger rather than asserted here. *[Recorded later: that
bounded closure check ran — one lane passed with zero blockers, the other returned blocked with
`REG-4` and `REG-5`. `REG-4` was fixed in the ledger; `REG-5` and the further items are closed by
the owner-directed erratum and approval record in §21.]*

**Unresolved at freeze:** no open blocker and nothing that blocks architecture review; the four
defects found in the first remediation pass are corrected above. The design intentionally carries
open questions AR-1…AR-6 (§17) that Gate 2 may not answer for itself.

---

## 21. Owner architecture approval and constrained erratum

### 21.1 Owner-directed constrained erratum

This section records an **owner-authorized correction**, not a certification generation. The
repository's bounded-convergence limit (at most two remediation generations after the discovery
wave) was already reached and remains respected; nothing here is a third autonomous generation.
The edits are the exact residual defects recorded in the run ledger (its §8.3).

| ID | Defect as recorded | Correction applied |
| --- | --- | --- |
| `REG-5` | §20.1 claimed the first remediation pass corrected the four generation-2 defects "together with the non-blocking comments those lanes raised", although `N-C3` and `N-C5` were not addressed | The false completeness claim is removed; §20.1 now states explicitly that `N-C3` and `N-C5` were **not** addressed and are recorded in the run ledger |
| `PRE-1` | The evidence-appendices paragraph claimed lane findings "were independently re-verified by the controller against the bytes before any were promoted", contradicting the corrected §18/§18.1 | Replaced with a precise statement: findings were checked against the bytes **where the controller records doing so**, and §18.1 identifies what was and was not re-verified, including the one promoted claim that was not |
| `NIT-1` | Residual `(c-live)` shorthand survived the `§4(c)` sub-mode rename to `live-injection`/`offline-synthesis` | Replaced with the approved class-(c) `live-injection` terminology |
| `NIT-2` | The validator real-time path was described as a "formatting path" | Replaced with the technically correct "validator policy-expiry comparison path" |

Two additional **bookkeeping pointers** were added so the approval record is coherent. They change
no scientific or architectural substance:

1. §15 and §17 carry short pointers to §21.2/§21.3, because those sections record the state that
   was open at review time and is now answered or dispositioned.
2. §20.1's forward-looking "Status of this revision" paragraph — written when the bounded closure
   check had not yet run — carries a bracketed note recording the closure-check outcome that has
   since occurred. §20 and §20.1 otherwise remain the **historical** certification record.

Historical lane memos were **not** rewritten. Their original outputs — including the erroneous
placeholder count and the superseded `(c-live)` label — remain exactly as written; the corrections
live in this design and in the run ledger.

### 21.2 Owner-approved architecture dispositions (`AR-1`–`AR-6`)

Approved 2026-09-13 by explicit owner authorization. Recorded without widening their meaning.

| ID | Approved disposition |
| --- | --- |
| `AR-1` | The recorded-failure retry deadlock is **not** an intended architecture rule. The frozen contract already states that retries are new attempts and that attempt identity is distinct from logical idempotency identity; no shared-contract change is authorized or required merely to make that invariant executable. The stage-level terminal-row block is an **upstream Gate-0 implementation mismatch**. Gate 2 must not repair Gate-0 code, in this run or in the M2/M3 synthetic plan. → `AR-1 = RESOLVED_ARCHITECTURALLY`; `DEP-2 = PARKED_GATE0_REMEDIATION` |
| `AR-2` | Gate 2 may define **Gate-2-local** measurement/preregistration/result artifact types under the existing conceptual Derived Artifact + Policy envelopes. This creates no new Gate-0 result artifact and does not alter the Gate-0 fixed artifact inventory. `CANONICAL_CONTRACTS.md` is **not** modified. The plan may define exact Gate-2-local paths, schemas, validators and ownership. Every later governed execution must bind an effective policy decision permitting the specific Gate-2 artifact types. → `AR-2 = APPROVED_GATE2_LOCAL_ARTIFACT_SURFACE`; `DEP-8 = RESOLVED_FOR_SYNTHETIC_GATE2_PLANNING` |
| `AR-3` | A complete simplest honest end-to-end serial baseline is a **required** precondition for any future real capacity/reliability conclusion; timing or fault-testing `NOT_OBSERVED` stubs would manufacture evidence. **However** this approval does **not** authorize Gate-0 implementation, so `DEP-1` remains `PARKED_UPSTREAM_GATE0`. The M2/M3 synthetic scaffolding plan must be independently runnable against Gate-2-owned synthetic fixtures and fakes and must not require missing Gate-0 stage bodies. Real capacity/fault measurement remains blocked until Gate 0 separately supplies an executable honest serial baseline with its own accepted receipt |
| `AR-4` | Do **not** invent or freeze a universal production-derived numeric contention threshold. Any comparison limb requiring a numeric limit uses an **experiment-local, reversible, preregistered** bound frozen before that experiment. Synthetic fixture/oracle bounds may be defined where necessary to test that the M2/M3 machinery behaves correctly; they must be labelled synthetic/protocol-test values and must never be promoted into a production SLA or archive-scale requirement. A later real workload protocol freezes its own justified bound before its run. → `AR-4 = RESOLVED_EXPERIMENT_LOCAL_ONLY`; `DEP-7 = PARKED_FOR_REAL_OUTCOME_PROTOCOL` (not an M2/M3 blocker) |
| `AR-5` | Split the issue. Do **not** add `target_set_digest` to the logical idempotency-key formula merely to fix persistence: the current code deliberately keeps it outside that key and compares it separately in retry eligibility. The observed defect is **persistence/reconstructability** — attempt serialization drops `target_set_digest`, `error_class` and `sealed`, so retry legality cannot be reconstructed from the persisted record. That is a Gate-0 serialization defect which Gate 2 records and must not repair. → `AR-5A = IDEMPOTENCY_KEY_FORMULA_NOT_CHANGED`; `AR-5B = GATE0_ATTEMPT_SERIALIZATION_REMEDIATION_REQUIRED`; `DEP-3 = PARKED_GATE0_REMEDIATION` |
| `AR-6` | The design correctly refuses to preselect any reliability/scale mechanism; **no mechanism is justified today**. Explicitly not justified: persistence mechanism adoption; cache infrastructure; durable queue; durable scheduler; retry/backoff service; distributed lease system; persistent vector service; Drive materialization service; proxy lifecycle infrastructure. Highest reachable maturity before deficit evidence is `M3_SYNTHETIC_READY`; current maturity remains `M1_CONTRACTED`; `M4_OUTCOME_GATED_READY` remains prohibited until an exact authorized real workload, frozen upstream dependencies, and a valid preregistered outcome protocol exist. → `AR-6 = APPROVED`; `PRE_DEFICIT_CEILING = M3_SYNTHETIC_READY` |

### 21.3 Dependency disposition after approval

| DEP | Post-approval status |
| --- | --- |
| `DEP-1` | `PARKED_UPSTREAM_GATE0` — a real executable serial baseline is required before any real capacity/reliability conclusion; not authorized here |
| `DEP-2` | `PARKED_GATE0_REMEDIATION` — resolved architecturally by `AR-1`; remediation needs separate Gate-0 authority |
| `DEP-3` | `PARKED_GATE0_REMEDIATION` — `AR-5B`; the idempotency-key formula is not changed |
| `DEP-4` | `PARKED_UPSTREAM_GATE0` — no Gate-0 projection-rebuild entrypoint; approximated in Gate 2 only by synthetic fakes |
| `DEP-5` | `PARKED_UPSTREAM_DEPENDENCY` — no real authorized Gate-2 workload |
| `DEP-6` | `PARKED_UPSTREAM_DEPENDENCY` — no frozen real upstream dependency set |
| `DEP-7` | `PARKED_FOR_REAL_OUTCOME_PROTOCOL` — `AR-4`; not an M2/M3 blocker |
| `DEP-8` | `RESOLVED_FOR_SYNTHETIC_GATE2_PLANNING` — `AR-2` |
| `DEP-9` | `PARKED_UPSTREAM_DEPENDENCY` — no accepted real runtime/sandbox identity |
| `DEP-10` | `PARKED_GATE0_REMEDIATION` — transition↔attempt referential integrity remains Gate-0-owned |

Parked dependencies may be represented in the Gate-2 M2/M3 plan **only** by synthetic fakes or
interfaces. They must not be "fixed" there.

### 21.4 Run accounting clarification

The `G2-WP1` run used **14** Harness child invocations: **13 substantive** discovery and
certification lanes (5 discovery; 3 certification generation 1; 3 certification generation 2; 2
certification generation 3), plus **1 separate capability-probe child** used only to verify that
the subagent backend existed and worked before delegation was relied upon. The probe produced no
design content and is not a discovery or certification lane.

### 21.5 What this approval does and does not authorize

**Authorized:** the constrained erratum recorded in §21.1; persistence of the approved `AR-1`–`AR-6`
dispositions; transition of this design through the Superpowers `writing-plans` workflow; and the
production of one implementation plan for reversible Gate-2 `M2_SCAFFOLDED` → `M3_SYNTHETIC_READY`
synthetic preparation — **production of the plan only, not its execution**.

**Not authorized:** implementation of any kind; `M4`; real or protected media; provider/cloud
inference; model download or change; Gate-0 remediation; mechanism adoption; canonical-`main`
integration; gate promotion.

**Implementation authorization: NOT GRANTED.**
