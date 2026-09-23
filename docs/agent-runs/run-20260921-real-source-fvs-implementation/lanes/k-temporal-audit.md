# Lane memo — temporal authority audit

## Identity and preflight

- run_id: `run-20260921-real-source-fvs-implementation`
- lane_id: `k-temporal-audit`
- task: audit current refinement/PTS/timebase/preview timing patterns and enumerate exact tests for real-source temporal authority
- effective_model: `gpt-5.6-luna`
- reasoning: `medium`
- repository_root: `/Users/yusuf/.codex/worktrees/real-fvs-k-temporal-audit/video-intelligence-pipeline`
- worktree_path: `/Users/yusuf/.codex/worktrees/real-fvs-k-temporal-audit/video-intelligence-pipeline`
- branch: `agent/run-20260921-real-source-fvs-implementation/k-temporal-audit`
- base_sha: `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
- head_sha: `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260921-real-source-fvs-implementation/lanes/k-temporal-audit.md`
- preflight_result: `PASS`; branch is not `main`, worktree is the assigned isolated worktree, and observed HEAD equals expected base.
- starting_status: clean (`git status --short --branch` showed only the assigned branch line).

## Scope and evidence inspected

Read the repository reading order (`docs/INDEX.md`, project charter/current handoff),
subagent lane protocol, Gate-0 implementation specification temporal section, the
real-source implementation packet at commit `1cd71d61`, and these implementation/test
surfaces at the frozen base:

- `src/vip_fvs/refinement_adapter.py`
- `src/vip_fvs/source_adapter.py`
- `src/vip_fvs/coordinator.py`
- `src/gate3/container.py`, `src/gate3/refinement.py`, `src/gate3/pts.py`, `src/gate3/temporal.py`, `src/gate3/rational.py`
- `src/gate3/render_adapter.py` (synthetic-only; no real preview adapter exists at this base)
- `tests/vip_fvs/adversarial/test_temporal_authority.py`
- `tests/vip_fvs/unit/test_refinement_adapter.py`
- `tests/vip_fvs/fixtures/materialize.py` and checked-in CFR/VFR recipes
- real-source packet invariants: explicit ffprobe, measured timebase, presentation PTS,
  B-frame order, source rehash, separate `LocalPreviewAdapter`, integer PTS + exact
  timebase timing, argv-only local ffmpeg, atomic output, and before/after digest.

## Current temporal patterns and implications

1. `gate3.container.parse_iso_bmff_timing` computes presentation PTS from decode DTS
   (`stts`) plus composition offsets (`ctts`), retains presentation order, reports DTS
   and reorder facts, and rejects unsupported/ambiguous edit-list and multi-video-track
   shapes. This is the correct authority seam for a real source, but its contract must
   be tested with actual generated media bytes rather than only a descriptor recipe.

2. `vip_fvs.refinement_adapter.refine_retrieval_candidate` rehashes the named source
   before and after measurement, constructs `PtsTable(TimeBase(1, measured_timescale),
   measured_pts_ticks)`, and forwards integer `requested_pts` to Gate-3 refinement. It
   correctly refuses non-integer endpoints and never multiplies nominal FPS. The
   retrieval hit's timebase/PTS is provenance only; measured timebase wins.

3. The adapter currently receives `stream_index` separately from
   `selected_stream_index`; a real-source caller must bind these identities explicitly.
   Parsing one selected stream while refining another must fail closed, and omitted
   selection must not become an accidental “first stream” authority. Real prepare tests
   should assert the selected stream index and measured timebase in the persisted record.

4. `source_adapter._synthetic_probe()` is intentionally a synthetic inventory seam.
   It must not be reachable from the real-source path. Real prepare needs an argv-only
   ffprobe/probe adapter, retained raw plus canonical probe evidence, explicit selected
   video stream, and digest/byte recheck. A test that merely supplies a fake probe result
   is insufficient for real-source acceptance.

5. Existing `tests/vip_fvs/adversarial/test_temporal_authority.py` proves useful seam
   behavior (nonuniform PTS, measured timebase precedence, selected-stream forwarding,
   semantic non-binding, integer endpoint refusal). Existing
   `tests/vip_fvs/unit/test_refinement_adapter.py` proves source mutation refusal and
   measured nonuniform PTS. These tests do not yet prove B-frame composition ordering,
   real ffprobe invocation restrictions, preview command timing, atomic output, or
   preview output byte attribution.

6. `gate3.render_adapter.SyntheticRenderAdapter` is intentionally a synthetic test
   harness and emits a non-media marker artifact. It must remain untouched and must not
   be reused or relaxed for real preview. The packet explicitly requires a distinct
   `LocalPreviewAdapter`; at the frozen base no such adapter is present, so preview timing
   is `NOT_OBSERVED` and no real-preview claim is supportable.

7. Exact source interval semantics remain half-open and source-native. Any preview
   filter must derive `start`/`end` from integer PTS and the measured rational timebase;
   converting through binary float, nominal FPS, or a semantic timestamp is a protocol
   defect. For B-frames, presentation order and PTS—not decode order/DTS—govern the
   interval.

## Exact real-source temporal-authority test matrix

These are the minimum focused tests to add/run in the implementation-owned test files;
names are proposed stable identifiers and should be mapped to the packet's final paths.

### Probe and measurement

- `test_real_probe_uses_argv_only_and_explicit_selected_video_stream`: monkeypatch the
  subprocess boundary; reject shell strings, URLs, and implicit stream selection; assert
  selected stream and measured `time_base` are retained.
- `test_real_probe_retains_raw_and_canonical_evidence`: raw ffprobe JSON and canonical
  digest/record must both persist and be linked to source revision/run/attempt.
- `test_real_probe_refuses_url_protocol_and_network_locator`: HTTP/HTTPS/file-like URL
  and protocol-bearing locator fail before ffprobe/tool invocation.
- `test_real_probe_refuses_malformed_or_ambiguous_timing`: malformed PTS/timebase,
  absent selected stream, and multiple eligible video streams produce named refusal.
- `test_real_probe_rechecks_source_sha_and_bytes`: mutation between initial probe and
  refinement/prepare fails closed; changed byte count or digest cannot be hidden by a
  valid second probe.

### PTS/timebase/refinement

- `test_real_refinement_uses_measured_timebase_not_hit_timebase`: a hit declaring 1/25
  against a measured 1/90000 source must persist 1/90000 and exact integer ticks.
- `test_real_refinement_preserves_presentation_pts_for_b_frames`: generated `ctts` media
  with PTS != DTS must bind in presentation order and never use decode-order timestamps.
- `test_real_refinement_rejects_unsupported_ctts_or_edit_list`: unsupported composition
  offset version, empty/multi-segment/negative-origin edit list, and negative PTS fail
  closed with named reasons.
- `test_real_refinement_rejects_cross_stream_binding`: selected stream, refinement
  stream, and persisted measurement stream must be identical exact non-negative integers.
- `test_real_refinement_rejects_noninteger_or_float_endpoint`: bool/float/decimal
  endpoints, seconds, or nominal-FPS-derived values are refused before Gate-3 invocation.
- `test_real_refinement_rehashes_named_original_source_not_generated_copy`: the real
  path is measured directly; no `source-native` synthetic replacement or detached
  descriptor can create binding authority.
- `test_real_refinement_recomputes_stream_tail_from_measured_duration`: tail endpoint is
  admitted only with matching measured `duration_ts`/frame count; mismatch is not guessed.
- `test_real_refinement_preserves_duplicate_pts_with_deterministic_tie_key`: equal PTS
  retains decoder ordinal/source identity and does not collapse rows or silently choose a
  later minimum.

### Preview timing and output authority

- `test_local_preview_requires_current_exact_authorization`: missing, stale, revoked, or
  digest-mismatched preview authorization fails before any ffmpeg/tool invocation.
- `test_local_preview_refuses_production_or_export_scope_before_tool_call`: production,
  export, or protected-media scope is rejected before process creation.
- `test_local_preview_uses_argv_only_and_forbids_caller_filters`: command is an explicit
  local argv; shell strings, caller-supplied filters/options, and network protocols are
  rejected.
- `test_local_preview derives filter timing from_integer_pts_and_exact_timebase`: for
  non-unit timebase and VFR/B-frame fixtures, expected trim bounds derive from rational
  PTS; assert command does not contain nominal-FPS arithmetic or semantic seconds.
- `test_local_preview_uses_half_open_source_interval`: start is inclusive and end is
  exclusive, including exact-boundary frame cases.
- `test_local_preview_rehashes_source_before_and_after_execution`: mutation during
  preview fails closed and output is not accepted.
- `test_local_preview_writes_atomically_and_attests_output_bytes`: temporary output is
  atomically replaced only after successful local tool exit; byte count/SHA are measured
  from bytes actually written and persisted.
- `test_local_preview_is_distinct_from_synthetic_render_adapter`: real preview never
  dispatches through or changes the admission rules of `SyntheticRenderAdapter`.
- `test_preview_receipt_links_refinement_mapping_authorization_and_output_exactly`: the
  real receipt carries exact digest cross-links and truthful execution state, with no M3,
  synthetic-suite, visual, or audio claimability fields absent observations.

### Integration/replay

- `test_real_prepare_to_preview_round_trip_preserves_integer_pts_and_timebase`: persisted
  ReviewBundle/decision/plan/placement/mapping/preview readback is byte/digest-consistent.
- `test_real_preview_resume_is_idempotent_and_stale_plan_refused`: same dependency digest
  resumes deterministically; changed source/refinement/authorization creates stale/refusal
  rather than silently reusing timing.
- `test_no_real_media_execution_in_implementation_suite`: all implementation tests use
  generated local media and injected semantic seams; historical developer/archive paths
  are not opened or decoded.

## Execution note

Attempted focused command:

```text
python -m pytest tests/vip_fvs/adversarial/test_temporal_authority.py tests/vip_fvs/unit/test_refinement_adapter.py tests/gate3/test_fvs_synthetic.py -q
```

Result: `python` command unavailable. Retried with `python3`; result was
`No module named pytest`. No tests were claimed as run. No real media, provider, model,
network, or package installation was performed.

## Findings / disposition

- `FINDING-T1 (HIGH)`: the real-source path must use measured, explicitly selected stream
  timing and must not route through `_synthetic_probe`, descriptor PTS, or generated
  `source-native` media. Enforce with the probe/refinement tests above.
- `FINDING-T2 (HIGH)`: preview timing authority is currently absent at this base because
  only `SyntheticRenderAdapter` exists. Implement/verify a separate authorization-gated
  `LocalPreviewAdapter`; do not claim preview timing until its rational PTS tests pass.
- `FINDING-T3 (MEDIUM)`: current seam tests do not cover B-frame PTS/DTS, duplicate-PTS
  tie identity, tail duration consistency, atomic output, or before/after preview source
  mutation. These are required blockers for real-source temporal acceptance.

Unresolved: exact final implementation paths and ffprobe/ffmpeg wrapper API are
`NOT_OBSERVED` at frozen base; the parent implementation lane should map the proposed
test identifiers to the approved packet paths without widening scope.

## Final verdict

`TEMPORAL_AUTHORITY_TEST_PLAN_REQUIRED`: existing Gate-3 refinement primitives are
source-native and mostly fail-closed, but real-source temporal authority and preview
timing remain unimplemented/unverified; accept no real-source/preview claim without the
focused matrix and explicit no-real-media boundary checks above.

Candidate files changed: this memo only.
Candidate head SHA and memo commit SHA: recorded after commit below.
