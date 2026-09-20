# Run Ledger — `run-20260920-gate0-recovery-evidence-dag-spec-revision`

**Main-agent-owned record.** Run identity, owner-ruling provenance, lane registry, handoff verification,
dispositions, the `P-MB-1`…`P-MB-18` closure table, deterministic static-check evidence, the frozen
candidate identity, the certifier registry and results, the material-blocker register, parent independent
verification, and end-of-turn synchronization. Lane detail lives in `lanes/` and is referenced, never
reproduced.

**Task:** one controlled formal-spec revision of the Gate-0 Recovery Evidence-DAG design to architecture A′,
plus independent final review of the revised text.
**Main agent:** Gate-0 coordinator, DeepSeek Harness, `deepseek-official` / `deepseek-flash` / reasoning
`high` (verified from `~/.dsh/settings.yaml` → `agent-default-model`).
**Deliverable:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` — **REVISION 2**,
frozen at commit `01d479440fa303bfd9e663d732f36b369c65f00c`.
**Terminal disposition: `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_NOT_READY`.**

**No implementation, no plan, no probe, no network, no Gate promotion was performed. No remediation was
performed after the certification wave. The architecture was not found impossible, so
`ARCHITECTURE_RECONSIDERATION_REQUIRED` does not apply.**

---

## 1. Start-of-turn synchronization (frozen base)

| Item | Observed |
|---|---|
| repository root | the Gate-0 controller worktree `video-intelligence-pipeline-gate0` (absolute local path deliberately not transcribed; see `MB-13`) |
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

## 2. Owner-ruling provenance — the durable home (and its recorded limitation)

`MEASURED` at this base: `grep -rn GENERATION_SCOPED_ONLY .` returns **0 tracked hits** at
`edfbd67dac384d417c460a1dc53fd714dc9c9b5f`, and `docs/gates/gate0/COORDINATOR_STATE.md` still records
`OD-1`…`OD-9` as **undecided**. This turn is forbidden to modify `COORDINATOR_STATE.md`. The design rulings
applied by revision 2 are therefore recorded **here**, as the durable tracked home, and the specification
cites this ledger rather than an untracked instruction:

| Ruling | Content as applied by revision 2 |
|---|---|
| **OD-1** | SELECT **(a)**. Historical baseline condition **B1 remains active**; the governing baseline object is the verifier-derived codesign entitlement extraction from the signed build output. Generation-local reproducibility does **not** replace B1. |
| **OD-4** | The B1 byte object is the verifier-derived entitlement extraction, with the derivation and retention semantics fixed in revision 2 §7.5. |
| **OD-6** | Generation B **must not** execute before required Tier-1 machine enforcement exists and verifies. There is **no** procedural Tier-0 Generation-B execution path. |
| **OD-8** | Design-scope **YES** for the required verifier/allowlist strengthening, including the production host surface required to make verifier-derived bundle evidence real. **No implementation is authorized.** |
| **OD-9** | **YES**, but only for the governed privacy-reduced build-output evidence projection defined by A′. Tracking the naive complete signed `.app` bundle is **not** authorized. |
| **OD-C1** | Track only the governing minimal projection. No human-readable certificate CN, email address, personal name, or raw host discovery in new tracked evidence. Generation A remains historical failure and is never laundered. |
| **`OPEN-B2`** | **RESOLVED for this design as `GENERATION_SCOPED_ONLY`.** `STANDING` rulings are not admissible. |

**Recorded limitation — adjudicated as MATERIAL by the CR3 and CR4 certifiers, and as
acceptable-with-residual by CR1 and CR2.** This ledger is a *producer-owned prose section*, which
revision 2's own §9.1 lists among the **rejected** ruling homes; it carries no `policy_decision_id` and no
digest, and the governing authority path `docs/gates/gate0/rulings/` does not exist. Therefore **no
authorization may be derived from these rulings**, and no generation may consume them, until they land in
the formal state surface or at the §9.1 authority path. The specification discloses this in §2.3 and makes
the governed ruling path a Tier-1 prerequisite. The underlying direct owner instruction for this turn is
`NOT_OBSERVED` from the repository itself.

---

## 3. Lane registry (draft wave — five REVIEW_ONLY analysis lanes)

One frozen base SHA for the whole wave. All five lanes were dispatched **before** the parent edited the
spec. Effective model/reasoning was verified by the parent from each lane's own DSH session descriptor:
all five report `agentProvider=deepseek-official`, `agentModel=deepseek-flash`, `agentReasoningEffort=high`.

| Lane | Session | Scope | Memo | Verdict | Disposition |
|---|---|---|---|---|---|
| `LANE-A` | `d1799b54-…` | graph / ordinal / topology / commits | `lanes/LANE-A-graph-ordinal-topology.md` | `LANE_A_COMPLETE` | `INTEGRATED` (findings adjudicated) |
| `LANE-B` | `d2e0a2f2-…` | owner-ruling / default / B1 / allowlist | `lanes/LANE-B-owner-ruling-default-b1-allowlist.md` | `LANE_B_COMPLETE` | `INTEGRATED` |
| `LANE-C` | `59321876-…` | build-output seal / `S8` / `P9` / CDHash / privacy projection | `lanes/LANE-C-build-output-seal-s8-privacy-projection.md` | `LANE_C_COMPLETE` | `INTEGRATED` |
| `LANE-D` | `3f291945-…` | failure vocabulary / `N8` / verification / target safety | `lanes/LANE-D-failure-vocabulary-n8-verification-target-safety.md` | `LANE_D_COMPLETE` | `INTEGRATED` |
| `LANE-E` | `56ccb58f-…` | completeness / `P-MB-1…18` / privacy / record honesty | `lanes/LANE-E-completeness-pmb-closure-privacy-record-honesty.md` | `LANE_E_COMPLETE` | `INTEGRATED`, one finding `PARKED` |

**Draft-wave closure.** All five lanes settled before the freeze commit; per `AGENTS.md` rules 27 and 42
they are recorded as **closed / completed-inactive** (no further turn will be sent; their worktrees were
never created because this turn's write boundary permitted only the spec, this ledger and the memo
directory, and memos are preserved at
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/lanes/`).

**Process deviation, recorded.** Lanes A, B, C, D and E each independently detected that the shared
worktree spec was rewritten while they ran (`33278b3b` 774 → `08fdcf80` 1159 → `3b591855` 1019 →
`767c9763` 1006). Their analyses were anchored to the frozen revision-1 `HEAD` blob; their **findings about
the target model** remained valid and the parent adjudicated each against the final text. This is why §7
froze the candidate **before** the certifier wave. Lane isolation in this wave was by **exclusive memo
path** rather than by per-lane git worktree, because no lane held a candidate write surface.

---

## 4. Lane-finding dispositions

| Finding | Source | Disposition | Where it landed |
|---|---|---|---|
| A′-rank model verified: 0 rank violations, 10 groups minimal, 0 new nodes | LANE-A | `INTEGRATED` | §4.3, §4.4 (38 rows, all `CONSUMER_RANK > CONSUMED_RANK`) |
| F-1 `S3⊥S1` closed by a closed-vocabulary token and a no-`S1`-content rule | LANE-A | `INTEGRATED` | §3.1 `S3`; §4.5 row 2 |
| F-2 `S3⊥S6`; echo bounded to `S5`; `S11⟸S6` decided (`S11` does **not** depend on `S6`) | LANE-A | `INTEGRATED` | §4.5 row 6 |
| F-3 post-build digests must not sit in pre-build `S4` | LANE-A, LANE-C | `INTEGRATED` | §3.1 `S4`; §6.2 `P14`; §11.4; §7.3 row 8 |
| F-4 per-hop additivity (`S7..S9`, `S9..S13`, `S7..S13`) | LANE-A | `INTEGRATED` | §5 `I-3`; `P24`; §8.6; `V-15`; `N8` row 21 |
| F-5 `P-MB-5`: two homeless commit identities ⇒ reference-class tagging + arm (c) | LANE-A | `INTEGRATED` | §8.4; §8.5; `P22` |
| F-7 always-present is **12** | LANE-A | `INTEGRATED` | §3.2 |
| F-8 package membership of `S8`/`S10`/`S11`/`S12` declared | LANE-A | `INTEGRATED` | §8.6 |
| F-15 `N2` intra-stage order modelled | LANE-A | `INTEGRATED` (`I-7` covers intra-stage rank order) | §4.2, §5 `I-7` |
| F-6 commit SHA is not a pure content digest | LANE-A | `INTEGRATED` | §5 `I-3`; §7.5 — **but see MB-5, where the realizable home is still absent** |
| F-12 `S10` excluding `S13`'s SHA is vacuous at `N6c` | LANE-A | `INTEGRATED` | §8.3 |
| R-0 generation identity must be verifier-derived | LANE-B | `INTEGRATED` | §6.2 `P6`; §9.3; `N8` row 7 — **but see MB-4, the applicability channel survives** |
| Incomplete `PROHIBITED_ENTITLEMENT_KEYS` | LANE-B | `INTEGRATED` — parent verified against `macos_stage_b_verdict.py` | §9.6 (four keys) |
| `decision_time` / `superseded_by` unconsumed | LANE-B | `INTEGRATED` | §6.2 `P1`; §9.2 |
| Incomparable first appearances | LANE-B | `INTEGRATED` | §9.3 rule 2 |
| Ambiguity has no `resolution_state` value | LANE-B | `INTEGRATED` | §9.3 rule 8; §9.4 table |
| §9.5's "anchor invalidated" premise false | LANE-B | `INTEGRATED` | §6.2 `P4`; §9.5 |
| Team identifier is inside the retained `CodeDirectory` | LANE-C | `INTEGRATED` — parent re-measured | §11.4; `P16` — **but §7.6 was not reconciled: MB-1** |
| DR/CMS digests are post-build | LANE-C | `INTEGRATED` | §3.1 `S4`; §11.4 |
| `EMBEDDED_ENTITLEMENT_PAYLOAD` is 803 B | LANE-C | `INTEGRATED` — parent re-measured | §7.3 row 6; §7.5 |
| "B1 re-derivable from `B`'s tree alone" overclaims | LANE-C | `INTEGRATED` | §7.4 — **but the `NON_LOAD_BEARING` classification is itself wrong: MB-6** |
| `identity.json` excluded from the 264,342 total | LANE-C | `INTEGRATED` | §7.3 — **but the tree-SHA home is unrealizable: MB-5** |
| Bundle/team id re-readable from the retained `CodeDirectory` ⇒ Class I | LANE-C | `INTEGRATED` | §7.4 Class I |
| Sealed payload byte-identical to the standalone render closes the splice | LANE-C | `INTEGRATED` | §7.5 |
| Target safety option (A) impossible ⇒ recommend (B) | LANE-D | `INTEGRATED` — parent verified the signature and the temporal impossibility; **option (A) abandoned** | §6.2 note; §12.1 removals; §13.4; counts 27→26 predicates, 34→33 codes |
| Tier-1 predicates unguarded by `N8` | LANE-D | `INTEGRATED` | §13.2 rebuilt to 23 rows; `P26`; `V-22` |
| False `MACHINE_AVAILABLE_NOW` labels | LANE-D | `INTEGRATED` | §6.1/§6.2 (class has no members); `V-22` |
| `FUTURE_TIER1` undefined fifth label | LANE-D | `INTEGRATED` | §14 uses only the four labels |
| `V-21`/`V-25` not objectively executable | LANE-D | `INTEGRATED` | `V-20`, `V-22`, `V-23` |
| Owner rulings not repository-recorded | LANE-D | `INTEGRATED` | §2 of this ledger; spec §2.3 — **adjudicated MATERIAL by CR3/CR4: MB-12** |
| Privacy rule set, per-field disposition, record-honesty list | LANE-E | `INTEGRATED` | §11; §14; §15 |
| `V-26` "complement empty or reported" escape | LANE-E | `INTEGRATED` | `V-24` — **but `F_source` is doubly defined: MB-11** |
| §11.2 replaced the eight named `roots.*` keys | LANE-E | `INTEGRATED` | §11.2 |
| §11.4 "exactly one governed check" | LANE-E | `INTEGRATED` | §11.4 |
| §15.2 pointed at a non-existent ledger | LANE-E | `INTEGRATED` | this ledger |
| Historical ledger false records corrected by a superseding row | LANE-E | `INTEGRATED` | §9 |
| `P-MB-16` `STRUCTURALLY_ELIMINATED`; `P-MB-5` load-bearing | LANE-E | `INTEGRATED` | §5 closure table — **`P-MB-16`'s status is overclaimed: MB-1** |
| LANE-E "team identifier NOT retained" | LANE-E | `PARKED` — superseded by LANE-C's measurement and the parent's re-measurement | §11.4 states the true, narrower rule |

---

## 5. `P-MB-1`…`P-MB-18` closure table

`STATUS ∈ {CLOSED_BY_REVISION, STRUCTURALLY_ELIMINATED_BY_A_PRIME, SUPERSEDED_WITH_REVIEWER_AGREEMENT,
NOT_CLOSED}`. The `INDEPENDENT REVIEW RESULT` column records the certifier outcome; where a certifier found
the row's status overclaimed, the cell says so.

| P-MB ID | ROOT CAUSE | REVISION CHANGE | STATUS | INDEPENDENT REVIEW RESULT |
|---|---|---|---|---|
| `P-MB-1` | `I-1` unsatisfiable: `S2` rendered from `S1` and consumed `S3`'s value while all three shared rank 2 | Ranks rebuilt (§4.3–§4.4); `S2` rank 2 with both dependencies at rank 1; `S2` no longer depends on `S3` because `S1` carries the effective write root | `SUPERSEDED_WITH_REVIEWER_AGREEMENT` | **CONFIRMED** — CR1 re-derived 0 rank violations, 0 self/future edges, non-edges 7/7 |
| `P-MB-2` | Second same-rank edge `S6 → S5` via `supersedes` | `S5` rank 0, `S6` rank 1; edge row 3 | `CLOSED_BY_REVISION` | **CONFIRMED** — CR1 |
| `P-MB-3` | `V-4` not mechanically evaluable and blind to the edges that mattered | `V-4` replaced by `V-5`/`V-6` bound to the explicit edge table §4.4 | `CLOSED_BY_REVISION` | **CONFIRMED** — CR1 re-derived the edge table cell by cell |
| `P-MB-4` | `→` used in two opposite senses | Notation law §4.3: `⟸`, `≺`, `→` forbidden; 0 normative uses | `CLOSED_BY_REVISION` | **CONFIRMED** — CR1 (2 hits, both the ban statements) |
| `P-MB-5` | `S7`'s commit SHA had no resolvable home; no commit-object arm | §8.4 four reference classes + arm (c); §8.5 exemption; `P22` | `CLOSED_BY_REVISION` | **CONFIRMED** — CR1 verified `S7`/`B` homes are lawful and a commit SHA is never a file path |
| `P-MB-6` | No candidate-identity/dedup rule and no precedence | §9.3 candidate identity, canonical introducing commit, dedup, divergent and incomparable handling, exactly-one-admissible precedence | `CLOSED_BY_REVISION` | **CONFIRMED** — CR2 resolved all five fixture cases to exactly one code |
| `P-MB-7` | The "no valid ruling" default had no representable lifecycle | §9.4 default representable; `S5` nullable; `resolution_state` table; `N1` continues | `CLOSED_BY_REVISION` | **CONFIRMED** — CR2 |
| `P-MB-8` | `STANDING` simultaneously admitted and forbidden | `STANDING` and `scope` removed from every vocabulary, predicate and field | `CLOSED_BY_REVISION` | **CONFIRMED** — CR2 (4 occurrences, all explanatory-of-removal) |
| `P-MB-9` | Zero candidates owned two codes; two codes dead | `ABSENT` = zero, `AMBIGUOUS` = more than one; `NOT_PRIOR`/`SCOPE_MISMATCH` removed with reachability arguments; `OWNER_RULING_INAPPLICABLE` added | `CLOSED_BY_REVISION` | **CONFIRMED** — CR2; CR4 verified both closure directions |
| `P-MB-10` | `P16`'s permitted entitlement-key constant never declared | §9.6 declares the 3 permitted and 4 prohibited keys with C² authority and a ban on deriving the set from the bundle | `CLOSED_BY_REVISION` | **CONFIRMED** — CR2 and CR4 verified both sets exactly against the renderer and `macos_stage_b_verdict.py` |
| `P-MB-11` | Owner-authored `baseline_value` could parameterize B1 | `baseline_value` deleted; the constant is normative authority | `CLOSED_BY_REVISION` | **CONFIRMED** — CR2 |
| `P-MB-12` | Tier labels dishonest; `V-11` unsatisfiable | Four labels only; `MACHINE_AVAILABLE_NOW` requires an existing subject instance and has no members; closure holds both ways (26/26, 33/33) | `CLOSED_BY_REVISION` | **PARTIALLY CONFIRMED** — CR2/CR4 confirmed the closure and labels; **but `V-8`/`V-9` still carry stale counts (MB-2)**, which is the same class |
| `P-MB-13` | `N8`/§12.2 incomplete and direction-blind; target safety had no producer | §13.2 rebuilt as 23 rows covering every predicate, with evaluator and recording artifact; target safety deferred with a re-entry trigger | `CLOSED_BY_REVISION` | **CONFIRMED** — CR3 verified 26/26 predicates gated, 0 unguarded, and the target-safety impossibility |
| `P-MB-14` | `P9` could not bind `S8`/`S9` to the artifact `N4` produced | `N4a` verifier-constructed `O_EXCL` destination; `N4b` seals commit `B`; `S9` **is** the seal and the one measurement subject; `P10`/`P11` | `STRUCTURALLY_ELIMINATED_BY_A_PRIME` | **CONFIRMED** — CR3 re-derived the fixture and the binding; residual MB-5/MB-6 are new defects, not a failure of the elimination |
| `P-MB-15` | §10.3 forbade raw-discovery digests then permitted the tracked ledger to record one | §11.3 puts the tracked ledger inside the prohibition; `V-19` | `CLOSED_BY_REVISION` | **CONFIRMED** — CR4 |
| `P-MB-16` | §10.4 retained the designated-requirement form and team identifier while forbidding them | Form replaced by its CodeDirectory slot digest, retained in the seal and never in `S4`; no CN, email, personal name, DR expression or subject digest retained; the team identifier scoped as structurally present in the un-elidable `CodeDirectory` | `STRUCTURALLY_ELIMINATED_BY_A_PRIME` | **OVERCLAIMED — NOT ACHIEVED.** CR2, CR3, CR4 and the parent all found §7.6 still asserting the retained projection carries "no … team identifier", contradicting §11.4 and the document's own prohibition (MB-1). The status must be downgraded |
| `P-MB-17` | Residual `I-10`/`V-10` violations; `P17` uncoded; `S6` home unspecified; producer-chosen identity | Fields given real consumers; `OWNER_RULING_INAPPLICABLE` added; `S6` home and consumer fixed; generation identity verifier-derived | `CLOSED_BY_REVISION` | **PARTIALLY CONFIRMED** — CR2 found `generation_applicability` still unconsumed and the election channel still open (MB-3, MB-4) |
| `P-MB-18` | Verification-instrument and record-honesty overclaims | §14 rebuilt as 28 checks with method/expected/class; `V-20`, `V-22`, `V-23`, `V-24` | `CLOSED_BY_REVISION` | **OVERCLAIMED — NOT ACHIEVED.** CR1, CR2, CR3, CR4 all found `V-8`/`V-9` stale (MB-2) plus `V-23`/`V-24` defects (MB-2, MB-11). The status must be downgraded |

**Partition as claimed in the spec: `CLOSED_BY_REVISION` 15 · `SUPERSEDED_WITH_REVIEWER_AGREEMENT` 1 ·
`STRUCTURALLY_ELIMINATED_BY_A_PRIME` 2 · `NOT_CLOSED` 0 · total 18.** The partition arithmetic is correct
and no group is closed by omission, **but two statuses are overclaimed**: `P-MB-16` and `P-MB-18` are
partially addressed at best.

### 5.1 Completeness instrument (`V-24`) — result

`V-24` requires a two-way set difference. It is **not deterministically runnable**: `F_source` is defined
twice, incompatibly (spec §14 `V-24` vs this ledger §5's source list), and the two readings give opposite
results. Measured by the CR4 lane: under the ledger definition `F_source \ D = 32` (non-empty) with
`D \ F_source = ∅`; under the `P-MB`-alias reading both are empty. The parent's own run over the
`P-MB-1`…`P-MB-18` domain alone yields both differences empty, which is why the table above is complete for
those eighteen groups — but the instrument as specified cannot certify the wider `F_source`. Recorded as
**MB-11**, and the ledger's clean-partition claim is not supported by the instrument as written.

---

## 6. Deterministic static-check evidence (all run by the parent, read-only)

| Check | Observed | Expected | Verdict |
|---|---|---|---|
| node rows (§3.1) | 14 | 14 | PASS |
| stage rows (§4.1) | 9 | 9 | PASS |
| sub-stage rows (§4.2) | 5 | 5 | PASS |
| edge rows (§4.4) | 38 | 38 | PASS |
| non-edge rows (§4.5) | 7 | 7 | PASS |
| predicate rows (§6.2) | 26 | 26 | PASS |
| failure-code rows (§12.1, counted **by row**) | 33 | 33 | PASS |
| verification-check rows (§14) | 28 | 28 | PASS |
| invariant count (§5) | 12 | 12 | PASS |
| `N8` rows (§13.2) | 23 | 23 | PASS |
| edge rank validation (`CONSUMER_RANK > CONSUMED_RANK`) | 0 violations | 0 | PASS |
| self/future edges | 0 | 0 | PASS |
| predicate-to-code closure | 0 gaps | 0 | PASS |
| code-to-predicate closure | 0 orphans | 0 | PASS |
| §9.2 field-consumer closure (`V-14`) | 0 violations | 0 | PASS — **but the check itself is name-existence only (MB-3)** |
| tier-1 predicates guarded by §13.2 | 0 unguarded | 0 | PASS |
| duplicate failure codes | none | none | PASS |
| placeholder scan | 1 hit, `V-25`'s own method text | none unfilled | PASS |
| undefined tier label | 0 | 0 | PASS |
| forbidden `→` in normative use | 2 hits, both the ban statements | 0 normative | PASS |
| authority blobs vs §1 | 4/4 match | match | PASS |
| **`V-8` / `V-9` internal consistency** | `V-8` expects **27** predicates (26 exist); `V-9` expects **34** codes (33 exist) | 26 / 33 | **FAIL — MB-2** |
| **line budget** | 1099 lines (913 non-blank) | 600–900 target | **EXCEPTION — adjudicated: acceptable by CR1/CR2/CR4-in-kind, not sustained by CR3** |

### 6.1 Line-budget exception (written justification, per the inherited rule)

The frozen candidate is **1099 lines** against a 600–900 target, and the exception is recorded here as
required. The cause is structural: the load-bearing content is six machine-readable tables (38 edge rows,
7 non-edge rows, 26 predicates, 33 codes, 23 gate rows, 28 checks) demanded by the `P-MB` findings, and
compressing them into prose is the defect `P-MB-3` identified. CR1, CR2 and CR4 accepted the exception in
kind; CR4 additionally measured **517 prose lines with duplication** and judged the exception sound in kind
but the written justification **inaccurate** in two figures ("five" tables where six are listed; "187 blank
lines" where 186 were measured). CR3 did not sustain the exception, measuring 913 non-blank lines and 517
prose lines against ~308 table-content lines. **Recorded as a split adjudication, not resolved.**

---

## 7. Frozen candidate identity

| Item | Value |
|---|---|
| `REVISED_SPEC_PATH` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| `REVISED_SPEC_LINES` | 1099 |
| `REVISED_SPEC_BLOB` | `1c0bc3e95ceee06935f35fae407ea01389ca9550` |
| `REVISED_SPEC_SHA256` | `37ad082bd3eeca08803e0d726db87264151a3dfc6063daa64d363cf5ac0aef43` |
| freeze commit | `01d479440fa303bfd9e663d732f36b369c65f00c` |
| freeze mechanism | committed on `controller/gate0/portfolio-v1` with this ledger and the five draft-wave lane memos, **before** the certifier wave was spawned |
| post-freeze edits | **NONE.** The spec was not edited after the freeze. |

All four certifiers verified the blob and sha256 independently and reported no `SUBJECT_MOVED`.

---

## 8. Certifier registry (final-review wave)

All four were spawned from the frozen commit and blob, are REVIEW_ONLY, wrote exactly one memo each, ran no
git write, and used no nested delegation. Effective model/reasoning verified by the parent from each lane's
own DSH session descriptor: all four `deepseek-official` / `deepseek-flash` / `high`.

| Lane | Session | Scope | Memo | Verdict |
|---|---|---|---|---|
| `CR1` | `7ac1457e-…` | graph / chronology / commit topology | `lanes/CR1-graph-chronology-commit-topology.md` | `CR1_BLOCKED` |
| `CR2` | `e1084780-…` | authority / ruling / B1 / allowlist | `lanes/CR2-authority-ruling-b1-allowlist.md` | `CR2_BLOCKED` |
| `CR3` | `ed18a57d-…` | security / `S9` seal / `P9` / `S8` / Tier-1 gate | `lanes/CR3-security-seal-s8-tier1.md` | `CR3_BLOCKED` |
| `CR4` | `d7a8fdd6-…` | privacy / failure vocabulary / completeness / record honesty | `lanes/CR4-privacy-vocabulary-completeness.md` | `CR4_BLOCKED` |

**No remediation was performed after this wave.** Per the turn's rule, a material blocker ends the turn with
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_NOT_READY` and no fix is applied.

### 8.1 Consolidated material-blocker register (deduplicated across the four lanes and the parent)

| ID | Blocker | Found by | Class |
|---|---|---|---|
| `MB-1` | §7.6 asserts the retained projection carries "no … team identifier", contradicting §11.4, §7.3 row 5, §7.4 Class I, §15.3 and the document's own prohibition that this exact claim "is false and must never be written". `P-MB-16`'s `STRUCTURALLY_ELIMINATED` status is therefore not achieved, and no instrument tests the claim | CR2, CR3, CR4, parent | privacy overclaim / self-contradiction |
| `MB-2` | §14 `V-8` expects **27** predicates where 26 exist, and `V-9` expects **34** codes where 33 exist — stale pre-ablation numbers the parent's own ablation (target safety, option B) did not propagate. Both are `DOCUMENT_CHECK` rows whose method cannot produce their stated expected result, and `V-23`'s "zero violations" is self-falsified | CR1, CR2, CR3, CR4 | record honesty / `P-MB-18` class |
| `MB-3` | §9.2 `generation_applicability` has **no consuming predicate**: `P1` never reads it and `OWNER_RULING_INAPPLICABLE` is defined without it. The generation-admissibility filter exists only in §12.1 prose, so `I-12` is false and `V-14` (name-existence only) cannot detect it | CR2 | unbound normative field / `I-12` |
| `MB-4` | The `MC-3`/`RC-C` producer-election channel **survives**: the only operative applicability test compares `applicable_spec`/`applicable_plan` against `S3`'s **producer-authored** declared blobs, no predicate binds them to verifier-derived values, and `P6`'s verifier-derived identity is compared with nothing. A producer authoring `S3` can elect a pre-`S0` ruling's branch | CR2 | security / producer election |
| `MB-5` | §7.5/§5 assign commit `B`'s **tree SHA** and every member blob id to "the seal manifest", but §7.3 row 8's `identity.json` omits both, and a member of `B`'s own tree cannot carry `B`'s tree SHA (no hash fixed point) → the declared home is **unrealizable** | CR3 | graph / identity home |
| `MB-6` | The payload→`S8` transformation is classified `NON_LOAD_BEARING`, yet §7.4 Class I, §7.5 and `N8` row 22 all require deriving `S8` from the retained payload with no `codesign` re-execution → the transformation is **load-bearing** and its algorithm is **not frozen** | CR3 | seal / internal contradiction |
| `MB-7` | The claim that `grep -rn GENERATION_SCOPED_ONLY .` returns "0 hits at this base" is **false**: 14 tracked hits exist at the frozen base, including the asserting spec and ledger — a self-falsifying instrument of the predecessor's false-`PASS` class | CR3, CR4 | record honesty |
| `MB-8` | §7.3 states "the superblob ends exactly at EOF"; measured, 13,216 zero-pad bytes follow the superblob. It is the `LC_CODE_SIGNATURE` **region** (259,392 + 20,464) that ends at EOF | CR3 | measured-fact error |
| `MB-9` | §7.3 row 4 states the retained superblob index carries each blob's **length**; measured, each 8-byte index entry carries only `(type, offset)` — the length lives in the blob header, so an elided blob's own header is not retained | CR3 | measured-fact error |
| `MB-10` | §7.3/§7.6 present pre-revision-base figures as "at this base" (**206** tracked files, **8,011,923** tracked bytes; actual at the freeze commit **209** and **8,300,425**), and state both are "recorded in the run ledger" where neither appears | CR3, CR4 | record honesty |
| `MB-11` | `V-24`'s `F_source` is defined **twice, incompatibly** (spec §14 vs ledger §5's source list); the two readings give opposite results (`F_source \ D = 32` under the ledger definition), so the completeness instrument is **not deterministically runnable** and the ledger's clean-partition claim is unsupported | CR4 | completeness instrument |
| `MB-12` | The applied owner rulings' only tracked home is a **run-ledger prose section**, which the spec's own §9.1 lists among **rejected** ruling homes; `COORDINATOR_STATE.md` still records `OD-1`…`OD-9` as undecided, and the ledger carries no `policy_decision_id` or digest. No authorization may derive from them | CR3, CR4 (MATERIAL); CR1, CR2 (acceptable with a recorded residual) | authority / provenance — **split adjudication** |
| `MB-13` | New **local-user-path values** appear in this run's contract artifacts — the `LANE-B` and `LANE-C` memos — while §15.3 discloses only *historical* occurrences and `V-20`'s scan domain excludes the class. The frozen spec text itself is clean (0 hits). **Closeout note:** at closeout the parent amended *this* ledger's §1 to remove the absolute local root (the `MB-13` finding and the CR4 lane's citation remain recorded here); the `LANE-B`/`LANE-C` memos are **preserved unmodified as lane evidence**, so the exposure in those two files is recorded and unresolved | CR4 | privacy / this turn's own artifacts |

**Split adjudications, recorded unresolved.** (a) `MB-12` — CR3 and CR4 call it material; CR1 and CR2 call
the ledger an acceptable interim home with a recorded residual. (b) The line-budget exception — CR1, CR2
and CR4 accept it in kind; CR3 does not sustain it; CR4 additionally finds the written justification
inaccurate in two figures.

**Positive confirmations worth preserving** (from the certifier memos, all re-derived independently): the
§1 authority chain is exact 4/4 at both base and freeze commit; the 38-row edge table has 0 rank
violations, 0 self/future edges and 0 duplicates, and the 7 declared non-edges are exactly the shared-rank
pairs; `parent(S9)=S7`, `parent(S13)=S9` and all three additive hops are stated, including the
`S9`-modification-restored-in-`S13` case; the four reference classes are declared and a commit SHA is never
resolved as a file path; `S7`'s and `B`'s commit-SHA homes are lawful; there is no backward `S4 ⟸ S9` edge;
the failure vocabulary closes both ways (26/26 predicates, 33/33 codes) with `ABSENT` = zero and
`AMBIGUOUS` > 1; `STANDING` has no live admission; B1 is normative and unparameterizable; the §9.6
entitlement constants match the unchanged renderer and `macos_stage_b_verdict.py` exactly; all six §13.3
repository claims re-verified; all 26 Tier-1 predicates are gated by §13.2 with 0 unguarded; the
target-safety impossibility is independently confirmed, so removing `TARGET_SAFETY_NOT_VALIDATED` is
correct; §11.2's eight `roots.*` keys, two dependency lists and write root match
`scripts/stage-b-render-entitlements.py` byte-exactly; and no `TAMPER_PROOF_OWNER_SIGNATURE`,
"separate ⇒ sound", or "the signature protects the bundle" claim survives.

### 8.2 Parent independent verification — result `FAIL`

The parent ran the same battery independently **before** reading the certifier memos and agrees with the
lanes: counts 14/9/5/10/38/7/26/33/12/28/23 all match their declarations; 0 edge-rank violations; 0
self/future edges; 0 predicate-to-code gaps; 0 code-to-predicate orphans; 0 field-consumer violations; 0
unguarded Tier-1 predicates; 0 duplicate codes; 0 placeholders; 0 undefined tier labels; 0 normative `→`;
authority blobs 4/4; the fixture measurements reproduce exactly (CDHash, `S8` 768 B / `c6e5d058…`, slot
bindings, 264,342-byte member sum, the payload→`S8` transform); and no personal value appears in the frozen
spec text.

The parent's independent verification **fails** on the two defects it found itself, both of which the
certifiers then confirmed: **`MB-1`** (the §7.6 team-identifier sentence contradicts §11.4 and the
document's own prohibition) and **`MB-2`** (`V-8`/`V-9` carry stale 27/34 expectations against 26/33). The
parent therefore does **not** pass the revision and reports `NOT_READY`.

---

## 9. Superseding corrections to the historical spec-run ledger

`MEASURED`: `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec/ledger.md` §7.2 records three
`PASS` results that the revision-1 final review falsified — the `V-4` ordinal check, the privacy-field scan
and the raw-discovery scan. That ledger is **historical evidence and is not edited**. The false records are
corrected **by this superseding row**:

| Historical record | Superseded by |
|---|---|
| `V-4` "zero violations" `PASS` for the 774-line revision 1 | **FALSE** — `V-4`'s own `S3` consumer cell contradicted its ordinal assignment (`P-MB-1`/`P-MB-3`). Revision 2 replaces `V-4` with `V-5`/`V-6` bound to the explicit edge table. |
| privacy-field scan `PASS` | **NOT ESTABLISHED** for the class that matters: the implemented scan matches credential shapes only and has no email/personal-name pattern. Revision 2 states this as a forward-compliance obligation (`V-20`, §15.3). |
| raw-discovery scan `PASS` | **INCOMPLETE** — revision 1's own §10.3 permitted the tracked ledger to record a raw-discovery hash (`P-MB-15`). Revision 2 puts the ledger inside the prohibition. |

`MEASURED`: the revision-2 candidate reproduces the same failure class in miniature at `MB-2` and `MB-7` —
two checks whose declared expectation cannot be produced by their stated method. That is recorded here
deliberately, because it is the same defect the revision was written to eliminate.

---

## 10. End-of-turn synchronization

| Item | Observed |
|---|---|
| freeze commit | `01d479440fa303bfd9e663d732f36b369c65f00c` (spec + this ledger + 5 draft-wave lane memos) |
| closing commit | this ledger/certifier-memo/closeout commit on `controller/gate0/portfolio-v1` |
| canonical `main` | local == `origin/main` == `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` → `MAIN_UNCHANGED_AND_SYNCED` |
| `END_SYNC_STATUS` | recorded in the turn's final report |
