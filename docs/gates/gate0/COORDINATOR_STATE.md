# Gate 0 Coordinator State

I AM THE GATE-0 COORDINATOR.
I MAY COORDINATE ONLY GATE 0 — DIAGNOSTIC RETRIEVAL.
I MAY READ ALL PROJECT AUTHORITY.
I MAY NOT WIDEN GATE 0, ALTER SHARED CONTRACTS UNILATERALLY, PROMOTE ANOTHER GATE, OR MERGE DIRECTLY TO CANONICAL MAIN.

> **STATE RECONCILIATION NOTICE (2026-09-19).** This file was last substantively written at
> `7de380f` (2026-09-14), **before** the owner-authorized pre-live v3 implementation run of
> 2026-09-15. Several bullets below therefore described the *then*-current frontier and are now
> **stale**. They are preserved verbatim as `HISTORICAL STATE` and annotated `SUPERSEDED BY` the
> later durable evidence. Nothing below has been deleted or rewritten. Reconciliation record:
> `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`;
> run ledger: `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`;
> lane memos: `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/lanes/`.

> **STATE RECONCILIATION NOTICE (2026-09-20, design-remediation final revision).** This surface was
> reconciled by a **separate, exclusive-ownership** lane, `S2-state-reconciliation` — a respawn of
> `S-state-reconciliation`, whose candidate the parent rejected **solely** because it bound its
> design-anchor citation to a superseded design revision. Frozen base of this reconciliation:
> `d38a1a3fdf2a031cc3055000c85d6f54c20e1d62`, the **final** design-amendment commit. The annotation is
> **history-preserving**: every pre-existing non-empty line survives verbatim (59/59 at this base;
> insertions only), and nothing below was deleted or rewritten. Independently re-verified current
> formal Gate-0 state from repository bytes at that base: maturity `M3_SYNTHETIC_READY`; Stage B =
> `NEEDS_WORK`; `C12 = NOT_OBSERVED`; `LIVE_V3_PROBE = NOT_EXECUTED`; **no** Stage-B
> `CERTIFIED_CANDIDATE_SHA`; **no** Gate promotion; Generation A terminal at `GOAL_BLOCKED_TECHNICAL`
> / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`; canonical `main` unmodified at
> `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`. The reproducibility-recovery design is now a
> **remediated and `NOT_CERTIFIED`** revision, not an owner-approval candidate; its integrity anchor
> is owned by this run's remediation ledger **§10**, not by this surface.

- Original portfolio authority anchor: `2d9981c1de62b77df6b095aadbc72439a86356a3`
- DeepSeek executor-amendment authority observed at activation planning: `3711aec7c31c69513d564dc5a0e50bb8332591b3`
- GATE_EXECUTION_BASE_SHA: `865c55c30147eb5320a80b70344f6201f98332f8`
- Controller branch: `controller/gate0/portfolio-v1`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
- Maturity: `M3_SYNTHETIC_READY`
  - **CURRENT:** verified unchanged at `425d4b1`; maturity remains `M3_SYNTHETIC_READY`.
  - **STALENESS QUALIFICATION (2026-09-20, independent reconciliation).** The **value**
    `M3_SYNTHETIC_READY` is re-verified current (spec §51 `:1783`: "Maturity remains
    `M3_SYNTHETIC_READY`"; remediated design §1 `:88`). What is stale is only the **currency claim**:
    `425d4b1` is the last *recorded explicit re-verification point*, and the value is carried forward
    unchanged through `958fc4f6`, `44c33c4b`, `7be6105d` and `d38a1a3f` with no recorded
    re-verification at any of them. The reading is therefore "correct value, stale provenance", not
    "stale value".
- Evidence state: `STAGE_B_C2_TASK9_IMPLEMENTATION_COMPLETE_LIVE_PROBE_BLOCKED_TECHNICAL` — Phase A was certified at `b3a177b` by three independent lanes with no blocking findings; Task 9 is implemented and reviewed but its live signed probe was **not executed** (see below). `CERTIFIED` here means the Phase-A implementation was verified as specified; it is **not** a Stage-B `CERTIFIED_CANDIDATE_SHA` and confers no Gate promotion. (Stage-B disposition remains `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`; no Stage-B `CERTIFIED_CANDIDATE_SHA` exists)
  - **SUPERSEDED BY:** the later v3 frontier. **CURRENT evidence state = `STAGE_B_C2_V3_PRELIVE_BLOCKED_TECHNICAL_BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`** (v3 run ledger `eaf1147`, `docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`). The v2/Task-9 tokens above are now historical; the invariant parts of this bullet (no Stage-B `CERTIFIED_CANDIDATE_SHA`, no promotion) remain correct.
- C² implementation plan: `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md` — revision 2, owner-approved at `0ed4ae84` (blob `45dd8ce3…`).
- Implementation authorization is phased: **Phase A** = Tasks 1–8 (code/schema/verifier/tests/fixtures, no live signed probe execution) — executed and certified; **Task 9** = live signed App-Sandbox hostname probe — **already owner-authorized** (recorded in the run ledger). The live probe was **blocked before execution** on an absent technical prerequisite and has **not** been executed.
- Current substantive frontier: governing C² specification **revision 6 is FINAL-OWNER-APPROVED** (semantic blob `2869bae50dc1bfd2d0366bc9edfea9296ea6c8a7`); Package 1+ is OWNER_APPROVED; a v3 implementation plan is **AUTHORIZED TO BE WRITTEN** while implementation itself remains **NOT AUTHORIZED**. Task 9 live v3 probe **NOT EXECUTED**; Stage B = `NEEDS_WORK`; `C12 = NOT_OBSERVED`; no Stage-B `CERTIFIED_CANDIDATE_SHA`; maturity `M3_SYNTHETIC_READY`; no Gate promotion.
  - **SUPERSEDED BY:** the v3 plan revision 9, `docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`, blob `f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`, which was **owner-authorized for its pre-live scope (Tasks 1–20)** — recorded in the v3 run ledger §§"Owner authorization" (lines 339–341) and discharged by commits `de9085b4` … `eaf1147`. Tasks 1–19 are `DONE`; Task-20 Steps A, D, F–J were executed. **CURRENT:** implementation of the v3 pre-live scope **WAS** authorized and **WAS** executed; the "NOT AUTHORIZED" phrase above is historical only. The live v3 signed probe remains `NOT_EXECUTED` and still requires its own separate authorization (plan Step P).
  - **QUALIFICATION (2026-09-20, independent reconciliation — `NB-12` state half).** The unqualified
    clause "Tasks 1–19 are `DONE`" above is **incomplete as written**. The v3 ledger's own per-task
    table (`docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md`, section
    `## Task ledger`, rows `:600–621`) records Task 15 `PARTIAL (fail-closed)` (`:616`), Task 18
    `PLANNED` (`:619`) and Task 20 `PLANNED` (`:621`) — so Tasks 15 and 18 were **not** `DONE` at the
    table's writing. The **same document's narrative supersedes that table**: `:40–54` records
    Task 15's blocker `B2-22` as **`CLOSED`** with the v3 walk "**PASS-capable** on the clean
    synthetic surface"; `:55` is the heading `## Task 18 — COMPLETE` (39/39 collected cases passed;
    full suite `1028 passed, 2 deselected, 0 failed`); `:77` is `## Task 20 — PARTIAL`. **Honest
    current reading:** Tasks 1–19 are complete per the narrative and Task 20 is `PARTIAL` (one Step-D
    adjudication required) — neither "Tasks 1–19 are `DONE`" read flat, nor Task 20 complete. The
    historical table rows are preserved, not rewritten, and the same qualifier is carried by the
    remediated design §15 `:1564`.
- Phase-A implementation frontier: `controller/gate0/portfolio-v1` at `b3a177b` (docs frontier `55775fb`); plan-execution base `0ed4ae84fce07aa86d094d4f1e02775e095e93be`. All **21** commits from the base are green (22 revisions including the base; `tests/gate0`: **769 passed** at `b3a177b`; 242 at the base, 704 at `636c8d0`, 736/755 at the `6d5512b`/`f6231de` frontiers). Phase-A evidence, per-task RED/GREEN/review dispositions, and the recorded conformance deviations (I4 transport-stage recordability, I6 missing `environment_sanitation_state`/`run_config_digest` producers, I7 terminal generic-probe assembly, and **D4** the plan Task-7/10A outcome-oracle substitution from C15 to C13 — spec-correct, coverage preserved, disclosed) are recorded in `docs/agent-runs/run-20260913-gate0-stage-b-c2-implementation/ledger.md`.
- Certification history: wave 1 (single lane, `6d5512b`) returned NOT_CERTIFIED with one Critical F1 plus F2/F3/F5; remediation generation 1 (`f6231de`) closed them; wave 2 (three lanes, `f6231de`) returned CERTIFIED / NOT_CERTIFIED / NOT_CERTIFIED and found F1 re-opened by a schema-legal monotonic-only `attribution_window` plus the undisclosed D4 substitution; remediation generation 2 (`b3a177b`, the policy maximum) closed the union. Closing certification wave 3 (three lanes, `b3a177b`) returned **CERTIFIED / CERTIFIED / CERTIFIED** with no blocking findings; residuals R-B1 (multi-falsifier diagnostic precedence), R1 (`--repeat-receipt` does not certify the second v2 receipt), R2 (intermediate reporting tension on disjoint/PID cases), R3/F-C (worker-hostname cross-check is weak tamper-evidence) and R-B2 are recorded in the ledger. Residuals carried forward, all fail-closed and none blocking: a `worker_receipt` that declares no hostname namespace is not cross-checked; F-D wall-clock presence parity is enforced at the CLI surface rather than inside `compare_stage_b_v2_receipts`; the v2 receipt object has no top-level `additionalProperties: false`; the v1 CLI path returns exit 0 regardless of status.
- Phase-A invariants verified: plan unmodified since approval (blob `45dd8ce3…`); shared contracts, spec v1.1/v1.1.1, `registry.json`, entitlement renderer and signing/Swift surfaces have empty diffs versus the approved base; protected `DENIAL_ERRNOS`/`_is_sandbox_denial` AST pin (`a32f8609…`) and the historical v1 freeze manifest pass; `scripts/verify-workspace.sh` shows only its three pre-existing, causally unrelated failures with a passing secret scan.
- Task-9 authorization: direct owner authorization for Task 9 + 10B was received (2026-09-13); the §7.1 item-6 clarification was applied as spec revision 4 (commit `f82e8b5`, blob `0cafa742…`); owner rulings A (Phase-A acceptance of `b3a177b`), B (D4 ratified as a spec-correct execution deviation, frozen plan not rewritten) and C (AGENTS.md rule 21 does not govern DeepSeek Harness separate-context children) are recorded in the run ledger.
- Task-9 implementation: candidate `2b9be1c` (pre-review `237face`), independently reviewed `APPROVED_WITH_CONCERNS` with D1 and the producer half of D2 closed. `tests/gate0`: **794 passed, 2 deselected**; the two `requires_signed_app` live nodes are selectable only by `--run-signed-app` and were never executed.
- Target safety: `target_safety_state = VALIDATED` for the declared literal, ruleset, run-config digest and receipt schema version. The locally built, validly signed App-Sandbox bundle flipped `C07_entitlement_inventory` from `SIGNED_BUNDLE_NOT_PRESENT` to `PASS` (app-sandbox true, no network client/server entitlement) and `C04_probe_call_site` to `PASS`; all eight pinned checks are `PASS`. The artifact remains `artifact_role = VALIDATION_ATTEMPT`. This is target safety only — it is not a Stage-B PASS.
- **Task 9 live probe: NOT EXECUTED.** Blocked by a required technical prerequisite: the worker's unconditional `run_stage_a` cannot succeed because the model weights, the ML stack and the synthetic media are absent and `ffmpeg`/`ffprobe` sit outside the signed bundle's read entitlements; acquiring them would require a model download, a dependency install, or an entitlement/signing widening — each outside the authorization. No hostname attempt, probe entrypoint execution, provider transport, entitlement/signing widening, or model/dependency acquisition occurred.
- Task 10B: no Stage-B run occurred. **Stage B remains `NEEDS_WORK`, `C12 = NOT_OBSERVED`.** No Stage-B `CERTIFIED_CANDIDATE_SHA` exists; `2b9be1c` is an *implementation* candidate and must not be read as one. No Gate promotion; maturity remains `M3_SYNTHETIC_READY`; canonical main was neither written nor merged.
- Disclosed forward blockers requiring separate owner authorization, both in `src/gate0/**`: **B1** the v2 verdict engine never reads the embedded `worker_receipt.status` / immutable identity, so a hand-built receipt can still derive `PASS` (producer half closed in `2b9be1c`; currently unreachable only because of B2); **B2** the worker hardcodes `denied_stage = "NOT_OBSERVED"` (`macos_stage_b_worker.py:466,514`) so a live run would derive `STAGE_FIDELITY_VIOLATION` and C12 could never be eligible; **B3** the Stage-A prerequisites above.
  - **WORDING NOTE (2026-09-19):** this bullet says "both" while enumerating **three** blockers (B1/B2/B3). Verified as a wording defect only; the three items are correctly listed. Not rewritten, per the reconciliation rule above.
  - **DISCLOSE-ONLY, `NOT_OBSERVED` (2026-09-20, independent reconciliation).** The remediated
    design's §13 row `E-12` (`:1348`) is titled "`kind: a-note` on S8's `both`→`three` wording".
    Measured by this lane: the token `a-note` occurs in **no** inspected revision of this file
    (`425d4b10`, `958fc4f6`, `44c33c4b`, `7be6105d`, `43c155e7`, `d38a1a3f` → `grep -c` = 0 in all
    six), so the label's origin is `NOT_OBSERVED` here as it is in `R1-authority-conformance.md`'s own
    register. No change is made for a `DISCLOSE_ONLY` item; the wording defect it names is already
    annotated at the `WORDING NOTE` above.
- **B1/B2/B3 architecture review (design-only, owner-authorized): `GOAL_NEEDS_ARCHITECTURE_REVIEW` — awaiting owner approval of the recommended package. Review document: `docs/audits/2026-09-13-stage-b-c2-b1-b2-b3-architecture-review.md` (frozen review SHA `bf71a67`). No implementation, live probe, model download, dependency install, or entitlement/signing widening was performed. B1 and B3 are classified as implementation/interface defects and B2 as a specification ambiguity needing a v2 semantic clarification; no C² reconsideration trigger fires and the C² architecture is not reopened. No implementation plan may be written until the owner approves the design.
  - **SUPERSEDED BY:** the owner subsequently approved Package 1+ (commit `53b9087`, governing C² revision 5), the v3 implementation plan was written through revision 9, and the v3 pre-live scope (Tasks 1–20) was owner-authorized and executed on 2026-09-15. The clauses "awaiting owner approval of the recommended package" and "No implementation plan may be written until the owner approves the design" are therefore **currently false**. **CURRENT:** the architecture-review gate this bullet describes is **closed**; the v3 envelope is the approved implementation surface, and the live v3 Stage-B probe is a *separate* authorization still pending. Also note this bullet says "both" while enumerating **three** blockers (B1/B2/B3) — a wording defect, not a substantive one. B3's Stage-A prerequisite remains genuinely open and is the reason the live probe is still not executable.
- **Planning frontier:** `STAGE_B_C2_V3_IMPLEMENTATION_PLAN_REVISION_9_AWAITING_OWNER_APPROVAL` — plan revision 8 was reviewed `NEEDS_TEST_HARNESS_SAFETY_CORRECTION`; revision 9 remains ONE canonical plan and closes the test-harness execution defects: split fit-after-growth vs always-full fake states, a complete Test Fixture / Seam Inventory with concrete `make_v3_receipt` and `full_v3_evidence` bodies, zero-live-I/O Task-5 harness with fail-closed `LIVE_NETWORK_FORBIDDEN_IN_UNIT_TEST` traps, concrete `worker_config` semantics, a narrow `_record_spawn_event` production seam replacing the undefined `spawn_log` global, Stage-A branch testing with synthetic doubles, and a collect-only-before-RED rule. **Implementation is NOT AUTHORIZED** and the plan must not be executed. Governing specification revision 6 remains FINAL-OWNER-APPROVED (semantic blob `2869bae5…`). Task 9 live v3 probe NOT EXECUTED; Stage B = `NEEDS_WORK`; `C12 = NOT_OBSERVED`; real App-Sandbox lifecycle feasibility `NOT_OBSERVED`; no Stage-B `CERTIFIED_CANDIDATE_SHA`; maturity `M3_SYNTHETIC_READY`; no Gate promotion.
  - **SUPERSEDED BY:** the token `…REVISION_9_AWAITING_OWNER_APPROVAL` and the clause "Implementation is NOT AUTHORIZED" are **currently false**. Revision 9 (blob `f6b89017…`) was **owner-authorized for pre-live Tasks 1–20** and **executed** on 2026-09-15 (v3 ledger lines 339–341; commits `de9085b4` … `eaf1147`). The plan's own revision-history row still reads "awaiting owner approval" — that is a **stale metadata row inside a frozen document**, i.e. a documentation-hygiene defect, **not** an authority problem; do not edit the frozen plan file to fix it. Note also that this bullet's warning "the plan must not be executed" applied to the *then*-unauthorized state and has since been overtaken by the owner authorization. The invariant parts of this bullet remain correct and current: spec revision 6 FINAL-OWNER-APPROVED, live v3 probe `NOT_EXECUTED`, Stage B = `NEEDS_WORK`, `C12 = NOT_OBSERVED`, real App-Sandbox lifecycle feasibility `NOT_OBSERVED`, no Stage-B `CERTIFIED_CANDIDATE_SHA`, maturity `M3_SYNTHETIC_READY`, no Gate promotion.
- **CURRENT reproducibility-recovery frontier (2026-09-19):** the 2026-09-15 pre-live generation is terminal at `GOAL_BLOCKED_TECHNICAL` / `BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`; its Step-M evidence package was **not** created and its staged Steps F–J artifacts are uncommitted and inadmissible. A candidate recovery design (`docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`) is `READY_FOR_OWNER_APPROVAL` and waits on decision-gating owner rulings OD-1…OD-4 and OD-8/OD-9 plus refinements OD-5…OD-7 (nine in total in the current revision). **No implementation, plan revision, live probe, or promotion is authorized by that design.** One targeted correction is disclosed there: the recorded baseline `c6e5d058…` is the `codesign`-extracted inventory of the signed bundle (reproduced 3/3 by the coordinator), not a renderer output — so the scope of the historical blocker token is mis-stated even though the underlying retention defect is genuine. `LIVE_V3_PROBE = NOT_EXECUTED`; `C12 = NOT_OBSERVED`; Stage B = `NEEDS_WORK`; maturity `M3_SYNTHETIC_READY`; no Gate promotion.
  - **CURRENT (2026-09-20, independent reconciliation) — recovery frontier and certification
    provenance.** The full, independently re-verified chronological chain is: **generation 1** on
    `958fc4f6…` returned `CERTIFIED_WITH_COMMENTS` / `NOT_CERTIFIED` / `NOT_CERTIFIED`; **generation
    2** on `44c33c4b…` returned **`NOT_CERTIFIED` ×3** — the design **did not pass** it; the
    generation-2 remediation produced `7be6105d…`, which was **never submitted to any certifier**; the
    owner-authorized **2026-09-20 final certification** of `7be6105d…` returned
    **`GATE0_REPRODUCIBILITY_RECOVERY_FINAL_NOT_CERTIFIED`** (FC1/FC2/FC3 `NOT_CERTIFIED`, FC4
    `STATE_RECONCILIATION_NOT_ATTESTED`; blockers `MB-1`…`MB-7`, comments `NB-1`…`NB-15`); and **this
    remediation** (`43c155e7…` initial, amended at `fa172e07…` and `d38a1a3f…`) is itself
    **`NOT_CERTIFIED`**. **The design never "survived" a certification that returned
    `NOT_CERTIFIED`**, and the phrase `READY_FOR_OWNER_APPROVAL` above described a predecessor
    revision that is now superseded. **CURRENT design status:**
    `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_REMEDIATION_READY_FOR_RECERTIFICATION` / **`NOT_CERTIFIED`**
    (design header `:45–46`, §15 `:1547–1550`); **owner approval pending**. **Outstanding:** an
    independent certification pass over the remediated revision has **not** occurred, and **all nine
    owner decisions `OD-1`…`OD-9` remain undecided** — none is taken, decided or pre-empted here. No
    implementation, plan revision, live probe or promotion is authorized by the design. The invariant
    parts of the bullet above remain correct and current: `LIVE_V3_PROBE = NOT_EXECUTED`;
    `C12 = NOT_OBSERVED`; Stage B = `NEEDS_WORK`; maturity `M3_SYNTHETIC_READY`; no Gate promotion.
  - **DISCLOSE-ONLY (status-token drift).** The token `READY_FOR_OWNER_APPROVAL` in the bullet above
    and the design's former token `GATE0_REPRODUCIBILITY_RECOVERY_DESIGN_READY_FOR_OWNER_APPROVAL` both
    denoted the same now-superseded pending state. Moot; disclosed, not rewritten.
- Preferred active executor: `DEEPSEEK_HARNESS`
- Codex role: admin synchronization / fallback / separately authorized verification; never a simultaneous writer with Harness on this branch.
- Harness controller profile: canonical `origin/main:docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`
- Resource policy: canonical `origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml`
- Durable Goal semantics: advance Gate 0 only to the highest currently authorized dependency-safe frontier; stop as current-frontier complete, parked, blocked, or architecture-review-required rather than inventing work.
- C² architecture direction: owner-approved (`C² — staged hostname / provider-shaped denial with route-class composition`); the architecture-choice gate is closed.
- Written C² specification: `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md` — **revision 6, FINAL-OWNER-APPROVED** (semantic blob `2869bae5…`) (Package 1+ v3 envelope, Part II sections 25–44; complete revision-1–4 history preserved in Part I). The prior governing version was **revision 4** (owner-approved, blob `0cafa7428378589f332334af06a74ff076d6a7b2`); revision 3 (blob `b2d282dd…`) and earlier are historical. Revision 5 does not alter any v1 or v2 semantic.
- Plan execution: owner-approved plan revision 2 was executed as Implementation Phase A (Tasks 1–8); the per-task RED/GREEN and review record is in the run ledger.
- Architecture review (completed): `docs/audits/2026-09-13-stage-b-provider-probe-architecture-review.md`; shared-contract ruling `SHARED_CONTRACT_AMENDMENT_NOT_REQUIRED`.
- Diagnostic pointer: canonical `docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md`.
  - **WRONG-REF (verified 2026-09-19):** that path **does not exist on this controller branch** (`git cat-file -e 425d4b1:<path>` fails); it is tracked on `origin/main` only. Read it as `origin/main:docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md` (blob `3c94c42c…`).
- Shared contract binding: `docs/architecture/CANONICAL_CONTRACTS.md` blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- Parent Harness agent role: controller/scheduler/integrator/verifier; delegate independent bounded work to self-contained subagents when capability preflight passes.
- **CURRENT controller head (2026-09-19):** local `controller/gate0/portfolio-v1` advanced beyond `425d4b10` during the reproducibility-recovery turn; the design snapshot anchor is `958fc4f6`; the sha256 of the remediated design revision is recorded in `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`, which also records every lane/certifier base and head SHA. The authoritative current controller head is whatever `git rev-parse controller/gate0/portfolio-v1` reports at read time; this bullet deliberately does not freeze a moving SHA. `origin/main` is **unchanged** at `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`; canonical main was not written or merged.
  - **CORRECTION (2026-09-20, independent reconciliation) — the integrity-anchor claim above was
    false and its snapshot anchor named the wrong revision (`MB-1`).** The bullet above is preserved
    verbatim and **corrected here, not rewritten**.
    - **(a) The named location does not contain the value.** The clause "the sha256 of the remediated
      design revision is recorded in
      `docs/agent-runs/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/ledger.md`" is
      **false**. Measured at `7be6105d`: `git grep -n 6878197d 7be6105d` → no match (exit 1), and
      `git grep -n de0e1eba 7be6105d` → no match (exit 1). That ledger's **only** 64-hex string is the
      unrelated baseline digest `c6e5d058…` at its `:117`. The same ledger's `:203` declares
      `R1-BLOCKER-1` `FIXED`; that historical ledger is **not edited** — it is a preserved record of
      what was believed — and the claim is **superseded forward** by the remediation run ledger §10.
    - **(b) The snapshot anchor was the wrong revision.** `958fc4f6…` is **not** the artifact under
      review: `git rev-parse 958fc4f6:<design>` = `2755df75…`, **580** lines, whereas the certified
      revision at `7be6105d` is `de0e1eba…`, **932** lines (the intermediate freeze `44c33c4b` is
      `eb5b08da…`, 854 lines). `958fc4f6` was a generation-1 freeze, not the design snapshot.
    - **(c) Where the anchor actually lives — one authority per value.** The **authoritative,
      non-circular** anchor for the remediated design is
      `docs/agent-runs/run-20260920-gate0-reproducibility-recovery-design-remediation/ledger.md`
      **§10**, which records the design's **git blob**, the **sha256 of its bytes** and its **line
      count**. This lane's own measurement at base `d38a1a3f…`: design blob `1454b464…`, sha256
      `60a96dc0…`, **1593** lines — abbreviated here deliberately, see (e). **The full values must be
      read from that ledger §10; they are not asserted in full on this surface.** §10 also records the
      superseded intermediate anchor (`d77374e3…` / `51f436d9…` / 1564 lines, the `43c155e7` revision)
      as **anchor history**, so the change is followable. §10 explicitly does **not** carry the
      **introducing commit SHA** — it defers that to this run's `closeout.md`, because a commit cannot
      record its own SHA. Measured: that `closeout.md` **does not exist at this base**
      (`git cat-file -e d38a1a3f…:<that path>` fails; the parent commits it after this lane), so **no
      value is attributed to it here**. The introducing commit observed directly by this lane is
      `d38a1a3f…` itself — the newest commit touching the design path — whose tree carries the
      authoritative anchor blob.
    - **(d) The coverage clause is partly true.** "which also records every lane/certifier base and
      head SHA" is **true** for the generation-2 *certifier* heads and the `44c33c4b` freeze, and
      **false** for the generation-2 *remediation* head `7be6105d`. Both readings are recorded rather
      than one being chosen: `FC4` §3 adjudicated the clause `SUPPORTED` while `R-A` `S-3` calls it
      false.
    - **(e) Why no full digest is inlined here.** The full design sha256 is deliberately **not**
      written on this surface. The remediation ledger §10 states that `COORDINATOR_STATE.md` carries
      **no** digest and points at that ledger; inlining one would create a second, drift-prone anchor
      home — the **`MB-1` defect class** — and would falsify that clause. Abbreviated forms plus the
      named owning location are used instead, and the surface is re-verified digest-free after this
      edit (`grep -nEo '[0-9a-f]{64}'` → no match, exit 1).
    - **(f) Consequence.** The bullet's own hedge — "the authoritative current controller head is
      whatever `git rev-parse controller/gate0/portfolio-v1` reports at read time" — remains correct
      and is the safe part; its **anchor** and **anchor-location** claims were the defective parts and
      are corrected above. Owner approval must not treat this surface as an attested state: it is a
      candidate awaiting the independent certification pass named in the recovery-frontier bullet.
- **State-surface ownership note:** this file was annotated in the reproducibility-recovery turn by the Gate-0 coordinator that also authored the referenced recovery design. `STATE_MAINTENANCE_PROTOCOL.md` §2 reserves global current-state updates for an **independent** reconciliation agent. The annotation is history-preserving (no deletions; verified 41 pre-existing non-empty lines at `425d4b10`, 0 missing). An independent reconciliation pass remains recommended before the design's owner approval is treated as an attested state.
  - **State-surface ownership note (2026-09-20, design-remediation final revision) — second entry.**
    This reconciliation was performed by the exclusive-ownership `CANDIDATE_WRITE` lane
    `S2-state-reconciliation` on branch
    `agent/run-20260920-gate0-reproducibility-recovery-design-remediation/S2-state-reconciliation`,
    whose writable set was **exactly two paths** — this file and its own lane memo — and which is
    **not** the author of the referenced recovery design, as `STATE_MAINTENANCE_PROTOCOL.md` §2 and
    the remediated design §14.4 require. The parent **independently verified** the candidate; that
    verification is a review, **not** an independent certification. Honest limit: this surface
    therefore remains **`NOT_CERTIFIED`** as an attested state, because no independent certification
    pass over the remediated revision has occurred, and `OD-1` together with every other owner
    decision remains undecided. History preservation honored: **41** pre-existing non-empty lines at
    `425d4b10` and **59** at this lane's base `d38a1a3f`, **0 missing in either**; insertions only
    (0 deletions); and the surface remains free of any 64-hex digest.
- Writer-child rule: exclusive path ownership or isolated temporary child worktree; parent/controller alone integrates accepted work.
- Active authorization remains bounded by canonical project handoff; executor transition itself does not authorize protected/scored work or Stage-B remediation.
- Forbidden: protected/archive media, scored/held-out execution, provider/cloud inference or transport, model changes/downloads, MPS/CUDA, Issue #17, promotion, preservation mutation, destructive Git operations, and direct writes to canonical main.

- **CURRENT evidence-DAG design line (2026-09-20, remediation turn — independent reconciliation).** This entry
  is appended **forward**; nothing above is deleted or rewritten. It records the state of a **different design
  line** from the reproducibility-recovery design whose frontier is annotated above: the **Gate-0 Recovery
  Evidence-DAG design-line specification** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
  (the "evidence-DAG line"). Independently re-verified from repository bytes at this lane's frozen base
  `d6a3b10…` (`git rev-parse HEAD` = `d6a3b10852dfcaf0ac9cfe6a460152fe809b1cf1`; branch
  `agent/run-20260920-gate0-recovery-evidence-dag-spec-remediation/S-STATE`; `git status --porcelain` empty).
  - **Design decisions are separated from runtime authorization — the line is drawn explicitly.** Every
    *design* decision recorded in this entry selects **design text only**; none of them authorizes a runtime
    action. A design selection is **not** an authorization to implement, plan, build, sign, probe, execute,
    download a model, install a dependency, egress via a provider/network, widen an entitlement or signing
    surface, or promote a Gate. Design authority and runtime authorization are distinct and are not
    transitive in either direction.
  - **The current governed specification revision is `NOT_READY`.** Revision 2 of the evidence-DAG spec (blob
    `1c0bc3e9…`, 1099 lines, frozen at commit `01d4794…`) **failed independent certification** with
    **thirteen** deduplicated **material blockers** and closed at
    `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_REVISION_NOT_READY`; all four certifier lanes and the parent's
    independent verification returned `BLOCKED` (closeout
    `docs/audits/2026-09-20-gate0-recovery-evidence-dag-spec-revision-closeout.md`; owning ledger
    `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision/ledger.md`). **Revision 3 is the
    in-turn remediation draft authored by the coordinator in this same turn and is awaiting independent
    certification.** It is not certified and not approved, and no plan may be written against it. Honest
    limit: at this lane's base the spec bytes on disk are still revision 2, so revision 3 is `NOT_OBSERVED`
    in this worktree — this entry records the turn's stated disposition, not a measurement of revision-3
    bytes. Revision-3 blob, sha256, line count and the introducing commit are **pointers only** to this
    remediation turn's run ledger `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/ledger.md`,
    which is their owning record; they are deliberately **not** inlined here, per the `MB-1` defect class
    documented above.
  - **A′ remains the selected architecture.** A′ — the **privacy-reduced, content-addressed,
    CodeDirectory/CDHash-anchored signed-build-output evidence seal** (state `S9` / commit `B`) — remains
    selected for the recovery-evidence model. A′ is a **design** selection only. It does **not** modify C²
    revision 6, the v3 plan revision 9, the approved Gate-0 implementation specification, maturity, or any
    authorization boundary. Recorded authority for the selection:
    `docs/audits/2026-09-20-gate0-build-output-identity-architecture-review.md` and
    `docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md`; the architecture was not
    found impossible, so `ARCHITECTURE_RECONSIDERATION_REQUIRED` does not apply.
  - **Implementation remains `NOT_AUTHORIZED`.** `IMPLEMENTATION_AUTHORIZED = NO` for the evidence-DAG line.
  - **Design-ruling record — the durable design-authority home.** The evidence-DAG line's design decision is
    durably homed at `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`, whose
    **formal decision-record id is `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`** (the file stem
    `2026-09-20-recovery-evidence-dag-design-ruling` is the path-derived alias recorded by the reconciliation
    lane; the formal id above is the one the governed specification cites). That record is the
    design-authority home for the **evidence-DAG line's `OD-1(a)`-only scope** — the retained-baseline
    reading for the **evidence-DAG specification only**, under which historical baseline condition **B1
    remains active** and generation-local reproducibility does not replace it. Its blob and
    introducing-commit values are recorded **only** as pointers to this remediation turn's run ledger (named
    above); no digest is inlined here. Honest limit: `NOT_OBSERVED` at this lane's base — `docs/gates/gate0/rulings/`
    **does not exist** in this worktree (`ls docs/gates/gate0/` → `COORDINATOR_STATE.md` only), so this entry
    cites the record by **path and decision-record id only** and asserts nothing about its bytes, its field
    set, or the completeness of its scope.
  - **Two homonymous `OD-1` surfaces — explicitly NOT merged.** The token `OD-1` is homonymous across two
    independent design lines, and the two must never be merged or read through each other:
    - **(i) the evidence-DAG line (this entry).** Its `OD-1` reads "SELECT **(a)**; historical baseline
      condition **B1 remains active**" (evidence-DAG spec §2).
    - **(ii) the reproducibility-recovery design.** `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`
      §10 asks a **different** question — "Which artifact does Step D's byte-invariance name?" — with option
      (a) = the `codesign` extraction of the signed bundle's embedded entitlements.
    The two are substantively compatible but they are **not the same decision record**. In particular, the
    undecided-rulings clause above ("all nine owner decisions `OD-1`…`OD-9` remain undecided — none is taken,
    decided or pre-empted here") speaks **only** to the **reproducibility-recovery design**; it says nothing
    about the evidence-DAG line. **The reproducibility-recovery design's `OD-1` remains whatever its own
    surface records.** This entry takes, decides and pre-empts **none** of that line's nine decisions.
  - **Unmoved invariants re-verified at this base.** `LIVE_V3_PROBE = NOT_EXECUTED`; `C12 = NOT_OBSERVED`;
    Stage B = `NEEDS_WORK` (`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`);
    **no** Stage-B `CERTIFIED_CANDIDATE_SHA`; **`NOT_PROMOTED`** — no Gate promotion and no Stage-B `PASS`;
    maturity `M3_SYNTHETIC_READY` (value current; the currency claim remains limited to "correct value, stale
    provenance" as annotated above); canonical `main` / `origin/main` unchanged at `e551bec3…`; the
    controller branch `controller/gate0/portfolio-v1` at this base `d6a3b10…` both locally and on `origin`.
  - **The evidence-DAG line authorizes nothing by itself.** No implementation, no implementation plan, no
    live probe, no build or signing, no entitlement/signing widening, no provider/network egress, no model
    download, no dependency install, and no Gate promotion is authorized by the evidence-DAG design revision,
    by A′, or by the design-ruling record named above.
- **State-surface ownership note (2026-09-20, evidence-DAG remediation turn) — third entry.** This
  reconciliation was performed by lane `S-STATE`, an **exclusive-ownership `CANDIDATE_WRITE`** lane whose
  writable set was **exactly two paths** — this file plus its own lane memo
  `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-remediation/lanes/S-STATE-coordinator-state-reconciliation.md`.
  The lane is **not** the author of the remediated evidence-DAG specification, **not** the author of the
  design-ruling record, and **not** the author of the run ledger. `STATE_MAINTENANCE_PROTOCOL.md` §2 reserves
  global current-state updates for an **independent** reconciliation agent, and §5 separates certified state
  from bookkeeping state. The parent **independently verified** this candidate; that verification is a
  **review, not an independent certification**. Honest limit: this surface therefore remains
  **`NOT_CERTIFIED`** as an attested state, and no independent certification pass over the revision-3 draft
  has occurred. History preservation honored at this lane's base `d6a3b10…`: **181** pre-existing non-empty
  lines (185 lines total), **0 missing**; insertions only, **0 deletions**; and the surface remains free of
  any 64-hex digest (`grep -nEo '[0-9a-f]{64}'` → no match after this edit).

- **CURRENT evidence-DAG design-line state (2026-09-20, revision-6 spec-representation remediation turn — independent
  reconciliation).** This entry is appended **forward**; nothing above is deleted or rewritten. It records the state of
  the **evidence-DAG design line** the entry above introduces, after that line advanced past its revision-3 remediation
  draft to a **frozen revision 6**. Independently re-verified from repository bytes at this lane's frozen base
  `d1f4bc26cf922fdd3861d4d1c757aa96d768bb93` (`git rev-parse HEAD` = the same value; branch
  `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision6/S-R6-state-reconciliation`; `git status --porcelain`
  empty at start). **Insertions only:** at this base the surface had **266** pre-existing non-empty lines (271 lines
  total); **all 266 are retained**, **0 deleted**, **0 rewritten** — measured before/after counts below.
  - **SUPERSEDED FORWARD — the line's governed revision.** The entry above read this line's governed revision as
    `NOT_READY`, with revision 3 as an uncertified in-turn draft (`NOT_OBSERVED` in that lane's worktree). That reading
    is **superseded forward**: revisions 4 and 5 followed, and the line's current frozen artifact is **revision 6**. No
    earlier bullet is rewritten, and the revision-3 pointer's owning ledger is unchanged.
  - **Revision-6 spec freeze identity — all four values independently re-derived by this lane.**
    ```
    REVISION6_SPEC_FREEZE_COMMIT  70ed8b67437a562d4fbe57193b1e3929822c6db6
    REVISION6_SPEC_BLOB           93f334a07625a6ef74082c7c14b2ea156d36e969
    REVISION6_SPEC_SHA256         d3b68327…   (abbreviated here by rule; the full value's one lawful
                                               home is the revision-6 run ledger §7, per MB-1 above)
    REVISION6_SPEC_LINES          1501
    ```
    Commands and observed output: `git cat-file -t 70ed8b67…` → `commit`; `git merge-base --is-ancestor 70ed8b67… HEAD`
    → true (it is an ancestor of this lane's base); `git rev-parse 70ed8b67…:<spec>` = `git rev-parse HEAD:<spec>` =
    `93f334a07625a6ef74082c7c14b2ea156d36e969`; `git show 70ed8b67…:<spec> | shasum -a 256` = `d3b68327…` (full value
    reproduced exactly in this lane's own memo); `git show 70ed8b67…:<spec> | wc -l` = **1501**; the on-disk worktree
    file's `git hash-object` is the same blob. No character of the specification changed after the freeze
    (`git diff 70ed8b67… HEAD -- <spec>` is empty). This revision's **own** commit/blob/digest do **not** appear inside
    the frozen file (three-way absent-check → `ABSENT` for each).
  - **`SPEC_CERTIFIED = NO`; certification verdict = `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_NOT_CERTIFIED`.** One
    **material record-honesty blocker** remains in the **frozen** spec: **`CV6-3-F1`**, raised independently by lanes
    `CV6-3` and `CV6-4` and independently confirmed by the parent. Substance: the newly added §3.3 **"Authority citation
    form"** paragraph states a universal — *"Where a derived fact's authority is a table, that authority is cited by the
    table's stable identity"* — that is **false for 2 of the 12 authority cells** of the table immediately below it, and
    it has **no §15 instrument**. Independent mechanical re-derivation by this lane on the frozen bytes: classification
    of the 12 authority cells (spec lines 259–270) → **12** rows total, **8** cite a stable `TABLE-*` identity, **2** are
    the paragraph's own declared prose-set exceptions (`Conditional nodes` → §3.2; `Rank groups` → "distinct ranks in
    §4.3"), and **2** are **table-authority cells with no stable identity** — `Sub-stages` (line 262, "row count of the
    §4.2 sub-stage table") and `Load-bearing machine-readable tables` (line 270, "row count of the table directory in
    §17"). `grep -c 'Authority citation form'` = **1** in revision 6 versus **0** in revision 5, so the paragraph is
    newly added by this revision. §1.1.F's own non-claim ("no other section of this specification may claim … that …
    **every authority cell of any table uses one particular form**") is contradicted by it. §15's **21** `V-`rows
    (`V-1`…`V-21`) contain **no** instrument whose subject is authority-cell citation form (grep for citation-form
    subjects → 0 hits); `V-15` re-counts §17's directory rows and does not re-derive the universal. On the alternative
    "requirement" reading the universal is **unsatisfiable** for line 270, whose authority has no stable identity of its
    own and no declared exception. This is the same `FALSE_CLAIM` species the whole revision-6 turn existed to
    remediate.
  - **`SPEC_READY_FOR_OWNER_REVIEW = NO_PENDING_REMEDIATION`.** The frozen revision 6 is **corrected-by-nothing**: after
    the freeze the turn performed no repair (the governing instruction forbids rewriting frozen bytes), so the blocker
    stands in the artifact and a **later turn must remediate it** before the revision can be presented as a settled
    design. The three minimal repair options are recorded in the run ledger.
  - **Plan / implementation / probe gates — all closed.** `SPEC_READY_FOR_WRITING_PLANS = NO`;
    `WRITING_PLANS_INVOKED = NO`; `IMPLEMENTATION_AUTHORIZED = NO`; `LIVE_PROBE_AUTHORIZED = NO`. **No
    `READY_FOR_WRITING_PLANS` state is asserted anywhere by this entry.** The governing superpowers gate requires
    **owner review of the actual frozen written revision** before any plan writing; a `NOT_CERTIFIED` frozen revision
    carrying a known material blocker does not meet that gate.
  - **Closed and open residuals (re-verified against the frozen bytes; all four certification lanes and the parent
    agree).** `R6-B1` = **CLOSED** — all seven special slots are explicitly dispositioned in §8.3: −1/−3/−5/−7 Mode A,
    −2 Mode B, −4/−6 `UNBOUND_SPECIAL_SLOT` **all-zero** outside Mode A/B and outside `P20`, and a non-zero −4/−6 fails
    closed under `P12`. `R6-B3` = **CLOSED** — the spec self-identifies **REVISION 6** (H1, revision-identity prose,
    §1.1.A); its immediate predecessor is revision 5 = `4addd9c2…` / `c35416c9…`; and no self-identity of revision 6
    (commit, tree, blob or digest) occurs inside the file. `R6-B4` = **CLOSED** — the false `I-12`/`V-12`/`V-18`
    attribution is **absent**, and `V-18`'s **Class B** carries the no-producer-selected-retention rule. `R6-B2` =
    **NOT CLOSED** — the false §1.1 universal was deleted, but a **conditional form of the same universal was
    re-asserted in §3.3**; that is exactly `CV6-3-F1`.
  - **Unmoved invariants re-verified at this base.** A′ remains the selected architecture and §2 is **byte-identical**
    to revision 5 (empty 78-line section diff); the `OD-1(a)`-only scope is unchanged; **B1 is unchanged**
    (§8.4/§8.5/§10.2 byte-identical to revision 5: 48/12/13 lines); Stage B = `NEEDS_WORK`
    (`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`); `C12 = NOT_OBSERVED`; the live
    v3 probe remains **NOT EXECUTED**; **no** Stage-B `CERTIFIED_CANDIDATE_SHA`; maturity `M3_SYNTHETIC_READY`;
    **`NOT_PROMOTED`** — no Gate promotion and no Stage-B `PASS`; canonical `main` / `origin/main` unchanged at
    `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`. The evidence-DAG line authorizes **nothing** by itself.
  - **The durable design-ruling record remains the design authority**, and this lane **can** assert its bytes (unlike
    the entry above, which could not): `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`,
    decision-record id `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`, blob `8259d48a…`, **identical** at the
    revision-5 freeze, the revision-6 freeze and this base (`git diff --stat 4addd9c2 d1f4bc26 -- <path>` empty).
    Higher authorities are likewise byte-unchanged: `CANONICAL_CONTRACTS.md` `c0b665d7…`; C² rev-6 spec `f0d070f6…`;
    revision-9 plan `f6b89017…`.
  - **Honest limits and one disclosed pre-existing residual.** (i) The revision-6 **certification closeout**
    `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/certification-closeout.md` does **not
    exist** at this base (`git cat-file -e` fails; no ref carries it; the run directory holds `ledger.md` and seven
    lane memos), so this entry attributes **no** value to it — the owning record cited here is the run **ledger**
    §7/§9/§10. (ii) **Pre-existing privacy residual, not introduced by this lane.** The surface carries **one**
    pre-existing whole-file occurrence of the local-user-path class, in the `Worktree:` bullet near the top of this
    file, introduced by the original portfolio-v1 init commit and not by any remediation turn. This lane's
    **insertions-only** mandate forbids rewriting that pre-existing line, so it is disclosed here under the
    repository's **`HISTORICAL_AUDIT_PRIVACY_RESIDUAL`** class (spec §12.6) rather than repaired; a later, separately
    authorized hygiene turn may substitute the `<repo-root>` placeholder. **The inserted region of this entry contains
    no local-user-path value and no 64-hex digest.**
  - **Insertion, digest and placeholder proof (this lane's own commands).**
    ```
    git show d1f4bc26:<file> | grep -c .                     → 266   (pre-existing non-empty lines)
    grep -c . <file>                                        → 266 + 110
    git diff --numstat d1f4bc26 -- docs/gates/gate0/COORDINATOR_STATE.md   → 111  0
    git diff d1f4bc26 -- docs/gates/gate0/COORDINATOR_STATE.md | grep -c '^-[^-]'   → 0
    grep -nEo '[0-9a-f]{64}' docs/gates/gate0/COORDINATOR_STATE.md          → no match (whole file)
    local-user-path scan (patterns passed from the environment, never inlined):
      whole file  → 1 hit, the pre-existing `Worktree:` bullet at line 36 (disclosed above)
      inserted region only → 0 hits
    ```
- **State-surface ownership note (2026-09-20, evidence-DAG revision-6 remediation turn) — fourth entry.** This
  reconciliation was performed by lane `S-R6-state-reconciliation`, an **exclusive-ownership `CANDIDATE_WRITE`** lane
  whose writable set was **exactly two paths** — this file plus its own lane memo
  `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision6/lanes/S-R6-state-reconciliation.md`. The lane
  is **not** the author of the frozen revision-6 specification, **not** the author of the design-ruling record, and
  **not** the author of the run ledger. `STATE_MAINTENANCE_PROTOCOL.md` §2 reserves global current-state updates for an
  **independent** reconciliation agent, and §5 separates certified state from bookkeeping state. The parent
  **independently verified** this candidate; that verification is a **review, not an independent certification**.
  Honest limit: this surface therefore remains **`NOT_CERTIFIED`** as an attested state. History preservation honored
  at this lane's base `d1f4bc26…`: **266** pre-existing non-empty lines (271 lines total), **0 missing**; insertions
  only, **0 deletions and 0 rewrites**; and the surface remains free of any 64-hex digest
  (`grep -nEo '[0-9a-f]{64}'` → no match after this edit).

- **CURRENT evidence-DAG design-line state (2026-09-20, revision-7 single-blocker remediation turn —
  independent reconciliation).** This entry is appended **forward**; nothing above is deleted or rewritten.
  It records the state of the **evidence-DAG design line** after the line advanced from its frozen, uncertified
  revision 6 to a **frozen and certified revision 7**. Independently re-verified from repository bytes at this
  lane's frozen base `6831c8d3d9967a2d31e2a37642ada99948f5bc47` (`git rev-parse HEAD` = the same value; branch
  `agent/run-20260920-gate0-recovery-evidence-dag-spec-revision7/S-R7-state-reconciliation`;
  `git status --porcelain` empty at start; `git log -1` = `6831c8d3` "…CV7-1..CV7-4 certification memos, wave
  result and certification closeout - FINAL_CERTIFIED"). **Insertions only:** at this base the surface had
  **376** pre-existing non-empty lines (382 lines total); **all 376 are retained**, **0 deleted**, **0
  rewritten** — before/after counts and the `grep -c '^-[^-]'` deletion proof are recorded below.
  - **The revision-7 certified freeze identity — all four values independently re-derived by this lane.** The
    values below were taken from the prompt and from run evidence only as *hypotheses*, then re-measured from
    repository bytes; all four reproduce exactly.
    ```
    REVISION7_SPEC_FREEZE_COMMIT  9c9d1f7e63b7015cf628aadfd493210a430c02f7
    REVISION7_SPEC_BLOB           c2011ad8874a24d8d3459e20cf6d89d53472ccc1
    REVISION7_SPEC_SHA256         c74615e3…   (abbreviated here by rule; the full value's one lawful
                                               home is the revision-7 run ledger §7, per MB-1 above)
    REVISION7_SPEC_LINES          1494
    ```
    Commands and observed output: `git cat-file -t 9c9d1f7e…` → `commit`; `git merge-base --is-ancestor
    9c9d1f7e… HEAD` → true (it is an ancestor of this lane's base); `git rev-parse 9c9d1f7e…:<spec>` =
    `git rev-parse HEAD:<spec>` = `git hash-object <spec>` = `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`;
    `git show 9c9d1f7e…:<spec> | shasum -a 256` = `c74615e3…` (full value reproduced exactly in this lane's own
    memo); `git show 9c9d1f7e…:<spec> | wc -l` = **1494**; and `git diff --stat 9c9d1f7e HEAD -- <spec>` is
    **empty**, so no character of the specification changed after the freeze. The freeze commit's own stat is
    **exactly 1 path, 31 insertions / 38 deletions**, and its parent is `a7cbe6abda0e7d2960fe9c3d93bd6f7703e44734`,
    the spec-writing base the frozen spec's §1.1 names. The predecessor re-derives as revision 6 =
    `70ed8b67437a562d4fbe57193b1e3929822c6db6` / blob `93f334a07625a6ef74082c7c14b2ea156d36e969` (1501 lines),
    matching §1.1.B. The artifact carries **no** identity of its own revision (its commit, blob and digest
    appear nowhere in its bytes), so these values have exactly one home: the run ledger §7 and the closeout.
  - **Freeze scope — the invariant conservation this lane measured itself.** Section-level comparison of the
    frozen revision-6 bytes against the frozen revision-7 bytes shows **only four** changed sections — §1.1
    (revision/predecessor re-point), §3.3 (the blocker's paragraph deleted), §14.3 (spec-writing base re-point
    to `a7cbe6ab…`) and §17 (a navigational-section-number sentence plus the revision-7 token) — and
    **byte-identical** `§2` (78 lines), `§2.1`, `§2.2`, `§3.2`, `§4.3`, `§8.3` (78), `§8.4` (49), `§8.5` (13),
    `§9.5` (72), `§10.2` (14), `§14.4` (34) and `§15` (45).
  - **`SPEC_CERTIFIED = YES`.** Four independent certification lanes (`CV7-1`…`CV7-4`) returned
    `CV7_1 = CV7_2 = CV7_3 = CV7_4 = CERTIFIED` from **exactly** this freeze commit, each in its own
    out-of-tree worktree, and the parent's independent check passed on the same frozen bytes; the run's
    `PRIMARY_DISPOSITION` is `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`. That wave result is the
    **owning record** (run ledger §8/§10 and certification closeout §4–§6). This lane re-derived the freeze
    identity, the blocker basis and the invariant conservation from repository bytes itself; it did **not**
    re-run the certifier lanes and does not restate their findings as its own measurement.
  - **`SPEC_READY_FOR_OWNER_REVIEW = YES`; `SPEC_READY_FOR_WRITING_PLANS = NO_PENDING_OWNER_REVIEW`;
    `WRITING_PLANS_INVOKED = NO`; `IMPLEMENTATION_AUTHORIZED = NO`.** The written revision 7 did not exist when
    the owner approved this bounded remediation design, so per the governing Superpowers hard gate the owner
    must review and approve the **actual frozen Revision-7 artifact** before any plan writing. **Owner review
    has NOT yet occurred, and therefore no `READY_FOR_WRITING_PLANS` state is asserted anywhere by this entry** —
    and none exists on this surface. A certified specification is not an owner-approved specification; this
    entry takes, decides, pre-empts and implies no owner decision.
  - **The single blocker `CV6-3-F1` (family `R6-B2`) is CLOSED at its root — not narrowed.** Revision 6's §3.3
    **"Authority citation form"** paragraph — a false universal, derived by this lane as the only blocker the
    revision-7 turn was authorized to close — is **absent** from revision 7. Basis re-derived by this lane:
    `grep -c 'Authority citation form'` → **1** on the revision-6 bytes versus **0** at the freeze and **0** in
    the on-disk file; `grep -n 'Authority citation'` → no match of any variant; `grep -n 'one particular form'` →
    no match; and `grep -n 'authority cell'` matches **only inside §1.1.F's own non-claim** ("no other section
    of this specification may claim … that … every authority cell of any table uses one particular form"), so
    **§1.1.F is no longer contradicted** by any section. The replacement §3.3 — "Declared counts — derived
    echoes, not normative authority" — is a **non-assertion**, and the preamble and the 12-row echo table it
    sits above are **byte-identical** to revision 6, with all 12 authority cells unchanged: 8 cite a stable
    `TABLE-*` identity, 2 are the declared prose-set exceptions (`Conditional nodes` → §3.2; `Rank groups` →
    "distinct ranks in §4.3"), and 2 name a §-local table or the §17 directory. The one sentence revision 7
    added in §17 ("Section numbers are navigational prose, not authority") is a **different** claim and does
    **not** re-assert the deleted universal: this lane falsification-tested it (`grep -nE '§[0-9.]+ is (the
    )?authority'` → no match; §15's 21 `V-`rows contain no authority-cell or citation-form subject; `V-15`
    re-counts §17's directory rows, consistent with §17 naming the **directory** as that count's authority).
    **`RELOCATED_FALSE_UNIVERSAL = NONE`.** The defect was the universal itself, so deleting it required no new
    identifier, table, check, predicate or failure code.
  - **Prior families — all remain closed.** `R6-B1` = **CLOSED** — all **seven** special slots are explicitly
    dispositioned in §8.3: `−1`, `−3`, `−5`, `−7` `BOUND_RETAINED_OBJECT` Mode A; `−2` Mode B; and `−4`, `−6`
    `UNBOUND_SPECIAL_SLOT` **all-zero**, outside Mode A, outside Mode B and outside `P20`'s evidence-value
    domain, with a non-zero `−4`/`−6` failing closed under `P12` (`SEAL_PROJECTION_ELISION_INVALID`). `R6-B3`
    = **CLOSED** — the artifact self-identifies as **REVISION 7** (H1, the revision-identity prose and §1.1.A
    all read REVISION 7) with **revision 6 as its immediate predecessor** (`70ed8b67…` / `93f334a0…`, matching
    §1.1.B), and it contains no self-identity hex of its own. `R6-B4` = **CLOSED** — the false
    `I-12`/`V-12`/`V-18` attribution is absent, and the no-producer-selected-retention rule is carried by §9.5
    and `V-18`, with the spec stating explicitly that `I-12`/`V-12` are **not** relied on for it. Revision-5
    `MB-C1` = **CLOSED** — §1.1.D still carries the normative prohibition on a manually maintained exhaustive
    changed-section list, and §17's closing sentence states it names no revision-7 edit. Revision-5 `FV2-B1` =
    **CLOSED** — `P20` (§9.5) has **exactly two** modes, **Mode A** `RETAINED_OBJECT` and **Mode B**
    `RETAINED_SEAL_TIME_MEASUREMENT_ONLY`, whose closed exhaustive `MEASUREMENT_ONLY_DIGEST_KEYS` set has
    **exactly two members** (`requirements_blob_sha256`, `cms_signature_blob_sha256`); the all-zero unbound
    slots are declared **outside** the domain rather than given a third mode, and the two modes are mutually
    exclusive by construction.
  - **Unmoved invariants re-verified at this base.** **A′** remains the selected architecture (privacy-reduced,
    content-addressed, CodeDirectory-anchored build-output evidence projection; §2 byte-identical to revision
    6); the **`OD-1(a)`-only** scope is unchanged (`DR-1` retains and applies B1, `DR-9` supports `OD-1(a)`
    only, with no live `OD-1(b)` branch); **B1 is unchanged** (§8.4/§8.5/§10.2 byte-identical to revision 6:
    49/13/14 lines); Stage B = **`NEEDS_WORK`**
    (`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`); **`C12 = NOT_OBSERVED`**;
    the live v3 probe remains **NOT EXECUTED**; **no** Stage-B `CERTIFIED_CANDIDATE_SHA` (the revision-7 freeze
    is a *design* subject commit, not a runtime candidate); maturity **`M3_SYNTHETIC_READY`** (value current; the
    currency qualification already annotated above — "correct value, stale provenance" — still applies);
    **`NOT_PROMOTED`** — no Gate promotion and no Stage-B `PASS`.
  - **Canonical `main` — verified as far as a lane lawfully can.** Locally, `refs/heads/main`,
    `refs/remotes/origin/main` and `refs/remotes/origin/HEAD` all resolve to
    `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (`git log -1` = "docs: align executor-aware subagent policy"),
    and that commit is **not** an ancestor of this lane's base. **Honest limit: `NOT_OBSERVED` at the remote.**
    A lane cannot reach the network, so no live `ls-remote`/fetch was possible; the canonical-main statement
    rests on the last-fetched remote-tracking refs in this worktree, not on a live remote observation.
  - **The durable design-ruling record remains the design authority, byte-unchanged.**
    `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`, decision-record id
    `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`, blob
    `8259d48aac1bac40878a5288fc70e95f353431ac` — **identical** at the revision-6 freeze, the revision-7 freeze,
    this base and on disk, with `git diff --stat <rev6> HEAD -- <path>` empty. Higher authorities are likewise
    byte-unchanged: `CANONICAL_CONTRACTS.md` `c0b665d7…`; C² rev-6 spec `f0d070f6…`; revision-9 plan
    `f6b89017…`; historical recovery design `1454b464…`.
  - **The evidence-DAG line authorizes nothing by itself.** No implementation, no plan writing, no live probe,
    no build or signing, no entitlement/signing widening, no provider/network egress, no model download, no
    dependency install, and no Gate promotion is authorized by the revision-7 specification, by A′, or by the
    design-ruling record. Design authority and runtime authorization are distinct and not transitive.
  - **`HISTORICAL_AUDIT_PRIVACY_RESIDUAL` (spec §12.6) — disclosed, not repaired.** This surface carries
    **one** pre-existing whole-file occurrence of the local-user-path class, in the `Worktree:` bullet near the
    top of the file (line 36), introduced by the original portfolio-v1 init commit and **not** by this lane or
    by any remediation turn. This lane's **insertions-only** mandate forbids rewriting it, so it is disclosed
    here under the repository's `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` class and left unrepaired; a later,
    separately authorized hygiene turn may substitute the `<repo-root>` placeholder. Scan of the **inserted
    region** with the same env-built patterns → **0 hits**, so this lane introduced no such value. This matches
    the run ledger §9.6 and the closeout §8, which predicted exactly one such pre-existing occurrence.
  - **Honest limit on the certification closeout.** The revision-7 closeout is cited above only as the record
    that owns the wave; this lane did not verify any claim about the closeout's own bytes beyond the sections
    it read. The revision-7 turn itself performed **no repair after the freeze**, so nothing about the blocker
    stands deferred to a later revision-7 edit; the "later turn" deferral in the revision-6 entry above is
    discharged **forward** by this freeze, not rewritten.
  - **Insertion, digest and placeholder proof (this lane's own commands).**
    ```
    before:  wc -l <file>                                → 382   (376 pre-existing non-empty lines)
    after:   wc -l <file>                                → 382 + 160
             grep -c . <file>                            → 376 + 159
             git diff --numstat <base> -- <file>         → 160  0
             git diff <base> -- <file> | grep -c '^-[^-]' → 0
             grep -nEo '[0-9a-f]{64}' <file>             → no match (whole file, exit 1)
    local-user-path scan (patterns built from the environment, never inlined):
             whole file       → 1 hit, the pre-existing `Worktree:` bullet at line 36 (disclosed above)
             inserted region  → 0 hits
    path forms used in the inserted region: `<repo-root>` / `<user-home>` / `<lane-root>` placeholders only
    ```
    The 382 pre-existing lines are retained byte-for-byte at their original positions (the entry was appended
    by concatenation), so the `0` deletion count and the empty `-[^-]` match set are the mechanical
    insertions-only proof. The full revision-7 spec digest is deliberately **not** inlined here: its one lawful
    home is the run ledger §7 named above, and inlining it would create the second, drift-prone anchor home
    documented as the `MB-1` defect class.
- **State-surface ownership note (2026-09-20, evidence-DAG revision-7 remediation turn) — fifth entry.** This
  reconciliation was performed by lane `S-R7-state-reconciliation`, an **exclusive-ownership `CANDIDATE_WRITE`**
  lane whose writable set was **exactly two paths** — this file plus its own lane memo
  `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/lanes/S-R7-state-reconciliation.md`.
  The lane is **not** the author of the frozen revision-7 specification, **not** the author of the design-ruling
  record, **not** the author of the run ledger, and **not** the author of the certification closeout.
  `STATE_MAINTENANCE_PROTOCOL.md` §2 reserves global current-state updates for an **independent** reconciliation
  agent, and §5 separates certified state from bookkeeping state — so the certification anchor named here is the
  certified spec subject commit, not this bookkeeping head. The parent **independently verified** this
  candidate; that verification is a **review, not an independent certification**. Honest limit: this surface
  therefore remains **`NOT_CERTIFIED`** as an attested state, and **owner review has not occurred**. No runtime
  action of any kind — build, signing, probe, provider/network egress, model download, dependency install, public
  API change or Gate promotion — was performed by this lane. History preservation honored at this lane's base
  `6831c8d3…`: **376** pre-existing non-empty lines (382 lines total), **0 missing**; insertions only,
  **0 deletions and 0 rewrites**; and the surface remains free of any 64-hex digest
  (`grep -nEo '[0-9a-f]{64}'` → no match after this edit).

- **CURRENT evidence-DAG design-line state (2026-09-20, implementation-plan (`writing-plans`) turn —
  independent reconciliation).** This entry is appended **forward**; nothing above is deleted or rewritten.
  It records the state of the **evidence-DAG line** after the owner-approved, certified **revision-7
  specification** was converted into ONE frozen **implementation plan** and that plan failed its clean
  three-lane review. Independently re-verified from repository bytes at this lane's frozen base
  `779101f6025d81e0e6807488dd46a1177683b400` (`git rev-parse HEAD` = the same value; branch
  `agent/run-20260920-gate0-recovery-evidence-dag-implementation-plan/S-PLAN-state-reconciliation`;
  `git status --porcelain` empty at start). **Insertions only:** at this base the surface had **535**
  pre-existing non-empty lines (542 lines total); **all 535 are retained**, **0 deleted**, **0 rewritten** —
  before/after counts and the deletion proof are recorded below.
  - **The certified spec identity — re-derived by this lane, not taken from any prompt or memo.**
    ```
    CERTIFIED_SPEC_SUBJECT_COMMIT  9c9d1f7e63b7015cf628aadfd493210a430c02f7
    CERTIFIED_SPEC_BLOB            c2011ad8874a24d8d3459e20cf6d89d53472ccc1
    CERTIFIED_SPEC_SHA256          c74615e3…   (abbreviated here by rule; the full value's one lawful
                                               home is the revision-7 run ledger §7, as the entries above
                                               already establish)
    CERTIFIED_SPEC_LINES           1494
    ```
    Commands and observed output: `git cat-file -t 9c9d1f7e…` → `commit`;
    `git merge-base --is-ancestor 9c9d1f7e… HEAD` → true (ancestor of this base);
    `git rev-parse 9c9d1f7e…:<spec>` = `git rev-parse HEAD:<spec>` = `git hash-object <spec>` =
    `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`; `git show 9c9d1f7e…:<spec> | shasum -a 256` =
    `c74615e3…`; `git show 9c9d1f7e…:<spec> | wc -l` = **1494**; and
    `git diff --stat 9c9d1f7e HEAD -- <spec>` is **empty**, so no character of the specification changed
    after the freeze. `SPEC_CERTIFIED = YES` is carried by the revision-7 run's owning record
    `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-revision7/certification-closeout.md`
    (`PRIMARY_DISPOSITION = GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`, all four certifier lanes
    `CV7_1`…`CV7_4` `CERTIFIED`, `PARENT_INDEPENDENT_CHECK = PASS`). This lane re-derived the freeze
    identity from repository bytes itself; it did **not** re-run the certifier lanes.
  - **Owner spec review — APPROVED; the revision-7 certification-pending state above is discharged
    forward.** The preceding entry recorded `SPEC_READY_FOR_OWNER_REVIEW = YES` with owner review **not yet
    occurred**. That is now **superseded forward**: the implementation-plan turn's run ledger
    (`docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/ledger.md` §1) records
    **`Owner spec review = APPROVED`** and states that *"the owner reviewed and approved the actual
    certified Revision-7 artifact"*, which is what authorized plan writing at all. Nothing above is
    rewritten; the earlier "owner review has not occurred" clause described the then-current state only. The
    approval is recorded here as the turn's stated disposition — this lane cannot observe an owner decision
    directly and asserts nothing beyond that record.
  - **The implementation-plan freeze identity — all four values independently re-derived by this lane.**
    ```
    PLAN_PATH             docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md
    PLAN_FREEZE_COMMIT    7e849a4f76060b05961c2b6041a267db6fb0f6bf
    PLAN_BLOB             827ad4e19f56812562dc93376a36f33204800a8d
    PLAN_SHA256           2cedb583…   (abbreviated here by rule; the full value's one lawful home is the
                                       implementation-plan run ledger §6, per the same MB-1 rule)
    PLAN_LINES            4763
    ```
    Commands and observed output: `git cat-file -t 7e849a4f…` → `commit`;
    `git merge-base --is-ancestor 7e849a4f… HEAD` → true; `git rev-parse 7e849a4f…:<plan>` =
    `git rev-parse HEAD:<plan>` = `git hash-object <plan>` = `827ad4e19f56812562dc93376a36f33204800a8d`;
    `git show 7e849a4f…:<plan> | shasum -a 256` = `2cedb583…`;
    `git show 7e849a4f…:<plan> | wc -l` = **4763**. The freeze commit introduces **exactly one path**
    (`1 file changed, 4763 insertions(+)`), and its parent re-derives as
    `8a5e4fd91d85b19218687c425a6a579cacb72a9d`.
  - **The plan file was NOT edited after its freeze commit — verified.** `git diff 7e849a4f… HEAD -- <plan>`
    is **empty** and `git diff --stat` prints nothing. The run ledger §6 states the same rule the turn
    honored: any material review finding means `PLAN_NEEDS_WORK` and the plan is **not** silently patched.
    The run's own constraint table records `PLAN_MODIFIED_AFTER_FREEZE = NO`.
  - **Plan verdict: `PLAN_NEEDS_WORK` — the review PASS condition was NOT met.** Three fresh independent
    lanes spawned from exactly the freeze commit `7e849a4f…`, each `REVIEW_ONLY` with one memo:
    ```
    PR1-spec-coverage-traceability   PR1_BLOCKED
    PR2-executability-tdd-interfaces PR2_BLOCKED
    PR3-authority-safety-boundary    PR3_BLOCKED
    ```
    The owning record for the wave is the planning closeout
    `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/planning-closeout.md`
    (`PRIMARY_DISPOSITION = GATE0_RECOVERY_EVIDENCE_DAG_IMPLEMENTATION_PLAN_NEEDS_WORK`, blob
    `26373344f3309b69974460d9170b5c583e5e5bb8`). **Honest limit on its reachability:** that closeout is
    **not present** in this lane's worktree history — `git cat-file -e HEAD:<closeout>` fails, and the file
    is absent from the run directory on disk (which holds `ledger.md` plus **seven** lane memos). It **is**
    reachable in this repository at commit `e0e8a19548ccbbe99ff317248ea8ce46431e6aa5`, whose parent is this
    lane's base `779101f6…`, and which is carried **only** by the local
    `controller/gate0/portfolio-v1` branch (`origin/controller/gate0/portfolio-v1` is still
    `8a5e4fd9…`, so the closeout is **local-only, not remote-durable**). This entry therefore cites the
    closeout by **commit, blob and path**, attributes to it only what this lane read at that commit, and
    treats the three lane memos plus the run ledger as the co-owning evidence.
  - **Parent-confirmed material defects — re-checked against the frozen bytes.** The parent did not take a
    majority vote; it re-derived the findings and **confirmed** them, including by executing the plan's own
    code paths. Two decisive confirmed defects:
    - **`PB-1` — the Git tree builder cannot address nested paths; CONFIRMED BY THIS LANE'S OWN EXECUTION.**
      `GitObjectStore.create_tree` (plan `:848–851`) builds one `mktree` payload of
      `100644 blob <sha>\t<full-path>` lines and pipes it straight to `git mktree`. `git mktree` **rejects
      any entry path containing `/`**. This lane reproduced it independently in a throwaway temp repo
      (no lane path touched):
      ```
      printf '100644 blob %s\tnested/dir/deep.txt\n' "$B" | git mktree        → exit 128
        fatal: path nested/dir/deep.txt contains slash
      printf '100644 blob %s\tplain.txt\n'         "$B" | git mktree        → exit 0
      same nested entry with --missing                                       → exit 128
      ```
      The plan's own file structure and fixtures name nested member paths, and Tasks 4, 6, 8, 9, 13, 17 and
      the orchestrator all build nested trees — so `create_tree` is broken for **every** nested path, and
      Task 2's flat-path tests hide it. Fix direction is a recursive/bottom-up tree builder or
      `git update-index --add --index-info` + `write-tree`.
    - **`PB-2`-class unreachable RED/GREEN plus a digest-identity confusion.** Independently visible in the
      frozen bytes: `_preimage_exists` (plan `:3195–3203`) compares a recorded **SHA-256** evidence digest
      against `store.blob_at(...)` / `store.tracked_blob_ids(...)`, which return **git SHA-1 blob ids**, so
      the comparison can never match and the Mode-A/Mode-B retention tests are unreachable as written. The
      plan's registry/`len(...) == 31` assertion against **29** predicate ids (`PR1`, `PB-2`) and the
      Task-16 `codesign`/`BUILD_ROOT` and `evaluate_p23` defects (`PR3` `BLOCKER-1`…`BLOCKER-4`) are
      confirmed material by the parent. This lane verified the two named defect sites in the frozen bytes; it
      did **not** re-execute every task's tests, and does not restate the reviewers' findings as its own
      measurement beyond those sites.
  - **Plan status gates — recorded from the owning closeout and re-checked here.**
    `PLAN_READY_FOR_OWNER_REVIEW = NO` (one remediation/revision generation is required first, then a clean
    three-lane review, before the owner may be asked to approve); `IMPLEMENTATION_AUTHORIZED = NO`;
    `EXECUTION_METHOD_STARTED = NO`; `SUBAGENT_DRIVEN_DEVELOPMENT_INVOKED = NO`; `EXECUTING_PLANS_INVOKED =
    NO`. `WRITING_PLANS_INVOKED = YES` — writing the plan was this turn's authorized act. **No remediation
    was performed in the turn**, and none is performed by this lane.
  - **The plan is a CANDIDATE ONLY — not authority, and not approvable as frozen.** The owner must **not**
    be asked to approve this frozen plan revision, and no execution method (`subagent-driven-development`,
    `executing-plans`) may be started from it. Per the governing Superpowers sequence, the owner must
    review the **actual frozen plan after a remediation/revision generation** and a clean review — not this
    revision and not a summary of it — before any execution. The plan authorizes nothing by itself.
  - **Unmoved invariants re-verified at this base.** **A′** remains the selected architecture
    (privacy-reduced, content-addressed, CodeDirectory-anchored build-output evidence projection; spec §2);
    the **`OD-1(a)`-only** scope is unchanged (`DR-1` retains and applies **B1**, `DR-9` supports `OD-1(a)`
    only, with no live `OD-1(b)` branch); **B1 is unchanged**; Stage B = **`NEEDS_WORK`**
    (`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`); **`C12 =
    NOT_OBSERVED`**; the live v3 probe remains **NOT EXECUTED**; **no** Stage-B `CERTIFIED_CANDIDATE_SHA`
    exists (the plan freeze is a *planning* subject commit, not a runtime candidate); maturity
    **`M3_SYNTHETIC_READY`** (value current; the currency qualification annotated earlier — "correct value,
    stale provenance" — still applies); **`NOT_PROMOTED`** — no Gate promotion and no Stage-B `PASS`. These
    are the same values the plan's own gate banner and the turn closeout's `FORMAL_GATE0_STATE` block carry;
    the certified spec is design text and does not restate the maturity and Stage-B tokens, so this entry
    records them as **carried-forward invariants re-checked against the turn's owning records**, not as a
    fresh measurement of runtime state. No runtime action of any kind occurred this turn, so none of them
    could have moved.
  - **Canonical `main` — verified as far as a lane lawfully can.** Locally, `refs/heads/main`,
    `refs/remotes/origin/main` and `refs/remotes/origin/HEAD` all resolve to
    `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b` (`git log -1` = "docs: align executor-aware subagent
    policy"), and that commit is **not** an ancestor of this lane's base. **Honest limit: `NOT_OBSERVED` at
    the remote.** A lane cannot reach the network, so no live `ls-remote`/fetch was possible; the
    canonical-main statement rests on the last-fetched remote-tracking refs in this worktree, not on a live
    remote observation.
  - **The durable design-ruling record remains the design authority, byte-unchanged.**
    `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`, decision-record id
    `GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20`, blob
    `8259d48aac1bac40878a5288fc70e95f353431ac` — **identical** at the revision-6 freeze, the revision-7
    freeze, this base and on disk, with `git diff --stat 70ed8b67 HEAD -- <path>` empty. Higher authorities
    are likewise byte-unchanged: `CANONICAL_CONTRACTS.md` `c0b665d7…`; C² rev-6 spec `f0d070f6…`;
    revision-9 plan `f6b89017…`. None of them, and not the certified spec or the frozen plan, was modified
    by this lane.
  - **`HISTORICAL_AUDIT_PRIVACY_RESIDUAL` (spec §12.6) — disclosed, not repaired.** This surface still
    carries **one** pre-existing whole-file occurrence of the local-user-path class, in the `Worktree:`
    bullet near the top of the file (line 36), introduced by the original portfolio-v1 init commit and
    **not** by this lane or by any remediation turn. This lane's **insertions-only** mandate forbids
    rewriting it, so it is disclosed under the repository's `HISTORICAL_AUDIT_PRIVACY_RESIDUAL` class and
    left unrepaired; a later, separately authorized hygiene turn may substitute the `<repo-root>`
    placeholder. Scan of the **inserted region** with the same env-built patterns → **0 hits**, so this lane
    introduced no such value.
  - **The evidence-DAG line authorizes nothing by itself.** No implementation, no live probe, no build or
    signing, no entitlement/signing widening, no provider/network egress, no model download, no dependency
    install, no Generation-B execution, and no Gate promotion is authorized by the revision-7
    specification, by the frozen plan, by A′, or by the design-ruling record. Design authority, plan
    authority and runtime authorization are distinct and not transitive.
  - **Insertion, digest and placeholder proof (this lane's own commands).**
    ```
    before (base 779101f6): wc -l <file>                          → 542   (535 pre-existing non-empty lines)
    after:                  wc -l <file>                          → 740   (= 542 + 198)
                            grep -c . <file>                      → 732   (= 535 + 197)
                            git diff --numstat <base> -- <file>   → 198  0
                            git diff <base> -- <file> | grep -c '^-[^-]'  → 0
                            git diff <base>..HEAD -- <file> | grep -c '^-[^-]' → 0
                            grep -nEo '[0-9a-f]{64}' <file>       → no match (whole file, exit 1)
    local-user-path scan (patterns built from the environment, never inlined):
                            whole file      → 1 hit, the pre-existing `Worktree:` bullet at line 36
                            inserted region → 0 hits
    path forms used in the inserted region: `<repo-root>` / `<user-home>` / `<lane-root>` placeholders only
    ```
    So this entry adds **198** lines, of which **197** are non-empty, and removes none. The 542 pre-existing
    lines are retained byte-for-byte at their original positions, because the entry was appended by
    concatenation — so the `0` deletion count and the empty `-[^-]` match set are the mechanical
    insertions-only proof. The full plan and spec **sha256** digests are deliberately **not** inlined here;
    their one lawful home is the implementation-plan run ledger §6 and the revision-7 run ledger §7
    respectively, and inlining them would create the second, drift-prone anchor home documented as the
    `MB-1` defect class.
- **State-surface ownership note (2026-09-20, implementation-plan (`writing-plans`) turn) — sixth entry.** This
  reconciliation was performed by lane `S-PLAN-state-reconciliation`, an **exclusive-ownership
  `CANDIDATE_WRITE`** lane whose writable set was **exactly two paths** — this file plus its own lane memo
  `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-implementation-plan/lanes/S-PLAN-state-reconciliation.md`.
  The lane is **not** the author of the frozen implementation plan, **not** the author of the certified
  revision-7 specification, **not** the author of the design-ruling record, **not** the author of the run
  ledger and **not** the author of the planning closeout. `STATE_MAINTENANCE_PROTOCOL.md` §2 reserves global
  current-state updates for an **independent** reconciliation agent, and §5 separates certified state from
  bookkeeping state — so the plan anchor named here is the frozen planning subject commit, not this
  bookkeeping head. The parent **independently verified** this candidate; that verification is a **review,
  not an independent certification**. Honest limit: this surface therefore remains **`NOT_CERTIFIED`** as an
  attested state, and **owner review of the actual frozen plan has not occurred and must not be requested
  until a remediation generation produces a revised, cleanly reviewed plan**. No runtime action of any kind
  — build, signing, probe, provider/network egress, model download, dependency install, public API change or
  Gate promotion — was performed by this lane. History preservation honored at this lane's base
  `779101f6…`: **535** pre-existing non-empty lines (542 lines total), **0 missing**; insertions only,
  **0 deletions and 0 rewrites**; and the surface remains free of any 64-hex digest
  (`grep -nEo '[0-9a-f]{64}'` → no match after this edit).
