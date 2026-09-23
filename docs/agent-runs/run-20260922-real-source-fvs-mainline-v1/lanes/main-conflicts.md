# Mainline conflict and reconciliation memo

## Compact handoff

```text
STATUS=COMPLETE
LANE=main-conflicts
BASE=aed09ca6404c20609d6d14bd11e46e8392254fb9
CURRENT_MAIN=origin/main@aed09ca6404c20609d6d14bd11e46e8392254fb9
CANDIDATE=origin/remediation/real-preview-autonomous-v1@29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504
MERGE_BASE=e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
VERDICT=INTEGRATION_SAFE_WITH_THREE_DOCUMENT_CONFLICTS
BLOCKERS=none for review-only comparison; manual reconciliation required before integration
```

## Ref and divergence verification

Fresh `git fetch --prune origin` confirmed the expected refs:

- `origin/main` = `aed09ca6404c20609d6d14bd11e46e8392254fb9`;
- `origin/remediation/real-preview-autonomous-v1` =
  `29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504`;
- merge base = `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`;
- symmetric divergence (`git rev-list --left-right --count`) = `11 264`,
  meaning current main is behind the candidate by 11 commits and the candidate
  is ahead by 264 commits.

The expected policy commit `5565e14e091d7937a3cf46137586390c3b1c4ca9` and the
candidate tip are descendants of the remediation branch, not of current main.
The expected diagnostic portfolio ref was not needed to determine path
conflicts; it remains a separate evidence source and must not be promoted as
implementation merely because it is reachable.

## Current-main-only accepted work to preserve

The 11 current-main-only commits are documentation/process work, not competing
FVS implementation. They must remain in the integrated tree:

```text
071fe737 docs: adopt remote durability and torrent orchestration
4bbc8e7b docs: sync active execution branches at goal boundaries
483aa673 docs: make milestone torrent execution the default
2c54083e docs: reconcile functional vertical slice completion
6af60e00 docs: refresh handoff for functional vertical slice
049ccbae docs: update next plan after FVS functional milestone
d993607f docs: bind handoff header to FVS reconciliation
ec2a223c docs: point next-plan header at FVS reconciliation
fb3b7a8d docs: reconcile local semantic real-pilot completion
1ccf9190 docs: advance handoff after real semantic pilot
aed09ca6 docs: set next milestone after real semantic pilot
```

Their unique paths are:

- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`;
- `docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md`;
- `docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md`;
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`.

They also modify `AGENTS.md`,
`docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`,
and `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`; those three are
the only path overlaps with the candidate. No current-main-only source, schema,
fixture, or test implementation is overwritten by the candidate path set.

## Conflict surface

`git merge-tree <merge-base> origin/main candidate` reports exactly three
document conflicts:

1. `AGENTS.md` — both sides add item 44 after the common item 43. Current main's
   items 44–50 are the newer owner-approved remote-durability/torrent policy.
   The candidate's item 44 is the shorter bounded autonomous-remediation rule
   from policy commit `5565e14`. Preserve main items 44–50 and add the
   candidate's remediation rule as a new, non-duplicating item (or fold its
   substance into the existing policy reference); do not replace items 44–50.
2. `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
   — both sides add the same new file from the common base. Current main has
   the 293-line remote-durability protocol. The candidate has the same base
   protocol plus the 34-line `## 10A. Bounded Autonomous Failure-Remediation
   Loop` section. Retain the current-main protocol verbatim and append/merge
   section 10A from policy commit `5565e14`; do not select the candidate file
   wholesale if doing so drops current-main's later sections/wording.
3. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` — both sides update
   the next-plan document from the common base. Preserve current main's
   2026-09-21 FVS/real-pilot overlay and append the candidate's 11-line
   bounded-remediation paragraph under `## 4. Durable Goal Semantics` (or an
   equivalent clearly scoped location). Do not take the candidate version
   wholesale, since it predates current main's refreshed handoff and next
   milestone state.

There are no source/test/schema conflicts in the three-way comparison. The
candidate's 322 changed paths are otherwise additive: 193 run/evidence docs,
45 FVS tests, 32 Gate-3 source files, 20 `src/vip_fvs` files, 20 persistent
index files/tests, four FVS schemas, two Gate-0 files, and one Gate-3 test.

## Safe integration mechanics

Do not merge the 264-commit candidate blindly and do not reset/rebase current
main. Use the fresh main-based integration branch as the sole writer. The
lowest-risk sequence is:

1. retain current main as the base and preserve its six unique current-main
   paths;
2. bring over the candidate's accepted implementation/evidence path union
   (the additive source, tests, schemas, fixtures, and relevant run records),
   either by cherry-picking the candidate range with the three document
   conflicts resolved immediately or by applying an explicit path allowlist
   from the candidate tree;
3. resolve the three documents using the rules above, with current-main as
   the authority for existing sections and candidate policy commit
   `5565e14...` as the source for the bounded-remediation additions;
4. run static path/provenance/secret checks before accepting any candidate
   run record; reject generated media, caches, credentials, model weights,
   and any experimental/rejected lane paths not explicitly in the approved
   milestone surface;
5. verify the implementation and tests from the resulting tree, then record
   the final path disposition in the main integration ledger.

For an all-history replay, `git cherry-pick <merge-base>..29d79d0c5...` is
expected to stop only at the three document paths. A path-union assembly is
preferable when the integration controller has already selected a narrower
verified milestone surface: it avoids promoting every historical diagnostic
or rejected lane memo while retaining the accepted implementation and its
provenance. In either case, no candidate commit should overwrite the
current-main handoff/audit documents.

## Evidence commands

```text
git fetch --prune origin
git rev-list --left-right --count origin/main...origin/remediation/real-preview-autonomous-v1
git merge-base origin/main origin/remediation/real-preview-autonomous-v1
git diff --name-only <merge-base>..origin/main
git diff --name-only <merge-base>..origin/remediation/real-preview-autonomous-v1
git merge-tree <merge-base> origin/main origin/remediation/real-preview-autonomous-v1
```

No files outside this memo were intentionally modified by this review lane.
