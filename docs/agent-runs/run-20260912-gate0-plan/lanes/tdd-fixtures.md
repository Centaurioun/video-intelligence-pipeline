# Gate-0 planning lane: TDD, fixtures, oracles, and failure accounting

## Lane identity and authority

- Run/lane: `run-20260912-gate0-plan/tdd-fixtures`
- Assigned question: TDD RED->GREEN->REFACTOR sequencing; synthetic media
  fixtures/oracles; test paths; failure injection; coverage/accounting;
  repeatability and invalidation checks.
- Model/reasoning: `gpt-5.6-luna`, medium (explicit repository policy).
- Base SHA: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- Branch: `agent/run-20260912-gate0-plan-tdd-fixtures`
- Write mode: `REVIEW_ONLY`; this memo is the only lane-owned artifact.
- Authorization: planning only. No production implementation, tests, fixtures,
  schemas, runtime artifacts, media processing, model/provider activity, or
  Gate-0 expansion was performed.

## Evidence inspected

The recommendations below are derived from the following current authorities:

- `AGENTS.md`: planning-only boundary; Gate-0 local-only scope; typed evidence
  classes/time domains; source immutability; no fabricated timestamps; durable
  provenance; lane isolation and compact handoff requirements.
- `docs/INDEX.md`: current reading order and the distinction between current
  contracts and historical design evidence.
- `docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md`: exact planning
  obligations, including test-first sequencing, synthetic fixtures, failure/
  retry/rollback/repeatability checks, and no runtime execution.
- `docs/implementation-spec-v1.1.md`: Sections 1-9, especially the 13-file
  persistence model, exact rational 2-FPS mapping, target conservation,
  ranking/replay projections, invalidation/rollback state machine, fixture
  catalog, schema rules, and CLI matrix.
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`: narrow retrieval
  hypothesis, source-disjoint evaluation, frozen denominators, local-only
  operation, and promotion limits.
- `docs/architecture/CANONICAL_CONTRACTS.md`: identity/provenance graph,
  evidence classes, status namespaces, typed intervals, policy revalidation,
  and rebuildable projections.
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`: normalization into exactly
  13 persisted files and explicit fixture/schema/CLI/injectable-seam
  obligations; runtime results remain `NOT_OBSERVED`.
- `docs/audits/LUNA_GATE0_SIX_CYCLE_LEDGER.md` and
  `docs/audits/luna-review/cycle3-temporal.md`, `cycle4-validity.md`,
  `cycle5-security.md`, `cycle6-testability.md`: prior review findings that
  were incorporated into the current spec and identify the remaining future
  implementation test surface.

No runtime stack, decoder behavior, schema validator, fixture set, or verifier
result is present in the inspected base. Such results are `NOT_OBSERVED`.

## Findings and implementation-planning recommendations

### 1. Keep the test surface separated by contract, not by one end-to-end test

After explicit implementation approval, keep all future test-only material under
`tests/gate0/`; keep runtime artifacts out of that tree and keep the 13-file
result inventory separate from test fixtures. The following path ownership is a
bounded recommendation for the later implementation plan:

| Path | Responsibility | Required oracle boundary |
| --- | --- | --- |
| `tests/gate0/fixtures/README.md` | Versioned fixture catalog and generation/check-in policy | Fixture IDs, tool generation version, stream time base, PTS sequence, expected rows/failures, and hash where checked in |
| `tests/gate0/fixtures/catalog.json` | Machine-readable catalog index | Stable lowercase IDs and schema/version/hash references; no runtime artifact payload |
| `tests/gate0/fixtures/golden/*.json` | Expected schedule, selected frame, coverage, ranking, label, and lifecycle projections | Canonical JSON values produced independently of implementation helpers |
| `tests/gate0/fixtures/media/*` | Only tiny synthetic media-backed adapter-smoke inputs, if needed | Checked-in hash, generation recipe, and no protected/real media |
| `tests/gate0/fakes/` | Injectable decoder/clock/vector/filesystem/policy/egress seams | Deterministic call traces and controlled failure injection |
| `tests/gate0/test_sampling.py` | Window grid, rational target schedule, PTS selection, VFR and dedup | Exact golden target rows; no floating-point boundary oracle |
| `tests/gate0/test_ranking.py` | Token floor, vector normalization, cosine, total tie key | Exact candidate order and finite-score policy |
| `tests/gate0/test_schemas.py` | All 13 artifact validators and cross-file joins | Valid/negative records, namespaces, digest scope, unknown-field rejection |
| `tests/gate0/test_labels_and_metrics.py` | Freeze/blinding, gold matching, fixed denominators, family metrics | Query-level binary indicators and invalid-label transitions |
| `tests/gate0/test_cli_lifecycle.py` | Legal/illegal stage order and exit/event projections | Table-driven state/error matrix; atomic terminal state |
| `tests/gate0/test_failures_and_policy.py` | Retry, policy, egress, secret-redaction, rollback, retention, invalidation | Fail-closed statuses and ledger conservation |
| `tests/gate0/test_repeatability.py` | Full replay and frozen-index query replay | First identity-bearing difference blocks pass; runtime observations excluded |
| `tests/gate0/test_verifier_contract.py` | Narrow Gate-0 verifier entrypoint | No network/provider call, no prohibited artifact/source creation, fixture/hash integrity |

These are proposed future paths, not files to create in this planning lane.
The implementation plan should not silently select a framework or add a
dependency until repository implementation approval establishes that choice.

### 2. Fixture catalog and exact synthetic oracles

The spec names the required stable IDs in `implementation-spec-v1.1.md:400-404`:
`cfr_4s`, `vfr_nonunit`, `vfr_negative`, `duplicate_pts`, `missing_pts`, and
`tie_oracle`. The later catalog should make each fixture self-describing and
versioned. Each entry needs:

1. fixture ID, catalog/schema version, generation method, codec/container, and
   generator/tool version;
2. exact stream index, rational time base, normalized origin, duration, and
   ordered raw PTS/decoded-ordinal/source-frame identities;
3. target schedule for every complete 4-second window (`tick=0..7`, exact
   half-second rational offsets), including start inclusion and end exclusion;
4. expected selected PTS/frame, duplicate reason, `pts_status`,
   `coverage_status`, and named failure for every target; and
5. generation/check-in mode plus SHA-256 when a tiny media file is checked in.

Use two oracle tiers:

- Pure fake-decoder vectors are authoritative for exact mapping. They should
  exercise first qualifying presentation-ordered frame satisfying
  `target <= PTS < end`, equal-PTS decoder-ordinal tie breaking, negative or
  non-monotone/discontinuous/missing/out-of-range PTS, wrong-stream input,
  and adjacent-window/end-boundary cases.
- At least one tiny media-backed fixture is an adapter-wiring smoke test only.
  It must not become the authority for exact VFR semantics because host decoder
  behavior is a runtime variable. Its generated bytes and hash are recorded;
  it is never real archive media.

The golden files should be hand-reviewed or generated by a deliberately
independent reference function, then checked into the test tree only after
implementation approval. Do not derive expected values by calling the same
production function under test. Include golden vectors for metadata token
normalization/Jaccard, zero/non-finite vectors, cosine ties, total ranking
collisions, and canonical JSON/JSONL digest scope.

### 3. TDD order: RED -> GREEN -> REFACTOR

Every behavior-changing implementation task in the primary plan should use the
same three-phase loop. Each task must end with a focused test command and a
small checkpoint commit; the following sequence is the recommended dependency
order.

#### Task A — deterministic primitives and fixture catalog

- **RED:** add tests for exact rational schedule cardinality, half-open
  endpoint behavior, ID/bytewise tie ordering, canonical finite-value policy,
  and catalog/golden hash validation. Run the smallest selected tests and
  record the expected failure (missing primitive/validator or wrong result).
- **GREEN:** implement only the pure schedule, interval, canonicalization, and
  fixture-catalog helpers needed by those tests. No decoder, model, filesystem,
  or network dependency belongs here.
- **REFACTOR:** remove duplicated oracle setup, make rational types and tie keys
  explicit, and rerun the entire primitive/ranking subset plus lint/type checks
  selected by the approved stack.

#### Task B — sampling and PTS/coverage accounting

- **RED:** parameterize `cfr_4s`, `vfr_nonunit`, `vfr_negative`,
  `duplicate_pts`, and `missing_pts`; assert every target row and exact named
  status. Add the conservation failure test for an unplanned or multiply
  classified target.
- **GREEN:** implement the injected decoder/PTS adapter and sampling projection
  with one row per target, preserving raw/normalized PTS, stream/time base,
  decoder ordinal, and duplicate/missing reasons.
- **REFACTOR:** separate schedule generation, candidate selection, and target
  ledger projection; ensure no `seconds * FPS` path exists; rerun all fixture
  parameterizations and the media-backed smoke test.

#### Task C — vectors, metadata floor, and deterministic ranking

- **RED:** add pure tests for unchanged-query-plus-basename tokenization,
  empty-token behavior, normalized vector averaging, zero/non-finite rows,
  cosine ordering, and a total tie key with collision rejection.
- **GREEN:** implement deterministic local scoring against fake vectors and
  metadata only. The test path must never require a model download or network.
- **REFACTOR:** isolate score calculation from rank projection, freeze dtype/
  accumulation behavior through the approved runtime contract, and verify that
  gold/judgment paths are not accepted as rank inputs.

#### Task D — schemas, joins, labels, and metrics

- **RED:** table-drive one valid and one negative record for every required
  schema invariant: missing/invalid IDs, wrong status namespace, null-as-zero,
  unbound time base, closed interval, bad digest, unknown field, broken FK,
  ranking row with `gold_accessed=true`, and provider/cloud artifact fields.
  Add fixed 24-query denominator and grade-2 interval-match vectors, including
  no-grade-2, duplicate relation, reviewer disagreement, and changed-label
  version cases.
- **GREEN:** implement validators and metric projection with the exact current
  normative matrix; keep `gold_events.jsonl` authoritative and judgments as
  post-ranking audit.
- **REFACTOR:** centralize enum/ID/digest definitions, make error class/path
  stable for test assertions, and run all schema/metric tests without the
  command-line or media adapters.

#### Task E — CLI state machine and durable attempt semantics

- **RED:** table-drive missing option, illegal predecessor, repeated terminal
  stage with same digest, changed input/config/policy, interrupted stage,
  one unchanged transient I/O retry, second failure, and read-only `repeat`.
  Assert exit classes 20/30/40 as specified, durable event shape, no partial
  publication, and immutable prior attempts.
- **GREEN:** implement the minimal stage transition/idempotency projection
  over fake filesystem/artifact-store and clock seams. `stdout` remains the
  human summary; machine-readable failure/control event is on `stderr`.
- **REFACTOR:** separate command parsing, transition validation, attempt
  persistence, and output formatting; rerun the complete lifecycle matrix in a
  fresh temporary store.

#### Task F — policy, egress, retry, rollback, retention, invalidation

- **RED:** inject unknown/expired/revoked policy, digest mismatch, forbidden
  network/DNS/proxy attempt, secret-like diagnostic, filesystem failure,
  cleanup failure, and repeated rollback. Assert fail-closed decision, no
  payload retention for egress, redaction/scan failure, sealed failed attempt,
  target conservation, and idempotent transition sequence.
- **GREEN:** implement policy revalidation at stage boundaries and projection
  reads, the injected egress guard, failure ledger events, dependent-artifact
  invalidation, and `AVAILABLE -> QUARANTINED -> CLEANUP_PENDING ->
  CLEANED|TOMBSTONED` transitions.
- **REFACTOR:** make event membership digests and idempotency keys pure helpers,
  centralize dependency closure, and test that a quarantined enclosing artifact
  cannot serve a surviving record. Source bytes remain untouched.

#### Task G — repeatability and narrow verifier

- **RED:** run two fresh-process simulations for full-pipeline replay and two
  frozen-index query replays. Change only runtime metadata, then separately
  change a source/config/model/threshold digest. Assert exact identity/coverage
  projections for the first case, and new-run/block behavior for the second;
  any first identity difference blocks `PASS`.
- **GREEN:** implement canonical repeatability projections and verifier checks
  for fixture hashes, schemas, stage matrix, no-network/provider sentinel,
  secret scan, prohibited artifacts, and source preservation.
- **REFACTOR:** keep runtime/host/RSS/thermal/timing observations outside the
  identity digest, represent missing thermal data as `NOT_OBSERVED`, report the
  first differing identity-bearing record, and rerun the full planned suite.

The plan should use the repository's actual approved test command once the
implementation stack is chosen. These commands are intentionally expressed as
test scopes rather than executable commands here because no test stack exists
in the base and this lane may not create one.

### 4. Failure injection and status/accounting invariants

Use injected seams rather than host conditions. The minimum fake interfaces are
decoder/PTS iteration, clock, deterministic embedding vectors, filesystem and
artifact store, policy decision, and egress/network guard, as required by
`implementation-spec-v1.1.md:252-264`. Each fake must expose an auditable call
trace and a deterministic failure plan keyed by operation/attempt.

Required injected cases and expected outcomes:

| Injection | Expected observable result |
| --- | --- |
| decoder returns missing/non-monotone/out-of-range/wrong-stream PTS | target row retained; named `pts_status`/`coverage_status`; no invented timestamp |
| duplicate PTS or repeated source frame | one row per target; duplicate reason; aggregation policy remains explicit |
| filesystem fails once with unchanged transient I/O | exactly one new attempt with `retry_of`; original sealed; no source mutation |
| filesystem fails twice or cleanup fails | operational failure or `CLEANUP_PENDING`; no falsely complete artifact |
| policy unknown/expired/revoked or source digest changes | fail closed; dependent artifacts quarantined/invalidation event; rebuild blocked |
| egress/DNS/proxy attempt | `EGRESS_BLOCKED` event with destination/protocol/attempted bytes/decision/outcome and no payload |
| secret appears in config/exception/ffprobe/locator/log | redaction/scan fails closed; secret not copied into artifact/log/commit |
| interruption after partial stage write | `PARTIAL`, sealed failure/control event, atomic publication absent, resumable new attempt |
| repeated rollback request | same idempotent outcome/event identity; no source restoration or in-place resurrection |

The target ledger must enforce the normative conservation equation for every
attempt and run:

`planned = succeeded + failed + omitted + quarantined`

The four terminal sets are disjoint, every target has exactly one terminal
disposition, and any unplanned or multiply classified target is
`INVALID_PROTOCOL`. A truncated final tail is an explicit `OMITTED` coverage
case under the chosen profile, not silent deletion. Failed and empty rankings
remain status-bearing projections; they are not recoded as absent queries.

### 5. Repeatability and invalidation acceptance gates

The future implementation plan should distinguish these two replay tests:

1. **Full-pipeline replay:** fresh process, same frozen source/query/gold/split,
   policy, profile, model/processor/runtime identity, deterministic settings,
   and tool digests. Compare sample mapping, frame identity/PTS, vector hashes
   or canonical values, complete candidate identity/order, finite scores,
   coverage/failure ledger, and primary/secondary metrics.
2. **Frozen-index query replay:** same frozen representation/index, fresh query
   process, repeated ranking/query projection. Compare complete ranked output,
   not only top ten, plus coverage and metrics.

Runtime time, host, RSS, thermal, and timing observations may differ and remain
   outside the identity projection; absent thermal data is `NOT_OBSERVED`.
   Source/config/policy/model/threshold/query/gold changes must either start a
   new run or block reuse; they never mutate an earlier run. A changed tool or
   runtime that affects identity is a new protocol/run version, not an allowed
   in-run exception.

In the invalidation test, build a minimal dependency chain:
`revision/policy -> source manifest -> sample targets -> representation/vector
-> ranking -> metrics/gate decision`, with cache/projection reads included.
Invalidate the source or policy, assert complete artifact-level quarantine and
closed sorted membership digest, deny reads from quarantined artifacts, then
exercise rollback/cleanup/tombstone transitions. Verify that a new authorized
revision/run is required before rebuild and that the source fixture remains
byte-identical.

### 6. Stop conditions and non-goals

The future implementation plan should stop the test task and record
`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` (or the applicable execution blocker)
if it needs a new architecture decision, a provider/cloud dependency, real
media, model downloads, ASR/VDF/editing/rendering/UI/scheduler infrastructure,
or any fourth Gate-0 runtime artifact. It should report runtime fixture,
decoder, egress, retention, invalidation, and repeatability pass/fail as
`NOT_OBSERVED` until explicit implementation approval and actual execution.

## Commands/checks run in this lane

- `git fetch --prune origin`; local `main` and `origin/main` both resolved to
  `84dfb6c37bcc25a5e20a022c3b30af0771fa6311` before the lane was created.
- Created isolated worktree/branch at that exact base; no pre-existing
  untracked files from the original checkout were copied or modified.
- Read-only targeted searches and line-numbered reads covered the authorities
  listed above. No media, provider, model, network, test, or runtime command
  was run.
- No production/test/fixture/schema/runtime files were created by this lane.

## Unresolved / `NOT_OBSERVED`

- No approved implementation language/test runner or dependency set exists in
  the base; later planning must select one without widening Gate 0.
- No decoder/FFmpeg behavior, tiny media hash, schema validator, CLI process,
  network deny mechanism, secret scanner, retention cleanup, rollback,
  invalidation, or repeatability result has been executed.
- No runtime fixture catalog or oracle is authoritative yet; the paths and IDs
  above are future implementation-plan recommendations constrained by the
  current spec.

## Final verdict

The approved Gate-0 specification supports a bounded TDD plan if the primary
plan makes the pure rational/coverage/ranking oracles precede adapters and CLI,
uses injected seams for every failure path, enforces target and artifact
conservation, and treats both replay levels and policy invalidation as hard
identity checks. The implementation plan must not claim these tests have run;
all runtime evidence remains `NOT_OBSERVED` pending separate approval.

