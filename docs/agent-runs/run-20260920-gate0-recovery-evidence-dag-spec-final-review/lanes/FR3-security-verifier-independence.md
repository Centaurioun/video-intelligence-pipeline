# FR3 — FINAL-REVIEW lane: security / verifier-independence / execution-gate

Run `run-20260920-gate0-recovery-evidence-dag-spec-final-review`. Review-only, fresh agent; no prior
conversation. One file written (this memo). No git write command was run.

## 0. Subject identity, model, and method

**Mandatory identity check — all four values match the frozen expectations; no STOP.**

| Item | Command | Observed | Expected | Verdict |
|---|---|---|---|---|
| `git rev-parse HEAD` | — | `865bc9fd778ff554a3c7c16b0ec28027627f7dae` | same | MATCH |
| blob | `git hash-object <spec>` | `33278b3b60f2a918cf8143a41503a16d08d0e675` | same | MATCH |
| sha256 | `shasum -a 256 <spec>` | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | same | MATCH |
| lines | `wc -l <spec>` | `774` | 774 | MATCH |
| branch | `git rev-parse --abbrev-ref HEAD` | `controller/gate0/portfolio-v1` | same | MATCH |

Mechanical counts re-derived from the final bytes: nodes 14, stages 9, predicates 19, failure codes **31**
(no duplicates), indexed invariants 11, verification checks 23 — all agree with §3.4.

**Model / reasoning actually run under.** `deepseek-flash`, reasoning `high`. Basis: the harness runtime
identity line (`deepseek-flash`), the lane spawn contract (`FR3 … high-reasoning … review-only`), and
supported runtime config `~/.dsh/settings.yaml` → `agent-default-model: {provider: deepseek-official,
model: deepseek-flash, reasoningEffort: high}`. No harness `DSH_*` env var exposes model/reasoning (the
same limit LANE-D measured), so the config file plus the runtime identity line are the available
supported metadata. No `ESCALATION_REQUIRED` condition arose. Verdict: **not** `MODEL_VERIFICATION_BLOCKED`.

**Method.** Every finding below was re-derived from the final 774-line bytes; no lane memo, ledger
disposition, or prior coordinator claim was trusted. Prior artifacts were read for the `U-1`…`U-19`
list and threat model only.

---

## 1. Per-check findings (scope list)

### 1.1 `P9` binds `S8`/`S9` to the artifact produced by `N4` — **NO** (material)

`P9` (`:286`): "`S8` and `S9` are produced by the verifier from the bundle at the path **derived from
`S3`'s recorded output root and the `N4` build**, never from a caller-supplied CLI argument; and `S9`'s
per-file digest set equals **the verifier's own read of that same bundle**. A producer-authored boolean,
path, or inventory is never sufficient."

- **Internal contradiction.** `S3` is producer-owned (`:93` "producer"), so "`S3`'s recorded output root"
  *is* a producer-authored path — the exact thing the last sentence excludes. The predicate forbids the
  channel it uses.
- **No identity-bearing home for the build output.** §3.1's 14 nodes (`:90–103`) contain no node for the
  bundle `N4` produces; §14.2 (`:746`) defers "`R10` (the measured bundle's durable home, pending
  `OD-9`)". An artifact with no durable home cannot be bound to.
- **`S9`'s clause is self-referential.** "equals the verifier's own read of that same bundle" compares a
  verifier-derived value with a verifier-derived value; there is no independent expected identity (no
  signer/build receipt, no build-root digest). `S9` therefore binds nothing.
- **The swap window is undetected.** §7.2 (`:332–333`) re-reads only the **anchored inputs** after the
  build; the scratch bundle is mutable between `N4` and `N5` with no predicate over it.
- **§12.2 #3 cannot detect it.** (`:651`) "the verifier invoked with a deliberately mismatched bundle ⇒
  `SIGNED_BYTES_NOT_VERIFIER_DERIVED`" only shows that the verifier reads whatever sits at the
  `S3`-derived path; since that path is S3-derived and takes no bundle argument, the "mismatch" is
  produced by placing wrong bytes there — the very swap that is invisible.
- **Overclaim.** §9.7 (`:500–501`): "Only `P9` … plus `P11` … make `S8`/`S9` trustworthy" is stated
  unconditionally while `R10`/`OD-9` remain open.

Consequence for `I-7` (`:259`): a producer-chosen path still selects what the verifier measures, so a
security conclusion governing authority requires to be verifier-derived can still be steered by producer
input. **Material — `U-12` is NOT closed.**

### 1.2 Producer-authored truth cannot satisfy verifier-required security truth (`I-7`, §9.7, §12.3, §12.4, §14.2 `R12`) — **NO** (material)

Two live channels, each quoting the spec against itself:

- **`baseline_value` (§9.2 `:407`).** Row: "`baseline_value` | required when `baseline_policy =
  RETAIN_AND_APPLY` | conditional | `P8`". `P8` (`:285`) fixes the comparison to the literal constant
  `c6e5d058…`. The spec never binds the field to the constant, and `P14` (`:291`) constrains only
  `od_1_reading ⇔ baseline_policy`. So either (i) `P8` honours `baseline_value` → an owner-authored
  ruling (which §9.5 `:469–470` concedes may be written by a colluding repository writer) supplies B1's
  expected value and **widening passes on `OD-1(a)`**, or (ii) `P8` ignores it → a required owner field
  has a nominal consumer only, violating §9.2's "Every required field has a named consumer" (`:418`) and
  `I-10` (`:262`).
- **`S3` output root / `TARGET_SAFETY` result.** See 1.1 and 1.7.

Honest parts: §12.3 (`:663–673`) measures the gap accurately; §12.4 (`:677–679`) states the required
description; §14.2 `R12` (`:747`) discloses producer self-attestation of `S11`/`S12`. But `R12` names
**only** `S11`/`S12` — `S8`/`S9` are absent from the residual register, and `P9` is asserted as if it
already closed them. **Material.**

### 1.3 `P16` cannot be bypassed on `OD-1(b)` — **NO** (material; hypothesis 1)

`P16` (`:293`): "the authority for the permitted key set is **the same closed constant the specification
declares** for the permitted entitlement keys". Exhaustive search of the 774 lines for `permitted`
(`:225, :281, :293, :606, :656`) and for any entitlement-key set/constant declaration finds **none**.
The only entitlement-related constant is the B1 **byte digest** `c6e5d058…` (`:285`, `:652`) — a digest of
`S8`, not a key allowlist. §10.2's closed set (`:533–539`) is the renderer read set. §9.2's field table
(`:397–413`) declares no key set. §11.1 (`:606`) defines the failure circularly ("outside the permitted
set (`P16`)").

`P16` is therefore **not objectively evaluable or implementable**. Since §9.4 item 4 (`:459–461`) makes it
"**required, not optional**" on the only branch that removes B1, `OD-1(b)` admissibility has no working
value-level control; §12.2 #8 (`:656`, "`P16` on a fixture with one extra permitted-set-violating key")
cannot be constructed; and a producer can define the set to equal whatever `S8` contains. **Material —
`U-10` is NOT closed.** (`P10`, the other compensating control, has no prerequisite row — §1.6.)

### 1.4 B1 cannot be bypassed on `OD-1(a)` — **NO** (material)

`OD-1(a)` itself is well defended: `P1`/`P2` (`:278–279`) force `OD1_RETAIN` on any failure, re-asserted
at `N5`; `P8` (`:285`) is byte-exact against a literal constant; `I-5` (`:257`) gives the selector
owner-only in-edges. The bypass is the **`baseline_value` channel of §1.2**: B1's comparison value is not
uniquely the constant. Also note `P8` is the sole evaluator of `OD-1(a)`; `BASELINE_ANCHOR_NOT_APPLIED`
(`:608`) covers non-application but not a substituted expected value. **Material (same defect as 1.2).**

### 1.5 `S5`/`S6` external references cannot be silently replaced — **YES**, subject to the disclosed residual (non-blocking)

`P1` (`:278`) enumerates every ruling at the authority path in **any** commit strictly prior to `S0`,
requires exactly one admissible candidate, and pins blob/commit/digest/ancestry; ambiguity ⇒
`OWNER_RULING_AMBIGUOUS` (`:591`) ⇒ B1. `P3` (`:280`) checks the `S3` echo; `P4` (`:281`) invalidates the
anchor on any post-`S7` amendment;
§9.6 (`:489–495`) makes resolution total. A post-`S0` replacement is not a candidate; a pre-`S0`
replacement is the collusion residual §9.5 (`:468–477`) explicitly discloses and renounces
(`TAMPER_PROOF_OWNER_SIGNATURE` is not claimed). Verdict: not silently replaceable **within the declared
threat model**; residual disclosed. Non-blocking.

### 1.6 Tier-1 prerequisites (`§12.2`, 10 rows) sufficient to make Generation B fail closed — **PARTIALLY; NO**

- **Covered:** `P7`→#1 (`:649`), `P9`→#3 (`:651`), `P16`→#8 (`:656`); `P1`–`P5`/`P14`/`P15`/`P17`→#2
  (`:650`); `P8`→#4, `P11`→#5, `P12`→#6, retention→#7.
- **Predicates with no prerequisite row:** `P6`, `P10`, `P13`, `P18`, `P19`. Two of them leave
  fail-open paths: **`P10`** (`:287`, "computed by the verifier from `S6` …") is the *only* remaining
  value-level guard on the branch that removes B1, and **`P18`** (`:295`, "the verifier's own read of the
  built bundle") requires the same missing capability §12.3 (`:669`) measures ("the verifier CLI has no
  app/bundle argument"). Neither is made fireable → both fail open.
- **No evaluator, no record.** §12.2's header (`:643–645`) requires each row to be "evaluated by a named
  command with an expected result", but nothing defines **who** evaluates `N8` or **what artifact records
  it**; `GENERATION_B_TIER1_GATE_UNMET` (`:617`) has no producer. `N8` remains a prohibition sentence, not
  a recorded precondition.
- **Row #10 is not a check** — see hypothesis 4.

### 1.7 `S8`/`S9` verifier ownership — **declared, not enforced** (material, folded below)

§3.1 (`:98–99`) lists "Owner: **verifier**" as a table value. Enforcement is `P9` + §12.2 #3 — both
non-existent per §12.3 — and §9.5 (`:475–477`) states commit identity does not separate the actors, so the
future "verifier" is producer-authored code run by the same producer. §14.2 `R12` (`:747`) discloses this
class for `S11`/`S12` only; `S8`/`S9` are missing from the residual register while §9.7 asserts their
trustworthiness. Because Generation B cannot execute before §12.2 lands, this is not a live fail-open; it
is an undisclosed-residual defect. Non-blocking as a gate hole; noted under `MB-2`.

### 1.8 `TARGET_SAFETY_NOT_VALIDATED` has a producer and verifier-derived binding — **NO** (material)

§4.1 `N5` (`:163`) fails closed on `TARGET_SAFETY_NOT_VALIDATED` and §11.1 (`:609`) defines it as "the
**verifier-derived** target-safety result is not `VALIDATED` | `N5`". But no §3.1 node carries a
target-safety result, no §6 predicate evaluates one, and no §12.2 row makes it verifier-derived. §12.3
(`:670–673`) measures that the repository's only tracked `C07` `PASS` is producer-authored with a
source/digest mismatch nothing can detect, and §14.2 (`:748`) leaves `LD-6` live. A declared fail-closed
condition with no producer and no binding is exactly the `LD-6` channel.

### 1.9 Result/package retention non-launderable (§7.4) — **YES for the restored rule**, two residual inconsistencies (non-blocking)

§7.4 (`:352–358`) restores the positive two-branch rule: **(a)** present in `S13`'s tree; **(b)** a
tracked path that already existed at `S7`; mechanical check `git ls-files --error-unmatch <path>` on the
staged package comparing `git hash-object <artifact>` to tree blob ids; scratch/`.stage-b-build/`/build
products excluded; "`S8` and `S9` live under branch (a)". Residuals: (i) branch **(b)** is strictly
broader than `P11`'s two arms (`:288`: `S13` tree path, or external `S5`/`S6`), so a digest may be
"retained" under §7.4(b) while unresolvable under `P11`; (ii) §7.4 covers "every digest recorded in
`S8`…`S12`", which includes the commit SHAs `S10` is required to carry (`S7`'s own SHA `:100/:108`, `S0`'s
SHA `:193`, `:219`) — commit SHAs are not paths, so the rule cannot resolve them as worded. Neither
permits digest fabrication (digests are content-addressed). Non-blocking.

### 1.10 `S3` is truly only an echo — **NO** (material; hypothesis 3)

The **ruling reference** is an echo and is checked: `P3` (`:280`) "`S3`'s echoed ruling reference and
branch equal what `P1` independently resolved … `S3` never *elects*"; §9.2 (`:423`), §9.3 (`:436`), §9.6
(`:493`). That narrow claim holds. But `S3` as a whole is **not** only an echo:

- `:93` S3 = "exact `argv`, output root and its source, `execution_mode`, generation identity, applicable
  spec/plan blobs, and the **echoed** ruling reference", "Consumed by `S2` (the output-root **value**)".
- `:195`: "`S2` consumes the output-root **value recorded in** `S3`; `S3` does not consume `S2`."
- `:160`: "Capture `S1`; render `S2` from `S1` **only**; write `S3`" — direct contradiction of `:195`.
- `:237`: "`N2 S1 → S2 → S3` … ord 2, 2, 2".
- `I-1` (`:199–201`) sets `ord(S2)=ord(S3)=2` and requires `ord(Y) < ord(X)` for any edge; §4.3
  (`:206–207`) states "if `ord(X) = ord(Y)`, neither `X → Y` nor `Y → X` is representable".

So the "one-directional fix" for `U-1` replaced a same-ordinal **digest** pair with a same-ordinal
**value** dependency that the spec's own invariant forbids. Consequences: `I-1`'s "DAG by construction"
(`:204–206`) is again falsified as written, `V-4`/`V-5` ("zero violations", `:693–694`) are unachievable,
and `S3`'s producer-authored output root (also the `P9` measurement target, `:286`) is neither
digest-bound nor ordered — compounding 1.1. **Material.**

### 1.11 `MACHINE` vs `MACHINE (Tier-1)` honest classification — **NO** (material; hypothesis 2)

Legend (`:269–274`): `MACHINE` = "enforceable by a deterministic check on repository bytes **using tooling
that exists today**"; `MACHINE (Tier-1)` = "the implementation that makes it fireable is the §12.2
prerequisite phase, **which does not exist yet**"; "A `MACHINE (Tier-1)` predicate **must never be
described as enforced**."

- §12.2 #2 (`:650`) names "Owner-ruling resolution and binding as a real verifier step" as a
  not-yet-existing prerequisite, and §12.3 (`:667–669`) measures that the certification walk is a hard
  stub and `derive_stage_b_v3_verdict` has no production caller. Yet the entire resolver family —
  **`P1`, `P2`, `P3`, `P4`, `P5`, `P14`, `P15`, `P17`** (`:278–282`, `:291–292`, `:294`) — is labelled
  plain `MACHINE`. By the legend's own criterion these are `MACHINE (Tier-1)`.
- The label is applied inconsistently: `P9`/`P16` are Tier-1 for needing the same verifier step, while the
  resolver is not. `P10` (`:287`) and `P18` (`:295`) also require verifier measurement of the built bundle
  (§12.3: no bundle argument) yet are plain `MACHINE`.
- **Third undefined class:** `P7` is labelled `MACHINE (Tier-1 passthrough)` (`:284`); the legend defines
  exactly two classes.
- **`V-11` (`:700`) is unsatisfiable.** "every `MACHINE` predicate's failure condition appears in §11.1;
  zero gaps" is falsified inside the document: `P17` (`:294`) has no code (nothing in §11.1 covers
  `applicable_spec`/`applicable_plan` mismatch or empty `authority`), and `P19` (`:296`) explicitly has
  none — §11.1's own note (`:619–621`): "`ANCHOR_DIGEST_NOT_RECORDED` is **not** listed as a separate
  code". `P1`'s applicability/authority sub-checks are also uncoded. This is the `MC-4`/`RC-D` class ("a
  record asserts completeness it lacks") recurring inside the spec's own closure instrument. **Material.**

### 1.12 No runtime protection described as already existing when it does not — **mostly YES; one exception**

§12.3 (`:663–673`) is accurate and explicit about the measured gap (stub walk, no production caller, no
app/bundle argument, `ENTITLEMENT_ALLOWLIST_VIOLATION` in no Python file, no admissible verifier-derived
`C07` precedent); §12.4 (`:677–679`) mandates the honest description. The exception is `P16`'s
present-tense "the same closed constant **the specification declares** for the permitted entitlement
keys" (`:293`) — a declaration that does not exist (1.3) — and the plain `MACHINE` labels (1.11), which
per the legend's own rule must never be used for not-yet-fireable predicates. Non-blocking relative to
`MB-1`/`MB-4`.

---

## 2. Hypotheses 1–4 — definitive verdicts

| # | Hypothesis | Verdict | Material? | Evidence |
|---|---|---|---|---|
| **1** | `P16`'s authority constant is undeclared | **CONFIRMED** — no permitted-entitlement-key set/constant is declared anywhere in 774 lines; `P16` is not evaluable; `OD-1(b)` admissibility has no operational value-level anti-widening control; §12.2 #8 unimplementable | **MATERIAL** (`MB-1`) | `:293`; `:285`; `:606`; `:656`; `:459–461`; absence across the file |
| **2** | `MACHINE` classification honesty | **CONFIRMED DISHONEST/INCONSISTENT** — `P1`–`P5`, `P10`, `P14`, `P15`, `P17`, `P18` should be `MACHINE (Tier-1)` per the legend and §12.2 #2/§12.3; `P7`'s label is undefined; `V-11` is unsatisfiable (`P17`, `P19`) | **MATERIAL** (`MB-4`) | `:269–274`; `:278–296`; `:650`; `:667–669`; `:700`; `:619–621` |
| **3** | `S3` echo vs value source | **CONFIRMED** — `S3`'s ruling reference is an echo (`P3` holds), but `S3` is a producer-authored value source for `S2` and for `P9`'s measurement target; `:195` contradicts `:160`, and the S2→S3 dependency at `ord 2 = ord 2` is forbidden by `I-1`/§4.3 | **MATERIAL** (`MB-2`, `MB-5`) | `:93`; `:160`; `:195`; `:237`; `:199–201`; `:206–207` |
| **4** | `N8` and prerequisite #10 | **CONFIRMED MIS-COUPLED** — #10 is not a machine check and is direction-blind. (a) It blocks Generation B indefinitely for an ordinary generation-scoped ruling that needs no `STANDING` and no owner decision. (b) A fail-open `OPEN-B2` decision satisfies #10 while removing §9.8's protection. Classified as an unnecessary, direction-blind coupling — not a security requirement | **MATERIAL** (`MB-5`) | `:658`; `:504–511`; `:278` |

---

## 3. MATERIAL BLOCKERS

**`MB-1` — `P16`'s permitted-entitlement-key constant is undeclared, so `OD-1(b)`'s required value-level
anti-widening control does not exist. `LOCAL_SPEC_DEFECT`.**
Lines `:293`, `:459–461`, `:606`, `:656`, `:285`. Broken property: §9.4 item 4's mandatory compensating
control on the branch that removes B1. `P16` refers to a declaration that appears nowhere; the failure
code is circular; the Tier-1 row cannot be built. `U-10` NOT closed.

**`MB-2` — `S8`/`S9` are not bound to the artifact produced by `N4`; the measured bundle has no
identity-bearing home in the declared node set. `ARCHITECTURAL_DEFECT`.**
Lines `:286`, `:93`, `:195`, `:332–333`, `:500–501`, `:651`, `:746`. `P9` derives the measurement target
from a **producer-authored** `S3` path while forbidding producer-authored paths, and its `S9` clause is
self-referential. §14.2 defers the durable home (`R10`, `OD-9`), so no node/mechanism can bind the
measurement to the build; §9.7 nevertheless asserts trust. `U-12` NOT closed. Consequence: `I-7` is
unenforceable for the one security conclusion the architecture reserves to the verifier.

**`MB-3` — B1 is owner-parameterizable through `baseline_value`, so `OD-1(a)` can be bypassed; or the
field is an `I-10` violation. `LOCAL_SPEC_DEFECT`.**
Lines `:407` vs `:285`, `:291`, `:418`, `:262`, `:469–470`. `P8` compares against the literal constant
`c6e5d058…`, but §9.2 makes `baseline_value` a required owner-authored field consumed by `P8`; nothing
binds it to the constant, and `P14` constrains only `od_1_reading`/`baseline_policy`. Either reading
breaks a declared property (`I-7` or `I-10`/§9.2's field-consumer closure). New finding.

**`MB-4` — `MACHINE`/`MACHINE (Tier-1)` classification is dishonest and internally inconsistent, and
`V-11` is unsatisfiable. `LOCAL_SPEC_DEFECT`.**
Lines `:269–274`, `:278–296`, `:650`, `:667–669`, `:700`, `:619–621`. The resolver family (`P1`–`P5`,
`P14`, `P15`, `P17`) plus `P10`/`P18` are plain `MACHINE` while their fireability is exactly the
not-yet-existing §12.2 phase; `P7` uses an undefined third label; `V-11` claims zero failure-code gaps
while §11.1's own note documents one (`P19`) and `P17` has none. This is a false-enforcement claim of the
`MC-5` class plus an `MC-4`-class completeness assertion.

**`MB-5` — The `N8` execution gate is not complete or direction-safe: prerequisite #10 is vacuous and
direction-blind, and `P10`, `P18`, and `TARGET_SAFETY_NOT_VALIDATED` have no prerequisite row/producer.
`LOCAL_SPEC_DEFECT`.**
Lines `:658`, `:504–511`, `:287`, `:295`, `:163`, `:609`, `:643–645`, `:617`. A generation-scoped ruling
needs no `STANDING` and no owner decision, so #10 blocks Generation B indefinitely (reading a) or is
cleared by a fail-open `OPEN-B2` decision that removes §9.8's protection (reading b). Row #10 has no
command and its "expected" column merely restates §9.8. Separately, `P10` (the remaining `OD-1(b)`
control) and `P18` (signing-identity drift) require the non-existent verifier surface and have no row, and
`TARGET_SAFETY_NOT_VALIDATED` is a fail-closed condition at `N5` with no node, predicate, or prerequisite.
The gate has no evaluator identity and no recording artifact.

---

## 4. `U-CLOSURE` (U-1 … U-19) — re-derived from the final bytes

| U | Prior claim (ledger §6.2) | Verdict | Spec evidence |
|---|---|---|---|
| `U-1` | consumer cells vs ordinals; one direction only | **`NOT_CLOSED`** | `S4`→`S2` backward edge fixed (`:94` consumers = "the sign boundary, `P18`, `P19`"), but the same-ordinal `S2`↔`S3` relation is retained: `:93` "`S2` (the output-root **value**)", `:195`, `ord` `:199`, same-ordinal ban `:206–207` |
| `U-2` | `S7` SHA stated three ways | `CONFIRMED_CLOSED` | single rule now: `:97`, `:107–108`, `:192`, `:220–222`, `:315–318` |
| `U-3` | stale `N7a`–`N7c` | `CONFIRMED_CLOSED` | `grep N7[abc]` → no hits; `N6a`–`N6c` at `:188–190`, `:241–243` |
| `U-4` | heading said 18 codes | `CONFIRMED_CLOSED` | `:583` "Vocabulary (**31 codes**…)"; 31 rows counted, no duplicates |
| `U-5` | "`S7`'s ancestor commit SHA" forward ref | `CONFIRMED_CLOSED` | `:193` "`S10` may also carry `S0`'s commit SHA"; `:219` |
| `U-6` | producer-elected ruling | `CONFIRMED_CLOSED` | `:278` candidate domain strictly prior to `S0`, exactly one; `:280` `P3` echo; `:421–425`; `:434–439`; residual `:468–477` |
| `U-7` | branch selection triplicated, no coherence predicate | `CONFIRMED_CLOSED` | `:278` names `od_1_reading`; `:291` `P14`; `:405–408`; `:415–417` |
| `U-8` | expiry/revocation codeless | `CONFIRMED_CLOSED` | `:402` `expires_at`, `:404` `decision`, `:410` `revocation_ref`, `:292` `P15`, `:593` `OWNER_RULING_NOT_EFFECTIVE` |
| `U-9` | replay protection codeless | `CONFIRMED_CLOSED` | `:100` `S10` "carries the ruling-consumption record"; `:282` `P5`; `:594` `OWNER_RULING_ALREADY_CONSUMED` |
| `U-10` | `OD-1(b)` allowlist closure a "may", undefined | **`NOT_CLOSED`** | `P16` added (`:293`) and "may" removed (`:459–461`), but the permitted key set is never declared and the code is circular (`:606`) → **`MB-1`** |
| `U-11` | `OPEN-B2` decided in the weaker direction | `CONFIRMED_CLOSED` | `:504–511` forbids `STANDING` until the owner decides; note `P1`'s literal text (`:278`) still admits "an explicitly typed `STANDING`" — tension recorded as non-blocking |
| `U-12` | `S8`/`S9` unbound to the built artifact | **`NOT_CLOSED`** | `:286` uses the producer-authored `S3` path and a self-referential `S9` clause; no node/home (`:90–103`, `:746`); §9.7 overclaim `:500–501` → **`MB-2`** |
| `U-13` | `N8` not mechanically checkable | `CONFIRMED_CLOSED` | per-item rows with expected results `:647–658`; code `:617`. Residuals: no evaluator/recording artifact; row #10 vacuous → `MB-5` |
| `U-14` | retention audit weakened | `CONFIRMED_CLOSED` | two-branch rule + mechanical check restored `:352–358`; `S8`/`S9` assigned to branch (a). Residual `P11` mismatch → non-blocking |
| `U-15` | `I-10` violations; codeless `P5`/`P12`; "namespace reuse" | **`SUPERSEDED_BY_NEW_FINDING`** | named fields closed: `P17` consumes `authority`/`applicable_spec`/`applicable_plan` (`:294`), `P12`→`GENERATION_IDENTITY_COLLISION` (`:598`), "namespace reuse" not used (`:289`, `:739`) — but the same `I-10` class recurs at `baseline_value` (`:407` vs `:285`) → **`MB-3`** |
| `U-16` | `S1` raw-discovery digest | `CONFIRMED_CLOSED` | `:539–543` forbids any digest/copy/fingerprint in tracked evidence; `:552–554`; §13 `V-13` `:702` |
| `U-17` | `OD-C1` human-readable leaf CN | `CONFIRMED_CLOSED` | `:94`, `:569–575`, `:295` `P18` on derived values, "No human-readable common name participates" |
| `U-18` | `N-12` disposition asserted | `CONFIRMED_CLOSED` | `:289` one term/one code; `:598` definition; `:739` structural mapping |
| `U-19` | `MC-4`/`RC-D` instrument; `V-9`; write-root row | `CONFIRMED_CLOSED` | `V-17` set-difference instrument `:706`; `V-9` `:698`; `roots.output` named `:537` |

**Closure summary vs the prior coordinator's claim:** of the 19 accepted blockers, **16 `CONFIRMED_CLOSED`**,
**2 `NOT_CLOSED` (`U-10`, `U-12`)**, **1 `SUPERSEDED_BY_NEW_FINDING` (`U-15`)**, 0 `NOT_IN_SCOPE`. The
ledger's §7.2 "all fixed" claim is therefore **not** supportable for `U-10`/`U-12`.

---

## 5. NON-BLOCKING COMMENTS

1. **`P1` vs §9.8 on `STANDING`.** `P1` (`:278`) admits a candidate that is `generation_id`-scoped "**or
   an explicitly typed `STANDING`**", while §9.8 (`:509`) says "a `STANDING` ruling fails `P1`". §12.2 #10
   (`:658`) expects "a `STANDING` ruling is rejected by `P1`". State the §9.8 condition inside `P1` so the
   predicate text alone is correct.
2. **`P11` vs §7.4(b).** §7.4's branch (b) ("a tracked repository path that already existed at `S7`") is
   not one of `P11`'s two arms (`:288`). Pick one rule; as written the "retained home" rule and the
   "reference closure" predicate disagree.
3. **§7.4 covers commit SHAs as paths.** `S10` must carry `S7`'s own SHA and may carry `S0`'s SHA
   (`:100`, `:108`, `:193`); neither resolves as a path under branch (a) or (b). Exempt commit identities
   from the path-resolution rule.
4. **`R12` under-covers `S8`/`S9`.** §14.2 (`:747`) names producer self-attestation of `S11`/`S12` only;
   add `S8`/`S9` so the verifier-role residual is disclosed in the same register.
5. **`P7`'s undefined label.** `MACHINE (Tier-1 passthrough)` (`:284`) is a third class not defined at
   `:269–274`. Use one of the two.
6. **`P10`/`P18` prerequisite gap.** If `P9` needs row #3, `P10` and `P18` need equivalent rows;
   otherwise the two are declared `MACHINE` but cannot fire.
7. **§11.1 `not-yet-effective`.** `P2` (`:279`) lists "not-yet-effective" but no code names it distinctly;
   confirm it folds into `OWNER_RULING_NOT_EFFECTIVE`.
8. **`OD1_RETAIN` symbol.** `P2` (`:279`) uses `resolved_branch := OD1_RETAIN`, which appears in no closed
   vocabulary (§9.2 `:415–417`); define it or align it with `OD-1(a)`.
9. **Positive confirmations** (no action): the ruling externalization/echo model (`P1`–`P5`, `P14`, `P15`,
   `P17`), the fail-closed B1 default, anchor byte equality (`P6`), the `OD-1(a)`/`OD-1(b)` split, byte
   vs parsed discipline (§8 `:365–374`), the `C-2` sub-order proof (§4.4), privacy minimization
   (§10.2–§10.4), and the §12.3 measured-gap statement were each independently re-checked and are
   internally consistent.

---

## 6. VERDICT

**`VERDICT: FR3_BLOCKED`** — 5 material blockers (`MB-1`…`MB-5`); no material blocker is a defect of the
one-way-DAG *direction*, but `MB-2` is architectural in the specific sense that the declared node set has
no identity-bearing home for the artifact `N4` produces, so the central verifier-derived claim cannot be
bound and is nevertheless asserted at §9.7. 16/19 accepted `U-n` are confirmed closed; `U-10` and `U-12`
are not; `U-15`'s class recurs at `baseline_value`.

**Model/reasoning:** `deepseek-flash` / `high` (verified as stated in §0). No live probe, no network, no
implementation, no git write, no nested delegation. This memo is the only file written.
