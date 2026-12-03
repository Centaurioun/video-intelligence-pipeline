# VIP-07 R1–R2 Retrieval Evaluation and Capability Studies Plan

> Research plan only. R1 protocol preparation is independent; operational evaluation and model/media processing require a later specific grant. Held-out labels must remain unavailable to builders.

**Goal:** Determine whether admitted retrieval returns useful moments on independent held-out sources, and run only capability studies tied to explicit evidence gaps.

**Architecture:** Freeze an immutable blinded protocol with source/event independence, queries, treatment and comparator. Use paired query-family outcomes with clustered uncertainty and human relevance judgments. Keep query, representation, candidate coverage, temporal sampling, preprocessing, fusion and adaptation as separate factors.

**Tech Stack:** Existing evidence-ledger conventions, authorized candidate exports if later granted, independent human reviewers and locked adjudication record. Do not add a benchmark platform by assumption.

**Spec:** Approved VIP-07 design §§8–9 and §11.

## Global Constraints

- The 59-frame /177-cell retrospective material is not a prospective benchmark.
- Freeze the protocol digest before held-out results are visible.
- AI consensus, model scores and synthetic tests are not human gold.
- No cohort is admitted without rights, independence and prior-exposure review.
- Candidate materialization, protected media, inference and human review operation require a later grant.
- R2 is optional and evidence-gap-triggered; do not repeat the spike campaign without a named gap.

## Review Focus

- Adjacent crops/renamed files from one source/event stay in one dependency group.
- Incomplete top-five judgments stay in the fixed denominator and make the primary outcome inconclusive.
- Query families linked to multiple source/event groups stay in one connected cluster.
- Treatment and comparator use the same admissible corpus and candidate evidence; metadata-only retrieval cannot be the sole EG2 comparator.
- Post-hoc threshold or alias changes invalidate confirmatory acceptance.

## R1 Preparation Tasks

### Task 1: Inventory the retrospective 59/177 gap

Record source/event/query coverage, review status, prior exposure and unknowns. Preserve historical identity; do not relabel it as prospective or convert AI consensus to human labels.

**Acceptance:** inventory separates human judgments, unjudged items, AI-only evidence and source eligibility NOT_OBSERVED.

### Task 2: Freeze population, query, treatment and comparator

Specify source/event/performance split, predefined query families/inclusion rules, candidate pooling, moment unit, event dedup, randomized rank presentation and tie rules. Before held-out reveal, use only a declared development cohort to select the treatment and choose the primary comparator from a predeclared eligible-baseline set using mean useful@5; the strongest existing EG2 single-query baseline is mandatory if available. Freeze eligible baselines, selection metric, tie-break rule, selected treatment and comparator in the protocol digest before opening held-out results. Do not tune query aliases or choose the comparator on held-out outcomes.

Primary endpoint: macro mean binary human-rated useful precision at 5. For each query/system, score first five distinct useful-moment units; useful=1, not useful or not enough evidence=0, missing rank=0, denominator fixed at five. Near-duplicate windows mapping to one adjudicated event count once per query/system, retaining highest-ranked occurrence. Distinct moments from one source remain distinct.

### Task 3: Freeze human rating and adjudication

Require two independent blinded judgments per pooled moment. Mask system/comparator identity and scores; randomize pool order. A moment is useful only when the query-named subject/action/event is directly supported by the visible source evidence and there is enough contextual evidence to identify the relevant moment; e.g. a query for a pirouette is useful when the queried performer is visibly completing a pirouette. It is not useful when the clip shows a different subject/event or does not depict the requested action; e.g. audience footage for a performer-action query. Use not enough evidence when occlusion, image quality, missing context or source/time attribution prevents a reliable decision; it scores 0 in the fixed endpoint and is reported separately. Record temporal attribution uncertainty as a separate field, not a substitute usefulness rating. Adjudicate disagreement while preserving original ratings, exclusions and missingness. Judges do not see scores; held-out labels cannot feed query or alias tuning.

### Task 4: Freeze clustering, feasibility and analysis

Associate each query family with source/event groups generating query and relevance intent. Connected queries across multiple groups stay together. Resample complete predeclared clusters, not items. Assess cluster count, sample-size feasibility, reviewer completeness, type-I behavior, power at Δ=+0.10 (proposed planning target ≥80%) and interval precision under this method. State method; do not invent a post-hoc cluster-count threshold.

Acceptance requires observed paired macro difference Δ̂ ≥ +0.10 absolute and clustered 95% lower confidence bound above zero. This supports observed meaningful gain with evidence against zero; it does not prove 95% confidence that true gain exceeds +0.10. Infeasibility or too few independent clusters means INCONCLUSIVE; do not loosen the criterion.

### Task 5: Freeze missingness, burden, cost and stops

Every pooled top-five item requires adjudication; unjudged positions stay in denominator and make affected result INCONCLUSIVE. Freeze latency/cost/resource ceilings, source/reviewer stop, exposure stop and unsafe-evidence stop. Report per-query/source outcomes, strict/broad relevance, coverage, disagreement, incomplete evidence and cost.

### Task 6: Conditional candidate-output generation

Requires the R1.1/R1.2 protocol, feasibility and rights/source gates; accepted P1.2/P2.1 shared-core treatment and comparator outputs; and a grant naming cohort, candidate-generation authority, base/runtime, source boundary, resource ceiling and evidence policy. Generate treatment and comparator evidence on the same authorized corpus using the frozen query set and ranking rules. Before any label is revealed, bind an immutable candidate bundle to the product candidate SHA, runtime/model and representation-generation identities, query-set digest, treatment and comparator fingerprints, corpus/source-manifest digest, candidate-pool/dedup rules, evidence and temporal provenance, and artifact digest. Any change to those inputs creates a new bundle and requires protocol re-adjudication before held-out judgments.

**Acceptance:** treatment and comparator artifacts are attributable, complete, same-corpus and frozen before review; otherwise mark NOT RUN/INCONCLUSIVE and do not start ratings.

### Task 7: Conditional blinded human review and confirmatory analysis

Requires the frozen candidate bundle from Task 6, complete reviewer assignment/capacity and a separate grant naming reviewers, privacy boundary and disclosure rules. Show blinded, randomized item evidence; collect two independent ratings and adjudication under the frozen rubric; then analyze without post-hoc query, label or threshold changes. Preserve original ratings, exclusions and missingness. Record negative or inconclusive outcome honestly. If any authorization or completeness predicate fails, record NOT RUN and park descendants.

## R2 Conditional Single-Factor Studies

Start only after naming the evidence gap and the decision the result could change, comparator, cohort boundary, cost and endpoint. Change one factor:

- Query-side: original vs curated multilingual aliases vs controlled multi-query; hold model/vectors/corpus/sampling/preprocess/pool fixed.
- Candidate coverage: existing vs additional segment/action candidates; hold query/representation/sampling/preprocess fixed.
- Temporal sampling: CONTEXT vs one bounded alternative; hold query/model/source cohort/preprocess fixed.
- Preprocessing: current vs one named alternative; hold query/model/sampling/candidates fixed.
- Fusion: dense-only, lexical-only and frozen dense+lexical; same corpus/query.
- Adaptation: frozen EG2 vs separately approved adapter/checkpoint; same cohort/query/sampling/preprocess.

Consider reference-image/video, visual RAG or agentic retrieval only if local runtime supports it and preregistration separates contribution. MediaPipe classification requires explicit value case and comparison. New vector store requires measured current-index failure. No study is mandatory by feature list.

**Acceptance:** one frozen factor, paired admissible evidence, costs and causal limitations recorded. No causal attribution when factors change together.

## Evidence and Stop Rules

Bind protocol digest, cohort/query identity, treatment/comparator, model/runtime/representation, candidate pool, judgments/adjudication and analysis version to immutable artifacts. Stop for rights uncertainty, held-out leakage, incomplete primary ratings, broken blinding, source/time mismatch, resource ceiling, or insufficient independent clusters. Model consensus and spike cosine values cannot promote results.

**Not executed:** No dataset, media, model, candidate generation, human evaluation or statistical analysis was run for this plan.


## AI-Benchmark Design Review

**Evaluation question:** Does the selected retrieval treatment increase the fraction of distinct top-five moments that independent human reviewers judge useful, compared with the strongest frozen relevant retrieval baseline, on untouched held-out source/event groups?

**Arms:** selected treatment and strongest comparator, same query set, admissible corpus, candidate evidence format and resource boundary; include current EG2 single-query baseline when available. A metadata-only arm may be diagnostic but cannot be the sole comparator for an EG2 gain claim. System identity and score are masked from judges.

**Reference and unit:** independent human judgments define usefulness for each retrieved moment; unit is one (query family, system arm, ranked distinct moment). Missing ranks count as not useful. R1 is a retrieval-output quality benchmark, not an expert-versus-model answer benchmark.

**Decoupled rubric:** (1) moment usefulness: 0 not useful, 1 useful; (2) evidence sufficiency: 0 insufficient/ambiguous, 1 enough to judge; (3) temporal attribution confidence: unavailable/uncertain/source-native supported. Only usefulness enters the primary endpoint; the others explain failure and cannot be combined post hoc into a composite. Pilot anchors on a separate development set with at least one reviewer before locking. Preserve free-text justification and follow-up evidence request.

**Calibration probes:** use independently adjudicated real calibration items, blinded and randomized, separate from the primary cohort: a near-obvious relevant positive; a known mismatched moment; an instability probe made from a pre-adjudicated event where one crop includes enough context to observe the requested action and a paired shifted crop omits that context; expected change is evidence sufficiency, not the event’s ground-truth relevance; and a high-score mechanism contradiction where visual evidence does not support the query. Probes test rater attention and rubric comprehension only; exclude them from the primary estimate and report per-rater hit rates separately. Do not invent labels to fit a hypothesis or compute reliability on probes.

**Reviewer panel:** at least two independent human ratings per pooled primary moment, with a third qualified adjudicator for disagreement. Capture pseudonymous reviewer ID, relevant experience, prior AI-evaluation experience, expertise area, random order per reviewer, timestamps and assignment. Define expertise eligibility and recruitment/availability only after the grant provides the permitted panel and burden ceiling. Keep category tallies hidden from reviewers; show only overall progress. Reviewers rate each item standalone.

**Reliability:** report Krippendorff alpha for the binary usefulness rating with a 95% interval and exact agreement on a representative shared anchor set of real items; separately report calibration-probe hit rate. Proposed target alpha ≥0.80 on real anchors before treating the rubric as stable; justify through a separate blinded feasibility set and report CI precision. Do not present probe agreement as reliability. If feasibility misses the target, revise rubric before confirmatory collection, then freeze a new protocol digest.

**Allocation:** if candidate pool exceeds per-reviewer burden, use anchor-and-rotate: every reviewer rates the shared representative anchor set, then rotating unique blocks with at least two independent ratings per item. Freeze anchor membership, per-reviewer cap, minimum ratings, rotation seed and reviewer capacity before rating. Size anchor count for CI precision, not convenience. Compute max feasible unique pool from available reviewer capacity; if insufficient, reduce the prespecified pool before reveal or mark evaluation infeasible, never weaken minimum ratings after collection starts.

**Rating export:** freeze a versioned machine-readable schema before collection. Required record fields: pseudonymous reviewer ID and non-sensitive experience metadata; item and query-family ID; system arm with masked presentation mapping held by trusted evaluator; probe-arm flag; randomized order index; rubric ratings; standalone justification; optional follow-up; human judge type; elapsed seconds; adjudication link/status; missingness/exclusion reason; protocol digest. Opening a case or saving an unsubmitted draft cannot replace a submitted/withdrawn judgment; explicit edits/withdrawals are auditable and ambiguous ordering is adjudicated manually.

**Validity risks:** source/event leakage, system unblinding through scores or wording, query-family dependence, incomplete ratings, label-informed query edits, convenience reviewer panel, temporal ambiguity and post-hoc dedup. Each is addressed by the frozen split, masking, cluster assignment, fixed denominator, stop rule and retained uncertainty fields above.

**Decision:** ready for Architect adjudication as protocol preparation only. Not ready to collect until source rights, cohort independence, reviewer capacity, feasibility, full schema and explicit execution grant are established.
