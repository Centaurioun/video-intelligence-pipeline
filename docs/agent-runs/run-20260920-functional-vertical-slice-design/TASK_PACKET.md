# TASK PACKET — Functional Vertical Slice Integration Design v1

**Packet ID:** `VIP-FVS-DESIGN-V1-20260920`  
**Executor:** fresh Codex main orchestrator  
**Mode:** architectural design only; no product implementation  
**Planning branch:** `planning/functional-vertical-slice-v1`  
**Owner-approved process:** throughput-first functional completion

---

## 1. Objective

Design the **minimum integrated local/synthetic vertical slice** that turns the project's existing code into one runnable development workflow:

```
local source
  -> Gate-0 inventory/source identity
  -> persistent local semantic retrieval
  -> ranked candidate
  -> source-native temporal refinement / measured PTS
  -> explicit human EditorialDecision
  -> versioned edit plan
  -> local/synthetic render
  -> QC + receipt
```

This design should maximize executable reuse and minimize new framework/glue.

Do not design for Gate promotion, production readiness, provider/cloud execution, protected media, or archive-wide scale.

---

## 2. Immutable evidence refs

Treat these as the primary executable evidence set unless fresh Git evidence disproves them:

- canonical main: `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`
- workspace audit report: `8f43dc1fe2fd66bd87105b0f0d7529d268c54114`
- Gate-0 controller: `99799505834967edc62a0727f5abd704607137b2`
- Gate-1 controller: `fdb39ea358cbf8690321df2790696669818d91d6`
- Gate-2 controller: `2ff37268d032af7287fc1f685e0e76f5b7654d2d`
- Gate-3 controller: `af60ab8d42c481dbbd2ecb141f3d130ab16accc1`
- Gate-3 functional prototype: `d02186627ddb48113b79ddd97022dfc5062200bf`
- persistent local semantic index: `93f5d362091555937bf00ed221bb8dc24d656573`

The minimal first slice is expected to require:
- main / Gate-0 core contracts;
- persistent local semantic index;
- Gate-3 functional implementation.

Gate 1 and Gate 2 are **optional support**, not prerequisites, unless repository evidence proves otherwise.

---

## 3. Process / Superpowers

Use the installed Superpowers plugin.

Use:
- `brainstorming` for the architectural synthesis;
- `dispatching-parallel-agents` for independent source/ref analysis;
- `verification-before-completion` before claiming the design is ready.

Use `systematic-debugging` only if contradictory refs/interfaces or unexpected repository failures are discovered.

Do NOT use:
- `writing-plans`;
- `subagent-driven-development`;
- `test-driven-development`.

The written design must be owner-reviewed before any implementation plan/execution.

---

## 4. Codex orchestration

### Main
- GPT-5.6 Luna / Medium.
- Orchestrator, adjudicator, synthesizer only.
- Keep context small.

### Children
- GPT-5.6 Luna / Medium.
- clean context / no inherited full transcript where supported;
- no nested delegation;
- detailed scratch findings stay file-backed;
- return compact pointer handoffs only;
- terminal children leave the active schedule immediately;
- close if runtime supports it, otherwise mark `TERMINAL_INACTIVE`.

Do not create per-lane GitHub memos.

---

## 5. Required analysis lanes

Run these in parallel.

### Lane A — Main / Gate-0 integration surface

Inspect canonical main first.

Identify the exact existing interfaces needed for:
- source identity / inventory;
- typed temporal coordinates;
- measured PTS/timebase representation;
- candidate/evidence envelopes;
- source immutability/provenance.

Distinguish what is already sufficient on main from Stage-B recovery work that is unrelated to the first vertical slice.

Return:
- exact reusable modules/types;
- missing adapters only;
- integration hazards.

### Lane B — Persistent semantic retrieval

Inspect `93f5d362...`.

Identify the smallest reusable executable path for:
- local indexing;
- generation/model-space identity;
- natural-language query;
- exact ranking;
- candidate source SHA/path;
- measured PTS/timebase;
- thumbnail/metadata if useful.

Determine how to adapt its output to Gate-0/Gate-3 contracts without rewriting the search engine.

Preserve:
- exact ordering semantics;
- source nonmutation;
- generation/model-space identity;
- measured PTS;
- current exact-search behavior.

### Lane C — Gate-3 functional chain

Inspect `d0218662...`.

Find the exact executable chain for:
- candidate ingress;
- measured-PTS temporal refinement;
- human EditorialDecision;
- EditPlanRevision / timeline placement;
- synthetic/local render adapter;
- QC;
- verifier/receipt.

Identify which modules/tests can be reused with minimal adaptation.

Do not use Gate-3 controller/planning prose as a substitute for functional code.

### Lane D — End-to-end seam / UX / conflicts

Using the audit report plus A–C evidence, define:

1. the minimum adapters/glue;
2. the first developer-facing command/API;
3. one synthetic/local end-to-end acceptance scenario;
4. data contract handoffs between retrieval and Gate-3;
5. branch/ref conflicts or duplicated types;
6. what must be deferred.

Prefer the smallest coherent end-to-end path.

---

## 6. Design constraints

The design MUST preserve:

- source media immutability;
- semantic/model timestamps are candidate evidence only;
- exact edit boundaries require source-native measured PTS/timebase evidence;
- no seconds × nominal FPS inference for VFR;
- explicit human editorial decision before edit-plan authority;
- source/provenance identity across retrieval -> refinement -> edit plan -> render/QC;
- local-first operation;
- no provider/cloud requirement;
- no model download as part of this design task;
- no Gate promotion;
- no real/protected-media execution;
- no destructive Git;
- no product implementation in this Goal.

The first slice may use synthetic/dev-local media only.

---

## 7. Product-first rules

Do NOT reopen:
- Gate-0 certification;
- Evidence-DAG certification;
- Gate-1 winner selection;
- Gate-2 reliability/scale mechanisms;
- Gate-3 audit/recertification.

Do NOT create a new generalized orchestration framework.

Do NOT normalize every branch or refactor every duplicate type before the slice works.

Prefer:
- adapters;
- imports/extractions of proven components;
- explicit compatibility shims;
- bounded integration seams.

If Gate 1 or Gate 2 is not required for the first runnable slice, say so explicitly and defer it.

---

## 8. Required design output

Write exactly one durable design:

`docs/superpowers/specs/2026-09-20-functional-vertical-slice-integration-design.md`

Keep it concise: target roughly 1,500–3,000 words, not thousands of lines.

Required sections:

1. `Purpose and Success Criterion`
2. `Selected Architecture`
3. `Exact Source Refs and Reused Components`
4. `Data Flow and Contract Adapters`
5. `First Developer-Facing Command/API`
6. `Synthetic/Local End-to-End Acceptance Scenario`
7. `Implementation Units`
8. `Deferred / Explicitly Out of Scope`
9. `Known Risks and Reconsideration Triggers`
10. `Owner Review Gate`

### Implementation Units

Define a small number of independently implementable units (prefer ~4–7), each with:
- purpose;
- primary source files/refs;
- new/modified integration paths;
- dependency order;
- exact behavioral acceptance test.

Do NOT write a detailed implementation plan yet.

---

## 9. Design decision preference

Unless evidence shows incompatibility, prefer this shape:

### Adapter 1 — retrieval candidate adapter
Persistent-index search hit
-> project candidate envelope with source identity + measured PTS/timebase.

### Adapter 2 — Gate-3 ingress/refinement adapter
Project candidate envelope
-> Gate-3 source-native refinement request/result.

### Adapter 3 — editorial/edit-plan bridge
Refined candidate + human decision
-> versioned EditPlanRevision/timeline.

### Adapter 4 — development render/QC bridge
Edit plan
-> synthetic/local render
-> QC/receipt.

The design may select different boundaries if current code makes a simpler seam available.

---

## 10. First user-facing milestone

The first integrated development milestone should demonstrate, from one command/API surface:

1. use a local/synthetic video source;
2. query it with natural language;
3. return ranked candidate moments with provenance;
4. refine one chosen candidate to measured source-native timing;
5. accept an explicit human/editorial decision;
6. create a versioned edit plan;
7. render using the available synthetic/local adapter;
8. run QC and produce a receipt.

The design should specify the exact CLI/API shape.

No production UI is required.

---

## 11. Preserve branch provenance

The design must identify every reused component by immutable ref and path.

Do not copy code conceptually without preserving source provenance.

For each reused subsystem classify:

- `REUSE_AS_IS`
- `ADAPT`
- `EXTRACT_MINIMAL`
- `DEFER`

Do not propose deleting historical branches/worktrees.

---

## 12. Self-review before commit

Before claiming the design is ready:

- verify every referenced path exists at its named ref;
- verify the proposed interfaces correspond to real code/types or are explicitly new adapters;
- verify the first milestone can be implemented without Gate 1 or Gate 2 unless they were proven necessary;
- scan for hidden provider/network/protected-media assumptions;
- ensure no semantic timestamp is used as an exact cut;
- ensure every implementation unit has a behavioral acceptance test;
- ensure the design is concise and implementation-focused.

Fix design defects inline. Do not launch a certification wave.

---

## 13. Write / branch handling

Work from the primary local checkout:

`/Users/yusuf/Repos/video-intelligence-pipeline`

Do not dirty canonical main.

Use an isolated planning worktree/branch based on:

`origin/planning/functional-vertical-slice-v1`

Write only:
- the design file above;
- no per-lane durable memos;
- no state reconciliation.

Commit and normally push the design to:

`origin/planning/functional-vertical-slice-v1`

No force push.

---

## 14. Terminal result

Return only:

```
FVS_DESIGN_DISPOSITION=<READY_FOR_OWNER_REVIEW|BLOCKED>
DESIGN_BRANCH=planning/functional-vertical-slice-v1
DESIGN_COMMIT=<sha or NONE>
DESIGN_PATH=docs/superpowers/specs/2026-09-20-functional-vertical-slice-integration-design.md
IMPLEMENTATION_UNIT_COUNT=<n or unknown>
GATE1_REQUIRED_FOR_FIRST_SLICE=<YES|NO|UNRESOLVED>
GATE2_REQUIRED_FOR_FIRST_SLICE=<YES|NO|UNRESOLVED>
FIRST_USER_FACING_COMMAND=<compact form or unresolved>
TOP_BLOCKERS=<none or concise list>
NEXT_STEP=<one sentence>
```

Do not paste the full design into chat.
