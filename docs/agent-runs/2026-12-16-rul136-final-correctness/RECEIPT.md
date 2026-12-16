# VIP-RUL-136 Final Adapter Correctness Receipt

**Status:** `PRODUCT_CANDIDATE_PREPARED`; `FOCUSED_SYNTHETIC_VERIFICATION_PASS` (42/42); `INDEPENDENT_STATIC_REVIEW_PASS`; `CANDIDATE_PUBLICATION_VERIFIED`. Dependency regression is `PENDING_OWNER_AUTHORIZATION`; engineering integration is `HELD` pending the hard gate and Architect adjudication.

**Controller:** `01a27cae-eb8f-72b1-901f-f27eb53a39a7`

**Branch:** `codex/vip-rul134-retrieval-study-adapter-20261216`

**Worktree:** `/Users/yusuf/.codex/worktrees/vip-rul134-retrieval-study-adapter-20261216/video-intelligence-pipeline`

**Frozen RUL-135 product candidate:** `85392f53f3e2f9dc6f7305ed90fbc0651466e8c4`; tree `ac23346ad1e71c01e16720d1e17445a9bbb226c1`.

**Corrected RUL-136 candidate:** `626c18648c9c066a4aa131735ca743707a378843`; tree `1d54be47b914ab9af2c0491bb5e3a43cb2d96578`; signed Good. Parent: `06a71942ec3f76ffe875efb857083272719a5b97`.

**Publication state:** Signed receipt checkpoint `44d6269b33571bda01f93087fea93d2f6a71d2f7` was pushed by normal fast-forward to `codex/vip-rul134-retrieval-study-adapter-20261216`. Direct `git ls-remote` and fresh fetch both read back that exact tip; both the reviewed product candidate and receipt checkpoint are ancestors of the remote tip. Canonical `main` remained `8b726fdb38835b808deddf6a654b22575abb3889`; engineering branch remained `0f852384564bb9090fdcf56e55c5e124f67d9d5d`. No push was made to either branch. Candidate publication is not engineering integration.

## Track A — publication reconciliation

The signed `b1288234ea15009d86b6ef8a64fb15121cb7af6a` closeout remains preserved on the candidate lineage as a descendant of `85392f53f3e2f9dc6f7305ed90fbc0651466e8c4`. A fresh pre-publication fetch and direct `git ls-remote` verified candidate branch HEAD `b1288234…` was an ancestor of intended receipt checkpoint `44d6269…`. After normal fast-forward publication, direct `git ls-remote` and fresh fetch read back candidate branch tip `44d6269b33571bda01f93087fea93d2f6a71d2f7`; the reviewed candidate and signed receipt checkpoint are its ancestors and signatures verify Good. Canonical main and engineering branch readbacks remained unchanged. No history rewrite occurred.

## Track B — F07–F09 implementation

Product and test changes are limited to:

- `src/vip_fvs/retrieval_study_adapter.py`
- `tests/vip_fvs/unit/test_retrieval_study_adapter.py`

F07 separates explicit abstention, false explicit abstention on answerable completed pairs, completed empty results, answerable empty-result failures, failed executions, and missing/not-run executions. A completed empty answerable search without an explicit abstention no longer increments false abstention.

F08 accepts video usefulness as `NOT_USEFUL`, `PARTLY_USEFUL`, or `USEFUL`, with independent `JUDGEABLE`/`CANNOT_JUDGE` state and missing evidence. Strict success counts only `USEFUL`; partial ratings are reported separately; unknown/unjudgeable results widen conservative bounds rather than becoming negative labels. Pooled source video/revision identities reject contradictory judgments across queries or arms. Paired video results expose lower/upper differences and mark judgment-incomplete pairs.

F09 exposes endpoint applicability. Metadata without temporal localization reports moment usefulness and temporal localization as `NOT_APPLICABLE`, and its paired moment endpoint is likewise `NOT_APPLICABLE`; video endpoints retain a shared fixed query×K denominator. Confirmed-no-match classifications are canonicalized from the validated answerability map and explicit set, contradictions are rejected, and incomplete execution makes no-match rates `NOT_EVALUABLE` while retaining the frozen denominator.

## Verification

- Behavioral RED: the new regression cases failed against the pre-change candidate for completed-empty false abstention, missing execution/explicit-rate fields, Boolean-only video judgments, absent moment applicability, cross-arm contradiction and canonical no-match denominator behavior.
- Focused GREEN before this additive correction: `python3.14 -m unittest discover -s tests/vip_fvs/unit -p 'test_retrieval_study_adapter.py'` — 40 passed on candidate `06a71942ec3f76ffe875efb857083272719a5b97`.
- Additive F09 regression: unknown explicit confirmed-no-match ID `ghost` was accepted on `06a719…` (RED: test failed because no `ValueError` was raised). The adapter now validates the classification against the declared query universe before constructing result metrics. The same test passes with `NO_MATCH_UNKNOWN_QUERY` on the corrected working tree.
- Additive pooled-label coverage: a missing judgment followed by a judged duplicate `(video_id, source_revision_id)` is now explicitly covered; the expected `CONFLICTING_POOLED_VIDEO_LABELS` behavior passes.
- Corrected focused GREEN: `python3.14 -m unittest discover -s tests/vip_fvs/unit -p 'test_retrieval_study_adapter.py'` — 42 passed.
- Syntax: `python3.14 -m py_compile src/vip_fvs/retrieval_study_adapter.py tests/vip_fvs/unit/test_retrieval_study_adapter.py` — passed.
- Whitespace: `git diff --check` — passed.
- Dependency regressions: not run. Architect authorized repository-only dependency inspection and withheld package acquisition. The four suites require pytest, NumPy and Pillow through direct imports and the `vip_fvs` → coordinator/local-semantic → persistent-local-index import closure. The only relevant test fixture is `tests/vip_fvs/conftest.py`; no `pytest.ini`, `pyproject.toml`, `setup.cfg` or `tox.ini` is present. `requirements/gate0.lock` pins pytest 8.3.3; the exercised CI workflow supports Python 3.14 and declares `numpy>=2.3,<3` and `pillow>=11.1,<13`. Repository-only `uv pip compile --offline` resolved an exact minimal set for Python 3.14: `pytest==8.3.3`, `numpy==2.5.5`, `pillow==12.3.0`, `iniconfig==2.3.1`, `packaging==26.4`, and `pluggy==1.7.0`. Those package artifacts are not locally installed/cached as usable wheels; external PyPI access will be required. No package installation or external package access has occurred. A corrected exact Owner authorization request is pending.
- Independent final review: completed read-only on exact candidate `626c18648c9c066a4aa131735ca743707a378843` / tree `1d54be47b914ab9af2c0491bb5e3a43cb2d96578` in a clean detached worktree. Reviewer found no blocking issue in the inspected F07–F09 behavior, verified unknown no-match IDs are rejected and missing-then-judged pooled identity conflicts raise `CONFLICTING_POOLED_VIDEO_LABELS`. Reviewer did not run tests or inspect external integrations; focused 42/42 result remains parent-run evidence.
- Workspace verifier and secret audit: pending before publication.

## Six-cycle refinement record

1. Observe the Architect's F07–F09 counterexamples and confirm publication state from direct ref readback.
2. Specify distinct abstention/execution states, ordinal video usefulness with uncertainty, and endpoint applicability over frozen query-arm universes.
3. RED: add focused counterexamples and observe the old implementation fail.
4. Implement only the assigned adapter and its focused unit test.
5. GREEN: rerun the entire focused adapter suite and static syntax/whitespace checks.
6. Freeze signed candidate `626c186…` and obtain independent read-only review. Dependency regression and publication checks remain pending and separate from this review.

## Authority and remaining gates

No product integration, canonical-main change, media access, model execution/acquisition, provider call, app/Bridge launch, Gate promotion, or product acceptance occurred. Dependency pytest regressions, independent review, and Architect integration adjudication remain hard pending steps. D1 remains independently pending Owner authorization; D2, D3, and RUL-130B remain unauthorized; T10-B1 remains HELD; RUL-059 and RUL-060 remain unresolved.
