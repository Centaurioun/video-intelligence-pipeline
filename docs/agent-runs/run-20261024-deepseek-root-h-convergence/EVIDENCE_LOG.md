# Evidence log — Goal VIP-IMPL-20261024-A

All commands were run on the host `local` from
`/Users/yusuf/Repos/video-intelligence-pipeline` (canonical checkout) or the isolated
clone `/tmp/rooth-impl` / `/tmp/rooth-verify`. Evidence classes follow AGENTS.md
(`MEASURED`, `MATCHED`, `NOT_OBSERVED`).

## E1 — Repository and authority state (MEASURED)

```
git rev-parse origin/main                      -> 17edacbe64983ae284f09a8386377200bf538ec3
git rev-parse origin/main^{tree}               -> 2f44c4da3bb7b5fa68d1760d1a01d20988690417
git ls-remote origin refs/pull/130/head        -> a7f7236705835a0477cc03c355ba5f839c23be57
git ls-remote origin refs/pull/131/head        -> 9715d57fc898ef5ad35c17d2f14e99904c5b8be4
git ls-remote origin refs/pull/132/head        -> 0edb12adac3fdeabc67bcba53112287ee4542b5c
git ls-remote origin refs/heads/execution/execution-portfolio-20260924-v1/bootstrap
                                               -> 621385b48d55e3dde9e5d823d7fdb07afffdd8c1
```

`gh pr view` for #130/#131/#132: all `state=OPEN`, `isDraft=true`,
`mergeable=MERGEABLE`, `baseRefOid=17edacbe`. Historical head SHAs in the Goal brief
are still current — no candidate moved.

Authority: the protected bootstrap tree contains no task packet, root expansion, or
transfer record naming `VIP-IMPL-20261024-A`, `deepseek-pr-closure`, or branch
`implementation/deepseek-pr-closure-20261024-root-h`. See `AUTHORITY_STATUS.md`.

Sibling execution-branch observation (cross-root, read-only):
PR #134 `implementation/deepseek-pr-closure-20261024-docs-126`,
PR #135 `...-docs-129`, PR #136 `...-docs-133` are open, non-draft, base `17edacbe`.
They target different paths (docs convergence for #126/#129/#133) and do not own the
two Root-H security paths. Our branch name does not collide with them.

## E2 — Baseline verifier on clean canonical main (MEASURED)

In a clean worktree of `17edacbe` (`.worktrees/root-h-convergence-20261024`):

```
bash scripts/verify-workspace.sh   -> EXIT:1, "Verification failed with 5 failure(s)."
```

The 5 failures are pre-existing on `17edacbe` and are unrelated to Root-H:

```
FAIL  local branch is not main
FAIL  Python bootstrap or curation script does not compile
FAIL  reference-pack source/map integrity check failed
FAIL  prototype .env.local is absent or not ignored
FAIL  high-confidence secret scan matched file(s):
      docs/audits/2026-10-08-branch-preservation-recovery-certification.json
```

`local branch is not main` is structural for any feature/PR branch. The secret-scan
match is an already-committed main file. Per R3 (R-14) and R6, the full verifier must
not be reported PASS while these inherited failures exist; they are reported here as
`PRE_EXISTING`.

## E3 — PR #131 baseline test suite, independent clone (MEASURED)

```
/tmp/rooth-verify (pr131 = 9715d57fc)
.worktrees/rooth-env/bin/python -m pytest \
  tests/scripts/test_verify_workspace_source_authorization.py -q
-> 141 passed in 159.53s, exit 0
```

## E4 — Adversarial probes on PR #131 (MEASURED)

Full table: `artifacts/probe-report.md`. Decisive results:

| probe | measured on pr131 | verdict |
| --- | --- | --- |
| A1 `skip-worktree` edit of tracked `src/` file | `changed-path-count=0`, `status=PASS`, `ls-files -v` shows `S` | DEFECT_PRESENT |
| A2 `assume-unchanged` edit | same, `h` bit | DEFECT_PRESENT |
| A1 control without index bit | `status=UNAUTHORIZED`, unauthorized=1 | CORRECT |
| A5/A24 canonical-main committed mutation + `git update-ref refs/remotes/origin/main HEAD` | `status=PASS`, `read-only-comparison-base-sha=<mutated HEAD>` | DEFECT_PRESENT |
| A5/A24 canonical-main worktree mutation, ref untouched | `status=UNAUTHORIZED` | CORRECT |
| A5/A24 v2 declared `source_ref` drift to a different tree | `status=PASS` (declaration trusted) | DEFECT_PRESENT (weak) |
| A13 merge-conflict markers in authorized file | `status=AUTHORIZED_CURRENT`, `status=PASS` | DEFECT_PRESENT |
| A15 symlink to `/etc/hosts` (worktree and committed) | `status=AUTHORIZED_CURRENT`, `status=PASS` | DEFECT_PRESENT |
| A8b authorized rename `src/x.py` → `docs/moved.py` | PASS; `R100` destination never surfaced | DEFECT_PRESENT (scope gap) |
| A11/A11b ignored `.pyc` inside `src` | `status=UNAUTHORIZED`, unauthorized=1 | CORRECT |
| A12 ignored artifacts outside `src` | count=0, PASS | CORRECT |
| A7c/A7d v2 wildcard `src/**` | FAIL `"v2 task write paths contains a non-canonical or wildcard path"` | CORRECT |
| A8 unauthorized rename `src` → `docs` | `status=UNAUTHORIZED` | CORRECT |

Synthetic fixtures always exit 1 because of the inherited frozen-file checks; the
decisive signal is the `SOURCE-MUTATION-AUTH` block, as documented in the probe report.

## E5 — Candidate cross-checks on the real frozen corpus (MEASURED)

Authority corpus: bootstrap `621385b4`; `origin/main` = `17edacbe`.

- **#130 `a7f72367`**: aborts globally on the real authority corpus before evaluating
  any slot — `SOURCE-MUTATION-AUTH ... reason="current-write transfer predecessor
  domain is malformed"` (amendment idx=17, transfer
  `current-write-transfer-root-o-test-path-to-v2-20261023-v1`, predecessor
  `root-o-source-auth-contract-ordinal-remediation`). It printed **0 per-path lines in
  all 5 scenarios**; 17/44 slot packets also carry domains its parser rejects.
  R1's "15/42 slots rejected" understates the operational failure.
- **#132 `0edb12ad`**: behaves like #131 on the real corpus (granted scenario PASS;
  unauthorized scenario DENY with `source paths exceed exact task ownership`). Its
  strict-JSON helper is **not** on the admission path (`load_json` remains plain
  `json.loads`); the strict parser lives only in `scripts/root_h_owner_witness.py`.
- `skip-worktree` / `assume-unchanged` detection is **absent in all three candidates**
  (no `ls-files -v` / flag handling in their verifier sources), empirically confirmed:
  A1/A2 edits yield `count=0`, `status=PASS` on #130, #131, #132.

## E6 — Environment / model evidence (MEASURED + INFERRED)

- `~/.dsh/profiles/desktop/cordis.patch.yml`: `agent-default-model` =
  `{provider: deepseek-official, model: deepseek-flash, reasoningEffort: low}`;
  `subagent-model-selection-settings` = `{enabled: false, allowedModels: []}` — no
  per-child model or reasoning override surface exists, so every teammate inherits the
  enforced session default.
- Session stream metadata records `"model":"deepseek-flash"`,
  `"provider":"deepseek-official"`.
- `list_agents` reports every member as `model: deepseek-flash`; no reasoning-level
  field is exposed by the runtime (`NOT_OBSERVED` at the API level, `LOW` INFERRED from
  the enforced default and the absence of any override path).

## E7 — Scope discipline

- No file under `/Users/yusuf/Repos/video-intelligence-pipeline/scripts/` or
  `/Users/yusuf/Repos/video-intelligence-pipeline/tests/scripts/` was modified by this
  Goal.
- The candidate convergence patch was produced only in the isolated `/tmp/rooth-impl`
  clone; it is published as an artifact, not applied to any repository ref.
- No push, merge, force-push, protected-ref write, secret/credential operation, model
  or provider API call, or protected-media operation was performed.

## E8 — Candidate test result re-run by the lead (MEASURED)

- Independent lead re-run in `/tmp/rooth-impl` (candidate `1bf4b71c6`), not a
  teammate-reported number:
  `.worktrees/rooth-env/bin/python -m pytest
  tests/scripts/test_verify_workspace_source_authorization.py -q`
  → `150 passed in 135.59s`, `EXIT:0` (log `/tmp/impl-suite-verify.log`).
- PR #131 baseline on the same runner: `141 passed in 159.53s`, exit 0.
- Candidate head is not reachable from any repository ref; the branch exists only in
  the local `/tmp/rooth-impl` clone.

## E9 — Authority re-check before delivery (MEASURED)

- Protected ref `refs/heads/execution/execution-portfolio-20260924-v1/bootstrap` still
  at `621385b48d55e3dde9e5d823d7fdb07afffdd8c1`.
- Re-scan of `.orchestration/portfolios/execution-portfolio-20260924-v1/` at that commit
  finds no record naming `VIP-IMPL-20261024-A`, `deepseek-pr-closure`, or
  `implementation/deepseek-pr-closure-20261024-root-h`.
- Therefore `ROOT_H_CURRENT_WRITE_AUTHORITY = NOT_ESTABLISHED` still holds at delivery
  time; source mutation remains blocked and this patch remains a candidate artifact.
