# Run ledger — Gate-0 Recovery Evidence-DAG spec **revision-6 spec-representation remediation** (+ final certification)

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision6`
**Turn type:** BOUNDED SPEC-REPRESENTATION REMEDIATION (four verified revision-5 residuals) + ONE IMMUTABLE
FREEZE + ONE CLEAN FOUR-LANE FINAL CERTIFICATION WAVE.
No implementation, no plan writing, no build/sign, no live probe, no provider/network activity, no runtime code.
**Owner:** main agent (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical integrator and
sole spec writer.

---

## 1. Classification — what this turn is and is not

The revision-5 certification returned `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED` and left
**four verified residuals**. This turn closes exactly those four, changes the spec's **representation
policy** so that remediation-history prose can no longer become false when the document changes, freezes
**once**, and runs one clean four-lane certification wave over the frozen bytes.

**This is not an Evidence-DAG architecture redesign.** A′ remains selected. B1 is unchanged. `OD-1(a)`-only
is unchanged. The graph, node model, `S7`/`S9`/`S13` topology, the Tier-1-before-Generation-B requirement and
the privacy-minimized signed-build-output seal are unchanged.

| Residual | Class | Substance |
|---|---|---|
| `R6-B1` | `UNSATISFIABLE_PREDICATE` / unclassified evidence | `nSpecialSlots = 7` but only five slots (−1, −2, −3, −5, −7) had an explicit disposition; the preserved fixture measures −4 and −6 `ALL_ZERO` |
| `R6-B2` | `FALSE_CLAIM` | §1.1 row 16's universal that the §3.3 authority cells cite stable identifiers |
| `R6-B3` | `RECORD_IDENTITY` | the revision-5 frozen bytes self-identified as `REVISION 4` |
| `R6-B4` | `FALSE_ATTRIBUTION` | §9.5's claim that a retention-selector field "would violate `I-12`, `V-12` and `V-18`" |

**Root cause (ruling applied).** `R6-B2` and `R6-B3` are not two isolated sentences. The repeated root cause
is that **the normative specification was carrying a manually maintained remediation changelog and derived
history assertions that belong to Git and run evidence.** Revision 6 therefore changes the representation
policy: historical evidence remains preserved in Git, ledgers, audit reports and prior frozen spec versions,
and the current normative spec no longer attempts to duplicate that history.

---

## 2. Start-of-turn synchronization and subject identity

```
REPOSITORY        https://github.com/Centaurioun/video-intelligence-pipeline
WORKTREE          /Users/yusuf/Repos/video-intelligence-pipeline-gate0
BRANCH            controller/gate0/portfolio-v1
```

`git fetch --prune origin` was run first. Local working tree at start carried only pre-existing untracked
state (`.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/`) — preserved, never staged,
deleted or widened.

| Item | Expected | Observed | Result |
|---|---|---|---|
| `origin/controller/gate0/portfolio-v1` | `c25be902fbe5e541b90b56636679bc429693c03f` | `c25be902fbe5e541b90b56636679bc429693c03f` | **MATCH** |
| `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | **MATCH** |
| local `HEAD` | controller branch | `c25be902fbe5e541b90b56636679bc429693c03f` | **MATCH** |

**Revision-5 spec identity, re-derived independently at the base:**

```
SPEC_PATH    docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
SPEC_SUBJECT 4addd9c26fa98a7fbb544a44d541967c084a3b42   (== last commit touching the spec path)
SPEC_BLOB    c35416c9d6b67418a18cfd504d3307f998dabd74   (git rev-parse <subject>:<path>)
SPEC_SHA256  ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92
SPEC_LINES   1395
git diff 4addd9c2 c25be902 -- <spec>   → EMPTY (the base commit adds run evidence only)
```

The revision-5 closeout (`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/certification-closeout.md`)
records `SPEC_FREEZE_COMMIT 4addd9c2…`, `SPEC_BLOB c35416c9…`, `SPEC_SHA256 ac0867cb…`, `SPEC_LINES 1395`
and `PRIMARY_DISPOSITION = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED` — all matching.

**Higher authorities read this turn and confirmed byte-unchanged at the base:**

```
CANONICAL_CONTRACTS.md                          c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
C² rev-6 spec                                   f0d070f6e34ca107c03c8cfd35b79b246110f4a0
revision-9 plan                                 f6b89017f61ffc5dce4e6b1f2fe9929b268b353f
historical recovery design                      1454b4649872905ef49d12191ddfaf6e96d0481d
formal design ruling                            8259d48aac1bac40878a5288fc70e95f353431ac
```

Read in full or by exhaustive section/claim inspection: the revision-5 spec (1395 lines, read in full), the
revision-5 ledger and certification closeout, the revision-5 `RA`/`RB`/`CV1`/`CV2`/`CV3`/`CV4` memos, the
formal design ruling, `COORDINATOR_STATE.md`, `CANONICAL_CONTRACTS.md`, and the C² rev-6 / revision-9-plan
sections every claim in the governed spec cites (C² §5, §7.1 items 3–4, §11.5, §15.3 `N20`, §27, §28; plan
Tasks 3/16/17 `execution_mode` and `target_safety_validation_ref` surfaces). `CANONICAL_CONTRACTS.md`,
C² rev-6 and the revision-9 plan contain **zero** occurrences of slot/CodeDirectory/`identity.json`
retention machinery (independently re-confirmed by lane `RB6` item 7), so **no written conflict** with this
turn's changes exists.

---

## 3. Independent re-derivation of the four residuals BEFORE any edit

### 3.1 `R6-B1` — special slots −4 / −6 — **REPRODUCED**

Parent-written read-only byte parser over the preserved synthetic Stage-B fixture
(`.stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner`, 279,856 B). **No build, no
signing, no `codesign` invocation.**

```
LC_CODE_SIGNATURE      dataoff 259392 / datasize 20464; region ends at EOF
superblob 0xfade0cc0   len 7248 count 5; index (type,offset) at 52/944/1164/1975/2456;
                       13216 trailing bytes ALL ZERO
CodeDirectory          magic fade0c02 len 892, version 0x20400, hashOffset 380,
                       nSpecialSlots 7, nCodeSlots 16, codeLimit 259392, hashSize 32, hashType 2,
                       pageSizeLog2 14, identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb
sha256(CodeDirectory)  7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc  (== §8.5)
slot −1 eeca4de8…  == sha256(Info.plist)
slot −2 e2f4b638…  == sha256(Requirements blob, 220 B)
slot −3 6686de10…  == sha256(CodeResources)
slot −4 0000000000000000000000000000000000000000000000000000000000000000  ALL_ZERO  NO PRE-IMAGE
slot −5 6938bd98…  == sha256(Entitlements BLOB, 811 B)   (not the 803-byte payload)
slot −6 0000000000000000000000000000000000000000000000000000000000000000  ALL_ZERO  NO PRE-IMAGE
slot −7 c24c93f8…  == sha256(DER-Entitlements blob, 481 B)
all 16 code slots recompute exactly from [0, codeLimit)
```

The frozen revision-5 text dispositions only five of the seven (`grep` for `−4`/`−6` returns **no** slot
context), while §8.2 requires `identity.json` to record "the slot digests" unqualified and §8.3 row 8 makes
that enumeration `identity.json`'s authoritative field set with **no field cardinality asserted anywhere**.
Under that reading the two all-zero entries are recorded values satisfying **neither** retention mode — Mode
A has no pre-image (measured) and Mode B is refused because the key is not one of the two members of
`MEASUREMENT_ONLY_DIGEST_KEYS` — so `EVIDENCE_NOT_RETAINED` fires on a fully honest generation.
**`R6-B1_REPRODUCED`.**

### 3.2 `R6-B2` — false §1.1 authority-cell universal — **REPRODUCED**

Mechanical enumeration of all twelve `Authority for the echo` cells of §3.3: **8** cite a stable table
identifier (`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`, `TABLE-NONEDGES`, `TABLE-PREDICATES`,
`TABLE-CODES`, `TABLE-TIER1-GATE`, `TABLE-VERIFICATION-CHECKS`); **4** do not (`Conditional nodes` → §3.2,
`Sub-stages` → "the §4.2 sub-stage table", `Rank groups` → "distinct ranks in §4.3", `Load-bearing
machine-readable tables` → "row count of the table directory in §17"). §3.3's preamble excuses only two
prose-set authorities. Row 16's universal is therefore false for 4 of 12 cells. **`R6-B2_REPRODUCED`.**

### 3.3 `R6-B3` — stale spec self-identity — **REPRODUCED**

Frozen H1 = `REVISION 4`; the "Revision identity" prose and "Spec-writing base SHA" prose also said revision
4; the string `revision 5` occurred **zero** times. Four numbered current-self-identity sites existed
(H1, revision-identity prose, spec-writing-base prose, §1.1 heading). **`R6-B3_REPRODUCED`.**

### 3.4 `R6-B4` — false instrument attribution — **REPRODUCED**

`I-12` is the **no-unbound-field** rule: a `retention_mode` field consumed by `P20` is bound, so `I-12`
**passes**. `V-12` is **consumer closure**: such a field names an existing predicate, so `V-12` **passes**
(and `§9.5` is not even in `V-12`'s declared domain). `V-18`'s token list contains no retention-selector
class, and its second clause is a branch-selector clause over four structural surfaces. All three
attributions are **false**, and the anti-selector rule consequently had **no working instrument** anywhere.
**`R6-B4_REPRODUCED`.**

---

## 4. Pre-edit review lanes (three, same base, one wave)

All three lanes spawned in one wave from the **same** base `c25be902…`, each in its own out-of-tree git
worktree under
`/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/`,
`REVIEW_ONLY`, declared `deepseek-flash` / reasoning `high`, no nested delegation. Neither lane wrote the
spec; each lane's `git diff --name-only <base> <lane>` is **exactly one path** (its own memo), and each
lane's spec blob at its head is `c35416c9…` (parent-verified).

| Lane | Scope | Memo commit | Memo blob | Verdict | Disposition |
|---|---|---|---|---|---|
| `RA6-revision-identity` | stale revision-4 identity; predecessor identity; false §1.1 universal; §1.1 load-bearing audit; minimum replacement | `54dbf3c56d7a1eefe8ac3d91c684e44cd88842bc` | `8095165c11d66ad2a2ba67e05ea153cdfc32b35c` | `REPRODUCED` | **ACCEPTED** |
| `RB6-special-slot-p20` | `nSpecialSlots`; per-slot disposition; measured −4/−6; P12 carriage; §8/P12/P20/gate mirrors | `e7256494389d04bb5655630ccc5541b9d364d4d3` | `3797631cbd13aac4315b42ed7fb5d6d9715f493c` | `REPRODUCED` | **ACCEPTED** |
| `RC6-anti-selector-instrument` | false `I-12`/`V-12`/`V-18` attribution; schema surfaces; count-neutral `V-18` extension | `b9c5e6cd69912f7984105050bf435b77fd4e834b` | `38a9b00db503a749666c1394379680352a246a4d` | `REPRODUCED` | **ACCEPTED** |

Memos preserved byte-identically under `docs/agent-runs/<run>/lanes/` (blob ids re-verified equal to the
lane-branch blobs).

**Model policy.** Each lane declared `deepseek-flash` / `high` in its spawn contract. `RB6` and `RA6`
reported effective `deepseek-flash` / `high` **observed** from runtime/session metadata; `RC6` reported
`NOT_OBSERVED` from inside its own session. The parent does not accept an unverifiable claim as *verified*:
the declared intent matches the session default, no lane self-escalated, no lane ran `max`, and **no lane's
result was accepted on model grounds** — every finding below was independently re-derived by the parent
(§3) before any edit.

### 4.1 Parent adjudication of lane findings

* `RA6`'s F4 **amendment 1 is material and was applied**: besides the history-policy rule, §1.1 row 16 also
  held the only statement of the **section-number-status rule** ("section numbers are navigational prose,
  which is permitted because they are not authority"). That rule was **migrated** to §3.3
  ("Authority citation form"), with a one-line reference added beside §17's `Section (navigational)` column.
* `RA6`'s F4 **amendment 2 (borderline) was applied**: the rule that mutable repository-wide statistics
  belong to the run ledger/audit was **migrated** into §1.1.D.
* `RA6` recommended also inlining revision-5's sha256 and line count. The parent kept predecessor identity to
  the **commit and blob** the governing instruction names; both were independently verified anyway and are
  recorded in §2 above.
* `RB6`'s item-4 answer (`P12_CAN_CARRY_THE_RULE = YES`) was adopted: **no new predicate id and no new
  failure code** were created; the rule rides `P12` / `SEAL_PROJECTION_ELISION_INVALID`.
* `RB6`'s item-5 suggestion to add `§8.2`'s `identity.json` enumeration to **`V-12`'s** domain was
  **declined** as outside the bounded fix: that asymmetry is pre-existing, `I-12`'s domain is already every
  declared schema, and `V-18` now names the `§8.2` enumeration explicitly for the selector rule only.
* `RB6`'s note that §8.3's `759`-byte / `265,101` manifest figure "becomes stale" was **not actioned**: the
  row is already declared `NOT_OBSERVED` (no such manifest exists) and §8.3 row 8 asserts no field
  cardinality, so no table-proved count changes.
* `RC6`'s class-B refinement was adopted, including the explicit clause that the future runtime policy
  decision's own `retention rule` field of §10.1 must not be consumed as a `P20` mode, and the statement
  that canonical-name scanning is **necessary but not sufficient**.
* `RC6`'s finding that the false attribution also appears in the **frozen** revision-5 `RB`/`CV2` memos was
  recorded as **disclosed, not rewritten** (historical evidence), and the sentence was added to §10.5's
  never-to-be-written list so it cannot be re-inherited.

---

## 5. Parent edit — one coherent Revision 6

The parent is the sole spec writer. Revision 6 was written coherently; no patch notes were appended and the
old §1.1 table was **replaced**, not retained below a new header.

| Surface | Change | Reason |
|---|---|---|
| H1; revision-identity prose; spec-writing base | `REVISION 6`; immediate predecessor = revision 5 (`4addd9c2…` / `c35416c9…`) with its disposition and named closeout; base = `c25be902…`; explicit statement that revision-6's **own** commit/blob/digest cannot appear in the file | `R6-B3`; self-reference prohibition |
| §1 table, design-authority row | "byte-unchanged since its introduction" | stale "unchanged by revision 4" claim |
| §1.1 | **deleted** the 16-row revision-2/3/4 remediation table; replaced by a five-part "Revision identity and predecessor" section (A current revision, B immediate predecessor, C predecessor disposition, D history policy — normative, E historical defect records by reference, F explicit non-claims) | `R6-B2`; root-cause representation policy |
| §3.3 | added **"Authority citation form"** — stable identities are authority; inline section numbers and §17's `Section (navigational)` column are navigational prose only; prose-set authorities are named as such | relocated load-bearing rule (RA6 F4) |
| §8.2 | `identity.json`'s `"the slot digests"` replaced by a **two-kind** field set (bound special-slot digests vs unbound all-zero special-slot **state**) | `R6-B1` representation ambiguity |
| §8.3 | new **"Special-slot disposition — all seven entries"** enumeration: −1/−3/−5/−7 `BOUND_RETAINED_OBJECT` Mode A, −2 `BOUND_ELIDED_MEASUREMENT` Mode B, **−4/−6 `UNBOUND_SPECIAL_SLOT`, MUST be all-zero, no object, outside Mode A / Mode B / `P20`**; measured `−4 = −6 = ALL_ZERO`; scoped to **this** seal schema; non-zero fails closed under `P12` | `R6-B1` normative closure |
| §8.7 | two-class claim scoped to the projection's **members and recorded evidence values**; −4/−6 stated outside the partition; unbound state added to the re-verifiable class; disposition points to §8.3 | `R6-B1` mirror |
| §5.2 `P12` | extended: in the supported seal schema a non-zero −4/−6 fails the predicate | `R6-B1` fail-closed rule (existing id/code) |
| §5.2 `P20` | `P20` applies to **recorded evidence values**; all-zero unbound slot entries are recorded slot **state** and outside the domain; no third mode | `P20` domain totality |
| §9.5 | removed the false `I-12`/`V-12`/`V-18` attribution; states the true relation (I-12/V-12 keep their purposes and are not relied on; `V-18` carries the selector prohibition; `P20` the runtime semantics); added the unbound-slot domain paragraph | `R6-B4` |
| §13.1 `SEAL_PROJECTION_ELISION_INVALID` | condition extended to a non-zero −4/−6 | `R6-B1` mirror |
| §14.2 rows 11 and 21 | row 11 requires −4/−6 all-zero; row 21 reads back the all-zero unbound state | `R6-B1` gate mirrors |
| §15 `V-18` | **one row, count-neutral**: class A (existing six-token security-branch selector list, preserved) + class B (retention-mode selectors: zero declared artifact fields whose declared **purpose** is to select/propose/declare/override/exempt a `P20` mode; canonical names listed for deterministic scanning only; schema semantics govern; the §10.1 policy-decision `retention rule` field is not a `P20` mode; non-overlapping with `V-12`) | `R6-B4` truthful instrument |
| §10.5 | added "the `I-12` or `V-12` instruments prove the no-producer-selected-retention rule" to the never-to-be-written list | prevent `R6-B4` re-entry |
| §13.1 removed/added-code headings | "Removed in this revision" / "Added in this revision" → **"relative to revision 2"**; added an explicit "not a changed-section list" sentence and re-derived `33 − 11 + 7 = 29` from the revision-2 and **current** `TABLE-CODES` sets | stale current-revision attribution; record honesty |
| §14.3 | "the frozen candidate" → this revision's spec-writing base `c25be902…` (measurements re-verified at that base; `scripts/` byte-identical across `7a1f75d9…` and `c25be902…`) | stale current-revision self-reference |
| §17 | "frozen candidate"/"frozen artefact" → this revision's frozen artifact; the revision-2-relative machinery paragraph rewritten with no current-revision attribution and an explicit "nothing here is a changed-section list" | stale self-reference; history policy |

**Load-bearing-rule migration record (required by the governing instruction).** The only rules whose sole
home was the deleted §1.1 table were (i) the history policy and (ii) the section-number-status rule, plus
the borderline (iii) statistics-placement convention. They are migrated to **§1.1.D (§3.3)**,
**§3.3 "Authority citation form" (+ §17 reference)** and **§1.1.D** respectively. Every other row of the old
table was a historical/summary echo of a rule already normative elsewhere (per-row audit in `RA6` §F4,
independently re-derived by the parent). **No other load-bearing rule was lost, and A′ was not touched.**

**Non-blocking revision-5 residue left untouched deliberately** (no opportunistic cleanup): stale
"consumption record" wording; `S3` target-safety authorship accounting; Mode-A reference-class clarity;
`S1`/`S2`/`S3` consumer-column completeness; row 21's "from `B`'s tree alone" scope; `V-17`'s tree-object arm;
the `§5.2` "none is described as enforced" sentence; and the denotational note on `TABLE-STAGES`.

---

## 6. Pre-freeze static battery (parent, deterministic)

Run against the candidate before the freeze commit (script kept out of the repository; results recorded
here):

```
counts            nodes 12 · conditional 0 · stages 9 · sub-stages 5 · rank groups 10
                  edges 28 · non-edges 3 · predicates 29 · codes 29 · V-rows 21 · gate rows 21
                  load-bearing tables 8
edge ranks        0 violations; ranks used = {0..9} = declared set (V-4/V-5/V-3)
non-edges         declared set == the three rank-1 equal-rank pairs (V-6)
bijection         29 predicates ↔ 29 codes, zero orphans, zero many-to-one, zero duplicates (V-7)
classes           all 29 predicates MACHINE_REQUIRES_TIER1 (V-10)
gate coverage     zero unguarded MACHINE_REQUIRES_TIER1 predicates; P22 named by row 19;
                  P23 named by row 20; row 21 names no predicate (P22/P23 non-recursive)
revision identity H1 / revision-identity prose / §1.1 all say REVISION 6; "REVISION 4" and
                  "REVISION 5" occur 0 times; "frozen candidate" occurs 0 times
§1.1             old remediation table absent; no authority-cell universal; load-bearing rules relocated
special slots     all seven positions have an explicit disposition; −1/−3/−5/−7 Mode A;
                  −2 Mode B; −4/−6 UNBOUND all-zero outside P20; non-zero ⇒ P12 fail-closed
P20               exactly two modes; MEASUREMENT_ONLY_DIGEST_KEYS exactly two members;
                  unbound slot state outside the domain; no Mode C
V-18              exactly one V-row; class A preserved; class B present; counts unchanged
attribution       "would violate `I-12`, `V-12` and `V-18`" absent
forbidden arrow   `→` occurs exactly once (the ban itself)
placeholder scan  no TODO/TBD/FIXME/XXX/empty-heading hits under V-20's stated rule
privacy scan      no local-user-path class; no personal value
identity scan     no 64-hex digest of this spec; the only 40-hex values are predecessor/authority/base ids
```

---

## 7. The one immutable Revision-6 freeze

Created **once**, before the certification wave, on the controller branch. **No character of the
specification was changed after this commit, and none will be.**

```
REVISION6_SPEC_FREEZE_COMMIT   70ed8b67437a562d4fbe57193b1e3929822c6db6
REVISION6_SPEC_BLOB           93f334a07625a6ef74082c7c14b2ea156d36e969
REVISION6_SPEC_SHA256         d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f
REVISION6_SPEC_LINES          1501
FILES CHANGED BY THE FREEZE   exactly 1 (the spec path)
```

The freeze commit is the **certified spec subject commit**; its identity is recorded only here and in the
closeout, never inside the spec.

---

## 8. Certification wave — four fresh lanes from the same freeze commit

To be completed after the wave; see §9.

---

## 9. Post-verdict state reconciliation

To be completed after the verdict.
