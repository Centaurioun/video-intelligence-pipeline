# Worker-Mode Routing Amendment

**Date:** 2026-10-05  
**Classification:** bounded orchestration-policy correction  
**Root cause:** Area rollout policy specified Luna Medium workers but did not make the peer/top-level worker mechanism mandatory for substantial tasks. Codex therefore validly chose native subagents for startup/read-only work and could have continued doing so for later substantial work.

## Corrected routing

### Peer/top-level Luna Medium worker is mandatory for:
- tracked product/test/schema writes;
- candidate branch/worktree ownership;
- candidate SHA/tree production;
- exact-candidate gating verification;
- gating independent review;
- shared-seam resolution;
- other substantial restartable tasks with their own receipt/lifecycle.

### Native Luna Medium subagent remains allowed for:
- read-only exploration;
- evidence lookup;
- grep/search;
- dependency mapping;
- small preflight/audit assistance;
- non-gating helper work.

No silent fallback from required peer worker to native subagent is permitted.

Already-completed or currently-running read-only helper subagents remain valid and are not restarted solely for routing purity.

A startup-review gate already completed or started before this amendment is grandfathered for the current controller generation and must be recorded as `SUBAGENT / GRANDFATHERED_PRE_AMENDMENT_STARTUP_REVIEW`.

If a substantial native-subagent task has already started before steer delivery, checkpoint it durably and continue the remaining work in a peer/top-level worker rather than discarding completed work.

## Live-controller migration

B-AUX, C, and E already claimed their operational coordination refs before this amendment.

They must not be restarted.

Each live controller should be steered to:
1. fresh-fetch runtime branch `implementation/area-controller-v1-rollout-20261005`;
2. adopt the amended runtime policy and its amended Area Goal;
3. record the new runtime-package SHA on its own coordination ref;
4. allow existing read-only subagents to finish;
5. require peer/top-level Luna Medium threads for all subsequent substantial tasks;
6. accurately record worker mode in receipts.

The amendment does not change the Area Goal, project authority, dependency graph, product scope, or terminal-state semantics.