# R277 Attempt 002 Provenance Clarification

**Authority:** Principal Architect directive `R278-A01`

**Disposition:** `READINESS_PACKET_REVISION_LABEL_CORRECTED_BY_APPEND_ONLY_CLARIFICATION`

**Scope:** Documentation-only reconciliation. This clarification supplements, and does not rewrite, the R277 readiness packet, R277-A02 release, execution receipts, or private historical artifacts.

## Reconciliation

The readiness packet incorrectly labelled `27770000-0000-4000-8000-000000000001` as the synthetic **source revision**. The immutable prepared workload and the R276 source-level seam show that this UUID is the **video index revision** (`video_build_spec.revision_id` / `video_revision_id`). The source identity is instead:

| Identity axis | Reconciled value | Evidence |
|---|---|---|
| Synthetic source ID | `r277-synthetic-source-001` | Immutable `prepared-workload.json` |
| Source occurrence | `occ-p13` | Workload inventory, occurrence bindings, source seam, persisted output and returned hits |
| Source revision | `rev-p13` | Workload `source_identity`, declared inventory, occurrence bindings, source seam, completion receipt and returned hits |
| Source SHA-256 | `2901640020f9a1684b4d97cebe5912708c7b42b2c7024248af4cb5931c724e5c` | Workload, completion receipt and returned-hit projection |
| Video index revision | `27770000-0000-4000-8000-000000000001` | Workload `video_build_spec.revision_id`, persisted manifest, seal receipt and finalization intent |

The immutable workload digest is `d1dadebc9ea8c1c07ee1f29df0a5ca2cc5a66b2309e2e3eefb64194337681700`. Its two ordered windows remain stream 0, timebase `1/30`, intervals `[90,120)` and `[120,150)`, with frame PTS `91,92` and `121,122`. The persisted manifest binds the same expected-coverage commitment `ff2abf1b0673197c16b6dd442fee6aceb68e85ccd4061d024a2afe2d5c9551bc`; the completion receipt binds temporal commitment `db769c3b7df00cc80fa4c6fe43b33c38a5d3de88e38c44132503bdc3591dcdca` and the workload digest above.

The source-level function `prepare_direct_modality_index_identities()` independently demonstrates the distinction: it assigns `occ-p13` and `rev-p13` to the source occurrence/revision bindings and passes the supplied UUID as `VideoBuildSpec.revision_id`. The persisted generation manifest, seal receipt and finalization intent all name that UUID as `video_revision_id` / video revision. The completion record and returned hits retain `occ-p13`, `rev-p13` and the synthetic source digest. These records agree; no source/workload/output divergence was found.

## Disposition

The discrepancy is a readiness-packet field-label error, not a mismatch in attempt-002's immutable workload, temporal identity, persisted index or returned source-native hit projection. R277 attempt-002 acceptance therefore remains intact. The original readiness packet and release remain preserved as issued; this append-only document is the correction. No model, source media, or inference operation was performed for this reconciliation.

```text
SOURCE_REVISION_ID = rev-p13
VIDEO_INDEX_REVISION_ID = 27770000-0000-4000-8000-000000000001
SOURCE_OCCURRENCE_ID = occ-p13
R277_ATTEMPT_002_PROVENANCE = RECONCILED
R277_ACCEPTANCE = RETAINED
```
