# LANE C — Reproducibility lifecycle (architecture-reset review)

**STATUS: COMPLETE** · **VERDICT: the one-way lifecycle hypothesis is correct and is *contradicted* by
the current design's pre-build manifest — dropping A17, re-scoping A14 to a post-build result manifest,
making A16 result-only and A12 single-write, and adding two mechanical invariants (closed anchor set,
additive-child `E`) removes the MC-1/MC-2 defect class without a new stage, a new predicate or an
OD-1…OD-9 decision.**

---

## 0. Mandatory isolation preflight (recorded before substantive reading or writing)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gear/LANE-C
branch=agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-C
base_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
head_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-C-reproducibility-lifecycle.md
```

`head_sha == base_sha` at preflight; branch is not `main`. **Preflight PASS.** (`head_sha` above is the
pre-work value; the post-memo-commit value is reported to the parent in the handoff.)

| Command | Observed |
|---|---|
| `git -C <worktree> rev-parse --abbrev-ref HEAD` | `agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-C` |
| `git -C <worktree> rev-parse HEAD` | `8e3ba69b66905c05038dc3c2710bc42315898dfb` |
| `git -C <worktree> status --porcelain` | empty at start |
| `git -C <repo> rev-parse --show-toplevel` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| `git -C <repo> rev-parse origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` |

### 0.1 Identity / model

Run `run-20260920-gate0-recovery-evidence-architecture-reset`, lane
`LANE-C-reproducibility-lifecycle`. Declared model `deepseek-flash`, declared reasoning `high`;
architecture/reproducibility-lifecycle work requires `high` per `AGENTS.md` rule 21. Contract declared
`high`; the harness exposes only a session-level reasoning default, so the **effective** value is
`NOT_OBSERVED` from inside this lane (`R-B §15` records the same limitation). No escalation is required:
the work is at the assigned depth. **No nested delegation** was performed; no subagents were spawned.

### 0.2 Scope and write compliance

READ: the frozen design, the five named scripts, the two named prior lane memos. WRITE: exactly one file
— this memo. No design/`COORDINATOR_STATE.md`/C² spec/v3 plan/`AGENTS.md`/runtime-code edit, no
canonical-`main` write, no push. No live probe, no network, no provider call, no model download, no
dependency install. `scripts/stage-b-build-app.sh`, `scripts/stage-b-render-entitlements.py`,
`scripts/stage-b-discover-host.py`, `scripts/verify-stage-b-sandbox.py` and
`scripts/target-safety-validate.py` were **read only** — never executed. No `codesign`, no `swift build`,
no `set -C`. Measurement was text-only: `git`, `grep`, `shasum`, `stat`, `ls`, and a small in-memory
Python re-derivation over retained text that writes no file (see §11). No OD-1…OD-9 decision is made.

### 0.3 Files inspected

- `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` — §5.1 (`:388–401`),
  §5.2 (`:403–451`), §5.3 + the A1–A17 table (`:453–508`), §5.4 (`:510–565`), §5.5 (`:567–593`), §5.6
  (`:595–622`), §5.7–§5.7.4 (`:624–790`), §5.7b (`:792–853`), §5.7c (`:855–872`), §5.8 (`:873–884`),
  §6 (`:887–955`), §7 (`:957–978`), §8 (`:981–1015`), §9 (`:1018–1036`), §10 OD-1/OD-3 (`:1041–1099`),
  §13 E-33 (`:1369`), §14 MB-1/MB-5 (`:1443`, `:1447`).
- `scripts/stage-b-build-app.sh` (23 lines, read in full), `scripts/stage-b-render-entitlements.py`
  (27 lines, read in full), `scripts/stage-b-discover-host.py` (127 lines, read in full),
  `scripts/verify-stage-b-sandbox.py` (`:425–460`, `:520–545`), `scripts/target-safety-validate.py`
  (CLI surface `:254–265`).
- `src/gate0/feasibility/macos_stage_b_verdict.py` (`:78–85`, `:208–216`, definition `:1558`).
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/lanes/RC2-evidence-lifecycle-reproducibility.md`
  (466 lines, read in full).
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/lanes/R-B-evidence-procedure-reproducibility.md`
  (§10–§16, `:427–847`).
- Retained untracked scratch in the canonical worktree (`.stage-b-build/**`) — read-only.

### 0.4 Evidence classification convention

Every factual claim below is tagged `MEASURED` (a command was run in this lane and its output is quoted)
or `EDITORIAL_INFERENCE` (a judgement over measured/read material). `NOT_OBSERVED` is used only as an
availability condition, never as an evidence class. Repository evidence wins over prose.

---

## 1. Frozen-subject verification

| Item | Expected | Observed | Command |
|---|---|---|---|
| design blob | `1454b4649872905ef49d12191ddfaf6e96d0481d` | identical | `git hash-object <design>` |
| design sha256 | `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6` | identical | `shasum -a 256 <design>` |
| design lines | `1593` | `1593` | `wc -l <design>` |

`MEASURED`. The substrate is the frozen revision the parent named; every line citation below is against
these bytes.

---

## 2. Hypothesis under test — verdict

Hypothesis: **one-way — FROZEN PRE-BUILD INPUT SET → PRE-BUILD ANCHOR → BUILD/SIGN → POST-BUILD
MEASUREMENTS → RESULT MANIFEST → EVIDENCE PACKAGE.**

**Verdict: CORRECT, and it *diagnoses* the failure.** `EDITORIAL_INFERENCE`, grounded as follows:

1. The chain's five arrows are exactly the stages a fail-closed lifecycle needs, and each arrow is
   one-way by construction.
2. The chain places the **RESULT MANIFEST after the build**. The current design places the manifest
   (A14) **before** the build (`:410`, `:472`) *and* digests A17 (`:472`), which digests A14 (`:475`) —
   so the pre-build manifest is the direct cause of MC-1. It is also the direct cause of MC-2, because a
   pre-build manifest must digest artifacts the lifecycle later finalizes (A16 at C7c, A12 at C11) —
   `:472`, `:498`, `:494`.
3. The hypothesis therefore needs **one addition, not one correction**: an explicit *additive* rule on the
   package commit (`E` adds paths, never rewrites them) plus the rule that *the anchor set is a normative
   constant, never an artifact*. Both are cheap mechanical invariants (§3.1 L3/L7, §4.2), and together
   they make MC-1/MC-2 structurally impossible rather than merely absent.
4. The hypothesis is **incomplete in one respect** and I record it plainly: it does not name the
   *retention/minimisation* tension created by committing a verbatim environment observation (`A1`
   contains a signing leaf CN with a personal email). See §10 — a genuinely new finding.

---

## 3. Deliverable 1 — stage-by-stage lifecycle

Notation: my lifecycle stages are `L0…L7` to avoid colliding with the design's three `C` vocabularies
(design `:430–442`, RD-3). Each stage gives preconditions, inputs consumed, outputs produced, the
fail-closed condition with a named code, and the exact immutable object the output lives in.

### 3.1 Stage table

**L0 — IDENTITY FREEZE** (design C1)
- **Preconditions:** a fresh, never-used generation id has been chosen; the repository is at the intended
  substantive head; the entitlement allowlist content is decided.
- **Inputs consumed:** the tool-source files (measured, not assumed), the normative entitlement allowlist,
  the **normative anchor-set constant**, and the owner's `od_1_reading` declaration.
- **Outputs produced:** `A7` tool/execution source identity; `A15` entitlement allowlist.
- **Fail-closed:** `GENERATION_IDENTITY_ALREADY_EXISTS`; `PROVENANCE_INCOMPLETE` if any tool source cannot
  be read.
- **Immutable object:** none yet — these bytes become immutable only by inclusion in `S` (L3). *No
  immutable object exists at L0, so nothing at L0 can be rewritten later.*

**L1 — CAPTURE** (design C2, C3, C5, C8)
- **Preconditions:** L0 complete; the generation-scoped directory does not exist (procedure at Tier 0,
  `O_EXCL` at Tier 1 — design `:855–867`).
- **Inputs consumed:** the host, through one discovery invocation whose **argv is recorded verbatim**.
- **Outputs produced:** `A1` frozen discovery bytes on a new generation-scoped tracked path; `A5` the
  effective input projection + recorded argv + recorded `--output-root` **and its source** + the
  pre-build `baseline_predicate_binding` declaration (see §4.2); `A4` run config; `A6` environment
  provenance **including the signing-identity subsection** (A9 merged).
- **Fail-closed:** `BASELINE_INPUT_EXISTS`; `CAPTURE_DIGEST_MISMATCH` (the C3 re-read);
  `OUTPUT_ROOT_SOURCE_CONFLICT`; `PROVENANCE_INCOMPLETE`.
- **Immutable object:** none yet; frozen at L3. *(Consumption at a later stage is fine; the defect rule is
  about digests **written into** an earlier artifact, not about reads.)*

**L2 — RENDER** (design C6, C7)
- **Preconditions:** `A1`'s digest re-read passed; `A5` records the output root and its source; the
  renderer is the frozen one.
- **Inputs consumed:** `A1`, `A5`, the renderer named by `A7`.
- **Outputs produced:** `A2` renderer output bytes, byte-exact, on its own generation-scoped path.
- **Fail-closed:** `RENDER_INPUT_NOT_FROZEN`; `RENDER_DIGEST_MISMATCH`.
- **Immutable object:** none yet; frozen at L3.

**L3 — FREEZE / PRE-BUILD ANCHOR** (design C7b, minus A17)
- **Preconditions:** L1+L2 complete; **every artifact any pre-build record digests is final at this
  instant**; the generation directory has no post-build artifact in it.
- **Inputs consumed:** `A1`, `A2`, `A4`, `A5`, `A6`, `A7`, `A15`.
- **Outputs produced:** commit **`S`**, parent = the pre-existing substantive head, adding only
  generation-directory paths (docs-only additions). **No manifest file is created here.**
- **Fail-closed:** `PREBUILD_ANCHOR_NOT_FROZEN` (either `S` was not created, or for any `X` in the
  **closed anchor set** `sha256(worktree X) != sha256(git cat-file -p S:<X>)`); the H→S diff
  additionally fails closed if it touches an implementation path (reuse
  `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`, or name it `FREEZE_TOUCHED_IMPLEMENTATION`).
- **Immutable object:** the commit object **`S`**, content-addressed. `S` **is** the manifest for
  pre-build purposes: `git cat-file -p S:<path>` returns fixed bytes per path, so no digest list is needed
  to make the pre-build set addressable.

**L4 — BUILD / SIGN** (design C7a preconditions + C9, C9a, C9b)
- **Preconditions (all must hold before any build or sign runs):** `S` exists and the closed-anchor-set
  re-verify passed; `A1`/`A2` copied to an ephemeral scratch dir and
  `sha256(scratch discovery) == sha256(git cat-file -p S:A1)` and
  `bytes(scratch entitlements) == git cat-file -p S:A2`; `STAGE_B_BUILD_ROOT` = scratch root;
  `STAGE_B_OUTPUT_ROOT` = the **recorded canonical** root; the build invoked from the **canonical**
  script copy (design `:651–677`, RD-1 — this is unchanged and remains necessary for B1).
- **Inputs consumed:** scratch `A1`/`A2` (never the tracked paths — design `:646–650`), `A6`'s signing
  identity, `A15`, the build-app named by `A7`.
- **Outputs produced:** `A3` codesign extraction, **stdout-only** (design `:461`, NB-16); `A13` app
  digest; `A10` target-safety artifact + `target_safety_state`.
- **Fail-closed:** `SIGNING_ENTITLEMENTS_NOT_FROZEN`; `RENDER_INPUT_NOT_FROZEN`;
  `ENTITLEMENT_ALLOWLIST_VIOLATION` (**declared but not fireable at Tier 0** — §8);
  `SIGNING_IDENTITY_DRIFT`; `PINNED_ENTITLEMENT_ROOT_ABSENT`; `TARGET_SAFETY_STATE_NOT_VALIDATED`.
- **Immutable object:** none yet; `E` at L7. These are post-build outputs and are, by construction, **not**
  paths in `S`.

**L5 — POST-BUILD ANCHOR RE-VERIFY** (design C7c)
- **Preconditions:** L4 complete; nothing written except L4's outputs.
- **Inputs consumed:** `S`, the worktree, scratch `A1`/`A2`, `A3`, `A2`'s parsed content.
- **Outputs produced:** **only a verification result** (recorded in `A11` at L6). *No artifact is
  rewritten at L5.* This is the single most important difference from the current design, whose C7c
  rewrites `A16` (design `:420`, `:498`, `:748`).
- **Fail-closed:** for each `X` in the closed anchor set,
  `sha256(worktree X) == sha256(git cat-file -p S:<X>)` else `FROZEN_EVIDENCE_MUTATED_BY_BUILD`;
  `sha256(scratch entitlements) == sha256(git cat-file -p S:A2)` and
  `sha256(scratch discovery) == sha256(git cat-file -p S:A1)` else
  `SIGNING_ENTITLEMENTS_NOT_FROZEN` / `RENDER_INPUT_NOT_FROZEN`; `parsed(A3) == parsed(A2)` else
  `SIGNING_ENTITLEMENTS_NOT_FROZEN`; B1 on `A3` else `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`; the
  recorded reading's applied result absent/mismatched else `BASELINE_ANCHOR_NOT_APPLIED`.
- **Immutable object:** none; the *inputs* it reads are all in `S`.

**L6 — POST-BUILD MEASUREMENT + RESULT MANIFEST** (design C9b outcome, C10, C11)
- **Preconditions:** L5 passed. **Intra-stage order is normative:** measurements first, the result
  manifest last.
- **Inputs consumed:** everything above.
- **Outputs produced, in this order:** `A11` reproducibility attestation (the §5.4 proof record, every
  non-vacuity control's input/output digest, and the L5 verification result — **and no digests of other
  package artifacts**); `A16` baseline **result** (`od_1_reading`, `b1_result`, `b1_observed_digest`,
  `S`'s SHA); `A12` generation record, **written once**, carrying `S`'s SHA and the collision-check
  inputs; finally `A14` `MANIFEST.sha256` re-scoped to the **RESULT MANIFEST** — the digest of **every**
  artifact of the generation directory **except itself**, which now legitimately includes `A3`, `A10`,
  `A11`, `A12`, `A13`, `A16` as well as every `S`-tree artifact.
- **Fail-closed:** `RENDER_NOT_BYTE_REPRODUCIBLE`; `REPRODUCIBILITY_PROOF_VACUOUS`;
  `GENERATION_IDENTITY_COLLISION` / `GENERATION_NAMESPACE_REUSE`; `MANIFEST_INCOMPLETE` — sharpened to
  mean *an entry names a path that does not exist or is not final at manifest-write time, or a package
  artifact is missing from the list*.
- **Immutable object:** none yet; all of L6 is committed in `E` at L7. **The manifest is excluded from
  its own list**, and that exclusion is a stated rule, not a defect: a file cannot contain its own
  digest, and the manifest's own integrity is established by `E`'s content-addressed tree (§4.2).

**L7 — EVIDENCE PACKAGE** (design C12)
- **Preconditions:** L6 complete; the evidence is staged but **not** committed; every digest in the
  package names a tracked path.
- **Inputs consumed:** the staged post-build artifacts.
- **Outputs produced:** commit **`E`**, direct parent **`S`**, **pure addition**.
- **Fail-closed:** `EVIDENCE_NOT_RETAINED` (path-provenance audit, design `:768–786`);
  `EVIDENCE_PACKAGE_PARENT_MISMATCH`; `EVIDENCE_PACKAGE_IS_THE_CANDIDATE`;
  `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION`; **new** `EVIDENCE_PACKAGE_NOT_ADDITIVE` when
  `git diff --diff-filter=MDRT --name-only S E` is non-empty.
- **Immutable object:** commit **`E`**; `S` remains the input anchor and is untouched.

**Two invariants that make the class impossible** (`EDITORIAL_INFERENCE`, mechanism `MEASURED` as a git
capability):
- **CLOSED ANCHOR SET** — the anchor set is *exactly* the set of paths `S` adds; equivalently, the
  re-verified set equals `git diff --name-only H S` restricted to the generation directory. There are no
  "non-anchored manifest entries", so MC-2's "A4/A5/A6/A8/A9 lose their only check" cannot recur.
- **ADDITIVE-CHILD** — `E` may only add paths, never modify or delete one `S` introduced. One command
  decides it: `git diff --diff-filter=MDRT --name-only S E` must be empty. The current design's
  rewrite-in-place of `A12(open)→A12(final)` and `A16(pre-build)→A16(result)` is precisely what this
  forbids.

### 3.2 A1–A17 disposition (every artifact challenged)

| ID | Disposition | Reason |
|---|---|---|
| A1 frozen discovery | **KEEP** (+ promote into the closed anchor set) | It is the render input; byte-exactness is the whole point. Retention/minimisation caveat at §10. |
| A2 renderer output | **KEEP** (anchored) | The bytes that get signed. |
| A3 codesign extraction (stdout-only) | **KEEP** | The post-sign measurement; NB-16's stdout-only specification is correct and load-bearing (`MEASURED`, §11). |
| A4 `run-config.json` + digest | **KEEP, drop the embedded self-digest** | If "+ digest" means a digest of the file's own bytes it is the A17 self-digest defect again. The result manifest carries it. |
| A5 `render-inputs.json` | **KEEP, PROMOTE to anchored, and ABSORB the baseline-predicate declaration** | It is the *record of the projection actually consumed* — the single most laundering-relevant pre-build record — yet the current design leaves it out of the anchored set (`:420`, `:743`) so it loses its only check (MC-2). A17's `baseline_predicate_binding` belongs here: it is a declaration of *what we did*, of the same kind as A5's recorded argv, and A5 is pre-build final and anchored. |
| A6 `environment-provenance.json` | **KEEP; MERGE A9 into it** | Both are written at the same step (C8) and read by the same consumer family (C9/C10). Merging removes a file and one cross-artifact edge. *Optional* — keep separate if a reviewer wants `SIGNING_IDENTITY_DRIFT` to read exactly one small file. |
| A7 `tool-source-identity.json` | **KEEP; MERGE A8 into it** | A8 ("executed source closure") and A7 ("renderer, discovery, build-app blobs") are the same property at two granularities. Merging is a strict simplification unless the closure is genuinely disjoint. *Optional.* |
| A8 `execution-source-identity.json` | **MERGE → A7** | See A7. |
| A9 `signing-identity.json` | **MERGE → A6** | See A6. |
| A10 target-safety artifact | **KEEP** | Distinct generator (offline `target-safety-validate.py`), distinct consumer (C9b/C15), genuinely post-build. |
| A11 reproducibility attestation | **KEEP, REMOVE its `package_digests` role** | Its own job (the proof record + the L5 result) is real and distinct. But making it carry `package_digests` over `A12(final)`/`A13` — which do not exist at its creating stage C10 (design `:469`, `:493`, `:494`, `:471`) — is a forward edge. The manifesting role moves wholly to A14; A11 then has no forward edge. |
| A12 `generation.json` | **KEEP, SINGLE WRITE** (drop the "open" half) | The collision check needs only the frozen run id, which L0 chose; it does not need an artifact inside `S`. The `A12(open)` in `S` is what makes A14's `A12(open)` row go false at C11 — the latent second MC-2 instance (design `:472`, `:494`). |
| A13 app digest | **KEEP** (lean: merge into A11) | Distinct consumer: the receipt's `app_digest` binding and V1's subject. Keeping it standalone is defensible; merging into A11 is equally defensible. *Optional.* |
| A14 `MANIFEST.sha256` | **RENAME + RE-SCOPE → post-build RESULT MANIFEST** | This is the one substantive re-scope. Pre-build, the commit `S` already makes every input addressable, so a pre-build manifest buys nothing and costs the cycle. Post-build, a single manifest that excludes itself and covers every artifact is exactly the hypothesis's RESULT MANIFEST and has no forward edge. |
| A15 `entitlement-allowlist.json` | **KEEP** (anchored) | The declared policy set; consumed by C9. Note it is a *check* input, not a renderer input — the renderer's own policy constants are covered by A7. |
| A16 `baseline-identity.json` | **RESCOPE → pre-build declaration absorbed into A5; A16 becomes the post-build RESULT only** | The current A16 is a single path with an `S`-committed half and an `E`-committed half (design `:474`, `:498`), i.e. an immutable object rewritten later — forbidden by the task's own rule and the mechanism of MC-2. Splitting the *declaration* (pre-build, anchored) from the *result* (post-build) makes the lifecycle **OD-1-agnostic**: OD-1 becomes a pre-build declaration rather than a mid-lifecycle branch, which also removes the "field whose meaning changes by branch" reading hazard §5.5 warns about. |
| A17 `signer-input-anchors.json` | **DROP** | It is the cycle's second node and it is *redundant*: (a) immutability of the anchored paths is delivered by the content-addressed commit `S` via `git cat-file -p S:<path>`, not by a list; (b) the anchor **set** must be a **normative constant in the verifier**, never an artifact — *the set of frozen things must not itself be one of the frozen things*; (c) its only non-redundant content, `baseline_predicate_binding`, has a better home in A5 (§3.2 A5). Dropping it eliminates MC-1 by removing a node rather than by reordering edges. |

### 3.3 Artifact count

`MEASURED` baseline: **17** artifacts A1–A17 (design `:457–475`). Recommended disposition: **13**
distinct files if all three optional merges are taken (A8→A7, A9→A6, A13→A11), **16** if none are, with
**two forced changes** (A17 dropped, A16 re-scoped). `EDITORIAL_INFERENCE`: the reduction is *not* where
the value is — the value is that every surviving artifact now has exactly one creating stage, one
finalization instant, and no digest edge pointing forward.

---

## 4. Deliverable 2 — three-way separation, stated as a design rule

### 4.1 The rule

> **The lifecycle separates three properties and must not let any one of them stand in for another:**
> **(a) INPUT IMMUTABILITY** — the frozen pre-build input set is fixed and re-checkable;
> **(b) OUTPUT EVIDENCE** — the post-build measurements are fixed and re-checkable;
> **(c) PACKAGE RETENTION** — every digest in the package names bytes that live in a durable home.
> **A mechanism that establishes one of these establishes only that one.** A commit settles (a) and
> nothing about (b) or (c); a manifest settles (c)'s *statement* and nothing about (a); a
> verifier-derived measurement is needed for (b) and does not exist at Tier 0 (§8).

| | (a) INPUT IMMUTABILITY | (b) OUTPUT EVIDENCE | (c) PACKAGE RETENTION |
|---|---|---|---|
| **Property claimed** | Every byte that the build *signs or is derived from* has a fixed, content-addressed identity that no later action in this generation can change. | Every post-build measurement is recorded with the digest of its own bytes, produced at the stage where its subject exists. | Every digest recorded anywhere in the package names a path that exists inside the evidence commit's tree or was already tracked at `S`. |
| **Established at** | `L3` (commit `S`), re-asserted `L5` | `L4` (A3/A10/A13) and `L5`–`L6` (A11/A16), manifest-completed `L6` | `L6` (result manifest) and enforced `L7` |
| **Enforced by** | `git cat-file -p S:<path>` equality for the **closed anchor set** (`PREBUILD_ANCHOR_NOT_FROZEN`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`) | the scratch/`A3` binding (`SIGNING_ENTITLEMENTS_NOT_FROZEN`), `parsed(A3)==parsed(A2)`, `B1`, and the non-vacuity controls (`REPRODUCIBILITY_PROOF_VACUOUS`) | `git ls-files --error-unmatch` + scratch-path rejection (`EVIDENCE_NOT_RETAINED`), and `E`'s tree |
| **NOT established by it** | that the *signed* bytes came from the set — that needs (b)'s scratch/`A3` binding; and nothing pinpoints *which* commit is `S` (R1/R12) | that the producer is honest (R12); that the measurement is verifier-derived (R9) | that the bytes are *fresh* or *authentic* — retention is provenance, not integrity |

### 4.2 Does the pre-build anchor need to be a commit object, a content-addressed tree, or something weaker?

**Recommendation: a commit object.** `EDITORIAL_INFERENCE` over `MEASURED` git semantics and the design's
own withdrawn mechanism.

- **Evidence that `S`/`E` failed, and how.** The design's two-commit model fails not because the commit is
  the wrong *kind* of object but because the commit **contains a mutable path**. `A12` and `A16` each have
  an `S`-committed half and an `E`-committed half (design `:470`, `:474`, `:498`), so `E`'s tree
  contradicts `S`'s tree at the same paths. That is what makes `A14`'s pre-build manifest rows go false
  (MC-2). `MEASURED` mechanically from the text: A14 lists `A16(pre-build)` and `A12(open)` (`:472`),
  A16 is rewritten at C7c (`:498`), A12 at C11 (`:494`).
- **Why the commit is nevertheless the right level.** A commit's SHA is derived from its tree, parents,
  author and message, so `git cat-file -p S:<path>` is fixed by construction; no new tooling and no new
  code is required (design `:730–735` reaches this conclusion for the ledger, correctly). The commit — not
  a bare tree — is needed because `C12`'s `EVIDENCE_PACKAGE_PARENT_MISMATCH` requires `E`'s **direct
  parent** to be the frozen candidate (design `:423`, `:722`). If that parent invariant were dropped, a
  bare content-addressed tree would deliver the same immutability and would also suffice.
- **Why "something weaker" is rejected.** The design's own record: recording the anchor in the run ledger
  was withdrawn because the ledger is mutable text in the same working tree the anchor is meant to police,
  was never required to be committed before the build, and was ambiguous (`:730–735`, MB-5). `MEASURED`
  confirmation that the surrounding tree is not a safe home: `.stage-b-build/host-discovery.json` is
  **not** gitignored (`git check-ignore -v` exit 1), so ledger-like text near it is unconstrained.
- **Where the *set* lives.** The anchor set must be a **normative constant in the verifier**, not an
  artifact. That is the resolution of the "commit vs tree vs weaker" question's hidden half: the *objects*
  are content-addressed commits, but the *set of objects to check* is a rule. Making the set an artifact
  (A17) is exactly what created MC-1.
- **What is still not fixed.** A dishonest producer can create a substitute `S'` after the build and make
  it `E`'s parent, because nothing outside the mutable repository pins which commit is `S` (RC2 V9;
  design R1/R12). This is a threat-model boundary, disclosed, not a lifecycle defect; closing it needs an
  external notary or signed tag (§9, rejected for now).

---

## 5. Deliverable 3 — chronological executability proof

### 5.1 Exact ordered stage list

```
L0 IDENTITY FREEZE   → A7, A15
L1 CAPTURE           → A1, A5, A4, A6(+A9)
L2 RENDER            → A2
L3 FREEZE (pre-build anchor) → commit S        [no manifest]
L4 BUILD / SIGN      → A3, A13, A10
L5 POST-BUILD RE-VERIFY (no writes; result only)
L6 MEASURE + RESULT MANIFEST → A11, A16, A12, then A14
L7 EVIDENCE PACKAGE  → commit E (pure addition, parent S)
```

### 5.2 Every digest edge in this design, and why its target already exists

| # | Edge (writer stage → target) | Target created | Target final | Writer stage | Satisfiable? |
|---|---|---|---|---|---|
| 1 | A5 → any digest of A1 | L1 | L1 | L1 | YES |
| 2 | A14 → A1, A2, A4, A5, A6, A7, A15 | L0–L2 | L3 (`S`) | L6 | YES |
| 3 | A14 → A3, A10, A13 | L4 | L4 | L6 | YES |
| 4 | A14 → A11, A12, A16 | L6 | L6 | L6 (after them, intra-stage order) | YES |
| 5 | A14 ⇸ A14 | — | — | — | **excluded by stated rule** (a file cannot contain its own digest) |
| 6 | A11 → `S`'s SHA, and the L5 result | L3 / L5 | — | L6 | YES |
| 7 | A16 → `S`'s SHA, `b1_observed_digest`(=A3) | L3 / L4 | — | L6 | YES |
| 8 | A12 → `S`'s SHA | L3 | — | L6 | YES |
| 9 | L5 `git cat-file -p S:A1/A2` | L3 | — | L5 | YES |
| 10 | L4 scratch binding `== S:A1 / S:A2` | L3 | — | L4 | YES |
| 11 | A7 → tool-source blobs (files, not artifacts) | external | — | L0 | YES |
| 12 | L3 `S` → every path it adds | L0–L2 | L3 | L3 (intra-stage: write, then commit) | YES |

**No digest edge in this lifecycle points forward.** Every writer stage is ≥ its target's finalization
stage, and L5 writes nothing at all.

### 5.3 Edges that cannot satisfy this in the CURRENT design (enumerated)

| # | Edge | Evidence | Defect |
|---|---|---|---|
| F1 | A14 → digest(A17) | design `:472` ("... A16(pre-build), A17") | **MC-1a.** A14 cannot be written before A17's bytes exist. |
| F2 | A17 → digest(A14) | design `:475` ("the digests of A1, A2, A7, **A14**, A15") | **MC-1b.** A17 cannot be written before A14's bytes exist. F1+F2 = 2-cycle; `S` is unsatisfiable; `PREBUILD_ANCHOR_NOT_FROZEN` fires on every run. |
| F3 | A14 → digest(A16 pre-build) | design `:472`; A16 rewritten at `:420`, `:498`, `:748` | **MC-2 core.** A16 is mutated at C7c, before §5.4 step 1 re-verifies MANIFEST at C10 (`:512`), so the verification fails on a *correct* run. |
| F4 | A14 → digest(A12 open) | design `:472`; A12 finalized at `:494` (C11) | **MC-2 latent second instance.** `shasum -c` over A14 is false after C11. |
| F5 | A11 → digest(**A12 final**) | A11's creating stage is **C10** (`:493`), but its `package_digests` must cover `A12(final)` (`:469`), created at **C11** (`:494`) | **Forward edge.** The target does not exist at the writer's creating stage, so A11's stated creating stage is false, or A11 must be rewritten after C11 — which then contradicts `E`'s content. |
| F6 | A11 → digest(A13), where A13 is "finalized at C11" | A13 "created at C9 ... finalized at C11" (`:471`), A11 created C10 (`:493`) | **Forward *finalization* edge.** A11 cannot digest A13's C11-final bytes at C10. |
| F7 | A17 → "digests **as read from the commit object `S`**" | design `:475`, `:692` | **Self-reference in wording.** A17 is *inside* `S`; it cannot contain a value read from the commit that contains it. The phrasing is only accidentally true for the paths whose worktree bytes equal `S`'s bytes — and it is precisely false for A14, whose bytes depend on A17 (F1). |
| F8 | The `S`-half → `E`-half rewrite of the same path (A12, A16) | design `:470`, `:474`, `:498` | **Root of MC-2 and violation of the task's "no immutable object may be rewritten later".** Detectable mechanically: `git diff --diff-filter=MDRT --name-only S E` would be non-empty. |
| F9 | Non-anchored A14 entries A4, A5, A6, A8, A9 | C7c set is `{A1,A2,A7,A14,A15}` + A17 (`:420`, `:743`); A14's list is A1,A2,A4,A5,A6,A7,A8,A9,A12(open),A15,A16(pre-build),A17 (`:472`) | **Detection gap.** Their only check is §5.4 step 1's `shasum -c` over A14 — which F3 makes unsatisfiable. So all five lose their only check, and A5 (the record of the projection actually consumed) is among them. |

`EDITORIAL_INFERENCE`: F1–F9 are not nine independent bugs. F1/F2 are one cycle caused by putting the
manifest inside the set it anchors; F3/F4/F8 are one ordering error caused by placing the manifest
pre-build; F5/F6/F7/F9 are consequences of the same two choices. That is why the fix is structural (the
five changes in §3.2) rather than nine guards — and why "adding guards for previous guards" is the wrong
move here.

---

## 6. Deliverable 4 — immutability mechanism comparison

| Mechanism | What it makes immutable | What it does **not** make immutable | Cost | Failure direction |
|---|---|---|---|---|
| **(i) git commit object as anchor** | Every path in `S`'s tree, per path, by content addressing (`git cat-file -p S:<path>` is fixed); `S`'s SHA is derived from tree+parent+author+message. `MEASURED` capability. | (1) *Which* commit is `S` — nothing outside the mutable repo pins it (R1/R12; RC2 V9). (2) Paths not added by `S`. (3) The **working tree** — a later edit changes the file, not `S`, which is why (i) must be paired with a post-build re-verify. (4) Nothing about authenticity of the bytes. | One commit; no new code; no new tooling. | Fails **closed** (missing object ⇒ `cat-file` non-zero). Spoofable only by history rewriting — a disclosed threat-model boundary, not an accident. |
| **(ii) manifest file committed before the build** | The *list of digests* — a statement about the inputs — and, via `shasum -c`, a human-usable re-check. | The inputs themselves (it only asserts an equality a verifier must still evaluate); and if the manifest is a member of the set it digests, it makes construction **impossible** (MC-1). Also: its path base is unspecified in the design, so `shasum -c` is not well-defined without a stated CWD (`:472`). | One file + one check step; and a *scope* rule (exclude self, exclude anything finalized later) that must hold or the graph breaks. | Fails **closed on correct runs** (MC-2/MC-3) — the worst direction for a lifecycle, because it converts an honest run into a failure. |
| **(iii) content-addressed store / `O_EXCL` writes** | The *write*: no silent in-place overwrite. Makes `BASELINE_INPUT_EXISTS` a real machine-enforced code instead of a procedure (design `:860–867`). | Anything about later `unlink`+recreate; the artifact list; the binding to the signed bytes; the package. | Tier-1 code change in two places (`stage-b-discover-host.py:126` `write_text`, `stage-b-render-entitlements.py:26` `write_bytes` — both `MEASURED` to truncate). New substantive source SHA ⇒ re-certification (design `:962`). | Fails **closed**, and mostly *unreached* on a correct run (the generation path is new by construction), so it converts a procedural claim into a machine-checked one at low behavioural cost. |
| **(iv) manifest committed before build + explicit re-verify of a *named subset only*** | Only the named subset — and only if the graph is constructible, which it is not (MC-1). Where it does work, it delivers genuine per-path immutability for the named members. | Everything outside the named subset, which is exactly where the laundering must be caught for **A5**. `MEASURED` from the text: five of A14's twelve entries are outside the C7c set (F9). | Same as (ii) **plus** a normative list that must be kept consistent across five surfaces (`:416`, `:475`, `:692`, `:743`, `:999`). `MEASURED`: those five surfaces *do* agree (RC2 V7 `PASS`) — and the artifact graph still failed, so the sync cost bought nothing. | Fails closed, but **on honest runs** (F3), and its "named subset" leaves a documented hole. |
| **(v) post-build RESULT MANIFEST + commit anchor + closed anchor set (recommended)** | (a) via (i); (b) via the L4/L5 bindings; (c) via a single manifest written after everything and excluding itself. | Still not authenticity (R12); still not *which* `S` (R1). | One manifest, one commit, two one-line git checks. No new code at Tier 0. | Fails **closed only when the run is genuinely wrong**; the two invariants (closed anchor set, additive-child) are positive and falsifiable. |

**Recommendation (minimum that satisfies §5.1's normative rule without creating new cycles).**
`EDITORIAL_INFERENCE`:

1. commit `S` as the frozen pre-build input set, **with no manifest inside it** — §5.1 clause 1 is
   satisfied because the *signed inputs* are the paths `S` adds, and `S` is content-addressed;
2. re-verify the **closed anchor set** (≡ the paths `S` adds) from `git cat-file -p S:<path>` after the
   build — replaces "a named subset only";
3. write the **RESULT MANIFEST once at L6**, excluding itself, covering every artifact including the
   post-build ones — this is the hypothesis's RESULT MANIFEST and it is what satisfies §5.1 clause 2
   together with the existing `EVIDENCE_NOT_RETAINED` audit;
4. enforce **ADDITIVE-CHILD** on `E` (`git diff --diff-filter=MDRT --name-only S E` empty);
5. treat the **anchor set as a normative verifier constant**, never an artifact.

This uses only mechanisms the repository already has (`git`, `shasum`) and only mechanisms the design
itself already names as candidates (its own §7 Tier-1 items are `O_EXCL` writes and a frozen-discovery
passthrough — `:962`; the commit anchor is the design's own MB-5 correction). It adds no predicate, no
entitlement change, and no Tier-1 dependency. Steps 2 and 4 are **new codes** and must be declared as
such: `EVIDENCE_PACKAGE_NOT_ADDITIVE` is new; step 2 is a sharpened meaning of the existing
`PREBUILD_ANCHOR_NOT_FROZEN` / `FROZEN_EVIDENCE_MUTATED_BY_BUILD`.

---

## 7. Deliverable 5 — environment / baseline-rot handling (no OD-1 decision)

### 7.1 What the baseline is, measured

`MEASURED` in this lane (read-only, no `codesign`, no script execution):

- The B1 literal is `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4`
  (design `:808`).
- Retained untracked scratch in the canonical worktree, `.stage-b-build/`:
  `StageBSandboxRunner.entitlements` = 803 B / `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`;
  `codesign-entitlements.txt` = 1861 B / `93dfdaa2b8f98f043d7f2572d1dbcea13731cd4e752ff80e9af4054c12ebf866`;
  `designated-requirement.txt` = 396 B / `7a386ca89a01d9f85002226d9fc5a1deca90d24eb50fa9af54111b9d27e468d2`;
  `host-discovery.json` = 1383 B / `1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f`.
- **Independent in-memory re-derivation of the renderer over the retained discovery** (no writes, no
  import of the repository script) produces 803 bytes /
  `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`, **byte-identical to the retained
  `StageBSandboxRunner.entitlements`**. So the retained entitlement file *is* the A2-candidate, and
  `sha256(A2) != c6e5d058…`. This **refutes OD-1(b) by measurement** rather than by argument: the
  renderer's own output cannot produce the literal. (Design §2.4/OD-1(b) argued the same; this is the
  measurement.)
- `93dfdaa2…` matches NB-16's stderr-merged figure exactly, confirming that the build script's own
  extraction surface (`stage-b-build-app.sh:21`, `-dvvv … 2>&1`) would fail B1 if reused as A3.
- The baseline's **subject** has no durable home: `.stage-b-build/` is untracked and **not** gitignored
  (`git check-ignore -v .stage-b-build/host-discovery.json` exit 1), and it exists only in the canonical
  worktree (the lane worktree has no `.stage-b-build`). This is design R10.

### 7.2 What B1 is actually a predicate over, measured

Retained discovery content (`MEASURED`):

```
roots.worktree       = /Users/yusuf/Repos/video-intelligence-pipeline-gate0
roots.worktree_src   = /Users/yusuf/Repos/video-intelligence-pipeline-gate0/src
roots.output         = /Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output
roots.python|python_runtime|ffmpeg|ffprobe|model|synthetic = None
tool_dependency_roots = [/opt/homebrew/Cellar/mpg123/1.33.7/lib, /opt/homebrew/Cellar/zstd/1.5.7_1/lib]
python_dependency_roots = []
```

Render result: 4 read-only entries (canonical worktree, canonical `/src`, the two versioned Cellar lib
roots) and 1 read-write entry (canonical `.stage-b-build/output/`). This reproduces the design's
"four baselined read-only strings" statement at `:758–766` **exactly**.

So B1 is a **byte-exact predicate over a derived artifact that is a function of volatile host state**:

```
sha256(A3) = f( canonical worktree path , signing identity , mpg123 version dir , zstd version dir ,
               macOS/Xcode codesign version , the renderer's FORBIDDEN constant )
```

`MEASURED` today: `/opt/homebrew/Cellar/mpg123/1.33.7` and `/opt/homebrew/Cellar/zstd/1.5.7_1` both
still exist, and the canonical worktree path exists — so B1 is satisfiable **right now**. `MEASURED`
mechanism of rot: `stage-b-discover-host.py:120–123` globs `Cellar/<formula>/*/lib` and takes the last
match, so the next `brew upgrade`/`uninstall` changes the read-only member set, changes A2, changes A3,
and B1 fires on an **honest run with an unchanged renderer**. Design R8 names this class; R4 adds that an
unversioned `/opt/homebrew/opt/**` symlink can silently resolve different bytes *with no digest change*.

### 7.3 Is a byte-exact baseline predicate sustainable in a lifecycle?

**Honest answer: only while the host is frozen, and nothing in this design freezes the host.**
`EDITORIAL_INFERENCE`. B1 is best described not as a reproducibility predicate but as a
**host-state-invariance** predicate: it is satisfiable today, it has an unstated expiry event (the next
Homebrew/macOS/signing-identity change), and the design provides no post-expiry policy other than
"fail closed forever" (design `:806–845`, `:1000`) — which converts a security predicate into a permanent
blocker, or an unwritten supersession. Compounding it, B1's **subject** is itself untracked scratch
(R10), so clearing `.stage-b-build/` would make the literal unverifiable as well as unchanged.
The tradeoff is real and I state both sides: B1 is currently the **strongest** available anti-widening
check (§6 of the design is right that it detects a 4→8 entry widening that generation-local
reproducibility cannot), *and* it is the only predicate in the design whose truth value decays with
wall-clock time and with unrelated package management. It is not a coupling that can be patched away
while its subject is a derived, environment-dependent byte string.

### 7.4 Options and consequences (options only — **OD-1 is not decided here**)

| Option | What it preserves | Consequence / cost |
|---|---|---|
| **O-1 keep B1 byte-exact, unchanged** | The strongest anti-widening check, including value-level widening (`:939–942`). No authority change. | Any host change permanently blocks generation B; and because the baseline's subject is untracked scratch (R10), even a `rm -rf .stage-b-build` destroys the ability to verify it. Sustainable only under an implicit freeze of the host and the working copy. |
| **O-2 keep B1, make its subject durable and dated** | Same predicate strength, but no longer hostage to scratch cleanup. | Requires retaining the signed bundle (or at least its stdout-only extraction) as a tracked artifact — that is **OD-9/R10**, an owner decision. Also should record the baseline as a *dated* observation with a stated expiry/re-check policy; adds a policy surface, not a predicate. |
| **O-3 replace byte-exact with a structure+value anti-widening predicate** | The actual security goal: no new read roots, unchanged write root, `app-sandbox` true. Immune to canonical-path and Cellar-version drift. | Strictly weaker than B1 in the **substitution** dimension: a root replaced by a different root of the same count passes a naive subset test. It also changes *what Step D clause 1 names*, and design §6 (`:937–942`) states that adding a value-level predicate would duplicate B1 and constitute new architecture — so this is plausibly a Tier-2 authority amendment, not a Tier-0 procedure. |
| **O-4 two-tier: byte-exact primary + structural anti-widening fallback with an explicit, owner-visible drift record** | B1 whenever the host matches; a named, disclosed downgrade instead of an unbounded block when it does not. | Introduces a new downgrade path. The downgrade is exactly the "supersession" the design insists must be explicit and owner-visible (V2 shape, `:900–914`), so it fits the design's own discipline — but it is new predicate architecture and needs an owner ruling. |
| **O-5 drop the host-derived baseline; anchor anti-widening on the renderer's policy constants + §5.6 allowlist closure** | A reproducible, host-independent policy predicate. | Loses the "what was historically signed" check entirely; and §5.6's allowlist closure **has no Tier-0 implementation** (`MEASURED`, §8), so this option is empty until Tier 1 lands. Weakest of the set. |
| **O-6 freeze the host** (pinned container/VM with pinned Homebrew versions, pinned signing identity, canonical path) | Makes byte-exact sustainable and closes R4/R8 *by construction*. | A new environment surface and a new operational dependency; likely outside Gate-0's local-only, minimal envelope (`AGENTS.md` rule 17). |

**Minimum predicate that preserves anti-widening without freezing volatile host state**
(`EDITORIAL_INFERENCE`, offered as input to OD-1, **not** as a decision): combine O-2 and O-4 —
(a) retain the baseline's subject durably and record it as a dated observation; (b) evaluate the
byte-exact B1 whenever the recorded host fingerprints still match; (c) when they do not, evaluate a
**declared structural anti-widening predicate** — permitted key set unchanged, `app-sandbox` true, the
read-only member set a **subset** of the baseline's (no additions), the read-write set exactly the single
canonical root — and (d) record the drift + the substitution as an owner-visible delta, not a silent
pass. I explicitly flag the residual: (c) does not detect *substitution* of a root by a different root of
equal count, so it is strictly weaker than B1 and must be described that way. If the owner's intent is to
rebuild the bundle on the present host promptly, **O-1 remains fully defensible** and needs no change.

---

## 8. Deliverable 6 — honest scope statement (bounded)

What the lifecycle **can** guarantee, with the tools that exist:

1. **For an honest producer**, the bytes that `codesign` signed are byte-identical to the frozen pre-build
   inputs — established by the L4 scratch binding (`bytes(scratch A2) == git cat-file -p S:A2`) and the
   L5 re-assertion (`parsed(A3) == parsed(A2)`), not by assertion.
2. **Detectability of post-build mutation**: any change to a path `S` added, relative to `S`, fires
   `FROZEN_EVIDENCE_MUTATED_BY_BUILD` at L5. `MEASURED` capability (`git cat-file -p S:<path>`).
3. **Additivity of the package**: `E` cannot silently rewrite anything `S` froze (ADDITIVE-CHILD, one git
   command).
4. **Provenance of every recorded digest**: every digest in the package names a path inside `E`'s tree or
   already tracked at `S` (`EVIDENCE_NOT_RETAINED`), with the path-only caveat RC2 recorded (a digest
   recorded without a path, or with bundle-relative paths, is uncheckable).
5. **Per-path immutability of the pre-build set**, per mechanism (i) in §6.

What the lifecycle **cannot** guarantee, and must not be described as guaranteeing:

1. **Verifier-derived entitlement evidence — V1 does not exist.** `MEASURED`:
   `scripts/verify-stage-b-sandbox.py` `verify_v3_receipt` returns `NEEDS_WORK` with
   `V3_CERTIFICATION_WALK_NOT_YET_WIRED` (`:438–454`); the verifier CLI (`:531–539`) has
   `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`,
   `--certification-surface` — **no app/bundle argument**; `derive_stage_b_v3_verdict` is defined at
   `src/gate0/feasibility/macos_stage_b_verdict.py:1558` and `grep` finds importers only under
   `tests/gate0/unit/` — **no production caller**. Every entitlement statement in the package is therefore
   producer-authored.
2. **Allowlist closure — no Tier-0 implementation.** `MEASURED`: `grep -rn` for
   `ENTITLEMENT_ALLOWLIST_VIOLATION` / allowlist-closure across `scripts/`, `src/`, `docs/gate0/` returns
   **no matches**; the implemented rule is the four-key denylist at
   `src/gate0/feasibility/macos_stage_b_verdict.py:78–85`. §5.6 closure is Tier-1 work and generation B
   must not be described as allowlist-protected (design `:930–935`).
3. **Cryptographic owner attestation.** R1/R12 stand: A11's and A14's content is producer-authored; a
   dishonest producer can substitute `S` after the build (RC2 V9). Reinforcing evidence `MEASURED`:
   `scripts/target-safety-validate.py:261` accepts a **caller-supplied `--entitlement-inventory` path** —
   exactly the D-2 channel §6's V1 is meant to remove.
4. **Durable home for the measured bundle** (R10) unless OD-9 chooses retention; and, relatedly, the
   baseline's subject is untracked, non-ignored scratch (`MEASURED`, §7.1). This is a live conflict with
   §5.1 clause 2 that the design itself discloses.
5. **Off-host / later-date reproducibility** (R3), `codesign`/`swift build` network behaviour (R7,
   `NOT_OBSERVED`), and any live-probe evidence.
6. **Value-level entitlement closure at Tier 0.** §5.6 bounds *keys*, not the *values* of the read-only /
   read-write arrays; at Tier 0 only B1 covers that, and only while its subject and host hold (§7).

`EDITORIAL_INFERENCE`: with Tier 0 alone, an honest generation-B package is best described as
*"render- and render-input-byte-reproducible, with a content-addressed pre-build freeze, a closed-set
post-build re-verification, an additive-child evidence commit, and a baseline-relative predicate that is
byte-exact but host-dependent — with entitlement evidence that is not verifier-derived and allowlist
closure that is declared but not fireable."* No stronger phrasing is supported.

---

## 9. Deliverable 7 — rejected alternatives, with reconsideration triggers

| Rejected alternative | Reason | Reconsideration trigger |
|---|---|---|
| **Keep a pre-build manifest but remove A17 from its list** | Cycle-free, but a pre-build manifest must still digest artifacts the lifecycle later finalizes (A12, A16) unless those are also split, and it buys nothing that `git cat-file -p S:<path>` does not already deliver. `S` **is** the manifest. | If a downstream authority or an external auditor requires a *pre-build*, `shasum -c`-verifiable file and cannot run `git`: reintroduce a pre-build manifest that digests **only** the pre-build-final set `{A1, A2, A5, A7, A15}` and explicitly excludes itself, A12 and A16. That variant is cycle-free and is the acceptable fallback. |
| **Keep A17 but remove A14 from A17's list** | A17 then merely restates the anchor set, which must be a normative constant rather than an artifact; and A17 would still digests A14 while the (post-build) A14 digests A17 — the cycle simply reverses. | None. Dropping A17 dominates. |
| **Two-commit model with mutable paths (the current design)** | `E`'s tree contradicts `S`'s tree at `A12`/`A16` (design `:470`, `:474`), which is the mechanism of MC-2 and violates the no-rewrite rule. | None. ADDITIVE-CHILD strictly dominates. |
| **Single commit after the build (the predecessor design)** | No immutable pre-build home; §5.1 clause 1 unsatisfiable; MB-4/MB-5 (`:1354`, `:1443`). | None at Tier 0. |
| **Anchor recorded in the run ledger / a mutable text file** | The design's own withdrawal at `:730–735`: mutable text in the tree the anchor polices, never required to be committed before the build, ambiguous. `MEASURED`: the surrounding untracked tree is not gitignored, so it is unconstrained. | None. |
| **`set -C` / noclobber as the no-overwrite mechanism** | Design `:860–867`: shell noclobber blocks shell redirection, not the child Python process's own `write_text` (`stage-b-discover-host.py:126`) / `write_bytes` (`stage-b-render-entitlements.py:26`). `MEASURED` by reading both. | None. Use `O_EXCL` at Tier 1 (design `:962`). |
| **Normalizing `Cellar → /opt/homebrew/opt`** | Design `:875–878`: needs a renderer change, structurally undone by the renderer's `resolve()`, and replaces byte-pinned authorization with version-loose indirection. `MEASURED`: `stage-b-render-entitlements.py:8` calls `pathlib.Path(...).resolve()`. | None. |
| **Substituting a semantic / key-set equivalence for byte identity** | Design `:879–880` and §6 `:937–942`: it would duplicate B1 and constitute new architecture; and it is strictly weaker in the substitution dimension (§7.4 O-3). | Only under an explicit owner authority amendment, i.e. OD-1(b)-class re-anchoring. |
| **Dropping the manifest entirely (commit object only)** | §5.1 clause 2's retention audit and the design's stated `shasum -c` ergonomics need a path→digest list; one post-build manifest costs one file and adds no edge. | None. |
| **Per-artifact `.sha256` sidecars** | Multiplies artifacts (17 → ~30+) for no property gain over one manifest, and multiplies the coupling surface the design is trying to reduce. | Only if artifacts must be verified independently of the package (e.g. a distributed verifier that receives single files). |
| **Signed tag / external notary / sigstore-style attestation to close R1/R12** | New architecture, a new dependency, and potentially network egress — outside Tier 0 and outside the Gate-0 local-only, minimal envelope (`AGENTS.md` rule 17). | If a threat model names a **malicious producer** (not an accidental clobber), or a later gate requires cross-party verification, or an owner requires the "which `S` is `S`" residual (RC2 V9) to be closed. |
| **Making the anchor set an artifact (A17 in any form)** | The set of frozen things must not be one of the frozen things; that containment is MC-1. | None. |
| **Evaluating B1 at C7a (the predecessor binding)** | A3 does not exist before the build (`:755–756`; R-B §13). `MEASURED`: A3 is created at C9. | None. |

---

## 10. New finding — retention vs data minimisation (proposed `OD-C1`; **not decided here**)

`MEASURED`:

- `design:416` commits `A1` — the **verbatim** `host-discovery.json` — into tracked evidence in `S`, and
  `design:873–884` states "No hand-editing of a captured discovery."
- The retained discovery's `signing.common_name` is an Apple Development leaf common name that **embeds a
  personal email address** (deliberately not reproduced here). Its sha1 fingerprint is
  `b1b36c5e3c14afba93088bedca6600ab8c0c99c7`. `scripts/stage-b-discover-host.py:25–32` writes that field
  unconditionally.
- `docs/gate0/runs/**` is **not** gitignored (`git check-ignore -v docs/gate0/runs/probe/host-discovery.json`
  exit 1), so the generation directory committed in `S` lands in durable git history.
- The design text contains **zero** occurrences of `redact` / `PII` / `privacy` / `email` / `sanitiz` /
  `minimiz` (`grep -n -i` exit 1). R1–R14 do not mention it; RC2 and R-B do not mention it.

`EDITORIAL_INFERENCE`: byte-exact retention of `A1` durably publishes a personal email address with **no
design provision at all**, and the design's own byte-exactness requirement plus §5.8's no-hand-edit rule
forbid the obvious fix. This is the sharpest instance of the §4 three-way tension: INPUT IMMUTABILITY and
PACKAGE RETENTION are in direct conflict with data minimisation, and the lifecycle currently resolves it
by silently choosing retention.

Options (owner decision; **OD-C1 is proposed, not decided, and is distinct from OD-1…OD-9**):
- **C1-a accept and disclose**: commit `A1` byte-exact and record the disclosure. Zero new machinery;
  publishes the email permanently.
- **C1-b declared deterministic minimisation projection**: derive the *render-relevant-only* projection of
  the discovery and retain that as `A1'`, recording the projection rule in `A5`. This does **not** perturb
  `A2`, because the renderer reads only `roots.*` (8 keys), `tool_dependency_roots` and
  `python_dependency_roots` (`MEASURED`, `stage-b-render-entitlements.py:13–20`) and never reads
  `signing`. Cost: `A1'` is a new input artifact with its own digest, the projection rule must be
  normative, and it is arguably a Tier-1 change if it must be machine-enforced inside the discovery
  script rather than a separate declared step.
- **C1-c retain the digest but not the bytes**: `A1`'s digest is recorded and the bytes live outside git.
  This **conflicts with §5.1 clause 2** and with `EVIDENCE_NOT_RETAINED`; it needs an explicit
  owner-authorized exception, and it would make B1's subject even less durable than it already is (R10).

I recommend nothing here; the point is that the three-way separation must name this conflict explicitly
rather than leave it to whoever runs the generation.

---

## 11. Commands run / observed (representative)

```
git rev-parse --abbrev-ref HEAD ; git rev-parse HEAD ; git status --porcelain
git rev-parse origin/main                                   -> e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
git hash-object <design>                                    -> 1454b4649872905ef49d12191ddfaf6e96d0481d
shasum -a 256 <design>                                      -> 60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6
wc -l <design>                                              -> 1593
sed -n '469p;472p;475p;493p;494p;512p;748p' <design>        # A11/A14/A16/A17 rows read verbatim
python3 <text check over <design> lines 469/472/475>        # ids per row; cycle + forward-edge enumeration
shasum -a 256 .stage-b-build/{StageBSandboxRunner.entitlements,codesign-entitlements.txt,
  designated-requirement.txt,host-discovery.json}           # see §7.1
python3 <in-memory re-derivation of the renderer over the retained discovery, no writes>
  -> 803 B / 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
  -> byte-identical to retained StageBSandboxRunner.entitlements   -> sha256(A2) != c6e5d058...
python3 -c <read roots/signing/tools from retained host-discovery.json>
git check-ignore -v .stage-b-build/host-discovery.json       -> exit 1 (NOT ignored)
git check-ignore -v docs/gate0/runs/probe/host-discovery.json -> exit 1 (NOT ignored)
ls docs/gate0/runs                                            -> No such file or directory
ls -d /opt/homebrew/Cellar/mpg123/1.33.7/lib /opt/homebrew/Cellar/zstd/1.5.7_1/lib  -> both present
sed -n '425,460p;520,545p' scripts/verify-stage-b-sandbox.py  # V1 stub + CLI surface
grep -rn "derive_stage_b_v3_verdict"                          # importers: tests only
grep -rn "ENTITLEMENT_ALLOWLIST_VIOLATION" scripts/ src/ docs/gate0/   -> no matches
sed -n '78,88p;208,216p' src/gate0/feasibility/macos_stage_b_verdict.py # denylist
sed -n '254,265p' scripts/target-safety-validate.py           # --entitlement-inventory (caller path)
grep -n -i "redact|PII|personal data|email|privacy|sanitiz|minimiz" <design>  -> no matches
for f in <5 scripts>; do git hash-object $f; shasum -a 256 $f; done
```

No command performed a fetch, a network call, a build, a `codesign`, a discovery run, a model or
dependency operation, or any write outside this memo.

---

## 12. `NOT_OBSERVED` register

| Item | Why `NOT_OBSERVED` |
|---|---|
| The on-host `host-discovery.json` **for a generation B** | Generation B does not exist. §7's measurements are over the **retained** generation-A-era scratch, which is a legitimate but different subject; the mapping "retained entitlements file == A2-candidate" is `MEASURED` by byte-identity, not assumed. |
| `sha256(A3)` for generation B; whether B1 would pass on a fresh build | No build/sign was run (prohibited). B1's literal and the retained subject were measured; a generation-B A3 is `NOT_OBSERVED`. |
| `codesign` / `swift build` network behaviour (R7) | Requires network monitoring, prohibited. |
| Whether any of `PREBUILD_ANCHOR_NOT_FROZEN`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `EVIDENCE_NOT_RETAINED`, `EVIDENCE_PACKAGE_*` has an implementation | Normative design conditions only; `grep` found no implementation for the allowlist code, and none of these was executed. |
| The internal format/base path of `A11`'s `package_digests` and `A13` | Unspecified in the text; this is why `EVIDENCE_NOT_RETAINED`'s path-only caveat cannot be excluded. |
| The **effective** per-child reasoning effort for this lane | The harness exposes only a session-level default (same limitation as R-B §15). |
| Whether a real generation-B package would pass the retention audit and the additive-child check | Package does not exist; the invariants are *specified*, not *executed*. |

---

## 13. Unresolved blockers

- **No blocker for this lane's scope.** The lifecycle design is delivered; the MC-1/MC-2 findings are
  independent confirmations of the parent's statement, plus three additional forward edges (F5, F6, F7).
- **Carried forward to the owner (not mine to decide):** OD-1 (baseline predicate identity — §7.4);
  OD-9/R10 (durable home for the measured bundle); the proposed **OD-C1** (§10, retention vs
  minimisation). Each is a decision, not a defect.
- **Not fixable at Tier 0 and therefore not claimed:** V1's host surface, §5.6 allowlist closure, and
  `O_EXCL` machine enforcement (design §7 Tier 1, `:962`).
- **Threat-model boundary, disclosed not closed:** nothing pins *which* commit is `S`, so a dishonest
  producer can substitute it (RC2 V9; design R1/R12). Closing it needs an external notary or signed tag
  (§9).

---

## 14. One-line verdict

The one-way lifecycle hypothesis is correct — and the current design violates it by placing the manifest
(`A14`) pre-build and inside the set it anchors; dropping `A17`, re-scoping `A14` to a self-excluding
post-build RESULT MANIFEST, making `A16` result-only and `A12` single-write, and adding the two mechanical
invariants CLOSED ANCHOR SET and ADDITIVE-CHILD eliminates MC-1, MC-2 and the three further forward edges
with no new stage, no new predicate, no Tier-1 dependency and no OD-1…OD-9 decision — while three
properties remain honestly out of reach at Tier 0 (verifier-derived entitlement evidence, allowlist
closure, cryptographic owner attestation) and one previously undisclosed conflict (retention vs data
minimisation, §10) needs an owner decision.
