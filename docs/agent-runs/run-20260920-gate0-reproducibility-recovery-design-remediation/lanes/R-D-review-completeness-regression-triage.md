# R-D — Review-completeness and regression triage over MB-1…MB-7 and NB-1…NB-15

**Lane:** `R-D-review-completeness-regression-triage` (REVIEW_ONLY independent verification lane; did
not author the design, did not author any finding, read no sibling lane memo of this run)
**Run:** `run-20260920-gate0-reproducibility-recovery-design-remediation`

---

## 0. MANDATORY PREFLIGHT (observed verbatim, before any substantive work)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-remediation-20260920/lanes/R-D-review-completeness-regression-triage
branch=agent/run-20260920-gate0-reproducibility-recovery-design-remediation/R-D-review-completeness-regression-triage
base_sha=9c3fea78c3356829a4ac0459b656066c059346e6
head_sha=9c3fea78c3356829a4ac0459b656066c059346e6
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/R-D-review-completeness-regression-triage.md
```

`head_sha` was observed with `git rev-parse HEAD` **equal to** `base_sha`; the branch is not `main`;
the worktree is the assigned lane worktree and is **not** the canonical controller worktree;
`git status --porcelain` was empty at start.

| Check | Command (workdir = lane worktree) | Observed |
|---|---|---|
| HEAD == base_sha | `git rev-parse HEAD` / `git rev-parse --abbrev-ref HEAD` | `9c3fea78c3356829a4ac0459b656066c059346e6` / `agent/run-…/R-D-review-completeness-regression-triage` |
| tree clean at start | `git status --porcelain` | empty |
| worktree ≠ canonical | `pwd` vs canonical worktree list | lane path; canonical is `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` (`controller/gate0/portfolio-v1`, separate locked worktree) |
| canonical main | read-only `git rev-parse main` in canonical | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (unchanged) |

**Object integrity (independently re-verified, not taken from the brief):**

| Item | Value | How |
|---|---|---|
| Design at base | blob `de0e1ebabad696593421105972db8c959ec7c1d5`, sha256 `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0`, 932 lines | `git rev-parse HEAD:<design>`, `shasum -a 256`, `wc -l` |
| Design at the certified base `7be6105d` | **the same blob** `de0e1eba…` | `git rev-parse 7be6105d:<design>` |
| Design delta `7be6105d..base` | **empty** | `git diff --stat 7be6105d..HEAD -- <design>` → no output |
| `COORDINATOR_STATE.md` at base vs `7be6105d` | **the same blob** `7b1880e5dbd8444b9761c7487074fac6fe855e92` | `git rev-parse` both |

**Consequence, stated explicitly:** every `:N` reference in the closeout and in FC1/FC2/FC3/FC4 is
**valid at my base SHA** — there is no line drift to report for the design or the state surface. The
only drift class present is *stale self-citation inside the design* (NB-9), not reviewer drift.

## 1. Model / reasoning

**Declared intent:** `deepseek-flash`, reasoning `high`. `deepseek-max` is not authorized and is not used.

| Surface | Observed | How |
|---|---|---|
| Session default | `provider: deepseek-official`, `model: deepseek-flash`, `reasoningEffort: high` | `~/.dsh/settings.yaml` → `agent-default-model` |
| My own child session descriptor | `"agentProvider":"deepseek-official"`, `"agentModel":"deepseek-flash"`, `"agentReasoningEffort":"high"`, `"origin":"subagent"`, `"parentSession":"session-869e6fa1-c55a-485e-b740-05bdf153961f"` | `zstd -dc ~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/579e28ec-cb00-496d-b48d-f87256509c8d/session.v3.jsonl.zstd` |

**`VERIFIED EFFECTIVE` = `deepseek-flash` / `high`**, read from my own child-scoped descriptor, not
merely the global default. **Limitation, recorded not glossed:** the descriptor proves what the runtime
recorded for this child; the per-request reasoning budget actually spent is `NOT_OBSERVED` (no
per-request reasoning trace exists on this surface). `ESCALATION_REQUIRED` did not trigger; this
lane's scope was within the assigned reasoning level.

## 2. Scope, method, and one scope boundary

**Scope.** This lane does **not** re-litigate each finding in isolation. It does five things: (1) a
union/inventory mapping of MB-1…MB-7 and NB-1…NB-15 with section+line ranges and couplings, plus
overlap/duplication, evidence imprecision, and repair-displacement detection; (2) coupled-findings
detection at the three seams between the expected R-A/R-B/R-C groups; (3) strict next-certification
blocker prediction, including predicting which non-blocking comments become blockers and which must
remain disclosed only; (4) `FIX_NOW` / `DISCLOSE_ONLY` / `PARK_WITH_REASON` triage with framing
corrections; (5) a mechanical terminology/consistency sweep with commands and observed counts.

**Method.** Every claim below cites a file+line, a git object, or a command with observed output. No
vote was taken. I read no sibling lane memo of this remediation run (none existed at my base in my
worktree at the time of reading); the readers I used are the frozen artifacts of the
`run-20260919` design run and the `run-20260920` final-certification run.

**Scope boundary (recorded because it changes what the parent should do next).** The canonical
controller worktree currently holds the recovery design as an **uncommitted working-tree edit**, so
the remediated design exists at **no commit**:

```
git -C <canonical> status --porcelain -uno
 M docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
git -C <canonical> rev-parse HEAD:<design>            → de0e1ebab696593421105972db8c959ec7c1d5   (932-line base)
shasum -a 256 <canonical>/<design>                    → 52daae50356f7dbcada1b66ea12a6d89a2b3f313b59720ed0bbfa4a90bb97163
wc -l <canonical>/<design>                            → 1064  (mtime 2026-09-20T01:04:34)
ls <canonical>/…/run-20260920-…-design-remediation/   → ledger.md only (untracked, mtime 01:03:03); no closeout.md
```

I did **not** read or review that uncommitted edit: the frozen object of this lane is `de0e1eba…` at
`9c3fea78`, and reviewing a concurrently-mutating uncommitted revision would be unsound. Two
consequences are reported as process facts, not as findings about the edit: the remediated revision
cannot be bound by any certifier until it is committed, and the working-tree header already points at
`…-design-remediation/ledger.md` and "this run's closeout record" as its integrity anchor — the same
*shape* as MB-1 unless the commit+ledger+closeout record the blob/sha256/commit-SHA together. This was
messaged to the parent before this memo was written.

---

## 3. Full MB / NB mapping table

Grouping per the parent's expectation: **G1** = MB-1/2/3 provenance/state-document integrity;
**G2** = MB-4/5 evidence lifecycle/order/immutability; **G3** = MB-6/7 owner-decision/baseline
semantic consistency. All line numbers are at base `9c3fea78` (`de0e1eba…`, 932 lines).

### 3.1 Material blockers

| ID | Headline (as the closeout defines it) | Raised by | Design section + lines at base | Coupled to | Evidence precision at base | Repair-displacement risk |
|---|---|---|---|---|---|---|
| **MB-1** | `COORDINATOR_STATE.md` asserts a design-integrity anchor that does not exist, and the recovery ledger declares the corresponding blocker `FIXED` | FC1 B-1, FC4 B-1 | `COORDINATOR_STATE.md:58`; `run-20260919/ledger.md:203`; design `:49`; §14 `:885–907` | MB-5 (same "run ledger" locator), MB-2 (state self-description), NB-12 | **Accurate.** I re-falsified it at base: `grep -nE '[0-9a-f]{64}' run-20260919/ledger.md` → one hit only (`:117`, `c6e5d058…`); `grep -nE '7be6105d|6878197d|de0e1eba' run-20260919/ledger.md` → exit 1. `sed -n '885,907p' <design> \| grep -oE '[0-9a-f]{40}'` → **no output**: §14 really contains no SHA | **High.** See §4.1(vi)/(vii) |
| **MB-2** | The design's self-representation of its own certification provenance is wrong for the artifact held, and it never discloses that its final revision was never certified | FC4 B-2/B-3/B-4, FC1 partial | `:7–9`, `:16–23`, §12 `:858–860`, §14 `:885`, `:303`, `:753`, §15 `:930–932` | MB-1 (anchor), MB-3 (same remediation record), NB-12 | **Accurate.** `:858–860` is future-tense for a generation that already returned `NOT_CERTIFIED` ×3; `:930–932` says "survived … two certification generations whose blockers were resolved"; `:303`/`:753` carry "(after certification generation 2)" markers | Medium — a header-only fix leaves §15 `:930–932` (the formal Standing section) overstating |
| **MB-3** | §2.4's stated tracked corroboration for OD-1(a) is contradicted by the plan revisions it cites and by the design's own §13 E-5 | FC1 B-2 | `:178–182`; §13 E-5 `:874` | MB-6 (OD-1 semantics), MB-2, NB-11 (citation-accuracy family) | **Accurate, with one compressed citation.** Verified independently: rev 1 `1dab3402` → `grep -c c6e5d058` = **0**; rev 2 (`511fa90:33–34`) and rev 3 (`d1945ba:34–35`) carry the two rows including "Signed-bundle entitlement extraction … (identical to the rendered policy)"; rev 4 (`8ec3d41` → blob `ea4b660b`) has the row **without** the qualifier. The closeout's `511fa90:33`, `d1945ba:34` names the *first* of rev-3's two rows; see §5 row W-2 | Medium — see §4 seam 3 |
| **MB-4** | §5.7 C7a's `EVIDENCE_NOT_RETAINED` row is unsatisfiable at the step it is bound to, and §5.7 and §8 bind it to different steps | FC2 blocker 1 | §5.7 `:472–479` (row `:479`), §5.2 `:338`, §8 `:641`, §5.1 `:315–316`, §5.2 checklist `:340–341` | MB-5 (same C7a block), NB-3, NB-6, NB-8, new RD-4 | **Accurate.** I reproduced the mechanism in a throwaway repo: `?? docs/gate0/runs/genB/` → `A  docs/gate0/runs/genB/A1.json` → clean only after a commit. §5.2's C12 row `:338` lists only the three `EVIDENCE_PACKAGE_*` codes; it does **not** list `EVIDENCE_NOT_RETAINED` | **High.** See §4.1(i) |
| **MB-5** | The pre-build anchor's anti-laundering property is asserted, not delivered | FC2 blocker 2 | §5.3 A14 `:362`, A17 `:365`; §5.7 `:468–471`; §5.4 step 1 `:371–372`; C7a row 1 `:476` | MB-1 (same locator), MB-4 (same table), NB-5 (A7 inert), new RD-2 (A14 scope) | **Accurate.** A7 is in the anchor set (`:365`, `:469`) but absent from the C7a post-check set (`:476` checks only A1/A2/A14/A15). "the run ledger" is not disambiguated | **High.** See §4.1(ii) and RD-2 |
| **MB-6** | The recommended grant instrument (OD-3/M1) still authorizes superseding the only baseline-relative anti-widening predicate that §5.7b requires be retained | FC3 blocker 1 | §10 OD-3 `:697`, `:698–701`, `:713–715`, `:724–726`; §5.7b `:496`, `:506–509`; §7 `:599`; §8 `:631`, `:644`; OD-8 `:736–759` | MB-3 (same OD-1 decision), MB-7 (both OD-1-conditional), NB-8 and new RD-1 (both interact with B1's satisfiability) | **Accurate.** Grep confirms `:713` "**M1** … an **owner ruling** superseding Step D clause 1 for generation B" against `:508–509` "the correct action is to **keep** the baseline check, not to supersede it". No §8 code covers "OD-1(a) selected while B1 is not applied" (the §8 table `:620–645` has no such row) | **High.** See §4.1(iii) |
| **MB-7** | The newly added load-bearing A16 contradicts §5.5's generation-separation rule | FC3 blocker 2 (+ flagged non-blocking by FC2 N-3) | A16 `:364`; §5.5 `:412–413`; §5.7b `:514`; §8 `:644`; A12 `:360`; §5.5 `:414–415` | MB-6 (OD-1 conditioning), NB-5 + FC3 N-5 (no creating step, no consuming predicate), §5.2 checklist `:340–341` | **Accurate.** A16 occurs at only four places (`:364`, `:514`, `:644`, `:712`) — never in §5.2's C1–C12 table and never in a post-check set | **High.** See §4.1(iv) |

### 3.2 Non-blocking comments (closeout numbering)

| ID | Design location(s) at base | Coupled to | Evidence precision | Disposition (§6) |
|---|---|---|---|---|
| **NB-1** | §1 `:61` | §5.1 `:315–316`; `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:40` | **Accurate, understated** — it is a self-violation of the design's own §5.1 rule, not merely "environment-dependent" | `FIX_NOW` (**predicted blocker PB-1**) |
| **NB-2** | §2.3 `:106–108`; corrected at E-2 `:871` | — | Accurate | `FIX_NOW` |
| **NB-3** | §5.2 `:340–341`; §8 `:631`, `:640`, `:641`, `:643`, `:644` | MB-4 (rebinding), MB-7 (new predicate), NB-5 | Accurate; also note §5.2's C12 row `:338` omits `EVIDENCE_NOT_RETAINED` entirely | `FIX_NOW` (**predicted blocker PB-2**) |
| **NB-4** | §5.4 step 6 `:389` | NB-1 (untracked-scratch theme) | Accurate; heading "**measured, not assumed**" (`:384`) is false for this row | `FIX_NOW` |
| **NB-5** | §5.3 A4 `:352`, A5 `:353`, A8 `:356`, A9 `:357`, A15 `:363`, A16 `:364`, A17 `:365`; A7 `:365` vs `:476` | MB-7 (A16), MB-5 (A7), §5.2 `:340–341` | **Understated.** §5.2 names no creating step for A6/A7/A10/A11/A13 either, and **A13 has no creating step at all** (`grep`: A13 occurs only at `:361`, `:661`, `:768`). It also omits the *consuming-predicate* gap (FC3 N-5) | `FIX_NOW` (**predicted blocker PB-3**) |
| **NB-6** | §5.2 C7a `:331`; §14 `:895` | MB-4 (same step) | Accurate but **under-inclusive**: "pre-sign" also occurs at `:400`, `:597`, `:605` | `FIX_NOW` |
| **NB-7** | §8 `:634`; §5.6 `:425–428` | MB-6 (under OD-1(b) only V2 remains) | Accurate | `FIX_NOW` |
| **NB-8** | §5.7 `:465–467`; `stage-b-build-app.sh:4,:9,:11,:19` | MB-6 (B1 is falsified by the obvious fix), RD-1 | **Framing overstated** — see §5 row W-1 | `FIX_NOW` + framing correction |
| **NB-9** | §1 `:55` | — | Accurate. `git show 425d4b10:<state>` \| `grep -n M3_SYNTHETIC_READY` → `:13`; at base → `:22` | `FIX_NOW` |
| **NB-10** | §3 finding 13 `:245`; E-11 `:880` | MB-2 (same accuracy family) | Accurate; should add that `:245` remains unreconciled in place | `FIX_NOW` |
| **NB-11** | §1 `:53` (plan `:11`); §2.2 `:88` (spec §28) | MB-3 (citation accuracy) | Accurate; **two distinct findings compressed into one NB** (FC1 NB-2 and FC1 NB-3) | `FIX_NOW` (split) |
| **NB-12** | E-10 `:879`; §15 `:919`; `COORDINATOR_STATE.md:29` | MB-2, NB-1 | Accurate; **two distinct findings compressed** (FC2 N-10 and FC4 R-B) | `FIX_NOW` (split) |
| **NB-13** | §5.7c `:516`; §5.8 `:532` | — | Accurate | `FIX_NOW` |
| **NB-14** | `:215–218`; plan `:71` | — | Accurate (I verified plan `:71` cites "(Task 3 step 7)" while plan `:648` is "Commit" and `sed -n '442,651p' plan \| grep -i entitle` → exit 1) | `FIX_NOW` (disposition only) |
| **NB-15** | `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` | — | Accurate | `PARK_WITH_REASON` |

### 3.3 Overlap / duplication the parent must not double-fix

| Overlap | Note |
|---|---|
| MB-6 **absorbs** FC1 NB-4 ("OD-3's operative clause is written in the OD-1(b) form") | Same text at `:699–707`. Fix once, at MB-6. |
| MB-7 **absorbs** FC2 N-3 | Same A16/§5.5 conflict. |
| MB-3 **absorbs** FC2 N-1 | Same `:178` "revisions 1–3". |
| MB-4 **absorbs** FC3 N-1 | Same `:479` row. |
| MB-1 **absorbs** FC4 B1; MB-2 **absorbs** FC4 B2/B3/B4 | Fix once each. |
| NB-3 **overlaps** NB-6 at C7a | NB-3 = the completeness claim; NB-6 = the terminology. Distinct edits, same table. |
| NB-5 **partially overlaps** FC3 N-5 | NB-5 = no creating step; FC3 N-5 = no consuming predicate + no enumerated §27-rule-4 binding. **Both must be fixed or A16 remains unverifiable.** |
| NB-8 **overlaps** FC3 N-4 | NB-8 = which env vars are named; FC3 N-4 = B1's satisfiability preconditions. Coupled, not identical. |
| NB-11 and NB-12 are each **two** findings in one bullet | Risk of under-fix; split them. |
| NB-1 conflates FC2 §3.9 and FC4 B5 | Same underlying fact; fine as one. |

### 3.4 Do I confirm the expected three-group classification?

**CONFIRMS the primary group assignment of all seven MBs; CONTRADICTS it as a partition.**

- Primary membership is right: MB-1/2/3 are predominantly provenance/state-document defects; MB-4/5 are
  predominantly evidence-lifecycle/order/immutability defects; MB-6/7 are predominantly owner-decision/
  baseline-semantic defects. Nothing in the repository evidence contradicts the primary assignment.
- But three MBs have **material secondary membership in another group**, so a lane that treats the
  partition as a partition will miss work:
  - **MB-3 ⊆ G1 and G3.** Its subject is tracked provenance (G1), but its *function* is the
    corroboration for OD-1, which is the G3 security-relevant owner decision (§10 `:668–681`).
  - **MB-6 ⊆ G3 and G2/security.** Its subject is the grant instrument (G3), but the predicate at stake
    is the anti-widening evidence check evaluated on artifact A3 (G2).
  - **MB-7 ⊆ G3 and G2.** §5.5's rule and A16's definition are artifact-set/evidence-lifecycle content
    (G2), while the contradiction is created by the OD-1(a) satisfaction semantics (G3).
- Two MBs are also **cross-file/cross-run**, not design-local: MB-1 lives in
  `COORDINATOR_STATE.md:58` + `run-20260919/ledger.md:203`; MB-2 lives partly in the design's own header
  and §15. Neither is closable by editing the design alone.
- The remediation lane partition (R-A: MB-1/2/3; R-B: MB-4/5; R-C: MB-6/7 — per the run ledger §4)
  reproduces the partition exactly, which is why §4 below exists.

---

## 4. Coupled-findings detection at the three seams

### 4.1 Seam artefacts the partition can miss (the two-way gap)

The partition assigns NB-1…NB-15 exhaustively across R-A/R-B/R-C (R-A: 2,9,10,11,12,13,14,15;
R-B: 1,3,4,5,6,8; R-C: 7 — 15/15), but **six lane comments appear in no lane's scope** because they
are absent from both the MB set and the NB set (§5, rows O-1…O-6). Additionally, four couplings sit
exactly on a lane boundary and are owned by neither:

| # | Coupling | Evidence |
|---|---|---|
| S-1 | **A16's creating step and consuming predicate (R-B's NB-5) vs A16's load-bearing contradiction (R-C's MB-7)** | `:364` (definition), `:514`, `:644`, `:712`; §5.2 `:324–338` has no A16 row; §8 `:620–645` has no code for a missing/incorrect A16; §5.5 `:414–415` says binding is enforced "by the §27-rule-4 bindings" but enumerates none |
| S-2 | **The "run ledger" anchor locator (R-B's MB-5) vs the falsified ledger anchor (R-A's MB-1)** | §5.7 `:468–471` "record the digests of A1, A2, the manifest A14, the entitlements allowlist A15, and the tool-source identity A7 **in the run ledger**" vs `COORDINATOR_STATE.md:58` "the sha256 of the remediated design revision **is recorded in** …`ledger.md`" (falsified in §3.1 MB-1) |
| S-3 | **B1's satisfiability preconditions (unassigned) vs the Tier-0 relocation fix (R-B's NB-8) vs the retained predicate (R-C's MB-6)** | §5.7b `:498`; §5.7 `:465–467`; §7 `:599`; `stage-b-build-app.sh:4,:9,:11`; renderer `:20` |
| S-4 | **§5.2's certifier checklist (R-B's NB-3) vs the predicates the other two lanes introduce** | `:340–341` "Every failure code in the §8 table is bound to a step above, and every step above has at least one code. This correspondence is a checklist item for any future certifier." |

### 4.2 Seam 1 — provenance ↔ lifecycle

**Concrete sentence where a G1 fix falsifies a G2 claim, and vice versa.**

> §5.7 `:468–471`: "**Anchors recorded before the build.** Before invoking the build, record the
> digests of A1, A2, the manifest A14, the entitlements allowlist A15, and the tool-source identity A7
> **in the run ledger**. The manifest and its digest are therefore fixed **before** the build exists, so
> a post-build manifest rewrite cannot launder a clobbered artifact."

> §5.3 A17 `:365`: "`signer-input-anchors.json` | the pre-build anchors required by §5.7 (digests of
> A1, A2, A14, A15, A7)"

> §5.2 C12 `:338`: "**One** evidence-package commit, whose direct parent is the frozen substantive
> candidate"

If MB-1's correction establishes the G1 rule that *no* untracked or uncommitted location may be a
claimed anchor (`COORDINATOR_STATE.md:58` is false precisely because the named ledger does not contain
the value), then MB-5's anchor can no longer be "the run ledger" unless that ledger location is itself
committed **before** the build. But A17 — the only artifact home for the anchors — is an artifact of the
C12 evidence package (`:365` + `:338`), i.e. it is created **after** the build. So:

- Route (a): require a pre-build commit of the anchor → contradicts C12's "**One** evidence-package
  commit" and MB-4's ordering. The MB-5 contradiction moves into MB-4.
- Route (b): keep A17 as the anchor home → the anchor is post-build, so the anti-laundering claim at
  `:362`/`:470–471` stays false. MB-5 appears fixed and is not.

Neither route is owned by a single lane; S-2 is the gap.

### 4.3 Seam 2 — lifecycle ↔ authority (the strongest seam)

**Concrete sentences where a G2 fix falsifies a G3 claim.**

> §5.7b `:496–499`: "**Therefore, under OD-1(a), generation B MUST carry a baseline-relative pass
> condition:** > **B1.** `sha256(A3) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
> Failure ⇒ `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`"

> §5.7 `:465–467`: "**Tier 0 procedure.** Copy A1 and A2 into an ephemeral scratch directory; set
> `STAGE_B_DISCOVERY` and `STAGE_B_ENTITLEMENTS` to the **scratch copies**; run the build there. The
> tracked A1/A2 are read-only inputs to this step and are never the script's write targets."

> NB-8 as the closeout frames it: "§5.7 names only `STAGE_B_DISCOVERY`/`STAGE_B_ENTITLEMENTS`, so the
> build still re-signs and replaces the pre-existing bundle under `$BUILD_ROOT` (fail-closed; disclosed
> via R10/OD-9)."

**Measured mechanism (read from source, read-only):**

```
scripts/stage-b-build-app.sh:  ROOT="$(cd "$(dirname "$0")/.." && pwd)"
                              BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"
                              APP="$BUILD_ROOT/StageBSandboxRunner.app"
                          :11  discover-host.py --output "$DISCOVERY" --worktree "$ROOT" --output-root "${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}"
                          :12  render-entitlements.py --discovery "$DISCOVERY" --output "$ENTITLEMENTS" --output-root "${STAGE_B_OUTPUT_ROOT:-$BUILD_ROOT/output}"
                          :19  codesign --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" ... "$APP"
scripts/stage-b-discover-host.py:125  roots.worktree = <--worktree>; roots.worktree_src = <--worktree>/src ; roots.output = <--output-root>
scripts/stage-b-render-entitlements.py:20  read-only = sorted(set(roots.worktree, roots.worktree_src, tool_dependency_roots…)); read-write = output_root
```

FC3 measured the baseline extraction's four read-only entries as the **canonical worktree path,
`<canonical>/src`, `/opt/homebrew/Cellar/mpg123/1.33.7/lib/`, `/opt/homebrew/Cellar/zstd/1.5.7_1/lib/`**
and the read-write entry as **`<canonical>/.stage-b-build/output/`** (FC3 M5). Therefore:

| Action taken to protect the pre-existing bundle (the obvious NB-8 fix) | Effect on B1 (`sha256(A3) == c6e5d058…`) |
|---|---|
| `STAGE_B_BUILD_ROOT=<scratch>` only | `STAGE_B_OUTPUT_ROOT` defaults to `<scratch>/output` → the read-write entry differs → **B1 fails** |
| `STAGE_B_BUILD_ROOT=<scratch>` **and** `STAGE_B_OUTPUT_ROOT=<canonical>/.stage-b-build/output` **and** the build invoked from the canonical script copy | all four read-only entries and the read-write entry can match → B1 satisfiable, pre-existing bundle preserved |
| invoke the build script from a scratch copy of the repository | `ROOT=<scratch>` → `roots.worktree` and `roots.worktree_src` differ → **B1 fails** |

The design states **none** of these preconditions, and §5.7's instruction to "run the build there"
(inside the ephemeral scratch directory) is compatible with both the preserving and the destroying
reading. So the two lanes act at cross purposes: R-B can satisfy NB-8 while making R-C's retained
predicate unsatisfiable, and R-C can satisfy B1 while forcing the destructive re-sign that NB-8 exists
to prevent. The minimum resolution is one sentence naming `STAGE_B_BUILD_ROOT`, `STAGE_B_OUTPUT_ROOT`
and the canonical-script-copy requirement — §7 of this memo. This is also why NB-8's "fail-closed"
framing is **overstated** (§5, W-1): the failure direction protects the *claim*, not the *evidence
object*.

**Second seam-2 item — A14's scope is contradictory (new, RD-2).**

> §5.2 C4 `:327`: "Freeze `MANIFEST.sha256` over all captured **inputs**"
> §5.3 A14 `:362`: "`MANIFEST.sha256` | **every artifact's** digest, verifiable with `shasum -c`. Its
> **own** digest is anchored in the run ledger **before** the build step"
> C7a `:476`: "`sha256(A1)`, `sha256(A2)`, `sha256(A14)` and `sha256(A15)` are each **unchanged** from
> their pre-build anchors"

If A14 covers "every artifact", it must include A3 (C9 — after the build), A10 (C9b), A11 (C10), A12
(C11), A13 (post-build app digest) and A16 (the B1 result), which cannot exist before the build — so
`sha256(A14)` cannot have a pre-build anchored value. If A14 is the input manifest (C4), then §5.3's
"every artifact's digest" is false and A3/A10–A13/A16 have **no manifest home at all**. Either reading
breaks a normative sentence. This is adjacent to MB-5 but distinct from it: MB-5 is about the anchor's
*immutability mechanism*; RD-2 is about the anchored object's *existence and scope*.

### 4.4 Seam 3 — authority ↔ provenance

**Concrete sentences where a G3 fix falsifies a G1 claim.**

> `:178–182`: "**Plan revisions 1–3** explicitly qualified the baseline row with
> `(.stage-b-build/StageBSandboxRunner.entitlements)` … **Revision 9 dropped that qualifier** … This is
> tracked evidence that the baseline was understood as the *extracted inventory artifact*, not as a
> fresh renderer output."

> `:506–509`: "`OD-1(a)` is the reading the repository evidence supports (the plan's own revisions 2–3
> named the extraction file path, and no `plistlib` output can ever produce that digest). On that
> reading the correct action is to **keep** the baseline check, not to supersede it."

> OD-3 `:697`, `:713–715`, `:724–726`: "**Recommend: YES / M1.**" … "**M1** … an **owner ruling**
> superseding Step D clause 1 for generation B" … "because B1 *retains* the historical baseline as a
> pass condition under OD-1(a), authorizing generation B does **not** relax Step D clause 1 — it applies
> it."

If R-C makes OD-3/M1 explicitly conditional on OD-1(a) while R-A only repairs the revision *range* at
`:178` (correcting "1–3" to "2–3", and "revision 9" to "revision 4") without also citing the
revision-2/3 **"Signed-bundle entitlement extraction sha256 … `c6e5d058…`"** row that actually
corroborates OD-1(a), then the owner's decision instrument still rests on a passage its own §13 E-5
contradicts and still omits the best available evidence. MB-3's identity is therefore not "a citation
fix"; it is a precondition for MB-6 being decidable. Verified row text:

```
git cat-file -p 511fa90:<plan> | sed -n '33,34p'
| Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`) | `c6e5d058…` |
| Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`) | `c6e5d058…` (identical to the rendered policy) |
```

**Third seam item — the OD-1-conditionality of the whole design (new observation).** MB-6 and MB-7 are
both OD-1-conditional: §5.7b is "normative **under OD-1(a)**" (`:489`), and §5.5's "only … a field
explicitly named for non-satisfaction" (`:412–413`) is only satisfiable in the OD-1(b) world because in
the OD-1(a) world the baseline digest is a legitimate **satisfaction** target. So two normative
sections of a design submitted as `READY_FOR_OWNER_APPROVAL` (`:14`) cannot both be fixed without
presupposing an undecided owner decision. §10 claims its decisions are "**exact**, minimal,
non-bundled" (`:666`); the MB-6/MB-7 pair makes the *design's normative content* OD-1-dependent. Any
correction must say so explicitly rather than pick a branch silently.

### 4.5 Repairs that MOVE the contradiction instead of removing it

| # | Literal repair | Where the contradiction moves |
|---|---|---|
| i | Delete §5.7 `:479`'s `git status --porcelain` row (MB-4's natural fix) | §5.1 `:315–316` ("**no evidence digest may cite an artifact whose only home is untracked scratch state**" — §5.1 is called "the whole design" at `:318`) loses its **only** working check: §5.2 C12 `:338` lists only `EVIDENCE_PACKAGE_*`; §8 `:641` is a one-line gloss with no condition; §5.2 `:340–341`'s checklist then becomes false in a new way (**RD-4**) |
| ii | Require a pre-build commit of the MB-5 anchor | Contradicts C12's "**One** evidence-package commit" (`:338`); contradiction moves into MB-4. If instead A17 is used, the anchor remains post-build and MB-5 is unfixed-but-labelled-fixed |
| iii | Delete `:713`'s "**superseding** Step D clause 1" wording (MB-6's narrowest fix) | §7 Tier 2 `:599` still reads unconditionally: "Authority amendment **re-anchoring Step D clause 1 for generation B** (and, only under OD-1 option (b), a narrow C² revision)". The supersession authority survives in Tier 2 |
| iv | Add "or in A16" to §5.5 `:412–413` (MB-7's natural fix) | §5.5 is titled "Generation separation (**machine-enforced**)" (`:406`); an unscoped exception removes its separation content and makes the machine-enforcement claim unsupported. The exception must be scoped to the OD-1(a) reading **and** name A16's field semantics |
| v | Relocate `STAGE_B_BUILD_ROOT` to protect the pre-existing bundle (NB-8's natural fix) | Falsifies B1 (MB-6) — §4.3. The two fixes are mutually exclusive as currently specified |
| vi | Delete the false clause from `COORDINATOR_STATE.md:58` (MB-1's natural fix) | Breaks the history-preservation property that `COORDINATOR_STATE.md:59` attests and FC4 §7 mechanically verified (41 pre-existing non-empty lines at `425d4b10`, 0 missing, insertions only). Repair must be a forward annotation, not a deletion |
| vii | Point `COORDINATOR_STATE.md:58` or the design header at a *new* anchor location without writing the anchor there | Repeats MB-1 exactly. The canonical worktree's in-flight design header does this today (§2 scope boundary) |

---

## 5. Next-certification blocker predictions

### 5.1 Promotions from NB-1…NB-15 (strict: each names the certification question and the exact evidence)

| ID | Certification question it would fail | Exact evidence | Verdict |
|---|---|---|---|
| **PB-1 (from NB-1)** | "Does the remediated design comply with its own §5.1 normative rule, which §5.1 `:318` calls *the whole design*?" | §1 `:61` rests a test-evidence figure on a file that exists only as untracked scratch: `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:40` `DEFAULT_RUN_CONFIG = ROOT / ".stage-b-build" / "stage-b-v2-run-config.json"`. Observed: `git ls-files .stage-b-build` → **0**; `.gitignore` contains only `models/` (`:24`) and `output/` (`:30`), so the path is untracked and **not** gitignored; the file is present in the canonical worktree (1139 bytes, `Sep 14 01:27`) and **absent** in a lane worktree (`ls .stage-b-build` → No such file or directory). FC2 §3.9 and FC4 §9 B5 independently measured `2 failed, 1026 passed, 2 deselected` from a clean tree. A remediation whose entire subject is untracked-scratch reliance cannot certify with this undisclosed self-violation | **PROMOTE** |
| **PB-2 (from NB-3)** | "Does the two-way §5.2↔§8 correspondence that §5.2 `:340–341` asserts **and directs a certifier to check** hold?" | `:340–341` is self-labelled "a checklist item for any future certifier". It is false at base at `:631` (B1 is neither a §5.2 step nor a §5.3 artifact), `:640` (`GENERATION_NAMESPACE_REUSE` absent from C11's row `:337`), `:641` (`EVIDENCE_NOT_RETAINED` bound to C12 while §5.7 `:479` binds it to C7a, and §5.2's C12 row `:338` does not list it), `:643`/`:644` (declared not step-bound). Because MB-4/5/6 all require rewriting §8 bindings, the checklist will be applied to the *new* table | **PROMOTE** |
| **PB-3 (from NB-5 + FC3 N-5)** | "Which step creates A16, and which check consumes it — i.e. can a certifier verify the artifact that carries the B1/supersession record?" | A16 occurs only at `:364`, `:514`, `:644`, `:712`; §5.2's C1–C12 table `:324–338` never creates it; no §8 code fires on a missing/incorrect A16; §5.5 `:414–415` says binding is enforced "by the §27-rule-4 bindings" and enumerates none. After MB-7's fix makes A16 normative, "no admissible content specification" (MB-7) becomes "no admissible **verification** specification". Also: **A13 has no creating step at all** (`:361`, `:661`, `:768` only) | **PROMOTE** |
| NB-15 | "Is the global project handoff current?" | True, but the surface (`docs/project/01_CURRENT_STATE_AND_HANDOFF.md`) is not a Gate-0 controller surface, is not owned by any lane in this remediation's registry, and editing it is out of the authorized write set. Fixing it here would widen scope | **KEEP DISCLOSED ONLY** |
| FC1-NB-7 ("mis-stated scope" phrasing) | — | The substance is honest (the token is retained at `:922`, and `:189–194` refuses to convert the finding into a pass). Rewriting the characterization invites re-litigating the historical token | **KEEP DISCLOSED ONLY** |
| FC2-N13 / A13 self-violation | — | Already disclosed at R10 `:661` and routed to OD-9 `:761–775`; closing it requires OD-9, i.e. an owner decision, not a documentation edit | **KEEP DISCLOSED ONLY** |

### 5.2 New findings that are already blocker-grade and appear in NO closeout ID (this lane's unique set)

| ID | Finding | Exact evidence | Why it cannot remain a comment |
|---|---|---|---|
| **RD-1** | **B1's satisfiability preconditions are undisclosed and the most obvious Tier-0 fix makes B1 unsatisfiable** | §5.7b `:498`; §5.7 `:465–467`; `stage-b-build-app.sh:3,:4,:9,:11`; renderer `:20`; FC3 M5 baseline entries. Full arithmetic in §4.3 | Same defect class as MB-4: a normative condition a correct run can fail for an undisclosed environmental reason, making the sole anti-widening predicate unexecutable. It also appears in no lane's scope |
| **RD-2** | **A14's scope is contradictory: "all captured inputs" (C4 `:327`) vs "every artifact's digest" (A14 `:362`) vs a pre-build anchor (C7a `:476`)** | `:327`, `:362`, `:476`; §5.4 step 1 `:371–372`; §5.7 `:470` | Either A14 cannot be anchored pre-build, or post-build artifacts have no manifest home. MB-5 assumes one of the two readings without stating it |
| **RD-3** | **Three "C" numbering vocabularies collide; the design disambiguates two of the three** | (i) design §5.2 capture steps `C1–C12`/`C7a`/`C9a`/`C9b` at `:324–338`; (ii) C² v3 ordered-walk predicates `C1–C16` (spec §7 `:229–245`, where **`C7` = "No proxy contamination or fallback route"**); (iii) target-safety ruleset ids `C01–C08` (`C07_entitlement_inventory`, at `:679`). The design disambiguates (ii) vs (iii) at `:565–566` and `:727–734` but never says its own `C7` ≠ the walk's `C7` | OD-3's grant boundary at `:721–722` excludes "the **v3 ordered-walk predicates (`C1`–`C16`)**". Whether §5.2's capture steps fall inside that exclusion is a **grant-boundary** ambiguity — the exact class that gated generations 1 and 2 |
| **RD-4** | **§5.1 has no enforced check once MB-4 is repaired literally** | §5.1 `:315–316`; §5.2 C12 `:338` (only three `EVIDENCE_PACKAGE_*` codes); §8 `:641` (gloss, no condition) | The design calls §5.1 "the whole design" (`:318`); a repair that removes the only check without giving `EVIDENCE_NOT_RETAINED` a new working meaning leaves the central normative rule unenforced |
| **RD-5** | **The remediated design exists only as an uncommitted working-tree edit; its self-claimed anchor is not yet written** | §2 scope boundary: canonical ` M <design>`; HEAD blob `de0e1eba…` (932 lines) vs working tree `52daae50…` (1064 lines); `…-design-remediation/ledger.md` untracked; no closeout | Process/anchor blocker: no certifier can bind to an uncommitted revision, and the header's claimed anchor is currently in the MB-1 shape |
| **RD-6** | **The design's own §15 `PASS`-accounting sentence is an inaccurate enumeration** | `:925–926`: "**No `PASS` is claimed anywhere in this document.** The only `PASS` strings are quotations of the workspace verifier's secret-scan line and the negative statement 'No claim here is a PASS'." Measured: 9 `PASS` occurrences on 7 lines — `:40`(1), `:62`(1), `:876`(1), `:877`(2), `:923`(1), `:925`(2), `:926`(1). `:876` quotes the ledger's "PASS (15/15)" and `:923` reads "no Stage-B `PASS`"; neither is the secret-scan line nor the "No claim here is a PASS" statement. `:925` itself contains two | §15 is the formal Standing section and the sentence is offered as proof that no `PASS` is claimed; it is falsified by its own file. Fix is one sentence (no architecture) |

**Disposition recommendation for RD-1…RD-6:** RD-1, RD-2, RD-4, RD-5 are `FIX_NOW` (they are
prerequisites for the MB fixes to be certifiable). RD-3 is `FIX_NOW` (naming, not semantics). RD-6 is
`FIX_NOW` (one sentence). None requires new architecture, a spec revision, a runtime change, or a
frozen-document rewrite.

---

## 6. NB triage table (dispositions) with framing corrections

| ID | Disposition | One-line justification |
|---|---|---|
| NB-1 | **FIX_NOW** | Disclose §1 `:61`'s untracked-scratch dependency **as a self-violation of §5.1**, not merely as environment dependence (predicted blocker PB-1) |
| NB-2 | **FIX_NOW** | One-line correction at `:106–108`; E-2 `:871` already has the correct text |
| NB-3 | **FIX_NOW** | `:340–341` is the design's own certifier checklist and is false; it must also absorb the MB-4 rebinding (predicted blocker PB-2) |
| NB-4 | **FIX_NOW** | Change "a mutated `python_dependency_roots` entry" to "an **added** entry"; also remove/qualify the "measured, not assumed" heading for that row |
| NB-5 | **FIX_NOW** | Extend the list (A6/A7/A10/A11/A13 have no creating step; A13 none at all) **and** add the consuming-predicate gap (predicted blocker PB-3) |
| NB-6 | **FIX_NOW** | §5.2 `:331`'s temporal clause "the entitlements file **about to be signed**" is wrong (the check is post-sign, `:481`); the other four "pre-sign" uses are relation-names and should be reworded consistently |
| NB-7 | **FIX_NOW** | Add the Tier-0 "not fireable" caveat to `:634` and state that §5.6 bounds the key set only (value-level scope is caught only by B1 under OD-1(a)) |
| NB-8 | **FIX_NOW** + **framing correction** | Name all four env vars; and correct the closeout's "(fail-closed; disclosed via R10/OD-9)" — R10/OD-9 disclose the bundle's missing *durable home*, not the Tier-0 procedure *destroying the only baseline-derivable bundle* (see W-1) |
| NB-9 | **FIX_NOW** | One-token citation fix at `:55` (`:13` → `:22`), same class as the design's own E-4 |
| NB-10 | **FIX_NOW** | Record the E-11 correction **at** `:245` rather than only in §13 |
| NB-11 | **FIX_NOW (split)** | Two distinct findings (plan `:11` is the Spec line; spec §28 does not state literal byte invariance) compressed into one NB |
| NB-12 | **FIX_NOW (split)** | Two distinct findings (E-10's promise undischarged in §15 `:919`; `COORDINATOR_STATE.md:29` unqualified) compressed into one NB |
| NB-13 | **FIX_NOW** | Rename one of the two identical "What explicitly does NOT happen" headings (`:516`, `:532`) |
| NB-14 | **FIX_NOW** | Cheapest completeness fix: add an explicit disposition for D-4 ("PARKED — the requirement still stands in Global Constraint 2 and the frozen plan is not rewritten") |
| NB-15 | **PARK_WITH_REASON** | Different surface, out of the authorized write set, no lane owns it; record as a standing owner-handoff obligation |

### 6.1 Comments the closeout omits from its "union, deduplicated" (rows O-1…O-8)

| ID | Source comment | Disposition | One-line justification |
|---|---|---|---|
| O-1 | FC2 N-6 — §5.4 step 5 still says "**Require**" (`:382`) while §14 G-5 `:899` claims it was re-labelled a confirmation | **FIX_NOW** | One word; and it is a *false* "FIXED" claim in §14, the same class as MB-5's asserted-not-delivered property |
| O-2 | FC3 N-5 — A16's "load-bearing" status has no consuming predicate; no §27-rule-4 binding is enumerated; no failure code fires | **FIX_NOW** | Prerequisite for MB-7 to be verifiable (predicted blocker PB-3) |
| O-3 | FC3 N-4 — B1's satisfiability preconditions (canonical worktree path, `STAGE_B_BUILD_ROOT`, `STAGE_B_OUTPUT_ROOT`) are undisclosed | **FIX_NOW** | **Strongest predicted blocker** (RD-1); it is also the seam that makes NB-8's fix and MB-6's fix mutually exclusive |
| O-4 | FC2 §3.3 + §3.7 — the renderer reads `discovery["roots"]["output"]` when `--output-root` is omitted (`stage-b-render-entitlements.py:24`), so `roots.output` is a consumed input on step 4's path; A5 does not record it and it is in neither step-6 control list | **FIX_NOW** | A5 is defined as "the **effective input projection** actually consumed" (`:353`); omitting a consumed input makes A5's own definition false |
| O-5 | FC1 NB-5 — OD-4's recommendation presupposes OD-1(a) but OD-4 is presented as a standalone A/B (`:777–783`) | **FIX_NOW** | §10's "non-bundled" claim (`:666`) is undermined by an unstated decision dependency; one clause fixes it |
| O-6 | FC1 NB-8 — R3 check-10 observations that (i) A14 is authored by the same producer that authors A2 and (ii) A11 records the §5.4 non-vacuity controls by producer self-attestation remain undisclosed in §6/§9 | **FIX_NOW (disclosure)** | One residual-risk row; it is adjacent to MB-5's anchor guarantee and does not add architecture. Leaving it out of §6/§9 while §9 R9/R10/R11 disclose weaker items is a disclosure asymmetry |
| O-7 | FC1 NB-7 — "the *scope* of `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` is **mis-stated**" (`:168–174`) | **DISCLOSE_ONLY** | The token is accurate about the render input; what was mis-stated is the ledger's interpretation of which artifact the digest came from. Rewriting risks re-litigating a historical token |
| O-8 | FC3 N-6 — OD-6's "Tier 0 first" recommendation does not name the consequence that accepted security-blocking finding D-2 remains open | **FIX_NOW** | Decision completeness: the owner should see that Tier 0 leaves `C07` caller-supplied and the §5.6 allowlist unimplemented |

### 6.2 Where the closeout's own framing is wrong or overstated

| # | Framing | Correction |
|---|---|---|
| W-1 | NB-8's parenthetical "(fail-closed; disclosed via R10/OD-9)" | **Overstated disclosure.** R10 `:661` and OD-9 `:761–775` disclose that the bundle has no durable *home*; they do not disclose that the Tier-0 procedure as written re-signs and replaces the only bundle from which `c6e5d058…` is derivable, *before* the C7a post-check can fail. The failure direction protects the *claim*, not the *evidence object* — the same destruction class as the original blocker |
| W-2 | MB-3's "revisions 2–3 (`511fa90:33`, `d1945ba:34`) carry **two** rows" | **Compressed citation.** Rev 2's two rows are at `:33–34`; rev 3's two rows are at `:34–35`. `d1945ba:34` names only the first of the pair. Substantively accurate; state both ranges |
| W-3 | "Non-blocking comments (union, deduplicated)" | **Overstated.** At least six lane comments are in neither the MB set nor the NB set (O-1…O-6), and O-7/O-8 are also unmatched. The lane partition covers NB-1…NB-15 exactly, so these fall between lanes |
| W-4 | NB-5's artifact list | **Under-inclusive** (add A6/A7/A10/A11, and A13 which has no creating step at all) and silent on the consuming-predicate gap |
| W-5 | NB-6's "still say 'pre-sign'" | **Under-inclusive**: 5 occurrences (`:331`, `:400`, `:597`, `:605`, `:895`), not 2; and only `:331`'s "about to be signed" is temporally false |
| W-6 | NB-1's "should be disclosed" | **Understated**: it is a violation of the design's own central rule, so disclose it as a self-violation with the tracked/untracked evidence, not as an environment quirk |
| W-7 | NB-10's "§3 finding 13 … is corrected only by E-11 `:880` (5 bullets)" | Accurate but incomplete: `:245` itself is never reconciled, so a reader of §3 alone still sees "9 clauses" |
| W-8 | "OD-1…OD-9 present and non-contradictory | **Present: PASS. Non-contradictory: FAIL**" | Correct. Note the failure is wider than OD-3/M1: §5.5/§5.7b/§5.7 are OD-1-conditional, so the **design's own normative content** is decision-dependent (§4.4) |

No NB recommendation above proposes adding architecture. Each is a correction, a disclosure, or a
terminology/disposition fix; none requires runtime code, a spec revision, a frozen-plan edit, or a
Gate promotion.

---

## 7. Mechanical consistency results (commands and observed counts)

All commands run with `workdir` = the lane worktree; `D` =
`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`.

### 7.1 `supersede` / `superseding` / `re-anchor` / `apply` / `retain`

```
grep -o -i -w supersede   $D | wc -l   → 6
grep -o -i -w superseding $D | wc -l   → 2
grep -o -i -w superseded  $D | wc -l   → 3
grep -o -i -w supersession $D | wc -l  → 3
grep -o -i -- re-anchor   $D | wc -l   → 2
grep -o -i -- re-anchoring $D | wc -l  → 2
grep -o -i -w retain      $D | wc -l   → 4
grep -o -i -w retains     $D | wc -l   → 1
grep -o -i -w retained    $D | wc -l   → 15
grep -o -i -w retention   $D | wc -l   → 3
grep -o -i -w keep        $D | wc -l   → 1
grep -o -i -w apply       $D | wc -l   → 0
grep -o -i -w applies     $D | wc -l   → 3
grep -o -i -w applied     $D | wc -l   → 3
grep -n -i -E '\bapply|\bapplies|\bapplied' $D → :64, :364, :644, :725, :866, :916
grep -n -i -E 're-anchor' $D → :599, :678
```

**Observed inconsistencies with the corrected rule (OD-1(a) retains/applies B1; only OD-1(b)
supersedes):**

| Line | Text (abridged) | Consistent? |
|---|---|---|
| `:65` | "owner-recorded rulings supersede earlier handoff prose" | unrelated (prose precedence) |
| `:258` | "**PARTIALLY SUPERSEDED**" — a finding status | unrelated |
| `:508` | "the correct action is to **keep** the baseline check, not to supersede it. Superseding it is necessary only under `OD-1(b)`" | **consistent** |
| `:513` | "the superseded-baseline record must live in a **load-bearing** artifact" | consistent (name only) |
| `:711` | "Only under **OD-1(b)** is the baseline superseded as a pass condition" | **consistent** |
| **`:713`** | "**M1** … an **owner ruling** superseding Step D clause 1 for generation B" | **INCONSISTENT** — this is M1, which OD-3 recommends (`:697`) |
| `:724–725` | "because B1 *retains* the historical baseline … it applies it" | **consistent** (the corrected rule) |
| `:879` | "The narrative and commit history supersede the table" | unrelated |
| **`:599`** | "**Tier 2** \| Authority amendment **re-anchoring Step D clause 1 for generation B** (and, **only under OD-1 option (b)**, a narrow C² revision)" | **INCONSISTENT** — Tier 2's re-anchoring is stated unconditionally, i.e. required in both branches |
| `:678` | OD-1(b) "generation B needs an explicit re-anchoring" | consistent (conditional branch) |

The literal token **`apply` never occurs as a normative verb** for B1: the corrected rule is expressed
only as "retains" (`:724`), "applies it" (`:725`) and "the OD-1 reading applied" (`:364`). So the design
does not contain the corrected formulation in a form a certifier can grep for; two of the six
`supersede`-family normative uses contradict it.

### 7.2 `pre-sign` / `post-build` / `post-sign`

```
grep -n -i -E 'pre-sign|presign' $D → :331, :400, :597, :605, :895   (5)
grep -n -i -E 'post-build'       $D → :362, :471, :472               (3)
grep -n -i -E 'post-sign'        $D → (none)                          (0)
grep -c -i 'after signing'       $D → :481                            (1)
```

**Actual sequence, measured from source:** `stage-b-build-app.sh:11–:12` re-runs discovery and
re-renders into `$ENTITLEMENTS`, then `:19` signs that same path, in one invocation (`:2` is
`set -euo pipefail` only). The design's verification table is at `:472` and is followed by
"**After signing:**" (`:481`). Therefore the enforcement point is **post-sign**, and:

| Line | Text | Verdict |
|---|---|---|
| `:331` | "**Pre-sign binding** … Require the entitlements file **about to be signed** to be byte-identical to A2" | **temporally false** ("about to be signed" happens before the check) |
| `:400` | "the pre-sign byte binding of §5.7 must hold" | relation-name; defensible but ambiguous |
| `:597` | Tier 0 "**C7a pre-sign byte binding**" | relation-name; defensible |
| `:605` | "with a procedural no-overwrite discipline and a **pre-sign byte binding**" | relation-name; defensible |
| `:895` | §14 G-1 row "new normative **C7a pre-sign byte binding**" | relation-name inside a `FIXED` row; should match the enforcement point |

### 7.3 Literal `MB-` / `NB-` references

```
grep -c -E 'MB-[0-9]|NB-[0-9]' $D  → 0     (confirmed: the design contains none)
git grep -c -E 'MB-[0-9]|NB-[0-9]' -- docs
  docs/agent-runs/run-20260920-…-final-certification/closeout.md                     → 28
  docs/agent-runs/run-20260920-…-final-certification/lanes/FC1-authority-spec-conformance.md → 16
  docs/agent-runs/run-20260920-…-final-certification/ledger.md                      → 12
```

**Confirmed as required.** Two consequences the remediation must respect: (a) the closeout is the
**only** definitional home of MB-1…MB-7 / NB-1…NB-15, so any remediation record citing those IDs must
cite the closeout; (b) the lane-local numbering **collides** — FC1 uses `NB-1…NB-9`, FC2 uses
`N-1…N-13`, FC3 uses `N-1…N-7`, and the closeout renumbers all of them into `NB-1…NB-15`. For example
FC1's "NB-4" (OD-3 in OD-1(b) form) is *not* closeout's NB-4 (the `python_dependency_roots` no-op), and
FC2's "N-6" is *not* closeout's NB-6. A remediation lane reading a lane memo and the closeout together
can fix the wrong item; use closeout IDs only.

### 7.4 `A1`…`A17` — creating step, owner, consuming check

```
for n in 1..17: grep -o -E "(^|[^A-Za-z0-9])A$n([^0-9]|$)" $D | wc -l
A1=13  A2=24  A3=8  A4=1  A5=5  A6=2  A7=4  A8=1  A9=3  A10=1  A11=1
A12=1  A13=3  A14=5  A15=8  A16=4  A17=1
```

| Artifact | Creating step named in §5.2? | Consuming check | Owner named? |
|---|---|---|---|
| A1 `:349` | **yes** — C2 `:325` | C7a row 1 `:476`, row 3 `:478`; §5.4 steps 3/5 `:374`, `:382` | NOT_OBSERVED |
| A2 `:350` | **yes** — C6 `:329` | C7a row 1 `:476`, row 2 `:477`; §5.4 steps 3/4/5; §5.7 `:481` | NOT_OBSERVED |
| A3 `:351` | **yes** — C9 `:333` | B1 `:498`; §5.7 `:481–483` | NOT_OBSERVED |
| A4 `:352` | **no** | none (referenced only by §5.5 `:410` and OD-4) | NOT_OBSERVED |
| A5 `:353` | **no** | none (referenced at `:530`, `:656`, `:893`, `:900`) | NOT_OBSERVED |
| A6 `:354` | **no** (C8 `:332` says "record environment provenance", does not name A6) | none | NOT_OBSERVED |
| A7 `:355` | **no** (C1 `:324` says "freeze … tool-source identities") | anchored `:365`/`:469` but **not post-checked** (`:476` = A1/A2/A14/A15) | NOT_OBSERVED |
| A8 `:356` | **no** | none | NOT_OBSERVED |
| A9 `:357` | **no** | `SIGNING_IDENTITY_DRIFT` bound "C9, A9" `:635` | NOT_OBSERVED |
| A10 `:358` | **no** (C9b `:335` says "regenerate the … artifact") | none | NOT_OBSERVED |
| A11 `:359` | **no** | none | NOT_OBSERVED |
| A12 `:360` | implicit — C11 `:337` "Write the generation record" | §5.5 `:414` declares it non-load-bearing | NOT_OBSERVED |
| A13 `:361` | **no** (`:361`, `:661`, `:768` only) | none | NOT_OBSERVED |
| A14 `:362` | **yes** — C4 `:327` | C7a row 1 `:476`; §5.4 step 1 `:371` | NOT_OBSERVED |
| A15 `:363` | **no** (§5.6 `:419–420` says "Generation B declares … A15") | C7a row 1 `:476`; C9 `:333` | NOT_OBSERVED |
| A16 `:364` | **no** | none (no §8 code, no enumerated §27-rule-4 binding) | NOT_OBSERVED |
| A17 `:365` | **no** | none | NOT_OBSERVED |

**Result:** only A1/A2/A3/A12/A14 have a §5.2 creating step; only A1/A2/A3/A9/A14/A15 have a consuming
check; **no artifact has a named owner**. NB-5's list omits A6/A7/A10/A11/A13 — and A13 has no creating
step at all.

### 7.5 `EVIDENCE_NOT_RETAINED` occurrences and bound stage

```
grep -n 'EVIDENCE_NOT_RETAINED' $D   →  2 occurrences
:479   | `git status --porcelain` over the tracked evidence paths is empty | `EVIDENCE_NOT_RETAINED` |     ← §5.7 C7a
:641   | `EVIDENCE_NOT_RETAINED` | C12 | stop; an evidence digest cites scratch state |                ← §8
grep -c 'EVIDENCE_NOT_RETAINED' $D   →  2
```

§5.2's C12 row (`:338`) lists `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`,
`EVIDENCE_PACKAGE_PARENT_MISMATCH`, `EVIDENCE_PACKAGE_IS_THE_CANDIDATE` — **not**
`EVIDENCE_NOT_RETAINED`. So the code is bound to **C7a** by §5.7 and to **C12** by §8, and absent from
§5.2's C7a and C12 rows. For comparison, `FROZEN_EVIDENCE_MUTATED_BY_BUILD` occurs twice
(`:476`, `:630`) and is **consistently** bound to C7a.

### 7.6 `C07` vs `C1`–`C16` (and the third vocabulary)

```
grep -n -E 'C07' $D → :203, :206, :240, :542, :549, :556, :582, :587, :679, :681, :742      (target-safety check id)
grep -n -E 'C1\b|C16|C1`–`C16' $D → :565 ("the v3 ordered-walk predicates (`C1`–`C16`)"), :722
grep -n -E '^\| C[0-9]+a? \|' $D → :324–:338  (design §5.2 capture steps C1, C2, C3, C4, C5, C6, C7, C7a, C8, C9, C9a, C9b, C10, C11, C12)
sed -n '236p' <spec> → | C7 | No proxy contamination or fallback route is configured or reachable | OBSERVATION |
```

**Result: three vocabularies, not two.** (i) the design's §5.2 capture steps; (ii) the C² v3 ordered
walk's predicates `C1`–`C16`; (iii) the target-safety ruleset's `C01`–`C08`. The design explicitly
separates (ii) from (iii) at `:565–566` and OD-3 `:727–734`, but **never** separates (i) from (ii).
Direct collision: design §5.2 `C7` = "Verify the render digest against the manifest" (`:330`) while
spec §7 `C7` = "No proxy contamination or fallback route" (`:236`). Since OD-3's grant boundary
(`:721–722`) is phrased as "the **v3 ordered-walk predicates (`C1`–`C16`)**", the design's own
C-numbered steps sit inside a grant-boundary phrase that was never disambiguated from them (RD-3).

### 7.7 `PASS`-like claims

```
grep -o 'PASS' $D | wc -l   → 9
per-line: :40=1  :62=1  :876=1  :877=2  :923=1  :925=2  :926=1
sed -n '925,926p' $D → "**No `PASS` is claimed anywhere in this document.** The only `PASS` strings are
quotations of the workspace verifier's secret-scan line and the negative statement 'No claim here is a PASS'."
```

The claim "No `PASS` is claimed anywhere" is **true in substance**: every `PASS` is either a quotation
of the workspace verifier line (`:62`), the ledger's historical `PASS (15/15)` string explicitly
labelled false (`:876`), a negation (`:40`, `:877`, `:923`, `:925`, `:926`), or the self-referential
sentence itself. But the *enumeration* in `:925–926` is **incomplete** — it names two categories while
`:876`, `:923` and `:925` are neither (RD-6). No place in the design asserts a Stage-B or Gate-0 `PASS`;
`§15 :923` and `§1 :56–:59` correctly state `NEEDS_WORK` / `NOT_OBSERVED` / no promotion, and the four
independent certification lanes agree on that (§closeout "What the wave confirmed as sound").

### 7.8 Reproducibility of the two decisive mechanical claims

```
# MB-4 mechanism, throwaway repo under /tmp (no repository write):
git status --porcelain -- docs/gate0/runs/genB   → "?? docs/gate0/runs/genB/"      (untracked new evidence dir)
git add docs/gate0/runs/genB/A1.json
git status --porcelain -- docs/gate0/runs/genB   → "A  docs/gate0/runs/genB/A1.json"
git commit -qm init
git status --porcelain -- docs/gate0/runs/genB   → (empty)

# NB-1 environment dependency:
git ls-files .stage-b-build          → 0 files
grep -n -E 'stage-b-build|models/|output/' .gitignore → :24 models/ , :30 output/   (no stage-b-build entry)
ls <canonical>/.stage-b-build/stage-b-v2-run-config.json → present (1139 bytes, Sep 14 01:27)
ls .stage-b-build                    → No such file or directory   (lane worktree)
sed -n '40p' tests/gate0/integration/test_macos_stage_b_v2_sandbox.py
  → DEFAULT_RUN_CONFIG = ROOT / ".stage-b-build" / "stage-b-v2-run-config.json"
```

---

## 8. `NOT_OBSERVED` register

- Whether the in-flight uncommitted remediated design (`52daae50…`, 1064 lines) resolves any MB or NB:
  **NOT_OBSERVED by design** — it is not the frozen object of this lane, and it was still mutating
  (mtime 01:04:34) while this lane read the frozen base.
- Independent re-measurement of `codesign -d --entitlements :-` = `c6e5d058…` in **this** lane:
  **NOT_OBSERVED** — the bundle is untracked scratch and is absent from a fresh lane worktree. I did not
  invoke `codesign`; the value is accepted from FC2 §3.1, FC3 M1 and the parent, and is not load-bearing
  for any finding in this memo (my findings rest on text, blobs and the build/render source).
- The full-form render `6de6d8dc…` with 8 read-only entries: **NOT_OBSERVED** here; accepted from
  `parent-verification.md:119–120,:182–184` and FC2 E-1.
- The exact derivation of every `roots.*` key beyond `worktree`/`worktree_src`/`output`: partially
  observed. `stage-b-discover-host.py:125` was read for those three; `tool_root()`/`dependency_roots()`
  internals were not re-read in this lane.
- Per-request reasoning budget actually spent: **NOT_OBSERVED** (only the child session descriptor
  triple is observable).
- Intended producer/owner per A1…A17: **NOT_OBSERVED** — the design names no artifact owner anywhere
  (grep for an owner column returns nothing).
- The exact count of "5 bullets + 1" annotated clauses in `COORDINATOR_STATE.md` (E-11): **NOT_OBSERVED**
  at bullet granularity; the "9 clauses" claim is certainly withdrawn in the same document.
- Whether any lane in this remediation run owns `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`:
  **NOT_OBSERVED** — the registry in the remediation run ledger §4 assigns no lane to it.
- Whether the owner will choose OD-1(a) or OD-1(b): **not decidable by this lane**; the design correctly
  defers it (`:670`).
- Whether `docs/gate0/runs/` will receive a `.gitignore` entry or be committed: **NOT_OBSERVED**; at base
  it is untracked and not ignored (FC3 M7, re-confirmed by the two 0-count `git ls-files` above).

---

## 9. Verdict and minimum correction set

### 9.1 Verdict

**`REVIEW_COMPLETE_WITH_REGRESSION_FINDINGS`.** All seven MBs and all fifteen NBs are real,
correctly located, and unaffected by line drift at base `9c3fea78` (the design blob and the state blob
are byte-identical to the certified base `7be6105d`, so every closeout `:N` reference is valid). The
closeout's three-group classification is **CONFIRMED as a primary assignment and CONTRADICTED as a
partition**. The closeout's NB list is **not** a complete union: at least six lane comments fall in
neither the MB set nor the NB set and in no remediation lane's scope (O-1…O-6, plus O-7/O-8). Four
findings **not present in the closeout at all** are already blocker-grade (RD-1, RD-2, RD-3, RD-4),
plus one process blocker (RD-5) and one accuracy defect (RD-6). Three literal repairs would move the
contradiction rather than remove it (§4.5), and one pair of mandated fixes (NB-8 and MB-6) is mutually
exclusive as currently specified (§4.3).

### 9.2 Minimum correction set REQUIRED for the remediated design to be certifiable

Ordered so that each item does not depend on a later one.

1. **MB-6 / MB-7 / OD-1 conditionality (RD-3 included).** Make OD-3's operative clause explicitly
   conditional ("under OD-1(a): B1 retained as a pass condition, recorded in A16; under OD-1(b):
   supersession is an owner-declared weakening, recorded in A16 with the V2 guard"), delete or re-scope
   M1's "superseding Step D clause 1" wording (`:713`), and make §7 Tier 2's re-anchoring conditional
   (`:599`). Then scope §5.5's "only … a field explicitly named for non-satisfaction" (`:412–413`) with
   an explicit exception for A16 under OD-1(a), and give A16 a stated field semantics.
2. **MB-1 / MB-2.** Repair forward, never by deletion: annotate `COORDINATOR_STATE.md:58` so it names a
   location that **does** contain the value (or states that no anchor is asserted), preserve the 41
   pre-existing non-empty lines, correct the design's header/§12/§14/§15 self-description to the
   generation-2-and-final-certification facts, and cite the `run-20260919` ledger path **and** the
   final-certification closeout path from the design. Do **not** edit `run-20260919/ledger.md:203`; add
   the correction to the new remediation record.
3. **MB-3.** Correct `:178–182` to "plan revisions 2–3", "revision 4 dropped the qualifier", and cite the
   revision-2/3 **"Signed-bundle entitlement extraction sha256 = `c6e5d058…`"** row. This is a
   precondition for MB-6 being decidable by the owner.
4. **RD-1 + NB-8 together (one edit).** Name `STAGE_B_BUILD_ROOT`, `STAGE_B_OUTPUT_ROOT` and the
   requirement that the build script be invoked from the canonical worktree, with
   `STAGE_B_OUTPUT_ROOT=<canonical>/.stage-b-build/output` — otherwise B1 is unsatisfiable and/or the
   pre-existing baseline bundle is destroyed. State the two consequences explicitly.
5. **MB-4 + RD-4 + NB-3 + NB-6 (one edit to §5.2/§5.7/§8).** Decide the `EVIDENCE_NOT_RETAINED`
   binding once (rebind to C12, or keep at C7a with a satisfiable condition), give it a **new working
   meaning** that actually enforces §5.1, add it to §5.2's C12 row, remove C7a's unsatisfiable porcelain
   row, correct the "about to be signed" wording, and re-qualify §5.2 `:340–341` to carry the
   V1/V2/B1/A16 carve-outs.
6. **MB-5 + RD-2 (one edit).** Disambiguate "the run ledger" (`:469`) into a named, committed location,
   state how that location is fixed before the build (and how that is compatible with C12's single
   evidence-package commit), resolve A14's scope (inputs-only vs full package) and then state the
   resulting obligation consistently in C4, A14, §5.4 step 1 and the C7a row 1. Add A7 to the C7a
   post-check set or remove it from A15's anchor set — do not leave it anchored-but-inert.
7. **PB-3 / NB-5 / O-2.** Give A16 (and A11, A13) a named creating step and a consuming predicate with
   a failure code, and either enumerate the §27-rule-4 bindings A16 relies on or stop citing them.
8. **PB-1 / NB-1.** Disclose §1 `:61`'s untracked-scratch dependency **as a violation of §5.1**, with the
   tracked/untracked evidence, or reproduce the figure in a clean worktree and state the clean-tree
   result.
9. **O-1.** Correct §14 G-5's `FIXED` claim for §5.4 step 5 (remove "Require" or state the residual
   tautology).
10. **O-3 / O-4 / O-5 / O-8 / NB-4 / NB-7 / NB-9 / NB-10 / NB-11 / NB-12 / NB-13 / NB-14.** The
    citation, enumeration, terminology and disposition corrections listed in §6.
11. **RD-6.** Correct or delete the `:925–926` `PASS` enumeration.
12. **RD-5.** Commit the remediated design together with the remediation ledger and closeout, and record
    the design's blob + sha256 + the exact introducing commit SHA in the ledger (not in the design), so
    the anchor is non-circular and actually present. Freeze that SHA for every certifier lane.
13. **O-7, FC2-N13, NB-15.** Disclose only; record as carried residuals with their owner handoff.

### 9.3 Items that must NOT be changed

- The **frozen plan** (`f6b89017…`), the **governing C² spec revision 6** (`f0d070f6…` / semantic
  `2869bae5…`), `CANONICAL_CONTRACTS.md` (`c0b665d7…`), any runtime code (`src/`, `scripts/`,
  `tests/`, `schemas/`, `macos/`), and canonical `main` (`e551bec3…`).
- The **historical records**: `run-20260915-…/ledger.md`, the `run-20260919-…` ledger and lane memos,
  and the `run-20260920-…-final-certification` ledger/memos/closeout. Corrections belong in the new
  remediation record, not in the historical ones.
- The **41 pre-existing non-empty lines** of `COORDINATOR_STATE.md` and the history-preserving
  insertions-only property (delete nothing; annotate forward).
- The **baseline constant** `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` and
  generation A's terminal `FAILED` / `GOAL_BLOCKED_TECHNICAL` status. Do not replace, retire or
  re-scope the baseline as generation A's recorded value (OD-2's "does not authorize" list).
- The **non-promotion state**: maturity `M3_SYNTHETIC_READY`, Stage B `NEEDS_WORK`,
  `C12 = NOT_OBSERVED`, no Stage-B `CERTIFIED_CANDIDATE_SHA`, no Gate promotion.
- The **§5.6 permitted/forbidden key sets** and the **A2↔A3 parsed-equality / never-raw-byte-equality**
  relation (`:399–402`) — both are already correct and strictly non-weakening.
- **A14's role identity, A16's existence, B1, V1, V2 and the C7a scratch-copy procedure** as *design
  elements*: they are the right mechanisms. The required changes are to their **specification**
  (conditionality, binding, field semantics, preconditions), not to their existence. Removing any of
  them to make a comment disappear would itself be the weakening this remediation exists to prevent.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (NB-15): not this turn's or this run's surface.

---

**Evidence discipline.** Every claim above cites a file+line, a git object, or a command with observed
output. No majority vote was taken. No remediation, design edit, implementation, implementation
planning, live Stage-B probe, provider/network request, model download, dependency installation,
protected/archive/scored/held-out media access, entitlement/signing change, C² spec revision, frozen
plan revision, Gate promotion, or destructive Git operation was performed. The only repository write
of this lane is this memo. All experiments that wrote anything wrote only inside `mktemp -d /tmp/...`.
