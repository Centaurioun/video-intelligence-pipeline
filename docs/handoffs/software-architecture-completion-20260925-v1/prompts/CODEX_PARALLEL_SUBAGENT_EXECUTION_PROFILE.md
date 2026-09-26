# Codex Parallel Subagent Execution Profile

This profile applies to future Codex execution launchers in the software-architecture completion program unless a narrower task packet says otherwise.

## Context strategy

- Treat the main Codex context window as scarce integration capacity.
- Prefer a NEW / FRESH main Codex instance for every new root, goal, remediation root, cold review, convergence root, and re-certification root.
- Reuse an existing main instance only when indispensable state exists only in that still-live local context and has not been made durable in Git/evidence.
- If durable branch/evidence/task-packet state exists, prefer a fresh instance over carrying conversational history forward.
- Every child/sub-agent starts fresh and receives only pinned refs/blobs, exact task scope, relevant paths, and an output contract. Do not forward the full parent transcript unless strictly necessary.

## Parallelism strategy

Optimize wall-clock time through useful dependency-safe parallelism.

At the beginning of execution:
1. map the task DAG;
2. identify independent lanes;
3. dispatch as many genuinely useful fresh sub-agents concurrently as resource policy and write ownership allow;
4. keep the main agent primarily as coordinator, integrator, adjudicator, and final verifier.

Good parallel lanes include:
- authority/ref/blob verification;
- independent RED reproduction;
- static code-path analysis;
- contract/schema analysis;
- adversarial-test design;
- adjacent regression analysis;
- provenance/evidence audit;
- read-only code review;
- dead/duplicate-path review;
- final verification planning.

For a multi-task implementation plan, prefer fresh sub-agents per independently testable task and fresh reviewer sub-agents after each task, following superpowers:subagent-driven-development.

## Writer ownership

- Never manufacture duplicate implementations simply to occupy agents.
- Shared mutable paths have one writer owner at a time.
- Multiple write agents are permitted only when task packets give them disjoint exact write surfaces.
- Read-only analysis/review agents may run concurrently against the same immutable SHA.
- If two lanes discover a need to edit the same unowned path, stop and adjudicate ownership before mutation.

## Main-agent responsibilities

The main Codex agent must:
- freeze refs and authority;
- dispatch bounded sub-agent packets;
- receive and technically adjudicate findings;
- reject false positives rather than blindly applying them;
- integrate only authorized changes;
- preserve candidate/evidence SHA separation;
- run fresh verification-before-completion;
- produce durable handoff.

The main agent should not repeat every child investigation from scratch. It should independently verify load-bearing claims and integration-critical facts only.

## Sub-agent output contract

Each substantive sub-agent returns:
- lane/task ID;
- subject SHA;
- exact refs/blobs read;
- commands/static evidence;
- findings;
- severity/load-bearing status when relevant;
- affected paths;
- reproduction;
- false positives rejected;
- recommendation/disposition.

Keep reports concise enough for the main agent to integrate without consuming unnecessary context.

## Concurrency discipline

- Use rolling-frontier scheduling: launch newly unblocked work immediately instead of waiting for an artificial wave barrier.
- Do not exceed project heavy-resource constraints; ffmpeg/model-heavy execution remains serialized when the resource policy says so.
- Local test suites that contend heavily for the same machine should be scheduled deliberately rather than all started simultaneously.
- Agent count is never a success metric.

## Review discipline

- Authors do not self-certify.
- Use fresh reviewer sub-agents for completed implementation tasks.
- Use a different fresh context for final whole-branch review when the task is material.
- Unexpected failures route through systematic-debugging before a fix is proposed.
- Completion claims require fresh verification-before-completion evidence.

## Executor labeling

If an immutable launcher was originally packaged for another executor but the repository authority/task packet does not bind executor identity, a Codex wrapper may state that the old executor label is non-authoritative. All technical authority, refs, write surfaces, stop conditions, and verification requirements remain unchanged.

## Terminal response identity

Every user-facing terminal response from a Codex execution MUST begin with a compact identity block before any status prose.

Required fields:

```text
RESPONSE_TO_PROMPT = <exact launcher filename or explicit prompt ID>
LAUNCHER_REF = <immutable planning commit/SHA when a launcher exists>
ROOT_ID = <root id>
GOAL_ID = <goal id>
EXECUTION_BRANCH = <exact branch>
EXECUTOR = CODEX
TERMINAL_STATE = <exact terminal state>
```

If a short wrapper prompt invoked an immutable launcher, `RESPONSE_TO_PROMPT` names the immutable launcher, not merely "the wrapper".

If no repository launcher exists, use the explicit prompt title/ID supplied by the parent.

This block is mandatory even for BLOCKED states, partial results, review-only runs, and verification-only continuations.

The purpose is handoff disambiguation: the owner must be able to paste a Codex response into another coordination chat without adding explanatory text.

Do not omit this block because the surrounding conversation appears obvious.

## Codex-managed worktree paths

When Codex native worktree tooling chooses a managed filesystem location different from the preferred task-packet `worktree_path`, that path difference alone is not a software or authority failure if all of the following hold:

- the exact authorized branch is used;
- the exact authorized base SHA is used;
- the managed worktree is isolated and not an unrelated occupied checkout;
- all writes remain inside the exact authorized repository paths;
- commands that require repository-relative paths still resolve correctly;
- the actual managed path is recorded in durable evidence.

Do not silently substitute branch/base identity. Filesystem-location flexibility does not widen write authority.

## SOURCE-AUTH classification interpretation

The workspace resolver classifies tracked paths by provenance precedence: frozen/post-baseline historical membership is checked before current-root write authority.

Therefore a path may legitimately print `AUTHORIZED_HISTORICAL` even when the current root also has exact positive write authority for that path.

For execution verification:
- `unauthorized-count=0` and no SOURCE-AUTH DENY are the aggregate boundary requirements;
- current write authority for newly modified paths must also be independently proven from the current root/task packet;
- do not require the printed class to be `AUTHORIZED_CURRENT` when the path is already historical;
- never weaken or remove historical presence merely to force a CURRENT label.

