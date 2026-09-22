# ChatGPT F — Synthesis Input Freeze

**Status:** A–E SYNTHESIS-READY  
**Planning authority:** `c79452810718f114e3b21beed01756c602e41f27`  
**Canonical main observed before freeze:** `12e3b199591511f46c9e885008ad69237f462fb7`

This coordinator record pins the accepted lane/review inputs for fresh ChatGPT F. It does not merge any lane, alter canonical main, authorize runtime execution, or promote any Gate.

## Accepted lane heads

| Lane | Final accepted head | Review disposition |
|---|---|---|
| A — Gate 0 | `2833c24364db1b4a57db7d80fa7db47037e36e0f` | PASS |
| B — Gate 1 | `4e1ab18cde0398f1c390b203005e0a67905d7329` | PASS after targeted correction/re-review |
| C — Gate 2 | `aeb35c442568da70372c12ccff66d3b30e07cd16` | PASS_WITH_FINDINGS |
| D — Gate 3 | `42ddc4e6f5d223b8ebbc11adfec92dac4b05c4e8` | PASS_WITH_FINDINGS |
| E — portable verification | `1e46352bc12cafd5745f48268e711d44b12171d1` | PASS_WITH_FINDINGS after targeted correction/re-review |

## Accepted review heads

- R1 branch: `review/chatgpt-a-c-e-v1`
- R1 controlling head: `4b60fa6188c94b080e19c8c977aec1517beebe79`
- R2 branch: `review/chatgpt-b-d-v1`
- R2 controlling head: `26217e83eed14902e97b804518c608963783f610`

The controlling heads include the original cold reviews plus the targeted re-reviews.

## Findings that MUST survive synthesis

### Lane C
- `C-N1`: DEP-4 state-token mismatch (`PARKED_UPSTREAM_GATE0` vs `PARKED_GATE0_REMEDIATION`) is a meaningful bookkeeping inconsistency, not a Gate-2 unblock.
- `C-N2`: current synthetic precondition code has future real-admission semantic gaps (P1/P2 labeling/order mismatch, P4 presence-only authority check, P6 freeze-binding gap, P7/P8 fail-open defaults). These do not invalidate current M3 synthetic readiness and do not authorize immediate architecture change.

### Lane D
- `R2-D-01`: `src/gate3/container.py` changed between accepted functional code and current main; dependency-aware review confirms the change does not close F-1…F-5.
- `R2-D-02`: dedicated Lane-D manifest is absent, though immutable identities remain reconstructable from `current-state.md` and `summary.md`.
- `R2-D-03`: owner O-1 is a reopening/scope decision. After reopening, F-1/F-3/F-5 are ordinary implementation fixes to existing frozen behavior, F-4 is primarily measurement/runtime closure, and F-2 is an existing FR-15 repair unless a proposed solution widens architecture/interfaces.

### Lane E
Preserve original non-blocking findings:
- `E-N1`: stale/false-red workspace verifier on current main.
- `E-N2`: exact 9.0.1 source-build interpretation remains bounded by NASM/x264-development availability.
- `E-N3`: generated-media tests are Mac-sensitive as authored, not intrinsically Mac-only; test-only explicit executable-path injection is bounded.
- `E-N4`: mock seams prove only logic at their seam; real tool/filesystem evidence remains separate.
- `E-N5`: receipt digest-mismatch paths recompute bytes; no trust-the-claimed-digest false-green found in the inspected path.

Corrected Lane-E replay supports only:
`FFMPEG_VERSION_SENSITIVE`

It does not establish exact FFmpeg 9.0.1 or macOS/Homebrew behavior.

## Closed blockers

- Lane B `R2-B-01`: CLOSED.
- Lane B `R2-B-02`: ACCEPTED.
- Lane E `E-B1`: CLOSED.
- Lane E `E-B2`: CLOSED.

Do not resurrect closed blockers unless new repository evidence falsifies the closure.

## Current Gate controller refs recorded by accepted lanes

These are execution-time refs, not guaranteed current at F start:

- Gate 0: `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Gate 1: `controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`
- Gate 2: `controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`
- Gate 3: `controller/gate3/portfolio-v1@af60ab8d42c481dbbd2ecb141f3d130ab16accc1`

Fresh ChatGPT F MUST independently re-fetch all four mutable controller refs and current canonical main before synthesis.

## F launch rule

F may start only from canonical main and may read this record plus the immutable planning authority. F writes only `chatgpt/portfolio-synthesis-v1`.

F does not merge A–E, does not execute residual Codex work, and does not infer owner approval.

F requires a fresh cold review before any lane integration or residual Codex Goal generation.
