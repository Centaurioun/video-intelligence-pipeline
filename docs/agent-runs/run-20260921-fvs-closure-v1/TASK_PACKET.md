# TASK PACKET — FVS Closure v1

**Packet ID:** `VIP-FVS-CLOSURE-V1-20260921`  
**Executor:** fresh Codex main orchestrator  
**Primary root:** `/Users/yusuf/Repos/video-intelligence-pipeline`  
**Execution branch:** `integration/functional-vertical-slice-v1`  
**Control branch:** `control/fvs-closure-v1`  
**Owner-approved design:** `fa4faddbbc1e579fba516259ac5c61709046b331`  
**Owner-approved implementation plan:** `58e7ff113676f3b7852d2c0037d5c76bf75cb2e5`  
**Repository execution policy:** `main@483aa6737df128486d1592b9d7334fce9506fb23`

---

## 1. Goal

Close the remaining load-bearing gaps in the Functional Vertical Slice and return only when the milestone is genuinely functional or a true hard stop is reached.

The FVS milestone already has all five implementation units present locally. The previous run stopped at local HEAD:

`3cbf7d89a6637d8eca8ed2e794bcb25f8c06b35f`

The currently observed remote execution branch is older:

`origin/integration/functional-vertical-slice-v1@c3c7420dd14004451ef6d827369ad72176065972`

The previous final review identified two load-bearing blockers:

1. **Source/provenance bypass:** refinement measures a newly generated synthetic MP4 rather than the Gate-0-inventoried source descriptor/provenance chain.
2. **Receipt derivation bypass:** receipt/manifest status is manually serialized instead of being re-derived through the Gate-3 receipt/verifier authority path.

Evidence pointer from the prior run:

`docs/agent-runs/run-20260921-functional-vertical-slice-milestone/lanes/WHOLE_REREVIEW.md`

The previous run also reported:
- all 5 implementation units present;
- `tests/vip_fvs`: 40 passed;
- Gate-0 inventory, persistent retrieval, Gate-3 ingress/refinement, editorial planning, synthetic render, verifier attestation, QC, CFR/VFR integration tests, and no-fake CLI fail-closed behavior present;
- canonical main unchanged.

Do not trust that report alone; verify locally.

---

## 2. Start synchronization is mandatory

Before substantive work or child dispatch:

1. read `AGENTS.md`;
2. read:
   - `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
   - `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
   - `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`
3. run `git fetch --prune origin`;
4. verify canonical `main` vs `origin/main`;
5. locate the registered local worktree/branch for `integration/functional-vertical-slice-v1`;
6. inspect its dirty state and HEAD.

If the local execution branch is the expected ahead-only lineage containing `3cbf7d89...` and the push is non-destructive:

- run the required secret/task safety checks;
- push that local execution HEAD to `origin/integration/functional-vertical-slice-v1`;
- fetch and verify local/remote equality **before new substantive implementation**.

If the local execution branch is different, dirty, missing, diverged, or remote has advanced:
- preserve both sides;
- diagnose non-destructively;
- make all recoverable authorized work remotely durable through a safe execution/recovery ref where possible;
- do not reset, rebase, force-push, auto-stash, or clean.

A synchronization issue is not permission to discard the previous 31-minute implementation.

---

## 3. Main / child model

Main and every child: **GPT-5.6 Luna / Medium**.

Main is:
- scheduler;
- dependency/frontier manager;
- adjudicator;
- integrator;
- remote-checkpoint owner;
- verifier.

Main should not spend long stretches doing delegable coding or analysis.

Children:
- clean context;
- no nested delegation;
- narrow exclusive ownership or read-only question;
- detailed work file-backed;
- code/tests in commits;
- compact terminal envelope only;
- terminal child leaves active frontier immediately.

Use `close_agent` if available; otherwise mark `TERMINAL_INACTIVE` and never reuse.

---

## 4. Superpowers routing

Use:
- `dispatching-parallel-agents`
- `systematic-debugging` before fixes
- `test-driven-development` for behavior changes
- `subagent-driven-development` inside dependency-bound implementation/fix loops
- `requesting-code-review`
- `receiving-code-review`
- `verification-before-completion`

Use `using-git-worktrees` where isolated implementation/review worktrees are required.

Do not reopen brainstorming/writing-plans; the design and plan are already owner-approved.

---

## 5. Initial torrent frontier

After start synchronization, launch the useful independent read-only/diagnostic lanes together. Target approximately 8–12 useful children initially; grow toward 12–20 only if the dependency graph exposes real independent work.

### Lane A — source-binding root-cause trace
Trace actual runtime data flow from:
Gate-0 inventory/source descriptor -> retrieval hit -> FVS refinement -> Gate-3 measurement.

Identify exactly where a new synthetic MP4 replaces or bypasses the inventoried source.

Return:
- root cause;
- exact files/symbols;
- minimal correction boundary;
- tests that should fail before the fix.

### Lane B — receipt/verifier root-cause trace
Trace:
run manifest -> verifier attestation -> QC -> Gate-3 receipt builder/verifier -> final FVS summary.

Identify where manually authored status bypasses authoritative re-derivation.

Return:
- root cause;
- exact authoritative Gate-3 functions;
- minimal correction boundary;
- tests that should fail before the fix.

### Lane C — source/provenance contract audit
Read-only audit of existing Gate-0/FVS/Gate-3 source identity and digest fields.

Determine the exact binding that must survive:
inventory -> retrieval -> refinement -> plan -> render -> receipt.

### Lane D — receipt authority contract audit
Read-only audit of Gate-3 receipt/runmanifest/verify APIs and tests.

List the smallest truthful path that produces receipt status only from attributable persisted evidence.

### Lane E — temporal/VFR regression map
Inspect existing FVS/Gate-3 VFR tests and identify any missing test that could allow the source substitution bug while still passing temporal assertions.

### Lane F — end-to-end fixture provenance map
Inspect CFR/VFR fixtures and synthetic media generation.

Separate:
- media generated as the actual inventoried test source;
- media generated only as downstream render output.

Identify any naming/path ambiguity.

### Lane G — final-review finding reproduction
Independently reproduce both prior final-review blockers from the current local execution HEAD.

Do not propose fixes until reproduced.

### Lane H — regression/test impact map
Map the focused test sets that must be rerun after each blocker fix:
- FVS;
- relevant Gate-0;
- persistent index;
- relevant Gate-3.

---

## 6. Fix frontier

Once root causes are confirmed, dispatch independent implementation owners if file ownership can be separated safely.

### Fix lane S — inventoried-source binding
Own the smallest production/test surface necessary to ensure:

- the exact source inventoried by Gate-0 is the source whose measured PTS evidence authorizes refinement;
- retrieval source digest/path maps to that same source;
- no regenerated synthetic proxy can silently become temporal authority;
- source digest before/after remains unchanged;
- VFR behavior remains source-native.

TDD required:
- add/red test reproducing current bypass;
- implement minimal correction;
- focused GREEN;
- relevant regressions.

### Fix lane R — authoritative receipt derivation
Own the smallest production/test surface necessary to ensure:

- final receipt/status is derived through the existing Gate-3 receipt/verifier path;
- caller-authored/manual status cannot manufacture success;
- verifier disagreement or QC non-PASS fails closed;
- persisted manifest/evidence is re-read/re-derived where the Gate-3 contract requires it.

TDD required:
- add/red test reproducing current manual-serialization bypass;
- implement minimal correction;
- focused GREEN;
- relevant regressions.

If both fixes must touch the same load-bearing file, do not run overlapping writers. Keep one implementation lane active and use parallel read-only/test-design children around it.

---

## 7. Continuous remote checkpoints

After each coherent accepted integration batch:

1. integrate child commit(s) into the execution branch;
2. run focused checks;
3. run secret scan / ensure no generated media, DB, venv, cache, secrets, or sensitive artifact is staged;
4. fetch origin;
5. normal push of `integration/functional-vertical-slice-v1`;
6. fetch and verify remote contains the checkpoint.

Do not wait until the end to make safe progress remotely visible.

Do not push disposable per-child branches unless needed for recovery.

---

## 8. Adversarial / regression frontier after fixes

Once the fixes integrate, dispatch independent validation lanes in parallel.

At minimum:

### V1 — source identity adversarial
Attack:
- same path, different bytes;
- same bytes, different logical revision;
- replaced indexed file;
- render output substituted for source.

### V2 — temporal authority adversarial
Attack:
- semantic timestamp treated as exact;
- wrong stream;
- wrong timebase;
- nonuniform/VFR PTS;
- seconds × nominal FPS shortcut.

### V3 — receipt/verifier adversarial
Attack:
- forged/manual success status;
- missing verifier evidence;
- verifier disagreement;
- QC failure;
- artifact digest mismatch.

### V4 — editorial/export authority
Attack:
- missing editorial decision;
- synthetic-human leakage;
- synthetic plan marked export-eligible;
- overlap.

### V5 — persistent-index regression
Verify deterministic ordering, generation/model-space identity, source SHA/path, integer PTS/timebase, fake-embedder local-only behavior.

### V6 — Gate-0 regression
Verify inventory/source immutability, digest/revision mapping and policy/custody behavior used by the slice.

### V7 — Gate-3 focused regression
Run the Gate-3 ingress/refinement/editorial/plan/render/verifier/QC/receipt subset named by the approved implementation plan.

### V8 — full FVS CLI / integration
Run CFR and VFR full paths plus no-fake fail-closed path.

Parallelize these where resource use and file ownership allow.

---

## 9. Integration-validation child

Before final whole-branch review, dispatch one clean-context integration-validation child.

It should inspect the assembled execution branch as a consumer, not as an implementer:

- run the full FVS acceptance surface;
- verify source/provenance chain;
- verify receipt derivation;
- verify no unauthorized network/provider/model download/protected-media activity;
- produce a compact report.

If it finds load-bearing failures, route them through systematic-debugging/fix lanes without owner interruption unless a hard-stop rule applies.

---

## 10. Final whole-branch review

Run one broad whole-branch review against:

- owner-approved design `fa4fadd...`;
- implementation plan `58e7ff...`;
- the two reproduced blockers;
- the current execution branch diff from the FVS base.

Review focus:
- functional correctness;
- source/provenance continuity;
- source-native temporal authority;
- receipt/verifier truthfulness;
- synthetic/non-production boundary;
- test adequacy.

Do not create a certification wave.

If the final review has load-bearing findings:
- union them once;
- dispatch one bounded fix wave, or independent fix lanes only when ownership is truly disjoint;
- run one scoped re-review.

Non-load-bearing `DEFERRED_HARDENING` and `NIT` findings do not block FVS functional closure.

---

## 11. Required final verification

Freshly run at minimum:

```
git diff --check
PYTHONPATH=src:. pytest tests/vip_fvs -q
```

Also run every Gate-0/persistent-index/Gate-3 focused regression command named by the approved implementation plan.

Run the actual CLI on both synthetic/local scenarios:

```
PYTHONPATH=src:. python -m vip_fvs.cli run \
  --source <cfr-fixture> \
  --query "target phrase" \
  --index-root <tmp-index> \
  --fake-embedder \
  --scenario cfr_4s_shape
```

and the VFR scenario.

Verify:

- inventoried source == refinement measurement authority;
- source digest unchanged;
- deterministic retrieval;
- semantic candidate remains non-binding;
- measured source-native integer PTS/timebase is the only binding temporal evidence;
- explicit editorial decision;
- synthetic plan remains non-export-eligible;
- render attribution exact;
- verifier re-derives and agrees;
- QC passes;
- receipt is derived from authoritative persisted evidence and fails closed;
- no provider/network/model download/protected-media activity.

---

## 12. End synchronization

Before final response, whether success or blocked:

1. integrate every accepted safe result;
2. persist the compact milestone ledger/blocker evidence;
3. run task-specific verification + secret checks;
4. fetch origin;
5. push `integration/functional-vertical-slice-v1` normally;
6. fetch again;
7. require local execution HEAD == remote execution HEAD;
8. separately verify canonical `main` vs `origin/main`;
9. do not merge execution branch to main.

A blocked terminal response with safe authorized work left only locally violates this packet unless remote sync itself is the blocker.

---

## 13. Terminal success

Return success only when:

- the two prior load-bearing blockers are closed;
- all five FVS implementation units remain integrated;
- FVS tests and focused subsystem regressions pass;
- CFR and VFR CLI acceptance pass;
- final whole-branch review has no unresolved load-bearing defect;
- execution branch is pushed and local/remote equal;
- canonical main is unchanged by this Goal.

Terminal success disposition:

`FVS_CLOSURE_DISPOSITION=FUNCTIONAL`

---

## 14. Hard stops

Return early only for:

- provider/cloud/protected-media/model-download/real-production-export authorization boundary;
- destructive/irreversible operation;
- three root-cause-confirmed failed fixes in the same load-bearing subsystem exposing architectural failure;
- immutable authority contradiction leaving every path forward ambiguous;
- remote durability cannot be achieved safely.

Ordinary test failures, import bugs, merge conflicts inside isolated execution worktrees, review findings, fixture problems, and non-load-bearing hardening are not owner-return conditions.

---

## 15. Terminal envelope

On success return only:

```
FVS_CLOSURE_DISPOSITION=FUNCTIONAL
BRANCH=integration/functional-vertical-slice-v1
HEAD=<sha>
REMOTE_HEAD=<sha>
LOCAL_REMOTE_EQUAL=YES
PRIOR_BLOCKERS_CLOSED=2/2
FVS_TESTS=<summary>
SUBSYSTEM_REGRESSIONS=<summary>
CFR_CLI=<PASS>
VFR_CLI=<PASS>
FINAL_REVIEW=<PASS or concise non-blocking residuals>
DEFERRED_HARDENING=<compact list or none>
CANONICAL_MAIN_CHANGED=NO
CANONICAL_MAIN_SYNC=<sha/equality>
PROVIDER_NETWORK_ACTIVITY=NO
MODEL_DOWNLOAD=NO
PROTECTED_MEDIA=NO
NEXT_PRODUCT_MILESTONE=<one sentence>
```

On legitimate hard stop return only:

```
FVS_CLOSURE_DISPOSITION=BLOCKED
BRANCH=integration/functional-vertical-slice-v1
HEAD=<sha>
REMOTE_HEAD=<sha or unobserved>
LOCAL_REMOTE_EQUAL=<YES|NO>
PRIOR_BLOCKERS_CLOSED=<n>/2
BLOCKER=<exact blocker>
EVIDENCE=<compact pointer>
SAFE_WORK_PUSHED=<YES|NO>
CANONICAL_MAIN_CHANGED=NO
NEXT_REQUIRED_OWNER_DECISION=<one sentence>
```

Do not paste full reports, diffs, or child transcripts into chat.
