# FW2 — Wave-2 Final-Review Certifier Lane: Complete Requirements Re-Review

**Lane:** `FW2` — wave-2 final-review certifier lane. Scope: **complete requirements re-review — no sampling.**
**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-normalization`
**Frozen base SHA:** `2d21685795822c23157a234614d7d5bf0245ff2e`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/FW2`
**Worktree:** `/tmp/g0norm/FW2` (an isolated scratch worktree of `video-intelligence-pipeline`).
**Mode:** **`REVIEW_ONLY`.** I edited **nothing** except this memo. Exactly one `git add` and one
`git commit` of this single file on my own branch. Nothing pushed. No child spawned. No nested delegation.

## 1. Header — effective model/reasoning and verified subject identity

| Item | Value |
|---|---|
| Intended assignment | `deepseek-flash` / reasoning `high` |
| **Effective model / reasoning (observed from my own session descriptor)** | `agentProvider: deepseek-official`, `agentModel: deepseek-flash`, `agentReasoningEffort: high` — read from `<user-home>/.dsh/sessions/<project-session-dir>/<my-session-id>/session.v3.jsonl.zstd`, record `{"type":"subagent/descriptor", … "agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}`, `mode: continuable`, `label: "FW2 complete requirements re-review"`. Parent session `session-38bc4ce2-075d-4931-9679-31620b225cd3`. **`VERIFIED EFFECTIVE`.**
| Session id | `328c96f5-807a-407f-85bc-58972bcb8736` |

**Verified subject identity (computed by me at the frozen base, before and after reading):**

```
git hash-object  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
  -> 5eef39e8526d7b3b08cae969d5a843ae1a1fc785   (== FROZEN_SPEC_BLOB)
shasum -a 256    (same path)
  -> 7b0f62b424b7e73438ae9c8eca4a6ee6f021195e352ff8b23c1a7a968ac22b5c   (== FROZEN_SPEC_SHA256)
wc -l            (same path) -> 1320            (== FROZEN_SPEC_LINES)
git rev-parse HEAD -> 2d21685795822c23157a234614d7d5bf0245ff2e  (== FROZEN_BASE_SHA, clean tree)
design ruling docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
  -> 8259d48aac1bac40878a5288fc70e95f353431ac   (== the claimed ruling blob)
```

**REVISION 4** is the frozen subject (`## 1. Authority …` header, L1–L31). All measurements below are from
these exact bytes; the blob was re-verified unchanged after every read.

**Immutable authorities re-verified unchanged by this turn** (`git rev-parse 7a1f75d9:<p> == git rev-parse 2d216857:<p>`):
revision-3 remediation closeout `5e28fef30b5ae7e0084596a93494ddc9b4ba5b57`; revision-2 register
`0ee88e0ef421a3a5e1cd640e9daa56f4da5c063e`; final-review register `0a6c7fad4e9ffa985ddb332b23143c3ca3026b91`;
revision-3 remediation ledger `99d71fd8c59f5b30ec8b6989539c39777f7840c9`.

**Method.** Every disposition below was re-derived from the frozen bytes with my own commands (a scratch
battery under `/tmp/fw2/`, outside the repository, plus direct `git cat-file`/`grep`/`shasum`/`python3`
reads). No ledger claim was accepted as evidence. The wave-1 (`FV1`–`FV4`) memos are **not present in the
frozen base tree** — they live only on their own lane branches — so I read them read-only with
`git show agent/run-…/FV<n>:<path>`.

---

## 2. Section A — this turn's canonical residual set `MB-A`…`MB-H` (+ all eight `MB-H` sub-items)

Mechanically re-derived counts used throughout: `TABLE-NODES` **12**; `TABLE-STAGES` **9** (+5 sub-stages);
rank groups **10** (`0`…`9`); `TABLE-EDGES` **28** rows, 0 rank violations, 0 self-edges, 0 duplicate
ordered pairs; `TABLE-NONEDGES` **3** (exactly the equal-rank pair set); `TABLE-PREDICATES` **29**;
`TABLE-CODES` **29**; `TABLE-VERIFICATION-CHECKS` **21**; `TABLE-TIER1-GATE` **21**; §17 directory **8**.
Every one of the twelve §3.3 echoes equals its table. Predicate↔code is a 29/29 bijection both ways
(0 orphans, 0 unnamed). All twelve `TABLE-NODES` consumer cells are non-empty. `→` occurs **once**, at L266,
inside the ban statement.

| ID | Frozen revision-3 defect | Disposition on the frozen candidate | Evidence (frozen bytes) |
|---|---|---|---|
| `MB-A` | `V-9` asserted a digit-bearing code-token count its own §13.1 falsified | **CLOSED** | `V-9`'s method (L1197) now reads "The instrument counts **rows and tokens**, and makes **no** claim about how many code names happen to contain a digit"; the assertion is **deleted, not corrected**. Measured against the frozen §13.1: 2 digit-bearing tokens (`S8_NOT_RETAINED_EXACTLY`, `GENERATION_B_TIER1_GATE_UNMET`), asserted nowhere. |
| `MB-B` | `P22` named by no §14.2 row; `P23` self-referential; §14.2 misattributed the coverage clause to `P22` | **CLOSED** | `P22` is the **aggregate** predicate (L398) and is named by `TABLE-TIER1-GATE` row 19 (L1117, conjunction of rows 1–18); `P23`'s domain excludes `P23` itself (L399) and is discharged by row 20 (L1118). §14.2 L1121–L1126 attributes coverage to `P23` and the aggregate to `P22`, declares four row kinds, and puts row 21 outside `P22`'s domain. Measured: all 29 predicate ids are named by ≥1 of rows 1–20; ungated set = ∅. Revision 3's table had **20** rows against a declared echo of 21; the candidate has **21** rows and echo **21**. |
| `MB-C` | Frozen revision-3 ledger §11 recorded false `PASS` rows and false closure bases | **CLOSED (forward only)** | Ledger §4.3 records all three false rows (`tier-1 gate rows` 21/21 → **20/20**; `predicates named by ≥1 gate row` 29/29 → **28/29**, `P22` unnamed; `normative forbidden arrow` 0 → **2**) and the three false bases (`P-MB-4`, `P-MB-15`, `P-MB-18`). The frozen revision-3 ledger is **not edited** (blob `99d71fd8…` identical at `7a1f75d9` and `2d216857`). |
| `MB-D` | §12.4 carried a live absolute team-identifier claim contradicted by the retained `CodeDirectory` | **CLOSED** | §12.4's field-table row (L894) is narrowed to "no standalone team-identifier field, and no **declared or textual** team-identifier value in any tracked artifact", scoped by its own next sentence to the declared/textual/convenience rule. L896–L907 states the single normative rule (**minimization, not fictional byte erasure**), discloses the structural embedding in the un-elidable `CodeDirectory`, and names the "carries no team identifier" claim false and forbidden. §10.5 (L814) bans that sentence; §12.5 (L959) and §12.6 (L975–L977) explicitly reference §12.4 and disclaim absence. Measured: 0 absolute-absence claims; the team-identifier value is **not transcribed** (0 hits). |
| `MB-E` | §8.4 still *defined* `S8` as derived from the retained payload | **CLOSED** | §8.4 (L568–L576) defines `S8_VERIFIER_EXTRACTION_BYTES` as **the exact bytes the verifier captures at `N5`**, "defined byte-operationally and independently of how the capture was redirected". The transformation paragraph (L592–L606) is `OPTIONAL / EXTRA`, is named by no `TABLE-TIER1-GATE` row, and §8.7 (L658) states the "re-derivation of `S8` from the retained payload" phrase **is not used**. Independent fixture re-derivation: stderr-merged capture 994 B → `<?xml`…`</plist>` slice **767 B** → collapse inter-tag whitespace + one trailing newline = **768 B**, sha256 `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` = the §10.2 B1 constant. The definitional reading does **not** fail B1. |
| `MB-F` | §12.3 named `P24` where the governing predicate is `P25` | **CLOSED** | §12.3 (L876) now reads "`P25` enforces this over the generation's tracked artifacts (`TABLE-PREDICATES`)". `P24` occurs only at its own §5.2 row (L400) and its own gate row 17 (L1115). |
| `MB-G` | `TABLE-NODES` cells for `S2`/`S3`/`S4` said "digest in `S10`" | **CLOSED** | Cells now read "digest recorded in `S11`" (L172 `S2`, L173 `S3`, L174 `S4`). §3.1's single-valued paragraph (L183–L187) types `S9⟸S2` and `S8⟸S2` as `RECORDS_IDENTITY`, `S12⟸S2` as `RECORDS_DIGEST`, and states `S10` is not a digest home for any of `S1`…`S4`; `TABLE-EDGES` carries no `S10 ⟸ S2/S3/S4` row (rows 22–27 consume only `S0,S7,S9,S8,S11,S12`); §4.2 `N6c` does not admit them. Measured: 0 offending cells. |
| `MB-H` (composite) | cross-reference / attribution / count-accuracy set | **CLOSED — all eight sub-items independently verified** (below) | — |
| `MB-H`.1 edge-count attribution | §3.3 credited the edge-count echo to a check that does not count rows | **CLOSED** | §3.3 (L218) names `V-4` as `Checked by`; `V-4`'s method (L1192) requires "the row count to equal §3.3's declared edge echo". |
| `MB-H`.2 invariant-count attribution | §3.3 credited the indexed-invariant echo to a check that counts no invariants | **CLOSED (by deletion)** | No `Indexed invariants` row remains among §3.3's 12 rows; §6 (L420) reads "The invariants below hold" with **no** count; `V-12` (L1200) is *Reachability and consumer closure* and performs no invariant count. |
| `MB-H`.3 §13.1 added-code arithmetic | The list declared seven but enumerated eight, including the pre-existing `EVIDENCE_REFERENCE_UNRESOLVED`, plus a self-contradictory trailing clause | **CLOSED** | §13.1 (L1050–L1056) now enumerates **exactly seven** names and no other, with no trailing clause. Measured set difference (rev2 §12.1 → candidate `TABLE-CODES`): **7** = exactly `AUTHORITY_ECHO_MISMATCH`, `AUTHORITY_CONSUMPTION_NOT_RECORDED`, `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `GATE_COVERAGE_INCOMPLETE`, `RAW_DISCOVERY_RETAINED`, `S8_NOT_RETAINED_EXACTLY`, `SEAL_IDENTITY_HOME_INCOMPLETE`. `EVIDENCE_REFERENCE_UNRESOLVED` **is present in revision 2** and is correctly absent from the added list. |
| `MB-H`.4 §17 removed-code arithmetic | §17 asserted "twelve failure codes" removed where the true value was 11 | **CLOSED** | §17 no longer asserts a removed predicate/failure-code count (L1306–L1309); §13.1 (L1056–L1058) states **eleven** removed and the derivation `33 − 11 + 7 = 29`. Measured removed set (rev2 §12.1 → candidate) = **11** (the ten `OWNER_RULING_*` codes plus `SUPERSESSION_DELTA_INVALID`). §17's surviving "ten dependency edges and four declared non-edges" is also correct (rev2 38→28 edges; 7→3 non-edges). |
| `MB-H`.5 normative forbidden-arrow uses | 2 normative `→` uses survived | **CLOSED** | Exactly **one** `→` occurrence in the document, at L266 — the ban statement itself. Lawful relations use `⟸`/`≺`. |
| `MB-H`.6 stale §1.1 cross-references | §1.1's change log pointed at revision-2 section numbers that do not exist in revision 3 | **CLOSED** | All 57 this-document `§N.M` references resolve to an existing heading. The only unresolved ones are explicitly external: `§6.3` (design record), C² rev-6 `§11.5`, C² `§15.3`, C² `§28`. |
| `MB-H`.7 `V-18` expected-cell wording | Expected cell was not literally satisfiable for its field-scoped Method | **CLOSED** | `V-18`'s Expected (L1206) is "**zero bound occurrences** — no declared field carries any listed token. The instrument is **field-scoped, not text-scoped**", matching its Method. No declared field carries `od_1_reading`, `baseline_policy`, `supersession_permitted`, `generation_applicability`, `scope`, or `STANDING`; every surviving occurrence of those tokens is a negative declaration, a ban statement, or `V-18`'s own domain declaration. |
| `MB-H`.8 `V-20` rationale | `V-20`'s stated rationale was factually wrong | **CLOSED** | `V-20`'s Method (L1208) states the true reason for the self-exclusion: the method cell "is required to name the patterns and is therefore a declaration of the domain, not an instance of it". Measured placeholder hits outside that cell: 0. |

**Section A result: `MB-A`…`MB-G` and all eight `MB-H` sub-items = CLOSED. No `PARTIAL`, no `UNMET`.**

---

## 3. Section B — `META-1` and `META-2`

**Canonical union table row count (measured).** The frozen revision-3 closeout's table "Material blockers —
canonical union (deduplicated)" has exactly **8** identifier rows: `MB-A`, `MB-B`, `MB-C`, `MB-D`, `MB-E`,
`MB-F`, `MB-G`, `MB-H`.

**`MB-1`…`MB-13` status classes (measured from the closeout's own table).** 13 rows; **`CLOSED` = 10**
(`MB-3`, `MB-4`, `MB-5`, `MB-7`, `MB-8`, `MB-9`, `MB-10`, `MB-11`, `MB-12`, `MB-13`); **`NOT fully closed` = 3**
(`MB-1`, `MB-2`, `MB-6`).

| ID | Verdict | Correct values | Ledger record |
|---|---|---|---|
| `META-1` | **NOT a numeric defect.** The sentence "seven distinct material defects plus one composite" equals the table's 8 rows (7 + 1). | canonical table = **8** rows; **7** distinct + **1** composite | Ledger §4.1 records exactly this, plus one secondary **non-blocking** observation: the preceding clause "The four lanes reported 10 distinct identifiers" is not reproducible from the four certifier memos, which carry **14** lane-local identifiers (`RR1-MB-1`…`4`, `MB-RR2-1`…`3`, `RR3-MB-1`/`2`, `MB-α`…`MB-ε`); the counting unit is undefined. Recorded, not corrected as a blocker. |
| `META-2` | **IS a defect.** The prose "Six of thirteen are closed; seven require a further pass" (L168, repeated at L263) contradicts the closeout's own table. | **10 of thirteen closed; 3 require a further pass** — `MB-1`, `MB-2`, `MB-6` | Ledger §4.2 states `META-2` is a defect, gives the table-derived classes **10 `CLOSED` / 3 `NOT fully closed`** with the same ids, records the root cause (the value 7 is true in the *canonical* id space and was reused in the *`MB-<n>`* id space), and states the corrected wording. **Correct.** |

**Frozen closeout not edited (verified).** `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-remediation-closeout.md`
resolves to blob `5e28fef30b5ae7e0084596a93494ddc9b4ba5b57` at the pre-turn controller head `7a1f75d9`, at
`95547c7c`, at the frozen base `2d216857`, and in the working tree. Its only two commits are `6b4ee264` and
`7a1f75d9`; neither is a revision-4 turn commit. The forward correction is recorded **only** in this turn's
ledger (§4.1, §4.2).

---

## 4. Section C — prior `MB-1`…`MB-13`, re-scored on the frozen candidate

Table-derived counts of the frozen closeout's own register — 10 `CLOSED` / 3 `NOT fully closed` — are recorded
in §3 above; its summary prose ("six / seven") disagrees with its own table and is reported as `META-2`.
Status below is the **frozen candidate's** status, re-derived independently.

| ID | Revision-3 closeout class | Frozen-candidate status | Evidence |
|---|---|---|---|
| `MB-1` | NOT fully closed | **CLOSED** | The absolute team-identifier claim is gone: §12.4's row is scoped to declared/textual/convenience and the structural residual is stated once, positively, with an explicit anti-claim; §10.5 bans the "no team identifier is retained anywhere" sentence. Measured: 0 absolute-absence claims; value not transcribed. |
| `MB-2` | NOT fully closed | **CLOSED** | Every one of the twelve §3.3 echoes is a *derived echo* naming its authority table and a count-bearing check (`V-1`, `V-2`×3, `V-3`, `V-4`, `V-6`, `V-8`, `V-11`, `V-13`, `V-14`, `V-15`); all twelve values re-derive exactly. `V-8`/`V-11` count rows and carry no literal. `V-9` carries no digit-count claim. |
| `MB-3` | CLOSED | **CLOSED** | `generation_applicability` exists nowhere as a field: only §1.1's removal note, §2.2's negative declaration, and `V-18`'s forbidden-token list. The branch layer and its resolver are absent. |
| `MB-4` | CLOSED | **CLOSED** | §7.1–§7.4: authority values verifier-derived from repository authority; `S3` may only echo; `P1` compares every echo and fails closed; `P2` makes generation identity verifier-derived. No producer-authored value selects a policy; there is no branch. |
| `MB-5` | CLOSED | **CLOSED** | §8.6/§8.2/`P5b`: `B`'s commit SHA, tree SHA and member blob ids have exactly one later home (`S10`, plus the tracked ledger); `identity.json` carries only pre-`B` values; code `SEAL_IDENTITY_HOME_INCOMPLETE` and `V-16` enforce the fixed-point rule. |
| `MB-6` | NOT fully closed | **CLOSED** | The `S8` definition is byte-operational (see `MB-E`), `P8` requires exact retention, the transformation is `OPTIONAL / EXTRA` and named by no gate row, and §8.7/§11 agree. Independent fixture re-derivation reproduces 768 B / `c6e5d058…`. |
| `MB-7` | CLOSED | **CLOSED** | §12.4 (L938–L952) proves `GENERATION_SCOPED_ONLY` structurally by schema/domain, predicate and branch inspection; the revision-2 literal `grep` is deleted and no replacement literal grep is used. |
| `MB-8` | CLOSED | **CLOSED** | §8.3 (L534–L540) states the three boundaries distinctly: the `LC_CODE_SIGNATURE` region ends at EOF; the superblob does not; `20,464 − 7,248 = 13,216` all-zero pad bytes carry no evidence value. Re-measured on the preserved fixture: region ends at 279,856 = EOF, pad 13,216 all zero. |
| `MB-9` | CLOSED | **CLOSED** | §8.3 (L542–L548): each 8-byte index entry carries only `(type, offset)`; lengths are derived. Re-measured: 5 entries, header + 5×8 = 52 bytes, no length field. |
| `MB-10` | CLOSED | **CLOSED** | No repository-wide file/byte statistic remains in the normative text (0 hits for the historical `206`/`8,011,923` figures); the surviving figures describe the evidence format and are fixture-anchored. |
| `MB-11` | CLOSED | **CLOSED** | §16.2 declares exactly two finite, explicitly enumerated closure domains with the literal identifier as normalization key; lane-local historical ids are explicitly out of domain. |
| `MB-12` | CLOSED | **CLOSED** | The durable design record exists at the §7.2 authority path (blob `8259d48a…`), carries the unique `decision_record_id`, refutes `CRYPTOGRAPHIC_OWNER_ATTESTATION`, and is cited by decision-record id; the spec's design authority does not depend on the state surface. |
| `MB-13` | CLOSED | **CLOSED** | §12.6 states the guarantee's scope exactly once (L964–L969) and treats every later scope reference as a reference (L979); historical appearances are recorded as `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` without rewriting history. Measured on every artifact this turn created or modified (spec, ledger, `battery.py`, `NR1`–`NR4`): **0** local-user-path occurrences. |

**Section C result: all thirteen = CLOSED; none NOT FULLY CLOSED; none REGRESSED.**

---

## 5. Section D — prior `P-MB-1`…`P-MB-18`

Requirement per the frozen final-review closeout (`docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md`).
All eighteen are **SATISFIED** by the frozen candidate.

| ID | Requirement it names | Status | Evidence |
|---|---|---|---|
| `P-MB-1` | same-ordinal independence must not be falsified by the render/dependency model | **SATISFIED** | `TABLE-EDGES` row 1 (`S2 ⟸ S1`, ranks 2>1) and `TABLE-NONEDGES` rows 1–3 state the three rank-1 pairs with independence bases; `S3` carries no copy/digest/path of `S1` (L173) and `S2`'s only edge is `S1`. |
| `P-MB-2` | no second same-ordinal edge via `supersedes` | **SATISFIED** | `S5`/`S6` and all supersession machinery are removed; no `supersedes` field exists. |
| `P-MB-3` | the edge instrument must be mechanically evaluable | **SATISFIED** | `TABLE-EDGES` is the sole graph of record with explicit rank cells on every row; `V-4` evaluates `CONSUMER_RANK > CONSUMED_RANK`, self-edges, duplicates, rank membership and row count → 0 violations. |
| `P-MB-4` | `→` must not be used in two opposite senses | **SATISFIED** | `→` is forbidden (L266) and occurs once, in the ban statement; `⟸`/`≺` are the only relation symbols. |
| `P-MB-5` | `S7`'s commit SHA must have a resolvable home | **SATISFIED** | §9.4 declares `COMMIT_OBJECT_REFERENCE` (arm (c)) and forbids resolving a commit SHA as a file path; `TABLE-EDGES` row 23 has `S10 ⟸ S7` `NAMES_COMMIT`; `S7`'s consumer cell includes `S10`. |
| `P-MB-6` | no unsatisfiable "exactly one admissible candidate" obligation | **SATISFIED** | The candidate/ruling domain is removed with the branch layer; no predicate reads a candidate set. |
| `P-MB-7` | the "no valid ruling" lifecycle must be representable | **SATISFIED** | There is no ruling artifact to be absent and B1 is unconditional (`P7`); the default-lifecycle obligation is discharged by removing the branch. |
| `P-MB-8` | `STANDING` must not be simultaneously admitted and forbidden | **SATISFIED** | `STANDING` is admitted by no vocabulary, predicate or branch; `V-18` is field-scoped and every occurrence is a negative declaration or ban statement. |
| `P-MB-9` | no dead codes | **SATISFIED** | `OWNER_RULING_NOT_PRIOR`/`OWNER_RULING_SCOPE_MISMATCH` are absent; predicate↔code is a 29/29 bijection with 0 orphans and 0 unnamed codes. |
| `P-MB-10` | the permitted entitlement-key constant must be declared | **SATISFIED** | §9.7 declares `PERMITTED_ENTITLEMENT_KEYS` (3) and `PROHIBITED_ENTITLEMENT_KEYS` (4) with C² authority; `P10` consumes them; the renderer emits exactly the three permitted keys. |
| `P-MB-11` | no owner-authored `baseline_value` loosely bound to B1 | **SATISFIED** | No owner-authored baseline field exists; `P7` compares `sha256(S8)` to the normative constant in §10.2 and is unconditional. |
| `P-MB-12` | tier labels honest; no undefined third label; the code instrument satisfiable | **SATISFIED** | Exactly four §5.1 labels; all 29 predicates are `MACHINE_REQUIRES_TIER1`; the sole `MACHINE_AVAILABLE_NOW` use is `V-21`, declared as the single exception; `V-11` counts code rows → 29. |
| `P-MB-13` | the gate must be complete and direction-correct | **SATISFIED** | §14.2 rows cover `P10` (row 9) and `P18a`–`P18c` (row 14); `TARGET_SAFETY_NOT_VALIDATED` and its predicate are removed with a stated reason (§14.4); no branch-dependent prerequisite row exists. |
| `P-MB-14` | (`ARCHITECTURAL_DEFECT`) the built/signed bundle's identity must have a durable home | **SATISFIED** | A′ is unchanged: `N4a` writes into a verifier-constructed `O_EXCL` destination that is never caller- or producer-selected (§8.1); `N4b` re-reads every governed field from the produced bundle and **is** commit `B` (`S9`), the one measurement subject (`P6`); the stable CodeDirectory identity is sealed in `identity.json` and re-derivable from `B` (§8.5, §8.6); `P5a`/`P5b`/`P9`/`V-16` enforce freeze and identity-home completeness. |
| `P-MB-15` | the raw-discovery ledger loophole must be closed | **SATISFIED** | §12.3: "**No raw-discovery bytes, digest, fingerprint, or personal field may appear in ANY tracked artifact, including the tracked run ledger**"; `P25` enforces it; §14.2 row 18 scans tracked artifacts including the run ledger. |
| `P-MB-16` | the designated-requirement form / team identifier overclaim must be resolved | **SATISFIED** | §12.4 eliminates the CN, email, personal name, designated-requirement expression, subject-digest proxy and every redundant team-identifier **field**, and discloses the team identifier's structural embedding in the un-elidable `CodeDirectory` as a named residual instead of overclaiming absence; C² §28's designated-requirement *form* is honoured at the code-signing layer. |
| `P-MB-17` | no unbound field / uncoded predicate / producer-chosen generation identity | **SATISFIED** | The listed residual fields (`generation_applicability`, `decision_time`, `baseline_value`, `supersedes`/`superseded_by`, `superseded_value`, `owner_visible_delta`) do not exist; `P17` is coded (`AUTHORITY_CONSUMPTION_NOT_RECORDED`); generation identity is verifier-derived (`P2`); `V-12` checks consumer closure and every `TABLE-NODES` row names ≥1 consumer. |
| `P-MB-18` | verification-instrument and record-honesty overclaims must be corrected | **SATISFIED** | `V-12` now has an instrument (reachability/consumer closure, measured producible); `V-14`/`V-15` are honest `DOCUMENT_CHECK`s that re-count their own tables (21, 8); `V-16` is honestly `MACHINE_REQUIRES_TIER1` and not executed; §4.2 assigns the sub-stages and no §2.2 row does; every count-bearing check re-counts the table it names. |

**Section D result: 18/18 SATISFIED. None unsatisfied.**

---

## 6. Section E — this turn's instruction requirements

| # | Requirement | Status | Evidence / residual |
|---|---|---|---|
| 1 | Every derived fact has exactly one authoritative home | **MET** | Each of the twelve §3.3 echoes names one authority table and one re-deriving check; the stable-identifier list is declared once, in §17 (the ledger records **no second copy**); §17 and the ledger §10 both state this single-home rule. Residual (non-blocking): §17's prose states "**eight** stable table identities … and that is deliberately **not** restated here", a self-contradictory restatement of the §3.3 echo (it does name `V-15`, so §3.3's rule is not broken); §14.2's "All 29 predicates …" likewise restates the `V-8`/`V-10`-checked predicate count; §3.3's `Stages` echo cell says "row count of `TABLE-STAGES` (§4.1)" while §17 maps `TABLE-STAGES` across §4.1 **and** §4.2 — `V-2` nonetheless produces both values (9 and 5) exactly. |
| 2 | Stable semantic table identifiers are used for normative cross-references | **MET** | Eight identifiers are declared once in the §17 directory and used for the normative cross-references that carry authority (`TABLE-EDGES` as the sole graph of record, `TABLE-PREDICATES`, `TABLE-CODES`, `TABLE-TIER1-GATE`, `TABLE-NONEDGES`, `TABLE-NODES`, `TABLE-VERIFICATION-CHECKS`, `TABLE-STAGES`). Residual (non-blocking): several `V-*` Method cells still cite the section a table lives in (e.g. `V-1` "§3.1", `V-8` "§5.2") rather than the identifier; the mapping id→section is declared once in §17 and each section holds exactly one table, so no instrument becomes unrunnable. |
| 3 | Strong prose assertions are bound to an authority/instrument or deleted | **MET** | The banned sentences of §10.5 (including "the superblob ends exactly at EOF", "the retained index carries each blob's length", "no team identifier is retained anywhere", "because they are separate, they are sound", "the signature protects the bundle", "B1 may be parameterized by a generation-scoped ruling") do not occur; the surviving strong claims name their authority (e.g. §14.2's coverage claim is backed by `V-10`/`P22`/`P23`; §15's closing paragraph binds every count-bearing row to the table it names; §16.2's domains name their closeouts and normalization key). |
| 4 | The document was not grown merely by appending correction paragraphs | **MET** | rev3→rev4 is `+220 / −151` = net **+69** lines (1251→1320). The heading set is structurally identical (71 vs 71); the only heading changes are the title (`REVISION 4`), `§1.1`'s title, and `§4.4`/`§4.5`/`§13.1` gaining their stable identifiers. **No section was appended.** |
| 5 | No architecture change (no node, stage, rank, predicate, code, check or gate row added without a stated replacement) | **MET** | rev3→rev4: nodes 12→12, stages 9→9, rank groups 10→10, predicates 29→29 (**identical ids**), failure codes 29→29 (**identical token set**), verification checks 21→21 (**identical ids**) — no addition in any of those classes. The single gate-table change is `20 → 21` rows: the added row is the `P22` aggregate row that revision 3 lacked, declared in §14.2's four-row-kind model (capability 1–18, aggregate 19, closure 20, re-verification 21) and required by `MB-B`; §17's "must not add … without naming why" rule is honoured by that stated model. `A′` is unchanged. |
| 6 | The formal design ruling was not rewritten | **MET** | `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md` hashes to `8259d48aac1bac40878a5288fc70e95f353431ac`. Its only touching commit is `6b4ee264` (the revision-3 remediation); no revision-4 turn commit modifies it. |

**Section E result: 6/6 MET** (with the non-blocking residuals recorded above).

---

## 7. Section F — wave-1 remediation verification (`R-1`…`R-6`)

The wave-1 memos are not in the frozen base tree; I read them read-only from their own branches:
`FV1-graph-predicates-gate-closure.md` (verdict `FV1_CERTIFIED`, 4 non-blocking),
`FV2-s8-seal-privacy-artifact-homes.md` (`FV2_BLOCKED`, 2 blocking),
`FV3-record-honesty-cross-references.md` (`FV3_BLOCKED`), `FV4-complete-requirements-review.md`
(`FV4_BLOCKED`, incl. blocker `B1` = `MB-H.3`). Deduplicated they raised the six defects the ledger §12.4
records as `R-1`…`R-6`. I re-derived each against the frozen bytes:

| ID | Wave-1 defect | Independently verified closure |
|---|---|---|
| `R-1` | §3.1 typed the `S9 ⟸ S2` edge `RECORDS_DIGEST`, contradicting the sole graph of record (FV2-1 / FV4-B2, blocking) | **CLOSED.** §3.1 L186 now reads "The separate `S9 ⟸ S2` **`RECORDS_IDENTITY`** edge, the `S12 ⟸ S2` `RECORDS_DIGEST` edge and the `S8 ⟸ S2` `RECORDS_IDENTITY` edge…", matching `TABLE-EDGES` rows 8, 19 and 10. All three are stated to be bindings, not digest homes. |
| `R-2` | §13.1 declared seven new codes but enumerated eight, including the pre-existing `EVIDENCE_REFERENCE_UNRESOLVED`, plus a self-contradictory trailing clause (FV1/FV2/FV3/FV4) | **CLOSED.** §13.1 L1050–L1056 enumerates exactly seven names, no other, with no trailing clause; measured added set = 7 and excludes `EVIDENCE_REFERENCE_UNRESOLVED` (which rev2 contains). |
| `R-3` | §14.2 claimed every capability row names a predicate id, falsified by its 21st row, which also sat outside `P22`'s rows 1–18 domain (FV2-2 blocking, FV1/FV3/FV4) | **CLOSED.** §14.2 L1086–L1092 declares four row kinds and places row 21 in a declared **re-verification** kind outside `P22`'s domain; rows 19/20 name `P22`/`P23`. Measured: 29/29 predicates named by ≥1 row; ungated = ∅. |
| `R-4` | `MB-13` regression — this turn's own artifacts transcribed two concrete local-user-path values and recorded no scan (FV4) | **CLOSED.** `grep -rE '/Users/[A-Za-z0-9._-]+'` over the run directory (spec, ledger, `battery.py`, `NR1`–`NR4`) returns **0** occurrences; §12.6's pre-commit scan obligation is recorded in ledger §12.5. |
| `R-5` | The candidate self-identified as `REVISION 3` / the previous run / the previous base; no revision-4 change row (FV3/FV4) | **CLOSED.** L1 declares `REVISION 4`; L6–L18 name both revisions with their distinct bases and state that a revision-3 measurement is not silently attributed to the revision-4 base; §1.1 gains the revision-4 row (L64). |
| `R-6` | §12.6 stated the privacy guarantee's scope twice, incompatibly (FV3) | **CLOSED.** §12.6 states the scope exactly once (L964–L969: "Its scope is stated exactly once, in this sentence"), every later scope reference points back to it, and L979 declares the scope not restated. |

**Section F result: all six wave-1 material blockers are closed; no wave-1 material blocker remains open in
the frozen subject.** The remaining wave-1 items were explicitly non-blocking and were either repaired in the
same pass (the `§14.3` base disambiguation, the `I-1`/`I-2` token collision, `§1.1`'s `MB-11` pointer to
§16.2, the `§2.2` `§11.3`→§12.4 repoint, `S13`'s consumer narrowing, the `V-16`-scope wording) or survive only
as cosmetic prose notes that no predicate, instrument or coverage property turns on.

---

## 8. Section G — independent falsification attempt

I attempted in good faith to falsify the frozen candidate by probing the highest-risk normative surfaces with
my own commands: the fixture measurement set (re-derived from the preserved Stage-B fixture: 3 files / 4
directories / 0 symlinks; `Info.plist` 514 B; `CodeResources` 2,200 B; executable 279,856 B; `LC_CODE_SIGNATURE`
`dataoff=259,392`/`datasize=20,464` ending at EOF; superblob `0xfade0cc0`, length 7,248, count 5, entries at
52/944/1,164/1,975/2,456, 52-byte index, `(type, offset)` only; blob lengths 892/220/811/481/4,792; 13,216
all-zero pad bytes; CodeDirectory sha256 `7620baf7…`; `S8` 768 B sha256 `c6e5d058…` = the B1 constant); the
predicate/code/gate closure algebra; the renderer key-closure claim against
`scripts/stage-b-render-entitlements.py`; the entitlement-allowlist constants against the same renderer and
`src/gate0/feasibility/macos_stage_b_verdict.py`; and the four immutable authority blobs.

**The strongest falsification candidate I found, and why I judge it non-material:** §16.2 states that "the
remediation run ledger disposes **every** member" of both closure domains and that "every member of both
domains carries exactly one disposition row in the remediation run ledger", while §16's `RC-D` cell describes
the instrument as "run against **this run's ledger**". The revision-3 remediation ledger
(`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/ledger.md`, tracked and unchanged)
**does** dispose all 18 `P-MB-n` and all 13 `MB-n` members — so the requirement has a satisfying durable
artifact and was true when §16.2 was written. This turn's ledger does **not** re-dispose those two prior
domains (its disposition surface is the new `MB-A`…`MB-H` + `META-1`/`META-2` set), and its §6 sentence
"Status after this turn's remediation is recorded in §9" is not honoured by its own §9. I judge this
**non-blocking** rather than material because §16.2 is byte-identical to revision 3 (where it was verified
satisfied), the two domains are explicitly the *prior* closure domains, the disposition duty is discharged by
a named tracked ledger, and no predicate, `TABLE-VERIFICATION-CHECKS` row or coverage property of the frozen
candidate binds "this run's ledger" to a completeness result. It is recorded here as a **record-honesty
residual**: §16.2 does not name its ledger by path, and the revision-4 ledger's §6→§9 cross-reference is
dangling.

**Other candidates examined and rejected as non-material:**
- The word "enforces" applied to `P13`/`P16`/`P25` (§12.4, §9.3, §12.3) versus §5.1's "must never be
  described as enforced" and `V-10`'s "zero enforcement claims". These sentences state *what the predicate
  governs*, not that the predicate is currently available/enforced; no §5.2 row cell claims enforcement.
- `TABLE-NODES` assigns `S11`'s owner as the producer while §14.2 names the **verifier** as the gate's
  evaluator. "Evaluator" and "owner" are distinct roles and the artifact-ownership statement is explicit;
  no predicate or binding is broken.
- §17's "eight … deliberately not restated here" (see E.1), §3.3's `TABLE-STAGES`/§4.1 parenthetical, and the
  `V-*` Method cells that cite sections rather than identifiers: wording/consistency residues, each
  instrument still produces its stated result.

I therefore **could not construct a confirmed material blocker** in the frozen candidate beyond sections A–F.

---

## 9. `VERDICT`

**`FW2_CERTIFIED`**

No material blocker found. `MB-A`…`MB-G` and all eight `MB-H` sub-items are CLOSED; `MB-1`…`MB-13` are all
CLOSED on the frozen candidate; `P-MB-1`…`P-MB-18` are all SATISFIED; all six instruction requirements are
MET (with disclosed non-blocking residuals); all six wave-1 `R-1`…`R-6` blockers are closed. `META-1` is not a
defect; `META-2` is a defect in the **frozen revision-3 closeout** that this turn corrects forward without
editing it.

---

## 10. `NON_ACTIVITY` statement

No implementation, implementation plan, build, signing, `codesign` mutation, `swift build`, live Stage-B probe,
provider/cloud activity, model download, dependency install, protected/archive/scored-media touch, Gate
promotion, destructive Git operation, force push, `git clean`, or hard reset was performed. Only read-only
inspection of the preserved local Stage-B fixture under `.stage-b-build/` (in the controller worktree) and of
repository bytes was performed. In this lane I edited **only** this memo, staged exactly it, and made exactly
one commit on my own branch. Nothing was pushed. No child was spawned. No personal value was transcribed: the
certificate common name, email address, personal name and team-identifier string do not appear in this memo,
and every local path is expressed with the `<repo-root>`/`<user-home>` placeholders mandated by §12.6. The
pre-commit scan for the local-user-path class returns **0** occurrences for this file.
