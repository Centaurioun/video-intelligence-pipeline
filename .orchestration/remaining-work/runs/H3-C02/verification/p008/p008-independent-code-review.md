# P008 Independent Exact-Candidate Code Review

TASK: `H3-C02-P008-EXACT-CANDIDATE-VERIFICATION`
LANE_ID: `VERIFY-P008-INDEPENDENT-CODE-REVIEW-02`
VERDICT: `NEEDS_WORK`
CANDIDATE_SHA: `9fda5902049a29da2f88425cad46e89a3196f373`
CANDIDATE_TREE: `3efa07f17516145df335a250c810860b4a27233c`
PREDECESSOR_SHA: `33cfc22825970c1839e118a6f5769b593587245c`
EVIDENCE_ANCHOR: `aaa984363a4332bc2a8b18dd94d840707e6c1fd2`
FROZEN_CORE_REF: `h3-c02-core-v1.0.2` (`13f0a14c07dc2cfc631ac65f55af22bc365f5ab3fcdefa5c5ac02b5c7c3ca247`)
SCOPED_CONTRACT_REF: `locator_source_observation_semantics_v1` (`8dcbaaff709457652c9bc46ccf627f3854ae4f66`; source commit `113f3597d772d9eeecb2ddbea22cc794e23d4e6b`)
REVIEW_SCOPE: `experiments/persistent_local_index/indexer.py`; `tests/vip_fvs/integration/test_multi_source_indexing.py`

## Finding

🟡 **Per-source staging failure can abort the whole indexing invocation**

In `experiments/persistent_local_index/indexer.py:225-227`, `staging.mkdir(...)` now runs before the `try` that translates per-source exceptions into a `FAILED` result. If staging creation raises (for example, due to a filesystem I/O or permission error), the exception escapes `index_one_source` and stops `index_inputs` before later independent manifest entries run. This also makes a source already present in the index require staging-directory creation before it can take the duplicate/reuse path. Put staging creation inside the per-source exception boundary, or convert its failure to a `FAILED` result, while preserving the source-level cleanup behavior.

Why this matters: the H3-C02 task contract requires explicit per-source failure rows and continuation for independent entries; it distinguishes these from shared engine/generation failures. This is a source-local staging failure, so allowing it to escape defeats that isolation.

## Positive observations

- The candidate is the exact supplied commit/tree and changes only the two assigned paths relative to the predecessor.
- Indexing, probing, sampling, and source metadata now use the hashed private snapshot; the external locator is retained for association and bounded change detection.
- The observation upsert persists the captured digest, size, mtime, and timestamp rather than restatting the mutable locator. The comments correctly avoid claiming atomic binding between locator and SQLite commit.
- Added synthetic tests cover mutation after snapshot, captured observation persistence at the association boundary, duplicate-locator reuse, and removal/reopen lifecycle behavior.

## Verification limits

Static review only; no tests were run. The exact v1.0.2 core artifact was not present in the assigned worktree, so its supplied digest was recorded from the repair receipt; the scoped locator semantics were read from their source commit. No product files were changed.
