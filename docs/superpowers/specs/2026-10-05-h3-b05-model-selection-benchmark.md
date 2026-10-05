# H3-B05 Model-Selection Benchmark Protocol

**Protocol ID:** `h3-b05-model-selection-benchmark.v1`
**Task:** `H3-B05-T1-MODEL-SELECTION-OPTION-B-BENCHMARK-PROTOCOL`
**Owner decision:** Option B — require a new bounded model-selection benchmark before selecting the protected B05 model.
**Status:** `PROTOCOL_FROZEN; CANDIDATE_POOL_NOT_ADMITTED; BENCHMARK_NOT_RUN`

## 1. Decision and limits

This protocol defines a comparative, local text-to-image retrieval benchmark whose result may recommend one exact B05 model identity and immutable revision. It does not select a model now. It authorizes no artifact acquisition, model-related network activity, model loading/execution, provider call, protected-host provisioning, protected/archive processing, deployment, or Gate promotion. Benchmark execution can begin only after exact eligible candidates and separate artifact-acquisition authority exist.

The historical pilot `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` is context only. Its seven strong results on one source are not a current benchmark run, candidate admission, or default winner. The current B05 dossier records its bytes as not reverified and its license/use evidence as conditional. The historical padding regression requires testing `padding=max_length`; it is not comparative evidence for or against that model.

This benchmark concerns image retrieval. Semantic timestamps are irrelevant. No score, embedding, rank, timestamp, or retrieval result from this protocol may become edit, cut, trim, synchronization, or editorial authority. Later temporal refinement remains governed by source-native measured PTS/frame evidence and human editorial decision.

## 2. Evidence anchors

- Option B and unresolved decision: `docs/agent-runs/run-20261005-h3-b05-model-selection-dossier/decision-dossier.md`.
- Candidate classifications/gaps: `docs/agent-runs/run-20261005-h3-b05-model-selection-dossier/candidate-matrix.json`.
- Required semantic-space fields: `experiments/persistent_local_index/model_space.py`.
- Closed protected-release file/digest rules: `docs/agent-runs/run-20261004-h3-b05-model-artifact-admission/model-admission-manifest-schema.json`.
- Historical seven-query limit: `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md`.
- Historical `padding=max_length` failure/correction: `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`.
- Public metadata reviewed for the historical identity: [Hugging Face model card](https://huggingface.co/google/siglip-base-patch16-224), which declares Apache-2.0 and describes a 224×224 SigLIP base model, while stating that Hugging Face wrote the card rather than the releasing team. This is published metadata, not local-byte, runtime, publisher, authorization, or complete license/use verification.

Repository and historical evidence do not waive the gates below. Public model-card/config metadata may support candidate triage but cannot prove runtime output, byte integrity, publisher authenticity, authorization, or suitability.

## 3. Candidate admission (frozen before corpus scoring)

### 3.1 Pool and identity

Register at least **two distinct candidates** before executing any candidate. For every candidate freeze:

1. Canonical exact `model_identity` and lowercase 40-hex immutable source revision. Aliases, tags, mutable branches, unresolved revisions, and identity/revision mismatches are ineligible.
2. SigLIP-compatible architecture and its mapping to the repository contract. Architecture/config metadata alone is insufficient.
3. Candidate-specific output contract: text uses `padding=max_length`; image and text outputs each have dimension 768, dtype `float32`, finite nonzero values, and L2-normalized output within absolute norm tolerance `1e-5`. Smoke evidence for the exact artifact/runtime must establish these values before it can enter a scored run.
4. Immutable processor/tokenizer identity and revision; processor and image-preprocessing digests; token limit, image dimensions, resize/crop/rescale/normalization, call arguments, preprocessing-code digest, runtime and library versions.
5. A closed required-file set: every weight shard and exactly the required processor files `config.json`, `preprocessor_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `spiece.model`; each file has exact relative path, byte size, and SHA-256. No globs, aliases, unlisted files, symlinks/hardlink aliases, or unlisted runtime-affecting files. Apply the existing protected model release-manifest rules; version that schema first if a candidate needs a different complete file set.
6. Source trust is a candidate-specific gate, distinct from acquisition provenance. For `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`, B+D is sufficient project trust evidence only when an immutable owner trust-root evidence record binds the official canonical platform identity, canonical repository, exact immutable revision, exact candidate identity and artifact digests, evidence references, and this exact permitted purpose. Its bounded project evidence basis combines official canonical platform/repository identity; the exact revision; revision-bound retained metadata; a retained acquisition receipt/chain of custody; and exact artifact byte hashes. The trust-root record must identify platform/account-compromise assumptions and non-claims. This basis does not prove a publisher cryptographic signature, publisher intent, platform impossibility of compromise, legal rights, benignness, production or deployment authority, or redistribution authority. Hashes establish byte integrity only and are not publisher authentication or identity authority. Repository namespace alone is insufficient. Keep acquisition provenance as its own fact even when the trust-root record references it. A trust-root record never generalizes to another platform, repository, revision, candidate identity/digest set, or purpose.
7. License/use is an independent candidate-specific gate for the same exact candidate and local synthetic purpose. Its evidence and project disposition must separately represent coverage and status for: model artifact terms; repository/model-card metadata; tokenizer/runtime assets; implementation/code actually used; runtime dependencies actually used; known restrictions; required notices and their fulfillment; and training-data provenance/terms. Retain source/revision/date, covered components or paths, content digests, and evidence references where observed. Implementation/code applies when copied, installed, or executed; runtime dependency evidence covers dependencies actually used. Repository metadata/model-card declarations are evidence, not blanket clearance. Do not encode `Apache-2.0` or any other license label as global clearance. Distinguish evidence status (`OBSERVED`, `NOT_OBSERVED`, `UNRESOLVED`, `NOT_APPLICABLE`) from owner scope disposition, known prohibition, and required-notice fulfillment (`FULFILLED`, `UNFULFILLED`, or `NOT_APPLICABLE`). The owner disposition has status `APPROVED_FOR_EXACT_LOCAL_PURPOSE`, `DECLINED`, `PENDING`, `REVOKED`, or `UNRESOLVED`; it binds its owner decision reference, owner identity and authority evidence, decision time, candidate identity, and exact purpose. Encode `decision_timestamp_utc` as an RFC 3339 UTC timestamp with a trailing `Z` (`YYYY-MM-DDTHH:MM:SS[.fraction]Z`). The referenced immutable owner decision must apply to this exact scope, and the authority evidence must establish that the disposition owner may make it. Admission requires `APPROVED_FOR_EXACT_LOCAL_PURPOSE` for this exact candidate and purpose. A known applicable restriction prohibiting the proposed use blocks this gate; an unfulfilled applicable required notice blocks this gate. Unknown or incomplete training-data provenance/terms alone is visible but is not an automatic blocker for this local synthetic scope, unless a known applicable restriction exists or governing policy/owner explicitly makes the missing evidence blocking. Absence of evidence is not permission. These records are project evidence and owner scope disposition, not legal advice.
8. Each candidate has exactly four independent gates with stable identifiers and one result field per gate: `processor_binding_gate`, `manifest_v2_gate`, `source_trust_gate`, and `license_use_gate`, whose `gate_id` values are respectively `PROCESSOR_BINDING`, `MANIFEST_V2`, `SOURCE_TRUST`, and `LICENSE_USE`. Each result has `status` in `PASS`, `FAIL`, `NOT_OBSERVED`, or `UNRESOLVED`, a candidate-specific evidence-record reference, and the frozen `candidate_identity_sha256` to which that result applies. No gate may set, infer, upgrade, or substitute for another gate. `source_trust_gate` references the immutable candidate-specific trust-root evidence record; acquisition provenance remains separately recorded. `license_use_gate` references the evidence coverage and owner scope-disposition record. Every gate is required; missing or malformed gate evidence is treated as not passing.
10. Separate artifact-acquisition authority, where applicable, names exact identity/revision, allowed source or offline supply method, closed artifact set and verification, use scope, storage destination, and bounded network scope. This benchmark protocol grants no right to fetch absent bytes.

Aggregate candidate admission is `ADMITTED` only if all four gates independently have `status: PASS`, all four carry the same `candidate_identity_sha256` for the same frozen candidate identity, and `local_scope_owner_disposition.status` is `APPROVED_FOR_EXACT_LOCAL_PURPOSE` with a matching candidate identity and purpose `LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION`. Any absent gate/result/reference, any status other than `PASS`, any candidate-identity disagreement, or absent/mismatched purpose/owner disposition yields `NOT_ADMITTED`. The aggregate is computed from the four gate results and the scope/owner disposition; it is not itself evidence and cannot repair a failed gate. In particular, source-trust PASS does not imply license/use PASS; license/use PASS does not imply processor-binding PASS; manifest-v2 PASS does not imply source-trust PASS; and neither trust nor license evidence supplies processor or manifest-v2 evidence.

Before loading any candidate, independent preflight verifies the candidate register, authority, all four independent gates, closed manifest, byte digests, and semantic-space identity. No cache lookup, automatic resolution, substitute, or network fallback is permitted. Missing or mismatched evidence is `NOT_ADMITTED`.

The current candidate matrix has zero `CURRENTLY_MANDATED` and zero `CURRENTLY_PERMITTED` candidates. The historical pilot remains `HISTORICAL_PILOT_ONLY`; the initial executable candidate pool is empty.

### 3.2 Semantic-space identity

Compute `space_id` with the repository's canonical JSON algorithm over exactly these fields: `model_identity`, `frozen_revision`, `weights_sha256`, `processor_digest`, `image_preprocessing_digest`, `text_preprocessing_contract`, `embedding_dim`, `dtype`, `normalization`. Required values: `padding=max_length`, `768`, `float32`, `l2`. Store the full identity and `space_id` with every run and embedding set. Never compare or combine vectors across different `space_id` values.

## 4. Corpus and held-out split

### 4.1 Permitted data

Use only a deterministic, generated, public-safe image corpus made for this benchmark with documented procedural generators and permissively usable primitive assets. Do not use protected/archive media, private/user photos, scraped or undisclosed datasets, or model-generated imagery. Do not invoke a generative model. Freeze generator source/version, seeds, configuration, asset provenance/license, and hashes before candidate scoring. The run may not fetch corpus assets. Freeze the caption corpus tokenizer and BM25 implementation/formula in a content-addressed baseline manifest; use the standard BM25Okapi formula with `idf=ln((N-df+0.5)/(df+0.5))`, replace negative IDF with `epsilon × mean_IDF` (`epsilon=0.25`), and score terms as `idf × tf×(k1+1)/(tf+k1×(1-b+b×doc_len/avgdl))`; parameters are `k1=1.2`, `b=0.75`.

Minimum corpus: **480 images from 12 independent source strata**, 40 images each. Four strata are development; eight disjoint strata are held-out evaluation. A stratum is an independently authored procedural scene/render family with separate seed namespace and rendering implementation; split by family, not by image. No scene seed, source family, base image, or near-duplicate family may cross the split. Assign exactly 15 held-out queries to each held-out source stratum and exactly three queries to each query-family/source-stratum cell before judgment/scoring; each query has one designated target stratum and at least ten hard negatives in that stratum. If 12 genuinely distinct strata cannot be made and documented, block the benchmark.

Include exactly three near-duplicate pairs/families per held-out source stratum (24 total) in held-out data. Each pair is visually similar but differs in a controlled query-relevant property such as count, color, action, relation, or spatial arrangement. Give each image a stable content ID and digest.

### 4.2 Queries and labels

Freeze **120 held-out queries**, 24 in each family: object/appearance; attribute/count; visible action; interaction/relation; and scene/composition/spatial arrangement. Freeze another **40 development queries**, eight per family, using development strata only. Write query text before any candidate ranking; never copy from model output or revise it after inspecting scores.

Every held-out query must have at least one grade-2 strong positive and ten designated hard negatives. Hard negatives share a salient object or attribute but fail the distinguishing action, count, attribute, or relation. Two independent judges must assign grade 0/1/2 to every one of the 320 held-out image/query pairs, blind to candidate scores; adjudicate disagreements before scoring and retain rationale. This complete 120×320 judgment matrix is required for nDCG and precision; unjudged pairs may not be silently treated as grade 0. The ten designated hard negatives are a labeled subset, not the only labeled grade-0 items. One judge or post-result labels make the run exploratory only.

Development data may validate the harness and fixed design. No held-out query, image-label pair, or judgment may tune prompts, thresholds, settings, or corpus generation. Hash the entire held-out corpus/query/gold manifest before scoring and keep gold away from ranking until outputs are frozen.

## 5. Baseline, ranking, and metrics

### 5.1 Fixed baseline and ranking

Run a fixed BM25 lexical baseline against short, independently authored visible-content captions for each generated image. Captioners do not see candidate scores or query text. Freeze tokenizer (Unicode NFKC, casefold, maximal Unicode letter/digit runs, no stop-word removal), BM25Okapi scoring with `k1=1.2`, `b=0.75`, and `epsilon=0.25`, caption digest, candidate IDs, and ties. This is a transparent floor, not an estimate of a human editor's full workflow.

For each admitted model, embed unchanged held-out images and queries locally and rank by exact cosine within that candidate's semantic space. No approximate search, reranking, fusion, query rewriting/expansion, crops, learned baseline, or cross-model score calibration. Freeze inference and configuration details before the held-out gold join. Equal scores sort by stable candidate ID in UTF-8 byte order.

### 5.2 Quality metrics

Primary metric: query-macro `nDCG@10`, grades 0/1/2, gain `2^grade-1`. Also report numerator/denominator and query-level rows for:

- strong-positive `Hit@1`, `Hit@5`, `Hit@10` (a query is a hit iff at least one grade-2 image is in top k);
- `MRR@10` to first grade-2 result and grade-2 `Precision@10`;
- hard-negative intrusion at k=5 and k=10, defined as a query-macro mean of `(number of designated hard-negative IDs in that query’s top k) / k`; each query contributes equally and the denominator includes all k rank positions;
- near-duplicate target-vs-variant win rate: exactly one distinct, pre-registered query from the 120 held-out queries per duplicate pair/family (the 24 comparisons are part of, not additional to, the 120); count a win iff the designated target image’s cosine is strictly greater than its paired variant’s cosine in the same candidate space; ties are non-wins; denominator is the fixed number of registered pairs (minimum 24);
- all metrics by five query families and eight held-out source strata;
- paired candidate-minus-baseline and candidate-minus-candidate differences.

Use two separately defined 10,000-resample paired bootstraps, with recorded PRNG algorithms/seeds and percentile 95% intervals: (a) for query-level metrics, resample query IDs with replacement within each of the 40 query-family × held-out-source cells, preserving three draws per cell; compute query-macro intrusion on each draw; (b) for near-duplicate win rate, resample the 24 registered pair IDs with replacement within each of the eight source strata, preserving three draws per stratum, and calculate the mean win indicator over the 24 pair draws. Use the same sampled IDs for every candidate and baseline comparison. The duplicate-pair resampling is independent of query resampling; query multiplicities do not change the pair denominator. This is uncertainty for the fixed synthetic benchmark, not population generalization.

### 5.3 Absolute and lift thresholds

Candidate must satisfy every complete held-out gate:

- `nDCG@10 >= 0.70`;
- strong-positive `Hit@10 >= 0.80` (at least 96/120 queries);
- `MRR@10 >= 0.50`;
- each query-family `Hit@10 >= 0.65` (at least 16/24 per family);
- each source-stratum `Hit@10 >= 0.60` (at least 9/15 queries assigned to that stratum);
- hard-negative intrusion at top 5 `<= 0.10`;
- near-duplicate target-vs-variant win rate `>= 0.80`.

Also require candidate-minus-baseline mean `nDCG@10 >= +0.03` and paired 95% bootstrap interval lower bound above zero. Missing/failed queries count as zero for Hit/MRR/nDCG/precision and remain in the denominator. For hard-negative intrusion, a failed query contributes the worst case `1.0`; a failed duplicate-pair query is a non-win. A valid complete candidate missing a threshold is `VALID_NEGATIVE_QUALITY`, not an invalid protocol.

## 6. Repeatability and resources

Run each candidate and the BM25 baseline in **three independent cold processes** from frozen inputs on one documented host. The baseline must reproduce identical ordered rankings in all three runs; it is subject to the same coverage/order checks, while CPU/RSS/time are reported (the model-specific ceiling gate applies to candidate runs). CPU only, no accelerator; fix batch size, four maximum CPU worker threads, deterministic runtime settings, BLAS/OpenMP thread counts, runtime/library versions, OS, CPU model/core count, RAM, and thermal/power mode when observable. Do not change host/runtime midway; record CPU-only device verification.

Per candidate per repeat ceilings: **30 minutes wall clock**, **120 CPU-minutes**, **8 GiB peak RSS**, **4 worker threads**. Host requires at least 16 GiB installed RAM or status is `BLOCKED_RESOURCE_PREREQUISITE`. Measure load, image embedding, query embedding and exact ranking wall time separately; CPU time, peak RSS, worker count, throughput and all failures. A ceiling exceedance is a visible valid operability failure and makes the candidate unselectable; it does not authorize a larger host.

Repeatability passes only when all three runs have identical candidate/query coverage, ordered top-10 candidate IDs, success/failure states, and each corresponding score differs by no more than `1e-6` absolute. Recomputed metric outputs must be identical. Any unexplained drift, missing row, or identity mismatch fails repeatability and prevents selection. Preserve all repeats.

## 7. Failure/refusal handling and run validity

Every expected query and image has exactly one explicit outcome. Record unsupported/refused input, empty/malformed query, truncation, image decode failure, zero/non-finite vector, model load failure, OOM, timeout, missing file/digest mismatch, and scorer error in a candidate/query-linked ledger. Include phase, code, counts and redacted diagnostic. No row may be silently dropped, replaced by a fake embedding, rerun with a substitute, or hidden from denominators.

A baseline repeatability mismatch (three BM25 rankings are not identical in coverage/order) is a run-level `INVALID_PROTOCOL` because baseline lift is mandatory; retain all baseline attempts and do not refit or repair within that run.

Candidate-level outcome classifications (records, not run-level terminal dispositions):

- `VALID_CANDIDATE_FAILURE`: candidate load/inference/refusal/resource failure under a valid frozen run; candidate is ineligible and failure stays recorded.
- `VALID_NEGATIVE_QUALITY`: complete valid run misses quality gates.
- `VALID_REPEATABILITY_FAILURE`: repeated runs disagree.

Run-level terminal disposition is one of `BENCHMARK_RECOMMENDATION_ONLY`, `NO_SELECTION`, `BLOCKED_PREREQUISITE`, or `INVALID_PROTOCOL`. Before any run begins, a pool smaller than two admitted candidates is `BLOCKED_PREREQUISITE`. After a properly registered run begins, candidate failures and repeatability failures are recorded per candidate; if fewer than two valid candidates remain, the run terminates `NO_SELECTION`. A protocol-integrity violation, including baseline repeatability failure, terminates `INVALID_PROTOCOL` at any stage.

Do not repair an invalid/blocked run in place after scores are observed. Any changed candidate set, corpus, query/gold labels, processor/model config, runtime, threshold, scoring rule, or resource ceiling requires a new protocol version and fresh held-out corpus or queries. Preserve attempts and failure records.

## 8. Exact selection rule

Select no model unless all conditions hold:

1. At least two distinct candidates were registered before scoring and at least two completed valid, repeatable runs. Every compared candidate passed identity, semantic-space, artifact, trust, license/use, authority, resource, and repeatability gates.
2. At least one candidate passes every absolute quality and baseline-lift gate in §5.3.
3. At least one candidate passes every gate. Choose the highest-mean-`nDCG@10` passing candidate only if it is unique and exceeds the highest-mean-`nDCG@10` **other valid, admitted, repeatable candidate** by **at least 0.02** with paired 95% bootstrap interval lower bound above zero. The runner-up comparator includes candidates with a valid repeatable run that failed a quality gate; it excludes candidates blocked or invalidated by identity, license/use, artifact, resource, or repeatability gates.
4. Independent scoring reproduces metrics from frozen rankings and gold; all required records are complete.

If no candidate passes, fewer than two candidates complete valid runs after a properly registered run has begun, or the best passing candidate fails to beat the highest-scoring other valid admitted repeatable candidate by the required margin and interval rule, return `NO_SELECTION`. This covers the exactly-one-passing-candidate case: it may be recommended only if it beats that valid comparator by the same frozen margin and interval criteria. There is no tiebreak by size, speed, date, popularity, permissiveness, historical status, or subjective preference. New candidates or a changed comparison require new authorization/protocol version and fresh held-out data.

A passing result is `BENCHMARK_RECOMMENDATION_ONLY`, naming one exact identity/revision, manifest digest, all nine semantic-space fields and `space_id`, license/use disposition, metrics, and provenance. It requires a subsequent explicit owner decision. It authorizes no acquisition, protected release, deployment, or protected/archive execution.

## 9. Required execution records and stop conditions

Persist content-digested candidate admission; corpus generator/source/seed/image/split/duplicate manifests; frozen query/caption/gold/adjudication manifests; candidate artifact, authority/trust/license, semantic-space and runtime manifests; rankings before gold join; per-query/image failure/refusal ledger; metric/bootstrap/repeatability/resource results; independent scorer review; and terminal selection disposition.

Stop before model load if candidate admission, pool size, split, labels, authority, license/use, or resources are incomplete. Stop selection on invalidity, failed repeatability, or an unmet rule. Preserve records and report the correct `NO_SELECTION`, `BLOCKED_PREREQUISITE`, or `INVALID_PROTOCOL` status.

## 10. Non-claims

This synthetic benchmark does not establish quality on performance-arts footage, protected archives, unseen real-world images, video temporal understanding, action timing, frame accuracy, edit boundaries, editorial usefulness, human time saved, model deployment safety, training-data rights, or production readiness. It only compares exactly admitted model identities on this preregistered synthetic task. Acquisition, protected-host release, real-data use, and deployment require separate authority.
