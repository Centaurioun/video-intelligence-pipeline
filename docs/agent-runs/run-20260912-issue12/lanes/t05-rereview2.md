# T05 executable temporal-golden re-review

- Run/lane: `run-20260912-issue12/t05-rereview2`
- Review range: `bbc2a09..162a6393c084deb9606562db53d30c532eff6049`
- Base under review: `bbc2a09`; head: `162a639`
- Worktree: `/private/tmp/issue12-t05-rereview2`
- Branch: `agent/run-20260912-issue12/t05-rereview2`
- Model/reasoning: `gpt-5.6-luna` / `medium`
- Write mode: review-only; this memo is the only changed path

## Preflight and verification

- Absolute repository preflight returned `ok: true`, clean lane, linked
  worktree, and head `162a639`; the repository-local skill directory is not
  present in this linked worktree, so the absolute preflight script was used.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/media -q` → **14 passed**.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` → **86 passed**.
- A direct independent harness reconstructed every catalog fixture, invoked
  `sample_targets()`, projected the serialized rows using the same six
  golden-controlled fields, and asserted equality against all seven golden
  entries; all seven comparisons passed.
- The checksum assertion independently verified every catalog checksum as
  `sha256(item["id"].encode())`; all seven checks passed.
- `git diff --check bbc2a09..162a639` → clean.

## Scoped findings

### Executable temporal oracle: ADDRESSED

The fix adds deterministic `expected_rows` for all seven catalog fixture IDs
in `tests/gate0/fixtures/golden/temporal.json`. The new media test constructs
`DecodedFrame` sequences directly from each catalog entry, executes the real
`sample_targets()` implementation, serializes each row, and compares the
golden-controlled tick, PTS status, coverage status, selected frame ID, raw
PTS, and normalized rational PTS. Explicit missing-PTS, no-coverage, and
boundary rows are included, so the golden is no longer descriptive-only or
unused.

### Catalog checksum verification: ADDRESSED, with a non-blocking caveat

`test_catalog_checksums_and_temporal_golden_rows_are_executable()` verifies
all seven declared checksums and the exact fixture cardinality remains covered
by the existing catalog test. The current checksum convention hashes the
stable fixture ID rather than the complete metadata/content record. The plan
does not define a stronger checksum payload, and this does not block the
scoped re-review; if fixture-integrity checksums are later intended to detect
metadata/PTS edits, the checksum input should be expanded and documented.

### New breakage: none observed

The scoped diff only adds the executable golden test/rows and the prior lane
memo update. Focused media, full Gate-0, direct golden replay, and whitespace
checks are green. No production regression was observed.

## Verdict

- SPEC: **PASS for the scoped prior blocker** — exact fixture-specific temporal
  rows are now executable and checksum declarations are verified.
- QUALITY: **PASS** — no new breakage in the fix range.
- Residual non-blocking note: checksum hashing is identity-only; strengthen
  only if the governing contract later specifies content-integrity semantics.

