# Issue 9 Gate-0 recovery ledger — run-20260912-issue9

## Start synchronization

- Recovery task: Issue #10 / `ISSUE9_RECOVERY_AND_T01_UNBLOCK_TASK.md`.
- Start local SHA after fetch and safe fast-forward: `594fa1930fee995d5449a23af3f5461b8d0edcd4`.
- Start `origin/main`: `594fa1930fee995d5449a23af3f5461b8d0edcd4`.
- Pre-existing untracked state preserved: `.agents/`, `video-intelligence-pipeline-prompt.md`.
- No clean, reset, branch deletion, worktree removal, reflog expiration, object pruning, or untracked-file deletion was performed.
- Frozen recovery-wave base: `594fa1930fee995d5449a23af3f5461b8d0edcd4`.

## Parallel recovery wave

All eight lanes were dispatched concurrently with verified `gpt-5.6-luna` / medium settings and isolated worktrees. Lane memos were committed and cherry-picked to canonical `main`; candidate code was not accepted.

| Lane | Memo commit | Disposition | Finding |
|---|---|---|---|
| git-recovery | `6f12800b3b5fd999f3cf6fdde7ac1005501e4a05` | INTEGRATED | Recoverable T00/T01 candidate history remains on `codex/issue9-gate0`; candidate branch `agent/run-20260912-issue9-recovery/recovered-candidate` now preserves its head. |
| python-runtime | `10751dcb973a532ca9b8ca14dc9feee031295529` | INTEGRATED | Offline pytest 9.1.1 is runnable, but exact Python 3.11.9 was not observed. |
| pytest-cache | `a34fabc9b52074c1f477af1620235f7503a012c4` | INTEGRATED | Exact locked `pytest==8.3.3` is absent from local caches; strict-offline resolution failed. `PYTEST_ENVIRONMENT_BLOCKED`. |
| t01-schema-matrix | `9268614f470329bd53ac78c46c8b9b82d41ce62f` | INTEGRATED | Complete 13-artifact field matrix persisted; registry-dependent enum spellings remain to be closed during implementation. |
| t01-fk-cardinality | `70eed067960a561859355c38bfe828296ac8c390` | INTEGRATED | One discovery decision to many authorization rows; exact scope, purpose, FK, and fail-closed graph persisted. |
| t01-envelope | `637bccb7dd34d703268b13acbbd46d32ee630395` | INTEGRATED | Envelope/ref/JSONL/digest/ID rules persisted; timestamp and registered schema-version literals are `NOT_OBSERVED`. |
| t01-test-oracles | `50dfde653ffcb62785e81e1eae80327155d03228` | INTEGRATED | Complete RED/GREEN/golden oracle map persisted; executable evidence remains unavailable. |
| process-integrity | `d149d2a53f795cd9637f2f452852875fa8fc1b71` | INTEGRATED | Root cause was omission of main-agent canonical integration and ancestry/path acceptance checks. |

All eight child lanes are `COMPLETED_INACTIVE`; no lane wrote production, schema, test, or configuration files.

## Candidate recovery disposition

- Recoverable candidate history is preserved without mutation on local `codex/issue9-gate0` and branch `agent/run-20260912-issue9-recovery/recovered-candidate` at `332532e8ed2882908919d6db8dcc97ae93144f6c`.
- Candidate T00 commits: `d0d95a1`, `14f4e9e`.
- Candidate T01 commits: `06776ef`, `fa1c7e2`, `970a3ad`.
- Candidate implementation is **PARKED**, not integrated: prior review evidence records unresolved T01 schema/FK/envelope/ID defects and no exact pytest evidence.

## Environment gate and stop

- Exact lock contract: `requirements/gate0.lock` requires `pytest==8.3.3`; planned runtime is Python `3.11.9`.
- Observed local alternatives: Python 3.11.15 / pytest 9.1.1 and Python 3.14.7 / pytest 9.1.1.
- No local pytest 8.3.3 wheel/cache or existing container image was available; no network, package index, download, or container pull was used.
- Because strict RED→GREEN→REFACTOR pytest evidence cannot be observed under the declared lock, no behavior-changing reconstruction or candidate integration was authorized.

## Verdict

`PYTEST_ENVIRONMENT_BLOCKED`

This recovery task does not resume Issue #9 at T02. T00/T01 remain incomplete pending an exact supported offline pytest environment and a later bounded implementation/certification task.

## End synchronization evidence

- Documentation/recovery commit pushed safely without force: `d45b614ecd4516dab3e9bdd372c8fbef97a844ed`.
- Post-push `bash scripts/verify-workspace.sh --require-pushed`: PASS.
- Final fetch observed local `main == origin/main == d45b614ecd4516dab3e9bdd372c8fbef97a844ed`.
- Pre-existing untracked `.agents/` and `video-intelligence-pipeline-prompt.md` remain preserved and untouched.
