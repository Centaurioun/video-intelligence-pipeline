# Gate-0 Recovery Evidence-DAG — Spec Revision 3 Remediation Closeout

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-remediation`
**Ledger:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/ledger.md`
**Root-cause lanes:** `…/lanes/RA-authority-ruling-state.md`, `RB-s9-identity-s8-graph.md`,
`RC-privacy-measured-facts.md`, `RD-verification-completeness-record-honesty.md`
**State lane:** `…/lanes/S-STATE-coordinator-state-reconciliation.md`
**Certifier lanes:** `…/lanes/RR1-graph-identity-topology.md`,
`RR2-authority-b1-ruling-provenance.md`, `RR3-security-tier1-privacy.md`,
`RR4-record-honesty-completeness.md`

---

## Disposition

**`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REMEDIATION_NOT_READY`**

All four fresh independent certifier lanes returned **`BLOCKED`**, and the parent's own independent
verification — run from the frozen candidate before reading the certifier memos — independently
**confirms every claimed blocker** against the frozen bytes. Material blockers remain.

**The architecture is not implicated.** No lane found A′ impossible, and the independent review of
revision 2 had already returned `NEW_ARCHITECTURAL_BLOCKERS = NONE`. Every blocker below is a local
specification-text, cross-reference or run-record defect — not an architectural one.
`GATE0_EVIDENCE_DAG_ARCHITECTURE_RECONSIDERATION_REQUIRED` therefore does **not** apply.

**No remediation was performed after the certification wave**, per the turn's freeze rule. Planning was
not invoked. The frozen candidate's bytes were not edited after the freeze; the certification results and
the two corrections to the run record are recorded **forward only**, here, in this closeout.

## Subject

```
BASE_SHA                d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1
SUBJECT_REVISION        revision 2 (the remediated-against revision)
SUBJECT_BLOB            1c0bc3e95ceee06935f35fae407ea01389ca9550     (all four RCA lanes MATCH)
SUBJECT_SHA256          37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43   (MATCH)
SUBJECT_LINES           1099                                        (MATCH)

FREEZE_COMMIT           6b4ee26483ccadb399483f039d3901d00740f42a
RESULT_REVISION         revision 3
SPEC_PATH               docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
SPEC_BLOB               7778b5cf57653e9eee1ec102031096c5d9446400     (4/4 certifiers MATCH)
SPEC_SHA256             763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179   (4/4 MATCH)
SPEC_LINES              1251                                        (4/4 MATCH)
DESIGN_RULING_PATH      docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
DESIGN_RULING_ID        GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20
DESIGN_RULING_BLOB      8259d48aac1bac40878a5288fc70e95f353431ac    (4/4 MATCH)
DESIGN_RULING_INTRODUCING_COMMIT
                        6b4ee26483ccadb399483f039d3901d00740f42a    (the freeze commit; recorded here because
                                                                     the record and the ledger may not
                                                                     contain a value that post-dates them)
COORDINATOR_STATE_PATH  docs/gates/gate0/COORDINATOR_STATE.md
COORDINATOR_STATE_BLOB  d970489b68a9c28b4e44cb2ab989237ab3adb5d6    (4/4 MATCH)
CANONICAL_MAIN          e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b  UNCHANGED
```

## What this turn achieved (positively confirmed by the certifier wave)

The remediation is **partially** successful, and the union of the four certifier memos confirms a large
body of work as sound. Independent confirmations, all re-derived from the frozen bytes:

- **The formal design ruling record is correct.** It carries a unique decision-record id, authority,
  decision time, exact scope, validity, supersession/revocation semantics and explicit exclusions; it
  carries **no self-digest**; it refutes `CRYPTOGRAPHIC_OWNER_ATTESTATION`; it declares every
  `CANONICAL_CONTRACTS.md` §5 egress/subject field `NOT_APPLICABLE` with reasons; and it declares a
  per-item provenance class.
- **`OD-1(a)`-only is structurally true.** Zero live uses of the removed `OD-1(b)` vocabulary: no owner
  ruling artifact, no delta artifact, no resolver, no branch selector, no supersession machinery, no
  `OWNER_RULING_*`/`SUPERSESSION_*` code. Every surviving occurrence is a negative declaration or a
  verification-check obligation.
- **B1 is unconditional**, evaluated on the verifier-derived extraction against the normative constant,
  and cannot be parameterized by any artifact field. `S3` may only echo verifier-derived authority values
  and any mismatch fails closed (`P1`, `P2`).
- **The graph is sound.** 28 edges: 0 rank violations, 0 self-edges, 0 duplicate ordered pairs, 0 future
  dependencies; the non-edge set exactly equals the equal-rank pair set; predicate↔code is a 29/29
  bijection; `S7`→`S9`→`S13` topology and all three additive hops are stated; the `B` self-identity
  fixed-point argument is correct and the post-seal values have a unique later home.
- **The measured facts reproduce exactly.** Member sizes and the 264,342-byte sum; superblob length
  7,248 / count 5 / 52-byte `(type, offset)` index; the `LC_CODE_SIGNATURE` region ending at EOF with
  13,216 all-zero pad bytes disclosed; the `CodeDirectory` fields and CDHash
  `7620baf7…`; all 16 code slots and special slots −1/−2/−3/−5/−7; slot −5's pre-image being the 811-byte
  blob rather than the 803-byte payload; the payload byte-identical to the standalone render; `S8` =
  768 bytes with sha256 `c6e5d058…` = the B1 constant. **The parent reproduced the entire set
  independently** from the preserved fixture.
- **Privacy work is substantially correct.** A′ is the privacy-reduced projection and never the naive
  `.app`; the `Requirements` and `CMS-Signature` blobs are elided with seal-time digests and the
  "a retained digest is not reconstructability" sentence is normative; no CN, email, personal name or
  designated-requirement expression is retained; the raw-discovery prohibition now has a named predicate,
  a named code and a gate row; the entitlement allowlist matches the unchanged renderer and the
  repository's prohibited-network set exactly.
- **The state reconciliation is correct.** Forward-only, history-preserving (181 pre-existing non-empty
  lines, 0 lost, 0 deletions), digest-free, and it refuses to merge the two homonymous `OD-1` surfaces.
- **The closure domains are correct.** `PRIOR_MATERIAL_SET` = exactly 18 and `CURRENT_REMEDIATION_SET` =
  exactly 13; the ledger dispositions every member of both, with no stray identifier.
- **No new architecture.** No certifier found A′ altered, and no correction added a node, rank or edge
  without a stated replacement.

## Certifier wave — verdicts

| Lane | Scope | Verdict | Memo commit |
|---|---|---|---|
| `RR1` | graph / identity / topology | **`RR1_BLOCKED`** | `2538cc2d489f71232516551d2b8ef09e90ebcff8` |
| `RR2` | authority / B1 / ruling provenance | **`RR2_BLOCKED`** | `fdbcad51f2fde9e7dd21095795eaa7bf2f80f9e8` |
| `RR3` | security / Tier-1 / privacy | **`RR3_BLOCKED`** | `7feb659ed93ead6facff1dc83137df2929993a19` |
| `RR4` | record honesty / completeness | **`RR4_BLOCKED`** | `887a65a305bd8d1d4473a19b6e33390b7e4fca36` |

All four were spawned from the exact frozen candidate `6b4ee26483ccadb399483f039d3901d00740f42a`, are
`REVIEW_ONLY`, wrote exactly one file each, ran no git write other than `git add`/`git commit` of that
file on their own branch, pushed nothing, and used no nested delegation. Effective model/reasoning was
verified by the parent from each lane's own DSH session descriptor:
`deepseek-official` / `deepseek-flash` / `high` — **4/4 `VERIFIED EFFECTIVE`**.

## Material blockers — canonical union (deduplicated)

The four lanes reported 10 distinct identifiers. They deduplicate to **seven distinct material defects**
plus one composite. **The parent independently re-derived each one against the frozen bytes and confirms
all of them.**

| Canonical ID | Defect | Found by | Parent verification |
|---|---|---|---|
| **`MB-A`** | **§15 `V-9` self-falsifies.** It asserts "exactly one code token in this revision contains a digit"; the frozen §13.1 contains **two** — `S8_NOT_RETAINED_EXACTLY` and `GENERATION_B_TIER1_GATE_UNMET`. A token-shape scan over §13.1 yields 30 tokens for 29 rows. | RR1, RR4 | **CONFIRMED** — counted directly |
| **`MB-B`** | **`P22` is named by no §14.2 row**, so §14.2's "every `MACHINE_REQUIRES_TIER1` predicate of §5.2 is named by at least one row" is false; `P23`'s own `GATE_COVERAGE_INCOMPLETE` condition fires statically, `V-10`'s "zero unguarded" is unproducible, and §14.2 misattributes the coverage clause to `P22` (it is `P23`). A revision-3 regression from revision 2's combined `P26`, which *was* gated. | RR1, RR2, RR3, RR4 | **CONFIRMED** |
| **`MB-C`** | **The run ledger's §11 battery records false measurements**, and its `P-MB-4`, `P-MB-15` and `P-MB-18` bases are thereby false: `tier-1 gate rows 21/21 PASS` (actual 20), `predicates named by ≥1 gate row 29/29 PASS` (actual 28/29), `normative use of the forbidden arrow 0 PASS` (actual 2). | RR1, RR2, RR3, RR4 | **CONFIRMED** |
| **`MB-D`** | **§12.4 carries a live absolute team-identifier claim** — "no team-identifier value in any tracked artifact" — while commit `B`'s tree is tracked and retains the `CodeDirectory` byte-exact, inside which the team identifier is structurally embedded. This is the exact `MB-1`/`P-MB-16` class the revision claims closed, and it contradicts §8.7 Class I, §12.4's own next paragraph, §12.6 and §10.5's forbidden-sentence list. | RR3 | **CONFIRMED** — the `CodeDirectory` retains `teamOffset` with a present value |
| **`MB-E`** | **§8.4 still *defines* `S8` as derived from the retained payload** ("the whitespace-stripped … slice plus one trailing newline, derived at `N5` from the retained payload re-read from commit `B`'s tree"), contradicting its own exact-byte-retention model, `P8`, its `OPTIONAL / EXTRA` paragraph and §8.7. `MEASURED`: that whitespace-only derivation yields 767 bytes / `5427f063…` ≠ the 768-byte / `c6e5d058…` B1 constant; the step that reproduces B1 is the one declared non-load-bearing. On the definitional reading, B1 fails closed on an honest bundle. | RR1 | **CONFIRMED** — parent reproduced 767 / `5427f063…` |
| **`MB-F`** | **§12.3 names the wrong predicate**: "`P24` enforces this" for the raw-discovery and personal-field prohibition. §5.2 assigns that prohibition to `P25`; `P24` is envelope-reference acceptance. The ledger's `P-MB-15` row already names `P25`. | RR2, RR4 | **CONFIRMED** |
| **`MB-G`** | **§3.1's digest-home cells for `S2`, `S3` and `S4` say "digest in `S10`"**, contradicting §3.1's own single-valued rule (`S1`…`S4` digests are recorded in `S11`), §4.2's `N6c` permitted set, §4.4 (the sole graph of record, which has no `S10 ⟸ S2`/`S3`/`S4` edge) and `P18c`. A revision-3 introduction that re-opens the `G-3` class, whose recorded closure (`V-12`) cannot detect it because `V-12` requires only ≥1 consumer. | RR1 | **CONFIRMED** |
| **`MB-H`** | **Composite cross-reference and record-accuracy set.** §3.3 attributes the edge-count echo to `V-5` where `V-4` is the row-count instrument; §3.3 attributes the indexed-invariant echo to `V-12`, which performs no invariant count (so that echo has **no** instrument); §13.1's "Added in this revision" names 3 of the 7 codes new relative to revision 2; §17's "twelve failure codes" removed is actually 11; §8.4 and §11 contain 2 normative uses of the forbidden arrow `→`; §1.1's change-log cross-references point at section numbers that no longer exist in revision 3 (`§7.6`, `§11.4`, `§9.1` as the ruling home, `N8` row 22, `§14`); §15 `V-18`'s Expected cell is not literally satisfiable for the bare `scope` token; §15 `V-20`'s rationale is inaccurate though its row returns zero. | RR1, RR2, RR3, RR4 | **CONFIRMED** |

### Corrections to the frozen run record, recorded forward only

The frozen ledger §11 contains three false `PASS` rows and three false cross-references (canonical
blockers `MB-C` and `MB-H`). **The frozen ledger is not edited.** Its false values are corrected here:

| Frozen ledger row | Frozen value | True measured value |
|---|---|---|
| `tier-1 gate rows` | `21 / 21 / PASS` | **`20 / 20`** |
| `predicates named by ≥1 gate row` | `29/29 / 29 / PASS` | **`28/29`** — `P22` unnamed |
| `normative use of the forbidden arrow` | `0 / 0 / PASS` | **`2`** — §8.4 and §11 |
| `P-MB-4` basis | "appears only in the ban statements" | **false** — two normative uses |
| `P-MB-15` basis | names `P25` correctly | ledger §11 row contradicts it; spec §12.3 names `P24` |
| `P-MB-18` basis | "every count-bearing check re-counts the table it names" | **not achieved** — `V-9` self-falsifies, `V-10` is unproducible, one echo has no instrument |

`P-MB-4`, `P-MB-15` and `P-MB-18` therefore remain **NOT fully closed** in this revision.

## `MB-1`…`MB-13` closure — honest result

The remediation **resolved the substance** of all thirteen revision-2 blockers, and the certifier wave
confirms that substantively:

| ID | Status after certification |
|---|---|
| `MB-1` | **NOT fully closed** — the substance is corrected in §12.4's disclosure paragraph, but a live absolute claim survives three lines earlier in the same table (`MB-D`). The `P-MB-16` overclaim class recurs in a new location |
| `MB-2` | **NOT fully closed** — every count is now a derived echo and all thirteen echoes are correct, but `V-9` self-falsifies with a stale digit claim (`MB-A`) and three ledger `PASS` rows are false (`MB-C`) |
| `MB-3` | **CLOSED** — the field and the branch layer are gone; verified structurally by RR2 |
| `MB-4` | **CLOSED** — every authority value is verifier-derived with fail-closed echoes; no producer election channel; verified by RR2 |
| `MB-5` | **CLOSED** — the post-seal values have exactly one later home; the fixed-point argument verified by RR1 |
| `MB-6` | **NOT fully closed** — the retention model, `P8`, the `N8` row and §8.7 are consistent, but the `S8` *definition* sentence still says "derived from the retained payload" (`MB-E`) |
| `MB-7` | **CLOSED** — structural proof replaces the literal grep; verified by RR2/RR3 |
| `MB-8` | **CLOSED** — the three boundaries are stated distinctly; verified by all four lanes |
| `MB-9` | **CLOSED** — the `(type, offset)` index format and derived-length rule verified |
| `MB-10` | **CLOSED** — no repository-wide statistic remains in the normative spec; verified by RR4 |
| `MB-11` | **CLOSED** — two finite enumerated closure domains with a declared normalization key; verified by RR4 |
| `MB-12` | **CLOSED** — the durable design record is correct and the state surface is reconciled; verified by RR2 |
| `MB-13` | **CLOSED** — truthful scope, no new occurrence, durable residual disclosure; 0 new local-user-path occurrences across all 14 files this turn touched; verified by RR4 with a positive-control-validated instrument |

**Six of thirteen are closed; seven require a further pass.**

## `P-MB-1`…`P-MB-18` closure — honest result

All eighteen are dispositioned in the ledger §8. This turn's own `MB-1`/`MB-2` analogues mean two
statuses are again **not** fully achieved, and the closeout records that rather than claiming otherwise:

- **`P-MB-16`** — `CLOSED_BY_REVISION_3_WITH_DISCLOSED_STRUCTURAL_RESIDUAL` is **not** achieved as
  written, because a live absolute team-identifier claim survives in §12.4's own field table (`MB-D`).
  The residual must be stated, and no absolute claim may coexist with it.
- **`P-MB-18`** — `CLOSED_BY_REVISION_3` is **not** achieved, because `V-9` is self-falsifying, `V-10` is
  unproducible, one count echo has no instrument, and the run ledger records three false `PASS` rows
  (`MB-A`, `MB-B`, `MB-C`).
- **`P-MB-4`** and **`P-MB-15`** — the substance is closed, but the ledger's stated bases are false
  (`MB-C`, `MB-F`).

## Parent independent verification — result `FAIL`

The parent ran the same battery from the frozen candidate **before** reading the certifier memos, and
independently re-confirmed:

`PASS` on: frozen identity (spec blob/sha256/lines, ruling blob, state blob); all thirteen §3.3 count
echoes against their tables; rank discipline, no self-edge, no duplicate ordered pair, exact non-edge set
equality; predicate↔code 29/29 bijection both ways; `PRIOR_MATERIAL_SET` = 18 and
`CURRENT_REMEDIATION_SET` = 13 with every member dispositioned; no placeholder hit outside the declaring
row; no new local-user-path occurrence; authority paths resolve; the entire fixture measurement set,
including the 264,342-byte member sum, the 52-byte `(type, offset)` index, the 13,216 all-zero pad bytes,
and `S8` = 768 bytes / `c6e5d058…`.

`FAIL` on the same defects the certifiers then confirmed: **`MB-A`** (`V-9`'s "exactly one digit-bearing
code token" against a measured two), **`MB-B`** (`P22` gated by no row, so `V-10` is unproducible),
**`MB-D`** (§12.4's live absolute team-identifier claim), **`MB-E`** (§8.4's "derived from the retained
payload" definition, against a measured 767-byte / `5427f063…` whitespace-only derivation), **`MB-G`**
(the `S2`/`S3`/`S4` "digest in `S10`" cells), and **`MB-F`**/**`MB-H`** (the predicate and check
cross-reference errors). The parent therefore **does not** pass the revision and reports `NOT_READY`.

**No certifier disagreement required adjudication.** Where the lanes overlapped they agreed; where they
differed (RR1's and RR4's count of the digit-bearing tokens) the parent's own count settles it at two.

## Minimum corrections for a later, separately authorized turn

Recorded so the next pass does not have to re-derive them. **None of these alters A′.**

1. `MB-A` — restate `V-9`'s parenthetical to "exactly **two** code tokens contain a digit", or remove the
   count from the method and let the row count rows only.
2. `MB-B` — give `P22` a gate row, and narrow `P23`'s coverage domain so a predicate cannot be its own
   coverage obligation; make §14.2's prose, `V-10` and the corresponding ledger row agree.
3. `MB-C` — correct the ledger's three false `PASS` rows and the three false closure bases, by append.
4. `MB-D` — reduce §12.4's clause to the declared/textual/convenience form and state the structural
   embedding once, positively, with no co-existing absolute.
5. `MB-E` — state that `S8` is captured at `N5` and retained byte-exact, and delete the
   "derived … from the retained payload" clause from the definition sentence.
6. `MB-F` — correct §12.3's predicate id from `P24` to `P25`.
7. `MB-G` — correct the `S2`/`S3`/`S4` home cells to `S11` and reconcile them with §3.1's single-valued
   paragraph, §4.2's `N6c` permitted set, §4.4 and `P18c`.
8. `MB-H` — correct the §3.3 check attributions (`V-4` for the edge count; a named instrument, or an
   explicit "declared echo, checked by inspection", for the invariant count), the §13.1 and §17 delta
   arithmetic, the two normative uses of the forbidden arrow, and every stale §1.1 cross-reference.
9. The two non-blocking instrument-wording items: `V-18`'s Expected unit versus its field-scoped Method,
   and `V-20`'s rationale.

## Non-activity attestation

No implementation, implementation plan, build, signing, `codesign` mutation, `swift build`, live Stage-B
probe, provider/cloud activity, model download, dependency install, protected/archive/scored-media touch,
Gate promotion, destructive Git operation, force push, `git clean`, or hard reset was performed.
Read-only inspection of the preserved local Stage-B artifacts under `.stage-b-build/` was performed by the
parent and by several lanes, which is permitted. **No personal value** — certificate common name, email
address, personal name, or team-identifier string — was transcribed into the revised specification, the
design record, the ledger, or any lane memo. **No new local-user-path occurrence** was admitted:
`MEASURED` 0 across all fourteen files this turn created or modified, with the instrument validated
against known-positive historical files; the single occurrence in `COORDINATOR_STATE.md` is a pre-existing
tracked line preserved under the history-preservation rule and is disclosed as
`HISTORICAL_AUDIT_PRIVACY_RESIDUAL`.

```
CANONICAL_MAIN_CHANGED    NO
C2_SPEC_CHANGED           NO
REV9_PLAN_CHANGED         NO
RUNTIME_CODE_CHANGED      NO
SCHEMAS_CHANGED           NO
TESTS_CHANGED             NO
SCRIPTS_CHANGED           NO
WRITING_PLANS_INVOKED     NO
IMPLEMENTATION_AUTHORIZED NO
LIVE_PROBE_AUTHORIZED     NO
LIVE_PROBE_EXECUTED       NO
NETWORK_PROVIDER_ACTIVITY NO
MODEL_DOWNLOAD            NO
DEPENDENCY_INSTALL        NO
PROTECTED_MEDIA_TOUCHED   NO
```

## Step size achieved, and what this turn proves about the instrument

Six of thirteen material blockers are closed, the design authority is now durable and repository-resolvable,
the state surface is reconciled forward without losing a line, and the architecture remains unchallenged.
The seven residual defects are all **text-level** — a stale parenthetical, a missing gate row, three false
ledger rows, one surviving absolute claim, one surviving derivation clause, and a set of wrong
cross-references.

That is exactly the class the remediation was supposed to eliminate, and the certifier wave caught it
again from the frozen bytes. The lesson recorded for the next pass is procedural, not architectural: **the
remediation's own count and cross-reference edits must be validated by a mechanical self-consistency
check before the candidate is frozen**, not only by the closure battery that checks the tables' internal
arithmetic. The battery the parent ran verified every *declared count against its table* and every *table's
internal closure*; it did **not** verify every *prose sentence that asserts a coverage or attribution
property*. That is where all seven residual defects live.
