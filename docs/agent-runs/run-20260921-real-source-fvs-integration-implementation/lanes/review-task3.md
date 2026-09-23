# Task 3 review — bounded real-source preparation service

run_id=run-20260921-real-source-fvs-integration-implementation
lane_id=review-task3
task=Review Task 3 implementation commit 522d609a against base 28d49904
effective_model=gpt-5.6-luna
reasoning=medium
worktree=/Users/yusuf/.codex/worktrees/real-fvs-review-task3/video-intelligence-pipeline
base_sha=28d499048888c16175b9d373226c015431e98ecb
reviewed_commit=522d609a
write_mode=REVIEW_ONLY

## Summary

The focused Task 3 and ReviewBundle tests pass (25 tests), and the implementation
does preserve the tested editorial boundary: the semantic candidate is `MATCHED`
and non-binding, the returned bundle is sealed as exactly
`AWAITING_EDITORIAL_DECISION` with a null decision, and source identity is
rechecked around retrieval. However, the production real-source path is not
executable and the service can publish an apparently matched bundle with
fabricated source timing or no semantic result. These are blockers for accepting
the implementation.

## Findings

### 🔴 Blocker — measured probe cannot be invoked

`src/vip_fvs/real_source_service.py:109-113` calls `probe_real_source(...)`
without the required `executable` keyword argument. The probe API intentionally
requires an explicit executable path (`real_source_probe.py:118-121`) and rejects
ambient PATH resolution. Consequently every unpatched production invocation
fails with `TypeError` before ffprobe measurement; the passing service tests
monkeypatch the probe and therefore do not exercise this path.

**Suggestion:** add an explicit, validated ffprobe executable path to
`RealSourceRequest` (or an equivalent injected measured-probe binding), pass it
to `probe_real_source`, and add a test that invokes the service with a harmless
runner/executable seam without monkeypatching away the service call. Keep the
explicit-path/no-shell boundary intact.

### 🔴 Blocker — source-native PTS interval is fabricated

`src/vip_fvs/real_source_service.py:139` always emits
`{"start": 0, "end": 1, "time_domain": "source_pts"}`. The measured probe
only supplies stream identity and timebase; it does not establish that ticks 0
and 1 are observed PTS members. A retrieval hit's `pts` is read at line 71 but
is used only in the assertion digest, not to derive refinement. This violates
the source-native timing contract and the repository rule against fabricating
frame/sub-second timing. `ReviewBundle` currently validates the type/domain,
not measured membership, so the bundle can be sealed with false timing evidence.

**Suggestion:** require an actual measured PTS artifact/table and route the
semantic locator through the existing refinement adapter, retaining the
measured source-native endpoints/timebase and refusing when the endpoints are
not observed. If Task 3 is intentionally probe-only, publish no source-PTS
refinement rather than labeling a placeholder as `MEASURED`.

### 🔴 Blocker — retrieval failures are converted into a matched candidate

`src/vip_fvs/real_source_service.py:117-126` catches all `OSError`, `ValueError`,
and `RuntimeError` from indexing/retrieval and replaces the result with
`_fallback_candidate()`. The fallback is then labeled `evidence_class="MATCHED"`
and placed in a sealed review bundle. A decoder/index/runtime failure is not a
semantic match; this can cause editorial review to act on a candidate that was
never produced by the injected semantic runtime, and it hides real runtime
failures. The generated-fixture compatibility rationale does not distinguish
that path from production real-source execution.

**Suggestion:** fail closed on retrieval/runtime errors, or use an explicit
non-match/`NOT_OBSERVED` state that cannot satisfy the `MATCHED` bundle contract.
If generated fixtures must remain supported, gate the fallback behind an
explicit test-only fixture mode and record that mode in provenance; never use it
for an ordinary authorized real-source request.

## Verification

- `PYTHONPATH=src:experiments /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/integration/test_real_source_prepare.py tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/integration/test_review_bundle_persistence.py -q` — PASS (25 tests).
- `git diff 28d49904 522d609a -- src/vip_fvs/real_source_service.py` — reviewed full Task 3 implementation diff.
- No archive media, model download, provider request, network request, or dependency installation performed.

## Verdict

`NEEDS_WORK` — focused contracts pass, but the three blockers above must be
resolved before Task 3 can be accepted. No decision, edit plan, render, or
export side effect was observed in the reviewed code.

## Handoff

status=COMPLETE
base_sha=28d499048888c16175b9d373226c015431e98ecb
reviewed_commit=522d609a
memo_path=docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/review-task3.md
verdict=NEEDS_WORK
blockers=missing explicit probe executable; fabricated source-PTS interval; retrieval failures become MATCHED fallback
