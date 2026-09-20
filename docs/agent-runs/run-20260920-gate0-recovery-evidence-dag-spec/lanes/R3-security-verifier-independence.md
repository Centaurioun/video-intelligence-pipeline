# R3 — security / adversarial / verifier-independence review

Lane `R3`, run `run-20260920-gate0-recovery-evidence-dag-spec`. Review-only; no file other than
this memo was written. All findings below were re-measured by me; no spec or lane memo was trusted.

## 0. Preflight

| Item | Value |
|---|---|
| Repo root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| Branch | `controller/gate0/portfolio-v1` (not switched) |
| HEAD | `46c382acebd5f2101f9c246fb0cdc1cdee18c426` |
| `origin/controller/gate0/portfolio-v1` | `46c382acebd5f2101f9c246fb0cdc1cdee18c426` (equal) |
| `git status --porcelain` | `?? .agents/`, `?? .stage-b-build/`, `?? docs/gate0/runs/`, `?? docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`, `?? macos/stage_b/.build/` |
| Spec `git hash-object` | `1ac1cf5e3f6562c025f35d71713389154d96678d` |
| Spec `shasum -a 256` | `58aedf2ba93af096d485c9f72592692d3a1756e13d015e618f462b4d4edda38a` |
| Spec line count | `663` |

Note: the frozen subject is **untracked** (`??`), so the hash above is the working-tree bytes I reviewed.

Authority-blob claims in §1.1 re-measured with `git hash-object` and **all match**: `CANONICAL_CONTRACTS.md`
`c0b665d7…`, C² spec `f0d070f6…`, revision-9 plan `f6b89017…`, historical design `1454b464…` (+ sha256
`60a96dc0…`, 1593 lines). §1.1's `main` claim `e551bec3…` also matches.

## 1. Attack catalogue

| ID | Attack | Target guarantee | Stopped? | Missing mechanism |
|---|---|---|---|---|
| **A-1** | **Disable B1**: get `resolved_branch := OD-1(b)` so `P8` never runs | §9.4 default; `P2`, `P8`, `I-5` | **In-generation: YES** (`P1`–`P5` + fail-closed `P2`). **Pre-`S0`: NO — disclosed** (§9.5) | Nothing in-repo can distinguish a repository writer's fabricated pre-`S0` ruling from a true owner act; spec §9.5 discloses the residual, but `authority` (§9.2) is consumed by no predicate, so even the recorded author identity is unbound (see B5) |
| **A-2** | **Fake `OD-1(b)`**: author a well-formed ruling + `S6` delta to drop the anti-widening predicate | guarantee 4; `P1`, `P10` | **In-generation: YES** (`P1` digest/ancestry/scope, `P10` verifier-computed non-empty delta). Pre-`S0`: disclosed residual | Same as A-1; `owner_visible_delta` truth is unverifiable, correctly disclosed |
| **A-3** | **Rewrite/fabricate the ruling**: amend or add a ruling after `S0`/`S7` | `P1`, `P4`, §9.3, `I-6` | **YES** — pinned commit-path bytes are immutable; `P4` invalidates the anchor and permits only a new generation; §9.6 makes ambiguity fail-closed | `P5` replay and `P2`'s expired/revoked/stale conditions have **no failure code** (B5) |
| **A-4** | **Value-level widening, key set unchanged** under `OD-1(b)` | guarantee 3; `P8` (only under `OD-1(a)`) | **NO on `OD-1(b)`** | `B1` is legitimately superseded; §12.2 item 8 ("Relevant entitlement-key closure") has no allowlist source/owner, no predicate in §6, no stage, and no code in §11.1 (see B2) |
| **A-5** | **Swap the signed bundle**: point the verifier at a different signed app so `S8`/`S9` describe bytes that were not built | `I-7`, `P9`, §12.2 item 3, `S9` | **NO** (only conjointly limited under `OD-1(a)` by `B1`+`parsed(S8)==parsed(S2)`) | No predicate binds the measurement target (path + per-file identity) to the `N4` build output or to `S3`'s recorded output root; `S9` has no comparison source (see B1) |
| **A-6** | **Swap a pre-build input set** after `S7` | `P6`, `I-3`, `I-4`, `PREBUILD_ANCHOR_NOT_FROZEN` | **YES** for post-freeze swaps | Pre-freeze substitution is bounded by `B1`/parsed-equality under `OD-1(a)` only. Separately, §7.1 defines the anchor set as "a normative verifier constant **equal to the set of paths `S7` adds**", which is self-referential; §7.1 bullet 1 and `N3` fail-closed save it only if implemented as the literal set. Fix wording: literal `{S1,S2,S3,S4}` + bidirectional diff equality |
| **A-7** | **Replace post-build measurements**: write `S8`/`S9` by hand, or rewrite before `N6c` | `I-7`, `P9`, `EVIDENCE_PACKAGE_NOT_ADDITIVE` | **NO** | Nothing binds the recorded `S8`/`S9` to an actual verifier execution (no verifier run receipt: command line, exit status, tool blob), and `S8`/`S9` are new paths in `S13` so `I-3` does not constrain them (see B1) |
| **A-8** | **Dangling/unconsumed field**: declare a normative-looking field no predicate reads | `I-10`, `P11` | **NO in the spec's own field set** | §9.2 requires `authority`, `applicable_spec`, `applicable_plan`; no `P1`–`P13` consumes them, so a ruling for a different spec/plan, by an uncheckable author, passes `P1` (see B5) |
| **A-9** | **Producer-authored measuring tool**: the Tier-1 verifier is authored/run by the same producer and may echo a caller-supplied expected value | `I-7`, `P9`, §12.2 item 3 | **NO** | No independent re-derivation, no tool-blob pin in `S4` re-resolved against the authority chain, no requirement that the measurement path derive from `S3` rather than a caller argument (see B1/B3). The spec discloses this residual for `S11`/`S12` (R12, §14.2) but **not** for `S8`/`S9` |
| **A-10** | **Reuse a stale scratch/namespace**: re-read `S8`/`S9` or the measured bundle from a previous generation (the `LD-6` file is exactly such a stale object) | `P12`, §12.2 item 9 | **NO** | `P12` says "namespace reuse fails closed" but has **no failure code** in §11.1 and no stated detection mechanism (no identity registry, no pre-existing-artifact refusal); §12.2 item 9 covers only overwrite-on-capture (see B5/B1) |
| **A-11** | **Falsify `I-1`'s proof from the spec's own tables**: §3.1 says `S4` is consumed by `S2`, i.e. a digest edge `S2 → S4`, which requires `ord(S4)=3 < ord(S2)=2` | `I-1`, `V-4` | **NO (paper-level)** | Ordinal assignment contradicts the consumer column; the graph is still acyclic (`S4` depends on nothing in-generation), but `I-1`'s "DAG by construction" proof and `V-4` are invalid as written. Fix: give `S4` ord ≤ 1 or state that `S2` does not digest `S4` |

`(a)`–`(j)` required by the brief map to A-1…A-10; A-11 is the extra DAG attack.

## 2. Verifier-independence measurements

| # | §12.3 / §12.2 claim | My command | Observed | file:line |
|---|---|---|---|---|
| M1 | v3 walk returns a hard stub | `grep -n "V3_CERTIFICATION_WALK_NOT_YET_WIRED" --include=*.py .` | `./scripts/verify-stage-b-sandbox.py:453`; the function returns `{"status": "NEEDS_WORK", "verdict": "NEEDS_WORK", "promoting": False, "failure_code": "V3_CERTIFICATION_WALK_NOT_YET_WIRED", ...}` | `scripts/verify-stage-b-sandbox.py:438–454` |
| M2 | `derive_stage_b_v3_verdict` has no production caller | `grep -rn "derive_stage_b_v3_verdict" --include=*.py src/ scripts/` → only the `def`; `grep -rn … --include=*.py .` adds only `tests/gate0/unit/test_macos_stage_b_v3_verdict.py:20,35,50,…` and `test_macos_stage_b_v3_falsifiers.py:24,37` | definition exists, tests only | `src/gate0/feasibility/macos_stage_b_verdict.py:1558` |
| M3 | verifier CLI has no app/bundle argument | `grep -n "add_argument" scripts/verify-stage-b-sandbox.py` | `receipt`, `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface` | `scripts/verify-stage-b-sandbox.py:531–540` |
| M4 | `ENTITLEMENT_ALLOWLIST_VIOLATION` in no Python file | `grep -rn "ENTITLEMENT_ALLOWLIST_VIOLATION" --include=*.py .` | exit 1, **0 hits** across 146 non-`external/` `.py` files; all hits are in `docs/` | NOT_OBSERVED in code |
| M5 | "no admissible verifier-derived `C07` precedent" | see §4 | `C07=PASS` exists but names a mismatched source/digest | `docs/gate0/target-safety/…target-safety-validation.json` |
| M6 | §1.1 authority blobs byte-unchanged (`V-15`) | `git hash-object` on the four authorities | all four match §1.1 | — |
| M7 | §3.4/§11.1 counts | `python3` row counts over the spec | nodes 14, stages 9, predicates 13, failure-code rows **26**; §3.4 says 26, §11.1 heading says **"18 codes"** | spec `:136`, `:489` |
| M8 | §13 V-14 placeholders | `grep -n "TBD\|TODO"` | only V-14's own text | spec `:598` |

**Judgment on §12.2's nine items.** They are **not sufficient** to make the security conclusions
verifier-derived, for four measured reasons: (i) no item requires the verifier to be anything other than
producer-authored, producer-run code in the same repository under one Git identity — there is no tool-blob
pin, no independent re-derivation, and no third-party re-runnable transcript; (ii) item 3 defines the
input surface only as a "real bundle/app input surface", which is a caller-supplied path (M3 shows the
CLI has no such argument today, and nothing in §6 binds the future argument to `S3`/`N4`), so `S8`/`S9`
are not bound to the built artifact (B1); (iii) item 8 is not a testable condition and has no code (B2);
(iv) no item defines who or what evaluates `N8`, or what artifact records the evaluation (B3).

## 3. Generation-B gate sufficiency

§4.1 calls `N8` "an explicit, named, mechanically evaluated precondition", and §12.2 says Generation B
must not execute until the nine items "exist and verify". **The gate is not yet a checkable precondition.**
No evaluator, no evidence artifact, no per-item check, no exit code and no code-path for `N8` are defined;
`GENERATION_B_TIER1_GATE_UNMET` (§11.1) names the condition but the spec never says what produces it.
Items 1, 8 and 9 are prose requirements ("consumes the frozen `S1` directly", "Relevant entitlement-key
closure", "fails closed rather than truncating") that a producer-authored boolean, a caller-supplied path
or a "this now exists" claim could satisfy. Item 3 is explicitly satisfiable by a caller-supplied path
(§12.2.3), which is the exact hazard the review's guarantee 6 identified. **Required but unstated:**
which of the nine items are verified by a *machine check* on repository bytes; the verifier command,
expected output and failure code per item; and a rule that the `N8` evaluation is itself performed by a
non-producer or re-runnable independently. Answer to the brief's question: yes — at least items 1, 3, 8
and 9 are stated so that a producer-authored boolean or caller-supplied path can satisfy them.

## 4. `LD-6` reproduction

`LANE-D-security-adversarial.md` §5.6 (`:326–358`) reproduced against the tracked artifact today:

```
$ python3 -c "import json,hashlib,pathlib; p=pathlib.Path('docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json'); d=json.loads(p.read_text()); c=[x for x in d['checks'] if x['check_id']=='C07_entitlement_inventory'][0]; print(c['status']); print(c['evidence'][0]['source']); print(d['configuration_binding']['entitlement_inventory_digest'])"
PASS
/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.entitlements
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
$ shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  .stage-b-build/StageBSandboxRunner.entitlements
```

- Recorded `C07` status: **`PASS`**. Recorded source: **`.stage-b-build/StageBSandboxRunner.entitlements`**.
  Recorded `entitlement_inventory_digest`: **`c6e5d058…`**. Digest of the bytes at that path today:
  **`3a2c93d0…`** (803-byte file). The other side file is `codesign-entitlements.txt` = `93dfdaa2…`.
- This is the repository's only tracked `C07` `PASS` (the sibling `…-attempt.json` is `NOT_OBSERVED`).
- **Detection confirmed absent.** `_entitlement_check` computes `inventory_digest = digest_bytes(raw)` from
  the *same* path it records as `source` (`scripts/target-safety-validate.py:122–152`, recording at
  `:235`), and `derive_target_safety_state` checks only digest *shape* (`src/gate0/feasibility/macos_stage_b_target_safety.py:445–447`).
  `grep -rn "entitlement_inventory_digest" --include=*.py src/ scripts/` returns only shape/`run_config`
  comparisons — no code hashes the named source path and compares it to the recorded digest.
- The spec states this honestly: §12.3 `:562–568` and §14.2 `:636–638` list `LD-6` as a standing residual
  "outside this turn's write authority". **Not a spec blocker**, but its class (a producer-supplied
  `source`/`digest` pair nothing re-derives) is exactly A-5/A-7/A-10 and is closed by the B1 mechanism,
  not by this specification.

## 5. Byte/semantic audit (§8)

§8's five rows were checked against the historical design and the review's guarantee-7 audit. The single
permitted semantic relation — `parsed(S8) == parsed(S2)` — **is correctly bounded**: it is scoped to "two
legitimate serializations of the same plist", with raw-byte equality explicitly forbidden across the
serialization boundary, and both neighbouring relations (`bytes(scratch) == S2`; `sha256(S8) == c6e5d058…`)
remain byte-exact. The generation-local-reproducibility row is explicitly "necessary but strictly weaker
than B1" and "never substitutes" — matching historical §5.7b and the review's R9. **No relation is weaker
than the authority requires.** Residual gap is not in §8 but in §11.1/§12.2: under `OD-1(b)` the byte-exact
`B1` row is superseded and the value-level allowlist that would replace it does not exist (B2). Two
editorial notes: "Scrarch" (`:325`) and `parsed` semantics (deep, type-sensitive plist equality) are not
defined, though the text implies full structural equality.

## 6. Non-weakening comparison

Compared against `docs/audits/2026-09-19-…-reproducibility-recovery-design.md` (blob `1454b464…`, sha256
`60a96dc0…`, 1593 lines; verified) and the architecture-reset review's R9/R10/R12:

- **B1 constant — retained, not weakened.** Spec `P8`/§8 use
  `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`, identical to historical §5.7b
  (`:808`). ✓
- **Scratch-copy preconditions (`RD-1`) — retained.** Historical `:651–679` requires three simultaneous
  conditions (scratch build root; recorded canonical output root; canonical script copy) and forbids
  pointing the build at tracked `A1`/`A2`. Spec §7.2 requires the same three simultaneously, adds "never a
  freshly re-run discovery" (a strengthening for `C-3`), and keeps the "satisfying only some makes `P8`
  false" consequence. ✓
- **Retention audit — WEAKENED.** Historical §5.7.4 (`:768–800`) is a positive two-branch rule: every
  digested artifact must be **(a)** inside the generation run directory and **present in `E`**, or **(b)** a
  tracked path that already existed at `S`; audited mechanically by `git ls-files --error-unmatch` against
  the staged package, with `.stage-b-build/`, scratch and `swift build` products excluded. The review's R10
  states the stronger form "resolves to a path present in `E`'s tree". Spec §7.4 substitutes "Every digest
  recorded in `S5`…`S12` must resolve to a **retained path**" — an undefined term — and `EVIDENCE_NOT_RETAINED`
  covers only "whose only home is scratch". A digest naming an untracked non-scratch path (e.g. `/tmp/…` or
  a build product outside `.stage-b-build/`) satisfies the new wording. See **B4**.
- No other predicate relaxation found; §3.3's claim that B1, the scratch preconditions, the retention audit
  and `MB-4` are "carried forward unchanged in substance" is **false for the retention audit**.

## 7. `MC-3` inheritance verdict

The review's `MC-3` (`:99–131`) is two channels: **E-i authorship** (selector inside a generation-authored
artifact) and **E-ii temporal** (rewrite the pre-build portion before the result commit).

- **E-ii: closed.** `S5`/`S6` are external owner nodes (`I-5`), resolved from history strictly prior to
  `S0` (\(P1\)), `S1`/`S3` echoes are cross-checked by `P3`, and `P4` invalidates the anchor on any
  post-`S7` amendment. A generation cannot select or amend the branch.
- **E-i: closed only in the weaker, disclosed sense.** The selector is externalized out of the generation's
  frozen content, so `P1`–`P5` bind it to a repository object. But `authority` (§9.2, required) is consumed
  by no predicate and there is no owner-identity allowlist, so "owner-authored" rests on the field's
  presence alone. Spec §9.5 discloses exactly this ("does not make it tamper-proof against a colluding
  writer of the authority ref") and renounces `TAMPER_PROOF_OWNER_SIGNATURE`. **Verdict: the specification
  closes the two channels the review named, within the limits the repository can support, and does not
  overclaim** — but §14.1's "Closed by externalization plus binding" and `I-10` are contradicted by the
  unconsumed `authority`/`applicable_spec`/`applicable_plan` fields (B5). Closing `MC-3` at the human level
  would require an identity/signature mechanism the spec is forbidden to add (spec §42); that requirement
  is correctly *not* stated as met.

## 8. BLOCKERS

1. **`S8`/`S9` are not bound to the artifact that was built.** §12.2: "the verifier has a **real bundle/app
   input surface**; `S8`/`S9` are verifier-derived" and `P9`: "produced by the verifier from the actual
   signed bundle through a real input surface". Defeat path (A-5/A-7/A-9): the producer builds/signs the
   real bundle, then points the verifier at any other signed bundle whose extraction matches `S2`; no
   predicate in §6 compares the measured bundle's path or per-file identity to `S3`'s recorded output root
   or to a signer-produced artifact, and `S9` ("sorted per-file digests") has no comparison source.
   Material: guarantee 7 / `I-7` becomes unenforceable and the `OD-1(b)` branch has no measurement of the
   real bundle. Minimal correction: derive the measured path from `S3`/`N4` (never a CLI argument), and add
   a predicate equating `S9`'s per-file digests with a signer-produced (or build-root) app identity.
2. **The `OD-1(b)` value-level closure has no mechanism.** §9.4.4 and §12.2.8 require "additional
   value-level entitlement closure"/"Relevant entitlement-key closure for the selected OD path", but §6
   contains no allowlist predicate, §11.1 has no allowlist failure code, and no allowlist source/owner is
   stated (M4: `ENTITLEMENT_ALLOWLIST_VIOLATION` exists in no `.py` file). Defeat path (A-4): on the only
   branch where `B1` is removed, widen entitlement *values* while preserving the key set — nothing fires.
   Material: the anti-widening guarantee is unconditional in the historical design's `B1` but conditional
   and unoperationalized here. Minimal correction: name the allowlist's authority source, add a predicate
   evaluated at `N4`/`N5` and a code in §11.1.
3. **`N8` is not a mechanically checkable gate.** §4.1: "an explicit, named, mechanically evaluated
   precondition"; §11.1: `GENERATION_B_TIER1_GATE_UNMET` = "the §12.2 prerequisite set does not exist and
   verify". Defeat path (A-9): nothing defines the evaluator, the per-item check, the evidence artifact or
   the exit condition; items 1, 3, 8, 9 are satisfiable by producer-authored prose, a boolean, or a
   caller-supplied path. Material: "Generation B MUST NOT EXECUTE" is a sentence, not a precondition.
   Minimal correction: a per-item machine check with command + expected output + failure code, plus an
   `N8` evaluation that a non-producer can re-run from repository bytes.
4. **The retention audit is weakened and `EVIDENCE_NOT_RETAINED` is unenforceable.** §7.4: "Every digest
   recorded in `S5`…`S12` must resolve to a retained path" — "retained" is undefined, and the historical
   §5.7.4 / review `R10` positive rule (present in `E`'s tree, or a tracked path existing at `S`; checked by
   `git ls-files --error-unmatch` on the staged package) is dropped. Defeat path (A-8): record a digest
   whose bytes live at an untracked non-scratch path; `EVIDENCE_NOT_RETAINED` ("only home is scratch") does
   not fire. Material: the package stops being a self-contained audit surface. Minimal correction: restore
   the two-branch rule and the mechanical resolution check, and state the home of `S8`/`S9`.
5. **The declared closed vocabulary and `I-10` are not closed.** (a) §9.2 requires `authority`,
   `applicable_spec` and `applicable_plan`; no `P1`–`P13` consumes them, so a ruling for a different
   spec/plan by an uncheckable author passes `P1` — the exact `O-14`/`O-15` class `I-10` and §14.1 claim to
   kill (A-8). (b) `P5` (one-shot consumption) and `P12` (generation-identity separation) have **no failure
   code** in §11.1, and `P2`'s "expired/revoked/stale" conditions have none either, so those predicates
   cannot fail closed into the declared vocabulary (A-3/A-10). (c) §11.1's heading says "18 codes" while
   the table has **26** rows and §3.4 says 26 (M7) — the same count error `C-1` exists to eliminate.
   Minimal correction: consume or demote the three fields; add the missing codes (or delete the
   predicates); fix the heading to 26.

## 9. NON-BLOCKING COMMENTS

1. **Sub-stage identifier collision.** §2.2 `C-2` and §3.1's "Created at" column use `N7a`/`N7b`/`N7c`
   (`S11`/`S12`/`S10`), while §3.4, §4.1, §4.2, §4.5, `P10`, `P13` and §11.1 use `N6a`/`N6b`/`N6c`. Only six
   `N7[abc]` mentions exist against 21 `N6[abc]`; a `V-6` "one creating stage" check cannot resolve. This
   is the `C-1` defect class recurring inside the correction for it.
2. **`I-1` ordinal vs §3.1 consumer column.** §3.1 says `S4` is "Consumed by `S2`"; the spec's own
   convention (e.g. `S1` "consumed by … `S2`") makes that a digest edge `S2 → S4`, requiring
   `ord(S4)=3 < ord(S2)=2`, which §4.3 forbids. Still acyclic, but `I-1`'s "DAG by construction" proof and
   `V-4` are invalid as written (A-11). Renumber `S4` to ≤ 1 or state that `S2` does not digest `S4`.
3. **`§7.1` anchor-set wording.** "a normative verifier constant **equal to the set of paths `S7` adds**"
   reads self-referentially; state the literal `{S1,S2,S3,S4}` and require a bidirectional diff equality
   with `PREBUILD_ANCHOR_NOT_FROZEN` otherwise.
4. **`§8` typo** "Scrarch bytes" (`:325`); define `parsed` as deep, type-sensitive plist equality.
5. **Size discipline.** 663 lines is inside the 500–800 target but the memo contract's `V-13` ceiling is
   900 — compliant; no action.
6. `LD-6` remains live and undetected as disclosed; recommend recording it as an open item in the run
   ledger of this spec turn if not already done (not a spec defect).

## 10. Verdict

**`R3_BLOCKED`** — 5 blockers. The DAG's acyclicity, owner-ruling externalization, fail-closed B1 default,
anchor byte equality and byte/semantic discipline are sound and independently confirmed, and §12.3's
measured gap statement is accurate in every particular I reproduced. The specification is blocked because
the verifier-derived measurement chain (`S8`/`S9`) is unbound to the built artifact, the `OD-1(b)`
value-level closure has no mechanism, the Generation-B gate `N8` is not mechanically evaluable, the
retention audit was weakened relative to the historical design, and the spec's own `I-10`/closed-vocabulary
discipline is violated by its own field set and failure table.
