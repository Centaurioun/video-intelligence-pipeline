# Issue #9 Recovery and T01 Unblock Task

## Status and authority

This task is a bounded recovery/unblock step under the user's existing Gate-0 T00–T11 local/synthetic implementation authorization. It does not widen scope. Real-archive execution, model downloads, provider/cloud calls, external network egress, Google Drive/archive-scale materialization, and Gate 1–3 remain prohibited.

## Verified canonical-state problem

At canonical `main` SHA `44dafe37b95e3d4053d9dd69ebfc51800145d953`, the remote tree contains review memos for T00/T01 but does **not** contain the claimed T00/T01 implementation surfaces (`src/gate0/`, `schemas/gate0/`, `config/gate0/`, or Gate-0 tests). The claimed run ledger `docs/agent-runs/run-20260912-issue9/ledger.md` is also absent from canonical remote history. The implementation candidate SHAs referenced by review memos appear to have remained local-lane objects/branches and were not integrated into canonical `main`.

Therefore the immediate task is not to continue T02–T11. First recover or safely reconstruct T00/T01 and restore durable canonical run-state.

## Objectives

1. Run the full start-of-turn sync gate and verify actual local/remote state.
2. Preserve all existing local branches, worktrees, untracked files, reflogs, and unreachable git objects until recovery is complete.
3. Recover any still-existing T00/T01 candidate commits/worktrees from local git metadata before reimplementing anything.
4. Restore/create the missing Issue #9 canonical run ledger and record exact disposition of all recovered or lost candidate work.
5. Diagnose the local Python/pytest environment without network access.
6. Close T01's contract defects only after a supported pytest environment is available and strict RED→GREEN→REFACTOR evidence can be observed.
7. Once T01 passes scoped review, return control to Issue #9 for T02–T11 maximal-safe dependency waves.

## Parallel-first recovery wave

Use native `collaboration.spawn_agent` and VERIFIED EFFECTIVE `gpt-5.6-luna` / `medium` only. Freeze one synchronized SHA and spawn the following independent review/recovery lanes concurrently where supported:

1. `git-recovery`: inspect `git worktree list`, local branches, reflogs, stash list, candidate SHAs from memos, and non-destructive unreachable-object inventory; report recoverable T00/T01 commits without modifying canonical main.
2. `python-runtime`: inventory local Python runtimes, venvs, pyenv/uv/conda/brew environments, and already-installed pytest-capable interpreters; no network.
3. `pytest-cache`: inspect only local package caches/wheels and existing container images for an offline pytest-capable environment; no download/pull/network.
4. `t01-schema-matrix`: derive the complete required/optional/null/type/enum/finite-number/unknown-field contract for all 13 artifact schemas from v1.1 + v1.1.1.
5. `t01-fk-cardinality`: derive exact cross-artifact FK/cardinality/scope/purpose rules, especially the discovery policy decision/authorization graph.
6. `t01-envelope`: derive exact ArtifactEnvelope, ArtifactRef, JSONL record envelope, timestamp, schema-version, digest, and opaque-ID validation rules.
7. `t01-test-oracles`: map the literal RED/GREEN tests and golden invalid/valid fixtures required to prove T01, including cross-file validation.
8. `process-integrity`: audit why candidate implementation was not integrated and why the run ledger was absent from canonical main; propose the minimal process correction so accepted implementation and durable ledger cannot disappear again.

Each lane is review/recovery only unless explicitly assigned an exclusive candidate-write set later. Persist each memo, compact handoff, close/inactivate immediately after disposition.

## Offline test-environment rule

Do not install from the network and do not contact package indexes.

Allowed environment recovery, if already present locally:

- an existing Python interpreter/venv with pytest;
- an existing local `uv`/pip wheel cache used with strict offline/no-index mode;
- an already-present local container image containing the required Python/pytest stack;
- other already-installed local tooling that satisfies the declared Python/pytest contract without external egress.

If no supported pytest-capable environment can be established strictly offline, stop code remediation and finish with `PYTEST_ENVIRONMENT_BLOCKED`; do not weaken TDD and do not replace pytest with a different framework merely to continue.

## T00/T01 canonical recovery

After the recovery wave, main agent unions evidence and decides:

- If valid T00/T01 candidate commits still exist locally, recover them into isolated recovery branches, verify their exact diffs against authorization, and integrate only accepted candidate state into canonical main.
- If candidate objects are gone, reconstruct T00/T01 from the approved plan, but only after the pytest environment gate passes.
- T00 is not considered canonically implemented until its production/test/config/schema files are present on canonical main and its focused pytest command is observed green.
- T01 is not considered implemented until canonical main contains complete field-level schemas/validators/tests and a fresh scoped reviewer passes them.

## T01 implementation topology after environment/recovery gates

Build one frozen contract matrix from the parallel review findings, then use non-overlapping candidate-write lanes where practical:

- schema-group writers for disjoint artifact-schema file groups;
- validator/types/identity writer for shared executable contracts;
- tests/verifier writer for RED/GREEN oracles and verifier coverage.

Shared files may not be concurrently edited. Integrate in dependency-safe order, run focused pytest and verifier checks, then dispatch at least three parallel T01 certifiers with distinct schema/FK/envelope-test scopes. One bounded remediation generation is allowed. No T02 work starts until T01 is accepted.

## Required canonical evidence

Before returning to Issue #9 downstream tasks:

- `docs/agent-runs/run-20260912-issue9/ledger.md` exists on canonical main and truthfully records candidate recovery/disposition;
- T00 canonical implementation files and focused pytest evidence exist;
- T01 canonical implementation files and focused pytest evidence exist;
- all 13 schema contracts are field-specific and closed as required;
- discovery FK/cardinality/scope/purpose validation is executable and tested;
- envelope/ArtifactRef/timestamp/schema-version/digest/opaque-ID validation is executable and tested;
- no unauthorized network activity occurred;
- `git diff --check`, Gate-0 verifier checks, workspace verifier, secret audit, safe push, pushed-state verifier, and final local/main equality pass.

## Verdict

End this recovery task with exactly one:

`GATE0_T01_UNBLOCKED_RESUME_ISSUE9`

or

`GATE0_T01_RECOVERY_NEEDS_WORK`

or

`PYTEST_ENVIRONMENT_BLOCKED`

and exactly one repository state:

`SYNCED`

or `SYNC_BLOCKED_<reason>`.
