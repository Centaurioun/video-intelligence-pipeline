# {{TASK_ID}} — Frozen Core {{CORE_VERSION}}

This file is the versioned, launch-stable task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies exact current BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, current resource leases, resolved model identity, and reconciliation head.

## Read first

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- every exact governing source and contract fingerprint named below

Repository evidence wins over chat memory.

## Goal

{{GOAL}}

## Required deliverables

{{EXPECTED_DELIVERABLES}}

## Dependencies

{{DEPENDENCIES}}

## Consumed contracts

{{CONSUMED_CONTRACTS}}

## Read scope

{{READ_SCOPE}}

## Exclusive write domain

{{WRITE_DOMAIN}}

## Mandatory execution method

- Root is the control plane, not the workbench.
- Dispatch all genuinely independent H4 investigations/test-design/read-only checks concurrently in the same wave.
- Use clean/self-contained child context.
- Recycle terminal child slots immediately.
- Writer children require exclusive path ownership; never let two active workers write the same file.
- Do not use stock `subagent-driven-development` by default. Use `dispatching-parallel-agents` for independent H4 work, TDD for behavior changes, systematic debugging for unexpected failures, and verification-before-completion for claims.
- Keep high-volume worker findings in this task's durable run-state directory; return compact summaries to the root.
- On BUILD_GREEN, enqueue one feature-level `requesting-code-review` job on the asynchronous VERIFY frontier. Do not block unrelated BUILD while that review runs.
- Review feedback routes through `receiving-code-review`; accepted repairs produce a new exact candidate generation and invalidate floating verification evidence.

## H4 decomposition guidance

{{H4_GUIDANCE}}

## Focused TDD / verification

{{FOCUSED_TESTS}}

## Failure policy

- Routine environment/prerequisite failures are ENABLE work only where the narrower task authority permits them; they are not behavioral RED.
- Unexpected behavioral/test/integration failures use systematic debugging before a fix.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- Park only the affected subgraph after bounded exhaustion; continue unrelated READY H4 work.
- Never widen authority to force GREEN.
- If a consumed-contract fingerprint differs from the Frozen Core, stop this task as `DIRTY_BY_CONTRACT_DELTA`; do not silently reinterpret the task.

## Prohibited scope

{{PROHIBITED_SCOPE}}

## Completion / terminal receipt

Persist detailed evidence under `.orchestration/remaining-work/runs/{{TASK_ID}}/`. Return only the compact receipt fields:

`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

A success message is not completion evidence by itself. Completion requires exact Git/candidate identity plus the task's focused verification.
