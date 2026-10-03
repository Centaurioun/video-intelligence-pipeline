# Gate-0 recovery **evidence-architecture reset** review

**Run:** `run-20260920-gate0-recovery-evidence-architecture-reset`
**Author:** Gate-0 coordinator (DeepSeek Harness, `deepseek-flash` / reasoning `high`), as sole canonical
integrator of six independent read-only discovery lanes.
**Frozen wave base:** `8e3ba69b66905c05038dc3c2710bc42315898dfb`
(`origin/controller/gate0/portfolio-v1`).
**Canonical `main`:** `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — unmodified.
**Status:** design research. This document authorizes nothing, decides no owner decision, and creates no
implementation plan.

---

## 0. What this document is, and what it is not

This is an **architectural reset review** of the Gate-0 Stage-B C² v3 *reproducibility-recovery evidence
model*. It is deliberately **not** another remediation pass over
`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` (1593 lines, blob
`1454b4649872905ef49d12191ddfaf6e96d0481d`, sha256
`60a96dc0c72018ecb26023065229605cf663bd3681e88271883854685e7455e6`).

It answers three questions:

1. **Why does this design family keep producing new coupling defects while closing prior ones?**
2. **Is there a smaller evidence architecture that prevents those defect classes *structurally* rather
   than detecting them with yet another guard?**
3. **Should the existing recovery design be patched, replaced, or retired?**

**Evidence discipline.** Every claim below cites a source: a lane memo under
`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/`, a parent measurement
in this run's `ledger.md`, or a tracked repository artifact. Claims that could not be established are
`NOT_OBSERVED`. **No claim here is a `PASS`**, and no `PASS` is claimed for Gate 0, Stage B, this
review, or any generation.

**Historical documents are not rewritten.** The existing recovery design, `COORDINATOR_STATE.md`, the C²
specification, the frozen revision-9 plan, all prior run ledgers/closeouts/memos, and canonical `main`
are byte-unchanged by this turn.

## 1. Start-of-turn authorization and synchronization

| Field | Value | Basis |
|---|---|---|
| Controller branch | `controller/gate0/portfolio-v1` | `git rev-parse` |
| Frozen wave base | `8e3ba69b66905c05038dc3c2710bc42315898dfb` | `git fetch --prune origin`; matches the expected SHA |
| Canonical `main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `git fetch --prune origin`; matches the expected SHA |
| Governing C² specification | revision 6, **FINAL-OWNER-APPROVED**; file blob `f0d070f6e34ca107c03c8cfd35b79b246110f4a0` | `git rev-parse HEAD:<spec>` |
| Frozen v3 implementation plan | revision 9; blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f` | `git rev-parse HEAD:<plan>` |
| Local `main` == `origin/main` | yes | `git rev-parse main origin/main` |

Pre-existing untracked state (`.agents/`, `.stage-b-build/`, `docs/gate0/runs/`,
`macos/stage_b/.build/`) was preserved and not staged.

## 2. The triggering condition

The latest independent recertification returned, for frozen subject
`e241d4ee5018c93a2da1fb69274e842c5aed7ce0`:

```
GATE0_REPRODUCIBILITY_RECOVERY_REMEDIATION_FINAL_NOT_CERTIFIED
```

with five parent-verified material blockers. The parent re-derived all five read-only from repository
bytes at the frozen base before writing anything, and **two lanes independently re-derived them again**
(Lane A §1–§5; Lane D §5). All three derivations agree. Measurements below cite the design's line
numbers at the frozen base.

### 2.1 `MC-1` — the A14 ↔ A17 mutual digest cycle makes the pre-build anchor commit `S` unsatisfiable

- `:472` (A14, `MANIFEST.sha256`) defines the frozen-input manifest as "the digest of every artifact
  that exists at the pre-build freeze (A1, A2, A4, A5, A6, A7, A8, A9, A12(open), A15, A16(pre-build),
  **A17**)" and states "its own digest is recorded in A17".
- `:475` (A17, `signer-input-anchors.json`) records "the digests of **A1, A2, A7, A14, A15**".
- `:416` and `:691–695` (C7b) commit **A14 and A17 together** as the single pre-build anchor commit `S`,
  and `:694–695` fails `PREBUILD_ANCHOR_NOT_FROZEN` unless every anchor reads back from `S` equal.
- Parent and both lanes searched the whole design for any acyclicity/mutual-reference/exclusion text
  (`grep -nE "acyclic|circular|mutual|except A17|other than A17|A17 is not|not in A14|A14 is not"`) and
  found **none** relevant; the only hits are the header's unrelated "non-circular" anchor note at `:27`
  and unrelated `exclude` prose at `:1172`, `:1192`, `:1354`, `:1386`, `:1443`.

**Consequence.** Because both documents are committed in the *same* commit `S`, this is an intra-tree
fixed point: A14 must encode a function of `sha256(A14)`. `S` cannot be created; C7b's own guard makes
C9 unreachable. The mechanism `MB-5` was introduced to deliver is **unimplementable as written**.

### 2.2 `MC-2` — the frozen manifest is re-verified at C10 after A16 is rewritten at C7c

- A14 (`:472`) lists **A16(pre-build)** and **A12(open)** and is "verifiable with `shasum -c`".
- A16's creating stages are C7b (pre-build portion) and **C7c** (result/delta) (`:498`); the fail-closed
  rule requires A16 to carry `b1_result` (`:748`); `BASELINE_ANCHOR_NOT_APPLIED` is bound to
  "**C7c** (post-sign; record A16)" (`:1001`).
- Execution order is `… C9b → C7c → C10 …` (`:426–428`), and §5.4 step 1 — part of C10 — requires
  "Verify `MANIFEST.sha256`" (`:512`).

**Consequence.** On a correct run A16's bytes differ from their A14 entry *before* C10, so the manifest
check cannot pass at the stage that requires it. A12(open)→A12(final) at C11 is a latent second
instance. **Wider blast radius than originally recorded** (Lane A §5, Lane C §3): because A14 also
lists A16(pre-build), `shasum -c` fails at C10, so the non-anchored entries A4/A5/A6/A8/A9 lose their
**only** effective post-build immutability check on a correct run.

### 2.3 `MC-3` — B1's branch selector is producer-authored and bound by nothing

- The fail-closed rule is keyed solely on "the recorded `od_1_reading` in A16" (`:828`); `:748`
  satisfies `BASELINE_ANCHOR_NOT_APPLIED` when the reading is `(b)` **and** A16 carries a complete
  supersession record.
- Parent measurement, re-confirmed by Lanes B and D: `baseline_predicate_binding` (`:475`) and
  `a17_anchor_ref` (`:474`) each occur **exactly once** in the design — at their own definition — and are
  **consumed by no step and no predicate**. V2 is "declared but not step-bound" (`:1014`) with its
  implementation in **Tier 1** (`:962`).
- A16 is committed in `S` for exactly this purpose (`:416`, `:713`) but is **excluded** from the
  anchored set (`:692`) and from C7c's re-check set (`:420`, `:743`, `:512–515`).

**Lane B's decisive refinement: `MC-3` is two independent channels, and repairing one leaves the other
open** (Lane B §3):

- **E-i, authorship channel.** Record `od_1_reading = "b"` with a fabricated `owner_authorization_ref`
  and delta. The B1 row (conditional on `(a)`) never fires; `BASELINE_ANCHOR_NOT_APPLIED` passes the
  `(b)` branch; V2 is not fireable at Tier 0. Closed **only by externalizing the selector**.
- **E-ii, temporal channel.** Record an honest `(a)` at C7b, fail B1 on a widened bundle, then rewrite
  A16's pre-build portion to `(b)` before C7c and commit it in `E`. Closed **only by anchoring**.

Lane A §6 adds a further, previously unnamed instance of the same class: `A17.baseline_predicate_binding`
(`:475`) is a **second, independent declaration of the OD-1 branch**, living in an *anchored* artifact,
consumed by nothing, with no predicate requiring it to agree with A16's `od_1_reading`.

**Lane B §4 also establishes that the two obvious repairs are invalid:**

- Adding A16 to the anchored set `{A1, A2, A7, A14, A15, A17}` (`:692`, `:743`) makes a byte-equality
  re-check **fire on every correct run**, because A16 has a pre-build portion in `S` and a result/delta
  in `E` — precisely the `MB-4`/`E-13` defect class this design already repaired.
- Populating `a17_anchor_ref` as a digest of A17 adds a **third** cycle `A16→A17→A14→A16` on top of
  RC1R `N-1`, making C7b uncreatable.

### 2.4 `MC-4` — a reported reviewer comment has no disposition while two surfaces assert completeness

- `FC2-reproducibility-evidence.md:435–438` raises **`N-12`** (identity-code ambiguity): three identity
  codes, two concepts, and `GENERATION_IDENTITY_COLLISION` is never defined.
- Parent measurement: `grep -rn "N-12" docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/`
  → **no output**; `GENERATION_IDENTITY_COLLISION` occurs in the design only at `:422` and `:1010` and
  **is defined nowhere** (only `GENERATION_NAMESPACE_REUSE` is defined, `:569–571`).
- This falsifies design §14.3 `:1482–1483` ("so that no reported finding is left without a
  disposition") and the remediation closeout §1 `:21` claim.

**Lane F §5.3 established first-hand that the omission set is at least three items, not one:**
`FC2 N-12` (no reference at all), `FC2 N-13` (no disposition row; only a range mention at R-D `:500`),
and `NB-16` (fixed inline, present in no disposition table, and impossible under the design's own ID
rule at `:1377–1379`). The recertification named only `N-12`.

### 2.5 `MC-5` — the "exactly one canonical stage" assertion is false while the ledger records `PASS`

- §5.2 `:444–445` claims "Every failure code in the §8 table is bound to **exactly one** canonical stage
  above". Parent and Lanes A/D individually parsed the §8 `Bound step` column: `MANIFEST_INCOMPLETE →
  [C2, C4]` (`:992`); `RENDER_INPUT_NOT_FROZEN → [C6, C7a, C7c]` (`:995`); `SIGNING_ENTITLEMENTS_NOT_FROZEN
  → [C7a, C7c]` (`:997`); `SIGNING_IDENTITY_DRIFT → "C9, A9"` (`:1005`) where `A9` is an artifact id in a
  stage column. The same sentence's carve-out calls `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` "not bound
  to a §5.2 step" although §8 binds it to **C7c** (`:1000`). §13 E-21 `:1357` repeats the claim.
- The remediation `ledger.md` `:188` records that mechanical binding check as "**PASS** — … no code is
  bound to more than one canonical stage". That `PASS` is contradicted by the design's own tables.

**Lane A §4 found a second false `PASS` row the recertification did not name:** `remediation
ledger.md:185` records `PASS` for "No self-referential digest/anchor claim remains in the design" — a
claim falsified by `MC-1`, whose evidence was a literal-string grep that by construction cannot see a
*transitive* mutual reference. The remediation closeout §9 repeats it.

### 2.6 The pattern matters more than the individual defects

`MC-3` is a *new* defect introduced by the remediation that closed `MB-6`. `MC-1` is the `MB-1`
unsatisfiability class recurring on the pair introduced to close `MB-5`. `MC-2` is the `MB-4` class
recurring. `MC-4` and `MC-5` are record-honesty failures of the kind `MB-1`/`MB-2` already named.
**All five material blockers are instances of defect classes the preceding remediation generations had
already named and claimed to close, and all five sit inside the fixes for the previous generation's
defects** (Lane E §4).

## 3. Root-cause classification

The parent fixed the following classification **before reading any lane memo**, so the union in §8 is a
genuine union by evidence and not a post-hoc rationalisation. Lane F's independent nine-class taxonomy
and Lanes A/C/D/E's analyses were then unioned into it; the correspondence is stated in §8.2.

| Class | Members | Mechanism | Remediation generations that claimed it closed, without closing the class |
|---|---|---|---|
| **RC-A · Unbounded artifact-graph coupling** | `MC-1`; prior `MB-1`, `RD-7`, `E-33`; Lane A `CY-2`…`CY-6` | The design's safety mechanism is a *digest web* among artifacts that participate in more than one relation (A14 is both a manifest entry list containing A17 **and** an entry in A17; A16 and A12 each carry a pre-build and a post-build role). No rule constrains which artifacts may digest which, and no topological order is asserted or proved anywhere. | gen-1, gen-2, gen-3 — each added artifacts/anchors |
| **RC-B · Mutation-after-freeze inside a single artifact** | `MC-2`, `MC-3`(E-ii), prior `MB-4`, `RD-2` | A12 and A16 are specified as *hybrids with a pre-build portion and a post-build portion at one path*. A hybrid is immutable only in part, and the part boundary is enforced by prose, not by structure. The design's own byte-state split (`:699–700`) is asserted but never operationalized. | gen-2 (A12), gen-3 (A16) |
| **RC-C · Producer election of a security branch** | `MC-3`(E-i); Lane A's `A17.baseline_predicate_binding` twin | The value that selects whether the anti-widening predicate *runs* is a field inside a generation-authored artifact, and the field intended to bind it exists twice, is consumed by nothing, and has no agreement predicate. A declared-but-unconsumed field is indistinguishable from an absent field. | gen-3 (`MB-6` re-characterised M1 but left the selector inside the generation) |
| **RC-D · Record asserts completeness it lacks** | `MC-4`, `MC-5`, prior `MB-1`, `MB-2`, `R1-BLOCKER-1` | Verification records are produced by an ad-hoc, partly manual process (literal-ID grep, hand-maintained disposition tables, prose count claims) inside the artifact they attest. The check is *of the record, by the record*, and each layer audits the layer below with a hand-built list, inheriting its blind spot. | gen-1, gen-2, gen-3 |
| **RC-E · Descriptive-artifact creep under an unbounded patch budget** | all of the above, cumulatively | Each blocker was answered by adding a guard, and no budget bounded the document or the code count. | gen-1, gen-2, gen-3 |

### 3.1 Independent parent measurement: the growth curve

Measured this turn by `git show <sha>:<path> | wc -l | wc -c`, artifact-row count, and a §8
failure-code-token count on the same revision. Lane E reconstructed the curve independently and agrees.

| Commit | Role | Lines | Bytes | Artifact rows | Distinct §8 code tokens |
|---|---|---|---|---|---|
| `958fc4f` | generation-1 design | 580 | 39 319 | 14 | 15 |
| `44c33c4` | gen-1 remediation / generation-2 freeze | 854 | 66 136 | 15 | 25 |
| `7be6105` | gen-2 remediation / final-certification subject | 932 | 73 407 | 17 | 27 |
| `43c155e` | gen-3 remediation (first commit) | 1 564 | 157 887 | 34 | 29 |
| `fa172e0` | gen-3 amendment (`RD-7` fix) | 1 580 | 160 969 | 34 | 29 |
| `d38a1a3` | gen-3 final (`MC-1`…`MC-5` subject) | 1 593 | 162 597 | 34 | 29 |

The gen-2→gen-3 step **grew the document by 661 lines and 89 190 bytes** — a 71 % increase — to close
seven blockers, and that growth introduced or failed to close four of the five current material
blockers. Lane E adds: over the whole history, lines +174.7 %, bytes +313.5 %, artifacts 14→17, failure
codes 15→29 with **zero codes ever removed**, capture steps 12→17, 25 of 57 headings added by
remediation, and 214 of 1593 lines are the design's own review apparatus. Guard-count and defect-count
moved together, not oppositely. This is the quantitative form of RC-E.

### 3.2 The disqualifying arithmetic

Lane E §4 states it precisely: the largest edit in the artifact's history closed 5 of 7 prior material
blockers and **introduced 5 new material ones, all of them located inside its own fixes**. The marginal
remediation generation's closure rate is therefore ≈ 0 with defects landing inside the fix. Generation 3
already exceeded the repository's own bound of two remediation generations after the initial discovery
wave (`SUBAGENT_LANE_PROTOCOL.md` §10.4; `AGENTS.md` rule 41).

### 3.3 Reachability consequence

Because C7b's anchor commit `S` cannot be created, **7 of the 17 capture steps never run** at the frozen
base: C9, C9a, C9b, C7c, C10, C11, C12 (Lane E §2, Lane C §3). `C7c` is the **only** enforcement point of
the B1 anti-widening predicate (`:750–751`) and `C12` is the **only** package commit. The design's
stated protection is therefore not merely defective; on a correct run it is **unreachable**.

## 4. Threat model this architecture must hold under

- **In scope.** A cooperative-but-mistaken producer (the realistic Gate-0 operator) who follows the
  written procedure and can nonetheless elect a security branch, reuse scratch, rewrite a hybrid
  artifact, or mis-count a record. A reviewer who greps by literal ID. An artifact graph that is
  unsatisfiable or non-executable in chronological order.
- **In scope.** Drift of *record content* by the producer that authored the artifact (spec §42 accepts
  that self-attested worker data is not cryptographically attested,
  `docs/superpowers/specs/…:1544–1564`).
- **Out of scope, disclosed.** Cryptographic attestation of owner acts, child observations, or
  producer-authored manifests. The specification forbids adding an entitlement, key, or signing
  mechanism merely to manufacture receipt signing (`:1558–1559`) and treats such a need as a
  **reconsideration trigger**, not a requirement (`:1561–1564`).
- **Out of scope.** Host-state threats requiring live execution. No live probe or provider activity is
  authorized or needed to design or verify this architecture.

**Repository-measured limits of the threat model (Lane B §6, parent re-verified):**
`commit.gpgsign=true` and `gpg.format=ssh` are set, but **every recent commit is unsigned**
(`git log -6 --format='%G?'` → `N N N N N N`), `gpg.ssh.allowedSignersFile` is unconfigured so SSH
signatures could not be verified even if present, and only two commit identities exist
(`Centaurioun <86323645+Centaurioun@users.noreply.github.com>` and
`Gate-0 Controller <gate0@local>`). **No in-repo cryptographic owner-act attestation is available.** The
strongest honest claim any owner-ruling mechanism here can make is: *unforgeable by generation B's own
content, and detectable by an independent reader.* The colluding-writer residual is irreducible under
spec §42 and is disclosed, not closed.

## 5. The hypothesis under test

> **The smallest evidence architecture is a strict one-way DAG in which the security branch is an
> *input* rather than a *result*, no artifact is rewritten after its anchor, and no pre-build artifact
> depends on a post-build value.**

```
OWNER RULING
    │  (exists before the generation starts; authored outside it)
    ▼
FROZEN PRE-BUILD INPUT SET
    │  (only objects whose bytes are final; no hybrid artifacts)
    ▼
PRE-BUILD ANCHOR
    │  (content-addressed; immutable by construction)
    ▼
BUILD / SIGN
    ▼
POST-BUILD MEASUREMENTS
    │  (separate objects — never inside the frozen set)
    ▼
RESULT MANIFEST
    ▼
EVIDENCE PACKAGE
```

**Verdict of the wave: the hypothesis is CONFIRMED in shape and INSUFFICIENT as stated.** Lanes A and C
independently confirm the one-way shape eliminates `MC-1`/`MC-2` by construction. Lane D confirms it is
"architecturally sound but **not certifiable and not security-sufficient** as specified in the prompt",
because the prompt's node list does not itself specify the five mechanisms that make the owner-ruling
claim real — so a naive instantiation **inherits `MC-3` and widens it**. The hypothesis must be
augmented with an explicit ruling-freshness/one-shot-consumption discipline and a completeness-check
instrument. §9 specifies the augmented architecture.

## 6. Preserved guarantees (acceptance constraints)

| # | Guarantee | Where the recommended architecture carries it |
|---|---|---|
| 1 | Generation A remains a historical failure | §7.2 `S0` by reference; no node rewrites, adopts, or deletes it |
| 2 | No baseline laundering | §7.2 `S5` ruling + `S13` package path-provenance audit |
| 3 | Under `OD-1(a)`, B1 remains mandatory | §7.3 predicate **R1/R2** — the branch is resolved from `S5`, never from a generation field |
| 4 | Under `OD-1(b)`, supersession needs an explicit owner ruling **and** delta | §7.3 predicate **R5/R6** — ruling-carried delta plus a **verifier-computed** delta (design V2 fails only on an *absent* delta) |
| 5 | Generation-local reproducibility never substitutes for baseline-relative anti-widening | §7.3 predicate **R2** is evaluated on the verifier-derived post-build extraction, never on the generation's own render; the two are separate predicates with no substitution relation |
| 6 | Signed-bundle evidence stays verifier-derived where authority requires | **NOT PRESERVED TODAY** — see §8.4. `P3` is declared and **not enforceable** until OD-8/OD-9 land; the honest description of any generation B remains "not V1-protected" |
| 7 | Byte identity is not replaced by semantic equality | §7.4 — the design's existing discipline is *correct* and is retained |
| 8 | No live/provider/network execution needed to design or verify | the whole wave ran read-only; no lane executed a build, sign, probe, `codesign`, or renderer |

## 7. Recommended architecture — **Option B′**, the minimal one-way evidence DAG

Option B′ is Option B (replace the evidence lifecycle) with the wave's minimality and security
amendments folded in. It is a **13-node / 9-stage** architecture, against the current 17 artifacts /
17 steps.

### 7.1 The nine stages

| Stage | Action | Fails closed on |
|---|---|---|
| **N0** | Record the pre-existing head `H` and the two owner-ruling artifacts `S5`, `S6` (resolved from repository history, not authored by the generation) | `OWNER_RULING_ABSENT` |
| **N1** | Capture `S1` (discovery bytes), `S2` (renderer output), `S3` (run config + exact argv + recorded output root) into a **generation-scoped** directory | `BASELINE_INPUT_EXISTS`; `MANIFEST_INCOMPLETE` |
| **N2** | Re-read and verify `S1`'s digest; capture `S4` (tool- and execution-source identity) | `CAPTURE_DIGEST_MISMATCH` |
| **N3** | **Resolve the owner ruling** and bind `S5`/`S6` (path + blob + commit + strict ancestry + closed token); fail closed if absent, unresolvable, digest-mismatched, not strictly prior to `H`, scope-mismatched, or branch-conflicting | `OWNER_RULING_*` |
| **N4** | **Freeze the pre-build anchor** — one commit `A` containing exactly the frozen pre-build set. The anchor set is a **normative verifier constant equal to the set of paths `A` adds**, never an artifact | `PREBUILD_ANCHOR_NOT_FROZEN` |
| **N5** | Build and sign from scratch copies | entitlement/identity codes |
| **N6** | **Post-build verification in place** — writes nothing; re-reads every anchored path from the commit object | `FROZEN_EVIDENCE_MUTATED_BY_BUILD` |
| **N7** | Measure `S7` (signed-bundle extraction), `S8` (app digest), `S9` (target-safety artifact + state) | target-safety codes |
| **N8** | Write `S10` (self-excluding result manifest), `S11` (`C7c` verification record), `S12` (reproducibility attestation) | `RENDER_NOT_BYTE_REPRODUCIBLE`; `REPRODUCIBILITY_PROOF_VACUOUS` |
| **N9** | **Commit the evidence package `E`** as a pure-addition child of `A`, after the package- and retention-binding audits | `EVIDENCE_PACKAGE_*`; `EVIDENCE_NOT_RETAINED` |

Order: `N0 → N1 → N2 → N3 → N4 → N5 → N6 → N7 → N8 → N9`.

### 7.2 The 13 nodes and their roles

| ID | Node | Created at | Digest home | Role |
|---|---|---|---|---|
| `S0` | pre-existing substantive head `H` + generation A's sealed terminal record | by reference | `S5`/`S6` bind its SHA | historical failure, provenance root |
| `S1` | frozen discovery bytes (`host-discovery.json`) | N1 | pre-build set | the render input |
| `S2` | renderer output plist | N1 | pre-build set | the bytes signed |
| `S3` | run config + exact recorded argv + recorded `--output-root` and its source | N1 | pre-build set | effective input projection |
| `S4` | tool-source identity + execution-source identity (renderer/discovery/build blobs) | N2 | pre-build set | tool pinning |
| `S5` | **owner ruling** — `od_1_reading` token, authority, decision time, validity, revocation link | **before the generation**, owner-authored | post-build package by reference | **the security branch** |
| `S6` | **owner-visible baseline/supersession delta** (present only under `OD-1(b)`) | **before the generation**, owner-authored | post-build package by reference | supersession evidence |
| `S7` | signed-bundle entitlement extraction (stdout-only `codesign -d --entitlements :-`) | N7 | result manifest | B1's measured subject |
| `S8` | app digest (sorted per-file digests) | N7 | result manifest | signed-bytes identity |
| `S9` | v3-bound target-safety artifact + `target_safety_state` | N7 | result manifest | `C15`/state derivation |
| `S10` | **result manifest** — every post-build digest, **explicitly excluding itself** | N8 | `E` (self-excluding) | post-build immutability home |
| `S11` | `C7c` verification record — the anchored-set re-check and predicate results | N8 | result manifest | verification provenance |
| `S12` | reproducibility attestation — the §5.4 proof, controls, and B1 result | N8 | result manifest | clause-1 evidence |
| `S13` | **evidence package commit `E`** — pure-addition child of `A` | N9 | content-addressed | retention |

**Two nodes were dropped and one split, versus A1–A17**: `A17` (`signer-input-anchors.json`) is
**dropped** — its five digest values are already A14 entries and `git cat-file -p A:<path>` *is* the
anchor, so a separate anchor artifact is a redundant digest home and the direct cause of `MC-1`. `A12`
(`generation.json`) is **demoted out of the evidence graph** — it is declared non-load-bearing and has no
consumer, so it belongs to the run ledger, not to the anchored set. `A16` is **split by immutability
timing** into `S6` (owner-sourced, pre-build, never inside the generation's frozen set) and the B1 result
carried by `S10`/`S12` (post-build) — the split is what removes `MC-3`'s E-ii channel. This matches Lane
C's recommended 17→13 and Lane E's "drop A17, split A16 by immutability timing".

### 7.3 Structural invariants (the five rules that do the work)

| # | Invariant | Formal statement | Class it kills |
|---|---|---|---|
| **I-1** | **Digest-edge acyclicity** | No artifact may digest an artifact that digests it, transitively. Pre-build artifacts may be digested only by post-build artifacts; no pre-build artifact may digest another pre-build artifact except the frozen-input manifest digesting the objects it freezes | RC-A (`MC-1`, `CY-2`…`CY-5`) |
| **I-2** | **Closed anchor set** | The anchored set is **exactly** the set of paths `A` adds. There are no unanchored entries inside the frozen manifest and no anchored-but-unchecked artifacts | `MC-2` blast radius |
| **I-3** | **Additive child** | `git diff --diff-filter=MDRT --name-only A E` must be **empty**. `E` may only add | RC-B (`MC-2`, E-ii) |
| **I-4** | **No hybrid artifacts** | No path may be written at two different stages. An artifact's bytes are final at its creating stage or it is not an artifact | RC-B |
| **I-5** | **Owner-only branch in-edges** | Every security-branch selector has in-edges **only** from owner nodes (`S5`/`S6`), and is resolved from repository history strictly prior to `H` | RC-C (`MC-3` E-i) |

### 7.4 Minimum fail-closed predicate set

Unioned from Lane D's `P1`–`P12` and Lane B's eight `OWNER_RULING_*` codes; deduplicated; each justified
as necessary. `MACHINE` = enforceable by a static/deterministic check on repository bytes;
`TIER1` = requires implementation work; `PROCEDURAL` = discipline only, residual risk disclosed.

| # | Predicate | Stage | Kind | Defeats |
|---|---|---|---|---|
| **R1** | **Ruling resolution.** The ruling exists at the declared path, its blob and commit resolve, its digest matches the reference, its commit is a **strict ancestor** of `H`, and it carries a token from the closed vocabulary | N3 | MACHINE | fake `OD-1(b)`; `MC-3` E-i |
| **R2** | **Fail-closed branch default.** Absent, unresolvable, stale, revoked, or ambiguous ruling ⇒ **B1 is mandatory**. No generation-authored field can disable B1 | N3 + N6 | MACHINE | `MC-3` E-i (the admissible-ambiguity case) |
| **R3** | **One-shot consumption.** A ruling commit already consumed by a committed generation may not be consumed again; reuse requires a new owner commit | N3 | MACHINE | stale-ruling replay (Lane D `C-2`) |
| **R4** | **Post-`A` amendment invalidation.** An owner amendment after `A` does **not** retroactively retarget the generation; the only lawful response is a **new generation** | N6 | MACHINE | the one-way DAG's worst new hazard (Lane D `C-3`, fail-open) |
| **R5** | **Ruling identity binding.** The generation's referenced ruling identity must equal the separately retained artifact's identity. A producer-authored string such as `od_1_reading = "b"` is never sufficient | N3 + N6 | MACHINE | `MC-3`; design `:828` |
| **R6** | **Verifier-computed supersession delta.** Under `OD-1(b)`, the delta is computed by the verifier from `S6` + the historical value, not accepted as a producer-supplied record. Design V2 fails only on an *absent* delta, so an empty-present delta satisfies it | N8 | MACHINE | fake `OD-1(b)`; guarantee 4 |
| **R7** | **Anchored-set byte equality.** Every path in the closed anchor set reads back equal from `git cat-file -p A:<path>` | N6 | MACHINE | rewrite-after-freeze |
| **R8** | **Sign-time byte binding.** The scratch bytes actually signed equal `S2` byte-for-byte | N5 | MACHINE | swapped pre-build input; signed-vs-rendered divergence |
| **R9** | **B1 on the measured extraction.** `sha256(S7) == c6e5d058…` under `OD-1(a)` | N7 | MACHINE | read-scope widening (guarantee 3) |
| **R10** | **Retention by git object id.** Every digest in the package resolves to a path present in `E`'s tree | N9 | MACHINE | scratch-only evidence; design `EVIDENCE_NOT_RETAINED` |
| **R11** | **Binding closure and reference resolution.** Every declared reference resolves; reuse the pre-existing `EVIDENCE_REFERENCE_BINDING_VIOLATION` (`scripts/verify-stage-b-sandbox.py:432`), which v3 lacks (design finding 21) | N8/N9 | MACHINE | dangling/unconsumed fields — `baseline_predicate_binding`, `a17_anchor_ref` (`MC-3`); the `A17.baseline_predicate_binding` twin |
| **R12** | **Generation identity separation.** Unique `run_id`; namespace reuse fails closed (design finding 23, currently unenforced) | N1 | MACHINE | stale scratch; namespace collision (Lane A `CY-6` neighborhood) |
| **R13** | **Verifier-derived post-build measurement** (Lane D `P3`) | N7 | **TIER1** | the producer-authored C07 channel — **NOT ENFORCEABLE TODAY**; see §8.4 |
| **R14** | **Allowlist closure, scoped to `OD-1(b)` only** | N5 | **TIER1** | key-value widening on the supersession path. Deliberately **not** added under `OD-1(a)`, where it would duplicate B1 (Lane D agrees with design `:940–942`) |
| **R15** | **Completeness by set difference, not by literal ID** | process | PROCEDURAL→MACHINE | RC-D (`MC-4`). Run the check against the **lane comment lists** with the unmatched complement reported as a finding (Lane F `LANE-F-N4`) |

**Byte-identity discipline is retained unchanged** (guarantee 7). Lane D §8 audited every relation and
found the design's stated discipline **correct**: `parsed(S7) == parsed(S2)` is the only lawful semantic
relation (two legitimate serializations — `codesign` single-line `https://` DOCTYPE, 768 B, versus
`plistlib` multi-line `http://`, 803 B), and it is correctly bounded away from both the signed bytes
(`bytes(scratch) == S2`, byte-exact) and the baseline literal (`R9`, byte-exact). The weakening in the
current system is in the *implementation*, not the design's stated rule.

### 7.5 Topological order and acyclicity proof

Explicit order, with every digest edge pointing backwards to an already-final node:

```
N0  S0                     (by reference; nothing digests a future value)
N1  S1, S2, S3             (digest only S0)
N2  S4                     (digests S1, S2)
N3  S5, S6                 (owner-authored; digest nothing in the generation)
N4  A  = commit(S1,S2,S3,S4)          <- PRE-BUILD ANCHOR; no node digests A's own digest
N5  (build/sign)           (consumes S1,S2,S3,S4 read from A)
N6  (verification, writes nothing)
N7  S7, S8, S9             (digest S2, the signed bundle, S4)
N8  S10, S11, S12          (S10 digests S7,S8,S9,S11,S12 and NOT itself)
N9  E  = commit(S5,S6,S7,S8,S9,S10,S11,S12)   <- PURE-ADDITION child of A
```

**Acyclicity is by construction, not asserted.** Every edge goes from a node with a strictly greater
stage index to a node with a strictly smaller one; `S10` excludes itself; `A` is content-addressed and no
artifact records `A`'s own digest (only `A`'s SHA is *referenced by the run ledger and the package
commit*, which are not digested by anything). There is no mutual edge, so the ordering is a topological
order and the graph admits the chronological execution order — which is exactly what the current design
does **not** have (Lane A `CY-6`: the design's stated execution order is not a topological order of its
own dependency graph, because `A11` is created at C10 but must contain `sha256` of `A12(final)`/`A13`
created at C11).

### 7.6 Owner-ruling binding model (Lane B, verified)

- **Artifact form.** A dedicated tracked ruling artifact instantiating the repository's **already-frozen**
  record shape: `CANONICAL_CONTRACTS.md` §5 `policy_decision` (`policy_decision_id + authority +
  decision_time + expires_at`, `:117–125`), §1's "Effective permission is recomputed at use time" and
  revocation links (`:36`), the dispatch rule that a currently-effective `ALLOW` decision is validated
  and any change requires a **new** decision (`:135–139`), D19 `FROZEN_NOW` ("immutable, exact policy
  decision consumed at dispatch", `docs/architecture/ASTRA_DECISION_REGISTER.md:32`), and
  `policy_decisions.jsonl` as required artifact #2 (`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:93`).
  Lane B recommends instantiating it at `docs/gates/gate0/rulings/<RULING_ID>.md`.
- **When.** Strictly before generation B starts, and its commit strictly prior to `H`.
- **Who.** The owner. `STATE_MAINTENANCE_PROTOCOL.md` §1 puts "Explicit current user authorization" at the
  top of the source-of-truth model, above "Current governing repository contracts and verified Git
  state".
- **Identity binding.** Path + blob + commit + **strict ancestry** + closed-vocabulary token. Honest
  limit: **no cryptographic owner-act attestation is available** (§4), so the mechanism's claim is
  *external to the generation and independently re-resolvable*, not *tamper-proof*.
- **Verifier resolution.** Predicates R1–R5. The verifier resolves the ruling from repository history, not
  from the generation's content, and cross-checks the generation's referenced identity against the
  separately retained artifact.
- **`OD-1(a)` forces B1** because under R2 an absent/ambiguous/unresolvable ruling makes B1 mandatory and
  there is **no generation-authored field whose value can suppress it**; the selector lives outside the
  generation entirely.
- **`OD-1(b)` permits supersession only with authority** via R1 + R6: the ruling must exist, be strictly
  prior, carry the closed token, and the delta must be verifier-computed rather than producer-supplied.

**Rejected ruling homes, with reasons** (Lane B §5): `docs/decisions/` — contains only
`ADR-0001-reference-pack-copy-boundary.md` + `.gitkeep`, a licensing boundary, and declares no authority,
validity, or revocation semantics; `docs/architecture/` — would create a **second drift-prone anchor
home**, the `MB-1` defect class that `COORDINATOR_STATE.md:158–163` explicitly forbids;
`docs/audits/` — inside the governed artifact; a run-ledger prose section — the **actual existing
precedent** (`run-20260913…/ledger.md:485–523`, owner rulings A/B/C) but producer-owned, with no id, no
digest, and no machine-checkable selection, so adopting it unchanged **moves `MC-3` up one level** rather
than closing it.

## 8. Prior-findings completeness matrix

### 8.1 The matrix

**`PRIOR_FINDINGS_MATRIX_PATH` = `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md`**

227 rows, each `FINDING_ID | NAMESPACE | SHORT_TITLE | SOURCE_FILE:LINE | SEVERITY | DISPOSITION | BASIS |
PROPERTY_AT_RISK`. Coverage: `MB-1…MB-7`, `NB-1…NB-16`, `O-1…O-8`, `RD-1…RD-7`, `MC-1…MC-5`, the
expanded `NB-A…NB-G` (24 underlying items), the **entire** numbered comment universe of `FC1 §6` /
`FC2 §5` / `FC3 §7` / `FC4 §9–10` (39 comments), all four accepted `RC1R`/`RC2`/`RC3R`/`RC4` memos,
design §3 findings 1–28, design §9 `R1…R14`, `D-1…D-5`, `E-1…E-33`, and the older-generation
`run-20260919` namespaces (`NC-1…15`, `R3 N-1…9`, `B-1…5`, `G-1…8`, `C7a-B1`, `R2-B1/B2`, `R3-B2`,
`R1-BLOCKER-1`).

| Disposition | Count |
|---|---|
| `STRUCTURALLY_ELIMINATED` | 22 |
| `STILL_APPLICABLE` | 52 |
| `DISCLOSURE_ONLY` | 142 |
| `OUT_OF_SCOPE_WITH_REASON` | 11 |
| **Total** | **227** |

### 8.2 Union by evidence

Lane F's matrix and the parent's §3 classification agree on the substantive partition. The
correspondence:

| Parent class | Lane F class(es) | Agreement |
|---|---|---|
| RC-A (graph coupling) | C1 self-reference/unsatisfiability | STRUCTURALLY ELIMINATED by `I-1`/`I-2` |
| RC-B (mutation-after-freeze) | C2 late-write / mutation-after-freeze | STRUCTURALLY ELIMINATED by `I-3`/`I-4` |
| RC-C (producer branch election) | C3 producer-authored unbound authority | **NOT eliminated by any DAG** — needs `I-5` + R1–R6 |
| RC-D (record honesty) | C4 record-asserts-completeness-it-lacks | **architecture-independent** — needs R15 |
| RC-E (creep) | (not named by Lane F; parent-only, quantitatively supported) | process, not a predicate |
| — | C5 (split: ordering-bound vs environment-bound) | ordering-bound structurally removable; environment-bound (`RD-1`/`O-3` — B1's canonical-worktree / Cellar / `STAGE_B_*` preconditions) **not** |
| — | C7 namespace ambiguity, C8 provenance mis-attribution | eliminated by a symbol table / correct attribution |

**Two lanes and the matrix converge on the same two residual classes** (RC-C and RC-D) that **no**
evidence-graph rewrite eliminates. They are the reason the recommendation is Option B′ *plus* R1–R6 and
R15, not Option B alone.

### 8.3 Count cross-checks and record findings

Lane F's `X-1…X-17` re-derived every count the repository asserts:

- `PRIOR_MB1_TO_MB7_CLOSURE` (7/7) and `RD1_TO_RD7_CLOSURE` (7/7): counts and mapping **MATCH**. Lane F
  records a substantive divergence on two members — `RD-1` and `RD-5` are marked `CLOSED` by the
  recertification but are marked `STILL_APPLICABLE` by Lane F (`LANE-F-N1`).
- The 13/1/1 vs 14/0/1 tally disagreement is **CONFIRMED**: design §14.3 `:1464–1478` gives 14 `FIX_NOW`
  + 0 `DISCLOSE_ONLY` + 1 `PARK_WITH_REASON`; the remediation closeout `:77–79` claims 13/1/1 and names
  the `DISCLOSE_ONLY` as the "mis-stated scope" phrasing, which is `O-7` — **double-booked** across ID
  families (`LANE-F-N2`).
- `remediation ledger.md:188`'s step⇄code binding `PASS` is **FALSE** (`LANE-F-N5` = `MC-5`).
- `FC-closeout:236`'s "6 discovery + 3 gen-1 + 3 gen-2 memos" under-counts the 9 discovery memos actually
  present (`LANE-F-N8`).
- **Spawn-contract correction (`LANE-F-N9`).** This review's own lane contract asserted that `RD-1…RD-7`
  originate in the `run-20260919` lanes `R1`/`R2`/`R3`/`D`/`F`. **That is factually wrong**:
  `grep -rn 'RD-' …/run-20260919-…/` returns no output. `RD-*` is defined only by the remediation wave
  (`R-D:348–362`; design `:1503–1511`). The parent accepts this correction; the wave's own contract was
  defective on that point, and it is recorded rather than quietly fixed.
- **The record-honesty class recurs four nested layers deep in one chain** (`LANE-F-N3`): R-D's own
  `O-1…O-8` set is itself incomplete by two items; design §14.3 `:1482–1483` then guarantees "no reported
  finding is left without a disposition"; the remediation closeout `:21` guarantees "every reported
  non-blocking comment"; and RC4's blocker then named only **1 of the 3** missing items. **Each layer
  audited the layer below with a hand-built list and inherited its blind spot.**

### 8.4 What is NOT preserved — stated plainly

**Guarantee 6 (verifier-derived signed-bundle evidence where governing authority requires it) is NOT
preserved by any architecture that can be built today.** Parent-re-verified at the frozen base:

- `scripts/verify-stage-b-sandbox.py:438–454` returns a hard `NEEDS_WORK` /
  `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub.
- `derive_stage_b_v3_verdict` is imported **only** by tests (`tests/gate0/unit/test_macos_stage_b_v3_verdict.py`,
  `test_macos_stage_b_v3_falsifiers.py`) — no production caller.
- `ENTITLEMENT_ALLOWLIST_VIOLATION` occurs in **no** `.py` file in the repository.
- The verifier CLI (`:529–542`) has **no** app/bundle argument.
- **Lane D's new measured defect `LD-6`.** The repository's only tracked `C07_entitlement_inventory`
  `PASS` (`docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json`)
  records `entitlement_inventory_digest = c6e5d058…` with
  `evidence[0].source = <worktree>/.stage-b-build/StageBSandboxRunner.entitlements`. Parent-measured: the
  bytes at **that exact path today** hash to `3a2c93d0…`. So there is **no admissible verifier-derived
  `C07` precedent in the repository**, and nothing in the implementation can detect the mismatch — the
  validator applies a two-key denylist to a caller-supplied path and checks the digest **shape** only.

This is not a defect of Option B′; it is a **pre-existing, disclosed authority gap** that Option B′
*names* rather than hides. Closing it requires OD-8 and OD-9.

### 8.5 Previously undisclosed finding — privacy/retention conflict

Lane C §10 and Lane D independently surfaced a finding that appears in **no** prior register (`R1–R14`,
`RC2`, `R-B`, the recertification blockers) and is confirmed by parent measurement:

- The design commits A1 — the verbatim `host-discovery.json` — into the tracked pre-build anchor
  (`:416`).
- Parent-measured (value **deliberately redacted here** — reproducing it would itself be the
  disclosure this finding is about): the retained discovery's `signing.common_name` is an
  `Apple Development: <personal-email> (<TEAMID>)` leaf CN that **contains a personal email address**
  (`scripts/stage-b-discover-host.py:31` populates the field). A reader can confirm the property
  read-only with `python3 -c "import json;print('@' in json.load(open('.stage-b-build/host-discovery.json'))['signing']['common_name'])"` → `True`.
- Parent-measured: `docs/gate0/runs/**` is **not** gitignored (`git check-ignore -v` → exit 1), so a
  byte-exact retention would publish that address into permanent git history.
- The design forbids hand-editing a captured discovery (`:873–884`) and contains **zero** occurrences of
  `redact`/`PII`/`privacy`/`email`/`minimis` (parent-measured `grep -nEio` → no matches).

This is a genuine **three-way-separation** tension (input immutability vs package retention), and it is
recorded here as a **new proposed decision `OD-C1`** with three options — (a) accept + disclose,
(b) a declared deterministic render-relevant-only projection (which does **not** perturb `S2`: Lane C
MEASURED that the renderer never reads `signing`), (c) digest-only retention (conflicts with §5.1 clause
2). **The parent takes no decision**; `OD-C1` is added to the owner's queue.

### 8.6 Compatibility note on the wave base

Lane E §1 measured, and the parent confirms, that
`git rev-parse 8e3ba69:<design>` == `git rev-parse e241d4ee:<design>` ==
`git rev-parse d38a1a3:<design>` == `1454b464…`, and
`git log --oneline d38a1a3..8e3ba69 -- <design>` is empty. The frozen wave base's design bytes are
**byte-identical** to the already-adjudicated `NOT_CERTIFIED` recertification subject. This wave is
therefore a *re-reading of settled text for architectural purposes*, not a re-certification — stated so
that no future reader mistakes this review for a certification pass.

## 9. Options considered

### Option A — patch the current A1–A17 architecture again (remediation generation 4)

| Criterion | Assessment |
|---|---|
| Security | Preserves everything in principle, but the measured record is that the last patch **introduced 5 of 5 current material blockers inside its own fixes**, and the design's own B1 enforcement point (C7c) is currently unreachable |
| Simplicity | **Fails.** 1593 lines, 17 artifacts, 29 codes with zero ever removed; gen-3 added +661 lines / 71 % to close 7 blockers |
| Auditability | The artifact graph has no topological order and no acyclicity discipline; a reader cannot mechanically determine which artifact may digest which |
| Authority impact | None — Tier 0 needs an owner ruling only |
| Implementation cost | Low per patch, unbounded in number |
| Risk of another certification loop | **Maximal.** Four generations, four `NOT_CERTIFIED` outcomes, and the defect classes recur inside their own fixes |
| Spec change required | No (under `OD-1(a)`) |

**Rejected.** It is the strategy that produced `MC-1`…`MC-5`.

### Option B′ — replace the evidence lifecycle with the minimal one-way DAG (recommended)

| Criterion | Assessment |
|---|---|
| Security | **Equivalent-or-stronger.** `I-1`…`I-5` eliminate RC-A/RC-B by construction; R1–R6 close RC-C **which no patch of A1–A17 ever closed**; R9 retains B1; R8/R10 retain sign-time byte binding and retention. No predicate is relaxed. Guarantee 6 remains unmet **because it is unmet today** (§8.4) and is named rather than hidden |
| Simplicity | 13 nodes / 9 stages / 15 predicates, against 17 artifacts / 17 steps. `A17` dropped, `A12` demoted out of the graph, `A16` split by immutability timing |
| Auditability | Explicit topological order (§7.5) with a mechanical acyclicity property (`I-1`); every anchored path is checked by one command (`git cat-file -p`), not by a producer-authored digest list |
| Authority impact | One new owner ruling artifact (instantiating `CANONICAL_CONTRACTS.md` §5) + a design revision. **No** C² spec revision under `OD-1(a)`; **no** plan revision (frozen plan `f6b89017…` preserved — Owner Ruling B precedent) |
| Implementation cost | The lifecycle is procedural at Tier 0; R13/R14 are Tier-1 and are **not** required for the architecture to be correct — they are required for guarantee 6 |
| Risk of another certification loop | **Materially lower**: three of the five current blockers become unrepresentable, and the remaining two (RC-C, RC-D) are addressed by named predicates rather than by document growth |
| Spec change required | `POSSIBLY` — only under `OD-1(b)` (the narrow C² revision 7 of the spec-layer question) |

### Option C — abandon Tier-0 procedural recovery; require the Tier-1 machine-enforced implementation first

| Criterion | Assessment |
|---|---|
| Security | Strongest *eventually*: machine-enforced `O_EXCL` capture, frozen-discovery passthrough, `ENTITLEMENT_ALLOWLIST_VIOLATION`, and V1's host surface would close the D-2 channel and make the allowlist real |
| Simplicity | Simple in design, but large in **surface**: new substantive candidate SHA, full re-certification, and R13/R14 are not currently authorized |
| Auditability | High once built |
| Authority impact | **Largest.** Needs OD-8 (V1/V2 scope, production caller for the v3 walk) and OD-9 (durable home for the measured bundle) before implementation, plus a new substantive candidate |
| Implementation cost | **Highest** — the largest of the three options by a wide margin |
| Risk of another certification loop | Moderate; but it **blocks all Gate-0 progress** until it lands, with no partial credit |
| Spec change required | `POSSIBLY` |

**Not recommended now, and not rejected forever.** Option C is the natural **successor** once `OD-8`/`OD-9`
are decided; §7 is deliberately shaped so that R13/R14 slot in as Tier-1 predicates on top of the same
node graph rather than requiring a fourth architecture. Option C is rejected *as the next step* because
it sequences a large, currently unauthorized implementation ahead of a cheap architectural correction,
and because Tier-0 generation B is still worth building for the reproducible input evidence it yields on
its own.

## 10. Recommendation

**Adopt Option B′ — replace the recovery design's evidence lifecycle with the minimal one-way evidence
DAG of §7 — and do not open remediation generation 4 under the A1–A17 architecture.**

**`EXISTING_RECOVERY_DESIGN_DISPOSITION = REPLACE_WITH_HISTORY`.** The existing design is not patched and
not deleted. It is preserved byte-identically as the historical record of the defect, its measured
claims are carried forward in §2 and §3.1, and its four genuinely good elements are **retained and
credited**: B1's byte-exact baseline predicate and its constant, the C7a scratch-copy procedure and its
three precondition constraints (`RD-1`), the C12 path-provenance retention audit, and the `E-13`/`MB-4`
correction. Option B′ is a re-founding of that evidence model, not a rejection of its findings.

**Why recommended, in one paragraph.** The five current material blockers are not five independent
mistakes; they are three structural defect classes plus one process failure, and the measured history
shows the current architecture *produces* them: gen-3 grew 71 % to close seven blockers and introduced
five new ones **inside its own fixes**, and the only enforcement point of the sole anti-widening
predicate is currently **unreachable** because the anchor commit it depends on cannot be created. A
one-way DAG in which the security branch is an owner-authored *input*, no artifact is rewritten after its
anchor, and no pre-build object depends on a post-build value makes RC-A and RC-B unrepresentable rather
than merely detectable, closes RC-C with predicates the current design has never had, and does so with
four fewer artifacts and two fewer stages. RC-D — record honesty — is architecture-independent and is
addressed by R15, which replaces literal-ID grep with set difference against the source lane comment
lists.

## 11. Rejected alternatives and reconsideration triggers

| Alternative | Rejected because | Reconsideration trigger |
|---|---|---|
| **Option A** — remediation generation 4 on A1–A17 | Four generations, four `NOT_CERTIFIED`; last patch introduced 5 of 5 current blockers inside its own fixes; gen-3 already exceeded the two-generation bound | Only if an owner ruling requires the A1–A17 artifact identifiers to be preserved for continuity, and then only with a hard rule that a revision may not add a node or a failure code without naming what it replaces |
| **Option C as the next step** | Sequences a large, currently unauthorized implementation (OD-8/OD-9) ahead of a cheap architectural correction; blocks all progress with no partial credit | Immediately, if the owner decides `OD-8`+`OD-9` and prefers machine enforcement before any generation B |
| **Patch only `MC-1`** (make the anchor commit a bare tree, or drop A17 alone) | Closes the acyclicity cycle but leaves `MC-2` (hybrid artifacts), `MC-3` (producer branch), `MC-4`, `MC-5` untouched — the same incremental move that produced this state | None; it is strictly dominated by Option B′ |
| **Make `A17` the anchor home and drop `A14`** | `A17` is the artifact whose digest `A14` lists; swapping which one is dropped does not remove the mutual edge, only relocates it | None |
| **Add `A16` to the anchored set** (the "obvious" `MC-3` fix) | Lane B measured: a byte-equality re-check over a hybrid pre/post-build artifact **fires on every correct run** — the `MB-4`/`E-13` defect class this design already repaired | None |
| **Populate `a17_anchor_ref` as a digest of A17** | Creates a third cycle `A16→A17→A14→A16` on top of RC1R `N-1`; `C7b` becomes uncreatable | None |
| **Adopt the existing run-ledger prose ruling as the owner-ruling home** | It is the actual precedent, but producer-owned with no id, digest, or machine-checkable selection — adopting it unchanged **moves `MC-3` up one level** | Only if the ledger section is replaced by a separately committed, owner-authored artifact with a closed token |
| **Claim cryptographic owner-act attestation** | Lane B measured that every recent commit is unsigned, `gpg.ssh.allowedSignersFile` is unconfigured, and owner/coordinator share an identity. Spec §42 forbids adding a signing mechanism merely to manufacture attestation (`:1558–1559`) | A §42 reconsideration — a genuine owner architecture decision, not a design choice |
| **Add a value-level entitlement predicate under `OD-1(a)`** | Would duplicate B1 and constitute new architecture (design `:940–942`; Lane D independently declines) | Only under `OD-1(b)`, where R14 scopes it |
| **Preserve the pre-build `shasum -c` manifest in some form** | It is the direct cause of `MC-1`/`MC-2`. Lane C records an acceptable cycle-free fallback if an external auditor requires one: digest **only** `{S1, S2, S3, S4}`, excluding self, `A12` and `A16` | An auditor requirement for a pre-build standalone manifest |
| **Normalize environment-versioned roots** | Already rejected in the design (`:873–884`); the renderer's `resolve()` undoes it structurally | None |
| **Close guarantee 6 by relaxing it** | Would be a security-predicate weakening, forbidden by constraint 6 | None — it must be closed by OD-8/OD-9 or left disclosed |

## 12. Acceptance-criteria proof

| # | Criterion | Proof | Status |
|---|---|---|---|
| 1 | DAG acyclicity with a topological ordering | §7.5: strict stage-index decrease on every edge; `S10` self-excluding; no artifact records `A`'s own digest | **PROVEN on paper** |
| 2 | Immutable-input rule — no frozen input rewritten later | `I-2` (closed anchor set) + `I-4` (no hybrid artifacts) + R7 (anchored-set byte equality) | **PROVEN by construction** |
| 3 | No future dependence — no pre-build object depends on a post-build value | §7.5 ordering; every pre-build node's edges point only to `S0`/earlier pre-build nodes | **PROVEN** |
| 4 | Owner decision binding — the generation cannot choose its security branch | `I-5` + R1 + R5; the selector resolves from repository history strictly prior to `H` | **PROVEN (design-level); enforcement is TIER1** |
| 5 | B1 enforcement — under `OD-1(a)` B1 is unavoidable | R2 (fail-closed default) + R9; there is no generation-authored field whose value suppresses the predicate | **PROVEN (design-level); R9 is MACHINE** |
| 6 | Explicit supersession — `OD-1(b)` requires a separately existing owner ruling before the generation | R1 + R6; `S6` exists only when the owner authored it before `H` | **PROVEN (design-level); R6 is MACHINE** |
| 7 | No semantic downgrade — byte identity stays byte identity where required | §7.4: the design's existing byte/semantic discipline is audited correct and retained unchanged (R8 byte-exact; R9 byte-exact; `parsed(S7)==parsed(S2)` only across two legitimate serializations) | **PROVEN** |
| 8 | Verifier independence — a security claim cannot rest on producer-authored truth alone | R1, R5, R6, R11 make the branch and the delta verifier-resolved. **But guarantee 6 is not met today** (§8.4): no verifier-derived C07 evidence exists, `LD-6` shows no admissible precedent, and R13 is `TIER1` | **PARTIALLY PROVEN — gap disclosed, requires OD-8/OD-9** |
| 9 | Complete finding coverage | §8.1: 227 rows over every persisted namespace, cross-checked against every repository-asserted count; §8.3 records the record-honesty findings the check itself uncovered | **PROVEN, with the Lane F caveat in §12.1** |
| 10 | YAGNI — every retained artifact has one purpose, owner, creation stage, consumer | §7.2: 13 nodes, each with all four named; `A17` dropped, `A12` demoted, `A16` split | **PROVEN** |

### 12.1 Honest limits of this proof

1. **The candidate had no tracked, frozen specification during the wave.** Lane D's blocker A: the
   architecture existed only as the wave's prompt. Lane F's §8 therefore records that every
   `STRUCTURALLY_ELIMINATED` row is **`EDITORIAL_INFERENCE` about a structural property the candidate
   would have to adopt**, not a measurement of a tracked artifact. §7 is this review's attempt to
   discharge that: it is the first written specification of the candidate, and it must be re-verified
   against its own text before being relied on — exactly as this review verified the design it replaces.
2. **Guarantee 6 is not met** (§8.4). Any description of generation B must continue to say "not
   V1-protected, not allowlist-protected".
3. **No cryptographic owner-act attestation exists** (§4). R1–R5 detect a generation that forges or
   mis-cites a ruling; they cannot detect a colluding writer who authors a false ruling in good
   provenance. That residual is irreducible under spec §42.
4. **`OD-C1` is unaddressed** (§8.5) and blocks no stage but should be decided before any byte-exact
   retention lands.
5. **`LD-6` is a live, undetected defect** in the repository's only tracked `C07` `PASS` case and is
   outside this turn's authority to repair.

## 13. `NOT_OBSERVED` register

- **Effective model/reasoning per lane, as read from this session's runtime surface.** Lane A reported
  `VERIFIED EFFECTIVE deepseek-official / deepseek-flash / high` from its session record; Lanes D and E
  reported it as `NOT_OBSERVED` from inside their lanes. The parent did not have a supported runtime
  metadata surface to re-read all six. **All six lanes were declared and dispatched at
  `deepseek-flash` / `high`, and no lane returned `ESCALATION_REQUIRED`; the effective values are
  `NOT_OBSERVED` for the parent's independent confirmation.** No lane is rejected on this basis, but the
  limitation is recorded rather than papered over.
- Whether plan revision 9 ever received a formal owner **approval**, as distinct from the recorded
  **implementation-scope authorization** — carried forward from the recovery design §11, unchanged.
- Independent host/operator reproduction of any reproducibility proof (single-host only today; design
  `R3`).
- `codesign`/`swift build` internal network behaviour (design `R7`).
- Whether the `c6e5d058…` half of the baseline pair was re-measured by any lane: **it was cited, not
  re-measured** — executing `codesign` was outside every lane's authorization. The `3a2c93d0…` half was
  independently re-derived in memory by Lane C (803 B) and parent-confirmed from the retained file.
- The rejected `RC1` (`79171ee`) and `RC3` (`9d46d73`) lane comment sets: their namespaces exist in no
  commit (Lane F §8).
- Per-item re-adjudication of the entire `run-20260919`-wave namespaces (Lane F swept but did not
  individually re-verify each).
- Any finding raised only in chat and never persisted — unobservable by construction (Lane F §8).
- Whether a generation-4 remediation wave has opened since the frozen base.

## 14. Write-boundary and non-activity attestation

| Surface | Status | Evidence |
|---|---|---|
| Existing recovery design | **UNCHANGED** | blob `1454b464…` / sha256 `60a96dc0…` at the frozen base and at this turn's head |
| `docs/gates/gate0/COORDINATOR_STATE.md` | **UNCHANGED** | not written by this turn |
| C² specification | **UNCHANGED** | blob `f0d070f6…` |
| Frozen revision-9 plan | **UNCHANGED** | blob `f6b89017…` |
| Runtime code, scripts, tests, schemas, macOS | **UNCHANGED** | no lane wrote outside its single memo path; `git diff --name-only <base> HEAD -- src scripts tests schemas macos` empty |
| Canonical `main` | **UNCHANGED** | `e551bec3…`; no push of this turn touches `main` |
| `LIVE_PROBE_EXECUTED` | **NO** | no lane executed a build, sign, renderer, `codesign`, or probe |
| `NETWORK_PROVIDER_ACTIVITY` | **NO** | no provider/cloud inference or transport; no hostname attempt |
| `MODEL_DOWNLOAD` | **NO** | — |
| `DEPENDENCY_INSTALL` | **NO** | — |
| `PROTECTED_MEDIA_TOUCHED` | **NO** | — |
| `OWNER_DECISIONS_TAKEN` | **NONE** | all nine `OD-1`…`OD-9` remain undecided; `OD-C1` is *proposed*, not decided |
| `IMPLEMENTATION_AUTHORIZED` | **NO** | — |

**Lane write-scope verification (parent).** All six lanes: head SHA equals the declared handoff value;
branch is the assigned lane branch and not `main`; exactly **one** commit since the base; `git diff
--name-only <base>...<head>` returns **exactly** the declared single memo path; `git status --porcelain`
empty (no untracked residue); memo bytes identical to the lane commit (`git hash-object` ==
`git rev-parse HEAD:<memo>`); preflight tuple present with `head_sha == base_sha`. No lane wrote outside
its allowed path. No lane edited this ledger.

| Lane | Head | Memo blob | Memo lines | Disposition |
|---|---|---|---|---|
| A | `a0d8312cdf9a075508ccfa46cb6d76dd771dbbcf` | `8901818a…` | 929 | **INTEGRATED** |
| B | `f9680d68de33e45ce6313bfc60063e167fab690d` | `d4fdcc59…` | 867 | **INTEGRATED** |
| C | `4714f8e0b4f330fda06beeef7153d5b479d62e1f` | `dc8589fd…` | 695 | **INTEGRATED** |
| D | `b44256515a6d13aad725e99db7e86029541cedd4` | `4bd0abbc…` | 1511 | **INTEGRATED** |
| E | `223ba65ddd3f9f266f638d999eac75e0cbe893f8` | `72785591…` | 907 | **INTEGRATED** |
| F | `8b3f018ef46e8e9f28cf886cca697da4a21e61a4` | `10ae0442…` | 1035 | **INTEGRATED** |

Four lanes exceeded their memo length targets (B 867/700, D 1511/900, E 907/800, F 1035/1200 — F within
target). Each disclosed the overshoot and its reason. The parent accepts the overshoot: every deliverable
was returned, and the excess is line-cited evidence rather than narrative.

## 15. Standing and terminal disposition

```
GATE0_RECOVERY_EVIDENCE_ARCHITECTURE_REDESIGN_READY_FOR_REVIEW
```

| Field | Value |
|---|---|
| `BASE_SHA` | `8e3ba69b66905c05038dc3c2710bc42315898dfb` |
| `CURRENT_CONTROLLER_SHA` | the tip of `controller/gate0/portfolio-v1` — the commit that introduces this document, recorded forward in the run ledger §6 after the end-of-turn push. Deliberately **not** asserted here: a commit cannot record its own SHA, and asserting an unrecorded anchor is exactly the `MB-1` defect class this review exists to eliminate |
| `CURRENT_MAIN_SHA` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (unchanged) |
| `SUPERPOWERS_WORKFLOWS_USED` | `receiving-code-review`, `systematic-debugging` (Phase 1 root-cause + Phase 4.5 "3+ fixes failed → question the architecture"), `brainstorming` (design research, no `writing-plans`), `dispatching-parallel-agents`, `verification-before-completion` |
| `ROOT_CAUSE_CLASSIFICATION` | RC-A unbounded artifact-graph coupling (no acyclicity discipline, no topological order) · RC-B mutation-after-freeze via hybrid pre/post-build artifacts · RC-C producer election of a security branch (the selector lives inside the generation and its binding fields are consumed by nothing) · RC-D record asserts completeness it lacks (literal-ID grep, hand-built disposition tables, recursion four layers deep) · RC-E descriptive-artifact creep under an unbounded patch budget (measured: +71 % document growth in the generation that introduced 5 of 5 current blockers) |
| `OPTIONS_CONSIDERED` | A patch A1–A17 again (rejected); B replace with the one-way DAG (recommended, augmented to B′); C abandon Tier-0 and require the Tier-1 machine-enforced implementation first (rejected as the next step, endorsed as the successor) |
| `RECOMMENDED_OPTION` | **Option B′** — the minimal one-way evidence DAG of §7 (13 nodes, 9 stages, 15 predicates, invariants `I-1`…`I-5`) |
| `WHY_RECOMMENDED` | Three of the five current material blockers become unrepresentable by construction rather than detectable; RC-C is closed by predicates the current architecture has never had; RC-D is closed by an instrument rather than by document growth; it is smaller (13 nodes vs 17 artifacts, 9 stages vs 17) and needs no C² spec revision and no plan revision under `OD-1(a)` |
| `PROPOSED_ARTIFACT_GRAPH` | `S0` head+sealed generation A → `S1` discovery bytes, `S2` renderer output, `S3` run config/argv → `S4` tool+source identity → **`S5` owner ruling, `S6` owner delta** (owner-authored, prior to `H`) → `A` pre-build anchor commit → build/sign → `S7` extraction, `S8` app digest, `S9` target-safety → `S10` self-excluding result manifest, `S11` verification record, `S12` reproducibility attestation → `E` pure-addition evidence commit |
| `TOPOLOGICAL_ORDER` | `S0 → {S1,S2,S3} → S4 → {S5,S6} → A → build/sign → {S7,S8,S9} → {S10,S11,S12} → E`; every edge decreases the stage index; `S10` excludes itself; no artifact records `A`'s own digest |
| `OWNER_RULING_BINDING` | A dedicated owner-authored ruling artifact instantiating the frozen `CANONICAL_CONTRACTS.md` §5 `policy_decision` shape, committed strictly before `H`; referenced by path+blob+commit+strict ancestry+closed token; resolved by the verifier from repository history, never from the generation's content. Honest limit: no cryptographic attestation is available, so the claim is *external to the generation and independently re-resolvable*, not *tamper-proof* |
| `B1_ENFORCEMENT_MODEL` | `I-5` (owner-only branch in-edges) + R2 (absent/ambiguous/unresolvable ruling ⇒ B1 **mandatory**) + R9 (`sha256(S7) == c6e5d058…` under `OD-1(a)`, evaluated on the verifier-derived extraction). No generation-authored field can suppress the predicate |
| `PRE_BUILD_IMMUTABLE_SET` | `S1`, `S2`, `S3`, `S4` — set exactly equal to the paths the anchor commit `A` adds; no hybrids; digested only by post-build artifacts |
| `POST_BUILD_RESULT_SET` | `S7`, `S8`, `S9` (measurements), `S10` (self-excluding result manifest), `S11` (verification record), `S12` (reproducibility attestation) |
| `PACKAGE_BINDING_MODEL` | `E` is a **pure-addition child of `A`** (`git diff --diff-filter=MDRT --name-only A E` empty, invariant `I-3`); every digest in the package resolves to a path present in `E`'s tree (R10); `S5`/`S6` are bound by reference to owner-authored commits prior to `H` |
| `PRIOR_FINDINGS_MATRIX_PATH` | `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-F-findings-matrix.md` (227 rows; 22 structurally eliminated / 52 still applicable / 142 disclosure-only / 11 out-of-scope) |
| `SPEC_CHANGE_REQUIRED` | **POSSIBLY** — **no** C² revision under `OD-1(a)` (spec §43 `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`; design `:961`, `:1213–1221`); under `OD-1(b)` the narrow C² revision 7 of the spec-layer question may be required |
| `PLAN_CHANGE_REQUIRED` | **AFTER_DESIGN_APPROVAL** — the frozen revision-9 plan is **not** rewritten (Owner Ruling B precedent; design M1 `:1102–1103`); any plan effect is a later authorized revision |
| `EXISTING_RECOVERY_DESIGN_DISPOSITION` | **REPLACE_WITH_HISTORY** — preserved byte-identically as the historical defect record; its four sound elements (B1 + constant, the C7a scratch-copy procedure with `RD-1`'s three preconditions, the C12 path-provenance retention audit, the `MB-4` correction) are retained and credited; it is not patched again |
| `RUNTIME_CODE_CHANGED` | **NO** |
| `EXISTING_DESIGN_CHANGED` | **NO** |
| `SPEC_CHANGED` | **NO** |
| `PLAN_CHANGED` | **NO** |
| `CANONICAL_MAIN_CHANGED` | **NO** |
| `LIVE_PROBE_EXECUTED` | **NO** |
| `NETWORK_PROVIDER_ACTIVITY` | **NO** |
| `MODEL_DOWNLOAD` | **NO** |
| `DEPENDENCY_INSTALL` | **NO** |
| `PROTECTED_MEDIA_TOUCHED` | **NO** |
| `OWNER_DECISIONS_TAKEN` | **NONE** — `OD-1`…`OD-9` all remain undecided; `OD-C1` (privacy/retention, §8.5) and Lane B's `OPEN-B1…OPEN-B7` are **proposed**, not decided |
| `IMPLEMENTATION_AUTHORIZED` | **NO** |

**`FORMAL_GATE0_STATE_AFTER_THIS_REVIEW` (unchanged by this review):** maturity `M3_SYNTHETIC_READY`;
Stage B `NEEDS_WORK`; `C12 = NOT_OBSERVED`; live v3 signed probe `NOT_EXECUTED`; no Stage-B
`CERTIFIED_CANDIDATE_SHA`; Gate `NOT_PROMOTED`.

**Open owner queue after this review.** `OD-1`…`OD-9` (nine, all undecided; six — `OD-1`, `OD-2`,
`OD-3`, `OD-4`, `OD-6`, `OD-8` — block generation B's start), plus newly proposed `OD-C1`
(privacy/retention) and Lane B's `OPEN-B1…OPEN-B7` (ruling-authority ref, standing-vs-generation-scoped
rulings, rulings path, minimum delta content, whether the eight `OWNER_RULING_*` codes sit inside OD-8's
grant, whether to fix RC1R `N-1` in the same revision, and R-a vs R-b).

**`END_SYNC_STATUS`:** recorded in the run ledger §6 after the post-push fetch/compare.
