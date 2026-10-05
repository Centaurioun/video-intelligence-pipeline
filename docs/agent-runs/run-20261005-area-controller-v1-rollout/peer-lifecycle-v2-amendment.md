# Peer Lifecycle v2 Amendment

**Date:** 2026-10-06
**Classification:** bounded orchestration lifecycle correction

## Root cause evidence

C and E both demonstrated the same failure mode:

- peer creation accepted;
- peer worktree provisioned;
- create call returned only `client-new-thread:...`;
- no exposed status lookup mapped that handle to a real thread ID;
- repeated thread listing could stall/omit the task;
- parent Main Controller entered `Waiting for chat` despite durable worktree creation.

B-AUX demonstrated that peer workers themselves can execute correctly when a real thread ID becomes observable.

Therefore peer creation is not the failing primitive. Parent dependence on live chat observability is the failing lifecycle assumption.

## Correction

Peer lifecycle v2 makes:
- Git candidate branch;
- terminal receipt;
- exact candidate SHA/tree

the authoritative completion transport.

Real thread IDs remain optional acceleration metadata.

## Migration

B-AUX is currently making durable peer progress and is not steered solely for this amendment.

C and E require area-specific steer:
- C rescues/observes the pre-v2 C03 lifecycle worktree and continues the authorized bounded C03 lifecycle lane, while preserving the separate successor-authority owner boundary.
- E rescues/observes the pre-v2 E02 ordinary-execution worktree and continues E02 from exact durable evidence.

No controller is restarted.
