# Gate-0 Recovery **Evidence DAG** — Design Specification

**Run:** `run-20260920-gate0-recovery-evidence-dag-spec`
**Author:** Gate-0 coordinator (DeepSeek Harness, `deepseek-flash` / reasoning `high`), sole canonical integrator.
**Spec-writing base SHA:** `46c382acebd5f2101f9c246fb0cdc1cdee18c426`
(`origin/controller/gate0/portfolio-v1`, verified at the start boundary).
**Canonical `main`:** `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — unmodified, verified at both boundaries.
**Design direction:** accepted from
`docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md`
(status `GATE0_RECOVERY_EVIDENCE_ARCHITECTURE_REDESIGN_READY_FOR_REVIEW`), **Option B′**.

**Status:** `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_DRAFT` → four independent review lanes (`R1`–`R4`), then the
terminal disposition in §16. This is a **design specification**, not a certification, not a plan, and not
an implementation authorization. **No `PASS` is claimed** for Gate 0, Stage B, this specification, or any
generation. Nothing in this document is a runtime result.

---

## 1. Authority, scope, and what this document does not do

### 1.1 Authority chain

| Item | Value / reference |
|---|---|
| Shared contracts (DO NOT MODIFY) | `docs/architecture/CANONICAL_CONTRACTS.md` (blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`) |
| Governing C² specification | `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` — revision 6, FINAL-OWNER-APPROVED; file blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`. **Byte-unchanged by this turn.** |
| Frozen v3 implementation plan | `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` — revision 9; blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`. **Byte-unchanged.** |
| Historical recovery design | `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` — 1593 lines; blob `1454b4649872905ef49d12191ddfaf6e96d0481d`; sha256 `60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6`. **Disposition `REPLACE_WITH_HISTORY`; byte-unchanged; not patched again.** |
| Architecture-reset review | `docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md`. **Byte-unchanged.** |
| Prior-findings completeness source of truth | `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md` (227 rows) |
| Lane evidence consumed | `LANE-A` (DAG), `LANE-B` (owner authority), `LANE-C` (lifecycle), `LANE-D` (security), `LANE-E` (minimality), `LANE-F` (completeness) — same run directory. Referenced, not reproduced. |
| Formal state surface | `docs/gates/gate0/COORDINATOR_STATE.md` — **byte-unchanged by this turn** |

### 1.2 What this specification does

It defines a **replacement evidence lifecycle** — a strict one-way evidence DAG — for a future
Generation B, and it resolves the four corrections the architecture review left open (`C-1`…`C-4`,
§2.2). It defines artifacts, creation stages, digest-edge direction, predicates, the owner-ruling
contract, privacy rules, the failure vocabulary, the implementation boundary, and reconsideration
triggers.

### 1.3 What this specification does not do

- It does **not** authorize implementation, a plan, a live probe, or a generation execution.
- It does **not** rewrite, patch, or supersede the historical recovery design, the architecture-reset
  review, the C² specification, the revision-9 plan, or `COORDINATOR_STATE.md`.
- It does **not** take any owner decision. `OD-1`…`OD-9` and Lane B's `OPEN-B1`…`OPEN-B7` remain
  **undecided by the owner**. Where this specification would otherwise pre-empt one of them in the
  fail-**open** direction, it declines to do so and fails closed until the owner decides — that is the
  treatment of `OPEN-B2` in §9.8, and it is *not* a decision. `OD-C1`'s privacy question is likewise
  resolved only at the architectural-policy level (§10.4).
- It does **not** require, and must not be read as claiming, cryptographic attestation of any owner act
  (spec §42; §9.5).

---

## 2. The architecture, and the four review corrections

### 2.1 Selected direction

Option B′ replaces the A1–A17 evidence model with a strict one-way evidence DAG in which:

- the security branch is an **input** resolved from repository history, never a result the generation
  authors;
- **no artifact is rewritten after its freeze** (single-writer, no hybrid pre/post-build paths);
- **no pre-build artifact depends on a post-build value**;
- the result manifest is created **last** among result artifacts and **excludes itself**;
- the evidence package is a **pure-addition** child of the frozen anchor.

### 2.2 Corrections applied to the review

| # | Review defect | Resolution in this specification |
|---|---|---|
| **C-1** | The review states "13 nodes / 9 stages" but enumerates `S0`…`S13` and `N0`…`N9`. | **All 14 entity identifiers are retained and the counts are stated correctly: 14 nodes, 9 stages.** No entity was removed or folded for cosmetic continuity. To make 9 stages true rather than asserted, the review's write-free post-build verification step (`N6`) and its measurement step (`N7`) are **genuinely merged** into one stage `N5`, because both are read-only evaluations that consume the build output and produce the same class of result. `N8`'s three artifacts are ordered by three explicit **sub-stages** that are not stages. §3.4 states **14 nodes, 9 stages, 3 sub-stages**. |
| **C-2** | `S10` digests `S11` and `S12`, all in one stage, with no sub-order. | Imposed: **`N6a` finalize `S11` → `N6b` finalize `S12` → `N6c` create `S10` last.** `S10` may digest `S8`, `S9`, `S11`, `S12`. `S10` **excludes itself, any future package value, and `E`'s commit SHA**. `S11` and `S12` **must not** digest `S10`. Direction proved in §4.3–§4.4. |
| **C-3** | Raw `host-discovery.json` contains non-governing personal information. | Raw discovery is **not** a tracked Generation-B evidence artifact and is **not** required as byte-exact package content. It is replaced by `EFFECTIVE_RENDER_INPUT_SNAPSHOT` (`S1`), a deterministic canonical projection containing **only** the fields the renderer actually consumes. Generation B's renderer consumes the frozen snapshot directly, which **requires a small Tier-1 implementation phase before execution**. This is **not** a no-code Tier-0 generation. §10, §12.2. |
| **C-4** | Guarantee 6 (verifier-derived signed-bundle evidence) is unenforceable today. | It is a **hard precondition**, not a disclosure. `GENERATION B MUST NOT EXECUTE` until the Tier-1 mechanisms of §12.2 exist and are verified. Old Option C is no longer a competing architecture; it is the **machine-enforcement prerequisite of B′**. §12. |

---

## 3. Artifact model

### 3.1 Nodes

Identifiers `S0`…`S13` are the review's, retained for cross-reference. Every node has exactly one
**creating stage**, exactly one **owner**, and at least one **consumer**.

| ID | Semantic name | Purpose | Created at | Owner | Digest / identity home | Consumed by |
|---|---|---|---|---|---|---|
| `S0` | `HISTORICAL_HEAD` — pre-existing substantive head `H` + Generation A's sealed terminal record | provenance root; not a file this specification creates | by reference (pre-existing commit) | repository history | its commit SHA, the ancestry anchor for `S5`/`S6` | `P1` ancestry resolution, the `S7` parent rule |
| `S1` | `EFFECTIVE_RENDER_INPUT_SNAPSHOT` | privacy-minimized, deterministic, canonical representation of **exactly** the inputs the renderer consumes | `N2` | producer | bytes pinned in `S7`; digest recorded in `S11` | the renderer (its only render input), the anchor check, `P19` |
| `S2` | `RENDERED_ENTITLEMENTS` | the exact bytes intended for signing | `N2` | producer (unchanged renderer) | bytes pinned in `S7`; digest recorded in `S11` | the sign boundary, the anchor check, `P7`, `P19` |
| `S3` | `RUN_CONFIG` | exact `argv`, output root **and its source**, `execution_mode`, generation identity, applicable spec/plan blobs, and the **echoed** ruling reference | `N2` | producer | bytes pinned in `S7`; digest recorded in `S11` | `S2` (the output-root **value**), the sign boundary, `P12`, `P17`, `P19` |
| `S4` | `SOURCE_IDENTITY` | tool/source blobs and version identity; signing identity as **derived opaque values** only (§10.4) | `N1` | producer | bytes pinned in `S7`; digest recorded in `S11` | the sign boundary, `P18`, `P19` |
| `S5` | `OWNER_RULING` | the external security-branch decision (§9) | **before the generation**, owner-authored | **owner** | referenced by authority ref + path + blob + commit + strict ancestry + `policy_decision_id`; never self-digested | the branch resolver, the `S3` echo target, `S11`, `S12` |
| `S6` | `OWNER_DELTA` | explicit supersession delta; **present only** on the `OD-1(b)` path | **before the generation**, owner-authored | **owner** | same reference form as `S5` | `P10` (verifier-computed delta) |
| `S7` | `PREBUILD_ANCHOR` — commit `A` | content-addressed commit of the immutable pre-build set | `N3` | producer (commit creation only; content is `S1`…`S4`) | **its own commit SHA is its identity, assigned by the container** — no path **inside `S7`'s tree** records it | the anchor check, the package parent rule, `P11` |
| `S8` | `SIGNED_ENTITLEMENT_EXTRACTION` | verifier-derived post-build bytes (`codesign -d --entitlements :-`, **stdout only**) | `N5` | **verifier** | digest recorded in `S10` | `P8` (B1), `P9`, `P16`, `S11`, `S12` |
| `S9` | `SIGNED_APP_IDENTITY` | signed-byte identity (sorted per-file digests) of the bundle the verifier **built** | `N5` | **verifier** | digest recorded in `S10` | `P9`, `P12`, `S11`, `S12` |
| `S10` | `RESULT_MANIFEST` | post-build digest home; **created LAST among result artifacts**; self-excluding; carries the ruling-consumption record | `N6c` | producer | self-excluding; its own integrity comes from `S13`'s tree | `S13`, `P11`, `P5` |
| `S11` | `VERIFICATION_RECORD` | predicate results, anchored-set re-check, resolved branch, and the independent resolution of `S5` | `N6a` | producer | digest recorded in `S10` | `S12`, `S10` |
| `S12` | `REPRODUCIBILITY_ATTESTATION` | deterministic re-render proof, non-vacuity controls, verifier-computed supersession delta | `N6b` | producer | digest recorded in `S10` | `S10` |
| `S13` | `EVIDENCE_PACKAGE` — commit `E` | pure-addition child of `S7` | `N7` | producer | content-addressed commit SHA | the retention and audit surface |

**Digest homes are single-valued and ordinal-consistent.** `S1`…`S4` are pinned by the immutable `S7`
commit; their digests are *computed by the verifier at `N5`* and recorded in `S11` (they are **not**
entries in `S10`, which lists only `S8`, `S9`, `S11`, `S12`). **No path inside `S7`'s tree records
`S7`'s own commit SHA**; `S10`, created after `S7`, **may** name it because `ord(S7)=4 < ord(S10)=8`
(§4.3), and that is the only lawful in-graph home for it. Nodes sharing an ordinal are **mutually
digest-independent**.

`S6` is **conditionally present**: it exists if and only if the resolved branch is `OD-1(b)`.
**Always-present node count = 13. Declared node count = 14.** Both figures appear here deliberately and
must not be conflated.

### 3.2 Nodes the historical design had that this specification does not

- `A17` (`signer-input-anchors.json`) — **dropped.** Its digest values are already covered by the Git
  tree of `S7`, and a separate anchor artifact is a redundant digest home and the direct cause of the
  `A14 ↔ A17` mutual cycle (`MC-1`). **The anchor set is a normative verifier constant, never an
  artifact.**
- `A12` (`generation.json`) — **demoted out of the evidence graph.** Non-load-bearing, consumed by no
  predicate; its surviving content is a subset of `S3`.
- `A16` (`baseline-identity.json`) — **split by immutability timing.** The owner-sourced selector is
  `S5`; the B1 result is a field of `S11`; the supersession delta is `S6` plus the verifier-computed
  value in `S12`. **No path has a pre-build half and a post-build half.**
- The pre-build `MANIFEST.sha256` — **not recreated.** `S7`'s Git tree *is* the manifest.

### 3.3 What is deliberately retained from the historical design

Credited and carried forward unchanged in substance: B1's byte-exact baseline predicate and its
constant; the scratch-copy build/sign procedure and its three simultaneous preconditions (`RD-1`); the
path-provenance retention audit; and the `MB-4` correction that a predicate must not be bound to a stage
where its condition is false on a correct run.

### 3.4 Counts (declared, correct, and mechanically checkable)

| Quantity | Count | How it is checkable |
|---|---|---|
| Nodes | **14** (`S0`…`S13`) | count of §3.1 rows |
| Nodes always present | **13** (`S6` conditional) | §3.1 note |
| Stages | **9** (`N0`…`N8`) | count of §4.1 rows |
| Sub-stages | **3** (`N6a`, `N6b`, `N6c`) | §4.2 |
| Predicates | **19** (`P1`…`P19`) | count of §6 rows |
| Distinct failure codes | **31** | count of §11.1 rows |
| Ranked ordinals | **10** groups (`0`…`9`) | §4.3 |
| Indexed invariants | **11** (`I-1`…`I-11`) | §5 |
| Verification checks | **23** (`V-1`…`V-23`) | §13 |

---

## 4. Stage ordering, sub-order, and acyclicity

### 4.1 The nine stages

| Stage | Action | Writes | Fails closed on |
|---|---|---|---|
| **N0** | Record `S0` (pre-existing head + Generation A's sealed terminal record), by reference | nothing | — |
| **N1** | Reference the external `S5` `OWNER_RULING` (`S6` `OWNER_DELTA` only on the `OD-1(b)` path); freeze `S4` `SOURCE_IDENTITY` | `S4` | `OWNER_RULING_*` |
| **N2** | Capture `S1`; render `S2` from `S1` **only**; write `S3` | `S1`, `S2`, `S3` | `RENDER_INPUT_NOT_FROZEN`, `OUTPUT_ROOT_AMBIGUOUS` |
| **N3** | Freeze `S7` (commit `A`) whose parent is `S0`, adding **exactly** `{S1, S2, S3, S4}`; then re-read every anchored path from the commit object | `S7` | `PREBUILD_ANCHOR_NOT_FROZEN` |
| **N4** | Build and sign from **scratch copies only** | scratch only (never a tracked path) | `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `SIGNING_IDENTITY_DRIFT` |
| **N5** | Post-build verification **and** measurement (read-only): anchored byte re-check, sign-boundary comparison, verifier-derived `S8`, `S9`, target-safety result | `S8`, `S9` | `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `SIGNED_BYTES_NOT_VERIFIER_DERIVED`, `TARGET_SAFETY_NOT_VALIDATED` |
| **N6** | Result artifacts in sub-order `N6a` → `N6b` → `N6c` (§4.2) | `S11`, `S12`, `S10` | `RENDER_NOT_BYTE_REPRODUCIBLE`, `REPRODUCIBILITY_PROOF_VACUOUS`, `SUPERSESSION_DELTA_INVALID`, `RESULT_MANIFEST_NOT_FINAL` |
| **N7** | Commit `S13` `EVIDENCE_PACKAGE`, a pure-addition child of `S7` | `S13` | `EVIDENCE_PACKAGE_NOT_ADDITIVE`, `EVIDENCE_NOT_RETAINED`, `EVIDENCE_REFERENCE_UNRESOLVED` |
| **N8** | Generation-B execution gate — the eligibility precondition of §12 | nothing | `GENERATION_B_TIER1_GATE_UNMET` |

**That table has nine rows.** The count is stated because `C-1` exists: the review's own identifiers were
inconsistent with its stated counts, and the same error is available here.

**The one genuine merge.** The review separated a write-free post-build verification step (`N6`) from its
measurement step (`N7`). In this specification they are **one stage, `N5`**: the anchored-set byte
re-check, the sign-boundary comparison, and the production of `S8`/`S9` are all read-only evaluations
over the same build output, share one failure class, and write nothing tracked. Merging them is a real
structural simplification, not a renumbering.

`N8` is a **gate stage**: it creates no artifact and produces no evidence. It is an explicit, named,
mechanically evaluated precondition, so that "Generation B must not execute" is a checkable statement
rather than a sentence in a document.

**Order:** `N8` is evaluated **before entry** to any Generation-B lifecycle and re-asserted before `N7`;
the lifecycle order is `N0 → N1 → N2 → N3 → N4 → N5 → N6 → N7`.

### 4.2 Sub-order inside `N6`

| Sub-stage | Artifact | Constraint |
|---|---|---|
| `N6a` | `S11` `VERIFICATION_RECORD` | may digest `S1`…`S4`, `S7`, `S8`, `S9`; **must not** digest `S10` or `S12` |
| `N6b` | `S12` `REPRODUCIBILITY_ATTESTATION` | may digest `S1`, `S2`, `S8`, `S11`; **must not** digest `S10` |
| `N6c` | `S10` `RESULT_MANIFEST` | may digest `S8`, `S9`, `S11`, `S12`; **must exclude itself, any future package value, and `E`'s commit SHA** |

`S10` **may** name `S7`'s own commit SHA (`ord(S7)=4 < ord(S10)=8`); that is its only lawful in-graph
home. `S10` may also carry `S0`'s commit SHA, an already-existing pre-existing value (`ord(S0)=0`). No
artifact's bytes depend on a value created at a later ordinal (`I-6`). The one direction of the `S2`/`S3`
relation is: `S2` consumes the output-root **value recorded in** `S3`; `S3` does not consume `S2`.

### 4.3 Digest-edge contract (`I-1`)

**`I-1` — Digest-edge acyclicity.** Assign every artifact an ordinal: `S0`=0; `S5`,`S6`=1; `S1`,`S2`,`S3`=2;
`S4`=3; `S7`=4; `S8`,`S9`=5; `S11`=6; `S12`=7; `S10`=8; `S13`=9. For every digest relation `X → Y`
("`X`'s bytes depend on `Y`'s identity or bytes"), `ord(Y) < ord(X)` must hold. `S6` is
conditionally present and has no effect on any ordinal's value.

*Consequence.* A strict total order with no self-edge cannot contain a cycle, so the digest graph is a
DAG **by construction**, not by assertion. This is what `MC-1` falsified in the historical design and
what `I-1` makes unrepresentable. **Nodes sharing an ordinal are mutually digest-independent**: if
`ord(X) = ord(Y)`, neither `X → Y` nor `Y → X` is representable. Every declared consumption relation in
§3.1 must therefore join strictly different ordinals in the correct direction; §13's `V-4` checks exactly
that, cell by cell.

### 4.4 Explicit direction proof for the `C-2` sub-order

- `S10` digests `S11` ⇒ `ord(S11)=6 < ord(S10)=8`. **OK.**
- `S10` digests `S12` ⇒ `ord(S12)=7 < ord(S10)=8`. **OK.**
- `S11` must not digest `S10` ⇒ would require `ord(S10)=8 < ord(S11)=6`. **Forbidden by `I-1`.**
- `S12` must not digest `S10` ⇒ would require `ord(S10)=8 < ord(S12)=7`. **Forbidden by `I-1`.**
- `S10` excludes itself ⇒ no edge `S10 → S10`; `ord` is strict. **OK.**
- `S10` excludes `E`'s commit SHA ⇒ `ord(S13)=9 > ord(S10)=8`, so an edge `S10 → S13` is forbidden.
  `S10` may name `S7`'s SHA (`ord(S7)=4 < 8`) and `S0`'s SHA (`ord(S0)=0`). **OK.**
- No path inside `S7`'s tree mentions `S7`'s SHA: an artifact would have to contain the hash of the
  commit that contains it, which has no fixed point. `S7`'s SHA is recorded forward only, in `S10` and
  in the run ledger.

The direction is therefore **`S11` → `S12` → `S10`**, never the reverse, and the cycle the review's
description permitted is structurally unavailable.

### 4.5 Topological order

The **lifecycle** order is a partial order over stages; the gate stage `N8` is evaluated **before entry**
and re-asserted before `N7`, and writes nothing, so it appears first here without being part of the
lifecycle sequence.

```
N8  (gate: eligibility, no writes)                                     ord —
N0  S0                                                                 ord 0
N1  S5, S6 (owner-authored, referenced)  ·  S4                         ord 1, 1, 3
N2  S1  →  S2  →  S3                                                   ord 2, 2, 2
N3  S7  = commit(S1, S2, S3, S4)                                       ord 4
N4  (build/sign from scratch copies)                                   ord —
N5  S8, S9   (verifier-derived; re-check anchored bytes)               ord 5
N6a S11                                                                ord 6
N6b S12                                                                ord 7
N6c S10   (LAST among results; self-excluding)                         ord 8
N7  S13 = pure-addition child of S7                                    ord 9
```

---

## 5. Structural invariants

| # | Invariant | Formal statement | Class it kills |
|---|---|---|---|
| **I-1** | Digest-edge acyclicity | §4.3–§4.4; every digest edge strictly decreases the ordinal | `RC-A` (`MC-1`) |
| **I-2** | Closed prepaid anchor set | The anchored set is **exactly** `{S1, S2, S3, S4}` — a normative verifier constant, never an artifact. No unanchored entry; no anchored-but-unchecked artifact | `MC-2` blast radius |
| **I-3** | Additive package | `git diff --diff-filter=MDRT --name-only S7 S13` is **empty**, and every path in `S7`'s tree is present and byte-identical in `S13`'s tree | `RC-B` (`MC-2`) |
| **I-4** | No hybrid artifacts | No path is written at two stages. An artifact's bytes are final at its creating stage, or it is not an artifact | `RC-B` |
| **I-5** | Owner-only branch in-edges | Every security-branch selector has in-edges **only** from owner nodes (`S5`, `S6`) and is resolved from repository history strictly prior to `S0` | `RC-C` (`MC-3` E-i) |
| **I-6** | No future reference | No artifact's bytes depend on a value created at a later stage or sub-stage | `NB-C.1` ordering defect |
| **I-7** | Verifier-derived security truth | No security conclusion that governing authority requires to be verifier-derived may be satisfied by a producer-authored field | guarantee 7 / `LD-6` |
| **I-8** | Byte/semantic discipline | Byte-exact identity and parsed semantic equality are never substituted for one another (§8) | guarantee 8 |
| **I-9** | Evidence minimization | A field may enter tracked evidence only if §10.1 admits it | guarantee 9 |
| **I-10** | No unbound normative field | Every normative field is consumed by a predicate, or it is not normative. A declared-but-unconsumed field is indistinguishable from an absent one and is a defect | `MC-3`, `O-14`/`O-15` |
| **I-11** | Doc size discipline | This specification is bounded (§15) | `RC-E` |

---

## 6. Predicates

**Enforcement class.** `MACHINE` = enforceable by a deterministic check on repository bytes **using
tooling that exists today**. `MACHINE (Tier-1)` = the predicate is machine-enforceable in form, and the
implementation that makes it fireable is the §12.2 prerequisite phase, which does **not** exist yet.
**A `MACHINE (Tier-1)` predicate must never be described as enforced.** There are no purely
`PROCEDURAL` predicates in this set: every predicate's condition is stated as a deterministic check, and
the honest limitation is *implementation availability*, not the absence of a check.

| # | Predicate | Stage | Kind | Defeats |
|---|---|---|---|---|
| **P1** | **Ruling resolution.** From the **authority reference** (a normative constant naming a tracked authority path), enumerate **every** ruling artifact that (i) is at that path in some commit **strictly prior to `S0`**, and (ii) admits this generation by `scope` (`generation_id` equal to this generation's identity, or an explicitly typed `STANDING`). Require **exactly one** admissible candidate. Then: the blob and commit resolve; the `sha256` of the bytes at that commit-path equals the recorded digest; `applicable_spec` and `applicable_plan` equal this generation's `S3` values; `authority` is recorded; `od_1_reading` is in the closed vocabulary; `decision = ALLOW`; and `expires_at`, if present, is in the future at the evaluation instant. Zero candidates, more than one candidate, or any failed check ⇒ fail closed and **force `OD-1(a)` (B1 mandatory)** | `N1`, re-asserted `N5` | `MACHINE` | fake `OD-1(b)`; `MC-3` E-i; producer election among multiple rulings |
| **P2** | **Fail-closed default.** Absent, unresolvable, digest-mismatched, not-prior, stale, superseded, expired, revoked, not-yet-effective, scope-mismatched, branch-conflicting, ambiguous (`P1` found ≠ 1 candidate), or already-consumed (`P5`) ruling ⇒ `resolved_branch := OD1_RETAIN` ⇒ **B1 mandatory**. **No generation-authored field can select the weaker branch** | `N1`, re-asserted `N5` | `MACHINE` | `MC-3` E-i; guarantee 3 |
| **P3** | **Branch echo consistency.** `S3`'s **echoed** ruling reference and branch equal what `P1` independently resolved. `S3` never *elects* the ruling; it records what the verifier resolved, and a disagreement is a fail-closed stop | `N1`, `N5` | `MACHINE` | `MC-3`; `O-14`/`O-15` write-only fields |
| **P4** | **Post-anchor amendment invalidation (strict).** An owner act that changes a predicate input **after `S7`** does **not** retarget this generation. It invalidates the anchor, and the **only lawful response is a new generation with a new anchor**. The branch-selection field's only permitted writer is the pre-build freeze | `N5` | `MACHINE` | the one-way DAG's fail-open hazard; `MC-2`/`MC-3` relapse through a "late amendment applied before the package commit" |
| **P5** | **One-shot consumption (anti-replay).** The ruling's `policy_decision_id` is recorded in `S10` and in `S11`. Resolution enumerates the committed generations reachable in repository history and requires that this `policy_decision_id` has not already been consumed by a **different** generation. A `STANDING` ruling is **not** exempt (§9.8) | `N1` (pre-check), `N6c`, `N7` | `MACHINE` | stale-ruling replay |
| **P6** | **Anchor byte equality.** For every path in the closed anchor set: `sha256(worktree p) == sha256(git cat-file -p S7:p)` | `N5` | `MACHINE` | rewrite-after-freeze (`MC-2`) |
| **P7** | **Sign-time byte binding.** The scratch bytes actually handed to the signer equal `S2` byte-for-byte; `sha256(scratch S1) == sha256(git cat-file -p S7:S1)` | `N4` | `MACHINE` (Tier-1 passthrough) | swapped input; signed-vs-rendered divergence |
| **P8** | **B1 on the verifier-derived extraction.** `sha256(S8) == c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` under `OD-1(a)` | `N5` | `MACHINE` | read-scope widening; guarantee 5 |
| **P9** | **Verifier-derived post-build measurement, bound to the built artifact.** `S8` and `S9` are produced by the verifier from the bundle at the path **derived from `S3`'s recorded output root and the `N4` build**, never from a caller-supplied CLI argument; and `S9`'s per-file digest set equals the verifier's own read of that same bundle. A producer-authored boolean, path, or inventory is never sufficient | `N5` | `MACHINE` (Tier-1) | the producer-authored C07 channel; `LD-6`; bundle swap (A-5); guarantee 7 |
| **P10** | **Verifier-computed supersession delta.** Under `OD-1(b)` the delta is computed by the verifier from `S6` plus the historically retained value; an empty-but-present delta does not satisfy it; `replacement_value` must equal the verifier's measurement | `N6b` | `MACHINE` | fake `OD-1(b)`; guarantee 4 |
| **P11** | **Reference closure and resolution.** Every reference any artifact declares resolves either to a path in `S13`'s tree, or to an external owner artifact (`S5`/`S6`) at the authority reference whose repository identity independently resolves and whose strict-ancestry requirement holds. No reference may resolve to an untracked path, scratch, or a non-`ALLOW` ruling | `N5`, `N6c`, `N7` | `MACHINE` | dangling/unconsumed fields; `EVIDENCE_REFERENCE_UNRESOLVED` |
| **P12** | **Generation identity separation.** A unique generation identity; a reused identity fails closed. **One identity concept, one code** (`GENERATION_IDENTITY_COLLISION`); the term "namespace reuse" is not used, so no second undefined concept exists | `N2` | `MACHINE` | stale scratch; identity collision; `N-12` |
| **P13** | **Result finalization order.** `S11` before `S12` before `S10`; `S10` excludes itself and `S13`'s commit SHA | `N6a`–`N6c` | `MACHINE` | the `C-2` cycle |
| **P14** | **Branch-token coherence.** The three branch-encoding fields are mutually constrained: `od_1_reading = a ⇔ baseline_policy = RETAIN_AND_APPLY`; `od_1_reading = b ⇒ baseline_policy = SUPERSEDED ∧ supersession_permitted = YES`. A vocabulary-valid but internally contradictory ruling fails closed (and therefore forces B1) | `N1`, `N5` | `MACHINE` | a contradictory ruling being read either way |
| **P15** | **Effectiveness.** `decision` is a **required** field; the ruling is effective only when `decision = ALLOW`. `expires_at` is evaluated at two instants — `N1` (pre-build) and `N5` (post-build) — and a ruling effective at `N1` but lapsed at `N5` fails closed. `revocation_ref` is dereferenced: if it names a revocation that exists at or before `N5`, the ruling is ineffective. Any of these ⇒ B1 mandatory | `N1`, `N5` | `MACHINE` | honoring a lapsed or revoked ruling that selects the weaker branch |
| **P16** | **Entitlement-key closure on the `OD-1(b)` path (normative, not optional).** Under `OD-1(b)`: the authority for the permitted key set is the same closed constant the specification declares for the permitted entitlement keys; every key in the verifier-derived `S8` must be in that set — **including keys the current evaluators ignore** — and the values of the permitted read-only/read-write arrays are bounded by `P10`'s verifier-computed delta | `N5` | `MACHINE` (Tier-1) | value-level widening on the branch that removes B1 (A-4) |
| **P17** | **Applicability and authority consumption.** `applicable_spec` and `applicable_plan` must equal the `S3` blobs of this generation, and `authority` must be non-empty and is recorded in `S11` as an attributed, dated, independently-read act. These fields are consumed here, not merely required | `N1` | `MACHINE` | a ruling for a different spec/plan; `I-10` violation |
| **P18** | **Signing-identity drift on derived values.** The bundle identifier, team identifier, designated-requirement form, and certificate-subject digest in `S4` must equal the verifier's own read of the built bundle (§10.4). No human-readable common name participates | `N4`, `N5` | `MACHINE` | signing-identity substitution; the `OD-C1` field class |
| **P19** | **Anchored-input digest recording.** `S11` records the digest of each of `S1`…`S4` as read from `P6`'s commit-object comparison. This is the pre-build artifacts' digest home and is explicitly **not** `S10` | `N6a` | `MACHINE` | an unrecorded or misplaced anchor digest |

**Discharge of proposed `OD-C1`.** The privacy question the review raised as `OD-C1` is resolved **at
the architectural policy level** by `I-9`, §10.2's closed render-input set, §10.3 and §10.4: tracked
evidence carries only the governing minimal input projection, and no human-readable certificate common
name, email address, or personal name may appear in any tracked artifact. No owner decision is taken,
and **no protected or private value appears anywhere in this specification**.

---

## 7. Pre-build anchor, build/sign boundary, result order, package rule

### 7.1 Pre-build anchor (`S7`)

- `S7` is **one commit** whose parent is `S0`'s commit, adding **exactly** `{S1, S2, S3, S4}`.
- The anchor set is a **normative verifier constant equal to the set of paths `S7` adds.** It is **not**
  an artifact. *The set of frozen things must not itself be one of the frozen things.*
- **No manifest lives inside that set**, and no member of it hashes itself. The Git tree is the
  content-addressed anchor; a redundant digest-home artifact would recreate the `MC-1`/`A14↔A17` cycle.
- **`S7`'s commit SHA is recorded forward only.** No path **inside `S7`'s tree** records it — such an
  artifact would have to contain the hash of the commit containing it, which has no fixed point. Its
  lawful in-graph homes are `S10` (created after it, `ord 4 < 8`) and the run ledger; it is also the
  package parent rule at `N7`. This is a single rule, not three.
- Immediately after creating `S7`, every anchored path is re-read **from the commit object**
  (`git cat-file -p S7:<path>`) and compared to the working tree; failure ⇒
  `PREBUILD_ANCHOR_NOT_FROZEN`.

### 7.2 Build/sign boundary

- Build and sign operate **only on scratch copies**. The build must never be pointed at a tracked
  evidence path; pointing it at `S1`/`S2` would let the build overwrite frozen bytes in place.
- The bytes the signer consumes must equal `S2` byte-for-byte, and the render must have consumed `S1`
  (the frozen snapshot) only — never a freshly re-run discovery.
- **Three simultaneous preconditions hold, or none** (retained from `RD-1`): the build root is a
  scratch root; the output root equals the value recorded in `S3`; the build is invoked from the
  canonical script copy. Satisfying only some of them makes `P8` false on an honest bundle.
- After build/sign, `N5` re-reads **all** anchored inputs from the commit object and verifies the
  working/scratch bytes used at the governed boundary match the frozen bytes.
- **No pre-build artifact is rewritten.**

### 7.3 Post-build result order

`measurements (S8, S9)` → `S11` → `S12` → `S10` last → `S13`. No result artifact may reference a
future result artifact (`I-6`). `S10` is self-excluding and excludes `S13`'s commit SHA.

### 7.4 Evidence package rule (`S13`)

- `S13` is a **pure-addition** descendant of `S7` with the exact Git topology `parent(S13) = S7`.
- Allowed diff, mechanically: `git diff --diff-filter=MDRT --name-only S7 S13` is **empty**, and every
  path in `S7`'s tree exists in `S13`'s tree with an identical blob. No modification, deletion, rename,
  or type-change of a pre-build path is allowed.
- **Reference resolution (`P11`), stated correctly.** Every package reference resolves either
  **(A)** to a path in `S13`'s tree, or **(B)** to an explicitly external `S5`/`S6` owner artifact whose
  repository identity is independently resolved and whose strict-ancestry requirement is satisfied.
  This specification deliberately does **not** assert a universal "everything must exist in `S13`" rule,
  because that would contradict the intentionally external owner artifacts.
- **Retention (two-branch rule, restored).** Every digest recorded in this generation's own artifacts
  (`S8`…`S12`) must resolve to a retained home, by **one of exactly two** branches:
  **(a)** the artifact is a path **present in `S13`'s tree**; or **(b)** it is a tracked repository path
  that **already existed at `S7`**. The mechanical check is `git ls-files --error-unmatch <path>`
  evaluated with the package **staged but not yet committed**, comparing `git hash-object <artifact>` to
  the tree's blob ids rather than to path strings. `.stage-b-build/`, the ephemeral scratch directory,
  and the build-products directory are never an acceptable home. `S8` and `S9` live under branch (a).
  Owner artifacts `S5`/`S6` are **not** covered by this rule; they are resolved by `P11`'s external arm.

---

## 8. Byte discipline

| Relation | Lawful form | Forbidden substitution |
|---|---|---|
| Scrarch bytes vs frozen render at the sign boundary | **byte-exact**: `bytes(scratch) == S2` | parsed equality |
| Anchored path vs commit object | **byte-exact**: `sha256(worktree) == sha256(git cat-file -p S7:p)` | parsed equality |
| B1 baseline | **byte-exact** on `S8` | any structural or key-set equivalence |
| Signed extraction vs rendered entitlements | **parsed equality** only: `parsed(S8) == parsed(S2)` — two legitimate serializations of the same plist | raw-byte equality across the serialization boundary |
| Generation-local reproducibility | `bytes(re-render) == S2` — **necessary but strictly weaker than B1** | presenting it as a satisfier of the baseline predicate |

Generation-local reproducibility **never** substitutes for the historical baseline-relative predicate
(guarantee 6 of the review's list). The two are separate predicates with no substitution relation.

---

## 9. Owner ruling contract

### 9.1 Artifact and home

- **Path (normative constant, one home only):** `docs/gates/gate0/rulings/<RULING_ID>.md`.
- **Machine-readable form:** Markdown carrying **one canonical-JSON fenced block**, whose bytes (the
  whole file at the pinned commit-path) are the digest subject, so the rationale and the machine-checked
  selection cannot diverge.
- **Rejected homes, with reasons.** `docs/decisions/` — no authority declaration; its only precedent is
  a licensing ADR. `docs/architecture/` — would create a second, drift-prone anchor home (the `MB-1`
  defect class). `docs/audits/` — inside the artifact it governs. A run-ledger prose section — the actual
  precedent, but producer-owned with no id, no digest, and no machine-checkable selection, so adopting
  it unchanged moves `MC-3` up one level rather than closing it. `docs/goals/**` — owned by the
  producer by contract.

### 9.2 Field set and closed vocabulary

Instantiated from `CANONICAL_CONTRACTS.md` §5 `policy_decision`, with Gate-0-specific fields:

| Field | Meaning | Required | Consumed by |
|---|---|---|---|
| `policy_decision_id` | unique ruling identity, `<RULING_ID>` | yes | `P1`, `P5` |
| `authority` | owner identity as recorded in the authoring commit | yes | `P17` |
| `decision_time` | when the decision was taken | yes | `P15` (records the instant against which `expires_at` is evaluated) |
| `expires_at` | validity end; **absent means no expiry only when `scope = STANDING`** | yes (may be `null`) | `P15` |
| `scope` | `generation_id` \| `STANDING` | yes (no default) | `P1` (candidate domain) |
| `decision` | **effectiveness state**: `ALLOW` \| `DENY` \| `EXPIRED` \| `REVOKED` | **yes** | `P15` |
| `od_1_reading` | the OD-1 branch selection: `a` \| `b` | yes | `P1`, `P14`, the branch resolver |
| `baseline_policy` | `RETAIN_AND_APPLY` \| `SUPERSEDED` | yes | `P14` |
| `baseline_value` | required when `baseline_policy = RETAIN_AND_APPLY` | conditional | `P8` |
| `supersession_permitted` | `YES` \| `NO` | yes | `P14` |
| `supersedes` / `superseded_by` | `<RULING_ID>` \| `none` | yes (may be `none`) | `P1`, `P4` |
| `revocation_ref` | `<RULING_ID>` or commit that revokes this ruling, or `none` | yes (may be `none`) | `P15` |
| `generation_applicability` | the generation identity, or `STANDING` | yes | `P1` |
| `applicable_spec` / `applicable_plan` | blob identities of the governed spec and plan | yes | `P17` |
| `superseded_value`, `replacement_value`, `owner_visible_delta`, `historical_value_retained` | the `OD-1(b)` supersession record | yes **under `OD-1(b)`** | `P10` |

**Closed vocabularies.** `od_1_reading ∈ {a, b}`. `baseline_policy ∈ {RETAIN_AND_APPLY, SUPERSEDED}`.
`supersession_permitted ∈ {YES, NO}`. `scope ∈ {generation_id, STANDING}`. `decision ∈ {ALLOW, DENY,
EXPIRED, REVOKED}`. No other token is admissible; an unknown token is a fail-closed condition, never a
silent default. **Every required field has a named consumer** — this is the `I-10` discipline enforced
against this specification's own contract, and `V-9` checks it mechanically.

**The authority reference is a normative constant, not a generation-authored value.** The candidate
domain of `P1` is *every* ruling at the authority path in *any* commit strictly prior to `S0`; a
generation's own `S3` reference is an **echo** of what the verifier resolved. Resolution requires exactly
one admissible candidate. If two owner rulings could each govern this generation, the generation has no
unique external authority and **fails closed to B1** rather than the producer choosing.

### 9.3 The ruling must exist before generation start

The ruling must be committed to a durable authority ref, **reachable from and strictly prior to `S0`'s
commit**, before the generation authors any content. The generation references it **only** by:

`(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, policy_decision_id)`

**`authority_ref` is a normative constant** naming the tracked authority path of §9.1. The generation
does **not** choose which ruling governs: the verifier enumerates the candidate domain (`P1`) and
requires exactly one admissible candidate. The generation's recorded reference is an **echo** of that
resolution and is checked for agreement (`P3`); a disagreement, or a non-unique candidate, is a
fail-closed stop. The verifier resolves everything **independently from Git history**, never from the
generation's content.

**What is deliberately not claimed.** The mechanism cannot distinguish an owner-authored commit from a
coordinator-authored one by bytes alone, so no gate in this specification rests on that distinction.

### 9.4 Security default

```
NO VALID RULING
  → OD-1(a)-equivalent fail-closed behavior
  → B1 MANDATORY
```

A producer-authored field **must never** disable B1. Under `OD-1(b)`, **all five** of the following are
required, or the supersession is inadmissible and the default applies:

1. an explicit, uniquely admissible, effective ruling (`P1`, `P14`, `P15`, `P17`);
2. an explicit owner delta artifact (`S6`), with its own `policy_decision_id` and an explicit
   `supersedes` naming the original ruling;
3. a **verifier-computed** delta (`P10`) — an empty-but-present delta does not satisfy it;
4. **normative** value-level entitlement-key closure on the verifier-derived extraction (`P16`). This is
   **required, not optional**: on this branch the byte-exact baseline predicate is superseded, and `P16`
   is the remaining value-level anti-widening control;
5. a narrow C² specification revision **when** the cross-environment reading of spec §28 applies. This
   item is a **governed prerequisite, not a waiver**: if the revision has not landed, the `OD-1(b)` path
   is inadmissible and the default applies. No field in any artifact may waive it.

### 9.5 Honest claim limit

> The binding makes the branch selector **unforgeable by generation B's own content** and **detectable
> by an independent reader**; it does **not** make it tamper-proof against a colluding writer of the
> authority ref, because the repository cannot cryptographically attest an owner act (spec §42).

The supported claim is exactly **`EXTERNAL_TO_GENERATION` + `INDEPENDENTLY_RE_RESOLVABLE`**. The claim
**`TAMPER_PROOF_OWNER_SIGNATURE` is not made and must never be made** for this mechanism. This is
measured, not assumed: `commit.gpgsign=true` is configured while every recent commit is unsigned,
`gpg.ssh.allowedSignersFile` is unconfigured, and the repository's distinct commit identities do not
separate the owner from the coordinator. **The honest statement is that commit identity does not
separate the actors**; the specification must not claim more than that.

**"External" is a precise term here.** It means **external to the generation** — an in-repository
artifact at a commit strictly prior to `S0` — and it does **not** mean external to the repository. An
off-repository ruling would have no independently re-resolvable identity and is inadmissible.

### 9.6 Resolution must be total, and the token must be machine-readable

- The ruling's selection token is read from a **machine-readable record** (the canonical-JSON block of
  §9.1), never from prose or a heading convention. `P1` names `od_1_reading` as that token and `P15`
  consumes `decision`; neither is left to interpretation. A resolver that returns "the first matching
  heading" is steerable and is a fail-open condition.
- Resolution must be **total**: exactly one candidate ruling, or a fail-closed stop.
  `OWNER_RULING_AMBIGUOUS` is the failure condition, not an invitation to choose.
- Deleting the historical cross-binding fields is **not** sufficient on its own. The replacement is the
  one-way edge `OWNER_RULING (authority-ref, blob-pinned, ancestor of S0) → {P1, P2, P3, P14, P15, P17}
  → resolved branch`, with the generation's reference recorded as an **echo** in the frozen `S3` and
  re-resolved by the verifier. This is stated explicitly because "formally acyclic but less specified"
  is how the producer-election class survived three prior remediation generations.

### 9.7 A shape property is not a provenance property

That the post-build artifacts are *separate objects* from the pre-build set is a **shape** property. It
carries **no** provenance guarantee. Only `P9` (verifier-derived measurement **bound to the artifact
actually built**) plus `P11` (reference closure) make `S8`/`S9` trustworthy. This must never be
paraphrased as "because they are separate, they are sound".

### 9.8 `STANDING` is forbidden until the owner decides `OPEN-B2`

`scope = STANDING` would let one ruling re-authorize the weaker branch for every later generation, and
would exempt it from one-shot consumption. That is a security-relevant **owner** question, not a
specification choice. Until the owner decides Lane B's `OPEN-B2`, **only generation-scoped rulings are
admissible**; a `STANDING` ruling fails `P1` and therefore forces B1. This specification does **not**
decide `OPEN-B2`; it declines to pre-empt it in the fail-open direction, and the decision is recorded as
a §12.2 pre-execution precondition.

---

## 10. Privacy and retention rules

### 10.1 Evidence-minimization rule (`I-9`)

A field may enter tracked evidence **only if** it is:

1. consumed by a governing predicate;
2. consumed by the renderer, build, or sign boundary;
3. required to reproduce a governed output; **or**
4. required for provenance under frozen authority.

Anything else is excluded, regardless of what a capture tool happened to emit.

### 10.2 `EFFECTIVE_RENDER_INPUT_SNAPSHOT` (`S1`) — normative content

`S1` contains **only** the renderer-effective values, in a deterministic canonical representation, and
nothing irrelevant to render semantics. The consumed field set is closed and measured:

| Group | Fields | Canonicalization |
|---|---|---|
| Read roots | `roots.worktree`, `roots.worktree_src`, `roots.python`, `roots.python_runtime`, `roots.model`, `roots.synthetic`, `roots.ffmpeg`, `roots.ffprobe` | resolved exactly as the renderer resolves them, in the renderer's own order |
| Dependency roots | `tool_dependency_roots`, `python_dependency_roots` | order as consumed; each entry resolved identically |
| Read-write root | **`roots.output`**, the renderer's own fallback | resolved with the renderer's write-root rule; `S3` records the effective root **and its source** and `OUTPUT_ROOT_AMBIGUOUS` fails closed if the two disagree |

**That is the complete closed set — three groups, and nothing else.** In particular `S1` carries **no**
digest, copy, or fingerprint of the raw discovery bytes: such a field would be a non-renderer value inside
a set declared to contain only renderer-effective values, and it would reopen the retention path `C-3`
closes. A raw-discovery digest may be **computed locally for diagnosis and retained outside the
repository**, but it appears in **no tracked artifact** (§10.3).

Canonical representation: UTF-8, no BOM, keys sorted lexicographically, no insignificant whitespace,
one trailing newline. `S1`'s digest is over these canonical bytes.

### 10.3 Raw host discovery

- Raw `host-discovery.json` is **NOT** a tracked Generation-B evidence artifact and is **NOT**
  required as byte-exact package content.
- **No digest, fingerprint, or copy of the raw discovery bytes appears in any tracked artifact.** A
  local diagnostic hash may be recorded outside the repository; if the generation's ledger records one
  for diagnosis, it is not a package reference and `P11` does not resolve it.
- It may exist as **ephemeral/local diagnostic evidence**.
- Generation B's renderer **MUST consume the frozen `S1` directly**, and must not re-run discovery as
  its render input.
- Fields such as a signing leaf common name, an email address, or a team identifier are **not** retained
  merely because a discovery script emits them. §10.4 states the operative rule for the one place where
  a signing identity legitimately participates in a governed check.
- The historical privacy finding is recorded **by reference** (architecture-reset review §8.5; `LANE-C`
  §10, proposed `OD-C1`). **No personal value is copied into this specification.**

### 10.4 Signing identity in tracked evidence — the `OD-C1` field class

A signing identity does participate in one governed check (`P18`, `SIGNING_IDENTITY_DRIFT`). It is
therefore admitted by `I-9`'s ground 1 — but only in a **privacy-minimal derived form**:

- `S4` records the signing identity as **derived opaque values** — the bundle identifier, the team
  identifier, the designated-requirement form, and a **digest** of the certificate's subject — and
  **not** as a human-readable common-name string.
- **No human-readable certificate common name, email address, or personal name may appear in any
  tracked artifact**, in any generation, for any reason.
- `P18` evaluates `SIGNING_IDENTITY_DRIFT` by comparing those derived values against the verifier's own
  read of the built bundle, so the check remains evaluable without the human-readable string.
- This is the architectural-policy floor for the `OD-C1` question: **track only the governing minimal
  input projection.** It is not an owner decision, and it copies no personal value.

---

## 11. Failure model

### 11.1 Vocabulary (31 codes, one per semantically distinct fail-closed condition)

| Code | Meaning | Evaluated at |
|---|---|---|
| `OWNER_RULING_ABSENT` | no ruling resolvable from the authority ref for this generation | `N1`, `N5` |
| `OWNER_RULING_UNRESOLVABLE` | recorded commit/path does not resolve in repository history | `N1`, `N5` |
| `OWNER_RULING_DIGEST_MISMATCH` | resolved ruling bytes ≠ recorded digest | `N1`, `N5` |
| `OWNER_RULING_NOT_PRIOR` | the ruling commit is not a strict ancestor of `S0` | `N1`, `N5` |
| `OWNER_RULING_AMBIGUOUS` | zero, or more than one, admissible candidate ruling exists (`P1`) | `N1`, `N5` |
| `OWNER_RULING_SCOPE_MISMATCH` | scope names neither this generation nor an admitted `STANDING` ruling | `N1`, `N5` |
| `OWNER_RULING_NOT_EFFECTIVE` | `decision ≠ ALLOW`, or `expires_at` has lapsed at the evaluation instant, or `revocation_ref` resolves to an effective revocation | `N1`, `N5` |
| `OWNER_RULING_ALREADY_CONSUMED` | this `policy_decision_id` was already consumed by a different committed generation | `N1`, `N6c`, `N7` |
| `OWNER_RULING_BRANCH_CONFLICT` | echoed branch ≠ the verifier's resolved token, or `P14` coherence fails | `N1`, `N5` |
| `OWNER_RULING_SUPERSEDED_AFTER_FREEZE` | a later ruling supersedes the referenced one with no accounting | `N5` |
| `OWNER_RULING_SUPERSESSION_INCOMPLETE` | `OD-1(b)` selected but the supersession record is incomplete | `N1`, `N6b` |
| `GENERATION_IDENTITY_COLLISION` | the generation identity is reused (`P12`). **One identity concept, one code** | `N2` |
| `RENDER_INPUT_NOT_FROZEN` | the render input is not the frozen `S1` | `N2`, `N4`, `N5` |
| `OUTPUT_ROOT_AMBIGUOUS` | the effective output root has no unique recorded source | `N2` |
| `PREBUILD_ANCHOR_NOT_FROZEN` | `S7` was not created, or an anchored digest read from `S7` disagrees | `N3` |
| `SIGNING_ENTITLEMENTS_NOT_FROZEN` | scratch entitlements ≠ `S2`, or `parsed(S8) ≠ parsed(S2)` | `N4`, `N5` |
| `SIGNING_IDENTITY_DRIFT` | the derived signing-identity values differ from the verifier's read (`P18`) | `N4`, `N5` |
| `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | an anchored path differs from its bytes in `S7` | `N5` |
| `SIGNED_BYTES_NOT_VERIFIER_DERIVED` | `S8`/`S9` were not produced by the verifier from the built artifact (`P9`) | `N5` |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` | under `OD-1(b)`, a key in the verifier-derived `S8` is outside the permitted set (`P16`) | `N5` |
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` | B1 failed on the verifier-derived extraction | `N5` |
| `BASELINE_ANCHOR_NOT_APPLIED` | the resolved branch requires B1 but B1 was not applied | `N5` |
| `TARGET_SAFETY_NOT_VALIDATED` | the verifier-derived target-safety result is not `VALIDATED` | `N5` |
| `RENDER_NOT_BYTE_REPRODUCIBLE` | a re-render from `S1` is not byte-identical to `S2` | `N6b` |
| `REPRODUCIBILITY_PROOF_VACUOUS` | an effective-field perturbation did not diverge, or a non-effective perturbation did | `N6b` |
| `SUPERSESSION_DELTA_INVALID` | the verifier-computed delta is empty, incomplete, or does not resolve to `S6` | `N6b` |
| `RESULT_MANIFEST_NOT_FINAL` | `S10` was created before `S11`/`S12`, or includes itself or `S13`'s SHA | `N6c` |
| `EVIDENCE_PACKAGE_NOT_ADDITIVE` | `S13` modifies, deletes, renames, or type-changes a pre-build path | `N7` |
| `EVIDENCE_NOT_RETAINED` | a cited digest does not resolve by §7.4's two-branch rule | `N7` |
| `EVIDENCE_REFERENCE_UNRESOLVED` | a declared reference resolves to neither branch of `P11` | `N7` |
| `GENERATION_B_TIER1_GATE_UNMET` | a §12.2 prerequisite does not exist and verify | `N8` |

**That table has 31 rows** (counted), matching §3.4. `ANCHOR_DIGEST_NOT_RECORDED` is **not** listed as a
separate code: `P19`'s condition is a failure of the anchored-set check's recording step, and a distinct
code would add no decision.

### 11.2 No false single-stage invariant

A code **may** be evaluated and re-asserted at multiple stages, and that is intentional: fail-closed
conditions on the owner branch are re-asserted after the anchor freeze so that a post-freeze divergence
cannot pass. This specification therefore does **not** claim "every failure code appears at exactly one
stage". The historical design's blanket claim of that property was false while a recorded `PASS` sat on
top of it (`MC-5`); the claim is not inherited.

---

## 12. Implementation boundary and the Generation-B execution gate

### 12.1 This specification authorizes nothing

It defines the target architecture. It does **not** authorize the implementation phase of §12.2, a plan,
a generation execution, a live probe, or any widening. Those require a separate, explicit authorization.

### 12.2 Required Tier-1 implementation phase (prerequisite, not optional)

**`GENERATION B MUST NOT EXECUTE` until the required Tier-1 machine enforcement exists and is
verified.** Each item below is evaluated by a **named command with an expected result** and fails with
`GENERATION_B_TIER1_GATE_UNMET`. A producer-authored boolean, prose statement, or caller-supplied path
does **not** satisfy any row.

| # | Prerequisite | Machine check (indicative) | Expected |
|---|---|---|---|
| 1 | Frozen effective-input passthrough: the build/sign path consumes `S1` and cannot re-run discovery or re-render into a tracked path | the build script, invoked with the frozen snapshot, produces `S2` and performs no discovery invocation; a sentinel/`O_EXCL` guard makes a re-render attempt fail closed | exit 0 with no discovery call in the trace; a forced re-render attempt exits non-zero |
| 2 | Owner-ruling resolution and binding as a real verifier step | the resolver run against a fixture with 0, 1 and 2 admissible candidates | 0 ⇒ `OWNER_RULING_ABSENT`/`AMBIGUOUS`; 1 ⇒ resolved token; 2 ⇒ `OWNER_RULING_AMBIGUOUS` |
| 3 | Verifier-derived signed-bundle measurement with a **real bundle/app input surface**: `S8`/`S9` measured from the bundle derived from `S3`'s output root and the `N4` build — never from a CLI-supplied inventory | the verifier invoked with a deliberately mismatched bundle | `SIGNED_BYTES_NOT_VERIFIER_DERIVED`; the removal of any grant-capable `--entitlement-inventory` input is itself a checkable diff |
| 4 | B1 evaluated against the verifier-derived `S8` | pinned-input run | `sha256(S8)` equals the baseline constant, or `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` |
| 5 | Reference-resolution closure | every declared `*_ref` in a fixture package resolves per `P11` | unresolvable reference ⇒ `EVIDENCE_REFERENCE_UNRESOLVED` |
| 6 | Generation-identity separation | a fixture reusing a committed generation identity | `GENERATION_IDENTITY_COLLISION` |
| 7 | Package-retention checks | `git diff --diff-filter=MDRT --name-only S7 S13` empty; §7.4's two-branch resolution on the staged package | empty diff; every digest resolves |
| 8 | Entitlement-key closure on the selected OD path | `P16` on a fixture with one extra permitted-set-violating key | `ENTITLEMENT_ALLOWLIST_VIOLATION` where the `OD-1(b)` path is selected |
| 9 | No-overwrite capture | the capture path run against an existing output path | fails closed rather than truncating |
| 10 | **`OPEN-B2` decided by the owner** | the decision is recorded; until then `scope = STANDING` is inadmissible (§9.8) | a `STANDING` ruling is rejected by `P1` |

This is **not** a no-code Tier-0 generation. It requires code and therefore a new substantive candidate
and its own certification, and it must land **before** any Generation-B freeze.

### 12.3 Measured statement of today's gap

Option B′ is the architecture; this prerequisite is a **required implementation phase of B′**. Old
Option C is no longer a competing architecture — it **is** the machine-enforcement prerequisite of B′.
Measured at the spec-writing base: the certification walk returns a hard `NEEDS_WORK` /
`V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub; `derive_stage_b_v3_verdict` is imported only by tests and
has no production caller; the verifier CLI has no app/bundle argument; `ENTITLEMENT_ALLOWLIST_VIOLATION`
occurs in no Python file; and the repository's only tracked `C07_entitlement_inventory` `PASS` names a
source path whose bytes do not hash to its recorded `entitlement_inventory_digest`, which nothing in the
implementation can detect. **There is no admissible verifier-derived `C07` precedent in the
repository.**

### 12.4 What must never be said about Generation B

Until §12.2 lands and verifies, any description of Generation B must say **"not V1-protected, not
allowlist-protected"**. Producer-authored truth (including a producer-authored `C07` result) must never
substitute for verifier-derived truth.

---

## 13. Verification strategy for this specification

Static, deterministic, read-only checks a later reviewer can run against this document and the
repository. **None of them is a runtime certification.**

| # | Check | Method | Expected |
|---|---|---|---|
| V-1 | Node count | count `S0`…`S13` rows in §3.1 | 14 |
| V-2 | Stage count | count `N0`…`N8` rows in §4.1 | 9 |
| V-3 | Sub-stage order | `S11` → `S12` → `S10`; no reverse edge | §4.4 holds |
| V-4 | **Consumption-cell vs ordinal** | for every `Consumed by` cell in §3.1, resolve the pair against §4.3 and require `ord(consumer) > ord(consumed)` and `ord(consumer) ≠ ord(consumed)` | zero violations |
| V-5 | Acyclicity | every digest edge strictly decreases the §4.3 ordinal; no self-edge | zero violations |
| V-6 | Future-reference | no artifact's bytes depend on a later-ordinal value; no artifact inside `S7`'s tree names `S7`'s SHA | `I-6` holds |
| V-7 | Creator/consumer | every node has exactly one creating stage, one owner, and ≥1 **named** consumer (a predicate, or a governed boundary check such as the sign boundary) | §3.1 complete |
| V-8 | Predicate count | count `P1`…`P19` rows in §6 | 19 |
| V-9 | Failure-code count | count rows in §11.1; compare to §3.4's declared value | 31 = 31 |
| V-10 | **Field-consumer closure** | for every `Required` field in §9.2, its `Consumed by` cell is non-empty and names a predicate that exists in §6 | zero unconsumed fields |
| V-11 | Predicate→code closure | every `MACHINE` predicate's failure condition appears in §11.1 | zero gaps |
| V-12 | Privacy fields | no personal value, no human-readable common name/email/team identifier; `S1`'s field set equals the measured renderer read set exactly | zero extras, zero omissions |
| V-13 | Raw discovery | no raw-discovery digest, copy, or fingerprint appears in any tracked artifact; raw discovery is not required as package content | §10.3 holds |
| V-14 | B1 under default | construct each `P2` trigger in turn; each forces B1 | `P2` holds for all triggers |
| V-15 | Ruling uniqueness | `P1`'s candidate domain is total; 0 and ≥2 candidates both fail closed | `OWNER_RULING_AMBIGUOUS` reachable |
| V-16 | External references | `S5`/`S6` resolve by `P11`'s external arm and are independently re-resolvable | §7.4 holds |
| V-17 | **Completeness by set difference** | enumerate the source comment lists of every accepted lane in the wave and require a 1:1 mapping to a disposition row; **report the unmatched complement as a finding** (never a literal-ID grep) | complement empty, or reported |
| V-18 | Historical mapping | `RC-A`…`RC-E`, `MC-1`…`MC-5`, `N-12` each mapped to a concrete structural rule | §14 |
| V-19 | Scope / line budget | line count within §15; no embedded transcript, matrix, or repeated narrative | ≤ 900 |
| V-20 | Placeholder scan | no `TBD`/`TODO`/unfilled section | none |
| V-21 | No-clone check | the immutable authorities are byte-unchanged | blobs match §1.1 |
| V-22 | Shape-vs-provenance | no sentence claims soundness from object separation alone | §9.7 holds |
| V-23 | **Non-echo of the ruling** | no net-new claim of cryptographic owner-act attestation; commit identity is not asserted to separate the actors | §9.5 holds |

---

## 14. Historical finding coverage

The full 227-row matrix is **referenced, not copied**:
`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md`.
The five root-cause classes map to this specification's structural rules as follows.

| Class | Members (representative) | Structural rule in this specification |
|---|---|---|
| **RC-A** — unbounded artifact-graph coupling (no acyclicity discipline, no topological order) | `MC-1`; `MB-1`, `RD-7`, `E-33`; `CY-2`…`CY-6` | `I-1` (§4.3–§4.4) + explicit topological order (§4.5); anchor set is a verifier constant (`I-2`); no separate anchor artifact (§3.2) |
| **RC-B** — mutation-after-freeze via hybrid pre/post-build artifacts | `MC-2`; `MB-4`, `RD-2` | `I-3` (additive package), `I-4` (no hybrid artifacts), `P6` (anchor byte equality); the `A16` split |
| **RC-C** — producer election of a security branch | `MC-3` (both channels); `O-14`/`O-15` write-only fields | `I-5` (owner-only branch in-edges), `I-10` (no unbound normative field), `P1`–`P5`; selector lives in `S5`/`S6`, external and prior to `S0` |
| **RC-D** — a record asserts completeness it lacks | `MC-4`, `MC-5`; `MB-1`, `MB-2`, `R1-BLOCKER-1` | `V-17`'s **set-difference instrument**: enumerate every source comment list of every accepted lane in the wave and require a 1:1 mapping to a disposition row, reporting the unmatched complement as a finding — never by literal-ID grep. §13's `V-7`, `V-10` and `V-11` make the corresponding *structural* closures mechanical. §11.2 refuses to inherit the false single-stage invariant |
| **RC-E** — descriptive-artifact creep under an unbounded patch budget | cumulative | §15 line/scope discipline; historical artifacts referenced instead of reproduced; no in-document review apparatus |

### 14.1 Explicit accounting for `MC-1`…`MC-5` and `N-12`

| Finding | Where it is handled |
|---|---|
| `MC-1` — `A14 ↔ A17` mutual digest makes the anchor uncreatable | **Structurally eliminated.** `A17` dropped; anchor set is a verifier constant; `I-1` forbids the edge. §3.2, §4.3–§4.4 |
| `MC-2` — frozen manifest re-verified after a hybrid artifact is rewritten | **Structurally eliminated.** No in-anchor manifest; no hybrid path; `I-3`, `I-4`, `P6`. §3.2, §5, §7.1 |
| `MC-3` — B1's branch selector is producer-authored and bound by nothing | **Structurally addressed by externalization plus binding; enforcement is pending `§12.2`.** `S5` is owner-authored and strictly prior to `S0`; the generation's reference is an **echo** of a verifier-enumerated uniquely-admissible ruling (`P1`, `P3`); `P1`–`P5`, `P14`, `P15`, `P17`; `I-5`, `I-10`. The two historical channels are named: the authorship channel closes only by externalization, the temporal channel only by anchoring. **The enforcement is Tier-1 and the code does not exist yet.** §9, §6, §12.2 |
| `MC-4` — a reported finding has no disposition while two surfaces assert completeness | **Handled as a completeness process.** No completeness claim is made by literal-ID search; the instrument is `V-17`'s set difference against the source lane comment lists. `N-12`'s underlying defect (three identity codes, two concepts, one undefined) is resolved structurally by `P12` and `GENERATION_IDENTITY_COLLISION`. §11.2, §13, §14.2 |
| `MC-5` — a false "exactly one canonical stage" assertion with a recorded `PASS` | **Not inherited.** Many-to-many stage evaluation is declared intentional (§11.2); no such invariant is asserted anywhere in this specification |
| `N-12` — identity-code ambiguity; `GENERATION_IDENTITY_COLLISION` never defined | **Resolved structurally.** This specification uses **one** identity term and **one** code. `P12` ("a unique generation identity; a reused identity fails closed") is evaluated at `N2`, and `GENERATION_IDENTITY_COLLISION` is **defined** in §11.1 and is `N2`'s fail-closed condition. The term "namespace reuse" — which was the second concept — is not used. The same treatment resolves the historical `C7` ambiguity class |

### 14.2 Standing residuals (out of this specification's reach)

These are deliberately **not** closed here, and are named so that no reader mistakes them for solved:
the environment-bound half of `C5` guarding (`B1`'s dependence on canonical worktree and versioned roots);
`R6` (`models/`/`output/` are ignored, so model/synthetic identity cannot be durable evidence); `R7`
(`codesign`/`swift build` network behaviour is `NOT_OBSERVED`); `R10` (the measured bundle's durable
home, pending `OD-9`); `R12` (producer-authored self-attestation of `S11`/`S12`, disclosed under spec
§42); and `LD-6` (the live, undetected tracked-`C07` digest/source mismatch), which is outside this
turn's write authority.

---

## 15. Scope and size discipline

- Target length **500–800 lines**; hard ceiling **900** without a written justification in the run
  ledger. The predecessor was 1593 lines, and descriptive-artifact creep is a measured root cause
  (`RC-E`).
- **Not embedded here:** full historical certification transcripts, the 227-row finding matrix, the
  historical owner-decision texts, or repeated evidence narratives. They are referenced by path and blob.
- A future revision of this specification **must not add a node or a failure code without naming what it
  replaces.**

---

## 16. Disposition

Terminal disposition for this turn is recorded in the run ledger
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec/ledger.md`, one of:

`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_READY_FOR_PLAN_REVIEW` ·
`GATE0_RECOVERY_EVIDENCE_DAG_SPEC_NEEDS_WORK` · `SPEC_NEEDS_ARCHITECTURE_RECONSIDERATION`

**This specification does not authorize implementation, does not invoke plan writing, and is not a
certification.**
