# Exact developer-local real semantic pilot v1 ledger

- Run: `run-20260921-local-semantic-real-pilot`
- Packet: `VIP-LOCAL-SEMANTIC-REAL-PILOT-V1-20260921`, immutable packet commit `a07f04686ca572821cacc55802fd7acc15e3ef9b`
- Execution branch: `experiment/local-semantic-real-pilot-v1`
- Start execution SHA: `c74a5206bb234b4168a4058d081a7d7bc6d827cf`
- Canonical main start/end target: `ec2a223cb127852bc3f1f1e1841bc04a9a66e56f`; canonical main was not modified.
- Pre-existing main untracked state preserved: `.agents/`, prior agent-run directories, `video-intelligence-pipeline-prompt.md`.
- Final execution SHA: `cc50175414b7ce78da591f693d0e572d64678876`; `origin/experiment/local-semantic-real-pilot-v1` matches.
- A child-lane orchestration leak temporarily advanced local `main` to `83c298557ee787c06871e705810cd6ba4724eb4d`; that tip and its eight memo commits were preserved at `preserve/run-20260921-local-semantic-real-pilot-canonical-main`, then the canonical `main` ref was restored to `ec2a223cb127852bc3f1f1e1841bc04a9a66e56f` with an old-tip guard. The child-created memo files remain intact in the original main worktree and were not deleted.

## Authorization and preflight

- Exact source `/Users/yusuf/Movies/kolaj-1-uzun.mp4` SHA-256 matched before processing: `3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`.
- Authorized model root, weights digest, processor assets, runtime, index root, output root and stages validated; MPS was freshly available.
- `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` were set. The temporary `sandbox-exec` deny-network probe could not execute even `/bin/echo`; therefore OS-level denial is `NOT_OBSERVED`, and only structural local-only controls are claimed.
- No provider request, model download, or unauthorized media access was observed.

## Index/query measurements

- Exactly one real persistent index build ran, against the exact source file, with MPS and fixed 4.5-second sampling.
- Generation: `648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508`; space: `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`.
- 59 rows, row range `[0,59)`, wall time 52.55 s, one indexed source.
- Two equivalent seven-query invocations were byte-identical, including ranking, row IDs, integer PTS, timebase, thumbnail identity, and scores.
- Frozen anchor labels: `STRONG=7`, `USEFUL=0`, `WEAK=0`, `MISS=0`, `NOT_OBSERVED=0`; pilot proceed signal `PASS`.

## Refinement and debugging

- All seven Top-1 hits were refined with measured source-native integer PTS and `first_strictly_after`; all seven were binding-eligible and retained source SHA equality before/after.
- A real refinement failure exposed two bounded parser defects: large-size BMFF boxes were rejected, and reordered presentation PTS were exposed in decode order. Minimal fixes were applied in `src/gate3/container.py`; the approved model-root revision validation was minimally extended in `experiments/persistent_local_index/local_model.py` to accept an exact revision encoded by the immutable root basename.
- Targeted regression verification after fixes: 26 tests passed; local-model/CLI regression set before the parser fix: 41 tests passed.

## Disposition

- Technical path and safety invariants passed.
- Usefulness proceed signal was met (seven strong, zero weak, zero miss), so terminal disposition is `PASS`.
- No exact-boundary, frame-accurate cut, Gate-1, archive-generalization, or visual-observation claim is made.
