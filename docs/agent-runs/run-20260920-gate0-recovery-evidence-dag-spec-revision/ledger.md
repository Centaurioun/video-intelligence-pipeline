# Run Ledger — `run-20260920-gate0-recovery-evidence-dag-spec-revision`

**Main-agent-owned record.** Run identity, owner-ruling provenance, lane registry, handoff verification,
dispositions, the `P-MB-1`…`P-MB-18` closure table, the deterministic static-check evidence, the frozen
candidate identity, the certifier registry, and end-of-turn synchronization. Lane detail lives in `lanes/`
and is referenced, never reproduced.

**Task:** one controlled formal-spec revision of the Gate-0 Recovery Evidence-DAG design to architecture A′,
plus independent final review of the revised text.
**Main agent:** Gate-0 coordinator, DeepSeek Harness, `deepseek-official` / `deepseek-flash` / reasoning
`high` (verified from `~/.dsh/settings.yaml` → `agent-default-model`).
**Deliverable:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` — **REVISION 2**.
**No implementation, no plan, no probe, no network, no Gate promotion was performed.**

---

## 1. Start-of-turn synchronization (frozen base)

| Item | Observed |
|---|---|
| repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| branch | `controller/gate0/portfolio-v1` |
| local `HEAD` | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` |
| `origin/controller/gate0/portfolio-v1` | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` |
| local `main` / `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` / same |
| `git fetch --prune origin` | exit 0 |
| **start disposition** | `SYNCED` — `FROZEN_BASE_SHA = edfbd67dac384d417c460a1dc53fd714dc9c9b5f` |
| pre-existing untracked state (preserved, never added, never deleted) | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` |
| pre-existing tracked dirty state | none |

No child was spawned before this base SHA was recorded.

---

## 2. Owner-ruling provenance — the durable home (LANE-D finding F-2)

`MEASURED` at this base: `grep -rn GENERATION_SCOPED_ONLY .` returns **0 hits**, and
`docs/gates/gate0/COORDINATOR_STATE.md` still records `OD-1`…`OD-9` as **undecided**. This turn is
forbidden to modify `COORDINATOR_STATE.md`. The design rulings applied by revision 2 are therefore recorded
**here**, as the durable tracked home, and the specification cites this ledger rather than an untracked
instruction:

| Ruling | Content as applied by revision 2 |
|---|---|
| **OD-1** | SELECT **(a)**. Historical baseline condition **B1 remains active**; the governing baseline object is the verifier-derived codesign entitlement extraction from the signed build output. Generation-local reproducibility does **not** replace B1. |
| **OD-4** | The B1 byte object is the verifier-derived entitlement extraction, with the derivation and retention semantics fixed in revision 2 §7.5. |
| **OD-6** | Generation B **must not** execute before required Tier-1 machine enforcement exists and verifies. There is **no** procedural Tier-0 Generation-B execution path. |
| **OD-8** | Design-scope **YES** for the required verifier/allowlist strengthening, including the production host surface required to make verifier-derived bundle evidence real. **No implementation is authorized.** |
| **OD-9** | **YES**, but only for the governed privacy-reduced build-output evidence projection defined by A′. Tracking the naive complete signed `.app` bundle is **not** authorized. |
| **OD-C1** | Track only the governing minimal projection. No human-readable certificate CN, email address, personal name, or raw host discovery in new tracked evidence. Generation A remains historical failure and is never laundered. |
| **`OPEN-B2`** | **RESOLVED for this design as `GENERATION_SCOPED_ONLY`.** `STANDING` rulings are not admissible. |

**Honest limitation recorded.** These rulings are design rulings, not implementation authorization, and
their only repository home is this ledger. If a later turn records them in the governing state surface, the
specification's §2.3 must be updated by reference. Until then, any reader must treat the specification's
§2.3 as citing **this ledger**.

---

## 3. Lane registry (draft wave — five REVIEW_ONLY analysis lanes)

One frozen base SHA for the whole wave. All five lanes were dispatched **before** the parent edited the
spec. Effective model/reasoning was verified by the parent from each lane's own DSH session descriptor
(`~/.dsh/session/…/session.v3.jsonl.zstd`): all five report `agentProvider=deepseek-official`,
`agentModel=deepseek-flash`, `agentReasoningEffort=high`.

| Lane | Scope | Memo | Verdict |
|---|---|---|---|
| `LANE-A` | graph / ordinal / topology / commits | `lanes/LANE-A-graph-ordinal-topology.md` | `LANE_A_COMPLETE` |
| `LANE-B` | owner-ruling / default / B1 / allowlist | `lanes/LANE-B-owner-ruling-default-b1-allowlist.md` | `LANE_B_COMPLETE` |
| `LANE-C` | build-output seal / `S8` / `P9` / CDHash / privacy projection | `lanes/LANE-C-build-output-seal-s8-privacy-projection.md` | `LANE_C_COMPLETE` |
| `LANE-D` | failure vocabulary / `N8` / verification instruments / target safety | `lanes/LANE-D-failure-vocabulary-n8-verification-target-safety.md` | `LANE_D_COMPLETE` |
| `LANE-E` | completeness / `P-MB-1…18` / privacy / record honesty | `lanes/LANE-E-completeness-pmb-closure-privacy-record-honesty.md` | `LANE_E_COMPLETE` |

**Process deviation, recorded.** Lanes A, B, C, D and E each independently detected that the shared
worktree spec was rewritten while they ran (`33278b3b` 774 → `08fdcf80` 1159 → `3b591855` 1019 → `767c9763`
1006). Their analyses were anchored to the frozen `HEAD` blob `33278b3b…`; their **findings about the target
model** remain valid, and the parent adjudicated each against the final text. This is precisely why §7 below
freezes the candidate **before** the certifier wave. Lane isolation in this wave was by **exclusive memo
path** (non-overlapping write sets) rather than by per-lane git worktree, because this turn's write boundary
permits only the spec, this ledger, and lane/certifier memos; no lane held any candidate write surface.

---

## 4. Lane-finding dispositions

All lane findings were adjudicated by the parent and either **INTEGRATED** or **PARKED**. No lane memo was
rejected wholesale. Repository evidence won over every prior claim, and in two cases over a lane's own
recommendation.

| Finding | Source | Disposition | Where it landed |
|---|---|---|---|
| A′-rank model verified: 0 rank violations, 10 groups minimal, 0 new nodes | LANE-A | **INTEGRATED** | §4.3, §4.4 (38 rows, all `CONSUMER_RANK > CONSUMED_RANK`) |
| F-1 `S3⊥S1` must be closed by a closed-vocabulary token and a no-`S1`-content rule | LANE-A | **INTEGRATED** | §3.1 `S3` row; §4.5 row 2 |
| F-2 `S3⊥S6`; echo bounded to `S5`; `S11⟸S6` decided | LANE-A | **INTEGRATED** (decided as: `S3` and `S11` do **not** depend on `S6`; only `S12` does) | §4.5 row 6 |
| F-3 post-build digests must not sit in pre-build `S4` (backward edge `S4⟸S9`) | LANE-A, LANE-C | **INTEGRATED** | §3.1 `S4` row; §6.2 `P14`; §11.4; §7.3 row 8 |
| F-4 per-hop additivity (`S7..S9`, `S9..S13`, `S7..S13`) | LANE-A | **INTEGRATED** | §5 `I-3`; §6.2 `P24`; §8.6; `V-15`; `N8` row 21 |
| F-5 `P-MB-5`: two homeless commit identities ⇒ reference-class tagging + arm (c) mandatory | LANE-A | **INTEGRATED** | §8.4 (four classes, arm (c)); §8.5 (commit identities exempt from path resolution); `P22` |
| F-7 always-present is **12**, not 13 | LANE-A | **INTEGRATED** | §3.2 |
| F-8 package membership of `S8`/`S10`/`S11`/`S12` must be declared | LANE-A | **INTEGRATED** | §8.6 |
| F-15 `N2` intra-stage order must be modelled | LANE-A | **INTEGRATED** (no new sub-stages; `I-7` strengthened to cover intra-stage rank order) | §4.2, §5 `I-7` |
| F-6 commit SHA is not a pure content digest ⇒ record tree SHA + blob ids | LANE-A | **INTEGRATED** | §5 `I-3`; §7.5 |
| F-12 `S10` excluding `S13`'s SHA is vacuous at `N6c` | LANE-A | **INTEGRATED** | §8.3 (enforced structurally by the field list) |
| R-0 generation identity must be verifier-derived (closes the `MC-3` E-i channel) | LANE-B | **INTEGRATED** | §6.2 `P6`; §9.3; `N8` row 7 |
| Incomplete `PROHIBITED_ENTITLEMENT_KEYS` (2 of 4 C² keys) | LANE-B | **INTEGRATED** — verified by the parent against `macos_stage_b_verdict.py` | §9.6 (four keys) |
| `decision_time` and `superseded_by` unconsumed (`I-12`) | LANE-B | **INTEGRATED** | §6.2 `P1`; §9.2 |
| No rule for incomparable first appearances | LANE-B | **INTEGRATED** | §9.3 rule 2 |
| Ambiguity has no `resolution_state` value | LANE-B | **INTEGRATED** | §9.3 rule 8; §9.4 table |
| §9.5's "anchor invalidated" premise is false | LANE-B | **INTEGRATED** (packaging eligibility lapses; `S7`'s tree is immutable) | §6.2 `P4`; §9.5 |
| F-1 team identifier **is** inside the retained `CodeDirectory` ⇒ "not retained" is false | LANE-C | **INTEGRATED** — parent re-measured independently (`teamOffset` value byte-equal to `codesign`'s `TeamIdentifier`) | §11.4; `P16` scan domain; §15.3 |
| F-2 DR/CMS digests are post-build | LANE-C | **INTEGRATED** | §3.1 `S4`; §11.4 |
| F-3 `EMBEDDED_ENTITLEMENT_PAYLOAD` is 803 B, not 811 B | LANE-C | **INTEGRATED** — parent re-measured | §7.3 row 6; §7.5 |
| F-4 "B1 re-derivable from `B`'s tree alone" overclaims; `S8` lives in `S13` | LANE-C | **INTEGRATED** | §7.4 two-class table; §7.5 |
| F-6 `identity.json` excluded from the 264,342 total | LANE-C | **INTEGRATED** — both totals stated with their provenance | §7.3 |
| F-8 bundle/team id are re-readable from the retained `CodeDirectory` ⇒ Class I | LANE-C | **INTEGRATED** | §7.4 Class I |
| F-9 sealed payload byte-identical to the standalone rendered file closes the splice | LANE-C | **INTEGRATED** | §7.5 |
| Target safety: option **(A)** is not implementable ⇒ recommend **(B)** | LANE-D | **INTEGRATED** — parent verified `derive_target_safety_state`'s signature and the temporal impossibility; **option (A) was abandoned** | §6.2 note; §12.1 removals; §13.4; counts 27→26 predicates, 34→33 codes, 18→23 gate rows |
| 5+ Tier-1 predicates unguarded by the `N8` table | LANE-D | **INTEGRATED** | §13.2 rebuilt to 23 rows with explicit predicate coverage; `P26` gate-coverage clause; `V-22` |
| 6 false `MACHINE_AVAILABLE_NOW` labels | LANE-D | **INTEGRATED** — `MACHINE_AVAILABLE_NOW` redefined to require an existing subject instance, and the class now has **no members** | §6.1, §6.2 note, `V-22` |
| `FUTURE_TIER1` is an undefined fifth tier label | LANE-D | **INTEGRATED** | §14 preamble and all rows use only the four §6.1 labels |
| `V-21` can pass while falsified; `V-25` not objectively executable | LANE-D | **INTEGRATED** | `V-20` (new-evidence scan domain + disclosed residual), `V-22`/`V-23` made mechanical |
| Owner rulings are not repository-recorded | LANE-D | **INTEGRATED** | §2 of this ledger; spec §2.3 |
| Privacy rule set, per-field disposition, record-honesty list | LANE-E | **INTEGRATED** | §11; §14; §15 |
| `V-26` "complement empty or reported" escape | LANE-E | **INTEGRATED** | `V-24` two-way set difference, no escape |
| `§11.2` replaced the eight named `roots.*` keys with a self-referential phrase | LANE-E | **INTEGRATED** | §11.2 names all eight keys, the two dependency lists and the write root |
| `§11.4` "exactly one governed check (`P15`)" contradicted its own table | LANE-E | **INTEGRATED** | §11.4 rewritten; consumers named per field |
| `§15.2` points at a ledger that did not exist | LANE-E | **INTEGRATED** | this ledger, and §15.2 |
| Correct the three false records in the historical spec-run ledger **by a superseding row**, never by editing history | LANE-E | **INTEGRATED** | §9 below |
| `P-MB-16` reclassified `STRUCTURALLY_ELIMINATED_BY_A_PRIME`; `P-MB-5` load-bearing | LANE-E | **INTEGRATED** | §5 closure table |
| LANE-E "team identifier NOT retained" | LANE-E | **PARKED** — superseded by LANE-C's measurement and the parent's re-measurement: the identifier is structurally inside the retained `CodeDirectory` | §11.4 states the true, narrower rule |

---

## 5. `P-MB-1`…`P-MB-18` closure table

`STATUS ∈ {CLOSED_BY_REVISION, STRUCTURALLY_ELIMINATED_BY_A_PRIME, SUPERSEDED_WITH_REVIEWER_AGREEMENT,
NOT_CLOSED}`. `INDEPENDENT REVIEW RESULT` is filled from the certifier wave (CR1–CR4). The instrument is
`V-24`'s **two-way** set difference: `F_source \ D = ∅` **and** `D \ F_source = ∅`, where `F_source` is the
union of the source comment lists of the revision-1 closeout, `FR1`–`FR4`, the architecture review,
`LANE-F`, and this run's lane memos, and `D` is the first column below. There is no "or reported" escape: a
non-empty difference blocks the ledger's disposition.

| P-MB ID | ROOT CAUSE | REVISION CHANGE | STATUS | INDEPENDENT REVIEW RESULT |
|---|---|---|---|---|
| `P-MB-1` | `I-1` unsatisfiable: `S2` rendered from `S1` and consumed `S3`'s value while all three shared rank 2 | Ranks rebuilt (§4.3–§4.4); `S2` rank 2 with both dependencies at rank 1; `S2` no longer depends on `S3` because `S1` carries the effective write root | `SUPERSEDED_WITH_REVIEWER_AGREEMENT` (rank table superseded by the adjudicated A′ order) | PENDING |
| `P-MB-2` | Second same-rank edge `S6 → S5` via `supersedes` | `S5` rank 0, `S6` rank 1; edge row 3 | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-3` | `V-4` not mechanically evaluable (28 of 41 cells named ordinal-less things) and blind to the edges that mattered | `V-4` replaced by `V-5`/`V-6` bound to the explicit edge table §4.4, which **is** the sole graph of record | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-4` | `→` used in two opposite senses | Notation law §4.3: `⟸` dependency, `≺` execution order, `→` forbidden; all normative uses removed | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-5` | `S7`'s commit SHA had no resolvable home; `P11`/§7.4 had no commit-object arm | §8.4 adds four reference classes and arm (c); §8.5 exempts commit identities from path resolution; `P22`; `S7`'s consumer cell names `S10`. **Load-bearing for A′** — the seal adds a second identity of the same class | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-6` | No candidate-identity/dedup rule and no precedence; "exactly one admissible candidate" unsatisfiable | §9.3 candidate identity = `policy_decision_id`; canonical introducing commit; unchanged descendants are not new candidates; divergent or incomparable introductions fail closed; exactly-one-admissible precedence | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-7` | The "no valid ruling" default had no representable lifecycle; `S5` unconditionally present | §9.4 makes the default representable; `S5` nullable, always-present 12; `resolution_state` table; `N1` continues; a producer field can never disable B1 | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-8` | `STANDING` simultaneously admitted and forbidden | `STANDING` and `scope` removed from every vocabulary, predicate and field | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-9` | Zero candidates owned two codes; two codes dead | `OWNER_RULING_ABSENT` = zero, `OWNER_RULING_AMBIGUOUS` = more than one; `NOT_PRIOR` and `SCOPE_MISMATCH` removed with written reachability arguments; `OWNER_RULING_INAPPLICABLE` added | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-10` | `P16`'s permitted entitlement-key constant never declared | §9.6 declares `PERMITTED_ENTITLEMENT_KEYS` (3 keys, unchanged renderer + C² §28) and `PROHIBITED_ENTITLEMENT_KEYS` (4 keys, C² §7.1 items 3–4 + `verdict.py`), with an explicit prohibition on deriving the set from the bundle | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-11` | Owner-authored `baseline_value` nominally consumed by `P8`, which compared a literal constant | `baseline_value` **deleted**; §9.7 makes the constant normative authority; no field can parameterize B1 | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-12` | `MACHINE`/`MACHINE (Tier-1)` dishonest; `P7` used an undefined third label; `V-11` unsatisfiable | §6.1 defines exactly four labels; `MACHINE_AVAILABLE_NOW` tightened to require an existing subject instance (`MEMBERS = ∅` at this base); no undefined label; `V-10`/`V-11` closure now holds both ways (26/26 predicates, 33/33 codes) | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-13` | `N8`/§12.2 incomplete and direction-blind; `P10`/`P18` had no row; target safety had no producer | §13.2 rebuilt as **23 rows** covering every predicate, with a machine check and expected result each; no `OPEN-B2` row; evaluator and recording artifact named; `P26` gate-coverage clause; target safety deferred with a re-entry trigger (§13.4) | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-14` | `P9` could not bind `S8`/`S9` to the artifact `N4` produced; no identity-bearing home; `S9`'s clause self-referential | **STRUCTURALLY ELIMINATED by A′**: `N4a` writes into a verifier-constructed `O_EXCL` destination; `N4b` seals commit `B`; `S9` **is** the seal and is the one measurement subject; `P10`/`P11` bind it; §9.7's overclaim removed | `STRUCTURALLY_ELIMINATED_BY_A_PRIME` | PENDING |
| `P-MB-15` | §10.3 forbade raw-discovery digests in any tracked artifact, then permitted the tracked ledger to record one | §11.3 puts the tracked ledger **inside** the prohibition; a diagnostic hash stays local and untracked; `V-19` | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-16` | §10.4 retained the designated-requirement **form** (which can embed the leaf CN) and the team identifier, while the same subsection forbade them | **STRUCTURALLY ELIMINATED**: the form is replaced by its CodeDirectory slot digest, retained in the seal and never in `S4`; no human-readable CN, email, personal name, DR expression or certificate-subject digest is retained; the team identifier is honestly scoped as structurally present in the un-elidable `CodeDirectory` and not retained as a declared field (§11.4) | `STRUCTURALLY_ELIMINATED_BY_A_PRIME` | PENDING |
| `P-MB-17` | Residual `I-10`/`V-10` violations; `P17` uncoded; `S6` home unspecified; producer-chosen generation identity an election channel | `decision_time`/`supersedes`/`superseded_by` given real consumers (`P1`); the applicability/authority condition coded as `OWNER_RULING_INAPPLICABLE`; `S6` home and single-consumer rule fixed; the generation identity is now **verifier-derived** (`P6`); retention home/policy consumed by `P23`/`P22` arm (c) | `CLOSED_BY_REVISION` | PENDING |
| `P-MB-18` | Verification-instrument and record-honesty overclaims (`V-12` had no instrument; `V-14`–`V-16` were behavioural; §2.2 mis-assigned sub-stages to `N8`) | §14 rebuilt as 28 checks, each with a method, an expected result and one of four classes; `V-20` requires a real instrument or discloses the residual; `V-22`/`V-23` are mechanical; `V-24` is a two-way set difference; no check claims an executed runtime result | `CLOSED_BY_REVISION` | PENDING |

**Partition: `CLOSED_BY_REVISION` 15 · `SUPERSEDED_WITH_REVIEWER_AGREEMENT` 1 · `STRUCTURALLY_ELIMINATED_BY_A_PRIME` 2 · `NOT_CLOSED` 0 · total 18.** No group is closed by omission.

---

## 6. Deterministic static-check evidence (all run by the parent, read-only)

| Check | Command shape | Observed | Expected | Verdict |
|---|---|---|---|---|
| node rows | row-count §3.1 | 14 | 14 | PASS |
| stage rows | row-count §4.1 | 9 | 9 | PASS |
| sub-stage rows | row-count §4.2 | 5 | 5 | PASS |
| edge rows | row-count §4.4 | 38 | 38 | PASS |
| non-edge rows | row-count §4.5 | 7 | 7 | PASS |
| predicate rows | row-count §6.2 | 26 | 26 | PASS |
| failure-code rows | row-count §12.1 **by row** (one code contains digits) | 33 | 33 | PASS |
| verification-check rows | row-count §14 | 28 | 28 | PASS |
| invariant count | §5 | 12 | 12 | PASS |
| `N8` rows | row-count §13.2 | 23 | 23 | PASS |
| **edge rank validation** | `CONSUMER_RANK > CONSUMED_RANK` for every §4.4 row | 0 violations | 0 | PASS |
| self/future edges | `CONSUMER == CONSUMED` or `rank ≤` | 0 | 0 | PASS |
| predicate-to-code closure | every code token named by a predicate exists in §12.1 | 0 gaps | 0 | PASS |
| code-to-predicate closure | every §12.1 code is named by a predicate | 0 orphans | 0 | PASS |
| placeholder scan | `TBD|TODO|FIXME|XXX` | 1 hit, `V-25`'s own method text | none unfilled | PASS |
| undefined tier label | `FUTURE_TIER1`, `MACHINE (Tier-1 …)` | 0 | 0 | PASS |
| forbidden arrow | `→` in normative use | 2 hits, both the ban statements | 0 normative | PASS |
| authority blobs | `git hash-object` the four immutable authorities | match §1 | match | PASS |
| **line budget** | `wc -l` | see §7 | 600–900 target | **EXCEPTION RECORDED** (§7) |

### 6.1 Line-budget exception (written justification, as the inherited rule requires)

The frozen revision-2 candidate is **1099 lines**, above the 600–900 target. The exception is recorded here
as required. The cause is structural, not narrative: the load-bearing content is six machine-readable
tables — the 38-row edge table, the 7-row non-edge table, the 26 predicates, the 33 codes, the 23-row `N8`
gate and the 28 verification checks — and those tables **are** the closure surface demanded by `P-MB-1`,
`P-MB-2`, `P-MB-3`, `P-MB-9`, `P-MB-10`, `P-MB-12`, `P-MB-13`, `P-MB-17` and `P-MB-18`. Compressing them to
prose is the exact defect `P-MB-3` identified. All prose was reduced to the minimum that keeps each table
interpretable, 187 lines are blank separators, and `RC-E` is addressed by **not** embedding the 227-row
matrix, the certification transcripts, the owner-decision texts or any repeated evidence narrative. The
certifier wave is explicitly asked to adjudicate whether this exception is material.

---

## 7. Frozen candidate identity

| Item | Value |
|---|---|
| `REVISED_SPEC_PATH` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `REVISED_SPEC_LINES` | 1099 |
| `REVISED_SPEC_BLOB` | `1c0bc3e95ceee06935f35fae407ea01389ca9550` |
| `REVISED_SPEC_SHA256` | `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` |
| freeze mechanism | committed on `controller/gate0/portfolio-v1` together with this ledger and the five lane memos, **before** the certifier wave was spawned |
| freeze commit | recorded in §10 |

The certifier wave ran from **this** commit and blob only. The worktree spec was not edited after the freeze.

---

## 8. Certifier registry (final-review wave — four fresh REVIEW_ONLY lanes)

| Lane | Scope | Memo | Verdict |
|---|---|---|---|
| `CR1` | graph / chronology / commit topology | `lanes/CR1-graph-chronology-commit-topology.md` | PENDING |
| `CR2` | authority / ruling / B1 / allowlist | `lanes/CR2-authority-ruling-b1-allowlist.md` | PENDING |
| `CR3` | security / `S9` seal / `P9` / `S8` / Tier-1 gate | `lanes/CR3-security-seal-s8-tier1.md` | PENDING |
| `CR4` | privacy / failure vocabulary / completeness / record honesty | `lanes/CR4-privacy-vocabulary-completeness.md` | PENDING |

No remediation is permitted after this certification wave in this turn. If any material blocker exists, the
disposition is `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_NOT_READY` and the turn stops.

---

## 9. Superseding corrections to the historical spec-run ledger

`MEASURED`: `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec/ledger.md` §7.2 records three
`PASS` results that the revision-1 final review falsified — the `V-4` ordinal check, the privacy-field scan
and the raw-discovery scan. That ledger is **historical evidence and is not edited**. The false records are
corrected **by this superseding row**:

| Historical record | Superseded by |
|---|---|
| `V-4` "zero violations" `PASS` for the 774-line revision 1 | **FALSE.** `V-4`'s own `S3` consumer cell contradicted its ordinal assignment (`P-MB-1`/`P-MB-3`). Revision 2 replaces `V-4` with `V-5`/`V-6` bound to the explicit edge table. |
| privacy-field scan `PASS` | **NOT ESTABLISHED** for the class that matters: the implemented scan matches credential shapes only and has no email/personal-name pattern. Revision 2 states this as a forward-compliance obligation and discloses the historical occurrences (`V-20`, §15.3). |
| raw-discovery scan `PASS` | **INCOMPLETE**: revision 1's own §10.3 permitted the tracked ledger to record a raw-discovery hash (`P-MB-15`). Revision 2 puts the ledger inside the prohibition. |

---

## 10. End-of-turn synchronization

Recorded after the freeze commit and the certifier wave settle. See the final report for
`END_SYNC_STATUS`.
