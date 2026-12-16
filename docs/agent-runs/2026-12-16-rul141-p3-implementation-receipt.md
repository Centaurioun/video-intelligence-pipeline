# VIP-RUL-141 — P3 implementation and D3 boundary receipt

**Status:** `P3_IMPLEMENTED / READY_FOR_ARCHITECT_ADJUDICATION / D3_HELD`
**Base:** `9be8dfe6eb1f2346290d889a79c28e45b3fb9d45` (tree `e377b10fb8effc6f946ffd70e1e2c9e7b43a4780`)
**Code candidate:** `85ad4f8d8b213731b7cdc23e2b38483be04bfe76` (tree `50e27b157319947bafc0381a3b17126d0cf4ad60`)
**Branch:** `codex/vip-rul141-study-run-orchestrator-20261216`
**Worktree:** `/Users/yusuf/.codex/worktrees/vip-rul141-study-run-orchestrator-20261216/video-intelligence-pipeline`

## P3 implementation

The cumulative candidate adds only the authorized product paths `src/vip_fvs/retrieval_study_run.py` and `tests/vip_fvs/unit/test_retrieval_study_run.py`, plus this receipt, the implementation plan, and the D3 design report. It creates a pure study-run coordinator over already-produced immutable retrieval records; it does not execute retrieval, models, media, filesystem, subprocess, network, provider, UI, or MCP operations.

The coordinator validates the frozen query/arm universe and per-pair records, preserves explicit completed-empty/abstention/failed/not-run/missing states, keeps the metadata sensitivity arm outside primary metrics, carries source-native temporal provenance through the private resolver, and delegates metric semantics to the existing adapter. Returned result containers are recursively frozen. `artifact_digest` is SHA-256 over canonical JSON normalization of study ID, provenance and configuration digests, ledger, coverage, public judgments, private resolver/ranking records, and all four metric outputs. It binds in-memory result content; it does not authenticate caller-supplied source provenance or protect an artifact after external persistence.

Public judgment rows intentionally expose `query_id` and query text per the accepted RUL-140 design so judges can assess relevance. They exclude arm, rank, score, source identifiers, locators, and temporal PTS/timebase. A caller-supplied 32-byte CSPRNG seed is domain-separated with HMAC for judge IDs and presentation order and is never returned in the result.

## TDD and verification

- Seed hardening RED: on pre-hardening commit `be9e6d5e4aa8f050299d0342d5f216bea7821cdd`, the seed contract test failed because a guessable string did not raise `INVALID_RUN_SEED` (`1 failed, 9 deselected`). The test file was copied into a preserved detached worktree; candidate files were not modified by that check.
- Artifact binding RED: before digest/freeze support, `test_result_artifact_digest_binds_content_and_nested_values_are_frozen` failed because `StudyRunResult` had no `artifact_digest` (`1 failed, 10 deselected`). The focused test passed after implementation (`1 passed, 10 deselected`).
- Final regression command: `PYTHONPATH=src:experiments:scripts /Users/yusuf/.codex/task-envs/vip-rul136-pytest/bin/python -m pytest -q tests/vip_fvs/unit/test_retrieval_study_run.py tests/vip_fvs/unit/test_retrieval_study_adapter.py tests/vip_fvs/unit/test_retrieval_adapter.py tests/vip_fvs/unit/test_pilot_retrieval.py tests/vip_fvs/unit/test_source_snapshot_provenance_hardening.py tests/vip_fvs/unit/test_temporal_handles.py` — exit `0`, `91 passed`; existing Python 3.14.9 task environment, no dependency changes.
- Numerical oracle: paired video difference `(1, 2, 1/2)`; confirmed no-match any-result denominators `0/1` or `1/1`; judged-useful slots use the frozen K=5 denominator `0/5`, as specified in the accepted RUL-140 oracle.
- `bash scripts/verify-workspace.sh --feature-worktree` exited `0`; reference-pack source/map integrity was `SKIPPED / NOT_OBSERVED` because external sources are unavailable. Tracked-file secret scan was clean; development source authorization is `DISABLED_BY_OWNER`. Cumulative `git diff --check` passed after the trailing whitespace correction.
- Independent cumulative static reviews: statistics/status mapping `READY`; provenance/immutability/artifact binding `READY`; privacy/blinding `READY`; code scope/purity/diff hygiene `READY`; D3 report `READY`. Reviewers did not run tests or perform runtime/media/model operations.

## Publication and boundaries

The code candidate and its signed commits verify `Good`. Non-force push succeeded, and direct remote readback returned the code candidate SHA above. At verification, local `main`, `origin/main`, and remote `main` were all `8b726fdb38835b808deddf6a654b22575abb3889`. Engineering integration, product acceptance, and Gate promotion were not performed.

D3 alternatives are documented in `docs/agent-runs/2026-12-16-rul141-d3-containment-alternatives.md`. No candidate-specific macOS/MPS egress boundary or enforceable scratch quota is established. App Sandbox and no-network macOS VM remain proposed paths; current host capability and exact MPS compatibility are `NOT_OBSERVED`. D3 harness implementation/execution remain held. The minimum decision is whether to authorize a bounded inert feasibility study of `APP_SANDBOX_HELPER` or `NO_NETWORK_MACOS_VM`, with exact app/runtime identities and synthetic checks; otherwise keep both held.

`RUL140-A` remains `AWAITING_OWNER_AUTHORIZATION`; no runtime paths or symlinks were inspected. D2, D3 execution, RUL-130B, app/Bridge launch, T10-B1, host/security changes, canonical-main mutation, engineering integration, product acceptance, and Gate promotion remain held. RUL-059/RUL-060 remain unresolved. No operational qualification or useful-media-retrieval claim follows from this candidate.
