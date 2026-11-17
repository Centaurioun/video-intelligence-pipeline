# Retrieval quality 01 — preliminary execution summary

## Status

**EXPLORATORY ONLY — HUMAN LABEL ACCEPTANCE AND INDEPENDENT REVIEW PENDING.** The query run completed, but this does not meet the approved relevance-evidence acceptance conditions. No product retrieval behavior was changed.

## Scope and execution evidence

- Twelve predeclared query texts were frozen privately before new rankings were inspected. The private freeze digest and query text remain outside Git. The matrix contains three intents with baseline, concise, architecture-rich, and activity-dominant formulations.
- The prior Owner-accepted AC06 attestation and exact generation binding were rechecked privately against the expected digest and prior acceptance record; current source-use authorization remained owner-confirmed and within its recorded expiry. The current Owner message reaffirmed bounded reuse. No exhaustive external revocation registry was located.
- The exact existing local model/runtime and accepted generation were used. Every successful query invocation ran with offline environment settings and inbound/outbound network denial. Twelve authenticated executions returned successfully at Top-K 10. One earlier CLI attempt for the first query failed before entering the query function or model inference because Python resolved a stale installed worktree; the corrected invocation explicitly bound `PYTHONPATH` to the authorized checkout. The failed attempt is preserved privately.
- The accepted generation’s private pre/post 65-file fingerprint matched. No source/index write or new media decode occurred.
- Current tokenizer warning IDs 49406 and 49407 appeared in stderr for all 12 successful executions. Their effect on embeddings or ranking is **NOT_OBSERVED**; no tokenizer change was made.

## Provisional metrics

The table uses AI-generated visual candidate labels from a retrieval-induced pool, so values are exploratory and must not be treated as accepted ground truth. Strict P@k and RR use direct-match grade 2; nDCG uses 0/1/2 visual candidate grades. Recall and corpus R@1 are not estimable because the judged pool is not exhaustive.

| Query ID | P@1 | P@5 | P@10 | RR@10 | Graded nDCG@10 |
|---|---:|---:|---:|---:|---:|
| Q-I01-F01 | 1.00 | 0.80 | 0.90 | 1.000 | 0.968 |
| Q-I01-F02 | 0.00 | 0.40 | 0.40 | 0.333 | 0.649 |
| Q-I01-F03 | 1.00 | 0.60 | 0.70 | 1.000 | 0.891 |
| Q-I01-F04 | 1.00 | 1.00 | 1.00 | 1.000 | 1.000 |
| Q-I02-F01 | 0.00 | 0.00 | 0.00 | 0.000 | 0.000 |
| Q-I02-F02 | 1.00 | 0.80 | 0.80 | 1.000 | 0.978 |
| Q-I02-F03 | 1.00 | 0.80 | 0.80 | 1.000 | 0.905 |
| Q-I02-F04 | 0.00 | 0.00 | 0.00 | 0.000 | 0.000 |
| Q-I03-F01 | 0.00 | 0.40 | 0.30 | 0.333 | 0.609 |
| Q-I03-F02 | 0.00 | 0.00 | 0.10 | 0.125 | 0.344 |
| Q-I03-F03 | 1.00 | 0.40 | 0.30 | 1.000 | 0.890 |
| Q-I03-F04 | 1.00 | 0.20 | 0.10 | 1.000 | 1.000 |

## Interpretation and limitations

- Theater-setting formulations retrieved staged-performance thumbnails for their top-ranked results. The baseline and activity-dominant variants returned studio-rehearsal thumbnails, with no strict match in their Top-10 results. This suggests a wording-sensitive failure mode in this single generation; it does not establish a product-wide defect.
- Public-square architectural and activity formulations returned direct plaza matches more often than the concise formulation. The original baseline retrieved some direct matches lower in its Top-10 list; the concise formulation had only one direct match in the returned list.
- The review pool was formed from the union of returned Top-10 lists (39 unique frames), after rankings were generated. One AI reviewer assessed those thumbnails with query membership initially concealed. This departs from the approved protocol’s pre-ranked complete candidate pool and two independent blinded reviewers. No labels are Owner-accepted; no-positive-in-corpus and recall claims are not made.
- Historical labels were not reused because the exact source revision bridge was not established. The historical query study informed hypotheses only.
- Metadata-only frame baseline is non-informative for this single-source generation unless a separately valid candidate/gold construction demonstrates otherwise; no comparative baseline score is claimed.

## Engineering and delivery

- The offline retrieval-metric adapter is separate from Gate-0 evaluation. Review found and corrected a case where absence of a positive in an incomplete ranked pool could be reported as a no-positive query. Ten focused adapter tests pass.
- No tokenizer, preprocessing, model, index, or retrieval-ranking behavior change was made. No measured product defect has been established, so the product outcome is **NO_PRODUCT_CHANGE**.
- Remaining acceptance: independent human judgments under the approved blinded process and Owner disposition of the deviation and candidate labels. Independent code review found no additional findings after the final guards. The hosted CodeScene quality gate failed on evaluator complexity; this is recorded without a score-driven refactor cycle.

Private file locator and exact identifiers are intentionally omitted from this repository report. See the locally retained private evidence root known to the Owner.
