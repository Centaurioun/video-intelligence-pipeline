# Canonical adoption and branch-preservation audit — 2026-10-08

**Status: REVIEW DRAFT; NO MERGE OR DELETION AUTHORITY.**

This is an exact-head inventory and a risk-ranked, staged adoption/retirement plan. It is not an independently verified branch recovery archive. The machine-readable companion is `docs/audits/2026-10-08-branch-head-inventory.json`.

## Verified orientation

- Product integration PR: **#57**, draft, head `execution/h3-g02-integration-gen3-20261008@e956722a0fc2109eb4651ce728e919e691162511`, tree `2996b4cca1164ba7b145145dbfe0b908a1010f82`.
- Target canonical main at inventory: `1bdf57b423ae84034184b8c4d2c441616c78301f`, protected; PR #57 is 17 commits ahead, 0 behind, 97 changed files.
- G02 and G03 were accepted for **current authorized local-first scope**, not real-media/provider/model/production operation or Gate promotion.
- The pre-existing `archive/history/branch-preservation-v1` tag and `.orchestration/maintenance/branch-hygiene-cleanup-v1/preservation-recovery.json` cover *historical* heads, not the current 2026-10-08 branch population.
- The inventory listed 674 branches immediately after creating this audit branch, with 664 distinct observed HEAD SHAs. That paginated listing was not an atomic transaction; the audit branch's head changed on publication. Fresh per-ref revalidation is mandatory.

## Four gated phases

### A. Product integration review — in progress

1. Keep **PR #57 DRAFT** until an independent fresh reviewer validates the exact diff, test receipts, source/temporal authority, branch-protection rules, added Stage-B signing script, excluded scope, and other changes.
2. The prior terminal verification reports 594 VIP-FVS + 477 Gate-0 + 120 Gate-1 + 99 Gate-2 = **1,290 passed**, eight independent lanes, and no blocking findings on the exact candidate. This does not mean that GitHub-hosted CI ran; no such CI/status was observed when PR #57 was opened.
3. The full workspace verifier recorded **separate baseline checkout, reference-pack and prototype .env.local failures**, while the G02 exact source-authority verification passed with zero unauthorized paths. Do not waive or falsely convert these unrelated findings to PASS.
4. Before merge, re-fetch `main`, PR head SHA/tree, mergeability, checks and required reviews. Protected-main merge is a **separate owner decision**; no automatic promotion on test success.

### B. Decision and current-state archival — required before bulk branch deletion

1. Reconcile `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` on canonical main after actual adoption, with source-qualified terminal G01/G02/G03 refs, PR metadata, remaining Gate boundaries and known caveats.
2. Independently reconcile authoritative `.orchestration/remaining-work/atlas/atlas.json` against `atlas/progress.json`: the terminal Atlas marks all 33 H3 tasks VERIFIED, but `progress.json` still states 99% build / 97% verification and a stale G02-blocked note. Do not blindly flip H0/H1/H2 state: derive roll-ups under the existing schema and verification rules.
3. Preserve canonical old rejected-alternatives record `docs/superpowers/specs/2026-09-23-execution-portfolio-rejected-alternatives.md`.
4. Audit branch-unique decision, rejected-alternative, benchmarking, design, review, and handoff records, including `docs/event-driven-portfolio-orchestration-20261007` (separate draft PR #56), `handoff/chatgpt-continuation-20260925-v2`, and `design/h3-e03-lineage-successor-20261006-g03`. Only independently accepted current decisions belong in current-state docs; preserve rejected ideas as explicitly historical with rationale/reconsideration triggers. Never indiscriminately merge divergent controller or admin branches.
5. Preserve the terminal Portfolio control-plane refs, G03 review/verification evidence, and accepted-root lineage by SHA even if their textual summary is put on main. A migration plan must distinguish authority from historical evidence.

### C. Verified object-reachable recovery archive — REQUIRED BEFORE ANY REMOTE DELETION

1. Fresh-fetch every current branch. Freeze a second exact HEAD inventory after phase B; include branch, complete commit SHA, tree SHA, advertised refs, last-commit identity, user-supplied historical significance, and PR/worktree/owner dependencies. Hash and independently review the manifest.
2. Preserve **all unique heads not already covered** by validated permanent Git refs in a new immutable, recoverable archival lineage. Ensure per-branch ancestor/reachability proof from an actual durable ref (tag/branch), not merely a SHA written to a JSON document. Avoid rewriting old recovery evidence. Use a dedicated non-production Git bundle backup and test restoration where feasible.
3. Verify the old tag `archive/history/branch-preservation-v1` still resolves and the historical ledger's recorded heads really are reachable by the old preservation root before depending on that claim.
4. Verify archive survives a fresh clone/fetch, yields the expected head/tree for each branch, and does not require reflogs, GitHub's transient hidden PR refs, or dangling objects. No claim of recoverability may rely on an unverified Git object.
5. Investigate local-only or dirty worktrees and unpublished changes separately. Remote commit preservation alone does **not** preserve uncommitted bytes.
6. Revalidate any changed HEAD between the inventory and each deletion attempt. If drift, lock failure, ref protection, review question, or unverified recoverability exists, **SKIP** deletion and report the exact blocker.

### D. Branch retirement — separate gated execution only after A/B/C

- **Keep unconditionally:** `main`, current PR heads, any branch serving as an operational authority trust root, active worktrees/writers, and all refs with unverified unique history.
- **Admin branch warning:** `scripts/verify-workspace.sh` resolves `execution/execution-portfolio-20260924-v1/bootstrap` as its canonical source-authority trust ref. Deleting this branch without an explicitly approved and implemented authority migration will cause source authorization to fail closed. Retain it.
- **Potential later retirement:** completed `verification/`, `review/`, `verify/`, `repair/`, disposable implementation branches and superseded design branches only after verified recovery and exact decision indexing. Prefix is *not* proof of deletion eligibility.
- **Separate review:** controller branches, `execution/` roots, planning/design branches with novel decisions, historical rejections, open PRs #1/#14/#56/#57, and any branch checked out by a local worktree.
- Publish a proposed deletion manifest with exact branch name, frozen HEAD, covering permanent ref, independently verified reachability witness, acceptance state, linked PR, local-worktree disposition, reviewer sign-off, and a rollback recipe.
- Delete via bounded small batches, with fresh ref checks and explicit owner approval of the reviewed deletion manifest. Keep `main` protected and never use hard reset, `git clean`, force-push, reflog expiration, object pruning, or blanket worktree destruction.

## Separate scientific/operational scope boundaries

All exact edit decisions still require source-native PTS/timebase. Model/provider timestamps are candidate evidence only; nominal-FPS arithmetic is not exact VFR alignment. Protected archive/media operation, production export, broad-model/cloud work, real audio/visual QC, benchmark winner selection, Gate promotion and Gate-2 real scale evidence are excluded, NOT_OBSERVED and/or NOT_AUTHORIZED as documented in terminal G03.

## Acceptance statement

Only phase A's **draft product PR** and phase B's **audit inventory and plan** have been initiated by this document. Neither the product merge, complete decision migration, durable object-reachable preservation, nor any branch deletion is claimed. The exact next safe action is independent PR #57 review and a separate owner merge decision; parallel read-only history triage may proceed without deleting refs.
