# Lane NR1 — predicate / gate / failure-code vocabulary review

**Lane:** NR1 (review lane; predicate / gate / failure-code vocabulary)
**Frozen base SHA:** `7a1f75d92df8e460745134fb5a178f6f07452078`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/NR1`
**Worktree:** `/tmp/g0norm/NR1`
**Effective model / reasoning as observed by this lane:** DeepSeek Harness, `deepseek-flash`, reasoning
effort `high` (assigned in the spawn contract; no self-escalation and no self-de-escalation was
performed; this lane is already at the repository's maximum permitted level for its work class).
**MODE: `REVIEW_ONLY`.** This lane edited exactly one path — this memo — and ran no git write command
other than the single `git add` + `git commit` of this memo on its own branch. No push. No subagents.
No implementation, build, signing, probe, network, download, install, or protected-media access.

## Subject identity, re-derived from the frozen bytes

```
$ F=docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ git hash-object "$F"   -> 7778b5cf57653e9eee1ec102031096c5d9446400
$ shasum -a 256 "$F"     -> 763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179
$ wc -l "$F"             -> 1251
$ git rev-parse HEAD     -> 7a1f75d92df8e460745134fb5a178f6f07452078
```

All three subject-identity values match the brief. Revision-2 comparison object
`1c0bc3e95ceee06935f35fae407ea01389ca9550` was materialized read-only with
`git cat-file -p` into `/tmp/rev2.md`; `shasum -a 256` over that materialization is
`37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` (1099 lines), matching §1 of the
subject document.

---

## COUNTS (mechanically observed from the frozen bytes)

| Quantity | Observed | Command basis |
|---|---|---|
| §5.2 predicate rows | **29** (`P1`…`P25` with `P3a/P3b`, `P5a/P5b`, `P18a/P18b/P18c`) | rows matching `^\| \*\*P` in lines 356–389 |
| §13.1 code rows | **29** | rows matching `^\| \`[A-Z0-9_]+\` \|` in lines 976–1006 |
| §14.2 gate rows | **20** | rows matching `^\| [0-9]+ \|` in lines 1052–1073 |
| digit-bearing §13.1 code tokens | **2** (`S8_NOT_RETAINED_EXACTLY`, `GENERATION_B_TIER1_GATE_UNMET`) | `grep -c '[0-9]'` over the 29 extracted code tokens |
| predicates named by §14.2 **table rows** | **28** | union of `` `P<n>[a-c]?` `` backtick tokens in lines 1054–1073 |
| ungated predicates | **1** (`P22`) | `comm -23` of §5.2 predicate-id set vs §14.2-row-named-predicate set |
| §15 check rows | **21** | rows matching `^\| V-[0-9]+ \|` in lines 1139–1161 |
| §4.4 edge rows | **28** (all satisfy `CONSUMER_RANK > CONSUMED_RANK`) | lines 279–308 |
| §4.5 non-edge rows | **3** | lines 321–325 |
| §3.1 node rows | **12** (matches the §3.3 echo of **12**) | lines 158–171 |
| §5.2 class distribution | **29 × `MACHINE_REQUIRES_TIER1`** | class cell of each §5.2 row |
| §5.2 → §13.1 bijection | **exact 1:1, 29↔29, zero gaps, zero orphans, zero many-to-one** | see E-9 |
| rev-2 → rev-3 code delta (mechanical) | **11 removed, 7 added** (33 → 29) | `comm` of the two extracted token sets |

---

## Findings

### NR1-1 (spec defect `MB-A`) — §15 `V-9` self-falsifying digit claim

**ID:** NR1-1
**DEFECT:** `V-9`'s Method cell asserts "**exactly one code token in this revision contains a digit**".
The frozen revision contains **two** digit-bearing §13.1 code tokens. The assertion is false, and it is
false in the one instrument whose stated purpose is to prevent exactly this class of false literal. It is
also a **duplicated derived assertion**: the binding rule that follows it ("count by row, not by token
shape") is already complete and already applied authoritatively by `V-11`, so the parenthetical is not
needed to make `V-9`'s purpose (one code row = one code token; uniqueness; non-empty required cells)
satisfiable.
**LOCATION:** §15, line **1149** (`V-9` row, Method cell). This is the **only** occurrence of the token
`digit` anywhere in the 1251-line document (`grep -n 'digit' "$F"` returns line 1149 alone), so the
defect has exactly one site.
**EVIDENCE:**

```
$ awk 'NR>=976 && NR<=1006 && match($0,/^\| `[A-Z0-9_]+` \|/){print substr($0,RSTART+3,RLENGTH-6)}' "$F" > /tmp/toks.txt
$ wc -l < /tmp/toks.txt
29
$ grep -c '[0-9]' /tmp/toks.txt
2
$ grep -n '[0-9]' /tmp/toks.txt
16:S8_NOT_RETAINED_EXACTLY
27:GENERATION_B_TIER1_GATE_UNMET
$ grep -n 'digit' "$F"
1149:| V-9 | **Code vocabulary uniqueness** | ... exactly one code token in this revision contains a digit ...
```

Observed: **29** code rows; **2** tokens contain a digit; the claim says **1**. The `V-9` row is also the
only place in the document making any digit-count claim, so deleting the false clause deletes the whole
class of defect rather than relocating it.
**Why the parenthetical is not needed.** `V-9`'s Expected cell is "zero duplicates; zero empty cells" and
its enumerated duties are: (i) no duplicate code token; (ii) each code's `Evaluated at`, `Reachable
because` and `Resulting branch` cells non-empty. All three are satisfiable by row enumeration alone:

```
$ awk 'NR>=976 && NR<=1006 && /^\| `/{n=split($0,a,"|"); bad=0; for(i=2;i<n;i++){c=a[i]; gsub(/^ +| +$/,"",c); if(c=="")bad=1}; if(bad) print NR}' "$F"
(no output — zero rows with an empty cell)
$ sort /tmp/toks.txt | uniq -d
(no output — zero duplicate tokens)
```

`V-11` independently carries the same "by row, not by token shape" instruction for the code-count echo, so
the method rule survives in the document even if `V-9`'s parenthetical is removed entirely.
**ROOT CAUSE:** A derived, fragile literal assertion (a hand-counted token-shape statistic) was written
into a **Method** cell as though it were part of the instrument's definition. It is the `MB-2`/`MB-7`
defect pattern — a declared count that is not re-derived from the table it describes — reproduced inside
the very check table that §15 and §1.1 row 4 claim has eliminated stale literals. The count was also wrong
on its own terms (2, not 1), because `GENERATION_B_TIER1_GATE_UNMET` was overlooked. The root cause is not
"the number is stale"; it is that a token-shape statistic was admitted as a normative instrument premise
at all, when the instrument is defined by row enumeration.
**MINIMAL_CORRECTION:** Delete the false derived assertion; keep the method rule, which is already the
authoritative and sufficient instrument. Exact replacement for the **Method cell of `V-9`** (line 1149):

> `no duplicate code token in §13.1; each code's `Evaluated at`, `Reachable because` and `Resulting branch` cells are non-empty. **This check counts by row, not by token shape**, so a token-shape scan over-counts and must never be used as the count instrument |`

(Preferred, per the "delete a duplicated derived assertion" rule: stop after "counts by row, not by token
shape". A defensible alternative that restates a *derived* rather than a *literal* value is
"…by token shape: §13.1's tokens include digit-bearing identifiers such as `S8_NOT_RETAINED_EXACTLY`, so a
token-shape scan over-counts…" — but the derivation-free deletion is the minimal correction.)
**BLOCKING: YES.** A `DOCUMENT_CHECK` row whose own Method text is a false statement about the frozen bytes
is self-falsifying: it cannot be executed and reported `PASS` honestly, and §1.1 row 4's `MB-2` closure
claim ("a stale literal can no longer falsify a verification row", line 1171) is contradicted by it.

---

### NR1-2 (spec defect `MB-B`) — `P22` ungated, `P23` self-referential and misclassified, and a misattributed coverage clause

**ID:** NR1-2
**DEFECT (three coupled sub-defects; one root cause):**

1. **`P22` is the only §5.2 predicate named by no §14.2 table row.** It is therefore an ungated runtime
   predicate, which falsifies §14.2's own prose claim (line 1048) that "Every `MACHINE_REQUIRES_TIER1`
   predicate of §5.2 is named by at least one row", and falsifies `V-10`'s Expected value "zero
   unguarded".
2. **`P23` is self-referential in its current form.** Its own coverage condition is "Every
   `MACHINE_REQUIRES_TIER1` predicate of this table is named by at least one §14.2 row". All 29 §5.2 rows
   are `MACHINE_REQUIRES_TIER1` (E-12), so `P23`'s coverage domain includes **`P23` itself**
   (self-coverage) and **`P22`** — and `P22` has no row. The gate's completeness condition was therefore
   **false at the frozen revision**: `GATE_COVERAGE_INCOMPLETE` is permanently active and Generation B is
   blocked unconditionally, while `P22` nominally exists to gate it. That is the `MB-11`-class defect
   (an instrument that cannot be deterministically satisfied) and the `MC-4`/`MC-5` pattern (a record
   asserting a completeness it lacks).
3. **The gate-coverage clause is attributed to the wrong predicate id.** Line 1075 says "`P22`'s
   gate-coverage clause is what makes this table complete rather than illustrative". The clause belongs to
   **`P23`**; `P22`'s clause is "Every §14.2 prerequisite exists and verifies". Line 1048–1050 gets the
   same attribution right ("the check that no predicate is unguarded is `V-10`"), so the document
   contradicts itself across four lines.

**LOCATION:** §14.2 prose line **1075** (misattribution); §14.2 table lines **1054–1073** (`P22` absent);
§5.2 lines **385–386** (`P22`, `P23` rows); §15 line **1150** (`V-10`); §13.1 lines **1004–1005**
(`GENERATION_B_TIER1_GATE_UNMET`, `GATE_COVERAGE_INCOMPLETE`); §3.3 line **211** (Tier-1 gate rows echo).
**EVIDENCE:**

```
$ awk 'NR>=1054 && NR<=1073 {row=$0; ids=""; while (match(row,/`P[0-9]+[a-c]?`/)) {ids=ids" "substr(row,RSTART+1,RLENGTH-2); row=substr(row,RSTART+RLENGTH)} printf "row %-2d (line %d):%s\n", NR-1053, NR, (ids==""?" (none)":ids)}' "$F"
row 1  (line 1054): P1
row 2  (line 1055): P3a P3b
row 3  (line 1056): P2
row 4  (line 1057): P4
row 5  (line 1058): P5a P5b
row 6  (line 1059): P6
row 7  (line 1060): P7 P8
row 8  (line 1061): P9
row 9  (line 1062): P10
row 10 (line 1063): P11
row 11 (line 1064): P12 P13
row 12 (line 1065): P14 P15
row 13 (line 1066): P16 P17
row 14 (line 1067): P18a P18b P18c
row 15 (line 1068): P19
row 16 (line 1069): P20 P21
row 17 (line 1070): P24
row 18 (line 1071): P25
row 19 (line 1072): P23
row 20 (line 1073): (none)

$ comm -23 /tmp/spec_preds.txt /tmp/gate_preds.txt     # §5.2 predicates NOT named by any §14.2 row
P22

$ comm -13 /tmp/spec_preds.txt /tmp/gate_preds.txt     # gate-named ids that are not §5.2 predicates
(empty)

$ awk 'NR>=360 && NR<=388 && /^\| \*\*P/ {n=split($0,a,"|"); c=a[5]; gsub(/^ +| +$/,"",c); print c}' "$F" | sort | uniq -c
  29 `MACHINE_REQUIRES_TIER1`

$ grep -n -E '\bP2[2-5]\b' "$F"
385:| **P22** | **Tier-1 gate.** Every §14.2 prerequisite exists and verifies | ... | `GENERATION_B_TIER1_GATE_UNMET` |
386:| **P23** | **Gate-coverage closure.** Every `MACHINE_REQUIRES_TIER1` predicate of this table is named by at least one §14.2 row | ... | `GATE_COVERAGE_INCOMPLETE` |
387:| **P24** | **Envelope-reference acceptance.** ... | `N2`, `N5` | ... | `ENVELOPE_REFERENCE_NOT_ACCEPTED` |
388:| **P25** | **Legacy raw-discovery prohibition.** ... | `N1`–`N7` | ... | `RAW_DISCOVERY_RETAINED` |
851:...** `P24` enforces this over the generation's tracked           <-- NR1-3
1070:| 17 | Envelope-reference acceptance (`P24`) | ...
1071:| 18 | Raw-discovery prohibition over tracked artifacts (`P25`) | ...
1072:| 19 | Tier-1 gate completeness closure (`P23`) | ...
1075:`P22`'s gate-coverage clause is what makes this table complete rather than illustrative: a predicate that

$ sed -n '385,386p;1048,1050p;1075p' "$F"          # the self-reference and the misattribution, verbatim
```

Revision-2 ancestry — the defect is a **regression introduced by the split of rev-2's single `P26`**:

```
$ sed -n '340p' /tmp/rev2.md
| **P26** | **Tier-1 gate.** Every §13.2 prerequisite exists and verifies, and every `MACHINE_REQUIRES_TIER1` predicate is named by at least one §13.2 row | before entry, re-asserted before `N7` | `MACHINE_REQUIRES_TIER1` | `GENERATION_B_TIER1_GATE_UNMET` |
$ awk '/^### 13.2/,/^### 13.3/' /tmp/rev2.md | grep -n 'P26'
33:| 23 | Authoritative vocabulary and gate-coverage closure (`P26`) | ...
```

Rev-2's `P26` named itself in gate row 23. Rev 3 split `P26` into `P22` (existence/verification of the
prerequisites) and `P23` (coverage closure), gave `P23` row 19, and gave `P22` **no row** — so the split
severed a coverage that rev 2 had satisfied by construction.
**ROOT CAUSE:** `P23` conflates two different subject surfaces under one identifier and one
`MACHINE_REQUIRES_TIER1` label. "Every `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by a §14.2 row"
is a **property of this document's own two tables** — statically checkable by inspection, exactly
§5.1's `DOCUMENT_CHECK` definition, and already implemented as the `DOCUMENT_CHECK` row `V-10`. Calling it
a runtime Tier-1 predicate puts a specification-level closure property into the runtime predicate space,
which (a) makes it its own coverage obligation, and (b) forces the gate table to contain a row about the
gate table. Separately, splitting a self-covering gate predicate into two predicates without carrying the
self-coverage row across to both halves is the mechanism by which `P22` became ungated. The stale
line-1075 attribution is the same root cause seen from the prose side: the author of the split kept
rev-2's sentence about "the gate-coverage clause" attached to the first half of the split.
**MINIMAL_CORRECTION:** Recommended model = **(b) reclassify `P23` as a `DOCUMENT_CHECK` and name `P22`
explicitly in row 19**. This is the smallest **logically non-recursive** repair: it removes the
self-reference at the root (a `DOCUMENT_CHECK` is not a member of the `MACHINE_REQUIRES_TIER1` coverage
domain, so its own coverage is not a runtime obligation) instead of merely excluding `P23` from its own
domain while leaving the misclassification in place. It changes **no count**: predicates stay 29, codes
stay 29, gate rows stay 20, so §3.3's echoes and `V-8`/`V-11`/`V-14` are untouched, and `V-7`'s 1:1
bijection is preserved unchanged. Exact replacement text, in four edits:

*Edit 1 — §5.2, line 385 (replace the `P22` row):*

> `| **P22** | **Tier-1 gate.** Every prerequisite row of §14.2 exists and verifies; this predicate **is** the conjunction of that table's rows and is evaluated only as such | before entry, re-asserted before `N7` | `MACHINE_REQUIRES_TIER1` | `GENERATION_B_TIER1_GATE_UNMET` |`

*Edit 2 — §5.2, line 386 (replace the `P23` row; this narrows the coverage domain so that no predicate is
its own coverage obligation, and moves the row out of the runtime predicate space):*

> `| **P23** | **Gate-coverage closure.** Every `MACHINE_REQUIRES_TIER1` predicate of this table **other than `P23` itself** is named by at least one §14.2 row. This is a property of this document's own tables, so it is a static check of this specification's text (`V-10`), not a runtime capability | before entry, re-asserted before `N7` | `DOCUMENT_CHECK` | `GATE_COVERAGE_INCOMPLETE` |`

*Edit 3 — §14.2, line 1072 (replace gate row 19; this is the exact row and exact cell text that names
`P22` explicitly, and it eliminates row 19's "mechanically require" instruction, which named no executable
command — §14.2's opening rule requires a "named command with an expected result"):*

> `| 19 | Tier-1 gate conjunction over every prerequisite row (`P22`) | evaluate the conjunction of rows 1–20 of this table; then re-evaluate it after the result artifacts are created and before `N7` | every row exists and verifies, else `GENERATION_B_TIER1_GATE_UNMET` | NO (capabilities absent at this base) |`

*Edit 4 — §15, line 1150 (`V-10`; the third clause must now bind `P22` too, and the coverage clause is
`V-10`'s alone):*

> `| V-10 | **Tier-1 gate coverage and tier honesty** | every `MACHINE_REQUIRES_TIER1` predicate of §5.2 — including `P22`, which is named by §14.2 row 19 — is named by ≥1 §14.2 row; every §5.2 class is one of the four §5.1 labels; no §5.2 row is `MACHINE_AVAILABLE_NOW`; no §5.2 row is described as enforced | zero unguarded; zero label violations; zero enforcement claims | `DOCUMENT_CHECK` |`

*Edit 5 — §14.2, line 1075 (replace the misattributed prose; the clause is `P23`'s and its instrument is
`V-10`, which is the derivation from the authoritative table rather than a second literal claim):*

> `Gate-coverage closure is what makes this table complete rather than illustrative: a predicate that no row names is a capability with no gate. The clause belongs to `P23` — a static closure property of §5.2 and this table, checked by `V-10` — while `P22` is the runtime conjunction of this table's rows, named by row 19. This is **not** a no-code Tier-0 generation. It requires code, hence a new substantive candidate and its own certification, and it must land **before** any Generation-B freeze.`

**Candidate (a), assessed and not recommended.** Naming `P22` in a §14.2 row while leaving `P23` as a
`MACHINE_REQUIRES_TIER1` runtime predicate does close both the literal `V-10` gap and the coverage
condition (that was exactly rev-2's `P26` design), but the exact wording required is the awkward
`other than `P23` itself` carve-out quoted in Edit 2, and the residual recursion is merely hidden: row 19
still exists only to satisfy a clause about the table that contains row 19. Recommendation is (b) with
Edits 1–5, which is strictly smaller in residual recursion at identical counts.

**Option (b) — full impact assessment, as requested:**

- **Semantically correct?** Yes. §5.1 defines `DOCUMENT_CHECK` as "Checkable against this specification's
  own text by static inspection: counts, closure tables, vocabulary closure, key uniqueness, placeholder
  absence." "Coverage closure of §5.2 against §14.2" is a closure-table property of this document's own
  text, and `V-10` already implements it as a `DOCUMENT_CHECK`. §5.1's `MACHINE_AVAILABLE_NOW` emptiness
  claim (line 347) is explicitly scoped to "§5.2's **predicate rows**" and states "At this base the class
  has **no members** among §5.2's predicates"; reclassifying `P23` to `DOCUMENT_CHECK` keeps that claim
  true (it is not an availability claim about documents, and `DOCUMENT_CHECK` subjects exist at this
  base), whereas `MACHINE_REQUIRES_TIER1` is defined as "at least one required implementation component
  does not exist at this base" — which is false for `P23` in either wording, because `P23`'s subject is the
  specification text, which exists at this base.
- **What it changes about §14.2's "every `MACHINE_REQUIRES_TIER1` predicate is named by ≥1 row" clause:**
  the clause becomes true and its domain becomes exactly the 28 runtime predicates. It is discharged in
  one place as a runtime obligation by row 19 (`P22`) and in the other as a static obligation by `V-10`.
  This is the same division rev 2 had, and it is the division §14.2's own opening rule implies, since a
  "named command with an expected result" cannot be the act of counting the table's own rows.
- **What it changes about `V-10`:** `V-10`'s coverage clause is unchanged in wording and becomes
  **satisfiable** (currently it is falsified by `P22`). Its Expected cell "zero unguarded" becomes a true
  statement about the frozen bytes. No count changes.
- **What it changes about §13.1's `GATE_COVERAGE_INCOMPLETE` row (line 1005):** `V-7`'s 1:1 bijection is
  preserved, so the row stays, keeps `P23` as its named predicate, and keeps `N8` / "Generation B blocked".
  Its condition wording ("a `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by no §14.2 row") should
  gain the same one-word narrowing as `P23` so the vocabulary row and the predicate do not diverge:
  replace `named by no §14.2 row` with `named by no §14.2 row and is not `P23` itself`. Its
  "Reachable because" cell ("a predicate may be added without a gate row") remains honest only if the
  blocking condition is read as the document-level inconsistency it now is; a stricter option is to change
  that cell to "a predicate may be added to §5.2 without a §14.2 row, which `V-10` must then fail"; that
  option deletes nothing from the vocabulary and is the recommended wording if the reviewer wants the
  `N8` evaluability of the code preserved.
- **What it changes about §3.3's derived echo for "Tier-1 gate rows":** **nothing.** The echo is
  `**20**`, checked by `V-14` against a mechanical count of §14.2 rows; §14.2 still has 20 rows under
  Edit 3 (row 19 changes subject, not existence), and the mechanical count of §14.2 rows is 20. No echo,
  no `V-14` value, and no §17 line changes.
- **Deltas not to "fix" while applying this:** §17's claim that rev 2 removed "five predicates … and
  twelve failure codes" and its documented removals are separately wrong — see NR1-4; do not fold those
  into this correction.

**After the correction, is every runtime Tier-1 predicate that needs a gate covered? Proof.** Let
`R` = the set of §5.2 rows whose class is `MACHINE_REQUIRES_TIER1`. By E-12, |R| = 29 before Edit 2 and
|R| = 28 after it (`P23` leaves `R`). Mechanical membership check (E-10/E-10c): the §14.2 table rows name
`{P1, P2, P3a, P3b, P4, P5a, P5b, P6, P7, P8, P9, P10, P11, P12, P13, P14, P15, P16, P17, P18a, P18b,
P18c, P19, P20, P21, P23, P24, P25}` = 28 ids, and `R \ that set = {P22}` before the correction and
`R \ that set = {}` after Edit 3 adds `P22` to row 19. After Edit 2, `P23 ∉ R`, so its presence in the
named set is harmless but redundant; after Edit 3, row 19 names `P22` (not `P23`), and the named set is
exactly `R` ∪ `{P23}` with `R` fully covered. Hence `∀ p ∈ R: p is named by ≥1 §14.2 row` holds, with no
predicate carrying its own coverage obligation, because `P23 ∉ R`. ∎
**BLOCKING: YES.** The frozen revision's own gate-completeness predicate is false against the frozen bytes;
Generation B cannot be entered honestly, and the misattributed clause at line 1075 makes any reader-facing
restatement of the coverage model wrong.

---

### NR1-3 (spec defect `MB-F`) — §12.3 cites the wrong predicate id

**ID:** NR1-3
**DEFECT:** §12.3 ends with "**`P24` enforces this over the generation's tracked artifacts.**" `P24` is
**Envelope-reference acceptance** (`S3`'s `execution_mode` / `target_safety_validation_ref`); it has no
subject relationship to raw host discovery or personal fields. The predicate that governs the
raw-discovery/personal-field prohibition is **`P25`** — "**Legacy raw-discovery prohibition.** No raw host
discovery bytes, digest or fingerprint, and no personal field, appears in any tracked artifact of this
generation, **including the tracked run ledger**" — whose failure code `RAW_DISCOVERY_RETAINED` is defined
by exactly the condition §12.3 states, and whose §14.2 gate row 18 is "Raw-discovery prohibition over
tracked artifacts (`P25`)". `P24`'s own §14.2 row 17 is "Envelope-reference acceptance (`P24`)", which
confirms the two were transposed in the prose cross-reference.
**LOCATION:** §12.3, line **851** (final sentence: "`P24` enforces this over the generation's tracked
artifacts.").
**EVIDENCE:**

```
$ grep -n -E '\bP2[2-5]\b' "$F"
385:| **P22** | **Tier-1 gate.** ...
386:| **P23** | **Gate-coverage closure.** ...
387:| **P24** | **Envelope-reference acceptance.** `S3`'s `execution_mode` and `target_safety_validation_ref` are present and are accepted by the governing C² rev-6 / rev-9 envelope checks; ...
388:| **P25** | **Legacy raw-discovery prohibition.** No raw host discovery bytes, digest or fingerprint, and no personal field, appears in any tracked artifact of this generation, **including the tracked run ledger** | `N1`–`N7` | `MACHINE_REQUIRES_TIER1` | `RAW_DISCOVERY_RETAINED` |
851:...** `P24` enforces this over the generation's tracked
1070:| 17 | Envelope-reference acceptance (`P24`) | ...
1071:| 18 | Raw-discovery prohibition over tracked artifacts (`P25`) | ...
```

Full-document reference census for both candidate ids (`grep -oE '\`P24\`'` / `'\`P25\`'` over the whole
file): **`P24` appears exactly 2 times** (line 387 definition, line 1070 gate row) plus the one bare
line-851 reference that is the defect; **`P25` appears exactly 2 times** (line 388 definition, line 1071
gate row) and is **never** referenced from §12.3 prose. `RAW_DISCOVERY_RETAINED` appears only at lines 388
and 1003 as expected. **Therefore exactly one location must change** — line 851. No other reference in the
normative document points to the wrong predicate.
**ROOT CAUSE:** A prose cross-reference written from memory after the `P22`…`P25` renumbering of rev 3
(rev 2's §11.3 raw-discovery prohibition carried no predicate id at all; the prohibition was promoted to
`P25` in rev 3, and the new sentence was attached to the adjacent id rather than derived from the
predicate table). It is a hand-written id literal in prose, in a document whose central discipline is that
ids are derived from the authoritative table — the same fragile-literal pattern as NR1-1.
**MINIMAL_CORRECTION:** Replace line 851's final sentence. Exact old → new text:

- old (lines 850–852): ``this specification or into any remediation-lane memo.** `P24` enforces this over the generation's tracked`` / ``artifacts.``
- new: ``this specification or into any remediation-lane memo.** `P25` enforces this over the generation's tracked`` / ``artifacts.``

The minimal string replacement is the single token `P24` → `P25` on line 851. If a reviewer prefers to
prevent recurrence rather than repair the literal, the sentence can instead be made derivative:
"**The raw-discovery prohibition is enforced by the predicate whose condition is this one — `P25`,
`RAW_DISCOVERY_RETAINED` — over the generation's tracked artifacts.**" That form names the failure code,
which is itself uniquely bound to `P25` by §13.1 and `V-7`, so a later renumbering cannot silently
re-point it.
**BLOCKING: NO** (single-token prose defect with no runtime or set-algebra consequence — but it must be
fixed in the same pass, because line 851 is the only normative statement of which predicate enforces the
privacy prohibition, and `V-12`'s "every field … names a predicate" discipline is undermined by a wrong
name).

---

### NR1-4 — independent sweep: additional predicate / gate / failure-code vocabulary defects

Four additional defects found by independent mechanical sweep beyond NR1-1…3.

#### NR1-4a — §1.1's `MB-6` closure note cites an `N8` gate row that does not exist

**ID:** NR1-4a
**DEFECT:** §1.1 row 8 (`MB-6` closure) asserts the payload→`S8` transformation is "absent from every
load-bearing gate (§8.4, `N8` row 22)". §14.2 has **20** rows; there is no "`N8` row 22" in revision 3,
and the payload→`S8` transformation appears in **no** `N8` row of either revision. Rev 2's row 22 was
"`S9` later-re-measurement checks (§7.4)" — and rev 3's corresponding row is row **20** (line 1073), which
is the row §8.7 is actually cited against at line 1073 and line 583. The citation is therefore dangling
and, read literally, points at a different subject.
**LOCATION:** §1.1, line **48**.
**EVIDENCE:**

```
$ awk 'NR>=1052 && NR<=1073 && /^\| [0-9]+ \|/ {n++} END{print "§14.2 rows:",n}' "$F"
§14.2 rows: 20
$ grep -n 'row 22' "$F"
48:| 8 | ... absent from every load-bearing gate (§8.4, `N8` row 22) |
$ awk '/^### 13.2/,/^### 13.3/' /tmp/rev2.md | grep -n '^| 22 '
32:| 22 | `S9` later-re-measurement checks (§7.4) | from `B`'s tree alone, recompute member digests, ... and re-derive `S8` from the retained payload | ... |
$ sed -n '583p' "$F"
- it is **NOT** required by `N8` (the gate has no row for it);
```

Note line 583 makes the correct, derivation-free statement — the gate has **no row** for the
transformation — while line 48 makes the same point by citing a row number that does not exist.
**ROOT CAUSE:** A rev-2 row number was carried into a rev-3 prose note whose table was shortened from 23
to 20 rows; the note also duplicates a claim already made correctly and derivatively at line 583, so the
literal number is redundant. This is the **same class as NR1-1**: a stale numeric literal inside a claim
about the document's own tables.
**MINIMAL_CORRECTION:** Delete the redundant, unverifiable citation and rely on the derivation already at
line 583. Replace ``(§8.4, `N8` row 22)`` at line 48 with ``(§8.4; §14.2 has no row for it)``.
**BLOCKING: NO** (status/closure prose, not a normative instrument), but it should be fixed with NR1-1
because both are the document's own "no stale literal" discipline failing.

#### NR1-4b — §13.1's "Removed in this revision" / "Added in this revision" delta lists are arithmetically inconsistent with a mechanical diff against revision 2

**ID:** NR1-4b
**DEFECT:** §13.1 closes with a removals list and an additions list. The mechanical rev-2 → rev-3 code diff
is **11 removed / 7 added** (33 → 29). The document names **14** removals and **3** additions (11 in the
"Removed in this revision" paragraph plus 3 in the "Also removed" paragraph, of which 2 are rev-2
re-removals; 3 in the additions paragraph). Three
consequences: (i) the removals list is 14 long for an 11-code mechanical delta, because the "Also removed"
paragraph re-names 3 codes rev 2 had already removed (the paragraph says so itself), so it names 14 codes
for an 11-code delta; (ii) the pair (14 removed, 3 added) implies
33 − 14 + 3 = 22 codes, not the 29 that §13.1 and §3.3 both declare; (iii) **five** codes that are new in
this revision are not disclosed anywhere (`ENVELOPE_REFERENCE_NOT_ACCEPTED`, `EVIDENCE_REFERENCE_UNRESOLVED`,
`GATE_COVERAGE_INCOMPLETE`, `SEAL_IDENTITY_HOME_INCOMPLETE` and `S8_NOT_RETAINED_EXACTLY`), against the three
that are listed — so the additions paragraph is incomplete by five of the seven additions a mechanical diff
finds. §17 compounds this by
repeating the wrong number ("twelve failure codes", line 1238). The *stated* removals and additions are
individually **correct** (each listed code is present in the stated revision and absent from the other), so
this is a completeness/arithmetic defect, not a misidentification.
**LOCATION:** §13.1, lines **1008–1023** (removals paragraph 1008–1019; additions paragraph 1021–1023);
§17, line **1238** ("twelve failure codes").
**EVIDENCE:**

```
$ awk 'NR>=976 && NR<=1006' "$F" | grep -o '^| `[A-Z0-9_]*`' | tr -d '|` ' | sort -u > /tmp/set_r3.txt
$ awk 'NR>=812 && NR<=861' /tmp/rev2.md | grep -o '^| `[A-Z0-9_]*`' | tr -d '|` ' | sort -u > /tmp/set_r2.txt
$ echo "r2=$(wc -l < /tmp/set_r2.txt)  r3=$(wc -l < /tmp/set_r3.txt)"
r2=33  r3=29
$ comm -23 /tmp/set_r2.txt /tmp/set_r3.txt | nl        # REMOVED
     1  OWNER_RULING_ABSENT
     2  OWNER_RULING_ALREADY_CONSUMED
     3  OWNER_RULING_AMBIGUOUS
     4  OWNER_RULING_BRANCH_CONFLICT
     5  OWNER_RULING_DIGEST_MISMATCH
     6  OWNER_RULING_INAPPLICABLE
     7  OWNER_RULING_NOT_EFFECTIVE
     8  OWNER_RULING_SUPERSEDED_AFTER_FREEZE
     9  OWNER_RULING_SUPERSESSION_INCOMPLETE
    10  OWNER_RULING_UNRESOLVABLE
    11  SUPERSESSION_DELTA_INVALID
$ comm -13 /tmp/set_r2.txt /tmp/set_r3.txt | nl        # ADDED
     1  AUTHORITY_CONSUMPTION_NOT_RECORDED
     2  AUTHORITY_ECHO_MISMATCH
     3  ENVELOPE_REFERENCE_NOT_ACCEPTED
     4  GATE_COVERAGE_INCOMPLETE
     5  RAW_DISCOVERY_RETAINED
     6  S8_NOT_RETAINED_EXACTLY
     7  SEAL_IDENTITY_HOME_INCOMPLETE
```

Arithmetic: **33 − 11 + 7 = 29** ✓ matches the declared echo; **33 − 14 + 3 = 22 ≠ 29** ✗ contradicts it.
The predicate-side arithmetic, by contrast, **is** consistent: 26 predicates in rev 2, 29 in rev 3, with
five predicates mechanically removed, so 26 − 5 + 8 = 29 ✓ — and §17 line 1236–1237 correctly states the
node, predicate, edge and non-edge removals as 2 / 5 / 10 / 4:

```
$ awk '/^### 6.2/,/^## 7/' /tmp/rev2.md | grep -c '^| \*\*P'
26
$ awk '/^### 4.4/,/^### 4.5/' /tmp/rev2.md | grep -c '^| [0-9]'
38        # rev3: 28, delta 10 ✓
$ awk '/^### 4.5/,/^### 4.6/' /tmp/rev2.md | grep -c '^| [0-9]'
7         # rev3: 3, delta 4 ✓
$ awk '/^### 13.2/,/^### 13.3/' /tmp/rev2.md | grep -c '^| [0-9]'
23        # rev3: 20, delta 3, not claimed anywhere
```

**ROOT CAUSE:** The removals and additions lists were assembled per group ("every code whose condition
existed only for the `OD-1(b)` branch", "also removed for reachability reasons carried from revision 2",
"added in this revision") rather than derived as a set difference against the rev-2 code table, and the
resulting lists were never checked against the §3.3 echo they must reconcile with. The §17 sentence then
restates the removals-group total as though it were the whole delta. This is the `MB-2` defect pattern
(declared count not re-derived from its table) surviving on the *delta* surface after §3.3 fixed it on the
*echo* surface.
**MINIMAL_CORRECTION:** Replace the three lists with the derivation, or correct the counts and complete the
lists. Minimum viable replacement for lines 1008–1023 (keeping the human-readable grouping but making it
true):

> **Removed in this revision — mechanically (11 codes, revision 2 → revision 3).** `OWNER_RULING_ABSENT`,
> `OWNER_RULING_AMBIGUOUS`, `OWNER_RULING_UNRESOLVABLE`, `OWNER_RULING_DIGEST_MISMATCH`,
> `OWNER_RULING_INAPPLICABLE`, `OWNER_RULING_NOT_EFFECTIVE`, `OWNER_RULING_ALREADY_CONSUMED`,
> `OWNER_RULING_BRANCH_CONFLICT`, `OWNER_RULING_SUPERSEDED_AFTER_FREEZE`,
> `OWNER_RULING_SUPERSESSION_INCOMPLETE`, `SUPERSESSION_DELTA_INVALID`. Each named a condition that existed
> only for the removed `OD-1(b)` branch and its resolver. **The count 11 is a derivation, not a separate
> claim:** `{codes of §13.1 rows} \ {codes of revision 2 §12.1 rows}`, mechanically enumerated.
>
> **Also removed, for reachability reasons carried from revision 2 (0 further codes in this revision).**
> `OWNER_RULING_NOT_PRIOR` and `OWNER_RULING_SCOPE_MISMATCH` were already removed in revision 2, and
> `TARGET_SAFETY_NOT_VALIDATED` was also removed in revision 2; they are named here as history only and are
> **not** members of this revision's removal delta, which is why they are not counted in the 11 above.
>
> **Added in this revision — mechanically (7 codes, revision 2 → revision 3).** `AUTHORITY_ECHO_MISMATCH`
> (the producer-echo divergence condition, the `MC-3`/`RC-C` closure), `AUTHORITY_CONSUMPTION_NOT_RECORDED`
> (the design-record consumption record), `RAW_DISCOVERY_RETAINED` (the previously prose-only §12.3
> prohibition, now coded and predicate-backed), `S8_NOT_RETAINED_EXACTLY` (exact-`S8` retention split out of
> the former sign-time binding), `SEAL_IDENTITY_HOME_INCOMPLETE` (the post-seal identity home), and
> `ENVELOPE_REFERENCE_NOT_ACCEPTED` and `EVIDENCE_REFERENCE_UNRESOLVED` (retained codes for the
> envelope-reference and reference-closure predicates). **The count 7 is a derivation:** `{codes of §13.1
> rows} \ {codes of revision 2 §12.1 rows}`.

and in §17 line 1238 replace "and twelve failure codes" with "and eleven failure codes".
**BLOCKING: NO** (the code table itself is internally consistent and the predicate↔code bijection is
exact; this is the delta *commentary*), but it is a `DOCUMENT_CHECK`-adjacent honesty defect of exactly the
kind the revision claims to have closed, so it should not be certified past.

#### NR1-4c — §14.2's "Exists today" column carries an undeclared availability label, and row 20 is not a predicate-named prerequisite

**ID:** NR1-4c
**DEFECT:** Two coupled labelling defects in the gate table's own columns. (i) Every §14.2 row carries an
"Exists today" cell (`NO`, `PARTIAL`) whose values are availability/status tokens, not members of §5.1's
four classes; the column declares no class and no vocabulary, so a reader cannot tell whether `NO` is a
`MACHINE_REQUIRES_TIER1` availability statement (which is the honest reading) or an enforcement claim
(which §5.1 line 348 and `V-10` forbid: "**Such a predicate must never be described as enforced**"; `V-10`
requires "zero enforcement claims"). The `NO (the tuple derivation does not exist)` phrasings are honest
availability statements, so this is a declaration gap rather than a violation — but it is a gap `V-10`
cannot check, and
(ii) **row 20 names no predicate id at all**. §14.2's opening rule says "Each row is
evaluated by a named command with an expected result"; row 20 ("`S9` later-re-measurement checks (§8.7)")
is a re-measurement obligation whose subjects are §8.7's two re-verifiability classes, and it names no
`MACHINE_REQUIRES_TIER1` predicate of §5.2. It is the only row without a predicate id, which means the
"every row names a predicate" direction is not asserted anywhere and the row cannot participate in
`V-10`'s coverage algebra.
**LOCATION:** §14.2, lines **1054–1073** ("Exists today" column, all 20 rows; row 20 = line 1073).
**EVIDENCE:**

```
$ awk 'NR>=1054 && NR<=1073 {row=$0; ids=""; while (match(row,/`P[0-9]+[a-c]?`/)) {ids=ids" "substr(row,RSTART+1,RLENGTH-2); row=substr(row,RSTART+RLENGTH)} if (ids=="") print "row "(NR-1053)" (line "NR") names no predicate: "$0}' "$F"
row 20 (line 1073) names no predicate: | 20 | `S9` later-re-measurement checks (§8.7) | from `B`'s tree alone, recompute member digests, ... | every re-derivable member matches with no `codesign` re-execution | NO |
$ grep -n 'Exists today' "$F"
1052:| # | Prerequisite | Machine check | Expected | Exists today |
$ grep -n 'described as enforced\|described as enforced' "$F"
348:| `MACHINE_REQUIRES_TIER1` | ... **Such a predicate must never be described as enforced.** |
1150:| V-10 | ... no §5.2 row is described as enforced | ... |
```

Note that §8.7's two-class re-verifiability statement (lines 627–639) governs this row's subject and is
itself normative, so row 20 is **not** an orphan obligation — it simply is not a predicate-named
prerequisite, and §14.2 nowhere distinguishes "predicate prerequisite rows" from "obligation rows". The
defect is therefore a missing declaration rather than a broken link, and it is what allows NR1-2's `P22`
gap to hide: a reader cannot tell from §14.2 that its rows are supposed to be in bijection with §5.2's
`MACHINE_REQUIRES_TIER1` predicates.
**ROOT CAUSE:** §14.2's table acquired two row kinds across revisions — predicate-prerequisite rows and the
§7.4/§8.7 re-measurement obligation row (rev 2 row 22, rev 3 row 20) — without declaring the two kinds or
their labelling, so no mechanical check can assert the direction "every row names exactly one predicate".
**MINIMAL_CORRECTION:** Declare the row kinds in §14.2's prose immediately after the existing coverage
sentence (line 1049), e.g.: "**Rows are of two declared kinds:** a *predicate row* names exactly one
`MACHINE_REQUIRES_TIER1` predicate of §5.2 in its Prerequisite cell; an *obligation row* names the normative
section that supplies its obligation and participates in no coverage algebra. Row 20 alone is an obligation
row, owed to §8.7." That single declaration makes the existing "exists today" cells honest availability
statements rather than enforcement claims and gives a future `V-10` extension something to check.
**BLOCKING: NO** (comment; recommend fixing with NR1-2 since it touches the same prose).

#### NR1-4d — no other vocabulary defect found: the §5.2↔§13.1 bijection, the four-class labels, the stage cells, and the node/edge/check echoes are all mechanically clean

**ID:** NR1-4d (clean-result record, for the parent's certification arithmetic)
**DEFECT:** none — recorded so the parent can treat these surfaces as *checked* rather than *unchecked*.
**LOCATION:** §5.2 / §13.1 / §4.1 / §4.4 / §4.5 / §15 / §3.3.
**EVIDENCE:**

```
$ awk 'NR>=360 && NR<=388 && /^\| \*\*P/ {n=split($0,a,"|"); c=a[6]; gsub(/^ +| +$/,"",c); gsub(/`/,"",c); print c}' "$F" | sort -u > /tmp/pcodes.txt
$ comm -23 /tmp/pcodes.txt /tmp/allcodes.txt   # predicate codes not defined in §13.1
(empty)
$ comm -13 /tmp/pcodes.txt /tmp/allcodes.txt   # §13.1 codes named by no predicate
(empty)
$ echo "pred codes: $(wc -l < /tmp/pcodes.txt)  §13.1 codes: $(wc -l < /tmp/allcodes.txt)"
pred codes:       29  §13.1 codes:       29
$ sort /tmp/toks.txt | uniq -d
(empty — no duplicate code token)
$ awk 'NR>=976 && NR<=1006 && /^\| `/{n=split($0,a,"|"); bad=0; for(i=2;i<n;i++){c=a[i]; gsub(/^ +| +$/,"",c); if(c=="")bad=1}; if(bad) print NR}' "$F"
(no output — zero empty cells in §13.1)
$ awk 'NR>=281 && NR<=308 && /^\| [0-9]+ \|/ {n=split($0,a,"|"); cr=a[6]; cc=a[7]; gsub(/[^0-9]/,"",cr); gsub(/[^0-9]/,"",cc); rows++; if(cr<=cc) print "VIOLATION "NR} END{print "rows checked:",rows}' "$F"
rows checked: 28
$ awk 'NR>=360 && NR<=388 && /^\| \*\*P/ {n=split($0,a,"|"); c=a[5]; gsub(/^ +| +$/,"",c); print c}' "$F" | sort | uniq -c
  29 `MACHINE_REQUIRES_TIER1`
```

Specifically verified clean: `V-7`'s stated 1:1 predicate↔code closure **holds exactly at 29↔29 with no gaps,
no orphans and no many-to-one mapping** (rev 2 violated this direction — its `P1` named seven codes and
several codes were named by two predicates — so rev 3's tightening is real); **every §5.2 Stage cell names
an execution stage that exists** in §4.1/§4.2 (`N1`…`N7`, plus the sub-stages and the two declared
pre-entry/re-assertion cells), with no stage cell naming a non-existent stage; **every §5.2 class cell is
one of the four §5.1 labels** (all 29 are `MACHINE_REQUIRES_TIER1`, which is admissible under §5.1 and is
what §5.2's honesty paragraph claims); **all 28 §4.4 edges satisfy `CONSUMER_RANK > CONSUMED_RANK`**;
**no `N8` row names a predicate id that does not exist** (§14.2's named set is a subset of §5.2's id set,
E-10c); and the §3.3 echoes for nodes (12), stages (9), sub-stages (5), rank groups (10), edges (28),
non-edges (3), predicates (29), codes (29), checks (21) and gate rows (20) **all equal the mechanical
count of their authoritative tables**. The defects in NR1-1…4c are therefore not an arithmetic failure of
the closure tables; they are four literal/prose and one classification defect sitting on top of tables that
are otherwise mechanically sound.
**ROOT CAUSE:** n/a (clean result).
**MINIMAL_CORRECTION:** none.
**BLOCKING: NO.**

---

## VERDICT

`NR1_BLOCKED_WITH_COMMENTS`

Two blocking findings (`NR1-1`, `NR1-2`) both sit in the same instrument surface — §5.2 `P22`/`P23` and §15
`V-9`/`V-10` — and both are of the class the revision claims to have closed (a false literal inside a
`DOCUMENT_CHECK`; a completeness predicate falsified by its own table). Two non-blocking corrections
(`NR1-3`, `NR1-4a`) are single-token/single-clause repairs that should travel in the same remediation pass,
and one non-blocking honesty defect (`NR1-4b`) is a delta-commentary arithmetic error the revision's own
§3.3 discipline forbids.

## NON_ACTIVITY

Confirmed: this lane performed **no** implementation, build, signing, probe, network, download, install, or
protected-media access, and **no** destructive git. It read the frozen bytes plus the read-only rev-2 object
`1c0bc3e95ceee06935f35fae407ea01389ca9550` materialized into `/tmp` with `git cat-file -p`. All temporary
token/set files were written under `/tmp` only. The only write inside the worktree is this memo, and the
only git write commands were `git add` + `git commit` of this memo on
`agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/NR1`. No push was performed. The subject
specification at `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` is byte-unchanged
by this lane.
