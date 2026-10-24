# Gate 3 — First-Wave Editorial Source-to-QC Readiness Trace

**Scope:** G3.1.5 and G3.2.1, read-only inspection, no real-media execution.  
**Baseline:** `main@f0d8d7c162cbc172c2965da477ce2d6f588d5095`.  
**Status:** `CODE_PATH_PARTIALLY_TRACED`; synthetic end-to-end run on this candidate and authentic V1 source/preview `NOT_OBSERVED` in this read-only inspection.

## Existing chain verified against repository source

| Stage | Current code surface | Evidenced status |
|---|---|---|
| CLI entrypoints | `src/vip_fvs/cli.py` blob `9a95b7078f9f238cee48657746e2de0aca18f451`: `run`, `index-local`, `query-local`, `query-multi`, `prepare-real`, `resume-real`, `preview-real` | Implemented CLI plumbing; not a new production export |
| Candidate → source revision | `src/vip_fvs/real_source_service.py` blob `c6aafbcad9c48a9e3f4dec54cf2894e9f72e06f0`: `prepare_real_source`, `_source_sha`, candidate/stream refinement | Source identity path exists, not claimed verified for every real codec |
| Snapshot and timing | `src/vip_fvs/source_snapshot.py` blob `68688b76adf7d3a466d031e4eb17a87673395a9d`: `SourceSnapshotStore`, `_open_regular_nofollow`, `_read_snapshot_bytes`, immutable evidence; code merged #146/#148 | Exact source-native temporal binding and bounded snapshot-reading code exists |
| Exact interval refinement | `src/vip_fvs/real_source_service.py`: `_frame_presentation_pts`, `_source_pts_interval`; `src/gate3/refinement.py` | Presentation PTS authoritative, no FPS multiplication |
| Human decision/edit plan | `src/vip_fvs/cli.py`: `resume-real` and `src/gate3/{editorial,plan}.py` | Versioned human decision/plan interfaces exist; full live user journey not independently executed here |
| Nonproduction preview | `src/vip_fvs/cli.py`: `preview-real`; `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py`, `test_real_preview_cli.py` | Generated-fixture real-tool *tests exist*; not evidence of authorized protected archive success |
| QC status | `src/vip_fvs/real_preview_qc.py` blob `ac71d7aafe4c60af50ab163514a5eec22eace2be`: `TechnicalQC.evaluate` | `production_eligible=False`, `export_eligible=False` even if nonproduction QC `PASS` |
| Synthetic adapter | `src/gate3/render_adapter.py` blob `95a2e4ab3de2d3cfb479bd650b3e25eaa4fade8a` is `SYNTHETIC_TEST_HARNESS` | Must never be called a production renderer |

## Deliberate missing proof

- No source/toolchain execution in the current agent environment; generated-fixture and full Gate-3 suite results `NOT_OBSERVED` in this specific inspection (previous CI smoke success is not end-to-end real).
- No reviewed permitted local ballet media, actual frame-PTS editorial accept/revise, real audio/visual human observation or final output.
- `G3.4` production export contract and real output approval are later separately authorized work, **not** automatically supplied by `preview-real` or `TechnicalQC`.
- The code path contains several legal existing entrypoints; do not invent a new dashboard, editor plugin, or generic pipeline wrapper until a demonstrated product gap requires it.

## Narrow pilot design, NOT approval/execution

1. One or more owner-designated already-local **nonprotected** performance-arts video excerpts with explicit source inventory, stream and digest, plus separate candidate/attempt output directories. Source remains immutable.
2. V1 selected model already locally available, with exact frozen model identity; explicit approval required before real inference.
3. Editor asks one ordinary visual query, inspects retrieved `MATCHED` windows and selects one candidate.
4. System measures source-native presentation PTS/timebase; editor accepts/rejects/revises, creates versioned plan; no nominal FPS-to-frame arithmetic.
5. Under separate authorization, `preview-real` creates a nonproduction preview; independent technical and human A/V QC, verifiable receipt and immutable source digest.
6. Maintain separation from Gate-0 held-out corpus/labels. Failure or unknown proof must be labeled `BLOCKED`/`NOT_OBSERVED`, not passed.

## Next independently READY tasks

- **READY_READ_ONLY —** inspect the actual end-to-end CLI invocation/fixture tests and record exact runnable synthetic commands and any genuine missing handoff contract.
- **READY_SYNTHETIC after environment verification —** execute single synthetic chain; if defect found, systematic-debugging and TDD in its own isolation.
- **DEPENDENT + A —** one carefully bounded V1 real-source pilot when Owner declares actual permitted media/model/FFmpeg/read-write envelope.
- **FUTURE_DEPENDENT + A —** production export and genuine A/V QC after bounded preview evidence; never upgrade preview success.

**Done condition:** code path is partially traceable and scoped pilot requirements are explicit; G3.1.5 and G3.2.1 remain unchecked until full synthetic entrypoint and actual pilot input specification are accepted.
