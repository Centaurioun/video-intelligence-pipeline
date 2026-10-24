# Cycle 6 adversarial review — root-h-converged frozen candidate

Reviewer: frozen-reviewer (DeepSeek Flash, LOW). Date: 2026-10-24.
Repo: `github.com/Centaurioun/video-intelligence-pipeline`.

Candidate under review: review clone `/tmp/rooth-review`, branch `root-h-converged`, HEAD
`1bf4b71c6d036d388078902cb69e81badbc2f604`, base PR #131 `9715d57fc898ef5ad35c17d2f14e99904c5b8be4`.
Verdict: **ACCEPT_WITH_REQUIRED_REVISIONS** (no code BLOCKER; one MAJOR docs overclaim must be fixed).

## 0. Scope / method

- Read the full verifier + test diff (`git diff pr131...HEAD`), the implementer handoff, and all run docs.
- Independently re-measured: full suites, RED/GREEN efficacy, 12 adversarial probes, real-corpus pin
  digests, H1 duplicate analysis, docs facts against git.
- Environment: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/rooth-env/bin/python`
  (Python 3.14.9). Repo and published docs untouched by this lane; writes only under
  `/tmp/vip-review-review` plus temporary refs/worktree in `/tmp/rooth-review` (removed afterwards).

## 1. OBJECTIONS

| ID | Severity | Objection | Evidence | Required action |
| --- | --- | --- | --- | --- |
| DOC-01 | **MAJOR** | `artifacts/invariant-matrix.md` presents P4/P6/P0-X1/P0-X2 requirements as `SATISFIED` for "the converged candidate", but the frozen candidate implements only P1/P2/P3/H1. The matrix is a full-proposal target matrix published next to a partial candidate without an as-built scope statement. | `artifacts/invariant-matrix.md:30` ADM-06 (P4) `SATISFIED`; `:92` WIT-05 (P6) `SATISFIED`; `:114` FAIL-06 (P6) `SATISFIED`; `:115` FAIL-07 (P0-X1) `SATISFIED`; `:109` FAIL-01 umbrella `SATISFIED`; legend `:13` "SATISFIED (converged candidate satisfies...)"; `:151` "Target states for the converged candidate: 57 SATISFIED, 2 PARTIAL (ADM-05, WIT-06), 9 BLOCKED". Implementer docs say P4/P5/P6 SKIPPED (`artifacts/impl-handoff.md:66,70,74`; `CANDIDATE_PATCH.md:76-83`; `SIX_CYCLE_REFINEMENT.md:93-96`). | Add an explicit as-built header: frozen candidate = P1/P2/P3/H1 only; P4/P5/P6 (and P0-X1/P0-X2) remain OPEN for this candidate; either mark those rows `TARGET_ONLY`/`NOT_IMPLEMENTED_IN_CANDIDATE` or retitle the matrix "full proposal target (not as-built)". |
| DOC-02 | MINOR | `AUTHORITY_STATUS.md` transfer-record table misattributes fields: writer thread/worktree/base are properties of the successor goal task packet's `assigned_writer`, not of the transfer record. Also "only the two shared Root-H surfaces are transferable" omits that the successor task packet independently grants 4 exclusive paths and 2 product paths. | `AUTHORITY_STATUS.md:93-103` (thread `01a16aa9-9977-7f11-be40-aefbb2ffbad3`, worktree `/Users/yusuf/.codex/worktrees/d078/video-intelligence-pipeline`, base `17edacbe64983ae284f09a8386377200bf538ec3` are `task-packet.json` → `assigned_writer.{thread_id,worktree_path,base_sha}`); transfer record itself carries relationship/scope/decision_id/successor root+goal+branch/sequence 11/amendment_ordinal 19 and write_paths = exactly the 2 shared surfaces; successor task packet `exclusive_write_paths_or_domains` has 4 paths (adds `scripts/root_h_owner_witness.py`, `tests/scripts/test_root_h_owner_witness.py`) and `product_paths: ["scripts/verify-workspace.sh","scripts/root_h_owner_witness.py"]`. | Relabel/footnote the table rows as "successor goal task packet `assigned_writer` (not transfer-record fields)"; qualify the "only two surfaces" sentence with the 4-path successor packet scope. |
| DOC-03 | MINOR | `SIX_CYCLE_REFINEMENT.md` forward-references documents that do not exist in the run dir. | `SIX_CYCLE_REFINEMENT.md:145` cites `FINAL_REPORT.md` §Cycle 6 and `artifacts/frozen-review.md`; `ls artifacts/` shows neither; run dir has no `FINAL_REPORT.md`. | Either add the documents or mark the references `PENDING`. |
| DOC-04 | MINOR | `AUTHORITY_STATUS.md` says candidate artifacts are "published on this branch", but the docs are untracked in the local worktree, not committed to any ref (branch HEAD is `17edacbe`). | `AUTHORITY_STATUS.md:136-139`; `git -C .worktrees/root-h-convergence-20261024 rev-parse HEAD` = `17edacbe...`; `git status --porcelain` = `?? docs/agent-runs/run-20261024-deepseek-root-h-convergence/`. | Reword to "present as untracked review artifacts in this worktree (not yet committed)" or commit/publish them. |
| TEST-01 | MINOR | Candidate suite result is not reproducible in a pristine clone: 3 real-corpus tests fail unless remote-tracking refs `origin/main=17edacbe` and `origin/execution/execution-portfolio-20260924-v1/bootstrap=621385b4` are created locally. The handoff claims 150 passed without stating this prerequisite. | Fresh `/tmp/rooth-review` run before refs: `3 failed, 147 passed in 136.32s`; failures `test_real_gate0_chain_shape_is_traversable`, `test_real_root_d_expansion_shape_is_traversable`, `test_real_amendment_records_match_manifest_identity`, error `fatal: invalid object name 'origin/execution/execution-portfolio-20260924-v1/bootstrap'`. After adding the two refs: `150 passed in 152.41s`. | Document the ref prerequisite in the handoff/test entrypoint (or make the tests emit an explicit "ref fixture unavailable" denial instead of a bare git fatal). |
| CODE-01 | MINOR | New index-flag inventory denies on *any* non-`H` tag in `src/`; a legitimate sparse-checkout skip-worktree path (outside cone, content unmodified) now fails closed as "source mutation inventory is blind to an index-flag path". Intent is correct (pr131 was blind), but this is a usability residual for sparse checkouts. | `scripts/verify-workspace.sh:1887-1916` (`_nul_flagged_src_paths`), `:1950`; measured: normal modified tracked file keeps tag `H`; skip-worktree => `S`, assume-unchanged => lowercase => Deny. | Accept as documented residual (or narrow the deny to paths whose index entry differs from worktree content once that can be determined safely). |
| CODE-02 | NIT | "rename-aware vs no-renames parity" comparison is normally trivially equal because both commands emit both rename sides under the `-- src/` pathspec; it is a future-divergence guard, not active rename detection. | `scripts/verify-workspace.sh:1939-1944` (`rename_aware != stable_plain` deny). | No change required; do not claim it as an active rename detector. |
| CODE-03 | NIT | `_pinned_canonical_main_base` does not validate `commit_sha`/`tree_sha` shape (40-hex/full SHA) before comparing. Abuse requires altering the trusted corpus record, which is blob-digest-bound to the protected admin commit, so risk is low. | `scripts/verify-workspace.sh:1954-1999`; real corpus verified: 3 `CANONICAL_REF_SNAPSHOT` pins, all record blobs (`c9e09123...`, `732006fa...`, `bd33fbe1...`) match computed `hash-object`, commit `17edacbe64983ae284f09a8386377200bf538ec3` / tree `2f44c4da3bb7b5fa68d1760d1a01d20988690417`. | Optional hardening; not a blocker. |
| DOC-05 | NIT | `EVIDENCE_LOG.md` E3 records baseline `141 passed in 159.53s` (handoff 159.40s); measured here `141 passed in 130.72s`. Count matches; timing is host-dependent. | EVIDENCE_LOG E3; measured job output. | No action (timing note only). |
| ENV-01 | NIT | Canonical checkout currently has a staged change to the test file, unrelated to this candidate; do not read "repo clean" statements as covering the local index. | Canonical repo HEAD `98ce26c71`, `git status --porcelain` => `MM tests/scripts/test_verify_workspace_source_authorization.py`; staged blob `8ef4bc95` (85 defs, +359/-1 vs HEAD) differs from pr131 `5292ec20` and candidate `0130009f`; worktree file content hash equals HEAD blob. | Note in any cleanliness claim; no action by this lane. |

No BLOCKER objection. No fail-open path was introduced by the candidate diff; all authority/provenance
paths found closed or intentionally fail-closed.

## 2. Task 1 — CODE REVIEW of the verifier diff

Diffstat (measured): `scripts/verify-workspace.sh` +176/−13; test file +210/−275; total +386/−288 —
exactly the claimed `+386/-288`.

| Check | Result | Evidence |
| --- | --- | --- |
| Fail-open path introduced | None found | 8 hunks, all within `_validate_mutation_packet_v1`, new inventory/pin helpers, and `source_mutation_authorization`; no new early return/pass |
| New authority reference | None | `CANONICAL_REF` unchanged `scripts/verify-workspace.sh:259` = `execution/execution-portfolio-20260924-v1/bootstrap`; `MANIFEST_REL:260` unchanged |
| New swallowed error | None | non-writer `except Deny` pre-existing pattern; writer `except (Deny, AttributeError, TypeError, KeyError, ValueError)` pre-existing; new parse helpers raise `Deny` on malformed/truncated NUL data |
| Unrelated check changed | None | diff hunk locations `@@ -1260,0 +1261,14 @@`, `@@ -1826,0 +1841,77 @@`, `@@ -1829/1832/1840` (inventory), `@@ -1844,4 +2003,4 @@`, `@@ -1849,2 +2008,2 @@`, `@@ -1856,0 +2016,4 @@`; all 13 deletions confined to the two rewritten regions (old inventory command list, old mutable-ref comment/resolution) |
| P1 provenance closed | Yes | `scripts/verify-workspace.sh:1261-1274` resolves v1 `source_ref` `^{commit}` and `^{tree}` and denies "not resolvable"/"is repointed"/"tree is repointed"; no-root base derived only from `_pinned_canonical_main_base` (`:1954-1999`) + tree equality (`:2008-2023`) + ancestry; emits `read-only-comparison-base-sha` (`:2035`) |
| P1 mutable ref read removed | Yes | old `refs/remotes/origin/main` rev-parse deleted; non-writer branch no longer reads the mutable ref (`:2003-2023`) |
| P2 inventory exhaustive | Yes | `_nul_src_paths` (committed/staged/worktree, `--no-renames`) + untracked non-ignored + ignored-under-src + `_nul_flagged_src_paths` (`ls-files -v -z -- src/`, any tag != `H` => Deny) at `:1918-1950` |
| Parsing hardening | Yes | `_canonical_src_path` (`:1841-1852`) rejects empty/absolute/backslash/dot/dotdot/non-UTF-8/non-`src/`; `_nul_name_status_paths` (`:1855-1885`) validates status token and R/C 2-path consumption, denies truncated/empty/malformed |
| Bypass analysis | None found | v1 `source_ref` const equality is validated earlier (`:1253-1261`) so no None/TypeError bypass; pins must agree (`:1996` "do not agree on one pinned base") and each record digest is admin-commit-bound (`_commit_blob` :297) so a forged observation requires rewriting the trusted corpus |

## 3. Task 2 — TEST EFFICACY (measured RED/GREEN)

Command shape: `python -m pytest tests/scripts/test_verify_workspace_source_authorization.py -q -k "<9 new tests>"`,
executed in `/tmp/vip-review-review/red-wt` with the verifier/test file first checked out from pr131,
then restored to candidate HEAD. No change left in `/tmp/rooth-review`.

| Test | pr131 verifier (RED expected) | candidate verifier |
| --- | --- | --- |
| `test_mutation_gate_rejects_repointed_origin_main_selection` | FAIL | PASS |
| `test_mutation_gate_rejects_unresolvable_selection_source_ref` | FAIL | PASS |
| `test_no_root_uses_pinned_canonical_main_not_mutable_ref` | FAIL | PASS |
| `test_no_root_fails_closed_when_corpus_pin_is_unavailable` | FAIL | PASS |
| `test_mutation_inventory_rejects_skip_worktree_blind_spot` | FAIL | PASS |
| `test_mutation_inventory_rejects_assume_unchanged_blind_spot` | FAIL | PASS |
| `test_mutation_inventory_covers_both_sides_of_a_committed_rename` | PASS (regression guard only) | PASS |
| `test_mutation_inventory_covers_staged_only_and_worktree_deleted_paths` | PASS (regression guard only) | PASS |
| `test_ignored_files_outside_src_do_not_regress_clean_checkout` | PASS (P3 guard only) | PASS |

Aggregates (saved logs `/tmp/vip-review-review/red.log`, `/tmp/vip-review-review/green.log`):
RED `6 failed, 3 passed, 141 deselected in 8.16s`; GREEN `9 passed, 141 deselected in 8.40s`.
P1 = 4/4 new tests RED-proven; P2 = 2/5 RED-proven (the other 3 are explicitly regression/coverage
guards, matching the handoff).

Full-file suites: pr131 `141 passed in 130.72s` (claim 141 ✓); candidate `150 passed in 152.41s`
(claim 150 ✓, with TEST-01 ref caveat). Candidate commit range is exactly the 3 claimed commits.

## 4. Task 3 — ADVERSARIAL RE-MEASUREMENT (pr131 baseline vs candidate)

Baseline source: `/tmp/rooth-verify/probe_pr131.out`; candidate: `/tmp/vip-review-review/probe_candidate.out`
(script `/tmp/vip-review-review/probe_candidate.py`, fixture helpers reused from the test module);
decisive A5/A24: `/tmp/vip-review-review/probe_refmove.py` (commit a mutation, then
`update-ref refs/remotes/origin/main <mutated HEAD>`, then no-root verifier run).

| Probe | pr131 baseline | frozen candidate | Delta |
| --- | --- | --- | --- |
| A1 skip-worktree edit | PASS, changed-path-count=0 (DEFECT) | FAIL — `source mutation inventory is blind to an index-flag path: "src/gate0/victim.py" (skip-worktree)` | **FIXED** |
| A2 assume-unchanged edit | PASS, changed-path-count=0 (DEFECT) | FAIL (assume-unchanged) | **FIXED** |
| A5/A24 committed mutation + `origin/main` repoint | PASS, changed-path-count=0, unauthorized=0, `read-only-comparison-base-sha=<mutated HEAD>` (DEFECT) | FAIL, path `src/gate0/a.py` UNAUTHORIZED, unauthorized=1, reason "source mutations exist without an exact current root" | **FIXED** |
| A5d v1 declared ref deleted | PASS (DEFECT) | FAIL "mutation-base selection source ref is not resolvable" | **FIXED** |
| A13 merge-conflict markers in authorized src file | PASS (DEFECT) | PASS | unchanged (P5 skipped) |
| A15 symlink to /etc/hosts (worktree) | PASS (DEFECT) | PASS | unchanged (P5 skipped) |
| A15b committed symlink escape | PASS (DEFECT) | PASS | unchanged (P5 skipped) |
| A8b authorized rename out of src (`src/gate0/example.py` → `docs/moved.py`) | PASS, destination invisible (DEFECT) | PASS, destination invisible | unchanged (P5/P0-X scope) |
| A7 v1 recursive grant `src/gate0/**` | PASS | PASS | unchanged (P4 skipped) |
| A7c/A7d v2 wildcards | FAIL | FAIL | unchanged (pre-existing v2 path) |
| A8 unauthorized rename out of domain | FAIL | FAIL | unchanged |
| A5a/A5b v2 ref repointed (same/different tree) | PASS | PASS | unchanged (v2 pinned-observation path intentionally untouched, not a regression) |
| A5c v1 ref repoint to HEAD when HEAD==base | PASS | PASS | unchanged (no-op) |
| Real corpus pin integrity | — | 3 agreeing `CANONICAL_REF_SNAPSHOT` pins → commit `17edacbe…`, tree `2f44c4da3…`; every record blob sha matches computed hash; `observation_type`/`source_ref` fields correct | verified |

Summary: 4 distinct defects are measurably closed (A1, A2, A5/A24 committed-mutation repoint, A5d);
A13/A15/A8b/A7/A7c/A8 remain exactly as on pr131 (all belong to P4/P5 or pre-existing v2 behavior that
the candidate explicitly did not touch). No probe regressed from DENY to PASS.

## 5. Task 4 — SKIPPED-FIX HONESTY CHECK

- Verifier diff contains no wildcard/`product_paths` (P4), no conflict-marker/symlink content checks (P5),
  no strict-JSON/JCS parser on the admission path (P6): hunk list in §2 confirms; `product_paths` logic
  at `scripts/verify-workspace.sh:1609` is pre-existing from pr131 (confirmed by diff absence).
- Honest in `artifacts/impl-handoff.md` (lines 66/70/74 `SKIPPED`, line 86 residual-risk list),
  `CANDIDATE_PATCH.md:76-83` ("Explicitly NOT implemented: P4, P5, P6"), `SIX_CYCLE_REFINEMENT.md:93-96`.
- The only claim mismatch is the full-proposal `artifacts/invariant-matrix.md` (DOC-01, MAJOR docs objection);
  no run doc asserts the frozen candidate implements P4/P5/P6.

## 6. Task 5 — DOCS ACCURACY vs git

| Document claim | Independent check | Result |
| --- | --- | --- |
| Protected bootstrap ref/commit `621385b4…` | `git rev-parse refs/heads/execution/execution-portfolio-20260924-v1/bootstrap` in canonical repo; same object in `/tmp/rooth-verify` (`refs/heads/bootstrap-admin` too) and `/tmp/rooth-impl` remote ref | VERIFIED |
| `origin/main` `17edacbe` / tree `2f44c4da3…` | canonical repo `rev-parse origin/main` and `origin/main^{tree}` | VERIFIED |
| No record names `VIP-IMPL-20261024-A`, `deepseek-pr-closure`, branch `implementation/deepseek-pr-closure-20261024-root-h` | `git grep` over tree `621385b4…` → rc=1, no match; 45 goal dirs, exactly the 5 Root-H goal dirs listed | VERIFIED |
| Transfer record fields (relationship, scope, decision_id, successor root/goal/branch, ordinal 19/sequence 11, write_paths = the 2 shared surfaces) | read `current-write-transfer-root-h-v2-…-v1.json` | VERIFIED (table row misattribution = DOC-02) |
| No exact current-write grant for this Goal | no matching goal/root expansion/transfer at protected ref; policy fields require Owner publication | VERIFIED |
| Source mutation not performed on any published ref | candidate commits exist only in `/tmp` clone remote `/tmp/rooth-impl` (`origin/root-h-converged`); GitHub `ls-remote` has no root-h-converged branch; published worktree branch HEAD `17edacbe` with untracked docs | VERIFIED (word "published" for artifacts itself = DOC-04) |
| E2/E3/E4 evidence numbers | E3 count 141 matches measured; E4 probe states match measured baseline | VERIFIED (timing differs, DOC-05 NIT) |

## 7. Task 6 — TEST INTEGRITY (H1)

| Check | Measurement |
| --- | --- |
| pr131 test defs / unique names | 155 defs, 141 unique names → 14 duplicate names |
| Duplicate groups identical | 11/14 identical bodies |
| Duplicates with divergent bodies | 3/14; in each case the *earlier* (now active) def is strictly stronger: (a) resolver network guard earlier `assert not re.search('["\'](?:ls-remote\|fetch)["\']', resolver)` vs later narrower `_run\(\s*\[\s*['\"](?:ls-remote\|fetch)['\"]`; (b) `test_guard_unrelated_checks_still_execute` earlier branch-negative recheck + 9 markers vs later 2 asserts; (c) `test_real_amendment_records_match_manifest_identity` earlier contiguous `seen == list(range(1, len(entries)+1))` vs later monotonic-only |
| Removed block content | pr131 test lines 3668-3936 = exactly 14 `def test_*` definitions; no module-level code, helpers, imports or constants removed |
| Candidate test file | 150 defs, 0 duplicate names (141 + 9 new tests) |
| Restored guards vs main `17edacbe` | candidate network guard normalizes only the `observed_after_fresh_fetch` identifier then bans plain `"ls-remote"`, plain `"fetch"`, and regex `\bgh\s+repo\b` → at least as strict as main's `for forbidden in ("ls-remote","fetch","gh repo")` substring ban; unrelated-checks and amendment tests use the stricter earlier versions | 
| Verdict | H1 COMPLETED verified: no unique coverage lost; 3 weakened guards genuinely restored to >= main strictness |

## 8. Cleanup / side effects

- Temporary refs added to `/tmp/rooth-review` (needed for the 3 real-corpus tests) were removed after
  measurement; the clone is back at branch `root-h-converged` @ `1bf4b71c6` with no tracked changes.
- Temporary worktree `/tmp/vip-review-review/red-wt` (used for the RED runs) was removed with
  `git worktree remove --force`.
- No repo file, published doc, remote branch, or git index was modified by this lane.

## 9. Recommendation

Accept the code change (P1/P2/P3/H1 are measurably implemented, test-proven, and fail-closed) **after**
correcting DOC-01 (MAJOR: invariant-matrix as-built scope) and the MINOR docs items DOC-02/03/04 +
TEST-01 prerequisite note; carry CODE-01 (sparse-checkout) and the P4/P5/P6 residuals as documented
open risks. Then re-publish the candidate docs as the "frozen candidate subset" evidence package.
