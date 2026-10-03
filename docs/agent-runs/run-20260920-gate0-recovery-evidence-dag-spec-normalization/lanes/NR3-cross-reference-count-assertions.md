# NR3 — Cross-references, counts, and record honesty — lane memo

**Lane:** `NR3` (review-only)
**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-normalization`
**Branch:** `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/NR3`
**FROZEN_BASE_SHA:** `7a1f75d92df8e460745134fb5a178f6f07452078` (verified `HEAD` at lane start; worktree clean)
**Primary subject:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`,
revision 3, blob `7778b5cf57653e9eee1ec102031096c5d9446400`, 1251 lines — **read in full**.
Independently re-verified: `git hash-object <spec>` → `7778b5cf57653e9eee1ec102031096c5d9446400`
(matches the assigned blob); `wc -l` → `1251`.
**Revision-2 diff subject:** blob `1c0bc3e95ceee06935f35fae407ea01389ca9550` (1099 lines).
**Secondary (read-only, unedited):** `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-remediation-closeout.md`,
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/ledger.md`.
**Effective model/reasoning (observed, not assumed):** `deepseek-flash` / reasoningEffort `high` —
read from my own DSH session descriptor under `$DSH_HOME/sessions/<user-home-encoded-project-dir>/`:
`"model":"deepseek-flash"`, `"reasoningEffort":"high"`, `"origin":"subagent"`, `"delegationDepth":1`,
`"parentSession":"session-38bc4ce2-075d-4931-9679-31620b225cd3"` → **`VERIFIED EFFECTIVE`**.
(No concrete local-user-path value is transcribed; only `$DSH_HOME` and repository-relative paths appear.)

**MODE: `REVIEW_ONLY`.** I edited exactly one file — this memo. No other file was created, modified or
deleted anywhere in the worktree; no git write other than `git add` + `git commit` of this one file on my
own branch; no push; no child agent spawned. All scratch work was done with ephemeral `python3`/`grep`
pipelines reading `git show <blob>` output; the only files written outside the repository were two read-only
`git show` extracts under `/tmp/nr3work/`, which are not repository content and are not part of the
deliverable.

---

## 1. Ordered findings

### NR3-F01 — `MB-H.1` confirmed: §3.3 attributes the edge-count echo to the wrong check

- **DEFECT:** §3.3's derived-echo table gives `Checked by` = `V-5` for the `Dependency edges` echo. `V-5`
  performs no row count; `V-4` is the instrument that does.
- **LOCATION:** spec L205 (`| Dependency edges | **28** | count of §4.4 rows | `V-5` |`); `V-4` at L1144;
  `V-5` at L1145; §4.4 table at L279–L308.
- **EVIDENCE:**
  `sed -n '205p;1144p;1145p' <spec>` →
  - L205: `| Dependency edges | **28** | count of §4.4 rows | `V-5` |`
  - L1144 (`V-4`): `…and that both rank cells name members of the rank set of §4.3; **require the row count
    to equal §3.3's declared edge echo** | row count equal; zero violations | `DOCUMENT_CHECK` |`
  - L1145 (`V-5`): `scan §4.4 for `CONSUMER == CONSUMED`, `CONSUMER_RANK ≤ CONSUMED_RANK`, and repeated
    ordered pairs | **zero** | …` — no counting clause.
  Mechanical count of §4.4 data rows = **28** (declared echo 28 → the *value* is correct; only the
  instrument is wrong).
- **ROOT_CAUSE:** `V-4` and `V-5` were split (rank validation + count vs. discipline scan) in revision 3;
  §3.3's echo row was not re-pointed.
- **MINIMAL_CORRECTION:** L205 `V-5` → `` `V-4` ``, or, if both are intended,
  `` `V-4` (count), `V-5` (discipline) ``.
- **BLOCKING:** NO (already recorded as `MB-H`; confirmed real, local fix).

---

### NR3-F02 — `MB-H.2` confirmed: the `Indexed invariants` echo has no instrument at all

- **DEFECT:** §3.3 declares `Indexed invariants = 12` and names `§6` as its authority and `V-12` as its
  check. `V-12` performs **no invariant count**, and `§6` is **not a table**, so this row also contradicts
  §3.3's own premise that every echo is "an echo **of a table** in this document". No §15 row anywhere
  counts `I-1`…`I-12`.
- **LOCATION:** spec L209 (echo row); §3.3 premise at L191–L193; `V-12` at L1152; §6 at L405–L420.
- **EVIDENCE:**
  `sed -n '209p;1152p' <spec>` →
  - L209: `| Indexed invariants | **12** (`I-1`…`I-12`) | §6 | `V-12` |`
  - L1152 (`V-12`): `every §13.1 row has a non-empty `Reachable because` cell; every field declared in the
    schema tables of §7.2, §7.3, §7.4, §9.7 and §12.4 names a predicate or a stage obligation…; and every
    §3.1 node names ≥1 consumer in its own row | zero empty cells; zero unbound fields; zero nodes without a
    named consumer` — no clause mentions invariants or counts `I-*`.
  `awk 'NR>=1139 && NR<=1161' <spec> | grep -i invariant` → only L1167, prose in **Honest limits**
  ("a count check can pass while the invariant it names is falsified"); **zero** count rows.
  §6's heading sentence already states the fact without an instrument: L407
  `Twelve invariants hold, each restating a rule already given above…`.
  `sed -n '1226,1231p' <spec>` shows §17 is prose that enumerates tables; it is not itself a table, so the
  sibling row `Load-bearing machine-readable tables | 6 | §17 | V-15` (L212) shares the same premise
  violation (though `V-15` can count §17's enumerated list).
- **ROOT_CAUSE:** the invariants are enumerated in §6 **prose** (a bolded run-on list), not as a table;
  there is therefore nothing mechanical to count, and no check was ever written for it. The echo is a
  duplicated derived fact with no consumer.
- **DECISION + JUSTIFICATION (the task asked for a decision):** **DELETE the §3.3 row
  `| Indexed invariants | **12** (`I-1`…`I-12`) | §6 | `V-12` |`.**
  Rationale, in the required order of preference: (a) the fact is already declared in §6's own text at
  L407 and the `I-1`…`I-12` labels are self-identifying, so the echo adds no closure information;
  (b) naming a *real* instrument requires either widening `V-12` into a mixed-unit check (it is a
  field/consumer closure check) or adding a 22nd check row, which cascades into §3.3's
  `Verification checks = 21` echo, `V-13`, and §17's "21 verification checks" — a strictly worse and
  larger change; (c) restating it as "declared echo, checked by inspection" preserves a duplicated derived
  fact and, worse, keeps a `§3.3` entry whose Authority cell is not a table, which is the exact
  `MB-2`/`MB-H` class this turn exists to remove. Deleting the row changes **no** other count: the row is
  a *declaration about* §6, not a member of any counted set. If the row is retained instead, the minimum
  honest form is `| Indexed invariants | **12** (`I-1`…`I-12`) | §6 (prose enumeration, not a table) |
  `V-12` (renamed: field/consumer closure; performs no invariant count) |` — which is worse.
- **BLOCKING:** NO (already recorded as `MB-H`; confirmed real; DELETE recommended).

---

### NR3-F03 — `MB-H.3` confirmed: §13.1's "Added in this revision" list is incomplete (3 of 7)

- **DEFECT:** §13.1's final paragraph claims the codes added in this revision are
  `AUTHORITY_ECHO_MISMATCH`, `AUTHORITY_CONSUMPTION_NOT_RECORDED` and `RAW_DISCOVERY_RETAINED` (3). The
  mechanically measured added set is **7**.
- **LOCATION:** spec L1021–L1023 ("**Added in this revision.**"), §13.1 table at L976–L1006,
  revision-2 §12.1 table (blob `1c0bc3e9…`).
- **EVIDENCE (command + observed output).** Code tokens extracted by row from each §13.1/§12.1 table
  (header row excluded), then set-differenced:

  ```
  rev3 13.1 data rows: 29  code tokens: 29
  rev2 12.1 data rows: 33  code tokens: 33

  ADDED (rev3 not rev2) n=7:
      AUTHORITY_CONSUMPTION_NOT_RECORDED
      AUTHORITY_ECHO_MISMATCH
      ENVELOPE_REFERENCE_NOT_ACCEPTED
      GATE_COVERAGE_INCOMPLETE
      RAW_DISCOVERY_RETAINED
      S8_NOT_RETAINED_EXACTLY
      SEAL_IDENTITY_HOME_INCOMPLETE
  REMOVED (rev2 not rev3) n=11:
      OWNER_RULING_ABSENT, OWNER_RULING_ALREADY_CONSUMED, OWNER_RULING_AMBIGUOUS,
      OWNER_RULING_BRANCH_CONFLICT, OWNER_RULING_DIGEST_MISMATCH, OWNER_RULING_INAPPLICABLE,
      OWNER_RULING_NOT_EFFECTIVE, OWNER_RULING_SUPERSEDED_AFTER_FREEZE,
      OWNER_RULING_SUPERSESSION_INCOMPLETE, OWNER_RULING_UNRESOLVABLE, SUPERSESSION_DELTA_INVALID
  duplicates rev3: [] | rev2: []
  ```
  Cross-check: `33 − 11 + 7 = 29` ✓ consistent with the declared `Distinct failure codes = 29`
  (§3.3 L208) and `### 13\.1 Vocabulary — 29 codes` (L971). The prose's own arithmetic
  (`33 − 11 + 3 = 25`) is **not** consistent with 29.
- **TRUE ADDED SET (7):** `AUTHORITY_ECHO_MISMATCH`, `AUTHORITY_CONSUMPTION_NOT_RECORDED`,
  `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `GATE_COVERAGE_INCOMPLETE`, `RAW_DISCOVERY_RETAINED`,
  `S8_NOT_RETAINED_EXACTLY`, `SEAL_IDENTITY_HOME_INCOMPLETE`.
- **TRUE CARDINALITIES:** added **7**, removed **11**.
- **PROSE COMPLETE?** **No** — omitted: `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `GATE_COVERAGE_INCOMPLETE`,
  `S8_NOT_RETAINED_EXACTLY`, `SEAL_IDENTITY_HOME_INCOMPLETE`.
- **ROOT_CAUSE:** the paragraph was written from the *substantive narrative* of the `MB-` corrections
  (three new concepts the author had in mind) rather than re-derived from the table diff, and no §15 row
  re-derives it (there is no added/removed-set check).
- **MINIMAL_CORRECTION (exact replacement text for L1021–L1023):**

  > **Added in this revision.** Seven codes: `AUTHORITY_ECHO_MISMATCH` (the producer-echo divergence
  > condition, the `MC-3`/`RC-C` closure), `AUTHORITY_CONSUMPTION_NOT_RECORDED` (the design-record
  > consumption record), `RAW_DISCOVERY_RETAINED` (the previously prose-only §12.3 prohibition, now coded
  > and predicate-backed), `SEAL_IDENTITY_HOME_INCOMPLETE` (the `MB-5` post-seal identity home),
  > `S8_NOT_RETAINED_EXACTLY` (exact-byte `S8` retention), `GATE_COVERAGE_INCOMPLETE` (the `P23`
  > coverage closure) and `ENVELOPE_REFERENCE_NOT_ACCEPTED` (`P24`).

  (Preferred alternative if the paragraph's *mechanism* is to stay un-enumerated: replace the three-name
  list with "**Added in this revision.** Seven codes, re-derived as the set difference §13.1 − §12.1 of
  revision 2." — but the brief's preference is to keep the concrete text and delete duplicated derived
  literals; here the literal *is* the deliverable, so correcting it is right.)
- **BLOCKING:** NO (already recorded as `MB-H`; confirmed real).

---

### NR3-F04 — `MB-H.4` confirmed: §17's removed-code count is wrong (12 → 11)

- **DEFECT:** §17 states the revision removes "…and **twelve** failure codes". The removed-set cardinality
  measured against revision 2 is **11**.
- **LOCATION:** spec L1236–L1238; (§13.1's own "Removed in this revision" list at L1008–L1013).
- **EVIDENCE:** the `REMOVED (rev2 not rev3) n=11` output above (set difference of the two §13.1 tables);
  `grep -n twelve <spec>` → L182 and L1237 only; L1237 is
  `…four declared non-edges, and twelve` + L1238 `failure codes — while adding …`.
  §13.1 L1008–L1013 itself lists exactly eleven names (ten `OWNER_RULING_*` + `SUPERSESSION_DELTA_INVALID`).
  The 12th is explainable and wrong: L1015–L1019 ("Also removed, **for reachability reasons carried from
  revision 2**") adds `OWNER_RULING_NOT_PRIOR`, `OWNER_RULING_SCOPE_MISMATCH` **and
  `TARGET_SAFETY_NOT_VALIDATED`** — but all three were already absent from revision 2's §12.1 table, so
  none of them is part of the revision-2 → revision-3 removed set.
- **ROOT_CAUSE:** `TARGET_SAFETY_NOT_VALIDATED` (removed in revision 2, re-affirmed in §14.4) was counted
  a second time against §17's revision-2 delta.
- **MINIMAL_CORRECTION (exact replacement text for L1237–L1238):**

  > `…ten dependency edges, four declared non-edges, and eleven` / `failure codes — while adding …`

  i.e. change only `twelve` → `eleven`; or, deleting the duplicable literal entirely, replace
  "and twelve failure codes" with "and eleven failure codes (the ten `OWNER_RULING_*` codes and
  `SUPERSESSION_DELTA_INVALID`)".
- **BLOCKING:** NO (already recorded as `MB-H`; confirmed real).

---

### NR3-F05 — NEW: §17's "five predicates" removal claim is not reproducible by any mechanical count

- **DEFECT:** §17 states the revision removes "**five predicates** (one of which is replaced by a
  verifier-derivation predicate)". Revision 2 has **26** predicate rows and revision 3 has **29** — a net
  **+3**, so a removal of five requires eight additions, and no document surface declares or instruments
  any predicate delta.
- **LOCATION:** spec L1236–L1237; rev2 §6.2 (26 rows); rev3 §5.2 (29 rows, L360–L388); §3.3 `Predicates`
  echo L207.
- **EVIDENCE:**
  ```
  rev3 predicates: 29   rev2 predicates: 26   net: +3
  rev2 predicates naming a REMOVED code:  P3→OWNER_RULING_BRANCH_CONFLICT,
                                          P4→OWNER_RULING_SUPERSEDED_AFTER_FREEZE,
                                          P5→OWNER_RULING_ALREADY_CONSUMED
  rev3 predicates naming an ADDED code:   P1, P5b, P8, P17, P23, P24, P25  (7)
  ```
  The owner-ruling *conditions* disappear with the branch (`P1`, `P2`, `P4`, `P5`, `P17`, `P25` in
  revision 2, plus `P3` replaced by revision-3 `P1`), i.e. at least **six** revision-2 predicate rows
  cannot map forward — the literal **five** matches neither the net delta (−4 implied vs. +3 measured) nor
  any row-level count. Unlike the code sets, predicate bodies were rewritten, so **no mechanical set
  difference over predicate identifiers is well-defined** (revision 3 renumbers `P1`…`P25` with
  `P3a/b`, `P5a/b`, `P18a/b/c`).
- **ROOT_CAUSE:** the delta sentence mixes counts that *are* re-derivable (nodes, edges, non-edges, codes)
  with one that is not (predicates), and no check instruments the predicate delta.
- **MINIMAL_CORRECTION / DELETE:** **DELETE** the clause "five predicates (one of which is replaced by a
  verifier-derivation predicate), " from L1236–L1237. It is a derived literal with no named mechanical
  re-derivation and no authoritative table, which is exactly what §3.3's own rule forbids
  ("No declared count may be treated as the authority for its own table"). The two predicate counts that
  *are* authoritative (§3.3's `Predicates = 29`, checked by `V-8`) remain available to a reader. If a
  literal must be kept, the only defensible one is "seven revision-2 predicate rows have no revision-3
  counterpart (six owner-ruling conditions plus one replaced echo predicate)".
- **BLOCKING:** NO (new, local; same class as `MB-H`).

---

### NR3-F06 — `MB-H.5` confirmed: forbidden `→`; true normative count is 2, and no §15 check instruments it

- **DEFECT:** §4.3 bans `→` "in normative statements". Measured: **4** occurrences total — **2** of them
  normative — and **no §15 check** mentions or counts `→`. The brief's premise that "§15 `V-18` … assert[s]
  zero normative uses" is **false**: revision-3 `V-18` is the *B1-unconditional / forbidden-token* row and
  contains no reference to `→` (and revision-2's `V-18` was "Retention closure"). The only instrument
  asserting zero is the **run record** (ledger L340), and it is false.
- **LOCATION:** ban at L254 (§4.3); occurrences at L48 (§1.1), L575 (§8.4), L814 (§11 table row).
  Ledger `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/ledger.md` L340.
- **EVIDENCE:** `grep -n '→' <spec>` → exactly 4 lines (L48, L254, L575, L814); `grep -c '→'` → `4`;
  `grep -o '→' | wc -l` → `4`.
  `grep -n arrow <spec>` → **no match** (no check names the character).
  Ledger L340: `| normative use of the forbidden arrow | 0 | 0 | PASS |`;
  ledger L247: ``| `P-MB-4` | `CLOSED_BY_REVISION_3` | two disjoint relation symbols; the forbidden
  character appears only in the ban statements |`` — both false.

  | # | Line | Excerpt | Class |
  |---|---|---|---|
  | 1 | L254 | "The character `→` is **forbidden** in normative statements." | (i) statement of the ban |
  | 2 | L48 | "The payload→`S8` transformation was classified `NON_LOAD_BEARING`…" (§1.1 change-log defect cell) | (iii) historical/discussion label |
  | 3 | L575 | "**The payload→`S8` exact byte transformation is OPTIONAL / EXTRA evidence.**" (bold normative declaration in §8.4) | (ii) normative |
  | 4 | L814 | `| Payload→`S8` transformation | **optional extra evidence**; … |` (§11 byte-discipline normative table) | (ii) normative |

- **TRUE NORMATIVE COUNT:** **2** (L575, L814). Under a stricter "`→` as a relational *operator*" reading it
  is 0 — the two occurrences use it as a morpheme inside the compound name "payload→`S8` transformation" —
  which is precisely why the ban's wording and the ledger's counter are unit-mismatched and fragile.
- **ROOT_CAUSE:** the ban was written character-level ("the character `→`"), while the surviving uses are
  name-level; the ledger instrument counted operator uses. Revision 2's own `V-25`-style literal battery
  was already known to be fragile (`MB-7`), and the arrow counter repeats that pattern in the ledger.
- **MINIMAL_CORRECTION / DELETE (recommended, stable rule):**
  1. Rewrite L48, L575, L814 from `payload→`S8`` to ``payload`-to-`S8`` (3 edits). Keep L254.
  2. Restate L254's ban as a **rule about notation**, not a character census:
     "Two relations are used, with disjoint symbols. `⟸` is the dependency symbol and `≺` the
     execution-order symbol; `→` is **not** a relation symbol in this document and must not be used as one."
  3. **DELETE the fragile instrument:** the ledger's `normative use of the forbidden arrow` row (L340) and
     the `P-MB-4` basis sentence (L247) — deleting the duplicated derived assertion (`MB-C` already records
     these rows as false; the closeout's §"Corrections to the frozen run record" already states the true
     value `2`). After (1)+(2) a literal `grep '→'` yields exactly **1** occurrence, the ban itself, so no
     counter is needed.
  Do **not** add a new §15 check for this: it would change the check count and cascade into `V-13`/§17 for
  no closure value.
- **BLOCKING:** NO (already recorded as `MB-H`; confirmed real; the brief's `V-18` attribution corrected).

---

### NR3-F07 — `MB-H.7` confirmed: `V-18`'s Expected cell is not literally satisfiable (unit mismatch)

- **DEFECT:** `V-18`'s **Method** is field-scoped ("no **field** of §7.2/§7.3/§7.4/§12 or of any declared
  schema carries …"), but its **Expected** is occurrence-scoped ("zero **occurrences** outside §2.2's
  historical reference and §12.4's structural proof"). Read as written, the Expected is falsified by three
  locations that are neither §2.2 nor §12.4. The brief's framing — that the Method "scans for a bare token
  such as `scope`" — is **inaccurate**; the Method is field-scoped. The frozen closeout's own
  characterisation ("`V-18`'s Expected unit versus its field-scoped Method", closeout L226) is the correct
  one, and I independently reproduce it.
- **LOCATION:** spec L1158 (`V-18`); counter-examples at L45 (§1.1 defect cell), L468 (§7.4), L1158 itself.
- **EVIDENCE:** whole-document literal occurrence counts:
  ```
  od_1_reading              n= 2  lines=[114, 1158]
  baseline_policy           n= 2  lines=[114, 1158]
  supersession_permitted    n= 2  lines=[115, 1158]
  generation_applicability  n= 3  lines=[45, 115, 1158]
  `scope`                   n= 5  lines=[115, 911, 913, 914, 1158]
  STANDING                  n= 7  lines=[103, 115, 468, 912, 914, 918, 1158]
  scope (any case)          n=22  lines=[26,41,54,73,101,111,115,353,374,477,536,752,800,911,913,914,949,953,962,965,1158,1188]
  ```
  Occurrences **outside** §2.2 (L90–L132) and §12.4's structural proof (L908–L922):
  L45 `generation_applicability`; L468 `STANDING` ("No field of this design admits a `STANDING` value");
  L1158 the row's **own Method cell** (all six tokens); plus the ordinary English word "scope" in headings
  L26/L57-area/L818-area/L932 and prose L353/L374/L477/L536/L752/L800/L949/L953/L962/L965/L1188.
  Field-level result, by contrast, is **0**: the declared field sets are `base_controller_commit`,
  `applicable_spec_blob`, `applicable_plan_blob`, `design_record_blob`, `generation_ordinal` (§7.2
  L440–L446); `S3`'s echo set (§7.3 L455–L457); §7.4's producer-authored set (L464–L466); §9.7's
  `PERMITTED_/PROHIBITED_ENTITLEMENT_KEYS`; §12.4's retention field classes (L859–L869) — none carries a
  forbidden token; and §4/§5.2/§6/§13.1 contain no branch selector or supersession machinery.
- **ROOT_CAUSE:** the Expected was written as a document-wide token census while the Method and the `MB-7`
  structural proof it encodes are field- and structure-scoped; the row also forgot that it must exempt
  itself (exactly the mistake `V-20` was rewritten to avoid).
- **MINIMAL_CORRECTION (exact replacement Expected cell for L1158):**

  > zero forbidden-token **fields** in the declared field sets of §7.2, §7.3, §7.4, §9.7 and §12.4, and
  > zero branch selectors or supersession machinery in §4, §5.2, §6 and §13.1. Occurrences of the six
  > tokens in prose — this row's own cells, §1.1's revision-2 defect description, §2.2's prohibition list,
  > §7.4's prohibitory sentence and §12.4's structural proof — are not fields and are not hits

  (If the counters want a countable form: "zero forbidden-token fields in the five named field tables; the
  row's own cells and the four named prose locations are excluded by construction.")
  **DELETE is not recommended** for `V-18`: it is the only check that instruments `MB-7`'s structural proof
  (`I-6` is an invariant statement, not a check), and deleting it would change the check count 21 → 20 and
  cascade into §3.3/`V-13`/§17.
- **BLOCKING:** NO (per the frozen closeout's own classification as a non-blocking instrument-wording item;
  confirmed real).

---

### NR3-F08 — `MB-H.8` confirmed: `V-20`'s rationale is inaccurate; the row returns zero only under one reading

- **DEFECT:** `V-20` justifies excluding its own method cell with "the method cell must name the patterns it
  scans for and would otherwise be its own only hit". Measured: the method cell names **no literal pattern**,
  and the only token-like word it contains ("unfilled") is a description, not one of the patterns. The row
  therefore does **not** need the exclusion for the stated reason; and the exclusion, as written, does not
  cover the row's own **Check** cell ("Placeholder scan", L1160) nor two occurrences elsewhere.
- **LOCATION:** spec L1160 (`V-20`); counter-examples at L349 (§5.1 `DOCUMENT_CHECK` definition),
  L957 (§12.6), L1160's own Check cell.
- **EVIDENCE:**
  ```
  TODO : 0     FIXME : 0     XXX : 0     TBD : 0     WIP : 0     TKTK : 0
  PLACEHOLDER (case-insensitive) : 3
     L349  | `DOCUMENT_CHECK` | Checkable against this specification's own text by static inspection: counts,
             closure tables, vocabulary closure, key uniqueness, placeholder absence. |
     L957  `<repo-root>` and `<user-home>` placeholders; no concrete local username, home-directory prefix, or
     L1160 | V-20 | Placeholder scan | … | zero hits outside this row's own method cell | `DOCUMENT_CHECK` |
  'unfilled' : 1  ->  L1160 only (inside the Method cell, as part of the phrase "the three standard
                      unfilled-work marker tokens")
  ```
  Headings with no body text (the Method's other criterion), measured two ways:
  ```
  headings whose next non-blank line is another heading : 11
     L73, L150, L216, L339, L424, L472, L647, L748, L818, L969, L1034
     (each is a `## N. Title` section that leads straight into a `### N.M` subsection)
  leaf headings with no content at all                 : 0
  ```
- **DOES THE ROW RETURN ZERO?** Only under the literal-token reading **and** the "section has subsections ⇒
  filled" reading: `TODO/FIXME/XXX/TBD/WIP` = 0 occurrences → **zero, PASS**. Under a case-insensitive scan
  for the bare-marker token `PLACEHOLDER` it returns **3** hits, of which 2 (L349, L957) are outside the
  excluded cell → **FAIL**. Under the "heading containing no body text" criterion read as "no paragraph
  before the next heading of any level" it returns **11** → **FAIL**. The row is therefore
  **non-deterministic as written**, and its stated unit ("hits outside this row's own method cell") does not
  describe the domain it needs (the whole row, plus the two prose occurrences).
- **ROOT_CAUSE:** the row was hardened against its revision-2 self-match (`V-25` scanned for `TBD`, `TODO`
  or "an unfilled section" — rev2 §14 L1008) by adding a *narrative* exclusion instead of making the pattern
  list explicit data and defining "unfilled section" precisely. The exact defect `MB-7`/`MB-2` describe
  (a narrative description substituting for a mechanical pattern list) recurs here.
- **MINIMAL_CORRECTION (exact replacement row for L1160):**

  > `| V-20 | Placeholder scan |` run a deterministic scanner whose literal pattern list is supplied as
  > **data**, one `--pattern` argument each: `TODO`, `FIXME`, `XXX` (the three standard unfilled-work
  > markers) and the bare-marker tokens. The patterns are **not** spelled in this row, so this row's own
  > cells are not pattern hits; the documented description words "placeholder" and "unfilled" are **not**
  > patterns. Separately require every heading of level 2 or lower to be followed by a non-empty body
  > paragraph before any lower-or-equal-level heading, so a section whose only content is subsections is
  > **filled** `|` zero pattern hits anywhere in the document, and zero leaf headings with no body text `|`
  > `DOCUMENT_CHECK` `|`

  Simpler alternative if the counters prefer deletion: **DELETE `V-20`.** Measured, the document contains
  zero `TODO`/`FIXME`/`XXX`/`TBD`/`WIP` tokens, so the row proves nothing that §17's own "no placeholder is
  carried" discipline does not; but deletion again changes the check count 21 → 20 and cascades, so the
  reword is the lower-risk fix.
- **BLOCKING:** NO (frozen closeout non-blocking item 9; confirmed real).

---

### NR3-F09 — `MB-H.6` confirmed: stale §1.1 cross-references (with the brief's framing corrected)

- **DEFECT:** §1.1's change log is a two-column table whose **left** column describes *revision-2* defects
  and whose **right** column describes *revision-3* dispositions. The **left** column's `§` numbers are
  valid **revision-2** numbers (verified against revision 2's heading set) — they are **not** defects, they
  are unlabelled self-references to another revision. The **right** column's `§` numbers are meant as
  revision-3 numbers and **six of them do not resolve, or resolve to the wrong subject**. Mechanically
  resolving *all* §-references in §1.1 blindly against revision 3 therefore over-reports; the honest result
  separates the two columns. No §-reference in §1.1 points at another document (the
  `CANONICAL_CONTRACTS.md` §5 and C² rev-6 `§7.1`/`§11.5`/`§15.3`/`§28` citations live in §1.2, §9.7, §12.4
  and §14.4, not in §1.1), so the "other-document" carve-out is vacuous for this section.
- **LOCATION:** spec L39–L55 (all rows); resolution targets L42, L43, L49, L50, L51, L52.
- **EVIDENCE:** revision 3's heading set (70 entries, `##`/`###`): §1–§1.2, §2–§2.3, §3–§3.3, §4–§4.6,
  §5–§5.2, §6, §7–§7.4, §8–§8.7, §9–§9.7, §10–§10.5, §11, §12–§12.6, §13–§13.2, §14–§14.4, §15, §16–§16.2,
  §17. There is **no §7.6 and no §11.x** in revision 3 (`§11 Byte discipline` has no subsections).
  Revision 2's set **does** contain §7.6 ("Privacy of the projection", rev2 L471), §11.4 ("Signing identity
  in tracked evidence", rev2 L764), §9.1 ("Artifact, home, and reference form", rev2 L557), §9.2 ("Field
  set, closed vocabularies, consumers", rev2 L571) and §14 ("Verification strategy", rev2 L975).
  Whole-document stale-§ sweep output:
  ```
  §refs that do NOT resolve to a revision-3 heading:
    §6.3  lines [125]        -> "(design record §6.3)" = other document (the ruling record) — NOT a defect
    §7.6  lines [43, 43]     -> stale in this document
    §11.3 lines [132]        -> stale in this document            (see NR3-F10)
    §11.4 lines [43, 43]     -> stale in this document
    §11.5 lines [400, 1120]  -> "C² rev-6 §11.5" = other document — NOT a defect
    §15.3 lines [739]        -> "C² §15.3" = other document       — NOT a defect
    §28   lines [740, 901]   -> "C² rev-6 §28" = other document   — NOT a defect
  ```

  | Line | Occurrence | Column | Verdict | Intended target | Exact replacement |
  |---|---|---|---|---|---|
  | L42 | "which §9.1 itself lists among rejected homes" | revision-2 defect | **not a defect** (rev2 §9.1 "Artifact, home, and reference form" does list rejected homes including "a run-ledger prose section") | — | optionally label "rev-2 §9.1" |
  | L42 | "now exists at the §9.1 authority path" | revision-3 disposition | **STALE** — rev3 §9.1 is "Pre-build anchor `S7`"; the authority path is declared in §7.2 (L448–L451) | §7.2 | `§9.1` → `§7.2` |
  | L43 | "§7.6 asserted the retained projection carries \"no team identifier\"" | revision-2 defect | **not a defect** (rev2 §7.6 says exactly that) | — | optionally label "rev-2 §7.6" |
  | L43 | "contradicting §11.4 and the retained `CodeDirectory`" | revision-2 defect | **not a defect** (rev2 §11.4 = signing identity in tracked evidence) | — | optionally label "rev-2 §11.4" |
  | L43 | "§7.6 **now** states the minimization rule…" | revision-3 disposition | **STALE** — no §7.6 in rev3; the minimization rule and the structural-embedding disclosure are §12.4 (with the scope statement in §12.6) | §12.4 | `§7.6` → `§12.4` |
  | L43 | "removed and forbidden (§11.4)" | revision-3 disposition | **STALE** — no §11.x in rev3; the prohibition and the field table are §12.4 (also §10.5's forbidden-sentence list) | §12.4 | `§11.4` → `§12.4` |
  | L44 | "§14 `V-8`/`V-9` carried stale counts (27/34)" | revision-2 defect | **not a defect** — rev2 §14 is "Verification strategy" and its V-8/V-9 read `27` and `34` verbatim (rev2 L991–L992); rev2 §3.2 declared `26`/`33`. So both the section number and the stale pair are correct | — | optionally label "rev-2 §14" |
  | L44 | "checked by an explicit self-consistency row (§3.3, §15)" | revision-3 disposition | resolves and is correct | — | none |
  | L45 | "§9.2 `generation_applicability` had no consuming predicate" | revision-2 defect | **not a defect** (rev2 §9.2 = "Field set, closed vocabularies, consumers") | — | optionally label "rev-2 §9.2" |
  | L45 | "The field does not exist in this revision … (§2.2)" | revision-3 disposition | resolves and is correct (§2.2 item 3 lists `generation_applicability` among absent fields) | — | none |
  | L47 | "…the later `S10` (§4.4, §8.6, `P9`)" | revision-3 disposition | **WRONG PREDICATE** — see NR3-F11 | `P5b` | `` `P9` `` → `` `P5b` `` |
  | L48 | "…absent from every load-bearing gate (§8.4, `N8` row 22)" | revision-3 disposition | **STALE** — §8.4 is right, but §14.2's `N8` table has **20** rows; there is no row 22. The point of the sentence is that the gate has **no** row for the transformation (§8.4 L583: "it is **NOT** required by `N8` (the gate has no row for it)") | delete the clause | `, `N8` row 22` → *deleted* |
  | L49 | "…not by a literal grep (§4.2)" | revision-3 disposition | **STALE/WRONG SUBJECT** — rev3 §4.2 is "Sub-stages"; the `MB-7` structural vocabulary proof is §12.4 | §12.4 | `§4.2` → `§12.4` |
  | L50 | "…deleted rather than preserved (§8.2)" | revision-3 disposition | **STALE/WRONG SUBJECT** — the superblob/EOF measurement is §8.3 ("Superblob structure, measured and stated exactly", L520–L526); §8.2 is `N4b`'s seal act | §8.3 | `§8.2` → `§8.3` |
  | L51 | "…or the superblob bounds (§8.2)" | revision-3 disposition | **STALE/WRONG SUBJECT** — the `(type, offset)` index-format statement is §8.3 (L528–L534) | §8.3 | `§8.2` → `§8.3` |
  | L52 | "…they belong to the run ledger/audit (§8.2, §8.5)" | revision-3 disposition | **§8.2 WRONG SUBJECT**; §8.5 (CodeDirectory identity) does not carry the rule either. The parallel surviving rule is §17's line-budget paragraph (L1223–L1227: the exact line count "is recorded there … not asserted here as a fixed number that a later edit could falsify"), with the scoped fixture figures in §8.3 | §8.3, §17 | `(§8.2, §8.5)` → `(§8.3, §17)` |
  | L53 | "…two explicitly enumerated, deterministic closure domains … (§15)" | revision-3 disposition | resolves, **but** the closure domains are §16.2 and no §15 row instruments them — see NR3-F13 | §16.2 | `(§15)` → `(§16.2)` |
  | L55 | "…`V-25` matched itself \| **Closed** (§5, §10.4, §15, §16)" | both | `V-25` is a **revision-2** instrument (rev2 §14 L1008); its revision-3 successor is `V-20`. The §-refs resolve correctly | — | optionally label the instrument "rev-2 `V-25`" |

- **ROOT_CAUSE:** revision 3 renumbered almost every section (§6↔§5, §12↔§13, §14↔§15, §15/§16↔§16/§17,
  and the old §7.6/§11.x content moved into §12.4/§12.6), but §1.1's disposition cells were written against
  a mental model that kept the old numbers co-resident. §1.1 is the *only* place where the two numbering
  schemes collide, and nothing in the document declares which scheme each cell uses.
- **MINIMAL_CORRECTION:** apply the **seven** disposition-cell replacements in the table above (L42, L43
  ×2, L49, L50, L51, L52, L53), delete "`, `N8` row 22`", and fix the `P9` → `P5b`. Add a one-line header
  note above the table: "The `Revision-2 defect` column cites revision-2 section numbers; the
  `Revision-3 disposition` column cites revision-3 section numbers." That converts six latent ambiguities
  (L42/L43/L44/L45 left column) into labelled, correct references and removes the remainder.
- **BLOCKING:** NO (already recorded as `MB-H`, which names `§7.6`, `§11.4`, "`§9.1` as the ruling home",
  "`N8` row 22" and `§14`; my sweep **adds** L42's `§9.1`-as-authority-path occurrence, L49 `§4.2`,
  L50/L51/L52 `§8.2` and L53 `§15`; and it **removes** `§14` from the defect list, since that one is a
  legitimate revision-2 self-reference).

---

### NR3-F10 — NEW: §2.2 cites a section that does not exist in revision 3 (`§11.3`)

- **DEFECT:** §2.2's "No conflict with higher authority" paragraph ends "…all of which this revision
  preserves **(§11.3)**". Revision 3's §11 has no subsections, so `§11.3` is unresolvable; revision 2's
  §11.3 was "Raw host discovery — including the tracked ledger", which is not the claim either.
- **LOCATION:** spec L127–L132 (citation at L132).
- **EVIDENCE:** whole-document sweep above (`§11.3 lines [132]`); heading dump shows `§11 L804 ## 11. Byte
  discipline` with no child heading. The supported claim spans §9.7 (unchanged renderer emits the closed
  permit set; C² rev-6 §7.1/§15.3/§28 preservation), §11 (byte-discipline table) and §12.4 (signing
  identity).
- **ROOT_CAUSE:** same renumbering collision as NR3-F09, in a section outside §1.1; `MB-H` scoped its
  stale-reference item to "every stale §1.1 cross-reference" and therefore did not catch this one.
- **MINIMAL_CORRECTION:** L132 `(§11.3)` → `(§9.7, §11, §12.4)`.
- **BLOCKING:** NO (new; same class as `MB-H`).

---

### NR3-F11 — NEW: §1.1 cites `P9` for the `MB-5` post-seal identity home; the predicate is `P5b`

- **DEFECT:** `MB-5`'s disposition cites `` `P9` ``, which is "Baseline application completeness"
  (`S11` records an applied B1 result). The condition described — "`B`'s commit SHA, `B`'s tree SHA and the
  member blob ids have exactly one lawful home, the later `S10`" — is `P5b`, "**Post-seal identity home**".
- **LOCATION:** spec L47; `P5b` at L366; `P9` at L370; failure code `SEAL_IDENTITY_HOME_INCOMPLETE` at L987.
- **EVIDENCE:** `sed -n '47p;366p;370p' <spec>` →
  - L47: `…the later `S10` (§4.4, §8.6, `P9`) |`
  - L366: `| **P5b** | **Post-seal identity home.** `S10` records `B`'s commit SHA, `B`'s tree SHA and the
    member blob ids. **No member of `B`'s own tree carries `B`'s own SHA or tree SHA** (§8.6) | `N6c` | … |
    `SEAL_IDENTITY_HOME_INCOMPLETE` |`
  - L370: `| **P9** | **Baseline application completeness.** B1 is recorded as an applied result in `S11` … |`
  A whole-document sweep of all `` `P…` `` tokens against §5.2 found **no other unknown predicate id**.
- **ROOT_CAUSE:** `P5a`/`P5b` were split in revision 3 (`P5b` is new) and the change-log cell kept the old
  adjacent id.
- **MINIMAL_CORRECTION:** L47 `` `P9` `` → `` `P5b` `` (optionally `` `P5a`, `P5b` ``).
- **BLOCKING:** NO (new; a check/predicate id cited for work it does not do — exactly the `MB-H` class).

---

### NR3-F12 — NEW: §3.3's preamble attributes all thirteen echoes to the single check `V-11`

- **DEFECT:** §3.3 states "each declared value is independently re-derived and checked by the
  self-consistency row **`V-11`**". `V-11` counts only §13.1's code rows. Nine of the thirteen echoes are
  counted by other rows (`V-1` nodes, `V-2` stages/sub-stages/conditional nodes, `V-3` rank groups,
  `V-4` edges, `V-6` non-edges, `V-8` predicates, `V-13` checks, `V-14` gate rows, `V-15` tables) and one
  by none.
- **LOCATION:** spec L191–L193 (preamble).
- **EVIDENCE:** `sed -n '191,193p' <spec>` → `…and each declared value is independently re-derived and
  checked by the self-consistency row `V-11` and by the mechanical pre-freeze battery.` The per-row
  `Checked by` cells (L200–L212) name `V-1`, `V-2`, `V-2`, `V-2`, `V-3`, `V-5`, `V-6`, `V-8`, `V-11`,
  `V-12`, `V-13`, `V-14`, `V-15` — eleven distinct rows, not one.
- **ROOT_CAUSE:** the preamble sentence predates the per-row instrument split (and, in the `MB-11` style,
  describes the intent "a self-consistency row checks each echo" using the one id that happened to be at
  hand).
- **MINIMAL_CORRECTION:** L192–L193
  `checked by the self-consistency row `V-11` and by the mechanical pre-freeze battery.` →
  `checked by its own `Checked by` row (`V-1`…`V-15`) and by the mechanical pre-freeze battery.`
- **BLOCKING:** NO (new; same `MB-H` class).

---

### NR3-F13 — NEW: §16's `RC-D` row credits the §16.2 closure-domain instrument to four checks that do not perform it; no §15 row instruments §16.2

- **DEFECT:** §16's `RC-D` structural-rule cell names "The two deterministic closure domains of §16.2 with a
  declared normalization key; `V-7`, `V-9`, `V-10`, `V-12`; …". `V-7` (predicate↔code bijection),
  `V-9` (code-token uniqueness), `V-10` (tier-1 coverage/tier honesty) and `V-12` (reachability/consumer
  closure) perform **none** of the §16.2 membership check. A §15-wide search finds **no** row that does:
  the `MB-11` replacement instrument (the two-way membership check over `PRIOR_MATERIAL_SET` and
  `CURRENT_REMEDIATION_SET` against the remediation ledger) is unguarded — the same pattern as `MB-B`.
- **LOCATION:** spec L1187 (`RC-D` row); §16.2 L1201–L1217; §15 L1139–L1161.
- **EVIDENCE:** `grep -n '16\.2' <spec>` → L1187, L1197, L1201 only; `sed -n '1139,1161p' <spec> | grep -n
  '16\.2\|closure domain\|PRIOR_MATERIAL\|CURRENT_REMEDIATION'` → **no match**.
  `sed -n '1150,1152p' <spec>` shows what `V-10`/`V-11`/`V-12` actually do.
  Historical check: revision 2 **did** have the instrument as `V-24` ("Historical-finding closure by
  two-way set difference", rev2 L1007); revision 3's §1.1 row 13 (`MB-11`, L53) claims the instrument is
  "replaced by two explicitly enumerated, deterministic closure domains with a declared normalization key
  (§15)" and the frozen closeout's `MB-11` row marks that `CLOSED` — but revision 3 dropped the §15 row
  without a successor, so the citation "(§15)" at L53 is itself wrong (it should be §16.2, which then has
  no check).
- **ROOT_CAUSE:** `MB-11`'s rewrite replaced revision-2 `V-24` with two domains in §16.2 but the §15 check
  list was not extended, and `RC-D`'s summary cell was populated with the four "closure-flavoured" check
  ids that were already in play elsewhere.
- **MINIMAL_CORRECTION / DELETE:** two honest options, in preference order:
  1. **Correct the reference (preferred — no cascade):** L1187's cell becomes
     `The two deterministic closure domains of §16.2 with a declared normalization key — a
     membership check over two finite literal sets run against the remediation run ledger, **not** a §15
     row; §13.2 refuses the false single-stage invariant; §15 labels every check's class and refuses
     results it cannot produce` — i.e. delete `V-7`, `V-9`, `V-10`, `V-12` and state that §16.2's
     instrument is the ledger-level membership check (which is what §16.2's own text already says at
     L1212–L1217).
  2. Add a 22nd check `V-22` performing the §16.2 membership check. This is a *real* closure gain but it
     cascades: §3.3 `Verification checks = 21`, `V-13`, §15's `V-1`…`V-21` header, §16.1's `MC-4` row and
     §17's "21 verification checks" all move, and §17's §3.3-echo authority changes — the larger change.
  Option 1 is the minimal fix and removes a four-id false attribution.
- **BLOCKING:** NO (new; same class as `MB-H`; **note for the integrator:** the frozen closeout marks
  `MB-11` **CLOSED** — that closure is correct about the *content* but the instrument attribution is not).

---

### NR3-F14 — NEW: `V-9`'s asserted "exactly one code token contains a digit" is false — two do (`MB-A` re-derived)

- **DEFECT:** `V-9`'s Method states "**exactly one code token in this revision contains a digit**, so a
  token-shape scan over-counts and must never be used as the count instrument". Measured: **two**.
- **LOCATION:** spec L1149; §13.1 L1006-shape tokens at L993 and L1004.
- **EVIDENCE:** `grep -oE '^\| `[A-Z0-9_]+`' <spec> | grep '[0-9]'` equivalent, from my table extraction:
  `digit-bearing rev3: ['S8_NOT_RETAINED_EXACTLY', 'GENERATION_B_TIER1_GATE_UNMET']`; a token-shape scan
  yields 30 tokens for 29 rows. The sentence was true in revision 2 (rev2 listed
  `TARGET_SAFETY_NOT_VALIDATED`-free vocabulary with one digit-bearing token) and became false when
  revision 3 added `S8_NOT_RETAINED_EXACTLY`.
- **ROOT_CAUSE:** a stale literal in a normative verification row. **This is `MB-A`, already recorded in the
  frozen closeout (L122) and led by RR1/RR4; I reproduce it independently and it is the same defect, not a
  new one.**
- **MINIMAL_CORRECTION:** freeze the closeout's recommendation — replace the parenthetical with "exactly
  **two** code tokens contain a digit (`S8_NOT_RETAINED_EXACTLY`, `GENERATION_B_TIER1_GATE_UNMET`)", or
  delete the parenthetical entirely and let `V-9` and `V-11` count by row (the preferred form: the
  parenthetical is a duplicated derived fact whose only job is to warn against a wrong instrument, which
  the "**by row, not by token shape**" clause already states).
- **BLOCKING:** YES — as already recorded (`MB-A`).

---

### NR3-F15 — Re-confirmed frozen blockers relevant to this lane (independent reproductions)

These are already recorded in the frozen closeout; I list them because this lane's charter covers
cross-reference/count/record honesty and I re-derived each from the frozen bytes rather than trusting the
closeout.

| Frozen id | Claim | My independent measurement | Status |
|---|---|---|---|
| `MB-A` | `V-9`'s digit-token claim is false | 2 digit-bearing tokens (see NR3-F14) | **CONFIRMED** |
| `MB-B` | `P22` is named by no §14.2 row | §14.2 rows name 28 distinct predicates; `P22` has **no** row (prose mention only at L385 and L1075, the latter misattributing §14.2's own coverage clause to `P22` where row 19 cites `P23`) | **CONFIRMED** |
| `MB-C` | ledger's three false `PASS` rows | ledger L329 `tier-1 gate rows 21/21 PASS` (actual 20), L338 `predicates named by ≥1 gate row 29/29` (actual 28/29), L340 `normative use of the forbidden arrow 0 PASS` (actual 2) | **CONFIRMED** |
| `MB-D` | §12.4 live absolute team-identifier claim | §12.4 L869 `team identifier as a **declared, textual or convenience** field \| **NOT RETAINED** — …**no team-identifier value in any tracked artifact**`, contradicted by §12.4 L871–L878 and §8.7 | **CONFIRMED** |
| `MB-E` | §8.4 defines `S8` as derived from the retained payload | §8.4 L556–L558: "…plus **one** trailing newline, derived at `N5` from the retained payload re-read from commit `B`'s tree" — contradicts L561–L563 ("**The load-bearing model is exact-byte retention**") and L575 ("OPTIONAL / EXTRA") | **CONFIRMED** |
| `MB-F` | §12.3 names `P24` for the raw-discovery prohibition | §12.3 L851 `**`P24` enforces this over the generation's tracked artifacts.**`; §5.2 assigns the prohibition to **`P25`** (L388, `RAW_DISCOVERY_RETAINED`); `P24` = envelope-reference acceptance (L387) | **CONFIRMED** |
| `MB-G` | §3.1's `S2`/`S3`/`S4` digest homes say `S10` | L162/L163/L164 say "digest in `S10`"; §3.1's own rule (L173–L174) says `S1`…`S4` digests are recorded in **`S11`**; §4.2's `N6c` permits `S10` to record `S0`,`S7`,`S8`,`S9`,`S11`,`S12` and §4.4 has no `S10 ⟸ S2/S3/S4` edge | **CONFIRMED** |

Net effect: **no frozen blocker is refuted.** The brief's framing was materially wrong in three places,
and I record the corrections rather than the framing:

1. **NR3-5** — there is **no** §15 check that asserts zero normative uses of `→`; `V-18` is unrelated
   (B1/forbidden-token row). The only such assertion is the **run record** (ledger L340), and it is false
   (measured 2).
2. **NR3-7** — `V-18`'s Method is **field-scoped, not a bare-token scan**; the real defect is the
   Expected-vs-Method **unit** mismatch (the frozen closeout says the same at L226).
3. **NR3-2 / `META-1`** — the "seven distinct material defects plus one composite" sentence is
   **arithmetically consistent** with the eight canonical table rows. See `RECORD_HONESTY`.

---

## 2. `RECORD_HONESTY` block

### `CANONICAL_RESIDUAL_SET`

Mechanically extracted from the closeout's "Material blockers — canonical union (deduplicated)" table
(closeout L120–L129), one row per canonical id:

```
CANONICAL UNION TABLE rows: 8
['MB-A', 'MB-B', 'MB-C', 'MB-D', 'MB-E', 'MB-F', 'MB-G', 'MB-H']
```

`CANONICAL_RESIDUAL_SET = { MB-A, MB-B, MB-C, MB-D, MB-E, MB-F, MB-G, MB-H }`

### `CANONICAL_RESIDUAL_COUNT`

**8** — seven non-composite rows (`MB-A`…`MB-G`) plus the one composite row (`MB-H`).

### `META1_CORRECT_WORDING`

**`META-1` is NOT a defect; no correction is required.** The closeout sentence at L116 reads:

> The four lanes reported 10 distinct identifiers. They deduplicate to **seven distinct material defects**
> plus one composite.

Seven distinct defects **plus** one composite = **8**, which equals the canonical table's row count
**8**. The sentence and the table agree. **The correct wording is the existing wording**, optionally
sharpened to remove the additive ambiguity:

> They deduplicate to **eight canonical rows: seven distinct material defects plus one composite**
> (`MB-A`…`MB-G`, and `MB-H`).

**One secondary observation, non-blocking and not a numeric contradiction:** the immediately preceding
claim "The four lanes reported 10 distinct identifiers" is **not reproducible** from the lane memos by
identifier extraction. The four certifier memos contain **14** lane-local material-blocker identifiers —
`RR1-MB-1`…`RR1-MB-4` (4), `MB-RR2-1`…`MB-RR2-3` (3), `RR3-MB-1`/`RR3-MB-2` (2) and `MB-α`…`MB-ε` (5).
If "identifiers" means *atomic distinct defects reported* rather than *lane-local ids* then "10" is
plausible (~8–10 after cross-lane dedup of the `P22`, `V-9` and ledger-count repeats) but is not
verifiable from the frozen bytes, because the closeout does not define the counting unit. Recommendation:
state the unit — "the four lanes reported **14** lane-local material-blocker identifiers, which
deduplicate to **eight** canonical rows…" — or delete the number.

### `META2_TABLE_DERIVED_COUNTS`

Mechanically extracted from the closeout's "`MB-1`…`MB-13` closure — honest result" status table
(closeout L152–L166). The row classifier keys on the literal status text in the second cell
(`CLOSED` vs `NOT fully closed`):

```
MB-1..MB-13 status rows: 13
  CLOSED      n=10 : ['MB-3','MB-4','MB-5','MB-7','MB-8','MB-9','MB-10','MB-11','MB-12','MB-13']
  NOT closed  n= 3 : ['MB-1','MB-2','MB-6']
```

- **CLOSED = 10:** `MB-3`, `MB-4`, `MB-5`, `MB-7`, `MB-8`, `MB-9`, `MB-10`, `MB-11`, `MB-12`, `MB-13`.
- **NOT fully closed = 3:** `MB-1`, `MB-2`, `MB-6`.

**Agreement check:**

| Surface | Stated | Table-derived | Agrees? |
|---|---|---|---|
| Summary sentence, closeout L168 | "**Six of thirteen are closed; seven require a further pass.**" | 10 closed / 3 not closed | **NO** |
| Step-size paragraph, closeout L263 | "**Six of thirteen** material blockers are closed, …" | 10 / 3 | **NO** |
| Step-size paragraph, closeout L265 | "The **seven residual defects** are all **text-level** — …" | 8 canonical rows (`MB-A`…`MB-H`); 7 distinct + 1 composite; **not** 7 residual `MB-n` blockers | **NO** as worded (conflates the two id spaces) |
| Step-size paragraph, closeout L275 | "That is where all **seven residual defects** live." | same as L265 | **NO** as worded |
| Parent-verification paragraph, closeout L184–L205 | no `MB-1`…`MB-13` count claim; it lists `FAIL` on `MB-A`, `MB-B`, `MB-D`, `MB-E`, `MB-F`, `MB-G`, `MB-H` | consistent with the 8-row canonical table (a 7-of-8 subset); **omits `MB-C`** from the `FAIL` list although the same section records `MB-C` at L133–L143 and L215 | no numeric contradiction; one completeness wrinkle |

**Root cause (worth recording forward):** the number **7** is correct for the *canonical* id space
("seven distinct material defects" plus the `MB-H` composite) and was then reused for the *`MB-n`*
id space, where the correct value is **3**. The closeout's own L265 sentence is where the two id spaces
collide.

### `META2_CORRECT_WORDING`

This is a correction **recorded forward**; the frozen closeout (blob fixed at the base) is **not** edited,
and neither is the frozen ledger.

1. **Closeout L168** — replace

   > **Six of thirteen are closed; seven require a further pass.**

   with

   > **Ten of thirteen are closed; three require a further pass** — `MB-1`, `MB-2` and `MB-6`.

2. **Closeout L263** — replace

   > Six of thirteen material blockers are closed, the design authority is now durable and repository-resolvable,

   with

   > Ten of thirteen material blockers are closed (`MB-1`, `MB-2` and `MB-6` remain open), the design authority is now durable and repository-resolvable,

3. **Closeout L265** — replace

   > The seven residual defects are all **text-level** — a stale parenthetical, a missing gate row, three false
   > ledger rows, one surviving absolute claim, one surviving derivation clause, and a set of wrong
   > cross-references.

   with

   > The eight canonical defect rows of the union table (`MB-A`…`MB-H` — seven distinct defects plus the
   > `MB-H` composite) are all **text-level** — a stale parenthetical, a missing gate row, three false
   > ledger rows, one surviving absolute claim, one surviving derivation clause, and a set of wrong
   > cross-references.

   (If the author intends the sentence to speak only about the three residual `MB-n` blockers, the correct
   form is: "The three residual blockers (`MB-1`, `MB-2`, `MB-6`) plus the other four canonical defects are
   all text-level …". Either way "seven" must not be reused for the `MB-n` space.)

4. **Closeout L275** — replace

   > That is where all seven residual defects live.

   with

   > That is where all eight canonical defect rows live (and all three residual `MB-n` blockers).

5. **Closeout L184–L205 (parent-verification paragraph)** — optional completeness fix: add `MB-C` to the
   `FAIL` enumeration, since the same section's forward correction table (L136–L143) and its minimum-
   corrections list (L215) both treat `MB-C` as confirmed. The paragraph currently reads "`FAIL` on the
   same defects the certifiers then confirmed: `MB-A` … `MB-B` … `MB-D` … `MB-E` … `MB-G` … and
   `MB-F`/`MB-H`".

---

## 3. `COUNTS` block (all values mechanically observed in this worktree)

### 3.1 §3.3 declared echoes vs their tables — 13 rows

| Quantity | Declared echo | Mechanically measured | Value agrees? | `Checked by` cell | Instrument performs that count? |
|---|---|---|---|---|---|
| Nodes | 12 | 12 (§3.1 rows) | YES | `V-1` | YES |
| Conditional nodes | 0 | 0 (§3.2) | YES | `V-2` | YES |
| Stages | 9 | 9 (§4.1 rows) | YES | `V-2` | YES |
| Sub-stages | 5 | 5 (§4.2 rows) | YES | `V-2` | YES |
| Rank groups | 10 | 10 (distinct ranks §4.3) | YES | `V-3` | YES |
| Dependency edges | 28 | 28 (§4.4 rows) | YES | `V-5` | **NO — `V-4` does it** (NR3-F01) |
| Declared non-edges | 3 | 3 (§4.5 rows) | YES | `V-6` | YES |
| Predicates | 29 | 29 (§5.2 rows) | YES | `V-8` | YES |
| Distinct failure codes | 29 | 29 (§13.1 rows) | YES | `V-11` | YES |
| Indexed invariants | 12 | 12 (`I-1`…`I-12`; §6 prose L407) | YES | `V-12` | **NO — no check counts invariants, and `§6` is not a table** (NR3-F02) |
| Verification checks | 21 | 21 (§15 rows) | YES | `V-13` | YES |
| Tier-1 gate rows | 20 | 20 (§14.2 rows) | YES | `V-14` | YES |
| Load-bearing machine-readable tables | 6 | 6 (§17 enumeration L1228–L1231) | YES | `V-15` | YES (via §17's enumerated list; §17 is prose, so the "authority is a table" premise is strained) |

**All 13 declared echo values are correct.** Two of the thirteen instrument attributions are wrong
(`Dependency edges`, `Indexed invariants`); one preamble sentence attributes all thirteen to `V-11`
(NR3-F12).

### 3.2 §13.1 code rows

- revision 3 §13.1 code rows: **29** (header `— 29 codes`, L971; matches §3.3 L208 and §17 L1229).
- revision 2 §12.1 code rows: **33** (header `— 33 codes`, rev2 L812; matches rev2 §3.2 echo `33`).
- duplicate tokens: **0** in both; digit-bearing tokens: **2** (NR3-F14).

### 3.3 Added / removed code sets

- **Added (revision 3 − revision 2) = 7:** `AUTHORITY_ECHO_MISMATCH`,
  `AUTHORITY_CONSUMPTION_NOT_RECORDED`, `ENVELOPE_REFERENCE_NOT_ACCEPTED`, `GATE_COVERAGE_INCOMPLETE`,
  `RAW_DISCOVERY_RETAINED`, `S8_NOT_RETAINED_EXACTLY`, `SEAL_IDENTITY_HOME_INCOMPLETE`.
  §13.1's prose declares **3** → **incomplete by 4**.
- **Removed (revision 2 − revision 3) = 11:** `OWNER_RULING_ABSENT`, `OWNER_RULING_AMBIGUOUS`,
  `OWNER_RULING_UNRESOLVABLE`, `OWNER_RULING_DIGEST_MISMATCH`, `OWNER_RULING_INAPPLICABLE`,
  `OWNER_RULING_NOT_EFFECTIVE`, `OWNER_RULING_ALREADY_CONSUMED`, `OWNER_RULING_BRANCH_CONFLICT`,
  `OWNER_RULING_SUPERSEDED_AFTER_FREEZE`, `OWNER_RULING_SUPERSESSION_INCOMPLETE`,
  `SUPERSESSION_DELTA_INVALID`. §13.1's prose list of 11 is **complete and correct**; §17's **12** is
  wrong (NR3-F04).
- Sanity: `33 − 11 + 7 = 29` ✓.
- `OWNER_RULING_NOT_PRIOR`, `OWNER_RULING_SCOPE_MISMATCH`, `TARGET_SAFETY_NOT_VALIDATED`: **absent from
  both** revision-2 and revision-3 tables (already removed in revision 2), so they are correctly excluded
  from the delta and correctly listed as "carried from revision 2" prose.

### 3.4 `→` occurrences by class

- Total occurrences of U+2192: **4** (`grep -c '→'` = 4; `grep -o '→' | wc -l` = 4).
- (i) ban / specification-of-the-ban: **1** — L254.
- (ii) normative: **2** — L575 (§8.4 bold declaration), L814 (§11 normative byte-discipline table row).
- (iii) historical/discussion label: **1** — L48 (§1.1 revision-2 defect cell).
- §15 checks that instrument `→`: **0** (`grep -n arrow <spec>` → no match; `V-18` is unrelated).
- Run-record instruments asserting zero: **1** (ledger L340), value **false** (0 asserted vs 2 measured).

### 3.5 Stale / wrong §-references

**In §1.1 (L39–L55):**
- Unresolvable against revision 3: `§7.6` (L43 ×2), `§11.4` (L43 ×2) — 2 distinct numbers, 4 occurrences;
  **2 of the 4 occurrences (L43 left column) are legitimate revision-2 self-references**, so the stale
  occurrences in the **disposition** column are **2**.
- Resolvable but wrong-subject in the disposition column: `§9.1`-as-authority-path (L42), `§4.2` (L49),
  `§8.2` (L50, L51, L52) — **5 occurrences, 4 distinct numbers**.
- Non-`§` id citations that are wrong: `` `P9` `` (L47), `` `N8` row 22`` (L48) — **2**.
- Legitimate revision-2 self-references (not defects): `§9.1` (L42 left), `§7.6` (L43 left),
  `§11.4` (L43 left), `§14` (L44 left), `§9.2` (L45 left), `§16` (L55 left) — **6 occurrences, 6 distinct
  numbers**, unlabelled as such.
- **Summary of distinct §-reference targets to fix in §1.1 (disposition column only): 7** — `§7.6`→`§12.4`
  (L43), `§11.4`→`§12.4` (L43), `§9.1`→`§7.2` (L42, authority path), `§4.2`→`§12.4` (L49),
  `§8.2`→`§8.3` (L50, L51, L52), `§15`→`§16.2` (L53). Non-`§` id corrections in §1.1: **2**
  (`` `P9` ``→`` `P5b` `` L47; delete "`N8` row 22" L48).

**Outside §1.1:** stale this-document `§`-references = **1** (`§11.3` at L132 — NR3-F10).
Other-document `§`-references verified as legitimately external (not defects): `CANONICAL_CONTRACTS.md §5`
(L68, L752), "design record `§6.3`" (L125), C² rev-6 `§11.5` (L400, L1120), C² `§15.3` (L739), C² rev-6
`§28` (L740, L901).

---

## 4. `VERDICT`

**`NR3_BLOCKED`**

Rationale: the composite `MB-H` is **real in every sub-item I was asked to verify** — six of the eight
sub-items are confirmed defects (wrong edge-count instrument, an invariant echo with no instrument at all,
an incomplete "added codes" list, a wrong removed-code count, two normative uses of the forbidden arrow,
and six stale §1.1 cross-references) and the remaining two (`V-18`, `V-20`) are confirmed instrument-
wording defects. I additionally found four defects the frozen closeout's `MB-H` did not enumerate
(NR3-F05 §17 "five predicates", NR3-F10 §2.2 `§11.3`, NR3-F11 `P9`→`P5b`, NR3-F12 §3.3 preamble `V-11`,
NR3-F13 §16 `RC-D`) and re-confirmed `MB-A`…`MB-G`. The count and record-honesty surfaces this lane owns
are therefore **not** self-consistent, and the specification is not certifiable as frozen. The frozen
closeout's `META-1` claim is **not** a defect (8 = 7 + 1 composite); its `META-2` claim **is** (table says
10 closed / 3 not; prose says 6 / 7).

---

## 5. `NON_ACTIVITY` statement

- **Files created or modified:** exactly **one** — this memo
  (`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/lanes/NR3-cross-reference-count-assertions.md`),
  committed alone on my own branch. No other repository file was created, edited, moved or deleted.
- **Git writes:** exactly `git add` + `git commit` of that one file on
  `agent/run-20260920-gate0-recovery-evidence-dag-spec-normalization/NR3`. **No push.** No branch
  creation/deletion, no merge/rebase/cherry-pick, no `reset`, no `clean`, no `stash`, no force operation.
- **Delegation:** **no** child agent, subagent, fork, workflow or Ralph loop was spawned; `delegationDepth`
  remained 1.
- **Reads only:** the revision-3 and revision-2 spec blobs (`git show`), the frozen remediation closeout,
  the frozen remediation ledger, the four certifier lane memos, and this lane's own DSH session
  descriptor. All counting was done with ephemeral `python3`/`grep` pipelines reading `git show` output
  through pipes. Two `git show` extracts of the revision-2/revision-3 blobs were briefly written under
  `/tmp/nr3work/` (outside the repository, containing only already-public repository bytes) as read-only
  scratch for the revision-2 diff; they have been **removed**. No file anywhere holds a deliverable other
  than this memo.
- **Not performed:** no implementation, plan, build, signing, `codesign`, `swift build`, live Stage-B
  probe, provider/cloud call, network request, model download, dependency install, protected/archive/scored
  media touch, Gate promotion, or runtime `PASS` of any kind. `NEITHER` a runtime nor a certification
  result is claimed by this memo.
- **Privacy:** no certificate common name, email address, personal name, team-identifier string, or
  concrete local-user-path value was transcribed. All paths quoted are repository-relative; no home
  directory prefix appears in this memo.
- **Frozen artifacts:** the frozen revision-3 spec, the frozen remediation closeout and the frozen
  remediation ledger were **not** edited. Every correction in this memo is recorded **forward** as
  proposed replacement text for a later, separately authorized turn.
