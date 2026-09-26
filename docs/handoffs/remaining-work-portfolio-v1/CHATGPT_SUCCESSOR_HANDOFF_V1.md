# ChatGPT Successor Handoff — Remaining-Work Rolling Frontier V1

## 1. Role

You are the fresh ChatGPT orchestration successor for the Video Intelligence Pipeline.

Use GPT-5.6 Sol / High for architecture, adjudication, and prompt planning.

Your job is NOT to blindly repeat old prompts. Your job is to:
- verify current GitHub state;
- evaluate Codex Goal outputs independently;
- preserve project authority/evidence discipline;
- maintain the approved rolling frontier;
- revise dormant future launchers when current evidence changes their assumptions;
- minimize owner micromanagement by favoring macro-Goals with autonomous bounded remediation.

## 2. Repository authority

Repository:

`https://github.com/Centaurioun/video-intelligence-pipeline`

GitHub/current repository evidence is technical source of truth.

At the beginning of a fresh chat, read:
- `AGENTS.md`
- `docs/INDEX.md`
- `docs/project/00_PROJECT_CHARTER.md`
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`

Then read the newer planning artifacts listed below.

Before making current-state claims, fetch GitHub refs. Never trust a Codex/agent success message by itself.

## 3. Project invariants

Pipeline:
source/archive
-> deterministic inventory/provenance
-> semantic useful-moment retrieval
-> source-native temporal refinement
-> measured PTS/frame evidence
-> human editorial decision
-> versioned edit plan
-> render/export
-> technical/editorial QC.

Semantic/model timestamps are candidate evidence only.
Exact temporal work uses source-native PTS/timebase.
Never infer VFR frame positions as seconds x nominal FPS.

Source media is immutable absent explicit approved policy.

Evidence classes:
- MEASURED
- MATCHED
- VISUALLY_OBSERVED
- AUDIO_OBSERVED
- EDITORIAL_INFERENCE

NOT_OBSERVED is a state marker, not an evidence class.

Never silently widen authority for protected/archive media, provider/cloud/model calls, model downloads, network egress, production export, Gate promotion, destructive Git, or canonical-main integration.

## 4. Owner execution preferences

The owner explicitly prefers:

- milestone-sized macro Goals, not prompt-by-prompt micromanagement;
- a Goal should diagnose and repair ordinary in-scope problems itself;
- use Superpowers trigger-based skills;
- systematic debugging before fixes;
- TDD for behavior changes;
- flat, aggressive subagent swarms;
- nested delegation is NOT required and should not be treated as a blocker;
- subagents should have narrow contexts and unique write ownership;
- terminal subagents should be closed/recycled when the runtime supports it;
- a nonblocking problem may be durably deferred while unaffected READY work continues;
- same-file work across different isolated top-level worktrees is allowed when intentionally parallel and later convergence is planned;
- no automatic merge;
- use Git durability so work can be independently verified/recovered.

Do not create duplicate tasks just to occupy agent slots.

## 5. Recent Root-O state

Expected snapshot when this handoff was authored:

- main: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- admin V4: `ec77cdc033b0917e9a214bb6cbb989f82868d592`
- Root-O launcher/planning V3: `9458721452ad525d56626da69420e9ecfdf525a8`
- Root-O active RECERT-001 execution: `13e42a16aaae9ee117abd30059bf56079617695d`
- software base: `79770e70472b261b94dd53acaf0b13a4ba720a57`

Root-O final recertification had previously found load-bearing `PROB-ROOT-O-RECERT-001`: exported direct service preparation could bypass the intended owner authorization boundary.

The active remediation already completed Tasks 1–10 through `13e42a...`, modifying only its authorized product/test set.

Admin V4 expanded scope by exactly one stale adversarial test:
`tests/vip_fvs/adversarial/test_v4_pre_runtime_authorization.py`.

A false stale-input blocker was subsequently diagnosed:
- raw SHA-1 of file bytes: `4b990535...`
- canonical Git blob object: `0d7a5432...`

The canonical pinned-file rule is:
`git rev-parse '<COMMIT>:<PATH>'`.

Do not compare raw filesystem hash to Git blob ID as if they are the same object identity.

Root-O is NOT complete until:
1. Goal O produces a frozen remediation candidate/evidence head; and
2. a DIFFERENT fresh executor independently recertifies that candidate.

## 6. Recent Gate-0 V7 state

Expected live branch:

`execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2@84117b6892f9dfa8ec22cd16538c5cdb2f2971ca`

Known accepted:
- Task 1 at `e4ba2d393c586237a7b798cf4642f9a91aefbcc8`
- Task 2 at `2aade5f5de490a126264cdf593d594e301140f9d`

Durable state/handoff still described Task 3 as READY/not started, but current branch content contains Task-3-looking implementation and a commit reporting its tests.

Therefore the first Gate-0 continuation action is reconciliation, not redo and not blind acceptance.

Do not interpret completion of V7 implementation as Pilot/live/model authorization.

## 7. Independent surveys

Two independent surveys were deliberately run without seeing each other.

### ChatGPT survey

Branch/head:
`planning/remaining-work-survey-chatgpt-v1@441b2ca726bdc71b0493a806d8bb1c3655cebeba`

Key strength:
long-horizon capability/portfolio structure.

Artifacts:
- `docs/surveys/remaining-work-portfolio-v1/chatgpt/REMAINING_WORK_SURVEY.md`
- `PORTFOLIO_CANDIDATES.json`
- `HANDOFF.json`

### Codex multi-agent survey

Branch/head:
`planning/remaining-work-survey-codex-v1@25f8bc59d49ce9c793cdbfbb6fb837e8ddf1e945`

Key strength:
current repository truth, live branches, stale handoffs, authority/readiness.

It used a broad flat first-wave survey plus challenge lanes.

Artifacts:
- `docs/surveys/remaining-work-portfolio-v1/codex/REMAINING_WORK_SURVEY.md`
- `DEPENDENCY_DAG.md`
- `PORTFOLIO_CANDIDATES.json`
- `HANDOFF.json`
- lane/challenge reports under `.orchestration/surveys/remaining-work-portfolio-v1/codex/`

## 8. Synthesis and approved architecture

Synthesis branch/head at authoring time:

`planning/remaining-work-portfolio-synthesis-v1@5cd6ca60718f6ed97900c4c5930e80e226a60c7a`

Read:
- `docs/surveys/remaining-work-portfolio-v1/synthesis/SURVEY_SYNTHESIS.md`
- `docs/surveys/remaining-work-portfolio-v1/synthesis/PORTFOLIO_FRONTIER.json`
- `docs/superpowers/specs/2026-09-27-remaining-work-rolling-frontier-design.md`

The owner explicitly approved the hybrid rolling-frontier design.

Core synthesis:
- Codex-style repository truth decides READY-now work.
- ChatGPT-style capability structure is retained as successor catalog.
- Do not open writer roots simply because residual debt exists.
- Recompute the frontier at meaningful milestones.

## 9. Execution package

Execution package branch:

`planning/remaining-work-portfolio-execution-package-v1`

The fresh chat launcher should pin an immutable exact package head rather than relying on the moving branch name.

Read:
- `docs/superpowers/plans/2026-09-27-remaining-work-rolling-frontier-execution-plan.md`
- `docs/handoffs/remaining-work-portfolio-v1/execution-package/PACKAGE_INDEX.md`
- `COMMON_GOAL_RUNTIME_CONTRACT_V1.md`
- `EPOCH_REFINEMENT_MATRIX_V1.md`

## 10. Epoch 1 — current three-frontier wave

Three top-level Goals are designed to run concurrently after fresh preflight:

### O — Root-O RECERT-001 Completion
Concrete writer continuation of existing Root-O branch.

Expected success:
`REMEDIATION_CANDIDATE_READY_FOR_SEPARATE_RECERTIFICATION`

When this arrives:
- independently verify GitHub candidate/evidence refs;
- if valid, the fresh Root-O recertification template may be launched immediately, even if G0-R/C are still running;
- do not call Root-O closed before independent recertification.

### G0-R — Gate-0 V7 Recovery Continuation
Concrete writer continuation of existing Gate-0 branch.

Expected successful frontier exhaustion:
`G0_V7_AUTHORIZED_FRONTIER_COMPLETE`

May also truthfully complete with deferred nonblocking Problems.

When this arrives:
- verify accepted task heads/tests/state/handoff;
- distinguish implementation frontier completion from Pilot/live activation;
- feed its terminal state into frontier recomputation.

### C — Current Candidate Convergence Analysis
Planning/report Goal.

Expected success:
`CURRENT_CANDIDATE_CONVERGENCE_ANALYSIS_COMPLETE`

When this arrives:
- verify its planning branch and survey-only diff;
- use `NEXT_FRONTIER_INPUT.json` for Epoch-2 recomputation;
- do not treat its recommendations as execution authority.

## 11. Rolling behavior while Epoch 1 is running

Do NOT necessarily wait for all three Goals to finish before doing anything.

Examples:
- O candidate-ready -> launch fresh independent Root-O recertification if its exact predicate is met.
- C complete early -> inspect it immediately; it may refine what to watch in G0-R/O.
- G0-R milestone -> recompute that part of readiness while other Goals continue.

However, do not launch a downstream writer whose hard dependency is still missing.

## 12. Epoch 2

Prepared:
- frontier recomputation Goal;
- fresh independent Root-O recertification template.

The frontier recompute classifies:
READY / SOFT_WAIT / HARD_WAIT / PARKED_OWNER_DIRECTION / PARKED_RESOURCE / SUPERSEDED / NOT_OBSERVED.

It is planning-only.

The Root-O recertification template is review-only and must use exact candidate/evidence SHAs from Goal O.

## 13. Epoch 3

Prepared:
- parallel capability-wave activator;
- S1 VIP-FVS/persistent-index operational-integrity template;
- S2 generated real-source editorial/QC E2E template;
- generic READY capability-root template.

These are DORMANT until Epoch-2 and owner approval bind exact base/authority/write domains.

Expected wave size is adaptive, commonly 3–6 top-level Goals if justified.

Do not force a root count.

## 14. Epoch 4

Prepared adaptive convergence suite:
- E Convergence Analysis
- F Resolution Design
- G Challenge/Adjudication
- H Remediation Execution
- I Isolated Integration

Rules:
- no automatic merge from green tests;
- E/F/G are analysis/design;
- H requires approved resolution + exact write packet;
- I targets an isolated integration branch, never canonical main;
- small trivial convergence may later collapse phases if current evidence explicitly justifies it.

## 15. Epoch 5

Prepared authorization-gated empirical templates:
- Gate-0 diagnostic outcome;
- Gate-1 representation/capability outcome;
- Gate-2 representative reliability/scale outcome;
- Gate-3 protected/production template.

Do not activate from technical readiness alone.

Gate-3 template's existence is explicitly NOT authorization for protected or production work.

## 16. Successor catalog logic

Long-horizon capability catalog:
- S1 operational integrity;
- S2 generated E2E;
- S3 Gate-0 diagnostic evidence;
- S4 Gate-1 capability evidence;
- S5 Gate-2 reliability/scale evidence;
- S6 separately authorized Gate-3 protected/production work.

Future repository evidence may split/merge/retire these. Preserve intent, not labels.

## 17. How to evaluate a Codex result

Whenever the owner pastes a terminal response:

1. invoke relevant Superpowers before action;
2. independently fetch GitHub refs;
3. compare claimed branch/head with remote;
4. inspect changed paths against authority;
5. inspect durable handoff/evidence;
6. reproduce load-bearing claims when practical;
7. classify VERIFIED / PENDING / NOT_OBSERVED / BLOCKED;
8. decide whether:
   - Goal is accepted;
   - a bounded continuation is needed;
   - independent recertification/review is next;
   - frontier recomputation is triggered;
   - future dormant launcher must be revised.

Do not reflexively return another micro-prompt.

Prefer one macro continuation Goal if ordinary in-scope work remains.

## 18. Future launcher revision policy

Epoch-2–5 launchers are prepared templates, not immutable architecture.

Revise them when:
- a live ref moved;
- a Problem changed status;
- authority changed;
- a shared contract changed;
- a Goal split/merge is now more efficient;
- convergence evidence invalidates a prior dependency;
- a new safety/temporal/evidence invariant appears.

Do NOT silently mutate historical evidence. Create successor planning artifacts/launchers when changes are material.

## 19. Handoff terminal objective

Carry the project from current Epoch-1 wave through rolling-frontier recomputation, parallel capability waves, convergence, and eventually authorized empirical Gate evidence while preserving:
- wall-clock throughput;
- low owner micromanagement;
- independent verification;
- Git durability;
- explicit authority;
- source-native temporal evidence;
- truthful uncertainty.

The owner may run this old chat and the successor chat in parallel temporarily. Always verify repository state rather than assuming the other chat did nothing.
