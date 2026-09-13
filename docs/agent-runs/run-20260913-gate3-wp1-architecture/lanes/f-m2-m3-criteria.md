# Lane F — M2/M3 acceptance criteria (G3-WP1)

**Run:** `run-20260913-gate3-wp1-architecture`
**Lane:** `f-m2-m3-criteria`
**Mode:** READ-ONLY (child wrote nothing; memo persisted by the root controller)
**Base binding:** controller `HEAD` = `1d3a89bb21d9a3785458c80e10667e8e46e647cb`; canonical contracts blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (identical at HEAD, `origin/main`, and `2d9981c`); authority ref `origin/main` = `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4`
**Disposition:** `INTEGRATED` (this lane also issued the run's early correction, accepted by the controller after independent verification)

## Verdict

**The maturity ladder is DEFINED-but-NOT-ADOPTED for Gate 3.** Semantic one-line definitions exist — but
only on two **unmerged DRAFT planning refs**, while `origin/main` and the Gate-3 branch contain **names
with no criteria at all**. Gate 3's `M1_CONTRACTED` is satisfied only under a **thin** reading;
`M2_SCAFFOLDED` is **0 % met**, `M3_SYNTHETIC_READY` is **not claimable**, and `M4_OUTCOME_GATED_READY` is
**not claimable now and not claimable under current authorization at all**. Gate-3 testable M2/M3 criteria
must be labelled `PROPOSED_DESIGN` and human-approved; they are not existing authority.

## Where the tokens are DEFINED vs only USED

| Token | DEFINED (semantics) | Only USED |
| --- | --- | --- |
| `M0_NOT_STARTED` | `origin/planning/continuous-parallelism-v1@911045d` + `planning/superpowers-orchestration-v2@fd72fe2` → `docs/plans/2026-09-12-project-wide-continuous-parallelism-roadmap.md` §3 line 51 | charter:97 (bare list) |
| `M1_CONTRACTED` | same file line 52 *"question, interfaces, authority, success/failure rules frozen"* | charter:98; `COORDINATOR_STATE.md:13`; no criteria on `origin/main` |
| `M2_SCAFFOLDED` | same file line 53 *"provider-neutral/local skeletons, fake seams, fixtures, test harnesses exist"* | charter:99 — the **only** occurrence on `origin/main`/HEAD |
| `M3_SYNTHETIC_READY` | same file line 54 *"reversible synthetic implementation and deterministic tests pass"* | charter:100; 15 Gate-0 audit files; always **Gate 0**, never Gate 3 |
| `M4_OUTCOME_GATED_READY` | same file line 55 *"all preparatory work complete; only predecessor evidence/promotion decision blocks execution"* | charter:101 — the **only** occurrence on `origin/main`/HEAD |
| `M5_GATE_EVIDENCE_COMPLETE` | same file line 56 | charter:102 |
| Gate-3 packet targets | `docs/plans/2026-09-12-gate-controller-task-catalog.md` §"Gate 3 Controller": G3-00→M1, G3-10→M2/M3, G3-20, G3-30, G3-40, G3-50→M3 or M4, G3-60 BLOCKED | not on `origin/main`; no G3 file exists there |

Verification method: `git grep -l "M2_SCAFFOLDED"` across every non-checkpoint ref returns only
`docs/project/00_PROJECT_CHARTER.md` on `origin/main`, `origin/HEAD`, `controller/gate3/portfolio-v1`,
`portfolio/bootstrap-v1`, and every `agent/*` lane branch. `git log -S "M3_SYNTHETIC_READY"` shows the
token was merely propagated, never defined. **The controller independently re-verified this** (roadmap
§3 lines 48–56, the G3 catalog lines 193–231, and both `merge-base --is-ancestor` results).

**Why the planning definition is not authority:** roadmap header line 3 `**Status:** DRAFT / future
orchestration plan.`; line 9 *"does not authorize Gate 1–3 implementation…"*; catalog header line 3
*"planning-only task decomposition. No Gate 1–3 execution authorization is created by this document."*;
neither ref is an ancestor of `origin/main`; `docs/INDEX.md` *"A planning-branch document is not execution
authorization merely because it exists."*; `STATE_MAINTENANCE_PROTOCOL.md` §6 *"A planning-branch
conclusion does not become current execution authority merely because it exists."*

**Approval requirement:** a `PROPOSED_DESIGN` may adopt the planning one-line semantics verbatim as ladder
grounding, but every *testable* criterion below is a proposal. Human approval must come from **the project
owner**, recorded in a committed repository document (charter §4, a canonical-contract epoch decision, or
a Gate-3 spec with an approval record) — not a planning branch and not a controller declaration.

**Vocabulary correction (important):** `NOT_AUTHORIZED` appears **nowhere** in the repository
(`grep -rn "NOT_AUTHORIZED"` → 0 hits). Repository vocabulary is `NOT_OBSERVED` (availability), explicit
`Forbidden:` lists, and `benchmark_status=NOT_RUN` / `BLOCKED_PREREQUISITE`. The controller has adopted
this correction: "forbidden at this frontier" / "not authorized" as prose, not as a repository token.

## M1 criteria

Gate-3 branch delta vs `origin/main` is **exactly one file, 26 lines** (`git diff --stat
origin/main...HEAD` → `docs/gates/gate3/COORDINATOR_STATE.md | 26 +`); `git ls-tree -r --name-only
origin/main | grep gate3` → no output.

| # | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| M1-1 | Gate question frozen | charter:88–91; ASTRA:69 §5 row 3 | **SATISFIED** |
| M1-2 | Evidence-class + status + interval + rebuildability contracts frozen | `CANONICAL_CONTRACTS.md` §2/§3/§4/§6; blob `c0b665d7…` verified | **SATISFIED** |
| M1-3 | Gate-3 handoff boundary frozen | ASTRA:214–222 §18; D24 (`FROZEN_NOW`), D11, D25; charter §2 | **SATISFIED** |
| M1-4 | Gate-local scope/maturity/forbidden declaration | `COORDINATOR_STATE.md:13–26` | **SATISFIED** (branch-only artifact) |
| M1-5 | Executor/portfolio authority bound | `origin/main` amendment §9/§10, controller profile, `resource-policy-v2.yaml` | **SATISFIED** — but absent from the worktree tree; readable only via `git show origin/main:` |
| M1-6 | **Interfaces frozen** | no Gate-3 interface/spec/plan document exists | **NOT SATISFIED** |
| M1-7 | **Authority frozen (activation record)** | no GitHub-issue/Goal or authorization matrix for any G3 packet | **NOT SATISFIED** |
| M1-8 | **Success/failure rules frozen for Gate 3** | only the ASTRA §5 row; no testable Gate-3 acceptance rule set | **NOT SATISFIED** |
| M1-9 | Promotion record + no self-promotion | ASTRA:71–72 §5; `astra/01-gates.md` G-04 | **SATISFIED as a rule; no promotion claimed** |

**Honest reading (load-bearing):** Gate 3 is `M1_CONTRACTED` under the *thin* charter reading
(question + boundary + scope declared), but under the planning definition it cites, M1-6/M1-7/M1-8 are
unmet, so Gate 3 is arguably **pre-M1 / M1-partial**. The controller must **not** silently ratify
`M1_CONTRACTED` without surfacing this.

## M2 criteria — PROPOSED_DESIGN

Definition adopted: *"provider-neutral/local skeletons, fake seams, fixtures, test harnesses exist."*
**Documents alone satisfy only M2-1.** Baseline today: **none of M2-1…M2-10 exist.**

| # | Testable criterion | "Documents alone" check |
| --- | --- | --- |
| M2-1 | An **owner-approved** Gate-3 design/spec persisted at a recorded SHA, with approval state and a filled packet decomposition | the only doc-satisfiable item; **does not by itself satisfy M2** |
| M2-2 | Interfaces/schemas **machine-readable** in a Gate-3-local namespace (`schemas/gate3/`, `src/gate3/`) covering typed intervals, plan revisions, mapping artifact, QC envelope, `edit_qc_status` | a prose section is not an interface; fails if no validated schema/validator parses and rejects unknown fields |
| M2-3 | `git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md` still `= c0b665d7…`; no shared-contract edit | a spec that *proposes* a §3/§4 change fails this |
| M2-4 | **Fixtures defined and checked in** with declared ground truth: minimum `cfr`, VFR on a non-unit time base, boundary/endpoint, drop/duplicate, and a **discriminating** VFR case | a fixture described in prose is not a fixture |
| M2-5 | **Fake/local seams exist**: deterministic renderer adapter, deterministic probe, fake human-decision records, fake clock/decoder — all offline | an unimplemented `raise NotImplementedError` seam is named but does not exist |
| M2-6 | **Verifier wired**: an invocable Gate-3 verifier entry point exists and runs (may report failures), fail-closed | verification as a document checklist fails |
| M2-7 | **Tests present but allowed RED/skipped**: `pytest --collect-only tests/gate3` collects with **zero** collection errors; every `skip`/`xfail` carries an explicit reason | collection errors = a scaffold that does not import is not scaffolding |
| M2-8 | **No protected media, no provider/cloud, no model download/change, no production schema, no subsystem**; verifier asserts absence of `gate3` runtime/media dirs | fails if scaffolding requires a real media byte, a network call, or a model |
| M2-9 | **Gate-0 non-regression**: `PYTHONPATH=src python -m pytest tests/gate0 -q` unchanged-or-better (receipt baseline `179 passed` at `e9a51b9`) | fails if Gate-3 scaffolding mutates Gate-0 fixtures/tests |
| M2-10 | **Scaffold reversible**: new paths additive, listed in the packet's `exclusive_write_paths`, deletable without touching canonical contracts | fails if the scaffold seeds a production dependency (e.g. freezing FFmpeg) |

**Scaffoldable without protected media or the full subsystem:** typed interval/refinement interfaces
layered on Gate-0's existing `SyntheticDecoder` seam; a synthetic CFR/VFR fixture generator; a Gate-3-local
edit-plan *interface* (not a production schema); a `render_adapter` seam with a **pure in-repo
deterministic generator** (no FFmpeg dependency); mapping-artifact shape; QC report shape with
`qc_scope = technical | editorial`; fake human-decision records; a determinism/idempotency harness;
negative-case fixtures (`MIXED_TIME_BASE`, `MISSING_PTS`, `REPEATED_SOURCE_FRAME` analogues). This maps
onto catalog packets **G3-10/G3-20/G3-30/G3-40** — *provided those packets are separately authorized*,
which today they are not.

## M3 criteria — PROPOSED_DESIGN (actual synthetic deterministic verification required)

Definition adopted: *"reversible synthetic implementation and deterministic tests pass."* **Documents
alone satisfy nothing here.** Every criterion requires a recorded command whose observed result is PASS at
an immutable `CERTIFIED_CANDIDATE_SHA`.

| # | Testable criterion | Required existence |
| --- | --- | --- |
| M3-1 | The Gate-3 synthetic suite **exists and PASSES** (not skipped, not xfail) at a recorded SHA, with exact pass count and command line recorded | suite + receipt row |
| M3-2 | **Discriminating VFR temporal invariant test passes** — asserts *both* that `seconds × nominal-FPS` yields the **wrong** frame index *and* that the rational/`normalized_pts` method yields the **right** one. Discriminating data already exists (`vfr_nonunit` tb `1001/30000`, `pts=[100,15100,30100,45100]`; naive `t×30` → `100,15115,30130,45145` vs correct `0,1,2,3`). **The wrong-method assertion is not currently written as a test.** | test in `tests/gate3` |
| M3-3 | **Endpoint semantics test passes**: literal half-open `[start, end)` with no rounding; a boundary query must not blend | test |
| M3-4 | **Source-native refinement produces `source_pts`/`source_frame` only from a deterministic, source-native attempt** recording stream, PTS/frame mapping and derivation | test + refinement record |
| M3-5 | **Synthetic render→QC round trip resolves back to source**: output-frame → timeline → source-PTS/frame vs the fixture's declared pattern, with a **co-emitted mapping artifact** whose parent digest and `producer_attempt_id` equal the render's | mapping artifact + round-trip test |
| M3-6 | **`MEASURED` technical QC + deterministic `MATCHED` QC only**; evidence-class separation enforced **structurally**; `VISUALLY_OBSERVED`/`AUDIO_OBSERVED`/`EDITORIAL_INFERENCE` QC rows `NOT_OBSERVED` | validator + tests |
| M3-7 | **Reproducible from recorded inputs**, or an explicit `declared_determinism_scope` states the narrower guarantee | replay run |
| M3-8 | **Single heavy-execution lease respected** (`max_concurrent_without_new_measurement: 1`), explicitly acquired and released with recorded evidence | lease evidence record |
| M3-9 | **Persisted artifacts**: (a) run manifest with every `CANONICAL_CONTRACTS.md:151–155` field, idempotency key ≠ attempt ID, failures/omissions as rows; (b) content digests for every fixture/plan revision/render artifact/mapping artifact; (c) a receipt with scope/boundary, per-area evidence table, `CERTIFIED_CANDIDATE_SHA`, reproducibility commands, explicit `NOT_OBSERVED` list | 3 artifact classes |
| M3-10 | **Explicit non-claims recorded**: no real-media execution, no editorial `PASS`, no production renderer/toolchain promotion, no AI/model QC claim, no archive-scale readiness | receipt non-claims block |
| M3-11 | **Maturity not advanced by the run itself**; `COORDINATOR_STATE.md` still reads `M1_CONTRACTED` unless an owner promotion record exists | diff check |

**Architecture fork M3 depends on (escalated, not decided):** `CANONICAL_CONTRACTS.md:60` defines
`MEASURED` as *"Deterministic measurement/calculation **against named bytes/stream** with derivation."*
The existing Gate-0 fixtures are **checked-in JSON metadata** consumed by a `SyntheticDecoder` seam — there
is **no real ffprobe/decode path in `src/gate0`**. Whether Gate-3 `M3_SYNTHETIC_READY` requires **real
locally-generated synthetic media bytes** or whether metadata oracles suffice **changes the entire M3 test
design**. ffmpeg/ffprobe 9.0.1 are present on this host.

## M4 assessment

**NOT claimable — now, and not claimable at all under current authorization.** Two independent bars:

**Bar 1 — "all preparatory work complete" is unmet (categorically):** Gate 3 has no scaffold, interface,
fixture, verifier, test, or Gate-3 schema (zero `gate3` paths on `origin/main`; the branch adds one 26-line
state file). The planning catalog agrees: G3-50's target is *"`M3_SYNTHETIC_READY` **or**
`M4_OUTCOME_GATED_READY`"* — M4 is conditional, not the default.

**Bar 2 — the residual blocker is withheld authorization over real/protected media and real editors, not
merely "predecessor evidence."** Dependency chain (each link verified):

1. Gate-3 promotion requires *"temporal round trip and **reviewed output evidence**"* (ASTRA:69 §5 row 3).
   M4's definition permits only *"predecessor evidence/**promotion decision**"* as the remaining blocker —
   **reviewed output evidence is evidence that does not exist, not a decision.**
2. That evidence requires **human editorial decisions** on **actual outputs** (ASTRA:214–222 §18; charter
   §2; `CANONICAL_CONTRACTS.md:112–113`).
3. Actual outputs require **protected/archive media editing/export**, forbidden at this frontier
   (`COORDINATOR_STATE.md:14,19,25,26`; amendment §9; amendment §10 *"Harness model/provider choice cannot
   upgrade evidence strength or widen authorization"*).
4. The editorial layer is a **definitional exclusion, not a scheduling gap** — AI QC, ASR, subject
   detection and caption engines are forbidden, so synthetic evidence can **never** close the "reviewed
   output evidence" link.
5. Corroborating `NOT_OBSERVED`: ASTRA:252–253 §22.

**Required to make M4 claimable:** (a) an explicit owner authorization widening the boundary to
protected/archive-media edit/export for a named corpus + purpose + retention decision; (b) named human
editor(s); (c) a promoted/selected render-export toolchain justified by evidence; (d) real-data technical
and editorial QC on the produced outputs; (e) a completed owner promotion record. Until (a)–(e) exist the
correct maturity field remains `M1_CONTRACTED`.

## Failure modes and negative-evidence dispositions

**M2:** spec declined → legitimate negative evidence, park at `GOAL_NEEDS_ARCHITECTURE_REVIEW`; schema
cannot express `source_frame` without collapsing VFR into float seconds → technical failure → redesign,
**must not** edit the epoch contract; someone edits `CANONICAL_CONTRACTS.md` → **hard fail** (epoch
violation, blob ≠ `c0b665d7…`); fixture not discriminating (naive and correct methods agree) → legitimate
negative result about **fixture quality**, M3-2 is NOT satisfied, never claim it from a non-discriminating
fixture; seam cannot stay deterministic without a model/network → blocked state, do not introduce a
provider; verifier cannot be wired without touching the Gate-0 verifier → technical failure, new Gate-3
entry point; collection errors → technical failure; tests pass immediately with no RED provenance →
legitimate but **weak** (record that RED was never observed); Gate-3 scaffold breaks a Gate-0 test →
**hard fail**; scaffold freezes FFmpeg permanently → legitimate negative finding requiring owner approval.

**M3:** correct method also wrong → technical failure, block the M3 claim; naive and correct agree → the
fixture is inadequate, M3-2 not satisfied; inclusive/half-open ambiguity at the boundary → technical
failure, semantics must be frozen first; round trip lossy at a cut/transition → legitimate negative
evidence, record the **narrower** verified coverage, never narrow the claim silently (a dissolve with no
single source is a genuine mapping-class gap); mapping digest/attempt mismatch → **hard fail** (mapping
structurally invalid for that artifact); rerun digests differ → legitimate negative result *unless* covered
by `declared_determinism_scope` (over-claiming byte-identical rebuild is the failure); second heavy exec
ran concurrently → process/technical failure, the run is not M3 evidence; heavy exec blocked by environment
→ blocked state (`GOAL_BLOCKED_TECHNICAL`), exactly the Gate-0 bwrap precedent (environment absence is
`NOT_OBSERVED`, not a synthetic failure); missing manifest field/absent digest → technical failure (§6 says
failures and omissions are outputs, not absent rows); a model score assigned a class → **hard fail**;
synthetic suite passes but a real-media claim is inferred → **prohibited promotion**; synthetic suite fails
for a genuine reason → **legitimate negative evidence**, retain it, do not delete the fixture, M3 simply is
not reached.

## Non-promotion guard

**Mechanism (defence in depth, mostly structural):** (1) no automatic promotion exists (ASTRA:71 §5) —
there is no code path or computed metric that sets a maturity token; the token is a declaration in a
committed document. (2) Separation of powers: `astra/01-gates.md` G-04 *"Reviewer recommends; owner
authorizes"*; a controller, verifier, synthetic PASS, elapsed effort, or provider success cannot promote;
the controller profile says never promote child assertions merely because multiple children agree.
(3) State maintenance is not self-attested: `STATE_MAINTENANCE_PROTOCOL.md` §2 — the executing controller
*"SHOULD NOT normally update the global `01_CURRENT_STATE_AND_HANDOFF.md` as part of its own success
claim"*; an **independent reconciliation agent** verifies terminal claims and classifies evidence.
(4) The evidence-class producer gate + derivation requirement + immutable `evidence_class` + independent
replay make a synthetic technical PASS structurally unable to become an editorial or semantic claim.
(5) `qc_scope = technical | editorial` closes the "technical PASS read as approval" hole. (6) Epoch
immutability makes a shared-contract edit digest-detectable and outside Gate-3 competence.
(7) `edit_qc_status` is contract-illegal in Gate-0 success. (8) The scope line is explicit and repeated
(amendment §10; `COORDINATOR_STATE.md:25`).

**Who approves:** **the project owner** (human) — ASTRA:71–72 §5; charter:5; `STATE_MAINTENANCE_PROTOCOL.md`
§1 layer 1. Not the Gate-3 controller, not a subagent, not the Harness executor.

**What the promotion record must reference:** maturity `from` → `to`; the exact immutable evaluated run
identity — `CERTIFIED_CANDIDATE_SHA` **kept distinct** from `CLOSEOUT_HEAD_SHA` and `REMOTE_DURABILITY`;
the evaluated run's manifest/digest and exact commands + observed results; the validity, quality and
operations/resource results recorded **separately**; the safety/policy result (no protected media,
provider/cloud call, model change, or egress); an explicit enumeration of what remains `NOT_OBSERVED`; the
exact next bounded question authorized **and what is not**; the approval authority identity and decision
time; and the repository path of the record itself.

A synthetic PASS with none of the above changes **nothing**.

## Unresolved — needs human decision

1. **Ladder grounding.** Options: (a) adopt the planning one-line semantics verbatim as Gate-3-applicable
   `PROPOSED_DESIGN` via an owner-approved Gate-3 spec **[recommended — cheapest, invents nothing]**;
   (b) author a charter-level §4 definition (durable-invariants change); (c) promote the planning roadmap
   to canonical `main` first. **Without this, no M2/M3 criterion has adopted authority.**
2. **Is Gate 3 actually M1?** Options: (a) declare Gate-3 M1 criteria explicitly and re-confirm M1
   **[recommended]**; (b) treat Gate 3 as pre-M1; (c) leave the ambiguity recorded. **The controller should
   not silently ratify `M1_CONTRACTED`.**
3. **The M3 substrate fork (highest technical consequence).** Real generated synthetic media bytes vs
   checked-in metadata oracles. Options: (a) require generated media bytes (stronger, satisfies §2
   literally, needs the single heavy lease); (b) accept metadata oracles on Gate-0 precedent (risks a
   `MEASURED` claim without named bytes); (c) require bytes only for the round-trip/render legs.
4. **Authorization for Gate-3 scaffolding.** G3-WP1 is architecture-only, yet `COORDINATOR_STATE.md:20`
   contemplates scaffold work. No authorization matrix or Goal/issue record authorizes any G3 packet.
   Options: (a) keep architecture-only and stop; (b) authorize G3-10/G3-20 only; (c) authorize
   G3-10…G3-40. **The G3-WP1 authorization itself exists only in the controller prompt, not in the
   repository.**
5. **Formalise the M4 cap** in `COORDINATOR_STATE.md` + handoff so no future session re-litigates it.
6. **First synthetic render adapter** — pure in-repo generator vs labelled reversible FFmpeg path.
7. **Heavy-lease evidence** — who holds the lease during M3, and in what artifact is acquire/release
   recorded so concurrency ≤ 1 is *observable* rather than asserted?
8. **`qc_scope` composition** — Gate-3-local field vs new contract epoch vs implicit (risk: technical
   `PASS` misread as editorial approval).

## What the child could not verify

Whether the planning-branch ladder was ever offered to and accepted/rejected by the human owner (no
approval or rejection record found). Whether any Gate-3 work package is authorized (no record in the
repository). Whether Gate-0's suite currently passes — **not run** (write-restricted; running pytest would
emit caches), and the receipt's `e9a51b9`/`179 passed` is later work not in this worktree, so Gate-0's M3
claim is recorded as **matched execution evidence, not independently re-observed**. The `.venv-gate0`
environment referenced by the reproducibility commands is **absent**. FFmpeg/OTIO determinism unverified.
Real-media frame accuracy, crop, ASR/captions, audio policy, AI QC, archive scale, model benchmarking all
`NOT_OBSERVED`. Whether §3/§4 can express `qc_scope` or a third mapping class is a contract-owner question.
`external/` is not materialized (`copied=0 verified=0 failed=132`). No file written, no commit, nothing
modified.
