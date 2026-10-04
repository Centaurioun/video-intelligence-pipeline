# CV3 — Record-honesty / change-history certification (review-only lane)

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision5`
**Lane:** `CV3-record-honesty-change-history`
**Write mode:** `REVIEW_ONLY` — this memo is the only file this lane wrote; the specification,
scripts, tests, schemas, ledgers and commit history were not modified.
**Verdict:** `CV3_BLOCKED` (three findings; the MB-C1 core remediation itself is independently
`VERIFIED` — see §7).

---

## 0. Preflight (verbatim)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV3-record-honesty-change-history
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV3-record-honesty-change-history
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV3-record-honesty-change-history
base_sha=4addd9c26fa98a7fbb544a44d541967c084a3b42
head_sha=4addd9c26fa98a7fbb544a44d541967c084a3b42
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV3-record-honesty-change-history.md
```

`head_sha == base_sha` → no `BLOCKED` stop condition. The lane worktree is at the mandated base and is
clean at start (`git status --porcelain` empty).

**Model policy.** Declared `deepseek-flash` / reasoning `high`. Effective model and reasoning level are
**`NOT_OBSERVED`**: the only runtime metadata exposed to this process are `DSH_WEB_URL`, `DSH_SHELL`,
`DSH_SESSION_ID` and `DSH_HOME` (none carries model or reasoning), and no other supported
runtime/config surface is readable from inside this lane. Per the lane's MODEL POLICY clause this is
recorded as `NOT_OBSERVED`, not guessed.

---

## 1. Subject identity verification (raw output, own worktree)

```
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV3-record-honesty-change-history
$ git rev-parse --show-toplevel
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV3-record-honesty-change-history
$ git rev-parse HEAD
4addd9c26fa98a7fbb544a44d541967c084a3b42
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV3-record-honesty-change-history
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c35416c9d6b67418a18cfd504d3307f998dabd74
$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ wc -l docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1395 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git log -1 --format='%H %s'
4addd9c26fa98a7fbb544a44d541967c084a3b42 gate0(spec-r5): surgical remediation of MB-C1 and FV2-B1 - spec freeze
```

| Identity | Required | Observed | Result |
|---|---|---|---|
| freeze commit | `4addd9c26fa98a7fbb544a44d541967c084a3b42` | `4addd9c26fa98a7fbb544a44d541967c084a3b42` | ✅ VERIFIED |
| `SPEC_BLOB` | `c35416c9d6b67418a18cfd504d3307f998dabd74` | `c35416c9d6b67418a18cfd504d3307f998dabd74` | ✅ VERIFIED |
| `SPEC_SHA256` | `ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92` | `ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92` | ✅ VERIFIED |
| `SPEC_LINES` | `1395` | `1395` | ✅ VERIFIED |

No `CV3_BLOCKED_IDENTITY` condition. All substantive review below is against blob
`c35416c9…`, sha256 `ac0867cb…`, 1395 lines, at commit `4addd9c2…`.

---

## 2. Method

All evidence is static and read-only: `git cat-file`/`git show`/`git diff` on the frozen range,
`grep`/mechanical extraction over the frozen blob, and read-only inspection of the cited repository
scripts. No build, no signing, no probe, no provider/cloud call, no dependency install, no network, no
nested subagent. Two independent methods were used for the change-set derivation (hunk-to-heading
attribution and per-section body equality over order-aligned headings) and they agree exactly.

---

## 3. Task 1 — no exhaustive changed-section enumeration survives

**Result: `NONE`.**

Searches over the entire 1395-line frozen text (case-insensitive) for `every section`, `all sections`,
`sections changed`, `changed section`, `change set`/`change-set`, `sections this revision`,
`this revision changed`, `section list`, `changed-section` return exactly **one** hit, and that hit is
the remediation clause itself, not a list:

- `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md:64` (§1.1 row 16):
  "…and this revision maintains **no** changed-section list at all: the exact file/section change
  history is Git history, read from the commit range itself, and is deliberately **not** restated
  normatively here".

The former list is **absent** from the frozen blob. Verbatim, the deleted text existed at the
revision-4 freeze:

```
$ git show b3056550666bb683fb9715d691e2f05c75dc8d49:docs/superpowers/specs/2026-09-20-...-design.md | sed -n '64p'
| **16** | **Revision 4 only.** … | **Normalization.** … and every section this revision changed is §1.1, §3.1, §3.3, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §8.7, §9.3, §11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17 |
```

(`git show 01d47944:…` was **not** used for this; the deleted list was read from the revision-4 freeze
blob.) No bare list of `§` tokens is presented as a change set anywhere in the frozen text; the only
`§`-dense prose passages are §1.1 rows 1–15 (a revision-2→revision-3 **defect register**, each row
naming the affected revision-2/revision-3 section as narrative, not a changed-section change set),
§3.3's echo table, and §17's table directory. None is an enumeration of changed sections.

`EXHAUSTIVE_CHANGED_SECTION_LIST_PRESENT = NO`.

---

## 4. Task 2 — §1.1 row 16, quoted in full, and adjudicated

### 4.1 Full verbatim text of the frozen row 16 (line 64)

```
| **16** | **Revision 4 only.** Derived counts, cross-references and coverage claims were duplicated manually in prose, so a correction could close a table while a stale echo of it survived | **Normalization.** Every derived fact now has exactly one authoritative home; load-bearing tables carry stable semantic identifiers (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and the §3.3 echo table's authority cells now cite the stable identifier, as do the references this revision corrected or introduced (section numbers remain beside them as navigational prose, which is permitted because they are not authority); a value derivable from a table is not restated in prose without a named re-deriving check (§3.3); the `MB-A`…`MB-H` residuals of the revision-3 certification are closed, and this revision maintains **no** changed-section list at all: the exact file/section change history is Git history, read from the commit range itself, and is deliberately **not** restated normatively here |
```

Also verbatim, the table that contains it (line 45) and the `TABLE-STAGES` authority cells implicated in
§5 below:

```
### 1.1 What revisions 3 and 4 change

| # | Revision-2 defect (section numbers are **revision-2** self-references and are not revision-3 numbers) | Revision-3 disposition (section numbers are **revision-3**) |
```

### 4.2 Adjudication

**(a) Does row 16 assert, imply or insinuate that it is a complete or authoritative account of what the
revision changed?** **No.** The only change-history sentence is a *renunciation* of such an account
("maintains **no** changed-section list at all … deliberately **not** restated normatively here"). It
does not claim completeness, exhaustiveness, or authority over the change history; it explicitly
delegates that to Git and to "the commit range itself".

**(b) Does it assert anything about the document's own change history that can be FALSIFIED against
git?** **No falsifiable change-history claim survives.** The change-history sentence is verified true of
the frozen bytes (Task 1). One cross-artifact identity observation is recorded, and it is *not* a
falsified claim:

> **OBS-1 (identity label, non-blocking).** The frozen document self-identifies as `REVISION 4`
> (line 1 title, line 6 identity block) and nowhere mentions a revision 5, while the freeze commit is
> `gate0(spec-r5)` and the run ledger's own title is "revision-5 surgical remediation"
> (`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/ledger.md:1`). Read
> internally ("this revision" = the text in hand, as §3.2/§5.1/§9.4/§10.4 use it throughout), row 16's
> sentence is true. Read as a statement about *revision 4*, it would be false, because revision 4's
> frozen identity (`b3056550`, blob `dc5c2a33…`, 1328 lines) did maintain such a list at its line 64.
> The document never states that its bytes were amended after revision 4's freeze, so the two readings
> are not disambiguated by the text. This is a revision-label ambiguity, not a false statement; the
> document makes no claim about which commit froze it.

**(c) Does it remain an honest statement of revision 4's PURPOSE?** **Yes.** The defect column
("Derived counts, cross-references and coverage claims were duplicated manually in prose, so a
correction could close a table while a stale echo of it survived") is a characterization of the
normalization defect, and the disposition matches the revision-4 normalization commit
(`95547c7c gate0(spec): revision 4 normalization - stable table ids, single-home derived facts`). The
purpose statement is honest.

**(d) Is the claim that no changed-section list is maintained actually TRUE of the frozen document (is
the statement self-consistent)?** **Yes.** `EXHAUSTIVE_CHANGED_SECTION_LIST_PRESENT = NO`; the sentence
is not self-falsifying. `S1_1_SELF_CONSISTENT = YES`.

**(e) Does row 16 contain any *other* falsifiable assertion?** **Yes — one, and it is the lane's primary
blocker** (`CV3-F1`, §9). The clause

> "…and the §3.3 echo table's authority cells now cite the stable identifier…"

is **false as written**. Mechanical inspection of all twelve §3.3 authority cells (lines 221–232):

| Quantity (§3.3 row) | Authority cell | Cites stable id? |
|---|---|---|
| Nodes | ``row count of `TABLE-NODES` (§3.1)`` | yes |
| Conditional nodes | `§3.2` | no — prose-set authority (declared exception, line 208) |
| Stages | ``row count of `TABLE-STAGES` (§4.1)`` | yes |
| **Sub-stages** | **`row count of the §4.2 sub-stage table`** | **NO — cites a section number only** |
| Rank groups | `distinct ranks in §4.3` | no — prose-set authority (declared exception, line 209) |
| Dependency edges | ``row count of `TABLE-EDGES` (§4.4)`` | yes |
| Declared non-edges | ``row count of `TABLE-NONEDGES` (§4.5)`` | yes |
| Predicates | ``row count of `TABLE-PREDICATES` (§5.2)`` | yes |
| Distinct failure codes | ``row count of `TABLE-CODES` (§13.1)`` | yes |
| Verification checks | ``row count of `TABLE-VERIFICATION-CHECKS` (§15)`` | yes |
| Tier-1 gate rows | ``row count of `TABLE-TIER1-GATE` (§14.2)`` | yes |
| Load-bearing machine-readable tables | `row count of the table directory in §17 (each row names one stable table id)` | n/a (the directory itself) |

The two prose-set rows are declared exceptions in §3.3's own preamble, so a charitable reading of row 16
survives for them. The **Sub-stages** row is an **undeclared** exception: §17 (line 1366) assigns that
very table the stable identifier `` `TABLE-STAGES` ``:

```
| `TABLE-STAGES` | the stage table and the sub-stage table | §4.1, §4.2 |
```

so the stable identifier exists and the cell does not cite it. Row 16's claim is therefore false for at
least one of the twelve cells under any reading. This is the same defect class as MB-C1 — a universal
prose claim that a single counter-example falsifies — located in the same row MB-C1 was about.

The same evidence exposes a **second, supporting defect** (`CV3-F1b`, §9): the identifier
`` `TABLE-STAGES` `` has two conflicting denotations in the frozen text. §4.1 line 252 declares
"**That table is `TABLE-STAGES`.**" of the nine-row stage table alone, while §17 line 1366 defines
`TABLE-STAGES` as "the stage table **and** the sub-stage table". §3.3 then counts the two tables
separately (9 and 5) while citing the identifier for only one of them. The normalization row's own
"exactly one authoritative home… load-bearing tables carry stable semantic identifiers" claim is
therefore not fully discharged for this identifier.

---

## 5. Task 3 — independent re-derivation of the changed-section sets

### 5.1 Method

Two independent mechanical methods, both from the lane's own worktree:

1. **Hunk-to-heading attribution**: `git diff -U0` hunk headers are mapped to the nearest preceding
   heading in the old file (for the deleted side) and in the new file (for the added side).
2. **Per-section body equality**: both revisions are split into heading-delimited sections by index
   (heading order is preserved across both ranges), and each aligned pair is compared verbatim;
   a section is "changed" if its body or its heading text differs.

Both methods returned identical sets.

### 5.2 Revision 4 change set — `6b4ee26483ccadb399483f039d3901d00740f42a` → `b3056550666bb683fb9715d691e2f05c75dc8d49`

Method 2 output (sections whose body or heading differs):

```
[TITLE] Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 3**
[body] 1. Authority, revision identity, and scope
[TITLE] 1.1 What revision 3 changes
[body] 2.2 Design authority and the applied decisions
[body] 3.1 Nodes
[body] 3.2 Conditional nodes, dropped nodes, counts
[body] 3.3 Declared counts — derived echoes, not normative authority
[body] 4.1 The nine stages
[body] 4.3 Notation law and rank assignment
[TITLE] 4.4 Dependency edge table (`I-1`) — the sole graph of record
[TITLE] 4.5 Declared non-edges at shared ranks (`I-2`)
[body] 5.1 Tier vocabulary
[body] 5.2 Predicate table
[body] 6. Structural invariants
[body] 8.3 Retained projection (byte-exact)
[body] 8.4 `S8` — the exact retained verifier extraction
[body] 8.6 `S9` identity homes — one value, one home
[body] 9.3 Result order
[body] 11. Byte discipline
[body] 12.2 `S1` — the closed render-input field set
[body] 12.3 Raw host discovery — including the tracked ledger
[body] 12.4 Signing identity in tracked evidence
[body] 12.5 Honest statement of what is not retained
[body] 12.6 Scope of this privacy guarantee, and the historical residual (`MB-13`)
[TITLE] 13.1 Vocabulary — 29 codes, one semantic condition each
[body] 14.2 `N8` — required Tier-1 implementation phase
[body] 14.3 Measured statement of today's gap
[body] 15. Verification strategy
[body] 16. Historical finding coverage
[body] 17. Scope, size discipline, and disposition
```

**Derived revision-4 changed-section set** (section bodies/headings that differ, excluding the
document title/preamble block, which also changed):
**§1, §1.1, §2.2, §3.1, §3.2, §3.3, §4.1, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §9.3,
§11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17.**
The title/preamble block (lines 1–33 of the new file, the revision-identity block) also changed and is
listed here for completeness but was excluded from the earlier certification's §-token comparison.

**Reproduction of both discrepancy directions** against the deleted list
`§1.1, §3.1, §3.3, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §8.7, §9.3, §11,
§12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17`:

| Direction | Set (independently re-derived) |
|---|---|
| **Changed but omitted** (derived ∖ declared) | **§1, §2.2, §3.2, §4.1** |
| **Declared but unchanged** (declared ∖ derived) | **§4.2, §8.7** |

This reproduces the prior certification's finding **exactly, in both directions**. §4.2 and §8.7 were
asserted changed and are byte-identical between `6b4ee264…` and `b3056550…`; §1 (the section-1 body),
§2.2, §3.2 and §4.1 were changed and were omitted. The deleted list was therefore false in both
directions, and its deletion (rather than correction) was the right disposition.

### 5.3 Frozen-revision change set — `b3056550…` → `4addd9c2…` (the r5 remediation)

Method 2 output:

```
[body] 1.1 What revisions 3 and 4 change
[body] 3.1 Nodes
[body] 4.2 Sub-stages
[body] 5.2 Predicate table
[body] 8.7 Elided members, and the two-class re-verifiability statement
[body] 9.4 Reference classes and resolution arms (`P19`)
[body] 9.5 Retention rule (`P20`)
[TITLE] 10.4 Consumption record for the design record   →   10.4 Recording of the design record
[body] 12.5 Honest statement of what is not retained
[body] 13.1 Failure vocabulary (`TABLE-CODES`) — one semantic condition per row
[body] 14.2 `N8` — required Tier-1 implementation phase
```

**Derived frozen (r5) touched-section set: §1.1, §3.1, §4.2, §5.2, §8.7, §9.4, §9.5, §10.4, §12.5,
§13.1, §14.2** — eleven sections, matching the freeze commit's own "Surfaces touched (11, mechanical)"
statement exactly. Heading text differs only for §10.4; heading **count** is 71 in both revisions, so no
section was added, removed, split or merged.
`REV5_TOUCHED_SECTIONS_DERIVED = §1.1, §3.1, §4.2, §5.2, §8.7, §9.4, §9.5, §10.4, §12.5, §13.1, §14.2`.

---

## 6. Task 4 — counts and stale literals

### 6.1 The twelve §3.3 echoes vs mechanical re-counts of their authorities

| §3.3 line | Echo | Mechanical re-count | Named check | Result |
|---|---|---|---|---|
| 221 | Nodes 12 | `TABLE-NODES` rows = 12 | `V-1` | ✅ |
| 222 | Conditional nodes 0 | §3.2 declares none = 0 | `V-2` | ✅ |
| 223 | Stages 9 | §4.1 `N0`…`N8` rows = 9 | `V-2` | ✅ |
| 224 | Sub-stages 5 | §4.2 rows = 5 (`N4a`,`N4b`,`N6a`,`N6b`,`N6c`) | `V-2` | ✅ count; ❌ authority citation (`CV3-F1`) |
| 225 | Rank groups 10 | distinct ranks in §4.3 = `0`…`9` = 10 | `V-3` | ✅ |
| 226 | Dependency edges 28 | `TABLE-EDGES` rows = 28 | `V-4` | ✅ |
| 227 | Declared non-edges 3 | `TABLE-NONEDGES` rows = 3 | `V-6` | ✅ |
| 228 | Predicates 29 | `TABLE-PREDICATES` rows = 29 | `V-8` | ✅ |
| 229 | Distinct failure codes 29 | `TABLE-CODES` rows = 29 (no duplicate tokens) | `V-11` | ✅ |
| 230 | Verification checks 21 | §15 `V-1`…`V-21` rows = 21 | `V-13` | ✅ |
| 231 | Tier-1 gate rows 21 | §14.2 rows 1–21 = 21 | `V-14` | ✅ |
| 232 | Load-bearing tables 8 | §17 directory `TABLE-*` rows = 8 | `V-15` | ✅ |

Every one of the twelve echoes is covered by a named count-bearing check, and every named check
re-counts the table it names. No stale count literal found in §3.3.

### 6.2 §13.1's "seven added / eleven removed / thirty-three minus eleven plus seven equals twenty-nine"

Independently re-derived against the revision-2 frozen blob `1c0bc3e9…` (`01d47944`, 1099 lines, whose
§12.1 heading itself reads "Vocabulary — **33** codes, one semantic condition each"):

```
rev2 §12.1 first-cell code tokens : 33
current TABLE-CODES rows          : 29
removed (rev2 ∖ current)          : 11  = OWNER_RULING_ABSENT, OWNER_RULING_AMBIGUOUS,
                                         OWNER_RULING_UNRESOLVABLE, OWNER_RULING_DIGEST_MISMATCH,
                                         OWNER_RULING_INAPPLICABLE, OWNER_RULING_NOT_EFFECTIVE,
                                         OWNER_RULING_ALREADY_CONSUMED, OWNER_RULING_BRANCH_CONFLICT,
                                         OWNER_RULING_SUPERSEDED_AFTER_FREEZE,
                                         OWNER_RULING_SUPERSESSION_INCOMPLETE, SUPERSESSION_DELTA_INVALID
added   (current ∖ rev2)          :  7  = AUTHORITY_ECHO_MISMATCH, AUTHORITY_CONSUMPTION_NOT_RECORDED,
                                         ENVELOPE_REFERENCE_NOT_ACCEPTED, GATE_COVERAGE_INCOMPLETE,
                                         RAW_DISCOVERY_RETAINED, S8_NOT_RETAINED_EXACTLY,
                                         SEAL_IDENTITY_HOME_INCOMPLETE
33 − 11 + 7 = 29
prose-enumerated removed set == derived removed set : EXACT MATCH
prose-enumerated added   set == derived added   set : EXACT MATCH
```

So the arithmetic and both enumerations are **true and exactly re-derived**. Two prose-precision
observations:

> **OBS-2 (non-blocking).** §13.1 line 1132–1133 asserts the two cardinalities "are re-derived
> mechanically from the revision-2 and revision-4 `TABLE-CODES` sets". No **named** instrument in the
> frozen document performs that comparison: `V-11` (line 1274) counts the current `TABLE-CODES` rows
> and §13.1 itself says it "makes **no** claim about this list", and §16.2's two closure domains are the
> `P-MB`/`MB` groups, not the code sets. The revision-2 comparison lives in the run ledger, as §17
> line 1383 states. The numbers are correct (re-derived above); only the "mechanically re-derived"
> attribution has no named instrument inside the specification.

> **OBS-3 (non-blocking, self-referential wording).** §13.1 line 1133 ends "…and are asserted from prose
> nowhere." The sentence itself asserts both cardinalities in prose. Read strictly it is self-falsifying;
> read as "rest on mechanical re-derivation rather than on prose assertion" it is honest. Same family as
> the MB-C1 wording class, no factual error.

### 6.3 §17's table-directory count

§17's directory has exactly 8 `TABLE-*` rows (`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`,
`TABLE-NONEDGES`, `TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`,
`TABLE-VERIFICATION-CHECKS`), matching §3.3's echo of 8 and `V-15`. The directory is not restated by a
literal count in §17 (line 1349–1361 deliberately withholds it), so there is no stale literal.

### 6.4 Counts inside the rewritten §9.4/§9.5/§10.4/§12.5/§8.7/§1.1/§14.2 rows

- §9.5's `MEASUREMENT_ONLY_DIGEST_KEYS`: "exactly two members" (line 741) is echoed by §8.7 line 664
  ("the entire membership"), §12.5 line 1030 ("the **only** members"), §13.1 line 1105 ("the closed set")
  and §14.2 row 16 line 1189 ("exactly the two enumerated elided-member digests"). All five agree; the
  two members are named only once, in §9.5 lines 742–743. ✅
- §14.2 line 1162–1165: four declared row kinds — capability (1–18), aggregate (19), closure (20),
  re-verification (21) — sums to the 21 rows `V-14` counts. ✅
- §14.2 line 1200: "All 29 predicates of `TABLE-PREDICATES` are named by some row of this table."
  Re-derived: rows 1–18 name 27 predicate rows
  (`P1`,`P2`,`P3a`,`P3b`,`P4`,`P5a`,`P5b`,`P6`…`P17`,`P18a`–`P18c`,`P19`,`P20`,`P21`,`P24`,`P25`),
  row 19 names `P22`, row 20 names `P23` → 29. ✅
- §1.1 row 16 contains no numeric count. ✅
- §10.4 / §12.5 / §8.7 / §9.4 contain no numeric count outside the two-member set. ✅

`STALE_COUNT_OR_REFERENCE` = the §3.3 Sub-stages authority citation and the `TABLE-STAGES` denotation
conflict only (findings `CV3-F1`/`CV3-F1b`, lines 224, 252, 1366, and row 16 at line 64). No stale
numeric literal was found.

---

## 7. Task 5 — mirror consistency (retention / P17 / P20 / gate row 16)

Mention inventory (line numbers in the frozen blob):

| Subject | Occurrences |
|---|---|
| retention modes | 404 (`P20`), 643 (§8.6), 664 (§8.7), 722, 727, 729, 736, 761 (§9.5), 1105 (§13.1), 1189 (§14.2 row 16) |
| `MEASUREMENT_ONLY_DIGEST_KEYS` | 664, 741, 1031, 1105, 1189 |
| `requirements_blob_sha256` | 742 (only) |
| `cms_signature_blob_sha256` | 743 (only) |
| `P20` | 404, 664, 720, 724, 747, 761, 874, 879, 1189 |
| `P17` | 178, 263, 265, 399, 775, 857, 1186 |
| `AUTHORITY_CONSUMPTION_NOT_RECORDED` | 248, 399, 870, 1083, 1127, 1186 |
| `EVIDENCE_NOT_RETAINED` | 249, 404, 727, 1105, 1189 |
| gate row 16 | 1189 (`TABLE-TIER1-GATE` row 16) |
| `§9.5` | 404, 664, 784, 1031, 1105, 1189 |
| `§10.4` | 63 (§1.1 row 15), section title line 854 |
| design record "consumption" | 414, 861 (negation), 870, 1127, 1186 |

### 7.1 Consistent

- The two retention modes and their two members are named identically and consistently wherever they
  appear; the members are named only in §9.5, and §8.7/§12.5/§13.1/§14.2 row 16 all defer to §9.5.
- §9.5's Mode B three conditions (closed membership, `P12` lawful elision, proven-absent pre-image) are
  mirrored faithfully by §13.1 line 1105 and by §14.2 row 16's machine-check and expected cells.
- `P17` is stated once (§5.2 line 399) as a per-generation record-honesty predicate; §4.2 lines 263/265,
  §3.1 line 178, §9.5 line 775, §10.4 line 856–863 and §13.1 line 1083 restate it without the removed
  cross-generation chain.
- §10.4's removal statement is consistent: no first-consuming-generation semantics, no keyed one-shot
  consumption, no digest of another generation's `S10`, no requirement to resolve it (lines 860–862);
  the §10.4 rationale (lines 873–880) explains why the removed requirement was `P20`-unsatisfiable.

### 7.2 Stale-phrase sweep (`SURVIVING_STALE_PHRASES`)

`one-shot` (1 hit), `first-consuming-generation` (1 hit) and `digest of any other generation's S10`
(1 hit) occur **only** inside §10.4's explicit negation at lines 860–861. `consuming generation`,
`digest of the consuming generation's S10` and `every digest resolves` occur **nowhere** in the frozen
text.

```
860: There is **no first-consuming-generation semantics**,
861: no keyed one-shot consumption, **no digest of any other generation's `S10`**, and no requirement to resolve
862: another generation's `S10`.
```

`SURVIVING_STALE_PHRASES = NONE` (the three above are negations, not stale assertions).

### 7.3 Residual-vocabulary observations (non-blocking)

> **OBS-4.** The word "consumption" survives at lines 248 (the `N6` code list), 399 (`P17` failure code),
> 414 ("the design-record **consumption** record"), 861 (inside the negation), 870, 1083, 1127
> ("`AUTHORITY_CONSUMPTION_NOT_RECORDED` (the design-record **consumption** record)") and 1186 ("omit
> the design-record **consumption** record"). §10.4's title was changed from "Consumption record for the
> design record" to "Recording of the design record", and lines 860–862 remove *consuming-generation*
> semantics, so "consumption record" at lines 414, 1127 and 1186 is legacy vocabulary for what §10.4 now
> calls the per-generation recording. It is not contradictory (the failure-code literal
> `AUTHORITY_CONSUMPTION_NOT_RECORDED` is unchanged and still correct), but it is a residue the retitle
> did not sweep.

> **OBS-5.** §9.6 line 784 says "so `§9.5` arm (a) can retain them". The arms (a)–(d) are defined in
> §9.4; §9.5 line 730 calls them "arm (a), (b) or (c) of `§9.4`". "§9.5 arm (a)" is therefore a
> cross-reference imprecision (the reference target exists, so it is not dangling).

### 7.4 Inconsistent — the FV2-B1 residual (`CV3-F3`, blocker)

The rewritten retention surface does **not** agree with itself on the domain of "every recorded evidence
value". Verbatim:

```
404: | **P20** | **Retention closure.** Every recorded evidence value — every digest, and every commit, tree or blob
     identity — recorded in this generation's own artifacts (`S8`, `S9`, `S11`, `S12`, `S10`) is assigned by the
     **verifier** to exactly one applicable retention mode declared by §9.5 and satisfies it: **A** `RETAINED_OBJECT`
     — the referenced object/pre-image resolves through the applicable §9.4 retained-object arm; or **B**
     `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` … `EVIDENCE_NOT_RETAINED` fires when a value satisfies neither mode

722: **Two retention modes, exactly one assignment per recorded value.** Every recorded evidence value — every
     digest, and every commit, tree or blob identity — recorded in **this generation's own artifacts** (`S8`,
     `S9`, `S11`, `S12`, `S10`) is assigned by the **verifier** to exactly one applicable mode below …

773: **Exemption.** The design record of §2.2 resolves by arm (d). Both the
     `AUTHORITY_DESIGN_RECORD_REFERENCE` of §9.4 **and** the digest of the design record's bytes recorded by
     `P17` in `S10` and `S11` are outside this rule's pre-image-resolution requirement.

1189: | 16 | Package retention and additivity (`P20`, `P21`) | … | empty diffs, else `EVIDENCE_PACKAGE_NOT_ADDITIVE`;
      **every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a retained object** (retained-object
      resolution) and **exactly the two enumerated elided-member digests resolve as retained measurement records**
      (retained measurement-record resolution), the two resolution kinds reported separately, else
      `EVIDENCE_NOT_RETAINED` | PARTIAL … |
```

`P17` (line 399) and §10.4 (line 856) require `S10` and `S11` to record the design record's resolved blob
digest. That digest is therefore a value "recorded in this generation's own artifacts (`S8`, `S9`,
`S11`, `S12`, `S10`)" and is inside `P20`'s and §9.5's stated domain. But §9.5's own Exemption says the
design record "resolves by arm (d)" — and Mode A admits only arms (a)/(b)/(c) — while the digest is not
a member of `MEASUREMENT_ONLY_DIGEST_KEYS`, so Mode B cannot cover it either. Consequences as written:

- `P20`'s "assigned … to exactly one **applicable** retention mode" has **zero** applicable modes for
  that value, and `P20` fires `EVIDENCE_NOT_RETAINED` "when a value satisfies neither mode";
- gate row 16's Expected cell asserts the universal "**every value outside
  `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a retained object** … else `EVIDENCE_NOT_RETAINED`", which
  the design-record digest does not satisfy under the Exemption's own "resolves by arm (d)" statement.

Two readings exist and the frozen text does not choose between them: either the Exemption is
belt-and-braces and the design-record digest does in fact resolve as a retained object under arm (b)
(in which case the Exemption's "resolves by arm (d)" and its silence inside `P20`/gate row 16 are at
best confusing), or the Exemption is a third disposition (in which case `P20`'s, §9.5's and gate row
16's universals are false and would fail closed on every honest generation — the exact
`UNSATISFIABLE_PREDICATE` shape this revision was frozen to repair). This is a mirror disagreement
between `P20`/§9.5-opening/§14.2 row 16 and §9.5's Exemption, inside the touched surface of the
FV2-B1 remediation.

---

## 8. Task 6 — no false `PASS`, certification, enforcement or executed check

### 8.1 Status line — honest

Lines 26–30: `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_DRAFT`; "not a certification, not an
implementation plan, not an implementation authorization, and not a runtime policy decision for any
generation. **No `PASS` is claimed** for Gate 0, Stage B, this specification, or any generation, and no
runtime test is claimed to have been executed." ✅ Honest.

### 8.2 Literal `PASS` tokens

31 occurrences: 28 are `TABLE-EDGES`' `CHECK` column cells (lines 301–328), plus lines 28 (the
disclaimer), 1239 (quoting `derive_target_safety_state`'s `PASS` vocabulary) and 1324 (the `MC-5`
historical finding). The 28 `TABLE-EDGES` cells are **substantively true**, independently re-derived:

```
TABLE-EDGES rows = 28
rows violating CONSUMER_RANK > CONSUMED_RANK : 0
self edges                                  : 0
duplicate ordered pairs                     : 0
```

So no false `PASS` cell exists. (Observation, non-blocking: the status line's "No `PASS` is claimed …
for this specification" coexists with 28 literal `PASS` tokens; they are per-row static rank-discipline
results of a `DOCUMENT_CHECK`, not a Gate/Stage/certification `PASS`, so the two do not contradict.)

### 8.3 §5.1/§5.2 tier-honesty — `MACHINE_AVAILABLE_NOW` emptiness claim true; enforcement claim FALSE

All 29 `TABLE-PREDICATES` rows carry class `MACHINE_REQUIRES_TIER1` (verified mechanically), so §5.1's
"At this base the class has **no members** among §5.2's predicates" (line 368) is true. §15 uses exactly
one `MACHINE_AVAILABLE_NOW` row (`V-21`, as declared at line 1257) and no `NOT_OBSERVED` class. ✅

But §5.2 line 416 —

```
416: `MACHINE_REQUIRES_TIER1`, and none is described as enforced anywhere in this document.
```

— is **false as written** (`CV3-F2`). Four sentences describe `MACHINE_REQUIRES_TIER1` predicates as
enforcing, contradicting §5.1's rule (line 369 "**Such a predicate must never be described as
enforced.**") and `V-10`'s expected result (line 1273 "zero enforcement claims"):

```
695: artifact may name a later-ranked value (`I-7`), and `P16` enforces the governed result-order instances.
696: that SHA does not exist at `N6c`, so the rule is enforced structurally by `S10`'s field list and
     mechanically by `P16`.
948: this specification or into any remediation-lane memo.** `P25` enforces this over the generation's tracked
981: What this specification claims, and what `P13` enforces within its stated domain, is narrower and true.
```

`P13`, `P16` and `P25` are all `MACHINE_REQUIRES_TIER1` predicates, and gate rows 11, 13 and 18 record
`Exists today = NO`. The document's own §5.2 blanket sentence and its own `V-10` instrument therefore
contradict its own prose. (A charitable reading — "P16 enforces X" as a statement of the predicate's
normative role rather than of runtime enforcement — is available, but the frozen text does not state it,
and the blanket "anywhere in this document" leaves no room for it.)

### 8.4 §15 honest-limits — honest

Lines 1286–1297 correctly state that `DOCUMENT_CHECK` "is not a runtime certification", that `V-16`
"requires the §14.2 capabilities and was **not** executed", that `V-20`/personal-value scanning is a
forward obligation, and that no row "makes a claim its own instrument cannot derive". ✅

### 8.5 `TABLE-TIER1-GATE` `Exists today` / `Expected` cells — honest

`Exists today` values are `NO` for rows 1–14, 17–21 and `PARTIAL` for rows 15 and 16. Independent
read-only spot-checks of the cited evidence all confirm:

| Cited claim | Verified |
|---|---|
| `stage-b-build-app.sh:11` re-runs discovery inline | ✅ line 11 invokes `scripts/stage-b-discover-host.py` |
| `stage-b-build-app.sh:23` `echo "$APP"` | ✅ |
| `verify-stage-b-sandbox.py:453` returns `V3_CERTIFICATION_WALK_NOT_YET_WIRED` | ✅ |
| `stage-b-signed-controller.py:544` `add_argument("--app", required=True)` | ✅ |
| `O_EXCL` matches no implementation file | ✅ no `O_EXCL` in `*.py`/`*.sh` |
| `GENERATION_IDENTITY_COLLISION` matches no implementation file | ✅ |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` matches no Python file | ✅ |
| verifier CLI surface is `receipt`, `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface` | ✅ exactly those seven at lines 531–539 |

No false `Expected`/`Exists today` cell found; no false `MEASURED`.

`FALSE_PASS_CLAIMS` = the four enforcement descriptions above (`CV3-F2`); no `PASS`, certification, or
executed-check claim is unsupported.

---

## 9. Task 7 — reference closure

Mechanical extraction over the whole frozen text:

| Reference family | Result |
|---|---|
| own-document `§<n>[.<m>]` | **zero dangling** own-document references. Four flagged tokens are external-authority references and are each explicitly qualified: `design record §6.3` (line 134), `C² rev-6 §11.5` (lines 421, 1243), `C² §15.3` (line 812), `C² rev-6 §28` (lines 813, 1003). All 68 distinct own-document section numbers used resolve to real headings. |
| `TABLE-*` named in text | **zero undefined**. All eight ids named anywhere (`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`, `TABLE-NONEDGES`, `TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`, `TABLE-VERIFICATION-CHECKS`) exist in §17's directory; no directory row is unreferenced. |
| `P<n>` referenced | **zero undefined**. All 29 defined (§5.2), and the predicate⇄code mapping is a strict bijection: 29 predicate rows ↔ 29 `TABLE-CODES` rows, no code orphaned, no predicate naming a non-existent code. |
| `V-*` referenced | **one qualification**: `V-24` at line 61. `V-24` is **not** defined in §15 (`V-1`…`V-21` only). It appears inside §1.1 row 13's *revision-2 defect* column — "`V-24`'s completeness domain was doubly and incompatibly defined" — and the same row says "The instrument is replaced by two explicitly enumerated deterministic closure domains (§16.2)". It is therefore a **revision-2 historical instrument identifier, not a dangling live reference**. Observation (non-blocking): the §1.1 column header caveats only "section numbers are revision-2 self-references", not instrument identifiers, so the historical status of `V-24` is contextual rather than explicit. |
| `S<n>` referenced | **zero undefined** excluding the declared-removed `S5`/`S6`. All live `S` tokens resolve to `TABLE-NODES` rows. `S5`/`S6` occur only at lines 49, 125, 163, 164, 202, 285, 289 and 1379, every one an explicit "removed / not defined / preserved by reference only" statement. |

`DANGLING_REFERENCES = NONE` (with the `V-24` historical-identifier qualification above).

---

## 10. Task 8 — hygiene

| Check | Result |
|---|---|
| unfilled-work placeholders (`TODO`, `FIXME`, `TBD`, `XXX`, `PLACEHOLDER`, `LOREM`, `FILL-IN`, `<<<`, `>>>`, `[[`, `]]`, `to be written`, `to be filled`, trailing empty `##` headings) | **CLEAN** — zero hits outside V-20's own declaration row (line 1283), which names the pattern list as data. Empty-heading scan: zero. |
| angle-bracket tokens | only `<repo-root>` and `<user-home>` (line 1061, the mandated forward placeholders), and `<commit>`/`<path>`/`<sha>`/`<n>` (lines 706, 708, 1187, 1335, 1336) used as metavariables in commands/identifiers. No unfilled placeholder. |
| absolute local-user paths (`/Users/`, `/home/`, `/root/`, `C:\Users`) | **CLEAN** — zero hits. |
| forbidden `→` token | **exactly one occurrence**, line 274, inside §4.3's own prohibition: "The character `→` is **forbidden** in normative statements." No `⟹`, no `->`. |
| the seven "must never be written" sentences | all seven occur **only** in prohibition/falsification context: (1) "the exact signed bundle is retained" — lines 96, 886; (2) "no team identifier is retained anywhere" — line 886; (3) "the superblob ends exactly at EOF" — lines 58, 887; (4) "the retained index carries each blob's length" — line 887; (5) "because they are separate, they are sound" — line 844; (6) "the signature protects the bundle" — line 888; (7) "B1 may be parameterized by a generation-scoped ruling" — line 888. Every occurrence is inside a "is false / must never be written / must not be used" construction. |

`HYGIENE = CLEAN`.

---

## 11. Findings register

| ID | Severity | Location | Finding |
|---|---|---|---|
| **CV3-F1** | **BLOCKER** | line 64 (§1.1 row 16), contra line 224 (§3.3 Sub-stages authority) | Row 16 asserts "the §3.3 echo table's authority cells now cite the stable identifier". The Sub-stages authority cell cites only "the §4.2 sub-stage table", although §17 line 1366 assigns that table the stable identifier `TABLE-STAGES`. A universal prose claim falsified by one counter-example — the MB-C1 defect class, in the MB-C1 row. |
| **CV3-F1b** | **BLOCKER** (supporting F1) | lines 252, 224, 1366 | `TABLE-STAGES` has two conflicting denotations: §4.1 line 252 declares it the nine-row stage table alone, §17 line 1366 defines it as "the stage table and the sub-stage table". §3.3 cites the identifier for the 9-row count but not for the 5-row count, so the "stable semantic identifier / exactly one authoritative home" normalization is not discharged for this identifier. |
| **CV3-F3** | **BLOCKER** | lines 404 (`P20`), 722 (§9.5 opening), 1189 (§14.2 row 16) contra lines 773–775 (§9.5 Exemption) | The rewritten FV2-B1 retention surface is not self-consistent for the `P17`-recorded design-record blob digest: the value is inside `P20`'s/§9.5's stated domain and is neither a `MEASUREMENT_ONLY_DIGEST_KEYS` member nor (per the Exemption's "resolves by arm (d)") a Mode A arm (a)/(b)/(c) resolution, so `P20`'s "exactly one applicable retention mode" has zero applicable modes and gate row 16's "every value outside `MEASUREMENT_ONLY_DIGEST_KEYS` resolves as a retained object" is unsatisfied. Either the Exemption is redundant or the universals are false; the frozen text does not say which. |
| **CV3-F2** | MATERIAL (flag) | line 416 contra lines 369, 1273; occurrences 695, 696, 948, 981 | §5.2's "none is described as enforced anywhere in this document" is contradicted by four sentences describing `MACHINE_REQUIRES_TIER1` predicates `P13`/`P16`/`P25` as enforcing. Defensible under a narrow reading of "described as enforced", but it is an enforcement attribution to unimplemented predicates and it defeats `V-10`'s declared expected result. |
| OBS-1 | informational | lines 1, 6; commit `4addd9c2` | The frozen document self-identifies as `REVISION 4` and never mentions revision 5, while the freeze commit is `gate0(spec-r5)` and the run ledger calls it the "revision-5 surgical remediation". No false claim (see §4.2(b)); a label ambiguity only. |
| OBS-2 | informational | line 1132 | "re-derived mechanically" for the 33/11/7 cardinalities has no named instrument inside the specification (`V-11` disclaims it); the numbers themselves are correct. |
| OBS-3 | informational | line 1133 | "are asserted from prose nowhere" is self-referential wording; no factual error. |
| OBS-4 | informational | lines 414, 1127, 1186 (+ code literal) | Legacy "consumption record" vocabulary survives §10.4's retitle to "Recording of the design record". Not contradictory. |
| OBS-5 | informational | line 784 | "§9.5 arm (a)" — arms (a)–(d) are §9.4's. Not dangling. |
| OBS-6 | informational | line 61 | `V-24` is a revision-2 historical instrument identifier, not a live §15 row; not dangling. |

## 12. What this lane VERIFIED as correct (independent of the blockers)

- **MB-C1's core remediation is correct.** The exhaustive revision-4 changed-section list is gone from
  the frozen text; it was **deleted and not replaced**. No exhaustive or hand-maintained changed-section
  enumeration survives in any wording anywhere in the 1395-line blob. The list really was false in both
  directions, and my independently derived discrepancy (`changed but omitted = §1, §2.2, §3.2, §4.1`;
  `declared but unchanged = §4.2, §8.7`) reproduces the prior certification exactly.
- **The change-history sentence in row 16 is true and self-consistent** with the frozen document.
- **The r5 touched-section set is exactly the eleven sections the freeze commit claims**, independently
  derived by two methods, with no section added, removed, split or merged (71 headings in both
  revisions).
- **All twelve §3.3 echoes and §13.1's 33 − 11 + 7 = 29 arithmetic are exactly re-derived**, with both
  enumerated delta sets matching mechanically; **§17's eight-table directory is exact**.
- **Reference closure holds** (no dangling own-document `§`, no undefined `TABLE-*`, `P<n>`, or live
  `S<n>`; `V-24` is historical only).
- **No false `PASS`, no false certification claim, no false `MEASURED`, no false `Exists today` cell.**
- **Hygiene is clean** (placeholders, local paths, the `→` token, the seven prohibited sentences).
- **The stale-phrase sweep is clean**: the only occurrences of "one-shot" / "first-consuming-generation" /
  "digest of any other generation's `S10`" are §10.4's explicit negations.

## 13. Verdict rationale

`CV3_BLOCKED`. The three blockers are **not** claims that the MB-C1 deletion was wrong — it was right
and is independently confirmed. They are three residual universal prose claims (two of them inside the
touched r5 surface) that the frozen text's own instruments (`V-10`; row 16's own normalization claim;
`P20`/§9.5/gate row 16) falsify: the §3.3 Sub-stages authority citation, the `TABLE-STAGES` denotation
conflict, and the `P20`/§9.5/gate-row-16 domain universal versus §9.5's Exemption. Each is textual and
localized; none requires a new architecture, node, stage, predicate, code, gate row or check.

---

## 14. Handoff envelope

```
LANE_ID / STATUS / BRANCH / BASE_SHA / HEAD_SHA / MEMO_PATH / MEMO_COMMIT
  CV3-record-honesty-change-history
  STATUS=REVIEW_ONLY_COMPLETE
  BRANCH=agent/run-20260920-gate0-recovery-evidence-dag-spec-revision5/CV3-record-honesty-change-history
  BASE_SHA=4addd9c26fa98a7fbb544a44d541967c084a3b42
  HEAD_SHA=<the memo commit; its parent is 4addd9c2…>
  MEMO_PATH=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision5/lanes/CV3-record-honesty-change-history.md
  MEMO_COMMIT=<the memo commit; reported in the lane handoff to the parent>
  # A commit cannot carry its own SHA, so HEAD_SHA/MEMO_COMMIT are not restated as literals in this
  # memo; they are reported in the lane handoff envelope. Nothing was pushed.
SPEC_FREEZE_COMMIT_VERIFIED=YES (4addd9c26fa98a7fbb544a44d541967c084a3b42)
SPEC_BLOB_VERIFIED=YES (c35416c9d6b67418a18cfd504d3307f998dabd74)
SPEC_SHA256_VERIFIED=YES (ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92)
SPEC_LINES_VERIFIED=YES (1395)
VERDICT = CV3_BLOCKED
EXHAUSTIVE_CHANGED_SECTION_LIST_PRESENT = NO
S1_1_ROW16_FULL_TEXT = "| **16** | **Revision 4 only.** Derived counts, cross-references and coverage claims were duplicated manually in prose, so a correction could close a table while a stale echo of it survived | **Normalization.** Every derived fact now has exactly one authoritative home; load-bearing tables carry stable semantic identifiers (`TABLE-NODES`…`TABLE-VERIFICATION-CHECKS`, §17), and the §3.3 echo table's authority cells now cite the stable identifier, as do the references this revision corrected or introduced (section numbers remain beside them as navigational prose, which is permitted because they are not authority); a value derivable from a table is not restated in prose without a named re-deriving check (§3.3); the `MB-A`…`MB-H` residuals of the revision-3 certification are closed, and this revision maintains **no** changed-section list at all: the exact file/section change history is Git history, read from the commit range itself, and is deliberately **not** restated normatively here |"
S1_1_FALSE_HISTORY_CLAIM = NONE (the change-history sentence is true of the frozen blob; the false assertion in row 16 is structural, not historical: "the §3.3 echo table's authority cells now cite the stable identifier", line 64)
S1_1_SELF_CONSISTENT = YES
REV4_CHANGED_SET_DERIVED = §1, §1.1, §2.2, §3.1, §3.2, §3.3, §4.1, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6, §9.3, §11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17 (+ the title/revision-identity preamble block)
REV4_CHANGED_BUT_OMITTED = §1, §2.2, §3.2, §4.1
REV4_DECLARED_BUT_UNCHANGED = §4.2, §8.7
REV5_TOUCHED_SECTIONS_DERIVED = §1.1, §3.1, §4.2, §5.2, §8.7, §9.4, §9.5, §10.4, §12.5, §13.1, §14.2
STALE_COUNT_OR_REFERENCE = line 64 (§1.1 row 16 "authority cells now cite the stable identifier") vs line 224 (§3.3 Sub-stages authority cites no stable identifier); lines 252 vs 1366 (`TABLE-STAGES` denotation conflict); line 1189 (§14.2 row 16 "every value outside MEASUREMENT_ONLY_DIGEST_KEYS resolves as a retained object") vs lines 773-775 (§9.5 Exemption). No stale numeric literal found.
SURVIVING_STALE_PHRASES = NONE ("one-shot" line 861, "first-consuming-generation" line 860, "digest of any other generation's S10" line 861 occur only inside §10.4's explicit negations; "consuming generation", "digest of the consuming generation's S10" and "every digest resolves" occur nowhere)
FALSE_PASS_CLAIMS = NONE for PASS/certification/executed-check claims. MATERIAL FLAG: line 416 ("none is described as enforced anywhere in this document") is contradicted by enforcement attributions to MACHINE_REQUIRES_TIER1 predicates P16 (lines 695, 696), P25 (line 948) and P13 (line 981), against §5.1 line 369 and V-10 line 1273.
DANGLING_REFERENCES = NONE (V-24 at line 61 is a revision-2 historical instrument identifier, replaced per §16.2, not a live dangling reference; §6.3/§11.5/§15.3/§28 are external-authority references and are qualified as such)
HYGIENE = CLEAN
SPEC_MODIFIED = NO
BLOCKERS = CV3-F1 (row 16 stable-identifier universal falsified by §3.3 line 224); CV3-F1b (`TABLE-STAGES` denotation conflict, §4.1 line 252 vs §17 line 1366); CV3-F3 (P20 line 404 / §9.5 line 722 / §14.2 row 16 line 1189 universals vs §9.5 Exemption lines 773-775 for the P17-recorded design-record blob digest)
```
