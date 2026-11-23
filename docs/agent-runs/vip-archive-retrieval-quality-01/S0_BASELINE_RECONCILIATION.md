# S0 Baseline Reconciliation — VIP/ARCHIVE-RETRIEVAL-QUALITY/01

**Record type:** bounded baseline reconciliation; no new inference or media processing.
**Historical run:** `20261123T193500+0300-siglip2-authentic`
**Immutable archived source:** PR #325 evidence commit `b6dfa719ea981ef0cc5902dc6b45d93ce249b497`, directory `docs/agent-runs/vip-authentic-pilot/runs/20261123T193500+0300-siglip2-authentic/`.
**Baseline code identity:** `d1b4c0f54f5e70d2964d78c942396009f089daea` (as recorded in `run.json`).
**Reconciliation code base:** `9ac97331f4a63902d9f0eb292c18126e888827ac`.

## Reconciled run facts

| Claim | State | Recorded evidence |
|---|---|---|
| Pinned model and weights | MEASURED | `run.json`: `google/siglip2-base-patch16-224`, revision `75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2`; recorded weights SHA-256 `612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b`. |
| Runtime | MEASURED / partly NOT_OBSERVED | Python 3.14.9 ARM64, Transformers 5.17.0; CPU and MPS smoke records passed and indexing used MPS. Original run record does not capture PyTorch version; it is not backfilled from a later environment. |
| Index coverage | MEASURED | Recorded progression: 1 source / 18 samples, 3 / 37, then 15 / 139; final 15 source rows COMPLETE, zero failed sources. Generation ID `97a2e5f77402eca11eb16ecccc936ff123acafc27c1b10634bb2dd0e3c7e685e`; sampling policy `coarse-pts-4.5s` v1. |
| Retrieval | MEASURED | Five queries, top-5, 25 result rows. The archived review reconciled all 25 rows to query JSON and stored sample rows by rank, score, stream, integer PTS and rational timebase. Retrieval relevance was described as mixed; no owner labels or human-gold evaluation exist. |
| Selected images | MEASURED with limits | The archived review records 15 1080×1080 source-frame derivatives and 15 224×224 `MODEL_INPUT_RECONSTRUCTED_VIEW` images. Pairing was reviewed against stream/PTS. Reconstructed views are not proof of byte/pixel identity with the original inference tensor. |
| Timings | MEASURED / NOT_OBSERVED | Recorded: CPU smoke 3.402 s, MPS smoke 3.304 s, one-source index 9.066 s. Three-source indexing, 15-source indexing and retrieval duration are NOT_OBSERVED. Post-run image derivation timings are separate from original-run timings. |
| Resource use | NOT_OBSERVED | Original-run peak memory, peak disk and throughput were not captured. |
| Stop and downstream work | MEASURED / NOT_OBSERVED | Full 130-source expansion was BLOCKED with `UNRESOLVED_RUNTIME_CONTRACT_AND_MIXED_VISUAL_RELEVANCE`. Reels proposals: 0. Premiere import/edit/save/reopen: NOT_OBSERVED. |

## Preserved runtime warning

The archived run recorded `bos_token_id=49406`, `eos_token_id=49407`, and `vocab_size=32000`. The archive classifies this as `UNRESOLVED_RUNTIME_CONTRACT`. CPU/MPS smoke and indexing succeeded, but semantic impact on rankings is NOT_OBSERVED. The original warning remains in the historical archive; this baseline does not resolve it or assert a quality failure/pass.

## Evaluation-correctness discrepancy

The frozen protocol `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` specifies that P@k divides by the number returned when fewer than k candidates exist, and requires the denominator to be disclosed. Historical `experiments/retrieval_quality/metrics.py` divides by fixed k. The existing test fixture in `tests/retrieval_quality/test_metrics.py` creates **11 candidates** (two tied rank-1 rows plus nine more), so its P@5/P@10 assertions do not exercise an underfilled top-K and do not distinguish the denominator rules. This is a confirmed protocol/adapter gap; the historical adapter, its tests, and prior results remain unchanged. A versioned evaluator must add a discriminating test with exactly two returned candidates and assert P@5=P@10=1.0 with denominators 2, while fixed-k counterfactuals are 0.4 and 0.2. The new evaluator also reports the R@10 positive-count denominator and the nDCG@10 ideal-DCG denominator; both are unavailable when the judged pool is incomplete.

## Evidence limits and privacy

The archived manifest records 43 payload files totaling 3,301,306 bytes (control files excluded by its stated accounting). Per-stage original-run timestamps, some exit codes, three-stage durations, and resource peaks are absent as listed above; this reconciliation does not infer or fabricate them. Source names, absolute paths, fingerprints/crosswalks, query text, media, embeddings, and private local mappings are intentionally omitted from this repository document. The historical archive and its manifest remain unmodified.

## Next bounded work

Proceed only with the synthetic/infrastructure tasks authorized for `VIP/ARCHIVE-RETRIEVAL-QUALITY/01`: synthetic indexing-integrity tests; a new versioned evaluator while preserving the historical adapter; PRE-RUN/IN-RUN/POST-RUN recorder and synthetic readiness tests; synthetic split-manifest algorithm/tests; and a synthetic manual-publisher state contract. No real-media work is authorized by this record.
