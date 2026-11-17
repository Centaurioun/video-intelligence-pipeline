# S4 — Historical Query and Anchor Baseline

## Disposition

**No valid labeled anchor is established for the query selected in VIP/REAL-VALIDATION/01.** Unless H0 can establish an exact query-to-label mapping from the permitted tracked records, report the fresh-process ranking as an observation only; do not claim historical retrieval quality.

## Evidence

- The 2026-11-15 alpha first-use README identifies three owner queries (Dance Studio, Stage Performance, and City Square), classifies the run as historical owner evaluation rather than independent verification, and references per-query result files. It does not specify a query-specific temporal anchor or a rule mapping a newly selected query to one of the labels.
- The three-track Y2 report documents 54 predeclared queries evaluated against a shared 59-frame visual catalog with strict and broad labels. This defines a query-method evaluation for that historical index and candidate catalog; the report does not establish that an arbitrary query selected for this run has a corresponding ground-truth label.
- The documented labels are frame/sample-level visual classifications. Their presence alone does not bind them to the exact query used in this run or establish a source-native temporal anchor for a different ranking.
- The real-validation plan requires comparison only if S4 confirms a valid label/query contract for the unchanged source. Source identity correspondence alone is insufficient to establish the missing query-to-label mapping.

## Limitations

This assessment uses only the tracked alpha README, three-track query-method report, frame-label documentation, evidence registry, current run plan, and operator guide. Query-result outputs, private records, source video, thumbnails, indexes, and model assets were not inspected. This memo makes no claim about the contents of those excluded materials or about the validity of the historical studies' reported metrics within their original scope.
