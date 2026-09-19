# Gate-0 Stage-B C² v3 — Reproducibility-Recovery Design

**Document role:** candidate recovery design (DESIGN ONLY — not an implementation plan, not an
implementation authorization, not a promotion).
**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Frozen base SHA:** `425d4b100d83ff42bac66817c7dc30ea0bbda78c`
**Controller branch:** `controller/gate0/portfolio-v1`
**Owner:** Gate-0 coordinator (`deepseek-flash`, reasoning `high`)
**Status:** `READY_FOR_OWNER_APPROVAL` — stops at design approval.

---

## 0. What this document is, and what it is not

This is the **single recovery design** produced by unioning six independent read-only discovery
lanes plus the coordinator's own direct verification. It answers one question: *how do we recover
from the historical non-reproducible baseline honestly, without weakening the security/evidence
rules, and create a future reproducible pre-live generation?*

It is **not** an implementation, an implementation plan, a spec revision, or an authorization. It
authorizes nothing. Every action it describes requires the owner decision named in §10.

**Evidence discipline.** Every claim below cites its source: a lane memo
(`lanes/<lane-id>.md`), the coordinator's own measurement (`parent-verification.md`), or a tracked
repository artifact. Claims that could not be established are marked `NOT_OBSERVED`. No claim here
is a `PASS`.

---

## 1. Verified current state (formal)

| Field | Value | Basis |
|---|---|---|
| Controller head | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` | `git rev-parse`; equals `origin/controller/gate0/portfolio-v1` |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `git fetch --prune origin`; local `main` equal |
| Governing C² spec | revision 6, semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7`; file blob at HEAD `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `parent-verification.md` §1 |
| v3 implementation plan | revision 9, blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`; owner-authorized for pre-live Tasks 1–20 | plan `:11`; v3 ledger `:339–341` |
| Shared contracts | `CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` maintained | spec §43 |
| Gate-0 maturity | `M3_SYNTHETIC_READY` | `COORDINATOR_STATE.md` `:13`, independently correct |
| Stage-B disposition | `NEEDS_WORK` | spec §51 `:1781`; v3 ledger `:945` |
| `C12` | `NOT_OBSERVED` | spec §51; v3 ledger `:944` |
| Stage-B `CERTIFIED_CANDIDATE_SHA` | does not exist | spec §51 `:1779` |
| Gate promotion | none | spec §51 `:1783` |
| `LIVE_V3_PROBE` | `NOT_EXECUTED` | v3 ledger `:944`; corroborated `NOT_OBSERVED` by absence of any v3 run artifact |
| Controller test surface | `1028 passed, 2 deselected, 0 failed`; v3 falsifier+verdict slice `55 passed` | coordinator measurement, this run |
| Workspace verifier | exactly the three historical `FAIL` lines + `PASS high-confidence secret scan` | coordinator measurement, this run |

**Authority/precedence rule applied throughout.** Tracked repository evidence and later
owner-recorded rulings supersede earlier handoff prose. A stale *status* sentence inside a frozen
document is a documentation-hygiene defect, **not** an authority problem, and is never repaired by
rewriting the frozen blob.

---

## 2. Root cause — reconciled

### 2.1 The blocker as recorded

`GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`
(v3 ledger `:308–326`), on the owner's ruling that Task-20 Step D clause 1 is **literal byte
invariance** against baseline
`c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` (v3 ledger `:237–245`;
plan `:1908`).

### 2.2 The historical failure is genuine

All nine prior-run claims are **CONFIRMED** from tracked evidence (lane B §Q5):

| # | Claim | Verdict | Key evidence |
|---|---|---|---|
| 1 | recorded baseline digest was genuine | CONFIRMED | first tracked at `237face`; recorded in the tracked v2 target-safety artifact's `configuration_binding`; self-consistent `artifact_digest` |
| 2 | Step D required literal BYTE invariance | CONFIRMED | plan `:71`, `:1908`; spec §28 `:1147–1154`; owner ruling v3 ledger `:237–241` |
| 3 | original renderer input set not durably retained | CONFIRMED | `docs/gate0/runs/` never tracked (`git ls-files` empty); `.stage-b-build/` untracked and **not** gitignored |
| 4 | unchanged renderer tried with several evidence-supported reconstructions | CONFIRMED | v3 ledger V1–V4 `:292–298`; renderer/discovery blobs identical `9a76dcd`…`425d4b10` |
| 5 | none reproduced the historical baseline | CONFIRMED | v3 ledger `:292–298` |
| 6 | baseline was **not** replaced | CONFIRMED | plan `:40` unchanged at every revision `8ec3d41`→`7de380f` |
| 7 | Step-M evidence package **not** created | CONFIRMED | no `docs/gate0/macos-stage-b-c2-v3-receipt.md` at any commit; `docs/gate0/runs/` never tracked |
| 8 | live v3 Stage-B probe **not** executed | CONFIRMED | no v3 run artifact exists; controller hardcodes `live_v3_probe_executed: False` |
| 9 | no Gate-0 promotion | CONFIRMED | spec §51; `COORDINATOR_STATE.md` |

**No historical failure is rewritten, excused, or softened by this design.**

### 2.3 The measured mechanism

The renderer is a **pure function** of a small input set (lane B §Q1, lane D §M-1, coordinator
§2). `scripts/stage-b-render-entitlements.py:15–20` reads only
`discovery["roots"]{worktree, worktree_src, python, python_runtime, model, synthetic, ffmpeg, ffprobe}`,
`discovery["tool_dependency_roots"]`, `discovery["python_dependency_roots"]` and the
`--output-root` argument. On the governed build path (`stage-b-build-app.sh:11–12` passes only
`--worktree` and `--output-root`) the **effective input projection is four read paths plus one
write root** — and the signing identity, bundle id, tool digests and `hosts_digest`
are written into `host-discovery.json` but **never read by `render()`**.

Three independently measured facts:

1. **The renderer is deterministic** (coordinator §4): two renders from one discovery input are
   byte-identical; discovery output is byte-identical across repeated invocations with the same
   arguments.
2. **The renderer and discovery tools are unchanged** (lane B §Q2): identical blobs at the
   baseline-measurement commit `9a76dcd` and at `425d4b10`.
3. **The render is reproducible from retained bytes** (lane D §M-1): loading the renderer and
   calling `render()` in-memory against the already-written `host-discovery.json` reproduces the
   shipped 803-byte plist byte-for-byte. **The stall is a pure retention defect.**

The inputs are nevertheless **environment-versioned**: `stage-b-discover-host.py:42–46`
deliberately preserves the version-pinned Homebrew formula root, and `:120–123` globs
`mpg123`/`zstd` `Cellar/*/lib`. The coordinator additionally measured a **structural** asymmetry:
`stage-b-build-app.sh:11` passes no tool arguments, so the governed build path can only ever
consume the **four-string** input form, while the full resolved-root closure (ffmpeg/python
prefixes, python runtime, synthetic root) requires an invocation form the build script never uses.
Two renders from the same host therefore differ by **set membership**: `3a2c93d0…` (4 entries) from
the build form versus `6de6d8dc…` (9 entries) from the full form.

### 2.4 Reconciled root cause — and the mis-scoped premise

Two defects were conflated. Both are real; only one is the blocker's actual cause.

**Defect 1 — the render input set was never retained (the actual cause).**
The build script unconditionally re-runs discovery into a fixed untracked scratch path
(`stage-b-build-app.sh:7`, `:11`) and overwrites it with no backup, no `--if-absent`, no pre-write
digest. The single recorded render input was destroyed by the next build. Nothing in any authority
layer requires the render **input set** to be retained — only the resulting **digest** (spec §41
`:1531`). This is the correct and sufficient explanation of
`BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` **as that token is scoped to the render
input**.

**Defect 2 — the baseline's artifact identity was mis-identified (reframes the blocker).**
The coordinator independently verified, reproducing lane F's measurement 3/3:

```
/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app | shasum -a 256
  = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4   (the Step-D baseline)
```

The plan's "Baseline rendered entitlement policy sha256" is **exactly the digest of the app
bundle's codesign-extracted embedded entitlements** — reproduced deterministically from the bundle
that is still present. Provenance is primary, not inferred: the tracked v2 receipt documents that
this exact path was populated by that exact command (`macos-stage-b-c2-v2-receipt.md:54–59`) and
records `entitlement_inventory_digest = c6e5d058…` (`:117`, `:75`).

| Artifact | Digest | Content |
|---|---|---|
| `codesign -d --entitlements :-` on the signed bundle | `c6e5d058…` | app-sandbox true; 4 read-only paths; 1 read-write path; **no network key** |
| `.stage-b-build/StageBSandboxRunner.entitlements` (renderer output, current) | `3a2c93d0…` | **identical parsed content**; different serialization only |

The two are **semantically identical** (parsed dicts compare equal) and differ only in
serialization: `codesign` emits single-line XML with an `https://` DOCTYPE; `plistlib` emits
multi-line XML with tabs and `http://`.

**Therefore:** the ledger's Step-D reproduction attempt compared the baseline against **renderer
output** — a category error about which artifact Step D names. The historical *observation* stands
and the baseline was never replaced; but the *scope* of
`BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` is **mis-stated**. The entitlement bytes named
by the baseline are reproducible today, byte-exactly, from the still-present bundle. What is
irrecoverable is `host-discovery.json` — the **render input**, which is a distinct defect (Defect 1)
and does not by itself make the recorded baseline unreachable.

**This design does not silently convert that finding into "Step D passes."** Step D's own wording
("rendered entitlement policy digest", plan `:40`/`:1908`) is genuinely ambiguous between the
renderer output and the bundle's extracted inventory, and plan `:40` calls the value *rendered*
while the v2 provenance shows it was *extracted*. That is an **owner adjudication** (§10, OD-1). The
finding's role here is to remove a false impossibility claim and to enlarge the owner's options — not
to self-certify.

**Additional confirmed defects in the same family** (each independently verified):

- **D-1 — evidence-path collision.** `stage-b-build-app.sh:12` writes renderer output to the
  **same path** the v2 receipt documents as the codesign-extraction evidence artifact, replacing
  byte-exact extraction evidence with byte-different but semantically-equal renderer output at the
  same path. This realization of "artifacts overwritten before preservation" is the mechanism that
  destroyed the comparison basis.
- **D-2 — no verifier-side binding of C07 to the signed bundle.** `scripts/target-safety-validate.py`
  reads a **caller-supplied** plist (`--entitlement-inventory`) and its CLI has **no app/bundle
  argument** (`:254–266`); `derive_target_safety_state` checks the digest **shape only**
  (`macos_stage_b_target_safety.py:445–447`). Nothing binds the C07 evidence to the bundle actually
  signed, so a widened bundle could be signed while a stale narrow plist is presented as its
  inventory.
- **D-3 — the staged generation-A package is inadmissible for two independent measured reasons**
  (lane D): its `source-identity.json` derives
  `UNEXPECTED_MODULE:gate0.feasibility.macos_stage_b_target_safety` (a §30.4 binding failure), and
  its target-safety artifact is structurally valid but **now `STALE`** (window ended
  `2026-09-16T17:25:56Z`) and binds `entitlement_inventory_digest = 3a2c93d0…`, the
  environment-current renderer value.
- **D-4 — the plan's byte-identity cross-reference is dangling.** Global Constraint 2 (plan `:71`)
  cites "(Task 3 step 7)" for the byte-identity requirement, but Task 3 Step 7 (plan `:648`) is the
  **commit** step; revision 9 has no `entitle` hit in the Task-3 body. This defect is absent from
  the v3 ledger's recorded B2-1…B2-26 list (found independently by lanes B and E).
- **D-5 — retained-package digest seam.** `write_run_evidence()` labels
  `sha256(canonical_bytes(run_config))` as `run_config_digest` while the receipt/C15 bind the
  raw-file `sha256`; two different values share one field name. No predicate consumes the package
  field today (disclosed, non-blocking).

---

## 3. Union of justified findings

Findings from six lanes plus the coordinator, deduplicated and dispositioned. **Evidence strength
controls**; no majority vote was taken.

| # | Finding | Source | Disposition |
|---|---|---|---|
| 1 | `c6e5d058…` is the codesign-extracted inventory, not a renderer output; reproducible 3/3 today | F §4; **coordinator-verified** | **ACCEPTED** — decisive |
| 2 | The blocker's *render-input* scope is genuine: `host-discovery.json` was never retained | B §Q3; D §M-1; C | **ACCEPTED** |
| 3 | Renderer/discovery are deterministic and unchanged | B §Q2; D §M-1; coordinator §4 | **ACCEPTED** |
| 4 | The render is a pure function of retained discovery bytes | D §M-1; coordinator §2 | **ACCEPTED** |
| 5 | `stage-b-build-app.sh` cannot consume a frozen discovery; it unconditionally re-discovers and overwrites | F class 12; D §11.1; coordinator §4 | **ACCEPTED** — core defect |
| 6 | Governed build path can only consume the 4-string input form; full closure needs an unused invocation form | **coordinator §4** | **ACCEPTED** |
| 7 | No authority layer requires retention of render *inputs* (spec §41 requires only the digest) | E §1 | **ACCEPTED** |
| 8 | C07 is not bound to the signed bundle (D-2) | F §5 class 5/8 | **ACCEPTED** — security blocking |
| 9 | `stage-b-build-app.sh:12` collision overwrote extraction evidence (D-1) | F §4.3 | **ACCEPTED** |
| 10 | Generation-A staged package is inadmissible (D-3) | D | **ACCEPTED** |
| 11 | Plan:71 `(Task 3 step 7)` cross-reference is dangling (D-4) | B §Q5; E §8.2 | **ACCEPTED** — new defect |
| 12 | `run_config_digest` dual-algorithm seam (D-5) | D | **ACCEPTED** — disclosed, non-blocking |
| 13 | `COORDINATOR_STATE.md` stale in 9 clauses | A §6 | **ACCEPTED** — reconciled in this turn |
| 14 | `01_CURRENT_STATE_AND_HANDOFF.md` has zero Stage-B/C² content | E §8.2 | **PARKED** — separate reconciliation surface |
| 15 | No tracked test verifies a real render against the baseline constant | B §Q6 | **ACCEPTED** — closed by design §6/§7 |
| 16 | Two historical entitlement *shapes* coexist in tracked prose (reconstruction trap) | B §Q6 | **ACCEPTED** — see §9 risk R5 |
| 17 | `/opt/homebrew/opt/**` unversioned symlink roots can silently resolve a different library with no digest change | F class 3 | **ACCEPTED** — new finding |
| 18 | `sorted(glob(...))[-1]` picks a lexicographically, not numerically, newest Cellar version | F class 3 | **ACCEPTED** — new finding |
| 19 | `resolve()` is non-strict in the renderer, so absent roots render as if present | F class 4; D | **ACCEPTED** |
| 20 | Repeatability identity fields are presence-only, never compared | F class 6 | **ACCEPTED** |
| 21 | v3 lacks v2's `EVIDENCE_REFERENCE_BINDING_VIOLATION` check | F class 8 | **ACCEPTED** |
| 22 | v3 verdict fails only on exception-key membership, not allowlist closure | F class 5b | **ACCEPTED** |
| 23 | `run_id` uniqueness and S25 filename are unenforced | F class 13 | **ACCEPTED** |
| 24 | Normalization cannot achieve environment-invariance without weakening, and is not needed | D §7; E §7 | **ACCEPTED** |
| 25 | Environment provenance, generation identity, normalization are *not* authority changes | E §7 | **ACCEPTED** |
| 26 | Lane D's conclusion "the baseline literal is unsatisfiable by any honest means" | D verdict | **PARTIALLY SUPERSEDED** — true of the **renderer output**; false of the codesign extraction (finding 1). Reconciled in §2.4 |
| 27 | Lane E's conclusion "no C² spec amendment required on reading A" | E §9 E-2 | **ACCEPTED, conditional** — becomes a spec question only under OD-1 option (b) |
| 28 | Lane F's claim of "5 read-only paths" in §4.2 | F §4.2 | **CORRECTED** — the authoritative measured content is **4** read-only paths (coordinator §4). Does not affect F's conclusion |

**Attacks audited and found structurally prevented:** hidden network activity in build/re-render
(renderer is pure; `discover-host` invokes only `/usr/bin/security` and `/usr/bin/otool`;
`macos/stage_b/Package.swift` declares zero remote dependencies); hidden dependency/model
acquisition (same manifest evidence); envelope-layer generation mislabeling (Step-M hard tests;
exact-string version equality; no retroactive promotion). **No lane found a path by which this
recovery shape requires weakening a security or evidence predicate.**

---

## 4. Two-generation model

```
GENERATION A  (2026-09-15 pre-live generation)
  disposition: FAILED / terminal, sealed, never rewritten
  run_id: run-20260915-stage-b-c2-v3-prelive
  state:  GOAL_BLOCKED_TECHNICAL / BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE
  Step-M package: NOT created
  staged F–J artifacts: uncommitted, and ADMISSIBLE-NEVER (D-3)
  live probe: NOT_EXECUTED ; C12 = NOT_OBSERVED ; no promotion

GENERATION B  (new, distinctly identified pre-live generation — NOT YET AUTHORIZED)
  captures the exact immutable build inputs FIRST (tracked, digest-bound)
    ↓
  renders entitlements FROM those retained bytes (unchanged renderer)
    ↓
  preserves the rendered bytes AND the bundle's verifier-extracted inventory
    ↓
  binds every hash and provenance record
    ↓
  proves deterministic re-render (independently, with a negative control)
    ↓
  only then may become a future pre-live candidate (still awaiting separate live authorization)
```

**Generation A must not be repaired, adopted, overwritten, or deleted.** Its value is that it
documents the defect. Generation B is a **new attempt**, which the existing identity model already
supports: `CANONICAL_CONTRACTS.md` §1/§6 ("Retries are new attempts"), implementation spec §2/§6
("creates a new run and never mutates an earlier run"; sealed failed attempts with `retry_of`), C²
§16/§27.4, and plan S24's `<run_id>` parameterization (lane E §7 item 4).

---

## 5. The recovery design

### 5.1 Normative rule

> **No render may be produced from an input that is not already durably retained, and no evidence
> digest may cite an artifact whose only home is untracked scratch state.**

This single rule is the whole design. Everything below is its discharge.

### 5.2 Capture order (fail-closed at every step)

| Step | Action | Fail-closed condition |
|---|---|---|
| C1 | Freeze the generation identity and the tool-source identities (renderer, discovery, build-app blobs) | `GENERATION_IDENTITY_ALREADY_EXISTS` |
| C2 | Run discovery **once**, into a **generation-scoped tracked** path | `BASELINE_INPUT_EXISTS` (no overwrite; `O_EXCL`/`set -C`) |
| C3 | Re-read the discovery and verify its recorded digest | `CAPTURE_DIGEST_MISMATCH` |
| C4 | Freeze `MANIFEST.sha256` over all captured inputs | `MANIFEST_INCOMPLETE` |
| C5 | Resolve and record the output root **and which source supplied it** (CLI arg vs discovery) | `OUTPUT_ROOT_SOURCE_CONFLICT` |
| C6 | Render from the **frozen** discovery bytes with the unchanged renderer | `RENDER_INPUT_NOT_FROZEN` |
| C7 | Verify the render digest against the manifest | `RENDER_DIGEST_MISMATCH` |
| C8 | Record environment provenance and generation identity | `PROVENANCE_INCOMPLETE` |
| C9 | Build and sign; **extract the bundle's entitlements with `codesign` as distinct evidence** | any entitlement outside the declared allowlist; any network key; identity drift |
| C10 | Prove deterministic re-render (§5.4) | `RENDER_NOT_BYTE_REPRODUCIBLE`, `REPRODUCIBILITY_PROOF_VACUOUS` |
| C11 | Write the generation record | `GENERATION_IDENTITY_COLLISION` |
| C12 | One evidence-package commit, whose direct parent is the frozen substantive candidate | `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`, `EVIDENCE_PACKAGE_PARENT_MISMATCH` |

### 5.3 Artifact set (all tracked under `docs/gate0/runs/<generation_b_run_id>/`)

**Frozen observation artifacts retain verbatim bytes; new records use canonical JSON.**

| ID | Artifact | Content |
|---|---|---|
| A1 | frozen `host-discovery.json` | the render input, byte-exact, **with its digest** |
| A2 | renderer output plist | the render, byte-exact, **on its own generation-scoped path** |
| A3 | bundle entitlement extraction | `codesign -d --entitlements :-` output, byte-exact, **on a path distinct from A2** |
| A4 | `run-config.json` + digest | the effective run configuration bytes |
| A5 | `render-inputs.json` | the **effective input projection** actually consumed (the 4 paths + write root), each with existence + resolution status |
| A6 | `environment-provenance.json` | OS build/arch, formula versions with their install-receipt timestamps, interpreter identity, recorded as **provenance, not as literals** |
| A7 | `tool-source-identity.json` | blob + file digests of renderer, discovery, build-app |
| A8 | `execution-source-identity.json` | the executed source closure |
| A9 | `signing-identity.json` | approved leaf CN, team id, bundle identifier, designated-requirement form |
| A10 | v3-bound target-safety artifact + `target_safety_state` | regenerated offline for **this** generation |
| A11 | `reproducibility-attestation.json` | the §5.4 proof record |
| A12 | `generation.json` | generation identity, `retry_of: <generation A run_id>`, and generation A's verbatim baseline digest in a field **named for non-satisfaction** |
| A13 | app digest | signed-bundle digest over sorted per-file digests |
| A14 | `MANIFEST.sha256` | every artifact's digest, verifiable with `shasum -c` |

`.stage-b-build/` remains **scratch** and must **not** become an evidence home.

### 5.4 Deterministic re-render proof (before any live execution)

1. Verify `MANIFEST.sha256`.
2. Verify the tool-source identities match the frozen blobs.
3. Render #1 from the **frozen** discovery with the recorded `--output-root`.
4. Render #2 with `--output-root` **omitted** — closes the two-source hazard and proves the
   recorded output root is the effective one.
5. Render #3 from a **relocated copy** of the frozen discovery — proves path-independence of the
   input handling.
6. **Negative control:** render from a deliberately perturbed discovery and require a **different**
   digest — proves the proof is not vacuous.
7. Re-validate the **policy** on the frozen bytes (byte equality is never accepted as policy proof,
   and vice versa).
8. Record the signing consequence, including that the bundle's observed extracted inventory matches
   the frozen render's **parsed content** — asserting the *parsed* relation, not a raw byte relation
   between A2 and A3, which are legitimately different serializations.
9. Record the off-host / later-date reproduction requirement as an explicit, separately-authorized
   step (residual risk R3).

### 5.5 Generation separation (machine-enforced)

- Generation B uses a **fresh `run_id`** and a **fresh directory**; `GENERATION_NAMESPACE_REUSE`
  fails closed if the S24/S25 path already exists in Git history with different content.
- Generation B carries its **own** `run_config_digest`, `execution_source_identity_digest`,
  `app_digest`, target-safety artifact, and evidence-package commit.
- Generation A's baseline digest may appear in generation B **only** in a field explicitly named
  for non-satisfaction, together with the owner-visible delta record.
- `generation.json` is explicitly **non-load-bearing**; binding is enforced by the §27-rule-4
  bindings, not by the record's own assertion.

### 5.6 What explicitly does NOT happen

- No normalization of environment-versioned inputs. `Cellar → /opt/homebrew/opt` normalization is
  rejected: it would require changing the frozen renderer, it is structurally undone by the
  renderer's `resolve()` call, it replaces a byte-pinned authorization with version-loose
  indirection, and it would not have prevented this failure (lane D §7).
- No semantic/category/key-set equivalence substituted for byte identity anywhere authority
  requires bytes.
- No hand-editing of a captured discovery.
- No pinned-but-absent root rendered as if present.
- No renderer output used as the C07 evidence for the signed bundle.

---

## 6. Non-weakening statement

**The recovery shape requires no weakening of any security or evidence predicate.** Specifically,
it does not relax `C07`/`C13`, `C15` or the `VALIDATED` derivation, the byte-identity requirement,
`Global Constraint 2`/`5` (plan `:71`, `:74`), spec §28 (`:1153`), §41 (`:1538–1542`) or the §42
rules. The two required additions are **strengthenings**:

- **V1 — verifier-derived entitlement inventory.** The verifier must execute `codesign -d
  --entitlements :-` on the exact bundle whose `app_digest` the receipt binds, and compare against
  the artifact's `entitlement_inventory_digest` and the recorded expected inventory. Fail
  (`C07_NOT_VERIFIER_DERIVED`, `ENTITLEMENT_DIGEST_BINDING_MISMATCH`) on extraction-digest
  mismatch, bundle-digest mismatch, or any caller-supplied inventory path. Removes the
  producer-authored-boolean path (D-2).
- **V2 — byte-invariance against a codesign extraction, with the historical value retained and
  still checked.** Fail (`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`) if the historical digest is
  absent from the package or a new digest is presented as satisfying it.

Neither V1 nor V2 lowers a predicate. V1 strictly replaces a producer assertion with a verifier
measurement; V2 strictly adds a retained check.

**One owner decision remains security-relevant** (§10 OD-1): which artifact Step D's
byte-invariance names. If the decision permits a caller-supplied inventory path, or permits the
renderer output to be the C07 evidence, then `C07` degrades to a producer-authored boolean and the
Stage-B security claim stops being independently derived. That is a security-predicate weakening,
not a labeling change.

---

## 7. Minimality — tiers

| Tier | Change set | New code | New substantive SHA | Authority change |
|---|---|---|---|---|
| **Tier 0** | Retain discovery bytes in a tracked generation dir; re-render from them with the **unchanged** CLI; manifest; existence/resolution preflight; provenance + generation records | **none** | **no** | owner ruling only |
| **Tier 1** | Optional: a small capture wrapper and/or a frozen-discovery passthrough in `stage-b-build-app.sh` so the build script can consume a retained discovery instead of re-discovering | small, in `scripts/` | **yes** — must land *before* the substantive freeze and be re-certified | owner ruling only |
| **Tier 2** | Authority amendment re-anchoring Step D clause 1 for generation B (and, only under OD-1 option (b), a narrow C² revision) | none | no | **owner decision** |

**Tier 0 is sufficient** for a byte-reproducible generation B. Its one wart: because
`stage-b-build-app.sh:11–12` unconditionally re-runs discovery, Tier 0 uses the documented two-step
invocation (discover → render) rather than a single script call. Tier 1 is justified **only** if the
owner wants machine enforcement inside the build script; it costs a new substantive candidate SHA
and a full re-certification, so it must land before the freeze if it lands at all.

**Scope boundary for this turn:** Tier 0/1 are runtime/source work and are **out of scope** here.
This document designs them; it does not perform them.

---

## 8. Failure modes — how each step fails closed

| Condition | Effect |
|---|---|
| `CAPTURE_DIGEST_MISMATCH` | stop; generation not created |
| `BASELINE_INPUT_EXISTS` | stop; never overwrite a retained input |
| `OUTPUT_ROOT_SOURCE_CONFLICT` | stop; the effective output root is ambiguous |
| `RENDER_INPUT_NOT_FROZEN` | stop; no render from unfrozen input |
| `RENDER_DIGEST_MISMATCH` | stop; capture and render disagree |
| `RENDER_NOT_BYTE_REPRODUCIBLE` | stop; generation B is not reproducible |
| `REPRODUCIBILITY_PROOF_VACUOUS` | stop; the negative control did not diverge |
| `ENTITLEMENT_POLICY_INVARIANT_VIOLATION` | **security failure**; stop |
| `PINNED_ENTITLEMENT_ROOT_ABSENT` | stop **before** live; never record the resulting denial as probe evidence |
| `C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH` | security failure; stop |
| `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` | stop; the historical value was silently dropped |
| `GENERATION_IDENTITY_COLLISION` / `GENERATION_NAMESPACE_REUSE` | stop; new attempt requires a new identity |
| `EVIDENCE_NOT_RETAINED` | stop; an evidence digest cites scratch state |
| `TARGET_SAFETY_STATE != VALIDATED` | stop per plan Step J; do not weaken C15 |

---

## 9. Residual risks no guard in this design can close

| # | Risk | Why it cannot be closed here |
|---|---|---|
| R1 | Self-attested producer data is not cryptographically attested (spec §42) | Accepted and disclosed; closing it alters the entitlement inventory C13 reads → a §42 reconsideration trigger and a new owner architecture decision |
| R2 | No offline re-measurement of OS observations; `checks[].status`, `host_state_binding` and the validity window remain producer-authored | Spec-level (§11.5); closing it needs live verification-time re-measurement or attestation |
| R3 | The deterministic re-render proof is single-host; independent host/operator replay is not performed | An owner resourcing decision |
| R4 | `/opt/homebrew/opt/**` unversioned symlink roots can silently resolve a different library with no digest change | Closing needs forbidding unversioned roots outright or capturing the runtime `dlopen` closure |
| R5 | Two historical entitlement **shapes** coexist in tracked prose (4-root vs 6/9-root), a reconstruction trap for any future reader | Documentation defect; mitigated by making the effective input projection an explicit artifact (A5) |
| R6 | `models/` and `output/` are `.gitignore`d, so model/synthetic identity can never be durable evidence | Requires an owner un-ignore decision under an explicit policy |
| R7 | `codesign`/`swift build` internal network behaviour is `NOT_OBSERVED` | Observing it requires network monitoring, outside this turn's prohibition |
| R8 | The B1 baseline-rot family (a fixed baseline recorded over non-frozen host state) recurs wherever a baseline is frozen over mutable host state | Separate defect class; mitigated, not closed, by capturing provenance |

---

## 10. Owner decisions required (exact, minimal, non-bundled)

### OD-1 — Which artifact does Step D's byte-invariance name? (security-relevant)

- **Type:** A/B. **Recommend: (a).**
- **(a)** The **codesign extraction of the signed bundle's embedded entitlements** — the artifact
  whose digest `c6e5d058…` actually is (coordinator-verified). This makes Step D a check on the
  policy **actually embedded in the signed bundle**, which is strictly *stronger* than a side-file
  the build can rewrite, and makes Step D satisfiable today without replacing the baseline or
  weakening anything.
- **(b)** The **renderer output file**. Under this reading the plan-time literal is not satisfiable
  by the unchanged renderer from any honest reconstruction, and generation B needs an explicit
  re-anchoring.
- **Predicate at risk if decided wrongly:** `C07_entitlement_inventory` and
  `configuration_binding.entitlement_inventory_digest` (spec §7.1 item 2, §41, §28).
- **Does not authorize:** using a caller-supplied inventory path as C07 evidence in either branch.

### OD-2 — Seal generation A as a terminal failed attempt, with no retro-edit

- **Type:** Yes/No. **Recommend: YES.**
- **Authorizes:** recording the terminal disposition in a **new** record/commit; a new generation
  identity for the recovery attempt; treating generation A's uncommitted F–J artifacts as
  **non-reusable**; optionally committing those artifacts **verbatim** as historical-failure
  evidence alongside a `generation.json` marking them inadmissible (D-3).
- **Does not authorize:** replacing, relaxing, re-freezing or retiring `c6e5d058…` **as generation
  A's recorded value**; editing the plan, the C² spec, the 20260915 ledger, or any historical
  receipt/fixture/test; claiming generation A's Step-M package; treating generation A's `VALIDATED`
  artifact (`3393a386…`) or app digest as governing; any live probe.

### OD-3 — Authorize generation B and fix Step D's assertion for it

- **Type:** Yes/No, plus a mechanism choice. **Recommend: YES / M1.**
- **Question:** authorize a new, distinctly identified pre-live generation B under Task 20's
  pre-live envelope, with Step D clause 1 satisfied **for generation B** by generation-local byte
  reproducibility: the render input set is captured, tracked and digest-bound before the asserted
  render (§5.2 C2–C4); the rendered policy is byte-reproducible from those retained bytes, proved by
  the §5.4 procedure; the §28 content invariants hold unchanged (approved leaf, unchanged bundle id,
  unchanged designated-requirement form, renderer takes no mode input, `network.client`/`.server`
  absent, `app_sandbox: true`, no widening); the historical baseline is preserved as generation A's
  record and is **not** a pass condition for B; and B carries its own run-config, v3-bound
  target-safety artifact and `VALIDATED` derivation, app digest, source identity, and single
  evidence-package commit whose direct parent is B's frozen substantive candidate.
- **M1 (recommended, narrowest):** an **owner ruling** superseding Step D clause 1 for generation B;
  the frozen plan stays byte-identical at `f6b89017…`. Precedent: Owner Ruling B / D4 ("the frozen
  historical implementation plan is not rewritten").
- **M2:** issue plan **revision 10** with the same replacement, preserving revision 9 in Git history.
- **Does not authorize:** the live v3 signed probe (still needs the separate Step-P authorization
  naming the certified candidate, app digest, entitlement digest, source-identity digest, run-config
  digest, target-safety artifact, target literal and live scope); any entitlement or signing
  widening; normalization of the render inputs; reuse of generation A's baseline as a pass condition
  or of generation A's artifacts; any change to v3 predicates, C13/C15/C12, precedence, the terminal
  sweep, or shared contracts; Gate promotion; protected/archive media; provider/cloud/model/
  dependency activity.

### OD-4 — Which byte object does spec §41's entitlement-inventory digest bind? (clarifying)

- **Type:** A/B. **Recommend:** the **codesign extraction of the signed bundle** (consistent with
  OD-1(a)), and the **raw-file** `sha256` as the governing `run_config_digest` algorithm
  (consistent with the receipt/C15 side of the D-5 seam).
- **Effect:** resolves D-2 and D-5 as explicit bindings; adds nothing to the spec on the
  OD-1(a)/E-2(A) reading.

### OD-5 — Is a local machine identifier permitted in environment provenance? (refinement)

- **Type:** Yes/No. Lane D treated it as `NOT_OBSERVED` to respect the hostname prohibition. A
  local, non-network machine identifier would materially improve provenance.

### OD-6 — Tier 0 versus Tier 1? (refinement)

- **Type:** A/B. **Recommend:** Tier 0 first; Tier 1 only if machine-enforced build consumption is
  wanted, in which case it must land before generation B's substantive freeze.

### OD-7 — Live generation: re-use generation B's frozen entitlement bytes, or take a fresh capture? (refinement)

- **Type:** A/B. **Recommend:** re-use the frozen bytes with the root-existence preflight, so the
  live run's authorization names exactly the bytes that were certified.

### The one spec-layer question

Under **OD-1(a)** and spec §28's own next sentence — "*A new executable/app digest is expected and
must create a **new** target-safety and repeatability binding rather than pretending the previous
digest still governs. The previous digest's receipts and artifacts are preserved as historical*" —
**no C² specification amendment is required**, and §41 already requires offline regeneration plus
re-derivation. §28's "byte-identical rendered entitlement policy" then reads as a
**mode / unchanged-renderer invariance** property (the renderer takes no mode input), not a
cross-environment digest reproduction. That is reading **A** of lane E's E-2.

A spec amendment becomes necessary **only** under OD-1(b) combined with a cross-environment reading
of §28; in that case it is one narrow C² revision (revision 7) confined to §28's clause, with Parts
I–III preserved.

---

## 11. `NOT_OBSERVED` register

- The historical (baseline-producing) `host-discovery.json` bytes, its invocation, and its
  run-state roots — not retained anywhere observable.
- The historical `Cellar` formula versions at baseline time. (Partly narrowed: the coordinator
  measured that currently installed `mpg123 1.33.7` (2026-09-13T10:23:16Z), `ffmpeg 9.0.1_1`
  (2026-09-13T10:23:17Z) and `zstd 1.5.7_1` (2026-07-10T19:22:07Z) all predate the earliest
  recorded v2 target-safety artifact, so version drift is **not** the dominant divergence axis.)
- Whether the baseline was rendered in this worktree path at all.
- The original command that produced `c6e5d058…`. Its artifact identity is established by
  measurement and by the tracked v2 receipt, but the original invocation was not observed.
- The baseline plist bytes (only the digest is recorded).
- Whether any additional copy of the pre-rebuild discovery exists outside the two searched
  repository roots.
- Independent host/operator reproduction (R3).
- Independent certifier reproduction of this design's measured claims (the certification wave in
  §12 is the mechanism that closes this).
- `codesign`/`swift build` internal network behaviour (R7).
- A machine identifier (deliberately unread — hostname prohibition).

---

## 12. Certification wave

Per `SUBAGENT_LANE_PROTOCOL.md` §10.3, three independent `high` certification lanes review the
frozen post-synthesis state from one SHA. They review the integrated design, not each other's work.
Results are recorded in the run ledger.

---

## 13. Standing

**Design status:** `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_READY_FOR_OWNER_APPROVAL`

This document stops at design approval. It does not create an implementation plan, does not
authorize implementation, does not execute the live probe, and does not promote Gate 0. The
preferred shape in §4 is the **tested outcome** of this analysis, not a predetermined verdict: it
survived six independent lanes and an adversarial review, and it carries the reconciliation of the
one finding that reframed the original blocker.
