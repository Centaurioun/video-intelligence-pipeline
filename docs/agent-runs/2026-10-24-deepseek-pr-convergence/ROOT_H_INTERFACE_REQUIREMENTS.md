# Root-H Interface Requirements — Gate 2 Convergence Candidate

GOAL_ID: `VIP-IMPL-20261024-D`
Branch: `implementation/deepseek-pr-closure-20261024-gate2`
Base: `17edacbe64983ae284f09a8386377200bf538ec3`

This document is the documented interface submission from the Gate 2
convergence lane to the Root-H single-writer lane that owns:

* `scripts/verify-workspace.sh`
* `tests/scripts/test_verify_workspace_source_authorization.py`

Neither file is edited by this candidate, and no source authority is widened.

> **Errata — 2026-10-24 (Goal `VIP-CLOSURE-20261024-GATE2-ERRATA`).** Bounded
> documentation corrections from the independent Gate 2 final review
> (`docs/agent-runs/2026-10-24-gate2-final-review/FINAL_REPORT.md`): the
> inherited-compile-failure attribution is made environment-level (R-11) and
> the test-entrypoint wording is made precise (R-12). No product code, test,
> schema, evidence byte, or shared Root-H file changed.

## 1. Observed source-authorization result on this candidate

Running `bash scripts/verify-workspace.sh` on the candidate branch (Python
3.14.9, `.venv`) reports:

```
SOURCE-AUTH path="src/gate2/__init__.py" class=AUTHORIZED_HISTORICAL
SOURCE-AUTH path="src/gate2/cli.py" class=AUTHORIZED_HISTORICAL
SOURCE-AUTH path="src/gate2/decision.py" class=AUTHORIZED_HISTORICAL
SOURCE-AUTH path="src/gate2/faults.py" class=AUTHORIZED_HISTORICAL
SOURCE-AUTH path="src/gate2/measure.py" class=AUTHORIZED_HISTORICAL
SOURCE-AUTH path="src/gate2/preregistration.py" class=AUTHORIZED_HISTORICAL
SOURCE-AUTH path="src/gate2/recovery.py" class=AUTHORIZED_HISTORICAL
SOURCE-AUTH path="src/gate2/verify.py" class=AUTHORIZED_HISTORICAL
SOURCE-AUTH path="src/gate2/workload.py" class=AUTHORIZED_HISTORICAL
SOURCE-AUTH unauthorized-count=0
```

Interpretation of record: the existing authority derivation already covers the
whole `src/gate2/**` write domain, so this candidate introduces no new
authorization surface and no manifest change is required for it to be
`unauthorized-count=0`. The new `src/gate2/__init__.py`, `src/gate2/measure.py`,
`src/gate2/preregistration.py` paths are classified `AUTHORIZED_HISTORICAL`
rather than `AUTHORIZED_CURRENT`.

## 2. Requirement submitted to Root-H

1. **Confirm or correct the classification** of the Gate-2 convergence write
   domain. If `AUTHORIZED_HISTORICAL` is intended to mean "authorized only as
   preserved historical content, never as the current write surface", then a
   fresh Gate 2 candidate would need an explicit `AUTHORIZED_CURRENT` entry for
   `src/gate2/**`. If `AUTHORIZED_HISTORICAL` is the ordinary class for every
   authorized non-main-generation path, no action is required.
2. **Decide the deferred shared-verifier work** from PR #128
   (`scripts/verify-workspace.sh`, +354/-?; 
   `tests/scripts/test_verify_workspace_source_authorization.py`, +978/-?).
   This candidate deliberately took only PR #128's four non-shared Gate-2 paths
   and leaves the shared verifier changes to the Root-H lane. The frozen blobs
   are `f343aa52` (shell) and `adbcd4a5` (test).
3. **Preserve existing source-authorization assertions.** Nothing in this
   candidate depends on a changed authorization rule; the acceptance criterion
   for the Root-H lane is that the existing authorization tests keep passing
   while (if adopted) the write-domain classification is recorded explicitly.

## 3. Inherited verifier failures (not caused by this candidate)

The same verifier run reports five failures. All five are inherited from the
base tree or the local environment and none touches a path changed here:

| Failure | Cause | Ownership |
| --- | --- | --- |
| `local branch is not main` | by design: candidate runs in a feature-branch worktree | none |
| `Python bootstrap or curation script does not compile` | environment-level, inherited: `scripts/bootstrap-references.py` / `scripts/build-reference-pack.py` are unchanged from base (`git diff 17edacbe -- scripts/` is empty); the failure reproduces on base with the current interpreter, and under `/usr/bin/python3` 3.9.6 the `py_compile` cache write raises `PermissionError` (R-11) | environment/tooling lane |
| `reference-pack source/map integrity check failed` | `scripts/build-reference-pack.py --check` reproduces on base; no `reference-pack/` path is changed here | reference-tooling lane |
| `prototype .env.local is absent or not ignored` | local-only untracked file state, not repository content | workspace/local env |
| high-confidence secret-scan match in `docs/audits/2026-10-08-branch-preservation-recovery-certification.json` | pre-existing tracked file on `main`, untouched by this candidate | security/audit lane |

## 4. Gate 2 test entrypoint requirement (OPEN-R6-07)

The Gate-2 suite requires `PYTHONPATH=src:experiments` (for the
`persistent_local_index` package under `experiments/`); a plain
`PYTHONPATH=src` run fails at `src/vip_fvs/semantic_index.py:9` with
`ModuleNotFoundError: No module named 'persistent_local_index'` and would look
like a spurious regression. Root-H should record the canonical entrypoint in
the workspace verification contract if a single canonical Gate-2 test command
is required:

```
PYTHONPATH=src:experiments python -m pytest tests/gate2 -q
```

Correction (R-12): the `experiments` path element is required for the
`persistent_local_index` package under `experiments/`; a plain `PYTHONPATH=src`
Gate-2 run fails at `src/vip_fvs/semantic_index.py:9` with
`ModuleNotFoundError: No module named 'persistent_local_index'`. That is **not**
an F02-fixture import failure, and this document should not attribute it to the
Gate-2 fixture package. The broad comparison run
`tests/gate1 tests/gate3 tests/scripts tests/vip_fvs` additionally requires
`scripts` (for `remaining_work_contracts`), so its canonical entrypoint is
`PYTHONPATH=src:scripts:experiments`; with `PYTHONPATH=src` it collects 46
errors, and it needs both path elements to collect cleanly.

## 5. Coordination rules respected

* The two Root-H files were never staged, edited, or reformatted in this
  candidate.
* Gate 2 work did not add any file under `src/` that would need new authority
  beyond the already-covered `src/gate2/**` domain; the evidence rebuild script
  lives outside `src/` at `experiments/gate2_evidence_rebuild.py`.
* Shared-verifier routing remains deferred to Root-H, as recommended by R6.
