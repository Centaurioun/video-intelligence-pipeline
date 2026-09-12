# Cycle 6 Testability and Implementability Review

**Reviewer lane:** test automation / implementation handoff  
**Scope:** `docs/implementation-spec-v1.1.md` only  
**Review posture:** documentation-only; no production code, real media, model, or provider was executed  
**Date:** 2026-09-12

## Verdict

**GATE0_SPEC_NEEDS_WORK (targeted specification clarifications).**

The draft is minimal in runtime scope and names the right high-risk test
families. A later implementer can build the broad shape without reopening the
architecture. It is not yet a test-complete handoff, however: the synthetic
fixtures, schema assertions, CLI state machine, and verifier regression
surface are described as obligations but not as executable contracts. These
gaps are small and local to the specification; they do not require adding
Gate-1 infrastructure or changing the Gate-0 hypothesis.

## What is already implementable

- The module/test boundary and the prohibited production scope are clear.
- The stage names and nominal order are explicit, including `repeat` as a
  post-run operation.
- The 4-second half-open windows and 2 FPS targets (`0.0, 0.5, ...`) give a
  stable basis for exact schedule tests.
- PTS/time-base capture, first-frame-at-or-after selection, duplicate reasons,
  and coverage failures identify the important VFR failure modes.
- The rank tie key is sufficiently concrete to support a pure-function oracle.
- The required artifact list, no-gold-in-ranking rule, frozen thresholds,
  retry limit, source preservation, and no-network requirement are useful
  integration-test targets.

## Findings requiring specification clarification

### 1. Synthetic fixtures need a versioned catalog and expected outputs — High

Section 12 lists CFR/VFR, duplicate-frame, missing-timestamp, and non-unit
time-base cases, but does not define fixture IDs, construction method, or
expected records. A fresh implementation would otherwise depend on whatever
FFmpeg/container behavior happens to be available on the developer machine.

Add a small fixture catalog (for example, `tests/gate0/fixtures/README.md` or
an equivalent normative table) with, for each fixture:

- stable fixture ID and intended codec/container/tool-generation version;
- stream time base, PTS sequence, duration, and whether frames are duplicated;
- expected target schedule and selected PTS/frame for each target;
- expected coverage/failure reason for ambiguous or missing mappings;
- whether the fixture is generated at test time or checked in as a tiny
  synthetic asset, with a hash if checked in.

The tests should use a fake decoder/PTS provider for exact mapping oracles and
at least one media-backed smoke fixture for adapter wiring. This keeps the
semantic contract testable when a particular decoder binary is unavailable.

### 2. Artifact schemas are field inventories, not executable schemas — High

Section 5 names fields but does not specify required/optional status, JSON
types, enum namespaces, null policy, ID syntax, timestamp encoding, or whether
unknown fields are rejected. “Creation time” and “content SHA-256” also need
canonical field names and formats. JSONL canonicalization and digest scope are
not defined sufficiently to make byte-level fixtures reproducible.

Add versioned, machine-readable schema definitions (or an explicit equivalent)
for all twelve artifacts, including:

- required fields and type/format constraints;
- `stage_status`, `provider_status`, `assertion_status`, `review_status`, and
  `benchmark_status` namespaces from the canonical contracts;
- half-open interval representation and time-domain/time-base requirements;
- whether unknown fields are rejected or tolerated;
- canonical serialization and per-record versus whole-file digest scope;
- cross-artifact references and the rule that rankings cannot contain gold
  labels.

At minimum, schema tests should validate one valid fixture and one negative
fixture per invariant. Without this, “schema tests reject ...” in Section 12
cannot be implemented as a stable regression contract.

### 3. CLI stage/state semantics and error surface are underspecified — High

The command list and legal order are clear, but the implementation handoff
does not define the invocation shape or observable state machine. Tests need to
know where a run manifest lives, how `run_id` and attempt IDs are supplied, how
the command identifies the current run, and what happens when a stage is
repeated, skipped, interrupted, or called with changed inputs.

Define a minimal CLI contract for:

- required options (`run`, config, input/output root, and explicit run ID or
  creation rule);
- exit-code classes for usage error, illegal order, invalid protocol,
  prerequisite block, quality failure, and successful partial execution;
- atomic stage completion/state transitions and the durable failure record;
- idempotent rerun behavior and the exact changed-input digest comparison;
- whether `repeat` is read-only and how it locates the frozen manifest;
- stdout/stderr machine-readable versus human-readable output.

Then add a table-driven CLI test matrix for legal order, every illegal edge,
same-input rerun, changed-config rerun, transient retry, and preserved failure.

### 4. Deterministic oracle boundaries need to be explicit — Medium

The schedule and tie order are good pure-function candidates, but the draft
does not say which values are exact integers/decimals and which are subject to
floating-point tolerance. It also does not define behavior for equal PTS,
negative/overflow timestamps, NaN/Inf scores before serialization, or stable
ordering when two rows share all stated tie fields.

State that target positions and window endpoints are represented in an exact
integer time-base (or a specified rational), that score comparisons use a
declared finite-value policy, and that the tie key is total even for malformed
or duplicate IDs. Provide golden vectors for schedule generation, first-frame
selection, cosine ties, zero/non-finite vectors, and metadata empty-token
cases. These should be pure tests independent of model inference.

### 5. Model/decoder seams are named but not dependency-injectable — Medium

The module names imply seams, but the spec does not require interfaces for the
decoder, clock/PTS source, embedding arm, policy checker, filesystem, or
network guard. As written, tests could accidentally load a real model or rely
on host FFmpeg/network state, undermining the local-only and deterministic
claims.

Require adapters with injectable fakes for at least decoder/PTS iteration,
embedding vectors, filesystem/artifact store, policy decision, and egress
attempt. The semantic-arm smoke test can use a deterministic tiny fake vector
producer; a real offline model remains a separate preflight integration test
and must never be needed for schema, ranking, CLI, or repeatability tests.

### 6. Human-label and blinding checks need fixture data, not only prose — Medium

The draft correctly keeps labels out of ranking, but automated tests need
small hand-authored gold/judgment fixtures that demonstrate reviewer
disagreement, adjudication, ambiguous intervals, and blinded top-ten union.
Define the minimum valid/invalid records and expected adjudication/metric
behavior, including the “new positive or mistaken absent label invalidates the
held-out label version” path. Otherwise this important validity rule will be
tested only by implementation-specific assumptions.

### 7. Repeatability and resource-ledger assertions need normalization rules — Medium

“Identical ... top-ten order” is a strong oracle, but the draft does not
distinguish expected deterministic identity from permitted runtime metadata
drift. Tests should compare a canonical identity/coverage projection and
primary metrics exactly, while allowing run time, host, RSS, and thermal
observations to differ within their declared measurement semantics. Specify
which ledger fields are excluded from the repeatability digest and how a
missing thermal observation is represented (`NOT_OBSERVED`, not null-as-zero).

## Minimal regression matrix for the later implementation

| Area | Representative test cases | Deterministic oracle / required result |
|---|---|---|
| Fixture/time mapping | CFR; VFR; non-unit time base; target exactly on/between PTS; duplicate decoded frame; missing/ambiguous PTS | Exact selected PTS/frame, dedup reason, or named coverage failure |
| Windows/schedule | 4.0-second endpoint; final target at 3.5; target at 4.0 excluded; adjacent windows | Exact half-open intervals and target list; no overlap or endpoint leakage |
| Ranking | cosine tie; equal source/window keys; NaN/Inf/zero vector; empty metadata tokens | Exact total order; failed rows handled per stated policy; no silent NaN serialization |
| Schemas | Missing IDs/digests; wrong status namespace; unbound time base; closed interval; ranking row with gold; provider/cloud artifact | Schema rejection with stable error class/path; valid fixture accepted |
| Split/labels | Same relation group across splits; reviewer disagreement; adjudication; altered gold version; absent query | Block/invalid protocol or expected metric/label-version transition |
| CLI lifecycle | Legal chain; each illegal predecessor; duplicate stage; changed config/input; interrupted stage; repeat | Stable exit class; immutable prior run; failure and attempt retained |
| Policy/identity | Unknown/expired/revoked policy; source digest mismatch; attempted egress; cache after expiry | Fail closed; no derived artifact; decision/failure ledger retained |
| Retry/rollback | One transient local I/O retry; second failure; quality failure; cleanup | At most one unchanged retry; attempts preserved; source untouched; tombstone/retention rule honored |
| Repeatability | Two frozen runs; changed runtime metadata only; changed threshold/model/config | Identity/coverage/hits/order exact when inputs frozen; changed digest starts new run or blocks |
| Security/verifier | Secret-like config/log; network call sentinel; production source creation; forbidden provider/cloud field | Scan/guard fails closed; no network/provider call; no `src/` or later-gate artifact |

The matrix should be a handoff requirement, not a claim that these tests have
already run. The current repository has no Gate-0 implementation or test
stack, so runtime pass/fail results remain `NOT_OBSERVED`.

## Verifier regression recommendation

The workspace verifier currently protects architecture-document lifecycle and
repository hygiene, not the future Gate-0 contract. After implementation is
approved, add a separate, narrowly scoped Gate-0 verifier/test entrypoint (or
an explicitly versioned extension) that checks:

1. schema fixtures and negative cases;
2. fixture catalog hashes and expected schedule/tie vectors;
3. CLI no-network/provider sentinel and stage-order matrix;
4. no production-source or prohibited dependency additions;
5. secret/egress scans and source-preservation checks; and
6. repeatability projection and report-integrity checks.

Do not make the current documentation verifier pretend to validate runtime
behavior before code exists. Until that entrypoint exists, report these checks
as planned/`NOT_OBSERVED`, not `VERIFIED`.

## Handoff acceptance gates

Before this specification can be marked ready for implementation review, add
the four small contracts below without expanding Gate 0:

1. a fixture catalog with stable IDs, PTS/time-base sequences, and golden
   expected outputs;
2. executable artifact schema rules, including namespaced statuses and digest
   scope;
3. a CLI invocation/state/error contract with a table-driven order/idempotency
   matrix; and
4. injectable adapter seams plus explicit canonicalization/tolerance rules for
   repeatability and ranking.

Once those are present, the proposed module boundary, synthetic test surface,
and minimal local-only scope are sufficient for a fresh implementation task.

