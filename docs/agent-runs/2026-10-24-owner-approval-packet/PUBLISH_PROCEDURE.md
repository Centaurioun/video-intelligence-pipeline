# Publish Procedure — Root-H Final Implementation Authority

This document is for the Owner. It states the exact, ordered, verifiable steps. Do not substitute force pushes,
rebases, or local ref rewriting at any step.

## Step 0 — Preconditions

```bash
gh auth status
git fetch --prune origin
git rev-parse origin/main                                    # expect 17edacbe64983ae284f09a8386377200bf538ec3
git rev-parse 621385b48d55e3dde9e5d823d7fdb07afffdd8c1      # expected bootstrap parent of this packet
git ls-remote origin refs/heads/execution/execution-portfolio-20260924-v1/bootstrap
                                                             # record BEFORE sha (expected 621385b48d55e3dde9e5d823d7fdb07afffdd8c1)
```

## Step 1 — Review the two administrative records

```bash
# CORRECT base is the ADMINISTRATIVE ref, not main; the bootstrap branch diverged from
# main at b54f6e2d, so `origin/main..HEAD` also reports the whole divergence and is misleading.
git diff 621385b48d55e3dde9e5d823d7fdb07afffdd8c1..HEAD -- .orchestration
# expect: 7 files, 0 deletions (6 additions + an additive-only manifest.json edit)
```

Confirm:
- exactly one new `root_slot`, one new trust-index observation pin, one new top-level key;
- `exclusive_write_paths_or_domains` is exactly the two Root-H paths;
- `owner_authorization_ref` resolves to the expansion record in the same commit;
- `manifest.root_h_mutation_base_v2.observations` contains the new pin with the same `record_blob_sha` as the
  observation file in this commit.

## Step 2 — Check the record digests before merging

```bash
git hash-object .orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-expansion-root-h-authorized-final-20261024-v1.json
git hash-object .orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-h-mutation-base-observation-root-h-authorized-final-20261024-v1.json
git hash-object .orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20261024-root-h-authorized-final/task-packet.json
```

These three values must equal the ones recorded in `OWNER_APPROVAL_PACKET.md` §2 and in
`manifest.root_h_authorized_final_20261024`.

## Step 3 — Merge (non-force only)

Merge this PR into `execution/execution-portfolio-20260924-v1/bootstrap`. A normal merge commit or fast-forward is
acceptable; **never force push**. The integrity ruleset (`protect-portfolio-trust-integrity`: deletion +
non-fast-forward) must stay ACTIVE throughout.

## Step 4 — Independent remote readback

```bash
git fetch origin
git ls-remote origin refs/heads/execution/execution-portfolio-20260924-v1/bootstrap   # record AFTER sha
ADMIN=<after-sha>
git cat-file blob $ADMIN:.orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json \
  | python3 -c "import json,sys; m=json.load(sys.stdin); print(len(m['root_slots'])); print(m['root_h_authorized_final_20261024'])"
git cat-file blob $ADMIN:.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-expansion-root-h-authorized-final-20261024-v1.json \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['roots'][0]['root_id'], d['roots'][0]['exact_write_paths'])"
```

Expected: `root_slots` count 45, root_id `root-h-authorized-final-20261024`, and exactly the two Root-H paths.

## Step 5 — Prove the grant resolves on the implementation branch

```bash
cd <video-intelligence-pipeline checkout>
git fetch origin
git switch --detach origin/implementation/deepseek-root-h-authorized-final-20261024
bash scripts/verify-workspace.sh 2>&1 | grep -E 'SOURCE-AUTH (current-root-identity|current-write-root|unauthorized-count)'
```

Expected after a real merge:
- `SOURCE-AUTH current-root-identity=RESOLVED:root-h-authorized-final-20261024`
- `SOURCE-AUTH current-write-root=root-h-authorized-final-20261024`

Before the merge the same command reports `NOT_OBSERVED` / `NONE`, which is the correct pre-admission state and is
recorded in the Goal's evidence log.

If the branch's `src/**` content is unchanged from `17edacbe`, `unauthorized-count=0` is expected; the two granted
paths are outside `src/**` and are process-scoped by the task packet.

## Step 6 — Re-enable the bootstrap ruleset immediately

The ruleset `protect-portfolio-trust-bootstrap` (id `25754313`) is currently **DISABLED**. Re-enable it as soon as
Step 4 passes:

```bash
gh api -X PUT repos/Centaurioun/video-intelligence-pipeline/rulesets/25754313 \
  -f enforcement=active
gh api repos/Centaurioun/video-intelligence-pipeline/rulesets/25754313 --jq '.enforcement,.rules'
```

Expected: `active`, with the original `update` restriction and bypass actor `Integration 5447523` preserved. Do not
modify the ruleset's rule body beyond the enforcement field.

## Step 7 — Integrate the implementation

Only after Steps 4–6: review and merge PR #143 in the documented order
(`main` ← `9715d57f` (PR #131) ← PR #143), or close it in favour of an equivalent Owner-authored change.

## What NOT to do

- Do not push the packet directly with a local `git update-ref` of the canonical ref.
- Do not treat a passing `SOURCE-AUTH` run produced against a locally rewritten ref as evidence of authority.
- Do not merge PR #143 before Step 3 is complete.
- Do not leave `protect-portfolio-trust-bootstrap` disabled after the merge.
