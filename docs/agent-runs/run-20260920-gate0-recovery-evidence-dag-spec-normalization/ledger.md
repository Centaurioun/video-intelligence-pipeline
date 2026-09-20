# Run ledger — Gate-0 Recovery Evidence-DAG Spec Normalization and Final Remediation

**Run id:** `run-20260920-gate0-recovery-evidence-dag-spec-normalization`
**Owner:** Gate-0 coordinator (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical integrator.
**Repository:** `video-intelligence-pipeline`
**Branch:** `controller/gate0/portfolio-v1`
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`

---

## 1. Start-of-turn synchronization (frozen base)

| Item | Value |
|---|---|
| base / frozen base SHA (`HEAD`) | `7a1f75d92df8e460745134fb5a178f6f07452078` |
| `origin/controller/gate0/portfolio-v1` | `7a1f75d92df8e460745134fb5a178f6f07452078` — equal to local `HEAD` |
| `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` |
| local `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — equal to `origin/main` |
| `git fetch --prune origin` | executed; no divergence; no non-fast-forward condition |
| ancestry | local `controller/gate0/portfolio-v1` is not behind its remote; `main` and `origin/main` are identical |
| pre-existing untracked state | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` — preserved, not added, not deleted |

No child was spawned before this base was recorded.

---

## 2. Subject verification — the remediated-against revision

| Item | Declared | Observed | Verdict |
|---|---|---|---|
| `SPEC_PATH` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | present | — |
| `SPEC_BLOB` | `7778b5cf57653e9eee1ec102031096c5d9446400` | `7778b5cf57653e9eee1ec102031096c5d9446400` | MATCH |
| `SPEC_SHA256` | `763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179` | `763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179` | MATCH |
| `SPEC_LINES` | `1251` | `1251` | MATCH |

Authority blobs re-resolved read-only at this base, all MATCH against the spec's §1 declarations:

| Authority | Declared blob | Observed blob |
|---|---|---|
| `docs/architecture/CANONICAL_CONTRACTS.md` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| C² rev-6 `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` |
| revision-9 plan `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` |
| design ruling `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` | `8259d48aac1bac40878a5288fc70e95f353431ac` | `8259d48aac1bac40878a5288fc70e95f353431ac` |

The design ruling authority path resolves at this base (it did **not** exist at the revision-2 base).

**Frozen documents read in full (read-only, not modified):** the current spec; the revision-3 remediation
closeout; the revision-3 remediation ledger; `RA`/`RB`/`RC`/`RD`; `RR1`–`RR4`; the formal design ruling;
`COORDINATOR_STATE.md`; the build-output identity architecture review; `CANONICAL_CONTRACTS.md`; C² rev-6;
the frozen revision-9 plan.

---

## 3. Classification of this turn

This turn is **not** an Evidence-DAG architecture reconsideration. `A′` remains selected. The repeated
failure class is **spec-representation / record honesty**: derived counts duplicated manually,
cross-references duplicated manually, coverage claims duplicated manually, and strong prose claims
outliving the tables that govern them. No fresh repository evidence proves `A′` impossible; this turn
found none and proposes no architectural change.

---

## 4. Record honesty — corrections to the frozen run record (forward only)

The frozen revision-3 remediation closeout is **preserved unmodified**. Its summary figures are corrected
here, forward. These corrections are themselves `META-1` and `META-2`.

### 4.1 `META-1` — canonical blocker count

**Frozen summary sentence:** "The four lanes reported 10 distinct identifiers. They deduplicate to
**seven distinct material defects** plus one composite."

**Independent verification result: `META-1` is NOT a numeric defect.** The frozen closeout's own canonical
blocker table (§"Material blockers — canonical union (deduplicated)") contains exactly **eight** rows —
`MB-A`, `MB-B`, `MB-C`, `MB-D`, `MB-E`, `MB-F`, `MB-G`, `MB-H` — and **seven distinct defects plus one
composite = eight**. The sentence and the table agree. Shared with NR3, which measured the same eight rows.

**Optionally sharpened wording (removes the additive ambiguity, changes no value):** *"They deduplicate to
**eight canonical rows: seven distinct material defects plus one composite** (`MB-A`…`MB-G`, and
`MB-H`)."*

**Secondary non-blocking observation (recorded, not corrected as a blocker).** The preceding clause "The
four lanes reported 10 distinct identifiers" is **not reproducible** by identifier extraction from the four
certifier memos, which carry **14** lane-local material-blocker identifiers — `RR1-MB-1`…`RR1-MB-4` (4),
`MB-RR2-1`…`MB-RR2-3` (3), `RR3-MB-1`/`RR3-MB-2` (2) and `MB-α`…`MB-ε` (5). The closeout does not define
the counting unit, so **10** cannot be confirmed or refuted from the frozen bytes. Recommended forward
wording: state the unit, or delete the number.

### 4.2 `META-2` — `MB-1`…`MB-13` closure count

**Frozen summary sentence:** "**Six of thirteen are closed; seven require a further pass.**" The frozen
closeout's §"Step size achieved" paragraph repeats "Six of thirteen material blockers are closed", and its
parent-verification paragraph is consistent with that reading.

**Observed:** the frozen closeout's own `MB-1`…`MB-13` status table classifies its rows as:

| Class | Count | Exact ids |
|---|---|---|
| table-classified `CLOSED` | **10** | `MB-3`, `MB-4`, `MB-5`, `MB-7`, `MB-8`, `MB-9`, `MB-10`, `MB-11`, `MB-12`, `MB-13` |
| table-classified `NOT fully closed` | **3** | `MB-1`, `MB-2`, `MB-6` |

**`META-2` IS a defect.** The frozen prose and the frozen table **disagree**: the prose says 6 / 7, the
table says 10 / 3. Independently re-derived by the parent and by NR3 with the same result.

**Root cause (recorded forward).** The number **7** is correct in the *canonical* id space ("seven distinct
material defects" plus the `MB-H` composite) and was then reused in the *`MB-n`* id space, where the correct
value is **3**. The frozen closeout's §"Step size achieved" sentence is where the two id spaces collide.

**Corrected wording (recorded forward; the frozen closeout is not edited):**

- for the summary sentence: *"**Ten of thirteen are closed; three require a further pass** — `MB-1`, `MB-2`
  and `MB-6`."*
- for the step-size paragraph: *"Ten of thirteen material blockers are closed, …"*
- for the residual count in that paragraph and its closing sentence: *"**eight canonical defect rows**
  (seven distinct material defects plus the one composite group `MB-H`)"* — not "seven residual defects",
  which conflates the canonical id space with the `MB-n` id space.

### 4.3 Corrections to the frozen remediation ledger's static battery (`MB-C`)

The frozen ledger `§11` contains false `PASS` rows. **The frozen ledger is not edited.** Its values are
corrected here, and the new ledger's battery (§11 below) is the authoritative re-measurement.

| Frozen ledger row | Frozen value | True measured value | Derivation |
|---|---|---|---|
| `tier-1 gate rows` | `21 / 21 / PASS` | **`20 / 20`** | row count of the §14.2 table |
| `predicates named by ≥1 gate row` | `29/29 / 29 / PASS` | **`28/29`** — `P22` is named by no §14.2 table row | set difference, §5.2 predicate set minus §14.2 row-named set |
| `normative use of the forbidden arrow` | `0 / 0 / PASS` | **`2`** — §8.4 and §11 (both repaired by this turn's revision) | occurrences of `→` outside the ban statements in the pre-revision bytes |
| `P-MB-4` basis | "appears only in the ban statements" | **false** — two normative uses existed | as above |
| `P-MB-15` basis | "names `P25` correctly" | **false** — §12.3 named `P24` | §12.3 text against §5.2 |
| `P-MB-18` basis | "every count-bearing check re-counts the table it names" | **not achieved** — `V-9` self-falsified; the indexed-invariant echo had no instrument | `V-9` method cell against measured digit-bearing token count; §3.3 "Checked by" cell against §15 |

`P-MB-4`, `P-MB-15` and `P-MB-18` therefore remained **NOT fully closed** in revision 3.

### 4.4 The frozen ledger's `V-9`-adjacent claim

`V-9`'s method cell asserted "exactly one code token in this revision contains a digit". `MEASURED`
against revision 3: **two** §13.1 code tokens contain a digit — `S8_NOT_RETAINED_EXACTLY` and
`GENERATION_B_TIER1_GATE_UNMET`. This turn deletes the assertion entirely rather than correcting the
literal (`MB-A`), because the count is irrelevant to `V-9`'s binding purpose.

---

## 5. Canonical residual set and authoritative residual table

**This table is the ONE authoritative residual surface for this turn.** Every summary sentence in this
ledger, in the lane memos, and in the closeout is derived from it. No summary figure in this turn may be
typed independently of these rows.

The set is the frozen closeout's canonical residual union (`MB-A`…`MB-H`) plus the two record-honesty
corrections this turn introduces (`META-1`, `META-2`).

| ID | Kind | Defect | Owner lane(s) | Parent verification | Status |
|---|---|---|---|---|---|
| `MB-A` | single | §15 `V-9` asserts a digit-bearing code-token count that the frozen §13.1 falsifies, and the assertion is irrelevant to the check's purpose | NR1 | CONFIRMED | see §8 |
| `MB-B` | single | `P22` is named by no §14.2 table row, so `V-10`'s "zero unguarded" is unproducible; `P23`'s coverage domain is self-referential; §14.2's prose misattributes the coverage clause to `P22` | NR1 | CONFIRMED | see §8 |
| `MB-C` | single | the frozen ledger §11 records false `PASS` rows and three false closure bases | parent (`§4.3`) | CONFIRMED | see §4.3 |
| `MB-D` | single | §12.4 carries a live absolute team-identifier claim contradicted by the retained `CodeDirectory` | NR2 | CONFIRMED | see §8 |
| `MB-E` | single | §8.4 still defines `S8` as derived from the retained payload, contradicting its own exact-byte-retention model | NR2 | CONFIRMED | see §8 |
| `MB-F` | single | §12.3 names `P24` for the raw-discovery prohibition; the governing predicate is `P25` | NR1 | CONFIRMED | see §8 |
| `MB-G` | single | §3.1's digest-home cells for `S2`, `S3`, `S4` say "digest in `S10`", contradicting §3.1's single-valued rule, §4.2's `N6c` permitted set, §4.4 and `P18c` | NR2 | CONFIRMED | see §8 |
| `MB-H` | composite | cross-reference / attribution / count-accuracy set; sub-items individually verified | NR3, NR4 | CONFIRMED | see §8 |
| `META-1` | record (NOT A DEFECT) | frozen closeout's canonical blocker count verified against its own eight canonical rows: **seven distinct + one composite = eight**. Sentence and table agree | NR3, parent (`§4.1`) | NOT A DEFECT | **NO CORRECTION REQUIRED** (§4.1); one optional de-ambiguation of the wording and one secondary non-blocking observation |
| `META-2` | record | frozen closeout's `MB-1`…`MB-13` closure summary ("six / seven") against its own table (10 / 3) | NR3, parent (`§4.2`) | CONFIRMED | CORRECTED FORWARD (§4.2) |

**`CANONICAL_RESIDUAL_SET`** = `{MB-A, MB-B, MB-C, MB-D, MB-E, MB-F, MB-G, MB-H, META-1, META-2}`
**`CANONICAL_RESIDUAL_COUNT`** = **10** (derived: count of the identifier rows of the table above). Of
those ten, **nine are confirmed defects** (`MB-A`…`MB-H`, `META-2`) and **one is not** (`META-1`). The
spec-defect subset is `MB-A`…`MB-H`, derived count **8** (seven distinct plus the composite).

### 5.1 `MB-H` composite sub-items (individually verified)

| Sub-item | Defect | Authority for the correct value |
|---|---|---|
| `MB-H.1` | §3.3 attributes the dependency-edge count echo to a check that does not perform the row count | §15 (`V-4` is the row-count instrument) |
| `MB-H.2` | §3.3 attributes the indexed-invariant echo to a check that performs no invariant count, so the echo has no instrument | §6 / §15 |
| `MB-H.3` | §13.1's "Added in this revision" list under-declares the true added set against revision 2 | §13.1 code sets, revision 2 vs revision 3 |
| `MB-H.4` | §17's removed-code arithmetic is wrong (11 removed, not 12) | §13.1 code sets, revision 2 vs revision 3 |
| `MB-H.5` | normative uses of the forbidden arrow `→` survive | §4.3 |
| `MB-H.6` | §1.1's change-log cross-references point at section numbers that do not exist in revision 3 | heading set of revision 3 |
| `MB-H.7` | §15 `V-18`'s Expected cell is not literally satisfiable for its own Method | §15 |
| `MB-H.8` | §15 `V-20`'s stated rationale is inaccurate though the row returns zero | §15 |

---

## 6. `MB-1`…`MB-13` closure — derived from the frozen revision-2 register, re-scored by this turn

`CURRENT_REMEDIATION_SET` is exactly the thirteen numbered material blockers of
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md`. Normalization key: the
literal `MB-<n>` identifier of that closeout.

**Derived counts at the frozen revision-3 closeout (table-derived reading):** 10 `CLOSED` / 3
`NOT fully closed` — see §4.2. **Status after this turn's remediation** is recorded in §9.

---

## 7. Document-normalization rule adopted by this turn

For every **derived** fact there is exactly one authoritative home. **If a value can be derived from a
normative table, prose must not re-state the numeric value unless a named mechanical check re-derives it
from that table.** Load-bearing tables carry stable semantic identifiers (§10), and normative
cross-references cite the identifier rather than a mutable section number. Section numbers may remain
navigational prose; they are not authority.

---

## 8. Lane registry

### 8.1 Root-cause review wave — four `REVIEW_ONLY` lanes, one common frozen base

All four lanes were spawned from the exact frozen base `7a1f75d92df8e460745134fb5a178f6f07452078`, each in
its own isolated worktree and branch. No lane edits the specification.

| Lane | Scope | Branch | Effective model / reasoning |
|---|---|---|---|
| `NR1` | predicate / gate / failure vocabulary (`MB-A`, `MB-B`, `MB-F`) | `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/NR1` | recorded in §8.3 |
| `NR2` | `S8` / `S9` / digest homes / privacy (`MB-D`, `MB-E`, `MB-G`) | `…/NR2` | recorded in §8.3 |
| `NR3` | cross-reference / count / assertion inventory (`MB-H`, `META-1`, `META-2`) | `…/NR3` | recorded in §8.3 |
| `NR4` | document normalization / YAGNI: duplicated derived facts and deletable strong prose | `…/NR4` | recorded in §8.3 |

### 8.2 Parent spec normalization

The parent is the **sole spec writer** and made **one** coherent revision. It is recorded in §12.

### 8.3 Effective model/reasoning verification

Recorded in §13 after the wave settles.

---

## 9. Residual dispositions after this turn's remediation

| ID | Disposition | Basis |
|---|---|---|
| `MB-A` | recorded forward in §9.1 | — |
| `MB-B` | recorded forward in §9.1 | — |
| `MB-C` | recorded forward in §4.3 | — |
| `MB-D` | recorded forward in §9.1 | — |
| `MB-E` | recorded forward in §9.1 | — |
| `MB-F` | recorded forward in §9.1 | — |
| `MB-G` | recorded forward in §9.1 | — |
| `MB-H` | recorded forward in §9.1 | — |
| `META-1` | CORRECTED FORWARD (§4.1) | frozen closeout preserved; corrected summary stated |
| `META-2` | CORRECTED FORWARD (§4.2) | frozen closeout preserved; table-derived counts stated |

**Dispositioned: 10. Undispositioned: 0.** (Derived: count of the identifier rows of the table above.)

### 9.1 Per-blocker remediation detail

*(populated from the NR lane findings and the parent's applied revision; see §12 for the frozen candidate)*

---

## 10. Stable table identities adopted

Every load-bearing table carries a stable semantic identifier. Normative cross-references cite the
identifier; section numbers remain navigational prose and are **not** authority.

**Single authoritative home.** The identifier set is declared **once**, in the table directory of the
frozen spec's §17, and is measured by `V-15`. This ledger therefore records **no second copy** of that
directory — a duplicated identifier list would be exactly the defect class this turn exists to remove.
The identifiers introduced by this turn are:

`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES` (the sole graph of record), `TABLE-NONEDGES`,
`TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`, `TABLE-VERIFICATION-CHECKS`.

The §3.3 derived-echo table and every normative cross-reference introduced or corrected by this turn cite
one of those identifiers; the two identifiers `I-1` and `I-2` remain the **invariant** names of §6 and are
no longer used as table names, which removes the previous token collision.

---

## 11. Deterministic static battery — run by the parent on the frozen candidate

*(populated after freeze; see §12)*

---

## 12. Frozen candidate identity

*(populated after freeze)*

---

## 13. Lane dispositions

*(populated after the wave settles)*

---

## 14. End-of-turn synchronization

*(populated at end of turn)*
