# G01 E2 Current-History Authority Design

**Status:** design proposal; owner approval required before implementation planning
**Date:** 2026-10-05
**Scope:** resolve launch-time freshness for the six G01 selected root histories and the approved integration target. This document authorizes no schema or implementation.

## Intent and boundary

E1 establishes historical closure: the caller's six-root selection manifest, complete immutable ledger cuts, checkpoint refs, and handoffs are internally consistent. E2 must establish a different fact at G02 launch: each selected handoff remains the unique eligible leaf of the currently accepted history, each checkpoint remains the current accepted checkpoint, and the approved integration target has not moved. The E1 snapshot is not a freshness oracle. A caller assertion, selection manifest, matrix digest, Atlas value, or ungoverned branch lookup cannot supply currentness.

The frozen root order is `H3-A07`, `H3-B05`, `H3-C05`, `H3-D05`, `H3-E05`, `H3-F03`. G02 must refuse before any integration-surface mutation on absent, ambiguous, stale, divergent, or unprovable authority. Existing E1 artifact formats remain historical inputs unless a separately approved contract revision says otherwise. Post-completion/migration documents outside the named G01 contracts are excluded.

## Reconciled authority model

Recommend **A+B+E in a constrained form**: an owner-designated single-writer G01 publication controller maintains one small, versioned current-publication record covering all six roots and the approved target. The record is updated by compare-and-swap (CAS), not discovered by searching for a latest file or branch. Each accepted root publication atomically advances the record's generation and that root's exact ledger-head commit, checkpoint ref and digest, accepted handoff ref and digest, and publication sequence. The record also binds the exact approved target identity and target commit observed for that publication. Unchanged roots retain their exact entries. The six-root vector has fixed order.

The mutable record is a coordination pointer only. It does not replace immutable ledgers, checkpoints, selection manifests, or handoff evidence. Every pointer version must resolve to an immutable, digest-bound publication receipt that records the full before/after vector, expected predecessor generation/digest, writer identity, accepted handoff/checkpoint identities, target identity/head, and outcome. The controller atomically replaces the pointer only if its expected predecessor matches; a lost response is recovered by reading the pointer and matching the attempted publication ID, never by repeating a blind write. Missing receipt, broken predecessor chain, generation rollback/reuse, or pointer/receipt mismatch fails closed.

For a G02 attempt, preflight reads and validates the exact pointer version and receipt, then validates all six immutable ledger histories, checkpoint chains, selected handoffs, and target identity against that version. It requires the selected manifest's per-root ledger/checkpoint/handoff tuple to equal the current record's tuple and proves the selected handoff is the unique unsuperseded eligible leaf. It verifies the selected candidate's base against the pointer's target head. Any later accepted root publication changes the pointer generation and invalidates the selection, even if it leaves the selected root unchanged; G01 must create a new six-root selection/matrix for retry.

### Linearization and integration race fence

A read-only check followed by mutation is insufficient: a root publication can race between preflight and the first integration write. The controller therefore serializes accepted G01 publication and G02 integration initiation using a narrow, recoverable CAS fence on the same publication record. G02 must atomically acquire an integration reservation conditioned on the exact pointer generation/digest, all six selected tuple digests, target head, and matrix digest. Publication attempts are refused while that reservation is active. **Every writer capable of moving the approved target must participate in this same serialization domain for the entire reservation interval.** A first-mutation expected-head CAS alone is insufficient because an outside writer could move the target again before G02 commits and releases the reservation. If exclusive/serialized target-writer ownership cannot be established, target currentness is unprovable and E2 remains blocked. Only after reservation validation may G02 mutate authorized integration surfaces. The reservation is bound to one G02 attempt and has explicit states `ACQUIRED`, `INTEGRATING`, `COMMITTED`, `ABORTED`, `RECOVERY_REQUIRED`; it cannot be silently stolen on timeout.

Crash/restart recovery is fail-closed. A restart reads immutable attempt evidence and the pointer/reservation state. If integration did not begin, it may CAS the reservation to `ABORTED`; if partial integration may have occurred, it remains `RECOVERY_REQUIRED` and blocks both publication and a new integration until a separately authorized recovery disposition proves the exact repository state. A lease timeout alone never restores write authority. This keeps the mutation boundary auditable, at the cost of a small serialized control surface.

After successful integration, G02 records the exact resulting integration commit/state and CAS-transitions the governed record and reservation together: `COMMITTED` must bind the exact resulting target head, target identity, integration receipt, consumed vector generation, and matrix digest. It must not claim `COMMITTED` while the governed target head still names the pre-integration commit. Target-ref update and governed completion must remain serialized under the reservation; if they cannot be one storage transaction, retain the reservation through the idempotent target-ref compare-and-swap and governed-head CAS, with crash/lost-response recovery reconciling exact Git target state and immutable attempt evidence before any writer resumes. Recovery either proves and completes the same idempotent terminal transition or enters `RECOVERY_REQUIRED`. If approved-target identity/head changes independently of this mechanism, preflight or reservation acquisition fails; target movement is never silently accepted.

## Alternatives considered

See run artifacts for machine-readable comparison. The disposition is:

- **A — controller-owned current-publication snapshot:** useful immutable snapshot, but a snapshot alone cannot prove it is the latest accepted publication. It needs an authoritative mutable head/CAS source and a race fence.
- **B — governed current-root pointer/CAS:** necessary. Per-root independent pointers create a non-atomic six-root read and mixed-generation vectors. Prefer one controller-owned vector pointer updated atomically with CAS, plus immutable publication receipts and an integration reservation.
- **C — remote Git ref:** insufficient as raw branch-tip trust and disallowed as implicit branch/latest discovery. A remote ref can serve only as transport/storage for the exact governed CAS record if the writer authority, monotonic generation, compare-and-swap, immutable receipts, and race fence are independently specified. Ordinary Git ref movement does not by itself provide the required six-root transaction or lock semantics.
- **D — selection closure freeze:** cannot be proved by assertion or by a frozen manifest. It is enforceable only if every publisher is governed by the same CAS reservation and rejects writes during G02. That reduces to the recommended fence and still needs crash recovery; a policy-only freeze is rejected.
- **E — new G01 closure after any root change:** required invalidation policy. The current pointer generation makes a later accepted publication observable; any change invalidates the whole six-root selection/matrix. Without B's governed head, E cannot be detected.

## Required authority and refusal rules

1. The current publication record is the only launch-time currentness authority. Caller-supplied snapshots are compared to it; they never define it.
2. The record is exactly six ordered root entries plus the approved target identity/head, publication generation, predecessor digest, and active reservation state.
3. A root publication is accepted only after exact candidate verification and controller disposition, with immutable ledger/checkpoint/handoff evidence and expected-current CAS. Append-only history and independent checkpoint requirements remain.
4. A selected handoff is current only if its exact handoff, ledger head, checkpoint ref/digest, and publication tuple match the current record and its full history proves one eligible leaf.
5. A checkpoint replacement, missing checkpoint, rollback, divergence, broken ancestry, duplicate/ambiguous leaf, supersession, or pointer/receipt discrepancy is a refusal.
6. A target move is detected by exact target identity and commit comparison at preflight and reservation acquisition. An identity substitution is a refusal.
7. No caller-provided "current" flag, ungoverned remote branch tip, branch-name lookup, filesystem latest-file search, Atlas current state, or selection manifest may bypass these checks.
8. All refusal paths precede product integration mutation. Reservation acquisition is itself control-plane mutation and must be an atomic CAS after all read-only validation; failure to acquire means no integration begins.
9. Root publishers and G02 must use the same authority service/storage serialization domain. If independent actors can bypass it, currentness is not provable and E2 remains blocked.

## Explicit tradeoffs / unresolved owner decisions

This design introduces a narrowly scoped mutable pointer and reservation record, plus a single-writer publication controller. It minimizes mutable state to one six-root vector and one active attempt fence rather than six independent currentness systems or a generic scheduler/registry. It introduces shared-writer contention and a controller availability dependency at launch/publication. It does not require runtime network access if the record and CAS are local to the governed controller/storage; if remote durability is separately required, transport and CAS semantics must be specified without treating ordinary remote ref freshness as authority. The owner must approve the authoritative storage location, controller identity, CAS primitive, reservation recovery authority, and whether one controller can own both root publication and G02 reservation.

Until those decisions are approved and implemented under a new plan, `CURRENT_HISTORY_BINDING`, `LEDGER_BINDING`, `CHECKPOINT_BINDING`, and `SUPERSESSION_REFUSAL` remain blocked. No E2 candidate is produced.
