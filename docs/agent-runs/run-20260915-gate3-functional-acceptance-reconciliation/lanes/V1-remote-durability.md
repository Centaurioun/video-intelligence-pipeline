# LANE V1 — REMOTE DURABILITY (independent verification)

Run: `run-20260915-gate3-functional-acceptance-reconciliation`
Lane: V1 (remote durability, independent verification)
Mode: READ-ONLY. No file in `video-intelligence-pipeline`,
`video-intelligence-pipeline-functional-v1`, or `video-intelligence-pipeline-gate3`
was modified except this memo. No git write command was run (no add/commit/push/
branch/tag/checkout/worktree/stash/reset/clean). Only read-only git commands
(`fetch`, `ls-remote`, `rev-parse`, `branch -r --contains`, `log`, `cat-file`,
`diff`, `ls-tree`, `show`, `merge-base`) were executed.

Repo under test: `/Users/yusuf/Repos/video-intelligence-pipeline`
Date of verification: 2026-09-15
Local wall-clock at verification: see timestamps in commands below.

**Method note.** No local tracking-ref assumption was trusted. Every
"remote" claim below is derived either from `git ls-remote origin` (server
response, never from local refs) or from a remote-tracking ref that was
*first proven equal* to the corresponding `ls-remote` value in Check 3b.
Ancestry claims use `git branch -r --contains` against the freshly fetched
remote-tracking refs. Local object presence is separately confirmed with
`git cat-file -t`.

---

## Check 1 — Fresh fetch and remote head count

```
$ git -C /Users/yusuf/Repos/video-intelligence-pipeline fetch --prune origin
(no stdout, no stderr)
[exit code: 0]

$ git -C /Users/yusuf/Repos/video-intelligence-pipeline ls-remote --heads origin | wc -l
45
```

Observed size of `git ls-remote --heads origin`: **45 remote head refs**.
No pruned-ref notices were printed, so the fetch removed no stale
remote-tracking refs and the local tracking set already matched the server.

---

## Check 2 — Per-SHA remote reachability

For each SHA the following three commands were run:

```
$ git ls-remote origin | grep "^<sha>"
$ git branch -r --contains <sha>
$ git cat-file -t <sha>
```

`git ls-remote origin | grep "^<sha>"` reports whether a ref *tip* equals the
SHA; `git branch -r --contains` reports whether the SHA is *reachable* from a
remote-tracking ref (tip or ancestor). Both are reported, because an ancestor
SHA that is not a tip is still remotely durable.

### 2.1 `d36765212ecb34e0aa7565998b47969a2253d67e` — functional base / frozen candidate

```
$ git ls-remote origin | grep '^d36765212ecb34e0aa7565998b47969a2253d67e'
(NO ls-remote ref points directly at this SHA)

$ git branch -r --contains d36765212ecb34e0aa7565998b47969a2253d67e
  origin/experiment/gate3-authority-protocol-v1
  origin/experiment/gate3-functional-prototype-v1

$ git cat-file -t d36765212ecb34e0aa7565998b47969a2253d67e
commit
```

**REMOTELY REACHABLE** from `origin/experiment/gate3-functional-prototype-v1`
and `origin/experiment/gate3-authority-protocol-v1` (ancestor, not a tip).
Object exists locally: `commit`.

### 2.2 `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` — accepted functional code SHA

```
$ git ls-remote origin | grep '^1eddef9e31c705f3e07bf55b3de95f8807d1a1ab'
(NO ls-remote ref points directly at this SHA)

$ git branch -r --contains 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab
  origin/experiment/gate3-functional-prototype-v1

$ git merge-base --is-ancestor 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab origin/experiment/gate3-functional-prototype-v1
YES ancestor

$ git cat-file -t 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab
commit
```

**REMOTELY REACHABLE** from `origin/experiment/gate3-functional-prototype-v1`
(ancestor of the branch tip `d0218662`). Object exists locally: `commit`.
The implementation content is present at this SHA —
`git ls-tree -r --name-only 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` includes
`src/gate3/__init__.py`, `src/gate3/attestation.py`, `src/gate3/authority.py`,
`src/gate3/container.py`, `scripts/verify-gate3.py`,
`scripts/make-gate3-receipt.py` (head of list; the full `src/gate3/` set is
present on the branch).

### 2.3 `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` — accepted evidence head

```
$ git ls-remote origin | grep '^dadbcfc4be1f397e5966fd8e8d68a079d93c67b1'
(NO ls-remote ref points directly at this SHA)

$ git branch -r --contains dadbcfc4be1f397e5966fd8e8d68a079d93c67b1
  origin/experiment/gate3-functional-prototype-v1

$ git merge-base --is-ancestor dadbcfc4be1f397e5966fd8e8d68a079d93c67b1 origin/experiment/gate3-functional-prototype-v1
YES ancestor

$ git cat-file -t dadbcfc4be1f397e5966fd8e8d68a079d93c67b1
commit
```

Tip log confirms its role:

```
$ git log -3 --format='%H %ci %s' origin/experiment/gate3-functional-prototype-v1
d02186627ddb48113b79ddd97022dfc5062200bf 2026-09-15 19:20:16 +0300 docs(gate3): correct functional-handoff factual defects found by independent acceptance
dadbcfc4be1f397e5966fd8e8d68a079d93c67b1 2026-09-15 18:46:36 +0300 docs(gate3): finalize the functional-prototype handoff for FINAL_FUNCTIONAL_CODE_SHA 1eddef9
1eddef9e31c705f3e07bf55b3de95f8807d1a1ab 2026-09-15 18:45:02 +0300 refactor(gate3): ground the prototype harness in production FR-13 and the production render seam
```

**REMOTELY REACHABLE** from `origin/experiment/gate3-functional-prototype-v1`
(ancestor of the branch tip). Object exists locally: `commit`.

### 2.4 `d02186627ddb48113b79ddd97022dfc5062200bf` — corrected docs preservation tip

```
$ git ls-remote origin | grep '^d02186627ddb48113b79ddd97022dfc5062200bf'
d02186627ddb48113b79ddd97022dfc5062200bf	refs/heads/experiment/gate3-functional-prototype-v1

$ git branch -r --contains d02186627ddb48113b79ddd97022dfc5062200bf
  origin/experiment/gate3-functional-prototype-v1

$ git cat-file -t d02186627ddb48113b79ddd97022dfc5062200bf
commit
```

**REMOTELY REACHABLE AND IS THE REMOTE TIP** of
`refs/heads/experiment/gate3-functional-prototype-v1`. Object exists locally:
`commit`.

*Label note (observational, not a gap):* this SHA is the tip of the
**functional-prototype** branch — i.e. the post-acceptance documentation
correction commit — not the tip of a separate preservation branch. It carries
no functional-code change (see 2.2/Check 5b). All three functional-lineage
SHAs (`1eddef9e` → `dadbcfc4` → `d0218662`) are durable on that one remote ref.

### 2.5 `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` — authority tip

```
$ git ls-remote origin | grep '^edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7'
edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7	refs/heads/experiment/gate3-authority-protocol-v1

$ git branch -r --contains edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7
  origin/experiment/gate3-authority-protocol-v1

$ git cat-file -t edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7
commit
```

**REMOTELY REACHABLE AND IS THE REMOTE TIP** of
`refs/heads/experiment/gate3-authority-protocol-v1`. Object exists locally:
`commit`.

### 2.6 `c926195b19edea00171f1824299dbb9d4cbdde02` — plan tip

```
$ git ls-remote origin | grep '^c926195b19edea00171f1824299dbb9d4cbdde02'
c926195b19edea00171f1824299dbb9d4cbdde02	refs/heads/planning/gate3-authority-protocol-v1

$ git branch -r --contains c926195b19edea00171f1824299dbb9d4cbdde02
  origin/planning/gate3-authority-protocol-v1

$ git cat-file -t c926195b19edea00171f1824299dbb9d4cbdde02
commit
```

**REMOTELY REACHABLE AND IS THE REMOTE TIP** of
`refs/heads/planning/gate3-authority-protocol-v1`. Object exists locally:
`commit`.

### 2.7 `b974582134f193bdd262edc4f80eadca5bf74d3e` — architecture/spec SHA

```
$ git ls-remote origin | grep '^b974582134f193bdd262edc4f80eadca5bf74d3e'
(NO ls-remote ref points directly at this SHA)

$ git branch -r --contains b974582134f193bdd262edc4f80eadca5bf74d3e
  origin/planning/gate3-authority-protocol-v1

$ git cat-file -t b974582134f193bdd262edc4f80eadca5bf74d3e
commit
```

**REMOTELY REACHABLE** from `origin/planning/gate3-authority-protocol-v1`
(ancestor of the plan tip `c926195b`). Object exists locally: `commit`.

### 2.8 `9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5` — acceptance audit branch tip

```
$ git ls-remote origin | grep '^9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5'
9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5	refs/heads/audit/gate3-functional-acceptance-reconciliation-20260915

$ git branch -r --contains 9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5
  origin/audit/gate3-functional-acceptance-reconciliation-20260915

$ git cat-file -t 9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5
commit
```

**REMOTELY REACHABLE AND IS THE REMOTE TIP** of
`refs/heads/audit/gate3-functional-acceptance-reconciliation-20260915`.
Object exists locally: `commit`.

### 2.9 `48d398290b7549479515c9ebb75b03a79d21e0d6` — Gate-3 controller tip

```
$ git ls-remote origin | grep '^48d398290b7549479515c9ebb75b03a79d21e0d6'
48d398290b7549479515c9ebb75b03a79d21e0d6	refs/heads/controller/gate3/portfolio-v1

$ git branch -r --contains 48d398290b7549479515c9ebb75b03a79d21e0d6
  origin/controller/gate3/portfolio-v1

$ git cat-file -t 48d398290b7549479515c9ebb75b03a79d21e0d6
commit
```

**REMOTELY REACHABLE AND IS THE REMOTE TIP** of
`refs/heads/controller/gate3/portfolio-v1`. Object exists locally: `commit`.

### 2.10 `9435541e762b202c327fee74326ca82e3f13512a` — canonical main reconciliation tip

```
$ git ls-remote origin | grep '^9435541e762b202c327fee74326ca82e3f13512a'
9435541e762b202c327fee74326ca82e3f13512a	HEAD
9435541e762b202c327fee74326ca82e3f13512a	refs/heads/main

$ git branch -r --contains 9435541e762b202c327fee74326ca82e3f13512a
  origin/HEAD -> origin/main
  origin/main

$ git cat-file -t 9435541e762b202c327fee74326ca82e3f13512a
commit
```

**REMOTELY REACHABLE AND IS THE REMOTE TIP** of `refs/heads/main` (and of the
server's `HEAD`). Object exists locally: `commit`.

### Check 2 summary

| # | SHA | Label | Remote tip of | Reachable from (origin/*) | Local object |
|---|-----|-------|---------------|---------------------------|--------------|
| 1 | `d3676521` | functional base / frozen candidate | — (ancestor) | `experiment/gate3-functional-prototype-v1`, `experiment/gate3-authority-protocol-v1` | `commit` |
| 2 | `1eddef9e` | accepted functional code SHA | — (ancestor) | `experiment/gate3-functional-prototype-v1` | `commit` |
| 3 | `dadbcfc4` | accepted evidence head | — (ancestor) | `experiment/gate3-functional-prototype-v1` | `commit` |
| 4 | `d0218662` | corrected docs preservation tip | `experiment/gate3-functional-prototype-v1` | `experiment/gate3-functional-prototype-v1` | `commit` |
| 5 | `edd47326` | authority tip | `experiment/gate3-authority-protocol-v1` | `experiment/gate3-authority-protocol-v1` | `commit` |
| 6 | `c926195b` | plan tip | `planning/gate3-authority-protocol-v1` | `planning/gate3-authority-protocol-v1` | `commit` |
| 7 | `b9745821` | architecture/spec SHA | — (ancestor) | `planning/gate3-authority-protocol-v1` | `commit` |
| 8 | `9caeb352` | acceptance audit branch tip | `audit/gate3-functional-acceptance-reconciliation-20260915` | `audit/gate3-functional-acceptance-reconciliation-20260915` | `commit` |
| 9 | `48d39829` | Gate-3 controller tip | `controller/gate3/portfolio-v1` | `controller/gate3/portfolio-v1` | `commit` |
| 10 | `9435541e` | canonical main reconciliation tip | `main` (+ server HEAD) | `main`, `HEAD` | `commit` |

**10 / 10 required SHAs are remotely reachable and all 10 exist as local
`commit` objects. No required SHA is unreachable.** See Check 8.

---

## Check 3 — Exact remote tips of required refs

### 3a. `git ls-remote origin refs/heads/<name>`

```
-- refs/heads/main
9435541e762b202c327fee74326ca82e3f13512a	refs/heads/main
-- refs/heads/controller/gate3/portfolio-v1
48d398290b7549479515c9ebb75b03a79d21e0d6	refs/heads/controller/gate3/portfolio-v1
-- refs/heads/experiment/gate3-functional-prototype-v1
d02186627ddb48113b79ddd97022dfc5062200bf	refs/heads/experiment/gate3-functional-prototype-v1
-- refs/heads/experiment/gate3-authority-protocol-v1
edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7	refs/heads/experiment/gate3-authority-protocol-v1
-- refs/heads/planning/gate3-authority-protocol-v1
c926195b19edea00171f1824299dbb9d4cbdde02	refs/heads/planning/gate3-authority-protocol-v1
-- refs/heads/audit/gate3-functional-acceptance-reconciliation-20260915
9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5	refs/heads/audit/gate3-functional-acceptance-reconciliation-20260915
```

| Ref | Remote tip (from `ls-remote`) |
|-----|------------------------------|
| `main` | `9435541e762b202c327fee74326ca82e3f13512a` |
| `controller/gate3/portfolio-v1` | `48d398290b7549479515c9ebb75b03a79d21e0d6` |
| `experiment/gate3-functional-prototype-v1` | `d02186627ddb48113b79ddd97022dfc5062200bf` |
| `experiment/gate3-authority-protocol-v1` | `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` |
| `planning/gate3-authority-protocol-v1` | `c926195b19edea00171f1824299dbb9d4cbdde02` |
| `audit/gate3-functional-acceptance-reconciliation-20260915` | `9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5` |

### 3b. Anti-staleness control — tracking ref vs server truth

Every remote-tracking ref used for the `ls-tree` / `show` / `diff` claims
below was proven byte-equal to the server's `ls-remote` answer *before* being
used. This closes the "stale local tracking ref" failure mode.

```
$ for r in main controller/gate3/portfolio-v1 experiment/gate3-functional-prototype-v1 \
         experiment/gate3-authority-protocol-v1 planning/gate3-authority-protocol-v1 \
         audit/gate3-functional-acceptance-reconciliation-20260915; do
    local_sha=$(git rev-parse "origin/$r")
    remote_sha=$(git ls-remote origin "refs/heads/$r" | cut -f1)
    ...
  done
main                                                         local=9435541e762b202c327fee74326ca82e3f13512a remote=9435541e762b202c327fee74326ca82e3f13512a IN SYNC
controller/gate3/portfolio-v1                                local=48d398290b7549479515c9ebb75b03a79d21e0d6 remote=48d398290b7549479515c9ebb75b03a79d21e0d6 IN SYNC
experiment/gate3-functional-prototype-v1                     local=d02186627ddb48113b79ddd97022dfc5062200bf remote=d02186627ddb48113b79ddd97022dfc5062200bf IN SYNC
experiment/gate3-authority-protocol-v1                       local=edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7 remote=edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7 IN SYNC
planning/gate3-authority-protocol-v1                         local=c926195b19edea00171f1824299dbb9d4cbdde02 remote=c926195b19edea00171f1824299dbb9d4cbdde02 IN SYNC
audit/gate3-functional-acceptance-reconciliation-20260915    local=9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5 remote=9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5 IN SYNC
```

All six **IN SYNC**. No divergence between local tracking refs and the server.

### 3c. Tip commit metadata (supporting context)

```
$ git log -1 --format='%H %ci %s' origin/main
9435541e762b202c327fee74326ca82e3f13512a 2026-09-15 19:24:06 +0300 docs: cite the final Gate-3 audit and controller tips in the reconciliation record

$ git log -3 --format='%H %ci %s' origin/audit/gate3-functional-acceptance-reconciliation-20260915
9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5 2026-09-15 19:23:25 +0300 audit(gate3): record durable preservation and global reconciliation results
30ba82a8cc7dcec0273b072f8b828c6deae086ba 2026-09-15 19:20:42 +0300 audit(gate3): integrate lane P2 refutation and correct the ledger digest finding
c3df7ce16427200763dd097e04120354162bc856 2026-09-15 19:18:51 +0300 audit(gate3): independent functional acceptance reconciliation run
```

---

## Check 4 — Acceptance artifacts on the REMOTE audit branch

```
$ git ls-tree -r --name-only origin/audit/gate3-functional-acceptance-reconciliation-20260915 \
    | grep run-20260915-gate3-functional-acceptance-reconciliation
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/GATE3_FUNCTIONAL_COMPLETION_RECONCILIATION_PROPOSAL.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/A-git-lineage-scope.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/B-media-generation-path.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/C-temporal-vfr.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/D-placement-mapping-reverse.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/E-verifier-technical-qc.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/F-receipt-terminal-artifact.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/G-rerun-durability-suite.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/H-finish-line-adjudication.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/P1-preservation-graph.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/P2-handoff-corrections.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/P3-controller-state-draft.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/P4-canonical-handoff-draft.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/lanes/ROOT-replay.md
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/ledger.md
[exit code: 0]
```

**15 files found on the remote audit branch** (this command's exit status 0
means the grep matched; the remote-tracking ref used was proven IN SYNC with
`ls-remote` in Check 3b, so this is genuinely remote content).

Existence was additionally probed per path with
`git cat-file -e origin/audit/...:<path>`:

```
PRESENT  ledger.md
PRESENT  GATE3_FUNCTIONAL_COMPLETION_RECONCILIATION_PROPOSAL.md
PRESENT  lanes/ROOT-replay.md
PRESENT  lanes/A-git-lineage-scope.md
PRESENT  lanes/B-media-generation-path.md
PRESENT  lanes/C-temporal-vfr.md
PRESENT  lanes/D-placement-mapping-reverse.md
PRESENT  lanes/E-verifier-technical-qc.md
PRESENT  lanes/F-receipt-terminal-artifact.md
PRESENT  lanes/G-rerun-durability-suite.md
PRESENT  lanes/H-finish-line-adjudication.md
PRESENT  lanes/P1-preservation-graph.md
PRESENT  lanes/P2-handoff-corrections.md
PRESENT  lanes/P3-controller-state-draft.md
PRESENT  lanes/P4-canonical-handoff-draft.md
ABSENT   lanes/V1-remote-durability.md
```

Required-set verdict on the remote:

| Required artifact | Remote status |
|---|---|
| ledger (`ledger.md`) | PRESENT |
| proposal (`GATE3_FUNCTIONAL_COMPLETION_RECONCILIATION_PROPOSAL.md`) | PRESENT |
| lanes ROOT-replay (`lanes/ROOT-replay.md`) | PRESENT |
| lanes A..H (A,B,C,D,E,F,G,H) | ALL 8 PRESENT |
| lanes P1..P4 | ALL 4 PRESENT |
| lane V1 (`lanes/V1-remote-durability.md`) | **ABSENT — expected** |

**V1 is NOT present on the remote audit branch, and that is expected**: this
memo is V1's own deliverable and is being written locally in the
`video-intelligence-pipeline-gate3` workspace; V1 is read-only and performs no
git write, so it cannot and must not push itself. Remote durability of V1 is a
main-agent integration action after this memo is dispositioned.

---

## Check 5 — FUNCTIONAL branch content and correction

### 5a. Correction markers present at the remote functional ref

```
$ git show origin/experiment/gate3-functional-prototype-v1:docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md \
    | grep -n '6484-6487\|Reproducibility precondition\|Digest stability'
81:  `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:6484-6487` itself specifies
209:**Reproducibility precondition (rows 2 and 5).** `scripts/run-gate3-suite.sh:61-62` records
235:**Digest stability.** Of the eight, only `container-measurement.json` `86dd06c5…` is deterministic
[exit code: 0]
```

All three correction markers (`6484-6487`, `Reproducibility precondition`,
`Digest stability`) are present in the remote handoff document at the
post-acceptance correction tip `d0218662`. The correction commit's own subject
line corroborates: `docs(gate3): correct functional-handoff factual defects
found by independent acceptance`.

### 5b. Functional branch diff against the accepted code SHA

```
$ git diff --name-only 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab origin/experiment/gate3-functional-prototype-v1
docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md
[exit code: 0]

$ git diff --stat 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab origin/experiment/gate3-functional-prototype-v1
 ...ECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md | 290 +++++++++++++--------
 1 file changed, 175 insertions(+), 115 deletions(-)
```

**ONLY the handoff markdown changed.** Exactly one path is listed, and it is
`docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md`. No
`src/`, no `scripts/`, no test, no schema path differs between the accepted
functional code SHA `1eddef9e` and the remote functional branch tip
`d0218662`. This confirms the accepted functional code is byte-identical at
both the accepted SHA and the remote branch tip; only the documentation was
corrected. (This also independently corroborates the Check 2.4 label note:
`dadbcfc4` and `d0218662` are docs-only descendants of the accepted code SHA.)

---

## Check 6 — No Gate-3 implementation code on canonical main

### 6a. Non-`docs/` diff between the pre-reconciliation base and `origin/main`

```
$ git diff --name-only bcdffb5cdd70abe65b4e53034b0fed623e98d6b1 origin/main | grep -v '^docs/'
(no output)
[exit code: 1]   # grep found no non-docs path => empty, as required
```

**EMPTY — as required.** `grep -v '^docs/'` exit status 1 means zero lines
survived the filter. Full unfiltered diff for completeness:

```
$ git diff --name-only bcdffb5cdd70abe65b4e53034b0fed623e98d6b1 origin/main
docs/audits/2026-09-15-gate3-functional-prototype-completion-reconciliation.md
docs/project/01_CURRENT_STATE_AND_HANDOFF.md
docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md
```

Every path in the base→main diff is under `docs/`. The base object exists:
`git cat-file -t bcdffb5cdd70abe65b4e53034b0fed623e98d6b1` → `commit`
(`2026-09-14 22:43:14 +0300  docs: capture sealed challenge skill source dossier`).

### 6b. Gate-3 implementation module must NOT exist on `origin/main`

```
$ git cat-file -t origin/main:src/gate3/functional_prototype.py
fatal: path 'src/gate3/functional_prototype.py' does not exist in 'origin/main'
[exit code: 128]
```

**FAILED / NOT EXIST — exactly as required.** This is the expected negative
result: the path is absent from `origin/main`'s tree, so the object lookup
fails with exit 128.

### 6c. Supporting tree-level confirmation

```
$ git ls-tree -r --name-only origin/main | grep '^src/gate3'
(NO src/gate3 paths on origin/main)

$ git ls-tree -r --name-only origin/main | grep -i 'gate3.*\.py$'
(no gate3 python on origin/main)

$ git ls-tree -r --name-only origin/main | grep '^src/' | cut -d/ -f1-2 | sort -u
src/README.md
src/gate0
```

`origin/main` carries only `src/gate0` (plus `src/README.md`) under `src/`. No
`src/gate3/` directory and no Gate-3 Python file of any name exists on
canonical main, at the tree level, independently of the single-path probe in
6b. Gate-3 implementation lives only on the functional-prototype branch (see
2.2), which is the intended preservation surface.

---

## Check 7 — Canonical contract blob unchanged on main

```
$ git rev-parse origin/main:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
```

Observed: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
Required: `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
**MATCH.** The canonical contract blob at the remote main tip is unchanged.

---

## Check 8 — Explicit unreachable-SHA flag

Every required SHA was checked with all three of `git ls-remote origin`,
`git branch -r --contains <sha>` against the freshly fetched remote-tracking
refs, and `git cat-file -t <sha>`.

| SHA | `ls-remote` tip match | `branch -r --contains` | `cat-file -t` | Verdict |
|---|---|---|---|---|
| `d36765212ecb34e0aa7565998b47969a2253d67e` | none (ancestor) | 2 refs | `commit` | REACHABLE |
| `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` | none (ancestor) | 1 ref | `commit` | REACHABLE |
| `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` | none (ancestor) | 1 ref | `commit` | REACHABLE |
| `d02186627ddb48113b79ddd97022dfc5062200bf` | tip | 1 ref | `commit` | REACHABLE (tip) |
| `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` | tip | 1 ref | `commit` | REACHABLE (tip) |
| `c926195b19edea00171f1824299dbb9d4cbdde02` | tip | 1 ref | `commit` | REACHABLE (tip) |
| `b974582134f193bdd262edc4f80eadca5bf74d3e` | none (ancestor) | 1 ref | `commit` | REACHABLE |
| `9caeb3529f3051955f5d7cd53e4d28a7b8eccfc5` | tip | 1 ref | `commit` | REACHABLE (tip) |
| `48d398290b7549479515c9ebb75b03a79d21e0d6` | tip | 1 ref | `commit` | REACHABLE (tip) |
| `9435541e762b202c327fee74326ca82e3f13512a` | tip (`refs/heads/main`, `HEAD`) | 1 ref | `commit` | REACHABLE (tip) |

**NOT-REMOTELY-REACHABLE REQUIRED SHAs: NONE (0 of 10).**
**MISSING LOCAL OBJECTS: NONE (0 of 10).**

No SHA required by this lane failed any of the three checks. The only
"absence" findings in this lane are positive controls that were *required* to
be absent:

1. `lanes/V1-remote-durability.md` absent from the remote audit branch —
   **expected**, this memo is V1's own read-only local deliverable (Check 4).
2. `origin/main:src/gate3/functional_prototype.py` absent — **required**,
   canonical main must carry no Gate-3 implementation (Check 6).

Neither is a preservation gap. Both are recorded as observations, not gaps.

---

## Residual risks / limits of this verification

1. **Remote durability ≠ remote acceptance.** This lane proves reachability
   and content identity on the remote. It does not re-adjudicate whether the
   functional evidence is *sufficient* for Gate-3 acceptance; that is lanes
   A–H and the main agent's disposition.
2. **`origin` is a single remote.** All checks are relative to the configured
   `origin`. A second/backup remote, if any exists, was out of scope.
3. **Reachability is ref-dependent durability**, not archiving. A future
   prune/force-push of any of the six refs would drop the ancestors that are
   not themselves tips (`d3676521`, `1eddef9e`, `dadbcfc4`, `b9745821`).
   Canonical-main integration remains the durable long-term surface per
   `AGENTS.md` §36.
4. **`ls-remote` reflects server state at fetch time only.** The fetch in
   Check 1 and the `ls-remote` calls were run in the same verification
   session; Check 3b re-verified tracking-ref equality immediately before the
   tree/diff commands.
5. **No V1 self-push.** V1 cannot make its own memo remotely durable by
   design; remote durability of this memo requires a main-agent integration
   commit on the audit branch and/or canonical main.

---

## Consolidated verdict basis

| Check | Requirement | Observed | Result |
|---|---|---|---|
| 1 | Fresh `fetch --prune origin`; record `ls-remote --heads` size | fetch exit 0, no pruned refs; 45 heads | PASS |
| 2 | 10/10 SHAs remotely reachable, per exact ref | all 10 reachable; see Check 2 summary | PASS |
| 3 | Exact tips of 6 refs; anti-staleness control | all 6 tips recorded; 6/6 IN SYNC | PASS |
| 4 | Acceptance artifacts on remote audit branch | 15 paths; ledger + proposal + ROOT-replay + A–H + P1–P4 present; V1 absent (expected) | PASS |
| 5 | Functional branch carries correction; diff is handoff-only | 3 markers present; diff lists 1 path (handoff md only) | PASS |
| 6 | No Gate-3 code on canonical main | non-docs diff empty (grep exit 1); `src/gate3/functional_prototype.py` absent (cat-file exit 128); no `src/gate3/` in main tree | PASS |
| 7 | Canonical contract blob unchanged | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` = required | PASS |
| 8 | Flag any unreachable required SHA | 0 unreachable, 0 missing local objects | PASS |

Evaluation against the prescribed memo standard is `MEASURED` throughout:
every claim in this memo is backed by quoted command output produced in this
session against the freshly fetched remote.

LANE_V1_VERDICT: REMOTE_DURABLE
