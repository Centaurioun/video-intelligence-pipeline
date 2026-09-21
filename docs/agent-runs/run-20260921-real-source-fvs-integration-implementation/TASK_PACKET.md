# TASK PACKET — Real-Source FVS Integration Implementation v1

**Packet ID:** `VIP-REAL-SOURCE-FVS-IMPLEMENTATION-V1-20260921`  
**Executor:** fresh Codex main orchestrator  
**Primary root:** `/Users/yusuf/Repos/video-intelligence-pipeline`  
**Execution branch:** `integration/real-source-fvs-integration-v1`  
**Execution base:** `experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`  
**Control branch:** `control/real-source-fvs-integration-v1`  
**Owner-approved design:** `20e7630b67901783a299b6f0168b3ac494caa0f6`  
**Owner-approved implementation plan:** `cc55653ecfe5130997c94561ecb352ea36200a7d`  
**Canonical-main authority at packet creation:** `aed09ca6404c20609d6d14bd11e46e8392254fb9`

---

## 1. Owner authorization

The owner explicitly approved:

- the corrected written architecture spec at `20e7630...`;
- the corrected written implementation plan at `cc55653...`;
- milestone-sized rolling-frontier/subagent-driven execution;
- normal pushes to the dedicated execution branch;
- ordinary reversible repository-local implementation/test/review work covered by
  those artifacts.

Do not ask the owner to reconfirm the design, plan, execution style, execution
branch pushes, or routine reversible implementation work inside this packet.

This implementation authorization does **not** include:

- executing the new real-source workflow on any real/developer/archive video;
- decoding/indexing/refining `/Users/yusuf/Movies/kolaj-1-uzun.mp4` again;
- real-media preview/render;
- protected/archive media;
- production render/export;
- provider/cloud/API calls;
- model download/change/repair;
- package/dependency installation;
- Gate promotion;
- canonical-main merge/write;
- destructive Git.

All preview and real-source workflow execution tests in this milestone use
generated/synthetic local fixtures and injected/stub semantic runtimes only.

Historical real-pilot evidence may be read. Historical authorization does not
carry forward into a new real-source workflow execution or preview.

---

## 2. Terminal objective

Implement the complete owner-approved Real-Source FVS Integration architecture:

```
measured real-source probe seam
+ durable ReviewBundle
+ explicit real-source prepare service
+ AWAITING_EDITORIAL_DECISION pause
+ HumanDecisionArtifact
+ ACCEPT-only REAL plan construction
+ REJECT/MODIFY planless outcomes
+ exact one-clip source->timeline mapping
+ distinct separately-authorized LocalPreviewAdapter
+ real non-production verifier/QC/receipt profile
+ prepare/decide/preview CLI and resume/idempotency
```

The implementation milestone proves these behaviors using generated fixtures,
injected semantic runtimes, fresh-process persistence/readback, and focused
regressions.

It must **not** execute this new path on real media.

Terminal success disposition:

`REAL_SOURCE_FVS_IMPLEMENTATION_READY`

---

## 3. Mandatory authority/read order

Before substantive work, read and verify:

1. `AGENTS.md`
2. `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
3. `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
4. `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`
5. owner-approved spec from exact ref:
   `20e7630b67901783a299b6f0168b3ac494caa0f6:docs/superpowers/specs/2026-09-21-real-source-fvs-integration-design.md`
6. owner-approved implementation plan from exact ref:
   `cc55653ecfe5130997c94561ecb352ea36200a7d:docs/superpowers/plans/2026-09-21-real-source-fvs-integration-implementation-plan.md`
7. implementation base:
   `experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
8. pilot fix commit:
   `0a1c1a0218643b05d6c3652d1d08ac6d201d7094`

If lower-level wording conflicts with the approved corrected spec, the spec
wins. If plan and spec are compatible, execute the plan as written.

---

## 4. Start synchronization and isolation

Before child dispatch or product edits:

1. inspect primary-root branch/worktree topology and dirty state;
2. detect whether already in a linked worktree;
3. `git fetch --prune origin`;
4. verify canonical local/remote main relationship without mutating main;
5. verify `origin/integration/real-source-fvs-integration-v1` starts at
   `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9` unless authorized work already
   advanced it;
6. if the local execution branch is ahead-only with known authorized work, run
   appropriate checks and push before adding new work;
7. if remote is ahead-only and local can safely fast-forward, fast-forward;
8. preserve unknown dirty state and divergent tips;
9. establish/enter an isolated worktree for
   `integration/real-source-fvs-integration-v1`.

Never reset, rebase, force-push, clean, reflog-prune, branch-destroy, or
auto-stash unknown work.

Do not install dependencies during setup. Use the already-present runtime:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python`

Baseline failures:
- investigate load-bearing failures with systematic-debugging;
- distinguish genuine pre-existing unrelated workspace findings from branch
  regressions;
- do not stop for known unrelated `.DS_Store` or non-main workspace-verifier
  observations;
- stop only for a packet hard stop.

---

## 5. Required Superpowers

Use:

- `using-git-worktrees`
- `dispatching-parallel-agents`
- `subagent-driven-development`
- `test-driven-development`
- `systematic-debugging` before fixes for unexpected failures
- `requesting-code-review` after each completed implementation task
- `receiving-code-review` before applying review feedback
- `verification-before-completion`

Do not reopen brainstorming or writing-plans. Those owner gates are complete.

---

## 6. Main / child contract

Main and every child use **GPT-5.6 Luna / Medium**.

Main is primarily:

- scheduler;
- dependency/frontier manager;
- task adjudicator;
- commit integrator;
- remote-checkpoint owner;
- verifier.

Main should not spend long stretches writing product code while useful
dependency-safe child work is available.

Every child:

- starts from an exact SHA;
- receives clean context and narrow ownership;
- gets no nested delegation;
- follows TDD for behavior changes;
- keeps detailed analysis/logs file-backed;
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

After terminal handoff:
- main independently verifies evidence;
- integrate/adjudicate accepted work;
- remove the child from the active frontier;
- close it if supported, otherwise mark `TERMINAL_INACTIVE` and never reuse it.

---

## 7. Rolling-frontier execution

Treat the seven plan tasks as reviewable product units, not as seven serial owner
interactions.

At start, derive approximately **20–35 useful candidate shards** from the plan
where file ownership and dependencies permit.

Target roughly **10–20 useful active children** during broad independent work.
Use more only when genuinely independent and machine/resource safe.

Never manufacture duplicate work to fill slots.

No artificial wave barriers. Whenever a child finishes:

1. verify handoff;
2. integrate or reject;
3. update the dependency DAG;
4. open newly unblocked shards;
5. refill safe frontier capacity;
6. checkpoint remotely when a coherent batch exists.

The one-writer-per-shared-file rule is mandatory.

---

## 8. Corrected task DAG

The approved corrected plan dependency order is:

```
Task 1 measured probe ───────────────┐
                                     ├──> Task 3 real prepare ───────────────┐
Task 2 ReviewBundle ──┬──────────────┘                                      │
                      └──> Task 4 human decision ──> Task 5 REAL plan ──> Task 6 preview
                                                                              │
pilot-base/fix verification ──────────────────────────────────────────────────┤
                                                                              └──> Task 7 verifier/QC/CLI
```

Important corrections already approved:

- ReviewBundle exists before real prepare consumes it.
- Task 4 never calls/imports Task 5.
- ACCEPT produces `plan_action=BUILD_REAL_PLAN`; REJECT/MODIFY produce
  `plan_action=NONE`.
- Task 5 returns persisted `RealPlanArtifacts`: plan + placement + mapping +
  digests + projected Gate-3 editorial decision.
- Task 6 consumes the resolved `RealPlanArtifacts`; it never tries to infer
  placement/mapping authority from a bare placement ID.
- `SourceTimelineMapping` is a focused FVS record, not a forced extension of
  the current Gate-3 MappingArtifact hop enum.
- Task 7 uses a dedicated `vip_fvs.real_receipt` product receipt; it does not
  broaden `gate3.receipt.build_receipt()` and does not import synthetic-suite
  M3 claimability semantics.

---

## 9. Initial useful frontier

After synchronization/isolation, open independent shards where ownership does
not conflict.

### A — Task 1 RED tests
Own:
- `tests/vip_fvs/unit/test_real_source_probe.py`
- `tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py`

Pin argv-only ffprobe, exact source SHA/bytes, selected stream/timebase, raw +
canonical probe evidence, URL/protocol refusal, malformed/ambiguous probe,
mutation failure.

### B — Task 1 implementation
Own after RED evidence is available:
- `src/vip_fvs/real_source_probe.py`

### C — Task 2 ReviewBundle schema/tests
Own:
- `schemas/vip_fvs/review_bundle.json`
- `tests/vip_fvs/unit/test_review_bundle.py`
- `tests/vip_fvs/integration/test_review_bundle_persistence.py`

### D — Task 2 ReviewBundle implementation
Own after RED evidence:
- `src/vip_fvs/review_bundle.py`

Pin canonical five-field record shape, complete `record_digest`, separate
load-bearing `dependency_digest`, atomic persistence, exact idempotent sealed
reuse, fresh-process readback, and staleness.

### E — Task 4 HumanDecision schema/tests
May start after Task 2 public contract is fixed.
Own:
- `schemas/vip_fvs/human_decision.json`
- `tests/vip_fvs/unit/test_human_decision.py`
- decision-focused portion of `tests/vip_fvs/integration/test_editorial_resume.py`

Pin exact classes:
- ACCEPT
- REJECT
- MODIFY

No DEFER.

### F — Task 4 HumanDecision implementation
Own:
- `src/vip_fvs/human_decision.py`

It outputs an editorial disposition only. It never imports/calls Task 5.

### G — Task 3 real-service RED tests
Own:
- `tests/vip_fvs/unit/test_real_source_service.py`
- `tests/vip_fvs/integration/test_real_source_prepare.py`

Use generated source/container fixtures and injected semantic runtime only.
No real-media source.

### H — Task 3 real-service implementation
Own only after Tasks 1+2 public seams are integrated:
- `src/vip_fvs/real_source_service.py`
- minimal real-service additions in `src/vip_fvs/coordinator.py`

Shared `coordinator.py` must have one writer.

### I — Task 5 Gate-3 interface mapping
Read-only initially.
Verify current:
- `gate3.editorial.EditorialDecision`
- `gate3.plan.EditPlanRevision`
- `gate3.placement.TimelinePlacement`
- `gate3.timeline.TimelineDomain`
- current mapping hop limitations.

### J — Task 5 RED tests
Own:
- `tests/vip_fvs/unit/test_real_plan.py`
- `tests/vip_fvs/adversarial/test_real_plan_authority.py`

### K — Task 5 implementation
Own after Task 4 contract is integrated:
- `src/vip_fvs/real_plan.py`

Produce:
- `SourceTimelineMapping`
- exact mapping digest
- placement + placement digest
- Gate-3 EditorialDecision projection
- REAL `EditPlanRevision`
- `RealPlanArtifacts`

Mapping v1:
- source and timeline use the same exact rational timebase;
- `timeline_tick = source_pts - source_start_pts`;
- scale exactly `1/1`;
- timeline start `0`;
- half-open endpoint;
- one track V1/order 0.

Do not modify Gate-3 mapping hop enums merely to fit this path.

### L — Task 6 preview authorization/refusal tests
Own:
- `tests/vip_fvs/unit/test_local_preview.py`

Pin:
- missing/stale authorization;
- production/export refusal;
- path escape;
- URL/network source;
- digest mismatch;
- ambiguous stream;
- arbitrary filters/options;
- wrong timing domain;
- no tool call on refusal.

### M — Task 6 integration tests
Own:
- `tests/vip_fvs/integration/test_local_preview.py`

Use generated local media only.

### N — Task 6 implementation
Own after Task 5:
- `src/vip_fvs/local_preview.py`

Distinct from `SyntheticRenderAdapter`.
Never relax synthetic renderer.

### O — Task 7 receipt profile analysis/tests
Own:
- receipt-focused portions of
  `tests/vip_fvs/integration/test_real_receipt_resume.py`
  and `tests/vip_fvs/adversarial/test_real_verifier_qc.py`

Read current Gate-3 verification primitives but do not broaden
`gate3.receipt.build_receipt`.

### P — Task 7 real receipt implementation
Own:
- `src/vip_fvs/real_receipt.py`

Scope:
`LOCAL_REAL_NON_PRODUCTION_PREVIEW`

Required:
- `export_eligible=false`
- `production_eligible=false`
- exact ReviewBundle/decision/plan/placement/mapping/preview/verifier/QC digest
  cross-links
- no M3 or synthetic-suite claimability fields
- visual/audio observation absent unless actually supplied by a human.

### Q — Task 7 CLI test skeleton
Own:
- `tests/vip_fvs/integration/test_real_cli_acceptance.py`

In-process CLI dispatch may monkeypatch/default service factories.
Fresh subprocesses are for persisted artifact readback/resume, not for passing
callable doubles across process boundaries.

### R — Task 7 CLI implementation
Single controlled writer:
- `src/vip_fvs/cli.py`
- any remaining minimal `src/vip_fvs/coordinator.py` changes.

### S — Gate-3/minimal-change watcher
Read-only.
Challenge any proposal to modify:
- `src/gate3/verify.py`
- `src/gate3/qc.py`
- `src/gate3/receipt.py`
- mapping/plan/editorial core.

Allow modifications only when a focused failing test proves a minimal compatible
change is necessary.

### T — regression map
Read-only.
Map exact full/focused commands and distinguish existing known workspace
findings from implementation regressions.

---

## 10. TDD discipline

Every behavior change:

`RED -> minimal implementation -> GREEN -> focused regression -> review`

Do not weaken tests to admit implementation.

Each approved plan task is complete only after:

1. RED evidence;
2. minimal implementation;
3. GREEN focused tests;
4. focused regressions;
5. task-scoped independent code review;
6. verified blocking review findings resolved;
7. accepted commit integrated.

Do not create a durable certification memo for every small shard. Detailed child
reasoning stays in child reports/pointers; main records only compact milestone
state.

---

## 11. Required behavioral invariants

### Real source probe

- explicit local file only;
- no URL/network protocols;
- argv-only ffprobe;
- no shell command string;
- selected stream explicit;
- actual measured timebase;
- raw/canonical probe retained;
- source SHA/bytes measured and rechecked;
- no `_synthetic_probe()` for real path.

### Retrieval/refinement

- semantic hit = MATCHED, non-binding;
- exact source-native integer presentation PTS/timebase only;
- B-frame presentation ordering preserved;
- never seconds × nominal FPS;
- never decode-order timestamps as presentation authority;
- original named source bytes rehashed;
- source mutation fails closed.

### ReviewBundle

- closed schema;
- record shape is not Gate-0 ArtifactEnvelope;
- `record_digest` covers complete canonical record;
- `dependency_digest` covers only load-bearing dependencies;
- identical dependency digest returns same sealed bundle;
- changed dependencies create stale/new flow;
- status after prepare exactly `AWAITING_EDITORIAL_DECISION`.

### Human decision

- model cannot create it;
- canonical classes exactly ACCEPT / REJECT / MODIFY;
- ACCEPT => `plan_action=BUILD_REAL_PLAN`;
- REJECT => no plan;
- MODIFY => no plan + requested_modification + requires new reviewable bundle;
- no DEFER class;
- optional v1 accepted interval may only reference the already-reviewed binding
  refinement; raw new tick intervals require MODIFY/refinement.

### REAL plan

- only validated ACCEPT;
- exact source/refinement/evidence/decision pins;
- one clip only;
- one V1 placement;
- direct FVS SourceTimelineMapping;
- same exact source timebase;
- scale 1/1;
- timeline starts at 0;
- `export_eligible=false`;
- no fabricated `principal_authority_evidence`.

### Preview

- separate `LocalPreviewAdapter`;
- never reuse/relax `SyntheticRenderAdapter`;
- exact current preview authorization required;
- non-production only;
- production/export scope refused before tool invocation;
- generated fixtures only in this implementation milestone;
- timing derived from integer source PTS + exact timebase, never nominal FPS;
- argv-only local ffmpeg;
- caller filters/options prohibited;
- source hash before/after;
- atomic output;
- output byte count/SHA.

### Receipt

- separate real product receipt profile;
- do not broaden Gate-3 suite/M3 receipt;
- exact digest cross-links;
- truthful real-preview execution state;
- no visual/audio observation unless actually observed;
- no production/Gate claim.

---

## 12. Debugging

Unexpected failure -> invoke `systematic-debugging` before proposing a fix.

Group independent failures by root-cause domain and investigate in parallel.

After three root-cause-confirmed failed fixes in the same load-bearing
subsystem:
- stop speculative patching;
- classify architecture blocker;
- return only if no safe packet-authorized path remains.

Ordinary fixture/import/test integration problems are not owner-return
conditions.

---

## 13. Review handling

After each of the seven product tasks, use a fresh task reviewer with:

- exact task requirements from approved plan;
- base SHA;
- head SHA;
- focused test evidence.

On reviewer feedback:

1. read completely;
2. verify against repository reality;
3. classify:
   - `BLOCKING_FUNCTIONAL`
   - `BLOCKING_HARD_BOUNDARY`
   - `DEFERRED_HARDENING`
   - `NIT`
4. fix verified blocking issues with TDD;
5. push back on incorrect/YAGNI-expanding review suggestions;
6. rerun focused review if a load-bearing fix changed behavior.

Do not stop for deferred hardening or nits.

At the end run one fresh whole-branch review against:

- approved spec `20e7630...`;
- approved plan `cc55653...`;
- implementation base `b1784038...`;
- pilot fix `0a1c1a0...`;
- current branch diff;
- authorization/temporal/editorial/preview/export invariants.

One bounded remediation/re-review cycle for verified load-bearing findings.
No certification campaign.

---

## 14. Remote durability

After each coherent integrated batch:

1. integrate accepted task/shard commits into
   `integration/real-source-fvs-integration-v1`;
2. run batch-appropriate tests;
3. verify no secrets, source media, generated preview media, model weights,
   indexes, caches, venvs, or temp artifacts are staged;
4. `git fetch --prune origin`;
5. push execution branch normally;
6. fetch again and verify checkpoint.

Do not push disposable child branches by default.

A later blocker is not a reason to strand safe accepted work locally.

Never auto-merge canonical main.

---

## 15. Forbidden execution

This milestone must not:

- access/decode/index/refine the historical real pilot video;
- access any other real/developer/protected/archive media;
- execute a real-media preview/render;
- production render/export;
- provider/cloud/API calls;
- model download/change/repair;
- package/dependency installation;
- Gate promotion;
- canonical-main merge/write;
- destructive Git.

Generated local fixture media inside pytest/temp run directories are allowed.

Injected deterministic semantic runtimes are allowed.

Reading repository historical evidence is allowed.

Reading/hash-checking already-present model assets is unnecessary unless a test
explicitly requires contract validation; no model inference on real media is
authorized.

---

## 16. End-of-milestone verification

Use:

`PY=/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python`

Freshly run at minimum:

```bash
git diff --check

$PY -m pytest tests/vip_fvs -q

$PY -m pytest   experiments/persistent_local_index/tests/test_media_pts.py   experiments/persistent_local_index/tests/test_search.py   experiments/persistent_local_index/tests/test_source_lifecycle.py -q

$PY -m pytest   tests/gate0/integration/test_inventory_policy.py   tests/gate0/integration/test_preflight_egress.py   tests/gate0/unit/test_identity.py   tests/gate0/unit/test_canonical_json.py -q

$PY -m pytest   tests/gate3/test_fvs_synthetic.py   tests/vip_fvs/unit/test_refinement_adapter.py   tests/vip_fvs/unit/test_real_plan.py   tests/vip_fvs/adversarial/test_temporal_authority.py   tests/vip_fvs/adversarial/test_real_verifier_qc.py -q

$PY -m pytest   tests/vip_fvs/integration/test_vertical_slice.py   tests/vip_fvs/integration/test_real_source_prepare.py   tests/vip_fvs/integration/test_real_cli_acceptance.py -q

$PY -m pytest   tests/vip_fvs/unit/test_human_decision.py   tests/vip_fvs/unit/test_local_preview.py   tests/vip_fvs/integration/test_editorial_resume.py   tests/vip_fvs/integration/test_local_preview.py -q

$PY -m pytest   tests/vip_fvs/integration/test_review_bundle_persistence.py   tests/vip_fvs/integration/test_real_receipt_resume.py -q
```

Also prove explicitly through tests:

- synthetic CFR/VFR FVS remains working;
- injected real-source prepare produces `AWAITING_EDITORIAL_DECISION`;
- no decision creates no plan;
- ACCEPT creates one REAL non-exportable plan artifact set;
- REJECT creates no plan;
- MODIFY creates no plan;
- stale ReviewBundle/decision/plan is rejected;
- preview without authorization is fail-closed;
- production-scope preview is refused before ffmpeg;
- SyntheticRenderAdapter remains synthetic-only;
- preview timing is source-PTS/timebase-derived;
- plan/placement/mapping round-trip persists exact authority;
- real product receipt contains no M3/synthetic-suite claimability;
- no real-media path was executed.

If exact current repository test names differ, resolve them from the approved
plan/current tree and preserve equivalent coverage; record substitutions in the
implementation receipt.

---

## 17. Implementation receipt

Create:

`docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/IMPLEMENTATION_RECEIPT.md`

Keep it compact and factual:

- execution base/head;
- 7/7 task state;
- accepted task commits;
- focused/full test commands and results;
- pilot-fix preservation;
- synthetic/generated-only execution statement;
- no real-media access statement;
- no provider/model-download statement;
- whole-branch review disposition;
- deferred hardening;
- remote synchronization state.

Do not claim actual real-media FVS success. This milestone implements and tests
the path without real-media execution.

---

## 18. Terminal success conditions

Return `REAL_SOURCE_FVS_IMPLEMENTATION_READY` only when all are true:

1. all seven approved implementation tasks are complete;
2. pilot fixes remain present;
3. measured real-source probe seam exists and is tested;
4. ReviewBundle record/dependency identities and idempotency are tested;
5. real prepare service pauses at AWAITING_EDITORIAL_DECISION;
6. model cannot create HumanDecisionArtifact;
7. ACCEPT/REJECT/MODIFY behavior is correct;
8. only ACCEPT creates a REAL plan;
9. REAL plan is export-ineligible;
10. plan+placement+mapping authority persists/readbacks exactly;
11. LocalPreviewAdapter is distinct and authorization-gated;
12. production-scope preview refuses before tool invocation;
13. real receipt profile is distinct from Gate-3 suite/M3 receipt;
14. required focused/full regressions pass;
15. whole-branch review has no unresolved load-bearing finding;
16. no real-media execution occurred;
17. no provider/cloud/model download occurred;
18. execution branch is remotely synchronized;
19. canonical main is unchanged.

---

## 19. Hard stops

Return early only for:

- required action would access real/protected media outside current authorization;
- real preview/render would be required to complete the implementation;
- provider/cloud/model download becomes required;
- destructive/irreversible operation is required;
- three root-cause-confirmed failed fixes expose an architecture defect;
- approved spec/plan contradiction leaves no safe path;
- safe remote durability cannot be achieved.

Do not return for ordinary task completion, child completion, test failure,
review completion, merge conflict inside isolated worktrees, deferred hardening,
or nit.

---

## 20. End synchronization

Before terminal response, success or blocked:

1. retire/mark-terminal all children;
2. integrate every accepted safe result;
3. persist implementation receipt/blocker evidence;
4. secret/generated-artifact staging check;
5. fetch origin;
6. push `integration/real-source-fvs-integration-v1`;
7. fetch again;
8. require local execution HEAD == remote execution HEAD;
9. verify canonical `main == origin/main`;
10. do not merge execution branch to main.

---

## 21. Terminal envelope

On success return only:

```
REAL_SOURCE_FVS_IMPLEMENTATION_DISPOSITION=READY
BRANCH=integration/real-source-fvs-integration-v1
HEAD=<sha>
REMOTE_HEAD=<sha>
LOCAL_REMOTE_EQUAL=YES
IMPLEMENTATION_TASKS=7/7
PILOT_FIXES_PRESERVED=YES
REAL_SOURCE_PROBE=<PASS summary>
REVIEW_BUNDLE=<PASS summary>
REAL_PREPARE_SYNTHETIC_ACCEPTANCE=PASS
EDITORIAL_PAUSE=PASS
ACCEPT_CREATES_PLAN=PASS
REJECT_CREATES_PLAN=NO
MODIFY_CREATES_PLAN=NO
REAL_PLAN_EXPORT_ELIGIBLE=NO
PLAN_PLACEMENT_MAPPING_READBACK=PASS
PREVIEW_NO_AUTH_FAIL_CLOSED=PASS
PREVIEW_PRODUCTION_SCOPE_REFUSAL=PASS
REAL_RECEIPT_PROFILE=PASS
VIP_FVS_TESTS=<summary>
PERSISTENT_INDEX_REGRESSION=<summary>
GATE0_REGRESSION=<summary>
GATE3_REGRESSION=<summary>
FINAL_REVIEW=<PASS or concise non-blocking residuals>
DEFERRED_HARDENING=<compact list or none>
REAL_MEDIA_SOURCE_ACCESSED=NO
REAL_MEDIA_PREVIEW_EXECUTED=NO
PROVIDER_NETWORK_ACTIVITY=NO_OBSERVED
MODEL_DOWNLOAD=NO
CANONICAL_MAIN_CHANGED=NO
CANONICAL_MAIN_SYNC=<sha/equality>
NEXT_REQUIRED_OWNER_DECISION=Whether to authorize an exact developer-local real-source prepare acceptance run; any real preview remains separately authorization-gated.
```

On legitimate hard stop return only:

```
REAL_SOURCE_FVS_IMPLEMENTATION_DISPOSITION=BLOCKED
BRANCH=integration/real-source-fvs-integration-v1
HEAD=<sha>
REMOTE_HEAD=<sha or unobserved>
LOCAL_REMOTE_EQUAL=<YES|NO>
COMPLETED_TASKS=<n>/7
BLOCKER=<exact load-bearing blocker>
EVIDENCE=<compact pointer>
SAFE_WORK_PUSHED=<YES|NO>
REAL_MEDIA_SOURCE_ACCESSED=NO
REAL_MEDIA_PREVIEW_EXECUTED=NO
CANONICAL_MAIN_CHANGED=NO
NEXT_REQUIRED_OWNER_DECISION=<one sentence>
```

Do not paste child reports, full diffs, or long logs into chat.
