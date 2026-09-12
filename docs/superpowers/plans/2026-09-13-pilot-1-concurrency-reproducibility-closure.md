# Pilot-1 Concurrency Reproducibility Closure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close `B-RECERT-01` with a committed, executable Controller-B two-controller fixture whose machine-readable output proves deterministic task accounting and overlap, then obtain a fresh bounded Pilot-1 certification disposition.

**Architecture:** Preserve the two-controller topology and all Issue #15 artifacts as historical evidence. Create a new run-scoped continuation artifact containing the corrected Controller-B fixture, its focused tests, measurement receipt, invalidation ledger, and a rebuilt immutable portfolio candidate. Reuse Controller A and unchanged shared contracts by exact SHA binding; rerun only Controller-B characterization/evidence and the dependent integration/certification surfaces.

**Tech Stack:** Python 3 standard library (`threading`, `queue`/locks, `time`, `json`, `argparse`), repository shell/Git checks, Markdown run ledgers, and three read-only certification lanes.

**Spec:** `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `docs/audits/2026-09-13-post-pilot1-terminal-reconciliation.md`, `docs/portfolio-runs/run-20260913-issue15-pilot1/recertifiers/recert-b.md`, and the existing Pilot contract in `docs/superpowers/plans/2026-09-13-pilot-1-activation.md`.

## Global Constraints

- Planning only until separately activated; this file does not authorize execution.
- Start from a freshly synchronized state; preserve canonical `main@f6ffca024a336c94528ed2189da941b14f5e3333` and the Pilot evidence lineage separately.
- Do not modify canonical `main`, the historical Issue #15 run directory, production/runtime code, shared contracts, or Gate-0 behavior.
- Local/synthetic only: no archive/media access, model downloads, provider/cloud calls, external runtime egress, Gate 1–3, editing/render/export, production promotion, or destructive cleanup.
- Keep `KEEP_2_CONTROLLERS` unless new reproducible evidence directly falsifies it; do not expand to three or four controllers.
- Preserve evidence classes: newly executed fixture output is `MEASURED`; carried-forward unchanged evidence is `MATCHED`; unavailable real/process-boundary/scale facts remain `NOT_OBSERVED`.
- Use at most one new bounded remediation generation and one fresh certification generation; stop `PILOT_1_NEEDS_WORK` if a blocker remains.

## Decision and scope

No genuine design or shared-contract ambiguity is currently present. The sole blocker is executable-artifact reproducibility: the historical `controllers/B/synthetic_characterization.py --mode two` is sequential while the corrected overlap claim exists only in `remediation-1.md`. The continuation therefore changes only the run-scoped Controller-B fixture/evidence cone and the dependent portfolio receipts.

The new run must not edit `docs/portfolio-runs/run-20260913-issue15-pilot1/`; that directory remains immutable historical evidence. The continuation may use `da0eaa57e453a953bfdc2353288b1f032f875ba6` as a precisely justified descendant because it is already descended from the frozen Pilot base and contains the accepted A/B source artifacts, frozen contracts, and prior intake evidence. Before use, the executor must prove unchanged shared-contract hashes and changed-path disjointness. If that audit fails, rebuild from `57fc65311d2cdf96a1f4b78b9a97c52d31a0c752` by deterministically reapplying the accepted A evidence and corrected B candidate. In either case, do not certify the prior target or later bookkeeping head and keep stale-base checks against the original contract epoch.

## File map

- Create `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/manifest.md`, `authorization-matrix.md`, `shared-contract-registry.md`, `recovery.md`, `measurement-table.md`, `invalidation-ledger.md`, `integration-ledger.md`, and `disposition.md`.
- Create `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/synthetic_characterization.py`; this is the only executable fixture changed by the continuation.
- Create `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/test_synthetic_characterization.py`; focused tests run the committed fixture itself.
- Create `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/lane-memo.md`, `milestone-receipt.md`, and `measurement-receipt.md`.
- Create fresh `certifiers/cert-a.md`, `cert-b.md`, and `cert-c.md` plus `recertifiers/` only if the bounded remediation requires one fresh generation.
- Do not modify production/runtime paths, shared contracts, Controller A files, or the historical Issue #15 evidence tree.

### Task 1: Freeze continuation identity and record RED evidence

**Files:**
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/manifest.md`
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/authorization-matrix.md`
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/shared-contract-registry.md`
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/invalidation-ledger.md`

**Interfaces:** Consumes the synchronized canonical SHA, frozen Pilot base, target SHA, historical disposition, and exact five shared-contract hashes. Produces `CONTINUATION_BASE_SHA`, run identity, policy matrix, and the explicit RED record consumed by Tasks 2–7.

- [ ] **Step 1: Verify refs and ancestry**

  Run:

  ```bash
  git fetch --prune origin
  git merge-base --is-ancestor 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752 da0eaa57e453a953bfdc2353288b1f032f875ba6
  git rev-parse origin/main origin/pilot-1/issue15-20260913
  ```

  Expected: frozen base is an ancestor; current refs are recorded without promoting either lineage.

- [ ] **Step 2: Record RED before changing the fixture**

  Run the historical command from the immutable target:

  ```bash
  git show da0eaa57e453a953bfdc2353288b1f032f875ba6:docs/portfolio-runs/run-20260913-issue15-pilot1/controllers/B/synthetic_characterization.py > /tmp/issue16-old-controller-b.py
  python3 /tmp/issue16-old-controller-b.py --mode two
  ```

  Record that the output has no machine-readable `overlap_observed`, no start/end interval evidence, and that the sequential implementation cannot prove the corrected claim. This is the required RED baseline; the separate threaded snippet in `remediation-1.md` is not accepted as executable evidence.

- [ ] **Step 3: Commit the planning/run ledger only after the RED record is complete**

  Use a continuation branch descended from the frozen base (or a precisely recorded descendant whose unchanged contract hashes and path diff are proven), and commit only the new run metadata. Do not modify `main` or the historical run.

### Task 2: Write focused failing tests for the committed fixture contract

**Files:**
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/test_synthetic_characterization.py`

**Interfaces:** Tests invoke the sibling fixture with `subprocess.run([sys.executable, fixture, "--mode", "single|two"], check=True, capture_output=True, text=True)` and parse exactly one JSON object. They define the output contract for Task 3.

- [ ] **Step 1: Add failing assertions against the old behavior**

  Require `mode`, `useful_child_count`, `completed_tasks`, `task_records`, `overlap_observed`, `start_span_seconds`, `end_span_seconds`, `recovery`, and `schema_version`. Require two-controller output to contain exactly six unique task IDs (`A-B-01` … `B-B-03`), three records per controller, all terminal statuses `completed`, and `overlap_observed is True` based on intervals rather than wall-clock duration.

- [ ] **Step 2: Add deterministic recovery/accounting assertions**

  Require one declared injected interruption/recovery event with a stable event name, a bounded non-negative recovery duration, no duplicate completed task IDs, no missing expected IDs, and a stable sorted task-ID projection across repeated runs. The fixture must fail closed if a worker raises, a barrier breaks, a task is duplicated, or a task is missing.

- [ ] **Step 3: Run the focused test to verify RED**

  Run:

  ```bash
  python3 -m pytest docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/test_synthetic_characterization.py -q
  ```

  Expected: FAIL against the old sequential fixture because overlap and interval/accounting fields are absent.

### Task 3: Implement the minimal synchronized fixture

**Files:**
- Modify: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/synthetic_characterization.py`

**Interfaces:** Implement `run_single() -> dict[str, object]`, `run_two() -> dict[str, object]`, `task_records`, and a JSON `main()` output. Use only standard-library threads and bounded sleeps; no product imports, media, network, or provider calls.

- [ ] **Step 1: Implement explicit task semantics**

  Define two controller streams with exactly three expected task IDs each. Each worker waits on a start barrier, records `start_ns` immediately before synthetic work and `end_ns` immediately after it, and emits `controller_id`, `task_id`, `status`, and ordinal. The coordinator joins all workers and sorts records by `(controller_id, task_id)` for deterministic output.

- [ ] **Step 2: Implement machine-checkable overlap**

  Compute `overlap_observed = max(start_ns) < min(end_ns)` across the six successful records and include `start_span_seconds`, `end_span_seconds`, and an `overlap_pairs` list derived from interval intersection. Timing is supplemental; the interval records and predicate are the evidentiary proof.

- [ ] **Step 3: Implement deterministic recovery behavior**

  Represent the existing injected interruption as a named, local synthetic checkpoint/recovery event. Recovery must record `checkpoint_task_id`, `recovered=True`, and `recovery_seconds`; it must not alter expected task IDs or silently retry an already-completed task. Any worker/barrier failure returns a non-zero process exit and a structured error rather than a passing partial result.

- [ ] **Step 4: Run focused tests and static checks**

  Run the focused pytest command, then:

  ```bash
  python3 -m py_compile docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/synthetic_characterization.py
  git diff --check
  ```

  Expected: GREEN, with no changed production/runtime or shared-contract files.

### Task 4: Regenerate only invalidated Controller-B measurement evidence

**Files:**
- Modify: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/measurement-table.md`
- Modify: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/invalidation-ledger.md`
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/measurement-receipt.md`

**Interfaces:** Consumes the committed fixture and its JSON schema from Task 3. Produces new `MEASURED` output and an assertion-level mapping from superseded Issue #15 rows to retained rows.

- [ ] **Step 1: Run the canonical command against the committed fixture itself**

  Run the exact checked-in path twice for single and two modes, capture stdout/stderr and exit status, and hash the fixture plus command/configuration. The receipt must prove that the command executed the immutable candidate file, not an inline snippet or copied `/tmp` file.

- [ ] **Step 2: Record machine-readable evidence**

  Store the JSON output or a content-addressed output record containing task IDs, status, start/end timestamps or monotonic deltas, overlap predicate, interval pairs, recovery event, and useful-child count. Record timing as supplemental context only.

- [ ] **Step 3: Mark invalidated evidence precisely**

  Invalidate the Issue #15 corrected threaded rerun values (`0.025204 s`, `0.025227 s`) and the prose-only overlap assertion because they were not emitted by the committed fixture. Revalidate them only if the new command reproduces them; otherwise replace them with the new `MEASURED` values. Keep Controller-A readiness, frozen contracts, path ownership, stale-base/semantic-conflict counts, and unrelated historical receipts as `MATCHED` where their dependencies are unchanged. Mark the old B concurrency-derived topology inference superseded pending fresh certification.

### Task 5: Rebuild a minimal immutable portfolio candidate

**Files:**
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/controllers/B/milestone-receipt.md`
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/integration-ledger.md`
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/recovery.md`

**Interfaces:** Consumes unchanged Controller-A candidate/receipt identities and shared-contract hashes from Issue #15 plus the new Controller-B candidate and measurement receipt. Produces one immutable integration candidate descended from `PILOT_BASE_SHA`.

- [ ] **Step 1: Revalidate stale-base and contract bindings**

  Prove the new B candidate is based on the frozen Pilot base or a precisely justified descendant with no changed-path intersection in shared contracts. Recompute all five contract hashes and record the exact `PILOT_BASE_SHA`; do not reuse `da0eaa5` as a certified SHA.

- [ ] **Step 2: Intake only the affected B cone plus unchanged A evidence**

  Apply candidates deterministically from the frozen base, preserving A's accepted receipt as matched and adding the new B fixture/evidence. Reject undeclared path overlap, schema drift, identity drift, or a non-reproducible command. No full Pilot replay is needed because A, contracts, authorization, and integration semantics are not in the invalidated dependency cone.

- [ ] **Step 3: Record recovery and candidate identities**

  Define `CERTIFICATION_TARGET_SHA` as the exact immutable integration commit for fresh certification, not the later bookkeeping head. Record checkpoint/recovery evidence and a rollback pointer; do not push or integrate into canonical `main`.

### Task 6: Fresh bounded certification

**Files:**
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/certifiers/cert-a.md`
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/certifiers/cert-b.md`
- Create: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/certifiers/cert-c.md`

**Interfaces:** All lanes inspect the same immutable `CERTIFICATION_TARGET_SHA`; they are read-only and write unique memos. A checks authority/packet compliance; B checks fixture reproducibility, accounting, overlap proof, invalidation, contracts, and stale-base identity; C checks tests, static hygiene, forbidden side effects, and durable evidence.

- [ ] **Step 1: Run exactly three independent certifiers in parallel**

  Each memo must state reviewed SHA, frozen base, commands run, evidence class, blockers, and verdict. Certifier B must execute the committed canonical command itself and reject any prose-only or inline-script proof.

- [ ] **Step 2: Allow one fresh recertification generation only if needed**

  Union justified blockers once. If a blocker is directly caused by the new fixture, permit one bounded remediation and rerun only the affected tests/measurement/certification cone. Do not reopen Controller A or architecture. If the same blocker remains, terminal verdict is `PILOT_1_NEEDS_WORK`.

### Task 7: Closeout and topology disposition

**Files:**
- Modify: `docs/portfolio-runs/run-20260913-issue16-pilot1-concurrency-closure/disposition.md`

- [ ] **Step 1: Define identities exactly**

  `CERTIFIED_CANDIDATE_SHA` is the immutable integration commit on which all required certifiers pass. `CLOSEOUT_HEAD_SHA` is a later evidence/bookkeeping commit, if any, and is never substituted for the candidate. `REMOTE_DURABILITY` is the independently fetched remote ref/SHA after a non-force push, if remote durability is separately authorized; no remote push is authorized by this planning task.

- [ ] **Step 2: Permit `KEEP_2_CONTROLLERS` only on direct reproducible evidence**

  The result may be `PILOT_1_COMPLETE` with `KEEP_2_CONTROLLERS` only if the committed fixture reports six unique useful children, deterministic completion/recovery, machine-readable interval overlap, no forbidden side effects, and all three certifiers pass. This directly certifies the two-controller measurement; it does not justify expansion to three or four.

- [ ] **Step 3: Preserve unresolved observations**

  Keep real `/usr/bin/bwrap` + `/usr/bin/python3.11`, real archive/corpus outcomes, model feasibility, provider behavior, heavy representative local-process contention, archive-scale performance, production promotion, and canonical-main integration as `NOT_OBSERVED`.

## Rerun decision summary

- Controller A: no rerun; its source candidate, readiness receipt, path ownership, and contract bindings remain outside the invalidated B fixture cone, subject to fresh static intake checks.
- Controller B: characterization and evidence regeneration only; no full milestone redesign and no full Pilot replay unless a certifier finds a dependency outside the declared B cone.
- Portfolio integration: use `da0eaa57e453a953bfdc2353288b1f032f875ba6` only after an explicit ancestry/contract/path audit; otherwise rebuild the minimal integration from frozen `PILOT_BASE_SHA` with unchanged A evidence plus the corrected B candidate. Neither choice permits canonical-main integration.
- Previous measurements: retain unchanged identity/contract/integration facts as `MATCHED`; invalidate only the corrected threaded wall-clock/overlap rows and any topology inference depending on them until replaced by command-derived `MEASURED` evidence.

## Self-review gates

- [ ] Every required user question is answered by a task or the rerun decision summary.
- [ ] No step depends on an inline snippet as evidence; the canonical command executes the committed fixture.
- [ ] No production/runtime behavior, shared contract, canonical `main`, or historical Issue #15 artifact is modified.
- [ ] No three-controller experiment or full Pilot replay is authorized by this plan.
- [ ] A fresh terminal verdict is limited to `PILOT_1_COMPLETE` or `PILOT_1_NEEDS_WORK` under the existing contract.
