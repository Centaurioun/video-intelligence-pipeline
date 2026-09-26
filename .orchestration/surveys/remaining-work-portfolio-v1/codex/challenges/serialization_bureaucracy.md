# Process overhead challenge: serialization and ceremony

- `PORTFOLIO_ID=remaining-work-portfolio-v1`
- `GOAL_ID=codex-remaining-work-survey-v1`
- `CHALLENGE_ID=serialization_bureaucracy`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (before this memo; read-only survey)
- `STATUS=COMPLETE`
- `BLOCKER=NONE_FOR_CHALLENGE`
- `SCOPE=first-wave Codex lane reports and current process/authority docs; no ChatGPT survey inspected`

## Challenge summary

The evidence supports **one small serialized state-administration step**, because live remote state and the primary repository's local worktree inventory are not observed. It does not support turning every uncertainty into a separate audit/review phase, re-reading all governing material in every child, requiring exactly four roots, or running implementation work in rigid waves. The simplest compliant path is one bounded sync/inventory and one compact portfolio packet, then dispatch only authorized READY work with disjoint write ownership and roll the frontier. Keep true serialized operations (Git/worktree/ref topology, shared environment mutation, heavy local/FFmpeg/model execution, canonical-main integration) serialized; do not serialize independent read-only preparation or lightweight code work solely because it shares the same portfolio.

## Evidence and findings

1. **One state reconciliation is warranted; repeated audits are not.** `authority_handoff.md` reports no current S0 completion report, fresh remote branch surface, primary-repo local worktree inventory, or S1 manifest (`lanes/authority_handoff.md`, “PENDING / NOT_OBSERVED”). It also establishes that the 9/24 pre-substantive snapshot is stale after the 9/25 Root G/H merge (`lanes/authority_handoff.md`, “Stale / superseded”). Thus a current state check is a real prerequisite. But the handoff itself says not to repeat settled work (`docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md:902-919`) and not to insert another branch-hygiene/review campaign absent a genuine blocker (`:950-967`). Perform the missing state check once; don't restart historical branch cleanup or duplicate lineage audits.

2. **A fixed four-root gate is in tension with the current capability/DAG rule.** The older bootstrap completion standard says “four root slots” must be ready or dependency-parked (`docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md:971-990`) and its fresh-session sentence targets approximately four roots (`:994-998`). Current throughput policy explicitly says portfolio roots are based on actual capability/dependency boundaries, not an artificial fixed number (`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:65-81`); the approved design likewise says use five if five are ready and twenty if twenty are ready, with no artificial fixed count (`docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md:548-567`). Treat four as a historical planning estimate, not a readiness criterion. At this base the portfolio survey lists five candidate capability roots, but labels their dependency edges and launch options as inference, not frozen assignments (`lanes/portfolio_dag.md`, “Candidate capability roots” and “PENDING / NOT_OBSERVED”). Root count must follow exact authorized READY work.

3. **Do not make portfolio paperwork a product gate.** A single serialized bootstrap should bind the necessary IDs, base, ownership, contracts, prohibited scope, resource limits and handoffs (`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:91-113`). However, that same contract allows these facts in Goal packets for small work and explicitly says not to create ceremony-only artifacts (`:109`). The design repeats that no portfolio-manifest commit is needed when Goal packets suffice (`docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md:267-283`). Make one compact machine-readable manifest only if it is needed for cross-root coordination; don't require extra narrative plans, duplicate manifests, or one memo per child.

4. **Independent verification must be scoped to concrete claims, not repeated as a blanket phase.** The old bootstrap sequence asks for separate ChatGPT verification after S0 and S1 (`docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md:887-896`), while its S1 completion standard requires no product changes and the setup itself (`:971-990`). Current policy requires exact candidate-bound deterministic/static/test verification and explicitly separates verification from certification (`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:21-33`; AGENTS.md §42). Preserve boundary checks with direct evidence, but do not convert each planning artifact or ordinary child completion into a reviewer/certifier gate; the current handoff defers review/certification and says verification remains required (`docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md:858-880`). If independent verification is required by the controlling owner packet, limit it to the bootstrap's critical invariants (fresh refs, unique worktree ownership, exact base, policy/model/resource bindings), not a repeated repo-wide audit.

5. **Concurrency restrictions should follow the resource, not the workstream label.** The actual policy caps heavy local and FFmpeg/model-heavy operations at one absent new measurement (`docs/portfolio/portfolio-v1/resource-policy-v4.yaml:40-46`), serializes only shared-environment mutation (`:62-65`), and allows concurrent shared-environment reads (`:62-65`). General policy says only dependency-safe blocks run together and explicitly accepts some overlap reconciled later from Git evidence (`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:115-155`). This supports concurrent lightweight, disjoint synthetic coding/research while queuing the one heavy-resource operation; it does not justify serializing all roots or all test/design activity.

6. **The survey itself shows synthesis duplication risk.** The first wave produced separate portfolio-DAG, overlap-cost, alternative-design, authority, lineage, per-Gate, resource/environment, shared-contract, problem, and test-matrix memos. Their scope separation is useful for evidence collection, but the parent should consume their durable findings once and write one concise decision record. `authority_handoff.md` itself says its cited process protocols were not fully surveyed, while other reports already analyze those policies; avoid spawning another broad review layer to restate settled policy. Reports also correctly mark current tests, remote freshness and several dispositions `NOT_OBSERVED`; do not add a second review round just to change those labels without new observations.

## Simpler valid schedule

1. **One bounded admin pass:** synchronize/check `main` and the active execution branch as required at the main-agent boundary; inspect and preserve dirty/untracked state; fetch/compare remote refs; inventory only relevant local-only branches/worktrees and existing portfolio artifacts. Record exact base and blockers. This closes the genuinely missing state without reviving branch cleanup. Do not delete or normalize unknown state.
2. **One compact scheduler packet:** reconcile the lane findings once into a small DAG/task packet with only actual READY outcomes, exact paths/contracts, authority bounds, resource class, acceptance check, and Problem/dependency links. Do not require four roots. Do not create a committed anchor/manifest if equivalent owner-approved packets suffice.
3. **Dispatch safe work immediately:** launch currently authorized independent BUILD/ENABLE tasks with exclusive paths. Treat Gate-0 Rev18 only within its narrow already-approved authority. Root-O repair remains conditional on the unresolved task authority/runtime/test-delta evidence in `root_o_state.md` and `alternative_designs.md`; do not mistake it for a universally READY root. Gate-1 real benchmarking, Gate-2 continuation, Gate-3 continuation, protected/archive runs, providers, model downloads, production export, and main integration remain parked behind their stated boundaries.
4. **Use rolling completion:** integrate/adjudicate each child against its reported base and changed paths; record compact machine state; close it; unlock descendants; refill the slot. Current policy expressly rejects rigid waves (`docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md:284-305`; throughput protocol §5). Reserve one final candidate-bound verification pass for milestone completion, plus verifier/secret checks where applicable, instead of adding intermediate review swarms.
5. **Serialize only measured/structural contention:** one WORKTREE_ADMIN for topology changes, one ENV_ADMIN for shared environment writes, max one heavy local/FFmpeg/model job absent measurement or approved lease, and one canonical-main integration operation only if separately authorized. Read-only inspections, compact synthesis, and independent code/tests need not wait on those leases.

## Real constraints retained

- No child before an exact synchronized base or an explicit synchronization blocker is recorded; no unsafe reset/clean/rebase/force or deletion of unknown local state (AGENTS.md §§31-35; `docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md:1042-1072`).
- Shared worktree/ref topology changes and shared environment mutation remain single-owner operations (`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:91-113`; resource policy v4 `:62-65`).
- No simultaneous heavy local/FFmpeg/model executions without new accepted measurement/lease (resource policy v4 `:40-46`).
- Owner scope, provider/media/model/production boundaries and canonical-main restrictions remain intact; process efficiency does not widen product authority (`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:3-9`; AGENTS.md §§14, 17, 28, 33-36).
- Shared contracts need explicit deltas and consumer/test impact; no silent branch-local global interpretation (`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:133-155`).
- Ordinary verification, source/temporal correctness and secret/Git safety are required; formal reviewer/certifier waves are deferred (`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:21-33`).

## Open questions / blockers

- Fresh live remote state, current S0/S1 completion, and primary-repository local-only worktrees remain `NOT_OBSERVED` in the survey (`lanes/authority_handoff.md`, “PENDING / NOT_OBSERVED”); the one admin pass must resolve these before claiming synchronized readiness.
- Which exact current capability packet(s) are owner-authorized and READY at the selected current base remains for scheduler adjudication. The candidate DAG is explicitly a hypothesis, not dispatch authority (`lanes/portfolio_dag.md`, “Candidate capability roots”).
- Root-O's direct-service authorization defect, test-delta status and task-specific runtime constraint remain unresolved in cited handoffs (`lanes/root_o_state.md`, “PENDING / NOT_OBSERVED”). This is a real task boundary, not a reason to block unrelated authorized work.
- Whether the controlling owner still requires independent ChatGPT confirmation of S0/S1 is not resolved by this challenge. If required, restrict it to concrete bootstrap invariants and avoid a broad repeated review.

## Handoff

- `STATUS=COMPLETE_READ_ONLY`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (no commit)
- `CHANGED_PATHS=.orchestration/surveys/remaining-work-portfolio-v1/codex/challenges/serialization_bureaucracy.md` (sole intended write)
- `CONTRACT_SHARED_SURFACE_DELTA=NONE`
- `TESTS=NOT_RUN`
- `FINDINGS=Do one real sync/inventory; avoid fixed four-root gate, duplicate reviews, ceremony-only artifacts and portfolio-wide serialization; keep true topology/environment/heavy-resource/authority constraints.`
