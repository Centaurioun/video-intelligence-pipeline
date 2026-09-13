# Runtime lane memo

## Preflight tuple

- run_id: `run-20260913-macos-native-transition-codex`
- lane_id: `runtime`
- branch: `agent/run-20260913-macos-native-transition-codex/runtime`
- worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260913-macos-native-transition-codex/runtime`
- base_sha_expected: `805e1e555185c3bde97e7a2cfe2b8efd31718465`
- head_sha_preflight: `805e1e555185c3bde97e7a2cfe2b8efd31718465`
- status_preflight: clean (no tracked or untracked changes)
- write_mode: `REVIEW_ONLY`
- allowed_write_path: `docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/runtime.md`

## Scope

Assess native arm64 Python/runtime and exact SigLIP stack feasibility using primary official documentation; no model loading, installation, provider requests, or external-source mutation.

## Planning evidence boundary

The Gate-0 plan fixes `/usr/bin/python3.11`, reporting exactly Python `3.11.9`, Linux `bwrap --unshare-net --die-with-parent`, FFmpeg/ffprobe, single-thread controls, and an exact lockfile. The current checkout's `requirements/gate0.lock` contains only `pytest==8.3.3`; it is therefore not a resolved SigLIP runtime closure. The acquisition evidence was inspected at frozen planning commit `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`. It identifies `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, preferred `model.safetensors` at 812,672,320 bytes (SHA-256 `2c63cb...c2af8`), SentencePiece `spiece.model`, tokenizer/config and image-preprocessor assets, and deliberate exclusion of duplicate `pytorch_model.bin`. Acquisition explicitly leaves package closure, Python compatibility, host eligibility, model loading, determinism and resource behavior `NOT_OBSERVED`.

## Official documentation findings

Sources were limited to official project documentation/repositories:

- [Python 3.11.9 release](https://www.python.org/downloads/release/python-3119/) provides a macOS 64-bit universal2 installer. This is arm64-capable on Apple Silicon, but the fixed Gate-0 execution contract is Linux `/usr/bin/python3.11` and cannot be satisfied by a macOS interpreter. The release page also states that 3.11.9 is superseded; exact 3.11.9 requires an independently controlled Linux runtime artifact, not a floating current 3.11 install.
- [PyTorch MPS backend](https://docs.pytorch.org/docs/stable/notes/mps.html) documents `torch.backends.mps.is_available()`/`is_built()` checks and says MPS requires macOS 14.0+ and an MPS-enabled device. This makes Apple Silicon a plausible development/performance host, but not the required Linux/bwrap host. CPU execution remains the portability baseline; no CPU or MPS runtime was installed or exercised.
- [Transformers installation](https://huggingface.co/docs/transformers/v4.50.0/installation) documents Python 3.9+ and PyTorch 2.0+ testing and the `transformers[torch]` path. [SigLIP documentation](https://huggingface.co/docs/transformers/model_doc/siglip) documents separate image/text encoders, `SiglipTokenizer` based on SentencePiece, image/text outputs and model forward semantics. It does not certify this frozen checkpoint under Python 3.11.9, arm64, CPU, MPS or bwrap.
- [SentencePiece repository](https://github.com/google/sentencepiece) documents a Python module install and [its Python README](https://github.com/google/sentencepiece/blob/master/python/README.md) explicitly lists Linux aarch64, macOS and Windows arm64. The frozen asset includes `spiece.model`; the later lock must pin SentencePiece and verify wheel/ABI rather than rely on source-build fallback.
- [Tokenizers repository](https://github.com/huggingface/tokenizers) documents released wheels and source installation. Wheel availability is version-specific; pin a version compatible with the selected Transformers release and verify an arm64 wheel (or record a controlled source-build toolchain). This is package-resolution evidence, not runtime evidence.
- [Safetensors documentation](https://huggingface.co/docs/safetensors/) documents safe, zero-copy tensor loading and `pip install safetensors`. This matches the acquired `.safetensors` preference and avoids the excluded pickle checkpoint; package/license and arm64 wheel closure still require lock-time verification.
- [Hugging Face cache guide](https://huggingface.co/docs/huggingface_hub/guides/manage-cache) and [file-download reference](https://huggingface.co/docs/huggingface_hub/main/package_reference/file_download) document a shared local cache and `local_files_only=True`. The later runtime must additionally use an explicit local model directory, frozen assets, `HF_HUB_OFFLINE=1`, controlled cache paths and deny network/telemetry at the process boundary. `local_files_only` alone is not a sandbox guarantee.
- [ffprobe documentation](https://ffmpeg.org/ffprobe.html) defines machine-readable stream probing. Gate-0 must resolve and hash `ffmpeg`/`ffprobe` binaries and record versions/digests; public docs do not validate host binaries or media behavior.

## Feasibility assessment (planning only)

| Area | Finding | Gate-0 disposition |
|---|---|---|
| Python | Python 3.11.9 is available as a universal2 macOS installer, but current Python 3.14 is outside the fixed contract and macOS is not the required Linux host. | `NOT_OBSERVED`; select eligible Linux host/container with exact `/usr/bin/python3.11` 3.11.9, then attest executable digest. |
| PyTorch | MPS is documented for macOS 14+ and Apple GPU; CPU is the cross-host baseline. No installed build, architecture, operator coverage or timing was tested. | Keep MPS optional development evidence; do not substitute for Linux/bwrap execution. CPU/MPS smoke remains separately authorized and `NOT_OBSERVED`. |
| SigLIP/Transformers | Frozen checkpoint metadata has no custom-code requirement; official Transformers supports SigLIP and Python 3.9+/PyTorch 2+. Exact version pair and processor execution remain unresolved. | Pin Transformers, PyTorch, tokenizers, SentencePiece, safetensors, Pillow, NumPy and transitive closure together; record model/processor/runtime digests. |
| Tokenization | `spiece.model` is present and SigLIPTokenizer is SentencePiece-backed. Tokenizer sampling must be disabled, with fixed text normalization and tokenizer asset digest. | Deterministic preprocessing is designable, not yet validated. |
| Image preprocessing | Load SigLIP processor from the frozen local directory; freeze resize/crop/rescale/normalize configuration and Pillow behavior. | Hash `preprocessor_config.json`, processor versions and input pixel conversion; verify output tensors in media-free smoke. |
| FFmpeg/ffprobe | Official ffprobe docs support machine-readable probing; binary behavior and selected-stream/timebase handling are host facts. | Resolve absolute paths, versions and SHA-256; no claim until smoke fixtures pass. |
| Local-only/cache/telemetry | HF docs support local cache and `local_files_only`; they do not enforce no-egress. | Explicit local path + `HF_HUB_OFFLINE=1`, controlled cache, cleared-between-replays, environment scrub and bwrap child-network sentinel; reject fallback. |
| 24 GB memory | Acquired weights are ~0.813 GB on disk; fp32 parameter memory is of the same order, with model/allocator/runtime overhead and video-frame buffers additional. This suggests 24 GB is plausibly sufficient for batch-1 CPU/MPS inference, but is not a measurement and MPS uses unified memory. | `NOT_OBSERVED`; measure peak RSS/unified memory, load time and thermal behavior in separately authorized media-free smoke. Never infer feasibility from file size alone. |

## Recommended exact stack shape (not yet a lock)

Use an exact, hash-checked lock for Python 3.11.9 containing `torch` (CPU baseline; an explicitly selected arm64/MPS build only if separately validated), `transformers`, `huggingface-hub`, `tokenizers`, `sentencepiece`, `safetensors`, `Pillow`, `numpy` and required transitive packages, plus existing `pytest==8.3.3`. Keep FFmpeg/ffprobe as attested host executables rather than Python wheels. Prefer `model.safetensors`; do not add excluded `pytorch_model.bin`. The lock must record wheel filename/hash/platform tags and license/provenance evidence. The current one-line lock is insufficient for SigLIP and must not be silently expanded during this review.

## Determinism and telemetry controls to require later

Set `model.eval()`, inference mode, fixed float dtype/device, fixed processor configuration, deterministic tokenizer settings, and single-thread controls (`OMP_NUM_THREADS`, `MKL_NUM_THREADS`, BLAS controls as applicable). Treat MPS as a separate device profile and disable implicit CPU fallback unless explicitly captured, because fallback can invalidate the host/device claim. Hash source revision, all local model files, config/preprocessor/tokenizer assets, Python executable, lockfile, FFmpeg/ffprobe and relevant environment/config. Use explicit local paths and fail closed on cache misses or network attempts; do not rely on an online model identifier at runtime. These are acceptance requirements, not observed results.

## Verdict

`RUNTIME_RESEARCH_COMPLETE — PLANNING_ONLY; SIGLIP_STACK_PLAUSIBLE_BUT_UNVALIDATED`. Native Apple Silicon can be a useful development host (Python universal2, optional MPS), and the acquired ~0.813 GB safetensors checkpoint is not intrinsically too large for a 24 GB machine. It cannot establish Gate-0 feasibility because the approved contract is exact Linux Python 3.11.9 under bwrap, while package closure, arm64 wheel compatibility, deterministic processor/model execution, FFmpeg behavior, no-egress enforcement and resource measurements remain unobserved. Next authorization should be coupled lock/eligible-host selection followed by a separate media-free, no-network model smoke; no installation or model loading was performed here.

## Compact handoff

- status: `COMPLETE`
- lane: `runtime`
- branch: `agent/run-20260913-macos-native-transition-codex/runtime`
- base/head before commit: `805e1e555185c3bde97e7a2cfe2b8efd31718465`
- memo: `docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/runtime.md`
- changed paths: memo only
- verdict: `RUNTIME_RESEARCH_COMPLETE — PLANNING_ONLY; SIGLIP_STACK_PLAUSIBLE_BUT_UNVALIDATED`
- blockers: exact Linux host/runtime and dependency lock remain unresolved; no install/load/smoke authorized or performed
