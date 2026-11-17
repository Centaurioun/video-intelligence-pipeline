# Retrieval Quality Query and Label Protocol

## Purpose and boundary

This preregistration specifies a small, blinded retrieval-quality evaluation. It defines how queries and relevance judgments are frozen, interpreted, and scored; it does not claim that any retrieval run has occurred or establish product acceptance. The historical single-video query study is exploratory evidence for choosing controls and label discipline, not an independent benchmark or evidence of generalization. This protocol must be accepted by the human Owner before evaluation begins.

The evaluation uses at most 12 query formulations: three predeclared intents, each with four formulations. It uses only the separately authorized evaluation corpus and generation. No model/provider change, archive expansion, new source access, or product behavior change is implied by this protocol.

## Query set and IDs

Assign intent IDs `I01`–`I03` in the frozen intent manifest. Within each intent, assign formulation slots `F01`–`F04`; stable query IDs are `Q-I01-F01` through `Q-I03-F04`. Every slot must have a single target intent, one fixed text formulation, and a declared formulation role. Use the same four roles for each intent: (1) concise canonical wording, (2) concise alternate wording, (3) descriptive setting/context wording, and (4) a controlled contrast formulation that varies one declared wording dimension. Keep each formulation independently interpretable; do not tune it after seeing ranked results. The matrix may contain fewer than 12 queries only if a slot is unavailable before freeze, with the omission and reason recorded; do not replace it after results are visible.

The query manifest contains IDs, intent definitions, formulation role, and exact query text in the restricted evaluation materials. The public protocol and any public summary must not reproduce private query text or source identifiers. Pairings are fixed by intent and slot before retrieval. Comparisons between slots are descriptive unless their single changed wording dimension was declared in advance.

## Prior-known and unseen interpretation

Before freeze, record whether each target intent and its label concepts are `PRIOR_KNOWN` from prior work or `UNSEEN` relative to the evaluation team. `UNSEEN` means the intent was not used to inspect or tune against this candidate generation; it does not mean statistically independent, representative, or novel in the broader domain. Do not relabel an intent as unseen after discovering overlap. Report the status per intent and interpret results separately. Historical query formulations may inform method design, but must not be copied into an ostensibly unseen intent in a way that leaks its target examples.

## Candidate judgments and relevance grades

The complete eligible candidate pool is determined from the frozen source/generation bridge before result inspection. Two independent reviewers judge candidates without query results, ranks, or scores. Reviewers receive the intent definition and candidate material under neutral IDs. They record a relevance grade for each candidate and intent, with evidence basis and confidence where supported. A third adjudicator resolves disagreements without access to ranks; preserve original judgments and adjudication.

Use two separate judgment axes:

- **Strict relevance:** direct, unambiguous match to the intent's defining visual/event criteria.
- **Broad relevance:** a defensible partial or contextual match that is useful for retrieval but does not satisfy all strict criteria.

Broad includes strict positives. A candidate judged irrelevant is neither grade. `EDITORIAL_INFERENCE` or uncertain interpretation cannot silently become a strict positive; preserve uncertainty and adjudicate under the criteria. Editorial usefulness is a separate optional annotation (useful/not useful/uncertain) and never changes either relevance grade or metric denominator. Keep the five evidence classes distinct where evidence is asserted; `NOT_OBSERVED` records unavailable evidence, not a class.

A candidate with no completed judgment is `UNJUDGED`, never implicitly irrelevant. For primary metrics, use only candidates with adjudicated judgments. If any candidate in the eligible pool remains unjudged, mark the pool incomplete and report affected metrics as provisional/incomplete; do not treat unjudged candidates as negatives. Report the unjudged count and reason. A no-positive result is valid: precision and first-relevant rank are zero/`NONE`; reciprocal rank is zero. Recall is `NOT_DEFINED_NO_POSITIVES`, not zero. Do not discard a query for returning no positives.

## Blinding and acceptance

Query formulations and labels are frozen before ranking. Reviewers must not see query-conditioned ranks, scores, result ordering, model identity where concealment is feasible, or each other's judgments before independent submission. Randomize candidate presentation independently per reviewer and use neutral candidate IDs. Unblind only after both independent label sets and adjudication are locked. If operational constraints prevent any blind element, record exactly which element and mark that comparison as at risk of review bias.

Two independent reviewers must complete all eligible judgments. The human Owner reviews the protocol, frozen query/label artifacts, disagreements and adjudication, completeness, and limitations, then records explicit acceptance or rejection before results are treated as accepted evidence. Owner acceptance is a human decision and is not a substitute for independent technical verification. Missing either independent review or Owner disposition leaves the evaluation unaccepted.

## Metrics and calculation rules

Calculate metrics separately for strict and broad relevance, per query. Report the denominator and judgment completeness alongside every metric.

- `P@1`, `P@5`, and `P@10`: relevant judged items in the first *k* returned positions divided by *k*. If fewer than *k* candidates exist, use the number returned as denominator and disclose it.
- First relevant rank: one-based position of the earliest relevant result; `NONE` if absent.
- Reciprocal rank: `1 / first_relevant_rank`; zero if none. Any aggregate mean is the arithmetic mean across the predeclared queries in that intent and must include all frozen queries, including no-positive queries.
- `nDCG@10`: binary gain (relevant = 1) with logarithmic discount, normalized by ideal DCG computed from the full judged eligible pool for that relevance axis. State the gain convention and pool completeness.
- Recall@k (including `R@10`, if reported): relevant items in the first *k* divided by all relevant items in the complete eligible pool. Report recall only when every eligible candidate is judged and the source/generation bridge proves the pool complete. Otherwise report `NOT_COMPUTABLE_INCOMPLETE_POOL`; never infer completeness from returned results.

Use a deterministic total order for ties: descending unrounded retrieval score, then stable opaque candidate ID ascending. Preserve raw score precision in the restricted results artifact. Apply the same tie rule before truncating ranks. Missing scores, duplicate candidate IDs, or an unresolvable ordering invalidate the affected query's ranking for scoring and require a recorded stop/repair disposition before unblinding. Do not average candidates or queries with unequal denominators without stating the aggregation; primary summaries are macro means across the fixed queries within each intent, with per-query values retained.

## Privacy, provenance, and freeze

Keep private source names, source paths, query text, images, raw ranks, and candidate mappings in access-controlled evaluation artifacts; exclude them from this protocol and public summaries. Use opaque IDs in reviewer packets. Do not copy sensitive media into the repository. Preserve source media unchanged.

Before execution, bind each opaque candidate to its source identity and revision through a restricted source/generation bridge. Record generation identity, source revision, candidate-set completeness method, applicable run/attempt identity, model/tool/configuration identity, and policy/authorization reference. Do not expose actual source names or paths in this document. A derived result must be traceable to this bridge without making the bridge public.

Freeze a canonical manifest containing the intent definitions and known/unseen status, query IDs and exact formulations, label rubric and candidate-set definition, reviewer instructions, metric/tie/denominator rules, source/generation bridge identity, and applicable model/tool/configuration and policy identities. Canonicalize deterministically and record a cryptographic digest before retrieval or rank exposure. Any change to consumed content creates a new version and digest; do not overwrite the prior freeze. Preserve the timestamped freeze and reviewer-label lock records with the evaluation artifacts.

## Stop and closeout states

Use explicit terminal or hold statuses:

- `READY_FROZEN`: protocol and all required inputs accepted and digest-bound; evaluation may begin under its separate authorization.
- `STOP_INCOMPLETE_PROVENANCE`: source, revision, generation, or candidate-pool completeness cannot be established.
- `STOP_LABELING`: two independent reviews or required adjudication are missing, or the blind procedure was compromised without an accepted disposition.
- `STOP_FREEZE_MISMATCH`: consumed inputs changed, digest verification failed, or results were exposed before freeze.
- `CLOSED_COMPLETE`: all frozen queries were processed, judgments and denominators reconciled, metrics reproducibly calculated, limitations recorded, and Owner disposition recorded.
- `CLOSED_PARTIAL`: work ended with explicit query-level coverage, incomplete-pool/label states, reasons, and Owner disposition; unavailable metrics remain not computable.

A stop or partial closeout preserves artifacts and reasons. It does not authorize a replacement query, changed corpus, rerun, model change, or broader data access. Such work requires a new frozen version and applicable authorization.
