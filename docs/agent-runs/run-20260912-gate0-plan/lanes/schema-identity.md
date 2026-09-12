# Gate-0 planning lane memo: artifact/schema/identity mapping

## Identity

- Run: `run-20260912-gate0-plan`
- Lane: `schema-identity`
- Assigned question: artifact/schema/identity implementation mapping
- Model/reasoning: `gpt-5.6-luna`, medium (this lane is a leaf; no delegation)
- Base SHA: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- Branch: `lane/schema-identity`
- Write mode: `REVIEW_ONLY`; only this lane memo is writable
- Authorization boundary: planning only; no production code, tests, fixtures,
  schemas, runtime artifacts, media processing, provider calls, or model
  downloads

## Read scope and evidence

Read the repository guidance and the governing planning/specification handoff:

- `AGENTS.md`
- `docs/INDEX.md`
- `docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md`
- `docs/implementation-spec-v1.1.md`
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
- `docs/architecture/CANONICAL_CONTRACTS.md`
- `docs/architecture/ASTRA_DECISION_REGISTER.md`
- `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`
- `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`

The implementation specification is still marked
`GATE0_SPEC_DRAFT — REVIEW REQUIRED; IMPLEMENTATION NOT APPROVED`. Therefore
the paths below are a bounded implementation-plan mapping for a later,
separately approved implementation task. They do not authorize creating any
of the listed files now.

## Findings

### 1. Persistence boundary is exactly 13 runtime artifacts

The normative result inventory is the 12-file Gate-0 experiment set from the
architecture contract plus the separate discovery authorization control file.
The count is closed: no fourteenth runtime artifact is permitted.

| # | Persisted file | Canonical owner | Primary logical records / responsibility | Identity and required joins |
|---:|---|---|---|---|
| 1 | `source_manifest.json` | inventory | occurrence, immutable revision/content identity, locator/probe evidence, inclusion/exclusion, relation-component membership, source-preservation state | `occurrence_id -> revision_id -> content_id`; revision carries discovery authorization; relations are owned here; per-record/whole-file digest |
| 2 | `discovery_authorizations.jsonl` | inventory/policy | pre-read authority, occurrence/locator scope, custody, purpose, expiry, permitted `DISCOVER/HASH/PROBE`, decision | discovery authorization ID is referenced by discovery attempt/revision; this authorization cannot permit embedding, cloud egress, or long-term derived storage |
| 3 | `policy_decisions.jsonl` | policy | revision scope, sensitivity/consent, purpose, allowed artifacts/provider/model, retention, expiry/revocation, limits, egress manifest digest, decision | `policy_decision_id` is revalidated for every non-discovery artifact, attempt, governed cache/projection read; decision must be effective at use |
| 4 | `split_manifest.json` | evaluation | frozen relation components, allocation, leakage result, split version | `relation_component_id`; frozen `relation_inventory_digest`; no component crosses development/evaluation splits |
| 5 | `queries.jsonl` | evaluation | unchanged query text, family, presence, split, query version/digest | `query_id`; query version/digest is joined into metrics and run identity; 32 evaluation plus 8 development queries are protocol cardinalities |
| 6 | `gold_events.jsonl` | labels | grade-0/1/2 semantic events, uncertainty, rationale, adjudication, label version, assertion envelope | `assertion_id`, `interval_id`, `query_id`, `revision_id`, reviewer; ranking must not read this artifact before ranking |
| 7 | `window_judgments.jsonl` | labels | blinded arm/window review, reviewer, grade, ambiguity, adjudication, assertion envelope | `judgment_id`, `assertion_id`, `query_id`, `window_id`, `arm_id`; one-reviewer result is exploratory only |
| 8 | `window_sample_manifest.jsonl` | sampling | target slot, typed window, exact rational half-second tick, selected PTS/frame, stream/time base, decoder result, duplicate/missing coverage | `target_id`, `window_id`, `interval_id`, `attempt_id`; target accounting must be conserved |
| 9 | `run_manifest.json` | run owner | frozen inputs/config/policies/thresholds, attempts, invocation summaries, stage transitions, artifact envelopes/digests, status projection, stop reason; canonical embedded attempt, invocation, space, and representation descriptors | `run_id`; idempotency key is run+stage+input digest+config digest; attempts are immutable; artifact envelope is owned here |
| 10 | `ranked_candidates.jsonl` | ranking | query/arm/window/representation, finite score, rank, total-order key, coverage/status | `candidate_id`, `query_id`, `representation_id`; joins revision/window/space indirectly through representation; must never carry or read gold labels |
| 11 | `runtime_and_failure_ledger.json` | operations | runtime/resources, failures/omissions/retries, target accounting, egress blocks, invalidation, rollback, permitted tombstones | `event_id`, `attempt_id`, affected artifact refs; planned = succeeded + failed + omitted + quarantined |
| 12 | `metrics.json` | evaluation | denominators, Hit@10, family results, paired difference, diagnostics, coverage, validity, benchmark status | query/gold/judgment/ranking/baseline digests; fixed population and denominator |
| 13 | `gate_decision.md` | gate owner | authority, reviewers, prerequisites, criteria, validity, exact gate outcome | `run_id`, metrics digest, threshold digest; decision exactly `PASS/FAIL/INVALID_PROTOCOL/NOT_RUN` |

`config.json` is explicitly a run-input/control file, not a derived artifact
and not part of the 13-file inventory. Schemas, fixtures, and validators are
test-only. No separate vector payload or index-build file is allowed in Gate 0;
space/representation descriptors, vector/index digests, and rebuild recipes
remain embedded in `run_manifest.json` and referenced by ranking records.

### 2. Ownership and non-duplication rules

The implementation must preserve one canonical owner for each logical record.
Other artifacts carry the opaque ID and, where the referenced artifact is
immutable, the referenced `payload_digest`; they do not duplicate the record as
an independently authoritative object.

- `source_manifest.json` owns source relations. `split_manifest.json` owns only
  allocation, using a frozen relation-inventory digest.
- `run_manifest.json` owns attempts and local invocation summaries, plus the
  file artifact envelopes and space/representation descriptors.
- `gold_events.jsonl` owns semantic typed intervals; technical windows and
  target intervals belong to `window_sample_manifest.jsonl`.
- Claim-bearing records own their assertion/evidence envelopes. An assertion is
  one claim with one typed subject, predicate/value/type, evidence class,
  producer, coverage, uncertainty, status, review/supersession, and
  replay/retention information.
- `runtime_and_failure_ledger.json` owns invalidation, rollback, tombstone,
  egress-block, and secret-scan/control-event records.
- Representations and indexes are rebuildable projections, not source identity
  and not universal truth.

This is the implementation consequence of decisions D05, D06, D08, D09, D10,
D17, and D29 in `ASTRA_DECISION_REGISTER.md`: paths, filenames, provider/UI
IDs, and match groups are locators or references, never replacements for
opaque identity records.

### 3. Identity, digest, and serialization contract

The future validator and artifact writer must implement the following without
introducing a storage-specific identity convention:

1. Opaque IDs are lowercase ASCII matching `[a-z0-9][a-z0-9_-]{0,127}`. The
   specified ID families are `occurrence_id`, `revision_id`, `content_id`,
   `relation_id`, `interval_id`, `window_id`, `space_id`,
   `representation_id`, `run_id`, `attempt_id`, `invocation_id`,
   `artifact_id`, `assertion_id`, `policy_decision_id`, and `tombstone_id`,
   with record-specific IDs such as `record_id`, `target_id`, `judgment_id`,
   `candidate_id`, `metric_id`, and `event_id` in the annex.
2. A path is a locator. A content digest proves byte equality only; it does
   not prove ownership, consent, lineage, or preferred/canonical source.
3. Digests are SHA-256 lowercase 64-hex strings. JSON is UTF-8 canonical JSON
   (RFC-8785-style: lexicographic keys, no insignificant whitespace, finite
   numbers). JSONL is one canonical object per LF-terminated line, ordered by
   `record_id` bytewise.
4. A JSONL record has `record_id`, `record_type`, `record_schema_version`,
   `record_digest`, and `payload`; `record_digest` hashes canonical payload
   with `record_digest` omitted. The file `payload_digest` hashes ordered
   canonical lines including LF bytes and excludes envelope fields and the
   `payload_digest` itself.
5. The artifact envelope is a canonical record owned by `run_manifest.json`,
   not a hidden header or sidecar. It contains `artifact_id`, `artifact_type`,
   `schema_version`, `digest_algorithm`, `payload_digest`,
   `producer_attempt_id`, `input_artifact_refs`, `policy_decision_id`,
   `retention_class`, `availability_status`, and `created_at`.
6. `gate_decision.md` is UTF-8 LF text with trailing whitespace removed; its
   digest covers exactly those bytes. Immutable foreign keys include both the
   opaque ID and referenced payload digest. Optional data is omitted; required
   unavailable observations use `NOT_OBSERVED`, not null-as-zero.

### 4. Status namespaces and legal projections

Status fields are namespaced; no generic `status` may collapse execution,
provider, assertion, review, benchmark, or artifact availability semantics.

| Namespace | Values from the contract | Mapping consequence |
|---|---|---|
| `stage_status` | `PLANNED`, `RUNNING`, `SUCCEEDED`, `PARTIAL`, `FAILED`, `CANCELLED`, `BLOCKED` | execution state of a stage/attempt; a terminal attempt records execution, not truth |
| `provider_status` | `SUCCESS`, `PARTIAL`, `FAILED`, `UNSUPPORTED`, `ESCALATED` | one invocation only; cannot imply stage success, assertion truth, or benchmark validity |
| `assertion_status` | `ACTIVE`, `UNCERTAIN`, `NOT_OBSERVED`, `SUPERSEDED` | availability/selection state of an assertion; `NOT_OBSERVED` is never an evidence class |
| `review_status` | `UNREVIEWED`, `ACCEPTED`, `REJECTED`, `AMBIGUOUS` | review of a named relation/assertion/use |
| `benchmark_status` | `PLANNED`, `VALID`, `INVALID_PROTOCOL`, `PASS`, `FAIL`, `NOT_RUN` | `PASS` requires valid protocol and named metric rule |
| `availability_status` | `AVAILABLE`, `QUARANTINED`, `CLEANUP_PENDING`, `CLEANED`, `TOMBSTONED` | complete-file artifact availability; quarantined enclosing artifacts cannot serve surviving rows |
| `coverage_status` | `PLANNED`, `SELECTED`, `FAILED`, `OMITTED`, `QUARANTINED`, `EMPTY` | every planned sampling target has exactly one classification |
| `pts_status` | `VALID`, `MISSING`, `NON_MONOTONE`, `DISCONTINUOUS`, `OUT_OF_RANGE`, `WRONG_STREAM`, `AMBIGUOUS` | malformed/ambiguous temporal observations remain visible and can invalidate protocol |
| `gate_decision` | `PASS`, `FAIL`, `INVALID_PROTOCOL`, `NOT_RUN` | exact decision namespace in `gate_decision.md` |

The annex also defines `failure_event_type` values
`FAILURE/RETRY/EGRESS_BLOCKED/INVALIDATION/ROLLBACK/TOMBSTONE/SECRET_SCAN`.
Gate-0 must not introduce `edit_qc_status` as a success dependency; that is a
later-gate namespace.

Decision precedence is normative: identity/policy/leakage/coverage or
invalidation failure -> `INVALID_PROTOCOL` (exit 30); missing prerequisite ->
`BLOCKED_PREREQUISITE`, `benchmark_status=NOT_RUN`, `gate_decision=NOT_RUN`
(exit 20); repeatability failure is handled before quality/resource failure;
quality/resource failure with complete accounting is valid negative evidence
(`benchmark_status=VALID`, `gate_decision=FAIL`, exit 10).

### 5. Exact future path mapping (plan recommendation, not current files)

The repository currently has no `src/gate0/`, `tests/gate0/`, or schema tree.
The specification mandates those top-level boundaries but does not mandate
individual module names. The following is the narrowest exact path mapping I
recommend the main plan adopt; it groups responsibilities without adding a
new product service or persistence layer.

#### Runtime modules under `src/gate0/`

| Future path | Exclusive responsibility | Canonical artifact/record ownership |
|---|---|---|
| `src/gate0/identity.py` | ID syntax, typed ID constructors/validation, immutable FK + digest references, source occurrence/revision/content identity invariants | shared identity rules; source IDs remain persisted by `source_manifest.json` |
| `src/gate0/canonical_json.py` | canonical JSON/JSONL/Markdown byte serialization and SHA-256 digest scopes | all 13 file digests; no artifact ownership itself |
| `src/gate0/status.py` | namespaced enum validation and legal status projection/precedence | run/gate/failure status fields; no generic status |
| `src/gate0/schemas.py` | load versioned test-time schema definitions/validator boundary, rejecting unknown fields and invalid FKs | validator only; does not create a 14th runtime artifact |
| `src/gate0/artifacts.py` | artifact envelope, atomic publication, payload digest/reference checks, availability transitions | envelope is canonical in `run_manifest.json`; file payloads remain their table owners |
| `src/gate0/provenance.py` | assertion/interval/attempt/invocation/space/representation envelope validation and lineage traversal | embedded records in their normative owners |
| `src/gate0/policy.py` | discovery authorization vs effective policy decision, use-time revalidation, retention/egress decision checks | `discovery_authorizations.jsonl`, `policy_decisions.jsonl`; policy events in failure ledger |
| `src/gate0/manifest_io.py` | read/write/atomic stage publication for the 13 files and control config; enforce owner/file cardinality | all artifacts as an I/O boundary, not a new store |
| `src/gate0/joins.py` | FK graph checks, digest-paired references, relation-component split closure, target/metric/gate joins | cross-file integrity; no duplicate canonical records |
| `src/gate0/failure_ledger.py` | failure/control event, invalidation, rollback, tombstone, retry and accounting transitions | `runtime_and_failure_ledger.json` |

These names are implementation-plan seams, not an architectural claim that a
particular language/package or database is required. If the main plan chooses
different names, it should preserve the same exclusive responsibility and
exact path ownership rather than add an alternate identity model.

#### Future schemas and fixtures

The spec requires machine-readable schemas or an equivalently precise validator
for all 13 files and says schemas/fixtures are test-only. To make the later
plan executable without putting schemas into the runtime artifact directory,
use these exact test-owned paths:

- `tests/gate0/schemas/` — versioned definitions for the 13 artifact envelopes,
  JSON/JSONL payload records, Markdown decision bytes, ID syntax, status
  namespaces, typed intervals, FKs, digests, and unknown-field rejection.
- `tests/gate0/schemas/artifacts.v1.json` — one versioned index/catalog of the
  13 file schemas (or the equivalent validator registry if the test framework
  cannot use JSON Schema directly).
- `tests/gate0/fixtures/` — catalog IDs mandated by the spec:
  `cfr_4s`, `vfr_nonunit`, `vfr_negative`, `duplicate_pts`, `missing_pts`, and
  `tie_oracle`; each fixture records PTS/time-base sequence, expected selected
  rows, expected coverage/failure, generation/hash method.
- `tests/gate0/fixtures/artifact_identity/` — synthetic JSON/JSONL/Markdown
  payloads for canonical serialization, per-record/file digest scopes, FK
  joins, artifact ownership, availability transitions, and status projections.
- `tests/gate0/fixtures/manifest_cases/` — minimal 13-file bundles for valid,
  unknown-field, missing-FK, changed-digest, duplicate-owner, and forbidden
  fourteenth-artifact cases.

The subdirectories are plan-level organization only. No fixture or schema is
created by this lane, and no real media is needed for identity/schema tests.

#### Future tests under `tests/gate0/`

| Future path | Test-first obligation |
|---|---|
| `tests/gate0/test_identity.py` | ID grammar, path-vs-identity, content-digest semantics, immutable FK + payload digest references |
| `tests/gate0/test_canonical_serialization.py` | canonical key order, finite-number rule, LF ordering, record/file/Markdown digest byte scopes |
| `tests/gate0/test_artifact_inventory.py` | exact 13-file inventory, one owner per logical record, no separate vector/index artifact, config outside inventory |
| `tests/gate0/test_schema_validation.py` | all 13 schemas, required/optional/nullability matrix, unknown-field rejection, enum namespaces, typed intervals |
| `tests/gate0/test_joins_and_lineage.py` | occurrence/revision/content, policy, relation/split, query/gold/judgment, sample/representation/ranking, metric/gate joins |
| `tests/gate0/test_status_projection.py` | namespaced statuses and invalid-protocol / blocked-prerequisite / quality-failure precedence |
| `tests/gate0/test_policy_artifact_lifecycle.py` | discovery-only boundary, effective policy at use, invalidation/quarantine/cleanup/tombstone transitions, no read from quarantined files |
| `tests/gate0/test_retry_repeatability.py` | immutable attempts, idempotency key, retry-of linkage, unchanged terminal digest reuse, changed digest new run |
| `tests/gate0/test_secret_egress_boundaries.py` | no-network/provider sentinel, egress-block event shape, secret redaction, prohibited later-gate artifact checks |

The exact test path names above are recommendations for the implementation
plan, not existing repository contracts. They must remain test-only and must
not be added during this planning lane.

### 6. Required cross-artifact join graph

The later implementation plan should make this graph explicit in its task
order and validator tests:

```text
discovery_authorization
  -> occurrence -> revision -> content/probe/stream
  -> effective policy_decision
  -> relation -> relation_component -> split allocation

query_version -> query
revision + typed semantic interval -> gold assertion/event
revision + technical window -> sample targets -> representation/space
run -> attempt -> invocation -> output artifact envelope
query + representation -> ranked candidate
query/gold/judgment/ranking/baseline digests -> metric
run + metric/threshold/policy/reviewer evidence -> gate decision
attempt/artifact -> failure/control event -> availability/tombstone projection
```

Identity-bearing fields must be validated at every edge. For example, ranking
cannot join only by a path or filename; metrics cannot use a ranking with a
different query/gold/judgment digest; a split cannot use a mutable relation
inventory; and a policy change cannot silently reuse a governed cached
projection.

### 7. Scope limits and unresolved items

- Runtime schemas, fixtures, decoder behavior, embedding feasibility, egress
  enforcement, retention cleanup, rollback, invalidation, and repeatability
  remain `NOT_OBSERVED` at planning time. The memo records obligations, not
  observed implementation behavior.
- The specification deliberately leaves physical serialization library,
  language package, artifact-store implementation, and exact CLI package path
  open. Selecting one is a later implementation decision; it must not create a
  new Gate-0 service or provider dependency.
- The exact artifact directory layout below the future output root is not fixed
  by the contracts. The plan should define it once, keep it separate from
  source media, and ensure exactly the 13 named files are persisted as the
  result inventory.
- The exact representation/index projection format is intentionally not a
  separate Gate-0 artifact. Any plan step that proposes a vector file, index
  database, sidecar envelope, or event log must be rejected or re-expressed as
  embedded `run_manifest.json` descriptors/digests and ranked-candidate refs.
- `AUDIO_OBSERVED` remains an approved evidence class globally but audio/ASR is
  out of Gate-0 scope; its presence in a generic validator must not authorize
  an audio stage.

## Verification performed in this lane

Read-only checks completed:

```text
git status --short --branch
git rev-parse HEAD
git fetch --prune origin
git rev-parse origin/main
git rev-list --left-right --count HEAD...origin/main
find src scripts tests schemas docs/agent-runs -maxdepth 3 -type f -print
rg -n "src/gate0|tests/gate0|exactly 13|no fourteenth|artifact envelope|payload_digest|status namespaces" docs/implementation-spec-v1.1.md docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md
```

Observed repository state at the lane base:

- lane worktree was clean before this memo;
- `HEAD` was `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`;
- no `src/gate0/`, `tests/gate0/`, or `schemas/` implementation tree exists;
- only `src/README.md` and repository scripts exist under the current source/
  script footprint;
- no production code, test, fixture, schema, runtime artifact, or media was
  created.

## Recommended plan disposition

`INTEGRATE` the artifact/identity mapping as a bounded planning section in the
canonical implementation plan, subject to main-agent review. Preserve the
normative 13-file inventory, owner boundaries, status namespaces, digest
scopes, and no-fourteenth-artifact rule exactly. Treat the individual future
module/schema/test paths in Section 5 as explicit plan recommendations rather
than claiming they are already repository-approved architecture.

## Final verdict

The approved Gate-0 specification is sufficiently specific to plan artifact,
identity, digest, status, and join work without a new architecture decision,
provided the implementation plan keeps schemas/fixtures test-only, embeds
attempt/invocation/space/representation/envelope records under their canonical
owners, and rejects any additional runtime persistence surface. Runtime
behavior remains `NOT_OBSERVED` and implementation remains unauthorized.

