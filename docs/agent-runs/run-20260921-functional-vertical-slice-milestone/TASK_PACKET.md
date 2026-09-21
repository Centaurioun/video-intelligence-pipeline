# TASK PACKET — Functional Vertical Slice Milestone Implementation

**Packet ID:** `VIP-FVS-MILESTONE-IMPLEMENTATION-20260921`  
**Executor:** fresh Codex main orchestrator  
**Execution branch:** `integration/functional-vertical-slice-v1`  
**Base:** `main@e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`  
**Owner-approved design:** `fa4faddbbc1e579fba516259ac5c61709046b331`  
**Implementation plan:** `58e7ff113676f3b7852d2c0037d5c76bf75cb2e5`  
**Throughput protocol:** `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`

---

## 1. Milestone — do not return after internal tasks

This Goal owns the **entire first Functional Vertical Slice milestone**:

```
local/synthetic source
  -> Gate-0 inventory/source identity
  -> persistent semantic retrieval
  -> ranked candidate
  -> measured source-native PTS refinement
  -> explicit EditorialDecision
  -> versioned EditPlanRevision
  -> local/synthetic render
  -> independent verification + QC
  -> digest-bound receipt
  -> working CLI
```

The five implementation-plan tasks are **internal work units**, not user-visible Goals.

Do not return to the owner after Task 1, 2, 3, 4, a child result, a review, or a routine fix.

Continue until the milestone terminal condition in §12 is reached, or a hard stop in §13 occurs.

---

## 2. Required Superpowers routing

Use installed Superpowers directly.

At Goal start:
- `using-git-worktrees`
- `dispatching-parallel-agents`

For implementation behavior:
- `test-driven-development`
- `systematic-debugging` on unexpected failures
- `subagent-driven-development` where a dependency-bound unit/fix loop benefits from its implementer→review lifecycle
- `requesting-code-review` for the final whole-branch review
- `receiving-code-review` for final findings
- `verification-before-completion`

**Scheduling override:** independent implementation lanes with exclusive file ownership MAY run concurrently in isolated worktrees under the owner-approved rolling-frontier protocol. Do not force all five plan tasks into a serial user-facing loop merely because the SDD skill's default task runner is serial.

Use SDD inside dependency-bound lanes and fix/review loops; use parallel-agent dispatch for independent lane ownership.

---

## 3. Main/child model and context contract

### Main Codex
- GPT-5.6 Luna / Medium
- orchestrator / scheduler / integrator / adjudicator / verifier only
- no substantive coding if a child can own it
- keep main context compact

### Every child
- GPT-5.6 Luna / Medium
- clean context (`fork_turns: "none"` where supported)
- no nested delegation
- exclusive scope/ownership
- detailed work file-backed
- terminal response is a compact pointer envelope

Compact child envelope:

```
STATUS=
LANE=
HEAD=
REPORT=
CHANGED_PATHS=
TESTS=
BLOCKERS=
DEFERRED=
```

When terminal:
- verify the envelope/evidence
- immediately remove from active schedule
- use `close_agent` if available
- otherwise mark `TERMINAL_INACTIVE` and never reuse it

---

## 4. Rolling-frontier scheduler

Maintain a dependency graph and continuously refill the ready frontier.

Target approximately **8–16 useful concurrent lanes** when that many independent scopes are available.

The harness may support more. Do not create duplicate/overlapping work merely to fill slots.

Do not wait for a whole wave if one completed dependency unlocks useful work.

Main owns:
- shared contracts
- merge/cherry-pick order
- conflict resolution via delegated integration/fix lanes
- final branch state

Children must not independently merge to canonical main.

---

## 5. Initial parallel frontier

After creating the isolated FVS integration worktree and verifying the base, dispatch as many of these as are dependency-safe **in the same initial scheduling turn**.

### Lane A — Gate-0 source adapter
Own:
- `src/vip_fvs/source_adapter.py`
- `tests/vip_fvs/unit/test_source_adapter.py`

Implement Plan Task 1 by TDD.

### Lane B — persistent-index dependency extraction/import
Own the minimum imported persistent-index implementation closure required by the approved design.

Source:
`93f5d362091555937bf00ed221bb8dc24d656573`

Do not rewrite the search engine.

Run its focused regression tests in isolation.

### Lane C — retrieval adapter
Own:
- `src/vip_fvs/retrieval_adapter.py`
- `tests/vip_fvs/unit/test_retrieval_adapter.py`

Implement Plan Task 2 against the exact pinned persistent-index interfaces.

It may inspect the pinned ref directly while Lane B prepares the dependency closure.

### Lane D — Gate-3 functional dependency extraction
Own the minimum complete Gate-3 dependency closure required by the FVS.

Source functional lineage:
`d02186627ddb48113b79ddd97022dfc5062200bf`
with accepted functional code identified by the plan.

Do not transplant governance/history wholesale.

Run focused Gate-3 import/regression smoke.

### Lane E — refinement adapter
Own:
- `src/vip_fvs/refinement_adapter.py`
- `tests/vip_fvs/unit/test_refinement_adapter.py`

Implement Plan Task 3 against the pinned Gate-3 interfaces.

Must preserve source-native PTS/timebase and VFR refusal semantics.

### Lane F — editorial/edit-plan bridge
Own:
- `src/vip_fvs/editorial_plan.py`
- `tests/vip_fvs/unit/test_editorial_plan.py`

Implement Plan Task 4 against the pinned Gate-3 interfaces.

### Lane G — synthetic fixture recipes and fixture helpers
Own:
- `tests/vip_fvs/fixtures/README.md`
- `tests/vip_fvs/fixtures/cfr_4s_shape.json`
- `tests/vip_fvs/fixtures/vfr_nonuniform.json`
- any test-only helper file exclusively needed to materialize those recipes under `tmp_path`

No generated media committed.

### Lane H — coordinator/CLI skeleton
Own:
- `src/vip_fvs/__init__.py`
- `src/vip_fvs/cli.py`
- initial `src/vip_fvs/coordinator.py`

Implement only the stable public signatures from the approved plan:
- `run_vertical_slice(...)`
- CLI `main(argv)`

It may leave dependency wiring behind explicit internal interfaces until later frontier nodes land, but no placeholder behavior may be committed as a passing implementation.

---

## 6. First integration frontier

As initial lanes complete:

1. verify each child commit/test evidence;
2. integrate clean independent commits onto the FVS branch in dependency-safe order;
3. run import/syntax/focused tests;
4. immediately dispatch newly unblocked lanes.

Useful next lanes include:

### Lane I — coordinator render/QC/receipt completion
Complete Plan Task 5's coordinator using the integrated Task 1–4 interfaces.

Own only coordinator-level wiring and its unit tests.

### Lane J — end-to-end integration test
Own:
- `tests/vip_fvs/integration/test_vertical_slice.py`

Test the full CFR and VFR local/synthetic path.

### Lane K — CLI subprocess acceptance
Own a dedicated CLI acceptance test if it can remain conflict-free; otherwise fold it into Lane J after integration.

### Lane L — source/provenance adversarial checks
Attack:
- stale/replaced source path
- digest mismatch
- logical revision/digest ambiguity
- source mutation

Fix only within an explicitly assigned owner lane; otherwise return findings to main for routing.

### Lane M — temporal/VFR adversarial checks
Attack:
- nominal-FPS shortcut
- nonuniform PTS
- wrong stream/timebase
- semantic timestamp accidentally becoming binding

### Lane N — editorial/export-authority adversarial checks
Attack:
- missing decision
- synthetic-human authority leakage
- overlap
- synthetic plan becoming export eligible

### Lane O — receipt/verifier/QC adversarial checks
Attack:
- verifier disagreement
- QC non-PASS
- artifact digest mismatch
- missing NOT_OBSERVED states
- source before/after digest mismatch

### Lane P — cross-subsystem import/regression check
Run the exact focused Gate-0 + persistent-index + Gate-3 regression subsets from the plan against the integrated branch.

This lane does not own production code unless main explicitly reassigns a failure cluster.

---

## 7. Continuous failure handling

If tests fail, group failures by independent root-cause domain.

Use `systematic-debugging` before fixes.

Dispatch independent failure clusters in parallel with exclusive ownership.

Do not return to owner for:
- ordinary failing tests
- import conflicts
- fixture bugs
- adapter bugs
- review findings classified `DEFERRED_HARDENING` or `NIT`

Do not create a certification wave.

For repeated failures:
- after 3 root-cause-confirmed failed fixes in the same load-bearing subsystem, treat it as a hard architectural blocker and stop per §13.

---

## 8. Review policy for this milestone

Per-lane/task review is lightweight and code-focused.

Do not create long durable reviewer memos.

Review output should be file-backed scratch + compact pointer envelope.

Blocking classes:
- `BLOCKING_FUNCTIONAL`
- `BLOCKING_HARD_BOUNDARY`

Non-blocking:
- `DEFERRED_HARDENING`
- `NIT`

At the end, run **one whole-branch review** against the owner-approved design and implementation plan.

A small number of focused review lanes MAY run in parallel if useful (for example functional correctness, temporal/provenance invariants, and test/integration quality), but this is not certification and does not create repeated review generations.

Union findings once, dispatch at most one bounded final fix wave for load-bearing defects, then one scoped re-review.

---

## 9. Hard constraints

Preserve:

- source media immutability
- semantic/model timestamp is candidate evidence only
- exact boundaries use measured source-native integer PTS + timebase
- never infer VFR frame location as seconds × nominal FPS
- explicit editorial decision before edit-plan authority
- source/provenance identity throughout the chain
- synthetic plan remains non-production / non-export-eligible
- fail-closed verifier/QC/receipt behavior

Not authorized in this milestone:

- protected/archive media
- provider/cloud calls
- model download
- Gate promotion
- real production export
- Stage-B/macOS recovery
- Gate-1 winner selection
- Gate-2 scale/reliability expansion
- destructive Git
- canonical-main write/merge

Use deterministic fake embeddings and synthetic/dev-local fixtures.

---

## 10. Progress ledger

Maintain **one compact local milestone ledger**, not one GitHub memo per lane.

Record only:
- lane start/terminal state
- commit(s)
- test evidence
- blocking findings
- deferred-hardening one-liners
- main rulings

The ledger exists to survive main-context compaction.

Do not stream lane reports into main context.

---

## 11. Required final verification

Before milestone completion claim, freshly run at minimum:

```
git diff --check
PYTHONPATH=src:. pytest tests/vip_fvs -q
```

Run all focused Gate-0/persistent-index/Gate-3 regression subsets named by the approved implementation plan.

Run the actual CLI on the synthetic/local acceptance scenario:

```
PYTHONPATH=src:. python -m vip_fvs.cli run   --source <fixture>   --query "target phrase"   --index-root <tmp-index>   --fake-embedder   --scenario cfr_4s_shape
```

Also exercise the VFR scenario.

Verify:
- source digest unchanged
- deterministic retrieval
- semantic candidate non-binding
- measured refinement binding only through source-native PTS/timebase
- explicit editorial decision
- structurally valid but non-export-eligible synthetic plan
- render attribution exact
- verifier agrees
- QC passes
- receipt is digest-bound and fail-closed
- no provider/network/model download/protected-media activity occurred

---

## 12. Milestone terminal condition

Return `FVS_MILESTONE_FUNCTIONAL` only when:

1. all five plan implementation units are integrated;
2. the developer-facing CLI works on the local/synthetic CFR acceptance scenario;
3. VFR temporal protection passes;
4. focused subsystem regressions pass;
5. final whole-branch review has no unresolved load-bearing finding;
6. remaining findings are only explicitly deferred hardening/nits;
7. branch is pushed to `origin/integration/functional-vertical-slice-v1`;
8. canonical main remains unchanged.

Do **not** stop merely because an internal task or wave completed.

---

## 13. Hard stop / owner return conditions

Return early only for:

- explicit authorization needed for provider/cloud/protected-media/model download/real export;
- destructive/irreversible Git or source operation;
- 3 failed root-cause-confirmed fixes exposing an architecture problem;
- immutable authority/design/plan contradiction that makes all implementation paths ambiguous;
- no safe dependency path forward.

Ordinary engineering problems are not owner-return conditions.

---

## 14. Terminal envelope

On milestone success return only:

```
FVS_MILESTONE_DISPOSITION=FUNCTIONAL
BRANCH=integration/functional-vertical-slice-v1
HEAD=<sha>
IMPLEMENTATION_UNITS=5/5
CLI=<working command>
FVS_TESTS=<summary>
SUBSYSTEM_REGRESSIONS=<summary>
FINAL_REVIEW=<PASS or concise residual>
DEFERRED_HARDENING=<compact list or none>
CANONICAL_MAIN_CHANGED=NO
PROVIDER_NETWORK_ACTIVITY=NO
MODEL_DOWNLOAD=NO
PROTECTED_MEDIA=NO
NEXT_PRODUCT_MILESTONE=<one sentence>
```

On a legitimate hard stop return:

```
FVS_MILESTONE_DISPOSITION=BLOCKED
BRANCH=integration/functional-vertical-slice-v1
HEAD=<sha>
COMPLETED_UNITS=<n>/5
BLOCKER=<exact load-bearing blocker>
EVIDENCE=<compact pointer>
SAFE_WORK_COMPLETED=<compact summary>
NEXT_REQUIRED_OWNER_DECISION=<one sentence>
```

Do not paste full child reports or the full ledger into chat.

---

## 15. Owner authorization recorded after plan review

**Owner approval received:** 2026-09-21

The owner explicitly approved:

- the frozen five-unit implementation plan at
  `58e7ff113676f3b7852d2c0037d5c76bf75cb2e5`;
- milestone-sized execution of the entire Functional Vertical Slice;
- rolling-frontier parallel subagent execution inside that milestone;
- Codex GPT-5.6 Luna / Medium for the main orchestrator and every child;
- continuous execution without returning after ordinary internal tasks,
  reviews, fixes, or child completions.

This approval authorizes product implementation **within the bounds of this
packet** on `integration/functional-vertical-slice-v1`.

It does NOT authorize:
- canonical-main merge/write;
- protected/archive media;
- provider/cloud activity;
- model download;
- destructive Git;
- production export;
- Gate promotion.

The execution method selected by the owner is the hybrid described by this
packet:

> rolling-frontier parallel agents for dependency-safe independent lanes,
> plus Superpowers subagent-driven-development/TDD/review loops inside
> dependency-bound implementation and remediation work.

The executor must not ask the owner to reconfirm this already-approved plan
or execution method.

