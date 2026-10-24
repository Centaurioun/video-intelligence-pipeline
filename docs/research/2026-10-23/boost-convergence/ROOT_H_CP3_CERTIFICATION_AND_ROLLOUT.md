# Root-H CP3 Certification and Safe Local Trust-Rollout Protocol

**Date:** 2026-10-23  
**Status:** REVIEW-READY CERTIFICATION INSTRUCTIONS — not an implementation authorization, final certification receipt, merge acceptance, or Gate promotion.  
**Scope:** candidate `c3ad024695338da120bbdd9afb5304b33a57e63a` and fixed bootstrap trust ref `68d72be4375608952c3a4e0da16ab27a73053b2c`. Neither is to be silently promoted to canonical main.  
**Owner direction:** proceed with the smallest safe next step after the reported CP3 publication, using an isolated local verification lane; preserve all existing work and authority.

## Baseline evidence and epistemic limits

**Independently verified via GitHub** at drafting:
- `main` `17edacbe64983ae284f09a8386377200bf538ec3`.
- bootstrap trust `68d72be4375608952c3a4e0da16ab27a73053b2c`; 41 slots, including `root-h-mutation-admission-20261023`.
- mutation branch `execution/root-h-mutation-admission-20261023-v1` at `c3ad024695338da120bbdd9afb5304b33a57e63a`, tree `546dcf947e0a5cd31abb335ed92a69ae89298c3f`.
- candidate diff from main: **exactly** `scripts/verify-workspace.sh` and `tests/scripts/test_verify_workspace_source_authorization.py`, additions 599/1336, deletions 14/10.
- new task packet `mutation_base_sha=17edacbe64983ae284f09a8386377200bf538ec3`, equal to its `implementation_base_sha` and `base_sha`; `root_base_sha` remains historical `d3b477db97541d7cd2775e7c42381eb4875de519`.
- No GitHub check runs returned for exact mutation candidate at inspection.
- The verifier still returns ordinary overall FAIL if any unrelated workspace condition fails.

**Reported by Codex, not independently rerun here:**
- 122 Root-H tests passed, exit 0; behavioral RED/GREEN evidence; independent static review APPROVE WITH LIMITS.
- Original local `refs/heads/execution/execution-portfolio-20260924-v1/bootstrap` had stale `27dc1d18252e3c38f2fe0b232f4095ea49d05695`, so workspace verifier did not recognize the new root.
- Local dirty primary checkout, recovery assets and other worktrees were unchanged.

**Do not conflate:** remote publication, local active trust, positive two-path `current_authorized` for *scripts/tests*, source-mutation gate PASS for *src*, full workspace verifier PASS, and canonical adoption are separate predicates.

## Static compatibility findings requiring dynamic qualification

1. **New task schema is narrow.** The new `_validate_mutation_packet()` requires `mutation_base_schema=root-h-mutation-base.v1`, an exact schema path, identity-locked immutable fields, selected base and an active positive owner chain. Historical packets generally lack these fields. A legacy resolved writer branch may therefore receive mutation gate FAIL even if it changed no `src/` paths. This is fail-closed by construction but its operational compatibility must be established.
2. **Date and policy are fixed in code.** Candidate requires `selection.selected_at == "2026-10-23"` and policy `VERIFIED_CANONICAL_MAIN_ONLY_NO_UNACCEPTED_PR`. The new authority schema also pins the date. This can be correct for *the current task*, but it cannot be assumed sufficient for future tasks created on other dates or with duly admitted dependency bases.
3. **No-root behavior is distinct.** `source_mutation_authorization()` compares against local `refs/remotes/origin/main` when no active root exists; if that base is absent, not an ancestor or source mutations are found, it fails closed. If clean/read-only, it emits `NONE_NO_MUTATIONS_OBSERVED` rather than pretending write authority exists. Test historical branches on both sides of this logic; never turn failure into an automatic grant.
4. **Ignored files are inventoried.** `git ls-files --others --ignored --exclude-standard -z -- src/` is included in the mutation inventory. Even if a path is positively mutation-authorized, an ignored/untracked `src/` path can still be `SOURCE-AUTH UNAUTHORIZED`. Overall PASS requires all applicable checks.
5. **Only `src/` mutations are covered by the new gate.** `scripts/`, `tests/`, `schemas/` writes still require separate exact task-packet/exclusive-owner authorization; do not claim full-repo mutation enforcement from a positive source-only result.

## Milestone C0 — Preserve and pin identity (read-only)

- Reverify canonical main, trust ref, mutation candidate, PR #128 and PR #129; record SHA/tree/blob IDs.
- On Mac, inspect ALL existing worktree associations for the fixed bootstrap branch and any administrative writer. `git worktree list --porcelain`; inspect local and remote tracking references with `git show-ref` / `git for-each-ref`. Do not alter primary dirty checkout or other worktrees.
- Record whether the exact remote `68d72be4...` trust object is locally present, whether local `refs/heads/...bootstrap` is stale, and whether it is checked out anywhere or contains unpublished local commits/dirty changes.
- The Root-H embedded code resolves a fixed local canonical ref through `git rev-parse`; merely fetching another remote-tracking ref is not proof that the fixed ref used by the verifier now points to the new trust commit.
- **STOP** and report conflicts if remote/local trust diverges or a writer owns the checked-out branch.

## Milestone C1 — Serialized, non-destructive local trust synchronization

**Only if** the administrative owner and current trust process explicitly permit synchronization:

- Fetch the named remote bootstrap branch without `--prune` or force. Verify fetched object SHA exactly matches the current remote commit.
- Validate local→remote ancestry (fast-forward), full administrative chain, existing unpublished refs, branch ownership, worktree status and no concurrent admin writer.
- Use the repo-approved, serialized admin mechanism to advance the **correct fixed local ref** to the exact remote trust commit, with compare-and-swap/expected-old SHA, never force and never substitute `origin/main` or a caller-provided authority path. If the fixed branch is checked out, do not bypass Git checkout safety with blind `git update-ref`: hand off to the authorized admin owner using a safe worktree-compatible procedure.
- Re-read both the fixed local ref and all relevant objects. Check `resolve_admin()` now returns `68d72be4...`.
- This sync is an *administrative rollout*, not a new grant, trust rewrite, product code write, or permission for all future roots.
- If none of the safe approved sync mechanisms is available, report `LOCAL_TRUST_SYNC_BLOCKED`; do not fake it by editing verifier constants, changing local environment injections, hard-resetting, force-fetching or destroying worktrees.

## Milestone C2 — Mutation gate certification matrix (synthetic only)

Execute in isolated disposable Git fixtures or safely isolated clean verifier worktree. Do not run on the 222/361-entry dirty primary checkout.

| Case | Expected mutation admission | Other preserved outcome |
| --- | --- | --- |
| New exact active root with complete packet, no source edits | PASS, zero changed paths | Doesn't imply authority for unrelated files |
| Same root, exact granted historical source edit | PASS for mutation | SOURCE-AUTH remains AUTHORIZED_HISTORICAL |
| Historical source edited on branch without prospective write grant | FAIL | Historical presence must NOT imply write authority |
| Resolved legacy root, missing new mutation-base schema | Fail closed; qualify expected read-only effect | No grandfathered write authority |
| Branch with no resolved root, no source edits and valid canonical comparison | PASS with NONE_NO_MUTATIONS_OBSERVED | No active write authority |
| No-root branch with committed/staged/unstaged source edits | FAIL | Wrong-root/write denial |
| Valid new root with wrong goal, packet, branch or positive witness | FAIL | Historical classification unchanged |
| Missing/non-ancestor base, wrong tree or stale local origin/main object | FAIL | No fallback base |
| Transferred-away source path or explicit hard denial | FAIL | Existing Root-H transfer behavior respected |
| Ignored or untracked source | In inventory, authorize only if exact current grant | Independent SOURCE-AUTH may still FAIL for untracked |
| Rename/delete, hostile UTF-8 filename, invalid-byte filename, malformed Git -z output | Enumerate or reject fail closed | No silent skip or path alias |
| Only tests/schemas/scripts edited | No changed `src/` paths | Source gate PASS never grants these paths |
| Separate valid prospective successor dated after 2026-10-23 | Must be supported by an approved general policy or explicitly report BLOCKED | No forged 2026-10-23 date |
| Authorized successor with an approved non-main dependency base | Must be supported by an approved policy or explicitly report BLOCKED | No automatic blanket base support |

Exact commands (adjust only for verified local Python environment):
- `PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider tests/scripts/test_verify_workspace_source_authorization.py`
- `git diff --check`
- `bash scripts/verify-workspace.sh` (record actual exit code and distinct failure families).
- Individual scenario tests: add in **disposable external fixtures only** if current suite lacks coverage; no persistent repo source/test edits absent a separate exact write grant.

Retest in **two authority contexts** where feasible:
1. fresh local fixed trust that resolves the mutation root and its exact packet;
2. a preexisting legitimate legacy root that has not been silently migrated to the new packet schema.

**Do not compare results from differing local admin refs as if they test the same candidate.**

## Milestone C3 — Deployment/compatibility judgment

Return **one** result with detailed subpredicates:
- `CERTIFIED_SCOPED`: positive new-root exact path tests, full adversarial matrix, backward-compatibility policy explicitly adjudicated, verified trust sync and no blocker in the approved scoped contract. Workspace unrelated failures are stated, not hidden.
- `CANDIDATE_VALID_BUT_ROLLOUT_BLOCKED`: code's scoped tests pass but local fixed trust cannot safely be synchronized or cross-root behavior has unresolved expected outcomes.
- `DESIGN_OR_IMPLEMENTATION_REPAIR_REQUIRED`: schema/date/base handling prevents a legitimate new task or a fail-closed invariance test fails. Create a bounded successor design/test task **only after** source authorization.
- `NOT_VERIFIED`: missing reproducible evidence.

If the chosen fixed-date schema/policy intentionally binds just this one exact candidate, that can be certified *as a single task*. It must NOT be labeled reusable for F02/Gate3/B17. If a general policy is desired, derive a schema-versioned prospective rule, without loosening the current task's immutable proof or overwriting the earlier evidence.

## Milestone C4 — Next authorized tasks

Only after C0–C3:
1. Define distinct prospective successor grants for F02's two exact paths, Gate2 PR #128 schema/runtime repairs' exact paths, Gate3 CTTS two-path successor, and Gate1 B17 digest path(s). Grants must have their own root/goal/branch/immutable base/writer/witness, never inherit the Root-H verifier pair automatically.
2. Work may overlap only for independent path owners and after positive current-write authority. Do not merge PRs or promote Gates through certification.
3. Keep Gemini/Jules optional PRs #99–#120 untouched.

## Six-cycle iterative refinement at the end

(1) accuracy and SHA-labeled evidence; (2) scenario coverage; (3) authority/frozen-contract invariants; (4) no redundant work; (5) adversarial safety, non-destructive trust sync and fresh test receipts; (6) actionable Git-backed next-session handoff.

**Stop conditions:** trust mismatch, dirty checked-out admin branch, any required force/cleanup, unvalidated root/packet, security negative regression, invalid base, multiple writer collision, or missing explicit source/admin authority. Clearly distinguish `GH-VERIFIED`, `LOCALLY_VERIFIED`, `REPORTED`, `NOT_OBSERVED`, and `BLOCKED`. No overall product completion percentage.

## Normalization note (2026-10-24) — point-in-time certification only

Historical note appended during documentation normalization. Every certification instruction above is preserved unchanged; this note records later-observed drift and requires re-freeze before execution.

- **Trust chronology (R2 F3):** The administrative bootstrap chain observed after this document was written is `27dc1d18 → 68d72be → ae048af → 621385b4` on branch `execution/execution-portfolio-20260924-v1/bootstrap` (not on `main`). This document targets `68d72be`; the live tip observed 2026-10-24 is `621385b48d55e3dde9e5d823d7fdb07afffdd8c1`. Literal execution of Milestone C1 would therefore advance toward an ancestor of the live tip and must not be treated as current fixed trust.
- **Candidate drift (R2 F3):** The certification candidate `c3ad024` is two commits behind PR #130 head `a7f7236705835a0477cc03c355ba5f839c23be57` (observed 2026-10-24). Certification of `c3ad024` does not certify `a7f7236`, and neither transfers to PR #131 or PR #132, which are sibling branches from `17edacbe`.
- **Disposition:** CP3 requires re-freeze against the current candidate and current trust tip before use. This note does not authorize that re-freeze; the decision remains Owner-reserved (R2 §13.5). The original instructions are retained because they remain valid for the point in time recorded above.
