# FC4 — Independent Gate-0 final certification: STATE / PROCESS RECONCILIATION

**Run:** `run-20260920-gate0-reproducibility-recovery-final-certification`
**Lane:** `FC4-state-process-reconciliation`
**Branch:** `cert/run-20260920-gate0-reproducibility-recovery-final-certification/FC4-state-process-reconciliation`
**Base SHA:** `7be6105dd7d89627006805ae371f3178f49a95ec`
**Write mode:** `REVIEW_ONLY` (one allowed path: this memo)
**Independence:** this lane did not author the recovery design, did not perform the prior Gate-0 state
annotation, and did not read any memo written by a sibling lane of this run.

---

## 0. Mandatory preflight (observed verbatim)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC4-state-process-reconciliation
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC4-state-process-reconciliation
branch=cert/run-20260920-gate0-reproducibility-recovery-final-certification/FC4-state-process-reconciliation
base_sha=7be6105dd7d89627006805ae371f3178f49a95ec
head_sha=7be6105dd7d89627006805ae371f3178f49a95ec
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/FC4-state-process-reconciliation.md
```

**Gate result: PASS.** `head_sha == base_sha`; branch matches the assignment and is not `main`; the
worktree is the assigned FC4 lane worktree and is **not** the canonical controller worktree
(`git worktree list` shows the canonical controller at `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
on `controller/gate0/portfolio-v1`, a separate locked worktree).

**Process note (non-blocking, disclosed).** The shell's default workspace for this session is the
canonical controller worktree, not the lane. All lane operations below were therefore executed with
an explicit `workdir` of the FC4 lane worktree. No write was made to the canonical worktree.

### Object verification

| Item | Claimed | Observed | Verdict |
|---|---|---|---|
| Design blob | `de0e1ebabad696593421105972db8c959ec7c1d5` | `de0e1eba…` (`git rev-parse 7be6105d:…`) | MATCH |
| Design sha256 | `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0` | identical | MATCH |
| Design lines | 932 | 932 | MATCH |
| `COORDINATOR_STATE.md` blob | `7b1880e5dbd8444b9761c7487074fac6fe855e92` | identical | MATCH |
| `COORDINATOR_STATE.md` lines | 62 | 62 | MATCH |
| `git diff 44c33c4b 7be6105d` | generation-2 remediation | 7 files, +1739/−48; design +154 lines | MATCH |

---

## 1. Model / reasoning verification (honest, including the limitation)

`AGENTS.md` rule 21 requires a **VERIFIED EFFECTIVE** model plus reasoning level.

| Item | Observed | How |
|---|---|---|
| Session default | `provider: deepseek-official`, `model: deepseek-flash`, `reasoningEffort: high` | `~/.dsh/settings.yaml` → `agent-default-model` |
| My own session descriptor | `"agentProvider":"deepseek-official"`, `"agentModel":"deepseek-flash"`, `"agentReasoningEffort":"high"` | `~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/51045ce4-…/session.v3.jsonl.zstd` (this descriptor references `FC4-state-process-reconciliation`) |
| Parent session record | `modelSelection.lastUsed = {deepseek-official, deepseek-flash, high}`; `subagentModelSelectionPolicy = null` | `~/.dsh/storages/session_projcache/sessions/session-3013e07e-….json` |
| `deepseek-max` in use? | **NEVER** — 0 occurrences as an `agentModel` value; 39 occurrences are prompt **text** ("`deepseek-max` is NOT authorized") | all session descriptors |
| All recorded `agentModel` values | `deepseek-flash` ×126, `deepseek-v4-flash` ×125; `agentReasoningEffort` = `high` ×251, nothing else | all session descriptors |

**Disposition.** `deepseek-flash` is **VERIFIED** for parent and children. Reasoning `high` is
**VERIFIED at the session level**. The **child-scoped** reasoning component is
`NOT_OBSERVED_VIA_RUNTIME_SURFACE`: `subagentModelSelectionPolicy` is `null` and the `subagent` tool
exposes no per-child provider/model/reasoning override, so the child-declared
`deepseek-flash / high` is **not independently distinguishable from the session default**. This is a
harness-surface limitation, not a policy breach: `max` appears nowhere as an executed model, and this
lane's declared intent (`deepseek-flash`, `high`) is consistent with every observable surface. The
prior run disclosed the identical limitation at `run-20260919-…/ledger.md:59–80`; I independently
re-derived it rather than accepting that disclosure. `ESCALATION_REQUIRED` did not trigger.

---

## 2. Q1 — Current Gate-0 formal state (independently established)

| Field | Actually supportable state | Tracked evidence |
|---|---|---|
| Gate-0 maturity | `M3_SYNTHETIC_READY` | spec §51 `:1783`; `COORDINATOR_STATE.md:22`; `01_CURRENT_STATE_AND_HANDOFF.md:21` |
| Stage-B disposition | `NEEDS_WORK` | spec §51 `:1781`; v3 ledger `:945` (`Stage B = NEEDS_WORK`) |
| `C12` | `NOT_OBSERVED` | spec §51 `:1781`; v3 ledger `:944` |
| Stage-B `CERTIFIED_CANDIDATE_SHA` | **does not exist** | spec §51 `:1779` ("No Stage-B `CERTIFIED_CANDIDATE_SHA` currently exists") |
| Live v3 probe | `NOT_EXECUTED` | v3 ledger `:944`; `docs/gate0/runs/` has **0 tracked files** (`git ls-files docs/gate0/runs` empty); S25 `docs/gate0/macos-stage-b-c2-v3-receipt.md` absent |
| Gate promotion | **none** | spec §51 `:1783`; no promotion commit exists in `git log` |

**Additional verified facts.** Generation A is terminal at `GOAL_BLOCKED_TECHNICAL` /
`BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` (v3 ledger `:308–326`, `:310`), recorded by
`eaf1147` (exists, subject "record the bounded Step-D reproduction attempt and the Case B
determination"). All cited commits resolve: `de9085b4`, `90501ce`, `215f06e`, `368796d`, `38f9b3f`,
`f32d7c5`, `ffbfc80`, `eaf1147`, `53b9087`, `958fc4f6`, `44c33c4b`, `9a76dcd443156fa663c80b4b412ac8f4fea02da1`
(`git cat-file -t` → `commit` for each). `origin/main` = `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`. The
recovery design has **not** been owner-approved and authorizes nothing
(`COORDINATOR_STATE.md:44`; design §0 `:34`).

**All six Q1 fields are SUPPORTED.** None is overstated at this SHA.

---

## 3. Q2 — Enumerated state-keyword adjudication

Legend: SUPPORTED / UNSUPPORTED / OVERSTATED / STALE.

### `COORDINATOR_STATE.md` (at `7be6105d`)

| Line | Keyword / statement | Verdict | Evidence |
|---|---|---|---|
| 23 | `CURRENT:` maturity verified unchanged at `425d4b1`; remains `M3_SYNTHETIC_READY` | **SUPPORTED** | `425d4b10:COORDINATOR_STATE.md:13` = `Maturity: M3_SYNTHETIC_READY`; still `M3_SYNTHETIC_READY` at `:22` |
| 25 | `SUPERSEDED BY:` current evidence state = `STAGE_B_C2_V3_PRELIVE_BLOCKED_TECHNICAL_BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` | **SUPPORTED** | v3 ledger `:310`; `eaf1147` exists |
| 29 | `SUPERSEDED BY:` plan rev 9 owner-authorized for pre-live Tasks 1–20, executed; live probe `NOT_EXECUTED` | **SUPPORTED** | v3 ledger `:339–341` ("**Owner authorization:** pre-live implementation scope … Tasks 1–20. Live v3 signed Stage-B probe is **NOT** authorized.") |
| 29 | "**Tasks 1–19 are `DONE`**" | **OVERSTATED (unqualified)** | v3 ledger task table `:616` Task 15 = `PARTIAL (fail-closed)`, `:619` Task 18 = `PLANNED`. The **narrative** supersedes (`:46` "B2-22 is CLOSED", `:55` "## Task 18 — COMPLETE"), so "DONE" is defensible, but the annotation states it flatly while the table it rests on says otherwise and carries no caveat. |
| 41 | `SUPERSEDED BY:` architecture-review gate closed; Package 1+ approved at `53b9087`; B3 prerequisite still open | **SUPPORTED** | `53b9087` exists; statement is internally consistent with §2 state |
| 43 | `SUPERSEDED BY:` `…REVISION_9_AWAITING_OWNER_APPROVAL` and "Implementation is NOT AUTHORIZED" are currently false; invariant parts remain | **SUPPORTED** | v3 ledger `:339–341`; commits `de9085b4`…`eaf1147` exist |
| 44 | `CURRENT` recovery frontier; design `READY_FOR_OWNER_APPROVAL`; waits on nine ODs; `c6e5d058…` is the codesign extraction reproduced 3/3; live probe `NOT_EXECUTED`; `C12 = NOT_OBSERVED`; Stage B `NEEDS_WORK`; no promotion | **SUPPORTED but STALE on provenance** | Nine ODs confirmed (design has exactly 9 `### OD-` headings: `:668,683,695,736,761,777,785,790,795`). `c6e5d058…` 3/3 at recovery ledger `:115–119`. **But** this bullet presents the design as the current frontier without disclosing that the design was then remediated **twice** (`44c33c4b`, `7be6105d`) and never certified — see B2/B4. |
| 55 | `WRONG-REF:` path absent on this branch, tracked on `origin/main` only (blob `3c94c42c…`) | **SUPPORTED** | `git cat-file -e 425d4b1:<path>` → "does not exist"; `origin/main:<path>` → blob `3c94c42ca9c4141dce0bb663fed34ba09aff7b46` |
| 58 | design snapshot anchor `958fc4f6` | **STALE** | Two remediations followed (`44c33c4b` gen 1, `7be6105d` gen 2); `958fc4f6` is only the gen-1 discovery snapshot |
| 58 | "**the sha256 of the remediated design revision is recorded in** `docs/agent-runs/run-20260919-…/ledger.md`" | **UNSUPPORTED — materially false** | See **B1** |
| 58 | that ledger "records every lane/certifier base and head SHA" | **SUPPORTED** | ledger `:50–57`, `:92–99`, `:149–153`, `:181–185` |
| 58 | `origin/main` unchanged at `e551bec3…`; canonical main not written or merged | **SUPPORTED** | `git rev-parse origin/main` = `e551bec3…` |
| 59 | annotation history-preserving: "41 pre-existing non-empty lines at `425d4b10`, 0 missing" | **SUPPORTED** | Mechanically verified: `grep -c '[^[:space:]]'` on `425d4b10:…` = **41** (43 total lines); per-line presence check over the current file → **missing_count=0** |
| 59 | "annotated … by the Gate-0 coordinator that also authored the referenced recovery design"; independent reconciliation still recommended | **SUPPORTED** | `git log` author identity; design header `:13` declares the Gate-0 coordinator as owner. Honest self-disclosure. |

### Recovery design (at `7be6105d`)

| Location | Keyword / statement | Verdict | Evidence |
|---|---|---|---|
| §15 `:918` | `HISTORICAL_FAILURE` = Generation A terminal, never rewritten | **SUPPORTED** | v3 ledger `:310`, `:335–336` ("The baseline was **not** replaced") |
| §15 `:919` | `COMPLETED` = "Tasks 1–19 of the v3 plan (implemented and durably evidenced per the v3 ledger), and the six discovery + three certification lanes of this run" | **SUPPORTED (substantively); promised caveat UNSUPPORTED** | Lanes: 6 discovery (`A`–`F`) + 3 gen-1 (`C1`–`C3`) + 3 gen-2 (`R1`–`R3`) = **12 memos present** in the frozen tree (`git ls-tree -r 7be6105d -- …/lanes/`). Plan tasks: v3 ledger narrative `:46`/`:55`. **But** E-10 `:879` promises the §15 wording "with the ledger table's per-task states as recorded"; that phrase appears **nowhere** outside `:879` (grep). See §4 below. |
| §15 `:920` | `NOT_EXECUTED` = live probe; `--run-signed-app` nodes (2 deselected); gen-A Step-M commit; generation B | **SUPPORTED** | I independently reproduced `2 deselected` in the full-suite run (§8) |
| §15 `:921` | `NOT_OBSERVED` = every §11 item | **SUPPORTED** | §11 `:816–835` is a coherent register |
| §15 `:922` | `BLOCKED` = gen-A Step D under the byte-invariance ruling; historical render-input reconstruction | **SUPPORTED** | v3 ledger `:308–326` |
| §15 `:923` | `NOT_PROMOTED` = no promotion, no Stage-B `PASS`, no `CERTIFIED_CANDIDATE_SHA`, `M3_SYNTHETIC_READY`, Stage B `NEEDS_WORK`, `C12 = NOT_OBSERVED` | **SUPPORTED** | spec §51 `:1779`, `:1781`, `:1783` |
| §12 `:853–856` | Generation 1 returned `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED` | **SUPPORTED** | ledger `:149–153`; memos C1 `:14`, C2 `:930`, C3 `:304` independently read |
| §12 `:858–860` | "**Generation 2** re-certifies from the new frozen SHA … generation 2 is the final certification generation" (future tense) | **STALE — false as of this artifact** | Generation 2 **already ran** on `44c33c4b` and returned `NOT_CERTIFIED` ×3 (ledger `:181–185`; memos R1 `:686`, R2 `:549`, R3 `:260`) |
| §1 `:61` | "v3 falsifier+verdict slice `55 passed`" | **SUPPORTED** | I ran it: `55 passed in 0.13s` |
| §1 `:61` | "`1028 passed, 2 deselected, 0 failed`" | **OVERSTATED / environment-dependent** | See **B5** |
| §1 `:52–59` | spec blob `2869bae5…`/file blob `f0d070f6…`; plan blob `f6b89017…`; `CANONICAL_CONTRACTS` `c0b665d7…`; spec §51 `:1779`/`:1781`/`:1783`; v3 ledger `:944`/`:945` | **SUPPORTED** | Every one verified exactly (`git rev-parse`; `sed -n '1775,1790p'`) |
| §1 `:55` | maturity basis = `COORDINATOR_STATE.md :13` "independently correct" | **SUPPORTED** | line 13 at `425d4b10` **is** the maturity line |
| §13 `:875` | E-6 WITHDRAWN — `9a76dcd443156fa663c80b4b412ac8f4fea02da1` resolves to a commit | **SUPPORTED** | `git cat-file -t …` → `commit` |
| §13 `:870` | E-1 correction "9 read-only entries" → 8 | **SUPPORTED** | `parent-verification.md:184` annotated correction; `:182` records the measured 8 |
| §3 `:245` | "`COORDINATOR_STATE.md` stale in 9 clauses — ACCEPTED, reconciled in this turn" | **OVERSTATED, but disclosed** | E-11 `:880` corrects it ("Only the clauses carrying a currently-false current-state assertion were annotated (**5 bullets**) plus the added current-frontier bullet"). The correction exists in the same document. |

### Recovery run ledger

| Location | Keyword / statement | Verdict | Evidence |
|---|---|---|---|
| `:129–139` | static checks incl. "Every path referenced by the design exists — **FAILED as written**"; 15/15 check omitted the `lanes/` memos; corrected by integration | **SUPPORTED** | 12 lane memos present in the frozen tree; honest self-correction |
| `:136` | "History preservation … PASS — 0 of 41 pre-turn non-empty lines missing; insertions only" | **SUPPORTED** | my mechanical check: 41 non-empty, 0 missing |
| `:144–174` | gen-1 blockers and resolutions | **SUPPORTED** | matches C1/C2/C3 memos |
| `:176–213` | gen-2 blockers and resolutions; "Remediation generations used: 2 of the protocol maximum of 2" | **SUPPORTED** | matches R1/R2/R3 memos; `SUBAGENT_LANE_PROTOCOL.md` §10.4 two-generation cap |
| `:214–227` | "Certification status of the final revision (disclosed, not glossed)" → final revision **NOT independently certified** | **SUPPORTED and accurate** | see §6 — the disclosure is truthful, but is **not** reachable from the design |

### E-10 honesty — direct answer to the question posed

**Is the design's characterisation honest (see §13 E-10)?** **YES as disclosure, INCOMPLETE as
execution.**

- E-10 `:879` **explicitly names the conflict rather than hiding it**: "Conflicts with the v3 ledger's
  task table (`:596–622`), which shows Task 15 `PARTIAL` and Task 18 `PLANNED`." I verified both rows:
  v3 ledger `:616` = `PARTIAL (fail-closed)`; `:619` = `PLANNED`. The disclosure is truthful.
- E-10's claim that "the narrative and commit history supersede the table" is **SUPPORTED**: the same
  ledger's narrative records `:46` "B2-22 is CLOSED" and `:55` "## Task 18 — COMPLETE" with the full
  suite at `:60` (`1028 passed, 2 deselected, 0 failed`), plus commit `368796d`
  ("bind all 25 governing falsifiers to sensitivity nodes (39 collected)"). The `:619` `PLANNED` row
  is stale **within its own ledger**.
- **But E-10's stated remedy is not discharged where it matters.** E-10 says the design's
  characterisation "is corrected to *'Tasks 1–19 implemented, with the ledger table's per-task states
  as recorded'*". That phrase occurs **only** in E-10 itself. §15's actual `COMPLETED` row `:919`
  reads "Tasks 1–19 of the v3 plan (implemented and durably evidenced per the v3 ledger)" — without
  the qualifying clause. So an owner reading §15 gets the flat claim while the promised caveat lives
  one section away.
- Consequently `COORDINATOR_STATE.md:29`'s bare "**Tasks 1–19 are `DONE`**" is stated without the
  table-conflict caveat that the design's own E-10 identifies.

**Net:** the design does not lie about Task 15/18, but it also does not carry its own promised
qualifier at the point of use, and the state surface repeats the unqualified claim. This is a
disclosure-completeness defect (recorded, non-decisive on its own).

---

## 4. Q3 — Is the recovery-design status represented honestly? **NO — material**

The artifact I hold (`7be6105d`) is the **generation-2 remediation**, but it describes itself as the
**generation-1 remediation**:

| Self-description | Location | Actual fact at `7be6105d` |
|---|---|---|
| "this document is the revision produced **after certification generation 1** on frozen SHA `958fc4f6…`" | header `:7–9` | The content is gen-2: `git diff 44c33c4b 7be6105d` changes 154 design lines |
| "**Revision note (certification generation 1)**" | header `:16–23` | No gen-2 revision note exists |
| §12 narrates gen 1 and puts gen 2 in the **future tense** | §12 `:853–860` | gen 2 already ran and returned `NOT_CERTIFIED` ×3 |
| "## 14. **Certification-generation-1** remediation record" | §14 `:885` | §14 is the gen-1 record only; the gen-2 remediation record exists only in the run ledger `:195–213` |

**Positive evidence that the content is gen-2** (so this is a stale self-description, not a
different-file error): the design itself contains three "(after certification generation 2)"
artifacts — §4 `:303` "**Citation correction (after certification generation 2)**", §10 OD-8 `:753`
"**Framing correction (added after certification generation 2)**", and the new normative §5.7b B1
baseline pass condition plus artifacts A16/A17 and `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, all introduced
by `7be6105d`.

**Is the mismatch material to an owner reading the design?** **YES, materially.** The design is
submitted for owner approval with status `READY_FOR_OWNER_APPROVAL` (design header `:14`). The
header tells the owner they are reading a revision whose generation-1 blockers were resolved and
which now awaits **generation-2 certification**. The truth is the inverse: generation 2 has already
run, returned `NOT_CERTIFIED` ×3, this revision is the **unreviewed remediation of that failure**, and
`SUBAGENT_LANE_PROTOCOL.md` §10.4's remediation budget is exhausted so no further certifier wave is
scheduled. A reader could reasonably conclude the document before them carries more independent
assurance than it does. Two normative security-relevant mechanisms (the §5.7 scratch-copy procedure
and the §5.7b B1 pass condition) were added *after* the last certifier read the document, which is
precisely the material the owner must weigh.

---

## 5. Q4 — Does the current state overstate certification?

**YES — in two places, one of them material.**

1. **Design §15 `:930–932` (material overstatement).**
   > "it survived six independent discovery lanes, one adversarial review, and **two certification
   > generations whose blockers were resolved** without relaxing any security predicate."
   The design did **not** "survive" generation 2: all three gen-2 certifiers returned
   `NOT_CERTIFIED` (ledger `:183–185`; R1 `:686`, R2 `:549`, R3 `:260`). The sentence is in §15
   "Standing" — the formal standing section an owner reads first. It converts a 3× certification
   **failure** into apparent successful passage. This is an overstatement of certification.

2. **Design §12 `:858–860` (material omission/overstatement).** Presenting generation 2 as a pending
   future wave implies the certification process is still open and expected to favour the document,
   when it in fact already terminated in `NOT_CERTIFIED` ×3 and the remediation budget is spent.

**Every other certification-adjacent statement checks out.** `COORDINATOR_STATE.md` is *scrupulous*
here: `:24` explicitly warns that "`CERTIFIED` here means the Phase-A implementation was verified as
specified; it is **not** a Stage-B `CERTIFIED_CANDIDATE_SHA` and confers no Gate promotion"; `:44`,
`:29`, `:43` all state no promotion and no Stage-B candidate. No overstatement of Gate promotion,
Stage-B disposition, `C12`, or `CERTIFIED_CANDIDATE_SHA` exists in the state surface. The
overstatement is confined to the **design's self-description of its own certification history**.

---

## 6. Q5 — Is the final revision's lack of independent certification disclosed, and where?

**Yes — accurately, but in exactly one place, and not reachable from the design.**

- **The disclosure exists and is accurate.** `docs/agent-runs/run-20260919-…/ledger.md:214–227`,
  under the heading "**Certification status of the final revision (disclosed, not glossed)**":
  "Because the protocol's remediation budget is now exhausted, **no third independent certification
  wave was run** … the final revision is **NOT independently certified** … an **independent
  certification pass over the final revision remains outstanding** … This is recorded as a residual,
  not as a passed check." I verified every factual premise of that paragraph (gen-2 verdicts, the
  two-generation cap, the substantive nature of the §5.7/§5.7b changes). **The ledger is honest.**

- **The design document itself does NOT state that its final revision was never independently
  certified.** A grep of all 932 lines for `NOT_CERTIFIED` returns only `:17–18` and `:854`, both of
  which describe **generation 1's certifiers reviewing the prior snapshot**. There is no sentence
  anywhere in the design to the effect that generation 2 returned `NOT_CERTIFIED` or that the
  document's own final revision is uncertified.

- **The disclosure is not pointer-reachable from the design.** The design header `:10–11` directs the
  reader only to the run's `lanes/` directory. `grep -n 'ledger' <design>` shows the design cites
  "the run ledger" (`:362`, `:470`) only as the place where **generation B's future** pre-build
  anchors will be recorded, and cites "v3 ledger" throughout as the **`run-20260915` implementation**
  ledger. The design **never** cites
  `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`, the one file
  containing its own certification status. (`COORDINATOR_STATE.md:14` does link the run ledger, but
  that is a different document, and `:58` refers to it only for the — absent — sha256, see B1.)

- **Materiality: material.** The owner is asked to approve the **design** (`COORDINATOR_STATE.md:44`;
  design `:14`). The single most decision-relevant fact about that document — that its final revision
  has had **no** independent review, and that two of its normative mechanisms were authored after the
  last certifier read it — is absent from the document and unreachable from it. A reader following
  only the design would conclude the opposite of the truth (see §4).

---

## 7. Q6 — Process integrity of the self-annotated global state surface

**Governing rule.** `STATE_MAINTENANCE_PROTOCOL.md` §2 (lines 38–49) assigns global current-state
updates to an **independent reconciliation agent**, and §2 lines 25–36 states an execution controller
"SHOULD NOT normally update the global `01_CURRENT_STATE_AND_HANDOFF.md` as part of its own success
claim. This avoids self-attestation." The design author annotated `COORDINATOR_STATE.md` — a global
Gate-0 state surface — in the same turn it authored the recovery design. That is a **process
conflict**, and the design correctly records it as "**RECORDED, NOT SELF-CLEARED**" (§14 `:905`) and
`COORDINATOR_STATE.md:59` discloses it. That disclosure is honest and is the correct handling.

**History-preservation claim — mechanically verified: SUPPORTED.**

```
git show 425d4b10:docs/gates/gate0/COORDINATOR_STATE.md \
  | grep -c '[^[:space:]]'                      → 41        (total lines: 43)
per-line presence check of each of the 41 non-empty lines against 7be6105d
  → MISSING: (none)  ;  missing_count=0
```

The claim "**41 pre-existing non-empty lines at `425d4b10`, 0 missing**"
(`COORDINATOR_STATE.md:59`) is **exactly correct**. I also confirmed from
`git diff 425d4b10 7be6105d -- docs/gates/gate0/COORDINATOR_STATE.md` that the change is
**insertions-only** against the original bullets (every original line is diff context; all `+` lines
are new sub-bullets or the notice block). Gen-1 had recorded this as "0 of **43** pre-existing
non-empty lines missing" (diff of `44c33c4b`); **43 is the total line count and 41 is the non-empty
count**, so the gen-2 correction from 43 to 41 is a genuine fix, corroborated by my independent
count. **No deletion occurred. The annotation is history-preserving.**

---

## 8. Q7 — Global / project handoff surfaces (report only; not edited)

**Outside this certification turn's write scope** (`ALLOWED_WRITE_PATHS` = one lane memo). Reported
for the owner; no edit made.

| Surface | State | Assessment |
|---|---|---|
| `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` | **Last reconciled: 2026-09-13** (`:5`); anchor `main@8681a922…` (`:6`); states Gate-0 `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE` (`:17`) and maturity `M3_SYNTHETIC_READY` (`:21`) | **STALE.** Predates the 2026-09-15 v3 pre-live run *and* the 2026-09-19 recovery turn. Only 4 incidental `stage-b`/`C2`/`v3` matches; it carries **no** Stage-B v3 disposition, no `C12`, and no recovery-design pointer. This confirms design finding 14 (`:246`, "zero Stage-B/C² content", PARKED as a separate reconciliation surface) — the finding is **accurate**. |
| `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` (251 lines) | 1 incidental match | **STALE** relative to the v3/recovery work. |
| `docs/project/00_PROJECT_CHARTER.md` (168 lines) | 0 matches | Correctly untouched (`STATE_MAINTENANCE_PROTOCOL.md` §2.5: leave the charter alone unless durable mission changes). |
| `docs/gates/gate0/COORDINATOR_STATE.md` | annotated at `958fc4f6`/`7be6105d` | **In scope for certification, not for edit.** Carries one materially false claim (B1). |
| `docs/agent-runs/run-20260920-…/` (this run) | **does not exist at `7be6105d`** | Expected: the run was opened by the later commit `32d5875`, which is **not** an ancestor of this lane's base. This lane creates only its own memo path. |

**Note for the owner.** `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` is the surface
`STATE_MAINTENANCE_PROTOCOL.md` §2 designates for *this* reconciliation, and it remains stale. That
is an outstanding handoff obligation of the independent reconciliation owner, not a defect of the
recovery design; but it means **no global project handoff currently describes the Gate-0 Stage-B v3
state at all.**

---

## 9. Q8 — Claims that are simply wrong

### B1 (DECISIVE) — `COORDINATOR_STATE.md:58` asserts a digest record that does not exist

**Claim:** "the sha256 of the remediated design revision is recorded in
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`".

**Observed:**
```
git grep -n '6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0' 7be6105d
  → (no output)
git grep -n 'de0e1ebabad696593421105972db8c959ec7c1d5' 7be6105d
  → (no output)
grep -nE '[0-9a-f]{64}' <run-20260919 ledger>  → exactly one hit: :117 (c6e5d058…)
grep -ni 'sha256' <run-20260919 ledger>        → only :202 (the A3 predicate expression)
```
The design's sha256 `6878197d…` and its git blob `de0e1eba…` appear **nowhere in the entire tracked
tree at `7be6105d`**, let alone in the named ledger. **The claim is false.**

**Why material.** This bullet is the gen-2 fix for R1-BLOCKER-1 ("the frozen post-remediation head
was recorded nowhere while two surfaces asserted it was", ledger `:203`). The fix replaced one
unrecorded anchor with an assertion that a *different* location records it — and that location does
not. `COORDINATOR_STATE.md:58` therefore still fails its own stated purpose: the remediated design
revision has **no recorded integrity anchor** anywhere, so an owner cannot bind the design they are
approving to a specific revision's content. For a design whose central normative rule is "no evidence
digest may cite an artifact whose only home is untracked scratch state" (§5.1 `:315–316`), asserting
an anchor that does not exist is a direct self-inconsistency.

### B5 — "`1028 passed, 2 deselected, 0 failed`" is not reproducible from the tracked tree

**Claim:** design §1 `:61` (and ledger `:140`, `:192`): "`1028 passed, 2 deselected, 0 failed`",
attributed to "coordinator measurement, this run".

**Observed (lane worktree, clean tree at `7be6105d`, pre-existing interpreter
`/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` — pytest 8.3.3 / py3.11.9; no
install performed):**
```
PYTHONPATH=src $PY -m pytest tests/gate0 -q -p no:cacheprovider
  → 2 failed, 1026 passed, 2 deselected in 5.45s
FAILED tests/gate0/integration/test_macos_stage_b_v2_sandbox.py::test_i1_controller_binds_v2_receipt_and_persists_pid_windowed_evidence
FAILED tests/gate0/integration/test_macos_stage_b_v2_sandbox.py::test_i2_controller_missing_child_window_yields_explicit_not_observed
FileNotFoundError: '.../FC4-state-process-reconciliation/.stage-b-build/stage-b-v2-run-config.json'
```
Root cause: `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:40` binds
`DEFAULT_RUN_CONFIG = ROOT / ".stage-b-build" / "stage-b-v2-run-config.json"`. That path has **0
tracked files** (`git ls-files .stage-b-build/` empty), is **not** in `.gitignore` (grep → no match),
and exists **only** in the canonical controller worktree (present there: YES; in this lane: NO).

**Assessment: OVERSTATED / environment-dependent, not fabricated.** `1026 + 2 = 1028`, so the figure
is a true count from the canonical worktree, which carries the untracked prerequisite. But the
"0 failed" claim is **reproducible only in a worktree seeded with untracked `.stage-b-build/` scratch
state**; from the tracked tree alone the suite reports 2 failures. This is materially relevant here
because the design's own §5.1 rule forbids resting evidence on untracked scratch, and because
`docs/gate0/runs/` (also untracked) is the very artifact class whose loss caused the original
blocker. I record this as a **disclosed residual**, not as the decisive blocker.

### B6 (minor) — other citations checked and FOUND ACCURATE

To be explicit about what is **not** wrong: the spec citations (`§51 :1779` candidate-SHA,
`:1781` `NEEDS_WORK`+`C12`, `:1783` promotion), the v3 ledger citations (`:944`, `:945`, `:339–341`,
`:308–326`, `:596–622`, `:616`, `:619`), the blob hashes (`2869bae5…`, `f0d070f6…`, `f6b89017…`,
`c0b665d7…`, `3c94c42c…`), the OD count (**9**, matching the nine `### OD-` headings), the line-count
claims (932 / 62), the 41-line history claim, and the `55 passed` v3-slice claim are **all correct**.
The `COORDINATOR_STATE.md:55` wrong-ref annotation is correct. E-6's self-withdrawal is correct
(`9a76dcd…` does resolve to a commit). No fabricated file existence was found; all 12 cited lane memos
exist in the frozen tree.

---

## 10. Verdict

# `STATE_RECONCILIATION_NOT_ATTESTED`

## Blockers (exact, with evidence and materiality)

| # | Blocker | Evidence | Why material |
|---|---|---|---|
| **B1** | `COORDINATOR_STATE.md:58` states the design's sha256 is recorded in the `run-20260919` recovery ledger. It is not recorded there — or anywhere in the tracked tree. | `git grep '6878197d…' 7be6105d` → ∅; `git grep 'de0e1eba…' 7be6105d` → ∅; the named ledger contains exactly one 64-hex (`c6e5d058…`, `:117`) | A **materially false current-state claim** on the global Gate-0 state surface, in the bullet written specifically to close R1-BLOCKER-1. Leaves the remediated design with no recorded integrity anchor while asserting one exists; directly contradicts the design's own §5.1 no-untracked-anchor rule. |
| **B2** | The design's self-described provenance/status is wrong for the artifact held. Header `:7–9` ("the revision produced after certification generation 1 on `958fc4f6`"), header `:16–23` ("Revision note (certification generation 1)"), §12 `:858–860` (generation 2 in the future tense), and §14 `:885` ("Certification-generation-1 remediation record") all describe the **generation-1** revision, while the content at `7be6105d` is the **generation-2 remediation**. | `git diff 44c33c4b 7be6105d` (design +154 lines; introduces §5.7b B1, A16/A17, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`); design's own "(after certification generation 2)" markers at `:303` and `:753` | **Materially false self-representation** of the document's own provenance and certification stage, in a document submitted for owner approval. It inverts the reader's understanding of how much independent assurance the text carries, and omits that generation 2 already terminated in `NOT_CERTIFIED` ×3. |
| **B3** | Design §15 `:930–932` states the design "survived … **two certification generations whose blockers were resolved** without relaxing any security predicate." | All three generation-2 certifiers returned `NOT_CERTIFIED`: ledger `:183–185`; memos `R1-authority-conformance.md:686`, `R2-reproducibility-evidence.md:549`, `R3-security-nonweakening.md:260` | **Overstatement of certification** in the formal "Standing" section. The design did not survive generation 2; it failed it 3/3. Resolution of blockers by the author is not certification, and the sentence conflates the two. |
| **B4** | The design does **not** state that its final revision was never independently certified, and the one accurate disclosure is not reachable from the design. | Design grep for `NOT_CERTIFIED` → only `:17–18`, `:854` (both generation-1). Disclosure lives only at `run-20260919-…/ledger.md:214–227`. The design's `grep 'ledger'` shows it never cites that ledger path (`:362`/`:470` refer to a future generation-B ledger; all other hits are the `run-20260915` "v3 ledger"). | **Materially incomplete current-state claim** in the design's self-representation. The most decision-relevant fact about the document — no independent review of its final revision, with two normative mechanisms added after the last certifier read it — is absent from the document and unreachable from it, so an owner following the design reaches the opposite conclusion. |

### Disclosed residuals (non-decisive; recorded, not blocking)

- **B5** — "`1028 passed, 2 deselected, 0 failed`" is reproducible only with untracked
  `.stage-b-build/` scratch present; from the tracked tree I measured **2 failed, 1026 passed, 2
  deselected**. Environment-dependent measurement, not a fabrication, but it is exactly the
  untracked-scratch dependency the design's §5.1 rule exists to forbid.
- **R-A** — `COORDINATOR_STATE.md:29` asserts "**Tasks 1–19 are `DONE`**" unqualified, while the v3
  ledger task table it rests on records Task 15 `PARTIAL` (`:616`) and Task 18 `PLANNED` (`:619`). The
  ledger narrative (`:46`, `:55`) supersedes the table, so the substance holds; the missing caveat is
  the defect.
- **R-B** — E-10 (`:879`) promises the §15 `COMPLETED` wording "with the ledger table's per-task
  states as recorded"; §15 `:919` does not carry it. E-10's own disclosure is honest; its stated
  remedy is not discharged at the point of use.
- **R-C** — §3 finding 13 (`:245`) still reads "stale in 9 clauses … reconciled in this turn", which
  E-11 (`:880`) corrects to 5 annotated bullets. Disclosed in the same document.
- **R-D** — `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` remains at its 2026-09-13 reconciliation
  and describes no part of the Gate-0 Stage-B v3 state. Outstanding obligation of the independent
  reconciliation owner; outside this turn's write scope.

### What is NOT wrong (independently confirmed)

The six Q1 formal-state fields are all correctly represented; **no** overstatement of Gate
promotion, Stage-B disposition, `C12`, or a Stage-B `CERTIFIED_CANDIDATE_SHA` exists anywhere; the
`COORDINATOR_STATE.md` annotation is **history-preserving** (41 non-empty lines, 0 missing) and
insertions-only; the process conflict of an author annotating the state surface it authors is
**correctly disclosed and not self-cleared**; the recovery ledger's "Certification status of the final
revision (disclosed, not glossed)" section is **accurate**; the `55 passed` slice reproduces; the
nine-OD count, all blob hashes, all spec §51 and v3-ledger line citations, and the 932/62 line counts
are correct; and every one of the 12 cited lane memos exists in the frozen tree.

**Summary judgment.** The *underlying Gate-0 formal state* (maturity `M3_SYNTHETIC_READY`, Stage-B
`NEEDS_WORK`, `C12 = NOT_OBSERVED`, no `CERTIFIED_CANDIDATE_SHA`, live v3 probe `NOT_EXECUTED`, no
promotion) is **honestly and accurately represented** — the coordinator did not overstate the Gate.
But the certification **cannot be attested**: the global state surface carries a materially false
integrity-anchor claim (B1), and the design misrepresents its own provenance and certification stage
(B2/B3/B4) — in each case in the direction of implying more assurance than the evidence supports,
which is precisely the failure mode this reconciliation lane exists to catch.

---

## 11. Scope compliance

- **Written:** exactly one file — this memo. No other path created or modified.
- **Not edited:** `docs/gates/gate0/COORDINATOR_STATE.md`, the recovery design, the ledgers, the lane
  memos, any canonical file, any global/project handoff, any source, test, script or schema.
- **No remediation, no design edit, no implementation or planning, no live Stage-B probe, no
  hostname/provider-shaped network attempt, no provider/cloud inference, no model download, no
  dependency install, no protected/archive/scored/held-out media, no entitlement/signing change, no
  MPS/CUDA, no Gate promotion, no destructive git.** All git use was local read-only inspection
  (`rev-parse`, `cat-file`, `grep`, `show`, `diff`, `ls-files`, `ls-tree`, `check-ignore`).
- **Local test execution** used a **pre-existing** interpreter
  (`/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`) with
  `-p no:cacheprovider`; nothing was installed, and `git status --short` was empty after the run.
- **Independence:** no sibling-lane memo of this run was read; the prior terminal report was not
  relied upon; every claim above is cited to a file+line, a git object, or an observed command.

**Unexecuted / unverifiable in this turn:** independent host/operator reproduction of the `codesign`
measurements (design §9 R3) — `NOT_OBSERVED`; child-scoped reasoning-effort attribution —
`NOT_OBSERVED_VIA_RUNTIME_SURFACE`; `codesign`/`swift build` internal network behaviour — `NOT_OBSERVED`.
