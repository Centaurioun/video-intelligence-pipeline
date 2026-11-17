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

All values below use assistant-generated candidate labels. They are exploratory and are **not** human-accepted relevance evidence. Query text remains private.

### Initial retrieved-pool pass

The first pass judged only the union of returned Top-10 lists (39 unique frames), after rankings existed. Its per-query values are retained as a diagnostic record, not the primary current summary. Recall is not estimable on that subset.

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

### Full indexed-frame pass

A second assistant-only visual pass labeled all 59 active indexed thumbnails for all three intents (177 candidate-intent judgments). The candidates were shown in randomized neutral-ID order with no result ranks or first-pass grades. This gives complete *frame-pool coverage for the existing generation*, but it is the same AI reviewer, was performed after rankings existed, and has not been independently reviewed by a human.

| Intent ID | Strict P@1 | Strict P@5 | Strict P@10 | Strict Recall@1 | Strict Recall@10 | Strict MRR@10 | Graded nDCG@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| I01 | 0.75 | 0.85 | 0.825 | 0.029 | 0.317 | 0.875 | 0.826 |
| I02 | 0.50 | 0.40 | 0.400 | 0.062 | 0.500 | 0.500 | 0.471 |
| I03 | 0.50 | 0.20 | 0.175 | 0.125 | 0.438 | 0.615 | 0.420 |

The recall denominators are assistant-labeled direct-match frames within the 59-frame index only. These metrics do not establish recall over continuous video time or human-approved relevance. Exact run and label artifacts remain private.

A subsequent digest-bound recalculation using the offline metric adapter found inconsistencies in the earlier private per-query artifact: strict nDCG differed on 4 queries, while broad recall differed on 8 and broad nDCG on 3. The public intent-level table above was independently reconciled: its strict precision/recall/MRR and assistant-graded nDCG values match the recomputation. A corrected per-query calculation is retained privately alongside the original; the original was not overwritten. These remain AI-only exploratory metrics, not human relevance evidence.

## Interpretation and limitations

- Theater-setting formulations retrieved staged-performance thumbnails for their top-ranked results. The baseline and activity-dominant variants returned studio-rehearsal thumbnails, with no strict match in their Top-10 results. This suggests a wording-sensitive failure mode in this single generation; it does not establish a product-wide defect.
- Public-square architectural and activity formulations returned direct plaza matches more often than the concise formulation. The original baseline retrieved some direct matches lower in its Top-10 list; the concise formulation had only one direct match in the returned list.
- The initial 39-frame Top-10 union remains retrieval-biased. The later full-59 pass removes that candidate-selection bias for the existing index frame pool, but not the post-ranking timing or same-AI-reviewer limitation. A separate blinded pack covers all 59 thumbnails; its 177-row human template remains blank. The Owner accepted the disclosed post-run timing for exploratory diagnosis only and rejected prospective-benchmark or Gate-acceptance treatment. Preserve the frozen protocol, rankings, timestamps, and provenance. No human labels are accepted and `GOLD_ACCEPTED` remains false. A private local review page is ready; it shows each image once with all three intents and exports the required CSV after completion.
- Historical labels were not reused because the exact source revision bridge was not established. The historical query study informed hypotheses only.
- Metadata-only frame baseline is non-informative for this single-source generation unless a separately valid candidate/gold construction demonstrates otherwise; no comparative baseline score is claimed.

## Engineering and delivery

- The offline retrieval-metric adapter is separate from Gate-0 evaluation. Reviews led to fail-closed handling of incomplete-pool no-positive cases, unjudged ranked items, duplicate judgment/ranking rows, and undeclared query IDs. Ten focused adapter tests pass.
- No tokenizer, preprocessing, model, index, or retrieval-ranking behavior change was made. No measured product defect has been established, so the product outcome is **NO_PRODUCT_CHANGE**.
- Remaining acceptance: a human reviewer must complete the blinded full-59 review pack, followed by explicit Owner disposition of the labels. The Owner may be the reviewer; reviewer independence must be recorded honestly. The retrospective timing disposition is already accepted for exploratory diagnosis only, not as a prospective benchmark or Gate acceptance. Independent code review found no additional findings after the final guards. An earlier hosted CodeScene quality gate failed on evaluator complexity; no score-driven refactor cycle was started. At the last hosted-check observation, PR head `ad1a91f7` had a CodeScene failure; no score-driven refactor cycle was started, and other hosted checks were not observed.

Private file locator and exact identifiers are intentionally omitted from this repository report. See the locally retained private evidence root known to the Owner.
