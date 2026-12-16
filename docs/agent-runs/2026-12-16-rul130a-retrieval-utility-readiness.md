# VIP-RUL-130A — Retrieval Utility Pilot Execution Readiness

**Status:** `PREPARATION_COMPLETE / RUL130B_NO_GO_PENDING_PIN_AUTHORITY_AND_CONTAINMENT`
**Prepared:** 2026-12-16; reconciled after Architect RUL-130A directive
**Controller:** `01a27cae-eb8f-72b1-901f-f27eb53a39a7`
**Coordination:** [Principal Architect thread](https://chatgpt.com/g/g-p-6b1696ef34648191a92d6d9d757bfbfc/c/6b21f464-c070-83ed-af92-bf1aa22e5c2e)
**Immutable project baseline:** product `c3442fee04ad0f80fae7c28f6d5e4fa3a4e140cf`, tree `5335c84ddc9d327cf12fe56ec29ebcf2efb9789e`; RUL-129 accepted branch head `6982465e2fbbedf0e887120f65829673f32995da`; canonical main `8b726fdb38835b808deddf6a654b22575abb3889`.

This is an additive readiness record; RUL-129 and earlier historical receipts remain unchanged. It reports source-level evidence only. No source media, model cache, application, Bridge, or runtime was accessed; no packages were installed; no models were downloaded or executed. No RUL-130B work is authorized here.

## A. Exact model and runtime identity

### Candidate and what is actually pinned

The sole candidate retained from RUL-129 is `google/embeddinggemma-2`, using Sentence Transformers and local PyTorch MPS over sampled visual windows. This is a candidate profile, not an accepted model or immutable executable bundle. The upstream repository name is known; **an immutable Hub commit/revision for the checkpoint, processor and tokenizer is `NOT_OBSERVED`**. Do not resolve `main` or a moving tag during a future run.

Repository evidence inspected:

- `docs/research/embeddinggemma2-cookbook-2026-12-01/CAPABILITY_REPORT.md` and its `SOURCES.md`: static report cites spike lineage `78a34995af8521955924200ae314b7d474107b02`, and describes local-file loading, supplied ordered video frames, disabled processor-side sampling, receipt validation, MPS BF16/FP32 and FP16 rejection as static spike findings. These are not a current runtime test. The cited spike commit is a research document anchor; it does not pin binary artifacts or the current dirty state of the separate spike checkout.
- `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock`: records Python package pins including `torch==2.15.0`, `torchvision==0.29.2`, `transformers==5.27.0`, `sentence-transformers==6.3.0`, `huggingface-hub==2.6.0`, `tokenizers==0.23.3`, `safetensors==0.8.0`, and `numpy==2.5.5`. This is a repository lock, not proof of an installed environment, known-good EG2/MPS execution, nor proof that this exact lock is the spike's lock. The older sibling lock repeats these pins. PIL/Pillow is present transitively in lock data; its exact row was not separately resolved for this packet. Neither file records a proven model binary revision.
- `src/vip_fvs/eg2_model_loader.py`: local artifact inventory checks include expected SHA-256 values for `model.safetensors` (`197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`) and `processor_config.json` (`168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c`); several other required artifact entries have no expected hash. Its own identity record says upstream authenticity is not established. These are code constants, not evidence that a matching file is present or authorized for use.
- `src/vip_fvs/local_semantic.py` (`DirectModalityEG2Identity`, `RealEG2Profile`): contracts carry repository/revision, processor and weights identities, preprocessing/profile and runtime details. They show which claims a future run must bind, not an observed pin.
- `src/vip_fvs/eg2_runtime.py`, `src/vip_fvs/personal_local_video.py`: existing runtime and Personal Local contracts represent bounded resource accounting, model/runtime identities and source-linked output. No current machine compatibility or resource measurement was made.

### Requirements before an executable pin can be declared

Freeze all of: Hub repository plus immutable commit; exact model file inventory and every file digest; processor config and preprocessing code/config digests; tokenizer files and prompt/task registry; Sentence Transformers/PyTorch/Transformers/tokenizers and transitive lock hash; Python and macOS build; Apple chip and PyTorch MPS backend; dtype; model loading flags; sampled-frame ordering, color conversion, resize/crop/normalization and prompt; application adapter/source SHA; and complete profile/config digest. Preserve source-code SHA separately from model-binary provenance. If any artifact lacks a verified digest or origin, pin status fails closed.

Public upstream references inspected during readiness research: [EmbeddingGemma 2 model card](https://huggingface.co/google/embeddinggemma-2) describes Apache-2.0 licensing and additional Gemma prohibited-use requirements; [official Gemma inference guidance](https://gemma.ai/models/embeddinggemma/inference/) distinguishes supported precision examples and names the Sentence Transformers route; [Transformers Apple Silicon documentation](https://huggingface.co/docs/transformers/en/apple_silicon) documents PyTorch MPS generally. These public descriptions are not local execution evidence, do not establish EG2-on-this-host compatibility, and do not replace a frozen license/policy snapshot and legal-use check. The docs reviewed do not establish a need for remote custom code; future execution must pin code and explicitly disable trust of unreviewed remote code. No provider is proposed.

**Memory/storage/offline/cache:** the model card's parameter count is not a safe peak-memory budget. No verified on-device peak RAM/MPS memory, disk footprint, current model cache inventory, cache location or offline artifact completeness was observed. No cache location was inspected. Spike static evidence says its path expects local files, but a fully offline end-to-end run remains `NOT_ESTABLISHED`: all model/processor/tokenizer dependencies and runtime wheels must be staged, integrity-checked, and network egress technically denied before media is opened. Required external identity verification should be requested as a separate, narrow authorization; this packet itself does not request or perform download, installation, cache inspection, or inference.

**A1 disposition:** candidate retained; exact model/runtime readiness `NOT_READY`. No broader model benchmark is recommended.

## B. Preregistration-ready pilot protocol

### Scope, arms and evaluation unit

Use 5–10 Owner-selected, rights-cleared videos and 24–30 primary English natural-language queries. Compare one frozen metadata-only baseline with one frozen EG2 text-to-sampled-visual arm. Both arms receive the same admitted source inventory and frozen query set. The primary target is useful-moment discovery, distinct from video-level discovery.

Primary unit: **a unique, human-judged temporal candidate event/window** with source occurrence identity and a source-native interval. The semantic arm's candidates are windows; the metadata arm may rank a video without localization. To keep units fair, map a metadata-ranked video to that video's complete admitted span as a **video-level hit only**. It cannot earn moment-localization credit unless existing metadata explicitly identifies a source-native interval. Report (1) video-discovery results separately and (2) moment-localization results only for candidates whose interval evidence exists. Never synthesize a timestamp for metadata-only hits, infer a frame from nominal FPS, or compare a whole video as if it were a localized moment. If metadata has no meaningful moment-localizing fields, say that the baseline is not capable of the primary task; present it as a video-discovery floor, and interpret the moment comparison as semantic arm performance with no moment-capable comparator, not a fair paired lift.

Every candidate retains source occurrence/revision, stream index, integer start/end PTS, rational timebase, window/sampling provenance, profile/config and run IDs. Preserve actual frame IDs only when emitted by the sampler. Semantic model time guesses never qualify as exact source timing.

### Frozen candidate identity, deduplication, and judging

Candidate ID = hash of source occurrence ID + source revision + stream index + integer PTS interval + sampling/profile identity. Freeze overlap rule before scored execution: on the same source occurrence and stream, two intervals belong to one event cluster when their integer-PTS overlap divided by the shorter interval duration is >= 0.5. Exact duplicates always collapse. For non-overlapping near-duplicates, retain distinct IDs; judges may mark them as the same event, after which the event cluster counts once. This proposed threshold still requires protocol-owner approval before registration. Across arms, canonicalize identical source intervals to one candidate and show once in the pooled blinded judgment set. Within each arm, rank by frozen score then source occurrence ID, stream index, start PTS, end PTS, candidate ID; cluster duplicates after rank traversal, retain the highest-ranked representative, continue until K distinct events or exhaustion. Report duplicate burden before collapse. No model score is interpreted as probability.

A study operator creates a union pool of top 10 distinct candidates from each arm per query, removes cross-arm duplicate candidates, randomizes order with a recorded seed, hides arm/rank/score, and gives each canonical candidate once to both judges. Judges independently score query-candidate usefulness: `USEFUL`, `PARTLY_USEFUL`, `NOT_USEFUL`, `CANNOT_JUDGE`; also mark temporal localization `SUPPORTED`, `TOO_BROAD`, `WRONG_INTERVAL`, `NOT_APPLICABLE`, and failure category. Preserve both original labels. Adjudicate disagreements only after originals are frozen; store adjudicated label separately. Exclude `CANNOT_JUDGE` from useful numerator and report its count/rate; a query with no judgeable result is unevaluable, not silently a failure. If either judge says CANNOT_JUDGE, send to adjudication or retain as unscorable under a prespecified rule. Do not let arm identity affect labels.

### Queries and strata

Before any scored retrieval, freeze 24–30 English query texts and assign one primary stratum each: metadata-obvious; semantic paraphrase; static appearance; scene/context; human action; temporally dependent movement/choreography; ambiguous; deliberate no-match. Mark no-match queries separately in denominator. Sample enough queries per stratum for descriptive reporting; do not imply reliable stratum estimates from tiny cells. Temporal/motion queries measure only whether sparse sampled windows retrieve a human-useful candidate; they do not establish continuous motion understanding. A small Turkish exploratory stratum is justified only if the Owner wants to know whether Turkish support is a product requirement and qualified fluent judges are available. Keep it separate (suggest 4–6 extra queries, outside primary 24–30 denominator), report independently, and do not pool it into the primary result. Otherwise defer it; no corpus-specific query is invented here.

### Metrics and decision thresholds

For query q, arm a, and K in {5,10}, let R(q,a,K) be the first K distinct event candidates after frozen deduplication; let judged(c) be the adjudicated 1 for USEFUL, 0.5 PARTLY_USEFUL, 0 for NOT_USEFUL. Report binary strict and graded values separately.

- Strict useful-result rate (micro): total `USEFUL` candidates across evaluated query-result slots / total judgeable slots. Graded utility: sum judged(c) / total judgeable slots. Show each query and macro mean so high-yield queries cannot hide failures.
- Query success/coverage: number of evaluable queries with >=1 `USEFUL` candidate in R / number of evaluable queries. Also graded threshold sensitivity separately; do not change threshold post hoc.
- Paired lift: for each query compute semantic metric minus baseline metric on identical query set and unit definition; report mean paired difference in percentage points and all query-level deltas. Do not call it causal or population-level proof. If baseline cannot localize, no paired moment-lift claim.
- Video coverage: distinct admitted videos with >=1 useful hit / admitted videos, per arm and query stratum; also show source distribution of useful event hits.
- Duplicate burden: duplicate candidates removed / raw candidates pooled; plus proportion of top-K raw slots that collapse into duplicate event clusters. Report per arm.
- No-match false-positive rate: no-match queries with >=1 returned candidate judged USEFUL or PARTLY_USEFUL / evaluable no-match queries; separately report any-result rate, since false-positive semantics depend on the rubric.
- Abstention: no-match query with no returned candidates (or explicit abstain) / evaluable no-match queries; report any-match-query abstention separately. No score threshold may be tuned on evaluation labels.
- Judge agreement: raw agreement and weighted Cohen's kappa on the independent 4-level usefulness labels before adjudication, with denominator, missingness and contingency table. Kappa is descriptive and unstable at this sample size.
- Temporal localization failure: moment candidates judged TOO_BROAD or WRONG_INTERVAL / candidates judged for temporal localization; `NOT_APPLICABLE` excluded and counted. Report missing PTS/timebase as a provenance failure, not a model miss.

Recall is **not measured** unless judges establish a sufficiently complete relevant-event universe for every query across all admitted sources, with an exhaustive or defensible search process. This small pooled Top-K pilot does not create such a universe.

RUL-129's +10 percentage-point proposal is retained only as a **provisional decision threshold**, not a statistical guarantee. It was an intuitive minimum worthwhile difference for deciding whether to continue, not an empirically powered threshold. Before registration, Owner/study owner must select one primary endpoint and approve a practical threshold; proposed primary: paired macro query-success difference at K=5 >= +10 pp, accompanied by no material no-match false-positive increase (>5 pp) and gains not confined to one source. Report K=10 and utility as secondary. With 24–30 queries, 10 pp can represent only a few queries; show raw counts and paired intervals. If fewer than 20 evaluable primary queries, or fewer than 3 videos contribute judged candidates, classify inconclusive. Outcomes: **positive exploratory evidence** (threshold reached, safety/false-positive condition met, provenance complete); **no demonstrated improvement** (threshold not reached, no material harm, adequate evaluability); **negative result** (semantic arm materially worse or false-positive burden breaches frozen limit); **inconclusive** (pin/rights/containment/provenance failure, insufficient evaluability, or unresolved major judgeability problem). No result certifies a Gate or population generalization.

### Blank preregistration and synthetic example

Blank row schema (template only):

```text
query_id | query_text_private | language | stratum | no_match | frozen_date
candidate_id | arm_hidden_id | source_occurrence_id | revision | stream | start_pts | end_pts | timebase_num | timebase_den
rank_raw | rank_distinct_event | duplicate_cluster_id | randomization_seed
judge_id_private | usefulness_label | temporal_label | failure_category | cannot_judge_reason | frozen_at
```

Synthetic example (not real query/media/evidence): `fixture-Q01`, stratum `static appearance`, fixture candidate `fixture-S01`, PTS interval `[90000,180000)`, timebase `1/90000`; judge A=`USEFUL`, judge B=`PARTLY_USEFUL`; preserve both, then independently record adjudicated label or unresolved disagreement. This example supplies no pilot label or measured outcome.

## C. Existing minimum executable path inventory

The following is static code inspection only. “Reusable” means a candidate contract/component, not authorization to run it on real media.

| Need | Existing entry point/evidence | Status | Limit / bounded need |
|---|---|---|---|
| admitted inventory and rights | `src/vip_fvs/personal_local_library.py`, `personal_local_library_artifacts.py`, `personal_local_library_snapshot.py`, authorization/lease contracts; `cli_personal_local_library.py publish/inspect/preview/query` | `REUSABLE_WITH_CONFIGURATION` | Requires exact source admission and authorization records; existing workflow is not an open pilot importer. Do not weaken its trust boundary. |
| identity and provenance | library artifact/snapshot contracts; `src/vip_fvs/personal_local_video.py` completion and query evidence; `video_retrieval.py` carries source SHA, stream, PTS, rational timebase and window fingerprint | `REUSABLE_AS_IS` | Contracts can carry required provenance; actual source PTS quality depends on qualified sampler/run. |
| source-native sampling | `src/vip_fvs/personal_local_video.py`, `personal_local_index.py`, `video_sampling.py` (where configured by the existing profile) | `REUSABLE_WITH_CONFIGURATION` | Static contracts only; confirm VFR PTS behavior and actual exact profile at future preflight. No `seconds * nominal FPS`. |
| visual representation | `src/vip_fvs/eg2_model_loader.py`, `eg2_runtime.py`, `local_semantic.py` real-profile contracts; `video_retrieval.py` shared query ranking | `REUSABLE_WITH_CONFIGURATION` | Requires verified exact model/processor/runtime pin, local artifact availability, per-source authority and MPS qualification; none established here. |
| shared rank/query seam | `src/vip_fvs/video_retrieval.py` `search_video_window_snapshot`, `rank_admitted_video_windows`, `rank_provisional_real_eg2_video_windows`; `score_video_window_vectors` | `REUSABLE_AS_IS` | Existing ranker preserves PTS/window metadata but does not implement this study’s cross-arm blinded event pooling and metric rules. |
| metadata-only baseline | catalog/library metadata projection and `src/vip_fvs/hybrid_product_serving.py` metadata/lexical path | `REQUIRES_BOUNDED_ADAPTER` | Freeze searchable fields and deterministic score/ties; map video-level hits only to video-level outcome unless real metadata interval exists. No artificial localization. |
| dedup/event clustering | `video_retrieval.py` returns per-window rows; no study-level human event cluster contract observed | `REQUIRES_BOUNDED_ADAPTER` | Pure deterministic adapter for overlap collapse, stable event IDs, cross-arm pooled identity and rank-after-collapse. |
| private blinded export | `cli_personal_local_library.py` emits query results; no study-specific randomization/arm masking export observed | `REQUIRES_BOUNDED_ADAPTER` | Local-only private JSONL/CSV with opaque IDs, deterministic seed, hidden arm/score/rank, path allowlist and no Git promotion. |
| independent metrics | `src/gate0/evaluation.py` is historical Gate-specific evaluator; no matching generic implementation for the metrics above observed | `REQUIRES_BOUNDED_ADAPTER` | Separate pure evaluator over frozen labels/results; don’t alter frozen Gate semantics. |
| exact sampled frame IDs / current host/cache / offline proof | no run performed and no authorized cache inspection | `NOT_OBSERVED` | Requires separately authorized preflight; no inference from repository contract. |

### Smallest future adapter packet (not authorized to implement)

After Architect design adjudication and a separate Owner execution grant, isolate a pilot-only adapter with proposed ownership:

1. `src/vip_fvs/retrieval_pilot_protocol.py` — immutable query/arm/K and event-cluster contracts, unit conversions forbidden, PTS/timebase validation.
2. `src/vip_fvs/retrieval_pilot_export.py` — deterministic local blinded pool and manifest, strictly private output root.
3. `src/vip_fvs/retrieval_pilot_evaluation.py` — pure recomputation of frozen metrics from fixtureable results and labels.
4. `tests/vip_fvs/unit/test_retrieval_pilot_protocol.py`, `test_retrieval_pilot_export.py`, `test_retrieval_pilot_evaluation.py` — synthetic TDD only.

No new database/service/queue/vector store. Interfaces: `build_pooled_candidates(arm_results, dedup_contract) -> blinded_pool`; `evaluate_frozen_run(protocol, results, labels) -> metrics + denominators + outcome_class`. Synthetic acceptance: same event across arms judged once; adjacent windows cannot inflate K; stable ties independent of input order; metadata video-only hit gets no moment timestamp/credit; no-match false-positive and abstention denominators exact; CANNOT_JUDGE handling stable; PTS remains integer with rational timebase; no score threshold tuned on labels; output schema excludes paths/source hashes/raw query text by default. This file list is a proposed exclusive ownership set for a future packet, not an authorization or finding that every module is needed.

## D. Owner authorization manifest — blank, explicit and separated

No values below are approved or populated. Owner or delegated study authority must complete each field in a separate signed authorization; a model acquisition permission is not a media permission.

```text
PILOT_ID: [blank]
SOURCES: [per source: opaque ID, immutable revision/hash held privately, exact rights basis, expiry/revocation, authorized operations]
SOURCE_ROOTS_READ_ONLY: [blank exact canonical paths; read-only enforcement evidence]
ALLOW: [local decode / temporary frame extraction / embedding / index / human display each explicitly yes/no]
MODEL_ACQUISITION: [separate yes/no, exact repo+revision, network endpoint, bytes, staging root, artifact verification; no media in same acquisition phase]
MODEL_EXECUTION: [separate yes/no, exact frozen digests/profile, host/build/backend]
JUDGES: [named/authorized identities, access, confidentiality, display rights, deletion]
OUTPUT_ROOT: [private local path, owner, access controls]
SCRATCH_ROOT: [private local path, max bytes, cleanup procedure]
RETENTION: [frames, embeddings/index, result pools, raw judgments, adjudication, receipts; max durations and disposal proof]
OFFLINE: [enforced egress deny control, allowlist if any, pre-run proof, monitoring, abort trigger]
LIMITS: [video count, per-video duration/bytes, total duration/bytes, windows/video, max runtime, RAM, MPS/accelerator memory, scratch/index bytes]
ABORT: [responsible person, immediate stop trigger, safe evidence path, source untouched guarantee, derivative disposal/revocation]
AUTHORIZER / DATE / SIGNATURE: [blank]
```

**Provisional ceilings for Owner adjudication only (not measured fit and not authority):** 5 videos initially (maximum 10 only after a separate checkpoint); 20 minutes and 2 GiB per source; 10 GiB total sources; 32 sampled frames per candidate window, 10-second stride for context profile only if profile semantics permit; 2 hours wall time total; 24 GiB host RAM ceiling and 16 GiB MPS/unified-memory incremental budget (abort earlier on system pressure); 20 GiB scratch/index total; 7 days maximum retention for extracted frames, embeddings and raw judgment mappings, with immediate disposal upon rights revocation. These numbers are deliberately provisional, unsupported by current host/model measurements, and should be reduced or replaced after a model-only authorized preflight. Do not treat them as safe hardware capacity. Index write bytes and per-artifact ceilings must be measured before opening source media.

Headless containment readiness is `NOT_ESTABLISHED`. Before media processing, require read-only source mount/permissions, distinct private scratch/output roots, minimal process identity, deny-by-default egress enforced outside the process, no arbitrary network/provider access, disk/RAM/time quotas, audit/abort controls, and a dry synthetic proof of these controls. Environment variables alone do not establish offline operation. Native app/Bridge sandbox qualification is independent and not a pilot prerequisite absent a demonstrated dependency; `T10-B1` remains `HELD`.

## E. Dependency-safe future sequence

1. Owner completes per-source rights and exact scope manifest; no sources admitted before this.
2. Separate narrow authorization for model artifact acquisition/verification if required; obtain immutable artifact/processor/tokenizer digests and lock. Do not combine with media access.
3. Model-only inert preflight under its grant: local load/MPS, exact identity, memory/disk/runtime capture, custom-code prohibition, and egress-denied/offline proof. Failure means stop and return to Architect; do not widen scope.
4. Freeze query/rubric/baseline fields, event dedup rules, randomization, metrics, primary threshold and blank template before seeing scored results. Prepare queries from authorized descriptions without exposing source media to external services.
5. Separate Owner release for media processing and human display; verify containment and all ceilings. One serialized index writer runs same source windows for both arms and records complete provenance; no app/Bridge.
6. Produce private blinded candidate pool; two authorized judges independently label; freeze labels before reveal; adjudicate separately.
7. Independent deterministic metric recomputation and receipt; Architect adjudication before any product change or claims.

## F. Proposed budgets

See D. Current RAM, accelerator memory, actual model files, source sizes/counts, sampler throughput, retained-window count and offline enforcement are all `NOT_OBSERVED`. Any budget breach, unplanned file/network access, lost provenance, rights change or model/profile mismatch aborts the run. Never retry by increasing a ceiling without a new explicit authorization.

## G. Risks, alternatives, reconsideration triggers

- **Motion claim overreach:** sparse frames can retrieve scenes/poses but cannot establish a continuous transition. If motion stratum fails, report the capability gap; do not relabel pose retrieval as choreography understanding.
- **Baseline mismatch:** metadata may only find videos. If no interval metadata exists, report separate video discovery, no paired moment-lift claim.
- **Duplicate inflation:** event clustering and cross-arm pooled judgments mitigate repeated-frame credit; show raw duplicate burden.
- **Unverified model/runtime:** no execution until exact identities and offline availability are verified. Request only narrowly scoped artifact verification authority.
- **Small/noisy sample:** report raw query/source results, agreement and descriptive paired uncertainty; no population inference.
- **Rights/privacy/egress:** enforce source-specific rights, local output allowlist, private label handling, and technically verified network denial; abort on any breach.
- **Rejected alternatives:** adding a second model/provider, introducing new vector infrastructure, app/Bridge as a pilot dependency, treating model similarity score as confidence, or re-running the historical Gate benchmark. None addresses the minimum question as directly as the existing shared retrieval core plus a narrow evaluation adapter.
- **Reconsider:** change model only after candidate pin fails or human results identify a capability gap; change sampling only with explicit new protocol/version; add Turkish only if separate product question and qualified review; implement ranking changes only after measured error analysis; stop if rights, offline boundary, or source PTS provenance cannot be established.

## H. RUL-130B go/no-go

**Current decision: NO-GO.** Preparation is complete; execution readiness is not established. Go only after all are evidenced: (1) Owner rights/sources/operations and retention completed; (2) exact model/processor/tokenizer/runtime/lock frozen and verified; (3) model-only MPS/resource/offline preflight passed under separate authority; (4) preregistered same-unit comparison and threshold signed; (5) containment with enforced egress denial and quotas passed on synthetic fixtures; (6) named judges and display authority confirmed; (7) private output/cleanup plan demonstrated; (8) PTS/timebase and provenance acceptance checks frozen; (9) a new bounded RUL-130B directive grants the exact media operations. No single one implies another.

## I. Git boundary incident disposition

Preserve the Architect-reported accidental `git fetch --prune origin` from primary checkout `/Users/yusuf/Repos/video-intelligence-pipeline` during RUL-129 planning. A fetch/prune can mutate that checkout’s local remote-tracking refs and prune locally stale remote-tracking refs according to its refspec; actual ref delta remains `NOT_OBSERVED`. No remote write was reported. No corrective mutation, ref reconstruction or speculative recovery was performed. This packet does not call the command harmless. Future worker packets must expressly prohibit mutating Git in the primary checkout and predecessor worktrees; use read-only remote observations and the designated recovery worktree. Current publication used only that authorized recovery worktree and a non-force fast-forward; this does not investigate or repair the earlier incident.

## Six-cycle challenge and terminal receipt

1. **Value:** human-judged useful moments answer the discovery question; inference success alone does not.
2. **Evidence:** static contracts, historical local measurements, current runtime qualification and human labels remain distinct.
3. **Fairness:** same frozen queries and candidate window universe; video-only metadata outcomes reported separately.
4. **Integrity:** stable deduplication, blinded pooled labels, explicit denominators and source-native PTS/timebase.
5. **Authority:** acquisition, media processing, judge access, offline containment and retention are separate permissions.
6. **Decision:** positive/no-lift/negative/inconclusive all lead to a bounded decision; no Gate or product acceptance follows automatically.

| Required field | Receipt |
|---|---|
| `RUL130A_STATUS` | `PREPARATION_COMPLETE / EXECUTION_NOT_READY` |
| `ENGINEERING_HEAD_OBSERVED` | At preparation start `6982465e2fbbedf0e887120f65829673f32995da`; RUL-131 policy publication now `69a076adffcd08d90ffd5c4ee13f7f7fb82d78d5` (fresh remote readback required after this packet commit). |
| `MAIN_HEAD_OBSERVED` | `8b726fdb38835b808deddf6a654b22575abb3889`, unchanged at last direct GitHub readback. |
| `PRODUCT_BLOBS_UNCHANGED` | Yes, six accepted product blobs unchanged at RUL-131 checkpoint; must be rechecked at finalization. |
| `MODEL_IDENTITY_READINESS` | Candidate named; immutable weights/processor/tokenizer revision not established; `NOT_READY`. |
| `RUNTIME_IDENTITY_READINESS` | Repo lock pins recorded; host install, exact spike lock match, MPS compatibility, memory and offline path not established; `NOT_READY`. |
| `PREREGISTRATION_PACKET` | Section B, templates, formulas and synthetic example; threshold still requires study-owner approval. |
| `MINIMUM_EXECUTABLE_PATH` | Existing Personal Local admission/snapshot, sampler, EG2 profile, shared `video_retrieval.py` ranking; not a turnkey judged study path. |
| `REQUIRED_ADAPTERS` | deterministic metadata arm, event dedup/pooling, blinded private export, independent metrics; proposed future file ownership in C. |
| `OWNER_AUTHORIZATION_MANIFEST` | Blank per-source manifest in D; no source or operation approved. |
| `PROPOSED_RESOURCE_BUDGETS` | Explicit provisional ceilings in D; not validated on host and require Owner approval. |
| `OFFLINE_BOUNDARY_READINESS` | `NOT_ESTABLISHED`; synthetic enforcement proof and separate model-only preflight required. |
| `GIT_INCIDENT_DISPOSITION` | Preserved; local ref delta `NOT_OBSERVED`; no remote write reported; no recovery mutation. |
| `RUL130B_GO_NO_GO` | `NO_GO` pending all H criteria and new bounded directive. |
| `EXACT_REMAINING_BLOCKERS` | Immutable artifacts/runtime; authorized model acquisition/preflight; exact sources/rights; signed preregistration; containment/egress proof; judge authorization; budgets/retention; pilot adapters if approved. |
| `RECOMMENDED_NEXT_DIRECTIVE` | Architect adjudicates this readiness packet; then issue only the next narrow authorization required (model artifact verification and inert preflight first, separate from media rights/processing). |

**Not performed:** no media access or processing, source/cache inspection, model acquisition/load/inference, package install, provider call, app/Bridge launch, sandbox/VM/user/security change, product implementation, Gate promotion, canonical-main edit, or destructive Git operation. RUL-059/RUL-060 remain unresolved; T10-B1 remains held. No workers were dispatched: this is read-only synthesis plus controller-owned packet writing; parallel lanes would duplicate evidence and require separate safely bound worktrees without shortening a real dependency.
