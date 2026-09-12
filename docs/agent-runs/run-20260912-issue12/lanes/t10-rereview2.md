# T10 re-review 2

- Run/lane: `run-20260912-issue12/t10-rereview2`
- Scope: `450ab97..1e0eb72`
- Base/head reviewed: `450ab97` → `1e0eb7258765a8855b13b21ac90a7bbb251cdad1`
- Model/reasoning: `gpt-5.6-luna`, medium
- Verdict: **NEEDS_WORK** (one blocker)

## Verified

- Same `REPORTED` manifest accepts both modes in fresh subprocesses with their
  mode-specific canonical digests. Each invocation appends one distinct
  `repeat` attempt and comparison: `frozen-index` and `full-pipeline` have
  different attempt IDs and both return exit `0` / `EQUAL`.
- Focused tests: `10 passed`.
- Full Gate-0 suite: `130 passed`.
- Verifier:
  `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --repeatability --repeat-comparison-closure --synthetic-only --deny-network --secrets --redaction --prohibited-artifacts --no-provider`
  passed all requested flags.

## Blocker

`src/gate0/cli.py` only rejects non-dict entries in `repeat_comparisons`; it
does not validate the required comparison-map fields against the manifest
schema. A `REPORTED` manifest with `repeat_comparisons=[{}]` (or a dict with
only `mode`, or only partial required fields) is accepted, appends a new
comparison, and exits `0`; the scoped requirement is malformed comparison
maps must exit `20`. Reproduction with each of `{}`, `{'mode':
`'frozen-index'`}`, and a partial comparison map returned exit `0`.

The existing regression only covers a string record (`"not-a-record"`), not a
malformed mapping. Add a schema-complete validation of existing comparison
records before matching/appending, and a regression asserting exit `20` for a
malformed mapping.

## Commands

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_cli_repeatability.py tests/gate0/integration/test_verifier.py -q
10 passed in 0.31s

PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
130 passed in 0.47s

git diff --check
not run in this re-review (review range is clean; no whitespace issue observed)
```

No files other than this lane memo were modified. No network, model/provider,
real-media, or dependency activity was used.
