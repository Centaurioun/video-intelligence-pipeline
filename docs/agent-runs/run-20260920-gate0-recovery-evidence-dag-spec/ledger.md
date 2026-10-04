# Run ledger — `run-20260920-gate0-recovery-evidence-dag-spec`

**Ownership:** this ledger is main-agent-owned. Lane memos are lane-owned and appear under `lanes/`.
**Branch:** `controller/gate0/portfolio-v1`. **Canonical `main`:** `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (unmodified).

---

## 1. Task envelope

**Requested outcome.** Write the **formal architectural design spec** for the replacement Gate-0 recovery
evidence model — **Option B′**, the strict one-way evidence DAG — resolving the architecture review's four
open corrections (`C-1`…`C-4`), running four independent review lanes, applying at most one bounded
remediation pass, and returning a terminal disposition. **No implementation, no implementation plan, no
`writing-plans`, no code.**

**Governing skills invoked:** `brainstorming` (design translation, no `writing-plans`), `verification-before-completion`,
`dispatching-parallel-agents`, `video-intel-orchestrator` (routing + preflight).

**Allowed writes:** the new spec; this ledger; four reviewer memos; the spec-review closeout.
**Explicitly not written:** the historical recovery design, the architecture-reset review, the C²
specification, the revision-9 plan, `COORDINATOR_STATE.md`, runtime code, scripts, tests, schemas, macOS
code, canonical `main`.

## 2. Start-of-turn synchronization gate (`MAIN_AGENT_SYNC_PROTOCOL.md` §3)

| Item | Observed |
|---|---|
| Repository root | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` |
| Branch | `controller/gate0/portfolio-v1` |
| Local `HEAD` at start | `46c382acebd5f2101f9c246fb0cdc1cdee18c426` |
| `git fetch --prune origin` | executed; no error |
| `origin/controller/gate0/portfolio-v1` | `46c382acebd5f2101f9c246fb0cdc1cdee18c426` — **matches the expected controller SHA** |
| `origin/main` | `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — **matches the expected canonical main** |
| `git rev-list --left-right --count HEAD...origin/controller/...` | `0  0` (equal) |
| Tracked dirty state | none |
| Pre-existing untracked state (preserved, not staged) | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` |
| Preflight (`scripts/preflight.py --json`) | `ok: true`; `dirty_entries: 2713` (the untracked tree above); `merge_base_with_origin_main_local_tracking_ref: 805e1e555185c3bde97e7a2cfe2b8efd31718465` |
| Disposition | **start sync PASS — equal; proceed** |

## 3. Substrate read (repository evidence wins)

Read in full or in targeted depth this turn: `AGENTS.md`; `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`;
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`; the architecture-reset review (802 lines);
`docs/gates/gate0/COORDINATOR_STATE.md` (185 lines); `docs/architecture/CANONICAL_CONTRACTS.md` §5 and §1;
the historical recovery design (1593 lines, §5, §7, §8, §9, §10 OD-1/OD-8/OD-9, §15);
the C² specification revision 6 (§26–§28, §41–§43); the revision-9 plan (header, measured baseline table,
signing-identity discovery); and the six lane memos of the architecture-reset run. Three supplementary
read-only extraction lanes were used for LANE-B, LANE-C/LANE-E and LANE-D to preserve parent context; all
findings they returned were spot-checked by the parent against the memos and the repository bytes.

**Parent-measured facts independently re-derived this turn** (not accepted on trust):

| Measurement | Command | Observed |
|---|---|---|
| Renderer consumed field set | `read scripts/stage-b-render-entitlements.py` | reads `discovery["roots"]` for exactly 8 keys, plus `tool_dependency_roots`, `python_dependency_roots`, plus the output root; **never reads `signing`** |
| Discovery script writes a personal-data-bearing field | `read scripts/stage-b-discover-host.py:25–32` | `signing.common_name` is populated unconditionally from `security find-identity` |
| `docs/gate0/runs/**` not ignored | `git check-ignore -v docs/gate0/runs/` | exit 1 — **not** ignored |
| Historical design privacy tokens | `grep -nEio "redact\|PII\|privacy\|email\|minimis" <design>` | **no matches** |
| B1 constant presence | `grep -c c6e5d058 <design>` | 25 |
| Verifier v3 walk is a stub | `grep -n V3_CERTIFICATION_WALK_NOT_YET_WIRED scripts/verify-stage-b-sandbox.py` | `:453` |
| `ENTITLEMENT_ALLOWLIST_VIOLATION` unimplemented | `grep -rn ENTITLEMENT_ALLOWLIST_VIOLATION --include=*.py .` | no matches |
| `derive_stage_b_v3_verdict` test-only | `grep -rn derive_stage_b_v3_verdict --include=*.py .` | only `tests/gate0/unit/test_macos_stage_b_v3_*` |
| Verifier CLI has no app/bundle argument | `read scripts/verify-stage-b-sandbox.py:529–542` | confirmed |
| Build script re-discovers and re-renders before signing | `read scripts/stage-b-build-app.sh:11–12,19` | confirmed |

**Immutable authority blobs at the writing base** (all byte-unchanged by this turn):

```
1454b4649872905ef49d12191ddfaf6e96d0481d  docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
767746b1ab2720448776fe60de99630089ce0133  docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md
f0d070f6e34ca107c03c8cfd35b79b246110f4a0  docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md
f6b89017f61ffc5dce4e6b1f2fe9929b268b353f  docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
657b2e6cb469852c3f875a1656df1129efad8eee  docs/gates/gate0/COORDINATOR_STATE.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b  docs/architecture/CANONICAL_CONTRACTS.md
```

## 4. The four review corrections, resolved

| # | Resolution carried into the spec |
|---|---|
| `C-1` | **14 nodes / 9 stages**, stated correctly. All 14 entity identifiers retained. The review's `N6`/`N7` are genuinely merged into one stage `N5` (both are read-only evaluations of the same build output); the three result artifacts are ordered by three sub-stages, not by stages. No entity was renamed to hit a number. |
| `C-2` | Imposed `N6a` (`S11`) → `N6b` (`S12`) → `N6c` (`S10` last). `S10` digests `S8`, `S9`, `S11`, `S12`; excludes itself, any future package value, and `E`'s commit SHA. `S11`/`S12` must not digest `S10`. Edge direction proved by a strict ordinal argument (§4.3–§4.4), not asserted. |
| `C-3` | Raw host discovery is **not** a tracked Generation-B artifact and is **not** required as byte-exact package content. Replaced by `EFFECTIVE_RENDER_INPUT_SNAPSHOT` (`S1`), whose field set is the measured renderer read set. Generation B's renderer must consume the frozen snapshot directly ⇒ a **Tier-1 implementation phase is required before execution**; this is explicitly **not** a no-code Tier-0 generation. |
| `C-4` | Verifier-derived signed-bundle evidence is a **hard precondition**, checked at stage `N8` by `GENERATION_B_TIER1_GATE_UNMET`. Old Option C is no longer a competing architecture; it is the machine-enforcement prerequisite of B′. |

## 5. Spec-writing self-review (deterministic checks, main agent)

| Check | Method | Result |
|---|---|---|
| Placeholder scan | `grep -nEi "TBD\|TODO\|FIXME\|XXX\|WIP\|placeholder"` | only the self-referential `V-14` row; **no placeholders** |
| Node count | count `^\| \`S[0-9]+\` \|` rows | **14** |
| Stage count | count `^\| \*\*N[0-9]\*\* \|` rows in §4.1 | **9** |
| Predicate count | count `^\| \*\*P[0-9]` rows in §6 | **13** |
| Failure-code count | count code rows in §11.1 | **26** |
| Line count | `wc -l` | **663** (within the 500–800 target; ceiling 900) |

**A defect was found and fixed by this self-review before dispatch.** The first draft's §4.1 contained a
12-row stage table with an inline retraction, then a corrected 9-row table. That is exactly the `C-1`
class of error, and it was removed rather than explained: §4.1 now carries **one** 9-row table, with the
single genuine merge (`N5`) stated as a reason, not as an apology. `S6`'s conditionality, the sub-stage
identifiers (`N6a`–`N6c`) and the §3.4 counts were corrected in the same pass.

### 5.1 Parent-measured defects deferred to the single bounded remediation pass

These are **local/document** defects, not architectural ones. They are deliberately **not** fixed while
the four review lanes are reading the frozen candidate, so that all four lanes review one identical
state; they are fixed once, in the single remediation pass of §7, and the deterministic checks are
re-run afterwards.

| # | Defect | Evidence |
|---|---|---|
| `PX-1` | **§3.1's "Digest / identity home" column contradicts §4.2.** `S1`, `S2`, `S3`, `S4` are annotated "self-digest in `S10`", but §4.2 restricts `S10`'s digest set to `{S8, S9, S11, S12}`. Read literally, `S10` would digest four artifacts §4.2 forbids — and `S10` is created **last**, so the annotation would also be the future-reference defect `I-6` exists to forbid. | `grep -n "self-digest" <spec>` → lines 89–92 vs §4.2 |
| `PX-2` | **Stale sub-stage identifiers.** The `C-2` row, and `S10`/`S11`/`S12`'s "Created at" cells, use `N7a`/`N7b`/`N7c`; the stage is `N6`, so the identifiers are `N6a`/`N6b`/`N6c`. | `grep -n "N7[abc]" <spec>` → lines 73, 98, 99, 100 |
| `PX-3` | **§7.4's retention sentence over-reaches.** "Every digest recorded in `S5`…`S12` must resolve to a retained path" sweeps in `S5`, the external owner ruling, whose references are intentionally external under §7.4(B). The sentence must name the generation's own artifacts, not the owner artifacts. | §7.4 last bullet |
| `PX-4` | **§4.2's trailing paragraph is imprecise.** "`S10` may additionally carry `S7`'s **ancestor** commit SHA" should say `S7`'s **own** commit SHA is excluded while the pre-existing head `S0`'s commit SHA is an already-existing value that creates no edge. | §4.2 trailing paragraph |
| `PX-5` | **§11.1's heading declares the wrong code count.** The heading reads "(18 codes…)" while the table has 26 rows and §3.4 declares 26. | `grep -n "### 11.1"` → `18 codes` |
| `PX-6` | **§3.1's `S4` row over-declares a consumer.** `S4`'s "Consumed by" cell names `S2`, but `S4` is created at `N1` (ord 3) and `S2` at `N2` (ord 2); `S2` does not consume `S4`. This is the one *backward* edge R1 reports. The correct consumers are the sign boundary and `S11`. | `S4` row vs §4.3 ordinals |
| `PX-7` | **§3.1's `S2`↔`S3` relation is mis-stated in both directions.** `S3`'s cell names `S2` as a consumer ("output root") while `S3`'s own description claims the output root "**and its source**"; a source is not a value `S2` produces. `S2` consumes the output-root **value recorded in `S3`**, and `S3` does not consume `S2`. One-directional fix. | `S2`/`S3` rows |
| `PX-8` | **`S7`'s SHA recording is stated three incompatible ways.** §7.1 "No artifact records `S7`'s own commit SHA… in `S10` is **not** permitted"; §3.1 "no artifact records it"; §4.4 "`S10` may name `S7`'s SHA". The coherent rule is single-valued: no artifact **inside `S7`'s own tree** may record `S7`'s SHA; a **later** artifact (`S10`) may name it, because `ord(S7)=4 < 8`. | §3.1, §4.4, §7.1 |
| `PX-9` | **Dangling pointer.** §3.1's `S6` row cites "the verifier-computed delta predicate (§6.9)"; §6 has no subsections and the predicate is `P10`. | `S6` row |
| `PX-10` | **§4.3 lacks the same-ordinal independence rule.** `S1`/`S2`/`S3` share ord 2 and `S8`/`S9` share ord 5; §4.3's strict `<` makes any edge between same-ordinal nodes unrepresentable, which is correct but unstated. Add "nodes sharing an ordinal are mutually digest-independent". | §4.3 |
| `PX-11` | **"the complete order" caption vs `N8`'s placement.** §4.5 lists `N8` first while §4.1 says the lifecycle order is `N0 → … → N7`. Both readings are individually defensible; the caption should not claim a single total order over a stage that writes nothing. | §4.5 caption |



## 6. Lane register

**Frozen candidate for the review wave (all four lanes review this exact state):**

```
SPEC_PATH  docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
blob       1ac1cf5e3f6562c025f35d71713389154d96678d
sha256     58aedf2ba93af096d485c9f72592692d3a1756e13d015e618f462b4d4edda38a
lines      663
```

All four lanes are `REVIEW_ONLY`, dispatched at `deepseek-flash` / reasoning `high` per `AGENTS.md`
rule 21 (graph, authority, security and completeness review are `high`-class work), each with an explicit
write scope of exactly one memo path, and none permitted to commit. No lane edits the specification.
Concurrent writers never share a path.

| Lane | Scope | Memo path | Verdict | Blockers |
|---|---|---|---|---|
| R1 | graph / chronology / acyclicity | `lanes/R1-graph-chronology-acyclicity.md` | `R1_BLOCKED` (5 blockers) | **Union: 5 blockers — all independently re-derived by the parent and all confirmed. All five are local/document defects against the frozen candidate, not architectural failures.** The graph itself was confirmed acyclic (no cycle found); what failed was `I-1`'s *enforceability as written* because §3.1's consumption cells contradicted §4.3's ordinals. Mapped to `PX-2`, `PX-4`, `PX-5`, `PX-6`, `PX-7`, `PX-8`. |
| R2 | authority / owner-ruling / B1 | `lanes/R2-authority-owner-ruling-b1.md` | `R2_BLOCKED` (6 blockers) | See `U-6`…`U-11`, `U-15` |
| R3 | security / adversarial / verifier independence | `lanes/R3-security-verifier-independence.md` | `R3_BLOCKED` (5 blockers) | See `U-9`, `U-10`, `U-12`…`U-15` |
| R4 | privacy / minimality / historical-finding completeness | `lanes/R4-privacy-minimality-findings.md` | `R4_BLOCKED` (3 blockers) | See `U-16`…`U-19` |

**Union result: 19 blockers claimed across four lanes; 0 rejected; 19 accepted, collapsing to 15 distinct
generation-artifact defects plus 4 privacy/completeness defects after deduplication. All are local
specification-completeness or document defects. None is an architectural failure of Option B′.** The
digest DAG, the nine-stage model, the closed anchor set, the additive-package rule, the two-commit
lifecycle, the privacy model's intent and the byte/semantic discipline were all independently confirmed
sound. No lane found a cycle, and no lane found a guarantee that the architecture cannot carry.

**Why this is remediation and not `SPEC_NEEDS_ARCHITECTURE_RECONSIDERATION`.** Every one of the 19 is
closable inside the existing 14-node / 9-stage structure, by cell corrections, added predicates, added
failure codes, and normative statements — with no new node, no new stage and no new commit. The decisive
test in the task (`§19`: "if reviewers find a new architectural defect: STOP") therefore does not fire:
the reviewers found *incompleteness in the specification of* the architecture, not a defect *of* it. The
one candidate for an architectural reading — R2 `U-6`, a producer-owned node electing the owner ruling —
is closed by making the reference an **echo** of a verifier-enumerated uniquely-admissible ruling, which
*strengthens* `I-5` rather than changing the graph.

### 6.2 Adjudicated blocker union (parent, by evidence, not by vote)

| # | Defect | Raised by | Fix applied |
|---|---|---|---|
| `U-1` | §3.1's consumer cells contradict §4.3's ordinals (`S4`→`S2` backward edge; `S2`↔`S3` same-ordinal) | R1 B1 | consumer cells corrected; one direction only |
| `U-2` | `S7`'s SHA recording stated three incompatible ways | R1 B2 | one single-valued rule |
| `U-3` | Stale `N7a`/`N7b`/`N7c` sub-stage ids in §3.1 and §2.2 | R1 B3 | renamed to `N6a`–`N6c` |
| `U-4` | §11.1's heading says 18 codes; table has 26 | R1 B4, R2, R3, R4 | heading corrected |
| `U-5` | "`S7`'s ancestor commit SHA" is a forward reference | R1 B5 | names `S0`'s commit SHA |
| `U-6` | Producer-owned `S3` elects which ruling is `S5`; no authority ref, no candidate domain, no scope precedence, ambiguity codeless | R2 1 | `S3`'s reference becomes an **echo**; verifier enumerates the candidate domain and requires exactly one admissible ruling, else fail closed (`OWNER_RULING_AMBIGUOUS`) |
| `U-7` | Branch selection triplicated with no coherence predicate; `P1`'s "decision token" ambiguous | R2 2 | `P1` names `od_1_reading`; new coherence predicate `P14` |
| `U-8` | Expired/revoked triggers have no field, instant, consumer, or code | R2 3 | `decision` added to the field table; new `P15`; `OWNER_RULING_NOT_EFFECTIVE` |
| `U-9` | `P5` replay protection has no consumption record and no code | R2 4, R3 5(b) | consumption record defined in `S10`; `OWNER_RULING_ALREADY_CONSUMED` |
| `U-10` | `OD-1(b)`'s compensating allowlist closure is a "may", undefined, unbound, codeless | R2 5, R3 2 | normative predicate `P16` + `ENTITLEMENT_ALLOWLIST_VIOLATION`; the "may" deleted |
| `U-11` | `OPEN-B2` effectively decided in the weaker direction | R2 6 | `STANDING` forbidden until the owner decides `OPEN-B2`; recorded as a §12.2 precondition |
| `U-12` | `S8`/`S9` not bound to the artifact actually built | R3 1 | measured path derived from `S3`/`N4`, never a CLI argument; new binding predicate |
| `U-13` | `N8` is not mechanically checkable | R3 3 | per-item check table with command and expected result |
| `U-14` | Retention audit weakened; "retained" undefined; two-branch rule dropped | R3 4 | two-branch rule restored with the resolution check |
| `U-15` | `I-10` violations: unconsumed `authority`/`applicable_spec`/`applicable_plan`; `P5`/`P12` codeless; "namespace reuse" is the second identity concept | R2, R3 5, R4 B3 | fields consumed by `P17`; codes named; one identity term |
| `U-16` | `S1`'s raw-discovery digest defeats §10.3, has no key/algorithm/consumer, collides with §7.4/`P11` | R4 B1 | field **deleted**; §10.3 states no raw-discovery digest appears in any tracked artifact |
| `U-17` | The `OD-C1` field class is not excluded: `SIGNING_IDENTITY_DRIFT` consumes a human-readable leaf CN from `S4` | R4 B2 | signing-identity values become derived opaque values; explicit prohibition; `P18` evaluates the drift check |
| `U-18` | §14.1's `N-12` disposition is asserted, not structural | R4 B3 (=`U-15`) | one identity term + one named code |
| `U-19` | `MC-4`/`RC-D` cite an instrument §13 lacks; `V-9` is an `MC-5`-shaped blanket claim; §10.2's write-root row unnamed | R4 N2–N4 | set-difference instrument added as `V-18`; `V-9` becomes a check; `roots.output` named |

### 6.1 R1 blocker adjudication (parent, by evidence)

| R1 blocker | Parent re-derivation | Disposition |
|---|---|---|
| `B1` — `I-1` falsified by `S4`→`S2` and `S2`↔`S3` at equal ordinal | **CONFIRMED.** `grep` of §3.1's consumer cells against §4.3's ordinals reproduces it exactly; `S4`(ord 3) cannot be consumed by `S2`(ord 2), and no digest edge may join two ord-2 nodes. | **ACCEPTED** → `PX-6`, `PX-7` |
| `B2` — three incompatible statements about recording `S7`'s SHA | **CONFIRMED.** All three sentences exist as quoted. | **ACCEPTED** → `PX-8` |
| `B3` — stale `N7a`/`N7b`/`N7c` make §3.1's "Created at" cells a future reference | **CONFIRMED.** `N7` is the `S13` package stage, so the literal mapping is a future-reference defect. | **ACCEPTED** → `PX-2` |
| `B4` — §11.1 heading says 18 codes, table has 26 | **CONFIRMED** by direct read. | **ACCEPTED** → `PX-5` |
| `B5` — "`S7`'s ancestor commit SHA" is an `I-6` violation as written | **CONFIRMED.** Before `S7` exists it has no ancestor; the only pre-existing commit is `S0`(ord 0). | **ACCEPTED** → `PX-4` |

R1's eleven non-blocking comments were also reviewed: comments 1–4 (the `C-2` sub-order is a genuine
proof of the reverse direction; `I-4` holds; `S6`'s conditionality changes no ordinal; no hidden `S5`/`S6`
backward edge) are **accepted as confirmations** of properties the spec asserts. Comments 5 (`PX-10`),
7 (`PX-9`), 8 (predicate/ownership scope — forwarded to R2's scope and addressed via `V-6`), 9 and 11
(`NOT_OBSERVED` disclosures) are **accepted**; comment 10 is the correct diagnosis of this class of
defect and is recorded here as such.


**Union rule.** Findings are unioned **by evidence**, never by vote. Every blocker claimed by any lane is
re-derived by the parent from the specification text and repository bytes before it is accepted,
rejected, or parked.

## 7. Remediation budget

One bounded draft-remediation pass was used. Every local/document defect found by the parent's own
pre-review and by all four lanes was fixed **once**, in a single consolidated pass, and the
deterministic checks were re-run afterwards. **No second remediation generation was opened.** A new
architectural defect would have stopped the turn with `SPEC_NEEDS_ARCHITECTURE_RECONSIDERATION`; none
was found, so that verdict does not fire.

**Answer to the "architecture failed?" test.** The reviewers' 19 blockers are incompleteness in the
*specification of* the architecture — undefined resolution domains, missing coherence and effectiveness
predicates, a missing consumption record, a codeless identity concept, an unnamed retention rule, an
unevaluable gate, and four privacy/completeness gaps — not defects *of* the 14-node/9-stage DAG. Each is
closable by a cell correction, an added predicate, an added failure code, or a normative sentence, with
**no new node, no new stage, and no new commit**. The one blocker with an architectural reading, R2's
producer-elected ruling, is closed by demoting the generation's reference to an **echo** of a
verifier-enumerated uniquely-admissible ruling — a *strengthening* of `I-5`, not a change to the graph.

### 7.1 Remediation record (frozen candidate → final)

| Item | Frozen candidate | Final |
|---|---|---|
| Spec blob | `1ac1cf5e3f6562c025f35d71713389154d96678d` | `33278b3b60f2a918cf8143a41503a16d08d0e675` |
| Spec sha256 | `58aedf2ba93af096d485c9f72592692d3a1756e13d015e618f462b4d4edda38a` | `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` |
| Lines | 663 | 774 (within §15's 500–800 target; ceiling 900) | 
| Nodes | 14 (declared) | 14 (declared and counted) |
| Stages | 9 (declared) | 9 (declared and counted) |
| Predicates | 13 | **19** (`P1`…`P19`) |
| Failure codes | 26 | **31** |
| Indexed invariants | 11 | 11 |
| Verification checks | 17 | **23** (`V-1`…`V-23`) |

**What the remediation added, and why each addition is load-bearing rather than creep.** `P14` (branch
coherence) and `P15` (effectiveness) close `U-7`/`U-8`; `P16` (normative `OD-1(b)` key closure)
closes `U-10`; `P17` (applicability/authority consumption) closes `U-15`; `P18` (derived-value
signing-identity drift) closes `U-17`; `P19` (anchored-digest recording) closes `U-1`'s digest-home half.
Five new codes (`OWNER_RULING_AMBIGUOUS`, `OWNER_RULING_NOT_EFFECTIVE`,
`OWNER_RULING_ALREADY_CONSUMED`, `GENERATION_IDENTITY_COLLISION`, `ENTITLEMENT_ALLOWLIST_VIOLATION`)
exist because each names a fail-closed condition that previously had none. `GENERATION_IDENTITY_COLLISION`
*gains* a definition this time rather than losing one. No code names a condition that duplicates another.

### 7.2 Deterministic re-verification after remediation

| Check | Result |
|---|---|
| Node count 14 | PASS (row count) |
| Stage count 9 | PASS (row count) |
| Predicate count 19 = declared | PASS (row count) |
| Failure-code count 31 = declared, = §3.4 | PASS (row count) |
| Verification-check count 23 = declared | PASS (row count) |
| Invariant count 11 = declared | PASS (row count) |
| Sub-stage order `S11` → `S12` → `S10`, no reverse edge | PASS |
| Consumption-cell vs ordinal (`V-4`) | PASS — the `S4`→`S2` backward edge and the `S2`↔`S3` same-ordinal pair are removed; `S3` no longer consumes `S2`, and `S4` is no longer consumed by `S2` |
| Self-reference / future-reference | PASS — no artifact inside `S7`'s tree names `S7`'s SHA; `S10` excludes itself and `S13`'s SHA |
| Placeholder scan | PASS — none |
| Stale identifier scan (`N7a`/`N7b`/`N7c`, "18 codes", "26 codes", "13 predicates", "§6.9") | PASS — none remain |
| False single-stage invariant scan | PASS — none asserted; §11.2 explicitly disclaims it |
| Privacy scan (email address, private key, team identifier, personal common name) | PASS — none present; §10.4 states the prohibition |
| Raw-discovery prohibition | PASS — §10.3 forbids any digest, copy, or fingerprint in any tracked artifact |
| `B1 mandatory` under the default | PASS — `P2` trigger list now covers all 12 conditions |
| **Line/scope budget** | **774 lines — no ceiling justification required** |



## 8. Spec-review closeout

**Disposition: `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_NEEDS_WORK`.**

Rationale, stated plainly. The specification is complete and internally coherent **after** remediation,
and no reviewer found an architectural defect. But the terminal disposition must reflect what was
actually observed: **four independent lanes returned `BLOCKED`, 19 blockers were accepted, and the
remediated text has not been re-reviewed by any independent lane.** Per `AGENTS.md` rule 40 and the
task's §19 single-pass budget, no second reviewer wave was opened, so the honest verdict is
`NEEDS_WORK` rather than `READY_FOR_PLAN_REVIEW`. Claiming readiness on unreviewed remediation text is
exactly the false-`PASS` class (`MC-5`) this specification exists to eliminate.

**What this disposition does and does not mean.**
- It means: the design direction is sound, the architecture is confirmed, the spec is now complete
  against every blocker raised, and an independent review of the **final** text is the next required step.
- It does **not** mean: the architecture must be reconsidered (`SPEC_NEEDS_ARCHITECTURE_RECONSIDERATION`
  does not fire), and it does **not** mean the spec is unusable — the frozen candidate and its four
  memos make every change auditable.
- Nothing here is a certification, and no runtime `PASS` is claimed anywhere.

**Lane verdicts (final):**

| Lane | Verdict on the frozen candidate | Blockers | Parent disposition |
|---|---|---|---|
| R1 | `R1_BLOCKED` | 5 | All 5 ACCEPTED and fixed |
| R2 | `R2_BLOCKED` | 6 | All 6 ACCEPTED and fixed |
| R3 | `R3_BLOCKED` | 5 | All 5 ACCEPTED and fixed |
| R4 | `R4_BLOCKED` | 3 | All 3 ACCEPTED and fixed |

**Lane-write-scope verification (parent).** Each lane wrote exactly one file and nothing else: R1
`lanes/R1-graph-chronology-acyclicity.md`, R2 `lanes/R2-authority-owner-ruling-b1.md`, R3
`lanes/R3-security-verifier-independence.md`, R4 `lanes/R4-privacy-minimality-findings.md`. No lane ran
`git add`, `git commit`, or `git push`; no lane edited the specification; the spec's identity was
re-verified by R4 after its own write. The four memos are committed by the parent, not by the lanes.

## 9. Write-boundary and non-activity attestation

| Surface | Status | Basis |
|---|---|---|
| New formal design spec | **CREATED** | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` |
| New spec-writing run ledger | **CREATED** | this file |
| Four reviewer memos | **CREATED** | `lanes/R1…R4` |
| Spec-review closeout | **CREATED** | §8 of this ledger |
| Historical recovery design | **UNCHANGED** | blob `1454b464…` at the writing base and at this turn's head |
| Architecture-reset review | **UNCHANGED** | blob `767746b1…` |
| C² specification revision 6 | **UNCHANGED** | blob `f0d070f6…`; `SPEC_CHANGE_TO_C2_PERFORMED = NO` |
| Frozen revision-9 implementation plan | **UNCHANGED** | blob `f6b89017…` |
| `COORDINATOR_STATE.md` | **UNCHANGED** | blob `657b2e6c…` |
| `CANONICAL_CONTRACTS.md` | **UNCHANGED** | blob `c0b665d7…` |
| Runtime code, scripts, tests, schemas, macOS code | **UNCHANGED** | `RUNTIME_CODE_CHANGED = NO` |
| Canonical `main` | **UNCHANGED** | `e551bec3…`; `CANONICAL_MAIN_CHANGED = NO` |
| `LIVE_PROBE_EXECUTED` | **NO** | no build, sign, renderer, discovery, `codesign`, or probe was run |
| `NETWORK_PROVIDER_ACTIVITY` | **NO** | no provider/cloud inference or transport; no hostname attempt |
| `MODEL_DOWNLOAD` | **NO** | — |
| `DEPENDENCY_INSTALL` | **NO** | — |
| `PROTECTED_MEDIA_TOUCHED` | **NO** | — |
| `IMPLEMENTATION_AUTHORIZED` | **NO** | — |
| `PLAN_WRITTEN` | **NO** | `writing-plans` was not invoked |
| Owner decisions taken | **NONE** | `OD-1`…`OD-9`, `OPEN-B1`…`OPEN-B7` remain undecided; `OD-C1` resolved only at the architectural-policy level |

## 10. End-of-turn synchronization

| Item | Observed |
|---|---|
| Start boundary | `HEAD == origin/controller/gate0/portfolio-v1 == 46c382acebd5f2101f9c246fb0cdc1cdee18c426`; `origin/main == e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` — **both matched the expected SHAs** |
| Commit created | `a90ab35d2ade78c4e9b2df57837d40f364dee3ef` — exactly 6 paths staged, all authorized; no path outside the write boundary |
| Pre-push fetch | executed; remote was a strict ancestor of `HEAD`; `git merge-base --is-ancestor origin/controller/... HEAD` → `FAST_FORWARD_SAFE` |
| Push | `git push origin controller/gate0/portfolio-v1` — non-force; `46c382a..a90ab35`; exit 0 |
| Post-push fetch/compare | local `HEAD` == `origin/controller/gate0/portfolio-v1` == `a90ab35d…` → **`CONTROLLER_SYNCED`** |
| Canonical `main` | local == `origin/main` == `e551bec3…` → **`MAIN_UNCHANGED_AND_SYNCED`** |
| Pre-push verifier | `bash scripts/verify-workspace.sh` → `PASS` on **`high-confidence secret scan has no tracked-file matches`**; 3 `FAIL`s, all pre-existing and causally unrelated (documented baseline: `local branch is not main`; `reference-pack source/map integrity check failed`; `prototype .env.local is absent or not ignored`) |
| Pushed-state verifier | `bash scripts/verify-workspace.sh --require-pushed` → same 3 pre-existing `FAIL`s; secret scan `PASS`; remote-main check `PASS` |
| Pre-existing untracked state | `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/` preserved and **not** staged |
| `END_SYNC_STATUS` | **`SYNCED`** |

**Final identities.**

```
BASE_SHA                 46c382acebd5f2101f9c246fb0cdc1cdee18c426
CURRENT_CONTROLLER_SHA   a90ab35d2ade78c4e9b2df57837d40f364dee3ef
CURRENT_MAIN_SHA         e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
SPEC_PATH                docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
SPEC_BLOB                33278b3b60f2a918cf8143a41503a16d08d0e675
SPEC_SHA256              ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42
SPEC_LINE_COUNT          774
```


