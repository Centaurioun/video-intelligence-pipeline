# Cycle 4 validity review — Gate-0 implementation specification v1.1

**Review scope:** experimental validity and falsifiability only: development/evaluation splits, leakage, query/gold construction and blinding, metrics, provisional thresholds, repeatability, and invalid-protocol semantics.

**Reviewed artifact:** `docs/implementation-spec-v1.1.md`, read against `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` and the approved decision register.

**Verdict:** **CONDITIONALLY READY — validity design is substantially sound, but implementation approval should wait for the clarifications below.** The specification has the right primary question, a held-out source-disjoint evaluation, frozen inputs, independent reviewers, a query-macro primary metric, reversible pre-run thresholds, and an explicit invalid-protocol state. The remaining issues do not require a new architecture; they are contract details that otherwise leave room for materially different implementations and optimistic scoring.

## What is already valid

- The development subset is source-disjoint and excluded from the evaluation denominator. Model/configuration selection is limited to development feasibility rather than held-out quality tuning.
- The evaluation query count and family structure are explicit: 24 positive queries (six per family) and eight plausible-absent queries, with a separate development query set.
- The semantic arm and metadata floor are compared on the same frozen evaluation workload. The metadata floor is correctly described as a weak diagnostic floor, not as a human-search or productivity counterfactual.
- The primary estimand is stated as query-macro grade-2 `Hit@10`, with numerator/denominator, family results, paired baseline difference, and failures reported. This avoids converting a window-level count into an apparently larger sample size.
- Gold labels are not ranker input; two independent reviewers and post-ranking blinded inspection are required for a pass claim. A one-reviewer run is explicitly exploratory.
- Thresholds are copied into the versioned run manifest and cannot change within a run. The threshold values are appropriately called provisional diagnostics, not SLAs or population-performance claims.
- The specification separates quality/resource failure (valid negative evidence) from identity, policy, provenance, leakage, label, and coverage failures (`INVALID_PROTOCOL`). It also records retries and preserves failed/empty rankings rather than silently dropping them.
- Repeatability checks candidate identity, coverage, primary hit count, and total-order top-ten results under a declared tie rule. This is materially stronger than checking only aggregate scores.

## Findings requiring clarification before implementation approval

### C4-V1 — Split leakage rule is stated but not operationalized

`split_manifest.json` requires relation groups not to cross splits, but the spec does not define the allocation unit, how relation groups are closed transitively, or what happens when a relation is discovered after allocation. “Known group” is not enough for a reproducible leakage test: exact-byte, transformed, partial-copy, and same-session relations can form a connected component through multiple records.

The implementation contract should require a deterministic, group-level allocation over the transitive closure of all recorded relation edges, with the complete relation inventory frozen before split assignment. A later-discovered cross-split relation must invalidate the split/run (or create a new versioned split), never be repaired by silently moving one file after ranking. The manifest should record group IDs, allocation decisions, relation evidence, and the zero-crossing assertion.

Also make explicit that query text, query family, and any model/configuration choice used for held-out scoring cannot be tuned from evaluation results. Development queries may select feasibility/configuration only; they must not be used to set the provisional thresholds or choose among models by evaluation performance.

**Risk if unresolved:** near-duplicate or same-session leakage can inflate semantic Hit@10 while all nominal split checks pass.

### C4-V2 — Query/gold construction needs a precise freeze boundary and access control

The spec says the full evaluation corpus is cataloged before ranking and that ranking cannot read `gold_events.jsonl`, but it does not specify the enforceable boundary between gold authoring, ranker execution, and post-ranking audit. “Cannot read” should be a process/artifact permission rule, not merely an implementation intention. The run should prove that the ranking stage receives only the frozen query, source/window, arm/configuration, and policy inputs; gold and judgment paths are excluded and the exclusion is recorded.

The freeze event should be explicit: query text/version, split manifest, source manifest, rubric, reviewer assignments, gold version, and threshold/configuration digests are committed before any held-out rank is produced. A post-freeze change, including a corrected interval, changed presence label, or changed family assignment, must produce a new gold/query version and make the affected result exploratory. The spec should also state whether reviewers may inspect filenames/paths, since metadata is itself the baseline input and can reveal arm or query provenance.

**Risk if unresolved:** iterative label or query edits can act as hidden test-set tuning even though the final files appear frozen.

### C4-V3 — Candidate-to-gold matching and query-level hit computation are underspecified

The primary metric is named, but the rule that maps a ranked window to a grade-2 gold event is not. The spec contains semantic intervals, technical windows, and interval uncertainty, yet does not define whether a hit means any overlap, containment, a minimum overlap fraction, a candidate whose sampled frame visibly establishes the event, or an adjudicated window judgment. It also does not define the treatment of multiple gold events, uncertain boundaries, duplicate/relation-group candidates, or a query with no grade-2 event.

Before scoring, freeze a deterministic matching/aggregation rule. At minimum it should specify:

- the time-domain mapping used for comparison;
- whether interval boundaries are half-open and how uncertainty is handled;
- the grade required (grade 2 only for the primary metric);
- how candidate-level grades become one query-level `Hit@10` indicator;
- how multiple qualifying events are handled; and
- whether source/relation duplicates may satisfy the same query more than once.

The `window_judgments.jsonl` artifact should either be the authoritative candidate-grade input or be clearly limited to audit/adjudication, with the gold-event-to-candidate projection defined once. Without this, two conforming implementations can report different 20/24 results from the same rankings and labels.

**Risk if unresolved:** the headline metric is not a reproducible estimand; it can be improved by choosing a favorable overlap interpretation after seeing rankings.

### C4-V4 — Paired lift and denominators need an exact estimand

“Paired baseline difference” and “paired lift ≥5/24” are directionally clear but not mathematically complete. State that each of the 24 positive queries is paired by identical query ID and frozen evaluation corpus, that the difference is semantic grade-2 Hit@10 count minus metadata-floor grade-2 Hit@10 count, and that the denominator remains 24 even when a ranking is empty or failed (as the spec says failed/empty rankings count zero). Report the per-query paired indicators and their sum, not only the aggregate difference.

The report should also state that the metric is descriptive for this fixed query set. With 24 queries and provisional thresholds, no unqualified population confidence claim follows. A confidence interval or exact/binomial uncertainty summary may be a secondary descriptive aid, but it must not be substituted for the frozen diagnostic criterion or presented as a calibrated production estimate.

**Risk if unresolved:** a failed baseline, excluded query, or per-window denominator could make the same “+5/24” label mean different things.

### C4-V5 — Provisional thresholds are frozen, but the threshold decision procedure is incomplete

The three thresholds are correctly frozen before ranking, but the specification does not define the conjunction and precedence of threshold, validity, prerequisite, and repeatability outcomes. “A pass requires two independent reviewers and all validity gates” should be expanded into a decision table: any invalid protocol or blocked prerequisite yields the corresponding non-pass status; otherwise all three diagnostic criteria and repeatability must hold for `PASS`; a valid quality/resource miss is `FAIL`; an unexecuted run is `NOT_RUN`.

The spec should prohibit threshold recalculation after observing absent-query results, family results, secondary metrics, or repeatability outcomes. It should also clarify that the 3/6 family rule is evaluated on the frozen six positive query IDs in each family, not on a family denominator after any query removal.

**Risk if unresolved:** an implementation can call a run `PASS` after a validity failure, or relax/renormalize a threshold after seeing weak subgroups.

### C4-V6 — “Run the frozen index twice” does not fully define repeatability

The current wording can mean two query passes over one already-built index, which tests ranking/retrieval determinism but not deterministic extraction, embedding, index serialization, or artifact replay. Conversely, requiring a full rebuild may be intended but is not stated. Define two levels:

1. **Replay repeatability:** rerun the complete frozen pipeline from retained source and manifests, producing a new attempt with the same configuration and no changed inputs.
2. **Query repeatability:** run the same frozen index twice (or more) to isolate ranking/query determinism; randomized warm passes are timing observations, not independent validity runs.

For each level, specify whether byte-identical vectors/artifacts are required or whether semantic equality is defined by candidate IDs, coverage, primary hits, and top-ten order. Record deterministic seeds, thread/accelerator settings, precision, library versions, and any allowed nondeterministic operations. If a difference is explained by a changed runtime/tool, it must be a new protocol/run version rather than an in-run exception.

**Risk if unresolved:** repeatability can pass despite nondeterministic upstream extraction, or fail for harmless byte differences without a defined decision rule.

### C4-V7 — Coverage failure has no operational threshold or denominator policy

The spec says missing/ambiguous mapping is a coverage failure and later says missing coverage makes the run `INVALID_PROTOCOL`, while metrics also report coverage. It does not say whether one missing sample invalidates the entire run, whether coverage is assessed per target/window/query, or how coverage is distinguished from a valid empty ranking. This matters because an aggressive implementation could omit hard windows and still report a nominal 24-query denominator, while an overly strict implementation could invalidate an otherwise interpretable diagnostic for a single expected decoder omission.

Define coverage units and a fail-closed policy before execution. At minimum, each target and window needs a status; the denominator must not silently shrink; and an invalid coverage condition must be promoted to `INVALID_PROTOCOL` according to a declared rule. If the intended rule is “any required target/window missing or ambiguously mapped invalidates the scored run,” say so. If bounded missing coverage is allowed, preregister the bound and report per-query/per-family coverage plus its effect on the estimand. A missing source or query ranking must never be recoded as an absent-query negative.

**Risk if unresolved:** selective missingness can bias the primary metric while the report still displays 24 as the denominator.

## Recommended minimum acceptance additions

Before implementation approval, add executable contract text/tests for:

1. transitive relation-group split allocation and post-freeze cross-split invalidation;
2. ranking-stage exclusion of gold/judgment artifacts and a recorded freeze event;
3. deterministic candidate-to-gold interval/grade matching and query-level aggregation;
4. per-query paired Hit@10 indicators and fixed 24-query denominators;
5. an explicit `gate_decision.md` precedence table for `PASS|FAIL|INVALID_PROTOCOL|NOT_RUN` and blocked prerequisites;
6. separate full-pipeline replay and frozen-index query-repeatability procedures; and
7. target/window/query coverage statuses with a preregistered invalidation rule.

## Final assessment

The Cycle 4 design is credible and appropriately conservative: it tests a narrow sampled-visual retrieval diagnostic, uses a held-out source-disjoint corpus, does not mistake the metadata floor for a human counterfactual, and refuses to turn an invalid run into negative evidence. The weakest links are now specification precision rather than the selected design. Until C4-V1–C4-V7 are resolved, the document is suitable for review and test-contract drafting, but not yet sufficient to guarantee that independent implementations would produce the same estimand, validity status, and promotion decision.
