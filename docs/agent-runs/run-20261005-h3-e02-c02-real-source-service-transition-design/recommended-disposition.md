# Recommended Disposition

**Task:** `H3-E02-C02-REAL-SOURCE-SERVICE-TRANSITION-DESIGN`

**Status:** `E02_C02_CONTRACT_TRANSITION_DESIGN_READY`

**Recommended option:** **B — governed contract advancement plus a new C02 successor candidate and reverification.**

## Why B

The stable controller records C02 as VERIFIED at candidate `44a7d4d…` on core v1.0.2, and E02 as READY with a null candidate. The blocked branch preserves a separate attempted E02 adoption, whose focused tests passed but whose registry transition was stopped. The E02 service blob is a registered shared contract consumed by C02's verified generation. Stable C02 core v1.0.2 says a changed consumed fingerprint invalidates that core until reconciled. The E02 candidate's C2 changes are security/temporal checks performed before artifact publication; ReviewBundle v2's unit-numerator check is later in the call order and does not replace the Gate-3 named-byte eligibility recheck. There is no evidenced existing call boundary that can preserve all E02 refusal and no-partial-publication tests while the exact registered service blob remains unchanged.

Therefore do not advance the registry while leaving C02 VERIFIED on its old fingerprint. Keep the old C02 candidate and frozen core unchanged as historical evidence. The current E02 candidate lacks the producer consumed/produced snapshot and immutable service-source pin required by the blocked transition check; it cannot self-authorize the registry move. Under separate owner authority, first establish an exact E02 producer successor transition that the governing verifier accepts, then create a C02 successor core/overlay and a new C02 candidate tree containing the new service blob. Run focused tests and verify exact candidate-to-registry bindings. If existing verifier rules cannot represent this specific producer transition, stop for separate narrow authority rather than adding a generic ledger exception. Registry publication is a later controller action, outside this design task.

## Required evidence before an implementation plan can be considered complete

1. Versioned producer transition authority and exact producer snapshot with the old `f90ec143…` consumed fingerprint and new `0649d75…` produced blob, accepted by the governing verifier.
2. Immutable E02 service source pin, not `@main`.
3. C02 successor core/overlay preserving stable v1.0.2 byte-identically and explicitly reconciling the exact new fingerprint.
4. New C02 candidate SHA/tree after integration with the exact service blob; no reuse of tree `5206b1f…` as if it contained that service version.
5. C02 focused tests on that exact tree and independent verifier evidence that registry source, fingerprint, producer delta, C02 successor snapshot, packet/overlay, and candidate tree agree.
6. Exact C03 dependency reconciliation and fresh E03 overlay repair/preflight; do not infer downstream readiness from registry movement.

## Dispositions

- **A:** Not demonstrated; reconsider only with a concrete existing prepublication boundary and full adversarial/no-write proof.
- **B:** Recommended; highest authority correctness while preserving all historical evidence.
- **C:** Reject; generic ledger adds lifecycle/verifier complexity and false-green risk without a demonstrated cross-contract use case.
- **D:** Do not recommend; split contract has the highest churn and no evidenced isolated call boundary.

**Authority changes required:** a later explicit owner/controller authorization for the exact producer self-transition (or a separately approved narrow transition rule if current verification cannot represent it), C02 successor evidence, registry source/fingerprint update, and any overlay/Atlas/controller publication. This design itself makes none of those changes.

**Next action:** owner design approval before implementation planning.
