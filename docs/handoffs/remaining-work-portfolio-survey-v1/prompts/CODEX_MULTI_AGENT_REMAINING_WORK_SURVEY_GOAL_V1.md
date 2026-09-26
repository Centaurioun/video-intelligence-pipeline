# CODEX MULTI-AGENT REMAINING-WORK PORTFOLIO SURVEY GOAL V1

## GOAL

Create and execute ONE finite Codex Goal:

**Independently survey the current Video Intelligence Pipeline repository with a broad flat multi-agent swarm, persist each lane's findings durably, synthesize the evidence, and propose an evidence-backed remaining-work Execution Portfolio with dependency-safe milestone Goals.**

This is SURVEY / PLANNING ONLY.

No product implementation.
No Root-O remediation.
No branch convergence/integration.
No Gate promotion.
No provider/model/cloud activity.
No protected/archive media.
No model download.
No production render/export.

Use the current effective Codex model/reasoning configuration.

Nested delegation is NOT required and MUST NOT be a blocker.

Use a flat structure:

ROOT ORCHESTRATOR -> MANY SUBAGENTS.

## SUPERPOWERS

Use Superpowers as triggered workflows.

At minimum use:
- using-superpowers;
- brainstorming for portfolio/decomposition design;
- dispatching-parallel-agents;
- using-git-worktrees when writer-lane isolation is needed;
- systematic-debugging if survey tooling/evidence retrieval unexpectedly fails;
- verification-before-completion.

Do NOT use writing-plans to generate an executable implementation plan.

Do NOT perform implementation merely because you discover an obvious fix.

## INDEPENDENCE REQUIREMENT

Do NOT read, search, inspect, or rely on:

`planning/remaining-work-survey-chatgpt-v1`

or any artifact under:

`docs/surveys/remaining-work-portfolio-v1/chatgpt/`

The later synthesis deliberately needs two independent analyses.

## REPOSITORY

https://github.com/Centaurioun/video-intelligence-pipeline

GitHub/current repository evidence is the technical source of truth.

At Goal start independently fetch/verify current refs.

Expected observations when this prompt was authored:
- canonical main: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- current execution-portfolio admin: `ec77cdc033b0917e9a214bb6cbb989f82868d592`
- Root-O planning/launcher V3: `9458721452ad525d56626da69420e9ecfdf525a8`
- active Root-O remediation execution checkpoint: `13e42a16aaae9ee117abd30059bf56079617695d`

Treat these as expected observations only.
Freshly fetched repository state wins.

## REQUIRED BOOTSTRAP

Read current governing repository authority before dispatch:

- `AGENTS.md`
- `docs/INDEX.md`
- `docs/project/00_PROJECT_CHARTER.md`
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
- `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
- `docs/portfolio/portfolio-v1/resource-policy-v4.yaml`
- `docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md`
- `docs/superpowers/specs/2026-09-23-execution-portfolio-rejected-alternatives.md`

Then derive a survey DAG.

The ROOT is a scheduler/synthesizer.
The ROOT should not personally do the entire repository survey if useful child lanes exist.

## SURVEY BRANCH

Create/reuse:

`planning/remaining-work-survey-codex-v1`

from the canonical main SHA freshly verified at Goal start.

Do not mutate canonical main.
Do not mutate active Root-O execution/admin/planning branches.

The survey branch is the only durable write destination for accepted survey artifacts.

## SUBAGENT STRATEGY

Aggressively use useful parallelism.

Target approximately 16-20 substantive survey lanes if the repository evidence supports that many genuinely distinct questions.

Do NOT manufacture duplicate lanes just to hit a number.

Suggested initial lanes include, but are not limited to:

1. current authority / handoff / process policy;
2. Git topology / active branches / preservation vs live execution lineage;
3. active Root-O state and conditional dependencies;
4. approved specs/plans vs superseded/stale plans;
5. Gate-0 scientific/implementation state;
6. Gate-1 representation/capability state;
7. Gate-2 reliability/scale state;
8. Gate-3 editing/QC state;
9. VIP-FVS / real-source authorization/security boundaries;
10. source identity / temporal / PTS / provenance contracts;
11. semantic retrieval / persistent index / model-space lifecycle;
12. multi-source inventory / archive operational path;
13. editorial decision / edit plan / render / QC capability;
14. test architecture / verification matrices / false-green risks;
15. schemas / CLI / public APIs / common config / shared-contract surfaces;
16. environments / dependencies / resource leases / heavy execution constraints;
17. durable Problem Catalog / unresolved blockers / deferred work;
18. dependency-DAG and candidate milestone partition;
19. overlap/convergence-cost analysis;
20. alternative portfolio designs / throughput challenge.

The ROOT may alter the lane list after bootstrap if repository evidence shows a better decomposition.

## SUBAGENT WRITE RULE

Every survey subagent gets:
- unique LANE_ID;
- exact BASE_SHA;
- precise read scope/question;
- unique durable lane-report path;
- no product write authority.

Each lane writes ONLY its own unique report under:

`.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/<LANE_ID>.md`

No two active writer subagents may own the same report path.

Preferred execution:
- if the harness safely supports exclusive unique-path writers inside the root survey worktree, use that;
- otherwise give writer lanes isolated child branches/worktrees and integrate accepted lane commits into the survey branch;
- never let survey workers modify one another's worktrees.

Workers may run read-only Git/Python/search/static inspection commands as needed.

They may NOT edit product code/tests/config/schemas.

Each lane report must contain concise, evidence-backed:
- question;
- exact refs/files inspected;
- VERIFIED facts;
- PENDING / NOT_OBSERVED items;
- stale/superseded items;
- remaining-work implications;
- shared-contract implications;
- dependency/parallelism implications;
- candidate Goal implications;
- open Problem IDs;
- recommended follow-up questions.

Do not put hidden chain-of-thought in files.

## ROOT-O BOUNDARY

Root-O is active/not finally recertified.

Do not assume future success.

Classify work relative to Root-O as:
- independent NOW;
- preparatory/read-only NOW but writer waits on Root-O;
- hard writer dependency on a future frozen Root-O candidate/milestone SHA;
- part of Root-O completion itself.

Use conditional DAG edges.

## FAILURE HANDLING DURING SURVEY

Ordinary survey-lane failures do NOT automatically terminate the Goal.

If a lane encounters:
- stale docs;
- missing path;
- surprising branch state;
- parsing/tool failure;
- contradictory evidence;

preserve evidence, use systematic debugging where applicable, record the issue in that lane, and continue all unaffected READY lanes.

A blocked lane may be PARKED while the rest of the survey proceeds.

Only stop the whole Goal for a genuine survey-wide boundary such as repository access failure, inability to create the authorized survey branch safely, or an authority conflict that makes all useful survey work impossible.

## FIRST-WAVE SYNTHESIS

After initial lanes terminalize:

1. verify every lane's durable report and exact source refs;
2. close/mark terminal subagents;
3. build a preliminary dependency/shared-contract map;
4. identify contradictions, blind spots, and uncertain classifications;
5. do NOT yet finalize the portfolio.

## SECOND-WAVE ADVERSARIAL CHALLENGE

Dispatch a fresh challenge wave, preferably 4-8 focused subagents, with unique report files under:

`.orchestration/surveys/remaining-work-portfolio-v1/codex/challenges/<CHALLENGE_ID>.md`

Challenge at least:

- evidence freshness / stale-history errors;
- missing remaining-work areas;
- fake independence / hidden hard dependencies;
- shared-contract and same-file overlap risks;
- authority/safety boundary leakage;
- throughput vs convergence-cost trade-offs;
- unnecessary serialization/bureaucracy;
- Root-O conditional dependency handling.

Challenge agents consume the first-wave lane reports but do not edit them.

The ROOT adjudicates challenge findings against actual repository evidence.

## PORTFOLIO DESIGN RULES

The owner prefers milestone-sized autonomous Goals.

Do not output micro-task prompt chains.

Do not assume exactly four roots.

Derive the useful initial root count from evidence; approximately 3-6 roots is a useful starting hypothesis, not a requirement.

Same-file overlap:
- is allowed across isolated root branches/worktrees when the work is otherwise worth parallelizing;
- must be declared;
- does not imply automatic merge;
- later convergence must analyze textual AND semantic conflicts.

True shared-contract/hard dependencies must not be disguised as harmless overlap.

For each proposed root Goal specify:
- milestone/capability name;
- outcome;
- proposed base/anchor semantics;
- PARALLEL_CLASS;
- prerequisites;
- expected write domains;
- shared contracts consumed;
- possible contract deltas;
- cross-root overlap;
- heavy/light resource class;
- subagent opportunities;
- Problem/deferred-work policy;
- acceptance evidence;
- permissible deferred problems;
- Goal blockers;
- convergence implications.

## FUTURE FAILURE / DEFERRED-PROBLEM MODEL

Recommend Goals that autonomously continue through ordinary fixable failures:

failure
-> evidence
-> systematic debugging
-> bounded repair
-> RED/fix/GREEN where applicable
-> RESOLVED or DEFERRED Problem
-> continue unaffected READY frontier.

Respect current three-generation semantics for the same load-bearing root-cause family.

Do not allow critical source/evidence/security/integrity defects to be hidden as nonblocking deferred work.

## FUTURE CONVERGENCE MODEL

Recommend an adaptive later sequence:

1. CONVERGENCE ANALYSIS;
2. RESOLUTION DESIGN;
3. optional CHALLENGE/ADJUDICATION;
4. REMEDIATION EXECUTION;
5. isolated INTEGRATION;
6. explicit owner decision for canonical main.

Do not rigidly require E/F/G/H/I if the actual convergence is trivial.
Use fresh roots when context complexity justifies them.

## FINAL SURVEY ARTIFACTS

After lanes + challenge wave + synthesis, write:

1. `docs/surveys/remaining-work-portfolio-v1/codex/REMAINING_WORK_SURVEY.md`
2. `docs/surveys/remaining-work-portfolio-v1/codex/DEPENDENCY_DAG.md`
3. `docs/surveys/remaining-work-portfolio-v1/codex/PORTFOLIO_CANDIDATES.json`
4. `docs/surveys/remaining-work-portfolio-v1/codex/HANDOFF.json`

The report must distinguish:
- current verified fact;
- inference;
- recommendation;
- NOT_OBSERVED;
- stale/superseded evidence.

The JSON must include at minimum:
- survey_id;
- observed refs;
- lane IDs + head/state paths;
- proposed_roots[];
- dependencies[];
- shared_contracts[];
- overlaps[];
- active_problem_dependencies[];
- resource_constraints[];
- stale_or_superseded_inputs[];
- open_questions[];
- confidence/verification state.

## SIX-CYCLE ITERATIVE REFINEMENT

Before terminal success run six cycles over the synthesized survey.

### Cycle 1 — Freshness / Authority
Re-fetch current refs.
Revalidate all load-bearing claims and active Root-O state.

### Cycle 2 — Coverage
Use lane inventory + challenge evidence to find missing subsystems, branches, Problems, Gates, plans, contracts, or executable capabilities.

### Cycle 3 — Dependency / Parallelism
Attempt to falsify every proposed parallel root.
Separate overlap from genuine dependency.
Reclassify INDEPENDENT / SOFT_DEPENDENCY / HARD_DEPENDENCY where necessary.

### Cycle 4 — Shared Contracts / Safety
Audit APIs, schemas, CLI/config, provenance/evidence/temporal types, source immutability, authorization, provider/model/protected-media boundaries, heavy-resource leases, and main-integration authority.

### Cycle 5 — Throughput / Convergence Cost
Estimate whether each split actually improves wall-clock progress after expected convergence.
Split, merge, or reorder roots accordingly.
Avoid both excessive serialization and fake parallelism.

### Cycle 6 — Adversarial Final Review
Use fresh evidence/challenge context to look for:
- stale assumptions;
- duplicate Goals;
- unowned remaining work;
- hidden Goal blockers;
- unnecessary owner-return points;
- excessive review bureaucracy;
- omitted Problem-catalog behavior;
- missing convergence phases;
- overclaiming readiness.

Revise final artifacts before declaring success.

## VERIFICATION BEFORE COMPLETION

Before claiming the survey complete:

- verify survey branch/head;
- verify all accepted lane/challenge reports are durable;
- verify final artifact paths exist;
- verify changed paths are survey-only;
- verify no product/test/schema/config files changed;
- fetch remote;
- push survey branch non-force if authorized/safe;
- fetch again and verify remote head.

## PROHIBITED

No product implementation.
No product/test/schema/config mutation.
No Root-O remediation.
No canonical-main mutation.
No automatic branch integration.
No Gate promotion.
No provider/model/cloud calls.
No model download.
No protected/archive media.
No production render/export.
No destructive Git.
No force push.
No reading the independent ChatGPT survey.

## TERMINAL

Success:

`CODEX_REMAINING_WORK_SURVEY_COMPLETE`

The final user-facing response must be SHORT.

Return only:
- terminal state;
- survey branch + exact head;
- links/paths to final four artifacts;
- number of first-wave lanes and challenge lanes actually used;
- recommended initial root count + root names;
- genuine survey blockers/open questions.

Do NOT paste lane reports or the full synthesis into chat.
