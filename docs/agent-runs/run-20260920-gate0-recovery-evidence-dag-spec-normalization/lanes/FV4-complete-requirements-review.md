# FV4 — Complete Requirements Review (final-review certifier lane)

## 1. Header

| Item | Value |
|---|---|
| Lane | `FV4` — complete requirements review (final-review certifier lane) |
| Worktree | `/tmp/g0norm/FV4` — git worktree of `video-intelligence-pipeline` |
| Branch | `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FV4` |
| `FROZEN_BASE_SHA` | `95547c7c1432e38bc9105d0f0d2ec3d1d154167f` (observed as `git rev-parse HEAD`) |
| Run id | `run-20260920-gate0-recovery-evidence-dag-spec-normalization` |
| Write mode | **`REVIEW_ONLY`.** Edit nothing except this memo. No git write except one `git add` + one `git commit` of this single file on this branch. Nothing pushed. No children spawned. |
| Effective model / reasoning | **`deepseek-official` / `deepseek-flash` / `high`** — observed from my own session descriptor `<user-home>/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/3bc2c957-d9a8-4eba-a042-cd6183f0b94e/session.v3.jsonl.zstd`: `"provider":"deepseek-official"`, `"model":"deepseek-flash"`, `"reasoningEffort":"high"`. Matches the assigned `deepseek-flash` / reasoning `high`. **VERIFIED EFFECTIVE.** |
| Nested delegation | none |

### 1.1 Verified subject identity (own commands, before reading the subject)

```
$ git rev-parse HEAD
95547c7c1432e38bc9105d0f0d2ec3d1d154167f            == FROZEN_BASE_SHA

$ git hash-object docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
155c981e849fd09525917e09b3e0c0592408923b            == FROZEN_SPEC_BLOB

$ shasum -a 256 docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
9e3ec6feebaf4b2ec0c0c3487b725a916bddaaad2ca2407d6b9ec35e73668c52   == FROZEN_SPEC_SHA256

$ wc -l docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
1306                                                 == FROZEN_SPEC_LINES

$ git diff --stat 155c981e849fd09525917e09b3e0c0592408923b -- <spec>   # empty => worktree == frozen blob
```

All four identity values **MATCH**. The frozen closeout is byte-unchanged by this turn
(`git rev-parse HEAD:…remediation-closeout.md` and `git rev-parse 7a1f75d9:…` both
`5e28fef30b5ae7e0084596a93494ddc9b4ba5b57`). The design ruling is byte-unchanged at
`6b4ee264`, `7a1f75d9` and `HEAD` (all `8259d48aac1bac40878a5288fc70e95f353431ac`).

Comparison bytes used: revision 2 `1c0bc3e95ceee06935f35fae407ea01389ca9550` (1099 lines),
revision 3 `7778b5cf57653e9eee1ec102031096c5d9446400` (1251 lines; `== 7a1f75d9:<spec>`),
frozen candidate `155c981e849fd09525917e09b3e0c0592408923b` (1306 lines).

---

## 2. Section A — this turn's canonical residual set `MB-A`…`MB-H`

| ID | Sub-item | Verdict | Evidence (re-derived from frozen bytes) |
|---|---|---|---|
| `MB-A` | `V-9` digit-bearing-token assertion | **CLOSED** | The assertion is **deleted**, not corrected. `grep -n digit <spec>` returns exactly one line, §15 `V-9` (L1183): "The instrument counts **rows and tokens**, and makes **no** claim about how many code names happen to contain a digit". No count remains. The frozen §13.1 did contain two digit-bearing tokens (`S8_NOT_RETAINED_EXACTLY`, `GENERATION_B_TIER1_GATE_UNMET`); that fact is now irrelevant to `V-9` and is not restated. |
| `MB-B` | `P22` unguarded / `P23` self-referential / §14.2 misattribution | **CLOSED** | `P22` is redefined as the **aggregate** predicate and is named by row 19 of `TABLE-TIER1-GATE` (L390, L1103); `P23`'s domain explicitly excludes `P23` itself and is discharged by row 20 (L391, L1104). §14.2 prose now attributes the coverage clause to `P23` (L1107) and states `P22` is the conjunction of rows 1–18 named by the aggregate row (L1108-1111). `V-10`'s "zero unguarded" is **producible**: I enumerated the predicate ids named by §14.2 rows 1–20 and obtained the full 29-id set `P1,P2,P3a,P3b,P4,P5a,P5b,P6…P21,P22,P23,P24,P25` (row 21 names none, but every predicate is named by ≥1 row). `P23`'s `GATE_COVERAGE_INCOMPLETE` condition no longer fires statically. |
| `MB-C` | revision-3 ledger's false `PASS` rows | **CLOSED** | The required remediation was "correct … by append", not "edit the frozen ledger". This turn's ledger §4.3 (L124-131) records all three rows (`tier-1 gate rows` → `20/20`; `predicates named by ≥1 gate row` → `28/29`; `normative forbidden arrow` → `2`) and all three false closure bases. Independently confirmed: revision 3's §14.2 has **20** rows; revision 3's `→` occurrences are exactly 2 (`§8.4`, `§11`). The revision-3 ledger blob is not edited. |
| `MB-D` | live absolute team-identifier claim in §12.4 | **CLOSED** | The clause is narrowed to the declared/textual/convenience form: §12.4 L886 "**NOT RETAINED** — no standalone team-identifier field, and no declared or textual team-identifier value in any tracked artifact", immediately followed by the normative residual paragraph (L888-899) which says the identifier "**is structurally embedded** inside the retained `CodeDirectory`" and that the claim `"carries no team identifier"` "**is false and must never be written**". No co-existing absolute survives: §12.5 (L951) and §12.6 (L965-967) both explicitly reference §12.4 and disclaim the absence, and `P11` (L377) defers to §12.4. **Stated exactly once, referenced elsewhere** — verified. |
| `MB-E` | §8.4 defines `S8` as derived from the retained payload | **CLOSED** | §8.4 (L560-568) now defines `S8_VERIFIER_EXTRACTION_BYTES` as "**the exact bytes the verifier captures at `N5`** … defined byte-operationally … the whitespace-stripped `<?xml`…`</plist>` slice plus **one** trailing newline. Those **exact captured bytes are retained byte-exact**; `B1` hashes **those retained bytes**". The words "derived … from the retained payload" are gone; §8.7 (L650-652) states the phrase "re-derivation of `S8` from the retained payload" "**is not used in this revision**". The stated definition yields 767 + 1 = 768 bytes with sha256 `c6e5d058…`, i.e. the B1 constant — so the definitional reading no longer fails closed. |
| `MB-F` | §12.3 names the wrong predicate | **CLOSED** | §12.3 (L868) now reads "`P25` enforces this over the generation's tracked artifacts (`TABLE-PREDICATES`)". §5.2 assigns the raw-discovery prohibition to `P25` (L393), whose code is `RAW_DISCOVERY_RETAINED`. |
| `MB-G` | §3.1 `S2`/`S3`/`S4` digest-home cells "digest in `S10`" | **CLOSED (digest-home cells)** | §3.1 cells now read `digest recorded in S11` for `S2` (L163), `S3` (L164) and `S4` (L165). The new §3.1 paragraph (L174-179) states the single-valued rule, that `TABLE-EDGES` carries no `S10 ⟸ S2`/`S3`/`S4` edge, and that the `N6c` permitted set does not admit them. Verified: §4.4 `S10` rows (22–27) consume only `S0,S7,S9,S8,S11,S12`; §4.2 `N6c` (L249) permits `S0,S7,S8,S9,S11,S12`; `P18c` (L386) records anchor digests in `S11`. **See blocker B2** for a new defect introduced inside this same paragraph. |
| `MB-H.1` | edge-count attribution | **CLOSED** | §3.3 now names `V-4` as the check for the dependency-edge echo (L210), and `V-4`'s method (L1178) includes "require the row count to equal §3.3's declared edge echo". The echo has a count-bearing instrument. |
| `MB-H.2` | invariant-count attribution | **CLOSED (by deletion)** | The §3.3 row `Indexed invariants | 12 | §6 | V-12` is **deleted** (diff confirms the `-` line), and §6 no longer asserts "Twelve invariants hold" — it reads "The invariants below hold" (L412). `V-12` is repurposed as *Reachability and consumer closure* (L1186) and performs no invariant count. The uninstrumented echo no longer exists. |
| `MB-H.3` | §13.1 "Added in this revision" arithmetic | **UNMET / PARTIAL — BLOCKER B1** | The declared total is now correct (**seven**, computed: `candidate §13.1 \ rev2 §12.1` = 7 ids), but the **enumeration names eight** code names and includes `EVIDENCE_REFERENCE_UNRESOLVED`, which is **not new**: `rev2 §12.1` line 36 already contains `| EVIDENCE_REFERENCE_UNRESOLVED | a declared reference resolves to no arm of §8.4 | N7 | …`. The sentence is also internally incoherent: after listing all eight names it adds "the remaining two — `GATE_COVERAGE_INCOMPLETE` and `ENVELOPE_REFERENCE_NOT_ACCEPTED` — are the two named immediately above", but both are already in the list. `V-9`/`V-11` count table rows only and cannot detect this. |
| `MB-H.4` | §17 removed-code arithmetic | **CLOSED** | §17 no longer asserts a removed-code count. §13.1 states "**Eleven** codes are removed" (L1048). MEASURED by set difference `rev2 §12.1 \ candidate §13.1` = exactly 11 ids (the ten `OWNER_RULING_*` codes plus `SUPERSESSION_DELTA_INVALID`), matching the enumerated paragraph L1029-1032. Arithmetic is correct. |
| `MB-H.5` | normative forbidden-arrow uses | **CLOSED** | `grep -n "→" <spec>` returns exactly one line: L258, the ban statement itself ("The character `→` is **forbidden** in normative statements"). Lawful relations use `⟸` (L176, L177, L251, L262, L322, L423) and `≺`. |
| `MB-H.6` | stale §1.1 cross-references | **CLOSED (five listed refs)** | Revision 3's §1.1 contained `§7.6` (×2), `§11.4` (×2), `§9.1` (×2), `N8 row 22`, `§14`. The candidate's §1.1 contains none of them: row 2 now cites "the §7.2 authority path" (and §7.2 L454-457 does state that path), row 3 cites `§12.4/§12.5/§12.6`, row 4 no longer cites `§14`, row 8 dropped "`N8` row 22", and `§2.2`'s `§11.3` reference was corrected to `§12.4`. Residual **non-blocking**: §1.1 row 13 still points the closure domains at "§15" where they live at §16.2 — section numbers are declared navigational, not authority (§17's directory column is literally "Section (navigational)"). |
| `MB-H.7` | `V-18` expected-cell wording | **CLOSED** | `V-18`'s Expected cell is now "**zero bound occurrences** — no declared field carries any listed token. The instrument is **field-scoped, not text-scoped**" (L1192), and its Method says "inspect **every declared field** … require that **no field** is named or typed …". Satisfiable: `grep -n scope` shows only prose uses (headings, "design scope", "generation-scoped", the proof's own negative declaration); no declared field is named `scope`, and no field carries any of the six tokens. |
| `MB-H.8` | `V-20` rationale | **CLOSED** | `V-20`'s Method now says the scanner's domain is "this document's text **excluding this row's own method cell**, because that cell is required to name the patterns and is therefore a declaration of the domain, not an instance of it" (L1194). Satisfiable: `grep -nEi "TODO|TBD|FIXME|XXX|PLACEHOLDER"` finds no unfilled-work marker in the document; the only `placeholder` strings describe the check itself and the mandated `<repo-root>`/`<user-home>` placeholders of §12.6. |

**Section A result: `MB-A`, `MB-B`, `MB-C`, `MB-D`, `MB-E`, `MB-F`, `MB-G` CLOSED; `MB-H` PARTIAL (7 of 8 sub-items closed, `MB-H.3` open).**

---

## 3. Section B — `META-1` and `META-2` record honesty

### 3.1 Independent count of the frozen closeout's canonical rows

The frozen revision-3 closeout's table "Material blockers — canonical union (deduplicated)"
(`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-remediation-closeout.md` L120-129) has
**eight** identifier rows: `MB-A`, `MB-B`, `MB-C`, `MB-D`, `MB-E`, `MB-F`, `MB-G`, `MB-H`.
Exactly **seven** of them are `single`-kind defects (`MB-A`…`MB-G`); `MB-H` is labelled
"**Composite** cross-reference and record-accuracy set" and carries eight sub-items.

**`META-1` = NOT A DEFECT.** "seven distinct material defects plus one composite" decomposes its own
eight canonical rows (7 + 1 = 8) and does not assert a total that conflicts with the table.
I therefore disagree with any reading that treats `META-1` as a numeric defect. One **secondary,
non-blocking** observation: the preceding clause "The four lanes reported 10 distinct identifiers"
is not reproducible from the frozen bytes (the four certifier memos carry 14 lane-local blocker
identifiers and the closeout never states the counting unit); this does not change any value.

### 3.2 Independent count of the closeout's own `MB-1`…`MB-13` status classes

| Class | Count | Exact ids (from the closeout's own table, L152-167) |
|---|---|---|
| table-classified `CLOSED` | **10** | `MB-3`, `MB-4`, `MB-5`, `MB-7`, `MB-8`, `MB-9`, `MB-10`, `MB-11`, `MB-12`, `MB-13` |
| table-classified `NOT fully closed` | **3** | `MB-1`, `MB-2`, `MB-6` |

**`META-2` = IS A DEFECT.** The closeout's summary prose "**Six of thirteen are closed; seven require a
further pass**" (L168), repeated as "Six of thirteen material blockers are closed" (L263), contradicts
its own table, which classifies **10 closed / 3 not fully closed**. Correct values:
**Ten of thirteen are closed; three require a further pass** — `MB-1`, `MB-2`, `MB-6`.
Root cause: the value 7 is true in the *canonical* id space (seven single defects plus the `MB-H`
composite = 8 rows) and was reused in the *`MB-<n>`* id space, where the true value is 3.

### 3.3 This turn's ledger records the correct forward correction, and the closeout is not edited

| Check | Result |
|---|---|
| Ledger §4.1 states `META-1` is not a numeric defect, with the eight-row count | **CORRECT** — agrees with my independent count |
| Ledger §4.2 states `META-2` is a defect, gives the table-derived classes `10 CLOSED / 3 NOT fully closed` and the corrected wording "Ten of thirteen are closed; three require a further pass — `MB-1`, `MB-2` and `MB-6`" | **CORRECT** — agrees with my independent count |
| Frozen closeout not edited | **VERIFIED** — blob `5e28fef3…` identical at `7a1f75d9` (pre-turn) and at `HEAD` |
| Ledger §5/§9 disposition of the residual set | 10 identifier rows, `Dispositioned: 10. Undispositioned: 0.` — internally consistent for the residual set it declares |

**Section B result: `META-1` not a defect (secondary "10 identifiers" clause non-reproducible, non-blocking); `META-2` is the defect, correct values 10/3; the ledger records the correction correctly and does not edit the frozen closeout.**

---

## 4. Section C — prior `MB-1`…`MB-13` (revision-2 register), independently re-scored on the frozen candidate

| ID | Revision-3 closeout claim | My independent status | Evidence |
|---|---|---|---|
| `MB-1` | NOT fully closed | **CLOSED** | §12.4's absolute is narrowed and the structural residual is stated once with explicit anti-claim (see `MB-D` above). No surviving "no team identifier" absolute anywhere: L806 lists it among the sentences that "are all **false about this design** and must never be written". |
| `MB-2` | NOT fully closed | **CLOSED** | The stale-count class of `V-8`/`V-9` is structurally removed: every §3.3 echo names an authority table and a count-bearing check (`V-1…V-4,V-6,V-8,V-11,V-13,V-14,V-15`); `V-11` counts code **rows**, `V-8` counts `P`-rows, and no `V` row asserts a count its method cannot produce. The revision-3 ledger's three false `PASS` rows are corrected forward (ledger §4.3). *(A separate, new false count claim at §13.1 is blocker **B1**, tracked as `MB-H.3`, not as `MB-2`.)* |
| `MB-3` | CLOSED | **CLOSED** | `generation_applicability` does not exist: §2.2 (L114-115) lists it among the tokens **no** field carries; `grep` finds it only in that negative declaration. `I-12` is restated as a real consumer obligation (L425-426) and `V-12` checks consumer closure. |
| `MB-4` | CLOSED | **CLOSED** | §7.1-§7.4: authority values verifier-derived, `S3` echo-only, "The producer authors only `argv`, the declared output root and token, and `execution_mode`" (L463-464); `P1` compares every echo and fails closed; `P2` makes generation identity verifier-derived. No producer channel to elect a branch, and no branch exists. |
| `MB-5` | CLOSED | **CLOSED** | §8.6/P5b/§3.1: `B`'s commit SHA, tree SHA and member blob ids have exactly one later home (`S10`, plus the tracked ledger); `identity.json` carries only pre-`B` values (L501-506); `P5b` (L371) and code `SEAL_IDENTITY_HOME_INCOMPLETE` (L1007) enforce it; `V-16` checks zero self-reference. |
| `MB-6` | NOT fully closed | **CLOSED** | The definition sentence is repaired (see `MB-E`) and the consistency is now total: `P8` (L374) requires exact byte retention and is named by §14.2 row 7 with the transformation absent; §8.4 (L592-598) states the transformation is not required by `N8`, not required for B1 re-measurement, not a gate, and depended on by no predicate/code/gate row/check. I verified no §14.2 row mentions a payload→`S8` transformation. |
| `MB-7` | CLOSED | **CLOSED** | §12.4 L930-944: the property is proved by schema/domain, predicate and branch inspection; "The revision-2 instrument — a literal `grep` whose declared result was 0 hits while its own commit contained 14 — is **deleted**, and no replacement literal `grep` is used." No replacement literal grep exists. |
| `MB-8` | CLOSED | **CLOSED** | §8.3 L526-532 states the three boundaries: the `LC_CODE_SIGNATURE` **region** ends at EOF; the superblob does not; `20,464 − 7,248 = 13,216` zero-pad bytes are measured all-zero and carry no evidence value. |
| `MB-9` | CLOSED | **CLOSED** | §8.3 L534-540: the index is `12 + 5×8`; "**Each index entry carries only `(type, offset)`.** No index entry carries a length", with the derived-length rule stated. |
| `MB-10` | CLOSED | **CLOSED** | No repository-wide file/byte statistic remains in normative text; §1.1 row 12 records the deletion. The retained byte figures are the evidence-format measurements of the seal projection (L513-524) and the capability statements of §14.3, which are specific and still true at the base (the diff touches only the spec, the four lane memos and the ledger). |
| `MB-11` | CLOSED | **CLOSED** | The doubly-defined `V-24` is gone: §16.2 declares exactly two finite enumerated closure domains with the literal identifier as normalization key, and RC-D (L1224) restates the instrument as a membership check over those two literal sets. `A PRIOR_MATERIAL_SET` = 18 and `CURRENT_REMEDIATION_SET` = 13 as enumerated in the two named closeouts (verified against those closeouts' own 18 `P-MB-<n>` groups and 13 `MB-<n>` rows). |
| `MB-12` | CLOSED | **CLOSED** | The design record exists at the §7.2 authority path with blob `8259d48aac1bac40878a5288fc70e95f353431ac` (verified via `git hash-object`), is cited by `decision_record_id` in §2.2/§2.3/§7.2/§10.4/`P17`, and is byte-unchanged across `6b4ee264`, `7a1f75d9`, `HEAD`. §2.3 claims only `DURABLY_RECORDED_DESIGN_DECISION + REPOSITORY_RESOLVABLE`. §17's line-budget statement no longer asserts a falsifiable literal. *(The exact line count it defers to "this run's ledger" is not recorded there — see blocker B4.)* |
| `MB-13` | CLOSED | **REGRESSED — BLOCKER B3** | The candidate's §12.6 forward rule (L976-980) is violated **by this turn's own committed artifacts**, which is exactly the `MB-13` class: `grep -cE '/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+'` returns **1** for `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/ledger.md` (L7, the `**Worktree:**` line, which transcribes the concrete home-directory prefix plus username) and **1** for `…/lanes/NR4-normalization-yagni-assertion-inventory.md` (L11, a concrete session-store path under the home directory). The spec itself is clean (**0**). Additionally, §12.6 requires the scan result to be "recorded in the remediation run ledger"; this turn's ledger contains no occurrence of `scan`, `local-user-path`, `user-home` or `repo-root`, and its §11/§12 are still placeholders. I deliberately do **not** transcribe the offending literals into this memo. |

### 4.1 Table-derived counts

| Class | Count | Ids |
|---|---|---|
| `CLOSED` | **12** | `MB-1`…`MB-12` |
| `NOT FULLY CLOSED` | **0** | — |
| `REGRESSED` | **1** | `MB-13` |

### 4.2 Where the revision-3 closeout's status table disagrees with its summary prose

Reported in full in §3.2 above. The table says `10 CLOSED / 3 NOT fully closed`; the prose says
`6 / 7`. Correct: **10 closed / 3 not fully closed (`MB-1`, `MB-2`, `MB-6`)**. This turn's ledger
records exactly that correction (§4.2) and additionally re-scores `MB-1`, `MB-2`, `MB-6` as repaired
by the candidate — which my independent re-derivation confirms for `MB-1`, `MB-2` and `MB-6`.

---

## 5. Section D — prior `P-MB-1`…`P-MB-18` (final-review register)

Requirement statements are taken from the final-review closeout's own text
(`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md`, L50-88).

| ID | Requirement (final-review text, condensed) | Verdict | Evidence in the frozen candidate |
|---|---|---|---|
| `P-MB-1` | `I-1` satisfiable for `S1`/`S2`/`S3`; same-ordinal nodes mutually independent while `S2` renders from `S1` | **SATISFIED** | Ranks are `S1`=1, `S3`=1, `S4`=1, `S2`=2; `TABLE-EDGES` row 1 is `S2 ⟸ S1 RENDERS_FROM` (L285) satisfying `rank 2 > 1`; the declared root/token agreement is explicitly "a **predicate**, not a dependency" (§4.5 row 1, L327). No same-ordinal edge exists. |
| `P-MB-2` | second same-ordinal edge `S6 → S5` via `supersedes` | **SATISFIED** | `S5`/`S6` are not defined (§3.2); `TABLE-EDGES` has 28 rows with no equal-rank pair; all 28 rows satisfy strict rank decrease (re-derived). |
| `P-MB-3` | `V-4` mechanically evaluable and not blind to the decisive edges | **SATISFIED** | §4.4 is declared "the sole graph of record" and `V-4`/`V-5` are bound to `TABLE-EDGES` by identity (§15 L1202-1203); `V-4`'s method validates every row's rank cells, self-edge, duplicates and the row count. |
| `P-MB-4` | `→` not used in two opposite senses | **SATISFIED** | Two disjoint symbols declared (§4.3 L260-263); `→` occurs only in the ban statement. |
| `P-MB-5` | `S7` commit SHA has a resolvable home; `S7`'s consumer cell names `S10` | **SATISFIED** | §9.1 L663-664: "`S7`'s SHA is recorded **forward only**: its lawful in-graph home is `S10` (rank 3 < 8) and the tracked run ledger". §3.1 `S7` consumer cell now ends `…, `S10`` (L166). §9.4 declares `COMMIT_OBJECT_REFERENCE` arm (c). |
| `P-MB-6` | candidate-identity/dedup rule and multi-ruling precedence representable | **SATISFIED (by removal)** | No ruling candidate set exists; §2.2 removes the selector/​resolver/​supersession machinery, `P2` makes generation identity verifier-derived and fails closed on reuse. No "exactly one admissible candidate" obligation remains. |
| `P-MB-7` | "no valid ruling" default has a representable lifecycle; `P2`/§9.4 continue-and-apply-B1 consistent | **SATISFIED (by removal)** | There is no ruling artifact to be absent and B1 is unconditional (§10.2); no fail-closed column contradicts a continue-and-apply rule. |
| `P-MB-8` | `STANDING` not simultaneously admitted and forbidden | **SATISFIED** | `STANDING` is in no vocabulary, predicate or branch; §12.4 L930-941 proves it structurally; `V-18` checks it field-scoped. |
| `P-MB-9` | no dead codes; every code owned by exactly one predicate | **SATISFIED** | `OWNER_RULING_NOT_PRIOR`/`OWNER_RULING_SCOPE_MISMATCH` are absent (recorded as already removed in revision 2, §13.1 L1035-1036). I re-derived the predicate↔code mapping: 29 predicates ↔ 29 codes, one-to-one, no duplicates (`uniq -d` empty on both sides; set difference of the §5.2 code values and the §13.1 code tokens empty). |
| `P-MB-10` | permitted entitlement-key constant declared; anti-widening control computable | **SATISFIED** | §9.7 declares `PERMITTED_ENTITLEMENT_KEYS` (3 keys) and `PROHIBITED_ENTITLEMENT_KEYS` (4 keys) with C² authority and an explicit ban on deriving them from the bundle (L724-753); `P10` evaluates key closure at `N5`, gated by §14.2 row 9. |
| `P-MB-11` | no owner-authored value parameterizes B1 | **SATISFIED** | `P7` (L373): B1 is byte-exact and "**Unconditional in this revision**: no field, echo, artifact or environment can parameterize, disable or weaken it". `P8` is exact retention; no `baseline_value` field exists. |
| `P-MB-12` | tier labels honest; no undefined third label; `V-11` satisfiable | **SATISFIED** | Exactly four labels declared (§5.1 L348-355), all 29 §5.2 rows are `MACHINE_REQUIRES_TIER1`, §5.2 states "none is described as enforced anywhere in this document" (L400), `V-10` checks label honesty, and `V-11` now counts code rows (producible). |
| `P-MB-13` | `N8` gate table complete and direction-true; `P10`/`P18` have rows; no orphan `TARGET_SAFETY_NOT_VALIDATED` | **SATISFIED** | §14.2 rows 1–18 cover `P1…P21` (incl. `P10` at row 9 and `P18a`–`P18c` at row 14), row 19 covers `P22`, row 20 covers `P23`; `TARGET_SAFETY_NOT_VALIDATED` is removed with a stated reachability argument (§14.4). `grep` finds the token only in the removal narrative. |
| `P-MB-14` (`ARCHITECTURAL_DEFECT`) | the built/signed bundle's identity needs a durable home so `P9` can bind `S8`/`S9` to the artifact produced by `N4` | **SATISFIED** | A′ is unchanged and the architecture is not implicated: `N4a` writes into a **verifier-constructed** `O_EXCL` destination that is never caller-supplied (§8.1); `N4b` re-reads every governed field from the produced bundle and **is** commit `B` (`S9`), the single measurement subject (§8.2, `P6`); `SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY` plus `codeLimit`, page size and slot digests are sealed in `identity.json` and re-derivable from `B` (§8.5, §8.6); `P5a`/`P5b`/`P9`/`V-16` enforce freeze and identity-home completeness. |
| `P-MB-15` | raw-discovery-digest ledger loophole closed | **SATISFIED** | §12.3 (L862-869): "**No raw-discovery bytes, digest, fingerprint, or personal field may appear in ANY tracked artifact, including the tracked run ledger**"; `P25` enforces it; §14.2 row 18 scans tracked artifacts "including the run ledger". The historical `P24` misattribution is fixed (`MB-F`). |
| `P-MB-16` | designated-requirement form and team identifier not retained while forbidden | **SATISFIED (with disclosed structural residual)** | §12.4's table marks the designated-requirement expression, common name, email, personal name, subject-digest proxy and standalone team-identifier field `NOT RETAINED`; the requirements expression survives only as the CodeDirectory `−2` slot digest, and the team identifier only as an unavoidable structural byte with the residual stated once and an absolute claim explicitly forbidden (L888-899). |
| `P-MB-17` | residual `I-10`/`V-10` violations; `P17` coded; `S6` home; producer-chosen generation identity | **SATISFIED** | None of the listed fields (`generation_applicability`, `decision_time`, `baseline_value`, `supersedes`/`superseded_by`, `superseded_value`, `owner_visible_delta`) exists in any declared schema; `P17` is coded `AUTHORITY_CONSUMPTION_NOT_RECORDED`; `S6` does not exist; `P2` makes generation identity verifier-derived. |
| `P-MB-18` | verification-instrument and record-honesty overclaims (`V-12` instrument; `V-14`–`V-16` not static; §2.2 sub-stage assignment) | **SATISFIED** | `V-12` now has an explicit static method and states no false count; `V-14`/`V-15` are `DOCUMENT_CHECK` and `V-16` is honestly labelled `MACHINE_REQUIRES_TIER1`; §4.2 assigns the sub-stages to `N4`/`N6`, and `N8` creates no artifact. **Caveat:** this turn introduced a *new* unbound prose-derived assertion of the same family at §13.1 (`MB-H.3`, blocker B1); it is not one of `P-MB-18`'s named items, but the class is not fully eliminated. |

**Section D result: 18 / 18 requirements satisfied as named; no `P-MB-<n>` fails.** (Two caveats recorded: `P-MB-18`'s class recurs at §13.1 — blocker B1 — and `P-MB-16`'s residual is properly disclosed rather than erasure.)

---

## 6. Section E — this turn's own instruction requirements

| # | Requirement | Verdict | Evidence |
|---|---|---|---|
| E1 | every derived fact has exactly one authoritative home | **PARTIAL** | The §3.3 echoes each name an authority table and a count-bearing check; §17's directory is the single home of the table identifiers; §3.1 declares the digest homes single-valued. **Violations:** the §13.1 "Added in this revision" membership set (B1) is a derived fact asserted in prose, false, and re-derived by no check; §3.1 L177 and `TABLE-EDGES` row 8 give the `S9 ⟸ S2` edge **two conflicting types** (B2); the document's revision identity (REVISION 3 / run = spec-remediation / spec-writing base `d6a3b108…`) has no home consistent with this turn's record (B5). |
| E2 | stable semantic table identifiers are used for normative cross-references | **MET** | §17 declares the eight ids (`TABLE-NODES`, `TABLE-STAGES`, `TABLE-EDGES`, `TABLE-NONEDGES`, `TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`, `TABLE-VERIFICATION-CHECKS`); §3.3's `Checked by` cells, `P22`/`P23`, §3.1, §3.2, §4.4/§4.5, §13.1 and §15 bind by id, and §17's own column labels the section numbers "navigational". **Non-blocking:** a few normative-adjacent references still use a stage/section label (`§8.4` L592 "not required by `N8`"; `V-10`'s "§14.2"). |
| E3 | strong prose assertions bound to an authority/instrument or deleted | **PARTIAL** | `V-9`'s digit count and §3.3's invariant echo were deleted; §17's table counts, the removed-code count and the §3.3 attribution were corrected and bound. **Open:** §13.1's "seven codes are new" + the eight-name list + the "remaining two … named immediately above" clause is a strong, false, instrument-free prose assertion (B1). |
| E4 | document not grown merely by appending correction paragraphs | **MET** | `git diff 7778b5cf… 155c981e…` shows in-place rewrites (new §3.1 paragraph, rewritten §3.3 table, rewritten §14.2 prose and rows 19–21, rewritten `V-9`/`V-18`/`V-20`/`V-10`/`V-11`/`V-14`, rewritten §17) with **no** appended "corrections" section; net growth 1251 → 1306 lines (+55) inside the existing structure. |
| E5 | no architecture change (no node, stage, rank, predicate, code, check or gate row added without a stated replacement) | **MET** | Re-derived by id-set comparison: predicate ids identical (29), check ids identical (V-1…V-21), node ids identical (S0-S4,S7-S13), stage ids identical (N0…N8), rank values identical (0…9), failure-code sets identical between revision 3 and the candidate, edge count 28, non-edge count 3. The only structural addition is the §14.2 **aggregate row 19** (gate rows 20 → 21), which is stated and justified in `P22` and §14.2's new prose (the predicate↔gate mapping could not otherwise be total). **Note:** the `S9 ⟸ S2` `EDGE_TYPE` was relabelled `RECORDS_DIGEST` → `RECORDS_IDENTITY`; this changes no rank, node or topology, but is the source of blocker B2. |
| E6 | the formal design ruling was not rewritten | **MET** | `git hash-object docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` = `8259d48aac1bac40878a5288fc70e95f353431ac` at `HEAD`, and `git rev-parse <sha>:<path>` gives the same blob at `6b4ee264` (the revision-3 freeze) and at `7a1f75d9`. Byte-unchanged. |

---

## 7. Section F — independent falsification attempt

I attempted, from the frozen bytes and against the authority documents, to find ways the candidate is
materially wrong that Sections A–E do not cover. **Two findings succeeded**, and they are not cosmetic:

**F-1 (uncovered by A–E): the frozen candidate's own revision identity is stale and conflicts with the
record this turn's ledger commits.**
`git diff 7778b5cf… 155c981e…` begins at `@@ -36,23` — the header block (lines 1–16) was **not
touched**. The candidate therefore still declares:

- line 1: "Design Specification — **REVISION 3**";
- line 3: "**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`";
- line 5: "**Revision identity:** **REVISION 3.** Supersedes revision 2, whose frozen 1099-line identity was blob `1c0bc3e9…`";
- line 10: "**Spec-writing base SHA:** `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1`";
- §1.1 is still titled "**What revision 3 changes**" and its change log records only the revision-2→revision-3 deltas; it does **not** record any `MB-A`…`MB-H` change made by this turn.

Meanwhile the project's own record binds "revision 3" to different bytes: the frozen revision-3 closeout
pins `RESULT_REVISION revision 3` / `SPEC_BLOB 7778b5cf…` / `SPEC_LINES 1251` (closeout L41-45), this
turn's ledger §2 identifies the "remediated-against revision" as revision 3 = `7778b5cf…` / 1251 lines,
and the freeze commit message calls the candidate "**revision 4** normalization". So the artifact's own
§1 identity claim is unreconciled: a reader combining the candidate with the frozen closeout concludes
that "REVISION 3" has two different byte identities, and the change log of the bytes under review does
not describe the changes under review. This is exactly the record-honesty class this turn exists to
remove, and none of A–E names it.

**F-2 (only partly covered by B): the frozen candidate's accompanying run record is half-empty at the
frozen base, and it fails the candidate's own recording obligations.**
At `HEAD`, `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/ledger.md`
still carries live placeholder sections:

- §9.1 "*(populated from the NR lane findings and the parent's applied revision; see §12 for the frozen candidate)*" — **no per-blocker remediation detail**;
- §11 "Deterministic static battery — run by the parent on the frozen candidate *(populated after freeze; see §12)*" — **empty**, although ledger §4.3 itself states "the new ledger's battery (§11 below) is the authoritative re-measurement";
- §12 "Frozen candidate identity — *(populated after freeze)*" — **empty**; the frozen candidate's blob/sha256/lines are recorded nowhere in the run record;
- §13 "Lane dispositions — *(populated after the wave settles)*" — **empty**;
- §14 "End-of-turn synchronization — *(populated at end of turn)*" — **empty**;
- §6 promises "**Status after this turn's remediation** is recorded in §9", but §9 contains only the ten residual ids and **no `MB-1`…`MB-13` row**.

Consequently §12.6's required pre-commit scan record is absent (and the ledger itself contains a
concrete local-user-path value — blocker B3), and §17's deferral of the exact line count to "this run's
ledger" dangles.

**Attempted falsifications that failed (recorded for completeness).** I could not falsify: the 28-row
edge table (rank discipline, no self-edge, no duplicate ordered pair, exact non-edge-set equality — all
re-derived); the predicate↔code 29/29 bijection; the §3.3 echo arithmetic (12 nodes, 0 conditional,
9 stages, 5 sub-stages, 10 rank groups, 28 edges, 3 non-edges, 29 predicates, 29 codes, 21 checks,
21 gate rows, 8 tables — each equals the table it names); `V-10` producibility; the two closure domains'
cardinalities (18 and 13) and the revision-2 register's actual 33-row code table; the §1 authority blob
set (`c0b665d7…`, `f0d070f6…`, `f6b89017…`, `1454b464…` all MATCH `git hash-object`); `MB-A`…`MB-H`
minus `MB-H.3`; and `P-MB-1`…`P-MB-18`. No architectural blocker was found: A′ remains implementable as
specified and unchanged.

---

## 8. `VERDICT`

**`FV4_BLOCKED`**

Material blockers:

| # | Blocker | Class | Evidence |
|---|---|---|---|
| **B1** | `MB-H.3` not closed: §13.1 (L1041-1050) declares "**seven** codes are new" but enumerates **eight** names, and one of them — `EVIDENCE_REFERENCE_UNRESOLVED` — is present in revision 2's own `TABLE-CODES` (`rev2 §12.1` L36). The trailing clause ("the remaining two … are the two named immediately above") is incoherent, and no check (`V-9`/`V-11` count rows only) can detect the error. A false, unbound derived-fact assertion in the failure model; the exact defect class this turn exists to eliminate. | A / E1 / E3 | set difference `candidate §13.1 \ rev2 §12.1` = 7 ids, none of which is `EVIDENCE_REFERENCE_UNRESOLVED` |
| **B2** | §3.1 (L177-178) states "The separate `S9 ⟸ S2` `RECORDS_DIGEST` edge …", while `TABLE-EDGES` — declared "the sole graph of record" — row 8 reads `S9 | S2 | RECORDS_IDENTITY`. The contradiction was introduced by this same turn's edit (row 8 relabelled) inside the paragraph this turn added while closing `MB-G`. | A (`MB-G`/`MB-H`) | `git diff` row 8 `-RECORDS_DIGEST / +RECORDS_IDENTITY`; `grep -n RECORDS_DIGEST` L177 vs L292 |
| **B3** | `MB-13` REGRESSED: this turn's own newly committed tracked artifacts transcribe concrete local-user-path values — `ledger.md` L7 and `lanes/NR4-normalization-yagni-assertion-inventory.md` L11 — violating the candidate's own §12.6 forward rule ("no concrete local username, home-directory prefix … is transcribed into any new tracked document"), and the ledger records no scan result (§11/§12 empty; zero occurrences of `scan`/`user-home`/`repo-root`). | C / F2 | `grep -cE '/Users/…|/home/…'` = 1 and 1 (spec = 0; spec unchanged) |

Supporting (record-level) findings, each independently verified, that also warrant remediation:
**F-1** stale self-identity (`REVISION 3` / run = spec-remediation / spec-writing base `d6a3b108…`,
with no change-log entry for this turn's changes) and **F-2** the half-empty run ledger
(§9.1, §11, §12, §13, §14 placeholders; §6's promised `MB-1`…`MB-13` statuses absent from §9).

Non-blocking comments: §1.1 row 13 points the closure domains at §15 instead of §16.2 (section numbers
are declared navigational, not authority); §8.4's `N8` reference could cite `TABLE-TIER1-GATE`;
§14.2's taxonomy names rows 1–18, 19 and 20 but leaves row 21 (the `S9` later-re-measurement row)
outside `P22`'s domain and outside every predicate (pre-existing since revision 3, not a regression).

---

## 9. `NON_ACTIVITY`

`REVIEW_ONLY` was honoured. I edited exactly one file (this memo) and performed exactly one `git add`
plus one `git commit` of that single file on my own branch. I pushed nothing, spawned no children, and
performed no implementation, plan writing, build, signing, `codesign` mutation, live Stage-B probe,
provider/cloud activity, model download, dependency install, protected/archive/scored-media touch, gate
promotion, destructive Git operation, force push, `git clean` or hard reset. All subject and authority
documents were read read-only from the object database and the worktree; subjects were not modified
(the spec is byte-identical to `FROZEN_SPEC_BLOB`). No personal signing value, and no **new**
local-user-path occurrence, was transcribed into this memo — the two observed occurrences are described,
not quoted, precisely so that this lane does not add a third.
