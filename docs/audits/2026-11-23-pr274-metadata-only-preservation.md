# PR #274 metadata-only preservation and safe triage

## Scope and provenance

This record preserves only low-detail Git metadata and the current authority status for the historical VDF research package. It does not preserve or validate empirical findings.

- Repository: `Centaurioun/video-intelligence-pipeline` (private at review time).
- Current `main` at triage: `02af720c1c11a2f85d6bcde86265360a55098bc5`.
- PR #274 base: `cbf07d575e12eb39765d8e5b7cbe758021c130fe`.
- PR #274 source HEAD reviewed: `43e1f211e6f58f4c623fbceed54a234369b0f2a8`.
- PR state at review: open; GitHub reports 306 changed files, all additions relative to its base.

## Aggregate file classes

Git metadata reports the following extension classes in the 306-file addition. No individual paths or file contents are reproduced here.

| Class | Count |
| --- | ---: |
| JPG | 131 |
| JSON | 65 |
| CSV | 47 |
| TXT | 46 |
| Markdown | 13 |
| Python | 3 |
| Extensionless | 1 |
| **Total** | **306** |

These counts describe file types only. They do not establish that any particular item is safe, non-identifying, authorized, or suitable for redistribution.

## Privacy and authority boundary

The following were not opened, copied, or included in this record: images, video-specific JSON/CSV/TXT records, source crosswalks, fingerprints, raw manifests, media, and individual-level research outputs. No real-media experiment or model/provider operation was performed.

The available review record does not establish source-media rights, participant consent, authority to process or redistribute derived records, or retention/access conditions. Each is `NOT_OBSERVED` and requires documented authority before any such use. Private repository visibility is not evidence of those permissions.

This metadata record grants no permission to access, process, reproduce, redistribute, or retain the underlying media or individual-level records. It does not assert that the research findings are valid or reusable.

## Static CodeScene triage

The exact PR CodeScene analysis reported a Code Health quality-gate failure for `vdf_results.py`: score 7.71/10, with 9 findings across 3 finding types in that file; the added-file average was 8.68/10. Findings were complex methods, complex conditionals, and nested conditional blocks. The detailed review identified complexity in `build_pair_coverage`, `sanitize_csv`, `sanitize_json_groups`, and `to_csv`.

This is a maintainability finding, not by itself evidence of a functional defect. Static source inspection identified a possible scaling concern in pair-coverage construction and that sanitizers retain unknown fields, but no behavior or privacy leakage was demonstrated. No corpus data was used for this triage.

If code remediation is later authorized, keep it in a separate change: use synthetic fixtures and TDD, preserve output compatibility, and rerun the required CodeScene check. No code remediation is included here.

## Disposition

This document is a metadata-only preservation record. PR #274 remains open and is not safe to merge as-is on the evidence reviewed. Any future decision on its research content requires an authorized privacy/rights review that does not expose protected materials beyond the approved boundary.
