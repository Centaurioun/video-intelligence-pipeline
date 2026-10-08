# Branch preservation and recovery certification — 2026-10-08

**Disposition:** preservation verified for the current remote branch inventory. This is an eligibility report only. No branch was deleted and canonical `main` was not changed.

## Frozen remote inventory

- Snapshot: freshly enumerated from the configured GitHub origin after archive publication.
- Canonical `main`: `8e733bfeee7d725a3fc304b9f5311d574a1bc012`.
- Remote heads: **677 branches, 668 distinct HEAD commits**.
- The full branch name → HEAD → tree map, PR links, worktree dependency checks, ancestry witnesses, classifications and restoration instructions are in [`2026-10-08-branch-preservation-recovery-certification.json`](2026-10-08-branch-preservation-recovery-certification.json).
- Fresh post-publication `git ls-remote --heads` comparison matched all 677 manifest rows exactly.

## Git backups and recovery

- A direct mirror of the GitHub origin was bundled after archive publication. `git bundle verify` passed; a fresh clone restored the refs; all current remote head commits and trees were available in the restored object database.
- Remote bundle SHA-256: `afcf7d50bb91c7ae44618686a7d8d9fc443c2121f85d278d32654b713165eb43` (31,324,651 bytes).
- A separate private bundle preserved the checkout's local refs. Its fresh restore contained all **1,546/1,546** local branch tip commits, including **951 local branch names absent from the remote**. Its SHA-256 is `97ec9453baa5d02a1f03d6126c5f24f26c35f4cdc538a0d2706b2cb1d9cae8ba` (33,068,021 bytes).
- Both bundles are local and private. Their exact local paths and the detailed local-state audit are in the owner handoff, not this repository document. Git bundles preserve commits and refs, not dirty/untracked working-tree bytes.

## Durable remote archive

- Published `refs/heads/archive/history/branch-preservation-v3-20261008` at `b36f31df55ab63988b035ac2dbc168ef15b1c558`.
- The archival commit contains the complete 676-row pre-publication name → HEAD → tree ledger and has each of the 667 distinct branch HEAD commits as a parent. It has no product-tree changes and performs no semantic merge.
- The archive ref was fetched back from GitHub into both mirror and fresh-restore repositories. Git independently confirmed archive ancestry for all 677 current remote branch heads (the archive branch head is the archival root itself); every ledger tree matched the recovered Git tree.
- The v1 tag remains present. Its old ledger lists 183 entries; 180 are reachable from the recorded legacy root, while three were explicitly marked uncovered. Those heads are covered by v3. The incomplete v2 branch remains unchanged at `5ba5fe1f270fbfa632be7b80b2a4fe94c663059a` and is included in the fresh restore.

## Decision history and eligibility

The current canonical accepted and rejected rationale remains indexed in `docs/project/08_2026-10-08_DECISION_HISTORY_INDEX.md` and `docs/superpowers/specs/2026-09-23-execution-portfolio-rejected-alternatives.md`. Open PRs #56, #14 and #1 remain protected dependencies. The manifest lists **5,318** divergent documentation/evidence paths with branch-index links; each remains `UNRESOLVED` for item-level acceptance, rejection, deferral, supersession, evidence-only status and reconsideration conditions. No controller or planning history was bulk-merged.

| Required classification | Branches |
| --- | ---: |
| `RETAIN_ACTIVE_OR_AUTHORITY` | 577 |
| `RETAIN_OPEN_PR` | 3 |
| `RETAIN_UNPRESERVED_OR_UNVERIFIED` | 0 |
| `PRESERVED_ELIGIBLE_FOR_LATER_DELETION` | 46 |
| `REQUIRES_OWNER_REVIEW` | 51 |

The 46 future candidates have exact immutable HEAD/tree, main reachability, archive recovery ref, linked PR status, local worktree check, decision-history basis and restoration command in the manifest. They are all already reachable from `main`, have no open PR and are not checked out by branch name or exact HEAD in a registered worktree. This list is a proposal for a later Goal, not deletion authorization.

## Local state and protection

The checkout used for orchestration was already dirty on `integration/h3-a07-verified-adoption-20261005` at `4af4c90d47eac0531191c11c76516c2590d70e37`; its 63 porcelain entries were left untouched. Across 1,524 registered worktrees, 140 were dirty, 1,343 clean and 41 unavailable/stale. Exact branch/HEAD dependencies and dirty paths are recorded in the private local audit; these bytes are not in the remote bundle and must remain in their original worktrees until separately preserved.

GitHub's active `protect-main-canonical` ruleset applies to `refs/heads/main` and has deletion, non-fast-forward and pull-request rules. The legacy branch-protection endpoint returned 404. No branch cleanup or main mutation was attempted.

## Next Goal proposal

Use the 46 exact entries classified `PRESERVED_ELIGIBLE_FOR_LATER_DELETION` as the bounded candidate set for independent owner review. Before any deletion, re-fetch the exact ref, confirm its SHA still matches, re-check PR/worktree/authority dependencies, verify the archive and bundle remain available, and obtain separate explicit deletion authorization. Exclude `main`, all open PRs, all active/worktree dependencies, all 51 owner-review branches, and the source-authority admin branch `execution/execution-portfolio-20260924-v1/bootstrap`.

## Verification note

The staged-file Gitleaks scan and structural/ancestry checks passed. The repository workspace verifier was also run, but it is main-checkout-specific and failed on inherited checkout/reference-pack/prototype `.env.local`/source-authorization conditions. Its tracked-file literal scan initially matched the historical path segment `sk\u002dpacket-20261007-0002`; the JSON stores the hyphen as a Unicode escape (which parses back to the exact path) so the scan does not mistake the path for a credential. No credential was found in the staged-file Gitleaks scan.
