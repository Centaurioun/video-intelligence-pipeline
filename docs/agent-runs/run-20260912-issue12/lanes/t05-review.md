# T05 review lane memo

- Run/lane: `run-20260912-issue12/t05-review`
- Candidate: `0ef389ca6bc87791c02111c04e2c67f16429e971`
- Base: `1868e5e`
- Scope: review-only; rational temporal sampling, decoder seam, extract wiring,
  fixture catalog/golden and T05 media tests.
- Preflight: `python3 /Users/yusuf/Repos/video-intelligence-pipeline/.agents/skills/video-intel-orchestrator/scripts/preflight.py --json`
  returned `ok: true`, clean lane, linked worktree. The repository-local skill
  path is absent in this linked worktree, so the absolute script was used.

## Verification

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/media -q` → **10 passed**.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q` → **82 passed**.
- `git diff --check 1868e5e..HEAD` → exit 2 due new blank lines at EOF in the candidate files (non-blocking style issue).

## Findings

### 🔴 Spec blocker — wire serialization drops required provenance fields

`src/gate0/temporal.py:80-90` defines `SampleTarget` fields for `stream_index`,
`dts_ticks`, `frame_index`, and `source_frame_identity`, but `to_dict()` never
serializes them. T05 requires the sample-target row to persist stream, decoder
ordinal, presentation order, DTS/frame index when available, source-frame
identity, duplicate reason, and named coverage failures. A downstream artifact
serializer using this method silently loses those fields, making the persisted
manifest non-auditable and violating the canonical row contract. Serialize each
available field with the same omission rule as the other optional fields and add
an assertion over the resulting wire row.

### 🔴 Spec blocker — missing-PTS frames are silently collapsed into NO_COVERAGE

`src/gate0/temporal.py:106-124` skips `raw_pts_ticks is None` and emits
`NO_COVERAGE` when no valid frame is selected. The T05 RED/GREEN contract
requires missing PTS to produce an explicit named coverage/failure row, never a
silent repair or generic absence. Preserve the affected frame/status evidence
and emit the named missing-PTS status (or an equivalent explicit failure code)
in the target row. Add a test where the only candidate at a target has missing
PTS and assert the named status.

### 🔴 Spec blocker — fixture catalog is not the required seven-entry contract

`tests/gate0/fixtures/catalog.json:3-9` has only IDs, source, time base, and PTS
sequences (with duplicate state on one row). The plan requires every fixture to
record generation/tool version, codec/container or fake-decoder source, exact
time base, PTS sequence, duration, duplicate state, expected eight-target
schedule, selected PTS/frame or named failure, generation/check-in method, and
checksum. The checked-in catalog therefore cannot act as the required oracle or
prove boundary, missing-PTS, nonzero-origin, equal-PTS, and selection outcomes.
Populate the complete per-fixture records and validate the exact seven IDs.

### 🟡 Important quality/spec gap — temporal golden is only a schedule label

`tests/gate0/fixtures/golden/temporal.json:2-5` records the generic schedule,
selection rule, and pooling label but no fixture-specific selected frame/PTS,
failure, boundary, or rational mapping outcomes. Consequently the passing tests
do not exercise the catalog oracle required by T05. Add deterministic expected
outcomes for the seven fixtures and compare implementation results against them.

### 🟡 Important correctness gap — selection does not implement the declared tie
ordering

`src/gate0/temporal.py:106-118` returns the first iterable frame satisfying the
predicate. For equal PTS, the contract requires decoder ordinal, then bytewise
source-frame identity to establish the frozen order. If an injected decoder
supplies equal-PTS frames in a different order (or ordinals are non-monotone),
this implementation chooses iteration order rather than the declared tie key.
The adapter must either guarantee and record the presentation sequence ordering,
or deterministically apply the declared ordinal/identity tie rule and reject a
missing tie key. Add a non-monotone equal-PTS test.

### 🟡 Important correctness gap — origin/time-base consistency is unchecked

`src/gate0/temporal.py:95-112` derives the origin from the first valid raw tick,
then normalizes every frame using that raw origin while accepting each frame's
independent time base. The contract defines origin and stream time base as the
selected stream mapping; mixed/ambiguous time bases must be rejected or emitted
as named failures, not cross-multiplied against an implicit first-frame tick.
Validate a single declared stream time base (and explicit origin) before
sampling, with a regression test for mixed time bases.

### 🟡 Important test gap — repeated-slot pooling and conservation are not tested

`tests/gate0/media/test_sampler.py:23-35` checks duplicate labeling and row
count, but never calls `aggregate_target_slots`/`pool_target_slots`, and the
conservation assertion is a hand-written succeeded+failed count rather than the
canonical helper. Add a test that verifies ascending `(window, tick)` pooling,
duplicates retained, and `target_conservation()` over multi-window rows.

### 💭 Nit — candidate introduces blank-at-EOF whitespace

`git diff --check 1868e5e..HEAD` reports blank lines at EOF in the new/changed
files. Remove the extra blank lines before integration.

## Verdict

- **SPEC: ❌ NOT APPROVED** — the required provenance wire fields, explicit
  missing-PTS accounting, and complete seven-fixture oracle are absent; tie and
  time-base handling also need contract clarification in code/tests.
- **QUALITY: ❌ NOT APPROVED** — focused and full suites pass, but current tests
  do not cover the load-bearing persistence and oracle behavior above.

The candidate must not be integrated until the 🔴 findings are corrected and
the 🟡 temporal contract/test gaps are addressed or explicitly ruled on by the
main integrator.
