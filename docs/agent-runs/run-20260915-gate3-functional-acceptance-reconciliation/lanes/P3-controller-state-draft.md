# LANE P3 — `docs/gates/gate3/COORDINATOR_STATE.md` complete draft

**Lane:** P3 (controller-state reconciliation draft) · **Run:** `run-20260915-gate3-functional-acceptance-reconciliation`
**Mode:** READ-ONLY except this memo. No git writes. No subagents. No repair.
**Controller worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` on `planning/gate3-authority-protocol-v1` @ `c926195b19edea00171f1824299dbb9d4cbdde02`.
**Remote controller branch:** `origin/controller/gate3/portfolio-v1` @ `9c444ae44c37f9940204c37510d25add0000e7a2`.

## Base comparison (required)

The two copies **DIFFER**; the local tip is the *older* content for this file.

| Surface | Local `planning/gate3-authority-protocol-v1` @ `c926195` | `origin/controller/gate3/portfolio-v1` @ `9c444ae` |
| --- | --- | --- |
| `COORDINATOR_STATE.md` blob | `35f0ef2425d41b308b41ac50d22f9a1ac6bca758` (30 lines) | `373d64407a553c5cbbe7ee1024330f0f38905eba` (39 lines) |
| Last commit touching the file | `fb3b249` (adds `G3-DESIGN-v1`; file unchanged since) | `9c444ae` "docs(gate3): activate selected-candidate implementation frontier" |
| Frontier line | "human review of the persisted approved design specification (`G3-DESIGN-v1`)" | "start a FRESH DeepSeek Harness implementation root … execute FR-01–FR-15" |

Ancestry: the local file's newest commit (`fb3b249`) is the **direct parent** of the origin file's commit (`9c444ae`), so `origin/controller/gate3/portfolio-v1` is strictly newer for this path and belongs to the controller branch the file describes. The local tip additionally carries three non-conflicting lines still true today (`GATE_EXECUTION_BASE_SHA`, the `G3_WP1_ARCHITECTURE_PROPOSAL.md` historical pointer, the fuller architecture-approval caveat, the executor-transition caveat); those are carried forward in the draft below so nothing still-valid is lost.

**Recommended base:** `origin/controller/gate3/portfolio-v1` @ `9c444ae44c37f9940204c37510d25add0000e7a2` (file blob `373d64407a553c5cbbe7ee1024330f0f38905eba`).

## Verification notes (honesty markers)

* Required figure stated as given: remotely-preserved functional code SHA `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`; historical accepted evidence head `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`.
* From this lane (no fetch performed, no git writes), both SHAs are contained only in the **local** ref `experiment/gate3-functional-prototype-v1`; no `origin/*` remote-tracking ref was observed to contain them. Remote preservation of the functional SHA is therefore recorded in the draft as the root's claim plus an explicit `NOT_OBSERVED`-style lane caveat, not as independently re-verified.
* Timestamps/ceiling figures not re-measured here are omitted rather than restated.

---

## Full proposed file content (ready to paste)

```markdown
# Gate 3 Coordinator State

I AM THE GATE-3 COORDINATOR.
I MAY COORDINATE ONLY GATE 3 — EDITING / QC.
I MAY READ ALL PROJECT AUTHORITY.
I MAY NOT WIDEN GATE 3, ALTER SHARED CONTRACTS UNILATERALLY, PROMOTE ANOTHER GATE, OR MERGE DIRECTLY TO CANONICAL MAIN.

## Gate-3 functional epoch — accepted, stopped at the owner functional finish line

- Disposition: `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED`
- Remotely-preserved functional code SHA: `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`
- Historical accepted evidence head: `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (docs-only commit over the functional code SHA; preserved as historical evidence, not rewritten)
- Corrected docs preservation tip: `<CORRECTED_DOCS_TIP>`
- Independent acceptance audit ref/SHA: `<ACCEPTANCE_AUDIT_REF>`
- Functional branch / worktree: `experiment/gate3-functional-prototype-v1` at `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`
- Functional base / frozen candidate: `d36765212ecb34e0aa7565998b47969a2253d67e`
- Gate-3 functional development: `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`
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
- Claimability at the functional code SHA: authoritative receipt `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []`; the chain-scoped receipt remains suite-axis blocked (`SUITE_COMPLETENESS_NOT_DERIVED`) by design. Attribution lives in the lane ledger and handoff, not in this state file.
- Remote-preservation observation from this lane: the functional code SHA and evidence head were observed only in the local ref `experiment/gate3-functional-prototype-v1`; no `origin/*` ref was re-observed to contain them from this lane (no fetch performed). Confirm the preservation push before relying on the "remotely-preserved" label.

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
- `F-6` `CORRECTED_IN_THIS_EPOCH` — the handoff §6 digest-provenance error and the §6 receipt-command HEAD-binding note are corrected by this reconciliation epoch; the `dde6045` commit-message nit is historical metadata and is not rewritten.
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
```

---

## What changed vs the current file, and why

Base compared: `origin/controller/gate3/portfolio-v1:docs/gates/gate3/COORDINATOR_STATE.md` (39 lines) — all preserved lines are carried verbatim unless listed below. Lines also carried forward from the local planning-branch copy are marked ⊕.

| # | Change | Why |
| --- | --- | --- |
| 1 | **Added** `## Gate-3 functional epoch` block (disposition, functional SHA `1eddef9…`, evidence head `dadbcfc4…`, `<CORRECTED_DOCS_TIP>`, `<ACCEPTANCE_AUDIT_REF>`, branch/worktree, base `d367652…`, `STOPPED_AT_OWNER_FUNCTIONAL_FINISH_LINE`, `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`, `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION`, production/media/provider/real-media non-claims, `M1_CONTRACTED`, `M3_SYNTHETIC_READY = EVIDENCE_SUPPORTED`, `OWNER_RULING_PENDING`, no self-promotion). | The functional epoch is the new accepted Gate-3 state; it is additive and not recorded anywhere in this file. |
| 2 | **Added** the `Remote-preservation observation` caveat line. | This lane could not observe the functional SHA in any `origin/*` ref (no fetch permitted); the root needs the limitation, not a false `VERIFIED`. |
| 3 | **Added** the claimability line (authoritative receipt claimable; chain-scoped receipt suite-blocked by design). | Preserves the accepted chain evidence pointer without restating unverified digests. |
| 4 | **Replaced** old line 30 `Current substantive frontier: start a FRESH DeepSeek Harness implementation root … FR-01–FR-15 …` with `## Next Gate-3 frontier` = `FUNCTIONAL_PROTOTYPE_COMPLETE — PARKED FOR OWNER PORTFOLIO DIRECTION`, plus "must NOT be another audit or repair campaign". | The selected-candidate implementation frontier is superseded by the accepted functional finish line; the explicit prohibition is required by the reconciliation ruling. |
| 5 | **Added** `## Frozen temporal invariants` section (half-open `[start, end)`, no seconds × nominal FPS, measured source-native PTS, T1–T11 listed, semantic timestamps are candidates, measurement-first/source-immutable/verifier-distinct). | Expands the old single `Exact temporal invariant:` line (line 38, kept in substance) into the explicit frozen set required by the state record; no invariant is changed. |
| 6 | **Added** `## Recorded non-blocking residuals` `F-1`–`F-5` and `F-7` as recorded-but-unrepaired, with `F-6` marked `CORRECTED_IN_THIS_EPOCH`. | Required residual register; keeps the F-6 documentation correction and the historical commit-message nit distinct. |
| 7 | **Retitled** the trailing block `## Preserved controller state (unchanged)` and merged `- Maturity:` into the single `- Current maturity:` field in change 1 to avoid a duplicate maturity line. | De-duplication only; the value is identical (`M1_CONTRACTED`) and no preserved claim is dropped. |
| 8 | **Extended** `Approved architecture baseline` (line 19) with the ⊕ local caveat sentence ("architecture approved by the human owner … NOT Gate promotion/protected-media/production/provider authorization"). | The local planning copy carries a still-true, stronger non-claim caveat; preserving it loses nothing and adds an explicit non-claim. |
| 9 | **Extended** `Maturity ceiling under current authorization` (line 36) with `M4_OUTCOME_GATED_READY`-and-real-media unavailability ⊕. | Recovers the still-true ceiling wording from the local copy. |
| 10 | **Added** ⊕ `Historical GATE_EXECUTION_BASE_SHA: 2d9981c1…`, ⊕ `Durable Goal semantics: …`, ⊕ `Historical (preserved, not rewritten): docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md`, ⊕ `Executor transition alone does not authorize …`. | Four local-copy lines that remain true and were dropped by `9c444ae`; the rule is to update only what changed and not delete still-valid historical state. |
| 11 | **Renamed** `Forbidden` label to `Forbidden without later explicit authorization:` (list unchanged) and dropped no list item. | Same semantics; makes the conditional explicit alongside the new non-claims. |

**Not changed / intentionally absent:** no production-readiness claim, no protected-media or real-media validation claim, no security-hardening claim, no M4 claim, no Gate promotion, no maturity self-promotion, no invented digests or wall-clock figures. `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED` and `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION` are recorded unchanged; the Gen-1/Gen-2/Gen-3 static freezes are not reinterpreted.

LANE_P3_RESULT: DIFFERS_FROM_REMOTE — RECOMMENDED_BASE: `origin/controller/gate3/portfolio-v1` @ `9c444ae44c37f9940204c37510d25add0000e7a2` (file blob `373d64407a553c5cbbe7ee1024330f0f38905eba`); do NOT edit the local planning-branch copy @ `c926195b19edea00171f1824299dbb9d4cbdde02` (file blob `35f0ef2425d41b308b41ac50d22f9a1ac6bca758`), whose file content is the older parent commit `fb3b249`.
