# VIP-07 WP-NT5-P6 — F81 Evaluation-Contract Closure Design

**Task:** `VIP07-WP-NT5-P6-DESIGN` (`RUN 102C-P6-DESIGN`)
**Authority:** Principal Architect Ruling 103 selected Alternative B, dependency-aware evaluation-contract closure; continuation authorized design publication only.
**Status:** Architecture design; no implementation plan or implementation is authorized by this document.
**Design base:** `793a4230200e22fb747782174044974b319f515c` (tree `ef0b706d6cf115f5519b31d1bfc469b645fac28a`)
**Exclusive design path:** `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p6-f81-contract-closure-design.md`

## 1. Decision and purpose

Retain the existing P6-T1/T2/T3 architecture and close its integration contracts in dependency order. Do not replace P6 with a second evaluator. Make each query metric input demonstrably derive from independently committed annotation, partition, judgment, and retrieval-result authorities. Keep the current final integration qualification **HELD** and P6-T4 **NOT ACTIVATED** until its contracts are reconciled and the route-dependent qualification conditions in §5 are met.

This design addresses the six integration reservations `F81-01..F81-06` and reconciles them to earlier `F76` and `F78` findings. It preserves the common source-native `MovementInstanceUnit` across `POINT` and `VIDEO_WINDOW`; a retrieval candidate is mapped to that unit and never becomes the unit itself. Original result ranks are retained through mapping and scoring. `UNKNOWN`, missing judgments, and `NOT_OBSERVED` remain distinct states.

The current `QueryMetricInput` is deliberately restricted to `EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION`. That is the implemented P6 metric domain and remains the only domain in this design. It establishes metric/control-flow contract behavior for synthetic inputs, not a real retrieval evaluation.

This is not an implementation plan, a dataset admission, a model or provider authorization, a production benchmark, a semantic-quality claim, or an activation of T4. Synthetic tests may establish that control-flow and validation contracts reject invalid inputs. They cannot establish retrieval quality, model usefulness, or human relevance.

## 2. Alternatives and trade-offs

| Alternative | Description | Trade-off | Disposition |
|---|---|---|---|
| **A — Replace P6 end-to-end** | Redesign annotation, partition, metric, and runner contracts together as one new subsystem. | Could remove some accumulated seams, but duplicates already implemented invariants, expands migration surface, and risks changing the frozen relevance and denominator semantics without evidence. | Rejected; unnecessary to close the named reservations. |
| **B — Dependency-aware contract closure** | Keep T1/T2/T3 ownership and contracts, close independent provenance/governance/metric seams first, then qualify the composed path when P2/P3 result contracts are available. | Requires explicit dependency edges and staged acceptance; preserves useful work and isolates the actual unresolved joins. | **Selected by Ruling 103.** |
| **C — Defer all closure until VIDEO_WINDOW results exist** | Wait for P3 route implementation/results before designing any F81 closure. | Avoids premature assumptions about route output, but unnecessarily blocks independent commitment, partition, challenge, and aggregate contracts. | Rejected; only route-dependent qualification is deferred. |

## 3. Existing contract baseline and reservation reconciliation

The existing P6 design and plan preserve five retrieval partitions, track-scoped judgments, strict/broad relevance, source-native interval mapping, and the baseline ordering in §7. The current code has substantial T1/T2/T3 controls. Their presence does not close the cross-contract gaps recorded by Ruling 081: the integration example still supplies its own expected commitments and manually constructs the metric gallery.

| Reservation | Earlier finding and current reconciliation | Required design closure |
|---|---|---|
| `F81-01` | Reopens the unresolved part of `F76-02`. Ruling 080 added `coordinate_origin` and checks equality during mapping, but the annotation-manifest digest omits origin from both binding and unit projections, and synthetic defaults do not prove a source's actual origin. `F76-01` is separately closed insofar as each unit's annotation payload digest is included without circular hashing. | Make origin explicit in the versioned source-coordinate contract; commit it for every binding and unit; bind it into movement identity; reject incompatible or missing origins. Do not reinterpret a legacy digest as origin-committed. |
| `F81-02` | The positive integration path uses `manifest.manifest_digest` and `inventory.input_commitment` from the same objects being validated. A recomputation catches mutation but does not establish who supplied the expected value. | Require separately held, immutable expected commitments at every trust boundary. Synthetic fixtures use literal/frozen expected values independent of the object under test; future data admission needs an independently authorized manifest root. |
| `F81-03` | The integration test creates `gallery = frozenset({mid})` independently of the partition output. Valid metric inputs already require mapped candidates to belong to their declared gallery, but do not establish that the gallery is the admitted partition's gallery. | Derive the primary metric gallery only by joining admitted `primary_gallery_ids` through verified asset/source bindings and the committed annotation manifest to movement IDs. Derive query population and connected-component IDs from the same verified partition result. |
| `F81-04` | Ranking inputs validate contiguous submitted ranks and record `declared_ranking_depth`, but the integration does not reconcile emitted count, declaration, completion status, or a route's exhaustion evidence. | Define the result-count and status invariants in §6. A status label alone must not prove exhaustion. Invalid count/status combinations fail closed before aggregation. |
| `F81-05` | `F78-02` closed a primary-role collision and projects challenge pair membership, but the manifest does not carry enough direct relation evidence to explain why each challenge exists. A pair's existence cannot stand in for evidence or relevance. | Project typed direct-relation evidence, diagnostic measurements and policy, verified-setting provenance, and exception/unavailability reason into the versioned partition manifest; keep it diagnostic and separate from primary membership and judgments. |
| `F81-06` | Existing metric and paired-comparison types cover core outputs and component resampling, but the accepted contract does not yet fully bind population/coverage/undefined states and interval provenance across aggregate and paired outputs. | Freeze the aggregate and paired uncertainty contract in §8, including connected-component resampling, eligible denominators, unobserved counts, and insufficient-independent-component behavior. |

### 3.1 F76 reconciliation

`F76-01` concerns provenance commitment, not movement identity: a unit's annotation payload digest belongs in the enclosing manifest commitment. The existing v2 digest includes it, so the new contract retains that property. The enclosing digest must avoid hashing itself: hash the immutable unit fields and the unit's payload digest; the payload digest must be calculated over annotation payload bytes excluding the enclosing manifest digest.

`F76-02` is only partially satisfied by matching `coordinate_origin` during candidate mapping. A default origin is not source evidence, domain-string equality is not authority, and matching uncommitted fields is not a verified binding. Treat its semantic compatibility check as implemented but its authoritative binding/commitment as still open under `F81-01`. Cross-timebase comparison is permitted only when the source, revision, occurrence, selected stream, timebase, coordinate domain, independently committed origin authority, and explicit origin agree; rational timebases are converted exactly with `Fraction`, never floating-point tolerance.

### 3.2 F78 reconciliation

`F78-01` is addressed by canonical recomputation over actual partition-manifest content and comparison with separately expected commitments. Preserve both steps; neither stored-digest equality nor recomputation from an untrusted object is sufficient alone.

`F78-02` is partial: challenge-only participants must remain excluded from primary query/gallery roles, while `PartitionManifest` must provide auditable challenge evidence. Projecting evidence does not produce relevance labels. `F78-03` strict ASCII hexadecimal validation remains mandatory for fingerprints and duplicate diagnostics. `F78-04` records historical evidence limitations and must remain disclosed; this design does not retroactively manufacture missing run evidence.

### 3.3 Ruling 107A / F107 clarification traceability

| Clarification | Contract disposition |
|---|---|
| `F107-01` — cutoff-prefix support | A cutoff K is supported only by a verified complete prefix containing at least K returned ranks, or by fewer than K returned ranks when trusted route evidence proves no additional eligible candidate could occupy the remaining positions. Declared depth K alone is insufficient. Candidate-record count and unique mapped movement-instance count are separate; mapping, duplicate credit, and unknown labels never compress original ranks. |
| `F107-02` — coordinate-origin authority | Coordinate-origin compatibility is backed by an independently committed authority that binds source/revision/occurrence/selected stream/timebase and coordinate domain to annotation-origin evidence. Matching domain strings and defaults do not establish authority. Legacy manifests acquire no origin provenance through defaults. |
| `F107-03` — paired uncertainty authority | The paired-bootstrap estimand remains the query-weighted mean delta with connected-component resampling. Population, eligible components, metric policy, confidence level, seed, resample count, and minimum independent-component threshold are bound from partition/evaluation authority; output reports missingness and exclusions. Synthetic intervals demonstrate implementation behavior only. |

## 4. Dependency-aware closure boundary

### 4.1 Independent contract design and synthetic control checks

These are designable without P3 route execution or `VIDEO_WINDOW` rankings:

1. Versioned coordinate-origin representation, annotation commitment coverage, and legacy-manifest compatibility policy.
2. Independent expected-commitment provenance and content-verification ordering.
3. Partition membership and challenge evidence projection, including direct relation typing and strict fingerprint syntax.
4. The rule that metric query/gallery scopes are derived from one validated partition manifest and one annotation crosswalk.
5. Metric status/depth invariants, strict/broad relevance, unknown-label coverage, pooled/exhaustive denominators, aggregate populations, paired scope compatibility, and component-bootstrap estimand.
6. Synthetic control-flow acceptance obligations showing that tampering, missing authority, and incompatible scopes fail closed.

These checks establish contract integrity only. They do not assert that any encoder or retriever returns useful candidates.

### 4.2 Hard dependency on P3 for route-dependent qualification

The accepted reference-retrieval design assigns P3 to video-reference retrieval into `VIDEO_WINDOW`; P1 prepares an identity-bound embedding, and P3 owns the target index attestation/ranking boundary. P6 design can state the consumer contract now, but final composed qualification that consumes P3 results is blocked until an accepted P3 result/provenance contract and route outcomes exist.

The P3 handoff must make available (or explicitly mark unavailable) enough immutable result provenance to validate: target representation and generation/revision identity; profile/semantic-space identity; stable candidate identity; original rank and declared depth; source digest, occurrence/stream attribution, source-native PTS bounds and rational timebase; processor receipt and ordered-window identity; and execution completion/exhaustion/truncation status. P6 must map eligible candidates against the committed annotation manifest, preserving unmapped and ambiguous states rather than dropping them or assigning relevance. P6 must reject identity, scope, or timing mismatches before metric calculation. The exact P3 field names and P3's own acceptance evidence remain subject to the accepted P3 design; this P6 design does not invent an API or claim P3 is implemented.

P2's accepted image-to-POINT interface already requires generation-attestation and metadata-snapshot commitments checked before exactly one accepted P1 consumption, with ranking and attribution under the verified snapshot/locks. P6 consumes its result provenance under the same source-native mapping and rank/status rules. P2 contract reading does not substitute for accepted P2 route results, and P3 is the hard dependency specifically for video-to-`VIDEO_WINDOW` qualification.

## 5. Versioned annotation identity, commitment, and migration

The source-coordinate identity is the tuple `(source_id, source_sha256, source_revision_id, occurrence_id, selected_stream_index, timebase, coordinate_domain, coordinate_origin)`. A coordinate origin describes the origin of the source-native coordinate system (for example, an explicitly evidenced source PTS origin); it is not the media start time and must not be inferred from zero-valued PTS, a decoder default, or a candidate's timebase. A versioned, independently committed origin-authority record binds source and revision, occurrence, selected stream, rational timebase, coordinate domain, and annotation-origin assertion/evidence reference. Its expected commitment is external to the object being verified, and its projection excludes its own digest to avoid circular hashing. Domain-string equality is a compatibility check only, never origin authority.

For the next annotation-contract version:

- Require a non-empty, explicitly supplied `coordinate_origin` and the independently committed origin-authority binding for every movement unit and source-occurrence binding. Synthetic fixtures may use an explicitly named synthetic assertion under a frozen synthetic authority; production ingestion cannot inherit it as an implicit default.
- Require equality of unit and binding origin before mapping or comparing timebases.
- Include the complete origin-authority binding and `coordinate_origin` in each binding and unit canonical commitment projection. Continue including every unit's annotation payload digest (`F76-01`). Include the origin in the movement-instance identity schema so two coordinate systems cannot alias to one `movement_instance_id`. Keep expected authority commitments external to the manifest, with canonical projections that never hash themselves.
- Increment the annotation-manifest schema and movement-instance identity schema versions. Do not silently reinterpret old manifest digests, assign an origin to legacy records, or migrate old IDs in place.
- Treat prior manifests as legacy/unqualified for cross-timebase matching until an independently authorized migration supplies origin evidence and emits a new immutable manifest. New IDs may require explicit judgment and partition crosswalks; retain old artifacts as provenance and never silently rewrite them.

This has material migration cost: including origin in the identity seed may change movement IDs, making existing judgments and derived metrics unusable without an explicit old-to-new crosswalk and re-adjudication policy. The design prefers that visible version boundary to silent identity collision. Whether an owner-approved, evidence-backed migration can retain a legacy ID is unresolved; it must not weaken the new schema's no-alias invariant.

## 6. Partition-derived query/gallery and ranking contracts

### 6.1 One committed partition basis

Construct the metric universe from one verified `PartitionManifest`, not from independently curated ID sets:

- Before any membership join, independently verify the expected inventory commitment, expected partition-manifest digest, recomputed partition content, expected annotation-manifest digest, and annotation payload commitments. Expected values must come from a separately held immutable authority; never derive expected commitments from the inventory/manifest objects being joined.
- Primary queries originate only from `primary_query_ids`; primary gallery candidates originate only from `primary_gallery_ids`.
- Resolve each asset through the same independently committed asset/source-occurrence binding and annotation manifest. Include only movement IDs that map uniquely and whose source identity, revision, occurrence, stream, timebase, coordinate domain, and origin are compatible.
- Preserve quarantined, missing, incompatible, unmapped, and ambiguous members as explicit counts/statuses. Never repair the universe by dropping them silently or labeling them irrelevant.
- `frozen_judgment_pool` is a versioned, committed subset of that gallery universe. Every judgment and mapped result must remain within its declared scope.
- Challenge pairs and challenge-only participants are excluded from primary generalization metrics. Challenge membership never fabricates a `STRICT`, `BROAD_ONLY`, or `IRRELEVANT` judgment.
- Bind `evaluation_case_id`, evaluation domain, track, annotation version, judgment manifest, partition class, gallery-universe digest, frozen-pool digest, case-relevance digest, and metric-policy digest into the comparison scope. Paired arms must match every scope field that defines the same question and population.

If a primary asset maps to multiple movement instances, the annotation protocol must explicitly establish the intended evaluation unit; P6 does not choose one. Such cases are ambiguous and do not enter a positive metric denominator until resolved by an authorized annotation decision.

### 6.2 Rank count and completion status (`F81-04`)

The result contract separates **emitted candidate-record count**, **unique mapped movement-instance count**, and **search completeness**. Ranks are contiguous, one-based, and preserved from the route result. Mapping failures keep their original rank. Never compress ranks after excluding unmapped, ambiguous, duplicate, or unknown-label candidates; multiple candidate records may map to one movement instance, and candidate count must not be reported as unique movement count.

Keep four quantities distinct in the future route/result contract:

- `emitted_rank_count` is exactly the number of submitted ranked records (and may be computed from their tuple). The submitted ranks must be contiguous and exactly `1..emitted_rank_count`; preserve all returned candidates and their original rank positions, including unmapped/ambiguous records.
- `requested_search_depth` is the caller's requested top-K/cutoff, validated against one route-wide bound before media reads or encoding.
- `declared_ranking_depth` is the route's declared/evidenced complete rank-prefix depth available to the metric contract. It is not the emitted count and must not be inferred from it. Its relation to requested depth and emitted count is defined by the exact route contract and any ranking receipt.
- `exhaustion_evidence` (or an equivalent typed receipt) binds a full eligible target-universe digest and the search outcome. An enum value alone cannot prove completeness.

Do not impose `emitted_rank_count == declared_ranking_depth` or equality with `requested_search_depth` unless the exact route contract establishes that relation. Validate the emitted count mechanically against the returned rank list, then validate declared/requested depth and any completion evidence under the route-specific contract. A mismatch with that contract is invalid; it is not repaired by changing or compressing ranks.

Status adds the completeness meaning:

- `SUCCESS`: the query completed, but no full-universe exhaustion claim is available. Current P6 scoring applies `MetricPolicy.max_evaluated_depth` for cutoff availability on this status; the result list can be shorter than `declared_ranking_depth` (the existing contract accepts one emitted rank with declared depth 10). Compute over actual returned ranks and the frozen judged population; do not infer that the route exhausted the gallery.
- `SUCCESS_EXHAUSTED`: the proposed route contract requires verified evidence that the full eligible target universe for the exact committed generation/scope was searched. The current metric engine treats this status like other non-truncated successes for cutoff availability and does not itself validate an exhaustion receipt. An empty ranking is valid only when the route contract proves the eligible universe was empty. Do not infer count/depth equality; define it only if the exact route contract requires it.
- `SUCCESS_TRUNCATED`: the current metric engine uses `declared_ranking_depth` as the available cutoff depth and returns `NOT_OBSERVED` for policy cutoffs beyond it. The future route contract must explain what that depth represents and bind it to the actual cutoff/result; emitted rank count remains separate. Truncation cannot support an exhausted-universe claim.
- `FAILED` and `UNEXECUTED`: all retrieval-derived metric values are `NOT_OBSERVED`; they cannot be converted to a successful empty ranking.

At cutoff K, a supported prefix requires either at least K returned ranks with trusted route evidence that the prefix is complete through K, or fewer than K returned ranks only when trusted route evidence establishes that no further eligible candidate could occupy any remaining rank. Declared depth K alone does not establish either condition. This is a proposed requirement for future route-backed qualification, not a change to current synthetic metric-engine behavior. Apply the support and denominator test separately to every metric before emitting a route-backed numeric observation; absent adequate evidence, that metric is `NOT_OBSERVED`. Precision@K and RR/nDCG require a supported prefix for their cutoffs; pooled recall requires its frozen positive-pool denominator and a supported prefix; exhaustive Recall@K additionally requires complete eligible-gallery judgments and a known positive denominator. Unknown-label and missing-label coverage are reported as coverage counts with their own committed scope, not inferred from a supported rank prefix. Preserve the current `SUCCESS` empty-list scoring policy in the synthetic metric domain: an observed successful empty retrieval can score zero when the metric's positive denominator is known. Do not generalize that policy to an unsupported route result. Full retrieval-universe exhaustion is not required by default for Exhaustive Recall@K. The exact support receipt, requested-depth field, declared-depth semantics, and truncation-limit fields are proposed result-contract additions; freeze them jointly with each route before implementation. The current P6 input commitment includes `declared_ranking_depth`, but not a separate requested depth, emitted-count field, or route support receipt.

## 7. Challenge-evidence projection (`F81-05`)

Partition evidence must distinguish direct observed/verified relation from transitive connected-component membership. Each challenge record should be immutable and versioned, identifying query and gallery asset IDs, challenge partition, direct relation type(s), direct pair status, any diagnostic distance and units, the fingerprint algorithm/version/bit length/threshold/policy commitment where applicable, setting-label provenance where applicable, and a typed exception or unavailability reason. The partition-manifest digest commits the complete canonical records.

For duplicate sanity checks, report exact digest equality, duplicate-cluster equality, and near-duplicate fingerprint relation distinctly. A near-duplicate distance is diagnostic evidence under a frozen policy, not a relevance label or semantic-quality measure. For background confounds, require verified setting identity and its provenance; session/group overlap alone is insufficient. For temporal challenges, retain `NOT_AVAILABLE`/reason until source-native timebase and coordinate-origin compatibility are established; `source_id` equality alone cannot establish temporal correspondence.

Challenge records are available for stratified diagnostic reporting only. They never create judgments and never join primary generalization denominators. Challenge evidence missing, contradictory, or outside the committed input causes validation failure or an explicit unavailable state, not guessed relation.

Adding typed records changes the partition-manifest schema and digest. Consumers must reject old manifests where a new schema is required; old v3 records remain readable only under their historical, narrower contract and cannot be treated as evidence-complete under the new schema.

## 8. Relevance, denominators, aggregate, and paired uncertainty (`F81-06`)

### 8.1 Per-query metric semantics retained

Keep relevance labels distinct: `STRICT` is positive for strict and broad metrics; `BROAD_ONLY` is positive only for broad metrics; `IRRELEVANT` is judged negative; `UNKNOWN` is explicitly unjudged; missing judgment is a distinct coverage condition. `NOT_OBSERVED` is an output observation status, never a label. Each movement instance earns positive credit only at its first eligible rank; later duplicates receive no additional credit, and rank positions do not shift.

- **Precision@K:** fixed K denominator under the frozen policy. A short or exhausted list does not shrink K; an unobserved/failed result follows the explicit status policy.
- **Pooled recall:** relevant hits divided by the relevant items in the frozen judgment pool for the applicable strict or broad definition. Report the pool and pool-coverage counts/digest. This is not exhaustive recall.
- **Exhaustive recall:** report only when the eligible gallery is established and every member has an actual `STRICT`, `BROAD_ONLY`, or `IRRELEVANT` judgment. Any `UNKNOWN` or missing judgment makes it `NOT_OBSERVED`.
- **Unknown-label coverage:** report explicit unknown and missing counts separately, at the original retrieved ranks and across the frozen pool/gallery. A fully judged top-K does not imply a fully judged gallery.
- **Population classes:** retain known-positive, confirmed-no-positive (only after complete gallery judgments), and insufficient-judgment query counts. Do not combine confirmed negatives with insufficient cases.
- **MRR and nDCG:** retain the frozen strict/broad relevance policy, rank cutoff, duplicate-credit rule, and `NOT_OBSERVED` behavior. Aggregate RR to MRR only over its declared eligible query population and expose the denominator.

### 8.2 Aggregate report — proposed `F81-06` additions

The current `AggregateMetricsReport` contains a limited query total, observed/unobserved RR counts, strict population counts, and strict/broad MRR values. The broader scope binding, per-metric population/denominator counts, status-specific exclusions, and report commitment below are proposed `F81-06` contract additions; they are not all present in the current report type. The aggregate report is a deterministic summary of committed per-query results and their scopes, not a second scoring path. It should record evaluation/track/partition scope, metric-policy digest, query population totals by class, observed and unobserved counts per metric, strict and broad means (including broad MRR), and each metric's explicit denominator. `NOT_OBSERVED` results are counted and explained, not imputed as zero. A report commitment should cover the ordered input result commitments, aggregation policy, counts, values, and uncertainty references.

If there are no eligible observed queries for a metric, its estimate and interval are `NOT_OBSERVED`. Report an empty or insufficient population explicitly rather than returning a numeric zero.

### 8.3 Paired comparison and connected-component uncertainty — proposed `F81-06` additions

The current paired contract already checks compatible comparison-scope fields, unique cases, and component IDs, and reports observed/excluded case counts plus mean strict RR delta. The broader per-metric denominators, typed exclusion reasons, aggregate input commitments, and uncertainty provenance below are proposed `F81-06` additions. Pair only the same evaluation case/query under compatible annotation, track, judgment, partition, gallery, frozen-pool, relevance, and metric-policy scopes. The case key must be unique and map to one committed leakage connected component. Per-query delta direction and metric are explicit; unmatched, failed, truncated-beyond-cutoff, or unobserved cases remain counted and are not imputed as zero.

Bootstrap samples connected components, not clips or queries independently. Draw the same component sample for all compared arms, preserve all eligible cases within each sampled component, and retain the declared query-weighted paired mean-delta estimand (each eligible query case contributes once to the mean; components are the resampling clusters). Partition/evaluation authority binds the population, eligible component set, metric policy, confidence level, seed, resample count, and minimum independent-component threshold; these are not caller-selected after seeing results. The immutable uncertainty report records those bindings, interval method, component/query counts, observed cases, missingness, and typed exclusions. If independent components are below the bound minimum or resamples do not yield an estimable distribution, report `NOT_OBSERVED` with an explicit reason such as `INSUFFICIENT_INDEPENDENT_COMPONENTS`; do not manufacture an interval. A synthetic confidence interval can establish deterministic implementation behavior only, never model quality, retrieval quality, human relevance, or production uncertainty.

## 9. Four representation-matched pure-dense arms

Preserve the existing fixed baseline order and exact same authorized evaluation population, relevant source-native movement unit, frozen judgment pool, partition, policy, and comparison scope:

1. `Text -> POINT`
2. `Text -> VIDEO_WINDOW`
3. `Image -> POINT` (P2)
4. `Video -> VIDEO_WINDOW` (P3)

The first two are text baselines over the two candidate representations; the latter two are representation-matched visual-reference arms. Keep each arm's query modality, target representation, generation/revision, semantic-space/profile identity, and result commitment explicit. Do not merge ranks, compare raw scores across arms as calibrated probabilities, or substitute the cross-representation exploratory arms `Image -> VIDEO_WINDOW` and `Video -> POINT` for these four. Any later fusion/reranking is evaluated only after each pure-dense arm has independently completed and is outside this closure design.

For `POINT`, map its source sample PTS to the common movement interval without fabricating candidate duration. For `VIDEO_WINDOW`, use the canonical window's source-native half-open PTS bounds and exact rational timebase for overlap/IoU mapping. Both routes yield `movement_instance_id` values or explicit mapping states; their raw candidate identifiers remain representation-specific. Retain original route ranks for all subsequent comparisons.

## 10. Failure modes and fail-closed behavior

| Condition | Required disposition |
|---|---|
| Missing or caller-derived expected commitment; mutated content; wrong schema | Refuse validation; do not score or emit a successful empty result. |
| Missing/default-only origin authority; source/revision/occurrence/stream/timebase/domain/origin mismatch | Mark mapping incompatible/unavailable; do not compare timebases or synthesize a movement match. Legacy defaults cannot establish origin provenance. |
| Partition/gallery or judgment membership mismatch | Refuse the metric input; do not drop the offending member silently. |
| Duplicate/cross-role component leakage or challenge-only participant in primary metrics | Refuse primary partition construction/validation. |
| Rank gap, duplicate rank position, or route evidence that cannot support the declared cutoff/completeness claim | Refuse the affected route result or mark its cutoff metrics `NOT_OBSERVED`; do not infer support from declared depth alone. |
| Unmapped/ambiguous candidate | Preserve rank and mapping state; award no positive credit and count its disposition. |
| `UNKNOWN` or missing judgment | Preserve rank; report coverage; never coerce to `IRRELEVANT`. |
| Exhaustion claim without verified complete eligible universe | Downgrade to unavailable/invalid completeness; exhaustive metrics remain `NOT_OBSERVED`. |
| Incompatible paired scopes/component assignments | Reject the pair; do not compute a delta. |
| Too few independent components or unestimable bootstrap | Return an explicit unobserved interval and reason. |
| Synthetic control-flow result interpreted as quality evidence | Prohibited; label it synthetic contract/control-flow evidence only. |

## 11. Acceptance obligations for a later authorized implementation

The following are architecture obligations, not test instructions or an implementation plan:

1. A manifest digest changes when any unit payload digest, binding origin, or unit origin changes; an origin-authority commitment independently binds source/revision/occurrence/stream/timebase/domain and annotation-origin evidence without circular hashing. A legacy/default-only origin or matching domain string cannot satisfy the new verified contract.
2. The same source coordinates with different origins produce distinct versioned movement identity or are rejected as incompatible; no silent migration preserves an ambiguous identity.
3. The verifier recomputes canonical manifest/partition/report commitments and compares them with independently sourced expectations; positive fixtures do not derive both expected and actual values from the same tested object.
4. Metric query and gallery universes are mechanically derived from one committed partition and annotation crosswalk; tampering membership or judgments fails closed.
5. Challenge projection is canonically committed, distinguishes direct from transitive relations, and cannot create relevance or leak challenge-only cases into primary metrics.
6. Each route result preserves contiguous original ranks and reports emitted count separately from requested depth, declared depth, and exhaustion evidence. Validate relationships only where the exact route result contract defines them; `QueryMetricInput` alone currently permits a shorter ranking tuple than `declared_ranking_depth`. Preserve current cutoff semantics for `SUCCESS`/`SUCCESS_EXHAUSTED` versus `SUCCESS_TRUNCATED`, and add any new receipt/fields as proposed schema changes. `SUCCESS_EXHAUSTED` requires verified search exhaustion; Exhaustive Recall@K requires complete judgments over the eligible gallery and a supported rank prefix through K, not full-universe search exhaustion by default.
7. Strict/broad results preserve unknown and missing coverage, pooled/exhaustive denominators, query-population counts, duplicate-credit policy, and explicit unobserved outcomes.
8. Aggregate and paired reports bind their input result commitments and comparison scopes; paired bootstrap samples shared connected components under the query-weighted mean-delta estimand with partition-bound population, eligible components, metric policy, confidence, seed, resample count, and minimum-component threshold. Missingness/exclusions are reported; synthetic intervals prove implementation behavior only.
9. The four arms in §9 remain separate in provenance and are compared only over compatible source-native movement units and evaluation scopes.
10. Synthetic-only contract tests are described as control-flow/contract evidence. No semantic quality, human relevance, production readiness, or model superiority may be inferred from them.
11. P3-dependent qualification remains blocked until accepted VIDEO_WINDOW result/provenance and route-completion contracts are independently available and the composed results are reconciled to P6.
12. T4 remains `NOT ACTIVATED` unless and until a separate Architect ruling changes that state.

## 12. Dependencies, risks, and open decisions

**Dependencies:** accepted P2 image-to-POINT result/provenance contract; an accepted P3 video-to-VIDEO_WINDOW result/provenance contract and route qualification; versioned annotation, partition, judgment, retrieval-result, aggregate, and uncertainty schemas; independent commitment authority; a fixed policy for the eligible query population and independent-group interval minimum.

**Migration risks:** annotation and partition schema/digest changes invalidate prior commitments; identity versioning may change movement IDs and require judgment crosswalk/re-adjudication; old artifacts must be explicitly legacy rather than silently upgraded. Challenge evidence additions also change partition digests. No persisted real dataset migration is authorized here.

**Open decisions for later adjudication:** (1) source-native definition and admissible evidence for `coordinate_origin`; (2) whether legacy movement IDs can be retained through an independently reviewed collision-free crosswalk; (3) the authoritative owner of external expected commitments when a real dataset is separately admitted; (4) P3's exact exhaustion receipt, candidate provenance fields, and unsupported/ambiguous mapping dispositions; (5) minimum independent connected-component count and bootstrap interval method; (6) the policy for queries with ambiguous multi-unit annotations. Until decided, use explicit unobserved/refusal states.

**Cross-lane review record and limits:** Independent P3 design review identified that a declared ranking depth could not be equated with emitted rank count; the P3 author’s subsequent revision closed that review point, and this P6 design now separately binds candidate count, mapped movement count, requested cutoff, declared depth, and route prefix evidence (§6.2, obligation 6). The P3 review was a documentation review only. It did not run tests, inspect route execution, or establish P3 VIDEO_WINDOW outcome/provenance; those remain hard qualification dependencies under §4.2.

**Reconsideration triggers:** Return to architecture adjudication if a P2/P3 route cannot provide independently bound result identity and prefix-completeness evidence; if a supported cutoff cannot be distinguished from a depth declaration; if the origin authority cannot bind the full source-coordinate identity without self-reference; if partition authority cannot freeze the paired population and bootstrap policy before results; or if migration would silently preserve ambiguous movement identities. Such a trigger holds only dependent qualification; independently designable contracts remain reviewable.

## 13. Six-Cycle Iterative Refinement record

1. **Evidence inventory:** Reconciled the P6 spec/plan, T1/T2/T3 interfaces and integration test. Confirmed the six F81 reservations; observed that the integration positive path self-supplies expected digests and a manual gallery. Read the accepted P2 plan and the existing WP-NT5/P6 representation baseline.
2. **Alternative analysis:** Compared full replacement, dependency-aware closure, and waiting for all P3 results. Chose dependency-aware closure because commitments, coordinate provenance, partition projection, and metric/uncertainty semantics can be designed independently while preserving the existing subsystem.
3. **Contract reconciliation:** Retained the F76-01 non-circular annotation-payload commitment; left F76-02 authoritative origin binding open under F81-01 while specifying a separately committed source/revision/occurrence/stream/timebase/domain/origin authority; preserved F78-01 recomputation, F78-02 partial role isolation plus missing evidence projection, F78-03 strict ASCII hex, and F78-04 historical evidence limitations. Mapped F81-01..06 to their predecessor facts and required closures.
4. **Dependency partition:** Separated emitted candidate-record count, unique mapped movement-instance count, requested cutoff, declared depth, and trusted cutoff-prefix evidence. Required a supported prefix at or beyond K, or trusted evidence that fewer than K returned candidates exhaust all eligible positions; declared depth alone is insufficient. Kept P3 VIDEO_WINDOW route results/provenance as a hard qualification dependency and preserved all four representation-matched arms and original ranks.
5. **Adversarial design:** Added F107-01..03 traceability; tested the design against commitment substitution, origin-authority self-reference/defaults, partition leakage, challenge evidence/relevance conflation, unsupported cutoffs, empty successful results, missing/unknown judgments, false exhaustion, incompatible paired scopes, and insufficient components. Required per-metric `NOT_OBSERVED` where route evidence/denominators are inadequate.
6. **Acceptance, uncertainty, and review limits:** Bound paired-bootstrap population, eligible components, metric policy, confidence, seed, resample count, and minimum-component threshold to partition/evaluation authority; made missingness/exclusions reportable and synthetic interval claims implementation-only. Added explicit reconsideration triggers and recorded the independent P3 document-review result and its no-tests/no-route-evidence limits. Kept T4 `NOT ACTIVATED`.

## 14. Scope record

This document is the only authorized design write for this lane. The present continuation separately authorizes publication of this design-only document after verification. No implementation plan, source, tests, fixture, configuration, runner, dataset, model, provider, archive, T4 activation, or production evaluation is authorized.
