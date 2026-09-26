# Gate-3 editing/QC survey

- **Portfolio / Goal:** `remaining-work-portfolio-v1` / `codex-remaining-work-survey-v1`
- **Lane:** `gate3`
- **Survey base and head:** `72c71b7474968fa2dc88ecf9145489226a4cc986` (read-only survey plus this memo only)
- **Worktree/branch:** `/Users/yusuf/.codex/worktrees/remaining-work-survey-codex-v1/video-intelligence-pipeline`, `planning/remaining-work-survey-codex-v1`
- **Question:** What Gate-3 editing/QC capability and evidence exist; what Gate-3-related work may be eligible for a future Goal; what remains dependent, shared-contract-sensitive, or outside current authority?
- **Disposition:** Survey only. No runtime/test execution and no product changes.

## Inspected refs and files

- Local lane checkout HEAD `72c71b7474968fa2dc88ecf9145489226a4cc986`; clean before survey. This is the assigned exact base, not a claim about current `origin/main`.
- `docs/INDEX.md` (reading order and evidence/authority distinctions).
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` §§0, 0A, Gate 3, and immediate next actions.
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` Gate-3 state and per-Gate sequencing.
- `docs/audits/2026-09-15-gate3-functional-prototype-completion-reconciliation.md` (accepted historical Gate-3 synthetic prototype facts and limitations).
- `docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md` (later local-real preview integration disposition and boundaries).
- `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/ledger.md` (integration surface, suite records, known verifier qualification).
- Relevant current code/test surfaces enumerated by targeted `rg --files`: `src/gate3/functional_prototype.py`, `src/gate3/{editorial,plan,render_adapter,qc,verify,receipt}.py`, `src/vip_fvs/{editorial_plan,local_preview,real_preview_qc,real_preview_verifier,real_preview_receipt,real_receipt,cli}.py`, `tests/gate3/test_fvs_synthetic.py`, and `tests/vip_fvs/{integration,unit,adversarial}/`. These were path-inventoried, not individually executed or fully audited.
- `docs/portfolio/portfolio-v1/resource-policy-v4.yaml` (current execution resource and authority guardrails).

## Findings

### VERIFIED (repository-recorded evidence; not rerun in this survey)

- **Historical Gate-3 synthetic prototype:** independent disposition is `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`, functional code SHA `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`, evidence head `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`; corrected documentation preservation tip `d02186627ddb48113b79ddd97022dfc5062200bf`. Sources: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` Gate 3 section; `docs/audits/2026-09-15-gate3-functional-prototype-completion-reconciliation.md` §§2–4.
- The accepted prototype's recorded evidence includes actual decodable synthetic H.264 output, measured temporal/VFR behavior, mapping/reverse mapping, in-chain verifier and technical QC with fail-closed byte-flip control, and chain-scoped receipt behavior. Recorded suite evidence includes 888 tests and 97 modules for the functional run. This is historical run evidence, not a fresh run here. Source: `docs/audits/2026-09-15-gate3-functional-prototype-completion-reconciliation.md` §4.
- Historical prototype limitations F-1 through F-5 and F-7 remain documented/non-repaired; F-6 was documentation-only and corrected at `d021866…`. In particular, verifier failure does not control one harness exit path, produced MP4 is not semantically bound into the mapping/QC chain, QC labels include self-declared PASS values, lease timing is not credible wall-clock measurement, and a fail-closed render precheck has an inclusive/cross-product implementation. Source: same audit §6. These are not authorization to reopen repair.
- **Later FVS integration:** canonical reconciliation records `REAL_SOURCE_FVS_MAINLINE_INTEGRATION=VERIFIED_SUCCESS`, including local REAL semantic retrieval, source-native measured refinement, explicit human ACCEPT and REAL plan lineage, local REAL non-production preview, verifier PASS, TechnicalQC PASS, authoritative receipt revalidation PASS, and source immutability. Mainline ledger records focused FVS 265 passed and Gate-0/Gate-3 180 passed at that integration event; not rerun for this survey. Sources: `docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md`; `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/ledger.md`.
- The bounded preview's recorded source interval is `[35110,35120)` at timebase `1/600`, stream 0, with verifier/QC/receipt PASS; production and export eligibility are false. The human ACCEPT belongs to the preceding acceptance record; the preview does not imply visual/audio observation. `provider/network/model` is recorded as NO_OBSERVED only, not OS-level egress proof. Current handoff §0A and the remediation v4 evidence are the governing detailed provenance.
- Current maturity remains `M1_CONTRACTED`; `M3_SYNTHETIC_READY` is evidence-supported but promotion is `OWNER_RULING_PENDING`. Gate-3 is `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION` / `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`. Source: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` Gate 3 section and `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` §Gate 3.

### PENDING / NOT_OBSERVED

- No fresh Gate-3 prototype or FVS test run was performed in this survey; cited pass counts are historical run records.
- Protected/archive-media editing/export, Gate-3 real-media validation under the historical Gate, production QC/render/export, archive-wide quality/reliability, and Gate promotion are `NOT_OBSERVED` and unauthorized.
- Visual and audio observation for the bounded preview is `NOT_OBSERVED`; no claim of OS/process-level egress denial exists.
- Runtime behavior of the enumerated code on this survey checkout and any changes after the cited integration evidence are `NOT_OBSERVED` by execution.
- No Gate-3-specific open Problem ID was found in the inspected handoff, reconciliation, and run ledger. F-1…F-7 are limitation labels, not durable Problem IDs. The v4 FVS incident/remediation lineage is closed at its recorded terminal state, not an open Gate-3 task.

### Stale or superseded evidence

- Earlier claims that no Gate-3 implementation exists are superseded by the accepted prototype and its independent reconciliation.
- The earlier `G3_PLAN_NEEDS_WORK` remediation frontier and frozen plan SHA `7d39003b87b908704b3da5422f01761850c809ac` / blob `c2f9d937a2cdbd7375871f02c88b3cb3c8e52608` are historical. `G3_PLAN_EXECUTION_SHA` remains deliberately `NOT BOUND`; the plan verdict is not Gate promotion.
- The 2026-09-15 prototype is a separate historical synthetic Gate-3 epoch. The later real-source FVS integration is newer evidence and should be used for its bounded FVS claim, but it does not amend Gate-3 maturity or authorize a Gate-3 real-media campaign.
- v1/v2 preview failures and stale authorizations are historical diagnostic evidence; v4 is the terminal bounded attempt according to the mainline reconciliation and run index.

## Remaining-work, contract, and scheduling implications

- **Fact:** There is no currently authorized Gate-3 continuation. The handoff explicitly prohibits further Gate-3 audit/repair or functional expansion, M3 promotion, and protected/real media. New movement requires explicit owner direction. Do not create a Gate-3 implementation Goal from this survey alone.
- **Inference:** If the owner later directs a new Gate-3 task, it must first name the intended outcome and authority boundary (for example, whether this is synthetic prototype hardening, a bounded local-real preview capability, or a maturity/promotion decision). Historical F-1…F-5 items are not automatically eligible backlog because the owner deferred hardening and the functional finish line is closed.
- **Recommendation:** Treat reusable editing/QC primitives already integrated in `src/gate3/**` and `src/vip_fvs/**` as existing capability evidence. For any future local/synthetic Goal, first compare requested behavior with current APIs/tests to avoid duplicate implementation. Keep such work distinct from Gate promotion and from actual production readiness.
- **Shared contracts/dependencies:** likely sensitive surfaces for any future change include canonical temporal/evidence/provenance contracts, schemas under `schemas/vip_fvs/**`, real-plan/review-bundle/receipt schemas, CLI/output contracts, and the verifier/QC/receipt handoff. This is an inference from the integrated source/test surface, not an approved change list. Freeze these surfaces or record an explicit contract delta before parallel writers. FFmpeg/heavy local execution remains serialized/max one without a new accepted measurement (`resource-policy-v4.yaml`).
- **Parallelism:** bounded code/test work could be split only after explicit owner authorization and stable exclusive path ownership (e.g. one isolated schema/receipt task and one disjoint test/documentation task). Any cross-cutting QC/receipt/temporal work is contract-coupled and should be one writer or explicitly sequenced. Actual preview/render runs should not parallelize under the current heavy-execution limit.
- **Candidate-Goal implication:** Gate-3-specific candidate now: `NONE / PARKED`. If portfolio needs an immediately eligible product candidate, consider other READY work outside Gate 3; this lane does not rank those candidates. A future Gate-3 Goal needs an owner direction and a new, bounded authorization packet; it must exclude protected/archive media, providers/cloud/models, production export, and unapproved maturity promotion unless authority is separately revised.

## Boundaries

No provider/cloud/model requests or downloads, no protected/archive media, no real-media execution, no production render/export, no Gate promotion, and no product edits were performed. The later FVS real-local preview record is cited only as prior evidence; this survey did not access its media or reproduce the run.

## Open questions for portfolio owner

1. Is any Gate-3 work intended in the current portfolio despite the explicit parked/stop state? If yes, what exact outcome and new authorization supersede the stop rule?
2. Is the intended subject the historical Gate-3 synthetic prototype, the newer FVS local-real non-production preview path, or a maturity/promotion decision? These have different evidence and authorization.
3. Should any limitation F-1…F-5 be re-opened as a named durable Problem under a new owner-directed Goal, or remain deferred?
4. What exact evidence would be sufficient for the requested outcome while preserving the current bans on protected/archive media and production export?

## Handoff pointer

- **Changed path:** `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/gate3.md` only.
- **Base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- **Head:** pending; memo is uncommitted, no commit created.
- **Contract/shared-surface delta:** none; survey-only.
- **Tests:** none run (survey task).
- **Open Problems:** none identified by durable ID; see limitation-label qualification above.
- **Blocker:** Gate-3 work remains explicitly parked; any implementation continuation requires new owner direction/authorization.
