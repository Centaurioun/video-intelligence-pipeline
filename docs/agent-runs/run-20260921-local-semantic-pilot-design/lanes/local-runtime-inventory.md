# Local runtime inventory lane

## Preflight tuple

`run_id=run-20260921-local-semantic-pilot-design; lane_id=local-runtime-inventory; branch=agent/run-20260921-local-semantic-pilot-design/local-runtime-inventory; base_sha=f33080d6562b8d7ff0a3e72c712a8e7379d056ff; head_sha_at_start=f33080d6562b8d7ff0a3e72c712a8e7379d056ff; model=gpt-5.6-luna; reasoning=medium; mode=REVIEW_ONLY`

Working tree was clean at lane start. This lane writes only this memo. Inspection
was read-only: no install, model load/download, network/provider request, or
real-media execution was performed.

## Local model asset inventory

Recorded root:

`/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

The directory exists and contains the expected local assets: `config.json`,
`preprocessor_config.json`, `model.safetensors`, `tokenizer.json`,
`tokenizer_config.json`, `special_tokens_map.json`, `spiece.model`,
`README.md`, and `BIG_VISION_LICENSE.txt`. The directory occupies 778M. The
weight file is 812,672,320 bytes and its fresh SHA-256 is:

`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

This exactly matches the task packet’s recorded digest. File metadata showed
the historical September 13, 2026 mtimes; no file was changed by this lane.

**Local model state: `VERIFIED_PRESENT_MATCHING`.**

## Runtime inventory

### Historical recorded runtime

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python`
is present and reports Python 3.14.7. Its installed/importable package versions
are:

| Package | Version |
|---|---:|
| torch | 2.14.0 |
| transformers | 5.17.0 |
| tokenizers | 0.23.2 |
| sentencepiece | 0.2.2 |
| safetensors | 0.8.0 |
| Pillow | 12.3.0 |
| numpy | 2.5.3 |

Importing torch succeeded; `torch.backends.mps.is_built()` and
`torch.backends.mps.is_available()` both returned `True`. This is sufficient
runtime evidence for the historical local SigLIP path without installing
anything. It does not authorize a new model inference or real-media run.

### Current project/default runtime

The project has no `pyproject.toml`, `uv.lock`, or project `.venv` at this
base. `/opt/homebrew/opt/python@3.14/bin/python3.14` (also `python3`) reports
Python 3.14.7 and imports only numpy 2.5.1 among the requested stack; torch,
transformers, tokenizers, sentencepiece, safetensors, and Pillow are not
installed there. `uv pip list --python` confirms the default environment has
only the base scientific/runtime packages (numpy, pandas, pip, etc.).

FFmpeg tooling is available independently: `/opt/homebrew/bin/ffmpeg` and
`ffprobe`, both version 9.0.1 (Apple clang build, observed locally).

## Readiness determination

**Local runtime state: `READY` when explicitly pinned to the recorded
historical venv; `PARTIAL` for the default project Python.** The implementation
can reuse the existing historical venv without installation. The design must
make the venv/path explicit (or provide a future lock/bootstrap unit) rather
than assuming the default `python3` can import the model stack. Runtime
availability alone does not bypass local model digest checks or offline/real-
media authorization gates.

## Handoff

Use the historical venv as the current compatible local runtime and record its
exact executable/package versions in the design’s runtime contract. Treat the
default project interpreter as not ready for real embedding until a separate,
authorized environment/bootstrap change is made. No product code or canonical
branch was changed.

Lane verdict: `READY_HISTORICAL_RUNTIME; PARTIAL_DEFAULT_PROJECT_RUNTIME`.

