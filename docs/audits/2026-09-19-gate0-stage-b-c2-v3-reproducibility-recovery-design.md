# Gate-0 Stage-B C² v3 — Reproducibility-Recovery Design

**Document role:** candidate recovery design (DESIGN ONLY — not an implementation plan, not an
implementation authorization, not a promotion).
**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Frozen base SHA (discovery wave):** `425d4b100d83ff42bac66817c7dc30ea0bbda78c`
**Design snapshot anchor:** this document is the revision produced after certification
generation 1 on frozen SHA `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6`. The controller head at the
time of writing is **not** that SHA; see §1 for the explicit three-way distinction. Lane evidence
(discovery + both certification generations) is durably integrated under
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/`.
**Controller branch:** `controller/gate0/portfolio-v1`
**Owner:** Gate-0 coordinator (`deepseek-flash`, reasoning `high`)
**Status:** `READY_FOR_OWNER_APPROVAL` — stops at design approval.

> **Revision note (certification generation 1).** Three independent certifiers reviewed the prior
> snapshot from one frozen SHA and returned `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` /
> `NOT_CERTIFIED`. Their union of justified blockers is resolved in this revision. The changes are
> listed in §14 so the diff is auditable rather than silent. Two blockers were **integration**
> defects (cited lane evidence was not in the frozen tree), two were **authorization/wiring** defects
> (strengthenings declared but ungranted; a guard with no mechanism), and one was a **genuine design
> gap** (the signed entitlement bytes were not bound to the frozen render). No security predicate was
> relaxed to close any of them.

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
| Controller head at the discovery-wave freeze | `425d4b100d83ff42bac66817c7dc30ea0bbda78c` | `git rev-parse` at wave start |
| Controller head now (post-integration) | see §14; the design snapshot anchor is `958fc4f6…` | `git rev-parse controller/gate0/portfolio-v1` |
| `origin/controller/gate0/portfolio-v1` | `425d4b10…` at wave start; advanced by this turn's authorized push | `git rev-parse` |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; **not modified by this turn** | `git fetch --prune origin`; local `main` equal |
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
Two renders from the same host therefore differ by **set membership**: `3a2c93d0…` (4 read-only
entries) from the build form versus `6de6d8dc…` (**8** read-only entries) from the full form. The
full form does not contribute a `roots.model` entry because no `--model-root` is supplied and the
renderer filters falsy roots at `:18`.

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

**Two further pieces of corroboration, both found by independent certification:**

1. **Tracked corroboration for the OD-1(a) reading.** Plan revisions 1–3 explicitly qualified the
   baseline row with `(.stage-b-build/StageBSandboxRunner.entitlements)` — naming the **file path**
   the codesign extraction wrote to. Revision 9 dropped that qualifier, which is how the artifact
   identity became ambiguous in the first place. This is tracked evidence that the baseline was
   understood as the *extracted inventory artifact*, not as a fresh renderer output.
2. **Structural impossibility proof.** No `plistlib`-produced file can ever equal `c6e5d058…`,
   because `codesign` emits a single-line XML header with an `https://` DOCTYPE while `plistlib`
   emits a multi-line, tab-indented header with `http://`. This upgrades the argument from
   "no reconstruction was found" to "no renderer output of any input can match this digest" — a
   strictly stronger and more durable finding.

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
("creates a new run and never mutates an earlier run"; sealed failed attempts with `retry_of`),
**C² §26** (`:1093–1118`, the v1/v2/v3 version model) and **§47.2** (`:1694–1705`, no retroactive
reinterpretation), plus plan S24's `<run_id>` parameterization (lane E §7 item 4).

**Citation correction (after certification generation 2).** An earlier revision also cited C² §16
(`:816–838`, repeatability) and §27 rule 4 (`:1135–1137`) as support for the two-generation model.
They do **not** support it: §16 governs repeatability *within* a run and explicitly refuses byte
comparison of derived fields, and §27.4 governs mode-consistent lifecycle behaviour. Those two
citations are **withdrawn**; the four sources above are the support.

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
| C2 | Run discovery **once** into a **generation-scoped tracked** path, using a **frozen, recorded argv** (§5.7) | `BASELINE_INPUT_EXISTS`; `MANIFEST_INCOMPLETE` |
| C3 | Re-read the discovery and verify its recorded digest | `CAPTURE_DIGEST_MISMATCH` |
| C4 | Freeze `MANIFEST.sha256` over all captured inputs | `MANIFEST_INCOMPLETE` |
| C5 | Resolve and record the output root **and which source supplied it** (CLI arg vs discovery) | `OUTPUT_ROOT_SOURCE_CONFLICT` |
| C6 | Render from the **frozen** discovery bytes with the unchanged renderer, with the recorded `--output-root` | `RENDER_INPUT_NOT_FROZEN` |
| C7 | Verify the render digest against the manifest | `RENDER_DIGEST_MISMATCH` |
| C7a | **Pre-sign binding (see §5.7).** Require the entitlements file about to be signed to be **byte-identical** to A2 and to the manifest record | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
| C8 | Record environment provenance and generation identity | `PROVENANCE_INCOMPLETE` |
| C9 | Build and sign; **extract the bundle's entitlements with `codesign` as distinct evidence**; validate against the **declared allowlist** (§5.6) | `ENTITLEMENT_POLICY_INVARIANT_VIOLATION`; `ENTITLEMENT_ALLOWLIST_VIOLATION`; `SIGNING_IDENTITY_DRIFT` |
| C9a | **Validate every pinned/discovered root exists** before any render is relied upon | `PINNED_ENTITLEMENT_ROOT_ABSENT` |
| C9b | Regenerate the v3-bound target-safety artifact offline for **this** generation and derive `target_safety_state` | `TARGET_SAFETY_STATE_NOT_VALIDATED` |
| C10 | Prove deterministic re-render (§5.4) | `RENDER_NOT_BYTE_REPRODUCIBLE`, `REPRODUCIBILITY_PROOF_VACUOUS` |
| C11 | Write the generation record | `GENERATION_IDENTITY_COLLISION` |
| C12 | One evidence-package commit, whose direct parent is the frozen substantive candidate | `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`, `EVIDENCE_PACKAGE_PARENT_MISMATCH`, `EVIDENCE_PACKAGE_IS_THE_CANDIDATE` |

**Every failure code in the §8 table is bound to a step above, and every step above has at least
one code.** This correspondence is a checklist item for any future certifier.

### 5.3 Artifact set (all tracked under `docs/gate0/runs/<generation_b_run_id>/`)

**Frozen observation artifacts retain verbatim bytes; new records use canonical JSON.**

| ID | Artifact | Content |
|---|---|---|
| A1 | frozen `host-discovery.json` | the render input, byte-exact, **with its digest** |
| A2 | renderer output plist | the render, byte-exact, **on its own generation-scoped path** |
| A3 | bundle entitlement extraction | `codesign -d --entitlements :-` output, byte-exact, **on a path distinct from A2** |
| A4 | `run-config.json` + digest | the effective run configuration bytes |
| A5 | `render-inputs.json` | the **effective input projection** actually consumed (the read-only paths and the write root), each with existence + resolution status, **plus the exact recorded discovery/rendering argv and the recorded `--output-root` with its source** |
| A6 | `environment-provenance.json` | OS build/arch, formula versions with their install-receipt timestamps, interpreter identity, recorded as **provenance, not as literals** |
| A7 | `tool-source-identity.json` | blob + file digests of renderer, discovery, build-app |
| A8 | `execution-source-identity.json` | the executed source closure |
| A9 | `signing-identity.json` | approved leaf CN, team id, bundle identifier, designated-requirement form |
| A10 | v3-bound target-safety artifact + `target_safety_state` | regenerated offline for **this** generation |
| A11 | `reproducibility-attestation.json` | the §5.4 proof record, including every non-vacuity control's input and output digest |
| A12 | `generation.json` | generation identity, `retry_of: <generation A run_id>`, and generation A's verbatim baseline digest in a field **named for non-satisfaction** |
| A13 | app digest | signed-bundle digest over sorted per-file digests |
| A14 | `MANIFEST.sha256` | every artifact's digest, verifiable with `shasum -c`. Its **own** digest is anchored in the run ledger **before** the build step (§5.7), so a post-build rewrite cannot launder a clobbered artifact |
| A15 | `entitlement-allowlist.json` | the §5.6 permitted/forbidden key sets that C9 validates against |
| A16 | `baseline-identity.json` | **load-bearing** record of generation A's verbatim baseline digest, the OD-1 reading applied, and — under OD-1(a) — the B1 pass-condition result. Under OD-1(b) it records the owner-authorized delta. This is deliberately **not** `generation.json`, which §5.5 declares non-load-bearing |
| A17 | `signer-input-anchors.json` | the pre-build anchors required by §5.7 (digests of A1, A2, A14, A15, A7) |

`.stage-b-build/` remains **scratch** and must **not** become an evidence home.

### 5.4 Deterministic re-render proof (before any live execution)

1. Verify `MANIFEST.sha256`, and verify the manifest's **own** pre-build anchored digest is
   unchanged (see §5.7).
2. Verify the tool-source identities match the frozen blobs.
3. Render #1 from the **frozen** discovery A1 with the recorded `--output-root`. **Require
   `bytes(render #1) == A2`**; failure ⇒ `RENDER_NOT_BYTE_REPRODUCIBLE`.
4. Render #2 with `--output-root` **omitted**. **Require `bytes(render #2) == A2`** — under the
   design's recorded-input rule the discovered output root must equal the recorded one, so a
   divergence is a real finding, not a tolerated variation. **Note (measured):** when the recorded
   and discovered roots agree this step cannot *fail*; its value is that it *detects* the
   `OUTPUT_ROOT_SOURCE_CONFLICT` case that C5 also guards, so it is a confirmation with a real
   trigger rather than a tautology.
5. Render #3 from a **relocated copy** of A1 identical in bytes. **Require `bytes(render #3) == A2`**
   — a confirmation that path resolution is not relative to the discovery file's location.
6. **Non-vacuity controls (measured, not assumed).** Render from **each** of the following
   deliberately perturbed discovery inputs and require a **different** digest from A2 for **every**
   one:
   - a mutated value inside an **effective** root (e.g. `roots.worktree`);
   - a mutated `tool_dependency_roots` entry;
   - a mutated `python_dependency_roots` entry;
   - a mutated `--output-root`.
   Perturbing a field the renderer does **not** read (e.g. `signing.common_name`, `tools.*.digest`,
   `schema_version`, `status`) must produce an **identical** digest — this second half is asserted
   positively, because a perturbation of an unread field is exactly the mistake that would make a
   naive negative control fire `REPRODUCIBILITY_PROOF_VACUOUS` against a correct implementation.
   `REPRODUCIBILITY_PROOF_VACUOUS` fires if **any** effective-field perturbation fails to diverge
   **or** if **any** unread-field perturbation diverges.
7. Re-validate the **policy** on the frozen bytes (byte equality is never accepted as policy proof,
   and vice versa).
8. Record the signing consequence: the bundle's extracted inventory must match the frozen render's
   **parsed content**, and the pre-sign byte binding of §5.7 must hold. The asserted relation is
   therefore *(i)* A2 ≡ the bytes actually signed (byte-exact) and *(ii)* parsed(A3) == parsed(A2) —
   never raw-byte equality between A2 and A3, which are legitimately different serializations.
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

### 5.6 Declared entitlement allowlist (C9's reference set)

C9's "declared allowlist" is **not** left implicit. Generation B declares, as a tracked artifact
(A15) and as a normative constant in the manifest:

**Permitted entitlement keys — exactly these, and nothing else:**

```
com.apple.security.app-sandbox                                       (must be true)
com.apple.security.temporary-exception.files.absolute-path.read-only (array of absolute paths)
com.apple.security.temporary-exception.files.absolute-path.read-write(array of absolute paths)
```

**Explicitly forbidden keys — any occurrence is fatal, not merely non-matching:**

```
com.apple.security.network.client
com.apple.security.network.server
com.apple.security.network.*                       (any network-shaped key)
any *.temporary-exception.* key outside the two above
```

**Rule: allowlist closure, not denylist membership.** Any key in the signed bundle's extracted
entitlements that is not in the permitted set is `ENTITLEMENT_ALLOWLIST_VIOLATION` — **including**
keys the current evaluators ignore. This is deliberately stronger than the existing check, which
fails only on membership of a four-key denylist (`macos_stage_b_verdict.py:80–85`, `:212–213`) and
therefore neither FAILS nor reports `NOT_OBSERVED` for an unknown network-shaped exception
(certified finding, lane F class 5b).

### 5.7 Binding the signed bytes to the frozen render — and Tier 0 honesty

**The gap this closes (certified blocker G-1).** `scripts/stage-b-build-app.sh:11–12`
*unconditionally* re-runs discovery and re-renders into `$ENTITLEMENTS` immediately before
`codesign` signs that same path at `:19`. Freezing A2 therefore does **not** by itself make the
**signed** generation byte-reproducible: the script will overwrite A2's path with an
environment-current render unless a guard intervenes. Without a guard, generation B could be
labelled byte-reproducible while the bundle's actual entitlements came from an unfrozen render.

**C7a — signing-input integrity at Tier 0 (normative).** The hazard is structural:
`scripts/stage-b-build-app.sh:8,11–12,19` reads `$ENTITLEMENTS`, **re-renders into that same
path**, and then signs it — all inside one invocation, with no interposable step and with no
`set -C` in the script (`:2` is `set -euo pipefail` only). Therefore:

- **The build script must never be pointed at the tracked A1/A2 paths.** Pointing
  `STAGE_B_ENTITLEMENTS` at A2 lets `:12` overwrite the frozen artifact in place before `:19`
  signs the overwritten bytes. An earlier revision of this design specified exactly that and was
  correctly rejected in certification: it would have recursed the original overwrite defect
  against generation B's own tracked evidence. **This is now prohibited.**
- **Tier 0 procedure.** Copy A1 and A2 into an ephemeral scratch directory; set
  `STAGE_B_DISCOVERY` and `STAGE_B_ENTITLEMENTS` to the **scratch copies**; run the build there.
  The tracked A1/A2 are read-only inputs to this step and are never the script's write targets.
- **Anchors recorded before the build.** Before invoking the build, record the digests of A1, A2,
  the manifest A14, the entitlements allowlist A15, and the tool-source identity A7 in the run
  ledger. The manifest and its digest are therefore fixed **before** the build exists, so a
  post-build manifest rewrite cannot launder a clobbered artifact.
- **C7a post-build verification (all must hold, else fail closed):**

  | Condition | Failure code |
  |---|---|
  | `sha256(A1)`, `sha256(A2)`, `sha256(A14)` and `sha256(A15)` are each **unchanged** from their pre-build anchors | `FROZEN_EVIDENCE_MUTATED_BY_BUILD` |
  | `sha256(scratch entitlements) == manifest[A2]` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
  | `sha256(scratch discovery) == manifest[A1]` | `RENDER_INPUT_NOT_FROZEN` |
  | `git status --porcelain` over the tracked evidence paths is empty | `EVIDENCE_NOT_RETAINED` |

- **After signing:** assert `parsed(A3) == parsed(A2)`, assert the bundle's `app_digest` is the one
  bound into the package, and assert A3's entitlement-inventory digest equals the recorded
  expectations under OD-1/OD-4.

This is a verification and procedure step. It changes no entitlement policy, adds no code at Tier 0,
and lowers nothing. Where the owner prefers machine enforcement of the copy-and-verify sequence, that
is the Tier-1 `STAGE_B_FROZEN_DISCOVERY` passthrough in §7.

### 5.7b Baseline-relative anti-widening anchor (normative under OD-1(a))

Under the recommended **OD-1(a)** reading, `c6e5d058…` is the digest of the **codesign extraction of
the signed bundle's embedded entitlements**, it is reproducible from the still-present bundle, and
Step D clause 1 is therefore a **satisfiable** predicate. A satisfiable anti-widening predicate must
not be discarded merely because a new generation is being created.

**Therefore, under OD-1(a), generation B MUST carry a baseline-relative pass condition:**

> **B1.** `sha256(A3) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
> Failure ⇒ `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`; the generation is not a pre-live candidate.

This is **stronger** than generation-local byte reproducibility, because it detects
**baseline-relative read-path widening** (for example the 4-entry form becoming the 8-entry form),
which generation-local reproducibility cannot detect: a new generation could be perfectly
reproducible from its own frozen inputs while granting strictly broader read scope.

`OD-1(a)` is the reading the repository evidence supports (the plan's own revisions 2–3 named the
extraction file path, and no `plistlib` output can ever produce that digest). On that reading the
correct action is to **keep** the baseline check, not to supersede it. Superseding it is necessary
only under `OD-1(b)`, and then only as an explicit owner-authorized change.

Consequence for **V2**: under OD-1(a), V2 is not the mechanism that preserves the baseline — **B1
is**. V2 remains as the disclosure guard for the `OD-1(b)` path, where the baseline genuinely cannot
be satisfied. Either way, the superseded-baseline record must live in a **load-bearing** artifact,
not in the `generation.json` that §5.5 declares non-load-bearing; A16 is added for that purpose.

### 5.7c What explicitly does NOT happen

**Tier 0 honesty (corrected).** Two Tier-0 claims in the previous revision were over-stated and are
corrected here:

- **`BASELINE_INPUT_EXISTS` is *not* enforceable by the unchanged tools alone.** Neither
  `stage-b-discover-host.py:126` (`out.write_text(...)`) nor `stage-b-render-entitlements.py:26`
  (`write_bytes(...)`) opens with `O_EXCL`; both truncate. Shell `set -C`/noclobber blocks only
  shell redirection, so it does **not** stop the child Python process's own write (measured). The
  no-overwrite property at Tier 0 is therefore a **procedure** (discovery output path chosen to be
  new, and its digest re-verified at C3), plus the C7a post-write verification. **Machine-enforced**
  no-overwrite requires the Tier-1 `O_EXCL` change. Tier 0 must not be described as
  "no overwrite is impossible".
- **Tier 0 does not require new code, but it is not "no new artifacts."** It requires the A1–A15
  evidence set, the recorded discovery argv (§5.7 above and A5), and the C7a verification step.

### 5.8 What explicitly does NOT happen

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
measurement; V2 strictly adds a retained check. **V1 and V2 are target-safety-validator /
package-binding checks, not changes to the v3 ordered-walk predicates (`C1`–`C16`) or to
`C13`/`C15`/`C12`, precedence, or the terminal sweep.** That distinction is stated explicitly here
because it is load-bearing for authorization (see §10 OD-3): if it were read the other way, V1/V2
would fall inside OD-3's "does not authorize" list and the design's own required strengthenings
would be unauthorized.

**V1 has no host surface today (certified blocker).** `scripts/verify-stage-b-sandbox.py:438–454`
is a hard `NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub, `derive_stage_b_v3_verdict`
has no production caller, and the verifier CLI has no app/bundle argument (`:531–539`). V1
therefore **requires implementation work** before it can be a fail-closed gate. This is disclosed
as an explicit Tier-1 item (§7) and added to the residual-risk table (§9 R9) — it is **not**
counted as already-available, and generation B must not be described as V1-protected until V1 has
a host surface. Until then, generation B's entitlement evidence is protected by C7a, C9 and the
allowlist (§5.6–§5.7) only.

**One owner decision remains security-relevant** (§10 OD-1): which artifact Step D's
byte-invariance names. If the decision permits a caller-supplied inventory path, or permits the
renderer output to be the C07 evidence, then `C07` degrades to a producer-authored boolean and the
Stage-B security claim stops being independently derived. That is a security-predicate weakening,
not a labeling change.

**Scope correction to §6's own claim (honesty).** §6 previously said V1 "removes the
producer-authored-boolean path (D-2)". Precisely: V1 removes that path **for C07's entitlement
evidence**. It does **not** reach `C13`'s producer-authored `receipt["entitlements"]` block, which
is outside V1's scope. The narrower claim is the correct one.

---

## 7. Minimality — tiers

| Tier | Change set | New code | New substantive SHA | Authority change |
|---|---|---|---|---|
| **Tier 0** | Retain discovery bytes in a tracked generation dir; re-render from them with the **unchanged** CLI; manifest; existence/resolution preflight; provenance + generation records; **C7a pre-sign byte binding**; A1–A15 artifacts | **none** | **no** | owner ruling only |
| **Tier 1** | Machine enforcement: `O_EXCL` writes in the discovery/renderer scripts (makes `BASELINE_INPUT_EXISTS` real), a frozen-discovery passthrough in `stage-b-build-app.sh` (making the §5.7 scratch-copy procedure machine-enforced), **`ENTITLEMENT_ALLOWLIST_VIOLATION` logic** (§5.6 currently has no implementation and is assigned to no tier at Tier 0), and **V1's host surface** (an app/bundle argument on the verifier CLI + a production caller for the v3 walk) | small-to-moderate, in `scripts/` and `src/gate0/**` | **yes** — must land *before* the substantive freeze and be re-certified | owner ruling for the V1/V2 scope (OD-8); otherwise none |
| **Tier 2** | Authority amendment re-anchoring Step D clause 1 for generation B (and, only under OD-1 option (b), a narrow C² revision) | none | no | **owner decision** |

**Tier 0 is sufficient to make generation B's *render* and *render-input* byte-reproducible, and —
with C7a — to bind the signed bytes to that render.** Tier 0 is **not** sufficient to make
`BASELINE_INPUT_EXISTS` machine-enforced, and it is **not** sufficient for V1. A generation built at
Tier 0 must therefore be described as byte-reproducible **with a procedural no-overwrite discipline
and a pre-sign byte binding**, and must state that its entitlement evidence is not yet
verifier-derived (V1 unimplemented). Tier 1 is required if the owner wants those two properties
machine-enforced; it costs a new substantive candidate SHA and a full re-certification, so it must
land before the freeze if it lands at all.

**Scope boundary for this turn:** Tier 0/1 are runtime/source work and are **out of scope** here.
This document designs them; it does not perform them.

---

## 8. Failure modes — how each step fails closed

Every condition below is bound to a step in §5.2 or an artifact in §5.3; none exists as an
unattached declaration.

| Condition | Bound step | Effect |
|---|---|---|
| `GENERATION_IDENTITY_ALREADY_EXISTS` | C1 | stop; a new attempt requires a new identity |
| `BASELINE_INPUT_EXISTS` | C2 | stop; **procedural at Tier 0** (see §5.7), machine-enforced at Tier 1 |
| `MANIFEST_INCOMPLETE` | C2, C4 | stop; an input or artifact is unrecorded |
| `CAPTURE_DIGEST_MISMATCH` | C3 | stop; generation not created |
| `OUTPUT_ROOT_SOURCE_CONFLICT` | C5 | stop; the effective output root is ambiguous |
| `RENDER_INPUT_NOT_FROZEN` | C6 | stop; no render from unfrozen input |
| `RENDER_DIGEST_MISMATCH` | C7 | stop; capture and render disagree |
| `SIGNING_ENTITLEMENTS_NOT_FROZEN` | C7a | **stop**; the scratch entitlements to be signed differ from the frozen A2 |
| `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | C7a | **stop**; A1/A2/A14/A15 changed during the build — the original overwrite defect, caught |
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | C7a / **B1** (§5.7b) | **security failure under OD-1(a)**; the signed bundle's extracted inventory no longer equals `c6e5d058…` |
| `PROVENANCE_INCOMPLETE` | C8 | stop; environment provenance is incomplete |
| `ENTITLEMENT_POLICY_INVARIANT_VIOLATION` | C9 | **security failure**; stop |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` | C9 | **security failure**; an entitlement key outside §5.6 was present (denylist and allowlist both) |
| `SIGNING_IDENTITY_DRIFT` | C9, A9 | stop; leaf CN / team / bundle id / designated-requirement form differ from A9 |
| `PINNED_ENTITLEMENT_ROOT_ABSENT` | C9a | stop **before** live; never record the resulting denial as probe evidence |
| `TARGET_SAFETY_STATE_NOT_VALIDATED` | C9b | stop per plan Step J; do not weaken C15 |
| `RENDER_NOT_BYTE_REPRODUCIBLE` | C10 | stop; generation B is not reproducible |
| `REPRODUCIBILITY_PROOF_VACUOUS` | C10 | stop; an effective-field perturbation failed to diverge, or an unread-field perturbation did diverge (§5.4 step 6) |
| `GENERATION_IDENTITY_COLLISION` / `GENERATION_NAMESPACE_REUSE` | C11 | stop; new attempt requires a new identity |
| `EVIDENCE_NOT_RETAINED` | C12 | stop; an evidence digest cites scratch state |
| `EVIDENCE_PACKAGE_IS_THE_CANDIDATE`, `EVIDENCE_PACKAGE_PARENT_MISMATCH`, `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION` | C12 | stop; the package-binding invariants fail |
| `C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH` | V1 | **declared but not step-bound and not fireable at Tier 0** — see §6 and §9 R9. Listed here for completeness; it becomes a real gate only once V1 has a host surface (Tier 1) |
| `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` | **V2** — declared but not step-bound; applies only on the OD-1(b) path, where **B1** is replaced by this guard and its record must live in the load-bearing A16 | stop; the historical value was silently dropped |

---

## 9. Residual risks no guard in this design can close

| # | Risk | Why it cannot be closed here |
|---|---|---|
| R1 | Self-attested producer data is not cryptographically attested (spec §42) | Accepted and disclosed; closing it alters the entitlement inventory C13 reads → a §42 reconsideration trigger and a new owner architecture decision |
| R2 | No offline re-measurement of OS observations; `checks[].status`, `host_state_binding` and the validity window remain producer-authored | Spec-level (§11.5); closing it needs live verification-time re-measurement or attestation |
| R3 | The deterministic re-render proof is single-host; independent host/operator replay is not performed | An owner resourcing decision |
| R4 | `/opt/homebrew/opt/**` unversioned symlink roots can silently resolve a different library with no digest change | Closing needs forbidding unversioned roots outright or capturing the runtime `dlopen` closure |
| R5 | Two historical entitlement **shapes** coexist in tracked prose (4 read-only entries vs 8), a reconstruction trap for any future reader | Documentation defect; mitigated by making the effective input projection an explicit artifact (A5) |
| R6 | `models/` and `output/` are `.gitignore`d, so model/synthetic identity can never be durable evidence | Requires an owner un-ignore decision under an explicit policy |
| R7 | `codesign`/`swift build` internal network behaviour is `NOT_OBSERVED` | Observing it requires network monitoring, outside this turn's prohibition |
| R8 | The B1 baseline-rot family (a fixed baseline recorded over non-frozen host state) recurs wherever a baseline is frozen over mutable host state | Separate defect class; mitigated, not closed, by capturing provenance |
| **R9** | **V1 has no host surface.** `verify-stage-b-sandbox.py:438–454` is a `NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub, `derive_stage_b_v3_verdict` has no production caller, and the verifier CLI has no app/bundle argument (`:531–539`) | Implementation work (Tier 1). Until it lands, a generation-B package **cannot** be described as V1-protected, and its entitlement evidence rests on C7a + C9 + the §5.6 allowlist |
| **R10** | **The measured bundle has no durable home.** A13 is a digest only, and §5.3 keeps `.stage-b-build/` as scratch, so the artifact V1 would measure is not itself retained — which conflicts with the §5.1 rule unless the signed bundle is captured as a tracked artifact | Requires an explicit owner decision on whether to retain the signed bundle (or a governed copy of its signed entitlements + signature) as tracked evidence |
| **R11** | `C13`'s producer-authored `receipt["entitlements"]` block is outside V1's scope, so V1's guarantee is C07-specific | Structural; closing it needs a C13 evidence-basis change, i.e. a spec-level decision, not a design option |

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
  record; and B carries its own run-config, v3-bound target-safety artifact and `VALIDATED`
  derivation, app digest, source identity, and single evidence-package commit whose direct parent is
  B's frozen substantive candidate.
  **Additionally, and decisively:** under the recommended **OD-1(a)**, generation B carries the
  **baseline-relative pass condition B1** (§5.7b) — `sha256(A3) == c6e5d058…` — so the historical
  baseline remains a **satisfied anti-widening predicate in generation B**, not merely a preserved
  record. Only under **OD-1(b)** is the baseline superseded as a pass condition, by explicit owner
  authorization, recorded in the load-bearing A16 with the V2 guard.
- **M1 (recommended, narrowest):** an **owner ruling** superseding Step D clause 1 for generation B;
  the frozen plan stays byte-identical at `f6b89017…`. Precedent: Owner Ruling B / D4 ("the frozen
  historical implementation plan is not rewritten").
- **M2:** issue plan **revision 10** with the same replacement, preserving revision 9 in Git history.
- **Does not authorize:** the live v3 signed probe (still needs the separate Step-P authorization
  naming the certified candidate, app digest, entitlement digest, source-identity digest, run-config
  digest, target-safety artifact, target literal and live scope); any entitlement or signing
  widening; normalization of the render inputs; reuse of generation A's artifacts as *unmodified
  inputs to a build that writes them* (see §5.7); any change to the **v3 ordered-walk predicates
  (`C1`–`C16`), `C13`/`C15`/`C12`, precedence, the terminal sweep**, or shared contracts; Gate
  promotion; protected/archive media; provider/cloud/model/dependency activity.
  **Note on B1:** because B1 *retains* the historical baseline as a pass condition under OD-1(a),
  authorizing generation B does **not** relax Step D clause 1 — it applies it. That is the
  security-preferring outcome and the reason OD-1(a) is recommended.
- **Scope clarification (load-bearing — added after certification generation 1).** The phrase
  "v3 predicates" above is to be read as the **v3 ordered-walk predicate set and its derived
  verdict**, and **not** as the target-safety-validator's configuration-binding checks. The design's
  V1/V2 strengthenings (§6) act on the **target-safety-validator / evidence-package binding layer**
  (`scripts/target-safety-validate.py`, `macos_stage_b_target_safety.py`), which is a distinct
  surface from the v3 walk. Under this reading OD-3's exclusion does **not** reach V1/V2, and no
  separate authorization is needed for them. If the owner reads "v3 predicates" more broadly, then
  V1/V2 require the separate grant in **OD-8**.

### OD-8 — Authorize (or decline) the V1/V2 strengthening scope

- **Type:** Yes/No. **Recommend: YES**, and it becomes **necessary** only if the owner reads OD-3's
  "v3 predicates" exclusion as covering the target-safety-validator layer.
- **Question:** do you authorize the two design-declared strengthenings — **V1** (a verifier-
  executed `codesign -d --entitlements :-` on the bundle whose `app_digest` the receipt binds, with
  `C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH` failure codes) and **V2**
  (`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`) — as additions to the **target-safety-validator /
  evidence-package binding** layer, explicitly **not** as changes to the v3 ordered walk,
  `C13`/`C15`/`C12`, precedence, or the terminal sweep?
- **Authorizes:** implementation of V1/V2 at that layer; the removal of the caller-supplied
  `--entitlement-inventory` input as a grant-capable input; the corresponding RED tests.
- **Does not authorize:** any change to the v3 walk or its predicate order; any C² spec change; any
  entitlement/signing widening; any live probe.
- **Cost disclosure:** V1 has **no host surface today** (§6, §9 R9). Granting OD-8 authorizes that
  implementation work; it does not make V1 available for generation B unless that work lands before
  the freeze.
- **Framing correction (added after certification generation 2).** OD-8 is **not** merely
  conditional. §7's Tier-1 V1 work requires a **production caller for the v3 walk**
  (`derive_stage_b_v3_verdict` is currently test-only), and OD-8's own "does not authorize any change
  to the v3 walk" clause might be read to exclude exactly that. **OD-8 is therefore a required
  decision, not merely a protective one**, and it must explicitly state that wiring V1's host
  surface — including a production caller — is inside its grant while the walk's predicate set,
  order, precedence and terminal sweep remain outside it.

### OD-9 — Is the signed bundle retained as tracked evidence?

- **Type:** Yes/No. **Recommend: YES (a governed, minimal form).**
- **Question:** may generation B retain the signed bundle — or, minimally, its signed entitlements
  plus the signature/designated-requirement record — as a **tracked** artifact, so that the artifact
  V1 measures has a durable home?
- **Why it is required:** §5.1's own rule forbids citing an artifact whose only home is untracked
  scratch, yet the measured bundle currently lives only in `.stage-b-build/`, and A13 records only
  its digest (certified finding, §9 R10). Without this decision, V1 cannot be made durable even
  after it is implemented.
- **Note:** the bundle contains a compiled binary (~280 KB) produced by this repository, not
  third-party content or media. Retaining it raises no AGENTS.md §9 (credentials/weights/media)
  concern, but it is a new tracked binary and therefore an explicit owner choice.
- **Does not authorize:** committing any third-party binary, model weight, media file, credential or
  key.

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
- `codesign`/`swift build` internal network behaviour (R7).
- A machine identifier (deliberately unread — hostname prohibition).
- Whether the signed bundle can be given a durable tracked home (OD-9, R10).
- Whether V1 is authorizable at the target-safety-validator layer without a broader predicate
  reading (OD-8).

**Closed by certification generation 1:** independent reproduction of this design's measured claims.
All three certifiers independently re-measured the decisive `codesign`/renderer identity pair
(`c6e5d058…` vs `3a2c93d0…`), the parsed-equality/raw-inequality relation, the determinism claim,
the script-identity claim, the retention claim, and the staged-package inadmissibility claim, and all
reproduced them. One certifier additionally proved **structurally** that no `plistlib` output can
ever equal `c6e5d058…`, because the codesign serialization uses a single-line header with an
`https://` DOCTYPE while `plistlib` emits a multi-line `http://` header — this is stronger than the
empirical argument and is now part of the finding.

---

## 12. Certification wave

Per `SUBAGENT_LANE_PROTOCOL.md` §10.3, three independent `high` certification lanes review the
frozen post-synthesis state from one SHA. They review the integrated design, not each other's work.

**Generation 1** (frozen SHA `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6`) returned
`CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED`. The union of justified blockers is
resolved in this revision; see §14. Memos are durably integrated under
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/`.

**Generation 2** re-certifies from the new frozen SHA. Per the protocol's bounded-convergence rule
(§10.4, two remediation generations maximum), generation 2 is the final certification generation
unless the owner explicitly authorizes more.

---

## 13. Evidence-integrity corrections

Corrections found by independent certification, recorded here rather than silently applied:

| # | Prior claim | Correction | Source |
|---|---|---|---|
| E-1 | Full-tool render produces **9** read-only entries | **8**. `roots.model` is `null` and the renderer filters falsy roots (`stage-b-render-entitlements.py:18`) | C2 claim 6 |
| E-2 | `host-discovery.json` contains the bundle id and `hosts_digest` | Neither is in that file. The bundle identifier is a build-script constant; `hosts_digest` lives in the target-safety artifact's `host_state_binding`. The conclusion is unaffected | C2 claim 5 |
| E-3 | v2 receipt `:75` records the entitlement digest | `:75` is the **path** row; `:117` records the digest | C2 claim 3 |
| E-4 | "plan `:40` unchanged at every revision" | The **value** is unchanged; the **row** drifts `:35`→`:40` across revisions | C2 claim 10 |
| E-5 | — | **Under-claim supplied:** plan **revisions 2–3** explicitly qualified the baseline row with `(.stage-b-build/StageBSandboxRunner.entitlements)`. That is tracked corroboration for the OD-1(a) reading and was previously omitted from §2.4. (Revision 1, `1dab3402`, has **no** baseline entitlement row at all; an earlier draft of this row said "revisions 1–3" and was itself wrong.) | C2 claim 10; **corrected by R1 NC-2** |
| E-6 | Baseline commit cited as `9a76dcd443156fa663c80b4b412ac8f4fea02da1` | **WITHDRAWN — the original citation was correct.** An earlier revision of this table claimed the trailing characters "do not resolve". That claim was false: `git cat-file -t 9a76dcd443156fa663c80b4b412ac8f4fea02da1` returns `commit`. The SHA is used as written throughout. | **self-corrected by R1 NC-2** |
| E-7 | Ledger asserted "Every path referenced by the design exists — PASS (15/15)" | **False at the time it was written:** the cited `lanes/` memos were not in the frozen tree. The memos are now integrated and the check is re-run in the re-certification | C1 B-1, C3 B4 |
| E-8 | "No claim here is a PASS" / formal-vocabulary use | `COMPLETED`, `HISTORICAL_FAILURE` and `NOT_PROMOTED` were unused in the prior revision; they are used explicitly from §14 onward. No `PASS` misuse was found | C1 check 9 |
| E-9 | "v3 falsifier + verdict slice `55 passed`" | Untracked at the time; the `1028 passed, 2 deselected` figure is corroborated by the v3 ledger (`:59`, `:83`). Both are now reproduced in the certification record | C1 finding 5 |
| E-10 | Frozen `COORDINATOR_STATE.md` bullet said "Tasks 1–19 are DONE" | Conflicts with the v3 ledger's task table (`:596–622`), which shows Task 15 `PARTIAL` and Task 18 `PLANNED`. The narrative and commit history supersede the table, and the table is not rewritten; the design's characterisation is corrected to "Tasks 1–19 implemented, with the ledger table's per-task states as recorded" | C1 finding 6 |
| E-11 | "9 stale clauses reconciled" | Overstated. Only the clauses carrying a currently-false **current-state** assertion were annotated (5 bullets) plus the added current-frontier bullet; the remaining items were recorded as findings rather than edited | C1 finding 2 |
| E-12 | `kind: a-note` on S8's `both`→`three` wording | The frozen `COORDINATOR_STATE.md` still reads "both" while enumerating three blockers. Annotated in this revision rather than rewritten | C1 finding 2 |

---

## 14. Certification-generation-1 remediation record

| Blocker | Raised by | Resolution |
|---|---|---|
| B-1/B4 — cited lane memos absent from the frozen tree; ledger's "paths exist 15/15" false | C1, C3 | **FIXED** — all nine memos (six discovery + three certification) are now integrated into the controller branch under the run's `lanes/` directory; E-7 records the prior false check |
| B-2 — V1/V2 declared required but granted by no owner decision, and arguably excluded by OD-3 | C1 | **FIXED** — §6 now states the layer distinction explicitly; OD-3 gains a scope clarification; **OD-8** is added as the explicit grant-or-decline decision |
| B1 (C3) — declared strengthenings/guards existed only as §8 failure codes, unbound to any step or artifact | C3 | **FIXED** — §5.2 now carries C7a/C9a/C9b and explicit codes; §8 is fully bound step-by-step; §5.6 defines the allowlist; §5.7 defines the binding |
| B2 (C3) — V1 has no host surface; the measured bundle has no durable home, violating §5.1 | C3 | **FIXED as disclosure + decision** — §6 discloses the missing host surface; §9 R9/R10 record both; **OD-9** is added; generation-B wording is corrected to not claim V1 protection |
| B3 (C3) — C9's allowlist undefined and the generation-B discovery argv unspecified, so read-scope widening is undetectable | C3 | **FIXED** — §5.6 defines the permitted/forbidden key sets with allowlist (not denylist) closure; A5 now records the exact discovery/rendering argv and the output-root source |
| B5 (C3) — Tier 0's `BASELINE_INPUT_EXISTS` is unenforceable by the unchanged tools | C3 | **FIXED** — §5.7 states the measured limitation (no `O_EXCL`; `set -C` does not stop a child process's own write), re-scopes the property as procedural at Tier 0 and machine-enforced only at Tier 1, and corrects §7 |
| G-1 (C2, highest) — §5 never bound the **signed** entitlement bytes to the frozen render, while `stage-b-build-app.sh:11–12` re-renders into the signed path immediately before `codesign` | C2 | **FIXED** — new normative **C7a pre-sign byte binding** (`SIGNING_ENTITLEMENTS_NOT_FROZEN`) in §5.2/§5.7, with the post-run/post-write verification and the A2↔A3 parsed-equality relation made explicit; §7's Tier-0 sufficiency claim corrected |
| G-2 (C2) — two-way §5.2↔§8 mismatch; absent roots render as if present with no diagnostic | C2 | **FIXED** — C9a + `PINNED_ENTITLEMENT_ROOT_ABSENT`; all §8 rows bound to steps; `MANIFEST_INCOMPLETE`, `PROVENANCE_INCOMPLETE`, `GENERATION_IDENTITY_ALREADY_EXISTS`, `EVIDENCE_PACKAGE_*`, `TARGET_SAFETY_STATE_NOT_VALIDATED` all bound |
| G-3 (C2) — `set -C`/`O_EXCL` ineffective | C2, C3 | **FIXED** — see B5 row above |
| G-4 (C2) — the negative control was unspecified and would misfire on an unread-field perturbation | C2 | **FIXED** — §5.4 step 6 now specifies four effective-field perturbations that **must** diverge and four unread-field perturbations that **must not** |
| G-5 (C2) — §5.4 step 5 is structurally incapable of failing | C2 | **FIXED** — re-labelled as a confirmation with its actual (narrow) value stated |
| G-6 (C2) — a differing CLI `--output-root` is silently accepted | C2 | **FIXED** — bound to C5 `OUTPUT_ROOT_SOURCE_CONFLICT` and recorded in A5 |
| G-7 (C2) — no predicate pins the re-render interpreter / `plistlib` version | C2 | **FIXED** — A6/A7 record interpreter identity and tool-source blobs; the re-render is bound to the frozen `tool-source-identity.json` |
| G-8 (C2) — C12's "frozen substantive candidate" undefined under Tier 0 | C2 | **FIXED** — §5.7 Tier-0 honesty note; C12 is defined as the new generation's own substantive freeze |
| Citation imprecision, "9 entries", `hosts_digest` attribution, `:75` vs `:117`, plan line drift, plan rev 1–3 under-claim | C2 | **FIXED** — §13 E-1…E-6 |
| "9 stale clauses reconciled" overstated; S8/S9 not annotated | C1 | **FIXED** — §13 E-11/E-12; `COORDINATOR_STATE.md` annotated for S8 and the current-head/diagnostic-pointer items |
| Design author reconciled the global state surface it also authors (process concern) | C1 check 8(d) | **RECORDED, NOT SELF-CLEARED** — `STATE_MAINTENANCE_PROTOCOL.md` reserves global current-state updates for an independent reconciliation agent. The reconciliation in this turn is confined to *annotating* stale Gate-0 controller text with no deletions, and the design's `READY_FOR_OWNER_APPROVAL` status is stated as a **claim requiring independent approval**, not as an attested state. An independent reconciliation pass remains recommended and is captured as a residual process item |
| `01_CURRENT_STATE_AND_HANDOFF.md` has no Stage-B/C² content | E §8.2 | **PARKED** — explicitly out of this turn's authorized write scope |

---

## 15. Standing

**Design status:** `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_READY_FOR_OWNER_APPROVAL`

**Formal-state vocabulary used in this document:**

| Term | Where it applies |
|---|---|
| `HISTORICAL_FAILURE` | Generation A: the 2026-09-15 pre-live generation, terminal at `GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`, preserved as failed and never rewritten |
| `COMPLETED` | Tasks 1–19 of the v3 plan (implemented and durably evidenced per the v3 ledger), and the six discovery + three certification lanes of this run |
| `NOT_EXECUTED` | The live v3 Stage-B signed probe; the `--run-signed-app` nodes (2 deselected); generation A's Step-M commit; generation B in its entirety |
| `NOT_OBSERVED` | Every item in §11 |
| `BLOCKED` | Generation A's Step D under the owner's literal byte-invariance ruling as the ledger scoped it; the historical render-input reconstruction |
| `NOT_PROMOTED` | Gate-0 status: no promotion, no Stage-B `PASS`, no `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, Stage B `NEEDS_WORK`, `C12 = NOT_OBSERVED` |

**No `PASS` is claimed anywhere in this document.** The only `PASS` strings are quotations of the
workspace verifier's secret-scan line and the negative statement "No claim here is a PASS".

This document stops at design approval. It does not create an implementation plan, does not
authorize implementation, does not execute the live probe, and does not promote Gate 0. The
preferred shape in §4 is the **tested outcome** of this analysis, not a predetermined verdict: it
survived six independent discovery lanes, one adversarial review, and two certification generations
whose blockers were resolved without relaxing any security predicate.
