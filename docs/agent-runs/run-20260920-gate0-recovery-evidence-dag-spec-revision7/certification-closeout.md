# Certification closeout — Gate-0 Recovery Evidence-DAG spec **revision-7 single-blocker remediation**

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision7`
**Owner:** main agent (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical integrator and
sole spec writer.

```
PRIMARY_DISPOSITION          = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED
SPEC_CERTIFIED               = YES
SPEC_READY_FOR_OWNER_REVIEW  = YES
SPEC_READY_FOR_WRITING_PLANS = NO_PENDING_OWNER_REVIEW
WRITING_PLANS_INVOKED        = NO
IMPLEMENTATION_AUTHORIZED    = NO
LIVE_PROBE_AUTHORIZED        = NO
```

---

## 1. Frozen subject — immutable for the rest of this turn

```
REVISION7_SPEC_FREEZE_COMMIT   9c9d1f7e63b7015cf628aadfd493210a430c02f7
REVISION7_SPEC_BLOB           c2011ad8874a24d8d3459e20cf6d89d53472ccc1
REVISION7_SPEC_SHA256         c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
REVISION7_SPEC_LINES          1494
BYTES                         143,261
DIFF VS REVISION 6            31 insertions / 38 deletions, exactly 1 path
BASE (spec-writing)           a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734
PREDECESSOR (revision 6)      70ed8b67437a562d4fbe57193b1e3929822c6db6 / blob 93f334a07625a6ef74082c7c14b2ea156d36e969
PREDECESSOR DISPOSITION       GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
CANONICAL MAIN                e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b  (unchanged)
```

The freeze commit was created **once**, before the certification wave, and touches **exactly one path**.
Every certification lane independently re-verified the blob, sha256 and line count from its own worktree at
exactly this commit; every lane's worktree still carries spec blob `c2011ad8…` at its head.
`git diff 9c9d1f7e..HEAD -- <spec>` is **empty**: no character of the specification was changed after the
freeze, and none was.

---

## 2. The one blocker — closed at its root, not narrowed

`CV6-3-F1` / `R6-B2`: the revision-6 §3.3 `**Authority citation form.**` paragraph asserted *"Where a derived
fact's authority is a table, that authority is cited by the table's stable identity"*, which was false for
**2 of the 10 table-authority cells** (`Sub-stages` → "row count of the §4.2 sub-stage table";
`Load-bearing machine-readable tables` → "row count of the table directory in §17"), unsatisfiable for the
§17-directory row on the requirement reading, contradicted by the revision's own §1.1.F, and instrument-free.

**Root-cause ruling applied.** The defect was **the universal itself**, not the two counterexample cells.
The `Authority for the echo` column legitimately cites each row's authority in the form appropriate to that
authority. Therefore the complete paragraph was **deleted — not narrowed**: no new stable identifier, no new
table, no larger citation taxonomy, no new `V`-row, no new predicate, no new failure code, and **no change to
either counterexample cell**.

The paragraph also hosted the section-number-status rule that revision 6 had relocated there. That rule was
**relocated to §17** — its natural home beside the `Section (navigational)` column — in self-contained
wording that de-elevates section numbers and makes **no** claim about how authority cells cite their
authority:

> **Section numbers are navigational prose, not authority.** The `Section (navigational)` column of this
> directory, and an inline section number written beside a table identity elsewhere in this document, are
> navigational aids only: they are **not** themselves authority, they may drift as the document is
> reorganised, and no closure duty attaches to them.

The authority status the deleted sentence also carried ("that identity **is** authority") is preserved by
§3.3's preamble ("the normative content of each closure surface is that authority itself") and by §17's own
framing as "the authority for §3.3's load-bearing-table echo". The deleted paragraph's narrower
prose-set-citation sentence was also deleted, because §3.3's preamble already declares the two prose-set
authorities and the retained sentence could have read as a replacement narrower citation-form universal.

`CV6_3_F1_CLOSURE = CONFIRMED` — independently reproduced by lanes `CV7-3` and `CV7-4` and by the parent.

---

## 3. Revision-7 identity and bounded change set

The artifact now self-identifies as **REVISION 7** at H1, in the revision-identity prose and at §1.1.A; its
immediate predecessor is **Revision 6** (subject commit `70ed8b67…`, blob `93f334a0…`, disposition
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED`, revision-6 closeout cited); the spec-writing base is
`a7cbe6ab…`; and the file carries **no** commit, tree, blob or digest of its own revision (all eight distinct
40-hex values are predecessor/authority/base ids and both 64-hex values are measured constants — re-verified
by `CV7-3` and the parent).

**Complete change set** (`CHANGED_SECTIONS_VS_R6`, independently derived by `CV7-1`, `CV7-2`, `CV7-3` and
the parent; 66–67 of 71–72 compared sections byte-identical):

| Region | Change | Category |
|---|---|---|
| Document header / identity block | H1, `**Run:**`, revision identity, immediate predecessor + disposition + closeout path, "Revisions 1–5", spec-writing base `a7cbe6ab…`, revision-7 self-identity-absence paragraph | identity |
| §1.1 A–C | current revision `REVISION 7`; predecessor Revision 6 (commit/blob); predecessor disposition + closeout; non-laundering sentence. D/E/F byte-identical | identity |
| §3.3 | the whole `**Authority citation form.**` paragraph deleted; the 12-row echo table and the preamble byte-identical | blocker closure |
| §14.3 | both "this revision's spec-writing base `c25be902…`" re-pointed to `a7cbe6ab…`, after the parent re-verified every §14.3 claim at that base | directly necessary identity |
| §17 | the dangling `in the sense §3.3 states` pointer replaced by the self-contained section-number-status rule; "names no revision-6 edit" → "names no revision-7 edit"; the 8-row directory and the `Section (navigational)` column byte-identical | directly necessary cross-reference + relocated rule |

`UNRELATED_NORMATIVE_CHANGES = NONE` — independently adjudicated by `CV7-3` over all seven change hunks and
by the parent over the full diff. No historical artifact, no design ruling, no C² rev-6, no revision-9 plan
and no runtime source was modified.

---

## 4. Certification wave — four fresh lanes from the same freeze commit

All four lanes were spawned in one wave from exactly `9c9d1f7e63b7015cf628aadfd493210a430c02f7`, each in its
own out-of-tree git worktree, `REVIEW_ONLY`, declared `deepseek-flash` / reasoning `high`, one memo, no
nested delegation. Parent-verified write scope: `git diff --name-only <freeze> <lane>` is **exactly one
path** per lane (that lane's memo) and the spec blob at every lane head is `c2011ad8…`.

| Lane | Verdict | Memo commit | Memo blob (lane branch) | Disposition |
|---|---|---|---|---|
| `CV7-1-graph-predicate-gate` | **`CV7_1_CERTIFIED`** | `0155c6fa4943607b3d6eb423ac4e98733399ce09` | `56ae900df34737c263ce128944928cb3f8b5a31f` | **ACCEPTED** |
| `CV7-2-retention-privacy-b1` | **`CV7_2_CERTIFIED`** | `be896b498a57b9f3097f0b25bbb2efcb0ee562f8` | `e7123985419225b9baa183bcde63856dbff59b1f` | **ACCEPTED** |
| `CV7-3-record-identity-prose` | **`CV7_3_CERTIFIED`** | `b51bc02439a65a6877f5e770a8435590992d694a` | `17ffdf57027d4320f9421afc48074ee2686e8fe8` | **ACCEPTED** |
| `CV7-4-complete-adversarial` | **`CV7_4_CERTIFIED`** | `1776aead0901e8b85b0570b997d4cd3b6e92d987` | `15ba35b7f15c45c52b5bb1d19f36b629df71e25c` | **ACCEPTED** |

Memos preserved under `docs/agent-runs/<run>/lanes/`; the controller-branch copies of `CV7-1`, `CV7-2` and
`CV7-3` required local-user-path substitutions / pattern-literal de-inlining before commit (recorded in the
run ledger §9), `CV7-4`'s was already clean. The lane-branch originals and the pre-sanitization copies
remain preserved in Git, and the substitution changed path/pattern literals only — no finding, measurement,
verdict or quotation was altered.

**Pass condition met:**

```
CV7_1 = CV7_1_CERTIFIED   CV7_2 = CV7_2_CERTIFIED
CV7_3 = CV7_3_CERTIFIED   CV7_4 = CV7_4_CERTIFIED
PARENT_INDEPENDENT_CHECK = PASS
all against the SAME immutable freeze 9c9d1f7e…
```

---

## 5. What the wave independently confirmed

* `CV7-1` (192-style independent parser): nodes 12 with every consumer named; stages 9 / sub-stages 5;
  `TABLE-EDGES` 28 rows, 0 rank violations, 0 self-edges, 0 duplicate pairs, all ranks in §4.3;
  `TABLE-NONEDGES` set-equal to the mechanical equal-rank enumeration; predicates 29 ↔ codes 29 exact
  bijection with zero orphans/many-to-one/duplicates/empty cells; `P22`/`P23` non-recursive with rows 1–18
  capability, row 19 aggregate `P22`, row 20 closure `P23`, row 21 naming no predicate; gate rows 21;
  `V`-rows 21 with `V-18` exactly one row; all twelve §3.3 echoes re-count (12, 0, 9, 5, 10, 28, 3, 29, 29,
  21, 21, 8). The §3.3 deletion changed **no** normative behaviour: `P12`, `P20`, §8.3's seven-slot
  disposition, `V-18`, `S7`/`S9`/`S13` topology, §9.5–§9.7 and the 8 §17 directory ids are all unchanged;
  the two former counterexample cells resolve mechanically (5 = 5, 8 = 8) and need no exception; the
  retained navigational rule and prose-set exemption both survive.
* `CV7-2`: 71 sections per revision, 66 byte-identical, exactly 5 differing; every retention/privacy/B1
  surface hash-identical (`A′`, `B1` + constant, §8.4 exact `S8`, §8.5, §8.3 slots, §8.7, `P12`, `P20`,
  §9.5 two-member `MEASUREMENT_ONLY_DIGEST_KEYS`, §9.7, `V-18`, §12 in full); the deletion removed no
  reference to `P12`/`P20`/`V-18` and no retention rule; `P20` remains satisfiable with no mode-less value;
  no retention-selector field anywhere. A read-only fixture cross-check independently reproduced
  `nSpecialSlots = 7`, `−4 = −6 = ALL_ZERO`, `sha256(CodeDirectory) = 7620baf7…`, the 803-byte payload
  `3a2c93d0…`, the 768-byte `S8` and the B1 constant `c6e5d058…`.
* `CV7-3` (the critical record-honesty lane): 11/11 revision-7 hits are current self-identity, 10/10
  revision-6 hits are lawful predecessor metadata, **zero** stale current-revision references and zero
  occurrences of the superseded base `c25be902`; no self-identity hex; the old citation-form universal is
  absent and **no equivalent stable-citation universal survives**; §1.1.F is no longer contradicted; the new
  §17 sentence was adjudicated **TRUE / NON-BLOCKING** against six falsifiers; the 12 echo cells classify
  8/2/2 with both counterexample cells unchanged; all seven change hunks class (a)/(b)/(c) with **zero**
  unrelated normative changes; both §14.3 base re-points independently re-measured true at `a7cbe6ab…`.
* `CV7-4` (whole-spec adversarial): all seven families re-attacked and re-closed — `CV6-3-F1`, `R6-B1`,
  `R6-B2`, `R6-B3`, `R6-B4`, `MB-C1`, `FV2-B1`; `RELOCATED_FALSE_UNIVERSAL = NONE`;
  `NEW_ARCHITECTURAL_BLOCKERS = NONE`; counts, bijection, `P22`/`P23` non-recursion, seven-slot disposition,
  two-member measurement-only set, `V-21` authority blobs and identifier closure all re-derived clean; no new
  orphan, no new unsatisfiable predicate, no new producer-selectable branch, no new false instrumentation
  claim.

---

## 6. Parent independent certification

Performed by the parent on the frozen bytes of `9c9d1f7e…` **before** accepting any lane verdict, with no
majority vote:

```
subject identity            commit 9c9d1f7e… / blob c2011ad8… / sha256 c74615e3… / 1494 lines
predecessor identity        revision 6 = 70ed8b67… / 93f334a0…, disposition FINAL_NOT_CERTIFIED, closeout cited
§1.1                        A/B/C updated to revision 7 / revision 6; D/E/F byte-identical; no changed-section list
§3.3                        universal absent (0 hits for "Authority citation form"/"citation form"/
                            "§3.3 states"); preamble and 12-row echo table byte-identical; both
                            counterexample cells unchanged and unexcepted
every changed line          reviewed hunk-by-hunk; all are identity, the §3.3 deletion, or directly necessary
                            cross-reference/identity adjustments; no unrelated normative change
new strong assertion        only the §17 section-number-status rule: TRUE, non-universal about citation
                            form, count-neutral, instrument-free by design (a status de-elevation, not a
                            derived property). The revision-identity descriptor is a revision-type label
                            naming no changed section — independently checked by CV7-3 against the
                            "Revision 7 changed only X, Y, Z" prohibition and found compliant
graph                       12 nodes / 9 stages / 5 sub-stages / 28 edges (0 rank violations) / 3 non-edges
                            (== equal-rank set) / ranks 0–9
predicates/codes            29 ↔ 29 bijection, zero orphans, zero many-to-one
Tier-1 gate                 21 rows, four kinds, row 21 predicate-free, full P23 coverage
P12 / P20                   byte-identical to revision 6 and satisfiable
V18                         byte-identical, one row, Class A + Class B
B1                          constant occurs exactly twice, same value; §8.4/§8.5/§10.2 byte-identical
S8                          exact-byte retention model byte-identical
A′                          §2 byte-identical; `OD-1(a)`-only preserved
authorities                 CANONICAL_CONTRACTS c0b665d7…, C² rev-6 f0d070f6…, rev-9 plan f6b89017…,
                            design ruling 8259d48a… — all byte-unchanged at the freeze
```

**PARENT_INDEPENDENT_CHECK = PASS.** No material blocker remains.

---

## 7. Non-blocking observations recorded by the wave (not repaired; union for a future turn)

* `RA7-OBS-1` / `CV7-1-OBS-1` — §15's "every table-subject V-row is bound to that table by identity / every
  count-bearing row re-counts the table it names" is ambiguous for `V-2` (§4.1/§4.2), `V-3` (§4.3 prose set)
  and `V-15` (§17 directory). Pre-existing, not created or worsened by revision 7.
* `CV7-1-OBS-1` — §1's authority-table row lists `COORDINATOR_STATE.md` as "byte-unchanged" while §2.3 says
  that surface is owned by a separate reconciliation lane. Pre-existing from revision 5; no §15 instrument
  binds that row.
* `CV7-2-OBS-1` — `P7`'s inline pointer says "the normative constant of §10.3" while the B1 constant is
  normatively declared in §10.2. Pre-existing; §5.2 byte-identical; the value is unambiguous and occurs
  twice identically.
* `CV7-2-OBS-2` — §3.3's prose-set-citation convention was not carried into §17 after the deletion; no
  authority is orphaned and no check depends on it.
* `CV7-2-OBS-3` / `CV7-4-OBS-3` — the §9.5 design-record Exemption predates revision 7, is byte-identical,
  and cannot shelter generation evidence.
* `CV7-3-OBS-1` — the §17 navigational sentence generalises the old inline-number scope to "elsewhere in
  this document"; adjudicated TRUE and non-blocking (non-vacuous: 8 inline `TABLE-*(§n)` occurrences).
* `CV7-3-OBS-2` — §3.3's `Conditional nodes`/`Rank groups` rows depend on the preamble's prose-set
  declaration; the preamble is byte-identical and sufficient.
* `CV7-3-OBS-3` — a near-miss universal at §15 concerning a different relation; not the deleted class.
* `CV7-3-OBS-5` — canonical-main remote equality was not independently verifiable from inside a lane
  worktree (network prohibited to lanes); the parent re-verified it at both turn boundaries.
* `CV7-4-OBS-1` — a candidate tightening for the §17 sentence ("…not authority **of this document**");
  cosmetic, no defect.
* `CV7-4-OBS-2` / `CV7-3-OBS-4` — carried `TABLE-STAGES` dual denotation, and the revision-7 run
  ledger/closeout being forward-recorded after the freeze (by design).
* `NOT_OBSERVED` in `CV7-1`/`CV7-3`/`CV7-4` — the untracked preserved fixture is absent from their
  worktrees, so the `−4/−6 ALL_ZERO` values were not re-measured there; `CV7-2` and the parent did read it
  read-only from the main checkout and reproduced every quoted `MEASURED` value.

None of these is a revision-7 regression, and none was touched (strict scope).

---

## 8. State reconciliation

On the PASS verdict, a separate, independent, exclusive-ownership lane
(`S-R7-state-reconciliation`, branch
`agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/S-R7-state-reconciliation`, base
`6831c8d3d9967a2d31e2a37642ada99948f5bc47`, commit `c737a9d078e36fbcac4dff1e69b0b519a1b1625e`,
cherry-picked onto the controller branch) appended one forward-only, history-preserving entry to
`docs/gates/gate0/COORDINATOR_STATE.md` recording: the exact certified revision-7 subject identity (all four
values re-derived by the lane); `SPEC_CERTIFIED = YES`; `SPEC_READY_FOR_OWNER_REVIEW = YES`; implementation
`NOT_AUTHORIZED`; `SPEC_READY_FOR_WRITING_PLANS = NO_PENDING_OWNER_REVIEW`; and the unmoved invariants
(Stage B `NEEDS_WORK`, `C12 = NOT_OBSERVED`, live v3 probe `NOT_EXECUTED`, no runtime
`CERTIFIED_CANDIDATE_SHA`, `NOT_PROMOTED`). Write scope was exactly two paths — `COORDINATOR_STATE.md`
(+160/−0) and its own memo (+450/−0) — **610 insertions and 0 deletions**, with the pre-existing prefix bytes
hash-identical to the pre-edit blob, 376 pre-existing non-empty lines all retained, and no 64-hex digest
added to the surface. The parent independently verified the candidate (insertion-only, digest-free, blocker
closure re-derived) and additionally verified the lane's effective model/reasoning from supported runtime
metadata (`deepseek-flash` / `high`, provider `deepseek-official`), which the lane itself had reported as
`NOT_OBSERVED`; that verification is a **review, not an independent certification**. The lane is not the
author of the specification or of the design record, and no `READY_FOR_WRITING_PLANS` state is asserted
anywhere by the entry.

The state surface carries **one pre-existing** whole-file local-user-path occurrence in its `Worktree:`
bullet, introduced by the original portfolio-v1 init commit and **not** by this turn; it is disclosed (run
ledger §9) as a `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` and left unrepaired because the reconciliation mandate
is insertions-only and §12.6 directs historical appearances to be disclosed rather than rewritten. The
inserted region contains 0 such hits.

**The frozen specification was never mutated during reconciliation.**

---

## 9. Owner review gate

The written revision 7 did not exist when the owner approved this bounded remediation design. Per the
Superpowers hard gate, the owner must review and approve the **actual frozen Revision-7 artifact** before any
plan writing:

```
SPEC_CERTIFIED               = YES
SPEC_READY_FOR_OWNER_REVIEW  = YES
SPEC_READY_FOR_WRITING_PLANS = NO_PENDING_OWNER_REVIEW
WRITING_PLANS_INVOKED        = NO
```

No implementation, plan writing, build, signing, probe, provider/network activity, model download,
dependency install, protected-media access or Gate promotion occurred in this turn.

---

## 10. End state

```
CERTIFIED_SPEC_SUBJECT_COMMIT  9c9d1f7e63b7015cf628aadfd493210a430c02f7
CERTIFIED_SPEC_BLOB            c2011ad8874a24d8d3459e20cf6d89d53472ccc1
CERTIFIED_SPEC_SHA256          c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
CERTIFIED_SPEC_LINES           1494
SPEC_MODIFIED_AFTER_FREEZE     NO
DESIGN_RULING_MODIFIED         NO   (8259d48aac1bac40878a5288fc70e95f353431ac)
CANONICAL_CONTRACTS_CHANGED    NO   (c0b665d70b311dd98b7ff9f4f564b2d5750ed17b)
C2_SPEC_CHANGED                NO   (f0d070f6e34ca107c03c8cfd35b79b246110f4a0)
REV9_PLAN_CHANGED              NO   (f6b89017f61ffc5dce4e6b1f2fe9929b268b353f)
RUNTIME_CODE_CHANGED           NO   (docs only)
CANONICAL_MAIN_CHANGED         NO   (local == origin/main == e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b)
BUILD_OR_SIGNING_PERFORMED     NO
LIVE_PROBE_EXECUTED            NO
NETWORK_PROVIDER_ACTIVITY      GIT_ORIGIN_SYNC_ONLY
MODEL_DOWNLOAD                 NO
DEPENDENCY_INSTALL             NO
PROTECTED_MEDIA_TOUCHED        NO
WRITING_PLANS_INVOKED          NO
IMPLEMENTATION_AUTHORIZED      NO
```

```
FORMAL_GATE0_STATE
- maturity            M3_SYNTHETIC_READY
- Stage B             NEEDS_WORK
- C12                 NOT_OBSERVED
- live v3 probe       NOT_EXECUTED
- Stage-B CERTIFIED_CANDIDATE_SHA   none
- promotion           NOT_PROMOTED
```

**No material blocker remains in the frozen revision-7 specification.** The turn ends
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`, pending owner review of this frozen artifact.
