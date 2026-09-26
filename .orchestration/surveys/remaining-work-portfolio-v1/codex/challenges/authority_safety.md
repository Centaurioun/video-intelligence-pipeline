# Authority and safety challenge — first-wave Codex survey

- `PORTFOLIO_ID=remaining-work-portfolio-v1`
- `GOAL_ID=codex-remaining-work-survey-v1`
- `CHALLENGE_ID=authority_safety`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986` (report-only write; no commit)
- `STATUS=COMPLETE_READ_ONLY`
- `SCOPE=first-wave Codex lane reports only; independent ChatGPT survey not inspected`

## Challenge outcome

**No direct recommendation was found that authorizes protected/archive-media access, provider/cloud activity, model acquisition, production export, Gate promotion, or canonical-main integration.** The reports repeatedly mark these as prohibited, owner-gated, or not observed. The corrections below address places where candidate wording could still be read as execution-ready or broadened beyond evidence.

## Findings and corrections

### F1 — Gate-0 candidate A is not shown READY; narrow authorization and remaining work need reconciliation

- `portfolio_dag.md:40` calls A an “already-authorized” T00–T11 implementation and says it “can be an initial root if the authorization/base match remains current.”
- `gate0.md:32-37, 42, 56-60` says T00–T11 is already recorded complete at `M3_SYNTHETIC_READY`, no remaining implementation card is identified, Pilot 1 is not activated, and no Gate-0 shard is currently READY absent owner activation/authority.
- Current `AGENTS.md:45-53` authorizes the narrowly specified v1.1.1 erratum and plan-bounded local/synthetic T00–T11 implementation, tests, fixtures, schemas, verifier wiring, config/lockfile, and receipt; it expressly excludes real archive, model download, provider/cloud, and later Gates. `03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md:171-189` states the broader process does not itself grant the listed activities.

**Correction:** Do not label A a READY root or imply the completed T00–T11 package is still generally outstanding. Treat the AGENTS authorization as a narrow, explicit exception that could govern only a concrete erratum-bounded Goal with exact plan/base/path ownership. The terminal Issue #14 evidence creates a scope question for the integrator: identify the specific unresolved erratum implementation gap or omit A; do not reopen the full synthetic package by default. This resolves the wording without treating the narrow authorization as permission for Pilot 1 or real execution.

### F2 — “Developer-local” must not become an implicit media permission

- `portfolio_dag.md:42, 62, 79` lists “synthetic/developer-local authorized samples” as a possible multi-source scope, while separately saying the scope and any real-source continuation remain pending and protected/archive media is excluded.
- `semantic_index.md:90-104` describes lifecycle work that can use synthetic fixtures independently, but says real-media evaluation requires explicit authorization; its candidate runtime slice is explicitly “already-present” and bars model downloads/provider use.
- `vip_fvs.md:35-37, 45-57, 61-72` establishes that the prior exact-source preview authorization expired and historical success does not authorize a rerun. It also states no current authorization for a new local-real run was found.
- `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md:171-189`; `docs/portfolio/portfolio-v1/resource-policy-v4.yaml:74-81` exclude protected/archive access and provider/model activity; routine package-registry network is limited to development prerequisites.

**Correction:** For any candidate packet, default “multi-source” and evaluation fixtures to synthetic data. If a future Goal proposes any real local source, require a distinct, current authorization bound to source identity/hash, exact stages/output/limits/policy, and attempt; do not infer permission from “developer-local,” prior preview receipts, model presence, or ordinary BUILD/ENABLE authority. No current candidate should name an already-present model as authorization to run it.

### F3 — Editorial “local-real” follow-on is owner-gated, not a current execution lane

- `editorial_pipeline.md:43-47, 57-60` separates synthetic and local-real evidence, recommends reconciliation and human-authority design before any local-real editorial evaluation, and says renderer implementation/production execution are not authorized; production export requires separate approval.
- `vip_fvs.md:36-39, 49, 53-57` documents expired preview authority, no fresh authorization, and visual/audio observation as `NOT_OBSERVED`.
- `gate3.md:36-55` marks protected/archive editing/export, production QC/render/export, and Gate promotion unobserved/unauthorized; Gate-3 continuation is parked for owner direction.

**Correction:** Keep D’s currently actionable acceptance synthetic-only (including CFR/VFR fixtures and non-production test artifacts). Phrase local-real evaluation, visual/audio QC, renderer implementation against real sources, or any repeat preview as a later owner-authorized option, not as part of the default D milestone. An editorial `ACCEPT`, technical preview, visual observation, and audio observation must remain distinct evidence claims.

### F4 — Max-one resource cap is execution concurrency, not new authorization

- `portfolio_dag.md:34, 55, 75` and `gate1.md:73` correctly state heavy local/model/FFmpeg execution is max one absent a new accepted measurement; `gate2.md:37, 62` and `vip_fvs.md:71-72` repeat this boundary.
- `resource-policy-v4.yaml:44-58` defines heavy execution constraints; `:74-89` separately disallows provider/model activity and checkpoint downloads.

**Correction:** Preserve the max-one cap for any authorized workload, but do not interpret a free slot, lease, or accepted measurement as authorization for model/media execution, archive-scale work, cloud egress, or production render. Separate resource scheduling from scope/authority checks in any final DAG.

### F5 — Evidence and temporal-domain limits are consistently preserved; require assertion-bound acceptance

- `authority_handoff.md:50-57` identifies source-authorization and temporal/revision surfaces as shared, and records the repository invariant that semantic timestamps are nonbinding, source media immutable, and evidence classes assertion-level.
- `portfolio_dag.md:33, 43, 76` preserves provenance, typed intervals, PTS/timebase authority and candidate-only status; `semantic_index.md:5, 90-93` explicitly keeps semantic hits `MATCHED` until measured source-native refinement; `gate3.md:30, 37, 53` separates bounded preview from visual/audio observation and production claims.
- `AGENTS.md:23-36` gives the authoritative five evidence classes, prohibits fabricated frame-accurate times, preserves source media, and requires provenance/policy identity.

**Correction:** Retain this distinction in final Goal acceptance: matching/retrieval is `MATCHED`; technical source-coordinate refinement is `MEASURED`; visual/audio claims require corresponding observation; `NOT_OBSERVED` remains a status. No synthetic test, semantic timestamp, receipt, or non-production render should be described as frame-accurate editorial correctness or production readiness.

### F6 — Canonical-main integration boundary is correctly stated

- `portfolio_dag.md:24-25, 70, 74` says roots do not integrate canonical `main`, accepted bounded preview is not promotion/production/provider authority, and base/policy/ownership must be frozen before dispatch.
- `authority_handoff.md:39, 46, 62-63` warns that merge ancestry is not semantic completion and distinguishes integration, disposition, verification, promotion, and new-media/provider authorization.
- `AGENTS.md:73-86` makes the main agent the sole integrator and requires separate owner authority for canonical-main integration.

**Correction:** Continue to report execution-branch work and canonical-main observation separately. No candidate recommendation in these reports supplies canonical-main merge or Gate-promotion authority.

## Open questions for portfolio integration

1. What exact, still-open v1.1.1 erratum requirement (if any) remains after the terminal Gate-0 receipt, and which frozen plan/base authorizes that scope? If none is identified, should A be omitted as already complete?
2. Does every proposed “multi-source” or local-runtime Goal default to synthetic fixtures, with any real local input deferred until a fresh source-bound authorization exists?
3. Should D’s first acceptance be explicitly synthetic-only, with local-real QC/preview and visual/audio claims split into a later owner-authorized milestone?
4. Are resource leases/caps documented separately from permissions so a future portfolio cannot treat available capacity as authority to run a model, access media, or render output?
5. What concrete, candidate-bound evidence will be required for each evidence class and time-coordinate domain in acceptance criteria?

## Handoff

- `STATUS=COMPLETE_READ_ONLY`
- `BASE_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `HEAD_SHA=72c71b7474968fa2dc88ecf9145489226a4cc986`
- `CHANGED_PATHS=.orchestration/surveys/remaining-work-portfolio-v1/codex/challenges/authority_safety.md`
- `FINDINGS=F1 Gate-0 readiness/scope needs reconciliation; F2 developer-local is not authorization; F3 local-real editorial follow-on owner-gated; F4 resource cap does not grant authority; F5 evidence/time-domain safeguards retained; F6 canonical-main boundary retained`
- `BLOCKER=NONE_FOR_READ_ONLY_CHALLENGE`
