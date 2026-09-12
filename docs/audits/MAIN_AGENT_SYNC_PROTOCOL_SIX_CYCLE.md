# Main-Agent Sync Protocol — Six-Cycle Refinement Record

**Date:** 2026-09-12  
**Scope:** repository process design only; no Gate-0 implementation or runtime execution.  
**Subject:** `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`

All six cycles were completed cumulatively. Early PASS did not terminate refinement.

## Cycle 1 — safety and authority

**Risk found:** "sync local and remote every turn" could be interpreted as permission to reset, stash, force-push, or overwrite unknown work.

**Refinement:** defined synchronization as safe convergence only; explicitly prohibited destructive reset/clean, automatic stash, force-push, blind merge/rebase, auto-adding untracked files, and premature lane cleanup.

**Regression check:** synchronization can fail closed without losing local/user/subagent work.

## Cycle 2 — start-of-turn canonicality

**Risk found:** a main agent can begin from stale local `main`, causing child lanes and planning decisions to use an obsolete base.

**Refinement:** added a mandatory start gate: inspect repo/dirty state, fetch/prune, compare ancestry, fast-forward only when safe, and record exact synchronized base SHA before spawning children.

**Regression check:** equal, behind-only, ahead-only, diverged, dirty, and remote-unobserved states have explicit dispositions.

## Cycle 3 — end-of-turn durability

**Risk found:** a turn can finish with valid local commits that are not remotely durable, forcing the next session to infer state from chat.

**Refinement:** added a mandatory end gate: finish/park lanes, verify, commit scoped changes, fetch again, fast-forward-safe push, post-push fetch/compare, pushed-state verifier, and explicit local/remote SHA equality.

**Regression check:** read-only turns create no artificial commits while still checking canonical equality.

## Cycle 4 — remote races and divergence

**Risk found:** remote `main` may advance after the start fetch, so a final push based on stale remote knowledge can fail or tempt unsafe overwrite.

**Refinement:** required a second pre-push fetch and explicit fast-forward check; remote advancement causes re-evaluation or `SYNC_BLOCKED_REMOTE_ADVANCED`, never force-push.

**Regression check:** concurrent remote changes are preserved even when they arrive during a long multi-agent turn.

## Cycle 5 — multi-agent/context integration

**Risk found:** pushing every child branch would create remote clutter, while not pushing anything could lose accepted child work.

**Refinement:** kept subagent branches local by default under the existing lane protocol. Child detail remains durable in lane commits/memos; accepted work becomes remotely durable only through main-agent integration and canonical `main` synchronization.

**Regression check:** context-efficient compact handoffs remain intact; canonical remote history contains accepted evidence without one remote branch per child.

## Cycle 6 — operability and failure semantics

**Risk found:** "always sync" is unrealistic when network/auth/dirty/diverged states make convergence unsafe; forcing success would create hidden damage or false claims.

**Refinement:** defined `SYNCED` and explicit `SYNC_BLOCKED_*` terminal turn states, required blocker reporting with observable SHAs, and required fresh evidence before claiming push/sync success.

**Regression check:** the policy is strict about synchronization but fail-closed rather than destructive; the next session can recover from repository evidence and resolve a prior blocker before new canonical work.

## Final refined design

The stable main-agent boundary is:

`start: inspect → fetch → safe converge → record base SHA`

`work: isolated Luna Medium lanes → durable memos → compact handoffs → main-only integration`

`end: verify → commit → fetch/race check → safe push → fetch/compare → pushed-state verify → SYNCED`

If any safe-convergence precondition fails, preserve state and return an explicit `SYNC_BLOCKED_*` result instead of mutating unknown work.

**Verdict:** `MAIN_AGENT_SYNC_PROTOCOL_READY_FOR_REPOSITORY_USE`
