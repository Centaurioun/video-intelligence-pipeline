# TASK PACKET — Local Semantic Pilot Implementation Milestone v1

**Packet ID:** `VIP-LOCAL-SEMANTIC-IMPLEMENTATION-V1-20260921`  
**Executor:** fresh Codex main orchestrator  
**Primary root:** `/Users/yusuf/Repos/video-intelligence-pipeline`  
**Execution branch:** `integration/local-semantic-pilot-v1`  
**Execution base:** `integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`  
**Control branch:** `control/local-semantic-pilot-implementation-v1`  
**Owner-approved design:** `planning/local-semantic-pilot-v1@767b0f1b4fdad147ca4314076ca0829772f49a5d`  
**Owner-approved implementation plan:** `planning/local-semantic-pilot-implementation-plan-v1@528b3a3a32eb68fa95f8e485a4f3785483dbef4a`  
**Canonical-main authority at packet creation:** `ec2a223cb127852bc3f1f1e1841bc04a9a66e56f`

---

## 1. Owner authorization

The owner explicitly approved the exact written design and the exact seven-unit implementation plan above.

This Goal is authorized to implement the Local Semantic Pilot **within the bounds of the design and plan**.

The owner has also already selected the repository-wide execution method:

- milestone-sized user Goals;
- main agent as scheduler/integrator/verifier rather than primary coder;
- torrent-style rolling-frontier decomposition;
- high useful dependency-safe subagent concurrency;
- file-backed child detail + compact pointer handoffs;
- continuous execution-branch remote durability;
- no return after ordinary internal tasks/reviews/fixes.

Do not ask the owner to reconfirm the design, plan, execution style, branch push behavior, or routine reversible repository work already covered by this packet.

This authorization does **not** include:
- real-media semantic pilot execution;
- protected/archive media;
- model download/change;
- package/dependency installation;
- provider/cloud/network inference;
- production render/export;
- Gate promotion;
- canonical-main merge/write;
- destructive Git.

---

## 2. Milestone terminal objective

Implement the complete **Local Semantic Pilot readiness milestone**:

```
proven frozen local SigLIP code path
  -> explicit local model/runtime contract
  -> persistent real image/text embedding seam
  -> persistent index/query CLI
  -> FVS real-local retrieval configuration
  -> generation/model-space provenance
  -> full synthetic/stubbed E2E acceptance
  -> exact real-pilot authorization boundary
  -> versioned quality/performance report
```

The Goal does **not** run a new real-media pilot.

Return success only when the implementation is ready for a later separately-authorized exact real-media pilot.

Terminal success disposition:

`LOCAL_SEMANTIC_IMPLEMENTATION_READY`

The seven plan tasks are internal reviewable units, not seven owner-facing Goals.

---

## 3. Mandatory authority/read order

At Goal start, before substantive work:

1. read `AGENTS.md`;
2. read:
   - `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
   - `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
   - `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`;
3. read the owner-approved design from exact ref:
   `767b0f1b4fdad147ca4314076ca0829772f49a5d:docs/superpowers/specs/2026-09-21-local-semantic-pilot-design.md`;
4. read the owner-approved implementation plan from exact ref:
   `528b3a3a32eb68fa95f8e485a4f3785483dbef4a:docs/superpowers/plans/2026-09-21-local-semantic-pilot-implementation-plan.md`;
5. verify the execution base:
   `48d8889e2bc36f808128250bc67e794ff49b43f3`;
6. verify immutable historical source refs:
   - persistent index: `93f5d362091555937bf00ed221bb8dc24d656573`;
   - single-video semantic spike / SigLIP adapter: `0c14fce1fa979d466292fbd5cfd1e876bfacee92`.

If lower-level task wording conflicts with the approved design, the approved design wins.

---

## 4. Start synchronization

Before child dispatch or substantive implementation:

1. inspect primary-root branch/worktree topology and dirty state;
2. run `git fetch --prune origin`;
3. compare local `main` with `origin/main`;
4. compare local `integration/local-semantic-pilot-v1` with origin;
5. locate any prior local work on that branch;
6. use only non-destructive fast-forward/push-safe reconciliation;
7. preserve unknown dirty state.

Expected remote execution starting point:

`origin/integration/local-semantic-pilot-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`

If local execution branch is ahead-only with authorized commits:
- run required task/secret checks;
- push it before new substantive work;
- fetch and verify equality.

If remote is ahead-only and local can safely fast-forward:
- fast-forward.

If diverged:
- preserve both tips;
- do not reset/rebase/force-push/clean/auto-stash;
- create/push a safe preservation ref if needed;
- reconcile deliberately.

Before new work, establish an isolated execution worktree for
`integration/local-semantic-pilot-v1` following the repository/Superpowers worktree protocol.

Do not install dependencies during setup. Use the already-present compatible runtime.

---

## 5. Runtime/model contract for this Goal

Recorded model root:

`/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

Frozen identity:

- model: `google/siglip-base-patch16-224`
- revision: `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- weights SHA-256:
  `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

Compatible historical runtime:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python`

Freshly re-check existence/digests/runtime availability read-only at start.

If the model/runtime no longer matches:
- do not download;
- do not install;
- do not silently substitute;
- continue every implementation/test task that can be done with stubs/synthetic fixtures;
- return blocked only if the terminal milestone genuinely cannot be completed without the missing asset.

This Goal must not run the real model against real media.

---

## 6. Required Superpowers

Use:
- `using-git-worktrees`
- `dispatching-parallel-agents`
- `subagent-driven-development`
- `test-driven-development`
- `systematic-debugging` on unexpected failures
- `requesting-code-review`
- `receiving-code-review`
- `verification-before-completion`

Do not reopen brainstorming or writing-plans. Those owner gates are complete.

---

## 7. Main / child execution contract

### Main

Main and every child use **GPT-5.6 Luna / Medium**.

Main is primarily:
- scheduler;
- dependency/frontier manager;
- adjudicator;
- integrator;
- remote-checkpoint owner;
- verifier.

Main should not spend long stretches doing work that a child can cleanly own while useful frontier slots are idle.

### Children

Every child:
- starts from an exact SHA;
- receives a narrow write scope or read-only question;
- uses clean context / no inherited full transcript where supported;
- has no nested delegation;
- follows TDD for behavior changes;
- keeps detailed reasoning/logs file-backed;
- commits code/tests in its isolated lane;
- returns only:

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
- main verifies the handoff/evidence;
- child leaves active frontier immediately;
- close it if supported;
- otherwise mark `TERMINAL_INACTIVE` and never reuse it.

---

## 8. Torrent-style decomposition

Treat the plan as a dependency DAG, not a serial checklist.

At the beginning, decompose into approximately **20–40 candidate shards** if the actual ownership surfaces justify it.

Target active concurrency:
- roughly **12–24 useful children** for broad independent work;
- up to **24–40** only if file ownership, machine resources, and dependency graph safely support it;
- fewer when shared files or resource contention make more harmful.

Never create duplicate/overlapping writers just to fill slots.

Whenever a child terminates:

1. verify its compact handoff;
2. integrate/adjudicate accepted work;
3. update dependency state;
4. immediately dispatch newly unblocked work;
5. refill safe frontier capacity.

No artificial wave barrier.

---

## 9. Initial ready frontier

After synchronization/worktree setup, dispatch as many of these independent shards together as file ownership permits.

### A — historical Gate-0 SigLIP adapter extraction
Write ownership:
- `src/gate0/adapters/siglip_local.py`

Restore exactly from the pinned historical lineage, then only make changes required by the approved design/plan.

### B — persistent embedding wrapper extraction
Write ownership:
- `experiments/persistent_local_index/embedding.py`

Restore the historical batched CPU/MPS wrapper.

### C — embedding historical tests
Write ownership:
- `experiments/persistent_local_index/tests/test_embedding.py`

Restore tests first and preserve load-bearing assertions.

### D — local-model contract implementation
Write ownership:
- `experiments/persistent_local_index/local_model.py`

Implement only the approved validation/runtime-opening boundary.

### E — local-model contract tests
Write ownership:
- `experiments/persistent_local_index/tests/test_local_model.py`

Cover absolute root, required assets, digest/revision/device identity, revalidation, no hidden fallback.

### F — historical persistent CLI restoration
Write ownership:
- `experiments/persistent_local_index/cli.py`

Preserve `--input`, index/query commands, and explicit model identity.

### G — CLI historical test restoration/adaptation
Write ownership:
- CLI-specific portions of `experiments/persistent_local_index/tests/test_cli_e2e.py`

Avoid unrelated wholesale historical changes.

### H — FVS local-semantic adapter module
Write ownership:
- `src/vip_fvs/local_semantic.py`

No Transformers/model loading here.

### I — FVS semantic test helpers
Write ownership:
- `tests/vip_fvs/helpers.py`

Only reusable deterministic semantic-space/model-contract test builders.

### J — FVS local-semantic unit tests
Write ownership:
- `tests/vip_fvs/unit/test_local_semantic.py`

Prove no fake fallback and correct SemanticSpace/invocation propagation.

### K — pilot authorization module
Write ownership:
- `src/vip_fvs/pilot_authorization.py`

Implement exact single-file authorization record parsing/validation.

### L — pilot authorization tests
Write ownership:
- `tests/vip_fvs/unit/test_pilot_authorization.py`

Prove fail-before-processing behavior.

### M — pilot report module
Write ownership:
- `src/vip_fvs/pilot_report.py`

Versioned quality/performance schema only.

### N — pilot report tests
Write ownership:
- `tests/vip_fvs/unit/test_pilot_report.py`

Pin labels/non-claims/NOT_OBSERVED behavior.

### O — model-space/provenance adversarial tests
Write ownership:
- `tests/vip_fvs/adversarial/test_local_semantic_identity.py`
- focused additions to persistent-index model-space/search tests only if non-overlapping ownership can be established.

### P — synthetic local-semantic E2E test skeleton
Write ownership:
- `tests/vip_fvs/integration/test_local_semantic_synthetic.py`

Build the acceptance test around injected/stub local semantic runtime. It may initially remain RED until coordinator integration lands.

### Q — regression-map / execution commands
Read-only.
Map the exact FVS, persistent-index, Gate-0, Gate-3 regression commands and identify resource contention.

### R — offline/no-egress adversarial design
Read-only initially.
Identify code paths that could attempt network/cache fallback and the exact tests needed to pin local-only behavior.

### S — FVS coordinator/CLI integration analysis
Read-only initially.
Map the minimal edits required in:
- `src/vip_fvs/coordinator.py`
- `src/vip_fvs/cli.py`
- `src/vip_fvs/retrieval_adapter.py`

No writer yet; these are shared integration files.

### T — plan/spec compliance watcher
Read-only.
Continuously maintain a compact checklist mapping the seven plan units to accepted commits/tests. No governance memo.

Dispatch more shards only when they are genuinely useful.

---

## 10. Integration frontiers

As initial shards complete, main integrates dependency-safe commits and immediately opens the next writers.

### Shared-file integration lane

Once A/B/D/F/H/K are sufficiently stable, dispatch one dedicated writer for the shared FVS integration surface:

Own:
- `src/vip_fvs/coordinator.py`
- `src/vip_fvs/cli.py`
- `src/vip_fvs/retrieval_adapter.py` only if required.

This lane must:
- wire explicit real-local configuration;
- preserve existing fake/synthetic path behavior;
- require pilot authorization before real-media processing;
- never import Transformers directly into FVS;
- never infer model identity from directory names in real mode.

### Generation/provenance lane

After local-model + retrieval seam are available:
- integrate Task 4 identity/provenance assertions;
- change production identity helpers only if tests prove a missing behavior;
- do not redesign `SemanticSpace`.

### Synthetic acceptance lane

After real-local adapter/coordinator wiring:
- complete `test_local_semantic_synthetic.py`;
- run the whole path with injected deterministic embedders;
- assert `fake_embedder_used=False`;
- assert no actual model load/network/real-media access occurs.

### Authorization integration lane

After authorization module exists:
- connect it to coordinator/CLI;
- prove missing/mismatched authorization stops before decode/model/index processing.

### Reporting integration lane

After report module exists:
- connect report path/output only as needed;
- do not run the historical seven queries on real media.

---

## 11. TDD discipline

Every behavior change follows RED -> minimal implementation -> GREEN -> focused regression.

Do not weaken existing tests to accommodate implementation.

When restoring historical tests/code:
- first demonstrate the missing module/interface failure when practical;
- restore the smallest proven closure;
- run the historical targeted tests;
- only adapt where current approved interfaces require it.

No “while here” refactors.

---

## 12. Debugging discipline

Unexpected failure -> `systematic-debugging` before proposing a fix.

Group failures by root-cause domain and dispatch independent domains in parallel.

After three root-cause-confirmed failed fixes in the same load-bearing subsystem:
- stop guessing;
- classify as architectural blocker;
- return to owner only if no safe alternative path remains.

Ordinary test/import/fixture errors are not owner-return conditions.

---

## 13. Remote durability during the Goal

After every coherent accepted integration batch:

1. integrate commits into `integration/local-semantic-pilot-v1`;
2. run batch-appropriate checks;
3. verify no secrets, generated media, large model blobs, index DBs, caches, venvs, or temporary artifacts are staged;
4. `git fetch --prune origin`;
5. normal push to `origin/integration/local-semantic-pilot-v1`;
6. fetch again and verify the remote contains the checkpoint.

Do not push the local model or runtime.

Do not push disposable child branches by default.

A later BLOCKED state is not a reason to strand safe integrated work locally.

---

## 14. Forbidden execution in this milestone

Do not:

- run the historical or restored real model on any real/developer/archive/protected video;
- perform a new real-media decode/thumbnail/embed/index run;
- download any model;
- install/update Python packages;
- access Hugging Face/network/provider/cloud for inference or acquisition;
- select a new model;
- run a Gate-1 winner benchmark;
- build Gate-2 scale infrastructure;
- production render/export;
- promote any Gate;
- merge/write canonical main;
- reset/rebase/force-push/clean/auto-stash destructively.

Reading/hashing the already-present model assets is allowed.

Synthetic generated fixtures are allowed.

Stubbed/local unit tests may exercise code paths without loading the real model.

---

## 15. Adversarial / regression frontier

Once implementation units are integrated, run independent validation lanes in parallel.

At minimum:

### V1 — offline/model asset boundary
Attack:
- relative model root;
- missing weights;
- wrong weights digest;
- missing processor asset;
- processor digest drift;
- requested MPS unavailable;
- remote-like/model-ID path supplied where local absolute root is required;
- fallback to fake/CPU/provider.

### V2 — generation identity
Attack:
- weights change;
- revision change;
- processor change;
- text padding/preprocessing change;
- sampling policy change;
- incompatible old generation reuse.

### V3 — authorization boundary
Attack:
- no authorization;
- source path mismatch;
- source digest mismatch;
- model root/revision/weights mismatch;
- index/output root mismatch;
- directory/broad input;
- required processing stage absent.

Prove stop occurs before model load/decode/index mutation.

### V4 — FVS semantic/temporal boundary
Attack:
- semantic score/timestamp treated as binding;
- source digest drift;
- VFR nominal-FPS shortcut;
- fake embedder leakage into real mode.

### V5 — persistent-index lifecycle
Run targeted historical index/storage/search/CLI/embedding/model-space tests.

### V6 — FVS regression
Run all `tests/vip_fvs`.

### V7 — Gate-0 focused regression
Run `tests/gate0` or the plan's exact focused set as resource constraints permit.

### V8 — Gate-3 focused regression
Run `tests/gate3/test_fvs_synthetic.py` and any exact plan-required subset.

### V9 — no-egress observation
Use repository-approved local observation/spy strategy to demonstrate implementation tests did not invoke provider/network/model download. Do not create a new certification program.

### V10 — report truthfulness
Verify synthetic output is labelled `SYNTHETIC_PLUMBING_ONLY`, missing measurements remain NOT_OBSERVED/null, and no Gate-1/Gate-2 claim is emitted.

---

## 16. Review

Use task-scoped reviews inside SDD where meaningful, but do not create long durable per-task certification memos.

Blocking:
- `BLOCKING_FUNCTIONAL`
- `BLOCKING_HARD_BOUNDARY`

Non-blocking:
- `DEFERRED_HARDENING`
- `NIT`

At the end, dispatch one broad whole-branch reviewer against:
- approved design `767b0f1...`;
- approved plan `528b3a3...`;
- execution base `48d8889...`;
- current branch diff;
- hard authorization/offline/temporal/provenance boundaries.

If load-bearing findings exist:
- verify them;
- union once;
- dispatch a bounded fix frontier by independent root-cause domains;
- run one scoped re-review.

Do not start a certification campaign.

---

## 17. Required final verification

Use the exact interpreter:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python`

Freshly run at minimum:

```bash
git diff --check

PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs -q

PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest   experiments/persistent_local_index/tests/test_embedding.py   experiments/persistent_local_index/tests/test_local_model.py   experiments/persistent_local_index/tests/test_model_space.py   experiments/persistent_local_index/tests/test_indexer.py   experiments/persistent_local_index/tests/test_search.py   experiments/persistent_local_index/tests/test_search_materialization.py   experiments/persistent_local_index/tests/test_source_lifecycle.py   experiments/persistent_local_index/tests/test_storage.py   experiments/persistent_local_index/tests/test_media_pts.py   experiments/persistent_local_index/tests/test_cli_e2e.py -q

PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/gate0 -q

PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/gate3/test_fvs_synthetic.py -q
```

Also run:
- existing fake CFR CLI acceptance;
- existing fake VFR CLI acceptance;
- new stubbed local-semantic FVS acceptance;
- real-mode CLI with **no pilot authorization**, proving fail-closed before model/media processing.

Do **not** run a real-media/model pilot.

Create the implementation receipt at:

`docs/agent-runs/run-20260921-local-semantic-pilot-implementation/LOCAL_SEMANTIC_IMPLEMENTATION_RECEIPT.md`

Keep it concise:
- exact branch/head;
- implemented units;
- test commands/results;
- local model/runtime inventory state;
- no-egress/model-download/real-media observations;
- final review disposition;
- deferred hardening.

---

## 18. End synchronization

Before terminal response, success or blocked:

1. retire/mark-terminal all children;
2. integrate every accepted safe result;
3. persist the concise implementation receipt/blocker evidence;
4. run secret/generated-artifact staging checks;
5. fetch origin;
6. push `integration/local-semantic-pilot-v1` normally;
7. fetch again;
8. require:
   `local execution HEAD == origin/integration/local-semantic-pilot-v1 HEAD`;
9. separately verify canonical `main == origin/main`;
10. do not merge execution branch to main.

If remote sync itself is impossible/unsafe, report that exact blocker.

---

## 19. Terminal success conditions

Return `LOCAL_SEMANTIC_IMPLEMENTATION_READY` only when all are true:

1. seven implementation units complete;
2. historical local SigLIP adapter/embedding/CLI closure restored;
3. local model/offline contract implemented and fail-closed;
4. explicit FVS real-local retrieval configuration implemented;
5. no fake fallback in real mode;
6. generation/model-space provenance tests pass;
7. synthetic/stubbed end-to-end FVS path passes;
8. real-media execution is gated by exact authorization and fails before processing when absent;
9. pilot report schema implemented;
10. required regressions pass;
11. final whole-branch review has no unresolved load-bearing finding;
12. branch remotely synchronized;
13. canonical main unchanged;
14. no new real-media model inference, network/provider access, model download, protected/archive-media access, production export, or Gate promotion occurred.

The next product step is then an explicit owner decision whether to authorize one exact developer-local real-media pilot.

---

## 20. Hard stops

Return early only for:

- a required action crosses real-media/model-download/provider/cloud/protected-media/production-export authorization;
- destructive/irreversible operation is required;
- three root-cause-confirmed failed fixes expose an architecture defect;
- immutable authority contradiction leaves all safe implementation paths ambiguous;
- remote durability cannot be achieved safely.

Do not return for ordinary task completion, child completion, review completion, test failure, fixture bug, import bug, merge conflict in isolated worktrees, DEFERRED_HARDENING, or NIT.

---

## 21. Terminal envelope

On success return only:

```
LOCAL_SEMANTIC_IMPLEMENTATION_DISPOSITION=READY
BRANCH=integration/local-semantic-pilot-v1
HEAD=<sha>
REMOTE_HEAD=<sha>
LOCAL_REMOTE_EQUAL=YES
IMPLEMENTATION_UNITS=7/7
LOCAL_MODEL_STATE=<VERIFIED_PRESENT_MATCHING|other exact state>
LOCAL_RUNTIME_STATE=<READY|other exact state>
FVS_TESTS=<summary>
PERSISTENT_INDEX_TESTS=<summary>
GATE0_REGRESSION=<summary>
GATE3_REGRESSION=<summary>
SYNTHETIC_LOCAL_SEMANTIC_E2E=<PASS>
REAL_MODE_NO_AUTH_FAIL_CLOSED=<PASS>
FINAL_REVIEW=<PASS or concise non-blocking residuals>
DEFERRED_HARDENING=<compact list or none>
CANONICAL_MAIN_CHANGED=NO
CANONICAL_MAIN_SYNC=<sha/equality>
PROVIDER_NETWORK_ACTIVITY=NO
MODEL_DOWNLOAD=NO
REAL_MEDIA_MODEL_INFERENCE=NO
PROTECTED_MEDIA=NO
NEXT_REQUIRED_OWNER_DECISION=Whether to authorize one exact developer-local real-media semantic pilot.
```

On legitimate hard stop return only:

```
LOCAL_SEMANTIC_IMPLEMENTATION_DISPOSITION=BLOCKED
BRANCH=integration/local-semantic-pilot-v1
HEAD=<sha>
REMOTE_HEAD=<sha or unobserved>
LOCAL_REMOTE_EQUAL=<YES|NO>
COMPLETED_UNITS=<n>/7
BLOCKER=<exact load-bearing blocker>
EVIDENCE=<compact pointer>
SAFE_WORK_PUSHED=<YES|NO>
CANONICAL_MAIN_CHANGED=NO
NEXT_REQUIRED_OWNER_DECISION=<one sentence>
```

Do not paste full child reports, diffs, logs, or ledger contents into chat.
