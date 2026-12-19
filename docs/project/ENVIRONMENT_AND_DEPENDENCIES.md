# VIP Engineering Environment and Dependencies

**Status:** host-local engineering inventory; paths below describe the Owner's current macOS workstation, not product runtime constants.
**Last verified:** 2026-12-18T20:10:07Z.
**Authority:** repository locks and current Owner instructions take precedence. Environment mutation is serialized under `ENV_ADMIN`.

## Shared Python engineering environment

The designated shared interpreter is `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (CPython 3.13.18, macOS arm64). The environment is read-only for ordinary workers. Its current measured size is 708 MiB. `.venv/` is ignored by Git (`.gitignore:6`).

Installed engineering and test dependencies verified in this environment:

| Package | Version | Role / source |
|---|---:|---|
| pip | 26.2.2 | Environment package tool |
| pytest | 8.3.3 | Test runner; matches `requirements/gate0.lock` |
| NumPy | 2.5.5 | Existing test-support dependency; not pinned in the two listed locks |
| Pillow | 13.0.0 | Existing test-support dependency; not pinned in the two listed locks |
| MCP | 2.3.0 | `requirements/vip04-mcp.lock` |
| torch | 2.15.0 | Test-only support for a generated CPU tensor fixture; installed from the existing local uv cache, offline |

`requirements/gate0.lock` pins pytest 8.3.3. `requirements/vip04-mcp.in` pins MCP 2.3.0 and `requirements/vip04-mcp.lock` pins its resolved set. NumPy and Pillow are installed test support but are not pinned by those two locks. The repository does not declare Torch in these locks; a focused fixture directly imports `torch` and creates CPU tensors. Torch was therefore added as an engineering test extra at the version already present in the protected local runtime. The offline `uv pip install --offline --python <shared-interpreter> torch==2.15.0` resolved ten packages, installed nine packages, and used zero network bytes. No torchvision, Transformers, Sentence Transformers, Safetensors, or ONNX Runtime package is installed in the shared environment because those are not needed by the engineering locks or this test fixture.

The previous reference environment at `/Users/yusuf/.codex/worktrees/211e/video-intelligence-pipeline/.venv` is 73 MiB and remains preserved. It has pytest, NumPy, Pillow and MCP, but no Torch. No consumer release evidence was available during this task, so retain it as `REQUIRED_RECOVERY` until its owner records release.

### Worker dispatch and usage rules

Every test-capable task packet must include:

- Absolute interpreter: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`.
- Exact candidate worktree path and pinned commit/tree.
- Candidate-local import roots, normally `<candidate>/src:<candidate>/experiments:<candidate>`.
- Shared environment is read-only; dependency/environment mutations require serialized `ENV_ADMIN` ownership.
- No autonomous virtual environment creation or package installation.
- Before implementation or tests, verify interpreter execution, Python/architecture, required import/version availability, `python -m pip check`, candidate-local import origins, and temporary-file access in the actual execution context.
- Use `PYTHONDONTWRITEBYTECODE=1`, disable pytest's cache provider, and place basetemp/scratch outside the candidate when practical.
- Return exact interpreter, package versions, candidate-local imported module paths, command and exit status. Send missing/incompatible dependencies to `ENV_ADMIN`.
- Reuse local model artifacts and package caches. Do not download an existing model or mutate protected runtime environments.
- Identify worktree and writer leases before dispatch; release completed leases and avoid unnecessary worktrees.

### Verification commands

```sh
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -c 'import sys,platform,pytest,numpy,PIL; print(sys.executable,sys.version,platform.machine(),pytest.__version__,numpy.__version__,PIL.__version__)'
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pip check
git check-ignore -v .venv
```

Expected: the absolute interpreter above, Python 3.13.18 / arm64, pytest 8.3.3, NumPy 2.5.5, Pillow 13.0.0, no broken requirements, and `.venv/` ignored.

## Dependency groups and operational separation

| Group | Current evidence and ownership |
|---|---|
| Shared engineering/test | The two Python locks above; NumPy, Pillow, pytest and MCP are available in the shared environment. Torch 2.15.0 is a narrowly needed test extra. Shared mutation is ENV_ADMIN-only. |
| Protected model runtime | Existing environment root `/Users/yusuf/VIP-Workspace/runtime/environments/`; specifically designated B12 interpreter `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python`. It executes CPython 3.13.18 arm64 and exposes Torch 2.15.0, TorchVision 0.29.2, Transformers 5.27.0, Sentence Transformers 6.3.0, Safetensors 0.8.0, NumPy 2.5.5 and Pillow 13.0.0. The pip module is absent. Do not modify or use for protected model operations without the relevant release. Package availability was inventoried through distribution metadata/import availability only; active model, MPS and B12 readiness is `NOT_OBSERVED`. |
| Native macOS development | Xcode 27.3, Swift 6.3.3, macOS SDK 27.3 at `/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`. No app/Bridge launch or native build was part of this inventory. |
| External video tools | `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe`, version 9.0.2, arm64. H.264 `libx264`, HEVC VideoToolbox, ProRes, MOV/MP4 and Matroska/WebM capabilities are present. A generated one-frame 32×32 H.264 MP4 encoded and probed successfully, then its temporary directory was removed. Repository execution remains subject to synthetic-only input and applicable FFMPEG resource leases. No system package changes were made. |
| Optional/deferred | ONNX Runtime is not present in the shared engineering environment. The local ONNX asset manifest records a prior local Transformers.js CPU text smoke and WebGPU `NOT_VERIFIED`; it does not qualify that artifact for a VIP route. Do not substitute it for the selected protected PyTorch/MPS route. |

The supported development package sources are the repository's committed lockfiles and the local uv cache. Public registry retrieval is permitted only for an exact missing routine engineering prerequisite under current Owner policy, with package/version/source/bytes recorded. Never download model weights, checkpoints or media as a dependency recovery action.

### RUL-351 dependency decision: six refinement passes

1. The recorded failure occurred at a direct `import torch` inside `_fixed_fake_runtime_inputs`; it is an environment failure before fixture tensor construction.
2. The committed Python locks do not include Torch, and the test fixture uses Torch only for generated CPU tensor values; this does not make Transformers, model weights or MPS a required test dependency.
3. Reusing the existing protected runtime for the pytest invocation was unsuitable: its interpreter has no pytest module and must remain operationally isolated. Cross-environment package path injection and site-packages symlinks are unsupported.
4. The existing uv cache contains a compatible macOS arm64 CPython 3.13.18 Torch 2.15.0 build; that exact version is also present in the already existing runtime. Offline shared-environment installation is proportionate and avoids public download.
5. `pip check`, Torch import, CPU tensor creation and the authorized exact test-node retry verified the environment change. The retry exposed a separate missing `test_pilot_index` helper; no fixture edit or second retry is warranted under the one-retry grant.
6. Durable policy: keep the engineering environment shared and read-only for workers, treat Torch as a test-only extra, keep production/model frameworks in protected runtime environments, and have ENV_ADMIN add only exact prerequisites from local artifacts when available. The new Agent guidance and this inventory encode those boundaries.

## Existing model and runtime inventory

- PyTorch/Sentence Transformers model assets: `/Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors/`. Static inventory shows `model.safetensors` (1,488,915,288 bytes), tokenizer and processor configuration/assets. `/Users/yusuf/VIP-Workspace/runtime/registry/resources.json` records revision `f9972ac22e696a105c482202646979e33e4b5a1e`, inventory SHA-256 `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`, and matching expected/recorded SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` for `model.safetensors`; this existing registry metadata was inspected but the model file was not rehashed. `upstream_authenticity_established` is false. No weights were opened or loaded in this task.
- ONNX Q4 text-only assets: `/Users/yusuf/embeddinggemma-2-onnx/` (197 MiB). `/Users/yusuf/embeddinggemma-2-onnx/MODEL-MANIFEST.json` pins source revision `daa72c51243991dfcaf9f9137d2c573d8f7790c0` and lists `onnx/model_q4.onnx` plus required external `onnx/model_q4.onnx_data`, config, processor and tokenizer files, with local SHA-256 digests and prior artifact verification. Runtime qualification for the VIP route remains `NOT_QUALIFIED_FOR_VIP_ROUTE`; WebGPU remains unverified. No model was loaded or executed.
- Protected runtime storage: `/Users/yusuf/VIP-Workspace/runtime/` (6.0 GiB). Preserve all environments, weights, evidence and registry records. Operational readiness is `NOT_OBSERVED` unless an applicable qualification receipt says otherwise.
- Existing caches: uv `/Users/yusuf/.cache/uv` (24 GiB), Hugging Face `/Users/yusuf/.cache/huggingface` (18 GiB), pip `/Users/yusuf/Library/Caches/pip` (11 MiB). Preserve model and reusable wheel/cache entries; do not clear caches wholesale.

## RUL-351 verification receipt

- **Verified:** shared interpreter runs as CPython 3.13.18 arm64; pytest 8.3.3, NumPy 2.5.5, Pillow 13.0.0 and MCP 2.3.0 import from the shared `.venv`; Torch 2.15.0 imports from the shared `.venv` and a CPU-only synthetic tensor `[1, 2]` round-trips; `pip check` reports no broken requirements; `.venv` is Git-ignored; candidate source imports resolve under the pinned composition worktree; temporary file create/remove passed; isolated generated pytest smoke passed (1 passed); synthetic FFmpeg H.264 encode and FFprobe inspection passed (`h264,32,32`).
- **Candidate-bound retry:** immutable composition commit `89abd2215714511826a29d41fbf11c7a7b8a52fd`, tree `3a476ffadcaa16fccee23993ce4612da936dbd0c`, worktree `/Users/yusuf/.codex/worktrees/7fdf/video-intelligence-pipeline`. Prior focused aggregate remains 86 passed / 1 skipped / 1 failed. One authorized exact-node retry used the shared interpreter, `PYTHONDONTWRITEBYTECODE=1`, candidate-local `src` and `experiments` import roots, `-p no:cacheprovider`, and external pytest basetemp. The fixture passed its CPU tensor portion but the test failed at `_verified_build_for_video_identity` with `ModuleNotFoundError: No module named 'test_pilot_index'`; no file with that module name exists in the candidate's `tests` tree. This is the observed retry result, not composition acceptance. No further retry or candidate edit was made.
- **Environment result:** `READY_WITH_EXPLICIT_ENVIRONMENT_LIMITATIONS`. Shared engineering readiness is verified for the listed dependencies. The exact candidate test node still has an unresolved missing test-helper module. A fresh full composition run is not claimed.
- **Not observed:** current protected model/MPS/B12 operation; ONNX Runtime VIP compatibility; FFmpeg media behavior; native app or Bridge behavior. No protected model import/construction/inference, MPS initialization, source-media access, model download, product source mutation, or runtime mutation occurred.
- **Disk/worktree:** available disk was 38 GiB at the end of the task. Targeted sizes above are single-location `du` observations (shared Git objects are not summed). No worktree or cache could be proven redundant with the available bounded lease/process evidence; none was removed. The 535 registered worktree count is an observation, not proof that any one is idle.
- **Reference environment:** the 211e environment remains preserved pending explicit consumer release. No claim is made that all historical worktree consumers are terminal.
