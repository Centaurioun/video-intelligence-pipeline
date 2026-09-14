# Lane R09-fr09-resource-recovery

## 1. Lane identity

- RUN ID: `run-20260914-gate3-selected-implementation-v1`
- LANE ID: `R09-fr09-resource-recovery`
- KIND: RED (tests only)
- EXACT BASE SHA: `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` (verified via `git rev-parse HEAD`)
- BRANCH: `red/R09-fr09-resource-recovery`
- WORKTREE: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R09-fr09-resource-recovery`
- HEAD SHA after commit: the lane's final commit on `red/R09-fr09-resource-recovery`; this memo
  names no frozen SHA because the memo is part of that commit. The exact head SHA is reported in
  the lane's chat handoff and is verifiable with `git log --oneline -1` on the lane branch.
- Write mode: exactly two writable paths — the new RED module and this memo. No production, runner, or schema edit.

## 2. Scope and question answered

I was asked to author FR-09 RED coverage that fails at the base SHA for the intended authority-derived
reason, covering: (1) inconsistent resource evidence must block, (2) resource consistency must be
recomputed from observed fields rather than trusted from the written blob, (3) ceiling violations must
become negative evidence, (4) authoritative timing must cover the whole suite including the final
phase, (5) the lease must record ownership/attempt identity, (6) a provably dead stale owner must
recover deterministically while a live owner still blocks (concurrency = 1), and (7) positive controls
must stay green. I did **not** author FR-08 (or any other FR's) tests, did not edit
`scripts/run-gate3-suite.sh` (single-writer, R-02.a), did not edit `src/**`, did not edit
`schemas/gate3/run_manifest.json` (FR-10-owned), did not touch the network, and did not spawn
subagents. I did not run the authoritative runner (it would write into `docs/gate3/`).

## 3. Authority read

Read in this order, all at base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (whole file; §2 absolute rules, §4 RED acceptance, §6 memo format).
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L06-runmanifest-resource.md` (whole file; §4.4–4.6 observed FR-09 behaviour, §5 G6–G11, §6 R-09-1..R-09-5 RED designs with observed failure text, §7 write-collision list).
3. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4/FR-09 (verbatim below), plus §2 frozen invariants, §3 evidence classes, §6 dependency constraints, §8 test discipline.
4. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/reference/resource-policy-v2.origin-main.yaml` (whole file).
5. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-02-cross-fr-rulings.md` (whole file; **R-02.a** single-writer runner, **R-02.f.2** additive-optional schema deltas).
6. Scoped instructions: `AGENTS.md`, `tests/gate3/AGENTS.md`.

Binding FR-09 text, `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:102-106`, quoted VERBATIM at base SHA
`1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:

> ### FR-09 — Resource consistency, whole-suite timing, stale-lease recovery
> **Severity:** MAJOR
> **Affected:** `lease.py`, `scripts/run-gate3-suite.sh`, `receipt.py`, resource/lease/suite tests.
> **Required result:** resource consistency is recomputed; authoritative timing covers whole suite including final phase; lease records ownership/attempt and bounded stale-owner recovery while preserving concurrency=1.
> **Acceptance:** inconsistent resource evidence blocks; ceiling violations become negative evidence; live lease blocks; dead stale owner recovers deterministically.

Resource-ceiling authority, `reference/resource-policy-v2.origin-main.yaml`: `heavy_local_exec.policy:
SERIAL_OR_EXPLICIT_LEASE`, `heavy_local_exec.max_concurrent_without_new_measurement: 1`,
`ffmpeg_or_model_heavy_exec.max_concurrent_without_new_measurement: 1`,
`same_gate_simultaneous_writer_controllers: 1`. Consumed numerically by `src/gate3/lease.py:3`
(`WALL_CLOCK_CEILING_SECONDS=300`, `DISK_CEILING_MIB=256`, `MAX_CONCURRENCY=1`) and mirrored in the
reconciliation as "owner ceilings 300 s / 256 MiB / concurrency 1".

R-02.a quoted VERBATIM: "**`scripts/run-gate3-suite.sh` is a single-writer, root-serialized artifact
within P3.** FR-08 lands first; FR-09 branches from the SHA that already contains FR-08's runner
changes. Two writers must never hold that file simultaneously."

## 4. Observed facts

All commands run from the lane worktree with `PYTHONPATH=src`; Python 3.14.7, darwin/arm64.

**F1 — the resource gate reads only `resource_failure`.**
`src/gate3/receipt.py:38`:
`("RESOURCE_FAILURE", not isinstance(res,dict) or res.get("resource_failure") is None)`.
`observed_wall_clock_seconds`, `observed_peak_disk_mib`, `observed_max_heavy_children`,
`configured_concurrency` and `ceilings` — all written by `src/gate3/lease.py:33` — are never read,
compared to their own ceilings, or cross-checked anywhere in `src/`. Command:
`grep -n "resource_failure" src/gate3/receipt.py` → only line 38.
Consequence, observed by my RED at base SHA: an otherwise honest, fully claimable chain plus a
resource record with `wall = 9999 s`, `disk = 9000 MiB`, `resource_failure = None` produces
`m3_would_be_claimable=True`, `m3_blocked_by=None`, `evidence_errors=[]`. Verbatim observed:
`AssertionError: [] is not true : resource inconsistency was accepted: m3_blocked_by=None m3_would_be_claimable=True evidence_errors=[]`.

**F2 — the lock file is empty; there is no owner/attempt identity.** `src/gate3/lease.py:15`
(`os.open(str(_lock_path()),os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.close(fd)`) creates a zero-byte file.
Probe at base SHA: `lock exists: True | content: ''`. `lease-evidence.json` keys at base SHA
(observed): `['ceilings','configured_concurrency','observed_max_heavy_children','observed_peak_disk_mib','observed_wall_clock_seconds','resource_failure']`
— no `owner_pid`, no `attempt_id`, no `lock_path`. `Lease.__init__` accepts only
`evidence_dir`/`watched_dir` (`TypeError: Lease.__init__() got an unexpected keyword argument 'attempt_id'`).

**F3 — a stale lock blocks forever.** `src/gate3/lease.py:16` raises `RuntimeError("lease held")`
unconditionally on `FileExistsError`; there is no liveness probe and no bounded recovery. `__exit__`
(`:18`) unlinks the lock, so a killed owner leaves it permanently.

**F4 — the authoritative artifact closes before the final phase.** `scripts/run-gate3-suite.sh:26`
(`ev=lease.evidence();complete=time.monotonic()-start`) precedes `:30`
(`rr=run(phase_c,120);executed.append(phase_c)`). Measured read-only offsets inside the embedded
python: authoritative close at index 1602, final-phase call at index 1989. Phase C also runs outside
`lease.heavy_child_enter()`, so it is inside neither the authoritative wall clock nor the lease's
concurrency accounting. `src/gate3/lease.py:27-34` records no phase inventory and no whole-suite
completion fact; `lease.evidence()` returns the same key set while the lease is held and after it is
released, and `lease.observed_wall_clock_seconds` returns a float while the lease is held (no guard).

**F5 — the two intended positive controls already hold.** At base SHA a live owner blocks a second
acquisition (`RuntimeError`), and an honest in-budget chain with an honest resource record is
claimable (`evidence_errors == []`, `m3_blocked_by is None`).

**F6 — regression baseline.** Command
`PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` at base SHA **without** the
new module: `Ran 79 tests ... OK (skipped=1)` (the skip is the pre-existing
`test_suite_budget.test_persisted_evidence_if_present`, which skips because `docs/gate3/` does not
exist). **With** the new module: `Ran 93 tests ... FAILED (failures=12, skipped=1)` and every failure
is in `tests/gate3/test_fr09_resource_recovery.py` (verified: no non-FR-09 failure lines).

**F7 — no stray lock.** After every run, `ls` of `<tempdir>/gate3-heavy-lease.lock` and
`/tmp/gate3-heavy-lease.lock` reports `No such file or directory`; `git status --short` shows only
`?? tests/gate3/test_fr09_resource_recovery.py`.

## 5. Analysis

Numbered per requirement; OBSERVED vs INFER labelled.

1. **Inconsistent resource evidence blocks (OBSERVED GAP).** The written blob's own `resource_failure`
   is the only trusted input (F1). The contract requires consistency to be *recomputed*; today a
   contradiction between declared failure state and observed values is invisible. All four
   recomputation REDs fail at base for this reason.
2. **Recompute from observed fields, not the blob (OBSERVED GAP).** A record may declare its own
   inflated `ceilings` (`wall_clock_seconds = 30000`) and be accepted, because `ceilings` is never
   compared against `WALL_CLOCK_CEILING_SECONDS` etc. Same for `configured_concurrency > MAX_CONCURRENCY`.
   INFER: the recomputation must compare the record's declared ceilings and configured concurrency
   against the policy authority, not against themselves.
3. **Ceiling violations become negative evidence (OBSERVED).** `lease.evidence()` (`:29-32`) *does*
   derive a failure from `wall`/`peak_disk_mib`/`_max` when `resource_failure is None`; that half
   already works and is left untouched. What is missing is the consumer: `build_receipt` never reads
   the derived failure, so an over-ceiling record with an explicit `resource_failure=None` is
   claimable (F1). The REDs therefore assert both halves of the acceptance clause: negative evidence
   exists in the lease record **and** the receipt blocks on it.
4. **Whole-suite timing including the final phase (OBSERVED GAP).** The runner closes the
   authoritative artifact at `:26` while phase C runs at `:30` (F4). Per R-02.a and the lane packet I
   did not edit the runner; the same gap is expressed at the public `Lease` API (cannot report a
   completed wall clock while work is still inside the lease; must carry a phase inventory and a
   whole-suite completion fact) plus one read-only ordering assertion over the runner source. INFER:
   the runner-side fix is a GREEN item (memo §9).
5. **Ownership/attempt identity (OBSERVED GAP).** Lock content is `''`; evidence has no owner/attempt
   keys; `Lease` accepts no attempt identity (F2).
6. **Dead stale owner recovers deterministically; live owner blocks (OBSERVED GAP + CONTROL).** F3
   shows no recovery path. F5 shows the live-owner control already holds; it is preserved as a RED
   module test so a loose recovery implementation cannot silently violate concurrency = 1.
7. **Deterministic recovery must not create a second writer.** Because the lock dir is a fixed shared
   path, every RED that mints state there snapshots and restores it per test and a module-level
   `tearDownModule` removes any residual lock (F7). The dead-owner RED seeds a JSON lock stamped with
   an `acquired_at` ten wall-clock ceilings in the past and a pid that is provably not a live process,
   so recovery is provable under either a liveness rule or a bounded-age rule.

## 6. Deliverable detail — RED designs and observed failures

New module: `tests/gate3/test_fr09_resource_recovery.py` (14 tests: 12 RED, 2 ALREADY_PASSES
positive controls). Command:

```
cd <worktree> && PYTHONPATH=src python3 -m unittest tests.gate3.test_fr09_resource_recovery -v
```

Observed at base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:
`Ran 14 tests in 0.120s` — `FAILED (failures=12)`, **0 errors, 0 skips**.

The two resource-consistency REDs and the three ceiling REDs all run against one **real honest
chain** built once per test (`_honest_chain`: fixture → `refine` → `run_verification` →
`measurement_record` → `build_discriminating_report` → a resource record produced by a released
`Lease`); only the resource JSON load is injected per case (`mock.patch.object` on
`gate3.receipt.load_persisted_json`, kind-scoped), so the block can only come from resource
recomputation. `test_honest_baseline_chain_is_claimable` proves the baseline is otherwise claimable.

| # | Test (module `TestFr09*`) | Setup / assertion | Observed base-SHA failure (verbatim) |
| --- | --- | --- | --- |
| R-09-1 | `TestFr09ResourceConsistency.test_inconsistent_resource_evidence_blocks` | honest chain + `wall=9999.0`, `disk=8960.0`, `children=1`, `resource_failure=None`; assert a `RESOURCE.*(INCONSIST\|CONTRADICT\|CEILING)` error, `m3_would_be_claimable is False`, `m3_blocked_by == 'RESOURCE_FAILURE'` | `AssertionError: [] is not true : resource inconsistency was accepted: m3_blocked_by=None m3_would_be_claimable=True evidence_errors=[]` |
| R-09-2 | `...test_declared_ceilings_contradicting_policy_are_rejected` | `wall=301`, `failure=None`, blob declares `ceilings.wall_clock_seconds=30000`, `disk_mib=25600`; assert resource inconsistency error | `AssertionError: [] is not true : resource inconsistency was accepted: m3_blocked_by=None m3_would_be_claimable=True evidence_errors=[]` |
| R-09-3 | `...test_configured_concurrency_above_authority_ceiling_is_rejected` | `configured_concurrency=3`, `observed_max_heavy_children=3` (`MAX_CONCURRENCY=1`), `failure=None`; assert inconsistency error | same as R-09-2 |
| R-09-4 | `...test_wall_clock_overage_is_negative_evidence` | real lease forced to `wall = 300 + 5` s; assert `evidence()['resource_failure']` non-null and matches `WALL.*(EXCEED\|CEIL\|VIOLAT)`; then a receipt record with that overage and `failure=None` must block with the same code | `AssertionError: [] is not true : resource inconsistency was accepted: m3_blocked_by=None m3_would_be_claimable=True evidence_errors=[]` |
| R-09-5 | `...test_disk_overage_is_negative_evidence` | `peak_disk_mib = 257`; assert non-null failure matching `DISK.*(...)` and a blocking receipt | same as R-09-4 |
| R-09-6 | `...test_concurrency_overage_is_negative_evidence` | two `heavy_child_enter()`; assert non-null failure matching `CONCURREN.*(...)` and a blocking receipt | same as R-09-4 |
| R-09-7 | `TestFr09WholeSuiteTiming.test_lease_evidence_cannot_claim_completed_timing_while_held` | inside `with lease:` assert `lease.observed_wall_clock_seconds` raises, and `evidence()` never reports `suite_completed is True`; after release assert `suite_completed is True` | `AssertionError: Exception not raised` |
| R-09-8 | `TestFr09WholeSuiteTiming.test_lease_evidence_spans_the_final_phase` | `phase_enter("B")/phase_exit("B")`, `phase_enter("C")`, `sleep(0.02)`, `phase_exit("C")`; assert `phases` contains `"C"`, `suite_completed is True`, wall clock ≥ 0.02 s | `AssertionError: Lease has no phase-tracking API; the authoritative artifact cannot span the final phase (run-gate3-suite.sh:26 closes before phase C at :30)` (from the caught `AttributeError: 'Lease' object has no attribute 'phase_enter'`) |
| R-09-9 | `TestFr09WholeSuiteTiming.test_runner_keeps_final_phase_inside_authoritative_close` | read-only parse of `scripts/run-gate3-suite.sh`; assert the `run(phase_c...)` call index < the `lease.evidence(` call index | `AssertionError: 1989 not less than 1602 : the authoritative lease evidence is closed before the final phase runs (run-gate3-suite.sh:26 closes while phase C runs at :30), so it covers neither the final phase's wall clock nor its concurrency accounting` |
| R-09-10 | `TestFr09LeaseOwnership.test_lock_records_owner_and_attempt_identity` | `Lease(..., attempt_id='fr09-attempt', run_id='fr09-run')`, hold, read lock file; assert JSON record with int `owner_pid`, `attempt_id == 'fr09-attempt'`, and `run_id` or `acquired_at` | `AssertionError: lease API does not accept ownership/attempt identity: TypeError("Lease.__init__() got an unexpected keyword argument 'attempt_id'")` |
| R-09-11 | `...test_lease_evidence_names_owner_and_attempt` | after release, assert `evidence()['owner_pid'] == os.getpid()`, `attempt_id == 'fr09-attempt'`, non-empty `lock_path` | same as R-09-10 |
| R-09-12 | `...test_dead_stale_owner_recovers_deterministically` | seed the lease's own lock path with `{owner_pid: <provably nonexistent>, attempt_id: 'dead-owner', acquired_at: now - 10*300}`; a new `Lease` must acquire; the re-written lock must name the new owner pid and attempt | same as R-09-10 (the `_attempt_lease` API guard fails before the recovery assertion) |

**ALREADY_PASSES (reported, not counted as RED).** Both are required positive controls that must stay
green under GREEN:

| # | Test | Control asserted | Base result |
| --- | --- | --- | --- |
| P-1 | `TestFr09LeaseOwnership.test_live_owner_blocks_second_acquisition` | nested `Lease` on the same lock path raises `RuntimeError` (concurrency = 1) | `... ok` |
| P-2 | `TestFr09ResourceConsistency.test_honest_baseline_chain_is_claimable` | honest chain + honest in-budget resource record → `evidence_errors == []`, `m3_blocked_by is None`, `m3_would_be_claimable is True` | `... ok` |

**Failure-reason classification.** R-09-1..6 and R-09-9 fail on a behavioral assertion (contradictory
resource evidence accepted; phase ordering wrong). R-09-7 fails on a behavioral assertion
(`Exception not raised`). R-09-8 fails on a missing capability converted to an explicit `self.fail`
with the authority reason. R-09-10..12 fail on an explicit `test.fail("lease API does not accept
ownership/attempt identity: ...")` conversion of the absent FR-09 interface — a stated required
capability, not an import error, typo, or missing helper. Zero `ERROR`s, zero skips.

## 7. Owned paths actually changed

- `tests/gate3/test_fr09_resource_recovery.py` (created)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R09-fr09-resource-recovery.md` (this memo)

No other path was written. `git status --short` before commit: `?? tests/gate3/test_fr09_resource_recovery.py`
plus this memo.

## 8. Candidate-B mapping

Not in scope for this lane. The FR-09 resource surface has no Candidate-B contribution in the
contract §5 adoption matrix (B's two DIRECT primitives are run-manifest-scoped and belong to FR-08).
This lane's tests are TEST_ONLY-style authority-derived coverage authored from FR-09's acceptance
clause, not ported from `tests/gate3_challenger_b/**`.

## 9. Risks / NOT_OBSERVED and INTERFACE_ASSUMED

### INTERFACE_ASSUMED (every assumed interface, with its base-SHA evidence)

- **IA-1** `receipt.build_receipt` outcome fields `evidence_errors` (list[str]), `m3_blocked_by`
  (str | None), `m3_would_be_claimable` (bool). Public keys today at `src/gate3/receipt.py:43`; read,
  not invented.
- **IA-2** the recomputed resource failure carries ≥1 error code whose text names the RESOURCE
  evidence surface plus its mode. The tests match case-insensitively on
  `RESOURCE.*(INCONSIST|CONTRADICT|CEILING)` so GREEN may choose the exact code string. **Recommended
  GREEN code: `RESOURCE_EVIDENCE_INCONSISTENT`** (as designed by L06 R-09-1).
- **IA-3** the declared failure for an overage names the ceiling: `WALL`, `DISK`, `CONCURRENCY`
  (the strings already produced by `src/gate3/lease.py:30-32`).
- **IA-4** the lock is a JSON object carrying `owner_pid` (int) and `attempt_id` (str) and at least one
  of `run_id`/`acquired_at`. GREEN may nest these; the tests search the whole object.
- **IA-5** `Lease.evidence()` gains `owner_pid` (== the acquiring process's pid), `attempt_id`,
  `lock_path`, plus a whole-suite completion fact named exactly **`suite_completed`** (bool) and a
  phase inventory named exactly **`phases`** (list containing the phase labels passed to
  `phase_enter`).
- **IA-6** `Lease(..., attempt_id=..., run_id=...)` keyword support and `Lease.phase_enter(name)` /
  `Lease.phase_exit(name)`.
- **IA-7** `receipt.build_receipt` keeps loading persisted JSON through
  `gate3.receipt.load_persisted_json` (module attribute) with the `kind="RESOURCE_EVIDENCE"`
  convention; the tests patch that hook to inject exact records. If GREEN renames or inlines it, the
  six resource tests will fail for a non-authority reason and must be re-pointed by the GREEN lane.

### Runner-side items FR-09 GREEN must change (single-writer, R-02.a — not edited here)

1. Move the authoritative close after the final phase: `lease.evidence()`/`complete` must be computed
   after `run(phase_c, ...)` at `scripts/run-gate3-suite.sh:30`, so the artifact's wall clock includes
   phase C.
2. Keep phase C inside the lease's accounting: either run the final phase inside
   `with lease:` or record its phase window through the new phase API, so `observed_max_heavy_children`
   covers it.
3. Record whole-suite completion in the persisted artifact (`suite_completed=True`, `phases` including
   the final phase) so the receipt's recomputation can consume it — satisfies R-09-9 and makes the
   artifact self-describing for RT-04.
4. Wire ownership/attempt: construct the lease with the run's attempt identity, so the lock record and
   `lease-evidence.json` carry `owner_pid`/`attempt_id` (FR-08 supplies the per-attempt identity).
5. Adjust the per-phase timeouts if phase C now consumes the 300 s budget (authority says "whole
   suite", so phase C is inside the ceiling).
6. `src/gate3/receipt.py` (FR-07-owned; root applies the FR-09 hunk per R-02.a): recompute resource
   consistency from the observed fields and the policy ceilings, append the
   `RESOURCE_EVIDENCE_INCONSISTENT`-class error, and make the resource gate fail closed. Add any new
   resource keys to `lease-evidence.json` only as additive-optional (R-02.f.2); `runmanifest` schema
   changes are FR-08/FR-10-owned.

### Risks / NOT_OBSERVED

- `NOT_OBSERVED`: the authoritative runner was never executed in this worktree (would write into
  `docs/gate3/`); R-09-9 is a static read-only parse of the runner source, and no end-to-end
  whole-suite wall-clock measurement was taken.
- `NOT_OBSERVED`: cross-platform stale-lock semantics (pid reuse, `/tmp` mount behaviour) were not
  measured. The RED seeds a provably nonexistent pid **and** a far-past `acquired_at`, so GREEN may
  adopt either a liveness rule or a bounded-age rule; the memo does not mandate one.
- `NOT_OBSERVED`: whether the dead-owner RED's 20 ms final-phase sleep is a stable lower bound on very
  slow machines — it is asserted with `assertGreaterEqual(wall, 0.02)` against a measured 0.02 s
  sleep, so scheduling noise only makes it more true.
- Risk: IA-7 — if GREEN relocates the receipt's JSON load hook, the six resource tests need
  re-pointing; this is recorded so GREEN treats it as an interface question, not a test weakening.
- Risk: a loose stale-lease recovery that deletes any lock could violate concurrency = 1; P-1 is the
  hard guard and must stay green.
- Risk: `src/gate3/receipt.py` is FR-07-owned, so the FR-09 receipt hunk must be applied by the root
  as part of FR-09 integration (R-02.a), not by a concurrent third writer.

## 10. Handoff

- Status: RED module authored and empirically verified; memo written.
- RED command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr09_resource_recovery -v` →
  `Ran 14 tests`, `FAILED (failures=12)`, 0 errors, 0 skips.
- RED proven failing: R-09-1..R-09-12 (all 12, at base SHA `1ef3d1c8…`, each for the intended
  authority-derived reason).
- ALREADY_PASSES: P-1 `test_live_owner_blocks_second_acquisition`,
  P-2 `test_honest_baseline_chain_is_claimable` — required positive controls; must remain green.
- Regression: full discover at base SHA is `Ran 79 tests … OK (skipped=1)`; with this module
  `Ran 93 tests … FAILED (failures=12, skipped=1)` with every new failure inside this module.
- No stray lock: confirmed after every run (`<tempdir>/gate3-heavy-lease.lock` and
  `/tmp/gate3-heavy-lease.lock` absent).
- Verdict: **FR-09 CONFIRMED STATIC_REPAIR_REQUIRED at base SHA; RED complete and integrated-ready;
  no counter-evidence that any FR-09 acceptance clause is already satisfied.**
- Blockers: none. Next action: GREEN implements the six runner-side items and the receipt
  recomputation hunk above (single-writer sequencing per R-02.a) and keeps P-1/P-2 green.
