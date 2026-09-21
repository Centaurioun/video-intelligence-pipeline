# Gate-0 current state — ChatGPT A preparation

## Anchors

- Lane: `A`
- Immutable planning ref: `c79452810718f114e3b21beed01756c602e41f27`
- Expected launch main: `12e3b199591511f46c9e885008ad69237f462fb7`
- Freshly verified canonical `main`: `12e3b199591511f46c9e885008ad69237f462fb7`
- `CANONICAL_MAIN_CHANGED=NO`
- Owned branch: `chatgpt/gate0-prep-v1`, created from canonical main, not from the planning branch.
- Freshly verified Gate-0 controller: `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Gate-0 coordinator-state blob at that controller head: `0136e028226db7afd2047e90dbcde0afd99bacfa`
- Evidence-DAG revision-7 certified spec freeze: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`; spec blob `c2011ad8874a24d8d3459e20cf6d89d53472ccc1`.
- Evidence-DAG implementation-plan freeze: `7e849a4f76060b05961c2b6041a267db6fb0f6bf`; plan blob `827ad4e19f56812562dc93376a36f33204800a8d`.

## Authority reconciliation

The canonical-main handoff is not current for the Gate-0 recovery frontier. At `12e3b199591511f46c9e885008ad69237f462fb7`,
`docs/project/01_CURRENT_STATE_AND_HANDOFF.md` still carries a dated Gate-0 ref
`0ed4ae84...` and describes an earlier C² plan-approval frontier. The current Gate-local controller
has materially later 2026-09-19/20 recovery, certification, architecture-reset, evidence-DAG, and
implementation-plan-review evidence.

This is preserved as a **stale handoff**, not rewritten history. Under
`docs/project/STATE_MAINTENANCE_PROTOCOL.md`, explicit current authorization and freshly verified
governing repository evidence outrank the stale mutable handoff.

The current evidence-DAG spec, design ruling, plan, plan closeout, architecture-reset review, and related
run evidence are **not present** at `BASE_MAIN=12e3b199591511f46c9e885008ad69237f462fb7` (GitHub content lookup returns 404 at
that ref). They are present on the Gate-0 controller lineage. This lane therefore records a
cross-branch reconciliation package; it does not silently import those controller-only authority
artifacts into a main-based preparation branch.

## Formal Gate-0 state

| Claim | Status | Current value / basis |
|---|---|---|
| Gate-0 maturity | **VERIFIED** | `M3_SYNTHETIC_READY` |
| Stage B | **VERIFIED** | `NEEDS_WORK` / `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY` |
| C12 | **NOT_OBSERVED** | No validity-bearing live C12 evidence |
| Live v3 signed probe | **NOT_OBSERVED** | Repository records `NOT_EXECUTED` |
| Stage-B `CERTIFIED_CANDIDATE_SHA` | **NOT_OBSERVED** | none exists |
| Gate promotion | **BLOCKED** | `NOT_PROMOTED`; no promotion authority inferred |
| Recovery evidence-DAG revision-7 spec | **VERIFIED** | `GATE0_RECOVERY_EVIDENCE_DAG_SPEC_FINAL_CERTIFIED`; all CV7-1..CV7-4 certified; owner subsequently approved the certified spec for plan writing |
| Frozen evidence-DAG implementation plan | **BLOCKED** | `GATE0_RECOVERY_EVIDENCE_DAG_IMPLEMENTATION_PLAN_NEEDS_WORK`; PR1/PR2/PR3 all blocked; `PLAN_READY_FOR_OWNER_REVIEW=NO`; `IMPLEMENTATION_AUTHORIZED=NO` |
| Exact base-main portable test execution in this lane | **NOT_OBSERVED** | exact filesystem snapshot could not be materialized in the ChatGPT sandbox; see `portable-verification.md` |

## Stage-A / Stage-B history that remains relevant

1. Earlier C² Phase-A Tasks 1–8 reached a certified synthetic/local implementation candidate. This is
   historical evidence, not a Stage-B PASS.
2. The historical Task-9 signed live-probe path was never executed. The then-observed prerequisites
   included unavailable local model/runtime inputs and signed-bundle filesystem/tool-read constraints.
3. Owner-approved C² v3 pre-live Tasks 1–20 were later pursued. Generation A ended
   `GOAL_BLOCKED_TECHNICAL / BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`; the intended final
   live evidence package was not created.
4. The 2026-09-19 reproducibility-recovery A1–A17 design went through several remediation/certification
   generations and still ended final recertification **NOT_CERTIFIED**.
5. A 2026-09-20 architecture reset concluded
   `EXISTING_RECOVERY_DESIGN_DISPOSITION=REPLACE_WITH_HISTORY`; the old A1–A17 mechanism is preserved
   for provenance but is not the current recovery architecture.
6. The replacement evidence-DAG/A′ design reached certified revision 7 and was owner-approved for
   implementation-plan writing.
7. The first implementation plan for that certified spec was frozen once and independently reviewed.
   It remains `PLAN_NEEDS_WORK` with twelve material blocker families (PB-1..PB-12). No subsequent
   Gate-0 substantive commit remediates that plan. Eight later commits through controller head
   `246bc4abadbc74a7ff0690cd45b7b606c5354bbc` change only generic handoff/orchestration surfaces, not the Gate-0 spec, plan,
   closeout, or coordinator state.

## Exact current frontier

**VERIFIED frontier:** the current frozen evidence-DAG implementation plan is not executable authority
and must not be submitted for owner approval. A bounded **plan-revision generation** must close PB-1..PB-12
without widening the certified revision-7 spec, then receive a clean plan review. Only after that may the
owner review the revised frozen plan.

This preparation lane does not rewrite the controller-only 4,763-line plan because:
- this lane owns only `chatgpt/gate0-prep-v1`;
- its required base is current canonical main;
- the frozen plan and its certified governing spec/ruling are absent from that base;
- copying a new quasi-authoritative plan onto a branch that lacks the governing authority chain would
  create a second drift-prone plan surface.

Instead, `plan-remediation-packet.md` captures the exact bounded remediation requirements for the
next plan-revision owner, while preserving the original frozen plan unchanged.

## Evidence labels

- **VERIFIED** above means directly checked against current GitHub refs/artifacts in this run.
- **PENDING** means a defined downstream action has not yet occurred.
- **NOT_OBSERVED** means evidence is unavailable/not collected; it is not upgraded to an evidence class.
- **BLOCKED** means the named current gate cannot lawfully or technically proceed from the current artifact.
- **INFERENCE** is used only where explicitly marked; no Gate-0 PASS or promotion is inferred.
