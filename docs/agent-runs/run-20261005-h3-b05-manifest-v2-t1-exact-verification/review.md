# H3-B05 Manifest v2 T1 F1 exact-candidate verification

**Disposition: VERIFIED_FAIL_EVIDENCE_INCONSISTENCY**

The exact F1 candidate is `59b5c7546ee05306547fa734447db3f6988cdae5` (`cf8dd703ac83f3086f43820a8d4ca91adef6f753`). The plan base `734d85b9bbb7e975af231240488907135fbd2856` is its ancestor and merge base. The plan-base-to-candidate diff contains exactly the schema and focused test module, with both expected blob IDs. Candidate-to-evidence-head `2f5f89d5a5a22af5f33f422fe2f6c2434bff41b9` changes only the requested T1 schema evidence directory.

Independent schema/test inspection found the requested structural contract represented: exact v2 const, closed top-level and nested objects, exact three-role enum, distinct source/release sets with runtime-weight cardinality, exactly the six processor paths required and permitted, separate digest concepts, explicit full-release and role-assignment digests, authority-bound expected digest fields, and a nullable transformation rule paired with an immutable transformation reference/hash and both set digests. V2 does not reuse the v1 `weights_sha256` field. The requested v1 path is absent from plan-base and candidate; commit `162436e298fe636b47023bc3db0b0b75ed1563b4` still exposes blob `981977e06e0e3154b770739bf7523c1e477523dc` with the v1 schema literal and aggregate `weights_sha256` semantics.

Fresh exact-F1 commands passed: JSON parsing, focused pytest (14 passed), compileall, and `git diff --check`. Tests used the existing repository `.venv`; no environment mutation or network activity occurred.

## Blocking evidence discrepancy

`schema-freeze.json` says `green.result = "12 passed"`; the referenced `green.log` says 14 passed. `repair-red.log` reports two failures plus 12 passes; `repair-green.log`, the terminal receipt, `independent-review-v2.md`, and the fresh exact-candidate run each report 14 passes. Git history shows `schema-freeze.json` and `green.log` were introduced together in the initial evidence commit; no earlier green-log version or later correction establishes the 12 as an explicitly stale pre-repair record. Twelve plausibly reflects the earlier suite count, but that inference is insufficient to adjudicate it conclusively. Historical evidence was not modified. T2 remains locked pending owner-directed evidence reconciliation and a rerun.
