# FV1 — Final-review certifier lane: graph / predicates / gate closure

## 1. Header

| Item | Value |
|---|---|
| Lane | **FV1** — `graph predicates gate closure` certifier (final-review certification wave) |
| Run | `run-20260920-gate0-recovery-evidence-dag-spec-normalization` |
| Repository worktree | `/tmp/g0norm/FV1` (git worktree of `video-intelligence-pipeline`) |
| Branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FV1` |
| `FROZEN_BASE_SHA` | `95547c7c1432e38bc9105d0f0d2ec3d1d154167f` |
| Mode | **`REVIEW_ONLY`.** I edited nothing except this one lane memo. I performed no git write other than one `git add` + one `git commit` of this single file on my own branch. I pushed nothing. I spawned no children. |
| Assigned model/reasoning | `deepseek-flash` / reasoning `high` |
| **Effective model/reasoning (observed from my own session descriptor)** | **`deepseek-official` / `deepseek-flash` / reasoning effort `high`** — record `type:"subagent/descriptor"` in my own session descriptor `<user-home>/.dsh/sessions/<project-scope>/a12aaa1a-d32d-47cc-b13f-bfc94528f2f3/session.v3.jsonl.zstd`: `{"version":3,"mode":"continuable","provider":"spawn","label":"FV1 graph predicates gate review","agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}`; the same descriptor records `"origin":"subagent"`, `"delegationDepth":1`, `"parentSession":"session-38bc4ce2-075d-4931-9679-31620b225cd3"`. Assigned == effective, and `high` is the policy-required level for a certification lane. |
| Write set (exactly one path) | `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/FV1-graph-predicates-gate-closure.md` |

### Verified subject identity (checked before reading)

```
$ cd /tmp/g0norm/FV1 && git rev-parse HEAD
95547c7c1432e38bc9105d0f0d2ec3d1d154167f
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FV1
$ git status --porcelain          # (no output: clean tree at start)
$ git cat-file -t 155c981e849fd09525917e09b3e0c0592408923b
blob
$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
155c981e849fd09525917e09b3e0c0592408923b
$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
9e3ec6feebaf4b2ec0c0c3487b725a916bddaaad2ca2407d6b9ec35e73668c52  docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
$ wc -l docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
    1306 docs/.../2026-09-20-gate0-recovery-evidence-dag-design.md
```

Subject identity is **exact**: base SHA == `HEAD`; `FROZEN_SPEC_BLOB` == working-tree blob id; sha256 matches; line count 1306 matches. I then read the whole 1306-line spec, and re-derived every figure below from those bytes with my own commands (`/tmp/fv1/check.py`, a markdown-table parser I ran against the frozen file; the scratch script lives outside the repository and was not committed). An independent re-hash inside that script printed the same sha256 and line count.

---

## 2. Ordered findings

### FV1-01 — `NON_BLOCKING` — §3.1 mislabels the `S9 ⟸ S2` edge type as `RECORDS_DIGEST`; `TABLE-EDGES` row 8 declares `RECORDS_IDENTITY`

- **DEFECT.** §3.1's "Digest homes are single-valued" paragraph asserts that the `S9 ⟸ S2` edge is a `RECORDS_DIGEST` edge. `TABLE-EDGES` — which §4.4 declares "the sole graph of record" — declares that ordered pair with `EDGE_TYPE` `RECORDS_IDENTITY`. The prose also contradicts the physical design in §8.2/§8.4: the seal does not record a *digest* of `S2`; it contains/binds `S2`'s bytes.
- **LOCATION.** Spec line 177 (§3.1) vs spec line 292 (`TABLE-EDGES` row 8, §4.4).
- **EVIDENCE.**
  ```
  $ sed -n '177,178p;292p' <spec>
  digest home for any of `S1`…`S4`. The separate `S9 ⟸ S2` `RECORDS_DIGEST` edge and `S8 ⟸ S2`
  `RECORDS_IDENTITY` edge are **sealed-payload and identity bindings**, not digest homes. `S8`, `S9` and
  | 8 | `S9` | `S2` | `RECORDS_IDENTITY` | 4 | 2 | PASS |
  ```
  Parsed edge dump for the `{S9,S2}` pair: `edges with S9,S2 : [(8, 'S9', 'S2', 'RECORDS_IDENTITY', 4, 2, 'PASS')]`.
- **VERDICT.** Real but **non-blocking**. `EDGE_TYPE` is read by **no** predicate, gate row or verification check (V-3/V-4/V-5 test ranks, self-edges, duplicate pairs and future edges — not types), so no normative rule, instrument or coverage property turns on it. §4.4's precedence ("this table **is** the sole graph of record") plus "No dependency may be inferred from prose" keeps the normative graph statement true; the mislabel is a one-token prose error. Recommended one-token fix: `RECORDS_DIGEST` → `RECORDS_IDENTITY` at line 177.

### FV1-02 — `NON_BLOCKING` — §13.1 says "**seven** codes are new" but enumerates **eight** distinct new code names; the trailing clause is incoherent

- **DEFECT.** The "Added in this revision" paragraph declares a count of seven and then names eight distinct codes, followed by a clause ("the remaining two — `GATE_COVERAGE_INCOMPLETE` and `ENVELOPE_REFERENCE_NOT_ACCEPTED` — are the two named immediately above") that repeats two codes already in the same list and reads as a remnant of an earlier edit. The single sentence is self-falsifying.
- **LOCATION.** Spec lines 1041–1048 (§13.1).
- **EVIDENCE.**
  ```
  $ python3 -c '<extract text between "seven** codes are new:" and "the remaining two">'
  distinct new-code names enumerated between 'seven ... new:' and 'the remaining two':
    1. AUTHORITY_ECHO_MISMATCH
    2. AUTHORITY_CONSUMPTION_NOT_RECORDED
    3. ENVELOPE_REFERENCE_NOT_ACCEPTED
    4. GATE_COVERAGE_INCOMPLETE
    5. RAW_DISCOVERY_RETAINED
    6. EVIDENCE_REFERENCE_UNRESOLVED
    7. S8_NOT_RETAINED_EXACTLY
    8. SEAL_IDENTITY_HOME_INCOMPLETE
  declared count word = seven
  observed distinct count = 8
  ```
  The companion removal count is correct: `**Eleven** codes are removed` and the two removal paragraphs enumerate exactly 11 tokens (`OWNER_RULING_*` ×10 + `SUPERSESSION_DELTA_INVALID`).
- **VERDICT.** Real but **non-blocking**. This is revision-2 delta *narration*: it is not a §3.3 derived echo, is carried by no instrument, and the normative vocabulary `TABLE-CODES` is independently correct and complete (29 rows, 29 distinct tokens, strict bijection — see `COUNTS`). No predicate, failure code, gate row or coverage property depends on it. Recommended fix: state `eight`, and delete or repair the "remaining two" clause.

### FV1-03 — `NON_BLOCKING` — `V-16`'s method cell says `B`'s commit/tree SHA "appear only in `S10`", while §8.2, §8.6 and §9.1 also name the tracked run ledger as a forward home

- **DEFECT.** The `S7`/`S9`/`S13` self-identity rule is stated with three different scopes across the sections the lane brief asks me to reconcile. §8.6: "All three are recorded in `S10` … **and in the tracked run ledger**". §9.1: "`S7`'s SHA is recorded **forward only**: its lawful in-graph home is `S10` (rank 3 < 8) **and the tracked run ledger**". §3.1 (line 184) narrows the ledger home to the package commit only ("in `S10` and — for the package commit — in the tracked run ledger"). `V-16`'s method cell drops the ledger entirely: "those values appear only in `S10`".
- **LOCATION.** Spec line 184 (§3.1), line 506 (§8.2), lines 618–619 (§8.6), line 664 (§9.1), line 722 (§9.6), line 1190 (`V-16`).
- **EVIDENCE.**
  ```
  $ grep -n 'tracked run ledger' <spec>
  184:the tracked run ledger.
  506:`S10` (§8.6) and in the tracked run ledger.
  619:   `B` exists — and in the tracked run ledger. **None of them may appear anywhere inside `B`'s own tree**:
  664:(rank 3 < 8) and the tracked run ledger, and it is also the package-parent rule. Immediately after creating
  722:forward only, in the tracked run ledger — a commit cannot carry its own SHA.
  $ sed -n '1190p' <spec>
  | V-16 | ... **no path inside `B`'s tree carries `B`'s commit SHA or tree SHA**; those values appear only in `S10` | empty for all three ranges; zero self-reference in `B` | `MACHINE_REQUIRES_TIER1` |
  ```
- **VERDICT.** Real but **non-blocking**. The *substantive* rule is stated identically and consistently everywhere — no path inside `S7`'s tree records `S7`'s SHA; no path inside `B`'s tree records `B`'s SHA or `B`'s tree SHA; the values are recorded **forward only**; the package commit's SHA lives only in the ledger. `V-16`'s stated `Expected` result ("empty for all three ranges; zero self-reference in `B`") therefore remains producible, so the instrument is not disabled. The "only in `S10`" phrase is a scope overstatement in the method cell (the ledger occurrence it would flag is itself mandated by §8.6). Recommended fix: say "appear only outside `B`'s tree (in `S10`, and in the tracked run ledger)".

### FV1-04 — `NON_BLOCKING` — §14.2's 21st row sits outside the prose's capability/aggregate/closure taxonomy and outside `P22`'s conjunction domain, and the term "prerequisite row" is used with two different extents

- **DEFECT.** §14.2 prose partitions the table into "every **capability** row", "the single **aggregate** row (row 19)", "the single **closure** row (row 20)" and asserts "every capability row of this table names at least one predicate id". With 21 rows, row 21 (`S9` later-re-measurement checks (§8.7)) is named by none of those three categories and names no predicate. `P22` then defines its domain as "every prerequisite row of `TABLE-TIER1-GATE` — that is, every capability row 1–18", while the table's own column header is `Prerequisite` and `TABLE-CODES`' `GENERATION_B_TIER1_GATE_UNMET` row says "a §14.2 prerequisite does not exist or does not verify". So "prerequisite row" means rows 1–18 in `P22` but any `TABLE-TIER1-GATE` row in §13.1.
- **LOCATION.** Spec lines 1077–1078 and 1107–1111 (§14.2 prose), line 390 (`P22`), lines 1070–1072 (opening sentence), lines 1103–1105 (rows 19–21), line 1024 (`TABLE-CODES`).
- **EVIDENCE.**
  ```
  $ sed -n '1103,1105p' <spec>
  | 19 | Tier-1 gate conjunction over every prerequisite row above (`P22`) | evaluate the conjunction of rows 1–18 of this table; ...
  | 20 | Gate-coverage closure (`P23`) | mechanically enumerate the `MACHINE_REQUIRES_TIER1` rows of `TABLE-PREDICATES` **other than `P23` itself**, ...
  | 21 | `S9` later-re-measurement checks (§8.7) | from `B`'s tree alone, recompute member digests, ... | ... (no predicate id, no failure code)
  ```
  Parser output: `rows naming no predicate : [21]`; `capability rows 1-18 all name >=1 predicate : True`.
- **VERDICT.** Real but **non-blocking**, because the row **count** itself agrees everywhere and nothing is left unguarded:
  - the §3.3 echo declares **21** Tier-1 gate rows; the `TABLE-TIER1-GATE` table has **21** rows; `V-14` re-counts §14.2 and compares with that echo (21); `§14.2` prose pins row 19 = single aggregate and row 20 = single closure; `P22` is named by row 19; `P23` is named by row 20. All consistent.
  - `P22`'s domain is *explicitly enumerated* (rows 1–18), so the aggregate is well-defined and non-recursive; row 21's failure is still covered by the §14.2 opening requirement ("until **every** row exists and verifies") and by the `GENERATION_B_TIER1_GATE_UNMET` code wording.
  - no required coverage property is unproven: `V-10`'s domain (all `MACHINE_REQUIRES_TIER1` predicates) is fully discharged by rows 1–20 (see §3 below).
  Recommended fix: label row 21 explicitly (e.g. "package re-measurement row") and use one consistent extent for "prerequisite row".

### Findings that are **not** material blockers

None. All four findings above are `NON_BLOCKING` under the brief's definition (none makes a normative statement false, disables a stated instrument, or leaves a required coverage property unproven).

---

## 3. Scope determinations — every requested re-derivation, with its result

### 3.1 Graph

| Question | Observed |
|---|---|
| `TABLE-NODES` row count | **12** (`S0,S1,S2,S3,S4,S7,S9,S8,S11,S12,S10,S13`) — matches §3.3 echo 12 |
| `TABLE-STAGES` row count (§4.1) | **9** (`N0`…`N8`) — matches §3.3 echo 9 |
| sub-stage row count (§4.2) | **5** (`N4a,N4b,N6a,N6b,N6c`) — matches §3.3 echo 5 |
| `TABLE-STAGES` as the §17 stable identity | §17 defines it as "the stage table **and** the sub-stage table (§4.1, §4.2)" ⇒ 14 rows if counted as one identity. Not a defect: §3.3's Stages row pins its authority to "(§4.1)" and its Sub-stages row to "the §4.2 sub-stage table", and `V-2` counts §4.1 and §4.2 separately; both echoes (9, 5) re-derive exactly. See D-2. |
| rank-group count | **10** distinct ranks `0`…`9`; identical rank assignment from §4.3 and from `TABLE-NODES`' `Rank` column (`§4.3 assignment == TABLE-NODES ranks: True`); no gaps |
| `TABLE-EDGES` row count | **28** (rows `1`…`28`, 28 distinct ordered pairs) — matches §3.3 echo 28 |
| rows violating `CONSUMER_RANK > CONSUMED_RANK` | **0** |
| self-edges (`CONSUMER == CONSUMED`) | **0** |
| duplicate ordered pairs | **0** |
| future edges (`CONSUMER_RANK < CONSUMED_RANK`) | **0** |
| edge rank cells disagreeing with §3.1/§4.3 ranks | **0** |
| edge endpoints outside the §4.3 rank set | **0** |
| mechanically enumerated equal-rank pairs | **3**: `(S1,S3)`, `(S1,S4)`, `(S3,S4)` (rank-1 group `{S1,S3,S4}`; every other rank holds exactly one node) |
| `TABLE-NONEDGES` row count | **3**; declared set == enumerated set (`declared(§4.5) == enumerated equal-rank pairs : True`; symmetric difference `[]`); each row's `RANK` cell equals the §4.3 ranks of its two endpoints; each has a non-empty independence basis |
| `S7`/`S9`/`S13` topology & self-identity across §3.1, §4.2, §4.4, §8.6, §9.1, §9.6, `V-16` | Substantively consistent: `parent(S9)=S7` (§8.2, §9.6, `V-16`, `P5a`), `parent(S13)=S9` (§9.6, `V-16`), §3.1 `S9` consumer cell names `S13` "(parent)" and `S10`, `TABLE-EDGES` row 7 `S9 ⟸ S7 PARENT_OF` (4>3) and row 28 `S13 ⟸ S7 CONTAINS_BYTES` (9>3), `N4b` seals before measurement (§4.2), `N6c` admitted-record set == the six `S10` in-edges exactly (§4.2 vs rows 22–27), `N6a`/`N6b` admitted sets == rows 11–17 / 18–21 exactly, `V-16` diff ranges == §9.6's three ranges. One wording imprecision found (FV1-03). |

### 3.2 Predicates / codes

| Question | Observed |
|---|---|
| `TABLE-PREDICATES` row count | **29** — matches §3.3 echo 29 and its own sub-identifier arithmetic (25 base numbers − 3 suffixed-only + 2 + 2 + 3 = 29) |
| `TABLE-CODES` row count | **29** — matches §3.3 echo 29 |
| predicate→code | every one of the 29 §5.2 rows names **exactly one** code defined in §13.1 (`predicates naming an undefined code : []`) |
| code→predicate | every one of the 29 §13.1 rows is named by **exactly one** §5.2 predicate (`codes defined in §13.1 but named by no §5.2 predicate : []`; `codes named by >1 predicate (many-to-one) : []`) ⇒ **strict bijection in both directions, no orphans, no many-to-one** (`bijection holds = True`) |
| duplicate code tokens / empty code cells | **0** / **0** |
| §5.2 class labels | multiset = `['MACHINE_REQUIRES_TIER1']` (all 29); labels outside the four §5.1 labels = **0** |
| §5.2 rows labelled `MACHINE_AVAILABLE_NOW` | **0** |
| §5.2 rows described as enforced | **0** (`grep -i enforc` hits no predicate row cell; hits are §5.1/§5.3 rules, `V-10`'s prohibition, and "`P16`/`P25`/`P13` **enforces** X" role statements, which are not claims that the predicate is enforced) |
| predicate `Stage` cells naming a stage absent from `TABLE-STAGES` | **0** — tokens used `{N1,N2,N3,N4a,N4b,N5,N6,N6a,N6b,N7}`; all present once §17's definition of `TABLE-STAGES` (§4.1+§4.2) is applied. See D-1. |

### 3.3 Gate closure — the `MB-B` question

| Question | Observed |
|---|---|
| Is `P22` named by a §14.2 row? | **Yes** — row **19**, `Tier-1 gate conjunction over every prerequisite row above (P22)`. Pre-freeze defect confirmed closed. |
| Is that row's result a conjunction over the other prerequisite rows? | **Yes** — row 19's machine check is "evaluate the conjunction of rows 1–18 of this table; then re-evaluate that conjunction after the result artifacts are created and before `N7`"; `P22`'s definition likewise says "every capability row 1–18 … exists and verifies" and "`P22`'s result is `all prerequisite rows pass`". Rows 1–18 are exactly the rows above row 19. |
| Is `P23`'s coverage domain non-self-referential? | **Yes** — `P23`: "Every `MACHINE_REQUIRES_TIER1` predicate of `TABLE-PREDICATES` **other than the coverage predicate `P23` itself**"; its own obligation is discharged by row 20 (which names `P23`). Row 20's method repeats the exclusion: "**other than `P23` itself**". Pre-freeze defect confirmed closed. |
| Is the aggregate/closure row ordering non-recursive (aggregate consumes only rows above it)? | **Yes** — row 19 consumes rows 1–18 (all above it) and nothing else; row 20 consumes `TABLE-PREDICATES` rows and "at least one **other** row of this table" (never itself); §14.2 prose: "`P22`'s domain excludes the aggregate and closure rows, so **no predicate is ever its own gate** and the model is **non-recursive**". `P22` is discharged by row 19 (above row 20). |
| Is `V-10` producible? Compute the set difference. | **Yes; the set difference is empty.** `MACHINE_REQUIRES_TIER1` predicates = all 29. Union of predicate ids named by `TABLE-TIER1-GATE` rows = all 29 (`count = 29`; no row names a non-existent id: `gate rows naming a NON-EXISTENT predicate id : []`). `P23`'s domain = 29 − {`P23`} = **28**. `SET DIFFERENCE (uncovered predicates) : []`. Row assignments: 1→P1; 2→P3a,P3b; 3→P2; 4→P4; 5→P5a,P5b; 6→P6; 7→P7,P8; 8→P9; 9→P10; 10→P11; 11→P12,P13; 12→P14,P15; 13→P16,P17; 14→P18a,P18b,P18c; 15→P19; 16→P20,P21; 17→P24; 18→P25; 19→P22; 20→P23; 21→(none). §14.2's claim "All 29 predicates of `TABLE-PREDICATES` are named by some row of this table" is therefore **true as written**. |
| Do §14.2 prose, `TABLE-TIER1-GATE`, `V-10`, `V-14`, `P22`, `P23` and §3.3's "Tier-1 gate rows" echo agree on one row count? | **Yes, 21.** §3.3 echo `Tier-1 gate rows = 21`; `TABLE-TIER1-GATE` = 21 rows; `V-14` = "mechanically count the rows of §14.2 and compare with §3.3's declared gate-row echo"; `§14.2` prose pins row 19 = single aggregate, row 20 = single closure, rows 1–18 = the capability/conjunction domain; `P22` names row 19; `P23` names row 20. The only residual is that the 21st row belongs to none of the prose's three categories (FV1-04), which does not disturb the count. |

### 3.4 Attribution integrity — every §3.3 derived-echo row

For each row I checked that the check named in its own `Checked by` cell performs *that* derivation, not a blanket check:

| §3.3 echo row | Declared | Checked by | Does the cited instrument perform the derivation? |
|---|---|---|---|
| Nodes | 12 | `V-1` | **Yes** — `V-1` counts the `S`-rows of §3.1 (observed 12) and compares with the node echo. |
| Conditional nodes | 0 | `V-2` | **Yes** — `V-2` counts "the conditional nodes declared in §3.2"; §3.2 declares none (observed 0). |
| Stages | 9 (`N0`…`N8`) | `V-2` | **Yes** — `V-2` counts the `N`-rows of §4.1 (observed 9) and compares with the stage echo. |
| Sub-stages | 5 | `V-2` | **Yes** — `V-2` counts the `N`-rows of §4.2 (observed 5) and compares with the sub-stage echo. |
| Rank groups | 10 | `V-3` | **Yes** — `V-3` counts distinct ranks in §4.3 (observed 10) and additionally requires every §4.4 rank value to appear in §4.3 (observed zero undeclared). |
| Dependency edges | 28 | `V-4` | **Yes** — `V-4` requires the `TABLE-EDGES` row count to equal the declared edge echo (observed 28) in addition to the rank/duplicate checks. |
| Declared non-edges | 3 | `V-6` | **Yes** — `V-6` enumerates equal-rank pairs and requires the `TABLE-NONEDGES` row count to equal the declared non-edge echo (observed 3 = 3, set-equal). |
| Predicates | 29 | `V-8` | **Yes** — `V-8` counts the `P`-rows of §5.2 (observed 29). |
| Distinct failure codes | 29 | `V-11` | **Yes** — `V-11` counts the code-rows of §13.1 by row, not token shape (observed 29 rows, 29 distinct tokens). |
| Verification checks | 21 | `V-13` | **Yes** — `V-13` counts the `V`-rows of §15 (observed `V-1`…`V-21` = 21). |
| Tier-1 gate rows | 21 | `V-14` | **Yes** — `V-14` counts the rows of §14.2 (observed 21). |
| Load-bearing machine-readable tables | 8 | `V-15` | **Yes** — `V-15` counts the rows of the §17 table directory (observed 8 rows, each naming one stable table id). |

**No §3.3 row's cited instrument fails to do the work.** No mis-attribution found in the derived-echo surface.

### 3.5 Independent sweep — dismissed false positives (explicitly *not* defects)

- **D-1 — "§5.2 Stage cells name sub-stages `N4a/N4b/N6a/N6b/N6c`, which are not rows of `TABLE-STAGES`."** **Not a defect.** §17 defines the stable identity `TABLE-STAGES` as "the stage table **and** the sub-stage table | §4.1, §4.2". Sub-stages are inside `TABLE-STAGES`; the token set difference against §4.1 ∪ §4.2 is empty.
- **D-2 — "§3.3's `Stages = 9` contradicts §17's `TABLE-STAGES` (14 rows)."** **Not material.** §3.3 scopes the authority to "(§4.1)" and gives the §4.2 sub-stage table its own row; `V-2` counts each section separately; the echoes 9 and 5 both re-derive exactly (9 + 5 = the full 14-row identity). This is a labeling nuance, not a count error.
- **D-3 — "`P13`/`P16`/`P25` are described as enforced (§12.4, §9.3, §12.3)."** **Not a defect.** Those sentences state what the predicate *enforces* ("`P25` enforces this over the generation's tracked artifacts"), not that the predicate is enforced/available. `grep -i enforc` finds no such claim inside any §5.2 row cell, and §5.3 line 400 states "none is described as enforced anywhere in this document".
- **D-4 — "§9.6 declares `parent(S13) = S9` but `TABLE-EDGES` has no `S13 ⟸ S9` row."** **Not a defect.** §4.4's closing note declares `S13`'s `PARENT_OF`/`CONTAINS_BYTES` relations to `S9`, `S8`, `S11`, `S12`, `S10` to be "package-membership and history relations declared in §9.6, not additional dependency edges"; `I-1` makes §4.4 the complete **dependency** edge set only, and `V-16` (not `V-4`) verifies the parent relations.
- **D-5 — "§12.4 says `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` is consumed by `P5a` and `P11`; `P5a` may only re-read projection members."** **Not material.** `P5a` re-reads **every projection member** from commit `B`'s object and compares it with the sealed bytes — the `CodeDirectory` is projection member 5 — so `P5a` does read the identity's pre-image bytes; `P11` reads the derived identity directly. `V-12`'s requirement (each declared field names an existing predicate/stage obligation) holds.

### 3.6 Independent sweep — items checked and found clean

- **Edge rows contradicting prose dependency statements:** the only instance is FV1-01 (`S9 ⟸ S2` type). All other prose edge citations resolve to the correct row: §12.2 "`TABLE-EDGES` row 1" → `S2 ⟸ S1 RENDERS_FROM` ✓; §3.1 `S9` row "`TABLE-EDGES` row 24" → `S10 ⟸ S9 NAMES_COMMIT` ✓; §6 `I-3` ranges match §9.6 ✓.
- **`N8` row naming a non-existent predicate id:** the §4.1 `N8` row names no predicate id; all predicate ids named anywhere in `TABLE-TIER1-GATE` exist in `TABLE-PREDICATES` (set difference empty).
- **Failure code reachable by no predicate:** **none** — the bijection is total in both directions (§3.2).
- **Echo whose declared value disagrees with its table:** **none** — all 12 §3.3 echoes re-derive exactly (§3.4), with the single labeling nuance D-2.
- **Stage-table failure codes:** every failure code listed in every §4.1 stage row (`N1`–`N8`) is a defined `TABLE-CODES` token; §13.2's many-to-many stage evaluation is declared intentional, so the unlisted `SEAL_PROJECTION_PRIVACY_VIOLATION` on the `N4` row is not a contradiction.

---

## 4. `COUNTS` (all mechanically observed from the frozen bytes)

```
subject blob         = 155c981e849fd09525917e09b3e0c0592408923b      (== git hash-object)
subject sha256       = 9e3ec6feebaf4b2ec0c0c3487b725a916bddaaad2ca2407d6b9ec35e73668c52
subject lines        = 1306                                          (== wc -l)
subject bytes        = 124081

TABLE-NODES rows                        = 12
  distinct ranks in TABLE-NODES         = 10
  rows with empty consumer cell         = 0
TABLE-STAGES(§4.1) rows                 = 9     (N0..N8)
§4.2 sub-stage rows                     = 5     (N4a,N4b,N6a,N6b,N6c)
TABLE-STAGES per §17 (§4.1+§4.2)        = 14 rows under one stable id
rank groups (§4.3)                      = 10    (ranks 0..9, contiguous, no gaps)
§4.3 ranks == TABLE-NODES ranks         = True
TABLE-EDGES rows                        = 28
  distinct ordered pairs                = 28
  rank-discipline violations            = 0
  self-edges                            = 0
  duplicate ordered pairs               = 0
  future edges                          = 0
  rank-cell vs §3.1/§4.3 mismatches      = 0
  endpoints outside §4.3 rank set        = 0
TABLE-NONEDGES rows                     = 3
  enumerated equal-rank pairs            = 3   [(S1,S3),(S1,S4),(S3,S4)]
  declared-set == enumerated-set         = True  (symmetric difference: none)

TABLE-PREDICATES rows                   = 29
  class labels outside the four §5.1     = 0
  rows labelled MACHINE_AVAILABLE_NOW    = 0
  rows described as enforced             = 0
  Stage tokens outside TABLE-STAGES      = 0
TABLE-CODES rows                        = 29
  distinct code tokens                  = 29
  duplicate code tokens                 = 0
  rows with empty cells                 = 0
predicate->code orphans                 = 0
code->predicate orphans                 = 0
many-to-one code mappings               = 0
strict predicate<->code bijection       = True

TABLE-TIER1-GATE rows                   = 21
  capability rows 1-18 naming a predicate = 18/18
  rows naming no predicate               = {21}
  MACHINE_REQUIRES_TIER1 predicates      = 29
  union of predicates named by gate rows = 29
  P23 coverage domain size               = 28   (29 - {P23})
  SET DIFFERENCE (uncovered)             = 0    (empty)
  row naming P22                         = 19
  row naming P23                         = 20
  gate rows naming a non-existent id     = 0
TABLE-VERIFICATION-CHECKS rows          = 21   (V-1..V-21)
  V-class labels outside the four §5.1   = 0    (V-21 = MACHINE_AVAILABLE_NOW, declared)
§3.3 derived-echo rows                  = 12
  echoes disagreeing with their table    = 0
  echoes whose cited instrument cannot derive them = 0
§17 table-directory rows                = 8
```

---

## 5. `VERDICT`

**`FV1_CERTIFIED`**

No material blocker was found in the graph, predicates/codes, or gate-closure scope. Explicitly:

- the pre-freeze `MB-B` defects are **genuinely corrected**: `P22` is named by `TABLE-TIER1-GATE` row 19 whose stated result is the conjunction of rows 1–18 (all above it), `P23`'s coverage domain explicitly excludes `P23` itself, the aggregate/closure ordering is non-recursive, and `V-10` is producible with an **empty** set difference over all 29 `MACHINE_REQUIRES_TIER1` predicates;
- the graph is a rank-disciplined DAG: 12 nodes, 10 rank groups, 28 edges, zero rank violations / self-edges / duplicate ordered pairs / future edges, and the declared 3 non-edges are exactly the mechanically enumerated equal-rank pairs;
- predicates and codes are a strict 29↔29 bijection with no orphans and no many-to-one;
- all 12 §3.3 derived echoes re-derive from the tables their own `Checked by` cells name.

Four defects were found and are reported as `NON_BLOCKING` (FV1-01 … FV1-04): one prose/table `EDGE_TYPE` mislabel, one self-falsifying revision-2 delta count in §13.1, one over-scoped phrase in `V-16`'s method cell, and one unclassified 21st gate row. Each is a wording/labeling defect that no predicate, failure code, gate row, verification check or coverage property depends on.

---

## 6. `NON_ACTIVITY`

Confirmed: **no implementation, no build, no signing, no probe, no network access, no download, no install, no protected-media access, and no destructive git operation** were performed in this lane. Every command was a local read of the frozen worktree (or a decompression of my own session descriptor). The only write was this single lane memo; the only git writes were the one `git add` of this path and the one `git commit` of this path on my own branch. Nothing was pushed. No child agent or background job was spawned. The scratch parser `/tmp/fv1/check.py` lives outside the repository and was not committed. At lane start `git status --porcelain` was empty; the subject spec was read and hashed only and is byte-unchanged.
