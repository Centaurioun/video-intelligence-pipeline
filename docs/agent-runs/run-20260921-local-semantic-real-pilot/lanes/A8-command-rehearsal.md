# Lane A8 — persistent local-index command rehearsal

## Identity and scope

- Run: `run-20260921-local-semantic-real-pilot`
- Lane: `A8-command-rehearsal`
- Requested base: `c74a5206bb234b4168a4058d081a7d7bc6d827cf`
- Effective model: `gpt-5.6-luna`, reasoning `medium`
- Scope: inspect the persistent local-index CLI surface and construct the bounded real index/query command shape.
- Write scope: this memo only. No implementation, fixture, media, model, or index artifacts were changed or created in the repository.

## Evidence inspected

At the requested base, `experiments/persistent_local_index/cli.py` defines two required subcommands:

- `index`: `--input`, `--index-root`, `--model-root`, `--weights-sha256`, `--model-identity`, `--model-revision`, `--device {cpu,mps}`. `--model-identity` and `--model-revision` have parser defaults but are required by real mode (`REAL_MODEL_IDENTITY_AND_REVISION_REQUIRED`); do not omit them.
- `query`: `--index-root`, `--model-root`, `--weights-sha256`, `--model-identity`, `--model-revision`, one or more `--query` occurrences, `--top-k` (default `5`), and `--device {cpu,mps}`. The query path likewise rejects missing real identity/revision.

The hidden `--fake-embedder` option is synthetic-test-only and must not appear in the real pilot commands. The parser has no `--authorization`, `--output-root`, or runtime-venv option; authorization/output/report handling belongs to the surrounding pilot/FVS workflow, not this persistent-index CLI.

## Exact bounded real command shape

Use the authorized local source/model/index values from `docs/authorizations/2026-09-21-kolaj-1-uzun-local-semantic-pilot.json`:

```sh
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python \
  -m persistent_local_index.cli index \
  --input /Users/yusuf/Movies/kolaj-1-uzun.mp4 \
  --index-root /Users/yusuf/.local/share/video-intelligence-pipeline/pilots/2026-09-21-kolaj-1-uzun/index \
  --model-root /Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed \
  --weights-sha256 2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8 \
  --model-identity google/siglip-base-patch16-224 \
  --model-revision 7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed \
  --device mps
```

After a successful index, the exact query shape is:

```sh
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python \
  -m persistent_local_index.cli query \
  --index-root /Users/yusuf/.local/share/video-intelligence-pipeline/pilots/2026-09-21-kolaj-1-uzun/index \
  --model-root /Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed \
  --weights-sha256 2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8 \
  --model-identity google/siglip-base-patch16-224 \
  --model-revision 7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed \
  --query "<pilot query text>" \
  --top-k 5 \
  --device mps
```

For multiple query strings, repeat `--query` once per string; do not pass a single shell-joined list. The CLI emits JSON to stdout. Index JSON includes `generation_id`, counts, device, and per-input disposition. Query JSON includes `generation_id`, `top_k`, and per-query hits with source hash/path, PTS/timebase, human timestamp, and thumbnail status.

## Synthetic rehearsal and observed limitation

The committed synthetic acceptance test uses the same module surface with `--fake-embedder`, a generated media directory, a temporary index root, and a synthetic model root. Its subprocess form is:

```sh
PYTHONPATH=experiments:. python -m persistent_local_index.cli index \
  --input <synthetic-media-dir> --index-root <tmp-index> \
  --model-root <synthetic-model-root> --weights-sha256 <synthetic-digest> \
  --model-identity <synthetic-identity> --model-revision <synthetic-revision> \
  --device cpu --fake-embedder
```

I attempted `--help`, `index --help`, and `query --help` from an isolated archive of the requested base. All three were `NOT_OBSERVED` at runtime because this shell Python lacks `PIL`; import fails in `persistent_local_index.media` before argparse is reached (`ModuleNotFoundError: No module named 'PIL'`). Argument names above are therefore parser-source verified from the exact base commit, while help output itself was not claimed.

## Verdict

`PASS_STATIC_COMMAND_SHAPE__HELP_NOT_OBSERVED_DEPENDENCY_MISSING`

The real command shape is complete and uses only explicitly authorized source/model/index values. Parent should execute it only in the dependency-complete pilot environment after its own authorization and preflight gates; this lane did not execute real indexing, querying, model loading, media decoding, or network access.
