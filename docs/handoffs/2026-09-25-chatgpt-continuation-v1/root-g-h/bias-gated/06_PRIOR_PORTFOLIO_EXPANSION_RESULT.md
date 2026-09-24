Reconstruction complete. Here is the owner-reviewable design. Nothing was created, branched, materialized, or mutated.

---

# PORTFOLIO EXPANSION DESIGN

**STATUS=PORTFOLIO_EXPANSION_DESIGN_READY_FOR_OWNER_REVIEW**

## Evidence base (Git as current mutable truth)

```
CURRENT_MAIN_SHA=d3b477db97541d7cd2775e7c42381eb4875de519
CURRENT_RECONCILIATION_SHA=8cdab8fba7450e9f3c4af08e5050bd8b80af05ec
```

The reconciliation branch is **6 commits ahead of main, docs-only, +121 lines in exactly 2 files** (`01_CURRENT_STATE_AND_HANDOFF.md`, `02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`). Merge-base with main is main itself. It is read-only evidence for this turn; not merged. Its newest recorded frontier (`77d48507` Root E, `2d812d7d` Root F) is **stale** against live remote heads, so I treated live remote heads as authoritative.

```
CURRENT_ROOT_HEADS:
A=e4ba2d393c586237a7b798cf4642f9a91aefbcc8  (substantive)  bookkeeping head efa393fcbad5469c579c2b2728faba7b247cb6d0
  branch execution/execution-portfolio-20260924-v1/g0-rev18-recovery-v2
  Task 1 ACCEPTED; Task 2 READY; V7 DAG Tasks 2–16 unstarted. MOVING.
B=c308fe2b8e2a942bbe995e454c044c284de1b1f4   TERMINAL (GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS) ✔ matches expected
C=6ce41c7a9204eadace99b552af2b384a78a2cafb   TERMINAL (GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS) ✔ matches expected
D=332bce40bae94a636d32e02f82b8467d8ae41645   FROZEN (capability code head bd291c8b8fe13ff28e6f9eae9859a1985ebab295) ✔ matches expected
E=0f46817ce89548eb9a6d6e67d2fe4a6d5f4cd2d8   SYNTHETIC_ONLY_NOT_CERTIFIED_OPEN_FINDINGS. MOVING.
F=65c61b30ca6e32447732e7f874f3b0c77cd02b6c   ROUND_BUDGET_EXHAUSTED (40/40); Task 5 candidate 950c864b UNACCEPTED.
```

Verified by direct `git diff` against each root's own base (not the portfolio anchor):

| Root | Actual write surface | Overlap |
|---|---|---|
| A | `src/gate0/feasibility/**`, `tests/gate0/unit/**` (4 paths) | none |
| E | `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**` (+2 docs) | none |
| F | `src/gate2/**`, `schemas/gate2/**`, `tests/gate2/**` (+2 docs) | none |

**No same-file overlap among A, E, F.** A false "Root F violated its domain" reading is available if you diff F against the portfolio anchor `b54f6e2` instead of F's own base `6ce41c7a`; F's ancestry through B→C legitimately carries those `src/vip_fvs/**` blobs. Corrected here so it is not recorded as a defect.

## Candidate falsification (Section 9 hypotheses, tested — not accepted)

| # | Candidate | Verdict | Decisive evidence |
|---|---|---|---|
| G | Real-source editorial contract closure | **ACCEPT (one root, both fronts)** | `D-PROV-1` and `D-REALPLAN-1` both reproduced; both files byte-identical main↔D; no D dependency |
| H | Workspace verifier generalization | **ACCEPT (bounded, not architectural)** | Independently recorded as `E-DELTA-2` "TRUE_SHARED_CONTRACT_DELTA" by Root E; verifier reproduced failing on main |
| I | Stable B/C/D convergence analysis | **DEFER/FOLD** | Inputs not final (E, F moving); known deltas already enumerated in durable records |
| J | Full portfolio integration | **NOT READY — HARD_DEPENDENCY** | Requires final E/F + G/H outputs |
| K | PyTorch / test-runtime cleanup | **REJECT (non-root ENABLE)** | `DEFERRED`, severity `LOW`, blocking=false by portfolio's own record |

### G evidence, precisely

- **D-REALPLAN-1 (reproduced, not guarded anywhere).** `src/vip_fvs/real_plan.py:194–199` accepts `plan_revision`; `:229` projects `decision.target_plan_revision` into `EditorialDecision.decided_on_revision`; the argument is then used uncompared at `:230` and `:234`. The only guard is `src/gate3/plan.py:94` — `if not 1<=d.decided_on_revision<=self.plan_revision` — an **upper-bound range check, not equality**. `src/vip_fvs/human_decision.py:66–68` validates positive-int only. Root D *did* implement the exact fail-closed equality for the synthetic path (`build_edit_plan` gained `if getattr(decision,"decided_on_revision",None)!=plan_revision: raise`), but **never for the REAL path** — that is precisely D-REALPLAN-1's shape.
- **D-PROV-1 (reproduced, narrower than Root D's wording).** `_source_pts_interval` (`:180–188`) checks only that the locator `pts` is a member of `_observed_pts`; it never compares the locator's `timebase_num/den` (present on `SearchHit`) with `probe.timebase_num/den`, which are **independently derived** (`src/vip_fvs/real_source_probe.py:188` from the probe stream vs `src/vip_fvs/refinement_adapter.py:151–153` from `media_timescale`). `_observed_pts` (`:139–177`) unions `pts_ticks` + frame `best_effort_timestamp/pts/pkt_pts` + packet `pts` into one sorted set at `:176`, so a packet-only tick can define an authoritative boundary. Exactness is only *partially* contained: `:268` compares integer endpoints, and `:242/:287` always publish the **probe** timebase. The published authority is therefore probe-coordinate while the boundary was selected in a possibly-different locator coordinate — residual defect is interval correctness, not authority laundering. The `request.refinement_adapter` injected seam (`:46`, `:247`) makes a coinciding-tick wrong interval publishable in test-facing paths.

### H evidence, precisely

- `scripts/verify-workspace.sh:247–250` hard-codes `! -path 'src/README.md' ! -path 'src/gate0/*'`; I ran it on canonical main and reproduced **`EXIT=1` with exactly 1 failure**: `unexpected source file exists outside authorized paths: src/vip_fvs/real_receipt.py`. On execution branches the finding list adds the branch check.
- **Correction to the problem statement:** the allowlist is *not* the only red check overall. `:70` (`branch == main`) fails by design on every execution branch, and `:154` reference-pack integrity, `:208` prototype `.env.local`, `:257` `gh` network/auth are **checkout/environment-dependent, not branch-content-dependent**. So H's honest objective is narrower than "make the verifier pass on execution branches": it is "make the source-authorization check truthful". H must **not** be scoped as "get to exit 0".
- `src/README.md` is still a Phase-0 placeholder ("Production source is intentionally absent during Phase 0. This directory is reserved…") while 86 Python files live in `src/gate0`, `src/gate3`, `src/vip_fvs`, and `src/gate1`/`src/gate2` on execution branches. The verifier's own README lifecycle assertion (`:115–120`) passes only because the stale strings are still present. This is the same class of drift as H's allowlist.

## SIX_CYCLE_SUMMARY

Builder→Critic→Refinement. Critic was falsification-directed; an independent read-only falsifier lane attempted to refute the load-bearing claims and **refuted one scope claim** (H's "single failure") and **corrected one mechanism claim** (D-PROV-1's harm is interval correctness, not authority laundering). Verdict: lead self-review plus one independent adversarial lane; not a full independent audit.

**CYCLE 1 — FRONTIER RECONSTRUCTION.** *Builder:* derived remaining work from live heads + handoffs (A Tasks 2–16; E open T9-1/T9-2/T12-2/E-DELTA-3 + unre-reviewed remediation; F Tasks 5–11; `PROB-SEMCORE-PYTORCH-TEST-RUNTIME`; `D-PROV-1`; `D-REALPLAN-1`; `D-ENV-1`). *Critic:* rejected already-completed work (B, C terminal and re-verified), scientifically/authority-gated work (real benchmark, real workload, protected media, provider, Gate promotion — `PARKED_UPSTREAM_DEPENDENCY`), and stale-recording-only work (Root E's `state.json` `current_head_sha` lag is bookkeeping, not product). *Refinement:* real remaining **executable** frontier = A Tasks 2–16, E open findings, F Task 5 review→Task 6–11, plus exactly two unowned fail-closed contract defects.

**CYCLE 2 — ROOT CANDIDATE GENERATION.** *Builder:* proposed K, G, H, I, M (test-harness config), N (branch-hygiene closure), J. *Critic:* rejected N — `resource-policy-v4.yaml` records `branch_hygiene: separate_future_task`, `deletion_authorized_by_this_policy: false`; rejected M — no isolated write domain (repo-root config touching every test subtree, destabilizing E/F in-flight acceptance evidence); rejected K — `DEFERRED`, `LOW`, `blocking=false`. *Refinement:* survive only G, H, I, J.

**CYCLE 3 — DEPENDENCY / WRITE-DOMAIN FALSIFICATION.**

| | Verdict |
|---|---|
| G | **INDEPENDENT** (write-disjoint from A/E/F; four paths untouched by any branch). Consumes B/C/D terminal surfaces **read-only**, identical at main |
| H | **INDEPENDENT** (nobody touched `scripts/verify-workspace.sh`; needs no root contract) |
| I | **SOFT_DEPENDENCY** on E/F terminality, not on their product contract |
| J | **HARD_DEPENDENCY / BLOCKED** |

Attempted and failed: active A/E/F overlap (none); shared-contract collision (none); same-file overlap (none); stale-base risk (G/H branch from `d3b477db`, identical to every relevant blob); hard-dependency-disguised-as-independent (G was tested for a hidden D dependency — **none**: `real_plan.py` imports only `gate3.*`, `.human_decision`, `.review_bundle`; all `.payload` fields it reads exist at main).

**CYCLE 4 — WALL-CLOCK VALUE.** *Builder:* only G touches a defect that could invalidate an already-accepted real-source milestone. *Critic:* H's value is not throughput — it is that the verifier is currently **always-red on every execution branch**, which per AGENTS.md item 20 / TF makes a required pre-push gate permanently bypassed-by-exception; its throughput benefit is zero-to-small. I is cheap now but its commit-point is not final; re-running it later costs less than acting on a stale integration order. *Refinement:* rank **G > H >> (I folded) > (J deferred)**. No rank uses root count or agent count.

**CYCLE 5 — AUTHORITY / SAFETY.** *Builder:* defined permitted execution for G and H. *Critic:* searched both for any need of protected/archive media, provider/model calls, checkpoint download, production export, Gate promotion, destructive Git, canonical-main merge, or unauthorized shared-surface mutation — **none required**. Removed from H's scope: the obligation to drive the verifier to exit 0 (would require touching reference-pack materialization, `gh` network, and the branch check, i.e. widening authority). Narrowed G's write domain to **exactly the two named modules plus new dedicated test files** — no new `src/vip_fvs/*` module, since the existing authorization names only those two paths and an undeclared module would be unauthorized source expansion.

**CYCLE 6 — PORTFOLIO COMPOSITION.** *Builder:* composed the best wave. *Critic:* asked whether G and H should combine, split, or defer. **Do not combine** — G is product code under `src/vip_fvs/**` and H is tooling under `scripts/**`; a single root would need a mixed domain and would put a verifier change and a temporal-authority change on one acceptance record. **Do not split G** — both fronts are the same defect class (missing fail-closed validation) at the same seam (real-source prepare → plan), on two files that no other branch owns; splitting would create two micro-roots with duplicated context for no wall-clock gain; the task instruction's own default is one root absent evidence of materially independent milestones, and evidence points the other way. **Defer I and J.** *Refinement:* minimum root set = 2.

```
RECOMMENDED_NEW_ROOT_COUNT=2
```

---

## ROOT 1 of 2

```
ROOT_LABEL=Root G
ROOT_ID=root-real-source-editorial-contract-closure
GOAL_ID=goal-20260925-real-source-editorial-contract-closure
MILESTONE=Close the real-source temporal-authority and decision-to-plan revision-binding
          contract deltas (D-PROV-1, D-REALPLAN-1) as one fail-closed milestone, so the
          REAL prepare -> refine -> human decision -> versioned plan seam cannot emit a
          plan whose authority coordinates are not the measured source coordinates.
PARALLEL_CLASS=INDEPENDENT
EXPECTED_BASE_SHA=d3b477db97541d7cd2775e7c42381eb4875de519
UPSTREAM_DEPENDENCIES=
  - Root B terminal c308fe2b… and Root C terminal 6ce41c7a… — READ-ONLY frozen consumed
    surfaces (SearchHit carries timebase_num/timebase_den; retrieval_adapter returns
    tuple[SearchHit, ...]); identical at main, so no rebase risk.
  - Root D terminal 332bce40… / capability head bd291c8b… — SOFT_DEPENDENCY on delivered
    semantics only. real_source_service.py and real_plan.py are byte-identical
    (7840268a…, 02a5798d…) at main and at D. G must NOT hard-depend on D's mutable
    contract and must NOT modify editorial_plan.py (D's synthetic-path fix).
WRITE_DOMAIN=
  src/vip_fvs/real_source_service.py
  src/vip_fvs/real_plan.py
  tests/vip_fvs/unit/test_real_source_temporal_authority.py   (new)
  tests/vip_fvs/unit/test_real_plan_revision_binding.py       (new)
  .orchestration/portfolios/execution-portfolio-20260924-v1/goals/<G goal>/**  (own state/handoff/handoff lanes)
  docs/superpowers/specs/2026-09-25-root-g-real-source-editorial-contract-closure-design.md  (new, root-scoped name)
  docs/superpowers/plans/2026-09-25-root-g-real-source-editorial-contract-closure-implementation-plan.md (new)
  *** NO NEW src/vip_fvs/* MODULE. NO EDIT to tests/vip_fvs/unit/test_real_source_service.py
      or tests/vip_fvs/unit/test_real_plan.py (frozen Root-D-owned files). ***
READ_ONLY_CONSUMED_SURFACES=
  src/vip_fvs/refinement_adapter.py (measured-table construction; the containment check)
  src/vip_fvs/real_source_probe.py (measured probe timebase)
  src/gate3/pts.py, src/gate3/refinement.py, src/gate3/plan.py (EditPlanRevision range guard)
  src/vip_fvs/human_decision.py (HumanDecisionArtifact payload; positive-int-only validation)
  src/vip_fvs/review_bundle.py
  experiments/persistent_local_index/search.py (SearchHit)
  All of Root D's changed files (editorial_plan.py, human_decision.py, schemas/vip_fvs/human_decision.json)
PROHIBITED_SCOPE=
  no provider/cloud calls; no model download; no protected/archive media; no source mutation;
  no production render/export; no Gate promotion; no canonical-main merge; no sibling-branch
  mutation; no edit to any src/gate0|gate1|gate2|gate3 path; no edit to Root D's declared
  write paths; no new source module; no optional-dependency installation; no real-media run.
ACCEPTANCE_EVIDENCE=
  1. RED first, at assertion level, on the unmodified base: a locator/probe timebase-mismatch
     fixture and a decision(target_plan_revision=k)/plan_revision=m!=k fixture must both be
     ACCEPTED by current code and asserted to be refused.
  2. GREEN: both fixtures refuse with distinct typed reasons.
  3. Boundary-precision tests: packet-only PTS must not establish an authoritative half-open
     boundary; frame-presentation evidence must; no nominal-FPS or seconds arithmetic anywhere;
     endpoint semantics stay half_open; time_domain stays source_pts.
  4. D-PROV-1 mechanism proof: demonstrate the published refinement interval is expressed in
     the same measured timebase as the probe, and that a locator timebase disagreement is
     refused rather than silently reinterpreted.
  5. Focused regression: tests/vip_fvs/unit + tests/vip_fvs/integration + the recorded
     real-source acceptance entrypoints (test_real_source_prepare.py, test_real_preview_cli.py,
     test_local_preview_real_tools_generated.py, tests/vip_fvs/adversarial/test_temporal_authority.py).
  6. Deterministic: py_compile / compileall, git diff --check, JSON parse of touched artifacts.
  7. High-confidence secret scan; changed-path scope audit confined to the declared domain.
  8. Both deltas recorded as RESOLVED with the closing commit SHA, or restated as a narrower
     PRODUCED_CONTRACT_DELTA with the reason it could not be closed here.
WHY_IT_SHORTENS_CRITICAL_PATH=
  The only bounded product work still reachable without new owner authorization, new
  measurement, or protected media is the real-source/editorial contract closure. D-PROV-1
  and D-REALPLAN-1 currently sit as unowned open contract boundaries that any future
  convergence must resolve before the real-source vertical slice can be called
  contract-coherent. Every real-media or Gate-promotion step is authority-gated behind
  them. No parallel root existed to consume that work, so it is pure wall-clock gain and
  it de-risks the convergence wave rather than moving work around.
CONVERGENCE_IMPACT=
  Produces ZERO new shared-contract deltas if the fix stays validation-only (fail-closed
  refusal added; no schema field, no signature change, no stored-artifact shape change).
  It CLOSES two recorded deltas instead of adding to the delta set, which strictly shrinks
  the later integration root's reconciliation surface. If G concludes that the real path
  also needs Root D's prior-revision chain semantics for plan_revision>1, that becomes a
  new PRODUCED_CONTRACT_DELTA and a hard dependency on D — record it, do not implement it
  inside D's domain.
ARCHITECTURE_CLASSIFICATION=BOUNDED
```

## ROOT 2 of 2

```
ROOT_LABEL=Root H
ROOT_ID=root-workspace-verifier-authorization
GOAL_ID=goal-20260925-workspace-verifier-authorization
MILESTONE=Replace the hard-coded Gate-0-only source allowlist in scripts/verify-workspace.sh
          with a fail-closed, execution-portfolio-aware authorization check whose authorized
          source roots are explicitly declared and traceable to authorizing records, so the
          source-boundary check is truthful on every execution branch instead of
          permanently red.
PARALLEL_CLASS=INDEPENDENT
EXPECTED_BASE_SHA=d3b477db97541d7cd2775e7c42381eb4875de519
UPSTREAM_DEPENDENCIES=
  - None on any root's product contract. Reads the portfolio manifest and root task
    packets (.orchestration/portfolios/<portfolio>/...) as authorization inputs, plus
    Root E's recorded E-DELTA-2 as the defect provenance.
WRITE_DOMAIN=
  scripts/verify-workspace.sh
  the new declarative authorization manifest (exact path chosen by the approved spec)
  a bounded verifier test surface (bash-fixture and/or pytest-static, chosen by the approved spec)
  README.md — ONLY if the approved spec concludes the README lifecycle assertion (:115-120)
    must move in the same change; otherwise leave it and record the stale assertion as a
    separate bounded ENABLE item.
  src/README.md — ONLY if the approved spec concludes the Phase-0 placeholder text must be
    corrected in the same change. Recommended to include, because that text is the stale
    premise the allowlist was written against; keep it to a factual status correction.
  .orchestration/portfolios/execution-portfolio-20260924-v1/goals/<H goal>/**  (own state/handoff)
  docs/superpowers/specs|plans/2026-09-25-root-h-workspace-verifier-authorization-*.md  (new, root-scoped names)
READ_ONLY_CONSUMED_SURFACES=
  .orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json
  .orchestration/portfolios/execution-portfolio-20260924-v1/authority/**
  .orchestration/portfolios/execution-portfolio-20260924-v1/goals/*/task-packet.json
  docs/INDEX.md, docs/project/01_CURRENT_STATE_AND_HANDOFF.md, AGENTS.md
  reference-pack/** (integrity check inputs; never rewritten)
PROHIBITED_SCOPE=
  MUST NOT relax the allowlist to `src/**`, to a wildcard, or to "whatever directories
  currently exist" — that converts a fail-closed check into no check. MUST NOT delete,
  weaken, or bypass any existing verifier check. MUST NOT change the branch check (:70) to
  make non-main checkouts pass, and MUST NOT touch reference-pack materialization (:154),
  prototype .env.local (:208), or gh/network logic (:257) to engineer a green exit. MUST NOT
  edit any src/gate* or src/vip_fvs path. No provider/cloud, no model download, no protected
  media, no Gate promotion, no canonical-main merge, no destructive Git, no force push.
ACCEPTANCE_EVIDENCE=
  1. RED first: a fixture checkout whose observed source roots are authorized must be
     ACCEPTED, and one with an undeclared/unauthorized source root must be REJECTED; the
     current hard-coded script must fail the first and (on a gate branch) also mis-report.
  2. GREEN: both fixture cases behave correctly; the manifest-missing, manifest-malformed,
     wildcard-root, and empty-declaration cases all fail closed.
  3. Truthfulness checks: a declared root that cannot be traced to an authorizing record is
     refused; an observed root absent from the declaration is refused; the verifier reports
     the *specific* undeclared path.
  4. Live verification: run the modified verifier on canonical main and on at least one
     execution branch (e.g. the F or E worktree), and report the complete before/after
     finding list — explicitly separating fixable-by-this-change findings (source
     authorization) from environment/branch-dependent ones (branch==main, reference-pack
     materialization, prototype .env.local, gh network). Do NOT claim a green exit.
  5. Static/deterministic: shellcheck-or-equivalent syntax check, git diff --check, JSON
     parse of the manifest, high-confidence secret scan, changed-path scope audit.
WHY_IT_SHORTENS_CRITICAL_PATH=
  Modest but real, and it is a safety-surface repair rather than a throughput trick. The
  verifier is the repository's source-boundary enforcement point, and it is currently
  factually wrong about which source roots are authorized; every root (A, B, C, D, E, F)
  has been recording "verifier EXIT_1 with the four pre-existing applicability failures"
  as an accepted exception. A permanently-red required gate is a bypassed gate. Restoring
  its truthfulness removes a recurring per-root adjudication cost and re-establishes a
  real pre-push source-boundary check for the convergence wave.
CONVERGENCE_IMPACT=
  Touches no shared product contract and no Gate subtree — the only shared surface is the
  verifier itself, which no other root may edit (Root F's handoff explicitly forbids it:
  "Do not modify the shared verifier in Root F"; Root E recorded it as unedited
  TRUE_SHARED_CONTRACT_DELTA E-DELTA-2). It resolves E-DELTA-2 rather than deferring it.
  Watch: if the declared manifest becomes a shared file that other roots must update when
  their domains change, that is a new coupling — the spec must either derive the allowed
  roots from existing authorizing records or make manifest updates an explicit
  Worktree-Admin action, not an ordinary root edit.
ARCHITECTURE_CLASSIFICATION=BOUNDED
```

---

## REJECTED_OR_DEFERRED_CANDIDATES

| # | Candidate | Disposition | Reason (evidence) |
|---|---|---|---|
| K | PyTorch/test-runtime ENABLE root | **REJECTED as a root** | `PROB-SEMCORE-PYTORCH-TEST-RUNTIME` is `DEFERRED`, `severity: LOW`, `blocking: false`, `open-problems.json`: `DEFERRED_NON_BLOCKING_FOR_MULTISOURCE_FRONTIER`. NOT on the critical path. Ordinary root-owned v4 prerequisite work. (Confirmed: `torch` and `jsonschema` import-checked absent in `.venv` and `.venv-gate0`.) |
| J | Full portfolio integration | **DEFERRED — HARD_DEPENDENCY** | Needs final A/E/F heads plus G/H outputs; G and H do not exist yet. Creating it now would be an integration root with nothing to integrate. |
| I | Stable B/C/D convergence analysis | **DEFERRED / FOLDED into the future integration root's CONVERGENCE_ANALYSIS phase** | Its commit-point is not final while E and F are moving; its known content is already durably enumerated (B's 3 produced deltas in `manifest.json`; C consumed B at `52c4ffde` and declared 2; D declared `D-PROV-1`/`D-REALPLAN-1`, now owned by G). The Git-visible part is mechanical and was already derived here in minutes. Highest-value semantic part needs final heads. |
| M | Test-harness / pytest configuration + schema-oracle layer | **REJECTED (no isolated write domain)** | No `pytest.ini`/`pyproject.toml`/`setup.cfg`/`tox.ini` exists; 4+ duplicated `conftest.py`; Root F already had to take "one authorized plan deviation" to add `tests/gate2/conftest.py`. But the write domain is repo-root config plus `tests/conftest.py`, which is global test-collection behavior affecting E and F's in-flight acceptance evidence — high regression/collision risk for low gain. The schema-oracle half is *inside* Root E's and Root F's own domains (E records `T9-1`, `T12-2` remainder, and "`evaluation_envelope.json` … never validated"; F records "No JSON-Schema validator (jsonschema) is installed"). |
| N | Branch-hygiene / `.orchestration` maintenance closure | **REJECTED — not authorized** | `resource-policy-v4.yaml`: `branch_hygiene: separate_future_task`, `deletion_authorized_by_this_policy: false`. AGENTS.md item 41–51 territory. 384 registered worktrees exists but destructively cleaning it is explicitly out of scope. |
| — | README / repo-status docs refresh | **DEFERRED as a bounded ENABLE item** | `README.md` still asserts "GATE-0 IMPLEMENTATION SPECIFICATION … ready for execution review" and `src/README.md` still says "Production source is intentionally absent during Phase 0. This directory is reserved…" while 86 Python files exist under `src/`. Real drift, low critical-path value. Optional rider on H's spec only if it stays a factual status correction. |
| — | Un-staling the reconciliation branch's frontier text | **DEFERRED** | `8cdab8fb` records Root E at `77d48507` and Root F at `2d812d7d`; live heads are `0f46817c` / `65c61b30`. Reconciliation-owner work per `STATE_MAINTENANCE_PROTOCOL.md` §2, not an execution root. |
| — | Root E's `state.json` / Root F's `handoff.json` bookkeeping lag | **DEFERRED to the owning roots** | E: `state.json` still carries `current_head_sha=9767f83a`. F: `handoff.json` still says Task 2 review-pending and `STOPPED_BY_AUTHORITY` while the additive `handoff-deepseek-status-20260925.json` supersedes it. Never fixable from a sibling root. |

## RECONSIDERATION_TRIGGERS

1. **J (integration root) → READY** when: A reaches Task 16 terminal, E reaches a terminal verdict (its open T9-1/T9-2/T12-2/E-DELTA-3 either closed or explicitly accepted-with-findings), F completes Tasks 5–11 or parks at budget, **and** G and H are accepted.
2. **I (convergence analysis) → READY** at the same instant as trigger 1, or earlier if E and F both stop advancing for a full checkpoint cycle; scope it read-only and bounded to B/C/D/E/F changed-path + interface + consumed-vs-produced delta graph.
3. **G needs a hard D dependency** if G's spec concludes that `plan_revision > 1` on the REAL path requires Root D's prior-revision chain semantics (`prior_revision` must have the same `plan_id` and immediately precede). Then G must be re-based onto D's terminal `332bce40` as a declared dependency base and D's `build_real_edit_plan` becomes a HARD_DEPENDENCY surface.
4. **G must split into two roots** only if evidence shows the provenance/timebase front and the revision-binding front are materially large independent milestones (e.g. either needs its own spec, its own multi-day front, or a distinct shared-contract delta). Current evidence says no: same defect class, same seam, ~650 lines across two files.
5. **H escalates to ARCHITECTURAL** if the fail-closed design cannot derive authorized roots from an existing authorizing record and must instead introduce a new governance manifest that other roots must maintain when their write domains change. That converts H from bounded tooling into a shared-surface change and it must come back for owner review.
6. **M becomes a legitimate ENABLE root** only after E and F reach terminal frontiers (removing the in-flight acceptance-evidence collision risk) **and** a root exists whose write domain legitimately covers repo-root test configuration.
7. **K becomes actionable** if a real workload/fault campaign (J) is authorized and torch becomes a genuine prerequisite for a load-bearing verification rather than 5 unchanged embedding tests.
8. **New roots become available** if the owner authorizes any of: real-media non-production run, Gate-0 terminal receipt, Gate-2 real workload, Gate-1 real benchmark. All four are currently `NOT_AUTHORIZED` / `NOT_OBSERVED`.
9. **Verify the stale README strings before relying on the verifier's own lifecycle check**: the check at `:115–120` passes *because* the README is stale. If H corrects the README, that check will need a matching update in the same change.
10. **Re-check E-DELTA-3** (`operation` axis-eligibility, `NEEDS_ARCHITECTURE_REVIEW`) — it is a genuine ambiguity in the frozen Gate-1 authority, not implementation work, and a new root must not be created to resolve it.

## PORTFOLIO_EXTENSION_RECOMMENDATION

```
PORTFOLIO_EXTENSION_RECOMMENDATION=EXTEND_EXISTING_V1
```

Reasoning (smallest architecture that preserves one coherent convergence DAG):

- Both new roots branch from the **same frozen anchor** `d3b477db` as A, E, and F, and both consume B/C/D terminal surfaces. They therefore belong to the same dependency graph, the same convergence policy (`convergence/policy.json`, `root_to_root_merge: PROHIBITED`), and the same eventual single integration root.
- A separate portfolio would create a **second convergence DAG** and a second `convergence/policy.json`, forcing cross-portfolio reconciliation of surfaces that are already reconciled by construction. The charter (`00_PROJECT_CHARTER.md:120`) requires "one controlled portfolio-integration path".
- A separate portfolio would also need its own anchor, authority set, manifest, and Problem namespace — additional ceremony with no wall-clock benefit, contrary to `THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:109` ("Do not create ceremony-only artifacts").
- **Reversal condition:** create a new portfolio only if the new roots require a different anchor base SHA, a materially different resource policy, or a different convergence policy. Neither G nor H does.

The existing `authority/root-expansion-authorization-20260924-v1.json` names only D/E/F and must **not** be rewritten. The `manifest.json` `status` (`D_E_F_MATERIALIZED_READY`), `root_topology`, and the new roots' task packets require a serialized Worktree-Admin update (TF:111, TF:113).

**Process conflict recorded:** `dispatching-parallel-agents` and `subagent-driven-development` methodologies both presuppose per-task independent review gates. `THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:21/:33/:656/:658` explicitly prohibits intermediate review/certification as the ordinary loop and forbids generic subagent-driven-development as the governing workflow. Repository process authority was followed; the methodology mirror was used read-only for brainstorming, decomposition, and dispatch shape only. `.agents/**` was not modified, moved, added, or committed.

```
NEW_ROOT_EXPANSION_AUTHORITY_NEEDED=YES
```

## PROPOSED_ADMIN_ARTIFACTS_AFTER_OWNER_APPROVAL

Created on the **bootstrap/admin branch only** (not main), under `.orchestration/portfolios/execution-portfolio-20260924-v1/`:

1. `authority/root-expansion-authorization-20260925-v2.json` — new record, `record_type: OWNER_AUTHORIZED_ROOT_EXPANSION`, `supersedes: null` (additive amendment), carrying for each of G and H: `label`, `root_id`, `goal_id`, `base_sha`, `branch`, `worktree`, `authorized_scope`, `exclusive_write_paths_or_domains`, `preserved_constraints`, `dependency_class`, `authorization_source`; plus `explicit_prohibited_scope` copied forward verbatim from v1 and **extended** with H's specific bans (no wildcard allowlist, no weakening of existing checks, no exit-0 engineering, no branch-check relaxation) and G's specific bans (no new source module, no edit to Root-D-owned files).
2. `manifest.json` update — append G and H to `roots[]` and `root_topology[]` with `parallel_class: INDEPENDENT`, `launch_state: READY`, exact `initial_head_sha: d3b477db…`; and set `status` to reflect the new topology. Record the prior status as a prior-snapshot field per the existing convention.
3. `goals/goal-20260925-real-source-editorial-contract-closure/task-packet.json` — G's full packet (`parallel_class`, `exclusive_write_paths_or_domains`, `expected_read_paths`, `frozen_refs` with blob SHAs, `prohibited_scope`, `required_acceptance_outcomes`, `expected_test_entrypoints`, `heavy_resource_restrictions`, `no_main_merge_rule: true`, `no_sibling_branch_mutation_rule: true`, `stale_base_rule`).
4. `goals/goal-20260925-workspace-verifier-authorization/task-packet.json` — H's equivalent packet.
5. `problems/` — no new Problems required to open the wave; `D-PROV-1` and `D-REALPLAN-1` open as G's `relevant_problem_ids` and are closed by G, not duplicated.
6. **Not** created: no edit to `root-expansion-authorization-20260924-v1.json`; no edit to `convergence/policy.json`; no canonical-main commit.

Then G and H each write their own approved spec and plan (`docs/superpowers/specs|plans/2026-09-25-root-g-…`, `…root-h-…`) on their own branches, using root-scoped filenames so E and F's concurrent `docs/superpowers/**` writes cannot collide.

## MATERIALIZATION_ORDER

Worktree/ref topology changes are serialized (TF:111, TF:113; `resource-policy-v4.yaml`: `worktree_administration: SERIALIZED`).

1. Owner approves this design.
2. Record `authority/root-expansion-authorization-20260925-v2.json` (admin/bootstrap branch).
3. Update `manifest.json` + write both task packets (same serialized admin step).
4. Verify the amendment record: exact base SHA, disjoint write domains, no A/E/F overlap, no D-domain overlap.
5. Materialize **G's** branch + worktree from exactly `d3b477db97541d7cd2775e7c42381eb4875de519`. Verify `git rev-parse` equals the declared base before any writer action.
6. Materialize **H's** branch + worktree from exactly `d3b477db97541d7cd2775e7c42381eb4875de519`. Same verification.
7. Launch G and H (they are mutually independent and dependency-safe against A/E/F).
8. Rolling frontier: do not wait for a wave barrier. As each accepts, checkpoint its own branch, update its own handoff/state, close its children, and re-evaluate triggers 1–3 above.

## ROOTS_SAFE_TO_LAUNCH_IMMEDIATELY_AFTER_MATERIALIZATION

- **Root G** — `INDEPENDENT`. Base `d3b477db`; zero write overlap with A, E, F, or D; no required dependency on any mutable contract; all consumed B/C/D surfaces byte-identical at main. Subject only to G's own spec/plan approval.
- **Root H** — `INDEPENDENT`. Base `d3b477db`; no other branch has touched `scripts/verify-workspace.sh`; reads only authorization records. Subject only to H's own approved spec that fixes the exact manifest path and the fail-closed rule.

Both may run concurrently with A, E, and F. Total concurrent product-writer roots become 5 (A, E, F, G, H). `resource-policy-v4.yaml` sets `same_branch_writer_roots: 1` (satisfied — five distinct branches) and `heavy_local_exec.max_concurrent_without_new_measurement: 1`. Since **G's acceptance evidence must be local/synthetic, generated-fixture based and H's is static/shell-level, neither claims a heavy-execution lease**; the existing single heavy lease stays available to A/E/F. If G ever needs a real-media run, it must request that lease **and** separate authorization, and the root parks instead.

## ROOTS_THAT_MUST_WAIT

- **Root J (integration)** — waits on trigger 1.
- **Root I (convergence analysis)** — folded into J's `CONVERGENCE_ANALYSIS` phase (TF:555–562), or eligible earlier only under trigger 2.
- **Any real-media / real-workload / real-benchmark root** — waits on explicit owner authorization plus a Gate-0 terminal receipt for Gate 1.
- **Root E's residual work** (T9-1, T9-2 remainder, T12-2 remainder, `evaluation_envelope.json` validation gap, `E-DELTA-3` architecture ruling, re-review of ten post-review remediation commits) — waits on Root E itself; not assignable to a new root.
- **Root F Tasks 6–11** — wait on the Task-5 independent review, then on F's own frontier.
- **Root A Tasks 2–16** — wait on A itself.

## OPEN_ARCHITECTURE_QUESTIONS

1. **G — real-path revision chain.** Root D added `prior_revision` chaining to the synthetic `build_edit_plan` (revision 1 cannot have a prior; revision >1 requires the immediately preceding one). Does the REAL path (`build_real_edit_plan` → `_construct_real_plan` → `EditPlanRevision`) require the same chain semantics, or is fail-closed equality between `target_plan_revision` and `plan_revision` sufficient for a single-placement REAL plan? The frozen authority does not settle it. Owner/planner decision; affects whether G stays `INDEPENDENT` or becomes `HARD_DEPENDENCY` on D (trigger 3).
2. **G — the exact D-PROV-1 fix shape.** Is the correct closure (a) refuse when the locator's declared timebase disagrees with the measured probe timebase, (b) additionally require authoritative endpoints to come only from frame-presentation evidence with packet PTS demoted to corroboration, or (c) both? Root D's wording ("merges frame/packet PTS") implies (b) is in scope; the containment at `real_source_service.py:268` means the harm is interval correctness rather than authority laundering. This must be fixed by the spec, not by the design.
3. **G — is modifying `tests/vip_fvs/unit/test_real_source_service.py` permitted?** That file sits in Root D's declared `tests/vip_fvs/**` domain. The design says create new dedicated test files instead. If the owner prefers extending the existing files, G's authority needs an explicit bounded exception, because D's domain is frozen but not released.
4. **H — the authoritative source of allowed roots.** Which artifact is authoritative: (a) the portfolio manifest's per-root `exclusive_write_paths_or_domains`, (b) the root task packets, (c) a new explicit verifier configuration, or (d) a committed declaration that must cite an authorizing record? Terminal roots B and C have no `exclusive_write_paths_or_domains` in the current authorization record (they predate it and were authorized by the slot base), so any fail-closed scheme needs a legacy-authorization path for already-shipped `src/gate3/**` and `src/vip_fvs/**` trees. This determines whether H is `BOUNDED` or `ARCHITECTURAL` (trigger 5).
5. **H — must the allowed-root declaration live on `main`?** The verifier must work on execution branches, but `.orchestration/**` portfolio metadata does not exist on `main` at all (only `maintenance/`), and `materialization_policy` says portfolio/admin metadata changes only on the bootstrap branch. If the declaration must be readable from every branch, it either needs to land on `main` (a canonical-main mutation requiring separate owner authorization) or be derivable from branch-local records. Unresolved and load-bearing for H.
6. **H — scope of the README drift.** Is `README.md`'s "GATE-0 IMPLEMENTATION SPECIFICATION … ready for execution review" and `src/README.md`'s "Production source is intentionally absent during Phase 0" in H's scope, a separate bounded ENABLE item, or a reconciliation-owner duty? Note the verifier's own lifecycle check at `:115–120` currently passes *because* the README is stale.
7. **Portfolio record hygiene.** Should the stale frontier text on `reconciliation/codex-to-deepseek-transfer-20260924-v1` (E at `77d48507`, F at `2d812d7d`) and Root E's stale `state.json` `current_head_sha` be brought current before the new wave, so the next fresh session does not recover a stale frontier? This is reconciliation-owner work under `STATE_MAINTENANCE_PROTOCOL.md` §2/§3, not root work.
8. **Whether the owner's ~3–5 root expectation should override the evidence.** I am recommending 2 and explicitly **not** filling slots. The residual independent frontier was enumerated from live Git state: A/E/F own their domains; B/C/D are terminal; K is non-blocking; M lacks an isolated domain; N is explicitly unauthorized; I and J are not final. That leaves G and H. If the owner wants a third root, the honest options are to authorize one of the blocked scientific fronts (item 8 of the round-1 trigger list) or to accept a deliberately lower-value maintenance root (M or N) with its collision/authority cost recorded — not to manufacture a root.

---

**Evidence-state discipline.** `VERIFIED` this turn by direct command: all eight remote heads; B/C/D expected terminal SHAs; A/E/F actual changed paths vs their own bases; byte-identity of G's two target files between `main` and Root D; `scripts/verify-workspace.sh` exiting 1 with exactly one failure on canonical main; absence of `torch`, `jsonschema`, and any `pytest.ini`/`pyproject.toml`/`setup.cfg`; presence of the E-DELTA-2 verifier text in Root E's handoff. `NOT_OBSERVED`: effective model/reasoning metadata for any child (the harness exposes none — an environment limitation already recorded by Roots A, B, C, E, and F); any real-media, provider, or Gate-promotion behavior; whether the H manifest path is authorized (open question 5). **Review independence:** one independent adversarial read-only lane attempted falsification; one of its scope claims and one of its mechanism claims were refuted and corrected above, and its "Root F violated its declared domain" reading was rejected as an artifact of comparing against the wrong base. The remainder is lead self-review, not an independent audit.

**What this design authorizes:** nothing. It is a design for owner review. It creates no branch, worktree, file, task packet, commit, or authority record, and it does not promote any Gate or make any completion claim.

STOP — design only.