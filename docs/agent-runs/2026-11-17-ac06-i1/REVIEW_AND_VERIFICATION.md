# AC06-I1 Implementation Review and Verification

**Disposition:** Synthetic implementation candidate; authentic generation acceptance remains unverified.

## Scope and exact dependencies

- Repository: `Centaurioun/video-intelligence-pipeline`.
- Implementation branch: `codex/vip-ac06-trust-implementation-20261117`.
- Implementation parent: `ef3a4eb1b7f2763fcfa319332d1a44b4ed540412` (PR #291 dependency).
- Approved design and plan: PR #292, exact head `0e89bf83096a17f172a49a2fd649d8e31a59ceed`.
- Canonical `main` observed after fetch: `c40a9336b86b70330fcda317155daa8f6b94dc4a`.
- Source/test candidate tree before this report: `e3ec1684410e27f1fb6cfed97dfd603c58e07ced`.
- Full binary diff SHA-256 against the implementation parent, including the new provenance module: `b213d3b4074a0b7d4a524be0bebfbb7c55c19fe55c1a72a6c2b75da87e1a3e0e`.

The branch is stacked on PR #291's implementation branch and must not be merged directly to `main`. PR #291 and PR #292 were both open at their approved heads when checked. The AC06 branch did not yet exist on `origin` at that check.

## Changed implementation and test files

1. `experiments/persistent_local_index/cli.py`
2. `experiments/persistent_local_index/generation_provenance.py` (new)
3. `experiments/persistent_local_index/indexer.py`
4. `experiments/persistent_local_index/model_space.py`
5. `experiments/persistent_local_index/search.py`
6. `experiments/persistent_local_index/siglip2_native.py`
7. `experiments/persistent_local_index/storage.py`
8. `experiments/persistent_local_index/tests/test_indexer.py`
9. `experiments/persistent_local_index/tests/test_model_space.py`
10. `experiments/persistent_local_index/tests/test_search.py`
11. `experiments/persistent_local_index/tests/test_siglip2_session.py`
12. `experiments/persistent_local_index/tests/test_storage.py`

The new provenance module was included in the candidate tree and binary diff; ordinary tracked-file diff alone would have omitted it. No other source or test path is part of the candidate. `test_cli_e2e.py` was authorized but unchanged.

## Implementation summary

- SigLIP1 and synthetic SigLIP2 retain schema-v1 semantic identity. Authentic SigLIP2 uses schema v2 plus provenance contract v1, while its `space_id` remains the same semantic identity.
- Authentic indexing requires the same loader-issued `AuthenticSiglip2Session` object that supplies image embeddings and runtime/profile provenance. Caller-constructed or spoofed authentic-looking sessions are refused.
- v2 storage mutators require an internal write permit. Indexing checks the loader-issued session and supplied execution-authorization reference before creating the generation. Existing v2 state requires an accepted base-attestation digest and current-byte verification before opening for mutation. The controller remains responsible for independently validating the Owner execution grant; the recorded reference is not proof of that grant.
- Only one same-space, same-sampling v1/v2 sibling pair may coexist. Cross-space and other sibling combinations fail closed. Legacy SigLIP2 generations remain preserved and are not reused without exact-byte evidence.
- Receipts are versioned, immutable and content addressed over stable manifest, checkpointed SQLite and committed-vector bytes. WAL/SHM ambiguity, vector tails, stale bytes and incomplete v2 generations fail closed. Append uses the existing accepted attestation as its base.
- Query holds shared root/generation locks across attestation and artifact checks, SQLite/vector access and completion. It resolves the exact generation bound by the supplied attestation digest and defers authentic text-model construction until checks pass.
- A supported `write_generation_review_attestation` interface now verifies the provisional receipt against current artifact bytes under shared locks, then persists a separate immutable content-addressed review record. Reviewer identity and finding are supplied review evidence; this mechanism does not authenticate the reviewer. The Owner-approved digest remains a separate operational acceptance input.

## TDD and regression evidence

- **RED:** Added a focused test for the missing review-attestation issuance interface. Before the repair, it failed with `review attestation issuance interface is missing`.
- The first post-repair focused run exposed a test-only missing import for the internal v2 fixture permit (`NameError`); the fixture import was corrected. No production behavior was changed for that error.
- **GREEN:** The issuance fail-closed test, synthetic-attestation refusal test, and synthetic-session receipt-refusal test passed: `3 passed`.
- The distinct-ID concurrent creation test initially exposed a test-helper use of a nonexistent `GenerationPaths.generation_id`; it now reports the ID from the generation directory.
- **RED:** The cross-space concurrent contender test initially failed because the refused writer left an empty generation directory. `open_or_create_generation()` now checks sibling compatibility before creating the new generation directory. This only changes refusal side effects; valid v1/SigLIP1 creation remains unchanged.
- **GREEN:** The same-space v1/v2 race, cross-space contender, existing cross-space refusal, sibling-compatibility and direct v2-write-gate tests passed: `5 passed`.
- **Full persistent-index regression:** `PYTHONPATH=experiments <existing-project-venv>/bin/pytest experiments/persistent_local_index/tests -q -rs` — **348 passed, 10 skipped**.
- Runtime used: CPython 3.14.9, pytest 8.3.3, from the already-installed project environment; no dependencies were installed.
- All ten skips are in `test_media_pts.py`: nine because an inherited CFR fixture was absent and one because an inherited VFR fixture was absent. These media fixtures were not read or generated; their media-specific PTS cases remain unverified in this run.
- The executed suite includes generated-fixture coverage for SigLIP1 compatibility, synthetic/authentic separation, schema-v2 identity, v1/v2 sibling rules, session spoofing, pre-mutation refusals, same-target and distinct-ID same-space/cross-space concurrent generation creation, shared-reader/exclusive-writer locking, WAL/vector-tail refusal, immutable byte bindings, deferred text-model construction, partial-state preservation, and source-native PTS/timebase persistence. It does not establish behavior on real source media.
- `python3 -m compileall -q experiments/persistent_local_index` — passed.
- `git diff --check` — passed.
- `gitleaks git --staged --pre-commit --redact --no-banner` (Gitleaks 8.30.1) — passed, no leaks found in the staged candidate.
- `bash scripts/verify-workspace.sh --feature-worktree --expected-head ef3a4eb1b7f2763fcfa319332d1a44b4ed540412` — passed; one unrelated external-reference source/map check was skipped because those sources are unavailable in the isolated worktree. The verifier reports development source-authorization enforcement as `DISABLED_BY_OWNER` under ADR-0003.

## Independent review and bounded repair

Independent read-only review first found the missing review-attestation issuance interface; that blocker was confirmed against PR #292 and repaired with the focused RED/GREEN change above. Review then identified missing direct concurrent distinct-ID coverage. The added cross-space race test reproduced a partial-directory side effect; the targeted storage repair now checks sibling compatibility before creating a new directory. Final exact-candidate review found no P0/P1 issue and recommended draft-PR publication. Its P2 evidence limits are successful receipt-attestation persistence, immutability and reapproval remaining unexercised under the synthetic-only scope. The review memo is published as [PR #293 comment](https://github.com/Centaurioun/video-intelligence-pipeline/pull/293#issuecomment-6937691619).

## Evidence boundary and limitations

- This is **synthetic-only implementation evidence**. No authentic model, real/protected media, historical index root, or provider was opened. No dependency was installed.
- A successful production-valid authentic receipt plus review attestation was not created or end-to-end exercised: **NOT_OBSERVED**. Synthetic tests deliberately do not mint such records. The attestation writer's successful production path therefore still requires a separately authorized authentic run and independent review.
- The receipt/session capability and expected-digest input provide documented operational assurance against accidental misidentification and artifact changes. They are not cryptographic signatures and do not protect against malicious control of the host, process, source checkout, reviewer, Owner, or verifier.
- The implementation records the execution-authorization reference but does not validate an Owner grant. The controller must validate that grant before any later authentic execution. A separate Owner artifact-acceptance decision over the review-attestation digest is still required.
- This report does not claim A02 acceptance, full-alpha acceptance, Gate promotion, or authorization for A03+.

## GitHub checks and quality findings

For implementation commit `094b681f3dbb0a1eaac2d0b8a86cdb66ee262a8d`:

- GitHub Actions: no workflow runs were attached to this commit (`gh run list` returned an empty list). This is `NOT_OBSERVED`, not a passing Actions result.
- CodeScene Code Health Review: **FAIL**, completed 2026-11-17 03:51:25 UTC ([analysis](https://codescene.io/projects/86915/delta/results/8459786)). One quality gate passed and five failed.
  - Hotspot decline: `storage.py` `_reject_sibling_generation_with_other_space` 7.46 → 6.63; `model_space.py` `validate_manifest_compatibility` 8.16 → 7.53; `search.py` `_query_generation_locked` 6.85 → 6.83.
  - New code health: `generation_provenance.py` scored 6.34, below the 10.00 gate.
  - Critical maintainability findings: `indexer.py` `_index_generation_lock` Bumpy Road Ahead 9.20 → 6.84; `cli.py` `_cmd_query` Bumpy Road Ahead 8.03 → 7.18; `test_indexer.py` Low Cohesion 9.39 → 7.79.
  - Other advisory rules: eight files flagged for combinations of Complex Method, Large Method, Complex Conditional, Overall Code Complexity, Excess Number of Function Arguments, and Lines of Code in a Single File.
- Disposition: These are maintainability/complexity gate findings, not identified functional defects. The independent exact-code reviewer found no P0/P1 issue. No check was suppressed and no score-driven refactor was made. The draft PR remains blocked on CodeScene's failed quality gate and the documented authentic-path evidence limits.

The follow-up report-only commit triggers a new head-specific check run. Its final statuses are recorded in a PR comment; pending checks are never treated as passed.
