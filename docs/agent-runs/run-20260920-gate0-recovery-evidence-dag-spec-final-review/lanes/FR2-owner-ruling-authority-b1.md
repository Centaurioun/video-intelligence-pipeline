# FR2 — FINAL-REVIEW lane: owner-ruling / authority / B1

Lane `FR2` · run `run-20260920-gate0-recovery-evidence-dag-spec-final-review` · **REVIEW_ONLY**.
Scope: owner-ruling contract (`P1`–`P5`, `P14`, `P15`, `P17`), §9, §11.1 owner-ruling codes, §12.2 prerequisites 2/8/10.
Read-only. No owner decision taken. No git write, no remediation, no implementation, no probe.

## 1. VERDICT

**`VERDICT: FR2_BLOCKED`**

Nine material blockers (§4). The fail-**closed** direction is largely right: absent, unresolvable,
digest-mismatched, not-effective and branch-conflicting rulings do drive `OD-1(a)`/B1, and no
owner-node *value* field can suppress B1. But the spec's load-bearing claim — "exactly one admissible
candidate" resolved from an enumerated candidate universe — is **not implementable as written**, the
default security state has **no representable lifecycle**, and `§9.8`'s `STANDING` prohibition is
**contradicted by `P1`'s own text**. Three of the nineteen accepted prior blockers that touch this scope
(`U-6`/`U-10`/`U-11`) are not closed.

## 2. Subject identity and model verification (mandatory first action)

| Item | Required | Observed | Match |
|---|---|---|---|
| `git rev-parse HEAD` | `865bc9fd778ff554a3c7c16b0ec28027627f7dae` | `865bc9fd778ff554a3c7c16b0ec28027627f7dae` | YES |
| Branch | — | `controller/gate0/portfolio-v1` | — |
| Blob (`git hash-object`) | `33278b3b60f2a918cf8143a41503a16d08d0e675` | `33278b3b60f2a918cf8143a41503a16d08d0e675` | YES |
| sha256 (`shasum -a 256`) | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | YES |
| Line count (`wc -l`) | 774 | 774 | YES |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | YES |

**Model / reasoning actually run under: `deepseek-flash`, reasoning effort `high`.** Verified from the
runtime configuration read at `/Users/yusuf/.dsh/settings.yaml`:

```
agent-default-model:
  provider: deepseek-official
  model: deepseek-flash
  reasoningEffort: high
```

All line numbers below are 1-based lines of the frozen 774-line subject at the verified blob.
`P1`=278, `P2`=279, `P3`=280, `P4`=281, `P5`=282, `P8`=285, `P14`=291, `P15`=292, `P16`=293, `P17`=294.

---

## 3. Per-check findings and hypothesis verdicts

### H-A — Deduplication / candidate-universe identity. **VERDICT: CONFIRMED (defect).**

`P1` (:278) defines the domain as: *"From the **authority reference** (a normative constant naming a
tracked authority path), enumerate **every** ruling artifact that (i) is at that path in some commit
**strictly prior to `S0`**, and (ii) admits this generation by `scope` … Require **exactly one**
admissible candidate."* §9.2 (:421–422) restates it: *"The candidate domain of `P1` is every ruling at
the authority path in any commit strictly prior to `S0`."*

- **No identity or dedup rule exists anywhere in the 774 lines.** A full-document scan for
  `dedup|de-dup|distinct|unique|one per|appearance|occurrence|by blob|byte-unchanged|unchanged blob`
  returns only: `policy_decision_id` "unique ruling identity" (:399, and no consumer uses it to
  deduplicate a candidate set), `P12` generation identity (:289), `OUTPUT_ROOT_AMBIGUOUS` "no unique
  recorded source" (:600), "uniquely admissible" (:425, :455), and `V-15` (:704). **None of these is a
  candidate-identity rule.** There is no rule keyed by blob, by `policy_decision_id`, by
  `(path, commit)`, or by any canonical-commit selection.
- Consequently the candidate count is over `(path, commit)` **instances**. A ruling that persists
  byte-unchanged across `n` ancestor commits is enumerated `n` times, so a single ruling in any realistic
  history yields `n > 1` candidates ⇒ `OWNER_RULING_AMBIGUOUS` ⇒ *"fail closed and force `OD-1(a)`
  (B1 mandatory)"* (:278) — **permanently**, for every generation, including one whose owner ruling reads
  `a`. "Exactly one admissible candidate" is therefore **unsatisfiable** for realistic history, and
  `OD-1(b)` is unreachable.
- The alternative dedup-by-blob reading is also incomplete: `P1` then requires *"the blob and commit
  resolve; the `sha256` of the bytes at that commit-path equals the recorded digest"* (:278) — but with
  `n` commits carrying that blob, **no rule selects which commit is `c`**, so the candidate's commit,
  and hence the digest subject, is undefined. Under that reading the generation's own recorded
  `commit_id` (:432) becomes the de facto tie-breaker, which **is** a residual producer-election channel
  — directly contradicting the "echo" claim (:421–439) and `P2`'s *"No generation-authored field can
  select the weaker branch"* (:279).
- **No multi-ruling precedence rule exists either.** A scan for `precedence|takes priority|latest
  ruling|most recent` returns nothing, and §9.6 (:489) states *"Resolution must be **total**: exactly one
  candidate ruling, or a fail-closed stop."* Therefore any history containing two distinct ruling
  artifacts (e.g. a ruling and its successor named by `supersedes`) can never resolve — so the
  `supersedes`/`superseded_by` machinery cannot be exercised by `P1` at all. Deletion is equally
  unhandled: a ruling added and later removed still satisfies *"is at that path in some commit"* (:422)
  and remains a permanent candidate.
- **`supersedes` / `superseded_by` are claimed-consumed but consumed by nothing.** §9.2 (:409) declares
  them `Required = yes (may be none)`, `Consumed by = P1, P4`. `P1`'s stated check list (:278) is exactly:
  blob/commit resolve · digest equality · `applicable_spec`/`applicable_plan` equality · `authority`
  recorded · `od_1_reading` in vocabulary · `decision = ALLOW` · `expires_at` future. **No `supersedes`
  or `superseded_by` check.** `P4` (:281) reads in full: *"An owner act that changes a predicate input
  **after `S7`** does **not** retarget this generation. It invalidates the anchor, and the **only lawful
  response is a new generation with a new anchor**. The branch-selection field's only permitted writer is
  the pre-build freeze"* — **no `supersedes`/`superseded_by` check.** §9.4(2) (:456–457) requires `S6` to
  carry *"an explicit `supersedes` naming the original ruling"*, and `P10` (:287) checks only that the
  delta resolves to `S6` — never that `S6.supersedes == S5.policy_decision_id`. This violates the spec's
  own `I-10` (:262: *"Every normative field is consumed by a predicate, or it is not normative. A
  declared-but-unconsumed field is indistinguishable from an absent one and is a defect"*) and the
  `OD-1(b)` prerequisite §9.4(2). `V-10` (:699) cannot catch it, because its stated method only requires
  the `Consumed by` **cell** to be non-empty and to name an existing predicate — both true here. The whole
  `S6 → S5` supersession link is unverified.

### H-B — Zero-candidate code overlap. **VERDICT: CONFIRMED (defect).**

- `OWNER_RULING_ABSENT` (:587): *"no ruling resolvable from the authority ref for this generation"*.
- `OWNER_RULING_AMBIGUOUS` (:591): *"zero, or more than one, admissible candidate ruling exists (`P1`)"*.
- §11.1's header (:583) claims *"**31 codes, one per semantically distinct fail-closed condition**"*.
- The two expectations disagree: §12.2 prerequisite 2 (:650) says *"0 ⇒ `OWNER_RULING_ABSENT`/`AMBIGUOUS`"*
  (two codes admitted for one input), while `V-15` (:704) says *"0 and ≥2 candidates both fail closed |
  `OWNER_RULING_AMBIGUOUS` reachable"* (one code). Zero candidates therefore maps to **two overlapping
  codes with two different, mutually inconsistent normative expectations**. The "one per semantically
  distinct fail-closed condition" clause is falsified for the zero case, and §3.4's *"Distinct failure
  codes | **31**"* (:145) is a pure row count that cannot detect the overlap. `V-9` (:698) likewise only
  compares counts (31 = 31), so no check can detect it.

### H-C — Dead codes `OWNER_RULING_NOT_PRIOR` and `OWNER_RULING_SCOPE_MISMATCH`. **VERDICT: CONFIRMED (dead as written).**

- `OWNER_RULING_NOT_PRIOR` (:590): *"the ruling commit is not a strict ancestor of `S0`"*.
  `OWNER_RULING_SCOPE_MISMATCH` (:592): *"scope names neither this generation nor an admitted `STANDING`
  ruling"*.
- Under `P1`'s stated domain, filter (i) (:278) already excludes every commit that is not *"strictly prior
  to `S0`"*, and filter (ii) already excludes every artifact that does not *"admit this generation by
  `scope`"*. A non-prior or non-scope-matching artifact is therefore **filtered out before it becomes a
  candidate**; it produces *fewer* candidates, never a candidate that fails these checks. So neither code
  can ever fire under the stated algorithm.
- The historical source confirms the orphaning: the architecture-reset review's reference-based predicate
  did reach them — review `R1` (*:364*) *"its commit is a **strict ancestor** of `H`"*, review N3 (*:308*)
  fails closed on *"not strictly prior to `H`, scope-mismatched"*. The `U-6` remediation replaced
  reference-resolution with **enumeration**, which is precisely what removes the reachable path to these
  two codes while leaving the codes in the vocabulary.
- **No explicit justification of their unreachability exists.** The only post-table note (:619–621)
  justifies the *absence* of `ANCHOR_DIGEST_NOT_RECORDED`, not the unreachability of these two.
  A scan for `reachab` in the whole document returns only `P5`'s generation enumeration (:282),
  §9.3's ancestry clause (:429), and `V-15`'s expected cell (:704). `V-11` (:700) checks only the
  predicate→code direction (*"every `MACHINE` predicate's failure condition appears in §11.1"*); **no
  `V`-check tests code→condition reachability**, so dead codes are structurally undetectable here. Two of
  the 31 codes name conditions that cannot occur, against the header's "one per semantically distinct
  fail-closed condition" and against §3.4's count-as-completeness framing.

### H-D — "No valid ruling" vs the node table; `N1` vs `P2`; `P17` coding. **VERDICT: CONFIRMED (defect).**

1. **The node table has no representation of "no valid `S5`".** §3.1 declares only `S6` conditional:
   (:112) *"`S6` is **conditionally present**: it exists if and only if the resolved branch is `OD-1(b)`.
   **Always-present node count = 13. Declared node count = 14.**"* Since 14 − 1 (`S6`) = 13, **`S5` is
   unconditionally present and always present**. But `P2` (:279) and §9.4 (:446–450: *"NO VALID RULING →
   `OD-1(a)`-equivalent fail-closed behavior → B1 MANDATORY"*) both describe the case where no valid
   ruling exists. There is no node, state, or value for that case — yet (:95) `S5`'s consumers are
   *"the branch resolver, the `S3` echo target, `S11`, `S12`"*, all of which require an `S5`. Likewise
   (:93) `S3` unconditionally contains *"the **echoed** ruling reference"*, and §9.3 (:436) says *"The
   generation's recorded reference is an **echo** of that resolution"* — with no defined value when
   resolution fails.
2. **`N1`'s "fails closed" contradicts `P2`'s continue-and-apply-B1.** §4.1's `N1` row (:159) is
   *"Reference the external `S5` … | `S4` | `OWNER_RULING_*`"* under the column header *"Fails closed
   on"* (:156). If `N1` fails closed, it aborts — and `N1` is the stage that writes `S4`, so the anchor
   `S7`, the build `N4`, the extraction `S8` and the B1 predicate `P8` (:285, stage `N5`) can never
   occur. B1 can therefore never be evaluated on the default path, contradicting `P2` (:279, *"⇒
   `resolved_branch := OD1_RETAIN` ⇒ **B1 mandatory**"*) and §9.4 (:447–449). If instead "fails closed"
   is read as "forces the `OD-1(a)` branch and continues", then (:159)'s column entry is a misnomer and
   the product is a generation that proceeds *without* its always-present `S5` node. **Both readings
   defeat the model: one makes B1 unreachable, the other falsifies §3.1's always-present count.**
3. **`P17`'s failure condition has no failure code.** `P17` (:294): *"`applicable_spec` and
   `applicable_plan` must equal the `S3` blobs of this generation, and `authority` must be non-empty …"*,
   kind `MACHINE`. A full inventory of §11.1 (:587–617, exactly **31** data rows counted) contains **no**
   applicability/authority code: the `OWNER_RULING_*` family is ABSENT, UNRESOLVABLE, DIGEST_MISMATCH,
   NOT_PRIOR, AMBIGUOUS, SCOPE_MISMATCH, NOT_EFFECTIVE, ALREADY_CONSUMED, BRANCH_CONFLICT,
   SUPERSEDED_AFTER_FREEZE, SUPERSESSION_INCOMPLETE. `P1` folds a spec/plan mismatch into *"any failed
   check ⇒ … force `OD-1(a)`"* (:278) with no code; `authority` emptiness has no code at all. This is a
   direct `V-11` (:700, *"zero gaps"*) violation, so `V-11`'s expected cell is unachievable. The same
   gap covers `P1`'s *"`od_1_reading` is in the closed vocabulary"* failure and `P2`'s *"stale"* trigger
   (:279) — "stale" appears as a trigger only and matches no §11.1 code (scan for `stale` returns
   :279, :282, :289 only).

### Required verdicts on the remaining named sub-checks

| # | Check | Verdict | Evidence |
|---|---|---|---|
| 1 | Generation cannot elect the ruling | **NOT ESTABLISHED** | The value-level echo is real (:278, :280, :421–439), **but** (a) the generation identity that `P1`(ii) compares against is producer-authored and written at `N2` (`S3` :93; `P12` :289) while `P1` is evaluated at **`N1`** (:278), one stage *earlier*; (b) `P12` constrains only *uniqueness*, never provenance; so a producer can label the generation with an identity that a pre-`S0` generation-scoped ruling names, electing that ruling's branch without any owner intent for this generation — the `MC-3` E-i election class. Closable only by binding the identity before `N1`, which the spec does not do. |
| 2 | Candidate universe is deterministic | **NO** | `scope` is declared as the literal union `generation_id \| STANDING` (:403, :416) — a *type* token — yet `P1`(ii) (:278) requires *"`generation_id` equal to this generation's identity"*, an equality that token can never satisfy. The field that actually carries the identity, `generation_applicability` (:411, *"the generation identity, or `STANDING`"*), is **never named in `P1`**. Two required fields, same union, neither authority — `P1`'s filter (ii) is not mechanically evaluable as written. Compounded by the absent dedup rule (H-A). |
| 3 | Exactly-one resolution is actually implementable | **NO** | H-A: `(path,commit)` instances make it unsatisfiable; blob-dedup leaves the candidate commit undefined. |
| 4 | Same historical ruling not counted once per ancestor commit | **NO — it is** | No dedup rule exists (H-A). |
| 5 | Duplicate appearances / unchanged blobs cannot create accidental ambiguity | **FALSE — they can** | Same ruling across `n` commits ⇒ `n` candidates ⇒ `OWNER_RULING_AMBIGUOUS` (:591). |
| 6 | Generation-scoped ruling semantics coherent | **NO** | `scope` token vs identity equality (:403 vs :278); duplicate semantics in `generation_applicability` (:411); `P1` evaluated at `N1` before the identity exists at `N2`; `expires_at` "absent means no expiry only when `scope = STANDING`" (:402) presupposes `STANDING` validity that §9.8 (:509) forbids. |
| 7 | `STANDING` treatment coherent | **NO — directly self-contradictory** | `P1`(ii) (:278) *admits* *"an explicitly typed `STANDING`"* as a candidate; `OWNER_RULING_SCOPE_MISMATCH` (:592) speaks of *"an admitted `STANDING` ruling"*; `scope ∈ {generation_id, STANDING}` (:416) and (:402)/(:411) give `STANDING` operative semantics; `P5` (:282) says *"A `STANDING` ruling is **not** exempt (§9.8)"*. **`§9.8` (:508–509) says the opposite**: *"only generation-scoped rulings are admissible; a `STANDING` ruling fails `P1` and therefore forces B1"*, and §12.2#10 (:658) expects *"a `STANDING` ruling is rejected by `P1`"*. A resolver implementing `P1` literally **admits** `STANDING`; the prohibition is unenforceable as written. |
| 8 | Zero-candidate behavior has exactly one deterministic meaning | **NO** | H-B: `ABSENT` (:587) and `AMBIGUOUS` (:591) both cover zero; §12.2#2 (:650) vs `V-15` (:704) disagree. |
| 9 | B1 unavoidable when no valid ruling exists | **PARTIALLY / not mechanized** | Direction is correct in `P2` (:279) and §9.4 (:446–450), but `N1`'s abort reading makes B1 unreachable (§H-D.2); two `P2` triggers (`not-prior`, `scope-mismatched`) are dead (H-C); two (`stale`, `superseded`) have no code; the producer-identity channel (row 1) can elect a ruling instead. |
| 10 | `OD-1(b)` cannot be reached without external authority | **HOLDS in the negative direction; constructibility NOT established** | §9.4 (:452–464) requires an external uniquely-admissible effective ruling + `S6` with its own `policy_decision_id` + a verifier-computed delta + normative `P16` closure + the C² revision; no generation-authored field alone reaches it. **But** `S6`'s home is unspecified while `P11` (:288) places *"an external owner artifact (`S5`/`S6`) at the authority reference"* and §9.1 (:382) fixes *"one home only"* — so either `S6` sits at the authority path and `P1`'s enumeration counts it as a second candidate (⇒ `AMBIGUOUS` ⇒ B1, `OD-1(b)` unreachable), or its home is undefined. Plus H-A/H-B/H-D.2 and `P16`'s undeclared key set (Blocker B-5). |
| 11 | Ruling replay correctly handled | **PARTIALLY** | `P5` (:282) now defines the record (*"recorded in `S10` and in `S11`"*) and the code exists (`OWNER_RULING_ALREADY_CONSUMED` :594), so `U-9`'s literal ask is met. Residual: `S10`/`S11` are **producer-owned** (:100, :101) and nothing binds their recorded `policy_decision_id` to the verifier, so `P5`'s anti-replay conclusion is satisfied by producer-authored bytes — an `I-7` (:259) exposure. Non-blocking here. |
| 12 | Post-freeze supersession correctly handled | **PARTIALLY** | `P4` (:281) states the rule and `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` (:596) exists at `N5`. **But** the code's detection domain is undefined: `P1` enumerates only commits *strictly prior to `S0`* (:278, :422), so a "later ruling" is outside that domain and no other enumeration is stated. The `P4`→code mapping is also partial (the code covers only *"a later ruling supersedes"*, while `P4` covers any owner act changing a predicate input), and `P4`'s prescribed remedy (a new generation with a new anchor) differs from `P2`'s default (`B1`), with no code for the `P4` abort. |
| 13 | `P15` revocation dereferencing | **STATED, under-specified** | `P15` (:292): *"`revocation_ref` is dereferenced: if it names a revocation that exists at or before `N5`, the ruling is ineffective"*; field requires it (:410) and `P15` is named as consumer. But the revocation artifact's path/schema is undeclared, and if a revocation lives at the authority path it becomes a `P1` candidate (same collision as `S6`). |
| 14 | `P14` token coherence | **COHERENT** | (:291) constrains all three branch fields (`od_1_reading = a ⇔ baseline_policy = RETAIN_AND_APPLY`; `= b ⇒ SUPERSEDED ∧ supersession_permitted = YES`); failure covered by `OWNER_RULING_BRANCH_CONFLICT` (:595, *"or `P14` coherence fails"*). `U-7` closed. |

---

## 4. MATERIAL BLOCKERS

### B-1 — No candidate-identity/dedup rule and no multi-ruling precedence: "exactly one admissible candidate" is unsatisfiable. `ARCHITECTURAL_DEFECT`
**Lines:** 278, 421–425, 489–490, 432, 409, 456–457, 287, 262, 699.
**Why material:** `P1` (:278) enumerates *"**every** ruling artifact … at that path in some commit
strictly prior to `S0`"* and requires *"**exactly one**"*. No rule anywhere deduplicates a byte-unchanged
ruling across ancestor commits, selects the candidate's canonical commit, or gives precedence between two
distinct historical rulings (no `precedence`/`latest` rule exists). The result is a **total** resolver
failure: one ordinary ruling ⇒ `n` candidates ⇒ `AMBIGUOUS` ⇒ forced B1 forever; two rulings ⇒ the same.
`OD-1(b)` — and therefore the entire owner-ruling contract — is unreachable, and `supersedes`/
`superseded_by` (:409) can never be exercised because any successor ruling is a second candidate. This
is not a cell typo: it is the resolution model itself. It also breaks the `OD-1(b)` prerequisite §9.4(2)
(:456–457), because nothing verifies `S6.supersedes == S5.policy_decision_id` (`P10` :287 checks only
resolution to `S6`), and it violates `I-10` (:262) for `supersedes`/`superseded_by` while `V-10` (:699)
mechanically passes them.

### B-2 — The default security state ("no valid ruling") has no representable lifecycle; `N1` "fails closed" contradicts `P2`/§9.4. `ARCHITECTURAL_DEFECT`
**Lines:** 93, 95, 112, 141, 159, 156, 279, 446–450, 278, 285.
**Why material:** §3.1 declares only `S6` conditional and states *"Always-present node count = 13"*
(:112), so `S5` is always present (:95), and `S3` unconditionally carries *"the echoed ruling
reference"* (:93). The spec simultaneously requires that generation continue with **no valid ruling**
(:446–450, :279) and apply B1. Both the node table and `S3` lack any value for that case, and `N1` —
declared under the column *"Fails closed on"* (:156) with `OWNER_RULING_*` (:159) — is the stage that
writes `S4`; aborting it makes `S7`/`N4`/`S8`/`P8` (B1's own predicate, :285) impossible. The guaranteed
fail-closed fallback is therefore not represented by the 14-node/9-stage model, and `P2`'s absolute
claim (*"**No generation-authored field can select the weaker branch**"*, :279) rests on a state the
model cannot produce.

### B-3 — `STANDING` is simultaneously admitted and forbidden; §9.8's ban is unenforceable against `P1`. `LOCAL_SPEC_DEFECT`
**Lines:** 278, 592, 402, 411, 416, 282, 504–511, 658, 509.
**Why material:** `P1`'s candidate filter explicitly admits *"an explicitly typed `STANDING`"* (:278);
`OWNER_RULING_SCOPE_MISMATCH` (:592) refers to *"an admitted `STANDING` ruling"*; `STANDING` is given
operative field semantics (:402, :411) and a vocabulary slot (:416); `P5` (:282) treats it as consumable.
§9.8 (:508–509) says *"only generation-scoped rulings are admissible; a `STANDING` ruling fails `P1`"*,
and §12.2#10 (:658) expects it *"rejected by `P1`"*. A literal implementation of `P1` **admits**
`STANDING`, i.e. the exact fail-open direction §9.8 claims to refuse (`OPEN-B2`) survives in the
normative text. `U-11` is not closed.

### B-4 — Zero candidates has two overlapping codes, and two codes are dead: §11.1's "one per semantically distinct condition" and `V-11`/`V-15` are falsified. `LOCAL_SPEC_DEFECT`
**Lines:** 583, 587, 591, 590, 592, 650, 704, 700, 619–621, 145.
**Why material:** `OWNER_RULING_ABSENT` (:587) and `OWNER_RULING_AMBIGUOUS` (:591, *"zero, or more than
one"*) are not semantically distinct for the zero case, and the two normative expectations disagree
(§12.2#2 :650 vs `V-15` :704). Independently, `OWNER_RULING_NOT_PRIOR` (:590) and
`OWNER_RULING_SCOPE_MISMATCH` (:592) cannot fire under `P1`'s declared domain because filters (i)/(ii)
(:278) exclude those artifacts before candidacy — matching the review's reference-based model
(review :308, :364) that the `U-6` remediation replaced. No explicit unreachability justification exists
(:619–621 justifies only `ANCHOR_DIGEST_NOT_RECORDED`'s absence), and no `V`-check tests
code→condition reachability, so the vocabulary's completeness claim is unverifiable and partly false.

### B-5 — `P16`'s "permitted entitlement keys" constant is never declared: `OD-1(b)`'s only remaining anti-widening control is uncomputable. `LOCAL_SPEC_DEFECT`
**Lines:** 293, 459–461, 606, 656, 285, 269–274.
**Why material:** `P16` (:293) says *"the authority for the permitted key set is the same closed constant
the specification declares for the permitted entitlement keys"*. A document-wide scan for
`permitted|allowlist|entitlement key|key set|allowed key` returns **only references** — `P16` (:293),
§9.4(4) (:459), the code (:606), and §12.2#8 (:656) — and **no declaration** of that set. The only
declared constants are the anchor set (`I-2` :254), the authority path (:382, :434), and B1's baseline
**digest** (`c6e5d058…`, :285) — a digest is not a key set. Since §9.4(4) (:459–461) makes this closure
*"**required, not optional**"* on the branch where B1 is superseded, `OD-1(b)` now has a mandatory
control with no defined authority, so `ENTITLEMENT_ALLOWLIST_VIOLATION` (:606) cannot be deterministically
evaluated. This is exactly the correction `R3` blocker 2 demanded (*"name the allowlist's authority
source"*, R3 :180); `U-10` is not closed.

### B-6 — Producer-owned generation identity is a residual election channel on `P1`'s candidate domain; `P1` runs at `N1` before the identity exists at `N2`. `LOCAL_SPEC_DEFECT` (reopens `MC-3` E-i)
**Lines:** 278, 289, 93, 598, 279, 654.
**Why material:** `P1`(ii) (:278) admits candidates by comparing `scope` *"to this generation's
identity"*, but the identity is recorded in `S3` at `N2` (:93) and governed by `P12` (:289), while `P1`
is evaluated at **`N1`** (:278). `P12` requires only *uniqueness* (:289, :598) and never binds the
identity's provenance, so a producer can choose an identity that a pre-`S0` generation-scoped ruling
names and thereby elect that ruling (and its `od_1_reading`), with no owner intent for this generation.
That is the producer-election class the spec claims to have eliminated; either `P1`'s `scope` test is
unevaluable at its declared stage, or it is evaluable and electable. `P2`'s absolute claim (:279) is
therefore unsupported.

### B-7 — `S6`'s home and its discrimination from `S5` are unspecified, which makes `OD-1(b)` structurally unreachable. `LOCAL_SPEC_DEFECT`
**Lines:** 96, 288, 345, 382, 278, 112, 456, 452–464.
**Why material:** `S6` has *"same reference form as `S5`"* (:96), and `P11` (:288) places *"an external
owner artifact (`S5`/`S6`) at the authority reference"*, while §9.1 fixes *"one home only"* (:382) and
rejects second homes (:386–391). `P1` enumerates *"**every** ruling artifact that … is at that path"*
(:278) with no content-type filter. If `S6` shares that path it is enumerated as a second admissible
candidate ⇒ `AMBIGUOUS` ⇒ B1, so `OD-1(b)` can never be reached (and `S6` exists *"only on the
`OD-1(b)` path"* :112 — circular). If `S6` lives elsewhere, its home is undefined. Either way the
`OD-1(b)` path's constructive reachability is not established, and the same collision applies to
`revocation_ref` (:410, `P15` :292).

### B-8 — `P17`'s failure condition has no §11.1 code, violating `V-11`'s "zero gaps". `LOCAL_SPEC_DEFECT`
**Lines:** 294, 278, 700, 587–617, 145.
**Why material:** `P17` (:294) is `MACHINE` and its conditions are *"`applicable_spec` and
`applicable_plan` must equal the `S3` blobs … and `authority` must be non-empty"*. The 31-row inventory
(:587–617) contains no applicability or authority-emptiness code; `P1` folds a mismatch into
*"any failed check ⇒ … B1"* (:278) with no code. `V-11` (:700) asserts *"every `MACHINE` predicate's
failure condition appears in §11.1 | zero gaps"*, so the spec's own completeness check fails on this
text. The same uncoded class covers `P1`'s closed-vocabulary failure and `P2`'s `"stale"` trigger
(:279, `stale` matches no code).

### B-9 — `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` has no defined detection domain. `LOCAL_SPEC_DEFECT`
**Lines:** 596, 281, 278, 422, 279.
**Why material:** The code (:596) is evaluated at `N5` for *"a later ruling [that] supersedes the
referenced one with no accounting"*, but `P1`'s only declared commit universe is *"strictly prior to
`S0`"* (:278, :422) and no other enumeration is stated for "later". A later ruling is by construction
outside `P1`'s domain, so the check has no inputs; the `P4`→code mapping is also partial (`P4` covers any
owner act after `S7`, the code only superseding rulings), and `P4`'s remedy (*"a new generation with a
new anchor"*, :281) is neither `P2`'s default nor coded. The vulnerability direction is safe (fail
closed), but the check is asserted, not designed.

---

## 5. U-CLOSURE (U-1 … U-19, as they touch owner-ruling / authority / B1)

Derived from the final 774-line bytes, not from the ledger's claim. In-scope `U-n` are U-4 and U-6…U-11,
U-15.

| U-n | Scope relevance | Verdict | Spec evidence |
|---|---|---|---|
| `U-1` consumer cells vs ordinals | NOT_IN_SCOPE | `NOT_IN_SCOPE` | Graph/ordinal defect (`§3.1` vs `§4.3`). |
| `U-2` `S7` SHA stated three ways | NOT_IN_SCOPE | `NOT_IN_SCOPE` | Fixed at :315–318; graph lane. |
| `U-3` stale `N7a`–`N7c` | NOT_IN_SCOPE | `NOT_IN_SCOPE` | :74, :100–102 now use `N6a`–`N6c`. |
| `U-4` §11.1 heading code count | IN_SCOPE (failure vocabulary) | **`CONFIRMED_CLOSED`** | :583 now *"31 codes"*; measured 31 data rows at :587–617; §3.4 :145 declares 31. (The heading's *semantic* clause "one per semantically distinct fail-closed condition" is falsified — see B-4 — but the count itself is closed.) |
| `U-5` "`S7`'s ancestor commit SHA" | NOT_IN_SCOPE | `NOT_IN_SCOPE` | :192–193, :218–219. |
| `U-6` producer-owned `S3` elects the ruling; no domain/ambiguity code | IN_SCOPE | **`SUPERSEDED_BY_NEW_FINDING`** | The echo mechanism **is** present (:421–439, `P3` :280, `OWNER_RULING_AMBIGUOUS` :591), so the *tuple-elects* channel is closed at value level. But the remediation's new enumeration domain has no dedup/identity/precedence rule (B-1) and no computable scope predicate (row 2), so exactly-one resolution is not implementable and `OD-1(b)` is unreachable. Also a *new* election channel survives via the producer-authored generation identity (B-6). |
| `U-7` branch triplication; `P1`'s ambiguous "decision token" | IN_SCOPE | **`CONFIRMED_CLOSED`** | `P1` now names `od_1_reading` (:278 *"`od_1_reading` is in the closed vocabulary"*); `P14` (:291) constrains all three fields; `OWNER_RULING_BRANCH_CONFLICT` (:595) covers *"or `P14` coherence fails"*. |
| `U-8` expiry/revocation had no field/instant/consumer/code | IN_SCOPE | **`CONFIRMED_CLOSED`** | `decision` added as required (:404); `P15` (:292) evaluates `expires_at` at `N1` **and** `N5` and dereferences `revocation_ref`; `OWNER_RULING_NOT_EFFECTIVE` (:593). |
| `U-9` `P5` replay: no record, no code | IN_SCOPE | **`CONFIRMED_CLOSED`** | `P5` (:282) *"recorded in `S10` and in `S11`"* with an enumeration rule; `OWNER_RULING_ALREADY_CONSUMED` (:594). Residual (producer-authored record, `I-7`) recorded as a NEW, non-blocking finding (§6.1). |
| `U-10` `OD-1(b)` allowlist was a "may", undefined, unbound, codeless | IN_SCOPE | **`NOT_CLOSED`** | The "may"→normative (:459–461 *"**required, not optional**"*), `P16` (:293), and the code (:606) were added, **but** `P16`'s authority set — *"the same closed constant the specification declares for the permitted entitlement keys"* — is declared nowhere (B-5). The mandatory control remains uncomputable, which is precisely R3 :180's demanded correction. |
| `U-11` `OPEN-B2` decided in the weaker direction | IN_SCOPE | **`NOT_CLOSED`** | §9.8 (:504–511) and §12.2#10 (:658) were added, **but** `P1`(:278) still admits *"an explicitly typed `STANDING`"*, :592 still says *"an admitted `STANDING` ruling"*, and :402/:411/:416 still give `STANDING` operative semantics (B-3). The prohibition is contradicted by the predicate it names. |
| `U-12` `S8`/`S9` not bound to the built artifact | NOT_IN_SCOPE | `NOT_IN_SCOPE` | Security lane (`P9` :286). |
| `U-13` `N8` not mechanically checkable | NOT_IN_SCOPE | `NOT_IN_SCOPE` | §12.2 table :647–658. |
| `U-14` retention weakened | NOT_IN_SCOPE | `NOT_IN_SCOPE` | §7.4 :352–359. |
| `U-15` `I-10` violations: unconsumed `authority`/`applicable_spec`/`applicable_plan`; `P5`/`P12` codeless; "namespace reuse" | IN_SCOPE | **`CONFIRMED_CLOSED`** | All three literal items fixed: `P17` (:294) consumes `authority` and both blob fields; `OWNER_RULING_ALREADY_CONSUMED` (:594) and `GENERATION_IDENTITY_COLLISION` (:598) exist; "namespace reuse" appears nowhere (scan). **However** the `I-10` discipline the row invokes is still violated by other required fields — `supersedes`/`superseded_by` (:409) and `baseline_value` (:407, whose claimed consumer `P8` :285 hard-codes `c6e5d058…` and never reads the field) — and `P17`'s own failure is uncoded (B-8). Recorded as new findings, not as a reopening of `U-15`'s literal content. |
| `U-16` `S1` raw-discovery digest | NOT_IN_SCOPE | `NOT_IN_SCOPE` | Privacy lane (§10.3 :552). |
| `U-17` `OD-C1` field class | NOT_IN_SCOPE | `NOT_IN_SCOPE` | Privacy lane (§10.4 :564–577). |
| `U-18` `N-12` disposition | NOT_IN_SCOPE | `NOT_IN_SCOPE` | Identity/graph (:739). |
| `U-19` `MC-4`/`RC-D` instrument; `V-9`; `roots.output` | NOT_IN_SCOPE | `NOT_IN_SCOPE` | Completeness/privacy (V-17 :706, :537). |

**Closure summary:** in scope — `CONFIRMED_CLOSED` 4 (`U-4`, `U-7`, `U-8`, `U-9`), `CONFIRMED_CLOSED` with
new residuals 1 (`U-15`), `SUPERSEDED_BY_NEW_FINDING` 1 (`U-6`), `NOT_CLOSED` 2 (`U-10`, `U-11`);
`NOT_IN_SCOPE` 11. The prior coordinator's claim that "all 19 are fixed" is **not** supported for this
scope.

---

## 6. NON-BLOCKING COMMENTS

1. **`OD1_RETAIN` is undefined.** `P2` (:279) resolves to `resolved_branch := OD1_RETAIN`; the symbol
   occurs exactly once in 774 lines, is in no closed vocabulary, and is only inferable from §9.4's
   *"`OD-1(a)`-equivalent"* (:448). Define it or write `od_1_reading = a`.
2. **`P5`'s consumption record is producer-authored.** `S10`/`S11` are producer-owned (:100, :101) and no
   predicate binds their recorded `policy_decision_id` to the verifier, so an anti-replay conclusion
   (`P5` :282, kind `MACHINE`) is satisfied by producer bytes — an `I-7` (:259) exposure. Same class as
   `S11`'s unbound recorded branch/B1 result; neither is caught by `V-10` (:699).
3. **`P2`'s trigger list and the codes are not 1:1.** `"stale"` (:279) matches no §11.1 code;
   `"superseded"` generally maps only to `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` (:596), which is the
   *after-freeze* case. `P2` is `MACHINE`, so `V-11` (:700) is again implicated.
4. **`baseline_value` is a false consumption claim.** (:407) claims consumer `P8`; `P8` (:285) is a
   hard-coded digest equality and reads no field. `V-10` (:699) cannot detect this because it checks only
   that the named predicate exists.
5. **`P14` constrains three fields but `decision` and `baseline_value` are outside its relation** (:291),
   and `expires_at`'s *"absent means no expiry only when `scope = STANDING`"* (:402) is meaningless while
   `STANDING` is inadmissible (B-3).
6. **`P4`'s `OD-1(b)` cross-reference.** §9.4 item 5 (:462–464) correctly makes the narrow C² revision a
   governed prerequisite rather than a waiver; no issue. Recording it as verified.
7. **`§9.5`'s honest claim limit is calibrated correctly** (:466–481): `EXTERNAL_TO_GENERATION` +
   `INDEPENDENTLY_RE_RESOLVABLE` only, `TAMPER_PROOF_OWNER_SIGNATURE` explicitly not made, off-repository
   rulings inadmissible, shape-vs-provenance refused at §9.7 (:497–502). `V-23` (:712) is consistent.
8. **`§12.2` prerequisite 2's expected cell** (:650) should be reduced to one code once B-4 is resolved,
   and it should also state the `OD-1(b)`-with-`S6` case, which the current 0/1/2-candidate fixture does
   not exercise.

---

## 7. Method, write scope, and non-activity

- **Method:** full read of the 774-line subject; mechanical `grep`/`awk` inventories (dedup vocabulary,
  `reachable`, `supersed*`, `STANDING`, `authority`, `permitted`, `stale`, `precedence`, `delet|rename`,
  `OD1_RETAIN`, `generation_applicability`, `baseline_value`); exact §11.1 row count (31, lines 587–617);
  full read of the prior run ledger, R2, R3 §8, R1 §1–§2 and `LANE-B` §13; targeted reads of the
  architecture-reset review (owner-authority rows and the reference-based predicates `R1`/`R14`).
- **Not trusted:** the coordinator's "all 19 fixed" claim — re-derived from final bytes per `U-n`.
- **Write scope:** exactly one file, this memo. No `git add/commit/checkout/stash/reset/clean`. No edit to
  the spec, audits, contracts, plan, code, script, test, schema, `COORDINATOR_STATE.md`, or `main`.
- **Non-activity:** no remediation, no implementation, no implementation plan, no live probe, no network
  or provider inference, no model download, no dependency install, no protected media, no nested
  delegation.
