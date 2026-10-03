# CV7-4 — Complete adversarial certification memo (REVIEW_ONLY)

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision7`
**Lane:** `CV7-4-complete-adversarial`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/CV7-4-complete-adversarial`
**Worktree:** `<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/CV7-4-complete-adversarial`
**Mode:** `REVIEW_ONLY` — exactly one file written (this memo). No spec edit, no build, no signing, no probe, no network (local read-only git only), no dependency install, no model download, no protected media, no nested delegation, no push.
**Model/reasoning contract:** `deepseek-flash` / `high` (verified from runtime metadata, §7 — not assumed).
**Subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` at freeze commit `9c9d1f7e63b7015cf628aadfd493210a430c02f7`.

---

## 0. Freeze identity

```
$ git -C <worktree> rev-parse HEAD
9c9d1f7e63b7015cf628aadfd493210a430c02f7            <-- HEAD == freeze commit
$ git -C <worktree> branch --show-current
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/CV7-4-complete-adversarial
$ git -C <worktree> status --short
                                       <-- clean at start (only this untracked memo path later)
$ git -C <worktree> log -1 --format='%H%n%ci%n%P%n%s' 9c9d1f7e
9c9d1f7e63b7015cf628aadfd493210a430c02f7
2026-09-20 19:43:58 +0300
a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734
gate0(spec-r7): close the single revision-6 blocker - delete the section 3.3 citation-form universal; revision-7 identity - spec freeze

$ git -C <worktree> rev-parse HEAD:<spec>
c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ git -C <worktree> cat-file -s HEAD:<spec>
143261
$ git -C <worktree> show HEAD:<spec> | shasum -a 256
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
$ git -C <worktree> show HEAD:<spec> | wc -l
1494
$ shasum -a 256 <spec>            # worktree file, byte-identical
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
$ wc -l <spec>
1494
$ git -C <worktree> status --porcelain -- <spec>   ; git -C <worktree> diff --stat HEAD -- <spec>
                                       <-- both empty: no post-freeze modification
$ git -C <worktree> show --stat --format='' 9c9d1f7e
 .../2026-09-20-gate0-recovery-evidence-dag-design.md | 69 ++++++++++------------
 1 file changed, 31 insertions(+), 38 deletions(-)
$ git -C <worktree> rev-parse 9c9d1f7e^{tree}
eb32dee4747e2a39d04104f6aac63a29f6293426
```

```
FREEZE_COMMIT = 9c9d1f7e63b7015cf628aadfd493210a430c02f7
SPEC_BLOB     = c2011ad8874a24d8d3459e20cf6d89d53472ccc1
SPEC_SHA256   = c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
SPEC_LINES    = 1494
SPEC_BYTES    = 143261
FREEZE_TOUCHES_EXACTLY_ONE_PATH = YES
SPEC_MODIFIED_AFTER_FREEZE = NO
```

Cross-checks of the identity block asserted at spec lines 7–22 (§1.1 B/C):

```
$ git -C <worktree> rev-parse 70ed8b67437a562d4fbe57193b1e3929822c6db6:<spec>
93f334a07625a6ef74082c7c14b2ea156d36e969        <-- predecessor blob, as asserted
$ git -C <worktree> rev-parse 9c9d1f7e^ = a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734   <-- spec-writing base, as asserted
```

Revision-7 self-identity collision test (all four r7 identities absent from the file):

```
ABSENT (good) 9c9d1f7e63b7015cf628aadfd493210a430c02f7   # own commit
ABSENT (good) c2011ad8874a24d8d3459e20cf6d89d53472ccc1   # own blob
ABSENT (good) c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b   # own sha256
ABSENT (good) eb32dee4747e2a39d04104f6aac63a29f6293426   # own tree
```

All 8 distinct 40-hex strings in the frozen file (lines 8, 9, 16, 23, 42, 43, 44, 45, 57, 58, 167, 168, 1302, 1339)
classify as predecessor (2), spec-writing base (1), canonical `main` (1), the four §1 immutable authorities (4).
Both 64-hex strings (lines 657, 696, 928) are declared `MEASURED` constants. No r7 identity appears.

**Independent authority-blob re-derivation at the freeze commit** (required by `V-21`):

```
CANONICAL_CONTRACTS.md                         -> c0b665d70b311dd98b7ff9f4f564b2d5750ed17b  MATCH §1
C2 rev-6 spec                                  -> f0d070f6e34ca107c03c8cfd35b79b246110f4a0  MATCH §1
revision-9 plan                                -> f6b89017f61ffc5dce4e6b1f2fe9929b268b353f  MATCH §1
historical recovery design                     -> 1454b4649872905ef49d12191ddfaf6e96d0481d  MATCH §1
design ruling (path resolves)                  -> 8259d48aac1bac40878a5288fc70e95f353431ac
canonical main e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b -> type commit, present
```

---

## 1. What revision 7 changed (complete, from the diff)

`git diff 9c9d1f7e^ 9c9d1f7e -- <spec>` is **31 insertions / 38 deletions**, in exactly six places:

1. H1 + run/revision identity block (lines 1–25): `REVISION 6` → `REVISION 7`; predecessor rebound to
   r6 `70ed8b67…`/`93f334a0…`; base rebound to `a7cbe6ab…`; ledger/closeout paths rebound to the r7 run dir.
2. §1.1 A–C (lines 54–66): current revision 7; predecessor r6 with commit, blob and disposition; "revision 7
   does not reinterpret, supersede or launder revision 6's verdict".
3. **§3.3: deletion of the "Authority citation form" paragraph** (this is the blocker fix).
4. §14.3 (lines 1302, 1313): base repointed `c25be902…` → `a7cbe6ab…`.
5. §17 (lines 1456–1459): the table-directory paragraph now carries a self-contained navigational-prose rule.
6. §17 (line 1483): "names no revision-6 edit" → "names no revision-7 edit".

No predicate, failure code, check, gate row, node, stage, rank, table identity, schema field or instrument id is
added or removed: the added lines contain **no** `P*`, `V-*`, `TABLE-*` or new field token.

---

## 2. Closure of the blocker — `CV6-3-F1` = **CONFIRMED-CLOSED**

### 2.1 The universal is gone

Revision 6 held the paragraph at lines 249–255 (from the r6 blob, byte-for-byte):

> **Authority citation form.** Where a derived fact's authority is a table, that authority is cited by the
> table's **stable identity** (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and that identity **is**
> authority. An inline **section number** written beside a stable identity — and the `Section (navigational)`
> column of §17's directory — is **navigational prose only**: it is not itself authority, it may drift as the
> document is reorganised, and no closure duty attaches to it. Where a row's authority is a set declared in
> prose rather than a table, that row names the section declaring the set and is counted as citing a
> prose-set authority (§3.2, §4.3).

At revision 7 that entire paragraph is **absent**. §3.3 now runs from the intro paragraph (lines 237–247)
straight to the echo table (line 249). Mechanical confirmation:

```
$ grep -nEi 'citation form|prose-set authority|stable identity.*is.*authority|particular form|every authority cell' <r7 spec>
87:  ... every authority cell of any table uses one    # <- §1.1.F, the PROHIBITION, only hit
88:  particular form; ...
$ grep -n 'navigational' <r7 spec>
1456, 1457, 1458, 1461   # only §17
```

There is **no residual fragment**; the two R6-B2-style sentences have no successor anywhere.

### 2.2 No equivalent stable-citation universal survives

The only surviving navigational-prose statement is the new §17 paragraph (lines 1454–1459), quoted whole:

> … the row counts of the individual tables are **not** restated here. **Section numbers are navigational
> prose, not authority.** The `Section (navigational)` column of this directory, and an inline section number
> written beside a table identity elsewhere in this document, are navigational aids only: they are **not**
> themselves authority, they may drift as the document is reorganised, and no closure duty attaches to them.

This sentence says **nothing** about how table authority is cited and creates **no** requirement that a table
authority be cited by a stable identity. It is a de-elevation rule, not the deleted elevation. It introduces
no identifier and no instrument.

### 2.3 §1.1.F is no longer contradicted

§1.1.F (lines 86–89) forbids any section from claiming "…every authority cell of any table uses one particular
form…". The r7 text contains **no** such claim: the only occurrence of the phrase is inside §1.1.F's own
prohibition. The r7 §17 sentence claims a status for *section numbers*, not a citation form for *authority
cells*, so it does not fall under the ban either.

### 2.4 The two former counterexample cells need no exception

The cells that falsified the r6 universal are unchanged and now unproblematic, because no rule requires a
stable identity for a table authority:

```
L254  | Sub-stages                        | **5** | row count of the §4.2 sub-stage table     | `V-2` |
L262  | Load-bearing machine-readable     | **8** | row count of the table directory in §17   | `V-15`|
       | tables                            |      | (each row names one stable table id)      |       |
```

Under r7 there is no universal to except them from, so **no exception is required** and none was added.

### 2.5 The §3.3 echo table remains interpretable

§3.3's intro retains its interpretation rule (lines 237–247), including the exact claim that each count is a
non-normative echo whose authority "is a table in this document for every row except the two whose authority
is a set declared in prose", and "The stable table identities are defined in §17." Mechanical classification
of the 12 authority cells: **10 table authorities, 2 prose-set authorities** (`Conditional nodes` → §3.2;
`Rank groups` → "distinct ranks in §4.3") — exactly the two the intro names. The header claim is true, and the
table is readable without the deleted paragraph.

### 2.6 No new instrument or identifier

The added lines contain no `P*`, no `V-*`, no `TABLE-*` id, no field name. Counts are unchanged and were
re-derived: nodes 12, stages 9, sub-stages 5, rank groups 10, edges 28, non-edges 3, predicates 29, codes 29,
checks 21, gate rows 21, tables 8 — all matching §3.3's declared echoes.

**`CV6_3_F1 = CONFIRMED_CLOSED`.**

---

## 3. `R6-B2` — the false-universal class — **CONFIRMED-CLOSED**

The class is a universal claim about authority-cell citation form that the document itself falsifies.

* **Old §1.1 instance** — deleted by revision 6 (old row 16 / the 16-row §1.1 table); r7 carries no §1.1 table
  at all (`awk 'NR>=49 && NR<=95' | grep -c '|'` in the r7 file yields no table rows in §1.1).
* **§3.3 instance (`CV6-3-F1`)** — deleted by revision 7 (§2.1–2.2 above).
* **Any third instance** — a whole-document sweep for authority/citation universals returns only:
  §1.1.F's prohibition (line 87); §3.3's *local, true* 12-row echo claim (line 238); §3.3's "no declared count
  may be treated as the authority for its own table" (line 243, an instrument rule, satisfied); and
  §16's `RC-C` statements that "every authority value [is] verifier-derived" (lines 1407, 1417), which are
  true of the design (`P1`/`P2`, `I-6`). No instance remains.

**`R6_B2 = CONFIRMED_CLOSED`.**

---

## 4. Prior families — attempted re-opening

Each family below was attacked with the strongest regression argument I could construct; none survives.

### `R6-B1` — seven-slot disposition — **CONFIRMED-CLOSED**

*Attack:* revision 7 could have disturbed §8.2/§8.3/§8.7/§9.5/`P12`/`P20` while editing nearby §3.3.
*Result:* the r7 diff does not touch any of them. §8.3 still gives all seven positions exactly one explicit
disposition (bullets at lines 613, 615, 618, 620, 624, 626, 629 — five `BOUND_*` incl. the single lawful
elision, two `UNBOUND_SPECIAL_SLOT` all-zero), §8.7 line 737 still says "The special-slot disposition is
exhaustive over all seven positions and is stated once, in §8.3", §8.2 still declares the two-kind field set
("BOUND SPECIAL-SLOT DIGESTS" vs "UNBOUND ALL-ZERO SPECIAL-SLOT ENTRIES"), and a non-zero −4/−6 fails closed
under the existing `P12`/`SEAL_PROJECTION_ELISION_INVALID`. No regression.

### `R6-B3` — spec self-identity (revision 7, predecessor revision 6) — **CONFIRMED-CLOSED**

*Attack:* the revision-number rewrite could have left a stale label, carried an r7 self-identity, or rebound
the predecessor to the wrong blob.
*Result:* H1, the identity prose, §1.1 A and §1.1 C all read `REVISION 7`; §1.1 B binds "revision 6" to commit
`70ed8b67…` + blob `93f334a0…`, both independently re-derived and both matching the revision-6 closeout
(`SPEC_FREEZE_COMMIT`/`SPEC_BLOB`); the r6 disposition
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED` matches that closeout's `PRIMARY_DISPOSITION`; all four
r7 identities are absent from the file (§0). No regression.

### `R6-B4` — `V-18` Class B (retention-mode selectors) — **CONFIRMED-CLOSED**

*Attack:* the r7 §17 edit could have weakened or re-scoped `V-18`, or `V-18` might now be self-referentially
unsatisfiable.
*Result:* the diff does not touch §15. `V-18` remains exactly one row (line 1376) with Class A (security-branch
selectors) preserved verbatim and Class B ("zero declared artifact fields whose declared purpose is to
select, propose, declare, override or exempt a `P20` retention mode/class"), schema semantics governing,
canonical names "for deterministic scanning only", and the §10.1 `retention rule` field explicitly outside
Class B's subject. The `MEASUREMENT_ONLY_DIGEST_KEYS` set is still verifier-derived and not an artifact field
(§9.5, lines 826–837), and §9.5 still records that `I-12`/`V-12` are **not** relied on for the rule. No
regression.

### revision-5 `MB-C1` — no manually maintained exhaustive changed-section list — **CONFIRMED-CLOSED**

*Attack:* the r7 edit *is* a change, and revision-7 text now names its own revisions in several places — did it
turn any of them into a changed-section list, or add an enumeration of its own edits?
*Result:* the r7 additions are (i) revision/predecessor/base identities, (ii) a deletion, (iii) a base repoint,
(iv) the §17 navigational sentence, (v) the number in "names no revision-7 edit". None enumerates changed
sections; the §17 paragraph's only "Relative to revision 2" content is unchanged and is predicate/code
bookkeeping explicitly declared "not a changed-section list" (lines 1479–1483). §1.1.D remains the single
normative statement of the policy. No regression.

### revision-5 `FV2-B1` — `P20` two modes, measurement-only set exactly two — **CONFIRMED-CLOSED**

*Attack:* the r7 edit could have created a third retention category or changed set membership.
*Result:* the diff does not touch §5.2 or §9.5. `P20` (line 434) still declares Mode A `RETAINED_OBJECT` and
Mode B `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` only; "Mode C" appears nowhere in the document;
`MEASUREMENT_ONLY_DIGEST_KEYS` still has "exactly two members" — `requirements_blob_sha256` and
`cms_signature_blob_sha256` — with the unbound all-zero −4/−6 entries outside `P20`'s evidence-value domain.
No regression.

### `RELOCATED_FALSE_UNIVERSAL`

The key risk named in the task is that the deleted §3.3 universal was re-created elsewhere, especially in the
new §17 sentence. I attacked this directly. The new §17 sentence was tested against every place in the file
where an authority is identified by a section number:

* §3.3's two prose-set rows cite "§3.2" and "distinct ranks in §4.3". Under §3.3's own surviving header the
  authority of those rows is "a set declared in prose", i.e. the declared *content*; the section number is the
  address of the declaration, not the authority. So the §17 sentence is satisfied, not falsified.
* No sentence of the form "`§X` is the authority" exists: a sweep for
  `is/are the authority|the authority of|authority is` returns only §2.3 (record), §8.3 (`identity.json` field
  set), §9.7 (C² rev-6 + renderer), §13.1/§14.2/§15/§17 ("this table"/"that directory") — no section number.
* External section citations ("C² rev-6 §11.5", "C² §15.3", "C² rev-6 §28", "design record §6.3") are
  correctly qualified external references to *content*, and are not this document's section numbers.

`RELOCATED_FALSE_UNIVERSAL = NONE`. The residual wording tension is recorded as non-blocking observation
**OBS-1** in §6, with the reason it is not the `R6-B2` class.

---

## 5. Whole-document adversarial pass

* **(A) Architectural regression — NO.** A′ selected (lines 27–28, §2.1–2.2); `OD-1(a)`-only with no
  `OD-1(b)` branch (lines 147–160, §2.2 items 1–3); B1 unconditional (`P7` line 419, §10.2, `I-6`);
  `TABLE-EDGES` is the sole graph of record with 28 rows, 0 rank/self/duplicate violations, ranks
  `0`…`9` intact (re-derived); non-edges = the mechanical equal-rank set {`S1`,`S3`},{`S1`,`S4`},{`S3`,`S4`};
  predicate↔code bijection 29↔29 with zero orphans and zero many-to-one; `P22`/`P23` non-recursive (`P22`
  named only by row 19, `P23` only by row 20, row 21 names none; all 29 predicates named by some row; zero
  unguarded MRT predicates excluding `P23`); Tier-1 gate 21 rows with rows 1–18 as `P22`'s capability domain;
  design ruling path/record intact; C² rev-6 blob and revision-9 plan blob unchanged; canonical `main`
  unchanged. The r7 diff touches none of these surfaces.
* **(B) New false universal — NO.** Universal sweep over authority/citation terms returns only the prohibition
  (§1.1.F), the true local 12-row echo claim, and true verifier-derivation claims. No new "every/all/no"
  universal is introduced by the added lines.
* **(C) Relocated false universal — NONE** (§4 above).
* **(D) New unsatisfiable predicate / gate row — NO.** The diff adds none. I re-attempted an honest
  generation against the load-bearing gates: `P12`'s all-zero −4/−6 requirement holds on the supported schema;
  `P20` Mode B's three conditions (`MEASUREMENT_ONLY_DIGEST_KEYS` closed membership, `P12` elision binding,
  proven-absent pre-image) are jointly satisfiable; the `P17` design-record digest is outside pre-image
  resolution via the §9.5 Exemption; `P25` scopes the ledger explicitly; `P24` binds the envelope to the
  governing contract. No honest generation that satisfies the design's stated contract was found to fail a
  predicate or gate row.
* **(E) New orphan code or predicate — NO.** All referenced `P*`, `V-*` and `TABLE-*` ids are defined; all
  defined predicates/checks/table ids are referenced; all 29 codes are named by exactly one predicate and
  every predicate names exactly one code. Deleted-code tokens (`OWNER_RULING_*`, `SUPERSESSION_DELTA_INVALID`,
  `TARGET_SAFETY_NOT_VALIDATED`) appear only as records of removal.
* **(F) New producer-selectable security or retention branch — NO.** No field, token, union or vocabulary is
  added; `STANDING`, `scope`, `od_1_reading`, `baseline_policy`, `supersession_permitted` and
  `generation_applicability` remain absent as fields; no retention-mode field exists; `V-18` Class A/B still
  hold. The only added sentence is a navigational-status disclaimer carrying no field.
* **(G) New false instrumentation claim — NO.** The added sentence claims no instrument; it says the opposite
  ("no closure duty attaches to them"). No check is claimed to re-derive anything it cannot.
* **(H) New strong completeness assertion about Git history or the document's own form — NO.** The added lines
  are revision numbers, a base SHA, and the navigational sentence. "names no revision-7 edit" (line 1483) is
  a **true** negative self-description (the §17 paragraph names no r7 edit) identical in form to the r6
  sentence it replaces, not a Git-history completeness claim. §1.1.F's prohibition on exhaustive properties
  of Git history is untouched.
* **(I) Cross-reference integrity — NO new dangling reference.** Internal `§N.N` targets: 54 distinct, only
  the four correctly-qualified external ones unresolved (`6.3`, `11.5`, `15.3`, `28`). The r7 §17 rewrite
  specifically removed the r6 phrase "in the sense §3.3 states", which would have become a dangling
  reference once the §3.3 paragraph was deleted — the rewrite is self-contained and matches the deletion.
* **(J) `V-21` authority immutability — PASS** (all four blobs match; authority path resolves).
* **(K) `V-10` tier honesty — PASS.** All 29 §5.2 predicates are `MACHINE_REQUIRES_TIER1`; none is described
  as enforced; §15's only `MACHINE_AVAILABLE_NOW` row is `V-21`, whose subject exists at this base.
* **(L) Revision-2 arithmetic — consistent.** r2 TABLE-CODES had 33 rows and did **not** contain
  `TARGET_SAFETY_NOT_VALIDATED`, `OWNER_RULING_NOT_PRIOR` or `OWNER_RULING_SCOPE_MISMATCH`; so "thirty-three
  rows minus eleven removed plus seven added equals twenty-nine" holds, and current `TABLE-CODES` counts 29.
* **(M) Placeholder scan — no unfilled-work marker.** The three `PLACEHOLDER` occurrences (lines 400, 1154,
  1378) are prose descriptions of the check or of `<repo-root>`/`<user-home>` placeholders, not unfilled-work
  tokens; `V-20`'s own row is excluded from its domain by its stated rule.
* **(N) §14.3 base repoint — truthful.** At `a7cbe6ab`: `scripts/verify-stage-b-sandbox.py:453` returns
  `V3_CERTIFICATION_WALK_NOT_YET_WIRED`; the CLI `add_argument` surface is exactly the seven named;
  `stage-b-signed-controller.py:544` is `--app, required=True`; `stage-b-build-app.sh:11` re-runs discovery
  inline and `:23` echoes `"$APP"`. `scripts/` and `docs/gates/gate0/rulings/` trees are byte-identical
  between `7a1f75d9` and `a7cbe6ab` (`c5a00cc4…` and `72f45035…` respectively), so the parenthetical holds.

---

## 6. Non-blocking observations (union for the parent; none is a blocker)

* **OBS-1 (new wording candidate).** §17 line 1456's first sentence — "**Section numbers are navigational
  prose, not authority.**" — is unscoped, while its second sentence is scoped to the directory column and to
  inline section numbers beside a table identity. §3.3's two prose-set rows cite a section number in their
  Authority cell. On the document's own framing (§3.3 header: those rows' authority is "a set declared in
  prose"; §17 elsewhere calls the section column an address) the sentence is satisfied, because the declared
  content is the authority and the number is its location. It is **not** the `R6-B2` class: it is not a
  citation-form claim about authority cells, it does not contradict §1.1.F, it creates no authority elevation,
  and it needs no instrument. Candidate tightening only: add "of this document" to the first sentence.
* **OBS-2 (carried, non-material in r5/r6).** `TABLE-STAGES` retains two denotations: §4.1 line 282 ("That
  table is `TABLE-STAGES`", the nine-row stage table) vs §17 line 1464 ("the stage table and the sub-stage
  table"). Pre-existing `CV3-F1b`/`CV6-1-B`; deletion of the "identity **is** authority" elevation in r7
  *reduces* its weight.
* **OBS-3 (carried, non-material).** §9.5's Exemption (design-record reference + `P17` digest outside
  pre-image resolution) vs §14.2 row 16's summary "every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves
  as a retained object" (`CV1-B`/`CV3-F3`/`OBS-D`); the normative §9.5 rule governs and `P20` holds via the
  Exemption. Unchanged by r7.
* **OBS-4 (carried, non-material).** §5.2's "none is described as enforced anywhere in this document" vs
  enforcement-attribution wording at §13.1/§14.2 (`CV6-3-OBS-C`), and act/state wording in §16.1/§2.2
  (`CV6-3-OBS-E`). Unchanged by r7.
* **OBS-5 (carried, non-material).** §1.1.D (mutable repository-wide statistics are not asserted as current)
  vs §14.3's `scripts/…:NNN` offsets; §14.3 states them as measurements at a **named historical base**, so
  they are not current claims. Unchanged by r7 except for the base repoint, which remains base-qualified.
* **OBS-6 (availability limit, recorded honestly).** The preserved `.stage-b-build/StageBSandboxRunner.app`
  fixture is untracked and I did not read it: this lane therefore did **not** independently re-measure the
  `ALL_ZERO` −4/−6 values or the fixture digests. The `nSpecialSlots = 7`, two-kind field set and retention
  semantics are internally consistent and were re-derived textually; the fixture `MEASURED` values remain
  `NOT_OBSERVED` in this worktree. This matches the r6 wave's disclosure and is not a blocker.

---

## 7. New-material-defect search — result

**No new material defect introduced by revision 7 was found.** The six diff hunks are (i) internally
consistent, (ii) independently verified against Git where they make Git claims, and (iii) free of new
universals, identifiers, instruments, fields or orphans. The single-purpose edit removes exactly the blocker
and adds only a true, non-normative navigational disclaimer.

---

## 8. Model/reasoning verification evidence

```
$ zstd -d -c <user-home>/.dsh/sessions/--<cwd-key>--/8c0e8c91-a2ac-47bd-8976-b148b2a6c159/session.v3.jsonl.zstd | head -3
{"type":"session","version":3,"id":"8c0e8c91-a2ac-47bd-8976-b148b2a6c159","cwd":"<repo-root>","parentSession":"session-7d35666e-50d5-4d4e-9943-9435168c703c","isSeeded":false,"origin":"subagent","delegationDepth":1,"agentPreset":"standard"}
{"type":"subagent/descriptor","seq":0,…,"data":{"version":3,"mode":"continuable","provider":"spawn","label":"CV7-4 complete adversarial review","agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}}
{"type":"sandbox/mode","seq":1,…,"data":{"mode":"danger-full-access","source":"delegation"}}
```

Declared contract `deepseek-flash` / `high` == effective `deepseek-flash` / `high`. No self-escalation, no
nested delegation, `delegationDepth` = 1.

---

## 9. Write-scope attestation

Only `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/CV7-4-complete-adversarial.md`
is created by this lane. The spec blob is `c2011ad8…` at both the freeze commit and this lane's head;
`git diff --name-only 9c9d1f7e <lane-head>` is exactly this one path. No other path is modified; nothing is
pushed; the main checkout at `<repo-root>` was not touched.

---

## Envelope

```
CV7_4_VERDICT = CV7_4_CERTIFIED
FREEZE_COMMIT = 9c9d1f7e63b7015cf628aadfd493210a430c02f7
SPEC_BLOB     = c2011ad8874a24d8d3459e20cf6d89d53472ccc1
SPEC_SHA256   = c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
SPEC_LINES    = 1494
CV6_3_F1 = CONFIRMED_CLOSED
R6_B1    = CONFIRMED_CLOSED
R6_B2    = CONFIRMED_CLOSED
R6_B3    = CONFIRMED_CLOSED
R6_B4    = CONFIRMED_CLOSED
MB_C1    = CONFIRMED_CLOSED
FV2_B1   = CONFIRMED_CLOSED
RELOCATED_FALSE_UNIVERSAL = NONE
NEW_ARCHITECTURAL_BLOCKERS = NONE
MATERIAL_BLOCKERS = NONE
EFFECTIVE_MODEL = deepseek-flash / reasoning high  (VERIFIED from runtime session descriptor)
```
