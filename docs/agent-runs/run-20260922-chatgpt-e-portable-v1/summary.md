# ChatGPT E — Summary

## Outcome

This bounded correction generation addresses R1 blockers E-B1 and E-B2 without production/test-code or architecture changes. Exact repository pytest execution remains `NOT_OBSERVED`.

The historical Lane-E exact FFmpeg argv/raw outputs were not recoverable from retained local state. Therefore E-B1 uses one explicitly labeled `BOUNDED_REPLAY`; exact replay provenance is durable in `ffmpeg-portable-provenance.md` and is not reconstructed from memory.

No real/private media, provider/model inference, model download, Gate promotion, production/export or canonical-main mutation occurred.

## Preserved findings plus correction

- The uploaded Linux GPL binary remains `n9.0.2-3-ga5923073bf-20260921`, not exact 9.0.1.
- Exact 9.0.1 + libx264 build remains blocked here by NASM/x264-development discovery constraints; a codec-poor build would not answer the libx264-dependent repository question.
- The bounded replay uses one common source with PTS `0,10,...,110`, time base `1/600` and source `duration_ts=120`. Debian FFmpeg 7.1.5 produced one output frame at PTS 0 with frame/stream duration `1` tick; uploaded n9.0.2 produced one output frame at PTS 0 with frame/stream duration `10` ticks.
- The supported conclusion is exactly `FFMPEG_VERSION_SENSITIVE`. The replay does not establish exact 9.0.1, Homebrew/macOS 9.0.1, semantic preference between versions, or broader source-frame correctness.
- Generated-media tests remain Mac-sensitive **as authored** because of hardcoded Homebrew paths, not intrinsically Mac-only. Test-only explicit executable injection remains a bounded portability candidate and is not implemented here.
- Mock tests do not prove real executable/filesystem behavior; receipt digest-mismatch paths recompute bytes.
- `scripts/verify-workspace.sh` retains the stale Gate-0-only source boundary that can false-red on current main.
- The Mac bundle now uses allowlisted hardware facts, excludes unique device identifiers, minimizes filesystem/Python evidence, and keeps signing evidence separately owner-authorized/privacy-reduced.

## Correction six-cycle self-check

### Cycle 1 — factual accuracy
Exact historical argv was not reconstructed; the correction records a fresh replay whose exact argv/results were captured during execution.

### Cycle 2 — consistency
Every numeric 1-vs-10 claim is supported by `ffmpeg-portable-provenance.md`, including binary/version identities, raw probe JSON hashes and all extracted fields used in reasoning.

### Cycle 3 — contract integrity
Replay evidence remains `CHATGPT_LINUX_SANDBOX / MEASURED`; no Linux result is promoted to macOS evidence.

### Cycle 4 — experimental validity
The durable record contains exact generation, trim/re-encode and probe argv, return codes, source PTS/timebase/duration, output frame/PTS/timebase/duration and raw probe-output hashes. Repository pytest remains `NOT_OBSERVED`.

### Cycle 5 — provenance/safety
No binary/generated media is committed. The Mac bundle excludes serial number, hardware/platform UUID, provisioning UDID, equivalent unique device identifiers and generic raw human-readable signing identity; each retained bundle artifact records sensitivity and sanitization.

### Cycle 6 — handoff readiness
Future Codex can collect exact Homebrew/macOS, bounded filesystem, separately authorized signing/App-Sandbox and MPS evidence without dumping unnecessary machine inventory.

## Targeted re-review focus

Re-review the FFmpeg replay provenance and privacy-minimal Mac-bundle contract only; the independently confirmed Lane-E findings otherwise remain unchanged.
