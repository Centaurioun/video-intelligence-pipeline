# Lane C — Independent test re-run and suite-count verification (PR #193 / G1.1.4)

Read-only verification lane. No tracked file in any tree was edited; both worktrees are still
clean (`git status --porcelain` empty) after all runs. No package installed, no model loaded. This
lane issued no network request of its own; the authorized `scripts/verify-workspace.sh` command was
run as-is and its internal `gh repo view` privacy check performed its normal remote query (it
passed).

## Trees and environment

| Fact | Value |
| --- | --- |
| Base worktree | `/tmp/vip-lane-c`, detached HEAD `eaa90f3b984bae84f97f0cb229521378b24b7717`, clean |
| Main worktree | `/tmp/vip-main-078fd6f4`, detached HEAD `078fd6f4b25cc1f684b16e249700e241b79cbe1c`, clean |
| Test interpreter | `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` = Python 3.14.9 |
| pytest | 8.3.3 |
| numpy | 2.5.3 |
| ffmpeg / ffprobe | `/opt/homebrew/bin/ffmpeg`, `/opt/homebrew/bin/ffprobe`, version 9.0.2 (present) |
| Env | `PYTHONPATH=src:experiments:scripts PYTHONDONTWRITEBYTECODE=1`, run from worktree root, `-p no:cacheprovider` |

`ffmpeg`/`ffprobe` presence is not the cause of the 10 skips (see below).

## 1–2. Suite headcounts and per-file node counts

| Suite / file | Claim | Observed base | Observed main | Verdict |
| --- | --- | --- | --- | --- |
| `experiments/persistent_local_index/tests` (suite) | 310 passed / 10 skipped | **310 passed, 10 skipped** (exit 0) | **310 passed, 10 skipped** (exit 0) | PASS (base), PASS (main) |
| `tests/gate1` (suite) | 211 passed | **211 passed** (exit 0) | **211 passed** (exit 0) | PASS (base), PASS (main) |
| `tests/vip_fvs` (suite) | 1217 passed / 1 xfailed | **1217 passed, 1 xfailed** (exit 0) | **1217 passed, 1 xfailed** (exit 0) | PASS (base), PASS (main) |
| `experiments/persistent_local_index/tests/test_read_geometry_refusal.py` | 8 nodes | 8 collected / 8 passed | 8 collected | PASS |
| `experiments/persistent_local_index/tests/test_siglip2_session.py` | 26 nodes | 26 collected / 26 passed | 26 collected | PASS |
| `experiments/persistent_local_index/tests/test_siglip2_native.py` | 15 nodes | 15 collected / 15 passed | 15 collected | PASS |
| `experiments/persistent_local_index/tests/test_model_profile.py` | 42 nodes | 42 collected / 42 passed | 42 collected | PASS |
| `experiments/persistent_local_index/tests/test_storage.py` | 33 nodes | 33 collected / 33 passed | 33 collected | PASS |
| `experiments/persistent_local_index/tests/test_search.py` | 28 nodes | 28 collected / 28 passed | 28 collected | PASS |
| `tests/gate1/unit/test_ranking.py` | 10 nodes | 10 collected / 10 passed | 10 collected | PASS |
| `tests/vip_fvs/integration/test_product_index_query.py` | 28 nodes | 28 collected / 28 passed | 28 collected | PASS |

Sum of the eight per-file claims = **190 nodes**; independently observed 190.

The single `xfailed` in `tests/vip_fvs` is confirmed as
`tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py::test_duration_inconsistent_source_must_not_bind`
(`-rx` names it explicitly). The `@pytest.mark.xfail(strict=True, ...)` decorator is at
`tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:376`; the test function is at `:383`.
That is the only xfail marker in the suite. Claim confirmed.

Base vs main test-tree delta: `git diff --name-only eaa90f3b..078fd6f4 -- tests/gate1 tests/vip_fvs
experiments/persistent_local_index/tests` returns **0 files**. No test file changed between the PR
base and current main, and all three suite counts are identical — Gate-1 tests are unaffected by the
Gate-0 CI repair commits.

## 3. Claimed test-node lines

All 20 claimed lines exist at the base and are byte-identical at main; every one is a `def test_*`
line (source-verified with `sed -n '<L>p'` at both worktrees).

| File | Claimed lines | Observed |
| --- | --- | --- |
| `experiments/persistent_local_index/tests/test_read_geometry_refusal.py` | 106, 128, 152, 178, 205, 227, 256, 282 | all 8 present as `def test_*` |
| `experiments/persistent_local_index/tests/test_model_profile.py` | 100, 127 | present (`test_v1_profile_recreates_preserved_semantic_space`, `test_v1_and_v2_base_768_spaces_never_match`) |
| `experiments/persistent_local_index/tests/test_storage.py` | 534, 551, 568, 588 | all 4 present |
| `experiments/persistent_local_index/tests/test_indexer.py` | 76 | present (`test_1152_indexing_uses_profile_derived_row_geometry`) |
| `tests/gate1/unit/test_ranking.py` | 86 | present (`test_rank_arm_refuses_cross_arm_and_cross_space_scoring`) |
| `tests/vip_fvs/integration/test_product_index_query.py` | 104, 135, 156, 302 | all 4 present |

## 4. Claimed-absent tests/files

| Claim | Observed base | Observed main | Verdict |
| --- | --- | --- | --- |
| No `test_rejected_source_does_not_open_v2_model` test definition anywhere | No Python test definition exists. Repo-wide grep finds the identifier only as prose in `docs/agent-runs/2026-10-25-gate1-v2-representation-execution/GATE3_CLI_HANDOFF.md:81,98` and `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md:38,145` (future-test name), exactly as the PR states | same | PASS |
| `tests/vip_fvs/integration/test_three_profile_synthetic_space_contract.py` absent | absent | absent | PASS |
| `tests/vip_fvs/integration/test_native_base_cli_contract.py` absent | absent | absent | PASS |

## 5. `scripts/verify-workspace.sh` at base

Run exactly as prescribed (bash, `GIT_TERMINAL_PROMPT=0`, 300 s cap; no `--require-pushed`):

- **Exit code: 1** (`Verification failed with 4 failure(s).`)
- Four FAIL lines, verbatim:
  1. `FAIL  local branch is not main`
  2. `FAIL  Python bootstrap or curation script does not compile`
  3. `FAIL  reference-pack source/map integrity check failed`
  4. `FAIL  prototype .env.local is absent or not ignored`
- Secret-scan line, verbatim: `PASS  high-confidence secret scan has no tracked-file matches`
- Enforcement line, verbatim: `DISABLED  development source authorization: DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`
- Also PASS: `GitHub repository visibility is private` (so `gh` and network were available).

**Caveat on FAIL #2 (environment-dependent, not a source defect).** The verifier invokes
`python3 -m py_compile scripts/bootstrap-references.py scripts/build-reference-pack.py`; on this
machine `python3` is `/usr/bin/python3` = 3.9.6, which redirects bytecode to
`/Users/yusuf/Library/Caches/com.apple.python/private`, and the review file sandbox denies that
write (`PermissionError`). The FAIL is therefore a sandboxed-python-cache artifact of this review
environment, not a defect in the two scripts or in PR #193's Markdown. Two controls:
- With `PYTHONPYCACHEPREFIX=/tmp/vip-lane-c-pycache` (cache redirected out of the tree) the same
  command at the same commit reports **3** failures: FAILs #1, #3, #4 only; FAIL #2 becomes
  `PASS  Python bootstrap and curation scripts compile`.
- The project interpreter compiles both scripts cleanly:
  `PYTHONPYCACHEPREFIX=/tmp/vip-pyc-compile .venv/bin/python -m py_compile scripts/bootstrap-references.py scripts/build-reference-pack.py` → exit 0.

FAILs #1, #3, #4 are worktree-environment facts (detached HEAD, gitignored/untracked reference-pack
source files absent from a fresh worktree, local-only `prototype/.../.env.local` absent), not caused
by the PR; the PR adds only Markdown. So: the PR's "exit 1 with exactly four pre-existing FAILs"
**reproduces in this default environment**, but the fourth is environment-conditional and should not
be cited as proof that the repository's Python scripts fail to compile. The claim "PR adds only
Markdown, so those failures are not attributable to it" is consistent with observed evidence.

## 6. Skip causes (environment-dependent counts)

`-rs` on the experiments suite attributes all 10 skips to `test_media_pts.py:36`:
`SKIPPED [9] ... missing inherited synthetic fixture /tmp/opt_media/cfr.mp4` and
`SKIPPED [1] ... missing inherited synthetic fixture /tmp/opt_media/vfr.mp4`. Both `ffmpeg` and
`ffprobe` 9.0.2 are installed, so the skips are caused by the absent inherited `/tmp/opt_media`
fixtures, not by tool absence. Claimed 10 skipped reproduced exactly.

## Exact commands used

```bash
# env for every pytest run
cd /tmp/vip-lane-c            # or /tmp/vip-main-078fd6f4
export PYTHONPATH=src:experiments:scripts PYTHONDONTWRITEBYTECODE=1

# suites
.venv/bin/python -m pytest experiments/persistent_local_index/tests -q -p no:cacheprovider
.venv/bin/python -m pytest tests/gate1 -q -p no:cacheprovider
.venv/bin/python -m pytest tests/vip_fvs -q -p no:cacheprovider
# skip-cause run
.venv/bin/python -m pytest experiments/persistent_local_index/tests -q -p no:cacheprovider -rs
# xfail identification
.venv/bin/python -m pytest tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py -q -p no:cacheprovider -rx
# per-file collection
.venv/bin/python -m pytest <file> --collect-only -q -p no:cacheprovider
# per-file targeted run
.venv/bin/python -m pytest <file> -q -p no:cacheprovider

# verifier (base, default env)
cd /tmp/vip-lane-c && GIT_TERMINAL_PROMPT=0 timeout 300 bash scripts/verify-workspace.sh; echo $?
# verifier control with redirected pycache
cd /tmp/vip-lane-c && PYTHONPYCACHEPREFIX=/tmp/vip-lane-c-pycache GIT_TERMINAL_PROMPT=0 \
  timeout 300 bash scripts/verify-workspace.sh; echo $?
```

## Verdict summary

- All three claimed suite headcounts: **PASS** at base; identical at main.
- All eight claimed per-file node counts (sum 190): **PASS** at base and main.
- All 20 claimed node lines: **PASS** at base and main.
- The single xfail, including its claimed file/line: **PASS**.
- Claimed-absent files and refusal-test definition: **PASS**.
- `verify-workspace.sh` exit 1 with the claimed four FAIL lines: **PASS as observed**, with the
  documented environment caveat that FAIL #2 (script compile) is caused by the sandboxed system
  `python3` bytecode cache and disappears / passes under a redirected `PYTHONPYCACHEPREFIX`.
- No count discrepancy found; no claimed-present test missing; no claimed-absent test/file found to
  exist. Nothing in this lane refutes the PR's test evidence.
