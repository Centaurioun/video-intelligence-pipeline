# Gate-0 Stage-B C² v3 — Reproducibility-Recovery Design

**Document role:** candidate recovery design (DESIGN ONLY — not an implementation plan, not an
implementation authorization, not a promotion, not a certification).
**Design runs:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery` (design origin, both
remediation generations); `run-20260920-gate0-reproducibility-recovery-final-certification` (final
certification of the previous revision); `run-20260920-gate0-reproducibility-recovery-design-remediation`
(**this** remediation).
**Discovery-wave frozen base SHA:** `425d4b100d83ff42bac66817c7dc30ea0bbda78c`
**Frozen wave base of this remediation:** `9c3fea78c3356829a4ac0459b656066c059346e6`

**Certification-provenance chain (chronological, truthful — authoritative detail in §12 and §14).**

| Stage | Frozen SHA | Outcome |
|---|---|---|
| Certification generation 1 | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED` (3 lanes) |
| Remediation generation 1 | `44c33c4b52e851e2afdbc720aaeccb1170096193` | closed generation 1's union of blockers; content changed |
| Certification generation 2 | `44c33c4b52e851e2afdbc720aaeccb1170096193` | **`NOT_CERTIFIED` ×3** (blockers R1/R2/R3) — the design did **not** pass |
| Remediation generation 2 | `7be6105dd7d89627006805ae371f3178f49a95ec` | closed generation 2's union of blockers; **never independently certified** |
| Final certification (2026-09-20) | `7be6105dd7d89627006805ae371f3178f49a95ec` | **`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`** — FC1/FC2/FC3 `NOT_CERTIFIED`, FC4 `STATE_RECONCILIATION_NOT_ATTESTED`, parent independent check `FAIL`; material blockers **MB-1…MB-7**, non-blocking comments **NB-1…NB-15** |
| Remediation generation 3 (**this revision**) | base `9c3fea78c3356829a4ac0459b656066c059346e6` | **in remediation; `NOT_CERTIFIED`; not submitted to any certifier** |

**This revision is a remediation, not a certification. It has not been independently certified, and
no certifier has read any of the material it adds.** An independent certification pass is required
before this revision may be treated as certified or as an attested state.

**Integrity anchor (non-circular; one authoritative owner).** A document cannot record a hash of its
own bytes, and a commit cannot record its own SHA. This revision therefore does **not** assert its own
digest. Its authoritative anchor is owned by
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md`, which
records this file's **git blob**, the **sha256 of its bytes** and its line count, and by this run's
closeout record, which records the **exact remediation commit SHA** that introduced them. The
predecessor revision's anchor is owned the same way, in
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md`.
**No surface may assert an integrity anchor that its own named location does not actually contain**
(see MB-1 in §14.3).

**Lane evidence:** discovery + certification generation 1 + generation 2 memos are integrated under
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/`; final-certification
memos under `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/`;
this remediation's memos under
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/`.
**Controller branch:** `controller/gate0/portfolio-v1`
**Owner:** Gate-0 coordinator (`deepseek-flash`, reasoning `high`)
**Status:** `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_REMEDIATION_READY_FOR_RECERTIFICATION` —
**`NOT_CERTIFIED`**; stops at design approval, and an independent certification pass is required first.

> **Revision note (remediation generation 3 — final-certification remediation).** The 2026-09-20
> independent final certification of revision `7be6105d…` returned
> `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`. Its seven material blockers (MB-1…MB-7) and
> fifteen non-blocking comments (NB-1…NB-15) are dispositioned one by one in §14.3, and the evidence
> corrections they produced are recorded in §13. The prior revision notes are retained verbatim in
> §14.1 (certification generation 1) and §14.2 (certification generation 2) so the diff history stays
> auditable rather than silent. **No security predicate and no frozen authority artifact was relaxed
> to close any blocker, and nothing in this revision has been independently certified.**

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
| Frozen SHA of this remediation's wave base | `9c3fea78c3356829a4ac0459b656066c059346e6` | `git rev-parse controller/gate0/portfolio-v1` at this turn's start. **The introducing commit SHA of this revision is recorded in the remediation closeout, not here — a commit cannot name itself** |
| Certification-provenance chain | generation-1 `958fc4f6…`; gen-1 remediation / generation-2 freeze `44c33c4b…`; gen-2 remediation / final-certification subject `7be6105d…` | see the header table and §12; each SHA was independently reported by the run that froze it |
| `origin/controller/gate0/portfolio-v1` | `425d4b10…` at the discovery-wave start; advanced by the authorized pushes of the 2026-09-19 and 2026-09-20 runs | `git rev-parse` |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; **not modified by any remediation turn** | `git fetch --prune origin`; local `main` equal |
| Governing C² spec | revision 6, semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7`; file blob at HEAD `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `parent-verification.md` §1 |
| v3 implementation plan | revision 9, blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`; owner-authorized for pre-live Tasks 1–20 | **v3 ledger `:339–341`** (the authorization record). *Correction (NB-11): an earlier revision also cited "plan `:11`"; plan `:11` is the **Spec** line, not the authorization record.* |
| Shared contracts | `CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED` maintained | spec §43 |
| Gate-0 maturity | `M3_SYNTHETIC_READY` | `COORDINATOR_STATE.md` maturity bullet — cited by **content, not by line number** (line numbers in that file drift as annotations are appended: the value was at `:13` at the `425d4b10` freeze and `:22` at `7be6105d`) |
| Stage-B disposition | `NEEDS_WORK` | spec §51 `:1781`; v3 ledger `:945` |
| `C12` | `NOT_OBSERVED` | spec §51; v3 ledger `:944` |
| Stage-B `CERTIFIED_CANDIDATE_SHA` | does not exist | spec §51 `:1779` |
| Gate promotion | none | spec §51 `:1783` |
| `LIVE_V3_PROBE` | `NOT_EXECUTED` | v3 ledger `:944`; corroborated `NOT_OBSERVED` by absence of any v3 run artifact |
| Controller test surface | `1028 passed, 2 deselected, 0 failed`; v3 falsifier+verdict slice `55 passed` | coordinator measurement, canonical controller worktree. **Environment dependency disclosed (NB-1):** the `1028/2/0` figure is reproducible **only** where the untracked and not-gitignored `.stage-b-build/stage-b-v2-run-config.json` is present. From the tracked tree alone the suite collects the same 1030 nodes and yields **`1026 passed, 2 failed, 2 deselected`** — the two failures are `FileNotFoundError` on that path (`tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:40`). The figure is therefore a canonical-worktree measurement, not a tracked-tree invariant, and it is exactly the untracked-scratch reliance §5.1 forbids. The v3 falsifier+verdict slice `55 passed` is environment-independent and reproduces from the tracked tree |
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
| 2 | Step D required literal BYTE invariance | CONFIRMED | **owner ruling v3 ledger `:237–245`** (the ruling itself); plan `:71`, `:1908` (the byte-identity requirement). *Correction (NB-11): an earlier revision also cited "spec §28 `:1147–1154`" for this proposition. §28 states a **mode / unchanged-renderer invariance** property ("a byte-identical rendered entitlement policy, produced by the unchanged renderer, which takes no mode input", `:1153`) and does not name `c6e5d058…`; the literal non-substitutability of the recorded baseline is the **owner ruling**, not §28* |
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
write root** — and the signing identity and tool digests
are written into `host-discovery.json` but **never read by `render()`**. **Correction (NB-2):** an
earlier revision also listed the **bundle id** and **`hosts_digest`** here. Neither is in that file
(§13 E-2): the bundle identifier is a build-script constant and `hosts_digest` lives in the
target-safety artifact's `host_state_binding`. The conclusion is unaffected.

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

**Corroboration for the OD-1(a) reading — corrected against the tracked text (MB-3).**
An earlier revision of this paragraph claimed that "plan revisions **1–3** explicitly qualified the
baseline row … [and] revision **9** dropped that qualifier", and read that as tracked evidence that
the baseline was understood as the *extracted inventory artifact*. **That account was wrong in three
ways and is replaced here.** The plan's own revision-history table is the highest-quality tracked
provenance available, and it records the following.

1. **The plan's baseline rows — what the revisions actually say.**
   - Revision 1 (`1dab3402b87b9eeb89daea43a04effcd42b0f7e9`) has **no** baseline entitlement row at
     all: the digest `c6e5d058…` does not occur in it.
   - Revisions 2 (`df03980d37a77c311c3923cbd352580fb04c7198`) and 3
     (`67c0cbf18540675ca0efcb42cdaf64970146d791`) carry **two** rows for the same digest:
     a **renderer-output** row labelled
     `Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`)`,
     and a separate **codesign-extraction** row labelled
     `Signed-bundle entitlement extraction sha256 (`codesign -d --entitlements :-`)`, whose value
     carries the annotation `(identical to the rendered policy)`.
   - The qualifier was dropped at revision **4** (`ea4b660b5ff2d5adbfd5937d4c856393bfe1227f`), not
     revision 9; revisions 4–9 carry neither the qualifier nor the extraction row.
2. **Why that is weaker corroboration than the earlier revision claimed, stated honestly.** The
   qualified row is labelled *rendered*; the extraction is a **separate** row; and the plan asserts
   the two are identical. The tracked text therefore records a **conflation** of the two artifacts —
   which is exactly the collision this design's D-1 identifies (the build writes both to the same
   path) — rather than an unambiguous statement that the baseline is the extraction. What the two
   rows *do* establish is that a **codesign-extraction row existed and was named** in the plan, and
   that the plan-time authors regarded the extract and the render as interchangeable. That is
   genuine but secondary corroboration, and it is stated here as secondary.
3. **The stronger primary basis is the v2-receipt provenance chain, not the plan rows.**
   `docs/gate0/macos-stage-b-c2-v2-receipt.md:54–59` records the exact command
   `/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app >
   .stage-b-build/StageBSandboxRunner.entitlements`; `:75` records `--entitlement-inventory` as that
   same path; and `:117` records
   `entitlement_inventory_digest = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
   That chain establishes the artifact identity of the recorded baseline **directly**, from a tracked
   receipt that names both the command and the digest, and it is the basis this design actually rests
   on. The plan row is corroboration; the receipt is the evidence.

4. **Structural impossibility proof.** No `plistlib`-produced file can ever equal `c6e5d058…`,
   because `codesign` emits a single-line XML header with an `https://` DOCTYPE while `plistlib`
   emits a multi-line, tab-indented header with `http://`. This upgrades the argument from
   "no reconstruction was found" to "no renderer output of any input can match this digest" — a
   strictly stronger and more durable finding. It is independent of the plan-row history.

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
| 13 | `COORDINATOR_STATE.md` stale in 9 clauses | A §6 | **ACCEPTED, corrected in place (NB-10):** only the clauses carrying a currently-false *current-state* assertion were annotated — **5 bullets** plus the added current-frontier bullet (see §13 E-11). The "9 clauses" figure in this row was never reconciled here, only in E-11; it is corrected here so a reader of §3 alone is not misled |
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
  applies the retained baseline-relative pass condition B1 (OD-1(a))
    — or, only under OD-1(b), records the owner-authorized supersession in A16
    ↓
  proves deterministic re-render (independently, with a negative control)
    ↓
  only then may become a future pre-live candidate (still awaiting separate live authorization)
```

**Generation B's Step D clause 1 disposition is reading-dependent and is shown explicitly above:**
under the recommended **OD-1(a)** clause 1 is **retained and applied** as **B1** (§5.7b); only under
**OD-1(b)** is it superseded, by a separate explicit owner authorization recorded in A16 with the
owner-visible delta and the V2 guard. Neither branch permits clause 1 to be dropped silently, and
neither branch permits generation-local byte reproducibility to stand in for B1 under OD-1(a).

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

> **No build or sign may run unless every input to the bytes it signs is already durably committed,
> and no evidence digest may cite an artifact whose only home is untracked scratch state.**

Clause 1 is the anti-laundering rule, and it is enforced where the hazard actually is — at the
build/sign step (§5.2 C9): the entitlements and discovery bytes that `codesign` signs must already be
committed in the pre-build frozen substantive candidate `S` (§5.2 C7b) before C9 runs. It is
deliberately **not** phrased as a constraint on the *render*: C6 legitimately renders A2 **before** `S`
exists, because A2 is one of the frozen inputs that `S` commits. Clause 2 is a **path-provenance**
property of the finished package and is enforced at §5.2 **C12**, not earlier, because the package
does not exist before C12. *(MB-4: the previous phrasing made the rule unsatisfiable in execution
order and its `git status` check unsatisfiable at its own step; this re-founding preserves the
substance and makes the lifecycle executable.)*

### 5.2 Capture order (fail-closed at every step)

| Step | Action | Fail-closed condition |
|---|---|---|
| C1 | Freeze the generation identity, the tool-source identities (renderer, discovery, build-app blobs) and the §5.6 entitlement allowlist | `GENERATION_IDENTITY_ALREADY_EXISTS` |
| C2 | Run discovery **once** into a **generation-scoped tracked** path, using a **frozen, recorded argv** (§5.7) | `BASELINE_INPUT_EXISTS`; `MANIFEST_INCOMPLETE` |
| C3 | Re-read the discovery and verify its recorded digest | `CAPTURE_DIGEST_MISMATCH` |
| C4 | Freeze a draft **frozen-input** `MANIFEST.sha256` over the captured inputs (finalized and committed at C7b; **not** extended after the build — see A11/A14) | `MANIFEST_INCOMPLETE` |
| C5 | Resolve and record the output root **and which source supplied it** (CLI arg vs discovery); record the effective input projection (including `roots.output`, which the renderer consumes at `stage-b-render-entitlements.py:24` when `--output-root` is omitted) and the exact argv | `OUTPUT_ROOT_SOURCE_CONFLICT` |
| C6 | Render from the **frozen** discovery bytes with the unchanged renderer, with the recorded `--output-root` | `RENDER_INPUT_NOT_FROZEN` |
| C7 | Verify the render digest against the manifest | `RENDER_DIGEST_MISMATCH` |
| C7a | **Render-side binding (pre-build, §5.7.1).** Copy A1 and A2 into an ephemeral scratch directory. Require `sha256(scratch discovery) == manifest[A1]`, `bytes(scratch entitlements) == A2`, and `sha256(scratch entitlements) == manifest[A2]`. **No build or sign may run before this holds** | `SIGNING_ENTITLEMENTS_NOT_FROZEN`; `RENDER_INPUT_NOT_FROZEN` |
| C8 | Record environment provenance, the effective run configuration, the signing identity, and the generation identity | `PROVENANCE_INCOMPLETE` |
| C7b | **Freeze the pre-build anchor commit `S` (§5.7.2).** Commit the pre-build frozen inputs and anchors — A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A14, A15, A16(pre-build), A17 — as **one commit whose parent is the pre-existing substantive head**. Re-read every anchored digest **from the commit object `S`** and verify it. Record `S`'s SHA in the run ledger and in **A12/A16's post-build portions**, which are committed in `E` — **neither A12 nor A16 may record `S`'s SHA in its `S`-committed portion** (§5.7.2). **`S` IS generation B's frozen substantive candidate** | `PREBUILD_ANCHOR_NOT_FROZEN` |
| C9 | **Build and sign from the scratch copies** (never from the tracked A1/A2); extract the bundle's entitlements with `codesign` as distinct evidence (A3); validate against the declared allowlist (§5.6) | `ENTITLEMENT_POLICY_INVARIANT_VIOLATION`; `ENTITLEMENT_ALLOWLIST_VIOLATION`; `SIGNING_IDENTITY_DRIFT` |
| C9a | Validate every pinned/discovered root exists before any render is relied upon | `PINNED_ENTITLEMENT_ROOT_ABSENT` |
| C9b | Regenerate the v3-bound target-safety artifact offline for **this** generation and derive `target_safety_state` | `TARGET_SAFETY_STATE_NOT_VALIDATED` |
| C7c | **Post-build integrity verification (§5.7.3).** For each anchored artifact X in {A1, A2, A7, A14, A15} **and A17 itself**, require `sha256(worktree X) == sha256(git cat-file -p S:<X>)`. Re-assert `sha256(scratch entitlements) == manifest[A2]` and `sha256(scratch discovery) == manifest[A1]`. Assert `parsed(A3) == parsed(A2)`. Evaluate **B1** (§5.7b) on A3 | `FROZEN_EVIDENCE_MUTATED_BY_BUILD`; `SIGNING_ENTITLEMENTS_NOT_FROZEN`; `RENDER_INPUT_NOT_FROZEN`; `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`; `BASELINE_ANCHOR_NOT_APPLIED` |
| C10 | Prove deterministic re-render (§5.4) | `RENDER_NOT_BYTE_REPRODUCIBLE`; `REPRODUCIBILITY_PROOF_VACUOUS` |
| C11 | Write the generation record | `GENERATION_IDENTITY_COLLISION`; `GENERATION_NAMESPACE_REUSE` |
| C12 | **One evidence-package commit `E`, whose direct parent is the pre-build anchor commit `S`** — i.e. the frozen substantive candidate (§5.7). Apply the package-binding invariants and the **retention path-provenance audit** (§5.7.4) before the commit is created | `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`; `EVIDENCE_PACKAGE_PARENT_MISMATCH`; `EVIDENCE_PACKAGE_IS_THE_CANDIDATE`; `EVIDENCE_NOT_RETAINED` |

**Execution order and label note.** The `C7x` labels are a sub-family of the C7 render-binding. The
table above is in **execution order**, which is not alphabetical: `C1 → C2 → C3 → C4 → C5 → C6 → C7 →
C7a → C8 → C7b → C9 → C9a → C9b → C7c → C10 → C11 → C12`. `C7a` and `C7b` are the **pre-build**
freeze; `C7c` is the **post-build** verification.

**Three `C` numbering vocabularies coexist — do not conflate them (RD-3).** This document uses three
distinct `C`-namespaces, and it disambiguates only two of them explicitly:

| Vocabulary | Where it is defined | What `C7` means there |
|---|---|---|
| **This design's capture steps** (`C1`…`C12`, `C7a`, `C7b`, `C7c`, `C9a`, `C9b`) | §5.2 of this document | the render-digest verification step |
| **The C² v3 ordered-walk predicates** (`C1`…`C16`) | spec §7 (`:229–245`), §33, §38 | "No proxy contamination or fallback route is configured or reachable" |
| **The target-safety ruleset ids** (`C01`…`C08`) | `docs/gate0/target-safety/**` (`C07_entitlement_inventory`) | the entitlement-inventory check |

§6 and §10 OD-3 disambiguate the second against the third. **The first is a purely local design
vocabulary and is not a predicate set at all.** Consequently, §10 OD-3's exclusion of "the v3
ordered-walk predicates (`C1`–`C16`)" does **not** reach this design's capture steps, and nothing in
this document's `C7a`/`C7b`/`C7c` labels is a v3 predicate.

**Binding invariant — with its Tier-0 carve-out (NB-3).** Every failure code in the §8 table is bound
to **exactly one** canonical stage above, and every step above has at least one code. The only codes
not bound to a §5.2 step are the four explicitly self-declared non-§5.2 entries —
`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` (the `B1` predicate, §5.7b),
`C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH` (V1, Tier 1) and
`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` (V2, Tier 1) — each of which says so in its own §8 row.
An earlier revision asserted the correspondence unconditionally; that claim was false while those four
entries existed, and it now carries this carve-out as a certifier checklist item.

### 5.3 Artifact set (all tracked under `docs/gate0/runs/<generation_b_run_id>/`)

**Frozen observation artifacts retain verbatim bytes; new records use canonical JSON.**

| ID | Artifact | Content |
|---|---|---|
| A1 | frozen `host-discovery.json` | the render input, byte-exact, **with its digest** |
| A2 | renderer output plist | the render, byte-exact, **on its own generation-scoped path** |
| A3 | bundle entitlement extraction | a **fresh** `codesign -d --entitlements :-` invocation on the signed bundle, **stdout only** — the XML plist; stderr is captured to a separate diagnostic path and is **not** part of A3 — byte-exact, **on a path distinct from A2**. *(NB-16: the byte stream must be specified because the digests differ materially — measured on the still-present bundle, stdout-only is 768 bytes / `c6e5d058…` (the B1 literal), stderr-merged is 994 bytes / `6bcc75cc…`, and the build script's own `-dvvv … 2>&1` file at `stage-b-build-app.sh:21` is 1861 bytes / `93dfdaa2…`. Reusing that file as A3 would fire `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` on an honest bundle. The build script is unchanged; A3 is a distinct, correctly-specified artifact.)* |
| A4 | `run-config.json` + digest | the effective run configuration bytes |
| A5 | `render-inputs.json` | the **effective input projection** actually consumed (the read-only paths, `roots.output`, and the write root), each with existence + resolution status, **plus the exact recorded discovery/rendering argv and the recorded `--output-root` with its source** |
| A6 | `environment-provenance.json` | OS build/arch, formula versions with their install-receipt timestamps, interpreter identity, recorded as **provenance, not as literals** |
| A7 | `tool-source-identity.json` | blob + file digests of renderer, discovery, build-app |
| A8 | `execution-source-identity.json` | the executed source closure |
| A9 | `signing-identity.json` | approved leaf CN, team id, bundle identifier, designated-requirement form |
| A10 | v3-bound target-safety artifact + `target_safety_state` | regenerated offline for **this** generation |
| A11 | `reproducibility-attestation.json` | the §5.4 proof record, including every non-vacuity control's input and output digest; the **C7c verification result**; and the **post-build package digest list** (`package_digests` over A3, A10, A12(final), A13 and A16) — this is where the post-build artifacts have their manifest home, since A14 is frozen pre-build (RD-2) |
| A12 | `generation.json` | generation identity, `retry_of: <generation A run_id>`, the pre-build anchor commit `S`'s SHA (**recorded only in its post-build portion, committed in `E`**), and generation A's verbatim baseline digest in a field **named for non-satisfaction**. Declared **non-load-bearing** by §5.5 |
| A13 | app digest | signed-bundle digest over sorted per-file digests (created at C9 from the signed bundle, finalized at C11) |
| A14 | `MANIFEST.sha256` | the **frozen-input manifest**: the digest of every artifact that exists at the pre-build freeze (A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A15, A16(pre-build), A17), verifiable with `shasum -c`. A14 is **immutable after C7b**: it is committed inside the pre-build anchor commit `S` (§5.2 C7b) and its own digest is recorded in A17. The post-build artifacts are **not** entries in A14 (they do not exist yet) — they are bound by A11's `package_digests` and by C12's package-binding invariants. *(RD-2: an earlier revision said "every artifact's digest", which is unsatisfiable for artifacts created after the build, and left them with no manifest home at all.)* The post-build anchor re-check (§5.2 C7c) reads A14's own bytes **from the commit object `S`**, so a post-build rewrite of A14 is detectable and cannot launder a clobbered artifact |
| A15 | `entitlement-allowlist.json` | the §5.6 permitted/forbidden key sets that C9 validates against |
| A16 | `baseline-identity.json` | **load-bearing** baseline-identity record; its content is **path-typed by the recorded `od_1_reading`** and carries **no** field whose meaning changes by branch. Under **OD-1(a)**: `od_1_reading = "a"`, `step_d_clause_1_disposition = "RETAINED_APPLIED_AS_B1"`, generation A's verbatim baseline digest, `b1_predicate`, `b1_predicate_subject`, `b1_binding_stage = "C7c"`, `b1_result`, `b1_observed_digest`, `b1_evidence_ref`. Under **OD-1(b)**: `od_1_reading = "b"`, `step_d_clause_1_disposition = "SUPERSEDED_BY_OWNER_AUTHORIZATION"`, `owner_authorization_ref`, `superseded_value`, `replacement_value`, `historical_value_retained`, and the **mandatory** `owner_visible_delta`. Both paths carry `load_bearing = true`, `a17_anchor_ref`, and the pre-build anchor commit `S`'s SHA (**recorded in the post-build portion committed in `E`** — never inside `S`). The pre-build portion is committed in `S` (§5.2 C7b); the result/delta is committed in `E` (§5.2 C12). This is deliberately **not** `generation.json`, which §5.5 declares non-load-bearing |
| A17 | `signer-input-anchors.json` | the pre-build anchors required by §5.7 — the digests of **A1, A2, A7, A14, A15**, as read from the commit object `S` — **committed in `S` before the build** (§5.2 C7b), together with the declared `baseline_predicate_binding` (the OD-1 path read and, under OD-1(b) only, the owner supersession reference). **A17 records no digest of itself** — a file cannot contain its own hash, and requiring one would be unsatisfiable. Its bytes are fixed by the commit object `S` and verified at C7c by direct comparison against `git cat-file -p S:<A17>`. A17 is a **pre-build** artifact only; the C7c verification result is recorded in A11. The C7c re-check set is exactly A17's anchor set **plus A17's own bytes read from `S`** |

**A1–A17 creation, ownership, order and consumption (NB-5 — every artifact must have a creating step,
and every load-bearing artifact at least one consumer).** Commit homes: `S` = the pre-build frozen
substantive candidate (C7b, before any build/sign); `E` = the single evidence-package commit (C12).

| ID | Creating stage | Owning step | Load-bearing | Consumed by | Commit home |
|---|---|---|---|---|---|
| A1 | capture | C2 (write), C3 (digest re-read) | yes | C6 render input; C7a scratch binding; **C7c anchor re-check**; C10 renders #1–#3; §5.4 step 6 controls | `S` |
| A2 | render | C6 | yes | C7a `bytes(scratch)==A2`; C9 signs the scratch copy; C7c; C10 renders #3–#5 | `S` |
| A3 | build/sign | C9 — fresh `codesign -d --entitlements :-`, **stdout-only** (NB-16) | yes | C9 allowlist parse; C7c `parsed(A3)==parsed(A2)` and **B1**; C11 app-package binding | `E` |
| A4 | provenance | C8 | yes | C9b/C15; C12 package binding; §5.5 | `S` |
| A5 | capture | C5 | yes | C7a argv/output-root echo; C12 package binding; §5.8 no-pinned-absent rule | `S` |
| A6 | provenance | C8 | yes | C10 interpreter/tool pin; C12 | `S` |
| A7 | identity freeze | C1 | yes | **C7c anchor re-check**; §5.4 step 2; C12 | `S` |
| A8 | identity freeze | C7b | yes | §5.5; C12 | `S` |
| A9 | provenance | C8 | yes | C9 `SIGNING_IDENTITY_DRIFT`; C12 | `S` |
| A10 | post-build (offline) | C9b | yes | C9b/C15; C12 | `E` |
| A11 | post-build proof | C10 | yes | C12; carries the C7c verification result | `E` |
| A12 | identity | C7b (open), C11 (finalize) | **no** (§5.5 declares it non-load-bearing) | C11 collision check | `S` + `E` |
| A13 | build/sign | C9 (post-sign app digest) | yes | C11; C12 package binding; OD-9/R10 | `E` |
| A14 | manifest freeze | C4 (draft), C7b (committed in `S`) | yes | C7a; C7b re-read from `S`; **C7c anchor re-check**; §5.4 step 1; C12 | `S` |
| A15 | identity/policy freeze | C1 | yes | C9 validation; C7b anchor; **C7c anchor re-check** | `S` |
| A16 | baseline-identity record | C7b (pre-build portion), C7c (result/delta) | yes | **C7c `B1` / supersession**; `BASELINE_ANCHOR_NOT_APPLIED`; V2; C12 | `S` + `E` |
| A17 | anchor freeze | **C7b** | yes | **C7c** — the post-check set is exactly A17's anchor set {A1, A2, A7, A14, A15} **plus A17 itself** | `S` |

**Coverage audit (mechanical).** Every artifact has a creating step; every load-bearing artifact has at
least one consumer; the only artifact without a consumer is A12, which §5.5 explicitly declares
non-load-bearing. An earlier revision left A4, A5, A8, A9, A15, A16 and A17 with no creating step and
left A7 anchored but never post-checked; both gaps are closed above.

`.stage-b-build/` remains **scratch** and must **not** become an evidence home. The ephemeral
scratch-copy directory used by C7a/C9 is likewise scratch and is never named as the home of any digest
in the package (§5.7.4 retention audit).

### 5.4 Deterministic re-render proof (before any live execution)

1. Verify `MANIFEST.sha256`, and verify every anchored artifact (A1, A2, A7, A14, A15, **and A17's own
   bytes read from `S`**) is unchanged **between the working tree and the pre-build anchor commit `S`** —
   read the anchored values from the commit object (`git cat-file -p S:<path>`), never from a
   working-tree or ledger copy (see §5.7.2/§5.7.3). Failure ⇒ `FROZEN_EVIDENCE_MUTATED_BY_BUILD`.
2. Verify the tool-source identities match the frozen blobs.
3. Render #1 from the **frozen** discovery A1 with the recorded `--output-root`. **Require
   `bytes(render #1) == A2`**; failure ⇒ `RENDER_NOT_BYTE_REPRODUCIBLE`.
4. Render #2 with `--output-root` **omitted**. **Require `bytes(render #2) == A2`** — under the
   design's recorded-input rule the discovered output root must equal the recorded one, so a
   divergence is a real finding, not a tolerated variation. **Note (measured):** when the recorded
   and discovered roots agree this step cannot *fail*; its value is that it *detects* the
   `OUTPUT_ROOT_SOURCE_CONFLICT` case that C5 also guards, so it is a confirmation with a real
   trigger rather than a tautology. **This step is also the one path on which the renderer consumes
   a field other than the eight `roots.*` read keys**: when `--output-root` is omitted it falls back
   to `roots.output` (`stage-b-render-entitlements.py:24`), which is why `roots.output` is recorded
   in A5 and why a divergence here is a consumed-input finding.
5. Render #3 from a **relocated copy** of A1 identical in bytes. **Require `bytes(render #3) == A2`.**
   **Confirmed non-vacuity note (corrected):** measured, this step **cannot fail** on the unchanged
   renderer, because the renderer never reads the discovery file's own path. It is retained as a
   **confirmation** whose narrow value is to fail if a future renderer change introduced
   path-relative resolution — it is not a live control, and C5 already guards the output-root case.
   The earlier revision claimed it had been "re-labelled as a confirmation" while leaving
   "Require" unqualified.
6. **Non-vacuity controls (measured, not assumed).** Render from **each** of the following
   deliberately perturbed discovery inputs and require a **different** digest from A2 for **every**
   one:
   - a mutated value inside an **effective** root (e.g. `roots.worktree`);
   - a mutated `tool_dependency_roots` entry;
   - an **added** `python_dependency_roots` entry;
   - a mutated `--output-root`.
   **Corrected (NB-4):** the third control previously read "a mutated `python_dependency_roots`
   entry", but on the governed build path that list is **empty** (`stage-b-discover-host.py` with no
   `--python`; measured `[]`), so a literal in-place mutation is a **no-op** — it leaves the digest
   unchanged and would fire `REPRODUCIBILITY_PROOF_VACUOUS` against a correct implementation. The
   control is therefore specified at the channel level ("add an entry"), which does diverge
   (measured: `[] → ["/tmp/…-extra"]` changes the digest). **A control that cannot fail is not
   advertised as a control.**
   Perturbing a field the renderer does **not** read (e.g. `signing.common_name`, `tools.*.digest`,
   `schema_version`, `status`) must produce an **identical** digest — this second half is asserted
   positively, because a perturbation of an unread field is exactly the mistake that would make a
   naive negative control fire `REPRODUCIBILITY_PROOF_VACUOUS` against a correct implementation.
   `REPRODUCIBILITY_PROOF_VACUOUS` fires if **any** effective-field perturbation fails to diverge
   **or** if **any** unread-field perturbation diverges.
7. Re-validate the **policy** on the frozen bytes (byte equality is never accepted as policy proof,
   and vice versa).
8. Record the signing consequence: the bundle's extracted inventory must match the frozen render's
   **parsed content**, and the render-to-signed-bytes bindings of §5.7 must hold — the **render-side**
   binding at C7a (the scratch bytes about to be signed are byte-identical to A2 and to
   `manifest[A2]`) and the **post-build** verification at C7c. The asserted relation is therefore
   *(i)* A2 ≡ the bytes actually signed (byte-exact) and *(ii)* parsed(A3) == parsed(A2) — never
   raw-byte equality between A2 and A3, which are legitimately different serializations (and never
   the build script's own stderr-merged `codesign-entitlements.txt`, which is not A3 — NB-16).
9. Record the off-host / later-date reproduction requirement as an explicit, separately-authorized
   step (residual risk R3).

### 5.5 Generation separation (machine-enforced where a failure code exists)

- Generation B uses a **fresh `run_id`** and a **fresh directory**; `GENERATION_NAMESPACE_REUSE`
  fails closed if the S24/S25 path already exists in Git history with different content.
- Generation B carries its **own** `run_config_digest`, `execution_source_identity_digest`,
  `app_digest`, target-safety artifact, and evidence-package commit.
- Generation A's baseline digest may appear in generation B in **exactly two** modes, and nowhere
  else:
  1. **in the load-bearing A16 `baseline-identity.json`** — the designated home for the
     retention/supersession evidence **on both paths**: under **OD-1(a)** it records the **applied B1
     pass-condition result** (a **satisfaction/binding** record); under **OD-1(b)** it records the
     owner-authorized **supersession** together with the owner-visible delta (a **non-satisfaction**
     record); and
  2. **in a field explicitly named for non-satisfaction** (`generation.json`'s declared
     non-load-bearing baseline field, A12), which must additionally carry the owner-visible delta
     record.
  Every **other** occurrence of generation A's baseline digest in generation B — including any
  load-bearing field other than A16, and any occurrence without the delta record — is inadmissible.
  Because A16 is load-bearing, its content is bound by the §27-rule-4 bindings, and its recorded
  `od_1_reading` must agree with the disposition and result it carries (see the §5.7b fail-closed rule
  and `BASELINE_ANCHOR_NOT_APPLIED`). *(MB-7: an earlier revision's single "only … named for
  non-satisfaction" clause forbade the OD-1(a) satisfaction record that §5.3/§5.7b/§8 simultaneously
  required, leaving the artifact carrying the sole baseline-relative predicate with no admissible
  content specification. The rule above removes that contradiction while keeping the non-satisfaction
  naming discipline for every occurrence other than A16.)*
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

**The gap this closes (certified blocker G-1, and the final-certification blockers MB-4/MB-5).**
`scripts/stage-b-build-app.sh:11–12` *unconditionally* re-runs discovery and re-renders into
`$ENTITLEMENTS` immediately before `codesign` signs that same path at `:19`. Freezing A2 therefore does
**not** by itself make the **signed** generation byte-reproducible: the script will overwrite A2's path
with an environment-current render unless a guard intervenes. Without a guard, generation B could be
labelled byte-reproducible while the bundle's actual entitlements came from an unfrozen render.

The hazard is structural: `scripts/stage-b-build-app.sh:8,11–12,19` reads `$ENTITLEMENTS`,
**re-renders into that same path**, and then signs it — all inside one invocation, with no
interposable step and with no `set -C` in the script (`:2` is `set -euo pipefail` only). And the
**root cause shared by MB-4 and MB-5** is that the previous revision placed the generation's only
commit (`C12`) **after** the build, so it had nowhere immutable to fix a pre-build value and it tried
to use *git cleanliness* as a stand-in for retention.

The correction is a **two-commit lifecycle**: `S`, the pre-build anchor commit that **is** generation
B's frozen substantive candidate, created before any build or sign; and `E`, the single
evidence-package commit, whose direct parent is `S`.

#### 5.7.1 C7a — render-side binding, before the build (normative)

- **The build script must never be pointed at the tracked A1/A2 paths.** Pointing
  `STAGE_B_ENTITLEMENTS` at A2 lets `:12` overwrite the frozen artifact in place before `:19` signs
  the overwritten bytes. An earlier revision of this design specified exactly that and was correctly
  rejected in certification: it would have recursed the original overwrite defect against generation
  B's own tracked evidence. **This is prohibited.**
- **Tier 0 procedure — all four environment variables named, and B1's preconditions stated (NB-8, RD-1).**
  Copy A1 and A2 into an ephemeral scratch directory; set `STAGE_B_DISCOVERY` and
  `STAGE_B_ENTITLEMENTS` to the **scratch copies**; set **`STAGE_B_BUILD_ROOT`** to a scratch root; set
  **`STAGE_B_OUTPUT_ROOT`** to the **recorded** output root — and invoke the build from the
  **canonical** script (`$ROOT` is `$(cd "$(dirname "$0")/.." && pwd)` at `:3`, so `roots.worktree` and
  `roots.worktree_src` follow the *script's* location, not the caller's CWD).
  - `stage-b-build-app.sh` also writes `$BUILD_ROOT/codesign-entitlements.txt`,
    `$BUILD_ROOT/designated-requirement.txt` and signs `$BUILD_ROOT/StageBSandboxRunner.app`
    (`:9`, `:21`, `:22`), and `$BUILD_ROOT` defaults to `$ROOT/.stage-b-build`.
  - **Consequence 1 — the pre-existing bundle.** With `STAGE_B_BUILD_ROOT` left at its default, the
    procedure re-signs and **replaces the pre-existing bundle** under `.stage-b-build/` — the very
    provenance object from which `c6e5d058…` is derivable under OD-1(a) and B1 — *before* C7c can fail.
    Pointing `STAGE_B_BUILD_ROOT` at a scratch root prevents that. This is **not** the same disclosure
    as R10/OD-9 (which concern the bundle's missing *durable home*): the hazard here is the Tier-0
    procedure **destroying the only baseline-derivable bundle**. Retaining the bundle durably remains a
    separate owner decision (**OD-9**).
  - **Consequence 2 — B1's preconditions must be met together, or not at all (RD-1).** B1 compares the
    *codesign extraction* of the signed bundle against a constant that encodes four read-only paths and
    one read-write path. Therefore **all three** of the following must hold simultaneously:
    `STAGE_B_BUILD_ROOT` = a scratch root (so the pre-existing bundle survives), **and**
    `STAGE_B_OUTPUT_ROOT` = the **canonical** `<canonical worktree>/.stage-b-build/output` — *not*
    `<scratch>/output`, which is what `:11`/`:12` default to when the variable is unset — **and** the
    build invoked from the **canonical** script copy. Satisfying only the first makes the read-write
    entitlement entry differ and **B1 fails**; invoking the build from a scratch copy of the repository
    makes `roots.worktree`/`roots.worktree_src` differ and **B1 fails** as well. These two fixes are
    therefore one edit, not two, and the constraint is stated here so that a later reader cannot
    satisfy NB-8 in a way that silently makes B1 unsatisfiable.
  - The tracked A1/A2 are read-only inputs to this step and are never the script's write targets —
    verified: no path in the script writes under `docs/gate0/**`.
- **C7a pre-build acceptance (all must hold before any build or sign runs):**

  | Condition | Failure code |
  |---|---|
  | `sha256(scratch discovery) == manifest[A1]` | `RENDER_INPUT_NOT_FROZEN` |
  | `sha256(scratch entitlements) == manifest[A2]` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
  | `bytes(scratch entitlements) == A2` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |

#### 5.7.2 C7b — the pre-build anchor commit `S` (normative)

Before invoking the build, commit the pre-build frozen inputs and anchors as **one commit `S` whose
parent is the pre-existing substantive head**: A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A14, A15,
A16(pre-build) and A17. The anchored set is **A1, A2, A7, A14, A15 — and A17 itself**. Immediately
after creating `S`, re-read every anchor's bytes **from the commit object**
(`git cat-file -p S:<path>`) and verify each equals the working-tree artifact; failure ⇒
`PREBUILD_ANCHOR_NOT_FROZEN`. Record `S`'s SHA in the **run ledger** and in A12/A16's **post-build**
portions, which are committed in `E`.

**No artifact may record the hash of the commit that contains it (`S`'s SHA is not written inside `S`).**
A12 and A16 have an `S`-committed portion and an `E`-committed portion; `S`'s SHA belongs **only** in the
latter, and in the run ledger. Writing `S`'s SHA into A12/A16's `S`-committed portion would be
impossible to satisfy and is exactly the self-referential-anchor defect class that MB-1 records. For the
same reason **A17 contains no digest of itself** (§5.3): A17's immutability comes from being committed,
and its bytes are verified by direct comparison against `git cat-file -p S:<A17>` at C7c, not by a
self-hash.

**`S` IS generation B's frozen substantive candidate.** Consequently the design creates **exactly two
commits**:

```
H  (pre-existing substantive head that generation B freezes)
│
├─ S  = the FROZEN SUBSTANTIVE CANDIDATE            (created at C7b, BEFORE any build/sign)
│       adds A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A14, A15, A16(pre-build), A17
│       docs-only additions; A7 records that the substantive blobs are unchanged from H
│       SHA recorded in A12, A16 and the run ledger
│
└─ E  = the ONE EVIDENCE-PACKAGE COMMIT             (created at C12)
        direct parent = S                            <-- C12's parent rule preserved VERBATIM
        adds A3, A10, A11, A12(final), A13, A16(result/delta)
```

**How C12's parent rule is preserved.** C12 requires "One evidence-package commit, whose direct parent
is the frozen substantive candidate". That holds exactly, because `S` **is** generation B's frozen
substantive candidate — this makes §14.1 G-8's resolution of that phrase concrete. Only **one**
evidence-package commit exists (`E`); `S` is not an evidence package, it is the candidate freeze. **No
third commit is introduced**, so §5.2's step list, C12's `EVIDENCE_PACKAGE_*` guards and §5.5's
generation-separation rule are untouched, and `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION` cannot fire
because `E` touches no implementation path.

**Why not "record the anchor in the run ledger" (the withdrawn mechanism — MB-5).** The run ledger is
mutable text in the same working tree the anchor is meant to police, it was never required to be
committed before the build, and "the run ledger" was ambiguous (the generation's own run directory vs
`docs/agent-runs/<run_id>/ledger.md`). The commit object is the only home that is immutable **by
construction** (content-addressed) and needs no new tooling. The run ledger records `S`'s SHA for human
traceability, but the **commit object is the anchor of record**.

#### 5.7.3 C7c — post-build integrity verification (all must hold, else fail closed)

Runs after C9/C9a/C9b:

| Condition | Failure code |
|---|---|
| For each X in {A1, A2, A7, A14, A15} **and A17 itself**: `sha256(worktree X) == sha256(git cat-file -p S:<X>)` | `FROZEN_EVIDENCE_MUTATED_BY_BUILD` |
| `sha256(scratch entitlements) == manifest[A2]` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
| `sha256(scratch discovery) == manifest[A1]` | `RENDER_INPUT_NOT_FROZEN` |
| `parsed(A3) == parsed(A2)`, where A3 is the **stdout-only** extraction defined in §5.3 | `SIGNING_ENTITLEMENTS_NOT_FROZEN` |
| **B1** (§5.7b): `sha256(A3) == c6e5d058…` (when the recorded `od_1_reading` is `(a)`) | `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| The recorded `od_1_reading` is `(a)` **and** A16 carries `b1_result = "SATISFIED"` with the measured A3 digest equal to the baseline; or the reading is `(b)` and A16 carries a complete supersession record with its delta | `BASELINE_ANCHOR_NOT_APPLIED` |

C7c is the only post-build step that consumes A3, so **B1 is evaluated where A3 actually exists** (A3
does not exist at C7a). The build's own `app_digest` binding into the package is asserted at C11/C12.
**A17 is verified by comparing its bytes against `git cat-file -p S:<A17>`; it deliberately contains no
digest of itself** (a file cannot contain its own hash), and no artifact in this design records the hash
of the commit that contains it.
**Note the enforcement point is post-build, not "pre-sign"** — the previous revision's "pre-sign
C7a post-build verification" label named a step that does not exist (NB-6).

**B1's satisfiability preconditions, disclosed (FC3 N-4).** Byte equality forces generation B to be
built from the **canonical controller worktree path** `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
(the four baselined read-only strings), with the default write root
`<canonical>/.stage-b-build/output/` and the currently installed `mpg123 1.33.7` / `zstd 1.5.7_1`
Cellar roots. `stage-b-build-app.sh:11` passes `--worktree "$ROOT"`, so building from any other
worktree changes `roots.worktree`/`roots.worktree_src` and the render, and B1 then fails closed — as
it must. **Building generation B from a lane worktree is a B1 violation, not a variation.** This
fails closed and is covered by R8's baseline-rot class; it is stated here because the procedure must
not invite `STAGE_B_BUILD_ROOT`/`STAGE_B_OUTPUT_ROOT` overrides that make B1 unsatisfiable.

#### 5.7.4 C12 — retention audit and the evidence-package commit (normative)

`EVIDENCE_NOT_RETAINED` is bound to **C12 only**, with a **path-provenance** meaning — its canonical
stage and its canonical meaning are each single-valued (MB-4):

> No digest recorded anywhere in the evidence package — in A11, A12, A13, A14, A16 or A17 — may name
> an artifact whose bytes exist only **outside** the single evidence-package commit `E`'s tree. Every
> digested artifact must be either (a) inside `docs/gate0/runs/<generation_b_run_id>/` and present in
> `E`, or (b) a tracked repository path that already existed at the frozen substantive candidate `S`.

The audit is mechanical: for each digested path, require `git ls-files --error-unmatch <path>` to
succeed against the staged package, and require the path not to resolve under `.stage-b-build/`, the
ephemeral scratch-copy directory, or the `swift build` products directory. It is evaluated with the
evidence **staged but not yet committed**, so **a clean tracked tree is not a condition of this design
anywhere**. The `git status --porcelain` condition that the previous revision bound to C7a is
**deleted**: at C7a the generation's artifacts are necessarily uncommitted (C12 comes later, and A3,
A10, A11, A12 and A13 do not exist until after C7c), so that condition fired on every correct run; and
read narrowly it was a vacuous no-op that could not detect the very condition §8 assigns to this code.
The path-provenance audit is a positive, falsifiable check and is what §5.1 clause 2 actually requires.

This is a verification and procedure step. It changes no entitlement policy, adds no code at Tier 0,
and lowers nothing. Where the owner prefers machine enforcement of the copy-and-verify sequence, that
is the Tier-1 `STAGE_B_FROZEN_DISCOVERY` passthrough in §7.

### 5.7b Baseline-relative anti-widening anchor — **B1 is retained and applied under OD-1(a)** (normative)

Under the recommended **OD-1(a)** reading, `c6e5d058…` is the digest of the **codesign extraction of
the signed bundle's embedded entitlements**, it is reproducible from the still-present bundle, and
Step D clause 1 is therefore a **satisfiable** predicate. A satisfiable anti-widening predicate must
not be discarded merely because a new generation is being created.

**Retention rule (normative).** Under **OD-1(a)**, generation B **retains and applies** Step D
clause 1. Clause 1 is **not** superseded, **not** re-anchored, **not** replaced and **not** relaxed in
that branch. Only **OD-1(b)** may authorize a supersession, and then only by an explicit,
owner-recorded act carrying the owner-visible delta, the A16 supersession record and the V2 guard.
Neither an OD-3/M1 grant nor an OD-3/M2 plan revision authorizes dropping clause 1 in the OD-1(a)
branch.

**Therefore, under OD-1(a), generation B MUST carry a baseline-relative pass condition:**

> **B1.** `sha256(A3) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`.
> Failure ⇒ `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`; the generation is not a pre-live candidate.

**B1 is the authoritative baseline-relative anti-widening predicate for generation B under OD-1(a).**
It is evaluated on the post-sign `codesign` extraction (A3) and is bound at the post-build verification
step (§5.2 `C7c`, §5.7.3, §8). Generation-local byte reproducibility (§5.4,
`RENDER_NOT_BYTE_REPRODUCIBLE`, C10) is a **necessary but strictly weaker** condition: it is
satisfiable by a widened-but-deterministic entitlement policy and therefore **must not** be recorded,
described or accepted as satisfying Step D clause 1 in place of B1.

This is **stronger** than generation-local byte reproducibility, because it detects
**baseline-relative read-path widening** (for example the 4-entry form becoming the 8-entry form),
which generation-local reproducibility cannot detect: a new generation could be perfectly
reproducible from its own frozen inputs while granting strictly broader read scope.

`OD-1(a)` is the reading the repository evidence supports (§2.4: the tracked v2-receipt provenance
chain is the primary basis, and no `plistlib` output can ever produce that digest). On that reading
the correct action is to **keep** the baseline check, not to supersede it. Superseding it is necessary
only under `OD-1(b)`, and then only as an explicit owner-authorized change.

**Fail-closed rule (normative).** The recorded `od_1_reading` in A16 governs which condition
generation B must satisfy:

- `od_1_reading = "a"` ⇒ generation B MUST carry `b1_result = "SATISFIED"` with the measured A3 digest
  equal to `c6e5d058…`. Any other state — an absent A16, an unrecorded reading, a reading of `"a"`
  with no applied B1, or a reading of `"a"` whose only clause-1 evidence is generation-local byte
  reproducibility — is `BASELINE_ANCHOR_NOT_APPLIED` and **fails closed**.
- `od_1_reading = "b"` ⇒ generation B MUST carry a complete supersession record
  (`owner_authorization_ref`, `superseded_value`, `replacement_value`, `owner_visible_delta`) and is
  guarded by V2 (`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`).

**An OD-3/M1 grant, read on its own, does not authorize discarding B1.** Generation-local byte
reproducibility is never an admissible satisfier for Step D clause 1 under OD-1(a). *(MB-6: an earlier
revision defined the recommended M1 as an owner ruling "superseding Step D clause 1" while this
section required clause 1 to be kept, and no failure code covered the unsafe combination. The
retention rule and the fail-closed rule above close that reading; M1's definition is corrected in
§10 OD-3. R-C's finding that A16 had **no consuming predicate** is closed by
`BASELINE_ANCHOR_NOT_APPLIED`, which consumes it.)*

**Consequence for V2.** Under OD-1(a), V2 is not the mechanism that preserves the baseline — **B1
is**. V2 is the **supersession-record guard** on the `OD-1(b)` path, where the baseline cannot be
satisfied and the supersession must be explicit. Either way, the baseline-identity record must live in
a **load-bearing** artifact, not in the `generation.json` that §5.5 declares non-load-bearing; A16 is
added for that purpose. *(Terminology corrected: the record is the **baseline-identity** record — a
**satisfaction/binding** record under OD-1(a), a **supersession** record under OD-1(b) — not "the
superseded-baseline record", which asserted the OD-1(b) path unconditionally.)*

### 5.7c Tier-0 honesty — what the unchanged tools cannot enforce

**Tier 0 honesty (corrected).** Two Tier-0 claims in an earlier revision were over-stated and are
corrected here:

- **`BASELINE_INPUT_EXISTS` is *not* enforceable by the unchanged tools alone.** Neither
  `stage-b-discover-host.py:126` (`out.write_text(...)`) nor `stage-b-render-entitlements.py:26`
  (`write_bytes(...)`) opens with `O_EXCL`; both truncate. Shell `set -C`/noclobber blocks only
  shell redirection, so it does **not** stop the child Python process's own write (measured). The
  no-overwrite property at Tier 0 is therefore a **procedure** (discovery output path chosen to be
  new, and its digest re-verified at C3), plus the post-build verification of §5.7.3. **Machine-enforced**
  no-overwrite requires the Tier-1 `O_EXCL` change. Tier 0 must not be described as
  "no overwrite is impossible".
- **Tier 0 does not require new code, but it is not "no new artifacts."** It requires the **A1–A17**
  evidence set, the recorded discovery argv (§5.7 above and A5), the pre-build freeze steps (§5.7.1–§5.7.2)
  and the post-build verification step (§5.7.3). *(Correction: this read "A1–A15" before A16 and A17
  existed.)*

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
- **V2 — supersession-record guard on the OD-1(b) path.** Fail
  (`BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`) if the historical digest is absent from the package,
  if the supersession record or its owner-visible delta is missing, or if a new digest is presented as
  satisfying the historical value. **V2 is not the byte-invariance mechanism**: under **OD-1(a)** the
  byte-invariance obligation is carried by **B1** (§5.7b), and V2 is inert; V2 exists to make the
  OD-1(b) supersession explicit and owner-visible. *(Correction: an earlier revision described V2 as
  "byte-invariance against a codesign extraction", which duplicated and appeared to replace B1.)*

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
a host surface.

**Tier-0 protection of generation B's entitlement evidence — corrected (NB-7).** An earlier revision
asserted that, until V1 lands, "generation B's entitlement evidence is protected by C7a, C9 and the
allowlist (§5.6–§5.7) only". **That was false as written.** By this design's own §7, the
`ENTITLEMENT_ALLOWLIST_VIOLATION` logic has **no Tier-0 implementation**, and C9's actually
implemented rule is membership of the **four-key denylist** (`macos_stage_b_verdict.py:80–85`,
`:212–213`), not allowlist closure. The correct statement is:

> At Tier 0, generation B's entitlement evidence is protected by (i) the pre-build freeze and the
> post-build verification of §5.7, (ii) C9's **denylist** check, and (iii) — under **OD-1(a)** —
> **B1**, which is a byte-exact baseline-relative predicate and therefore the strongest of the three.
> The §5.6 **allowlist closure is declared but not fireable at Tier 0**; it is Tier-1 work. Generation
> B must not be described as allowlist-protected, and it must not be described as V1-protected.

**Key-set closure is not value-level closure (§5.6 disclosure).** §5.6 constrains which entitlement
**keys** may appear; it does not bound the **values** of the permitted `read-only` / `read-write`
arrays (member count or member identity). At Tier 0 that gap is covered **only** by B1 under OD-1(a)
— the 4-entry→8-entry case is exactly B1's motivating example. Under OD-1(b) no value-level predicate
remains and the gap is precisely the owner-authorized weakening that V2 must disclose. **No
value-level predicate is added here**: doing so would duplicate B1 and constitute new architecture.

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
| **Tier 0** | Retain discovery bytes in a tracked generation dir; re-render from them with the **unchanged** CLI; manifest; existence/resolution preflight; provenance + generation records; the **C7a/C7b pre-build freeze** and the **C7c post-build verification** (§5.7.1–§5.7.3); **A1–A17** artifacts | **none** | **no** — Tier 0 introduces **no source change**. *(Clarification: the pre-build anchor commit `S` (§5.7.2) **is** generation B's "frozen substantive candidate" in C12's sense, but it adds only the generation's evidence documents to the pre-existing substantive head; A7 records that the substantive blobs are byte-unchanged from that head. "New substantive SHA" in this table means a new **implementation/source** SHA requiring re-certification, which Tier 0 does not create)* | owner ruling only |
| **Tier 1** | Machine enforcement: `O_EXCL` writes in the discovery/renderer scripts (makes `BASELINE_INPUT_EXISTS` real), a frozen-discovery passthrough in `stage-b-build-app.sh` (making the §5.7 scratch-copy procedure machine-enforced), **`ENTITLEMENT_ALLOWLIST_VIOLATION` logic** (§5.6 currently has no implementation and is assigned to no tier at Tier 0), and **V1's host surface** (an app/bundle argument on the verifier CLI + a production caller for the v3 walk). **V2's implementation belongs to this same tier** (OD-8 scope, target-safety-validator layer) | small-to-moderate, in `scripts/` and `src/gate0/**` | **yes** — must land *before* the substantive freeze and be re-certified | owner ruling for the V1/V2 scope (OD-8); otherwise none |
| **Tier 2** | Authority amendment **only if OD-1(b) is selected**: re-anchoring Step D clause 1 for generation B (and, where the cross-environment reading of §28 applies, the narrow C² revision 7 of §10's spec-layer question). Under the recommended **OD-1(a)** Tier 2 is **not required** and no authority amendment is made: clause 1 is **retained and applied** as B1 | none | no | **owner decision (OD-1)** |

**Tier 0 is sufficient to make generation B's *render* and *render-input* byte-reproducible, and —
with C7a and C7c — to bind the signed bytes to that render and to the retained baseline.** Tier 0 is
**not** sufficient to make `BASELINE_INPUT_EXISTS` machine-enforced, it is **not** sufficient for V1
or V2, and it is **not** sufficient for the §5.6 allowlist closure. A generation built at Tier 0 must
therefore be described as byte-reproducible **with a procedural no-overwrite discipline, a pre-build
freeze and a post-build verification**, and must state that its entitlement evidence is not yet
verifier-derived (V1 unimplemented) and that its allowlist closure is declared but not fireable.
Tier 1 is required if the owner wants those three properties machine-enforced; it costs a new
substantive candidate SHA and a full re-certification, so it must land before the freeze if it lands
at all.

**Scope boundary for this turn:** Tier 0/1 are runtime/source work and are **out of scope** here.
This document designs them; it does not perform them.

---

## 8. Failure modes — how each step fails closed

Every condition below is bound to a step in §5.2 or an artifact in §5.3. The only codes **not** bound
to a §5.2 step are the four explicitly self-declared non-§5.2 entries — the `B1` predicate
(`BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`), the two V1 codes, and `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`
(V2) — each of which says so in its own row below.

| Condition | Bound step | Effect |
|---|---|---|
| `GENERATION_IDENTITY_ALREADY_EXISTS` | C1 | stop; a new attempt requires a new identity |
| `BASELINE_INPUT_EXISTS` | C2 | stop; **procedural at Tier 0** (see §5.7c), machine-enforced at Tier 1 |
| `MANIFEST_INCOMPLETE` | C2, C4 | stop; an input or artifact is unrecorded |
| `CAPTURE_DIGEST_MISMATCH` | C3 | stop; generation not created |
| `OUTPUT_ROOT_SOURCE_CONFLICT` | C5 | stop; the effective output root is ambiguous |
| `RENDER_INPUT_NOT_FROZEN` | C6; re-asserted C7a and C7c | stop; no render from unfrozen input, or the scratch discovery to be signed differs from the frozen A1 |
| `RENDER_DIGEST_MISMATCH` | C7 | stop; capture and render disagree |
| `SIGNING_ENTITLEMENTS_NOT_FROZEN` | C7a; re-asserted C7c | **stop**; the scratch entitlements to be signed differ from the frozen A2, or the signed extraction's parsed content differs from A2 |
| `PREBUILD_ANCHOR_NOT_FROZEN` | **C7b** | **stop**; the pre-build anchor commit `S` was not created, or an anchored digest read from `S` does not equal the working-tree artifact — no build may run |
| `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | **C7c** | **stop**; an anchored artifact (A1, A2, A7, A14, A15 or A17) differs from its bytes in the pre-build anchor commit `S` — the original overwrite defect **and** the post-build-rewrite path, both caught |
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | **C7c** / **B1** (§5.7b) | **security failure** whenever the recorded OD-1 reading is **(a)**; the signed bundle's extracted inventory (A3) no longer equals `c6e5d058…`. Under OD-1(b) this row does not fire and the V2 row below applies instead |
| `BASELINE_ANCHOR_NOT_APPLIED` | **C7c** (post-sign; record A16) | **security failure under OD-1(a)**; stop. The recorded `od_1_reading` is `(a)` but B1 was not applied — A16 is absent, carries no `b1_result`, or records generation-local byte reproducibility as the clause-1 satisfier. Fail closed rather than accept a locally-reproducible-but-baseline-unchecked generation |
| `PROVENANCE_INCOMPLETE` | C8 | stop; environment provenance is incomplete |
| `ENTITLEMENT_POLICY_INVARIANT_VIOLATION` | C9 | **security failure**; stop |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` | C9 | **declared as a security failure but NOT fireable at Tier 0** — §5.6's allowlist logic has no implementation and is Tier-1 work (§7). At Tier 0 the implemented check is a **four-key denylist** (`macos_stage_b_verdict.py:80–85`, `:212–213`), which is weaker than allowlist closure. Listed here for completeness; it becomes a real gate only once the Tier-1 logic lands. Generation B must not be described as allowlist-protected (§6) |
| `SIGNING_IDENTITY_DRIFT` | C9, A9 | stop; leaf CN / team / bundle id / designated-requirement form differ from A9 |
| `PINNED_ENTITLEMENT_ROOT_ABSENT` | C9a | stop **before** live; never record the resulting denial as probe evidence |
| `TARGET_SAFETY_STATE_NOT_VALIDATED` | C9b | stop per plan Step J; do not weaken C15 |
| `RENDER_NOT_BYTE_REPRODUCIBLE` | C10 | stop; generation B is not reproducible |
| `REPRODUCIBILITY_PROOF_VACUOUS` | C10 | stop; an effective-field perturbation failed to diverge, or an unread-field perturbation did diverge (§5.4 step 6) |
| `GENERATION_IDENTITY_COLLISION` / `GENERATION_NAMESPACE_REUSE` | C11 | stop; new attempt requires a new identity |
| `EVIDENCE_NOT_RETAINED` | **C12** | stop; a digest recorded in the package names an artifact whose only home is untracked scratch (the **path-provenance** audit, §5.7.4). **Not** a git-cleanliness condition, and **not** bound to C7a |
| `EVIDENCE_PACKAGE_IS_THE_CANDIDATE`, `EVIDENCE_PACKAGE_PARENT_MISMATCH`, `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION` | C12 | stop; the package-binding invariants fail |
| `C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH` | V1 | **declared but not step-bound and not fireable at Tier 0** — see §6 and §9 R9. Listed here for completeness; it becomes a real gate only once V1 has a host surface (Tier 1) |
| `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` | **V2** — declared but not step-bound; applies **only** on the OD-1(b) path, where **B1 is superseded by explicit owner authorization** and this guard verifies the supersession record and the owner-visible delta in the load-bearing A16 | stop; the historical value was silently dropped, the supersession record is incomplete, or the delta is absent |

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
| **R9** | **V1 has no host surface.** `verify-stage-b-sandbox.py:438–454` is a `NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub, `derive_stage_b_v3_verdict` has no production caller, and the verifier CLI has no app/bundle argument (`:531–539`) | Implementation work (Tier 1). Until it lands, a generation-B package **cannot** be described as V1-protected, and its entitlement evidence rests on C7a/C7c + C9's **denylist** + (under OD-1(a)) **B1** — **not** on the §5.6 allowlist, whose logic has no Tier-0 implementation (§6, §7) |
| **R10** | **The measured bundle has no durable home.** A13 is a digest only, and §5.3 keeps `.stage-b-build/` as scratch, so the artifact V1 would measure is not itself retained — which conflicts with §5.1 clause 2 unless the signed bundle is captured as a tracked artifact | Requires an explicit owner decision on whether to retain the signed bundle (or a governed copy of its signed entitlements + signature) as tracked evidence |
| **R11** | `C13`'s producer-authored `receipt["entitlements"]` block is outside V1's scope, so V1's guarantee is C07-specific | Structural; closing it needs a C13 evidence-basis change, i.e. a spec-level decision, not a design option |
| **R12** | **A11 and A14 are producer-authored self-attestation.** A14's digest list, A11's non-vacuity control records and A11's `package_digests` are all written by the same producer that writes A2, and no predicate in this design makes them verifier-derived. A14's **immutability** is fixed by the C7a pre-build commit `S`, but its **content** is still producer-asserted | Accepted and disclosed under the §42 tamper-evidence limitation (R1). Closing it would require a verifier-side re-derivation of the manifest/attestation, i.e. new predicate architecture and arguably a §42 reconsideration — not a documentation change (FC1 NB-8, R3 check 10) |
| **R13** | **D-4 (the dangling `(Task 3 step 7)` cross-reference at plan `:71`) is not repaired** | `PARKED_BY_DISCLOSURE` (NB-14): the frozen revision-9 plan is not rewritten by any remediation turn, and Global Constraint 2's byte-identity requirement stands on its own text. The defect is recorded at §2.4 and here; no tier and no OD owns it |
| **R14** | **`docs/project/01_CURRENT_STATE_AND_HANDOFF.md` is stale** (last reconciled 2026-09-13; no Stage-B/C²/recovery content) | `PARKED` (NB-15): `STATE_MAINTENANCE_PROTOCOL.md` §2 assigns that global surface to an **independent** reconciliation owner, and it is outside this turn's authorized write scope. It remains a standing owner-handoff obligation |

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
- **Consequence for Step D clause 1 (added by this remediation — the two branches are not
  symmetric and must not be read as such):**
  - **(a) ⇒ clause 1 is retained and applied as B1** (§5.7b). It is **not** superseded, re-anchored
    or relaxed, and an OD-3/M1 grant does not authorize dropping it.
  - **(b) ⇒ clause 1 is superseded — but only by the separate, explicit owner authorization in
    OD-3/M1–M2**, recorded in the load-bearing A16 with the superseded value, the replacement value,
    the owner-visible delta and the V2 guard.
- **Does not authorize:** using a caller-supplied inventory path as C07 evidence in either branch;
  and, in branch (a), any reading that treats OD-3/M1 as authority to discard B1.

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

- **Type:** Yes/No, plus a mechanism choice. **Recommend: YES / M1 — on the OD-1(a) reading, where M1 authorizes generation B and retains Step D clause 1 as B1.**
- **Question:** authorize a new, distinctly identified pre-live generation B under Task 20's
  pre-live envelope, with Step D clause 1 **retained and applied** for generation B under the
  recommended **OD-1(a)** as the baseline-relative pass condition **B1** (§5.7b). Generation-local
  byte reproducibility is **also required** — the render input set is captured, tracked and
  digest-bound before the asserted render (§5.2 C2–C4) and the §5.4 procedure proves the render from
  those retained bytes — but it is **strictly subordinate** to B1 and is **not** the clause-1
  satisfier. The §28 content invariants hold unchanged (approved leaf, unchanged bundle id, unchanged
  designated-requirement form, renderer takes no mode input, `network.client`/`.server` absent,
  `app_sandbox: true`, no widening); the historical baseline is preserved as generation A's record;
  and B carries its own run-config, v3-bound target-safety artifact and `VALIDATED` derivation, app
  digest, source identity, the pre-build freeze and post-build verification of §5.7, and single
  evidence-package commit whose direct parent is B's frozen substantive candidate.
  **Additionally, and decisively:** under the recommended **OD-1(a)**, generation B carries the
  **baseline-relative pass condition B1** (§5.7b) — `sha256(A3) == c6e5d058…` — so the historical
  baseline remains a **satisfied anti-widening predicate in generation B**, not merely a preserved
  record. Only under **OD-1(b)** is the baseline superseded as a pass condition, by explicit owner
  authorization, recorded in the load-bearing A16 with the V2 guard.
- **M1 (recommended, narrowest):** an **owner ruling** that authorizes a new, distinctly identified
  pre-live **generation B** under Task 20's pre-live envelope. **M1 does not supersede, re-anchor,
  replace or relax Step D clause 1.** Under the recommended **OD-1(a)** M1 **retains and applies**
  clause 1 by requiring generation B to carry and satisfy **B1** (§5.7b). Only under **OD-1(b)** does
  M1 authorize the explicit supersession of clause 1 for generation B, and then only with the
  superseded value, the replacement value, the owner-visible delta, the A16 supersession record and
  the V2 guard. The frozen plan stays byte-identical at `f6b89017…`. Precedent: Owner Ruling B / D4
  ("the frozen historical implementation plan is not rewritten").
- **M2:** issue plan **revision 10** recording the same generation-B authorization, preserving
  revision 9 in Git history. Under **OD-1(a)** revision 10 changes **no** predicate: it records the
  **retained** clause 1 together with B1. Only under **OD-1(b)** does revision 10 carry the
  re-anchored clause-1 predicate (and, where the cross-environment reading of §28 applies, the narrow
  C² revision 7 of the spec-layer question below).
- **Does not authorize:** the live v3 signed probe (still needs the separate Step-P authorization
  naming the certified candidate, app digest, entitlement digest, source-identity digest, run-config
  digest, target-safety artifact, target literal and live scope); any entitlement or signing
  widening; normalization of the render inputs; reuse of generation A's artifacts as *unmodified
  inputs to a build that writes them* (see §5.7); **superseding, re-anchoring, replacing or relaxing
  Step D clause 1 for generation B, or using generation-local byte reproducibility as a substitute
  for B1, unless OD-1(b) is selected** (in which case the supersession must be explicit,
  owner-recorded in A16, guarded by V2, and accompanied by the owner-visible delta); any change to
  the **v3 ordered-walk predicates (`C1`–`C16`), `C13`/`C15`/`C12`, precedence, the terminal sweep**,
  or shared contracts; Gate promotion; protected/archive media; provider/cloud/model/dependency
  activity.
  **Note on B1:** because B1 *retains* the historical baseline as a pass condition under OD-1(a),
  authorizing generation B does **not** relax Step D clause 1 — it applies it. Under OD-1(a) an M1
  grant is therefore **not** permission to discard B1: a generation that fails to apply B1 is
  `BASELINE_ANCHOR_NOT_APPLIED` and fails closed (§5.7b, §8). That is the security-preferring outcome
  and the reason OD-1(a) is recommended.
- **Under OD-1(b), M1 alone is sufficient only if §28 is read as a mode/unchanged-renderer invariance
  property.** If the owner adopts the cross-environment reading of §28, M1 must be paired with the
  narrow C² revision 7 described in the spec-layer question below.
- **Scope clarification (load-bearing — added after certification generation 1).** The phrase
  "v3 predicates" above is to be read as the **v3 ordered-walk predicate set and its derived
  verdict**, and **not** as the target-safety-validator's configuration-binding checks. The design's
  V1/V2 strengthenings (§6) act on the **target-safety-validator / evidence-package binding layer**
  (`scripts/target-safety-validate.py`, `macos_stage_b_target_safety.py`), which is a distinct
  surface from the v3 walk. Under this reading OD-3's exclusion does **not** reach V1/V2, and no
  separate authorization is needed for them. If the owner reads "v3 predicates" more broadly, then
  V1/V2 require the separate grant in **OD-8**.

### OD-4 — Which byte object does spec §41's entitlement-inventory digest bind? (clarifying)

- **Type:** A/B. **Recommend:** the **codesign extraction of the signed bundle** (consistent with
  OD-1(a)), and the **raw-file** `sha256` as the governing `run_config_digest` algorithm
  (consistent with the receipt/C15 side of the D-5 seam).
- **Effect:** resolves D-2 and D-5 as explicit bindings; adds nothing to the spec on the
  OD-1(a)/E-2(A) reading.
- **Conditionality (added by this remediation).** This recommendation is **conditional on OD-1(a)**.
  OD-1 is explicitly open; if the owner selects **OD-1(b)**, the governing object re-anchors to the
  renderer output and this recommendation must be re-read accordingly.

### OD-5 — Is a local machine identifier permitted in environment provenance? (refinement)

- **Type:** Yes/No. Lane D treated it as `NOT_OBSERVED` to respect the hostname prohibition. A
  local, non-network machine identifier would materially improve provenance.

### OD-6 — Tier 0 versus Tier 1? (refinement)

- **Type:** A/B. **Recommend:** Tier 0 first; Tier 1 only if machine-enforced build consumption is
  wanted, in which case it must land before generation B's substantive freeze.
- **Consequence the owner must see (O-8).** "Tier 0 first" leaves two accepted, security-relevant
  findings **open**: `C07`'s entitlement evidence remains **caller-supplied** (D-2), because V1 has no
  host surface, and the §5.6 **allowlist closure is unimplemented** (its §8 code is declared but not
  fireable). Tier 0 therefore buys reproducibility and the §5.7 freeze/post-build bindings — including
  B1 under OD-1(a) — but **not** verifier-derived entitlement evidence and **not** allowlist closure.

### OD-7 — Live generation: re-use generation B's frozen entitlement bytes, or take a fresh capture? (refinement)

- **Type:** A/B. **Recommend:** re-use the frozen bytes with the root-existence preflight, so the
  live run's authorization names exactly the bytes that were certified.

### OD-8 — Authorize (or decline) the V1/V2 strengthening scope

- **Type:** Yes/No. **Recommend: YES. This is a required decision, not a merely conditional one.**
  §7's Tier-1 V1 work needs a **production caller for the v3 walk**, which OD-8's "does not authorize
  any change to the v3 walk" clause could otherwise be read to exclude, so OD-8 is needed **now** —
  not only under a broad reading of OD-3's exclusion. *(Correction: an earlier revision's Type line
  read "it becomes **necessary** only if the owner reads OD-3's 'v3 predicates' exclusion as covering
  the target-safety-validator layer", contradicting its own framing correction below.)*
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
- Whether plan revision 9 ever received a formal owner **approval**, as distinct from the
  **implementation-scope authorization** recorded at v3 ledger `:339–341`. The plan's own
  revision-history row still reads "awaiting owner approval" and the plan is deliberately not edited;
  §1 therefore states "owner-authorized for pre-live Tasks 1–20", which is the fact the tracked record
  supports, and does not claim approval.
- The exact historical extent of the two `run-20260919` / `run-20260920` record defects recorded
  forward in this remediation's ledger. Those historical files are **not** edited, so their text still
  contains the superseded claims; whether any *other* reader relied on them is `NOT_OBSERVED`.

**Closed by certification generation 1:** independent reproduction of this design's measured claims.
All three certifiers independently re-measured the decisive `codesign`/renderer identity pair
(`c6e5d058…` vs `3a2c93d0…`), the parsed-equality/raw-inequality relation, the determinism claim,
the script-identity claim, the retention claim, and the staged-package inadmissibility claim, and all
reproduced them. One certifier additionally proved **structurally** that no `plistlib` output can
ever equal `c6e5d058…`, because the codesign serialization uses a single-line header with an
`https://` DOCTYPE while `plistlib` emits a multi-line `http://` header — this is stronger than the
empirical argument and is now part of the finding.

**Closed by the 2026-09-20 final certification:** the blocker set `MB-1`…`MB-7` and comment set
`NB-1`…`NB-15` that this revision remediates. That wave **did not** independently reproduce the
revision's final state; it reviewed revision `7be6105d` and returned `NOT_CERTIFIED`. Nothing in this
revision has been independently reproduced or certified (see §12).

---

## 12. Certification history and the status of this revision

Per `SUBAGENT_LANE_PROTOCOL.md` §10.3, three independent `high` certification lanes review the
frozen post-synthesis state from one SHA. They review the integrated design, not each other's work.
This section records the **actual** history, including the generations that returned
`NOT_CERTIFIED`, and then states the current revision's status.

### Generation 1 — frozen SHA `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6`

Returned `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED`. The union of justified
blockers was resolved by remediation generation 1. Memos are durably integrated under
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/`.

### Generation 2 — frozen SHA `44c33c4b52e851e2afdbc720aaeccb1170096193`

**Returned `NOT_CERTIFIED` ×3** (certifiers `R1`, `R2`, `R3`). The design **did not pass** this
generation. The union of justified blockers was resolved by remediation generation 2, which produced
revision `7be6105dd7d89627006805ae371f3178f49a95ec`. That revision was **never submitted to a
certifier**: `SUBAGENT_LANE_PROTOCOL.md` §10.4's two-remediation-generation budget was exhausted, and
two of the fixes it contained (the §5.7 scratch-copy procedure and the §5.7b B1 pass condition)
materially changed normative content. The accurate disclosure of that fact was recorded only in
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md:214–227`. **This
revision states it here, in the design, so that a reader of the design alone reaches the correct
conclusion.**

### Final certification (2026-09-20) — frozen SHA `7be6105dd7d89627006805ae371f3178f49a95ec`

The owner explicitly authorized one additional independent final certification generation beyond the
protocol budget. It returned **`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`**:

| Lane | Verdict |
|---|---|
| `FC1-authority-spec-conformance` | `NOT_CERTIFIED` |
| `FC2-reproducibility-evidence` | `NOT_CERTIFIED` |
| `FC3-security-nonweakening` | `NOT_CERTIFIED` |
| `FC4-state-process-reconciliation` | `STATE_RECONCILIATION_NOT_ATTESTED` |
| Parent independent check | `FAIL` |

Seven material blockers (`MB-1`…`MB-7`) and fifteen non-blocking comments (`NB-1`…`NB-15`) were
raised. Run ledger, memos and closeout:
`docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/`. **The design did
not survive this generation.** Blockers are dispositioned in §14.3; evidence corrections are in §13.

### Remediation generation 3 — **this revision**

This revision is the **remediation of the final-certification feedback**, produced from the frozen
wave base `9c3fea78c3356829a4ac0459b656066c059346e6` by run
`run-20260920-gate0-reproducibility-recovery-design-remediation`.

- **Status: `NOT_CERTIFIED`.** No certifier has read any material this revision adds.
- The seven material blockers are dispositioned individually in §14.3.
- An **independent certification pass over this revision is required** before it may be treated as
  certified, and before its `READY_FOR_OWNER_APPROVAL` status may be treated as an attested state.
- No certification wave is scheduled by this revision, and none is authorized by it.

---

## 13. Evidence-integrity corrections

Corrections found by independent certification, recorded here rather than silently applied:

| # | Prior claim | Correction | Source |
|---|---|---|---|
| E-1 | Full-tool render produces **9** read-only entries | **8**. `roots.model` is `null` and the renderer filters falsy roots (`stage-b-render-entitlements.py:18`) | C2 claim 6 |
| E-2 | `host-discovery.json` contains the bundle id and `hosts_digest` | Neither is in that file. The bundle identifier is a build-script constant; `hosts_digest` lives in the target-safety artifact's `host_state_binding`. The conclusion is unaffected | C2 claim 5 |
| E-3 | v2 receipt `:75` records the entitlement digest | `:75` is the **path** row; `:117` records the digest | C2 claim 3 |
| E-4 | "plan `:40` unchanged at every revision" | The **value** is unchanged; the **row** drifts `:35`→`:40` across revisions | C2 claim 10 |
| E-5 | — | **Under-claim supplied, then corrected (MB-3).** The earlier correction supplied the under-claim that plan **revisions 2–3** qualified the baseline row with `(.stage-b-build/StageBSandboxRunner.entitlements)` and treated it as tracked corroboration for OD-1(a). **That framing was itself inaccurate and is replaced.** Accurate account: revision 1 (`1dab3402…`) has **no** baseline entitlement row; revisions 2–3 each carry **two** rows — a qualified *renderer-output* row and a separate *codesign-extraction* row annotated "(identical to the rendered policy)" — i.e. a **conflation** of the two artifacts, not the claimed reading; the qualifier **and** the extraction row were dropped at revision **4** (`ea4b660b…`), not revision 9. The **stronger primary basis** for OD-1(a) is the tracked v2-receipt provenance chain (`macos-stage-b-c2-v2-receipt.md:54–59`, `:75`, `:117`). §2.4 now states all of this | C2 claim 10; R1 NC-2; **corrected by FC1 B-2 / MB-3** |
| E-6 | Baseline commit cited as `9a76dcd443156fa663c80b4b412ac8f4fea02da1` | **WITHDRAWN — the original citation was correct.** An earlier revision of this table claimed the trailing characters "do not resolve". That claim was false: `git cat-file -t 9a76dcd443156fa663c80b4b412ac8f4fea02da1` returns `commit`. The SHA is used as written throughout. | **self-corrected by R1 NC-2** |
| E-7 | Ledger asserted "Every path referenced by the design exists — PASS (15/15)" | **False at the time it was written:** the cited `lanes/` memos were not in the frozen tree. The memos are now integrated and the check is re-run in the re-certification | C1 B-1, C3 B4 |
| E-8 | "No claim here is a PASS" / formal-vocabulary use | `COMPLETED`, `HISTORICAL_FAILURE` and `NOT_PROMOTED` were first used in §15 (and in the E-8 row itself), **not** "from §14 onward". No `PASS` misuse was found | C1 check 9; corrected wording **by FC2 N-10** |
| E-9 | "v3 falsifier + verdict slice `55 passed`" | Untracked at the time; the `1028 passed, 2 deselected` figure is corroborated by the v3 ledger (`:59`, `:83`). Both are now reproduced in the certification record. **Environment dependency of the `1028/2/0` figure disclosed at §1** (NB-1) | C1 finding 5 |
| E-10 | Frozen `COORDINATOR_STATE.md` bullet said "Tasks 1–19 are DONE" | Conflicts with the v3 ledger's task table (`:596–622`), which shows Task 15 `PARTIAL (fail-closed)` and Task 18 `PLANNED`. The narrative and commit history supersede the table, and the table is not rewritten. **Discharged at the point of use** (NB-12): §15's `COMPLETED` row now carries the qualifier "with the ledger table's per-task states as recorded" instead of a flat "durably evidenced" claim | C1 finding 6; FC4 R-B; **NB-12** |
| E-11 | "9 stale clauses reconciled" | Overstated. Only the clauses carrying a currently-false **current-state** assertion were annotated (5 bullets) plus the added current-frontier bullet; the remaining items were recorded as findings rather than edited | C1 finding 2 |
| E-12 | `kind: a-note` on S8's `both`→`three` wording | The frozen `COORDINATOR_STATE.md` still reads "both" while enumerating three blockers. Annotated in this revision rather than rewritten | C1 finding 2 |
| E-13 | §5.7 C7a required `git status --porcelain` over the tracked evidence paths to be **empty** | **Unsatisfiable and mis-bound (MB-4).** At C7a the generation's artifacts are necessarily uncommitted, because §5.2 places the single evidence-package commit at C12 — after C7a, C8, C9, C9a, C9b, C10 and C11 — so a correct run can never satisfy the row; and §8 bound the same code to C12 while §5.7 bound it to C7a. **Corrected:** the row is deleted, and `EVIDENCE_NOT_RETAINED` is bound to **exactly one** stage, **C12**, with exactly one meaning (a finished evidence digest cites an artifact whose only home is untracked scratch state). See §5.7.4 | FC2 blocker 1; FC3 N-1; **MB-4** |
| E-14 | §5.3 A14 / §5.7 claimed a pre-build manifest anchor made post-build laundering "impossible" | **Asserted, not delivered (MB-5).** The anchor was "record[ed] … in the run ledger" with no commit or immutability requirement and no disambiguation of which ledger; A17, the other anchor home, was itself a post-build artifact of the C12 package; and A7 was anchored but never post-checked. **Corrected:** the anchors are written to A17 and **committed as the generation's frozen substantive candidate at **C7b** before the build**; A14 is the manifest, not an anchor of itself; C7c post-checks **all five** anchored artifacts (A1, A2, A7, A14, A15) plus A17's own bytes against the immutable commit `S`. See §5.7.2/§5.7.3 | FC2 blocker 2; **MB-5** |
| E-15 | §10 OD-3 recommended `YES / M1`, where M1 was defined as an owner ruling "**superseding** Step D clause 1 for generation B", while §5.7b required clause 1 be **kept** | **Internal authority contradiction (MB-6).** The recommended pair (OD-1(a) + OD-3/M1) could be read as permission to drop the only baseline-relative anti-widening predicate, and no §8 code detected the combination. **Corrected:** §5.7b gains a retention rule and a fail-closed rule; M1 is re-characterised as authorizing **generation B**, retaining/applying clause 1 as B1 under OD-1(a) and superseding only under OD-1(b); §7's Tier 2 becomes conditional on OD-1(b); and `BASELINE_ANCHOR_NOT_APPLIED` is added and bound to C7c (the post-build verification stage) | FC3 blocker 1; **MB-6** |
| E-16 | §5.3 A16 was declared a **load-bearing** baseline **satisfaction** record while §5.5 forbade generation A's baseline digest in generation B except in a field "named for non-satisfaction" | **Internal contradiction (MB-7), introduced by the never-certified generation-2 remediation (A16 count: 0 at `44c33c4b`, 8 at `7be6105d`).** No admissible content specification existed for the artifact carrying the sole baseline-relative predicate. **Corrected:** §5.5 now admits the digest in exactly two modes — the load-bearing A16 (satisfaction/binding record under OD-1(a); supersession/delta record under OD-1(b)) and a non-satisfaction-named field with the delta (A12) — and A16's per-path field sets are specified in §5.3 | FC3 blocker 2; FC2 N-3; **MB-7** |
| E-17 | The design described itself as the generation-1 revision, put generation 2 in the future tense, and stated in §15 that it "survived … two certification generations whose blockers were resolved" | **False self-provenance (MB-2).** The artifact was the generation-2 remediation; generation 2 returned `NOT_CERTIFIED` ×3; and the design never disclosed that its own final revision had never been certified, nor cited the one ledger that said so. **Corrected:** the header, §1, §12 and §15 now carry the full chronological chain through the 2026-09-20 `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED` disposition and this remediation's `NOT_CERTIFIED` status | FC4 B2/B3/B4; FC1 partially; **MB-2** |
| E-18 | `COORDINATOR_STATE.md` asserted "the sha256 of the remediated design revision is recorded in `docs/agent-runs/run-20260919-…/ledger.md`", and the recovery ledger declared `R1-BLOCKER-1` `FIXED` | **Both false (MB-1).** `git grep 6878197d`/`de0e1eba` at `7be6105d` returned no match; that ledger's only 64-hex string was the unrelated `c6e5d058…`; and design `:49` deferred the head to a §14 containing no SHA. **Corrected:** the design states a non-circular, externally owned anchor (blob + sha256 in this run's ledger; introducing commit SHA in this run's closeout) and no surface asserts a record its named location does not contain; the state surface is corrected through the separately owned reconciliation path | FC1 B-1; FC4 B1; **MB-1** |
| E-19 | §1 stated "`1028 passed, 2 deselected, 0 failed`" as a flat measurement | **Environment-dependent (NB-1, FC4 B5).** Reproducible only where the untracked, non-gitignored `.stage-b-build/stage-b-v2-run-config.json` exists; from the tracked tree the suite yields `1026 passed, 2 failed, 2 deselected`. Disclosed inline at §1 | FC2 §3.9; FC4 B5; **NB-1** |
| E-20 | §5.2 C7a, §7 Tier 0, §14.1 G-1 and §5.4 step 8 called the mechanism "**pre-sign**" | **Terminology mismatch (NB-6).** The binding is enforced **after** the build/sign/extract, so the label named a step that does not exist. Corrected to the pre-build freeze (C7a) and the post-build verification (C7c) throughout | FC2 N-6/N-7; FC3 N-2; **NB-6** |
| E-21 | §5.2 claimed "**Every** failure code in the §8 table is bound to a step above, and every step above has at least one code" | **Overstated (NB-3).** §8's V1/V2 rows are self-declared "declared but not step-bound", and `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` / `GENERATION_NAMESPACE_REUSE` / `EVIDENCE_NOT_RETAINED` were bound inconsistently. **Corrected:** the claim now carries the Tier-0 carve-out and every other code is bound to exactly one canonical stage | FC1 NB-1; FC2 N-4; **NB-3** |
| E-22 | §5.4 step 6 listed "a mutated `python_dependency_roots` entry" as a must-diverge control | **A no-op on this host (NB-4):** the governed discovery yields `python_dependency_roots = []`, so an in-place mutation leaves the digest unchanged and would fire `REPRODUCIBILITY_PROOF_VACUOUS` on a correct implementation. Corrected to "an **added** `python_dependency_roots` entry" (channel-level), and the empty-list measurement is stated. Also added: `roots.output` is a **consumed** input on the `--output-root`-omitted path (`stage-b-render-entitlements.py:24`) and is now recorded in A5 | FC2 N-5, FC2 §3.3; **NB-4** |
| E-23 | A4/A5/A8/A9/A15/A16/A17 had no §5.2 creating step, and A7 was anchored but never post-checked | **Artifact-chain gap (NB-5).** Corrected by the A1–A17 creation/ownership/consumption table in §5.3 and by C7c's five-artifact post-check | FC2 N-8; **NB-5** |
| E-24 | §6 asserted that until V1 lands generation B's entitlement evidence "is protected by C7a, C9 and the allowlist (§5.6–§5.7) only" | **False as written (NB-7, escalated).** This design's own §7 states the allowlist logic has **no Tier-0 implementation**, and C9's implemented rule is a four-key **denylist**. **Corrected** in §6: Tier-0 protection is the §5.7 freeze/verification, C9's denylist, and — under OD-1(a) — **B1**; the allowlist closure is declared but **not fireable at Tier 0** | FC3 N-3; **NB-7** |
| E-25 | §5.7c and §7 Tier 0 still described the artifact set as "A1–A15" | Stale after A16/A17 were added. Corrected to **A1–A17** | FC3 OD-W6 |
| E-26 | OD-4's recommendation presupposed OD-1(a); OD-8's Type line called it merely conditional while its own framing correction called it required; OD-1 never stated the clause-1 consequence of each branch; §6 described V2 as the byte-invariance mechanism | Four OD/wording defects. All corrected: OD-4 is now marked conditional on OD-1(a); OD-8 is stated as a **required** decision; OD-1 gains an explicit per-branch clause-1 consequence; §6 assigns byte-invariance to **B1** and V2 to the OD-1(b) supersession record. The OD blocks are also reordered into ascending numeric order (they read OD-1, OD-2, OD-3, OD-8, OD-9, OD-4…OD-7) | FC1 NB-5; FC3 OD-W1/W2/W4/W5/W7/W8 |
| E-27 | §5.4 step 5 still said "**Require**" while §14.1 G-5 claimed it had been re-labelled a confirmation | Partial relabel corrected: step 5 now states explicitly that, on the unchanged renderer, it **cannot fail** — it is a confirmation with a stated narrow value, and C5 already guards the case it would detect | FC2 N-6 |
| E-28 | §5.7b did not state B1's satisfiability preconditions | **Disclosed (FC3 N-4).** B1's byte equality forces generation B to be built from the **canonical controller worktree path** (the four baselined read-only strings), with the default `STAGE_B_BUILD_ROOT` / `STAGE_B_OUTPUT_ROOT` and the currently installed `mpg123 1.33.7` / `zstd 1.5.7_1` Cellar roots. `stage-b-build-app.sh:11` passes `--worktree "$ROOT"`, so building from any other worktree changes the render and fails B1. Stated in §5.7.1 and §5.7.3 | FC3 N-4 |
| E-29 | A11 (`reproducibility-attestation.json`) and A14 (`MANIFEST.sha256`) are producer-authored, and the §5.4 non-vacuity controls are producer self-attestation | **Disclosed (FC1 NB-8, R3 check 10).** No predicate in this design makes them verifier-derived; the §42 tamper-evidence limitation (R1) governs, and A14's own digest is fixed by the immutable C7a freeze commit. Recorded as an explicit residual in §9 | FC1 NB-8; R3 check 10 |
| E-30 | D-4 (plan `:71`'s dangling "(Task 3 step 7)" cross-reference) was recorded but assigned to no tier and no OD | **Disposition recorded (NB-14):** `PARKED_BY_DISCLOSURE` — the frozen revision-9 plan is not rewritten by this turn, and Global Constraint 2's requirement stands on its own text, so no repair is available or needed inside this turn's authority | FC1 NB-6; **NB-14** |
| E-31 | `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` remains at its 2026-09-13 reconciliation and describes no part of the Gate-0 Stage-B v3 state | **PARKED (NB-15):** `STATE_MAINTENANCE_PROTOCOL.md` §2 assigns that surface to an **independent reconciliation owner**, and it is outside this turn's authorized write scope. Reported, not edited | FC4 §8; **NB-15** |
| E-32 | Duplicate heading "What explicitly does NOT happen" at both §5.7c and §5.8 | Corrected: §5.7c is retitled "Tier-0 honesty — what the unchanged tools cannot enforce"; §5.8 keeps the original heading | FC3 N-7; **NB-13** |
| E-33 | The first draft of this remediation's lifecycle text required **A17 to record a digest of its own bytes** (§5.3 A17) and required **`S`'s SHA to be recorded in A12/A16**, whose pre-build portions are committed *inside* `S` | **Unsatisfiable self-reference — the MB-1 defect class, caught by the parent's own post-edit review before commit.** A file cannot contain the hash of the commit that contains it, and a file cannot contain its own hash. **Corrected:** A17 records the digests of A1, A2, A7, A14, A15 only, and is verified by **direct byte comparison** against `git cat-file -p S:<A17>` at C7c; `S`'s SHA is recorded **only** in the run ledger and in A12/A16's **post-build** portions committed in `E`; and §5.7.2 states the general rule that no artifact may record the hash of the commit that contains it | **parent review (RD-7)** |

---

## 14. Remediation records

Three remediation generations are recorded here. **§14.1 and §14.2 are preserved as history and are
not rewritten**; §14.3 is this revision's own record and is the authoritative disposition of the
2026-09-20 final-certification feedback. The blocker/comment **IDs `MB-1…MB-7` and `NB-1…NB-15` are
defined by** `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/closeout.md`
(and nowhere else); this document cites those IDs but is not their definitional home.

### 14.1 Certification-generation-1 remediation record (preserved)

| Blocker | Raised by | Resolution |
|---|---|---|
| B-1/B4 — cited lane memos absent from the frozen tree; ledger's "paths exist 15/15" false | C1, C3 | **FIXED** — all nine memos (six discovery + three certification) were integrated into the controller branch under the run's `lanes/` directory; E-7 records the prior false check |
| B-2 — V1/V2 declared required but granted by no owner decision, and arguably excluded by OD-3 | C1 | **FIXED** — §6 states the layer distinction explicitly; OD-3 gains a scope clarification; **OD-8** is added as the explicit grant-or-decline decision |
| B1 (C3) — declared strengthenings/guards existed only as §8 failure codes, unbound to any step or artifact | C3 | **FIXED** — §5.2 gained C7a/C9a/C9b and explicit codes; §8 is fully bound step-by-step; §5.6 defines the allowlist; §5.7 defines the binding |
| B2 (C3) — V1 has no host surface; the measured bundle has no durable home, violating §5.1 | C3 | **FIXED as disclosure + decision** — §6 discloses the missing host surface; §9 R9/R10 record both; **OD-9** is added; generation-B wording is corrected to not claim V1 protection |
| B3 (C3) — C9's allowlist undefined and the generation-B discovery argv unspecified, so read-scope widening is undetectable | C3 | **FIXED** — §5.6 defines the permitted/forbidden key sets with allowlist (not denylist) closure; A5 records the exact discovery/rendering argv and the output-root source |
| B5 (C3) — Tier 0's `BASELINE_INPUT_EXISTS` is unenforceable by the unchanged tools | C3 | **FIXED** — §5.7c states the measured limitation (no `O_EXCL`; `set -C` does not stop a child process's own write), re-scopes the property as procedural at Tier 0 and machine-enforced only at Tier 1, and corrects §7 |
| G-1 (C2, highest) — §5 never bound the **signed** entitlement bytes to the frozen render, while `stage-b-build-app.sh:11–12` re-renders into the signed path immediately before `codesign` | C2 | **FIXED** — a normative C7a byte binding (`SIGNING_ENTITLEMENTS_NOT_FROZEN`) was added in §5.2/§5.7, with the A2↔A3 parsed-equality relation made explicit and §7's Tier-0 sufficiency claim corrected. **Its enforcement point was mislabelled "pre-sign"; this revision restates it as C7a (pre-build) + C7c (post-build) — NB-6, §14.3** |
| G-2 (C2) — two-way §5.2↔§8 mismatch; absent roots render as if present with no diagnostic | C2 | **FIXED** — C9a + `PINNED_ENTITLEMENT_ROOT_ABSENT`; §8 rows bound to steps; `MANIFEST_INCOMPLETE`, `PROVENANCE_INCOMPLETE`, `GENERATION_IDENTITY_ALREADY_EXISTS`, `EVIDENCE_PACKAGE_*`, `TARGET_SAFETY_STATE_NOT_VALIDATED` all bound. **The blanket two-way claim was still false — NB-3, §14.3** |
| G-3 (C2) — `set -C`/`O_EXCL` ineffective | C2, C3 | **FIXED** — see B5 row above |
| G-4 (C2) — the negative control was unspecified and would misfire on an unread-field perturbation | C2 | **FIXED** — §5.4 step 6 specifies effective-field perturbations that **must** diverge and unread-field perturbations that **must not**. **One of the four effective-field rows was a no-op on this host — NB-4, §14.3** |
| G-5 (C2) — §5.4 step 5 is structurally incapable of failing | C2 | **PARTIALLY FIXED, now completed (O-1).** The label was changed but "**Require**" was left unqualified while this row claimed a relabel. §5.4 step 5 now states explicitly that it **cannot fail** on the unchanged renderer and is retained only as a confirmation with a stated narrow value |
| G-6 (C2) — a differing CLI `--output-root` is silently accepted | C2 | **FIXED** — bound to C5 `OUTPUT_ROOT_SOURCE_CONFLICT` and recorded in A5 |
| G-7 (C2) — no predicate pins the re-render interpreter / `plistlib` version | C2 | **FIXED** — A6/A7 record interpreter identity and tool-source blobs; the re-render is bound to the frozen `tool-source-identity.json` |
| G-8 (C2) — C12's "frozen substantive candidate" undefined under Tier 0 | C2 | **FIXED and made concrete (MB-5)** — the phrase is now resolved by an actual step: the pre-build anchor commit `S` (§5.2 C7b) **is** generation B's frozen substantive candidate, and the single evidence-package commit `E` (C12) has `S` as its direct parent |
| Citation imprecision, "9 entries", `hosts_digest` attribution, `:75` vs `:117`, plan line drift, plan rev 1–3 under-claim | C2 | **PARTIALLY FIXED** — §13 E-1…E-6. **E-5's own replacement claim was still inaccurate; corrected by MB-3 (E-5, §14.3), and E-2/E-10 were not propagated to the body (NB-2/NB-12)** |
| "9 stale clauses reconciled" overstated; S8/S9 not annotated | C1 | **FIXED** — §13 E-11/E-12; `COORDINATOR_STATE.md` annotated for S8 and the current-head/diagnostic-pointer items. **§3 finding 13 still read "9 clauses" — NB-10, now reconciled in place** |
| Design author reconciled the global state surface it also authors (process concern) | C1 check 8(d) | **RECORDED, NOT SELF-CLEARED** — `STATE_MAINTENANCE_PROTOCOL.md` reserves global current-state updates for an independent reconciliation agent. The annotation is history-preserving (no deletions) and the design's status is stated as a **claim requiring independent approval**, not an attested state. **This revision is accompanied by a separately owned, independently verified state-reconciliation lane (§14.4)** |
| `01_CURRENT_STATE_AND_HANDOFF.md` has no Stage-B/C² content | E §8.2 | **PARKED** — out of this turn's authorized write scope; carried as residual **R14** (NB-15) |

### 14.2 Certification-generation-2 remediation record (preserved; produced the never-certified `7be6105d`)

Certification generation 2 reviewed `44c33c4b…` and returned **`NOT_CERTIFIED` ×3**. Its union of
blockers and the resolution applied is recorded in
`docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md:195–213`. In
summary, and with the outcome this revision now corrects:

| Blocker | Raised by | Resolution applied in `7be6105d` |
|---|---|---|
| C7a-B1 — C7a pointed `STAGE_B_ENTITLEMENTS` at the tracked A2, which `stage-b-build-app.sh:12` re-renders **into** before signing | R2 B-1, R3 B-1 | **FIXED and STRENGTHENED** — §5.7 prohibits pointing the build at tracked A1/A2; ephemeral scratch copies required |
| R2-B2 — §5.4 stated no byte-equality obligation for renders #1–#3 against A2 | R2 B-2 | **FIXED** — §5.4 steps 3/4/5 now require `bytes(render N) == A2` |
| R2-B1(c) — `manifest[A2]` had no immutability anchor before the build | R2 B-1(c) | **INTENDED FIX, NOT DELIVERED** — "anchored in the run ledger" with no commit or immutability requirement; this is **MB-5**, corrected in §14.3 |
| R3-B2 — OD-3/M1 removed a satisfiable baseline-identity predicate while V2 was an unbounded value in the non-load-bearing `generation.json` | R3 B-2 | **PARTIALLY FIXED** — the B1 pass condition and A16 were added, but OD-3/M1's "superseding" wording survived and A16 contradicted §5.5; these are **MB-6** and **MB-7**, corrected in §14.3 |
| R1-BLOCKER-1 — the frozen post-remediation head was recorded nowhere while two surfaces asserted it was | R1 | **NOT FIXED — FALSELY MARKED `FIXED`** (recovery ledger `:203`). The remediated design revision has **no** integrity anchor anywhere, and `COORDINATOR_STATE.md:58` asserts one exists. This is **MB-1**; corrected in §14.3 and §14.4 |
| R1 E-5 false ("revisions 1–3") | R1 NC-2 | **FIXED in §13 E-5 only** — the body (§2.4) was left contradicting it. This is **MB-3**; corrected in §14.3 |
| `parent-verification.md` said 9 read-only entries where the measurement is 8 | R1 NC-14 | **FIXED** (annotated with the measured count) |
| `COORDINATOR_STATE.md` OD-set count, line count, lane registry | R1 NC-10/NC-3, R3 N-9 | **FIXED** |
| C² §16/§27.4 cited as support for the two-generation model | R1 check 8 | **WITHDRAWN** — replaced with §26/§47.2 (design §4) |
| OD-8 framing understated; `ENTITLEMENT_ALLOWLIST_VIOLATION` assigned to no tier; §8 over-claimed step-binding | R1 NC-8/NC-6, R3 N-2/N-8 | **PARTIALLY FIXED** — the allowlist code was assigned to Tier 1 and OD-8 restated as required, but §6 then claimed allowlist protection it does not have, and the §8 caveat was not applied to the allowlist row. These are **NB-7** and **NB-3**; corrected in §14.3 |

**Certification status of `7be6105d` — the disclosure this record corrects.** Remediation generation 2
was **never submitted to a certifier**, because the protocol's two-remediation-generation budget was
exhausted and two of its fixes materially changed normative content. That fact was disclosed only in
the recovery ledger (`:214–227`) and was **not reachable from the design** — the defect this revision
fixes as **MB-2**.

### 14.3 Final-certification remediation record — **this revision** (remediation generation 3)

The 2026-09-20 final certification of `7be6105d` returned
`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED` (FC1/FC2/FC3 `NOT_CERTIFIED`, FC4
`STATE_RECONCILIATION_NOT_ATTESTED`, parent check `FAIL`). Its primary evidence lives in that run's
`closeout.md`, `ledger.md` and `lanes/FC*.md`. **Every reported finding was re-verified against the
repository from the frozen wave base `9c3fea78…` before any change was made**; nothing was applied on
the reviewer's word alone.

#### Material blockers MB-1…MB-7

| ID | Root cause (verified) | Disposition in this revision |
|---|---|---|
| **MB-1** | The generation-2 fix for R1-BLOCKER-1 replaced one unrecorded anchor with an assertion that a *different* location records it, and that location does not. Verified: `git grep 6878197d`/`de0e1eba` at `7be6105d` → no match; the named ledger's only 64-hex string is the unrelated `c6e5d058…`; design `:49` deferred the head to a §14 containing no SHA; the recovery ledger `:203` declares `R1-BLOCKER-1` `FIXED`. A third defect: `958fc4f6` was called "the design snapshot anchor" but is a different, 580-line revision | **FIXED.** §14.3 defines one authoritative, **non-circular** anchor owner: the remediation run ledger records the design's git blob, sha256 and line count; the remediation closeout records the introducing commit SHA (a commit cannot name itself). The design asserts **no** self-hash and **no** unrecorded SHA. The header, §1 and §12 carry the truthful provenance chain. `COORDINATOR_STATE.md` is corrected through the separately owned reconciliation path (§14.4). The historical recovery ledger is **not** edited; the supersession of its `:203` claim is recorded forward in the remediation ledger |
| **MB-2** | The design's self-description was never advanced past generation 1, generation 2 was narrated in the future tense, and the never-certified status of the final revision was recorded only in a ledger the design never cites | **FIXED.** Header, §1, §12 and §15 now carry the **full chronological chain** — gen-1, gen-1 remediation, **gen-2 `NOT_CERTIFIED` ×3**, gen-2 remediation (`7be6105d`, never certified), **2026-09-20 final certification `NOT_CERTIFIED`**, and this remediation (`NOT_CERTIFIED`, awaiting re-certification). The design cites both the recovery ledger and the final-certification closeout. The word "survived" is removed from §15 and replaced by the actual verdicts |
| **MB-3** | §2.4's stated tracked corroboration for OD-1(a) was contradicted by the plan revisions it cited and by the design's own §13 E-5: "revisions 1–3" is false (revision 1 has no baseline row); "revision 9 dropped that qualifier" is false (revision 4 did); and the revision-2/3 **extraction** row that would actually corroborate the reading was omitted | **FIXED.** §2.4 now records the actual plan history (rev-1 none; rev-2/3 **two** rows with the "(identical to the rendered policy)" annotation, i.e. a **conflation**; qualifier and extraction row dropped at **revision 4**), states that the plan rows are **secondary** corroboration, and identifies the **v2-receipt provenance chain** (`macos-stage-b-c2-v2-receipt.md:54–59`, `:75`, `:117`) as the **stronger primary basis**. E-5 is corrected to match. **OD-1(a)'s conclusion itself is unchanged and remains the owner's decision** |
| **MB-4** | `EVIDENCE_NOT_RETAINED` was bound to a C7a `git status --porcelain` condition that a correct run can never satisfy (the single package commit is C12, later), and §8 bound the same code to C12 while §5.7 bound it to C7a. Root cause shared with MB-5: the generation's only commit was placed **after** the build | **FIXED.** The `git status` row is **deleted**. `EVIDENCE_NOT_RETAINED` now has exactly **one** canonical stage (**C12**) and exactly **one** meaning: a **path-provenance audit** of the finished package (no digest may name an artifact whose bytes live only outside `E`'s tree). §5.1 clause 2 is re-founded onto that meaning, §5.2's C12 row now lists the code, §8 carries the single binding, and §8's one-line gloss is replaced by the audit's definition. **No condition anywhere requires a clean tracked tree.** §5.2's blanket two-way claim gains its Tier-0 carve-out (also NB-3) |
| **MB-5** | The pre-build anchor's anti-laundering property was asserted, not delivered: the anchor was mutable in-tree ledger text with no commit requirement, "the run ledger" was ambiguous, the alternative home A17 was itself a post-build artifact, and A7 was anchored but never post-checked | **FIXED.** A **pre-build anchor commit `S`** (new step C7b) commits A17 and the frozen inputs before any build or sign; `S` **is** generation B's frozen substantive candidate, so C12's "one evidence-package commit whose direct parent is the frozen substantive candidate" is preserved **verbatim** (`E`'s direct parent is `S`). Immutability is by content addressing, so a post-build rewrite of A1/A2/A7/A14/A15/A17 is detected at **C7c** (`FROZEN_EVIDENCE_MUTATED_BY_BUILD`). The C7c re-check set is **exactly** A17's anchor set **plus A17 itself**, so A7 is no longer anchored-but-inert. A14's contradictory scope ("every artifact's digest" vs a pre-build anchor) is resolved: A14 is the **frozen-input** manifest, and A11 carries the post-build `package_digests` (RD-2). `A1–A17` creation/ownership/consumption is now tabulated (also NB-5) |
| **MB-6** | OD-3's recommended mechanism M1 was defined as an owner ruling "**superseding** Step D clause 1", while §5.7b required clause 1 be **kept** under OD-1(a); §7's Tier 2 required re-anchoring unconditionally; and no failure code covered "OD-1(a) selected while B1 is not applied". By the design's own words B1 is the **only** baseline-relative anti-widening detector, so the recommended pair could be read as permission to discard it | **FIXED.** §5.7b gains a normative **retention rule** and a normative **fail-closed rule**; B1 is stated as the **authoritative** baseline-relative predicate, with generation-local byte reproducibility explicitly **strictly weaker** and never an admissible clause-1 satisfier under OD-1(a). **M1 is re-characterised as authorizing generation B**, retaining/applying clause 1 as B1 under OD-1(a) and superseding only under OD-1(b); M2 is re-worded to match; OD-3's "Does not authorize" list now explicitly forbids dropping B1 unless OD-1(b) is selected; **§7 Tier 2's re-anchoring is conditional on OD-1(b)**; and the new code **`BASELINE_ANCHOR_NOT_APPLIED`** is bound to **C7c** and consumes A16, so `OD-1(a) + OD-3/M1` cannot be read as authority to discard B1. **OD-1 itself remains undecided** |
| **MB-7** | The newly added load-bearing A16 was a baseline **satisfaction** record, while §5.5 forbade generation A's baseline digest in generation B except in a field "named for non-satisfaction" — so no admissible content specification existed for the artifact carrying the sole baseline-relative predicate. Introduced by the never-certified generation-2 remediation | **FIXED.** §5.5 now admits the digest in **exactly two** modes — the load-bearing **A16** (a satisfaction/binding record under OD-1(a); a supersession/delta record under OD-1(b)) and a **non-satisfaction-named field carrying the owner-visible delta** (A12) — and keeps the non-satisfaction naming discipline for **every other** occurrence. A16's content is specified **per OD path** with **disjoint field sets** selected by an explicit `od_1_reading`/`step_d_clause_1_disposition` discriminator, so **no single field changes meaning by branch**. A16 is now consumed by `BASELINE_ANCHOR_NOT_APPLIED` (closing the "no consuming predicate" gap) and given a creating step (C7b pre-build portion, C7c result) |

**Dependency structure (verified, not assumed).** MB-1 and MB-2 are one provenance defect with two
faces and are fixed in one header/§12/§14/§15 pass; MB-3 is a precondition for MB-6 being decidable by
the owner (the OD-1 instrument must not rest on a contradicted passage); MB-4 and MB-5 share a single
root cause (the late sole commit) and are fixed by one lifecycle change; MB-6 and MB-7 are coupled
because MB-6's A16 routing is only admissible once §5.5 is rewritten. The three-group classification
(`MB-1/2/3` provenance/state · `MB-4/5` evidence lifecycle · `MB-6/7` authority semantics) is
**confirmed as a primary assignment but not as a partition** — the lifecycle↔authority seam is real
(see RD-1), and NB-7 is materially adjacent to MB-6 rather than orthogonal to it.

#### Non-blocking comments NB-1…NB-15 (as defined by the final-certification closeout)

| ID | Disposition | Where / why |
|---|---|---|
| NB-1 | **FIX_NOW** | §1 now discloses the `1028/2/0` figure's dependence on untracked, non-gitignored `.stage-b-build/stage-b-v2-run-config.json`, states the clean-tree result (`1026 passed, 2 failed, 2 deselected`), and records it as a **self-violation of §5.1** rather than an environment quirk |
| NB-2 | **FIX_NOW** | §2.3 no longer claims `host-discovery.json` carries the bundle id or `hosts_digest`; §13 E-2 is cited inline |
| NB-3 | **FIX_NOW** | §5.2's two-way correspondence claim now carries the four-entry Tier-0 carve-out, and every other code is bound to exactly one canonical stage. R-B found the mismatch was **understated**: seven §8 codes were absent from §5.2, not six |
| NB-4 | **FIX_NOW** | §5.4 step 6's third control is now "an **added** `python_dependency_roots` entry" with the empty-list measurement stated, and `roots.output` is recorded in A5 (also O-4) |
| NB-5 | **FIX_NOW** | The A1–A17 creation/ownership/consumption table in §5.3 closes it; A7 is now post-checked at C7c, and A6/A7/A10/A11/A13 have named creating steps |
| NB-6 | **FIX_NOW** | All five "pre-sign" occurrences are corrected. C7a is the pre-build render-side binding; the enforcement point is **C7c (post-build)**; §14.1 G-1 and §7 Tier 0 are restated to match |
| NB-7 | **FIX_NOW** | §8's allowlist row now carries the Tier-0 "declared but not fireable" caveat, **and** §6's false claim that generation B is "protected by C7a, C9 and the allowlist" is corrected to C7a/C7c + C9's denylist + (under OD-1(a)) B1. §5.6's key-only/value-unconstrained scope is disclosed; **no value-level predicate was added** (that would duplicate B1 and constitute new architecture) |
| NB-8 | **FIX_NOW** + framing correction | §5.7.1 names all four environment variables, and states the two consequences the closeout's "(fail-closed; disclosed via R10/OD-9)" framing did not: the procedure as previously written destroys the **only baseline-derivable bundle**, and B1's three preconditions must be satisfied together (RD-1) |
| NB-9 | **FIX_NOW** | §1 cites the `COORDINATOR_STATE.md` maturity bullet **by content**, with the `:13`→`:22` drift recorded; the citation is no longer a line number that can move |
| NB-10 | **FIX_NOW** | §3 finding 13 now reconciles "9 clauses" in place against §13 E-11 (5 annotated bullets + 1), not only in E-11 |
| NB-11 | **FIX_NOW (split into two)** | §1 cites **v3 ledger `:339–341`** for the plan authorization (not plan `:11`, which is the **Spec** line); §2.2 now cites the **owner ruling** (v3 ledger `:237–245`) for literal byte invariance, since spec §28 states the mode/unchanged-renderer invariance property, not literal non-substitutability |
| NB-12 | **FIX_NOW (split into two)** | §15's `COMPLETED` row now carries the promised qualifier "with the ledger table's per-task states as recorded" instead of a flat claim (E-10 discharged at the point of use). The `COORDINATOR_STATE.md:29` half is routed to the independent state-reconciliation lane (§14.4) |
| NB-13 | **FIX_NOW** | §5.7c is retitled "Tier-0 honesty — what the unchanged tools cannot enforce"; the duplicate heading is gone |
| NB-14 | **FIX_NOW** | D-4 now has an explicit disposition: `PARKED_BY_DISCLOSURE` (residual **R13**) — the frozen revision-9 plan is not rewritten, and Global Constraint 2's requirement stands on its own text |
| NB-15 | **PARK_WITH_REASON** | `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` is an **independent** reconciliation surface under `STATE_MAINTENANCE_PROTOCOL.md` §2 and is outside this turn's authorized write scope. Carried as residual **R14** with an explicit owner-handoff obligation |

#### Additional comments the final-certification closeout's "union, deduplicated" did not include

The closeout's NB list was presented as a deduplicated union but **omitted at least six lane comments**
(R-D W-3). They are dispositioned here so that no reported finding is left without a disposition.

| ID | Source | Disposition |
|---|---|---|
| O-1 | FC2 `N-6` — §5.4 step 5 still said "**Require**" while §14.1 G-5 claimed a relabel | **FIX_NOW** — step 5 now states it **cannot fail** on the unchanged renderer; §14.1's G-5 row is corrected to "partially fixed, now completed" |
| O-2 | FC3 `N-5` — A16's "load-bearing" status had no consuming predicate and no enumerated §27-rule-4 binding | **FIX_NOW** — A16 is consumed by `BASELINE_ANCHOR_NOT_APPLIED` at C7c and given a creating step; §5.5 states the consistency obligation its `od_1_reading` must satisfy |
| O-3 | FC3 `N-4` — B1's satisfiability preconditions (canonical worktree path, `STAGE_B_BUILD_ROOT`, `STAGE_B_OUTPUT_ROOT`) were undisclosed | **FIX_NOW** — stated in §5.7.1 and §5.7.3; this is also RD-1, the strongest predicted re-certification blocker |
| O-4 | FC2 §3.3/§3.7 — the renderer reads `roots.output` when `--output-root` is omitted, so it is a **consumed** input absent from A5 and from the step-6 control lists | **FIX_NOW** — `roots.output` is now named in A5's content, in C5's action, and in §5.4 steps 4 and 6 |
| O-5 | FC1 `NB-5` — OD-4's recommendation presupposes OD-1(a) but OD-4 was presented as a standalone A/B | **FIX_NOW** — OD-4 now states it is **conditional on OD-1(a)** and how to re-read it under OD-1(b) |
| O-6 | FC1 `NB-8` — A14's and A11's producer self-attestation was undisclosed in §6/§9 | **FIX_NOW (disclosure)** — residual **R12** added: A14's immutability is commit-fixed but its **content**, and A11's control/`package_digests` records, remain producer-authored |
| O-7 | FC1 `NB-7` — the "mis-stated scope" phrasing of `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE` | **DISCLOSE_ONLY** — the token itself is accurate about the render input; what was mis-stated is the ledger's interpretation of which artifact the baseline digest came from. Rewriting would re-litigate a historical token that §15 keeps as `BLOCKED` |
| O-8 | FC3 `N-6` — OD-6's "Tier 0 first" did not name the consequence that accepted security-blocking finding D-2 remains open | **FIX_NOW** — OD-6 now states that Tier 0 leaves `C07` caller-supplied and the §5.6 allowlist unimplemented |

#### New findings raised by this remediation's own lanes and by the parent's post-edit self-review (no closeout ID)

These surfaced during the re-verification wave and during the parent's own review of the draft
remediation. They are dispositioned rather than deferred, because each is a prerequisite for the MB
fixes being certifiable (`RD-7` was found by the parent, not by a lane, and is recorded here for the
same completeness reason).

| ID | Finding | Disposition |
|---|---|---|
| **RD-1** | **B1's preconditions were undisclosed, and the obvious NB-8 fix makes B1 unsatisfiable.** Protecting the pre-existing bundle by moving only `STAGE_B_BUILD_ROOT` to scratch makes `STAGE_B_OUTPUT_ROOT` default to `<scratch>/output`, changing the read-write entitlement entry → B1 fails. Invoking the build from a scratch repository copy changes `roots.worktree`/`roots.worktree_src` → B1 fails | **FIX_NOW** — §5.7.1 now states all three requirements together (scratch `STAGE_B_BUILD_ROOT` **and** `STAGE_B_OUTPUT_ROOT` = the canonical recorded output root **and** the canonical script copy) and states that satisfying only the first falsifies B1. NB-8 and MB-6 are thus one edit, not two |
| **RD-2** | **A14's scope was contradictory**: C4 said "all captured inputs", A14 said "every artifact's digest", and the pre-build anchor row required `sha256(A14)` pre-build — impossible for post-build artifacts, and leaving them no manifest home either way | **FIX_NOW** — A14 is defined as the **frozen-input** manifest (immutable after C7b), and A11 carries the post-build `package_digests`. C4's action and §5.4 step 1 are stated consistently |
| **RD-3** | **Three `C` numbering vocabularies collide**, and the design disambiguated only two of them: its own capture steps `C1–C12`/`C7a`/`C7b`/`C7c`, the v3 ordered-walk predicates `C1–C16` (where spec `C7` = proxy contamination), and the target-safety ruleset ids `C01–C08`. Whether OD-3's "v3 predicates" exclusion reaches the capture steps was therefore a **grant-boundary** ambiguity | **FIX_NOW** — §5.2 now carries an explicit three-vocabulary table stating that the capture steps are a local design vocabulary, are not predicate steps, and are not reached by OD-3's exclusion |
| **RD-4** | **§5.1 would lose its only working check if MB-4 were repaired by deletion alone** | **FIX_NOW** — `EVIDENCE_NOT_RETAINED` is given a new, positive, falsifiable **path-provenance** meaning at C12 (§5.7.4) before the old row is removed, so §5.1 clause 2 remains enforced |
| **RD-5** | **The remediated design existed only as an uncommitted working-tree edit**, so no certifier could bind to it and its self-claimed anchor was in the MB-1 shape | **FIX_NOW (process)** — the design is committed together with this run's ledger, and the design's blob + sha256 + introducing commit SHA are recorded in the ledger/closeout (not in the design). That commit SHA is the frozen subject for any future certifier |
| **RD-6** | **§15's `PASS`-accounting sentence was a false enumeration**: it claimed the only `PASS` strings were the secret-scan quotation and the negative statement, but the file contains nine occurrences on seven lines, including the ledger's "PASS (15/15)" quotation and "no Stage-B `PASS`" | **FIX_NOW** — §15's sentence is replaced with an accurate enumeration |
| **RD-7** | **Self-referential anchor claims in the first draft of the new lifecycle text**: A17 was required to digest its own bytes, and `S`'s SHA was required in A12/A16 whose `S`-committed portions live inside `S`. Both are unsatisfiable — the same defect class as MB-1 | **FIX_NOW (parent-found before commit)** — A17 records no self-digest and is verified by direct byte comparison against the commit object; `S`'s SHA is recorded only in the run ledger and in A12/A16's post-build portions committed in `E`; and §5.7.2 states the general rule. Recorded as §13 E-33 |

#### What this revision explicitly does **not** claim

- It is **not certified**. No certifier has read any of the material above.
- It does **not** decide `OD-1`; both branches are made unambiguous, not chosen.
- It does **not** repair D-4, the historical ledgers/memos/closeout, or the global project handoff —
  those are recorded as residuals R13/R14 and routed to their owners.
- It does **not** remove B1, V1, V2, A14, A16 or the C7a scratch-copy procedure as design elements.
  Only their **specification** was corrected; deleting any of them to make a comment disappear would be
  the weakening this remediation exists to prevent.

### 14.4 Process notes for this revision

- **Independent state reconciliation.** The previous revision was faulted (FC4, MB-1) for the design
  author also annotating the global Gate-0 state surface. This revision does **not** self-attest that
  surface: `docs/gates/gate0/COORDINATOR_STATE.md` is edited by a separate, exclusive-ownership
  `CANDIDATE_WRITE` lane whose candidate the coordinator then independently verified or rejected. The
  reconciliation remains **history-preserving** (nothing deleted; the pre-existing non-empty lines all
  survive), and every correction is a forward annotation.
- **Historical records are not rewritten.** The `run-20260915` ledger, the `run-20260919` recovery
  ledger and lane memos, and the `run-20260920` final-certification ledger/memos/closeout are all
  **byte-unchanged** by this revision. Where a historical claim is now known to be wrong, the
  correction is recorded **forward** in this run's ledger and in this record — notably the recovery
  ledger's `:203` `R1-BLOCKER-1 = FIXED` claim, whose supersession is recorded in the remediation
  ledger rather than by editing that ledger.
- **Frozen authority surfaces are byte-unchanged.** The C² specification, the revision-9 plan,
  `CANONICAL_CONTRACTS.md`, all runtime source, scripts, tests and schemas, and canonical `main` are
  unmodified by this remediation.
- **No live activity.** No Stage-B probe, provider/network request, model download, dependency install,
  protected media access, entitlement/signing change, or Gate promotion occurred.

---

## 15. Standing

**Design status:** `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_REMEDIATION_READY_FOR_RECERTIFICATION` —
**`NOT_CERTIFIED`**. The remediation of the 2026-09-20 final-certification blockers is complete in
document; no certifier has reviewed it, and an independent certification pass is required before this
status may be treated as certified or as an attested state. The design still stops at design approval.

**Open, security-relevant condition carried by this status:** generation B's **Step D clause 1
disposition is reading-dependent** — under **OD-1(a)** it is **retained and applied** as B1 (§5.7b);
under **OD-1(b)** it is superseded only by an explicit owner authorization recorded in A16 with the
owner-visible delta and the V2 guard. No sentence in this document makes clause 1 removal the default
under either reading, and under OD-1(a) a missing/ineffective B1 fails closed as
`BASELINE_ANCHOR_NOT_APPLIED`.

**Formal-state vocabulary used in this document:**

| Term | Where it applies |
|---|---|
| `HISTORICAL_FAILURE` | Generation A: the 2026-09-15 pre-live generation, terminal at `GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`, preserved as failed and never rewritten |
| `COMPLETED` | Tasks 1–19 of the v3 plan (**with the v3 ledger table's per-task states as recorded** — that table shows Task 15 `PARTIAL (fail-closed)` and Task 18 `PLANNED`, which the ledger's own narrative supersedes; the qualifier is carried here per NB-12), and the twelve lanes of the 2026-09-19 run |
| `NOT_EXECUTED` | The live v3 Stage-B signed probe; the `--run-signed-app` nodes (2 deselected); generation A's Step-M commit; generation B in its entirety |
| `NOT_OBSERVED` | Every item in §11 |
| `BLOCKED` | **Generation A:** Step D under the owner's literal byte-invariance ruling as the ledger scoped it; the historical render-input reconstruction. **Generation B:** nothing is `BLOCKED` by this design — its clause-1 disposition is conditional on OD-1 (see `RETAINED_APPLIED` / `SUPERSEDED_BY_OWNER_AUTHORIZATION`) and it remains `NOT_EXECUTED` |
| `RETAINED_APPLIED` | Generation B's Step D clause 1 under **OD-1(a)**: the baseline predicate `c6e5d058…` is carried and **satisfied** by **B1** (§5.7b), recorded in the load-bearing A16; not superseded, not re-anchored |
| `SUPERSEDED_BY_OWNER_AUTHORIZATION` | Generation B's Step D clause 1 under **OD-1(b)**: the baseline predicate may be replaced **only** by an explicit owner authorization recorded in A16 with the owner-visible delta and the V2 guard — never by silence, by generation-local byte reproducibility, or by an OD-3/M1 grant read alone |
| `NOT_PROMOTED` | Gate-0 status: no promotion, no Stage-B `PASS`, no `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, Stage B `NEEDS_WORK`, `C12 = NOT_OBSERVED` |

**`PASS` accounting (corrected — RD-6).** No `PASS` is **claimed** for Gate 0, Stage B, this design, or
any generation. The literal `PASS` string nevertheless occurs in this document, and an earlier revision
described that occurrence set inaccurately (it asserted that only two roles existed). The accurate
enumeration is:

1. **negative statements** — "No claim here is a `PASS`" (§0's evidence-discipline note, quoted again
   in §13 E-8) and "no Stage-B `PASS`" (this section's `NOT_PROMOTED` row);
2. **quotations of other artifacts' historical results** — the workspace verifier's
   `PASS high-confidence secret scan` line (§1) and §13 E-7's quoted ledger check `PASS (15/15)`; and
3. **this accounting paragraph itself, and the §14.3 RD-6 row that records the correction.**

There is no other `PASS` string, and none of the above is a claim about Gate 0.

This document stops at design approval. It does not create an implementation plan, does not authorize
implementation, does not execute the live probe, and does not promote Gate 0. The preferred shape in
§4 is the **tested outcome** of this analysis, not a predetermined verdict. **Its certification
history is: generation 1 `CERTIFIED_WITH_COMMENTS`/`NOT_CERTIFIED`/`NOT_CERTIFIED`; generation 2
`NOT_CERTIFIED` ×3; the 2026-09-20 final certification of its predecessor
`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`; and this revision `NOT_CERTIFIED`.** Two
remediation generations resolved the blockers those waves raised, without relaxing any security
predicate — but resolving a blocker is not certification, and this revision does not claim to have
survived anything.
