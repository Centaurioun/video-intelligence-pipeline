# Editorial pipeline capability survey

- Portfolio / Goal / lane: `remaining-work-portfolio-v1` / `codex-remaining-work-survey-v1` / `editorial_pipeline`
- Survey base and head: `72c71b7474968fa2dc88ecf9145489226a4cc986` (read-only survey; only this memo is written)
- Question: What editorial decision, measured refinement, edit-plan, render, and QC capability is evidenced in code/tests/receipts, and what remains before production use?
- Classification: `VERIFIED` below means repository code/test/receipt evidence was inspected at this base. `PENDING` / `NOT_OBSERVED` distinguishes absent validation or authority from a negative implementation claim. Recommendations and dependencies are explicitly labeled as inference.

## Inspected references

- `docs/INDEX.md`; `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (FVS and local-real pilot overlays).
- `docs/agent-runs/run-20260921-functional-vertical-slice-milestone/ledger.md`; `lanes/WHOLE_REREVIEW.md`; `docs/agent-runs/run-20260921-fvs-closure-v1/lanes/fvs_impl_isolated.md`.
- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/{ledger.md,editorial-acceptance-evidence.md,OWNER_AUTHORIZATION_REQUEST.md}`; `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md`.
- `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md` (frozen problem inputs) and `docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md` (process/design-only source-boundary context).
- `src/vip_fvs/{coordinator.py,editorial_plan.py,human_decision.py,real_plan.py,local_preview.py,real_preview_verifier.py,real_preview_qc.py,real_preview_receipt.py,real_receipt.py}`; `src/gate3/{editorial.py,plan.py,placement.py,render_adapter.py,qc.py,verify.py,receipt.py}`.
- `tests/vip_fvs/integration/{test_vertical_slice.py,test_editorial_resume.py,test_real_preview_cli.py,test_local_preview_real_tools_generated.py}`; `tests/vip_fvs/unit/{test_editorial_plan.py,test_human_decision.py,test_real_plan.py,test_real_plan_revision_binding.py}`; relevant Gate-3 tests under `tests/gate3/`.

## VERIFIED

- **Local/synthetic measured refinement and pipeline:** FVS integration tests specify CFR and nonuniform VFR synthetic recipes, preserve the recipe source digest, and assert semantic candidate coordinates stay `MATCHED`/non-binding while refinement uses integer measured source PTS and an explicit rational timebase (`tests/vip_fvs/integration/test_vertical_slice.py`). FVS closure lane records the follow-up implementation invoking `refinement_adapter`, persisting verifier report, deriving technical QC, and re-reading a Gate-3 run manifest (`fvs_impl_isolated.md`). The portfolio current-state overlay reports final bounded evidence of 42 FVS tests and labels the chain local/synthetic, not production.
- **Decision boundary:** `human_decision.py` persists a distinct human decision artifact tied to a sealed ReviewBundle; `test_editorial_resume.py` covers ACCEPT as plan-build eligible and REJECT/MODIFY as planless, preserving the bundle as awaiting decision. Gate-3 `EditorialDecision` refuses model/tool principals. `real_plan.py` projects only ACCEPT. Fixture/synthetic decisions are explicit and cannot act as real authority.
- **Edit plans:** Gate-3 `EditPlanRevision` checks byte-bound binding-eligible refinement, decision-to-refinement, source revision membership for REAL plans, pinned evidence digest, and placement overlap. It supports digest-bound revisions through `new_revision`; synthetic plans remain visibly scoped. `build_real_edit_plan` creates source/timeline mapping and real-plan records from sealed bundle + accepted decision; unit tests cover revision binding and round-trip behaviors (see refs above).
- **Rendering:** `gate3.render_adapter.SyntheticRenderAdapter` is a deterministic synthetic test harness. Admission validates synthetic placement/provenance, renders a synthetic artifact and hashes bytes actually written; its API rejects REAL/PRODUCTION-scoped plans and sets production eligibility false. FVS tests assert digest consistency and synthetic scope. `vip_fvs.local_preview` separately implements a local FFmpeg preview path with explicit authorization, output bounds, and verification/receipt/QC code; these are local non-production preview capabilities, not a selected production renderer.
- **Technical QC/receipts:** Gate-3 `QCReport` derives technical PASS from a verifier-produced attestation plus enumerated support records that are checked against named bytes, stream identity, source digest, and evidence identity. The local-real preview verifier/QC/receipt layers have dedicated tests and fail-closed checks. Synthetic FVS integration asserts persisted verifier/QC/manifest re-derivation and receipt readback.
- **Synthetic vs local-real evidence is distinct:** Synthetic FVS exercises source adapters and test fixtures, but its output is `LOCAL_SYNTHETIC_ONLY`, export-ineligible. The current-state overlay describes a one-file local-model pilot with 7/7 retrieved candidates binding-eligible after measured source-native refinement; semantic timestamps remained candidate evidence. This is a bounded local-real pilot, not archive-wide quality or production evidence.

## PENDING / NOT_OBSERVED

- No production renderer is selected or validated; no production render/export workflow is authorized by the current handoff. Synthetic render output is not playable/editable media by its own contract. Local FFmpeg preview is explicitly non-production and authorization-gated.
- Evidence-backed real human identity/authority is NOT_OBSERVED in Gate-3 (`EditorialDecision.principal_authority_evidence` returns `None`). A bare principal reference cannot confer export authority; `EditPlanRevision.export_eligible` consequently remains false absent the future authority capability.
- Human decision quality, real editorial accept/reject/modification behavior at scale, visual/audio QC, and human-in-the-loop usability are NOT_OBSERVED by synthetic tests. Technical QC PASS is not editorial QC PASS; `QCReport` explicitly blocks editorial scope.
- No broad real-media/VFR accuracy, multi-clip/timeline editorial evaluation, OTIO/Premiere round-trip, output playback/render quality, or archive-scale workflow result is established. The real pilot is bounded to one authorized developer-local file and does not upgrade Gate status.
- This survey did not execute tests or rendering. The listed runtime outcomes are those recorded in the inspected evidence, not a fresh rerun.

## Stale / superseded evidence

- The early FVS `WHOLE_REREVIEW.md` blocker says the coordinator fabricated downstream records instead of calling adapters. The later FVS closure lane and current-state overlay record implementation/follow-up and terminal FVS evidence; do not treat the early blocker as current without checking the exact frozen HEAD. Its early commit-level test count is historical.
- Earlier FVS milestone lane statuses that say focused tests unavailable are superseded by later closure/current-state evidence for the bounded integrated branch. Persistent-index tests still have historical collection limitations and are not evidence of a production pipeline defect.
- Root-G design records `D-PROV-1` and `D-REALPLAN-1` as inherited open Problem inputs/out-of-scope seams at design time. Code at this survey HEAD contains real-source service/plan code, and the present survey did not execute the Root-G implementation receipts; whether those Problems are closed by later Root-G work is therefore NOT_OBSERVED here. Do not assume design-time status is current.
- Root-H is a verifier/source-authorization design only; it does not establish editorial pipeline capability or authorize new product edits.

## Remaining-work / dependency / parallelism / candidate-Goal implications

- **Fact:** Synthetic end-to-end path, local-real preparation/decision/plan path, and local-real preview path are separate evidence tracks with different authority and artifact semantics.
- **Inference:** A coherent product milestone would first reconcile the Root-G temporal/revision Problem dispositions against exact implementation receipts, then define an owner-authorized human editorial authority capability and validate real decision -> plan revision binding. Production renderer selection/export should remain a later explicit authorization boundary.
- **Recommendation:** Keep independent work packages separate: (1) Root-G Problem/receipt reconciliation (read-only); (2) human principal authority product design/owner decision; (3) evaluation design for editorial decision and visual/audio QC; (4) renderer/timeline interchange requirements. The latter three depend on owner scope/authority and should not be conflated with synthetic FVS test completion. Renderer implementation and production execution are not authorized by this survey.
- **Shared contracts/dependencies:** Exact temporal domains and source-PTS authority; ReviewBundle/decision pins; Gate-3 plan revision lineage; source-to-timeline/rendered mapping; technical QC verifier support; receipt digest/readback. Changes to these shared surfaces should be sequenced after Root-G disposition and have one owning integration lane.
- **Candidate Goal implication:** This lane provides discovery evidence only. It does not recommend a production-readiness Goal claim. Candidate work may be framed as a bounded owner-authorized local-real editorial authority/QC evaluation after Problems and human authority semantics are resolved; production renderer/export requires separate explicit owner approval.

## Open Problem IDs

- `D-PROV-1` (including `.A` locator timebase, `.B` frame-vs-packet endpoint evidence, `.C` measured timebase publication ordering): frozen Root-G input. Current disposition at this survey HEAD: `NOT_OBSERVED`.
- `D-REALPLAN-1` (including `.A` exact decision/target revision equality and `.B` revision lineage/round-trip): frozen Root-G input. Current disposition at this survey HEAD: `NOT_OBSERVED`.
- No new Problem ID opened by this read-only survey.

## Follow-up questions

- What are the exact terminal Root-G receipts and accepted Problem dispositions for `D-PROV-1` and `D-REALPLAN-1` on the current execution branch?
- What owner-approved capability will provide verifiable human principal authority, and what is the separate authorization path for production export?
- Which real-media/editorial quality rubric, annotator protocol, and sample scope will be authorized before claims about editorial quality or visual/audio QC?
- Is production output intended to target a named NLE/timeline interchange contract, or is that decision deferred until after local-real evaluation?

## Compact handoff

- STATUS: `COMPLETE_READ_ONLY_SURVEY`
- BASE_SHA: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- HEAD_SHA: `72c71b7474968fa2dc88ecf9145489226a4cc986` (survey result is this one memo)
- Changed paths: `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/editorial_pipeline.md`
- Findings: synthetic/local-real editorial chain exists in bounded forms; production authority, renderer/export, broad editorial QC, and scale validation remain unobserved/not authorized.
- OPEN_PROBLEM_IDS: `D-PROV-1`, `D-REALPLAN-1` (disposition on this HEAD NOT_OBSERVED)
- BLOCKER: none for survey; outstanding product authority/evidence boundaries stated above.
- STATE_PATH: this memo
