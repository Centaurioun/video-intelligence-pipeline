# VIP Archive Retrieval Quality Goal — Design Specification

**Status:** Owner-approved conversational design; written specification awaiting review
**Goal ID:** `VIP/ARCHIVE-RETRIEVAL-QUALITY/01`
**Base observed:** `be6b1dbae808dfccf335aed11c342153ca263970`
**Date:** 2026-11-23

## 1. Purpose and decision

The goal is to establish whether the existing local video index preserves deterministic source/frame/model identity, whether semantic frame retrieval finds relevant visual content under an independently reviewable evaluation, and whether measured changes improve those outcomes without confusing frame retrieval with temporal-event retrieval. The primary success measure is independently supportable evidence of indexing integrity and retrieval improvement, not more indexed files or more code.

The selected strategy is **B: validate the benchmark and improve under controlled comparisons, then scale**. Preserve the historical RQ/01 protocol, outputs, and 177-row review material as immutable historical evidence. New evaluation, corrected metric behavior, and new labels must be versioned separately. The PR #325 pilot is an immutable baseline, not accepted accuracy evidence.

Priority order:

1. Deterministic indexing integrity.
2. Semantic retrieval correctness and measurable quality.
3. Sampling and temporal coverage.
4. Reliability, reproducibility, and controlled scale-out.

Reels, Premiere Pro, timeline interchange, rendering/export, and Gate 3 implementation are outside this goal. No model selection/change, model download, inference, real-data indexing, infrastructure expansion, or Gate promotion is authorized by this design document. A future real-data task must use the authorized source scope and explicitly satisfy the evidence readiness gates below.

## 2. Design constraints and existing baseline

### 2.1 Existing authentic run

The PR #325 run is recorded at `docs/agent-runs/vip-authentic-pilot/runs/20261123T193500+0300-siglip2-authentic/`. Its `run.json`, `stages.json`, `events.jsonl`, `timings.json`, `environment.json`, `queries.csv`, `retrieval-results.jsonl`, `warnings.md`, `evidence-manifest.json`, `gallery.md`, and `REVIEW.md` report a pinned SigLIP2 Base revision and verified weights, CPU and MPS inference, 15 indexed sources, 139 samples, a 4.5-second sampling interval, five queries, and 25 ranked results. Fifteen source-resolution frames and fifteen reconstructed model-input views were derived after the run. Retrieval quality was mixed. The BOS/EOS warning remained unresolved, and no human-accepted semantic score exists.

The run's post-run images must remain labeled as post-run derived evidence. They can support later visual inspection when their source and PTS correspondence is verified, but they do not retroactively prove the exact tensor or source decode observed during original inference. The run does not establish a human-gold benchmark, Gate acceptance, temporal event localization, or Premiere editability.

### 2.2 Historical retrieval-quality study

`docs/agent-runs/vip-retrieval-quality-01/APPROVED_DESIGN.md`, `QUERY_AND_LABEL_PROTOCOL.md`, `RESULTS_SUMMARY.md`, and `TOKENIZER_AND_RUNTIME_RECONCILIATION.md` remain relevant historical controls. The 177-item human review remains unaccepted and blank; historical assistant labels are exploratory. Preserve all original protocol text, outputs, rankings, and labels. Any new protocol is separately versioned and does not rewrite historical claims.

The frozen query protocol requires two independent reviewers, adjudication when required, Owner disposition, candidate-pool completeness, query/result blinding where feasible, neutral candidate IDs, and explicit denominator/completeness reporting. Owner-only labels are `OWNER_EXPLORATORY_LABELS`; temporary AI assessments and technical diagnostics may guide engineering but cannot be called human gold or official semantic accuracy.

### 2.3 Repository capabilities and verified gaps

Existing implementation should be reused where contract-compatible:

- `experiments/persistent_local_index/model_space.py` defines generation/model-space identity, including sampling interval.
- `experiments/persistent_local_index/indexer.py::index_one_source` stages a source snapshot, computes SHA-256, probes a stream, samples frames, persists integer PTS and rational timebase, embeds frames, and appends indexed rows. Its comments explicitly state that locator rechecks are change detection and do not atomically bind the external locator to the database commit.
- Persistent-index storage and generation provenance already validate generation receipts and committed vector/database state; later work must confirm exact schema behavior and test each binding rather than assume complete end-to-end integrity.
- `experiments/retrieval_quality/metrics.py::evaluate` validates query/generation digests, rejects duplicate ranked candidates and judgments, retains unjudged/no-positive states, and computes ranking metrics against judged pools.
- `src/vip_fvs/multi_source_retrieval.py` and `src/vip_fvs/core_generation_evidence.py` represent source, generation, stream, PTS/timebase, and retrieval-candidate evidence; inspect and reuse only fields whose semantics are verified for the target evaluation.
- Existing RQ/01 query/label documents and metric tests are the historical contract and regression reference.

**Confirmed S0 technical gap — P@k denominator mismatch:** `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` specifies that if fewer than *k* candidates are returned, P@k divides by the number returned and discloses that denominator. `experiments/retrieval_quality/metrics.py::evaluate` currently divides by *k* in all cases. The existing `tests/retrieval_quality/test_metrics.py::run` helper creates 11 ranked candidates (two tied at rank 1 plus nine more), so its P@5/P@10 assertions do not distinguish fixed-*k* from returned-count denominators. A discriminating underfilled-top-K regression test is currently missing. The source and protocol mismatch is verified; the tests do not independently demonstrate it. Do not edit or silently reinterpret the historical protocol, old adapter, tests, or prior results. S0 records the mismatch and its affected historical/current scope. A corrected evaluator must be separately versioned and pass explicit regression cases before it is used for a new accepted evaluation.

**Unresolved runtime issue:** The historical BOS/EOS IDs (49406/49407) versus vocabulary-size warning appeared in successful runs. The effect on tokenization, embeddings, or rankings remains `NOT_OBSERVED`. Do not suppress it or call it benign without runtime evidence.

**No accepted semantic-quality score exists.** Existing exploratory metrics, assistant labels, and the 15-video authentic pilot can inform hypotheses, but cannot establish official retrieval accuracy.

## 3. Evidence and identity model

### 3.1 Deterministic index integrity

Each future indexed sample and result must be traceable through this chain:

`run → source revision/byte digest → selected video stream → decoded sample → integer PTS + rational timebase → preprocessing identity → model/checkpoint/processor identity → embedding row and vector artifact → query identity → ranked candidate and score → judgment/evidence disposition`

The records should bind at minimum:

- run, attempt, parent run when applicable, stage/event IDs, generation ID, code SHA, branch, and dirty/clean status;
- source opaque alias, immutable source revision or byte digest, byte count, stream index and stream metadata;
- frame/sample opaque ID, integer source-native PTS, rational timebase, decoder/probe identity, and any seek/decode uncertainty;
- preprocessing parameters and digest, model ID/revision/weight digest, processor/tokenizer identity, runtime/library versions, and CPU/MPS backend;
- embedding row identity, dimension, dtype, normalization/profile, vector artifact digest, and generation manifest/receipt references;
- query set/version/digest, exact result ordering rule, candidate/source binding, unrounded score, and evidence/judgment status.

No sample timestamp is a cut boundary. A frame-level semantic match is a point observation, not a temporal interval. No nominal-FPS conversion may replace native PTS/timebase for VFR media.

The “zero verified source/frame association errors” target is measured over a stated and independently rechecked sample, not asserted for every future source based on synthetic tests. Tests must include altered-source detection, stream mismatch, PTS/timebase mismatch, row/vector permutation or truncation, duplicate-source locations, interrupted append/recovery, stale/incomplete manifest, and exact generation/spec mismatch. A detected mismatch fails closed and is retained in the evidence record.

### 3.2 Evidence status and evidence class

Use the repository's canonical evidence classes only where an assertion has that support: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. Availability or execution statuses such as `NOT_OBSERVED`, `PENDING`, and `BLOCKED` remain statuses, not evidence classes. Every material assertion identifies its evidence source and status. Post-run reconstructed model views remain explicitly labeled reconstructed; they are not represented as the exact original input tensor unless bitwise/transform equivalence is proven.

### 3.3 Evidence instrumentation gate

**Evidence instrumentation is mandatory measurement readiness before any new real benchmark or comparative inference experiment.** The future implementation must produce and verify, before experiment execution:

- run identity, code/environment/model/generation identity and safe parameter summary;
- event start/end wall time plus monotonic elapsed timing where measurable;
- source, stream, PTS/timebase, sample, query, and artifact provenance;
- stdout/stderr or structured events, exit state, warning/error/refusal codes, and retry/recovery events;
- CPU/MPS selection, load/inference/index/query timings, memory/resource measures when actually observable, and disk/throughput measures when available;
- machine-readable manifest and digests, schema validation, and explicit `NOT_OBSERVED` for unavailable measurements;
- exact two-layer retention: `LOCAL_FULL_EVIDENCE` for complete restricted records and `GITHUB_REVIEW_BUNDLE` for a reviewed allowlist of sanitized, independently readable records and selected visuals.

The existing PR #325 archive workflow and provenance/manifest patterns should be reused before proposing another logging framework. A dry-run against non-sensitive fixtures may validate instrumentation; it is not an experiment result. The evidence gate must fail closed when identity, event records, or required artifacts are missing or mismatched. Human review can remain pending for exploratory engineering, but instrumentation cannot be skipped for new real benchmark/comparison runs.

This design approval does not authorize immediate logging-system implementation or real experiments. The implementation plan and any subsequent execution authorization remain separate steps.

## 4. Evaluation design

### 4.1 Versioning, pre-registration, and leakage control

Create a new versioned evaluation protocol without mutating RQ/01. Before rankings are generated, freeze and digest:

- query text/forms and intent/category assignment;
- development and held-out source/session groups;
- eligible candidate pools and pool-completeness rules;
- strict/broad relevance rubrics, graded scale where used, negative controls, and reviewer packet rules;
- metric formulas, tie ordering, aggregation, missing/zero/unjudged handling, and success/stop criteria;
- model/index/sampling baselines and controlled-change comparisons.

Do not define success after observing the best development score. Define the comparison rule and practically meaningful improvement criterion prospectively. Report all frozen queries, including no-positive, zero-result, failed, and unjudged cases; do not choose only successful queries. Development tuning is restricted to development sources/queries. Held-out groups remain untouched until a candidate configuration is frozen.

Prevent data leakage by grouping by source video, recording/session/occurrence lineage where known, exact duplicate byte digests, and any verified near-duplicate relation. All related or duplicate images from one source group stay in one split. If relationships cannot be established, mark leakage risk and do not claim an independent holdout. Query paraphrases and near-identical formulations derived from a base intent belong to one split group. Opaque split maps stay in restricted local evidence.

Exploratory labels and temporary AI assessments are allowed to reveal failure modes and guide development when clearly labeled, preserved, and excluded from official acceptance. Formal accepted benchmark requires the existing independent human-review and adjudication conditions plus Owner disposition. Without that evidence, no official semantic-accuracy or Gate-promotion claim is permitted.

### 4.2 Metric rules and evaluator versioning

A new evaluator version must explicitly specify per-query strict and broad outcomes and preserve denominators and pool completeness. At minimum:

- **Positive result pool:** calculate P@1/5/10 and graded nDCG@10 using frozen definitions; include the actual denominator for every P@k.
- **Fewer than k returned:** under the new conformant protocol, divide by the number actually returned and report that denominator. If zero candidates are returned, define P@k as not computable for that query, retain the zero-result status, and include it in failure/coverage summaries rather than converting it silently to zero or dropping the query. This explicit zero-result disposition resolves an edge case for the new protocol; it does not reinterpret the historical protocol's denominator wording or historical results.
- **Missing result record:** if a frozen query has no execution/result record because a stage failed, output is absent, or the run was interrupted, classify it as `execution_missing` with metrics not computable and retain the failure/stop evidence. Do not equate missing output with a successfully completed query returning zero candidates. Missing rank positions, duplicate/non-positive ranks, or an incomplete rank list without an explicit zero-result disposition invalidate scoring for that query.
- **No eligible candidates / no results:** keep distinct from a complete judged pool with no relevant items. Preserve `zero_result`, `no_positive`, and `not_found_in_ranked_pool` as distinct populations; never infer one from another.
- **Unjudged candidate:** do not treat it as negative. Any ranked candidate without an applicable judgment makes the query ineligible for official scoring until judged or explicitly handled by the frozen protocol. Do not infer candidate-pool completeness from top-K retrieval.
- **Incomplete candidate pool:** Recall@k is not computable and must be reported `NOT_COMPUTABLE_INCOMPLETE_POOL`; never estimate recall from the returned list. nDCG ideal ranking uses only the declared judged eligible pool and reports its completeness and grade convention.
- **Ties:** use the frozen deterministic total order: descending unrounded score, then stable opaque candidate ID ascending. Missing scores, duplicate candidates, or unresolvable order invalidate scoring for that query and require recorded repair/stop disposition.
- **Aggregation:** retain per-query rows and macro-average only across the preregistered fixed query set for each intent, with all exclusions and denominators shown. Do not pool unequal query denominators without a separately specified summary.
- **First relevant rank/MRR:** first relevant rank is one-based; reciprocal rank is zero if none. Keep no-positive and unjudged populations distinct from a positive query with no relevant retrieved item.
- **Relevance axes:** strict and broad are scored separately. Graded nDCG documents its gain mapping; do not mix binary and graded conventions.

Regression fixtures must cover fewer than k results, exactly k, successful zero-result query, missing execution/result record, no-positive complete pool, unjudged ranked item, incomplete pool, duplicate candidate, duplicate query, missing score, tied score, deterministic tie break, missing rank positions, no relevant retrieved result, and incomplete-pool recall. The future implementation plan must explicitly include a discriminating underfilled-top-K regression fixture: with exactly two returned relevant candidates, the new rule yields P@5 = 2/2 = 1.0 (and P@10 = 1.0), unlike fixed-k values of 2/5 and 2/10. Also include a zero-result fixture, whose P@k is not computable under the new protocol and whose successful-zero-result status remains distinct from missing execution output. Test both valid metric outputs and required fail/stop behavior. Historical evaluator behavior may be tested as historical compatibility, but must not silently become the new conformant evaluator.

### 4.3 Query categories and baselines

The frozen query inventory should cover the goal's discovery categories: scene/environment; dancer count and group arrangement; visible action; costume and objects; stage/performance composition; hard negatives; and paraphrases of the same intent. Categories should include both static visual attributes and action/event requests, with distinct evaluation targets.

Compare retrieval to at least a transparent, model-independent baseline on the same frozen candidate pool. Candidate baselines should be selected during S2 based on current repository tooling; do not assume a new model, vector database, or infrastructure. Score source diversity separately from relevance (for example, source distribution in top-K and duplicate-frame concentration) so diversity is not misreported as accuracy.

## 5. Frame retrieval versus temporal-event retrieval

These are separate outcome families and must never share a success label or denominator:

1. **Frame-level semantic retrieval:** whether a sampled image is relevant to a frozen visual-content query. Report frame-level Precision/Recall and graded ranking metrics against judged frame candidates.
2. **Temporal event coverage/localization:** whether a video interval containing an independently identified event is sampled and whether the system's event interval overlaps the reference interval under a preregistered tolerance. Report event coverage and localization error separately.
3. **Sampling miss rate:** among independently identified eligible events in the sampled source set, the fraction not represented by a sample under the tested sampling policy. A miss is not a semantic retrieval false negative if the event was never available as a candidate; it is a sampling coverage miss.

Use independent event references created before model rankings, with source-native PTS/timebase and explicit uncertainty/tolerance. Event start/end intervals must come from frame-by-frame or other sufficiently precise human review, not from sampled-frame timestamps. A sampled PTS can show that one image was observed at that point; it cannot establish motion onset, offset, or duration.

The controlled sampling study compares the current 4.5-second interval with prospectively selected denser and/or adaptive alternatives on the same bounded source groups, with equivalent decode and PTS rules. Record candidate counts, event coverage, sampling miss rate, frame-level retrieval quality, compute/resource cost, and restart behavior separately. Do not select the winning policy after seeing only its strongest metric; freeze the multi-objective comparison and resource budget first.

## 6. Six adversarial refinement cycles

| Cycle | Initial proposal | Counterargument / failure case | Concrete refinement | Residual risk |
|---|---|---|---|---|
| 1. Data and evidence integrity | Use source hash, stream and PTS to bind candidates. | A hash does not prove the right stream/frame was decoded; interrupted writes or row/vector misalignment can preserve plausible metadata. | Specify the complete identity chain and adversarial mismatch/recovery tests; verify a stated real sample with source-native PTS. | Bounded real checks cannot prove all future files or decoders are error-free. |
| 2. Retrieval benchmark validity | Score top-K against reviewed items. | Retrieved-only pools bias Recall; post-ranking labels and unjudged-as-negative create optimistic or pessimistic artifacts; the current P@k implementation conflicts with the frozen protocol. | Freeze an eligible pool and queries first, version a conformant evaluator, keep no-result/unjudged/incomplete states explicit, and require regression fixtures. | Human labels may disagree; official acceptance requires time and adjudication. |
| 3. Sampling and temporal coverage | Compare 4.5 seconds to denser samples. | A denser frame set may improve apparent frame recall while still missing event boundaries; sampled points are not action intervals. | Add independently referenced PTS intervals, event coverage/localization and sampling miss-rate metrics; keep them separate from frame P/R. | Human event boundaries have uncertainty and finite study scope. |
| 4. Model/runtime and false matches | Investigate warning and retrieval false positives. | Suppressing the warning or changing model first confounds root cause; cosine scores are not probabilities. | Inspect actual tokenizer IDs, vocab/embedding rows, masks/pooling and checkpoint/processor identity; use hard negatives and controlled one-factor comparisons. | Findings may be specific to this pinned runtime, model, language, or archive. |
| 5. Performance, scale and recovery | Measure costs and expand when stable. | Full-archive indexing first may spend resources before trustworthy measurements exist; failures can leave partial state. | Require evidence instrumentation readiness, bounded calibration, atomicity/restart cases, and preregistered resource/scale criteria. | Small-subset estimates may not predict full-archive behavior or storage growth exactly. |
| 6. Independent validation and durability | Publish a compact report and ask Owner to assess. | Owner-only or AI labels cannot establish gold; sharing only scores or mutable branch links prevents independent reproduction. | Retain local full evidence and a sanitized, allowlisted GitHub review bundle with immutable digests, independent human review, adjudication, and Owner disposition for formal claims. | Reviewer availability, privacy restrictions, or limited bundle access may delay formal acceptance. |

These refinements change the design materially: they add a mandatory evidence-readiness gate, a distinct temporal-event measurement track, explicit metric edge-case semantics, and source-group leakage controls. They are not six ceremonial restatements.

## 7. Staged execution sequence and acceptance criteria

Each stage is a future implementation/execution unit, not authorization to start it now. Implementation planning begins only after Owner accepts this written specification. New real-data runs require the separate rights/scope authority applicable at execution time.

### S0 — Baseline reconciliation

**Work:** Map exact current index, provenance, sampling, query, metric, review, and logging contracts; reconcile the PR #325 run and historical RQ/01 without rewriting them; record the P@k contract gap and unresolved tokenizer warning; identify every measure that is `NOT_OBSERVED`.

**Acceptance:** Evidence-backed baseline inventory with exact code/artifact references; historical artifacts remain byte-for-byte unchanged; P@k mismatch documented with protocol, implementation, and test evidence; no unsupported accuracy claim; all open issues have owner/status/impact.

**Stop:** Any source or artifact identity mismatch, missing authoritative history, or ambiguity that would require changing historical records.

### S1 — Deterministic indexing integrity

**Work:** Define identity fields and invariants; add/adjust tests under an approved implementation plan; cover corruption, ordering, duplicate, source mutation, stream/PTS, restart, and incomplete manifest cases. Synthetic tests and read-only code review may proceed during S1. Any new real-video/source validation, including the bounded S1 sample, is blocked until run logging and evidence instrumentation have passed the readiness gate defined in §3.3 (established in S2 or an explicitly approved earlier prerequisite task).

**Acceptance:** All required integrity and fail-closed tests pass; generation/artifact digests reconcile; before any bounded real sample, evidence instrumentation readiness is proven and recorded; that sample has zero verified source/frame association errors with sample scope stated; remaining unverified scope is explicit.

**Stop:** A non-deterministic source binding, unverifiable PTS, digest mismatch, or unsafe resume behavior.

### S2 — Evaluation design and measurement readiness

**Work:** Freeze new evaluation version, query and source grouping, holdout, candidate completeness, labels/rubrics, negative controls, metrics, baselines, tie rule, aggregation, success criteria, and reviewer workflow. Implement the separately versioned evaluator and regression fixtures only after an implementation plan is accepted. Instrumentation for identity, timings, environment, memory/availability, warnings, source/PTS provenance, and artifact manifests must be validated before new real benchmark/comparative inference work.

**Acceptance:** Prospective artifacts are digested before rankings; all required evaluator edge-case fixtures pass; group leakage audit finds no unresolved known duplicate/related-source split; instrumentation dry-run validates required schemas and artifact hashes; negative dry-runs that remove a required event, artifact, or identity record each reject measurement readiness; local full-evidence and sanitized GitHub review-bundle paths are defined and allowlisted.

**Stop:** Missing measurement records, leaky holdout, unstable query/metric definitions, or failure to distinguish exploratory labels from formal acceptance.

### S3 — Sampling capability study

**Work:** On an authorized bounded source set, compare 4.5-second baseline with frozen alternatives using native PTS; collect independent event references before ranking; measure frame retrieval and temporal coverage separately.

**Acceptance:** Reproducible sampling identity and event reference; reported frame P/R, event coverage/localization, sampling miss rate, and resource cost with separate denominators; no sampled point presented as event boundary.

**Stop:** PTS uncertainty exceeds the preregistered tolerance, event references are unavailable, or resource budget is exceeded.

### S4 — Retrieval improvement

**Work:** Diagnose observed error categories and evaluate justified one-factor changes on development data. Candidate changes may include query wording, preprocessing, ranking, or model/runtime only when measurements support the cause. Keep the pinned baseline available and compare paired results on identical frozen queries/pools.

**Acceptance:** No post-hoc success threshold; all preregistered development queries are reported; error taxonomy, false-positive controls, source diversity, and model-independent baseline included; held-out data remains unopened until configuration freeze; every change has a new identity.

**Stop:** A change improves only selected queries, leaks held-out data, changes multiple uncontrolled factors, or cannot reproduce the baseline.

### S5 — Bounded real-world validation

**Work:** Run the frozen candidate on authorized held-out source groups after instrumentation passes. Allow Owner exploratory labels, temporary AI diagnostics, and engineering work before formal human review, but label their evidence honestly. Formal acceptance uses the independent review/adjudication conditions.

**Acceptance:** Immutable run record and evidence bundle; holdout grouping and leakage audit retained; formal semantic claim only after independent labels/adjudication and Owner disposition; otherwise report exploratory status without official accuracy or Gate claims.

**Stop:** Source authorization changes, provenance/hash mismatch, incomplete instrumentation, privacy breach, or compromised blind review.

### S6 — Controlled scale-out

**Work:** Expand incrementally toward the authorized 130-source archive only when integrity, evaluation, temporal coverage, and resource criteria support it. Use resumable generation/attempt identity and retain checkpoints/failures.

**Acceptance:** Per-stage source/frame counts and digests reconcile; recovery does not duplicate or silently skip work; costs, errors, and warnings are reported; measured integrity and evaluation claims retain their true scope; no Gate promotion is inferred.

**Stop:** Source changes, disk/memory pressure, nonrecoverable generation inconsistency, PTS/identity failure, or scope/rights change.

## 8. Evidence archive and publication boundaries

Reuse the two-layer approach accepted in PR #325:

- `LOCAL_FULL_EVIDENCE`: restricted local raw logs, full source crosswalks, detailed FFprobe/runtime data, frames, embeddings, evaluation mappings, and all run artifacts.
- `GITHUB_REVIEW_BUNDLE`: explicitly allowlisted, redacted, digest-bound records, selected images, readable reports, and provenance sufficient for independent review without publishing raw video, weights, embedding databases, private source maps, credentials, or unrelated/PR #274 data.

Each future run has a unique run/attempt identity, manifest, and immutable local archive path. Publication checks include private-repository status, explicit allowlist versus staged-file equality, secrets/path/user-identifier checks, image metadata review, size budget, git-history scan, signature verification, API readback, and direct image-render/access verification. A failed or pending publication check means publication is not claimed. GitHub publication remains a PR on a non-main branch, never automatic merge.

Reuse existing manifest, provenance, receipt, and PR patterns before proposing new infrastructure. Logging automation is a future architectural design/implementation task; this goal's approval does not itself authorize its implementation. It is nevertheless a prerequisite for measurement readiness before new real comparative experiments.

## 9. Owner decision boundaries

This design accepts strategy B and the four refinements. It does not authorize implementation, real inference, real-data indexing, model downloads or changes, new infrastructure, Gate promotion, Reels/Premiere, exports, PR #274 actions, or merge. After the specification is self-reviewed and independently reviewed, present it to the Owner. Only after written-spec acceptance may `writing-plans` be used. Any implementation/execution outside a separately granted bounded scope requires the appropriate Owner authorization.

## 10. Specification acceptance criteria

The specification is acceptable for a later implementation plan when all items below are satisfied:

1. It preserves the exact scope and priority of `VIP/ARCHIVE-RETRIEVAL-QUALITY/01` and the no-inference/no-indexing/no-Gate boundary.
2. It keeps historical RQ/01 protocol, artifacts, and 177-row human review immutable and accurately distinguishes exploratory labels from accepted human gold.
3. It records the P@k denominator mismatch as a verified S0 gap while accurately stating that the existing 11-candidate test does not discriminate denominator behavior; it does not alter historical behavior and requires a separately versioned evaluator with explicit edge-case rules and an underfilled-top-K regression test.
4. It makes evidence instrumentation a mandatory readiness gate before any new real-source validation, including S1 integrity verification, as well as before new real benchmark/comparative inference; it retains the two-layer archive and avoids immediate logging implementation authorization.
5. It separates frame-level retrieval metrics from temporal-event coverage/localization and sampling miss rate, with source-native PTS and no point-to-interval inference.
6. It permits exploratory labels and technical diagnostics without blocking engineering, while reserving official accuracy/Gate claims for independent human review, adjudication, and Owner disposition.
7. It prevents source/session/duplicate/paraphrase leakage between development and held-out data and freezes metrics, error categories, comparisons, and success criteria before outcomes.
8. It defines ordered S0–S6 work with concrete acceptance and stop criteria; model and infrastructure changes require measured justification.
9. It documents six adversarial refinement cycles, including each initial proposal, counterargument/failure case, concrete correction, and residual risk.
10. It links exact existing repository artifacts/code contracts, identifies limitations, and is independently reviewed before a signed docs-only PR is presented.

## 11. Primary repository references

- `docs/INDEX.md` — current documentation navigation.
- `docs/project/00_PROJECT_CHARTER.md` — product and evidence principles.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` — status handoff; confirm against current GitHub state because handoff snapshots can age.
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` — proposed orchestration and future sequencing context.
- `docs/project/STATE_MAINTENANCE_PROTOCOL.md` — state/handoff maintenance ownership.
- `docs/agent-runs/vip-retrieval-quality-01/APPROVED_DESIGN.md` — historical RQ/01 design.
- `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` — frozen query, reviewer, and metric contract, including P@k denominator rule.
- `docs/agent-runs/vip-retrieval-quality-01/RESULTS_SUMMARY.md` — historical exploratory results and unaccepted human-label state.
- `docs/agent-runs/vip-retrieval-quality-01/TOKENIZER_AND_RUNTIME_RECONCILIATION.md` — runtime/tokenizer investigation.
- `docs/experiments/video-retrieval-evidence/2026-11-15-three-track/01_Y1_ROOT_CAUSE_INVESTIGATION.md` and `02_Y2_QUERY_METHODS_EVALUATION.md` — previous root-cause and query-method studies.
- `docs/agent-runs/vip-authentic-pilot/runs/20261123T193500+0300-siglip2-authentic/` — immutable authentic baseline evidence from PR #325.
- `experiments/persistent_local_index/indexer.py`, `model_space.py`, storage and generation-provenance modules — source snapshot, sample, generation, and artifact identity implementation.
- `experiments/retrieval_quality/metrics.py` and `tests/retrieval_quality/test_metrics.py` — current metric implementation and regression behavior; preserve historical version and implement any correction separately.
- `src/vip_fvs/multi_source_retrieval.py` and `src/vip_fvs/core_generation_evidence.py` — candidate and generation evidence contracts.
