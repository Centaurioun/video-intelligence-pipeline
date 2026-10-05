# Recommended Disposition

**Recommendation:** approve a constrained A+B+E design for planning, subject to owner decisions listed in the design spec.

1. Add one narrowly owned, single-writer current-publication vector covering exactly the six G01 roots in frozen order and the approved target identity/head.
2. Every accepted publication advances the vector by expected-generation/digest CAS and has an immutable publication receipt/checkpoint that records the full prior/successor state and exact ledger/handoff evidence. The pointer never becomes the evidence itself.
3. G02 preflight compares its exact E1 selection against the current vector and proves complete histories, checkpoints, and the unique unsuperseded leaf. Any root publication changes the vector and requires a new G01 selection/matrix.
4. Preflight then acquires a reservation by CAS on the same serialization domain, conditioned on vector, matrix, selected tuples, and target. All approved-target writers must join the same serialization domain for the full reservation interval; a first-mutation CAS alone is insufficient. If exclusive/serialized target-writer ownership cannot be established, remain blocked. Root publications are blocked until G02 reaches a proven terminal state. A timeout cannot steal the reservation.
5. `COMMITTED` jointly binds the exact integration result and advances the governed target head in the terminal CAS. Crash after possible mutation enters `RECOVERY_REQUIRED`; no new publisher or integrator proceeds until a separately authorized recovery disposition resolves exact state.

This is the smallest design among those considered that makes later accepted handoffs, ledger advancement, checkpoint replacement/divergence, and target movement observable while closing the preflight-to-mutation race. It adds one mutable vector plus one active reservation, and depends on a single controller/storage authority. It does not authorize the schema, implementation, G02 execution, or E2 candidate. Owner approval is required for storage location, controller identity, CAS primitive, reservation recovery authority, and controller ownership boundaries before implementation planning.
