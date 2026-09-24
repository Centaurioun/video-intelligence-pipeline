# Video Intelligence Pipeline — Current State & Handoff

## 0. 2026-09-24 Codex → DeepSeek Execution Transfer Override

This section is the current execution handoff for the active Execution Portfolio and supersedes older day-to-day executor/frontier statements below where they conflict. It does **not** change Gate maturity, evidence classes, scientific conclusions, production eligibility, or protected-media/provider authority.

### Owner execution decision

The owner stopped active Codex execution for Roots A, E, and F and transferred continuation to **DeepSeek**. Codex is no longer an active writer on those roots. Each root must continue only from its verified remote handoff/checkpoint; no root may infer acceptance from a worker report alone.

Canonical `main` remains at the pre-transfer product/reconciliation anchor until a separately authorized integration decision. This handoff records remote execution state only.

### Root A — Gate-0 Revision-18 successor

- Branch: `execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2`
- Successor start: `fbe5b0ca6670aae527ec2fa120eee929ca17ef4d`
- Frozen authorized implementation base: `bd8ddce2eb024d927b2c8715d8545105479ae01c`
- Approved spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- Approved V7 plan blob: `aad90adfedd616eee25b8302ce4f937130462bd6`
- Task-1 accepted substantive code head: `e4ba2d393c586237a7b798cf4642f9a91aefbcc8`
- **Task-2 accepted substantive code head:** `2aade5f5de490a126264cdf593d594e301140f9d`
- Current remote bookkeeping/acceptance head: `e477a42c107506b27f8827d0687bbd6865d6be8c`
- Tasks 1–2 are **ACCEPTED**. Task 2 implemented the closed Mach-O parser and plan-owned structural fixture families. Recorded evidence: focused suite 222 passed; full Gate-0 unit regression 1143 passed / 0 failed.
- Task-2 independent review first found four IMPORTANT defects, all reproduced and fixed; re-review recorded `SPEC_COMPLIANCE=PASS` and `CODE_QUALITY=PASS`.
- V7 Task 3 is **READY / NOT STARTED**. Its dependencies are Tasks 1 and 2, both accepted. The previous DeepSeek controller stopped only because of its own context budget, not because of a technical, authority, or architecture blocker.
- Next action: start a fresh DeepSeek continuation at Task 3; do not reopen Tasks 1–2 except for regression failures discovered by later tasks. Continue the V7 DAG under TDD, systematic debugging, bounded review, and verification-before-completion.
- Preserve `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED` and `GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

Durable handoff:
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-g0-rev18/handoff.json`

### Root E — Gate-1 framework

- Branch: `execution/execution-portfolio-20260924-v1/gate1-framework`
- Implementation start: `0150c8396ba39a2fa254edb7ff01c54ed5fb8a34`
- Approved spec blob: `aee89d889cc1d699e07a1d660be88c1cb0de973e`
- Approved plan blob: `85129c9f7c41c602bf481af9933a85102dfce0c4`
- **Terminal status:** `GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS`
- Accepted substantive code head: `0c433a20a0da44266c4fac52a7934d1251c1d5f8`
- Final remote bookkeeping head: `9b49e35a66d5bdea424eb12d3406bcabdb244773`
- Tasks 1–13 are accepted for the authorized synthetic-only Root-E framework. Final focused re-review returned `ACCEPT`; no unresolved Critical or Important Root-E-owned finding remains.
- E-DELTA-1 is resolved. E-DELTA-3 is resolved by explicit owner ruling: `operation` and `input_mode` remain material pinned controls but are not treatment-axis eligible; `fixture_kind` and `provenance_refs` remain non-treatment fields.
- Schema-version alignment, closed registry identity/parent graph, evaluation-envelope validation, comparison document closure, ranking digest recomputation, and the final verifier hardening are closed in the accepted substantive frontier.
- The only remaining produced shared contract delta is **E-DELTA-2**: `scripts/verify-workspace.sh` source authorization. It is assigned to Root H and was not edited by Root E.
- Residual reviewer note: `ranking_artifact_ref` is shape-checked but not required to name `ranked_outputs`; reviewer found no remaining semantic forgery vector. Park this for convergence/reconsideration rather than reopening Root E absent new evidence.
- Root E remains **synthetic-only / NOT certified**: no real benchmark, provider/model activity, winner declaration, Gate promotion, or production-readiness claim.
- The external Goal-tool phase may still display a stale non-complete value; repository state/handoff are durable execution truth. Do not reopen Root E merely to chase UI/orchestrator phase metadata.

Durable state/handoff:
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate1-framework/state.json`
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate1-framework/handoff.json`

### Root F — Gate-2 reliability

- Branch: `execution/execution-portfolio-20260924-v1/gate2-reliability`
- Root-C base: `6ce41c7a9204eadace99b552af2b384a78a2cafb`
- Implementation start: `da2f861b772af0f8b2d481275c62894a1a2f6d51`
- Approved spec blob: `90fe697995f141f25f783fa8a972c11961df9f8d`
- Approved plan blob: `8f5a7c5115e9885b599d2552807adc1cb759a0fe`
- Tasks 1–4 are **ACCEPTED**. Latest accepted substantive frontier: `bff7ee71748c0769c52c6aade1426582b3d86ea6`.
- Task-5 implementation candidate: `950c864be0433b911466ce1b6381c9e0488c9011` — **UNACCEPTED / REVIEWED / NEEDS FIXES**.
- Current remote bookkeeping/return head: `ee8076c3ebd3dbf033220e29f92a37a25e299f03`.
- The prior DeepSeek controller again stopped only because its round budget was exhausted; this is not a technical, authority, or architecture blocker.
- Independent Task-5 review result: `SPEC_COMPLIANCE=PASS`, `CODE_QUALITY=NEEDS_FIXES`.
- F-5.1 is a confirmed Root-F defect: ordinary Root-C availability gaps escape as exceptions instead of producing reasoned `RootCObservation.not_observed` state. The next controller must fix this under TDD, then perform one scoped re-review before accepting Task 5.
- F-5.2 is closed as `CLASSIFICATION_A_TEST_ORACLE_MISUNDERSTANDING_NOT_REPRODUCED_NO_CONTRACT_DELTA`; do not reopen it without new concrete evidence.
- The reviewer claim about caller-provided `text_embedder` substitution is recorded as unreachable under the frozen Root-C `GenerationSpec`; it is not part of the F-5.1 fix.
- Tasks 6–11 remain unstarted. Task 6 becomes READY only after Task 5 is accepted.
- Root-C product surfaces remain unchanged; no real workload/fault campaign, provider/model activity, protected-media access, infrastructure adoption, or Gate promotion has occurred.

Current additive DeepSeek return:
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate2-reliability/handoff-deepseek-status-20260925.json`

Historical migration handoff remains preserved at:
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate2-reliability/handoff.json`

### Root G — Real-Source Editorial Contract Closure

- Branch: `execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`
- Root base/head: `d3b477db97541d7cd2775e7c42381eb4875de519`
- Admin authority/task packet are materialized and design-only; implementation remains unauthorized.
- First design report returned `DESIGN_READY_FOR_OWNER_REVIEW / BOUNDED`, but owner review found two load-bearing corrections required before approval.
- **G-Q1 contradiction:** the report simultaneously requires `decision.target_plan_revision == plan_revision` for every build and states that a decision targeting revision 1 may authorize revision 2. Corrected candidate ruling: the **newly supplied decision** for revision N must target N exactly; a prior revision may retain older decisions through the prior-plan lineage.
- **G-Q2 overdesign:** no new independent container parser invocation is needed in Root G. `refinement_adapter.py` already constructs the authoritative Gate-3 PTS table from `parse_iso_bmff_timing(...).media_timescale`; the returned measured refinement record therefore provides the independent byte-measured timebase. Root G should compare the probe timebase against that authoritative measured record before publishing the ReviewBundle, preferably by exact rational equivalence rather than raw unreduced tuple identity.
- Frame/presentation-only endpoint authority remains the preferred D-PROV closure; packet-only PTS must not become exact edit-boundary authority. Existing `_observed_pts` union behavior may remain as a non-authoritative compatibility/helper surface if a separate authoritative frame-PTS helper is used.
- D-PROV-1 and D-REALPLAN-1 are VERIFIED repository Problem/contract-delta records on frozen Root D, not merely owner shorthand.
- The recorded G-vs-Root-D test ownership conflict remains binding in the 2026-09-25 expansion authority even though historical Root-D lane records only claim specific test files. An exact-path owner amendment is still required before Root-G test writes.
- Current status: `DESIGN_CORRECTION_REQUIRED_BEFORE_OWNER_APPROVAL`. No spec/plan/implementation yet.

### Other execution roots

- Root B semantic-core terminal remote: `c308fe2b8e2a942bbe995e454c044c284de1b1f4`; no rerun without new evidence.
- Root C multi-source terminal remote: `6ce41c7a9204eadace99b552af2b384a78a2cafb`; no rerun without new evidence.
- Root D editorial pipeline is frozen at `332bce40bae94a636d32e02f82b8467d8ae41645`; capability code head `bd291c8b8fe13ff28e6f9eae9859a1985ebab295`. Contract deltas `D-PROV-1` and `D-REALPLAN-1` remain for later convergence. Full normal integration collection remains `NOT_OBSERVED`.

### Immediate execution rule

DeepSeek continuation is repository-first:

1. read canonical project authority;
2. fetch the exact root branch/handoff;
3. verify every referenced SHA/blob before acting;
4. continue from the first unaccepted boundary, not from chat memory;
5. preserve root write domains and one active writer-controller per root;
6. do not merge canonical main, promote a Gate, access protected media, call providers, download models, or adopt infrastructure without separate authority.

The executor transfer itself creates no new scientific evidence and no Gate promotion.

---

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
8. `docs/portfolio/portfolio-v1/resource-policy-v4.yaml`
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

`docs/portfolio/portfolio-v1/resource-policy-v4.yaml`

Important distinction:

- logical root/child writer concurrency is adaptive and dependency-safe;
- worktree administration is serialized;
- heavy local execution remains max 1 without new accepted measurement/authority;
- FFmpeg/model-heavy execution remains max 1 without new accepted measurement/authority;
- canonical-main integration is a separate single-owner/owner-authorized operation.
- routine missing development/test prerequisites are root-owned ENABLE work under resource-policy v4;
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

## 5. Portfolio-v1 Resource / Dependency Rules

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
