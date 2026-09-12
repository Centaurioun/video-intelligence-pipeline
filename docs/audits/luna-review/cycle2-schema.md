# Cycle 2 review — schemas, interfaces, and identity

**Reviewed:** `docs/implementation-spec-v1.1.md` against
`docs/architecture/CANONICAL_CONTRACTS.md` and the Gate-0 experiment contract.

**Verdict: `GATE0_SPEC_NEEDS_WORK` for this review lane.** The draft has the
correct artifact inventory and most of the intended identity vocabulary, but
the descriptions are not yet concrete schemas/interfaces that a later coding
task can implement without making contract decisions. Several records also
cannot currently resolve through the canonical identity, assertion, policy, and
typed-interval graphs.

## Findings

### 1. “Every JSON object” is not a usable envelope contract (high)

Lines 71–75 require every JSON object, including each JSONL record, to carry
`artifact_id`, creation time, producer attempt, input refs, a SHA-256, and
retention class. The canonical contract distinguishes a derived artifact from
its records, and separately requires record-specific IDs such as
`assertion_id`, `policy_decision_id`, `interval_id`, `representation_id`, and
the stage `attempt_id` (Canonical Contracts §§1, 2, 4–6). The draft does not say
whether the repeated `artifact_id` identifies the containing file, a record
artifact, or a derived payload; it also does not define canonical serialization
or whether a JSONL digest covers the line, the file, or both.

**Bounded fix:** define one reusable artifact envelope (`artifact_id`, type,
schema version, digest scope/algorithm, producer attempt, parents, retention,
availability/tombstone) and a separate per-record envelope. State the digest
scope and canonicalization rule for JSON objects, JSONL records, and whole
artifacts. Require the relevant domain ID in each record rather than treating
`artifact_id` as a universal record key.

### 2. Required artifacts are inventories, not concrete schemas (high)

Lines 77–107 list fields in prose but specify no required/optional status,
types, nullability, enum namespaces, foreign-key references, cardinality, or
versioning/evolution rule. This leaves material implementation choices open:
for example, whether a split has one record or arrays, how a failed sample is
represented, and whether a metric denominator is an integer or a structured
population. That conflicts with the task requirement for concrete schemas and
the canonical requirement that failures and omissions are outputs (Canonical
Contracts §6).

**Bounded fix:** add a compact schema table (or JSON Schema) for all twelve
artifacts. For every field specify type, requiredness, allowed values, identity
reference, and whether null is permitted. Explicitly define array/object
cardinality and a forward-compatibility rule for `schema_version`.

### 3. Discovery authorization is missing as a distinct record (high)

The draft's `policy_decisions.jsonl` (lines 81–83) is the only policy artifact,
while Section 6 describes a discovery authorization that exists before bytes
are read. Canonical Contracts §5 intentionally separates discovery
authorization from the subsequent revision policy decision. The draft has no
`discovery_authorization_id`, locator/custody binding, or authorization result,
so inventory cannot prove which pre-read authority allowed discovery and hash
probing. “Local-only policy” is not enough to close that provenance edge.

**Bounded fix:** either add a small `discovery_authorizations.jsonl` artifact
or define it as a separately typed record in the policy artifact. Include
authorization ID, occurrence/locator/custody scope, permitted actions,
authority, validity, and resulting revision reference. Keep it distinct from
the effective `policy_decision_id` used for extraction, embeddings, labels,
caches, and other non-discovery artifacts.

### 4. Policy records omit canonical identity and effective-use fields (high)

Lines 81–83 omit `policy_decision_id`, decision time, exact source revision and
occurrence contexts, sensitivity/consent, approval reference, provider/model
boundary (even if local), egress manifest/limits, and revocation links required
by Canonical Contracts §5. “Decision digest” is not a substitute for the
decision's identity or its exact subject/action scope. The run manifest also
does not state that effective `ALLOW` is recomputed at every artifact/cache
use.

**Bounded fix:** make `policy_decision_id` mandatory and add the canonical
policy fields, with explicit empty/`NOT_APPLICABLE` semantics for Gate-0 local
egress. Require every derived artifact, attempt, and cache access to reference
the exact decision ID and record the effective decision at use time.

### 5. Attempts, invocations, and idempotency are named but not modeled (high)

Lines 54–56 and 97–98 mention `run_id`, attempts, and stage statuses, but there
is no attempt schema, logical idempotency key, stage name, immutable input/config
digest, outcome/error structure, or retry linkage. Canonical Contracts §1 and
§6 require retries to be new attempts and distinguish an attempt from the
current-state projection. The local semantic model/preflight also has no
invocation identity or requested/resolved model/runtime record. Consequently,
the proposed failure ledger cannot be joined unambiguously to a stage attempt.

**Bounded fix:** define `stage_attempt` fields (`attempt_id`, `run_id`, stage,
logical idempotency key, exact input/config/policy refs, start/end, namespaced
`stage_status`, error/omission/coverage summary, retry-of) and an optional
`invocation` record for model execution (requested/resolved model, processor,
runtime/config, response/artifact ref). Require all artifacts and ledger events
to reference the producing attempt.

### 6. Assertion/evidence envelopes are absent from label and sample records (high)

`gold_events.jsonl` and `window_judgments.jsonl` (lines 89–93) contain reviewer,
grade, and rationale, but no `assertion_id`, predicate/value type, evidence
class, modality, producer, input coverage, assertion status, supersession, or
review status. The canonical assertion envelope (§2) requires these fields;
the five evidence classes must remain distinct. A gold event's semantic
interval and a reviewer's judgment are not interchangeable, and a grade does
not by itself establish `VISUALLY_OBSERVED` or `EDITORIAL_INFERENCE`.

**Bounded fix:** define separate `event_assertion` and `judgment` records (or
embed typed assertion envelopes). Require `assertion_id`, `interval_id`,
evidence class/modality, producer/reviewer ref, coverage, uncertainty,
`assertion_status`, and review/adjudication refs. State which grade is an
editorial judgment and which factual event assertion it evaluates. Preserve
conflicts/supersession rather than overwriting records.

### 7. Intervals are not typed in the artifact schemas (high)

Lines 89 and 94 use semantic `[start,end)` and window bounds/targets, while
lines 126–136 describe time domains globally. No artifact field requires
`interval_id`, `source_revision_id`, stream index, time domain, origin,
endpoint semantics, time base/rate, mapping ref, precision, producer attempt,
or refinement eligibility from Canonical Contracts §4. `target` is also not
typed as seconds versus a time-base integer. This permits an implementation to
silently treat semantic seconds, technical windows, and source PTS as the same
coordinate domain.

**Bounded fix:** define a reusable typed interval object and use it for gold
events, technical windows, and sample targets. Require explicit domain and
endpoint semantics, source revision/stream, time base or rate, mapping ref,
precision, and coverage/status for every interval or failed mapping. Make
source-PTS/frame fields conditional on the corresponding typed domain.

### 8. Source/revision and relation provenance is incomplete (medium-high)

`source_manifest.json` (lines 77–80) names occurrence/revision/content IDs but
does not require occurrence custody/context, revision byte/probe evidence,
digest algorithm and byte count, or an immutable revision-to-occurrence link as
required by Canonical Contracts §1. “Relation group” is not a relation record:
it lacks relation ID, both revision/interval subjects, method, uncertainty,
review state, and policy/presentation separation. A group label could therefore
be mistaken for canonicalization or identity.

**Bounded fix:** specify occurrence, revision, and content subobjects with
their required fields and make relation groups references to explicit
non-canonical match/relation records. Preserve exact-byte, transformed,
partial-copy, and same-session relation type as an enum; state that none
changes inclusion, rank, or source custody without a separate policy decision.

### 9. Representation/vector/index identity is not an artifact interface (high)

Section 8 defines vector normalization and `space_id`, but the required artifact
list has no vector/representation artifact or index-build manifest. The
canonical contract requires `space_id` to capture model/weights or resolution
limit, processor, instructions, preprocessing, pooling, quantization/runtime,
dimension, dtype, normalization, metric, and config digest; and requires
`representation_id` to join revision, typed sampling manifest, space, attempt,
and digest (Canonical Contracts §6). Ranked candidates only say
“window/representation” and do not require representation, index-build, or
space references.

**Bounded fix:** define `space_descriptor`, `representation_record`, and
`index_build` schemas (they may be local sections of existing artifacts). Add
mandatory `representation_id`, `space_id`, and `index_build_id` to ranking and
run records, with exact membership/config/digest. Treat vectors and indexes as
rebuildable derived artifacts, never source identity.

### 10. Ranking and metrics lack complete projection lineage (medium-high)

Lines 99–105 do not require `run_id`, `attempt_id`, `query_id` (as distinct from
query text), `source_revision_id`, `representation_id`, `space_id`,
`index_build_id`, policy ref, or namespaced coverage/status. The canonical
contract says projections and metrics must be rebuildable from immutable inputs;
the current fields cannot distinguish two runs with equal query text/window
coordinates or explain which representation/index produced a score. `metrics`
also lacks explicit judgment/gold version and producer/input artifact refs.

**Bounded fix:** make ranking rows keyed by run/query/arm/candidate identity and
require all projection lineage IDs plus finite-score/error semantics. Make
metrics reference the exact ranked-candidate, judgment, query, split, policy,
and run artifacts and state the aggregation version and validity status.

### 11. Status namespaces and prerequisite status are inconsistent (medium)

The draft uses “stage statuses” (line 98), generic “coverage/status” (line 100),
and `BLOCKED_PREREQUISITE` (line 222), but does not identify their namespaces.
Canonical Contracts §3 permits `stage_status=BLOCKED` and
`benchmark_status=...`, but not an unqualified `BLOCKED_PREREQUISITE`. Generic
`status` fields invite provider/assertion/benchmark status substitution, which
the canonical contract explicitly forbids.

**Bounded fix:** namespace every status field (`stage_status`, `provider_status`,
`assertion_status`, `review_status`, `benchmark_status`, or a separately
defined `prerequisite_status`). Map missing prerequisites to a documented
benchmark/run outcome without adding an ungoverned status value. Define which
status is terminal and where partial coverage is retained.

### 12. Configuration and run identity do not define digests or immutability joins (medium)

Lines 60–63 say `config.json` is canonicalized but do not define canonical
serialization, `config_digest`, protocol/query/gold/policy version IDs, or the
derivation of `run_id`. The canonical run contract (§6) requires exact input
revisions, query/gold versions, policy decisions, profile/config digests,
runtime observations, attempts, and output digests; a list of “inputs” in the
run manifest does not establish these typed references.

**Bounded fix:** define digest algorithms and canonical serialization; make
`config_digest`, `protocol_version`, query/gold/split/policy IDs, and a separate
logical idempotency key mandatory run fields. Define `run_id` as an opaque
record ID, not a digest or path, and require immutable run-manifest references
to exact input/output IDs.

## Internal consistency notes

* The stated stage order is compatible with the Gate-0 scope, but `repeat` is
  described as running the frozen manifest without a stage-attempt/interface
  contract for whether it creates a new attempt, new run, or a repeatability
  projection (implementation spec lines 46–56, 171–176).
* `gate_decision.md` allows exactly four unqualified values (lines 106–107),
  while the canonical benchmark namespace uses the same values plus `PLANNED`
  and `VALID`. Define the markdown value as `benchmark_status` and state where
  `PLANNED`/`VALID` are recorded before the final decision.
* The draft correctly prohibits gold labels in rankings (lines 99–100, 209–211),
  but does not provide the label-version and artifact-reference fields needed
  to prove that separation after the fact.
* The draft correctly retains failures/omissions conceptually (lines 180–189),
  but no failure record schema links an omission to a target/window, attempt,
  reason namespace, retry, coverage denominator, or policy decision.

## Recommended bounded revision order

1. Add reusable definitions for artifact, record, stage attempt, typed interval,
   assertion, policy/discovery authorization, and status namespaces.
2. Convert the twelve artifact bullets into concrete schema tables with required
   fields, types, enums, null rules, cardinality, and cross-record references.
3. Add representation/space/index records and complete ranking/metrics lineage.
4. Add schema-test obligations for each cross-reference, digest scope,
   namespace, and forbidden projection (gold labels/provider artifacts).
5. Re-run the Cycle 2 review after these schema decisions; do not implement
   production code or process real media as part of the correction.

