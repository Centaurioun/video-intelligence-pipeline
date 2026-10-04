# FR1 — FINAL-REVIEW lane: graph / ordinal / chronology

Lane `FR1`, run `run-20260920-gate0-recovery-evidence-dag-spec-final-review`. REVIEW_ONLY: exactly one file
written (this memo); no `git add`/`commit`/`checkout`/`stash`/`reset`/`clean`; no spec/audit/contract/plan/
code/script/test/schema/`COORDINATOR_STATE.md`/`main` modification; no probe, network, provider, model
download, dependency install, protected media, or nested delegation.

## 0. Preflight — subject identity (mandatory first action)

| Item | Required | Observed | Verdict |
|---|---|---|---|
| `git rev-parse HEAD` | `865bc9fd778ff554a3c7c16b0ec28027627f7dae` | `865bc9fd778ff554a3c7c16b0ec28027627f7dae` | MATCH |
| Spec `git hash-object` | `33278b3b60f2a918cf8143a41503a16d08d0e675` | `33278b3b60f2a918cf8143a41503a16d08d0e675` | MATCH |
| Spec `shasum -a 256` | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | MATCH |
| Spec `wc -l` | `774` | `774` | MATCH |
| Branch | `controller/gate0/portfolio-v1` | `controller/gate0/portfolio-v1` | MATCH |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | local == `origin/main` == `e551bec3…` | MATCH |
| Worktree | pre-existing untracked preserved | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` — untouched | OK |

No subject movement; the review proceeded. Subject path:
`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`.

**Model / reasoning actually run under.** `provider = deepseek-official`, `model = deepseek-flash`,
`reasoning effort = high` — read from this session's own descriptor record
(`~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/d38b6e9c-009b-4a8e-ac95-c6a59e9a200d/session.v3.jsonl.zstd`):
`{"type":"subagent/descriptor","data":{"provider":"spawn","agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}}`.
Requirement satisfied; no `MODEL_VERIFICATION_BLOCKED`.

## 1. Mechanical counts (§3.4 adjudicated by counting, not by trusting)

| Quantity | §3.4 declared | FR1 measured | Method | Verdict |
|---|---|---|---|---|
| Nodes `S0`…`S13` | 14 (L140) | **14** | §3.1 rows L90–L103, ids `S0,S1,…,S13`, no repeats | MATCH |
| Nodes always present | 13 (L141) | **13** | 14 − `S6`, the only conditional node (L96 "present only on the `OD-1(b)` path"; L112) | MATCH |
| Stages `N0`…`N8` | 9 (L142) | **9** | §4.1 rows L158–L166 | MATCH |
| Sub-stages | 3 (L143) | **3** | §4.2 rows L188–L190 = `N6a`,`N6b`,`N6c` | MATCH |
| Predicates `P1`…`P19` | 19 (L144) | **19** | §6 rows L278–L296, contiguous `P1`…`P19` | MATCH |
| Distinct failure codes | 31 (L145) | **31** | §11.1 rows L587–L617 (31 lines; note `GENERATION_B_TIER1_GATE_UNMET` L617 contains a digit — a naive `[A-Z_]+` scan yields 30, the row is present) | MATCH |
| Ranked ordinals | 10 groups `0`…`9` (L146) | **10 groups** (the assignment itself is defective — see BLOCKER B1/B2) | L199: `S0`=0; `S5`,`S6`=1; `S1`,`S2`,`S3`=2; `S4`=3; `S7`=4; `S8`,`S9`=5; `S11`=6; `S12`=7; `S10`=8; `S13`=9 | COUNT MATCH, CONTENT CONTRADICTED |
| Indexed invariants | 11 (L147) | **11** | §5 rows L253–L263 | MATCH |
| Verification checks | 23 (L148) | **23** | §13 rows L690–L712 | MATCH |
| Line budget | ≤900 (V-19 L708); §15 target 500–800 (L755) | **774** | `wc -l` | MATCH |

`S6`'s conditionality is correctly stated in both places (L96, L112–L114) and changes no ordinal's value
(L202). The "14 declared / 13 always-present" pair is not conflated anywhere I could find.

## 2. §3.1 `Consumed by` cells resolved cell-by-cell against §4.3 (the `V-4` check)

Ordinals used (L199). `X → Y` = "`X`'s bytes depend on `Y`'s identity or bytes" (L200–L201); `I-1` requires
`ord(Y) < ord(X)`.

| Row | Cell (verbatim, trimmed) | Artifact consumer | Pair | Result |
|---|---|---|---|---|
| `S0` L90 | `P1` ancestry resolution, the `S7` parent rule | `S7` (prose) | 0 < 4 | OK; `P1` **no ordinal** |
| `S1` L91 | the renderer (its only render input), the anchor check, `P19` | — | — | **no artifact consumer named**; renderer/anchor-check/`P19` **no ordinal** |
| `S2` L92 | the sign boundary, the anchor check, `P7`, `P19` | — | — | all four **no ordinal** |
| `S3` L93 | `S2` (the output-root **value**), the sign boundary, `P12`, `P17`, `P19` | `S2` | 2 > 2 **FALSE** | **VIOLATION**; boundary/3 predicates **no ordinal** |
| `S4` L94 | the sign boundary, `P18`, `P19` | — | — | all **no ordinal** (the old `S4`→`S2` cell is gone) |
| `S5` L95 | the branch resolver, the `S3` echo target, `S11`, `S12` | `S11`,`S12` (+`S3` prose) | 1<6, 1<7, 1<2 | OK; branch resolver **no ordinal** |
| `S6` L96 | `P10` (verifier-computed delta) | — | — | **no ordinal** |
| `S7` L97 | the anchor check, the package parent rule, `P11` | — | — | **no ordinal**; note `S10` is **not** named (see B5) |
| `S8` L98 | `P8` (B1), `P9`, `P16`, `S11`, `S12` | `S11`,`S12` | 5<6, 5<7 | OK; 3 predicates **no ordinal** |
| `S9` L99 | `P9`, `P12`, `S11`, `S12` | `S11`,`S12` | 5<6, 5<7 | OK; 2 predicates **no ordinal** |
| `S10` L100 | `S13`, `P11`, `P5` | `S13` | 8 < 9 | OK; 2 predicates **no ordinal** |
| `S11` L101 | `S12`, `S10` | `S12`,`S10` | 6<7, 6<8 | OK (only fully-resolvable cell) |
| `S12` L102 | `S10` | `S10` | 7 < 8 | OK |
| `S13` L103 | the retention and audit surface | — | — | **no ordinal** |

**Mechanical result.** 14 cells, **41 named consumer entries**. 13 entries resolve to an artifact (`S2`,
`S3`-prose, `S7`-prose, `S11`×4, `S12`×4, `S10`×3, `S13`); of those, **12 satisfy `ord(consumer) > ord(consumed)`
and exactly 1 violates it (`S3`'s cell names `S2`, both ord 2). The other **28 entries name predicates
(`P1,P5,P7,P8,P9,P10,P11,P12,P16,P17,P18,P19` — 12 distinct) or unnamed boundaries/rules ("the renderer",
"the sign boundary"×4, "the anchor check"×3, "the branch resolver", "the package parent rule", "the retention
and audit surface") to which §4.3 assigns no ordinal**, because L199 assigns ordinals to "every artifact"
only. Those 28 cells are **not evaluable by `V-4` as written**. `V-4`'s second clause `ord(consumer) ≠
ord(consumed)` is redundant with the first (L693).

## 3. MANDATORY SPOT-CHECK — adjudication

**Question.** Are the following simultaneously satisfiable under the spec's own `I-1`/`V-4` rules?
**Answer: NO. They are jointly unsatisfiable, and the ordinal assignment is the sentence that must be false.**

Quoted claims:

- **A1 — ordinal assignment, L199:** "Assign every artifact an ordinal: `S0`=0; `S5`,`S6`=1; **`S1`,`S2`,`S3`=2**;
  `S4`=3; `S7`=4 …".
- **A2 — same-ordinal rule, L206–L209:** "**Nodes sharing an ordinal are mutually digest-independent**: if
  `ord(X) = ord(Y)`, neither `X → Y` nor `Y → X` is representable. Entries of §3.1 must therefore join
  strictly different ordinals in the correct direction; §13's `V-4` checks exactly that, cell by cell."
  (With L200–L201: "For every digest relation `X → Y` ("`X`'s bytes depend on `Y`'s identity or bytes"),
  `ord(Y) < ord(X)` must hold.")
- **A3 — `S2` renders from `S1`, L160:** "Capture `S1`; **render `S2` from `S1` only**; write `S3`";
  corroborated by L91 ("the renderer (its only render input)"), L327 ("the render must have consumed `S1`
  (the frozen snapshot) only"), L556 ("renderer **MUST consume the frozen `S1` directly**"), L649 (§12.2
  item 1), L284 (`P7`). This asserts the edge **`S2` → `S1`**.
- **A4 — `S2` consumes `S3`'s key-set value, L194–L195:** "The one direction of the `S2`/`S3` relation is:
  **`S2` consumes the output-root value recorded in `S3`**; `S3` does not consume `S2`"; corroborated by
  L93 (`S3`'s `Consumed by` cell names "`S2` (the output-root **value**)") and L537. This asserts the edge
  **`S2` → `S3`** (both ord 2).

Minimal incompatible set: **`{A1, A2, A3}` is unsatisfiable and `{A1, A2, A4}` is unsatisfiable.**
At least one of A1–A4 must be false.

**Which must be false.** A3 and A4 are the entire substance of the `C-3` remediation (a *frozen* render input
snapshot) and of B1's byte binding; A2 is the operative clause of `I-1` and the basis of L204's claim that the
graph "is a DAG **by construction**, not by assertion". A1 is a numbering choice. Therefore **A1 is the false
sentence**, together with its two restatements that encode it:
- **L146** "Ranked ordinals | **10** groups (`0`…`9`)" — the count presupposes the broken grouping; and
- **L237** "`N2  S1  →  S2  →  S3                                                   ord 2, 2, 2`".

Reading the alternative (keep A1, delete A2/A3/A4) would require deleting `I-1`'s same-ordinal rule, the
frozen-render-input chain, and the `S2`/`S3` output-root binding — i.e. the design's core. That is not
available.

**L237 is independently false twice over.** Under A2's own arrow definition (`X → Y` = `X`'s bytes depend on
`Y`), `S1 → S2` asserts that **`S1` depends on `S2`** — the exact reverse of A3. And `ord 2, 2, 2` cannot
satisfy a strict decrease along either direction. So L237 cannot be rescued as "render order": as a digest
chain it is mis-oriented, and as a lifecycle chain it is not a digest statement at all, while L233–L245 is
presented as the graph's topological order and `V-3`/`V-5` are keyed to `§4.4`.

**Consequence for `N2`.** Unlike `N6`, `N2` declares no sub-order, yet it creates three artifacts with an
internal dependency chain (`S1` → `S2` ← `S3`). `I-6` (L258) forbids dependence on "a later stage **or
sub-stage**" — intra-stage order is outside its scope, so `S2` consuming a value that L160/L237 place *after*
the render is neither a licensed sub-order nor an `I-6` violation; it is simply unmodeled. The spec gave
`N6` three sub-stages (`N6a`–`N6c`) precisely for this shape and gave `N2` none.

## 4. `S5`/`S6` — second same-ordinal dependence (CONFIRMED)

- L199: "`S5`,`S6`=1" — both ordinal 1; L236 repeats "`ord 1, 1, 3`".
- L456–L457 (§9.4 item 2): "an explicit owner delta artifact (`S6`), with its own `policy_decision_id` and an
  explicit **`supersedes` naming the original ruling**".
- L399: "`policy_decision_id` | unique ruling identity, `<RULING_ID>`" — i.e. **`S5`'s identity**.
- L409: "`supersedes` / `superseded_by` | `<RULING_ID>` | `none`".
- L95: `S5`'s identity home is "referenced by authority ref + path + blob + commit + strict ancestry +
  `policy_decision_id`; never self-digested".

`S6`'s bytes embed `S5`'s identity, so by L200–L201's definition the edge is **`S6` → `S5`**, which `I-1`
makes representable only if `ord(S5) < ord(S6)`, i.e. `1 < 1` — **false**. This is a **second same-ordinal
dependence**, independent of the `S1`/`S2`/`S3` one, and it is **not** in any prior `U-n` (R1's comment 4
checked only `S5`/`S6` vs `S0`, and the ledger's `U-1` covers only R1's `S4`→`S2` and `S2`↔`S3`).
Escape route: declare that a supersession reference is not a digest relation — which requires narrowing
L201's "**identity** or bytes" clause, i.e. falsifying a third sentence.

**`S8`/`S9` (both ord 5):** no cell or prose declares an edge between them (L98/L99, L188–L190), so the
general L206–L209 rule covers them correctly. Non-blocking note N3 records the postulate.

## 5. Prose dependencies outside §3.1 — enumerated

| Where | Declared relation | Ord pair | Result |
|---|---|---|---|
| L160 `N2` | `S2` rendered from `S1` | 2, 2 | **VIOLATION (A3)** |
| L195 §4.2 | `S2` consumes output-root value recorded in `S3` | 2, 2 | **VIOLATION (A4)** |
| L188 §4.2 `N6a` | `S11` may digest `S1`…`S4`, `S7`, `S8`, `S9` | 2/3/4/5 < 6 | OK |
| L189 §4.2 `N6b` | `S12` may digest `S1`, `S2`, `S8`, `S11` | 2/5/6 < 7 | OK — but **omits `S5` (L95) and `S6` (L287 `P10`)** → N1 |
| L190 §4.2 `N6c` | `S10` may digest `S8`, `S9`, `S11`, `S12`; excludes self and `E`'s SHA | 5/6/7 < 8 | OK |
| L192 §4.2 | `S10` may name `S7`'s commit SHA | 4 < 8 | OK as an ordinal; **closure gap B5** |
| L193 §4.2 | `S10` may carry `S0`'s commit SHA | 0 < 8 | OK |
| L213–L219 §4.4 | `S10`→`S11`, `S10`→`S12` OK; `S11`/`S12`→`S10` forbidden; no `S10`→`S10`; no `S10`→`S13` | — | OK |
| L224 §4.4 | "The direction is therefore **`S11` → `S12` → `S10`**" | ascending 6,7,8 | **notation defects (B4)** |
| L237 §4.5 | "`S1 → S2 → S3` … `ord 2, 2, 2`" | 2,2,2 | **VIOLATION + notation (B1/B4)** |
| L310 §7.1 | `S7` = one commit, parent `S0`, adds exactly `{S1,S2,S3,S4}` | 0/2/3 < 4 | OK |
| L315–L318 §7.1 | `S7`'s SHA recorded forward only, in `S10` | 4 < 8 | OK |
| L338 §7.3 | "`measurements (S8, S9)` → `S11` → `S12` → `S10` last → `S13`" | ascending 5…9 | **notation defect (B4)** |
| L343 §7.4 | `parent(S13) = S7` | 4 < 9 | OK |
| L457 §9.4(2) | `S6.supersedes` names the original ruling | 1, 1 | **VIOLATION (B2)** |
| L537 §10.2 | "`S3` records the effective root **and its source**" | 2, 2 if the source is `S1.roots.output` | **AMBIGUOUS** → N4 |
| L296 `P19` | `S11` records digests of `S1`…`S4` | 2/3 < 6 | OK |
| L282 `P5` | `policy_decision_id` recorded in `S10` and `S11` | 1 < 8, 1 < 6 | OK |
| L295 `P18` | `S4`'s derived values compared to the built bundle at `N4`/`N5` | check, not an edge | see N5 |

## 6. `S7` / `S13` Git topology, `I-4`, `I-6`, self-reference

- **`S7` topology** — L310/L161/L238 agree: one commit, parent `S0`, adding exactly `{S1,S2,S3,S4}`; L254
  `I-2` makes that set a verifier constant. Consistent. One prose caution: L311 defines the anchor set as "a
  normative verifier constant **equal to the set of paths `S7` adds**" — self-referential wording (R3's
  comment 3); `I-2` supplies the literal set, so no graph impact.
- **`S13` topology** — L343/L165/L244 agree: `parent(S13) = S7`, pure-addition; L255 `I-3` and L344–L346 give
  the mechanical diff. Consistent.
- **Self-reference** — none found: `S10` excludes itself (L190, L217), no path inside `S7`'s tree names
  `S7`'s SHA (L97, L107, L220–L222, L695), `S5` "never self-digested" (L95), `S1`'s own digest is recorded
  in `S11` at ord 6 (L546, L296). No fixed-point artifact.
- **`I-6` future value** — no artifact depends on a *strictly later ordinal*: `S10`→`S7`/`S0` (4/0 < 8),
  `S11`→`S5` (1 < 6), `S12`→`S6` (1 < 7), `S10` excludes `S13`'s SHA (L190, L218). The `S2`←`S3` relation is
  same-ordinal, not later-ordinal, so it is an `I-1` defect (B1), and intra-`N2` order is outside `I-6`'s
  drafted scope (see §3).
- **`I-4` no hybrid artifact** — PASS on the declared model: each of the 14 nodes has exactly one
  `Created at` value (`S0` by reference; `S4` `N1`; `S1`,`S2`,`S3` `N2`; `S7` `N3`; `S8`,`S9` `N5`; `S11`
  `N6a`; `S12` `N6b`; `S10` `N6c`; `S13` `N7`), and L334 states "**No pre-build artifact is rewritten.**"
  `S7`'s "content is `S1`…`S4`" (L97) is a commit object, not a second write. Caveat N5 (`S4`'s pre-build
  provenance for post-build-derived values).
- **Acyclicity** — **no cycle exists.** With the `S4`→`S2` edge removed, the only backward-pointing
  relations are into `S2` (ord 2) and `S5` (ord 1), neither of which lies on a path back to a higher ordinal.
  The defect is therefore **not a cycle; it is that `I-1`'s ordinal proof is falsified and `V-4`/`V-5` cannot
  return "zero violations"** — so the graph is acyclic by inspection, not "by construction".

## 7. MATERIAL BLOCKERS

### B1 — `I-1` is unsatisfiable for `S1`/`S2`/`S3`; the DAG is not acyclic "by construction"
**Lines:** L199, L206–L209, L160, L195, L93, L91, L237, L146, L204.
**Why material:** `I-1` is the sole structural kill for `RC-A`/`MC-1` (L253, L724) and the stated reason the
historical `A14↔A17` cycle is unrepresentable. As written, the spec's own render model (`S2` from `S1` only;
`S2` consumes `S3`'s output-root value) requires two edges between ord-2 nodes, and L206–L209 forbids exactly
that. A mechanical consumer running `V-4`/`V-5` cannot return the declared "zero violations". Additionally
`N2` has an intra-stage dependency but no declared sub-order, so the ordering is not merely mis-numbered —
it is unmodeled.
**Classification: `LOCAL_SPEC_DEFECT`.** It is closable inside the existing 14 nodes / 9 stages / 2 commits
(no new node, stage, or commit) by giving `S1`, `S2`, `S3` (and `S4`) distinct, correctly ordered ordinals —
`ord(S1) < ord(S2)`, `ord(S3) < ord(S2)` — and re-stating L199/L146/L237. Note the count consequence: a
10-group solution is only possible if `ord(S1) = ord(S3)` (no declared edge between them) and `S4` moves to
1; otherwise the group count becomes 11 and §3.4's "10" (L146) changes. **Fork to record:** if instead the
same-ordinal independence rule must stand unmodified *and* the render chain must be preserved, then the
architecture itself cannot carry both, and the finding escalates to `ARCHITECTURAL_DEFECT`. On the current
text the local repair exists, so I classify local.

### B2 — second same-ordinal dependence: `S6` → `S5` via `supersedes`
**Lines:** L199 ("`S5`,`S6`=1"), L456–L457, L409, L399, L95, L200–L201.
**Why material:** identical class to B1 and equally fatal to `I-1`'s totality: a declared relation between
two nodes of the same ordinal. It is invisible to `V-4` because it is declared in §9.4/§9.2, not in a §3.1
cell. Un-remediated, `I-1` cannot be stated as holding for "every digest relation".
**Classification: `LOCAL_SPEC_DEFECT`** (give `S6` a strictly greater ordinal than `S5`, or narrow L201's
"identity" clause and say explicitly that a supersession reference is not a digest edge).

### B3 — `V-4` is not mechanically evaluable, and not a complete enforcement of `I-1`
**Lines:** L693 (`V-4`), L199–L201, L206–L209, L97, L91, L95, L456–L457.
**Why material:** `V-4`'s expected result is "zero violations", yet (a) **28 of the 41 named consumer
entries** name predicates or unnamed boundaries to which §4.3 assigns no ordinal, so the check has no
operands; (b) it would report the `S3`→`S2` cell as a violation, so its declared expectation is false; and
(c) it cannot see either of the two edges that actually matter — `S2`→`S1` (declared at L160, with `S1`'s
cell naming "the renderer" rather than `S2`) or `S6`→`S5` (declared at L457). A check that passes while
`I-1` is falsified is precisely the `MC-5` false-`PASS` class the spec disclaims (L623–L629).
**Classification: `LOCAL_SPEC_DEFECT`** (define ordinals for boundary nodes or restrict `V-4`'s domain and
add a `V`-check over the out-of-cell prose edges; also drop the redundant `≠` clause).

### B4 — `→` is used in two opposite senses, making three statements false under the spec's own definition
**Lines:** L200–L201 (definition: `X → Y` ⇒ `ord(Y) < ord(X)`), L224 ("`S11` → `S12` → `S10`"), L237
("`S1 → S2 → S3`", `ord 2,2,2`), L338 ("`(S8, S9)` → `S11` → `S12` → `S10` → `S13`"), L692 (`V-3` inherits it).
**Why material:** each of L224/L237/L338 draws arrows from lower to higher ordinal, i.e. asserts the reverse
of `I-1`'s requirement; L237 additionally draws `S1 → S2` where the actual dependency is `S2` → `S1`. `V-3`,
`V-5`, L204's "DAG by construction" and §7.3's ordering all rest on a symbol that is defined one way and
used another. A reviewer (or an implementer) cannot tell whether an arrow means "depends on" or "precedes".
**Classification: `LOCAL_SPEC_DEFECT`** (use `→` only in the L200 sense, or replace the ordering chains with
`≺`/explicit "created before" wording).

### B5 — `S7`'s commit SHA has no lawfully resolvable in-graph home
**Lines:** L97 (`S7`'s `Consumed by` cell: "the anchor check, the package parent rule, `P11`" — **`S10` is
not named**), L107–L109 ("`S10`, created after `S7`, **may** name it … and that is the only lawful in-graph
home for it"), L190 (the `N6c` cell lists only `S8`,`S9`,`S11`,`S12`), L192 ("`S10` may name `S7`'s own
commit SHA … its only lawful in-graph home"), L315–L318, L288 (`P11`), L347–L351 (§7.4 "**(A)** a path in
`S13`'s tree, or **(B)** … an explicitly external `S5`/`S6` owner artifact"), L352–L358 (§7.4 retention "by
**one of exactly two** branches" — (a) a path present in `S13`'s tree, (b) a tracked repository path that
already existed at `S7`).
**Why material:** the spec's stated single rule is that `S7`'s identity is re-resolvable only from `S10`
(L108, L192, L317). But neither `P11`'s two arms nor §7.4's two branches has an arm for a **commit-object**
reference: `S7`'s SHA is not a path in `S13`'s tree and not an `S5`/`S6` owner artifact, and
`git ls-files --error-unmatch <path>` / `git hash-object` cannot be applied to it. So `S10`'s lawful naming
is either unresolvable (`EVIDENCE_REFERENCE_UNRESOLVED`, L616) or `S10` must not name it — leaving `S7`'s
identity with **no** in-graph home, which defeats the package-parent/reference-closure purpose of `P11` and
`I-3`. Compounding it, `S7`'s own §3.1 `Consumed by` cell (L97) and `S10`'s §4.2 `may digest` cell (L190)
both omit the relation that L108/L192 declare mandatory-adjacent.
**Classification: `LOCAL_SPEC_DEFECT`** (add a third resolution arm for commit-object references, and name
`S10` in `S7`'s `Consumed by` cell and in the `N6c` row).

## 8. `U-CLOSURE` — U-1 … U-19 re-derived from the final bytes

Source of the list: `ledger.md` §6.2 (L167–L187); lanes `R1`–`R4`. Every verdict below is derived from the
774-line final text, not from the ledger's claim.

| U | In scope? | Verdict | Evidence from the FINAL bytes |
|---|---|---|---|
| `U-1` §3.1 cells vs §4.3 ordinals | YES | **NOT_CLOSED** | The `S4`→`S2` backward edge is fixed (L94 no longer names `S2`). But L93 (`S3`'s cell) **still** names "`S2` (the output-root **value**)" as consumer, and L195 repeats "`S2` consumes the output-root **value recorded in** `S3`" → edge among ord-2 nodes, forbidden by L206–L209. The "one direction only" fix removed the bidirectional pair but left a same-ordinal edge. |
| `U-2` `S7`'s SHA stated three incompatible ways | YES | **CONFIRMED_CLOSED** | All mentions now state one rule: never inside `S7`'s tree, permitted in `S10` — L97, L107–L109, L192–L193, L218–L219, L315–L318, L695. The old "`S7`'s **ancestor** commit SHA" wording is gone (L193 names `S0`'s SHA instead). Residual closure gap is a *different* defect → B5. |
| `U-3` stale `N7a`/`N7b`/`N7c` sub-stage ids | YES | **NOT_CLOSED (residual)** | No literal `N7a/N7b/N7c` remains (scan returns none); `N6a`–`N6c` used at L75, L100–L102, L143, L164, L188–L190, L241–L243. **But L74 still says "`N8`'s three artifacts are ordered by three explicit **sub-stages**"** while L166/L178–L179 make `N8` a gate stage that "writes nothing". R1's B3 explicitly included this mislocation; it survives. |
| `U-4` §11.1 heading count | YES | **CONFIRMED_CLOSED** | L583 "Vocabulary (**31** codes…)"; table has **31** rows (L587–L617, counted); L145 declares 31; L619 "That table has 31 rows (counted), matching §3.4". |
| `U-5` "`S7`'s ancestor commit SHA" forward reference | YES | **CONFIRMED_CLOSED** | L192–L193: "`S10` may also carry `S0`'s commit SHA, an already-existing pre-existing value (`ord(S0)=0`)". |
| `U-6` producer-owned `S3` elects `S5`; no domain/ambiguity code | NO (authority) | **NOT_IN_SCOPE** | Graph effect verified: L93 `S3` echo → `S5` at 1 < 2, OK; candidate-domain machinery at L278/L429–L439/L591 is R2's scope. |
| `U-7` branch selection triplicated | NO (authority) | **NOT_IN_SCOPE** | `P14` L291. |
| `U-8` expired/revoked triggers | NO (authority) | **NOT_IN_SCOPE** | `decision` L404; `P15` L292; code L593. |
| `U-9` `P5` replay consumption record/code | NO (authority) | **NOT_IN_SCOPE** | `S10` "carries the ruling-consumption record" L100; `P5` L282; code L594. Graph effect: `S10`/`S11`→`S5` at 1<8, 1<6 OK. |
| `U-10` `OD-1(b)` allowlist closure | NO (authority) | **NOT_IN_SCOPE** | `P16` L293; code L606. |
| `U-11` `OPEN-B2` | NO (authority) | **NOT_IN_SCOPE** | §9.8 L504–L511. |
| `U-12` `S8`/`S9` unbound to built artifact | NO (security) | **NOT_IN_SCOPE** | `P9` L286. Graph effect OK: both ord 5, no mutual edge. |
| `U-13` `N8` not mechanically checkable | NO (gate) | **NOT_IN_SCOPE** | §12.2 L647–L658. Graph effect: `N8` "writes nothing" (L166) consistent with "ord —" (L234). |
| `U-14` retention audit weakened / two-branch rule | YES | **CONFIRMED_CLOSED** | L352–L358 restore the two-branch rule with the mechanical `git ls-files --error-unmatch` / `git hash-object` check, and the range is now this generation's own artifacts (`S8`…`S12`), fixing the old `S5` over-reach. Residual commit-object gap → B5. |
| `U-15` `I-10` unconsumed fields; codeless `P5`/`P12`; "namespace reuse" | NO (authority/identity) | **NOT_IN_SCOPE** | `P17` L294 consumes `applicable_spec`/`applicable_plan`/`authority`; codes L594/L598; L289 states the term "namespace reuse" is not used. |
| `U-16` `S1`'s raw-discovery digest | YES | **CONFIRMED_CLOSED** | L539–L543: "That is the complete closed set — three groups, and nothing else. In particular `S1` carries **no** digest, copy, or fingerprint of the raw discovery bytes"; L552–L554 repeats the prohibition. R1's listed "`S1`→external raw-discovery digest" edge no longer exists. |
| `U-17` `OD-C1` field class / leaf CN in `S4` | YES (adjacent) | **CONFIRMED_CLOSED** | L94 `S4` = "signing identity as **derived opaque values** only (§10.4)"; L569–L575; `P18` L295 evaluates the drift on derived values. No new graph edge. |
| `U-18` §14.1 `N-12` disposition asserted | NO (identity) | **NOT_IN_SCOPE** | `P12` L289 + `GENERATION_IDENTITY_COLLISION` L598. |
| `U-19` `MC-4`/`RC-D` instrument; `V-9` blanket; `roots.output` unnamed | YES (checks) | **CONFIRMED_CLOSED** | `V-17` set-difference/complement instrument L706 (cross-referenced by §14 L727); `V-9` is now a count check L698; §10.2 names `roots.output` L537. Ledger mis-cites the instrument as `V-18` — see N8. |

**Summary:** in-scope `U`s = `U-1`, `U-2`, `U-3`, `U-4`, `U-5`, `U-14`, `U-16`, `U-17`, `U-19` (9 total).
`CONFIRMED_CLOSED` = 7 (`U-2`, `U-4`, `U-5`, `U-14`, `U-16`, `U-17`, `U-19`); `NOT_CLOSED` = 2 (`U-1`, `U-3`).
`SUPERSEDED_BY_NEW_FINDING` = 0; `NOT_IN_SCOPE` = 10 (`U-6`…`U-13`, `U-15`, `U-18`).
The coordinator's claim "all 19 are fixed" is **not** supported for `U-1` and `U-3`; and the remediation
introduced two new same-ordinal edges (`S2`→`S1`, `S6`→`S5`) that no `U-n` covers.

## 9. NON-BLOCKING COMMENTS

1. **§4.2's "may digest" lists are incomplete against §3.1/`P10`.** L188 (`S11`) does not list `S5`, yet L95
   names `S11` as an `S5` consumer and L101 says `S11` carries "the independent resolution of `S5`"; L189
   (`S12`) does not list `S5` (L95 names `S12`) or `S6` (`P10` L287 computes the delta from `S6`, and L102
   puts that delta in `S12`). All these edges are ordinal-legal (1 < 6, 1 < 7), but "may digest" reads as an
   exhaustive permission list, so as written `S12`'s mandated `P10` input is not permitted.
2. **`RESULT_MANIFEST_NOT_FINAL` (L613)** fires when `S10` "includes itself or `S13`'s SHA", but `S13`'s
   commit SHA does not exist at `N6c`; that clause is vacuously unfalsifiable (the real exclusion is L190).
3. **`S8`/`S9` same-ordinal independence is a postulate, not a checked fact.** L206–L209 covers them
   generally, and no edge is declared; but if the implementation derived `S9` from a bundle listing that
   contained `S8`, `I-1` would be broken with no check in §13. A one-line explicit statement would close it
   (R1 made the same recommendation).
4. **§10.2's "`S3` records the effective root **and its source**" (L537)** does not say whether the source is
   `S1.roots.output`. If it is, `S3` → `S1` is a third same-ordinal edge; if it is a label, no edge. The
   ambiguity sits inside the broken ord-2 group and should be resolved with B1.
5. **`S4`'s pre-build provenance is unstated.** `S4` is frozen at `N1` (L94) but carries "the bundle
   identifier, team identifier, designated-requirement form, and a digest of the certificate's subject"
   (L569–L571) that `P18` compares against "the verifier's own read of the built bundle" (L295, built at
   `N4`). If any of those four values is *defined* as the post-build read, then the pre-build `S4` depends on
   a post-build value, contradicting L66 ("no pre-build artifact depends on a post-build value") and `I-6`.
   The spec should state the pre-build source of those values.
6. **§4.5's `N1` row (L236)** lists "`S5`, `S6` (owner-authored, referenced) · `S4`" with "ord 1, 1, 3"
   while L159 describes `N1` as referencing `S5` and freezing `S4`; grouping the two owner artifacts with a
   created artifact is imprecise (no ordinal effect).
7. **§7.1's anchor-set definition is self-referential** — L311 "a normative verifier constant **equal to the
   set of paths `S7` adds**"; `I-2` (L254) supplies the literal `{S1,S2,S3,S4}`, so state that literal and
   require bidirectional diff equality.
8. **Ledger/spec mismatch (review-artifact, not a spec defect):** `ledger.md` §6.2 `U-19` and §7.1 call the
   set-difference instrument `V-18`; the final spec places it at **`V-17`** (L706, cross-referenced at L727),
   with `V-18` = "Historical mapping" (L707).
9. **Typo:** L367 "Scrarch bytes" (should be "Scratch"); L363/L367 use "Scrarch"/"scratch" inconsistently.
10. **Counting pitfall:** `GENERATION_B_TIER1_GATE_UNMET` (L617) contains a digit; a `[A-Z_]+` row scan
    yields 30 and would falsely report a count mismatch against the correct 31. `V-9` (L698) compares counts,
    so implementers should count rows, not token shapes.

## 10. Verdict

**`VERDICT: FR1_BLOCKED`**

Counts are all correct (14/13/9/3/19/31/10/11/23; 774 lines). No cycle exists, no self-reference exists,
`I-4` holds on the declared model, `S7`/`S13` topologies are internally consistent, and `I-6` has no
later-ordinal violation. `V-4`'s ordinal contract is nevertheless **falsified by the spec's own render
model** (`S2`→`S1` at L160, `S2`→`S3` at L195, `S3`'s cell at L93) and by a second, previously unreported
same-ordinal edge (`S6`→`S5` at L457); `V-4` itself cannot be mechanically evaluated for 28 of 41 consumer
cells; the `→` symbol carries two contradictory meanings across L200/L224/L237/L338; and `S7`'s declared
only-lawful identity home (`S10`) has no resolution arm in `P11`/§7.4 and is omitted from `S7`'s own
`Consumed by` cell. Five material blockers, all `LOCAL_SPEC_DEFECT` on the current text (B1 escalates to
`ARCHITECTURAL_DEFECT` only if the same-ordinal independence rule is held fixed while the render chain is
retained). `U-1` and `U-3` are not closed; the prior coordinator's "all 19 fixed" claim is unsupported for
those two. This lane is **not merged and not integrated**; no remediation was performed.

**Not certified. `FR1_BLOCKED`.**
