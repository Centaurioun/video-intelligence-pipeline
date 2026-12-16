# VIP-RUL-134 Synthetic Retrieval Study Adapter Receipt

**Status:** Candidate prepared; Architect acceptance and integration authority pending.

**Controller:** 01a27cae-eb8f-72b1-901f-f27eb53a39a7

**Implementation branch:** codex/vip-rul134-retrieval-study-adapter-20261216

**Implementation worktree:** /Users/yusuf/.codex/worktrees/vip-rul134-retrieval-study-adapter-20261216/video-intelligence-pipeline

**Exact base:** 0f852384564bb9090fdcf56e55c5e124f67d9d5d

## Scope and change ownership

The sole implementation writer was the controller in this isolated worktree. Product/test changes are limited to:

- src/vip_fvs/retrieval_study_adapter.py
- tests/vip_fvs/unit/test_retrieval_study_adapter.py

This controller-owned receipt and the implementation plan are documentation records. No ranking-core, dependency, configuration, model, media, app or Bridge files were changed.

The adapter supplies:

- Frozen query records and deterministic NFKC/casefold/token metadata ranking that ignores semantic scores.
- Conversion from metadata rank rows into the same pooled video judgment channel used by other arms.
- Source-bound VIDEO_WINDOW hit conversion with explicit ambiguity rejection.
- Exact PTS/rational-timebase complete-link clustering, deterministic merge priorities and representative identity.
- HMAC-seeded public judge IDs, allowlisted public records and separate immutable private resolver/rank mappings.
- Independent video relevance, moment usefulness boolean, ordinal moment score, judgeability and localization contracts.
- Metric recomputation with explicit numerator/denominator values, conservative usefulness bounds, distinct query/candidate units, and NOT_EVALUABLE zero denominators.

No study threshold or operational qualification is inferred. There is no filesystem, database, subprocess, network, model or source-media access in the module.

## TDD evidence

- **RED:** Before behavior was implemented, python -m unittest discover -s tests/vip_fvs/unit -p 'test_retrieval_study_adapter.py' -v loaded the synthetic tests and reached the unimplemented stubs. Fourteen runtime test cases raised NotImplementedError; this was not an import or collection failure.
- **GREEN/refactor:** The final focused command python -m unittest discover -s tests/vip_fvs/unit -p 'test_retrieval_study_adapter.py' -v completed with 22 tests passing. The module and test file also passed python -m py_compile src/vip_fvs/retrieval_study_adapter.py tests/vip_fvs/unit/test_retrieval_study_adapter.py.
- git diff --check completed with exit code 0.
- scripts/verify-workspace.sh --feature-worktree completed with exit code 0. One check was SKIPPED / NOT_OBSERVED because external reference-pack sources are unavailable in this isolated worktree; the high-confidence tracked-file secret scan found no matches and source-authorization enforcement reported DISABLED_BY_OWNER.
- python -m pytest -q tests/vip_fvs/unit/test_retrieval_study_adapter.py was attempted, but Python 3.14 reported No module named pytest (exit 1). No installation was attempted because RUL-134 prohibits it. Dependency-relevant pytest regression files therefore remain unexecuted.

The synthetic suite covers input-order invariance, exact threshold and priority ties, the A-B-C nontransitive chain, span bound behavior, source/revision/stream/timebase isolation, invalid intervals, VIDEO_WINDOW identity ambiguity, lexical rank independence and conversion, shared duplicate judgments, representative exact interval identity, seed separation, public-field allowlisting, independent/adjudicated labels, localization availability, CANNOT_JUDGE exclusion alongside a valid ordinal pair, fixed-K bounds, zero denominators, query success, paired video differences, semantic utility, duplicate burden, no-match rates, abstention, contradiction and ordinal agreement.

## Independent review

An independent read-only Code Reviewer lane returned no blocking findings on the latest candidate. Earlier review findings were corrected: video labels are paired through shared judgment identities, contradictory pooled labels reject, representative PTS defines the moment judgment identity, metadata rows enter the shared pool through an explicit adapter, and valid paired ordinal agreement is tested beside a CANNOT_JUDGE record.

## Git and authority disposition

- Exact implementation base: 0f852384564bb9090fdcf56e55c5e124f67d9d5d.
- Signed implementation candidate: 920bc794ab23f723b90cce4d35c2208724ff22cf; exact parent is the base above and exact tree is 1244037eb3a9cc8e7e1decf9e47ddfbaf581b88c.
- git show --show-signature reports Good; commit signature uses the configured SSH signing key.
- The implementation candidate changes exactly the two authorized product/test paths plus the plan and controller-owned receipt.
- origin/codex/vip-ui-04-native-visual-media-20261215 currently reads b72afd3820d4c739a567d8fecb5c9ec543a4a1b1, an ancestor of the frozen base, while origin/main reads 8b726fdb38835b808deddf6a654b22575abb3889. The candidate remains isolated and will not update either branch.
- Post-push remote readback: origin/codex/vip-rul134-retrieval-study-adapter-20261216 = 0bf2986bf94d43cadb0ba0d781745e9a68bf8b17. The signed implementation candidate 920bc794ab23f723b90cce4d35c2208724ff22cf is an ancestor of that fetched remote tip.
- The designated engineering branch remains at its fetched observation b72afd3820d4c739a567d8fecb5c9ec543a4a1b1; canonical main and origin/main remain 8b726fdb38835b808deddf6a654b22575abb3889.
- No merge into the designated engineering branch or canonical main is authorized.
- RUL-132 D1 remains AWAITING_OWNER_AUTHORIZATION; D2, D3 and RUL-130B remain unauthorized. T10-B1 remains HELD. RUL-059/RUL-060 remain unresolved.
- RUL-134 does not establish local model/runtime identity, trust deployment, containment, source rights, operational qualification, real-media retrieval utility, Gate promotion or product acceptance.

## Next disposition

After scoped secret/workspace checks and signed non-force publication of this isolated candidate branch, submit the exact candidate SHA/tree and verification evidence to the Principal Architect. Keep engineering-branch integration held pending Architect adjudication.
