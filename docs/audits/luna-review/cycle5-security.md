# Cycle 5 Review — Security, Provenance, Failure, and Rollback

**Reviewed artifact:** `docs/implementation-spec-v1.1.md`  
**Review lane:** Cycle 5 (security/provenance/failure/rollback)  
**Review scope:** policy and retention, egress and secrets, identity invalidation,
failure semantics, rollback, and tombstones.  
**Verdict:** `GATE0_SPEC_NEEDS_WORK`

## Overall assessment

The draft establishes the right security posture: Gate 0 is local-only and
fail-closed; unknown, expired, or revoked policy blocks processing; source media
is not rewritten; derived outputs are quarantined on rollback; and provenance
and failure records are retained. Those are appropriate invariants, and they
are consistent with the canonical policy/provenance contract.

The draft is not yet sufficiently operational for a later implementation to
enforce or audit those invariants without making new security decisions. The
largest gaps are the absence of a concrete retention/tombstone contract, no
specified propagation rule when identity or policy becomes invalid after an
artifact is produced, and no enforceable mechanism or evidence format for
proving zero egress and secret non-disclosure. These are specification gaps,
not requests to broaden Gate 0.

## Findings

### C5-1 — Retention classes and expiry behavior are underspecified (High)

`config.json` records “retention” and every artifact carries a “retention
class,” but neither the classes nor their durations, owner/authority, clock
semantics, expiry action, or permitted deletion targets are defined
([implementation-spec-v1.1.md:60-63](../implementation-spec-v1.1.md#L60-L63),
[implementation-spec-v1.1.md:73-75](../implementation-spec-v1.1.md#L73-L75)).
The cleanup rule only says to preserve “permitted tombstones” and to record a
rebuild limitation if retention prevents rebuilding
([implementation-spec-v1.1.md:186-189](../implementation-spec-v1.1.md#L186-L189)).

This leaves an implementer to decide whether expiry removes frames, vectors,
indexes, logs, labels, caches, or only source bytes; whether expiry is based on
UTC creation time or policy decision time; and whether a derived artifact may
remain usable after an input policy expires. That ambiguity can cause either
unauthorized retention or premature deletion of the evidence needed to explain
a run.

**Required closure:** define a small retention-class table (at minimum source,
derived media, vectors/indexes, labels/metrics, audit/failure records, and
tombstones) with owner, start/expiry event, clock, allowed post-expiry fields,
deletion/quarantine action, and rebuildability consequence. Require the
effective policy to be rechecked before reads and cleanup, not only before
dispatch.

### C5-2 — Tombstones have no schema or privacy contract (High)

The specification names tombstones in rollback/cleanup and in the acceptance
tests, but never defines what a tombstone contains, how it is linked to the
deleted artifact, who may read it, or how it avoids retaining sensitive data
([implementation-spec-v1.1.md:186-189](../implementation-spec-v1.1.md#L186-L189),
[implementation-spec-v1.1.md:201-207](../implementation-spec-v1.1.md#L201-L207)).
The canonical contract requires an authorized tombstone/digest after expired
bytes are deleted, but the implementation spec does not carry that minimum
contract into an artifact schema.

**Required closure:** specify an immutable tombstone record containing a
tombstone ID, deleted artifact ID/type, parent/input IDs, content digest and
byte count where policy permits, deletion reason, policy-decision and
retention references, deletion time, producer/run/attempt, schema version, and
availability/rebuildability status. Explicitly prohibit raw media, frame
pixels, query text, credentials, and unredacted locator material unless the
active policy allows them. Define whether a tombstone is searchable and how
its access is authorized after policy expiry.

### C5-3 — Identity invalidation does not propagate to existing derivatives (High)

The draft correctly treats identity mismatch and source mutation as
`INVALID_PROTOCOL` and requires new `run_id`s for changed inputs
([implementation-spec-v1.1.md:54-56](../implementation-spec-v1.1.md#L54-L56),
[implementation-spec-v1.1.md:180-184](../implementation-spec-v1.1.md#L180-L184)).
However, it does not say how a post-inventory mutation, digest mismatch,
occurrence authorization revocation, or policy revocation invalidates artifacts
already made from that revision. Nor does it state whether those artifacts are
quarantined, marked unusable, deleted under retention, or merely excluded from
the next projection.

Without propagation, an old vector/index or ranked result could remain
queryable after its source identity or permission is no longer valid. Testing
“identity mismatch” and “cache access after expiry” is necessary but does not
define the expected state transition ([implementation-spec-v1.1.md:193-197](../implementation-spec-v1.1.md#L193-L197)).

**Required closure:** define an invalidation graph from source revision and
policy decision to dependent sample manifests, frames, vectors, indexes,
rankings, metrics, and caches. Require revalidation at every stage boundary and
projection read. Specify terminal status, quarantine behavior, and whether
rebuild from the invalidated node is forbidden until a new authorized revision
and run are created.

### C5-4 — Rollback is named but not an auditable state machine (Medium/High)

“Rollback quarantines derived outputs” gives the desired direction but does not
define the rollback trigger, atomic boundary, quarantine identity/location,
read/write permissions, idempotency, or restoration/rebuild procedure
([implementation-spec-v1.1.md:186-189](../implementation-spec-v1.1.md#L186-L189)).
The required `run_manifest` and failure ledger record attempts and failures, but
neither requires a rollback event, actor/authority, reason, affected artifact
set, before/after status, or completion result
([implementation-spec-v1.1.md:97-103](../implementation-spec-v1.1.md#L97-L103)).

An implementation could therefore report “rolled back” while leaving a stale
index or cache available, or could retry a rollback and produce divergent
audit history.

**Required closure:** define `rollback_event` (or equivalent) with event ID,
run/attempt, authority, trigger/reason, input policy state, closed artifact
membership digest, old/new statuses, quarantine destination, timestamps,
errors, and idempotency key. Define that projections are unavailable while
rollback is incomplete and that rollback never mutates source media.

### C5-5 — Zero-egress and secret controls are policy statements, not proof
(Medium/High)

The draft prohibits cloud/provider calls and says no credentials, model
weights, large media, vector stores, or secrets enter artifacts, logs, browser
bundles, or commits ([implementation-spec-v1.1.md:145-149](../implementation-spec-v1.1.md#L145-L149),
[implementation-spec-v1.1.md:191-197](../implementation-spec-v1.1.md#L191-L197)).
It does not specify the enforcement boundary (for example, network deny by
default), allowed local endpoints, DNS/proxy behavior, subprocess inheritance,
or the evidence recorded for an attempted/blocked egress. “Test attempted
egress” and “secret/egress scans” are listed, but their oracle and required
ledger fields are absent ([implementation-spec-v1.1.md:199-213](../implementation-spec-v1.1.md#L199-L213)).

Likewise, there is no redaction rule for exception text, ffprobe output,
locators, environment/config dumps, or model/runtime diagnostics. A secret can
therefore leak through an otherwise compliant failure record.

**Required closure:** specify an allowlist/deny-by-default network boundary for
the local process and child processes, explicit forbidden destinations, and an
egress-attempt record (destination, protocol, bytes, decision, tool/attempt,
timestamp, and outcome) with no payload retention. Define secret sources,
redaction patterns, fail-closed behavior on scan uncertainty, and required
secret/egress evidence. Record model identity as a non-secret digest/version;
never copy model weights or credentials into artifacts.

### C5-6 — Failure accounting and retry invariants are incomplete (Medium)

The runtime/failure ledger must record every failure and retry, and one
unchanged retry is allowed for transient local I/O
([implementation-spec-v1.1.md:101-103](../implementation-spec-v1.1.md#L101-L103),
[implementation-spec-v1.1.md:180-184](../implementation-spec-v1.1.md#L180-L184)).
The spec does not define “unchanged” (same input digest, configuration,
environment, output membership, and error class?), how partial artifacts from a
failed attempt are sealed, or how every target/window remains accounted for
across retry and cancellation. “Missing coverage is a coverage failure” is
correct, but no conservation invariant is stated for expected targets,
successful targets, failed targets, omitted targets, and quarantined outputs.

**Required closure:** add an attempt/target accounting invariant and require
terminal disposition for every planned target (for example,
`planned = succeeded + failed + omitted + quarantined`, with each term
disjoint and traceable). Define immutable attempt outputs, retry equivalence
inputs, cancellation/partial statuses, and the rule that incomplete rollback or
unaccounted targets force `INVALID_PROTOCOL`.

## Positive controls to preserve

- Local-only, fail-closed scope and explicit rejection of cloud fallback
  ([implementation-spec-v1.1.md:145-149](../implementation-spec-v1.1.md#L145-L149)).
- Opaque occurrence/revision/content IDs and explicit distinction between a
  locator and byte identity ([implementation-spec-v1.1.md:65-69](../implementation-spec-v1.1.md#L65-L69)).
- Independently hashed JSONL records and producer/input references
  ([implementation-spec-v1.1.md:73-75](../implementation-spec-v1.1.md#L73-L75)).
- Source immutability, invalid-protocol treatment for identity/provenance/
  authorization failures, and preservation of failure records
  ([implementation-spec-v1.1.md:178-189](../implementation-spec-v1.1.md#L178-L189)).
- Explicit security and failure-path test categories, including policy,
  identity, egress, rollback/tombstone retention, and secret scans
  ([implementation-spec-v1.1.md:199-213](../implementation-spec-v1.1.md#L199-L213)).

## Review disposition

Do not authorize implementation from this lane yet. Resolve C5-1 through C5-6
in the specification, then add focused schema/oracle tests for retention
expiry, tombstone privacy, dependent-artifact invalidation, rollback
idempotency, network-deny evidence, redaction, and target accounting. No
production code or shared specification was modified by this review.
