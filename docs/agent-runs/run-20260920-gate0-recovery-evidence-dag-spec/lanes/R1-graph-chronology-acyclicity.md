# R1 — graph / chronology / acyclicity review

Lane R1. Scope: graph, chronology, acyclicity only. Read-only; no writes outside this memo.

## 0. Preflight

| Item | Measured value |
|---|---|
| Repo root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| Branch / HEAD SHA | `controller/gate0/portfolio-v1` (not switched) · `46c382acebd5f2101f9c246fb0cdc1cdee18c426` |
| `origin/controller/gate0/portfolio-v1` | `46c382acebd5f2101f9c246fb0cdc1cdee18c426` (equal to HEAD) |
| Spec `git hash-object` / `shasum -a 256` | `1ac1cf5e3f6562c025f35d71713389154d96678d` · `58aedf2ba93af096d485c9f72592692d3a1756e13d015e618f462b4d4edda38a` |
| Spec line count | 663 |
| Spec base SHA declared in §0 preamble | `46c382a…` — matches HEAD |

`git status --porcelain` (report only; unchanged by this lane):

```
?? .agents/
?? .stage-b-build/
?? docs/gate0/runs/
?? docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
?? macos/stage_b/.build/
```

All five untracked entries are pre-existing and expected. The frozen spec is untracked, so the spec hashes
above are working-tree hashes, recorded as measured at the start boundary.

## 1. Counts

| Quantity | Spec's declared value | My measured value | Verdict |
|---|---|---|---|
| Nodes (`S0`…`S13`) | 14 (§3.4; §3.1 note) | 14 rows in §3.1 (L88–L101) | MATCH |
| Nodes always present | 13 (§3.1 L104) | 13 (14 − `S6`, the only "present only on `OD-1(b)`" node, L94/L103) | MATCH |
| Stages (`N0`…`N8`) | 9 (§3.4; §4.1 L157) | 9 rows in §4.1 (L147–L155) | MATCH |
| Sub-stages | 3 (§3.4, named `N6a`,`N6b`,`N6c`) | 3 rows in §4.2 (L177–L179) | MATCH |
| Predicates (`P1`…`P13`) | 13 (§3.4) | 13 rows in §6 (L251–L263) | MATCH |
| Distinct failure codes | 26 (§3.4) | 26 data rows in §11.1 (L493–L518) | MATCH (but §11.1's own heading says 18 — B4) |
| Ranked ordinals | 10 groups (`0`…`9`) (§3.4) | `S0`=0; `S5,S6`=1; `S1,S2,S3`=2; `S4`=3; `S7`=4; `S8,S9`=5; `S11`=6; `S12`=7; `S10`=8; `S13`=9 = 10 groups | MATCH |

Sub-stage mapping is internally inconsistent across sections (Blocker B3): node table §3.1 L98–L100 uses
`N7a/N7b/N7c`; §2.2 L73 uses `N7a/N7b/N7c`; §3.4 L134 and §4.2 L177–L179 and §4.5 L218–L220 use
`N6a/N6b/N6c`. §2.2 L73 additionally mislocates the result artifacts in `N8`.

## 2. Digest-edge graph

Derived from the artifact definitions, `Digest / identity home` cells, `Consumed by` cells, §4.2, §7.1–§7.4,
`I-2`/`I-3` and `P6`/`P7`/`P11` — not from §4.4's prose. `X → Y` = "`X`'s bytes depend on `Y`'s identity or
bytes"; ordinals per §4.3; stage rank per §4.5. `→` edges, each with its ord pair:

**Failing (ord does not strictly decrease; 3 inverting, 1 same-ordinal — `I-1` is `ord(Y) < ord(X)`):**
`S2`→`S4` (`3<2`, from L92 "Consumed by `S2`"); `S3`→`S2` (`2<2`, L91 "output root **and its source**");
`S2`→`S3` (`2<2`, L91 "`S3` … Consumed by `S2` (output root)"); `S2`→`S1` (`2<2`, L89/L90 "the renderer
(the only render input), `S2`").

**Explicitly forbidden and correctly excluded by §4.2/§4.4:** `S10`→`S13` (`9<8`); `S11`→`S10`, `S12`→`S10`
(`8<6`, `8<7`).

**Passing:** `S1`→`S5` (`1<2`, branch echo) · `S1`→external raw-discovery digest (`0/1<2`, §10.2 diagnostic
field) · `S2`→`S5`, `S3`→`S5` (`1<2`, `P3`) · `S7`→`S0` (`0<4`, parent, L150/L276) · `S7`→`S1`,`S2`,`S3`
(`2<4`) and `S7`→`S4` (`3<4`) (anchor membership, `I-2`/`P6`) · `S8`,`S9`→signed bundle (external) ·
`S10`→`S1`…`S4` (`2,3<8`, self-digest homes L89–L92) · `S10`→`S8`,`S9` (`5<8`) · `S10`→`S11` (`6<8`) ·
`S10`→`S12` (`7<8`) · `S10`→`S7`'s SHA (`4<8`, §4.2 L181/§4.4 L203 — but see B2) · `S11`→`S1`…`S4`
(`2/3<6`), `S11`→`S7` (`4<6`), `S11`→`S8`,`S9` (`5<6`) · `S12`→`S1`,`S2` (`2<7`), `S12`→`S8` (`5<7`),
`S12`→`S11` (`6<7`), `S12`→`S6` (`1<7`, `P10` L260) · `S13`→`S7` (`4<9`, parent L307), `S13`→all `S7` paths
(`2/3/4<9`, `I-3`), `S13`→`S8`…`S12` (`5…8<9`).

No cycle exists: the only back-pointing edges are into `S2` (ord 2), which has no outgoing path back to a
higher ordinal. The graph is a DAG, but `I-1`'s strict-decrease law is **false as written**, so it is not
the enforcement mechanism §4.3 claims.

## 3. Acyclicity verdict

`FAIL` (on `I-1` as stated), exact violating edges:

- **`S2` → `S4`**: `ord(S4)=3 < ord(S2)=2` is false. §3.1 L92 declares `S4` "Consumed by `S2`, the sign
  boundary, `S11`" while §4.3 fixes `S4`=3 and `S1`,`S2`,`S3`=2.
- **`S2` → `S1`** (L89/L90: `S1` consumed by `S2`) and **`S2` → `S3`** (L91: `S3` consumed by `S2`) and
  **`S3` → `S2`** (L91: output root "and its source"): all same-ordinal (2→2), so each violates the strict
  `<` of `I-1`. The table is internally bidirectional here (`S2` consumed by `S3` "output root" and `S3`
  consumed by `S2`), which cannot be a digest graph at all.

No actual cycle was found, so the acyclicity *property* survives; `I-1`'s enforceability and §4.3's
consequence sentence ("the digest graph is a DAG **by construction**, not by assertion", L191–L193) do
not. §4.4 remains a valid ruling-out of reverse `S10` edges (see §6 item 1) but it is not a proof that
*all* edges obey `I-1`; it covers only the 6 `S10`/`S13` relations listed above.

## 4. Chronology / executability verdict

`FAIL` (one backward edge), otherwise executable. Walk of `N0 → … → N7` with every input's existence check:

| Rank | Assertions | Inputs needed | Exist at that point? |
|---|---|---|---|
| N8 (gate) | §4.5 L211 runs the gate first; §4.1 L170–L171 says "before entry … and re-asserted before `N7`" | §12.2 mechanisms | Yes — two orderings stated, see §6.6 |
| N0 | record `S0` | none | Yes (pre-existing) |
| N1 | reference `S5`/`S6`; freeze `S4` | `S0` for the `P1` ancestry check (`S0` established at N0) | Yes |
| N2 | `S1`; render `S2` from `S1` only; write `S3` | `S5` token (N1); `S3`'s output root is needed by `S2` at the same rank | `S5` yes; the `S3`/`S2` same-stage mutual need is the §2 failing-edge defect (B1) |
| N3 | `S7` = `commit(S1,S2,S3,S4)`; re-read anchored paths | all four must exist and be final | Yes: `S1`–`S3` at N2, `S4` at N1 |
| N4 | build/sign | scratch + `S2` bytes | Yes |
| N5 | `S8`,`S9`; re-check anchored bytes | signed bundle (N4) | Yes |
| N6a/b/c | `S11` → `S12` → `S10` | `S8`,`S9` (N5), `S7` (N3) | Yes |
| N7 | `S13` | `S7`, plus all result artifacts | Yes |

`§7.1`'s claim that `S7` is one commit adding exactly `{S1,S2,S3,S4}` is **executable**: no member needs a
digest of another member created later — `S4` is earliest (N1); `S1` (N2) consumes `S5` only; `S2` consumes
`S1` and the output root recorded in `S3` at the same rank; `S3` consumes `S2`. The only chronology break is
the one backward edge `S2` → `S4` (B1). `S4`'s cells for "the sign boundary" (N4) and `S11` (N6a) are
chronologically sound; only the `S2` consumer cell is not.

`N1`/`N2` split vs §4.5: **consistent** for creating stages — §4.1 `N1` writes `S4` (ord 3) and references
`S5`/`S6` (ord 1), §4.1 `N2` writes `S1`,`S2`,`S3` (ord 2); §4.5 L213 lists `S5`,`S6` with "ord 1, 1, 3" in
the same line as `S4`, matching §4.3. The inconsistency is ordinal vs edge (B1), not the stage split.

## 5. BLOCKERS

**B1 — `I-1` is falsified by the spec's own node table (`S4` → `S2`, and `S2`↔`S3` at equal ordinal).**
Exact text — §3.1 L92: "`S4` | `SOURCE_IDENTITY` … | `N1` | producer | self-digest in `S10`; bytes pinned
by `S7` | `S2`, the sign boundary, `S11`"; §3.1 L91: "`S3` … Consumed by `S2` (output root), the sign
boundary, `S11`"; §4.3 L186–L188: "`S1`,`S2`,`S3`=2; `S4`=3 … For every digest relation `X → Y` …,
`ord(Y) < ord(X)` must hold." Defect: the declared consumption edge `S2`→`S4` requires `3 < 2`, and
`S3`→`S2`/`S2`→`S3` require `2 < 2`; `I-1` is strict, so the spec's own acyclicity contract is violated in
three places and the table encodes a two-way relation between `S2` and `S3`. This is material because
`I-1` is the sole structural kill for `RC-A`/`MC-1` and the basis of §4.3's "DAG by construction" claim; a
reviewer cannot tell whether `S4` is pre-build (ord 3) or an `S2` input (must be ≤2), and the anchor set
`{S1,S2,S3,S4}`'s internal order is left ambiguous. Minimal correction, one of: **(a)** renumber
`S4`=1, `S1`=2, `S2`=`S3`=3, `S7`=4, and delete `S3`'s "consumed by `S2`", declaring `S2` the sole
consumer (`S2`→`S3`, one direction); or **(b)** delete the `S2` consumer cell from `S4`'s row and delete
"and its source" plus "Consumed by `S2` (output root)" from `S3`'s row, keeping the printed ordinals.

**B2 — direct contradiction on whether `S7`'s commit SHA may be recorded in artifacts.**
Exact text — §7.1 L281: "**No artifact records `S7`'s own commit SHA.** `S7`'s SHA is recorded forward in
the run ledger and in `S10` is **not** permitted (`I-6`)"; §3.1 L95: "**its own commit SHA is the
identity**; no artifact records it"; versus §4.4 L203: "`S10` may name `S7`'s SHA (`ord(S7)=4 < 8`).
**OK.**" and §4.2 L181 "`S10` may additionally carry `S7`'s **ancestor** commit SHA". Defect: three
mutually exclusive positions (never / permitted in `S10` / permitted only as an ancestor) on the highest-
consequence digest in the design. Material because `P11` reference-closure and the package-parent rule
(`I-3`, §7.4) turn on whether `S7`'s identity must be re-resolvable from retained evidence, and because
`I-6` is cited on both sides. Minimal correction: pick one; the coherent choice is "no artifact inside
`S7`'s own tree records `S7`'s SHA; `S10` may name `S7`'s SHA because `ord(S7)=4 < 8`", then rewrite L281
and L95 to say exactly that.

**B3 — stale sub-stage identifiers make the node table's creating stage a future reference.**
Exact text — §3.1 L98–L100: `S10` "Created at `N7c`", `S11` "`N7a`", `S12` "`N7b`"; §2.2 L73: "**`N7a`
finalize `S11` → `N7b` finalize `S12` → `N7c` create `S10` last**"; versus §3.4 L134 "Sub-stages | **3**
(`N6a`, `N6b`, `N6c`)"; §4.1 L153 "Result artifacts in sub-order `N6a` → `N6b` → `N6c`"; §4.2 L177–L179;
§4.5 L218–L220. Defect: `N7` is the `S13` package stage (§4.1 L154), so the literal §3.1 mapping places
`S11`/`S12`/`S10` at the package stage and after it, which is a future-reference defect by the table's own
terms. Material because §3.1 is the artifact-definition authority both §13 V-1/V-6 and this review are
required to read; a mechanical consumer of §3.1 gets `N7a/b/c` while §4.2's constraints are keyed to
`N6a/b/c`. Minimal correction: replace `N7a`/`N7b`/`N7c` with `N6a`/`N6b`/`N6c` at L73, L98, L99, L100
(and "all in `N8`" at L73 with "all in `N6`").

**B4 — §11.1's own heading contradicts the declared failure-code count.**
Exact text — §11.1 L489: "### 11.1 Vocabulary (18 codes, one per semantically distinct fail-closed
condition)" versus its own table (L493–L518, **26** rows, counted) and §3.4 L136 "Distinct failure codes |
**26** | count of §11.1 rows". Defect: the section that §3.4 designates as the count source declares a
different number in its heading. Material because a mechanical count-check keyed to a section's own
declared total (the check §3.4 itself advertises, and lane R1's brief) reads 18 and reports a mismatch
against a spec that is actually correct. Minimal correction: change "18 codes" to "26 codes".

**B5 — `S10` "carrying `S7`'s ancestor commit SHA" is an `I-6` violation as written.**
Exact text — §4.2 L181–L182: "`S10` may additionally carry `S7`'s **ancestor** commit SHA as an
already-existing value of the pre-existing head lineage; that is not a future value and does not create an
edge to itself." Defect: `S7` is created at `N3` (§4.1 L150), after `S10`'s inputs are frozen; before `S7`
exists it has no ancestor, so the only `S7`-independent "pre-existing" commit is `S0` (ord 0). Read as
written, `S10` depends on a value that does not exist until `N3`+ and the clause also creates the
`S10`→`S7` edge that L281 forbids (B2). Material because `I-6` is asserted as an invariant and this clause
is the one place the spec carves an exception to it, using the words "already-existing" for a value that
is not. Minimal correction: name `S0`'s commit SHA explicitly (or delete the clause).

## 6. NON-BLOCKING COMMENTS

1. **`C-2` sub-order itself is correct and the reverse direction is genuinely ruled out.** `S11` → `S12`
   → `S10` is confirmed by §4.2 L177–L179, §4.5 L218–L220, `P13` L263, and `RESULT_MANIFEST_NOT_FINAL`
   L514. `S10` excludes itself (L179, L201) and `E`'s SHA (L179, L202, L303); §7.3 L303 is the only place
   the artifact content rule is stated and it contains no forward reference; nothing in `S11`/`S12`'s
   permitted-digest lists (L177/L178) includes `S10`, and `I-1` forbids it (`ord(S10)=8`). §4.4 is a real
   proof of the *reverse* direction — "would require `ord(S10)=8 < ord(S11)=6`. **Forbidden by `I-1`**"
   — not a restatement of the forward claim. It is silent on `S11`↔`S12` and on the ill-typed ordinals of
   B1, so it is a partial proof (see §3).
2. **`I-4` / §3.2 hold for all 14 nodes.** Counting `Created at` values: `S0` pre-existing; `S4` N1;
   `S1`,`S2`,`S3` N2; `S7` N3; `S8`,`S9` N5; `S11`,`S12`,`S10` N6a/b/c; `S13` N7. No path appears at two
   creating stages, and §3.2's three demotions (`A17` dropped, `A12` out of the graph, `A16` split by
   immutability timing) each name exactly one surviving home per former field. `S3` L91's "output root
   **and its source**" is a value, not a second write of `S2`.
3. **`S6`'s conditional presence changes no ordinal — confirmed against `P10`.** `S6` has no `Digest /
   identity home` cell and no `Consumed by` cell in §3.1; its only consumption is `P10`'s predicate input
   (L260) and `P11`'s external-reference arm (L261), and §4.2 links it to no skip. `I-5` (L234) makes it
   a source, never a target. Removing it changes no other node's ordinal, so §4.3 L188–L189 holds. Minor
   prose friction: §4.5 L213 lists "`S5`, `S6` (owner-authored, referenced)" under a stage whose action
   (§4.1 L148) references only `S5`.
4. **`S6`/`S5` do not consume `S0` by value — no hidden backward edge.** Their reference form is
   `(repository_path, blob_id, commit_id, strict_ancestry, policy_decision_id)` (§9.3 L382), a *relation*
   to `S0`, evaluated by `P1` at `N1` after `N0`. No cell makes `S5`/`S6` bytes depend on `S0`'s SHA, so
   `I-1` is not violated here and `I-5`'s "prior to `S0`" is consistent.
5. **`S8`/`S9` share `ord 5` and the spec never says they are independent.** If `S9` ever covered `S8`
   (e.g. a per-file digest set including the extraction), `I-1` would make an `S8`→`S9` edge
   unrepresentable; the same holds for `S1`/`S2`/`S3` at `ord 2` once B1 is fixed. Recommend an explicit
   "same-ordinal nodes are mutually digest-independent" sentence in §4.3.
6. **Two incompatible orderings for the `N8` gate.** §4.1 L170–L171: "`N8` is evaluated **before entry**
   to any Generation-B lifecycle and re-asserted before `N7`; the lifecycle order is `N0 → … → N7`";
   §4.5 L211 lists `N8` **first** in the topological listing, and §3.4 L133 counts stages from §4.1 rows
   only, so the listing's position of `N8` is not an ordinal claim. Not blocking because `N8` writes
   nothing and has "ord —", but the topological listing is captioned "the complete order".
7. **§6 has no subsections, so §3.1 L94's "the verifier-computed delta predicate (§6.9)" is a dangling
   pointer.** The intended predicate is `P10` (L260). No forward-reference or acyclicity consequence.
8. **`S4` is consumed by `SIGNING_IDENTITY_DRIFT` at `N4` and by `P6`'s anchored set, but no `P*` row
   names `S4`.** Under `I-10` (L239) "every normative field is consumed by a predicate", `S4`'s fields are
   consumed by a failure code rather than a `P*` row. Reporting as adjacent observation for the
   predicate/ownership lanes; it does not affect the ordinal graph other than through B1.
9. **`S7`'s recorded-forward home is outside the artifact graph.** L281 sends `S7`'s SHA to "the run
   ledger", which §16 L656–L657 identifies as this turn's ledger, i.e. a different run's file. Fine for
   traceability and outside the digest graph, but it means the only in-graph home for `S7`'s identity is
   `S13`'s parent pointer, which is why B2 matters.
10. **Why the counts pass despite B1 and B3:** every declared count is a row count of a table that is
    physically correct (14/13/9/3/13/26/10). The defects are in the *labels and ordinals attached to*
    those rows, which is exactly the failure mode §2.2 `C-1` claims to have fixed for the predecessor.
11. **`NOT_OBSERVED`:** I did not verify §12.3's implementation-gap measurements (`derive_stage_b_v3_verdict`
    has no production caller, `ENTITLEMENT_ALLOWLIST_VIOLATION` absent from Python, no admissible
    verifier-derived `C07` precedent), §7.2's three simultaneous preconditions, or any `codesign`/build
    claim; those are outside R1's graph scope. `§9.5`'s Git-configuration measurement was likewise not
    re-derived here.

## 7. Verdict

`R1_BLOCKED`

Counts: 14/13/9/3/13/26 and 10 ordinal groups all verified by row count. Acyclicity: the graph is a DAG
(no cycle found) but `I-1` is falsified by §3.1's own `S4`→`S2` and `S2`↔`S3` relations against §4.3's
ordinals. Chronology: one backward edge (`S2`→`S4`); the `§7.1` four-member anchor set is otherwise
final-buildable and the `N1`/`N2` split matches §4.5. `C-2` is correct and its reverse direction is
genuinely ruled out; `I-4` holds; `S6`'s conditionality changes no ordinal. Not merged, not integrated.
