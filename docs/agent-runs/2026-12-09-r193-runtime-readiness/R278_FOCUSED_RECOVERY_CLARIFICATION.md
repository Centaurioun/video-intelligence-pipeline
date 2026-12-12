# R278 Focused Recovery Clarification

**Disposition:** `READY_FOR_R278_RECOVERY_ACCEPTANCE`

This append-only clarification supersedes the A10 causal attribution recorded for attempt 002. The frozen dry-launch vector bound `--artifact-root` to the independently named output root. That destination was absent. The cause was input/output argument confusion; the production input validator correctly rejected the absent path. The failure does not establish a product defect. Attempt 002 remains closed and consumed, and its original launch records are preserved.

PR #344 remains an unmerged investigation. Its synthetic subprocess evidence correctly demonstrated the production validator’s behavior for valid and invalid artifact roots and identified that A07 omitted `artifact_root`. The report’s negative-path findings stand. The additional historical evidence narrows this incident to the incorrect effective argument binding. No product-source correction is needed.

The minimum operational correction is an independently bound preflight record with distinct prepared-input and unused output roots, a commitment to one frozen effective argv and working directory, and direct comparison of every CLI binding to the independent expectations. The reusable helper in `scripts/r278_personal_local_preflight.py` regenerates the preview through `preview_personal_local_video_workload` using the effective artifact root and the frozen workload, startup, query, `top_k`, and preview ID, then requires the canonical digest to match. It validates canonical startup, preview, and direct-modality identity records, rejects an output root that exists, and invokes the same frozen argv through `python -m vip_fvs.cli` with cancellation at the application consent prompt. It does not accept arbitrary symlinks or weaken no-follow validation.

Focused model-free evidence: 3 tests passed. The positive case regenerated and matched the production preview digest, reached the real CLI consent boundary, cancelled, observed zero constructor entries, and left output absent. Two negative cases independently changed the effective input binding to (1) the absent output root and (2) another existing directory; each was rejected against independent expectations before subprocess invocation. The fixture uses synthetic images and a synthetic identity; it constructs no model and performs no inference.

The approved prepared-input root for the next proposal was identified from both attempt-001 workload manifests: each names the same 24 unique frame locators, and all 24 corresponding directory entries are present under one candidate root. Directory metadata and the production no-follow directory opener confirmed the root is a real mode-0700 directory. No prepared-frame payload, source media, or vector was opened. The private root and proposed output path are stored only in the restricted local proposal record; the proposal’s output root remains absent.

Attempt 003 is not initiated or authorized by this clarification. Its proposal preserves the approved R246-S07 workload, query and `top_k`, one launch, one constructor, four total encoded inputs, zero retries, 180-second deadline, 8-GiB RSS, 12-GiB MPS, 32-MiB temporary-storage ceilings, and 14-day retention from terminal completion without automatic deletion. Any future launch requires fresh production preview regeneration from the same frozen effective argv plus separate applicable authorization and actual application consent.

```text
R278_A10_CAUSAL_ATTRIBUTION = INPUT_OUTPUT_ARGUMENT_CONFUSION
R278_A10_ATTEMPT_002 = CLOSED_CONSUMED
PR_344 = PRESERVED_UNMERGED_INVESTIGATION
PRODUCT_CODE_REPAIR_REQUIRED = FALSE
MODEL_CONSTRUCTION = NOT_PERFORMED
INFERENCE = NOT_PERFORMED
ATTEMPT_003 = PROPOSED_NOT_INITIATED
END_TURN_AUTHORIZED = FALSE
```
