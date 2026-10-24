# Validation Log — Gate 2 Final-Review Errata

GOAL_ID: `VIP-CLOSURE-20261024-GATE2-ERRATA`
Branch: `documentation/deepseek-pr-closure-20261024-gate2-errata`
Base candidate: `af617c2c7679deca67b1a26b3bc549ef7585458b`
Environment: macOS, `.venv` Python 3.14.9 (`/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`)
Date: 2026-10-24

All commands below were run from isolated worktrees; the canonical checkout's
pre-existing dirty state was never staged, modified, or committed.

## V1. Primary count correction (R-1)

Read-only worktrees: `/tmp/errata-verify/candidate` at
`af617c2c7679deca67b1a26b3bc549ef7585458b`, `/tmp/errata-verify/base` at
`17edacbe64983ae284f09a8386377200bf538ec3`.

```
cd /tmp/errata-verify/candidate
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  -m pytest tests/gate0 tests/gate2 -q -p no:cacheprovider
# 1292 passed in 209.35s (0:03:29)  [exit 0]

cd /tmp/errata-verify/base
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  -m pytest tests/gate0 tests/gate2 -q -p no:cacheprovider
# 576 passed in 196.20s (0:03:16)  [exit 0]
```

Result: candidate 1292 / pristine base 576. The reviewed claim "1281 passed on
both" is not reproducible and was replaced. Base `tests/gate2` subset = 99
tests; candidate `tests/gate2` subset = 815 tests.

## V2. Gate-2 suite on the errata branch

```
cd .errata-worktrees/gate2-errata
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  -m pytest tests/gate2 -q -p no:cacheprovider
# 815 passed in 14.71s  [exit 0]
```

Documentation-only change; no test or source delta existed to affect the suite.

## V3. Workspace verifier

```
cd .errata-worktrees/gate2-errata
bash scripts/verify-workspace.sh
# exit 1 — "Verification failed with 5 failure(s)"
```

Observed failures (same five as the reviewed candidate; each inherited, none on a
changed path):

1. `FAIL local branch is not main` — by design (feature/documentation branch).
2. `FAIL Python bootstrap or curation script does not compile` — environment-level
   Apple-framework `/usr/bin/python3` 3.9.6 `pycache_prefix` `PermissionError`;
   `scripts/` is byte-identical to base (R-11).
3. `FAIL reference-pack source/map integrity check failed` — inherited
   (`build-reference-pack.py --check`), no `reference-pack/` change.
4. `FAIL prototype .env.local is absent or not ignored` — local-only untracked
   state, not repository content.
5. `FAIL high-confidence secret scan matched file(s):
   docs/audits/2026-10-08-branch-preservation-recovery-certification.json` —
   pre-existing tracked file on `main`, untouched by this Goal.

Source authorization:

```
SOURCE-AUTH unauthorized-count=0
```

(All `src/**` paths remain `AUTHORIZED_HISTORICAL`; no authority widened.)

## V4. Change-scope proof

```
cd .errata-worktrees/gate2-errata
git diff --name-status af617c2c7
# M docs/agent-runs/2026-10-24-deepseek-pr-convergence/GATE2_CONVERGENCE_REPORT.md
# M docs/agent-runs/2026-10-24-deepseek-pr-convergence/ROOT_H_INTERFACE_REQUIREMENTS.md
# A docs/agent-runs/2026-10-24-gate2-errata/ERRATA_REPORT.md
# A docs/agent-runs/2026-10-24-gate2-errata/ERRATA_MATRIX.json
# A docs/agent-runs/2026-10-24-gate2-errata/SIX_CYCLE_REFINEMENT.md
# A docs/agent-runs/2026-10-24-gate2-errata/VALIDATION_LOG.md
```

No `src/`, `schemas/`, `tests/`, `.orchestration/`, `scripts/`, or other product
path is present in the diff. Shared Root-H files are untouched.

## V5. Independent verification lanes

* `verify-findings-a` (read-only): R-5/R-6/R-11/R-12 all **VERIFIED** with
  reproducing probes; R-5 sufficiency confirmed at
  `HEAD=17edacbe6` + candidate tree; R-6 threshold confirmed exactly `>100`;
  R-11 exit/`PermissionError` captured; R-12 corrected to
  `persistent_local_index` and broad entrypoint `src:scripts:experiments`.
* `verify-findings-b` (read-only): R-2/R-3/R-4/R-10/R-14 all **VERIFIED** via
  bundle mutation and fresh-clone probes; preservation facts confirmed (D2
  decision blob `82ff6ef8…` vs accepted F03 `83e2260d…`; `test_decision.py`
  `51821a19…` on both; safety flags false; disposition `BR-7`).

Probe work was performed in `/tmp` copies with `git archive` + alternate object
store; no writes to the canonical repository or the provided verification
worktrees.

## V6. Preservation checks

* D2 repair text remains absent from `src/gate2/decision.py` (diff vs accepted
  F03 is limited to `_MAX_REPETITIONS` + two guarded lookups).
* `tests/gate2/unit/test_decision.py` byte-identical to accepted F03.
* Safety flags in `measurement.json`: `production_eligible=false`,
  `gate_promotion=false`, `mechanism_adopted=false`.
* Disposition `BR-7`; `declared_measured_without_observation = ["peak_memory"]`
  remains disclosed by the verifier and remains an Owner-reserved policy.
* No Gate 2 promotion and no `main` merge.

## V7. Remote identity

After non-force push of
`documentation/deepseek-pr-closure-20261024-gate2-errata`, the remote commit,
tree, and changed-blob identities were read back with `git ls-remote` /
`git fetch` / `gh api`; exact values are recorded in the Goal final handoff.
Local HEAD == remote HEAD is required before the Goal reports completion.
