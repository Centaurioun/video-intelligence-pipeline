# Astra reviewer 05 — falsifiable Gate-0 experiment

Date: 2026-09-12. Review basis: repository HEAD
`803628d4f3ebf4ce89a2b2828c494a211314e019`; issue #3; report §§57–60;
`docs/audits/PRE_ASTRA_EVIDENCE_SYNTHESIS.md` §§5,13–16;
`docs/research/pre-astra/cross-critiques/05-poc-gates.md`;
`docs/research/pre-astra/cross-critiques/06-global-consistency.md`;
`docs/research/pre-astra/12-adversarial-critic.md`, simplest PoC section.
This memo records proposed architecture decisions, not benchmark results.
Corpus, hardware feasibility, annotation agreement, quality and cost are
`NOT_OBSERVED`. No source/provider execution or current-model verification is
claimed. No external discovery was needed for this experiment design.

## Decision and scope

**FROZEN_NOW:** Gate 0 asks: can one local visual semantic retriever help an
editor find at least one relevant visual moment in the first ten candidates,
more often than a transparent metadata baseline, on a declared small corpus?
This is a diagnostic go/no-go for further evaluation, not an archive-quality
claim. `Hit@10`, not `Recall@10`, matches that first-user decision.

**REVERSIBLE:** retain the 60–120 minute corpus, fixed windows and one local arm
as one experiment profile. Neither these numbers nor its model become
production architecture. Reject the v1.0 90% retrieval/95% dedupe/±2-second
compound gate: these mix different estimands and have no observed calibration.

**REJECTED_FOR_NOW:** no cloud, ASR, generative captions, reranking, fusion,
image/video query arm, VDF scan dependency, canonicalization, vector DB,
durable scheduler, Drive hydration, proxy lifecycle service, UI development,
editing, export, rendering, QC or full-archive indexing. A basic local viewer
may assist human annotation; developing one is not a prerequisite.

## Corpus, queries and sealed labels

Use 60–120 minutes of already-local, authorized evaluation media from at least
three recording sessions and six source revisions. Include actual fast action,
quiet/static, interaction and group/scene footage. Document orientation/VFR
coverage without manufacturing a claim that the archive contains them.
Use another 10–15 minutes from disjoint sessions for feasibility/development;
this is additional media, excluded from the evaluation duration and denominator.
If no qualifying corpus exists, execution is `BLOCKED_PREREQUISITE`, not a
negative retrieval finding or an architecture blocker for spec drafting.

Before any held-out model ranking, freeze 32 evaluation queries: 24 positive
queries, six each for (a) people/object/pose appearance, (b) visible action,
(c) person-person interaction, (d) scene/composition/camera movement; plus eight
plausible but absent visual queries. Freeze eight separate development queries.
All are text-to-visual queries in the user's actual language, recorded verbatim;
no translation, automatic rewriting or post-score rewording. Exclude speech,
audio-only facts, subjective hook scores and exact-source-copy finding.
Queries arise from editorial needs and human viewing, never model descriptions
or model output. Record authorship and creation time.

Human annotators inspect the complete evaluation corpus, not just model hits,
and create an event catalog keyed to source revision and observed semantic
intervals. For each query, mark all known relevant events, criteria and boundary
uncertainty. A second human independently inspects the corpus against all 32
queries and adjudicates disagreements with the first; this is deliberate human
annotation work, not a free byproduct of indexing. A one-person exploratory
run may be retained, but cannot receive Gate-0 PASS under this protocol.

Grade each technical candidate window from this catalog using 0 = irrelevant,
1 = related but does not visibly establish the requested event, 2 = visibly
establishes the requested event enough to be a useful review candidate.
Boundary overlap alone never assigns grade 2. For straddling events either
adjacent window may qualify if independently interpretable; neither qualifies
if both omit essential evidence. This tests the fixed-window limitation.
The gold catalog and window judgments remain separate from ranker inputs.

Freeze label/query manifests and their digests before scoring. Randomize and
blind arm/rank during a post-run verification of the union of both arms' top
ten. This is a label audit, not pooled-only ground truth. Newly discovered
positive events or a mistaken no-hit invalidate the current label version:
retain results as exploratory, amend labels openly, and use a fresh held-out
set for a new pass claim. Never silently edit gold to improve an arm's score.

## Duplicate and split rules

Group known same-session, exact-byte, transformed and partial-copy relationships
before allocating development/evaluation; no group spans those roles. Use
custodian provenance and human review; a VDF runtime is unnecessary. Unknown
relationship state remains explicit. Suspected cross-split leakage prevents a
valid test until resolved or a new split is frozen.

Evaluation is retrieval, so relevant test media MUST be in its evaluation
index; that is not training leakage. Test answers/labels and development
derivatives must not be supplied to model selection or tuning. Multiple source
occurrences of identical bytes resolve to one revision/window candidate with
all locators retained. Distinct transformed revisions remain separate indexed
items, with no automatic pruning. Top ten means ten revision/window candidates,
without diversity reranking. Report duplicate occupancy; a query contributes
at most one primary hit, irrespective of how many copies appear.

## Declared windows, baseline and semantic arm

**REVERSIBLE experiment profile:** fixed 4-second, non-overlapping half-open
technical windows from each selected stream's presentation origin; retain the
final short window. For the declared 2 FPS profile, sample at `0.0, 0.5, 1.0,
...` seconds from the window start while targets remain inside the half-open
window, selecting the first decoded presentation frame at or after each target,
deduplicating repeated selected frames. If a tail contains no scheduled target,
use its first decoded frame and record that fallback explicitly. Record actual
source PTS/time base, stream, frame identity and missing samples; never
substitute frame/FPS math. Non-monotonic/ambiguous timeline mapping is an
explicit unsupported source failure. Fixed bounds are technical windows, not
semantic event boundaries or edit-ready cuts. Zero-sample windows fail coverage
rather than vanish.

Baseline: token-set Jaccard similarity between unchanged query and original
basename plus preexisting immediate parent-directory name. Unicode casefold,
split on non-letter/non-digit, no stemmer/stopword list; empty union scores 0.
No annotation-derived filenames, titles, transcripts or descriptions. Every
window of a revision receives its metadata score. Return all eligible windows
ordered by decreasing score, then revision identity and window ordinal. Log
all-zero queries and tie occupancy. This is an explicitly weak transparent
metadata floor. Because it does not model a human editor's manual scrubbing
inside a selected source, beating it does **not** establish time savings versus
manual search or superiority to a strong production search baseline; those are
later benchmark questions.

Semantic arm: one offline text-image embedding model; encode sampled frames,
L2-normalize each frame vector, average within the window and normalize again;
encode/normalize the query and rank by cosine, then the same deterministic
tie-break. This sampled-image aggregation does not claim temporal modeling.
Native-video models and alternative pooling are Gate-1 comparisons, not silent
fallbacks. Zero/non-finite vectors fail explicitly. Brute-force scoring and
rebuildable local vector files suffice; dimension is emitted by the selected
model, never a system-wide constant.

Before test-label access, the later implementer records one exact model/weights/
processor/runtime/precision/preprocessing revision that supports that contract
and permitted offline use. Select using declared capability, license and local
smoke feasibility on development media, not held-out retrieval quality; no
model tournament inside Gate 0. If it cannot load/run, record the failed
feasibility attempt and reconsider the profile openly. Do not swap providers
or configurations inside a frozen test run. Missing weights/hardware approval
are execution prerequisites, not evidence that the architecture is unsound.

## Metrics and decision rule

Primary: query-macro `Hit@10 = sum(1[any grade-2 candidate in top 10])/24` on
the frozen positive queries; empty/failed rankings count zero. Never divide by
successful requests, available outputs, number of sources or relevant events.
Report integer counts, per-family six-query counts and paired arm differences.
Secondary: Hit@1/5, MRR@10 (first grade 2), grade-2 Precision@10 (missing slots
count nonrelevant), grade-based nDCG@10, duplicate occupancy, latency, resource
and failure metrics. No Recall claim without independently exhaustive relevant
unit labels. Do not gate on semantic tIoU or ±2s because localization is not
this experiment's estimand.

The eight absent queries are separate: report all rankings as unverified
candidates, zero legitimate grade-2 answers, and score distributions. There is
no calibrated abstention claim or confidence percentage; forcing a threshold
would introduce another tuning hypothesis. Later production search needs its
own no-answer decision evaluation.

**REVERSIBLE ACROSS PROTOCOL VERSIONS, FROZEN WITHIN A RUN:** provisional
diagnostic PASS requires semantic Hit@10 at least 20/24 and paired improvement
at least 5/24 over the declared metadata floor, at least 3/6 hits in each
positive family, with all validity/safety/coverage/repeatability conditions
satisfied. These integers operationalize approximately 0.80 success and 0.20
uplift without claiming power, production SLA, or human-productivity effect.
Report uncertainty and individual query results; correlated queries make
population confidence claims unjustified. If baseline exceeds 19/24, the uplift
condition cannot be met: retain the predeclared FAIL/no demonstrated need, never
relax it after inspection. A later independent corpus can test a different
hypothesis.

## Runtime, repeatability, failures and exact artifacts

Record machine/OS/accelerator/RAM, tool/config digests, elapsed indexing/decode/
embedding time, source minutes, windows/samples, index bytes, peak RSS, storage
growth, thermal/resource observations available, and per-query latency.
Warm-query p50/p95 use three passes over the same frozen 32 queries, randomized
by declared seed; also record cold load separately. A provisional operability
gate is warm p95 ≤5s, ≤4 hours total indexing and ≤80% installed RAM peak RSS.
These are this target-machine stop budgets, not archive projections; exceeding
them produces an operational FAIL, not a quality estimate of zero.

Build the index twice from sources under the same frozen configuration; record
both runs and vectors' numerical differences. PASS requires identical candidate
identities/coverage, primary hit count and top-ten order under the declared
tie-break. If nondeterminism violates this, report REPEATABILITY_FAIL and
reconsider the numerical contract before a new held-out run; do not invent a
tolerance after seeing it. One retry per transient local I/O failure is allowed,
with both attempts recorded; no retry may alter model/window/source inputs.

Required artifacts (conceptual formats, not code): `source_manifest.json`,
`policy_decisions.jsonl`, `split_manifest.json`, `queries.jsonl`,
`gold_events.jsonl`, `window_judgments.jsonl`, `window_sample_manifest.jsonl`,
`run_manifest.json`, `ranked_candidates.jsonl`,
`runtime_and_failure_ledger.json`, `metrics.json`, `gate_decision.md`.
The run manifest names every artifact digest, actual arm/config, label version,
parent run/repeat and source revisions. Policy records govern derived frames,
vectors, query text and labels as well as media. Gold/judgments reference human
review and observation uncertainty, not machine factual certainty. Ranked
outputs never embed gold labels in ranker inputs.

Any identity mismatch, unauthorized processing/egress, source mutation, missing
required provenance, invalid labels or leakage makes evaluation INVALID and
stops promotion. Missing windows means COVERAGE_FAIL; retain diagnostics but
do not issue PASS on a shrunken denominator. Quality/resource failure retains
its distinct result. Quarantine outputs with manifests and failure records;
cleanup follows the approved retention policy on explicit derived paths only.
Originals remain untouched. Re-evaluation needs a versioned protocol/run;
repeated tuning consumes the held-out set, requiring fresh held-out queries.

PASS permits the owner to approve a bounded Gate-1 benchmark proposal using
fresh stratified data and one named unresolved representation question. It
does not authorize cloud, archive scaling, production deployment or editing.
Architecture may be READY_FOR_SPEC_DRAFTING with all runtime prerequisites
`NOT_OBSERVED`; an unassigned label owner or missing feasible model blocks
execution until supplied, not the definition of this contract.
