# Lane A3 — runtime/device verification

- Run: `run-20260921-local-semantic-real-pilot`
- Lane: `A3-runtime-device`
- Base SHA: `c74a5206bb234b4168a4058d081a7d7bc6d827cf`
- Executor: Codex; effective model/reasoning: `gpt-5.6-luna` / `medium`
- Scope: read-only runtime, import/version, MPS capability, and FFmpeg tool checks. No installation, network fetch, model load, or media execution was performed.

## Observed runtime

Commands were run from the lane worktree with `PYTHONPATH=experiments:src` where import checks needed the repository packages.

| Check | Result |
|---|---|
| Python executable | `/opt/homebrew/opt/python@3.14/bin/python3.14` (symlink invoked as `/opt/homebrew/bin/python3`) |
| Python | CPython `3.14.7` (`3.14.7 (main, Aug 5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]`) |
| Platform | macOS `26.6.2`, `arm64` |
| Python purelib/platlib | `/opt/homebrew/lib/python3.14/site-packages` |
| `numpy` | imported, version `2.5.1` |
| `persistent_local_index` | imported from `experiments/persistent_local_index`; no package version attribute observed |
| `vip_fvs` | import failed because its `PIL` dependency is absent |
| `torch` | `ModuleNotFoundError: No module named 'torch'` |
| `PIL` | `ModuleNotFoundError: No module named 'PIL'` |
| `pytest` | `ModuleNotFoundError: No module named 'pytest'` |

## MPS status

`torch` is not installed in the active Python environment. Consequently `torch.backends.mps.is_built()` and `torch.backends.mps.is_available()` were not callable and are recorded as `NOT_OBSERVED`; this is not evidence that MPS is unavailable. No installation was attempted.

## FFmpeg tools

| Tool | Result |
|---|---|
| `ffmpeg` | `/opt/homebrew/bin/ffmpeg`, version `9.0.1` |
| `ffprobe` | `/opt/homebrew/bin/ffprobe`, version `9.0.1` |
| Build/compiler | Apple clang `21.0.0`; Homebrew prefix `/opt/homebrew/Cellar/ffmpeg/9.0.1_1` |

Both executables responded successfully to `-hide_banner -version`. No decode or media processing was run.

## Lane verdict

`RUNTIME_DEVICE_PARTIAL`: Python and FFmpeg are present and identified, but the active interpreter lacks the real semantic runtime dependencies (`torch`, Pillow, and pytest). MPS capability is `NOT_OBSERVED`. This lane provides no authorization to install dependencies or load a model; a later pilot setup step must resolve the dependency/runtime environment before real local-semantic execution.

