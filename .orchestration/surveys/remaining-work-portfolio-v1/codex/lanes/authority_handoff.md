# Authority and mutable handoff survey

## Question

What current authority and remaining-work assumptions should govern the survey, and which handoff claims are stale relative to the checked-out mainline?

## Exact refs/files inspected

- Checkout: branch `planning/remaining-work-survey-codex-v1`, HEAD `72c71b7474968fa2dc88ecf9145489226a4cc986`; HEAD is a merge of `d3b477db97541d7cd2775e7c42381eb4875de519` and `2a0b8782e08d895e0d0d3dc8f7c766df0f29ca83` (2026-09-25 17:05 +03).
- Locally recorded refs at inspection: `main`, `origin/main`, `origin/HEAD` all point to `72c71b74`; this is a local ref observation, not a fresh remote fetch.
- Worktree was clean before this report. No Git state was changed.
- `AGENTS.md`; `docs/INDEX.md`; `docs/project/00_PROJECT_CHARTER.md`; top current overlays and relevant current-state sections in `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`; top current overlay of `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`; `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` §§1–17, 19–30.
- Direct current references checked: `docs/architecture/{THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md,SUBAGENT_LANE_PROTOCOL.md,REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md,MAIN_AGENT_SYNC_PROTOCOL.md}`, `docs/portfolio/portfolio-v1/resource-policy-v4.yaml`, `docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md`, `docs/superpowers/specs/2026-09-23-execution-portfolio-rejected-alternatives.md` identified by the bootstrap; the handoff explicitly says read these before substantive execution, but they were not fully surveyed here.
- Fresh mainline artifacts: `docs/superpowers/plans/2026-09-25-root-g-real-source-temporal-revision-closure-implementation-plan.md`, `docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md`; HEAD stat shows Root G/H plan/spec and implementation/test changes, including `src/vip_fvs/real_plan.py`, `src/vip_fvs/real_source_service.py`, `scripts/verify-workspace.sh`, and relevant tests.
- `git log -8`, `git show --stat HEAD`, local `git branch -r` were used for ref/change-surface observations. No remote activity performed.

## VERIFIED facts

- **Fact — current ordinary-development process authority:** the 2026-09-24 Execution Portfolio overlay in `01_CURRENT_STATE_AND_HANDOFF.md` §0 and `02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` §0 supersedes older process/topology/review-loop guidance. Current principles include dependency-safe execution-first parallelism, isolated branches/worktrees, rolling frontier, no routine reviewer/certifier swarms, and no automatic canonical-main integration.
- **Fact — current product boundaries:** process promotion does not itself authorize protected/archive-media execution, provider/cloud activity, new model downloads, production render/export, Gate promotion, destructive Git cleanup, or canonical-main mutation. Gate-0 Rev18 authority stays narrower (AGENTS.md §14; 03 §5; 01 §0).
- **Fact — Gate/product evidence is explicitly bounded:** 01 §0 superseding overlays record local/synthetic FVS and bounded local real-source non-production preview evidence, but not archive-wide quality, production readiness, protected-media execution, Gate promotion, or OS-level egress proof. Semantic times remain candidate-only; source-native PTS/timebase is binding for temporal refinement.
- **Fact — bootstrapping sequence in handoff:** S0 local/remote synchronization and local-only state inventory, then S1 non-implementation portfolio/worktree bootstrap, then independent verification, then substantive roots (01 §0; 03 §§19, 29). The handoff says no substantive product Codex Goal had started as of its 2026-09-24 update (01 §0; 03 title/date and §§1–2).
- **Fact — new checked-out mainline work postdates that handoff:** HEAD is dated 2026-09-25 and merges Root G/H. It adds temporal/revision-closure and workspace-source-authorization specs/plans and source/tests/verifier changes. Therefore the 9/24 statement that no substantive product Goal had started is superseded by observed repository history. This does not by itself establish completion/acceptance of all broader candidate blocks.
- **Fact — locally recorded remote refs:** `origin/main` currently recorded at this checkout matches HEAD, and there are numerous retained execution/planning/controller refs. Without fetch these refs may be stale; branch names/SHAs alone do not prove live remote status.

## PENDING / NOT_OBSERVED

- **Not observed:** a current S0 completion report, preservation-tag verification, fresh GitHub/remote branch surface, inventory of the primary repo's local-only branches/worktrees, or a current S1 manifest/task-packet verification. Search of visible `.orchestration/` showed only the maintenance preservation ledger, no portfolio bootstrap artifacts.
- **Not observed:** whether Root G/H have terminal accepted dispositions, what exact Goal IDs/root task packets govern them, and their complete verification evidence. The merge proves integration into this HEAD, not full owner acceptance/certification.
- **Not observed:** current active Problems or authoritative Problem IDs. Visible `.orchestration/` contains no Problem Catalog for this Goal; do not invent IDs. Historical run ledgers may contain their own local issue labels, not necessarily current open Problems.
- **Not observed:** fresh remote advancement beyond locally recorded `origin/main`; no fetch was performed by this lane.
- **Not observed:** which of the old A–D candidate workstreams, if any, remain independent after Root G/H and other intervening mainline integrations.

## Stale / superseded / confusion risks

- **Stale:** `01_CURRENT_STATE_AND_HANDOFF.md` header still says last reconciled 2026-09-22, and its 2026-09-24 overlay describes bootstrap as still pre-substantive. Later HEAD merges Root G/H (2026-09-25); mutable handoff has not reconciled these events.
- **Stale:** 03 is dated 2026-09-24 and calls itself the bootstrap handoff before implementation. It remains valid as process/authority guidance where consistent with newer authority, but its status/sequence statements cannot establish current execution state.
- **Superseded:** older sections of 01/02 prescribe four-Gate topology/DeepSeek defaults/older resource policy; their own 2026-09-24 overlay explicitly supersedes these for ordinary development. Do not revive them as current instructions.
- **Confusion risk:** the HEAD merge and the retained `origin/execution/...` refs can be mistaken for verified completion of all first-portfolio candidates or for current remote state. They establish only local checkout ancestry/ref values. A clean merge is not semantic completion evidence.
- **Confusion risk:** historical readiness and accepted local pilot/preview language in 01 must not be upgraded into production, archive-wide, Gate-promotion, or protected-media claims.

## Remaining-work implications

- **Inference:** the old four initial hypotheses (Rev18 Gate-0, semantic core, multi-source path, editorial pipeline) must be revalidated against HEAD. Root G/H work likely closes specific temporal/revision and workspace-verifier/source-authorization gaps within the editorial/authority surfaces, so assigning those same scopes anew risks duplication/overlap.
- **Recommendation:** treat old A–D as hypotheses only. Inventory HEAD, merged Root G/H changes, open branch candidates and accepted durable reports; identify actual outstanding executable capability gaps and dependencies before constructing Goals.
- **Recommendation:** distinguish implementation integration from owner-approved disposition, verification, later certification, Gate promotion, and new-media/provider authorization.

## Shared-contract implications

- **Fact:** Root G/H changed shared surfaces: source plan/revision authority and source authorization in `src/vip_fvs/real_plan.py`, `src/vip_fvs/real_source_service.py`, and `scripts/verify-workspace.sh`, plus related tests and specs/plans. These need to be treated as current interfaces on HEAD.
- **Recommendation:** before parallel roots, map consumers and freeze ownership for those files and adjacent provenance/temporal contracts; do not let a new root independently alter verifier authorization, temporal binding, or source identity semantics without explicit contract-delta handling.
- **Fact:** charter/AGENTS invariants continue to require provider neutrality, assertion-level evidence classes, nonbinding semantic timestamps, immutable source media, and provenance/run/artifact/model/policy identity.

## Dependency / parallelism implications

- **Inference:** continuation tasks may now be split along independent capability surfaces only after testing imports/shared-contract coupling; source authorization/verifier and temporal/revision closure intersect in real-source preparation and require explicit interface treatment.
- **Recommendation:** use current execution portfolio protocols and one portfolio owner; parallelize only disjoint ownership domains, account for heavy local execution max-1, serialize worktree/ref and shared-environment administration, and perform semantic conflict analysis before integration.
- **Blocker state:** no hard blocker observed by this read-only lane. Fresh remote/S0/S1 state is an unresolved prerequisite for claiming a newly synchronized/bootstrap-ready portfolio.

## Candidate Goal implications

- **Recommendation:** next candidate Goals should be derived from verified gaps after root G/H integration, not copied from 03 §12. Candidate labels should bind exact base/head, exclusive write paths, dependency edges, shared surfaces, authority, acceptance outcomes, and relevant Problems. Root G/H are already present in the observed base; avoid reissuing their completed-looking scopes absent evidence of a specific unresolved defect.
- **Recommendation:** if root O/portfolio continuation or empirical Gate program branches are under consideration, inspect their exact handoffs and dispositions at current SHAs before treating them as READY; branch existence is not authorization or acceptance.

## Open Problem IDs

- None found in inspected current handoff/index and visible `.orchestration/` state. **Status: NOT_OBSERVED**, not a claim that no Problems exist elsewhere.

## Recommended follow-up questions

1. What exact S0 report and local-state inventory, if any, supersede the 9/24 pending sequence?
2. What are the terminal Goal/root dispositions for Root G/H and the subsequent Root I–O work, with exact bases/heads, checks, open Problem IDs, and blockers?
3. Which candidate outcomes remain authorized and genuinely READY at current main after those merges, versus requiring a new owner decision?
4. What shared contracts/path owners should be frozen for the next portfolio, especially the workspace verifier/source-authorization and real-source temporal/revision surfaces?
