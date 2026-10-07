# Video Intelligence Pipeline — ChatGPT Orchestrator Handoff — Controller-Driven Final Convergence

**Date:** 2026-10-07  
**Purpose:** fresh-ChatGPT continuation handoff after the Remaining-Work controller topology was redesigned to eliminate routine manual side-quest relay and token-wasting periodic polling, and after the project entered final G01/G02/G03 convergence.  
**Repository:** `Centaurioun/video-intelligence-pipeline`  
**Canonical main observed at handoff creation:** `1bdf57b423ae84034184b8c4d2c441616c78301f`  
**Remaining-Work authority observed at handoff creation:** `5062b76d8285f7b2ee138367b928a059cb36608f`

This file is a continuation aid, not a new source of architectural authority. **Fresh repository evidence wins.** If any SHA/state below conflicts with current GitHub, verify the current refs and use the newer repository state.

---

## 1. Fresh-session bootstrap — do this first

A fresh ChatGPT must not resume from conversation memory alone.

Read and verify, in this order:

1. `AGENTS.md`
2. `docs/project/00_PROJECT_CHARTER.md`
3. `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
4. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
5. `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
6. **this handoff**
7. `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
8. `.orchestration/remaining-work/atlas/atlas.json` on `controller/remaining-work/authoritative`
9. current area-controller state/handoffs relevant to the immediate frontier
10. current G01/G02 convergence artifacts under `.orchestration/remaining-work/convergence/`

Then independently fresh-fetch at minimum:

- `main`
- `controller/remaining-work/authoritative`
- `controller/area/A`
- `controller/area/B-AUX`
- `controller/area/C`
- `controller/area/D`
- `controller/area/E`
- `controller/area/G`
- `execution/execution-portfolio-20260924-v1/bootstrap`

Do not trust a controller completion sentence by itself. Verify Git/ref/candidate/tree/evidence before drawing conclusions.

---

## 2. Project objective and invariants — unchanged

The project remains a local-first / selectively hybrid video-intelligence pipeline for a large dance, ballet, music, and performing-arts archive.

Long-term intended flow:

`source/archive -> deterministic inventory/provenance -> semantic useful-moment retrieval -> source-native temporal refinement -> measured PTS/frame evidence -> human editorial decision -> versioned edit plan -> render/export -> technical/editorial QC`

Hard invariants:

- semantic/model/provider timestamps are candidate evidence only;
- exact edit boundaries require source-native PTS/timebase evidence;
- never infer VFR frame positions with seconds × nominal FPS;
- source media is immutable unless separately authorized;
- canonical assertion evidence classes are `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`;
- `NOT_OBSERVED` is a state/availability marker, not an evidence class;
- no silent evidence-strength upgrade;
- no protected/archive execution, provider/cloud activity, model download, production export, Gate promotion, destructive Git, or force push without explicit current authorization.

Gate meanings remain:

- Gate 0 — diagnostic retrieval
- Gate 1 — representation/capability benchmark
- Gate 2 — reliability/scale
- Gate 3 — editing/QC

Current Remaining-Work execution is **local/synthetic engineering closure**, not real archive execution or Gate promotion.

---

## 3. The major orchestration change made in this chat

The user explicitly wanted to stop the old workflow:

`open micro Side Quest -> wait -> manually copy result to ChatGPT -> ChatGPT writes next micro Side Quest -> repeat`

That workflow caused UI confusion, too many pinned chats, unnecessary user relay, and long idle gaps between dependency transitions.

### 3.1 Current preferred topology

Use **few long-lived controllers**, not one user-visible Side Quest per H3/H4.

Primary controller roles:

- `REMAINING_WORK_PORTFOLIO_CONTROLLER` — global control plane, Atlas/authority owner, dependency scheduler, canonical-adoption coordinator, durable-handoff consumer.
- `A_MAIN_CONTROLLER` — Area-A successor chain and bounded convergence repair.
- `C_MAIN_CONTROLLER` — Area-C/C05 and bounded convergence repair.
- `D_MAIN_CONTROLLER` — Area-D/D02-D05 and bounded convergence repair.
- `E_MAIN_CONTROLLER` — Area-E/E05 requalification and bounded convergence repair.
- `G_MAIN_CONTROLLER` — G01 -> G02 -> G03 final convergence.
- `B-AUX_MAIN_CONTROLLER` — historical B05 support anchor; its B05 job is complete unless a new bounded repair is routed to it.

The Portfolio Controller is the **exclusive writer** for:

`refs/heads/controller/remaining-work/authoritative`

Area controllers own only their own area refs/product execution branches and publish compact durable handoffs for Portfolio consumption.

### 3.2 The manual relay loop was successfully broken

The proven pattern in this chat is:

1. Area controller finishes a bounded unit or reaches a real boundary.
2. It writes durable Git state/handoff.
3. Portfolio consumes that handoff and updates shared authority.
4. Portfolio can directly dispatch/steer the relevant long-lived area controller thread when the next dependency opens.
5. The user does **not** need to manually carry ordinary child/side-quest results between controllers.
6. The user returns to ChatGPT only for real owner/architecture/authorization boundaries or terminal controller results.

This worked in practice for Portfolio -> E -> Portfolio -> G progression: E05 v1.0.1 was requalified and handed off; Portfolio reconciled it and directly resumed Area-G; Area-G then refreshed G01 and entered G02 preflight without a manual micro-side-quest relay.

### 3.3 IMPORTANT USER PREFERENCE: NO PERIODIC SCHEDULER / NO 5-MINUTE HEARTBEAT

Earlier controller Goals spawned periodic watchers that checked refs every ~5 minutes. The user explicitly stopped/deleted them because they consumed tokens while idle.

**Do not recreate periodic scheduler/cron/heartbeat polling unless the user explicitly asks for it.**

Preferred waiting behavior:

- long-lived Goal remains alive;
- controller may be `WAITING_EXTERNAL_DEPENDENCY` / waiting for chat / waiting for durable ref advancement;
- when active/continued, it fresh-fetches relevant refs;
- Portfolio dispatches work to area controllers when durable Git state proves readiness;
- use Git as durable memory, not repeated timer-driven polling.

No automation/task scheduler should be created merely to poll controller refs.

### 3.4 User-facing UI rule

The user wants controller names stable and obvious.

When asking the user to create a new persistent controller, label it clearly:

**`🔴 CONTROLLER — PINLE`**

When a controller is permanently finished and no longer useful as a convergence repair anchor:

**`✅ CONTROLLER TAMAMLANDI — PINİNİ KALDIR`**

When steering an existing controller:

**`🟡 STEER — AYNI <CONTROLLER>`**  
**`📌 YENİ GOAL DEĞİL — NORMAL PROMPT/STEER`**

When assigning a new Goal:

**`📌 BUNU GOAL OLARAK VER`**

Do not give the user prompts “for later”. If a prompt is supplied, it should be intended to send **now**.

Do not interrupt an actively working controller merely because a potentially useful steer exists. Fresh-check first. If it is already doing the correct work, wait.

---

## 4. Controller execution philosophy

Controllers are persistent control planes. Their terminal condition is **not** “one child task finished”; it is “my currently authorized frontier is exhausted or a genuine owner hard boundary blocks continuation.”

Normal behavior:

- rolling-frontier scheduling;
- maximum useful dependency-safe concurrency;
- one writer per overlapping mutable path;
- read-only audit/review/verification lanes may run in parallel;
- use child/sub-agent lanes internally; the user should not pin or relay them individually;
- recycle terminal child slots;
- do not manufacture duplicate work merely to occupy agents;
- temporary dependency absence is `WAITING_EXTERNAL_DEPENDENCY`, not false `GOAL_COMPLETE`;
- routine test failures/review findings are handled internally via TDD/systematic-debugging/bounded remediation;
- return to the user only for a true owner/architecture/external/destructive boundary or terminal milestone.

Resource intent from the user: optimize wall-clock time aggressively. The machine is an M5 Pro and the user does not want artificial under-utilization. Still optimize **throughput**, not raw process count: saturate genuinely useful lightweight lanes; avoid oversubscription that slows wall-clock completion.

Current repository resource-policy semantics still govern actual lease values.

---

## 5. Superpowers routing — preserve exactly

Use Superpowers as trigger-based workflows, not as a checklist.

- new architecture/behavior/subsystem/interface design -> `brainstorming`
- approved design requiring executable tasks -> `writing-plans`
- implementation isolation -> `using-git-worktrees`
- 2+ genuinely independent tasks -> `dispatching-parallel-agents`
- implementation behavior change -> `test-driven-development`
- unexpected failure/test/integration problem -> `systematic-debugging` **before proposing a fix**
- completed candidate before integration -> `requesting-code-review`
- received review feedback -> `receiving-code-review`
- any success/completion claim -> `verification-before-completion`
- creating/editing reusable skills -> `writing-skills` with its mandatory RED-GREEN-REFACTOR skill-testing process

Do not create Gate-specific skills merely to store project rules. Project-specific authority belongs in repo specs/plans/packets/protocols.

---

## 6. Six-Cycle Iterative Refinement — current interpretation

### Cycle 1 — Ground truth

All six terminal root candidates required by G01 are current `VERIFIED` in Remaining-Work authority. Canonical main is not the full final integrated product; convergence is intentionally happening in G.

### Cycle 2 — Dependency graph

Current final path is:

`G01 VERIFIED -> G02 integrated candidate -> G02 review/exact verification -> Portfolio reconciliation -> G03 final HARD_VERIFY -> owner final canonical-adoption decision`

### Cycle 3 — Hidden-risk audit

The remaining load-bearing risk is **stale predecessor/source closure during G02 selective integration**, especially Area-A lineage. Whole-tree imports are forbidden because they can overwrite newer B/C/D/F product surfaces.

### Cycle 4 — Evidence arithmetic

A/B/C/D/E/F terminal roots are verified. G01 is verified. G02 and G03 are the remaining current-scope convergence nodes. No real Gate-1 winner, real Gate-2 M4 evidence, protected archive run, production export, or Gate promotion follows automatically.

### Cycle 5 — Orchestration choice

Rejected:

- micro-side-quest-per-node user relay;
- one giant controller with mixed ownership;
- periodic 5-minute polling schedulers.

Selected:

- one Portfolio authority/control-plane controller;
- long-lived area controllers;
- durable Git handoffs;
- direct controller dispatch/steer where supported;
- user intervention only at real owner boundaries.

### Cycle 6 — Current frontier

G01 Gen006 is verified. G02 product mutation is currently stopped at an Area-A exact-dependency authority boundary. The next ChatGPT should fresh-verify whether that boundary still exists before issuing any owner authorization.

---

## 7. Current Git anchors observed at handoff creation

These are **observations**, not permanent truth. Fresh-fetch before acting.

| Ref | Observed SHA | Meaning |
| --- | --- | --- |
| `main` | `1bdf57b423ae84034184b8c4d2c441616c78301f` | PR #55 B05 selective canonical adoption merged |
| `controller/remaining-work/authoritative` | `5062b76d8285f7b2ee138367b928a059cb36608f` | current global Remaining-Work authority; records G01 Gen006 and A07 authority boundary |
| `controller/area/A` | `322d3294ba02cc1567eba191917de8729158f836` | Area-A current-scope complete handoff |
| `controller/area/B-AUX` | `55f8aa08c1d6e8b591e3ff74224e22690608f292` | B05 support handoff complete |
| `controller/area/C` | `40d4e7c7530bdd8e5c9604a9512d213334b36d4c` | C05 complete; parked/waiting convergence support |
| `controller/area/D` | `b931e56f3e196851d0cfcbb6732dfd2a06429dac` | D05 complete |
| `controller/area/E` | `0d24ffba0d939c9ab7ee0187b9e29e5fdb49dcd7` | E05 v1.0.1 requalification accepted/handoff |
| `controller/area/G` | `64853c98c7bd776f8b962bc4b9a6237bac50c4a2` | G01 Gen006 / G02 A07 authority-boundary checkpoint |
| `execution/execution-portfolio-20260924-v1/bootstrap` | `8bd7db6c03e0f65e8c6bae9386a673f0022d2431` | exact G02 source-authority expansion published |

At handoff verification time, `execution/h3-g02-integration-gen2-20261007` was **not observed as a remote branch**. Area-G durable state records a local/preflight branch/worktree and no G02 product candidate yet. Do not infer remote durability until fresh Git evidence says otherwise.

---

## 8. Current verified root vector

Current Remaining-Work authority records:

| Node | State | Candidate | Tree |
| --- | --- | --- | --- |
| H3-A07 | `VERIFIED` | `a7f57f08d8b3755a81751627a9566088633129f3` | `b2f32c8908ed57be92494b9603168817269bca61` |
| H3-B05 | `VERIFIED` | `7daf80e7acac7ef33ff5958dde753415992e578f` | `bbd4bd4373c1d0ed72da39f8a9cc0c4cf986c941` |
| H3-C05 | `VERIFIED` | `8058309f465d87cb2b468e830cdb711a20ad59b4` | `3c44fb9e5d87229bc365543cd0329b5ab070ae3a` |
| H3-D05 | `VERIFIED` | `766a04213d95b1aba22dd09146471bbf30801635` | `1e46eb8996a8b38d1ee99e0137efe5bc2903bbab` |
| H3-E05 | `VERIFIED` | `e52b91d38a9f9c6651a4203eccbe59b03d908905` | `890816e1cd1913fed7f745bf798957c7873d816f` |
| H3-F03 | `VERIFIED` | `c9973e1e59217c0b51d52d58422d8908219e2a77` | `99676eb6187809ce28ae7829b19246e52288caec` |
| H3-G01 | `VERIFIED` | `0d873402958e966eda105427493f5b08a4cc5e03` | `17a72c888de2a14bcd66f08f951a14054858bb08` |
| H3-G02 | `PLANNED` | none | none |
| H3-G03 | `PLANNED` | none | none |

### Important supporting predecessor identities

Area-A:

- A05 `bf7e68e856cc64ddc5ca86be8172331320f77e74`
- A06 `e81afeff19362c2e39a6b39d991f5843988910bd`
- A07 `a7f57f08d8b3755a81751627a9566088633129f3`

Area-D:

- D02 `05283ba6aee71834c2fdcadfa677549ccbdf8f8c`
- D03 `40f468214d2c939ab11ead5d9c9d142bd63b2cca`
- corrected D04 successor `af893c9d6c076e6d16ec7bf844ec415d55a04e4e`
- D05 `766a04213d95b1aba22dd09146471bbf30801635`

Gate-2/F:

- F02 `83bfb1732e18d58688a008fae27785c9f6c6e4ee`
- F03 `c9973e1e59217c0b51d52d58422d8908219e2a77`

---

## 9. Major decisions completed in this chat — do not redo

### B05 canonical adoption

B05 selective canonical adoption was completed through PR #55. Canonical main became `1bdf57b4...`.

The canonical B05 product delta is the reviewed selective three-path candidate:

- `src/vip_fvs/cli.py`
- `src/vip_fvs/coordinator.py`
- `tests/vip_fvs/integration/test_product_index_query.py`

Do not merge the old full B05 execution branch into main.

### C05

C05 is `VERIFIED` at `8058309f...` and provides `src/vip_fvs/multi_source_retrieval.py` plus its integration test.

G02 source authorization for `src/vip_fvs/multi_source_retrieval.py` was separately published through the canonical source-authority admin protocol. Admin ref observed at `8bd7db6c...`. Verifier rules were not weakened and no wildcard grant was authorized.

### D04/D05 semantic correction

A real contract bug was found: D03 intentionally distinguishes `FAILED` from `OMITTED`, while historical D04 verifier conflated all null vectors with `FAILED`.

Owner chose the bounded D04 verifier correction, not a weakened D05 core.

Correct semantics:

- null vector + attributable failure evidence -> `FAILED`
- null vector + no failure evidence -> `OMITTED`

Corrected D04 successor: `af893c9d...`.

D05 then completed and is `VERIFIED` at `766a0421...`.

### E05 v1.0.1

G02 review found E05 accepted candidate changed `tests/vip_fvs/unit/test_real_preview_receipt.py` outside old Frozen Core v1.0.0 write-domain.

Owner authorized a **minimal** versioned v1.0.1 amendment adding exactly that test path and preserving production fail-closed semantics.

E05 candidate identity stayed unchanged:

`e52b91d38a9f9c6651a4203eccbe59b03d908905`

Fresh v1.0.1 review/verification passed; E05 is current `VERIFIED`.

### F03 convergence rule

Do **not** create a new F03 successor merely to fit G02.

Owner already authorized exact predecessor closure:

First materialize six exact F02 prerequisite paths:

- `src/gate2/workload.py`
- `src/gate2/faults.py`
- `src/gate2/recovery.py`
- `tests/gate2/unit/test_workload.py`
- `tests/gate2/unit/test_faults.py`
- `tests/gate2/integration/test_recovery_apparatus.py`

Then apply the full accepted F02->F03 product/test/schema delta over exactly:

- `src/gate2/decision.py`
- `src/gate2/verify.py`
- `src/gate2/cli.py`
- `schemas/gate2/disposition.json`
- `tests/gate2/unit/test_decision.py`
- `tests/gate2/unit/test_verify.py`
- `tests/gate2/integration/test_cli.py`
- `tests/gate2/integration/test_scale_restart_decision.py`

No F02/F03 whole-tree import. No F03 `src/vip_fvs/*` mutation. Preserve B05 CLI/coordinator blobs.

Preserve F03 disposition/evidence exactly:

- BR-7
- `mechanism_eligible=false`
- `mechanism_adopted=false`
- `production_eligible=false`
- `gate_promotion=false`
- `peak_memory=NOT_OBSERVED`
- `materialization_latency=NOT_OBSERVED`

---

## 10. G01/G02 current state — immediate frontier

Current G01 generation is **Gen006**.

Accepted/verified G01 candidate:

- SHA `0d873402958e966eda105427493f5b08a4cc5e03`
- tree `17a72c888de2a14bcd66f08f951a14054858bb08`
- review `APPROVE`
- exact verification `VERIFIED_PASS`

Important refs:

- `.orchestration/remaining-work/convergence/H3-G01-20261007/generation-006/convergence-matrix.json`
- `.orchestration/remaining-work/convergence/H3-G01-20261007/generation-006/resolution-plan.json`
- `.orchestration/remaining-work/convergence/H3-G01-20261007/generation-006/terminal-receipt.json`

G02 is **not yet an accepted candidate**.

Area-G state at handoff creation:

`G02_BLOCKED_A07_MINIMAL_DEPENDENCY_AUTHORITY; G03_LOCKED`

G02 preflight is on fresh canonical base `1bdf57b4...`; no G02 product mutation has been accepted.

### Current open G02 problems

#### `H3-G02-A07-BASE-001`

Already owner-authorized in principle: selective predecessor closure is allowed, whole-tree imports are not. It is not the new hard boundary.

#### `H3-G02-F03-BASE-001`

Already owner-authorized: exact F02 prerequisite closure + exact F03 delta. Area-G still must prove target parity. No new owner decision currently required for this item.

#### `H3-G02-A07-BASE-002` — CURRENT REAL OWNER BOUNDARY

This is the immediate load-bearing blocker as of handoff creation.

The previously authorized A05->A06 3-path + A06->A07 2-path closure is not sufficient for focused A07 test collection on fresh `main`. Seven additional imports are missing.

Exact additional paths/blobs requested by the durable owner-boundary packet:

1. `src/gate0/feasibility/__init__.py`  
   blob `23b05f57d7454ae4ee7236160ec38d5855c0bab4`
2. `src/gate0/feasibility/macos_stage_b_evidence_authority.py`  
   blob `6d1346d08cfd7c4ca48a8301b4c41d1b5049371f`
3. `src/gate0/feasibility/macos_stage_b_evidence_constants.py`  
   blob `ae684e98223c5de3c13da3f8aa9d47659af546f7`
4. `src/gate0/feasibility/macos_stage_b_evidence_git.py`  
   blob `e1a41cb56ba26d21c50addb77b675179c70a9b6a`
5. `src/gate0/feasibility/macos_stage_b_evidence_macho.py`  
   blob `e73e7a47db786d10586a8b91b6cd024c2a0d0a3e`
6. `tests/gate0/unit/evidence_dag_fixtures.py`  
   blob `dd5666c369acafdef9ffd18280e80be0bd88b4b5`
7. `tests/gate0/unit/evidence_dag_oracle_manifest.py`  
   blob `def3ea0608d323c01b488c22f5659450ee707ef6`

Durable boundary packet:

`.orchestration/remaining-work/runs/portfolio-controller/owner-boundary-a07-minimal-closure-20261007.json`

Allowed bounded options currently recorded:

1. authorize **exactly these seven paths/blobs** as minimal A07 predecessor runtime closure, then Area-G reruns collection/focused/regression verification; or
2. provide a compatible accepted A07 successor whose frozen authority includes the exact minimal closure.

Prohibitions:

- no whole-tree A05/A06/A07 import;
- no seven-path materialization without explicit exact authority;
- do not call the collection error a behavioral failure;
- no canonical-main mutation;
- no Gate promotion.

### What the next ChatGPT should do with this boundary

Do **not** automatically authorize it from this handoff.

Fresh-fetch current Portfolio/G state first. If the problem still exists:

- use systematic debugging / exact dependency analysis;
- independently verify the seven blobs really are the minimal closure required by current A07 tests and do not introduce unrelated stale product behavior;
- compare the two bounded options;
- then present/recommend the narrowest owner decision to the user;
- if authorization is chosen, send it as a clearly labeled **STEER** to the existing Portfolio/G controller as appropriate, not as a new micro Side Quest.

If newer Git state has already resolved the boundary, do not reopen it.

---

## 11. Expected finish sequence after the A07 boundary

If exact A07 dependency closure is authorized and verified:

1. Portfolio publishes durable authority/reconciliation.
2. Area-G refreshes G01 as required by current authority.
3. Area-G creates/finalizes G02 selective integration on fresh current main-derived base.
4. G02 integrates only audited exact deltas/closures; no whole-tree imports.
5. G02 runs cross-root regressions, source authorization, temporal/evidence invariants, diff/static/secret checks.
6. Freeze exact G02 candidate SHA/tree.
7. Fresh independent feature review + exact verification bind the same candidate.
8. Portfolio records G02 `VERIFIED` and derives G03 `READY`.
9. Existing `G_MAIN_CONTROLLER` continues automatically into H3-G03.
10. G03 performs final HARD_VERIFY convergence.
11. **Do not merge final integration candidate to main automatically.**
12. Expected legitimate terminal boundary: `READY_FOR_OWNER_FINAL_CANONICAL_ADOPTION_DECISION`.
13. User gives that controller result to ChatGPT; ChatGPT fresh-verifies GitHub and prepares the exact protected-main adoption decision/transport.

No Gate promotion or real/protected archive execution follows from G03 unless separately authorized.

---

## 12. Controller status / what should be active

At handoff creation:

- **Portfolio Controller:** persistent; current authority writer / owner-boundary coordinator.
- **G Main Controller:** current final-convergence owner; may be working or blocked depending on freshest authority.
- **A Main:** Area-A current scope complete; keep available only for bounded convergence repair if routed.
- **B-AUX Main:** B05 support complete; historical anchor / repair only.
- **C Main:** C05 complete; parked/waiting convergence support.
- **D Main:** Area-D current scope complete; repair only if convergence routes a bounded defect.
- **E Main:** E05 v1.0.1 complete; parked/waiting convergence support.

Do not create new user-visible micro Side Quest controllers merely because a repair is needed. Prefer routing the repair to the owning existing controller.

If a controller is visibly still working, do not send a steer just because a new idea exists. Fresh-check Git first and wait unless intervention is actually needed.

---

## 13. User interaction model for the next ChatGPT

The user is comfortable intervening when a real task stalls. The user does **not** require zero interaction; the goal is to remove unnecessary relay.

Expected workflow:

1. Controllers work autonomously.
2. If a controller returns a real owner action / blocker / terminal result, the user pastes that response to ChatGPT.
3. ChatGPT independently verifies GitHub.
4. ChatGPT decides whether to wait, steer the same controller, authorize a bounded path, or create a genuinely new controller.
5. ChatGPT gives only the message that should be sent **now**.
6. User sends it to the named controller.
7. Controller continues its existing Goal whenever possible.

Do not ask the user to manually edit GitHub state or move child results between controllers.

---

## 14. Naming / prompt ergonomics the user explicitly wants

When giving controller instructions, make the action visually unmistakable.

Examples:

### Existing controller steer

`# 🟡 STEER — AYNI G_MAIN_CONTROLLER`

`**📌 YENİ GOAL DEĞİL — NORMAL PROMPT / STEER OLARAK GÖNDER**`

### New controller

`# 🔴 CONTROLLER — PINLE`

`**📌 BUNU YENİ CODEX INSTANCE’INA GOAL OLARAK VER**`

### Finished controller

`# ✅ CONTROLLER TAMAMLANDI — PINİNİ KALDIR`

The user often sends exactly what ChatGPT gives, immediately. Therefore never mix “save this for later” prompts with current actions.

---

## 15. Pending meta-task: turn the proven orchestration pattern into a reusable skill

The user explicitly wants the newly proven controller pattern preserved for later reuse, ideally as both project documentation and a reusable skill.

The pattern to preserve is:

**controller-driven durable-handoff orchestration without periodic polling**

Trigger symptoms:

- many dependent long-running agents/controllers;
- user is manually relaying child results;
- many pinned micro Side Quests create UI confusion;
- periodic polling/heartbeat schedulers waste tokens while idle;
- durable Git state already exists and can be used for handoff/readiness.

Desired behavior:

- one Portfolio/control-plane controller;
- persistent area controllers;
- Git-backed durable handoffs;
- direct controller dispatch/steer when dependency opens;
- passive waiting rather than scheduled heartbeat polling;
- user only handles real owner boundaries;
- no duplicate product work;
- exclusive writer ownership;
- fresh verification before every transition.

When creating the reusable skill, **REQUIRED:** use `superpowers:writing-skills` and obey its RED-GREEN-REFACTOR process.

There is already real baseline evidence for the RED/GREEN story:

- RED / undesired behavior: 5-minute scheduler watchers consumed tokens while idle; micro Side Quest relay caused user confusion and manual copy/paste burden.
- GREEN / desired behavior: Portfolio consumed durable refs/handoffs, reconciled authority, and directly resumed Area-G; E/Portfolio/G progressed without manual relay of every child result.
- REFACTOR target: formalize “no periodic scheduler by default”, exact owner boundaries, durable Git handoff format, and direct controller routing.

Do not turn project-specific SHAs/rules into the generic skill; keep project-specific authority in this repository.

---

## 16. Repository discipline / safety

Authority order:

`explicit user authorization > frozen architecture/governing specs > approved design > implementation plan > task packet > controller ruling > child implementation choice`

Still require explicit current authorization for:

- protected/archive execution;
- provider/cloud calls or network egress outside routine authorized dev dependencies;
- model/checkpoint downloads;
- production promotion/export;
- Gate promotion;
- destructive cleanup;
- real-media editing/export.

Never use hard reset, `git clean`, force push, reflog expiration, destructive branch/worktree cleanup, or recovery-object pruning without explicit authorization and safe recovery evidence.

Do not silently mutate canonical main from controller work.

---

## 17. Verification discipline

Before any success/completion claim:

- fresh-fetch the relevant ref;
- verify exact candidate SHA/tree;
- verify review and exact verification bind the same candidate;
- distinguish candidate/product SHA from later evidence/head SHA;
- verify remote durability/fetch-back;
- classify claims as VERIFIED / MATCHED / NOT_OBSERVED / BLOCKED / inference;
- do not convert inherited workspace-verifier baseline findings into candidate failures without evidence;
- do not ignore a new candidate-specific integrity/source-authority failure merely because historical baseline findings exist.

Repository evidence wins over controller prose.

---

## 18. Immediate instruction to a fresh ChatGPT

1. Read the bootstrap files and this handoff.
2. Fresh-fetch all mutable refs.
3. Determine whether `H3-G02-A07-BASE-002` is still open.
4. If G/Portfolio has advanced, use the newer state and do not replay stale instructions.
5. If the A07 minimal-closure boundary is still current, independently analyze the exact seven requested paths/blobs and recommend the narrowest defensible owner decision.
6. Keep the long-lived controller architecture; do not fall back to user-managed micro Side Quests.
7. Do not create polling schedulers/5-minute heartbeat automations.
8. Preserve the finish sequence G02 -> G03 -> owner final canonical-adoption decision.
9. Continue to use Six-Cycle Iterative Refinement for substantial reconciliation/architecture decisions.
10. When the user provides a controller result, verify GitHub first, then give only the immediately actionable steer/decision.

---

## 19. Short state summary

**Current authorized local-first engineering scope is not finished yet.**

A/B/C/D/E/F terminal roots: `VERIFIED`.  
G01: `VERIFIED` (Gen006).  
G02: not yet accepted; currently blocked at an exact A07 minimal dependency-closure authority boundary unless newer Git state has resolved it.  
G03: locked on G02.  
Canonical main: does not yet contain the final six-root integrated state.  
Final expected hard boundary: `READY_FOR_OWNER_FINAL_CANONICAL_ADOPTION_DECISION`.

The main orchestration lesson of this chat is now part of the handoff: **Portfolio + durable Git handoffs + persistent area controllers, without periodic polling and without routine manual side-quest relay.**