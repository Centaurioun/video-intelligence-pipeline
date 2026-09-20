# LANE-E — Graph / Minimality: the smallest identity-bearing home for the `N4` build output

**Run:** `run-20260920-gate0-build-output-identity-architecture-review`
**Lane:** `LANE-E` — graph / minimality, `REVIEW_ONLY`
**Task:** determine the **smallest graph change** that gives the `N4` signed application bundle an
identity-bearing home, produce a full new topological order, and attack the recommendation.
**Subject document (read-only, 774 lines):**
`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`

---

## 0. Preflight tuple (verbatim, observed)

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-E
branch=agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-E-graph-minimality
base_sha=59b8bfaeeab9aa74763543755c38ca4384102687
write_mode=REVIEW_ONLY
allowed_write_paths=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-E/docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-E-graph-minimality.md
```

**Observed head_sha = `59b8bfaeeab9aa74763543755c38ca4384102687` = base_sha. `git status --porcelain`
empty at entry. PREFLIGHT PASS.**

Commands and observed results:

| Command (workdir = lane worktree) | Observed result |
|---|---|
| `git rev-parse HEAD` | `59b8bfaeeab9aa74763543755c38ca4384102687` |
| `git rev-parse --abbrev-ref HEAD` | `agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-E-graph-minimality` |
| `git status --porcelain` | *(empty)* |
| `git log --oneline -3` | `59b8bfa review(gate0): record end-of-turn sync evidence for the final spec review` / `447e680 review(gate0): final-review ledger and closeout — GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_REVIEW_FAILED` / `f1b365e review(gate0): FR4 privacy/completeness/record-honesty final-review lane memo (BLOCKED)` |
| `wc -l docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | `774` |
| `grep -nE '^(models\|output\|outputs)/' .gitignore` | `24:models/`, `30:output/`, `31:outputs/` (confirms `R6`, spec L745) |
| `ls -d /Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/` | directory PRESENT (read-only inspection only; not used) |

## 0.1 Model / reasoning declaration

- **Intended (from the spawn contract):** provider `deepseek-official`, model `deepseek-flash`,
  reasoning `high`.
- **Effective evidence I can observe from inside this session:**
  - Harness runtime config `~/.dsh/settings.yaml` reports
    `agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`.
  - `DSH_SESSION_ID=15379b0e-eee2-4118-a837-ac853dc5af38`; `DSH_HOME=/Users/yusuf/.dsh`;
    `DSH_WEB_URL=http://127.0.0.1:3080`.
- **Limit of the claim.** I can observe the *configured* default model/reasoning and the session id; I
  **cannot** observe a signed per-request provider/model assertion from inside the turn. The honest
  statement is: *effective model/reasoning is `deepseek-official` / `deepseek-flash` / reasoning `high`
  as configured for this harness session; not independently attested.* No `ESCALATION_REQUIRED`: the
  work is architecture synthesis at the assigned `high` level.

## 0.2 Scope observed, prohibitions, files inspected

- **Read scope exercised:** the 774-line spec (all sections read; §3, §4, §5, §6, §7, §14, §15 read in
  full and cited below); the final-review lane memos and ledger for the accepted defect; the prior
  architecture-reset minimality lane; `.gitignore`; the canonical `.stage-b-build/` directory listing.
- **Prohibitions observed:** no edit to the spec, the two audit docs, `COORDINATOR_STATE.md`, the C²
  spec, the rev-9 plan, runtime code, tests, scripts or schemas; no build/sign/`codesign`/`swift build`;
  no live probe, network, provider call, model download or dependency install; no protected-media touch;
  **no nested delegation**; exactly one file written (this memo).
- **Files inspected (read-only):**
  1. `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (774 lines)
  2. `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-review/ledger.md`
     (`P-MB-14` row at L184; disposition at L191, L197, L225, L255)
  3. `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-review/lanes/FR1-graph-ordinal-chronology.md`
     (`B1` L198–213, `B2` L215–221, `B3` L223–232, `B4` L234–242, `B5` L244–261, §8 L263–294)
  4. `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-review/lanes/FR3-security-verifier-independence.md`
     (`MB-2` L239–245, §1.1 L40–63)
  5. `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-E-minimality-yagni.md`
     (§8 L514–560, prior 12-node minimal set — background only)
  6. `.gitignore`
- **Candidate files changed: `NONE`.** The only file written anywhere is this memo.

---

## 1. The defect, restated as two binding requirements

The accepted defect (`P-MB-14`, final-review ledger L184; security lane `MB-2`, FR3 L239–245) is that
the graph has no identity-bearing home for the bundle `N4` produces, so `P9` cannot prove `S8`/`S9` were
measured from **the same artifact** `N4` produced. Reading `P9` (L286) and `§9.7` (L500–501) against
`§7.2` (L332–333), `§7.4` (L358) and `§14.2` `R10` (L746), the defect decomposes into exactly two
requirements that any candidate must satisfy:

- **R1 — intra-measurement coherence.** `S8` (`SIGNED_ENTITLEMENT_EXTRACTION`, L98) and `S9`
  (`SIGNED_APP_IDENTITY`, L99) must be measured from **one** object. Today `S9`'s clause ("equals the
  verifier's own read of that same bundle", L286) compares two verifier-derived values to each other and
  therefore binds nothing (FR3 L49–51).
- **R2 — build-boundary binding.** That one object must be identifiable as **the bundle `N4` produced**,
  so that a swap of the scratch bundle between `N4` (`§4.1` L162) and `N5` (L163) is detected. Today
  `§7.2` re-reads only the anchored inputs after the build (L332–333), so the bundle is mutable in that
  window with no predicate over it (FR3 L52–53).

**A candidate that satisfies R1 but not R2 is not a fix.** In particular, a "snapshot" that is created
*by the verifier at `N5`* — however content-addressed — is still created **after** the swap window and
therefore binds nothing. This is the single most important filter in the analysis below, and it is what
eliminates several superficially cheaper options.

Two governing principles inherited from the lane contract are used as kill criteria:

- **(A) PATH** — a producer-authored path is not identity (L286's last sentence excludes it; L93 makes
  `S3`, which supplies the derived path, producer-owned).
- **(B) OBJECT IDENTITY** — a verifier-computed digest is identity only for the bytes actually measured.
- **(C) RETAINED EVIDENCE** — a later auditor can re-measure only if the bytes remain durably retained
  (`§7.4` L352–358; `§14.2` `R10` L746).

## 2. The forcing result (used by every variant)

**Fact 1 — the seal must be content-addressed at the build boundary.** R2 requires an identity for the
bundle that is fixed **at or before the end of `N4`** and re-readable at `N5`. A producer-authored digest
file is not identity (principle A) *and* is forbidden by the spec's own design: `§7.1` L313–314 states
"**No manifest lives inside that set**, and no member of it hashes itself… a redundant digest-home
artifact would recreate the `MC-1`/`A14↔A17` cycle." A destination-path-only rule fails too: the
measurement path is derived from producer-authored `S3` (L93, L286), which is precisely the excluded
channel. Therefore the identity must be a **Git content-addressed object** — the spec's own idiom for
`S7` (L97) — created as `N4`'s terminal act.

**Fact 2 — a worktree artifact cannot carry that identity.** If the identity is a plain worktree file, it
is rewriteable between its creation and `N5`, so an attacker who swaps the bundle can swap the identity
file in the same act; the verifier's recomputation then compares against the rewritten expectation and
passes. Immutability of the expectation therefore also requires a committed object.

Facts 1+2 give: **the identity home must be a content-addressed commit created at the build boundary**,
and it must be re-read from the object database at `N5` exactly as `P6` re-reads `S1`…`S4` from `S7`
(L283, L319–321).

**Fact 3 — the ordinal squeeze.** `I-1` (L199–209) requires `ord(Y) < ord(X)` for every digest relation
and forbids any relation between same-ordinal nodes (L206–209). The seal is a digest subject of `S8`
(`S8` is measured *from* it) and, if it descends from `S7`, is also a digest subject of nothing but is a
consumer of `S7`. Hence the seal must satisfy `ord(S7) < ord(seal) < ord(S8)` with **strict** inequality
on both sides. In the spec's current table `ord(S7)=4` and `ord(S8)=5` (L199) are **adjacent integers**,
so a new rank is forced *unless an existing rank is vacated*.

**Fact 4 — the spec's ordinal table is already unsatisfiable, and its repair vacates a rank.** FR1 `B1`
(L198–213) proves `S2→S1` and `S2→S3` are same-ordinal (all three at 2, L199), and FR1 `B2`
(L215–221) proves `S6→S5` is same-ordinal (both at 1). Any internally `I-1`-consistent order — which
E3 requires — must separate them. The minimal separation is `{S1,S3}` together (no declared edge between
them, `§3.1` L91/L93) and `S2` strictly above both; `S6` strictly above `S5`. That repair *also* drops
the total rank count from 10 to 9 by merging `S0` with `S5` (`S0`'s bytes are the pre-existing head and
depend on nothing in this graph, L90; `S5`'s bytes are the owner ruling and depend on nothing in this
graph, L95; `I-5`'s "strictly prior to `S0`" is a Git-ancestry relation, not a digest edge, L257). **The
seal then consumes exactly the vacated rank.** Net ranked-ordinal change: **0**.

---

## 3. E1 — Four (plus two sub-)variants, exact sets, ordinals, and invariant checks

Notation: `B` denotes the seal commit. "Nodes" counts `S0`…`S13` plus any addition. All line citations
are to the 774-line spec unless prefixed `FR1`/`FR3`/`ledger`.

### 3.1 Variant 1 — new first-class node `S9b` (`BUILD_OUTPUT_SEAL`)

- **New node:** `S9b` `BUILD_OUTPUT_SEAL` — commit `B` over the signed bundle, `parent(B) = S7`,
  whose tree is `S7`'s tree plus exactly the bundle paths; identity = `B`'s commit SHA.
- **Changed nodes:** `S9` stays `SIGNED_APP_IDENTITY` (verifier, `N5`) but its `Consumed by`/subject
  cell re-points to `S9b`; `S10` records `S9b`'s SHA.
- **Stages/sub-stages:** `N4` gains sub-order `N4a` (build/sign) → `N4b` (seal). Stages stay 9.
- **Ordinals (combined with the Fact-4 repair):** `{S0,S5}=0`; `{S1,S3,S4,S6}=1`; `{S2}=2`; `{S7}=3`;
  `{S9b}=4`; `{S8,S9}=5`; `{S11}=6`; `{S12}=7`; `{S10}=8`; `{S13}=9` → **10 groups** (unchanged).
- **I-1 PASS.** Every edge: `S2→S1`,`S2→S3` (1<2); `S3→S5`,`S6→S5` (0<1); `S7→S0,S1,S2,S3,S4`
  (0/1/2<3); `S9b→S7` (3<4), `S9b→S2` (2<4); `S8→S9b` (4<5), `S9→S9b` (4<5); `S11→…` (max 5<6);
  `S12→…S11` (6<7); `S10→…S12` (7<8); `S13→…S10` (8<9). No same-ordinal edge.
- **I-2 PASS.** The closed prepaid anchor set `{S1,S2,S3,S4}` (L254) is untouched, and `S9b` must
  **not** be added to it: `I-2` is a *prepaid* constant evaluated at `N3` (`§4.1` L161), and a
  content-addressed object derived from the build cannot exist at that instant. Stated boundary, PASS.
- **I-3 PASS.** Bundle paths are **Adds**; `git diff --diff-filter=MDRT --name-only S7 S13` (L344)
  remains empty. `parent(S13)` is re-stated as `S9b` with `ancestor(S7,S13)`, so the bundle is authored
  once (`N4b`) and inherited, not re-added.
- **I-4 PASS.** `S9b` is written only at `N4b` (L256). `S13`'s inheritance is retention, not authorship
  — the same relation `S7`→`S13` already has under `I-3` (L255).
- **I-6 PASS.** `S8→S9b` at 4<5, `S10→S9b` at 4<8; nothing consumes `S13`. (L258)
- **P11 FAIL as written.** (L288) Both arms — path in `S13`'s tree, external `S5`/`S6` — miss a
  **commit-object** reference; `git ls-files --error-unmatch` (L355) cannot be applied to it. This is
  FR1 `B5` (L244–261) made load-bearing. Requires arm **(c)**. PASS after amendment.
- **§7.4 FAIL as written → PASS after branch (c).** The bundle *paths* resolve by branch (a) (L354);
  the seal's *SHA* resolves by neither branch and needs a third branch.
- **Tier: Tier-1.** Needs code: a build-terminal seal step, a verifier re-read, and removal of any
  CLI-supplied measurement subject (`§12.2` item 3, L651).
- **Cost vs V2:** one extra node whose content is derivable from the seal's tree walk; `S9` survives only
  as an indirection over it. This is an `I-10`-shaped (L262) "declared-but-redundant" node.

### 3.2 Variant 2 — redefine `S9` in place as the identity-bearing seal (**RECOMMENDED**)

- **No new node.** `S9` is redefined: `SIGNED_APP_IDENTITY` → `SIGNED_BUILD_OUTPUT_SEAL`, created at
  `N4b`, owner producer (mirroring `S7`, whose owner is producer, L97), identity = `B`'s commit SHA.
  Per-file digests are **derived** by the verifier from `B`'s tree at `N5` and are no longer a separate
  artifact. `S8` is unchanged in content, but its subject is pinned to `S9`.
- **Stages/sub-stages:** as V1 — `N4a`/`N4b`; stages stay 9; sub-stages 3 → 5.
- **Ordinals:** identical to V1 — **10 groups, unchanged**.
- **I-1 PASS** (identical edge set to V1).
- **I-2 PASS** (identical reasoning to V1; `S9` must not enter the prepaid set).
- **I-3 PASS** (identical reasoning to V1).
- **I-4 PASS.** `S9` written once, at `N4b` (L256). Re-reading at `N5` is not a write, exactly as `P6`
  re-reads `S7` at `N5` (L283).
- **I-6 PASS.**
- **P11 FAIL as written → PASS after arm (c)** (same as V1, and *shared* with FR1 `B5`).
- **§7.4 FAIL as written → PASS after branch (c)** (same as V1).
- **Tier: Tier-1** (same code as V1; `§12.2` item 3 is **amended, not added to**).
- **Minimality:** strictly dominates V1 — identical structure, one fewer node, no redundant
  digest-set artifact. **The node count stays 14 as a consequence of choosing the smaller change, not to
  preserve 14 for continuity.** If the owner refuses to redefine `S9`, the honest cost is V1's 15 nodes.

### 3.3 Variant 3 — split `N4` into producer `N4` and verifier-seal `N4b` as two *stages*

- **Node/ordinal set:** identical to V2.
- **Stages:** 10 (`N0`…`N8` + `N4b`); sub-stages 3.
- **I-1 / I-2 / I-3 / I-4 / I-6:** identical to V2 (stage granularity does not change ordinals).
- **P11 / §7.4:** FAIL as written → PASS after the same amendments.
- **Tier: Tier-1.**
- **Assessment:** the delta over V2 is **stage-count bookkeeping only** — it changes `§3.4`'s "Stages 9"
  (L142), `V-2` (L691), the `§4.1` "has nine rows" claim (L168–169), and the `C-1` narrative (L74) that
  makes 9 stages true "rather than asserted", with **zero** additional guarantee. V2 already gets the
  ordering by sub-stage, which is the spec's own device for intra-stage order (`§4.2` L184–190).
  **Ranked below V1**: V1 buys a node, V3 buys *nothing* and breaks a count the spec defends twice.

### 3.4 Variant 4 — seal-by-destination: `N4` writes into a verifier-owned sealed destination

Definition: `N4a` writes the bundle to a destination path derived from the frozen inputs; the destination
is declared verifier-owned; `S9` records the content-addressed tree hash of that destination; **no commit
object** is created.

- **Node/ordinal set:** as V2 (14 nodes, 10 groups). `S9` at 4, `S8` at 5.
- **I-1 PASS** (nominally — the ordinal letters are the same).
- **I-2 PASS.**
- **I-3 PASS** (bundle paths are Adds at `N7`).
- **I-4 FAIL.** The artifact's identity lives on a scratch path while its bytes appear in the package;
  "an artifact's bytes are final at its creating stage, **or it is not an artifact**" (L256). A
  not-an-artifact cannot be a node.
- **I-6 FAIL** in substance: the "expected" tree hash has no frozen home, so nothing prevents both the
  bundle and the expectation from being rewritten before `N5` — R2 is not closed.
- **P11 FAIL, irreparably.** L288 explicitly forbids a reference resolving "to an untracked path,
  scratch". The destination is, by `§7.2` (L325), scratch.
- **§7.4 FAIL.** L357–358: "`.stage-b-build/`, the ephemeral scratch directory, and the build-products
  directory are never an acceptable home."
- **Tier: Tier-1**, and **not smaller** in any meaningful sense: it saves no node, no ordinal, no stage
  and no code versus V2, and it fails three invariants. **REJECTED.**

### 3.5 Sub-variant 2′ — seal at the same ordinal as `S7` (parent `S0`, not `S7`)

The cheapest possible ordinal-preserving form: seal as a commit with `parent = S0`, placed at **ord 4
with `S7`**, so `S8`/`S9` stay at 5. `S7` and the seal are provably mutually digest-independent in that
construction (neither's bytes contain the other's identity), so `I-1`'s same-ordinal rule is *satisfied*
— this is the genuine self-attack on V2, and it is **legal**.

**Rejected, deliberately, with the reason stated:** it saves one integer rank (11→10 in the
V2-without-Fact-4 accounting) at the price of (i) severing the seal from the anchor — the package chain
`S0→S7→B→S13`, on which `I-3`'s mechanical diff (L344–346) and `§7.4`'s branch (b) (L354) are stated,
becomes unstatable without new wording; and (ii) introducing, in the exact area under repair, a **new
same-ordinal non-edge pair** whose independence a reader and `V-4` (L693) must each re-derive. The
spec has already been falsified twice by same-ordinal pairs (`B1`, `B2`; FR1 L198–221) and `V-4` was
shown not to see them (FR1 `B3`). **Paying one rank to avoid a third instance of the defect class is the
correct trade.** Recorded as a rejection-with-trigger: adopt 2′ only if the owner also mandates an
explicit `V`-check over same-ordinal non-edges.

### 3.6 Sub-variant 2″ — keep the 11-rank table (do not merge `S0`/`S5`)

If the owner prefers `S5` to keep its own rank for readability (`0:{S0}`, `1:{S4,S5}`, …), the table has
**11 groups** and `§3.4`'s "Ranked ordinals 10" (L146) changes to 11. Identical guarantees to V2. This
is a **presentation choice, not a structural one**; V2's 10-group form is recommended because it takes
`§3.4`'s ordinal row to **zero** delta, and the merged pair `{S0,S5}` is provably independent.

### 3.7 Comparison table

| Variant | Nodes | Stages | Sub-stages | Ordinal groups | I-1 | I-2 | I-3 | I-4 | I-6 | P11 | §7.4 | Tier | Minimality rank |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **V2 redefine `S9` (REC)** | **14** | **9** | **5** | **10** | PASS | PASS | PASS | PASS | PASS | FAIL→PASS w/ arm (c) | FAIL→PASS w/ branch (c) | Tier-1 | **1 (minimal)** |
| V1 new node `S9b` | 15 | 9 | 5 | 10 | PASS | PASS | PASS | PASS | PASS | FAIL→PASS w/ (c) | FAIL→PASS w/ (c) | Tier-1 | 2 |
| V3 split `N4`/`N4b` stages | 14 | 10 | 3 | 10 | PASS | PASS | PASS | PASS | PASS | FAIL→PASS w/ (c) | FAIL→PASS w/ (c) | Tier-1 | 3 |
| V4 seal-by-destination | 14 | 9 | 5 | 10 | PASS* | PASS | PASS | **FAIL** | **FAIL** | **FAIL** | **FAIL** | Tier-1 | 5 (rejected) |
| V2′ seal at `S7`'s rank | 14 | 9 | 5 | 10 | PASS | PASS | PASS | PASS | PASS | FAIL→PASS w/ (c) | FAIL→PASS w/ (c) | Tier-1 | 4 (rank-avoidance only) |
| V2″ no `S0`/`S5` merge | 14 | 9 | 5 | 11 | PASS | PASS | PASS | PASS | PASS | FAIL→PASS w/ (c) | FAIL→PASS w/ (c) | Tier-1 | = V2 (presentation) |

`*` V4's `I-1` "PASS" is nominal only — its expected identity has no frozen home, so the ordinal letters
describe an object that `I-4`/`I-6`/`P11`/`§7.4` jointly refuse to admit.

**`P11` and `§7.4` must be read as "FAIL as written, PASS under a required shared amendment."** The
amendment is **not** attributable to the recommended variant: FR1 `B5` (L244–261) proves `S7`'s own SHA
already has no lawful home. One arm and one branch retire **two** homeless identities (`S7`'s SHA and the
seal's SHA) instead of one.

---

## 4. E2 — The tree / commit question

| Question | Answer | Ordinal / structural argument |
|---|---|---|
| Must the snapshot have its **own content-addressed commit**? | **YES.** | Fact 1: a producer-authored digest file is not identity (principle A; L286's exclusion of producer-authored paths) and is barred by `§7.1`'s no-manifest design (L313–314). Fact 2: a worktree identity file is re-writable before `N5`, so the expectation can be swapped with the bundle. Only a committed object is immutable and re-readable. |
| Does **`S13`'s tree suffice** for identity? | **NO — it suffices for *retention* only.** | `S13` is created at `N7` (L103, L165), **after** `N5`. A verifier at `N5` cannot compare against a tree that does not yet exist; and `S13`'s tree is assembled from the working tree at `N7`, so it **inherits** any swap performed in the `N4→N5` window. `§7.4` branch (a) (L354) makes `S13`'s tree the durable **home** for the bundle paths — that is a different property from being the measurement-time **identity**. |
| Is a **single `S13` tree enough** when `S10` must record the bundle identity? | **NO.** | `S10` is created at `N6c` (L100, L190), **before** `S13`, and `P13` (L290) plus `§7.3` (L338) forbid `S10` from referencing `S13`. `S10` may name only earlier identities (L190, L192–193, L218–219). So `S10` needs a bundle identity that exists at `N6c` — i.e. a pre-`N5` object. |
| Where does the seal's identity lawfully live? | **In `S10` (recorded forward, like `S7`'s), resolved by a new commit-object arm of `P11` and a new branch (c) of `§7.4`; the bundle bytes resolve by branch (a) in `S13`'s tree; the commit object stays reachable because `parent(S13) = B`.** | `ord(seal)=4 < ord(S10)=8` (L199 as amended), so `S10` may name it — the *same* forward-only rule the spec already applies to `S7` (L108–109, L192, L220–222, L315–318). Reachability from `S13` makes the object GC-safe and durable. |
| Does the new object give `S7`'s SHA a **second** homeless identity, or does the new object **add** one of the same class? | **It ADDS a second homeless identity of the same class.** It does **not** cure `S7`'s. | `S7`'s SHA is unresolvable by `P11`'s two arms (L288) and by `§7.4`'s two branches (L352–358) — FR1 `B5`. The seal's SHA is exactly the same kind of reference. Both are retired by **one** shared amendment. This is an argument for fixing `B5` in the same revision, not for avoiding the seal: after the amendment the graph has **zero** homeless identities instead of one. |

**Ordinal argument in one line:** `ord(S2)=2 < ord(S7)=3 < ord(seal)=4 < ord(S8)=5`; the seal occupies
the rank vacated by the mandatory `B1`/`B2` repair (Fact 4), so the rank count is unchanged at 10.

**Consequence I must flag (`R10` / `OD-9`).** `§7.4` (L352–358) requires every digest recorded in
`S8`…`S12` to resolve to a retained home by branch (a) or (b). `S9`'s identity digests the bundle's
files, so **the bundle bytes must be retained**, and branch (b) is unavailable (the bundle did not exist
at `S7`). Branch (a) therefore forces the bundle into `S13`'s tree. This **is** `R10`'s "measured
bundle's durable home, pending `OD-9`" (L746): the graph change names the mechanism (content-addressed
seal + package retention) but the owner decision `OD-9` (whether an in-repo package home is acceptable,
given repository-size and `R6`'s ignored `models/`/`output/` — L745) is **not** taken by this lane. See
§9 below.

---

## 5. E3 — New complete topological order (spec `§4.5` presentation style)

```
N8  (gate: eligibility, no writes)                                          ord —
N0  S0                                                                      ord 0
N1  S5 (owner-authored, referenced)  ·  S4                                  ord 0, 1
N2  S1  ·  S3  ·  S6 (OD-1(b) path only)                                    ord 1, 1, 1
      S2   (rendered from S1 only; consumes the output-root value in S3)    ord 2
N3  S7  = commit(S1, S2, S3, S4), parent S0                                 ord 3
N4a (build/sign from scratch copies only)                                   ord —
N4b S9  = commit over the built bundle, parent S7                           ord 4
N5  S8   (verifier extraction, re-read from S9's tree, never from a CLI)    ord 5
N6a S11                                                                     ord 6
N6b S12                                                                     ord 7
N6c S10   (LAST among results; self-excluding; names S7's and S9's SHAs)    ord 8
N7  S13 = pure-addition descendant of S7; parent(S13) = S9                  ord 9
```

Internal `I-1` consistency, edge by edge (consumer → consumed, `ord(consumed) < ord(consumer)`):

- `S2→S1` (1<2), `S2→S3` (1<2) — the FR1 `B1` repair.
- `S3→S5` (0<1), `S6→S5` (0<1) — the FR1 `B2` repair.
- `S7→S0` (0<3), `S7→S1/S3/S4` (1<3), `S7→S2` (2<3).
- `S9→S7` (3<4), `S9→S2` (2<4).
- `S8→S9` (4<5).
- `S11→{S1,S3,S4,S5,S6}` (≤1<6), `S11→{S7,S9}` (≤4<6), `S11→S8` (5<6).
- `S12→{S1,S2,S5,S6}` (≤2<7), `S12→S8` (5<7), `S12→S11` (6<7).
- `S10→{S0,S7,S9}` (≤4<8), `S10→S8` (5<8), `S10→{S11,S12}` (≤7<8); `S10` excludes itself (L190) and
  `S13` (L218).
- `S13→{S1,S2,S3,S4,S7,S9}` (≤4<9), `S13→{S8,S11,S12}` (≤7<9), `S13→S10` (8<9).

**Zero same-ordinal edges. Zero backward edges. 10 ranked-ordinal groups.**

**Non-edges that a reader must be told are non-edges** (they share a rank and are provably independent):
`S0⊥S5` (the pre-existing head does not reference the ruling; the ruling does not reference the head;
`I-5`'s "strictly prior to `S0`" is Git ancestry, not a digest edge — L257); `S1⊥S3`; `S1⊥S4`;
`S1⊥S6`; `S3⊥S4`; `S3⊥S6`; `S4⊥S6`.

---

## 6. E4 — Delta on the `§3.4` counts (L138–148), with §15 accounting

| Quantity | Spec | After V2 | Δ | §15 treatment |
|---|---|---|---|---|
| Nodes (L140) | 14 | **14** | 0 | No node added → §15's rule (L760–761) not triggered. |
| Nodes always present (L141) | 13 | **13** | 0 | — |
| Stages (L142) | 9 | **9** | 0 | Seal ordered by sub-stage, not stage (V3's 10th stage rejected). |
| Sub-stages (L143) | 3 | **5** | **+2** | `N4a`, `N4b` added. Not governed by §15. |
| Predicates (L144) | 19 | **19** | 0 | `P9` **rewritten in place**, not added. |
| Distinct failure codes (L145) | 31 | **32** | **+1** | **Genuine net addition** — see below. |
| Ranked ordinals (L146) | 10 | **10** | 0 | Rank 3 vacated by the mandatory `B1`/`B2` repair (Fact 4); the seal occupies rank 4; `S8` then takes 5. |
| Indexed invariants (L147) | 11 | **11** | 0 | `I-1`'s ordinal table and `I-3`'s topology clause amended in place; the binding property is carried by `P9`. |
| Verification checks (L148) | 23 | **24** | **+1** | `V-24` added; `V-4`/`V-5`/`V-7` domains amended (not added). |

**The single added failure code — `BUILD_OUTPUT_SEAL_NOT_FROZEN` — 31 → 32.**

Under §15 (L760–761) I must "name what it replaces." It replaces **nothing**: it is a genuine net
addition. *Why it is unavoidable:* `§11.1` (L583) states "one per semantically distinct fail-closed
condition." At `N4b` the condition is "the build-boundary content-addressed seal `S9` was not created, or
a digest re-read from its tree disagrees." The nearest existing code, `PREBUILD_ANCHOR_NOT_FROZEN`
(L601), is defined **explicitly and only** as "`S7` was not created, or an anchored digest read from
`S7` disagrees." Folding the seal into it would put two concepts under one code — precisely the
`N-12` class the spec claims to have resolved by its "one identity concept, one code" discipline
(L598, L739). The 0-code alternative (broaden `PREBUILD_ANCHOR_NOT_FROZEN`) is recorded as a
**rejection-with-trigger**: adopt it only if the owner is willing to re-open `N-12`'s closure.

**No predicate is added.** `P9` is rewritten (count 19 unchanged) because the two clauses — "the subject
is the sealed build output" and "`S8`/`S9` are verifier-derived from one read of it" — share one failure
condition and one code (L605), so splitting them would add a predicate for no additional decision.
Recorded as a **rejection-with-trigger**: split into `P9a`/`P9b` only if the owner wants the two
conditions separately reportable (then predicates 19→20, §15 not triggered).

**No invariant is added.** The "measurement subject frozen before measurement" property is expressible
inside `I-1`'s ordering plus rewritten `P9`. Adding `I-12` would add a name without adding a decision.
Recorded as a **rejection-with-trigger**.

---

## 7. E5 — YAGNI attack on the recommendation

**Candidate refutation under test:** generalise `S7`'s role from "the pre-build anchor" to "the anchor is
whatever must be byte-reproducible at the sign boundary **and** whatever must survive to be measured" —
i.e. replace the single-anchor model with a **two-commit chain** — and show this needs **no new node**
while satisfying `I-1`.

**Verdict: the refutation is REFUTED as stated, and SAVED only by identity-folding — which is exactly
V2.**

1. Taken as *new objects*, the two-commit chain needs **two** declared artifacts where there was one:
   `S7` and the seal. The exact invariants that force the seal to be declared are:
   - **`I-1` (L199–209)** — the seal is a digest **subject** of `S8` and of `S10`, so it must carry an
     ordinal; ordinals in this spec are assigned per artifact in `§4.3` (L199–201). An ordinaled digest
     subject with no `§3.1` row is not representable.
   - **`I-10` (L262)** — "No unbound normative field… A declared-but-unconsumed field is
     indistinguishable from an absent one and is a defect." An undeclared seal whose SHA `S10` records
     is a normative identity with no declaration.
   - **`V-7` (L696)** — every node needs one creating stage, one owner, ≥1 named consumer; the seal has
     all three, so no row can be omitted without the check losing an operand.
   Therefore, as a *new* object, the chain forces a node. **A new node is forced.**
2. The refutation *survives* in exactly one form: **identify the later commit with an existing node.**
   Only `S9` can lawfully bear that identification, because `S9`'s declared semantic is already "the
   signed-byte identity of the bundle" (L99) and it is already the sole node whose subject is the build
   output. Folding is V2. So:

> **The two-commit chain needs no new node if and only if the post-build commit *is* `S9`.
> Un-folded, `I-1` + `§4.3` + `I-10` force a node; folded, the change is the recommended V2.**

3. **Is a new node necessary at all?** No — but a **new object** is (Fact 1). The recommendation is a new
   *object* absorbed by an existing *node*. That is the minimum.
4. **Is even the new object necessary?** Yes, and the YAGNI attack fails here as well: the two cheaper
   escapes — a producer-authored digest artifact (barred by `§7.1` L313–314 and principle A) and a
   verifier-created `N5` snapshot (created after the swap window, so R2 fails) — were tested in
   §3.4 and §1 and both fail. **No predicate, path rule, or ordering device can substitute for a
   content-addressed object fixed at the build boundary**, because the property required is *identity of
   bytes at a time*, and this graph's only mechanism for that is a Git object (`S7`'s own design, L97,
   L313–318).

---

## 8. E6 — The `S8`/`S9` semantic question and the required `P9` text

**Does the variant change `S8`'s definition?** `S8`'s *content* is unchanged; only its **subject** changes
from "the bundle at the path derived from `S3`'s recorded output root" to "the bundle re-read from
`S9`'s commit tree." Its one-line definition becomes:

```
| `S8` | `SIGNED_ENTITLEMENT_EXTRACTION` | verifier-derived post-build bytes
(`codesign -d --entitlements :-`, **stdout only**), extracted from the bundle re-read from
`S9`'s commit tree and verified byte-identical to the bytes at the measurement path | `N5` |
**verifier** | digest recorded in `S10` | `P8` (B1), `P9`, `P16`, `S11`, `S12` |
```

**Does the variant change `S9`'s definition?** **Yes** — this is the whole change:

```
| `S9` | `SIGNED_BUILD_OUTPUT_SEAL` | the content-addressed seal over the signed application
bundle `N4a` produced: commit `B` with `parent(B) = S7`, whose tree is `S7`'s tree plus
**exactly** the paths the build created under the declared output root, and nothing else. `S9`'s
identity is `B`'s commit SHA. The bundle's per-file digest set is **derived by the verifier at
`N5` from `B`'s tree** and is not a separate artifact | `N4b` | producer (the seal is `N4`'s
terminal act, exactly as `S7` is `N3`'s) | commit SHA recorded in `S10`; bundle paths retained by
`§7.4` branch (a) in `S13`'s tree; `B` resolved by `P11`'s commit-object arm | `P9` (as the sole
measurement subject), `S10`, `S11`, `S12`, `S13`, `P11` |
```

**Must `P9` be rewritten, split, or merely re-pointed?**

- **Not merely re-pointed.** Re-pointing leaves three live defects: (i) the `S9` self-reference
  ("equals the verifier's own read of that same bundle", L286); (ii) the producer-authored `S3`-derived
  path channel that `P9`'s own last sentence forbids while using it (L286; FR3 L43–45); (iii) no
  byte-equality re-read, so `§7.2`'s swap window stays open (L332–333).
- **Not split.** The two conditions share one failure code (L605) and one decision.
- **Rewritten in place.** Count stays 19.

**Exact required `P9` text (normative text the spec revision would need — I am not writing the spec):**

```
P9 — Verifier-derived post-build measurement, bound to the sealed build output.
  `S9` is created at `N4b` as commit `B` (`parent(B) = S7`) over the signed bundle `N4a` produced.
  `B`'s commit SHA is `S9`'s identity and is the ONE lawful measurement subject. At `N5` the verifier
  (i) re-reads every path of `B`'s tree from the object database (`git cat-file -p B:<path>`),
  (ii) requires each re-read blob to be byte-identical to the bytes at the corresponding measurement
  path, and (iii) produces `S8` and re-derives `S9`'s per-file digest set from THAT SAME object read.
  `S8` and `S9` are therefore measured from one artifact: the bundle `N4a` produced and `N4b` sealed.
  The measurement subject is never selected by a caller-supplied CLI argument and never derived from a
  producer-authored path; a producer-authored boolean, path, or inventory is never sufficient. A bundle
  whose bytes differ from `B`'s tree fails closed with `SIGNED_BYTES_NOT_VERIFIER_DERIVED`.
```

Supporting literal amendments the rewrite requires (each a one-line edit, not a new object):

```
§7.1 (L310–318) — additional bullet: `S9` is the build-boundary analogue of `S7`: one commit, one
parent (`S7`), adding exactly the build output and nothing else; its SHA is recorded forward only, in
`S10`; no path inside `B`'s tree records `B`'s SHA. `S9` is NOT a member of the `I-2` anchor set.

§7.4 (L343) — topology clause: `S13` is a pure-addition descendant of `S7` with
`parent(S13) = S9` and `parent(S9) = S7`; the mechanical check remains
`git diff --diff-filter=MDRT --name-only S7 S13` empty.

§7.4 (L352–358) — third branch: **(c)** the identity is the commit-object identity of a declared node
(`S7`, `S9`), whose object is re-read from the object database at the evaluation instant and is
reachable from a durable ref (`S7` from the package ancestry, `S9` from `parent(S13)`).

P11 (L288) — third arm: **(c)** a commit-object identity of a declared node, resolved by
`git cat-file -e <sha>` against the object database and reachability from a durable ref. Without
arm (c) `S10`'s naming of `S7` and `S9` is `EVIDENCE_REFERENCE_UNRESOLVED` (L616) — this is the
pre-existing FR1 `B5` defect, not a consequence of this change.

§11.1 (L583–617) — new row: `BUILD_OUTPUT_SEAL_NOT_FROZEN` | the build-boundary seal `S9` was not
created, or a digest re-read from `B`'s tree disagrees | `N4b`.

§9.7 (L500–501) — qualify: "Only `P9`, bound to `S9`'s commit tree, plus `P11` with its commit-object
arm, make `S8`/`S9` trustworthy" — the unconditional form is an overclaim while `B5` is open.

§12.2 item 3 (L651) — amend: the verifier is invoked with the seal `S9` (or with nothing, deriving it
from the generation identity), never with a caller-supplied bundle or inventory; the "deliberately
mismatched bundle" fixture becomes constructible, because an independent expected identity (`B`'s tree)
now exists.

§13 — new check `V-24`: for the fixture package, re-read `B`'s tree, require byte-equality to the
measurement path, and require `S8` to be the extraction of that re-read | zero violations.
```

---

## 9. E7 — MINIMUM CHANGE and its exact cost

| Cost line | Amount |
|---|---|
| Nodes added | **0** |
| Ordinals added (net) | **0** (+1 for the seal; −1 vacated by the mandatory `B1`/`B2` repair; net 0) |
| Predicates added | **0** (`P9` rewritten in place) |
| Failure codes added | **+1** (`BUILD_OUTPUT_SEAL_NOT_FROZEN`, 31 → 32; genuine net addition, justified in §6) |
| Stages added | **0** (sub-stage device, `§4.2` L184–190) |
| Sub-stages added | **+2** (`N4a`, `N4b`; 3 → 5) |
| Indexed invariants added | **0** (`I-1` table and `I-3` topology amended in place) |
| Verification checks added | **+1** (`V-24`; `V-4`/`V-5`/`V-7` domains amended) |
| Mandatory shared amendments | `P11` arm (c), `§7.4` branch (c) — required by the pre-existing FR1 `B5`, and they retire **two** homeless identities with **one** amendment |
| Pre-existing repairs this order presupposes | FR1 `B1` (`S2→S1`, `S2→S3`) and `B2` (`S6→S5`) — required for *any* `I-1`-consistent order, not caused by this change |
| Tier | **Tier-1** — the build-terminal seal step, the verifier's object re-read, and the removal of any CLI-supplied measurement subject are code (`§12.2` L640–661; item 3 L651 is amended, not newly added) |

**Why this is minimal — what a larger variant would add that is not needed:**

- **V1 (+1 node)** adds `S9b` whose entire content is the seal's own tree; `S9` then survives only as a
  digest set derivable from that tree — an `I-10`-shaped redundant indirection (L262).
- **V3 (+1 stage)** buys only stage-count bookkeeping and breaks a count the spec defends twice
  (L168–169, L74) with zero additional guarantee.
- **V2′ (rank-avoidance)** buys one integer by severing the seal from the anchor and introducing a third
  same-ordinal non-edge pair in the exact class that already produced `B1`/`B2`.
- **V4 (no object)** fails `I-4`, `I-6`, `P11` and `§7.4` and buys nothing.
- **A larger architectural variant** — an external content-addressed store for the bundle, i.e. changing
  `§7.4`'s closed branch set rather than supplying a home — is out of this lane's scope and is a
  **different architecture**, not a smaller one; it would require re-opening `I-3`'s additive-package
  rule and the `R10`/`OD-9` owner decision.

---

## 10. MINIMUM CHANGE STATEMENT

**The minimum change is to redefine the existing node `S9` — not to add one — as
`SIGNED_BUILD_OUTPUT_SEAL`: a content-addressed commit `B` with `parent(B) = S7`, created by the build's
terminal act at a new sub-stage `N4b`, whose tree is the signed bundle `N4a` produced. `S8` then becomes
the verifier's extraction from `B`'s tree after a byte-equality re-read, and `P9` is rewritten in place to
name `S9` as the sole measurement subject, to require the object-database re-read, and to delete the
producer-authored `S3`-path channel. Cost: 0 nodes, 0 net ranked ordinals, 0 predicates, 0 stages,
+2 sub-stages, 1 new failure code, 1 new verification check, and one shared `P11`/`§7.4` commit-object
amendment that also retires `S7`'s pre-existing homeless identity (FR1 `B5`). Benefit: `P9` finally
proves `S8` and `S9` were measured from the one artifact `N4` produced — the accepted `ARCHITECTURAL_DEFECT`
`P-MB-14`/`U-12` closes structurally rather than by disclosure, the `N4→N5` swap window becomes
detectable, `R10`'s durable home gains a named mechanism inside the existing two-branch retention rule,
and `§9.7`'s currently unconditional trust claim becomes true. The change is Tier-1 because a seal must be
computed and re-read by code; it therefore belongs to the existing `§12.2` prerequisite phase that already
blocks Generation B (L640–661), and it adds no new gate.**

---

## 11. Residuals, unresolved blockers, and what I did not observe

- **`OD-9` / `R10` is not decided here.** `§7.4` (L352–358) forces the bundle into `S13`'s tree, so the
  recommended change presumes an in-repo package home for build output. Whether that is acceptable given
  repository size and `R6`'s ignored `models/`/`output/` (L745) is the owner's `OD-9` question.
  **`NOT_OBSERVED`: no owner decision on `OD-9` exists in the bytes I inspected.** This is a
  dependency the coordinator must route to the owner; my lane does not take it.
- **FR1 `B5` must be fixed in the same revision**, or the recommended variant's `S10`→`S9` reference is
  un-resolvable. I did not choose the arm text as normative beyond the draft in §8 — that is a graph-lane
  decision, not a minimality decision. **`NOT_OBSERVED`: no existing `P11` arm or `§7.4` branch covers
  commit-object references (verified by reading L288 and L352–358 in full).**
- **FR1 `B1`/`B2` are presupposed.** The order in §5 is `I-1`-consistent only if `S1`/`S2`/`S3` are
  re-ranked and `S6` is separated from `S5`. I did not evaluate whether the owner prefers a different
  minimal separation; any valid separation yields the same 10-rank total.
- **The build actor is ambiguous in the spec.** `§3.1` L99 says `S9` is the identity "of the bundle the
  verifier **built**", while `§4.1` L162 assigns the build to `N4` and `§3.1` L97 makes the analogous
  anchor `S7` a **producer** artifact. The recommended `S9` is declared producer-owned, mirroring `S7`;
  if the build is in fact verifier-executed, `S9`'s owner cell should say verifier and nothing else in the
  variant changes. **`NOT_OBSERVED`: the spec does not state the build actor's identity in one place.**
- **No runtime observation of any kind was made.** No build, sign, `codesign`, `swift build`, probe,
  network, provider call, or model download was performed. Every claim about `N4`'s output is a
  structural claim about the specification, not a measurement.
- **`ESCALATION_REQUIRED`: no.** The reasoning required was architecture synthesis at the assigned level.

---

## 12. Memo metadata

- **Candidate files changed: `NONE`.**
- **Files written by this lane: exactly one** — this memo.
- **Isolation:** all work performed with `workdir` = the absolute lane worktree; the canonical worktree
  was only listed (read-only) for `.stage-b-build/` presence.
- **Verdict: `LANE_E_COMPLETE`.**
- **CONTENT_COMMIT (the commit that introduced this memo):** `a7afd7e5f0903134cc2dcda398263874e3d449c7`
- **MEMO_COMMIT (final lane HEAD after this metadata amendment):** reported in the compact handoff
  envelope. A commit cannot contain its own SHA (the spec's own no-fixed-point rule, L220–222,
  L315–316), so the metadata-amendment commit SHA is reported in the handoff rather than embedded here.
