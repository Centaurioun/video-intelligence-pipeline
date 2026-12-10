# R228 / R230 Independent Review

**Disposition: PASS (bounded source review; focused tests not executed).**

## Candidate and checkout

- Project root: `/Users/yusuf/.codex/worktrees/c966/video-intelligence-pipeline`
- Isolated checkout: the supplied worktree at the project root above. The checkout is detached (`git status --short --branch` reported `## HEAD (no branch)`).
- Candidate: `266a57c4aa1c4dd40724c8d8283692513666a4d4`
- Candidate tree: `efe15c8ef4935085af5b4a911876b4af0e2e48c4`
- Parent: `4fc6d5fa027a3e3250679f7bbf5c886f66598867`
- Initial status: clean. `git diff --check 4fc6d5fa027a3e3250679f7bbf5c886f66598867..HEAD` passed.
- Effective model/reasoning: GPT-6 Luna / Medium, observed by the Controller in the native review-thread metadata. The reviewer checkout inspection itself did not expose that metadata.

The predecessor review’s P1 is confirmed as stated: positive limits were validated but not enforced, allowing too many assets and retrieval calls. R230 closes those source-level gaps as described below. The predecessor memo itself was not present at the supplied path in this candidate checkout; this successor review is recorded separately.

## Findings

No blocking source-level finding in the reviewed scope.

1. **Signed limits are validated and enforced.** `pilot_authority.py:378-396` requires positive integer `max_queries`, `max_assets`, and `max_runtime_seconds`, and rejects a signed source allowlist larger than `max_assets`. `PilotRunBudget.bind_assets` canonicalizes and deduplicates source/revision pairs, requires the complete source set to match the signed allowlist, and enforces the distinct-pair ceiling (`pilot_authority.py:128-150`).
2. **One authority digest retains one budget object.** After signature, current issuer status, digest and exact scope validation, `verify_pilot_authority` looks up/creates the process-local budget keyed by the canonical payload digest and checks its identity/limits/query commitment (`pilot_authority.py:441-503`). The same object is propagated through runtime authority, startup result and retrieval result (`pilot_runtime.py:72-80, 327-330, 387-393`; `pilot_retrieval.py:289-306, 326-330`).
3. **Reservation is serialized, pre-encoding, and nonrefundable.** `reserve_query` holds the run operation lock and atomically checks terminal/deadline/assets/query scope/limit before incrementing (`pilot_authority.py:152-181`). Retrieval reserves before calling the encoder, then checks expiry after encoding and ranking; exceptions abort while retaining the increment (`pilot_retrieval.py:348-366`).
4. **Deadline and revocation/change are terminal.** Startup checks runtime before preconstruction and immediately before/after loader startup (`pilot_runtime.py:331-380`). Retrieval revalidates authority before the query path, latches failed revalidation or changed digest, checks deadline at reservation and after expensive stages, and returns no successful result on expiry (`pilot_retrieval.py:289-306, 348-368`; `pilot_authority.py:91-126`). These checks are cooperative: an already-running loader/encoder cannot be interrupted, which the implementation contract explicitly records.
5. **Pre-reservation refusals are attributable.** The public retrieval wrapper records bounded reason codes for failures not already counted by the budget (`pilot_retrieval.py:394-415`); rejection tests assert the refusal count/reason increases without consuming a query (`tests/vip_fvs/unit/test_pilot_retrieval.py:136-150`).
6. **Regression coverage addresses the predecessor gap.** Unit tests cover allowlist and pair ceilings, shared nonresettable budget, atomic final query reservation, query-limit exhaustion, failed-encoding consumption, refusal accounting, revalidation/revocation, and expiry during encoding (`tests/vip_fvs/unit/test_pilot_authority.py:122-216`; `tests/vip_fvs/unit/test_pilot_retrieval.py:136-238`). The integration test composes verification, startup, synthetic snapshot and retrieval, and asserts budget identity plus expiry/rejection behavior (`tests/vip_fvs/integration/test_r228_pilot_readiness.py:164-305`).
7. **Existing retrieval/admission/ranker/qualified loader preservation.** The candidate diff changes only the implementation contract, pilot authority/runtime/retrieval, and their focused tests. It does not change ordinary admission, `video_retrieval.py` shared ranking, persistence, or `eg2_model_loader.py`; the runtime continues to call the existing controlled loader seam (`pilot_runtime.py:360-378`).

## Checks and limits

- Checkout identity and clean status verified before review; exact parent-to-candidate diff and changed-path list inspected.
- `git diff --check` passed.
- Attempted focused command: `pytest -q tests/vip_fvs/unit/test_pilot_authority.py tests/vip_fvs/unit/test_pilot_runtime.py tests/vip_fvs/unit/test_pilot_retrieval.py tests/vip_fvs/integration/test_r228_pilot_readiness.py` — unavailable (`pytest: command not found`). `python -m pytest` also could not run (`No module named pytest`). No packages were installed.
- No model weights, media, providers, network, or production operations were accessed. Tests and source paths were inspected only; model-free integration behavior was not executed in this review.
- The process-local registry does not provide restart-resistant quota accounting. Expiry/revocation checks cannot interrupt an in-flight expensive call. Both limitations are disclosed by the implementation contract, and this review does not qualify real-pilot readiness.
