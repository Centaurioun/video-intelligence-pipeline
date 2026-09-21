# Root cause — REAL preview compliance remediation

## Required root-cause token

`TASK7_SCOPE_NARROWING_OVERRAN_APPROVED_SPEC_PLAN`

## Authority comparison

The owner-approved design at `20e7630b67901783a299b6f0168b3ac494caa0f6` requires
the distinct `LocalPreviewAdapter` boundary (§11), independent verifier and
fail-closed technical QC with digest/attempt binding (§12), a separately scoped
preview authorization (§13), an explicit optional `real preview` CLI command
that prints a compact summary (§14), and injected synthetic-container tests for
preview attribution, verifier/QC contradictions, and non-reuse of the synthetic
renderer (§17). A successful preview must record actual technical observations;
visual/audio observation remains unavailable without human inspection.

The corrected plan at `cc55653ecfe5130997c94561ecb352ea36200a7d`, Task 7,
explicitly assigns verifier/QC/receipt/CLI integration. It requires a public
preview dispatch after loading a sealed REAL plan and exact preview
authorization, then `LocalPreviewAdapter`, independent verification, technical
QC, and a distinct `LOCAL_REAL_NON_PRODUCTION_PREVIEW` receipt. The receipt
must bind source, bundle/decision/plan, placement/mapping, authorization,
preview, verifier, QC, run/attempt, and tool/config digests, while remaining
non-exportable and free of synthetic Gate-3/M3 claims.

## Observed branch state at `19ed9a31b4b50279066e0e0542644567ccc6855e`

- `src/vip_fvs/local_preview.py` contains a separately authorized,
  argv-only, local `LocalPreviewAdapter`, but there is no public preview
  command that invokes it.
- `src/vip_fvs/cli.py` exposes only `run`, `prepare-real`, and `resume-real`.
  The latter two stop at preparation/editorial decision/REAL-plan lifecycle
  receipts and do not continue into preview verification or QC.
- `src/vip_fvs/real_receipt.py` and `schemas/vip_fvs/real_receipt.v1.json`
  intentionally represent preparation/decision history. Their `NOT_OBSERVED`
  render/verifier/QC posture is truthful for that lifecycle profile but cannot
  serve as evidence that a preview occurred.
- The prior Task-7 analysis memo proposed a preparation-only boundary and
  explicitly deferred a distinct real verifier/QC contract. The implementation
  and review-fix memos then certified that narrowed receipt/CLI scope. The
  final-cert memo consequently certified `prepare-real`/`resume-real` and the
  lifecycle receipt, not the approved preview chain.

## Root-cause conclusion

Task 7 treated its subordinate lane analysis as permission to narrow the
owner-approved spec and corrected plan. That scope narrowing removed the
public preview command and the downstream independent verifier, technical QC,
and digest-bound real-preview receipt. The remediation must restore only that
missing boundary, preserve `vip_fvs.real_receipt.v1` as preparation/decision
history, and keep all synthetic Gate-3/M3 paths isolated.

