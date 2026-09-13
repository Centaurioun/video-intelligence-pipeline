# Run ledger — G3-WP1 synthetic temporal / edit-QC architecture freeze

**Run ID:** `run-20260913-gate3-wp1-architecture`
**Gate:** GATE 3 — EDITING / QC (only)
**Ledger ownership:** Gate-3 root controller (main-agent-owned; lane memos are child-owned)
**Status:** `IN_PROGRESS` → terminates at `GOAL_NEEDS_ARCHITECTURE_REVIEW`

---

## 1. Authority binding (verified this run)

**SHA bookkeeping (kept distinct per `STATE_MAINTENANCE_PROTOCOL.md` §5 — never conflate these):**

| Role | SHA | Note |
| --- | --- | --- |
| **Handoff-verified base** (the tree all work was bound to) | `1d3a89bb21d9a3785458c80e10667e8e46e647cb` | matched the handoff expectation exactly |
| **Run output head** (this run's durable artifact commit) | `f571e53ee3eaeacba87e492c773c08a370f30bb6` | pushed non-force; remote equality verified |
| Certified candidate | *n/a* | no substantive execution/certification ran in this run |
| Canonical `origin/main` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | **unchanged** by this run |

All substantive reading, evidence collection and lane work was performed against the **handoff-verified
base** `1d3a89b`. The run output head `f571e53` adds only this run's documentation artifacts; **no
substantive verification ran on `f571e53`**, and no claim in this ledger should be read as certified at
the later bookkeeping SHA.

| Binding | Value | Verification |
| --- | --- | --- |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` | `pwd`, `git rev-parse --show-toplevel` |
| Controller branch | `controller/gate3/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| Gate-3 controller head at handoff | `1d3a89bb21d9a3785458c80e10667e8e46e647cb` | matches handoff expectation exactly |
| Remote controller ref at handoff | `origin/controller/gate3/portfolio-v1` = same SHA | local `HEAD` == origin tracking ref (no unpushed divergence) |
| Canonical `origin/main` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | matches handoff expectation exactly |
| Merge base (main ↔ controller branch) | `2d9981c1de62b77df6b095aadbc72439a86356a3` | at handoff the controller branch was 2 ahead / 10 behind `origin/main` (3 ahead after this run's commit) |
| Canonical-contract blob | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | `docs/architecture/CANONICAL_CONTRACTS.md`; **identical** at the controller head and `origin/main` |

Handoff expectation matched exactly on every binding, so the handoff was **not** stale and no
re-anchoring was performed.

### 1.1 Governing-document location note

Three documents named by the Gate-3 controller prompt exist **only on canonical `origin/main`**,
not in the Gate-3 controller branch tree (the branch was cut 10 commits behind main):

- `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md`
- `docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`
- `docs/portfolio/portfolio-v1/resource-policy-v2.yaml`

This is consistent with `docs/gates/gate3/COORDINATOR_STATE.md` line 17–18, which explicitly
binds those two portfolio documents to canonical `origin/main` paths. They were read from
`origin/main` for this run. No branch merge/rebase was performed.

---

## 2. Capability preflight

| # | Required capability | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Correct active worktree | `VERIFIED` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate3` |
| 2 | Correct controller branch | `VERIFIED` | `controller/gate3/portfolio-v1` |
| 3 | Current `origin/main` + controller heads | `VERIFIED` | `git fetch --prune origin`; SHAs above |
| 4 | No concurrent writer controller | `NO_CONCURRENT_WRITER_DETECTED` — **a detection, not a proof** | Observed at the preflight instant: no `index.lock`/ref lock anywhere in the common git dir; `HEAD` == origin tracking ref; tracked tree clean (only pre-existing untracked `.agents/`). An instantaneous lock check **cannot** establish the absence of a concurrent writer, so this is recorded as a detection at a named instant rather than a verified property. Codex desktop processes were running but held no lock and had produced no branch divergence. Every SHA movement observed later in this run was **this run's own commits**, not a competing writer. |
| 5 | Durable Goal capability | `VERIFIED` | `goal-b7f7df7f-427f-4cc8-a781-4648e994021f` created, `activation: armed` |
| 6 | Goal-round continuation | `AVAILABLE` (not required this run) | composition exposes `max_goal_rounds`; run deliberately stops at architecture review |
| 7 | Subagent delegation backend | `VERIFIED` | `subagent` tool; 6 separate-context read-only children dispatched |
| 8 | Repository/shell/file capability | `VERIFIED` | git 2.55.0, python3 3.14.7, ffmpeg/ffprobe 9.0.1, jq 1.8.2 present |
| 9 | Portfolio resource limits / heavy lease | `READ`, lease **not consumed** | `resource-policy-v2.yaml`; no FFmpeg/model execution performed this run. An idle `ollama serve` process was observed but not used. |

**Delegation model-verification limitation (recorded, not fabricated):** AGENTS.md rule 21's
"Luna Medium" model policy is written for **Codex** subagents. Harness children inherit the
Harness composition and the `subagent` tool exposes no model/effort override, so the children's
effective model/reasoning is `NOT_VERIFIABLE_FROM_HARNESS_TOOL_SURFACE`. The direct user
authority for this run explicitly authorizes Harness subagent delegation
(`DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md` §Subagent operating rules), so delegation proceeded
with the limitation recorded rather than a fictional conformance claim.

---

## 3. Verified Gate-3 state

- Maturity: **`M1_CONTRACTED`** — independently re-verified, not assumed.
  Defined/declared at `docs/gates/gate3/COORDINATOR_STATE.md:13` and
  `docs/project/00_PROJECT_CHARTER.md:98`.
- Protected-media editing/export: **`NOT_OBSERVED` and NOT AUTHORIZED**
  (`docs/gates/gate3/COORDINATOR_STATE.md:14,25`; canonical handoff §4 Gate 3).
- No Gate promotion has occurred; no promotion is claimed or performed by this run.

### 3.1 Load-bearing finding: the maturity ladder is DEFINED-BUT-NOT-ADOPTED

`docs/project/00_PROJECT_CHARTER.md` §4 (lines 93–102) **enumerates** the maturity state names
`M0_NOT_STARTED`, `M1_CONTRACTED`, `M2_SCAFFOLDED`, `M3_SYNTHETIC_READY`,
`M4_OUTCOME_GATED_READY`, `M5_GATE_EVIDENCE_COMPLETE`.

A full-tree grep at controller `HEAD` **and** `origin/main` shows those tokens appear **only** in that
enumeration, with `M3_SYNTHETIC_READY` used many times but always **for Gate 0** and never defined there.

**However — independently verified by the controller after an early correction from lane F — a semantic
definition of the ladder does exist on two unmerged planning refs**, not on canonical `main`:

- `origin/planning/continuous-parallelism-v1` @ `911045d9492edb085a13fe3188b0a84bfe2c6d4d`
- `planning/superpowers-orchestration-v2` @ `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299` (local)

`docs/plans/2026-09-12-project-wide-continuous-parallelism-roadmap.md` §3 "Maturity model" (lines 48–56)
defines all six states:

| State | Meaning |
| --- | --- |
| `M0_NOT_STARTED` | no accepted work |
| `M1_CONTRACTED` | question, interfaces, authority, success/failure rules frozen |
| `M2_SCAFFOLDED` | provider-neutral/local skeletons, fake seams, fixtures, test harnesses exist |
| `M3_SYNTHETIC_READY` | reversible synthetic implementation and deterministic tests pass |
| `M4_OUTCOME_GATED_READY` | all preparatory work complete; only predecessor evidence/promotion decision blocks execution |
| `M5_GATE_EVIDENCE_COMPLETE` | actual gate question executed/validated under its governing protocol |

A **Gate-3-specific packet catalog** also exists at
`docs/plans/2026-09-12-gate-controller-task-catalog.md` §"Gate 3 Controller — Editing / QC" (lines 193–231):
`G3-00` candidate-to-edit typed contract (`M1_CONTRACTED`); `G3-10` synthetic source-native
timing/refinement fixtures (`M2`/`M3` when authorized); `G3-20` human editorial decision records;
`G3-30` edit-plan/timeline interchange contract (OTIO/Premiere/FFmpeg remain candidates, not frozen
winners); `G3-40` render/QC acceptance harness; `G3-50` synthetic editing round-trip certification
(`M3` or `M4`); `G3-60` real-media editing/export execution — **BLOCKED until separately authorized**.

**Why this is still not Gate-3 authority:**

1. Both documents self-declare as drafts — roadmap: "**Status:** DRAFT / future orchestration plan. …
   It does not authorize Gate 1–3 implementation"; catalog: "**Status:** planning-only task
   decomposition. No Gate 1–3 execution authorization is created by this document."
2. Neither ref is an ancestor of `origin/main` (both `git merge-base --is-ancestor` = NO; verified).
3. `docs/INDEX.md`: "A planning-branch document is not execution authorization merely because it exists."
4. `docs/project/STATE_MAINTENANCE_PROTOCOL.md` §6: "A planning-branch conclusion does not become
   current execution authority merely because it exists."
5. The catalog itself requires each packet to be reconciled against canonical state before becoming an
   issue/Goal, so the criteria are logical but not yet acceptance-testable.

**Net effect:** the ladder is **DEFINED-BUT-NOT-ADOPTED**, not undefined. A `PROPOSED_DESIGN` may adopt the
one-line semantic definitions verbatim (with planning provenance cited), but the **testable** Gate-3
M2/M3 acceptance criteria still must be proposed and explicitly human-approved. This is reported as an
unresolved decision, not silently invented.

### 3.2 M3 precedent found (Gate-0, for evidence *shape* only)

`docs/gate0/implementation-receipt.md` shows how Gate 0 justified `M3_SYNTHETIC_READY`:
bounded authorized synthetic implementation, deterministic fixture oracles, a synthetic verifier
with explicit flags, an exact persisted-artifact count, recorded reproducibility commands, a
`CERTIFIED_CANDIDATE_SHA`, and explicit `NOT_OBSERVED` for all real runtime behavior.
This precedent informs the *shape* of a Gate-3 M3 claim. It grants no Gate-3 authority and is
not an interface to depend on.

---

## 4. Verified prior art directly relevant to Gate-3 temporal design

`src/gate0/temporal.py` (152 lines) and `src/gate0/adapters/decoder.py` (46 lines) already
implement, at synthetic maturity:

- exact rational time with gcd normalisation — `Rational(numerator, denominator)`;
- non-zero/negative presentation origin normalisation — `normalized_pts(raw, origin, tb_num, tb_den)`;
- a literal half-open window predicate that explicitly does not round;
- presentation-order sampling with `dts_ticks`/`decoder_ordinal`/`presentation_order`/
  `frame_index`/`source_frame_identity` kept distinct;
- fail-closed handling for `MIXED_TIME_BASE` and `MISSING_TIE_EVIDENCE`;
- duplicate-source-frame detection (`REPEATED_SOURCE_FRAME`).

`tests/gate0/fixtures/catalog.json` already defines exactly **seven** synthetic temporal fixtures
covering CFR, VFR + non-unit timebase, non-zero/negative PTS origin, duplicate PTS, missing PTS,
equal-PTS decoder-order tie, and half-open end boundary.

**Critical limitation verified:** those fixtures are *checked-in JSON metadata*
(`codec_container: "synthetic-decoder/raw"`) consumed by a `SyntheticDecoder` seam. There is
**no real ffprobe/decode path anywhere in `src/gate0`** — `tests/gate0/media/test_ffprobe_adapter.py`
tests the `SyntheticDecoder`, not FFmpeg. The Gate-0 receipt confirms
"real decoder/media behavior remains `NOT_OBSERVED`".

Consequence: Gate 3 has no existing real-bytes measurement path to inherit. Whether
`M3_SYNTHETIC_READY` for Gate 3 requires real locally-generated synthetic media bytes (so that
`source_pts`/`source_frame` can be `MEASURED` "against named bytes/stream" per
`CANONICAL_CONTRACTS.md` §2) or whether checked-in metadata oracles suffice is a **material
architecture fork** and is escalated, not decided.

---

## 5. Baseline repository-health finding (pre-existing, not caused by this run)

`bash scripts/verify-workspace.sh` exits with **3 failures** at the Gate-3 controller head.
`git status --porcelain` showed only the pre-existing untracked `.agents/` skill install, and
`scripts/verify-workspace.sh` is byte-identical on `origin/main` (no diff), so **none of these
were caused by this run**:

1. `FAIL local branch is not main` — inherent: this is a Gate controller branch, and the script
   is the canonical-`main` verifier.
2. `FAIL reference-pack source/map integrity check failed` — `python3 scripts/build-reference-pack.py
   --check` reports `copied=0 verified=0 failed=132`, entirely because `external/` is not
   materialized in this worktree. AGENTS.md rule 3 in fact directs reading `reference-pack/`
   before `external/`.
3. `FAIL prototype .env.local is absent or not ignored` — the check requires
   `prototypes/google-video-analyzer/.env.local` to *exist* and be ignored; the file is absent.

The secret scan and all tracked-file/credential checks **PASS**. This is reported as an
observation for the human owner; no attempt was made to "fix" it, because doing so would be
outside Gate-3 scope and could touch canonical/admin surfaces.

---

## 6. Frontier decision

The Gate-3 substantive frontier authorized for this run is exactly one work package:
**G3-WP1 — synthetic temporal / edit-QC architecture freeze**, an architecture-only task under the
Superpowers brainstorming approval gate. No implementation, no scaffolding, no production schemas,
no execution plan. The run terminates at `GOAL_NEEDS_ARCHITECTURE_REVIEW`.

No other Gate-3 work package was executed or planned.

---

## 7. Lane dispositions

All six lanes were **READ-ONLY** and ran as separate-context children bound to the exact SHAs in §1.
The controller independently re-verified every load-bearing claim before integration. **Lane consensus was
not treated as verification.**

| Lane | Question | Memo | Disposition | Controller verification performed |
| --- | --- | --- | --- | --- |
| A | Temporal model | `lanes/a-temporal-model.md` | `INTEGRATED` | §4 envelope slots re-read from `CANONICAL_CONTRACTS.md`; the "no contract change required" claim checked against §4 field list |
| B | Synthetic fixture matrix | `lanes/b-fixture-matrix.md` | `INTEGRATED` | Gate-0 fixture pattern (`catalog.json`, `SyntheticDecoder`, absence of a real ffprobe path) independently confirmed; `.gitignore` `media/` entry confirmed |
| C | Editorial decision / plan / versioning | `lanes/c-editorial-plan-versioning.md` | `INTEGRATED` | `edit_qc_status` value set re-read from §3; `supersedes`/`supersede` rule re-read from §1; lane's "no criteria defined" claim corrected by §3.1 |
| D | Render artifact / QC boundary | `lanes/d-render-qc-boundary.md` | `INTEGRATED` | §2 `producer` enum and `MEASURED` "named bytes/stream with derivation" wording re-read to validate the admissibility-gate mechanism |
| F | M2/M3 acceptance criteria | `lanes/f-m2-m3-criteria.md` | `INTEGRATED` | **Early correction independently verified**: planning refs exist, carry the ladder definitions and the G3 packet catalog, are not ancestors of `origin/main`, and self-declare as planning-only. Ledger §3.1 amended accordingly. |
| G | Pre-Astra editing/QC evidence | `lanes/g-pre-astra-evidence.md` | `INTEGRATED` | Target blob `ed1e362a…` and the C1–C5 conflicts spot-checked against `CANONICAL_CONTRACTS.md` §2/§3/§4 and the pre-Astra document |

### 7.1 Corrections accepted during the run

1. **Ledger §3.1 corrected (from lane F).** The original text claimed no maturity criteria exist anywhere
   in the repository. Independently verified as true only for `controller HEAD` and `origin/main`; the
   definitions exist on two unmerged planning refs. The conclusion survives for different reasons
   (draft, unmerged, non-authorizing). §3.1 now reads **DEFINED-BUT-NOT-ADOPTED**.
2. **Terminology correction (from lane F).** `NOT_AUTHORIZED` does not appear in any pre-existing
   repository authority, contract, state file, or source path — independently verified by the controller
   as 0 occurrences at the handoff base `1d3a89b` and on `origin/main`. Repository vocabulary is
   `NOT_OBSERVED`, explicit `Forbidden:` lists, and `benchmark_status = NOT_RUN` /
   `BLOCKED_PREREQUISITE`. The proposal uses "not authorized" as descriptive prose only and introduces no
   new status namespace.
3. **Load-bearing M1 finding (from lane F).** Under the definition Gate 3 itself cites, "interfaces
   frozen", "authority frozen", and "success/failure rules frozen" are unmet, so Gate 3 may be
   `M1`-partial rather than `M1_CONTRACTED`. Escalated, **not** silently ratified.
4. **Lane B / Lane D disagreement recorded, not smoothed over.** Lane D's synthetic round trip wants one
   deliberate speed change; lane B leans defer. Presented as an open decision.

### 7.2 Children closed

All six children reported terminal results and are **inactive**. No child wrote to the worktree, created
a commit, or mutated any ref; verified after the wave by `git status --porcelain` showing only the
pre-existing untracked `.agents/` plus this run's own artifacts. No child worktree or lane branch was
created (read-only lanes may share the Gate worktree per the executor amendment §6).

---

## 8. Run artifacts produced

| Path | Role |
| --- | --- |
| `docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md` | the architecture proposal for human review (`PROPOSED — NOT APPROVED`) |
| `docs/agent-runs/run-20260913-gate3-wp1-architecture/ledger.md` | this ledger (controller-owned) |
| `docs/agent-runs/run-20260913-gate3-wp1-architecture/lanes/a-temporal-model.md` | lane A memo |
| `docs/agent-runs/run-20260913-gate3-wp1-architecture/lanes/b-fixture-matrix.md` | lane B memo |
| `docs/agent-runs/run-20260913-gate3-wp1-architecture/lanes/c-editorial-plan-versioning.md` | lane C memo |
| `docs/agent-runs/run-20260913-gate3-wp1-architecture/lanes/d-render-qc-boundary.md` | lane D memo |
| `docs/agent-runs/run-20260913-gate3-wp1-architecture/lanes/f-m2-m3-criteria.md` | lane F memo |
| `docs/agent-runs/run-20260913-gate3-wp1-architecture/lanes/g-pre-astra-evidence.md` | lane G memo |

**Not produced (deliberately):** implementation code, scaffolding, production schemas, fixture media, a
render pipeline, an implementation plan, or any protected-media artifact. No maturity promotion.

---

## 9. Self-review and independent-critique record

The brainstorming skill's checklist requires a **spec self-review** (item 7) and the Gate-3 objective
requires **independent critique**. The self-review (§9.1) was performed and committed. The independent
critique (§9.2) **returned after that commit** and found blocking defects; its findings were remediated in
a subsequent commit. **Correction:** an earlier revision of this section claimed "both were completed …
neither was skipped in the final state" while §9.2 was still an unfilled placeholder. That was a **false
process-completion claim in a committed artifact**, independently caught by the critic (defect B3) and
fixed here. The lesson is recorded rather than hidden.

### 9.1 Spec self-review (controller-performed)

Method: placeholder scan; cross-reference check; internal-consistency check; scope check; ambiguity check.

| # | Defect found | Severity | Fix applied |
| --- | --- | --- | --- |
| SR-1 | Stale cross-reference: §9.1 pointed at "§14.2 item 4" for the M1 finding, but after a §14.2 edit the M1 item is **item 3**. | Non-blocking (would misdirect the human reviewer) | Repointed, and made the reference name-based rather than number-based so future edits cannot re-break it |
| SR-2 | **SHA conflation:** the ledger recorded only the handoff base SHA and described the branch as "2 ahead", which became wrong once this run's own commit landed — conflating the verified base with the run's output head, the exact distinction `STATE_MAINTENANCE_PROTOCOL.md` §5 warns about | **Blocking for accuracy** (a reader could believe verification ran at the later bookkeeping SHA) | Added a distinct SHA-bookkeeping table (`handoff-verified base` / `run output head` / `certified candidate: n/a` / `origin/main`) with an explicit statement that **no substantive verification ran at the output head** |
| SR-3 | **Misclassified authority:** §4.1 listed "`source_pts` as primary with `source_frame` derived" as *settled*, but `CANONICAL_CONTRACTS.md` §4 settles only that **both** require a deterministic attempt — it does not establish a primacy/derivation relation | **Blocking for correctness** (would present a lane proposal as canonical authority) | Moved the primacy/derivation rule into §4.2 as a proposal and added an explicit precision note in §4.1 |
| SR-4 | **Silent policy resolution (readiness-test failure).** §4.2 stated *normative* rules for requested-time snapping, decimal rounding, non-uniformity classification, and DTS-mandatory-for-`source_frame` — while §14.1 simultaneously listed those same topics as open human decisions. A rule cannot be both frozen and open | **Blocking for readiness** — the orchestrator standard is that if two competent implementers can still diverge on a load-bearing interpretation, the contract is not ready; here §4.2 would have caused one implementer to code floor/at-or-after while the queue said the policy was undecided | §4.2 now carries a binding-status banner, marks the overlapping rules `[RECOMMENDED DEFAULT — NOT FROZEN; see §14.1]`, and **withholds** the snapping and non-uniformity rules entirely rather than stating them; §14.1 now lists all 11 open items explicitly and states that none is resolved anywhere in the proposal |

Passed clean: no `TBD`/`TODO`/`FIXME`/placeholder text; scope check confirms the prohibited expansions
(crop/reframe, captions/ASR, audio policy, Premiere, production OTIO, AI QC, UI, archive scale, model
benchmarking) are named only to be deferred; ambiguity check confirms both dominant forks (temporal-primitive
ownership; the M3 substrate fork) are logged as unresolved rather than silently resolved.

### 9.2 Independent adversarial critique — RESULT

A **fresh-context** child was dispatched to attack the proposal adversarially (find false claims, internal
contradictions, residual leakage paths, evidence-class leakage, scope leaks, maturity over-claims, readiness
divergence points, missing decisions; and to argue the strongest case *against* the recommendation). It was
told to verify the proposal's characterizations of canonical authority against the files rather than trust
them.

**Verdict returned: `NOT SAFE to present for approval as-is` — 5–6 blocking defects.**

Critic's binding warning: the branch advanced during its review (`f571e53` → `d538149`), so **its findings
cover `f571e53`**. It also checked the `d538149` diff. This is why every artifact reference in this run must
name a SHA.

| # | Critic defect | Controller adjudication | Action |
| --- | --- | --- | --- |
| B1 | The producer→evidence-class **admissibility matrix** is presented as canonical-derived, but `CANONICAL_CONTRACTS.md` §2 (L50–56) contains only the producer enum and a class *meaning* table with **no producer↔class binding** | **ACCEPTED.** Independently re-read §2: the binding is absent. The matrix is a proposal | §7.1 relabelled `PROPOSED_DESIGN`; added to the decision queue |
| B2 | "No shared-contract change is required" is **false**: §4.2 itself admits "the §4 envelope has no DTS slot", and the design needs facts not in §4's enumerated slots | **ACCEPTED (with precision).** §4 needs no field *renamed or removed*, and DTS/origin facts are reachable via the canonical mapping-artifact and `origin_description` slots — but "no change required" overstated it | §2.1 restated; §3 `qc_scope` and additional profile fields escalated as a possible epoch question |
| B3 | Ledger §9 claimed both process steps were complete while §9.2 was a **placeholder** | **ACCEPTED — controller's own error.** A false completion claim in a committed artifact | Fixed in this section; the correction is disclosed rather than hidden |
| B4 | The "no concurrent writer controller" verification used an instantaneous lock check, which cannot establish absence of a concurrent writer; the critic called it "falsified" by the mid-review commit | **METHOD ACCEPTED, "falsified" REJECTED.** The mid-review commit was **this run's own** `d538149`, not a competing writer. The *method* was indeed unsound | §2 item 4 restated as "not detected", explicitly not provable; SHA movement attributed to this run |
| B5 | `MATCHED` has no determinism/derivation requirement, so a **model similarity** score can emit `MATCHED` and feed a `PASS` projection; the proposal dropped lane F's "deterministic MATCHED only" qualifier | **ACCEPTED.** §2's own wording ("comparison/**similarity** relation") confirms the hole | §9.3 M3 criterion now carries the determinism qualifier; non-deterministic `MATCHED` barred from every `PASS` projection |
| B6 | The binding type is never pinned: a `proxy_time`/`timeline_time`/`rendered_output` `MEASURED` interval could satisfy "refined" and bind a plan, collapsing the measured-PTS/frame link | **ACCEPTED — load-bearing.** Lane C trap 5 ("only `source_pts`/`source_frame` may bind") had been dropped in synthesis | §5.1 now restricts binding domains explicitly |

**Non-blocking defects accepted:** "11 conflicts" overstated (the source says ≥5 *hard* conflicts, with C10 a
gap and C11 illustrative); "seventeen ways this could lie" unsupported by the actual list; "M1 verified, not
assumed" imprecise (only the *token* was verified — its *thinness* is a separate finding); §8's
"`round(t × r_frame_rate)` yields frame 30" presented an unmeasured assumption as a computed result;
memo provenance is **controller transcription** of child reports, not the children's own committed
artifacts; the design doc was written to `docs/gates/gate3/` rather than the brainstorming-conventional
`docs/superpowers/specs/`.

**Critic claims rejected or narrowed (controller disagrees):**
- "no concurrent writer" being *falsified* — the movement was this run's own commits (B4).
- §8's parameter-level fixture recipes and §15's future-path list being scope leaks: both were **explicitly
  requested by the G3-WP1 mandate** ("generation recipe at the parameter level… parameters, not necessarily
  a final command"; "the exact files that a later approved design/spec would create or modify"). A
  clarifying note was added that they are design input, **not** an execution plan.
- The critic found **no** leak authorizing protected media, provider inference, model download,
  canonical-main writes, or promotion — confirming the run stayed in scope.

**Critic findings that materially strengthen the review:** the case *against* Option 1 (that it conflates
measurement with rendering, and that a pure in-repo generator could satisfy the `MEASURED` requirement with
no FFmpeg and no §21 tension) is sound and is now recorded in the proposal; and the missing decision items
(refined-domain restriction, `MATCHED` determinism, attestation representation, decider blindness to
rank/score, `origin_description` scope, grandfathering, retention/tombstone, lease ceiling) were added to the
decision queue.

**Provenance limitation (disclosed):** the six lane memos are **controller-authored transcriptions** of
child reports, not verbatim child artifacts; raw child transcripts are not preserved. AGENTS.md #24's
preference for child-committed lane artifacts was not met because the read-only lanes could not write.
A verifier should treat the memos as a faithful-but-second-hand record.

### 9.3 Process-compliance record (deviations disclosed)

The independent reviewer audited this run against the Superpowers brainstorming checklist and the
repository protocols. Findings are recorded rather than smoothed:

| Requirement | Status | Note |
| --- | --- | --- |
| Brainstorming item 1 (explore context) | **MET** | thorough and verifiable |
| Brainstorming item 3 (clarifying questions, one at a time, before writing the doc) | **DEVIATED** | No recorded human Q&A preceded the document; instead **33 unresolved decisions were written into the artifact**. The G3-WP1 mandate directed "present the recommended design and alternatives, and stop", so the interactive Q&A was replaced by the written decision queue and the human review gate. Disclosed as a deviation, not defended as compliance. |
| Brainstorming items 4–5 (2–3 approaches; present design) | **MET** | §10 presents three options with trade-offs; §11 was corrected after review to lead with the right axis |
| Brainstorming item 6 (write design doc to `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`) | **DEVIATED** | Written to `docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md`. **Rationale:** the document is explicitly `PROPOSED — NOT APPROVED`, and `docs/superpowers/specs/` holds *approved* specs (e.g. the executor amendment, "USER-APPROVED"). Placing an unapproved artifact there would imply an approval state it does not have. No user preference was on record; this is a flagged deviation, and the owner may direct relocation. |
| Brainstorming item 7 (spec self-review) | **MET** | SR-1…SR-4, see §9.1 |
| Brainstorming item 8 (user reviews the written spec) | **PENDING** | correctly gated by `GOAL_NEEDS_ARCHITECTURE_REVIEW` |
| Brainstorming item 9 (transition to `writing-plans`) | **CORRECTLY NOT INVOKED** | |
| AGENTS.md #22/#23 (isolated lane / exclusive ownership) | **MET** | read-only lanes sharing the Gate worktree is authorized by the executor amendment §6 |
| AGENTS.md #24 (child-committed lane artifacts) | **NOT MET** | memos are controller transcriptions; raw child output unrecoverable |
| AGENTS.md #21 (Luna Medium model policy) | **DEVIATED — owner ratification requested** | Recorded as `NOT_VERIFIABLE_FROM_HARNESS_TOOL_SURFACE` and six children were spawned anyway. AGENTS.md #21's own remedy is "record the limitation/blocker and **do not spawn that child**". The controller judged the direct user authorization for Harness subagent delegation to govern, and the Harness `subagent` tool exposes no model/effort override. **This deviation is escalated for explicit owner ratification or rejection** (§14.2 item 34). |
| AGENTS.md #26 (disposition before cleanup) | **MET** | all six lanes have explicit `INTEGRATED` dispositions |

**Additional gap the reviewer identified and the controller confirms:** there was **no dedicated adversarial
review of the candidate-ingress boundary** — chain link 1, the link that determines what may enter the chain
at all. It was designed by one lane and adversarially reviewed by nobody. Escalated as §14.2 item 33.

### 9.4 Controller-side ingress review (chain link 1)

A scoped adversarial review of the §3 ingress boundary was dispatched (the gap identified in §9.3).
The controller ran its **own** ingress review in parallel rather than deferring to the child.

**Fixed before the child returned (committed `2ce7b90`):**

- **I-I1 — §3 self-contradiction on `MEASURED` at ingress.** The minimum-field enum excluded `MEASURED`
  while the hard-reject rule rejected only `MEASURED` *from a non-deterministic producer*, implying
  deterministic `MEASURED` was admitted. Two implementers would have diverged, and the second reading lets
  an upstream measurement occupy a slot read as a refined range. Resolved to admit **no** `MEASURED` and
  **no** `source_pts`/`source_frame` at ingress; an upstream deterministic measurement enters as a
  referenced input artifact. Owner confirms (decision 36).
- **I-M5 — unfrozen-vocabulary dependency.** Ingress validation requires a `precision` value whose
  vocabulary is the open decision `U6`, so ingress validation cannot be fully specified until `U6` is
  frozen. Recorded as a dependency.

**Findings held back during the in-flight review, then applied in one consolidated pass** — editing §3
mid-review would have made the child's findings stale against a moved SHA, which is precisely the defect
the first reviewer raised. These are now applied:

- **I-M6 — corroboration laundering.** §3 specified no independence rule: repeated ingestion of one upstream
  invocation produces distinct assertion records, and a downstream consumer could read volume as independent
  corroboration. Now a rule: assertions sharing a producer-run/invocation reference are **not** independent
  corroboration, and re-ingestion links to the prior attempt rather than silently accumulating.
- **I-M7 — arrival order carries no semantics.** §3 downgraded provider rank/score to invocation-scoped
  provenance but never said submission order is meaningless. Now a rule: ordering must be explicitly
  authored, never inherited from arrival or rank.
- **I-M8 — producer claims are unvalidated self-assertions.** Producer kind, invocation ref, resolved
  model/tool/config and raw-response ref authorize nothing and authenticate nothing. Now stated.
- **I-M9 — no ingress dedupe or overlap rule.** Overlap/duplication must be recorded under an explicit
  relation, never silently merged. Now stated.

### 9.5 Independent ingress review — DID NOT RETURN (disclosed gap) — **since CLOSED by §9.7**

> **Status update:** this gap was subsequently **closed** under the G3-WP1R continuation: a fresh
> independent review *did* return against the current target and found 3 blocking + 6 material + 4
> non-blocking issues, all adjudicated and remediated (§9.7). The text below is retained as an accurate
> record of the state *at the time*, because the earlier failure is part of the run's history.

The scoped independent adversarial review of chain link 1 was dispatched, was steered to deliver at its
time box, did not return within a further two rounds, and was **stopped** by the controller to avoid
unbounded resource use. **It returned no findings.**

**Consequence, stated plainly:** the candidate-ingress boundary carries a **controller review only**, not a
returned independent adversarial review. This is a genuine, disclosed gap in the process, not a completed
step. Two things partly mitigate but do **not** remove it:

1. The controller's own ingress review found and fixed a real defect (**I-I1**, self-contradictory
   `MEASURED` admission) that the child never reported — so the controller review was not ceremonial.
2. The rest of the proposal (§2, §4–§16) *did* receive a returned independent adversarial review which
   found 6 blocking defects, all adjudicated and remediated (§9.2). Only chain link 1 lacks one.

**Escalated as §14.2 item 38:** the owner must either explicitly accept the limitation or require a fresh
independent review of §3 before design approval. **This ledger does not claim the ingress review was
completed**, and no returned result was fabricated for a review that did not happen.

### 9.6 G3-WP1R — controller pre-adjudication analysis of A–I

Under the G3-WP1R continuation (review target `efb441935875a6c426c958461c6870abcc1a4aca`) exactly one fresh
independent review was dispatched. While it ran, the controller performed its **own** evidence-based analysis
of the same nine questions directly against `CANONICAL_CONTRACTS.md`, so that returned findings could be
adjudicated rather than merely accepted. Recorded **before** the review returned. This is controller
analysis, **not** the independent review, and does not substitute for it.

Authority grounds: `CANONICAL_CONTRACTS.md` §1/§2/§4 (read verbatim), `COORDINATOR_STATE.md` ("I MAY NOT
WIDEN GATE 3, **ALTER SHARED CONTRACTS UNILATERALLY**"), executor amendment §10 ("shared-contract ownership"
unaltered).

| Q | Controller's preliminary conclusion | Evidence |
| --- | --- | --- |
| **A** | The blanket prohibition on `MEASURED`/`source_pts`/`source_frame` at ingress is **stricter than the contract requires and loses evidence shape**. §4 permits a deterministic source-native attempt to emit `source_pts`/`source_frame`; it does not forbid such an assertion existing | §4 refinement eligibility |
| **B** | Achievable, and the **better design**: admit upstream evidence with class and domain **preserved**, and bar it from binding by **provenance** (binding requires a Gate-3 deterministic refinement attempt), not by ingress rejection | §4; §1 preserve-prior-evidence |
| **C** | "Original claim retained verbatim as **provenance**" is **ambiguous** — possibly a provenance *string* rather than a first-class record. Should require the upstream claim be a first-class, independently classed record that is never overwritten | §1 supersession-not-overwrite |
| **D** | The no-corroboration rule is **not fully enforceable**: it keys on an invocation reference that §3 itself declares an unvalidated self-assertion, so fabricated distinct refs defeat it. Enforceable as "multiplicity is not corroboration", never as "independence is established" | §3 I-M8 self-consistency |
| **E** | Residual indirect paths remain: **tie-breaking** among equal candidates is unspecified, and decider-facing ordering is governed only by an open decision (25) | §3; §14.2 item 25 |
| **F** | The "explicit relation" requirement is right, but **detection basis and a "none detected" determination are unspecified**, so absence of a relation is indistinguishable from failure to check | §3 |
| **G** | **Over-tight for `source_pts`.** §4 requires "PTS/**frame** mapping" for the respective emissions; a full presentation-order *enumeration* is inherent to `source_frame` but not to `source_pts`. Requiring enumeration for both is stricter than the contract | §4; §5.1 bullet 2 |
| **H** | The **global** producer→class matrix is **outside Gate-3 authority**: §2 permits `human`/`model` producers with any class and states "conflicting assertions coexist". A repo-wide matrix alters shared evidence semantics unilaterally. Gate-3-local **emission/consumption** rules are the correct scope | §2; `COORDINATOR_STATE.md`; amendment §10 |
| **I** | Requiring determinism **at `MATCHED` emission** narrows §2 (whose `MATCHED` is a "comparison/**similarity** relation" with no determinism clause). The bar belongs at the **consumption / `PASS` projection** rule | §2 `MATCHED` row; §7.1 item 1 |

**Consequence if the independent review concurs:** §3, §5.1, §7.1 and decisions 23/24/36 would need minimal,
surgical correction — chiefly (i) admit upstream evidence with class/domain preserved and bar it from binding
by **provenance**; (ii) scope the admissibility rules to Gate-3 **emission/consumption** rather than a global
matrix; (iii) move the determinism bar from `MATCHED` emission to `PASS` consumption; (iv) relax the binding
rule so `source_pts` needs a sufficient PTS mapping while `source_frame` additionally needs the ordinal
basis. **No correction will be applied to the proposal until the review returns**, so its findings are not
made stale against a moved SHA.

### 9.7 G3-WP1R — independent ingress review RESULT and controller adjudication

A fresh, separate-context, read-only independent adversarial review was performed under the G3-WP1R
continuation against review target `efb441935875a6c426c958461c6870abcc1a4aca` (proposal blob
`339e73fbf08602bb3a6462307357b336e6936c08`). **It returned.** Verdict: `NEEDS CORRECTION FIRST`.

**This closes the §9.5 gap.** Chain link 1 now has a returned independent adversarial review.

| # | Reviewer finding | Class | Controller adjudication | Correction applied |
| --- | --- | --- | --- | --- |
| 1 | §3 hard-reject and downgrade overlap with no precedence rule (a model-declared `source_pts` is both rejected and downgraded; zero-length is both rejected and "admitted") | BLOCKING | **ACCEPTED.** Verified: same defect class as I-I1, reintroduced by my own hardening pass | Explicit precedence rule; sets made disjoint by predicate; zero-length is reject-only |
| 2 | `degenerate_candidate` is an **undeclared token** in no canonical namespace, against §5.2's "no new values" | BLOCKING | **ACCEPTED.** Verified against canonical §3's six namespaces | Token **withdrawn**; zero-length now reject-only under §4.3 |
| 3 | §9.3 embeds the **unapproved** matrix as an M3 acceptance criterion and drops the determinism qualifier | BLOCKING | **ACCEPTED.** Verified: §9.3 contradicted §7.1 and §14.2 item 23 in the same document, making an unapproved rule de facto binding | §9.3 restated as a consumption rule; matrix removed; determinism token restored |
| 4 | The matrix narrows canonical §2 at **record-validity** scope, exceeding Gate-3 authority | MATERIAL | **ACCEPTED.** Independently verified: §2 permits `human`/`model` producers with any class and says "conflicting assertions coexist"; `COORDINATOR_STATE.md` forbids altering shared contracts unilaterally; amendment §10 leaves shared-contract ownership unchanged | Global matrix **replaced** by Gate-3-local emission/consumption rules |
| 5 | "No corroboration by volume" is **unenforceable** from the record shape (keys on a self-asserted invocation ref; a re-run under a fresh ref escapes) | MATERIAL | **ACCEPTED.** Independently reached the same conclusion in §9.6 (D) | Derived **observation-group key** required; projections barred from counting within a group |
| 6 | `revision_resolution = UNRESOLVED` candidate is a **type confusion** (occurrence id in a `source_revision_id` slot) with no supersession rule | MATERIAL | **ACCEPTED.** Verified canonical §4 requires `source_revision_id` on an interval; §1 distinguishes occurrence from revision | Distinct **pre-revision record shape** (no interval) + supersession on resolution |
| 7 | `refinement_eligibility` is **never referenced**, while §2.1 claims no §4 field is re-typed | MATERIAL | **ACCEPTED.** Verified 0 occurrences | Added to the extension surface and set at ingress; consumed by the binding rule |
| 8 | The `MATCHED` determinism requirement has **no representation**, so the `PASS` bar is uncheckable; "genuine `MATCHED`" undefined | MATERIAL | **ACCEPTED.** Verified no determinism slot exists in §2/§4 | `method_kind` + `replay_availability` tokens; "genuine" defined; bar moved to **consumption** |
| 9 | §5.1's binding precondition is **over-tight on `source_pts`** (promotes a `source_frame`-specific, still-open U2 precondition to a universal gate) | MATERIAL | **ACCEPTED.** Independently reached the same conclusion in §9.6 (G) | Enumeration required only for `source_frame`; `source_pts` requires validated endpoint membership |
| 10 | Human refinement requests would be **hard-rejected** by the candidate predicate | NON_BLOCKING | **ACCEPTED** | Refinement requests carved out as a separate envelope |
| 11 | Duplicate/overlap relations named but **not wired** (no carrier, no detection obligation) | NON_BLOCKING | **ACCEPTED** | Canonical **Match relation** named as carrier; explicit determination (incl. "none detected") required |
| 12 | `precision` downgrades depend on unfrozen U6 | NON_BLOCKING | **ACCEPTED as already-disclosed** sequencing constraint | No change; already escalated |
| 13 | Item 38's earlier non-return; this review is the replacement evidence | NON_BLOCKING | **ACCEPTED** | Item 38 now records the review as **satisfied**; no third pass |

**Controller disagreements / narrowing:** none of substance. Every finding was independently verified
against the canonical text and all were accepted. The reviewer's answer set (A–I) **converged with the
controller's independently written pre-adjudication analysis in §9.6** on A, C, D, F, G, H and I, and added
precision on B, C, E and I (notably: the opacity loss on `input_artifact_refs`; the projection
selection-policy requirement from canonical §2; and the undefined "genuine `MATCHED`"). Independent
convergence on the same evidence — not deference — is what justified applying the corrections.

**What the reviewer did not reach (disclosed by it, confirmed):** the other lane memos, the pre-Astra memo,
Gate-0 implementation, §10–§13 trade-off reasoning, the charter/state-maintenance/subagent-lane protocols
and the resource policy, and §9's maturity ladder beyond ingress/evidence. **No authority-chain finding from
this review is relied upon.**

**Provenance note:** this review is the *returned independent* step for chain link 1. Unlike §9.4/§9.5, it is
not a controller review, and it is recorded as such.

---

## 10. Terminal state

`GOAL_NEEDS_ARCHITECTURE_REVIEW`

Gate-3 maturity remains **`M1_CONTRACTED`** (with the M1-thinness caveat recorded in §7.1 item 3 and
§9.3). The design has **not** been self-approved. No implementation authorization has been inferred. No Gate
promotion, protected-media operation, provider call, model change, destructive Git operation, or
canonical-`main` write occurred.

**Remediation status:** an independent adversarial critique returned `NOT SAFE AS-IS` against `f571e53`
with 6 blocking defects. All were adjudicated and remediated in `da368ef`; §9.2 records each defect,
the controller's adjudication, and the fix. **The proposal is therefore presented for owner review as a
post-remediation artifact, and approval must bind a named SHA.**

**Review binding:** the owner should review the artifact at the exact SHA named in the final controller
report. Because this ledger and the proposal were both amended after the critique, any earlier SHA quoted
in conversation is superseded.

**Disclosed limitation — RESOLVED:** the candidate-ingress boundary (chain link 1) originally carried a
controller review only, because the first dispatched independent review never returned (§9.4/§9.5). Under
the G3-WP1R continuation a **fresh independent review did return** against the current target and issued
3 blocking, 6 material and 4 non-blocking findings; all were adjudicated and remediated (§9.7). **Every
load-bearing chain link now has a returned independent adversarial review.** Nothing in this run remains
under controller-only review.

### 9.8 G3-DESIGN-v1 — owner approval and approved design specification

**Owner approval received and bound.** The human owner approved the G3-WP1 Gate-3 architecture baseline at
exact SHA `36f5002028bd06481c184e64cbf318ceaa9bbfbc`, incorporating the completed G3-WP1R independent
ingress certification, together with **23 governing decisions**. The approval is architecture approval
only: it is **not** Gate promotion, protected-media authorization, production-editing authorization,
provider/cloud authorization, or authorization to write canonical `main`.

**Preflight at approval:** controller `HEAD` == approved SHA; `origin/main` ==
`b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`; contract blob ==
`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; remote equality PASS. Nothing was forced backward.

**Artifact created:** `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` (`G3-DESIGN-v1`).
Located under `docs/superpowers/specs/` because that directory holds **approved** specs and this artifact is
now owner-approved — the earlier reason for keeping the *unapproved* proposal under `docs/gates/gate3/` no
longer applies. The proposal is **preserved unchanged** at its historical SHA.

**What the specification resolves (the substantive new work).** All eleven specification-level temporal
choices the proposal left open are now frozen, each with a rationale and the invariant it serves:

| ID | Frozen choice |
| --- | --- |
| T1 | Tail: explicit `end_is_stream_tail` + `UNCERTAIN`, **not binding-eligible** until a measured extent; `last_pts + delta` only under a recorded uniform regime |
| T2 | `source_frame` = 0-based presentation-order ordinal, **duplicates retained**; a deduped basis is a different declared basis; decode-order ordinals never populate it |
| T3 | Snapping: start = first PTS ≥ requested; end = first PTS > requested; request and resolution retained as **distinct typed values** |
| T4 | Exact rational arithmetic; decimals are **display-only**, round-half-even, never persisted as source truth |
| T5 | `duration = end_pts − start_pts`; last frame's own extent recorded separately, `UNCERTAIN` at tail |
| T6 | `precision` is a derivation/domain token only; status never overloaded into it |
| T7 | Non-uniformity: tri-state, derived from **measured** deltas with a **one-tick quantization tolerance** |
| T8 | DTS required only when reordering is present (`has_b_frames > 0` or any `pts ≠ dts`) |
| T9 | A refinement must **not span a discontinuity** — split with a gap record, or `BLOCKED` |
| T10 | Mapping hops validated by **sampled round-trip** with declared residual; trusting transcode config is rejected |
| T11 | Timeline = integer ticks in a declared exact-rational time base, half-open |

**Why T7 is the load-bearing one.** Gate-0's own CFR baseline `cfr_4s` has time base `1/25` with frames
≈0.5 s apart, so its tick deltas alternate **13, 12, 13, 12** and its presentation deltas are 0.52/0.48 s —
genuinely non-uniform purely from integer quantization of an exact 0.5 s spacing. **Strict tick-delta
equality would misclassify Gate-0's own negative control as VFR**, so the one-tick tolerance is required,
not a convenience. (Verified directly from `tests/gate0/fixtures/catalog.json`.)

**Also frozen here because the owner required it in the specification:** the verifier-attestation
representation (§11) — including the requirement that M3 certification use a verifier path **distinct from
the producing assertion path**, referenced by the run evidence, with self-declared
`method_kind`/`replay_availability` explicitly **insufficient** on its own; and the fixture-attestation
representation (§14) — `fixture_scope = SYNTHETIC_FIXTURE`, `production_eligible = false`,
`real_authority_eligible = false`, barring synthetic human principals from real editorial authority.

**Spec self-review (controller-performed, §26):** three defects found and fixed in place — **S-1** a
non-existent file name cited in an authority basis; **S-2** (material) owner decisions 2 and 4 were each
rendered as a single thin clause although each carries three substantive sub-clauses, fixed by adding
dedicated §3.1/§3.2; **S-3** a duplicate list item introduced by the S-2 fix, removed. Clean passes:
no placeholders; all eleven choices frozen; no task list/sequencing/implementation code (the only fenced
blocks are the two owner-required data shapes); proposal byte-identical to its approved-baseline blob
(`351a03d896d1b0171b6c66b3e6713d4791e62de3`); maturity `M1_CONTRACTED` retained with the M4 ceiling
recorded.

**Independent verification:** dispatched as a separate-context read-only child against this artifact with
its own 23-decision coverage check; result and controller adjudication recorded in §9.9.

**Boundaries honoured:** no implementation, scaffolding, execution, protected-media work, provider
inference, model change, destructive Git, or canonical-main write. **No architecture reopening** — the
next human review is a review of the persisted specification, not a reopening of G3-WP1 discovery.
`writing-plans` was **not** invoked.

### 9.9 G3-DESIGN-v1 independent verification — RESULT and controller adjudication

A fresh, separate-context, read-only verification was performed against the specification with a
23-decision coverage mandate. **It returned.** Verdict: `NEEDS CORRECTION FIRST`. All 23 owner decisions
were found **COVERED**; no false canonical claim, no canonical record/status/class modification, the
proposal byte-identical, maturity correct, and the self-review judged **genuine** (not boilerplate).
Substantively it confirmed the artifact; the corrections below are bounded.

**Review-target caveat (disclosed by the verifier and confirmed):** it read the working tree before commit
`2197302` landed, so its B1 was accurate when observed and is **resolved** by that commit. Final blob
equality is re-verified before closeout.

| # | Finding | Class | Adjudication | Correction |
| --- | --- | --- | --- | --- |
| B1 | Durable blob stale vs the reviewed file (pre-fix T7 uncommitted) | BLOCKING | **ACCEPTED as observed, NOW RESOLVED** — the verifier read before `2197302`; working tree == `HEAD` verified afterwards | Commit landed; blob equality recorded |
| B2 | **T7's declared-rate-first precedence contradicts T7's own "never from metadata rate fields" rule and the `cfr_4s` precedent** | BLOCKING | **ACCEPTED — the most valuable finding of this review.** Verified: with `r_frame_rate = 25` declared over a `1/25` time base and 12/13-tick deltas — exactly the `cfr_4s` shape — case 1 would give `p = 1`, mark every delta non-conforming, and yield `vfr = true`, misclassifying the very control T7 uses to justify the tolerance, while sourcing `p` from a metadata rate field T7 forbids | T7 now makes the **measured span primary**; a declared rate is **confirmatory only** and accepted solely when within one tick of the measured span, otherwise recorded as an inconsistency with the measured span governing |
| M1 | T6/§6 use non-canonical domain tokens without declaring them Gate-3-local; §6's downgrade target ambiguous | MATERIAL | **ACCEPTED.** Verified: `semantic-window` etc. are not canonical `time_domain` values, and a reader could not tell whether it was a (rejectable) domain or a (permitted) `precision` token | T6 now declares the vocabulary **Gate-3-local**, states the 1:1 mapping to canonical `time_domain`, and notes that §6's reject rule applies to `time_domain` only; `precision` added to §5's Gate-3 profile field list; §6's target made explicit (`time_domain = semantic_seconds` + `precision = semantic-window`) |
| M2 | Dangling independent-verification pointer (§9.9 referenced but absent) | MATERIAL | **ACCEPTED** — accurate at the time; the section had not yet been written | This section (§9.9) now exists; spec §26 pointer aligned |
| M3 | Decision-22 mechanics handed back to the owner in §24 instead of resolved in the spec | MATERIAL | **ACCEPTED.** Decision 22 delegated these to the specification, so bouncing them back failed to exercise the delegation | §21 now **resolves** the generator mechanism, runtime/resource ceilings, and retention; §24 trimmed to genuinely owner-level items only |
| N1 | T1's "extent" overloaded against T5's `last_frame_extent` (possible deadlock reading) | NON_BLOCKING | **ACCEPTED** | T1 now defines "extent" explicitly as the **interval end boundary**, with a terminology note distinguishing it from T5's field |
| N2 | §13 vs §11 apparent tension on synthetic self-certification | NON_BLOCKING | **ACCEPTED** | §13 now states that the §11 verifier attestation is what makes a synthetic technical self-certification admissible |
| N3 | §22.3 dropped the decision-register D25 citation present in the proposal | NON_BLOCKING | **ACCEPTED** | D25 restored |
| N4 | T10 fixes the validation method but not the sampling rule/size or residual threshold | NON_BLOCKING | **ACCEPTED as mechanism-level** | Explicitly assigned to §21.4 as specification mechanics |

**Independent convergence worth noting:** the verifier's B2 targets the *same* T7 area the controller had
already self-corrected as **S-4** — but from the opposite direction. S-4 fixed a *missing* derivation;
B2 found the *fix itself* could misclassify the `cfr_4s` control. The verifier's finding is the stronger
one and supersedes the S-4 ordering. This is a concrete case where the independent step caught a defect
the author's own review did not.

**Nothing was rejected.** Every finding was independently verified against the specification and the
canonical contract before acceptance.

**Scope not covered by the verifier (disclosed by it):** T3's Gate-0 window-profile precedent claim; the
provenance of the 23 decisions (treated as authoritative as supplied); proposal content outside §§12/14.1/25;
ledger §§9.1–9.7 detail; whether `docs/superpowers/specs/` is a permissible location; and the §22.4/§22.11/§22.12
lane-memo citations. **No conclusion here relies on those unverified points.**

### 9.10 G3-PLAN-v1 implementation plan — independent review and adjudication

**Owner authorization:** the human owner approved `G3-DESIGN-v1` at exact SHA
`0f3c2fcf4211fa7ea337a910725edf72af800425` and authorized the `writing-plans` step. Preflight re-verified
every mutable binding (controller HEAD == approved SHA; `origin/main` == `b7ded2ee…`; contract blob ==
`c0b665d7…`; remote equality PASS). No authority had moved, so nothing was forced backward.

**Artifacts created:** `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` (38 TDD tasks;
Tasks 1–29 = M2, 30–38 = M3) and
`docs/superpowers/specs/2026-09-13-gate3-editing-qc-owner-resolutions-addendum.md`, which closes the three
spec §24 items **without rewriting the approved spec** (A: keep the fallback but YAGNI — not implemented;
B: exact ceilings 300 s / 256 MiB / concurrency 1; C: normative T7 measured-span-primary).

**Measured environment constraints** (not assumed): Python 3.14.7; **pytest NOT installed**; Gate-0's
`.venv-gate0` absent; installing packages would need unauthorized network egress. All Gate-3 tests
therefore use the **stdlib `unittest`** runner. Gate-0's suite cannot be executed here, so Gate-0
non-regression is asserted **structurally** and its execution is `NOT_OBSERVED`.

**Controller verification before review** found two real defects in Task 6 (the safety-critical T7 rule):
the declared-rate→ticks conversion ignored the stream time base (1/25 tick instead of 1 tick for 25 fps at
tb 1/25), and the "declared rate confirmation" fixture `(0,25,50,75)` at tb 1/25 is a **1 fps** stream, not
25 fps, so its Step 4 was unreachable. Both fixed and all five T7 cases re-derived independently.

**Independent review RESULT — returned**, verdict `NOT executable as written and not yet spec-faithful`,
with **6 blocking + 11 material + 10 non-blocking** findings. **All were independently re-verified and
accepted; none rejected.** Commits `e867282`, `3858fb4`, `1e1ec5b`.

The most consequential findings, all confirmed by direct re-derivation:

- **B1** Task 9's assertion could not pass **and** its expectation spanned the discontinuity — itself a T9
  violation; the self-review's claim to have fixed it was **false**.
- **B2** Task 38 discovered the test suite **containing itself** while holding its own lease, so Step 4
  could never pass; the M2/M3 exit commands were unrunnable.
- **B3** The M3 "real generated synthetic media bytes" were the **recipe re-serialized** (`struct.pack`
  written then read back) — no container, no `stts`, no `start_time` — so spec §20 was asserted rather than
  demonstrated. Task 27 now emits a real **ISO-BMFF/MP4** container whose timing lives in
  `mdhd.timescale` + `stts` (+ `elst`), and Task 31 measures timing by parsing those boxes.
- **B4** The verifier re-derived nothing and **hard-coded** `independent_of_producer: True`, so the
  attestation asserted the very independence the gate exists to prove. Independence is now **computed**
  from entry-point identity and `agreement` from an actual re-derivation.
- **B5** `m3_would_be_claimable` was `passed > 0 and no resource failure`; it now requires byte evidence, an
  `AGREE` computed attestation, and a passing discriminating-VFR result.
- **B6** The owner's 300 s / 256 MiB ceilings were unenforced (no wall clock from the lease's own
  timestamps, no disk measurement, a constant `0.0` reading, no timeout).

All 11 material findings were also corrected (ingress completeness; M2/M3 boundary; interface contract;
T7 deviation record; T1 container-derived extent; C2 identity fields; QC vocabulary and attestation-gated
`PASS`; plan immutability and digest; real `EditorialDecision` enforcement; `PtsTable` monotonicity;
and honest RED-step relabelling). Nine of ten non-blocking findings were fixed; one was accepted as
verification tasks.

**Disclosed limitations — not claimed closed:** the reviewer did not read Task 26's other eleven schema
bodies or Task 21's implementation tail, and **no task's tests have been executed because no implementation
exists**. Both remain `NOT_OBSERVED`. The plan is **not** claimed defect-free.

**Boundaries honoured:** no implementation, scaffolding, generated media, render artefacts, verifier code,
schemas-as-code, protected-media work, provider inference, model change, destructive Git, or canonical-main
write. `writing-plans` **was** invoked (as authorized); `subagent-driven-development` and `executing-plans`
were **not**. Gate-3 maturity remains **`M1_CONTRACTED`**.

### 9.11 G3-EXEC — execution authorization, preflight, and plan remediation (handoff state)

**Owner authorization received:** execution of the Gate-3 synthetic implementation frontier, subject to a
mandatory bounded pre-execution plan remediation. It is NOT Gate promotion and NOT maturity promotion.

**Fresh preflight — all clean:** worktree/branch correct; local `HEAD` == `origin/controller/gate3/portfolio-v1`
== `d621100e527bec929c5afe4af16076a71097e370`; `origin/main` == `b7ded2ee…`; contract blob == `c0b665d7…`;
approved spec present at `0f3c2fcf…` and **not rewritten**; architecture baseline `36f5002` present; no git
locks; tree clean except pre-existing untracked `.agents/`; **no implementation existed**. No authority had
moved, so nothing was reconciled or forced.

**Goal bookkeeping:** the durable Goal could not resume as-is — the tool reported it had exhausted its 8
rounds. With the owner's explicit permission to revise it, `maxGoalRounds` was raised to **40** and the Goal
resumed (`phase: active`). No competing Goal was created. The Goal's stored `blockedReason` still describes
the earlier specification step because the tool declines to refresh it while blocked; this ledger is the
authoritative record.

**Bounded pre-execution remediation (5.1–5.3) COMPLETE — commit `477db2f48e264a4d606ed2489fe80dcaa1682060`:**
- **Appendix A** — all twelve Gate-3 schemas stated as complete JSON bodies (`additionalProperties: false`,
  exact required-key sets, enums reproduced verbatim from `CANONICAL_CONTRACTS.md` §2/§3/§4, no invented
  canonical token; `edit_qc_status` restricted to the canonical seven with `NOT_OBSERVED` excluded;
  refinement is the only binding-eligible shape; fixture attestation bars real authority). Task 26's
  parse-only test replaced with 12 structural stdlib-`unittest` checks.
- **Appendix B** — exactly 38 tasks, no phantom Task 39; Tasks 1–29 = M2 prerequisites, 30–38 = M3
  additional set; **final M2 check = Task 29**, **final M3 check = Task 38**; maturity is determined by
  satisfied evidence, not task number; execution-base / plan / M2-candidate / M3-candidate / closeout SHAs
  listed as distinct.
- **Appendix C** — the SDD pre-execution scan table plus rulings R-1…R-7 with basis and cost-if-wrong.

**PROCESS FAILURE, DISCLOSED:** the writer child dispatched to perform this remediation stalled for three
rounds and landed nothing; it was interrupted and the controller wrote Appendices A–C itself. Consequently
Appendices A–C are **controller-authored, not independently produced**.

**§5.4 INDEPENDENT REVIEW — DID NOT RETURN.** A fresh separate-context read-only review of the remediation
was dispatched against `477db2f`; it ran two rounds without returning and was stopped. **It returned no
findings.** Therefore:
- **`G3_PLAN_EXECUTION_SHA` is NOT bound.**
- **No implementation task was started**, correctly, because the authorization forbids beginning before
  §5.4 completes.
- The remediation received **no independent adversarial review**. This is a disclosed gap of the same class
  as ledger §9.5, and it must be closed before Task 1.

**State at handoff:** `HEAD` = `477db2f` == remote (durability PASS); plan 5,055 lines; `src/gate3`,
`tests/gate3`, `schemas/gate3` all **absent**; `origin/main` and the contract blob **unchanged**; Gate-3
maturity **`M1_CONTRACTED`**; the conditional local-tool fallback trigger **NOT fired**; no protected media,
provider inference, model change, contract edit, other-gate change, destructive Git, or canonical-main write.

**Exact remaining work:** (1) perform the §5.4 independent review of `477db2f` and adjudicate it;
(2) bind `G3_PLAN_EXECUTION_SHA`; (3) create the SDD workspace and a NEW Gate-3 implementation run ledger
under `docs/agent-runs/` with an implementation-specific run id (do NOT repurpose this file); (4) execute
Tasks 1–38 under subagent-driven-development with TDD and per-task two-stage review; (5) M2 and M3
certification evidence and the 21-point closing report. Session context was exhausted before step (1)
could complete.
