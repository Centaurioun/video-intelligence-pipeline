# TASK PACKET — Real-Source FVS Integration Implementation Plan v1

**Packet ID:** `VIP-REAL-SOURCE-FVS-IMPLEMENTATION-PLAN-V1-20260921`  
**Executor:** fresh Codex main orchestrator  
**Mode:** implementation planning only; no product code  
**Planning branch:** `planning/real-source-fvs-integration-implementation-plan-v1`  
**Owner-approved design commit:** `20e7630b67901783a299b6f0168b3ac494caa0f6`  
**Owner-approved design path:** `docs/superpowers/specs/2026-09-21-real-source-fvs-integration-design.md`  
**Future implementation base chosen by design:** `experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`  
**Canonical main authority at packet creation:** `aed09ca6404c20609d6d14bd11e46e8392254fb9`

---

## 1. Objective

Write the detailed executable implementation plan for the owner-approved
Real-Source FVS Integration architecture.

This Goal must produce one implementation plan and nothing else.

Do NOT:
- write product code;
- modify tests as implementation;
- run a real-media preview;
- execute production render/export;
- run protected/archive media;
- download/change models;
- install dependencies;
- call provider/cloud services;
- promote any Gate;
- merge/write canonical main.

---

## 2. Required Superpowers

Use:
- `writing-plans`
- `verification-before-completion`

Use read-only parallel subagents if useful for code/path/test mapping, but the
final plan must be synthesized by the main agent.

Do NOT use implementation skills in this Goal.

---

## 3. Required start synchronization

Before plan work:

1. inspect root/worktree/dirty state;
2. `git fetch --prune origin`;
3. verify canonical `main`;
4. synchronize `planning/real-source-fvs-integration-implementation-plan-v1`
   safely;
5. preserve unknown dirty state;
6. record exact starting SHAs.

Never reset, rebase, force-push, clean, or auto-stash unknown state.

---

## 4. Authority

Read the exact approved design first:

`20e7630b67901783a299b6f0168b3ac494caa0f6:docs/superpowers/specs/2026-09-21-real-source-fvs-integration-design.md`

Then inspect the future implementation base:

`experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`

Preserve the pilot-discovered fix lineage:

`0a1c1a0218643b05d6c3652d1d08ac6d201d7094`

especially:
- `src/gate3/container.py`
- `experiments/persistent_local_index/local_model.py`

Do not plan from `ca3e1785...` alone if that would drop those fixes.

---

## 5. Plan output

Write exactly:

`docs/superpowers/plans/2026-09-21-real-source-fvs-integration-implementation-plan.md`

The plan MUST start with the exact Superpowers writing-plans header pattern:

```markdown
# Real-Source FVS Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ...
**Architecture:** ...
**Tech Stack:** ...
**Spec:** docs/superpowers/specs/2026-09-21-real-source-fvs-integration-design.md

## Global Constraints
...

## Review Focus
...
```

No TODO/TBD/placeholders.

---

## 6. Required implementation structure

Use approximately 7 implementation tasks matching the approved design, unless
repository evidence supports a slightly different 6–9 task decomposition.

The expected decomposition is:

### Task 1 — Measured real probe / inventory adapter

Plan exact files and tests for:
- local argv-only `ffprobe`;
- exact source SHA + byte count;
- selected stream;
- measured timebase;
- retained probe payload + digest;
- no `_synthetic_probe()` on real path;
- source immutability and stale-source failure.

Prefer a focused new module rather than overloading synthetic
`vip_fvs.source_adapter`.

### Task 2 — Real-source prepare service

Plan exact files and tests for:
- explicit `RealSourceVerticalSliceServices`;
- authorization validation;
- measured inventory;
- local semantic retrieval;
- source-native measured refinement;
- no synthetic source materialization;
- no automatic editorial decision;
- terminal state exactly `AWAITING_EDITORIAL_DECISION`.

### Task 3 — ReviewBundle schema / persistence / staleness

Plan:
- schema file;
- focused Python model/serializer;
- canonical five-field record shape;
- complete `record_digest`;
- load-bearing `dependency_digest`;
- fresh-process resume;
- identical dependencies return existing sealed bundle;
- changed source/query/model/generation/policy/probe/candidate/refinement creates
  stale/new bundle behavior.

Keep `ArtifactEnvelope` distinct from the five-field JSON record shape.

### Task 4 — HumanDecisionArtifact and editorial resume

Plan exact decision schema/validator.

Canonical decision classes:
- `ACCEPT`
- `REJECT`
- `MODIFY`

Important behavioral rule for the plan:

- `ACCEPT` may proceed to REAL plan construction.
- `REJECT` is a durable editorial terminal for that bundle and MUST NOT create
  an edit plan.
- `MODIFY` records `requested_modification`, MUST NOT create an edit plan,
  and leaves the flow requiring a newly refined/reviewable artifact before any
  later acceptance.
- There is no `DEFER` Gate-3 decision class. If no decision exists, the
  ReviewBundle simply stays `AWAITING_EDITORIAL_DECISION`.

The model path must never create this artifact.

### Task 5 — REAL plan / mapping / one-clip placement

Plan exact files/tests for:
- accepted real refinement only;
- exact source revision/SHA;
- exact refinement evidence digest;
- human ACCEPT decision;
- versioned `EditPlanRevision`;
- mapping artifact;
- one `TimelinePlacement`;
- source_pts -> timeline mapping;
- REAL plan;
- structural validity;
- `export_eligible == false`.

Do not manufacture `principal_authority_evidence`.

### Task 6 — LocalPreviewAdapter

Plan a distinct non-production adapter.

It must not weaken/reuse `SyntheticRenderAdapter`.

Plan exact tests for:
- explicit `NON_PRODUCTION_PREVIEW` authorization;
- exact source/plan/placement/mapping binding;
- FFmpeg argv-only local execution;
- source SHA check before/after;
- output byte count + SHA;
- production/export refusal;
- path escape refusal;
- URL/network source refusal;
- stale authorization refusal;
- no preview when authorization missing.

Implementation milestone tests may use synthetic/generated local fixtures.
Actual real-media preview execution remains separately authorization-gated.

### Task 7 — Verifier/QC/receipt + CLI/resume integration

Plan exact files/tests for:
- `vip-fvs real prepare`;
- `vip-fvs real decide`;
- `vip-fvs real preview`;
- truthful receipt profiles;
- no synthetic-only NOT_OBSERVED claims on real preview;
- idempotency;
- stale artifact rejection;
- verifier/QC contradictions;
- existing synthetic FVS regression;
- real-source prepare path synthetic/injected acceptance.

---

## 7. File map requirement

Before task details, the plan must include an exact file map.

Inspect the repository and choose precise paths.

Expected new/modified areas may include, but must be verified before use:

- `src/vip_fvs/real_source_probe.py`
- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/review_bundle.py`
- `src/vip_fvs/human_decision.py`
- `src/vip_fvs/real_plan.py`
- `src/vip_fvs/local_preview.py`
- `src/vip_fvs/cli.py`
- `src/vip_fvs/coordinator.py`
- `schemas/vip_fvs/review_bundle.json`
- `schemas/vip_fvs/human_decision.json`
- focused `tests/vip_fvs/**`
- existing Gate-3 plan/placement/verifier/QC/receipt files only where evidence
  shows a necessary minimal change.

Do not invent paths blindly. Verify current repository structure first.

Avoid broad Gate-3 refactors.

---

## 8. Interface requirement

Every task must include an `Interfaces:` block with exact signatures/types
consumed and produced.

The plan must define concrete public names for the new seams.

Preferred naming unless repository patterns strongly favor another:

```python
@dataclass(frozen=True)
class MeasuredSourceBinding: ...

def probe_real_source(...) -> MeasuredSourceBinding: ...

@dataclass(frozen=True)
class ReviewBundle: ...

def prepare_real_source_review(...) -> ReviewBundle: ...

@dataclass(frozen=True)
class HumanDecisionArtifact: ...

def load_human_decision(...) -> HumanDecisionArtifact: ...
def validate_human_decision(...) -> HumanDecisionArtifact: ...

def build_real_edit_plan(...) -> EditPlanRevision: ...

class LocalPreviewAdapter:
    def render_preview(...) -> Mapping[str, Any]: ...
```

If the actual codebase suggests better exact names, choose them in the plan and
use them consistently in all later tasks.

No task may reference a function/type never defined by that task or an earlier
task.

---

## 9. TDD / step granularity

Every task must contain explicit checkbox steps:

1. write failing test;
2. run exact focused test and show expected failure reason;
3. implement minimal behavior;
4. run exact focused test to green;
5. run focused regressions;
6. commit.

Each implementation step must include enough concrete code/pseudocode/signature
content that a fresh worker can execute it without inventing the API.

Do not write vague instructions such as:
- “add validation”;
- “handle edge cases”;
- “write tests”;
- “implement accordingly”.

---

## 10. Required Review Focus

The plan's `Review Focus` must contain exactly five high-risk input/failure
classes, each pinned to a specific task test.

At minimum cover:

1. source bytes change between probe/review/resume;
2. stale ReviewBundle after model/generation/refinement dependency changes;
3. REJECT/MODIFY accidentally creating a plan;
4. preview request without exact preview authorization or with production scope;
5. VFR/B-frame PTS path accidentally reverting to seconds × nominal FPS or
   decode-order authority.

Each must name the owning task/test.

---

## 11. Required regression strategy

The plan must include fresh end-of-milestone verification commands for:

- `tests/vip_fvs`;
- relevant persistent-index tests;
- relevant Gate-0 inventory/probe tests;
- relevant Gate-3 refinement/plan/placement/render/verifier/QC/receipt tests;
- synthetic CFR/VFR acceptance;
- new real-source prepare synthetic/injected acceptance;
- decision ACCEPT/REJECT/MODIFY behavior;
- preview no-auth fail-closed;
- production-scope preview refusal;
- stale bundle/decision/plan rejection;
- `git diff --check`.

Use the compatible already-present runtime where appropriate:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python`

Do not install anything in plan creation.

---

## 12. Authorization boundaries inside the plan

The implementation plan itself may authorize only future code/test work after
owner approval.

It must clearly state that the implementation milestone does NOT automatically
authorize:

- real preview/render execution on `kolaj-1-uzun.mp4` or any other real file;
- protected/archive media;
- production render/export;
- provider/cloud;
- model download/change;
- Gate promotion.

Implementation tests for preview use synthetic/generated local fixtures.

The prior real semantic pilot authorization does not carry into real preview.

---

## 13. Execution-method assumptions

The owner has already established the preferred implementation execution method:

- one milestone-sized Goal;
- main agent as scheduler/integrator/verifier;
- rolling-frontier/torrent-style subagent execution;
- high useful dependency-safe concurrency;
- TDD;
- bounded task review;
- continuous execution-branch remote checkpoints;
- one whole-branch review near the end;
- no certification campaign.

The plan should preserve this method but must not execute it.

The later implementation Goal should use:
- `subagent-driven-development`;
- `dispatching-parallel-agents`;
- `test-driven-development`;
- `systematic-debugging`;
- `requesting-code-review`;
- `receiving-code-review`;
- `verification-before-completion`.

---

## 14. Dependency DAG

The plan must include an explicit implementation DAG.

A likely shape:

```text
Task 1 ─────┐
            ├──> Task 2 ──> Task 3 ──> Task 4 ──> Task 5 ──┐
real pilot ─┘                                               │
                                                            ├──> Task 7
Task 6 (preview core) ──────────────────────────────────────┘
```

But inspect interfaces and improve the DAG if Task 6 genuinely depends on
Task 5 plan/placement contracts.

Identify which tasks can be decomposed into independent writer/read-only shards
during execution.

Do not force fake parallelism.

---

## 15. Plan self-review

Before commit, perform the writing-plans self-review:

1. spec coverage;
2. placeholder scan;
3. type/signature consistency;
4. Review Focus coverage.

Also verify:

- the plan uses the approved corrected spec `20e7630...`;
- implementation base is `b1784038...`;
- pilot fixes are preserved;
- no synthetic probe is used for real evidence;
- no automatic model editorial decision exists;
- only ACCEPT creates a plan;
- REJECT/MODIFY do not create plans;
- REAL plan remains non-exportable;
- SyntheticRenderAdapter remains synthetic-only;
- LocalPreviewAdapter is distinct;
- real preview execution remains separately authorization-gated;
- no production export/Gate promotion/provider/model-download scope leaks in.

---

## 16. Remote durability

At completion:

1. commit only the implementation plan;
2. push `planning/real-source-fvs-integration-implementation-plan-v1`;
3. fetch again;
4. require local planning HEAD == remote planning HEAD;
5. verify canonical main remained unchanged.

Do not merge to main.

---

## 17. Terminal envelope

Return only:

```
REAL_SOURCE_FVS_PLAN_DISPOSITION=<READY_FOR_OWNER_REVIEW|BLOCKED>
PLAN_BRANCH=planning/real-source-fvs-integration-implementation-plan-v1
PLAN_COMMIT=<sha or NONE>
PLAN_PATH=docs/superpowers/plans/2026-09-21-real-source-fvs-integration-implementation-plan.md
APPROVED_SPEC=20e7630b67901783a299b6f0168b3ac494caa0f6
IMPLEMENTATION_BASE=experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
PILOT_FIXES_PRESERVED=<YES|NO|UNRESOLVED>
TASK_COUNT=<n>
ACCEPT_CREATES_PLAN=YES
REJECT_CREATES_PLAN=NO
MODIFY_CREATES_PLAN=NO
REAL_PLAN_EXPORT_ELIGIBLE=NO
REAL_PREVIEW_AUTH_REQUIRED=YES
PRODUCTION_EXPORT_AUTHORIZED=NO
EXECUTION_METHOD=milestone-sized rolling-frontier subagent-driven implementation
TOP_BLOCKERS=<none or concise list>
NEXT_STEP=Owner reviews the exact written implementation plan before execution.
```

Do not paste the plan, child reports, diffs, or logs into chat.
