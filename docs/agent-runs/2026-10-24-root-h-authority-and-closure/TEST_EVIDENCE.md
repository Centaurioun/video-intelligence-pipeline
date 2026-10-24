# TEST EVIDENCE — Root-H candidate `4ae2acf49d2d93d6fd9f47e9dd945943c049f900`

Environment: macOS, `python3` 3.9.6, stdlib only, no pytest installed, no network. Worktree
`/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/rh-final-20261024`, branch
`implementation/deepseek-root-h-authorized-final-20261024`.

## 1. Syntax / static

| Command | Result |
| --- | --- |
| `bash -n scripts/verify-workspace.sh` | exit 0 (BASH_SYNTAX_OK) |
| `python3 -c "import ast; ast.parse(open('tests/scripts/test_verify_workspace_source_authorization.py').read())"` | AST_OK |
| `git diff --name-only 9715d57f HEAD` | exactly 2 paths |
| `git merge-base --is-ancestor 17edacbe HEAD` | exit 0 (`main_is_ancestor=YES`) |

## 2. Behavioural suite

```bash
python3 tests/scripts/test_verify_workspace_source_authorization.py
```

| Run | Result |
| --- | --- |
| Candidate as frozen (`03af04ce8`, pre-repair) | `162/162 passed`, exit 0 — **defective**: 12 tests never executed |
| Candidate with stale runner block removed (`4ae2acf4`) | **`174/174 passed`, exit 0** |

Root cause of the 162 figure: two identical `if __name__ == "__main__":` blocks. The stale block at line 3589 called
`sys.exit` before the 12 tests appended after it were defined/run. `#131` (`9715d57f`) carries the same duplication;
`main` (`17edacbe`) does not. The repair deletes 14 lines and nothing else.

Baseline context (from the frozen candidate's own report, **not** re-measured here): 141 tests on the `#131` baseline,
150 on the pre-repair converged branch, 174 with the additions.

## 3. Authority-resolution evidence

Produced in a throwaway clone (`/tmp/rh-synth`), deleted after use, so the real repository's trust anchor was never
rewritten. See `AUTHORITY_LEDGER.md` §4 for the exact A/B output. Summary:

| Canonical ref | `current-root-identity` | grant for the 2 paths | grant for `src/**` |
| --- | --- | --- | --- |
| `621385b4` (real, pre-packet) | `NOT_OBSERVED` | False | False |
| `f0e3a9aeb` (packet, synthetic) | `RESOLVED:root-h-authorized-final-20261024` | True | False |

Control paths also denied under the positive control: `scripts/other-script.sh`,
`scripts/verify-workspace-extra.sh`, `tests/scripts/test_other.py`, `src/vip_fvs/source_snapshot.py`,
`src/gate3/refinement.py`.

Environment note, not hidden: running the full `scripts/verify-workspace.sh` in the clone exits 1 because of unrelated
checks (`FAIL local branch is not main`, `FAIL origin is unexpected or missing`,
`FAIL Python bootstrap or curation script does not compile`, `FAIL reference-pack source/map integrity check failed`,
`FAIL prototype .env.local is absent or not ignored`). The SOURCE-AUTH sub-report inside that same run is green
(`unauthorized-count=0`, root resolved). The non-SOURCE-AUTH failures are clone-environment artifacts and were not
"fixed" by weakening any check.

## 4. PR #139 candidate (read-only inspection, no execution)

| Check | Result |
| --- | --- |
| `git fetch origin pull/139/head` | `8a6e7a7ba5191f40380205928ed35821983bebe3` |
| changed paths | 37 (30 non-docs) |
| `src/vip_fvs/source_snapshot.py` blob | `946e20314f3868c8f651656289f60befac7eefb1`, 32544 bytes |
| `ast.parse` on 27 changed Python files | 0 syntax errors |
| `json.load` on 3 changed JSON files | 0 errors |
| behavioural suite | **NOT_OBSERVED** (no pytest; installing it was not performed because PR #139 tests are outside the granted implementation scope) |

`python3 -m py_compile` was attempted first and failed for a sandbox reason, not a code reason:
`PermissionError: [Errno 1] Operation not permitted: '/Users/yusuf/Library/Caches/com.apple.python/private/tmp/pr139-src'`.
`ast.parse` was used instead. Recorded because it is a measurement attempt that failed for environmental reasons.

## 5. Reproducibility

Every command above is deterministic and offline. To reproduce the suite:
`git fetch origin && git switch --detach 4ae2acf49d2d93d6fd9f47e9dd945943c049f900 && python3 tests/scripts/test_verify_workspace_source_authorization.py`.
