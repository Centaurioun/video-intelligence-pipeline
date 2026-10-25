# Independent code + security review — G0.1.4 broad Gate-0 CI baseline repair (PR #194)

- Reviewer: independent-reviewer (read-only; no commits, pushes, merges, WBS edits, or PR mutations)
- Review time: 2026-10-25 ~17:0x Europe/Istanbul (final local jobs still finishing, see §9)
- PR: https://github.com/Centaurioun/video-intelligence-pipeline/pull/194 — **OPEN, DRAFT, NOT MERGED**
- Base: `main@eaa90f3b984bae84f97f0cb229521378b24b7717`
- Reviewed head: **`f658b815cf5c7a177c643a32a01324616f55c2bd`** (branch head at review time; 3 commits since base)
- Commits: `4b7724f97` test-fixture repair, `d5c223510` CI workflow + CI doc, `f658b815c` lineage-identity repair
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g0-1-4-broad-ci-20261025` (clean at f658b815c; only untracked run-record dir `docs/agent-runs/run-20261025-g0-1-4-broad-ci/`)
- Verdict: **APPROVE WITH MINOR** — no blockers in code, tests, workflow, or security; the broad workflow is green on both Pythons on the final head. Minor corrections are required in the not-yet-committed evidence memo (arithmetic) and the committed CI doc (stale sentence), plus one WBS-eligibility nuance for the integrator.

## Findings

### F1 — MINOR (evidence memo, not yet committed): collection arithmetic is off by one
`docs/agent-runs/run-20261025-g0-1-4-broad-ci/broad-ci-baseline-repair-disposition-20261025.md` states “`pytest --collect-only -q tests/gate0` = **1087** = 13 + 842 + 64 + 168” and later “candidate broad = 1087 collected = 1024 passed + 64 skipped”. `1024 + 64 = 1088`, and the candidate head collects **1088** because f658b815c adds `test_independent_synthetic_lineages_are_distinct_without_wall_clock_seconds` (`tests/gate0/unit/test_evidence_s8.py:226`). Verified:
- `pytest -q --collect-only tests/gate0` → `1088 tests collected` on 3.11 and on 3.14.
- CI run 40199574465 → `1024 passed, 64 skipped` on both matrices.
The 1087 figure is correct only for the pre-R4 tree (d5c223510); the memo must not carry it to the candidate head. The **PR body repeats the stale number** (“Local candidate macOS: `1087 passed` on 3.11 and on 3.14”; “`pytest --collect-only tests/gate0` = 1087 = 13+842+64+168”): the 1087 collection figure is valid for the original failed run/commit but not for the final head, where collection is 1088. Also “Local macOS candidate full suite … 1087 passed” is stale for the same reason (that number is the d5c223510 tree; f658b815c adds one test). Fix before the docs-only commit and before merge; code/CI numerics themselves are correct.

### F2 — MINOR (committed diff, `docs/project/PYTHON_TEST_MATRIX_AND_CI.md`): dependency sentence now stale
`docs/project/PYTHON_TEST_MATRIX_AND_CI.md` §“Dependency inputs” still says “smoke workflow additionally installs `jsonschema==4.26.0` and `numpy>=2.3,<3` / `pillow>=11.1,<13`”. All three listed workflows install exactly that set (new workflow `.github/workflows/gate0-broad-synthetic-regressions.yml:54-57`; existing `gate0-d1-integrated-regressions.yml` and `python-synthetic-smoke.yml` identical). After adding the third workflow the sentence is incomplete/misleading about which workflow installs what. It is a docs accuracy defect in a file this PR edits.

### F3 — MINOR/CONCERN (WBS eligibility): line 68 eligibility is interpretive
The PR body and memo claim WBS eligibility for “lines 68/69 only”, WBS itself unedited (verified: no WBS path in the diff). Line 69 (“Record exact symbol/test/host-evidence status and `NOT_OBSERVED` separately”) is well supported: the memo records exact symbols (`_git_input`, `create_s7_anchor`, `resolve_executable`), exact tests/counts, host evidence (empty gecos, no ffprobe, git 2.55.0) and `NOT_OBSERVED` items separately. Line 68 (“Inventory only actual missing behavior, incomplete macOS Stage-B prerequisites and source-use blockers”) is a weaker fit: the inventory produced here is **Linux CI host prerequisites** (ffprobe absence, host Git identity auto-detection) and fixture nondeterminism (R4), not macOS Stage-B product prerequisites or source-use blockers. The memo labels it an “extended inventory” and explicitly says the macOS Stage-B prerequisite scope is unchanged, which is honest, but the mapping should be confirmed by the canonical-main integrator before that checkbox is checked. Not a blocker for this PR (WBS not edited).

### F4 — NIT (completeness): run/evidence record is not in the PR yet
At review time, branch head f658b815c changes exactly 5 paths (`git diff --stat eaa90f3b9..f658b815c`): new workflow, `docs/project/PYTHON_TEST_MATRIX_AND_CI.md`, and 3 test files. The run-record directory exists only as untracked local files (Lead memo, authority/WBS analysis). The PR body describes the change set as including “run docs”; until the expected docs-only commit lands, the PR is not self-contained and the body overstates what is on the branch. Confirm the docs commit before merge/evidence finalisation.

### F5 — NIT (verification hygiene, not attributable to this PR): local concurrent-run flakiness
Running two pytest suites and probes concurrently in the same local environment produced transient `ERROR`s in pre-existing tests (`tests/gate0/unit/test_evidence_projection.py::test_capture_required_platform_semantics_fail_closed[...]`, `tests/gate0/unit/test_evidence_s8.py::test_each_prohibited_network_entitlement_fails[...]`; `3 failed, 296 passed, 3 errors` on 3.11 / `1 failed, 281 passed, 20 errors` on 3.14). Serial reruns at the same head were clean (evidence trio 3.11: `302 passed`; CI: full green). This looks like local resource/concurrency contention, not a regression introduced by the PR; CI matrix jobs run in isolated runners. Recorded so the `1087 passed` local claims are not treated as order-independent stress evidence.

### F6 — NIT (security posture): third-party actions pinned by major tag
`actions/checkout@v4`, `actions/setup-python@v5` use floating major tags. This is exactly the existing repository convention (all three workflows), so it is not a new risk introduced here; SHA pinning would be a repo-wide hardening item, out of this milestone's scope.

### F7 — NIT (PR body): one stale CI link and one stale local-count claim
The PR body's “Targeted D-1 success” points at run **40194078291** (`8d8031d8a`), which is an ancestor of base `main`, not the final head; the relevant D-1 green on the reviewed head is run **40199574431**. The run is genuinely success, just not evidence for the final candidate. Correct the link/sentence together with F1. (Verified `8d8031d8a` is an ancestor of `eaa90f3b9`; the PR-head D1 run is green.)

## 1. Diff correctness and minimality — PASS
`git diff --stat eaa90f3b9..f658b815c` (5 files, +139/−4):
- `.github/workflows/gate0-broad-synthetic-regressions.yml` (new, 73 lines)
- `docs/project/PYTHON_TEST_MATRIX_AND_CI.md` (+6/−1)
- `tests/gate0/media/test_bounded_process.py` (+22/−3)
- `tests/gate0/unit/test_evidence_boundary.py` (+4)
- `tests/gate0/unit/test_evidence_s8.py` (+38/−1 at f658; +4/−1 at d5)

No product code (`src/**`), no frozen contract/manifest/spec docs, no WBS edit, no Gate-1/Gate-2 files, no handoff edits, no tests removed. Commit history `git log --oneline eaa90f3b9..f658b815c` = `4b7724f97`, `d5c223510`, `f658b815c`; all three commits are within the declared write scope (test infrastructure, new CI workflow, CI doc, and the pending run records). f658b815c message documents the Linux evidence and repair rationale.

## 2. No assertion weakening / masking; behavioral intent preserved or strengthened — PASS
- Diff adds **zero** `skip`/`xfail`/`pytest.mark.skip` markers (grep over the full diff: no matches); no test ids renamed or deleted; no assertion removed, only added.
- ffprobe test (`tests/gate0/media/test_bounded_process.py:41-61`) is strictly stronger: builds `tmp_path/bin/ffprobe` 0o755, pins `PATH` to it, asserts absolute + `realpath` + `isfile` + `X_OK`, and adds a fail-closed `ToolNotFound` case for a name absent from the isolated PATH. Hermetic proof on the two local interpreters with the host tools removed from PATH:
  `env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin … pytest -q …::test_resolve_executable_returns_absolute_path_for_bare_name` → **1 passed** on 3.11 and **1 passed** on 3.14.
- Evidence fixtures only add deterministic repo-local Git identity (`tests/gate0/unit/test_evidence_boundary.py:71-72`, `tests/gate0/unit/test_evidence_s8.py:162-163`) — no assertion changed.
- New regression test (`tests/gate0/unit/test_evidence_s8.py:226`) strictly adds coverage: three consecutive lineages must produce three distinct anchor commits/evaluation commits/generation identities plus the pre-leaf S7-parent splice refusal.

## 3. R3 fixture repair genuinely removes host-identity dependency — PASS (macOS mechanism evidence; Linux only via CI)
Code reasoning (verified in source at reviewed head):
- `src/gate0/feasibility/macos_stage_b_evidence_anchor.py:39-58` `_git_input()` passes a scrubbed env to `git commit-tree`: only `PATH`, `HOME`, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_TERMINAL_PROMPT=0`, `LC_ALL=C`. It does not pass `GIT_AUTHOR_*`/`GIT_COMMITTER_*`, so Git must auto-detect an identity; unless the fixture/repo supplies one, the commit fails on hosts with no usable identity (Linux runner `runner` has an empty gecos field).
- The repaired fixtures write repo-local config immediately after `git init` (`test_evidence_boundary.py:71-72`, `test_evidence_s8.py:162-163`), which is read by `commit-tree`; nothing in product code changed.
Independent local probe (macOS, temp repo, scrubbed env + `-c user.useConfigOnly=true` to disable auto-detection): without repo-local identity → `EvidenceDagError EVIDENCE_REFERENCE_UNRESOLVED: Git anchor operation failed` (`git commit-tree` rc 128); with repo-local `user.name/user.email` → anchor creation succeeds (e.g. `9865f41ab603…` on 3.11 / `92d5025a3d2d…` on 3.14). This reproduces the exact R3 failure pathway on the product code path without touching it.
- `tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_s8.py`: **302 passed** serial on 3.11 and **302 passed** serial on 3.14 at f658b815c (CI full suite is the stronger Linux proof: 1024 passed, 64 skipped on both Pythons).
Honesty: Linux empty-gecos behavior is proven only by CI (the diagnostic baseline job recorded `runner:x:1001:1001::/home/runner:/bin/bash`, empty gecos; the scrubbed `git commit-tree` there exits 128 and the repo-local-identity variant succeeds). Local macOS cannot reproduce an empty-gecos host; this review does not claim it did.
Note: the underlying product portability gap (`_git_input` still requires host identity auto-detection) is real and is properly recorded as **unresolved/out of scope** rather than silently fixed.

## 4. New workflow review — PASS
- YAML parses (`ruby -ryaml`); `on`: pull_request(main), push(main), workflow_dispatch; `permissions: contents: read`; `concurrency` groups per workflow+ref with cancel-in-progress; single job `gate0-broad`, ubuntu-latest, timeout 20 min, `fail-fast: false`, matrix `['3.11','3.14']`.
- Least privilege: read-only token, no secrets/environment, no untrusted `${{ github.event.* }}` interpolated into shell, no repo write/API/ruleset/required-check mutation (no `gh`/API calls at all).
- Checkout `fetch-depth: 0` is justified by repository evidence: the frozen blob `d3d7a4611e375317e651049bceb345fe0d879744` and commit `bf7e68e856cc64ddc5ca86be8172331320f77e74` are referenced by tests (`tests/gate0/unit/test_evidence_projection.py:982`; `tests/gate0/unit/test_evidence_seal.py:19,98,111,121`) and exist only on `archive/history/branch-preservation-v3-20261008`; `git cat-file -t` resolves both locally, `git branch -r --contains bf7e68e…` returns only that archive ref, and CI diagnostics at the failing-run revision produced `shallow_cat_file_exit=128` / `single_full_cat_file_exit=128` vs `cat_file_exit=0` with full checkout.
- Preflight `git cat-file -e <blob>` and `git cat-file -e <commit>` at workflow lines 66-67 are correct object-existence checks on exactly the objects the tests read; a history-less checkout fails loudly instead of yielding opaque pytest errors.
- Dependencies: `requirements/gate0.lock` (pytest==8.3.3) + `jsonschema==4.26.0 numpy>=2.3,<3 pillow>=11.1,<13` — identical to the two existing Gate-0 workflows, no apt/curl/model/archive/network fetch, no new external dependency, no real media.
- Action pinning style (`actions/checkout@v4`, `actions/setup-python@v5`) matches existing workflows; see F6.

## 5. CI evidence at review time (independently read via `gh`, `XDG_CACHE_HOME=/tmp/ghcache`)
Final head `f658b815c`:
- Broad: run **40199574465** `Gate-0 broad synthetic regressions (3.11 / 3.14)` = **success**, both jobs; logs: `1024 passed, 64 skipped` (3.11) and `1024 passed, 64 skipped` (3.14).
- D1 integrated: run **40199574431** = success. Smoke: run **40199574462** = success.
Earlier candidate head `d5c223510` (kept in history, not masked):
- Broad run **40198305052** = **failure** on both jobs: `1 failed, 1022 passed, 64 skipped` with `tests/gate0/unit/test_evidence_s8.py::test_n5_positive_exact_bytes - Failed: DID NOT RAISE EvidenceDagError` — this is the R4 discovery run.
- D1 run 40198305015 = success; smoke run 40198305912 = success.
Base main `eaa90f3b9` comparison: D1 run **40195826799** = success, smoke run **40195826841** = success; the broad workflow exists only on the PR branch (first run is the red candidate run above), so there is no pre-existing broad-green on main that could mask the failure.
Original attribution runs (verified):
- Original failed broad run **40193765335** (PR head `f645609f8`): `13 failed, 842 passed, 64 skipped, 168 errors` on 3.11 and 3.14; candidate-only extra failures are the 3 R2 tests (842+3=845).
- Matched pristine-main baseline **40197095252** (`53c86d0cc` = `eaa90f3b9` + workflow-only delta; ancestry verified; only the temporary diagnostic workflow added): `10 failed, 845 passed, 64 skipped, 168 errors` on both. Arithmetic reconciles: baseline 10 = R1 1 + R3 9; candidate 13 = baseline 10 + R2 3. The baseline job conclusion is `success` only because the diagnostic workflow treats pytest as non-fatal; the log counts are the actual evidence.
- R4 Linux evidence: probe run **40198555414** (2/4 same-second collisions, epoch 1792935542, identical `author/committer test <test@example.invalid>` timestamps) and RED/GREEN run **40199585837**: `2 failed, 9 deselected` pre-repair (`DID NOT RAISE`) → `2 passed, 9 deselected` post-repair on both Pythons.

## 6. Honesty of claims (PR body + evidence memo) — PASS with the F1/F3/F4 corrections
Checked and supported by repo/CI evidence: matched baseline counts; R1 single failure; R2 three failures and the shallow-checkout cause (the failing-run revision `f645609f8` workflow had `actions/checkout@v4` without `fetch-depth`, while base main already sets `fetch-depth: 0`); R3 nine failures + 168 errors and the scrubbed-identity mechanism; R4 latency; WBS lines 68/69-only eligibility and “WBS not edited” (verified no WBS path in the diff); product `_git_input` portability issue explicitly **unresolved**; no new dependency/no apt/no network broadening.
`FrozenInstanceError`: the memo explicitly marks the masking mechanism `NOT_REPRODUCED` (7 local raise/propagation probes clean; only the literal CI log string is observed evidence) — that is honest. The PR body’s “masked by FrozenInstanceError” is the observed CI symptom, not a claimed local reproduction; keep that distinction in the final body.
Unsupported/stale at review time: F1 arithmetic, F4 run docs not committed.
Independent verification limitation: I did not re-run the pristine-main macOS full-suite row (CI matched baseline 40197095252 is the baseline evidence); I independently confirmed candidate counts (CI) and serial targeted runs.

## 7. Security / boundary audit — PASS
- No secrets, tokens, credentials, `.env` content, personal data, or new absolute paths in the diff (added lines contain only relative repo paths, SHAs, and `tmp_path`-derived paths; the pre-existing `/tmp/elsewhere/…` literal in `tests/gate0/unit/test_evidence_s8.py` is untouched by this PR).
- No real-media/protected-archive reference, no model/download/provider/cloud call, no production op, no destructive Git commands; no WBS/handoff/frozen-contract edits; no owner-backup modification.
- Write scope honored exactly by the three commits; only files changed are the declared paths (plus pending run records).
- Workflow cannot mutate required checks/rulesets (no API/gh usage; `permissions: contents: read`).

## 8. Local execution summary (macOS, PYTHONPATH=src:experiments:scripts)
- Hermetic ffprobe test (host PATH stripped via `env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin`): 1 passed on 3.11 and 3.14.
- Targeted D-1 selection (10 d1/frozen-contract files): **320 passed** (3.11).
- Evidence trio serial: **302 passed** on 3.11 and **302 passed** on 3.14.
- Full `tests/gate0` at the pre-R4 tree d5c223510: **1087 passed** on 3.11 and 1087 passed on 3.14; at candidate head f658b815c the 3.11 full suite is **1088 passed** (adds the new regression test), and 1088 tests are collected.
- Independently reproduced R4 on the pre-fix fixture by forcing identical `GIT_AUTHOR_DATE`/`GIT_COMMITTER_DATE` (2026-01-01T00:00:00Z) into the fixture and anchor environment: base commits byte-identical (tree `84ce7d69…`, author `test <test@example.invalid> 1767225600 +0000`, message `base`), anchor SHAs equal, cross-lineage splice does **not** raise (`DID NOT RAISE`, matching CI) on 3.11 and 3.14. On the f658 fixture the same forced-timestamp probe yields distinct anchors and raises `EvidenceFailureCode.SIGNED_BYTES_NOT_VERIFIER_DERIVED: seal S7 parent is not the registered application's evaluation commit` on both Pythons.

## 9. Review-time caveats and open items
- Linux behavior (empty-gecos identity, no ffprobe, fast clock) is proven only by the CI runs listed above; local macOS runs do not claim to reproduce those conditions.
- The two long local jobs (full 3.11 suite and serial 3.14 evidence trio at f658b815c) were still finishing when this memo was written; their results are appended below before final sign-off. They are supplementary: the authoritative green is CI run 40199574465 on both interpreters.
- Open before merge (owner/integrator): (a) fix F1 arithmetic and commit the run records (F4); (b) correct F2 CI-doc sentence; (c) confirm F3 line-68 WBS interpretation; (d) obtain the required independent-review disposition in the PR; (e) keep the PR draft until those are done.
- This reviewer made no changes outside `docs/agent-runs/run-20261025-g0-1-4-broad-ci/review-independent-*.md`; no commit, push, merge, or PR mutation.

### Appendix — local long-job results (appended after the checks above)
- Full `tests/gate0` at f658b815c, macOS 3.11: **1088 passed in 316.79s** (exit 0) — corroborates the 1088 collection and the CI 1024+64 accounting; the PR body / memo 1087 figures are the pre-R4 tree.
- Serial evidence trio at f658b815c, 3.14: **302 passed in 297.13s** (exit 0).
