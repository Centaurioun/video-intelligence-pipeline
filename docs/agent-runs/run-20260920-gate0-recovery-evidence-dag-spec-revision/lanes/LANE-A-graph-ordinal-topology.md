# LANE-A — graph / ordinal / topology / commits

Run `run-20260920-gate0-recovery-evidence-dag-spec-revision`, lane `LANE-A-graph-ordinal-topology`.
Scope: `P-MB-1`, `P-MB-2`, `P-MB-3`, `P-MB-4`, `P-MB-5` and `FR1` blockers `B1`–`B5`.
Write mode `REVIEW_ONLY`: exactly one file written (this memo). No spec/audit/contract/plan/code/test/schema/
`COORDINATOR_STATE.md`/`main` modification; no `git add`/`commit`/`push`/`reset`/`clean`/`checkout`; no build,
sign, codesign mutation, swift build, live probe, network, provider, model download, or dependency install;
no nested delegation.

**PASS/FAIL in this memo is an arithmetic property of the declared model at the cited lines. It is not a
runtime result, and this lane claims no runtime `PASS` for Gate 0, Stage B, the specification, or any
generation.**

## 0. Preflight

| Item | Required | Observed | Verdict |
|---|---|---|---|
| `git rev-parse HEAD` | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` | `edfbd67dac384d417c460a1dc53fd714dc9c9b5f` | MATCH |
| Branch | `controller/gate0/portfolio-v1` | `controller/gate0/portfolio-v1` | MATCH |
| Canonical `main` (local == `origin/main`) | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` | MATCH, untouched |
| Spec blob (`git hash-object`) | `33278b3b60f2a918cf8143a41503a16d08d0e675` | `33278b3b60f2a918cf8143a41503a16d08d0e675` | MATCH |
| Spec sha256 | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` | same | MATCH |
| Spec lines | 774 | 774 (`wc -l`) | MATCH |
| Pre-existing untracked | preserved, never added/deleted | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` | OK |

**Model / reasoning actually run.** Extract from this session's own descriptor record
(`~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/d1799b54-78d5-46d2-8ca8-333c500bf37d/session.v3.jsonl.zstd`):
`{"type":"subagent/descriptor","data":{"provider":"spawn","label":"Lane A graph topology","agentProvider":"deepseek-official","agentModel":"deepseek-flash","agentReasoningEffort":"high"}}`.
Intended == effective (`deepseek-official` / `deepseek-flash` / `high`). No `MODEL_VERIFICATION_BLOCKED`.

### 0.1 Sources and aliases (all read at this HEAD)

| Alias | Path | Identity |
|---|---|---|
| `SPEC` | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` | 774 L, blob `33278b3…`, sha256 `ffdfd85…` |
| `ARCH` | `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md` | 645 L, A′ authority (§2.4, §3, §4, §5, §6, §7, §8, §9) |
| `FR1` | `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-review/lanes/FR1-graph-ordinal-chronology.md` | 348 L, primary source |
| `CLOSEOUT` | `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-final-review-closeout.md` | 137 L, `P-MB-1`…`P-MB-5` |
| `LANE-F` | `docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-F-local-defect-interaction.md` | 458 L |

### 0.2 Concurrent worktree mutation of the subject (not performed by this lane)

The **tracked** spec blob at `HEAD` is unchanged (`33278b3…`, 774 L) and is the subject this memo reviews.
During this lane the **working-tree** file was rewritten by another writer in the shared workspace; this lane
did not touch it and must not.

| Observation | Value |
|---|---|
| Subject at `HEAD` (reviewed here) | blob `33278b3b60f2a918cf8143a41503a16d08d0e675`, 774 L, sha256 `ffdfd85…` |
| Working-tree file at end of this lane | blob `3b591855b77bffd184f6f0cf8e19050bdaeacc92`, **1019 L**, sha256 `462faafc…` |
| `git status --porcelain` | ` M docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (892 insertions / 647 deletions) |
| Spot check | the current file contains no `Ranked ordinals` and no `Nodes always present` line |

**Consequence.** Every `SPEC` line citation in this memo is against the **`HEAD` blob** and stays resolvable
as `git show HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`; it may not match
the concurrent working-tree draft. This memo does **not** review that draft and makes no claim about it.
`LANE-F`'s classification notes were likewise re-derived against the frozen blob. The parent must reconcile
this memo against whichever spec revision it elects as the subject.

**Adjudication of `LANE-F` against the selected architecture.** `LANE-F` classified `P-MB-1`/`P-MB-3` as
`CHANGED_BY_NEW_ARCHITECTURE` under its class `AC-1`, which posits a **new** node `S14` (`LANE-F` L154, L156,
L206–L224). The selected architecture is `AC-2+AC-3`-shaped: **0 new nodes**, `S9` redefined in place
(`ARCH` L371–L374, L487). `LANE-F`'s `AC-1` reasoning therefore does not bind here; its `AC-3` findings do
(LANE-F L277–L310), and this lane re-derives them independently below.

## 1. Edge table (`P-MB-1`, `P-MB-2`, `P-MB-3`, `P-MB-4`)

**Rank assignment under verification (A′):** `S0`=0, `S5`=0; `S1`=1, `S3`=1, `S4`=1, `S6`=1; `S2`=2; `S7`=3;
`S9`=4; `S8`=5; `S11`=6; `S12`=7; `S10`=8; `S13`=9 (`ARCH` L401–L402).

**Required invariant.** `CONSUMER_RANK > CONSUMED_RANK` (`SPEC` L200–L201, L206–L209 as corrected by `ARCH`).

**`EDGE_TYPE` semantics (closed vocabulary, used strictly).** `RENDERS_FROM` = consumer's bytes are the
renderer's output over consumed's bytes. `RECORDS_VALUE` = consumer embeds a value (not a digest/identity)
recorded in consumed. `RECORDS_IDENTITY` = consumer embeds consumed's identity token. `RECORDS_DIGEST` =
consumer records a digest of consumed's bytes. `NAMES_COMMIT` = consumer names consumed's commit SHA.
`PARENT_OF` = consumer is a Git commit object whose parent is consumed. `CONTAINS_BYTES` = consumed's paths
are present byte-identical in consumer's tree. `DERIVES_FROM` = consumer's bytes are computed from consumed's
bytes. `REFERENCES_EXTERNAL` = consumer resolves consumed through the external owner-ruling tuple
`(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, policy_decision_id)` (`SPEC` L432).

The verdict is folded into `CONSUMER_RANK` (e.g. `3 (PASS)`) so the column contract is exactly the five
required columns. All rows were re-verified mechanically (script over the 5-tuple set): **43 rows, 0 FAIL,
0 duplicate rows.** Sorted by consumed rank, then consumer rank.

| CONSUMER | CONSUMED | EDGE_TYPE | CONSUMER_RANK | CONSUMED_RANK |
|---|---|---|---|---|
| `S7` | `S0` | `PARENT_OF` | 3 (PASS; `SPEC` L97, L161, L310) | 0 |
| `S10` | `S0` | `NAMES_COMMIT` | 8 (PASS; `SPEC` L193) | 0 |
| `S3` | `S5` | `REFERENCES_EXTERNAL` | 1 (PASS; `SPEC` L280 P3, L93, L432) | 0 |
| `S6` | `S5` | `RECORDS_IDENTITY` | 1 (PASS; `SPEC` L96, L409, L456–457) | 0 |
| `S11` | `S5` | `REFERENCES_EXTERNAL` | 6 (PASS; `SPEC` L95, L101) | 0 |
| `S12` | `S5` | `REFERENCES_EXTERNAL` | 7 (PASS; `SPEC` L95) | 0 |
| `S10` | `S5` | `RECORDS_IDENTITY` | 8 (PASS; `SPEC` L100, L282 P5) | 0 |
| `S2` | `S1` | `RENDERS_FROM` | 2 (PASS; `SPEC` L160, L91) | 1 |
| `S7` | `S1` | `CONTAINS_BYTES` | 3 (PASS; `SPEC` L161, L254 I-2, L310) | 1 |
| `S11` | `S1` | `RECORDS_DIGEST` | 6 (PASS; `SPEC` L296 P19) | 1 |
| `S12` | `S1` | `DERIVES_FROM` | 7 (PASS; `SPEC` L189, L371) | 1 |
| `S2` | `S3` | `RECORDS_VALUE` | 2 (PASS; `SPEC` L93, L194–195) | 1 |
| `S7` | `S3` | `CONTAINS_BYTES` | 3 (PASS; `SPEC` L161, L310) | 1 |
| `S11` | `S3` | `RECORDS_DIGEST` | 6 (PASS; `SPEC` L296 P19) | 1 |
| `S7` | `S4` | `CONTAINS_BYTES` | 3 (PASS; `SPEC` L161, L310) | 1 |
| `S11` | `S4` | `RECORDS_DIGEST` | 6 (PASS; `SPEC` L296 P19) | 1 |
| `S11` | `S6` | `RECORDS_IDENTITY` | 6 (PASS; `SPEC` L96 P10 consumer — **row must be declared**, finding F-2) | 1 |
| `S12` | `S6` | `DERIVES_FROM` | 7 (PASS; `SPEC` L287 P10, L102) | 1 |
| `S7` | `S2` | `CONTAINS_BYTES` | 3 (PASS; `SPEC` L161, L310) | 2 |
| `S9` | `S2` | `DERIVES_FROM` | 4 (PASS; `ARCH` L423 `S9→S2` 2<4; `ARCH` L358) | 2 |
| `S8` | `S2` | `DERIVES_FROM` | 5 (PASS; `SPEC` L370, `ARCH` L357) | 2 |
| `S11` | `S2` | `RECORDS_DIGEST` | 6 (PASS; `SPEC` L296 P19) | 2 |
| `S12` | `S2` | `DERIVES_FROM` | 7 (PASS; `SPEC` L189, L371) | 2 |
| `S9` | `S7` | `PARENT_OF` | 4 (PASS; `ARCH` L287 step 3, L363) | 3 |
| `S9` | `S7` | `CONTAINS_BYTES` | 4 (PASS; `ARCH` L431, L363; per-hop rule F-4) | 3 |
| `S11` | `S7` | `RECORDS_DIGEST` | 6 (PASS; `SPEC` L188) | 3 |
| `S10` | `S7` | `NAMES_COMMIT` | 8 (PASS; `SPEC` L192, L315–318) | 3 |
| `S13` | `S7` | `CONTAINS_BYTES` | 9 (PASS; `SPEC` L255 I-3, L344–346) | 3 |
| `S8` | `S9` | `DERIVES_FROM` | 5 (PASS; `ARCH` L357, L423 `S8→S9` 4<5) | 4 |
| `S11` | `S9` | `RECORDS_DIGEST` | 6 (PASS; `SPEC` L99, L188) | 4 |
| `S12` | `S9` | `RECORDS_DIGEST` | 7 (PASS; `SPEC` L99) | 4 |
| `S10` | `S9` | `NAMES_COMMIT` | 8 (PASS; `ARCH` L363) | 4 |
| `S13` | `S9` | `PARENT_OF` | 9 (PASS; `ARCH` L363, L454) | 4 |
| `S13` | `S9` | `CONTAINS_BYTES` | 9 (PASS; `ARCH` L363; per-hop rule F-4) | 4 |
| `S11` | `S8` | `RECORDS_DIGEST` | 6 (PASS; `SPEC` L98, L188) | 5 |
| `S12` | `S8` | `RECORDS_DIGEST` | 7 (PASS; `SPEC` L98, L189) | 5 |
| `S10` | `S8` | `RECORDS_DIGEST` | 8 (PASS; `SPEC` L98, L190) | 5 |
| `S12` | `S11` | `DERIVES_FROM` | 7 (PASS; `SPEC` L101, L189) | 6 |
| `S10` | `S11` | `RECORDS_DIGEST` | 8 (PASS; `SPEC` L101, L190) | 6 |
| `S13` | `S11` | `CONTAINS_BYTES` | 9 (PASS; `SPEC` L352–358 §7.4(a); **needs F-8 declaration**) | 6 |
| `S10` | `S12` | `RECORDS_DIGEST` | 8 (PASS; `SPEC` L102, L190) | 7 |
| `S13` | `S12` | `CONTAINS_BYTES` | 9 (PASS; `SPEC` L352–358 §7.4(a); **needs F-8 declaration**) | 7 |
| `S13` | `S10` | `CONTAINS_BYTES` | 9 (PASS; `SPEC` L100 "Consumed by `S13`") | 8 |

Edge-type census: `RECORDS_DIGEST` 12, `CONTAINS_BYTES` 10, `DERIVES_FROM` 7, `PARENT_OF` 3,
`NAMES_COMMIT` 3, `REFERENCES_EXTERNAL` 3, `RECORDS_IDENTITY` 3, `RENDERS_FROM` 1, `RECORDS_VALUE` 1.

**`P-MB-1` verdict:** repaired. `S2 ⇐ S1` and `S2 ⇐ S3` now join ranks 1→2 (`SPEC` L160, L195 named both
edges at one rank in the old table `SPEC` L199). **`P-MB-2` verdict:** repaired. `S6 ⇐ S5` joins 0→1
(`SPEC` L199 old: both 1). **`P-MB-3` verdict:** `V-4`'s domain is now closed for these rows because this
table gives every dependency an ordinal; `SPEC`'s own `V-4` (L693) must be restated to read from this table
rather than from `§3.1`'s `Consumed by` cells, which name predicates and boundaries (FR1 §2: 28 of 41
entries have no ordinal). **`P-MB-4` verdict:** §3.

### 1.1 Forbidden candidate edges (must be excluded by normative content rules, not by rank)

These are the same five columns; each **FAILS** the invariant and is therefore not a dependency. They are
listed because each one is reachable from the current text or from `ARCH`.

| CONSUMER | CONSUMED | EDGE_TYPE | CONSUMER_RANK | CONSUMED_RANK |
|---|---|---|---|---|
| `S3` | `S1` | `RECORDS_VALUE` | 1 (FAIL; `SPEC` L537 "and its source" — hazard F-1) | 1 |
| `S1` | `S3` | `RECORDS_VALUE` | 1 (FAIL; reverse hazard F-1) | 1 |
| `S3` | `S6` | `RECORDS_IDENTITY` | 1 (FAIL; hazard F-2) | 1 |
| `S4` | `S9` | `RECORDS_DIGEST` | 1 (FAIL; hazard F-3, `ARCH` L461–464) | 4 |
| `S10` | `S13` | `NAMES_COMMIT` | 8 (FAIL; excluded `SPEC` L190, L218) | 9 |
| `S11` | `S10` | `RECORDS_DIGEST` | 6 (FAIL; excluded `SPEC` L188) | 8 |
| `S12` | `S10` | `RECORDS_DIGEST` | 7 (FAIL; excluded `SPEC` L189) | 8 |
| `S7` | `S9` | `PARENT_OF` | 3 (FAIL; reverse of the seal edge `ARCH` L287) | 4 |
| `S9` | `S8` | `DERIVES_FROM` | 4 (FAIL; reverse of `ARCH` L423 `S8→S9`) | 5 |
| `S2` | `S7` | `CONTAINS_BYTES` | 2 (FAIL; reverse of containment) | 3 |
| `B_{tree}`-internal | same | any | — (FAIL; no self-edge, `ord` strict `SPEC` L217) | — |

## 2. Declared non-edge table

Seven pairs share a rank (rank 0: `C(2,2)`=1; rank 1: `C(4,2)`=6; every other rank is a singleton). Each is
a **declared non-edge**: neither direction is representable (`SPEC` L206–L209).

| CONSUMER | CONSUMED | RANK | INDEPENDENCE_BASIS |
|---|---|---|---|
| `S0` | `S5` | 0 | `S5`'s commit is a **strict Git ancestor** of `S0`, i.e. an ancestry relation, not a digest relation (`SPEC` L257 I-5, L429; `ARCH` L180 "`I-5`'s 'strictly prior to `S0`' is Git ancestry, not a digest edge"). Neither artifact names the other; `S0`'s bytes are a pre-existing commit (`SPEC` L90). |
| `S1` | `S3` | 1 | Both are independent records of one **pre-existing** run input. `S1` records the renderer's resolved read roots (`SPEC` L535); `S3` records `argv`, the effective output root plus a **closed-vocabulary source token**, `execution_mode`, generation identity, `applicable_spec`/`applicable_plan` blob ids, and the echoed ruling tuple (`SPEC` L93). Equality of the output root is a **check** (`OUTPUT_ROOT_AMBIGUOUS`, `SPEC` L537, L600), never a derivation. Valid **only if** F-1's content rules are normative. |
| `S1` | `S4` | 1 | Disjoint value domains: `S1` = resolved filesystem read roots (`SPEC` L535); `S4` = repository tool/source blob and version identity plus derived opaque signing values (`SPEC` L94, L569–L571). No shared field is copied in either direction; the sign boundary consumes both independently (`SPEC` L94, L160). |
| `S1` | `S6` | 1 | `S6` is owner-authored **before the generation** (`SPEC` L96) and its only declared consumer is `P10` (`SPEC` L96, L287); `S1` is created at `N2` (`SPEC` L160). No field of either enters the other. |
| `S3` | `S4` | 1 | Disjoint **reference sets**: `S3`'s `applicable_spec`/`applicable_plan` blob ids and run configuration (`SPEC` L93, L412) vs `S4`'s tool/source blobs and version identity (`SPEC` L94). Each resolves independently under §6's per-class rule. |
| `S3` | `S6` | 1 | `S3`'s echo is bounded to the **original** ruling `S5` by `P3` (`SPEC` L280); `S6`'s own `policy_decision_id` appears only in the `P10` delta carried by `S12` (`SPEC` L287, L102). `S3` MUST NOT reference `S6` (F-2). |
| `S4` | `S6` | 1 | `S4` is a producer tool/source record frozen at `N1` (`SPEC` L94, L159); `S6` is an owner-authored pre-generation artifact (`SPEC` L96). No cross-reference exists in either direction in the text. |

### 2.1 The `S1` / `S3` question, answered directly

- **Does `S3` (`RUN_CONFIG`) depend on `S1` (the frozen render-input snapshot)?** **It must not.** The only
  textual route is `SPEC` L537: "`S3` records the effective root **and its source**". If that source is
  `S1.roots.output`, then `S3 ⇐ S1` is a rank-1→rank-1 edge and `I-1` is falsified again in a new place.
  FR1 §9 comment 4 raised exactly this and left it open (FR1 L309–L311).
- **Does `S1` depend on `S3`?** **It must not.** `S1`'s read-write group is `roots.output`, "the renderer's
  own fallback" (`SPEC` L537). The renderer's effective read set is a function of the run configuration; if
  `S1` is captured *from* `S3`'s recorded root, the backward same-rank edge exists.
- **Does `S2` consume anything from `S3`?** **Yes, and it must keep doing so.** `SPEC` L93 and L194–L195
  declare `RECORDS_VALUE` (the output-root value). This is a genuine edge and is now **legal** (1 < 2).
  Deleting it would re-open the ambiguity `OUTPUT_ROOT_AMBIGUOUS` exists to close and would leave `S2`'s
  write root unbound to the frozen record.
- **Tightest defensible model (recommended).** The effective output root is a **pre-existing input**
  established before either artifact is written; `S1` and `S3` **independently** record it, and
  `OUTPUT_ROOT_AMBIGUOUS` compares them. `S2` renders from `S1`'s bytes and consumes `S3`'s value.
- **`S3` may contain exactly:** `argv`; the effective output root; a source token drawn from the closed set
  `{argv, env, renderer_fallback}`; `execution_mode`; generation identity; `applicable_spec` and
  `applicable_plan` blob ids; and the echoed owner-ruling tuple for **`S5` only**.
- **`S3` may not contain:** any digest, byte copy, path, fingerprint, or canonicalized transcription of `S1`
  or of any `S1` field; any reference to `S6`; any post-build value; and any producer-authored branch
  election (it **echoes** what `P1` resolved, `SPEC` L280, L437–L439).

## 3. Notation law (`P-MB-4`)

`SPEC` defines `X → Y` as "`X`'s bytes depend on `Y`'s identity or bytes" with `ord(Y) < ord(X)`
(L200–L201), then uses the same glyph for creation order at L182, L224, L237, L338, L692 — the reverse
direction — and for non-ordinal mappings at L12, L75, L448–L449, L492–L493, L700 ("Predicate→code"). Three
senses, one glyph. Verified count at this HEAD: 17 lines contain `→` (`grep -n '→' SPEC`).

**Legend.**

| Symbol | Name | Reading | Operand order | Invariant | Forbidden use |
|---|---|---|---|---|---|
| `⇐` | dependency | `A ⇐ B`: "`A` depends on `B`" | consumer ⇐ consumed | `ord(B) < ord(A)` MUST hold | MUST NOT assert creation order |
| `≺` | execution order | `A ≺ B`: "`A` is created before `B`" | earlier ≺ later | stage, sub-stage, or rank position of `A` precedes `B`; **no** dependency asserted | MUST NOT assert a dependency |
| `→` | **banned** | — | — | — | MUST NOT appear in any normative statement or table |

**Normative paragraph (ready to merge).**

> **N-1 — Notation law.** Normative statements in this specification use exactly two relation symbols.
> `A ⇐ B` asserts a **dependency**: `A`'s bytes depend on `B`'s identity or bytes, and `ord(B) < ord(A)`
> MUST hold. `A ≺ B` asserts **creation order only**: `A` is created at an earlier stage, sub-stage, or rank
> position than `B`; it asserts no dependency and imposes no ordinal inequality. The glyph `→` MUST NOT
> appear in any normative statement, table, caption, or check definition. Where historical text is quoted
> and contains `→`, the quotation is non-normative and MUST be marked as such. A normative use of `→`, or a
> use of `⇐` where creation order is meant, or of `≺` where a dependency is meant, is a defect of the
> `P-MB-4` class.

**Rewrites this law forces in the next revision.** `SPEC` L182 `N0 → … → N7` ⇒ `N0 ≺ … ≺ N7`;
L224 `S11 → S12 → S10` ⇒ `S11 ≺ S12 ≺ S10` and the dependency direction is `S10 ⇐ S12 ⇐ S11`;
L237 `S1 → S2 → S3` ⇒ `{S1, S3} ≺ S2`, with `S2 ⇐ S1` and `S2 ⇐ S3` (L237 is false three ways under the
old text: reversed orientation, `ord 2,2,2`, and `S1 → S2` reverses the real edge);
L338 `(S8, S9) → S11 → S12 → S10 → S13` ⇒ `{S8, S9} ≺ S11 ≺ S12 ≺ S10 ≺ S13`; L692 `V-3` inherits the
rewrite; `ARCH` L363's `S7 → S9 → S13` ⇒ `S7 ≺ S9 ≺ S13` with `parent(S9)=S7`, `parent(S13)=S9`.

## 4. Two-layer `S9` identity

**Layer 1 — repository-object identity.** `S9` is commit `B`, created at `N4b` with `parent(B) = S7`, whose
tree is `S7`'s tree plus exactly the projection paths (`ARCH` L283–L292, L431). Its graph identity is `B`'s
**commit SHA**. It resolves only through the object database (§6). It is a *commit object* identity: `SPEC`
L97 already concedes of `S7` that "**its own commit SHA is its identity, assigned by the container**". A Git
commit object carries tree, parents, author/committer identity, timestamps, and message, so `B`'s SHA is
**not** a function of the projection bytes alone (F-6). The pure content-addressed term is `B^{tree}` plus
the member blob ids.

**Layer 2 — code-signing structural identity (CDHash class).** `CDHash = sha256(CodeDirectory)`
(`ARCH` L195, L306, measured `7620baf7…aef358b8bc`), together with `codeLimit` = 259,392, `page_size` =
16,384, the 16 code-slot digests, the 7 special-slot digests, and the digests of the two elided blobs
(`ARCH` L216–L219, L302–L314, L358). It resolves **only** by recomputation from retained projection bytes —
no Git, no `codesign` re-execution, no certificate (`ARCH` L360).

**Invariance scope, stated exactly.** The CodeDirectory has no time field, so the CDHash is invariant to the
CMS `signingTime` authenticated attribute — the term that makes whole-bundle byte reproducibility
unsatisfiable (`ARCH` L191–L196). It is **not** invariant to the executable bytes, `Info.plist`,
`CodeResources`, the entitlements, the signing identity, the certificate chain, or the designated
requirement: the CodeDirectory hashes those (special slots −1/−2/−3/−5/−7, `ARCH` L217–L218), and the
Requirements blob reportedly embeds the leaf common name (`ARCH` L209, L313). "Re-sign-invariant" MUST be
read as "invariant to `signingTime` given a fixed signing identity and designated requirement" and never as
identity-preserving across a change of signing identity. `FR1`'s `P-MB-4`-adjacent caution about the
unconditional trust form (`SPEC` L497–L502, `ARCH` L458–L460) applies here too.

**Non-conflation rules (normative, ready to merge).**

> **N-2 — `S9` identity, two layers.** `S9` has exactly two identity layers and neither substitutes for the
> other.
> **(L1) Repository-object identity.** `S9` is commit `B` (`parent(B) = S7`). `B`'s commit SHA is the
> identity by which `S9` is named in the evidence graph, in `S10`, and in reference and retention
> resolution. It resolves only through the object database, and it MUST NOT be described as a content hash
> of the app bundle or as a function of the projection bytes alone. When byte-content identity of the
> projection is asserted, it is asserted over `B^{tree}` and the member blob ids, which MUST be recorded
> alongside `B`.
> **(L2) Code-signing structural identity.** The re-sign-invariant structural identity is the CDHash class:
> `sha256(CodeDirectory)` with `codeLimit`, `page_size`, the 16 code-slot digests, the 7 special-slot
> digests, and the two elided-blob digests. It resolves only by recomputation from retained projection
> bytes, and its invariance is limited to `signingTime`.
> **(L3) Non-conflation.** A statement of the form "`S9`'s identity is …" MUST name its layer. `B`'s SHA
> MUST NOT be relied upon as a property of the signed code's structure; the CDHash class MUST NOT be used as
> a package reference, retention key, ancestry edge, or path reference. `P9` MUST assert both layers over
> one object read.

## 5. Sub-order inside `N2`

**Decision: `N2` requires a declared intra-stage order but does NOT require sub-stages. The recommended
sub-stage count remains 5 (`N4a`, `N4b`, `N6a`, `N6b`, `N6c`).**

Why an order statement is required at all: `N2` writes `S1` (rank 1) and `S3` (rank 1) and then `S2`
(rank 2), with real edges `S2 ⇐ S1` (`SPEC` L160) and `S2 ⇐ S3` (`SPEC` L195). `I-6` (L258) forbids
dependence on "a later stage **or sub-stage**" and therefore does not reach intra-stage order — FR1 §3's
final paragraph. `SPEC` L75's `C-2` row shows the identical shape was given three sub-stages at `N6`, so the
asymmetry is a defect, not a design choice.

Why sub-stages are not the right fix here: the ranks already encode the order, and rank order is checkable
without a new identifier.

> **`I-6` (revised, ready to merge).** *No artifact's bytes may depend on a value created at a later stage,
> at a later sub-stage, or at a later **rank position within the same stage or sub-stage**, where position
> is the ascending rank of §4.3. Artifacts created within one stage or sub-stage at the same rank are
> created independently and MUST NOT share any dependency relation in either direction. A violation fails
> closed at the creating stage.*

**Application to `N2`.** `{S1, S3} ≺ S2`; `S1` and `S3` are same-rank and independent (§2). `S6` is **not**
created at `N2`: it is owner-authored before the generation and *referenced* at `N1` (`SPEC` L96, L159) —
`ARCH` L408's `N2` row placement of `S6` is an error (F-10). `N2` is the only stage whose created artifacts
span two ranks.

**Rejected alternative.** Adding `N2a`/`N2b` would raise §3.4's sub-stage count from 5 to 7 (`ARCH` L381),
add a row to §4.2, and add no check that the revised `I-6` does not already provide. Not recommended.

## 6. Commit-object reference classes (`P-MB-5` / FR1 `B5`)

`SPEC`'s mechanical checks are path-shaped: `P11` has two arms (a path in `S13`'s tree, or an external
`S5`/`S6` artifact, L288, L347–L351) and §7.4 has "exactly two branches" resolved by
`git ls-files --error-unmatch <path>` / `git hash-object` (L352–L358). `S7`'s identity is a **commit object**
(L108, L192, L317), so neither mechanism can resolve it, and `ARCH` L394–L397 adds a **second** identity of
the same class (`B`).

**Measured at this HEAD** (read-only):

| Command | Observed | Consequence |
|---|---|---|
| `git cat-file -t HEAD` | `commit` | A commit SHA resolves as an object, not a file. |
| `git ls-files --error-unmatch HEAD` | exit 1; `error: pathspec 'HEAD' did not match any file(s) known to git` | `SPEC` L355's stated check **fails** on a commit SHA, producing `EVIDENCE_REFERENCE_UNRESOLVED` (L616) for the specification's own lawful naming. |
| `git rev-parse HEAD^{tree}` | `17ada9da7bc5c435817c9d15cd653d6cda9efbad` | The pure content term exists and is distinct from the commit SHA. |
| `git merge-base --is-ancestor HEAD HEAD` | exit 0 | Reachability is separately checkable. |

| CLASS | REFERENT | INSTANCE IN THIS SPEC | RESOLUTION MECHANISM | MECHANICAL CHECK | CHECK THAT MUST NOT BE USED |
|---|---|---|---|---|---|
| `PATH_REFERENCE` | a path in a tree | §9.1 authority path `docs/gates/gate0/rulings/<RULING_ID>.md` (L382); §7.4 branch (a) (L354) | against a **named commit's tree** | `git cat-file -e <commit>:<path>`; `git ls-tree <commit> -- <path>` non-empty; staged-package arm: `git ls-files --error-unmatch <path>` (index-scoped, L355) | `git cat-file -t <path>` on a commit id |
| `FILE_BLOB_REFERENCE` | a blob object id | `applicable_spec`, `applicable_plan` (L412) | object database, path-independent | `git cat-file -t <id>` == `blob` **and** object reachable from a durable ref | `git ls-files --error-unmatch <blob>`; `git hash-object` |
| `COMMIT_OBJECT_REFERENCE` | a commit object id | `S7`'s SHA (`A`), L108/L192/L317; `S9`'s SHA (`B`), `ARCH` L363 | object database + reachability | `git cat-file -t <id>` == `commit`; `git cat-file -p <id>` succeeds; `git merge-base --is-ancestor <id> <durable-ref>` exit 0 | `git ls-files --error-unmatch <id>`; `git hash-object <id>` |
| `EXTERNAL_OWNER_RULING_REFERENCE` | the composite tuple | L432 `(authority_ref, repository_path, blob_id, commit_id, strict_ancestry, policy_decision_id)` | path arm + blob arm + commit arm + strict ancestry + JSON field equality | `git rev-parse <commit_id>:<repository_path>` == `blob_id`; `git cat-file -t <commit_id>` == `commit`; `git merge-base --is-ancestor <commit_id> <S0>` true **and** `<commit_id> != <S0>`; the canonical-JSON block's `policy_decision_id` (L382–L385) equals the recorded value | collapsing it into a single path reference |

> **N-3 — Reference-class rule (`P11` / §7.4).** Every declared reference MUST carry its class from the
> closed set `{PATH_REFERENCE, FILE_BLOB_REFERENCE, COMMIT_OBJECT_REFERENCE, EXTERNAL_OWNER_RULING_REFERENCE}`,
> and the mechanical check is selected by the **declared class**, never by the string's shape. No reference
> whose referent is a Git object may be resolved through the index or the working tree: `git ls-files` and
> `git hash-object` operate on the index/worktree and MUST NOT be applied to a blob or commit object id. A
> commit-object reference resolves iff `git cat-file -t <id>` returns `commit` and the object is reachable
> from a durable ref; a blob reference resolves iff `git cat-file -t <id>` returns `blob` and the object is
> reachable from a durable ref. `P11` gains arm **(c)** and §7.4 gains branch **(c)**: *a reference to a Git
> object id resolves through the object database with reachability from a durable ref; for a commit object
> created by this generation, reachability MUST be established through `S13`'s ancestry.* `S10`'s naming of
> `S7`'s SHA and of `S9`'s SHA resolves by this arm and by no other.

This is the amendment `ARCH` L394–L397 declares mandatory; until it is normative, `P-MB-5` is **not**
closed, and it now has two instances (`S7`, `S9`).

## 7. Counts

| Quantity | Count | How counted |
|---|---|---|
| Nodes | **14** (`S0`…`S13`) | `SPEC` L90–L103, 14 rows, contiguous, no repeat (re-confirmed by row scan). |
| Nodes always present | **12** | 14 − `{S5, S6}`. `S6` conditional (`SPEC` L96, L112). **`S5` is nullable**: `P2` L279 ("Absent … ruling ⇒ `resolved_branch := OD1_RETAIN` ⇒ B1 mandatory"), §9.4 L446–L450, and the failure code `OWNER_RULING_ABSENT` L587 all describe a completion path with **no `S5` artifact**. `SPEC` L141's "13 (S6 conditional)" is therefore false (F-7). Conditional set = 2. |
| Stages | **9** (`N0`…`N8`) | `SPEC` L158–L166, 9 rows (row scan). |
| Sub-stages | **5** (`N4a`, `N4b`, `N6a`, `N6b`, `N6c`) | `ARCH` L381 adds `N4a`/`N4b`; `SPEC` L188–L190 keep `N6a`–`N6c`. §5 recommends **no** `N2` sub-stages. |
| Edges | **43** | §1 table. Census by consumed rank: 2+5+4+3+2+2+5+5+6+3+3+2+1 = 43; script re-verified 43 unique rows, 0 FAIL. |
| Declared non-edges | **7** | Same-rank pairs. Rank 0 = `{S0,S5}` ⇒ 1; rank 1 = `{S1,S3,S4,S6}` ⇒ 6; ranks 2–9 are singletons ⇒ 0. |
| Cross-rank no-dependency pairs | **41** | `C(14,2)` = 91 unordered pairs; 91 − 43 edges − 7 same-rank non-edges = 41. |
| Rank groups | **10** (`0`…`9`) | Distinct values of the A′ assignment (`ARCH` L401–L402). |

**Rank assignment is verified, not accepted.** Longest dependency chain:
`S5 ≺ S3 ≺ S2 ≺ S7 ≺ S9 ≺ S8 ≺ S11 ≺ S12 ≺ S10 ≺ S13` — ten nodes, each consecutive pair an edge in §1
(`S3⇐S5`, `S2⇐S3`, `S7⇐S2`, `S9⇐S7`, `S8⇐S9`, `S11⇐S8`, `S12⇐S11`, `S10⇐S12`, `S13⇐S10`). A chain of ten
comparable nodes requires at least ten distinct ranks by `I-1`; the A′ assignment uses exactly ten.
Therefore **the rank-group count of 10 is minimal and the A′ assignment is I-1-consistent.**
Group membership is not unique: `S0`<3, `S1`<2, `S4`<3, `S6`<7 with `S6`>0 admit alternatives, and A′'s
placement of `{S1,S3,S4,S6}` at rank 1 and `S0` with `S5` at rank 0 is one valid choice. **No rank
assignment must change**; what must change is §3.1 cell *content* (F-1, F-2, F-3, F-9, F-11).

## 8. Findings

Classification: `BLOCKING` = the revision cannot be internally consistent without the correction;
`PRECISION` = the text as written is over- or under-specified in a way a mechanical check or a reader would
mis-execute.

| ID | Class | Finding | Exact evidence | Required correction |
|---|---|---|---|---|
| **F-1** | BLOCKING | `S3 ⊥ S1` is not closed by the rank table. `S3`'s "source" (`SPEC` L537) is untyped against `S1`'s `roots.output`; either direction is a rank-1→rank-1 edge. | `SPEC` L93, L537, L600; FR1 L309–L311 | Add §2.1's content rules to §3.1's `S3` row and to §10.2: `S3` carries a **closed-vocabulary** source token `{argv, env, renderer_fallback}`; `S3` MUST NOT contain any digest/copy/path/fingerprint of `S1` or of any `S1` field; `S1` MUST NOT contain any execution-control field. |
| **F-2** | BLOCKING | `S3 ⊥ S6` is not closed. If `S3` echoes the `OD-1(b)` delta's `policy_decision_id`, the edge is rank-1→rank-1. Also, `S11 ⇐ S6` is real but undeclared. | `SPEC` L280 `P3`, L409, L456–457, L96, L287, L102 | `P3`: `S3`'s echo is bounded to the **original** ruling `S5`; `S3` MUST NOT reference `S6`. Declare `S11 ⇐ S6` (`RECORDS_IDENTITY`) in §3.1's `S6` cell and in §4.2's `N6a` list. |
| **F-3** | BLOCKING | `ARCH`'s §10.4 amendment puts the **post-build** elided-blob digests into `S4` (rank 1), which is frozen at `N1`. That yields the backward edge `S4 ⇐ S9` (1 must exceed 4) and contradicts `SPEC` L66 and `I-6`. Additionally the CMS blob digest is **not** re-sign-invariant, so it is not a "certificate-subject digest" of the kind `P18` needs. | `ARCH` L284–L285, L461–L464, L358; `SPEC` L66, L94, L159, L258, L295 `P18`, L569–L571 | The two elided-blob digests are members of **`S9`'s seal** (rank 4). `S4` retains only values derivable **pre-build and independently of the produced bundle** (bundle identifier; team identifier; the designated-requirement *form* only if derivable from the signing configuration; a certificate-subject digest taken from the **certificate**, not from the produced CMS blob). `P18` is a **symmetric drift comparison** between `S4` and the seal and creates no dependency in either direction. |
| **F-4** | BLOCKING | `I-3`'s single-diff additive check is insufficient for a two-hop chain, and §7.4's stated topology is now false. | `SPEC` L255 `I-3`, L343, L165, L244; `ARCH` L363, L454; LANE-F L277–L284 | Rewrite the topology to `parent(S9)=S7`, `parent(S13)=S9`; replace the single check with **per-hop** checks `git diff --diff-filter=MDRT --name-only S7 S9` **and** `… S9 S13` both empty, plus byte-identity of every `S7` path in `S9`'s tree and every `S9` path in `S13`'s tree. Keep the `S7`..`S13` diff only as an additional, not sufficient, check. |
| **F-5** | BLOCKING | `P-MB-5` is unresolved and now has two instances: `S7`'s commit SHA and `S9`'s commit SHA. `P11`'s arms and §7.4's branches have no commit-object arm, and `S7`'s own cell omits `S10`. | `SPEC` L97, L108–L109, L190, L192, L288, L315–L318, L347–L358; measured `git ls-files` failure in §6; `ARCH` L394–L397 | Adopt N-3: `P11` arm (c) + §7.4 branch (c) + reference-class tagging. Add `S10` to `S7`'s `Consumed by` cell and to the `N6c` list; add `S10` to `S9`'s cell. |
| **F-6** | PRECISION | `B`'s commit SHA is called the identity of a "content-addressed" object (`ARCH` L253, L292). A commit object's SHA covers tree, parents, author/committer, timestamps, and message, so it is **not** a pure content digest. | `SPEC` L97 ("assigned by the container"); `ARCH` L253, L292, L306 | Adopt N-2: name `B^{tree}` + member blob ids whenever byte-content identity is asserted; never claim `B`'s SHA is a function of the projection bytes. |
| **F-7** | BLOCKING | "Nodes always present = 13 (`S6` conditional)" is false: `S5` is nullable. | `SPEC` L112–L114, L141; `P2` L279; §9.4 L446–L450; code L587 | §3.4: **always-present 12; conditional `{S5, S6}` (2)**. §3.1's note must name both conditions and state that conditionality changes no ordinal (L202 already says this for `S6`). |
| **F-8** | BLOCKING | Package membership of the result artifacts is undeclared. §7.4 branch (b) cannot retain `S10`/`S11`/`S12` because they did not exist at `S7`; branch (a) needs them present in `S13`'s tree, which no sentence states. | `SPEC` L352–L358, L100, L190 | Declare normatively that `S10`, `S11`, `S12`, `S8`, `S9` are committed into `S13`'s tree (branch (a)); this is what backs rows `S13⇐S11`, `S13⇐S12`, `S13⇐S10`. |
| **F-9** | PRECISION | `S9`'s `Consumed by` cell cites `P12`, which consumes no field of `S9` under either definition. | `SPEC` L99 vs L289 | Replace `P12` in `S9`'s cell with the real consumer (`P9` for both identity layers, `P18` for the derived signing values), or amend `P12`'s text; `I-10`/`V-10` closure requires one of the two. |
| **F-10** | PRECISION | `ARCH` L408 places `S6` under `N2`, contradicting `SPEC` L96 ("before the generation") and L159 (referenced at `N1`). | `ARCH` L408; `SPEC` L96, L159 | Keep `S6` on the `N1` **reference** row; only `S5` and `S6` are owner-authored pre-generation. Rank unaffected. |
| **F-11** | PRECISION | `ARCH` L423 declares the edge `S9 → S2`, but no `§3.1` cell, `§4.2` list, or clause of the amended `S9` definition hosts it. | `ARCH` L423 vs `SPEC` L99, L190 | State that the seal's `Entitlements` member is byte-identical to `S2` and add the cell; otherwise the edge is unbacked and the reference-closure checks record a gap. |
| **F-12** | PRECISION | `RESULT_MANIFEST_NOT_FINAL` fires when `S10` "includes itself or `S13`'s SHA" (`SPEC` L613), but `S13` does not exist at `N6c`; the clause is unfalsifiable, and `I-1` already forbids the edge (L218). | `SPEC` L613, L218; FR1 L303–L304 | Delete the `S13`-SHA clause and rely on `I-1`, or replace it with "`S10` MUST NOT name any object created at rank ≥ 8". |
| **F-13** | PRECISION | §4.2's "may digest" lists read as exclusive and omit relations required elsewhere (`S5`, `S6` in `S12`; `S0`, `S7`, `S9` in `S10`). | `SPEC` L188–L190 vs L95, L101, L287, L192, `ARCH` L363; FR1 L298–L302 | Widen the lists or state explicitly that they are non-exhaustive and that the operative constraint is the ordinal invariant. |
| **F-14** | PRECISION | §2.2's `C-1` row still says "`N8`'s three artifacts are ordered by three explicit sub-stages" while `N8` writes nothing. | `SPEC` L74 vs L164, L166, L178–L179 | Replace `N8` with `N6` in L74 (also flagged by FR1 L272 and `CLOSEOUT` L88). |
| **F-15** | BLOCKING | `N2`'s intra-stage order is unmodeled: `I-6`'s "later stage or sub-stage" does not reach same-stage order, so `{S1,S3} ≺ S2` is not fail-closed. | `SPEC` L160, L195, L258; FR1 L121–L125 | Adopt the revised `I-6` in §5. |

**Internal consistency of the target model — conclusion.** The target model is **not internally impossible**:
the rank assignment is consistent and minimal (§7), all 43 declared dependencies verify, and all 7
same-rank pairs are declarable independent. It is **under-specified in seven blocking places** (F-1, F-2,
F-3, F-4, F-5, F-8, F-15) and imprecise in six (F-6, F-9, F-10, F-11, F-12, F-14). None of these requires a
rank change.

### 8.1 Ready-to-merge normative fragments (consolidated)

> **§3.4 counts (replace).** Nodes 14; nodes always present **12** (conditional: `S5`, `S6`); stages 9;
> sub-stages 5 (`N4a`, `N4b`, `N6a`, `N6b`, `N6c`); predicates 19; failure codes 32; rank groups 10;
> invariants 11; verification checks 24.
>
> **§4.3 (replace the ordinal sentence).** Assign every artifact a rank: `{S0, S5}`=0; `{S1, S3, S4, S6}`=1;
> `{S2}`=2; `{S7}`=3; `{S9}`=4; `{S8}`=5; `{S11}`=6; `{S12}`=7; `{S10}`=8; `{S13}`=9. For every dependency
> `C ⇐ D`, `rank(D) < rank(C)` MUST hold. Ten ranks is the minimum: the chain
> `S5 ≺ S3 ≺ S2 ≺ S7 ≺ S9 ≺ S8 ≺ S11 ≺ S12 ≺ S10 ≺ S13` has ten comparable nodes. Artifacts at equal rank
> are created independently and MUST NOT share a dependency relation in either direction. `S5`'s and `S6`'s
> conditionality changes no rank.
>
> **§4.5 topological order (replace).** `N8` (gate, no writes); `N0` `S0`; `N1` `S5`, `S6` (owner-authored,
> **referenced**), `S4`; `N2` `{S1, S3}` (rank 1, either order) `≺ S2` (rank 2); `N3` `S7` =
> `commit(S1, S2, S3, S4)` with `parent(S7) = S0`; `N4a` build/sign into the verifier-constructed `O_EXCL`
> destination; `N4b` `S9` = SEAL, `parent(S9) = S7`; `N5` `S8`; `N6a` `S11`; `N6b` `S12`; `N6c` `S10`;
> `N7` `S13` with `parent(S13) = S9`. All transitions additive.
>
> **§7.4 (replace the topology and additive clauses).** `parent(S9) = S7` and `parent(S13) = S9`. The
> mechanical check is **per hop**: `git diff --diff-filter=MDRT --name-only S7 S9` and
> `git diff --diff-filter=MDRT --name-only S9 S13` are both empty, and every path of `S7`'s tree is present
> and byte-identical in `S9`'s tree and every path of `S9`'s tree is present and byte-identical in `S13`'s
> tree. `git diff --diff-filter=MDRT --name-only S7 S13` empty is an **additional** necessary check and is
> **not** sufficient. `S8`…`S12` are committed into `S13`'s tree (branch (a)). Retention resolves by three
> branches: (a) a path in `S13`'s tree; (b) a tracked path that already existed at `S7`; **(c) a Git object
> id resolved per N-3**.
>
> **`P9` (replace in place; no new predicate).** *`S9` is created at `N4b` as commit `B`
> (`parent(B) = S7`) over the signed bundle `N4a` produced. `B`'s commit SHA is `S9`'s repository-object
> identity and the **one** lawful measurement subject; the CDHash class recomputed from `B`'s retained
> members is `S9`'s structural identity. At `N5` the verifier (i) re-reads every path of `B`'s tree from the
> object database, (ii) requires each re-read blob to be byte-identical to the bytes at the corresponding
> measurement path, and (iii) produces `S8` from the retained sealed `Entitlements` member of that same read
> and re-derives the CDHash class from it. The measurement subject is never selected by a caller-supplied
> CLI argument and never derived from a producer-authored path. A bundle whose bytes differ from `B`'s tree
> fails closed with `SIGNED_BYTES_NOT_VERIFIER_DERIVED`.*
>
> **`I-3` (replace).** `S13`'s tree is `S9`'s tree plus additions, and `S9`'s tree is `S7`'s tree plus
> additions; no path of `S7`'s or `S9`'s tree is modified, deleted, renamed, or type-changed at any hop.
>
> **`V-4` (replace).** For every row of §3.1's dependency table, require `rank(CONSUMER) > rank(CONSUMED)`
> with the ranks of §4.3. The domain is the artifact-dependency table, not the `Consumed by` prose cells,
> which may name predicates and governed boundaries. Expected: zero violations over 43 declared
> dependencies and zero backward edges.

## 9. `NOT_OBSERVED` and attestation

**`NOT_OBSERVED`.**
1. No runtime seal, build, sign, `codesign`, or bundle measurement was performed. `CDHash`, `codeLimit`,
   `page_size`, and the slot values are taken from `ARCH` L195–L219 and were **not** independently
   recomputed.
2. Whether `B` (the seal commit) is byte-creatable as specified — in particular whether the executable code
   region and the retained members can be committed without altering the signed bundle — is `NOT_OBSERVED`;
   it is a Tier-1 implementation question (`ARCH` L475–L479).
3. The tree-size and privacy consequences of committing 259,392 executable bytes plus members are
   `NOT_OBSERVED` here; that is `LANE-E`/`LANE-C`/`FR4` scope. `ARCH` L297–L298's measured byte counts were
   not re-measured.
4. `git diff --diff-filter=MDRT` behaviour on a two-hop chain was **proved logically** from the filter's
   defined semantics; it was not empirically exercised (that would require creating the seal commit, which
   this lane is forbidden to do).
5. I did not read `FR2`, `FR3`, or `FR4`, nor the 227-row `LANE-F-findings-matrix.md`; `P-MB-6`…`P-MB-18`
   are out of this lane's scope.
6. `docs/gates/gate0/COORDINATOR_STATE.md` was not read (out of scope, and byte-unchanged by this lane).
7. I did not verify `ARCH`'s `LANE-A`…`LANE-F` memos directly; `ARCH`'s own statements are cited as the
   authority's assertions, and every one of them that this lane relies on is re-derived from `SPEC`/`FR1`
   or re-measured where §6 records a command.
8. The concurrent working-tree spec draft recorded in §0.2 (blob `3b591855…`, 1019 L) is **unchanged by and
   unread by this lane beyond the two spot-check greps in §0.2**; no claim in this memo applies to it.

**Attestation.** I verified `git rev-parse HEAD` first and recorded it (§0). I wrote exactly one file,
`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/lanes/LANE-A-graph-ordinal-topology.md`;
I ran no git write command and no build/sign/probe/network/provider/download/install command; I spawned no
subagent. The only commands I executed were read-only file reads and read-only `git` queries
(`rev-parse`, `cat-file`, `ls-files`, `merge-base --is-ancestor`, `hash-object` on a path, `diff` not run);
the `python3` invocation in §1/§7 was an in-memory arithmetic check over the literal row set and wrote no
file. No personal value — certificate common name, email address, personal name, or team identifier string —
appears in this memo, and I did not transcribe any from `ARCH`. Repository evidence was preferred to every
prior claim, including the prompt's target model: the prompt's `{S0,S5}=0; {S1,S3,S4,S6}=1; …` assignment
was re-verified arithmetically and by a minimality proof rather than accepted; its implied "always-present"
figure was contradicted by `SPEC` L279/L446–L450 and corrected to 12; and its `S7 → S9 → S13` phrasing is
rewritten under the notation law of §3. No runtime `PASS` is claimed anywhere.

**Verdict:** `LANE_A_COMPLETE`
