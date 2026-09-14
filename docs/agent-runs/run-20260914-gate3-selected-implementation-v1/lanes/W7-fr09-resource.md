# Lane W7-fr09-resource

## 1. Lane identity

- RUN ID: `run-20260914-gate3-selected-implementation-v1`
- LANE ID: `W7-fr09-resource`
- KIND: GREEN (FR-09 — resource consistency, whole-suite timing, stale-lease recovery)
- EXACT BASE SHA: **`f9580b429ff43fe9e44f969ca086062a9e3cd810`** (verified with `git rev-parse HEAD`).
  The SHA printed in the lane packet, `f9580b4be0e05e95ba0b4d5c4a8a5d7ac2e0ad9b`, **does not exist in
  this repository**: `git cat-file -t f9580b4be0e05e95ba0b4d5c4a8a5d7ac2e0ad9b` →
  `fatal: git cat-file: could not get object info`. The actual HEAD value above is the base for every
  observation in this memo.
- BRANCH: `green/W7-fr09-resource`
- WORKTREE: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/W7-fr09-resource`
- HEAD SHA after this commit: reported in the chat handoff (this memo is part of that commit).
- Write mode: exactly two writable paths — `src/gate3/lease.py` and this memo. `receipt.py` and
  `scripts/run-gate3-suite.sh` are **not** written (root-reserved; exact hunks requested in §6).

## 2. Scope and question answered

I was asked to make `tests/gate3/test_fr09_resource_recovery.py` green without weakening any
assertion: (1) resource consistency recomputed from the observed fields against the policy ceilings
so that a contradiction blocks, (2) blob-declared ceilings and `configured_concurrency > 1` rejected,
(3) wall/disk/concurrency overage as explicit negative evidence in both `Lease.evidence()` and the
receipt, (4) `Lease.evidence()` unable to claim completed timing while held, plus owner attribution,
`suite_completed` and per-phase information, with `Lease(attempt_id=, run_id=)` and
`phase_enter`/`phase_exit`, (5) a lock that carries `owner_pid`/`attempt_id` plus run/acquisition
identity instead of `''`, (6) deterministic recovery of a provably dead stale owner while a live owner
still blocks (concurrency = 1), and (7) the two `ALREADY_PASSES` positive controls preserved.

I implemented `src/gate3/lease.py` in full. I did **not** write `src/gate3/receipt.py` (FR-07/W12-owned),
did **not** write `scripts/run-gate3-suite.sh` (single-writer, now root-owned), did not touch schemas,
did not edit any test, used no network, and spawned no subagents. The FR-09 receipt and runner hunks are
raised as `ROOT_RESERVED_EDIT_REQUEST`s (§6) and both were empirically proven in a throwaway `/tmp`
mirror of the tree (§6.3).

## 3. Authority read

Read at base SHA `f9580b429ff43fe9e44f969ca086062a9e3cd810` unless noted:

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (whole file;
   §2 absolute rules, §5 GREEN requirements, §6 memo format).
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/GREEN_PACKETS.md` — `## W7`
   (lines 53-64) and `root/R-02.a` / `R-02.f.2` in
   `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-02-cross-fr-rulings.md`.
3. `tests/gate3/test_fr09_resource_recovery.py` (whole file) and
   `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R09-fr09-resource-recovery.md`.
4. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L06-runmanifest-resource.md`.
5. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/reference/resource-policy-v2.origin-main.yaml`.
6. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4/FR-09, §2, §3, §5, §6, §8.
7. Scoped instructions: `AGENTS.md`, `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`.

Binding FR-09 text, `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:102-106`, quoted VERBATIM:

> ### FR-09 — Resource consistency, whole-suite timing, stale-lease recovery
> **Severity:** MAJOR
> **Affected:** `lease.py`, `scripts/run-gate3-suite.sh`, `receipt.py`, resource/lease/suite tests.
> **Required result:** resource consistency is recomputed; authoritative timing covers whole suite including final phase; lease records ownership/attempt and bounded stale-owner recovery while preserving concurrency=1.
> **Acceptance:** inconsistent resource evidence blocks; ceiling violations become negative evidence; live lease blocks; dead stale owner recovers deterministically.

Resource-ceiling authority, `reference/resource-policy-v2.origin-main.yaml`:
`heavy_local_exec.policy: SERIAL_OR_EXPLICIT_LEASE`,
`heavy_local_exec.max_concurrent_without_new_measurement: 1`,
`ffmpeg_or_model_heavy_exec.max_concurrent_without_new_measurement: 1`,
`same_gate_simultaneous_writer_controllers: 1`. Already consumed numerically by `src/gate3/lease.py:3`
as `WALL_CLOCK_CEILING_SECONDS=300;DISK_CEILING_MIB=256;MAX_CONCURRENCY=1`; I added no new ceiling
value.

R-02.a, quoted VERBATIM: "**`scripts/run-gate3-suite.sh` is a single-writer, root-serialized artifact
within P3.** FR-08 lands first; FR-09 branches from the SHA that already contains FR-08's runner
changes. Two writers must never hold that file simultaneously." — therefore I did not write the runner.

R-02.f.2 (additive, optional only) — there is **no** lease-evidence schema in `schemas/gate3/`
(observed: `ls schemas/gate3/` lists 12 schemas, none for lease evidence), so every new
`lease-evidence.json` key I added is additive-optional by construction and no schema change is needed.

## 4. Observed facts

All commands run from the lane worktree with `PYTHONPATH=src`; Python 3.14.7, darwin/arm64.

**F1 — the packet's base SHA is not an object here.** `git cat-file -t
f9580b4be0e05e95ba0b4d5c4a8a5d7ac2e0ad9b` → `fatal: git cat-file: could not get object info`;
`git rev-parse HEAD` → `f9580b429ff43fe9e44f969ca086062a9e3cd810`. The actual HEAD is used throughout.

**F2 — FR-09 RED at the actual base SHA, pristine tree.** Command
`git archive HEAD | tar -x -C /tmp/fr09-base && cd /tmp/fr09-base && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr09_resource_recovery -v`
→ `Ran 14 tests in 0.110s`, `FAILED (failures=12)`, 0 errors, 0 skips. All 12 named:
`test_dead_stale_owner_recovers_deterministically`, `test_lease_evidence_names_owner_and_attempt`,
`test_lock_records_owner_and_attempt_identity`, `test_concurrency_overage_is_negative_evidence`,
`test_configured_concurrency_above_authority_ceiling_is_rejected`,
`test_declared_ceilings_contradicting_policy_are_rejected`, `test_disk_overage_is_negative_evidence`,
`test_inconsistent_resource_evidence_blocks`, `test_wall_clock_overage_is_negative_evidence`,
`test_lease_evidence_cannot_claim_completed_timing_while_held`,
`test_lease_evidence_spans_the_final_phase`,
`test_runner_keeps_final_phase_inside_authoritative_close`. Verbatim samples:
`AssertionError: [] is not true : resource inconsistency was accepted: m3_blocked_by=None m3_would_be_claimable=True evidence_errors=[]`;
`AssertionError: Exception not raised`;
`AssertionError: Lease has no phase-tracking API; the authoritative artifact cannot span the final phase (run-gate3-suite.sh:26 closes before phase C at :30)`;
`AssertionError: lease API does not accept ownership/attempt identity: TypeError("Lease.__init__() got an unexpected keyword argument 'attempt_id'")`;
`AssertionError: 2125 not less than 1738 : the authoritative lease evidence is closed before the final phase runs`.

**F3 — the receipt trusts only `resource_failure`.** `src/gate3/receipt.py:38` gate tuple element:
`("RESOURCE_FAILURE",not isinstance(res,dict) or res.get("resource_failure") is None)`.
`observed_wall_clock_seconds`, `observed_peak_disk_mib`, `observed_max_heavy_children`,
`configured_concurrency` and `ceilings` are read nowhere.

**F4 — the runner was NOT fixed by W6.** `scripts/run-gate3-suite.sh:13` is `with lease:`; the
per-module loop is its body (lines 14-25). Line **26**
`ev=lease.evidence();complete=time.monotonic()-start` is at column 0, i.e. **outside** the `with`
block, and line **30** `rr=run(phase_c,120);executed.append(phase_c)` follows it. W6's commit
`94e6618` moved the **manifest** build/persist to lines 39-40, after phase C — verified with
`git show 94e6618 -- scripts/run-gate3-suite.sh`, whose hunk starts at `@@ -30,8 +30,26 @@` and never
touches lines 26-31. Measured offsets inside the extracted heredoc at the lane base:
authoritative close at index 1738, final-phase call at index 2125.

**F5 — measured runner behaviour at the lane base (unmodified runner, lease.py implemented).**
`bash scripts/run-gate3-suite.sh` → **exit 1** (12 failing modules, all other lanes' REDs plus this
lane's still-RED receipt tests), `modules_executed=53`, `modules_expected=53`,
`complete_suite_wall_clock_seconds=3.366605042014271`, and the persisted
`docs/gate3/evidence/lease-evidence.json` records `observed_wall_clock_seconds=3.3282081250217743`,
`suite_completed=true`, `phases=[]`, `observed_max_heavy_children=1`. The 0.0384 s shortfall is phase
C's execution: the authoritative artifact covers neither phase C's wall clock nor its concurrency
window.

**F6 — the FR-09 module after `lease.py` only (no receipt/runner hunk).**
`Ran 14 tests in 0.146s`, `FAILED (failures=7)`. All 7 lease-side tests pass, including both positive
controls; the remaining 7 are exactly the 6 receipt-side resource tests plus the runner-ordering test,
i.e. the two root-applied hunks. `tests.gate3.test_lease tests.gate3.test_suite_budget` → `Ran 5
tests`, `OK (skipped=1)`.

**F7 — both hunks proven in a `/tmp` mirror.** `/tmp/fr09-proof` = copy of `src tests schemas scripts
.gitignore` + my `lease.py` + the two requested hunks (applied by exact string replacement, each
`assert t.count(old)==1`). `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr09_resource_recovery
-v` → **`Ran 14 tests`, `OK`** (14/14). Mirror full discover `Ran 332 tests`, `FAILED
(failures=114, errors=2, skipped=1)`; failing modules are exactly the worktree's minus
`test_fr09_resource_recovery` (7 failures → 0) and minus 1 `test_fr07_receipt_claimability` failure
(7 → 6, the resource axis). **No module regressed and none appeared.**
(An earlier mirror run showed one `test_contract_compat` failure; root cause was the mirror lacking
`.gitignore` — the test asserts `pathlib.Path('.gitignore').is_file()` — not the hunks. After copying
`.gitignore` the failure disappeared; this is recorded because it was a real observed failure that I
debugged rather than assumed.)

**F8 — mirror runner with both hunks.** `bash scripts/run-gate3-suite.sh` in `/tmp/fr09-proof` →
exit 1 (other lanes' REDs), 53/53 modules, `complete_suite_wall_clock_seconds=3.4770465419860557`,
persisted artifact `observed_wall_clock_seconds=3.4333017919561826`, `suite_completed=true`,
`phases=["C"]`, `phase_windows=[{name:"C",seconds:0.03370174998417497,completed:true}]`,
`observed_max_heavy_children=1`; failure entries 11 (one per failing module, `test_fr09` absent).

**F9 — fresh-process ownership proof** (`/tmp/fr09-probe/probe.py`, real subprocesses):
`LIVE-OWNER lock content: {"acquired_at": 1789424078.772065, "attempt_id": "live-owner",
"owner_pid": 72523, "run_id": "probe-run"}`;
`LIVE-OWNER second acquisition: BLOCKED: lease held: owner_pid=72523 attempt_id='live-owner'`
(a genuinely separate process); the holder was then `SIGKILL`ed, leaving the lock behind:
`True content: {..."owner_pid": 72523...}`; a **fresh process** recovered it →
`{"lock_existed_after_release": true, "record": {"acquired_at": 1789424078.818798, "attempt_id":
"recovered-attempt", "owner_pid": 72525, "released_at": 1789424078.819393, "run_id": "probe-run",
"suite_completed": true}, "new_pid": 72525}`; cleanup → `lock present after cleanup: False`.

**F10 — no stray lock.** After every module run, the mirror runner run and the fresh-process probe,
both `<tempdir>/gate3-heavy-lease.lock` and `/tmp/gate3-heavy-lease.lock` report
`No such file or directory`. The authoritative runner leaves no lock (clean acquisition).

**F11 — static checks.** `python3
docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py
--repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check scope,blob` →
`changed_paths=29`, `[scope] PASS`, `[blob] PASS` (`MATCH
docs/architecture/CANONICAL_CONTRACTS.md: blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`),
`OVERALL: PASS`.

**F12 — full discover at the lane base + my `lease.py`, generated artifacts present.**
`PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` → `Ran 332 tests in
1.330s`, `FAILED (failures=122, errors=2)`. Failing modules (count of FAIL+ERROR): `test_fr05` 35,
`test_fr02` 12, `test_fr15` 11, `test_fr14` 11, `test_fr12` 10, `test_fr06` 10, `test_fr09` 7,
`test_fr07` 7, `test_fr13` 6, `test_fr04` 5, `test_fr03` 5, `test_fr01` 5. All non-FR-09 failures are
other lanes' REDs and are listed, not fixed. With `docs/gate3/` removed the same run reports
`failures=122, errors=2, skipped=1` (only `test_suite_budget.test_persisted_evidence_if_present`
changes from executed to skipped).

## 5. Analysis

1. **Recomputation (OBSERVED REPAIRED on the lease side; receipt hunk requested).** I added
   `resource_consistency_errors(record)` to `lease.py`, which recomputes from the observed fields
   against `WALL_CLOCK_CEILING_SECONDS`/`DISK_CEILING_MIB`/`MAX_CONCURRENCY`. Ceiling violations come
   first (`RESOURCE_CEILING_WALL_CLOCK_EXCEEDED` / `..._DISK_EXCEEDED` / `..._CONCURRENCY_EXCEEDED`),
   then structural contradictions (`RESOURCE_EVIDENCE_INCONSISTENT_CEILINGS` for a blob whose declared
   `ceilings` exceed the authority or are malformed, `RESOURCE_EVIDENCE_INCONSISTENT_<FIELD>` for a
   non-numeric observation, and `RESOURCE_EVIDENCE_INCONSISTENT_FAILURE_VERDICT` when
   `resource_failure is None` while the recomputation found a violation). The closed ceiling-first
   ordering is load-bearing: the RED asserts `errors[0]` matches `WALL…`/`DISK…`/`CONCURREN…`.
   **Missing observations are skipped, never treated as violations**, so legacy records stay
   admissible (`test_receipt.py` uses `{'resource_failure':None,'observed_max_heavy_children':1}`
   and must stay green).
2. **Declared ceilings / configured concurrency (OBSERVED REPAIRED).** A record may not declare
   inflated ceilings, and `configured_concurrency > MAX_CONCURRENCY` is rejected.
3. **Negative evidence (OBSERVED).** `Lease.evidence()` already derived `WALL_CLOCK_EXCEEDED` /
   `DISK_EXCEEDED` / `CONCURRENCY_EXCEEDED` when `resource_failure is None`; I kept that intact and
   the receipt hunk is what makes the consumer honour it. Both halves are asserted by the RED.
4. **Whole-suite timing (OBSERVED GAP on the runner; lease API repaired).** `evidence()` now returns
   `observed_wall_clock_seconds=None` and `suite_completed=False` while held, and
   `Lease.observed_wall_clock_seconds` **raises** while held. `phase_enter`/`phase_exit` record
   `phases` (str list) and `phase_windows` (name/seconds/completed). The runner-side close move is
   requested in §6.2; F4 shows W6 did not do it.
5. **Ownership/attempt identity (OBSERVED REPAIRED).** The lock is now JSON created with its full
   payload atomically (temp file + `os.link`, with an `O_EXCL`+write fallback):
   `{"owner_pid":<int>,"attempt_id":<str>,"run_id":<str|None>,"acquired_at":<float>}`. `evidence()`
   adds `owner_pid`, `attempt_id`, `run_id`, `lock_path`, `suite_completed`, `phases`, `phase_windows`.
6. **Dead-owner recovery vs live-owner block (OBSERVED REPAIRED + CONTROL).** On a failed exclusive
   create, `_lock_is_stale` decides: a record with `released_at` is free; otherwise a readable integer
   `owner_pid` is probed with `os.kill(pid,0)` — provably dead ⇒ stale, provably live ⇒ **never**
   stale; an unreadable/non-integer identity falls back to a bounded age
   (`STALE_LOCK_AGE_SECONDS = WALL_CLOCK_CEILING_SECONDS`). Recovery claims the stale inode with an
   atomic `os.rename`, re-creates exclusively, and raises
   `RuntimeError("lease held: stale-lock recovery lost the race")` if it loses, so two recoverers can
   never both hold. The live-owner guard is unchanged in effect (F9, P-1).
7. **Positive controls (OBSERVED GREEN).** `test_live_owner_blocks_second_acquisition` and
   `test_honest_baseline_chain_is_claimable` both pass (F6, F7).

**Lock persistence decision (INFER, recorded because R-09-12 forces it).** R-09-12 asserts the lock
file **still exists after `with lease:` exits** and names the new owner ("recovery removed the lock
without re-recording ownership"), while R09's own F7 asserts no stray lock remains after runs. These
two can only both hold if a *takeover* record survives release while a *clean* lease removes its
lock. I implemented exactly that: a cleanly acquired lease unlinks its own lock on release (verified
by `owner_pid`+`attempt_id` before unlinking); a lease that recovered a stale owner persists its
record with `released_at`/`suite_completed` added. `_lock_is_stale` treats a `released_at` record as
free, so a persisted takeover record never blocks a later acquisition. This is a deliberate
interpretation of an internally tense RED assertion, not a test edit.

## 6. Deliverable detail

### 6.1 Changed file

`src/gate3/lease.py` (34 → 177 lines). Added: `STALE_LOCK_AGE_SECONDS`, `_is_number`,
`_read_lock_record`, `_pid_is_provably_alive`, `_lock_owner_liveness`, `_lock_is_stale`,
`_describe_lock_owner`, `resource_consistency_errors`; `Lease.__init__` gains
`attempt_id`/`run_id`/`lock_path` and phase bookkeeping; `_lock_payload`,
`_write_lock_exclusive`, `_recover_stale_lock`, `_remove_owned_lock`, `_persist_released_record`;
`__enter__` recovers a provably stale lock; `__exit__` unlinks a clean lock or persists a takeover
record; `phase_enter`/`phase_exit`; `observed_wall_clock_seconds` raises while held; `evidence()`
gains the six new keys and refuses to report a completed wall clock while held.
No other path is changed. New `lease-evidence.json` keys are additive-optional (no lease schema
exists; R-02.f.2).

Before/after evidence: FR-09 module 12 failures → 7 (lease-side complete) → **14/14 OK** with the two
requested hunks applied in a `/tmp` mirror (F2, F6, F7). Adjacent modules unchanged:
`test_lease`+`test_suite_budget` `OK (skipped=1)`; full discover 122 failures/2 errors → mirror with
hunks 114 failures/2 errors, the delta being exactly `test_fr09` 7 and `test_fr07` 1 (F12, F7).

### 6.2 ROOT_RESERVED_EDIT_REQUEST #2 — `scripts/run-gate3-suite.sh` (root-owned per R-02.a)

Current lines 26-31 (column 0):

```
ev=lease.evidence();complete=time.monotonic()-start
if complete>WALL_CLOCK_CEILING_SECONDS:fails.append({'phase':'all','kind':'WALL_CLOCK_EXCEEDED'})
if (ev.get('observed_peak_disk_mib') or 0)>DISK_CEILING_MIB:fails.append({'phase':'all','kind':'DISK_EXCEEDED'})
if (ev.get('observed_max_heavy_children') or 0)>MAX_CONCURRENCY:fails.append({'phase':'all','kind':'CONCURRENCY_EXCEEDED'})
rr=run(phase_c,120);executed.append(phase_c)
if rr.returncode:fails.append({'module':phase_c,'phase':'C','kind':'FAILED','stderr':rr.stderr[-1000:]})
```

Intended replacement — the first five lines are appended **inside** the existing `with lease:` body
(1-space indent, after `lease.sample_disk()` at line 25), and the close stays **after** the `with`
block at column 0:

```
 lease.phase_enter('C');lease.heavy_child_enter()
 try:
  rr=run(phase_c,120);executed.append(phase_c)
 finally:
  lease.heavy_child_exit();lease.phase_exit('C');lease.sample_disk()
 if rr.returncode:fails.append({'module':phase_c,'phase':'C','kind':'FAILED','stderr':rr.stderr[-1000:]})
ev=lease.evidence();complete=time.monotonic()-start
if complete>WALL_CLOCK_CEILING_SECONDS:fails.append({'phase':'all','kind':'WALL_CLOCK_EXCEEDED'})
if (ev.get('observed_peak_disk_mib') or 0)>DISK_CEILING_MIB:fails.append({'phase':'all','kind':'DISK_EXCEEDED'})
if (ev.get('observed_max_heavy_children') or 0)>MAX_CONCURRENCY:fails.append({'phase':'all','kind':'CONCURRENCY_EXCEEDED'})
```

Placement rationale (the subtlety the root asked about): `lease.evidence()` must **not** move inside
the `with` block, because `observed_wall_clock_seconds` is `None` until `__exit__` sets
`_released_at` (and `Lease.observed_wall_clock_seconds` now raises while held). Phase C moves inside
the `with` body so the authoritative wall clock and `observed_max_heavy_children` cover it;
`ev=lease.evidence();complete=…` stays at column 0, now *after* phase C. Proven in the mirror:
F8 (`phases=["C"]`, phase-C window 0.0337 s, complete 3.477 ≥ evidence 3.433).

FR-09 runner-side item status at the lane base: (1) move authoritative close after the final phase —
**NOT done** (line 26 before line 30, F4); (2) keep phase C inside the lease accounting — **NOT
done** (phase C at column 0, outside `with lease:`); (3) record whole-suite completion + phase
inventory in the persisted artifact — **NOT done at base**; `lease.py` now supplies the keys and the
hunk above makes phase C appear; (4) wire the run's attempt identity into `Lease(...)` — **NOT done**
(`:12` passes no `attempt_id`/`run_id`); `lease.py` now always mints an attempt id so the lock/evidence
carry identity, but binding it to FR-08's manifest `attempt_id` is a cross-FR design item and is
**deliberately not** in this hunk; (5) per-phase timeouts — unchanged; phase C is a fixed 120 s and
phase B uses `remaining=300-elapsed`, and the "whole suite" ceiling now includes phase C (observed
total 3.37 s), so no timeout change is required; (6) `receipt.py` — request #1 below.

### 6.3 ROOT_RESERVED_EDIT_REQUEST #1 — `src/gate3/receipt.py` (FR-07/W12-owned)

**Insertion point:** line 6, immediately after `from gate3.evidence import is_verifier_produced`:

```
from gate3.lease import resource_consistency_errors
```

**Current line 37:** `    errors=re+me+rr+ae+de+disc_errors`
**Intended replacement (2 lines):**

```
    res_errors=resource_consistency_errors(res) if isinstance(res,dict) else []
    errors=re+me+rr+ae+de+disc_errors+res_errors
```

**Current line 38 gate element:**
`("RESOURCE_FAILURE",not isinstance(res,dict) or res.get("resource_failure") is None)`
**Intended replacement (inside the existing `gates=[...]` tuple, position unchanged):**

```
("RESOURCE_FAILURE",isinstance(res,dict) and not rr and not res_errors and res.get("resource_failure") is None)
```

Nothing else changes; `load_persisted_json` (IA-7) and the `kind="RESOURCE_EVIDENCE"` convention are
untouched. Verified in the mirror: this hunk alone turns the 6 receipt-side FR-09 tests green, keeps
`test_receipt.py::test_persisted_chain` green (legacy `{'resource_failure':None,...}` yields no
errors), and moves `test_fr07_receipt_claimability` from 7 to 6 failures via its `RESOURCE_AXIS`
(`m3_blocked_by == "RESOURCE_FAILURE"` is one of its admissible names).

## 7. Owned paths actually changed

- `src/gate3/lease.py` (modified)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/W7-fr09-resource.md` (this memo)

No other path was written. `git status --short` before commit: ` M src/gate3/lease.py` plus this memo.
The runner's generated `docs/gate3/` tree was created by the required `bash scripts/run-gate3-suite.sh`
run and was removed afterwards (untracked generated evidence, captured in §4 F5/F8).

## 8. Candidate-B mapping

Not in scope. FR-09 has no Candidate-B contribution in the contract §5 adoption matrix; B's two
DIRECT primitives are run-manifest-scoped (FR-08). No code was ported from
`src/gate3_challenger_b/**`.

## 9. Risks / NOT_OBSERVED

- `NOT_OBSERVED`: pid reuse. A stale record whose recorded pid has been recycled by a live process is
  treated as live and blocks. Recovery is therefore fail-closed against concurrency violations but
  could block indefinitely in that (untested) case.
- `NOT_OBSERVED`: concurrent recovery. The rename-claim + exclusive re-create reasoning is argued and
  the live-owner control is tested, but no two-simultaneous-recoverers race test was run.
- `NOT_OBSERVED`: the `os.link` hard-link path is the one exercised on this host (darwin/arm64 APFS);
  the `O_EXCL`+write fallback for filesystems without hard links is not exercised.
- `NOT_OBSERVED`: whether W12's receipt integration keeps this error-code spelling. IA-2 requires only
  a `RESOURCE.*(INCONSIST|CONTRADICT|CEILING)`-class code; I emit `RESOURCE_CEILING_*` and
  `RESOURCE_EVIDENCE_INCONSISTENT_*` and W12 is free to rename without breaking the module.
- Residual: `observed_max_heavy_children` remains `None` when no heavy child was ever entered
  (legacy `self._max or None`). `resource_consistency_errors` skips `None`; note that
  `test_suite_budget.test_persisted_evidence_if_present` compares that field with `assertLessEqual`,
  which would `TypeError` on `None` — the authoritative runner always enters at least one heavy child
  (observed `1`), so this only bites a hand-written artifact. Left as-is to avoid changing a legacy
  shape not in FR-09's scope.
- Residual: runner-side attempt identity (§6.2 item 4) is unimplemented; the lease mints its own id.
- `NOT_OBSERVED`: the protected archive, provider/cloud calls, model downloads — none were touched.
- The `docs/gate3/` artifacts produced by the required runner run were deleted before commit; the
  persisted `lease-evidence.json` for both states is quoted verbatim in §4 F5/F8.

## 10. Handoff

- Status: `src/gate3/lease.py` implemented and verified; memo written; both root-reserved hunks
  delivered with exact text and proven in a `/tmp` mirror.
- Verdict: **FR-09 lease-side COMPLETE; FR-09 module reaches 14/14 `OK` once the two requested
  root-applied hunks are applied (proven in `/tmp/fr09-proof`). Awaiting root application of
  `receipt.py` (W12/FR-07-A) and `scripts/run-gate3-suite.sh`.**
- FR-09 RED: 12 failures at base `f9580b42…` (F2); 7 after `lease.py` (F6); 0 in the mirror with both
  hunks (F7).
- Full suite: `Ran 332 tests`, `failures=122, errors=2` — 12 failing modules, all other lanes' REDs
  plus this lane's now-green-after-hunks set (F12). Runner: exit 1, 53/53 modules, 12 failing modules
  at base; the authoritative wall clock excludes phase C at base (3.3666 vs 3.3282) and includes it
  under the hunk (3.4770 vs 3.4333) (F5, F8).
- Positive controls: live-owner block and honest-baseline claimability both green; fresh-process
  dead-owner recovery proven (F9).
- No stray lock remains (F10).
- Blockers: none of mine. Two root-reserved edits requested (§6.2 runner, §6.3 receipt).
