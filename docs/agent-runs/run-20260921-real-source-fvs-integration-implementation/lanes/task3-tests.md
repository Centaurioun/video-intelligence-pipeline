# Lane task3-tests — real-source preparation RED tests

## Identity and preflight

- run_id: `run-20260921-real-source-fvs-integration-implementation`
- lane_id: `task3-tests`
- task: Task 3 RED tests for measured real-source preparation
- effective_model: `gpt-5.6-luna`
- reasoning: `medium`
- worktree: `/Users/yusuf/.codex/worktrees/real-fvs-task3-tests/video-intelligence-pipeline`
- branch: `agent/run-20260921-real-source-fvs-implementation/task3-tests`
- base_sha: `c5dc34e3f159412befa3f51883d7fe0705473698`
- write_mode: `CANDIDATE_WRITE`
- allowed_paths: `tests/vip_fvs/unit/test_real_source_service.py`, `tests/vip_fvs/integration/test_real_source_prepare.py`, this memo
- preflight: PASS; branch/worktree and exact base verified, no pre-existing changes observed
- prohibited activity: no real/archive media, model download, provider/network request, or dependency installation

## Tests added

1. `unit/test_real_source_service.py`
   - requires an explicit authorization before probe/runtime/retrieval calls;
   - rejects a real path that would route through `_synthetic_probe`;
   - uses a checked deterministic injected semantic runtime (no fake fallback);
   - requires source identity re-check/mutation quarantine between measured probe and refinement.
2. `integration/test_real_source_prepare.py`
   - generated `.mp4`-named bytes and injected measured `RealSourceProbeBinding`;
   - asserts the service chain publishes a `ReviewBundle` sealed as
     `AWAITING_EDITORIAL_DECISION` with null decision;
   - asserts candidate evidence is `MATCHED` and non-binding;
   - asserts refinement is `MEASURED`, source-native `source_pts`, and retains measured timebase;
   - asserts synthetic probe is never reached and presentation remains display-only.

The tests establish the expected service symbols `RealSourceRequest`,
`RealSourcePreparationRefusal`, and `prepare_real_source`; the implementation
lane may preserve these names or provide a narrow compatibility alias while
keeping the observable contract unchanged.

## Verification

- `python3 -m py_compile tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/integration/test_real_source_prepare.py` — PASS.
- `git diff --check` — PASS.
- Focused pytest — NOT RUN: lane interpreter reports `No module named pytest`.
- Expected RED at frozen base: `vip_fvs.real_source_service` is not yet present; no implementation was added in this lane.

## Handoff

- candidate_paths: `tests/vip_fvs/unit/test_real_source_service.py`, `tests/vip_fvs/integration/test_real_source_prepare.py`, this memo
- verdict: `HANDOFF_READY`
- blockers: pytest unavailable; real-source service symbols intentionally absent at RED base
- commit: recorded after verification in this lane
