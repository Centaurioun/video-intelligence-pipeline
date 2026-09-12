# Gate-0 Implementation Specification v1.1 (Draft for Review)

**STATUS: GATE0_SPEC_DRAFT — REVIEW REQUIRED; IMPLEMENTATION NOT APPROVED**

This is a bounded planning specification for the approved Gate-0 retrieval
diagnostic. It does not authorize production code, real-archive processing,
model downloads, provider requests, cloud egress, or any later gate.

## 1. Question, scope, and hard non-goals

Gate 0 asks whether one locally executed sampled-visual semantic arm improves
the chance of finding a useful visual moment in ten ranked candidates over the
declared transparent metadata floor. The evaluation has 24 positive and eight
plausible-absent text queries, four positive families, two independent label
reviewers, and a frozen source-disjoint corpus.

In scope: authorized already-local media; read-only inventory/probing; fixed
four-second half-open windows; deterministic 2 FPS sampled-frame extraction;
one offline text-to-image embedding arm; exact local cosine scoring; metadata
floor; blinded judgments; metrics; repeatability; resource/failure accounting;
and provenance-preserving local artifacts.

Non-goals are native-video or audio reasoning, ASR/transcript search, duplicate
canonicalization, VDF execution, fusion/reranking, cloud/provider dispatch,
vector services, Drive materialization, queues/schedulers, durable orchestration,
custom UI, editing/export/rendering, AI QC, GPU rental, and full-archive
indexing. A pass authorizes only a separately reviewed Gate-1 proposal.

## 2. Repository/module boundary

The later implementation task may add Gate-0 code only under a separately
reviewed module such as `src/gate0/`, with tests under `tests/gate0/`. Normative
seams are:

```text
src/gate0/{cli,identity,inventory,windows,sampling,baseline,semantic_arm,
ranking,artifacts,evaluate,repeatability}.py
tests/gate0/fixtures/  # synthetic CFR/VFR and failure fixtures
```

No implementation or test files are created by this task. `src/` remains
README-only until explicit specification approval.

## 3. CLI and exact stage order

Expose `gate0 prepare|inventory|split|label|preflight|extract|embed|rank|
evaluate|report|repeat`. The only legal order is:

```text
prepare → inventory → split → label → preflight → extract → embed → rank
         → evaluate → report; repeat runs the frozen manifest afterward
```

Each stage is idempotent only for the same immutable input/configuration digest.
A changed input, policy, arm, query/gold version, threshold, or profile creates
a new `run_id`; it never mutates a prior run.

## 4. Configuration and identity

Canonicalized `config.json` records `protocol_version`, profile, windows/sampling,
stream rule, arm/space configuration, metric, tie rule, tool/runtime versions,
budgets, retention, and local-only policy. Thresholds are copied into the
versioned run manifest before ranking and are immutable within a run.

Use opaque IDs, never paths or provider IDs as identity: `occurrence_id` (custody
locator), `revision_id` (byte revision), `content_id` (digest), `window_id`,
`space_id`, `representation_id`, `run_id`, `attempt_id`, `artifact_id`, and
`assertion_id`. A path is a locator; a digest is byte identity; neither replaces
occurrence or revision provenance.

## 5. Required artifacts and schemas

Every JSON object includes `schema_version`, `artifact_id`, creation time,
producer attempt, input refs, content SHA-256, and retention class. JSONL
records are independently canonicalized and hashed.

1. `source_manifest.json`: occurrence/revision/content IDs, locator, stream,
   hash/probe evidence, inclusion/exclusion reason, relation group, and local
   policy ref. Preserve exact-byte, transformed, partial-copy, and same-session
   relations; never canonicalize or delete a source.
2. `policy_decisions.jsonl`: authority, purpose, scope, allowed artifacts,
   local boundary, retention, expiry, decision (`ALLOW|DENY|EXPIRED|REVOKED`),
   and decision digest. Unknown/stale policy blocks processing.
3. `split_manifest.json`: development/evaluation revision IDs, query/gold
   versions, relation groups, and leakage check. No known group crosses splits.
4. `queries.jsonl`: unchanged editor text, `query_id`, family, presence, split,
   and version digest. Freeze 32 evaluation queries (24 positive, six per
   family; eight absent) and eight development queries before ranking.
5. `gold_events.jsonl`: reviewer, source revision, semantic `[start,end)` event,
   grade 0/1/2, uncertainty, rationale, and adjudication refs. Ranking cannot
   read it.
6. `window_judgments.jsonl`: blinded arm/window review, reviewer, grade,
   ambiguity, and adjudication. One reviewer is exploratory only.
7. `window_sample_manifest.jsonl`: window bounds, target, selected PTS/frame,
   time base, stream, decoder result, duplicate suppression, missing coverage,
   and mapping/evidence refs for every target.
8. `run_manifest.json`: exact revisions, query/gold/policy/config/tool inputs,
   attempts, stage statuses, artifact digests, thresholds, and stop reason.
9. `ranked_candidates.jsonl`: query, arm, window/representation, score, rank,
   total-order tie key, and coverage/status; never gold labels.
10. `runtime_and_failure_ledger.json`: hardware/OS/runtime, timings, source
    minutes, windows/samples, index bytes, peak RSS, storage, thermal notes,
    every failure/omission, retry, and stop budget.
11. `metrics.json`: denominators, Hit@10 numerator, per-family results, paired
    baseline difference, secondary diagnostics, coverage, and validity.
12. `gate_decision.md`: validity, criteria, prerequisites, reviewers, authority,
    and exactly `PASS|FAIL|INVALID_PROTOCOL|NOT_RUN`.

## 6. Inventory, splits, labels, and blinding

Inventory is local read-only: authorize discovery, verify locator, hash bytes,
capture pinned `ffprobe` JSON, identify streams/time bases, and record failures.
Discovery authorization permits only local discovery, hashing, and probing; it
does not permit embeddings, transcription, retention, or egress. Identity,
policy, or probe ambiguity blocks the run.

Use a 10–15 minute source-disjoint development subset only for capability,
license, smoke, and configuration feasibility. Evaluation is 60–120 minutes
across at least three sessions and six revisions, with actual coverage recorded.
Two independent humans catalog the full evaluation corpus before ranking,
adjudicate disagreements, and inspect a blinded union of both arms' top ten.
Blinding hides arm, score, provider/model, and rank provenance during labeling.

## 7. Temporal, VFR, and deterministic sampling

Windows are four-second, non-overlapping, half-open technical intervals
`[start,end)`. For each window the target schedule is exactly
`start + {0.0, 0.5, 1.0, ...}` while target `< end` (2 FPS). Select the first
decoded presentation frame at or after each target; retain PTS, stream index,
and time base; deduplicate repeated frames with a reason. Never derive a source
frame from `seconds × FPS`, especially for VFR. Missing/ambiguous mapping is a
coverage failure, not an invented timestamp.

Semantic, technical-window, source-PTS/frame, proxy, timeline, and rendered
coordinates are distinct typed domains. Internal intervals are half-open unless
an external standard requires otherwise. No Gate-0 artifact authorizes a cut.

## 8. Arms, vectors, ranking, and feasibility

The metadata floor tokenizes unchanged query + basename + immediate parent,
Unicode-casefolds, splits nonletters/non-digits, and scores token-set Jaccard.
It consumes no annotations, transcript, generated title, or model description.
It is a transparent floor, not a manual-editor productivity surrogate.

The semantic arm is one offline text-to-image model selected on development for
declared capability, license, and local smoke feasibility only; this document
does not freeze a model winner. Preflight records load success, input shape,
license, runtime, memory, and deterministic synthetic smoke. Failure is visible
and cannot trigger cloud fallback.

Frame vectors are L2-normalized, averaged per window, then normalized. Query and
window vectors share an immutable `space_id`; score is exact local cosine. The
total tie order is descending finite score, then source revision ID, window
start in integer time-base units, then window ID. Non-finite/zero vectors are
failed records and rank last only in an explicitly exploratory report.

## 9. Metrics, thresholds, and repeatability

Primary metric is query-macro grade-2 `Hit@10` over exactly 24 positive queries;
failed/empty rankings count zero. Report numerator/denominator, six-query family
results, paired difference versus the metadata floor, and all failures. Secondary
metrics are Hit@1/5, MRR@10, graded nDCG@10, grade-2 Precision@10, duplicate
occupancy, coverage, cold/warm latency, and resource use. Absent queries are
separate and create no calibrated abstention claim.

Provisional diagnostics are semantic Hit@10 ≥20/24, paired lift ≥5/24, and ≥3/6
hits in each positive family. They are reversible between protocol versions but
frozen before scoring; they are not SLAs or productivity claims. A pass requires
two independent reviewers and all validity gates.

Run the frozen index twice. Three randomized warm passes report p50/p95 query
timing; cold load is separate. Initial provisional budgets are warm p95 ≤5 s,
indexing ≤4 h, and peak RSS ≤80% of installed RAM. Repeatability requires
identical candidate identities/coverage, primary hit count, and top-ten order
under the tie rule. Any difference blocks a pass until explained by a new
protocol version.

## 10. Failure, rollback, retention, and provenance

Identity mismatch, source mutation, unauthorized processing/egress, missing
provenance, invalid labels/leakage, or missing coverage yields `INVALID_PROTOCOL`;
quality/resource failure remains valid negative evidence. One unchanged retry is
allowed only for transient local I/O. Never change arm, provider, query, window,
threshold, or policy inside a run.

Rollback quarantines derived outputs and preserves manifests, failure records,
policy decisions, and permitted tombstones. Cleanup never deletes/rewrites
source media. Projections rebuild only from retained eligible inputs and recipes;
if retention prevents rebuild, record that limitation.

## 11. Security and secret controls

Gate 0 is local-only and fail-closed. No API keys, cookies, tokens, model
weights, large media, vector stores, or credentials enter source, artifacts,
logs, browser bundles, or commits. Test expired/revoked/unknown policy, identity
mismatch, attempted egress, secret-like config, and cache access after expiry.
The UI is never a policy boundary.

## 12. Synthetic fixtures and automated-test contract

Later tests must cover deterministic CFR/VFR streams and non-unit time bases;
target exactly at/between PTS; duplicate decoded frames; missing/ambiguous
timestamps; four-second endpoint inclusion; 2-FPS schedule; cosine ties and
non-finite vectors; empty metadata; source-group leakage; blinded labels and
adjudication; repeatability; transient I/O retry; invalid policy/identity/egress;
rollback/tombstone retention; resource ledger accounting; and secret/egress
scans.

Schema tests reject missing IDs, wrong status namespaces, non-half-open intervals,
unbound PTS/time bases, ranking rows with gold labels, cross-split groups,
changed frozen thresholds, and provider/cloud artifacts. Oracle tests assert
exact target schedule and tie order. CLI tests prove stage order, idempotency,
failure preservation, and no network/provider calls.

## 13. Acceptance checklist and prerequisites

Before execution, the owner verifies authorized local corpus/retention, two label
reviewers, frozen source/query/gold/split manifests, valid local-only policy,
feasible licensed offline model, target-machine budgets, deterministic fixtures,
and reviewed configuration. Syntax, schema, fixtures, leakage, repeatability,
secret/egress, report-integrity, and no-production-source checks must pass.
Any missing prerequisite is `BLOCKED_PREREQUISITE`, not a negative result.

This draft is sufficient for a later coding task to implement without
re-deciding architecture while preserving reversible model/runtime choices. It
is not implementation approval. After explicit user approval, the next task
should invoke `writing-plans` and then an execution skill; it must not broaden
Gate 0.

## 14. Cumulative Builder–Critic refinements

The six review cycles below are part of this draft's contract. Their findings
are applied here rather than left as reviewer-only advice.

### Cycle 1 — architecture fidelity

Every derived assertion uses the canonical envelope:
`assertion_id`, typed subject, predicate/value/type, one of the five evidence
classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`,
`EDITORIAL_INFERENCE`), producer, attempt/reviewer ref, input coverage,
uncertainty, assertion status, supersession refs, review refs, and replay/
retention state. `NOT_OBSERVED` is a status/availability value, never a class.
Gold events, window samples, and judgments each reference typed intervals and
their assertion envelopes. A missing prerequisite is the run-level
`BLOCKED_PREREQUISITE` stop reason; benchmark status remains namespaced and is
`NOT_RUN` until a valid attempt exists.

### Cycle 2 — schemas, interfaces, and identity

Each artifact schema has explicit required/optional/nullability, enum, digest
scope, and foreign-key rules. `artifact_id` identifies the envelope; its
`content_sha256` covers canonical payload bytes; `input_artifact_refs` are
separate from the payload digest. `attempt_id` records one invocation with
`stage`, `run_id`, start/end, exit code, tool digest, input/config digests,
status, and failure refs. The idempotency key is
`run_id + stage + input_digest + config_digest`; reuse is allowed only when the
prior attempt is terminal and its output digest matches.

`discovery_authorizations.jsonl` is distinct from `policy_decisions.jsonl` and
contains authority, occurrence/locator scope, custody context, purpose,
expiry, allowed operations (`DISCOVER|HASH|PROBE` only), and decision. A policy
decision additionally records `policy_decision_id`, source/revision scope,
sensitivity/consent state, purpose, artifact/provider/model boundary, retention,
egress manifest digest, limits, authority, and effective-at-use validation.

Source relations are a typed graph with relation ID, left/right revisions,
relation kind, method, confidence/uncertainty, producer attempt, and review.
Split allocation is by transitive relation component, not a single edge. A
`space_id` includes model/requested and resolved identity (or `NOT_OBSERVED`),
processor, preprocessing, pooling, dimension, dtype, normalization, metric,
runtime, and config digest. `representation_id` joins space, window, attempt,
vector artifact, and coverage. Ranking rows carry these IDs and a score
calculation version; metrics carry query, gold, judgment, ranking, and baseline
digests.

### Cycle 3 — temporal/VFR/determinism

The implementation represents target offsets as integer half-second ticks, not
binary floating-point loops. For a four-second window, ticks are `0,1,...,7`,
mapped to `offset_num/offset_den = tick/2`; the target is valid iff its exact
rational offset is `< window_end`. The final partial tail is omitted unless a
versioned profile explicitly permits it; that choice is recorded in the profile
digest.

Frame selection filters decoded frames to the same stream whose presentation PTS
is comparable in the declared time base, chooses the minimum PTS at or after the
target and strictly before the window end, and records decoder order, presentation
order, PTS, DTS when available, frame index (if supplied), and selection reason.
No frame at `end` is eligible. A duplicate frame key is
`stream + pts + time_base + content_digest`; deduplication is per window and
retains a count/reason. PTS outside the declared stream or ambiguous time-base
mapping is a coverage failure.

Ranking converts scores to a declared canonical representation before ordering:
non-finite values fail; finite scores are rounded only for display, never for
ordering; ties compare exact normalized vector score, revision ID, integer PTS
window start, and window ID. Repeatability compares both (a) frozen-index
query/ranking replay and (b) full-pipeline replay, separately reporting decoder,
embedding, filesystem, and ordering deltas.

### Cycle 4 — validity, estimands, and repeatability

Leakage checks operate on transitive relation components and invalidate the
protocol if any component crosses development/evaluation. Query text, gold, and
judgment versions are frozen before `preflight`; rank/evaluate processes cannot
read gold during extraction, embedding, or ranking. Candidate-to-gold matching
is deterministic: a grade-2 event matches a window only when source revision
matches and the half-open semantic interval intersects the declared candidate
mapping under the explicit uncertainty rule. Query Hit@10 is one binary result
per query (any eligible grade-2 match in top ten); the denominator is exactly 24.

Paired lift is `Hit@10_semantic_count/24 - Hit@10_metadata_count/24` on the same
queries and frozen candidate universe. Gate decision precedence is:
`INVALID_PROTOCOL` (identity/policy/leakage/coverage) → `NOT_RUN`/
`BLOCKED_PREREQUISITE` → repeatability failure → quality/resource `FAIL` or
diagnostic `PASS`. Full-pipeline and frozen-index replays use separate attempt
IDs and cannot be pooled. Coverage reports source minutes, eligible windows,
target slots, selected frames, and missing slots by source/revision/stream.

### Cycle 5 — security, provenance, failure, and rollback

Retention classes are `SOURCE_REFERENCE`, `DERIVED_REPLAYABLE`,
`DERIVED_RESTRICTED`, `AUDIT_MINIMUM`, and `TOMBSTONE`; each has owner,
expiry, permitted readers, deletion action, and rebuildability flag. A tombstone
contains artifact/revision ID, deletion reason/time/authority, policy digest,
superseded refs, and a minimal non-content provenance record. It is access-
controlled and never treated as a source replacement.

Identity or policy invalidation marks affected artifacts/projections
`QUARANTINED`, prevents their search/consumption, and appends an invalidation
event; immutable audit records remain. Rollback is an idempotent state machine
`ACTIVE → QUARANTINED → CLEANUP_PENDING → CLEANED|TOMBSTONED`, with actor,
time, reason, input/output digests, and retry count. Cleanup is scoped to the
run's derived artifact manifest and can never delete source media.

The egress test seam accepts a deny-by-default policy object and a fake
transport; any attempted network/provider call must produce a structured
`EGRESS_BLOCKED` failure and zero bytes. Secret tests use deterministic fixtures
and scan source, staged artifacts, logs, and generated manifests; ignored
third-party content remains explicitly outside the claim.

### Cycle 6 — implementability, minimalism, and test handoff

Fixtures have stable IDs, generated byte/hash manifests, explicit PTS/time-base
sequences, and golden JSON outputs. Decoder, embedding, clock, filesystem,
policy, and egress dependencies are injected interfaces; no test contacts a
provider or network. Every CLI stage has documented exit classes (`0` terminal
success, `10` valid negative evidence, `20` blocked prerequisite, `30` invalid
protocol, `40` operational failure), atomic artifact writes, and preservation of
partial attempt ledgers.

The future verifier regression matrix must execute schema/enum/nullability
checks, ID joins, endpoint and 2-FPS oracle tests, VFR/B-frame selection,
duplicate/tie behavior, leakage and blinded-label controls, both replay modes,
resource/failure conservation, policy invalidation/rollback, zero-egress, and
secret scans. These are acceptance obligations for implementation; their runtime
results are `NOT_OBSERVED` until that later task executes them.
