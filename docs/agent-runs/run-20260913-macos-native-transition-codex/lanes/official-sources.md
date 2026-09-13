# Official-source ledger — macOS native transition

## Run identity and preflight

```text
run_id=run-20260913-macos-native-transition-codex
lane_id=official-sources
task=Primary-source ledger for macOS sandbox/process/network, MPS, local Transformers/SigLIP loading, Python macOS distribution, and FFmpeg documentation
model_reasoning=GPT-5.6 Luna / medium (effective model supplied by orchestrator)
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260913-macos-native-transition-codex/official-sources
branch=agent/run-20260913-macos-native-transition-codex/official-sources
base_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
head_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/official-sources.md
```

Research access date: **2026-09-13 (Europe/Istanbul)**. Sources below are official project/vendor documentation only. “Supports” means the source directly documents the claim; it is not runtime validation of this repository.

## Ledger

| Area | Primary source (exact URL) | Claim supported / applicability | Negative finding and boundary |
|---|---|---|---|
| App Sandbox | [Apple — App Sandbox](https://developer.apple.com/documentation/security/app-sandbox) | App Sandbox limits access to system resources and user data through requested entitlements. Apple lists network client/server, file access, and “Embedding a command-line tool in a sandboxed app” as separate topics. Useful as the top-level security boundary for a native host. | Does not establish that this project’s future entitlements are sufficient; no project-specific signing or runtime observation is supplied. |
| Network client | [Apple — com.apple.security.network.client](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.client) | Boolean entitlement allowing a sandboxed app to open outgoing network connections. Apple notes TCP entitlements constrain initiation, while UDP entitlements constrain initiation and data flow. | Does not authorize cloud/provider use by itself and does not prove an app has the entitlement; signing inspection remains required. |
| Network server | [Apple — com.apple.security.network.server](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.server) | Boolean entitlement allowing other computers to initiate connections to the sandboxed app (incoming/server). | Does not imply a local child-process protocol or permit arbitrary IPC; no runtime listener is evidenced. |
| Sandbox + helper process | [Apple — Process](https://developer.apple.com/documentation/foundation/process) and [Apple — diagnosing sandbox violations](https://developer.apple.com/documentation/security/discovering-and-diagnosing-app-sandbox-violations) | `Process` runs a subprocess with inherited environment; Apple explicitly states child processes created by a sandboxed app inherit the parent sandbox. For distinct entitlements Apple recommends XPC services, login items, or a helper app. A helper launched by `Process`/fork+exec inherits the same sandbox. | Therefore a bundled Python/FFmpeg executable launched directly is not an entitlement escape hatch. These pages do not validate code signing, hardened runtime, notarization, or this repo’s eventual helper packaging. |
| Process argument/environment behavior | [Apple — Process arguments](https://developer.apple.com/documentation/foundation/process/arguments) and [Apple — Process environment](https://developer.apple.com/documentation/foundation/process/environment) | Arguments are passed as `argv[]` without shell expansion; environment is inherited unless explicitly replaced before launch. This supports an explicit argv/env contract for a local worker. | Does not prove safety of arbitrary user-controlled arguments, nor define a product-level protocol/schema. |
| App Sandbox diagnosis | [Apple — Protecting user data with App Sandbox](https://developer.apple.com/documentation/security/protecting-user-data-with-app-sandbox) | Apple documents that a sandboxed app lacks unrestricted home-folder access, and shows `codesign -dvvv --entitlements - <path>` as a way to inspect the App Sandbox entitlement. | This is a diagnostic procedure, not evidence that the future app is sandboxed or that selected file permissions work. User permission may still be required even when an entitlement exists. |
| PyTorch MPS | [PyTorch — MPS backend](https://docs.pytorch.org/docs/stable/notes/mps.html) | MPS maps PyTorch operations to Metal/MPS Graph and kernels. Official example checks `torch.backends.mps.is_available()` and `is_built()`, then uses `torch.device("mps")` and moves model/tensors to it. | Availability is conditional on build, macOS version, and MPS-capable hardware; docs do not establish this machine’s availability, throughput, operator coverage, or numerical parity. Current page notes macOS 14.0+ in its availability example. |
| PyTorch MPS limitation | [PyTorch — MPS backend (main)](https://docs.pytorch.org/docs/main/notes/mps.html) | Official docs state MPS does not support `torch.float64`/`torch.double` or `torch.complex128`; computations needing double precision must run on CPU. | No claim should assume all CPU operators or dtypes transparently run on MPS; fallback behavior and performance require local tests. |
| Transformers offline loading | [Hugging Face — Transformers installation/offline mode](https://huggingface.co/docs/transformers/main/installation) | Official docs say offline use requires model files downloaded/cached ahead of time; `HF_HUB_OFFLINE=1` prevents HTTP calls, and `from_pretrained(..., local_files_only=True)` loads only local files. Cache defaults/priorities (`HF_HUB_CACHE`, `HF_HOME`, `XDG_CACHE_HOME`) are documented. | This does not prove a model is present, complete, compatible, or licensed for redistribution. It also does not prove every transitive library avoids network access; a hermetic local test is required. |
| Transformers local directory | [Hugging Face — Loading models](https://huggingface.co/docs/transformers/main/models) | `from_pretrained()` accepts weights/configuration from the Hub or a local directory, supporting a local model bundle contract. | The page does not guarantee a particular directory layout beyond what the library expects, nor provide a repository-specific manifest/checksum. |
| SigLIP API | [Hugging Face — SigLIP model documentation](https://huggingface.co/docs/transformers/model_doc/siglip) | Official examples use `AutoModel.from_pretrained("google/siglip-base-patch16-224")`, `AutoProcessor.from_pretrained(...)`, image inputs, and `get_image_features`; notes require `padding="max_length"` for standalone tokenizer/processor as trained. | Examples load from the Hub and even fetch a remote image. They are not evidence of offline operation, Apple Silicon performance, video semantics, or production accuracy. No model weight was downloaded or executed in this lane. |
| Python macOS distribution | [Python.org — Python 3.14.0 release files](https://www.python.org/downloads/release/python-3140/) | Official release page lists a “macOS 64-bit universal2 installer” for macOS 10.15 and later. This supports existence of an official universal2 distribution artifact. | “Universal2” is not proof of a dependency-complete arm64 application bundle, native execution of every extension, or a chosen version’s support policy. No interpreter was installed or executed. |
| FFmpeg capabilities/docs | [FFmpeg — documentation index](https://www.ffmpeg.org/documentation.html) and [FFmpeg — ffmpeg tool documentation](https://ffmpeg.org/ffmpeg.html) | Official docs cover `ffmpeg`, `ffprobe`, codecs, demuxers/muxers, filters, protocols, and libraries. `ffmpeg` is documented as a media converter reading inputs and writing outputs; `-map`, `-formats`, `-codecs`, and `-version` are documented inspection/control surfaces. | Documentation does not establish a redistributable binary’s license configuration, universal2/arm64 build, codec availability, or sandbox behavior. No binary/media processing was run or bundled. |

## Cross-source interpretation for the transition

* A native macOS host can launch a local worker through Foundation `Process`, but the worker inherits the host sandbox. A design needing different privileges should use an Apple-documented XPC/helper-app boundary, with entitlements independently inspected.
* “Offline” for Transformers is an explicit operational mode (`HF_HUB_OFFLINE=1`, local files only) after assets are provisioned. It is not equivalent to “no network entitlement”; the host should make network policy explicit and test the no-egress path.
* MPS should be treated as capability-detected acceleration with CPU fallback/limitations, not as a settled runtime guarantee. Official docs do not validate the target Mac or model/operator compatibility.
* Python universal2 and FFmpeg documentation support candidate packaging research only. They do not settle architecture, signing, notarization, license, or reproducibility decisions.

## Negative findings / NOT_OBSERVED

The following were intentionally not asserted because no primary source in this ledger proves them and no runtime execution was authorized: target-machine MPS availability; arm64-native wheels for the exact dependency lock; a complete offline SigLIP bundle; model weights or license permission for redistribution; FFmpeg binary architecture/build flags; App Sandbox entitlements/signing/notarization; network egress absence; or performance/accuracy thresholds.

## Checks and scope

* Read-only research via official vendor/project pages; no package installation, model download, media access, provider request, or runtime execution.
* Only this lane memo is writable under the lane contract. No canonical implementation files changed.

