# Three-Way Benchmark Execution Protocol

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`
**Repair revision:** r2 documentation-repair candidate (BQ register run-20261020-root-d-gate1-prep-repair)

## Purpose

Execute the three candidates under one frozen comparison envelope and preserve enough evidence to audit every result.

## Hard Preconditions

Before Run 1:

- all three candidates are independently verified;
- corpus manifest is frozen;
- source-native sample plan is frozen;
- query set is frozen;
- annotation guide is frozen;
- metrics/statistical protocol is frozen;
- performance/resource protocol is frozen;
- winner rules are frozen;
- `B16_PRE_EXECUTION_FREEZE_CHECKLIST.md` is complete with `FROZEN_AND_READY_FOR_AUTHORIZED_EXECUTION`;
- benchmark software/code SHA is frozen;
- execution authorization for the benchmark media is current.

## Benchmark Identity

Assign:

- `benchmark_id`;
- `benchmark_protocol_version`;
- `benchmark_protocol_digest`;
- `corpus_version`;
- `query_set_version`;
- `judgment_protocol_version`;
- `relevance_protocol_digest`;
- `metrics_protocol_digest`;
- `performance_protocol_digest`;
- `winner_rules_digest`;
- `result_schema_version`;
- `result_schema_digest`;
- `corpus_manifest_digest`;
- `sample_plan_digest`;
- `sample_plan_artifact_digest`;
- `query_set_digest`;
- `judgment_set_digest`;
- `judgment_join_digest`;
- `sampling_policy_id`;
- `sampling_policy_digest`;
- `selected_stream_policy_digest`;
- `sample_identity_table_digest`;
- `frame_extraction_manifest_digest`;
- `run_manifest_template_version`;
- `run_manifest_template_digest`;
- `digest_algorithm`;
- `canonicalization_version`;
- `estimand_plan`;
- `adequacy_verdict`.

`corpus_manifest_digest`, `sample_plan_digest`, `sample_plan_artifact_digest`, `query_set_digest`, `sampling_policy_id`, and the identity-table/frame-extraction digests are frozen at the B16 pre-execution freeze. `judgment_set_digest` is recorded as `DEFERRED_TO_PRE_METRICS_FREEZE` until the B16 §K block is completed, then replaced with its computed value.

All digests in this protocol follow `B18_DIGEST_CANONICALIZATION.md` (`digest_algorithm: sha256`, `canonicalization_version: vip-c14n-v1`) — `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (DG1); frozen at B16 pre-execution freeze after real corpus/model evidence.

Any substantive change to any of these creates a new benchmark version.

## Identity, Sample-Frame and Judgment Join

- `sample_id` is the canonical sample key and is authoritative in the B17 sample plan.
- `hit_id` is a derived alias, never an independent key: `hit_id == query_id + ":" + sample_id`.
- `source_id` alias equality holds: `B10.hit.source_id == B06.pseudonymous_source_id == B17.pseudonymous_source_id`.
- The cross-arm identity tuple has exactly nine fields: `(sample_id, pseudonymous_source_id, source_revision_or_digest, selected_stream, sample_ordinal, pts, time_base_num, time_base_den, sampling_policy_id)`. It is built from the frozen B17 sample plan per arm's index manifest — not from retrieved hits — sorted by `sample_ordinal` ascending, canonicalized under domain `identity:sample-table`, and must yield an identical SHA-256 (`sample_identity_table_digest`) across all three arms. `sample_ordinal` remains authoritative in B17 and is joined for the identity table; per-hit rows reference `sample_id` only. The `selected_stream` value domain is `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (N2); frozen at B16 pre-execution freeze after real corpus/model evidence.
- Judgment join: primary key `(query_id, sample_id)`; exactly one effective judgment per key — `ADJUDICATED` if present, else the agreed single reviewer grade, else `unresolved` and `BLOCKING`; left-join the effective judgment onto each arm's retrieved hits; assert zero unjoined retrieved hits. A retrieved hit with no judgment is a defect; pool depth equals retrieval depth equals 20, so every retrieved hit must be judged (`JUDGED` or `NOT_JUDGABLE`). `NOT_JUDGABLE` removes the sample from `N_common` and is never imputed as 0. The join artifact is digested as `judgment_join_digest` under domain `join:judgment`.

## Candidate IDs

Use stable IDs:

- `VIP_V1_BASE`
- `VIP_V2_BASE`
- `VIP_V2_SO400M`

Do not expose these IDs to relevance annotators during blinded judging.

## Phase 1 — Validate Frozen Inputs

Before any candidate run:

1. verify corpus manifest digest;
2. verify B17-compatible sample-plan digest;
3. verify query-set digest;
4. verify benchmark-protocol digest;
5. verify relevance-protocol digest;
6. verify metrics-protocol digest;
7. verify performance-protocol digest;
8. verify winner-rules digest;
9. verify result-schema version and digest;
10. verify candidate code/model/runtime identities;
11. verify index root isolation;
12. verify no candidate index contains vectors from another semantic space.

Stop on mismatch.

## Phase 2 — Build Candidate Indexes

For each arm:

1. use the same source revisions;
2. consume the same ordered source-native sample positions;
3. generate candidate-specific embeddings;
4. build a fresh isolated benchmark index;
5. record semantic-space ID;
6. record generation/index identity;
7. record row count;
8. record failures without substitution.

Do not replace an unprocessable frozen sample with a nearby frame.

## Phase 3 — Validate Index Equivalence Envelope

Before retrieval:

- source set matches;
- source revisions match;
- expected sample IDs match;
- row count differences, if any, are explained by recorded candidate failures;
- sampling-policy identity matches;
- no silent row loss occurred.

If unexplained row differences exist, the benchmark is `BLOCKED` pending investigation.

## Frame Extraction Contract

Frame identity is frozen at the canonical decoded-frame level. Per-arm preprocessing (resize, normalize, color conversion for model input) stays in each arm's `image_preprocessing_digest` and never changes the frame identity contract.

Freeze before execution:

- extractor id / version / build and binary identity;
- demux/decoder flags and decoder identity;
- stream-mapping rule and tie-break for multi-stream sources;
- seek policy;
- PTS/timebase semantics (nominal-FPS inference is still forbidden; do not infer a frame rate that is not observed);
- pixel contract `rgb24`;
- canonical resolution (width x height) — `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (NF1); frozen at B16 pre-execution freeze after real corpus/model evidence;
- decode determinism (`threads: 1`, fixed flags).

Per-sample frame identity is recorded in the new `B17a` frame-extraction manifest keyed by `sample_id` (B17 columns stay unchanged), with a per-sample `frame_pixel_digest` under the B10 v3 hit contract. The top-level `frame_extraction_manifest_digest` binds the frozen `B17a` artifact and must be equal across arms.

## Phase 4 — Execute Quality Queries

For every frozen query:

- request Top-20 results from each candidate;
- preserve full rank order 1–20;
- preserve candidate-local raw similarity score for audit only;
- preserve stable hit/sample identity;
- preserve query `analysis_cluster_id`;
- preserve source ID and PTS/timebase;
- record failures/short result lists.

Top-20 is the **pool depth** for relevance judging.

Headline metrics remain defined at K=1, 5, and 10.

## Phase 5 — Build the Blinded Relevance Pool

For each `query_id`:

1. union Top-20 results from all three candidates;
2. deduplicate identical sampled items by stable hit/sample identity;
3. remove candidate/model origin;
4. randomize annotation presentation order using a recorded seed;
5. export the blinded annotation set.

Do not expose raw similarity scores to annotators.

## Phase 6 — Annotate and Adjudicate

Apply `B05_RELEVANCE_AND_ANNOTATION_GUIDE.md`.

Preserve:

- original reviewer judgments;
- adjudication flags;
- adjudicated final values;
- reviewer IDs/pseudonyms;
- annotation seed/version.

After final judgments are frozen, rejoin them to candidate rankings.

## Phase 7 — Compute Quality Metrics

Apply `B07_METRICS_AND_STATISTICAL_PROTOCOL.md`.

Required headline outputs:

- Success@1;
- Success@5;
- Success@10;
- pooled nDCG@10 or exhaustive nDCG@10 as applicable;
- Recall@5/10 only for eligible ground-truth modes;
- Irrelevant@5/10;
- editorial usefulness summaries;
- Turkish/English paired analysis;
- category/difficulty diagnostics;
- paired cluster-bootstrap intervals/deltas.

## Phase 8 — Performance and Resource Runs

Apply `B08_PERFORMANCE_AND_RESOURCE_PROTOCOL.md`.

Use the predeclared rotating candidate order.

Performance runs must not change retrieval-quality inputs.

## Phase 9 — Reproducibility Check

At minimum:

- rerun the frozen query set for each candidate against the same built index;
- verify deterministic rank/output behavior where the candidate contract expects determinism;
- record any nondeterminism.

For repeated indexing, verify semantic-space and generation identities remain attributable even if run IDs differ.

## Determinism Rerun

Rerun each arm on its own built index over the frozen query set. The comparison key is the ordered `hit_id` sequence per `(query_id, arm)`. Record `determinism_rerun_count` and any nondeterminism (rank change, shorter list, or differing hit set) in the run manifest. A determinism rerun must not rebuild the index or change retrieval-quality inputs.

## Phase 10 — Provisional Rule Outcome, Audit, and Final Decision

Only after:

- relevance judgments are frozen;
- metric computation is complete;
- operational measurements are complete;
- `B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md` is complete.

Then:

1. apply `B13_WINNER_DECISION_RULES.md` mechanically to compute a **provisional** outcome;
2. complete `B15_BENCHMARK_AUDIT_CHECKLIST.md`, including verification that the B13 rule was applied correctly;
3. if B15 returns `AUDIT_PASS_DECISION_ELIGIBLE` or `AUDIT_PASS_WITH_NONBLOCKING_LIMITATIONS`, publish the provisional outcome as the final benchmark decision;
4. if B15 returns `AUDIT_FAIL_RERUN_REQUIRED` or `AUDIT_BLOCKED`, do not publish a winner; follow the audit outcome.

Do not create a new metric or tie-breaker to resolve an inconvenient result.

This ordering avoids a circular gate: B15 may audit the mechanically computed rule outcome without requiring that outcome to have already become the final project decision.

## Deterministic Tie-Breaking

For equal similarity scores within one candidate, use a predeclared stable secondary key.

Preferred default:

`stable hit/sample ID ascending`

If the current implementation already has a different deterministic tie-breaker, record and freeze it before execution.

Never break ties manually using relevance.

## Missing Results

If a candidate returns fewer than requested Top-20 hits:

- preserve the shorter list;
- record the reason if known;
- do not backfill from another run;
- apply metric missing-rank rules.

If the index itself is incomplete because of a candidate failure, flag the candidate/run for audit.

## Candidate Run Order

Quality retrieval may be run in any fixed order because results should be deterministic.

Performance repetitions must use the rotating order in B08.

Record actual order in every run manifest.

## Contamination Controls

Do not:

- tune query wording per candidate;
- tune Top-K per candidate;
- change sample positions per candidate;
- change relevance threshold per candidate;
- expose candidate identity during blinded annotation;
- compare candidate raw cosine magnitudes;
- rerun only the losing candidate after protocol changes.

## Run-Manifest / Result Digest Ordering

Avoid circular provenance references.

Required ordering:

1. finalize the candidate run manifest after the run configuration/results references are known;
2. compute the immutable run-manifest digest;
3. build the analyzed result artifact under `B10_result-schema.json` v3 and include that run-manifest digest;
4. the run manifest may contain a non-hashed result artifact reference, but must not embed the result artifact digest if the result itself embeds the run-manifest digest.

This creates a directed provenance chain rather than an impossible digest cycle.

## Output Files

Each benchmark execution should produce:

- one run manifest per candidate/run;
- raw ranked result records;
- analyzed result artifacts validating against `B10_result-schema.json` v3;
- blinded pooled annotation input;
- frozen relevance judgments;
- metric output;
- performance/resource output;
- benchmark report;
- benchmark audit checklist.

## Invalid-Run Rule

Mark a run `INVALID` if:

- wrong corpus/query/protocol digest used;
- wrong candidate model/runtime identity used;
- semantic-space mixing occurred;
- sample positions differ without predeclared reason;
- candidate identity leaked into required blinded annotation;
- post-hoc protocol change affected only some arms.

Preserve invalid-run evidence; do not silently delete it.
