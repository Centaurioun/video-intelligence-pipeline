# Portable Test-Surface Map

Base reviewed statically: `12e3b199591511f46c9e885008ad69237f462fb7`.

Classification is dependency-based, not a claim of execution.

| Surface | Class | Dependency / reason |
|---|---|---|
| Gate-0 unit canonical JSON/config/identity/metrics/ranking/run-state/schemas/split-labels/arms | `PORTABLE` | Pure Python / deterministic contract logic. |
| Gate-0 media PTS/sampler/windows | `PORTABLE` | Temporal/math/sampling behavior with synthetic inputs. |
| Gate-0 ffprobe adapter tests | `PORTABLE` with tool-seam caveat | Contract logic is portable; mocked/projection coverage is not real ffprobe evidence. |
| Gate-0 CLI/inventory/synthetic verifier suites | `PORTABLE` | Exact repository snapshot + lock required. |
| Gate-0 synthetic SandboxAttestation/preflight policy logic | `PORTABLE` for synthetic contract only | Not App Sandbox evidence. |
| Signed App Sandbox/codesign/provider-shaped denial | `MACOS_SENSITIVE` | Requires macOS signing/sandbox/runtime primitives. |
| Gate-3 fixturegen/parser/PTS/rational/schema/refinement/receipt/QC | `PORTABLE` | Pure/deterministic synthetic evidence paths. |
| `tests/gate3/test_fvs_synthetic.py` | `PORTABLE` | Synthetic Gate-3 functional slice. |
| Most `tests/vip_fvs/unit/**` and adversarial suites | `PORTABLE` | Python record/digest/authority logic; some intentionally inject runners. |
| VIP-FVS fresh-process CLI/review-bundle/vertical-slice tests | `PORTABLE` | Real Python subprocess/filesystem behavior without a Mac primitive. |
| `tests/vip_fvs/integration/test_exact_interval_generated_media.py` | `MACOS_SENSITIVE` **as authored** | Hardcodes `/opt/homebrew/bin/ffmpeg` and ffprobe; observed behavior is FFmpeg-version-sensitive. |
| `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py` | `MACOS_SENSITIVE` **as authored** | Hardcodes Homebrew tools and exercises actual temp/publication/tool behavior. Underlying scenario could be portable with an explicit test-only executable-path seam. |
| Real/private/archive media | `REAL_MEDIA_SENSITIVE` | Requires separately authorized bytes and source-specific evidence. |
| SigLIP/persistent local index inference and Apple MPS | `MODEL_RUNTIME_SENSITIVE` | Requires local model assets/runtime; MPS specifically requires Apple hardware/macOS. |
| Exact local worktree/APFS state | `MACOS_SENSITIVE` | Requires the owner's Mac checkout. |
| `scripts/verify-workspace.sh` on current main | `ENVIRONMENT_UNKNOWN` / stale-contract risk | Script still rejects any `src/**` outside `src/gate0/**`, while current main contains `src/gate3/**` and `src/vip_fvs/**`. Preserve output but do not turn this historical check into a product verdict without reconciliation. |

## High-value portable execution frontier

These remain `CHATGPT_PORTABLE_EXECUTABLE`, not Mac-only work:

1. Gate-0 pure/unit/schema/parser/verifier suites under exact snapshot + dependency lock.
2. Gate-3 synthetic parser/refinement/receipt/QC suites.
3. VIP-FVS unit/adversarial/fresh-process persistence suites.
4. Generated-media probes with explicit Linux executable identities after a test-only path seam.

They were not executed as repository tests in this run because the exact snapshot could not be materialized. This is an execution-availability gap, not evidence that they require macOS.

## Mac-only residual

Reserve Mac/Codex for exact Homebrew FFmpeg/ffprobe behavior, checked-in Homebrew-hardcoded tests, load-bearing Mac filesystem behavior, codesign/App Sandbox, Apple MPS, and separately authorized real-media work. No Linux result is promoted to any of those categories.
