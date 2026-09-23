# Auth-diagnostics lane — preview-v2 failure observability

## Preflight tuple

- run: `run-20260921-real-preview-autonomous-remediation-v1`
- lane: `auth-diagnostics`
- worktree: `/private/tmp/remediation-auth-diagnostics`
- branch: `agent/run-20260921-real-preview-autonomous-remediation-v1/auth-diagnostics`
- declared base/head at start: `e31db3e1a88d5e97ca77e3f48166ee9611d2182a`
- effective executor: `Codex / gpt-5.6-luna / medium` (declared by parent task)
- mode: `REVIEW_ONLY`; writable path limited to this memo
- protected source `/Users/yusuf/Movies/kolaj-1-uzun.mp4`: not accessed
- real preview: not run; no provider/network/model activity

## Governing evidence and commands

Read `AGENTS.md`, `docs/INDEX.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`,
`src/gate3/AGENTS.md`, `src/vip_fvs/local_preview.py`, the preview-v2 failure and
authorization records, the prior diagnostic synthesis/candidate matrix, and the
adapter/CLI tests.

Commands and results:

1. `git status --short --branch && git rev-parse HEAD` — clean lane,
   `HEAD=e31db3e1a88d5e97ca77e3f48166ee9611d2182a`.
2. `PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/vip_fvs/unit/test_local_preview.py tests/vip_fvs/integration/test_real_preview_cli.py tests/vip_fvs/adversarial/test_local_preview_authority.py` — **12 passed** in 0.41 s; synthetic doubles only.
3. Static source inspection confirms render failure mapping at
   `src/vip_fvs/local_preview.py:383-388`: nonzero FFmpeg returns include
   `_failure_detail`, while code-zero/invalid temp output collapses to
   `output_state=missing_or_invalid`.

The owner-run v2 record (`docs/agent-runs/run-20260921-preview-debug-v1/preview-v2-execution-failure.md`)
preserves only `RENDER_FAILED: output_state=missing_or_invalid`, no output, and
the unchanged source digest. It does not preserve return code, stderr digest or
excerpt, argv/configuration, temporary-path state, byte count, or exception
identity. Therefore the v2 causal signature remains unresolved.

## Exact evidence fields needed on every subprocess boundary

The stable public refusal prefix (`RENDER_FAILED`, `PROBE_FAILED`,
`OUTPUT_PROBE_FAILED`) should remain unchanged. Add a bounded, attempt-scoped
diagnostic record behind it (or attach an equivalent structured object to the
exception) with these fields:

| Field | Required value / reason |
|---|---|
| `run_id`, `producer_attempt_id`, `authorization_digest`, `plan_digest` | Bind the observation to one authorized attempt and prevent cross-run interpretation. |
| `phase` and `invocation_index` | One of `INPUT_PROBE`, `RENDER`, `OUTPUT_PROBE`; distinguishes which subprocess failed. |
| `tool_path`, `tool_sha256`, `tool_config_digest` | Proves which declared executable/configuration was actually invoked. |
| `argv_digest` plus redacted argv metadata | Exact invocation identity without leaking unrestricted source paths; retain option names, stream index, PTS/filter, output role and a path digest/basename. |
| `returncode` (nullable), `exception_type` (nullable), bounded `exception_detail` | Separates process failure from launch/timeout/runner exceptions. |
| `stdout_sha256`, `stderr_sha256`, bounded UTF-8 `stderr_excerpt` | Preserves parser/tool diagnostics while capping sensitive/unbounded output. Empty streams must still record their digest. |
| `timeout_seconds`, elapsed duration (if available) | Distinguishes timeout/kill behavior from ordinary nonzero exit. |
| `temporary_output`: `path_role`, `exists`, `is_file`, `byte_count`, `within_authorized_root` | Directly distinguishes pre-created-path refusal, absent output, zero-byte output, oversize output, and path escape. Do not persist arbitrary full temp paths. |
| `output_limit_bytes`, `output_probe_attempted` | Makes the current `code == 0` invalid-output branch auditable and tells whether failure happened before output probing. |
| `source_sha256_before`, `source_byte_count_before`, post-check fields when reached | Confirms source integrity and whether the attempt progressed to the recheck. |
| `cleanup_observed` and final temp/final-path state | Demonstrates whether the `finally` cleanup ran and whether publication was attempted. |

At minimum, the owner-v2 ambiguity requires `phase`, `returncode`,
`stderr_sha256`, bounded `stderr_excerpt`, `argv_digest`, temporary existence and
byte count, `output_limit_bytes`, and `output_probe_attempted`. Preserve the full
structured record as a local failure artifact keyed by the attempt; do not put
raw stderr or full source paths into a sealed success receipt.

## Can this instrumentation be added within authority?

**Yes, narrowly:** recording bounded diagnostics at the existing
`LocalPreviewAdapter` subprocess seam and exposing them only on failure is
within the owner-approved local/synthetic remediation envelope, provided it does
not change authorization decisions, timing policy, source bytes, tool argv, or
the success receipt schema. It is an observability/TDD change, not a new
provider, model, archive, or production capability.

**Boundary:** changing `PreviewArtifact`, `real_preview_receipt.v1.json`,
verifier/QC contracts, or adding a durable failure-artifact schema would alter
downstream contracts. Treat those as a separate explicit contract decision
unless the parent task already grants that path. The minimally safe first step
is an internal immutable diagnostic value attached to `PreviewRefusal` (or a
side-channel callback supplied by tests), with the existing `str(exc)` stable
for callers.

## Bounded RED test surface

Add tests against synthetic files and injected runners only. They should initially
be RED against the current implementation and become GREEN with the smallest
instrumentation:

1. **Nonzero render:** runner returns code 234 and bounded stderr; assert
   `RENDER_FAILED` remains stable and structured diagnostics preserve code 234,
   stderr digest/excerpt, render argv digest, `temp.exists == true` and
   `temp.byte_count == 0` (the current pre-created-temp state).
2. **Code-zero, missing output:** runner returns code 0 without creating the
   temp file; assert `output_state=missing_or_invalid`, `returncode == 0`,
   `exists == false`, and `output_probe_attempted == false`.
3. **Code-zero, zero-byte output:** runner leaves/creates an empty temp file;
   assert the same stable refusal plus `exists == true`, `byte_count == 0`.
4. **Oversize output:** runner writes `max_output_bytes + 1`; assert the
   diagnostic captures the measured byte count and configured cap.
5. **Launch/timeout exception:** runner raises `OSError` or timeout; assert
   nullable return code, exception class/detail, and no fabricated stderr.
6. **Output-probe nonzero:** render creates bounded bytes, output probe returns
   nonzero; assert `phase=OUTPUT_PROBE`, its own return/stderr fields, and
   `output_probe_attempted == true`.
7. **Cleanup invariant:** for each failure above, assert no `.tmp` remains and
   no final preview is published. This is local filesystem state only.

Keep this as one focused unit test module or a small extension to
`tests/vip_fvs/unit/test_local_preview.py`; do not invoke actual owner media.
The existing fake-runner tests prove lifecycle control flow but currently do not
assert these structured failure fields.

## Hypotheses and blockers

- `H1 TEMP_PATH_HAZARD`: `mkstemp` pre-creates an empty output pathname and
  FFmpeg is invoked without `-y`; prior synthetic evidence reproduced a
  “File already exists. Exiting.” refusal. **MEASURED synthetic; production
  attribution NOT_OBSERVED.**
- `H2 ZERO_CODE_INVALID_OUTPUT`: v2’s committed stable detail is compatible
  with FFmpeg returning zero while no usable temp output is produced (including
  a header-only/empty-selection outcome or wrapper normalization).
  **Production return code/state NOT_OBSERVED.**
- `H3 V1_RATIONAL_PARSE`: the earlier stream-copy command’s rational `-ss/-to`
  syntax failed with return code 234; this explains v1, not the changed v2
  command. **Confirmed from committed/synthetic evidence; not a v2 explanation.**
- `H4 TIMING_REPRESENTABILITY`: decode/trim may select no frame or fail the
  exact duration assertion for non-frame-aligned intervals. **Synthetic hazard;
  source-frame membership NOT_OBSERVED.**

Blockers: no owner-authorized rerun or direct inspection of the protected source
was permitted in this lane; the existing v2 record cannot be retroactively
reconstructed. Any real-source retry requires a fresh authorization/attempt and
must first land the observability RED→GREEN change if the goal is causal
diagnosis.

## Verdict

`AUTH_OBSERVABILITY_DIAGNOSTIC_COMPLETE; V2_CAUSAL_SIGNATURE_UNRESOLVED; BOUNDED_INSTRUMENTATION_WITHIN_AUTHORITY; REAL_RERUN_BLOCKED`

Changed path: this memo only. No implementation, schema, source, or test file
was modified.
