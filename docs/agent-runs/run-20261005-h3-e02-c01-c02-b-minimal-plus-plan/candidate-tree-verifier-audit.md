# Candidate Tree / Verifier Provenance Audit

**Audit base:** `1f91b53a982b6efa5d5941cb2abf3c8a5f036b9c`

## Candidate SHA/tree validation

`scripts/verify-remaining-work-atlas.py:148-170` `valid_candidate()` syntactically checks SHA/tree hex lengths and metadata types. Its candidate-bearing-node call site at approximately lines 328–335 rejects malformed shapes but does not resolve every candidate commit and compare its Git tree to the declared `candidate_generation.tree`.

`scripts/remaining_work_contracts.py` already has `_git_object_text()` and exact commit/tree equality for specialized transition-ledger edges (approximately lines 121–133, 585–598, 719–731). Those checks are ledger-specific and do not protect generic Atlas candidates. `scripts/preflight-remaining-work-launch.py` checks a candidate SHA is present and checks workspace ancestry/dependency ancestry; it does not provide canonical candidate-tree integrity.

**Plan:** one canonical helper in `remaining_work_contracts.py` accepts root and candidate generation, resolves `<sha>^{commit}` and `<sha>^{tree}`, rejects missing objects, and compares the actual tree OID to declared `tree`. Invoke it from Atlas verifier for each candidate-bearing node. Use the helper in ledger paths where semantics match, avoiding duplicated Git parsing. Do not add a second tree check to preflight.

**Focused tests:** `tests/scripts/test_remaining_work_contracts.py` and `tests/scripts/test_verify_remaining_work_atlas.py`: valid candidate/tree passes; valid-looking nonexistent SHA fails; existing commit with false tree fails; missing object fails. Run `tests/scripts/test_preflight_remaining_work_launch.py` and renderer tests as regression only unless invocation contract changes.

## Verifier provenance

No current generic verifier self-provenance binding was found in Atlas verification, launch preflight, or reviewed controller adoption receipts.

Minimum exact-root evidence fields:

- `verifier_path`: repository-relative path, e.g. `scripts/verify-remaining-work-atlas.py`;
- `verifier_blob_oid`: Git blob OID resolved as `<controller_root_sha>:<verifier_path>`;
- `verifier_sha256`: SHA256 of exact bytes extracted from that root;
- `verifier_root_sha`: root/controller commit SHA from which those exact bytes came.

The verifier/receipt builder must derive all values from the exact C* candidate root, never `@main` or mutable working tree. Independent verification should recompute both object identity and SHA256. Tests should detect substituted bytes, wrong root SHA, and mixed-root verifier loading. No general supply-chain framework is needed.
