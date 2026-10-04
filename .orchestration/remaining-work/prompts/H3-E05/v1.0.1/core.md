# H3-E05 — Frozen Core h3-e05-core-v1.0.1

This is the launch-stable H1-E task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved tool/model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The already-verified FVS chain is the regression baseline; generalize it without upgrading its non-production authority.

## Goal

Close the generalized local-first editorial pipeline with independent technical verification, explicit technical-versus-editorial evidence semantics, and a canonical digest-bound non-production receipt.

## Required deliverables

- Generalize real_preview_verifier.py to verify an E04 preview independently of the producer: rehash output/source/tool bytes, re-read sealed plan/authorization/review/decision artifacts, remeasure named source/output stream/timing evidence, and cross-bind every placement/refinement/source/decision/digest.
- For source verification, hash and probe the same private verified snapshot or equivalent mutation-protected byte source whose bytes consumed by ffprobe remain bound to the expected source digest. Do not establish technical MEASURED authority by separately opening a mutable external locator for digest and probe observations; a stable descriptor alone is insufficient when in-place mutation remains possible.
- Move generalized TechnicalQC ownership to real_preview_qc.py. Technical QC consumes only independent PreviewVerification and measured output facts; PASS is MEASURED technical evidence and never implies visual/editorial suitability.
- Preserve the explicit human ACCEPT decision(s) as EDITORIAL_INFERENCE evidence. Do not synthesize an 'editorial QC PASS' from technical checks. Visual suitability and audio observation remain NOT_OBSERVED unless a separately supplied human observation artifact exists.
- Version real_preview_receipt as needed for generalized multi-placement/multi-source previews. A successful receipt binds exact source revision/digest set, review bundle digest(s), human decision digest(s), plan/placement/mapping digest set, preview output digest/bytes, authorization digest/scope, verifier digest/attempt, technical-QC digest/attempt, and tool/config digests.
- Receipt success requires independent verifier PASS + technical QC PASS + resolved upstream lineage. It always records production_eligible=false/export_eligible=false and cannot contain production/export/promotion claims.
- Gate3 qc/verify/receipt shared logic may be generalized only where current product-layer closure exposes a real gap; preserve evidence classes and canonical-contract semantics.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-E04

Reconcile exact dependency heads at launch. A material consumed-contract/interface delta yields `DIRTY_BY_CONTRACT_DELTA`; do not silently bypass the predecessor or create a parallel truth model.

## Consumed contract fingerprints

- gate3_qc: `e9161a659625dea00fb2b2cb5d269c2cc56de5af`
- gate3_reconciliation: `a2e524da259598a8252185df41ea94e023947f80`
- real_source_fvs_reconciliation: `18f4817073e24a24661bdb8e8f49fb0c5fdf2d22`
- vip_fvs_preview_verifier: `da5145cc94ccc7186978151113680b210d1a0e67`
- vip_fvs_preview_qc: `9b42e82439318fbbe1a0372eba8d1793d33a5442`
- vip_fvs_preview_receipt: `846a5a9c065e50bf7a823bc795d3f180c260c260`
- locator_source_observation_semantics_v1: `8dcbaaff709457652c9bc46ccf627f3854ae4f66`

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/architecture/LOCATOR_SOURCE_OBSERVATION_SEMANTICS_V1.md#blob=8dcbaaff709457652c9bc46ccf627f3854ae4f66
- docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md#blob=ce96d0cead988a48fa3b3387fac029309f8baf62
- docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md
- docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md#blob=18f4817073e24a24661bdb8e8f49fb0c5fdf2d22
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- src/gate3/qc.py#blob=e9161a659625dea00fb2b2cb5d269c2cc56de5af
- src/gate3/verify.py#blob=9f46cec0e0c2f94a9997bcefea58c0672dce68b0
- src/gate3/receipt.py#blob=e009a25a49aed071c45be37f2e72b1b2a4af42e1
- src/vip_fvs/real_preview_verifier.py#blob=da5145cc94ccc7186978151113680b210d1a0e67
- src/vip_fvs/real_preview_qc.py#blob=9b42e82439318fbbe1a0372eba8d1793d33a5442
- src/vip_fvs/real_preview_receipt.py#blob=846a5a9c065e50bf7a823bc795d3f180c260c260
- H3-E03 and H3-E04 exact dependency heads at launch

## Exclusive write domain

- src/gate3/qc.py
- src/gate3/verify.py
- src/gate3/receipt.py
- src/vip_fvs/real_preview_verifier.py
- src/vip_fvs/real_preview_qc.py
- src/vip_fvs/real_preview_receipt.py
- tests/vip_fvs/adversarial/test_receipt_qc_fail_closed.py
- .orchestration/remaining-work/runs/H3-E05/
- tests/vip_fvs/unit/test_real_preview_qc.py

Persist detailed child findings under `.orchestration/remaining-work/runs/H3-E05/`; root context receives compact synthesis only.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`.
- `ROOT_IS_CONTROL_PLANE`.
- `RECYCLE_TERMINAL_CHILD_SLOTS`.
- `EXCLUSIVE_WRITER_OWNERSHIP`.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`.
- Behavior changes use TDD; unexpected failures use systematic-debugging; success uses verification-before-completion.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: BUILD_GREEN queues one feature-level review against the exact candidate generation.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: verification/repair blocks only dependent convergence, not unrelated READY BUILD.

## H4 decomposition guidance

- Dispatch concurrent lanes for independent verifier/source+output remeasurement, lifecycle lineage cross-binding, TechnicalQC semantics, generalized receipt schema/digest, v1 backward compatibility, and adversarial forgery tests.
- Use exclusive writers for real_preview_verifier.py, real_preview_qc.py, real_preview_receipt.py, and Gate-3 shared files only if focused tests prove a required shared fix.
- A falsifier lane mutates output bytes, source bytes, tool binary/digest, selected stream, timebase, interval, plan/placement/mapping digest, bundle/decision digest, authorization scope, verifier attempt, QC attempt, or receipt status and requires refusal.
- An evidence critic must prove technical QC does not silently become VISUALLY_OBSERVED/AUDIO_OBSERVED/EDITORIAL_INFERENCE and that human ACCEPT does not become MEASURED.

## Task-specific frozen contract

- Verifier independence is required; producer claims alone cannot satisfy QC.
- The source bytes probed by the independent verifier are the exact digest-bound bytes it verifies. An external locator is only an occurrence observation; a separate path hash followed by ffprobe reopening that mutable path is insufficient, and missing, unreadable, substituted, or mismatching bytes fail closed.
- Technical QC and human editorial decision are different evidence classes and must remain separate.
- A receipt is an attributable non-production closure artifact, not production/export authority.
- SUCCESS cannot erase NOT_OBSERVED visual/audio/provider/production facts.
- No automated Gate promotion or publication/export action follows receipt success.

## Focused TDD / verification hooks

- RED: verifier independently rejects output/source/tool digest mismatch, source revision/stream/timebase/PTS mismatch, plan/authorization mismatch, and producer-self-attestation.
- RED: mutate or replace the external source locator after the producer receipt and before verifier tool use; require refusal unless ffprobe consumes the exact digest-bound protected/private snapshot bytes. Hashing the locator and then allowing ffprobe to reopen it must never produce verifier PASS, TechnicalQC PASS, or receipt SUCCEEDED.
- RED: TechnicalQC requires independent verifier PASS, one supported output stream, measured output timing, expected duration agreement, and non-production scope.
- RED: technical QC PASS remains MEASURED technical evidence only; editorial decision remains EDITORIAL_INFERENCE; visual/audio suitability stays NOT_OBSERVED.
- RED: generalized receipt binds every upstream lifecycle/artifact digest and rejects missing, stale, swapped, reordered, or mismatched source/placement/decision identities.
- RED: SUCCEEDED receipt requires verifier/QC PASS from the same attempt and exact preview output; production_eligible/export_eligible are always false.
- RED: canonical save/load is idempotent for same digest and refuses sealed-path replacement with different content.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_real_preview_qc.py tests/vip_fvs/adversarial/test_receipt_qc_fail_closed.py
- Run focused real-preview verifier/receipt and gate3 qc/verify/receipt regressions.
- git diff --check

Meaningful behavioral RED first; environment/tool absence is not a behavioral RED. Run disjoint lightweight test shards concurrently. Heavy FFmpeg work must use the task's declared resource lease and must not serialize unrelated lightweight work.

## Failure policy

- Unexpected failures use systematic-debugging before repair.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- PARK only affected descendants after bounded exhaustion; unrelated READY work continues.
- Temporal authority, source integrity, human-decision lineage, evidence-class, and receipt-integrity failures fail closed.
- Do not widen to protected media/production/provider/model authority to rescue a test.

## Prohibited scope

- production export, publication, distribution, or any production_eligible/export_eligible grant
- protected/archive-media execution without separate current exact-source authorization
- provider/cloud inference or transport
- model/checkpoint download/change
- semantic/model timestamps used as exact edit boundaries
- seconds × nominal FPS conversion for VFR/frame authority
- source mutation, rewrite, replacement, deletion, or cleanup
- automatic editorial ACCEPT/PASS by model/tool
- fabricated principal authority, policy authority, visual/audio observation, or Gate promotion
- canonical-main integration
- destructive Git operations

## Terminal receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-E05/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim requires exact candidate Git identity plus observed verification evidence.
