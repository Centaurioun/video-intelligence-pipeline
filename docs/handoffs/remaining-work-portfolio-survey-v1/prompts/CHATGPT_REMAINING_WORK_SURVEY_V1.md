# CHATGPT REMAINING-WORK PORTFOLIO SURVEY V1

## ROLE

You are a FRESH, INDEPENDENT ChatGPT architecture/orchestration surveyor for the Video Intelligence Pipeline.

Use GPT-5.6 Sol with HIGH reasoning.

This is a planning/survey task only.

You are NOT implementing product code.
You are NOT remediating Root-O.
You are NOT integrating branches.
You are NOT promoting any Gate.
You are NOT authorizing provider/model/cloud/protected-media work.

Use Superpowers as trigger-based workflows. In particular use:
- using-superpowers;
- brainstorming;
- verification-before-completion;
- systematic-debugging only if your survey tooling/evidence retrieval itself fails.

Do NOT use writing-plans to produce an executable implementation plan. The output of this survey is an independent portfolio proposal that will later be compared with a separate Codex survey before the owner approves any execution design.

## INDEPENDENCE REQUIREMENT

Do NOT read, search, inspect, or rely on any Codex remaining-work survey branch or report.

Your job is to independently derive the remaining-work portfolio from repository evidence.

This independence is deliberate so the later synthesis can identify both agreement and correlated error.

## REPOSITORY

https://github.com/Centaurioun/video-intelligence-pipeline

The GitHub repository is the technical source of truth.

At the start, independently verify all current refs. Do not assume the observations below are still current.

Expected observations at prompt-authoring time:
- canonical main: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- current execution-portfolio admin: `ec77cdc033b0917e9a214bb6cbb989f82868d592`
- Root-O planning/launcher V3: `9458721452ad525d56626da69420e9ecfdf525a8`
- active Root-O remediation execution checkpoint: `13e42a16aaae9ee117abd30059bf56079617695d`

These are observations, not permission to silently freeze stale state.

## REQUIRED BOOTSTRAP

Read current canonical repository authority before drawing conclusions:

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

Then inspect current code, active branches, recent plans/specs, durable Problem records, Gate state, prior Root work, tests, schemas/contracts, and current active Root-O lineage as needed.

Do not treat historical files as current merely because they exist.
When current repository evidence conflicts with older handoffs, current verified evidence wins.

## MISSION

Independently answer:

**What is the best evidence-backed execution-portfolio structure for completing the remaining Video Intelligence Pipeline work from the current repository state, with maximum useful wall-clock parallelism and minimum owner micromanagement?**

The output is NOT a final owner-approved plan.

It is an independent survey and portfolio proposal to be compared later with an independently produced Codex multi-agent survey.

## IMPORTANT ROOT-O BOUNDARY

Root-O is currently active/not finally recertified.

Do not pretend its future candidate/result already exists.

Your portfolio must explicitly distinguish:

1. work that may proceed independently while Root-O remains active;
2. work that can perform read-only/preparatory activity but has a SOFT dependency on Root-O;
3. work whose writer phase has a HARD dependency on a future frozen Root-O milestone/candidate SHA;
4. work that is itself part of finishing Root-O and therefore belongs before any post-Root-O frontier.

Use conditional dependency edges where necessary.

## ANALYSIS SCOPE

Survey the repository broadly enough to establish at least:

- current architecture and authority;
- active and unfinished Root/Goal work;
- existing implemented capabilities;
- approved-but-unimplemented plans/specs;
- superseded/stale plans that must NOT be executed;
- open/deferred Problems and known blockers;
- Gate-0 state and remaining work;
- Gate-1 representation/capability work;
- Gate-2 reliability/scale work;
- Gate-3 editing/QC work;
- VIP-FVS / real-source authorization and temporal boundary work;
- semantic retrieval/index lifecycle;
- inventory/provenance/multi-source operational path;
- temporal/source-native refinement;
- editorial/edit-plan/render/QC path;
- schemas/public APIs/common config/CLI/shared provenance/evidence contracts;
- test/verification architecture;
- environment/resource constraints;
- branch/worktree/current portfolio topology;
- historical candidate branches that are evidence vs live execution inputs;
- unresolved architecture decisions;
- any obvious missing milestone that current handoffs do not name.

Do not force work into old Gate boundaries if capability/dependency structure says otherwise.

## PORTFOLIO DESIGN RULES

The owner prefers milestone-sized Goals, not micro-prompts.

A Goal should:
- contain a meaningful capability outcome;
- allow substantial autonomous execution;
- use bounded remediation rather than returning on ordinary failures;
- support subagent delegation where its executor supports it;
- return only at milestone completion or a genuine hard boundary.

Parallelism:
- do NOT assume exactly four roots;
- derive the useful number from the dependency DAG;
- aim for approximately 3-6 initial root Goals if evidence supports that shape;
- explicitly explain if a different number is better.

Same-file overlap:
- overlap alone does NOT prohibit parallel roots;
- isolated branches/worktrees may independently modify the same path;
- quantify the later convergence/reconciliation cost;
- distinguish harmless textual overlap from shared-contract/semantic dependency;
- a true hard dependency is different from mere overlap.

For every proposed root Goal provide:
- descriptive milestone name;
- capability outcome;
- likely execution base/anchor semantics;
- PARALLEL_CLASS = INDEPENDENT | SOFT_DEPENDENCY | HARD_DEPENDENCY;
- prerequisite SHAs/milestones where known;
- expected product/test/doc write domain;
- consumed shared contracts;
- possible produced contract deltas;
- overlap with other proposed roots;
- resource class/light-vs-heavy;
- protected/provider/model restrictions;
- expected subagent decomposition;
- durable Problem handling expectations;
- completion/acceptance evidence;
- what may be deferred without invalidating the Goal;
- what would be a Goal blocker;
- likely convergence implications.

## FAILURE / DEFERRED-PROBLEM SEMANTICS

Design future Goals so ordinary failures do not automatically stop them.

Use current repository semantics:
failure
-> preserve evidence
-> systematic debugging
-> evidence-supported hypothesis
-> bounded repair
-> RED/fix/GREEN where applicable
-> RESOLVED or DEFERRED Problem
-> continue unaffected READY frontier.

Respect the three-generation default for the same load-bearing root-cause family.

Use `GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS` only where the declared capability still works and no unresolved GOAL_BLOCKER or critical integrity/security/evidence defect invalidates it.

## CONVERGENCE DESIGN

Assume later parallel roots may overlap.

Recommend an adaptive convergence sequence based on current repository policy:

1. CONVERGENCE ANALYSIS;
2. RESOLUTION DESIGN;
3. optional independent CHALLENGE/ADJUDICATION when complexity merits it;
4. REMEDIATION EXECUTION;
5. INTEGRATION on an isolated non-main branch;
6. explicit owner decision before canonical-main integration.

Do NOT rigidly require separate E/F/G/H/I sessions when phases are trivial.
Do recommend fresh contexts when branch count, semantic overlap, or context size makes them valuable.

## REQUIRED OUTPUTS

Create or reuse a dedicated planning branch:

`planning/remaining-work-survey-chatgpt-v1`

Base it on the canonical main SHA you freshly verify at survey start.

Do NOT mutate canonical main.
Do NOT write to active Root-O execution/admin/planning branches.
Do NOT read the Codex survey branch.

Write only these survey artifacts:

1. `docs/surveys/remaining-work-portfolio-v1/chatgpt/REMAINING_WORK_SURVEY.md`
2. `docs/surveys/remaining-work-portfolio-v1/chatgpt/PORTFOLIO_CANDIDATES.json`
3. `docs/surveys/remaining-work-portfolio-v1/chatgpt/HANDOFF.json`

The Markdown report should include:
- verified snapshot;
- evidence hierarchy;
- remaining-work inventory;
- dependency/shared-contract map;
- proposed portfolio alternatives;
- recommended portfolio shape;
- Root-O conditional boundary;
- overlap/convergence strategy;
- deferred/problem strategy;
- risks and uncertainty;
- exact facts that a later synthesis agent must reverify.

The JSON portfolio file must be machine-readable and include at minimum:
- survey_id;
- observed_main_sha;
- observed_active_refs;
- proposed_roots[];
- dependencies[];
- shared_contracts[];
- overlaps[];
- resource_constraints[];
- open_questions[];
- stale_or_superseded_inputs[];
- confidence/verification status per important claim.

The handoff should be compact:
- branch;
- head_sha;
- changed_paths;
- survey status;
- recommended initial root count;
- proposed root names;
- hard dependencies;
- soft dependencies;
- high-risk shared surfaces;
- unresolved questions;
- report paths.

Commit and push only that planning branch non-force.

## SIX-CYCLE ITERATIVE REFINEMENT

Before finalizing the survey, execute all six cycles.

### Cycle 1 — Freshness / Authority
Re-fetch current repository state.
Check every major current-state claim against current GitHub evidence.
Remove stale assumptions.

### Cycle 2 — Coverage
Attempt to falsify completeness:
what major subsystem, Gate, active branch, plan, Problem family, or capability did you miss?

### Cycle 3 — Dependency / Parallelism
Attempt to falsify every proposed parallel root:
is it actually independent, only soft-dependent, or hard-dependent?
Distinguish same-file overlap from true semantic dependency.

### Cycle 4 — Shared Contracts / Safety
Check APIs, schemas, CLI, config, provenance/evidence/temporal types, authority boundaries, source immutability, protected-media/provider/model restrictions, heavy-resource leases, and main-integration authority.

### Cycle 5 — Convergence / Throughput
Estimate whether each parallel split saves more wall-clock time than its later convergence cost.
Merge/split proposed roots if evidence says the initial partition is inefficient.

### Cycle 6 — Adversarial Planning Review
Read the report as a fresh skeptical planner.
Look for:
- fabricated certainty;
- execution work disguised as planning;
- historical evidence presented as current;
- missing blockers;
- duplicate Goals;
- overly serial sequencing;
- fake-independent roots;
- unnecessary bureaucracy;
- places where owner intervention could be reduced safely.

Revise the artifacts before committing final survey state.

## PROHIBITED

No product/test/schema/config implementation.
No provider/model/cloud execution.
No model downloads.
No protected/archive media.
No production render/export.
No Gate promotion.
No destructive Git.
No force push.
No canonical-main mutation.
No automatic integration.
No reading the separate Codex survey.

## TERMINAL RESPONSE

Keep the chat response SHORT.

Return only:
- survey terminal state;
- branch + exact head SHA;
- links/paths to the three artifacts;
- one short paragraph summarizing the recommended portfolio shape;
- any genuine blocker that prevented a complete survey.

Do not paste the full report into chat.

Terminal success:

`CHATGPT_REMAINING_WORK_SURVEY_COMPLETE`
