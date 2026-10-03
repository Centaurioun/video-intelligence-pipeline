# FR4 — Privacy / Completeness / Record-Honesty Final Review

Lane `FR4`, **REVIEW_ONLY / fresh agent**. Adversarial final review of the frozen 774-line Gate-0
Recovery Evidence DAG design specification. No prior conversation; every claim below was re-derived
from the frozen bytes I read myself.

**VERDICT: FR4_BLOCKED**

Model / reasoning actually run under: **`deepseek-flash`, provider `deepseek-official`, reasoning
effort `high`** — verified from the DSH runtime settings
(`agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`)
and from this session's own log (`session.v3.jsonl.zstd` → `"model":"deepseek-flash"` ×16,
`"reasoningEffort":"high"`, `"provider":"deepseek-official"` ×16). No `MODEL_VERIFICATION_BLOCKED`.

---

## 0. Mandatory preflight — identity of the subject

| Item | Expected | Observed | Result |
|---|---|---|---|
| `git rev-parse HEAD` | `865bc9fd778ff554a3c7c16b0ec28027627f7dae` | `865bc9fd778ff554a3c7c16b0ec28027627f7dae` | MATCH |
| `git hash-object` spec | `33278b3b60f2a918cf8143a41503a16d08d0e675` | `33278b3b60f2a918cf8143a41503a16d08d0e675` | MATCH |
| `shasum -a 256` spec | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | identical | MATCH |
| `wc -l` spec | 774 | 774 | MATCH |
| branch | `controller/gate0/portfolio-v1` | `controller/gate0/portfolio-v1` | MATCH |

No `FINAL_SPEC_REVIEW_BLOCKED_SUBJECT_MOVED`. The four reviewed immutable authorities match §1.1:
`CANONICAL_CONTRACTS.md` = `c0b665d7…`, C² spec = `f0d070f6…`, revision-9 plan = `f6b89017…`,
historical recovery design = `1454b464…`.

---

## 1. Hypothesis A — the §10.3 ledger loophole (VERDICT: CONFIRMED, material)

§10.3 (lines 550–554) is internally contradictory:

- L552: "**No digest, fingerprint, or copy of the raw discovery bytes appears in any tracked
  artifact.**"
- L553–554: "A local diagnostic hash may be recorded outside the repository; **if the generation's
  ledger records one for diagnosis, it is not a package reference and `P11` does not resolve it.**"

"Any tracked artifact" (L552) is unconditional. L553–554 then contemplates the generation's ledger
recording one and supplies only a `P11` carve-out — it never says the ledger is untracked. The
specification elsewhere treats **the run ledger as a tracked repository artifact and a legitimate
value home**: L222 ("`S7`'s SHA is recorded forward only, in `S10` and **in the run ledger**"), L317
("Its lawful in-graph homes are `S10` … **and the run ledger**"), and L767–768 names a tracked ledger
path (`docs/agent-runs/<run_id>/ledger.md`). Repository ledgers are tracked and committed
(`AGENTS.md` rule 24). A generation that writes the raw-discovery fingerprint into that tracked
ledger satisfies L553–554 while violating L552.

Incompatibility with the rest of the spec:

- §10.2 L542–543 is unconditional in the other direction: "A raw-discovery digest may be **computed
  locally for diagnosis and retained outside the repository**, but it appears in **no tracked
  artifact** (§10.3)."
- §13 `V-13` L702 expects "no raw-discovery digest, copy, or fingerprint appears in any tracked
  artifact … §10.3 holds". If §10.3's L553–554 is operative, `V-13` is unsatisfiable on a run that
  used the permission §10.3 grants.

**Classification: `LOCAL_SPEC_DEFECT`.** The guarantee U-16 was raised to establish is not
established by the remediation text; the paragraph both forbids and permits the same act.

---

## 2. Hypothesis B — signing identity vs the hard prohibition (VERDICT: CONFIRMED, material)

§10.4 L569–571 retains in `S4`, as "derived opaque values": "the bundle identifier, the team
identifier, **the designated-requirement form**, and a **digest** of the certificate's subject".
`S4` is pinned in the tracked pre-build anchor `S7` (§3.1 L94, §7.1 L310) and its digest is recorded
in `S11` — so these values are tracked evidence.

L572–573 then states the blanket prohibition: "**No human-readable certificate common name, email
address, or personal name may appear in any tracked artifact**, in any generation, for any reason."
`P18` L295 repeats "No human-readable common name participates."

A macOS designated requirement is a requirement *expression* and is commonly of the form
`certificate leaf[subject.CN] = "Apple Development: <personal name> (<TEAMID>)"`. Recording the
designated-requirement **form** (the expression, not a digest of it) can therefore place the
human-readable CN and personal name into `S4` → `S7` → tracked evidence. L570's parallel structure
itself distinguishes the DR *form* from "a **digest** of the certificate's subject", and L295
compares the form verbatim against the verifier's read — so "form" cannot be read as a digest. The
blanket prohibition at L572–573 and the `OD-C1` privacy floor at L576–577 are contradicted by the
field the same subsection retains.

Two further inconsistencies in the same field class:

- §10.3 L558–559: "Fields such as a signing leaf common name, an email address, **or a team
  identifier** are **not** retained merely because a discovery script emits them." §10.4 L569–570
  explicitly retains the team identifier in `S4`. The hedge "merely because a discovery script emits
  them" is strained but available; `V-12` is not.
- §13 `V-12` L701: "no personal value, no human-readable common name/email/**team identifier**".
  `V-12` flatly forbids the team identifier; §10.4 L569–570 retains it. `V-12` cannot pass while
  §10.4 holds.

**Classification: `LOCAL_SPEC_DEFECT`.** Closable by wording (record a digest of the designated
requirement, not the form; and reconcile the team identifier between §10.3/§10.4/`V-12`), without
new nodes or stages — but as written the privacy floor is self-contradictory.

---

## 3. Hypothesis C — predicate / failure-code / count completeness (VERDICT: CONFIRMED for V-4, V-11, and the 31-code claim)

### 3.1 Mechanical counts (script-counted, per-section row regex)

| Surface | Declared (§3.4 L138–148) | Counted | Match |
|---|---|---|---|
| §3.1 nodes `S0`…`S13` (L90–103) | 14 | 14 | ✅ |
| §4.1 stages `N0`…`N8` (L158–166) | 9 | 9 | ✅ |
| §6 predicates `P1`…`P19` (L278–296) | 19 | 19 | ✅ |
| §11.1 failure codes (L587–617) | 31 | 31 | ✅ |
| §5 invariants `I-1`…`I-11` (L253–263) | 11 | 11 | ✅ |
| §13 checks `V-1`…`V-23` (L690–712) | 23 | 23 | ✅ |
| §3.4 ranked ordinals (L146) | 10 groups | §4.3 L199–200 assigns 0…9 | ✅ |
| §3.4 nodes always present (L141) | 13 (`S6` conditional) | §3.1 L112–114 | ✅ |

All row counts match their declarations. `§3.4`'s title "declared, correct, and mechanically
checkable" is accurate **for counts**. `V-20` placeholder scan: the only `TBD`/`TODO` hit in the
file is `V-20`'s own method text at L709 — no unfilled placeholder.

### 3.2 Predicate → failure code (V-11 is unsatisfiable)

Named code per predicate, from §6/§11.1:

`P1`→`OWNER_RULING_{ABSENT,UNRESOLVABLE,DIGEST_MISMATCH,NOT_PRIOR,AMBIGUOUS,SCOPE_MISMATCH,NOT_EFFECTIVE,BRANCH_CONFLICT}`;
`P2`→its 12 triggers (codes exist); `P3`→`OWNER_RULING_BRANCH_CONFLICT` (L595 names "echoed branch ≠
the verifier's resolved token"); `P4`→ condition at L596 (code not named in P4's row);
`P5`→`OWNER_RULING_ALREADY_CONSUMED`; `P6`→`FROZEN_EVIDENCE_MUTATED_BY_BUILD`/`PREBUILD_ANCHOR_NOT_FROZEN`;
`P7`→`SIGNING_ENTITLEMENTS_NOT_FROZEN`; `P8`→`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`;
`P9`→`SIGNED_BYTES_NOT_VERIFIER_DERIVED`; `P10`→`SUPERSESSION_DELTA_INVALID`;
`P11`→`EVIDENCE_REFERENCE_UNRESOLVED`; `P12`→`GENERATION_IDENTITY_COLLISION`;
`P13`→`RESULT_MANIFEST_NOT_FINAL`; `P14`→`OWNER_RULING_BRANCH_CONFLICT` (L595 "or `P14` coherence
fails"); `P15`→`OWNER_RULING_NOT_EFFECTIVE`; `P16`→`ENTITLEMENT_ALLOWLIST_VIOLATION`;
`P18`→`SIGNING_IDENTITY_DRIFT`.

- **`P17` (L294) has no code.** Its failure condition is "a ruling for a different spec/plan"
  (`applicable_spec`/`applicable_plan` inequality) plus a required non-empty `authority`. §11.1's
  closest code, `OWNER_RULING_SCOPE_MISMATCH` (L592), is defined over the **`scope`** field
  (`generation_id`|`STANDING`, L403/L415) — a different field from `applicable_spec`/
  `applicable_plan` (L412). No code covers a spec/plan mismatch or an empty `authority`.
- **`P19` (L296, `MACHINE`) has no code, by explicit decision.** §11.1 L619–621: "`ANCHOR_DIGEST_NOT_RECORDED`
  is **not** listed as a separate code: `P19`'s condition is a failure of the anchored-set check's
  recording step, and a distinct code would add no decision." That is a reachability justification
  for the *vocabulary*, but `V-11` (L700) still expects "every `MACHINE` predicate's failure
  condition appears in §11.1 | **zero gaps**". `P17` and `P19` are `MACHINE`; their conditions do not
  appear. **`V-11`'s expected result is unsatisfiable against the spec's own tables.**

### 3.3 The 31-code vocabulary is not "one per semantically distinct condition"

§11.1's heading (L583) claims "31 codes, **one per semantically distinct fail-closed condition**".

- **`OWNER_RULING_ABSENT` (L587) and `OWNER_RULING_AMBIGUOUS` (L591) both own zero candidates.**
  `ABSENT` = "no ruling resolvable from the authority ref for this generation"; `AMBIGUOUS` = "**zero**,
  or more than one, admissible candidate ruling exists (`P1`)". The spec cannot decide between them:
  §12.2 item 2 (L650) expects "0 ⇒ `OWNER_RULING_ABSENT`/`AMBIGUOUS`". Two codes, one condition.
- **`OWNER_RULING_NOT_PRIOR` (L590) and `OWNER_RULING_SCOPE_MISMATCH` (L592) have no stated
  reachability given `P1`'s own candidate filter.** `P1` (L278) enumerates only rulings that
  "(i) … in some commit **strictly prior to `S0`**, and (ii) admits this generation by `scope`". A
  not-prior or scope-mismatched ruling is excluded from the candidate domain by construction, so it
  cannot produce these codes; zero admissible candidates yields `ABSENT`/`AMBIGUOUS`. No
  reachability justification is given for either.
- Two further codes are unbound or undefined:
  - `BASELINE_ANCHOR_NOT_APPLIED` (L608) occurs **only** in its own definition — no predicate, stage
    row, invariant, or §12.2 item references it.
  - `TARGET_SAFETY_NOT_VALIDATED` (L609, evaluated `N5`) names "the verifier-derived target-safety
    result", but no predicate in §6, no artifact in §3.1, and no §12.2 prerequisite defines that
    result or what `VALIDATED` means. Its only other occurrence is `N5`'s fail-closed cell (L163).
    The result has no artifact home and no consumer.

**Classification: `LOCAL_SPEC_DEFECT`** (cell/predicate/code corrections; no new node or stage), but
it is material because it falsifies `V-11`, §11.1's distinctness claim, and the ledger's recorded
post-remediation result "Failure-code count … PASS" and "No code names a condition that duplicates
another" (`ledger.md` L246–249).

---

## 4. Hypothesis D — completeness claims vs instrument (VERDICT: identifiers accurate; several claims exceed their instruments)

### 4.1 Historical identifiers mean what §14/§14.1 say — CONFIRMED

Spot-checked against `docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md`
§2.1–§2.5, §3 and `LANE-F-findings-matrix.md`:

| ID | Review/LANE-F meaning | §14/§14.1 wording | Verdict |
|---|---|---|---|
| `MC-1` | "the A14 ↔ A17 mutual digest cycle makes the pre-build anchor commit `S` unsatisfiable" (review L67) | L734 "`A14 ↔ A17` mutual digest makes the anchor uncreatable" | accurate |
| `MC-2` | "frozen manifest is re-verified at C10 after A16 is rewritten at C7c" (L84) | L735 "frozen manifest re-verified after a hybrid artifact is rewritten" | accurate |
| `MC-3` | "B1's branch selector is producer-authored and bound by nothing" (L99) | L736 same phrase | accurate |
| `MC-4` | "a reported reviewer comment has no disposition while two surfaces assert completeness" (L132) | L737 "a reported finding has no disposition while two surfaces assert completeness" | accurate |
| `MC-5` | "the 'exactly one canonical stage' assertion is false while the ledger records `PASS`" (L147) | L738 "a false 'exactly one canonical stage' assertion with a recorded `PASS`" | accurate |
| `N-12` | "identity-code ambiguity: three identity codes, two concepts, `GENERATION_IDENTITY_COLLISION` is never defined" (L134–135, LANE-F L379) | L739 "identity-code ambiguity; `GENERATION_IDENTITY_COLLISION` never defined" | accurate |
| `RC-A` | "Unbounded artifact-graph coupling" (L180) | L724 | accurate |
| `RC-B` | "Mutation-after-freeze inside a single artifact" (L181) | L725 | accurate |
| `RC-C` | "Producer election of a security branch" (L182) | L726 | accurate |
| `RC-D` | "Record asserts completeness it lacks" (L183) | L727 | accurate |
| `RC-E` | "Descriptive-artifact creep under an unbounded patch budget" (L184) | L728 | accurate |

§14 L718–719's "full 227-row matrix is **referenced, not copied**" is accurate: `LANE-F` L632 states
"TOTAL (rows in this matrix) | **227 rows**", and no finding row is reproduced in the spec.
§11.2 (L623–629) correctly refuses to inherit the false single-stage invariant — honest.

### 4.2 Claims that exceed their instruments

- **`V-4` (L693) is not objectively evaluable and is already falsified.** Its method — "for every
  `Consumed by` cell in §3.1, resolve the pair against §4.3 and require `ord(consumer) > ord(consumed)`"
  — has two defects:
  1. Most §3.1 consumer cells name **non-artifacts** with no §4.3 ordinal: predicates (`P7`, `P11`,
     `P12`, `P17`, `P18`, `P19`, `P1`), "the renderer", "the sign boundary", "the anchor check", "the
     branch resolver", "the S3 echo target", "the package parent rule", "the retention and audit
     surface", "repository history". §4.3 assigns ordinals only to `S0`…`S13`. The rule is undefined
     for the majority of cells.
  2. It is **already violated by a cell that names two artifacts.** `S3`'s cell (L93) is "`S2` (the
     output-root **value**), the sign boundary, `P12`, `P17`, `P19`"; §4.2 L194–195 restates "`S2`
     consumes the output-root **value recorded in** `S3`". §4.3 L199 assigns `S1`,`S2`,`S3`=2. Then
     `ord(S2)=2 > ord(S3)=2` is **false**, so `V-4`'s expected "zero violations" cannot hold. §4.3
     L208–209's claim that "§13's `V-4` checks exactly that, cell by cell" is therefore false, and
     `S2`/`S3` also contradict L109–110's "Nodes sharing an ordinal are mutually digest-independent"
     and §4.1 L160's "render `S2` from `S1` **only**".
  This is exactly prior blocker **`U-1`** ("`S4`→`S2` backward edge; `S2`↔`S3` same-ordinal",
  `ledger.md` L169), whose remediation is recorded as "the `S4`→`S2` backward edge and the
  `S2`↔`S3` same-ordinal pair are removed" (`ledger.md` L262). The `S4`→`S2` half is gone; the
  `S2`↔`S3` half **persists in the frozen bytes**. The ledger's recorded `V-4` `PASS` is a false
  `PASS` of the `MC-5` class the spec claims to eliminate.
- **`V-12` (L701) has no measurement instrument or source.** It requires "`S1`'s field set equals the
  **measured** renderer read set exactly | zero extras, zero omissions". §10.2 L531 asserts "The
  consumed field set is closed and **measured**" but names no instrument, command, renderer path, or
  recorded measurement. §12.2 item 1 (L649) is about the build/sign path consuming `S1` and not
  re-running discovery — it does not measure the renderer read set. (The set itself is correct: I
  independently read `scripts/stage-b-render-entitlements.py` and its consumed keys are exactly the 8
  `roots.*` keys in the stated order, `tool_dependency_roots`, `python_dependency_roots`, and the
  `roots.output` fallback — the §10.2 groups match. But the *spec* supplies no instrument, so `V-12`
  is not evaluable from the spec as written.)
- **§13's preamble (L685–686) claims "Static, deterministic, read-only checks a later reviewer can run
  against this document and the repository."** `V-14` (L703) requires "construct each `P2` trigger in
  turn; each forces B1"; `V-15` (L704) requires demonstrating `OWNER_RULING_AMBIGUOUS` **reachability**;
  `V-16` (L705) requires `S5`/`S6` to "resolve by `P11`'s external arm". These are behavioural tests
  over a resolver and a generation instance. §12.3 L667–669 measures that no production resolver
  exists ("`derive_stage_b_v3_verdict` … has no production caller"), and `docs/gates/gate0/rulings/`
  does not exist in the repository, so no `S5`/`S6` instance exists. `V-14`/`V-15`/`V-16` are not
  static read-only checks on this document today.
- **§14 RC-D (L727) claims `V-7`, `V-10` and `V-11` "make the corresponding *structural* closures
  mechanical"**, but `V-11` is unsatisfiable (§3.2) and `V-7` (L696) expects "every node has … ≥1
  **named** consumer (a predicate, or a governed boundary check such as the sign boundary)" while
  `S13`'s only consumer is "the retention and audit surface" (L103) — neither a predicate nor a
  governed boundary check. `V-10` passes (§9.2's 15 fields each name an existing predicate).
  `V-17`'s set-difference instrument exists (L706) and, per its "complement empty, **or reported**"
  expected result, is disclosure-honest rather than falsifiable — which is defensible in isolation,
  but it cannot carry the "mechanical structural closure" claim on its own.
- §14.1's honest items are genuinely honest: `MC-3`'s row says "**enforcement is pending `§12.2`**"
  (L736), not "Closed"; §11.2 refuses the single-stage invariant. No overclaim there.

**Classification: `LOCAL_SPEC_DEFECT`** (instrument/citation corrections).

---

## 5. Remaining scope items (positive and negative)

- **Raw host discovery is not retained as evidence — CONFIRMED.** §10.3 L550–551: "Raw
  `host-discovery.json` is **NOT** a tracked Generation-B evidence artifact and is **NOT** required
  as byte-exact package content"; L555 "It may exist as **ephemeral/local diagnostic evidence**";
  L556–557 the renderer must consume frozen `S1`. `S1`'s field table (§10.2 L533–539) has "**three
  groups, and nothing else**" and L539–541 states `S1` carries "**no** digest, copy, or fingerprint
  of the raw discovery bytes". The prior `S1` diagnostic row (U-16/R4-B1) is gone.
- **`S1` == the renderer-consumed field set — CONFIRMED on substance.** Independently measured from
  `scripts/stage-b-render-entitlements.py` `render()`: exactly the §10.2 set, and no `signing` read.
  (The spec's own instrument is missing; see §4.2.)
- **No human-readable CN/email/personal value appears in the *spec text* — CONFIRMED.** The privacy
  scan hits only field-class names; §10.3 L561–562 records the historical finding by reference and
  copies no personal value. This is a spec-text property, distinct from the retention rules of §10.4,
  which as written can admit the DR form (blocker B).
- **`S4`'s fields are "justified and consumed" — PARTIAL.** Bundle id / team id / cert-subject digest
  are consumed by `P18` (L294–295). The designated-requirement **form** is not opaque, so the
  "derived opaque values" characterisation (L569) is false for that one field.
- **Historical mapping coverage — CONFIRMED.** §14 covers `RC-A`…`RC-E` (L722–728); §14.1 covers
  `MC-1`…`MC-5` and `N-12` (L732–739); §14.2 lists named residuals (L741–749). All identifiers mean
  what the source audit says.
- **§15 size discipline — CONFIRMED.** 774 lines is inside the 500–800 target and under the 900
  ceiling; no 227-row matrix, transcripts, or owner-decision texts are embedded.

---

## 6. MATERIAL BLOCKERS

| # | Spec lines | Finding | Classification |
|---|---|---|---|
| **FR4-B1** | §10.3 L552 vs L553–554; §10.2 L542–543; §13 `V-13` L702; §7.1 L317; §4.4 L222 | **Ledger loophole.** L552 forbids any raw-discovery digest in *any* tracked artifact; L553–554 permits "the generation's ledger" to record one, and the spec treats the run ledger as a tracked artifact (L222, L317, L767–768). Contradicts §10.2 L542–543 and makes `V-13` unsatisfiable. This is the retention path `C-3`/`OD-C1`/`U-16` exist to close. | `LOCAL_SPEC_DEFECT` |
| **FR4-B2** | §10.4 L569–571 vs L572–573; `P18` L295; §10.3 L558–559; `V-12` L701 | **Signing identity vs the hard prohibition.** `S4` retains the designated-requirement *form*, which commonly embeds the human-readable CN/personal name; the same subsection forbids exactly that. The team identifier is retained by §10.4 L569–570 while §10.3 L558 and `V-12` L701 forbid/exclude it or treat it as a privacy field. `P18`'s "No human-readable common name participates" is false for the DR form. | `LOCAL_SPEC_DEFECT` |
| **FR4-B3** | §3.1 L93; §4.2 L194–195 vs §4.3 L199, L208–209; §4.1 L160; `V-4` L693; `ledger.md` L262 | **`V-4` not evaluable and already falsified; `U-1` not closed.** `S3`'s cell names `S2` as consumer, both ordinal 2 ⇒ `V-4`'s `ord(consumer) > ord(consumed)` fails ⇒ expected "zero violations" is false; most cells name non-artifacts with no ordinal. The ledger records `V-4` "PASS" and claims the `S2`↔`S3` pair removed — the frozen bytes retain it. | `LOCAL_SPEC_DEFECT` |
| **FR4-B4** | §6 L294 (`P17`), L296 (`P19`); §11.1 L583, L587, L590, L591, L592, L608, L609, L619–621; §12.2 L650; `V-11` L700 | **`V-11` unsatisfiable and the 31-code claim false.** `P17` has no code (spec/plan mismatch, empty `authority`); `P19`'s is explicitly declined (L619–621) while `V-11` demands zero gaps. `ABSENT`/`AMBIGUOUS` both own zero candidates (L587/L591; §12.2 L650 lists both). `NOT_PRIOR`/`SCOPE_MISMATCH` are excluded by `P1`'s candidate filter (L278) with no reachability justification. `BASELINE_ANCHOR_NOT_APPLIED` is unbound (occurs only at L608); `TARGET_SAFETY_NOT_VALIDATED`'s "target-safety result" is defined nowhere (L163/L609). | `LOCAL_SPEC_DEFECT` |
| **FR4-B5** | §13 preamble L685–686; `V-12` L701; §10.2 L531; `V-14` L703; `V-15` L704; `V-16` L705; §12.3 L667–669; §14 L727 | **Verification instrument overclaim.** `V-12` requires equality with a "measured" renderer read set but the spec names no instrument/source. §13 claims static read-only checks while `V-14`/`V-15`/`V-16` require a resolver and an `S5`/`S6` instance that §12.3 measures as non-existent. §14 RC-D's "mechanical structural closures" rest on `V-11` (unsatisfiable) and `V-7` (fails for `S13`, L103/L696). | `LOCAL_SPEC_DEFECT` |

No blocker requires a new node, stage, or commit; the architecture is not implicated. All five are
document defects, but they include a false recorded `PASS` (`V-4`) and a contradicted privacy
guarantee, so they are material to the record-honesty and privacy guarantees the spec claims.

---

## 7. U-CLOSURE (U-1…U-19, re-derived from the final bytes)

| U | Prior defect | Final-text evidence | Status |
|---|---|---|---|
| `U-1` | §3.1 cells contradict §4.3 ordinals (`S4`→`S2` backward; `S2`↔`S3` same-ordinal) | `S4`→`S2` removed (L94), but L93 `S3` consumed by `S2` + L194–195 with both at ord 2 (L199) persists; `V-4` (L693) fails | **NOT_CLOSED** |
| `U-2` | `S7` SHA recorded three incompatible ways | L315–318 single rule; L97, L192–193, L220–222 consistent | CONFIRMED_CLOSED |
| `U-3` | Stale `N7a`/`N7b`/`N7c` | grep: zero `N7[abc]`; §2.2 L75, §3.1 L100, §4.2 use `N6a`–`N6c` | CONFIRMED_CLOSED |
| `U-4` | §11.1 heading "18 codes", table has 26 | L583 now "31 codes", 31 rows counted; §3.4 L145 = 31 | CONFIRMED_CLOSED (the heading's added "one per semantically distinct" clause is new — FR4-B4) |
| `U-5` | "`S7`'s ancestor commit SHA" forward reference | L193 `S10` carries `S0`'s SHA; L310 `parent` is `S0`'s commit | CONFIRMED_CLOSED |
| `U-6` | Producer-owned `S3` elects the ruling | L278 `P1`, L280 `P3`, L421–425, L434–439 echo + verifier enumeration + `OWNER_RULING_AMBIGUOUS` | NOT_IN_SCOPE (authority; R2) |
| `U-7` | Branch selection triplicated, no coherence predicate | `P1` L278 names `od_1_reading`; `P14` L291 | NOT_IN_SCOPE (authority; R2) |
| `U-8` | Expired/revoked: no field/instant/consumer/code | `decision` L404; `P15` L292; `OWNER_RULING_NOT_EFFECTIVE` L593 | NOT_IN_SCOPE (authority; R2) |
| `U-9` | `P5` replay: no consumption record/code | `P5` L282 records in `S10`/`S11`; `OWNER_RULING_ALREADY_CONSUMED` L594 | NOT_IN_SCOPE (authority; R2/R3) |
| `U-10` | `OD-1(b)` allowlist closure a "may" | `P16` L293 "normative, not optional"; `ENTITLEMENT_ALLOWLIST_VIOLATION` L606; §9.4 item 4 L459–461 | NOT_IN_SCOPE (security; R2/R3) |
| `U-11` | `OPEN-B2` decided in the weaker direction | §9.8 L504–511; §12.2 item 10 L658 | NOT_IN_SCOPE (owner/authority; R2) |
| `U-12` | `S8`/`S9` not bound to the built artifact | `P9` L286 derives the path from `S3`/`N4`; §12.2 item 3 L651 | NOT_IN_SCOPE (security; R3) |
| `U-13` | `N8` not mechanically checkable | §12.2 L647–658, 10 rows each with machine check + expected (item 2's expectation is ambiguous — FR4-B4) | CONFIRMED_CLOSED |
| `U-14` | Retention audit weakened; two-branch rule dropped | §7.4 L352–359 two-branch rule with `git ls-files --error-unmatch` check | CONFIRMED_CLOSED |
| `U-15` | `I-10`: unconsumed `authority`/`applicable_spec`/`applicable_plan`; `P5`/`P12` codeless; second identity concept | `P17` L294 consumes them; codes L594/L598; `P12` L289 "One identity concept, one code"; `V-10` L699 | CONFIRMED_CLOSED (new `P17`-code gap is FR4-B4) |
| `U-16` | `S1`'s raw-discovery digest defeats §10.3; collides with §7.4/`P11` | `S1` diagnostic field deleted (§10.2 L533–541 "three groups, and nothing else"); **but** §10.3 L553–554 newly permits the tracked ledger to record one | **NOT_CLOSED** (S1 half closed; tracked-ledger half open) |
| `U-17` | `OD-C1` field class not excluded; `SIGNING_IDENTITY_DRIFT` consumes a human-readable leaf CN | §10.4 L569–575 derived values + prohibition + `P18`; **but** the designated-requirement form and team identifier remain tracked | **NOT_CLOSED** |
| `U-18` | §14.1 `N-12` disposition asserted, not structural | `P12` L289 one term; `GENERATION_IDENTITY_COLLISION` L598; §14.1 L739 | CONFIRMED_CLOSED (note: `N2`'s fails-closed cell L160 omits the code — non-blocking) |
| `U-19` | `MC-4`/`RC-D` cite a missing instrument; `V-9` an `MC-5`-shaped claim; `roots.output` unnamed | `V-17` L706 set-difference instrument; `V-9` L698 now a row count, `V-10` L699 field-consumer check; §10.2 L537 names `roots.output` | CONFIRMED_CLOSED (the instrument's structural-closure claim still overreaches — FR4-B5) |

Summary: **3 NOT_CLOSED (`U-1`, `U-16`, `U-17`)**, 9 CONFIRMED_CLOSED, 7 NOT_IN_SCOPE (authority/
security, owned by R2/R3) — as they touch privacy / completeness / record-honesty.

---

## 8. NON-BLOCKING COMMENTS

1. **`N2` fails-closed cell omits `GENERATION_IDENTITY_COLLISION`.** §4.1 L160 lists only
   `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS`, while §11.1 L598 evaluates the code at `N2`
   and `U-18`'s minimal correction asked for it to be added there. §11.2 permits many-to-many stage
   evaluation, so this is a bookkeeping omission, not a contradiction.
2. **Ledger/spec identifier drift for the new set-difference check.** `ledger.md` L187 says the
   instrument was "added as `V-18`"; in the final spec it is `V-17` (L706) and `V-18` (L707) is the
   historical-mapping check. The spec's own §14 L727 cites `V-17` correctly; only the ledger is stale.
3. **`V-16` should be conditioned on an instance.** No `S5`/`S6` exists (`docs/gates/gate0/rulings/`
   absent), so `V-16` is currently vacuous; state "when an instance exists" rather than an
   unconditional expected result.
4. **§13's `V-21` (L710) can only check the four authorities whose blobs §1.1 lists.** The
   architecture-reset review (L29, no blob) and `COORDINATOR_STATE.md` (L32) are asserted
   byte-unchanged without a digest to compare against.
5. **§15 L760–761 ("must not add a node or a failure code without naming what it replaces") binds
   future revisions only.** The current 31 codes vs `LANE-E`'s measured 14-code minimum
   (`LANE-E-minimality-yagni.md` L459, L905) has no per-code replacement analysis in the spec; the
   ledger names only the 5 newly added codes.
6. **`COORDINATOR_STATE.md` was not read for this lane** (outside the assigned source set); no
   privacy/completeness claim here depends on it.

---

## 9. Scope / activity attestation

REVIEW_ONLY. Wrote exactly one file (this memo). No `git add`/`commit`/`checkout`/`stash`/`reset`/
`clean`, no branch or worktree change. Did not modify the spec, any audit, contract, plan, code,
script, test, schema, `COORDINATOR_STATE.md`, or `main`. No remediation, implementation, plan, probe,
network/provider inference, model download, dependency install, protected media, or nested
delegation. No personal value (name, email, certificate CN, or user home path) was transcribed into
this memo or into any command output quoted here.
