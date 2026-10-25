# Lane A — Git refs, SHAs, ancestry and PR #193 state verification

**Lane:** `lane-a-git` (read-only Git evidence lane)
**Review:** independent Gate-1 G1.1.4 disposition review of PR #193, run 2026-10-25
**Workspace:** `/Users/yusuf/Repos/video-intelligence-pipeline` (shared, DIRTY; no checkout/stash/reset/clean/commit/push/branch was performed)
**Method:** git plumbing only (`rev-parse`, `cat-file`, `merge-base --is-ancestor`, `rev-list`, `log`, `show`, `diff`, `for-each-ref`, `merge-tree`) plus `gh pr view` / `gh pr checks` / `gh api` read calls. No fetch, no media, no model op, no delegation.
**Evidence class:** all values below are `MEASURED` at review time.

## 0. Workspace/runtime state observed

| Fact | Observed | Note |
| --- | --- | --- |
| branch | `integration/h3-a07-verified-adoption-20261005` | matches brief |
| `HEAD` | `98ce26c71cb0776027a3431d18df27bedcb3ffff` | matches brief; **not** ancestor of `origin/main` |
| `origin/main` | `078fd6f4b25cc1f684b16e249700e241b79cbe1c` | matches brief |
| local `main` | `8808b3de5ea914526833276a0e3fb29439c14ab9` | ancestor of `origin/main` (stale local ref; not used as evidence) |
| dirty entries | `git status --porcelain` → **231** lines (72 untracked) | **brief premise said 378 changed entries** — see D1 |
| read-only worktrees | `/tmp/vip-main-078fd6f4` = `078fd6f4b`; `/tmp/vip-base-eaa90f3b` = `eaa90f3b9`; `/tmp/vip-lane-b` = `eaa90f3b9`; `/tmp/vip-lane-c` = `eaa90f3b9`; `/tmp/vip-lane-d` = `078fd6f4b` | all present |

PR documents under review were read from the PR head commit itself (`git show 3b62824d:docs/...`).
The four files already extracted to `.review-193/pr193/` are **byte-identical (SHA-256) to the PR head blobs** — so that copy is a faithful source for the other lanes.

## 1. Checklist (claim | expected | observed | verdict)

| # | Claim | Expected | Observed | Verdict |
| --- | --- | --- | --- | --- |
| 1a | PR #193 `state OPEN`, `isDraft=true` | OPEN + draft | `"state":"OPEN"`, `"isDraft":true` | **VERIFIED** |
| 1b | PR #193 head = `3b62824d7ebf80efee6c7018ada978eacc93c91f` | exact | `headRefOid` exact; remote branch tip exact; 1 commit total | **VERIFIED** |
| 1c | PR #193 head immutable (not force-pushed since creation) | unchanged | `createdAt == updatedAt == 2026-10-25T13:32:45Z`; remote tip == head; exactly 1 commit | **VERIFIED** |
| 1d | PR #193 head → `main` ancestry | NOT ancestor (unmerged) | `merge-base --is-ancestor 3b62824d origin/main` → **NO** (also NO vs `HEAD`) | **VERIFIED** |
| 1e | PR base `eaa90f3b984bae84f97f0cb229521378b24b7717` | matches `baseRefOid` | exact match; is ancestor of head; is ancestor of `origin/main` | **VERIFIED** |
| 1f | Base staleness: how many commits `main` is ahead | count | `git rev-list --count eaa90f3b..origin/main` = **11** | **VERIFIED (11)** |
| 1g | PR diff touches exactly 4 docs paths | 4 | `git diff --name-status eaa90f3b 3b62824d` = exactly the 4 files below, all `A`, `+675 / −0` | **VERIFIED** |
| 1h | PR merge into current `main` clean or conflicted | clean | `git merge-tree --write-tree origin/main 3b62824d` → exit 0, single tree `f25cd4fbb718d13caab175300282c7a3b4770662`, no conflict list | **VERIFIED (clean)** |
| 2a | PR #160 merge `226cd3efa…` exists and is ancestor of `main` | yes | commit exists; ancestor of `origin/main` → YES | **VERIFIED** |
| 2b | `226cd3ef^1` = `fe2e5352a284f0ce39012eb42f062cd3a47681e2` | exact | parents = `fe2e5352…` / `40ce2594e2267c9acdbfce6e6e11a4c4ab9a1aa3` | **VERIFIED** |
| 2c | `git diff --stat 226cd3ef^1 226cd3ef` = 7 paths `+1311/−32` | exact | `7 files changed, 1311 insertions(+), 32 deletions(-)`; numstat files=7 `+=1311` `-=32` | **VERIFIED** |
| 2d | The 5 listed commits exist and belong to PR #160 | 5/5 | exactly the 5 non-merge commits in `fe2e535..40ce2594`, all ancestors of the merge and of `main` | **VERIFIED** |
| 2e | PR #160 did NOT touch `src/vip_fvs/cli.py`, `embedding.py`, `local_model.py`, `src/vip_fvs/local_semantic.py`, `model_profile.py`, `model_space.py` | none touched | all six **NOT-TOUCHED** (full 7-path list below) | **VERIFIED** |
| 3a | `refs/remotes/origin/preservation/vip-v1-post-v2-design-20261009` = `3586eeaa904fc5a2e6a2745078611886f482f3de` | exact | exact | **VERIFIED** |
| 3b | That commit's tree = `a7fbe1b0dd1aa6c1dbcc14fda77e16b9958e7d0c` | exact | `git rev-parse 3586eeaa^{tree}` = exact | **VERIFIED** |
| 3c | Ancestor of `main` | yes | YES (`git rev-list --count 3586eeaa..origin/main` = 390) | **VERIFIED** |
| 3d | No local branch, no tag | none | `git branch --points-at 3586eeaa` = empty; `git tag --points-at 3586eeaa` = empty; `refs/heads/preservation/vip-v1-post-v2-design-20261009` does not exist | **VERIFIED** (see D5 nuance) |
| 3e | Cited at `docs/INDEX.md` line 53 | line 53, exact SHA | `docs/INDEX.md:53` on `origin/main` **and** at PR base `eaa90f3b` contains `preservation/vip-v1-post-v2-design-20261009@3586eeaa904fc5a2e6a2745078611886f482f3de` | **VERIFIED (exactly :53)** |
| 4a | Owner backup ref = `17edacbe64983ae284f09a8386377200bf538ec3` exists | exact | exact; `refs/remotes/origin/backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe` | **VERIFIED** |
| 4b | Relation to `main` | ancestor? descendant? | **ancestor** of `origin/main` (`origin/main..17edacbe` = 0 commits; `17edacbe..origin/main` = **276**); NOT a descendant | **VERIFIED (ancestor)** |
| 4c | Untouched by PR #193 | untouched | ref still resolves to `17edacbe`; PR #193 adds only 4 docs files and cannot alter refs; `17edacbe` is an ancestor of the PR base | **VERIFIED** |
| 5a | 6 evidence-branch commits exist | 6/6 | 6/6 commits exist (`git cat-file -t` = commit) | **VERIFIED** |
| 5b | Each is NOT an ancestor of `main` | none | all six → NO (also NO vs workspace `HEAD`) | **VERIFIED** |
| 5c | Each lives on `origin/codex/*` branches, and the cited "review tip" is the branch tip | 3 branch tips | each is contained in **exactly one** remote ref, and the referenced review-tip commit **is that ref's tip** | **VERIFIED** |
| 5d | Producing commit vs review-tip commit distinction | producing adds artifacts, tip adds review | producing commits add the artifact files and are parents of the tips; tips add only `reviews/independent-review.md` | **VERIFIED** |
| 6a | `eb4603a0ad9a0409055b4f969d4a00704ecc0b42` (PR #161, Gate-2) | exists, ancestor of main | exists, ancestor, `gh`: PR #161 MERGED, merge commit exact, head `implementation/g2-reliability-workloads-20261025` | **VERIFIED** |
| 6b | `ab8a0ab3947ddf815e227724c0fa38c4775d5c07` (PR #162, Gate-3) | exists, ancestor | exists, ancestor, `gh`: PR #162 MERGED, head `implementation/g3-editing-qc-fvs-20261025` | **VERIFIED** |
| 6c | `f4fe83fdedccd211d23398a7987fec52b193900a` (PR #163, Gate-0) | exists, ancestor | exists, ancestor, `gh`: PR #163 MERGED, head `implementation/g0-diagnostic-product-20261025` | **VERIFIED** |
| 6d | Amendment-3 governance merge `dab471b7` | full SHA | `dab471b768811a7c1e3791e4f79de4539bd12d33` = "Merge PR #86: adopt VIP V2 Task 9 synthetic preparatory governance amendment"; ancestor of `origin/main` | **VERIFIED** |
| 7a | Pilot receipt `docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json` exists on `main` | present | present on `origin/main` (56 lines) | **VERIFIED** |
| 7b | PR attributes model/revision/weights/processor/space/device/rows/generation to that receipt | all match | **all match** (see §3) | **VERIFIED** |
| 7c | PR attributes "768-D" to that receipt | a dimension field | **receipt has no dimension field; the strings `768`/`dim`/`embedding_dim` occur nowhere in the file** | **REFUTED (over-attribution)** — see D2 |
| 8a | `gh pr checks 193` CI status | report | 5 checks, **all pass** (Gate-0 D1 targeted synthetic py3.11/3.14, GitGuardian, Synthetic smoke py3.11/3.14) | **VERIFIED (green)** |
| 8b | No review/approval state | 0 reviews | `reviews` = `[]`; `latestReviews` = `[]`; `reviewDecision` = `""` | **VERIFIED** |
| 8c | "no state that would make it mergeable" | not mergeable | **nuance:** `mergeable = "MERGEABLE"`, `mergeStateStatus = "CLEAN"`, `mergeCommit = null`, `isDraft = true`; `main` is **not protected** (`gh api …/branches/main/protection` → 404 "Branch not protected") | **PARTIAL** — see D6 |

## 2. Load-bearing exact outputs

### PR #193 (`gh pr view 193 --json …`)

```
{"additions":675,"baseRefName":"main","baseRefOid":"eaa90f3b984bae84f97f0cb229521378b24b7717",
 "changedFiles":4,"closed":false,"createdAt":"2026-10-25T13:32:45Z","deletions":0,
 "headRefOid":"3b62824d7ebf80efee6c7018ada978eacc93c91f",
 "isDraft":true,"mergeCommit":null,"mergeStateStatus":"CLEAN","mergeable":"MERGEABLE",
 "mergedAt":null,"number":193,"reviewDecision":"","state":"OPEN",
 "title":"docs(gate1): G1.1.4 representation baseline reconciliation (DO NOT MERGE)",
 "updatedAt":"2026-10-25T13:32:45Z"}
```

```
$ gh pr checks 193
Gate-0 D1 targeted synthetic / Python 3.11   pass  13s
Gate-0 D1 targeted synthetic / Python 3.14   pass  18s
GitGuardian Security Checks                  pass   1s
Synthetic smoke / Python 3.11                pass  24s
Synthetic smoke / Python 3.14                pass  21s
```

```
$ gh pr view 193 --json reviews,latestReviews
{"latestReviews":[],"reviews":[]}
$ gh pr view 193 --json commits --jq '.commits|length'
1
```

### PR #193 diff paths (`+675 / −0`)

```
A docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/INDEPENDENT_REVIEW.md
A docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/README.md
A docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/SOURCE_TEST_MAP.md
A docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/WBS_DELTA.md
4 files changed, 675 insertions(+)   # deletions 0
```

All four paths are **ABSENT** on `origin/main` (no collision), and `git merge-tree --write-tree origin/main 3b62824d` exits **0** with a single tree `f25cd4fbb718d13caab175300282c7a3b4770662` → **clean**.

### 11 commits `origin/main` is ahead of the PR base (`eaa90f3b..origin/main`)

```
078fd6f4b Merge pull request #195 …  3b20b264c docs(project): sync Gate0 CI repair…
2dc73b675 docs(wbs): place Gate0 CI subitem…  80fdcb774 docs(wbs): reconcile broad Gate0 CI…
f7c1759cb Merge pull request #192…  83753c0a0 Merge pull request #194…
6bb2f1660 docs(gate0): record G0.1.4 broad CI root-cause matrix…  f658b815c test(gate0): …
d5c223510 ci(gate0): add broad Gate-0 regression workflow…  4b7724f97 test(gate0): …
73f2af2bb docs(gate2): add G2.1.3 representative workload profile…
```

### PR #160 (all VERIFIED)

```
$ git rev-list --parents -n1 226cd3ef
226cd3efa3fba35011d68553914fcb26316fd460 fe2e5352a284f0ce39012eb42f062cd3a47681e2 40ce2594e2267c9acdbfce6e6e11a4c4ab9a1aa3
$ git diff --stat 226cd3ef^1 226cd3ef
 docs/…/2026-10-25-gate1-v2-representation-execution/GATE3_CLI_HANDOFF.md        | 110 +
 docs/…/2026-10-25-gate1-v2-representation-execution/README.md                   | 219 ++
 experiments/persistent_local_index/search.py                                    |  16 +-
 experiments/persistent_local_index/siglip2_native.py                            | 171 +-
 experiments/persistent_local_index/storage.py                                   |  47 +-
 experiments/persistent_local_index/tests/test_read_geometry_refusal.py          | 294 +
 experiments/persistent_local_index/tests/test_siglip2_session.py                | 486 +
 7 files changed, 1311 insertions(+), 32 deletions(-)
```

The 5 PR #160 change units (all ancestors of `226cd3ef` **and** of `origin/main`):

```
8bfa4b54ed7…  Fail closed on committed row/byte disagreement on read paths
4815ff0ce40…  Add guarded SigLIP2 native session source boundary
53d2872cd9a…  Unify committed-geometry invariant on every storage path
777798ae640…  docs: record Gate-1 V2 representation source execution and CLI handoff
40ce2594e22…  docs: record independent review dispositions for Gate-1 execution
```

Forbidden-path check (all `NOT-TOUCHED`): `src/vip_fvs/cli.py`, `experiments/persistent_local_index/embedding.py`, `experiments/persistent_local_index/local_model.py`, `src/vip_fvs/local_semantic.py`, `experiments/persistent_local_index/model_profile.py`, `experiments/persistent_local_index/model_space.py`.

### Preservation ref and Owner backup

```
$ git rev-parse refs/remotes/origin/preservation/vip-v1-post-v2-design-20261009
3586eeaa904fc5a2e6a2745078611886f482f3de
$ git rev-parse 3586eeaa^{tree}
a7fbe1b0dd1aa6c1dbcc14fda77e16b9958e7d0c
$ git merge-base --is-ancestor 3586eeaa origin/main && echo YES   → YES
$ git tag --points-at 3586eeaa    → (empty)
$ git branch --points-at 3586eeaa → (empty)
$ git show origin/main:docs/INDEX.md | sed -n '53p'
… The **exact post-design V1 branch is now preserved** at
`preservation/vip-v1-post-v2-design-20261009@3586eeaa904fc5a2e6a2745078611886f482f3de` …

$ git rev-parse refs/remotes/origin/backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe
17edacbe64983ae284f09a8386377200bf538ec3
$ git rev-list --count origin/main..17edacbe   → 0     (so 17edacbe is an ANCESTOR of origin/main)
$ git rev-list --count 17edacbe..origin/main   → 276
```

### Item 5 — the six `origin/codex/*` evidence commits (unmerged)

| Commit | Subject | Remote ref(s) containing | Is ref tip? | Ancestor of `main`? | Files added by the commit |
| --- | --- | --- | --- | --- | --- |
| `f8361c9ba39b924d8e41f7653289e9b57e9ff443` | docs: verify local VIP V1 artifact identity | `origin/codex/vip-v1-artifact-identity-verification-20261011` (only) | no (parent of tip) | **NO** | `artifact-identity.json`, `authority-reconciliation.md`, `report.md`, `runtime-identity.json` (parent `748818e86`) |
| `989c1bc6923833a11cfd11b7b756ef1f4ffbe192` | docs: record independent V1 identity review | same ref | **YES (tip)** | **NO** | `reviews/independent-review.md` only (parent `f8361c9ba`) |
| `7356a1ee3ea2778ea1485c6c66f5cc9bc4a60672` | docs: record bounded VIP V1 native runtime verification | `origin/codex/vip-v1-native-runtime-verification-20261011` (only) | no (parent of tip) | **NO** | `preflight.json`, `report.md`, `runtime-evidence.json`, `task0-impact.json` (parent `748818e86`) |
| `634bfed47aec8464c8ca61b15c376f2950c21060` | Add independent V1 runtime evidence review | same ref | **YES (tip)** | **NO** | `reviews/independent-review.md` only (parent `7356a1ee3`) |
| `e77690b9bd5b792cfac198e58946fa14b756d9b4` | docs: freeze current VIP V1 runtime baseline | `origin/codex/vip-v1-current-runtime-baseline-20261011` (only) | no (parent of tip) | **NO** | `report.md`, `runtime-inventory.json`, `runtime-lock-assessment.json`, `task0-f07-impact.json`, `transformers-warning-source.md` (parent `748818e86`) |
| `ce3f570016f3f13e9091fb6989f3a9d3ea783c7d` | docs: add independent V1 runtime baseline review | same ref | **YES (tip)** | **NO** | `reviews/independent-review.md` only (parent `e77690b9b`) |

Branch tips confirmed: `origin/codex/vip-v1-artifact-identity-verification-20261011` = `989c1bc69…`, `origin/codex/vip-v1-native-runtime-verification-20261011` = `634bfed47…`, `origin/codex/vip-v1-current-runtime-baseline-20261011` = `ce3f57001…`.

**Verdict on item 5 (Lead's explicit question):** the six commits are **genuinely unmerged** — none is an ancestor of `origin/main` or of the workspace `HEAD`, and each is reachable only through its own `origin/codex/*` evidence branch. The "producing commit vs review-tip commit" attribution in PR #193 §5 is **exactly correct**: each producing commit adds the named artifact JSON(s) on a parent of `748818e867ce08ccc2367bad21df7d83eaf51d70` (source main at 2026-10-11, which *is* an ancestor of `main`), and each review tip is a direct child adding only `reviews/independent-review.md`, and is the branch tip.
**What they attest (read from the artifacts themselves):**
- `artifact-identity.json` — V1 **artifact identity / provenance only**: `disposition = V1_ARTIFACT_IDENTITY_VERIFIED`; seven-file SHA-256 rehash (`model.safetensors` `2c63cb7d…`, 812,672,320 B; `config.json` `cd85b3d2…`; `preprocessor_config.json` `d11ccb80…`; `tokenizer.json` `c6e405cb…`; `tokenizer_config.json` `d6423dae…`; `special_tokens_map.json` `2b6a1ff6…`; `spiece.model` `1e5036be…`), `processor_digest_sha256 = 4806b21b…`, `semantic_space_id_recomputed = 3840a0f4…` (match `true`), revision `7fd15f06…`, 768 dim/float32/l2. It records **no** inference.
- `runtime-evidence.json` — one **bounded native MPS pass**: 1 in-memory PIL synthetic image (224×224, RGB) + 1 synthetic text, both `[1,768]` float32, `finite=true`, `zero_norm=false`, `l2_norm=0.99999994…`, device `mps`, `network_requests=0`, `model_download=false`, `protected_media_access=false`, `HF_HUB_OFFLINE/TRANSFORMERS_OFFLINE=1`, `evidence_class=MEASURED`, `execution_result=PASS`. **No real media, no V2, no benchmark.**
- `runtime-inventory.json` — host **runtime inventory only** (Python stdlib distribution metadata; ffmpeg/ffprobe 9.0.2 build identity etc.); explicitly "no package imports, model load, tensor access, inference, install, or environment mutation".
None of the three is a current-runtime, current-base, or benchmark attestation; all are dated 2026-10-11, i.e. **before** PR #160 (`226cd3ef`, merged 2026-10-24T23:16:52Z) changed `storage.py`/`search.py`.

### Item 6 — gate merges (`gh` cross-check)

| Claim | SHA | `gh` PR | Merge commit | Ancestor of `main` |
| --- | --- | --- | --- | --- |
| PR #161 Gate-2 | `eb4603a0ad9a0409055b4f969d4a00704ecc0b42` | #161 MERGED `2026-10-24T23:17:18Z` | exact | YES (parents `226cd3ef` + `53d8a3c1d`) |
| PR #162 Gate-3 | `ab8a0ab3947ddf815e227724c0fa38c4775d5c07` | #162 MERGED `2026-10-24T23:18:13Z` | exact | YES (parents `f4fe83fd` + `2b0ce5b17`) |
| PR #163 Gate-0 | `f4fe83fdedccd211d23398a7987fec52b193900a` | #163 MERGED `2026-10-24T23:17:49Z` | exact | YES (parents `eb4603a0` + `4436c484b`) |
| Amendment-3 governance (`dab471b7…`) | `dab471b768811a7c1e3791e4f79de4539bd12d33` | #86 MERGED `2026-10-17T02:02:17Z` | exact | YES |

## 3. Item 7 — historical pilot receipt vs PR #193 attributions

File: `docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json` (present on `origin/main`).

| PR #193 §5 attribution | Receipt value | Verdict |
| --- | --- | --- |
| model `google/siglip-base-patch16-224` | `model.identity = "google/siglip-base-patch16-224"` | MATCH |
| revision `7fd15f06…` | `model.revision = 7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` | MATCH |
| weights `2c63cb7d…` | `model.weights_sha256 = 2c63cb7d1f2e95ba…2c2af8` | MATCH |
| processor `4806b21b…` (per §5 "processor identity as above") | `model.processor_digest = 4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980` | MATCH |
| device MPS | `model.device = "mps"` | MATCH |
| 59 rows | `index.rows = 59`, `row_range = [0,59]` | MATCH |
| generation `648dd739…` | `index.generation_id = 648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508` | MATCH |
| space `3840a0f4…` | `index.space_id = 3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a` | MATCH |
| **"768-D"** | **no `dim` / `dimension` / `embedding_dim` key; the literal `768` appears nowhere in the file** | **NOT PRESENT (over-attribution)** |

Also confirmed, per PR #193 §13 convention: `7fd15f06…`, `648dd739…`, `3840a0f4…` are **not** Git objects (`git cat-file -t` → fatal), so the "model revision, not a Git commit" note is correct.

## 4. Discrepancies (exact terms)

- **D1 — dirty-state premise mismatch (non-load-bearing).** Brief premise: "378 changed entries". Observed: **231** `git status --porcelain` lines (**72** untracked). No repo state was altered by this lane.
- **D2 — REFUTED (minor over-attribution): "768-D" attributed to the pilot receipt.** PR #193 §5 says the receipt "records … 59 rows, 768-D, generation `648dd739…`, space `3840a0f4…`". The receipt records rows/generation/space but **no dimension field**, and `768` does not occur in the file. The 768 dimension is derivable from `model.identity`/`space_id` (and is correct per `model_profile.py`), but it is **not a receipt-recorded value**. Everything else in that sentence matches exactly. Suggested correction: "…records … 59 rows, generation `…`, space `…` (dimension 768 follows from the model identity/space, not recorded in the receipt)".
- **D3 — base staleness framing (expected, but material for merge).** The PR's own §13 states "`origin/main` == worktree HEAD == `eaa90f3b9…`"; that was true at authoring but `origin/main` is now `078fd6f4b`, **11 commits ahead** of the PR base. PR #193 is therefore a stale-base document PR (still cleanly mergeable).
- **D4 — "no local branch" for the preservation ref (wording only).** VERIFIED in the strict sense: no ref `refs/heads/preservation/vip-v1-post-v2-design-20261009` and nothing *points at* `3586eeaa` locally (`git branch --points-at` empty, `git tag --points-at` empty). However 600 local branches *contain* the commit in their history, and an unrelated local branch `preservation/g2-f02-admin-dirty-20261023-v1` exists (points at `27dc1d18`). Claim is accurate only when read as "no local branch for this ref".
- **D5 — item 8 phrasing: "no review/approval state that would make it mergeable" is technically inverted as written.** There are indeed **no reviews and no approval** (`reviews=[]`, `reviewDecision=""`), but GitHub reports `mergeable=MERGEABLE` / `mergeStateStatus=CLEAN`, and `main` has **no branch protection** (`gh api …/branches/main/protection` → HTTP 404 "Branch not protected"). The only things preventing merge are `isDraft=true` + the PR's own title "(DO NOT MERGE)" + absent human approval — **not** a merge conflict and **not** a CI failure (5/5 checks pass). Disposition should therefore rest on draft status / absent approval, not on "not mergeable".

## 5. Lane A verdict

Items **1, 2, 3, 4, 5, 6** are **VERIFIED** in full (with the wording nuances D3/D4). Item **7** is **VERIFIED except one over-attributed field** (768-D, D2). Item **8** is **PARTIAL**: CI all-green and no reviews/approval (VERIFIED), but "would not be mergeable" is wrong as phrased — the PR is technically `MERGEABLE`/`CLEAN` and `main` is unprotected (D5). **Item 5 conclusion:** the unmerged `codex/*` receipts are truly unmerged (non-ancestors of `main`), the producing/review-tip attribution is exactly right, and they attest **bounded V1 provenance identity + one synthetic-input native MPS pass + a host runtime inventory from 2026-10-11** — they are not current-base, not real-media, and not benchmark evidence.
