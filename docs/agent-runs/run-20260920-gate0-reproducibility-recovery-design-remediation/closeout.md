# Remediation closeout and verification record — Gate-0 Stage-B C² v3 reproducibility-recovery design

**Closeout-introducing commit SHA:** `73cb037fded2e16fb7294b5c440966fbd1ec23fd` — recorded forward in the
run ledger §12, because a commit cannot record its own SHA (the defect class this remediation exists to
fix). The end-sync record that names it was committed after it.

**Run:** `run-20260920-gate0-reproducibility-recovery-design-remediation`
**Subject:** final-certification feedback remediation of
`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`
**Prior disposition being remediated:** `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`
(2026-09-20 final certification of `7be6105dd7d89627006805ae371f3178f49a95ec`)
**Authorization:** DOCUMENTATION/DESIGN remediation only. No runtime implementation, no implementation
plan, no live Stage-B probe, no provider/network activity, no model download, no dependency
installation, no protected/archive/scored/held-out media, no entitlement/signing widening, no C²
specification revision, no frozen-plan revision, no Gate promotion, no destructive Git.

## 1. Two dispositions that must not be confused

| Question | Answer |
|---|---|
| Is this remediation **complete** in document? | **YES** — every reported material blocker, every reported non-blocking comment, every comment the final-certification closeout's "union" omitted, and every new blocker-grade finding raised by this run's own lanes has a recorded disposition. |
| Is the remediated design **certified**? | **NO.** It has been read by **no certifier**. `CERTIFICATION_RUN = NOT_RUN — owner authorization required`. |

## 2. Reported disposition to verify — and what was found

The final-certification disposition under verification was
`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`. **It was independently re-verified and stands.**
Its seven material blockers `MB-1`…`MB-7` and fifteen non-blocking comments `NB-1`…`NB-15` were each
re-verified against the repository at the frozen wave base **before** any change was made.

**All seven blockers were CONFIRMED, not assumed.** No reviewer suggestion was applied on the
reviewer's word alone, and two reviewer framings were **corrected by the parent's own measurement**:

- The final-certification closeout's "Non-blocking comments (union, deduplicated)" was **not a complete
  union**: at least six lane comments appear in neither the `MB` set nor the `NB` set and in no lane's
  scope. They are dispositioned in the design as `O-1`…`O-8`.
- The closeout's `NB-8` parenthetical "(fail-closed; disclosed via R10/OD-9)" **understates** the
  hazard: R10/OD-9 disclose the signed bundle's missing durable *home*, not the Tier-0 procedure
  **destroying the only baseline-derivable bundle**.

## 3. Object under remediation

| Item | Value |
|---|---|
| Design revision as received (`7be6105d`) | git blob `de0e1ebab696593421105972db8c959ec7c1d5`; sha256 `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0`; 932 lines |
| Frozen wave base of this remediation (controller SHA at start) | `9c3fea78c3356829a4ac0459b656066c059346e6` |
| Remediation commit (opened the design remediation) | `43c155e7e59bb9ece90e454160d42bc1b0c6dd96` |
| Design-amendment commits (RD-7 self-reference fix + final consistency pass) | `fa172e071f31242c2caabe882e8ce661086ae1c7`, `d38a1a3fdf2a031cc3055000c85d6f54c20e1d62` |
| Remediated design blob **as finally committed** | `1454b4649872905ef49d12191ddfaf6e96d0481d` |
| Remediated design sha256 | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` |
| Remediated design line count | 1593 |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — **unchanged** |

**Non-circular integrity anchor (MB-1).** The design does **not** assert its own digest, and no commit
asserts its own SHA. The authoritative owner of the design's anchor is this run's `ledger.md` §10, which
records the design's git blob, the sha256 of its bytes and its line count — values that are
content-derived and therefore recordable inside the very commit that introduces them. The one value
that cannot be recorded there, the **introducing commit SHA**, is recorded in this subsequent closeout
commit, exactly as the design's header describes. The run ledger §10 also preserves the anchor history,
so that each commit's recorded anchor matches that commit's design bytes and a certifier can follow the
one amendment (RD-7).

## 4. Material blockers — disposition

| ID | Verified root cause | Disposition |
|---|---|---|
| **MB-1** | `COORDINATOR_STATE.md:58` asserted a design sha256 record that **exists nowhere**; the recovery ledger `:203` declared `R1-BLOCKER-1` `FIXED`; design `:49` deferred the head to a §14 with no SHA; and `958fc4f6` was mislabelled as "the design snapshot anchor" (it is a different, 580-line revision, blob `2755df75…`) | **FIXED, forward-only.** A real, non-circular anchor now exists (§3 above, ledger §10). The state surface is corrected through the separately owned reconciliation lane. The historical recovery ledger is **not** edited; its `:203` claim is **superseded forward** in the remediation ledger §10 |
| **MB-2** | The design's self-provenance stopped at generation 1, narrated generation 2 in the future tense, and never disclosed that its final revision had never been certified | **FIXED.** Header, §1, §12 and §15 carry the truthful chain: gen-1 → **gen-2 `NOT_CERTIFIED` ×3** → gen-2 remediation (`7be6105d`, never certified) → **2026-09-20 `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`** → this remediation `NOT_CERTIFIED`. The word "survived" is removed |
| **MB-3** | §2.4's OD-1(a) corroboration was contradicted by the plan revisions it cited and by its own §13 E-5: rev-1 has no baseline row; revs 2–3 carry **two** rows (a conflation, not the claimed reading); the qualifier and extraction row were dropped at **revision 4**, not 9; and the extraction row that would corroborate was omitted | **FIXED.** §2.4 records the actual history, labels the plan rows **secondary**, and rests OD-1(a) on the **v2-receipt provenance chain** (`macos-stage-b-c2-v2-receipt.md:54–59`, `:75`, `:117`). E-5 matches. **OD-1 itself remains undecided** |
| **MB-4** | `EVIDENCE_NOT_RETAINED` was bound to a C7a `git status --porcelain` condition no correct run can satisfy, and §8/§5.7 bound the code to different steps | **FIXED.** The condition is **deleted**. The code has exactly **one** stage (**C12**) and exactly **one** meaning: a **path-provenance audit** of the finished package. **No condition anywhere requires a clean tracked tree** |
| **MB-5** | The pre-build anchor's anti-laundering property was asserted, not delivered: mutable in-tree ledger text, no commit requirement, ambiguous "run ledger", A17 itself post-build, A7 anchored but never post-checked | **FIXED.** A pre-build anchor commit **`S`** (new step C7b) commits A17 and the frozen inputs **before any build or sign**; `S` **is** generation B's frozen substantive candidate, so C12's "one evidence-package commit whose direct parent is the frozen substantive candidate" is preserved verbatim (`E`'s parent is `S`). Immutability is by content addressing; the C7c re-check set is exactly A17's anchor set **plus A17**; A14's scope contradiction (RD-2) is resolved |
| **MB-6** | OD-3's recommended M1 was defined as **superseding** Step D clause 1 while §5.7b required it **kept**; §7 Tier 2 required re-anchoring unconditionally; no code covered "OD-1(a) selected while B1 not applied" | **FIXED.** §5.7b gains a normative **retention rule** and a normative **fail-closed rule**; B1 is the **authoritative** baseline-relative predicate and generation-local byte reproducibility is **strictly weaker**; M1 authorizes **generation B** and retains/applies clause 1 as B1 under OD-1(a); Tier 2 is **conditional on OD-1(b)**; the new code **`BASELINE_ANCHOR_NOT_APPLIED`** is bound to C7c and consumes A16 |
| **MB-7** | The new load-bearing A16 was a baseline **satisfaction** record while §5.5 forbade the digest except in a field "named for non-satisfaction" | **FIXED.** §5.5 admits the digest in **exactly two** modes (the load-bearing A16 on both paths; a non-satisfaction-named field carrying the delta), and A16's content is specified **per OD path** with **disjoint field sets** selected by an explicit discriminator — no field changes meaning by branch |

## 5. Non-blocking comments — disposition

`NB-1`…`NB-15` (as defined by the final-certification closeout): **13 `FIX_NOW`**, **1 `DISCLOSE_ONLY`**
(the "mis-stated scope" phrasing, kept as disclosure to avoid re-litigating a historical token), **1
`PARK_WITH_REASON`** (`NB-15`, an independent reconciliation surface outside this turn's write scope).
Full per-item dispositions, with evidence, are in design §14.3.

Comments the closeout's union omitted — `O-1`…`O-8` — are all dispositioned in design §14.3: seven
`FIX_NOW`, one `DISCLOSE_ONLY`.

New blocker-grade findings raised by this run's own lanes — `RD-1`…`RD-7` — are all dispositioned in
design §14.3 (`RD-1`…`RD-6` from the review lanes, `RD-7` from the parent's own post-edit self-review).
The most consequential is **RD-1**: the obvious fix for `NB-8` (move `STAGE_B_BUILD_ROOT` to scratch to
protect the pre-existing bundle) **falsifies B1**, because the read-write entitlement entry is the
output root. The design now states all three required conditions together (`STAGE_B_BUILD_ROOT` =
scratch **and** `STAGE_B_OUTPUT_ROOT` = the canonical recorded output root **and** the build invoked
from the canonical script copy), so `NB-8` and `MB-6` are one edit rather than two mutually exclusive
ones.

`RD-4` (a §5.1 rule that would lose its only check if MB-4 were fixed by deletion alone) is closed by
first giving `EVIDENCE_NOT_RETAINED` a positive, falsifiable **path-provenance** meaning, then removing
the unsatisfiable row. `RD-6` (§15's false `PASS` enumeration) is corrected. `RD-3` (three colliding
`C` numbering vocabularies) is disambiguated in §5.2. `RD-2` (A14's contradictory scope) is resolved.
`RD-5` (the design existed only as an uncommitted edit) is resolved by this commit sequence plus the
recorded anchor. **`RD-7`** — found by the parent before commit, not by any lane — removed two
unsatisfiable self-references from the first draft of the new lifecycle text (A17 digesting its own
bytes; `S`'s SHA required inside `S`); both were the **MB-1 defect class**, and both are corrected and
recorded at design §13 E-33.

## 6. Authorization boundary — what this turn did and did not touch

**Written (the complete set):**

- `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md`
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/*.md`
  (`R-A`, `R-B`, `R-C`, `R-D`, `S`)
- `docs/gates/gate0/COORDINATOR_STATE.md` — **only** through the exclusive-ownership
  `S-state-reconciliation` lane, whose candidate the parent independently verified
- this closeout

**Not modified — mechanically verified:**

| Surface | Check | Result |
|---|---|---|
| Governing C² spec (rev 6) | `git rev-parse HEAD:<spec>` = `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`; `git diff --name-only <base> <remediation> -- <spec>` | **UNCHANGED** |
| Frozen v3 plan (rev 9) | `git rev-parse HEAD:<plan>` = `f6b89017f61ffc5dce4e6b1f2fe9929b268353f`; diff vs base | **UNCHANGED** |
| `CANONICAL_CONTRACTS.md` | blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | **UNCHANGED** |
| Runtime / source / tests / schemas / macOS | `git diff --name-only <base> <remediation> -- src/ scripts/ tests/ schemas/ macos/` | **EMPTY** |
| Historical `run-20260915` v3 ledger | diff vs base | **UNCHANGED** |
| Historical `run-20260919` recovery ledger + lanes | diff vs base | **UNCHANGED** |
| Historical `run-20260920` final-certification ledger/memos/closeout | diff vs base | **UNCHANGED** |
| Canonical `main` | local == `origin/main` == `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **UNCHANGED** |

## 7. Independent state reconciliation

`docs/gates/gate0/COORDINATOR_STATE.md` was edited **only** by the exclusive-ownership
`S-state-reconciliation` `CANDIDATE_WRITE` lane, from the remediation commit as its frozen base. The
parent independently verified the candidate before integrating it. Detail and verification: §8 below.

## 8. State-reconciliation candidate verification

`docs/gates/gate0/COORDINATOR_STATE.md` was edited **only** through the exclusive-ownership
`CANDIDATE_WRITE` state-reconciliation path, and the parent independently verified the candidate before
integrating it. The path ran **twice**; both outcomes are recorded.

| Attempt | Lane | Base | Candidate state blob | Disposition |
|---|---|---|---|---|
| 1 | `S-state-reconciliation` | `43c155e7…` | `c4abbb0d…` (98 lines) | **REJECTED — superseded base.** The method and the evidence were accepted (36 insertions / 0 deletions; 41/41 pre-existing non-empty lines preserved; the surface correctly kept free of any 64-hex digest), but the candidate bound its design-anchor citation to the **intermediate** design revision that existed at its base (`d77374e3…` / `51f436d9…` / 1564 lines, §15 `:1518`). The design was amended after that base, so the candidate named a **superseded revision as current** — the MB-1 defect class, on the very surface the lane exists to repair. Its **memo is preserved** (`…/lanes/S-state-reconciliation.md`); its state-file candidate was **not** integrated and is not an ancestor of the accepted commit |
| 2 | `S2-state-reconciliation` | `d38a1a3f…` (**final design revision**) | `657b2e6cb469852c3f875a1656df1129efad8eee` (185 lines) | **ACCEPTED and INTEGRATED** as `3ba6bf7cfd8cf217b3c72adce93f375da1efd20c` |

**Parent verification of the accepted candidate (independent of the lane's own report).**

| Check | Result |
|---|---|
| Changed paths vs its base | exactly the two allowed paths (state surface + own memo) |
| Insertions / deletions on the state surface | **123 / 0** — forward annotations only |
| History preservation | **41/41** pre-existing non-empty lines at `425d4b10` and **59/59** at `43c155e7`, 0 missing (re-measured by the parent) |
| Surface digest-freedom | `grep -nEo '[0-9a-f]{64}'` → **no match** before and after; the surface names the owning ledger §10 and gives the values in abbreviated form only |
| Anchor correctness | cites the **final** values (`1454b464…` / `60a96dc0…` / 1593) and explicitly labels `d77374e3…` / `51f436d9…` / 1564 as the **superseded intermediate** `43c155e7` revision |
| Lane preflight | `HEAD`'s parent is the assigned base `d38a1a3f…`; the branch is the assigned lane branch, never `main`, never the canonical controller worktree; the tree was clean apart from the two committed paths |
| Invariants retained on the surface | `LIVE_V3_PROBE = NOT_EXECUTED`; `C12 = NOT_OBSERVED`; Stage B `NEEDS_WORK`; maturity `M3_SYNTHETIC_READY`; no Stage-B `CERTIFIED_CANDIDATE_SHA`; no Gate promotion; design status `…_REMEDIATION_READY_FOR_RECERTIFICATION` / **`NOT_CERTIFIED`**; all nine `OD-1`…`OD-9` undecided; `IMPLEMENTATION_AUTHORIZED = NO`; `LIVE_PROBE_AUTHORIZED = NO` |

**Honest limitation (recorded, not glossed).** The reconciliation is independent of the design author
and is parent-verified, but the state it records still rests on artifacts produced by the same run
family, and **no independent certification pass over the remediated revision has occurred.** The state
surface is therefore **`NOT_CERTIFIED` as an attested state**, and states so itself.

## 9. Deterministic verification before closeout

| Check | Result |
|---|---|
| All literal `MB-1`…`MB-7` references dispositioned | **PASS** |
| All literal `NB-1`…`NB-15`, `O-1`…`O-8`, `RD-1`…`RD-7` references dispositioned | **PASS** |
| No contradictory "supersede / retain B1" wording remains | **PASS** — the only normative uses are the corrected ones; the contradicted uses survive only inside historical quotations and the correction records |
| No self-referential digest or anchor claim remains | **PASS** — A17 records no self-digest and is verified against the commit object; `S`'s SHA appears only in the run ledger and in A12/A16's post-build portions (RD-7 / design §13 E-33) |
| A16 semantics are path-specific and non-contradictory | **PASS** |
| Every load-bearing `A1`…`A17` artifact has a creation/ownership stage and a consumer | **PASS** — A12 is the sole consumer-less artifact and §5.5 declares it non-load-bearing |
| `EVIDENCE_NOT_RETAINED` has one canonical stage and one meaning | **PASS** — C12, path-provenance audit; the C7a `git status` row is deleted |
| Design certification history is chronological and truthful | **PASS** |
| Final-certification `NOT_CERTIFIED` is reachable directly from the design | **PASS** — header, §12, §15 |
| Design blob/sha256 recorded in a non-circular durable surface | **PASS** — ledger §10 (blob + sha256) and this closeout (introducing commit SHA) |
| Frozen C² spec blob unchanged | **PASS** |
| Frozen revision-9 plan blob unchanged | **PASS** |
| Runtime/source/test/schema/macOS diffs empty | **PASS** |
| Canonical `main` unchanged | **PASS** |
| Placeholder/TODO scan on changed documentation | **PASS** — none introduced |
| Lane memos byte-identical to lane commits | **PASS** — 4/4 by `git hash-object` |
| Pre-push workspace verifier | **PASS (no new failure)** — exactly the three historical `FAIL` lines + `PASS high-confidence scan` |

## 10. Lane lifecycle

All four review lanes reached `HANDOFF_READY` → `INTEGRATED`. Each returned a terminal handoff, each
memo was verified (single-parent child of the frozen base with exactly its own memo path changed, empty
untracked listing) and integrated byte-identically, and no lane was reused. The harness exposes no
separate close operation, so each is recorded **`CLOSED` / `COMPLETED_INACTIVE`**; their transient
worktrees and local lane branches were removed only after the memos were confirmed durable. The
`S-state-reconciliation` lane is recorded in §8.

## 11. What this record does not claim

- **No certification.** `CERTIFICATION_RUN = NOT_RUN — owner authorization required`. No final
  certifier was spawned by this turn.
- **No owner decision.** `OD-1`…`OD-9` all remain undecided; `OD-1` is made unambiguous, not chosen.
- **No implementation authorization.** `IMPLEMENTATION_AUTHORIZED = NO`.
- **No Gate promotion.** Maturity `M3_SYNTHETIC_READY`; Stage B `NEEDS_WORK`; `C12 = NOT_OBSERVED`;
  no Stage-B `CERTIFIED_CANDIDATE_SHA`; `NOT_PROMOTED`.
- **No claim that the remediated design is certifiable.** That is for an independent certifier to
  decide on the frozen remediation commit.
