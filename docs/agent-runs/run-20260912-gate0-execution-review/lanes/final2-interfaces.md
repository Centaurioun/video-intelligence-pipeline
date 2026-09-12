# Final bounded convergence review — final2-interfaces

## Preflight

- run/lane: `run-20260912-gate0-execution-review/final2-interfaces`
- repository root: `/Users/yusuf/Repos/video-intelligence-pipeline-final2-interfaces`
- worktree path: `/Users/yusuf/Repos/video-intelligence-pipeline-final2-interfaces`
- `pwd`: `/Users/yusuf/Repos/video-intelligence-pipeline-final2-interfaces`
- top-level: `.env.example`, `.gitignore`, `AGENTS.md`, `README.md`, `Video_Intelligence_Pipeline_Raporu_v1.0.md`, `docs/`, `prototypes/`, `reference-pack/`, `scripts/`, `src/`
- branch: `agent/run-20260912-gate0-execution-review/final2-interfaces`
- expected/observed base and starting HEAD: `aed757e34f1a22c7b44d8fa0444d20f6aaec1559`
- starting status: clean; `git fetch --prune origin` completed; this lane remains isolated from canonical `main`
- model/reasoning: `gpt-5.6-luna` / `medium`
- write mode: `REVIEW_ONLY`
- allowed write path: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-interfaces.md`

## Scope and evidence

Read the repository guidance, `docs/INDEX.md`, both synchronization/lane
protocols, the Gate-0 architecture/specification authority files, the current
implementation plan, the Issue #7 execution-review audit and ledger, and the
prior batch/certifier/final-red-team memos. This is the final bounded
post-FC-01 interface review. No production code, tests, fixtures, schemas,
media, models, providers, or runtime execution were changed or performed.

## FC-01 validation

The remediation is materially present but not fully single-valued. The plan
now defines `DiscoveryAuthorizationRecord.policy_decision_id`, embeds an exact
`PolicyDecision` with `purpose=DISCOVER` in the discovery-authorization schema,
requires T02 envelope FK resolution before publication, separates discovery
from processing authorization, and names missing/expired/purpose/unlisted
goldens (plan lines 300–315, 341–355, 714–722). This closes the original
missing-owner problem at the T02 publication boundary in principle.

### F2I-01 — P1: FC-01 still has duplicate-owner/reference serialization ambiguity

The plan simultaneously says that the embedded discovery decision is the
canonical serialized owner in `schemas/gate0/discovery_authorizations.json`
(lines 303–308), says T04 “copies the byte-identical embedded decision into”
`policy_decisions.jsonl` (lines 309–312), and later says that
`policy_decisions.jsonl` carries the effective processing decision plus a
“discovery decision reference” without defining that field or its wire shape
(lines 341–355). The normative `policy_decision` record has no discovery
reference member (implementation spec lines 313–315), and the plan’s
no-independent-duplicate rule forbids a second logical owner (lines 47, 425–428).

Thus T04 can still implement either a second serialized policy record, an
undeclared reference field, or an unpersisted in-memory reference while all
three interpretations appear to satisfy the prose. This is a direct FK/schema
and ownership contradiction, not a style issue. Resolve it with one exact rule:
either keep the discovery decision only in the discovery-authorization record
and make T04 reference it through an already-declared artifact/envelope FK, or
define an explicit schema-owned reference field and its digest/validation
semantics. State whether the copied bytes are persisted, reject duplicate
logical records, and add the T04 oracle for the chosen wire form. Until then
FC-01 is not completely closed.

### F2I-02 — P1: T08 reviewer-input CLI boundary is not closed

The shared CLI contract is described as the exact invocation with stage, run,
config, input-root, output-root, and run-id (plan line 270). T08 nevertheless
requires an evaluator-only `--review-input` path and a specific reviewer-input
envelope (lines 824–844), while the task matrix mentions that option only on a
verifier command (line 190). No exact stage invocation, ownership of the
option parser, path-root/authorization rule, or stdout/stderr/exit behavior is
defined for `evaluate --review-input`. A worker must invent a required
cross-task CLI option to run the T08 stage, so the command/task contract is not
closed.

Add the exact T08 CLI form and its allowed path, require it only for
`evaluate`, bind it to the policy-authorized local reviewer-input file, and
add the missing-option/invalid-path/unknown-option cases to the T08/T10 CLI
oracle. Keep the reviewer-visible projection and two-reviewer rules unchanged.

### F2I-03 — P2: repeat-mode CLI invocation is described but not part of the exact CLI contract

The plan fixes the repeat semantics for `--mode frozen-index` and
`--mode full-pipeline` (lines 541–566), but the shared CLI invocation and run
layout do not define the repeat command’s complete argument form, required
reported-run/predecessor binding, or whether `--mode` is a stage option or a
separate command option (lines 270, 655–661). T10 only says that missing
options exit 40 and illegal predecessors exit 20 (lines 883–887). This leaves
two plausible command parsers and prevents a literal command-closure oracle.

Define the exact repeat invocation, required/forbidden options, canonical run
directory and mode validation, and the corresponding table-driven command
cases. This is lower severity than F2I-01/F2I-02 because the lifecycle and
digest semantics are otherwise explicit.

### F2I-04 — P2: gate-decision ownership is inconsistent with the normative owner

The implementation specification assigns `gate_decision.md` to the “gate
owner” (implementation spec line 87), while the plan’s artifact-owner table
assigns it to `evaluation/report` and T08 says the report stage writes it
(plan lines 47, 817–849). The plan does not state that T08 is the designated
gate owner or define a gate-owner handoff/authority input. Two workers can
therefore disagree about who may publish or amend the decision artifact and
which authorization/provenance fields are required. Make the plan’s T08
ownership an explicit approved interpretation (including authority/reviewer
inputs), or preserve the normative gate-owner boundary with a named owner and
handoff. This is an ownership/FK closure issue, not a request for a new stage.

## Positive controls and limits

- The run/output-root equality invariant is now explicit (plan line 270).
- The bwrap expected-value source and exact equality/exit-20 rule are now
  explicit (lines 595–607), so prior FRT3-01 is not repeated.
- The shared type shapes, schema registry, fixture map, metric formulas,
  target-slot aggregation, and repeat-comparison lifecycle are materially more
  closed than the pre-remediation state.
- Runtime schema enforcement, bwrap behavior, decoder behavior, model
  feasibility, corpus/policy inputs, and all future test results remain
  `NOT_OBSERVED`.

## Checks run

- Lane preflight and exact frozen-base check: PASS.
- `git fetch --prune origin`: PASS; no canonical branch mutation performed.
- Targeted `rg`/numbered reads over the current plan, implementation spec,
  architecture contracts, audit/ledger, FC-01 certifier, prior batch-interface,
  policy, and final-red-team memos: PASS.
- No implementation, test, fixture, schema, media, model, provider, network,
  or runtime command was executed.

## Verdict

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` pending F2I-01 (P1), F2I-02 (P1),
F2I-03 (P2), and F2I-04 (P2). These are bounded plan/interface/ownership
corrections and do not authorize implementation or runtime execution.

## Compact handoff

STATUS: COMPLETE
RUN/LANE: run-20260912-gate0-execution-review/final2-interfaces
BRANCH: agent/run-20260912-gate0-execution-review/final2-interfaces
BASE_SHA: aed757e34f1a22c7b44d8fa0444d20f6aaec1559
HEAD_SHA: acdda9dbf267cd29cc095f9a3943d3224f8eb985
MEMO: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-interfaces.md
MEMO_COMMIT: acdda9dbf267cd29cc095f9a3943d3224f8eb985
CHANGED_PATHS: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final2-interfaces.md
VERDICT: GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK
BLOCKERS: F2I-01 P1 discovery-policy duplicate-owner/reference serialization; F2I-02 P1 T08 reviewer-input CLI closure; F2I-03 P2 repeat-mode CLI closure; F2I-04 P2 gate-decision ownership
DETAILS_PERSISTED: YES

