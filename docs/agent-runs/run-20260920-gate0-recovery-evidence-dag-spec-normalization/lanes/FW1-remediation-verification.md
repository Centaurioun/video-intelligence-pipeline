# FW1 — wave-2 final-review certifier lane: remediation verification + independent deterministic battery

## 1. Header

| Field | Value |
|---|---|
| Lane | `FW1` — wave-2 final-review certifier (remediation verification) |
| `FROZEN_BASE_SHA` | `2d21685795822c23157a234614d7d5bf0245ff2e` |
| Worktree | `/tmp/g0norm/FW1` (git worktree of `video-intelligence-pipeline`) |
| Branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FW1` |
| Effective model / reasoning (**observed from my own session descriptor**) | `agentProvider: "deepseek-official"`, `agentModel: "deepseek-flash"`, `agentReasoningEffort: "high"` — read from `~/.dsh/sessions/…/560ad084-b41d-44cc-9861-0c624199e678/session.v3.jsonl.zstd`, record `{"type":"subagent/descriptor",…"data":{"version":3,"mode":"continuable","provider":"spawn","label":"FW1 remediation verification","agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}}`. Assigned `deepseek-flash / high`; **VERIFIED EFFECTIVE, matches assignment**. |
| Mode | **`REVIEW_ONLY`.** I edited nothing except this memo. One `git add` + one `git commit` of this single file on this branch. No push. No children spawned. No repository file outside the write set was created, modified or deleted. My own check script lives outside the repository at `/tmp/fw1_battery.py`. |
| Write set | `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/FW1-remediation-verification.md` (exactly one path) |

### Verified subject identity

```
$ git -C /tmp/g0norm/FW1 rev-parse HEAD
2d21685795822c23157a234614d7d5bf0245ff2e                      # == FROZEN_BASE_SHA
$ git -C /tmp/g0norm/FW1 rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FW1
$ git -C /tmp/g0norm/FW1 status --porcelain
                                                              # empty (clean worktree at start)
$ git -C /tmp/g0norm/FW1 cat-file -p 5eef39e8526d7b3b08cae969d5a843ae1a1fc785 | git hash-object --stdin
5eef39e8526d7b3b08cae969d5a843ae1a1fc785                      # == FROZEN_SPEC_BLOB
$ git -C /tmp/g0norm/FW1 cat-file -p 5eef39e8526d7b3b08cae969d5a843ae1a1fc785 | shasum -a 256
7b0f62b424b7e73438ae9c8eca4a6ee6f021195e352ff8b23c1a7a968ac22b5c  -   # == FROZEN_SPEC_SHA256
$ git -C /tmp/g0norm/FW1 cat-file -p 5eef39e8526d7b3b08cae969d5a843ae1a1fc785 | wc -l
1320                                                          # == FROZEN_SPEC_LINES
```

All three identity terms match the frozen contract. I read the whole 1320-line document, and the superseded
blob `155c981e849fd09525917e09b3e0c0592408923b` (1306 lines) and revision-2 blob
`1c0bc3e95ceee06935f35fae407ea01389ca9550` (1099 lines) in full where needed. Identity was re-verified after
the battery: the subject blob/sha/lines are unchanged.

**Independence.** I did not execute or read `docs/agent-runs/…/battery.py` and did not accept its output. The
battery below was written by me as `/tmp/fw1_battery.py` (103 assertions) directly against the blob bytes
from `git cat-file -p`, plus targeted shell checks whose commands and raw output are quoted.

---

## 2. `R-1`…`R-6` — independent re-derivation from the frozen bytes

Reproduce a defect's *presence* against the superseded blob and its *absence* against the frozen subject.
`SUP = 155c981e849fd09525917e09b3e0c0592408923b`, `SUBJ = /tmp/g0norm/FW1/docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`.

| # | Wave-1 claim, restated in my own words | My re-derivation of the defect in `SUP` | My re-derivation of its absence in `SUBJ` | Disposition |
|---|---|---|---|---|
| **R-1** | §3.1's digest-home paragraph labelled the `S9 ⟸ S2` dependency `RECORDS_DIGEST`, but the sole graph of record (`TABLE-EDGES` row 8) types that same pair `RECORDS_IDENTITY` — so the prose and the table disagreed on the relation, and the digest-home rule was argued from a wrong premise. | **PRESENT.** `git cat-file -p 155c981e… \| sed -n '176,178p'` → `digest home for any of \`S1\`…\`S4\`. The separate \`S9 ⟸ S2\` \`RECORDS_DIGEST\` edge and \`S8 ⟸ S2\` \`RECORDS_IDENTITY\` edge are **sealed-payload and identity bindings**, not digest homes.` `TABLE-EDGES` row 8 in the same blob is `\| 8 \| \`S9\` \| \`S2\` \| \`RECORDS_IDENTITY\` \| 4 \| 2 \| PASS \|`. Prose says `RECORDS_DIGEST`; table says `RECORDS_IDENTITY`. | **ABSENT.** `sed -n '186p'` of the subject → `The separate \`S9 ⟸ S2\` \`RECORDS_IDENTITY\` edge, the \`S12 ⟸ S2\` \`RECORDS_DIGEST\` edge and the \`S8 ⟸ S2\` \`RECORDS_IDENTITY\` edge are …`. Frozen `TABLE-EDGES` row 8 = `RECORDS_IDENTITY`, row 10 = `RECORDS_IDENTITY`, row 19 = `RECORDS_DIGEST` — the paragraph's three type tokens now match the graph exactly. | **CLOSED** (the wave-1 mismatch is gone). **But the same amended sentence introduced a new defect — see §4.** |
| **R-2** | §13.1 said "seven codes are new" while enumerating **eight**, one of which (`EVIDENCE_REFERENCE_UNRESOLVED`) already existed in revision 2; a trailing clause then called two of the enumerated codes "the remaining two … named immediately above", which is self-contradictory; the removed-set attribution was also wrong. | **PRESENT.** `git cat-file -p 155c981e… \| sed -n '/Added in this revision/,/^$/p'` enumerates `AUTHORITY_ECHO_MISMATCH`, `AUTHORITY_CONSUMPTION_NOT_RECORDED`, `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `GATE_COVERAGE_INCOMPLETE`, `RAW_DISCOVERY_RETAINED`, `EVIDENCE_REFERENCE_UNRESOLVED`, `S8_NOT_RETAINED_EXACTLY`, `SEAL_IDENTITY_HOME_INCOMPLETE` = **8** tokens after the word "seven", then `the remaining two — \`GATE_COVERAGE_INCOMPLETE\` and \`ENVELOPE_REFERENCE_NOT_ACCEPTED\` — are the two named immediately above` (both *are* named above). Mechanically: `EVIDENCE_REFERENCE_UNRESOLVED` **is** a row of revision-2's `TABLE-CODES` (`1c0bc3e9…`, 33 rows). The removed set is attributed to "the two paragraphs above", which enumerate 11 + 3 = 14, not the stated 11. | **ABSENT.** Subject §13.1 enumerates **exactly the seven** codes that are the mechanical set difference `TABLE-CODES(rev4) − TABLE-CODES(rev2)`: `AUTHORITY_CONSUMPTION_NOT_RECORDED, AUTHORITY_ECHO_MISMATCH, ENVELOPE_REFERENCE_NOT_ACCEPTED, GATE_COVERAGE_INCOMPLETE, RAW_DISCOVERY_RETAINED, S8_NOT_RETAINED_EXACTLY, SEAL_IDENTITY_HOME_INCOMPLETE` (computed from the two blobs). `EVIDENCE_REFERENCE_UNRESOLVED` is dropped from the added list. The contradictory trailing clause is gone. The new arithmetic is stated as a derivation and is **independently correct**: rev2 rows `33`, removed `11`, added `7`, `33 − 11 + 7 = 29` = rev4 rows. | **CLOSED** |
| **R-3** | §14.2 claimed every **capability** row of `TABLE-TIER1-GATE` names a predicate id, and classified only rows 19 (aggregate) and 20 (closure); but the table has **21** rows, so row 21 was unclassified and, read as a capability row, named no predicate. | **PRESENT.** `git cat-file -p 155c981e… \| grep -n "capability\*\* row of this table"` → line 1077: `… the check that no predicate is unguarded is \`V-10\`. Every **capability** row of this table names at least one predicate id of \`TABLE-PREDICATES\`; the single **aggregate** row (row 19) names \`P22\` and the single **closure** row (row 20) names \`P23\`.` The table in the same blob has 21 body rows; row 21 ("`S9` later-re-measurement checks (§8.7)") names no `P<n>` token. 18 + 1 + 1 = 20 ≠ 21. | **ABSENT.** Subject §14.2 declares **four** row kinds and assigns every row: capability rows **1–18** (domain of `P22`), the single aggregate row **19** (`P22`), the single closure row **20** (`P23`), and the single **re-verification** row **21**, which names **no** predicate id and is "deliberately outside `P22`'s capability domain"; 18+1+1+1 = 21. My scan: rows 1–18 each name ≥1 predicate; row 19 = {`P22`}; row 20 = {`P23`}; row 21 = {} — all three assertions verified. The newly added closing claim "All 29 predicates of `TABLE-PREDICATES` are named by some row of this table" is also **verified true** (rows 1–20 name all 29). | **CLOSED** |
| **R-4** | The turn's own new tracked artifacts transcribed two concrete local-user-path values while the disclosure named only historical occurrences, and no scan result was recorded — a regression of `MB-13`. | **PRESENT (as disclosed, not re-observable).** The superseded artifact bytes are not in the subject blob; this defect lived in the turn's lane memos / ledger. The frozen ledger §12.4 `R-4` row and §12.5 disclose it, and `lanes/NR4-normalization-yagni-assertion-inventory.md:3` carries the redaction note (`> **PRIVACY REDACTION (parent, post-lane).** One concrete local-user-path value in the effective-model …`). I cannot re-observe the pre-correction inline values, and I do not treat the ledger's disclosure as proof. | **ABSENT (verifiable property holds).** `grep -rnE '/Users/[A-Za-z0-9._-]+\|/home/[A-Za-z0-9._-]+' docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` → **0 hits**; same command with an email regex → **0 hits**. Files scanned: `battery.py`, `ledger.md`, `lanes/NR1…NR4`. Subject spec: 0 hits on both patterns. The scan result is durably recorded in the parent-owned ledger §12.5, as §12.6's forward rule requires. | **CLOSED** |
| **R-5** | The candidate still self-identified as `REVISION 3` / the previous run / the previous base, and its change log recorded no revision-4 change. | **PRESENT.** `sed -n '1,14p'` of `SUP` → `# … — **REVISION 3**`, `**Run:** \`run-20260920-gate0-recovery-evidence-dag-spec-remediation\``, `**Revision identity:** **REVISION 3.** Supersedes revision 2 …`, `**Spec-writing base SHA:** \`d6a3b10…\``, and `### 1.1 What revision 3 changes` with 15 rows and no revision-4 row. | **ABSENT.** Subject header: `**REVISION 4**`; `**Run:** \`run-20260920-gate0-recovery-evidence-dag-spec-normalization\``; both bases declared and explicitly separated (`revision 4 was written against base \`7a1f75d9…\`; revision 3 was written against \`d6a3b10…\`. The two bases are distinct, and a revision-3 measurement is **not** silently attributed to the revision-4 base.`); `### 1.1 What revisions 3 and 4 change` with a new row **16** describing the revision-4 normalization. Remaining `REVISION 3` / `d6a3b10` occurrences (lines 17, 1132, 1143) are correctly attributed revision-3 history, not self-identification. | **CLOSED** |
| **R-6** | §12.6 stated the privacy guarantee's scope twice, and the two statements were incompatible. | **PRESENT.** `SUP` §12.6 statement 1: `It binds four surfaces: the Generation-B evidence package and seal (\`S13\`, \`S9\`); this specification and the C² rev-6 contract it defers to; the design-ruling record and the formal state surface; and the operational run artifacts of the generation, **including the tracked run ledger**.` Statement 2, later in the same section: `**This guarantee's scope is exactly:** the Generation-B evidence package; this formal specification; the design-ruling record of §2.2; and operational run artifacts authored by the remediation and later turns.` Statement 2 drops `S9`/`S13`, the state surface and the tracked run ledger, and changes "four surfaces" to a four-item list with different members. Incompatible. | **ABSENT.** Subject §12.6: `**Its scope is stated exactly once, in this sentence:**` … one enumerated scope (which *does* name `S13`, `S9`, the state surface and the tracked run ledger) … `No other sentence in this document states, narrows or widens that scope; every later scope reference points back to this sentence.` The second statement is replaced by `**The scope of this guarantee is the single statement made above; it is not restated here.**` Exactly one scope statement + one reference. | **CLOSED** |

**No wave-1 finding in `R-1`…`R-6` is a false positive.** All six reproduced in the superseded bytes; all six
are absent from the frozen subject. One of the six remediations (`R-1`) introduced a new defect (§4).

---

## 3. Independent deterministic battery — full results

`/tmp/fw1_battery.py`, 103 assertions against the raw blob bytes. **101 PASS / 2 FAIL**; one REAL failure
(§3.6 row 13, the material finding) and one harness false positive (`§3.9` row 5, my scanner's
"heading immediately followed by a blank line" predicate, which is normal Markdown and not the spec's
"heading containing no body text" pattern — recorded as informational only, see §4.5).

### 3.1 Identity

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| blob id | `5eef39e8526d7b3b08cae969d5a843ae1a1fc785` | same | PASS |
| sha256 | `7b0f62b424b7e73438ae9c8eca4a6ee6f021195e352ff8b23c1a7a968ac22b5c` | same | PASS |
| line count | `1320` | `1320` | PASS |

### 3.2 Graph

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| `TABLE-NODES` body rows | 12 | 12 | PASS |
| `TABLE-NODES` ids, document order | `S0,S1,S2,S3,S4,S7,S9,S8,S11,S12,S10,S13` | same | PASS |
| stage rows (§4.1, `TABLE-STAGES`) | 9 (`N0`…`N8`) | 9 | PASS |
| sub-stage rows (§4.2) | 5 (`N4a,N4b,N6a,N6b,N6c`) | 5 | PASS |
| distinct rank values re-derived from §4.3 | `[0..9]`, 10 values, contiguous | 10, contiguous | PASS |
| `TABLE-EDGES` body rows | 28 | 28 | PASS |
| `TABLE-NONEDGES` body rows | 3 | 3 | PASS |
| edge rank violations (`CONSUMER_RANK > CONSUMED_RANK`) | `[]` | `[]` | PASS |
| self-edges | `[]` | `[]` | PASS |
| future edges (`CR <= XR`) | `[]` | `[]` | PASS |
| duplicate ordered pairs | `[]` | `[]` | PASS |
| each edge's rank cells equal the §4.3 rank assignment | `[]` mismatches | `[]` | PASS |
| DAG by construction (strict rank decrease on every row) | no violation | no violation | PASS |
| equal-rank pair closure: enumerated pairs vs `TABLE-NONEDGES` | mechanical `{(S1,S3),(S1,S4),(S3,S4)}` == declared | set equality + equal cardinality | PASS |

### 3.3 Predicates / codes / gate

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| `TABLE-PREDICATES` body rows | 29 | 29 | PASS |
| predicate ids | `P1,P2,P3a,P3b,P4,P5a,P5b,P6…P18a,P18b,P18c,P19…P25` | 29 declared ids in order | PASS |
| duplicate predicate ids | `[]` | `[]` | PASS |
| `TABLE-CODES` body rows | 29 | 29 | PASS |
| duplicate code tokens | `[]` | `[]` | PASS |
| `TABLE-CODES` empty cells | `[]` | `[]` | PASS |
| every predicate names exactly one code token | all 29 single-token | no multi-token | PASS |
| predicate→code: every predicate's code defined in `TABLE-CODES` | `[]` missing | `[]` | PASS |
| code→predicate: every `TABLE-CODES` row named by a predicate (orphans) | `[]` | `[]` | PASS |
| many-to-one predicate→code reuse | `[]` | `[]` | PASS |
| `TABLE-TIER1-GATE` body rows | 21 | 21 | PASS |
| `TABLE-VERIFICATION-CHECKS` body rows | 21 | 21 | PASS |
| verification ids | `V-1`…`V-21` | `V-1`…`V-21` | PASS |
| predicate class labels within the four §5.1 labels | `{MACHINE_REQUIRES_TIER1}` ⊆ labels | subset | PASS |
| any §5.2 row is `MACHINE_AVAILABLE_NOW` | none (`{MACHINE_REQUIRES_TIER1}` only) | none | PASS |
| any §5.2 row described as enforced | `[]`; the sole `enforc` sentence in §5.2 is `… none is described as enforced anywhere in this document.` | none asserted | PASS |
| V-row class labels within the four §5.1 labels; only `V-21` uses `MACHINE_AVAILABLE_NOW` | `{DOCUMENT_CHECK, MACHINE_AVAILABLE_NOW, MACHINE_REQUIRES_TIER1}`; `MACHINE_AVAILABLE_NOW` only at `V-21` | subset; single declared exception | PASS |
| **gate-coverage set difference** — every `MACHINE_REQUIRES_TIER1` predicate of `TABLE-PREDICATES` other than `P23` named by ≥1 `TABLE-TIER1-GATE` row | unguarded set `[]` | `[]` | PASS |
| gate row 19 names `P22`; row 20 names `P23`; row 21 names no predicate; rows 1–18 each name ≥1 | `19={P22}`, `20={P23}`, `21={}`, rows 1–18 non-empty | as declared | PASS |
| "All 29 predicates of `TABLE-PREDICATES` are named by some row of this table" | all 29 covered by rows 1–20 | true | PASS |

### 3.4 Declared echoes (§3.3) — every row re-derived, and every `Checked by` cell tested

| Quantity | Declared echo | Re-derived from its authority | `Checked by` | Does the named check's Method perform that derivation? | Verdict |
|---|---|---|---|---|---|
| Nodes | 12 | 12 (`TABLE-NODES` rows) | `V-1` | yes — "mechanically count the `S`-rows of §3.1" | PASS |
| Conditional nodes | 0 | 0 (§3.2 declares none) | `V-2` | yes — counts "the conditional nodes declared in §3.2" | PASS |
| Stages | 9 | 9 (`TABLE-STAGES` rows) | `V-2` | yes — "count the `N`-rows of §4.1" | PASS |
| Sub-stages | 5 | 5 (§4.2 rows) | `V-2` | yes — "count the `N`-rows of … §4.2" | PASS |
| Rank groups | 10 | 10 (distinct ranks §4.3) | `V-3` | yes — "count distinct ranks in §4.3" | PASS |
| Dependency edges | 28 | 28 (`TABLE-EDGES` rows) | `V-4` | yes — "require the row count to equal §3.3's declared edge echo" | PASS |
| Declared non-edges | 3 | 3 (`TABLE-NONEDGES` rows) | `V-6` | yes — "require the §4.5 row count to equal §3.3's declared non-edge echo" | PASS |
| Predicates | 29 | 29 (`TABLE-PREDICATES` rows) | `V-8` | yes — "mechanically count the `P`-rows of §5.2" | PASS |
| Distinct failure codes | 29 | 29 (`TABLE-CODES` rows) | `V-11` | yes — "count the code-rows of §13.1" | PASS |
| Verification checks | 21 | 21 (`TABLE-VERIFICATION-CHECKS` rows) | `V-13` | yes — "count the `V`-rows of §15" | PASS |
| Tier-1 gate rows | 21 | 21 (`TABLE-TIER1-GATE` rows) | `V-14` | yes — "count the rows of §14.2" | PASS |
| Load-bearing machine-readable tables | 8 | 8 (§17 directory rows) | `V-15` | yes — "count the load-bearing machine-readable tables named in §17" | PASS |

No §3.3 row names a check that cannot produce its own result.

### 3.5 Table identities

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| Every `TABLE-*` id used anywhere in the document is declared in the §17 directory | `[]` undeclared. Used set = declared set = `{TABLE-NODES, TABLE-STAGES, TABLE-EDGES, TABLE-NONEDGES, TABLE-PREDICATES, TABLE-CODES, TABLE-TIER1-GATE, TABLE-VERIFICATION-CHECKS}` | `[]` undeclared | PASS |
| §17 directory row count vs §3.3 echo | 8 vs 8 | equal | PASS |
| (informational) every §17 id is actually used | all 8 used | — | PASS |

### 3.6 Artifact homes

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| `S1` digest-home cell | `bytes pinned in \`S7\`; digest recorded in \`S11\`` | S11 only, no S10 | PASS |
| `S2` digest-home cell | `bytes pinned in \`S7\`; digest recorded in \`S11\`; sealed-payload binding in \`S9\`` | S11 only, no S10 | PASS |
| `S3` digest-home cell | `bytes pinned in \`S7\`; digest recorded in \`S11\`` | S11 only, no S10 | PASS |
| `S4` digest-home cell | `bytes pinned in \`S7\`; digest recorded in \`S11\`` | S11 only, no S10 | PASS |
| `N6c` permitted-record set (§4.2) | `S0, S7, S8, S9 (commit SHA, tree SHA, member blob ids), S11, S12` | contains S11 and S9; excludes S1…S4 | PASS |
| `TABLE-EDGES` has no `S10 ⟸ S1..S4` edge | S10 rows consume `{S0,S7,S9,S8,S11,S12}` only | none | PASS |
| `P18c` = "`S11` records each anchored input's digest" | matches | matches | PASS |
| `TABLE-EDGES` records digests of `S1,S2,S3,S4` in `S11` (rows 11–14) | `['S1','S2','S3','S4']` | all four | PASS |
| §3.1 binding sentence names the same edge types as `TABLE-EDGES` | S9=`RECORDS_IDENTITY`, S12=`RECORDS_DIGEST`, S8=`RECORDS_IDENTITY` — types match rows 8/19/10 | types match | PASS |
| **§3.1's trailing denial vs `TABLE-EDGES` row 19** | `TABLE-EDGES` row 19 = `S12 \| S2 \| RECORDS_DIGEST \| 7 \| 2 \| PASS`; the §3.1 sentence that names that very edge ends `… not additional digest homes: none of them is a recorded digest of \`S2\` in its own right …` | no contradiction | **FAIL — see §4.1** |

### 3.7 `S8` / `B1`

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| `S8` defined as "the exact bytes the verifier captures at `N5`" | present | present | PASS |
| superseded clause "derived at `N5` from the retained payload" absent from the subject | absent (0 hits) | absent | PASS |
| B1 constant appears exactly twice, identical: §8.4 and §10.2 | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` ×2 | identical | PASS |
| transformation named by no `TABLE-TIER1-GATE` row | no row mentions it | none | PASS |
| transformation named by no failure code | `[]` | `[]` | PASS |
| transformation named by no verification check | `[]` | `[]` | PASS |
| §8.4's own claim "no predicate, failure code, gate row or verification check **depends on** it" | present and true | present | PASS |
| exact-byte retention is the load-bearing model; `parsed(S8) == parsed(payload)`; B1 hashes retained bytes | stated in §8.4 and §11 | stated | PASS |

**Note (non-blocking).** The transformation *is* lexically mentioned in `P8`'s row — `The payload-to-\`S8\`
**transformation** is not required by this predicate and is not a gate (§8.4)` — and in §11's byte-discipline
table. That is a disclaimer, not a dependency, and the document's own operative claim is "**depends on**",
not "named by". If a reader applies the brief's stricter phrase "named by no predicate", the mention must be
read as the disclaimer it is. No predicate, code, gate row or check depends on the transformation.

### 3.8 Privacy

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| concrete local-user-home paths in the subject | `[]` (0 hits `/Users/…`, `/home/…`) | `[]` | PASS |
| email-shaped tokens | `[]` (0 hits) | `[]` | PASS |
| absolute team-identifier-absence assertion | `[]` — the only occurrences are the §10.5 ban-list quotation (`"no team identifier is retained anywhere"` in the list of sentences that are `**false about this design** and must never be written`) and §12.4's `This specification does not claim … that the retained projection "carries no team identifier": that claim is false and must never be written.` | `[]` | PASS |
| transcribed team-identifier value | `[]` — no 10-character alphanumeric token containing a digit anywhere in the document | `[]` | PASS |
| single normative privacy-rule statement | exactly one `THE NORMATIVE PRIVACY RULE` occurrence (§12.4, line 896), self-declared `stated once, here, and referenced elsewhere`; §12.4's table row and 8-item list declare themselves non-second-statements; §12.5, §12.6, §10.5, `P11` all reference it | one statement + references | PASS |

### 3.9 Record honesty

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| forbidden-arrow `→` occurrences | exactly 1, at line 266: `The character \`→\` is **forbidden** in normative statements.` | 1, the §4.3 ban statement | PASS |
| every this-document `§N.M` reference resolves | unresolved set = `{11.5, 15.3, 6.3}`; each is explicitly attributed to an external document (`C² rev-6 §11.5`, `C² §15.3`, `design record §6.3`) | `[]` outside the three attributed externals | PASS |
| `§N` references outside this document's headings | `{§28}` (C² rev-6 §28) | external | PASS |
| placeholder tokens (`TODO/TBD/FIXME/XXX/PLACEHOLDER/LOREM`) | `[]` | `[]` | PASS |
| §17 enumeration vs §3.3 echo agree | 8 == 8 | agree | PASS |
| no heading with no body text (my scanner: heading immediately followed by a blank line) | 11 hits, all parent sections that lead directly with subsections (e.g. `## 2. Selected architecture…` → `### 2.1 …`) | normal Markdown structure | PASS (my predicate was the wrong one; informational — see §4.5) |
| removed-entity references (`S5`/`S6`/`V-24`) | every `S5`/`S6` occurrence (lines 49, 125, 163–164, 197, 277, 281, 1304) is an explicit "not defined / removed / preserved by reference only" statement; the single `V-24` occurrence is line 61, inside §1.1's column explicitly scoped `**revision-2** self-references`, and `V-24` does exist in revision 2 | no dangling subject | PASS |
| V-21 authority resolution (supporting `V-21`'s `MACHINE_AVAILABLE_NOW`) | `git hash-object` at HEAD → `c0b665d7…`, `f0d070f6…`, `f6b89017…`, `1454b464…` — all four equal the §1 blobs; `HEAD:docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` resolves (blob `8259d48a…`) | four blobs match; path resolves | PASS |
| revision-2→4 code-set arithmetic (supporting §13.1) | rev2 `TABLE-CODES` rows 33; rev4 29; rev2-only 11; rev4-only 7; `33 − 11 + 7 = 29`; `EVIDENCE_REFERENCE_UNRESOLVED` ∈ rev2; `TARGET_SAFETY_NOT_VALIDATED` ∉ rev2 | arithmetic correct | PASS |
| supporting numeric identities (§8.3/§8.4) | member bytes `259392+514+2200+52+892+811+481 = 264342`; `264342+759 = 265101`; superblob offsets `52→944→1164→1975→2456→7248` give lengths `892,220,811,481,4792` (= CodeDirectory, Requirements, Entitlements, DER, CMS); `20464 − 7248 = 13216`; `12+5×8 = 52`; `767+1 = 768`; `2^14 = 16384` | all consistent | PASS |

---

## 4. New-defect sweep

I looked specifically for what the remediation broke or contradicted.

### 4.1 MATERIAL — new defect introduced by the `R-1` remediation: §3.1's digest-home sentence denies a record that `TABLE-EDGES` declares

**The edited paragraph (new text; the `S12` clause and the denial clause are both new — the superseded blob
mentioned no `S12⟸S2` edge and asserted only of the `S9`/`S8` edges that they were "not digest homes"):**

> `The separate \`S9 ⟸ S2\` \`RECORDS_IDENTITY\` edge, the \`S12 ⟸ S2\` \`RECORDS_DIGEST\` edge and the \`S8 ⟸ S2\` \`RECORDS_IDENTITY\` edge are **sealed-payload, reproducibility and identity bindings**, not additional digest homes: none of them is a recorded digest of \`S2\` in its own right, and none of them has to resolve to a retained home of its own.`

**The governing tables it contradicts:**

| Authority | Observed |
|---|---|
| `TABLE-EDGES` row 19 (the sole graph of record, §4.4) | `\| 19 \| \`S12\` \| \`S2\` \| \`RECORDS_DIGEST\` \| 7 \| 2 \| PASS \|` — the edge's own declared type is `RECORDS_DIGEST`. |
| `TABLE-STAGES`/§4.2 `N6b` row | `may record \`S1\`, \`S2\`, \`S8\`, \`S11\`` — `S12` is expressly permitted to record `S2`. |
| `TABLE-PREDICATES` `P14` | `A re-render from \`S1\` is byte-identical to \`S2\`` — the reproducibility attestation necessarily holds and records a digest of `S2`. |
| §3.1's own normative rule (line 183–184) | `digests at \`N5\` and records them in \`S11\`, and **that is their only digest home**` — the rule this paragraph exists to establish. |
| `TABLE-EDGES` row 27 | `\| 27 \| \`S10\` \| \`S12\` \| \`RECORDS_DIGEST\` \| 8 \| 7 \| PASS \|` — `S10` records `S12`'s digest. |

**Why this is a defect and not phrasing.** The sole graph of record asserts `S12 ⟸ S2 RECORDS_DIGEST`; the
amended prose names that exact edge and then asserts that it is not "a recorded digest of `S2`". `S12`
recording `S2`'s digest, together with `S10` recording `S12`'s digest (row 27), also means `S2`'s digest is
transitively reachable from the artifact §3.1 declares is *not* a digest home for `S2` — so the normative
claim "that is their only digest home" is falsified for `S2`. I looked for a definition of `digest home` that
would exempt a `RECORDS_DIGEST` edge: there is none — `RECORDS_DIGEST` is not defined anywhere in the
document, and §3.1 itself reads edge types semantically ("the `S9 ⟸ S2` `RECORDS_IDENTITY` edge"). The only
text that would rescue the sentence is the hedge "in its own right"; that hedge is unreproducible from any
table, and the ledger's own description of the intended correction is weaker than the shipped text — ledger
§12.4 says the paragraph "states that none is a recorded digest of `S2` **requiring its own retained home**",
i.e. a single qualified claim, whereas the subject splits it into two claims and drops the qualifier from the
first. No `TABLE-VERIFICATION-CHECKS` row (V-1…V-21) derives the single-valued digest-home property, so no
instrument catches this.

**Materiality.** It falsifies a normative statement (the §3.1 single-valued digest-home rule for `S2`) and
leaves the property it states unproven by any named instrument. This is exactly the brief's
"edited paragraph that now contradicts a table" category.

**Candidate corrections** (the parent owns the fix; I did not edit the subject): either (a) drop/qualify the
"none of them is a recorded digest of `S2`" clause so that the paragraph acknowledges that `S12` records
`S2`'s digest and explains why that is not an additional *identity* home, or (b) re-type `TABLE-EDGES` row 19
if `S12` genuinely does not record `S2`'s digest — but (b) also requires changing §4.2's `N6b` permitted set
and `P14`'s semantics, so (a) is the smaller, more coherent fix.

### 4.2 Non-blocking — §1.1 row 16 (new in this remediation) overstates the normalization

Row 16 is **added** by this remediation pass (the superseded §1.1 table had 15 rows). It claims
`normative cross-references cite the identifier rather than a mutable section number`. Measured: §15's
`Method` cells cite three table identifiers (`TABLE-CODES`, `TABLE-EDGES`, `TABLE-PREDICATES`) but **26**
section references (`§1, §2.2, §3.1, §3.2, §3.3, §4.1, §4.2, §4.3, §4.4, §4.5, §5.1, §5.2, §6, §7, §7.2,
§7.3, §7.4, §9.4, §9.7, §10.1, §12, §12.4, §13.1, §14.2, §15, §17`), including for count-bearing rows
(`V-4` = `§4.4`, `V-6` = `§4.5`, `V-8` = `§5.2`, `V-11` = `§13.1`, `V-14` = `§14.2`, `V-15` = `§17`). §15's
closing claim that every table-subject row is `bound to **that table by identity**` is therefore true by
section denotation rather than by identifier citation. Each such section contains exactly one load-bearing
table, so every instrument still produces its stated result; the claim is descriptive (a change-log entry),
not normative. **Non-blocking observation.**

### 4.3 Non-blocking — §17's "not restated here" restates the count

§17 says the eight-table count `is deliberately **not** restated here`, in the same sentence that writes
`eight stable table identities`. The following paragraph then states the consistent rule (`the row counts of
the individual tables are **not** restated here`). The count is correct and `V-15` derives it, so nothing
normative is falsified. **Non-blocking observation.**

### 4.4 Non-blocking — §13.1's "asserted from prose nowhere" while the prose states the numbers

§13.1 says the two delta cardinalities `are re-derived mechanically from the revision-2 and revision-4
\`TABLE-CODES\` sets — thirty-three rows minus eleven removed plus seven added equals the twenty-nine rows of
\`TABLE-CODES\` — and are asserted from prose nowhere.` The arithmetic is **independently correct** (I
re-derived 33/11/7/29 from blobs `1c0bc3e9…` and the subject). Only the self-description is loose: the
numerals are written in prose and no `TABLE-VERIFICATION-CHECKS` row re-derives the revision-2 cardinality
`33` or the delta `11` (`V-11` counts only the subject's 29 rows). **Non-blocking observation** — the
underlying derivation is runnable from two resolvable blobs.

### 4.5 Non-blocking — `V-20`'s pattern list is not enumerated, so its stated result is not fully reproducible

`V-20`'s `Method` says the scanner's pattern list is `the unfilled-work marker tokens, each supplied to the
scanner as a separate pattern argument on the command line, plus a heading containing no body text`, with
`Expected` = `zero hits outside this row's own method cell`. The token list is defined nowhere in the
document, and the document itself contains the forward-rule placeholders `<repo-root>`/`<user-home>` (line
986) outside `V-20`'s method cell; the "heading containing no body text" pattern has 11 candidate hits at
parent sections that lead directly with subsections. A `DOCUMENT_CHECK` whose expected value depends on an
unenumerated pattern list is under-determined. This does not affect any count, binding or gate result, and no
unfilled-work skeleton heading exists. **Non-blocking observation.**

### 4.6 Sweep items that came back clean

- No edited paragraph other than §4.1 contradicts a table.
- No newly introduced count is wrong: §13.1's `33 − 11 + 7 = 29` reproduced; §8.3/§8.4 byte figures
  reproduced; §3.3's twelve echoes all reproduced and all `Checked by` cells derive them.
- No duplicated **incompatible** scope or coverage statement: `R-6`'s scope statement is now single, and
  §14.2's two coverage sentences are consistent (the `P23`-domain-restricted statement and the full-29
  statement are both true). The "All 29 predicates…" sentence is unchanged from the superseded blob.
- No sentence whose subject no longer exists: every `S5`/`S6` mention is an explicit removal statement; the
  single `V-24` mention is inside the column explicitly scoped to revision-2 self-references, and `V-24`
  exists in revision 2; `TARGET_SAFETY_NOT_VALIDATED` and `generation_applicability` are referenced only as
  removed.
- No new local-user-path, email, or team-identifier value in the subject or in any artifact of this run
  directory.

---

## 5. `VERDICT`

# `FW1_BLOCKED`

**Material blocker (1).** §3.1's amended digest-home sentence (line 186) names the `S12 ⟸ S2`
`RECORDS_DIGEST` edge and, in the same sentence, asserts that none of the three named edges "is a recorded
digest of `S2` in its own right". `TABLE-EDGES` row 19 — the sole graph of record — types that edge
`RECORDS_DIGEST`, and §4.2's `N6b` permitted-record set and `P14` independently entail that `S12` records a
digest of `S2`; with row 27, `S2`'s digest is also transitively reachable from `S10`. The subject's normative
claim `that is their only digest home` (for `S2`) is therefore falsified, and no row of
`TABLE-VERIFICATION-CHECKS` derives the single-valued digest-home property. This defect was introduced by the
`R-1` remediation pass itself (the superseded sentence did not name the `S12` edge), so it is not covered by
any wave-1 finding. All six wave-1 defects `R-1`…`R-6` are otherwise `CLOSED`, and every other battery check
and new-defect sweep item passes or is a bounded non-blocking observation.

---

## 6. `NON_ACTIVITY`

I declare the following, each verified in this session:

- I made **no edit** to the subject `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  or to any other repository file. `git -C /tmp/g0norm/FW1 status --porcelain` after my work shows exactly
  one untracked/added path — this memo — and nothing else.
- I ran **no** command that writes to the repository except the single `git add` + single `git commit` of
  this memo on my own branch. I created **no** branch, worktree, ref, tag or push.
- I **pushed nothing** and did not touch `origin`, `main`, or any other lane's branch.
- I **spawned no children** and delegated nothing.
- I did not execute or transcribe the parent's `battery.py`; my checks are my own, written at
  `/tmp/fw1_battery.py`, outside the repository.
- I did not run any generation, build, signing, entitlement renderer, verifier or provider request. All
  measurements are read-only reads of git objects, working-tree files at the frozen base, and the preserved
  fixture's recorded figures in the subject text.
- My only repository output is the memo at
  `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/FW1-remediation-verification.md`.
