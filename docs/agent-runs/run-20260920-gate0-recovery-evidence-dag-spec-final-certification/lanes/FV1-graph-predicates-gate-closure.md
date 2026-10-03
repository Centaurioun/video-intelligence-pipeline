# FV1 — Independent certification lane: graph / predicates / gate closure

**RUN_ID:** `run-20260920-gate0-recovery-evidence-dag-spec-final-certification`
**LANE_ID:** `FV1-graph-predicates-gate-closure`
**BRANCH:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/FV1-graph-predicates-gate-closure`
**Write mode:** `REVIEW_ONLY` (one file written)
**Allowed write path:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV1-graph-predicates-gate-closure.md`
**Subject (read-only):** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`

`SPEC_MODIFIED=NO`
`REMEDIATION_PERFORMED=NO`

---

## 1. Preflight (observed, before reading the spec)

| Field | Declared | Observed (command / raw output) |
|---|---|---|
| repository_root | — | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/lanes/FV1-graph-predicates-gate-closure` (`git rev-parse --show-toplevel`, `pwd`) |
| worktree_path | `…/lanes/FV1-graph-predicates-gate-closure` | `pwd` → the lane path above; `git worktree list` shows this path on this lane branch only |
| branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/FV1-graph-predicates-gate-closure` | `git rev-parse --abbrev-ref HEAD` → `agent/run-20260920-gate0-recovery-evidence-dag-spec-final-certification/FV1-graph-predicates-gate-closure` |
| base_sha | `b3056550666bb683fb9715d691e2f05c75dc8d49` | `git rev-parse HEAD` → `b3056550666bb683fb9715d691e2f05c75dc8d49` |
| head_sha | `b3056550666bb683fb9715d691e2f05c75dc8d49` | same command → identical |
| write_mode | `REVIEW_ONLY` | honoured; `git status --porcelain` empty before the memo was written |
| allowed_write_paths | the single lane memo | honoured |

**Spec identity, all four checks, from this worktree:**

```
$ git rev-parse b3056550666bb683fb9715d691e2f05c75dc8d49:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
dc5c2a33dec4766c20cdade384066cb6f838a4ba
$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
$ wc -l < docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1328
```

`SPEC_BLOB` ✓ `SPEC_SHA256` ✓ `SPEC_LINES` = 1328 ✓. **Preflight PASS.** Canonical main-worktree paths
(`/Users/yusuf/Repos/video-intelligence-pipeline-gate0`, `…/video-intelligence-pipeline`) were never
operated on.

## 2. Model / reasoning

- **Declared:** `deepseek-flash` / reasoning `high` (from the spawn contract; unchanged by me).
- **Effective:** `NOT_OBSERVED`. No runtime model/reasoning metadata is exposed in this session: the only
  harness variables present are `DSH_HOME`, `DSH_SESSION_ID=0e4532ac-0f91-4afb-ae23-7c39581a4654`,
  `DSH_SHELL`, `DSH_WEB_URL`; no model or reasoning variable exists. I did not self-escalate or
  self-de-escalate. Per `AGENTS.md` §21 this lane cannot assert a VERIFIED EFFECTIVE model; the parent
  must obtain that evidence from runtime metadata, not from this memo.

## 3. Read scope

Whole spec, 1328 lines, read once end-to-end from this worktree, plus mechanical re-extraction of every
table listed below. Exact material additionally read (read-only, at this base):
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md`,
`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md`,
`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md`,
revision-2 spec blob `1c0bc3e9…`, revision-3 spec blob `7778b5cf…`, intermediate draft blob `5eef39e8…`.
No prior lane memo was accepted as proof; every number below was re-derived from the frozen bytes.
No network access, no provider call, no live probe, no build, no install, no media touched, no nested
subagent.

## 4. Commands run and observed output

### 4.1 Table extraction (Python re-parse of the frozen text)

```
NODES 12 ['S0','S1','S10','S11','S12','S13','S2','S3','S4','S7','S8','S9']
RANK_GROUPS 10 [0,1,2,3,4,5,6,7,8,9]
STAGES 9 ['N0'..'N8']
SUBSTAGES 5 ['N4a','N4b','N6a','N6b','N6c']
EDGES 28
EDGE_TYPES ['CONTAINS_BYTES','DERIVES_FROM','NAMES_COMMIT','PARENT_OF','RECORDS_DIGEST','RECORDS_IDENTITY','RENDERS_FROM']
RANK_LAW_VIOLATIONS []
SELF_EDGES []
DUP_PAIRS 0
RANKCELL_MISMATCH []
NONEDGES 3 [('S1','S3'),('S1','S4'),('S3','S4')]
MECH_SAMERANK_PAIRS 3 [('S1','S3'),('S1','S4'),('S3','S4')]
NONEDGE_SET_EQUALITY True
PREDICATES 29 CODES 29
PRED_CLASSES ['MACHINE_REQUIRES_TIER1']
PRED_CODE_BIJECTION True
CODE_ORPHANS []
GATE_ROWS 21
CAP_UNION 27  ALL_PREDS_NAMED set()
ROW19 [['P22']] ROW20 [['P23','P23']] ROW21 [[]]
P23_DOMAIN_UNCOVERED []
P22_IN_OWN_DOMAIN False
P23_NAMED_OUTSIDE_ROW20 False
VER_ROWS 21 ['1'..'21']
TABLE_DIR 8 ['TABLE-NODES','TABLE-STAGES','TABLE-EDGES','TABLE-NONEDGES','TABLE-PREDICATES','TABLE-CODES','TABLE-TIER1-GATE','TABLE-VERIFICATION-CHECKS']
```

### 4.2 Revision-2 / revision-3 cross-checks

```
rev4 codes 29   rev2 codes 33
all removed present in rev2: True    any removed still in rev4: []
all added present in rev4: True
33-11+7 ==29 arithmetic: 29
computed set == rev4 set: True
```

```
$ git cat-file -p 7778b5cf57653e9eee1ec102031096c5d9446400 | shasum -a 256
763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179  -   # == §1's declared rev-3 sha256
```

```
$ git hash-object docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b          # == §1
$ git hash-object docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md
f0d070f6e34ca107c03c8cfd35b79b246110f4a0          # == §1
$ git hash-object docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
f6b89017f61ffc5dce4e6b1f2fe9929b268b353f          # == §1
$ git hash-object docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
1454b4649872905ef49d12191ddfaf6e96d0481d          # == §1
$ git cat-file -e HEAD:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
RESOLVES at HEAD   (blob 8259d48aac1bac40878a5288fc70e95f353431ac)
```

```
# §16 closure domains, against the two named closeouts
distinct P-MB-<n> in final-review closeout: 18   (P-MB-1 .. P-MB-18)
distinct MB-<n> (excluding the P-MB- prefix) in revision closeout: 13   (MB-1 .. MB-13)
# §16's 227-row matrix, against the named matrix document
grep -n '227' LANE-F-findings-matrix.md -> "**TOTAL (rows in this matrix)** | **227 rows**", plus an
explicit reconciliation sum 7+16+8+7+5+24+9+13+7+10+4+9+9+7+28+14+5+33+12 = 227
```

### 4.3 Revision-delta cross-check (§1.1 item 16, finding FV1-B1)

```
CLAIMED (spec line 64) : ['1.1','3.1','3.3','4.2','4.3','4.4','4.5','5.1','5.2','6','8.3','8.4','8.6',
                          '8.7','9.3','11','12.2','12.3','12.4','12.5','12.6','13.1','14.2','14.3',
                          '15','16','17']
rev3 -> frozen (actual): ['1','1.1','2.2','3.1','3.2','3.3','4.1','4.3','4.4','4.5','5.1','5.2','6',
                          '8.3','8.4','8.6','9.3','11','12.2','12.3','12.4','12.5','12.6','13.1',
                          '14.2','14.3','15','16','17']
claimed == rev3->frozen ? False
claimed == rev3->draft  ? False      (draft = blob 5eef39e8…, 1320 lines)
claimed == mid->frozen  ? False
symmetric difference claimed vs rev3->frozen: ['1','2.2','3.2','4.1','4.2','8.7']
```

## 5. Scope verification results (nine required items)

**1. Node set and artifact homes — PASS.** 12 rows. `TABLE-NODES` sets: `S0,S1,S2,S3,S4,S7,S8,S9,S10,S11,S12,S13`
(`S5`/`S6` are declared *not defined*, §3.2 line 201-203, preserved by reference only — a declared
exception, not a dangling node). Every node's "Identity / digest home" cell is corroborated by
`TABLE-EDGES`: `S1`→`S7`(row 3 pin)+`S11`(row 11); `S2`→rows 4/12/8; `S3`→5/13; `S4`→6/14; `S7`→row 23 +
ledger; `S9`→row 24 + `identity.json` (§8.6); `S8`→row 25 + `S13` retention (§9.6); `S11`→row 26;
`S12`→row 27; `S10`→§9.6/`S13`; `S13`→forward-only ledger. §3.1's "no `S10 ⟸ S1…S4` edge" and
"`N6c` does not admit them" are both true (rows 22-27 name only `S0,S7,S9,S8,S11,S12`; §4.2 `N6c` line 265
admits exactly those). V-12's "≥1 consumer" requirement is met for all 12 nodes.

**2. Rank-assignment consistency — PASS.** §4.3's rank statement (line 282-283) reproduces `TABLE-NODES`'s
rank column exactly; all 28 edge rows' `CONSUMER_RANK`/`CONSUMED_RANK` cells match §4.3
(`RANKCELL_MISMATCH []`); `CONSUMER_RANK > CONSUMED_RANK` on every row (`RANK_LAW_VIOLATIONS []`); no
backward edge; no self edge; no duplicate ordered pair. §4.6's acyclicity consequence therefore holds by
construction.

**3. `TABLE-EDGES` = 28 rows, sole graph of record — PASS.** Exact triples listed in §4.1 above. Seven
edge-type tokens are used; each is used with one consistent meaning (`RECORDS_IDENTITY` only for the
`S9⟸S2`/`S8⟸S2` parsed-equality bindings, §3.1 lines 188-190; `RECORDS_DIGEST` only for digest
recordings; `NAMES_COMMIT` only for commit-SHA naming; `PARENT_OF` only for `S7⟸S0`/`S9⟸S7`;
`CONTAINS_BYTES` only for tree containment; `RENDERS_FROM` for `S2⟸S1` and the `S12` re-render;
`DERIVES_FROM` once). No prose statement contradicts a row's type token. `N6a`/`N6b`/`N6c` permitted-record
sets (§4.2 lines 263-265) match the per-consumer edge sets *exactly* (`S11`←{S1,S2,S3,S4,S7,S8,S9};
`S12`←{S1,S2,S8,S11}; `S10`←{S0,S7,S9,S8,S11,S12}) — an independent corroboration that the table is
complete. §4.4's exclusion of `S13`'s package-membership relations (line 330-334) is explicitly declared
and consistent with §9.6.

**4. `TABLE-NONEDGES` completeness — PASS.** The mechanical equal-rank pair set is exactly
{`S1,S3`},{`S1,S4`},{`S3,S4`} (rank 1 holds 3 nodes; `S0` alone at rank 0; ranks 2-9 hold one node each).
The declared set is exactly that set (`NONEDGE_SET_EQUALITY True`), each declared once, rank cells correct.
Adjacency/acyclicity over the union of edges and non-edges holds (rank-decreasing edge set + complete
same-rank independence).

**5. `S7`/`S9`/`S13` topology — PASS (with one navigational incompleteness, C-1 below).**
`S7`: out-edges rows 7 (`S9` PARENT_OF), 23 (`S10` NAMES_COMMIT), 28 (`S13` CONTAINS_BYTES); identity home
= its own commit SHA, forward-recorded in `S10`, and `§9.1` "rank 3 < 8" matches row 23. `S9`: in-edges 7,
out-edges 9, 17, 24; identity home = commit SHA forward in `S10` (row 24) + `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY`
in `identity.json` (§8.6). `S13`: in-edge row 28 plus the §9.6 `PARENT_OF(S13)=S9` and containment of
`S8,S11,S12,S10`; identity home = commit SHA recorded forward only in the tracked ledger. All three
resolvable and consistent with `TABLE-EDGES`.

**6. Predicate↔code bijection and counts — PASS.** 29 `TABLE-PREDICATES` rows (`P1,P2,P3a,P3b,P4,P5a,P5b,
P6..P17,P18a,P18b,P18c,P19..P25`), 29 `TABLE-CODES` rows, all 29 predicate class cells
`MACHINE_REQUIRES_TIER1`, exact set equality of predicate codes and code tokens, no duplicate code token,
no orphan code, no many-to-one (`PRED_CODE_BIJECTION True`, `CODE_ORPHANS []`). §3.3's echo "29" is
therefore re-derived. `All 29 predicates are named by some row of TABLE-TIER1-GATE` — **VERIFIED**
(`ALL_PREDS_NAMED set()`).

**7. `P22`/`P23` non-recursiveness — PASS (central claim holds).** All 29 predicates are
`MACHINE_REQUIRES_TIER1` (so `P23`'s domain = 28 predicates). Rows 1-18 name 27 distinct predicate ids =
every id except `P22` and `P23`; row 19 names only `P22`; row 20 names `P23`; row 21 names none.
`P23_DOMAIN_UNCOVERED []` → every predicate other than `P23` is named by some gate row. `P22` is not
named by any row in its own domain (rows 1-18) and `P23` is named only by row 20 while its domain excludes
itself, so **no predicate is its own gate**. §14.2 line 1132-1133 ("`P22`'s domain excludes the aggregate
and closure rows") is consistent, and `P22`'s domain (capability rows 1-18) also excludes row 21.

**8. `TABLE-TIER1-GATE` row-kind partition — PASS.** 21 rows; 18/1/1/1 partition; rows 1-18 each name ≥1
predicate id (verified per row); row 19 = `P22`; row 20 = `P23`; row 21 = no predicate id. §3.3's echo 21
= row count = `V-14`'s instrument.

**9. Table/count closure in §3.3, §16, §17 — PASS.** All twelve §3.3 echoes re-derived from their named
authorities: nodes 12, conditional nodes 0 (`§3.2` lines 201-203), stages 9, sub-stages 5, rank groups 10,
edges 28, non-edges 3, predicates 29, codes 29, checks 21, gate rows 21, tables 8. Every `Checked by` cell
names an existing row of `TABLE-VERIFICATION-CHECKS` (`V-1,V-2,V-3,V-4,V-6,V-8,V-11,V-13,V-14,V-15` all
present). §17's directory has exactly 8 rows naming one stable id each; `V-15` re-derives the echo.
§16's "exactly two closure domains" = the two table rows (`PRIOR_MATERIAL_SET`, `CURRENT_REMEDIATION_SET`);
"exactly 18" and "exactly 13" re-derived against the two *named* closeout documents and correct; the
"227-row matrix" matches that document's own declared total. §13.1's code arithmetic is exact:
rev-2 33 codes − the 11 enumerated removals + the 7 enumerated additions = 29, set-identical to §13.1
(`computed set == rev4 set: True`), and rev-2's 26-predicate/33-code figures in §1.1 item 4 are correct.

## 6. Findings

### FV1-B1 — MATERIAL `FALSE_CLAIM` (§1.1 item 16's changed-section enumeration is false)

**Location:** frozen spec line **64** (`§1.1 What revisions 3 and 4 change`, row `16`, "Revision 4 only").

**Quoted text (line 64, operative clause):**

> "…the `MB-A`…`MB-H` residuals of the revision-3 certification are closed, and **every section this
> revision changed is §1.1, §3.1, §3.3, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §8.3, §8.4, §8.6,
> §8.7, §9.3, §11, §12.2, §12.3, §12.4, §12.5, §12.6, §13.1, §14.2, §14.3, §15, §16, §17**"

**Defect.** The sentence asserts that the set of sections change-set of revision 4 (relative to the
revision-3 blob that the same document declares at lines 6-9) is exactly the 27-element list. The
mechanically computed set is not that list; the symmetric difference is
`{§1, §2.2, §3.2, §4.1}` (changed but not claimed) and `{§4.2, §8.7}` (claimed but byte-identical).

**Evidence (all re-derived this turn from the frozen bytes):**
- Section bodies were extracted heading-to-heading and compared between the frozen spec and
  `git cat-file -p 7778b5cf57653e9eee1ec102031096c5d9446400`, whose sha256 I verified equals §1's declared
  revision-3 identity `763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179`.
- **`§4.2` and `§8.7` are byte-identical** to revision 3 (`identical: True`, 15 and 22 lines
  respectively), so they cannot be "sections this revision changed".
- **`§4.1` changed**: revision 3 line "**That table has nine rows.**" → frozen line 252
  "**That table is `TABLE-STAGES`.**" (a normalization edit, i.e. exactly the class item 16 describes).
- **`§3.2` changed**: revision 3 "All twelve nodes of §3.1 are always present." → frozen line 201
  "Every row of `TABLE-NODES` is always present.", and revision 3's dropped-node enumeration
  (`A17`, `A12`, `A16`, pre-build `MANIFEST.sha256`) was deleted.
- **`§2.2` changed**: cross-reference "§11.3" → "§12.4" (line 141).
- **`§1` changed**: the design-authority row (line 42) changed from "introduced by this revision's turn"
  (rev-3 sense) to "introduced by **revision 3's** turn and byte-unchanged by revision 4".
- The claimed list also matches neither the revision-3→draft delta (blob `5eef39e8…`, 1320 lines) nor the
  draft→frozen delta, so it is a stale/incorrect enumeration rather than a differently-scoped true one.

**Falsification attempts (all failed to falsify):** (i) re-checked the diff baseline against the
self-declared revision-3 blob and verified its sha256, so the comparison revision is the right one;
(ii) re-ran the comparison with two alternative baselines (rev-3→draft, draft→frozen) — the list matches
neither; (iii) re-checked section numbering alignment between revisions (70 identical section keys, so
the diff is not a renumbering artefact); (iv) examined every claimed-but-unchanged and changed-but-claimed
section's actual hunk to confirm each difference is real body text, not whitespace or a heading rename.

**Why this is recorded as material rather than as a navigational comment.** The clause is an exhaustive
factual assertion about the frozen artefact's own revision delta, i.e. a derived record-honesty claim,
and its omission of `§3.2`/`§4.1` (both inside this lane's assigned scope) under-declares precisely the
normalization changes item 16 claims to have made. This document's own remediation history treats a stale
derived claim in the specification's own record as a material blocker (`MB-2`: "The revision-2
verification rows `V-8`/`V-9` carried stale counts (27/34) against 26/33 predicates/codes", closed as a
material item). No normative table, predicate, code or gate is affected. Severity precedent cuts both
ways: a sibling generation's adversarial lane rated an *incomplete list in this same cell* as
NON-BLOCKING (`FW3` finding `F2` in
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/FW3-adversarial-regression.md`),
whereas the frozen text here is a stronger exhaustive claim that is false in both directions; I record it
as a blocker and flag the precedent so the parent can disposition it.

### FV1-assigned scope: no other material blocker found

Every one of the nine required checks in §5 passed. Notably: `TABLE-EDGES` is rank-consistent, duplicate-free
and self/future-edge-free; `TABLE-NONEDGES` is exactly the equal-rank pair set; the predicate↔code mapping
is a strict 29↔29 bijection; all 29 predicates are named by `TABLE-TIER1-GATE`; `P22`'s and `P23`'s
domains genuinely exclude recursion; and every declared count in §3.3/§16/§17 re-derives exactly.

## 7. Non-blocking comments

- **C-1 (navigational incompleteness, `TABLE-NODES` consumer cells).** §3.1 line 165-166 claims only that
  "Every node names at least one consumer in its own `TABLE-NODES` row" — that claim is true. But three
  consumer cells omit a consumer that `TABLE-EDGES` declares: `S2`'s cell (line 172) is
  "`S7`, `S9`, `S11`, `S12`" yet row 10 (line 310) makes `S8` a consumer of `S2`; `S7`'s cell (line 175) is
  "`S9` (parent), `S13` (parent and contains bytes), `S10`" yet row 15 (line 315) makes `S11` a consumer of
  `S7`; `S8`'s cell (line 177) is "`S11`, `S12`, `S13`" yet row 25 (line 325) makes `S10` a consumer of
  `S8`. No normative claim is violated (no completeness claim is made for the column, and `V-12` checks
  only "≥1 consumer"), so this is navigational only.
- **C-2 (completeness of `TABLE-STAGES`' fails-closed column).** §4.1's "Fails closed on" cells (lines
  242-250) name 22 of the 29 codes; `S8_NOT_RETAINED_EXACTLY`, `BASELINE_ANCHOR_NOT_APPLIED`,
  `SEAL_PROJECTION_PRIVACY_VIOLATION`, `SEAL_IDENTITY_HOME_INCOMPLETE`, `RAW_DISCOVERY_RETAINED`,
  `GATE_COVERAGE_INCOMPLETE` and `ENVELOPE_REFERENCE_NOT_ACCEPTED` do not appear there. No sentence claims
  that column is exhaustive (`TABLE-CODES` is the declared failure authority, §13.1 line 1010), so this is
  an omission of illustration, not a false claim. Every code that *is* listed in §4.1 is corroborated by its
  §13.1 `Evaluated at` cell at stage-or-sub-stage granularity.
- **C-3 (self-referential notation law).** §4.3 line 274 reads "The character `→` is **forbidden** in
  normative statements." A full-text search finds exactly one occurrence of `→` — that same line, where the
  character is *mentioned* (in backticks), not *used* as a relation symbol (the law's own relation symbols
  are `⟸` and `≺`). No `→` occurs as a relation. The sentence is technically self-referential but
  substantively true.
- **C-4 (gate row 21 has no predicate or failure code).** §14.2 line 1088 requires "every row of
  `TABLE-TIER1-GATE`" to exist and verify, while `P22` (§5.2 line 406) defines "prerequisite row" as
  "every capability row 1–18", and `GENERATION_B_TIER1_GATE_UNMET`'s condition (§13.1 line 1041) is "a
  §14.2 prerequisite does not exist or does not verify". Row 21 (re-verification, §8.7/`I-9`) is therefore
  covered by the gate rule at line 1088 but by no predicate and no failure code. This is **declared** by
  the spec itself (line 1099-1100: "row 21's existence is a requirement of §8.7 and of this table rather
  than of any predicate") and row 21 still carries a named machine check with an expected result, so the
  gate remains evaluable and the recursive-gate claim is unaffected. Recorded for completeness.
- **C-5 (`V-20`'s pattern list is not frozen in the document).** `V-20` (line 1216) says its pattern list
  is "data, not narrative", each token supplied "as a separate pattern argument on the command line", and
  justifies excluding its own cells "because those cells are required to name the patterns" — but the cells
  do not name any pattern token. The instrument's result is nevertheless satisfied for the conventional
  marker set: `TODO`, `TBD`, `FIXME`, `XXX`, `WIP`, `PLACEHOLDER` and `unfilled` all return 0 hits, and no
  heading in the document is empty under `V-20`'s own stated rule (0 empty headings).
- **C-6 (`§15` count-bearing-row enumeration).** Line 1226-1227 lists the count-bearing rows as
  `V-1, V-2, V-3, V-4, V-6, V-8, V-11, V-13, V-14, V-15`; every one of those does re-count the table it
  names and compare with §3.3's echo. Other set-closure rows (`V-7`, `V-10`, `V-12`) also enumerate table
  rows but report "zero gaps/orphans" rather than a declared echo, so the enumeration's scope is
  defensible; noted only to record that the parenthetical is not the full set of counting instruments.

## 8. Unresolved / `NOT_OBSERVED`

- **Effective model/reasoning:** `NOT_OBSERVED` (no runtime metadata surface in this session; see §2).
- **`V-16` and every other `MACHINE_REQUIRES_TIER1` instrument:** `NOT_OBSERVED` — they require the §14.2
  capabilities, which do not exist at this base, and this lane ran no probe (prohibited).
- **`§12.2`'s "matching `scripts/stage-b-render-entitlements.py`'s consumed keys exactly", `§14.3`'s
  measured gap statements, and `§8.3`/`§8.4`'s fixture measurements:** not re-measured by this lane
  (outside the FV1 graph/predicate/gate-closure surface; assigned to FV2). Recorded as `NOT_OBSERVED`
  here, not as agreement.
- **The remediation run ledger's disposition of `P-MB-1…18` / `MB-1…13`:** outside this lane's read
  scope; §16.2's *counts* were verified against the two named closeouts, but the ledger's one-disposition-
  row-per-member requirement was not checked.
- **Whether the parent's runtime can supply a VERIFIED EFFECTIVE model/reasoning value for this lane:**
  unknown to me; needs parent-side evidence.

## 9. Verdict

**`FV1_BLOCKED`** — one material blocker in the whole-spec read: `FV1-B1`, a `FALSE_CLAIM` at frozen line
64 (§1.1 item 16), whose changed-section enumeration is false in both directions against the
self-declared revision-3 blob. Every claim on this lane's assigned graph/predicate/gate-closure surface
(`§3.1`–`§5.2`, `§6`, `§13.1`–`§13.2`, `§14.2`, `§15`, `§16`, `§17` counts) verified **exact**; the six
other observations in §7 are non-blocking and did not drive the verdict.

`SPEC_MODIFIED=NO`
`REMEDIATION_PERFORMED=NO`
