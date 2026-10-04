# Lane memo — `S-state-reconciliation`

Independent state-reconciliation lane, `CANDIDATE_WRITE`, exclusive owner of the candidate Gate-0
state surface.

## PREFLIGHT (recorded verbatim, before any substantive work)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/S-state-reconciliation
branch=agent/run-20260920-gate0-reproducibility-recovery-design-remediation/S-state-reconciliation
base_sha=43c155e7e59bb9ece90e454160d42bc1b0c6dd96
head_sha=43c155e7e59bb9ece90e454160d42bc1b0c6dd96
write_mode=CANDIDATE_WRITE
allowed_write_paths=docs/gates/gate0/COORDINATOR_STATE.md, docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/S-state-reconciliation.md
```

Preflight observations and guards:

```text
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/S-state-reconciliation
$ git rev-parse --show-toplevel
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/S-state-reconciliation
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-reproducibility-recovery-design-remediation/S-state-reconciliation
$ git rev-parse HEAD
43c155e7e59bb9ece90e454160d42bc1b0c6dd96
$ git status --porcelain          # (empty — clean tree)
$ git rev-parse main
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
```

- Branch is the assigned lane branch, **not** `main`. `git rev-parse --show-toplevel` equals the lane
  worktree, **not** the canonical controller worktree. `HEAD == base_sha`. Tree clean.
- **Preflight PASS.** No `BLOCKED` condition. Every bash command in this lane was run with an explicit
  `workdir` of the lane worktree. The canonical worktree was read only, and no mutating git command
  was ever run in it.
- **Hazard observed and handled.** The harness's `read`/`write`/`edit` path resolution defaults to the
  *session* working directory, which is the canonical controller worktree
  `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` — a `read` of the relative path
  `docs/gates/gate0/COORDINATOR_STATE.md` resolved to `/Users/yusuf/Repos/video-intelligence-pipeline-gate0/…`.
  Every file operation in this lane therefore used the **absolute** lane path. No write reached the
  canonical worktree. (The two blobs are identical anyway at this base:
  `git rev-parse HEAD:docs/gates/gate0/COORDINATOR_STATE.md` = `7b1880e5dbd8444b9761c7487074fac6fe855e92`
  in both worktrees; the canonical worktree is additionally dirty with an in-progress modified design
  and untracked `closeout.md`, `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`,
  `macos/stage_b/.build/` — none of it touched.)

**Self-reference note.** `head_sha` above is the preflight observation. This memo cannot record the
SHA of the commit that introduces it (a commit cannot name itself), so `MEMO_COMMIT`/`HEAD_SHA` are
reported in the handoff envelope and are deliberately **not** asserted inside this file.

## MODEL / REASONING DECLARATION

Declared intent for this lane: `deepseek-flash`, reasoning `high`. `deepseek-max` was not requested and
not used. Consistent with `run-20260920`'s ledger §6, the **child-scoped reasoning component is
`NOT_OBSERVED`** — the harness exposes no per-child model/reasoning attribute and
`subagentModelSelectionPolicy` is `null`; the declared `high` is the session default applied to this
child, not an independently observed per-child record. This lane did not encounter materially harder
reasoning than `high`; no `ESCALATION_REQUIRED`.

## SCOPE AND WRITE DISCIPLINE OBSERVED

- Writable set used: **exactly two paths** — `docs/gates/gate0/COORDINATOR_STATE.md` and this memo.
  Nothing else was written. Verified at close: `git status --porcelain` lists only these two paths,
  and `git diff --name-only <base>..<head>` returns exactly them.
- Read-only inspection only of `docs/`, git objects and the (read-only) canonical worktree.
- No runtime implementation, no implementation plan, no live Stage-B probe, no provider/network
  request, no model download, no dependency install, no protected/archive/scored/held-out media, no
  entitlement/signing widening, no C² spec revision, no frozen plan revision, no Gate promotion, no
  destructive Git, no push.
- **No owner decision was made.** `OD-1` and `OD-2`…`OD-9` are untouched; nothing was promoted.

---

## INDEPENDENTLY MEASURED EVIDENCE

Every fact below was measured by this lane from the repository at `43c155e7…` (or from the git object
named). No claim is inherited from `COORDINATOR_STATE.md`, from `R-A`'s draft, or from the final
certification's conclusion.

### E-1. Frozen blob identities (all re-derived, all match)

```text
$ git rev-parse 43c155e7:docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md
f0d070f6e34ca107c03c8cfd35b79b246110f4a0        # C² spec — MATCH
$ git rev-parse 43c155e7:docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
f6b89017f61ffc5dce4e6b1f2fe9929b268353f        # v3 plan rev 9 — MATCH
$ git rev-parse 43c155e7:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b      # MATCH
$ git rev-parse 43c155e7:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
d77374e3508b425432fdc87f6e248264dd92de13      # remediated design — MATCH
$ git show 43c155e7:<design> | shasum -a 256
51f436d9715d8a1572858a47236167cf602899921cac04607ae027308ea5310f
$ git show 43c155e7:<design> | wc -l
    1564
$ git rev-parse main ; git rev-parse origin/main
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b        # both, equal
```

### E-2. Current Gate-0 formal state (each independently sourced)

| Field | Value established | Source measured by this lane |
|---|---|---|
| Maturity | `M3_SYNTHETIC_READY` | spec §51, `docs/superpowers/specs/2026-09-13-…-design.md:1783` ("Maturity remains `M3_SYNTHETIC_READY`"); remediated design §1 |
| Stage-B disposition | `NEEDS_WORK` | spec §51 `:1781`; v3 ledger `:944–945` |
| `C12` | `NOT_OBSERVED` | spec §51; v3 ledger `:944` |
| Stage-B `CERTIFIED_CANDIDATE_SHA` | **absent** | `git grep -n CERTIFIED_CANDIDATE_SHA HEAD -- src scripts tests schemas macos` → **no match (exit 1)**; spec §51 `:1779` states none exists |
| `LIVE_V3_PROBE` | `NOT_EXECUTED` | v3 ledger `:944`; hardcoded `"live_v3_probe_executed": False` at `scripts/stage-b-signed-controller.py:680`; `docs/gate0/macos-stage-b-c2-v3-receipt.md` does not exist at `HEAD` |
| Gate promotion | **none** | spec §51 `:1783`; remediated design §15 `NOT_PROMOTED` |
| Generation-A terminal state | `GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` | v3 ledger `:310` (Case-B determination, lines 308–336) |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`, unmodified | `git rev-parse main` == `git rev-parse origin/main` |
| Design status | `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_REMEDIATION_READY_FOR_RECERTIFICATION` / `NOT_CERTIFIED` | remediated design header `:45` and §15 `:1518` |
| Owner decisions | all nine `OD-1`…`OD-9` undecided | final-certification closeout "Owner decisions still required" |

`git ls-files docs/gate0/runs` → empty; `git cat-file -e HEAD:docs/gate0/macos-stage-b-c2-v3-receipt.md`
→ `fatal: path … does not exist in 'HEAD'` (exit 128). No live Stage-B run artifact exists.

### E-3. `MB-1` — the false integrity anchor (three sub-defects, all confirmed)

```text
$ git grep -n 6878197d 7be6105d -- .      # design sha256 at the certified revision
(no output)  exit=1
$ git grep -n de0e1eba 7be6105d -- .      # design blob at the certified revision
(no output)  exit=1
$ git show 7be6105d:docs/agent-runs/run-20260919-…-recovery/ledger.md | grep -oE '\b[0-9a-f]{64}\b' | sort -u
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4      # ONLY 64-hex; found at :117
$ grep -rn 7be6105d docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/
(no output)  exit=1
$ grep -rn de0e1eba docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/
(no output)  exit=1
$ sed -n '203p' docs/agent-runs/run-20260919-…-recovery/ledger.md
| **R1-BLOCKER-1** — the frozen post-remediation head was recorded nowhere while two surfaces
  asserted it was; … | R1 | CONFIRMED | **FIXED** — `COORDINATOR_STATE.md` no longer freezes a moving
  SHA and points at the ledger for lane/certifier SHAs; the ledger records every base/head SHA |
```

- (a) The clause "the sha256 of the remediated design revision is recorded in
  `docs/agent-runs/run-20260919-…/ledger.md`" is **false**: neither the sha256 `6878197d…` nor the
  blob `de0e1eba…` occurs anywhere at `7be6105d`, and that ledger's only 64-hex value is the unrelated
  baseline digest at `:117`. The same ledger declares `R1-BLOCKER-1` **`FIXED`** at `:203`.
- (b) `958fc4f6…` is **not** the artifact under review: `git rev-parse 958fc4f6:<design>` =
  `2755df75f0d87d3dc8d2984d69850055ba1b7c97`, 580 lines (`wc -l`), whereas the certified revision at
  `7be6105d` is blob `de0e1eba…`, 932 lines. The intermediate freeze `44c33c4b` is blob `eb5b08da…`,
  854 lines.
- (c) `COORDINATOR_STATE.md` carries **no** 64-hex digest at its base
  (`grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md` → no match, exit 1) — and it still
  carries none after this lane's annotations (re-verified, exit 1). That property is deliberate and is
  also what the remediation ledger §10 asserts of this surface.
- (d) **Nuance where `R-A` `S-3` is too strong, and `FC4` §3 is too generous:** the clause "records
  every lane/certifier base and head SHA" is **true** for the generation-2 *certifier* heads
  (ledger `:181–185`) and the `44c33c4b` freeze, and **false** for the generation-2 *remediation*
  head `7be6105d`. Both readings are recorded in the candidate; neither is suppressed. This is a
  partial correction to `R-A` `S-3` ("False for the generation-2 remediation head" — accurate as far
  as it goes, but the clause is not false *tout court*).

### E-4. `MB-2` — design self-provenance and the never-certified final revision

```text
$ git rev-parse 7be6105d:docs/audits/…-reproducibility-recovery-design.md
de0e1ebabad696593421105972db8c959ec7c1d5
$ git show 7be6105d:<design> | wc -l          → 932
$ git show 7be6105d:<design> | shasum -a 256  → 6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0
$ sed -n '181,185p' docs/agent-runs/run-20260919-…-recovery/ledger.md
| R1-authority-conformance  | high | `44c33c4b` | … | **NOT_CERTIFIED** |
| R2-reproducibility-evidence | high | `44c33c4b` | … | **NOT_CERTIFIED** |
| R3-security-nonweakening   | high | `44c33c4b` | … | **NOT_CERTIFIED** |
$ sed -n '14p' docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md
`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`
$ sed -n '214,227p' docs/agent-runs/run-20260919-…-recovery/ledger.md
… "the final revision is **NOT independently certified**" …
```

Generation 2 returned `NOT_CERTIFIED` ×3 on `44c33c4b`; the remediation that produced `7be6105d` was
never submitted to a certifier; the 2026-09-20 final certification of `7be6105d` returned
`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED` (FC1/FC2/FC3 `NOT_CERTIFIED`, FC4
`STATE_RECONCILIATION_NOT_ATTESTED`, parent check `FAIL`; `MB-1`…`MB-7`, `NB-1`…`NB-15`). The
remediated design at `43c155e7` now states this chain itself (header `:12–25`, §1, §12, §15) — so the
**design side of `MB-2` is closed at this base**, and what remained open was only the **state surface**,
which carried no record of the 2026-09-20 certification at all
(`grep -n '20260920\|MB-1' docs/gates/gate0/COORDINATOR_STATE.md` → no match, exit 1).

### E-5. `NB-12` — the unqualified "Tasks 1–19 are `DONE`" claim

```text
$ sed -n '616p;619p;621p' docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md
| 15 v3 verdict + terminal sweep | **PARTIAL (fail-closed)** | … | clean envelope returns NEEDS_WORK, never PASS — see B2-22 |
| 18 falsifier sensitivity suite (25/39) | PLANNED | — | — | depends on 15 |
| 20 pre-live freeze/build/evidence/certify | PLANNED | — | — | depends on 19; STOP at live boundary |
$ grep -n '^## ' docs/agent-runs/run-20260915-…/ledger.md | head
3:## OWNER EXECUTION AMENDMENT …
55:## Task 18 — COMPLETE
77:## Task 20 — PARTIAL, with one adjudication required
596:## Task ledger
```

**Confirmed, with the "narrative supersedes" reading independently established:** the table rows
`15 PARTIAL (fail-closed)` / `18 PLANNED` / `20 PLANNED` are superseded by the same document's
narrative — `:40–54` records the Task-15 blocker `B2-22` as **`CLOSED`** with the v3 walk
"**PASS-capable** on the clean synthetic surface", `:55` is the heading `## Task 18 — COMPLETE`
(39 collected/39 passed; full suite `1028 passed, 2 deselected, 0 failed`), and `:77` is
`## Task 20 — PARTIAL`. So the substantive "DONE" claim is defensible, but it is **unqualified on the
state surface**: a reader cannot see the per-task states or the fact that they were later superseded.
This is exactly `NB-12`'s state half. (The design half is closed at this base: the remediated design
§15 `COMPLETED` row now carries "**with the v3 ledger table's per-task states as recorded**".)

### E-6. Findings `S-7`, `S-9`, and the `kind: a-note` tag

- `S-7` (`:23` maturity currency) — **CONFIRMED as staleness of the currency claim only.** The value
  `M3_SYNTHETIC_READY` is re-verified current (E-2). `425d4b1` is the last recorded explicit
  re-verification point; the value is carried forward through `958fc4f6`/`44c33c4b`/`7be6105d`/
  `43c155e7` with no recorded re-verification at any of them.
- `S-9` (tag drift) — **CONFIRMED as `DISCLOSE_ONLY`.** `READY_FOR_OWNER_APPROVAL` at `:44` vs the
  design's former `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_READY_FOR_OWNER_APPROVAL`; both denoted the
  same pending state and both are now superseded.
- **`kind: a-note` — the referenced location `:11` does not survive this lane's verification.** The
  task framing placed a `kind: a-note` tag at `:11`. Measured: `grep -n 'kind\|a-note'
  docs/gates/gate0/COORDINATOR_STATE.md` → **no match** (exit 1) at `43c155e7`; a per-revision scan
  of `425d4b10`, `958fc4f6`, `44c33c4b`, `7be6105d`, `43c155e7` → **no match in any of them**;
  `git log -S 'kind: a-note' -- docs/gates/gate0/COORDINATOR_STATE.md` → **no commit**. `:11` is the
  prose line `> **stale**. They are preserved verbatim as HISTORICAL STATE …`. The tag occurs only in
  the **design** §13 `E-12` row (`:1323`, "`kind: a-note` on S8's `both`→`three` wording") and in
  `R1-authority-conformance.md`, which itself records the label's origin as `NOT_OBSERVED`. This is
  recorded as `NOT_OBSERVED`, disclosed as `DISCLOSE_ONLY`, and **not** overstated into a substantive
  claim about the state surface.

### E-7. Evidence that contradicts the state I am about to record

Recorded explicitly rather than omitted:

1. **The v3 ledger's task table directly contradicts the flat "Tasks 1–19 are `DONE`" reading**
   (`:616` Task 15 `PARTIAL (fail-closed)`, `:619` Task 18 `PLANNED`, `:621` Task 20 `PLANNED`). The
   narrative supersedes the rows, and that is now disclosed inline — but the contradiction is real and
   is preserved, not smoothed.
2. **`FC4` §3 adjudicated `:58`'s "records every lane/certifier base and head SHA" as SUPPORTED**,
   while `R-A` `S-3` calls it false. Both are partially right (E-3(d)); the candidate records both
   readings instead of picking the convenient one.
3. **`COORDINATOR_STATE.md:24` still asserts a Stage-B disposition token**
   (`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`) that is a
   *superseded* phrasing, while its parenthetical invariant (`no Stage-B CERTIFIED_CANDIDATE_SHA`) is
   still true. This was **already** annotated at `:25` in the 2026-09-19 pass and is not re-annotated
   here; noted so the omission is deliberate rather than missed.
4. **The `run-20260919` ledger's `:203` `FIXED` declaration remains byte-unchanged and still reads
   `FIXED`** in the repository. It is superseded by forward disclosure in the remediation ledger §10
   and by this lane's annotation, **not** by editing the historical ledger. A reader of that ledger
   alone will still see a false `FIXED`.
5. **The design's own §15 `PASS` accounting** ("No `PASS` is claimed for Gate 0, Stage B, this design,
   or any generation") coexists with the literal `PASS` strings it enumerates; this lane found no
   contradiction there, but notes the design is the artifact whose certification returned
   `NOT_CERTIFIED`, so no `PASS` anywhere may be read as a Gate-0 pass.
6. **Canonical controller HEAD is `43c155e7` locally but `origin/controller/gate0/portfolio-v1` is
   `9c3fea78`** — i.e. the local controller branch is *ahead of* its remote by the remediation commit.
   No push occurred in this lane and no remote-durability claim is made.

---

## STATE-SURFACE CORRECTIONS APPLIED

All corrections are **forward annotations**. Framework rule honoured: *delete nothing*. The
pre-existing 62 lines at `43c155e7` are byte-identical to `HEAD:docs/gates/gate0/COORDINATOR_STATE.md`
(blob `7b1880e5dbd8444b9761c7487074fac6fe855e92`); no pre-existing line was rewritten, reordered or
removed. The change is **36 insertions, 0 deletions**, at seven insertion points.

Baseline blob and per-line diff:

```text
$ git diff --numstat -- docs/gates/gate0/COORDINATOR_STATE.md
36      0       docs/gates/gate0/COORDINATOR_STATE.md
$ git diff -U0 | grep -cE '^-[^-]'
0
$ git diff -U0 | grep -E '^@@'
@@ -15,0 +16,24 @@
@@ -23,0 +48 @@
@@ -29,0 +55 @@
@@ -39,0 +66 @@
@@ -44,0 +72,2 @@
@@ -58,0 +88,6 @@
@@ -59,0 +95 @@
```

Every hunk is a pure insertion (`-N,0 +M,K`), i.e. no line was modified or deleted in any hunk.

### Insertion 1 — after original `:15` (new `:16–39`)

Anchor line (unchanged): `> lane memos: docs/agent-runs/run-20260919-…/lanes/.`

Added: a blank blockquote separator plus a **second STATE RECONCILIATION NOTICE (2026-09-20)** block
that (i) identifies this lane, its frozen base, its exclusive-ownership write set and its scope, (ii)
reaffirms that nothing below was deleted or rewritten, and (iii) records the **independently
re-verified current formal Gate-0 state** (maturity `M3_SYNTHETIC_READY`; Stage B `NEEDS_WORK`;
`C12 = NOT_OBSERVED`; `LIVE_V3_PROBE = NOT_EXECUTED`; no Stage-B `CERTIFIED_CANDIDATE_SHA`; no Gate
promotion; Generation A terminal at `GOAL_BLOCKED_TECHNICAL` /
`BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`; the three frozen blobs; canonical `main` =
`e551bec3…`), and states that the recovery design is now a **remediated, `NOT_CERTIFIED`** revision
rather than an owner-approval candidate.

### Insertion 2 — after original `:23` (new `:48`)

Anchor line (unchanged): `  - **CURRENT:** verified unchanged at 425d4b1; maturity remains M3_SYNTHETIC_READY.`

Added: **STALENESS QUALIFICATION** — the value is correct and re-verified from spec §51 `:1783` and
design §1; what is stale is the *currency claim*, since `425d4b1` is only the last *recorded explicit
re-verification point* and the value is carried forward through the later heads. Closes `S-7`.

### Insertion 3 — after original `:29` (new `:55`)

Anchor line (unchanged): the `SUPERSEDED BY:` bullet ending `… still requires its own separate authorization (plan Step P).`

Added: **QUALIFICATION** carrying the v3 ledger's per-task table states (Task 15 `PARTIAL
(fail-closed)` `:616`; Task 18 `PLANNED` `:619`; Task 20 `PLANNED` `:621`) **and** the
narrative-supersedes note (B2-22 `CLOSED` at `:40–54`; `## Task 18 — COMPLETE` at `:55`; `## Task 20 —
PARTIAL` at `:77`), with the honest resulting reading. **This is the `NB-12` state-half fix.**

### Insertion 4 — after original `:39` (new `:66`)

Anchor line (unchanged): the `WORDING NOTE (2026-09-19)` bullet.

Added: a **DISCLOSE-ONLY** note recording (a) that the design's §13 `E-12` row is titled "`kind:
a-note` on S8's `both`→`three` wording", (b) that the tag appears in **no** revision of this file that
was inspected, with the commands and exit codes, (c) that its origin is therefore `NOT_OBSERVED` here
as it is in `R1`'s own register, and (d) that no change is made for a `DISCLOSE_ONLY` item.

### Insertion 5 — after original `:44` (new `:72–73`)

Anchor line (unchanged): the `CURRENT reproducibility-recovery frontier (2026-09-19)` bullet ending
`… no Gate promotion.`

Added two lines:

- **CURRENT** — the full verified chronological provenance chain (generation 1 `958fc4f6…` →
  generation 2 on `44c33c4b…` returning **`NOT_CERTIFIED` ×3** → remediation generation 2 producing
  `7be6105d…`, never certified → 2026-09-20 final certification returning
  **`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`** → remediation generation 3 producing
  `43c155e7…`, `NOT_CERTIFIED`), the explicit statement that **the design never "survived" a
  certification that returned `NOT_CERTIFIED`**, the corrected current design status
  (`…_REMEDIATION_READY_FOR_RECERTIFICATION` / `NOT_CERTIFIED`, owner approval pending), and the
  **outstanding** items: an independent certification pass that has not occurred, **all nine owner
  decisions `OD-1`…`OD-9` undecided** (with `OD-3`'s framing requiring correction first per `MB-6`),
  `IMPLEMENTATION_AUTHORIZED = NO`, `LIVE_PROBE_AUTHORIZED = NO`. **This is the "recovery-frontier
  bullet" fix.**
- **DISCLOSE-ONLY (status-token drift)** — records `S-9` and why it is moot now.

### Insertion 6 — after original `:58` (new `:88–93`)

Anchor line (unchanged): the `CURRENT controller head (2026-09-19)` bullet ending `… canonical main
was not written or merged.`

Added a **CORRECTION** heading line plus five sub-items (a)–(e):

- (a) the false anchor claim, with the two failing `git grep` commands and exit codes, the ledger's
  single 64-hex value at `:117`, the no-match greps for `7be6105d`/`de0e1eba` in the `run-20260919`
  directory, and the `:203` `R1-BLOCKER-1` `FIXED` declaration — with the statement that the
  historical ledger is **not edited**;
- (b) the wrong snapshot anchor (`958fc4f6` = blob `2755df75…`, 580 lines) versus the certified
  artifact (`de0e1eba…`, 932 lines), plus the intermediate `44c33c4b` freeze (`eb5b08da…`, 854 lines);
- (c) **where the anchor actually lives**: the remediation ledger §10 for blob + full sha256 + line
  count (values re-verified by this lane), with the **commit SHA stated from `git rev-parse`** and the
  explicit note that §10 does *not* contain it and defers it to `closeout.md`, which **does not exist
  at this lane's base** (with the failing `git cat-file -e` command and the run directory's tracked
  contents), plus the observed untracked canonical-worktree `closeout.md` recording it at `:43`/`:53`
  and the caveat that it is not durable until committed;
- (d) the partly-false coverage clause, recording **both** readings (`FC4` §3's SUPPORTED and `R-A`
  `S-3`'s false-for-the-remediation-head);
- (e) the consequence for owner approval.

**Integrity decision recorded here.** The candidate deliberately carries **no 64-hex digest**. This
lane's first draft of (a) and (c) inlined the full `c6e5d058…` and
`51f436d9715d8a…` values; that would have falsified (c)'s own "this surface carries no digest" clause —
**the exact `MB-1` defect class, self-inflicted** — and would have created a second, drift-prone digest
home, contrary to `R-A` Additional analysis 1 and to the remediation ledger §10's statement that
"`COORDINATOR_STATE.md` carries **no** digest; it points at this ledger". Both were changed to
abbreviated forms before the file was finalised, and the property was re-verified afterwards
(`grep -nEo '[0-9a-f]{64}'` on the edited file → no match, exit 1).

### Insertion 7 — after original `:59` (new `:95`)

Anchor line (unchanged): the first `State-surface ownership note`.

Added a **second ownership entry** recording that this turn's reconciliation was performed by a
**separate, exclusive-ownership** lane that is **not** the design's author (which is what
`STATE_MAINTENANCE_PROTOCOL` §2 requires), its branch/worktree/write-set boundaries, the
history-preservation counts (`41`/`0` at `425d4b10`; `59`/`0` at `43c155e7`), the honest statement that
**the parent independently verified the candidate** but that the surface remains `NOT_CERTIFIED` as an
attested state because no independent certification pass over `43c155e7` has occurred, and that
`OD-1` and every other owner decision remain undecided.

---

## HISTORY-PRESERVATION VERIFICATION (mechanical)

```text
$ wc -l docs/gates/gate0/COORDINATOR_STATE.md            # before → after
      62   →   98
$ grep -c '[^[:space:]]' docs/gates/gate0/COORDINATOR_STATE.md
      59   →   95
$ git diff --numstat
36      0
$ git diff -U0 | grep -cE '^-[^-]'
0

# per-line presence check: every non-empty line of the base file must appear verbatim
BASE=425d4b10 total_lines=43 nonempty=41 missing_count=0
BASE=43c155e7 total_lines=62 nonempty=59 missing_count=0

# digest-freeness of the state surface, before and after
64-hex scan on base file   → no match (exit 1)
64-hex scan on edited file → no match (exit 1)
```

- **`41` pre-existing non-empty lines at `425d4b10`, `0` missing** — the first ownership entry's claim
  is independently re-verified, exactly as `FC4` §6 measured it.
- **`59` pre-existing non-empty lines at this lane's base `43c155e7`, `0` missing** — the required
  property for this lane's own edit.
- **Insertions only: 36 added, 0 deleted, 0 modified.** No hunk contains a `-` line.

## NOT_OBSERVED REGISTER

- **The tag `kind: a-note` and its meaning/origin** — `NOT_OBSERVED`; absent from every inspected
  revision of `COORDINATOR_STATE.md` and from `git log -S`. Reported `DISCLOSE_ONLY`.
- **Any independent certification of the remediated design `43c155e7`** — `NOT_OBSERVED`; none exists,
  and this lane could not and did not create one.
- **`origin/controller/gate0/portfolio-v1` and `origin/main` "at read time"** — `NOT_OBSERVED` via
  network: no `git fetch` or other network request was performed. All remote statements are read from
  local refs only.
- **Whether the remediation run's `closeout.md` will be committed, and with what content** —
  `NOT_OBSERVED` as durable evidence. Only the untracked canonical-worktree file was observed.
- **Content of `docs/gate0/runs/`** — `NOT_OBSERVED` (not enumerated); `git ls-files docs/gate0/runs`
  is empty, and no v3 receipt exists at `HEAD`.
- **`MB-3`…`MB-7` substance** — `NOT_OBSERVED` by measurement in this lane; read only in the
  final-certification closeout and in the remediated design §14.3. This lane's verdicts do not depend
  on them, and it makes no claim about whether they are closed.
- **The 12 lane memos' individual claims** — `NOT_OBSERVED` beyond the specific rows cited here.
- **`docs/project/01_CURRENT_STATE_AND_HANDOFF.md` currency** — `NOT_OBSERVED`; out of this lane's
  scope and write set (`NB-15` / design `E-31`, `PARKED`).
- **Whether plan revision 9 was ever formally owner-*approved* as distinct from its pre-live scope
  being owner-*authorized*** — `NOT_OBSERVED` (same limitation `R-A` recorded); the durable record
  found is the scope authorization at v3 ledger `:339–341`.

## DELTAS FROM `R-A`'s DRAFT (where its claims did not survive verification as written)

1. **`R-A`'s draft replacement for `COORDINATOR_STATE.md:58` is a *rewrite*, not an annotation.** Its
   block opens "**CURRENT controller head (2026-09-20):**" and replaces the original bullet's text.
   This lane's binding constraint is *delete nothing*, so the draft was **not** adopted as a
   replacement. Its factual content was verified and carried as a forward annotation with the original
   bullet preserved verbatim above it.
2. **`R-A`'s draft asserts the anchor "git blob + sha256 + line count" is recorded in the remediation
   ledger but says nothing about the commit SHA's location.** Measured: the ledger §10 explicitly
   **excludes** the introducing commit SHA and defers it to `closeout.md`; the `closeout.md` **does
   not exist at `43c155e7`**. Adopting the draft unamended would have recreated an `MB-1`-class
   under-specification. The candidate states the commit SHA from `git rev-parse` and says where each
   value lives.
3. **`R-A`'s draft would place the design's full sha256 inside `COORDINATOR_STATE.md`**
   (`sha256 \`6878197d…\`` for the prior revision), which conflicts with its own Additional analysis 1
   recommendation that "`COORDINATOR_STATE.md` must carry no digest at all". Measured: the surface
   carried none before and carries none after this lane's edit. The candidate keeps it digest-free.
4. **`R-A` `S-3` is too strong.** The named ledger *does* record every generation-2 **certifier**
   base/head SHA and the `44c33c4b` freeze; only the generation-2 **remediation** head `7be6105d` and
   the design blob `de0e1eba` are missing. `FC4` §3 adjudicated the clause `SUPPORTED`; the accurate
   answer is "partly false, and true under the certifier-only reading". Both are recorded.
5. **`R-A` placed `kind: a-note` in a scan of the state surface without asserting a line.** The task
   framing localized it to `:11`. Measured: it is in **no** revision of the state surface and at
   neither `:11` nor anywhere else; it exists only in design §13 `E-12` and in `R1`'s memo, whose own
   register calls its origin `NOT_OBSERVED`. Recorded as `NOT_OBSERVED`, not as a substantive defect.
6. **`R-A`'s `S-7` framing ("stale") did not survive unqualified.** The maturity *value* is not stale —
   it is re-verified current from spec §51 and design §1. Only the *currency claim* is stale. The
   candidate says exactly that rather than labelling the bullet stale wholesale.
7. **`R-A`'s `S-5` ("no record of the 2026-09-20 final certification") is confirmed**, but note the
   file *does* contain `NOT_CERTIFIED` strings (line 31, the Phase-A v2 waves). The precise defect is
   the absence of the **recovery-design** certification record, not the absence of the token
   everywhere. Stated precisely in the candidate.

## FINAL VERDICT

**`COMPLETE`.** The two state-surface defects that the 2026-09-20 independent final certification
returned as `MB-1` and `MB-2` are corrected on the candidate state surface as **forward annotations**,
together with the `NB-12` state half and the `FC4`/`R-A` `S-4`/`S-6`/`S-7`/`S-8`/`S-9` items and one
`DISCLOSE_ONLY` `NOT_OBSERVED` tag item. **Nothing was deleted** (36 insertions, 0 deletions; 41/41 and
59/59 pre-existing non-empty lines preserved; the surface remains digest-free). Every correction cites
a command this lane ran or a git object it inspected. **No owner decision was made, nothing was
promoted, and no historical ledger, memo, design, spec, plan or canonical-main file was edited.** The
candidate is itself **`NOT_CERTIFIED`** and awaits an independent certification pass; the parent
independently verified it, and that verification is disclosed on the surface rather than implied.

**This lane's verdict: `STATE_RECONCILIATION_COMPLETE — MB-1 and MB-2 closed on the state surface,
NB-12 qualified, history-preserving (0 missing lines, insertions only), 0 owner decisions taken.`**
