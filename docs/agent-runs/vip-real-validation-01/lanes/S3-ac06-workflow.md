# S3 — AC06 authentic index, attestation, and query path

## Scope and worktree

- Task: `VIP/REAL-VALIDATION/01`, lane S3 (AC06 workflow trace).
- Branch: `codex/vip-real-validation-01-s3-ac06-workflow`.
- Base/HEAD at read-only inspection: `cfac9b02b9e4f90c40a68e4570e188023232422f`.
- Tree at lane binding: `c2825e38837eb0cf88eed021f4aef3fb1cd8c156`; clean before this memo.
- Inspection was limited to repository source, synthetic tests, and the AC06 implementation review report. No private authorization/output records, source media, model assets, or authentic model operations were accessed.

## Code trace

1. **Index to receipt.** Authentic SigLIP2 uses generation schema v2/provenance contract v1. `finalize_generation_receipt()` requires a loader-issued authentic session and records generation/model/runtime/source identity plus the artifact set. It canonicalizes the receipt and names the immutable receipt file by SHA-256 of its canonical bytes (`experiments/persistent_local_index/generation_provenance.py:136-190`). The recorded execution authorization reference is data in the receipt; this function does not independently validate an Owner grant.
2. **Receipt to review attestation.** `_verify_generation_receipt()` checks digest/canonical encoding, generation identity, current manifest-derived spec, source hashes, and current artifact bytes (`:193-247`). `write_generation_review_attestation()` calls that verifier under shared root and generation locks, then writes an immutable content-addressed record containing the receipt digest, artifact revision/set, reviewer identity, and finding (`:249-282`). Its docstring explicitly says reviewer identity is supplied evidence and is not authenticated by this API.
3. **Attestation verification.** `verify_generation_attestation()` checks the supplied lowercase SHA-256, canonical bytes and digest, shape, generation identity, then resolves and verifies the referenced receipt and confirms its artifact revision/set still matches (`:284-318`).
4. **Accepted digest to query.** For authentic SigLIP2, `_cmd_query()` requires the supplied generation-attestation digest, finds exactly one generation containing that digest, and checks its semantic space against the requested profile; absent or ambiguous matches fail closed (`experiments/persistent_local_index/cli.py:216-276`). `query_generation()` passes this digest to `_query_generation_with_verifier()`, which verifies under shared root/generation locks before constructing the deferred text encoder and querying (`experiments/persistent_local_index/search.py:690-740`). Thus the operational query input is the exact attestation digest; Owner acceptance of that digest is external to this code path.

## Synthetic evidence and limits

- `tests/vip_fvs/integration/test_product_index_query.py:231-357` exercises generated synthetic video indexing and fresh-process persisted-index querying, including deleting the generated source before query. It also confirms that a synthetic loader session cannot finalize an authentic receipt. This is synthetic compatibility evidence, not proof of authentic receipt issuance.
- `tests/vip_fvs/integration/test_product_index_query.py:360-` exercises the supported CLI’s synthetic index/query flow across fresh processes.
- `experiments/persistent_local_index/tests/test_search.py:526-` covers attestation-verifier ordering before deferred text-embedder construction; `:627-` covers rejection of a synthetic attestation by the production verifier before embedder use.
- The AC06 review report (`docs/agent-runs/2026-11-17-ac06-i1/REVIEW_AND_VERIFICATION.md`, “Evidence boundary and limitations”) records successful authentic receipt plus review-attestation issuance and end-to-end query as **NOT_OBSERVED**. Synthetic tests deliberately do not mint an authentic attestation. The code establishes structural/content checks, not cryptographic reviewer authentication or Owner acceptance.
- No tests were run for this trace. Test references above were inspected in source; no new test result is claimed.
