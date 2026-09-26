# Throughput and convergence challenge

## Identity and scope

- `PORTFOLIO_ID=remaining-work-portfolio-v1`
- `GOAL_ID=codex-remaining-work-survey-v1`
- `CHALLENGE_ID=throughput_convergence`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (before this report; report only)
- Read-only challenge lane. No ChatGPT survey paths inspected.
- Read current throughput and subagent protocols, resource-policy v4, and first-wave Codex lane reports `portfolio_dag.md`, `overlap_cost.md`, `alternative_designs.md`, `root_o_state.md`, `authority_handoff.md`, `gate0.md` through `gate3.md`, `resources_env.md`, and relevant capability/contract reports. Reports are treated as bounded survey evidence unless they explicitly cite inspected source/receipts; this lane did not rerun product tests or fetch refs.

## Verdict

**Inference:** The proposed small, gated split is directionally better than the old four-root product split for expected wall-clock completion, but only as a *conditional schedule*, not as an immediately dispatchable multi-root wave. Current evidence supports one serial, coupled Root-O repair/verification chain once authority and candidate/runtime blockers are resolved. A separately authorized, genuinely disjoint synthetic preparation task could overlap, but its completion does not shorten Root-O's critical path and should not be counted as throughput gain for the software-closure milestone.

**Recommendation:** Do not allocate four product roots from the old A–D labels. At bootstrap, count only verified READY capability outcomes. Preserve one owner for Root-O service/authorization/manifest/verifier convergence; optionally dispatch one independent preparation root only if an owner-selected deliverable, exclusive paths, and authority are established. Recompute the frontier immediately when evidence or authority changes.

## Evidence and analysis

### Facts

- The throughput protocol rejects a fixed root count: parallel roots require actual DAG and ownership separation; the root count is limited by dependencies, path/contract ownership, harness, machine capacity and heavy-resource leases (`THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` §§3–6, 15–18).
- Current resource policy makes heavy local and FFmpeg/model-heavy execution serial, max one without new measurement; logical root concurrency does not expand it (`resource-policy-v4.yaml:40-46`; throughput protocol §17). The current live lease/host capacity is `NOT_OBSERVED` in the resource survey.
- The first-wave DAG report proposes A/B/D/E as possible initial roots only under additional interface/ownership conditions, with C queued behind B; it explicitly calls its roots candidate capability roots, not frozen assignments. It also records that A (Gate-0 Revision-18) validity at this anchor is pending and that B/C/D/E exact interfaces and exclusive ownership are pending (`portfolio_dag.md`, candidate-root table and pending section).
- The overlap report finds B semantic lifecycle and C multi-source retrieval likely share index lifecycle, source identity, provenance, persistence/recovery and adapter contracts; its recommendation is one milestone with internal nodes after interface freeze, not two concurrent roots. D is a soft downstream consumer only against frozen retrieval/evidence/temporal contracts (`overlap_cost.md`, overlap table and throughput implications).
- The alternative-design report records Root-O's current load-bearing direct-service authorization bypass and a later remediation attempt blocked on its narrower Python 3.11.9 requirement; no authorized implementation candidate was established. Remote-only test delta `13e42a16...` is unadjudicated (`alternative_designs.md`, VERIFIED/PENDING; `root_o_state.md`, pending).
- Root-O's next chain is authority/runtime resolution → test-delta adjudication → one-owner repair → focused verification → fresh recertification. Its handoff also says prior R1/R2/R3 work required convergence and a temporal successor before recertification; current success/closure is `NOT_OBSERVED` (`root_o_state.md`, “Remaining work, dependencies, and parallelism”).
- Gate-0 synthetic T00–T11 is recorded complete, with Pilot-1 activation authority-gated and no implementation shard READY. Gate-1 real execution waits for Gate-0 receipt and additional authorization; Gate-2 is parked; Gate-3 is parked for owner direction (`gate0.md`, `gate1.md`, `gate2.md`, `gate3.md`).
- The repo protocol uses isolated branches/worktrees, frozen bases, compact handoffs, semantic convergence on exact heads, and an isolated integration branch. Clean text merge alone is not semantic compatibility (`THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` §§3–6, 11–12, 18, 25–28). Shared worktree/ref topology administration is serialized (§4); shared environment mutation needs one ENV_ADMIN owner (`resource-policy-v4.yaml:62-72`).

### Wall-clock challenge (inference)

Let `T_O` be the remaining Root-O critical-path time after blockers clear, `T_P` the duration of optional independent preparation, `C` the added coordination/convergence cost, and `W` the wait to resolve the present authority/runtime gates. Serial execution is approximately `W + T_O + T_P`. Parallel execution is approximately `W + max(T_O,T_P) + C`. Parallelism helps the overall two-deliverable portfolio only when `min(T_O,T_P) > C`; it does not reduce Root-O's own completion time below `W + T_O`. The reports contain no measured task durations, scheduler latency, useful slot count, live lease status, or historical convergence-time sample, so a numeric speedup or justified concurrency count cannot be claimed.

For the old four-root split, apparent `max(T_i)` savings are especially fragile: A is not evidenced READY; B/C share core contracts and C depends on B; D consumes downstream temporal/evidence contracts; E is independent only while strictly synthetic and representation-independent. When roots independently define identity, adapters, schemas, or lifecycle semantics, the expected convergence/rework cost can consume the time saved by overlapping implementation. Existing records show actual Root-O convergence was blocked and required a temporal successor, which is concrete evidence that integration work is non-zero, though not a duration estimate (`root_o_state.md`; `git_lineage.md`).

Thus the root-count challenge is not “four versus two” in isolation. It is “how many independent READY critical paths exist?” Current survey evidence establishes zero ready broad Gate execution roots, one gated Root-O serial chain, and at most optional owner-directed synthetic preparation. A multi-root count before clearing blockers can increase waiting/context/convergence overhead without advancing the blocking milestone.

### Recommendations

1. **Root count:** Start with one active product root for the coupled Root-O closure once authorized. Add a second root only for an explicitly selected, reversible deliverable with disjoint files/contracts that can finish independently (for example, Gate-1 synthetic preregistration alternatives, if the owner wants them). Do not characterize that optional work as accelerating Root-O.
2. **Dependency schedule:** Do not start B and C as sibling roots. Stabilize and freeze B's interfaces first; then launch C as a downstream node. D may prepare fixtures/design against current frozen contracts, while implementation waits on any changed retrieval or temporal contract. Keep E synthetic and interface-independent or queue it.
3. **Blocker-aware concurrency:** While authority/runtime and candidate identity are unresolved, perform only authorized non-product adjudication or independently approved preparation. Do not create idle roots that wait on the same owner decision. Once unblocked, use rolling frontier scheduling; close terminal children and refill safe work rather than waiting for an artificial wave.
4. **Convergence budget:** Before each dispatch, name shared schema/API/CLI/verifier ownership, exact base, consumers, and acceptance checks. Reserve one integrator for semantic compatibility and candidate-bound verification. Sequence shared-contract writers; use disjoint test/fixture/design tasks for any concurrency.
5. **Do not overstate speedup:** No durations or live machine/slot/lease measurements are available in this survey. Record start/finish and convergence/rework time in future milestone state if the owner needs a data-based root-count policy; do not convert this qualitative challenge into a fabricated ETA or fixed quota.
6. **Root-O authority boundary:** This memo grants no repair authority and does not resolve the narrower runtime constraint, the remote-only test delta, canonical-main integration, Gate promotion, or any media/provider/model execution.

## Pending / not observed

- Owner authorization and sanctioned runtime path for `PROB-ROOT-O-RECERT-001` remediation; current validity of Root-O-012 against the selected candidate.
- Status/authorization/target candidate of `13e42a16...`.
- Root-O task duration, optional preparation duration, convergence/rework duration, actual available slots, current heavy-resource occupancy/lease, and fresh remote state.
- Exact A/B/C/D/E path ownership and contract compatibility; exact number of truly READY roots after bootstrap.

## Handoff

- `STATUS=COMPLETE` (read-only challenge memo)
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (no commit)
- `CHANGED_PATHS=.orchestration/surveys/remaining-work-portfolio-v1/codex/challenges/throughput_convergence.md`
- `CONTRACT_SHARED_SURFACE_DELTA=NONE`
- `TESTS=NOT_RUN` (survey task)
- `OPEN_PROBLEM_IDS=PROB-ROOT-O-RECERT-001; PROB-ROOT-O-012 (current disposition pending)`
- `BLOCKER=NONE_FOR_SURVEY; future Root-O work remains authority/runtime/candidate gated`
