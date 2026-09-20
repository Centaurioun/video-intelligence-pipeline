# TASK PACKET — Functional Vertical Slice Implementation Plan v1

**Packet ID:** `VIP-FVS-IMPLEMENTATION-PLAN-V1-20260920`  
**Executor:** fresh Codex main orchestrator  
**Mode:** implementation planning only; no product implementation  
**Planning branch:** `planning/functional-vertical-slice-implementation-plan-v1`  
**Owner-approved design:** `fa4faddbbc1e579fba516259ac5c61709046b331`  
**Design path:** `docs/superpowers/specs/2026-09-20-functional-vertical-slice-integration-design.md`

---

## 1. Objective

Create a concise, executable implementation plan for the owner-approved Functional Vertical Slice design.

The plan must preserve the design's five implementation units:

1. Local source / Gate-0 inventory runner
2. Persistent-index retrieval adapter
3. Candidate ingress + measured-PTS refinement adapter
4. Editorial decision + edit-plan bridge
5. Render + QC + receipt coordinator

The plan exists to enable immediate Codex implementation after owner review.

Do not add certification waves, Gate promotion tasks, or governance-only work.

---

## 2. Superpowers

Use installed Superpowers directly.

At task start:

- `writing-plans`
- `dispatching-parallel-agents` for independent source/interface verification
- `verification-before-completion`

Use `systematic-debugging` only if repository evidence contradicts the approved design.

Do NOT use:

- `subagent-driven-development`
- `executing-plans`
- `test-driven-development`

Those belong to implementation, not this Goal.

---

## 3. Codex orchestration

### Main
- GPT-5.6 Luna / Medium
- orchestrator / synthesizer / verifier only

### Children
- GPT-5.6 Luna / Medium
- clean context / no inherited full transcript where supported
- no nested delegation
- detailed scratch stays file-backed
- return compact pointer handoffs
- terminal child leaves active schedule immediately
- close if supported; otherwise mark `TERMINAL_INACTIVE`

Do not create per-lane GitHub memos.

---

## 4. Immutable authorities

Use these exact refs:

- canonical main / Gate-0 core:
  `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`

- owner-approved FVS design:
  `fa4faddbbc1e579fba516259ac5c61709046b331`

- persistent local semantic index:
  `93f5d362091555937bf00ed221bb8dc24d656573`

- Gate-3 functional prototype:
  `d02186627ddb48113b79ddd97022dfc5062200bf`

- workspace-consolidation evidence:
  `8f43dc1fe2fd66bd87105b0f0d7529d268c54114`

Gate 1 and Gate 2 are explicitly NOT required for the first slice.

---

## 5. Planning scope

The plan must produce one runnable local/synthetic development workflow:

```
local source
-> Gate-0 inventory/source identity
-> persistent semantic retrieval
-> ranked candidate
-> measured source-native PTS refinement
-> explicit EditorialDecision
-> versioned EditPlanRevision
-> local/synthetic render
-> QC
-> receipt
```

The first developer-facing command remains:

```
vip-fvs run --source <video> --query "<text>" --index-root <dir> [--fake-embedder] [--scenario <fixture>]
```

The plan must define exact code/test ownership for that command.

---

## 6. Plan-size constraint

This is intentionally NOT another 4,000-line governance artifact.

Target:

- exactly 5 implementation tasks unless repository evidence proves a sixth glue task is unavoidable;
- roughly 1,500–3,000 words total;
- exact files/interfaces/tests;
- no certification appendix;
- no reviewer-wave plan;
- no duplicated project boilerplate.

Reference existing repository rules instead of copying them.

---

## 7. Required source verification lanes

Dispatch focused read-only children before writing the plan.

### Lane A — Gate-0 exact reusable interfaces

Verify actual signatures and test locations for:

- inventory/source identity
- temporal rational/PTS types
- relevant provenance/contract types

Return only:
- exact symbols
- exact paths
- integration cautions

### Lane B — Persistent-index interfaces

Verify actual signatures and tests for:

- generation/index creation
- query path
- `SearchHit`
- generation/model-space identity
- fake embedder path
- exact ranking semantics

Return only:
- exact reusable functions/types
- exact paths/tests
- adapter requirements

### Lane C — Gate-3 functional interfaces

Verify actual signatures/tests for:

- A.1 ingress
- refinement
- EditorialDecision
- EditPlanRevision / TimelinePlacement
- SyntheticRenderAdapter
- verifier/QC/receipt

Return only:
- exact symbols
- exact paths/tests
- minimum import/extraction strategy

### Lane D — CLI / packaging / integration test placement

Inspect main repository packaging/CLI conventions.

Determine:
- where `vip-fvs` should live;
- how imports from the integrated persistent-index/Gate-3 code should be structured;
- where the single end-to-end test belongs;
- minimum fixture paths.

Do not invent a new framework.

---

## 8. Required plan file

Create exactly:

`docs/superpowers/plans/2026-09-20-functional-vertical-slice-implementation-plan.md`

Use the required Superpowers writing-plans header.

The plan must contain:

- Goal
- Architecture
- Tech Stack
- Spec
- Global Constraints
- Review Focus
- File Map
- 5 implementation tasks
- compact dependency order
- final whole-slice verification commands

No certification section.

---

## 9. Task design

Each task must be independently reviewable and TDD-oriented.

Each task includes:

- exact Create / Modify / Test paths
- exact interfaces consumed/produced
- failing test
- exact targeted pytest command
- minimal implementation step
- GREEN command
- relevant regression subset
- commit message

Do not include manually predicted pass counts.

Use:
`Expected: exit 0; selected tests PASS.`

---

## 10. Mandatory behavioral tests

Across the five tasks, the plan must pin these behaviors:

### Source/inventory
- source bytes unchanged
- content digest matches
- revision/source mapping retained

### Retrieval
- repeated query preserves deterministic rank/tie order
- SearchHit retains source SHA/path + integer PTS/timebase
- fake embedder path requires no network/model download

### Refinement
- semantic hit remains non-binding
- source is rehashed before refinement
- digest mismatch fails
- exact source-native PTS/timebase is required
- VFR test demonstrates no seconds × nominal FPS shortcut

### Editorial/plan
- explicit human or clearly synthetic-human decision required
- plan pins refinement/source/decision evidence
- overlapping placements reject
- synthetic plan remains `export_eligible=false`

### Render/QC/receipt
- render attribution maps back exactly
- verifier agreement required
- QC pass required
- receipt contains digest-bound artifacts
- expected `NOT_OBSERVED` claims are retained
- source digest before/after is unchanged

### End-to-end
One test runs the full local/synthetic workflow through `run_vertical_slice(...)` and the CLI wrapper.

---

## 11. Hard boundaries

Do not plan or execute:

- protected/archive media
- provider/cloud calls
- model download
- Gate promotion
- real production export
- Stage-B/macOS recovery work
- Gate-1 winner selection
- Gate-2 scale/reliability expansion
- certification/recertification
- destructive Git
- canonical-main implementation

Fake/deterministic embeddings and committed/synthetic fixtures are allowed.

---

## 12. File-structure preference

Prefer a small integration package on main, for example:

`src/video_intelligence/fvs/`

or the closest existing repository convention found by Lane D.

Do not force this path if repository structure clearly supports a simpler existing namespace.

The plan should minimize copied code.

Prefer adapters around reusable components.

If persistent-index/Gate-3 code must be brought into the active branch, plan the smallest extract/import set needed by the slice rather than wholesale branch transplantation.

---

## 13. Review Focus

Exactly five risks, each tied to an exact test in the owning task.

Highest-priority candidates:

1. stale source path after indexing
2. digest-identical logical revision mapping ambiguity
3. VFR/nonuniform PTS handling
4. synthetic editorial decision leaking into export eligibility
5. receipt claiming success when verifier/QC disagrees

Change these only if repository evidence identifies a more serious user-facing failure mode.

---

## 14. Self-review

Before commit:

- every design section maps to a task;
- all five implementation units are present;
- every symbol/path in the plan exists or is explicitly created;
- no undefined helper/fixture;
- no placeholder/TODO;
- Gate 1/2 remain deferred;
- no certification work appears;
- no real-media/provider/model-download work appears;
- exact PTS/timebase invariant is preserved;
- end-to-end acceptance test exists;
- task dependency order is coherent.

Fix issues inline.

No certifier lanes.

---

## 15. Durable output / branch

Work from the primary root:

`/Users/yusuf/Repos/video-intelligence-pipeline`

Do not dirty canonical main.

Use an isolated planning worktree based on:

`origin/planning/functional-vertical-slice-implementation-plan-v1`

Write only:
- the plan file above.

No lane memos.
No state reconciliation.
No certification closeout.

Commit and normally push to:

`origin/planning/functional-vertical-slice-implementation-plan-v1`

---

## 16. Terminal envelope

Return only:

```
FVS_PLAN_DISPOSITION=<READY_FOR_OWNER_REVIEW|BLOCKED>
PLAN_BRANCH=planning/functional-vertical-slice-implementation-plan-v1
PLAN_COMMIT=<sha or NONE>
PLAN_PATH=docs/superpowers/plans/2026-09-20-functional-vertical-slice-implementation-plan.md
TASK_COUNT=<n>
NEW_PRODUCTION_FILES=<compact list>
MODIFIED_PRODUCTION_FILES=<compact list>
TEST_FILES=<compact list>
GATE1_REQUIRED=NO
GATE2_REQUIRED=NO
CERTIFICATION_WAVE=NO
TOP_BLOCKERS=<none or concise list>
NEXT_STEP=<one sentence>
```

Do not paste the full plan into chat.
