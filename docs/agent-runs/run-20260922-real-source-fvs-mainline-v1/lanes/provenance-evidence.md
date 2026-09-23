# Provenance/evidence audit — real-source FVS mainline integration

## Identity and preflight

```text
run_id=run-20260922-real-source-fvs-mainline-v1
lane_id=provenance-evidence
task=Audit real-preview acceptance/remediation/diagnostic evidence and recommend the minimum coherent evidence surface for mainline integration
repository_root=/private/tmp/run-20260922-provenance-evidence
worktree_path=/private/tmp/run-20260922-provenance-evidence
branch=agent/run-20260922-real-source-fvs-mainline-v1/provenance-evidence
base_sha=aed09ca6404c20609d6d14bd11e46e8392254fb9
head_sha=aed09ca6404c20609d6d14bd11e46e8392254fb9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/provenance-evidence.md
effective_model_reasoning=gpt-5.6-luna/medium
```

The review used the authoritative refs `remediation/real-preview-autonomous-v1@29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504` and `diagnostic/real-preview-failure-portfolio-v1@be773e75fb6f2257a63b0cd049d066b3b4fce332`, reading their files with `git show`; no real media, model, provider, network, or output artifact was accessed.

## Decision summary

Integrate the remediation branch's final bounded evidence as a **local-real, non-production preview milestone**, with the v4 attempt as the current terminal run. Do not describe this as Gate promotion, production readiness, archive-scale evidence, visual/audio evidence, or export eligibility.

The minimum coherent evidence chain is:

`editorial ACCEPT + sealed REAL plan` → `owner-scoped v4 preview authorization` → `source identity/probe and measured PTS` → `v4 preview output` → `independent verifier PASS + technical QC PASS` → `authoritative receipt revalidation PASS`.

The v3 run is a valid prior successful attempt and should remain for provenance, but v4 is the current terminal artifact because it follows the second remediation generation and has a distinct authorization/receipt digest.

## Exact evidence paths recommended for integration

All paths below are relative to the remediation commit unless noted. They should be cherry-picked/preserved as documentation evidence only when the corresponding implementation is also accepted.

### Current real-source acceptance lineage

- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/editorial-acceptance-evidence.md` — retain. It binds the human `ACCEPT`, ReviewBundle (`60fc97...`), HumanDecision (`74aa5d...`), REAL plan (`8d6211...`), placement/mapping digests, source SHA `3834a376...fae139`, stream 0, and PTS interval `[35110,35120)` at `1/600`. This is editorial-inference and measured source evidence, not preview evidence.
- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/owner-authorization-envelope.json` — retain as the source/model/index authorization lineage, but label it prepare-acceptance authority rather than the v4 preview authority.
- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/authorization-digest-preimages.md` and `preview-authorization-preimage.json` — retain only if the integration needs digest reproducibility; they are supporting preimage evidence, not terminal acceptance.

### Final remediation run and current preview evidence

- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/ledger.md` — primary run receipt. It records the two remediation generations, v3 and v4 successful attempts, exact source/tool/plan/output identities, focused/full test results, verifier/QC/receipt statuses, non-production flags, no-provider/no-model-download claims, and generic verifier baseline exclusions.
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/preview-auth-real-source-fvs-20260921-v4.json` — current owner-scoped preview authorization. Preserve byte-for-byte and bind it to the listed v4 record digest `da043998...1d208e`, source SHA, exact plan/placement/mapping digests, output root, local-only policy, and `NON_PRODUCTION_PREVIEW` scope.
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/preview-auth-real-source-fvs-20260921-v3.json` — retain as prior successful attempt lineage, but do not call it current.
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/cert-a.md` — retain as final v3 evidence certification; it independently rechecked source identity, output digest/bytes, ffmpeg/ffprobe identities, plan artifacts, authorization, verifier, QC, and receipt.
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/cert-c.md` — retain as the independent final-boundary certification for the remediation head; its verdict is **PASS — no certification blocker found**. It is the companion to cert-a, not a replacement for the v4 ledger.
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/adapter-generated-media.md` — retain. It closes the prior false-green gap with an adapter-bound real FFmpeg/FFprobe generated-media lifecycle test, including source immutability, PTS selection, staging cleanup, publication, and rerun refusal.
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/auth-diagnostics.md`, `temp-lifecycle.md`, `pts-representability.md`, `publication-concurrency.md` — retain as focused evidence supporting the final implementation boundaries; these are supporting lane findings, not acceptance receipts.
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/verifier-fix.md`, `receipt-fix.md`, `verifier-binding.md`, `receipt-revalidation.md` — retain. They establish the second-generation fixes that make the v4 success receipt materially stronger than the initial v3 certification (malformed digest fail-closed behavior and output-root/byte/digest revalidation).

### Diagnostic provenance and failure history

Retain the complete diagnostic portfolio as historical evidence, linked from the current handoff but never substituted for the successful run:

- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/manifest.json`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/synthesis/diagnostic-synthesis.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/synthesis/contradictions.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/synthesis/candidate-matrix.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/synthesis/unresolved-questions.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/controller/cold-synthesis-challenge.md`
- `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/controller/six-cycle-convergence-review.md`

These documents correctly say that v2's exact production causal signature was unresolved and that the portfolio itself applied no fix. Their `real_media_accessed=false` and `authoritative_product_fix_applied=false` fields are historical scope, not a contradiction of the later authorized v3/v4 run. Preserve that distinction explicitly.

### Compliance-remediation provenance

The remediation lineage can be preserved compactly with:

- `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/RESIDUAL_REMEDIATION_RECEIPT_V4.md`
- `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/lanes/v4_final_cert_b.md`
- `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/V3_RED_GREEN_EVIDENCE.md`
- `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/RESIDUAL_ROOT_CAUSE_V2.md`
- `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/RESIDUAL_ROOT_CAUSE_V3.md`
- `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/ROOT_CAUSE.md`

V4 is the last synthetic authorization/evidence hardening receipt before the autonomous real preview. V1–V3 receipts may remain in the historical run, but should not be cited as the final implementation or current readiness state.

## Evidence that must not be promoted as current

- `run-20260921-real-source-fvs-acceptance/ledger.md` — status is `OWNER_AUTHORIZATION_REQUIRED` and real-media execution is `NOT_OBSERVED`; it is a preflight snapshot superseded by the later authorized run.
- `run-20260921-real-source-fvs-acceptance/preview-authorization-preflight.md`, `preview-authorization-review-only.json`, and `preview-authorization-preimage.json` — v1/review-only, expired/stale authorization artifacts; do not use for v4.
- `run-20260921-real-source-fvs-acceptance/preview-execution-failure.md` — the failed v2 attempt. Preserve as historical failure evidence (including `RENDER_FAILED` and unchanged source SHA), but do not let its no-receipt state overwrite the later v4 success.
- `run-20260921-real-source-fvs-compliance-remediation/REMEDIATION_RECEIPT.md` and `RESIDUAL_REMEDIATION_RECEIPT_V2.md` — superseded implementation epochs.
- `run-20260921-real-source-fvs-compliance-remediation/RESIDUAL_REMEDIATION_RECEIPT_V3.md` — explicitly `READY_PENDING_OWNER_DECISION`; not final authority.
- `run-20260921-real-preview-autonomous-remediation-v1/lanes/cert-b.md` — this memo records the **initial** `NEEDS_WORK` findings (malformed digest bypass and missing output revalidation). It is valuable provenance for remediation generation 2 but must not be labeled a final PASS; cite the ledger and post-fix verifier/receipt memos for closure.

Do not integrate generated real-media output, receipts, verifier/QC JSON, model files, or runtime caches into Git merely because their absolute paths appear in the receipts. The checked-in JSON authorization and textual receipts are provenance; the actual output remains local evidence referenced by digest/path under the owner-approved non-production scope.

## Current handoff update requirements for the main integrator

The current `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` and `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` on canonical main predate this milestone. Update them in a fresh reconciliation rather than blindly taking the remediation branch versions, which also contain unrelated local-semantic-pilot history and deletion/replacement churn. The update should state:

1. `REAL_SOURCE_FVS_LOCAL_NON_PRODUCTION_PREVIEW_PASS` (or equivalent exact disposition) at the remediation head and v4 authorization/receipt identities;
2. source SHA/stream/timebase/PTS and output technical facts as `MEASURED`, with semantic timestamps still non-binding;
3. verifier, QC, and receipt revalidation PASS plus focused/full test counts, with the four generic workspace-verifier baseline exclusions preserved as exclusions;
4. `production_eligible=false`, `export_eligible=false`, no production/export execution, no provider/network/model-download claim beyond `NO_OBSERVED`;
5. visual/audio/editorial claims not inferred from the technical preview; the human ACCEPT belongs to the preceding editorial evidence record;
6. the diagnostic portfolio and failed v2 run remain linked as historical provenance; they do not define current status;
7. protected/archive expansion, Gate promotion, archive-wide quality, and production readiness remain `NOT_OBSERVED`/unauthorized.

## Commands/checks

- `git show` on both expected evidence refs and all paths listed above: completed.
- Ref existence check: remediation `29d79d0c…`, diagnostic `be773e75…`, policy `5565e14…`: present locally and at origin refs in the canonical checkout.
- No product tests were run; this lane is documentation/provenance review only.
- No canonical files were modified.

## Verdict

`COMPLETE — INTEGRATE_MINIMUM_COHERENT_REAL_PREVIEW_EVIDENCE; PRESERVE_DIAGNOSTIC_AND_FAILED_ATTEMPT_AS_HISTORICAL; EXCLUDE_STALE_AUTH_AND_INITIAL_NEEDS_WORK_CERT`

The recommended mainline evidence surface is sufficient to support a bounded local-real non-production preview milestone only when the implementation, verifier/receipt fixes, and current handoff update are integrated together. It is not sufficient for any production, Gate, archive-scale, visual/audio, or provider-quality claim.

candidate_files_changed=NONE
real_media_accessed=NO
provider_network_model_activity=NO_OBSERVED
details_persisted=YES
