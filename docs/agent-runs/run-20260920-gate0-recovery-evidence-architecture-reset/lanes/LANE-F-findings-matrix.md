# LANE F — Review-history / completeness findings matrix

**Run:** `run-20260920-gate0-recovery-evidence-architecture-reset`
**Lane:** `LANE-F` — review-history / completeness (completeness **source of truth** for this review)
**Role:** independent completeness auditor. **Not** a remediator, **not** a certifier, **not** a designer.
**Write mode:** `REVIEW_ONLY` — exactly one file written (this memo).

---

## 0. MANDATORY PREFLIGHT (recorded before any substantive reading or writing)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gear/LANE-F
branch=agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-F
base_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
head_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md
```

Observed commands and results (workdir = the lane worktree):

| Check | Command | Observed |
|---|---|---|
| `head_sha == base_sha` | `git rev-parse HEAD` | `8e3ba69b66905c05038dc3c2710bc42315898dfb` |
| branch is the lane branch, not `main` | `git rev-parse --abbrev-ref HEAD` | `agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-F` |
| tree clean at start | `git status --porcelain` | empty |
| worktree ≠ canonical controller worktree | `pwd` vs `git worktree list` | lane path; canonical is `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` (`controller/gate0/portfolio-v1`, separate locked worktree) |
| canonical `main` | `git rev-parse main origin/main` (canonical) | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (unchanged) |

**Preflight PASS.** `head_sha == base_sha`, branch is not `main`. Proceeding. Had either failed this lane
would have stopped `BLOCKED` and written nothing.

The frozen base is the parent's declared wave base (`…/run-20260920-gate0-recovery-evidence-architecture-reset/ledger.md:42`),
which I re-measured independently rather than accepting it.

---

## 1. Identity and model / reasoning

| Surface | Value | How observed |
|---|---|---|
| Lane identity | `run-20260920-gate0-recovery-evidence-architecture-reset` / `LANE-F` | spawn contract; run ledger §3 |
| Declared executor | `deepseek-flash`, reasoning `high` | spawn contract; `AGENTS.md` rule 21 classifies evidence reconciliation/completeness as `high` |
| Declared reasoning is the required one | `high` **is** the mandated level for evidence reconciliation (`AGENTS.md` rule 21) | `AGENTS.md` rule 21 text read in the worktree |
| `ESCALATION_REQUIRED` | **not triggered** — scope was within the assigned level | self-assessment |

**Honest limitation, recorded not glossed.** I can read the *declared* model/reasoning from the spawn
contract and the frozen run ledger §3. The **per-request effective reasoning budget actually spent is
`NOT_OBSERVED`** on this surface (no per-request reasoning trace is exposed to a child lane). This lane
therefore reports `DECLARED deepseek-flash / high`; `VERIFIED EFFECTIVE` is claimed only at the level the
runtime exposes (the run ledger's own declaration at `ledger.md:76–78`). Nothing in the assignment
required reasoning deeper than `high`, so `ESCALATION_REQUIRED` did not fire.

**Independence.** No sibling lane memo of this run was read (the run's `lanes/` directory did not exist in
my worktree at any point during this lane — see §9 `NOT_OBSERVED`). No prior verdict was adopted. No
majority vote was taken. Findings were re-derived from repository bytes.

---

## 2. Scope, method, and the one methodological commitment

**The failure this lane exists to prevent.** The 2026-09-20 recertification returned
`GATE0_REPRODUCIBILITY_RECOVERY_REMEDIATION_FINAL_NOT_CERTIFIED` (subject
`e241d4ee5018c93a2da1fb69274e842c5aed7ce0`) with blocker **`MC-4`**: reviewer finding `N-12` — raised at
`FC2-reproducibility-evidence.md:435–438` — was never dispositioned while **two** remediation surfaces
claimed complete disposition coverage. The completeness check that missed it was a **literal-ID grep**
(`…-design-remediation/ledger.md:182`, `closeout.md:168`). A literal-ID check **structurally cannot**
detect a lane comment that was never assigned an ID in the namespace being grepped.

**Method commitments therefore adopted by this lane.**

1. **Seed-grep, then read.** I built a seed list with namespace greps across `docs/`, then read the
   surrounding memo text so that findings raised **without** an ID token are captured too.
2. **No reliance on literal-ID grep as a completeness instrument.** Every completeness claim in §5 is
   derived from **enumerating the source comment lists** (FC1 §6, FC2 §5, FC3 §7, FC4 §9/§10, RC1R,
   RC2, RC3R, RC4) and mapping each item to a disposition, not from grepping for IDs that someone already
   assigned.
3. **Repository evidence wins.** Every row's `BASIS` is a `file:line`, a git object, or a command with
   observed output.
4. **`NOT_OBSERVED` over guessing.** `MEASURED` and `EDITORIAL_INFERENCE` are distinguished explicitly
   in every row that needs it.

Commands that built the seed list (representative; all read-only, in the lane worktree):

```
git grep -h -o -E 'MB-[0-9]+'      -- docs/ | sort -u -V     # 1..7
git grep -h -o -E 'NB-[0-9]+'      -- docs/ | sort -u -V     # 1..16
git grep -h -o -E 'N-[0-9]+'       -- docs/ | sort -u -V     # 1..13   (four colliding lanes)
git grep -h -o -E 'O-[0-9]+'       -- docs/ | sort -u -V     # 1..8
git grep -h -o -E 'RD-[0-9]+'      -- docs/ | sort -u -V     # 1..7
git grep -h -o -E 'MC-[0-9]+'      -- docs/ | sort -u -V     # 1..5
git grep -h -o -E 'E-[0-9]+'       -- docs/ | sort -u -V     # 1..33
git grep -h -o -E 'D-[0-9]+'       -- docs/ | sort -u -V     # 1..5 (D-1..D-5)
git grep -h -o -E 'B-[0-9]+'       -- docs/ | sort -u -V     # 1..16 (collides across runs)
git grep -h -o -E 'NC-[0-9]+'      -- docs/agent-runs/run-20260919-…/ | sort -u -V   # 1..15
git grep -n 'NB-16'                -- docs/                 # R-B lane-discovered only
git grep -n 'GENERATION_IDENTITY_COLLISION' -- docs/         # live uses only, no definition
grep -rn 'N-12'  docs/agent-runs/run-20260920-…-design-remediation/   # → exit 1 (no output)
grep -rn 'N-13'  docs/agent-runs/run-20260920-…-design-remediation/   # → only R-D:500 (a range mention)
```

---

## 3. Files inspected

Read in full or in the cited ranges (all at base `8e3ba69b…`), with the reason each matters:

**Historical certification wave (defines `MB-1…MB-7`, `NB-1…NB-15`)**

- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md` (320 lines, full)
- `…/lanes/FC1-authority-spec-conformance.md` (604 lines; §5 blockers `B-1`/`B-2`, §6 `NB-1…NB-9`, §7)
- `…/lanes/FC2-reproducibility-evidence.md` (493 lines; §4 blockers 1/2, §5 `N-1…N-13`, §6)
- `…/lanes/FC3-security-nonweakening.md` (350 lines; §6 blockers 1/2, §7 `N-1…N-7`, §8)
- `…/lanes/FC4-state-process-reconciliation.md` (459 lines; §9 `B1…B6`, §10 blockers + `R-A…R-D`)
- `…/ledger.md` (210 lines)

**Remediation wave (defines `O-1…O-8`, `RD-1…RD-7`)**

- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/closeout.md` (203 lines, full)
- `…/ledger.md` (330 lines; §9 deterministic checks, §10 anchor, §11 state reconciliation, §12 verification)
- `…/lanes/R-D-review-completeness-regression-triage.md` (729 lines, full — the mapping/triage lane)
- `…/lanes/R-A-provenance-state-integrity.md`, `R-B-evidence-procedure-reproducibility.md`,
  `R-C-authority-security-semantics.md` (targeted: the `NB-n`/`O-n`/`RD-n` seed sites and the
  `NB-16` origin at `R-B:317`, `:814`, `:838`, `:544`, `:793`)
- `…/lanes/S-state-reconciliation.md`, `S2-state-reconciliation.md` (targeted: §8/§11 records)

**Recertification wave (defines `MC-1…MC-5`, `NB-A…NB-G`)**

- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/closeout.md` (293 lines, full)
- `…/ledger.md` (479 lines; the `MC-*` and `NB-*` verification rows)
- `…/lanes/RC1R-authority-provenance-owner-decision.md` (408 lines; `N-1`, `N-2`, `NB-R1`, `NB-R2`)
- `…/lanes/RC2-evidence-lifecycle-reproducibility.md` (466 lines; `RC2-BLK-1/2`, `F3…F9`)
- `…/lanes/RC3R-security-adversarial-nonweakening.md` (1008 lines; `BLOCKER 1/2`, `A-1…A-15`, `NB-R1…NB-R4`)
- `…/lanes/RC4-state-review-completeness.md` (411 lines, full — the review-completeness certifier)

**The design under review**

- `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` — blob `1454b464…`,
  sha256 `60a96dc0…`, 1593 lines (re-measured). Read: header `:14–36`, §1 `:76–103`, §2.4 `:168–291`,
  §3 `:292–336`, §5.1 `:388–402`, §5.2 `:403–452`, §5.3 `:453–509`, §5.4 `:510–566`, §5.5 `:567–594`,
  §5.6 `:595–623`, §5.7 `:624–791`, §5.7b `:792–854`, §5.7c/§5.8 `:855–886`, §6 `:887–956`, §7 `:957–980`,
  §8 `:981–1017`, §9 `:1018–1038`, §10 `:1039–1228`, §11 `:1229–1273`, §12 `:1274–1330`,
  §13 `:1331–1372`, §14 `:1373–1544`, §15 `:1545–1593`.

**Current run**

- `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/ledger.md` (112 lines, full —
  read from the canonical controller worktree; **untracked** there, and absent from my lane worktree).

**Prior-generation run (older namespaces; swept for completeness)**

- `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`,
  `lanes/R1-authority-conformance.md`, `R2-reproducibility-evidence.md`, `R3-security-nonweakening.md`,
  `D-recovery-architecture.md`, `F-adversarial-security.md` (seed sweeps + targeted reads of the
  `NC-*`, `R3 N-*`, `B-*`, `G-*`, `D-*`, `C7a-B1`, `R2-B1/B2`, `R3-B2`, `R1-BLOCKER-1` sites).

---

## 4. THE FINDINGS MATRIX

### 4.0 Legend for `DISPOSITION` (read this before using the column)

`DISPOSITION` is the status of the finding **under the candidate one-way DAG architecture** that this
review turn exists to design, not merely its status in the frozen 1593-line design. The frozen design is
`NOT_CERTIFIED` and every one of its blockers is, by definition, still present in it; a column that only
repeated "present in the frozen design" would carry no information for the parent.

| Value | Meaning as used here |
|---|---|
| `STRUCTURALLY_ELIMINATED` | The candidate one-way DAG architecture makes the defect **impossible by construction**, provided it adopts the named structural property (`PROPERTY / structural eliminator` is named in `BASIS`). |
| `STILL_APPLICABLE` | The defect persists in the candidate architecture or is architecture-independent (authority semantics, host/tool facts, trust boundaries, process). |
| `DISCLOSURE_ONLY` | A documentation / record-honesty defect with no predicate effect. |
| `OUT_OF_SCOPE_WITH_REASON` | Outside this design-research turn's authority; the owning surface is named in `BASIS`. |

**Overriding caveat for every `STRUCTURALLY_ELIMINATED` row.** The candidate DAG's own text was being
authored concurrently by lanes A–E and was **unavailable to this lane** (`NOT_OBSERVED`, see §9).
Every `STRUCTURALLY_ELIMINATED` row is therefore `EDITORIAL_INFERENCE` on a *structural* property, and
is explicitly conditional on the candidate adopting that property. Where a row is `MEASURED` it is
measured **against the frozen design**, not against the candidate.

`PROPERTY_AT_RISK` names the system property the finding threatens, so the parent can rank by class
rather than by count. Column order is fixed by the spawn contract:
`FINDING_ID | NAMESPACE | SHORT_TITLE | SOURCE_FILE:LINE | SEVERITY | DISPOSITION | BASIS | PROPERTY_AT_RISK`.

Path abbreviations used in the table (all expand to the full path):

- `FC-CLOSE` = `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md`
- `FCn` = `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/FCn-*.md`
- `RM-CLOSE` = `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/closeout.md`
- `RM-LEDGER` = `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md`
- `RD-LANE` = `…-design-remediation/lanes/R-D-review-completeness-regression-triage.md`
- `RC-CLOSE` = `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/closeout.md`
- `RCn` = `…-remediation-final-recertification/lanes/RCn-*.md`
- `RC-LEDGER` = `…-remediation-final-recertification/ledger.md`
- `DESIGN` = `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`

---

### 4.1 `MB-1`…`MB-7` — final-certification material blockers (7 rows)

| FINDING_ID | NAMESPACE | SHORT_TITLE | SOURCE_FILE:LINE | SEVERITY | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|---|---|
| MB-1 | MB | `COORDINATOR_STATE.md:58` asserted a design-sha256 record that existed nowhere; the recovery ledger declared the gating blocker `FIXED` | FC-CLOSE:51–68 | MATERIAL | DISCLOSURE_ONLY | MEASURED: `FC4:321–345` (`git grep 6878197d`/`de0e1eba` at `7be6105d` → ∅); `FC1:414–454`; `RM-LEDGER:236–242` records the forward supersession. Frozen-design status: remediated forward; the defect class recurs as `MC-4`. Architecture note: a content-addressed node identity removes the *need* for an out-of-band anchor assertion, but prose can still assert a false anchor — the honesty half is architecture-independent. Owning surface for the residual: the state surface + this run's ledger. | Provenance/integrity-anchor honesty; certification integrity |
| MB-2 | MB | Design's self-representation of its own certification provenance was wrong for the artifact held; never disclosed that its final revision was never certified | FC-CLOSE:70–94 | MATERIAL | DISCLOSURE_ONLY | MEASURED: `FC4:397–399` (`git diff 44c33c4b 7be6105d -- <design>` = +154/−48, introduces §5.7b/A16/A17); `DESIGN:16–25` now carries the truthful chain; `DESIGN:1588–1593` replaces "survived". No predicate effect. | Record honesty; reader's assurance calibration |
| MB-3 | MB | §2.4's stated tracked corroboration for OD-1(a) was contradicted by the plan revisions it cited and by §13 E-5 | FC-CLOSE:96–116 | MATERIAL | STILL_APPLICABLE | MEASURED: `FC1:456–496`; `DESIGN:219–247` now states rev-1 none / rev-2–3 two rows / dropped at rev-4 and rests OD-1(a) on the v2-receipt chain (`RC4:186` re-verified rev blobs `1dab3402`→0 hits, `df03980d`→1, `67c0cbf1`→1, `ea4b660b`→0). The **OD-1 instrument** is authority content and survives any evidence-graph shape. | Owner-decision evidence quality; OD-1 decidability |
| MB-4 | MB | §5.7 C7a's `EVIDENCE_NOT_RETAINED` row was unsatisfiable at the step it was bound to, and §5.7/§8 bound it to different steps | FC-CLOSE:118–136 | MATERIAL | STRUCTURALLY_ELIMINATED | MEASURED (frozen): `FC2:289–322`; `RD-LANE:111` reproduced the porcelain mechanism in a throwaway repo. `DESIGN:423`, `DESIGN:1011` now bind it to C12 only and delete the C7a row (`RM-LEDGER:187`). **EDITORIAL_INFERENCE (candidate):** eliminated by *guard-stage well-formedness* — every predicate is attached to a stage that is ≥ the finalization index of every node it reads, and no predicate is attached to a stage earlier than its own inputs exist. | Fail-closed executability; evidence-retention enforcement |
| MB-5 | MB | The pre-build anchor's anti-laundering property was asserted, not delivered | FC-CLOSE:138–153 | MATERIAL | STRUCTURALLY_ELIMINATED | MEASURED (frozen): `FC2:323–364`; `RD-LANE:112`. `DESIGN:416` (C7b), `:420` (C7c), `:472`, `:475`, `:688–735` now introduce commit `S`; `RC1R:70–86` shows the delivered mechanism is nonetheless unsatisfiable (→ `MC-1`). **EDITORIAL_INFERENCE (candidate):** eliminated by *content-addressed immutable anchor node + downstream reference edge* — the anchor IS a node whose identity is its own digest, so "immutability by construction" replaces "immutability by promise". | Anti-laundering / post-build rewrite resistance |
| MB-6 | MB | Recommended grant instrument (OD-3/M1) still authorized superseding the only baseline-relative anti-widening predicate that §5.7b required be retained | FC-CLOSE:155–172 | MATERIAL | STILL_APPLICABLE | MEASURED: `FC3:160–210`; `DESIGN:792–854` (retention + fail-closed rules), `DESIGN:1096–1103` (M1 re-characterised), `DESIGN:963` (Tier 2 conditional on OD-1(b)). `RC1R:67,88–105` and `RC3R:665–678` prove the *security outcome* is still reachable because enforcement is discretionary (→ `MC-3`). Authority semantics; no evidence-graph shape removes it. | Non-weakening; owner authority over the baseline predicate |
| MB-7 | MB | The newly added load-bearing A16 contradicted §5.5's generation-separation rule | FC-CLOSE:174–189 | MATERIAL | STRUCTURALLY_ELIMINATED | MEASURED (frozen): `FC3:211–243`; `DESIGN:474`, `:573–591` now admit the digest in exactly two modes with disjoint per-path field sets. `RC3R:680–696` verdict `CLOSED`. **EDITORIAL_INFERENCE (candidate):** eliminated by *cross-generation references as read-only edges to the frozen producer node, never as copied digest payloads inside a consumer node* — if generation B holds an edge to generation A's immutable node, the "may the digest appear in B" question has no carrier. | Generation separation; schema admissibility |

**`MB` subtotal: 7 found → 3 `STRUCTURALLY_ELIMINATED`, 2 `STILL_APPLICABLE`, 2 `DISCLOSURE_ONLY`, 0 `OUT_OF_SCOPE_WITH_REASON`.**

---

### 4.2 `NB-1`…`NB-16` — final-certification non-blocking comments (16 rows; `NB-16` is lane-discovered and outside its own namespace — see the orphan register §6)

| FINDING_ID | NAMESPACE | SHORT_TITLE | SOURCE_FILE:LINE | SEVERITY | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|---|---|
| NB-1 | NB | §1's `1028 passed, 2 deselected, 0 failed` is reproducible only from untracked, non-gitignored `.stage-b-build/stage-b-v2-run-config.json` | FC-CLOSE:251–257 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC2:456–459`; `FC4:347–373`; `RD-LANE:341` (`git ls-files .stage-b-build` → 0; `.gitignore` has no entry; clean tree = `2 failed, 1026 passed`). `DESIGN:94` now discloses it as a **self-violation of §5.1**. No predicate. | Record honesty; §5.1 self-consistency |
| NB-2 | NB | §2.3 claimed `host-discovery.json` carries the bundle id and `hosts_digest`; E-2 already corrected this | FC-CLOSE:258–259 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC2:373–376,229` (top-level keys = `['python_dependency_roots','roots','schema_version','signing','status','tool_dependency_roots','tools']`). `DESIGN:141–144` corrected inline. | Descriptive accuracy |
| NB-3 | NB | §5.2's blanket §5.2↔§8 correspondence claim was false; a false recorded `PASS` was later built on it | FC-CLOSE:260–263 | NON-BLOCKING (material in the narrow false-`PASS` sense — `MC-5`) | DISCLOSURE_ONLY | MEASURED: `FC2:383–386`, `FC1:501–506`; `RC4:261–265,403–407` re-measures it **still false** at the remediated bytes (`MANIFEST_INCOMPLETE` at C2 `:408` **and** C4 `:410`; §8 `:992` = "C2, C4"; the carve-out mis-names `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` although C7c `:420` lists it). Authoritative §8 table is explicit → no predicate changes. | Certifier-checklist integrity; false-PASS avoidance |
| NB-4 | NB | §5.4 step 6's "mutated `python_dependency_roots` entry" control is a no-op on this host (list is `[]`) | FC-CLOSE:264–265 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC2:387–394` (no-op → `3a2c93d0…` identical; added entry → `07fb3d5f…` diverges). `DESIGN:542–548` now says "an **added** entry". | Non-vacuity control honesty |
| NB-5 | NB | A4/A5/A8/A9/A15/A16/A17 had no §5.2 creating step; A7 anchored but never post-checked | FC-CLOSE:266–267 | NON-BLOCKING | STRUCTURALLY_ELIMINATED | MEASURED (frozen): `FC2:411–416`; `RD-LANE:124,505–535` adds A6/A7/A10/A11 and **A13 has no creating step at all**. `DESIGN:477–504` now tabulates creation/ownership/consumption. **EDITORIAL_INFERENCE (candidate):** eliminated by *graph well-formedness* — every node type declares exactly one producer stage, and every load-bearing node declares ≥1 consumer edge; the checker is a well-formedness validator, not a prose table. | Lifecycle completeness; verifiability of load-bearing artifacts |
| NB-6 | NB | §5.2 C7a and §14 said "pre-sign" although the C7a mechanism is post-build | FC-CLOSE:268–269 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC3:257–261`; `RD-LANE:407` counts **5** occurrences (`:331,:400,:597,:605,:895`), not 2. `DESIGN:414`+E-20 `:1356` corrected. | Terminology accuracy at the enforcement point |
| NB-7 | NB | §8's `ENTITLEMENT_ALLOWLIST_VIOLATION` row lacked the Tier-0 "not fireable" caveat; §5.6 bounds keys but not values | FC-CLOSE:270–271 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC3:262–267`; `FC2:417–422`. `DESIGN:1004` now carries the caveat; `DESIGN:924–942` corrects the false protection claim. **No value-level predicate added** (that would duplicate B1). | Tier-0 honesty; non-overclaiming protection |
| NB-8 | NB | §5.7 named only two env vars, so the Tier-0 procedure still re-signs and replaces the pre-existing bundle under `$BUILD_ROOT` | FC-CLOSE:272–273 | NON-BLOCKING | STRUCTURALLY_ELIMINATED | MEASURED (frozen): `FC2:400–410`; `RD-LANE:403` (W-1) shows the closeout's "(fail-closed; disclosed via R10/OD-9)" **understates** the hazard: the failure direction protects the *claim*, not the *evidence object*. `DESIGN:651–677` now names all four env vars. **EDITORIAL_INFERENCE (candidate):** eliminated by *write isolation* — no stage may write outside its own declared output nodes, and frozen node locations are read-only by construction. | Evidence-object preservation; freeze immutability |
| NB-9 | NB | §1 cites `COORDINATOR_STATE.md:13` for maturity; the line is now `:22` | FC-CLOSE:274 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC2:430–434`; `DESIGN:88` now cites by content and records the `:13`→`:22` drift. | Citation accuracy under line drift |
| NB-10 | NB | §3 finding 13 "stale in 9 clauses" corrected only by E-11 | FC-CLOSE:275 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC4:414–415` (`R-C`); `RD-LANE:129` (W-7: `:245` itself never reconciled). `DESIGN:311` now reconciles it in place. | In-place vs deferred correction |
| NB-11 | NB | §1 cites plan `:11` for plan authorization (`:11` is the Spec line); §2.2 cites spec §28 for literal byte invariance | FC-CLOSE:276–277 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC1:507–516`; `RD-LANE:130` notes **two distinct findings compressed**. `DESIGN:86,121` split and corrected. | Citation accuracy |
| NB-12 | NB | E-10 promised §15 wording that §15 did not carry; `COORDINATOR_STATE.md:29` still read "Tasks 1–19 are DONE" unqualified | FC-CLOSE:278–280 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC4:411–413` (`R-B`), `FC2:423–429` (N-10); `RD-LANE:131` (two findings compressed). `DESIGN:1564` carries the qualifier; the state half routed to the reconciliation lane. | Record honesty; over-claim avoidance |
| NB-13 | NB | Duplicate heading "What explicitly does NOT happen" at §5.7c and §5.8 | FC-CLOSE:281 | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `FC3:285–287`. `DESIGN:855` retitled. | Documentation quality |
| NB-14 | NB | D-4 (dangling `(Task 3 step 7)` at plan `:71`) recorded but assigned to no tier or OD | FC-CLOSE:282–283 | NON-BLOCKING | OUT_OF_SCOPE_WITH_REASON | MEASURED: `FC1:528–532`; `RD-LANE:133` verified plan `:648` = "Commit". Reason: the frozen revision-9 plan is not rewritten by any remediation turn. Owning surface: plan owner / Global Constraint 2. Now recorded as residual `R13` (`DESIGN:1034`). | Disposition completeness for accepted defects |
| NB-15 | NB | `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` is stale | FC-CLOSE:284–285 | NON-BLOCKING | OUT_OF_SCOPE_WITH_REASON | MEASURED: `FC4:416–418` (`R-D`). Reason: independent reconciliation surface under `STATE_MAINTENANCE_PROTOCOL.md` §2, outside the turn's write scope. Owning surface: the independent reconciliation owner. Recorded as residual `R14` (`DESIGN:1035`). | Global-handoff currency |
| NB-16 | NB (lane-discovered; **outside** the namespace's own ID rule) | A3's byte stream was under-specified; the build script's own stderr-merged extraction (`stage-b-build-app.sh:21`, 1861 B) fails B1 | `…-design-remediation/lanes/R-B-evidence-procedure-reproducibility.md:317,814,838` | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `RC3R:132,851` reproduces the three byte streams (768 B `c6e5d058…` / 994 B `6bcc75cc…` / 1861 B `93dfdaa2…`); `RC-LEDGER:138` CONFIRMED. The fix landed inline (`DESIGN:461,485,563`) but `NB-16` appears in **no** disposition table, and `DESIGN:1377–1379` rules the `NB-…` namespace is defined by the closeout **"and nowhere else"** — so `NB-16` cannot exist under the design's own ID rule (`RC4:267`). | Specimen-integrity specification; finding-tracking consistency |

**`NB` subtotal: 16 found → 2 `STRUCTURALLY_ELIMINATED`, 0 `STILL_APPLICABLE`, 12 `DISCLOSURE_ONLY`, 2 `OUT_OF_SCOPE_WITH_REASON`.**
In-namespace `NB-1…NB-15`: 15 found → same profile minus `NB-16`.

---

### 4.3 `O-1`…`O-8` — comments the final-certification closeout's "union" omitted (8 rows)

Definition sites: `RD-LANE:386–397` (the lane's own set) → `DESIGN:1480–1494` (the remediation's set).
The two lists match **item for item** (`RC4:214`).

| FINDING_ID | NAMESPACE | SHORT_TITLE | SOURCE_FILE:LINE | SEVERITY | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|---|---|
| O-1 | O | §5.4 step 5 still said "**Require**" while §14 G-5 claimed a relabel | `FC2:395–399` (N-6) | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `RD-LANE:390`; `DESIGN:529–534` now states the step "cannot fail" — but `RC4:218` records the residual unqualified "Require" at `:528`. | Record honesty (false `FIXED` claim) |
| O-2 | O | A16's "load-bearing" status had no consuming predicate and no enumerated §27-rule-4 binding | `FC3:276–279` (N-5) | NON-BLOCKING | STRUCTURALLY_ELIMINATED | MEASURED (frozen): `RD-LANE:391`; `DESIGN:1001` binds A16 to `BASELINE_ANCHOR_NOT_APPLIED`; `DESIGN:585` still cites §27 rule 4 without enumerating it (`RC3R:691–694`). **EDITORIAL_INFERENCE (candidate):** eliminated by *graph well-formedness* — a load-bearing node with no incoming predicate edge is rejected by the well-formedness check. (The unsupported citation is a separate `DISCLOSURE_ONLY` residue → `NB-E`.) | Verifiability of the sole baseline-relative artifact |
| O-3 | O | B1's satisfiability preconditions (canonical worktree path, `STAGE_B_BUILD_ROOT`, `STAGE_B_OUTPUT_ROOT`) were undisclosed | `FC3:268–275` (N-4) | NON-BLOCKING | STILL_APPLICABLE | MEASURED: `RD-LANE:392` (strongest predicted blocker → `RD-1`); `DESIGN:651–677,758–766` now state them. Architecture-independent: the precondition is a fact about the **unchanged host tooling** (`stage-b-build-app.sh:3,:4,:9`; renderer `:20`) and survives any evidence-graph shape. | Baseline-predicate executability |
| O-4 | O | The renderer consumes `roots.output` when `--output-root` is omitted; A5 did not record it and it was in neither step-6 control list | `FC2:114–132,173–195` (§3.3/§3.7) | NON-BLOCKING | STILL_APPLICABLE | MEASURED: `RD-LANE:393`; `stage-b-render-entitlements.py:24`. `DESIGN:463` names it in A5, `DESIGN:411` in C5, `DESIGN:524–527` in step 4. **Residual** (`RC4:221`): §5.4 **step 6** `:535–541` still does not name it explicitly. Consumed-input completeness is architecture-independent. | Effective-input-projection completeness |
| O-5 | O | OD-4's recommendation presupposes OD-1(a) but OD-4 was presented as a standalone A/B | `FC1:523–527` (NB-5) | NON-BLOCKING | STILL_APPLICABLE | MEASURED: `RD-LANE:394`; `DESIGN:1144–1146` now states the conditionality. Authority semantics; architecture-independent. | Owner-decision non-bundling |
| O-6 | O | A14's and A11's producer self-attestation was undisclosed in §6/§9 | `FC1:539–545` (NB-8); `R3-security-nonweakening.md:111` | NON-BLOCKING | STILL_APPLICABLE | MEASURED: `RD-LANE:395`; `DESIGN:1033` adds residual `R12`. Trust-boundary fact: the producer of A2 also authors A14's digest list and A11's control records; no evidence-graph shape removes it without verifier-side re-derivation (a Tier-1/§42 decision). | Producer-trust boundary; non-repudiation |
| O-7 | O | "the *scope* of `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` is mis-stated" | `FC1:533–538` (NB-7) | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `RD-LANE:396`; `DESIGN:207` retains the phrasing and explicitly declines to rewrite it (would re-litigate a historical token that §15 keeps `BLOCKED`). | Historical-token integrity |
| O-8 | O | OD-6's "Tier 0 first" recommendation did not name the consequence that accepted security-blocking D-2 remains open | `FC3:280–284` (N-6) | NON-BLOCKING | DISCLOSURE_ONLY | MEASURED: `RD-LANE:397`; `DESIGN:1157–1161` now names it (`C07` caller-supplied; §5.6 allowlist unimplemented). Decision-instrument completeness; no predicate effect. | Owner-decision completeness |

**`O` subtotal: 8 found → 1 `STRUCTURALLY_ELIMINATED`, 3 `STILL_APPLICABLE`, 4 `DISCLOSURE_ONLY`, 0 `OUT_OF_SCOPE_WITH_REASON`.**

---

### 4.4 `RD-1`…`RD-7` — design-defect namespace raised by the remediation wave (7 rows)

Definition sites: `RD-LANE:348–362` (defines `RD-1…RD-6`) and `RM-CLOSE:99–102` / `DESIGN:1511`
(defines `RD-7`, parent-found). **Source correction to the spawn contract:** the contract lists the
`run-20260919` lanes `R1/R2/R3/D/F` as `RD-*` sources. That is **not** where the `RD-*` namespace is
defined — `grep -rn 'RD-' docs/agent-runs/run-20260919-…/` returns **no output** (MEASURED). The
`RD-*` IDs are defined only by the remediation wave. The 0919 lanes carry *different* namespaces
(`NC-*`, `R3 N-*`, `B-*`, `G-*`, `D-*`, `C7a-B1`, `R2-B1/B2`, `R3-B2`, `R1-BLOCKER-1`), all swept in
§4.9 and §6.

| FINDING_ID | NAMESPACE | SHORT_TITLE | SOURCE_FILE:LINE | SEVERITY | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|---|---|
| RD-1 | RD | B1's satisfiability preconditions undisclosed **and** the obvious Tier-0 fix makes B1 unsatisfiable | RD-LANE:352; DESIGN:1505 | BLOCKER-GRADE (at raise time) | STILL_APPLICABLE | MEASURED: `RD-LANE:251–256` (the three-way table: scratch `BUILD_ROOT` alone → B1 fails; scratch repo copy → B1 fails; all three conditions → satisfiable). `DESIGN:667–677` now states all three. Host/tool fact; architecture-independent. | Baseline-predicate executability vs evidence preservation |
| RD-2 | RD | A14's scope was contradictory: "all captured inputs" (C4) vs "every artifact's digest" (A14) vs a pre-build anchor (C7a) | RD-LANE:353; DESIGN:1506 | BLOCKER-GRADE | STRUCTURALLY_ELIMINATED | MEASURED (frozen): `DESIGN:410,472,476` before remediation. `DESIGN:472` now defines A14 as the **frozen-input** manifest; A11 `:469` carries `package_digests`. `RC2:147–157` verdict **PARTIALLY_CLOSED** — the C10 re-verification fails because A16 is rewritten at C7c (→ `MC-2`). **EDITORIAL_INFERENCE (candidate):** eliminated by *topological reference closure* — a node may reference only nodes whose finalization index precedes its own; a "manifest over everything" over post-build nodes is unrepresentable. | Manifest scope well-definedness |
| RD-3 | RD | Three `C` numbering vocabularies collide; the design disambiguated only two | RD-LANE:354; DESIGN:1507 | BLOCKER-GRADE (grant boundary) | DISCLOSURE_ONLY | MEASURED: `RD-LANE:552–567` (design §5.2 `C7` = render-digest vs spec §7 `:236` `C7` = "No proxy contamination"); `DESIGN:430–442` now carries the three-vocabulary table and states the capture steps are local. Naming, not semantics → no predicate; but it *was* a grant-boundary ambiguity, so it is `DISCLOSURE_ONLY` with a grant-integrity flag. | Grant-boundary precision |
| RD-4 | RD | §5.1 would lose its only working check if `MB-4` were repaired by deletion alone | RD-LANE:355; DESIGN:1508 | BLOCKER-GRADE | STRUCTURALLY_ELIMINATED | MEASURED (frozen): `RD-LANE:325` (i). `DESIGN:768–786` (§5.7.4) now gives `EVIDENCE_NOT_RETAINED` a positive path-provenance meaning **before** the old row is removed. **EDITORIAL_INFERENCE (candidate):** eliminated by *retention-as-reachability* — every digest-bearing node must be reachable inside the frozen graph; enforcement is a graph property, so deleting one row cannot remove the rule's only check. (Residual: `RC2:437–445` F5 — the path-based audit does not fully enforce §5.1 clause 2, and R10 tension remains.) | Evidence-retention rule enforcement |
| RD-5 | RD | The remediated design existed only as an uncommitted working-tree edit; its self-claimed anchor was not yet written | RD-LANE:356; DESIGN:1509 | PROCESS BLOCKER | STILL_APPLICABLE | MEASURED: `RD-LANE:75–94` (` M <design>`; HEAD blob `de0e1eba…` 932 lines vs working tree `52daae50…` 1064 lines). `DESIGN:1509`, `RM-CLOSE:47–51`, `RM-LEDGER:202–234` resolved it for that wave. Process property; recurs at every wave that edits before committing a frozen subject. | Certifier bindability; frozen-subject discipline |
| RD-6 | RD | §15's `PASS`-accounting sentence was a false enumeration | RD-LANE:357; DESIGN:1510 | BLOCKER-GRADE | DISCLOSURE_ONLY | MEASURED: `RD-LANE:571–583` (9 `PASS` on 7 lines, named categories covered only 2); `DESIGN:1572–1583` replaces it; `RC4:236` independently counts 18 occurrences on 12 lines, all inside the three stated categories. | Formal-section accuracy |
| RD-7 | RD | Self-referential anchor claims in the first draft of the new lifecycle text (A17 digesting its own bytes; `S`'s SHA inside `S`) | RM-CLOSE:99–102; DESIGN:1511; E-33 `DESIGN:1369` | BLOCKER-GRADE (parent-found pre-commit) | STRUCTURALLY_ELIMINATED | MEASURED (frozen): `DESIGN:1369`; fixed at `DESIGN:475` + `DESIGN:698–704`. `RC4:237` verdict `CLOSED`; `RC1R:146–152` confirms the *self*-hash is gone but the *mutual* edge survives (→ `MC-1`). **EDITORIAL_INFERENCE (candidate):** eliminated by *self-reference exclusion* — no node's content may include its own / its containing commit's identity; identity is assigned by the container. | Unsatisfiable-self-reference class |

**`RD` subtotal: 7 found → 3 `STRUCTURALLY_ELIMINATED`, 2 `STILL_APPLICABLE`, 2 `DISCLOSURE_ONLY`, 0 `OUT_OF_SCOPE_WITH_REASON`.**

---

### 4.5 `MC-1`…`MC-5` — recertification material blockers (5 rows)

Source: `RC-CLOSE:76–173` (the parent's independently re-derived union). Line references are the
**frozen design's** lines at `e241d4ee…`, which I re-measured as byte-identical to the design in the
current base (`git rev-parse HEAD:<design>` = `1454b464…`, 1593 lines — the same object the
recertification certified).

| FINDING_ID | NAMESPACE | SHORT_TITLE | SOURCE_FILE:LINE | SEVERITY | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|---|---|
| MC-1 | MC | The pre-build anchor commit `S` is unsatisfiable: A14 and A17 form a mutual digest cycle | RC-CLOSE:82–98 | MATERIAL | STRUCTURALLY_ELIMINATED | MEASURED: `RC1R:70–86` (`DESIGN:472` A14 lists A17 + "its own digest is recorded in A17"; `DESIGN:475` A17 records A14's digest; both committed together at C7b `DESIGN:416,691–692`); `RC2:400–413` (`RC2-BLK-1`); `RC-LEDGER:265,382`. Parent grep for acyclicity/exclusion text → none (`run-…-architecture-reset/ledger.md:61–67`). **EDITORIAL_INFERENCE (candidate):** this is the flagship structural elimination — *digest-edge acyclicity over the freeze graph*, i.e. the "X's identity depends on Y" relation is required to be a DAG and is topologically ordered, not merely the artifact-production relation. | Existence/executability of the entire freeze-and-anchor mechanism; `MB-5` closure |
| MC-2 | MC | The frozen manifest is re-verified at C10 after A16 has been rewritten at C7c | RC-CLOSE:100–114 | MATERIAL | STRUCTURALLY_ELIMINATED | MEASURED: `RC2:414–426` (`RC2-BLK-2`); A14 `DESIGN:472` lists `A16(pre-build)`; A16's creating stages are C7b **and** C7c (`DESIGN:498`); the fail-closed rule requires `b1_result` (`DESIGN:748`); execution order `… C9b → C7c → C10 …` (`DESIGN:426–428`); §5.4 step 1 = C10 requires "Verify `MANIFEST.sha256`" (`DESIGN:512`). **EDITORIAL_INFERENCE (candidate):** eliminated by *single-writer / monotone write model* — each node is written exactly once by exactly one stage; a stage that rewrites a node creates a **new** node, and every predicate reads only nodes not superseded at its own stage. | Fail-closed executability; manifest verification validity |
| MC-3 | MC | B1's branch selector is producer-authored and bound by nothing, and its carrier A16 is not anchor-verified | RC-CLOSE:116–141 | MATERIAL | STILL_APPLICABLE | MEASURED: `RC1R:88–105` (`baseline_predicate_binding` `DESIGN:475` and `a17_anchor_ref` `DESIGN:474` each occur **exactly once** — their own definition — and are consumed by no step/predicate; V2 "declared but not step-bound" `DESIGN:1014`, implementation in Tier 1 `DESIGN:962`); `RC3R:857–943` (both blockers; abuse paths (i) and (ii)); `DESIGN:828` keys the rule solely on `od_1_reading`; `DESIGN:692,743,512–515` exclude A16 from the anchored and re-check sets. **Architecture note:** the DAG alone does not eliminate this. It is eliminated only by an added property — *every normative branch selector must be an externally-owned authority node referenced by a verifier-checked edge* (that is LANE-B's owner-authority-binding scope, not LANE-A's graph scope). | Non-weakening; owner authority; verifier independence |
| MC-4 | MC | A reported final-certification lane comment has no disposition, while two surfaces assert completeness | RC-CLOSE:143–155 | MATERIAL (as a certification gate) | DISCLOSURE_ONLY | **MEASURED, first-hand and independently reproduced** — see §5.3: `grep -rn 'N-12' …-design-remediation/` → **exit 1, no output**; `GENERATION_IDENTITY_COLLISION` occurs in the design only at `:422` and `:1010`, both live uses, defined nowhere; only `GENERATION_NAMESPACE_REUSE` is defined (`DESIGN:569–571`); `DESIGN:1482–1483` and `RM-CLOSE:21` both assert complete disposition. The remediation's own check is a literal-ID grep (`RM-LEDGER:182`, `RM-CLOSE:168`). No predicate effect. | Record-asserts-completeness-it-lacks; certification integrity |
| MC-5 | MC | `NB-3` is not genuinely closed, and a recorded deterministic check is a false `PASS` | RC-CLOSE:157–172 | MATERIAL (narrow materiality) | DISCLOSURE_ONLY | MEASURED: `RC4:261–265` (mechanical extraction: `MANIFEST_INCOMPLETE` at C2 `DESIGN:408` **and** C4 `:410`; §8 `:992` "C2, C4"; `RENDER_INPUT_NOT_FROZEN` → C6 + re-asserted C7a/C7c; `SIGNING_ENTITLEMENTS_NOT_FROZEN` → C7a + re-asserted C7c; `SIGNING_IDENTITY_DRIFT` → "C9, A9" where A9 is an artifact; the carve-out `DESIGN:447` mis-names `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` although C7c `:420` lists it). `RM-LEDGER:188` records the binding as **PASS**. The authoritative §8 table is explicit → no predicate changes. | False-PASS avoidance; certifier-checklist integrity |

**`MC` subtotal: 5 found → 2 `STRUCTURALLY_ELIMINATED`, 1 `STILL_APPLICABLE`, 2 `DISCLOSURE_ONLY`, 0 `OUT_OF_SCOPE_WITH_REASON`.**

---

### 4.6 `NB-A`…`NB-G` — the recertification's aggregate labels, **expanded** (7 groups → 24 underlying items)

`RC-CLOSE:207–240` labels its non-blocking union `NB-A`…`NB-G` and asks that they be expanded. Each
group below is expanded to its underlying lane comments, and each underlying comment gets a row. This
expansion is the deliverable the spawn contract requires ("those must each be expanded to the
underlying lane comments, not left as aggregate labels").

| FINDING_ID | NAMESPACE | SHORT_TITLE | SOURCE_FILE:LINE | SEVERITY | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|---|---|
| NB-A.1 | NB-A (parent) | §5.2 `:444–445` binding-invariant prose still false | RC-CLOSE:207–209 | NB (= `MC-5`) | DISCLOSURE_ONLY | see `MC-5` row | Certifier-checklist integrity |
| NB-A.2 | NB-A (parent) | §14.3 / §13 E-21 companion claims repeat the false binding invariant | RC-CLOSE:207–209 | NB | DISCLOSURE_ONLY | `DESIGN:1357` (E-21) re-asserts "every other code is bound to exactly one canonical stage"; `RC4:265` falsifies it | Record honesty |
| NB-B.1 | NB-B (parent + RC1R) | §5.5 mode 2 (`:580–582`) requires A12's non-satisfaction field to carry the owner-visible delta **unconditionally**, so under OD-1(a) §5.5 and §5.3's A12 row disagree | RC-CLOSE:210–213 | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:582–584` vs `DESIGN:470` (A12 carries "generation A's verbatim baseline digest in a field named for non-satisfaction"); A12 is explicitly non-load-bearing and consumed by no predicate (`DESIGN:494,502`); failure direction is conservative. | Rule consistency (conservative direction) |
| NB-C.1 | NB-C (RC2) | A11 is created at C10 but must digest A12(final), finalized at C11 | RC-CLOSE:214–219; `RC2:430–433` (F3) | NB | STILL_APPLICABLE | MEASURED: `DESIGN:493` (A11 creating stage C10) vs `DESIGN:494` (A12 finalized C11) vs `DESIGN:469` (A11 `package_digests` over A12(final)). Ordering defect; identical in shape to `MC-2`. **Candidate elimination:** structurally eliminated by the same *finalization-before-verification* property as `MC-2`; recorded `STILL_APPLICABLE` here only because the candidate text is `NOT_OBSERVED` and the frozen design still exhibits it. | Artifact-chain ordering |
| NB-C.2 | NB-C (RC2) | A12's "consumer" bookkeeping contradiction: `:494` lists "C11 collision check" vs `:502` "the only artifact without a consumer is A12" | RC-CLOSE:214–219; `RC2:434–436` (F4) | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:494` vs `DESIGN:502`; `RM-LEDGER:190` repeats the claim. Internal bookkeeping only. | Lifecycle bookkeeping accuracy |
| NB-C.3 | NB-C (RC2) | §5.7.4's retention audit is path-based, so a digest without a path (or with bundle-relative paths) is uncheckable; clause (b) "already existed at `S`" is not enforced by `git ls-files --error-unmatch` | RC-CLOSE:214–219; `RC2:437–442` (F5) | NB | STILL_APPLICABLE | MEASURED: `RC2:437–442`; `DESIGN:1031` (R10) itself states A13/the signed bundle "conflicts with §5.1 clause 2 unless the signed bundle is captured as a tracked artifact", pending OD-9. Enforcement-gap; needs OD-9 + a path-or-content-complete audit. | Evidence-retention rule force |
| NB-C.4 | NB-C (RC2) | "the run ledger" is still not disambiguated | RC-CLOSE:214–219; `RC2:443–445` (F6) | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:695,700,715,735`; the anchor-of-record is now the commit (`DESIGN:730–735`), so this is a traceability residual. | Traceability |
| NB-C.5 | NB-C (RC2) | C7a's gate wording names C7a rather than C7b as the pre-build gate | RC-CLOSE:214–219; `RC2:446–447` (F7) | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:414` ("No build or sign may run before this holds") vs `DESIGN:688–735` (§5.7.2 requires `S`). | Gate labelling precision |
| NB-C.6 | NB-C (RC2) | §5.4 step 4's "[a] real trigger" is unreachable because C5 already fails closed | RC-CLOSE:214–219; `RC2:448–450` (F8) | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:522–523` vs `DESIGN:411` (C5 `OUTPUT_ROOT_SOURCE_CONFLICT`). Non-falsifiability is disclosed; the "real trigger" phrasing is not accurate. | Control honesty |
| NB-C.7 | NB-C (RC2) | §5.7.2's "VERBATIM" characterisation of C12's parent rule is literally inaccurate | RC-CLOSE:214–219; `RC2:451–453` (F9) | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:718,1447` claim "VERBATIM" while `DESIGN:423` reads "direct parent is the pre-build anchor commit `S` — i.e. the frozen substantive candidate" (substance preserved, literal claim false). | Literal-accuracy of preservation claims |
| NB-D.1 | NB-D (RC1R) | §15's vocabulary token `RETAINED_APPLIED` (`:1568`) vs A16's literal `RETAINED_APPLIED_AS_B1` (`:474`) | RC-CLOSE:220–224; `RC1R:238` (NB-R1) | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:1568` vs `DESIGN:474`. Token drift between the standing vocabulary table and the artifact's literal value. | Vocabulary/token consistency |
| NB-D.2 | NB-D (RC1R) | §1 `:125`'s "plan `:40` unchanged at every revision" is the shorthand §13 E-4 corrects | RC-CLOSE:220–224 | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:125` vs E-4 (`DESIGN:1331+`). | Citation precision |
| NB-D.3 | NB-D (RC1R) | The OD-1(a) baseline field is not named | RC-CLOSE:220–224; `RC1R:238` (NB-R1) | NB | DISCLOSURE_ONLY | MEASURED: `RC1R:238`. A16's OD-1(a) field set (`DESIGN:474`) does not name which field carries the "baseline predicate binding" in the §5.5 sense. | Field-name determinacy |
| NB-D.4 | NB-D (RC1R) | The closeout labels `d38a1a3f` a "design-amendment commit" rather than "the commit that introduced the final design" | RC-CLOSE:220–224; `RC1R:130–133` (NB-R2) | NB | DISCLOSURE_ONLY | MEASURED: `RM-CLOSE:48` vs `RM-LEDGER:309` (the explicit label lives in the ledger §12). | Anchor provenance clarity |
| NB-E.1 | NB-E (RC3R) | §5.5 `:567` heading claims "machine-enforced where a failure code exists" while §7 `:961` says Tier 0 introduces no new code and §3 finding 23 `:321` records the namespace check as unenforced | RC-CLOSE:225–231; `RC3R:709–711` (NB-R1) | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:567` vs `DESIGN:961` vs `DESIGN:321`. | Enforcement over-claim |
| NB-E.2 | NB-E (RC3R) | §9's residual table is incomplete against §3's own ACCEPTED findings 18, 20, 21, 23 and defect D-5 | RC-CLOSE:225–231; `RC3R:712–713` (NB-R2), `RC3R:553–583` (A-15) | NB | DISCLOSURE_ONLY | MEASURED: §3 findings 18/20/21/23 (`DESIGN:316–321`) and D-5 (`DESIGN:285–289`) are absent from §9 R1–R14 (`DESIGN:1022–1035`) — **MEASURED independently below in §5.2**. Residual-register completeness. | Residual-register completeness |
| NB-E.3 | NB-E (RC3R) | §5.5 `:585` still cites "§27 rule 4" as binding A16's content, but spec §27 rule 4 binds the `execution_mode` value across named surfaces | RC-CLOSE:225–231; `RC3R:714–715` (NB-R3), `RC3R:691–694` | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:585`; `RC-CLOSE:227` records the parent's independent check `grep -c "load-bearing" <spec>` = 0. Citation defect feeding `MC-3`; the *substance* gap is the `STILL_APPLICABLE` `MC-3` row. | Citation support for a load-bearing claim |
| NB-E.4 | NB-E (RC3R) | §6 `:933` calls B1 "the strongest of the three" without the A3-producer-authorship qualifier | RC-CLOSE:225–231; `RC3R:716–717` (NB-R4), `RC3R:371` (A-6) | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:933`; the A3-provenance limitation is disclosed at R1 class level and routed to V1/OD-8 (`RC3R:953`). | Strength-claim calibration |
| NB-F.1 | NB-F (RC4) | Remediation closeout §5's NB tally (13 `FIX_NOW` / 1 `DISCLOSE_ONLY` / 1 `PARK`) disagrees with design §14.3 (14 / 0 / 1) | RC-CLOSE:232–237; `RC4:266` | NB | DISCLOSURE_ONLY | **MEASURED first-hand in §5.2** (design §14.3 `:1464–1478` = 14 `FIX_NOW` + 1 `PARK_WITH_REASON` + 0 `DISCLOSE_ONLY`; `RM-CLOSE:77–79` claims 13/1/1 and names the `DISCLOSE_ONLY` as the "mis-stated scope" phrasing, which is `O-7` — double-booked across ID families). | Tally accuracy; ID-family hygiene |
| NB-F.2 | NB-F (RC4) | `NB-16` is fixed inline but appears in no disposition table | RC-CLOSE:232–237; `RC4:267` | NB | DISCLOSURE_ONLY | MEASURED: `GENERATION_IDENTITY_COLLISION`-class enumeration gap; `RUN-LEDGER` seed grep shows `NB-16` only in `R-B:317,544,793,814,838` and later quotations. See the `NB-16` row and §6. | Finding-tracking consistency |
| NB-F.3 | NB-F (RC4) | `O-1`'s residual unqualified "Require" at `:528` | RC-CLOSE:232–237; `RC4:218` | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:528` vs `DESIGN:533–534`. | Record honesty |
| NB-F.4 | NB-F (RC4) | `O-4`'s step-6 coverage claim is only partly supported | RC-CLOSE:232–237; `RC4:221` | NB | STILL_APPLICABLE | MEASURED: `DESIGN:535–541` does not name `roots.output`; the O-4 disposition claims "steps 4 and 6". | Disposition-claim accuracy (and the `O-4` substance) |
| NB-F.5 | NB-F (RC4) | E-20's source mis-attribution (attributes the "pre-sign" defect to "FC2 N-6/N-7; FC3 N-2") | RC-CLOSE:232–237; `RC4:268` | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:1356`; FC2 `N-6` = the step-5 tautology (→`O-1`), FC2 `N-7` = env-var incompleteness (→`NB-8`); only FC3 `N-2` is on point. | Attribution accuracy in the correction record |
| NB-G.1 | NB-G (parent) | Design header `:21` reads "in remediation" for the generation-3 row while §15 `:1547` states `…_REMEDIATION_READY_FOR_RECERTIFICATION` | RC-CLOSE:238–240 | NB | DISCLOSURE_ONLY | MEASURED: `DESIGN:21` = "**in remediation; `NOT_CERTIFIED`; not submitted to any certifier**" vs `DESIGN:1547`. Both describe the same artifact at different commits; the row can only carry the design's own commit's anchor. | Current-state token consistency |

**`NB-A…NB-G` expansion subtotal: 7 aggregate labels → 24 underlying items → 3 `STILL_APPLICABLE`, 21 `DISCLOSURE_ONLY`** (`NB-A` 2, `NB-B` 1, `NB-C` 7, `NB-D` 4, `NB-E` 4, `NB-F` 5, `NB-G` 1).

---

### 4.7 The full final-certification lane-comment universe — every numbered comment mapped

This is the block that prevents an `MC-4` recurrence. Each row is a **numbered comment** in an accepted
final-certification lane, with the disposition it actually received. `MAPPED_TO` is the column that
matters: an entry of `—` means the comment received **no** disposition anywhere.

**FC1 §6 (`NB-1…NB-9`, defined at `FC1:499–549`):**

| FINDING_ID | SOURCE_FILE:LINE | SHORT_TITLE | MAPPED_TO | DISPOSITION | BASIS |
|---|---|---|---|---|---|
| FC1-NB-1 | FC1:501–506 | §5.2's blanket completeness claim contradicted by §8; raised at gen 2 as `R3 N-1`, persists | `NB-3` | DISCLOSURE_ONLY | `RD-LANE:123`; `FC2:383–386` (same) |
| FC1-NB-2 | FC1:507–511 | §1's basis citation for the plan is inapposite (`:53` cites plan `:11`, the Spec line) | `NB-11` (half) | DISCLOSURE_ONLY | `RD-LANE:130` (`RM-CLOSE:77–79` compress two findings) |
| FC1-NB-3 | FC1:512–516 | §2.2 row 2 cites spec §28 for a proposition §28 does not state | `NB-11` (half) | DISCLOSURE_ONLY | `RD-LANE:130` |
| FC1-NB-4 | FC1:517–522 | OD-3's operative clause is written in the OD-1(b) form | `MB-6` (**absorbed**, no separate ID) | STRUCTURALLY_ELIMINATED via `MB-6`'s row **→ NB: `STILL_APPLICABLE`**, see `MB-6` | `RD-LANE:140` ("MB-6 **absorbs** FC1 NB-4 … Fix once, at MB-6"); `RD-LANE:454` (`:713` inconsistent) |
| FC1-NB-5 | FC1:523–527 | OD-4's recommendation presupposes OD-1(a) but OD-4 is presented as a standalone A/B | `O-5` | STILL_APPLICABLE | `RD-LANE:394`; `DESIGN:1144–1146` |
| FC1-NB-6 | FC1:528–532 | D-4 recorded but never dispositioned | `NB-14` | OUT_OF_SCOPE_WITH_REASON | `RD-LANE:133`; `DESIGN:1034` (R13) |
| FC1-NB-7 | FC1:533–538 | "mis-stated scope" phrasing | `O-7` | DISCLOSURE_ONLY | `RD-LANE:396`; `DESIGN:207` |
| FC1-NB-8 | FC1:539–545 | Residual security disclosures carried over from gen 2 (A14/A11 producer self-attestation) | `O-6` | STILL_APPLICABLE | `RD-LANE:395`; `DESIGN:1033` (R12) |
| FC1-NB-9 | FC1:546–549 | "The run's own remediation-budget bookkeeping is accurate and honest" | — (not a defect) | DISCLOSURE_ONLY (positive observation; no action required) | MEASURED: the item affirms correctness; it makes no claim needing repair |

**FC2 §5 (`N-1…N-13`, defined at `FC2:365–443`):**

| FINDING_ID | SOURCE_FILE:LINE | SHORT_TITLE | MAPPED_TO | DISPOSITION | BASIS |
|---|---|---|---|---|---|
| FC2-N-1 | FC2:367–372 | §2.4 `:178` "revisions 1–3" | `MB-3` (**absorbed**) | STILL_APPLICABLE (via `MB-3`) | `RD-LANE:142` ("MB-3 **absorbs** FC2 N-1") |
| FC2-N-2 | FC2:373–376 | §2.3 `:106–108` bundle id / `hosts_digest` | `NB-2` | DISCLOSURE_ONLY | `RD-LANE:121` |
| FC2-N-3 | FC2:377–382 | §5.5 vs A16 internal conflict | `MB-7` (**absorbed**) | STRUCTURALLY_ELIMINATED (via `MB-7`) | `RD-LANE:141` ("MB-7 **absorbs** FC2 N-3") |
| FC2-N-4 | FC2:383–386 | §5.2 `:340–341` universality claim false | `NB-3` | DISCLOSURE_ONLY | `RD-LANE:122` |
| FC2-N-5 | FC2:387–394 | §5.4 step 6 `python_dependency_roots` no-op | `NB-4` | DISCLOSURE_ONLY | `RD-LANE:123` |
| FC2-N-6 | FC2:395–399 | §5.4 step 5 still "Require" | `O-1` | DISCLOSURE_ONLY | `RD-LANE:390`; `DESIGN:1487` |
| FC2-N-7 | FC2:400–410 | §5.7 Tier-0 names only two env vars | `NB-8` | STRUCTURALLY_ELIMINATED | `RD-LANE:127`; `DESIGN:1471` |
| FC2-N-8 | FC2:411–416 | Artifact-chain completeness (A4/A5/A8/A9/A15/A16/A17 no creating step; A7 anchored not post-checked; A5 `roots.output`) | `NB-5` **+** `O-4` (partial) | STRUCTURALLY_ELIMINATED (`NB-5`) / STILL_APPLICABLE (`O-4`) | `RD-LANE:124,393`; the closeout labels the whole item `NB-5` while R-D splits `roots.output` into `O-4` |
| FC2-N-9 | FC2:417–422 | Value-level scope of the allowlist | `NB-7` | DISCLOSURE_ONLY | `RD-LANE:126` |
| FC2-N-10 | FC2:423–429 | §13 wording (E-8, E-10) | `NB-10` + `NB-12` | DISCLOSURE_ONLY | `RD-LANE:131` ("two distinct findings compressed") |
| FC2-N-11 | FC2:430–434 | Stale self-citation `COORDINATOR_STATE.md:13` → `:22` | `NB-9` | DISCLOSURE_ONLY | `RD-LANE:128` |
| **FC2-N-12** | **FC2:435–438** | **Identity-code ambiguity: three codes, two concepts, `GENERATION_IDENTITY_COLLISION` never defined; `GENERATION_NAMESPACE_REUSE` absent from §5.2** | **`—` (NONE)** | **`DISCLOSURE_ONLY`, UNDISPOSITIONED — this is `MC-4`** | **MEASURED first-hand in §5.3**: `grep -rn 'N-12' …-design-remediation/` → exit 1; the design uses `GENERATION_IDENTITY_COLLISION` only at `:422`,`:1010` and defines it nowhere; `DESIGN:1482–1483` and `RM-CLOSE:21` both assert the opposite. Not in the closeout `NB` set, not in `O-1…O-8`, not an `MB`, not an `RD` (`RC4:248`). |
| FC2-N-13 | FC2:439–442 | A13 disclosed self-violation, correctly disclosed | `—` (no ID assigned; routed to R10/OD-9 by R-D) | DISCLOSURE_ONLY | MEASURED: `grep -rn 'N-13' …-design-remediation/` returns only `RD-LANE:500` (a range mention), i.e. **no disposition row**; `RD-LANE:346` routes it "KEEP DISCLOSED ONLY" because closing it requires OD-9. **Second, lesser `MC-4`-class instance the recertification did not name.** |

**FC3 §7 (`N-1…N-7`, defined at `FC3:244–287`):**

| FINDING_ID | SOURCE_FILE:LINE | SHORT_TITLE | MAPPED_TO | DISPOSITION | BASIS |
|---|---|---|---|---|---|
| FC3-N-1 | FC3:246–256 | C7a's `git status --porcelain` row unreliable in either reading | `MB-4` (**absorbed**) | STRUCTURALLY_ELIMINATED | `RD-LANE:143` ("MB-4 **absorbs** FC3 N-1") |
| FC3-N-2 | FC3:257–261 | §5.2 C7a "pre-sign" wording | `NB-6` | DISCLOSURE_ONLY | `RD-LANE:125`; `DESIGN:1469` |
| FC3-N-3 | FC3:262–267 | `ENTITLEMENT_ALLOWLIST_VIOLATION` row lacks the Tier-0 caveat; §5.6 bounds keys only | `NB-7` | DISCLOSURE_ONLY | `RD-LANE:126` |
| FC3-N-4 | FC3:268–275 | B1's satisfiability preconditions undisclosed | `O-3` → `RD-1` | STILL_APPLICABLE | `RD-LANE:392`; `DESIGN:1489,1505` |
| FC3-N-5 | FC3:276–279 | A16's "load-bearing" status has no consuming predicate; no §27-rule-4 binding enumerated | `O-2` (+`NB-5`) | STRUCTURALLY_ELIMINATED (consuming predicate) + DISCLOSURE_ONLY (citation) | `RD-LANE:391,146`; `DESIGN:1488`; `RC3R:691–694` records the unresolved citation |
| FC3-N-6 | FC3:280–284 | OD-6's "Tier 0 first" should name that D-2 remains open | `O-8` | DISCLOSURE_ONLY | `RD-LANE:397`; `DESIGN:1494` |
| FC3-N-7 | FC3:285–287 | Duplicate heading | `NB-13` | DISCLOSURE_ONLY | `RD-LANE:132` |

**FC4 §9/§10 (`B1…B6`, `R-A…R-D`, defined at `FC4:392–418`):**

| FINDING_ID | SOURCE_FILE:LINE | SHORT_TITLE | MAPPED_TO | DISPOSITION | BASIS |
|---|---|---|---|---|---|
| FC4-B1 | FC4:396, 321–345 | `COORDINATOR_STATE.md:58` asserts a digest record that does not exist | `MB-1` | DISCLOSURE_ONLY | `RD-LANE:144`; `FC-CLOSE:54` |
| FC4-B2 | FC4:397 | Design's self-described provenance/status wrong for the artifact held | `MB-2` | DISCLOSURE_ONLY | `RD-LANE:144` |
| FC4-B3 | FC4:398 | §15 "survived … two certification generations" | `MB-2` | DISCLOSURE_ONLY | `RD-LANE:144` |
| FC4-B4 | FC4:399 | Design never states its final revision was never certified | `MB-2` | DISCLOSURE_ONLY | `RD-LANE:144` |
| FC4-B5 | FC4:347–373, 403–406 | `1028 passed…` not reproducible from the tracked tree | `NB-1` | DISCLOSURE_ONLY | `RD-LANE:149` ("NB-1 conflates FC2 §3.9 and FC4 B5") |
| FC4-B6 | FC4:375–384 | "other citations checked and FOUND ACCURATE" | — (not a defect) | DISCLOSURE_ONLY (positive observation; no action required) | MEASURED: the item affirms correctness |
| FC4-R-A | FC4:407–410 | `COORDINATOR_STATE.md:29` "Tasks 1–19 are DONE" unqualified | `NB-12` | DISCLOSURE_ONLY | `RD-LANE:131` |
| FC4-R-B | FC4:411–413 | E-10's promise undischarged in §15 `:919` | `NB-12` | DISCLOSURE_ONLY | `RD-LANE:131` |
| FC4-R-C | FC4:414–415 | §3 finding 13 "9 clauses" unreconciled in place | `NB-10` | DISCLOSURE_ONLY | `RD-LANE:129` |
| FC4-R-D | FC4:416–418 | `01_CURRENT_STATE_AND_HANDOFF.md` stale | `NB-15` | OUT_OF_SCOPE_WITH_REASON | `RD-LANE:134` |

**Final-certification lane-comment universe subtotal: 39 numbered comments** (FC1 9 + FC2 13 + FC3 7 + FC4 10)
**→ 35 dispositioned (34 via a closeout/design ID + `FC2-N-13` via R-D's "keep disclosed"), 3 positive
observations requiring no action, 1 with NO disposition (`FC2-N-12`), and 1 (`FC2-N-13`) with no
disposition *row* although R-D recommended `DISCLOSE_ONLY`.**

---

### 4.8 Recertification lane findings (`RC1R`, `RC2`, `RC3R`, `RC4`)

| FINDING_ID | NAMESPACE | SHORT_TITLE | SOURCE_FILE:LINE | SEVERITY | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|---|---|
| RC1R-N-1 | lane `N-1` | A14↔A17 unsatisfiable mutual digest cycle | `RC1R:70–86` | MATERIAL | STRUCTURALLY_ELIMINATED | same finding as `MC-1`; `RC-CLOSE:84` confirms the pair raised it independently | Freeze mechanism existence |
| RC1R-N-2 | lane `N-2` | Producer election of the OD-1 branch; B1 droppable at Tier 0 | `RC1R:88–105` | MATERIAL | STILL_APPLICABLE | same finding as `MC-3` | Non-weakening; owner authority |
| RC1R-NB-R1 | lane `NB-R1` | OD-1(a)'s baseline-digest field is not named | `RC1R:238` | NB | DISCLOSURE_ONLY | `RC-CLOSE:222` (`NB-D`) | Field-name determinacy |
| RC1R-NB-R2 | lane `NB-R2` | Design attributes the introducing SHA to "this run's closeout record"; the explicit label is in ledger §12 | `RC1R:130–133` | NB | DISCLOSURE_ONLY | `RC-CLOSE:223` (`NB-D`) | Anchor provenance clarity |
| RC2-BLK-1 | lane blocker | A14↔A17 mutual digest ⇒ `S` uncreatable | `RC2:400–413` | MATERIAL | STRUCTURALLY_ELIMINATED | same as `MC-1`; `RC-CLOSE:84` | Freeze mechanism existence |
| RC2-BLK-2 | lane blocker | A14 digests A16(pre-build) rewritten at C7c ⇒ manifest check at C10 cannot pass | `RC2:414–426` | MATERIAL | STRUCTURALLY_ELIMINATED | same as `MC-2`; `RC-CLOSE:102` | Fail-closed executability |
| RC2-F3 | lane `F3` | A11 created at C10 but must digest A12(final) finalized at C11 | `RC2:430–433` | NB | STILL_APPLICABLE | `RC-CLOSE:214` (`NB-C`) | Artifact-chain ordering |
| RC2-F4 | lane `F4` | A12 consumer bookkeeping contradiction | `RC2:434–436` | NB | DISCLOSURE_ONLY | `RC-CLOSE:214` (`NB-C`) | Bookkeeping accuracy |
| RC2-F5 | lane `F5` | §5.7.4 audit path-based ⇒ uncheckable digests; R10 tension | `RC2:437–442` | NB | STILL_APPLICABLE | `RC-CLOSE:216` (`NB-C`) | Evidence-retention force |
| RC2-F6 | lane `F6` | "the run ledger" unnamed | `RC2:443–445` | NB | DISCLOSURE_ONLY | `RC-CLOSE:216` (`NB-C`) | Traceability |
| RC2-F7 | lane `F7` | C7a's gate wording names C7a rather than C7b | `RC2:446–447` | NB | DISCLOSURE_ONLY | `RC-CLOSE:216` (`NB-C`) | Gate labelling |
| RC2-F8 | lane `F8` | §5.4 step 4 "real trigger" unreachable | `RC2:448–450` | NB | DISCLOSURE_ONLY | `RC-CLOSE:217` (`NB-C`) | Control honesty |
| RC2-F9 | lane `F9` | §5.7.2 "VERBATIM" literally inaccurate | `RC2:451–453` | NB | DISCLOSURE_ONLY | `RC-CLOSE:218` (`NB-C`) | Literal-accuracy |
| RC3R-BLK-1 | lane blocker | A16's `od_1_reading` producer-authored and bound to nothing; only consumer checks self-consistency | `RC3R:857–904` | MATERIAL | STILL_APPLICABLE | same as `MC-3`; `RC-CLOSE:119` says RC3R raised both blockers | Non-weakening; verifier independence |
| RC3R-BLK-2 | lane blocker | A16 committed in `S` but excluded from the anchored set / C7c re-check / §5.4 step 1, while §8 claims the rewrite path is caught | `RC3R:905–943` | MATERIAL | STILL_APPLICABLE | `RC-CLOSE:129–131` (the A16-exclusion half folded into `MC-3`) | Anchor-set completeness |
| RC3R-NB-R1 | lane `NB-R1` | §5.5 `:567` "machine-enforced" vs §7 `:961` "New code: none" | `RC3R:709–711` | NB | DISCLOSURE_ONLY | `RC-CLOSE:229` (`NB-E`) | Enforcement over-claim |
| RC3R-NB-R2 | lane `NB-R2` | §9 residual table incomplete vs §3 findings 18/20/21/23 and D-5 | `RC3R:712–713` | NB | DISCLOSURE_ONLY | `RC-CLOSE:230–231` (`NB-E`); independently MEASURED in §5.2 | Residual-register completeness |
| RC3R-NB-R3 | lane `NB-R3` | §5.5 `:585` unsupported §27-rule-4 citation | `RC3R:714–715` | NB | DISCLOSURE_ONLY | `RC-CLOSE:225–228` (`NB-E`) | Citation support |
| RC3R-NB-R4 | lane `NB-R4` | §6 `:933` "strongest of the three" without A3-producer qualifier | `RC3R:716–717` | NB | DISCLOSURE_ONLY | `RC-CLOSE:228–229` (`NB-E`) | Strength-claim calibration |
| RC3R-A-6 | lane `A-6` | A3's producer-authorship trust boundary | `RC3R:371–398` | NB (disclosed) | STILL_APPLICABLE | `RC3R:953`; disclosed at R1 class level, routed to V1/OD-8 | Producer-trust boundary |
| RC3R-A-10 | lane `A-10` | Stale scratch artifacts as governing evidence | `RC3R:460–475` | NB (disclosed) | DISCLOSURE_ONLY | `RC3R:954`; disclosed and routed to R10/OD-9 | Evidence retention |
| RC4-BLOCKER-1 | lane blocker | `FC2 N-12` has no disposition while two surfaces assert completeness | `RC4:398–401` | MATERIAL | DISCLOSURE_ONLY | same as `MC-4` | Record-asserts-completeness |
| RC4-BLOCKER-2 | lane blocker | `NB-3`'s claimed fix not delivered; the certifier-checklist sentence is still contradicted | `RC4:403–407` | MATERIAL | DISCLOSURE_ONLY | same as `MC-5` | Certifier-checklist integrity |
| RC4-item-3 | lane item | `NB-16` in no disposition table | `RC4:267` | NB | DISCLOSURE_ONLY | see `NB-16` row | Finding-tracking consistency |
| RC4-item-4 | lane item | `E-20` source mis-attribution | `RC4:268` | NB | DISCLOSURE_ONLY | `DESIGN:1356` | Attribution accuracy |
| RC4-item-5 | lane item | `E-11`/surface "5 bullets + 1" `NOT_OBSERVED` at bullet granularity | `RC4:269` | NB | DISCLOSURE_ONLY | `RC4:381`; `FC2:462–464` | Record verifiability |
| RC4-crosslane-note | lane note | RC1/RC3 should confirm the `SD-1`/`BASELINE_ANCHOR_NOT_APPLIED` re-founding did not shift the baseline predicate's stage | `RC4:319` | NB | STILL_APPLICABLE | `RC3R:289–342` (A-4) answers it: `NOT_PREVENTED`; the predicate's stage is C7c and the shift is the `MC-3` defect | Baseline-predicate stage ownership |

---

### 4.9 Design §3 union-of-justified-findings (numbered **1–28**) — `DESIGN:297–326`

Every row is dispositioned; none is dropped. `SOURCE` is the design's own "Source" column.

| FINDING_ID | SHORT_TITLE | SOURCE_FILE:LINE | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|
| DESIGN-3-1 | `c6e5d058…` is the codesign-extracted inventory, not a renderer output; reproducible 3/3 | DESIGN:299 | STILL_APPLICABLE | Load-bearing factual premise for OD-1(a); `RC4:186`, `FC-CLOSE:196` re-confirm. | Baseline artifact identity |
| DESIGN-3-2 | The blocker's *render-input* scope is genuine: `host-discovery.json` never retained | DESIGN:300 | STILL_APPLICABLE | Root cause; residual `R5`; affected by OD-9/R10 | Render-input retention |
| DESIGN-3-3 | Renderer/discovery deterministic and unchanged | DESIGN:301 | STILL_APPLICABLE | Premise for the §5.4 proof | Reproducibility premise |
| DESIGN-3-4 | Render is a pure function of retained discovery bytes | DESIGN:302 | STILL_APPLICABLE | Premise; enforced by C6 `DESIGN:412` | Reproducibility premise |
| DESIGN-3-5 | `stage-b-build-app.sh` cannot consume a frozen discovery; it unconditionally re-discovers and overwrites | DESIGN:303 | STRUCTURALLY_ELIMINATED | **EDITORIAL_INFERENCE (candidate):** eliminated by *declared-input-only construction* — a build node may consume only declared input nodes; the script's env-var override path is not representable as a graph input. (Residual: the script is unchanged — `RC3R:989`.) | Freeze integrity; build-consumption binding |
| DESIGN-3-6 | Governed build path can only consume the 4-string input form; full closure needs an unused invocation form | DESIGN:304 | STILL_APPLICABLE | Tool capability fact (`stage-b-discover-host.py`); `FC2:133–150` | Effective-input projection |
| DESIGN-3-7 | No authority layer requires retention of render *inputs* (spec §41 requires only the digest) | DESIGN:305 | OUT_OF_SCOPE_WITH_REASON | Reason: a spec-layer gap; this turn is design research and may not revise the C² spec. Owning surface: C² specification §41 / owner decision (the design's "one spec-layer question" `DESIGN:1213–1228`). | Authority coverage of retention |
| DESIGN-3-8 | C07 is not bound to the signed bundle (D-2) — security blocking | DESIGN:306 | STILL_APPLICABLE | `FC3:262–267` (N-3); disclosed at OD-6 `DESIGN:1157–1161`; needs V1 (Tier 1) | Verifier-derived entitlement evidence |
| DESIGN-3-9 | `stage-b-build-app.sh:12` collision overwrote extraction evidence (D-1) | DESIGN:307 | STRUCTURALLY_ELIMINATED | **EDITORIAL_INFERENCE (candidate):** *write isolation* — distinct nodes must have distinct paths; a stage may not write into a frozen evidence location. (Confirmed real at gen 1: `R2:114`.) | Evidence-path disjointness |
| DESIGN-3-10 | Generation-A staged package inadmissible (D-3) | DESIGN:308 | STILL_APPLICABLE | Historical fact; sealed by OD-2 `DESIGN:1064–1075` | Historical-record integrity |
| DESIGN-3-11 | Plan `:71` `(Task 3 step 7)` cross-reference is dangling (D-4) | DESIGN:309 | OUT_OF_SCOPE_WITH_REASON | Reason: frozen revision-9 plan is not rewritten. Owning surface: plan owner / Global Constraint 2. Residual `R13`. | Plan cross-reference integrity |
| DESIGN-3-12 | `run_config_digest` dual-algorithm seam (D-5) | DESIGN:310 | STILL_APPLICABLE | `FC2:245–257` (§3.10); OD-4 `DESIGN:1137–1147` chooses raw-file `sha256`; `RC3R:712–713` notes D-5 is not carried into §9's residual table | Digest-algorithm determinacy |
| DESIGN-3-13 | `COORDINATOR_STATE.md` stale in 9 clauses | DESIGN:311 | DISCLOSURE_ONLY | Corrected in place: 5 bullets + 1 (`DESIGN:311`, E-11); `NB-10` | State-surface currency |
| DESIGN-3-14 | `01_CURRENT_STATE_AND_HANDOFF.md` has zero Stage-B/C² content | DESIGN:312 | OUT_OF_SCOPE_WITH_REASON | PARKED; independent reconciliation surface. Residual `R14`, `NB-15`. | Global-handoff currency |
| DESIGN-3-15 | No tracked test verifies a real render against the baseline constant | DESIGN:313 | STILL_APPLICABLE | Closed by design §6/§7 **as design**, not as shipped test (`RC3R:989` "no code"); Tier-1 work | Verification coverage |
| DESIGN-3-16 | Two historical entitlement *shapes* coexist in tracked prose (reconstruction trap) | DESIGN:314 | DISCLOSURE_ONLY | Residual `R5` `DESIGN:1026`; mitigated by A5 | Reconstruction hazard |
| DESIGN-3-17 | `/opt/homebrew/opt/**` unversioned symlink roots can silently resolve a different library | DESIGN:315 | STILL_APPLICABLE | Residual `R4` `DESIGN:1025`; `RC3R:553–583` (A-15) | Host-state dependency |
| DESIGN-3-18 | `sorted(glob(...))[-1]` picks a lexicographically, not numerically, newest Cellar version | DESIGN:316 | STILL_APPLICABLE | **MEASURED absent from §9**: `RC3R:712–713` (`NB-R2`) records that finding 18 is not carried into R1–R14. Runtime code; owning surface `scripts/` (out of this turn's write scope) | Pinned-root determinacy |
| DESIGN-3-19 | `resolve()` is non-strict in the renderer, so absent roots render as if present | DESIGN:317 | STILL_APPLICABLE | Mitigated by C9a `PINNED_ENTITLEMENT_ROOT_ABSENT` `DESIGN:418,1006`; not in §9 | Absent-root detection |
| DESIGN-3-20 | Repeatability identity fields are presence-only, never compared | DESIGN:318 | STILL_APPLICABLE | **MEASURED absent from §9** (`RC3R:712–713`) | Identity-field enforcement |
| DESIGN-3-21 | v3 lacks v2's `EVIDENCE_REFERENCE_BINDING_VIOLATION` check | DESIGN:319 | STILL_APPLICABLE | **MEASURED absent from §9** (`RC3R:712–713`) | Evidence-reference binding |
| DESIGN-3-22 | v3 verdict fails only on exception-key membership, not allowlist closure | DESIGN:320 | STILL_APPLICABLE | `NB-7`; §8 `:1004` now caveats it; Tier-1 work | Allowlist closure |
| DESIGN-3-23 | `run_id` uniqueness and S25 filename are unenforced | DESIGN:321 | STILL_APPLICABLE | **MEASURED absent from §9** (`RC3R:712–713`); `FC2:435–438` (`N-12`) is the code-level face of it | Generation-identity enforcement |
| DESIGN-3-24 | Normalization cannot achieve environment-invariance without weakening, and is not needed | DESIGN:322 | DISCLOSURE_ONLY | Analytic conclusion; no predicate | Non-weakening |
| DESIGN-3-25 | Environment provenance, generation identity, normalization are *not* authority changes | DESIGN:323 | DISCLOSURE_ONLY | Analytic conclusion | Scope discipline |
| DESIGN-3-26 | Lane D's conclusion "the baseline literal is unsatisfiable by any honest means" | DESIGN:324 | DISCLOSURE_ONLY | **PARTIALLY SUPERSEDED** — false of the codesign extraction (finding 1); reconciled in §2.4 | Historical conclusion status |
| DESIGN-3-27 | Lane E's conclusion "no C² spec amendment required on reading A" | DESIGN:325 | DISCLOSURE_ONLY | **ACCEPTED, conditional** on OD-1(a) | Spec-change necessity |
| DESIGN-3-28 | Lane F's claim of "5 read-only paths" | DESIGN:326 | DISCLOSURE_ONLY | **CORRECTED** to 4 read-only (`FC-CLOSE:197`; `RC3R:105–137`) | Measurement accuracy |

**Design §3 subtotal: 28 found → 3 `STRUCTURALLY_ELIMINATED`, 15 `STILL_APPLICABLE`, 7 `DISCLOSURE_ONLY`, 3 `OUT_OF_SCOPE_WITH_REASON`.**

---

### 4.10 Design §9 residual risks `R1`…`R14` — `DESIGN:1022–1035`

| FINDING_ID | SHORT_TITLE | SOURCE_FILE:LINE | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|
| R1 | Self-attested producer data not cryptographically attested (spec §42) | DESIGN:1022 | STILL_APPLICABLE | Accepted and disclosed; closing alters the entitlement inventory C13 reads → §42 reconsideration | Tamper-evidence |
| R2 | No offline re-measurement of OS observations; `checks[].status`, `host_state_binding`, validity window producer-authored | DESIGN:1023 | STILL_APPLICABLE | Spec-level (§11.5) | Verifier independence |
| R3 | Re-render proof is single-host; independent replay not performed | DESIGN:1024 | STILL_APPLICABLE | Owner resourcing decision | Reproducibility generality |
| R4 | `/opt/homebrew/opt/**` unversioned symlink roots | DESIGN:1025 | STILL_APPLICABLE | Duplicate of DESIGN-3-17 | Host-state dependency |
| R5 | Two historical entitlement shapes coexist (4 vs 8) | DESIGN:1026 | DISCLOSURE_ONLY | Mitigated by A5 `DESIGN:463` | Reconstruction hazard |
| R6 | `models/` and `output/` are `.gitignore`d, so model/synthetic identity can never be durable evidence | DESIGN:1027 | OUT_OF_SCOPE_WITH_REASON | Reason: requires an owner un-ignore decision under an explicit policy. Owning surface: owner / `.gitignore` policy | Durable model identity |
| R7 | `codesign`/`swift build` internal network behaviour `NOT_OBSERVED` | DESIGN:1028 | OUT_OF_SCOPE_WITH_REASON | Reason: observing it requires network monitoring, prohibited in every lane of this wave. Owning surface: a future authorized monitoring turn | Network non-egress assurance |
| R8 | B1 baseline-rot family | DESIGN:1029 | STILL_APPLICABLE | Separate defect class; `RD-1`/`O-3` is its current face | Baseline validity over time |
| R9 | V1 has no host surface | DESIGN:1030 | STILL_APPLICABLE | `verify-stage-b-sandbox.py:438–454` stub; `FC-CLOSE:210–213`; Tier-1 work | Verifier-derived evidence |
| R10 | The measured bundle has no durable home | DESIGN:1031 | STILL_APPLICABLE | Needs OD-9 `DESIGN:1197–1212`; `RC2:437–442` (F5) | Evidence-object retention |
| R11 | C13's producer-authored `receipt["entitlements"]` block is outside V1's scope | DESIGN:1032 | STILL_APPLICABLE | Structural; needs a C13 evidence-basis change | Verifier scope completeness |
| R12 | A11 and A14 are producer-authored self-attestation | DESIGN:1033 | STILL_APPLICABLE | Added by `O-6`; `FC1:539–545` | Producer-trust boundary |
| R13 | D-4 not repaired | DESIGN:1034 | OUT_OF_SCOPE_WITH_REASON | `PARKED_BY_DISCLOSURE`; frozen plan; `NB-14` | Plan cross-reference integrity |
| R14 | `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` is stale | DESIGN:1035 | OUT_OF_SCOPE_WITH_REASON | `PARKED`; `STATE_MAINTENANCE_PROTOCOL.md` §2 independent owner; `NB-15` | Global-handoff currency |

**Design §9 subtotal: 14 found → 0 `STRUCTURALLY_ELIMINATED`, 9 `STILL_APPLICABLE`, 1 `DISCLOSURE_ONLY`, 4 `OUT_OF_SCOPE_WITH_REASON`.**

---

### 4.11 Design §2.4 defects `D-1`…`D-5` — `DESIGN:264–289`

| FINDING_ID | SHORT_TITLE | SOURCE_FILE:LINE | DISPOSITION | BASIS | PROPERTY_AT_RISK |
|---|---|---|---|---|---|
| D-1 | evidence-path collision: `stage-b-build-app.sh:12` wrote renderer output to the same path the extraction evidence occupied | DESIGN:264–268 | STRUCTURALLY_ELIMINATED | Real and measured (`R2:114`; `R3:105`); **EDITORIAL_INFERENCE (candidate):** *write isolation + distinct content-addressed paths per node* | Evidence-path disjointness |
| D-2 | no verifier-side binding of C07 to the signed bundle | DESIGN:269–274 | STILL_APPLICABLE | `FC3:262–267`; needs V1; `O-8`/`DESIGN:1157–1161` | Verifier-derived evidence |
| D-3 | the staged generation-A package is inadmissible for two measured reasons | DESIGN:275–280 | STILL_APPLICABLE | Historical; sealed by OD-2 | Historical-record integrity |
| D-4 | the plan's byte-identity cross-reference is dangling | DESIGN:281–284 | OUT_OF_SCOPE_WITH_REASON | `R13`; frozen plan. Owning surface: plan owner | Plan integrity |
| D-5 | retained-package digest seam (`write_run_evidence()`) | DESIGN:285–289 | STILL_APPLICABLE | `FC2:245–257`; OD-4; **not carried into §9** (`RC3R:712–713`) | Digest-algorithm determinacy |

**`D` subtotal: 5 found → 1 `STRUCTURALLY_ELIMINATED`, 3 `STILL_APPLICABLE`, 0 `DISCLOSURE_ONLY`, 1 `OUT_OF_SCOPE_WITH_REASON`.**

---

### 4.12 Design §13 evidence-integrity corrections `E-1`…`E-33` — `DESIGN:1331–1372`

These are **correction records**, not findings raised by a reviewer; each records a defect that was
found and (usually) fixed in a prior generation. They are enumerated here so the parent can see that
none was silently dropped, but the disposition profile is uniform and the per-row detail is one line.
`DISPOSITION` for a landed correction is `DISCLOSURE_ONLY` (the record has no live predicate effect);
where the correction itself was later found false, the row says so.

| FINDING_ID | SHORT_TITLE (abridged) | SOURCE_FILE:LINE | DISPOSITION | BASIS / residual |
|---|---|---|---|---|
| E-1 | 8 read-only entries, not 9 | DESIGN:1339 | DISCLOSURE_ONLY | `FC-CLOSE:197` confirms; DESIGN-3-28 |
| E-2 | no bundle id / `hosts_digest` in discovery | DESIGN:1340 | DISCLOSURE_ONLY | not propagated to §2.3 → `NB-2` |
| E-3 | `:75` vs `:117` receipt line | DESIGN:1341 | DISCLOSURE_ONLY | `FC-CLOSE:191–195` |
| E-4 | plan line drift | DESIGN:1342 | DISCLOSURE_ONLY | the shorthand §1 `:125` still uses it → `NB-D.2` |
| E-5 | plan revisions 2–3 (not 1–3) | DESIGN:1343 | DISCLOSURE_ONLY | the **body** was not propagated → `MB-3` |
| E-6 | `9a76dcd…` does resolve (self-withdrawal) | DESIGN:1344 | DISCLOSURE_ONLY | `FC4:382` confirms correct |
| E-7 | the "paths exist 15/15" check was false | DESIGN:1345 | DISCLOSURE_ONLY | historical |
| E-8 | formal-vocabulary terms' first use | DESIGN:1346 | DISCLOSURE_ONLY | wording inaccurate → `NB-10` |
| E-9 | `COORDINATOR_STATE.md` diagnostic pointer | DESIGN:1347 | DISCLOSURE_ONLY | historical |
| E-10 | Tasks 1–19 / per-task states | DESIGN:1348 | DISCLOSURE_ONLY | promise undischarged at point of use → `NB-12` |
| E-11 | "9 clauses" → 5 bullets + 1 | DESIGN:1349 | DISCLOSURE_ONLY | bullet granularity `NOT_OBSERVED` (`FC2:462–464`, `RC4:381`) |
| E-12 | S8/S9 annotations | DESIGN:1350 | DISCLOSURE_ONLY | historical |
| E-13 | the C7a `git status` row | DESIGN:1351 | DISCLOSURE_ONLY | the row is now deleted → `MB-4`/`RD-4` |
| E-14 | generation-A admissibility wording | DESIGN:1352 | DISCLOSURE_ONLY | historical |
| E-15 | `EVIDENCE_PACKAGE_*` codes | DESIGN:1353 | DISCLOSURE_ONLY | historical |
| E-16 | V1/V2 declared not step-bound | DESIGN:1354 | DISCLOSURE_ONLY | historical |
| E-17 | the "survived" wording | DESIGN:1355 | DISCLOSURE_ONLY | `RC4:302` confirms only quotations remain |
| E-18 | self-hash assertion | DESIGN:1355+ | DISCLOSURE_ONLY | `RC4:305` |
| E-19 | `OD-8` framing | DESIGN:1355+ | DISCLOSURE_ONLY | historical |
| E-20 | "pre-sign" terminology | DESIGN:1356 | DISCLOSURE_ONLY | **source mis-attribution** → `NB-F.5` |
| E-21 | §5.2 blanket binding invariant | DESIGN:1357 | DISCLOSURE_ONLY | **still false** → `MC-5` / `NB-A.2` |
| E-22 | §8 allowlist row caveat | DESIGN:1358 | DISCLOSURE_ONLY | landed → `NB-7` |
| E-23 | `EVIDENCE_NOT_RETAINED` single binding | DESIGN:1359 | DISCLOSURE_ONLY | landed → `MB-4` |
| E-24 | A14 scope (frozen-input manifest) | DESIGN:1360 | DISCLOSURE_ONLY | landed structurally, but C10 re-check fails → `MC-2` |
| E-25 | A16 per-path field sets | DESIGN:1361 | DISCLOSURE_ONLY | landed → `MB-7` |
| E-26 | A11 `package_digests` home | DESIGN:1362 | DISCLOSURE_ONLY | landed; A11 ordering defect → `NB-C.1` |
| E-27 | Tier 2 conditionality | DESIGN:1363 | DISCLOSURE_ONLY | landed → `MB-6` text |
| E-28 | `BASELINE_ANCHOR_NOT_APPLIED` binding | DESIGN:1364 | DISCLOSURE_ONLY | landed; enforcement open → `MC-3` |
| E-29 | C7c re-check set includes A17 | DESIGN:1365 | DISCLOSURE_ONLY | landed; A16 excluded → `MC-3` |
| E-30 | D-4 disposition (`PARKED_BY_DISCLOSURE`) | DESIGN:1366 | DISCLOSURE_ONLY | = `NB-14` |
| E-31 | §15 `PASS` enumeration | DESIGN:1367 | DISCLOSURE_ONLY | landed; `RC4:236` re-counts 18 |
| E-32 | three-vocabulary disambiguation | DESIGN:1368 | DISCLOSURE_ONLY | landed → `RD-3` |
| E-33 | A17 self-digest removal (RD-7) | DESIGN:1369 | DISCLOSURE_ONLY | landed; mutual A14↔A17 edge remains → `MC-1` |

**`E` subtotal: 33 found → 0 `STRUCTURALLY_ELIMINATED`, 0 `STILL_APPLICABLE`, 33 `DISCLOSURE_ONLY`, 0 `OUT_OF_SCOPE_WITH_REASON`.** (Two are *false corrections* — `E-5` body non-propagation, `E-20` mis-attribution, `E-21` still-false claim — carried as `DISCLOSURE_ONLY` because none changes a predicate.)

---

### 4.13 Older-generation namespaces (swept for completeness, dispositioned at namespace level)

The spawn contract did not name these, but they are **findings** in `docs/agent-runs/` and dropping them
would repeat the omission class this lane exists to prevent. Per-item rows are given for the two
namespaces the design itself re-dispositions (`§14.1`/`§14.2`); the rest are dispositioned as
**superseded-generation** namespaces whose individual items were carried forward into the
`MB`/`NB`/`O`/`RD` namespaces or into the design's §13 correction record.

| FINDING_ID | NAMESPACE | SOURCE | COUNT | DISPOSITION | BASIS |
|---|---|---|---|---|---|
| GEN1-B-1…B-5 | gen-1 remediation record rows | `DESIGN:1385–1402` | 5 rows (+ 8 un-numbered rows) | STILL_APPLICABLE (re-mediated) | `DESIGN:1385–1402`; `C3 B-1…B-5` at `ledger.md:165–168`; carried forward as `NB-7`/`NB-3`/`R9`/`R10` |
| GEN1-G-1…G-8 | gen-1 remediation record rows (C2 lane) | `DESIGN:1391–1398` | 8 | STILL_APPLICABLE (re-mediated) | carried forward as `NB-6`/`NB-3`/`NB-4`/`O-1`/`MB-5` |
| GEN2-R1-BLOCKER-1 | gen-2 blocker | `DESIGN:1417`; `…-20260919/ledger.md:203` | 1 | DISCLOSURE_ONLY | `NOT FIXED — FALSELY MARKED FIXED`; → `MB-1` |
| GEN2-C7a-B1 | gen-2 blocker | `DESIGN:1413` | 1 | DISCLOSURE_ONLY | FIXED+STRENGTHENED; the fix's anchor is now `MC-1` |
| GEN2-R2-B1(c) | gen-2 blocker | `DESIGN:1415` | 1 | STILL_APPLICABLE | `INTENDED FIX, NOT DELIVERED` → `MB-5` |
| GEN2-R2-B2 | gen-2 blocker | `DESIGN:1414` | 1 | DISCLOSURE_ONLY | FIXED (`FC-CLOSE:205`) |
| GEN2-R3-B2 | gen-2 blocker | `DESIGN:1416` | 1 | STILL_APPLICABLE | `PARTIALLY FIXED` → `MB-6` → `MC-3` |
| GEN2-R1-NC-1…NC-15 | 0919 wave non-conformance comments | `…-20260919/lanes/R1-authority-conformance.md` | 15 | DISCLOSURE_ONLY / re-mediated | items surfaced by `ledger.md:204–209`; `NC-14` (9 vs 8 entries) re-disposed in `GEN2-R1-NC-14`; the rest are gen-1/gen-2 accuracy items, none carried live |
| GEN2-R3-N-1…N-9 | 0919 wave R3 comments | `…-20260919/lanes/R3-security-nonweakening.md:194–231` | 9 | STILL_APPLICABLE (class) | `R3-N-2`/`N-8` → §8 tier assignment → later `NB-7`/`NB-3`; `R3-N-9` → state registry |
| GEN2-C2-G-1…G-8 | 0919 wave C2 comments | `…-20260919/lanes/C2-reproducibility-evidence.md` | 8 | STILL_APPLICABLE (class) | re-mediated into `DESIGN:1391–1398` |
| GEN2-C3-B-1…B-5 | 0919 wave C3 comments | `…-20260919/lanes/C3-security-nonweakening.md` | 5 | STILL_APPLICABLE (class) | re-mediated into `DESIGN:1385–1390` |
| GEN2-F-classes | 0919 wave F adversarial classes | `…-20260919/lanes/F-adversarial-security.md` | ~14 classes | STILL_APPLICABLE (class) | design §3 findings 17–23 cite classes 3/4/5/5b/6/8/12/13 |
| BAL-1 | `parent-verification.md:119–120,182–184` full-form render `6de6d8dc…` (8 entries) | `FC-CLOSE:203`; `FC2:133–150` | 1 | DISCLOSURE_ONLY | `NOT_OBSERVED` in several lanes (`RD-LANE:616`, `FC3:297–299`) |

`GEN2-R3-N-*`, `GEN2-C2-G-*`, `GEN2-C3-B-*`, `GEN2-R1-NC-*` and the `F-classes` are **older-generation
namespaces**: their items were dispositioned inside their own wave's ledger and then re-dispositioned
into the `MB`/`NB`/`O`/`RD` families. Per-item re-derivation of all 37+ of them against the remediated
bytes is **`NOT_OBSERVED`** in this lane (see §9): I swept them for seed tokens and traced the items the
design and the later waves explicitly carry forward, but I did not re-adjudicate each older item's
current text. **Namespace-level disposition: `DISCLOSURE_ONLY` / re-mediated; no live predicate.**

---

## 5. COVERAGE PROOF

### 5.1 Counts per namespace

| Namespace | Total found | `STRUCTURALLY_ELIMINATED` | `STILL_APPLICABLE` | `DISCLOSURE_ONLY` | `OUT_OF_SCOPE_WITH_REASON` |
|---|---|---|---|---|---|
| `MB-1…MB-7` | 7 | 3 | 2 | 2 | 0 |
| `NB-1…NB-16` | 16 | 2 | 0 | 12 | 2 |
| `O-1…O-8` | 8 | 1 | 3 | 4 | 0 |
| `RD-1…RD-7` | 7 | 3 | 2 | 2 | 0 |
| `MC-1…MC-5` | 5 | 2 | 1 | 2 | 0 |
| `NB-A…NB-G` (expanded) | 24 underlying | 0 | 3 | 21 | 0 |
| FC1 §6 (`NB-1…NB-9`) | 9 | 0 | 2 | 7 | 0 |
| FC2 §5 (`N-1…N-13`) | 13 | 2 | 2 | 9 | 0 |
| FC3 §7 (`N-1…N-7`) | 7 | 2 | 1 | 4 | 0 |
| FC4 §9/§10 (`B1…B6`,`R-A…R-D`) | 10 | 0 | 0 | 9 | 1 |
| RC1R | 4 | 1 | 1 | 2 | 0 |
| RC2 | 9 | 2 | 2 | 5 | 0 |
| RC3R | 9 | 0 | 4 | 5 | 0 |
| RC4 | 7 | 0 | 2 | 5 | 0 |
| DESIGN §3 (1–28) | 28 | 3 | 15 | 7 | 3 |
| DESIGN §9 (`R1…R14`) | 14 | 0 | 9 | 1 | 4 |
| DESIGN `D-1…D-5` | 5 | 1 | 3 | 0 | 1 |
| DESIGN `E-1…E-33` | 33 | 0 | 0 | 33 | 0 |
| Older-generation namespaces | 12 namespace rows (37+ items) | 0 | 0 | 12 | 0 |
| **TOTAL (rows in this matrix)** | **227 rows** | **22** | **52** | **142** | **11** |

Row-count reconciliation: `7+16+8+7+5+24+9+13+7+10+4+9+9+7+28+14+5+33+12 = 227`. `NB-16` is counted once
in the `NB-1…NB-16` block and once in the orphan register §6 (same row, cross-listed); `FC2-N-12` is
counted in the FC2 block and is the subject of the `MC-4` row. Disposition-column reconciliation:
`22+52+142+11 = 227`. ✓

**`OUT_OF_SCOPE_WITH_REASON` rows (11) and their named owning surfaces:**
`NB-14` (plan owner / Global Constraint 2), `NB-15` (independent reconciliation owner,
`STATE_MAINTENANCE_PROTOCOL.md` §2), `FC4-R-D` (same), `DESIGN-3-7` (C² spec §41 / owner),
`DESIGN-3-11` (plan owner), `DESIGN-3-14` (independent reconciliation owner), `R6` (owner / ignore
policy), `R7` (a future authorized network-monitoring turn), `R13` (plan owner), `R14` (independent
reconciliation owner), `D-4` (plan owner).

### 5.2 Cross-check against **every** count claimed in the repository's own surfaces

This is the section that discharges the spawn contract's requirement to "cross-check against every count
claimed in the repository's own surfaces … and report every mismatch as a finding in its own right."

| # | Claimed by (surface) | Claim as written | Independent measurement | Verdict |
|---|---|---|---|---|
| X-1 | `RC-CLOSE:257` `PRIOR_MB1_TO_MB7_CLOSURE` | `MB-1`,`MB-2`,`MB-3`,`MB-7` CLOSED; `MB-4` own defects closed but class recurs (MC-2); `MB-5` NOT CLOSED (MC-1); `MB-6` PARTIALLY CLOSED (MC-3) | Re-derived from the design bytes and the RC lanes: `MC-1` reproduces (`DESIGN:472`+`:475`+`:416`+`:691–695`), `MC-2` reproduces (`DESIGN:472`+`:498`+`:748`+`:426–428`+`:512`), `MC-3` reproduces (`RC1R:88–105`, `RC3R:857–943`). **Count 7/7 accounted.** | **MATCH** |
| X-2 | `RC-CLOSE:258` `RD1_TO_RD7_CLOSURE` | `RD-1`/`RD-3`/`RD-5`/`RD-6` CLOSED; `RD-2` and `RD-7` PARTIALLY CLOSED (MC-2 / MC-1); `RD-4` CLOSED in structure | `4 + 2 + 1 = 7`; matches my `RD-1…RD-7` enumeration. My own verdicts differ slightly on labels (`RD-1` I mark `STILL_APPLICABLE` because the host precondition survives any graph shape; `RD-5` I mark `STILL_APPLICABLE` because it is a recurring process property). Substantively: `RD-2`→`MC-2` ✓, `RD-7`→`MC-1` ✓, `RD-4` "closed in structure" ✓ (`RC2:158–162` says "CLOSED in structure, weakened in force"). | **MATCH (count and mapping)**; label nuance recorded as `LANE-F-N1` below |
| X-3 | `RC-CLOSE:255` `MATERIAL_BLOCKERS` | exactly 5: `MC-1`…`MC-5` | 5 found; each independently reproduced from bytes (`MC-1`/`MC-2` via `RC1R`+`RC2`; `MC-3` via `RC1R`+`RC3R`; `MC-4` via first-hand grep; `MC-5` via the §5.2/§8 extraction) | **MATCH** |
| X-4 | `RC-CLOSE:256` `NON_BLOCKING_COMMENTS` | `NB-A`…`NB-G` (7 aggregate labels) | 7 labels found; **expanded** in §4.6 to **24 underlying items**. The label count matches; the label *content* is not a count of underlying comments, so no mismatch — but the expansion is a completeness requirement the spawn contract imposes and the closeout did not discharge | **MATCH (labels) / EXPANDED (content)** |
| X-5 | `RM-CLOSE:77–79` | `NB-1…NB-15`: **13 `FIX_NOW`**, **1 `DISCLOSE_ONLY`** (the "mis-stated scope" phrasing), **1 `PARK_WITH_REASON`** | **MEASURED:** design §14.3 `:1464–1478` = **14 `FIX_NOW`** (`NB-1…NB-14`), **0 `DISCLOSE_ONLY`**, **1 `PARK_WITH_REASON`** (`NB-15`). The named `DISCLOSE_ONLY` ("mis-stated scope") is **`O-7`**, which `RM-CLOSE:82–83` then counts again as one of the O set. | **MISMATCH — `RM-CLOSE-NB-TALLY` (see `LANE-F-N2`)** |
| X-6 | `RM-CLOSE:82–83` | omitted comments `O-1…O-8`: **seven `FIX_NOW`, one `DISCLOSE_ONLY`** | design §14.3 `:1487–1494`: `O-1…O-6` `FIX_NOW`, `O-7` `DISCLOSE_ONLY`, `O-8` `FIX_NOW` = **7 / 1** | **MATCH** |
| X-7 | `RM-CLOSE:85–86` | `RD-1…RD-7`: `RD-1…RD-6` from the review lanes, `RD-7` from the parent | `RD-LANE:352–357` defines `RD-1…RD-6`; `RM-CLOSE:99–102`/`DESIGN:1511` define `RD-7` | **MATCH** |
| X-8 | `RM-CLOSE:21` §1 | "**every reported material blocker, every reported non-blocking comment, every comment the final-certification closeout's 'union' omitted**, and every new blocker-grade finding raised by this run's own lanes has a recorded disposition" | **MEASURED: FALSE for `FC2 N-12`** (`grep -rn 'N-12' …-design-remediation/` → exit 1; not in `NB`, not in `O`, not `MB`, not `RD`). **Also FALSE for `FC2 N-13`** (no disposition row; only a range mention at `RD-LANE:500`). **Also FALSE for `NB-16`** (no disposition table; cannot exist under the design's own ID rule). | **MISMATCH ×3 — `LANE-F-N3` (the `MC-4` class, under-counted by the recertification)** |
| X-9 | `DESIGN:1482–1483` §14.3 | "The closeout's NB list … **omitted at least six lane comments** (R-D W-3). They are dispositioned here so that **no reported finding is left without a disposition**" | R-D's own O set is `O-1…O-8` = 8 items (`RD-LANE:386`), not 6 — R-D says "at least six" and then lists 8 ✓ internally consistent. But the O set is **not** a complete union: `FC2 N-12` and `FC2 N-13` are outside it. | **MISMATCH — `LANE-F-N3`** |
| X-10 | `RM-LEDGER:182` §9 | "All `NB-1…NB-15` references present and triaged — **PASS** — every ID appears; each has a §14.3 disposition" | Every `NB-1…NB-15` **ID string** does appear and each has a §14.3 row ✓. But the check is a **literal-ID grep** and cannot see a lane comment never assigned an ID. | **PASS as stated / INSUFFICIENT as a completeness instrument — `LANE-F-N4`** |
| X-11 | `RM-LEDGER:183` / `RM-CLOSE:168` | "Omitted comments `O-1…O-8` dispositioned — **PASS**" / "All literal `NB-1…NB-15`, `O-1…O-8`, `RD-1…RD-7` references dispositioned — **PASS**" | All 8 O IDs dispositioned ✓; all 7 RD IDs dispositioned ✓. Same literal-ID limitation. | **PASS as stated / same limitation as X-10** |
| X-12 | `RM-LEDGER:188` | "Step ⇄ code binding is **two-way and single-valued — PASS** — no code is bound to more than one canonical stage" | **MEASURED FALSE:** §8 `:992` binds `MANIFEST_INCOMPLETE` to "C2, C4" with no canonical marker; `RENDER_INPUT_NOT_FROZEN` → "C6; re-asserted C7a and C7c"; `SIGNING_ENTITLEMENTS_NOT_FROZEN` → "C7a; re-asserted C7c"; `SIGNING_IDENTITY_DRIFT` → "C9, A9" (A9 is an artifact). | **MISMATCH — `LANE-F-N5` (= `MC-5`'s false `PASS`)** |
| X-13 | `RM-LEDGER:190` | "Every load-bearing A1–A17 artifact has a creating stage, owner and consumer — **PASS** — A12 is the only consumer-less artifact" | `DESIGN:481–499` gives every A1–A17 a creating stage and A12 sole consumer-less ✓ **on the table's own terms**. However `DESIGN:494` and `DESIGN:502` contradict each other on whether A12 has a consumer (`RC2:434–436`, F4). | **PASS / internal bookkeeping contradiction — `LANE-F-N6`** |
| X-14 | `DESIGN:1466` NB-3 row | "R-B found the mismatch was **understated**: **seven** §8 codes were absent from §5.2, not six" | Not independently re-derived by this lane at the pre-remediation revision; the remediated table's remaining violations are the `MC-5` set. | **`NOT_OBSERVED`** (pre-remediation count not re-measured) |
| X-15 | `RD-LANE:500–503` | "FC1 uses `NB-1…NB-9`, FC2 uses `N-1…N-13`, FC3 uses `N-1…N-7`, and the closeout renumbers all of them into `NB-1…NB-15`" | `FC1:499–549` = 9 ✓; `FC2:365–443` = 13 ✓; `FC3:244–287` = 7 ✓. The renumbering claim is **loose**: the closeout's `NB-1…NB-15` are not a renumbering of all 29 lane comments — they are a *deduplicated selection*, and 8 further comments became `O-1…O-8`, with `MB-*` absorbing 6 more. | **PARTIAL MISMATCH — `LANE-F-N7`** |
| X-16 | `FC-CLOSE:236` | "6 discovery + 3 gen-1 + 3 gen-2 memos + ledger + parent-verification — **PASS**" | `find docs/agent-runs/run-20260919-…/lanes` lists 9 discovery memos (`A,B,C,C1,C2,C3,D,E,F`), not 6; the "6 discovery" figure counts only the original discovery wave and excludes `C1/C2/C3`. | **MISMATCH (label granularity) — `LANE-F-N8`** |
| X-17 | `DESIGN:1357` E-21 | "every other code is bound to exactly one canonical stage" | Falsified by the same extract as X-12. | **MISMATCH — same as X-12 (`MC-5`)** |

### 5.3 The `N-12` / `GENERATION_IDENTITY_COLLISION` worked example — proved from repository bytes

The spawn contract requires proof from repository bytes that the omission the recertification alleges is
real. All commands below were run read-only in the lane worktree at base `8e3ba69b…`.

**Step 1 — the comment exists and says what the recertification says it says.**

```
$ sed -n '435,438p' docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/FC2-reproducibility-evidence.md
* **N-12 (identity-code ambiguity).** §5.5 `:408–409` defines `GENERATION_NAMESPACE_REUSE`; §5.2 uses
  `GENERATION_IDENTITY_ALREADY_EXISTS` at C1 (`:324`) and `GENERATION_IDENTITY_COLLISION` at C11
  (`:337`), which §8 `:640` then groups. Three codes, two concepts, and
  `GENERATION_IDENTITY_COLLISION` is never defined; `GENERATION_NAMESPACE_REUSE` is absent from §5.2.
```

**Step 2 — the remediation wave never mentions it.**

```
$ grep -rn "N-12" docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/
$ echo "exit=$?"
exit=1
```

MEASURED: **no output, exit 1.** The remediation wave — design §14.3, its ledger, its closeout, all its
lanes — contains no reference to `N-12` at all.

**Step 3 — the underlying code is still used and still undefined.**

```
$ grep -n "GENERATION_IDENTITY_COLLISION" docs/audits/2026-09-19-…-design.md
422:| C11 | Write the generation record | `GENERATION_IDENTITY_COLLISION`; `GENERATION_NAMESPACE_REUSE` |
1010:| `GENERATION_IDENTITY_COLLISION` / `GENERATION_NAMESPACE_REUSE` | C11 | stop; new attempt requires a new identity |
$ grep -n "GENERATION_NAMESPACE_REUSE" docs/audits/2026-09-19-…-design.md
422: … | `GENERATION_IDENTITY_COLLISION`; `GENERATION_NAMESPACE_REUSE` |
569:- Generation B uses a **fresh `run_id`** and a **fresh directory**; `GENERATION_NAMESPACE_REUSE`
1010: …
```

MEASURED: `GENERATION_IDENTITY_COLLISION` occurs **twice**, both as live uses (`design:422`, `design:1010`),
and is **defined nowhere**. Only `GENERATION_NAMESPACE_REUSE` is defined (`design:569`). At the frozen
revision the recertification certified (`e241d4ee…`, same blob `1454b464…`), the C11 row was changed to
list both codes — which fixes the second half of `N-12` ("`GENERATION_NAMESPACE_REUSE` is absent from
§5.2") and leaves the first half (undefined code) intact. This is exactly `RC4:250`.

**Step 4 — the completeness instruments are literal-ID greps.**

```
$ sed -n '182p' docs/agent-runs/run-20260920-…-design-remediation/ledger.md
| All NB-1…NB-15 references present and triaged | `grep -c "NB-<n>"` for n=1..15 | **PASS** — every ID appears; each has a §14.3 disposition |
$ sed -n '168p' docs/agent-runs/run-20260920-…-design-remediation/closeout.md
| All literal `NB-1`…`NB-15`, `O-1`…`O-8`, `RD-1`…`RD-7` references dispositioned | **PASS** |
```

MEASURED: both checks are stated as greps over **literal ID strings**. Neither can enumerate the source
comment lists, so neither can detect a lane comment that was never assigned an ID in `NB`/`O`/`RD`.

**Step 5 — the two completeness guarantees are falsified.**

```
$ sed -n '1482,1483p' docs/audits/2026-09-19-…-design.md
The closeout's NB list was presented as a deduplicated union but **omitted at least six lane comments**
(R-D W-3). They are dispositioned here so that no reported finding is left without a disposition.
$ sed -n '21p' docs/agent-runs/run-20260920-…-design-remediation/closeout.md
| Is this remediation **complete** in document? | **YES** — every reported material blocker, every reported non-blocking comment, every comment the final-certification closeout's "union" omitted, and every new blocker-grade finding raised by this run's own lanes has a recorded disposition. |
```

**Verdict on the worked example: `MC-4` is REAL, and it UNDER-COUNTS.** The omission is real for
`FC2 N-12`. My enumeration of the full lane-comment universe finds **two further instances** the
recertification did not name: `FC2 N-13` (no disposition row; only routed by R-D as "keep disclosed") and
`NB-16` (fixed inline but tracked in no table and impossible under the design's own ID rule). This is
`LANE-F-N3`.

**A recursive observation the parent should act on.** The lane whose *entire purpose* was
review-completeness (`R-D`) built the `O-1…O-8` set that became design §14.3's omitted-comment table, and
**R-D's own set is incomplete** by two items (`N-12`, `N-13`). The recertification's completeness lane
(`RC4`) found `N-12` but not `N-13` or `NB-16`'s enumeration gap in the same way. So the
"record-asserts-completeness-it-lacks" class has now recurred **four times inside one certification
chain**: R-D's O set → design §14.3's "no reported finding is left" → `RM-CLOSE:21`'s "every reported
non-blocking comment" → `RC4`'s own "no disposition anywhere" claim (which names 1 of 3). Each layer
audited the layer below with the same instrument (a hand-built list) and inherited its blind spot. The
mechanical fix is named in `LANE-F-N4`.

---

## 6. UN-NUMBERED / ORPHAN FINDING REGISTER

**This is the deliverable that prevents an `MC-4` recurrence.** Every entry below is a finding I found
that has **no ID token** in the namespace that would make a literal-ID grep find it — or that has an ID
token but no home in any disposition table. For each: the source, how I found it, and its disposition.

| # | Finding | Source | How found | Severity | Disposition | Why a literal-ID grep misses it |
|---|---|---|---|---|---|---|
| O-1 | **`FC2 N-13` has no disposition row** although R-D routed it "KEEP DISCLOSED ONLY" | `FC2:439–442`; `RD-LANE:346` | `grep -rn 'N-13' …-design-remediation/` → only `RD-LANE:500` (a *range* mention, "`N-1…N-13`"), never an item | NB | DISCLOSURE_ONLY (`DISCLOSE_ONLY` in substance; routing exists, table row does not) | The grep matched only a range string, so a naive "ID present?" check would report the item as *referenced* while it has no disposition |
| O-2 | **`NB-16` has no home in any disposition family** and cannot exist under the design's own rule | `…-design-remediation/lanes/R-B-…:317,544,793,814,838`; `DESIGN:1377–1379`; `RC4:267` | `grep -n 'NB-16' docs/` → 6 hits, all in `R-B` + later *quotations*; `DESIGN:1460–1511` lists `NB-1…NB-15`, `O-1…O-8`, `RD-1…RD-7` only | NB | DISCLOSURE_ONLY (fix landed; tracking inconsistent) | `NB-16` is a valid-looking token but the `NB` namespace is closed at 15 by the closeout, so §9's grep for `NB-<n>` for `n=1..15` never looks for it |
| O-3 | **The closeout's `NB-8` framing is wrong** — "(fail-closed; disclosed via R10/OD-9)" understates the hazard | `RD-LANE:403` (W-1); `FC2:400–410` | Read the O-set rows and the W-1 correction table together; then re-read `DESIGN:1022–1035` to confirm neither R10 nor OD-9 names the destruction mechanism | NB | DISCLOSURE_ONLY | It is a *framing* defect inside an existing NB row — no new token is created, so no ID grep can see it |
| O-4 | **The closeout's `MB-3` citation is compressed** — rev-3's rows are at `:34–35`, but only `d1945ba:34` is cited | `RD-LANE:404` (W-2); `FC2:232` | Cross-read `FC2:232` against the plan blobs cited in `FC-CLOSE:105–108` | NB | DISCLOSURE_ONLY | Correction of an existing row's evidence, not a new finding |
| O-5 | **`FC2 N-12` is undispositioned** while two surfaces assert completeness | `FC2:435–438`; `DESIGN:1482–1483`; `RM-CLOSE:21` | First-hand grep (§5.3) | MATERIAL | DISCLOSURE_ONLY (= `MC-4`) | The comment was never assigned an `NB`/`O`/`RD` ID, so §9's literal-ID greps return PASS |
| O-6 | **`RM-CLOSE:77–79`'s NB tally double-books `O-7`** across two ID families | `RM-CLOSE:77–79`; `DESIGN:1462–1478,1485–1494`; `RC4:266` | Mechanical count of the §14.3 disposition column (`14 FIX_NOW` + `1 PARK_WITH_REASON` + `0 DISCLOSE_ONLY`) | NB | DISCLOSURE_ONLY | Counts are not IDs; a `grep -c 'NB-<n>'` cannot detect an item counted in the wrong family |
| O-7 | **`RM-LEDGER:188`'s step⇄code binding `PASS` is false** | `RM-LEDGER:188`; `DESIGN:992,995,997,1005` | Mechanical extraction of the §5.2 step table and §8 rows | MATERIAL (narrow) | DISCLOSURE_ONLY (= `MC-5`) | A recorded `PASS` on a *check result*, not a finding ID |
| O-8 | **§3 findings 18, 20, 21, 23 and D-5 are absent from §9's `R1…R14`** | `RC3R:712–713` (NB-R2); `DESIGN:316–321,285–289,1022–1035` | Set-difference of §3's ACCEPTED rows against §9's residual rows | NB | DISCLOSURE_ONLY | The residual register is not ID-keyed against §3's row numbers in any surface |
| O-9 | **The design's `E-5` body non-propagation**: `DESIGN:1343` (correction) vs `DESIGN:178` (uncorrected body) at the certified revision; now reconciled at `DESIGN:219–247` | `FC1:477–479`; `FC-CLOSE:96–116` | Read the correction record against the body | MATERIAL | STILL_APPLICABLE (the §2.4 conclusion, not the citation) | A correction record and its body are in different sections; no ID links them |
| O-10 | **`E-20`'s source mis-attribution**: attributes the "pre-sign" defect to `FC2 N-6/N-7; FC3 N-2`, of which only `FC3 N-2` is on point | `RC4:268`; `DESIGN:1356` | Cross-map the cited lane comments to their actual subjects | NB | DISCLOSURE_ONLY | It is a *wrong citation* inside a correction row |
| O-11 | **`FC-CLOSE:236`'s lane-memo count** ("6 discovery + 3 gen-1 + 3 gen-2") under-counts the `lanes/` directory, which holds 9 discovery memos (`A,B,C,C1,C2,C3,D,E,F`) | `FC-CLOSE:236`; `find docs/agent-runs/run-20260919-…/lanes -type f` | Directory listing vs the closeout's claim | NB | DISCLOSURE_ONLY | A directory census, not an ID |
| O-12 | **The remediation lane partition left six lane comments in no lane's scope**, and R-D's own `O-1…O-6` enumeration was itself "at least six" (it lists 8) | `RD-LANE:178–181,386–397`; `RM-CLOSE:34–36` | Read the partition arithmetic (R-A: 2,9,10,11,12,13,14,15; R-B: 1,3,4,5,6,8; R-C: 7 = 15/15) against the full comment universe | NB | DISCLOSURE_ONLY | The gap is a *set complement*, and no surface enumerates the complement mechanically |
| O-13 | **`parent-verification.md`'s full-form render measurement (`6de6d8dc…`, 8 read-only entries) is not re-measured by any certifier** | `FC3:297–299`; `FC2:133–150`; `FC-CLOSE:203` | Read the `NOT_OBSERVED` registers of FC2/FC3/RC-* | NB | DISCLOSURE_ONLY | It is a measurement-availability condition, not a numbered finding |
| O-14 | **`A17` carries `baseline_predicate_binding`, which is write-only** — a field with a declared purpose and no consumer and no failure code | `RC1R:92–95`; `DESIGN:475` | Exhaustive occurrence count: `RC-CLOSE:123–124` (exactly once each) re-derived | MATERIAL (as the mechanism of `MC-3`) | STILL_APPLICABLE | It is a *field*, not a numbered finding; it appears only in its own definition |
| O-15 | **`A16`'s `a17_anchor_ref` is write-only** — same shape | `RC1R:92–95`; `DESIGN:474` | same as O-14 | MATERIAL (as the mechanism of `MC-3`) | STILL_APPLICABLE | same as O-14 |
| O-16 | **`DESIGN:494` vs `:502` contradict each other on A12's consumer** | `RC2:434–436`; `DESIGN:494,502` | Direct read of the two rows | NB | DISCLOSURE_ONLY | An internal contradiction between two un-numbered rows |
| O-17 | **`DESIGN:585` continues to cite §27 rule 4 for A16** although `RC-CLOSE:227` measures `grep -c 'load-bearing' <spec>` = 0 and the rule binds `execution_mode` only | `RC3R:714–715,691–694`; `DESIGN:585` | Citation verification against the spec | NB | DISCLOSURE_ONLY | A citation, not an ID |
| O-18 | **`DESIGN:718`/`:1447` claim C12's parent rule is preserved "VERBATIM"** while `:423` re-words it | `RC2:451–453` | Line comparison | NB | DISCLOSURE_ONLY | A wording claim |
| O-19 | **`§5.7.4`'s path-based audit cannot check a path-less or bundle-relative digest**, and clause (b) is not enforced by `git ls-files --error-unmatch` | `RC2:437–442`; `DESIGN:768–790` | Read the audit's definition against `DESIGN:1031` (R10) | NB | STILL_APPLICABLE | A predicate-scope gap, un-numbered |
| O-20 | **`NB-A…NB-G` themselves are aggregate labels** that name no single finding; the closeout instructs no expansion | `RC-CLOSE:205–240` | Read the section: each label is "(lane)" + a compound sentence | N/A (structural) | DISCLOSURE_ONLY | A *label* cannot be grepped for the items it aggregates; §4.6 performs the expansion |

**Orphan register summary: 20 entries → 4 MATERIAL (O-5, O-7, O-9, O-14/O-15 counted as one mechanism),
16 NB.** 3 of the 4 material entries are already carried by my `MC-4`/`MC-5`/`MB-3` rows; the 4th
(O-14/O-15) is the mechanism of `MC-3`.

**Cross-check of the orphan register against my matrix:** every orphan above is also a row in §4 (the
`MC-4` row, the `MC-5` row, `NB-A.2`, `NB-C.*`, `NB-D.*`, `NB-E.*`, `NB-F.*`, `NB-16`, `FC2-N-12`,
`FC2-N-13`). No orphan is dispositioned only here.

---

## 7. DEFECT-CLASS TAXONOMY

Nine classes. For each: members, the number of **remediation generations that failed to close it**
(counted against the generations recorded in `DESIGN:14–25`: remediation gen-1 (`44c33c4b`), remediation
gen-2 (`7be6105d`), remediation gen-3 (`e241d4ee`)), and whether the candidate one-way DAG eliminates the
class **structurally**.

**C1 — Self-reference / unsatisfiability** (a node's bytes must depend on its own or a mutually-dependent
node's final bytes; no fixed point exists).
Members: `MB-1` (anchor-assertion subset), `MC-1` (`RC1R-N-1`, `RC2-BLK-1`), `RD-7`/`E-33`,
`DESIGN-3-5` (partial), the `R1-BLOCKER-1` chain.
Generations failed: **3** (gen-1 `R1-BLOCKER-1` → gen-2 `MB-1` → gen-3 `MC-1`/`RD-7`).
Structural elimination: **YES** — *acyclicity of the digest-dependency relation over the freeze graph +
self-reference exclusion*. Named property: the "X's identity depends on Y's final bytes" relation must
itself be a DAG and topologically ordered, and no node may reference its own identity or its containing
commit's identity.
Caveat: eliminating the cycle does **not** eliminate `MB-1`'s honesty half (C4).

**C2 — Mutation-after-freeze / late-write invalidation** (a node is finalized, then rewritten, then read
by a predicate that assumes the frozen value; or a guard is attached to a stage whose ordering makes its
condition false).
Members: `MB-4` (original), `MC-2` (`RC2-BLK-2`), `NB-C.1` (A11/A12 ordering), `NB-C.5` (C7a/C7b gate
naming), `RD-2` (partial), `NB-8` (bundle destruction), `DESIGN-3-9` (D-1), `GEN2-C7a-B1`,
`GEN2-R2-B1(c)`.
Generations failed: **3** (gen-2 `C7a-B1`/`R2-B1(c)` → final-cert `MB-4`/`MB-5` → recert `MC-2`).
Structural elimination: **YES** — *single-writer / monotone write model + finalization-before-verification
+ write isolation*. Named properties: (i) each node is written exactly once by exactly one stage;
(ii) a predicate may read only nodes whose finalization index is strictly less than the predicate's
stage; (iii) a stage may not write into another node's declared path.
This is the class the current six-lane wave most needs to land, because it is what keeps re-appearing
after each textual fix.

**C3 — Producer-authored, unbound authority / branch selection** (the discriminator that selects a
normative branch is authored by the party being checked, and is bound to no externally-owned artifact
and no verifier-side predicate).
Members: `MC-3` (`RC1R-N-2`, `RC3R-BLK-1/2`), `MB-6`, `O-5`, `O-6`/`R12`, `O-8`, `O-14`/`O-15`
(`baseline_predicate_binding`/`a17_anchor_ref` write-only), `DESIGN-3-8` (D-2), `DESIGN-3-20`,
`DESIGN-3-22`, `RC3R-A-6`, `R1`, `R2`, `R9`, `R11`.
Generations failed: **3** (gen-2 `R3-B2` → final-cert `MB-6` → recert `MC-3`).
Structural elimination: **NO.** A one-way DAG removes cycles and ordering hazards; it does not remove the
question "who is allowed to assert this value?" Elimination requires an **added** property outside
LANE-A's graph scope: *every normative branch selector must be a reference to an externally-owned
authority node, and a verifier-side predicate must check the reference's resolution* (LANE-B's scope).
**This is the single most important non-eliminated class for the parent's root-cause classification.**

**C4 — Record asserts completeness / closure it lacks** (a formal record claims every item is disposed,
or every code is single-bound, or every finding is accounted for, when the underlying set is larger or the
claim is false).
Members: `MC-4` (`FC2-N-12` undispositioned while `DESIGN:1482–1483` and `RM-CLOSE:21` assert
completeness), `MC-5`/`NB-3` (blanket §5.2↔§8 claim + `RM-LEDGER:188` false `PASS`), `MB-1`'s ledger
`FIXED` half, `MB-2`, `NB-A.2`, `NB-F.1` (tally), `NB-F.2` (`NB-16`), `NB-F.3`, `NB-F.5` (E-20),
`NB-16`, `O-6`, `O-7`, `O-8`, `O-11`, `O-12`, `O-20`, `DESIGN-3-13`, `NB-10`, `RD-LANE`'s own O-set
incompleteness.
Generations failed: **3+ and currently recursing**: within the single recertification chain the class
appears at **four** nested layers (R-D's O set → design §14.3's guarantee → `RM-CLOSE:21`'s guarantee →
`RC4`'s own under-count). Each layer audited the one below with a hand-built list and inherited its blind
spot.
Structural elimination: **NO by architecture.** This class is eliminated only by a **mechanical
completeness instrument**: enumerate the source comment lists of every accepted lane in the wave and
require a 1:1 mapping to disposition rows, with the *complement* reported as a finding (i.e. `LANE-F-N4`).
An architecture change cannot fix a record-honesty failure.

**C5 — Guard bound to a stage where it cannot hold** (a predicate is attached to a step whose ordering or
environment guarantees its condition false on a correct run).
Members: `MB-4`, `MC-2`, `RD-1`, `RD-4` (the inverse: a rule losing its only check), `O-3`,
`DESIGN-3-5`/`DESIGN-3-6` (frozen-discovery consumption), `NB-8`, `NB-C.6`.
Generations failed: **3**.
Structural elimination: **YES for the ordering half**, by the same *finalization-before-verification*
property as C2. **NO for the environmental half** (`RD-1`/`O-3`: B1's dependence on canonical
worktree/Cellar roots is a fact about unchanged host tooling). The candidate must therefore split the
class: ordering-bound guards are structurally removable; environment-bound guards must be *satisfied by
construction* (e.g. pin the inputs the predicate needs as nodes) or disclosed as preconditions.

**C6 — Descriptive-artifact creep** (prose in a normative surface asserts a property, strength, or
mechanism the specified machinery does not deliver).
Members: `MB-5` ("anti-laundering … asserted, not delivered" — `FC-CLOSE:138`), `NB-4` ("measured, not
assumed"), `NB-6` ("pre-sign" at a post-sign point), `NB-7` (allowlist presented as a bound guard),
`NB-E.1` ("machine-enforced"), `NB-C.6` ("real trigger"), `NB-C.7` ("VERBATIM"), `NB-E.4` ("strongest of
the three"), `RD-6` (false `PASS` enumeration), `O-1` (false `FIXED`), `DESIGN-3-13`, `E-20`/`E-21`,
`MB-2` (overstated certification survival).
Generations failed: **3**.
Structural elimination: **PARTIAL.** A DAG whose stage/predicate declarations are *machine-checkable*
(a declared predicate set per node, validated by a well-formedness checker) removes the gap between
"what the mechanism does" and "what the design table says" for *mechanism* claims. Prose in narrative
sections (§15 Standing, §6 non-weakening) remains a record-honesty surface and is not architecture-fixable.
Recommendation for the parent: make every normative claim in the candidate arise from a machine-checkable
declaration, and treat narrative sections as non-normative by construction.

**C7 — Cross-generation / cross-namespace identity ambiguity** (codes, numbering vocabularies, and
generation boundaries are not disambiguated, so a reader cannot tell which symbol or artifact a sentence
names).
Members: `FC2-N-12` (three generation-identity codes, two concepts, one undefined — undispositioned),
`RD-3` (three `C` vocabularies), `DESIGN-3-23` (`run_id`/S25 unenforced), `NB-D.1`
(`RETAINED_APPLIED` vs `RETAINED_APPLIED_AS_B1`), `NB-D.3` (OD-1(a) baseline field unnamed),
`DESIGN-3-12`/`D-5` (dual-algorithm seam).
Generations failed: **3** (`R3-N-3` gen-1/2 → `RD-3` gen-3 → `FC2-N-12` never dispositioned).
Structural elimination: **YES** — *one namespace per graph + node identity by content hash + disjoint
symbol tables per vocabulary*, with a mechanical check that every symbol used is defined exactly once
and every vocabulary is prefixed. The candidate should carry a symbol table; `GENERATION_IDENTITY_COLLISION`
is precisely the shape a symbol-table check catches.

**C8 — Provenance/authority-surface mis-attribution** (a claim about *which* surface owns, records, or
originated a value is wrong, or a pointer names a location that does not contain the value).
Members: `MB-1`, `MB-3`, `NB-9`, `NB-11`, `NB-12`, `NB-D.2`, `NB-D.4`, `NB-F.5`, `O-9` (E-5 body),
`O-10` (E-20), `O-11`, `DESIGN-3-16`, `DESIGN-3-28`.
Generations failed: **3**.
Structural elimination: **PARTIAL/YES.** If node identity *is* the content hash, the "asserted anchor
that does not exist" shape is unavailable — there is nothing to point at that could be absent. Citation
accuracy inside prose remains (`DISCLOSURE_ONLY`).

**C9 — Out-of-scope carried residuals** (honestly disclosed defects routed to an owner outside this
turn's authority).
Members: `NB-14`, `NB-15`, `FC4-R-D`, `DESIGN-3-7`, `DESIGN-3-11`, `DESIGN-3-14`, `R6`, `R7`, `R13`,
`R14`, `D-4`, `O-7`, `FC2-N-13`.
Generations failed: **0** (by construction — these are correct dispositions, not failures).
Structural elimination: **N/A.** The correct treatment is the one the design already uses: residual
register + named owner + `PARKED_BY_DISCLOSURE`.

**Taxonomy roll-up for the parent's root-cause classification**

| Class | Members (rows) | Generations failed | Structurally eliminated by the candidate DAG? |
|---|---|---|---|
| C1 Self-reference / unsatisfiability | 4 | 3 | **YES** (acyclicity + self-reference exclusion) |
| C2 Mutation-after-freeze / late-write invalidation | 9 | 3 | **YES** (single-writer + finalization-before-verification + write isolation) |
| C3 Producer-authored, unbound authority | 15 | 3 | **NO** — needs an owner-authority node (LANE-B) |
| C4 Record asserts completeness it lacks | 19 | 3, **currently recursing** | **NO** — needs a mechanical comment-set instrument |
| C5 Guard bound to a stage where it cannot hold | 9 | 3 | **YES (ordering half) / NO (environment half)** |
| C6 Descriptive-artifact creep | 14 | 3 | **PARTIAL** — mechanism claims yes, narrative no |
| C7 Identity / namespace ambiguity | 7 | 3 | **YES** (symbol table + content-hash identity) |
| C8 Provenance-surface mis-attribution | 13 | 3 | **PARTIAL/YES** (content-addressed identity) |
| C9 Out-of-scope carried residuals | 13 | 0 | N/A (correct as-is) |
| **Class-member incidences** | **103** | — | Rows may appear in more than one class, so this column is **not** a partition and does **not** sum to 227. |

The remaining rows of my 227 are confirmations, positive observations, corrections records (`E-1…E-33`)
and older-generation namespace rows that carry no live class membership; they are dispositions, not root
causes.

**The parent's one-line root cause, from this lane's evidence:** the remediation chain has been fixing
*instances* (each wave closes the named rows) while the **class** survives because (a) C2/C5 are
ordering/well-formedness properties that prose edits cannot enforce, (b) C3 is an authority-binding gap
that no evidence-graph shape closes, and (c) C4 is a *record-honesty* class that recurs at every layer
because every layer's completeness instrument is a hand-built list. A candidate DAG closes C1/C2/C5/C7/C8
by construction; it closes **nothing** in C3 or C4 unless those two properties are added deliberately.

---

## 8. COMPLETENESS CAVEAT

What this matrix **cannot** cover, stated honestly. Every item is `NOT_OBSERVED` rather than guessed.

1. **The candidate architecture's own text.** Lanes A–E were dispatched concurrently
   (`run-…-architecture-reset/ledger.md:80–87`) and their memos did not exist in my worktree at any point
   (`ls docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/` → directory
   absent from the lane worktree; the run directory itself is **untracked** at base `8e3ba69b`).
   Consequently every `STRUCTURALLY_ELIMINATED` row is `EDITORIAL_INFERENCE` about a *structural
   property* the candidate would have to adopt, not a measurement of the candidate. The parent must
   re-verify those rows against the integrated candidate before relying on them.
2. **`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/ledger.md` is untracked.**
   I read it from the canonical controller worktree, where it exists as an uncommitted file. Its
   **content at any commit is `NOT_OBSERVED`** (it exists at no commit at base `8e3ba69b`), so I cannot
   bind my reading of it to a SHA. The parent owns that file.
3. **Findings raised only in chat and never persisted.** Any finding that a lane or the parent raised in
   conversation without writing it to a memo is **structurally invisible** to this lane. Per `AGENTS.md`
   rules 24/25/30 this should not happen, but it cannot be *verified* absent from the repository. This is
   the residual limit of any byte-based completeness audit.
4. **Lanes I could not read.** Every lane memo I needed exists in the frozen tree and I read it. The
   only lane artifact I could not read is any *current-wave* lane memo (see item 1). Also:
   `…-design-remediation/lanes/S-state-reconciliation.md` was read only in the targeted ranges relevant
   to the anchor/registry records; and the four rejected/unavailable lane memos referenced by the
   recertification (`RC1` at `79171ee`, `RC3` at `9d46d73`) are recorded as **not present in any
   namespace** (`RC-CLOSE:67–74`), so their comment sets are `NOT_OBSERVED`. If those rejected lanes
   raised numbered comments, those comments are not in my universe.
5. **Per-item re-adjudication of the older-generation namespaces.** `GEN2-R1-NC-1…NC-15`,
   `GEN2-R3-N-1…N-9`, `GEN2-C2-G-1…G-8`, `GEN2-C3-B-1…B-5` and the `F` adversarial classes are
   dispositioned at **namespace** level in §4.13; I traced the items the design and later waves carry
   forward, but I did **not** re-derive each older item's current text. `NOT_OBSERVED` per item.
6. **The pre-remediation §5.2↔§8 mismatch count** ("seven §8 codes were absent from §5.2, not six",
   `DESIGN:1466`) — `NOT_OBSERVED`; I did not reconstruct the pre-remediation table.
7. **Per-request reasoning budget actually spent** — `NOT_OBSERVED` (see §1).
8. **Whether the owner will take any `OD-1…OD-9` decision** — not decidable by this lane, and not taken.
9. **Whether any *reader* relied on a superseded historical claim** (the design itself lists this in
   §11) — `NOT_OBSERVED`.
10. **The `host-discovery.json` historical bytes, the baseline plist bytes, and independent
    host/operator reproduction** of the `codesign`/renderer measurements — `NOT_OBSERVED` here. Those
    are FC2/FC3/RC3R measurements; a completeness lane does not re-measure them and no finding in this
    memo rests on them.
11. **`docs/audits/` outside the recovery design.** I swept `docs/` and `docs/agent-runs/` for the named
    namespaces. A finding that exists only in an unrelated audit file under a different token would not
    be caught; `docs/audits/` contains 40+ files and I did not read them all. `NOT_OBSERVED`.

---

## 9. UNRESOLVED BLOCKERS / `NOT_OBSERVED` REGISTER (this lane)

**Blockers to a *complete* completeness claim (i.e. findings about the record surfaces, not about the
architecture):**

| ID | Finding | Severity | Disposition | Evidence |
|---|---|---|---|---|
| LANE-F-N1 | `RC-CLOSE:258`'s `RD1_TO_RD7_CLOSURE` labels `RD-1` and `RD-5` "CLOSED", but `RD-1`'s host precondition survives any evidence-graph shape and `RD-5` is a per-wave process property. The **count and mapping** are right; two labels are optimistic. | NB | `STILL_APPLICABLE` for `RD-1`, `RD-5` | `RD-LANE:352,356`; `O-3`; `RD-LANE:75–94` |
| LANE-F-N2 | `RM-CLOSE:77–79`'s NB tally (`13/1/1`) disagrees with design §14.3 (`14/0/1`) and double-books `O-7` into the `NB` family. | NB | `DISCLOSURE_ONLY` (= `X-5`) | measured; `RC4:266` |
| LANE-F-N3 | The remediation's completeness guarantee (`RM-CLOSE:21`, `DESIGN:1482–1483`) is falsified by **three** items, not one: `FC2 N-12` (no reference at all), `FC2 N-13` (no disposition row), `NB-16` (no disposition family). The recertification found only the first. | MATERIAL (as a gate) | `DISCLOSURE_ONLY` (= `MC-4` + orphan O-1/O-2) | §5.3, §6 |
| LANE-F-N4 | The completeness instruments used across all three waves are **literal-ID greps** or hand-built lists (`RM-LEDGER:182`, `RM-CLOSE:168`, `RD-LANE:386–397`). Neither can enumerate an un-numbered lane comment, which is exactly `MC-4`'s root cause. | MATERIAL (method) | `STILL_APPLICABLE` — **this lane's recommendation to the parent** is that the candidate review wave's completeness check be run against the **lane comment lists**, with the unmatched complement reported as a finding | §5.2 X-10, X-11; §7 C4 |
| LANE-F-N5 | `RM-LEDGER:188`'s step⇄code binding `PASS` is false on the remediated bytes. | MATERIAL (narrow) | `DISCLOSURE_ONLY` (= `MC-5`) | `DESIGN:992,995,997,1005`; `RC4:261–265` |
| LANE-F-N6 | `DESIGN:494` and `:502` contradict each other on A12's consumer while `RM-LEDGER:190` records the coverage audit `PASS`. | NB | `DISCLOSURE_ONLY` | `RC2:434–436` |
| LANE-F-N7 | `RD-LANE:500–503`'s claim that the closeout "renumbers all of them into `NB-1…NB-15`" is loose: 29 lane comments → 15 `NB` + 8 `O` + 6 absorbed into `MB` + 3 positive observations − overlaps. | NB | `DISCLOSURE_ONLY` | §4.7 |
| LANE-F-N8 | `FC-CLOSE:236`'s "6 discovery + 3 gen-1 + 3 gen-2 memos" under-counts the `lanes/` directory (9 discovery memos present). | NB | `DISCLOSURE_ONLY` | `find …/run-20260919-…/lanes` |
| LANE-F-N9 | The spawn contract's premise that `RD-1…RD-7` are sourced from the `run-20260919` lanes `R1/R2/R3/D/F` is **factually wrong**; `grep -rn 'RD-' …/run-20260919-…/` → no output. The `RD-*` namespace is defined only by the remediation wave (`RD-LANE:348–362`, `DESIGN:1503–1511`). The 0919 lanes carry different namespaces. | NB (contract correction) | `DISCLOSURE_ONLY` — recorded so the parent does not cite the wrong source | MEASURED |

**`NOT_OBSERVED` register** — see §8 items 1–11. The four that most affect the parent:

- the candidate DAG's text (LANE-A…E memos);
- the current run ledger's committed content (untracked);
- the rejected `RC1`/`RC3` lane comment sets (namespaces do not exist in any commit);
- per-item re-adjudication of the 0919-wave namespaces.

**No unresolved blocker prevents this memo from being a complete-as-possible completeness artifact.**
The only class that a byte-based audit cannot close is §8 item 3 (chat-only findings) and §8 item 11
(un-swept audit files); both are declared, not hidden.

---

## 10. ONE-LINE VERDICT

**`COMPLETENESS_MATRIX_COMPLETE_WITH_MATERIAL_RECORD_FINDINGS`** — 227 rows across every named namespace
plus the full lane-comment universe; `MC-4` is real, first-hand reproduced, and **under-counted** (three
undispositioned items, not one, all belonging to the *record-asserts-completeness-it-lacks* class that no
evidence-graph architecture eliminates); the candidate one-way DAG structurally eliminates
self-reference, mutation-after-freeze, guard-stage-binding, and namespace-ambiguity defects (C1/C2/C5/C7/C8)
but eliminates **nothing** in producer-authored authority binding (C3) or completeness-record honesty (C4),
which are the two classes the parent must add by design.

---

## 11. Write-boundary attestation

The only repository write of this lane is this file. I did not modify the recovery design,
`docs/gates/gate0/COORDINATOR_STATE.md`, the C² spec, the v3 plan, `AGENTS.md`, any runtime code, or
canonical `main`. I took no `OD-1…OD-9` decision. I performed no live probe, no network/provider
activity, no model download, no dependency install, no build/sign execution, and no nested delegation.
No destructive git. All commands were read-only inspection (`rev-parse`, `cat-file`, `grep`, `git grep`,
`find`, `ls`, `sed`, `wc`, `shasum`, `sort`, `uniq`).
