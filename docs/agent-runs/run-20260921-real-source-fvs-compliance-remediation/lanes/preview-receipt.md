# Preview receipt lane

- run/lane: `run-20260921-real-source-fvs-compliance-remediation/preview-receipt`
- effective model/reasoning: `gpt-5.6-luna / medium`
- base SHA: `2af808cf1a16a0fb8384bc45569e6a20ea6e0f66`
- worktree: `/tmp/vip-preview-receipt`
- preflight: isolated worktree and branch verified; canonical checkout untouched.

## Result

Implemented the distinct `vip_fvs.real_preview_receipt.v1` / `LOCAL_REAL_NON_PRODUCTION_PREVIEW`
receipt in `src/vip_fvs/real_preview_receipt.py` with strict closed nested envelopes,
source/lifecycle/authorization/preview/verifier/QC/tooling digest cross-links,
non-production/export false invariants, recursive rejection of Gate-3/M3/synthetic
and visual/audio claim fields, canonical SHA-256 sealing, and atomic idempotent
hard-link publication. Existing `vip_fvs.real_receipt.v1` was not changed.

Added the checked-in JSON schema and focused unit tests covering sealing/idempotency,
tamper rejection, non-production constraints, forbidden claims, and schema binding.
Visual/audio inspection remains represented only in `NOT_OBSERVED`; no observation
claim fields are admitted.

## Verification

- RED: `python3 -m pytest tests/vip_fvs/unit/test_real_preview_receipt.py -q` could not start because pytest is not installed; no dependency was installed.
- GREEN substitute: `python3 -m py_compile src/vip_fvs/real_preview_receipt.py tests/vip_fvs/unit/test_real_preview_receipt.py` passed.
- No real media, provider, model, network, or synthetic Gate-3 suite was executed.
