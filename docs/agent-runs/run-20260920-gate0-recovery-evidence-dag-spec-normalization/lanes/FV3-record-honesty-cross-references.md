# FV3 — Final-review certification lane: record honesty / counts / cross-references / strong-prose assertions

## 1. Header

| Item | Value |
|---|---|
| Lane | **FV3** — record honesty, counts, cross-references, strong-prose assertions |
| Run | `run-20260920-gate0-recovery-evidence-dag-spec-normalization` |
| Frozen base SHA (`HEAD`) | `95547c7c1432e38bc9105d0f0d2ec3d1d154167f` (verified: `git rev-parse HEAD`) |
| Branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FV3` |
| Worktree | `/tmp/g0norm/FV3` |
| Effective model / reasoning (**observed from my own session descriptor**) | `provider: deepseek-official`, `agentModel: deepseek-flash`, `agentReasoningEffort: high` — read from `~/.dsh/sessions/…/700048d3-…/session.v3.jsonl.zstd`, record `{"type":"subagent/descriptor", … "agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}`, `delegationDepth: 1`, `parentSession: session-38bc4ce2-075d-4931-9679-31620b225cd3`. **VERIFIED EFFECTIVE** against the assignment. |
| Write mode | **`REVIEW_ONLY`** — this memo is the only path I created or modified. No other file, no spec text, no lane memo, no ledger, no closeout was edited. One `git add` + one `git commit` of this single file on my own branch. Nothing pushed. No children spawned. |

**Verified subject identity** (`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`):

```
$ git rev-parse HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
155c981e849fd09525917e09b3e0c0592408923b          == FROZEN_SPEC_BLOB      ✓
$ git cat-file blob HEAD:<path> | shasum -a 256
9e3ec6feebaf4b2ec0c0c3487b725a916bddaaad2ca2407d6b9ec35e73668c52  == FROZEN_SPEC_SHA256  ✓
$ git cat-file blob HEAD:<path> | wc -l
1306                                              == FROZEN_SPEC_LINES    ✓
```

The whole 1306-line document was read. Revision-2 (`git cat-file -p 1c0bc3e95ceee06935f35fae407ea01389ca9550`,
1099 lines, sha256 `37ad082b…`) and revision-3 (`7778b5cf57653e9eee1ec102031096c5d9446400`, 1251 lines,
sha256 `76393105…`, the start-of-turn subject recorded in this turn's ledger §2) were read for diffing.
`git diff 7a1f75d9 95547c7c -- <spec>` = **182 insertions / 127 deletions** (1251 → 1306).

**Evidence limitation (disclosed, not a defect).** The preserved local Stage-B fixture
`.stage-b-build/StageBSandboxRunner.app` is **absent** from this isolated worktree (`ls .stage-b-build/` →
`No such file or directory`). Every *arithmetic* sub-claim of §8.3/§8.4 was re-derived (all hold — see §2),
but the fixture-level `MEASURED` byte digests and §14.3's `CodeResources` claim were **not** re-measured by
this lane. Repository-side §14.3 claims *were* re-verified (see §2).

---

## 2. Positive verification results (scope items 1–4, 6)

**Item 1 — every §3.3 declared echo vs its table, mechanically re-derived. All 12 rows are numerically
CORRECT, and all 12 `Checked by` cells name a check that does perform that derivation.**

| §3.3 row | Declared | Mechanically observed | Authority table | `Checked by` performs it? |
|---|---|---|---|---|
| Nodes | 12 | `TABLE-NODES` data rows = **12** | §3.1 | `V-1` yes (counts §3.1 S-rows) |
| Conditional nodes | 0 | §3.2 declares none | §3.2 | `V-2` yes |
| Stages | 9 | `TABLE-STAGES` §4.1 rows = **9** | §4.1 | `V-2` yes |
| Sub-stages | 5 | §4.2 rows = **5** | §4.2 | `V-2` yes |
| Rank groups | 10 | distinct ranks in §4.3 = **10** (`0`…`9`) | §4.3 | `V-3` yes |
| Dependency edges | 28 | `TABLE-EDGES` rows = **28** | §4.4 | `V-4` yes |
| Declared non-edges | 3 | `TABLE-NONEDGES` rows = **3** | §4.5 | `V-6` yes |
| Predicates | 29 | `TABLE-PREDICATES` rows = **29** (unique 29) | §5.2 | `V-8` yes |
| Distinct failure codes | 29 | `TABLE-CODES` rows = **29** (unique 29) | §13.1 | `V-11` yes |
| Verification checks | 21 | `TABLE-VERIFICATION-CHECKS` rows = **21** (`V-1`…`V-21`) | §15 | `V-13` yes |
| Tier-1 gate rows | 21 | `TABLE-TIER1-GATE` rows = **21** | §14.2 | `V-14` yes |
| Load-bearing machine-readable tables | 8 | §17 directory rows = **8** | §17 | `V-15` yes |

**No echo exists without an instrument:** the 12 rows map onto exactly the 10 distinct checks named in
§15's honest-limits sentence (`V-1, V-2, V-3, V-4, V-6, V-8, V-11, V-13, V-14, V-15`), which I confirmed is
the *complete* set of §15 rows whose Expected compares against a §3.3 echo. Two uninstrumented
cardinalities survive outside §3.3 (findings FV3-10).

**Item 2 (values) — delta arithmetic.** Mechanical set differences:
- Codes, rev-2 §12.1 → frozen §13.1: rev-2 **33** rows, frozen **29** rows, **added 7 / removed 11**,
  `33 − 11 + 7 = 29` ✓. The declared *cardinalities* (`seven` new, `Eleven` removed) are correct; the
  `seven`-row *enumeration* is wrong (FV3-02).
- Edges, rev-2 → frozen: **38 → 28** = 10 removed ✓; non-edges **7 → 3** = 4 removed ✓; nodes: `S5`/`S6`
  undefined ✓. §17's "two conditional nodes, ten dependency edges, four declared non-edges" is CORRECT.
- Fixture arithmetic re-derived: `259392+514+2200+52+892+811+481 = 264,342` ✓; `265,101 − 264,342 = 759` ✓;
  `12 + 5×8 = 52` ✓; `20,464 − 7,248 = 13,216` ✓; `767 + 1 = 768` ✓; `16 × 16,384 = 262,144 ≥ 259,392` ✓.
- §16 "227-row matrix": `TOTAL (rows in this matrix) = 227 rows` ✓. §16.2 `PRIOR_MATERIAL_SET` = 18 distinct
  `P-MB-n` ids ✓; `CURRENT_REMEDIATION_SET` = `MB-1`…`MB-13` = 13 ✓.
- §14.3 repository claims re-verified read-only: `scripts/verify-stage-b-sandbox.py:453` returns
  `V3_CERTIFICATION_WALK_NOT_YET_WIRED` ✓; the verifier `add_argument` surface is exactly
  `receipt, --repeat-receipt, --allow-real, --os-evidence-capture, --target-safety-artifact, --now,
  --certification-surface` ✓; `scripts/stage-b-signed-controller.py:544 add_argument("--app", required=True)` ✓;
  `echo "$APP"` at `scripts/stage-b-build-app.sh:23` ✓; `ENTITLEMENT_ALLOWLIST_VIOLATION` matches **no**
  Python file ✓; `derive_target_safety_state(*, artifact, receipt_intent_label, run_config_digest,
  receipt_schema_version, now)` takes **no** inventory parameter ✓; no `docs/gate0/runs/` exists ✓.

**Item 3 — cross-references.** §-token enumeration: **230 token instances, 57 distinct targets**. Every
reference to **this** document resolves to an existing heading. The only non-resolving targets are exactly
the four external ones the brief names, and each is correctly attributed:
`§6.3` (L125 "design record §6.3"), `§11.5` (L405, L1154 "C² rev-6 §11.5"), `§15.3` (L748 "C² §15.3"),
`§28` (L749, L923 "C² rev-6 §28"). **The §1.1 column headers do scope correctly**: L39 reads
"Revision-2 defect (section numbers are **revision-2** self-references and are not revision-3 numbers)" and
"Revision-3 disposition (section numbers are **revision-3**)" — and the four revision-2 coordinates that
NR3/NR4 flagged (`§7.6`, `§11.4`, `§14`, `§9.2`) have all been removed from the left column, which now
contains **no** `§` token at all (verified cell-by-cell for L40–L55). **One stale right-column reference
survives** (FV3-05).

**Item 4 — stable table identities.** All **8** `TABLE-*` identifiers used anywhere in the document are
declared in the §17 directory (`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`, `TABLE-NONEDGES`,
`TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`, `TABLE-VERIFICATION-CHECKS`; mention counts
10/3/8/3/10/9/6/7 — no undeclared `TABLE-*` identifier exists). Directory row count **8** = §3.3 echo ✓. `V-15` can produce its
expected result ✓. Two identity-granularity residues: FV3-09 (one id, two tables) and FV3-04 (`I-1`/`I-2`
still used as table names).

**Item 6 — forbidden arrow.** U+2192 occurrences in the frozen document: **1**, at §4.3 L258:
``Two relations are used, with disjoint symbols. The character `→` is **forbidden** in normative statements.``
→ **normative uses: 0.** The ban is declared at §4.3, dependency edges use `C ⟸ P` (8 uses) and execution
order uses `X ≺ Y` (12 uses). Progression 2 (rev-2) → 4 (rev-3, of which 2 normative at rev-3 L575/L814)
→ **1** (frozen) confirms this turn's repair of `MB-H.5`/`MB-H.6`'s arrow item.

---

## 3. Ordered findings

Severity scale: `BLOCKER` = falsifies a normative statement, breaks a stated instrument, or leaves a
required property unproven; `MAJOR` = material record/cross-reference/attribution defect that should not be
certified past; `MINOR` = cosmetic/normalization residue, no value wrong.

---

**FV3-01 — BLOCKER — §3.1 asserts a dependency-edge type that the sole graph of record does not contain.**

- **LOCATION:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` §3.1, **L177**.
- **EVIDENCE:** L177 reads "The separate `S9 ⟸ S2` `RECORDS_DIGEST` edge and `S8 ⟸ S2`
  `RECORDS_IDENTITY` edge are **sealed-payload and identity bindings**, not digest homes." But `TABLE-EDGES`
  contains exactly **one** `S9`⟸`S2` edge — row 8 — and this turn retyped it:

  ```
  $ python3 … TABLE-EDGES extraction (28 rows)
  edges S9 <- S2: [(8, 'S9', 'S2', 'RECORDS_IDENTITY')]
  edges S8 <- S2: [(10, 'S8', 'S2', 'RECORDS_IDENTITY')]
  $ git diff 7a1f75d9 95547c7c   →   -| 8 | `S9` | `S2` | `RECORDS_DIGEST` | …
                                     +| 8 | `S9` | `S2` | `RECORDS_IDENTITY` | …
  ```

  No row of `TABLE-EDGES` carries `S9`/`S2`/`RECORDS_DIGEST`. §4.4 L280 declares "*No dependency may be
  inferred from prose: this table **is** the sole graph of record*". The prose therefore names an edge that
  the graph of record does not contain, and it is precisely the pre-edit type that the MB-G repair changed
  in the table only.
- **VERDICT:** **CONFIRMED** — repair is a one-word prose edit (`RECORDS_DIGEST` → `RECORDS_IDENTITY` at
  L177); it must not be certified as-is because the document elsewhere forbids exactly this inference.

---

**FV3-02 — BLOCKER — §13.1's "seven codes are new" enumeration contains a code revision 2 already had.**

- **LOCATION:** §13.1, **L1041–L1050**.
- **EVIDENCE:** mechanical set difference of the §13.1 code tokens against revision-2 §12.1 (blob
  `1c0bc3e9…`, 33 rows):

  ```
  ADDED rev2 -> rev4: 7
    + AUTHORITY_CONSUMPTION_NOT_RECORDED   + AUTHORITY_ECHO_MISMATCH
    + ENVELOPE_REFERENCE_NOT_ACCEPTED      + GATE_COVERAGE_INCOMPLETE
    + RAW_DISCOVERY_RETAINED               + S8_NOT_RETAINED_EXACTLY
    + SEAL_IDENTITY_HOME_INCOMPLETE
  REMOVED rev2 -> rev4: 11        net: 33 -> 29  (= -4)  ✓ consistent with §3.3
  ```

  The frozen paragraph declares `**seven** codes are new:` and then enumerates **eight** —
  the seven above **plus `EVIDENCE_REFERENCE_UNRESOLVED`**, which is present in revision 2's own table
  (`git cat-file -p 1c0bc3e9… | grep -n EVIDENCE_REFERENCE_UNRESOLVED` → rev-2 §12.1 line **847**, and rev-2
  P22 row and `N7` cell also name it). The trailing clause "the remaining two — `GATE_COVERAGE_INCOMPLETE`
  and `ENVELOPE_REFERENCE_NOT_ACCEPTED` — are the two named immediately above" is self-contradictory (both
  were already named). This is **new this turn**: rev-3's paragraph named 3 codes, and both NR1 (`NR1-4b`)
  and NR3 (`NR3-F03`) supplied the true 7-set to the parent, whose text merged NR1's erroneous
  minimal-correction naming (`EVIDENCE_REFERENCE_UNRESOLVED`) with NR3's correct set.
- **VERDICT:** **CONFIRMED** — delete "`EVIDENCE_REFERENCE_UNRESOLVED` (reference closure), " from the list
  and drop the trailing "remaining two" clause. The companion cardinality `**Eleven** codes are removed` is
  **correct** (verified 11), though its sentence "the removed set is enumerated in the two paragraphs above"
  is a superset claim: those paragraphs name **14** codes, of which `OWNER_RULING_NOT_PRIOR`,
  `OWNER_RULING_SCOPE_MISMATCH` and `TARGET_SAFETY_NOT_VALIDATED` were already absent from revision 2's
  table (rev-2's own "**Removed from revision 1**" paragraph names all three), so they are **not** members
  of this revision's removal delta.

---

**FV3-03 — BLOCKER — §12.6 states the privacy guarantee's scope twice, incompatibly.**

- **LOCATION:** §12.6, **L956–L967** vs **L969–L970**.
- **EVIDENCE:** enumeration A: "*It binds four surfaces: the Generation-B evidence package **and seal**
  (`S13`, `S9`); this specification **and the C² rev-6 contract it defers to**; the design-ruling record
  **and the formal state surface**; and the operational run artifacts of the generation, including the
  tracked run ledger.*" Enumeration B: "*This guarantee's scope is **exactly:** the Generation-B evidence
  package; this formal specification; the design-ruling record of §2.2; and operational run artifacts
  authored by the remediation and later turns.*" B silently drops **C² rev-6** and **`COORDINATOR_STATE.md`
  (the formal state surface)** and narrows the artifact class. Both are four-item lists and B says
  "exactly", so at least one is false, and a reader cannot tell which surfaces the guarantee binds.
- **VERDICT:** **CONFIRMED** — make the two enumerations identical (or delete one). This is the strongest
  surviving §12.6 privacy-scope defect and it is the class (§12/MB-13 scope honesty) this turn exists to close.

---

**FV3-04 — BLOCKER — this turn's ledger does not discharge the record-honesty obligations its own
authoritative residual table asserts.**

- **LOCATION:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/ledger.md`
  §5, §9, **§9.1**, **§11**, **§12**, **§13**, **§14**; §10.
- **EVIDENCE:**
  - §9.1 `### 9.1 Per-blocker remediation detail` = `*(populated from the NR lane findings and the parent's
    applied revision; see §12 for the frozen candidate)*` — **empty**; yet §9's table gives every one of
    `MB-A`…`MB-H` the basis "*recorded forward in §9.1*" and closes with
    "**Dispositioned: 10. Undispositioned: 0.** (Derived: count of the identifier rows of the table above.)".
  - §11 `## 11. Deterministic static battery — run by the parent on the frozen candidate` = `*(populated
    after freeze; see §12)*` — **empty**.
  - §12 `## 12. Frozen candidate identity` = `*(populated after freeze)*` — **empty**: the frozen candidate
    blob `155c981e849fd09525917e09b3e0c0592408923b`, sha256 `9e3ec6fe…` and 1306 lines appear **nowhere**
    in the ledger (`grep -n '155c981e\|9e3ec6fe\|1306' ledger.md` → no hits; only the base SHA `7a1f75d9`
    is recorded, at §1/§8.1).
  - §13 `## 13. Lane dispositions` = `*(populated after the wave settles)*` — **empty**; §14
    `## 14. End-of-turn synchronization` = `*(populated at end of turn)*` — **empty**.
  - §10 asserts the identifiers "`I-1` and `I-2` remain the **invariant** names of §6 and are no longer used
    as table names, which removes the previous token collision". **False against the frozen artifact**: the
    §17 directory reads "| `TABLE-EDGES` | dependency edge table (`I-1`) — the sole graph of record | §4.4 |"
    and "| `TABLE-NONEDGES` | declared non-edges at shared ranks (`I-2`) | §4.5 |", and the §4.4/§4.5
    headings carry `(I-1)`/`(I-2)`, while §6 defines `I-1`/`I-2` as invariants. The collision survives.
  - Consequently the spec's own forward-record obligation — §14.3 L1129 "*its blob and introducing commit
    are recorded forward only, in **this run's ledger***" — is **not** met by this run's ledger (§12 empty).
- **VERDICT:** **CONFIRMED** — the residual *counts* are derived, but the residual *dispositions* point at
  an empty placeholder, the frozen candidate identity is unrecorded, and one ledger claim about the frozen
  artifact is false. This is a required-property-unproven blocker for a record-honesty turn.

---

**FV3-05 — MAJOR — §1.1's change table still contains a stale cross-reference.**

- **LOCATION:** §1.1 row 13, **L53**.
- **EVIDENCE:** "**`MB-11` closed.** The instrument is replaced by two explicitly enumerated, deterministic
  closure domains with a declared normalization key (**§15**)." The closure domains and their instrument are
  **§16.2**, which states the instrument "is deliberately **not** a row of `TABLE-VERIFICATION-CHECKS`"
  (§15). §15 is "Verification strategy" and contains only `V-1`…`V-21`; no row there performs the
  membership check. In revision 2 the closure material lived in rev-2 §15, so the parenthetical is a
  revision-2 coordinate mislabelled by the (otherwise correct) column header as a revision-3 one. Both
  NR3-F09 and NR4 §4.6/§5 independently recommended `(§15)` → `(§16.2)`; the fix was not applied.
- **VERDICT:** **CONFIRMED** — the one surviving stale reference in the §1.1 table the brief asked me to
  clear. (Every other §1.1 target — §2.2, §3.3, §8.2, §8.4, §8.6, §10.4, §12, §12.4, §12.5, §12.6, §15,
  §16 — resolves to an existing heading.)

---

**FV3-06 — MAJOR — the frozen artifact's own revision identity and run attribution contradict the commit
that froze it.**

- **LOCATION:** spec **L1–L9**, **L37–L39**, §14.3 **L1129**.
- **EVIDENCE:** commit `95547c7c` subject = "gate0(spec): **revision 4** normalization … MB-A..MB-H closure;
  META-2 forward correction", body = "**Frozen candidate**: blob `155c981e849fd09525917e09b3e0c0592408923b`,
  sha256 `9e3ec6fe…`, 1306 lines." The artifact at that blob says "**Revision identity:** **REVISION 3.**",
  "**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`", and §1.1 is titled
  "**What revision 3 changes**" with the column header "Revision-3 disposition (section numbers are
  **revision-3**)". The artifact contains none of the revision-4 changes the commit body lists (stable
  table ids, single-home derived facts, MB-A..MB-H closure), and it names "revision-2 and revision-3
  `TABLE-CODES` sets" at L1049. Either the artifact's revision header is stale or the commit's is; the
  document does not record its own revision-4 change set anywhere.
- **VERDICT:** **CONFIRMED** — attribution/record-honesty defect; it also makes §14.3's "this run's ledger"
  ambiguous (FV3-04).

---

**FV3-07 — MAJOR — §14.2's gate rule is broader than the instrument that evaluates it.**

- **LOCATION:** §14.2 **L1070**, row 21 **L1105**, row 19 **L1103**; `P22` **L390**.
- **EVIDENCE:** §14.2 requires "*`GENERATION B MUST NOT EXECUTE` until **every row** exists and verifies*",
  and its evaluator records "*`tier1_gate_state` in `S11`*". `P22` defines the aggregate as "*every
  **prerequisite** row of `TABLE-TIER1-GATE` — that is, **every capability row 1–18** of that table*", and
  row 19 evaluates "*the conjunction of rows 1–18*". Row 20 is the closure row (`P23`). Row 21
  ("`S9` later-re-measurement checks (§8.7)") is neither rows 1–18, nor the aggregate row, nor the closure
  row, and carries `Exists today = NO`; a row-21 failure therefore cannot make `tier1_gate_state` false. The
  §14.2 taxonomy ("capability" = 1–18 per `P22`, plus the single aggregate and single closure rows) also
  leaves row 21 unclassified.
- **VERDICT:** **CONFIRMED** — either scope the L1070 sentence to rows 1–18 or extend row 19's conjunction
  to row 21. (Rows 1–18 each do name ≥1 predicate id, and all **29** predicates are named by some row —
  that part of the paragraph is TRUE: `P1`…`P22`, `P24`, `P25` by rows 1–18, `P22` by row 19, `P23` by row 20.)

---

**FV3-08 — MINOR — §3.3's preamble universal is false for two of its own rows.**

- **LOCATION:** §3.3 **L194**.
- **EVIDENCE:** "*Every count in the table below is a non-normative **echo** of a **table** in this
  document.*" The "Conditional nodes" row's authority is "§3.2" (prose) and the "Rank groups" row's
  authority is "distinct ranks in §4.3" — §4.3's rank assignment is a prose statement (`**Ranks.** 0: S0.
  1: …`); the markdown table in §4.3 is the notation-law table. Neither row echoes a *table*.
- **VERDICT:** **CONFIRMED** — characterization over-broad; all 12 values are correct.

---

**FV3-09 — MINOR — `TABLE-STAGES` merges two tables of different cardinality under one stable identity,
and one §3.3 echo therefore cites no stable identity.**

- **LOCATION:** §17 directory **L1277**; §3.3 **L207–L208**; §4.2.
- **EVIDENCE:** the directory row is "| `TABLE-STAGES` | **the stage table and the sub-stage table** | §4.1,
  §4.2 |" — one id, two distinct tables (9 and 5 rows). §3.3 must therefore fall back to section numbers:
  "row count of `TABLE-STAGES` (**§4.1**)" and "row count of **the §4.2 sub-stage table**" (no id at all),
  even though §17 claims every load-bearing table carries a stable identity and V-15 counts "each row names
  one stable table id". The identification is unambiguous to a reader but the identity system is not
  one-table-per-id here.
- **VERDICT:** **CONFIRMED** — non-blocking; `V-2` counts both tables and both values are correct.

---

**FV3-10 — MINOR — two derived cardinalities are restated in prose with no named re-deriving check
(classification (iv), "unchecked duplicate").**

- **LOCATION:** §5.1 **L348**; §15 **L1168**; `V-10` method cell **L1184**; §8.7 **L643**.
- **EVIDENCE:** "**Exactly four** tier classes are declared" / "the four §5.1 labels" (twice, one of them
  inside `V-10`'s method cell) and "the retained projection divides into **exactly two** classes". No
  `V-*` row counts the §5.1 tier-class rows or the §8.7 class rows, and §3.3 has no echo row for either, so
  §3.3's own general rule ("*a value that can be derived from a normative table must not be restated in
  prose unless a named mechanical check re-derives it from that table*") is not satisfied. Both values are
  TRUE (4 rows in §5.1; 2 data rows in §8.7).
- **VERDICT:** **CONFIRMED** — non-blocking normalization residue.

---

**FV3-11 — MINOR — §17 asserts a count while claiming not to restate it.**

- **LOCATION:** §17 **L1266**.
- **EVIDENCE:** "*the load-bearing content is the set of machine-readable tables enumerated in the directory
  below — **eight** stable table identities, a count that §3.3 echoes and `V-15` re-derives from this
  directory, and that is deliberately **not** restated here*". The sentence restates the count inside §17.
- **VERDICT:** **CONFIRMED** — cosmetic; `V-15` does re-derive it (8 rows, verified).

---

**FV3-12 — MINOR — §5.1's label-scoping sentence over-claims which §5.2 rows carry which label.**

- **LOCATION:** §5.1 **L348**.
- **EVIDENCE:** "*`MACHINE_AVAILABLE_NOW`, `MACHINE_REQUIRES_TIER1` and `DOCUMENT_CHECK` label **§5.2's
  predicate rows** and `TABLE-VERIFICATION-CHECKS`'s rows*". All 29 §5.2 rows are
  `MACHINE_REQUIRES_TIER1` (verified); none is `MACHINE_AVAILABLE_NOW` or `DOCUMENT_CHECK`; §5.1's own
  table row says the class "has **no members** among §5.2's predicates", and §15's preamble later
  disambiguates. Read distributively the sentence is false.
- **VERDICT:** **CONFIRMED** — wording; no value wrong.

---

**FV3-13 — INFO (evidence limitation) — fixture-level `MEASURED` figures were not independently
re-measurable in this lane.**

- **LOCATION:** §8.3, §8.4, §8.5, §8.7, §14.3.
- **EVIDENCE:** `.stage-b-build/` is absent from `/tmp/g0norm/FV3` (isolated worktree; the untracked fixture
  exists only in the canonical worktree). All arithmetic sub-claims were re-derived and hold (§2); the byte
  digests (`3a2c93d0…`, `c6e5d058…`, `7620baf7…`, the 16 code slots, slots −1/−2/−3/−5/−7) and
  `CodeResources has empty files/files2` were **not** re-measured here. Recorded so the parent does not read
  this lane as an independent reproduction of the fixture battery.
- **VERDICT:** **LIMITATION**, not a defect.

---

## 4. Strong-prose assertion inventory (complete, no sampling)

**Inclusion rule.** Every live normative prose sentence of the frozen artifact containing strong
completeness/quantity language (`every, all, none, no, zero, exactly, only, complete, closes, eliminated,
unconditional, never, always, matches, equal, count, unique`). Excluded per contract: (a) the §1.1 change
table (L39–L55); (b) the §13.1 "Removed in this revision"/"Added in this revision" paragraphs (L1028–L1050)
— their defects are findings FV3-02, not inventory rows; (c) pure ban statements whose only function is to
name a claim as false, except where the ban itself carries a completeness claim; (d) the normative tables
themselves (`P*`/`V*`/gate rows), which are the tables, not prose about them. `AUTHORITATIVE_SOURCE` names
the owning table/artefact or `NONE`; `MECHANICAL_CHECK` names the `V-*`/`P*` row; `DOCUMENT_BASIS` names the
in-document basis where no check exists. Every `KEEP` row was verified against its named authority.

| ASSERTION_ID | LOCATION | CLAIM | AUTHORITATIVE_SOURCE | MECHANICAL_CHECK / DOCUMENT_BASIS | DISPOSITION |
|---|---|---|---|---|---|
| FV3-A-01 | §1 L20–L22 | No `PASS` is claimed; no runtime test claimed executed; every `MEASURED` figure read from repository bytes/fixture read-only | NONE (status claim) | `DOCUMENT_BASIS`: §1/§15 limits | KEEP |
| FV3-A-02 | §1.2 L59–L65 | This spec authorizes no implementation/plan/probe/generation and rewrites none of the four authorities | §1 authority table | `V-21` (blobs) | KEEP (verified 4 blobs match §1) |
| FV3-A-03 | §1.2 L64 | A′ is the only candidate satisfying all three principles of §2.1 | §2.1 `(P-A)`/`(P-B)`/`(P-C)` | `DOCUMENT_BASIS`: architecture authority (external) | KEEP |
| FV3-A-04 | §2.1 L77–L78 | The measurement subject is **never** selected by a producer-authored path or caller argument | `TABLE-EDGES`; `P6` | `P6`; `V-4`/`V-5` | KEEP |
| FV3-A-05 | §2.1 L86–L88 | The seal retains **only** the governed bytes/digests; "the exact signed bundle is retained" is false | §8.3; §8.7 | `P12` | KEEP |
| FV3-A-06 | §2.2 L108–L115 | No live `OD-1(b)` branch; no producer field can disable/weaken B1; no field carries the six listed tokens | §2.2 list; §6 `I-6` | `V-18` | KEEP |
| FV3-A-07 | §2.2 L129–L132 | C² rev-6 requires the same policies and this revision preserves all of them (§12.4) | §9.7; §12.4 | `DOCUMENT_BASIS` | KEEP |
| FV3-A-08 | §2.3 L136–L139 | Supported claim is **exactly** `DURABLY_RECORDED_DESIGN_DECISION` + `REPOSITORY_RESOLVABLE`; `CRYPTOGRAPHIC_OWNER_ATTESTATION` never claimed | §2.3; §10.3 | `DOCUMENT_BASIS` | KEEP |
| FV3-A-09 | §3.1 L154–L156 | `S5`/`S6` not defined; **every** node has exactly one creating stage and one owner; **every** node names ≥1 consumer in its own `TABLE-NODES` row | `TABLE-NODES` | `V-1`; `V-12` (verified: all 12 rows non-empty in every cell, incl. consumer) | KEEP |
| FV3-A-10 | §3.1 L174–L179 | Digest homes single-valued: `S1`…`S4` digests live **only** in `S11`; `S10` is not a home; the `S9 ⟸ S2` `RECORDS_DIGEST` and `S8 ⟸ S2` `RECORDS_IDENTITY` edges are bindings, not homes | `TABLE-EDGES` (§4.4) | `V-4` | **REWRITE** — names a `S9 ⟸ S2 RECORDS_DIGEST` edge `TABLE-EDGES` does not contain (row 8 = `RECORDS_IDENTITY`) — **FV3-01** |
| FV3-A-11 | §3.1 L181–L184 | **No** path inside `S7`'s or `B`'s tree records its own SHA/tree SHA | `TABLE-NODES`; §8.6 | `V-16` | KEEP |
| FV3-A-12 | §3.2 L188–L190 | **No** conditional node; **every** `TABLE-NODES` row always present; `S7`'s tree **is** the anchor manifest | `TABLE-NODES`; §3.3 echo 0 | `V-2` | KEEP |
| FV3-A-13 | §3.3 L194–L201 | **Every** count below is a non-normative echo **of a table**; each re-derived by the check in its own `Checked by` cell, not by one blanket check; **no** declared count is authority for its own table | all 12 echo rows | `V-1`,`V-2`,`V-3`,`V-4`,`V-6`,`V-8`,`V-11`,`V-13`,`V-14`,`V-15` (verified) | **REWRITE** — "of a table" false for the Conditional-nodes (§3.2) and Rank-groups (§4.3 prose) rows, and the general rule is violated by §17's "eight" — **FV3-08**, **FV3-11** |
| FV3-A-14 | §4.1 L236–L239 | That table is `TABLE-STAGES`; `N8` creates nothing and produces no evidence; evaluated before entry and re-asserted before `N7` | `TABLE-STAGES` row `N8` | `V-2`; `V-14` | KEEP |
| FV3-A-15 | §4.2 L251–L254 | `N2` creates three artifacts with `S2 ⟸ S1` and **no** sub-stage split | `TABLE-STAGES`; `TABLE-EDGES` row 1 | `V-2`; `V-4` | KEEP |
| FV3-A-16 | §4.3 L258 | `→` is **forbidden** in normative statements | §4.3 | measured: 1 occurrence, the ban itself; 0 normative | KEEP |
| FV3-A-17 | §4.3 L266–L267 | Complete rank-group set `0`…`9`; `V-3` re-derives its cardinality | §4.3 | `V-3` (verified 10) | KEEP |
| FV3-A-18 | §4.3 L269–L276 | Rank values retained as verified; removing `S5`/`S6` leaves the **ten** distinct ranks intact and contiguous | §4.3 | `V-3` | KEEP |
| FV3-A-19 | §4.4 L280–L281 | **No** dependency inferred from prose; `TABLE-EDGES` **is** the sole graph of record; the surviving table is the complete graph | `TABLE-EDGES` | `V-4`/`V-5` | KEEP |
| FV3-A-20 | §4.4 L314–L318 | The `S13` package-membership/history relations are deliberately **not** rows of `TABLE-EDGES` | `TABLE-EDGES`; §9.6 | `V-4`; `P21` | KEEP |
| FV3-A-21 | §4.5 L322–L323 | Equal-rank nodes are mutually independent; **every** equal-rank pair must appear with a basis | `TABLE-NONEDGES` | `V-6` | KEEP |
| FV3-A-22 | §4.5 L331–L334 | `S0` alone at rank 0; ranks 2–9 hold **exactly one** node; non-edge set complete; `V-6` checks set equality **including both cardinalities** | `TABLE-NONEDGES` | `V-6` (verified 3 rows = 3 equal-rank pairs) | KEEP |
| FV3-A-23 | §4.6 L338–L340 | **Every** edge strictly decreases rank ⇒ the graph is a DAG by construction | `TABLE-EDGES` | `V-4`/`V-5` (verified 0 violations) | KEEP |
| FV3-A-24 | §5.1 L348 | **Exactly four** tier classes; **no** other label admissible; the labels apply to §5.2's predicate rows and §15's rows | §5.1 table | `V-10` | **REWRITE** — §5.2's rows use only `MACHINE_REQUIRES_TIER1`; §5.1's own table says `MACHINE_AVAILABLE_NOW` has no §5.2 member — **FV3-12** |
| FV3-A-25 | §5.1 L352 | `MACHINE_AVAILABLE_NOW` has **no** members among §5.2's predicates | `TABLE-PREDICATES` class column | `V-10` (verified all 29 = `MACHINE_REQUIRES_TIER1`) | KEEP |
| FV3-A-26 | §5.2 L395–L400 | **Every** §5.2 predicate is `MACHINE_REQUIRES_TIER1` and **none** is described as enforced anywhere | `TABLE-PREDICATES` | `V-10` | KEEP |
| FV3-A-27 | §5.2 L402–L406 | `TARGET_SAFETY_NOT_VALIDATED` removed; `derive_target_safety_state` takes **no** inventory parameter and **never** compares one | `TABLE-CODES` (absence); §14.4 | `V-7`; verified signature `(artifact, receipt_intent_label, run_config_digest, receipt_schema_version, now)` | KEEP |
| FV3-A-28 | §6 L412–L426 | The invariants hold, incl. `I-3` closed anchor set **exactly** `{S1,S2,S3,S4}`, `I-5` no path written at two stages, `I-12` no unbound normative field | `TABLE-EDGES`; `TABLE-NONEDGES`; §9.1; §11; §12.1 | `V-4`/`V-5`/`V-6`/`V-16`/`V-18`/`V-12` | KEEP (note: `V-12`'s field domain names five schema tables only) |
| FV3-A-29 | §7.1 L434–L440 | Authority values come **only** from repository authority; `S3` may echo, **never** define; mismatch fails closed | §7.2; `P1`/`P2` | `V-19` | KEEP |
| FV3-A-30 | §7.3 L461–L466 | `S3` echoes **exactly** the listed set; the producer authors only `argv`, declared root+token, `execution_mode` | §7.2–§7.4 | `V-18`; `P1`/`P2` | KEEP |
| FV3-A-31 | §7.4 L470–L474 | The **only** producer-authored `S3` values are the three named; **no** field admits `STANDING`; there is no branch to elect | §7.3/§7.4 | `V-18` | KEEP |
| FV3-A-32 | §8.1 L482–L489 | The destination is **never** caller-supplied nor derived from `S3`; the three simultaneous `RD-1` preconditions are retained | §8.1 | `P5a` | KEEP |
| FV3-A-33 | §8.2 L494–L499 | Re-reads **every** governed field; adds **exactly** the projection paths and nothing else | §8.2 | `P5a`; `V-16` | KEEP |
| FV3-A-34 | §8.2 L501–L506 | `identity.json` carries **only** pre-`B` values; `B`'s commit SHA, tree SHA and blob ids are recorded **forward only** in `S10` | `TABLE-NODES` `S9`/`S10` | `P5b`; `V-16` | KEEP |
| FV3-A-35 | §8.3 L510–L511 | The projection is `MEASURED` against a fixture of **3** files, **4** directories, **0** symlinks | NONE (single measurement) | fixture absent in this lane — not re-measured (**FV3-13**) | KEEP (with disclosed limitation) |
| FV3-A-36 | §8.3 L513–L524 | Retained-member byte table; total of members 1–7 = **264,342** | §8.3 table | arithmetic re-derived: 259392+514+2200+52+892+811+481 = 264,342 ✓ | KEEP |
| FV3-A-37 | §8.3 L524 | Total including `identity.json` = **265,101**, computed for a **759-byte** manifest, `NOT_OBSERVED` | §8.3 table | arithmetic: 265,101 − 264,342 = 759 ✓ | KEEP |
| FV3-A-38 | §8.3 L526–L532 | `LC_CODE_SIGNATURE` region ends at EOF; the superblob does **not**; the remainder is **13,216** zero-pad bytes | NONE (measurement) | arithmetic 20,464 − 7,248 = 13,216 ✓; digests not re-measured | KEEP |
| FV3-A-39 | §8.3 L534–L540 | Index = **`12 + 5×8` = 52** bytes; **each** entry carries **only** `(type, offset)`; **no** entry carries a length | §8.3 table | arithmetic 12+40 = 52 ✓ | KEEP |
| FV3-A-40 | §8.3 L548–L550 | `hashType 2`, `hashSize 32`, `nCodeSlots 16`, `nSpecialSlots 7`, `codeLimit 259392`, page `2^14`; slots cover `[0, 259392)` | NONE (measurement) | arithmetic 16 × 16,384 = 262,144 ≥ 259,392 ✓ | KEEP |
| FV3-A-41 | §8.4 L554–L558 | Payload **803** bytes; blob **811** = 8 + 803; payload byte-identical to the standalone render | §8.3 row 6 | `P8`; digest not re-measured | KEEP |
| FV3-A-42 | §8.4 L560–L568 | `S8` = the **exact captured bytes**; slice **767** + newline = **768**; its sha256 **is** the B1 constant; `S8`'s identity is the retained bytes, **not** regeneration | §10.2 | `P7`; arithmetic 767+1 = 768 ✓ | KEEP |
| FV3-A-43 | §8.4 L584–L598 | The payload-to-`S8` transformation is `NON_LOAD_BEARING`: **NOT** required by `N8`, **NOT** required for B1 re-measurement, **NOT** a gate, and **no** predicate/code/gate row/check depends on it | `TABLE-TIER1-GATE`; `TABLE-VERIFICATION-CHECKS` | `V-7`; `V-10` — verified: no P/V/gate row names the transformation | KEEP |
| FV3-A-44 | §8.5 L602–L610 | The CodeDirectory digest is stable against CMS signing-time variation **when all** inputs are identical; byte-reproducibility of a signed bundle is unsatisfiable | NONE (measurement + argument) | `DOCUMENT_BASIS`: §8.5 | KEEP |
| FV3-A-45 | §8.6 L614–L632 | `S9` has two identity layers, **never** conflated; **all three** object identities are recorded in `S10`; **none** may appear inside `B`'s tree | `TABLE-NODES` `S9`/`S10` | `P5b`; `V-16` | KEEP |
| FV3-A-46 | §8.7 L641–L643 | A retained digest is evidence **only** of the digest recorded at seal time; the projection divides into **exactly two** classes | §8.7 class table | `P12`; verified the class table has exactly 2 data rows | KEEP (uninstrumented count — **FV3-10**) |
| FV3-A-47 | §9.1 L660–L666 | `S7` is **one** commit adding **exactly** `{S1,S2,S3,S4}`; the anchor set is a verifier constant; **no** manifest lives inside it; `S7`'s SHA is recorded forward only | `TABLE-EDGES` rows 2–6 | `P18a`; `V-4` | KEEP |
| FV3-A-48 | §9.2 L670–L674 | Build/sign operate **only** from a scratch root; signer bytes equal `S2`; `N5` re-reads **all** anchored inputs; **no** pre-build artifact is rewritten | `TABLE-EDGES` rows 3–6 | `P18b`; `V-16` | KEEP |
| FV3-A-49 | §9.3 L678–L681 | Order `measurement(S8) ≺ S11 ≺ S12 ≺ S10 ≺ S13`; **no** result artifact may name a later-ranked value; `P16` enforces the governed instances | `TABLE-EDGES`; `P16` | `P16` (the governed instances are named) | KEEP |
| FV3-A-50 | §9.4 L685–L686 | **Every** reference declares its class tag; an untagged reference fails `P19` | §9.4 table (4 rows) | `P19` (verified 4 classes) | KEEP |
| FV3-A-51 | §9.4 L695–L701 | `P19` resolves **every** declared reference to **exactly one** of four arms; **no** reference may resolve to untracked/scratch/unresolvable | §9.4 table | `P19`; `V-17` | KEEP |
| FV3-A-52 | §9.5 L705–L711 | **Every** digest recorded in the generation's own artifacts resolves by arm (a)/(b)/(c); scratch is **never** an acceptable home | §9.4; `P20` | `P20` | KEEP |
| FV3-A-53 | §9.6 L715–L722 | `S13` is pure-addition; the **three** diffs are empty; **every** `S7`/`S9` path exists identically in `S13`; **exactly** `S8`,`S11`,`S12`,`S10` are new paths | §9.6; `P21` | `P21`; `V-16` | KEEP |
| FV3-A-54 | §9.7 L726–L753 | **Two** closed constants; **not** inferred from the measured bundle; the renderer emits **exactly the three** permitted keys; **four** prohibited keys are the documented network set; `P10` is unconditional; the permit set must **never** be defined from `S2`/`S8`/the bundle | §9.7 constants; `P10` | `P10`; verified read-only: `stage-b-render-entitlements.py:20` returns exactly the 3 permitted keys; `macos_stage_b_verdict.py:80` lists exactly the 4 documented keys | KEEP |
| FV3-A-55 | §10.1 L761–L767 | This spec does **not** create/imply/pre-empt the runtime policy decision; **no** field may be consumed as one | `CANONICAL_CONTRACTS.md` §5 (external) | `V-19` | KEEP |
| FV3-A-56 | §10.2 L771–L780 | B1 is byte-exact equality with the normative constant; **no** field supplies/overrides it; **only** `P5a`, `P6`, `P12`, `P19` together make `S8` and the seal trustworthy | `P7` | `P7`; `DOCUMENT_BASIS` (names four rows) | KEEP |
| FV3-A-57 | §10.4 L792–L800 | The record is consumed **once**; every later generation records the first consumer's `S10` digest; `MEASURED` **zero** ids consumed at this base | `P17` | `P17`; **no** `V-*` evaluates consumption state (verified no `docs/gate0/runs/` exists) | KEEP (**UNBOUND_ASSERTION** — measurement) |
| FV3-A-58 | §10.5 L804–L809 | The **seven** listed sentences are false about this design and must **never** be written | §8.3; §8.7; §12.4; `I-6` | `DOCUMENT_BASIS` | KEEP |
| FV3-A-59 | §12.1 L831–L834 | A field may enter tracked evidence **only if** it satisfies one of four admission conditions | §12.1; §7.2 | `V-12` | KEEP |
| FV3-A-60 | §12.2 L838–L848 | `S1` contains **only** the renderer-effective values — **eight** named read roots, the **two** dependency-root lists, and the effective write root — **three groups and nothing else**, matching the renderer's consumed keys **exactly**; `S1` carries **no** raw-discovery digest/copy | §12.2; renderer source | `V-12`; verified read-only at `stage-b-render-entitlements.py:15–17` (8 roots, 2 lists) and `:24` (`roots.output`) | KEEP |
| FV3-A-61 | §12.2 L850–L858 | **Every** path value in `S1` is stored already resolved to an absolute path; **no** `~`-prefix or variable token is canonical; `P3a` fails closed; the renderer's **document** input is fully frozen | §12.2; `P3a` | verified `exact()` = `pathlib.Path(path).expanduser().resolve()` at script line 8; `P3a` | KEEP |
| FV3-A-62 | §12.3 L862–L869 | **No** raw-discovery bytes/digest/fingerprint/personal field may appear in **ANY** tracked artifact, including the tracked run ledger; `P25` enforces it | `P25`; `RAW_DISCOVERY_RETAINED` | `P25`; gate row 18 | KEEP |
| FV3-A-63 | §12.4 L873–L874 | A signing identity participates in **exactly one** governed check (`P11`) | `TABLE-PREDICATES` | verified `P11` is the only predicate reading signing identity | KEEP |
| FV3-A-64 | §12.4 L881–L886 | The six signing-identity field classes marked `NOT RETAINED` (certificate common name; email address; personal name; designated-requirement expression; certificate-subject digest as proxy; declared/textual/convenience team identifier) are **NOT RETAINED** in any artifact, any generation, for any reason | §12.4 table; `P13` | `P13`; gate row 11 (verified: exactly 6 `NOT RETAINED` rows) | KEEP |
| FV3-A-65 | §12.4 L888–L899 | The team identifier **is** structurally embedded and cannot be erased; the retained projection does **not** "carry no team identifier"; **every other** statement of the rule is a **reference to this paragraph** | §8.3 row 5; `P13` | `P13`; §8.7 Class I | KEEP |
| FV3-A-66 | §12.4 L930–L944 | `GENERATION_SCOPED_ONLY` is proved **structurally, never** by a literal `grep`; the rev-2 grep instrument is **deleted** and **no** replacement is used | §7.2–§7.4/§9.7/§12; `I-6` | `V-18` | KEEP |
| FV3-A-67 | §12.5 L948–L952 | Raw discovery, `Requirements`, CMS and chain, human-readable identity are **not** retained; their digests are seal-time measurements; the team identifier is **not** in that list | §8.7; §12.4 | `P12`; `P13` | KEEP |
| FV3-A-68 | §12.6 L956–L967 | The guarantee **binds four surfaces**: package+seal; this spec **and the C² rev-6 contract**; the ruling record **and the formal state surface**; operational run artifacts incl. the ledger | §12.6 | `DOCUMENT_BASIS` | **REWRITE** — incompatible with A-69 — **FV3-03** |
| FV3-A-69 | §12.6 L969–L974 | The guarantee's scope is **exactly** four surfaces (package; this formal specification; the ruling record of §2.2; operational artifacts of the remediation and later turns) | §12.6 | `DOCUMENT_BASIS` | **REWRITE** — same conflict — **FV3-03** |
| FV3-A-70 | §12.6 L976–L980 | New/modified tracked documents use `<repo-root>`/`<user-home>`; **every** new or modified file is scanned **before** commit | NONE (forward obligation) | NONE — forward-compliance obligation | KEEP (**UNBOUND_ASSERTION**) |
| FV3-A-71 | §13.1 L993–L994 | The authority of the code vocabulary **is** this table; its §3.3 count is a derived echo checked by `V-11`, which counts rows | `TABLE-CODES` | `V-11` (verified 29 rows / 29 tokens) | KEEP |
| FV3-A-72 | §13.2 L1054–L1057 | A code **may** be evaluated at multiple stages; the spec does **not** claim "**every** failure code appears at **exactly one** stage" and makes **no** completeness claim by literal search | `TABLE-CODES` | `V-9`; `V-11` | KEEP |
| FV3-A-73 | §14.1 L1065–L1066 | This specification authorizes nothing | — | `DOCUMENT_BASIS` | KEEP |
| FV3-A-74 | §14.2 L1070–L1081 | `GENERATION B MUST NOT EXECUTE` until **every row** exists and verifies; **every** `MACHINE_REQUIRES_TIER1` predicate other than `P23` is named by ≥1 row; **every capability row** names ≥1 predicate id; row 19 is the single aggregate and row 20 the single closure row; **all 29** predicates are named | `TABLE-TIER1-GATE`; `TABLE-PREDICATES` | `P22`; `P23`; `V-10`; `V-14` — verified 29/29 named, rows 1–18 each name ids, rows 19/20 unique | **REWRITE** — the "**every row**" rule is not instrumented: row 21 lies outside `P22`'s rows 1–18 conjunction — **FV3-07** |
| FV3-A-75 | §14.2 L1107–L1114 | `P23`'s clause makes the table complete rather than illustrative; **no** predicate is ever its own gate; the model is non-recursive; **not** a no-code Tier-0 generation | `TABLE-PREDICATES`; `TABLE-TIER1-GATE` | verified `P22`/`P23` domains exclude themselves | KEEP |
| FV3-A-76 | §14.3 L1118–L1129 | Measured gap list (V3 stub; CLI surface; `--app` required; allowlist code absent; **no** admissible `C07` precedent); the ruling path **did not exist** at the spec-writing base and now exists, recorded forward in **this run's ledger** | NONE (measurement) | verified `verify-stage-b-sandbox.py:453`, the 7-arg surface, `stage-b-signed-controller.py:544`, allowlist code absent; `CodeResources` claim not re-measurable (**FV3-13**) | **REWRITE** — the forward-record claim is **not** discharged by this run's ledger (§12 empty) — **FV3-04** |
| FV3-A-77 | §14.4 L1133–L1162 | `TARGET_SAFETY_NOT_VALIDATED` removed; `derive_target_safety_state` **can never** return `VALIDATED` in A′; the spec asserts **no** target-safety result; **no** orphan failure code remains in §13.1 | `TABLE-CODES` (absence); §14.4 | `V-7`; verified signature has no inventory parameter | KEEP (**UNBOUND_ASSERTION** for the "can never return" clause) |
| FV3-A-78 | §15 L1168–L1171 | `V-1`…`V-21`; each check's class drawn **only** from the four §5.1 labels (single declared exception: `V-21` = `MACHINE_AVAILABLE_NOW`); **no** §5.2 row uses that label; **no** fifth label; this table is the authority for the check count | `TABLE-VERIFICATION-CHECKS` | `V-13`; verified 21 rows and `V-21` the only `MACHINE_AVAILABLE_NOW` row | KEEP |
| FV3-A-79 | §15 L1203–L1208 | **Every** row whose subject is a table is bound to that table **by identity**; **every** count-bearing row (10 listed) re-counts the table it names **and** compares with §3.3's echo; **no** row makes a claim its own instrument cannot derive | `TABLE-VERIFICATION-CHECKS` | verified the 10 listed rows are **exactly** the distinct checks named by the 12 §3.3 rows | KEEP |
| FV3-A-80 | §16 L1214–L1217 | The full **227-row** matrix is referenced, not copied, and is **not** an input to any normative set-algebra instrument | external matrix | verified `TOTAL (rows in this matrix) = 227 rows` | KEEP |
| FV3-A-81 | §16.2 L1240–L1254 | **Exactly two** closure domains, explicitly enumerated, with a declared normalization key; **every** member of both carries **exactly one** disposition row in the remediation run ledger; **no** disposition row names an identifier outside the domains | external closeouts | verified 18 distinct `P-MB-n` and 13 `MB-n` ids; the frozen revision-3 closeout reports both fully dispositioned | KEEP |
| FV3-A-82 | §17 L1260–L1264 | Target 600–900 lines; the frozen candidate is **longer**; the exact line count is deliberately not asserted here | NONE | verified **1306** lines (overage disclosed as a ledger-recorded exception) | KEEP |
| FV3-A-83 | §17 L1266–L1268 | **Eight** stable table identities, a count that §3.3 echoes and `V-15` re-derives, and that is deliberately **not** restated here | §17 directory | `V-15` (verified 8 rows) | **REWRITE** — the sentence restates the count while claiming not to — **FV3-11** |
| FV3-A-84 | §17 L1270–L1272 | The directory **is** the authority for §3.3's table echo; `V-15` counts its rows; the individual tables' row counts are **not** restated here | §17 directory | `V-15` | KEEP |
| FV3-A-85 | §17 L1289–L1295 | This revision removes the whole `OD-1(b)` machinery: **two** conditional nodes `S5`/`S6`, **ten** dependency edges, **four** declared non-edges | rev-2 vs frozen `TABLE-EDGES`/`TABLE-NONEDGES` | mechanically verified 38→28 (10) and 7→3 (4), plus 2 nodes | KEEP |
| FV3-A-86 | §17 L1297–L1298 | A future revision **must not** add a node/stage/rank/predicate/code/check/gate row without naming what it replaces | NONE (forward rule) | NONE — forward-governance rule | KEEP (**UNBOUND_ASSERTION**) |
| FV3-A-87 | §17 L1300–L1303 | The terminal disposition is recorded in **this run's ledger and closeout** | NONE | **not** recorded: ledger §12/§13 are empty placeholders and no normalization closeout exists | **REWRITE** — **FV3-04** |

### Tally

| Metric | Value |
|---|---|
| **TOTAL** | **87** |
| **KEEP** | **78** |
| **REWRITE** | **9** — `FV3-A-10`, `FV3-A-13`, `FV3-A-24`, `FV3-A-68`, `FV3-A-69`, `FV3-A-74`, `FV3-A-76`, `FV3-A-83`, `FV3-A-87` |
| **DELETE** | **0** (the one DELETE candidate, the deleted rev-3 §3.2 "dropped nodes" sentence and the deleted `V-9` digit literal, are already absent from the frozen artifact — verified by `git diff`) |
| **UNBOUND_ASSERTIONS** | **4** — `FV3-A-57` (zero ids consumed, §10.4 L796), `FV3-A-70` (forward scan obligation, §12.6 L976–L980), `FV3-A-77` (`derive_target_safety_state` can never return `VALIDATED`, §14.4 L1150), `FV3-A-86` (forward governance rule, §17 L1297). All four are scoped measurements/forward obligations, not closure claims about a table, so none is itself a blocker; `FV3-A-35`/`A-38`/`A-40`/`A-41`/`A-42` are additionally unbound *fixture* measurements (FV3-13). |

78 + 9 + 0 = 87 ✓

**Every `KEEP` row was verified against its named authority** (no sampling): the §3.3 echo table and the
`TABLE-*` row counts are in §2; the renderer/allowlist authorities were read directly
(`scripts/stage-b-render-entitlements.py`, `src/gate0/feasibility/macos_stage_b_verdict.py:80`,
`src/gate0/feasibility/macos_stage_b_target_safety.py:398`); the §14.3 repository claims were re-run;
§16/§16.2's external cardinalities were counted; all arithmetic sub-claims were recomputed.

---

## 5. `RECORD_HONESTY` block

**`CANONICAL_RESIDUAL_COUNT`.** The turn's ledger §5 is declared to be the one authoritative residual
surface. Its identifier rows are `MB-A`, `MB-B`, `MB-C`, `MB-D`, `MB-E`, `MB-F`, `MB-G`, `MB-H`, `META-1`,
`META-2` → **independently re-derived: 10**, matching the ledger's declared
`CANONICAL_RESIDUAL_COUNT = 10`, and its sub-sums also check out: 9 confirmed defects (`MB-A`…`MB-H` +
`META-2`) + 1 non-defect (`META-1`) = 10; spec-defect subset `MB-A`…`MB-H` = 8 = "seven distinct plus the
composite". §9's table has 10 identifier rows, so "**Dispositioned: 10. Undispositioned: 0.**" is
**count-derived** — but its *basis* column points at the empty `§9.1` (FV3-04).

**Frozen closeout prose vs its own table — arithmetic.**
- **`META-1`:** the frozen closeout's canonical blocker table (`## Material blockers — canonical union
  (deduplicated)`) has **8** rows (`MB-A`…`MB-H`) — verified by row count. "**seven distinct material
  defects plus one composite**" = 7 + 1 = **8**, which equals the table. **The sentence and the table are
  arithmetically consistent ⇒ `META-1` is NOT a defect.** The ledger's `META-1` verdict
  (`NOT A DEFECT`, `NO CORRECTION REQUIRED`) is **correct**; its secondary observation is also correct: the
  four certifier memos carry **4 + 3 + 2 + 5 = 14** lane-local material-blocker identifiers
  (`RR1-MB-1`…`4`, `MB-RR2-1`…`3`, `RR3-MB-1`/`2`, `MB-α`…`MB-ε`) — verified by extraction — so the
  preceding clause "The four lanes reported 10 distinct identifiers" has no defined unit and is
  unreproducible from the frozen bytes.
- **`META-2`:** the frozen closeout's `MB-1`…`MB-13` status table has **13** rows, classified
  `CLOSED` = **10** (`MB-3,4,5,7,8,9,10,11,12,13`) and `NOT fully closed` = **3** (`MB-1,2,6`). The prose
  "**Six of thirteen are closed; seven require a further pass**" (L168) and "**Six of thirteen material
  blockers are closed**" (L263) both disagree with the table. **`META-2` IS a defect**, and the ledger's
  forward correction — *"Ten of thirteen are closed; three require a further pass — `MB-1`, `MB-2` and
  `MB-6`"* — is **CORRECT and table-derived** (verified 10/3 with exactly those ids).
- One refinement on the ledger's `META-2` correction: it also rewrites L265's "The **seven** residual
  defects are all text-level" to "*eight canonical defect rows (seven distinct material defects plus the
  one composite group `MB-H`)*". That is defensible in the **canonical** id space (8 rows) but that
  sentence immediately follows "Six of thirteen material blockers are closed", so the **`MB-n`** reading
  (3) is equally available, and the closeout's own 6-item enumeration after the dash fits neither 7 nor 8.
  The ledger applies exactly the discipline it demands of the frozen closeout in §4.1 ("state the unit, or
  delete the number") to the *other* number but not to this one. **Non-blocking**, but the corrected
  wording should state the id space.

**This turn's ledger — are its summary figures all derived from its authoritative residual table?**
- Derived correctly: `CANONICAL_RESIDUAL_COUNT = 10`; "nine confirmed / one not"; "spec-defect subset = 8";
  "Dispositioned: 10 / Undispositioned: 0".
- Derived from **other** stated authorities, consistently: §4.2's 10/3 (from the frozen closeout's table —
  verified), §4.3's three corrections (from the frozen revision-3 bytes and the frozen remediation ledger).
- **Not** derived, and not derivable: the *dispositions* of `MB-A`…`MB-H`, all of which the ledger routes to
  the empty `§9.1`; the frozen-candidate identity, routed to the empty `§12`; the static battery, routed to
  the empty `§11`; the lane dispositions, routed to the empty `§13`. §5's own sentence — "Every summary
  sentence in this ledger, in the lane memos, and in the closeout is derived from it" — holds only for the
  counts, not for the dispositions.
- **Ledger claims about the frozen artifact verified correct:** the `META-1` verdict and its 14-identifier
  observation; the `META-2` 10/3 table-derived counts; the §4.3 correction values — frozen ledger
  "tier-1 gate rows 21/21 PASS" → **20/20** (rev-3 §14.2 rows = 20 ✓, frozen = 21 ✓); "predicates named by
  ≥1 gate row 29/29 PASS" → **28/29** (rev-3 rows name every predicate except `P22` ✓); "normative use of
  the forbidden arrow 0 PASS" → **2** (rev-3 `→` at L575/L814 normative, L48 a §1.1 quotation ✓); and the
  `P-MB-4`/`P-MB-15`/`P-MB-18` bases.
- **Ledger claims about the frozen artifact verified FALSE:** §10's "the two identifiers `I-1` and `I-2` …
  are no longer used as table names, which removes the previous token collision" — they are still table
  names in §4.4/§4.5 and §17 (FV3-04).

---

## 6. `VERDICT`

# `FV3_BLOCKED`

Four material blockers: **FV3-01** (prose asserts a dependency-edge type that `TABLE-EDGES`, the declared
sole graph of record, does not contain), **FV3-02** (the "seven codes are new" set names a code revision 2
already had), **FV3-03** (two incompatible "exact" statements of the privacy guarantee's scope), **FV3-04**
(the turn's ledger leaves the authoritative residual dispositions, the static battery and the frozen
candidate identity unpopulated while asserting full disposition). Three further `MAJOR` defects
(**FV3-05** stale §1.1 reference, **FV3-06** stale revision/run identity, **FV3-07** gate rule wider than
its aggregate) and five `MINOR` residues (**FV3-08**…**FV3-12**) are recorded. All twelve §3.3 echoes, all
in-document cross-references (except FV3-05), all eight stable table identities, the zero normative `→`
count, and the `META-1`/`META-2`/ledger-correction arithmetic **do** verify.

---

## 7. `NON_ACTIVITY` statement

`REVIEW_ONLY` was observed without exception. I created and modified exactly one file — this memo at
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/FV3-record-honesty-cross-references.md`
— and staged and committed only that file, once, on my own branch
`agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FV3`. I pushed nothing, wrote no other
path, edited no subject document, spec, ledger, closeout or lane memo, spawned no children, and used no
nested delegation. No git operation other than `add`/`commit` of this file was performed — no branch
creation, merge, rebase, reset, clean, stash or force operation. No implementation, plan, build, signing,
`codesign` invocation, `swift build`, live Stage-B probe, provider/cloud request, model download,
dependency install, protected/archive/scored-media touch, Gate promotion, or destructive operation was
performed. All repository inspection was read-only (document reads, `git cat-file`/`rev-parse`/`diff`, file
reads, and row/set counting over repository bytes). No personal value, credential, or local-user-path
literal was transcribed into this memo.
