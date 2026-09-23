# temp-lifecycle lane memo

## Identity and preflight

- Run/lane: `run-20260921-real-preview-autonomous-remediation-v1/temp-lifecycle`
- Task: trace temporary-output creation/publication/cleanup in `LocalPreviewAdapter` and its tests; review-only lifecycle diagnosis.
- Effective model/reasoning: `gpt-5.6-luna` / `medium` (declared by parent).
- repository_root=`/private/tmp/remediation-temp-lifecycle`
- worktree_path=`/private/tmp/remediation-temp-lifecycle`
- branch=`agent/run-20260921-real-preview-autonomous-remediation-v1/temp-lifecycle`
- base_sha=`e31db3e1a88d5e97ca77e3f48166ee9611d2182a`
- head_sha (start)=`e31db3e1a88d5e97ca77e3f48166ee9611d2182a`
- write_mode=`REVIEW_ONLY`
- allowed_write_paths=`docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/temp-lifecycle.md`
- Initial status: clean worktree; no canonical or protected media access.

## Read scope

Read `AGENTS.md`, `docs/INDEX.md`, the subagent and sync protocols,
`src/vip_fvs/local_preview.py`, `tests/vip_fvs/unit/test_local_preview.py`,
`tests/vip_fvs/adversarial/test_local_preview_authority.py`, and prior diagnostic
evidence in `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/`.
No source or test file was changed.

## Lifecycle trace

`LocalPreviewAdapter.render_preview()` validates authorization, source/root
separation, tool identity/configuration, timing evidence, and source digest before
creating `final = root / f"{plan_id}.preview.mp4"` (lines 364–370).

At lines 371–372 it calls `tempfile.mkstemp(..., dir=root)`, closes the descriptor,
and passes the still-existing empty pathname to FFmpeg. The FFmpeg argv (374–378)
contains `-nostdin` but no `-y`. Thus a normal FFmpeg invocation sees an existing
output path and can decline to open it. The adapter then checks return code and
temp-file existence/size (384–387), probes the temp output (388–409), rechecks
source bytes (410–412), and only then publishes via `os.link(temp, final)`
(413–419). `os.link` intentionally refuses to overwrite an existing final and
maps the collision to `OUTPUT_EXISTS`. The `finally` at lines 427–428 unlinks the
temp path on Python-level success/refusal/exception, including publication races.

The injected unit `Runner` writes to `Path(argv[-1])` without modeling FFmpeg's
existing-output behavior, so the principal test exercises Python sequencing but
cannot catch the pre-created-path hazard. Existing tests also do not run the
adapter against real FFmpeg or assert temp cleanup/publication races.

## Safe synthetic diagnostics

All diagnostics used generated lavfi media under `/tmp`; no protected source,
provider, network, model, cloud, or repository product output was used.

### D1 — existing versus non-existing FFmpeg output

Environment: `/opt/homebrew/bin/ffmpeg`, version `9.0.1` (2026-09-21).
Command shape:

```sh
E=$(mktemp -d /tmp/temp-lifecycle-XXXXXX)
ffmpeg -v error -f lavfi -i color=c=red:s=64x64:r=25:d=2 \
  -c:v libx264 -pix_fmt yuv420p "$E/source.mp4"
: > "$E/precreated.mp4"
ffmpeg -v error -nostdin -i "$E/source.mp4" \
  -vf trim=start=0:end=1 -c:v libx264 -f mp4 "$E/nonexistent.mp4"
ffmpeg -v error -nostdin -i "$E/source.mp4" \
  -vf trim=start=0:end=1 -c:v libx264 -f mp4 "$E/precreated.mp4"
```

Observed: non-existing output was 2246 bytes with exit code 0 and empty stderr;
pre-created output remained 0 bytes, also with exit code 0, and stderr was
`File '.../precreated.mp4' already exists. Exiting. Error opening output file ...`.
This is an important current-runtime detail: the pre-created path can produce
the adapter's zero-code `output_state=missing_or_invalid` branch exactly (lines
385–387), not only a nonzero subprocess failure. It is `MEASURED` synthetic
evidence and a confirmed implementation hazard. The owner-run v2 causal fact
remains `NOT_OBSERVED` because its exact runtime/tool argv, return code, stderr,
and temp state were not captured in the committed event.

The generated diagnostic directory was `/tmp/temp-lifecycle-7CbPnk`; it is outside
the repository and was not used as an authoritative artifact.

### D2 — hard-link publication race

Command shape:

```sh
E=$(mktemp -d /tmp/temp-race-XXXXXX)
: > "$E/a.tmp"; : > "$E/b.tmp"
(ln "$E/a.tmp" "$E/final"; echo $? > "$E/a.code") &
(ln "$E/b.tmp" "$E/final"; echo $? > "$E/b.code") &
wait
```

Observed on `/tmp/temp-race-Omy4HB`: one `ln` returned 0 and the other returned
1 with `File exists`; `final` shared the winning temp inode. This matches the
adapter's non-overwriting `os.link` publication semantics: one concurrent
publisher wins and the loser should receive `OUTPUT_EXISTS`; normal `finally`
cleanup removes the losing temp path.

### D3 — test command availability

`pytest -q ...` could not run because `pytest` is not on PATH; `python3 -m pytest`
also failed with `No module named pytest`. This is an environment blocker only,
not a product finding. No dependency was installed.

## Root-cause and lifecycle status

| Question | Status | Evidence |
|---|---|---|
| Pre-created temp pathname hazard | **CONFIRMED synthetic implementation hazard** | D1; source lines 371–378; FFmpeg 9.0.1 returned 0 with zero-byte output |
| Explains owner-run v2 event | **NOT_OBSERVED** | D1 matches the recorded stable detail, but owner-run subprocess state is absent |
| Normal error cleanup | **MATCHED / code-supported** | `finally: temp.unlink(missing_ok=True)` at lines 427–428 |
| Concurrent final publication | **MEASURED synthetic; design-supported** | D2 and `os.link` lines 414–419 |
| Crash/SIGKILL/power-loss cleanup | **NOT_OBSERVED / gap** | Python `finally` cannot run after process termination; no janitor/stale-temp policy exists |
| Output-root symlink/permission/root replacement race | **NOT_OBSERVED / gap** | `mkdir` and containment checks are not an exclusive root lease |
| Adapter-bound real-media lifecycle | **NOT_OBSERVED / false-green risk** | tests use injected Runner or direct FFmpeg, not both together |

## Smallest TDD candidate (not implemented)

Preferred bounded candidate: create a private mode-700 temporary directory below
the authorized root (`tempfile.mkdtemp`), derive a unique child output pathname
that does **not** exist, invoke FFmpeg on that pathname, retain the existing
size/output-probe/source-recheck checks and non-overwriting `os.link` publication,
then remove the private directory in `finally`. Do not add `-y` to the final path.
This directly tests the confirmed hazard while preserving final-artifact
immutability. It does not solve process-crash orphaning or root replacement.

Minimal red/green tests for an owner-authorized implementation:

1. A runner that emulates FFmpeg refusal when the output already exists must show
   the current implementation failing with `RENDER_FAILED`; the candidate must
   pass using a non-existent child pathname.
2. Assert the candidate's temp directory/path is absent after success, nonzero
   render, invalid zero-byte output, output-probe failure, source mutation, and
   `OUTPUT_EXISTS` publication collision.
3. Run two adapter attempts against the same final path with independent private
   temp dirs; assert exactly one artifact is published and the loser receives
   `OUTPUT_EXISTS`, with no private temp residue.
4. Use the real generated FFmpeg seam in one bounded test (no protected media) to
   close the current false-green gap; preserve measured argv/return code/stderr
   fields for future diagnosis.

Alternative `mkstemp` then immediate unlink is smaller but reintroduces a
name-replacement race and is not preferred. Adding `-y` only to a unique temp
path is synthetically plausible but untested here and less explicit about
ownership; it must not be used on the final publication path.

## Verdict and blockers

**VERDICT: TEMP_PATH_HAZARD_CONFIRMED_SYNTHETIC; LIFECYCLE_NORMAL_PATH_MATCHED; CRASH_AND_ADAPTER_BOUND_REAL_LIFECYCLE_NOT_OBSERVED; TDD_CANDIDATE_OWNER_AUTHORIZATION_REQUIRED.**

No code fix was applied. The smallest justified remediation is the private
directory/non-existent temp pathname candidate plus lifecycle-focused tests.
The owner-run causal attribution remains conservative (`NOT_OBSERVED`) despite
the current FFmpeg experiment reproducing the exact zero-code/zero-byte branch.

## Evidence commands

- `git status --short --branch && git rev-parse HEAD`
- `sed -n ... src/vip_fvs/local_preview.py` and targeted test reads
- `ffmpeg -version | head -2`
- D1 generated-media FFmpeg comparison above
- D2 concurrent `ln` publication race above
- `pytest -q tests/vip_fvs/unit/test_local_preview.py tests/vip_fvs/adversarial/test_local_preview_authority.py` (blocked: command unavailable)
- `python3 -m pytest -q ...` (blocked: module unavailable)

Candidate changed paths: this memo only.
