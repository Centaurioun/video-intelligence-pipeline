# RC4 — Independent State / Review-Completeness Certification (Gate-0 Stage-B C² v3 reproducibility-recovery design remediation)

**Role:** INDEPENDENT CERTIFIER (not a remediator). `REVIEW_ONLY`.
**Result: `STATE_AND_REMEDIATION_NOT_CERTIFIED`** — see §11.

---

## 0. Preflight tuple (recorded verbatim, before any substantive work)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/RC4-state-review-completeness
branch=agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC4-state-review-completeness
base_sha=e241d4ee5018c93a2da1fb69274e842c5aed7ce0
head_sha=e241d4ee5018c93a2da1fb69274e842c5aed7ce0   (== base_sha at start: YES)
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC4-state-review-completeness.md
```

Observed:

```
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/RC4-state-review-completeness
$ git rev-parse HEAD
e241d4ee5018c93a2da1fb69274e842c5aed7ce0
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/RC4-state-review-completeness
$ git rev-parse --show-toplevel
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recert-20260920/lanes/RC4-state-review-completeness
$ git status --porcelain          # empty at start
```

Branch is not `main`; worktree path matches; `HEAD == base_sha`. Preflight **PASS** — proceeding.

**Run/lane/task identity.** Run `run-20260920-gate0-reproducibility-recovery-remediation-final-recertification`, lane `RC4-state-review-completeness`; task = independent certification of the state surface and of the review-completeness of the remediation of the 2026-09-20 final-certification feedback on `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`.
**Model/reasoning declared by the parent:** `deepseek-flash` / reasoning `high`. This lane executed at high reasoning, read-only, with no nested delegation.

**Assigned scope.** Read: the design in full, the project/architecture protocol documents, `docs/gates/gate0/COORDINATOR_STATE.md`, the historical v3 ledger, the 2026-09-19 recovery ledger/memos, the 2026-09-20 final-certification ledger/memos/closeout, and the 2026-09-20 design-remediation ledger/closeout/memos. Write: exactly this memo.
**Prohibitions observed.** No remediation, no design edit, no implementation or planning, no live probe, no hostname/provider attempt, no network fetch (`git fetch` not run), no model download, no dependency install, no entitlement/signing widening, no protected/archive media access, no destructive git, no write to any tracked path other than this memo. All git use was local read-only inspection (`rev-parse`, `cat-file`, `log`, `diff`, `grep`, `ls-files`, `merge-base`, `rev-list`).

**One operational note.** Between preflight and the substantive checks the canonical controller worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` was observed at its own `HEAD = 3d92190604768f71abe4a745e563343ed6bcb938` (`docs(gate0): open the … final recertification run`), which is a **child** of this lane's base `e241d4ee`; the only path that commit adds relative to the base is `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/ledger.md`. Because an early batch of commands resolved bare `HEAD` in that canonical worktree, every revision-sensitive check below was **re-run** in this lane worktree against explicit SHAs (`9c3fea78…` → `e241d4ee…`), and the results below are the re-run results. No write of any kind was made to the canonical worktree.

---

## 1. Subject integrity (independently re-measured, not taken from the brief)

```
$ git rev-parse e241d4ee5018c93a2da1fb69274e842c5aed7ce0:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
1454b4649872905ef49d12191ddfaf6e96d0481d
$ shasum -a 256 docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6
$ wc -l docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
1593
$ git cat-file blob e241d4ee:<design> | shasum -a 256
60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6
```

| Expected | Observed | Verdict |
|---|---|---|
| design blob `1454b4649872905ef49d12191ddfaf6e96d0481d` | `1454b4649872905ef49d12191ddfaf6e96d0481d` | match |
| design sha256 `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` | `60a96dc0…e7455e6` | match |
| design lines `1593` | `1593` | match |

Canonical `main` observed `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` for both `main` and `origin/main` (measured in the lane worktree).

---

## 2. Part 1 — STATE SURFACE (`docs/gates/gate0/COORDINATOR_STATE.md`)

**Verdict: PASS.** The surface is reconciled (not merely annotated over a broken claim), history-preserving, digest-free, and the MB-1 correction is a real forward correction.

### 2.1 History preservation (re-measured with git myself)

```
$ git cat-file blob 425d4b10:<S> | grep -c .            → 41
$ git cat-file blob d38a1a3f:<S> | grep -c .            → 59
$ git cat-file blob 43c155e7:<S> | grep -c .            → 59
$ comm -23 <(git cat-file blob 425d4b10:<S> | grep . | sort) <(sort <S> | grep .) | wc -l   → 0
$ comm -23 <(git cat-file blob d38a1a3f:<S> | grep . | sort) <(sort <S> | grep .) | wc -l   → 0
$ comm -23 <(git cat-file blob 43c155e7:<S> | grep . | sort) <(sort <S> | grep .) | wc -l   → 0
$ git diff --numstat 425d4b10 e241d4ee -- <S>           → 142  0  docs/gates/gate0/COORDINATOR_STATE.md
$ git diff --numstat d38a1a3f e241d4ee -- <S>           → 123  0  docs/gates/gate0/COORDINATOR_STATE.md
$ git diff --numstat 43c155e7 e241d4ee -- <S>           → 123  0  docs/gates/gate0/COORDINATOR_STATE.md
$ git rev-parse 43c155e7:<S> ; git rev-parse d38a1a3f:<S>
  7b1880e5dbd8444b9761c7487074fac6fe855e92   (both identical — design-amendment commits did not touch the surface)
$ git rev-parse 3ba6bf7c:<S> ; git rev-parse e241d4ee:<S>
  657b2e6cb469852c3f875a1656df1129efad8eee   (both identical — the 123-insertion reconciliation is `3ba6bf7c`)
```

The claims "41/41 at `425d4b10`", "59/59 at `43c155e7`/`d38a1a3f`", "insertions only / 0 deletions" are **confirmed exactly**.

### 2.2 Digest-free and points at the owning ledger §10

```
$ grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md
(no output; exit 1)
```

The surface names the owning location instead of inlining a digest (`:139–146`, `:158–163`): "*The authoritative, non-circular anchor … is `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md` **§10**…*" and "*Why no full digest is inlined here … inlining one would create a second, drift-prone anchor home — the `MB-1` defect class*". The named owner's content was re-measured and matches: ledger §10 (`:210–212`) records blob `1454b464…`, sha256 `60a96dc0…`, 1593 lines. **Confirmed**.

### 2.3 Annotation-by-annotation reconciliation (spot-verified against the cited evidence)

| Annotation (line) | Cited evidence | Observed | Verdict |
|---|---|---|---|
| Staleness qualification `:39–45` | spec §51 `:1783`; design §1 `:88` | spec §51 `:1783` = "Maturity remains `M3_SYNTHETIC_READY`; no Gate promotion…"; design `:88` maturity row present | supported |
| `SUPERSEDED BY` `:47` | v3 ledger `eaf1147` | `eaf1147` is a commit, ancestor of `HEAD`; ledger at `eaf1147` contains `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` (1 hit) | supported |
| `SUPERSEDED BY` `:51` | v3 ledger lines 339–341; commits `de9085b4`…`eaf1147` | `:339–341` = "**Owner authorization:** pre-live implementation scope … Tasks 1–20. Live v3 signed Stage-B probe is **NOT** authorized."; both commits exist | supported |
| Qualification `:52–64` | v3 ledger `## Task ledger` `:600–621`, `:616`/`:619`/`:621`; narrative `:40–54`, `:55`, `:77` | `:616` = Task 15 `PARTIAL (fail-closed)`; `:619` = Task 18 `PLANNED`; `:621` = Task 20 `PLANNED`; `:40–54` = "PASS-capable … B2-22 is CLOSED"; `:55` = "## Task 18 — COMPLETE"; `:77` = "## Task 20 — PARTIAL" | supported |
| `DISCLOSE-ONLY` `:75–81` | token `a-note` = 0 in six inspected revisions | independently consistent with `grep -c a-note` = 0 | supported |
| `SUPERSEDED BY` `:83` | commit `53b9087` | `53b9087` subject = "docs(gate0): governing C2 specification revision 5 (Package 1+ v3 envelope)" | supported |
| `SUPERSEDED BY` `:85` | v3 ledger `:339–341`; frozen plan row | plan blob at `7de380f`… unchanged `f6b89017…`; the plan is not edited | supported |
| `WRONG-REF` `:119` | path absent on controller branch; blob `3c94c42c…` on `origin/main` | `git cat-file -e 425d4b10:<path>` → fatal; `git rev-parse origin/main:<path>` = `3c94c42ca9c4141dce0bb663fed34ba09aff7b46` | supported |
| `CORRECTION` `:122–168` (MB-1) | `git grep 6878197d`/`de0e1eba` at `7be6105d` → none; ledger's only 64-hex = `c6e5d058…` at `:117`; `958fc4f6` = `2755df75…`, 580 lines; `7be6105d` = `de0e1eba…`, 932; `44c33c4b` = `eb5b08da…`, 854 | all reproduced exactly | supported |
| Ownership note `:169–182` | 41 at `425d4b10`, 59 at `d38a1a3f`, 0 missing, insertions only, digest-free | reproduced in §2.1/§2.2 | supported |

### 2.4 MB-1 correction is real and forward (not rewritten away)

`:122` preserves the false claim verbatim: "*… the sha256 of the remediated design revision is recorded in `docs/agent-runs/run-20260919-…/ledger.md` …*". The correction at `:123–168` is a **forward** annotation (`**CORRECTION (2026-09-20, independent reconciliation) — the integrity-anchor claim above was false**`), the historical `run-20260919` ledger is **not** edited, and the supersession is recorded forward in the remediation ledger §10 (`:236–242`). Confirmed: `git diff --name-only 9c3fea78 e241d4ee -- docs/agent-runs/run-20260919-…` is **empty**. **PASS.**

---

## 3. Part 2 — CHRONOLOGY

**Verdict: PASS (exact).**

```
$ git rev-parse 9c3fea78… 43c155e7  fa172e07  d38a1a3f  3ba6bf7c  73cb037f
9c3fea78c3356829a4ac0459b656066c059346e6
43c155e7e59bb9ece90e454160d42bc1b0c6dd96
fa172e071f31242c2caabe882e8ce661086ae1c7
d38a1a3fdf2a031cc3055000c85d6f54c20e1d62
3ba6bf7cfd8cf217b3c72adce93f375da1efd20c
73cb037fded2e16fb7294b5c440966fbd1ec23fd
$ git rev-list --oneline 9c3fea78..e241d4ee
43c155e  docs(gate0): remediate … against the final-certification blockers MB-1..MB-7
fa172e0  docs(gate0): remove self-referential anchor claims … (RD-7)
d38a1a3  docs(gate0): correct stale design cross-references …
3ba6bf7  docs(gate0): independently reconcile the Gate-0 coordinator state surface
73cb037  docs(gate0): record the remediation verification, lane dispositions …
e241d4e  docs(gate0): record the … design remediation end sync
```
All six are ancestors of this lane's base (checked with `git merge-base --is-ancestor`, all YES).

| Claim | Observed | Verdict |
|---|---|---|
| frozen wave base `9c3fea78…` | design blob at `9c3fea78` = `de0e1eba…` (the pre-remediation subject) | confirmed |
| remediation commits `43c155e7`, `fa172e07`, `d38a1a3f` | exist, linear, each changes the design (blobs `d77374e3` → `d77ac4e5` → `1454b464`) | confirmed |
| state-integration `3ba6bf7c` | exists; `git diff --name-only d38a1a3f 3ba6bf7c` = `{COORDINATOR_STATE.md, lanes/S-…, lanes/S2-…, ledger.md}` | confirmed |
| closeout commit `73cb037f` **introduces** the remediation closeout | `$ git log --oneline --diff-filter=A -- …/design-remediation/closeout.md` → `73cb037`; `git diff --name-status 3ba6bf7c 73cb037f` → `A …/closeout.md`, `M …/ledger.md` | confirmed |
| final design-amendment commit `d38a1a3f`; not amended after | `$ git log --oneline d38a1a3f..e241d4ee -- <design>` → **empty**; design blob identical at `d38a1a3f`, `3ba6bf7c`, `73cb037f`, `e241d4ee` | confirmed |
| intermediate anchor `d77374e3…`/`51f436d9…`/1564 lines at `43c155e7` | blob `d77374e3508b…`, sha256 `51f436d9715d…`, `wc -l` = 1564 | confirmed exactly |

---

## 4. Part 3 — CURRENT FORMAL STATE

**Verdict: PASS.** Every required property holds and is reachable from repository bytes.

| Required state | Observed | Evidence |
|---|---|---|
| design status `NOT_CERTIFIED` / `…_REMEDIATION_READY_FOR_RECERTIFICATION` | present | design `:45–46`, `:1323`, `:1547–1550`; `COORDINATOR_STATE.md:98–100` |
| all nine `OD-1`…`OD-9` UNDECIDED | nine `### OD-` headings present; no OD recorded as decided; surface states "**all nine owner decisions `OD-1`…`OD-9` remain undecided** — none is taken, decided or pre-empted here" | design `:1041,1064,1076,1137,1148,1153,1163,1168,1197`; `COORDINATOR_STATE.md:100–103`; grep for `od-N …(decided\|is selected\|has been selected\|approved option)` → only conditional/hypothetical wording |
| live v3 probe `NOT_EXECUTED` | no `docs/gate0/macos-stage-b-c2-v3-receipt.md` at **any** of the 1440 commits (`git rev-list --all`); `git ls-files docs/gate0/runs` → empty (exit 0, no output); `scripts/stage-b-signed-controller.py:680` hardcodes `"live_v3_probe_executed": False` | as listed |
| `C12 = NOT_OBSERVED` | present | design `:90`, `:1570`; `COORDINATOR_STATE.md:105` |
| Stage B `NEEDS_WORK` | present | design `:89`; `COORDINATOR_STATE.md:105` |
| **no** Stage-B `CERTIFIED_CANDIDATE_SHA`, and no implementation candidate mislabeled | all occurrences are "does not exist"/"no … exists"; `2b9be1c` explicitly annotated "*is an implementation candidate and must not be read as one*" | design `:91`; `COORDINATOR_STATE.md:47,72`; spec §51 `:1779` |
| no Gate promotion; maturity `M3_SYNTHETIC_READY` | present | design `:88`, `:92`, `:1570`; spec §51 `:1783` |
| no implementation authorization | `IMPLEMENTATION_AUTHORIZED = NO`; design "*not an implementation authorization … It authorizes nothing*" | remediation closeout `:156`, `:199`; design `:3–4`, `:66–67` |
| no live-probe authorization | `LIVE_PROBE_AUTHORIZED = NO` | remediation closeout `:156`; design `:1109–1112` |

No `CERTIFIED` token anywhere is used as a design/Stage-B status: the only `CERTIFIED` uses are the historical Phase-A certification (`COORDINATOR_STATE.md:46`, carrying an explicit disclaimer that it "*is **not** a Stage-B `CERTIFIED_CANDIDATE_SHA`*"), the `M3_SYNTHETIC_READY` value, and the explicit negations (`:26`, `:29`).

---

## 5. Part 4 — REVIEW COMPLETENESS (this lane's core)

**Definitions used.** `MB-1`…`MB-7` and `NB-1`…`NB-15` are defined **only** by `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md` (`## Union of justified material blockers`, `## Non-blocking comments (union, deduplicated)`). `O-1`…`O-8`, `RD-1`…`RD-7` are defined by the remediation itself (design §14.3). The comment universe of the four final-certification lanes is the set of numbered comments in `FC1 §6` (NB-1…NB-9), `FC2 §5` (N-1…N-13), `FC3 §7` (N-1…N-7), `FC4 §9/§10` (B1…B6, R-A…R-D).

### 5.1 `MB-1`…`MB-7`

| ID | Dispositioned? | Matches remediated text? | Judgment | Evidence (read from the remediated bytes) |
|---|---|---|---|---|
| MB-1 | yes (`§14.3`; closeout §4) | yes | **CLOSED** | design `:27–36` non-circular anchor; ledger §10 `:210–212` records blob/sha256/lines; closeout `:3–5`, `:54–61` records the introducing SHA; surface corrected forward (`COORDINATOR_STATE.md:123–168`); historical ledger unedited (diff empty) |
| MB-2 | yes | yes | **CLOSED** | header `:12–25`, `§1`, `§12` `:1274–1327`, `§15` `:1588–1593` carry gen-1 → gen-2 `NOT_CERTIFIED` ×3 → never-certified gen-2 remediation → 2026-09-20 `…FINAL_NOT_CERTIFIED` → this `NOT_CERTIFIED`; the word "survived" now appears only in the E-17 quotation and the final negation ("does not claim to have survived anything") |
| MB-3 | yes | yes | **CLOSED** | `§2.4` `:219–247` states rev-1 none / rev-2–3 two rows (conflation) / dropped at rev-4, and rests OD-1(a) on the v2 receipt. Independently verified: rev-1 blob `1dab3402…` → 0 hits of `c6e5d058`, 0 extraction rows; rev-2 `df03980d…` → 1 extraction row; rev-3 `67c0cbf1…` → 1; rev-4 `ea4b660b…` → 0. v2 receipt `:54–59`, `:75`, `:117` read and match |
| MB-4 | yes | yes | **CLOSED** | `EVIDENCE_NOT_RETAINED` has one stage and one meaning: §5.2 C12 row `:423` lists it; §5.7.4 `:768–786` defines the path-provenance audit; §8 `:1011` binds **C12 only**; the C7a `git status --porcelain` row is gone (`grep` finds only the historical-corrective mentions in §5.7.4/E-13) |
| MB-5 | yes | yes | **CLOSED** | new step C7b `:416` + `§5.7.2` `:688–735` commits `S` before any build; `S` **is** the frozen substantive candidate and `E`'s direct parent; `§5.7.3` `:737–756` re-checks `{A1,A2,A7,A14,A15}` **plus A17**; A14 is the frozen-input manifest and A11 carries `package_digests` (`:469`, `:472`); A1–A17 lifecycle table `:481–499`; A7 is now post-checked |
| MB-6 | yes | yes | **CLOSED** | §5.7b `:792–853` adds the retention rule and the fail-closed rule; M1 re-characterised `:1096–1103`; OD-3 "does not authorize" `:1113–1119`; **Tier 2 is conditional on OD-1(b)** `:963`; new code `BASELINE_ANCHOR_NOT_APPLIED` bound to C7c `:420`, `:1001`; grep of `supersed\|re-anchor` shows every remaining normative use is branch-conditional |
| MB-7 | yes | yes | **CLOSED** | §5.5 `:573–591` admits the digest in exactly two modes; A16 `:474` specifies **disjoint** per-path field sets selected by `od_1_reading`/`step_d_clause_1_disposition`; A16 is created at C7b/C7c and consumed by `BASELINE_ANCHOR_NOT_APPLIED` |

### 5.2 `NB-1`…`NB-15`

| ID | Disposition | Matches text? | Judgment | Evidence |
|---|---|---|---|---|
| NB-1 | FIX_NOW | yes | **CLOSED** | §1 `:94` discloses the untracked `.stage-b-build/stage-b-v2-run-config.json` dependency, the clean-tree `1026 passed, 2 failed, 2 deselected`, and calls it "exactly the untracked-scratch reliance §5.1 forbids" |
| NB-2 | FIX_NOW | yes | **CLOSED** | §2.3 `:141–144` inline correction citing E-2 |
| NB-3 | FIX_NOW | **no** | **NOT_CLOSED** | see §5.5 — the claimed fix sentence is still contradicted by §5.2/§8 |
| NB-4 | FIX_NOW | yes | **CLOSED** | §5.4 step 6 `:542–548` now "an **added** `python_dependency_roots` entry" with the empty-list measurement; `roots.output` recorded in A5 `:463` and C5 `:411` |
| NB-5 | FIX_NOW | yes | **CLOSED** | A1–A17 creation/ownership/consumption table §5.3 `:481–499`: A4/A5/A6/A7/A8/A9/A10/A11/A13/A15/A16/A17 all have creating stages; A13 = C9; A7 post-checked at C7c; A12 sole consumer-less and declared non-load-bearing |
| NB-6 | FIX_NOW | yes | **CLOSED** | all live "pre-sign" uses removed; the remaining three are the historical quotation at `:755` and the E-20/NB-6 correction rows |
| NB-7 | FIX_NOW | yes | **CLOSED** | §8 allowlist row `:1004` carries the Tier-0 "not fireable" caveat; §6 `:924–942` corrects the false protection claim and adds the key-only/value-unconstrained disclosure; no value-level predicate added |
| NB-8 | FIX_NOW + framing correction | yes | **CLOSED** | §5.7.1 `:651–677` names all four env vars and states both consequences (pre-existing bundle destruction; B1's three joint preconditions) |
| NB-9 | FIX_NOW | yes | **CLOSED** | §1 `:88` cites the maturity bullet **by content** and records the `:13`→`:22` drift; independently confirmed `M3_SYNTHETIC_READY` was at line 13 at `425d4b10` and line 22 at `7be6105d` |
| NB-10 | FIX_NOW | yes | **CLOSED** | §3 finding 13 `:311` now reconciles "9 clauses" in place (5 bullets + 1) against E-11 |
| NB-11 | FIX_NOW (split) | yes | **CLOSED** | §1 `:86` cites v3 ledger `:339–341` (not plan `:11`); §2.2 `:121` cites the owner ruling (v3 ledger `:237–245`); both verified |
| NB-12 | FIX_NOW (split) | yes | **CLOSED** | §15 `COMPLETED` row `:1564` carries "with the v3 ledger table's per-task states as recorded"; the `COORDINATOR_STATE.md:29` half is carried by `:52–64` |
| NB-13 | FIX_NOW | yes | **CLOSED** | §5.7c retitled `:855`; §5.8 keeps the heading `:873` |
| NB-14 | FIX_NOW (disposition only) | yes | **CLOSED** (non-material) | R13 `:1034` records `PARKED_BY_DISCLOSURE`; the frozen plan is provably unedited (`f6b89017…` at every relevant commit) |
| NB-15 | PARK_WITH_REASON | yes | **NON_MATERIAL** | R14 `:1035`; `01_CURRENT_STATE_AND_HANDOFF.md` is a separate, independently-owned reconciliation surface outside the authorized write set — correct routing |

### 5.3 `O-1`…`O-8` (comments the final-certification closeout's "union" omitted)

The design's `O` list (`:1485–1494`) matches R-D's own omitted-comment list (`R-D §6.1`, rows `O-1…O-8`) item for item.

| ID | Source | Matches text? | Judgment | Evidence |
|---|---|---|---|---|
| O-1 | FC2 `N-6` | yes | **NON_MATERIAL** (residual) | §5.4 step 5 `:529–534` now states the step "**cannot fail** on the unchanged renderer". Residual: the same step still reads unqualified "**Require** `bytes(render #3) == A2`" at `:528`, and its own note (`:533–534`) says the earlier revision left "'Require' unqualified" — a wording residual, fully disclosed, no security consequence |
| O-2 | FC3 `N-5` | yes | **CLOSED** | A16 consumed by `BASELINE_ANCHOR_NOT_APPLIED` (§8 `:1001`), created at C7b/C7c (`:474`), §5.5 `:585–587` states the `od_1_reading` consistency obligation |
| O-3 | FC3 `N-4` | yes | **CLOSED** | §5.7.1 `:667–677` (Conclusion 2, joint preconditions) and §5.7.3 `:758–766` (canonical-worktree/cellar preconditions) |
| O-4 | FC2 §3.3/§3.7 | partial | **NON_MATERIAL** | `roots.output` is named in A5 `:463`, in C5 `:411`, and in §5.4 step 4 `:524–527`. Residual: §5.4 **step 6** `:535–541` does not name `roots.output` explicitly (only "a mutated `--output-root`" and "a mutated value inside an effective root"), so the O-4 disposition's "and in §5.4 steps 4 and 6" is only partially supported |
| O-5 | FC1 `NB-5` | yes | **CLOSED** | OD-4 `:1144–1146` now states the recommendation is conditional on OD-1(a) and how to re-read it under OD-1(b) |
| O-6 | FC1 `NB-8` | yes | **CLOSED** | residual **R12** added `:1033` (A14 content and A11 control/`package_digests` remain producer-authored) |
| O-7 | FC1 `NB-7` | yes | **NON_MATERIAL** | `DISCLOSE_ONLY` — the "mis-stated scope" phrasing is retained (`:207`) and explicitly not rewritten; appropriate |
| O-8 | FC3 `N-6` | yes | **CLOSED** | OD-6 `:1157–1161` names the consequence (Tier 0 leaves `C07` caller-supplied and the §5.6 allowlist unimplemented) |

### 5.4 `RD-1`…`RD-7`

| ID | Disposition | Matches text? | Judgment | Evidence |
|---|---|---|---|---|
| RD-1 | FIX_NOW | yes | **CLOSED** | §5.7.1 `:667–677` states the three requirements jointly and that satisfying only `STAGE_B_BUILD_ROOT` falsifies B1 |
| RD-2 | FIX_NOW | yes | **CLOSED** | A14 `:472` = frozen-input manifest, immutable after C7b; A11 `:469` carries post-build `package_digests`; C4 `:410` and §5.4 step 1 `:512–515` consistent |
| RD-3 | FIX_NOW | yes | **CLOSED** | §5.2 `:430–442` three-vocabulary table; the capture-step namespace is declared local and outside OD-3's exclusion |
| RD-4 | FIX_NOW | yes | **CLOSED** | §5.7.4 gives `EVIDENCE_NOT_RETAINED` its positive meaning at C12 **before** the C7a row's deletion; §5.1 clause 2 `:390–401` re-founded onto C12 |
| RD-5 | FIX_NOW (process) | yes | **CLOSED** | design committed at `43c155e7`/`fa172e07`/`d38a1a3f`; anchor recorded in ledger §10 + closeout §3 |
| RD-6 | FIX_NOW | yes | **CLOSED** | §15 `:1572–1583` replaces the false enumeration; independently counted 18 `PASS` occurrences on 12 lines, all falling inside the three stated categories |
| RD-7 | FIX_NOW (parent-found) | yes | **CLOSED** | A17 `:475` records no self-digest and is verified against `git cat-file -p S:<A17>`; §5.7.2 `:698–704` states the general rule; E-33 `:1369` records it |

### 5.5 Items still missing a disposition entirely (the core defect)

**FC2 `N-12` has NO disposition anywhere in the remediation.** FC2's text:

> `FC2-reproducibility-evidence.md:435–438` — "**N-12 (identity-code ambiguity).** §5.5 `:408–409` defines `GENERATION_NAMESPACE_REUSE`; §5.2 uses `GENERATION_IDENTITY_ALREADY_EXISTS` at C1 (`:324`) and `GENERATION_IDENTITY_COLLISION` at C11 (`:337`), which §8 `:640` then groups. Three codes, two concepts, and `GENERATION_IDENTITY_COLLISION` is never defined; `GENERATION_NAMESPACE_REUSE` is absent from §5.2."

Measured against the remediated bytes:

* It is a numbered **non-blocking comment** of the 2026-09-20 final-certification wave (FC2 §5, same list as N-1…N-13).
* It is **not** in the closeout's `NB` set, **not** in the design's `O-1`…`O-8` set, **not** an `MB`, **not** an `RD`.
* `grep -rn "N-12" docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/` → no output; `grep -rn "GENERATION_IDENTITY_COLLISION" <design>` → only the live uses at `:422` (§5.2 C11) and `:1010` (§8), never a disposition.
* The underlying gap survives: `GENERATION_IDENTITY_COLLISION` is still **used but nowhere defined** (only `GENERATION_NAMESPACE_REUSE` is defined, §5.5 `:569–571`). The C11 row `:422` now lists both codes, which fixes half of N-12 ("`GENERATION_NAMESPACE_REUSE` is absent from §5.2") but not the other half.

This falsifies two explicit completeness guarantees of the remediation:

* design §14.3 `:1482–1483` — "*The closeout's NB list … **omitted at least six lane comments** (R-D W-3). **They are dispositioned here so that no reported finding is left without a disposition.***" (the `O` set is not exhaustive);
* remediation closeout §1 `:21` — "*every reported material blocker, **every reported non-blocking comment**, every comment the final-certification closeout's 'union' omitted … **has a recorded disposition**.*"

The mechanical check the remediation actually ran is weaker than the claim: ledger §9 `:182` and closeout §9 `:168` grep for *literal* `NB-<n>` / `O-<n>` / `RD-<n>` references and report PASS; a literal-reference check cannot detect a lane comment that was never assigned an ID in any of those families.

### 5.6 Additional completeness/accuracy defects found (non-blocking, recorded)

1. **NB-3 is not genuinely closed.** §5.2 `:444–445` still reads "*Every failure code in the §8 table is bound to **exactly one** canonical stage above, and every step above has at least one code*", and this is offered as "a certifier checklist item". Mechanical extraction of the §5.2 step table and the §8 table shows this is **still false**:
   * `MANIFEST_INCOMPLETE` is bound to **two** stages in the design's own tables — §5.2 C2 `:408` **and** C4 `:410`; §8 `:992` reads "`MANIFEST_INCOMPLETE` | C2, C4" with no canonical marker.
   * `RENDER_INPUT_NOT_FROZEN` appears at C6/C7a/C7c and `SIGNING_ENTITLEMENTS_NOT_FROZEN` at C7a/C7c; these are defensible because §8 marks the extra mentions "re-asserted", but the "exactly one" clause is unqualified.
   * The same sentence's carve-out is itself inaccurate: it calls `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` one of the codes "not bound to a §5.2 step", while §5.2's C7c row `:420` **does** list it (and §8 `:1000` binds it to "C7c / B1").
   `R-D §3.3`/`FC1 NB-1`/`FC2 N-4` show the pre-remediation defect was exactly "a blanket completeness claim contradicted by §8". The remediation's NB-3 row claims "every other code is bound to exactly one canonical stage", and ledger §9 `:188` asserts the step⇄code binding is "two-way and single-valued — **PASS**". The claim and the mechanical PASS are **not supported by the remediated bytes**.
2. **Remediation closeout §5 `:77–79` miscounts its own NB triage.** It reports "*`NB-1`…`NB-15` … **13 `FIX_NOW`**, **1 `DISCLOSE_ONLY`** (the "mis-stated scope" phrasing) … **1 `PARK_WITH_REASON`***". The design §14.3 table `:1462–1478` actually records **14 `FIX_NOW` + 0 `DISCLOSE_ONLY` + 1 `PARK_WITH_REASON`** (`awk … | grep -oE 'FIX_NOW|DISCLOSE_ONLY|PARK_WITH_REASON' | uniq -c` → `14 FIX_NOW`, `1 PARK_WITH_REASON`). The `DISCLOSE_ONLY` item the closeout names is **O-7**, which the closeout counts again (correctly) in the next paragraph as part of the O set — so the same item is double-booked across two ID families.
3. **`NB-16` (a new finding raised by a remediation lane) is referenced but appears in no disposition table.** `R-B` raised it as "*NB-16 (new, lane-discovered; §5.9)*" (`R-B:814`, `:838`) and the design fixes it inline (`:461`, `:485`, `:563`). But §14.3's section "*New findings raised by this remediation's own lanes …*" lists only `RD-1`…`RD-7`, and the design says the `NB-…` namespace is "defined by the final-certification closeout (and nowhere else)" — so an `NB-16` cannot exist under the design's own ID rule. The fix is applied; the tracking is inconsistent. Non-material.
4. **`E-20`'s source attribution is wrong.** E-20 `:1356` attributes the "pre-sign" terminology defect to "`FC2 N-6/N-7; FC3 N-2`". FC2 `N-6` is the §5.4-step-5 tautology (→O-1) and FC2 `N-7` is the env-var incompleteness (→NB-8); neither concerns "pre-sign". The on-point source is FC3 `N-2` (closeout NB-6). Non-material accuracy defect.
5. **`E-11`/surface "5 bullets + 1"** at bullet granularity is `NOT_OBSERVED` here (as FC2 also recorded); the withdrawn "9 clauses" over-claim is itself disclosed.

---

## 6. Part 5 — FROZEN-SURFACE REGRESSION

**Verdict: PASS (all empty).**

```
$ git rev-parse e241d4ee:<spec>   → f0d070f6e34ca107c03c8cfd35b79b246110f4a0
$ git rev-parse e241d4ee:<plan>   → f6b89017f61ffc5dce4e6b1f2fe9929b268353f
$ git rev-parse e241d4ee:<contracts> → c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git diff --name-only 9c3fea78 e241d4ee -- <spec> <plan> <contracts>          → (empty)
$ git diff --name-only 9c3fea78 e241d4ee -- src/ scripts/ tests/ schemas/ macos/ → (empty)
$ git diff --name-only 9c3fea78 e241d4ee -- docs/agent-runs/run-20260915-… docs/agent-runs/run-20260919-… docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/ → (empty)
$ git diff --name-only e241d4ee e241d4ee -- <…>                                → (empty; base == lane HEAD)
$ git rev-parse main origin/main → e551bec3… / e551bec3…   (unchanged)
$ git diff --name-only 9c3fea78 e241d4ee        (complete changed-path set)
  docs/audits/2026-09-19-…-reproducibility-recovery-design.md
  docs/gates/gate0/COORDINATOR_STATE.md
  docs/agent-runs/run-20260920-…-design-remediation/{ledger.md,closeout.md,lanes/R-A,R-B,R-C,R-D,S,S2}
$ git diff --name-only e241d4ee 3d92190604768f71abe4a745e563343ed6bcb938
  docs/agent-runs/run-20260920-…-final-recertification/ledger.md   (the wave-opening commit only)
```

The governing C² spec, the frozen revision-9 plan, `CANONICAL_CONTRACTS.md`, all runtime/source/tests/schemas/macOS paths, the 2026-09-15 ledger, the 2026-09-19 recovery ledger+memos, and the 2026-09-20 final-certification ledger/memos/closeout are **byte-unchanged** by the remediation; canonical `main` is unchanged and untouched.

---

## 7. Regression searches — class B (provenance misrepresentation)

| Probe | Command | Observed | Verdict |
|---|---|---|---|
| Failed certification described as passed | `grep -n "survived" <design>` | 3 hits: E-17's quotation of the old text, the R3-B2 row, and §15 `:1591–1593` "this revision does not claim to have survived anything" | clean |
| "`CERTIFIED`" used as a design/Stage-B status | `grep -nE "CERTIFIED_CANDIDATE_SHA\|= CERTIFIED\|CERTIFIED\b" COORDINATOR_STATE.md` | every hit is a negation ("no Stage-B `CERTIFIED_CANDIDATE_SHA` exists"), the historical Phase-A certification carrying an explicit non-promotion disclaimer, or the truthfully-recorded certification history (wave 3 `CERTIFIED/CERTIFIED/CERTIFIED` for Phase A) | clean |
| Wrong frozen SHA / revision history | explicit `git rev-parse`/`wc -l`/`shasum` for `958fc4f6` (2755df75, 580), `44c33c4b` (eb5b08da, 854), `7be6105d` (de0e1eba, 932), `d77374e3` (1564), `1454b464` (1593) | all match the recorded values | clean |
| Design asserts its own digest / unrecorded SHA | `grep -nE "sha256 of (the )?(remediated )?design\|its own sha"` | only the header's statement that it asserts **no** self-digest, and E-18's correction record | clean |
| Stale "current" assertions on a state surface | `grep -n "CURRENT" COORDINATOR_STATE.md` (12 hits) + `grep -n READY_FOR_OWNER_APPROVAL` | every stale historical "CURRENT" bullet is followed by a `SUPERSEDED BY`/`CURRENT`/`CORRECTION` annotation; the `READY_FOR_OWNER_APPROVAL` occurrence at `:86` is explicitly superseded at `:87–105` and disclosed as status-token drift at `:106–108` | clean |
| `PASS`-claim hygiene | `awk '{c=gsub(/PASS/…)}' <design>` → 18 occurrences / 12 lines; `§15` enumeration | all 18 fall inside the three categories §15 `:1577–1583` states (negative statements; quotations of the secret scan and `PASS (15/15)`; the accounting paragraph and the RD-6 row) | clean |
| Live-run artifact not laundered | full `git rev-list --all` scan (1440 commits) for `docs/gate0/macos-stage-b-c2-v3-receipt.md` → 0; `git ls-files docs/gate0/runs` → empty | as shown | clean |

## 8. Regression searches — class E (scope leakage)

| Probe | Command | Observed | Verdict |
|---|---|---|---|
| Owner decision silently pre-selected | `grep -niE "od-[0-9].{0,40}(decided\|is selected\|has been selected\|owner has chosen\|approved option)"` over the design and the state surface | no decision; only conditional/hypothetical uses ("only if OD-1(b) is selected", "unless OD-1(b) is selected") and the surface's "*all nine owner decisions remain undecided — none is taken, decided or pre-empted here*" | clean |
| Recommendation presented as a decision | OD-1/OD-3/OD-4/OD-6/OD-8 "Recommend" lines | all carry explicit branch handling; OD-1(a) is stated as the evidence-supported reading, not a taken decision; both branches are made unambiguous | clean |
| Spec/plan implicitly changed by wording only | `git diff` on spec/plan/contracts (all empty); grep for "spec revision 7" | the only C² revision-7 mention is **conditional** ("becomes necessary **only** under OD-1(b) combined with a cross-environment reading of §28") and no spec blob changes | clean |
| Implementation/probe authorization leakage | `grep -rn IMPLEMENTATION_AUTHORIZED\|LIVE_PROBE_AUTHORIZED` | only the remediation closeout's explicit `= NO`; design "*authorizes nothing*"; state surface "*No implementation, plan revision, live probe, or promotion is authorized by that design*" | clean |

*(Class C — evidence ordering — is RC2's scope; class D — baseline semantics — is RC1/RC3's. Cross-lane note only: RC1/RC3 should independently confirm that the `SD-1`/`BASELINE_ANCHOR_NOT_APPLIED` re-founding did not shift the baseline predicate's stage; this lane read the text but made no finding on it.)*

---

## 9. Commands run (read-only) and observed results

Representative set (all executed in the lane worktree unless a path is given):

```
pwd; git rev-parse HEAD; git rev-parse --abbrev-ref HEAD; git rev-parse --show-toplevel; git status --porcelain
git rev-parse e241d4ee:<design>; shasum -a 256 <design>; wc -l <design>
git cat-file blob e241d4ee:<design> | shasum -a 256
git log --oneline -20 -- docs/gates/gate0/COORDINATOR_STATE.md
git cat-file -t <9c3fea78|43c155e7|fa172e07|d38a1a3f|3ba6bf7c|73cb037f|425d4b10>
git rev-list --oneline 9c3fea78..e241d4ee
git merge-base --is-ancestor <c> e241d4ee          (for each remediation commit)
git log -1 --format='%H%n%s%n%b' <each remediation commit>
git diff --name-status 3ba6bf7c 73cb037f ; git diff --name-only 43c155e7 fa172e07 ; git diff --name-only fa172e07 d38a1a3f
git log --oneline --diff-filter=A -- …/design-remediation/closeout.md
git log --oneline d38a1a3f..e241d4ee -- <design>          → empty
git rev-parse <c>:<design> for 43c155e7|fa172e07|d38a1a3f|3ba6bf7c|73cb037f|7be6105d|9c3fea78
git cat-file blob <c>:<design> | wc -l
git cat-file blob 43c155e7:<design> | shasum -a 256        → 51f436d9…
git cat-file blob 425d4b10|d38a1a3f|43c155e7|3ba6bf7c|e241d4ee:<state> | grep -c .
git diff --numstat <base> e241d4ee -- <state>
git rev-parse <c>:<state> for 425d4b10|43c155e7|d38a1a3f|3ba6bf7c|e241d4ee
comm -23 <(git cat-file blob <base>:<state> | grep . | sort) <(sort <state> | grep .) | wc -l
grep -nEo '[0-9a-f]{64}' <state>                            → no match (exit 1)
git cat-file -e 425d4b10:docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md   → fatal (absent)
git rev-parse origin/main:docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md → 3c94c42c…
git grep -n 6878197d 7be6105d -- .    → exit 1   ;   git grep -n de0e1eba 7be6105d -- .   → exit 1
git cat-file blob 7be6105d:<run-20260919 ledger> | grep -nEo '[0-9a-f]{64}'   → 117:c6e5d058…
git cat-file blob 7be6105d:<run-20260919 ledger> | sed -n '200,206p'          → :203 R1-BLOCKER-1 FIXED
git cat-file blob e241d4ee:<spec> | sed -n '1779,1784p'
git cat-file blob e241d4ee:<v3 ledger> | sed -n '40,56p;77p;237,245p;308,312p;339,341p;596,622p;944,945p'
for c in $(git rev-list --all); do git cat-file -e "$c:docs/gate0/macos-stage-b-c2-v3-receipt.md"; done   → 0 hits / 1440 commits
git ls-files docs/gate0/runs                                → empty
grep -rn "live_v3_probe_executed" .                         → scripts/stage-b-signed-controller.py:680 False
for b in 1dab3402… df03980d… 67c0cbf1… ea4b660b…; do git cat-file -t $b; git cat-file blob $b | grep -c c6e5d058; done
git cat-file blob e241d4ee:<plan> | sed -n '71p;648p'
git cat-file blob e241d4ee:<v2 receipt> | sed -n '54,59p;75p;117p'
git cat-file blob <recovery ledger> | sed -n '183,185p;195,200p;214,227p'
git diff --name-only 9c3fea78 e241d4ee -- <spec> <plan> <contracts>
git diff --name-only 9c3fea78 e241d4ee -- src/ scripts/ tests/ schemas/ macos/
git diff --name-only 9c3fea78 e241d4ee -- <20260915> <20260919> <20260920-final-cert>
git diff --name-only 9c3fea78 e241d4ee
git diff --name-only e241d4ee 3d92190604768f71abe4a745e563343ed6bcb938
git rev-parse main origin/main
python3 <inline parser>  # §5.2 step-table codes vs §8-table codes
awk/grep over design §14.3 (NB/O disposition columns)
grep -rn "NB-16" docs/ ; grep -rn "GENERATION_IDENTITY_COLLISION" docs/
```

No result contradicted the recorded values except where explicitly recorded as a defect in §5.5/§5.6.

---

## 10. `NOT_OBSERVED` register and unresolved non-blocking observations

`NOT_OBSERVED` (not established by this lane):

* Whether plan revision 9 ever received a formal owner **approval** distinct from the implementation-scope authorization — not decidable from the bytes I read; the design states the supported fact and does not claim approval (design §11).
* The exact bullet-granular split of `COORDINATOR_STATE.md`'s 2026-09-19 annotations into "5 bullets + 1" (E-11): the diff is provably insertions-only and the "9 clauses" claim is withdrawn, but the per-bullet count is `NOT_OBSERVED` here (as in FC2).
* The historical (baseline-producing) `host-discovery.json` bytes/invocation, the baseline plist bytes, and independent host/operator reproduction of the codesign measurements (design §9 R3/R7) — outside a read-only certification lane.
* The content of `docs/agent-runs/run-20260920-…-final-recertification/ledger.md` **at this lane's base** — that path does not exist at `e241d4ee` (it is added by the child commit `3d92190`).
* Child-scoped effective reasoning attribution beyond the parent's declared `deepseek-flash`/`high` (no runtime surface exposes it to this lane).

Unresolved non-blocking observations (recorded, not counted as blockers): O-1's residual unqualified "Require"; O-4's step-6 coverage; the closeout NB tally error; the `NB-16` enumeration gap; the `E-20` source mis-attribution.

---

## 11. FINAL VERDICT

**`STATE_AND_REMEDIATION_NOT_CERTIFIED`**

Parts 2, 3 and 5 of this lane are clean; Part 1 is clean. Part 4 (review completeness) is **not** clean: the remediation's completeness guarantee is falsified by repository evidence, and one of its claimed disposition fixes is still contradicted by the remediated text.

### Exact blockers

**BLOCKER 1 (material) — a reported final-certification non-blocking comment has no disposition anywhere, and two surfaces explicitly claim otherwise.**
* Item: `FC2 N-12` ("identity-code ambiguity: three codes, two concepts, `GENERATION_IDENTITY_COLLISION` is never defined; `GENERATION_NAMESPACE_REUSE` is absent from §5.2") — `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/FC2-reproducibility-evidence.md:435–438`.
* Why material: (i) the remediation's stated purpose is to leave **no** reported finding undispositioned — design §14.3 `:1483` "*so that no reported finding is left without a disposition*" and remediation closeout §1 `:21` "*every reported non-blocking comment … has a recorded disposition*"; both are false on the repository bytes (`grep -rn "N-12"` over the remediation run → no output; `GENERATION_IDENTITY_COLLISION` appears in the design only as a live code at `:422`/`:1010` and is still undefined). (ii) A false completeness claim in a certification-remediation artifact is the same defect class (`MB-1`/`MB-2`) this remediation exists to repair, so certifying "review completeness" over it would repeat the defect. (iii) The remediation's own completeness check (ledger §9 `:182`, closeout §9 `:168`) is only a literal-ID grep and structurally cannot detect an omitted, never-numbered lane comment.
* Repair direction (not performed by this lane): disposition `FC2 N-12` (define or remove `GENERATION_IDENTITY_COLLISION`, or record it explicitly as a disclosed non-material ambiguity), and re-run the completeness check against the **lane comment lists**, not against literal ID strings.

**BLOCKER 2 (material, narrower) — the claimed `NB-3` fix is not delivered; the design's own certifier-checklist sentence is still contradicted by its own tables.**
* Item: `NB-3` (`FC1 NB-1` / `FC2 N-4`) — the blanket §5.2 ⇄ §8 correspondence claim.
* Evidence: design §5.2 `:444–445` asserts "*Every failure code in the §8 table is bound to **exactly one** canonical stage above*"; §5.2 C2 `:408` and C4 `:410` both bind `MANIFEST_INCOMPLETE`, and §8 `:992` reads "`MANIFEST_INCOMPLETE` | C2, C4" with no canonical marker. The same sentence's carve-out calls `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` a code "not bound to a §5.2 step" although §5.2 C7c `:420` lists it (and §8 `:1000` binds it to "C7c / B1"). The design offers this sentence as "a certifier checklist item", and ledger §9 `:188` records the binding as "two-way and single-valued — **PASS**".
* Why material: `NB-3`'s subject is precisely a false self-certification checklist item; the remediation records it `FIX_NOW` and claims "every other code is bound to exactly one canonical stage". Leaving the sentence false means the reported item is not genuinely closed, and a future certifier applying the item mechanically will find a violation.
* Repair direction (not performed): qualify the sentence for the multi-bound/co-bound codes and correct the carve-out's `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` membership.

**Recorded but NOT counted as blockers** (each independently verified; none alone blocks): remediation closeout §5 `:77–79` NB-tally error (`13/1/1` vs the design's `14 FIX_NOW / 0 DISCLOSE_ONLY / 1 PARK_WITH_REASON`; the `DISCLOSE_ONLY` is `O-7`, double-booked from the next paragraph); `NB-16` fixed inline but absent from every disposition table and from the `RD` enumeration; the `O-1` "Require" residual at `:528`; the `O-4` step-6 coverage gap at `:535–541`; the `E-20` source mis-attribution at `:1356`.

**Nothing in this lane was softened to agree with the remediation's terminal report; no majority vote was taken; every claim above carries a command output or a file+line.**
