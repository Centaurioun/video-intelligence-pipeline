# Gate-0 Recovery Evidence-DAG — Spec Revision 4 Normalization and Final Remediation Closeout

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-normalization`
**Ledger:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/ledger.md`
**Battery:** `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-normalization/battery.py`
**Root-cause lanes:** `…/lanes/NR1-*.md`, `NR2-*.md`, `NR3-*.md`, `NR4-*.md`
**Wave-1 final-review lanes:** `…/lanes/FV1-*.md`, `FV2-*.md`, `FV3-*.md`, `FV4-*.md`
**Wave-2/3 verification lanes:** `…/lanes/FW1-*.md`, `FW2-*.md`, `FW3-*.md`, `FX1-*.md`, `FX2-*.md`
**Wave-4 lane:** `…/lanes/AG1-*.md` (recorded in §"Wave 4" below)

---

## Disposition

**`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_NORMALIZATION_NOT_READY`**

The architecture is not implicated: no lane found `A′` impossible, and this turn changed no node, stage,
rank, predicate, code, check or rank id set. Every residual in this turn was a **specification-text,
cross-reference, provenance or record-honesty** defect of the class this turn existed to eliminate.

**The pass rule is not met.** The required pass condition is that all four final-review lanes return
`CERTIFIED` for the frozen candidate and that the parent's independent verification pass. That condition was
**not** reached: `FV1` returned `CERTIFIED`, but `FV2`, `FV3` and `FV4` returned `BLOCKED` against the first
frozen candidate, and although every blocker they raised was subsequently closed and two later waves
(`FW2_CERTIFIED`, `FW3`, `FX1`, `FX2`) plus the parent battery verified the later candidates, **no wave ran
the four required `FV1`–`FV4` scopes over the final frozen blob.** That gap is recorded in the ledger §14.2
and is the reason for this disposition.

**No remediation was performed after the final freeze.** Planning was not invoked, no implementation was
authorized, and canonical `main` was not touched.

---

## Subject and identity

```
BASE_SHA                    7a1f75d92df8e460745134fb5a178f6f07452078
CURRENT_CONTROLLER_SHA      7a1f75d92df8e460745134fb5a178f6f07452078 at start; advanced by this turn's commits
CURRENT_MAIN_SHA            e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b   UNCHANGED
SUBJECT_REVISION            revision 3 (the remediated-against revision)
SUBJECT_BLOB                7778b5cf57653e9eee1ec102031096c5d9446400
SUBJECT_SHA256              763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179
SUBJECT_LINES               1251
CAPTURED_SPEC_BLOB          7778b5cf57653e9eee1ec102031096c5d9446400     (all lanes MATCH)
CAPTURED_SPEC_SHA256        763931056aea14d35a6106e6f29155f42bbab0b40e9c0a54471c776372875179   (MATCH)
CAPTURED_SPEC_LINES         1251                                        (MATCH)

FROZEN_SPEC_COMMIT          3dd8e16ef860be3241f373f01696bae08188876c   (fifth and final freeze)
SPEC_PATH                   docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
SPEC_BLOB                   dc5c2a33dec4766c20cdade384066cb6f838a4ba
SPEC_SHA256                 d8460062c6e582057c41d4e4e52a28bdd5e33c677884fa6474f573a9f90a8c55
SPEC_LINES                  1328
DESIGN_RULING_PATH          docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md
DESIGN_RULING_ID            GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20
DESIGN_RULING_BLOB          8259d48aac1bac40878a5288fc70e95f353431ac   (byte-unchanged by this turn)
DESIGN_RULING_INTRODUCING_COMMIT
                            6b4ee26483ccadb399483f039d3901d00740f42a   (revision 3's turn; not this turn)
COORDINATOR_STATE_PATH      docs/gates/gate0/COORDINATOR_STATE.md        (not modified by this turn)
C2_SPEC_BLOB                f0d070f6e34ca107c03c8cfd35b79b246110f4a0   (byte-unchanged)
REV9_PLAN_BLOB              f6b89017f61ffc5dce4e6b1f2fe9929b268b353f   (byte-unchanged)
CANONICAL_CONTRACTS_BLOB    c0b665d70b311dd98b7ff9f4f564b2d5750ed17b   (byte-unchanged)
CANONICAL_MAIN              e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b   UNCHANGED

FREEZE CHAIN                95547c7c… → 2d216857… → 1b76bf7f… → d71097eb… → 3dd8e16e…
```

---

## What this turn did

1. **Established the root cause.** The repeated failure class was not architectural: corrections closed the
   underlying model while **stale prose echoes and cross-references survived**. The turn therefore did not
   patch sentences; it normalized the document's sources of truth.
2. **Adopted one document-normalization rule** (spec §3.3): every derived fact has exactly one authoritative
   home; a value derivable from a normative table must not be restated in prose unless a named mechanical
   check re-derives it from that table.
3. **Gave every load-bearing table a stable semantic identifier** and rewrote normative cross-references to
   cite the identifier rather than a mutable section number.
4. **Closed the revision-3 canonical residual set** `MB-A`…`MB-H`, each remediated at its root.
5. **Corrected the record forward** for `META-1` (verified **not** a defect) and `META-2` (verified a defect:
   the frozen summary said six/seventeen where its own table says ten/three).

---

## Canonical residual set for this turn

```
CANONICAL_RESIDUAL_SET = { MB-A, MB-B, MB-C, MB-D, MB-E, MB-F, MB-G, MB-H, META-1, META-2 }
CANONICAL_RESIDUAL_COUNT = 10                (derived: identifier rows of the ledger's §5 table)
```

Of those ten: **nine are confirmed defects** (`MB-A`…`MB-H`, `META-2`) and **one is not** (`META-1`). The
spec-defect subset is `MB-A`…`MB-H` — derived count **8** (seven single-defect groups plus the one composite
group `MB-H`, whose eight sub-items were verified individually).

### `MB-A` … `MB-H` — closure

| ID | Remediation | Status |
|---|---|---|
| `MB-A` | §15 `V-9`'s digit-bearing code-token assertion **deleted**; `V-9` now binds row/token uniqueness and cell non-emptiness only | **CLOSED** |
| `MB-B` | `P22` redefined as the **aggregate** predicate and named by `TABLE-TIER1-GATE` row 19 (conjunction of rows 1–18); `P23`'s coverage domain narrowed to exclude itself and named by closure row 20; model non-recursive; §14.2 prose, `V-10`, `V-14` and the §3.3 echo agree | **CLOSED** |
| `MB-C` | Frozen ledger **not edited**; its false `PASS` rows and three false closure bases corrected forward in the ledger §4.3; no artifact of this turn repeats the old measurements as true | **CLOSED FORWARD** |
| `MB-D` | Absolute team-identifier-absence clause removed; the **single** normative privacy rule stated once in §12.4 with the structural residual disclosed; every other site reduced to a reference | **CLOSED** |
| `MB-E` | §8.4 defines `S8` as **the exact bytes the verifier captures at `N5`**; the payload-derivation clause deleted; transformation remains EXTRA / NON_LOAD_BEARING and is named by no gate | **CLOSED** |
| `MB-F` | §12.3 now cites **`P25`** for the raw-discovery prohibition | **CLOSED** |
| `MB-G` | `S2`/`S3`/`S4` digest-home cells corrected to `S11`; the `S9 ⟸ S2` edge re-typed `RECORDS_IDENTITY`; §3.1 now distinguishes the one recording home from the relations that merely name a digest; `S9`'s node cell corrected | **CLOSED** |
| `MB-H` | All eight sub-items closed: edge-count attribution → `V-4`; instrument-free invariant echo **deleted**; §13.1 added-code set corrected to the seven mechanically derived codes; removed-code arithmetic corrected to eleven; forbidden arrows reduced to the single ban statement; every stale §1.1 reference repointed; `V-18` expected-cell unit corrected; `V-20` rationale corrected | **CLOSED** |

### `META-1` / `META-2` — record honesty

| ID | Disposition |
|---|---|
| `META-1` | **NOT A DEFECT.** The frozen closeout's "seven distinct material defects plus one composite" equals the eight rows of its own canonical table. One optional de-ambiguation recorded; one secondary non-blocking observation: its "10 distinct identifiers" clause is not reproducible by identifier extraction (the four lane memos carry 14 lane-local material-blocker identifiers), and the counting unit is undefined. |
| `META-2` | **DEFECT CONFIRMED.** The frozen closeout's own `MB-1`…`MB-13` table says **10 `CLOSED`** (`MB-3`, `MB-4`, `MB-5`, `MB-7`, `MB-8`, `MB-9`, `MB-10`, `MB-11`, `MB-12`, `MB-13`) and **3 `NOT fully closed`** (`MB-1`, `MB-2`, `MB-6`); its summary prose says "six … seven". The prose was corrected **forward** in the ledger §4.2; the frozen closeout was **not** edited. Root cause: the number 7 is correct in the canonical id space and was reused in the `MB-n` id space. |

---

## Prior registers

### `MB-1`…`MB-13` (revision-2 register)

| Reading | CLOSED | NOT fully closed | Exact ids |
|---|---|---|---|
| Frozen revision-3 closeout **table** (authoritative reading) | **10** | **3** | CLOSED: `MB-3,4,5,7,8,9,10,11,12,13`; not closed: `MB-1,2,6` |
| Frozen revision-3 closeout **prose** | 6 | 7 | — (does not match its own table) |
| After this turn's remediation, re-derived by `FW2` | **13** | **0** | all of `MB-1`…`MB-13` CLOSED on the candidate; none regressed |

### `P-MB-1`…`P-MB-18` (final-review register)

**18/18 satisfied** as recorded in the final-review closeout (independently verified by `FW2`), including
`P-MB-14` (the architectural defect structurally eliminated by `A′`) and `P-MB-16` (the team-identifier
residual properly disclosed rather than overclaimed absent).

---

## Required report fields

```
ARCHITECTURE_CHANGED                    NO
PREDICATE_COUNT                         29   (TABLE-PREDICATES rows; ids unchanged from revision 3)
FAILURE_CODE_COUNT                      29   (TABLE-CODES rows)
TIER1_GATE_ROW_COUNT                    21   (TABLE-TIER1-GATE rows; 20 at revision 3, +1 = the P22 aggregate row)
GRAPH_EDGE_COUNT                        28   (TABLE-EDGES rows; unchanged)
GRAPH_NON_EDGE_COUNT                     3   (TABLE-NONEDGES rows; unchanged)
GRAPH_NODE_COUNT                        12   (TABLE-NODES rows; unchanged)
STAGE_COUNT                              9   (unchanged)
SUB_STAGE_COUNT                          5   (unchanged)
RANK_GROUP_COUNT                        10   (unchanged)
VERIFICATION_CHECK_COUNT                21   (TABLE-VERIFICATION-CHECKS rows; unchanged)
LOAD_BEARING_TABLE_COUNT                 8   (§17 table directory rows; §3.3 echo re-derives)
```

### `P22` / `P23` model — exact description

`P22` is the **aggregate Tier-1 gate**: its declared result is the conjunction of `TABLE-TIER1-GATE`
capability rows 1–18, and it is named by that table's single **aggregate** row 19. `P23` is the
**gate-coverage closure**: every `MACHINE_REQUIRES_TIER1` predicate of `TABLE-PREDICATES` **other than `P23`
itself** must be named by at least one `TABLE-TIER1-GATE` row, and it is named by that table's single
**closure** row 20. `P23`'s own coverage obligation is discharged by row 20, which names it. The model is
**non-recursive**: row 19 consumes only the rows above it, and row 20's domain excludes itself. §14.2
declares **four** row kinds that strictly partition all 21 rows — capability (1–18), aggregate (19),
closure (20), and the single **re-verification** row (21), which names no predicate and is deliberately
outside `P22`'s capability domain. The gate-coverage set difference over all 29 predicates is **empty**.

### `S8` load-bearing model — exact description

`S8_VERIFIER_EXTRACTION_BYTES` is **the exact bytes the verifier captures at `N5`** by the operational
`codesign -d --entitlements :-` extraction (the whitespace-stripped `<?xml`…`</plist>` slice plus one
trailing newline). Those exact bytes are **retained byte-exact**; `B1` is a `sha256` over **those retained
bytes**; the embedded entitlement payload (`EMBEDDED_ENTITLEMENT_PAYLOAD`) is **separately retained and
bound**, and the required relation is `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)`. `S8`'s identity
is a property of the retained bytes, **not** of any regeneration from the payload. The experimentally
reproduced payload→`S8` transformation remains **EXTRA / NON_LOAD_BEARING** and is named by no predicate,
failure code, gate row or verification check.

### `S1`/`S2`/`S3`/`S4` digest home — exact description

`S1`…`S4` are pinned by the `S7` commit; the verifier computes their digests at `N5` and records them in
**`S11`**, and **that is the one recording home of each of those digests**. `TABLE-EDGES` carries no
`S10 ⟸ S2`/`S3`/`S4` edge, and the `N6c` permitted-record set does not admit them, so **`S10` is not a
digest home for `S1`…`S4`**. Three declared relations **name** `S2`'s digest without being a second
recording home: the `S12 ⟸ S2` `RECORDS_DIGEST` edge, whose value is the one already recorded in `S11`; and
the `S9 ⟸ S2` and `S8 ⟸ S2` `RECORDS_IDENTITY` edges, which bind the sealed payload by parsed equality
(`P8`) rather than by a digest of `S2`.

### Team-identifier privacy statement — exact description

**Stated once, in spec §12.4.** What is **prohibited** is every **standalone, declared, textual or
convenience** team-identifier field: no standalone team-identifier field exists, no team-identifier string
appears in `identity.json`, and no declared or textual team-identifier value appears in any tracked
artifact. What is **disclosed as an unavoidable structural residual** is any team-identifier byte
structurally contained in the retained `CodeDirectory`: the `CodeDirectory` **is** the signing-time-stable
identity pre-image and therefore cannot be elided, so the privacy rule is **minimization, not fictional byte
erasure**. The specification does **not** claim, and no artifact of this design may claim, that the retained
projection "carries no team identifier". Every other statement of the rule in the specification, the ledger
and the closeout is a **reference** to §12.4, not a second statement of it.

### Additional required counts

```
NEW_LOCAL_USER_PATH_OCCURRENCES          0    (spec 0; ledger 0; battery.py 0; all 14 lane memos 0)
FALSE_PASS_COUNT_IN_NEW_ARTIFACTS        0    (the frozen revision-3 ledger's false PASS rows are corrected
                                              forward in this turn's ledger §4.3 and are nowhere repeated as true)
STRONG_PROSE_ASSERTION_COUNT            104   (NR4's inventory) / 87 (FV3's independent inventory)
  KEEP_COUNT                             93 (NR4) / 78 (FV3)
  REWRITE_COUNT                          10 (NR4) /  9 (FV3)
  DELETE_COUNT                            1 (NR4) /  0 (FV3)
  UNBOUND_ASSERTIONS                      2 (NR4: A-65, A-89) / 4 (FV3); all are MEASURED statements of the
                                              preserved base state, not claims about this revision's closure
                                              surfaces — none is a load-bearing closure claim
PARENT_BATTERY                          PASS (0 failures) over 70+ checks incl. 17 non-sampled KEEP assertions
```

---

## Verdicts

### Wave 1 — final review (`FV1`–`FV4`), against blob `155c981e…`

| Lane | Verdict | Memo commit | Material blockers |
|---|---|---|---|
| `FV1` graph / predicates / gate closure | **`FV1_CERTIFIED`** | `3d5e9ec9ec7bbdfe771e1512d7af8dffb6710dc1` | none |
| `FV2` `S8` / seal / privacy / artifact homes | **`FV2_BLOCKED`** | `21507330f38b4f977300b444ae7706cb2622ecbe` | 2 |
| `FV3` record honesty / counts / cross-references | **`FV3_BLOCKED`** | `22dff1daa194e54f1d1ae8e4055b359dccb39ed6` | 4 |
| `FV4` complete requirements review | **`FV4_BLOCKED`** | `fc6026f7cd7f1f539340dc0aca969fe598d76d4d` | 3 |

Deduplicated: **six** distinct material defects, all independently re-derived by the parent against the
frozen bytes and all confirmed, then corrected in one pass (`R-1`…`R-6`, ledger §12.4).

### Waves 2–4 — verification of the corrections

| Lane | Verdict | Memo commit | Blockers at its subject |
|---|---|---|---|
| `FW1` `R-1`…`R-6` verification + own battery | `FW1_BLOCKED` | `1b6697d5a2a9b7e73e6fd69637e984808880ca02` | 1 (`S-1`); all six `R-*` verified CLOSED |
| `FW2` complete requirements re-review | **`FW2_CERTIFIED`** | `388192d3d7318c1508044ac870cb27a406a0e766` | none |
| `FW3` adversarial regression | `FW3_BLOCKED` | `e684d10ccbe560f054b26a64f3c3330e4de8caf2` | 1 (`S-1`, independently) |
| `FX1` `S-1` verification + own 85-assertion battery | `FX1_BLOCKED` | `aa75cb5371183e3724e525e7c3fa070f6598965c` | 1 (`T-1`/`T-2`); `S-1` **CLOSED**; battery 85 PASS / 0 FAIL |
| `FX2` final adversarial regression | `FX2_BLOCKED` | `35aadfc53c989190387776575ca7f5dac1c85667` | 2 (`T-1`, `T-2`) |
| `AG1` correction-text adversarial check + final whole-document pass | **`AG1_CERTIFIED`** | `d8b61727cb4a51015d494a776a5b00d0f3c497fc` | none (3 non-blocking; 2 applied) |

All five blockers raised by waves 2–3 were **self-inflicted by the parent's own correction passes** and each
was closed by the next pass: `S-1` (the `S12 ⟸ S2` clause) by generation 2; `T-1`/`T-2` (the two provenance
timing claims) by generation 3. A first draft of generation 3 additionally introduced three forbidden `→`
tokens, caught by the parent's own battery **before** its freeze. This is recorded as the honest cost of the
turn and is the same failure class the turn existed to eliminate.

### Wave 4 — `AG1`

`AG1` was spawned from the fourth freeze (`d71097eb…`, blob `86786e47715d0fef32336c029a99e22a4d1ea8c6`) and
was assigned the adversarial check of the `T-*` correction text — the explicit countermeasure to the two
self-inflicted defects of generations 1 and 2 — plus one final whole-document pass. It returned
**`AG1_CERTIFIED`** with **no material blocker**, independently confirming that the design-ruling path is
absent at `d6a3b10…` and present at `7a1f75d9…`, that its only touching commit is `6b4ee264` (revision 3's
turn), that `§1` and `§14.3` now agree, that the `§3.1` digest-home paragraph holds against every mirror, and
that `§8.6`'s new citation resolves. Its whole-document pass returned PASS on every count, closure,
identifier, arrow, cross-reference, privacy and `MB-A`…`MB-H` check.

Its two actionable non-blocking findings were applied: `§1.1` row 16 now enumerates **every** section this
revision changed and no longer overstates the identifier-citation claim; and `§14.3` now sends the
design-ruling **introducing commit** to this run's closeout (where it is recorded below) rather than to the
ledger, matching the convention revision 3 set. The third finding (`§9.5`'s retention domain not scoped
against `§8.7`'s elided-member seal-time digests) is a carried, pre-existing, non-blocking item: `§9.5` is
byte-identical to revision 3 and no instrument binds it to a completeness result.

**One residual gap remains and is stated plainly:** the final candidate (`dc5c2a33…`) carries these two
`AG1`-driven edits, which no lane has reviewed. All of `AG1`'s substantive verification applies to blob
`86786e47…`; these two edits are covered only by the parent's battery and by `AG1`'s own finding text.

---

## Parent independent verification

`PASS` on the final frozen blob for: identity and both authority blob sets; the complete graph (12 nodes,
9 stages, 5 sub-stages, 10 ranks, 28 edges with 0 rank violations / self-edges / future edges / duplicate
ordered pairs, 3 non-edges equal to the enumerated equal-rank pair set); the 29/29 predicate↔code bijection
in both directions with no orphans; the tier labels and the empty gate-coverage set difference; all twelve
§3.3 echoes against the tables they name, with every `Checked by` cell tested for whether that check performs
the derivation; every `TABLE-*` identifier used declared in the §17 directory and the directory count equal
to the echo; the `S1`…`S4` digest-home rule against every mirror; the `S8`/`B1` exact-byte model with the
transformation depended on by nothing; the privacy battery (0 concrete local-user paths, 0 email-shaped
tokens, no absolute team-identifier-absence claim, no transcribed team-identifier value); one forbidden-arrow
occurrence at the ban statement; every this-document `§N.M` reference resolving (only the three external
references remain); 0 placeholder tokens; and the revision-2→final failure-code arithmetic
(33 − 11 + 7 = 29, added and removed sets both matching the computed sets).

The parent also independently re-derived the fixture measurements read-only: embedded entitlement payload
803 B / `3a2c93d0…`; `S8` 768 B / `c6e5d058…a0e4` = the `B1` constant; member sum 264,342 B; the
whitespace-collapse-plus-newline step alone reproduces the constant, corroborating the
`NON_LOAD_BEARING` classification.

**`PARENT_INDEPENDENT_CHECK` = `PASS` for the final blob, with the certification gap recorded in the ledger
§14.2.**

---

## Minimum corrections for a later, separately authorized turn

1. Run the four required `FV1`–`FV4` scopes over the final frozen blob
   `dc5c2a33dec4766c20cdade384066cb6f838a4ba` and record the verdicts; the wave-1 verdicts do not cover it.
2. Retrieve and record the `AG1` memo verdict.
3. Decide whether `§3.3`'s two prose-declared authorities (`Conditional nodes`, `Rank groups`) should become
   a real table so that every echo names a table, or whether the current explicit exception text is
   sufficient.
4. Consider whether `§15`'s `Method` cells should cite stable table identifiers throughout rather than
   section numbers, which are unambiguous today because each cited section holds exactly one table.
5. Optionally sharpen `§15`'s "There is no fifth label" sentence, which is literally true (the `V-21` class
   is one of the four declared labels) but could read as inconsistent with the clause that follows it.
6. `V-20`'s marker-pattern list remains unenumerated; a later revision could enumerate it so that its
   zero-hit expectation is fully determined.

None of these alters `A′`, the artifact model, the graph, the predicates, the failure vocabulary, the gate
structure, the `S8` model, the digest homes or the privacy rule.

---

## Non-activity attestation

No implementation, implementation plan, build, signing, `codesign` mutation, live Stage-B probe,
provider/cloud/network activity, model download, dependency install, protected/archive/scored-media touch,
Gate promotion, destructive Git operation, force push, `git clean`, or hard reset was performed. Read-only
inspection of the preserved local Stage-B artifact under `.stage-b-build/` was performed by the parent and by
several lanes, which is permitted. **No personal value** — certificate common name, email address, personal
name, or team-identifier string — was transcribed into the revised specification, the design record, the
ledger, or any lane memo. **No new local-user-path occurrence remains**: `MEASURED` 0 across every artifact
this turn created or modified, after the two occurrences disclosed as `R-4` were replaced with placeholders;
the `NR4` lane memo carries a redaction note recording exactly what was replaced.

```
C2_SPEC_CHANGED             NO
REV9_PLAN_CHANGED           NO
RUNTIME_CODE_CHANGED        NO
SCHEMAS_CHANGED             NO
TESTS_CHANGED               NO
SCRIPTS_CHANGED             NO
CANONICAL_MAIN_CHANGED      NO
LIVE_PROBE_EXECUTED         NO
NETWORK_PROVIDER_ACTIVITY   NO
MODEL_DOWNLOAD              NO
DEPENDENCY_INSTALL          NO
PROTECTED_MEDIA_TOUCHED     NO
WRITING_PLANS_INVOKED       NO
IMPLEMENTATION_AUTHORIZED   NO
LIVE_PROBE_AUTHORIZED       NO
DESIGN_RULING_CHANGED       NO
COORDINATOR_STATE_CHANGED   NO
```

---

## Terminal disposition

**`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_NORMALIZATION_NOT_READY`**

`GATE0_EVIDENCE_DAG_ARCHITECTURE_RECONSIDERATION_REQUIRED` does **not** apply: no lane found `A′` impossible,
and this turn changed no architectural structure.

**This specification does not authorize implementation, does not invoke plan writing, and is not a
certification.**
