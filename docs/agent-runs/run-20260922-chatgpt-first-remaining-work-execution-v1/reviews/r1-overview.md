# R1 Cold Review Overview — ChatGPT-first Lanes A, C, E

## Review identity

- Reviewer: `R1` — independent cold reviewer.
- Immutable planning ref: `c79452810718f114e3b21beed01756c602e41f27`.
- Canonical main verified for this review: `12e3b199591511f46c9e885008ad69237f462fb7`.
- Review branch: `review/chatgpt-a-c-e-v1`, created from that canonical main.
- Frozen Lane A head: `2833c24364db1b4a57db7d80fa7db47037e36e0f`.
- Frozen Lane C head: `aeb35c442568da70372c12ccff66d3b30e07cd16`.
- Frozen Lane E head: `6ed62be28fd72931836dd42fd94281e988cb32a5`.
- Gate-0 controller independently reverified at `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`; it has not advanced from Lane A's recorded controller identity.
- Gate-2 controller independently reverified at `2ff37268d032af7287fc1f685e0e76f5b7654d2d`; it has not advanced from Lane C's recorded controller identity.

This review does not implement remediation and does not merge any reviewed lane.

## Verdicts

| Lane | Verdict | Synthesis disposition |
|---|---|---|
| A — Gate 0 | **PASS** | May be consumed by portfolio synthesis at the frozen head. |
| C — Gate 2 | **PASS_WITH_FINDINGS** | May be consumed only with the two recorded non-blocking findings preserved; no real-run authority is implied. |
| E — portable verification | **NEEDS_WORK** | Must not enter portfolio synthesis as accepted until E-B1 and E-B2 are corrected and the corrected frozen lane is cold-reviewed. |

## Blocking findings

### E-B1 — portable FFmpeg measurement provenance is not durably exact

Lane E's `test-results.md` records a descriptive command shape and summarized observations, but the lane package does not persist the exact executed argv/command transcript or the bounded raw ffprobe outputs (or hashes of those raw outputs). The immutable Lane-E plan requires portable execution to preserve exact commands and results. The claim is independently reproducible, but the lane's own durable evidence is incomplete.

R1 independently replayed the checked-in generated-media argv shape from
`tests/vip_fvs/integration/test_exact_interval_generated_media.py@12e3b199...` with the two identified Linux binaries:

- Debian FFmpeg `7.1.5-0+deb13u1`, SHA-256 `e8a8d46f5225f3062cec7c07fb145d58ae73c603cb740dcd5bad34bfb54e455a`;
- uploaded Linux GPL FFmpeg `n9.0.2-3-ga5923073bf-20260921`, SHA-256 `1e0dd2fad53e07cfff59edd0ecf7b332c80ea146983ddeddceb50990ff6c95d4`.

Both produced a 12-frame source with time base `1/600` and PTS
`0,10,...,110`; trimming half-open `[10,20)` yielded one output frame at PTS 0. Debian 7.1.5 reported output frame/stream duration 1 tick; n9.0.2 reported 10 ticks. Repeating with the *same n9.0.2-created source file* and changing only the trim/re-encode binary preserved the 1-vs-10 result. Therefore `FFMPEG_VERSION_SENSITIVE` is independently supported, but exact 9.0.1/macOS behavior remains `NOT_OBSERVED`.

### E-B2 — Mac verification bundle overcollects identity-bearing local data

`mac-verification-bundle-v1.md` proposes raw `system_profiler SPHardwareDataType`. On macOS that surface can include unique device identifiers such as serial number, hardware UUID and provisioning/UDID fields, none of which is required to establish the portable-vs-Mac questions in this lane. The optional `codesign -dv --verbose=4` path can also expose human-readable signing-authority identity; Gate-0's governing privacy design deliberately minimizes such retention.

The bundle is therefore not yet sufficiently sanitized/minimal for execution as written.

## Non-blocking findings

- **C-N1 — DEP-4 current-state label mismatch.** The owner-approved Gate-2 design §21.3 records `DEP-4=PARKED_UPSTREAM_GATE0`; the current Gate-2 coordinator and canonical-main handoff group DEP-4 with `PARKED_GATE0_REMEDIATION`. This is a meaningful bookkeeping/state inconsistency, not mere spelling drift, but not a deeper contract mismatch: all surfaces agree the missing projection-rebuild capability is Gate-0-owned and does not unblock Gate 2.
- **C-N2 — future real-admission semantic gaps are factual but not current M3 invalidation.** At certified candidate `88bff2e1...`, `check_preconditions()` reverses P1/P2 labels, P4 checks only policy-decision-id presence, P6 relies on a boolean omitted from the freeze payload, and P7/P8 use fail-open defaults. These are current code facts. The approved architecture requires stronger semantics for a future real scored run. Lane C correctly treats them as future real-admission hardening, not as measured reliability deficits, mechanism justification, or authority to change architecture.
- **E-N1 — workspace verifier stale/false-red confirmed.** `scripts/verify-workspace.sh@12e3b199...` allows source only under `src/gate0/**`, while current main contains authorized `src/gate3/**` and `src/vip_fvs/**`. The verifier is stale for current main and must not be interpreted as a product failure.
- **E-N2 — exact 9.0.1 build-boundary interpretation confirmed.** R1 independently reproduced configure failure first on missing NASM and then, with `--disable-x86asm`, on x264 pkg-config discovery. Declining a codec-poor build is scientifically appropriate because the repository question uses `libx264`.
- **E-N3 — test-only executable-path injection is bounded.** The two generated-media tests are Mac-sensitive *as authored* because they hardcode `/opt/homebrew/bin/ffmpeg` and `ffprobe`. Parameterizing those test fixtures with explicit absolute executables while retaining binary hashes does not require a new production interface. `LocalPreviewAdapter` already accepts explicit executable paths in production; a generalized cross-platform tool abstraction would be new architecture and Lane E correctly rejected it.

## Confirmed strengths

- Lane A preserves the certified rev7 specification / broken frozen-plan boundary, does not upgrade synthetic Git checks into plan validity, and asks for no premature owner decision.
- Lane C preserves `RELIABILITY_DEFICIT=NOT_OBSERVED`, `MECHANISM_JUSTIFIED=NONE`, the clean-negative branch, and the prohibition on turning FVS into archive-scale reliability evidence.
- Lane E correctly labels the uploaded binary as n9.0.2 rather than 9.0.1, preserves Linux/macOS separation, records repository runtime execution as `NOT_OBSERVED`, and identifies the stale workspace verifier rather than weakening it.

## Six-cycle review of the review

1. **Factual accuracy:** frozen lane heads, current main and mutable controller refs were independently resolved; raw lane packages and governing controller/spec/code surfaces were read.
2. **Consistency:** A/C/E were compared against each other and against the immutable planning ref. No silent reconciliation of DEP-4 occurred.
3. **Contract integrity:** this review writes review evidence only; no reviewed branch, plan, spec, runtime code or canonical main is modified.
4. **Falsifiability:** blockers are tied to reproducibility/privacy requirements and concrete repository/tool behavior, not prose preference.
5. **Provenance:** every finding is anchored to exact refs/paths; R1's Linux replay is explicitly reviewer evidence, not relabeled lane execution.
6. **Handoff readiness:** A can enter F; C can enter F with C-N1/C-N2 preserved; E cannot enter F until E-B1/E-B2 are boundedly remediated and re-reviewed.


---

## Targeted Lane-E correction re-review — 2026-09-22

This section preserves the original cold-review evidence above and records the later bounded correction closure.

Corrected Lane-E head:
`1e46352bc12cafd5745f48268e711d44b12171d1`.

Durable targeted memo:
`docs/agent-runs/run-20260922-chatgpt-first-remaining-work-execution-v1/reviews/lane-e-targeted-rereview.md`.

Targeted R1 results:

- `E-B1 = CLOSED` — the historical command trace remains unavailable, but a clearly labeled fresh `BOUNDED_REPLAY` now durably records exact tool identities, argv, return codes, raw probe hashes, bounded extracted fields and one common generated source. R1 independently reproduced the common-source and all three raw-probe SHA-256 values plus the 1-tick versus 10-tick result. Supported conclusion remains only `FFMPEG_VERSION_SENSITIVE`.
- `E-B2 = CLOSED` — the Mac bundle now uses allowlisted hardware facts, explicitly excludes unique device identifiers, limits filesystem evidence to exact-location filesystem type when needed, scopes Python to the project interpreter/load-bearing packages, and keeps signing/App-Sandbox evidence separately authorized and privacy-reduced.
- `E_FINAL_VERDICT = PASS_WITH_FINDINGS`.
- `E_SYNTHESIS_READY = YES`.

The original non-blocking Lane-E findings remain preserved. No new blocker or new non-blocking finding was introduced by the correction.

The original table's Lane-E `NEEDS_WORK` entry is the **historical verdict at head `6ed62be2...`**. For portfolio synthesis, the controlling Lane-E disposition is now the targeted re-review of corrected head `1e46352b...`: **PASS_WITH_FINDINGS / synthesis-ready**.
