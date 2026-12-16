# VIP-RUL-136 Final Adapter Correctness Receipt

**Status:** F07–F09 remediation implemented in the authorized two-file scope; focused synthetic suite passes. Dependency-relevant pytest regression remains blocked on explicit Owner authorization. Independent final review and integration adjudication are pending.

**Controller:** `01a27cae-eb8f-72b1-901f-f27eb53a39a7`

**Branch:** `codex/vip-rul134-retrieval-study-adapter-20261216`

**Worktree:** `/Users/yusuf/.codex/worktrees/vip-rul134-retrieval-study-adapter-20261216/video-intelligence-pipeline`

**Frozen RUL-135 product candidate:** `85392f53f3e2f9dc6f7305ed90fbc0651466e8c4`; tree `ac23346ad1e71c01e16720d1e17445a9bbb226c1`.

## Track A — publication reconciliation

Fresh `git fetch origin codex/vip-rul134-retrieval-study-adapter-20261216` and direct `git ls-remote` readback both identified branch tip `b1288234ea15009d86b6ef8a64fb15121cb7af6a`. The commit exists locally, is a descendant of candidate `85392f53f3e2f9dc6f7305ed90fbc0651466e8c4`, and `git show --show-signature` reports a Good signature. The prior HTTP 404 did not reproduce; no Git history or refs were rewritten.

## Track B — F07–F09 implementation

Product and test changes are limited to:

- `src/vip_fvs/retrieval_study_adapter.py`
- `tests/vip_fvs/unit/test_retrieval_study_adapter.py`

F07 separates explicit abstention, false explicit abstention on answerable completed pairs, completed empty results, answerable empty-result failures, failed executions, and missing/not-run executions. A completed empty answerable search without an explicit abstention no longer increments false abstention.

F08 accepts video usefulness as `NOT_USEFUL`, `PARTLY_USEFUL`, or `USEFUL`, with independent `JUDGEABLE`/`CANNOT_JUDGE` state and missing evidence. Strict success counts only `USEFUL`; partial ratings are reported separately; unknown/unjudgeable results widen conservative bounds rather than becoming negative labels. Pooled source video/revision identities reject contradictory judgments across queries or arms. Paired video results expose lower/upper differences and mark judgment-incomplete pairs.

F09 exposes endpoint applicability. Metadata without temporal localization reports moment usefulness and temporal localization as `NOT_APPLICABLE`, and its paired moment endpoint is likewise `NOT_APPLICABLE`; video endpoints retain a shared fixed query×K denominator. Confirmed-no-match classifications are canonicalized from the validated answerability map and explicit set, contradictions are rejected, and incomplete execution makes no-match rates `NOT_EVALUABLE` while retaining the frozen denominator.

## Verification

- Behavioral RED: the new regression cases failed against the pre-change candidate for completed-empty false abstention, missing execution/explicit-rate fields, Boolean-only video judgments, absent moment applicability, cross-arm contradiction and canonical no-match denominator behavior.
- Focused GREEN: `python3.14 -m unittest discover -s tests/vip_fvs/unit -p 'test_retrieval_study_adapter.py'` — 40 passed.
- Syntax: `python3.14 -m py_compile src/vip_fvs/retrieval_study_adapter.py tests/vip_fvs/unit/test_retrieval_study_adapter.py` — passed.
- Whitespace: `git diff --check` — passed.
- Dependency regressions: not run. Owner authorization is pending for a task-scoped Python 3.14.9 environment with only pinned `pytest==8.3.3` and `numpy==2.5.4`, followed by four named test files (retrieval adapter, pilot retrieval, source snapshot provenance hardening, and temporal handles). No package installation or external package access has occurred.
- Independent final review: pending exact immutable candidate SHA.
- Workspace verifier and secret audit: pending before publication.

## Six-cycle refinement record

1. Observe the Architect's F07–F09 counterexamples and confirm publication state from direct ref readback.
2. Specify distinct abstention/execution states, ordinal video usefulness with uncertainty, and endpoint applicability over frozen query-arm universes.
3. RED: add focused counterexamples and observe the old implementation fail.
4. Implement only the assigned adapter and its focused unit test.
5. GREEN: rerun the entire focused adapter suite and static syntax/whitespace checks.
6. Freeze and independently review the signed candidate after authorized regressions and repository checks complete.

## Authority and remaining gates

No product integration, canonical-main change, media access, model execution/acquisition, provider call, app/Bridge launch, Gate promotion, or product acceptance occurred. Dependency pytest regressions, independent review, and Architect integration adjudication remain hard pending steps. D1 remains independently pending Owner authorization; D2, D3, and RUL-130B remain unauthorized; T10-B1 remains HELD; RUL-059 and RUL-060 remain unresolved.
