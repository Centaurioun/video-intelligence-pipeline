# Portable Verification Results

## Repository snapshot execution

`PORTABLE_EXECUTION=NOT_OBSERVED`

Attempted acquisition:

```text
git clone --no-tags https://github.com/Centaurioun/video-intelligence-pipeline ...
fatal: unable to access ... Could not resolve host: github.com
```

The GitHub connector could read exact Git objects, but no safe connector-to-shell materialization bridge was available. No partial subset was executed and called repository verification.

Ambient pytest is `9.0.2`; the Gate-0 repository lock is `pytest==8.3.3`. No dependency substitution/install was performed.

## Standalone FFmpeg exact-PTS behavioral probe — MEASURED on Linux

Command shape mirrored the repository generated-media exact-interval contract: generate 12 frames at 60 fps with libx264 and timescale 600; trim half-open source PTS `[10,20)`; reset PTS; re-encode libx264 with passthrough timing; probe output.

### Debian system FFmpeg 7.1.5

- source PTS: `0,10,20,...,110`
- source time base: `1/600`
- source duration_ts: `120`
- output: one video frame, first PTS `0`
- output time base: `1/600`
- output packet/frame duration: `1`
- output stream `duration_ts=1`

This does **not** match the checked-in test expectation of 10 ticks.

### Uploaded Linux GPL n9.0.2-3-ga5923073bf-20260921

- source PTS: `0,10,20,...,110`
- source time base: `1/600`
- source duration_ts: `120`
- output: one video frame, first PTS `0`
- output time base: `1/600`
- output packet/frame duration: `10`
- output stream `duration_ts=10`

This matches the timing shape asserted by `tests/vip_fvs/integration/test_exact_interval_generated_media.py`, but remains Linux n9.0.2 evidence, not exact Homebrew/macOS 9.0.1 evidence.

The comparison demonstrates that the assertion is FFmpeg-version-sensitive; Debian 7.1.5 cannot be treated as an equivalent substitute.

## Exact FFmpeg 9.0.1 source build attempt

No broad dependency install was permitted.

```text
./configure ... --enable-gpl --enable-libx264
configure_rc=1
nasm not found or too old
```

Second configure, only to expose the next dependency boundary:

```text
./configure ... --disable-x86asm --enable-gpl --enable-libx264
configure_rc=1
ERROR: x264 not found using pkg-config
```

A codec-poor minimal build would not answer the repository's libx264-dependent question and was not pursued.

## Repository test counts

No new repository pytest count is claimed in this lane. Historical counts in the repository handoff remain historical evidence only.

## Evidence qualification

- GitHub static review: `REPO_STATIC_REVIEW`
- FFmpeg commands above: `CHATGPT_LINUX_SANDBOX`, `MEASURED`
- macOS/Homebrew behavior: `NOT_OBSERVED`
- real/private media: `NOT_OBSERVED`
- model inference/MPS: `NOT_OBSERVED`
