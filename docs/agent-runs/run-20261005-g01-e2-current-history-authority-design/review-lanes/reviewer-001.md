# Independent Design Review — Reviewer 001

**Task:** `G01-MILESTONE-E2-CURRENT-HISTORY-AUTHORITY-RECOVERY-AND-DESIGN`
**Lane:** `G01-E2-DESIGN-REVIEW-001`
**Base:** `82b64f733a24a74ed87f236adb10cde45924d7dc`
**Mode:** read-only feature/design review
**Disposition:** `APPROVE_WITH_CHANGES` — one Important race/authority gap remains before this design is sufficiently bounded for implementation planning.

## Summary

The constrained A+B+E model is coherent for accepted root publications: one atomic six-root vector avoids mixed generations; immutable receipts preserve the vector history; exact tuple and unique-leaf checks make currentness testable; any accepted root publication invalidates the selection; and the reservation closes publication-vs-G02 races when all such actors share the stated controller domain. The fail-closed handling for uncertain partial integration, lost CAS responses, missing history/checkpoints, and timeout-based lock stealing is appropriately conservative. Scope and authority minimization are also clear: this is a narrow control-plane design, not implementation authorization.

The design does not yet establish that the approved integration target is protected by that same serialization boundary, nor how its current head remains synchronized after a successful integration.

## Findings

### 🟡 Important — target movement outside the controller can race the reservation

The spec conditions reservation acquisition on the vector's target head and says target movement before reservation must fail. However, it also allows the target to move independently, and does not require every target writer to use the same controller/CAS domain. A writer that advances the approved target after G02's last target comparison but after reservation acquisition can therefore invalidate the bound target while G02 proceeds. The root-publication fence does not fence an out-of-domain target writer. This leaves the time-of-check/time-of-use race open for the exact target authority that E2 is meant to protect.

**Required design clarification:** either make all approved-target writers participate in the same reservation/serialization protocol, or specify an atomic expected-head update for the integration target itself (for example, integration is prepared off-target and its first target mutation is a compare-and-swap from the exact reserved head). Define which operation is the mutation linearization point and require a mismatch to fail before target mutation. If neither boundary can be enforced, target currentness is unprovable and E2 must remain blocked.

### 🟡 Important — successful integration must advance the governed target binding

The current vector binds the approved target identity/head, but the success path says G02 records the resulting integration state and releases the reservation to `COMMITTED`, while release “does not claim a new root publication.” It does not say whether the current vector's target head is atomically advanced to that result. If it is not, the governed binding remains at the pre-integration commit; a subsequent preflight will either reject the now-advanced target as disagreement or rely on a separate authority update whose race and crash semantics are unspecified. If it is advanced in some separate step, a crash between integration and vector advancement leaves inconsistent authority.

**Required design clarification:** bind the integration result to a durable G02 attempt receipt and atomically transition the governed record/reservation to a terminal state that also advances the approved target head (or explicitly define a separate target authority and its atomic commit protocol). Specify lost-response and crash recovery for this joint transition. Do not label `COMMITTED` while the governed current-target binding can still name the old head.

## Scope and boundedness checks

- Alternatives A–E are distinguished and their combinations are reasoned through; raw branch-tip authority and policy-only freeze are correctly rejected.
- Currentness proof compares the selected six tuples against a governed generation and also requires complete histories and a unique eligible leaf; the selection is not treated as a freshness oracle.
- Ledger, checkpoint, and target identities are explicitly bound, with missing, rollback, divergence, or mismatch fail-closed rules.
- Reservation states and recovery behavior cover both pre-mutation crashes and uncertain partial mutation. A timeout is correctly insufficient evidence to restore write authority.
- Integration-surface refusal is ordered after read-only checks and successful reservation acquisition. Reservation itself is accurately identified as control-plane mutation.
- One current vector plus one active reservation is a bounded authority addition. Global invalidation after any root publication is conservative and explicit.

## Open risks / owner decisions

The design appropriately leaves storage location, controller identity, CAS primitive, and recovery authority for owner decision. Add the two target-boundary clarifications above before treating the model as implementation-ready. This review is not owner approval and authorizes no implementation.
