# LANE P1 — EXACT LOCAL ANCESTRY / PRESERVATION-REF MAP

- Run: `run-20260915-gate3-functional-acceptance-reconciliation`
- Lane: `P1-preservation-graph`
- Mode: READ-ONLY (no repo file mutation except this memo; no git write command executed)
- Common git dir: `/Users/yusuf/Repos/video-intelligence-pipeline/.git`
- Worktrees inspected: `main` (`/Users/yusuf/Repos/video-intelligence-pipeline`), `functional` (`/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`, branch `experiment/gate3-functional-prototype-v1`), `gate3` (`/Users/yusuf/Repos/video-intelligence-pipeline-gate3`, branch `planning/gate3-authority-protocol-v1`, HEAD `c926195b19edea00171f1824299dbb9d4cbdde02`)
- Observation time: after a permitted read-only `git fetch --prune origin`
- `origin/main` = `bcdffb5cdd70abe65b4e53034b0fed623e98d6b1`
- `origin/controller/gate3/portfolio-v1` = `9c444ae44c37f9940204c37510d25add0000e7a2`
- Total local branches: **286**. Total `refs/remotes/origin` refs: **42**. Local-only branches (tip in no origin ref): **247**.

---

## 1. Per-SHA containment and ancestry

Commands used (run from `/Users/yusuf/Repos/video-intelligence-pipeline`):

```
git cat-file -t <sha>
git log -1 --format='%H %ci %s' <sha>
git branch --contains <sha>
git branch -a --contains <sha>
git branch -r --contains <sha>
git for-each-ref --contains <sha> --format='%(refname)'
git merge-base --is-ancestor A B
git merge-base A B
```

`git branch -r --contains <sha>` returned **empty for all six SHAs**, and the explicit check
`git merge-base --is-ancestor <sha> origin/main` / `... origin/controller/gate3/portfolio-v1`
returned `no` for all six. **None of the six required SHAs is reachable from any origin ref.**

### 1.1 `d36765212ecb34e0aa7565998b47969a2253d67e` — functional base / frozen candidate

```
d36765212ecb34e0aa7565998b47969a2253d67e 2026-09-15 17:58:17 +0300 chore(gate3): register the approved additive schema delta and this epoch's run-id scope in the static checker
```

- `git branch --contains d367652` → `cert3/A`, `cert3/B`, `cert3/C`, `experiment/gate3-authority-protocol-v1`, `experiment/gate3-functional-prototype-v1`
- `git branch -a --contains d367652` → same five, no remote branch
- `git for-each-ref --contains d367652` → `refs/heads/cert3/A`, `refs/heads/cert3/B`, `refs/heads/cert3/C`, `refs/heads/experiment/gate3-authority-protocol-v1`, `refs/heads/experiment/gate3-functional-prototype-v1` (5 refs)
- `git branch -r --contains d367652` → (empty) — **not on origin**
- Ancestry: `d367652` **is** an ancestor of `1eddef9` and of `dadbcfc` (functional lineage) and **is** an ancestor of `edd4732` (authority lineage). It is the fork point of the two lineages: `git merge-base dadbcfc edd4732` = `d36765212ecb34e0aa7565998b47969a2253d67e`.
- Parent: `7060701`.

### 1.2 `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` — accepted functional code SHA

```
1eddef9e31c705f3e07bf55b3de95f8807d1a1ab 2026-09-15 18:45:02 +0300 refactor(gate3): ground the prototype harness in production FR-13 and the production render seam
```

- `git branch --contains 1eddef9` → `experiment/gate3-functional-prototype-v1` (only)
- `git for-each-ref --contains 1eddef9` → `refs/heads/experiment/gate3-functional-prototype-v1` (1 ref)
- `git branch -r --contains 1eddef9` → (empty) — **not on origin**
- Ancestry: parent `f8b031d`; `d367652` is an ancestor; `1eddef9` is an ancestor of `dadbcfc`.

### 1.3 `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` — accepted evidence head

```
dadbcfc4be1f397e5966fd8e8d68a079d93c67b1 2026-09-15 18:46:36 +0300 docs(gate3): finalize the functional-prototype handoff for FINAL_FUNCTIONAL_CODE_SHA 1eddef9
```

- `git branch --contains dadbcfc` → `experiment/gate3-functional-prototype-v1` (only; it is that branch's tip)
- `git for-each-ref --contains dadbcfc` → `refs/heads/experiment/gate3-functional-prototype-v1` (1 ref)
- `git branch -r --contains dadbcfc` → (empty) — **not on origin**
- Ancestry: parent `1eddef9`; `d367652` is an ancestor. `dadbcfc` is **not** an ancestor of `edd4732` and `edd4732` is not an ancestor of `dadbcfc` (divergent; fork point `d367652`).

### 1.4 `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` — authority/docs tip

```
edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7 2026-09-15 18:09:36 +0300 docs(gate3): refresh the closure matrix for tasks 22-26 and record the integration HEAD progression (docs-only)
```

- `git branch --contains edd4732` → `experiment/gate3-authority-protocol-v1` (only; it is that branch's tip)
- `git for-each-ref --contains edd4732` → `refs/heads/experiment/gate3-authority-protocol-v1` (1 ref)
- `git branch -r --contains edd4732` → (empty) — **not on origin**
- Ancestry: parent `9cde643`; `d367652` **is** an ancestor (`git merge-base --is-ancestor d367652 edd4732` → true; `git merge-base edd4732 d367652` = `d367652`). `edd4732` is **not** an ancestor of `c926195` and `c926195` is **not** an ancestor of `edd4732`.

### 1.5 `c926195b19edea00171f1824299dbb9d4cbdde02` — approved plan tip

```
c926195b19edea00171f1824299dbb9d4cbdde02 2026-09-15 17:00:18 +0300 docs(gate3): implementation plan for the evidence-origin authority protocol
```

- `git branch --contains c926195` → `planning/gate3-authority-protocol-v1` (only; it is that branch's tip, checked out in the gate3 worktree)
- `git for-each-ref --contains c926195` → `refs/heads/planning/gate3-authority-protocol-v1` (1 ref)
- `git branch -r --contains c926195` → (empty) — **not on origin**
- Ancestry: parent `b974582`; `b974582` **is** an ancestor. `c926195` is **not** an ancestor of `d367652`, and `d367652` is **not** an ancestor of `c926195`.

### 1.6 `b974582134f193bdd262edc4f80eadca5bf74d3e` — architecture/spec SHA

```
b974582134f193bdd262edc4f80eadca5bf74d3e 2026-09-15 16:55:08 +0300 docs(gate3): finalize export authority naming
```

- `git branch --contains b974582` → `planning/gate3-authority-protocol-v1` (only)
- `git for-each-ref --contains b974582` → `refs/heads/planning/gate3-authority-protocol-v1` (1 ref)
- `git branch -r --contains b974582` → (empty) — **not on origin**
- Ancestry: parent `ed139bb`; `b974582` is an ancestor of `c926195` (`git merge-base --is-ancestor b974582 c926195` → **YES**).

---

## 2. Explicit ancestry answers requested

| Question | Command | Observed result |
|---|---|---|
| Is `b974582` an ancestor of `c926195`? | `git merge-base --is-ancestor b974582 c926195` | **YES** (exit 0) |
| Is `c926195` an ancestor of `d367652`? | `git merge-base --is-ancestor c926195 d367652` | **NO** (exit 1) |
| Reverse: is `d367652` an ancestor of `c926195`? | `git merge-base --is-ancestor d367652 c926195` | **NO** (exit 1) |
| Common branch point of `c926195` and `d367652` | `git merge-base c926195 d367652` | **`96b1ba41f52e34fd4c7b6bdafce895cb4703960a`** (`gen2/integration`, local-only) |
| Common branch point of `b974582` and `d367652` | `git merge-base b974582 d367652` | **`96b1ba41f52e34fd4c7b6bdafce895cb4703960a`** |
| Is `d367652` an ancestor of `edd4732`? | `git merge-base --is-ancestor d367652 edd4732` | **YES** (exit 0) |
| Is `d367652` an ancestor of `1eddef9`? | `git merge-base --is-ancestor d367652 1eddef9` | **YES** (exit 0) |
| Is `1eddef9` an ancestor of `dadbcfc`? | `git merge-base --is-ancestor 1eddef9 dadbcfc` | **YES** (exit 0) |
| Fork point of functional tip and authority tip | `git merge-base dadbcfc edd4732` | **`d367652`** |
| Fork point of functional tip and plan tip | `git merge-base dadbcfc c926195` | **`96b1ba4`** |
| Fork point of authority tip and plan tip | `git merge-base edd4732 c926195` | **`96b1ba4`** |

**Topology conclusion.** There are **three pairwise-divergent tips**, so no single ref can reach all
six required SHAs:

```
96b1ba4 (gen2/integration) ──┬── ed139bb ── b974582 ── c926195        [planning lineage]
                             │
                             └── … ── d367652 ──┬── dde6045 ── f8b031d ── 1eddef9 ── dadbcfc   [functional lineage]
                                                │
                                                └── 4ee3cf6 ── 1883510 ── 2faa458 ── 9cde643 ── edd4732  [authority lineage]
```

Commit paths observed:

```
$ git log --oneline d367652..dadbcfc
dadbcfc docs(gate3): finalize the functional-prototype handoff for FINAL_FUNCTIONAL_CODE_SHA 1eddef9
1eddef9 refactor(gate3): ground the prototype harness in production FR-13 and the production render seam
f8b031d docs(gate3): functional-prototype completion handoff (docs-only)
dde6045 fix(gate3): half-open reverse resolution + honest-chain prototype runner

$ git log --oneline d367652..edd4732      # 5 commits
edd4732 docs(gate3): refresh the closure matrix for tasks 22-26 and record the integration HEAD progression (docs-only)
9cde643 docs(gate3): avoid the static checker's own placeholder-scan token in the freeze prose (docs-only)
2faa458 docs(gate3): preserve sealed A/B/C certification memos and the root adjudication (BLOCKED)
1883510 docs(gate3): correct the additive-property wording in the Gen-3 freeze (observed_evidence_ref is an observation ITEM property)
4ee3cf6 docs(gate3): create the Gen-3 authority-protocol static freeze (docs-only, additive)

$ git log --oneline 96b1ba4..c926195
c926195 docs(gate3): implementation plan for the evidence-origin authority protocol
b974582 docs(gate3): finalize export authority naming
ed139bb docs(gate3): design spec -- evidence-origin authority protocol (docs-only)
```

The authority-protocol lineage (`edd4732`) **forked from `d367652`** and does not contain the plan
lineage; the plan lineage (`c926195`) **forked from `96b1ba4`** and does not contain `d367652`.
`origin/controller/gate3/portfolio-v1` (`9c444ae`) is divergent from all three: it is neither an
ancestor nor a descendant of `d367652`, `b974582`, `c926195`, `edd4732`, or `dadbcfc`.

---

## 3. Item 7 — independent acceptance reconciliation artifacts

```
$ git -C /Users/yusuf/Repos/video-intelligence-pipeline-gate3 status --porcelain
?? .agents/
?? docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/

$ git -C /Users/yusuf/Repos/video-intelligence-pipeline-gate3 log --all --oneline -- docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation
(no output)

$ git log --all --oneline -- docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation | wc -l
0

$ git check-ignore -v docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation
(no output — not ignored)
```

**DEFINITIVE ANSWER: the acceptance reconciliation artifacts are NOT committed anywhere.**
There is **no** local commit containing them. They exist only as untracked working-tree files in the
gate3 worktree (they are not in any branch, remote ref, tag, note, or stash; `git log --all -- <path>`
matches zero commits across every ref). Directory contents observed:

```
docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation/
├── GATE3_FUNCTIONAL_COMPLETION_RECONCILIATION_PROPOSAL.md   (7459 B)
├── ledger.md                                                (9829 B)
└── lanes/
    ├── A-git-lineage-scope.md             (24864 B)
    ├── B-media-generation-path.md         (24439 B)
    ├── C-temporal-vfr.md                  (25398 B)
    ├── D-placement-mapping-reverse.md     (21619 B)
    ├── E-verifier-technical-qc.md         (20448 B)
    ├── F-receipt-terminal-artifact.md     (30851 B)
    ├── G-rerun-durability-suite.md        (24754 B)
    ├── H-finish-line-adjudication.md      (25691 B)
    └── ROOT-replay.md                      (6874 B)
```

This memo (P1) is written **into that same untracked directory**, so committing the directory is a
prerequisite for P1 itself becoming durable.

**Hazard to flag (controller decision).** The gate3 worktree HEAD is the branch
`planning/gate3-authority-protocol-v1` at `c926195`, which is required SHA #5. Committing the
reconciliation artifacts in the gate3 worktree *on its current branch* would advance the approved
plan tip away from `c926195` and change the meaning of required SHA #5. Recommendation: commit the
artifacts on a **new dedicated preservation branch** created from `c926195` (or from `dadbcfc`),
leaving `c926195` immutable — see §6.

---

## 4. Complete local-only branch surface (247 of 286 local branches)

Definition used: local branch whose tip is contained in **no** `refs/remotes/origin/*` ref
(`git for-each-ref --contains <tip> refs/remotes/origin` empty). Full list (branch, abbreviated tip):

```
agent/issue9-gate0-20260912/T00-config 14f4e9e
agent/issue9-gate0-20260912/T00-review 6baedd8
agent/run-20260912-gate0-execution-review/final-red-team-10 a174575
agent/run-20260912-gate0-execution-review/final-red-team-11 3e5cbe8
agent/run-20260912-gate0-execution-review/final-red-team-12 2f98417
agent/run-20260912-gate0-execution-review/final-red-team-13 a6c25a2
agent/run-20260912-gate0-execution-review/final-red-team-14 6433a9f
agent/run-20260912-gate0-execution-review/final-red-team-5-isolated d66d00b
agent/run-20260912-gate0-execution-review/final-red-team-6 0e29089
agent/run-20260912-gate0-execution-review/final-red-team-7 095d47b
agent/run-20260912-gate0-execution-review/final-red-team-8 8d9d1d9
agent/run-20260912-gate0-execution-review/final-red-team-9 5ee634f
agent/run-20260912-gate0-plan-tdd-fixtures 86d0f78
agent/run-20260912-gate0-plan/policy-security b7c1be3
agent/run-20260912-gate0-plan/temporal-ranking 83d74db
agent/run-20260912-issue11-cert/fk-cert 7393d64
agent/run-20260912-issue11-cert/process-cert cff9f4a
agent/run-20260912-issue11-cert/schema-cert e55b666
agent/run-20260912-issue11-fix/canonical-json c77f4c0
agent/run-20260912-issue11-fix/registry 2992d8b
agent/run-20260912-issue11-fix/workspace-verifier a58ca23
agent/run-20260912-issue11-recert/fk 09a727c
agent/run-20260912-issue11-recert/process 4479d16
agent/run-20260912-issue11-recert/schema 8cc610f
agent/run-20260912-issue11-remediation/envelope 7cf3491
agent/run-20260912-issue11-remediation/fk-validator 235afa3
agent/run-20260912-issue11-remediation/schema-a bca5e45
agent/run-20260912-issue11-remediation/schema-b a730a50
agent/run-20260912-issue11-remediation/schema-c 041dedd
agent/run-20260912-issue11-remediation/tests-verifier 2e3ff5e
agent/run-20260912-issue11/candidate-recovery f05b533
agent/run-20260912-issue11/schema-contract d90635f
agent/run-20260912-issue11/t00-contract c3f6307
agent/run-20260912-issue11/t01-contract 0f2e232
agent/run-20260912-issue11/test-oracles 8cb7cc4
agent/run-20260912-issue11/verifier-process 5c259cc
agent/run-20260912-issue12/cert-det 0428971
agent/run-20260912-issue12/cert-policy e466a93
agent/run-20260912-issue12/cert-spec fd2d5d5
agent/run-20260912-issue12/recert-det 73b243f
agent/run-20260912-issue12/recert-policy f2b2a50
agent/run-20260912-issue12/recert-spec 4031da8
agent/run-20260912-issue12/t00-regression 630e541
agent/run-20260912-issue12/t00-regression2 72cf4ce
agent/run-20260912-issue12/t02 1e89954
agent/run-20260912-issue12/t02-rereview 091c273
agent/run-20260912-issue12/t02-rereview2 efa9543
agent/run-20260912-issue12/t02-review 67ff7d8
agent/run-20260912-issue12/t03 3bbc588
agent/run-20260912-issue12/t03-rereview 1b0913e
agent/run-20260912-issue12/t03-review ebb6954
agent/run-20260912-issue12/t04 b43f336
agent/run-20260912-issue12/t04-combined-review 8304764
agent/run-20260912-issue12/t04-final-review 017d134
agent/run-20260912-issue12/t04-rereview 0c0c78e
agent/run-20260912-issue12/t04-rereview2 d62ea5f
agent/run-20260912-issue12/t04-review b7fb7b0
agent/run-20260912-issue12/t05 162a639
agent/run-20260912-issue12/t05-rereview a01a4f5
agent/run-20260912-issue12/t05-rereview2 3abfebd
agent/run-20260912-issue12/t05-review 5268595
agent/run-20260912-issue12/t06 a6ba85e
agent/run-20260912-issue12/t06-rereview d53abfc
agent/run-20260912-issue12/t06-review 838f950
agent/run-20260912-issue12/t07 0c80cd5
agent/run-20260912-issue12/t07-rereview 618d66c
agent/run-20260912-issue12/t07-review bebb644
agent/run-20260912-issue12/t08 1b67169
agent/run-20260912-issue12/t08-rereview 8218691
agent/run-20260912-issue12/t08-rereview2 085ca6b
agent/run-20260912-issue12/t08-review fc672ef
agent/run-20260912-issue12/t09 b012f2c
agent/run-20260912-issue12/t09-rereview d3ae771
agent/run-20260912-issue12/t09-rereview2 0a6f85b
agent/run-20260912-issue12/t09-review b55a18f
agent/run-20260912-issue12/t10 1e0eb72
agent/run-20260912-issue12/t10-rereview 4d74e51
agent/run-20260912-issue12/t10-rereview2 c1119da
agent/run-20260912-issue12/t10-review 16867b3
agent/run-20260912-issue12/t11 8d62240
agent/run-20260912-issue12/t11-rereview dc35262
agent/run-20260912-issue12/t11-review 912e44e
agent/run-20260912-issue12/whole-remediation 98a0ac6
agent/run-20260912-issue9-recovery/git-recovery 6f12800
agent/run-20260912-issue9-recovery/process-integrity d149d2a
agent/run-20260912-issue9-recovery/pytest-cache a34fabc
agent/run-20260912-issue9-recovery/python-runtime 10751dc
agent/run-20260912-issue9-recovery/recovered-candidate 332532e
agent/run-20260912-issue9-recovery/t01-envelope 637bccb
agent/run-20260912-issue9-recovery/t01-fk-cardinality 70eed06
agent/run-20260912-issue9-recovery/t01-schema-matrix 9268614
agent/run-20260912-issue9-recovery/t01-test-oracles 50dfde6
agent/run-20260913-four-gate-bootstrap-certification/authority 7d21f9f
agent/run-20260913-four-gate-bootstrap-certification/contracts 0cf983b
agent/run-20260913-four-gate-bootstrap-certification/durability 19e34c7
agent/run-20260913-four-gate-bootstrap-recertification/authority2 464c8c3
agent/run-20260913-four-gate-bootstrap-recertification/contracts2 51f1941
agent/run-20260913-four-gate-bootstrap-recertification/durability2 3c4a0e1
agent/run-20260913-issue16-concurrency-closure/cert-a ef4a625
agent/run-20260913-issue16-concurrency-closure/cert-b 634a0a9
agent/run-20260913-issue16-concurrency-closure/cert-c f047321
agent/run-20260913-issue16-concurrency-closure/recert-a f43f2c9
agent/run-20260913-issue16-concurrency-closure/recert-b ba0e09b
agent/run-20260913-macos-native-transition-codex/adversarial 0210093
agent/run-20260913-macos-native-transition-codex/apple-security 851cc6f
agent/run-20260913-macos-native-transition-codex/authority 31dd413
agent/run-20260913-macos-native-transition-codex/linux-inventory f525b0a
agent/run-20260913-macos-native-transition-codex/migration 3dc0cdd
agent/run-20260913-macos-native-transition-codex/official-sources e6516cf
agent/run-20260913-macos-native-transition-codex/resource-model 6c14373
agent/run-20260913-macos-native-transition-codex/runtime d1ce80c
agent/run-20260913-macos-stage-a-py314-continuation/cert-authority 5db35ab
agent/run-20260913-macos-stage-a-py314-continuation/cert-interfaces 7a23c00
agent/run-20260913-macos-stage-a-py314-continuation/cert-runtime 031e6f7
agent/run-20260913-macos-stage-a-py314-continuation/ffmpeg-remediation cb1a806
agent/run-20260913-macos-stage-a-py314-continuation/runtime-lock 44d23f5
agent/run-20260913-macos-stage-a-py314-continuation/runtime-profile a035533
agent/run-20260913-macos-stage-a-py314-continuation/siglip 3baba87
agent/run-20260913-macos-stage-a/ffmpeg e7882a8
agent/run-20260913-macos-stage-a/review-ffmpeg e9ea0b1
agent/run-20260913-macos-stage-a/runtime c44f76c
agent/run-20260913-macos-stage-a/runtime-profile b9180da
agent/run-20260913-macos-stage-a/siglip 181493e
agent/run-20260913-macos-stage-b-evidence-closure/lifecycle 8abf030
agent/run-20260913-macos-stage-b-evidence-closure/network c6db6d3
agent/run-20260913-macos-stage-b-evidence-closure/orchestration 802b8ca
agent/run-20260913-macos-stage-b-evidence-closure/receipt 08f3ac9
agent/run-20260913-macos-stage-b-evidence-closure/review-authority e023121
agent/run-20260913-macos-stage-b-evidence-closure/review-receipt-review 7dc77c6
agent/run-20260913-macos-stage-b-evidence-closure/review-runtime 409f15a
agent/run-20260913-macos-stage-b-evidence-closure/review-security f987e21
agent/run-20260913-macos-stage-b-signed-continuation/cert-authority 40bdc92
agent/run-20260913-macos-stage-b-signed-continuation/cert-runtime 3d67da8
agent/run-20260913-macos-stage-b-signed-continuation/cert-security 55c1e37
agent/run-20260913-stage-b-provider-probe-diagnostic/contract-semantics 38e5407
agent/run-20260913-stage-b-provider-probe-diagnostic/data-flow e8fef72
agent/run-20260913-stage-b-provider-probe-diagnostic/dns-independent 9aa209b
agent/run-20260913-stage-b-provider-probe-diagnostic/os-diagnostics 3a5f937
authority-lane/T-FX 32fe352
authority-lane/T-RS d02033f
authority-lane/T1-T3 78695b7
authority-lane/T10 f25a4e9
authority-lane/T11 e0d60ac
authority-lane/T12 ec99938
authority-lane/T13 8e00ca7
authority-lane/T14-T18 594de80
authority-lane/T19 06ee485
authority-lane/T20 a87c11d
authority-lane/T22 8a78207
authority-lane/T4 45da496
authority-lane/T5 23af2b7
authority-lane/T6 f9e1776
authority-lane/T7 f3f946a
authority-lane/T8 cbad6bc
authority-lane/T9 568ac2d
authority-lane/T9b 66274f5
cert-lane-authority 0de2b89
cert-lane-interfaces 84adc4c
cert-lane-runtime b881bb1
cert3/A fde6325
cert3/B 628eb84
cert3/C b9b901c
codex/issue9-gate0 332532e
codex/run-20260913-canonical-impl c936077
disc/L01-temporal-source-authority 6ca6336
disc/L02-mapping-t10-authority 43a14bd
disc/L03-ingress-hardening b8e8d4c
disc/L04-normative-schemas 9909ee7
disc/L05-verifier-attestation f5b80ea
disc/L06-runmanifest-resource b72e78b
disc/L07-receipt-claimability 9b7fbc4
disc/L08-editorial-plan-relations 62e7564
disc/L09-qc-verifier-coverage c873fa4
disc/L10-render-e2e-chain c9dcc0c
disc/L11-candidate-b-extraction f8ab161
disc/L12-collision-dag-verifier-mechanics 0e1d0b7
experiment/gate3-authority-protocol-v1 edd4732
experiment/gate3-functional-prototype-v1 dadbcfc
experiment/gate3-selected-candidate-v1 1ac03aa
gen2/G-A c552743
gen2/G-B a441d35
gen2/G-C 9e3e98c
gen2/G-D ad48f1f
gen2/G-E f69c484
gen2/R1-source-temporal 7c19165
gen2/R2-evidence-qc f3bab2c
gen2/R3-receipt-run 5db392f
gen2/R4-tail-schema 7413b9d
gen2/R5-relations 2b79c7d
gen2/R6-planchain 19179a8
gen2/R7-verify-integration 50fe71c
gen2/R8-schema-conformance 00405a5
gen2/integration 96b1ba4
gen2cert/A-authority-spec 56a3fa8
gen2cert/B-adversarial-falsegreen 1068c89
gen2cert/C-integration-completeness 5fe8cd2
green/W1-fr10-front 44a33e6
green/W11-fr13-no-overlap b759c3c
green/W2-fr010203-temporal 8c37dfb
green/W3-fr05-ingress 9bf19ff
green/W4-fr11-plan-chain 3542b55
green/W5-fr04-mapping c721208
green/W5b-fr04-mapping 3433fc7
green/W5c-fr04-mapping c6b95b8
green/W6-fr08-runmanifest 76e20cb
green/W7-fr09-resource ec8f6e5
green/W8-fr06-verifier c721208
green/W8b-fr06-verifier 6304541
green/W8c-fr06-verifier c8ed548
lane/cli-verifier 366cddc
lane/decomposition 98dbb4c
lane/schema-identity 2b1d832
planning/gate3-authority-protocol-v1 c926195
recert1/A-authority-spec b065b5e
recert1/B-adversarial-falsegreen aef8200
recert1/C-integration-completeness 83684ba
recert1/post-integration-verify 6a38c55
recert1/root-verify 32eb364
red/R01-fr01-source-authority 5181c89
red/R02-fr02-presentation-ordinal 2614bc7
red/R03-fr03-tail-state 527557a
red/R04-fr04-mapping-authority e07ff4c
red/R05-fr05-ingress-constrained a6c0326
red/R06-fr06-verifier-attestation 70aa9d6
red/R07-fr07-receipt-claimability 72bc83f
red/R08-fr08-run-manifest a34d5a3
red/R09-fr09-resource-recovery 231bb56
red/R10-fr10-schema-conformance fbb25e8
red/R11-fr11-plan-chain ae70c02
red/R12-fr12-match-comparability 3b3f553
red/R13-fr13-no-overlap 63c1c60
red/R14-fr14-qc-coverage 9f4039b
red/R15-fr15-render-attribution 0a21a20
redteam/gate0-final-2 cc38804
redteam/run-20260912-gate0-plan 89d3a8d
redteam/run-20260912-gate0-plan-final-3 0eaa97a
rem/R1-receipt-fr07 3bdb545
rem/R2-t10-fx3 29cf7c2
rem/R3-schema-fx7 f309c25
rem/R4-fx2-binding 108cdaf
rem/R5-fx4-qc-d1c cf0280f
rem/R6-fx1-residual fd94dfe
rem/R7-ingress-truthiness eaf73e4
rem/R8-fx6-principal-authority b07e79a
rem/R9-receipt-attempt-binding 1fdea7e
research/macos-native-transition-codex-20260913 b19b52f
review/final-red-team-5 0f12e7a
```

Scope note for the controller: **247 / 286 local branches are local-only.** This is far wider than the
six required SHAs; it includes the whole Gate-3 lane/authority/red/green/gen2/cert surface. The
preservation wave requested here only needs the three branches in §5. Pushing the full 247 is **not**
recommended and is not required by this lane's objective.

Origin refs that do exist (42) for contrast:

```
origin bcdffb5
origin/archive/linux-bwrap-pre-macos-pivot-20260913 e29af83
origin/archive/macos-native-pivot-base-20260913 755f5b2
origin/audit/gate3-cold-code-auditor-v1 9eaaef2
origin/audit/gate3-master-auditor-v1 79b8b52
origin/audit/post-astra-six-cycle-refinement b7c740e
origin/certification/macos-stage-a-py314-post-remediation-20260913 95cb7c0
origin/controller/gate0/portfolio-v1 7de380f
origin/controller/gate1/portfolio-v1 fdb39ea
origin/controller/gate2/portfolio-v1 2ff3726
origin/controller/gate3/portfolio-v1 9c444ae
origin/dependabot/npm_and_yarn/reference-pack/recurser/source/frontend/npm_and_yarn-29cc12f3e6 58b60e3
origin/design/four-gate-portfolio-orchestration-20260913 707536d
origin/design/native-macos-gate0-execution-20260913 09df2c8
origin/design/native-macos-gate0-execution-20260913-main 805e1e5
origin/design/native-macos-gate0-execution-20260913-v2 805e1e5
origin/diagnostic/python314-compat-spike-20260913 fe01c78
origin/diagnostic/stage-b-provider-probe-observability-20260913 865c55c
origin/diagnostic/stage-b-signing-identity-root-cause-20260913 68c0683
origin/experiment/gate3-builder-a-reuse-v1 762d84f
origin/experiment/gate3-challenger-b-v1 6d954fd
origin/experiment/gate3-chatgpt-sandbox-v1 5624e1b
origin/implementation/macos-stage-a-20260913 5cf695b
origin/implementation/macos-stage-a-py314-continuation-20260913 62ef071
origin/implementation/macos-stage-b-app-sandbox-feasibility-20260913 a8e012a
origin/implementation/macos-stage-b-evidence-closure-20260913 95ab12c
origin/implementation/macos-stage-b-signed-continuation-20260913 5920844
origin/issue16/pilot1-concurrency-closure c3e56e8
origin/main bcdffb5
origin/pilot-1/issue15-20260913 f545d24
origin/planning/continuous-parallelism-v1 911045d
origin/planning/four-gate-portfolio-bootstrap-20260913 8b5f499
origin/planning/gate3-sandbox-cross-audit-v1 38fced4
origin/planning/macos-stage-b-app-sandbox-feasibility-20260913 549314c
origin/planning/macos-stage-b-evidence-closure-20260913 869e1e8
origin/planning/native-macos-gate0-execution-20260913 046b835
origin/planning/superpowers-orchestration-v2 fd72fe2
origin/portfolio/bootstrap-v1 369e8a6
origin/reconcile/post-stage-a-pass-20260913 87e4eec
origin/reconciliation/post-four-gate-bootstrap-20260913 55e3910
origin/research/macos-native-transition-chatgpt-20260913 e29688e
origin/research/macos-native-transition-codex-20260913 fc1773f
```

Note: `origin` has `experiment/gate3-builder-a-reuse-v1`, `origin/experiment/gate3-challenger-b-v1`
and `origin/experiment/gate3-chatgpt-sandbox-v1`, but **no** `origin/experiment/gate3-authority-protocol-v1`
and **no** `origin/experiment/gate3-functional-prototype-v1` (verified by exact-name
`git ls-remote --heads origin refs/heads/experiment/gate3-authority-protocol-v1 refs/heads/experiment/gate3-functional-prototype-v1 refs/heads/planning/gate3-authority-protocol-v1`
→ empty output).

---

## 5. Recommended preservation refs — minimal set

Nothing has to be **created**: each of the three lineages already has a meaningful durable local
branch name. Recommended naming = keep the existing local branch names on the remote (no duplicate
ref, no symmetry branch).

| # | Preservation ref NAME (recommended) | Tip SHA | Required SHAs it makes reachable |
|---|---|---|---|
| 1 | `experiment/gate3-functional-prototype-v1` | `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` | #1 `d367652` (ancestor), #2 `1eddef9` (ancestor), #3 `dadbcfc` (tip) |
| 2 | `experiment/gate3-authority-protocol-v1` | `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` | #4 `edd4732` (tip), #1 `d367652` (ancestor) |
| 3 | `planning/gate3-authority-protocol-v1` | `c926195b19edea00171f1824299dbb9d4cbdde02` | #5 `c926195` (tip), #6 `b974582` (ancestor) |

**Minimality argument (3 is the minimum).**

- `for-each-ref --contains` shows each of the three tips `dadbcfc`, `edd4732`, `c926195` is contained
  in **exactly one** local ref and **zero** origin refs. So at least one ref per tip must be pushed.
- The three tips are **pairwise divergent** (verified: `dadbcfc` ⊄ `edd4732` and vice versa;
  `c926195` ⊄ `dadbcfc` and vice versa; `c926195` ⊄ `edd4732` and vice versa). No existing ref covers
  two of them, so the three required refs cannot collapse to fewer.
- `c926195` (plan lineage) is **not** an ancestor of `d367652` (merge-base `96b1ba4`), so the two
  `experiment/*` refs cannot substitute for the `planning/*` ref — and the `planning/*` ref cannot
  substitute for either `experiment/*` ref because `c926195` is not a descendant of them.
- `cert3/A|B|C` also contain `d367652`, but they are *descendants* of `d367652` in the authority
  lineage and are redundant for this objective (they add no required SHA not already covered by ref
  #2), so they are not included.

**Minimal number of pushes: 3.**

Required-SHA coverage check with 3 refs: #1 `d367652` reached by refs 1 and 2; #2 `1eddef9` by ref 1;
#3 `dadbcfc` by ref 1; #4 `edd4732` by ref 2; #5 `c926195` by ref 3; #6 `b974582` by ref 3. All six
covered. Coverage of #1 twice is inherent (it is the shared fork point) and does not create a
duplicate ref.

Ancestry summary table of required SHAs vs. the three recommended refs:

```
SHA          functional(dadbcfc)  authority(edd4732)  planning(c926195)
d367652      ancestor             ancestor            NOT contained
1eddef9      ancestor             NOT contained       NOT contained
dadbcfc      TIP                  NOT contained       NOT contained
edd4732      NOT contained        TIP                 NOT contained
c926195      NOT contained        NOT contained       TIP
b974582      NOT contained        NOT contained       ancestor
```

---

## 6. Branches that would need creating

- **Required six SHAs: none.** Every one of the three lineages already has a durable, meaningfully
  named local branch; the spec/plan lineage (`b974582` → `c926195`, parents `ed139bb` → `b974582`)
  **is** named by `planning/gate3-authority-protocol-v1`. That branch is local-only (checked), so it
  must be pushed, but it must **not** be duplicated under a second name.
- **Acceptance reconciliation artifacts (§3): yes, one new branch is needed** (or an alternative
  non-planning target), because the artifacts are untracked and the only checked-out home for them is
  the gate3 worktree whose HEAD is the approved plan tip `c926195`. Committing them there would move
  required SHA #5. Suggested form (controller decides the exact name; **not** executed by this lane):

  ```
  git -C /Users/yusuf/Repos/video-intelligence-pipeline-gate3 switch -c \
      preserve/gate3-acceptance-reconciliation-20260915 c926195
  git -C /Users/yusuf/Repos/video-intelligence-pipeline-gate3 add \
      docs/agent-runs/run-20260915-gate3-functional-acceptance-reconciliation
  git -C /Users/yusuf/Repos/video-intelligence-pipeline-gate3 commit -m \
      "docs(gate3): preserve the independent functional-acceptance reconciliation artifacts"
  git -C /Users/yusuf/Repos/video-intelligence-pipeline-gate3 push -u origin \
      preserve/gate3-acceptance-reconciliation-20260915
  ```

  That is a 4th push if the artifacts must be remotely durable. `.agents/` is also untracked but is
  not part of this lane's objective; do not add it blindly (`AGENTS.md` artifact policy).

---

## 7. Recommended exact push command forms (ordinary, non-force, no --mirror)

Run from `/Users/yusuf/Repos/video-intelligence-pipeline` (the main worktree; all three branches
share the common git dir so any worktree works, but avoid pushing while a rebase is in progress):

```
git push origin experiment/gate3-functional-prototype-v1:experiment/gate3-functional-prototype-v1
git push origin experiment/gate3-authority-protocol-v1:experiment/gate3-authority-protocol-v1
git push origin planning/gate3-authority-protocol-v1:planning/gate3-authority-protocol-v1
```

Equivalent short forms (identical refspec, same-name local:remote):

```
git push origin experiment/gate3-functional-prototype-v1
git push origin experiment/gate3-authority-protocol-v1
git push origin planning/gate3-authority-protocol-v1
```

Notes / guardrails:

- All three are **ref creations** on the remote (exact-name `git ls-remote --heads origin …` returned
  empty), so no non-fast-forward condition can arise and no `--force` is ever needed. Do **not** add
  `--force`, `--force-with-lease`, or `--mirror`.
- `planning/gate3-authority-protocol-v1` is checked out in the gate3 worktree; pushing it from the
  main worktree is safe and does not disturb that worktree. Do not `switch`/`checkout` it in the main
  worktree.
- Push by explicit `<local>:<remote>` refspec rather than relying on `push.default`, so no other local
  branch can be swept along.
- Per `AGENTS.md` §20, run the workspace verifier and secret audit before pushing.
- `git push -u` is optional (sets upstream); it changes only local config, not the remote ref set.

Verification command set after pushing (read-only):

```
git fetch --prune origin
for s in d36765212ecb34e0aa7565998b47969a2253d67e 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab \
         dadbcfc4be1f397e5966fd8e8d68a079d93c67b1 edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7 \
         c926195b19edea00171f1824299dbb9d4cbdde02 b974582134f193bdd262edc4f80eadca5bf74d3e; do
  printf '%s -> ' "$s"; git branch -r --contains "$s" | tr -d ' ' | paste -sd, -
done
```

Expected after the three pushes:

```
d367652 -> origin/experiment/gate3-authority-protocol-v1,origin/experiment/gate3-functional-prototype-v1
1eddef9 -> origin/experiment/gate3-functional-prototype-v1
dadbcfc -> origin/experiment/gate3-functional-prototype-v1
edd4732 -> origin/experiment/gate3-authority-protocol-v1
c926195 -> origin/planning/gate3-authority-protocol-v1
b974582 -> origin/planning/gate3-authority-protocol-v1
```

---

## 8. Lane limitations

- This lane executed **no** git write command and created/modified/deleted no repository file other
  than this memo. `git fetch --prune origin` was the only network action.
- No subagents were spawned.
- The counts in §4 are a point-in-time observation after the lane's `git fetch`; re-run the
  enumeration commands if the controller observes branch movement afterwards.
- Whether a remote ref *should* exist for the other ~244 local-only branches, and whether integration
  into `origin/main` or `origin/controller/gate3/portfolio-v1` is the intended durability surface, is
  a controller decision outside this lane's scope.

LANE_P1_RESULT: <PRESERVATION_GRAPH>
Minimal preservation ref set (3 refs, 3 ordinary non-force pushes; no new ref name required):
1. `experiment/gate3-functional-prototype-v1` -> `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (reaches `dadbcfc`, `1eddef9`, `d367652`)
2. `experiment/gate3-authority-protocol-v1` -> `edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7` (reaches `edd4732`, `d367652`)
3. `planning/gate3-authority-protocol-v1` -> `c926195b19edea00171f1824299dbb9d4cbdde02` (reaches `c926195`, `b974582`)
Required SHAs not covered by the set: NONE (all six reachable).
Acceptance reconciliation artifacts: NOT committed anywhere (untracked; `git log --all -- <path>` = 0); need a separate commit/ref (4th push) on a new branch from `c926195` to avoid moving required SHA #5.
