# VIP — Eight Antigravity Boost Investigations: Evidence Reconciliation

**Date:** 2026-10-23  
**Status:** PROPOSED RESEARCH HANDOFF — NOT an approved design, task grant, Gate promotion, or merge authorization.  
**Scope:** Core Video Intelligence Pipeline only. Optional Gemini/Jules PRs #99–#120 are expressly excluded.

## Evidence policy

This file reconciles eight owner-supplied, read-only Antigravity Boost/DeepInvestigator reports with GitHub evidence inspected by GPT-6 on 2026-10-23. The full eight original reports were shared in the ChatGPT conversation; they are *not* represented as independently authenticated GitHub artifacts in this branch.

- **GH-VERIFIED** = source file, branch/PR state, or exact SHA directly checked against the GitHub repository.
- **BOOST-REPORTED** = local experiment, command, worktree status, test output, or result asserted by a Boost report, not rerun in this remote-only session.
- **INFERRED** = reasoned design proposal, not a completed engineering fact.
- **PENDING / BLOCKED / NOT_OBSERVED** retain their literal meanings.
- Distinguish independent static review from executable tests, GitHub Checks, formal PR review, and Owner acceptance. One does not silently upgrade to another.

### Immutable baseline checked

| Anchor | Value | Evidence |
|---|---|---|
| Canonical main | 17edacbe64983ae284f09a8386377200bf538ec3 | GH-VERIFIED |
| Current bootstrap/admin ref | 27dc1d18252e3c38f2fe0b232f4095ea49d05695 | GH-VERIFIED |
| PR #84 F02 correction | d4a11ecf3c1b61b971e130c2e8ad6e8f6a561277 | GH-VERIFIED, still open |
| PR #121 Gate3 | 38ab121f6a6c76458c9ea5fa94eafb3578b1418a | GH-VERIFIED, draft |
| PR #122 Gate2 F01–F03 | 5e7a9e13950a487be3aaaf7da8f4283d34631d70 | GH-VERIFIED, draft |
| PR #123 Gate1 protocol | 9fabe2d58c7fbd8c083d50d42d51d9eebcf4b159 | GH-VERIFIED, draft |
| PR #125 Gate0 WP10 | 252640c81459e5346adf134adc0eed8bbf4d23f0 | GH-VERIFIED, draft |
| PR #126 coordinator runbook | 9977185e475cde6834d64c80cc879c161c264d18 | GH-VERIFIED, draft |
| PR #127 Gate1 synthetic harness | 960f0d813052bac7ee0f425b6d6a7364fc14ffcd | GH-VERIFIED, draft |
| PR #128 Gate2 integration | 152a89bc2b3f11b5d0350c42dffee5e2795f6d3c | GH-VERIFIED, open, not draft |
| Published Gate3 CTTS sentinel parser | b3f3028a5cd260f8371bb7b87fe468c7908d1cf3 | GH-VERIFIED commit |

For mutable facts (especially PR heads and bootstrap state), re-fetch immediately before acting.

## Boost 01 — Root identity and missing trust activation

**BOOST-REPORTED:** The fresh F02 worktree branch execution/gate2-f02-false-success-20261023-v1 is absent from the 40 root slots in the active bootstrap manifest. Three admin files (manifest edit, expansion record, task packet) were prepared locally but not committed/pushed. Therefore current-root-identity=NOT_OBSERVED and current-write-root=NONE. These are *identity diagnostics*, not a tested positive/negative current-write predicate.

**GH-VERIFIED:** The resolver's current_root(manifest) searches the exact branch name among manifest root_slots; a nonmatching branch yields NOT_OBSERVED. The fixed trust ref is read as a Git commit, not as uncommitted working files.

**Critical conclusion:** A valid-looking draft grant on disk is not an activated grant. An admin-authorized, serialized, branch-exact registration and independent remote readback would be needed. The records must be inspected locally by Codex. Do not auto-commit unexamined proposals.

**Also BOOST-REPORTED:** Gate1 B17 candidate authority exists on divergent admin sibling 6bee12d78412b2c3ea434c026e76ae7717bbe467; Gate3 source-snapshot admission is similarly absent at the active bootstrap. Verify both locally before planning an admin reconciliation.

## Boost 02 — Historical presence is not current write authority

**GH-VERIFIED:** main scripts/verify-workspace.sh checks tracked source existence, returning AUTHORIZED_HISTORICAL for a frozen/post-baseline path before evaluating current_authorized(...). PR #128 retains that presence-class precedence. No modified-file comparison is performed in this classification loop.

**GH-VERIFIED contractual intent:** Root-H frozen design, section 4, distinguishes HISTORICAL_SOURCE_PRESENCE_AUTHORIZED from CURRENT_IMPLEMENTATION_WRITE_AUTHORIZED. One is not evidence of the other.

**INFERRED security gap:** The presence-only resolver cannot itself prove that a changed historical file was prospectively write-authorized. The Boost calls this a mutation enforcement blind spot; independently verify whether a *different* governing check already enforces that requirement before calling it an uncovered system-wide security vulnerability.

**Design options:**
A. Reorder classification branches — REJECT: changes historical provenance and may attribute untouched files to the current writer.
B. Keep existing presence output and add a separate positive/negative current-write predicate — promising, but reporting alone does not enforce changes.
C. Add a diff/index/worktree-aware exact-base mutation gate — promising, must preserve current trust and safety contracts.
**Proposed direction:** B+C only after a short Owner-approved design erratum. Do not claim this design has already been approved or implemented.

**Critical negative cases:** wrong root/branch, historical-only, current-only, both predicates, neither, hard denial, missing/invalid owner witness, historical path not modified, staged/uncommitted/untracked source, renames/deletions, malicious filenames, stale base, transferred ownership. Use NUL-safe path processing; never implement a shell word-splitting path loop.

## Boost 03 — Stale amendment-count test

**GH-VERIFIED:** main test_real_amendment_records_match_manifest_identity asserts seen == [1, 2]. In PR #128 the same test already uses seen == list(range(1, len(entries) + 1)). Thus **do not create a duplicate patch**.

**BOOST-REPORTED:** The live bootstrap manifest has 13 amendments (ordinals 1–13); one of 67 Root-H tests failed specifically on the obsolete count expectation, while 66 passed. Administrative objects and their chains were locally verified by Boost, not rerun here.

**Caveat:** A contiguous ordinal assertion alone does not prove every blob identity. Review PR #128's associated SHA/link validation and negative tests, then preserve its better invariant. Any proposal to tighten the test further must be separately justified.

## Boost 04 — Gate2 F02 false-positive/false-success

**GH-VERIFIED:** main src/gate2/faults.py uses detected = not bool(payload.get("recovery_swallowed", False)); an empty input can therefore incorrectly yield PASS. PR #122's file sets detected=True for interruption_observed=True and recovery_swallowed=True, then returns an outer PASS while storing FALSE_SUCCESS in details. PR #122's tests affirm that flawed oracle. PR #84's source/test blobs preserve correct behavior: swallowed observed recovery => NOT_TRIGGERED / detected=False / details FALSE_SUCCESS / false_success=True; positive real interruption not swallowed => PASS; unknown outcome => no PASS.

**Exact reference blobs from PR #84:**
- src/gate2/faults.py: d7d58df7860a60102be1736fd1cd9576b96f51fc
- tests/gate2/unit/test_faults.py: 4f04b1bba519f55c36c13ef6a917b25a32cbb5c6

**BOOST-REPORTED:** Tested truth tables: current main RED for 10 cases, PR #122 RED for swallowed case, PR #84 GREEN for 12 cases. Independent ChatGPT GitHub code inspection confirms semantic differences, not the local test runs.

**Corrective scope:** Exactly those two files under a currently valid root/branch/task packet/grant. Use failing tests first, then minimal contract-compatible fix, full applicable Gate2 suite, independent review. Do not merge PR #84 or #122 wholesale.

## Boost 05 — Gate2 PR candidate convergence

**BOOST-REPORTED:** PR #128 is directly based on current main, while PR #122 has older base bae340ae... . Their changed paths overlap on preregistration.py, verify.py, and tests/gate2/unit/test_verify.py. A three-way comparison produces a content conflict in verify.py and an F02 correctness conflict when combining PR #84 with #122.

**GH-VERIFIED:** PR #128 includes a dependency_authorized(...) resolver and the dynamic ordinal test fix, while main does not. This is a significant shared-infrastructure dependency; assess PR #128's exact six-file diff before doing duplicative work.

**BOOST-REPORTED additional dependencies:** PR #122 contains Gate2 package seam (__init__.py), measure.py, decision.py and schemas; 15 .orchestration/remaining-work/runs/H3-F03/measurement/metrics-002 fixture files are referenced by tests. A separate Fork 2 candidate 62d07b9 adds synthetic recovery hardening. These do NOT justify wholesale harvesting by default: first prove each feature still belongs to the approved bounded scope, contract and exact owners.

**Decision:** PR #122 is NOT READY to merge. PR #128 is a technical acceptance candidate, not yet Owner-accepted, merged, or Gate-promoted. DO NOT automatically fast-forward main or cherry-pick all 46 files. Produce a path-precise dependency/acceptance matrix, then separate tiny integration tasks with explicit authority.

## Boost 06 — Gate3 CTTS parser ambiguity

**GH-VERIFIED:** Published b3f3028a5 src/gate3/container.py parses ISO CTTS entries as 8-byte (sample_count, sample_offset) runs, requires FullBox flags=0, rejects duplicate CTTS boxes and checks expanded count and negative presentation PTS. Its fixturegen.py emits ISO v1 run entries.

**BOOST-REPORTED:** A distinct preserved, uncommitted two-file source-snapshot successor uses a heuristic accepting either 4*entry_count synthetic bytes or >=8*entry_count ISO bytes. In a truncated single-run table, severed standard bytes may be accepted as synthetic, resulting in fraudulent PTS authority on an obsolete parser lineage. The Boost report includes 12 adversarial synthetic test proposals.

**Do not overgeneralize:** The specific end-to-end reproduction relies on the older source-snapshot/consumer lineage; do not claim published b3f3028a5 has that exact bug. Do not apply the dirty patch unmodified. Rebase/converge the selected parser contract first, verify PTS/timebase source-native exactness and VFR, then run fail-closed synthetic tests under Gate3 exact-path authorization. Preserve the locally SHA-256-verified recovery patch and original dirty worktree.

## Boost 07 — Gate1 B17 expected digest missing

**GH-VERIFIED:** src/gate1/sample_plan.py at published e1475b488 computes sha256(raw bytes), with no expected-digest comparison parameter. PR #127 is a separate synthetic harness candidate.

**BOOST-REPORTED:** Local descendant f54ec12aa adds CLI validate-sample-plan with output digest but not --expected-digest, equality/mismatch refusal, or digest_verified proof. Its branch lacks a current exact root/grant. Sibling admin branch 6bee12d78 diverges from the canonical bootstrap, and local branch suffixes may not match packet branch identity.

**Recommendation:** Preserve raw-byte identity; do not silently LF/CRLF-normalize (that would change the frozen byte identity). Add expected digest comparison and fail-closed mismatch/invalid-input tests in a *separately authorized* path-precise B17 successor. Synthetic readiness is NOT real model benchmarking or a winner.

## Boost 08 — Workspace verifier failures

**GH-VERIFIED on main verifier:** It unconditionally checks local branch == main, requires a physically present ignored prototypes/google-video-analyzer/.env.local, checks reference pack sources, and uses an unanchored sk- secret regex. These checks can create misleading failures on isolated clean worktrees.

**BOOST-REPORTED:** Clean main has three failures (reference pack, absent env.local, sk- audit JSON match); clean candidate branches add branch check; dirty primary checkout has different staged-index source findings. The sk- audit match reportedly arises from an ordinary task-packet filename. That contextual assessment is not a global security clearance. Never print actual secrets or suppress an unresolved match.

**Recommendation:** Dedicated verifier-maintenance task AFTER Root-H policy reconciliation. Preserve true security boundaries; distinguish genuinely unavailable offline reference inputs from integrity mismatch without pretending a missing integrity input passed. Keep physical secrets optional, enforce ignored/untracked status. Do not silently waive failures or unstage/delete the owner's files. No worktree prune/branch cleanup without specific authorization.

## Cross-report conflicts and anti-patterns

1. Boost 02 suggested a simplistic git diff base..HEAD shell loop; it misses index/working-tree/untracked paths and breaks hostile filenames. Require an explicit threat model and NUL-safe diff/status.
2. Boost 05 proposed a large selective harvest and broad src/gate2/** grant. This would reintroduce multi-owner/scope ambiguity. Use exact relevant paths and independent acceptance.
3. Boost 08 called the historical scanner finding “zero risk”; that overstates evidence. Redact and independently inspect before disposition.
4. Boost 03 described the amendment failure as wholly unresolved; PR #128 already fixes the obvious stale count expectation. Do not duplicate.
5. A positive current-write-root label is just an identity-resolution result; it is not proof that both file paths are prospectively write-authorized.
6. PR #128's dependency_authorized(...) solves a *different* problem (inherited file dependency presence); do not confuse it with current mutation authorization.
7. User Mac-only records and recovered patches are not remotely verifiable here. Record as BOOST-REPORTED and require Codex local readback.

## Sources / authoritative pointers

- Frozen Root-H: https://github.com/Centaurioun/video-intelligence-pipeline/blob/17edacbe64983ae284f09a8386377200bf538ec3/docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md
- Source resolver main: https://github.com/Centaurioun/video-intelligence-pipeline/blob/17edacbe64983ae284f09a8386377200bf538ec3/scripts/verify-workspace.sh
- Root-H PR #128 candidate: https://github.com/Centaurioun/video-intelligence-pipeline/pull/128
- F02 correction: https://github.com/Centaurioun/video-intelligence-pipeline/pull/84
- F02 regressed composite: https://github.com/Centaurioun/video-intelligence-pipeline/pull/122
- Gate3 preservation: https://github.com/Centaurioun/video-intelligence-pipeline/pull/121
- Gate1 synthetic harness: https://github.com/Centaurioun/video-intelligence-pipeline/pull/127
- Gate1 published B17 validator: https://github.com/Centaurioun/video-intelligence-pipeline/tree/e1475b488c988aa991f33c75559bfb5c7d7021ed/src/gate1
- Project authority: https://github.com/Centaurioun/video-intelligence-pipeline/blob/17edacbe64983ae284f09a8386377200bf538ec3/AGENTS.md

**Nothing in this research handoff grants implementation authority, amends the frozen specification, changes an Owner acceptance state, or establishes a product completion percentage.**
