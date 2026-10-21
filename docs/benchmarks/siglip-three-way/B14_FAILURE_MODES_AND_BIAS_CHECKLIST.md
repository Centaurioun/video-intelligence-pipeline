# Benchmark Failure Modes and Bias Checklist

**Information state:** `TEMPLATE` + `NOT_AUTHORIZED_FOR_EXECUTION`

**Repair revision:** r2 documentation-repair candidate (BQ register run-20261020-root-d-gate1-prep-repair)

## Usage

Complete before final winner interpretation.

Status:

- `PASS`
- `FAIL`
- `NOT_APPLICABLE`
- `UNRESOLVED`

Any unresolved Critical issue blocks a winner decision.

## A. Corpus Bias

- [ ] A01 No source was selected because a candidate was already known to perform well/poorly on it.
- [ ] A02 Performance-structure coverage is documented.
- [ ] A03 Framing coverage is documented.
- [ ] A04 Lighting/stage-density coverage is documented.
- [ ] A05 Domain/style coverage is documented.
- [ ] A06 No near-duplicate family dominates source count.
- [ ] A07 No single source dominates total duration/sample count without predeclared handling.
- [ ] A08 Source exclusions and reasons are preserved.
- [ ] A09 Protected-media authorization covers every selected source.

## B. Sampling Confounding

- [ ] B01 Same sampling policy used for all candidates.
- [ ] B02 Same measured source-native sample positions used where technically applicable.
- [ ] B03 No candidate silently substituted nearby frames.
- [ ] B04 Row-count differences are fully explained.
- [ ] B05 No nominal-FPS frame inference was used for VFR exact positions.
- [ ] B06 Frozen sample positions validate against the B17-compatible sample-plan artifact and digest.

## C. Query Bias

- [ ] C01 Query set frozen before comparative interpretation.
- [ ] C02 Turkish and English coverage documented.
- [ ] C03 Difficulty coverage documented.
- [ ] C04 Query taxonomy is not dominated by easy/generic object/color queries.
- [ ] C05 Domain-specific queries were defined from corpus content, not model outputs.
- [ ] C06 No losing-candidate query wording was revised post hoc.
- [ ] C07 Compound queries remain interpretable and adjudicable.
- [ ] C08 Matched Turkish/English concept pairs share one `analysis_cluster_id`; unmatched queries use singleton clusters.

## D. Relevance / Annotation Bias

- [ ] D01 Candidate/model origin hidden during required blinded judging.
- [ ] D02 Raw similarity scores hidden from annotators.
- [ ] D03 Result pool randomized with recorded seed.
- [ ] D04 Relevance threshold frozen.
- [ ] D05 Original reviewer judgments preserved.
- [ ] D06 Adjudication process documented.
- [ ] D07 Reviewer identity/expertise limitations documented.
- [ ] D08 Specialized movement terms do not exceed what single-frame evidence supports.
- [ ] D09 Unjudged pooled items were not silently treated as exhaustive ground truth.
- [ ] D10 Reviewer-agreement diagnostics were computed before adjudication when multiple reviewers were available.

## E. Metric Bias

- [ ] E01 Success@K is not mislabeled Recall@K.
- [ ] E02 Recall@K only uses exhaustive/complete target-set queries.
- [ ] E03 Pooled nDCG is labeled as pooled when appropriate.
- [ ] E04 Macro query-level aggregation is primary.
- [ ] E05 Not-computable queries are counted/reported.
- [ ] E06 Pairwise deltas use identical query IDs.
- [ ] E07 No new metric was introduced after viewing results to favor a candidate.
- [ ] E08 Winner thresholds/formulas match the frozen B13 version.
- [ ] E09 Actual denominator-derived practical-equivalence/guardrail bands were frozen in B16 before comparative interpretation.
- [ ] E10 Bootstrap resampling used `analysis_cluster_id`, preserving matched-language pairs within clusters.

## F. Operational Benchmark Bias

- [ ] F01 Same hardware used for comparative performance or differences disclosed.
- [ ] F02 Same runtime envelope used where technically possible.
- [ ] F03 Candidate performance order was rotated.
- [ ] F04 Warm-query measurements excluded warm-up calls.
- [ ] F05 Cold and warm latency are not mixed.
- [ ] F06 Index-build repetitions/fallback protocol applied consistently.
- [ ] F07 Thermal/cooldown policy documented.
- [ ] F08 OS cache state is not overstated.
- [ ] F09 Failed/OOM runs are preserved rather than discarded.
- [ ] F10 MPS fallback-related environment variables are recorded.

## G. Semantic-Space Contamination

- [ ] G01 Each candidate has separate semantic-space identity.
- [ ] G02 Each candidate has isolated index/generation identity.
- [ ] G03 Query embeddings come from the same candidate space as image vectors.
- [ ] G04 Equal 768-D width was never treated as compatibility.
- [ ] G05 Raw cosine magnitudes were not compared across candidates as quality.

## H. Leakage / Post-Hoc Adaptation

- [ ] H01 Corpus frozen before comparative output inspection.
- [ ] H02 Query set frozen before comparative interpretation.
- [ ] H03 Relevance rubric frozen.
- [ ] H04 Metrics/statistical protocol frozen.
- [ ] H05 Winner rules frozen.
- [ ] H06 Any post-freeze change created a new benchmark version.
- [ ] H07 All affected candidate arms were rerun after a substantive protocol change.

## I. Sensitivity / Dominance

- [ ] I01 Leave-one-source-out winner sensitivity checked.
- [ ] I02 Leave-one-category-out sensitivity checked.
- [ ] I03 Turkish/English candidate ordering compared.
- [ ] I04 Pooled vs exhaustive/target-set subsets compared.
- [ ] I05 Winner is not driven by one anomalous query/source without explicit acknowledgment.

## J. Identity, Judgment, and Envelope Integrity

- [ ] J01 Held-out boundary leakage checked: no frozen/prior-use overlap and no near-duplicate group straddles the held-out boundary (`BQ-03`).
- [ ] J02 Cross-arm sample identity equality checked: the 9-field identity tuples are byte-identical across all three arms and `sample_identity_table_digest` matches (`BQ-02`).
- [ ] J03 Frame-extraction / pixel drift checked: extractor identity, per-sample `frame_pixel_digest`, and the top-level `frame_extraction_manifest_digest` agree across arms at canonical decoded-frame level (`BQ-09`).
- [ ] J04 Envelope mismatch checked: `ENVELOPE_EQUAL` evaluated for all three pairs; any `ENVELOPE_MISMATCH` voids cost comparison and is disclosed (`BQ-08`).
- [ ] J05 Conflicting effective judgments checked: no `(query_id, sample_id)` carries two conflicting effective grades (`BQ-02`, `BQ-05`).
- [ ] J06 Unjudged retrieved hits checked: every retrieved hit carries a defined `judgment_status` (`JUDGED` or `NOT_JUDGABLE`) and no query result reports `judgment_join_status=JOIN_FAILED`; `NOT_JUDGABLE` items are excluded from `N_common`, never imputed 0 (`BQ-02`, `BQ-05`).

## Final Bias Status

- [ ] `NO_MATERIAL_BIAS_FOUND`
- [ ] `NONBLOCKING_LIMITATIONS_PRESENT`
- [ ] `MATERIAL_BIAS_REQUIRES_NEW_BENCHMARK_VERSION`
- [ ] `UNRESOLVED_BLOCKER`

Record all nonblocking limitations in the benchmark report.
