# Gate-3 / editorial / QC candidate convergence survey

**Lane:** `GATE3-EDITORIAL`  
**Survey base:** `72c71b7474968fa2dc88ecf9145489226a4cc986`  
**Worktree:** `survey/ccv1-gate3-editorial` (base unchanged before this memo)  
**Scope:** lineage/disposition/dependency survey only. This memo is not an implementation acceptance or Gate promotion.

## Candidate lineages and dispositions

| Candidate | Exact evidence head(s) | Disposition / boundary |
|---|---|---|
| Synthetic Gate-3 functional prototype | code `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`; evidence `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1`; corrected preservation tip `d02186627ddb48113b79ddd97022dfc5062200bf`; independent audit `8f4b6afb6f0f4d4d605ca7354f00320edd732f60` | `GATE3_FUNCTIONAL_PASS_INDEPENDENTLY_ACCEPTED` for the local synthetic end-to-end prototype only. `M1_CONTRACTED` remains authorized; `M3_SYNTHETIC_READY` is evidence-supported but promotion is `OWNER_RULING_PENDING`. Historical static-security status remains `AUTHORITY_PROTOCOL_STATIC_CERTIFICATION_BLOCKED`; deferred hardening remains `DEFERRED_BY_OWNER_FOR_PROTOTYPE_COMPLETION`. Development stopped at the owner functional finish line. |
| Earlier FVS functional slice | substantive code `221b5a96a4e81e2360281e9c6d5c5b003db85364`; historical functional vertical-slice head `48d8889e2bc36f808128250bc67e794ff49b43f3` | `FVS_MILESTONE_FUNCTIONAL`; local/synthetic development evidence. Superseded as current terminal status by the real-source FVS integration record; retained as provenance, not erased. |
| Bounded real-source FVS / preview | accepted integration `main` head `0c445f98abdeff4a2852217e10325ec5bc9b52be` (per integration ledger); current canonical observation in this survey base is `72c71b7474968fa2dc88ecf9145489226a4cc986`; terminal v4 preview record under `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/` | `REAL_SOURCE_FVS_MAINLINE_INTEGRATION=VERIFIED_SUCCESS`; bounded local non-production preview `REAL_SOURCE_FVS_LOCAL_NON_PRODUCTION_PREVIEW_PASS`. Human `ACCEPT` is a separate editorial artifact from the technical preview. Preview/verifier/technical QC/receipt PASS is scoped to the recorded source, interval, stream and run. It does not establish visual/audio observation, production eligibility, export, Gate promotion, archive-wide quality, or OS-level egress denial. The media itself is not committed. |
| Root-G temporal/revision closure (later candidate lineage) | approved spec/plan commit `743d1415c7de80c8a3e9ceff980a31f2b17a4acc`; D-PROV-1 implementation `788e6342d2b5337fec4146ced473d8b588e92884`; D-REALPLAN-1 implementation `427dd1db3add1970f53779d80df6bdd76a196b0c`; fixture follow-up `9ab4d88f53e9e64525686f93782c2643ca30c48c`; Root-G execution ref currently observed at `3bd32ee2d4b61417ef5a401f1ba88e4004416c63`; Root-G/H integration ref `2a0b8782e08d895e0d0d3dc8f7c766df0f29ca83` | The later design/plan and commits provide implementation evidence for D-PROV-1 (locator timebase admissibility, frame-only endpoint candidates, pre-publication measured-timebase agreement) and D-REALPLAN-1 (exact decision/revision binding and revision lineage/readback). The current integration ref is a distinct downstream candidate; these commits alone do not establish that all work was integrated or independently accepted at the surveyed canonical base. Preserve the Root-G scoped authority, exact file list and contract dependencies when reconciling. |
| Root-M editorial/render/QC closure | terminal Root-M execution ref `b6265e3d758b7d66937852165f7432f78b22a170` (`origin/execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure`) | Candidate software closure with accepted lane dispositions recorded in `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/DISPOSITIONS.md`; this is a separate execution branch, not canonical main. It closes bounded human-decision/editorial-plan/revision binding, render admission/safety, exit gate and receipt/QC authority issues through parent-adjudicated integrations. The final handoff still records unresolved cross-root/shared-contract items and pre-existing test/verifier qualifications; do not call the branch a Gate promotion or production-ready. |

## Root-M editorial/render/QC result and remaining dependencies

The Root-M record identifies a set of shared-contract deltas, not a blanket closure of every Gate-3 concern. In particular:

- Root M closed its own fresh-construction decision/revision check in `src/vip_fvs/editorial_plan.py`; the independent Gate-3 `EditPlanRevision` predicate in `src/gate3/plan.py` remained a produced contract delta (M-DELTA-01). Root G separately specified/implemented its REAL plan revision rule. Keep synthetic bridge, Gate-3 generic plan and REAL plan semantics distinguished.
- Root M added authoritative-subject binding in Gate-3 receipt construction and recorded Root-N wiring as `FROZEN_PENDING_ROOT_N`; the handoff explicitly identified the coordinator call and another unmodified functional-prototype caller. A Root-M branch receipt capability is not proof that every consumer is wired.
- The Root-M produced-delta register also records schema-validator `$ref` limitations, absent referenced repository surfaces, and other cross-root items. These require their named owner/disposition; they are not silently closed by Root-M's branch completion.
- The Root-M final continuation reports no unresolved load-bearing blocker for its declared software capability, while retaining unresolved shared identity-contract debt and two pre-existing totality sensitivities. The full-tree run had three failures and the workspace verifier had known reference-pack / branch / prototype-env qualifications. The lane disposition record, continuation handoff and exact candidate head govern over a broad reading of “closure.”

## Deferred identifiers and status

- **D-PROV-1:** evidenced by `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md` and its implementation plan/commits above. It is a later Root-G temporal-authority problem family; distinguish its candidate commits from acceptance/integration disposition.
- **D-REALPLAN-1:** evidenced by the same design and plan, with implementation commit above. It is a later REAL decision-to-plan revision-binding problem family. Root M's separate synthetic editorial-plan closure does not subsume it.
- **D-ENV-1:** no matching identifier or problem record was found in the surveyed repository tree or the inspected Root-G/Root-M handoffs. Treat it as `NOT_OBSERVED` in this lane; do not invent a problem or infer an environment defect from the Root-M workspace-verifier qualification.

## Convergence constraints

1. Preserve exact candidate ancestry and contract blobs before selecting any convergence head; do not mix branch heads by title or assume a branch's presence means integration.
2. Retain the distinct evidence classes and coordinate domains: semantic candidate timestamps are not measured source PTS or cut authority; technical preview QC does not equal human visual/audio observation.
3. Gate-3 remains `M1_CONTRACTED`; prototype `M3_SYNTHETIC_READY` remains evidence-supported, not promoted. Protected/archive media, production export, broad validation and provider/cloud/model execution remain unauthorized or `NOT_OBSERVED` under the governing records.
4. Any later convergence needs explicit adjudication of Root-M produced deltas and Root-G dependencies, and must not rewrite the historical Gate-3 static-security finding or deferred-hardening marker.

## Evidence pointers

- `docs/audits/2026-09-15-gate3-functional-prototype-completion-reconciliation.md`
- `docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md`
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (Gate-3 and FVS overlays)
- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/ledger.md`
- `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/ledger.md`
- `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`
- `docs/superpowers/plans/2026-09-25-root-g-real-source-temporal-revision-closure-implementation-plan.md`
- Root-M execution artifacts at `origin/execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure`, especially `DISPOSITIONS.md`, `OPEN_PROBLEMS.md`, `handoff.json`, and survey S1–S6.

