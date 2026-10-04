# LANE E — Minimality / YAGNI

**Run/lane:** `run-20260920-gate0-recovery-evidence-architecture-reset` / `LANE-E`
**Lane question:** is the recovery design's artifact, step and failure-code surface at its minimum, and is
its continuing growth now the dominant defect source?
**Write mode:** `REVIEW_ONLY`. Exactly one file written.

---

## 0. Isolation preflight (`SUBAGENT_LANE_PROTOCOL.md` §4.1)

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260920-gear/LANE-E
branch=agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-E
base_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
head_sha=8e3ba69b66905c05038dc3c2710bc42315898dfb
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/LANE-E-minimality-yagni.md
```

**Preflight disposition: `PASS`.** `head_sha == base_sha`; branch is the assigned lane branch, not
`main`; the worktree is not the canonical worktree; tree clean.

```
$ git -C <worktree> rev-parse HEAD          -> 8e3ba69b66905c05038dc3c2710bc42315898dfb
$ git -C <worktree> rev-parse --abbrev-ref HEAD
                                            -> agent/run-20260920-gate0-recovery-evidence-architecture-reset/LANE-E
$ git -C <worktree> status --porcelain      -> (empty)
```

`NOT_OBSERVED` / recorded for the parent: the allowed-write path's parent directory
`docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/lanes/` **did not exist** at the
frozen base (`ls` → `No such file or directory`). I created the directory only (`mkdir -p`), because it
is the sole permitted write path. No tracked file was created or modified by that step.

## 1. Identity / model

| Field | Value |
|---|---|
| Executor | DeepSeek child lane |
| Declared model | `deepseek-flash` |
| Declared reasoning | `high` |
| Declared scope | MINIMALITY / YAGNI architecture-reset review |
| Effective values | **`NOT_OBSERVED`** — this lane has no runtime surface that reports its own resolved provider/model/reasoning. Recorded as an unverified claim, per `AGENTS.md` rule 21; the parent must verify effective values before accepting this lane. |
| Escalation | Not required. The task as assigned is within `high` architecture-review capacity and no harder reasoning was encountered than assigned. |

## 2. Scope and hard-constraint compliance

In scope: deliverables 1–7 below. Out of scope and **not done**: any modification to the recovery design,
`docs/gates/gate0/COORDINATOR_STATE.md`, the C² spec, the v3 plan, `AGENTS.md`, runtime code, or canonical
`main`; any OD-1…OD-9 decision; any live probe, network/provider activity, model download, dependency
install, build or signing execution; nested delegation; pushing.

**Measurement class discipline used throughout.** `MEASURED` = produced by a command in this lane against
the frozen tree. `MATCHED` = a value recorded in a tracked repository artifact and re-read here but not
independently re-measured. `EDITORIAL_INFERENCE` = my analysis. `NOT_OBSERVED` = not established.

## 3. Files inspected

- `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md` (the substrate; read in
  full, 1593 lines, in six passes).
- Blob revisions of the same path at commits `958fc4f`, `44c33c4`, `7be6105`, `43c155e`, `fa172e0`,
  `d38a1a3`, `8e3ba69` (materialized to `/tmp/rev_<sha>.md`).
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md` (§10 anchor
  table, §11 state reconciliation).
- `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-remediation-final-recertification/closeout.md`
  (MC-1…MC-5, closure tables, `FORMAL_GATE0_STATE_AFTER_RECERTIFICATION`).
- The same run's `ledger.md` (MC-1…MC-5 statements, `MB`/`NB`/`RD` closure verdicts).
- `docs/gates/gate0/COORDINATOR_STATE.md` (generation naming and certification-outcome lines only).
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` §4.1, §10.3, §10.4.
- `AGENTS.md` rules 21, 41.

---

## 4. Deliverable 1 — Growth evidence table

### 4.1 The exact subject is already a recertification failure

Before the growth numbers, one identity fact that reframes every recommendation below.

```
$ git rev-parse 8e3ba69:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
  -> 1454b4649872905ef49d12191ddfaf6e96d0481d
$ git rev-parse e241d4ee:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
  -> 1454b4649872905ef49d12191ddfaf6e96d0481d
$ git rev-parse d38a1a3:docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
  -> 1454b4649872905ef49d12191ddfaf6e96d0481d
```

**MEASURED:** the design blob at our frozen base `8e3ba69` is **byte-identical** to the design blob at
`e241d4ee`, the frozen subject of the
`run-20260920-gate0-reproducibility-recovery-remediation-final-recertification` wave. `d38a1a3` is an
ancestor of `e241d4ee`, which is an ancestor of `8e3ba69`, and **no commit between `d38a1a3` and `8e3ba69`
touches the design path** (`git log --oneline d38a1a3..8e3ba69 -- <design path>` → empty).

Consequence: this lane is reviewing the **same bytes** that a full independent recertification wave already
returned as `NOT_CERTIFIED` with five new material blockers `MC-1`…`MC-5`
(`.../remediation-final-recertification/closeout.md:255`, `:259`). Deliverables 5 and 6 below use that as
measured input, not as opinion.

### 4.2 Line / byte / structure growth

Commands, all run from the lane worktree:

```bash
P=docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
git log --follow --stat --oneline -- "$P"
for s in 958fc4f 44c33c4 7be6105 43c155e fa172e0 d38a1a3 8e3ba69; do
  git show "$s:$P" | wc -l ; git show "$s:$P" | wc -c ; git rev-parse "$s:$P"
done
grep -c '^## ' ; grep -c '^### ' ; grep -c '^#### '          # per materialized revision
awk '/^## 8\./,/^## 9\./' /tmp/rev_<sha>.md | grep -c '^|'    # §8 rows
awk '/^### 5\.3/,/^### 5\.4/' /tmp/rev_<sha>.md | grep -oE '^\| A[0-9]+ ' | sort -u
awk '/^### 5\.2/,/^### 5\.3/' /tmp/rev_<sha>.md | grep -oE '^\| C[0-9a-c]+ ' | sort -u | wc -l
```

| # | Revision role | Commit | Design blob | Lines | Bytes | Δ lines | §8 table rows (minus header/rule) | §8 distinct failure codes | Distinct artifact ids | §5.3 artifact rows | Capture steps | `##` | `###` | `####` |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Original design — certification generation 1 freeze | `958fc4f` | `2755df75…` | 580 | 39 319 | — | 14 | 15 | A1–A14 (14) | 14 | 12 | 14 | 18 | 0 |
| 2 | Remediation generation 1 — certification generation 2 freeze | `44c33c4` | `eb5b08da…` | 854 | 66 136 | +274 | 21 | 25 | A1–A15 (15) | 15 | 15 | 16 | 22 | 0 |
| 3 | Remediation generation 2 — final-certification subject, never certified | `7be6105` | `de0e1eba…` | 932 | 73 407 | +78 | 23 | 27 | A1–A17 (17) | 17 | 15 | 16 | 24 | 0 |
| 4 | Remediation generation 3 — first committed draft | `43c155e` | `d77374e3…` | 1 564 | 157 887 | +632 | 25 | 29⁽¹⁾ | A1–A17 (17) | 34⁽²⁾ | 17 | 16 | 32 | 9 |
| 5 | Remediation generation 3 — cross-reference correction | `fa172e0` | `d77ac4e5…` | 1 580 | 160 969 | +16 | 25 | 29 | A1–A17 (17) | 34 | 17 | 16 | 32 | 9 |
| 6 | Remediation generation 3 — final revision | `d38a1a3` | `1454b464…` | 1 593 | 162 597 | +13 | 25 | 29 | A1–A17 (17) | 34 | 17 | 16 | 32 | 9 |
| 7 | **Frozen base of this lane (identical blob to #6)** | `8e3ba69` | `1454b464…` | 1 593 | 162 597 | 0 | 25 | 29 | A1–A17 (17) | 34 | 17 | 16 | 32 | 9 |

⁽¹⁾ `grep -oE '`[A-Z][A-Z0-9_]+`'` over §8 yields 30 distinct tokens; one is `B1`, which is the
**baseline predicate**, not a failure code. The measured failure-code count is **29**.
⁽²⁾ The §5.3 row count jumps to 34 at `43c155e` because remediation generation 3 added a *second* table
(the A1–A17 creation/ownership/consumption table at `:481–499`) whose rows also begin `| A<n> `. Distinct
artifact **ids** remain 17. This is itself a growth datum: the artifact section doubled its tabular surface
without adding an artifact.

**Total growth (MEASURED):** 580 → 1 593 lines (**+1 013 lines, +174.7 %**); 39 319 → 162 597 bytes
(**+123 278 bytes, +313.5 %**). Mean line length grew 67.8 → 102.1 bytes/line — i.e. the document did not
merely get longer, each line carries more qualification.

### 4.3 Artifact-count growth, attributed

```
$ for s in 958fc4f 44c33c4 7be6105 43c155e d38a1a3; do
    awk '/^### 5\.3/,/^### 5\.4/' /tmp/rev_$s.md | grep -oE '^\| A[0-9]+ ' | tr -d '| ' | sort -uV
  done
958fc4f: A1…A14
44c33c4: A1…A15
7be6105: A1…A17
43c155e: A1…A17
d38a1a3: A1…A17
```

| Added artifact | Added by | Purpose at introduction |
|---|---|---|
| A15 `entitlement-allowlist.json` | remediation generation 1 (`44c33c4`) | give C9's "declared allowlist" a tracked home (gen-1 blocker `B3 (C3)`) |
| A16 `baseline-identity.json` | remediation generation 2 (`7be6105`) | load-bearing home for the baseline record, previously in the non-load-bearing `generation.json` (gen-2 blocker `R3-B2`) |
| A17 `signer-input-anchors.json` | remediation generation 2 (`7be6105`) | pre-build anchor home for `MB-5`'s mechanism |
| — | remediation generation 3 (`43c155e`) | **no new artifact**; the generation added 2 failure codes, 2 steps and 661 lines of qualification |

### 4.4 Failure-code growth, attributed

```
$ awk '/^## 8\./,/^## 9\./' /tmp/rev_<sha>.md | grep -oE '`[A-Z][A-Z0-9_]+`' | sort -u > /tmp/c_<sha>.txt
$ comm -13 /tmp/c_958fc4f.txt /tmp/c_44c33c4.txt   # gen-1 remediation added 10
$ comm -13 /tmp/c_44c33c4.txt /tmp/c_7be6105.txt   # gen-2 remediation added 2
$ comm -13 /tmp/c_7be6105.txt /tmp/c_43c155e.txt   # gen-3 remediation added 3 tokens (2 real codes + B1)
```

| Generation | Codes added | Codes removed | Running total |
|---|---|---|---|
| Original | 15 | — | 15 |
| Remediation gen 1 | 10: `ENTITLEMENT_ALLOWLIST_VIOLATION`, the three `EVIDENCE_PACKAGE_*`, `GENERATION_IDENTITY_ALREADY_EXISTS`, `MANIFEST_INCOMPLETE`, `PROVENANCE_INCOMPLETE`, `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `SIGNING_IDENTITY_DRIFT`, `TARGET_SAFETY_STATE_NOT_VALIDATED` | 0 | 25 |
| Remediation gen 2 | 2: `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | 0 | 27 |
| Remediation gen 3 | 2: `BASELINE_ANCHOR_NOT_APPLIED`, `PREBUILD_ANCHOR_NOT_FROZEN` (+ `B1`, a predicate, not a code) | **0** | 29 |

**No failure code has ever been removed.** The code surface is strictly monotone across all three
remediation generations.

### 4.5 Section / subsection growth, attributed

| Contributor | `##` | `###` | `####` | Total headings |
|---|---|---|---|---|
| Original design (`958fc4f`) | 14 | 18 | 0 | 32 |
| Added by remediation (all three generations) | +2 | +14 | +9 | **+25** |
| Final (`d38a1a3`) | 16 | 32 | 9 | 57 |

**MEASURED: 25 of the document's 57 headings (43.9 %) were created by remediation.** The added `###`
blocks are §5.7, §5.7b, §5.7c, §5.8 (renumbered), OD-8, OD-9, the four §12 generation subsections, and
§14.1–§14.4. The added `####` blocks are §5.7.1–§5.7.4 and §14.3's four subsections.

### 4.6 Remediation-record growth (the review apparatus around the design)

| Table | Rows | Command |
|---|---|---|
| §14.1 generation-1 remediation record | 19 | `awk 'NR>=1384 && NR<=1402' /tmp/rev_d38a1a3.md \| grep -c '^\|'` |
| §14.2 generation-2 remediation record | 11 | `awk 'NR>=1412 && NR<=1422' /tmp/rev_d38a1a3.md \| grep -c '^\|'` |
| §14.3 material blockers `MB-1`…`MB-7` | 7 | `grep -c '^\| \*\*MB-'` |
| §14.3 non-blocking `NB-1`…`NB-15` | 15 | `grep -c '^\| NB-'` |
| §14.3 omitted-comment dispositions `O-1`…`O-8` | 8 | `awk '/^#### Additional comments/,/^#### New findings/' … \| grep -c '^\| O-'` |
| §14.3 new findings `RD-1`…`RD-7` | 7 | `grep -c '^\| \*\*RD-'` |
| §13 evidence-integrity corrections `E-1`…`E-33` | 33 | `grep -c '^\| E-'` |
| §9 residual risks `R1`…`R14` | 14 | `grep -c '^\| R[0-9]'` |
| §10 owner decisions `OD-1`…`OD-9` | 9 | `grep -c '^### OD-'` |

Total remediation-record table rows in the final revision: **114** (`19+11+7+15+8+7+33+14`), plus 9
`### OD-` headings. §13 and §14 together occupy lines `1331–1544` — **214 of 1 593 lines (13.4 %)** of the
document are the design's own review apparatus rather than the design.

---

## 5. Deliverable 2 — Per-artifact challenge (A1–A17)

Evaluation criteria applied to every artifact, as the task specifies: purpose; can two become one without
weakening evidence; is it purely descriptive; can a mutable record be replaced by one immutable input +
one immutable result; does it have exactly one purpose / one owner / one creation stage / one consumer.
The reference point is §5.3's creation/ownership table at `:481–499`, which the design itself added to
close `NB-5`.

Property codes used in the "weakening check" column are the task's own (a)–(h).

### 5.1 Summary verdict table

| Artifact (`:457–475`) | Purpose (design's own words) | Creating stage(s) (`:481–499`) | Consumers | One purpose / one stage / one consumer? | Verdict |
|---|---|---|---|---|---|
| **A1** frozen `host-discovery.json` | "the render input, byte-exact" | C2 write, C3 digest re-read | C6, C7a, C7c, C10 | purpose ✔ / **two stages** (C2, C3) / multi-consumer (fine) | **KEEP** |
| **A2** renderer output plist | "the render, byte-exact" | C6 | C7a, C9, C7c, C10 | ✔ / ✔ / multi-consumer | **KEEP** |
| **A3** bundle entitlement extraction | signed-bundle evidence, stdout-only | C9 | C9, C7c, C11 | ✔ / ✔ / multi-consumer | **KEEP** |
| **A4** `run-config.json` + digest | "the effective run configuration bytes" | C8 | C9b/C15, C12, §5.5 | ✔ / ✔ / multi-consumer | **KEEP** |
| **A5** `render-inputs.json` | "the effective input projection actually consumed" | C5 | C7a echo, C12, §5.8 | content is **derivable** from A1 + recorded argv | **MERGE_WITH A4** |
| **A6** `environment-provenance.json` | "OS build/arch, formula versions …, **provenance, not literals**" | C8 | "C10 interpreter/tool pin; C12" | **no §8 code is bound to A6**; the actual pin is A7 | **DEMOTE_TO_DESCRIPTION** |
| **A7** `tool-source-identity.json` | "blob + file digests of renderer, discovery, build-app" | C1 | C7c anchor, §5.4 step 2, C12 | ✔ / ✔ / multi-consumer | **KEEP** |
| **A8** `execution-source-identity.json` | "the executed source closure" | C7b | §5.5, C12 | near-total overlap with A7; A8 is a superset in intent | **MERGE_WITH A7** |
| **A9** `signing-identity.json` | approved leaf CN, team id, bundle id, DR form | C8 | C9 `SIGNING_IDENTITY_DRIFT`, C12 | ✔ / ✔ / ✔ | **KEEP** |
| **A10** target-safety artifact + state | regenerated offline for this generation | C9b | C9b/C15, C12 | authority-mandated (plan Step J) | **KEEP** |
| **A11** `reproducibility-attestation.json` | §5.4 proof record + C7c result + `package_digests` | C10 | C12 | ✔ but **producer-authored self-attestation** (R12) | **KEEP** |
| **A12** `generation.json` | generation identity, `retry_of`, baseline field | C7b (open), C11 (finalize) | "C11 collision check" | §5.5 declares it **non-load-bearing**; `:501–504` admits it is **the only artifact without a consumer**; `GENERATION_IDENTITY_COLLISION` is **defined nowhere** (MC-4) | **DEMOTE_TO_DESCRIPTION** (drop as artifact; fold `run_id`/`retry_of` into package metadata) |
| **A13** app digest | signed-bundle digest over sorted per-file digests | C9, finalized C11 | C11, C12, OD-9/R10 | purpose ✔ / two stages / multi-consumer | **KEEP** |
| **A14** `MANIFEST.sha256` | the **frozen-input** manifest, immutable after C7b | C4 draft, C7b committed | C7a, C7b, C7c, §5.4 step 1, C12 | purpose ✔ / two stages / multi-consumer | **KEEP** (but its **A17 entry** must go — see A17) |
| **A15** `entitlement-allowlist.json` | permitted/forbidden key sets C9 validates against | C1 | C9 validation, C7b, C7c | ✔ / ✔ / ✔ — but §5.6 already declares the same content "as a normative constant in the manifest" | **MERGE_WITH A14** |
| **A16** `baseline-identity.json` | load-bearing baseline-identity record, path-typed by `od_1_reading` | **C7b (pre-build) + C7c (result/delta)** | C7c `B1`, `BASELINE_ANCHOR_NOT_APPLIED`, V2, C12 | **two creation stages, two commit homes (`S`+`E`), two content branches** | **KEEP + SPLIT** into `A16a` (frozen: reading + declared disposition) and `A16b` (post-build: result/digest/delta) |
| **A17** `signer-input-anchors.json` | digests of A1, A2, A7, A14, A15 "as read from the commit object `S`", plus `baseline_predicate_binding` | C7b | C7c | **entirely derivable**; `baseline_predicate_binding` occurs exactly once in the document (at its own definition) and is consumed by nothing (MC-3) | **DROP** |

### 5.2 The A17 drop — the single highest-value simplification

**MEASURED:**

```
$ grep -n "baseline_predicate_binding" <design>   -> :475 only
$ grep -n "a17_anchor_ref"            <design>    -> :474 only
$ grep -c "A17"                       <design>    -> 26
```

A17's declared content is `{sha256(A1), sha256(A2), sha256(A7), sha256(A14), sha256(A15)}` "as read from
the commit object `S`" (`:475`). Every one of those five values is already an entry in A14 (`:472`), which
is itself committed in `S`. C7c's check is `sha256(worktree X) == sha256(git cat-file -p S:<X>)`
(`:420`, `:743`) — a comparison that reads X and S **directly** and has no need of an intermediate
artifact. A17 is therefore a pure indirection layer.

Dropping A17:

1. **removes `MC-1` outright.** MC-1 is the mutual digest cycle: A14's digest list includes A17 (`:472`)
   and A17's digest list includes A14 (`:475`), with no acyclicity text anywhere
   (`.../remediation-final-recertification/closeout.md:82–98`). With A17 gone, A14 lists only A1, A2, A4,
   A5, A6, A7, A8, A9, A12(open), A15, A16(pre-build) — a finite, acyclic set of leaf artifacts.
2. removes one artifact from the anchored set (`:692`) and from C7c's re-check set (`:743`).
3. removes one comparison from §5.4 step 1 (`:512–515`).
4. **weakens none of (a)–(h).** The comparison against the commit object `S` is unchanged and becomes
   strictly more direct; A14's own immutability is fixed by `S`; `baseline_predicate_binding` is
   unconsumed and its OD-1 path read is carried by A16's `od_1_reading` (`:828`).

This is the rare simplification that is simultaneously smaller **and** strictly stronger.

### 5.3 The A16 split — required, not optional

A16 has two creating stages (`:498`), two commit homes (`S` and `E`, `:474`), and a content set selected
by a branch discriminator. MC-3 measures the consequence: A16 is committed in `S` "for exactly this
purpose" (`:416`, `:713`) but is **excluded** from the anchored set (`:692`) and from C7c's re-check set
(`:420`, `:743`, `:512–515`), so **no step compares `worktree A16` against `git cat-file -p S:<A16>`**
(`closeout.md:116–141`). Two abuse paths follow: (i) record `od_1_reading = "b"` with a fabricated
`owner_authorization_ref` and delta — the B1 row is conditional on `(a)` and never fires; or (ii) record an
honest `(a)` at C7b, fail B1, then rewrite A16's pre-build portion to `(b)` before C7c.

Splitting A16 by immutability timing removes both paths without adding net artifacts (A17 is dropped):

- `A16a` — **frozen in `S` and anchored**: `od_1_reading`, `step_d_clause_1_disposition`,
  generation A's verbatim baseline digest, `b1_predicate`, `b1_predicate_subject`, `b1_binding_stage`.
  One purpose (declare the branch **before** the build), one owner (the pre-build freeze), one stage (C7b),
  one consumer (the C7c branch selector). Being anchored, its selector cannot be rewritten (abuse path ii).
- `A16b` — **committed in `E`**: `b1_result`, `b1_observed_digest`, `b1_evidence_ref`, or under OD-1(b)
  `owner_authorization_ref`, `superseded_value`, `replacement_value`, `historical_value_retained`,
  `owner_visible_delta`. One purpose (record the outcome), one stage (C7c/C12), one consumer
  (`BASELINE_NOT_SATISFIED`).

Abuse path (i) is closed by the design's own existing V2 record-completeness requirement, **provided**
`A16a`'s declared disposition is cross-checked against `A16b`'s record at C7c — a predicate the current
design states as a "consistency obligation" (`:586`) but binds to no code. The split makes that obligation
mechanical, because `A16a` is immutable and `A16b` cannot disagree with it without the comparison failing.

### 5.4 Artifacts that are purely descriptive

| Artifact | Evidence that it is descriptive | Effect of demoting | Weakening check |
|---|---|---|---|
| **A6** `environment-provenance.json` | `grep` finds **no §8 code bound to A6**; its only named consumer is "C10 interpreter/tool pin" and the design stipulates "the re-render is bound to the frozen `tool-source-identity.json`" (`:1397`, row G-7), i.e. the pin is A7. R4 and R8 both state the residual is "mitigated, not closed, by capturing provenance" (`:1025`, `:1029`) | none — the bytes remain inside the package as a section of A4 | none of (a)–(h) |
| **A12** `generation.json` | §5.5 declares it "explicitly **non-load-bearing**" (`:592`); `:501–504` states it is "the only artifact without a consumer"; `GENERATION_IDENTITY_COLLISION` occurs only at `:422` and `:1010` and is defined nowhere (MC-4) | the `retry_of` link survives as package metadata; generation A's failure remains historical in its own preserved records (§4, §15) | (a) is carried by A16's verbatim baseline digest and by generation A's own preserved artifacts; A12 is not the carrier |

### 5.5 Artifacts that violate the one-purpose / one-owner / one-stage rule

| Artifact | Violation | Minimal repair |
|---|---|---|
| A1 | created C2, "digest re-read" C3 | fold the C3 re-read into C2's write (single stage, single verification) |
| A12 | C7b open, C11 finalize | demote to description (5.4) |
| A13 | C9 create, C11 finalize | acceptable: the finalized value is a pure function of the C9 artifact set; state it as one stage with a deferred field |
| A14 | C4 draft, C7b committed | fold C4 into C7b — a "draft manifest" that nothing consumes until C7b is a stage that exists only to be completed by its successor |
| A16 | C7b + C7c, `S` + `E`, two content branches | split (5.3) |

### 5.6 Resulting artifact arithmetic

| Count | Value |
|---|---|
| Artifacts at the frozen base | **17** |
| `DROP` (A17) | −1 |
| `DEMOTE_TO_DESCRIPTION` (A6, A12 → retained as descriptive sections, not load-bearing artifacts) | −2 |
| `MERGE_WITH A4` (A5) | −1 |
| `MERGE_WITH A7` (A8) | −1 |
| `MERGE_WITH A14` (A15) | −1 |
| `SPLIT` (A16 → A16a + A16b) | +1 |
| **Load-bearing artifacts in the minimal design** | **12** |

The 12: A1, A2, A3, A4(+A5+A6), A7(+A8), A9, A10, A11, A13, A14(+A15), A16a, A16b.

**Crucially, the artifact count was never the main cost.** The main cost is the *predicate-graph* cost:
A17 contributes a cycle (MC-1), A16 contributes an unanchored branch selector (MC-3), A14/A16 contribute an
ordering violation (MC-2), and A12 contributes an undefined code (MC-4). **Four of the five recertification
blockers are located in four of the five artifacts that this lane recommends dropping, demoting, splitting
or merging.** That is the central finding of this memo.

---

## 6. Deliverable 3 — Per-step challenge (C1…C12 + C7a/C7b/C7c/C9a/C9b)

Reference: §5.2 table `:405–423`; execution order `:426–428` = `C1 → C2 → C3 → C4 → C5 → C6 → C7 → C7a
→ C8 → C7b → C9 → C9a → C9b → C7c → C10 → C11 → C12` (**17 steps**).

### 6.1 The unreachable set — measured

`C7b`'s fail-closed condition is `PREBUILD_ANCHOR_NOT_FROZEN`, which fires "unless every anchor reads back
from `S` equal" (`:416`, `:694–695`). MC-1 establishes that `S` cannot be created as specified because A14
and A17 form a mutual digest cycle and `S` commits both (`:416`, `:691`). Therefore **every step after
`C7b` in execution order is unreachable at the frozen base**: `C1`–`C8` and `C7a` are reachable, `C7b`
fails closed by construction, and `C9`, `C9a`, `C9b`, `C7c`, `C10`, `C11`, `C12` — the seven steps that
build, sign, extract, verify, prove, record and package — are **all unreachable**.

**MEASURED: 7 of 17 steps (41.2 %) are unreachable at the frozen base.** This includes `C7c`, the *only*
enforcement point of `B1` — the design's own words: "C7c is the only post-build step that consumes A3, so
**B1 is evaluated where A3 actually exists**" (`:750–751`) — and `C12`, the *only* evidence-package commit.
`EDITORIAL_INFERENCE`: at the frozen base the design's sole baseline-relative anti-widening predicate has
no reachable enforcement point.

### 6.2 Steps the design itself admits cannot fail

| Location | Design's own admission | Verdict |
|---|---|---|
| §5.4 step 4 (`:519–527`) | "when the recorded and discovered roots agree this step **cannot *fail***; its value is that it *detects* the `OUTPUT_ROOT_SOURCE_CONFLICT` case that C5 also guards, so it is a confirmation with a real trigger rather than a tautology" | **CONFIRMATION** — real trigger, but the trigger is already C5's |
| §5.4 step 5 (`:528–534`) | "this step **cannot fail** on the unchanged renderer, because the renderer never reads the discovery file's own path … it is **not a live control**, and C5 already guards the output-root case" | **CONFIRMATION** — no trigger at all on the frozen tools |
| §5.4 step 6, control 3 (`:542–548`) | "the third control previously read 'a mutated `python_dependency_roots` entry', but on the governed build path that list is **empty** … a literal in-place mutation is a **no-op** … A control that cannot fail is not advertised as a control" | **FORMER NO-OP** — corrected to channel level |
| §5.4 step 1 (`:512–515`) | "Verify `MANIFEST.sha256`, and verify every anchored artifact … is unchanged between the working tree and the pre-build anchor commit `S`" | **UNSATISFIABLE** — MC-2: A16's bytes differ from their A14 entry before C10 because A16 is rewritten at C7c |

**MEASURED: of §5.4's 9 numbered steps, 1 is unsatisfiable (step 1), 2 are non-falsifiable confirmations
(steps 4, 5), and 1 control in step 6 was a no-op until corrected. 4 of 9 proof steps are defective as
controls.** The design's honesty about steps 4 and 5 is commendable and is exactly what makes the YAGNI
case: two of the nine steps were carried through three remediation generations while being documented as
incapable of failing.

### 6.3 Guards that guard a previous guard

| Guard | What it guards | Why it exists | Verdict |
|---|---|---|---|
| **C3** `CAPTURE_DIGEST_MISMATCH` | guards C2's non-atomic, non-`O_EXCL` write | §5.7c `:860–867`: neither `stage-b-discover-host.py:126` nor `stage-b-render-entitlements.py:26` opens `O_EXCL`; both truncate; `set -C` does not stop a child Python write | **KEEP at Tier 0; DEPRECATE at Tier 1** — `O_EXCL` makes it structurally redundant |
| **C7** `RENDER_DIGEST_MISMATCH` | guards C6's render against the manifest | C7a re-checks the same relation on the scratch copy (`SIGNING_ENTITLEMENTS_NOT_FROZEN`) | **MERGE_INTO C6** — a render step that cannot verify its own output against the recorded digest is an incomplete step, not a second step |
| **C9a** `PINNED_ENTITLEMENT_ROOT_ABSENT` | guards the renderer's non-strict `resolve()`, i.e. guards C6's own input handling | finding 19 (`:317`): "`resolve()` is non-strict in the renderer, so absent roots render as if present" | **KEEP** — compensating control for a measured renderer behaviour; the only guard against "pinned-but-absent root rendered as if present" (`:882`) |
| **C7c** (its three byte-identity rows, `:743–746`) | guards C7a's identical assertions (`:684–686`) | the build writes scratch, not the tracked A1/A2, so re-assertion after the build is a genuine re-check of a different moment | **KEEP the re-check; the duplicated rows are one predicate evaluated twice, not two predicates** |
| **C7c** (its A17 row, `:743`) | guards A17, which guards A14, which guards A1/A2/A7/A15 | A17's content is derivable (5.2) | **DROP with A17** |
| **§5.4 step 4** | guards C5 | C5 fires `OUTPUT_ROOT_SOURCE_CONFLICT` on the same ambiguity | **CONFIRMATION** per the design's own admission |
| **C12** `EVIDENCE_PACKAGE_IS_THE_CANDIDATE` (`:423`, `:1012`) | guards the S-vs-E distinction that the design itself created in remediation generation 3 | S **is** the candidate (`:706`), so E cannot be it | **KEEP as a package invariant** — but note it is a guard on a distinction introduced by the gen-3 fix, not by the original problem |

### 6.4 Per-step verdict table

| Step | Action (abbreviated) | Load-bearing? | Verdict |
|---|---|---|---|
| C1 | freeze generation identity + tool identities + allowlist | yes | **KEEP** — but reduce: the allowlist half is A14's normative constant (§5.6, `:598`); `GENERATION_IDENTITY_ALREADY_EXISTS` duplicates C11's collision codes |
| C2 | run discovery once into a generation-scoped tracked path | yes (this is the actual root-cause fix, §2.4 Defect 1) | **KEEP** |
| C3 | re-read discovery, verify digest | compensating | **KEEP** (deprecate at Tier 1) |
| C4 | freeze draft frozen-input manifest | yes, but staged oddly | **MERGE_INTO C7b** — a draft that nothing consumes until C7b |
| C5 | resolve/record output root + source + effective projection | yes (guards `OUTPUT_ROOT_SOURCE_CONFLICT`) | **KEEP**, and **absorb A5** |
| C6 | render from frozen discovery | yes | **KEEP**, and **absorb C7** |
| C7 | verify render digest against manifest | duplicate of C7a's A2 check | **MERGE_INTO C6** |
| C7a | pre-build scratch binding (A1, A2 byte identity) | yes — the anti-D-1 control | **KEEP** (load-bearing; the highest-value step in the set) |
| C8 | record provenance / run config / signing identity / generation identity | mixed | **KEEP for the run config (A4) and signing identity (A9); DEMOTE the environment provenance (A6)** |
| **C7b** | freeze pre-build anchor commit `S` | yes in intent | **KEEP-IN-PRINCIPLE — currently UNREACHABLE (MC-1)**; drop A17 to make it reachable |
| C9 | build + sign from scratch copies | yes | **KEEP — currently UNREACHABLE** |
| C9a | validate pinned/discovered roots exist | compensating | **KEEP — currently UNREACHABLE** |
| C9b | regenerate target-safety artifact, derive state | yes (authority C15) | **KEEP — currently UNREACHABLE** |
| C7c | post-build integrity verification + B1 | yes — B1's only enforcement point | **KEEP — currently UNREACHABLE**; split A16 so the branch selector is anchored |
| C10 | deterministic re-render proof | yes, but 4/9 sub-steps defective | **KEEP, SHRINK** — delete steps 4 and 5 as controls (retain as documentation of what was tested), fix step 1's ordering (MC-2), keep step 6's corrected controls |
| C11 | write generation record, collision check | no | **MERGE_INTO C12** — A12 is non-load-bearing and `GENERATION_IDENTITY_COLLISION` is undefined |
| C12 | evidence-package commit `E` + retention audit | yes | **KEEP** — the retention audit is the only positive enforcement of §5.1 clause 2 (RD-4) |

**Step arithmetic: 17 → 11.** Merges: C7→C6, C4→C7b, C11→C12, C8's provenance half demoted. Drops: none
outright (the four-step §5.4 shrink is inside C10). The unreachable seven become reachable via the A17 drop.

### 6.5 Steps that exist only to guard a previous guard — the pattern

`EDITORIAL_INFERENCE`, supported by the measurements above: four of the design's seventeen steps
(C3, C7, C9a, §5.4 step 4) exist to compensate for a *lower-layer* behaviour rather than to produce or
verify a distinct piece of evidence. Two of those four compensations are for measured defects in the frozen
tools (non-`O_EXCL` writes, non-strict `resolve()`), and both would vanish under the Tier-1 changes the
design already scopes at `:962`. The design therefore carries **Tier-0 procedural compensations for
problems it has already decided to fix at Tier 1** — a choice that is defensible only while Tier 1 is
deferred, and which should be recorded as carrying a known expiry.

---

## 7. Deliverable 4 — Failure-code bookkeeping simplification

### 7.1 Measured current state

```
$ awk 'NR>=990 && NR<=1014' <design> | grep -c '^|'      -> 25   # condition rows
$ sed -n '988,1015p' <design> | grep -oE '`[A-Z][A-Z0-9_]+`' | sort -u | wc -l -> 29  # distinct codes
```

25 condition rows carrying **29 distinct failure codes**. The extra four come from three multi-code rows:
`GENERATION_IDENTITY_COLLISION` / `GENERATION_NAMESPACE_REUSE` (`:1010`),
`EVIDENCE_PACKAGE_IS_THE_CANDIDATE` / `EVIDENCE_PACKAGE_PARENT_MISMATCH` /
`EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION` (`:1012`), and
`C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH` (`:1013`).

### 7.2 Codes that do not gate a decision

| Code | Row | Why it does not gate |
|---|---|---|
| `ENTITLEMENT_ALLOWLIST_VIOLATION` | `:1004` | "**declared as a security failure but NOT fireable at Tier 0** — §5.6's allowlist logic has no implementation and is Tier-1 work" |
| `C07_NOT_VERIFIER_DERIVED` | `:1013` | "**declared but not step-bound and not fireable at Tier 0**" |
| `ENTITLEMENT_DIGEST_BINDING_MISMATCH` | `:1013` | same row |
| `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` | `:1014` | "declared but not step-bound"; inert under OD-1(a) (`:903–906`: "V2 is the supersession-record guard on the `OD-1(b)` path … **V2 is inert**") |
| `BASELINE_INPUT_EXISTS` | `:991` | "**procedural at Tier 0** … machine-enforced at Tier 1" — not machine-checkable |
| `PROVENANCE_INCOMPLETE` | `:1002` | its artifact A6 has no predicate bound to it (5.4 above); the code is a presence check on a purely descriptive record |

**MEASURED: 6 of 29 codes (20.7 %) cannot fire at the design's own Tier 0.** They are bookkeeping —
declared for completeness and for the Tier-1 target state, but they gate nothing today.

Two further codes are **descriptive rather than gating in the decision sense**, because their decision is
already produced by another code on the same predicate:

| Code | Subsumed by | Evidence |
|---|---|---|
| `RENDER_DIGEST_MISMATCH` | `SIGNING_ENTITLEMENTS_NOT_FROZEN` / `RENDER_INPUT_NOT_FROZEN` (C7a re-asserts the same bytes) | `:996` vs `:997` — C7 and C7a check the same relation at adjacent steps |
| `GENERATION_IDENTITY_COLLISION` | `GENERATION_NAMESPACE_REUSE` | both appear in one row (`:1010`); `GENERATION_IDENTITY_COLLISION` is defined nowhere (MC-4) |

### 7.3 Minimum code set preserving every fail-closed decision

I derived the set by grouping the 29 codes by the **decision they produce** (accept vs stop, and what must
change to proceed), not by their diagnostic wording. Result: **14 codes**.

| New code | Replaces (old) | Decision preserved | Notes |
|---|---|---|---|
| `GENERATION_IDENTITY_COLLISION` | `GENERATION_IDENTITY_ALREADY_EXISTS`, `GENERATION_IDENTITY_COLLISION`, `GENERATION_NAMESPACE_REUSE` | refuse to start; a new attempt needs a new identity | also closes MC-4 (one code, now defined) |
| `CAPTURE_NOT_INTACT` | `BASELINE_INPUT_EXISTS`, `CAPTURE_DIGEST_MISMATCH`, `OUTPUT_ROOT_SOURCE_CONFLICT` | stop; an input was overwritten, differs, or the effective root is ambiguous | all three are "the captured input set is not the recorded input set" |
| `MANIFEST_INCOMPLETE` | `MANIFEST_INCOMPLETE`, `PROVENANCE_INCOMPLETE` | stop; a required record is missing | presence-of-record decision |
| `RENDER_IDENTITY_VIOLATION` | `RENDER_INPUT_NOT_FROZEN`, `RENDER_DIGEST_MISMATCH`, `RENDER_NOT_BYTE_REPRODUCIBLE`, `SIGNING_ENTITLEMENTS_NOT_FROZEN` | stop; the render (or the bytes about to be signed) is not the frozen render | one predicate: "these bytes are not those frozen bytes". Sub-reason field distinguishes them |
| `FROZEN_EVIDENCE_DIVERGENCE` | `PREBUILD_ANCHOR_NOT_FROZEN`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD` | stop; an anchored artifact does not match the commit object | both are the same comparison against `S`, evaluated pre- and post-build |
| `BASELINE_NOT_SATISFIED` | `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`, `BASELINE_ANCHOR_NOT_APPLIED` | **security failure**; the baseline-relative anti-widening predicate is not satisfied | merges "applied and failed" with "not applied"; both reject |
| `ENTITLEMENT_POLICY_VIOLATION` | `ENTITLEMENT_POLICY_INVARIANT_VIOLATION`, `ENTITLEMENT_ALLOWLIST_VIOLATION`, `C07_NOT_VERIFIER_DERIVED`, `ENTITLEMENT_DIGEST_BINDING_MISMATCH` | **security failure**; the signed entitlement policy is not the authorized policy or is not verifier-derived | four codes, one decision |
| `SIGNING_IDENTITY_DRIFT` | `SIGNING_IDENTITY_DRIFT` | stop; the signing identity changed | unchanged |
| `PINNED_ENTITLEMENT_ROOT_ABSENT` | `PINNED_ENTITLEMENT_ROOT_ABSENT` | stop before live; never record the denial as probe evidence | unchanged; load-bearing compensating control |
| `TARGET_SAFETY_STATE_NOT_VALIDATED` | `TARGET_SAFETY_STATE_NOT_VALIDATED` | stop per plan Step J; do not weaken C15 | unchanged; authority-mandated |
| `REPRODUCIBILITY_PROOF_VACUOUS` | `REPRODUCIBILITY_PROOF_VACUOUS` | stop; the non-vacuity controls did not behave | unchanged; genuinely independent |
| `EVIDENCE_NOT_RETAINED` | `EVIDENCE_NOT_RETAINED` | stop; a digest names an artifact with no durable home | unchanged; enforcement of §5.1 clause 2 |
| `EVIDENCE_PACKAGE_BINDING_VIOLATION` | `EVIDENCE_PACKAGE_IS_THE_CANDIDATE`, `EVIDENCE_PACKAGE_PARENT_MISMATCH`, `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION` | stop; the package-binding invariants fail | three codes, one decision |
| `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` | `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` | stop; the OD-1(b) supersession record is incomplete | unchanged; only fires on OD-1(b) |

**29 → 14 (−51.7 %). No accept/reject decision is lost.** Cross-check against the required properties:

- (a) generation A remains historical — `BASELINE_NOT_SATISFIED` + A16a; unaffected.
- (b) no baseline laundering — `EVIDENCE_NOT_RETAINED` + `EVIDENCE_PACKAGE_BINDING_VIOLATION`; unaffected.
- (c) OD-1(a) keeps B1 mandatory — `BASELINE_NOT_SATISFIED` under reading `(a)`; unaffected.
- (d) OD-1(b) needs owner ruling + delta — `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`; unaffected.
- (e) generation-local reproducibility never substitutes for B1 — `RENDER_IDENTITY_VIOLATION` (which
  includes `RENDER_NOT_BYTE_REPRODUCIBLE`) is a different code from `BASELINE_NOT_SATISFIED`; the
  distinction is preserved at the code level.
- (g) byte identity not replaced by semantic equality — all replaced codes remain byte-level decisions; no
  merge crosses the byte/semantic boundary.
- (h) no live/network execution — unchanged; all 14 are offline.

### 7.4 Decisions that would be lost, and how to keep them

**No decision is lost, but four diagnostic distinctions are.** They are recoverable as structured fields
inside the merged code, which preserves the decision *and* more information than the current set carries:

| Lost diagnostic | Recoverable as | Why losing the code form is safe |
|---|---|---|
| B1 "failed" vs B1 "not applied" | `BASELINE_NOT_SATISFIED.sub_reason ∈ {DIVERGED, NOT_EVALUATED, READING_ABSENT}` | both are reject; the sub-reason is required for the owner report, not for the gate |
| render vs signed-scratch divergence | `RENDER_IDENTITY_VIOLATION.subject ∈ {A1, A2, scratch_a1, scratch_a2}` | both are reject; today they are already two codes on one predicate |
| which package invariant failed | `EVIDENCE_PACKAGE_BINDING_VIOLATION.invariant` | three codes in one row today (`:1012`) |
| which capture condition failed | `CAPTURE_NOT_INTACT.sub_reason` | two codes on one predicate, one of them non-machine-enforceable |

**One genuine loss to flag explicitly: removing `BASELINE_ANCHOR_NOT_APPLIED` as a *separate code* means a
producer can no longer claim "the code was never raised" as evidence that B1 was applied.** That is a
*reporting* loss, not a *decision* loss — the gate rejects in both cases — but it is the one place where a
merged code is weaker as a record. If the owner values that record, keep `BASELINE_ANCHOR_NOT_APPLIED`
separate and accept 15 codes instead of 14. I record this as a rejection-with-trigger in §10.7.

---

## 8. Deliverable 5 — The smallest architecture that still satisfies authority and security

### 8.1 Method

I did not optimize for the current document's structure. I derived the node set from one question: *what
must be immutable, and what must be comparable, for (a)–(h) to hold?* Anything that is derivable, purely
descriptive, or an indirection over an existing comparison is not a node.

### 8.2 Node list — 12 nodes

| Node | Content | Immutability class | Replaces |
|---|---|---|---|
| **N1** discovery bytes | frozen `host-discovery.json`, byte-exact | immutable input (frozen in `S`) | A1 |
| **N2** render bytes | renderer output plist, byte-exact, distinct path | immutable result (frozen in `S`) | A2 |
| **N3** extraction bytes | `codesign -d --entitlements :-` stdout-only on the signed bundle | immutable result (in `E`) | A3 |
| **N4** run record | run config + exact argv + effective input projection + **environment provenance as a descriptive section** | immutable record (in `S`) | A4 + A5 + A6 |
| **N5** source identity | tool blobs + file digests + executed source closure | immutable record (in `S`) | A7 + A8 |
| **N6** signing identity | leaf CN, team id, bundle id, designated-requirement form | immutable record (in `S`) | A9 |
| **N7** target-safety artifact + state | offline regeneration for this generation | authority product (in `E`) | A10 |
| **N8** reproducibility attestation | proof transcript + non-vacuity inputs/outputs + post-build package digests | producer record (in `E`) | A11 |
| **N9** signed-app digest | digest over sorted per-file digests of the signed bundle | derived result (in `E`) | A13 |
| **N10** frozen-input manifest | digest of every pre-build artifact **plus the entitlement allowlist as a normative constant** | freeze record (in `S`) | A14 + A15 |
| **N11** baseline-read declaration | `od_1_reading`, disposition, generation A's verbatim digest, B1 predicate/subject/binding stage | **anchored freeze record (in `S`)** | A16 split, pre-build half |
| **N12** baseline result | `b1_result`, observed digest, evidence ref; or the OD-1(b) supersession record with the owner-visible delta | result record (in `E`) | A16 split, post-build half |

Descriptive-only, no node: generation identity and `retry_of` (package metadata),
`GENERATION_IDENTITY_COLLISION` is folded into the generation-identity predicate (see E15 below).

### 8.3 Edge list — 15 predicates

| Edge | Predicate | Failure code (minimal set) | Property served |
|---|---|---|---|
| **E1** | every required input and record is present and recorded | `MANIFEST_INCOMPLETE` | (h) |
| **E2** | the discovery capture did not overwrite a pre-existing capture and its digest matches the record; the effective output root is unambiguous | `CAPTURE_NOT_INTACT` | (b) |
| **E3** | `bytes(render(N1, recorded argv)) == N2`, byte-exact | `RENDER_IDENTITY_VIOLATION` | (e), (g) |
| **E4** | for each X in {N1, N2, N5, N10, N11}: `bytes(worktree X) == bytes(git cat-file -p S:<X>)` — evaluated **both** before the build (on `S`) **and** after it | `FROZEN_EVIDENCE_DIVERGENCE` | (b), (g) |
| **E5** | the bytes the build signs (scratch copies) are byte-identical to N1 and N2 | `RENDER_IDENTITY_VIOLATION` | (g) |
| **E6** | `parsed(N3) == parsed(N2)` | `ENTITLEMENT_POLICY_VIOLATION` | (g) — parsed equality is a **supplement** to byte checks, never a substitute |
| **E7** | `sha256(N3) == c6e5d058…` under OD-1(a); or a complete, owner-authorized supersession record with delta under OD-1(b) | `BASELINE_NOT_SATISFIED` | **(c), (d), (e)** |
| **E8** | `keys(N3) ⊆ N10.allowlist` and no forbidden network-shaped key | `ENTITLEMENT_POLICY_VIOLATION` | (f) |
| **E9** | observed signing identity == N6 | `SIGNING_IDENTITY_DRIFT` | (f) |
| **E10** | every pinned/discovered root exists | `PINNED_ENTITLEMENT_ROOT_ABSENT` | (h) |
| **E11** | derived `target_safety_state` == valid | `TARGET_SAFETY_STATE_NOT_VALIDATED` | authority |
| **E12** | each effective-field perturbation diverges; each unread-field perturbation does not | `REPRODUCIBILITY_PROOF_VACUOUS` | (e) |
| **E13** | every digest in N8/N10/N12 names a path inside `E`'s tree or a path present at `S` | `EVIDENCE_NOT_RETAINED` | (b) |
| **E14** | `parent(E) == S`; `E` touches no implementation path | `EVIDENCE_PACKAGE_BINDING_VIOLATION` | (b) |
| **E15** | the generation identity and namespace are unused | `GENERATION_IDENTITY_COLLISION` | (a) |

### 8.4 Stage list — 7 stages

| Stage | Action | Produces | Predicates evaluated |
|---|---|---|---|
| **T1 capture** | run discovery exactly once into a generation-scoped tracked path with a frozen, recorded argv | N1 | E1, E2 |
| **T2 render** | render from N1 with the recorded argv; verify the render against the recorded digest | N2 | E3 |
| **T3 freeze** | commit `S` = N1, N2, N4, N5, N6, N10, N11; re-read every anchor from the commit object | `S` | E1, E4 (pre-build), E15 |
| **T4 build + sign** | build and sign from ephemeral scratch copies of N1/N2, never from the tracked paths | N9 | E5 |
| **T5 extract** | fresh stdout-only `codesign -d --entitlements :-` on the signed bundle | N3 | — |
| **T6 verify** | run E4 (post-build), E6–E12; emit N8 and N12 | N8, N12 | E4, E6, E7, E8, E9, E10, E11, E12 |
| **T7 package** | commit `E` (parent `S`) with N3, N7, N8, N9, N12; run the retention and package-binding audits | `E` | E13, E14 |

### 8.5 Count comparison

| Dimension | Current design | Minimal design | Δ |
|---|---|---|---|
| Artifacts / nodes | 17 | **12** | −5 (−29.4 %) |
| Capture steps / stages | 17 | **7** | −10 (−58.8 %) |
| Failure codes | 29 | **14** | −15 (−51.7 %) |
| Load-bearing predicates (edges) | not counted by the design | **15** | — |
| Commits in the lifecycle | 2 (`S`, `E`) | **2** (`S`, `E`) | 0 |
| Owner decisions required | 9 (`OD-1`…`OD-9`) | **9** (unchanged) | 0 |
| Sub-numbered step families (`C7a/C7b/C7c/C9a/C9b`) | 5 | **0** | −5 |
| `C`-numbering vocabularies colliding | 3 (`:430–442`) | **1** (the design's capture steps are gone; only v3's `C1`–`C16` and target-safety `C01`–`C08` remain) | −1 collision |
| Document-visible coupling defects (`MC-1`…`MC-5`) | **5** | **0 by construction** | −5 |

**Why the five MC defects disappear by construction, not by patching:**

- `MC-1` (A14↔A17 mutual digest cycle) — A17 does not exist; N10's entries are leaf artifacts only.
- `MC-2` (A14 re-verified at C10 after A16 rewritten at C7c) — the baseline record is split by
  immutability timing: N11 is in `S` and frozen, N12 is in `E` and is never a manifest entry. The
  manifest is verified at T6, after N12 is written, and N12 was never in it.
- `MC-3` (producer-authored, unbound branch selector; unanchored A16) — the branch selector lives in N11,
  which **is** in the anchored set and **is** re-checked against `git cat-file -p S:<N11>`.
- `MC-4` (an undispositioned comment while two surfaces assert completeness) — this is a process defect of
  the remediation record, not of the architecture; the minimal design removes its object (the undefined
  `GENERATION_IDENTITY_COLLISION`, now the single generation-identity code) and requires no `NB`
  completeness claim.
- `MC-5` (a false recorded `PASS` on a step-binding check) — the minimal design has 7 stages and 15
  predicates; step-binding is a one-to-one mapping that is mechanically checkable in one line.

### 8.6 What the minimal architecture gives up, and whether each give-up is real

| Give-up | Real security/evidence loss? | Reasoning |
|---|---|---|
| A17 as a standalone anchor artifact | **No — documentation-structure only.** | Its five digest values are A14 entries and are verified directly against `git cat-file -p S:<path>`; the comparison is unchanged and more direct. |
| A12 `generation.json` as an artifact | **No — documentation-structure only.** | §5.5 already declares it non-load-bearing and `:501–504` already admits it has no consumer. `retry_of` survives as package metadata; generation A's failure remains historical via A16a's verbatim digest. |
| A6 environment provenance as its own artifact | **No — documentation-structure only.** | No §8 code is bound to it; its named "pin" is A7. R4/R8 already concede provenance mitigates rather than closes. Its bytes are retained as a section of N4. |
| A5 `render-inputs.json` as its own artifact | **No — documentation-structure only.** | Its content is a projection of N1 plus the recorded argv, both retained in N4/N1. Its purpose (defeating the R5 reconstruction trap) is served by the recorded argv and N4's projection section. |
| A8 `execution-source-identity.json` as its own artifact | **No — documentation-structure only.** | Near-total overlap with A7; the authority-required field name survives as a sub-field of N5. |
| A15 `entitlement-allowlist.json` as its own artifact | **No — documentation-structure only.** | §5.6 already places the same content in the manifest as a normative constant; both were committed in `S`. The allowlist remains declarable and, at Tier 1, fireable. |
| `C7a` / `C7c` as distinct numbered steps | **No — documentation-structure only**, subject to the caveat below. | Both evaluate predicate E4; the minimal design keeps **both evaluation points** (T3 pre-build, T6 post-build) and removes only the duplicated step numbering and the A17 indirection. |
| §5.4 steps 4 and 5 as controls | **No — documentation-structure only.** | The design states they cannot fail; C5/E2 already guards the condition they would detect. Retained as documented evidence of what was tested. |
| `BASELINE_ANCHOR_NOT_APPLIED` as a distinct code | **Yes — a reporting loss, not a decision loss.** | Flagged in §7.4 and rejected in §10.7. The gate rejects either way; the distinct code makes "B1 was applied" independently observable. |
| `PROVENANCE_INCOMPLETE` as a distinct code | **No.** | Presence check on a descriptive record; folded into `MANIFEST_INCOMPLETE`. |

**One caveat that is a requirement, not a give-up:** the minimal design's E4 must be evaluated at **both**
T3 and T6. If a reader collapses it to a single pre-build evaluation, the MB-5 mechanism (detecting a
post-build rewrite) is lost. That is why the stage list keeps T6's post-build evaluation explicit rather
than folding it into T3.

**And one genuine structural give-up to record honestly:** the minimal architecture has **no artifact whose
sole purpose is to carry the review apparatus** (the `E-*` evidence-correction rows, the `MB`/`NB`/`RD`
disposition tables, the §14 remediation history). Those are process records, not evidence nodes. The
minimal design does not forbid them, but it does not *require* them, and the measured evidence in
deliverable 6 is that requiring them is what produced 214 lines of self-referential review text and four of
the five open coupling defects.

---

## 9. Deliverable 6 — Complexity vs risk

### 9.1 Measured blocker flow across all four review generations

| Review wave | Frozen subject | Design lines | Verdict | Material blockers raised | Non-blocking raised | Source |
|---|---|---|---|---|---|---|
| Certification generation 1 | `958fc4f` | 580 | `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED` | **14 blocker-class rows** of 19 (`B-1/B4`, `B-2`, `B1`–`B5` from C3, `G-1`–`G-8`) | 5 hygiene/parked rows | design §14.1 `:1383–1402`; §12 `:1281–1285` |
| Certification generation 2 | `44c33c4` | 854 | **`NOT_CERTIFIED` ×3** | **11 union rows** (`R1`/`R2`/`R3` blockers) | — | §14.2 `:1404–1422`; §12 `:1287–1297` |
| Final certification (2026-09-20) | `7be6105` | 932 | `GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`; parent check `FAIL` | **7** (`MB-1`…`MB-7`) | **15** (`NB-1`…`NB-15`) | §12 `:1299–1315`; `.../final-certification/closeout.md` |
| Final recertification (2026-09-20/21) | `e241d4ee` — **same design blob as this lane's base** | 1 593 | **`NOT_CERTIFIED`**; `PRIOR_MB1_TO_MB7_CLOSURE = NOT_CONFIRMED`; `RD1_TO_RD7_CLOSURE = NOT_CONFIRMED` | **5 new** (`MC-1`…`MC-5`) | **7** (`NB-A`…`NB-G`) | `.../remediation-final-recertification/closeout.md:255–259` |

### 9.2 Defect density per line, and per remediation

```
$ for s in 958fc4f 44c33c4 7be6105 d38a1a3; do echo "$s $(git show $s:<design> | wc -l)"; done
```

| Metric | Gen 1 | Gen 2 | Final cert | Gen 3 (recertified) |
|---|---|---|---|---|
| Design lines at freeze | 580 | 854 | 932 | 1 593 |
| Material blockers raised against that freeze | 14 | 11 | 7 | 5 |
| **Material blockers per 1 000 lines** | **24.1** | **12.9** | **7.5** | **3.1** |
| Lines added by the remediation that preceded the freeze | 580 (creation) | +274 | +78 | **+661** |
| Prior blockers closed by that remediation | — | 14 | 11 | **5 of 7** (`MB-5` NOT CLOSED, `MB-6` PARTIALLY CLOSED) |
| **New material defects introduced by that remediation** | — | (gen-2 set: 11) | (`MB-1`…`MB-7`: 7) | **5** (`MC-1`…`MC-5`) |

### 9.3 Is the marginal guard reducing risk?

`EDITORIAL_INFERENCE`, grounded in the numbers above.

**Reading 1 — per line, yes.** Blocker density falls monotonically (24.1 → 12.9 → 7.5 → 3.1 per 1 000
lines). If the only metric were density, one would conclude the design is converging.

**Reading 2 — per remediation, no, and the slope is now negative.** The decisive number is not density but
**closure productivity**:

- Remediation generation 1 added 274 lines, closed 14 blockers, and the next wave found 11 more.
- Remediation generation 2 added 78 lines, closed 11 blockers, was never certified, and the next wave
  found 7 more.
- Remediation generation 3 added **661 lines** — the largest single remediation in the artifact's history
  (+857/−225 in `43c155e` alone, then +16 and +13) — closed **5 of 7** prior blockers (with `MB-4`'s class
  recurring, `MB-5` not closed, `MB-6` partially closed), and introduced **5 new material blockers**.

At generation 3 the marginal remediation closed roughly as many material blockers as it created. The
per-line density improvement is therefore an artefact of the denominator: lines were added faster than
defects.

**Reading 3 — the new defects are *inside* the old fixes, and that is the disqualifying signal.** This is
measured, not inferred:

| New defect | Located in the fix for | Evidence |
|---|---|---|
| `MC-1` A14↔A17 mutual digest cycle | the `MB-5` anchor mechanism (`A17` was created *by* the gen-2 remediation specifically to close `MB-5`) | `closeout.md:82–98`; A17 introduced at `7be6105` (§4.3 above) |
| `MC-2` manifest re-verified at C10 after A16 rewritten at C7c | the `MB-4` defect class, reintroduced by the `MB-5` two-commit lifecycle | `closeout.md:100–114` |
| `MC-3` producer-authored unbound `od_1_reading`; unanchored A16 | the `MB-6` fix (the retention/fail-closed rules and A16 itself) | `closeout.md:116–141`; A16 introduced at `7be6105` |
| `MC-4` undispositioned lane comment while asserting completeness | the `MB-1`/`MB-2` provenance-completeness fix | `closeout.md:143–155` |
| `MC-5` `NB-3` not closed and a false recorded `PASS` | the `NB-3` fix in the same remediation | `closeout.md:157–183` |

**All five new material defects are located in the remediation's own fixes.** A design whose defect
correction generates defects *of the same class it was correcting*, in the artifacts created to correct
them, has exhausted its textual slack. This is the strongest single piece of evidence in this memo, and it
is repository-measured.

**Corroborating cost signals (`MATCHED` from the recertification closeout):**

- Two of the four recertification lanes (`RC1`, `RC3`) were **rejected for write-scope violations** and
  respawned, i.e. 50 % of that wave's executor effort was consumed by process failure rather than review.
- The remediation's own new findings (`RD-1`…`RD-7`) were 7 additional self-discovered defects, and
  `RD-7` was the same unsatisfiable-self-reference class as `MB-1` — found by the parent *before commit*
  and still only **partially** closed at recertification (`MC-1` is the residual edge).
- 33 evidence corrections (`E-1`…`E-33`) were required across the three generations; `E-5`, `E-6` and
  `E-8` are corrections *of earlier corrections*.

### 9.4 Recommendation — when to stop patching and replace the architecture

Presented as analysis, not as an owner decision. `EDITORIAL_INFERENCE`.

**Criterion 1 — protocol budget.** The repository's own bound (`AGENTS.md` rule 41;
`SUBAGENT_LANE_PROTOCOL.md` §10.4) is two remediation generations after the initial discovery wave.
Generation 3 was the third. **The budget was already exhausted at the frozen base.** The correct verdict
under the repository's own rule is the task's `*_NEEDS_WORK`, not a fourth remediation.

**Criterion 2 — marginal productivity.** Stop when a remediation closes no more material blockers than it
introduces. Gen 3 closed 5 and introduced 5. **Met.**

**Criterion 3 — defect locality.** Stop when new material defects appear inside the fixes for the previous
generation's defects. All five `MC` defects satisfy this. **Met, and this is the criterion I weight most
heavily**, because it is the one that predicts that further patching will keep producing defects.

**Recommendation.** Do not open a remediation generation 4 under the current evidence-anchor architecture.
Replace the architecture with the deliverable-5 node/edge/stage set, which removes `MC-1`, `MC-2`, `MC-4`
and `MC-5` by construction and closes `MC-3` by moving the branch selector inside the frozen commit. Adopt
the gate that any future revision to this design **must not add a node or a failure code** without an
explicit owner authorization naming what it replaces.

Three qualifications I state so the recommendation is not over-read:

1. **Replacing the architecture is not replacing the decision.** `OD-1`…`OD-9` are orthogonal and all nine
   remain undecided (`.../remediation-final-recertification/closeout.md:283`). The minimal design requires
   the same nine decisions and takes none of them.
2. **`MC-3` is security-material and must not be deferred.** It lets a producer elect `OD-1(b)` and disable
   the design's only baseline-relative anti-widening predicate. Any replacement architecture must close it,
   and the A16 split in §5.3 is the mechanism.
3. **The design's factual findings are not in question.** The recertification independently confirmed the
   decisive measurements (`c6e5d058…` = 768 bytes stdout-only, `3a2c93d0…` renderer output, the structural
   serialization proof, the v2-receipt provenance chain, V1's absent host surface, the allowlist's absent
   implementation). The recommendation is about the *architecture that carries* those findings, not about
   their truth.

---

## 10. Deliverable 7 — Rejected simplifications

Each simplification below was considered and rejected. Each carries the property it would weaken and a
reconsideration trigger.

### 10.1 Drop B1 as redundant with generation-local byte reproducibility — **REJECTED**

Weakens **(c)** and **(e)**. The design states B1 is "**stronger** than generation-local byte
reproducibility, because it detects **baseline-relative read-path widening** … which generation-local
reproducibility cannot detect: a new generation could be perfectly reproducible from its own frozen inputs
while granting strictly broader read scope" (`:818–821`), with the 4-entry→8-entry case as the motivating
example. A widened-but-deterministic generation satisfies every generation-local byte proof.
**Trigger to reconsider:** only under `OD-1(b)`, and only via the explicit owner authorization + delta +
V2 already specified; never under `OD-1(a)`.

### 10.2 Replace byte identity with semantic/parsed equality as the anti-widening predicate — **REJECTED**

Weakens **(g)**. `parsed(A3) == parsed(A2)` is already a *supplement* in the design (`:746`, `:561`) and is
correct there; using it *for B1* would delete the byte predicate that the design's own structural proof
exists to defend (`:249–253`: `codesign` emits single-line `https://` DOCTYPE, `plistlib` emits multi-line
`http://`, so no renderer output can ever equal `c6e5d058…`). §5.8 states the rule directly: "No
semantic/category/key-set equivalence substituted for byte identity anywhere authority requires bytes"
(`:879–880`). **Trigger to reconsider:** only if the owner replaces Step D clause 1 with a value-level
predicate — which the design says "would duplicate B1 and constitute new architecture" (`:941–942`).

### 10.3 Drop V1 because it has no host surface today — **REJECTED**

Weakens **(f)**. V1 is the only mechanism that makes `C07`'s entitlement evidence verifier-derived rather
than caller-supplied (`:894–899`), and the design itself discloses that without it "the Stage-B security
claim stops being independently derived" (`:944–948`). Dropping it would canonise D-2 permanently.
**Trigger to reconsider:** only if the owner declines `OD-8` and explicitly accepts a producer-authored
`C07`, which §6 characterises as a security-predicate weakening, not a labelling change.

### 10.4 Merge A14 (frozen manifest) and A11 (attestation) into one manifest — **REJECTED**

Re-creates the `MB-4`/`MC-2` class. A14 must be immutable after the freeze (it is committed in `S` and
re-read from `S` at C7c, `:472`); A11 carries the post-build C7c result and `package_digests`
(`:469`). One artifact cannot be both frozen pre-build and authoritative post-build — that is precisely the
defect `MB-4` recorded and `MC-2` reintroduced. **Trigger to reconsider:** only if the post-build records
move into a commit after `E`, which adds a commit rather than removing a node.

### 10.5 Drop A16's branch-discriminator fields and derive the reading from `OD-1`'s owner record — **REJECTED**

Weakens **(c)** and **(d)**. `MC-3` shows the reading is currently producer-authored anyway, so making it
*derived* sounds like a simplification; but deriving it from an owner decision record that this design
explicitly does not take (`:1516`: "It does **not** decide `OD-1`") would make the design depend on a
decision it refuses to bind, and would leave the OD-1(a) case with no in-package evidence that B1 was
applied. **Trigger to reconsider:** if the owner records `OD-1` and the chosen branch is committed as an
anchored artifact independent of the generation package.

### 10.6 Collapse the two-commit lifecycle (`S`, `E`) into one commit — **REJECTED**

This is the pre-remediation shape that produced `MB-4` and `MB-5`. The design names the root cause:
"the **root cause shared by MB-4 and MB-5** is that the previous revision placed the generation's only
commit (`C12`) **after** the build, so it had nowhere immutable to fix a pre-build value" (`:635–638`).
**Trigger to reconsider:** if `stage-b-build-app.sh` gains a frozen-discovery passthrough **and** does not
write inside the tree (the Tier-1 item at `:962`), the pre-build anchor loses its object and a single
commit becomes viable.

### 10.7 Merge `BASELINE_ANCHOR_NOT_APPLIED` into `BASELINE_NOT_SATISFIED` — **REJECTED**

This is the one place where my own proposed merge loses something real (see §7.4). The gate decision is
identical (reject either way), but the *record* "B1 was never applied" is independently observable only
while the code exists separately, and `MC-3`'s abuse path is a "not applied" path. Keeping the code costs
one code (14 → 15) and preserves observability of the exact abuse `MC-3` describes.
**Trigger to reconsider:** if the A16 split (§5.3) makes "not applied" structurally impossible, because
then the anchored N11 declaration and the unanchored N12 result cannot disagree without failing E4/E7.

### 10.8 Drop C9a (`PINNED_ENTITLEMENT_ROOT_ABSENT`) because the renderer should fail on absent roots — **REJECTED**

Weakens the honesty property behind **(h)**-adjacent evidence. Finding 19 is measured: "`resolve()` is
non-strict in the renderer, so absent roots render as if present" (`:317`), and §5.8 forbids recording a
pinned-but-absent root as if present (`:882`). Until the renderer is strict, C9a is the only guard.
**Trigger to reconsider:** a Tier-1 strict-resolution change in the renderer, at which point C9a becomes
redundant with the renderer's own failure.

### 10.9 Delete §5.4 steps 4 and 5 outright as non-falsifiable — **REJECTED (partially)**

§5.4 step 5's own text says it "is retained as a **confirmation** whose narrow value is to fail if a future
renderer change introduced path-relative resolution" (`:529–532`). Deleting it would remove the only
recorded test that would catch that future regression, and the cost is two documented, admittedly
non-falsifiable steps. **Trigger to reconsider:** a renderer change that makes path-relative resolution
impossible by construction; then delete. Note this rejection is about *deletion* — §6.4 still recommends
demoting them from "controls" to "documented confirmations", which is what the design already did.

### 10.10 Replace the 25 remediation-added headings' content with a pointer to git history — **REJECTED**

This is the most aggressive simplification available and I reject it on **evidence-preservation** grounds,
not security grounds. §14.1 and §14.2 are preserved-as-history records of blockers that a future certifier
needs in order to understand why the current normative text reads as it does (e.g. `G-1`, `R3-B2`). The
frozen historical ledgers are explicitly not rewritten (`:1531–1536`), so removing the in-document record
would make those blockers reachable only by reading the design's diff history.
**Trigger to reconsider:** if the run ledgers become the canonical, certified home for the disposition of
every blocker, because then the design need not carry them. Until then, this is a documentation-structure
cost the design is right to pay.

---

## 11. Commands run (complete list)

```bash
# preflight
git -C <worktree> rev-parse HEAD ; git rev-parse --abbrev-ref HEAD ; git status --porcelain

# substrate identity
wc -l -c <design> ; git rev-parse HEAD:<design> ; sha256sum <design>
git log --follow --stat --oneline -- <design>

# growth per revision (s in 958fc4f 44c33c4 7be6105 43c155e fa172e0 d38a1a3 8e3ba69)
git rev-parse "$s:<design>" ; git show "$s:<design>" | wc -l ; git show "$s:<design>" | wc -c
git show "$s:<design>" > /tmp/rev_$s.md
grep -c '^## ' /tmp/rev_$s.md ; grep -c '^### ' /tmp/rev_$s.md ; grep -c '^#### ' /tmp/rev_$s.md
awk '/^## 8\./,/^## 9\./'     /tmp/rev_$s.md | grep -c '^|'                                  # §8 rows
awk '/^## 8\./,/^## 9\./'     /tmp/rev_$s.md | grep -oE '`[A-Z][A-Z0-9_]+`' | sort -u | wc -l  # codes
awk '/^### 5\.3/,/^### 5\.4/' /tmp/rev_$s.md | grep -oE '^\| A[0-9]+ ' | tr -d '| ' | sort -uV # artifacts
awk '/^### 5\.2/,/^### 5\.3/' /tmp/rev_$s.md | grep -oE '^\| C[0-9a-c]+ ' | sort -u | wc -l     # steps
comm -13 /tmp/c_<prev>.txt /tmp/c_<next>.txt        # code deltas between generations

# frozen-base measurements
sed -n '988,1015p' <design> | grep -c '^|' ; sed -n '988,1015p' <design> | grep -oE '`[A-Z][A-Z0-9_]+`' | sort -u
sed -n '990,1014p' <design> | grep -c '^|'
grep -n "GENERATION_IDENTITY_COLLISION" <design> ; grep -n "baseline_predicate_binding" <design>
grep -n "a17_anchor_ref" <design> ; grep -n "cannot fail\|cannot \*fail\*\|confirmation" <design>
grep -c '^| \*\*MB-' ; grep -c '^| NB-' ; grep -c '^| O-' ; grep -c '^| \*\*RD-' ; grep -c '^| E-'
awk '/^## 9\./,/^## 10\./' <design> | grep -c '^|' ; grep -c '^### OD-' <design>

# recertification identity
git rev-parse 8e3ba69:<design> ; git rev-parse e241d4ee:<design> ; git rev-parse d38a1a3:<design>
git merge-base --is-ancestor d38a1a3 e241d4ee ; git merge-base --is-ancestor e241d4ee 8e3ba69
git log --oneline d38a1a3..8e3ba69 -- <design>       # -> empty
grep -c '^### MC-' ; grep -c '^\- \*\*NB-' .../remediation-final-recertification/closeout.md

# protocol / policy
sed -n '/^### 10.4/,/^## 11/p' docs/architecture/SUBAGENT_LANE_PROTOCOL.md ; sed -n '179,183p' AGENTS.md
```

No live probe, no network/provider call, no model download, no dependency install, no build/sign execution,
no nested delegation.

---

## 12. Unresolved blockers / `NOT_OBSERVED`

| # | Item | Class |
|---|---|---|
| 1 | My own effective model/reasoning level. No runtime surface available to this lane reports it; recorded as a declared claim only. | `NOT_OBSERVED` |
| 2 | The byte-level facts about the still-present signed bundle (`c6e5d058…` = 768 bytes stdout-only; `3a2c93d0…` = 803-byte renderer output; the parsed-equal/raw-unequal relation). I did **not** re-measure these — that would require executing `codesign`/the renderer, which the lane contract prohibits. The values used are `MATCHED` from the design (`:461`, `:197–202`) and from the recertification closeout, which records them as independently reproduced. | `NOT_OBSERVED` in this lane |
| 3 | Whether `docs/agent-runs/run-20260920-gate0-recovery-evidence-architecture-reset/` exists elsewhere / whether another lane has already written into it. The lanes directory did not exist at the frozen base; I created only the directory. | partially `NOT_OBSERVED` |
| 4 | The full content of `docs/gates/gate0/COORDINATOR_STATE.md`. I read only the generation-naming and certification-outcome lines by targeted `grep`; I did not ingest the file. | bounded read, disclosed |
| 5 | Whether a fourth remediation generation has been opened since the frozen base `8e3ba69`. The base is the tip of this lane's branch; remote/branch advancement after spawn is out of my visibility. | `NOT_OBSERVED` |
| 6 | Whether the design's 29 failure codes are consumed by any runtime implementation. I did not search runtime code for these tokens; the design's own §7 Tier-0 table states none of them has a Tier-0 implementation, which I treat as the design's claim (`MATCHED`), not my measurement. | `NOT_OBSERVED` |

**No blocker prevents this memo.** The preflight passed and every deliverable is evidence-bound.

---

## 13. Verdict

**The recovery design has grown 580 → 1 593 lines (+175 %), 14 → 17 artifacts, 15 → 29 failure codes and
12 → 17 steps across three remediation generations while never removing a single code; its largest
remediation (+661 lines) closed 5 of 7 prior material blockers and introduced 5 new ones, all five located
inside the fixes for the previous generation's defects — so complexity is now the dominant defect source,
and the minimum-surface alternative (12 nodes / 15 predicates / 7 stages / 14 codes) satisfies every
required property (a)–(h), drops the A17 anchor whose A14↔A17 mutual digest cycle makes the design's own
pre-build commit uncreatable, and thereby makes 7 currently unreachable steps reachable again.**
