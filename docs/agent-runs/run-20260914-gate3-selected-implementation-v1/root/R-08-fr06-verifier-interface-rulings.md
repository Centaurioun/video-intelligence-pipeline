# Root Ruling R-08 — FR-06 verifier interface rulings

**Owner:** Gate-3 root controller (Root Epoch 1)
**Status:** BINDING on W1 (FR-10 front), W8 (FR-06), W10 (FR-14) and the root.

R06 raised five `INTERFACE_ASSUMED` items. Four are endorsed as-is; one needs a decision.

## R-08.a — Endorsed interfaces (W8 GREEN must honour them)

1. **Same-path subject declaration.** The subject record may declare its producer identity
   (`producer_entry_point_id`) and/or `method.tool.name`. A subject whose declared producer equals the
   verifier entry point must produce `agreement == "DISAGREE"` and
   `mandatory_checks_passed(report) == (False, [...])`. This is the contract's
   *"same-path producer/verifier ... fail closed"* clause.
2. **Contract-blob self-check.** The mandatory check is named
   `canonical_contract_blob_unchanged`, must be added to `MANDATORY_VERIFIER_CHECKS`, and must read
   `docs/architecture/CANONICAL_CONTRACTS.md` bytes and compare the **git blob** digest
   `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (9755 bytes; SHA-256
   `87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa`). A mismatch ⇒ `FAIL`.
3. **Runtime/tool identity.** The normative property name is Appendix A.10's single
   `tool_and_runtime_identity` object. R06's correction to L05 is accepted: separate
   `runtime_identity`/`tool_identity` properties would be schema-illegal under A.10's
   `additionalProperties: false`. FR-06's "missing runtime identity" acceptance row is satisfied by
   requiring `tool_and_runtime_identity` to be present and non-empty at runtime via
   `is_verifier_produced`/`mandatory_checks_passed`, exactly as `observations` is required today
   without being in A.10's `required` array.
4. **Tolerance representation.** A.10 declares `residual` but **not** `tolerance`. Ruling: the
   tolerance is carried inside the free-form `observations` items (A.10 types them as
   `{"type":"object"}`), as a key whose name contains `tolerance`, alongside `residual`. Requiring the
   exact key name would be inventing vocabulary A.10 does not declare. R06's assertion is therefore
   accepted in its bounded form.

## R-08.b — DECISION: the top-level `verifier_entry_point_id` is retained and must cross-bind

R06 asked whether W8 may "single-source" the identity by deleting the report's **top-level**
`verifier_entry_point_id` (making an injected top-level/nested contradiction inexpressible).

**Ruling: no. The top-level field is retained and must be cross-checked.**

Reasons, all authority-derived:

1. The contract's FR-06 acceptance row is explicit: *"missing/contradictory identities ... fail
   closed"*. A design that removes the second occurrence of an identity makes the contradiction
   unrepresentable rather than detected — that is satisfying the letter of the row while deleting the
   requirement it exists to enforce.
2. `mandatory_checks_passed` already reads `report["checks"]` at the **top level** (contract
   FR-06: *"canonical-contract blob self-check"* and independence are consumed from the report
   envelope), so the report necessarily carries a top-level identity surface regardless.
3. L05 measured that the current defect is precisely that *"`mandatory_checks_passed` never inspects
   the attestation"*, returning `(True, [])` for a contradictory or bare report. Removing the
   top-level field would close the row by removing one side of the comparison instead of making the
   comparison.

**Required W8 behaviour:** `mandatory_checks_passed(report)` must reject when

- `report["verifier_entry_point_id"]` is missing, or
- it disagrees with `report["attestation"]["verifier_entry_point_id"]`, or
- the attestation is missing entirely, or
- any non-mandatory check reports `FAIL` in a way that contradicts the verdict, or
- any mandatory check is not `PASS`.

R06's two missing-identity tests (field deletion and bare forged report) and its contradictory-identity
test all stay as written.

## R-08.c — FR-10 front is a prerequisite for W8, as R-06 already established

W8 depends on W1 for `residual` and `tool_and_runtime_identity` in `verifier_attestation.json`, and on
W2 for byte-bound source identity. No new ruling needed; R-05's `after` column already encodes it.

## R-08.d — Non-claims

No authority added. Every rule derives from the contract's FR-06 required result and acceptance
clause, Appendix A.10's frozen body, and the measured defects in L05/R06.
