# VIP-PROB-G03-AGGREGATE-LOADER-CONTRACT-001

**Status:** Corrected candidate prepared; publication and post-correction qualification pending.

## Problem

The shared `PersonalLocalLibrarySearchExecutor` passed the construction gate to the controlled EG2 loader but omitted required direct-modality-v2 loader arguments. The actual CLI, Bridge, and MCP entry points share this executor, so each route was affected. Existing tests with permissive `loader(**request)` doubles did not check the production loader signature.

The two earlier aggregate-query failures remain distinct and consumed: Q1 was a verified product contract failure before construction; Q2 was a reported temporary harness recursion before construction. Both original session debits remain consumed and that session is parked. No temporary wrapper or retry is part of this correction.

## Correction

The executor now derives the POINT and VIDEO_WINDOW profile fingerprints and model artifact inventory commitment from its validated `DirectModalityEG2Identity`. It supplies fresh processor/model observation lists, pins `representation_version="direct-modality-v2"`, and forwards the executor-created `personal_local_library_search_gate` unchanged. Contradictory caller commitments and caller-supplied gate crossover are refused. The executor's default resource sampler remains in place.

The regression binds the constructed request against the actual `load_controlled_local_eg2_runtime` signature without constructing a model and checks the exact commitments, fresh lists, and gate identity.

## Verification

- Focused search, integration, and CLI suites: 13 passed, 0 failed, as reported.
- Independent exact-candidate code review: PASS, no required changes.
- `git diff --check`: PASS.
- Corrected candidate reopened the existing aggregate snapshot with the pinned EG2 Python 3.13.18 environment and exact SHA-256 `8af6e75477bca8a2b0f974066d6bef5902963d1857ceca9f0598f18201cc41e2`; the result preserved compatibility digest `9297b4616bb57eac14ef97e47d0807e97238051a16396382b91f9f9a43b39c7a` and three members (source occurrences 01, 03, 04). No model was constructed and no index was modified.

## Candidate identity

- Frozen base: `684ae454e1c036730cb6dd863f03672edad2738c`
- Frozen base tree: `31751929dc54881dfc1cf85172c0a389f2148114`
- Branch: `codex/vip-prob-g03-aggregate-loader-contract-001`
- Changed product paths: `src/vip_fvs/personal_local_library_search.py`, `tests/vip_fvs/unit/test_personal_local_library_search.py`

## Publication and conditional release

- Signed correction commit: `009d1e0b65217e82150958905dbe8f53ce70e1ba`; tree `4b249838d9cd54df50d75bb8977ac28b08f6915f`.
- Published branch: `codex/vip-prob-g03-aggregate-loader-contract-001`.
- Fresh fetch and `git ls-remote` both matched the exact correction commit.
- `scripts/verify-workspace.sh --mode feature-worktree --expected-head 009d1e0b65217e82150958905dbe8f53ce70e1ba --require-pushed`: PASS with one external reference-pack source/map integrity check `SKIPPED / NOT_OBSERVED` because source checkouts are absent.
- Gitleaks scanned the correction commit range: no matches.
- Signature verified with the repository's configured SSH signing identity.
- No canonical-main update or merge occurred.

The EX-161 condition is satisfied. The original aggregate authorization remains parked. EX-161's separate prospective allocation of up to four aggregate queries is now released against the exact corrected source candidate and the preserved three-member snapshot; do not run more than one query per allocation or retry any failed query. EX-163 separately authorizes one additional bounded native app launch, within the existing 20-minute ceiling, to combine the still-unobserved search and media-presentation checks with corrected-candidate retrieval.
