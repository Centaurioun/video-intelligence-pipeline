# Bounded remediation lane memo

- run: `run-20260922-real-source-fvs-mainline-v1`
- lane: `bounded-remediation`
- worktree: `/tmp/goal-real-fvs-remediation`
- branch: `agent/run-20260922-real-source-fvs-mainline-v1/remediation`
- base: `d7710c505bbd731407bdec3013a12f9a36a73a56`
- effective model/reasoning: `gpt-5.6-luna / medium`
- write mode: `CANDIDATE_WRITE`
- production/protected media/provider/network/model activity: `NONE`

## Scope

Generation 1 remediation for the independent certification-B findings only:
strict sealed authority digests, success receipt path revalidation and
owner-authorized output-root containment, malformed timebase refusal, and
stream-scoped source-PTS evidence.

## RED regressions

Added adversarial/unit regressions covering:

- all four malformed producer authority digests without passing a strictness
  flag;
- malformed source timebase values;
- PTS rows that omit stream identity;
- relative success output references;
- success artifacts outside an explicitly supplied owner output root;
- malformed receipt timebases.

The repository has no available `pytest` executable or installed pytest module
in this lane, so the pytest RED/GREEN runs are `NOT_OBSERVED` with an exact
environment error: `command not found: pytest` (and
`python3 -m pytest`: `No module named pytest`).

## Implementation

- `verify_preview` now defaults to strict sealed digest binding and always
  compares producer digest fields when sealed plan/authorization authority is
  supplied; the compatibility keyword remains accepted but cannot weaken the
  boundary.
- Verifier authority timebases must be exact positive integer `{num, den}`
  records, and source evidence PTS rows must carry the selected stream index;
  top-level `pts_ticks` must be explicitly stream-scoped.
- Successful receipts require absolute output and attestation references,
  revalidate output bytes/digest unconditionally, and support an explicit
  `authorized_output_root` on create/load/build. Receipt building binds the
  owner authorization output root.
- Receipt timebases reject booleans, strings, zero, and non-integer values.

## Verification

- `python3 -m py_compile` on both changed source files and both changed test
  files: PASS.
- `git diff --check`: PASS.
- Direct import-isolated boundary checks for malformed timebase, unscoped PTS,
  receipt output digest, relative refs, and owner-root containment: PASS.
- `bash scripts/verify-workspace.sh`: expected lane failures remain for
  non-main branch, pre-existing reference-pack integrity/prototype env state,
  and pre-existing unexpected `src/vip_fvs/real_receipt.py`; no new failure was
  attributed to this patch.
- Focused pytest and full pytest suite: `NOT_OBSERVED` because pytest is not
  installed in the environment.

## Verdict

`READY_FOR_PARENT_REVIEW`; no blockers beyond the documented unavailable test
runner and pre-existing workspace verifier exclusions.
