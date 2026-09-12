# Orchestration Decision Register — Accepted / Rejected / Deferred

**Status:** planning memory. This file preserves ideas and why they were accepted, rejected, deferred, or superseded so future sessions do not reopen the same questions without a new trigger.

| ID | Idea | State | Reason | Reconsideration trigger |
|---|---|---|---|---|
| O01 | Keep all useful subagent slots occupied whenever safe work exists | ACCEPTED | Matches wall-clock objective when "useful" is dependency/resource-safe rather than numerical quota | Measured parallelism consistently increases rework/latency |
| O02 | Always run exactly 24 children per controller | REJECTED | Optimizes visible count, creates duplicate/conflicting work when frontier is smaller | None; use adaptive useful saturation instead |
| O03 | Raise one controller directly to 50 children | DEFERRED / NOT RECOMMENDED | Configurability does not prove effective capacity; host/account/integration may bottleneck | Measured lower-level pilots show headroom and effective runtime supports it |
| O04 | Run several top-level Codex instances concurrently | ACCEPTED WITH PILOT | Strong potential wall-clock gain if branches/scopes are isolated | Pilot shows no net gain or excessive stale/integration cost |
| O05 | Let every top-level Codex act as main and push canonical `main` | REJECTED | Competing canonical writers create race/divergence/stale verification | None under current architecture |
| O06 | One Portfolio Integrator as sole canonical main writer | ACCEPTED | Preserves single source of truth while allowing controller concurrency | Integrator becomes unacceptable bottleneck and an alternative can prove same invariants |
| O07 | Give Gate 0/1/2/3 each a controller | ACCEPTED CONDITIONALLY | Useful after authorization and shared-contract freeze; gates may advance to different maturity ceilings | Issue #12 outcome or new architecture changes gate relationships |
| O08 | Require every gate to reach 100% before starting the next | REJECTED | Unnecessarily serializes reversible preparation | Outcome-gated work remains serial by evidence, not entire gate |
| O09 | Advance later gates to M4 preparatory readiness before predecessor evidence | ACCEPTED CONDITIONALLY | Saves time without inventing outcomes when separately authorized | Shared contract not stable or preparation itself depends on missing evidence |
| O10 | Treat M4 as equivalent to completed gate evidence | REJECTED | Preparation is not empirical validation | None |
| O11 | Create Gate-specific Superpowers skills | REJECTED | Project-specific task/spec details belong in repo contracts/plans; risks drift and violates skill-authoring guidance | Only if a gate technique becomes broadly reusable beyond project-specific semantics |
| O12 | Create reusable `orchestrating-rolling-frontiers` skill | DEFERRED / TEST FIRST | Could generalize, but must prove existing skills are insufficient via writing-skills pressure tests | RED baseline scenarios reveal recurring generalizable failures |
| O13 | List every Superpowers skill at top of every Goal | REJECTED | Causes premature/irrelevant skill loading and hides trigger semantics | None; use phase routing |
| O14 | Use `brainstorming` in every implementation packet | REJECTED | Approved mechanical execution should not restart design ceremony; brainstorming triggers only on real design ambiguity | Packet discovers unresolved architecture/interface choice |
| O15 | Use `writing-plans` inside every task | REJECTED | Plans follow approved specs; repeated plan writing creates ceremony/drift | New approved design requires a new multi-step plan |
| O16 | Call parallel independent implementation exact `subagent-driven-development` | REJECTED | Current upstream SDD explicitly assumes no parallel implementers in its controller loop | Upstream SDD changes its contract |
| O17 | Use `dispatching-parallel-agents` for independent isolated domains | ACCEPTED | This is the Superpowers skill whose trigger matches independent parallel work | Domains cease being independent/shared state appears |
| O18 | Use SDD inside a packet that is naturally sequential | ACCEPTED | Preserves implementer/reviewer/fix-loop discipline where its topology fits | Packet decomposes into genuinely isolated independent domains |
| O19 | Worktree isolation alone is sufficient for multiple controllers | REJECTED | Ports, output roots, venvs, caches, CPU/IO can still collide | None; always evaluate resource claims |
| O20 | Add explicit non-Git resource leases | ACCEPTED | Prevents hidden races and host saturation | Resource class proven irrelevant for a packet |
| O21 | One shared mutable `.venv` can be modified by controllers | REJECTED | Breaks reproducibility and creates race/environment drift | Separate explicitly authorized environment-bootstrap task |
| O22 | Shared exact toolchain/venv is immutable/read-only during controllers | ACCEPTED | Reproducible and compatible with exact lock requirements | Environment version change is separately planned/approved |
| O23 | Remote-push every subagent branch | REJECTED BY DEFAULT | Remote branch explosion; controller branch is sufficient durable handoff | User explicitly wants remote lane preservation for a special audit |
| O24 | Allow top-level controller branches to be remotely durable | ACCEPTED | Separate Codex/Portfolio Integrator instances need exact milestone SHA access | Controllers all run in one local process and remote durability adds no value |
| O25 | Integrate "latest controller branch" rather than exact SHA | REJECTED | Moving target can change while under review | None |
| O26 | Immutable milestone SHAs | ACCEPTED | Stable review/integration evidence | None |
| O27 | Backup only with a branch | REJECTED | Branch can move/delete; may omit local refs | None |
| O28 | Pre-experiment SHA + freeze tag + verified off-repo git bundle | ACCEPTED | Strong recovery point and independent backup | Bundle creation unavailable; then record explicit weaker fallback |
| O29 | Run 4 controllers / ~48 children on first attempt | REJECTED | Too many variables; poor diagnosis on failure | Successful two- and three-controller calibration |
| O30 | Two-controller pilot first | ACCEPTED | Isolates topology risk and measures real throughput | Pilot cannot find two sufficiently disjoint authorized scopes |
| O31 | Heavy tests/FFmpeg scale with child count | REJECTED | Host resource contention can dominate | Measured host capacity supports higher heavy-test semaphore |
| O32 | Separate global heavy-test/FFmpeg budgets | ACCEPTED | Decouples reasoning parallelism from machine-intensive execution | Measured workloads show no contention |
| O33 | Preserve all research/rejected ideas in GitHub | ACCEPTED WITH STRUCTURE | Valuable durable memory if authority layers remain clear | Repo becomes bloated; then archive/summarize according to retention policy |
| O34 | Commit raw transcripts/hidden reasoning/huge logs as "memory" | REJECTED | Bloats repo and confuses evidence/authority; hidden reasoning should not be persisted | None |
| O35 | Use specs/plans/run ledgers/research as separate durable record classes | ACCEPTED | Makes authority and historical context distinguishable | Repository conventions change |
| O36 | Portfolio Integrator performs feature implementation too | REJECTED BY DEFAULT | Pollutes integration context and becomes throughput bottleneck | Emergency narrowly scoped fix with explicit rationale and review |
| O37 | Temporary shared-foundation controller for cross-gate contracts | ACCEPTED CONDITIONALLY | Prevents Gate controllers from racing shared interfaces | No shared-contract changes are needed |
| O38 | Controller identity equals one chat/thread lifetime | REJECTED | Long projects need resumability from git-backed ledger/SHA | None |
| O39 | Controller identity is durable repo process identity resumable by fresh Codex thread | ACCEPTED | Supports compaction, interruptions, and fresh sessions | None |
| O40 | Final certification remains one frozen-state barrier | ACCEPTED | Certifiers must review same immutable integrated state | None |

## Usage rule

Before reopening any `REJECTED` or `DEFERRED` idea, cite its reconsideration trigger and the new evidence that satisfies it. Otherwise preserve the prior disposition.
