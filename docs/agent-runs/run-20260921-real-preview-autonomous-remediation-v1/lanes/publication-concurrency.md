# Publication/concurrency review — LocalPreviewAdapter

## Identity and preflight

- run_id: `run-20260921-real-preview-autonomous-remediation-v1`
- lane_id: `publication-concurrency`
- repository_root: `/private/tmp/remediation-publication-concurrency`
- worktree_path: `/private/tmp/remediation-publication-concurrency`
- branch: `agent/run-20260921-real-preview-autonomous-remediation-v1/publication-concurrency`
- base_sha/head at preflight: `e31db3e1a88d5e97ca77e3f48166ee9611d2182a`
- effective model/reasoning: `gpt-5.6-luna / medium`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/publication-concurrency.md`
- scope: synthetic/local-only review; no protected source, real preview, provider, network, or model execution

## Files and contract surfaces inspected

Read `docs/INDEX.md`, `docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, `src/vip_fvs/local_preview.py`,
the local-preview unit/adversarial tests, and the prior synthetic lifecycle
diagnostic (`docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/lanes/lane-02-filesystem-lifecycle.md`).

## Findings

### Publication collision: no load-bearing concurrency defect

The adapter derives one final path from the validated basename-only plan ID
(`local_preview.py:364-370`) and creates each temporary file with `mkstemp`
under the authorized output root (`:371-372`). Publication uses `os.link(temp,
final)` (`:414-418`), which is an exclusive same-filesystem create: one
concurrent writer can win, while a loser receives `OUTPUT_EXISTS`; neither
writer can replace or truncate the winner. The `finally` block removes only
the losing/successful writer's own temporary pathname (`:427-428`). This is
the correct no-clobber behavior for immutable preview artifacts.

I ran a synthetic two-thread hard-link race with two distinct temporary files
and different byte payloads. Observed result: exactly one `winner`, one
`collision`, final size 1024 bytes with the winning payload, and no remaining
temporary files. This directly exercises the publication primitive without
invoking media tools.

Different plan IDs produce distinct final names; same plan ID with different
attempts intentionally collides. There is no check-then-`os.replace` window
and no final-path overwrite. A caller able to write the authorized output root
can still pre-place a same-named file, but the safe outcome is refusal rather
than clobbering; distinguishing attacker/stale/legitimate occupancy is not
required for this local boundary.

### Output-root and source/output separation

The caller-provided root must be absolute and exactly equal to the authorized
`Path` (`:264-267`), then is created if absent (`:268`). Source must be a file
and must not resolve inside the output root (`:269-270`); final output is also
checked with `_inside` after plan-ID validation (`:364-370`). This prevents
ordinary source/output role collision and traversal through a plan ID.

The residual risk is a TOCTOU mutation of the output-root directory/symlink by
another process after validation. The adapter is not a multi-tenant hostile
filesystem service, and adding locking/ownership checks would expand the
authorization and platform contract. No load-bearing fix is justified for
this review scope. Existing behavior should remain explicitly tested.

### Cleanup

All render/probe/publication failures after temporary creation pass through the
`finally` unlink (`:379-429`), and publication success unlinks before return
(`:419`). `missing_ok=True` makes cleanup idempotent. Process termination,
power loss, and external deletion are not covered by Python `finally`; a stale
temp janitor would be a separate retention/operations decision, not a narrow
concurrency patch.

### Separate load-bearing lifecycle bug (outside publication concurrency)

`mkstemp` leaves an existing empty pathname, and that pathname is passed to
FFmpeg without `-y` (`:371-378`). Real FFmpeg refuses an existing output path;
the prior synthetic lifecycle lane measured this using generated local media.
The in-memory runner tests do not model that behavior. This is a genuine
load-bearing TDD seam, but it is not a publication collision defect and should
be tracked separately to avoid conflating remediation scopes.

Minimal TDD seam if authorized: inject a runner that refuses a pre-existing
output path, assert current `RENDER_FAILED`, then change temporary allocation
to a private temporary directory plus a non-existent child output name (retain
size/output-probe/source-recheck/exclusive hard-link publication), and assert
the child is created and the private directory is cleaned on success and all
refusal paths. Do not change final publication to `os.replace` or `-y` the
authoritative final path.

## Checks

- `git status --short --branch` and `git rev-parse HEAD`: clean isolated branch at the exact requested base before memo work.
- Synthetic Python hard-link race: one winner/one collision, winner bytes preserved, temporary names cleaned.
- `pytest -q tests/vip_fvs/unit/test_local_preview.py tests/vip_fvs/adversarial/test_local_preview_authority.py tests/vip_fvs/integration/test_real_preview_cli.py`: could not run because this checkout has no `pytest` executable and bundled `/opt/homebrew/bin/python3` has no `pytest` module (`command not found: pytest`, `No module named pytest`). No dependency installation was attempted.

## Verdict

`PASS_WITH_NO_PUBLICATION_CONCURRENCY_FIX; EXISTING_HARD_LINK_PUBLICATION_IS_LOAD_BEARING_SAFE; SEPARATE_PRECREATED_FFMPEG_TEMP_PATH_REMAINS_LOAD_BEARING_AND_NEEDS_OWNER-AUTHORIZED_TDD_FIX`

No canonical source/test files were changed. Detailed findings are synthetic
or source-inspection evidence only; real/protected preview behavior is
`NOT_OBSERVED`.

