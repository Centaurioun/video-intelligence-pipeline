# LANE A — Git / Lineage / Scope (Gate-3 functional acceptance reconciliation)

**Lane:** A (GIT / LINEAGE / SCOPE) — READ-ONLY.
**Mode:** read-only. No file in `video-intelligence-pipeline-functional-v1` or
`video-intelligence-pipeline` was created, modified or deleted. The only write is this memo.
No subagents spawned.
**Date of lane run:** 2026-09-15 (local session clock).
**Repo common dir:** `/Users/yusuf/Repos/video-intelligence-pipeline/.git`
**Candidate worktree inspected:** `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`
**Branch:** `experiment/gate3-functional-prototype-v1`
**Worktree HEAD (exact SHA):** `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`
**Scope of judgement:** functional scope / lineage / identity only. Security hardening and
adversarial-authority questions are explicitly **out of scope** for this lane.

---

## 1. Exact command + observed output log

All commands run with `cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1` unless a
`git -C` prefix is shown. Outputs trimmed to the observed evidence.

### C1 — worktree / branch identity and status

```
$ git rev-parse HEAD
dadbcfc4be1f397e5966fd8e8d68a079d93c67b1
$ git rev-parse --abbrev-ref HEAD
experiment/gate3-functional-prototype-v1
$ git status --porcelain            # (full untracked listing, --untracked-files=all)
?? docs/gate3/evidence/container-measurement.json
?? docs/gate3/evidence/discriminating-vfr-report.json
?? docs/gate3/evidence/lease-evidence.json
?? docs/gate3/evidence/module-execution-records.json
?? docs/gate3/evidence/receipt.json
?? docs/gate3/evidence/staging-set.json
?? docs/gate3/evidence/verification-report.json
?? docs/gate3/evidence/verify-fixture/verify.mp4
?? docs/gate3/implementation-receipt.md
?? docs/gate3/run-manifest.json
$ git rev-parse --git-common-dir
/Users/yusuf/Repos/video-intelligence-pipeline/.git
```

Observed: **no modified or staged file** — tracked tree fully clean; the only untracked state is
`docs/gate3/` (10 files, 96 KiB total; `evidence/verify-fixture/verify.mp4` is 538 bytes).

### C2 — object existence and type (claim 1)

```
$ for s in d367652… 1eddef9… dadbcfc…; do printf '%s -> ' "$s"; git cat-file -t "$s"; done
d36765212ecb34e0aa7565998b47969a2253d67e -> commit
1eddef9e31c705f3e07bf55b3de95f8807d1a1ab -> commit
dadbcfc4be1f397e5966fd8e8d68a079d93c67b1 -> commit
```

### C3 — ancestry (claim 2)

```
$ git merge-base --is-ancestor d367652… 1eddef9… ; echo "exit=$?"
exit=0
$ git merge-base --is-ancestor 1eddef9… dadbcfc… ; echo "exit=$?"
exit=0
```

### C4 — commit sequence (claim 3)

```
$ git log --format='%H %h %P %ad %s' --date=short d367652…dadbcfc
dadbcfc… dadbcfc 1eddef9… 2026-09-15 docs(gate3): finalize the functional-prototype handoff for FINAL_FUNCTIONAL_CODE_SHA 1eddef9
1eddef9… 1eddef9 f8b031d… 2026-09-15 refactor(gate3): ground the prototype harness in production FR-13 and the production render seam
f8b031d… f8b031d dde6045… 2026-09-15 docs(gate3): functional-prototype completion handoff (docs-only)
dde6045… dde6045 d367652… 2026-09-15 fix(gate3): half-open reverse resolution + honest-chain prototype runner
```

Linear, single-parent chain, exactly the four commits above on top of `d367652`. Per-commit
name-status (`git show --name-status`):

| Commit | Date | Files (status) |
| --- | --- | --- |
| `d367652` (base) | 17:58:17 +0300 | M `docs/agent-runs/…/gate3_static_checks.py`, M `…/T22-T24.md`, M `tests/gate3/test_fx_fr07_manifest_completeness.py`, M `tests/gate3/test_gen2_r3_receipt_run_integrity.py`, M `tests/gate3/test_gen2_r7_integration_seams.py` |
| `dde6045` (R1 + harness) | 18:39:34 | A `src/gate3/functional_prototype.py`, M `src/gate3/render_adapter.py`, A `tests/gate3/test_functional_prototype_runner.py`, A `tests/gate3/test_reverse_resolution_half_open_boundary.py` |
| `f8b031d` (handoff v1) | 18:42:08 | A `docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md` |
| `1eddef9` (review integration) | 18:44:57 | M `src/gate3/functional_prototype.py`, M `tests/gate3/test_functional_prototype_runner.py`, M `tests/gate3/test_reverse_resolution_half_open_boundary.py` |
| `dadbcfc` (EVIDENCE_HEAD) | 18:46:36 | M `docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md` |

### C5 — docs-only head (claim 4)

```
$ git diff --name-status 1eddef9… dadbcfc…
M	docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md
```

`git show dadbcfc --stat` → `1 file changed, 149 insertions(+), 114 deletions(-)`, doc only.
Comment body itself asserts "Additive and docs-only over 1eddef9…". Matches observation.

### C6 — complete changed-path set base..final-code (claim 5)

```
$ git diff --name-status d367652… 1eddef9…
A	docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md
A	src/gate3/functional_prototype.py
M	src/gate3/render_adapter.py
A	tests/gate3/test_functional_prototype_runner.py
A	tests/gate3/test_reverse_resolution_half_open_boundary.py
$ git diff --name-status d367652… dadbcfc        # identical 5 paths
$ git diff --numstat d367652… dadbcfc
278  0  docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md
663  0  src/gate3/functional_prototype.py
  8  1  src/gate3/render_adapter.py
223  0  tests/gate3/test_functional_prototype_runner.py
115  0  tests/gate3/test_reverse_resolution_half_open_boundary.py
```

Exactly the four claimed code/test paths plus the handoff document; nothing else. All text files.

### C7 — R1 diff hunk (claim 6)

```
$ git show dde6045 -- src/gate3/render_adapter.py
@@ -337,7 +337,14 @@ class SyntheticRenderAdapter:
         for segment in out.get("segments") or []:
             lo=int(segment["timeline_start_ticks"]);hi=int(segment["timeline_end_ticks"])
-            if lo<=int(frame)<=hi:
+            # FR-13 / placement.py:12: every TimelinePlacement is frozen to endpoint_semantics
+            # "half_open", so a placement owns [lo, hi) and the boundary tick hi belongs to the NEXT
+            # placement on the track (or to nothing when this is the final placement).  An inclusive
+            # upper bound mis-attributed that shared boundary tick to the earlier placement, which is
+            # a wrong reverse mapping: with contiguous placements [0,100) and [100,200) the rendered
+            # coordinate 100 resolved to placement 1, and coordinate 200 -- outside every half-open
+            # placement -- still resolved to placement 2.
+            if lo<=int(frame)<hi:
```

`dde6045 --stat -- src/gate3/render_adapter.py` → `1 file changed, 8 insertions(+), 1 deletion(-)`.
The **predicate change itself is one line** (`lo<=frame<=hi` → `lo<=frame<hi`); the other 7 added
lines are the authority comment. Total `render_adapter.py` change across base..final is the same
8 insertions / 1 deletion — the file was touched by exactly one commit.

R2/R3 confinement: the only commits that ever touch `src/gate3/functional_prototype.py` are
`dde6045` (A) and `1eddef9` (M), and `1eddef9` touches only
`src/gate3/functional_prototype.py` + the two prototype test files:
`3 files changed, 91 insertions(+), 50 deletions(-)`. Content markers of the claimed R2/R3
corrections are present in the `1eddef9` diff (`check_no_overlap` gate replacing a harness-local
overlap predicate, production plan/placement records, `harness-local:` chain-step naming,
`MODULE_EXECUTION_RECORD*` inventory-driven refusal). The observed path confinement matches the
handoff §3 claim.

### C8 — canonical contract blob (claim 7)

The blob is defined in-repo as the **git blob object id (= git hash-object) of
`docs/architecture/CANONICAL_CONTRACTS.md`**. Definition found at
`src/gate3/verify.py:8` (`CONTRACT_BLOB=…`, `CONTRACT_REL="docs/architecture/CANONICAL_CONTRACTS.md"`)
with `canonical_contract_blob_digest()` computing `sha1(b"blob <len>\0" + bytes)`, and at
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py:42-43`
(`CANONICAL_CONTRACT_PATH`/`CANONICAL_CONTRACT_BLOB`) with `blob_sha1()` using the same
`sha1(b"blob %d\0" % len(data) + data)` construction. Pinned expectation
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.

```
$ git rev-parse d367652:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git rev-parse 1eddef9:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git rev-parse dadbcfc:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git hash-object docs/architecture/CANONICAL_CONTRACTS.md          # worktree bytes
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ python3 -c "import hashlib,pathlib; p=pathlib.Path('docs/architecture/CANONICAL_CONTRACTS.md'); d=p.read_bytes(); print(len(d), hashlib.sha1(b'blob %d\0'%len(d)+d).hexdigest(), hashlib.sha256(d).hexdigest())"
9755 c0b665d70b311dd98b7ff9f4f564b2d5750ed17b 87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa
$ git diff d367652… 1eddef9… -- docs/architecture/CANONICAL_CONTRACTS.md | wc -l
0
```

I did **not** execute `gate3_static_checks.py` (out of the read-only lane's remit and it is a
repo-writing surface); the blob was recomputed independently by two independent surfaces
(`git rev-parse <rev>:<path>` and a from-bytes Python `sha1("blob N\0"+data)`).

### C9 — schemas / architecture / gates diff (claim 8)

```
$ git diff --name-status d367652… 1eddef9… -- schemas/ docs/architecture/ docs/gates/
A	docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md
```

`schemas/` exists as a tracked top-level directory; zero changes. `docs/architecture/` zero changes.
`docs/gates/` only the new handoff file. Nothing else anywhere (see C6, full-tree diff).

### C10 — provider / model / network egress (claim 9)

```
$ grep -nE "import (socket|urllib|http|requests|httpx|ssl|ftplib|telnetlib|smtplib)|requests\.|urlopen|http://|https://" src/gate3/functional_prototype.py src/gate3/render_adapter.py
(no match; exit 1)
$ grep -n "subprocess.run" src/gate3/functional_prototype.py
105: subprocess.run(["git", "rev-parse", "HEAD"], …)          # read-only git
119:212:251: subprocess.run([ffmpeg/ffprobe/interpreter …])   # local tools only
$ grep -n '\["git"' src/gate3/functional_prototype.py tests/gate3/*.py
src/gate3/functional_prototype.py:105:  ["git", "rev-parse", "HEAD"]   # only git call, read-only
```

Imports of the new module: `argparse, hashlib, json, pathlib, shutil, subprocess, sys, fractions`
plus local `gate3.*` modules. Subprocess targets are local `git rev-parse`, local `ffmpeg`/`ffprobe`
(resolved via `shutil.which`), and a local `python3 -c` re-read of the manifest. No socket/HTTP/
provider-SDK/model-runtime surface. The `+`-side diff scan showed no `requests|urllib|httpx|
openai|anthropic|gemini|deepseek|twelvelabs|api_key|boto3` occurrences; only the words
`ffmpeg`/`subprocess` and documentation strings stating provider non-claims.

### C11 — generated binary media committed (claim 10)

```
$ git log --diff-filter=A --name-only --format='-- %h %s' d367652…dadbcfc
-- f8b031d docs(gate3): functional-prototype completion handoff (docs-only)
docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md
-- dde6045 fix(gate3): half-open reverse resolution + honest-chain prototype runner
src/gate3/functional_prototype.py
tests/gate3/test_functional_prototype_runner.py
tests/gate3/test_reverse_resolution_half_open_boundary.py
$ git diff --name-status d367652… dadbcfc | grep -Ei '\.(mp4|mov|mkv|bin|wav|mp3|aac|jpg|jpeg|png|gif|webp|h264|hevc|zip|pt|onnx|safetensors|gguf|db|sqlite)$'
(no match; exit 1)
```

The three added files in the whole range are `.md`/`.py` only; `--numstat` shows text line counts
for all five changed paths. The generated/decodable media lives under `.gate3-artifacts/` and
(per handoff §2/§7) is deliberately not committed. The only binary-ish file in the worktree,
`docs/gate3/evidence/verify-fixture/verify.mp4` (538 B), is **untracked** (see C1/C12).

### C12 — HEAD vs FINAL_FUNCTIONAL_CODE_SHA for tracked functional bytes (claim 11)

```
$ git diff --stat 1eddef9… -- src/gate3/ tests/gate3/
(empty; exit 0)
$ git diff --name-status 1eddef9… HEAD
M	docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md
```

So the tracked `src/gate3/**` and `tests/gate3/**` bytes at HEAD (`dadbcfc`) are **identical** to
`1eddef9`; the only difference between the reviewed worktree HEAD and `FINAL_FUNCTIONAL_CODE_SHA`
is the handoff document.

`docs/gate3/` assessment: not ignored (`git check-ignore -v docs/gate3/evidence/verify.mp4
docs/gate3/run-manifest.json` → exit 1, no rule), not in any commit, and the handoff itself declares
it in §2 row "Artifact convention": *"`docs/gate3/**` is the authoritative runner's local-only
output directory and is deliberately kept untracked"*. All ten paths are exactly the outputs written
by `scripts/run-gate3-suite.sh` / `scripts/make-gate3-receipt.py` (both referenced in the tracked
tree, e.g. `src/gate3/runmanifest.py:166 COLLECTION_REL_PATH="docs/gate3/evidence/module-execution-records.json"`).
Conclusion: **local-only runtime output, not part of the committed code candidate.** Caveat: its
presence is *not* inert — `tests/gate3/test_suite_budget.py::test_persisted_evidence_if_present`
skips only while `docs/gate3/evidence/lease-evidence.json` is absent and executes (asserting
`resource_failure is None`, disk ≤ 256 MiB, children ≤ 1) once it exists; the handoff §6 skip-count
note states this explicitly, so this is documented, not silent.

**Runtime-evidence freshness observation (contradiction candidate).** File mtimes in the untracked
directory are bimodal: four artifacts are from the handoff's run (18:45:34) and four were
**regenerated 18:53:21–18:53:26**, i.e. *after* `dadbcfc` was committed (18:46:36):

| Untracked artifact | mtime | sha256 prefix | Handoff §6 digest (L216-223) | Match |
| --- | --- | --- | --- | --- |
| `docs/gate3/run-manifest.json` | 18:53:22 | `7131edbf…` | `4efcc576…` | **NO** |
| `docs/gate3/evidence/receipt.json` | 18:45:34 | `14331157…` | `14331157…` | yes |
| `docs/gate3/evidence/module-execution-records.json` | 18:53:22 | `e286227d…` | `2a468e30…` | **NO** |
| `docs/gate3/evidence/lease-evidence.json` | 18:53:21 | `ce6177e8…` | `8a8b8b69…` | **NO** |
| `docs/gate3/evidence/verification-report.json` | 18:53:26 | `e8629ccd…` | `3716a3e3…` | **NO** |
| `docs/gate3/evidence/container-measurement.json` | 18:45:34 | `86dd06c5…` | `86dd06c5…` | yes |
| `docs/gate3/evidence/discriminating-vfr-report.json` | 18:45:34 | `5b644810…` | `5b644810…` | yes |
| `docs/gate3/implementation-receipt.md` | 18:45:34 | `221389e2…` | `221389e2…` | yes |

The handoff digests are raw file sha256 values (verified where they match). A **later** suite run
therefore rewrote the run manifest, module-execution collection, lease evidence and
verification report. Consequently the on-disk run manifest now binds
`tool_runtime_observations.candidate_revision = dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (the
docs-only HEAD), **not** `1eddef9` as handoff §6 row 2 reports; the current
`module-execution-records.json` likewise carries `candidate_revision: dadbcfc…`. The 18:45
`receipt.json` still binds `candidate_sha = 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` with
`m3_would_be_claimable: true`, `m3_blocked_by: null`, and its internal
`module_execution_digest = 2a468e30…`/`container_measurement_digest = 86dd06c5…` match the handoff
digests. Because `git diff 1eddef9 -- src/gate3/ tests/gate3/` is empty, the later run tested
byte-identical functional code; the divergence is a local-evidence-freshness fact, not a code-scope
fact. This is the **only** place where the handoff's recorded local evidence is not reproducible
from the current untracked files.

### C13 — canonical `main` untouched / branch unrelated (claim 12)

```
$ git -C /Users/yusuf/Repos/video-intelligence-pipeline rev-parse HEAD
d7ad5a66dec14524de330384fba981b90d62e069
$ git -C … rev-parse --abbrev-ref HEAD
main
$ git -C … rev-parse origin/main
bcdffb5cdd70abe65b4e53034b0fed623e98d6b1
$ git -C … merge-base --is-ancestor dadbcfc… main ; echo $?          -> 1
$ git -C … merge-base --is-ancestor dadbcfc… origin/main ; echo $?   -> 1
$ git -C … branch -a --contains dadbcfc…
+ experiment/gate3-functional-prototype-v1
$ git -C … rev-list --left-right --count main...origin/main
0	1
$ git -C … log --oneline main..origin/main
bcdffb5 docs: capture sealed challenge skill source dossier
$ git -C … cat-file -e main:src/gate3/functional_prototype.py ; echo $?
fatal: path 'src/gate3/functional_prototype.py' does not exist in 'main'   (exit 128)
$ git -C … worktree list | grep functional-v1
/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1  dadbcfc [experiment/gate3-functional-prototype-v1]
```

`dadbcfc` (and `d367652`) are on **no** main line; the functional branch is a separate worktree
branch (`+`, checked out). Canonical `main` HEAD is exactly the `d7ad5a6…` the handoff §1 claims,
and `main` contains no functional-prototype file. `main` is behind `origin/main` by exactly one
**docs** commit ("docs: capture sealed challenge skill source dossier") — pre-existing repository
sync state, not attributable to this candidate. No `functional-v1` ref appears in
`refs/remotes/origin`.

### C14 — corroborating static counts (context for handoff §5/§6)

```
$ git ls-tree -r --name-only 1eddef9 tests/gate3 | grep -c 'test_.*\.py$'      -> 97
$ git grep -c "def test_" 1eddef9 -- tests/gate3 | awk -F: '{s+=$NF} END{print s}'  -> 888
$ git show 1eddef9:tests/gate3/test_reverse_resolution_half_open_boundary.py | grep -c "def test_"  -> 7
$ git show 1eddef9:tests/gate3/test_functional_prototype_runner.py | grep -c "def test_"           -> 11
$ git rev-parse experiment/gate3-authority-protocol-v1
edd47326f8c0ebe2ce9ed1a8034bcdca690a7aa7
```

`7 + 11 = 18` new controls as claimed; 97 modules / 888 `def test_` reconcile statically. Authority
branch tip matches handoff §1 (`edd4732…`).

---

## 2. Per-claim classification

| # | Claim | Class | Basis |
| --- | --- | --- | --- |
| 1 | All three reported SHAs exist locally; type `commit` | **VERIFIED** | C2 (`git cat-file -t` ×3) |
| 2 | `1eddef9` descends from `d367652`; `dadbcfc` descends from `1eddef9` | **VERIFIED** | C3 (`merge-base --is-ancestor` exit 0 both) |
| 3 | Sequence `d367652 → dde6045 → f8b031d → 1eddef9 → dadbcfc`, with per-commit name-status | **VERIFIED** | C4 (`git log %P` shows linear single-parent chain; `git show --name-status` per commit) |
| 4 | `dadbcfc` is documentation-only relative to `1eddef9` | **VERIFIED** | C5 (`git diff --name-status 1eddef9..dadbcfc` = 1 modified doc) |
| 5 | base..final-code touches exactly the four code/test paths + the handoff doc, nothing else | **VERIFIED** | C6 (`git diff --name-status` / `--numstat` full-tree, 5 paths) |
| 6a | R1 = one-line half-open predicate fix in `render_adapter.resolve_output_frame` | **VERIFIED** | C7 (exact hunk `-if lo<=int(frame)<=hi:` → `+if lo<=int(frame)<hi:`; note the commit adds 8 lines total = predicate + 7-line authority comment) |
| 6b | R2/R3 changes confined to `src/gate3/functional_prototype.py` + its tests | **VERIFIED** | C7 (only `dde6045`/`1eddef9` touch that module; `1eddef9` touches only it + the two test files); path-level verified from committed artifacts |
| 6c | "7 R1 controls" at the final SHA (handoff §3/§5) | **VERIFIED** | C14 (`def test_` = 7 in the boundary test at `1eddef9`). **Note:** commit message `dde6045` says "6 controls" — superseded by the later `1eddef9` edit; not a final-SHA contradiction. |
| 7 | Canonical contract blob is `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` and unchanged base→final | **VERIFIED** | C8 — computed independently two ways (`git rev-parse <rev>:docs/architecture/CANONICAL_CONTRACTS.md` = `c0b665d7…` at `d367652`, `1eddef9`, `dadbcfc`, and worktree; Python `sha1("blob 9755\0"+bytes)` = same; zero-line diff). Blob definition located in `src/gate3/verify.py:8` + `gate3_static_checks.py:42/263`. |
| 8 | `schemas/`: no change; `docs/architecture/`: no change; `docs/gates/`: only the new handoff | **VERIFIED** | C9 |
| 9 | No provider/model/network egress code in the changed set | **VERIFIED** | C10 (no network imports; subprocess limited to read-only `git rev-parse`, local ffmpeg/ffprobe, local python re-read) |
| 10 | No generated binary media committed anywhere in `d367652..dadbcfc` | **VERIFIED** | C11 (added files are 3 text paths; extension scan empty; numstat text) |
| 11a | Worktree HEAD = `dadbcfc`, branch, untracked state recorded exactly | **VERIFIED** | C1 |
| 11b | Tracked `functional_prototype.py`/`render_adapter.py` bytes at HEAD == `1eddef9` | **VERIFIED** | C12 (empty `git diff 1eddef9 -- src/gate3/ tests/gate3/`) |
| 11c | Untracked `docs/gate3/` is local-only runtime output, not part of the code candidate | **VERIFIED** | C12 (untracked, not ignored, produced by tracked runners, declared untracked in handoff §2); **caveat**: it silently flips `test_suite_budget.test_persisted_evidence_if_present` from skip→execute (documented in handoff §6) |
| 11d | Handoff §6 recorded local artifact digests / "candidate_revision=1eddef9" reproducible from local evidence | **PARTIALLY_VERIFIED** | C12 — 4/8 digests match (all 18:45:34 artifacts incl. the `1eddef9`-bound `receipt.json`); run-manifest, module-execution-records, lease-evidence and verification-report were regenerated at 18:53 and their run manifest now binds `candidate_revision=dadbcfc` (docs-only HEAD). Established from runtime (untracked) evidence, not from committed artifacts. Code bytes identical, so no functional impact. |
| 12 | No mutation/push of canonical `main`; functional branch unrelated; `dadbcfc` not on `main` | **VERIFIED** | C13 (`dadbcfc` ancestor of `main`/`origin/main` exit 1; branch containment only `experiment/gate3-functional-prototype-v1`; `main` HEAD `d7ad5a6…`; no functional file on `main`) |

**Committed-artifact vs runtime-evidence boundary.** Claims 1–10 and 11a–11c, 12 are established
purely from committed Git objects plus the worktree filesystem (deterministic, re-runnable). The
functional-execution results of handoff §4/§6/§7/§8 (F1/F2/F3 numbers, 888 tests passing, 97/97
modules, media decodes, rendered digests) are **runtime evidence only** — they live in the untracked
`docs/gate3/**` + `.gate3-artifacts/**` surfaces and in the handoff text; this lane did not re-execute
any suite or prototype (read-only, and no test was run), so those numbers are `NOT_OBSERVED` by me,
and the freshest on-disk run artifact is now a later re-run than the handoff documents (claim 11d).

## 3. Contradictions / notes for the reconciliation

1. **Only substantive discrepancy:** the untracked local evidence is partly a *later* run. Four
   artifacts (run-manifest, module-execution-records, lease-evidence, verification-report) have
   mtimes 18:53:21–18:53:26 vs the handoff finalize commit 18:46:36, their sha256 no longer matches
   the handoff §6 recorded digests, and the current run manifest's `candidate_revision` is
   `dadbcfc` (docs-only HEAD) rather than `1eddef9`. The handoff-declared `1eddef9`-bound
   `receipt.json` (18:45:34) survives and matches its recorded digest. No committed byte is affected
   (`git diff 1eddef9 -- src/gate3/ tests/gate3/` is empty).
2. **Minor internal inconsistency in the base artifacts:** `dde6045`'s commit message counts "6
   controls" in the boundary test; the final test file at `1eddef9` has 7 (handoff §3/§5 say 7).
   Resolved in favour of the handoff; no code-scope impact.
3. **Canonical sync observation (not candidate-attributable):** `video-intelligence-pipeline` `main`
   is 1 commit behind `origin/main` (`bcdffb5`, docs-only). `main` itself is exactly the `d7ad5a6…`
   the handoff cites, and no functional-branch ref exists on the remote.

---

LANE_A_VERDICT: CLEAN — every in-scope lineage/scope claim checks out from committed Git objects
(3 SHAs exist as commits; `d367652 → dde6045 → f8b031d → 1eddef9 → dadbcfc` linear; `dadbcfc`
docs-only over `1eddef9`; changed set exactly the 4 code/test paths + handoff doc; canonical
contract blob `c0b665d7…` unchanged; `schemas/`+`docs/architecture/` untouched; no provider/model/
network code; no committed binary media; HEAD functional bytes == `1eddef9`; `dadbcfc`/`d367652`
not on `main`); the smallest reason for the verdict is that the only deviation found is the
local-only, untracked `docs/gate3/**` evidence having been regenerated after the handoff
(run-manifest now binds `dadbcfc`, 4/8 recorded digests stale), which affects no committed byte of
the candidate under review.
