# Conditional H3-C03 Successor Packet — Prepared, Not Dispatchable

**Status:** `CONDITIONAL_NOT_DISPATCHABLE`
**Current controller:** `integration/h3-a07-verified-adoption-20261005` at preflight base `59e8a4795d03b733e67d799215f617bed81c5e93`
**Current C03 state:** `DIRTY_BY_CONTRACT_DELTA`, candidate null

## Dispatch gates

1. Fetch and reconcile the latest accepted controller and record exact base SHA/tree. Do not assume this preflight base remains current.
2. Obtain explicit owner authorization for the B-Minimal+ transition before any related E02/C01/C02 successor authority, registry, or controller cutover work. The B-Minimal+ design is direction awaiting owner review; its plan says owner review before implementation.
3. Bind exact adopted C02 candidate SHA/tree (historical `44a7d4d...` only if still current, or future verified/adopted C02-vNext if the authorized transition completes) and exact B02 dependency SHA/tree and produced fingerprints.
4. Reconcile C03 core version+hash across Atlas, `core.json`, `core.md`, prompt index, launch packet, and Task3+Task4 verification record. Correct the mismatch forward-only; do not rewrite historical receipts.
5. Recheck exact d9d37c candidate/tree, all five source/test blob IDs, the exact verification receipt, and any intervening accepted C03 progress/problems. Candidate verification is Task3+Task4 only.
6. Establish exclusive packet ownership for Task5. Explicitly keep `src/vip_fvs/real_source_service.py` outside C03 Task5 unless its exact planned behavior proves it necessary; C02 and C03 may not write it concurrently.
7. Define the specific Task5 behavior, expected code/interface outputs, focused tests, candidate-bound verification, failure handling, and authorized run receipt path. No Task5 scope is inferred by this preflight.
8. Set C03 READY only after launch preflight confirms every gate and all current consumed contract fingerprints; otherwise retain DIRTY/PARKED as evidence requires.

## Candidate preservation references

Preserve as exact candidate blobs from `d9d37c616ba38d30b3981af6123e81c5f881ca58` (tree `60061a680c4b94853383edd5d8827bca856972d6`):

- `src/vip_fvs/enumeration_store.py` — `a87f5d0d13f5029a54fb8dd89e9a93f0e705426b`
- `tests/vip_fvs/unit/test_enumeration_store.py` — `1c821cb49ed1873a9daad2ad36204936dd96009c`
- `src/vip_fvs/source_scope_view.py` — `cffdcba13668d28240a9c41426910e7d2c18af8e`
- `src/vip_fvs/scope_enumeration_policy.py` — `0454dda9506d0b65ee1b6c07995054d13b2c81cc`
- `tests/vip_fvs/unit/test_source_view_and_policy.py` — `15a3c3cd7c89abe243a837c75ba10d3303dd74ac`

Verification commit `c0cf128e155d7131690f006405e654b620fb955c` is `VERIFIED_PASS` for that exact combined candidate, with 105 focused tests passed. Those paths are absent from the current controller tree, so future integration requires an authorized, freshly based action and a new exact candidate identity/verification if the resulting tree differs.

**Write scope if later authorized:** an exclusive, specifically enumerated C03 Task5 product/test path set plus unique `.orchestration/remaining-work/runs/H3-C03/<new-generation>/` evidence only. This packet itself authorizes no writes or dispatch.

**Required receipt:** task/status/base/head/changed paths/focused tests/candidate SHA+tree/contracts/Problems/durable handoff/unlocks/push status; exact candidate verification; current controller reconciliation receipt. Non-force push only to its assigned execution branch after fresh fetch and required verifier/secret checks.
