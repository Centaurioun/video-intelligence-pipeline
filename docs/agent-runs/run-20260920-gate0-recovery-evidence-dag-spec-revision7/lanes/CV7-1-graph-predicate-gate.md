# CV7-1 — Graph / Predicate / Gate Certification Memo (Revision 7)

**Lane identity.** `run-20260920-gate0-recovery-evidence-dag-spec-revision7` / lane
`CV7-1-graph-predicate-gate`.
**Lane branch.** `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/CV7-1-graph-predicate-gate`.
**Worktree.** `<lane-root>/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/CV7-1-graph-predicate-gate`
(read-only except this memo; main checkout untouched).
**Write mode.** `REVIEW_ONLY`. Exactly one file written: this memo.
**Model/reasoning contract.** `deepseek-flash` / reasoning `high`. No nested delegation performed.
**Subject.** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` at freeze commit
`9c9d1f7e63b7015cf628aadfd493210a430c02f7` (Revision 7), compared against the frozen Revision 6 spec blob
at commit `70ed8b67437a562d4fbe57193b1e3929822c6db6` (blob `93f334a07625a6ef74082c7c14b2ea156d36e969`).
**Method.** Independent read-only parser (`/tmp/cv7/parse.py`, outside the repository) that re-derives every
count from the table the document names as authority. The document's own §3.3 echo table was **never**
trusted; it is treated as a claim under test. No build, no signing, no probe, no network, no install.

---

## 1. Freeze identity (four independently observed values)

```
$ git -C $W rev-parse 9c9d1f7e63b7015cf628aadfd493210a430c02f7
9c9d1f7e63b7015cf628aadfd493210a430c02f7
$ git -C $W rev-parse 9c9d1f7e63b7015cf628aadfd493210a430c02f7:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
c2011ad8874a24d8d3459e20cf6d89d53472ccc1
$ git -C $W show 9c9d1f7e...:docs/superpowers/specs/...-design.md > /tmp/cv7/r7.md
$ shasum -a 256 /tmp/cv7/r7.md
c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b  /tmp/cv7/r7.md
$ wc -l < /tmp/cv7/r7.md ; wc -c < /tmp/cv7/r7.md
1494
143261
```

| Value | Observed |
|---|---|
| `FREEZE_COMMIT` | `9c9d1f7e63b7015cf628aadfd493210a430c02f7` |
| `SPEC_BLOB` | `c2011ad8874a24d8d3459e20cf6d89d53472ccc1` |
| `SPEC_SHA256` | `c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b` |
| `SPEC_LINES` | `1494` (LF-terminated; last byte `0x0a`; 143,261 bytes; 1494 newlines) |

Blob identity is independently confirmed: `git hash-object` of the extracted bytes reproduces
`c2011ad8…` (blob id) and the sha256 above is over the same byte sequence. Predecessor R6 for reference:
blob `93f334a07625a6ef74082c7c14b2ea156d36e969`, sha256
`d3b6832797bf9232237c4f87a44e9a3cee5caf1fe0bf4531e61c6d093323029f`, 1501 lines.

The freeze commit itself is a **single-file** change:

```
$ git show --stat --oneline 9c9d1f7e...
9c9d1f7e gate0(spec-r7): close the single revision-6 blocker - delete the section 3.3 citation-form universal; revision-7 identity - spec freeze
 ...026-09-20-gate0-recovery-evidence-dag-design.md | 69 ++++++++++------------
 1 file changed, 31 insertions(+), 38 deletions(-)
```

---

## 2. Full graph / predicate / gate regression (own parser)

### 2.1 `TABLE-NODES` — count and every node's named consumer

`TABLE-NODES_rows = 12`; ids in document order:
`S0, S1, S2, S3, S4, S7, S9, S8, S11, S12, S10, S13`.
`nodes_without_consumer = []` — **every one of the 12 rows names ≥1 consumer** in its own
`Named consumer(s)` cell (§3.1), satisfying `V-12`'s third clause. §3.3's echo `Nodes = 12` re-counts to 12.
`S5`/`S6` are absent as declared (§3.2: "This revision declares no conditional node").

### 2.2 Stages and sub-stages

`TABLE-STAGES_rows = 9`, ids `N0…N8` (contiguous). §4.2 sub-stage table `= 5` rows, ids
`N4a, N4b, N6a, N6b, N6c`. §3.3 echoes `Stages = 9` and `Sub-stages = 5` both re-count correctly.

### 2.3 `TABLE-EDGES`

```
TABLE-EDGES_rows            = 28
edge_row_numbers_ok         = True            (1..28, no gaps/dupes)
edge_rank_violations        = []              (every CONSUMER_RANK > CONSUMED_RANK)
edge_self_edges             = []              (zero CONSUMER == CONSUMED)
edge_dup_pairs              = []              (zero repeated ordered pairs)
edge_ranks_not_in_rankset   = []              (all ranks within the §4.3 rank set)
edge_declared_rank_mismatch = []              (rank cells match §4.3's assignment)
edge_check_cells_not_PASS   = []              (all 28 CHECK cells = PASS)
```

§4.3 rank set re-derived mechanically from the prose assignment: 10 rank groups,
`0:{S0}  1:{S1,S3,S4}  2:{S2}  3:{S7}  4:{S9}  5:{S8}  6:{S11}  7:{S12}  8:{S10}  9:{S13}` — values
`0…9`, contiguous, and **every node in `TABLE-NODES` has exactly one rank and vice versa**
(`nodes_missing_rank = []`, `rank_members_not_nodes = []`). Every row of `TABLE-EDGES` satisfies
`I-1`, so the graph is acyclic by rank descent (§4.6).

### 2.4 `TABLE-NONEDGES` — set equality with the mechanically enumerated equal-rank pair set

Mechanical enumeration over the §4.3 rank set (ranks holding >1 node: only rank 1):

```
nonedge_mech_pairs     = [[S1,S3],[S1,S4],[S3,S4]]
nonedge_declared_pairs = [[S1,S3],[S1,S4],[S3,S4]]
nonedge_missing        = []
nonedge_extra          = []
nonedge_rank_field_mismatch = []
TABLE-NONEDGES_rows    = 3
```

**Set equality holds and both cardinalities agree (3 = 3)** — `V-6` satisfied. Ranks 0 and 2–9 hold one
node each, so no further equal-rank pair exists.

### 2.5 `TABLE-PREDICATES` ↔ `TABLE-CODES` — exact bijection

```
TABLE-PREDICATES_rows        = 29   ids: P1,P2,P3a,P3b,P4,P5a,P5b,P6..P17,
                                          P18a,P18b,P18c,P19,P20,P21,P22,P23,P24,P25
predicate_dupes              = []   predicate_empty_cells = []
predicate_classes            = ["MACHINE_REQUIRES_TIER1"]   (29/29)
TABLE-CODES_rows             = 29
code_dupes                   = []   code_empty_cells      = []
code_multitoken_rows         = []   (one token per row, no whitespace/comma/parens)
cellcount_anomalies          = []   (both tables: 5 cells x every row)
bij_pred_codes_not_in_codes  = []   (zero predicates citing an undefined code)
bij_code_orphans             = []   (zero codes named by no predicate)
bij_p2c_multi                = []   (no predicate names the same code twice)
bij_codes_claimed_by_multiple_preds = []  (zero many-to-one)
bij_distinct_pred_code_refs  = 29
```

**Exact bijection confirmed: zero orphans, zero many-to-one, zero duplicate tokens, zero empty cells**
(`V-7` + `V-9`). The §3.3 predicate enumeration `P1…P25` with sub-identifiers `P3a/P3b`, `P5a/P5b`,
`P18a/P18b/P18c` mechanically expands to exactly the 29 observed ids
(25 − {P3,P5,P18} + 2 + 2 + 3 = 29).

### 2.6 `P22` / `P23` gate model

```
tier1_predicates                     = 29 (all)
p23_domain_size                      = 28  (MACHINE_REQUIRES_TIER1 minus P23)
p23_unnamed_predicates               = []  <- every Tier-1 predicate other than P23 is named by >=1 gate row
predicates_named_by_no_gate_row_at_all = []  <- all 29 named
gate rows 1-18 named-predicate union = 27 ids
gate_rows_1_18_without_predicate     = []  <- every capability row names >=1 predicate
gate_row19_predicates                = ["P22"]      (aggregate row; names nothing else)
gate_row20_predicates                = ["P23"]      (closure row; names nothing else)
row21_names_predicate                = []           <- row 21 names NO predicate id
p22_self_reference                   = False  (P22 absent from rows 1-18)
p23_self_reference                   = False  (P23 absent from rows 1-18)
TABLE-TIER1-GATE_rows                = 21   gate_row_numbers_ok = True (1..21)
```

**Non-recursive.** `P22`'s domain is rows 1–18 only; row 19 (which names `P22`) is outside it. `P23`'s
coverage domain excludes `P23` itself and is discharged by row 20, which is outside rows 1–18. Neither
predicate is its own gate or its own coverage obligation. Row 21 is the fourth declared row kind
(re-verification, §8.7/`I-9`) and names no §5.2 predicate, so it is correctly outside `P22`'s capability
domain. Row kinds match §14.2's declaration exactly: **capability 1–18, aggregate 19, closure 20,
re-verification 21**. Coverage arithmetic closes: rows 1–18 name 27 predicates, row 19 adds `P22`, row 20
adds `P23` → **all 29 named**.

### 2.7 `TABLE-VERIFICATION-CHECKS`

```
TABLE-VERIFICATION-CHECKS_rows = 21   ids == V-1..V-21 (contiguous, no gaps/dupes)
verification_check_dupes       = []
V18_row_count                  = 1    <- V-18 appears exactly once
verification_classes           = [DOCUMENT_CHECK, MACHINE_AVAILABLE_NOW, MACHINE_REQUIRES_TIER1]
```

`V-18`'s single row (r7 line 1376) names **both** required classes verbatim: "**Class A — security-branch
selectors**" and "**Class B — retention-mode selectors**", and states the Class B taxonomy-scoping rule
("field-scoped, not text-scoped") and the non-overlap with `V-12`.

### 2.8 The twelve §3.3 declared echoes, re-counted against their named authorities

| Quantity | Declared | Mechanically re-derived | Authority checked | Check | Result |
|---|---|---|---|---|---|
| Nodes | 12 | 12 | `TABLE-NODES` | `V-1` | OK |
| Conditional nodes | 0 | 0 | §3.2 prose set | `V-2` | OK |
| Stages | 9 | 9 | `TABLE-STAGES` | `V-2` | OK |
| Sub-stages | 5 | 5 | §4.2 sub-stage table | `V-2` | OK |
| Rank groups | 10 | 10 | §4.3 distinct ranks | `V-3` | OK |
| Dependency edges | 28 | 28 | `TABLE-EDGES` | `V-4` | OK |
| Declared non-edges | 3 | 3 | `TABLE-NONEDGES` | `V-6` | OK |
| Predicates | 29 | 29 | `TABLE-PREDICATES` | `V-8` | OK |
| Distinct failure codes | 29 | 29 | `TABLE-CODES` | `V-11` | OK |
| Verification checks | 21 | 21 | `TABLE-VERIFICATION-CHECKS` | `V-13` | OK |
| Tier-1 gate rows | 21 | 21 | `TABLE-TIER1-GATE` | `V-14` | OK |
| Load-bearing machine-readable tables | 8 | 8 | §17 table directory | `V-15` | OK |

**All twelve echoes re-count to their declared values. Zero mismatches.** No echo was trusted: each was
compared against a fresh count of the authority the row itself names.

---

## 3. Revision-7-specific regression (did the §3.3 paragraph deletion change normative behaviour?)

The deletion is exactly r6 lines 248–255 (blank line + the 7-line **"Authority citation form"** paragraph);
r7 has no replacement text at that position. The only compensating edit is the §17 rewrite analysed below.

| Claim under test | Evidence | Result |
|---|---|---|
| `P12` (§5.2) + `SEAL_PROJECTION_ELISION_INVALID` mapping unchanged, incl. the unbound-special-slot all-zero requirement | §5.2 and §13.1 are **byte-identical** r6→r7. P12 still carries "the two unbound special slots −4 and −6 are additionally required to be all-zero entries carrying no object binding; a non-zero −4 or −6 is outside the supported projection contract and fails this predicate" and still maps to `SEAL_PROJECTION_ELISION_INVALID`. The code row still enumerates the same three failure conditions. | **UNCHANGED** |
| `P20` unchanged and still satisfiable (two modes; measurement-only set exactly two members; unbound slot state outside the domain) | §9.5 byte-identical. Modes found = exactly 2 (`Mode A — RETAINED_OBJECT`, `Mode B — RETAINED_SEAL_TIME_MEASUREMENT_ONLY`); no "Mode C"/third mode anywhere. `MEASUREMENT_ONLY_DIGEST_KEYS` membership re-parsed = exactly `{requirements_blob_sha256, cms_signature_blob_sha256}` (2). §9.5 and P20 both state the −4/−6 all-zero slot state is "outside `P20`'s domain … neither a Mode A object nor a Mode B measurement, with no third mode created for them". Domain totality is therefore preserved and the rule is not self-contradictory. | **UNCHANGED, two modes total, satisfiable** |
| §8.3 seven-special-slot disposition unchanged and exhaustive | §8.3 byte-identical. Bullet scan = exactly **7** disposition bullets, one per position: `−1 BOUND_RETAINED_OBJECT`, `−2 BOUND_ELIDED_MEASUREMENT`, `−3 BOUND_RETAINED_OBJECT`, `−4 UNBOUND_SPECIAL_SLOT`, `−5 BOUND_RETAINED_OBJECT`, `−6 UNBOUND_SPECIAL_SLOT`, `−7 BOUND_RETAINED_OBJECT`. Section states the enumeration "is exhaustive over the seven positions"; `nSpecialSlots = 7` present. | **UNCHANGED, exhaustive (7/7)** |
| `V-18` unchanged (Class A + Class B) and exactly one row | §15 byte-identical; `V18_row_count = 1`; both classes present verbatim (see §2.7). | **UNCHANGED, 1 row** |
| `S7`/`S9`/`S13` topology and §9.5/§9.6/§9.7 rules unchanged | §9 (all of §9.1–§9.7) byte-identical; §3.1, §8.6, §8.7 byte-identical. Topology statements (`parent(S9)=S7`, `parent(S13)=S9`, three empty `MDRT` ranges) unchanged. | **UNCHANGED** |
| §17 table-directory rows (8 stable ids) unchanged and still counted by `V-15` | Directory table bytes identical r6→r7; 8 rows, no duplicate ids; ids = `TABLE-NODES, TABLE-STAGES, TABLE-EDGES, TABLE-NONEDGES, TABLE-PREDICATES, TABLE-CODES, TABLE-TIER1-GATE, TABLE-VERIFICATION-CHECKS`. `V-15` ("mechanically count the load-bearing machine-readable tables named in §17") unchanged; §3.3 echo 8 = directory count 8. | **UNCHANGED, 8 ids, still counted by `V-15`** |
| The two former counterexample cells (`Sub-stages`, `Load-bearing machine-readable tables`) unchanged and now need no exception | The whole §3.3 echo table is **byte-identical** r6→r7, including both cells (`Sub-stages` → "row count of the §4.2 sub-stage table"; `Load-bearing machine-readable tables` → "row count of the table directory in §17"). Both cells resolve mechanically in r7 (§2.8: 5 = 5; 8 = 8). Because the r6 universal that falsified them ("Where a derived fact's authority is a table, that authority is cited by the table's **stable identity**") is the deleted text, r7 contains **no** residual universal over authority-cell citation form. | **UNCHANGED; no exception required; defect closed** |

**Adversarial check on the deletion.** A grep of the frozen r7 text for the deleted paragraph's own tokens
returns: `"Authority citation form"` → 0 hits, `"authority citation"` → 0 hits, `"prose-set authority"` →
0 hits. No surviving text references the deleted rule, so no dangling reference was created. The two
substantive rules the paragraph carried are both **retained elsewhere**: (a) section numbers are
navigational prose with no closure duty → relocated to §17 (r7 lines 1456–1459: "**Section numbers are
navigational prose, not authority.** … they are **not** themselves authority, they may drift as the
document is reorganised, and no closure duty attaches to them."); (b) the prose-set-authority exemption for
the two rows whose authority is a set declared in prose → retained in §3.3's own introductory paragraph
(unchanged), which still names the `Conditional nodes` set of §3.2 and the `Rank groups` set of §4.3 as
"the two whose authority is a set declared in prose". The §17 rewrite also **widens** scope back to inline
section numbers written "elsewhere in this document", so nothing was narrowed. §1.1.F's non-claim ("no
other section of this specification may claim … that … every authority cell of any table uses one
particular form") is byte-identical and is no longer contradicted.

The two §14.3 re-points were also verified non-normative: they replace the spec-writing base SHA
`c25be902fbe5e541b90b56636679bc429693c03f` with `a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734` (both 40 hex
chars; §14.3's byte length is unchanged at 1877 B). §14.3 is a `MEASURED` gap statement, not a graph /
predicate / code / gate / privacy / slot rule.

---

## 4. Section-level regression against frozen Revision 6

Both revisions were split by heading (H1–H3): 72 sections each, heading sets equal modulo the
`REVISION n` token. Every section body was compared byte-for-byte.

```
=== PER-SECTION REGRESSION r6 -> r7 (changed sections only) ===
  *** CHANGED ***    # Gate-0 Recovery **Evidence DAG** — Design Specification — **REVISION 7**
  *** CHANGED ***    ### 1.1 Revision identity and predecessor
  *** CHANGED ***    ### 3.3 Declared counts — derived echoes, not normative authority
  *** CHANGED ***    ### 14.3 Measured statement of today's gap
  *** CHANGED ***    ## 17. Scope, size discipline, and disposition
  (all 67 other sections: byte-identical)
```

### `CHANGED_SECTIONS_VS_R6` — COMPLETE list

1. **Document header / identity block** (the unnumbered H1 block before §1: title, `Run`, revision
   identity, immediate predecessor, predecessor disposition, spec-writing base SHA, self-identity
   absence, canonical `main`, authorities, status). r6 lines 1, 3, 6–9, 12–13, 15–18, 20–22 →
   r7 equivalents. Pure identity/predecessor metadata.
2. **§1.1 Revision identity and predecessor** — blocks A (current revision), B (immediate predecessor —
   now revision 6, commit `70ed8b67…`, blob `93f334a0…`), C (predecessor disposition — r6's
   `…FINAL_NOT_CERTIFIED`, historical source moved to the revision-6 closeout; "Revision 7 does not
   reinterpret, supersede or launder revision 6's verdict"). Blocks **D–G byte-identical** (r7 sha256
   prefix `ae042f5bd3865246`), including the history policy and the explicit non-claims.
3. **§3.3 Declared counts — derived echoes, not normative authority** — deletion of the 7-line
   "Authority citation form" paragraph only. **The 12-row echo table is byte-identical.**
4. **§14.3 Measured statement of today's gap** — two spec-writing-base SHA re-points only
   (`c25be902…` → `a7cbe6ab…`); identical byte length; content otherwise identical.
5. **§17 Scope, size discipline, and disposition** — the navigational-prose rule relocated/widened from
   §3.3 (r7 lines 1456–1459) and the historical-tail self-reference "names no revision-6 edit" →
   "names no revision-7 edit" (r7 line 1483). **The §17 table-directory table itself is byte-identical.**

### Graph / predicate / code / gate / privacy / slot sections: none changed

Verified **byte-identical** r6→r7 (extracted-region hashes match exactly):

| Surface | Sections verified identical |
|---|---|
| Graph | §3.1 Nodes, §3.2 Conditional nodes, §4.1, §4.2, §4.3, §4.4 (`TABLE-EDGES`), §4.5 (`TABLE-NONEDGES`), §4.6, §6 (invariants) |
| Predicate | §5.1, §5.2 (`TABLE-PREDICATES`) |
| Code | §13.1 (`TABLE-CODES`), §13.2 |
| Gate | §14.1, §14.2 (`TABLE-TIER1-GATE`), §14.4 |
| Privacy | §12.1–§12.6 (incl. §12.4 signing identity in tracked evidence) |
| Slot / seal | §8.1–§8.7 (incl. §8.3 retained projection and §8.7 re-verifiability) |
| Authority / verifier derivation | §7.1–§7.4, §10.1–§10.5 |
| References / retention / package | §9.1–§9.7 |
| Verification | §15 (`TABLE-VERIFICATION-CHECKS`) |
| Other | §1, §1.2, §2.1–§2.3, §11, §16.1, §16.2 |

**Conclusion: no graph, predicate, code, gate, privacy or slot section changed.** The §3.3 change is a
deletion of a *citation-form* paragraph whose table, counts and cited authorities are untouched; the §14.3
change is metadata-only; the header, §1.1 and §17 changes are identity/self-reference/navigational.

---

## 5. Non-blocking observation (out of the Revision-7 delta; routed to the coordinator)

**OBS-1 (pre-existing, not introduced by revision 7).** §1's authority table row (r7 line 47) groups
"formal state surface" `docs/gates/gate0/COORDINATOR_STATE.md` under the state value
"`byte-unchanged`":

> `| Architecture authority; revision-1 failure record; revision-2 blocker register; local-defect
> interaction matrix; 227-row prior-findings matrix; formal state surface | … ;
> \`docs/gates/gate0/COORDINATOR_STATE.md\` | byte-unchanged |`

§2.3 (r7 lines 180–185) simultaneously states that the `COORDINATOR_STATE.md` surface "is owned by a
**separate, exclusive-ownership reconciliation lane** in the same remediation turn, which corrects it
forward and preserves all history". A surface that is corrected forward cannot be literally
byte-unchanged. No §15 instrument binds row 47: `V-21` hashes only four named authorities
(`CANONICAL_CONTRACTS.md`, C² rev-6, the rev-9 plan, and the historical recovery design) and does not
cover `COORDINATOR_STATE.md`.

Scope of this observation: §1 is **byte-identical** r6→r7 and the pattern is already present in the
revision-5 spec blob `c35416c9d6b67418a18cfd504d3307f998dabd74`, so it is **not a revision-7 regression**,
is **not** on the graph/predicate/code/gate/privacy/slot surfaces, and is **not** inside this lane's
certification target. It is recorded here because this lane observed it while re-deriving §1's authority
set. It is **not** counted as a material blocker for the revision-7 change set; the coordinator may route
it to a record-identity lane or dispose it as a wording imprecision.

---

## 6. Verdict envelope

```
CV7_1_VERDICT = CV7_1_CERTIFIED
FREEZE_COMMIT = 9c9d1f7e63b7015cf628aadfd493210a430c02f7
SPEC_BLOB     = c2011ad8874a24d8d3459e20cf6d89d53472ccc1
SPEC_SHA256   = c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b
SPEC_LINES    = 1494
CHANGED_SECTIONS_VS_R6 = Document header / identity block (unnumbered H1 block, r6 lines 1,3,6-9,12-13,15-18,20-22);
                         §1.1 Revision identity and predecessor (blocks A,B,C only; D-G byte-identical);
                         §3.3 Declared counts - derived echoes, not normative authority (7-line "Authority citation form" paragraph deleted; 12-row echo table byte-identical);
                         §14.3 Measured statement of today's gap (two spec-writing-base SHA re-points only);
                         §17 Scope, size discipline, and disposition (navigational-prose rule relocated/widened + "revision-6 edit"->"revision-7 edit"; table directory byte-identical)
MATERIAL_BLOCKERS = NONE
EFFECTIVE_MODEL = deepseek-flash / reasoningEffort=high
```

`EFFECTIVE_MODEL` is an **observable** value, read from this lane's own session request header record
(`$DSH_SESSION_ID=4aef5501-01c9-4f18-b47a-27288de26761`):
`data.header.config.provider = "deepseek-official"`, `data.header.config.model = "deepseek-flash"`,
`data.header.config.reasoningEffort = "high"` — matching the declared lane contract
(`deepseek-flash` / `high`). No self-escalation was performed and **no nested delegation** was used.

### Check summary

| # | Required check | Result |
|---|---|---|
| 1 | Freeze identity (commit, blob, sha256, lines) — four values | PASS (all four reported) |
| 2a | `TABLE-NODES` count + every node's named consumer | PASS (12; 0 without consumer) |
| 2b | Stage and sub-stage counts | PASS (9; 5) |
| 2c | `TABLE-EDGES` rows / rank violations / self-edges / duplicate pairs / ranks in §4.3 set | PASS (28; 0; 0; 0; 0) |
| 2d | `TABLE-NONEDGES` set equality with mechanical equal-rank pair set | PASS (3 = 3, no missing/extra) |
| 2e | `TABLE-PREDICATES` ↔ `TABLE-CODES` exact bijection | PASS (29 ↔ 29; 0 orphans; 0 many-to-one; 0 dupes; 0 empty) |
| 2f | `P22`/`P23` non-recursive; Tier-1 coverage; row 21 names no predicate; rows 1–18/19/20 kinds | PASS (all conditions) |
| 2g | `TABLE-TIER1-GATE` rows; `TABLE-VERIFICATION-CHECKS` rows; `V-18` exactly one | PASS (21; 21; 1) |
| 2h | All twelve §3.3 echoes re-count against named tables | PASS (12/12) |
| 3 | Revision-7 §3.3 deletion changed no normative behaviour (8 sub-checks) | PASS (all 8) |
| 4 | Section-level regression vs frozen R6; no graph/predicate/code/gate/privacy/slot section changed | PASS (5 changed sections listed; all six surfaces byte-identical) |

**`CV7_1_VERDICT = CV7_1_CERTIFIED`.** No material blocker was found in the frozen Revision-7 change set
or in the graph / predicate / code / gate / privacy / slot surfaces this lane owns.

---

*Lane CV7-1, `REVIEW_ONLY`. This memo is the lane's sole written artifact. It is not a certification of
Gate 0, Stage B, any generation, or any runtime behaviour; it certifies the frozen revision-7 document
text only, by static inspection.*
