# Gate 3 Coordinator State

I AM THE GATE-3 COORDINATOR.
I MAY COORDINATE ONLY GATE 3 — EDITING / QC.
I MAY READ ALL PROJECT AUTHORITY.
I MAY NOT WIDEN GATE 3, ALTER SHARED CONTRACTS UNILATERALLY, PROMOTE ANOTHER GATE, OR MERGE DIRECTLY TO CANONICAL MAIN.

## Gate-3 functional epoch — accepted, stopped at the owner functional finish line

- Disposition: `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`
- Remotely-preserved functional code SHA: `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`
- Historical accepted evidence head: `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (docs-only commit over the functional code SHA; preserved as historical evidence, not rewritten)
- Corrected docs preservation tip: `d02186627ddb48113b79ddd97022dfc5062200bf`
- Independent acceptance audit ref/SHA: `audit/gate3-functional-acceptance-reconciliation-20260915` @ `8f4b6afb6f0f4d4d605ca7354f00320edd732f60`
- Functional remote ref: `origin/experiment/gate3-functional-prototype-v1` @ `d02186627ddb48113b79ddd97022dfc5062200bf`
- Functional branch / worktree: `experiment/gate3-functional-prototype-v1` at `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`
- Functional base / frozen candidate: `d36765212ecb34e0aa7565998b47969a2253d67e`
- Functional development: `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`
- Historical security state (unchanged, not reopened): `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`
- Deferred hardening (unchanged): `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION`
- Production: `NOT_READY` / `NOT_CLAIMED`
- Protected/archive media: `NOT_OBSERVED` / `NOT_AUTHORIZED`
- Real-media validation: `NOT_OBSERVED`
- Provider/cloud/model work: `NOT_AUTHORIZED` / `NOT_EXECUTED`
- Current maturity: `M1_CONTRACTED`
- Evidence-supported maturity observation: `M3_SYNTHETIC_READY = EVIDENCE_SUPPORTED` (observation only, not a promotion)
- Promotion state: `OWNER_RULING_PENDING`
- Maturity self-promotion: NONE. Gate promotion: NONE. This record promotes no gate and no maturity level.
- Claimability at the functional code SHA: authoritative receipt `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []`; the chain-scoped receipt remains suite-axis blocked (`SUITE_COMPLETENESS_NOT_DERIVED`) by design. Attribution lives in the acceptance audit ledger and the functional handoff, not in this state file.
- Remote preservation now observed: the functional lineage (`d367652…` → `1eddef9…` → `dadbcfc…` → `d021866…`) is remotely reachable from `origin/experiment/gate3-functional-prototype-v1`; the acceptance audit from `origin/audit/gate3-functional-acceptance-reconciliation-20260915`. Neither is merged into canonical `main`.

## Frozen temporal invariants (unchanged; not reopened)

- Intervals are half-open `[start, end)`.
- No seconds × nominal FPS arithmetic for exact/VFR frame positions.
- Exact edit boundaries require measured source-native PTS/timebase evidence.
- Measurement-first / render-second; source media immutable; separate independent verifier; technical and editorial QC remain distinct.
- T1–T11 remain unchanged: half-open interval/tail rule; 0-based retained presentation-order `source_frame` with duplicates retained; first PTS >= requested start and first PTS > requested end; exact rational arithmetic with round-half-even display only; duration = end − start with last-frame extent separate; typed precision-token domains; measured-span-primary VFR classification; DTS evidence with B-frames or PTS != DTS; no refinement across a PTS discontinuity; T10 sampled round-trip exactness/quantization; exact-rational integer timeline ticks.
- Semantic/model timestamps remain candidates only and never establish frame-accurate cuts.

## Recorded non-blocking residuals (recorded, NOT repaired)

- `F-1` Harness exit gate does not consume the verifier verdict (`functional_prototype.py:577-578`).
- `F-2` The decodable output media is produced and digest-staged but not semantically bound to the mapping/QC chain (envelope-bound mapping).
- `F-3` Self-declared QC check labels (`functional_prototype.py:423,425`).
- `F-4` Chain-lease `observed_wall_clock_seconds` is implausible (~6e-05 s; non-null, so substance checks pass).
- `F-5` `render_adapter.py:328-337` contradiction precheck is inclusive and iterates a per-segment cross-product (fail-closed; unreachable on the honest path).
- `F-6` `CORRECTED_IN_THIS_EPOCH` — the handoff §3 plan-citation range and the §6 receipt-command HEAD-binding/digest-stability wording are corrected by the docs-only tip `d021866…`; the first-pass "missing `3716a3e3`" finding was withdrawn (it is the handoff-run `verifier_report_digest`, distinct from `container_measurement_digest` `86dd06c5…`). The `dde6045` commit-message nit is historical metadata and is not rewritten.
- `F-7` No local owner "functional-prototype completion brief" exists; the governing finish line used is the execution contract + handoff.
- Status: none of `F-1`–`F-5` or `F-7` is a deferred security/authority finding; none is repaired here, and none blocks the local synthetic Gate-3 functional prototype end-to-end at the functional code SHA.

## Next Gate-3 frontier

- `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION`
- The next Gate-3 action must NOT be another audit or repair campaign. No new audit wave, no recertification wave, and no repair epoch is authorized by this state.
- Repair of `F-1`–`F-5`/`F-7`, any maturity ruling, and any Gate-3 reopening each require a separate, explicit owner authorization.

## Preserved controller state (unchanged)

- Original portfolio authority anchor: `2d9981c1de62b77df6b095aadbc72439a86356a3`
- Historical GATE_EXECUTION_BASE_SHA: `2d9981c1de62b77df6b095aadbc72439a86356a3`
- DeepSeek executor-amendment authority observed at activation planning: `3711aec7c31c69513d564dc5a0e50bb8332591b3`
- Prior repair/certification authority base: `50fa58344c77188cb240b77e49a7c974c6a5b2cc`
- Controller branch: `controller/gate3/portfolio-v1`
- Permanent Gate-3 worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-gate3`
- Evidence state: `NOT_OBSERVED` for protected-media editing/export or production QC.
- Preferred active writer executor: `DEEPSEEK_HARNESS`
- Executor exclusivity: one active same-Gate writer controller. Codex/ChatGPT may perform separately authorized read/admin verification but may not write the same Gate-3 branch/worktree concurrently with Harness.
- Executor transition alone does not authorize protected-media editing/export, production promotion, provider/cloud inference, or model changes/downloads.
- Harness controller profile: canonical `origin/main:docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`
- Resource policy: canonical `origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml`
- Durable Goal semantics: advance Gate 3 only through synthetic/reversible, authorized, dependency-safe temporal/edit/QC preparation; park when upstream evidence or protected-media authority is required.
- Approved architecture baseline: `36f5002028bd06481c184e64cbf318ceaa9bbfbc` — architecture approved by the human owner, incorporating the G3-WP1R independent ingress certification and 23 owner decisions. Architecture approval only: it is NOT Gate promotion, protected-media authorization, production-editing authorization, provider/cloud authorization, or authorization to write canonical main.
- Historical (preserved, not rewritten): `docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md`.
- Approved Gate-3 design: `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` (`G3-DESIGN-v1`) plus owner resolutions; T1–T11 remain frozen.
- Final cross-audit reconciliation: `79b8b5262d0aeee26944e651832eac31c7457765` with disposition `COMBINE_COMPATIBLE`.
- Owner checkpoint: SATISFIED on 2026-09-14. The owner explicitly authorized the selected-candidate orchestration design and its implementation package.
- Selected implementation base: `b8af3378da7c9b84a07573f5c71ca03ae86f1087` (Candidate A implementation SHA; not its documentation-only freeze commit).
- Selected branch to create at execution: `experiment/gate3-selected-candidate-v1`.
- Selected-candidate execution authorization: `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md`.
- Selected-candidate execution contract: `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`.
- Selected-candidate orchestration design: `docs/superpowers/specs/2026-09-14-gate3-selected-candidate-orchestration-design.md`.
- Selected-candidate implementation plan: `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-implementation.md`.
- Selected-candidate runtime plan: `docs/superpowers/plans/2026-09-14-gate3-selected-candidate-runtime-certification.md`.
- Parent Harness role: controller/scheduler/integrator/verifier. Delegate substantial bounded work when safe; do not centralize merely because the model has a large context window.
- Child writer rule: exclusive file ownership or isolated temporary child worktree; root alone integrates accepted selected-candidate work.
- Review rule: fresh exact-SHA reviewers; no child self-report is acceptance.
- Static certification rule: at least three independent certifier surfaces from one frozen integrated SHA before runtime handoff.
- Runtime rule: RT-01–RT-04 are conditionally authorized only after static repair/certification. Runtime uses a fresh certification root. The runtime root may not patch failures.
- Maturity ceiling under current authorization: `M3_SYNTHETIC_READY`; no maturity change is implied by implementation authorization, and `M4_OUTCOME_GATED_READY` plus real/protected-media Gate-3 execution remain unavailable until separately authorized.
- Shared contract binding: `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- Forbidden without later explicit authorization: protected/archive media editing/export, production promotion, provider/cloud inference, model changes/downloads, destructive Git operations, force push, hard reset, `git clean`, canonical-main writes by the Gate-3 execution root, and silent Gate/T1–T11 redesign.
