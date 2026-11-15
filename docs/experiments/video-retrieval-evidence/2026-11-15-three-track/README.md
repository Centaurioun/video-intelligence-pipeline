# SigLIP2 Base three-track diagnostic

**Run ID:** `83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee`
**Status:** Exploratory diagnostic. Not an independent benchmark, multi-video result, or gate disposition.

This is the original Y1 root-cause investigation, Y2 54-query predeclared matrix, and Y3 technical options study on one frozen 59-frame generation. The source result JSON reported `google/siglip2-base-patch16-224`, weights digest `612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b`. All source Markdown analyses, query matrix, CSV, per-query JSON chunks, frame labels and source ZIP digests are retained. The evaluated source video identity is represented only by a content digest in the source report; personal paths were removed. Local source paths and the filename are not disclosed.

## Findings, with provenance boundary

The source study reports significant baseline failures: the stage baseline returned no strict stage hit in its top ten (first strict relevant at rank 15); City Square had one strict hit. In the same exploratory study, predeclared setting-focused queries improved retrieval, while activity-focused queries and syntactic negation showed failure patterns. These remain source-reported findings, not claims independently rerun by this registry import. Consult the raw result tables and full [analysis](00_EXECUTIVE_TECHNICAL_DECISION_REPORT.md), [Y2 methods](02_Y2_QUERY_METHODS_EVALUATION.md), [Y1](01_Y1_ROOT_CAUSE_INVESTIGATION.md), [Y3](03_Y3_TECHNICAL_OPTIONS_ANALYSIS.md), [comparative matrix](04_COMPARATIVE_EVIDENCE_MATRIX.md), [integrity audit](06_FORENSIC_INTEGRITY_AUDIT.md), [six-cycle record](05_SIX_CYCLE_REFINEMENT_RECORD.md), and [authorization packet](08_OWNER_AUTHORIZATION_PACKET.md).

## Measures and limits

The source CSV distinguishes strict and broad labels. `P@k = relevant results in first k / k`; `Recall@k = relevant results in first k / all relevant items for that query`; `nP@10` normalizes precision by the available relevant pool (source-specific strict/broad definitions); `R1` is first relevant rank; `RR = 1/R1` (zero when absent). Metric denominators differ by query and strict/broad judgments; use the corresponding `strict_*` and `broad_*` columns and the source metric formulas in `07_FRAME_LABELS_59.md`. Do not compare raw cosine scores across model semantic spaces.

The source audit states its 54 queries were predeclared and its metric recomputation matched. This repository has imported those artifacts but has not independently reproduced the computations. Labels and visual claims are inherited as reported, including any editorial-inference distinctions. No sensitive thumbnails or visual-comparison HTML are published (`NOT_PUBLISHED_PRIVACY_OR_RIGHTS`).

Source ZIP SHA-256: `96956ceab4c233f2a6d4698724cb6d0724683d7587e2db1cddf7b3391e94f88a` (ZIP remains local).
