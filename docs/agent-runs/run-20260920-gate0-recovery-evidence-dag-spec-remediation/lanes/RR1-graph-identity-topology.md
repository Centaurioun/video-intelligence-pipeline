# RR1 — Graph / Identity / Topology certification (frozen candidate)

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Lane:** `RR1` · **Mode:** `REVIEW_ONLY` · **Role:** fresh independent certifier
**Scope:** graph / identity / topology — node-stage-rank-edge counts, rank discipline, non-edge completeness,
no-future-dependency, predicate/code/gate closure, `S7`→`S9`→`S13` topology, `S9`/`B` self-reference,
exact-`S8` retention, reference-class closure, edge-table completeness, no-new-architecture.
**Verdict:** **`RR1_BLOCKED`** — four material blockers (`RR1-MB-1`…`RR1-MB-4`).
**No remediation was performed.** Exactly one file was written (this memo); no canonical repo file was edited,
no git write other than `git add`/`git commit` of this single path, no push, no nested delegation, no live
probe, no build, no signing, no `codesign` invocation or mutation, no network/provider activity, no model
download, no dependency install, no protected media, no Gate promotion, no destructive Git.

---

## 1. Isolation preflight

The two absolute path values below are rendered as the placeholders **`<repo-root>`** and **`<user-home>`**,
and this substitution is **explicit and deliberate**: the spawn contract's hard prohibition forbids
transcribing a concrete local username or home-directory prefix into any file this lane writes (the class of
the predecessor run's `MB-13`). `<repo-root>` is the canonical `video-intelligence-pipeline-gate0` checkout
and `<user-home>` is the directory that contains `.dsh/`. Every other field is byte-verbatim.

```
repository_root=<repo-root>
worktree_path=<repo-root>-lanes/RR1
branch=agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RR1
base_sha=6b4ee26483ccadb399483f039d3901d00740f42a
head_sha=6b4ee26483ccadb399483f039d3901d00740f42a
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/lanes/RR1-graph-identity-topology.md
```

`head_sha == base_sha` (verified), so no `BLOCKED`-on-preflight memo is required. `git status --porcelain`
was empty at start. All commands were run with cwd `<repo-root>-lanes/RR1`.

```
$ git rev-parse HEAD                  -> 6b4ee26483ccadb399483f039d3901d00740f42a
$ git rev-parse --abbrev-ref HEAD     -> agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/RR1
$ git status --porcelain              -> (empty)
$ git rev-parse --show-toplevel       -> <repo-root>-lanes/RR1
```

**One out-of-worktree read, disclosed.** The preserved local Stage-B fixture is **not** present in this lane
worktree (`.stage-b-build/` does not exist here; the lane preflight preserved no untracked state). For the
`§8.4` measurement in §10 below this lane performed a **read-only** byte parse of
`<repo-root>/.stage-b-build/StageBSandboxRunner.app` — the same read-only inspection the revision-2 closeout
records as permitted for the parent and the `CR3` lane. No file was written under `<repo-root>`; no
`codesign`, `swift`, or build command was executed.

## 2. Effective model / reasoning — verified from my own session descriptor

| Source | Observed |
|---|---|
| own DSH session descriptor `<user-home>/.dsh/sessions/<worktree-scope>/198dde4f-785d-495e-a221-795e0200d1ff/session.v3.jsonl.zstd`, decompressed and read | `{"type":"subagent/descriptor", ... "agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}` |
| same descriptor, session record | `"origin":"subagent"`, `"delegationDepth":1`, `"parentSession":"session-b24e80aa-b6e0-45b3-a8ac-f5272bfd5c06"`, `"agentPreset":"standard"` |
| runtime `DSH_SESSION_ID` | `198dde4f-785d-495e-a221-795e0200d1ff` — matches the descriptor directory name |

**Result: `deepseek-official` / `deepseek-flash` / reasoning `high` — CONFIRMED.** No
`MODEL_VERIFICATION_BLOCKED`. No personal value is transcribed anywhere in this memo.

## 3. Subject under review — verified independently from HEAD

```
SPEC_PATH   docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
SPEC_BLOB   7778b5cf57653e9eee1ec102031096c5d9446400
SPEC_SHA256 763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179
SPEC_LINES  1251
DESIGN_RULING_PATH  docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
DESIGN_RULING_BLOB  8259d48aac1bac40878a5288fc70e95f353431ac
COORDINATOR_STATE_BLOB  d970489b68a9c28b4e44cb2ab989237ab3adb5d6
```

```
$ git rev-parse HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
                                                       -> 7778b5cf57653e9eee1ec102031096c5d9446400   MATCH
$ git hash-object <same path>                          -> 7778b5cf57653e9eee1ec102031096c5d9446400   MATCH
$ git cat-file blob 7778b5cf… | shasum -a 256          -> 763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179  MATCH
$ git cat-file blob 7778b5cf… | wc -l                  -> 1251                                      MATCH
$ git rev-parse HEAD:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
                                                       -> 8259d48aac1bac40878a5288fc70e95f353431ac  MATCH
$ git ls-tree -r HEAD | grep d970489b68a9c28b4e44cb2ab989237ab3adb5d6
   -> 100644 blob d970489b…  docs/gates/gate0/COORDINATOR_STATE.md                                       MATCH
$ git cat-file -t 1c0bc3e95ceee06935f35fae407ea01389ca9550
                                                       -> blob  (revision-2 spec, 103,775 B, 1099 lines)  MATCH
```

**All subject identifiers MATCH.** No `SUBJECT_MOVED`. The frozen spec (1251 lines), the design ruling
(256 lines), the remediation run ledger (416 lines), the revision-2 closeout (178 lines), the revision-2 spec
(blob `1c0bc3e9…`, read via `git cat-file`) and the predecessor lane memo `RB-s9-identity-s8-graph.md` were
read in full. All findings below are re-derived from the frozen bytes, not from the prompt, the ledger, the
closeout or any prior reviewer.

## 4. Method — exact instruments

A single read-only inline-Python markdown-table parser was used throughout (no file written; heredoc only).
Section slicing is by `^#{2,3} ` heading lines; a table row is any line matching `^\|` **after** the first
matching separator line `^\|[\s\-:|]+\|$`. Cell values are `line.split("|")[1:-1]`, stripped.

```bash
S=docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
# section row counts: table_rows("### 3.1" | "### 3.3" | "### 4.1" | "### 4.2" | "### 4.4" |
#                     "### 4.5" | "### 5.2" | "### 13.1" | "### 14.2" | "## 15.") -> len(rows)
# rank map from §4.3:  re.finditer(r'`(\d+)`:\s*((?:`S\d+`(?:,\s*)?)+)', §4.3 prose)
# edge validation:     per §4.4 row c: int(c[4]) > int(c[5]); c[1]!=c[2]; (c[1],c[2]) unique;
#                      node_rank[c[1]]==int(c[4]) and node_rank[c[2]]==int(c[5]); c[4],c[5] in rank_set
# equal-rank pairs:    itertools.combinations over byrank groups built from §3.1 rank cells
# predicate->code:     pred_id=c[0].strip("*`"); failure_code=c[4].strip("`")
# §14.2 coverage:      re.finditer(r'`(P\d+[a-c]?)`', prerequisite_cell) per §14.2 row
# consumer vs edges:   cell_cons[n]=set(re.findall(r'`(S\d+)`', c[7])) vs {C : (C,n) in §4.4}
# invariants:          re.findall(r'\*\*(I-\d+)\*\*', §6 body)
grep -n 'declares no conditional node' $S
grep -n 'transform\|N8` row\|P22\|P23' $S
```

The fixture parse used only `struct`/`hashlib`/`re` over the Mach-O `LC_CODE_SIGNATURE` superblob
(`0xfade0cc0`) and the retained `Entitlements` blob; no `codesign` was executed.

---

## 5. Scope item 1 — re-derived count table vs §3.3's declared echo

| Quantity | §3.3 echo | Re-derived | Instrument | Verdict |
|---|---|---|---|---|
| Nodes (§3.1 rows) | 12 | **12** (`S0,S1,S2,S3,S4,S7,S9,S8,S11,S12,S10,S13`) | table-rows §3.1 | MATCH |
| Conditional nodes (§3.2) | 0 | **0** (§3.2 has no table; text: "This revision declares no conditional node") | `grep -n 'declares no conditional node'` (line 182) | MATCH |
| Stages (§4.1 rows) | 9 | **9** (`N0`…`N8`) | table-rows §4.1 | MATCH |
| Sub-stages (§4.2 rows) | 5 | **5** (`N4a,N4b,N6a,N6b,N6c`) | table-rows §4.2 | MATCH |
| Rank groups (§4.3) | 10 (ranks `0`…`9`) | **10** (`0..9`) | §4.3 prose rank map | MATCH |
| Dependency edges (§4.4 rows) | 28 | **28**, 28 distinct ordered pairs | table-rows §4.4 | MATCH |
| Declared non-edges (§4.5 rows) | 3 | **3** | table-rows §4.5 | MATCH |
| Predicates (§5.2 rows) | 29 | **29** (`P1,P2,P3a,P3b,P4,P5a,P5b,P6…P17,P18a,P18b,P18c,P19…P25`) | table-rows §5.2 | MATCH |
| Distinct failure codes (§13.1 rows) | 29 | **29**, 29 unique tokens | table-rows §13.1 | MATCH |
| Indexed invariants (§6) | 12 (`I-1`…`I-12`) | **12** | `\*\*(I-\d+)\*\*` over §6 | MATCH |
| Verification checks (§15 rows) | 21 (`V-1`…`V-21`) | **21** | table-rows §15 | MATCH |
| Tier-1 gate rows (§14.2 rows) | 20 | **20** | table-rows §14.2 | MATCH |
| Load-bearing machine-readable tables (§17) | 6 | **6** (28-edge §4.4, 3-non-edge §4.5, 29 predicates §5.2, 29 codes §13.1, 20-row gate §14.2, 21 checks §15) | §17 enumeration | MATCH |

**POSITIVE_CONFIRMATION:** every one of the 13 declared echoes in §3.3 equals its re-derived count from the
table it names. The §3.3 echo discipline itself holds. (Note: the run ledger's own battery, §11, records
`tier-1 gate rows = 21` against the spec's 20 — a ledger-side staleness, the spec is self-consistent.)

## 6. Scope item 2 — rank discipline (`V-4`, `V-5`)

All 28 §4.4 rows were re-validated individually. For every row:

- `CONSUMER_RANK > CONSUMED_RANK` — **0 violations**;
- `CONSUMER != CONSUMED` — **0 violations**;
- no repeated ordered pair — **28/28 distinct**;
- both rank cells are members of the §4.3 rank set `{0..9}` — **0 violations**;
- **both rank cells equal the §3.1 rank of the named node** — 0 disagreements;
- every `CHECK` cell is `PASS` — 0 exceptions;
- no equal-rank edge exists — 0 (consistent with §4.5 `I-2`).

Consumers are exactly `{S2,S7,S8,S9,S10,S11,S12,S13}`; consumed are exactly
`{S0,S1,S2,S3,S4,S7,S8,S9,S11,S12}`. `S13` is a consumer only (rank 9, terminal). **POSITIVE_CONFIRMATION.**

## 7. Scope item 3 — non-edge completeness (`V-6`)

Equal-rank groups from §3.1 ranks: `0:{S0}`, `1:{S1,S3,S4}`, `2:{S2}`, `3:{S7}`, `4:{S9}`, `5:{S8}`,
`6:{S11}`, `7:{S12}`, `8:{S10}`, `9:{S13}`. Enumerated unordered equal-rank pairs:
`(S1,S3), (S1,S4), (S3,S4)` = **3**. §4.5 declares exactly those three, once each.

**Set equality: TRUE. missing = `[]`. extra = `[]`. 0 declared non-edges are §4.4 edges.**
`§4.3` membership also agrees with `§3.1` rank cells for all 12 nodes. **POSITIVE_CONFIRMATION.**

## 8. Scope item 4 — no future dependency (`I-7`)

Every §4.4 edge strictly decreases rank, so no artifact's bytes depend on a later rank; rank is a strict total
order and the graph is a DAG by construction (§4.6). The three sub-stage permitted/forbidden record sets were
also checked against rank order and all respect it:

- `N6a` (`S11`, rank 6) may record `S1,S2,S3,S4,S7,S8,S9` (ranks 1,2,1,1,3,5,4 — all `< 6`); must not record
  `S10` (8) or `S12` (7) — correct;
- `N6b` (`S12`, rank 7) may record `S1,S2,S8,S11` (1,2,5,6); must not record `S10` (8) — correct;
- `N6c` (`S10`, rank 8) may record `S0,S7,S8,S9,S11,S12` (0,3,5,4,6,7); must exclude itself and `S13` (9) —
  correct.

`I-7`'s finer-than-stages claim is exercised: `S2 ⟸ S1` inside `N2` is declared (edge 1) and `S2` has no
dependency on `S3` (§12.2). **POSITIVE_CONFIRMATION.**

## 9. Scope item 5 — predicate/code closure and gate-row coverage → **`RR1-MB-1`**

**Predicate ↔ code closure (`V-7`) is exact.** 29 §5.2 rows name exactly one §13.1 code each; 29 §13.1 codes
are each named by exactly one §5.2 row; 0 codes with no predicate; 0 codes named twice; 0 predicate codes
undefined in §13.1. Both directions are 1:1 and the row counts are equal (29 = 29). `V-9`'s positive clauses
are also confirmed: **0 duplicate code tokens**, and every code's `Evaluated at`, `Reachable because` and
`Resulting branch` cells are non-empty. **POSITIVE_CONFIRMATION** — except `V-9`'s explanatory parenthetical,
which is false; see `RR1-MB-4` below.

**Gate-row coverage is NOT closed.** Instrument: for each `P` row of §5.2, does its identifier appear in the
`Prerequisite` cell of any §14.2 row?

```
§14.2 prerequisite cells name: P1 P2 P3a P3b P4 P5a P5b P6 P7 P8 P9 P10 P11 P12 P13 P14 P15
                               P16 P17 P18a P18b P18c P19 P20 P21 P23 P24 P25      (28 of 29)
predicates NOT named by any §14.2 row: ['P22']
§14.2 row 20 prerequisite cell: '`S9` later-re-measurement checks (§8.7)'   (names no predicate — lawful)
`grep -n 'P22' $S` -> line 385 (§5.2 row), line 1075 (§14.2 prose).  0 hits inside §14.2 rows.
```

`P22` is **Tier-1 gate** (`GENERATION_B_TIER1_GATE_UNMET`) — the gate predicate itself. It is named by no
§14.2 row. The frozen text nevertheless asserts universal coverage in four places:

- §5.2 `P23`: "Every `MACHINE_REQUIRES_TIER1` predicate of this table is named by at least one §14.2 row";
- §14.2 prose: "Every `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by at least one row";
- §14.2 row 19: machine check "mechanically require **every** `MACHINE_REQUIRES_TIER1` predicate of §5.2 to
  be named by at least one row of this table", expected "zero unguarded predicates";
- §15 `V-10` (`DOCUMENT_CHECK`): "every `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by ≥1 §14.2 row",
  expected "zero unguarded".

Consequences, all mechanical:

1. the universal claim is **false of the frozen tables** (28/29); `§14.2`'s own rule "a predicate that no row
   names is a capability with no gate, and the check fails closed on it" therefore fires on `P22`;
2. §13.1 defines `GATE_COVERAGE_INCOMPLETE` as exactly "a `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named
   by no §14.2 row" with branch "Generation B blocked" — that condition is **statically true**, so the Tier-1
   gate can never be satisfied by any future implementation (the tables are frozen; implementation cannot add
   a row to §14.2). The gate is an **unsatisfiable instrument**;
3. `V-10`, a `DOCUMENT_CHECK` that §15 declares executable against this document's own text, **cannot reach
   its stated expected result** on the frozen candidate;
4. §14.2's prose additionally mis-attributes the coverage clause: it says "`P22`'s gate-coverage clause", while
   §5.2 assigns gate-coverage to `P23` and row 19 cites `P23`. Whichever predicate the coverage row is read as
   guarding, the identifier in the row is `P23` and `P22` has no row;
5. this is a **regression**: in revision 2 the analogous combined predicate `P26` ("Tier-1 gate. Every §13.2
   prerequisite exists and verifies, **and** every `MACHINE…`") **was** named by §13.2 row 23
   ("Authoritative vocabulary and gate-coverage closure (`P26`)"), and the predecessor lane re-derived
   `26/26 named, 0 unguarded`. Revision 3 split `P26` into `P22`+`P23` and named only `P23`.

**`CLASS = MATERIAL_BLOCKER` (`RR1-MB-1`).** Category: false normative statement / broken closure /
unsatisfiable instrument / self-contradiction. It is in this lane's scope (predicate/gate closure). Minimum
correction (not performed): one clause — exclude the gate predicates themselves from the coverage domain in
`P23`, §14.2 prose, §14.2 row 19 and `V-10` (e.g. "…every `MACHINE_REQUIRES_TIER1` predicate of §5.2 other
than `P22` and `P23`…") — **or** name `P22` in row 19. The parent's ledger §11 records the exact opposite
check as `PASS` ("predicates named by ≥1 gate row | 29/29 | PASS"), so this defect survived the static battery
unrecorded.

### 9.1 `V-9`'s digit-token parenthetical is false → **`RR1-MB-4`**

`V-9` (§15, line 1149) states: "**This check counts by row, not by token shape: exactly one code token in this
revision contains a digit**, so a token-shape scan over-counts and must never be used as the count
instrument." Measured over the 29 §13.1 code rows:

```
awk 'NR>=977 && NR<=1006' $S | grep -o '^| `[A-Z0-9_]*`' | grep '[0-9]'
  | `S8_NOT_RETAINED_EXACTLY`          <- digit '8'
  | `GENERATION_B_TIER1_GATE_UNMET`    <- digit '1'
=> 2 digit-bearing code tokens, not 1
```

The parenthetical is a **stale literal introduced by this revision's own vocabulary change**: revision 2's
`V-9` said "(one code contains digits)", which was true there (`GENERATION_B_TIER1_GATE_UNMET` only);
revision 3 added the code `S8_NOT_RETAINED_EXACTLY`, so the same sentence became false while the run ledger
asserts three times that `V-9` "keeps the **true** digit parenthetical" (ledger lines 162, 182, 198). The
`MB-2` remediation's own stated goal was that "a stale literal can no longer falsify a verification row"; this
is a residual stale literal in a `DOCUMENT_CHECK` row of §15.

**`CLASS = MATERIAL_BLOCKER` (`RR1-MB-4`).** Category: false normative statement (a false count claim inside a
normative verification row) — the same record-honesty class this run itself accepted as material in `MB-2`.
Minimum correction (not performed): "exactly one" → "exactly two", i.e. `S8_NOT_RETAINED_EXACTLY` and
`GENERATION_B_TIER1_GATE_UNMET`. `V-9`'s operative instruction (count by row, never by token shape), its
method and its expected result (`zero duplicates; zero empty cells`) remain correct and the check still
passes; only the explanatory count is wrong.

## 10. Scope items 6, 7, 8 — topology, `S9`/`B` self-reference, exact-`S8` retention

### 10.1 `S7` → `S9` → `S13` topology — POSITIVE_CONFIRMATION

- `parent(S9) = S7`: §9.6 ("`S13` is a pure-addition descendant with `parent(S9) = S7` and
  `parent(S13) = S9`"), §8.2 ("commits it as **commit `B`** with `parent(B) = S7`"), §4.4 row 7
  (`S9 ⟸ S7 PARENT_OF`), `P5a`, `V-16`. Re-derived: present.
- `parent(S13) = S9`: §9.6, §4.1 `N7` ("Commit `S13` `EVIDENCE_PACKAGE`, parent `S9`"), `V-16`. Present.
- **All three additive hops are stated**: `S7..S9`, `S9..S13` **and** `S7..S13` — in `I-3` (§6), `P21` (§5.2),
  §9.6 and §14.2 row 16 ("per-hop diffs `S7`..`S9`, `S9`..`S13`, `S7`..`S13`"); `V-16` checks all three.
  Re-derived: 3 distinct hop spellings each, all present.
- **Modification-in-`S9`-restored-in-`S13` case is stated explicitly**: `I-3` — "`git diff
  --diff-filter=MDRT --name-only` is empty for `S7`..`S9`, `S9`..`S13` **and** `S7`..`S13`, so a modification
  in `S9` restored in `S13` is still caught"; §9.6 — "No modification, deletion, rename or type-change of a
  pre-build or sealed path is allowed at either hop." Re-derived: present.

### 10.2 `S9` / `B` self-reference (hash fixed point)

| Value | May a path inside `B`'s tree carry it? | Frozen-text position | Verdict |
|---|---|---|---|
| `B`'s own commit SHA | **No** — fixed point | §8.2, §8.6 item 1, §3.1 digest-homes paragraph, `P5b`, code `SEAL_IDENTITY_HOME_INCOMPLETE` | CORRECT (see `RR1-NB-4` for one cell-wording residue) |
| `B`'s own tree SHA | **No** — every path in `B`'s tree is an entry of that tree | §8.6 item 1, `I-7`/§3.1 paragraph ("such an artifact would have to contain the hash of the commit or tree containing it, which has no fixed point"), §1.1 row 7 | CORRECT |
| a blob id that only becomes known after `B` exists (`blob_id(identity.json)` itself, or an aggregate member-blob-id list including it) | **No** | §8.2 ("`identity.json` … cannot carry its own blob id"), §3.1 paragraph, `P5b` | CORRECT |
| the blob ids of retained members 1–7, `codeLimit`, page size, slot/elided digests, bundle identifier, authority tuple, `parent(B)`=`S7`, projection path list | **Yes** — all computable before `B` exists | §8.2 field list, §8.3 row 8 | CORRECT |

The post-seal values have their **unique DAG-artifact home in `S10`** (rank 8 > rank 4), created after `B`
exists: §8.2, §8.6, §3.1 paragraph, §1.1 row 7, `P5b`, §4.2 `N6c` (S10 "may record … `S9` (commit SHA, tree
SHA, member blob ids)"), §4.4 row 24 (`S10 ⟸ S9 NAMES_COMMIT`). A **secondary, non-graph recording surface**
(the tracked run ledger) is also declared in §8.2/§8.6/§3.1 — recorded as `RR1-NB-4`, not a fixed-point issue.
**The fixed-point argument in §8.6 is correct.**

### 10.3 Exact `S8` retention — load-bearing surfaces, and one residual contradiction → **`RR1-MB-3`**

Confirmed present and consistent:

- **exact retention required and bound**: §8.4 ("The load-bearing model is exact-byte retention. `S8`'s
  **exact bytes** are written at `N5` and retained byte-exact in `S13`'s tree; they are **not** a member of
  commit `B`"), `P8` (failure code `S8_NOT_RETAINED_EXACTLY`), §8.7 Class
  `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES` (lists "the **retained exact `S8` bytes** and their
  `sha256`"), `N8` rows 7 and 20;
- **B1 evaluated on the retained bytes**: `P7`, §10.2 ("`B1` is evaluated on the **verifier-derived**
  extraction"), §8.4 part 1 ("Re-measurement of B1 is a `sha256` over the **retained** bytes, not a
  re-derivation"), §8.4 part 2 (`parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`);
- **transformation absent from the named load-bearing gates**: predicates (`P7`, `P8` name no transform step),
  failure codes (no code names a transform condition), `N8` rows 7 and 20 (row 20: "re-measure the **retained
  exact `S8` bytes** and their digest"), verification checks (no §15 row requires a `S8` derivation), the §11
  byte-discipline table ("Payload→`S8` transformation | **optional extra evidence**; `MATCHED` on one fixture
  only"), §8.7 Class I (the phrase "re-derivation of `S8` from the retained payload" is expressly not used),
  and §8.4's `OPTIONAL / EXTRA` paragraph ("it is **NOT** required by `N8` … **NOT** required for later B1
  re-measurement … **NOT** a Generation-B gate").

**Residual contradiction.** §8.4's *normative definition* of `S8_VERIFIER_EXTRACTION_BYTES` still reads:

> "the whitespace-stripped `<?xml`…`</plist>` slice plus **one** trailing newline, **derived at `N5` from the
> retained payload re-read from commit `B`'s tree**."

This contradicts (i) the immediately following "exact-byte retention" sentence, (ii) `P8`'s "The payload-to-`S8`
**transformation** is not required by this predicate and is not a gate", (iii) §8.4's own "OPTIONAL / EXTRA …
no algorithm is frozen by this specification", and (iv) §8.7's claim that the phrase describing derivation
from the retained payload "is not used in this revision".

It is also **measurably unsatisfiable as written**. Read-only fixture measurement (instrument: `struct` parse
of `LC_CODE_SIGNATURE` → superblob `0xfade0cc0` len 7248 count 5 → `Entitlements` blob `0xfade7171` len 811;
payload = `blob[8:]` = 803 B):

```
sha256(Entitlements blob 811 B) = 6938bd9834be809d1122571ddcf4281e84fc8d94c6cdbb7ca2f55480aff1b91a
sha256(payload 803 B)           = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1   (== §8.4)
payload contains "http://www.apple.com/DTDs"  -> True      ;  "...https://..." -> False
whitespace-strip only from the retained payload + one newline:
        767 B, sha256 = 5427f0637ed39aa2bd5f95e6917da74ae24fff16c4a9176c791cd9651d6f6545
http->https rewrite + whitespace collapse from the retained payload + one newline:
        768 B, sha256 = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4   == B1 constant
```

So the derivation the definition names produces **767 B / `5427f063…`**, not the 768 B / `c6e5d058…` B1
constant; the step that does reproduce it (`http://` → `https://`) appears **only** inside the paragraph the
spec declares `NON_LOAD_BEARING` / optional. On the definitional reading, B1 would **fail closed on an honest
bundle** — the exact failure mode §8.4's own risk note warns against. Independent of the fixture, the
document is self-contradictory about whether producing `S8` requires a payload transformation.

**`CLASS = MATERIAL_BLOCKER` (`RR1-MB-3`).** Category: self-contradiction / false normative statement
(and, on the definitional reading, an unsatisfiable instrument in the `N5` step). Minimum correction (not
performed): state that `S8` is **captured** at `N5` by the verifier's operational extraction and retained
byte-exact, and delete the "derived … from the retained payload" clause from the definition — the disposition
the predecessor lane's `MB-6-FIX` item requested and which the frozen text did not apply.

## 11. Scope items 9, 10, 11 — reference classes, edge-table completeness, no-new-architecture

### 11.1 Reference-class closure (`P19`, `V-17`) — POSITIVE_CONFIRMATION

- **Four reference classes declared** (§9.4): `PATH_REFERENCE`, `FILE_BLOB_REFERENCE`,
  `COMMIT_OBJECT_REFERENCE`, `AUTHORITY_DESIGN_RECORD_REFERENCE` — 4/4, each with its own resolution
  mechanism.
- **Four resolution arms declared**: (a) a path present in `S13`'s tree; (b) a tracked repository path that
  already existed at `S7`, resolved by `git hash-object` against the tree blob id; (c) a commit-object identity
  resolved from the object database and reachable from a durable ref; (d) the authority design-record
  reference by the full §7.2 tuple.
- **No rule resolves a commit SHA as a file path**: `COMMIT_OBJECT_REFERENCE` states "**A commit SHA is never
  resolved by `git ls-files`; it is not a file**"; arm (c) is object-database based; `V-17` checks exactly this.
- The universal "everything must exist in `S13`" rule is deliberately **not** asserted, and §9.5 exempts
  `COMMIT_OBJECT_REFERENCE` from path resolution and routes the design record to arm (d). Consistent.

### 11.2 Edge-table completeness (`I-1`, `I-2`) — §4.4 is the sole graph, but → **`RR1-MB-2`**

**POSITIVE part.** §4.4 is titled "the sole graph of record" and states "No dependency may be inferred from
prose; no dependency exists that is not listed here." The one declared-but-unlisted relation family — `S13`'s
`PARENT_OF`/`CONTAINS_BYTES` relations to `S9`, and `CONTAINS_BYTES` to `S8`, `S11`, `S12`, `S10` — is
**explicitly declared as non-dependency** rather than silently omitted: "those are **package-membership and
history relations declared in §9.6**, not additional dependency edges, and they are deliberately **not** rows
of this table". §9.6 declares the same membership ("`S8`, `S11`, `S12` and `S10` are committed into `S13`'s
tree as new paths"). No other prose-only dependency exists.

**BROKEN part.** §3.1's `Identity / digest home` cells for three nodes contradict every other declaration of
the same homes and imply dependency relations that §4.4 does not list:

| §3.1 row | Home cell says | Contradicted by |
|---|---|---|
| `S2` | "bytes pinned in `S7`; **digest in `S10`**; sealed-payload binding in `S9`" | §4.2 `N6c` (S10 "may record `S0`, `S7`, `S8`, `S9`, `S11`, `S12`" — S2 excluded); §4.4 rows 22–27 (no `S10 ⟸ S2`); §3.1's own digest-homes paragraph ("`S1`…`S4` … the verifier computes their digests at `N5` and **records them in `S11`**"); `P18c`/§14.2 row 14 (S11 records the anchored digests); the row's own consumer cell, which omits `S10` |
| `S3` | "bytes pinned in `S7`; **digest in `S10`**" | same four |
| `S4` | "bytes pinned in `S7`; **digest in `S10`**" | same four |

The `S1` row says "digest recorded in `S11`" and matches §4.4 row 11, so the table is not merely abbreviated:
it is internally inconsistent, and it falsifies the bold rule stated in the same section — "**Digest homes are
single-valued.**" Two different homes (`S10` in the cells, `S11` in the paragraph) are declared for the same
three values. Revision 2's §3.1 cells said `S11` for all three, so the defect was **introduced by this
revision's edit**, and it re-opens the class of the previously `INTEGRATED` finding `G-3` ("§3.1's
identity/digest-home column was not closed against §4.4"), whose recorded closure — "§3.1 gains a
**named-consumer** column; `V-12` checks consumer closure" — does not hold: `V-12`'s stated method checks only
that a node "names ≥1 consumer in its own row" and never compares a home cell with §4.4, so it cannot detect
either this defect or the three consumer-cell omissions recorded as `RR1-NB-3`.

**`CLASS = MATERIAL_BLOCKER` (`RR1-MB-2`).** Category: self-contradiction / unrealizable identity home
(`S10` is forbidden by `N6c` from recording `S1`–`S4` and has no edge to them, while §4.4 is the sole graph of
record) / false normative statement (single-valuedness). Minimum correction (not performed): change the three
cells to `S11` (as revision 2 had them), and extend the home-cell check the predecessor listed as `R8`.
Reported under scope items 1, 7 and 10.

### 11.3 No new architecture (`§2.1`, `§2.2`, `§17`)

- **A′ is unaltered.** Rev-2 §2 and rev-3 §2.1/§2.2 both define the object as the **privacy-reduced
  projection** of the signed build output committed as `B`, absorbed by `S9`, and `DR-5`/`OD-9` retains the
  identical scope sentence. The only text difference in the A′ label is the anchor term
  ("`CDHash`-anchored" → "`CodeDirectory`-anchored"), which names the same anchor object that §8.5 pins as
  `sha256(CodeDirectory)`; this is a terminology refinement, not an architectural change. `DR-1`…`DR-9` keep
  `OD-1(a)`, B1 retained and mandatory, Tier-1 enforcement, and the minimization-only projection.
- **No node, edge or rank added.** `git cat-file`-derived set diff of §4.4: revision 2 **38** edges →
  revision 3 **28** edges; **exactly 10 removed and 0 added**; the removed set is entirely `OD-1(b)`
  machinery (`S10/S11 ⟸ S5`, `S12 ⟸ S6`, `S6 ⟸ S5`, `S3 ⟸ S5`, and the package edges `S13 ⟸ S8/S9/S10/S11/S12`,
  the last five now declared as package-membership non-dependencies in §9.6). Nodes 14 → 12 (`S5`, `S6`
  removed, none added); rank set unchanged at `0`…`9` with two members removed (`S5`, `S6`); 0 new ranks.
- **Predicates and codes: additions are under-declared.** Codes 33 → 29: **11 removed, 7 added** (net −4). The
  §13.1 "**Added in this revision**" paragraph names only **3** of the 7 (`AUTHORITY_ECHO_MISMATCH`,
  `AUTHORITY_CONSUMPTION_NOT_RECORDED`, `RAW_DISCOVERY_RETAINED`); `SEAL_IDENTITY_HOME_INCOMPLETE`,
  `S8_NOT_RETAINED_EXACTLY`, `GATE_COVERAGE_INCOMPLETE` and `ENVELOPE_REFERENCE_NOT_ACCEPTED` are introduced
  without being declared as additions and without a stated replacement. §17 states the revision "removes …
  **twelve** failure codes" while exactly **11** are removed. Recorded as `RR1-NB-1`; the §17 prospective rule
  ("must not add … without naming what it replaces") is forward-looking and no addition alters A′.

## 12. Findings register

| ID | Class | Finding | Scope item |
|---|---|---|---|
| `RR1-MB-1` | **MATERIAL_BLOCKER** | Gate-coverage closure is false: 28/29 `MACHINE_REQUIRES_TIER1` predicates are named by a §14.2 row; `P22` (the Tier-1 gate predicate) is named by none, while `P23`, §14.2 prose, §14.2 row 19 and `V-10` assert universal coverage. `GATE_COVERAGE_INCOMPLETE`'s defining condition is statically true → the Tier-1 gate is unsatisfiable as frozen; `V-10` cannot reach its expected result; §14.2 prose attributes the clause to `P22` while row 19 cites `P23`; regression from rev-2 (26/26). | 5 |
| `RR1-MB-2` | **MATERIAL_BLOCKER** | §3.1's `S2`, `S3`, `S4` home cells place their digest in `S10`, contradicting §3.1's "digest homes are single-valued" paragraph and `S1`'s cell (`S11`), §4.2 `N6c` (S10 may not record `S1`–`S4`), §4.4 (no such edge; §4.4 is the sole graph of record), `P18c`/§14.2 row 14 (S11 records anchored digests) and each row's own consumer cell. Re-opens the `G-3` class; `V-12` cannot detect it. | 1, 7, 10 |
| `RR1-MB-3` | **MATERIAL_BLOCKER** | §8.4's normative definition of `S8_VERIFIER_EXTRACTION_BYTES` still says the bytes are "derived at `N5` from the retained payload", contradicting §8.4's exact-byte-retention model, `P8`, §8.4's `OPTIONAL/EXTRA` no-frozen-algorithm paragraph and §8.7's non-use claim. Measured, the named whitespace-only derivation from the retained payload yields 767 B / `5427f063…`, not the 768 B / `c6e5d058…` B1 constant; the step that does is declared non-load-bearing. | 8 |
| `RR1-MB-4` | **MATERIAL_BLOCKER** | §15 `V-9` asserts "exactly one code token in this revision contains a digit"; measured, **two** do (`S8_NOT_RETAINED_EXACTLY` with `8`, `GENERATION_B_TIER1_GATE_UNMET` with `1`). The parenthetical was true in revision 2 and became false when revision 3 added `S8_NOT_RETAINED_EXACTLY`; the ledger nevertheless claims three times that `V-9` "keeps the true digit parenthetical". A false count claim inside a normative verification row — the same record-honesty class as `MB-2`. `V-9`'s method and expected result remain correct. | 1, 5 |
| `RR1-NB-1` | NON_BLOCKING | §13.1's "Added in this revision" names 3 of 7 codes new against revision 2; §17's "twelve failure codes" removed is 11 (33 → 29 = 11 removed, 7 added). | 11 |
| `RR1-NB-2` | NON_BLOCKING | §1.1 carries stale revision-2 cross-references: `§7.6` and `§11.4` do not exist in revision 3 (sections `7.1`–`7.4`, and §11 has no subsections); `§9.1` is cited as the ruling-home authority path where revision 3's authority path is §7.2 and `§9.1` is "Pre-build anchor `S7`"; row 8 cites "`N8` row 22" where §14.2 has 20 rows; row 7 cites `P9` for the post-seal identity home where the predicate is `P5b` (`P9` is "Baseline application completeness"). | 8, 11 |
| `RR1-NB-3` | NON_BLOCKING | §3.1's consumer cells omit three consumers that §4.4 declares (`S2` omits `S8`; `S7` omits `S11`; `S9` omits `S11`). The normative rule is "≥1 named consumer", so this is not a stated-rule violation, but `V-12`'s "consumer closure" cannot detect it — the ledger's `G-3` closure is weaker than recorded. | 7, 10 |
| `RR1-NB-4` | NON_BLOCKING | §3.1's `S9` home cell attaches "the CodeDirectory identity class" to "recorded forward in `S10`", whereas §8.6 and §12.4 place it in the seal's `identity.json` inside `B` (lawful — it is pre-`B`-computable, so no fixed point is created). Separately, the post-seal values have their unique DAG-artifact home in `S10` **plus** a declared secondary recording surface (the tracked run ledger), so "exactly one declared home" holds for the graph artifact home, not literally for all declared recording surfaces. | 7 |

## 13. `NOT_OBSERVED` register

| Item | State |
|---|---|
| Commit `B` / `S9` instance | **`NOT_OBSERVED` — does not exist.** No `S9` artifact, no `identity.json` anywhere (`git ls-files \| grep -i 'identity\.json'` → empty) |
| `S8`, `S10`, `S11`, `S12` instances; commit `E` / `S13` | **`NOT_OBSERVED` — do not exist** |
| `S0`…`S4`, `S7` instances for this design | **`NOT_OBSERVED` — no generation has run** |
| Any runtime `PASS` for any `MACHINE_REQUIRES_TIER1` predicate or check | **NOT CLAIMED and `NOT_OBSERVED`.** `V-16` and every Tier-1 row are unexecuted |
| The `identity.json` 759 B / 17-field / 70,154 B-compressed figures (§8.3) | **`NOT_OBSERVED`** — no instance exists; figures not re-derivable |
| CMS blob bytes, `signingTime`, certificate chain, leaf common name, email address | **`NOT_OBSERVED` by design** (elided in A′) |
| Team-identifier and bundle-identifier values | **NOT TRANSCRIBED.** Only structural shapes were touched; no personal or signing value appears in this memo |
| Any build, signing, `codesign` invocation/mutation, `swift build`, live probe, network/provider call, model download, dependency install, Gate promotion, destructive Git, push, nested delegation | **NOT PERFORMED.** Tooling was read-only (`git`, `grep`, inline `python3` `re`/`hashlib`/`struct`/`itertools`) |
| A second independent fixture for the payload→`S8` transformation | **`NOT_OBSERVED`** — one fixture only, as §8.4 itself limits |

## 14. Verdict

**`RR1_BLOCKED`.**

- Scope item 1 (**counts**): §3.3's 13 declared echoes all re-derive equal, and the 29 code rows are unique and
  non-empty — **PASS**; `V-9`'s digit-token parenthetical is a false count claim **BLOCKED** (`RR1-MB-4`).
- Scope item 2 (**rank discipline**): **PASS** — 0 violations across all 28 rows.
- Scope item 3 (**non-edge completeness**): **PASS** — set equality, 0 missing, 0 extra.
- Scope item 4 (**no future dependency**): **PASS** — all edges strictly decreasing; all three sub-stage record
  sets respect rank order.
- Scope item 5 (**predicate/code/gate closure**): predicate↔code 1:1 **PASS**; gate-row coverage **BLOCKED**
  (`RR1-MB-1`); `V-9`'s explanatory count **BLOCKED** (`RR1-MB-4`).
- Scope item 6 (**`S7`→`S9`→`S13` topology**): **PASS** — both parents and all three hops, including the
  modification-in-`S9`-restored-in-`S13` case.
- Scope item 7 (**`S9`/`B` self-reference**): **PASS** — the fixed-point argument is correct; no path inside
  `B` may carry `B`'s own commit SHA, tree SHA or a post-`B` blob id; unique graph home `S10` (rank 8). One
  cell-wording residue (`RR1-NB-4`).
- Scope item 8 (**exact `S8` retention**): retention/B1 model **PASS** and the transformation is absent from
  every named load-bearing gate; **BLOCKED** on §8.4's residual payload-derivation definition (`RR1-MB-3`).
- Scope item 9 (**reference-class closure**): **PASS** — 4 classes, 4 arms, no commit SHA resolved as a path.
- Scope item 10 (**edge-table completeness**): §4.4 sole graph and `S13` membership declared non-dependency
  **PASS**; **BLOCKED** on the unlisted `S10 ⟸ S2/S3/S4` relations implied by §3.1 (`RR1-MB-2`).
- Scope item 11 (**no new architecture**): **PASS on A′** — A′ is unaltered; 0 nodes, 0 edges, 0 ranks added
  (10 edges removed, 0 added); predicate/code additions are under-declared (`RR1-NB-1`).

**Four material blockers → `RR1_BLOCKED`.** No remediation was performed in this lane; the corrections above
are stated as minimum-correction pointers only. No runtime `PASS` is claimed anywhere; no push was performed.
