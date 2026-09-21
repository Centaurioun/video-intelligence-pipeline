# Lane 02 — temporary-output and filesystem lifecycle diagnostic

## Identity and scope

- Run: `run-20260921-real-preview-diagnostic-portfolio-v1`
- Lane: `lane-02-filesystem-lifecycle`
- Branch: `diagnostic/real-preview/lane-02`
- Base SHA: `a4ca08817dc8c5df07d43166cf6248f746abd681`
- Effective model/reasoning: `gpt-5.6-luna` / `medium` (Codex child policy)
- Scope: synthetic/local media and local ffmpeg only; no protected source, providers, network, models, cloud, or canonical main
- Status: `PASS_WITH_CONFIRMED_ROOT_CAUSE`

## Authority and failure evidence read

Read `docs/INDEX.md`, root `AGENTS.md`, `docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/architecture/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`,
`src/gate3/AGENTS.md`, `src/vip_fvs/local_preview.py`,
`src/vip_fvs/real_preview_receipt.py`, `src/vip_fvs/real_preview_verifier.py`,
the local-preview unit/integration tests, and:

- `docs/agent-runs/run-20260921-preview-debug-v1/preview-v2-execution-failure.md`
- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/preview-execution-failure.md`

The failure records report `RENDER_FAILED: output_state=missing_or_invalid` and
an empty output namespace after cleanup, with no preview/verifier/QC/receipt.

## Implementation observations

`LocalPreviewAdapter.render_preview()` currently:

1. validates authorization, source/output-root separation, tool digests, timing evidence, and source digest;
2. creates `final = root / f"{plan_id}.preview.mp4"`;
3. calls `tempfile.mkstemp(..., dir=root)`, closes the fd, and passes this **already-existing empty path** to ffmpeg;
4. uses `-nostdin` and does not pass `-y`;
5. checks subprocess return code and temp-file state, probes the temp output, rechecks source integrity, then publishes with `os.link(temp, final)`;
6. unlinks the temp path in both the success path and `finally`.

The hard-link publication is deliberately non-overwriting: `FileExistsError`
becomes `OUTPUT_EXISTS`, while the `finally` cleanup removes the private temp
name. The receipt writer uses the same hard-link pattern, but writes the temp
file itself before linking, so its pre-created path is not an ffmpeg issue.

## Exact experiments and results

All commands below ran in the lane worktree on 2026-09-21 using `/opt/homebrew/bin`
ffmpeg/ffprobe and generated lavfi media under `/tmp`; no repository or protected
media was modified.

### E1 — ffmpeg existing versus non-existing output path (root-cause test)

Command (source generation and two otherwise equivalent renders):

```sh
E=$(mktemp -d /tmp/lane02-fs-XXXXXX)
/opt/homebrew/bin/ffmpeg -v error -f lavfi -i color=c=red:s=64x64:r=25:d=2 \
  -c:v libx264 -pix_fmt yuv420p "$E/source.mp4"
: > "$E/precreated.mp4"
/opt/homebrew/bin/ffmpeg -v error -nostdin -i "$E/source.mp4" \
  -vf trim=start=0:end=1 -c:v libx264 -f mp4 "$E/nonexistent.mp4" \
  >/tmp/lane02-a.out 2>/tmp/lane02-a.err || true
/opt/homebrew/bin/ffmpeg -v error -nostdin -i "$E/source.mp4" \
  -vf trim=start=0:end=1 -c:v libx264 -f mp4 "$E/precreated.mp4" \
  >/tmp/lane02-b.out 2>/tmp/lane02-b.err || true
ls -l "$E"; cat /tmp/lane02-a.err; cat /tmp/lane02-b.err
```

Observed directory state:

```text
nonexistent.mp4  2246 bytes
precreated.mp4      0 bytes
source.mp4       2914 bytes
```

Observed stderr for the pre-created path:

```text
File '.../precreated.mp4' already exists. Exiting.
Error opening output file .../precreated.mp4.
```

The non-existing output produced no stderr and a valid non-empty MP4. This
**confirms** the mkstemp pre-created-path hypothesis as a sufficient root cause
for the reported `RENDER_FAILED` when the real ffmpeg path is used. It also
explains why the in-memory unit `Runner` passes: that double writes regardless
of path existence and does not implement ffmpeg overwrite semantics.

### E2 — two-writer publication race

Two concurrent ffmpeg processes rendered the same generated source to distinct
temporary paths. Each then attempted `ln temp final` (the same operation as the
adapter's `os.link(temp, final)`). One writer published; the other received:

```text
ln: .../final.preview.mp4: File exists
```

The final file was non-empty (1,837 bytes), and both private temp files were
created independently. This **confirms** hard-link publication gives a
non-overwriting winner under concurrent publication. The losing path needs the
adapter's existing `finally` unlink to avoid stale temp files; the adapter does
that.

### E3 — lifecycle/state handling by code inspection

Confirmed from the implementation (and covered by injected-runner unit tests):

- nonzero render return code -> `RENDER_FAILED` with bounded return code/stderr digest/excerpt;
- zero return code but missing, zero-byte, or over-limit temp -> `RENDER_FAILED: output_state=missing_or_invalid`;
- output-probe nonzero, malformed JSON, wrong stream count/timebase/duration -> `OUTPUT_PROBE_FAILED`;
- source digest/size changed after render -> `SOURCE_DIGEST_MISMATCH`;
- existing final -> `OUTPUT_EXISTS`, with temp cleanup;
- all refusal/error paths pass through `finally: temp.unlink(missing_ok=True)`.

These checks prevent publication of an invalid or partially written temp, but
they cannot make ffmpeg accept an existing output path.

## Confirmed, falsified, unresolved hypotheses

### Confirmed

1. **Primary root cause:** `mkstemp()` pre-creates the ffmpeg output; ffmpeg
   with `-nostdin` and no `-y` refuses it before writing.
2. Hard-link publication is atomic/non-overwriting for distinct temporary files;
   concurrent duplicate attempts correctly yield one winner and one `OUTPUT_EXISTS`.
3. Temporary paths are cleaned on success and all adapter refusal paths, subject
   to process termination outside Python's `finally` semantics.
4. Existing final files are not overwritten, preserving authoritative preview
   immutability.

### Falsified or not implicated

1. The source/output collision check is not the cause of the observed failure:
   the failure occurs after source validation and before publication.
2. ffmpeg's inability to handle the requested interval is not necessary to
   reproduce this failure; a simple generated CBR source and one-second trim
   reproduce it solely from the pre-created output path.

### Unresolved / not runtime-proven in this lane

1. Crash/SIGKILL/power-loss cleanup can leave private `.tmp` files; no durable
   janitor or stale-temp policy exists in this adapter and no crash experiment
   was attempted.
2. `root.mkdir()` and `_inside(..., root)` resolve symlinks for containment, but
   there is no exclusive output-root creation or permission/ownership check.
   A concurrently changed directory/symlink is outside this synthetic test.
3. A caller with write access to the authorized output root can race by placing a
   same-named final before publication; the adapter safely refuses, but reports
   `OUTPUT_EXISTS` rather than distinguishing a legitimate prior artifact from
   an attacker or stale partial.
4. Tool paths may be symlinks; identity binds file bytes, not the resolved
   executable path or inode. This is acceptable for the current local diagnostic
   boundary but is not a stronger executable-substitution guarantee.

## Candidate approaches (not implemented or authorized here)

1. **Preferred minimal fix:** use a unique temporary filename in the authorized
   root but do not create it before invoking ffmpeg (for example, reserve a
   private temporary directory with `mkdtemp`, derive a random child output name,
   and let ffmpeg create that non-existing file). Retain the existing size,
   output-probe, source-recheck, hard-link publication, and `finally` cleanup.
2. Create with `mkstemp`, close, then immediately unlink before ffmpeg. This is
   smaller but leaves a name-replacement race and loses the stronger private
   directory boundary; it should not be preferred over a private directory.
3. Add `-y` only for a unique private temp path. This would make the current
   pre-created-file scheme work, but is less explicit about output-state
   ownership and could mask accidental path reuse; it does not address crash
   cleanup or root races. Do not add `-y` to the final publication path.
4. Keep hard-link publication, not `os.replace`, because `os.replace` would
   overwrite an existing authoritative preview and violate current immutability.

## Limitations and evidence status

- `MEASURED`: E1/E2 filesystem and ffmpeg observations, including byte sizes and
  stderr; generated synthetic media only.
- `MATCHED`: the implementation's lifecycle branches matched the recorded unit
  tests and failure semantics by source inspection; no protected run was repeated.
- `NOT_OBSERVED`: real archive behavior, provider/cloud behavior, crash recovery,
  filesystem permission failures, VFR/frame truth, and any production eligibility.
- No code fix was made. This lane report is the only changed path.

