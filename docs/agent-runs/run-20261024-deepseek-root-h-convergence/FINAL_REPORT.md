# Root-H security convergence — final implementation report

| field | value |
| --- | --- |
| GOAL_ID | `VIP-IMPL-20261024-A` |
| INSTANCE_NAME | `VIP-IMP-A-RootH-Security` |
| IMPLEMENTATION_STATUS | `CANDIDATE_COMPLETE_WITH_DECLARED_P0_GAPS / SOURCE_MUTATION_BLOCKED_BY_AUTHORITY` |
| GITHUB_PR | draft PR on the report branch (see PR readback in the Goal response; branch `implementation/deepseek-pr-closure-20261024-root-h`) |
| BRANCH | `implementation/deepseek-pr-closure-20261024-root-h` |
| BASE_SHA | `17edacbe64983ae284f09a8386377200bf538ec3` (`origin/main` at start of work) |
| CANDIDATE_HEAD_SHA | `1bf4b71c6d036d388078902cb69e81badbc2f604` (local `/tmp/rooth-impl` branch `root-h-converged`; not a repository ref) |
| CANDIDATE_BASE_SHA | `9715d57fc898ef5ad35c17d2f14e99904c5b8be4` (PR #131 head) |
| BASE_TREE_SHA | `2f44c4da3bb7b5fa68d1760d1a01d20988690417` |
| CHANGED_PATHS (candidate patch) | `scripts/verify-workspace.sh`, `tests/scripts/test_verify_workspace_source_authorization.py` |
| ROOT_H_AUTHORITY_STATUS | `NOT_ESTABLISHED` — no branch/writer/base/path-bound current-write grant names this Goal |
| OWNER_MERGE_DECISION_REQUIRED | `YES` |

## 1. What was produced

1. A tested, reviewable convergence **candidate** (not applied to any repository ref):
   branch `root-h-converged`, head `1bf4b71c6`, based on PR #131 `9715d57fc`, delta
   **+386/−288** limited to the two Root-H surfaces. It closes P1 (immutable canonical
   provenance), P2 (exhaustive inventory incl. index-flag blind spots), P3 (ignored
   artifact scope guard) and H1 (test integrity), and explicitly declares P4/P5/P6 /
   P0-X1/P0-X2 as **not implemented**.
2. Two patch artifacts (`artifacts/candidate-delta-vs-pr131.patch`,
   `artifacts/full-proposal-vs-main.patch`) so the Owner or an authorized writer can
   apply the change once a legitimate grant exists.
3. This evidence set: authority determination, sixty-eight-row invariant matrix,
   cross-root constraint analysis, measured probe report, six-cycle record, independent
   Cycle-6 review, and implementation handoff.

**The candidate code change was not committed to `main`, to PR #131, or to any other
published branch.** Only documentation and patch files are published on this report
branch.

## 2. Authority status (why the code was not committed)

`ROOT_H_CURRENT_WRITE_AUTHORITY = NOT_ESTABLISHED`. The protected bootstrap ref
`refs/heads/execution/execution-portfolio-20260924-v1/bootstrap` (currently
`621385b48d55e3dde9e5d823d7fdb07afffdd8c1`) contains root expansions, transfer records
and task packets for other Root-H goals only. No record names this Goal, this branch,
this writer, or this base. The most recent transfer (ordinal 19, sequence 11,
`PROSPECTIVE_CURRENT_WRITE_ONLY`) is bound to
`execution/root-h-owner-witness-synthetic-20261023-v1` and a different writer
thread/worktree, and its publication policy is
`OWNER_CONTROLLED_BOOTSTRAP_PUBLICATION_REQUIRED_BEFORE_CODE_WRITES`.

Per the approved plan's Task 0 the correct behavior in that state is STOP — do not infer
authority. No forge, self-sign, manifest edit, protected-ref write, or gate weakening was
performed. Full chain of evidence: `AUTHORITY_STATUS.md`.

## 3. Six cycles (record: `SIX_CYCLE_REFINEMENT.md`)

| cycle | outcome |
| --- | --- |
| 1 identity/authority/failures | three PRs re-verified at their historical heads, all draft/open/mergeable, base `17edacbe`; #130 still operationally fails on the real frozen corpus; #131/#132 deny correctly; skip-worktree/assume-unchanged blind on all three; no owner grant for this Goal |
| 2 invariant matrix | 68 rows (A18/B12/C12/D14/E7/F5): KEEP 42, FIX_P0 13, FIX_P1 2, DEFER_OWNER_AUTH 9, DENY_BY_DESIGN 2 (`artifacts/invariant-matrix.md`, `.json`) |
| 3 implement with TDD | P1/P2/P3/H1 implemented on the #131 base; RED→GREEN proven; P4/P5/P6 declared skipped |
| 4 adversarial + frozen corpus | baseline probe matrix measured on #131 and re-measured on the candidate; A1/A2/A5/A24/A5d fixed, no new fail-open; real corpus pins verified |
| 5 cross-root #121/#128/#129 | `constrained but not released`; two Owner decisions outstanding (`CROSS_ROOT_CONTRACT_STATUS.md`) |
| 6 independent review | `ACCEPT_WITH_REQUIRED_REVISIONS`; no code blocker; one MAJOR docs overclaim (fixed) — `artifacts/frozen-review.md` |

## 4. Test results (MEASURED)

```
cd /tmp/rooth-impl
/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/rooth-env/bin/python -m pytest \
  tests/scripts/test_verify_workspace_source_authorization.py -q
```

| tree | result | exit | wall |
| --- | --- | --- | --- |
| PR #131 `9715d57fc` baseline | `141 passed` | 0 | 159.53 s (impl lane) / 130.72 s (review lane) |
| candidate `1bf4b71c6` | `150 passed` | 0 | 135.59 s (lead re-run) / 152.41 s (review lane) |

Test efficacy: candidate tests against the unpatched #131 verifier → **6 failed / 3
passed** (RED); against the patched verifier → **9 passed** (GREEN).

Published-branch verifier run (docs only, no code change):
`bash scripts/verify-workspace.sh` in `.worktrees/root-h-convergence-20261024` →
`EXIT:1` with exactly the **5 pre-existing failures already present on `origin/main`**
(`local branch is not main`, Python bootstrap/curation compile, reference-pack integrity,
prototype `.env.local`, pre-existing secret-scan hit
`docs/audits/2026-10-08-branch-preservation-recovery-certification.json`), and
`SOURCE-AUTH unauthorized-count=0`. No new failure was introduced by this Goal.
Log: `/tmp/verifier-delivery.log`.

## 5. Model / reasoning evidence

- Enforced session default (`~/.dsh/profiles/desktop/cordis.patch.yml`):
  `agent-default-model = {provider: deepseek-official, model: deepseek-flash,
  reasoningEffort: low}`; `subagent-model-selection-settings = {enabled: false,
  allowedModels: []}` — no per-child model or reasoning override surface exists.
- `list_agents` reports every member as `model: deepseek-flash`.
- Session stream metadata records `"model":"deepseek-flash"`,
  `"provider":"deepseek-official"`, and zero reasoning tokens beyond the low effort.
- Reasoning level is therefore **INFERRED LOW** from the enforced default and the
  absence of any override path; an explicit runtime reasoning field is
  `NOT_OBSERVED` (measurement limit, declared rather than papered over).
- The DeepSeek controller profile's older `high` reasoning directive conflicts with this
  Goal's explicit LOW-only policy; the Goal's newer instruction governs, and no HIGH lane
  was spawned.

## 6. Open blockers

1. **BLOCKER-1 — no exact Root-H current-write grant** for
   `scripts/verify-workspace.sh` and
   `tests/scripts/test_verify_workspace_source_authorization.py` bound to this branch,
   writer, base and paths. Source mutation stays blocked.
2. **BLOCKER-2 — P4/P5/P6 and P0-X1/P0-X2 remain unimplemented P0 gaps.** The candidate
   is not integration-ready.
3. **BLOCKER-3 — live Owner trust is `NOT_OBSERVED`/blocked** (no independent Owner
   anchor, protected clock, persisted checkpoint floor, verifier-integrity mechanism).
4. **BLOCKER-4 — accepted-dependency admission stays DENY** (no authenticated live Owner
   decision system exists).
5. **CROSS-ROOT — #121/#128 integration gates** need Owner decisions on the predecessor
   grammar grandfathering (OPEN-R6-16) and on `AUTHORIZED_DEPENDENCY` as a new grant
   channel.

## 7. Owner decisions requested

1. Issue the exact single-writer grant (branch + writer + base `17edacbe` + the two
   paths, `wildcard_future_grant=false`) if this Goal should land the candidate.
2. Ratify or reject the convergence direction (#131 base + retained #130 hardening +
   #132 harness-only strictness, without #132's caller-supplied trust model).
3. Confirm accepted-dependency admission must remain DENY in this epoch.
4. Confirm live Owner trust remains blocked/`NOT_OBSERVED` for this epoch.
5. Decide the disposition of PRs #130 and #132 (close / keep as harness) — not done by
   this Goal.
6. Decide #121/#128 cross-root sequencing (grandfathering + dependency-grant channel).

**Merge decision: explicitly reserved to the Owner. No merge was performed, and no PR
approval should be read as an Owner Witness decision.**
