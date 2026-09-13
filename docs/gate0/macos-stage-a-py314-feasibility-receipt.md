# Native macOS Stage-A Python 3.14 Feasibility Receipt

Run: `run-20260913-macos-stage-a-py314-continuation`

Disposition: `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_PASS`

The requested interpreter `/opt/homebrew/bin/python3` resolved to
`/opt/homebrew/Cellar/python@3.14/3.14.7/Frameworks/Python.framework/Versions/3.14/bin/python3.14` (CPython 3.14.7, arm64, `macosx-26.0-arm64`). Executable SHA-256: `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`. Homebrew formula: `python@3.14 3.14.7`, prefix `/opt/homebrew/opt/python@3.14`.

The run-scoped venv is `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`; bootstrap pip is 26.2.1. The complete 41-distribution binary lock is `requirements/gate0-macos-stage-a.lock`, digest `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`. `protobuf==7.36.1` is selected as `protobuf-7.36.1-cp310-abi3-macosx_10_9_universal2.whl`, SHA-256 `3cf2ee25d006cee57294a1196ea43b37feb78e0dcd1e8af5c1aeddb777655aca`; `pip check` passed.

Frozen SigLIP `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` was loaded from the absolute local bundle only, offline, CPU-only, with `transformers==5.17.0`. Both feature APIs returned pooled-output objects and the adapter extracted `.pooler_output`; image and text dimensions were 768, finite and non-zero. Authoritative vector digests: image `ebc1b4bcd02b11a163de4d27febfd5f3d031eea39cbb6f9f40ccac694e1dd6ae`; text `d7f2f70b6c6b4121c70eb2fe1e5b9cf9a13eacaeec92549f18e648114a10717e`.

Native FFmpeg/ffprobe 9.0.1 were measured from `/opt/homebrew/bin/ffmpeg` and `/opt/homebrew/bin/ffprobe` as arm64, with digests `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1` and `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`. The synthetic fixture oracle is stream 0, time base `1/1000`, PTS `[0,200,400,600]`; generation argv and fixture digest are persisted by the integration test.

Clean-process receipts: `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/evidence/repeat-1.json` and `repeat-2.json`; `compare_stage_a_receipts` returned `(True, None)`. Processor digest: `d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb`; preprocessing digest: `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`. Resource observations include wall time, Python/child `ru_maxrss`, `hw.memsize`, and `vm_stat`/`vm.swapusage` before/after; simultaneous combined peak remains `NOT_OBSERVED`.

No protected/archive media, network/provider fallback, MPS, model download or mutation, Stage B, held-out scoring, or canonical-main mutation occurred.
