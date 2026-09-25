# Gate-0 Diagnostic Protocol

**Program:** `chapter2-empirical-program-20260925-v1`
**Root:** P — Gate-0 Diagnostic Evaluation Architecture
**Stage:** 01–06 — scope, population/baseline/query/label protocol, estimands, denominators, missingness, preregistration, falsification, interface-independence audit, and terminal reconciliation
**Document status:** Stage-06 terminal Root-P reconciliation complete for 2A; protocol version `gate0-diagnostic-preregistration-v1.1.0` and primary analysis `gate0-primary-analysis-v1.0.0` are unchanged by Stage 06; 2A convergence and later 2B interface binding remain separate; no empirical execution authority
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`

## 1. Purpose

This document establishes the durable scientific frame for the Chapter-2A Gate-0 diagnostic evaluation. It is deliberately interface-independent. Earlier stage carry-forward/open-question sections remain historical provenance; the terminal Root-P state is the cumulative protocol through §53 together with `GATE0_PREREGISTRATION_CONTRACT.json` and the Root-P terminal handoff.

Gate 0 asks one narrow diagnostic question: whether one bounded local semantic visual-retrieval arm can materially improve useful-moment discovery over a transparent metadata baseline. The protocol must remain scientifically meaningful even if every final Chapter-1 function, class, CLI command, schema path, or adapter name changes.

This Root-P 2A protocol does not execute an experiment, create empirical evidence, authorize provider/model activity, authorize protected/archive media, or promote any Gate.

## 2. Binding authority consumed in Stage 01

The working frame is derived from the approved Chapter-2 design, approved orchestration plan, accepted 2A prompt decomposition, the repository project charter, and current Gate-0 conceptual authority.

Binding Chapter-2 objects:

- master design blob: `bf6f1aa3d1a90c2470d896877d02dcedc4399ff1`;
- orchestration-plan blob: `50fda6c9870591238fd9131deb7bef1f8e3753fa`;
- prompt-decomposition blob: `5a4f6a0e664d50c7d5808c5f33654fd026f10e73`.

Current conceptual Gate-0 authority preserves, among other things, the narrow diagnostic-retrieval purpose, one local semantic arm, one transparent metadata floor, assertion-level evidence discipline, source immutability, and the rule that semantic/model timing is candidate evidence rather than an exact edit boundary.

Where older/current Gate-0 documents contain detailed corpus, query, label, baseline, metric, or threshold mechanics, this Stage 01 does not silently re-freeze those details. The prompt decomposition explicitly assigns detailed population/baseline/query/label work to Stage 02 and later estimand/missingness/uncertainty work to subsequent Root-P stages.

## 3. Diagnostic research question

> Within a preregistered, authorized local evaluation population and fixed evaluation query set, does one bounded local semantic visual-retrieval arm improve human-judged useful-moment discovery relative to a transparent metadata baseline under the same evaluation conditions, with failures, missing outputs, exclusions, and uncertainty accounted for prospectively?

The question is directional but not outcome-assuming. A valid null or negative result is an admissible scientific outcome. Such a result does not constitute failure of the software project; it means that the tested Gate-0 diagnostic arm did not demonstrate the preregistered diagnostic improvement under the evaluated conditions.

The question concerns early useful-moment discovery. It does not establish frame-accurate edit boundaries, editor productivity/time savings, superiority to a strong production search system, provider superiority, archive-scale readiness, or production deployment fitness.

## 4. Population concept

The future scored population is a preregistered set of authorized local source revisions and associated evaluation opportunities selected under explicit inclusion, exclusion, provenance, policy, and held-out rules.

The population must support a fair paired comparison of the two Gate-0 arms and must preserve source identity/revision provenance. Development/configuration material, if any is permitted by the later protocol, must not leak into scored evaluation.

**Stage-01 boundary:** exact corpus size, source/session composition, sampling frame, development/evaluation split, source-disjointness mechanics, inclusion criteria, and exclusion criteria are reserved for Stage 02 or later Root-P stages as assigned by the prompt series. This section establishes only the population concept.

## 5. Evaluation-unit concept

The scientific comparison is paired at a preregistered query-level evaluation opportunity: both arms address the same query against the same eligible evaluation population, and the comparison is interpreted at the query level rather than treating returned candidate rows/windows as independent experimental replicates.

Candidate windows/results remain subordinate observations used to determine whether the query-level retrieval outcome satisfies the later-frozen relevance and metric rules.

**Stage-01 boundary:** exact aggregation, ranking depth, relevance threshold, denominator, family-level summaries, and primary/secondary metric formulas are not finalized here.

## 6. Baseline arm

The baseline is a transparent metadata-retrieval floor whose behavior must be understandable and auditable without semantic model inference.

Its scientific role is to provide a declared low-complexity comparison, not to stand in for the editor's complete manual search-and-scrubbing workflow and not to represent a strong production search engine.

The baseline must not consume human relevance labels, semantic-model outputs, generated semantic descriptions, or other information that would give it outcome or treatment leakage.

**Stage-01 boundary:** exact metadata fields, tokenization, normalization, score function, tie handling, candidate construction, and ranking mechanics are reserved for Stage 02.

## 7. Semantic arm

The treatment arm is exactly one bounded, locally executed semantic visual-retrieval arm. It is a diagnostic treatment, not a model tournament and not a cloud/provider fallback path.

Its semantic/model timestamps or technical windows identify retrieval candidates only. They do not authorize exact source-frame cuts or editorial boundaries. Any later exact temporal work remains subject to source-native PTS/timebase/frame evidence and the separate editorial decision boundary.

**Stage-01 boundary:** exact representation/model identity, sampling/window profile, pooling/scoring details, preprocessing, local runtime, and implementation binding are not finalized here. Scientific mechanics owned by Stage 02 or later Root-P stages remain to be frozen there; software/API binding belongs to 2B.

## 8. Query taxonomy

The evaluation query set must be preregistered before scored ranking and must represent editor-facing visible-moment retrieval intents broad enough to test more than one trivial lexical or visual case.

The taxonomy may include positive visual-moment intents and, where scientifically justified by the later protocol, absent/null intents used as separate diagnostics. Query wording must not be created or revised after observing scored arm outcomes.

**Stage-01 boundary:** exact query families, counts, language rules, positive/absent composition, development queries, and wording governance are reserved for Stage 02.

## 9. Human relevance labeling

Future relevance evidence must come from authorized human review under a versioned labeling protocol with reviewer provenance, uncertainty handling, and safeguards against ranker/label leakage.

Human labels are evaluation evidence, not ranker inputs. Label creation, adjudication, and any post-ranking audit must be structured so that outcome-visible changes cannot be represented as if they were part of the original preregistration.

No real human visual observation is performed or claimed by this Stage 01.

**Stage-01 boundary:** exact reviewer count, relevance scale, blinding method, event/window labeling procedure, adjudication rule, and label-version invalidation rule are reserved for Stage 02.

## 10. Estimands

The primary scientific target is the paired diagnostic difference in useful-moment discovery between the semantic arm and metadata baseline over the frozen evaluation units.

The protocol must preserve a result in which the estimated difference is zero, negative, small, uncertain, or otherwise insufficient to support a positive diagnostic interpretation.

Secondary diagnostics may later describe ranking quality, failure/coverage behavior, or operational characteristics, but they must not replace the preregistered primary estimand after outcomes become visible.

**Stage-03 resolution:** the primary metric/estimand, ranking depth, fixed denominator, and secondary estimands are frozen in §§31–32. **Stage-04 resolution:** the diagnostic thresholds and machine-readable decision serialization are frozen in §§42–44 and `GATE0_PREREGISTRATION_CONTRACT.json`.

## 11. Missingness and exclusions

Missing outputs, failed rankings, coverage failures, and excluded units must remain visible in the evidence package. They must not silently disappear in a way that improves the apparent result.

Exclusions require a declared reason and timing. Runtime or data failures must not silently shrink a frozen denominator unless the later preregistered estimand explicitly defines that behavior.

**Stage-03 resolution:** exact frozen-population/denominator semantics and missing/no-result/exclusion treatment are frozen in §§30 and 33–34. Retry serialization and executable binding remain later common-method/2B work and may not change these scientific semantics.

## 12. Uncertainty

The diagnostic comparison must report uncertainty appropriate to the paired evaluation structure and frozen analysis population.

The uncertainty method must be selected before scored outcomes are visible and must not be switched post hoc because another method produces a more favorable interpretation.

**Stage-03 resolution:** Gate-0's dependence unit, paired resampling rule, primary interval, and sensitivity principles are frozen in §35. Root-T convergence may reconcile common reporting defaults only through an explicit conflict record; it may not silently replace the Gate-0 primary estimand or its query-level dependence unit.

## 13. Leakage controls

The final protocol must prevent at least these forms of leakage:

- human relevance labels influencing arm ranking or treatment configuration;
- scored queries being rewritten after observing results;
- development/configuration evidence contaminating held-out evaluation;
- metadata baseline inputs incorporating semantic-model derivatives or gold labels;
- outcome-visible changes to metric, denominator, exclusions, thresholds, or analysis code being presented as preregistered;
- source-related duplicates/relations crossing declared development/evaluation boundaries in a way that invalidates independence assumptions.

Exact split and labeling mechanics are reserved for their assigned later stages, but the prohibition on leakage is part of the frozen scientific core.

## 14. Interpretation states

The eventual Gate-0 evidence package must distinguish at least four conceptual outcomes without conflating them:

1. **not executed / prerequisite-blocked** — no scored diagnostic interpretation is available;
2. **invalid protocol** — validity was compromised, so arm quality is not inferred from the run;
3. **valid positive diagnostic signal** — the preregistered comparison supports the later-frozen positive diagnostic rule;
4. **valid null or negative diagnostic signal** — the run is valid but does not support the later-frozen positive diagnostic rule.

Stage 03 refines these into explicit validity, sufficiency, descriptive-direction, and uncertainty semantics in §36. **Stage-04 resolution:** §43 serializes the final Root-P diagnostic thresholds/states while preserving those analytic dimensions separately.

A positive Gate-0 result remains narrow: it does not prove editor time savings, production-search superiority, frame-accurate editing, provider superiority, archive-scale reliability, or Gate promotion. A null/negative result is valid evidence and must not be converted into repeated arm/metric changes until something passes.

## 15. Deferred interface binding

The frozen scientific protocol must not depend on current Chapter-1 implementation symbols.

The following are `DEFERRED_INTERFACE_BINDING`:

- final Python function/class/module names;
- final CLI commands and flags;
- final schema and artifact path names;
- exact runner/adapter entry points;
- exact Chapter-1 branch or implementation SHA bindings;
- concrete serialization and harness wiring used to execute the protocol.

Those bindings belong to Chapter 2B after an immutable owner-accepted Chapter-1/O candidate exists.

If the final software cannot expose a load-bearing observation required by the frozen protocol, 2B must record `SOFTWARE_OBSERVABILITY_GAP`. The protocol must not be silently weakened to fit the software.

## 16. Decision-state table

| Decision | State | Stage-01 disposition |
| --- | --- | --- |
| Gate 0 is a diagnostic of early useful-moment discovery, not the full product | `FROZEN_SCIENTIFIC_CORE` | Preserve the narrow retrieval question. |
| The comparison has one bounded local semantic visual-retrieval arm and one transparent metadata baseline | `FROZEN_SCIENTIFIC_CORE` | Two-arm scientific topology is fixed; detailed mechanics are not. |
| The metadata comparator is a transparent floor, not a validated model of full manual search or a strong production baseline | `FROZEN_SCIENTIFIC_CORE` | Interpretation must remain narrow. |
| A valid null or negative result is admissible | `FROZEN_SCIENTIFIC_CORE` | Do not treat non-improvement as project failure or trigger post-hoc metric shopping. |
| Human relevance evidence is separate from ranker inputs and must retain reviewer/version provenance | `FROZEN_SCIENTIFIC_CORE` | Exact reviewer/rubric mechanics remain Stage-02 work. |
| Missingness, failures, exclusions, and denominators are prospectively governed and cannot be silently outcome-optimized | `FROZEN_SCIENTIFIC_CORE` | Exact accounting rules remain later Root-P/T work. |
| Semantic/model/provider timing is candidate evidence only and cannot authorize exact edit boundaries | `FROZEN_SCIENTIFIC_CORE` | Exact temporal work remains source-native and later-gate. |
| Source immutability and assertion-level evidence discipline remain governing invariants | `FROZEN_SCIENTIFIC_CORE` | Stage-01 design creates no stronger evidence. |
| Final API/CLI/schema/module/runner binding | `DEFERRED_INTERFACE_BINDING` | Bind only in 2B to the immutable accepted Chapter-1/O candidate. |
| Exact executable result/artifact adapter surface | `DEFERRED_INTERFACE_BINDING` | Scientific meaning precedes implementation mapping. |
| Broader Gate-1 representation/provider/capability study based on Gate-0 evidence | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | No automatic promotion; later study requires valid evidence and separate authority. |
| Any stronger baseline/model/provider expansion motivated by the Gate-0 outcome | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Gate 0 cannot silently widen itself after seeing results. |

## 17. Open questions carried forward

The following are bounded, non-blocking Stage-01 open questions with explicit later ownership:

- **Stage 02:** exact population/sampling frame, development/evaluation split, and source-relation leakage rules;
- **Stage 02:** exact transparent metadata baseline mechanics;
- **Stage 02:** exact query taxonomy, counts, wording governance, and absent/null-query role;
- **Stage 02:** exact human relevance scale, reviewer count, blinding, adjudication, and label-version rules;
- **Later Root-P stage:** exact primary/secondary estimands, ranking depth, thresholds, denominator, missing/no-result handling, and exclusions;
- **Later Root-P + Root T convergence:** exact uncertainty, resampling, multiplicity, identity/versioning, and analysis-freeze conventions;
- **2B:** exact binding to final software interfaces and executable artifact schemas.

These open questions are not permission to resolve later stages now.

## 18. Stage-01 adversarial self-check

- **Interface independence:** the scientific question and protocol skeleton remain coherent if all final Gate-0 function/class/CLI names change.
- **Null/negative admissibility:** the protocol explicitly allows valid null or negative evidence without relabeling it software-project failure.
- **Temporal discipline:** no semantic timestamp is treated as an exact edit boundary.
- **Observation discipline:** this Stage 01 claims no real retrieval outcome, human visual observation, provider/model activity, protected-media activity, or scored execution.
- **Scope discipline:** detailed population/baseline/query/label rules remain bounded for Stage 02; later estimand/statistics/interface work is not executed here.

---

## 19. Stage-02 resolution and scope

Stage 02 resolves the population, transparent metadata-baseline, semantic-arm, query, human-label, split, and leakage questions deliberately left open by Stage 01.

The rules below supersede only the Stage-01 boundary statements that said these topics were still reserved. They do not supersede the Stage-01 diagnostic question, narrow interpretation, source-preservation rules, evidence discipline, admissibility of null/negative evidence, or the separation between scientific protocol and Chapter-1 interfaces.

No source file is selected here, no protected media is inspected, no ranking is executed, and no label is observed. Actual corpus membership, source identities, and final execution manifests require later authorization and preregistration.

## 20. Population and sampling frame

### 20.1 Conceptual sampling frame

The Gate-0 sampling frame is the set of authorized, already-local performing-arts source revisions that can be placed under immutable source identity/revision provenance and local-use policy before any scored retrieval is run.

The bounded evaluation corpus must contain 60–120 minutes of eligible media from at least three recording sessions and at least six source revisions. A separate 10–15 minute development corpus is permitted for feasibility and configuration work. Development material never contributes to the scored evaluation denominator.

These are scientific envelope requirements, not an assertion that any such media have been selected or observed in this stage.

A source revision is eligible only when all of the following are true before allocation:

- its source occurrence and revision can be distinguished from derived artifacts;
- policy permits the contemplated local evaluation;
- the selected media stream can later be attributed back to that revision;
- known relation/duplication information needed for split control is available or explicitly NOT_OBSERVED;
- inclusion does not depend on either retrieval arm's scored result.

A source is not made eligible merely because an arm can process it. Conversely, sparse metadata does not make an otherwise eligible source ineligible; sparse metadata is part of baseline coverage behavior and must remain visible.

### 20.2 Relation-cluster rule

Before development/evaluation allocation, known exact-byte copies, transformed/transcoded copies, partial copies or excerpts, and source revisions from the same recording session are placed in one source-relation cluster for split purposes.

A relation cluster is assigned wholly to development or wholly to evaluation. No known relation cluster may cross the boundary.

When relation status is uncertain, the uncertainty is recorded rather than silently treated as independence. Conservative co-assignment is preferred when the uncertainty could plausibly leak substantially overlapping visual content.

### 20.3 Evaluation units

Four unit types are distinct and must never be collapsed:

| Unit | Scientific role |
| --- | --- |
| Source/video unit | One immutable source revision in the frozen corpus. It defines the media universe and provenance, not an experimental replicate by itself. |
| Query unit | One versioned natural-language retrieval intent in the frozen evaluation set. The paired arm comparison is interpreted at this level. |
| Candidate/result unit | One arm-returned, source-attributed candidate interval/result for a query. Candidates are subordinate observations and are not independent experimental replicates. |
| Human-judgment unit | One reviewer's blinded judgment of one query–candidate presentation under one label-protocol version. Independent reviewer judgments remain distinct until adjudication. |

The primary paired evaluation opportunity is one frozen evaluation query presented to both arms over the same frozen evaluation population. Later stages may define how candidate-level judgments are reduced to query-level metrics, but they may not redefine candidate rows as independent replicates.

## 21. Transparent metadata baseline

### 21.1 Scientific role

The metadata arm is a deliberately transparent lexical floor. It tests whether the semantic visual arm improves useful-moment discovery over information that a real archive can legitimately expose without inspecting audiovisual content semantically.

It is not a proxy for complete manual browsing/scrubbing, not a strong production-search benchmark, and not evidence of editor time savings.

### 21.2 Eligible metadata

The baseline may use only pre-existing source-level catalog metadata that existed independently of this experiment and was available before evaluation-query outcomes were known.

Eligible classes include, when actually present and authorized:

- original source basename/title;
- archive-relative folder or collection labels that carry descriptive meaning;
- pre-existing human-maintained source descriptions or notes;
- pre-existing event, production, venue, date, performer/role, instrument, program, or category tags;
- other source-level descriptive catalog fields satisfying the same provenance rule.

The actual field inventory must be declared before scored ranking. A field is not added or removed because it helps or hurts either arm on held-out queries.

Absolute filesystem roots, user/account identifiers, or unrelated path components are not scientific metadata and must not be used merely because they are technically available.

### 21.3 Forbidden baseline information

The metadata baseline must not consume:

- gold/relevance/usefulness labels;
- either arm's ranked outputs, scores, or candidate identities;
- generated captions, model descriptions, semantic summaries, embeddings, or visual features;
- experiment-generated transcript, OCR, ASR, or other content-derived enrichment;
- post-freeze annotations created after viewing scored results;
- semantic-arm timestamps, windows, or representation-specific features;
- reviewer comments created for this evaluation.

A pre-existing human catalog description remains eligible metadata; a description generated from the media for this study does not.

### 21.4 Retrieval semantics and coverage

The baseline is lexical and deterministic. It may normalize declared eligible text fields and the unchanged query, but it may not add semantic expansion, learned reranking, embedding similarity, or model-generated synonyms.

Its exact lexical normalization, overlap/scoring rule, field concatenation/weighting rule, and deterministic tie rule must be frozen before held-out ranking and must be auditable from the run configuration. Those mechanics may be implemented later, but 2B may not widen the information boundary above.

For every source/query opportunity, baseline state must distinguish at least:

- eligible metadata present;
- eligible metadata structurally absent/empty;
- eligible metadata present but no lexical signal/match under the frozen rule;
- baseline execution/serialization failure;
- ranking produced normally.

Missing or weak metadata is observed baseline coverage, not a reason to remove the source or query after results are known. Exact metric treatment of these states belongs to the later missingness/denominator stage.

## 22. Semantic visual arm

The treatment arm is exactly one bounded, locally executed text-to-visual semantic retrieval arm.

Its scientific information boundary is:

- natural-language query text;
- visual content derived from the frozen source population;
- source/revision identity needed only for attribution and candidate mapping.

It must not use gold labels or post-outcome reviewer information. It must not receive baseline-only catalog text as a fusion feature for the Gate-0 comparison. Metadata needed only to map a returned candidate back to its immutable source identity is provenance, not a ranking feature.

Stage 02 deliberately does not select a model, provider, checkpoint, embedding family, final representation, technical window profile, pooling method, or repository API. Any later selection/configuration may use only the development split and non-held-out evidence permitted by the frozen protocol.

Semantic/model time coordinates remain candidate evidence only. They do not establish exact edit boundaries.

## 23. Query taxonomy and fixed allocation

### 23.1 Query-set size

The confirmatory evaluation set contains exactly 32 queries:

- 24 positive queries, six in each of four primary families;
- eight plausible absent/null queries, two in each primary family.

A separate development set contains exactly eight queries, two per primary family. Development queries and evaluation queries are disjoint.

The evaluation query set is fixed before either arm ranks held-out evaluation media.

### 23.2 Primary query families

Every positive and absent/null query has exactly one primary family:

1. **Appearance / visible attribute** — costume, clothing, color, prop, instrument, person/role appearance, or another visually decidable attribute.
2. **Visible action / performance event** — dance/ballet movement, gesture, pose, jump/turn/landing, playing/conducting activity, entrance/exit, bow, or another visible action.
3. **Interaction / formation / spatial relation** — duet or group interaction, partner relation, ensemble formation, spacing, synchronization-visible relation, or subject-to-object relation.
4. **Scene / staging / composition / camera** — stage or rehearsal context, scenery/lighting, wide/close framing, camera movement/viewpoint, audience/stage relation, or another visually decidable scene/composition condition.

The taxonomy is intentionally visual. Purely auditory intents such as a specific note, melody, spoken phrase, or audio quality are outside Gate 0.

### 23.3 Cross-cutting stratification tags

Primary-family balance alone is insufficient. Each query is also tagged, without changing its primary family, for the applicable cross-cutting strata:

- performing-arts domain: dance/ballet, music performance, mixed/other performing arts;
- subject scale: individual, pair/small group, ensemble/crowd;
- intent complexity: single-attribute/action versus relational/compositional multi-constraint;
- expected temporal character: momentary versus sustained visual state.

These tags support later family/stratum reporting and reveal a query set accidentally concentrated in one easy visual regime. They do not create additional independent replicates.

No cross-cutting stratum may be deleted after seeing arm results.

### 23.4 Query authoring and reserve rule

Query wording must be editor-facing natural language. Model-generated query text, model-derived paraphrases, and wording copied from semantic-arm outputs are forbidden.

Before any held-out arm ranking:

1. freeze an ordered candidate query bank and reserve list for every primary family;
2. freeze each query's wording, primary family, cross-cutting tags, intended positive/absent status, and version;
3. freeze the semantic-arm configuration using development-only evidence;
4. perform independent human gold review of evaluation media without access to arm rankings;
5. if a planned positive query has no confirmed useful event, replace it only with the next preregistered reserve query in the same family;
6. if a planned absent query contains a confirmed useful event, replace it only with the next preregistered absent reserve query in the same family;
7. retain every replaced query and reason in the audit trail;
8. freeze the final 24-positive/eight-absent evaluation set and content digest before either arm ranks it.

No query is rewritten, dropped, re-family-assigned, translated, or substituted because its retrieval result is weak or unfavorable.

A later correction to wording or family assignment creates a new query-set version; it does not rewrite the prior frozen version.

## 24. Human relevance/usefulness labels

### 24.1 Reviewer question

For every candidate presentation, the reviewer answers:

> Given this query and only the source-neutral visual evidence shown, would an editor reasonably retain this candidate for closer inspection because it visibly satisfies the requested moment?

The question is about useful-moment discovery, not exact edit-boundary quality, production readiness, artistic merit, or whether the reviewer personally prefers the shot.

### 24.2 Allowed label states

Exactly four candidate-judgment states are allowed:

| State | Meaning |
| --- | --- |
| 0_IRRELEVANT | The shown visual evidence does not establish the requested intent. |
| 1_RELATED_NOT_USEFUL | The candidate is related or suggestive but does not visibly establish a sufficiently useful review candidate. |
| 2_USEFUL_MATCH | The requested visible moment/condition is established well enough that an editor would reasonably retain the candidate for closer inspection. |
| U_UNJUDGEABLE | The evidence cannot be judged reliably because the presentation is technically insufficient, corrupted, missing, or genuinely indeterminate. |

U_UNJUDGEABLE is not silently coerced to 0 or 1. Its later metric/denominator treatment is owned by the missingness stage.

### 24.3 Gold review and reviewer count

The evaluation label version is built by at least two independent human reviewers.

Before held-out arm ranking, reviewers inspect the evaluation corpus for the frozen candidate query bank and create a source-attributed event catalog sufficient to determine whether each planned positive query has at least one 2_USEFUL_MATCH event and whether each planned absent query has none observed under the protocol.

The reviewers label independently first. Original judgments are immutable provenance even after adjudication.

A one-reviewer execution may be retained only as exploratory evidence and cannot support the confirmatory Gate-0 diagnostic claim.

### 24.4 Disagreement and ambiguity

After independent review:

- identical judgments are accepted directly;
- 0-versus-2 disagreement requires explicit adjudication;
- any disagreement involving U_UNJUDGEABLE requires the technical insufficiency/ambiguity reason to be preserved;
- 0-versus-1 and 1-versus-2 disagreements are adjudicated under the same reviewer question, not averaged numerically;
- adjudication records the original reviewer states, adjudicated state, adjudicator identity/provenance, and reason.

If adjudication cannot resolve a candidate without new evidence, it remains U_UNJUDGEABLE rather than being forced into a favorable or unfavorable class.

### 24.5 Candidate-review blinding

After ranking, review of the union of candidates from both arms must be blinded to treatment identity.

The review presentation must hide:

- arm identity;
- arm score;
- arm rank;
- baseline metadata text;
- model/provider/representation identity;
- arm-specific thumbnails or formatting that could reveal provenance.

Candidate order is randomized or otherwise neutralized under a frozen rule. Overlapping duplicate candidates from the two arms are pooled/deduplicated before review so the same visual event is not presented twice merely because both arms returned it.

All candidates are re-presented from the source media using one arm-neutral review presentation rule. Reviewers see the query and only the common visual/context evidence allowed by that rule.

Exact UI/schema implementation belongs to 2B; the blinding semantics are frozen here.

### 24.6 Label-version integrity

Human labels are evaluation evidence, never ranker inputs.

If post-ranking blinded review discovers a previously missed 2_USEFUL_MATCH event or a mistaken absent-query classification that changes the frozen gold interpretation, the original label version is not silently patched and reused as confirmatory evidence.

Instead:

- preserve the original run and label version;
- record the correction as a new label version;
- classify analysis under the old version as exploratory/invalid for a fresh confirmatory pass where materially affected;
- require later preregistered handling before any new confirmatory claim.

This rule prevents outcome-visible label repair from being presented as if it preceded the run.

## 25. Split, held-out, and anti-leakage rules

The Gate-0 evaluation is held out along both media and query dimensions.

### 25.1 Source boundary

- Development and evaluation source-relation clusters are disjoint.
- No known exact, transformed, partial-copy, or same-session relation crosses the split.
- Evaluation media are never used for semantic-arm model/configuration selection.
- Sparse metadata never causes post-outcome removal from evaluation.

### 25.2 Query boundary

- Development queries are disjoint from evaluation queries.
- Near-duplicate/paraphrase intents belong to one query-intent cluster and may not be split across development and evaluation.
- Evaluation wording/family/tags are frozen before held-out ranking.
- Development retrieval results may inform development configuration but may not trigger rewrites of held-out query wording.

### 25.3 Label boundary

- Evaluation gold labels are unavailable to arm selection/tuning.
- Reviewers creating gold labels do not see either arm's held-out ranking.
- Candidate labels are not exported back into either ranker.
- Post-outcome corrections create a new version; they do not rewrite provenance.

### 25.4 Baseline/semantic information boundary

- Baseline ranking uses only eligible frozen metadata and query text.
- Semantic ranking uses query text and visual content, not baseline catalog text as a fusion feature.
- Neither arm may consume the other arm's scores/candidates for ranking.
- Neither arm may consume human labels.

### 25.5 Freeze chronology

At minimum, the durable chronology before a scored run must prove:

1. source identities/relation clusters and development/evaluation allocation frozen;
2. eligible baseline field inventory frozen;
3. development/evaluation query bank and reserve lists frozen;
4. semantic-arm selection/configuration frozen from development-only evidence;
5. evaluation gold-label version frozen and final query replacements completed under the reserve rule;
6. final evaluation query-set version/digest frozen;
7. only then may held-out rankings be generated.

Later Root-P/T work may add stronger freeze/identity requirements but may not weaken this order.

## 26. Stage-02 adversarial self-check

### Baseline fairness

The baseline is not restricted to basename/one directory merely for convenience. It may use legitimate pre-existing source-level catalog metadata under one prospectively frozen field inventory. Sources with sparse metadata remain in the population, with coverage state visible.

### Query-selection integrity

The query bank, reserve order, family assignment, and wording are frozen before held-out ranking. Replacement is allowed only before arm outcomes and only through the preregistered reserve rule. Replaced queries remain auditable.

### Reviewer leakage

Reviewers never see arm identity, score, rank, baseline text, or model identity during candidate judgment. Candidate visual material is re-presented under one neutral rule, and duplicate union items are collapsed before review.

### Stage-boundary scan

This Stage 02 introduces no claim of real media observation, provider/model execution, protected-media access, scored retrieval, Gate promotion, or exact Chapter-1 API binding. It introduces no Python symbol, CLI command, schema path, current runner name, or final representation implementation as a scientific requirement.

## 27. Stage-02 decision-state table

| Material decision | State | Stage-02 disposition |
| --- | --- | --- |
| Bounded 60–120 minute evaluation envelope plus separate 10–15 minute development corpus | FROZEN_SCIENTIFIC_CORE | Exact source identities remain unselected; the population envelope is fixed. |
| Known exact/transformed/partial-copy/same-session relation clusters cannot cross development/evaluation | FROZEN_SCIENTIFIC_CORE | Preserve conservative source independence. |
| Query is the paired scientific evaluation unit; candidates are subordinate observations | FROZEN_SCIENTIFIC_CORE | Later metrics reduce candidate judgments to query-level outcomes. |
| Baseline may use prospectively frozen, pre-existing source-level catalog metadata | FROZEN_SCIENTIFIC_CORE | Prevents an artificially starved comparator while preserving a transparent metadata floor. |
| Labels, semantic outputs, experiment-generated content enrichment, and post-outcome annotations are forbidden baseline inputs | FROZEN_SCIENTIFIC_CORE | Prevents treatment/outcome leakage. |
| Baseline remains deterministic lexical retrieval with prospectively frozen normalization/scoring/tie behavior | FROZEN_SCIENTIFIC_CORE | Exact code/API binding is not frozen. |
| Semantic arm is one local text-to-visual arm using query text plus visual content only for ranking | FROZEN_SCIENTIFIC_CORE | No model/provider/representation is selected here. |
| Evaluation query allocation is 24 positive plus eight absent/null; development has eight separate queries | FROZEN_SCIENTIFIC_CORE | Positive queries are balanced six per primary family; absent queries two per family; development two per family. |
| Four primary visual query families plus cross-cutting domain/scale/complexity/temporal tags | FROZEN_SCIENTIFIC_CORE | Provides performing-arts breadth without treating tags as independent replicates. |
| Ordered reserve lists and no post-ranking query rewrite/drop/reassignment | FROZEN_SCIENTIFIC_CORE | Blocks outcome-driven query selection. |
| Two independent reviewers minimum, four allowed candidate-label states, preserved adjudication provenance | FROZEN_SCIENTIFIC_CORE | One-reviewer runs are exploratory only. |
| Blinded pooled candidate review under one arm-neutral presentation rule | FROZEN_SCIENTIFIC_CORE | Arm/rank/score/model/baseline-text leakage is prohibited. |
| Post-outcome material label corrections create a new label version rather than silently repairing confirmatory evidence | FROZEN_SCIENTIFIC_CORE | Preserves preregistration chronology. |
| Selection rule for the single semantic-arm model/checkpoint/representation/windowing/pooling treatment configuration | FROZEN_SCIENTIFIC_CORE | The exact value is `NOT_SELECTED_OR_OBSERVED_BY_ROOT_P_2A`; it must be selected only from permitted development/non-held-out evidence and frozen before held-out ranking, without provider precommitment. |
| Exact runtime implementation, repository API, and software adapter used to realize the frozen semantic-arm configuration | DEFERRED_INTERFACE_BINDING | 2B binds software surfaces without changing the scientific treatment-selection rule. |
| Exact repository schema/path/API/UI used for query manifests, labels, candidates, and review presentation | DEFERRED_INTERFACE_BINDING | Current Chapter-1 implementation details are non-binding. |
| Any stronger production baseline, metadata+semantic fusion arm, provider comparison, or broader modality benchmark | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE | Such widening is outside Gate 0 and requires separate later authority/evidence. |
| Any Gate promotion or production claim from this diagnostic comparison | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE | A valid Gate-0 result remains narrow and does not itself promote a Gate. |

Every material decision added by Stage 02 is represented exactly once in this table.

## 28. Open questions carried forward after Stage 02

Stage 02 closes the population/baseline/query/label design slice. Remaining Root-P questions are narrower:

- Stage 03: exact estimands, ranking depths, denominators, missing/no-result scoring, exclusion rules, uncertainty, and sensitivity analysis;
- Stage 04: machine-readable preregistration contract, freeze/version fields, and final Root-P decision-state serialization;
- Stage 05: adversarial falsification and interface-independence review of the accumulated protocol;
- Stage 06: final Root-P reconciliation and terminal handoff;
- Root T / 2A convergence: shared experiment identity, cross-gate statistics/evidence/versioning conventions;
- 2B: exact final API/CLI/schema/runner binding and synthetic rehearsal against the immutable Chapter-1/O candidate.

No item above authorizes Stage 03 or later work in this stage.

---

## 29. Stage-03 resolution and scope

Stage 03 freezes the Gate-0 statistical target and the rules that prevent failure, missingness, or post-freeze exclusions from making either arm look better by silently changing the analyzed population.

This stage freezes:

- one primary paired diagnostic estimand;
- clearly subordinate secondary estimands;
- the positive-query and source-population denominator semantics;
- explicit treatment of valid no-result, arm-runtime failure, unavailable-arm, invalid-input, and unjudgeable states;
- exclusion timing and mandatory reason provenance;
- paired-comparison logic;
- query-level uncertainty and sensitivity principles;
- analytic interpretation semantics separating validity, estimability, descriptive direction, and uncertainty.

This stage does **not** choose a Gate PASS threshold, serialize the final preregistration contract, bind current Chapter-1 APIs/CLIs/schemas, execute retrieval, inspect protected media, call a provider/model, or promote any Gate.

## 30. Frozen analysis populations and denominators

### 30.1 Query populations

The frozen evaluation query version contains exactly 32 queries from Stage 02:

- \(Q_+\): exactly 24 positive queries, six in each of the four primary visual families;
- \(Q_0\): exactly eight plausible absent/null queries, two in each primary family.

The **primary diagnostic denominator is exactly 24 positive query IDs**. Each positive query contributes exactly one semantic-arm outcome and one metadata-baseline outcome under the same frozen query version, label version, source population, and review rule.

Absent/null queries are not mixed into the primary numerator or denominator. They remain a separate diagnostic set because Gate 0 does not claim calibrated abstention.

### 30.2 Source population

The frozen evaluation source population is the complete set of source revisions admitted after the Stage-02 pre-score inclusion/exclusion process and relation-cluster allocation. Both arms must address that same frozen source population.

Source revisions and source-relation clusters are **coverage/accounting units**, not extra independent primary replicates. A query searched across many sources is still one primary query-level experimental unit.

A source may leave the scientific population without penalty only **before** the scored population is frozen and only under a prospectively declared eligibility rule with a recorded reason and timing. After freeze:

- sparse metadata does not remove the source;
- no lexical signal does not remove the source;
- an arm-specific processing failure does not remove the source;
- a post-freeze unavailable source remains visible in coverage/failure accounting;
- a newly discovered defect that invalidates the scientific input, policy authority, identity, or comparability does not trigger denominator repair; it triggers the validity rule in §33.4.

### 30.3 Required denominator reporting

Every primary result must report at least:

- semantic Hit@10 numerator / 24;
- baseline Hit@10 numerator / 24;
- semantic-only, baseline-only, both-hit, and neither-hit pair counts summing to 24;
- the paired difference defined in §31;
- query-family raw numerators / 6;
- counts of valid no-result, arm-runtime failure, and unjudgeable-containing query-arm outcomes;
- source-level coverage counts over the complete frozen source population.

No successful-output denominator is permitted for the primary estimand.

## 31. Primary diagnostic estimand

For positive query \(q \in Q_+\) and arm \(a \in \{S,M\}\), where \(S\) is the semantic arm and \(M\) the metadata baseline, define:

\[
H_{qa}^{10} =
\begin{cases}
1, & \text{if at least one of the arm's first 10 ranked candidates has adjudicated }2\_USEFUL\_MATCH;\\
0, & \text{otherwise under the terminal rules below.}
\end{cases}
\]

The first ten positions are the arm's frozen ranked output for that query. A shorter valid list is not padded by searching beyond the declared ranked output after outcomes are visible.

The primary Gate-0 estimand is the **query-macro paired grade-2 Hit@10 difference**:

\[
\Delta_{10}
=
\frac{1}{24}
\sum_{q \in Q_+}
\left(H_{qS}^{10}-H_{qM}^{10}\right).
\]

Report both \(\Delta_{10}\) as a proportion/percentage-point difference and its equivalent hit-count difference over 24 queries.

Primary terminal scoring rules are:

- a valid empty ranking or valid no-signal/no-match result gives \(H_{qa}^{10}=0\);
- an arm-specific runtime failure after the scored comparison has validly begun gives \(H_{qa}^{10}=0\) and remains separately recorded as failure evidence;
- a top-10 set containing U_UNJUDGEABLE but no adjudicated 2_USEFUL_MATCH gives \(H_{qa}^{10}=0\) in the primary analysis and enters the sensitivity analysis in §35.4;
- a missing required judgment with no terminal allowed label is **not** silently coerced to zero; it invokes the insufficiency rule in §36;
- a protocol-invalid run produces no interpretable \(\Delta_{10}\).

This estimand intentionally measures end-to-end useful-moment discovery under the frozen Gate-0 conditions. It is an estimand over the frozen query set; it is not a claim that the 24 queries are a probability sample from every future editor request.

## 32. Secondary estimands and diagnostics

Secondary estimands are prospectively defined but cannot replace or rescue the primary estimand after outcomes are visible.

1. **Arm-specific Hit@10 levels.** Report each arm's grade-2 Hit@10 numerator / 24 alongside the primary contrast.
2. **Paired Hit@1 and Hit@5 differences.** Apply the same query-level binary rule at depths 1 and 5 over the same 24 positive queries.
3. **Paired MRR@10 difference.** For each positive query/arm, reciprocal rank is \(1/r\) for the first adjudicated 2_USEFUL_MATCH at rank \(r \le 10\), otherwise zero; average within query and contrast arms pairwise.
4. **Unique-useful yield@10.** For each query/arm, count distinct pooled review items adjudicated 2_USEFUL_MATCH among the first ten rank slots, divide by ten, then macro-average over queries before contrasting arms. This prevents candidate rows from becoming independent replicates.
5. **Duplicate occupancy@10.** Report rank-slot occupancy attributable to duplicate/overlapping review items separately so repeated manifestations of one useful event are not mistaken for breadth.
6. **Family diagnostics.** For each of the four primary families, report semantic and baseline Hit@10 raw counts / 6 and the paired difference. With only six queries per family these are descriptive strata, not four replacement primary tests.
7. **Coverage/failure diagnostics.** Report query-arm completion/no-result/runtime-failure counts on all 32 evaluation queries and separately on the 24 positive queries. Source coverage is reported over the full frozen source population.
8. **Absent/null diagnostics.** For the eight absent/null queries, report candidate-count, 1_RELATED_NOT_USEFUL, U_UNJUDGEABLE, duplicate-occupancy, and failure/no-result summaries descriptively. A newly adjudicated 2_USEFUL_MATCH that contradicts the frozen absent status invokes the Stage-02 label-version invalidation rule; it is not converted into an abstention metric.

No secondary estimand establishes editor productivity, calibrated rejection/abstention, frame accuracy, production-search superiority, or Gate promotion.

## 33. Missingness, failures, unavailable arms, and exclusions

### 33.1 Pre-freeze exclusions

An exclusion can change population membership only before the final scored population/query version is frozen and only when:

- the exclusion rule existed before arm outcomes were visible;
- the unit satisfies that rule without reference to comparative performance;
- the excluded unit, reason code, evidence, decision maker/process, and decision time are retained.

A replaced Stage-02 reserve query is not silently deleted: both the superseded query and replacement reason remain in provenance.

### 33.2 Valid no-result

A valid empty ranking, a metadata query with eligible metadata but no lexical signal, or another correctly executed arm that returns no candidate is an observed retrieval outcome, not missing data. It contributes zero to Hit@K/MRR and remains in the frozen denominator.

### 33.3 Arm-runtime failure

An arm-specific failure occurring after the frozen comparison has validly begun remains in the paired query denominator. For primary Hit@10 and the rank-based secondaries it contributes zero for that arm/query and is also counted in the failure diagnostics.

A failed attempt is never erased by a later retry. Any later common retry policy must preserve the original attempt, use the same frozen scientific inputs/configuration unless a new protocol version is declared, and may not select retries because an observed score is unfavorable.

### 33.4 Invalid input discovered after freeze

Post-freeze invalidity is classified by scientific effect rather than by convenience:

- if an otherwise valid frozen query/source cannot be consumed by one arm because of an arm-specific technical limitation, treat it as an arm-runtime failure; do not exclude the unit;
- if the discovery shows that the frozen query/source, identity, authorization, label truth, split integrity, or arm comparability itself was invalid, the affected protocol/run is INVALID_PROTOCOL for confirmatory interpretation; do not delete the unit and recompute on a smaller denominator.

A post-ranking discovery that a planned positive has no valid useful event, or that an absent query actually has one, follows the Stage-02 label-version invalidation rule rather than denominator repair.

### 33.5 Unavailable arm before scored comparison

If either required arm cannot be instantiated or made eligible **before** the scored paired comparison validly begins, the paired primary estimand is not defined for that run. Record INSUFFICIENT_EVIDENCE/not-run semantics rather than pretending that twenty-four zeros are an executed arm.

This differs from an arm-runtime failure after valid scored execution has begun, which is deliberately penalized as zero under §33.3.

### 33.6 Human-judgment missingness

Every candidate needed for a top-K metric must have one terminal allowed adjudicated state: 0_IRRELEVANT, 1_RELATED_NOT_USEFUL, 2_USEFUL_MATCH, or U_UNJUDGEABLE.

- U_UNJUDGEABLE is a real terminal judgment state with a preserved reason; it is primary-scored conservatively as non-hit and sensitivity-bounded under §35.4.
- A judgment that is simply absent, lost, or unfinished is not U_UNJUDGEABLE. If it prevents assignment of a required query-arm outcome, the primary analysis is insufficient until the missing record is restored under unchanged provenance or a new valid version is created.

There is no complete-case primary analysis that drops queries with difficult judgments.

## 34. Paired comparison logic

The two arms form a pair only when they refer to the same:

- frozen query ID/version;
- frozen evaluation source population/version;
- gold-label version;
- candidate-review/adjudication version;
- relevance rule and rank depth.

For every positive query the primary pair is one of exactly four observable hit states:

| Pair state | Semantic | Metadata |
| --- | ---: | ---: |
| both hit | 1 | 1 |
| semantic only | 1 | 0 |
| metadata only | 0 | 1 |
| neither hit | 0 | 0 |

The paired contrast is therefore driven by discordant query outcomes, while both-hit and neither-hit queries still remain in the denominator.

An arm-runtime failure is represented inside this table as that arm's zero outcome, with the failure state separately retained. An unavailable arm before valid scored execution creates no artificial pair and instead invokes INSUFFICIENT_EVIDENCE.

Candidates, rank slots, frames, source revisions, and repeated manifestations of one event are not promoted to independent primary observations. They are subordinate evidence used to construct one query-level outcome per arm.

## 35. Uncertainty, resampling, multiplicity, and sensitivity

### 35.1 Primary uncertainty interval

The primary uncertainty interval for \(\Delta_{10}\) is a **95% stratified paired nonparametric bootstrap over query IDs**:

1. preserve the four Stage-02 positive-query families;
2. within each family, sample six query IDs with replacement;
3. carry the semantic and metadata outcomes for each sampled query together as an inseparable pair;
4. reconstruct a 24-query resample and recompute \(\Delta_{10}\);
5. use 20,000 preregistered replicates and report the 2.5th and 97.5th percentile limits.

The bootstrap seed and exact analysis identity must be frozen before scored analysis in the Stage-04/common-method preregistration package. Changing the seed or interval method after seeing outcomes creates a new analysis version; it is not the preregistered primary analysis.

### 35.2 Dependence discipline

The query is the primary resampling unit. Candidate rows, rank slots, frames, windows, and multiple useful events inside one query are correlated subordinate observations and must never be bootstrapped as if they were independent primary samples.

If uncertainty is reported for a source-coverage statistic, known related source revisions are resampled/clustered by the frozen source-relation component rather than as independent files. Such source-coverage uncertainty remains secondary and does not replace the primary query-level interval.

### 35.3 Secondary uncertainty and multiplicity

Hit@1, Hit@5, MRR@10, and other query-macro secondary contrasts may use the same paired query bootstrap when an interval is useful, but they remain descriptive secondary analyses.

Gate 0 has exactly one primary estimand in this protocol version. Secondary or family results cannot be selected post hoc as an alternative positive result. Stage 03 defines no confirmatory p-value threshold and no multiplicity-based rescue rule. Any later cross-gate multiplicity/reporting default from Root T must be reconciled explicitly and cannot silently change the primary estimand, denominator, or resampling unit.

### 35.4 U_UNJUDGEABLE sensitivity bounds

The primary analysis conservatively treats a query-arm with no 2_USEFUL_MATCH and one or more top-K U_UNJUDGEABLE items as non-hit.

As a mandatory sensitivity analysis, each such unresolved query-arm outcome is allowed to vary over \(\{0,1\}\) while valid hits, valid no-results, and arm-runtime failures remain fixed. Report the minimum and maximum possible paired \(\Delta_{10}\) over those assignments.

This sensitivity range quantifies how much the conclusion could move under unresolved visual judgment without shrinking the denominator. It does not replace the conservative primary estimate.

## 36. Interpretation semantics

Stage 03 separates four analytic questions that must not be collapsed into one PASS/FAIL label.

### 36.1 Validity

- **VALID_PROTOCOL_FOR_ANALYSIS:** frozen identity, population, labels, pairing, leakage controls, and required provenance remain intact.
- **INVALID_PROTOCOL:** a load-bearing protocol defect, post-freeze scientific-input invalidity, leakage, identity failure, or other validity breach prevents arm-quality inference. Do not recompute on a convenient smaller subset.

### 36.2 Sufficiency / estimability

- **ESTIMABLE:** every primary positive query has a terminal arm outcome under the frozen rules and the paired estimand can be computed.
- **INSUFFICIENT_EVIDENCE:** the paired estimand cannot be validly constructed, for example because an arm was unavailable before scored comparison, a mandatory terminal judgment is missing, the frozen 24-query primary set cannot be established, or a required analysis artifact is absent.

INSUFFICIENT_EVIDENCE is neither a semantic-arm loss nor a baseline win.

### 36.3 Descriptive direction

For a valid, estimable run:

- \(\Delta_{10} > 0\): **descriptive improvement** of the semantic arm over the metadata floor;
- \(\Delta_{10} = 0\): **no descriptive paired difference**;
- \(\Delta_{10} < 0\): **descriptive worsening** relative to the metadata floor.

These are descriptions of the frozen evaluation set, not Gate promotion decisions.

### 36.4 Uncertainty direction

Interpret the preregistered 95% primary interval separately from the point estimate:

- interval entirely above zero: directionally positive under the preregistered interval;
- interval contains zero: comparative direction remains uncertain at that interval level;
- interval entirely below zero: directionally negative under the preregistered interval.

A positive point estimate whose interval contains zero must be reported as **descriptive improvement with uncertainty**, not as an inferentially settled win.

Stage 04 owns any final diagnostic decision threshold/status serialization. No state in this section by itself authorizes Gate promotion, broader Gate-1 execution, provider/model activity, or production use.

## 37. Stage-03 decision-state table

| Material decision | State | Stage-03 disposition |
| --- | --- | --- |
| Primary estimand is paired query-macro grade-2 Hit@10 difference over exactly 24 positive queries | FROZEN_SCIENTIFIC_CORE | One primary estimand; semantic minus metadata, one paired outcome per query. |
| Primary denominator remains exactly 24 after the scored query set is frozen | FROZEN_SCIENTIFIC_CORE | No successful-output or complete-case denominator. |
| Valid empty/no-signal results remain in denominator as zero | FROZEN_SCIENTIFIC_CORE | No-result is an observed retrieval outcome, not missingness. |
| Arm-runtime failures after valid scored start remain in denominator as zero and separately recorded | FROZEN_SCIENTIFIC_CORE | Prevents survivor-only quality claims. |
| Arm unavailable before scored comparison makes the paired estimand insufficient/not-run rather than twenty-four synthetic zeros | FROZEN_SCIENTIFIC_CORE | Distinguishes prerequisite availability from executed failure. |
| Post-freeze scientific-input invalidity cannot be repaired by dropping the affected unit | FROZEN_SCIENTIFIC_CORE | Invalidate/version the protocol as required; preserve provenance. |
| U_UNJUDGEABLE is conservative non-hit in primary with mandatory bounded sensitivity | FROZEN_SCIENTIFIC_CORE | Keeps denominator fixed while making judgment uncertainty visible. |
| Hit@1, Hit@5, MRR@10, unique-useful yield, duplicate occupancy, family, coverage/failure, and absent-query summaries are secondary | FROZEN_SCIENTIFIC_CORE | They cannot replace or rescue the primary estimand. |
| Primary uncertainty is a family-stratified paired query bootstrap; candidate/source rows are not primary independent replicates | FROZEN_SCIENTIFIC_CORE | 20,000 replicates, 95% percentile interval, arms carried jointly within query. |
| Exact executable metric implementation, RNG/library choice, API/CLI names, schema paths, and adapter wiring | DEFERRED_INTERFACE_BINDING | 2B binds implementation without changing scientific semantics. |
| Broader model/provider/capability study or stronger comparator motivated by Gate-0 evidence | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE | Requires valid prior evidence and separate later authority; Stage 03 does not authorize it. |

Every material Stage-03 decision is classified exactly once above.

## 38. Stage-03 adversarial self-check

- **Denominator shrinkage:** impossible in the primary analysis without a new protocol version. Valid no-results and post-start arm failures remain in the 24-query denominator as zero.
- **Pseudo-replication:** candidate rows, rank slots, windows, frames, and repeated useful events are subordinate; primary comparison and bootstrap operate on paired query IDs.
- **Null/negative/inconclusive representation:** zero/negative \(\Delta_{10}\), interval overlap with zero, INSUFFICIENT_EVIDENCE, and INVALID_PROTOCOL are all explicitly representable.
- **Unjudgeable evidence:** U_UNJUDGEABLE remains visible, primary-conservative, and sensitivity-bounded; it is not silently converted to a favorable label or dropped.
- **Absent-query integrity:** absent/null queries remain separate diagnostics; a discovered true useful event invalidates the label version rather than becoming a post-hoc abstention score.
- **Interface independence:** this Stage-03 scientific core names no required Chapter-1 Python symbol, import path, CLI command, schema path, runner name, or current I/J/K/L/M implementation detail.
- **Observation/activity discipline:** this stage performs no real retrieval, human visual observation, provider/model activity, model download, protected-media activity, or scored execution.

## 39. Open questions carried forward after Stage 03

Stage 03 closes the estimand/denominator/missingness/uncertainty slice. Remaining Root-P work is deliberately narrower:

- **Stage 04:** serialize the preregistration contract, freeze protocol/analysis version fields and bootstrap seed, and define final machine-readable diagnostic decision states/thresholds without changing the Stage-03 primary estimand;
- **Stage 05:** adversarial falsification and interface-independence review of the accumulated Root-P protocol;
- **Stage 06:** final Root-P reconciliation and terminal handoff;
- **Root T / 2A convergence:** reconcile common identity, analysis-versioning, multiplicity/reporting, and cross-gate statistical defaults through explicit conflict handling; no silent override of Gate-0's primary estimand, denominator, or query-level dependence unit;
- **2B:** bind the frozen scientific protocol to final Chapter-1/O software interfaces and executable schemas/adapters;
- **Future separately authorized execution:** actual evaluation source identities, protected-media access, model execution, and scored results remain unobserved and unauthorized by this stage.

No item above authorizes Stage 04 or any later stage now.



---

## 40. Stage-04 resolution and scope

Stage 04 converts the accumulated Gate-0 scientific protocol into a machine-readable preregistration contract without binding unstable Chapter-1 software interfaces.

The authoritative machine-readable companion for this stage is:

`docs/chapter2/2a/gate0/GATE0_PREREGISTRATION_CONTRACT.json`

This stage freezes:

- the Gate-0 scientific protocol-version identity and change semantics;
- the primary analysis-version identity;
- bootstrap seed `2026092504`;
- the ordered pre-score freeze chronology;
- the inherited provisional diagnostic thresholds from current Gate-0 authority;
- machine-readable terminal diagnostic states and precedence;
- explicit separation of validity, estimability, threshold attainment, descriptive direction, and uncertainty;
- explicit `DEFERRED_INTERFACE_BINDING` and `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` fields.

It does **not** instantiate a scored run, select actual source identities, execute human review, bind final Python/CLI/schema/runner names, call a provider/model, download a model/checkpoint, inspect protected media, or promote any Gate.

## 41. Protocol and analysis version semantics

### 41.1 Frozen scientific protocol version

The Stage-04 frozen scientific protocol version is:

`gate0-diagnostic-preregistration-v1.0.0`

It is a protocol identity, not a claim that an execution instance already exists.

A future execution instance must bind its actual authorized source identities/revisions, relation clusters, query/gold-label versions, arm configuration, frozen baseline field inventory, and other permitted run inputs before scored ranking. Those execution-instance values are not fabricated by Stage 04.

A material change to the scientific population envelope, query allocation, arm scientific definition, primary estimand, denominator, missingness/exclusion rule, bootstrap method/seed, or diagnostic thresholds requires a new protocol version frozen before scored execution. An outcome-visible change cannot be relabeled as part of this preregistered version.

### 41.2 Frozen primary analysis version

The Stage-04 primary analysis version is:

`gate0-primary-analysis-v1.0.0`

The primary bootstrap seed is:

`2026092504`

The scientific resampling method remains the Stage-03 family-stratified paired nonparametric bootstrap over query IDs with 20,000 replicates and a 95% percentile interval.

Exact RNG/library behavior, executable metric code, and repository/API bindings remain `DEFERRED_INTERFACE_BINDING` for 2B. Changing the seed or primary interval method after outcomes are visible creates a new analysis version; it is not the preregistered primary analysis.

### 41.3 Required freeze order before scored ranking

A future scored run must durably establish, in order:

1. eligible source identities/revisions, relation clusters, and development/evaluation allocation;
2. eligible metadata-field inventory and deterministic baseline scientific configuration;
3. development/evaluation query banks, reserve order, wording, families, tags, and versions;
4. semantic-arm selection/configuration using development-only evidence;
5. evaluation gold-label version after independent review and any rule-governed reserve substitutions;
6. final evaluation query-set version and digest;
7. this protocol version, analysis version, bootstrap seed, and all execution-instance scientific inputs;
8. only then, held-out scored ranking.

Root T / later 2A convergence may reconcile shared identity, versioning, multiplicity, and reporting conventions only through explicit conflict handling. It may not silently alter Gate-0's primary estimand, fixed denominator, paired query dependence unit, or diagnostic thresholds.

## 42. Frozen diagnostic thresholds

Current Gate-0 authority already defines reversible-across-protocol-version but frozen-within-run diagnostic criteria. Stage 04 carries them forward without converting them into production targets.

A valid, estimable run meets the **positive diagnostic threshold rule** only when **all** of the following hold:

1. semantic-arm grade-2 Hit@10 is at least **20/24** positive queries;
2. paired `Delta_10` is at least **+5/24** hit-count difference over the declared metadata floor (approximately +20.83 percentage points);
3. semantic-arm grade-2 Hit@10 is at least **3/6** in **each** of the four frozen positive-query families.

These thresholds are diagnostic experiment criteria only. They are not production SLAs, estimates of future population performance, editor-productivity measures, proof of superiority to a strong production search system, or Gate-promotion authority.

The 3/6 family rule always uses the frozen six positive query IDs in that family. No post-score denominator renormalization is allowed.

## 43. Machine-readable decision states and precedence

Stage 04 does not collapse Stage-03 validity, sufficiency, descriptive direction, and uncertainty into one overloaded PASS/FAIL label. The JSON contract serializes them as separate dimensions.

Terminal diagnostic-state precedence is:

1. **NOT_EXECUTED** — no scored paired comparison validly began; no arm-quality inference.
2. **INVALID_PROTOCOL** — a load-bearing protocol/identity/policy/leakage/label/split/comparability/provenance defect prevents confirmatory arm-quality inference.
3. **INSUFFICIENT_EVIDENCE** — validity is not the blocking issue, but the paired primary estimand cannot be validly constructed.
4. **POSITIVE_DIAGNOSTIC_EVIDENCE** — the run is valid and estimable and all three frozen diagnostic thresholds in §42 are met.
5. **VALID_IMPROVEMENT_BELOW_DIAGNOSTIC_THRESHOLD** — the run is valid and estimable, `Delta_10 > 0`, but at least one frozen diagnostic threshold is missed.
6. **VALID_NULL_DIAGNOSTIC_RESULT** — the run is valid and estimable and `Delta_10 = 0`.
7. **VALID_NEGATIVE_DIAGNOSTIC_RESULT** — the run is valid and estimable and `Delta_10 < 0`.

The primary 95% interval is reported as an independent uncertainty qualifier:

- **DIRECTIONALLY_POSITIVE** — interval entirely above zero;
- **UNCERTAIN_AT_95_PERCENT_INTERVAL** — interval contains zero;
- **DIRECTIONALLY_NEGATIVE** — interval entirely below zero.

Threshold attainment and uncertainty qualification are deliberately not substituted for one another. In particular, a positive point estimate or positive diagnostic-threshold state whose interval contains zero must still be described as uncertain at the preregistered 95% interval level and not as an inferentially settled win.

No Stage-04 state itself authorizes Gate promotion, broader Gate-1 execution, provider/model activity, protected-media work, or production use.

## 44. Markdown/JSON semantic-equivalence map

The Markdown protocol and `GATE0_PREREGISTRATION_CONTRACT.json` carry the same scientific semantics:

| Contract field | Markdown authority |
| --- | --- |
| `protocol_version`, `analysis_version`, `freeze_timing` | §§41.1–41.3, §§49.1–49.2, and §49.5 |
| `population_definition`, `evaluation_unit` | §§20, 30, 34, and §§49.1–49.2 |
| `arms` | §§21–22 and §§49.2–49.3 |
| `primary_estimand` | §31 |
| `secondary_estimands` | §32 |
| `denominator_rule` | §30 |
| `missingness_rule` | §33 |
| `exclusion_rule` | §33 |
| `uncertainty_rule` | §35 and §41.2 |
| `leakage_controls` | §§23–25 and §49.1 |
| `diagnostic_thresholds` | §42 |
| `decision_states` | §§36 and 43 |
| `final_software_bindings` | §15, §§49.2–49.3, and §50 |
| `conditional_on_prior_gate_evidence` | §§16, 27, 37, 45, and §51 |
| `evidence_provenance_rule` | §49.4 |
| `stage05_falsification`, `stage05_residuals` | §§48–52 and `GATE0_FALSIFICATION_MATRIX.md` |

Where the JSON uses `DEFERRED_INTERFACE_BINDING`, the Markdown likewise does not freeze a current Python symbol, CLI command, schema path, runner/adapter entry point, RNG library, or current I/J/K/L/M implementation detail.

Where the JSON uses `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`, it does not authorize later work; it records a dependency on future valid evidence and separate authority.

## 45. Stage-04 decision-state table

| Material decision | State | Stage-04 disposition |
| --- | --- | --- |
| Scientific protocol identity is `gate0-diagnostic-preregistration-v1.0.0` with outcome-visible changes requiring a new version | FROZEN_SCIENTIFIC_CORE | Preserves preregistration provenance without pretending a scored run is instantiated. |
| Primary analysis identity is `gate0-primary-analysis-v1.0.0` | FROZEN_SCIENTIFIC_CORE | Any post-outcome change to the primary method creates a new analysis version. |
| Primary bootstrap seed is `2026092504` | FROZEN_SCIENTIFIC_CORE | Fixed before scored analysis; exact RNG/library implementation remains deferred. |
| Pre-score freeze chronology in §41.3 | FROZEN_SCIENTIFIC_CORE | Later common-method work may strengthen shared identity mechanics but may not weaken the order. |
| Positive diagnostic criteria are semantic Hit@10 ≥20/24, paired lift ≥5/24, and semantic Hit@10 ≥3/6 in every positive family | FROZEN_SCIENTIFIC_CORE | Reversible only through a new protocol version; frozen inside a scored run. |
| Validity, estimability, threshold attainment, descriptive direction, and uncertainty remain separately represented | FROZEN_SCIENTIFIC_CORE | Prevents an ambiguous PASS/FAIL projection from erasing scientific state. |
| Exact Python/CLI/schema/runner/adapter/RNG-library bindings | DEFERRED_INTERFACE_BINDING | Bind in 2B against the immutable accepted Chapter-1/O candidate without changing the science. |
| Broader model/provider/capability study, stronger comparator/fusion study, or Gate promotion | CONDITIONAL_ON_PRIOR_GATE_EVIDENCE | Requires valid prior evidence plus separate later authority; never automatic from Stage 04. |

Every material decision introduced by Stage 04 is classified exactly once above.

## 46. Stage-04 adversarial self-check

- **Implementation leakage:** the scientific contract freezes no final Python function/class/module name, CLI command, schema path, runner/adapter entry point, or current I/J/K/L/M implementation detail.
- **Decision-state completeness:** invalid protocol, insufficient evidence, valid positive diagnostic evidence, valid positive-but-below-threshold evidence, valid null evidence, valid negative evidence, and non-execution are all separately representable.
- **Missingness completeness:** valid no-result, post-start arm failure, pre-start arm unavailability, U_UNJUDGEABLE, absent mandatory judgment, sparse metadata/no lexical signal, and post-freeze scientific invalidity each have explicit machine-readable treatment.
- **Exclusion integrity:** no post-freeze denominator repair or successful-output denominator is permitted.
- **Uncertainty integrity:** query is the primary dependence/resampling unit; the 20,000-replicate 95% paired bootstrap and seed are frozen; exact RNG/library realization is deferred rather than guessed.
- **Threshold provenance:** the Stage-04 thresholds carry forward current Gate-0 D28/experiment-contract criteria; they are not invented from observed outcomes.
- **Observation/activity discipline:** Stage 04 performs no real retrieval, human visual observation, provider/model activity, model download, protected-media activity, scored execution, production render/export, or Gate promotion.

## 47. Open questions carried forward after Stage 04

Stage 04 closes the Root-P preregistration-contract and diagnostic decision-state slice. Remaining work is deliberately bounded:

- **Stage 05:** adversarial falsification and interface-independence review of the accumulated Root-P protocol and JSON contract;
- **Stage 06:** final Root-P reconciliation and terminal handoff;
- **Root T / 2A convergence:** explicit reconciliation of common identity, analysis-versioning, multiplicity/reporting, and shared preregistration conventions without silently overriding Gate-0's frozen primary estimand, denominator, dependence unit, or thresholds;
- **2B:** bind the frozen scientific protocol to the immutable accepted Chapter-1/O software interfaces, exact metric/bootstrap implementation, serialization surfaces, and executable validators/harnesses;
- **Future separately authorized execution:** actual source identities, protected-media access, human observation, model execution, and scored results remain unobserved and unauthorized by this stage.

No item above authorizes Stage 05 or any later stage now.

---

## 48. Stage-05 resolution and falsification scope

Stage 05 adversarially tests the accumulated Root-P protocol and machine-readable contract before terminal reconciliation. It does not execute a retrieval experiment and does not bind Chapter-1 software interfaces.

The durable falsification matrix for this stage is:

`docs/chapter2/2a/gate0/GATE0_FALSIFICATION_MATRIX.md`

The audit attacks at minimum query leakage, label leakage, denominator shrinkage, no-result handling, baseline unfairness, outcome-selected metrics, post-outcome exclusions, duplicate/correlated evaluation units, semantic-timestamp overclaim, synthetic-to-real evidence upgrade, and premature software/provider binding.

The falsification pass found no need to change the primary estimand, its 24-query denominator, the family-stratified paired query bootstrap, bootstrap seed, or the Stage-04 diagnostic thresholds. It did identify four Root-P-owned specification defects that could otherwise permit a scientifically different implementation while appearing conformant:

1. near-duplicate query-intent clusters were barred from crossing development/evaluation, but multiple paraphrases from one intent cluster were not explicitly barred from occupying multiple scored evaluation slots;
2. the metadata floor's information boundary was clear, but the scientific contract for turning ranked arm output into comparable top-K review opportunities was underspecified;
3. the protocol did not state query-origin provenance strongly enough to block wording copied from held-out baseline metadata after source allocation;
4. the no-empirical-claim rule was present at project level but not explicit enough inside the Gate-0 machine-readable scientific contract to prevent synthetic evidence from being relabeled as real held-out evidence.

Those defects are repaired below without naming any final software symbol or provider/model.

## 49. Stage-05 Root-P repairs

### 49.1 Query-origin and query-intent independence

Every development and evaluation query must carry provenance for its authored intent and wording.

Evaluation query wording must be authored independently of held-out arm outcomes. After evaluation-source allocation, query wording must not be copied or optimized from:

- semantic-arm outputs, captions, descriptions, embeddings, scores, candidate identities, or returned timestamps;
- metadata-baseline ranked outputs or held-out catalog text used merely to manufacture lexical matches;
- human judgments created after held-out ranking.

Natural overlap with legitimate archive terminology is not itself leakage when the wording has independent editor-intent provenance established before the held-out evidence was consulted.

Gold review of evaluation media may determine whether a preregistered query is truly positive or absent and may invoke the frozen same-family reserve rule. It may not rewrite the query from observed media details to make retrieval easier.

The final scored evaluation set contains **at most one query from each query-intent cluster**. Near-duplicate, translation-equivalent, or paraphrase variants of one intent cannot occupy multiple scored denominator slots. Reserve variants from the same intent cluster cannot coexist in the final 32-query evaluation set.

This closes duplicate-intent pseudo-replication while preserving the query as the primary scientific unit.

### 49.2 Arm-fair candidate-opportunity contract

The primary Hit@K estimand assumes that a rank slot has a stable scientific meaning. Therefore, before held-out ranking begins, the execution instance must freeze a candidate-opportunity contract that defines, without outcome visibility:

- what constitutes one distinct ranked review opportunity;
- the top-K construction rule;
- within-arm duplicate/overlap collapse needed to prevent one underlying opportunity from occupying arbitrarily many rank slots;
- the common visual/context evidence budget presented for candidate judgment;
- deterministic tie handling where ties can change the top-K set;
- the treatment of a source-level lexical baseline hit that has no native semantic temporal localization.

The metadata baseline may still rank only with the eligible pre-existing metadata and unchanged query. If source-level metadata does not itself provide a temporal locus, conversion from the lexical source hit to a reviewable candidate must use a prospectively frozen deterministic **content-neutral** rule. That conversion may use source provenance and non-semantic technical coordinates, but it may not use gold labels, held-out visual inspection, semantic-arm outputs, model-generated descriptions, or post-outcome information to choose the presented region.

Both arms receive the same frozen rank-depth budget and the same arm-neutral review-presentation evidence budget. Arm-specific candidate-generation mechanics may differ where required by the arm definitions, but any such difference must be preregistered and cannot create an undisclosed review-budget advantage.

The scientific candidate-opportunity requirements are `FROZEN_SCIENTIFIC_CORE`. Exact code, API, schema, runner, adapter, or UI realization remains `DEFERRED_INTERFACE_BINDING`.

### 49.3 Semantic-arm treatment identity is not an interface binding

The earlier Stage-02 decision table combined scientific treatment identity with software realization. Stage 05 separates them.

The rule that Gate 0 evaluates exactly one bounded local semantic visual-retrieval configuration is `FROZEN_SCIENTIFIC_CORE`. The exact model/checkpoint/representation/windowing/pooling values are **not selected or observed by Stage 05**. A future authorized execution instance must select those values only from the protocol-permitted development/non-held-out evidence and freeze the resulting single treatment configuration before held-out ranking.

No provider, model family, checkpoint, representation, or runtime is precommitted by this protocol.

Only the exact software realization of that already-frozen treatment configuration—Python/module names, CLI surface, repository schema paths, runners/adapters, and equivalent implementation wiring—is `DEFERRED_INTERFACE_BINDING` for 2B.

### 49.4 Synthetic-to-real evidence upgrade is forbidden

Design artifacts, generated fixtures, synthetic labels, synthetic rehearsals, and non-scored technical validation may prove only what their own population and provenance support.

An evidence-class label never erases provenance. For example, a value that is `MEASURED` on a synthetic fixture is a measurement of synthetic-fixture behavior; it is not a measured Gate-0 held-out archive outcome. Synthetic labels are not `VISUALLY_OBSERVED` human evidence about real evaluation media.

No Stage-05 or later 2B synthetic/design artifact may be represented as:

- a real held-out retrieval result;
- a real human relevance observation;
- evidence that protected/archive media were inspected;
- a scored Gate-0 diagnostic outcome;
- a Gate-promotion result.

Real/scored claims require separately authorized future execution with exact source/run/label provenance. Until then they remain `NOT_OBSERVED` at the relevant real-population level.

This rule is `FROZEN_SCIENTIFIC_CORE`.

### 49.5 Protocol-version supersession

The Stage-04 protocol identity `gate0-diagnostic-preregistration-v1.0.0` remains historical provenance.

Because Stage 05 materially tightens query-unit eligibility, candidate-opportunity fairness, query-origin leakage control, and evidence-provenance semantics before any scored run exists, the current frozen protocol identity is:

`gate0-diagnostic-preregistration-v1.1.0`

It supersedes v1.0.0 for any future scored execution. No scored outcome was visible and no scored execution occurred between the two versions.

The primary analysis identity remains `gate0-primary-analysis-v1.0.0` because Stage 05 does not change the primary estimand, denominator, bootstrap method, bootstrap seed, confidence interval definition, or diagnostic thresholds.

## 50. Interface-independence and commitment scan

Stage 05 independently scanned the accumulated Markdown protocol and JSON contract for implementation leakage inside the frozen scientific core.

The scan targeted:

- `src/` paths;
- final Python function/class/module or import names;
- CLI command/flag names;
- repository schema/runner/adapter identifiers;
- active Chapter-1 branch or implementation SHAs used as scientific requirements;
- current I/J/K/L/M implementation details;
- named model/checkpoint/provider commitments.

Disposition:

- no `src/` path or final Python/import/CLI/runner/adapter symbol is frozen as a scientific requirement;
- the repository path of this Root-P contract itself is provenance, not a Chapter-1 interface;
- the frozen 2A anchor and binding design/plan blobs are authority/provenance references, not treatment or software-interface requirements;
- generic words such as “model”, “provider”, and “checkpoint” occur in prohibitions, neutrality rules, or deferred/future-selection descriptions; no concrete provider/model is selected;
- exact software binding remains `DEFERRED_INTERFACE_BINDING`;
- the exact future semantic treatment value remains unselected while its development-only prospective selection rule is frozen.

Therefore `CHAPTER1_INTERFACE_DEPENDENCY=NONE_FOR_FROZEN_CORE` remains valid.

## 51. Residual classification after falsification

### ROOT_P_CLOSED

Root P closes the following threats under the repaired v1.1.0 protocol:

- query-origin leakage and duplicate query-intent occupancy;
- label leakage into ranking/configuration;
- denominator shrinkage and survivor-only analysis;
- valid no-result disappearance;
- baseline information starvation and undisclosed candidate-review budget asymmetry;
- outcome-selected primary metrics or secondary-result rescue;
- post-outcome exclusion/denominator repair;
- candidate/frame/window pseudo-replication inside the primary estimator;
- semantic timestamp substitution for exact edit boundaries;
- synthetic/design evidence being upgraded into real held-out evidence;
- premature Chapter-1 API/provider/model commitment.

### CROSS_GATE_CONVERGENCE_REQUIRED

Distinct, non-paraphrase query intents may still be statistically dependent because different queries can target the same recording session, source, or underlying event. Root P keeps the **query** as the frozen primary dependence/resampling unit and does not invent a replacement bootstrap in Stage 05.

Root T / 2A convergence must explicitly decide whether common-method reporting should add a declared correlation sensitivity or dependence diagnostic for shared-event/session structure. It may not silently replace Gate-0's primary estimand, denominator, or query-level paired bootstrap. Any true conflict requires explicit convergence handling.

### DEFERRED_INTERFACE_BINDING

The following remain 2B work:

- exact Python/module/CLI/schema/runner/adapter bindings;
- exact metric/bootstrap code and RNG-library realization;
- exact software implementation of the frozen candidate-opportunity contract and blinded review presentation;
- final Chapter-1/O software candidate binding and executable artifact wiring.

A future software mismatch with a load-bearing frozen requirement is a `SOFTWARE_OBSERVABILITY_GAP`, not permission to weaken this protocol silently.

### CONDITIONAL_ON_PRIOR_GATE_EVIDENCE

Broader Gate-1 representation/provider/capability study, a stronger comparator/fusion study, Gate promotion, or production claims remain conditional on valid prior evidence plus separate later authority. None is authorized by Stage 05.

## 52. Stage-05 adversarial self-check

- **Bad-actor denominator test:** hiding empty/no-result queries or post-start arm failures cannot improve the primary denominator; they remain visible and score as frozen.
- **Query duplication test:** near-duplicate/paraphrase intents cannot occupy multiple scored slots.
- **Query-origin test:** held-out semantic outputs or baseline metadata cannot be mined to rewrite evaluation queries after source allocation.
- **Baseline fairness test:** the baseline cannot be starved of legitimate frozen metadata or given an undefined/handicapped review-opportunity construction; candidate opportunity and review exposure are prospectively frozen.
- **Metric-shopping test:** one primary estimand remains fixed; secondaries cannot rescue it.
- **Post-outcome exclusion test:** post-freeze invalidity triggers validity/version handling, not denominator repair.
- **Temporal test:** semantic/model coordinates remain candidate evidence only and never exact edit boundaries.
- **Evidence-upgrade test:** synthetic/design evidence retains its population/provenance and cannot become real held-out observation by relabeling.
- **Interface-replacement test:** the protocol can be implemented against a completely different final software API without scientific rewrite.
- **Observation/activity test:** Stage 05 performs no real retrieval, human visual observation, provider/model activity, model download, protected-media activity, scored execution, production render/export, or Gate promotion.

Stage 05 is durable only with its receipt. Stage 06 and every later stage remain unauthorized until separately launched by the owner.



---

## 53. Stage-06 terminal reconciliation

Stage 06 re-read the five durable prior-stage receipts and the cumulative Root-P artifacts as one scientific protocol. This terminal reconciliation introduces **no change** to the frozen primary estimand, 24-positive-query denominator, missingness/exclusion semantics, family-stratified paired query bootstrap, bootstrap seed, diagnostic thresholds, query/label leakage controls, candidate-opportunity fairness rules, evidence-provenance rules, or semantic-timestamp boundary.

The terminal scientific identities remain:

- protocol: `gate0-diagnostic-preregistration-v1.1.0`;
- primary analysis: `gate0-primary-analysis-v1.0.0`;
- primary estimand: paired query-macro grade-2 Hit@10 difference `Delta_10`;
- primary denominator: exactly 24 frozen positive query IDs;
- primary dependence/resampling unit: paired query ID, stratified by the four positive-query families;
- Chapter-1 interface dependency: `NONE_FOR_FROZEN_CORE`.

Earlier sections that explicitly describe a prior stage's then-open questions or then-current version are preserved as historical stage provenance. They do not override the later cumulative resolutions in §§40–53 or the current machine-readable contract.

### 53.1 Open 2A convergence conflicts

| ID | Classification | Root-P terminal statement | Convergence boundary |
| --- | --- | --- | --- |
| P-CONV-01 | `CROSS_GATE_CONVERGENCE_REQUIRED` | Distinct, non-paraphrase query intents may still share a source, recording session, or underlying event, so residual cross-query dependence is not fully characterized by the duplicate-intent prohibition alone. | Root T / 2A convergence must explicitly decide whether to add a common dependence diagnostic or sensitivity. It may not silently replace Gate-0's frozen query-level primary estimand, denominator, or family-stratified paired query bootstrap. |
| P-CONV-02 | `CROSS_GATE_CONVERGENCE_REQUIRED` | Root-P has frozen protocol/analysis identities and a pre-score freeze chronology, but the portfolio-wide common experiment/run identity and cross-root version-linking convention are not Root-P-owned. | Any common identity/versioning convention must preserve `gate0-diagnostic-preregistration-v1.1.0`, `gate0-primary-analysis-v1.0.0`, prior-version provenance, and the ordered freeze semantics rather than silently rewriting them. |
| P-CONV-03 | `CROSS_GATE_CONVERGENCE_REQUIRED` | Gate 0 has exactly one primary estimand; family/secondary analyses are descriptive and cannot rescue the primary diagnostic criterion. | Any Root-T/common multiplicity or reporting convention must preserve the one-primary/no-rescue rule and may not promote a secondary/family result into a replacement confirmatory result. |

No additional Root-P-owned scientific contradiction remains open after this reconciliation. Any true incompatibility exposed during 2A convergence must be recorded explicitly rather than resolved by silently weakening the Gate-0 frozen core.

### 53.2 Deferred interface bindings

The following remain `DEFERRED_INTERFACE_BINDING` for 2B and are not scientific requirements of 2A:

- exact Python/module/function/class names;
- CLI commands and flags;
- repository schema paths;
- runner/adapter entry points;
- exact metric/bootstrap code and RNG-library realization;
- exact software realization of candidate-opportunity construction and blinded review presentation;
- immutable Chapter-1/O software-candidate binding and executable artifact wiring.

A later inability of the software to expose a load-bearing frozen observation is a `SOFTWARE_OBSERVABILITY_GAP`; it is not permission to weaken this protocol silently.

### 53.3 Conditional items

Broader representation/model/provider/capability study, stronger comparator or metadata+semantic fusion study, Gate promotion, and production claims remain `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` and require valid prior evidence plus separate later authority.

### 53.4 Terminal activity statement

Root-P 2A stages 01–06 produced scientific design and provenance artifacts only. They performed no provider/model call, model/checkpoint download, protected/archive-media access, scored Gate-0 execution, real human relevance observation, production render/export, or Gate promotion. Real held-out outcomes remain `NOT_OBSERVED` at the relevant real-population level.

Stage 06 terminates Root-P's 2A slice. The next safe action is owner/coordinator review for 2A convergence; this document does not authorize convergence execution or any later stage.
