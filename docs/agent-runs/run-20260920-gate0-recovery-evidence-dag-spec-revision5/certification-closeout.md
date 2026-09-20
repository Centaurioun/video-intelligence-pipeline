# Certification closeout — Gate-0 Recovery Evidence-DAG spec **revision-5 surgical remediation**

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec-revision5`
**Owner:** main agent (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical integrator and sole spec writer.

```
PRIMARY_DISPOSITION = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED
SPEC_READY_FOR_WRITING_PLANS = NO
IMPLEMENTATION_AUTHORIZED = NO
```

---

## 1. Frozen subject — immutable for the rest of this turn

```
SPEC_FREEZE_COMMIT   4addd9c26fa98a7fbb544a44d541967c084a3b42
SPEC_BLOB            c35416c9d6b67418a18cfd504d3307f998dabd74
SPEC_SHA256          ac0867cbe4e7d02cff0fb9121b7e1c579a596c5c6e3ff79101178f84f38b6d92
SPEC_LINES           1395
PRE_REMEDIATION       blob dc5c2a33dec4766c20cdade384066cb6f838a4ba · 1328 lines · subject b3056550…
TOUCHED SECTIONS      §1.1 §3.1 §4.2 §5.2 §8.7 §9.4 §9.5 §10.4 §12.5 §13.1 §14.2   (exactly 11)
```

The freeze commit was created **once**, before the certification wave. **No character of the specification
was changed after it**, and none will be in this turn. Every certification lane below independently
re-verified the blob, sha256 and line count from its own worktree at exactly this commit, and every lane's
worktree still carries spec blob `c35416c9…` at its head.

---

## 2. Certification wave — four fresh lanes from the same freeze commit

All four lanes were spawned in one wave from exactly `SPEC_FREEZE_COMMIT`, each in its own out-of-tree git
worktree, `REVIEW_ONLY`, declared `deepseek-flash` / reasoning `high`. No lane wrote the spec; no lane
spawned a child. Write-scope was parent-verified: `git diff --name-only 4addd9c2 <lane>` is exactly one path
per lane — that lane's memo — and the spec blob at every lane head is `c35416c9…`.

| Lane | Verdict | Memo commit | Memo blob (preserved) |
|---|---|---|---|
| `CV1-graph-predicate-gate-regression` | **`CV1_CERTIFIED`** | `f3898cdc8a7a0f7f30feb96aa4bae0a9f04180ed` | `0bffcc1f9c3953ece4957b84931ddcf9c4b8b9a0` |
| `CV2-retention-s8-s9-privacy` | **`CV2_BLOCKED`** | `72b7c72e752e870aaf69dee0265ddb41deb667bd` | `365d2f79ab463ca051520672c8df4e8ac094b506` |
| `CV3-record-honesty-change-history` | **`CV3_BLOCKED`** | `857e66675fae1e46b4adcf33dc5302c1c0411a01` | `defaa7379275120ea18802ec0eb8ea072b419cb8` |
| `CV4-complete-adversarial-review` | **`CV4_BLOCKED`** | `e106cf05f83fcff517b96cb1070d8ac656ca786b` | `9d06a14799f24607d0bb28e1660085255e22fab1` |

All four memos are preserved byte-identically under `docs/agent-runs/<run>/lanes/`.

**Pass condition not met.** Per the governing rule, `FINAL_CERTIFIED` requires all four lanes `CERTIFIED`
and a passing parent check against the same immutable freeze commit. Three lanes are `BLOCKED`.
`SPEC_READY_FOR_WRITING_PLANS = NO`.

---

## 3. What the wave confirmed — both named blockers are genuinely closed

Unanimously, and independently re-derived by three of the four lanes:

| Item | CV1 | CV2 | CV3 | CV4 | Parent |
|---|---|---|---|---|---|
| `MB-C1` closed (no changed-section enumeration survives) | ✅ | ✅ | ✅ | ✅ | ✅ |
| `FV2-B1` closed (`P20` has a deterministic PASS path) | ✅ | ✅ | ✅ (core) | ✅ | ✅ |
| `§10.4` cross-generation `S10` digest chain removed | ✅ | ✅ | ✅ | ✅ | ✅ |
| Graph valid: edges 28, non-edges 3, predicates 29, codes 29, gate rows 21, `V` rows 21 | ✅ | — | ✅ | ✅ | ✅ |
| Predicate↔code bijection 29↔29, zero orphans, zero many-to-one | ✅ | — | ✅ | ✅ | ✅ |
| `P22`/`P23` byte-identical to revision 4 and non-recursive | ✅ | — | — | ✅ | ✅ |
| All twelve `§3.3` echoes re-count exactly | — | — | ✅ | ✅ | ✅ |
| `B1` / `§8.4` / `§8.5` / `§10.2` byte-identical; constant twice, same value | ✅ | ✅ | — | ✅ | ✅ |
| `A′` unchanged; `DR-1`…`DR-9` byte-identical | — | ✅ | — | ✅ | ✅ |
| Privacy `§12.1`–`§12.4`, `§12.6` byte-identical | — | ✅ | — | ✅ | ✅ |
| Requirements/CMS **bytes** unretained, **digests** retained | — | ✅ | — | ✅ | ✅ |
| All previously closed families (`MB-A…H`, `MB-1…13`, `P-MB-1…18`, `R-1…6`, `S-1`/`T-1`/`T-2`) | — | — | — | ✅ closed | ✅ |
| Touched-section set equals the claimed 11, nothing unclaimed | ✅ | ✅ | ✅ | ✅ | ✅ |

`CV2` defeated seven of its eight attacks outright (`launder a missing pre-image`; `lose the measurement
record`; `require the elided bytes`; `claim recomputability`; `break S9/S13 retention`; `bypass P12`;
`design-record exemption`). `CV4` returned `UNSATISFIABLE_PREDICATE_REMAINS = NONE`,
`ORPHAN_CODE = NONE`, `VALUE_SATISFYING_NEITHER_MODE = NONE`,
`PRODUCER_SELECTABLE_SECURITY = NONE`, `A_PRIME_UNCHANGED = YES`, and closed every prior family.

**The two named blockers are closed. The architecture is not falsified.** No lane returned
`GATE0_EVIDENCE_DAG_ARCHITECTURE_RECONSIDERATION_REQUIRED`, and no lane found the architecture itself
impossible — only narrow, textual, count-neutral residue.

---

## 4. Parent adjudication of the post-freeze findings

The parent re-adjudicated each blocker on the frozen text itself; no majority vote was taken.

### 4.1 `CV2-B1` / RB `B1-b` — `UNASSIGNED_SPECIAL_SLOTS` (−4/−6) — **CONFIRMED as a material blocker**

Facts, re-verified by the parent on the frozen text: `§8.3` declares `nSpecialSlots = 7`; `§8.2` requires
`identity.json` to record "the slot digests" unqualified, and `§8.3` row 8 makes that enumeration
`identity.json`'s authoritative field set; `§8.7` assigns a disposition to only **five** of the seven
slots (special slots −1/−3/−5/−7 to `INDEPENDENTLY_RE_VERIFIABLE_FROM_RETAINED_BYTES`, and −2 to
`RETAINED_SEAL_TIME_MEASUREMENT_ONLY`), and claims "the retained projection divides into exactly two
classes"; the frozen text contains **no** occurrence of "−4", "−6", "all-zero" or "denote no object". A
special-slot entry is a value recorded in `S9`; under the reading "all seven slot digests are recorded", two
recorded values satisfy **neither** mode — mode A has no referenced object to resolve, and mode B is refused
because the key is not one of the two members of `MEASUREMENT_ONLY_DIGEST_KEYS`. That is the exact
`UNSATISFIABLE_PREDICATE` shape of `FV2-B1` re-entering through two values the repair did not classify, and
it makes `TABLE-TIER1-GATE` row 16's expected result indeterminate.

**This was a known, deliberate scope call by the parent.** In-run lane `RB` reported it as `B1-b`; the
parent recorded it in the run ledger as **"NOT FOLDED IN (declined)"**, on the ground that the rewritten
mode-B clause was deliberately scoped to the closed two-member set rather than to the whole `§8.7` class row.
`CV2` is right that this leaves the partition non-total over the *declared* slot set. The correct repair is
narrow and count-neutral (RB §3.2(b)'s "Special-slot disposition, stated completely"), but it is a
**post-freeze material finding**, and the freeze is immutable.

### 4.2 `CV4-BLK-2` / `CV3-F1` — the stable-identifier claim in `§1.1` row 16 — **CONFIRMED as a material blocker**

Row 16 asserts "the §3.3 echo table's authority cells now cite the stable identifier" — a universal claim
about a table, in the very row the run exists to repair. The parent counted the twelve authority cells:

```
TABLE-NODES, TABLE-STAGES, TABLE-EDGES, TABLE-NONEDGES, TABLE-PREDICATES, TABLE-CODES,
TABLE-TIER1-GATE, TABLE-VERIFICATION-CHECKS                            8 cells cite a stable identifier
"§3.2", "the §4.2 sub-stage table", "distinct ranks in §4.3",
"row count of the table directory in §17"                              4 cells do NOT
```

`§3.3`'s preamble excuses only **two** rows as prose-set authorities — `Conditional nodes` (§3.2) and
`Rank groups` (§4.3). The `Sub-stages` cell ("the §4.2 sub-stage table") and the `Load-bearing
machine-readable tables` cell ("the table directory in §17") are therefore **unexcused**, and the universal
is **false for 4 of 12 cells**. This is the `FALSE_CLAIM` species — a false universal record-honesty
assertion inside `§1.1` row 16 — i.e. a partial re-entry of the `MB-C1` defect class in the `MB-C1` row
itself, introduced by this remediation's own wording. One material blocker suffices; this is one.

### 4.3 `CV4-BLK-1` — revision self-identity — **CONFIRMED as a record-identity finding; not independently material**

The frozen artifact's H1 still reads `REVISION 4` and `§1.1` still carries the revision-3/revision-4
disposition table, while the run, the ledger and the commit label it revision 5. The parent disagrees with
the lane's stronger reading: the clause the parent added states only that **the artifact** maintains no
changed-section list, which is **true** of the frozen bytes and does not assert anything about revision 4's
bytes. But the artifact presents itself under a revision label that no longer matches its content, so the
range's own change history has no revision-5 entry and the label is stale. Recorded as a **confirmed
record-identity finding** requiring either a self-identity update or explicit binding of the label to the
blob; it does not by itself change the verdict.

### 4.4 `CV4-BLK-3` / `CV3` observation — the `I-12`/`V-12`/`V-18` citation in `§9.5` — **CONFIRMED as a narrow false attribution**

`§9.5` states that a `retention_mode`-style artifact field "would violate `I-12`, `V-12` and `V-18`". The
operative prohibition is normative in the rewritten `P20`/`§9.5` itself, but the three named instruments do
not in fact catch such a field: `V-18`'s token list is closed and does not include it, and `V-12`/`I-12`
would be satisfied if the field were bound to `P20`. This is the `MB-H` defect pattern — a property asserted
with instruments that do not re-derive it. Narrow and textual; recorded, not independently verdict-driving.

### 4.5 Non-material residue recorded for a future turn (not repaired, spec frozen)

`CV3-F1b` (`TABLE-STAGES` is denotationally the nine-row stage table in `§4.1` but "the stage table and the
sub-stage table" in `§17`); `CV1-B` (`§5.2`'s `P20` sentence and row 16's mode-A parenthesis do not restate
`§9.5`'s arm-(d) Exemption for the `P17` design-record digest — pre-existing from revision 4; `P20` holds
via the Exemption, so not a blocker); residual "design-record consumption record" wording at lines
414/1127/1186; the narrowed wording of `§9.5`'s design-record Exemption; `V-17` not extended to the new
tree-object arm; row 21's `from B's tree alone` scope in a pre-existing revision-4 row; and the
`§5.2` "none is described as enforced" sentence against `P16`/`P25`/`P13`. **None of these was repaired**,
because the specification is immutable after the freeze commit and the governing rule forbids post-freeze
wording fixes.

---

## 5. What this turn achieved, stated exactly

* `MB-C1` **CLOSED**: the false exhaustive revision-4 changed-section list is **deleted**, not replaced; no
  enumeration of changed sections survives anywhere in the frozen text; the exact change history is Git
  history and is restated normatively nowhere.
* `FV2-B1` **CLOSED**: `P20`/`§9.5` now assigns every recorded evidence value to exactly one of two modes —
  `RETAINED_OBJECT` (pre-image resolves through the applicable `§9.4` retained-object arm) or
  `RETAINED_SEAL_TIME_MEASUREMENT_ONLY` (the measurement record resolves to the retained `S9`/`S13` evidence
  surface while the pre-image is explicitly and lawfully unretained). The measurement-only set is closed,
  exhaustive, verifier-derived, two members: `requirements_blob_sha256` (CodeDirectory special slot −2) and
  `cms_signature_blob_sha256`. An ordinary retained-object digest cannot escape pre-image resolution by
  labelling itself measurement-only (`P12` elision binding + proven-absent pre-image + mutual exclusivity).
  Requirements/CMS **bytes remain unretained**; their **digests remain retained** as seal-time measurements.
* `§10.4`/`P17` **SIMPLIFIED**: the cross-generation `S10` digest chain is removed; every generation records
  the design-record id, the resolved blob digest and its own provenance acknowledgement independently. The
  design record remains `DURABLY_RECORDED_DESIGN_DECISION` + `REPOSITORY_RESOLVABLE` and non-runtime-authority;
  `P17` remains a record-honesty predicate, not a security branch selector. No higher authority requires the
  removed chain.
* **Architecture `A′` unchanged. `B1` unchanged. Privacy unchanged. Counts unchanged. `main` unchanged.**

**But the revision is NOT certified.** The remediation repaired the two named blockers and, in doing so,
introduced one new false universal in the `MB-C1` row itself and left two same-instrument values
unclassified. Per the governing rule, a material finding after the freeze means **FAIL and STOP** — the
specification was not re-edited, and the turn ends `NOT_CERTIFIED`.

---

## 6. End state

```
SPEC_MODIFIED_AFTER_FREEZE   NO
DESIGN_RULING_MODIFIED       NO   (8259d48a… at the freeze commit)
C2_SPEC_CHANGED              NO   (f0d070f6…)
REV9_PLAN_CHANGED            NO   (f6b89017…)
CANONICAL_CONTRACTS_CHANGED  NO   (c0b665d7…)
RUNTIME_CODE_CHANGED         NO   (spec + run evidence only)
CANONICAL_MAIN_CHANGED       NO   (local == origin/main == e551bec3…)
LIVE_PROBE_EXECUTED          NO
NETWORK_PROVIDER_ACTIVITY    NO
MODEL_DOWNLOAD               NO
DEPENDENCY_INSTALL           NO
PROTECTED_MEDIA_TOUCHED      NO
WRITING_PLANS_INVOKED        NO
IMPLEMENTATION_AUTHORIZED    NO
LIVE_PROBE_AUTHORIZED        NO
```
