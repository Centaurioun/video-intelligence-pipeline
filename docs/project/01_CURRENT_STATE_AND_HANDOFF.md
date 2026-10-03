# Video Intelligence Pipeline — Current State & Handoff

> **Fresh-session continuity:** read `docs/project/04_FRESH_SESSION_EXECUTION_HANDOFF_2026-10-03.md` for the frozen D5 -> D6 recovery procedure. The mutable resume pointer has since advanced through D6; the checkpoint below is authoritative for D7.

## 0A. 2026-10-03 Remaining-Work Execution Atlas Current-State Override

This section is the current day-to-day orchestration authority and supersedes conflicting process/resource/topology wording below. Historical scientific/Gate evidence and SHAs remain unchanged.

Current execution authority:

- `docs/superpowers/specs/2026-10-03-remaining-work-execution-atlas-and-parallel-verification-design.md`
- `docs/superpowers/plans/2026-10-03-remaining-work-execution-atlas-implementation-plan.md`
- `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`

Current behavior:

- BUILD / VERIFY / REPAIR execute concurrently.
- BUILD_GREEN may unlock dependency-safe later H3/chapter work while earlier verification/review/repair continues.
- Numeric chapter order is not a hard barrier.
- Every H3 feature candidate receives asynchronous code review before convergence/current-main integration; review is not a global BUILD barrier.
- Top-level roots and child lanes use adaptive useful concurrency; old fixed/four-root descriptions are historical.
- HEAVY_CPU/FFMPEG local-development leases start at 2 under v5 and may calibrate to 3; MODEL_MPS is calibrated separately.
- Future work is represented by the Remaining Work Atlas plus versioned prompt cores/launch overlays/Launch Packs. Fresh controllers reconcile deltas instead of redesigning the backlog.
- Current H0=100 targets the authorized local-first implementation+verification finish line; separately authorized protected/archive/provider/production/Gate work remains outside that denominator until rebaseline.

## 0B. 2026-10-03 Remaining-Work Atlas Chunk-D7 checkpoint

Chunk A policy promotion remains canonical on `main`.

Chunk B Atlas machinery remains durable on:
`execution/remaining-work-atlas-machinery-20261003@fd416e9ec03a2d4a5e7899dbd3d0422bec494602`.

Chunk C frozen Atlas remains durable on:
`execution/remaining-work-atlas-toc-20261003@35585a13f1f51ac106ec67902ef6df067423c73f`.

Prompt-library durable chain:
- D1 / H1-A: `execution/remaining-work-prompts-h1-a-20261003@fa7aeb40487ca7b767e94fbb76f094eb0b43779e`
- D2 / H1-B: `execution/remaining-work-prompts-h1-b-20261003@97082e54de6bd1197e03dc1ab5b8ef0068ba7e42`
- D3 / H1-C: `execution/remaining-work-prompts-h1-c-20261003@14c4d3ba737e2b8658a13c49836a17f49b2f0e11`
- D4 / H1-D: `execution/remaining-work-prompts-h1-d-20261003@daf56385d0d9777f5d90abeb479a1e3c2112c9db`
- D5 / H1-E: `execution/remaining-work-prompts-h1-e-20261003@bd8ab438e792801cebb58706dce76a974b984ca5`
- D6 / H1-F: `execution/remaining-work-prompts-h1-f-20261003@ddb3eb23401da9d8b53d063a20cbd0d57e9d5ef6`
- D7 / H1-G: `execution/remaining-work-prompts-h1-g-20261003@9dd524886ec482a02bba6b98a92aec72f6ee0f27`

Current D7 state:

- H1-G prompt cores frozen: `H3-G01..H3-G03`
- complete frozen prompt library: `33` across `H1-A..H1-G`
- H3-G01 computes actual root overlap/contract deltas only; H3-G02 owns isolated serial-tight-coupling integration; H3-G03 is VERIFY_ONLY
- clean Git merge is not semantic proof; convergence does not reopen settled architecture
- preserved Gate-2 certified candidate is mechanism/reference evidence only; stale Gate-2 controller/runtime state is not imported
- real reliability/scale outcome remains `NOT_OBSERVED`; no ANN/vector database/cache/queue/daemon/other mechanism is preselected or adopted
- H3-F03 remains `HEAVY_CPU` under resource-policy v5; H3-F01/F02 remain `LIGHTWEIGHT_CPU_TEST`
- verified FVS chain is the regression baseline, not replaced
- temporal authority remains source-native measured PTS/timebase only
- semantic candidates remain `MATCHED` and non-binding until measured refinement
- human editorial decisions remain `EDITORIAL_INFERENCE` and sealed append-only lineage
- plan revisions are digest-bound and exact prior-revision linked
- render scope remains `NON_PRODUCTION_PREVIEW`
- E04 resource class: `FFMPEG_HEAVY` under resource-policy v5; generated/non-protected fixtures only for automated real-tool runs
- independent verifier + TechnicalQC + receipt closure does not grant production/export authority
- visual/audio/editorial suitability remains `NOT_OBSERVED` unless separately evidenced
- GitHub refetch/hash/metadata static audit: `PASS`
- exact branch runtime verifier: `NOT_OBSERVED`
- controller state: `PROMPT_LIBRARY_FULL_H1_A_H1_B_H1_C_H1_D_H1_E_H1_F_H1_G_FROZEN`
- Launch Overlay generated: `NO`
- Launch Pack generated: `NO`
- prompts dispatched: `NO`
- next chunk: **E — Launch machinery: renderer, overlays, batch selection tests, first real Launch Pack (do not dispatch yet)**

Do not regenerate H1-A..H1-G merely because their prompt files are not yet on `main`; resume from the exact D7 branch/closeout above.


## 0. 2026-09-24 Execution Portfolio Current-State Override

This section is the current day-to-day development handoff and supersedes older routine orchestration/review/certification instructions below where they conflict. Older Gate states, SHAs, audits, and evidence remain historical/current scientific evidence as labeled; this override changes process orchestration, not Gate maturity or scientific evidence.

### Current execution epoch

The project is now governed for ordinary repository development by the **execution-first Execution Portfolio** model.

Current process reading order:

1. `AGENTS.md`
2. this current handoff
3. `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`
4. `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`
5. `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
6. `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
7. `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
8. `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`
9. `docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md`

### Execution policy

- Code/tests/working capabilities are prioritized over intermediate review/certification.
- Formal review/certification is deferred to a later owner-directed epoch.
- TDD, systematic-debugging, regression/integration tests, deterministic checks, and verification-before-completion remain required where applicable.
- Large independent milestones may use multiple isolated root Codex/DeepSeek branches/worktrees when the Execution Portfolio DAG permits.
- Each root owns only its assigned execution branch and never merges canonical main.
- Preferred delegation is Root -> Area Lead -> Worker when nested delegation is positively supported; otherwise flatten to Root -> Workers.
- Use maximum useful safe concurrency; no fixed agent quota and no fabricated work.
- Finished children close and capacity is recycled.
- Problems use bounded remediation and durable Problem records; blocked descendants may park while independent work continues.
- Actual cross-root overlap is analyzed before integration.
- Canonical-main integration remains an explicit owner decision.

### Current Codex model policy

Codex requests model family `LUNA` with reasoning `medium`.

At each Goal start, resolve one actually supported concrete Luna model, freeze it for that Goal, and record requested/resolved/effective identity where supported.

Do not silently switch model generation within one Goal.

Historical records naming older concrete Luna model identifiers remain truthful historical provenance.

### Current resources

Current resource policy:

`docs/portfolio/portfolio-v1/resource-policy-v5.yaml`

Important distinction:

- logical root/child writer concurrency is adaptive and dependency-safe;
- worktree administration is serialized;
- HEAVY_CPU ordinary-development lease starts at 2 under v5 and may calibrate to 3 when stable/useful;
- FFMPEG_HEAVY ordinary-development lease starts at 2 and may calibrate to 3; MODEL_MPS is calibrated separately and never authorizes a model download;
- canonical-main integration is a separate single-owner/owner-authorized operation.
- routine missing development/test prerequisites are root-owned ENABLE work under resource-policy v5;
- shared project-environment mutation is serialized under `ENV_ADMIN`;
- Goal-local project/user-scoped environments may be created/repaired automatically;
- public package-registry retrieval solely for routine development dependencies is authorized;
- Homebrew/system-wide mutation, provider/model activity, model/checkpoint acquisition, protected media, credentials/private registries, and unrelated network activity remain outside routine prerequisite authority;
- environment/import/collection failure is not behavioral TDD RED;
- explicit narrower Gate/task authority remains stronger; Gate-0 Revision-18 is not widened.

### Authority boundaries unchanged

This process transition does **not** authorize:

- protected/archive-media execution;
- provider/cloud activity;
- model download/change outside current verified runtime availability;
- production render/export;
- Gate promotion;
- destructive Git cleanup;
- branch deletion/hygiene;
- silent canonical-main integration.

Canonical evidence classes and exact temporal rules are unchanged.

### Immediate pre-Codex sequence

Canonical process-policy promotion and remote branch-hygiene/reduction are complete.

Historical branch recovery is preserved through `archive/history/branch-preservation-v1` and the canonical recovery ledger at `.orchestration/maintenance/branch-hygiene-cleanup-v1/preservation-recovery.json`.

No substantive product Codex Goal has started merely because those repository-maintenance steps completed.

The remaining preparation sequence is now:

1. run one bounded S0 Codex local/remote synchronization on the primary local repository;
2. preserve and inventory local-only branches/worktrees; do not destructively clean them;
3. have a fresh ChatGPT verify the S0 report against current GitHub;
4. run one non-implementation S1 Portfolio Bootstrap / Worktree Admin Codex session;
5. derive/freeze the first Execution Portfolio DAG from actual current code/dependencies;
6. create the dependency-safe root branches, linked worktrees, portfolio manifest, and task packets;
7. independently verify S1;
8. only then launch the first substantive parallel root Codex portfolio.

Full bootstrap instructions are in `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`.

The historical four-Gate controller topology below is not the mandatory current filesystem/execution topology for new product work.

---


**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/DeepSeek Harness/Codex sessions  
**Update ownership:** independent reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-22  
**Canonical anchor after this reconciliation refresh:** `main` at the final fetched HEAD  
**Latest reconciliation:** `docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md`  
**Prior reconciliation:** `docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md`  
**Historical Gate-controller reconciliation snapshot (2026-09-15; preserved provenance):**

- Gate 0 snapshot: `0ed4ae84fce07aa86d094d4f1e02775e095e93be`.
- Gate 1 operational controller: `controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`.
- Gate 2 operational controller: `controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`.
- Gate 3 snapshot: `af60ab8d42c481dbbd2ecb141f3d130ab16accc1`.

**Gate-3 accepted functional code SHA:** `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`  
**Gate-3 accepted evidence head (docs-only over the code SHA):** `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`  
**Gate-3 corrected docs preservation tip:** `d02186627ddb48113b79ddd97022dfc5062200bf`  
**Gate-3 independent acceptance audit commit:** `8f4b6afb6f0f4d4d605ca7354f00320edd732f60`
**Gate-3 historical authority and plan commits:** `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7`, `c926195b19edea00171f1824299dbb9d4cbdde02`
**Gate-3 functional disposition:** `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`  
**Gate-3 historical static-security disposition (unchanged):** `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`  
**Gate-3 deferred hardening (unchanged):** `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION`  

**Historical four-Gate bootstrap commit:** `369e8a6b141b36c81b947e406b00676987553aa4` (recoverable through `archive/history/branch-preservation-v1`).
**DeepSeek executor amendment:** `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md`  
**Technical authority:** explicit current user authorization and verified governing repository evidence override this summary.

---

## 0. 2026-09-21 Superseding Current-State Overlay

This section supersedes older operational/topology/frontier statements below where they conflict. Historical Gate records remain preserved for provenance.

### Functional vertical slice

Historical functional vertical-slice head: `48d8889e2bc36f808128250bc67e794ff49b43f3`,
recoverable through `archive/history/branch-preservation-v1`. Current navigation and
completion evidence: `docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md`.

Last substantive FVS code commit before final review/docs:

`221b5a96a4e81e2360281e9c6d5c5b003db85364`

Independent reconciliation:

`docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md`

Reconciled disposition:

`FVS_MILESTONE_FUNCTIONAL`

Verified bounded evidence at final review:

- FVS: 42 passed;
- Gate-0: 179 passed;
- persistent-index focused closure: 138 passed / 10 skipped;
- Gate-3 synthetic FVS: 1 passed;
- fresh-process CFR/VFR CLI acceptance: 2 passed;
- final whole-branch review: no unresolved load-bearing blocker.

The remotely durable development chain now connects:

`Gate-0 inventory/source identity -> persistent semantic retrieval -> ranked candidate -> source-native measured PTS refinement -> explicit editorial decision -> versioned edit plan -> synthetic render -> verifier/QC -> digest-bound receipt`.

This is local/synthetic development evidence only. It is not Gate promotion, real model validation, protected/archive-media validation, production render/export, or archive-scale readiness.

### Active workspace / executor model

The primary active project root is:

`/Users/yusuf/Repos/video-intelligence-pipeline`

Historical Gate worktrees are evidence/integration sources, not the default place to start new work. Do not retire them destructively until their dirty/unique state has been preserved and the relevant executable assets are integrated.

Repository-wide execution policy is now:

- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`

User-facing Goals are milestone-sized. Main agents act primarily as schedulers/integrators/verifiers; dependency-safe work is decomposed into many isolated child lanes with compact file-backed handoffs. Active execution branches are synchronized to origin at Goal start, coherent integration checkpoints, and Goal end. Routine formal certification is not the default.

### Local semantic implementation + real pilot

Historical implementation readiness head: `ca3e1785b8a590f0952bf1760260be5f9eeb0866`.
Historical one-file real-pilot head: `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`.
Both remain recoverable through `archive/history/branch-preservation-v1`. Current navigation
and reconciliation: `docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md`.

Independent reconciliation:

`docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md`

Reconciled real-pilot disposition:

`LOCAL_SEMANTIC_REAL_PILOT_PASS`

Fresh bounded evidence on the exact authorized developer-local source:

- frozen local SigLIP model: verified and used on Apple MPS;
- source SHA unchanged before/after;
- persistent index: 59 rows at 4.5 s sampling, 52.55 s wall time;
- two equivalent seven-query invocations: byte-identical;
- frozen anchor-retrieval rubric: 7 STRONG / 0 USEFUL / 0 WEAK / 0 MISS;
- source-native deterministic refinement: 7/7 Top-1 candidates binding-eligible;
- semantic timestamps remained non-binding candidate evidence.

This is a one-file local pilot. It is not Gate-1 winner evidence, archive-wide quality evidence, production readiness, or Gate promotion.

The pilot exposed bounded real-world parser/runtime defects. Tested fixes are remotely durable on the experiment branch at `0a1c1a0218643b05d6c3652d1d08ac6d201d7094` in:

- `src/gate3/container.py`;
- `experiments/persistent_local_index/local_model.py`.

Future real-source continuation must not silently restart from the pre-pilot implementation tip and lose these fixes.

### Current global frontier

The old Gate-by-Gate Stage-B-plan frontier is no longer the project's primary day-to-day execution path.

The next recommended product design target is **Real-Source FVS Integration**:

`authorized developer-local media -> real local semantic retrieval -> source-native measured refinement -> explicit editorial decision -> versioned plan -> non-production render/QC -> receipt`

The next design must preserve:
- source immutability;
- semantic candidate non-binding status;
- exact measured PTS/timebase authority;
- no production export without separate authorization;
- no protected/archive-media expansion without separate authorization;
- no Gate-1 winner or Gate-2 promotion claim.

### Still NOT_OBSERVED / not authorized

- protected/archive-media execution;
- production render/export on real media;
- Gate promotion;
- archive-wide semantic quality;
- archive-scale end-to-end reliability;
- OS/process-level egress denial.

Provider/cloud activity was not observed in the pilot and model download did not occur; do not upgrade this to OS-level egress proof.

## 0A. 2026-09-22 Real-Source FVS Mainline Integration Overlay

The bounded local-real preview milestone is now represented by the accepted
implementation, remediation evidence, and policy surface integrated from the
verified remediation lineage. Its disposition is:

`REAL_SOURCE_FVS_LOCAL_NON_PRODUCTION_PREVIEW_PASS`

The terminal bounded attempt is the v4 authorization and receipt lineage in
`docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/`.
The checked-in evidence records a developer-local source SHA, stream 0,
timebase `1/600`, and measured source interval `[35110,35120)`; the output
records one video stream, matching timebase, and a measured 10-tick duration.
These are `MEASURED` technical facts. Semantic timestamps remain candidate
evidence and are not binding edit boundaries.

Independent verifier, technical QC, and authoritative receipt revalidation are
recorded as `PASS` for the v4 attempt. Focused `tests/vip_fvs` evidence is 254
passed; the broader remediation ledger records Gate-0 179 passed, persistent
index 179 passed/10 skipped, and the documented generic workspace-verifier
baseline exclusions. These counts are evidence records, not a claim that every
suite was rerun during this reconciliation.

The human editorial `ACCEPT` belongs to the preceding acceptance record and is
not inferred from the technical preview. Visual/audio observation remains
`NOT_OBSERVED`. `production_eligible=false`, `export_eligible=false`, no
production/export execution occurred, and provider/network/model activity is
`NO_OBSERVED` only—not OS-level egress proof.

The failed v2 attempt and diagnostic portfolio remain preserved as historical
failure/root-cause evidence; they do not define current status. Protected or
archive-wide execution, Gate promotion, archive-scale quality, and production
readiness remain `NOT_OBSERVED` and unauthorized.



---

## 1. Current Global State

**Material event reconciled by this refresh:** the Gate-3 local synthetic functional prototype epoch completed and was independently accepted (`GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`) at accepted functional code SHA `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` / accepted evidence head `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`, with the historical static-security disposition and the owner's deferred-hardening marker preserved unchanged. Gate-3 development is now `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`; Gate-3 maturity remains `M1_CONTRACTED`. (The previous refresh recorded the Gate-2 `M1_CONTRACTED` → `M3_SYNTHETIC_READY` transition and the recovery of Gate 1's already-material `M3_SYNTHETIC_READY` state.)

Gate-0 synthetic implementation: `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`.

Gate-0 maturity: `M3_SYNTHETIC_READY`.

Primary platform: `NATIVE_APPLE_SILICON_MACOS`.

Linux/bwrap: `FROZEN_DORMANT_BACKEND`.

Stage A: `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`.

Stage-A certified candidate: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`.

Stage-A certification closeout: `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`.

Stage B: `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`.

Stage-B Gate-0 evidence state: `STAGE_B_C2_IMPLEMENTATION_PLAN_REVISION_AWAITING_OWNER_APPROVAL`. No Stage-B `CERTIFIED_CANDIDATE_SHA` exists.

Provider-probe diagnostic: `STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`.

Gate-0 execution base: `865c55c30147eb5320a80b70344f6201f98332f8` (see the Gate-1 caveat in §4: this base is never acceptable as a real Gate-1 prerequisite).

Issue #17: `INACTIVE`.

No Gate promotion has occurred.

---

## 2. Four-Gate Portfolio Topology

Portfolio state: `FOUR_GATE_PORTFOLIO_TOPOLOGY_ACTIVE_BOOTSTRAP_CERTIFIED`.

Persistent local topology remains exactly:

- `/Users/yusuf/Repos/video-intelligence-pipeline` — admin/canonical/reconciliation only;
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`;
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate1`;
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`;
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate3`.

Seven temporary bootstrap/certification worktrees were reported safely removed after evidence durability checks. GitHub cannot directly observe the local filesystem; the durable remote refs/evidence remain preserved.

Bootstrap evidence:

- historical bootstrap commit: `369e8a6b141b36c81b947e406b00676987553aa4` (recoverable through `archive/history/branch-preservation-v1`);
- certified candidate: `6ee94b394a7975ea75aad50d2763318ede43eb40`;
- recorded closeout head: `21c131b7459bb0ad28a483abd9a39cf4a706712f`;
- `REMOTE_DURABILITY=PASS`.

---

## 3. Active Executor Architecture

Portfolio governance is executor-agnostic. The preferred active Gate controller is:

`DEEPSEEK_HARNESS`

Codex remains permitted for admin synchronization, fallback/recovery, or separately authorized verification. Codex and DeepSeek Harness must never be simultaneous writers on the same Gate controller branch/worktree.

Current executor authority:

- spec: `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md`;
- controller profile: `docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`;
- resource policy: `docs/portfolio/portfolio-v1/resource-policy-v2.yaml`;
- activation plan: `docs/superpowers/plans/2026-09-13-deepseek-harness-four-gate-activation.md`.

Harness capability assumptions must be positively verified per Gate session. A durable Goal is one completion objective, not a scheduler by itself; autonomous repeated rounds require the goal-round continuation capability. Subagent delegation must also be observed as available before it is relied upon.

The root Harness agent is primarily controller/scheduler/integrator/verifier. Independent bounded work should be delegated to separate-context children when useful. Child prompts must be self-contained. Writer children require exclusive path ownership or isolated temporary child worktrees; the parent/controller owns integration.

Durable Goal semantics are current-frontier, not unconditional Gate completion. Allowed frontier outcomes:

- `GOAL_COMPLETE_CURRENT_FRONTIER`
- `GOAL_PARKED_UPSTREAM_DEPENDENCY`
- `GOAL_BLOCKED_AUTHORIZATION`
- `GOAL_BLOCKED_TECHNICAL`
- `GOAL_NEEDS_ARCHITECTURE_REVIEW`

---

## 4. Gate Controller Refs / States

Refs below are the dated reconciliation snapshot from the header unless a Gate is explicitly labelled
`MOVING`. Each ref is the freshly re-fetched remote head, not a locally cached tracking ref.

### Gate 0 — Diagnostic Retrieval

Historical Gate-0 controller snapshot: `0ed4ae84fce07aa86d094d4f1e02775e095e93be`.
Current Gate-0 authority is on canonical main in the Rev18 design, V7 plan, owner approval,
and implementation authorization records.

Maturity remains `M3_SYNTHETIC_READY`. Stage-B disposition remains
`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`; no Stage-B certified
candidate exists.

Current substantive frontier: owner review/approval of the revised (revision 2) C² implementation plan
before Implementation Phase A. Phase A (Tasks 1–8) is unauthorized pending that approval; Task 9's live
signed App-Sandbox hostname probe requires separate explicit owner authorization. No plan task has been
executed. A plan revision is not implementation completion.

### Gate 1 — Representation / Capability Benchmark

Controller:

`controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`

Maturity: `M3_SYNTHETIC_READY` (recovered here from durable Gate-local evidence; the previous
`M1_CONTRACTED` entry was stale).

Certified synthetic candidate: `2db80cdc666ef28e00e078db53d107b00a2bd41c`.

Readiness receipt: `docs/gates/gate1/synthetic-readiness-receipt.md`.

Real benchmark, model, provider and winner evidence: `NOT_OBSERVED`. The recorded synthetic fixture result
(Arm A `Hit@1 = 0.5`, Arm B `Hit@1 = 1.0`) is test-fixture evidence only.

Frontier: `PARKED_UPSTREAM_DEPENDENCY` — real Gate-1 execution awaits an exact validity-bearing Gate-0
terminal milestone/receipt SHA. The Gate-0 continuation base `865c55c30147eb5320a80b70344f6201f98332f8`
is never acceptable as that prerequisite. No model/provider winner may be selected without measured
evidence. No real benchmark is authorized by this refresh.

### Gate 2 — Reliability / Scale

Controller:

`controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`

Maturity: `M3_SYNTHETIC_READY`.

Certified candidate: `88bff2e1be00bf3717a48c00a3529cabce3d16b5` — the revision that produced the verified
M2/M3 evidence and that the receipts cite.

Gate-local M3 closeout / state reconciliation: `2ff37268d032af7287fc1f685e0e76f5b7654d2d`
(documentation-only; the pre-reconciliation closeout head was `ffe06da2cc1b26ea9f77125b108ed88312d352f4`).
No verification is claimed to have run at any SHA after the certified candidate; the certification remains
valid for later heads only because every post-candidate commit is documentation-only.

Verified at the certified candidate (Gate-local `MEASURED`, `MATCHED` by the independent reconciliation):

- M2 criteria 9/9 and M3 criteria 8/8 derive true;
- 233 Gate-2 tests pass and `scripts/verify-gate2.sh` exits `0`;
- the `M4` request is refused with exit `2`.

Reliability/scale deficit: `NOT_OBSERVED`.

Mechanism justified: `NONE` (nine mechanism rows, zero adoption).

M4: `NOT AUTHORIZED / NOT READY`.

Execution authorization: `EXECUTED AND EXHAUSTED` at the certified `M3` frontier; it authorizes no further
Gate-2 implementation. Any further Gate-2 implementation requires new explicit owner authorization at an
exact candidate identity.

Frontier: `PARKED_UPSTREAM_DEPENDENCY`.

Primary blockers for real Gate-2 outcome work:

- `DEP-1` — `PARKED_UPSTREAM_GATE0`: an executable honest Gate-0 serial baseline with its own accepted receipt;
- `DEP-5` — exact authorized real Gate-2 workload;
- `DEP-6` — frozen real upstream dependency set;
- `DEP-9` — accepted real runtime/sandbox identity;

together with the existing Gate-0 remediation dependencies `DEP-2`, `DEP-3`, `DEP-4`, `DEP-10`
(`PARKED_GATE0_REMEDIATION`) and the real-outcome bound `DEP-7` (`PARKED_FOR_REAL_OUTCOME_PROTOCOL`), all
parked as recorded in Gate-local state. `DEP-8` remains `RESOLVED` only for the synthetic Gate-2 artifact
surface.

`M3_SYNTHETIC_READY` does **not** mean real pipeline reliability, archive-scale readiness, production
readiness, a measured reliability/scale deficit, justification of any infrastructure mechanism, or `M4`
readiness.

Queued Gate-2 hardening `C-1`…`C-10` remains `QUEUED_NON_BLOCKING_HARDENING`: non-blocking, unexecuted, and
**not** authorized merely by this reconciliation. Acting on it now would stale the certified candidate and
require a newly authorized recertification cycle, which does not exist.

### Gate 3 — Editing / QC

Historical Gate-3 controller snapshot: `af60ab8d42c481dbbd2ecb141f3d130ab16accc1`.

Maturity remains `M1_CONTRACTED`. Protected-media editing/export, real-media validation and production QC
remain `NOT_OBSERVED` and unauthorized. A **Gate-3 local synthetic functional prototype implementation now
exists** on an isolated functional worktree/branch and is independently accepted; the earlier statement
that "no Gate-3 implementation exists" is superseded.

Accepted functional epoch:

- accepted functional code SHA: `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`;
- accepted evidence head (docs-only over the code SHA): `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`;
- base / frozen candidate: `d36765212ecb34e0aa7565998b47969a2253d67e`;
- accepted functional implementation head: `d02186627ddb48113b79ddd97022dfc5062200bf`,
  recoverable through `archive/history/branch-preservation-v1`;
- functional disposition: `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`;
- independent acceptance audit commit: `8f4b6afb6f0f4d4d605ca7354f00320edd732f60`;
- corrected docs preservation tip: `d02186627ddb48113b79ddd97022dfc5062200bf`;
- preserved historical authority and plan commits: `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7`,
  `c926195b19edea00171f1824299dbb9d4cbdde02`, both recoverable through the preservation root.

Historical static-security disposition is unchanged: `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`.
Deferred hardening remains `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION` and is not repaired here.

Maturity ruling: `M1_CONTRACTED` remains the current authorized maturity; `M3_SYNTHETIC_READY` is
`EVIDENCE_SUPPORTED` by the authoritative receipt but is **not self-promoted** — `M3_PROMOTION =
OWNER_RULING_PENDING`.

Current substantive frontier: `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION`.
Gate-3 functional development is `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`. No further Gate-3
audit/repair campaign is authorized; the next movement requires new explicit owner direction. The prior
plan-remediation frontier after the `G3_PLAN_NEEDS_WORK` plan certification (frozen SHA
`7d39003b87b908704b3da5422f01761850c809ac`, plan blob `c2f9d937a2cdbd7375871f02c88b3cb3c8e52608`) is
historical, not current; `G3_PLAN_EXECUTION_SHA` remains deliberately `NOT BOUND`. A plan verdict is not a
Gate promotion and is not treated as one.

Non-claims: production `NOT_CLAIMED`; protected/archive media `NOT_AUTHORIZED` / `NOT_OBSERVED`;
real-media validation `NOT_OBSERVED`; provider/cloud/model `NOT_AUTHORIZED` / `NOT_EXECUTED`; Gate
promotion `NOT_AUTHORIZED`. Known non-blocking functional limitations `F-1`–`F-5` and `F-7` are recorded
in `docs/audits/2026-09-15-gate3-functional-prototype-completion-reconciliation.md` (`F-6` was a
documentation-only defect corrected by the docs-only handoff tip `d021866…`). None blocks end-to-end local
synthetic operation at the accepted SHA from the repository root.

### Common Gate-local invariants

Each Gate-local `COORDINATOR_STATE.md` declares `DEEPSEEK_HARNESS` as preferred active executor and Codex as
admin/fallback/non-co-writer. Each binds `docs/architecture/CANONICAL_CONTRACTS.md` blob
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` and states that the branch may not widen its Gate, alter shared
contracts unilaterally, promote another Gate, or merge directly to canonical `main`.

---

## 5. Historical Portfolio-v1 Resource / Dependency Rules (superseded for current scheduling)

Current resource policy: `docs/portfolio/portfolio-v1/resource-policy-v2.yaml`.

- four logical Gate controllers;
- at most two simultaneous candidate-writer Gate controllers;
- at most one heavy local model/FFmpeg/runtime execution lease without new accepted measurement;
- canonical integration budget = one;
- Git worktree administration serialized;
- one active writer controller per Gate branch;
- shared-contract bindings immutable during the current epoch unless separately reconciled;
- cross-Gate dependencies bind exact milestone/receipt SHAs, never symbolic `latest` state.

Reasoning/research subagents may scale adaptively when genuinely independent and resource-light. Subagent count does not expand heavy local execution authority.

---

## 6. Gate-0 Stage-B Evidence That Remains Valid

Measured positive evidence remains reusable:

- Apple Development signing/App Sandbox identity;
- inherited Python child boundary;
- CPython `3.14.7` arm64 runtime/model/tool identity;
- filesystem allow/deny evidence;
- lifecycle completion/no-orphan evidence;
- remote TCP App Sandbox denial / zero bytes;
- loopback TCP App Sandbox denial / zero bytes;
- DNS/UDP App Sandbox denial / zero bytes;
- proxy-shaped App Sandbox denial / zero bytes;
- provider-shaped zero application bytes, while direct per-probe denial remains `NOT_OBSERVED`.

The provider-probe diagnostic concluded that name-resolution/support-path failure masks a provider-specific transport result and that an explicit architecture/evidence-semantics decision is required before changing the PASS contract.

The diagnostic scope incident—one accidental provider TCP connection with no application payload or credentials—remains part of the durable record and grants no future provider-transport authority.

---

## 7. Preserved Authority / Prohibited Scope

Preserved refs include:

- historical Linux bwrap pivot commit `e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- historical macOS native pivot commit `755f5b2776921d02332fce55b2c1562dce982969`;

Both commits are recoverable through `archive/history/branch-preservation-v1`; the existing
immutable pivot tags remain unchanged.
- historical Stage-A/Stage-B attempts and diagnostics already recorded in prior reconciliation documents.

Still prohibited without separate explicit authority:

- protected/archive media;
- held-out/scored Gate-0 execution;
- Issue #17 activation;
- Gate promotion;
- MPS/CUDA;
- provider/cloud inference or provider transport beyond separately authorized harmless diagnostics;
- model download/change;
- Linux preservation mutation;
- Network Extension/system filtering;
- broad entitlement widening merely to force PASS;
- Gate-3 real-media / protected-media validation;
- further Gate-3 audit, repair, or functional-scope expansion without new explicit owner direction;
- Gate-2 hardening `C-1`…`C-10`;
- destructive cleanup;
- force push, hard reset, `git clean`, reflog destruction;
- direct Gate-controller writes to canonical `main`.

The executor transition itself authorizes none of those actions.

---

## 8. Exact Immediate Next Action — Per-Gate Frontiers

Each Gate's frontier is independent. Do not run a single serial portfolio workflow.

- **Gate 0:** owner review/approval decision on the revised C² implementation plan before Implementation
  Phase A. Separately, a later explicit authorization would be required for Task 9's live signed probe. Do
  not start Phase A.
- **Gate 1:** remain `PARKED_UPSTREAM_DEPENDENCY`. The next enabling event is an exact validity-bearing
  Gate-0 terminal milestone/receipt SHA; then new authorization for real benchmark execution. Do not run a
  real benchmark and do not select a winner.
- **Gate 2:** remain `PARKED_UPSTREAM_DEPENDENCY` at `M3_SYNTHETIC_READY`. Enabling events are `DEP-1`,
  `DEP-5`, `DEP-6` and `DEP-9` above; then new authorization for an exact real workload. Do not measure
  real reliability/scale, adopt infrastructure, or implement `C-1`…`C-10`.
- **Gate 3:** hold at `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION` /
  `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`. The local synthetic functional prototype is independently
  accepted at `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` (evidence head `dadbcfc4…`). Do not start a
  further Gate-3 audit/repair campaign, do not expand Gate-3 functional scope, do not promote `M3`, and do
  not touch protected/real media. The next movement requires new explicit owner direction.

This reconciliation started no Gate implementation; the Gate-3 local synthetic functional prototype it
records was produced earlier under a separate, separately authorized epoch.

---

## 9. Fresh-Session Rule

Repository evidence wins over chat memory and uploaded project copies. Fresh agents must read canonical project authority, the DeepSeek executor amendment/profile/policy, and their exact Gate-local `COORDINATOR_STATE.md`, then re-verify mutable SHAs before acting. The refs in §4 are a dated reconciliation snapshot; re-fetch before treating any of them as current.
