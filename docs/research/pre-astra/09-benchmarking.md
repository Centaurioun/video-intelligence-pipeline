# Pre-Astra benchmark design: 10-hour video intelligence slice

**Status:** design proposal only; not approved for execution
**Scope:** future benchmark specification; no harness, provider run, media copy,
or data download is authorized by this document
**Primary question:** can a provider-neutral pipeline retrieve the right source
windows, preserve provenance, and expose editorially useful candidates on a
small, held-out archive slice at an acceptable time/cost?

## Evidence labels and boundary

The labels below are part of this design. They prevent a static source note or
the v1.0 report from being mistaken for a measured benchmark result.

- **[EVIDENCE]** directly observed in the committed reference notes or selected
  source snapshot, at the cited path and analyzed SHA.
- **[INFERENCE]** a design consequence of the observed evidence; it is not a
  measured quality claim.
- **[UNVERIFIED]** requires a future run, annotation pass, provider call, or
  media inspection. No value in this document is a benchmark result.
- **[RECOMMENDATION]** a proposed protocol, metric, or provisional gate to be
  frozen by the architecture owner before data collection.

The authoritative v1.0 report proposes a ten-hour slice, at least 50 queries,
retrieval/temporal/duplicate/editorial/resource metrics, and provisional
targets such as top-10 retrieval of at least 90%, duplicate recall of at least
95%, and candidate timestamps within about two seconds. Those are
**[RECOMMENDATION]**, not observations: `Video_Intelligence_Pipeline_Raporu_v1.0.md`
at authoritative content SHA-256
`c789a924c618ec47651cfd79bac1117c3609d26bc751d5e16bd756ce35c4e3af` contains no executed
benchmark result for them.

## 1. What the benchmark must answer

The benchmark should answer five bounded questions, in this order:

1. **Retrieval:** Does a natural-language, image, video, or short-clip query
   return a relevant source window near the top of the ranked list?
2. **Localization:** When a returned window is relevant, are its semantic
   boundaries close enough to review, and are missing/guessed timestamps
   surfaced rather than silently promoted to edit points?
3. **Provenance:** Can the system distinguish exact/near/partial derivatives
   from a different take of the same scene, and map a short clip to its
   canonical source without implying that an approximate offset is a frame
   cut?
4. **Editorial utility:** Can an editor find a candidate that is relevant,
   complete enough to cut, technically usable, and suitable for the requested
   format or role?
5. **Operational cost:** What wall-clock throughput, query latency, failure
   rate, and measured API/compute cost are incurred at the tested settings?

These are separate estimands. A system can have strong semantic retrieval but
poor temporal boundaries, or strong retrieval but poor editorial utility. A
single composite score must not hide that distinction. **[INFERENCE]**

The benchmark is not designed to establish frame-accurate editing, production
security, generalization to the complete archive, or a permanent provider
choice. Those claims require separate evidence. **[EVIDENCE]** The curated
evaluation framework explicitly distinguishes temporal-overlap evaluation from
frame-accurate editing, and its execution/quality results were not observed in
Phase 0 (`reference-pack/video_embeddings_evaluation_framework/NOTES.md`, SHA
`4efffd37bee3ba8ee75b98cd3409108570027c46`).

## 2. Benchmark slice and split

### 2.1 Ten-hour composition

Select approximately ten hours from already available, consented project media.
Do not download a new research dataset for this phase. The final duration and
stratum hours are **[UNVERIFIED]** until a local inventory is made; the table is
a sampling target, not a claim that the archive currently contains these exact
hours.

| Stratum | Target share | Required phenomena | Why it matters |
|---|---:|---|---|
| People/actions and instruction | 20% | teacher/student correction, jumps, pirouettes, group movement | tests compositional semantics and relations |
| Fast or boundary-sensitive motion | 20% | quick jumps, turns, entrances/exits, camera motion | exposes sampling misses and boundary drift |
| Static scenes, objects, and setting | 20% | barre, empty studio, seated stretch, room-wide shots | prevents an action-only benchmark |
| Audio/transcript and mixed modalities | 15% | applause, spoken cue, music/action combination | tests audio and text evidence separately from visual similarity |
| Format/editorial constraints | 15% | vertical/horizontal, crop-safe groups, hook/ending candidates | tests downstream usefulness rather than description quality |
| Duplicate and partial-source relations | 10% | exact duplicate, re-encode, crop/letterbox, trim, short-from-long, different take | tests `MATCHED` provenance and false-duplicate control |

The strata may overlap at the asset level, but every benchmark item must carry
one primary stratum and any secondary tags. Report achieved hours, counts, and
duration distribution after inventory. Do not silently fill a missing stratum
with convenient footage. **[RECOMMENDATION]**

The archive slice should include both short and long sources, variable and
constant frame-rate cases if present, portrait and landscape orientation, and
at least one difficult fast-motion case. If a requested case is absent, record
`NOT_OBSERVED` rather than manufacture it. **[RECOMMENDATION]**

### 2.2 Leakage-safe partitions

Partition by **canonical source group and shoot/session**, never by random
segments. Every exact duplicate, re-encode, crop, trim, and short-from-long
derivative must stay in the same partition. Otherwise the test set can be
solved by memorizing source identity rather than retrieving the requested
event. **[INFERENCE]**

Use three roles:

- **Calibration/development:** approximately 20% of the slice, used only to
  settle segmentation, prompt/schema, threshold, and query presentation
  choices.
- **Frozen test:** approximately 80%, locked before provider runs and never
  used to tune a provider, prompt, threshold, or editorial score.
- **Controls:** planted or adjudicated positive, negative, and ambiguous-boundary
  items distributed across both roles; controls are reported separately.

The exact partition ratio is **[RECOMMENDATION]** and may be changed only before
annotations or provider outputs are inspected. A benchmark with no held-out
canonical groups is not an acceptance test.

### 2.3 Run equivalence

For every provider/configuration, freeze and record:

- source manifest revision and file/content hash;
- segmentation/window policy, overlap, sampling rate, and audio policy;
- model/provider identifier and revision, prompt/template digest, and output
  schema version;
- hardware/runtime, concurrency, retry/timeout policy, and cache state;
- query text/reference hash and result limit `K`;
- start/end units and timestamp precision advertised by the result.

All systems receive the same source slice and query set. A provider may have a
different internal implementation, but any extra modality, denser sampling,
or candidate-refinement pass must be declared as a separate configuration.
Comparing a cheap local pass with an undisclosed high-density cloud pass would
confound quality with resource allocation. **[INFERENCE]**

## 3. Ground-truth protocol

### 3.1 Manifest and evidence classes

Create a read-only benchmark manifest from the local source media. Each record
should include:

```text
asset_id, canonical_source_id, source_path, source_sha256,
capture_date_or_NOT_OBSERVED, analyzed_revision_or_NOT_OBSERVED,
duration_sec, width, height, fps, vfr, time_base, audio_present,
orientation, primary_stratum, duplicate_relation_ids
```

Technical fields are `MEASURED`; duplicate/partial relationships are
`MATCHED`; actions and scene descriptions are `VISUALLY_OBSERVED`; hook,
crop, and ending judgments are `EDITORIAL_INFERENCE`. Keep those classes
separate in the annotation export. This follows the project report's evidence
policy, but actual values remain **[UNVERIFIED]** until measured on the chosen
slice.

### 3.2 Query-level gold records

Each query is a fixed record, created before provider outputs are viewed:

```text
query_id, query_family, query_text, reference_asset_hash_or_NULL,
required_concepts, optional_constraints, target_partition,
gold_asset_interval_records, no_hit_allowed, annotation_status
```

Each positive interval record should contain:

```text
canonical_source_id, asset_id, start_sec, end_sec,
semantic_label, relevance_grade, acceptable_boundary_note,
annotator_ids, adjudication_status, evidence_class
```

Use three relevance grades for annotation:

- `2 = direct`: the window contains the requested event/content and is a
  plausible retrieval answer;
- `1 = partial/useful`: related or incomplete content that may help an editor,
  but does not fully satisfy the query;
- `0 = non-relevant`: does not satisfy the query.

Primary retrieval metrics use a pre-declared binary rule (`grade 2` is
relevant); graded `1/2` analysis is secondary and must not replace the primary
rule after seeing results. A query may have multiple valid windows and multiple
valid source assets. **[RECOMMENDATION]**

Intervals are annotated against the source media, not copied from a provider's
answer. Boundaries are semantic onset/offset annotations. If an onset is
ambiguous, record an uncertainty note or an acceptable interval; do not invent
sub-second precision. A semantic interval remains `semantic-window` evidence
until a deterministic frame/PTS procedure independently refines it. **[INFERENCE]**

### 3.3 Annotation and adjudication

At least two independent annotators should label the query positives and
intervals, with a third adjudicator for disagreement on relevance, source
identity, or interval boundaries. Annotators must be blind to provider identity
and outputs. Double-annotate all frozen-test queries if feasible; otherwise
double-annotate a pre-declared stratified subset and report coverage.

The annotation form must make it possible to say `no relevant result` and
`timestamp uncertain`. Do not force a positive interval because the query was
written with an expected answer. Include a small no-hit/adversarial subset to
measure false-positive retrieval and abstention. **[RECOMMENDATION]**

Report inter-annotator agreement separately for:

- relevance grade (weighted kappa or another pre-specified ordinal statistic);
- source/canonical-group identity;
- interval overlap or boundary agreement.

The agreement statistic and minimum acceptable value must be frozen before
adjudication. No agreement estimate is available now: it is **[UNVERIFIED]**.

### 3.4 Provenance ground truth

Build a separate relation manifest from known file identity and independent
human verification:

| Relation | Gold relation | Required annotation |
|---|---|---|
| Exact copy | byte-identical or verified same content | source pair and canonical ID |
| Near copy | re-encode, resize, crop, letterbox, or minor transform | pair, relation subtype, canonical ID |
| Partial clip | contiguous excerpt from a longer source | source pair, source offset interval, tolerance note |
| Different take | same setting/action but not the same content | explicitly negative pair |
| Unrelated | no source relationship | negative pair |

Known relationships must be created before inspecting benchmark output where
possible. Approximate offsets from a duplicate tool are `MATCHED`, not
frame-accurate. **[EVIDENCE]** The curated VDF note records optional partial
offsets rounded to seconds and warns that scan quality, false-positive rate,
runtime, and live CLI behavior were not observed (`reference-pack/videoduplicatefinder/NOTES.md`, SHA
`657605427548d37f4b49402cd57b152588671c0a`).

## 4. Query taxonomy and target set

Use at least 50 queries, as proposed by the v1.0 report. A more balanced
starting target is 64 queries: eight per family below, with at least four
frozen-test queries per family. The exact count is **[RECOMMENDATION]** and
must be reported with the achieved count, positive count, and no-hit count.

| Family | Query forms | Example prompts (illustrative, not gold labels) |
|---|---|---|
| A. Action/event | action, transition, temporal event, group synchrony | “synchronized ballet jump”; “group pirouette” |
| B. People/relation | role, interaction, instruction, correction | “teacher correcting a student's arm”; “children following the instructor” |
| C. Scene/object/setting | place, object, pose, composition | “dancers at the ballet barre”; “empty studio floor”; “butterfly stretch” |
| D. Audio/transcript | spoken phrase, applause, music-plus-action | “instructor says ‘bir daha’”; “applause after the exercise” |
| E. Motion/camera/sequence | camera movement, fast motion, before/after context | “camera pan across the studio”; “entrance followed by a jump” |
| F. Reference similarity | image-to-video, video-to-video, short-clip-to-archive | “find shots visually similar to this reference image”; “find the source of this short clip” |
| G. Editorial constraints | crop, orientation, hook, ending, technical usability | “vertical-friendly group shot”; “strong first-second hook”; “calm ending shot” |
| H. Provenance/negative | duplicate, partial source, different take, no-hit | “find the original long source”; “do not return a different take of the same exercise” |

Families F–H are not interchangeable with plain semantic text retrieval:
reference hashes, source relations, and editorial rubrics are part of the
query contract. Report family-stratified results so a provider cannot win by
being excellent only on easy scene nouns. **[INFERENCE]**

## 5. Retrieval evaluation

### 5.1 Retrieval unit and matching

The primary ranked unit is a candidate interval linked to a source identity:

```text
candidate_id, canonical_source_id, asset_id, start_sec, end_sec,
score, rank, evidence_class, provider/model/config_digest
```

For each query, match ranked candidates to gold intervals with one-to-one
matching within the query. A gold interval cannot be counted twice, and two
derivatives of the same canonical source cannot inflate the unique-source view.
Report two views:

1. **Raw candidate view:** every returned interval is scored, exposing repeated
   or redundant results.
2. **Canonical/diversity view:** duplicate/derived assets are collapsed to a
   canonical source before counting, exposing whether the list contains useful
   alternatives.

The primary binary relevance rule should require the correct query concept and
the pre-declared temporal criterion. Report a semantic-only view separately
when the provider supplies no time interval. Missing timestamps do not pass the
temporal view by default. **[RECOMMENDATION]**

### 5.2 Ranking metrics

Compute query-macro metrics at `K = 1, 5, 10` (and report the exact returned
count when fewer than K results exist):

- **Precision@K:** relevant returned candidates divided by K. Report raw and
  canonical/diversity-collapsed forms.
- **Recall@K:** unique gold relevant intervals or canonical sources retrieved
  in the first K divided by the number of gold units for the query. Report
  `Hit@K` as a companion indicator for “at least one useful answer.”
- **MRR:** query-macro reciprocal rank of the first relevant result. Queries
  with no gold result are excluded from MRR and reported in the no-hit false
  positive analysis.
- **Optional nDCG@K:** secondary graded analysis using relevance grades 1/2;
  it must not be substituted for the primary binary result after the fact.

All primary scores are macro-averaged across queries, with family-stratified
scores. A micro aggregate may be shown, but it must not replace the query-macro
estimate because a few queries with many positives would otherwise dominate.
Use paired bootstrap confidence intervals over query IDs for provider deltas;
do not treat individual returned segments as independent observations.
**[INFERENCE]**

### 5.3 Temporal overlap and timestamp error

For a predicted interval (P=[p_s,p_e]) and matched gold interval
(G=[g_s,g_e]), compute:

```text
tIoU(P,G) = duration(P intersection G) / duration(P union G)
```

Report:

- best-match tIoU distribution for the first relevant result;
- hit rate at tIoU thresholds 0.30, 0.50, and 0.70;
- tIoU-stratified Recall@K and Precision@K;
- matched boundary errors: `abs(p_s - g_s)` and `abs(p_e - g_e)`;
- median and P90 onset/offset error, plus signed bias;
- missing/invalid/reversed timestamp rate.

If a provider returns scored proposals, an optional temporal-localization AP/mAP
view may be reported using the curated evaluation-framework matching convention.
**[EVIDENCE]** The selected source implements tIoU matching and interpolated AP
across thresholds in `reference-pack/video_embeddings_evaluation_framework/source/temporal_action_localization/libs/utils/metrics.py`, at
source SHA `4efffd37bee3ba8ee75b98cd3409108570027c46`. That implementation is
useful metric vocabulary, not evidence of this archive's performance.

The report's “about ±2 seconds” suggestion should be converted into a
pre-declared percentile/boundary rule, for example P90 boundary error ≤2 s on
eligible semantic-window cases. This is a **[RECOMMENDATION]**, not a universal
frame-accuracy criterion. Report fast-motion, VFR, and ambiguous-boundary
cases separately. A candidate meeting semantic tIoU must not be labeled
frame-accurate unless a deterministic source-frame/PTS check also passes.

### 5.4 No-hit and abstention behavior

For queries with no gold relevant result in the frozen slice, report:

- false-positive rate at K;
- fraction of queries the system abstains from or marks `NOT_OBSERVED`;
- whether a no-hit answer is distinguishable from an empty/failed run.

Do not assign recall zero to a no-hit query and then mix it with positive-query
recall; that combines two different estimands. **[INFERENCE]**

## 6. Duplicate, partial, and provenance metrics

The semantic benchmark and the provenance benchmark must remain separate. A
duplicate detector can correctly match content while knowing nothing about the
action; a semantic retriever can find the action while returning the wrong
source lineage.

### 6.1 Pairwise duplicate metrics

On the frozen relation manifest, report by relation subtype:

- **Duplicate recall/sensitivity:** known related pairs flagged;
- **Duplicate precision:** flagged pairs that are truly related;
- **False-duplicate rate:** different-take and unrelated pairs incorrectly
  grouped;
- **Pairwise F1** as a summary only, never as the sole gate;
- **group purity and coverage:** whether connected predicted groups contain one
  canonical source and whether known derivatives are covered.

Report exact, near, and partial relations separately. A single aggregate can
hide a failure on silent/cropped/trimmed clips. The v1.0 report's 95% duplicate
target is **[RECOMMENDATION]** and should be applied only after a false-positive
guard and relation-stratified denominator are frozen.

### 6.2 Short-clip-to-source mapping

For each partial clip query, report:

- correct canonical source at rank 1 and rank 5;
- source mapping Recall@K;
- offset error for matched source intervals (median/P90 in seconds);
- missing/ambiguous mapping rate;
- false mapping rate to a different take.

Offsets are `MATCHED` approximate provenance unless independently refined from
the source. The benchmark must never turn a rounded or semantic offset into a
frame-level edit point. **[EVIDENCE]** This restriction follows the VDF note's
explicit offset limitation at SHA `657605427548d37f4b49402cd57b152588671c0a`.

### 6.3 Duplicate-aware retrieval reporting

For every provider, report both raw and canonical/diversity-collapsed ranking.
Also report `duplicate_fraction@K`: the fraction of top-K results that resolve to
the same canonical source or derivative group. High raw Precision@K with high
duplicate fraction is not equivalent to a useful list of alternatives.
**[INFERENCE]**

## 7. Human editorial usefulness

Editorial usefulness is an evaluation arm, not a hidden proxy for semantic
ground truth. Gold relevance and human utility should be linked but separately
reported.

### 7.1 Blinded review unit

Present editors with a standardized candidate card containing the query, source
thumbnail/playback, candidate interval, orientation, and measured technical
metadata. Hide provider/model identity, ranking score, and run cost. Use the
same playback controls and candidate count for every arm. If a timestamp is
semantic-only, display it as such; do not display a false frame-accurate cue.

Use at least three independent editors where feasible. If fewer are available,
report the arm as exploratory and do not use it as a hard acceptance gate.
Randomize item order per editor and retain order/timing to detect fatigue or
position effects. **[RECOMMENDATION]**

### 7.2 Decoupled rubric

Rate each candidate on separate 1–5 anchored dimensions:

| Dimension | 1 anchor | 3 anchor | 5 anchor |
|---|---|---|---|
| Query relevance | does not answer the query | partly answers it | directly answers it |
| Temporal completeness | key event is absent/truncated | useful but needs boundary work | event is complete with workable bounds |
| Technical usability | unusable quality/decode/crop | usable after correction | technically ready for review/edit |
| Format/crop fit | requested orientation/crop fails | salvageable with compromise | clearly fits requested format |
| Editorial role fit | not suitable for requested hook/ending/beat | plausible with editing | strong candidate for the requested role |

Add a binary `would_use_in_edit_review` field and an optional free-text
justification. Do not average the five dimensions into an unvalidated “editorial
score” for the primary gate. Report dimension distributions, usable rate, and
pairwise system preference separately. **[RECOMMENDATION]**

Use an anchor-and-rotate plan if the candidate pool exceeds one session's
burden: all editors rate a shared anchor set, while rotating blocks expand
coverage. Record the allocation before rating. This prevents reliability from
being inferred from disjoint one-off ratings. **[RECOMMENDATION]**

### 7.3 Reliability and adjudication

Pre-specify weighted kappa for ordinal dimensions and an ICC or equivalent for
the continuous/aggregate use-rate summary. Report agreement on the shared
anchor/control set separately from rotating items. Disagreements should be
resolved by a named adjudicator only after independent ratings are locked.

Plant a small, blinded control set:

- a known-good candidate;
- a known-bad/non-relevant candidate;
- an ambiguous-boundary candidate;
- a duplicate-heavy list that tests whether repeated source content is noticed.

Controls are excluded from the primary provider estimate and reported as a
rubric-validity check. Their ratings are **[UNVERIFIED]** until collected.

### 7.4 Editorial estimands

Report:

- median and distribution of each rubric dimension by provider/configuration;
- `would_use_in_edit_review` proportion among top-K candidates;
- query-level “at least one usable candidate in top K” rate;
- pairwise blinded preference and tie rate;
- time-to-first-usable-candidate, when review timing is reliably captured;
- inter-rater reliability and control-item agreement.

An editorial gate should be based on a pre-declared non-inferiority or minimum
usable-rate rule, not on whichever provider has the largest unadjusted mean.
The target and margin are **[UNVERIFIED]** and must be frozen before ratings.

## 8. Cost, throughput, and reliability

### 8.1 Measured operational quantities

For each frozen run, record separately:

- indexing throughput: source hours processed per wall-clock hour;
- query latency: median/P90 from request to ranked candidates;
- candidate-refinement latency, if run;
- peak and average concurrency;
- retry, timeout, decode-error, and incomplete-output rates;
- cache hit/miss behavior and resume/restart behavior;
- local CPU/GPU time and, if available, measured energy;
- provider API units and billed cost from the actual run log;
- cost per source hour, cost per query, and cost per accepted/useful candidate.

Do not compare a cached local index with a cold cloud run without labeling the
condition. Do not treat a price estimate in the v1.0 report as a measured
cost. Local “$0 API” means no observed API charge, not zero hardware, power,
setup, or operator cost. **[INFERENCE]**

### 8.2 Cost/quality frontier

Report quality against resource tiers, for example:

1. cheap retrieval/index pass;
2. candidate-only enrichment;
3. dense/high-FPS temporal refinement;
4. optional provider fallback.

Each tier must identify what changed in sampling, model, and candidate count.
Choose a provider/configuration only after the quality–cost frontier and
failure behavior are visible. **[RECOMMENDATION]**

### 8.3 Repeatability

Run the same frozen query/configuration at least twice for stochastic providers
or until a pre-declared stability rule is met. Report rank overlap, first-hit
agreement, score/interval variation, and any provider error. A one-off run can
be descriptive but should not decide an acceptance gate. The repeat count is
**[RECOMMENDATION]** and may depend on API budget.

## 9. Candidate acceptance gates

The questions below are the acceptance checklist. Numerical values marked
“provisional” must be approved and locked before any frozen-test provider run.
If a gate fails because annotations, timestamps, or source identity are not
valid, the correct outcome is **benchmark invalid / repeat design**, not a
provider winner.

| Gate | Objective yes/no question | Primary evidence | Provisional target/status |
|---|---|---|---|
| G0 coverage/leakage | Are all planned strata represented, and are canonical groups disjoint across calibration/test? | achieved-hours table, source-group audit | **[RECOMMENDATION]** must be yes; otherwise no acceptance result |
| G1 ranked retrieval | Does frozen-test query-macro Recall@10 meet the pre-registered target, with family-stratified results and CI? | Recall@10, Hit@10, bootstrap CI | report target ≥90% is **[RECOMMENDATION]**, not approved |
| G2 early usefulness | Is the first useful result early enough for a reviewer, rather than only present somewhere in top 10? | MRR, P@5, time-to-first-usable | threshold **[UNVERIFIED]**; freeze before run |
| G3 temporal localization | Do relevant results achieve the pre-registered tIoU threshold and boundary-error target without timestamp guessing? | tIoU@0.30/0.50/0.70, P50/P90 boundary error, missing timestamp rate | “about ±2 s” is **[RECOMMENDATION]**; define percentile and strata first |
| G4 provenance | Are known exact/near/partial relations recovered with an acceptable false-duplicate rate? | subtype precision/recall, group purity/coverage | ≥95% recall is **[RECOMMENDATION]**; false-positive guard required |
| G5 partial-source mapping | Does a short clip map to the correct canonical source and a separately verified offset? | source Recall@1/@5, offset P90 | threshold **[UNVERIFIED]**; no frame claim from approximate offsets |
| G6 editorial utility | Do blinded editors find at least one usable candidate in top K at the pre-registered rate, with acceptable agreement? | usable@K, rubric dimensions, pairwise preference, reliability | margin/target **[UNVERIFIED]**; do not gate on an unblinded mean |
| G7 operational envelope | Is throughput/latency within the stated PoC budget, with failures and retries visible? | hours/hour, P90 latency, failure rate, actual cost | budget **[UNVERIFIED]**; freeze before run |
| G8 repeatability | Do repeated runs produce stable first hits, ranks, and intervals? | rank overlap, first-hit agreement, interval variation | stability rule **[UNVERIFIED]** |
| G9 evidence safety | Are MEASURED, MATCHED, VISUALLY_OBSERVED, and EDITORIAL_INFERENCE fields preserved, with no automatic deletion or false frame precision? | schema/provenance audit | **[RECOMMENDATION]** mandatory; any violation blocks acceptance |

The provisional report targets are deliberately not enough by themselves:
Recall@10 can be high because results are duplicate copies; duplicate recall can
be high while false positives are unacceptable; and timestamp error can look
small on static scenes while failing fast motion. A gate passes only with
stratum, canonical-source, and uncertainty reporting. **[INFERENCE]**

## 10. Planned analysis and reporting

Before data collection, publish a short analysis plan containing:

1. primary estimand (query-macro canonical `Hit@10` or `Recall@10`, selected
   explicitly);
2. secondary ranking, tIoU, timestamp, provenance, editorial, and resource
   metrics;
3. exact relevance and one-to-one matching rules;
4. partition, query-family, no-hit, and duplicate-collapse rules;
5. bootstrap unit (query), confidence interval method, and provider-delta
   comparison;
6. missing/invalid-output handling and failure taxonomy;
7. frozen thresholds and cost budget;
8. reviewer allocation, blinding, controls, reliability, and adjudication;
9. output schema and provenance fields;
10. stopping/rollback rule if provider calls, cost, or media integrity violate
    the run contract.

Report point estimates with intervals and per-query/per-family distributions,
not only pass/fail or p-values. The number of queries is small enough that a
single striking result will be fragile; query-level bootstrap intervals and
failure examples are essential. **[INFERENCE]**

### Minimum machine-readable result record

The future harness, if later approved, should emit records of this shape; this
document does not authorize building it:

```text
benchmark_run_id, source_manifest_digest, query_manifest_digest,
provider, model, config_digest, timestamp_precision,
query_id, candidate_rank, candidate_id, canonical_source_id,
asset_id, start_sec, end_sec, score,
semantic_relevance_grade, matched_gold_id, tiou,
onset_error_sec, offset_error_sec,
duplicate_relation, canonicalized_rank,
editorial_rating_record_id, api_cost, compute_seconds,
status, failure_reason, evidence_class
```

`start_sec`/`end_sec` without frame/PTS provenance remain semantic-window or
matched-offset values. `status=NOT_OBSERVED` is preferable to a guessed value.

## 11. What remains unknown before execution

- **[UNVERIFIED]** the exact ten-hour source slice, consent/usage boundary,
  duration distribution, and availability of each query family;
- **[UNVERIFIED]** annotation burden, inter-annotator agreement, and the number
  of valid positive/no-hit queries;
- **[UNVERIFIED]** current local/cloud model versions, actual quality,
  throughput, provider limits, and billed price;
- **[UNVERIFIED]** whether VFR/PTS information and deterministic refinement are
  available for every source;
- **[UNVERIFIED]** duplicate/partial-source prevalence and VDF false-positive
  behavior on this archive;
- **[UNVERIFIED]** the editorial panel size, feasible review burden, and
  reliability of the proposed rubric;
- **[UNVERIFIED]** whether any provider returns stable, source-grounded
  timestamps rather than semantic estimates.

No provider is accepted, rejected, or made a production dependency by this
design. **[RECOMMENDATION]** Keep Local, DeepSeek, Gemini, and optional
TwelveLabs as benchmark arms until the frozen test and resource envelope are
observed.

## 12. Evidence register

The benchmark design was grounded in these local artifacts; no external source
tree or media dataset was inspected for this document.

| Path | Analyzed SHA/revision | Use in this design | Evidence status |
|---|---|---|---|
| `reference-pack/video_embeddings_evaluation_framework/NOTES.md` | `4efffd37bee3ba8ee75b98cd3409108570027c46` | offline evaluation scope, tIoU/AP and segmentation vocabulary, explicit non-claim about frame accuracy | **[EVIDENCE]**; no execution/quality result |
| `reference-pack/video_embeddings_evaluation_framework/source/temporal_action_localization/libs/utils/metrics.py` | curated at `4efffd37bee3ba8ee75b98cd3409108570027c46` | source-level tIoU matching and interpolated AP mechanics | **[EVIDENCE]**; adapted concept, not runtime dependency |
| `reference-pack/sage/NOTES.md` | `fe6facc507fb7b65e806adc45224b971aca3fc1e` | fixed two-second clip comparison, coverage validation, paired timeline, and limitations | **[EVIDENCE]**; no provider/media run |
| `reference-pack/videoduplicatefinder/NOTES.md` | `657605427548d37f4b49402cd57b152588671c0a` | duplicate/near/partial relation vocabulary and approximate offset caveat | **[EVIDENCE]**; no scan or accuracy result |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md` | authoritative content SHA-256 `c789a924c618ec47651cfd79bac1117c3609d26bc751d5e16bd756ce35c4e3af` | proposed 10-hour slice, query examples, metrics, and provisional acceptance ideas | **[RECOMMENDATION]** in report; not measured |
| `docs/audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md` | repository `7ccc7cd4523deea5247db2d2fa97cd4c707e1d95` | benchmark-before-provider-lock and no-harness Phase-0 boundary | **[EVIDENCE]** project guidance |

## Verification state

- **[EVIDENCE]** This file is a conceptual benchmark design only.
- **[UNVERIFIED]** No benchmark harness, provider call, annotation session,
  media download, quality estimate, cost measurement, or timestamp validation
  was performed.
- **[RECOMMENDATION]** Obtain explicit architecture approval for the frozen
  query/ground-truth protocol and numerical gates before implementing any
  benchmark tooling.
