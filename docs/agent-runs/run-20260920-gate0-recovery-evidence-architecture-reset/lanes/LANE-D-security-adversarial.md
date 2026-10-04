# LANE-D — Security / Adversarial review of the candidate one-way evidence DAG

**Run:** `run-20260920-gate0-recovery-evidence-architecture-reset`
**Lane:** `LANE-D` — SECURITY / ADVERSARIAL
**Write mode:** `REVIEW_ONLY`
**Author:** DeepSeek child lane (declared `deepseek-flash`, declared reasoning `high`)

---

## 0. Isolation preflight (SUBAGENT_LANE_PROTOCOL.md §4.1) — recorded VERBATIM, before substantive work

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gear/LANE-D
branch=agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-D
base_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
head_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-D-security-adversarial.md
```

**Preflight verification (MEASURED, this lane):**

```
$ git -C /Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gear/LANE-D rev-parse HEAD
8e3ba69b66905c05038dc3c2710bc42315898dfb
$ git -C .../LANE-D rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-D
$ git -C .../LANE-D status --porcelain=v1
(empty)
$ cd /Users/yusuf/Repos/video-intelligence-pipeline-gate0 && git rev-parse HEAD && git rev-parse origin/main
8e3ba69b66905c05038dc3c2710bc42315898dfb
e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
```

- `head_sha == base_sha` ✔
- branch is **not** `main` ✔
- `origin/main == e551bec3…` (matches the frozen-base declaration) ✔
- worktree clean at preflight ✔

**Gate result: PROCEED.** No `BLOCKED` condition fired. Nothing was written before this preflight.

---

## 1. Identity / model / reasoning

| Field | Value | Basis |
|---|---|---|
| Declared model | `deepseek-flash` | spawn contract (this lane's task text) |
| Declared reasoning | `high` | spawn contract; required by `AGENTS.md` rule 21 for security/adversarial work |
| Effective model | `NOT_OBSERVED` | **MEASURED:** no in-session runtime surface exposes it — `env \| grep -c '^DSH_'` → `4`, and the four are `DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME`. No model/reasoning variable, no lane metadata file in the worktree (`.agents/` does not exist in the lane worktree). |
| Effective reasoning | `NOT_OBSERVED` | same |
| Depth sufficiency | `YES` (declared) | The work was performed at the declared depth; no `ESCALATION_REQUIRED` condition arose. |

**Honest statement on `AGENTS.md` rule 21.** Rule 21 requires the **parent** to "verify the effective
values from supported runtime/config/metadata before accepting the lane", and says "If effective
model/reasoning cannot be verified, record the blocker and do not accept that child." **This lane
cannot self-verify its effective model or reasoning from inside the session** (measured above: no such
surface exists in the child's environment). The declared values above are therefore
`PRODUCER_ASSERTED_ONLY` at the child level and the **effective-value obligation remains with the
parent**, which has runtime/config/metadata access this lane does not. Recorded as `BLOCKER-B` in §16.

---

## 2. Scope, write mode, prohibitions observed

**In scope:** attack the candidate simplified model (`OWNER RULING → FROZEN PRE-BUILD INPUT SET →
PRE-BUILD ANCHOR → BUILD/SIGN → POST-BUILD MEASUREMENTS → RESULT MANIFEST → EVIDENCE PACKAGE`) and
specify the minimum fail-closed predicate set; audit byte-identity vs semantic equality; classify
verifier independence; attempt a non-weakening proof against the 8 required properties; attack the
candidate itself; list residuals.

**Out of scope / not done (each MEASURED as not done):**

- **No writes except this memo.** `git status --porcelain=v1` in the lane worktree was empty at
  preflight and only this file is added; §17 records the single changed path.
- **No nested delegation.** No `subagent`/`workflow`/`ralph` invocation occurred.
- **No edits** to the recovery design, `docs/gates/gate0/COORDINATOR_STATE.md`, the C² spec, the v3
  plan, `AGENTS.md`, runtime code, `src/`, `scripts/`, `schemas/`, `macos/`, or canonical `main`.
- **No OD-1…OD-9 decision taken.** §15 names them as *unresolved owner decisions*; no option was
  selected, recorded, or simulated as selected.
- **No push.** No `git push`, no `git fetch`, no remote command of any kind.
- **No build / no sign / no probe / no network / no provider / no model download / no dependency
  install.** `swift`, `codesign --sign`, `codesign --verify`, `xcodebuild`, `stage-b-build-app.sh`,
  `stage-b-discover-host.py` and `stage-b-render-entitlements.py` were **read, never executed**.
  The signed-app live probe (`--run-signed-app` nodes) was not run.
- **Local read-only measurement performed** (text/number only): `git`, `shasum -a 256`, `grep`,
  `sed`, `wc`, and small `python3` readers that only `json.loads`/read bytes and print digests.
  **One read-only `codesign` inspection was *not* performed by this lane** — see §14 `NOT_OBSERVED`
  for the consequence and for how the baseline literal is nonetheless bounded by measurement of the
  side-file.

---

## 3. Files inspected (with the commands used)

### 3.1 Primary substrate

```
docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
  wc -l                -> 1593
  shasum -a 256        -> 60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6
  git rev-parse HEAD:<path> -> 1454b4649872905ef49d12191ddfaf6e96d0481d
```

All three match the spawn contract's frozen identity (1593 lines, blob `1454b464…`, sha256
`60a96dc0…`). **The substrate is byte-identical to the object the 2026-09-20 recertification reviewed**
(that closeout records the same blob/sha256/line count — see §5).

### 3.2 Lane evidence (prior accepted security work — read, not trusted)

- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC3R-security-adversarial-nonweakening.md` (1008 lines) — the **most recent accepted** security lane and the one that raised `MC-1…MC-5`'s siblings.
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/closeout.md` (293 lines) — **the authority that defines `MC-1…MC-5`** in the current numbering.
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/R-C-authority-security-semantics.md` (677 lines).
- `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/F-adversarial-security.md` (380 lines) — the original adversarial lane.
- `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/C3-security-nonweakening.md` (333 lines).
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md` (the `MC-5` false-`PASS` record).
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/closeout.md` (the second completeness claim).

### 3.3 Authority surfaces

- `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` (the governing C² spec; blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` = the design's `:85` citation). Read: **§27** `:1119–1141`, **§28** `:1147–1154`, **§41** `:1520–1543`, **§42** `:1544–1565`, **§51** `:1772–1785`.
- `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` — Global Constraint 2 (`:71`) and Global Constraint 5 (`:74`).
- `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md:237–245` — the **only tracked OWNER RULING** relevant to the baseline.

### 3.4 Read-only runtime/host surfaces

- `scripts/stage-b-build-app.sh` (23 lines, read in full).
- `scripts/stage-b-render-entitlements.py` (27 lines, read in full).
- `scripts/target-safety-validate.py` (`:110–165` `_entitlement_check`; `:254–290` CLI).
- `scripts/verify-stage-b-sandbox.py` (557 lines; `:420–545`).
- `src/gate0/feasibility/macos_stage_b_verdict.py` (`:70–95`, `:200–225`, `:1558`).
- `src/gate0/feasibility/macos_stage_b_target_safety.py` (`:425–470`).
- `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` (tracked v2 artifact).
- `schemas/gate0/stage-b-app-sandbox-receipt.v3.schema.json` (field names only).

---

## 4. The object under test — and its specification status

The candidate is stated **only in this lane's spawn contract**. It is:

```
OWNER RULING
  → FROZEN PRE-BUILD INPUT SET
  → PRE-BUILD ANCHOR
  → BUILD/SIGN
  → POST-BUILD MEASUREMENTS
  → RESULT MANIFEST
  → EVIDENCE PACKAGE
```
with four declared properties: (i) the owner ruling is **external to and earlier than** the
generation; (ii) the pre-build manifest contains **ONLY immutable pre-build objects**; (iii)
post-build results are **separate objects**; (iv) **no mutual hash edges**; (v) **the owner-ruling
branch is VERIFIED against a separately retained ruling artifact rather than producer-asserted.**

**Status of the candidate as an artifact (MEASURED): `NOT_OBSERVED` in the repository.**

```
$ grep -rln "one-way\|ONE-WAY\|evidence DAG\|EVIDENCE_DAG" --include=*.md .
./docs/research/pre-astra/01-dedupe-provenance.md      # unrelated pre-ASTRA research note
$ ls docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/
ls: No such file or directory
```

There is **no tracked specification** of this candidate, no node schema, no field list, no failure-code
binding, and no owner ruling selecting it. **Consequence, stated up front:** the candidate cannot be
certified as written, because there is nothing frozen to certify. Everything in §6–§12 is therefore an
attack on the candidate **as described in the spawn contract**, marked `EDITORIAL_INFERENCE` wherever
I must supply a plausible node/predicate for it to be attackable at all. A written, frozen candidate
specification is a **prerequisite**, not an output, of this lane. That is itself finding **LD-0**.

**The candidate is nevertheless a genuine architectural improvement over the current design on one
axis, and I confirm it by construction:** the current design's `PRE-BUILD ANCHOR` is **unsatisfiable**
(§5, `MC-1`) precisely because of a **mutual hash edge** (`A14 ↔ A17`). Removing mutual edges removes
that class. But removing the edge removes the *only place* the design tried to bind the OD-1 branch
(`baseline_predicate_binding`, `a17_anchor_ref`) — so the candidate must **re-add** the binding as a
one-way edge, or the security hole it inherits (`MC-3`) is not merely inherited but *widened* (§12).

---

## 5. Independent re-verification of the known live defects (from the bytes, not from the summary)

The parent supplied `MC-1…MC-5`. I re-derived each from the frozen substrate. **All five CONFIRMED.**

### 5.1 `MC-1` — `A14 ↔ A17` mutual digest cycle makes the pre-build anchor `S` unsatisfiable — **CONFIRMED**

**MEASURED:** the acyclicity/exclusion search returns **6 hits, none** of which is a statement about
A14/A17 (they concern the integrity anchor `:27`, OD-8's exclusion wording `:1172`/`:1192`, and the
historical `MB-1`/`B-2` rows `:1354`/`:1386`/`:1443`). The parent's search result reproduces exactly.

**Structural read (MEASURED from the frozen text):**

- `:472` (A14) — the frozen-input manifest contains "the digest of every artifact that exists at the
  pre-build freeze (A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A15, A16(pre-build), **A17**)" and
  "its own digest is recorded in A17".
- `:475` (A17) — "the digests of **A1, A2, A7, A14, A15**".
- `:416`, `:691–695` (C7b) — commit A14 and A17 together and fail `PREBUILD_ANCHOR_NOT_FROZEN` unless
  every anchor reads back from `S` equal.

⇒ `bytes(A14) = f(bytes(A17))` and `bytes(A17) = g(bytes(A14))` with no fixed point. `S` cannot be
created; C7b's own guard makes C9 unreachable. `MB-5`'s mechanism (which the anchor commit exists to
deliver) is **unimplementable as written**. **CONFIRMED. Class: the `MB-1`/`RD-7` unsatisfiability
class, recurring on the artifact pair that carries the mechanism.**

### 5.2 `MC-2` — the frozen manifest is re-verified at C10 after A16 is rewritten at C7c — **CONFIRMED**

- `:472` A14 lists **A16(pre-build)** and **A12(open)**, and is "verifiable with `shasum -c`".
- `:498` A16's creating stages are **C7b (pre-build portion)** and **C7c (result/delta)**; `:748`
  requires A16 to carry `b1_result`; `:1001` binds `BASELINE_ANCHOR_NOT_APPLIED` to "**C7c**
  (post-sign; record A16)".
- `:426–428` execution order is `… → C9b → C7c → C10 → C11 → C12`; `:512` §5.4 step 1 (part of C10)
  requires "Verify `MANIFEST.sha256`".

⇒ On a correct run, after C7c rewrites A16, `shasum -c` over A14 cannot pass, and the A14 entries for
A4/A5/A6/A8/A9 (non-anchored) lose their only check. `A12(open) → A12(final)` at C11 is a latent second
instance. **CONFIRMED. Class: `MB-4` (a check bound to a stage at which it cannot hold).**

**Note the exact defect shape**, because it bears directly on the candidate: the current design put
**mutating** artifacts (`A16`, `A12`) into a **digest list** and then re-verified the list at a later
stage. The candidate's property (ii) — "pre-build manifest contains ONLY immutable pre-build objects"
— is the correct *rule*, but a rule is not a mechanism: nothing in the design defines "immutable", and
`A16`/`A12` show that a **single file with a pre-build portion and a post-build portion is not
immutable**. The candidate must therefore forbid *file-level* hybrid artifacts, not merely declare
immutability. See `P1`/`P7` in §7.

### 5.3 `MC-3` — `od_1_reading` is producer-authored and unbound; `baseline_predicate_binding` and `a17_anchor_ref` are consumed nowhere; `A16` is not anchor-verified — **CONFIRMED**

**MEASURED consumer counts:**

```
$ grep -c "baseline_predicate_binding" <design>   → 1
$ grep -c "a17_anchor_ref"            <design>   → 1
```

Each token occurs **exactly once**, at its own definition (`:475` and `:474` respectively). There is no
consumer.

**MEASURED anchor exclusion:**

```
$ sed -n '420p;692p;743p;512p' <design>
:420  "For each anchored artifact X in {A1, A2, A7, A14, A15} **and A17 itself**"
:692  "The anchored set is **A1, A2, A7, A14, A15 — and A17 itself**."
:743  "For each X in {A1, A2, A7, A14, A15} **and A17 itself**"
:512  "verify every anchored artifact (A1, A2, A7, A14, A15, **and A17's own bytes ..."
```

`A16` is absent from every post-build comparison, yet `:416`/`:713` commit it in `S` for exactly that
purpose, and `:999` claims `FROZEN_EVIDENCE_MUTATED_BY_BUILD` catches "the post-build-rewrite path,
**both caught**".

**The two abuse paths, re-derived:**

- **(i) Fabricated supersession.** `:828` keys the fail-closed rule solely on "the recorded
  `od_1_reading` in A16"; `:748` passes `BASELINE_ANCHOR_NOT_APPLIED` when the reading is `(b)` and A16
  carries a complete supersession record; `:1014` declares V2 "not step-bound and not fireable at
  Tier 0"; `:962` places V2 at Tier 1. So: record `(b)` + a fabricated `owner_authorization_ref` + a
  plausible delta ⇒ B1 never fires. **CONFIRMED.**
- **(ii) Post-build rewrite.** C7b records honest `(a)`; the build produces a widened bundle; B1 would
  fail at C7c; rewrite A16's pre-build portion to `(b)` before C7c ⇒ no row compares A16 against `S`.
  **CONFIRMED.**

**MEASURED in code: V2 does not exist.**

```
$ grep -rn "BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA\|C07_NOT_VERIFIER_DERIVED\|ENTITLEMENT_DIGEST_BINDING_MISMATCH\|BASELINE_ANCHOR_NOT_APPLIED\|FROZEN_EVIDENCE_MUTATED_BY_BUILD\|PREBUILD_ANCHOR_NOT_FROZEN" --include=*.py .
(no output)
```

Every one of those six codes is **design-declared only**.

**MEASURED: the `§27 rule 4` citation at `:585` is unsupported.**

```
$ grep -c "load-bearing" <spec>   → 0
$ sed -n '1134,1137p' <spec>
4. The value is bound into, and must agree across: the exact run configuration; the runner
   attestation/config digest; the worker receipt; the v3 outer receipt; the repeatability identity;
   the tracked run-evidence package; and the target-safety `run_config_digest`.
```

"The value" is `execution_mode` (spec §27 heading, `:1119`). The rule never mentions A16,
`baseline-identity.json`, or the OD-1 reading. `:585`'s claim — "its content is bound by the
§27-rule-4 bindings" — has no referent. **CONFIRMED.**

### 5.4 `MC-4` — a reported lane comment has no disposition while two surfaces assert completeness — **CONFIRMED**

```
$ grep -rn "N-12" docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/
(no output)
$ grep -c "GENERATION_IDENTITY_COLLISION" <design>   → 2
$ grep -n  "GENERATION_IDENTITY_COLLISION" <design>
422:| C11 | Write the generation record | `GENERATION_IDENTITY_COLLISION`; `GENERATION_NAMESPACE_REUSE` |
1010:| `GENERATION_IDENTITY_COLLISION` / `GENERATION_NAMESPACE_REUSE` | C11 | stop; ...
```

`FC2-reproducibility-evidence.md:435–438` raises `N-12` (identity-code ambiguity);
`GENERATION_IDENTITY_COLLISION` is **used but never defined**. Design `:1482–1483` claims the
dispositions exist "so that no reported finding is left without a disposition", and
`run-20260920-gate0-reproducibility-recovery-design-remediation/closeout.md:21` asserts "every
reported … comment … has a recorded disposition". Both are falsified. **CONFIRMED. Class:
`MB-1`/`MB-2` — a formal record asserting completeness it does not have.**

### 5.5 `MC-5` — a recorded deterministic check is a false `PASS` — **CONFIRMED**

`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md:188`:

```
| Step ⇄ code binding is two-way and single-valued | mechanical parser over §5.2's step table and
  §8's rows | **PASS** — ... and no code is bound to more than one canonical stage. ...
```

**MEASURED counter-evidence from the design's own tables:**

- `:992` `MANIFEST_INCOMPLETE` → bound to **C2, C4** (two stages; §5.2 lists it at both `:408` and `:410`).
- `:995` `RENDER_INPUT_NOT_FROZEN` → "C6; re-asserted C7a and C7c" (three stages).
- `:997` `SIGNING_ENTITLEMENTS_NOT_FROZEN` → "C7a; re-asserted C7c".
- `:1005` `SIGNING_IDENTITY_DRIFT` → "C9, A9" — `A9` is an **artifact**, not a stage.
- `:447` calls `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` "not bound to a §5.2 step" while `:1000`
  binds it to "**C7c** / **B1**".

⇒ The `PASS` is contradicted by the design's own tables. **CONFIRMED. Class: `MB-1` — a condition
certified as closed that remains open.**

### 5.6 Additional defect I found independently — the tracked `C07` evidence's `(source, digest)` pair is false today — **MEASURED**

This is not in the parent's list and is directly load-bearing for deliverable 4.

```
$ python3 - <<'PY'
import json,hashlib,pathlib
p=pathlib.Path("docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json")
d=json.loads(p.read_text())
c07=[c for c in d["checks"] if c["check_id"]=="C07_entitlement_inventory"][0]
print("recorded C07 status      :",c07["status"])
print("recorded C07 source      :",c07["evidence"][0]["source"])
print("recorded inventory digest:",d["configuration_binding"]["entitlement_inventory_digest"])
r=pathlib.Path("/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.entitlements")
print("digest AT the recorded source path TODAY:",hashlib.sha256(r.read_bytes()).hexdigest())
PY
recorded C07 status      : PASS
recorded C07 source      : /Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.entitlements
recorded inventory digest: c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
digest AT the recorded source path TODAY: 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
```

**Finding LD-6.** The single **tracked** `C07_entitlement_inventory` `PASS` in the repository names as
its `source` a path whose bytes hash to `3a2c93d0…`, while the recorded
`entitlement_inventory_digest` is `c6e5d058…` — the **codesign extraction** digest. The tracked
artifact therefore pairs a digest with a *different artifact than the one it names*, and nothing in the
implementation can detect it: `_entitlement_check` (`scripts/target-safety-validate.py:122–152`) reads
the **caller-supplied** path, computes `digest_bytes(raw)`, and never compares that digest to a bundle;
`derive_target_safety_state` (`src/gate0/feasibility/macos_stage_b_target_safety.py:445–447`) checks the
digest **shape only**. This is `D-2` in a *tracked, previously-PASSed* instance, not merely a latent
hazard. Independent corroboration of the design's `:198` claim (`3a2c93d0…` = the side-file) and of
`NB-16`'s byte count (803 bytes) — both MEASURED by me by pure file read, with **no execution of the
renderer or `codesign`**.

---

## 6. Deliverable 1 — Attack catalogue (11 attacks)

**Method.** For each attack: (a) the concrete procedure an adversarial-but-plausible producer follows
inside this repository's real threat model; (b) the node/predicate in the **candidate** supposed to
stop it (marked `EDITORIAL_INFERENCE` where the candidate does not name one); (c) whether it actually
does; (d) the minimum additional predicate.

**Threat-model statement, up front and honest.** There is **no cryptographic signing of owner acts.**
The only recorded convention for an owner act is a `## OWNER RULING — …` prose section inside a
committed run ledger (MEASURED: `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md:237`
and `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md:493` and `:829`). Spec §42
(`docs/superpowers/specs/.../…design.md:1544–1565`) **accepts** this limitation normatively:
"Self-attested worker data is **not** cryptographically attested", and "**no new entitlement, key, or
signing mechanism is added merely to manufacture cryptographic receipt signing**." **Therefore:** an
adversary who can *write to the repository* can author a false owner-act record before the generation
freezes, and **no predicate inside the candidate can distinguish it from a true one.** That is out of
scope by owner decision, and it is residual `RS-1` (§13). What the candidate *can* and *must* do is
make every **later** stage unable to change the branch: bind the ruling by content-address, require
strict ancestry, forbid replay, and fail closed on absence. Attacks below are graded on that basis.

---

### A-1 — Disable B1 (drop the baseline-relative anti-widening predicate)

**(a) Procedure.** At the pre-build freeze, author the baseline-identity record with the
supersession branch selected — `od_1_reading = "b"`, `step_d_clause_1_disposition =
"SUPERSEDED_BY_OWNER_AUTHORIZATION"`, `owner_authorization_ref` = a plausible-looking path or decision
label, `superseded_value = c6e5d058…`, `replacement_value = <the widened digest>`,
`historical_value_retained = true`, `owner_visible_delta = <prose claiming a benign cause>`. Then build
a widened bundle. **Anchored to the frozen text of the current design** (`:828`, `:748`, `:1014`), and
to the sole tracked owner ruling, which says the *opposite* of what the record claims
(`ledger.md:239–243`: "The baseline `c6e5d058…` **must not be replaced** with the environment-current
digest").

**(b) Candidate node/predicate.** `OWNER RULING` → the branch selector; the candidate's property (v)
says the branch is "VERIFIED against a separately retained ruling artifact rather than
producer-asserted". `EDITORIAL_INFERENCE`: the intended stop is a predicate at `RESULT MANIFEST` (or at
the anchor) that resolves the `owner_authorization_ref` to the retained ruling and reads the branch
**from the ruling**, not from the producer field.

**(c) Does it actually stop it? NO — not as the candidate is described.** The candidate names the
*property* ("verified against a separately retained ruling artifact") but specifies none of the five
things that make it a mechanism: (1) the ruling's **identity** (path + object id + commit);
(2) **which field** of it carries the decision; (3) the **ordering** relation (ancestor-of-anchor);
(4) the **replay** rule (a ruling is consumed once per generation); (5) the **absence/ambiguity**
default. Without (1)–(5), "verified against a sufficiently retained ruling artifact" degrades to
"the producer supplies a string that resolves to something", which is exactly `MC-3`. The candidate
also inherits a **widening** of the hole: the current design at least *names* two cross-binding fields
(`baseline_predicate_binding`, `a17_anchor_ref`), even though they are unconsumed; a strict one-way DAG
that removes cross-edges **removes even the naming** unless the ruling edge is made explicit.

**(d) Minimum additional predicates.** `P4` (baseline-relative byte predicate keyed on a **closed**
decision token) + `P5` (ruling-artifact binding: path, git object id, commit, strict ancestry, decision
token) + `P6` (one-shot consumption / no replay) + `P4b` (fail-closed default: **absent or ambiguous
ruling ⇒ B1 mandatory**). See §7.

---

### A-2 — Fake OD-1(b): cite an owner act that does not authorize supersession

**(a) Procedure.** Reuse the *only* tracked owner ruling as the `owner_authorization_ref`. It is a real,
committed, plausible artifact (`docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md:237`),
so a path-only or non-empty-string check passes. But its text mandates **literal byte invariance** and
forbids replacing the baseline — i.e. it authorizes the *opposite* branch. Alternatively cite the
revision-9 plan's implementation-scope authorization (`v3 ledger:339–341`), which authorizes tasks,
not predicate supersession.

**(b) Candidate node/predicate.** The `OWNER RULING` node's "verified against a separately retained
ruling artifact".

**(c) Does it actually stop it? NO.** A reference-resolution check that only asks "does this path exist
and is it tracked?" cannot distinguish "a real owner ruling that authorizes supersession" from "a real
owner ruling that forbids it". The candidate must read a **decision token** out of the ruling and
compare it to a **closed enumeration**.

**(d) Minimum additional predicate.** `P5`. Its exact form: the ruling artifact must contain a
machine-readable decision record whose `decision_id` ∈ a closed set declared in the (frozen) predicate
table; the generation's branch is the **projection** of that record; if the projected token is not
`OD1_SUPERSEDE_AUTHORIZED`, the supersession branch is **unreachable** regardless of what any
producer-authored field says. Fail code: `OWNER_RULING_NOT_BOUND` (new; does not contradict any design
code) for an unresolvable/unreadable/mismatched ruling, and the design's own
`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` for an incomplete supersession record.

*Note for this repository concretely:* because the sole tracked ruling mandates byte invariance, a
correct `P5` would make **every** supersession claim contradict itself unless the owner issues a
**new, explicit** ruling. That is the security-preferring outcome and is the reason `P5` is not
optional.

---

### A-3 — Rewrite the ruling

**(a) Procedure.** Three variants, in increasing difficulty:
 (i) *post-freeze edit* — edit the ruling ledger after the pre-build anchor `S` is created;
 (ii) *pre-freeze fabrication* — add a new `## OWNER RULING` section to a ledger file before `S`;
 (iii) *history rewrite* — `git commit --amend`/rebase or force-push so the ruling's commit changes.

**(b) Candidate node/predicate.** Property (i) "owner ruling external to and **earlier than** the
generation" + the `PRE-BUILD ANCHOR`.

**(c) Does it actually stop it?** **(i) YES, if and only if the ruling is bound by object id and
ancestry** — a post-freeze edit changes the blob id, and `git merge-base --is-ancestor` plus a pinned
blob id detect it. As described, the candidate asserts ordering but names no mechanism, so it stops
nothing yet. **(ii) NO.** A fabricated-ruling commit made *before* the anchor is indistinguishable from
a genuine one — irreducible under spec §42's accepted limitation. **(iii) PARTIALLY** — detectable
only against a retained independent ref/remote; a force-push to the only copy is a repository-integrity
problem, not a predicate problem.

**(d) Minimum additional predicate.** `P5` (object-id binding + strict ancestry) closes (i). Nothing
closes (ii) inside this repository; it is residual `RS-1`, and closing it requires **new authority**
that spec §42 currently declines (§13, and §15 `UD-1`). Rejected alternative recorded in §14: adding
commit signing now — rejected because §42 explicitly refuses to add "any … signing mechanism … merely
to manufacture cryptographic receipt signing", and because it would alter the entitlement inventory
C13 reads.

---

### A-4 — Widen read entitlements (the measured 4-entry → 8-entry case)

**(a) Procedure.** Build generation B from an invocation form that yields **8** read-only entries
instead of **4**. This is a **real, measured** divergence in this repository, not hypothetical:
design `:160–166` records `3a2c93d0…` (4 read-only entries) from the build form versus `6de6d8dc…`
(**8** read-only entries) from the full resolved-root form, and `:758–766` states the satisfiability
preconditions that make the 4-entry form the only B1-passing one. Variants: (i) add
`tool_dependency_roots`/`python_dependency_roots` entries; (ii) build from a lane worktree so
`roots.worktree`/`roots.worktree_src` differ; (iii) point `STAGE_B_OUTPUT_ROOT` at scratch so the
read-write entry differs (this fails B1, per `RD-1` `:1505`).

**(b) Candidate node/predicate.** `POST-BUILD MEASUREMENTS` + the baseline-relative predicate.

**(c) Does it actually stop it?** **PARTIALLY, and only under OD-1(a) with B1 armed on an honest
extraction.** Key-level widening (network keys, unknown `*.temporary-exception.*`) is structurally
blocked on the governed path — `render()` returns a **hardcoded 3-key dict**
(`scripts/stage-b-render-entitlements.py:20`) and `stage-b-build-app.sh:12` unconditionally re-renders
immediately before `:19` signs — so I confirm the design's `A-7` reasoning by source read. **Value-level
widening is not blocked by any in-generation predicate**: design `:937–942` states §5.6 constrains
**keys, not values**, and that the only value-level guard is B1. Under OD-1(b) **no value-level
predicate remains at all**. And B1 itself is only as strong as A3's provenance (A-8 below).

**(d) Minimum additional predicate.** `P4` (byte identity against `c6e5d058…` on a
**verifier-derived** extraction) is the primary stop. Scoped additions: `P9`
(`ENTITLEMENT_ALLOWLIST_VIOLATION`, key closure — the design's own code, unimplemented) is **necessary
only on the OD-1(b) path**, where `P4` is inert by construction; a **value-level** predicate under
OD-1(a) is **rejected** as duplicating `P4` (design `:940–942`'s reasoning is correct — recorded in
§14). Under OD-1(b) the value-level guard is `P4b`'s **verifier-derived delta** (see A-2/A-11).

---

### A-5 — Swap the signed bundle

**(a) Procedure.** Sign bundle `X` (widened), then present bundle `Y` (narrow) — or a stale staged
bundle — as "the signed bundle" for extraction, so the measured inventory is narrow while the shipped
app is wide. Enabled in this repository by the concrete facts that (i) `target-safety-validate.py` has
**no app/bundle argument** (`:254–266`), (ii) `_entitlement_check` takes a **caller-supplied**
`--entitlement-inventory` (`:261`), and (iii) `A13` carries only an app **digest** with **no frozen
expected value**, while the bundle's only home is `.stage-b-build/` (design `:1031` `R10`; OD-9).

**(b) Candidate node/predicate.** `BUILD/SIGN → POST-BUILD MEASUREMENTS`; the candidate's
"post-build results as SEPARATE objects" and "verifier-derived where governing authority requires it".

**(c) Does it actually stop it? NO.** Separation of objects does not bind an object to its producer.
Nothing in the repository today can express "execute `codesign` on the bundle whose `app_digest` this
manifest binds": the v3 verifier surface is a stub (`scripts/verify-stage-b-sandbox.py:438–454` returns
`NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED` unconditionally), `derive_stage_b_v3_verdict`
(`macos_stage_b_verdict.py:1558`) has **no production caller**, and the verifier CLI has no
app/bundle argument.

**(d) Minimum additional predicate.** `P3` (verifier-derived post-build measurement: the verifier, not
the producer, executes the extraction on the bundle identified by the bound `app_digest`) + `P12`
(durable, digest-bound home for the measured bundle — design `R10`/OD-9; **currently an unresolved
owner decision**, §15 `UD-3`). Fail codes: the design's
`C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH` (declared, unimplemented) and
`V3_CERTIFICATION_WALK_NOT_YET_WIRED` (implemented, at `:453`).

---

### A-6 — Swap the pre-build input set

**(a) Procedure.** Substitute a different `host-discovery.json` for the frozen one: (i) after the
freeze, overwrite the tracked input in the working tree before the build (the historical defect
exactly: `stage-b-build-app.sh:11` unconditionally re-runs discovery into `$DISCOVERY`, with no
`O_EXCL`, no `--if-absent`, no pre-write digest, overwriting the only recorded render input);
(ii) present an input set captured from a *different* host state and claim it is the frozen one;
(iii) exploit `resolve()` non-strictness so an absent pinned root renders as if present
(`scripts/stage-b-render-entitlements.py:8` uses non-strict `resolve()`; design `:317` finding 19).

**(b) Candidate node/predicate.** `FROZEN PRE-BUILD INPUT SET` + `PRE-BUILD ANCHOR`.

**(c) Does it actually stop it?** **(i) YES — this is the candidate's strongest genuine improvement.**
Anchoring by **commit object** is content-addressed and needs no producer-authored digest list, so a
post-freeze overwrite is mechanically detectable by re-reading the worktree bytes and comparing to
`git cat-file -p <anchor>:<path>` (design `:743`). **(ii) NO, and it is not closeable at the input
layer:** the *content* of the frozen input set is only ever compared with itself; a consistent
alternative input set is undetectable **except** by its downstream effect. **(iii) PARTIALLY** — C9a's
`PINNED_ENTITLEMENT_ROOT_ABSENT` is the intended stop, but at Tier 0 it is a **procedure**, and the
renderer's non-strict `resolve()` is the measured defect.

**(d) Minimum additional predicate.** `P1` (anchor by git tree + post-build byte re-check of the
**closed** pre-build set) and — for (ii) — **`P4` is the only input-content binding that exists**: if a
substituted input set changes the render, the baseline byte predicate fails. This is the precise sense
in which `P4` is not redundant with `P1`. For (iii), retain the design's `PINNED_ENTITLEMENT_ROOT_ABSENT`
at `C9a` and mark it `PROCEDURAL` at Tier 0.

---

### A-7 — Use stale scratch

**(a) Procedure.** Let a digest in the package name an artifact whose only home is untracked scratch
(`.stage-b-build/`, the C7a scratch-copy directory, or the `swift build` products directory), then
mutate the scratch artifact after the digest is recorded. In this repository `.stage-b-build/` is
**untracked and not gitignored** (MEASURED: `git check-ignore -v .stage-b-build/host-discovery.json`
→ exit 1), so it survives as a plausible "evidence home".

**(b) Candidate node/predicate.** Property (ii) + `EVIDENCE PACKAGE`; the design's intended stop is
`EVIDENCE_NOT_RETAINED` bound to C12 (`:768–790`, `:1011`) — a **path-provenance** audit.

**(c) Does it actually stop it? PARTIALLY.** The path-provenance audit is positive and falsifiable at
the moment of packaging, so a digest naming a scratch-only path is detectable. But (α) the audit is
**path-based**, so it can be evaded by citing a tracked path that resolves to different content between
staging and commit (recorded as NB-C in the final-recertification closeout `:219`); (β) the measured
`R10` violation is *live*: the artifact `V1`/B1 would measure (the signed bundle) has **no durable
home**, which **contradicts the design's own §5.1 clause 2**.

**(d) Minimum additional predicate.** `P8` (retention path-provenance, but evaluated **by git object
id**, not by path string: `git hash-object` the artifact and require the id to appear as a blob in the
package tree) + `P12` (durable home for the measured bundle). Fail code: `EVIDENCE_NOT_RETAINED`
(design code, C12 only).

---

### A-8 — Replace the post-build measurements

**(a) Procedure.** This is the attack the candidate's architecture is most exposed to, because
post-build nodes are, **by construction**, the only part of a one-way DAG that cannot be pre-anchored.
Concretely: sign a widened bundle; then author `A3` (the entitlement extraction) and the run-evidence
measurements with values consistent with a narrow bundle. The current design enables this precisely:
`A3` is defined as "a **fresh** `codesign -d --entitlements :-` invocation on the signed bundle"
(`:461`) but **no predicate verifies the file at A3's path was produced by that command on that
bundle**; and A3 is the subject of the sole anti-widening predicate (`:808`).

**(b) Candidate node/predicate.** `POST-BUILD MEASUREMENTS` + `RESULT MANIFEST`; the candidate's
"verifier-derived where governing authority requires it" and "separate objects".

**(c) Does it actually stop it? NO.** "Separate objects" is a *shape* property; it says nothing about
who produced the object's bytes. Without a verifier that re-executes the measurement from frozen
inputs, a post-build object is pure `PRODUCER_ASSERTED_ONLY` and B1 becomes forgeable — i.e. this
attack **defeats A-1's defense** even when `P5`/`P6` are perfect, because a producer who cannot change
the branch can simply forge the measurement the branch compares against.

**(d) Minimum additional predicate.** `P3` — **the single most important predicate in the set.** Form:
for every post-build measurement `m` that is load-bearing, the verifier must **re-derive** `m` from
(the frozen pre-build set `S`, the signed bundle identified by the bound `app_digest`) and require
`m_verifier == m_recorded` **as bytes**. Producer-authored measurements may be *retained* but may never
be the *reference*. Fail codes: `C07_NOT_VERIFIER_DERIVED`,
`ENTITLEMENT_DIGEST_BINDING_MISMATCH`, and — since `P3` needs a runnable walk —
`V3_CERTIFICATION_WALK_NOT_YET_WIRED`. **Today this predicate has no host surface, so generation B must
not be described as protected by it** (design `:916–922`, `:934–935`).

---

### A-9 — Exploit semantic-vs-byte equality

**(a) Procedure.** Two concrete variants:
 (i) **Substitute the renderer output for the extraction.** Present a **semantically equal but
 byte-different** artifact (e.g. a re-rendered `plistlib` file, 803 bytes) as the thing the baseline
 predicate is evaluated on, arguing that `parsed(A3) == parsed(A2)` "is" the policy and therefore
 satisfies clause 1. This is the historical category error exactly (design `:200–210`) and the plan's
 own conflation (`:224–238`).
 (ii) **Argue byte identity is "too strong".** Since `codesign` (single-line, `https://` DOCTYPE) and
 `plistlib` (multi-line, tabs, `http://`) can never be byte-equal, an operator argues clause 1 is
 unsatisfiable and substitutes the weaker relation. This is the "most dangerous recovery path"
 identified at F `:264–296` and rejected at `v3 ledger:237–245`.

**(b) Candidate node/predicate.** `POST-BUILD MEASUREMENTS` + the baseline predicate.

**(c) Does it actually stop it?** **(i) NO as described** — the candidate never states that the
baseline predicate is a **byte** comparison on the **extraction**, nor which artifact is its subject.
**(ii) PARTIALLY** — the owner ruling closes the *argument* (`ledger:239–243` mandates literal byte
invariance) but not the *mechanism*: a design that leaves the relation unstated invites the
substitution.

**(d) Minimum additional predicate.** `P4` (exact form: `sha256(A3) == c6e5d058…` where `A3` is
**defined by its producer and byte stream** — `codesign -d --entitlements :-`, **stdout only** — and
is **verifier-derived**) + `P2` (the *only* place a parsed relation is lawful is the A2↔A3
serialization boundary, and it must be pair-wise explicit). The design gets this right at `:557–563`
and I record it as a **correct, disclosed choice** in §8.

---

### A-10 — Exploit dangling / unconsumed fields

**(a) Procedure.** Declare a cross-binding field and never consume it, so the design *looks* bound while
the enforcement is absent. This is not hypothetical — it is `MC-3`: `baseline_predicate_binding`
(`:475`) and `a17_anchor_ref` (`:474`) each occur **exactly once** and are consumed by nothing.
`GENERATION_IDENTITY_COLLISION` is used twice and **defined nowhere** (`MC-4`). `A16`'s
`a17_anchor_ref` is moreover **dangling by construction** — its origin definition (R-C `:382`) says it
"fixes A16's own digest", while A17 records only `{A1, A2, A7, A14, A15}` (`:475`).

**(b) Candidate node/predicate.** Property (iv) "no mutual hash edges" was intended to remove the
*A14↔A17* dangling pair.

**(c) Does it actually stop it? NO.** Removing mutual edges fixes the **cycle**, not the **orphan**.
A one-way DAG can contain a node whose declared fields are consumed by nothing, and it can contain a
reference whose target does not resolve. Strictly, the candidate makes orphans *easier* to introduce
because the ruling edge is new and single-strand: if `OWNER RULING → predicate` is declared but not
read, the design has the appearance of a verified branch with none of the substance. This is precisely
why `MC-3`'s defect survived three remediation generations.

**(d) Minimum additional predicate.** `P7` — **binding closure**, in two halves:
 (α) **field closure**: every load-bearing field must be an input to at least one named predicate, and
 the predicate table must be exhaustive over the load-bearing field set. Static check, mechanical.
 (β) **reference resolution**: every `*_ref` field must resolve to an artifact whose recorded digest
 equals the referenced artifact's digest. Fail code: **`EVIDENCE_REFERENCE_BINDING_VIOLATION`** —
which **already exists in the v2 path** (`scripts/verify-stage-b-sandbox.py:432`) and which the design's
own finding 21 (`:319`) records as **missing from v3**. Reusing it is therefore non-contradicting and
non-novel; the design already admits v3 lacks it.
New code for (α): `BINDING_CLOSURE_VIOLATION` (does not contradict any design code).

---

### A-11 — Exploit an unverified reference

**(a) Procedure.** Make a reference resolve to the *wrong* thing, or to nothing: (i) `owner_authorization_ref`
names a path that does not exist, or a ledger that contains no ruling; (ii) a reference names a tracked
path whose content differs from the recorded digest (this is `LD-6`, MEASURED, already true in the
tracked `C07` artifact); (iii) the reference is *ambiguous* — two `## OWNER RULING` sections exist, or
the same ruling is present at two commits with different bytes; (iv) the reference *replays* — an
earlier ruling authorizing generation B is reused by a later generation C.

**(b) Candidate node/predicate.** Property (v) "verified against a separately retained ruling
artifact".

**(c) Does it actually stop it? NO.** The candidate says "verified … rather than producer-asserted"
but specifies neither the verification nor the resolution rule. MEASURED, the repository's only
ruling convention is prose in a ledger, with **no** decision-id schema, **no** digest binding, and
**no** consumer: `grep -n "owner_authorization_ref" <design>` returns only the A16 definition (`:474`)
and the fail-closed rule (`:836`) — never a reader. And no owner selection of `OD-1` exists at all:
RC3R `:615` records "no predicate reads the owner's decision", and my own search for a recorded
selection found none (`grep -rn "OD-1(a) is selected\|selected OD-1\|reading (a)" docs/` → no
selection record; only design/closeout prose that OD-1 "remains undecided").

**(d) Minimum additional predicate.** `P5` + `P6` + `P7`(β). Exact forms in §7. Fail codes:
`OWNER_RULING_NOT_BOUND`, `OWNER_RULING_AMBIGUOUS`, `OWNER_RULING_REPLAY` (new),
`EVIDENCE_REFERENCE_BINDING_VIOLATION` (pre-existing in code).

---

## 7. Deliverable 2 — Minimum fail-closed predicate set

**Selection principle.** A predicate is in the set iff (1) at least one of A-1…A-11 defeats the
candidate without it, and (2) no other member of the set already defeats that attack. Where the design
already names a code, I reuse its name and say so; new names never contradict a design code. Each entry
states: exact form, consumed nodes, evaluation stage, failure code, enforcement class, and **why it
cannot be satisfied by producer-authored truth alone**.

### `P1` — PRE-BUILD ANCHOR BY GIT TREE (closed set, byte re-check)

- **Exact form.**
  (a) The pre-build anchor is a **git commit `S`** whose parent is the pre-existing substantive head.
  (b) The **reference digest set is the git tree of `S`** — i.e. for each pre-build artifact path `p`,
  `ref_digest(p) := git rev-parse S:<p>`. **No producer-authored digest list is the reference.** This
  removes `MC-1` **by construction**: a tree cannot contain a digest of itself, and no producer ever
  writes the reference.
  (c) The anchored set is **closed**: `anchored(S) ⊇ {every artifact committed in S that is
  load-bearing for any predicate}`; and no file-level artifact may have both a pre-build and a
  post-build portion (this is the `MC-2` fix: **forbid hybrid files**, do not merely declare
  immutability).
  (d) For each `p ∈ anchored(S)`: `sha256(worktree p) == sha256(git cat-file -p S:<p>)`.
- **Consumes:** `FROZEN PRE-BUILD INPUT SET`, `PRE-BUILD ANCHOR`.
- **Stage:** pre-build freeze (anchor creation) **and** post-build verification.
- **Failure codes:** `PREBUILD_ANCHOR_NOT_FROZEN` (pre-build), `FROZEN_EVIDENCE_MUTATED_BY_BUILD`
  (post-build) — both **design codes**, reused.
- **Class: `MACHINE_ENFORCED`.** Git content addressing is not a producer assertion.
- **Why producer truth cannot satisfy it:** the comparison operand is a **git object id**, computed by
  git from the commit's own bytes; a producer can choose the content but cannot make a mutable
  working-tree file hash to a frozen object id after the fact, and cannot author the reference at all.
- **Necessity:** A-6(i); and it is the only fix for `MC-1`/`MC-2`.

### `P2` — SIGN-TIME BYTE BINDING TO THE FROZEN RENDER

- **Exact form.** Before any build/sign: `sha256(scratch A1) == ref_digest(A1)`,
  `sha256(scratch A2) == ref_digest(A2)`, and `bytes(scratch A2) == A2`. After signing:
  `parsed(A3) == parsed(A2)` **and** `A2 ≡ the exact bytes passed to the signer`. The build must never
  be pointed at a tracked evidence path.
- **Consumes:** `FROZEN PRE-BUILD INPUT SET`, `BUILD/SIGN`, `POST-BUILD MEASUREMENTS`.
- **Stage:** pre-build (scratch binding) and post-build (parsed relation).
- **Failure codes:** `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `RENDER_INPUT_NOT_FROZEN` — **design codes**.
- **Class:** `PROCEDURAL` at Tier 0 (**MEASURED**: `stage-b-build-app.sh:11–12` unconditionally
  re-discovers/re-renders into `$ENTITLEMENT`/`$DISCOVERY` and `:19` signs that same path; there is no
  frozen-discovery passthrough and no `set -C`); `MACHINE_ENFORCED` only after the Tier-1 passthrough.
  **Residual:** because the build re-derives, the binding is enforced *by the subsequent comparison
  failing*, i.e. it fails closed but destroys nothing — the honest description is "fail-closed by
  forced re-derivation", not "machine-enforced freeze".
- **Why producer truth cannot satisfy it:** the scratch bytes that are signed must equal the frozen
  bytes; a producer who wants to sign different bytes must write different bytes into the scratch path,
  and `sha256(scratch)` then differs from `ref_digest(A2)`.
- **Necessity:** A-4, A-6(i), A-8, A-9.

### `P3` — VERIFIER-DERIVED POST-BUILD MEASUREMENT

- **Exact form.** For every load-bearing post-build measurement `m` (at minimum: the entitlement
  extraction `A3`; the `app_digest`; and any scope/allowlist measurement): the **verifier** re-derives
  `m` by executing the measurement against `(S, the bundle identified by the bound app_digest)` and
  requires `m_verifier == m_recorded` **as bytes**. Producer-authored measurements are inputs to
  *nothing* that can grant. The `--entitlement-inventory` caller-supplied input must be **removed or
  partitioned as a non-granting claim that can never produce `PASS`**.
- **Consumes:** `BUILD/SIGN`, `POST-BUILD MEASUREMENTS`, `RESULT MANIFEST`, `EVIDENCE PACKAGE`.
- **Stage:** post-build verification (the verifier's own surface).
- **Failure codes:** `C07_NOT_VERIFIER_DERIVED`, `ENTITLEMENT_DIGEST_BINDING_MISMATCH`
  (**design codes**, declared) and `V3_CERTIFICATION_WALK_NOT_YET_WIRED` (**implemented**, at
  `verify-stage-b-sandbox.py:453`).
- **Class: `NOT ENFORCEABLE TODAY`.** MEASURED: the v3 surface is a hard `NEEDS_WORK` stub
  (`:438–454`); `derive_stage_b_v3_verdict` has **no production caller** (only
  `tests/gate0/unit/test_macos_stage_b_v3_{verdict,falsifiers}.py`); the CLI has no app/bundle argument;
  `_entitlement_check` reads a caller-supplied path and applies only a **two-key** denylist
  (`scripts/target-safety-validate.py:144–151`); `derive_target_safety_state` checks the digest
  **shape only** (`macos_stage_b_target_safety.py:445–447`).
- **Why producer truth cannot satisfy it:** the reference value is computed by the verifier's own
  execution on a byte-identified artifact; the producer's file is compared *against* it and is not an
  operand of itself.
- **Necessity:** A-5, A-8, A-11(iii); and it is the only thing that makes `P4`/`P9` mean anything.
  **Requires `P12` to be executable.**

### `P4` — BASELINE-RELATIVE BYTE PREDICATE (B1), KEYED ON THE RULING

- **Exact form.** Let `branch` be the value **read from the ruling record resolved by `P5`** (never
  from a measurement or manifest field). If `branch == OD1_RETAIN` (the default, and the value when no
  ruling resolves per `P4b`), then require `sha256(A3_verifier) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`
  where `A3_verifier` is the `P3` output, defined by producer **and byte stream**
  (`codesign -d --entitlements :-`, **stdout only**). Generation-local reproducibility
  (`bytes(render N) == A2`) must be **structurally incapable** of satisfying this predicate: it is not
  an operand of it.
- **Consumes:** `OWNER RULING`, `POST-BUILD MEASUREMENTS`, `RESULT MANIFEST`.
- **Stage:** post-build verification, on the verifier-derived extraction.
- **Failure codes:** `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` (**design code**, the B1 predicate),
  and — for the "reading says retain but B1 was not applied" case — `BASELINE_ANCHOR_NOT_APPLIED`
  (**design code**), whose consumer must be the ruling-derived `branch` and **not** a producer field.
- **Class: `MACHINE_ENFORCED` iff `P3` holds; otherwise `PROCEDURAL`.** Honest statement: with `A3`
  producer-authored, this predicate is forgeable (A-8).
- **Why producer truth cannot satisfy it:** it is a comparison to a **constant** owned by the owner
  ruling (`v3 ledger:237–245`), evaluated on an artifact the verifier produced. A producer cannot move
  the constant (`Tier 0` introduces no source change; the constant is pinned in ≥6 tracked surfaces)
  and cannot move the ruling without `P5`/`P6` firing.
- **Necessity:** A-1, A-4, A-9. Design `:818–821` states B1 is the **only** baseline-relative
  read-scope-widening detector; I confirm that by enumerating the predicate table — nothing else
  compares the signed bundle's inventory to any historical value.

### `P4b` — FAIL-CLOSED DEFAULT ON ABSENT / AMBIGUOUS / UNRESOLVED RULING

- **Exact form.** If the ruling cannot be resolved, is ambiguous, or its token is not one of the closed
  supersession tokens, then `branch := OD1_RETAIN` and `P4` applies. Supersession is **unreachable by
  default**; there is no "unset ⇒ treat as superseded" path anywhere.
- **Consumes:** `OWNER RULING`.
- **Stage:** pre-build (branch determination) — determined **once**, before `S`, and frozen in `S`.
- **Failure codes:** `OWNER_RULING_NOT_BOUND`, `OWNER_RULING_AMBIGUOUS` (new).
- **Class: `MACHINE_ENFORCED`** (a total function on the ruling-resolution result).
- **Why producer truth cannot satisfy it:** it removes producer discretion entirely — a producer has no
  field to set that selects the weaker branch.
- **Necessity:** A-1, A-2, A-11(i)/(iii). This is the **`MC-3` fix** — `MC-3` exists precisely because
  the branch was selected by a producer-authored field rather than derived from authority.

### `P5` — RULING-ARTIFACT BINDING (identity + ancestry + closed token)

- **Exact form.** The ruling record is identified by the quadruple
  `(path, blob_id, commit_id, decision_token)` where (a) `path` is a tracked repository path;
  (b) `blob_id == git rev-parse <commit>:<path>`; (c) `commit_id` is a **strict ancestor** of the
  pre-build anchor `S` (`git merge-base --is-ancestor <commit_id> S` succeeds and `commit_id != S`);
  (d) `decision_token` is read **from the bytes at that blob** and must equal the token projected into
  the branch. The quadruple is committed **inside `S`** so the resolution is frozen, and the resolution
  is re-performed by the verifier from the commit object.
- **Consumes:** `OWNER RULING`, `PRE-BUILD ANCHOR`.
- **Stage:** pre-build (recorded) and post-build (re-performed by the verifier).
- **Failure codes:** `OWNER_RULING_NOT_BOUND` (unresolvable / non-ancestor / blob mismatch);
  `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (**design code**) for the record-completeness half.
- **Class:** binding/ancestry half `MACHINE_ENFORCED`; **the owner's actual act is `PROCEDURAL`** —
  there is no cryptographic signing of owner acts (spec §42; §6 threat-model statement). A producer
  with commit access can fabricate a ruling commit *before* `S`; `P5` does not and cannot close that.
- **Why producer truth cannot satisfy it:** the token is read from a git object whose id is pinned and
  whose commit strictly precedes the anchor; a producer cannot alter the ruling after the freeze
  without changing the blob id, and cannot re-point the reference without failing the byte comparison
  against the frozen quadruple inside `S`.
- **Necessity:** A-2, A-3(i), A-11(i)/(ii).

### `P6` — ONE-SHOT RULING CONSUMPTION (anti-replay)

- **Exact form.** The ruling record must name the generation it authorizes
  (`authorized_generation_id`), and the generation must require `ruling.authorized_generation_id ==
  generation.id`. A ruling already consumed by a recorded generation may not authorize another.
- **Consumes:** `OWNER RULING`, `EVIDENCE PACKAGE`.
- **Stage:** pre-build (branch determination) and package binding.
- **Failure codes:** `OWNER_RULING_REPLAY` (new).
- **Class: `MACHINE_ENFORCED`.**
- **Why producer truth cannot satisfy it:** the check is an equality between a value inside a
  content-addressed ruling and the generation's own identity, which is itself fixed in `S`; a producer
  reusing an old ruling produces a mismatch, and fabricating a new one is A-3(ii) (residual `RS-1`).
- **Necessity:** A-11(iv). Distinct from `P5`: `P5` binds *which* ruling, `P6` bounds *how many*
  generations it may govern. Without `P6`, one genuine owner authorization becomes a permanent licence.

### `P7` — BINDING CLOSURE AND REFERENCE RESOLUTION

- **Exact form.** (α) Every load-bearing field is an input to ≥1 named predicate, and the predicate
  table is exhaustive over the load-bearing field set (static closure). (β) Every `*_ref` field resolves
  to a git object present in the evidence-package tree, and the referenced artifact's recorded digest
  equals `git rev-parse <tree>:<path>`.
- **Consumes:** all nodes (a meta-predicate over the package).
- **Stage:** evidence-package binding.
- **Failure codes:** `BINDING_CLOSURE_VIOLATION` (new, for α);
  **`EVIDENCE_REFERENCE_BINDING_VIOLATION`** (for β) — **pre-existing in code** at
  `scripts/verify-stage-b-sandbox.py:432` and **absent from v3** (design finding 21 `:319`), so
  reuse is non-contradicting and non-novel.
- **Class: `MACHINE_ENFORCED`** (needs new static tooling; ~Tier 1).
- **Why producer truth cannot satisfy it:** α is a property of the *design's* field/predicate tables,
  not of the artifact; β compares to git object ids. Neither operand is producer-authored.
- **Necessity:** A-10, A-11(ii)/(iii); and it is the direct fix for `MC-3`'s orphan fields, `MC-4`'s
  undefined code, `MC-5`'s false `PASS` (α is exactly the check the ledger claimed to have run and did
  not).

### `P8` — RETENTION PATH-PROVENANCE (by object id)

- **Exact form.** For every digest recorded anywhere in the package: the named artifact must appear as
  a **blob in the evidence-package tree**, or be a tracked path already present at `S`. Evaluated with
  the package **staged**, by comparing `git hash-object <artifact>` to the tree's blob ids — **not** by
  path string.
- **Consumes:** `EVIDENCE PACKAGE`.
- **Stage:** evidence-package packaging.
- **Failure code:** `EVIDENCE_NOT_RETAINED` (**design code**; the design binds it to the package commit
  only, and I concur — it is not evaluable earlier).
- **Class: `MACHINE_ENFORCED`.**
- **Why producer truth cannot satisfy it:** object ids are computed by git from bytes; a scratch-only
  artifact has no object id in the package tree.
- **Necessity:** A-7. The by-object-id formulation closes the path-based evasion channel recorded as
  NB-C in the final-recertification closeout `:219`.

### `P9` — ENTITLEMENT ALLOWLIST CLOSURE (scoped to the OD-1(b) path)

- **Exact form.** Any entitlement key in the verifier-derived extraction not in the closed permitted
  set is a failure — **including** keys the current evaluators ignore; and on the OD-1(b) path only,
  the **values** of the permitted arrays are bounded by the verifier-derived delta (see `P10`).
- **Consumes:** `POST-BUILD MEASUREMENTS`.
- **Stage:** build/sign validation and post-build verification.
- **Failure code:** `ENTITLEMENT_ALLOWLIST_VIOLATION` (**design code**, §5.6; **MEASURED:
  implemented nowhere** — `grep -rn "ENTITLEMENT_ALLOWLIST_VIOLATION" --include=*.py .` → no hit; the
  implemented rule is the four-key denylist `DOCUMENTED_NETWORK_EXCEPTION_ENTITLEMENTS` at
  `macos_stage_b_verdict.py:80–85`, used at `:212–213`).
- **Class: `NOT FIREABLE TODAY` (Tier 1).**
- **Why producer truth cannot satisfy it:** closure is a set-membership test against a frozen declared
  set; the artifact tested is the verifier-derived extraction (`P3`).
- **Necessity:** A-4 under OD-1(b) only. **Under OD-1(a) it is redundant with `P4`** and I do **not**
  add it there — the design's own reasoning at `:940–942` ("No value-level predicate is added here:
  doing so would duplicate B1") is correct, and I adopt it. This is the one place I explicitly decline
  to add a predicate.

### `P10` — VERIFIER-COMPUTED SUPERSESSION DELTA (the strengthened V2)

- **Exact form.** On the supersession branch only: the verifier computes
  `delta = (inventory(baseline_artifact), inventory(A3_verifier))` — key set, per-key values, and
  member sets — and requires the recorded `owner_visible_delta` to be **byte-equal** to the verifier's
  serialization of it. The historical value must be retained verbatim, and the replacement value must
  equal `sha256(A3_verifier)`. **"A delta field is present" is insufficient** — that is the design's
  V2 as written (`:900–903`: fails if the historical digest is absent, the record incomplete, or the
  delta absent) and it is satisfiable by an empty-but-present delta.
- **Consumes:** `OWNER RULING`, `POST-BUILD MEASUREMENTS`, `RESULT MANIFEST`.
- **Stage:** post-build verification.
- **Failure code:** `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (**design code**, reused, strengthened).
- **Class: `MACHINE_ENFORCED` iff `P3` holds.**
- **Why producer truth cannot satisfy it:** the delta's reference value is computed by the verifier from
  two byte-identified inventories; the recorded prose must match the verifier's own computation.
- **Necessity:** A-2, A-4 (OD-1(b)). It is the only value-level guard on that branch, and it converts
  V2 from a formality into a check.

### `P11` — GENERATION IDENTITY SEPARATION (no generation-A adoption)

- **Exact form.** Generation B uses a fresh `run_id` and a fresh directory; the frozen input set must
  contain **no artifact whose provenance is generation A**; and `git log --all -- <S24/S25 path>` must
  not contain a different generation's content at that path.
- **Consumes:** `FROZEN PRE-BUILD INPUT SET`, `EVIDENCE PACKAGE`.
- **Stage:** pre-build freeze.
- **Failure codes:** `GENERATION_NAMESPACE_REUSE`, `GENERATION_IDENTITY_COLLISION` (**design codes**;
  **MEASURED: `GENERATION_IDENTITY_COLLISION` is never defined** — `MC-4` — and `:321` finding 23
  records the uniqueness property as "unenforced", contradicting `:569–570`'s claim that it "fails
  closed").
- **Class: `MACHINE_ENFORCED` after implementation; `PROCEDURAL`/asserted today.**
- **Why producer truth cannot satisfy it:** git history is the reference, not a producer field.
- **Necessity:** required property 1 (generation A stays historical). `P1` alone does not prevent
  adopting generation-A artifacts *into* the frozen set.

### `P12` — DURABLE, IDENTITY-BOUND HOME FOR THE MEASURED ARTIFACT

- **Exact form.** The artifact `P3` measures (the signed bundle, or a governed minimal form: signed
  entitlements + signature/designated-requirement record) must be a tracked, digest-bound artifact.
- **Stage:** n/a (a precondition of `P3`).
- **Failure code:** `EVIDENCE_NOT_RETAINED` (design code), for the case "`P3`'s subject has no durable
  home".
- **Class: `BLOCKED ON OWNER DECISION`** — design `R10:1031`, `OD-9:1197–1211`. **I do not take this
  decision** (spawn contract).
- **Necessity:** A-5, A-8. Without it `P3` cannot be executed by a later verifier and the design's own
  §5.1 clause 2 is violated by its own artifact set.

### Predicate-set minimality argument

| Predicate | Unique attack(s) it alone defeats | Why not subsumed |
|---|---|---|
| `P1` | A-6(i) post-freeze input swap; `MC-1`/`MC-2` | `P8` does not detect a rewrite of a *tracked* artifact; `P4` does not detect an input swap that leaves the render unchanged |
| `P2` | A-9(i); the signed-bytes binding | `P3` measures the *result*; it cannot assert the *signed bytes* equal the frozen render |
| `P3` | A-5, A-8 | every other predicate's reference is a producer-authored artifact if `P3` is absent |
| `P4` | A-1 (=`MC-3`), A-4 under OD-1(a) | nothing else compares to the historical constant |
| `P4b` | A-1, A-2, A-11(i)/(iii) | `P4` needs a branch; without `P4b` the branch is producer-chosen |
| `P5` | A-2, A-3(i), A-11(ii) | `P7`(β) checks resolution, not ancestry or token semantics |
| `P6` | A-11(iv) | `P5` binds which ruling, not how many generations it governs |
| `P7` | A-10, A-11(ii)/(iii); `MC-4`, `MC-5` | it is a property of the design tables, not of any artifact |
| `P8` | A-7 | `P1` is about immutability, not about a durable home |
| `P9` | A-4 under OD-1(b) **only** | scoped deliberately; redundant under OD-1(a) |
| `P10` | A-2, A-4 under OD-1(b) | `P9` is key closure; `P10` is value/member closure on the supersession path |
| `P11` | required property 1 | not subsumed by `P1`/`P8` |
| `P12` | precondition of `P3` | not a predicate over truth; an owner decision |

**Ten machine-enforceable predicates and two procedural/blocked ones** is the minimum I can construct
that closes all eleven attacks. Adding a **value-level** entitlement predicate under OD-1(a) would
duplicate `P4` (rejected, §14). Adding a **semantic-equality satisfier** for clause 1 would weaken (not
a predicate; a prohibition, §14). Adding a **cryptographic signature over owner acts** is forbidden by
spec §42's accepted limitation without a §42 reconsideration (rejected, §14; residual `RS-1`).

---

## 8. Deliverable 3 — Byte-identity auditing

**Method:** enumerate every relation in the design and in the runtime surfaces that is stated or
implemented as byte identity (`bytes`, `sha256`) or as parsed/semantic equality (`parsed`, denylist
membership, `_is_digest`), and judge each against what authority requires. Authority anchor: plan `:71`
("rendered entitlement policy **byte-identical**"), plan `:74` ("**No producer-authored security
truth**"), the owner ruling `v3 ledger:237–245` ("literal byte invariance … must not be replaced"),
spec §28 `:1153` ("byte-identical rendered entitlement policy, produced by the unchanged renderer"),
spec §41 `:1531` ("the entitlement-inventory digest"), spec §42 `:1552` ("any evidence-reference
mismatch fails closed").

### 8.1 Byte identity — correct uses

| # | Location | Relation | Verdict |
|---|---|---|---|
| B-1 | design `:414` C7a | `sha256(scratch discovery) == ref_digest(A1)` | **CORRECT.** The discovery bytes *are* the render input; any byte change must be detected before sign. |
| B-2 | design `:414`, `:686` | `bytes(scratch entitlements) == A2` | **CORRECT.** These are literally the bytes handed to the signer. |
| B-3 | design `:747` | `sha256(A3) == c6e5d058…` (B1) | **CORRECT, and it is the only correct relation here.** The owner ruling mandates literal non-substitutability; the subject is the codesign extraction (MEASURED identity via the v2 receipt chain and the structural `plistlib` impossibility argument). |
| B-4 | design `:518`, `:519`, `:528` §5.4 | `bytes(render #N) == A2` | **CORRECT.** Reproducibility of the *signed* bytes. |
| B-5 | design `:420`, `:743` | `sha256(worktree X) == sha256(git cat-file -p S:<X>)` | **CORRECT.** Content-addressed; the reference is produced by git, not by the producer. |
| B-6 | design `:557–563` §5.4 step 8 | *(i)* A2 ≡ signed bytes (byte-exact); *(ii)* `parsed(A3) == parsed(A2)`; **"never raw-byte equality between A2 and A3"** | **CORRECT and explicitly disclosed.** This is the single most important honesty statement in the design's byte discipline. |

### 8.2 Semantic (parsed) equality — the one lawful use, and it is lawful

| # | Location | Relation | Verdict |
|---|---|---|---|
| S-1 | design `:420`, `:746` | `parsed(A3) == parsed(A2)` | **CORRECT — deliberate and disclosed.** A2 is `plistlib` output (multi-line, tabs, `http://` DOCTYPE, 803 bytes, MEASURED `3a2c93d0…`); A3 is `codesign` output (single-line, `https://` DOCTYPE, 768 bytes under NB-16's stdout-only rule). Requiring byte equality here would be **unsatisfiable on an honest run**, and the design says so (`:200–202`, `:249–253`, `:561–563`). The byte requirement is re-imposed exactly where authority needs it — B1 on A3 (B-3) and `bytes(scratch) == A2` on the signed bytes (B-2). **I confirm the design's own framing: this is a serialization boundary, and the weaker relation is the only meaningful one across it.** |
| S-2 | design `:200` | "semantically identical (parsed dicts compare equal) and differ only in serialization" | **CORRECT.** |

### 8.3 Places where a weaker relation is used where authority requires bytes — **DEFECTS**

| # | Location | Relation actually used | Authority that requires bytes | Verdict |
|---|---|---|---|---|
| W-1 | `scripts/target-safety-validate.py:122–152` `_entitlement_check` | parses a **caller-supplied** path (`json` then `plistlib`), then applies a **two-key** network denylist plus `app_sandbox is True`; `digest_bytes(raw)` is computed but only *recorded* | spec §41 "the entitlement-inventory digest"; plan `:74` "No producer-authored security truth"; spec §42 "any evidence-reference mismatch fails closed" | **DEFECT (D-2), disclosed but unfixed.** The relation is (i) semantic, (ii) unbounded in read scope, and (iii) never bound to a bundle. |
| W-2 | `src/gate0/feasibility/macos_stage_b_target_safety.py:445–447` | `_is_digest(binding["entitlement_inventory_digest"])` — **shape only** | same as W-1 | **DEFECT.** A shape check cannot be an evidence binding. |
| W-3 | `src/gate0/feasibility/macos_stage_b_verdict.py:80–85`, `:212–213` | membership in a **four-key denylist**; unknown `*.temporary-exception.*` keys are neither FAILED nor `NOT_OBSERVED` | design §5.6 declares **allowlist closure**; `ENTITLEMENT_ALLOWLIST_VIOLATION` | **DEFECT (finding 5b / NB-7), design-disclosed.** MEASURED: no `ALLOWLIST` implementation exists for entitlements. |
| W-4 | tracked artifact `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` | records `C07 = PASS`, `source = <renderer side-file path>`, `entitlement_inventory_digest = c6e5d058…` while that path's bytes today hash to `3a2c93d0…` | spec §42 "any evidence-reference mismatch fails closed" | **DEFECT — `LD-6`, MEASURED, previously undetected, in a tracked artifact that records `PASS`.** |
| W-5 | design `:286` D-5 | one field name `run_config_digest` used for `sha256(canonical_bytes(run_config))` in `write_run_evidence()` and for raw-file `sha256` in the receipt/C15 | spec §41's `run_config_digest` | **DEFECT (naming seam).** `OD-4` recommends the raw-file algorithm; the correct choice is the raw-file `sha256`, because the receipt and C15 bind the **artifact's bytes**. `canonical_bytes` is a normalization and must never be interchangeable. Disclosed as non-blocking; no predicate consumes the package field today. |
| W-6 | design `:937–942` §6 | §5.6 bounds **keys only**; read-scope **values** unbounded | owner ruling "literal byte invariance"; design `:818–821` "baseline-relative read-path widening" | **DEFECT on the OD-1(b) path only.** Under OD-1(a), B1 closes it (B-3). Under OD-1(b) **no value-level relation remains** — closed only by `P10`. |

### 8.4 Places where bytes are required but only a structural relation is meaningful — **over-strong (fail-closed, acceptable)**

| # | Location | Relation | Judgement |
|---|---|---|---|
| O-1 | design `:519–527` §5.4 step 4 | `bytes(render #2) == A2` with `--output-root` omitted; the **meaningful** proposition is "the discovered output root equals the recorded one" — a value relation | **OVER-STRONG, disclosed, fail-closed.** The design itself records that this step "cannot *fail*" when the recorded and discovered roots agree and that C5 `OUTPUT_ROOT_SOURCE_CONFLICT` already guards the case (`:521–527`). Comparing whole-render bytes conflates "different root" with "renderer nondeterminism", but the error direction is safe (it can only fail spuriously, never pass wrongly). Acceptable; the cleaner form is to compare the resolved root and report C5. |
| O-2 | design `:528–534` §5.4 step 5 | `bytes(render #3) == A2` from a **relocated** copy of A1; the **meaningful** proposition is "render output is invariant under input-path relocation" | **OVER-STRONG, disclosed, fail-closed.** MEASURED-consistent with the design's own note that the step cannot fail on the unchanged renderer (the renderer never reads the discovery file's own path, `scripts/stage-b-render-entitlements.py:13–20`). Acceptable as a forward-looking tripwire; not a live control. |
| O-3 | design `:528` NB-4's control "an **added** `python_dependency_roots` entry" | byte-divergence control | **CORRECT after correction.** The original in-place-mutation form was a no-op (MEASURED by the parent: the governed discovery yields `python_dependency_roots = []`), and the design corrected it (`:542–548`). A control that cannot fail is not a control. |

### 8.5 Byte-identity audit conclusion

The design's **disclosed** byte discipline is sound: the only semantic substitution (S-1) is across a
genuine, measured serialization boundary and is explicitly bounded away from both the signed bytes
(B-2) and the baseline literal (B-3). **The audit's failure is not in the design's stated relations but
in the runtime's implemented relations** (W-1…W-4): where authority requires a byte-bound,
bundle-identified entitlement inventory, the implementation applies a caller-supplied,
semantically-parsed, two-key denylist with a shape-only digest check — and the repository's only
tracked `C07` `PASS` (W-4) is **already false today** against the very path it names. This is the
concrete, measured content of "semantic equality replacing byte identity where authority requires
bytes", and it is unresolved.

---

## 9. Deliverable 4 — Verifier independence classification

For every security claim in the candidate model. `VD` = `VERIFIER_DERIVED`; `PABA` =
`PRODUCER_ASSERTED_BUT_ANCHORED`; `PAO` = `PRODUCER_ASSERTED_ONLY`.

| Claim | Class today | Basis (MEASURED unless noted) |
|---|---|---|
| Generation A is a preserved, un-retro-edited historical failure | **VD** | Repository property; `git log`/`git ls-files docs/gate0/runs` → 0 (nothing of generation A is tracked); the frozen plan/C² spec/runtime are byte-unchanged. |
| Pre-build anchor `S` is immutable | **VD** | Git content addressing; a verifier re-reads `git cat-file`. |
| Pre-build input set is byte-unchanged since `S` | **VD** | `sha256(worktree) == sha256(git cat-file -p S:<p>)`. |
| A1/A2 content | **PABA** | Content is producer-authored; immutability is verifier-derived. The *content* is never validated against any external reference — that is `P4`'s job. |
| Pre-build manifest content | **PABA, and currently unsatisfiable** | `MC-1` (mutual cycle). The candidate's git-tree anchor converts it to VD **if** adopted. |
| The `OD-1` branch selection | **PAO** | The only carrier is `A16.od_1_reading` (design `:828`); `baseline_predicate_binding`/`a17_anchor_ref` are consumed nowhere (`MC-3`). No owner selection exists at all. |
| B1's subject `A3` | **PAO** | No predicate verifies A3 was produced by `codesign` on the bound bundle; A3 is written by the producer. |
| B1's *constant* `c6e5d058…` | **VD** | Pinned in ≥6 independent tracked surfaces (RC3R `A-2`), and the design's Tier 0 introduces no source change — a producer cannot move it. |
| `C07_entitlement_inventory` | **PAO** | Caller-supplied path (`target-safety-validate.py:261`), two-key denylist (`:144–151`), shape-only digest check (`macos_stage_b_target_safety.py:445–447`), no bundle argument. **`LD-6` is a tracked `PASS` instance of this class.** |
| `app_digest` (A13) | **PAO** | Digest only; no frozen expected value; the bundle has no durable home (design `R10:1031`). |
| `target_safety_state == VALIDATED` | **PAO** | `checks[].status`, `host_state_binding`, and the validity window are producer-authored and re-checked only for **internal consistency** (F `:311–320`). |
| `C13` receipt `entitlements` block | **PAO** | Outside V1's scope (design `R11:1032`); producer-authored receipt fields (`macos_stage_b_v3_predicates.py:175`, `macos_stage_b_verdict.py:185`, `:1030`, `:1066`). |
| Repeatability identity fields | **PAO** | Presence-only, never compared (design `:318` finding 20). |
| A11 non-vacuity controls and `package_digests` | **PABA at best** | Producer self-attestation (design `R12:1033`); immutability (if anchored) is VD, content is PAO. |
| Signed-bytes ≡ frozen render | **PROCEDURAL at Tier 0** | Forced re-derivation makes divergence fail closed, but nothing *freezes* the build's input paths. |
| Entitlement allowlist closure | **NOT IMPLEMENTED** | `ENTITLEMENT_ALLOWLIST_VIOLATION` occurs in **no** `.py` file. |
| V1 / V2 | **NOT IMPLEMENTED** | `verify_v3_receipt` is a stub (`verify-stage-b-sandbox.py:438–454`); `derive_stage_b_v3_verdict` has **no production caller**; no `C07_NOT_VERIFIER_DERIVED` / `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` symbol exists in `src/` or `scripts/`. |
| Owner-act authenticity | **PAO, irreducible** | No cryptographic signing of owner acts; spec §42 (`:1544–1565`) accepts this and forbids adding a signing mechanism merely to manufacture receipt signing. |

### 9.1 What is therefore currently unenforceable

**Unenforceable today (no host surface or no implementation):**
`C07_NOT_VERIFIER_DERIVED`, `ENTITLEMENT_DIGEST_BINDING_MISMATCH`,
`ENTITLEMENT_ALLOWLIST_VIOLATION`, `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`, and the entire v3
certification walk (`V3_CERTIFICATION_WALK_NOT_YET_WIRED` is the *only* thing the v3 surface can
return). Consequence: `P3`, `P4` (as a machine check), `P9`, and `P10` **cannot fire** for generation B
as the repository stands. `P1`, `P5`, `P6`, `P7`(β via the v2 code path), `P8`, and `P11` are
implementable with existing tooling.

**Honest description of generation B, if produced at Tier 0 today:**

> Generation B would be a **locally byte-reproducible, procedurally frozen, producer-attested pre-live
> candidate**. Its render input and rendered bytes are frozen in version control before the build and
> re-verified afterwards; its entitlement evidence is **not** verifier-derived; its entitlement
> allowlist closure is **declared but not fireable**; its only baseline-relative anti-widening
> predicate is armed **only** under `OD-1(a)` and, even then, is only as strong as the
> producer-authored `A3` it compares; its owner-ruling branch selector is producer-authored and bound
> by no implemented predicate; and the artifact any verifier would need to re-measure has no durable
> home. It must **not** be described as V1-protected, allowlist-protected, verifier-derived, or
> "non-widened". Its `C07` evidence rests on the same producer-authored path that the repository's one
> tracked `C07` `PASS` already contradicts (`LD-6`).

---

## 10. Deliverable 5 — Non-weakening proof for the 8 required properties

For each: **PRESERVED**, **PRESERVED IFF <predicates>**, or **NOT PRESERVED**. Where a property cannot
be preserved without new authority, the required authority is named and marked as an **unresolved
owner decision** — not decided here.

### R1 — Generation A remains a historical failure (no retro-edit, no adoption) — **PRESERVED IFF `P11`**

The candidate's one-way DAG does not, by itself, prevent adopting generation-A artifacts **into**
generation B's frozen input set. The design already declares the property (`§4:371`, `OD-2:1068–1074`)
and MEASURED: `git ls-files docs/gate0/runs` → **0**, so generation A has no tracked artifact that
could be adopted today. But finding 23 (`:321`) records `run_id` uniqueness and the S25 filename as
**unenforced**, contradicting `§5.5:569–570`'s claim that the namespace check "fails closed". **Required
new predicate:** `P11`. No new authority is needed — `GENERATION_NAMESPACE_REUSE` already exists as a
design code and git history supplies the reference. **Verdict: PRESERVED IFF `P11`; otherwise
`PROCEDURAL` only.**

### R2 — No baseline laundering — **PRESERVED IFF `P4` + `P4b` + `P5` (+`P10` under OD-1(b))**

Under `OD-1(a)`, `P4` compares to the constant, so a moved baseline fails closed. Under `OD-1(b)`,
"laundering" is by definition **authorized** — so the property must be restated as **no *silent*
laundering**, and that restatement requires `P5` (the owner act is real and earlier), `P6`
(non-replay), and `P10` (the delta is verifier-computed, not prose). As the candidate is described
("verified against a separately retained ruling artifact"), none of these is specified, and `MC-3`
shows the current design's version is defeated by a single producer-authored field. **Verdict:
PRESERVED IFF `P4`+`P4b`+`P5`+`P6`+(`P10` under OD-1(b)).**

### R3 — Under OD-1(a), the historical baseline-relative B1 predicate remains mandatory — **PRESERVED IFF `P4` + `P4b` + `P5`**

This is the property `MC-3` breaks. The design tries to preserve it with `BASELINE_ANCHOR_NOT_APPLIED`
(`:1001`), but that predicate's **input is written by the party it polices**: `:828` keys the rule on
"A16's recorded `od_1_reading`". **Required new predicates:** `P4b` (absent/ambiguous ruling ⇒ B1
mandatory, no producer field selects the branch) and `P5` (the branch is *derived from* the ruling
token). **Verdict: PRESERVED IFF `P4`+`P4b`+`P5`.** This is the single most important non-weakening
determination in this memo, and it is the one the candidate most needs to state explicitly.

### R4 — Under OD-1(b), supersession requires an explicit owner ruling AND explicit delta evidence — **PRESERVED IFF `P5` + `P6` + `P10`**

As described, the candidate **asserts** this property and specifies no mechanism. MEASURED, the
repository has: a ruling convention with **no** decision token, **no** digest binding, **no** consumer
(`grep -n "owner_authorization_ref" <design>` → definition and rule only), and **no** recorded `OD-1`
selection. And the design's V2 as written fails only on **absence** of the delta, not on a
present-but-empty delta (`:900–903`). **Required:** `P5` (bind by path/blob/commit/ancestry, read a
closed token), `P6` (one-shot), `P10` (delta must equal the verifier's computation **byte-for-byte**).
**Verdict: PRESERVED IFF `P5`+`P6`+`P10`.**

### R5 — Generation-local reproducibility must never substitute for baseline-relative anti-widening — **PRESERVED IFF `P4`**

The candidate's "POST-BUILD MEASUREMENTS → RESULT MANIFEST" ordering is compatible with this, but the
prohibition must be **structural**: generation-local reproducibility must not be an *operand* of the
anti-widening predicate (design `:813–816` says exactly this; `:818–821` supplies the reason: a widened
policy can be perfectly reproducible from its own frozen inputs). The design's `BASELINE_ANCHOR_NOT_APPLIED`
is the right code but the wrong input. **Required:** `P4` with `A3_verifier` as its subject and the C10
proof structurally excluded. **Verdict: PRESERVED IFF `P4`; the code may be reused unchanged.**

### R6 — Exact signed-bundle evidence remains verifier-derived where governing authority requires it — **NOT PRESERVED TODAY**

This is the property that **fails**, and it fails on evidence, not on argument:
`scripts/verify-stage-b-sandbox.py:438–454` is a hard `NEEDS_WORK` stub; `derive_stage_b_v3_verdict`
(`macos_stage_b_verdict.py:1558`) has **no production caller**; the verifier CLI has no app/bundle
argument; `_entitlement_check` applies a two-key denylist to a caller-supplied path; and the repository's
only tracked `C07` `PASS` already names a path whose bytes do not hash to its recorded digest (`LD-6`).
**Required predicate:** `P3`, whose implementation **requires new authority**: design `OD-8`
(`:1168–1195`) for the V1/V2 scope including *a production caller for the v3 walk*. **And** `P12`
(durable home for the measured bundle) requires a **separate** authority: design `OD-9`
(`:1197–1211`), because without it `P3` cannot be re-executed by any later verifier and the design's own
§5.1 clause 2 is violated by its own artifact set. **Verdict: NOT PRESERVED. Unresolved owner decisions
`UD-2` (`OD-8`) and `UD-3` (`OD-9`). I do not take them.**

### R7 — Semantic equality must not replace byte identity where byte identity is required — **PRESERVED IFF `P2` + `P4`**

MEASURED against the current design, the property holds at the stated level: the only semantic
substitution is `parsed(A3) == parsed(A2)`, which is across a genuine, measured serialization boundary
and is explicitly bounded away from the signed bytes and the baseline literal (§8.2 S-1, §8.1 B-2/B-3).
At the **implemented** level it does **not** hold (W-1…W-4). The candidate must therefore state two
things explicitly: (i) the **only** lawful parsed relation is the A2↔A3 boundary, named pairwise; (ii)
the anti-widening predicate is a **byte** comparison on a **verifier-derived** extraction. **Required:**
`P2` + `P4`. No new authority. **Verdict: PRESERVED IFF `P2`+`P4`; the design's existing text is
already correct and should be carried over verbatim.**

### R8 — No live / provider / network execution is needed to design or verify the architecture — **PRESERVED**

The candidate is a commit-and-artifact architecture. Every predicate in §7 is evaluable from git
objects, bytes on disk, and one **local, offline** `codesign -d` extraction — no network, no provider,
no model, no build beyond the local unsigned-identity check. I confirm this against the design's own
tier table (`:959–963`): Tier 0/1 are local-only, and `Tier 2` is an authority amendment requiring no
execution. Residual: `codesign`/`swift build` internal network behaviour remains `NOT_OBSERVED`
(design `R7:1028`) — but that is a **claim about what the tools do**, not a requirement of the
architecture. **Verdict: PRESERVED.**

### 10.1 Non-weakening summary

| # | Property | Verdict |
|---|---|---|
| 1 | Generation A stays a historical failure | PRESERVED IFF `P11` |
| 2 | No baseline laundering | PRESERVED IFF `P4`+`P4b`+`P5`(+`P6`+`P10`) |
| 3 | B1 mandatory under OD-1(a) | **PRESERVED IFF `P4`+`P4b`+`P5`** ← the `MC-3` fix |
| 4 | OD-1(b) supersession explicit owner ruling + delta | PRESERVED IFF `P5`+`P6`+`P10` |
| 5 | Generation-local reproducibility ≠ anti-widening | PRESERVED IFF `P4` |
| 6 | Signed-bundle evidence verifier-derived | **NOT PRESERVED — needs `UD-2` (`OD-8`) + `UD-3` (`OD-9`)** |
| 7 | Semantic ≠ byte where bytes required | PRESERVED IFF `P2`+`P4` |
| 8 | No live/network needed | PRESERVED |

**The candidate does not *inherently* weaken any of the 8 properties.** Six of the eight are
**conditionally** preserved pending predicates that the candidate does not currently specify, and one
(property 6) is **not preserved at all** and requires new owner authority. The single largest risk is
not a new weakening: it is that a **strictly one-way DAG deletes the cross-binding fields** the current
design at least *names*, so an under-specified candidate can look cleaner while retaining `MC-3`
exactly — `OD-1(a) + M1` still unable to guarantee B1.

---

## 11. Deliverable 6 — Attacking my own candidate

What **new** coupling or bypass does the one-way DAG introduce?

### C-1 — The ruling artifact becomes the DAG's single point of trust — **Severity: HIGH — fail-open**

The one-way DAG collapses the branch decision into the `OWNER RULING` node. In the current design the
decision at least had *two* declared cross-bindings (however inert); the candidate has one. If that
node is unbound (no object-id, no ancestry, no token), the entire anti-widening obligation is
attacker-selected. **Failure direction: fail-open** — the default human reading of "the branch was
verified against the retained ruling" is *satisfied*, while nothing was compared. **Fix:** `P5` + `P4b`
+ the explicit rule that an unresolvable ruling selects the **stronger** predicate.

### C-2 — Ruling replay across generations — **Severity: MEDIUM — fail-open**

A genuine owner ruling authorizing generation B remains in git history forever. The candidate's
"external and earlier than the generation" ordering is satisfied by a ruling that is earlier than
generation **B** and is simply reused by generation **C**. Nothing in the described model bounds
consumption. **Failure direction: fail-open** (one authorization silently becomes permanent).
**Fix:** `P6`. **Reconsideration trigger:** if the owner intends one standing authorization for a class
of generations, `P6` must be replaced by an explicit scope field rather than dropped.

### C-3 — Legitimate later owner amendment — **Severity: HIGH — direction AMBIGUOUS, must be specified**

A one-way DAG has no representation for an owner act *after* the pre-build anchor. Two readings exist
and they differ in safety:
 (i) **Strict**: any owner act changing a predicate input after `S` **invalidates `S`**; the only lawful
 path is a new generation with a new anchor. This is fail-closed and correct.
 (ii) **Lax**: the amendment is applied into the RESULT MANIFEST "before the package commit", because
 the package is the last node. This is **exactly the `MC-2`/`MC-3` defect class** — a mutable authority
 input written after the freeze — and it silently re-opens `MC-3` (abuse path (ii)).
**The candidate must state (i) explicitly.** Ambiguity here is not a documentation nicety: the lax
reading is reachable by a producer who can write files, and its failure direction is **fail-open**.
**Fix:** a normative sentence in the candidate plus `P7`(α) (the branch field's only permitted writer is
the pre-build freeze).

### C-4 — Ambiguous dereference of the ruling — **Severity: MEDIUM — fail-open**

In this repository the ruling convention is a `## OWNER RULING — …` **prose heading** inside a run
ledger (MEASURED: `v3 ledger:237`, `20260913 ledger:493`, `:829`). Consequently: two rulings can exist
in one file; the same decision can appear in two ledgers; a heading can be added to an unrelated
ledger; and a token can be quoted inside a *different* ruling's body. A resolver that returns "the
first matching heading" is attacker-steerable. **Failure direction: fail-open.** **Fix:**
`OWNER_RULING_AMBIGUOUS` — resolution must be **total**: exactly one candidate, else stop; and the
token must be read from a **machine-readable record**, not from prose.

### C-5 — Post-build nodes are structurally unanchorable — **Severity: HIGH — fail-open without `P3`**

This is not new to the candidate, but the candidate **concentrates** it: by moving all post-build
results into a single `RESULT MANIFEST` node, a producer who can write that node writes every
post-build claim at once. The DAG's shape provides **zero** protection here; only verifier
re-derivation (`P3`) does. **Failure direction: fail-open.** **Fix:** `P3` + `P12`, and an explicit
statement that "separate objects" is a *shape* property, never a provenance property.

### C-6 — The candidate's removal of mutual edges also removes the only *named* place the branch was bound — **Severity: HIGH — fail-closed on paper, fail-open in practice**

The current design at least declares `baseline_predicate_binding` (A17 `:475`) and `a17_anchor_ref`
(A16 `:474`), so a reviewer can see the intent even though both are unconsumed. A strict one-way DAG
that simply deletes the mutual edge can delete the *named* binding along with the cycle. The result is a
design that is **formally acyclic and less specified** — which is precisely how `MC-3` survived three
remediation generations. **Fix:** when removing the edge, **replace** it with the one-way formulation:
`OWNER RULING (blob-pinned, ancestor of S) → {P4, P4b, P5, P6} → branch`, committed inside `S`, with
the token read by the verifier. Do not merely delete the fields.

### C-7 — The candidate names no node for the *governing* authority that fixes the predicate table — **Severity: MEDIUM — fail-closed but liveness-risking**

The predicate table (which failure codes exist and which predicate each node is checked by) is itself
security-relevant: `MC-5` shows a table claim asserted as `PASS` while false, and `MC-4` shows an
undefined code shipped. In the one-way DAG there is no node that owns the predicate table, so a
producer can add a code with no predicate (`GENERATION_IDENTITY_COLLISION` — MEASURED, used twice,
defined nowhere) or claim closure it does not have. **Failure direction: fail-closed on the predicate,
but it makes the *certification* fail-open** (a certifier can be told the table is closed when it is
not). **Fix:** `P7`(α), and require the predicate table to be a frozen, digest-anchored artifact with
its own closure check.

### C-8 — Ruling "external to the repository" — **Severity: HIGH — irreducibly fail-open**

If the candidate means the ruling lives *outside* the repository (a separate document, a chat
instruction, a signed PDF), then no content-address binding is available at all and `P5` is
unimplementable. If it means *in-repo but earlier*, `P5` works. **The candidate must disambiguate**
"external" as "external to the generation" (in-repo, earlier commit) rather than "external to the
repository". Otherwise every attack in A-1/A-2/A-3 is unpreventable. **Fix:** tighten the wording;
this is `LD-0`'s specification gap in miniature.

---

## 12. What a *strict* one-way DAG does **not** fix, stated plainly

1. **Producer-authored security truth.** Plan Global Constraint 5 is "**No producer-authored security
   truth**" (MEASURED, plan `:74`). A one-way DAG with one unanchored post-build node is *more*
   producer-dependent than the current design: removing cross-edges removes cross-checks. `P3` is the
   only response and it does not exist.
2. **Owner-act authenticity.** Unchanged from spec §42 — "external and earlier" is an **ordering**
   property, never an authenticity property.
3. **`MC-1`.** Fixed by content addressing — *only* if the anchor is a git tree. If a producer-authored
   `MANIFEST.sha256` that lists the anchor file is re-introduced, `MC-1` returns immediately.
4. **`MC-2`.** Fixed only by forbidding hybrid pre/post-build files. "Immutable pre-build objects" is a
   rule; a single file with two portions is the counterexample.
5. **`MC-3`.** Fixed only by `P4b`/`P5`. The DAG's shape is irrelevant to it.
6. **`MC-4`/`MC-5`.** Fixed only by `P7`(α) plus a discipline that completeness claims are mechanically
   checked. A shorter, cleaner DAG makes these *more* likely: fewer fields means fewer places for an
   inconsistency to be noticed.

## 13. Deliverable 7 — Residual risks no guard in the candidate can close

In design §9 style: only risks that **no guard in the candidate can close**, each with the reason.

| # | Risk | Why it cannot be closed here | Status vs design §9 |
|---|---|---|---|
| `RS-1` | **Self-attested producer *and owner* data is not cryptographically attested.** A producer with repository write access can author a false owner-ruling commit *before* the anchor, and no predicate can distinguish it from a genuine owner act. | Spec §42 (`:1544–1565`) normatively **accepts** this and forbids adding "any new entitlement, key, or signing mechanism … merely to manufacture cryptographic receipt signing" — which is exactly what closing it would require. Closing it alters the entitlement inventory `C13` reads, hence the §42 reconsideration trigger and a **new owner architecture decision** not available to this lane. | **extends** design `R1` (`:1022`), which covers producer data only, to **owner acts** — the candidate's new dependency |
| `RS-2` | **Verifier independence requires a host surface that does not exist and an artifact that has no durable home.** `P3` cannot be implemented or executed today. | Two independent owner decisions are prerequisites (`UD-2` = design `OD-8`; `UD-3` = design `OD-9`), and even after both land, the verifier must be able to re-execute `codesign` on the retained bundle — a capability, not a predicate. | design `R9` (`:1030`) + `R10` (`:1031`), **confirmed** |
| `RS-3` | **Single-host, single-operator generation; no independent off-host replay.** | An owner resourcing decision; a second host is not derivable from frozen bytes. | design `R3` (`:1024`) |
| `RS-4` | **`B1` baseline-rot.** `c6e5d058…` is pinned over host state (`Cellar` versions, `/opt/homebrew/opt/**` symlinks; MEASURED for the symlink class: `stage-b-discover-host.py` `:42–46`, `:120–123`). | The predicate fails **closed**, which is the safe direction, but it becomes unsatisfiable as the host drifts; re-anchoring requires an owner decision (`OD-1(b)` + Tier 2) and would itself be the weakening F `:264–296` warns against. | design `R8` (`:1029`) + `R4` (`:1025`), **confirmed** |
| `RS-5` | **`models/` and `output/` are gitignored**, so model/synthetic identity can never be durable evidence. | Requires an owner un-ignore decision under an explicit policy. `P8` cannot retain what cannot be committed. | design `R6` (`:1027`) |
| `RS-6` | **`codesign` / `swift build` internal network behaviour is `NOT_OBSERVED`.** | Observing it requires network monitoring, outside this turn's prohibition and outside the architecture. | design `R7` (`:1028`) |
| `RS-7` | **`C13`'s producer-authored `receipt["entitlements"]` block is outside any entitlement predicate.** | Structural: closing it needs a `C13` evidence-basis change, i.e. a spec-level decision. | design `R11` (`:1032`) |
| `RS-8` | **`A11`'s non-vacuity controls and package digest list remain producer self-attestation** even under a git-tree anchor; only their immutability becomes verifier-derived. | Closing it requires a verifier-side re-derivation of the manifest/attestation — i.e. the same new predicate architecture as `P3`, and arguably a §42 reconsideration. | design `R12` (`:1033`), **confirmed and narrowed** |
| `RS-9` | **The `run_config_digest` dual-algorithm seam** (`canonical_bytes` vs raw-file `sha256` under one field name) can bind a normalized value where a raw byte identity is required. | Ambiguity is structural until `OD-4` is decided; a predicate cannot choose the authority's algorithm for it. | design `D-5` (`:285–288`), **confirmed**; noted by RC3R `A-15` as absent from `§9`'s table |
| `RS-10` | **Unimplemented codes are indistinguishable from enforced ones in prose.** `ENTITLEMENT_ALLOWLIST_VIOLATION`, `C07_NOT_VERIFIER_DERIVED`, `ENTITLEMENT_DIGEST_BINDING_MISMATCH`, `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` appear in normative tables and in **no** `.py` file. | The design cannot assert its own enforcement; only a mechanical, per-code presence check can (`P7`(α)), and that check does not exist. This is the `MC-5` class. | **new** (`MC-4`/`MC-5`-adjacent; RC3R `A-15` found the *disclosure* gap, this names the *class*) |
| `RS-11` | **A tracked `C07` `PASS` already contradicts the path it names** (`LD-6`). | Not closable by the candidate: the historical artifact is frozen and must not be rewritten (design §14.4), and no predicate in the candidate re-validates historical packages. It must be recorded forward, and it means the repository has **no** admissible verifier-derived `C07` precedent. | **new** (MEASURED, this lane) |

---

## 14. Rejected alternatives, with reasons and reconsideration triggers

| # | Alternative | Reason rejected | Reconsideration trigger |
|---|---|---|---|
| `RA-1` | **Add a value-level entitlement predicate under OD-1(a)** (member count / member identity of the read arrays) | It **duplicates** B1: with `P4` armed, any value change moves `sha256(A3)` off the constant and fails. The design's own reasoning (`:940–942`) is correct and I adopt it. Adding it also constitutes new architecture. | If `OD-1(b)` is selected, `P4` is inert and a value-level guard becomes **necessary** — supplied by `P10` (verifier-computed delta), not by a new baseline-relative predicate. |
| `RA-2` | **Add cryptographic signing of owner acts / commit signing** now | Spec §42 (`:1544–1565`) normatively forbids adding "any new entitlement, key, or signing mechanism … merely to manufacture cryptographic receipt signing", and the change would alter the entitlement inventory `C13` reads. Out of this lane's authority. | An owner **§42 reconsideration** decision — i.e. the owner concludes that owner-act authenticity is required for Gate-0 admissibility. Until then `RS-1` stands. |
| `RA-3` | **Normalize environment-versioned inputs** (e.g. `Cellar → /opt/homebrew/opt`) to make the render host-independent | It requires changing the frozen renderer, is structurally undone by the renderer's `resolve()` call (`stage-b-render-entitlements.py:8`), replaces a byte-pinned authorization with version-loose indirection, and would **not** have prevented the historical failure (design `:875–878`). It also weakens `B1`. | Only if an owner explicitly re-authorizes renderer changes **and** accepts the loss of byte-pinned authorization — i.e. a Tier 2 architecture change, not a recovery. |
| `RA-4` | **Default to `OD-1(b)` (supersession) when no ruling resolves**, on the grounds that generation B is a new generation | Security-wrong: it silently discards the only baseline-relative anti-widening predicate. `MC-3` abuse path (i) is exactly this default in disguise. | None. `P4b` fixes the default to the **stronger** predicate. If the owner genuinely wants supersession, they must issue a ruling (`P5`/`P6`). |
| `RA-5` | **Keep `A14`/`A17` as a mutual digest pair but add offset/delayed anchoring** | The `MC-1` cycle has no fixed point; any scheme that makes the manifest's bytes depend on the anchor's bytes while the anchor's bytes depend on the manifest's bytes is unsatisfiable. Content addressing by git tree is the correct fix and needs no new tooling. | None. |
| `RA-6` | **Reuse `A16` as the branch carrier but anchor it in `S`** | Anchoring fixes `MC-3`'s abuse path (ii) but **not** (i): `od_1_reading` remains producer-authored, so a producer can simply *write the weaker branch at the freeze* and it is then perfectly anchored. Anchoring authenticates *when* a value was written, never *whether it was authorized*. | If an owner ruling is separately bound (`P5`), `A16` becomes redundant: the branch is a projection of the ruling, so a producer-authored `A16` should be a **non-load-bearing echo** at most. |
| `RA-7` | **Treat the design's §10 `OD-1` prose as the "separately retained ruling artifact"** | `§10` is authored by the **design's own author** and presents options; it is not an owner act and it records **no selection** (MEASURED: no recorded `OD-1` selection exists anywhere in `docs/`). Using it as the ruling artifact would let a designer's option list authorize a supersession. | Only if the owner's **actual selection** is recorded in a tracked, dated artifact distinct from the option list — which is `P5`'s requirement. |
| `RA-8` | **Certify the candidate as described in the spawn contract** | The candidate has **no tracked specification** (MEASURED, §4). There is no frozen object to certify and no field list to close. | The candidate is written, committed, and frozen as an artifact; then this lane's predicate set can be applied as a checklist. |

---

## 15. Unresolved owner decisions (noted, **not** taken)

| ID | Decision | Why it is security-relevant | Source |
|---|---|---|---|
| `UD-1` | Is owner-act authenticity (beyond commit authorship) required for Gate-0 admissibility? | Determines whether `RS-1` is accepted or whether a §42 reconsideration is opened. | spec §42 `:1544–1565`; design `R1 :1022` |
| `UD-2` | Authorize the V1/V2 strengthening scope **including a production caller for the v3 walk** (`OD-8`) | `P3`/`P9`/`P10` cannot fire without it; property 6 fails. | design `OD-8 :1168–1195` |
| `UD-3` | Retain the signed bundle (or a governed minimal form) as tracked evidence (`OD-9`) | `P3`'s subject needs a durable home; `P12`; the design's own §5.1 clause 2 is currently violated by its artifact set. | design `OD-9 :1197–1211`, `R10 :1031` |
| `UD-4` | Which artifact Step D's byte-invariance names (`OD-1(a)` vs `(b)`) | Selects whether B1 is retained or superseded; **decides properties 2/3/4**. | design `OD-1 :1041–1062` |
| `UD-5` | Which byte object `§41`'s entitlement-inventory digest binds (`OD-4`) | Resolves `W-5`'s dual-algorithm seam. | design `OD-4 :1137–1146` |
| `UD-6` | Tier 0 vs Tier 1 (`OD-6`) | Determines whether `P2`, `P9`, `P3` are machine-enforced or procedural. | design `OD-6 :1153–1161` |
| `UD-7` | Authorize the candidate one-way DAG **as a written, frozen specification** (`LD-0`) | Nothing can be certified until it exists as an artifact. | this lane, §4 |

---

## 16. Blockers

| ID | Blocker | Class |
|---|---|---|
| `BLOCKER-A` | **The candidate has no tracked, frozen specification** (`NOT_OBSERVED`, §4). No field list, no node schema, no predicate binding, no failure-code binding, no owner selection. It cannot be certified; §6–§12 are an attack on a prompt description. | specification |
| `BLOCKER-B` | **This lane cannot verify its own effective model/reasoning** (MEASURED: no runtime surface). `AGENTS.md` rule 21 requires the **parent** to verify effective values from supported runtime/config/metadata before accepting the lane; that obligation is unmet from inside the child. | process / model policy |
| `BLOCKER-C` | **Property 6 (verifier-derived signed-bundle evidence) is NOT PRESERVED** and cannot be made preservable without `UD-2` and `UD-3`. The v3 verifier surface is a stub; the measured bundle has no durable home; `ENTITLEMENT_ALLOWLIST_VIOLATION` and V1/V2 exist in no `.py` file. Generation B must not be described as verifier-derived or allowlist-protected. | security / capability |
| `BLOCKER-D` | **`MC-1`…`MC-5` all CONFIRMED** on the frozen substrate (§5). `MC-1` makes the design's pre-build anchor unsatisfiable; `MC-3` leaves the sole baseline-relative anti-widening predicate producer-selectable. The candidate's one-way DAG fixes `MC-1`'s *cycle* but **not** `MC-3`'s *branch* unless `P4b`/`P5` are specified. | security |
| `BLOCKER-E` | **`LD-6`** (MEASURED, new): the repository's only tracked `C07 = PASS` names a source path whose bytes hash to `3a2c93d0…` while its recorded `entitlement_inventory_digest` is `c6e5d058…`. There is **no** admissible verifier-derived `C07` precedent, and nothing in the implementation can detect the mismatch. | security / evidence |

---

## 17. Commands run / observed output (consolidated, condensed)

Every command below was run read-only in the lane worktree or the canonical root. `.../LANE-D` is the
lane worktree; `<design>` is the frozen substrate; `<spec>` is the governing C² spec.

```
# preflight
git -C .../LANE-D rev-parse HEAD               -> 8e3ba69b66905c05038dc3c2710bc42315898dfb
git -C .../LANE-D rev-parse --abbrev-ref HEAD  -> agent/run-20260920-.../LANE-D
git -C .../LANE-D status --porcelain=v1        -> (empty)
git -C <root> rev-parse HEAD ; origin/main     -> 8e3ba69b… ; e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b

# substrate identity
wc -l <design>                                 -> 1593
shasum -a 256 <design>                         -> 60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6
git rev-parse HEAD:<design>                    -> 1454b4649872905ef49d12191ddfaf6e96d0481d

# MC-1  acyclicity/exclusion search             -> 6 hits, none about A14/A17; no fixed point exists
# MC-3  consumer counts                         -> baseline_predicate_binding 1 (:475); a17_anchor_ref 1 (:474)
# MC-3  re-check sets (sed -n '420p;692p;743p;512p') -> A16 absent from all four
# MC-3  code absence (grep -rn over *.py)       -> none of the six declared codes exist
# MC-4  grep -rn "N-12" design-remediation/     -> (no output)
#       grep -c GENERATION_IDENTITY_COLLISION   -> 2 (used :422, :1010; defined nowhere)
# MC-5  ledger.md:188 records "Step ⇔ code binding … PASS" ; design :992/:995/:997/:1005/:447/:1000 contradict it

# verifier independence
grep -rn derive_stage_b_v3_verdict --include=*.py .  -> def :1558; callers = two test modules only
sed -n '438,454p' scripts/verify-stage-b-sandbox.py  -> hard NEEDS_WORK stub (V3_CERTIFICATION_WALK_NOT_YET_WIRED)
grep -rn ENTITLEMENT_ALLOWLIST_VIOLATION --include=*.py .   -> (no output)
grep -rn EVIDENCE_REFERENCE_BINDING_VIOLATION --include=*.py . -> :432 (v2 path) + tests only

# spec citations
grep -c "load-bearing" <spec>                  -> 0
sed -n '1134,1137p' <spec>                     -> §27 rule 4 binds execution_mode, not A16
sed -n '1544,1565p' <spec>                     -> §42 tamper-evidence limitation (accepted)
sed -n '71p;74p' <plan>                        -> byte-identical policy ; "No producer-authored security truth."

# byte identity / retention
shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements -> 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
wc -c  StageBSandboxRunner.entitlements codesign-entitlements.txt -> 803 ; 1861
git check-ignore -v .stage-b-build/host-discovery.json  -> exit 1 (NOT ignored)
git ls-files docs/gate0/runs                            -> (empty)

# LD-6 (new, this lane)
python3 json+hashlib reader on the tracked v2 target-safety artifact
  -> C07 status=PASS ; source=<renderer side-file path> ; recorded digest=c6e5d058…
  -> digest AT that exact path TODAY = 3a2c93d0…

# owner-ruling convention / candidate status
grep -n "OWNER RULING" run-20260915-.../ledger.md      -> :237 (prose section; no schema, no digest)
grep -rln "one-way|ONE-WAY|evidence DAG" --include=*.md . -> 1 unrelated pre-ASTRA note
ls docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/ -> No such file
```

## 18. `NOT_OBSERVED` register (this lane)

- **`NOT_OBSERVED` — this lane's effective model and reasoning level.** No in-session surface exposes
  them (`env | grep -c '^DSH_'` → 4, none model-related; no lane metadata file in the worktree).
  Declared values are `deepseek-flash` / `high`; **effective-value verification remains with the
  parent** (`BLOCKER-B`).
- **`NOT_OBSERVED` — the `codesign -d --entitlements :-` stdout-only extraction of the staged bundle.**
  This lane performed **no** `codesign` invocation, to keep the lane strictly free of tool execution.
  Consequence: the **768-byte / `c6e5d058…`** half of the decisive pair rests on the design's and the
  prior lanes' measurements and on the tracked v2 receipt (`macos-stage-b-c2-v2-receipt.md:54–59`,
  `:75`, `:117`), **not** on my own re-measurement. I did independently measure the other half — the
  803-byte `plistlib` side-file = `3a2c93d0…` — by pure file read (§5.6).
- **`NOT_OBSERVED` — the renderer's 4-entry vs 8-entry divergence digests** (`3a2c93d0…` vs
  `6de6d8dc…`, design `:160–166`). Establishing the second would require executing the renderer; I
  verified only that the *first* equals the side-file digest and that the build form passes no tool
  arguments (`stage-b-build-app.sh:11`), which is the structural precondition of the claim.
- **`NOT_OBSERVED` — the historical (baseline-producing) `host-discovery.json`, its invocation, and
  the original command that produced `c6e5d058…`.** Consistent with design §11.
- **`NOT_OBSERVED` — whether any additional copy of the pre-rebuild discovery exists outside the two
  repository roots.** Not searched; out of lane scope.
- **`NOT_OBSERVED` — `codesign` / `swift build` internal network behaviour.** No monitoring; prohibited.
- **`NOT_OBSERVED` — whether the owner has actually selected any `OD-1`…`OD-9` option.** I searched for
  selection records and found **no** recorded selection; the design says `OD-1` "remains undecided"
  (`:1448`) and RC3R `:615` independently records that no predicate reads the owner's decision.
- **`NOT_OBSERVED` — whether the candidate model has been specified, discussed, or drafted in any
  sibling lane's worktree.** Sibling worktrees are outside my read scope and were not inspected; only
  the declared spawn contract was attacked.
- **`NOT_OBSERVED` — the exact intended referent of "a separately retained ruling artifact" in the
  candidate.** No artifact is named; `A-1`/`A-3`/`A-11` and `C-8` analyse both readings.
- **`NOT_OBSERVED` — whether `swift build` products or `derive_target_safety_state` inputs differ on a
  second host.** Single-host measurement only (design `R3`).

**Length disclosure (process).** This memo is ~1500 lines, above the 400–900-line target in the spawn
contract. The overage is deliberate and attributable: the lane's own "rules for claims" require a
**path + line number for every factual claim** and observed output for every measurement, and the lane
carries **seven** deliverables plus an independent re-derivation of five `MC-` defects and eleven
attacks. The accepted predecessor security lane (`RC3R`, 1008 lines) established ~1000 lines as the
practical floor for this scope. If a shorter artifact is required, the safe compression is to delete
§5's line citations (already restated in §7/§9/§16) and §12 (a summary of §11) — **not** the predicate
tables in §7 or the measured evidence in §5.6, §8 and §9.

---

## 19. Verdict

**One line:** The candidate one-way evidence DAG is **architecturally sound but not certifiable and not
yet security-sufficient** — it correctly eliminates the `MC-1` mutual-digest cycle by construction, yet
as described it specifies **none** of the five mechanisms that make its own central claim ("the
owner-ruling branch is verified against a separately retained ruling artifact rather than
producer-asserted") real, so it inherits `MC-3` in full and **widens** it by deleting the cross-binding
fields the current design at least names; a minimum set of **ten machine-enforceable predicates plus two
procedural/blocked ones** (`P1`–`P12`, §7) is necessary and sufficient to defeat all eleven attacks, and
**one of the eight required security properties (property 6, verifier-derived signed-bundle evidence) is
NOT preserved today** and requires two unresolved owner decisions (`OD-8`, `OD-9`) before it can be.

**Supporting verdicts.**

- `MC-1`…`MC-5` are **all independently CONFIRMED** from the frozen bytes (§5).
- New measured finding **`LD-6`**: the repository's only tracked `C07 = PASS` names a source path whose
  current bytes hash to `3a2c93d0…`, not its recorded `c6e5d058…`; nothing in the implementation can
  detect it, and there is therefore **no admissible verifier-derived `C07` precedent** in the
  repository.
- Byte identity is **not** improperly weakened in the design's *stated* relations: the single
  `parsed(A3) == parsed(A2)` is a disclosed, measured serialization-boundary choice and is correctly
  bounded away from both the signed bytes and the baseline literal (§8.2). The weakening is in the
  **implementation** (`W-1`…`W-4`).
- Verifier independence: **most security claims are `PRODUCER_ASSERTED_ONLY` today**, including
  `C07`, `A3`, `A16`'s branch selector, `app_digest`, `target_safety_state`, and `C13`'s entitlements
  block; `V1`, `V2` and the allowlist closure are implemented nowhere (§9).
- No security predicate was **relaxed** by this lane's analysis; every recommendation is a
  strengthening or an explicit residual.
- `STATUS: COMPLETE`. `BLOCKERS: BLOCKER-A…E` (§16). No OD decision taken. Nothing written but this
  memo.

---

## 20. Memo commit

Single changed path:
`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-D-security-adversarial.md`.
Committed on branch
`agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-D`
with `git add <memo> && git commit -m "lane D: security / adversarial memo"`. No push.
