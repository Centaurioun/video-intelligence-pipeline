# H3-E02 — Frozen Core h3-e02-core-v1.0.1

This is the launch-stable H1-E task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved tool/model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The already-verified FVS chain is the regression baseline; generalize it without upgrading its non-production authority.

## Goal

Generalize the sealed review-bundle and human-decision boundary into deterministic append-only editorial resume semantics with exact revision/refinement/source lineage.

## Required deliverables

- Preserve ReviewBundle as immutable AWAITING_EDITORIAL_DECISION evidence that pins source revision/digest, candidate MATCHED provenance, measured refinement identity/evidence digest, policy/scope digests, and display-only presentation values.
- Generalize review_bundle.py only where needed to accept the E01 request/refinement identity without weakening its closed dependency digest. Do not place an editorial decision inside the sealed bundle.
- Preserve HumanDecisionArtifact as EDITORIAL_INFERENCE from principal_kind=human only for the real-decision path. ACCEPT, REJECT, MODIFY remain distinct; model/tool principals cannot decide.
- Add deterministic editorial resume resolution over a sealed bundle plus append-only decision artifacts: identify zero/one current lineage head; accept idempotent replay of the same digest; reject forks, cycles, dangling supersedes, cross-bundle/source/refinement supersession, and in-place overwrite.
- REJECT is terminal/planless for that reviewed refinement. MODIFY is planless and requires a new/refined review artifact before a later ACCEPT; it cannot silently mutate the sealed bundle/refinement. ACCEPT is the only decision class eligible to feed E03 plan assembly.
- Every decision binds target_plan_revision exactly; a later revision requires a new decision or an explicitly inherited prior-plan lineage allowed by E03—never silently retarget an older decision.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-E01

Reconcile exact dependency heads at launch. A material consumed-contract/interface delta yields `DIRTY_BY_CONTRACT_DELTA`; do not silently bypass the predecessor or create a parallel truth model.

## Consumed contract fingerprints

- vip_fvs_editorial_plan: `5471eebcbf817d5f0bf0bde28355356154ea74f1`
- gate3_functional_candidate: `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`
- gate3_reconciliation: `a2e524da259598a8252185df41ea94e023947f80`
- gate3_refinement: `78d6c3b26ee877e11cfadc94a4ba0643a4ad8044`
- vip_fvs_review_bundle: `7224d355e885f7bcedaf82b095e9b3c51f44657d`
- vip_fvs_human_decision: `91a442e74b8109aaa195a422c7b7e1d46039f5c7`

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md#blob=ce96d0cead988a48fa3b3387fac029309f8baf62
- docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md
- docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md#blob=18f4817073e24a24661bdb8e8f49fb0c5fdf2d22
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- src/vip_fvs/review_bundle.py#blob=7224d355e885f7bcedaf82b095e9b3c51f44657d
- src/vip_fvs/human_decision.py#blob=91a442e74b8109aaa195a422c7b7e1d46039f5c7
- src/gate3/editorial.py#blob=2570e60a1b5d9738f8b3e44e49865e2973f8e6a2
- src/vip_fvs/editorial_plan.py#blob=5471eebcbf817d5f0bf0bde28355356154ea74f1
- H3-E01 exact dependency head at launch

## Exclusive write domain

- src/gate3/editorial.py
- src/vip_fvs/review_bundle.py
- src/vip_fvs/human_decision.py
- tests/vip_fvs/unit/test_human_decision.py
- tests/vip_fvs/integration/test_editorial_resume.py
- .orchestration/remaining-work/runs/H3-E02/
- tests/vip_fvs/unit/test_review_bundle.py

Persist detailed child findings under `.orchestration/remaining-work/runs/H3-E02/`; root context receives compact synthesis only.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`.
- `ROOT_IS_CONTROL_PLANE`.
- `RECYCLE_TERMINAL_CHILD_SLOTS`.
- `EXCLUSIVE_WRITER_OWNERSHIP`.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`.
- Behavior changes use TDD; unexpected failures use systematic-debugging; success uses verification-before-completion.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: BUILD_GREEN queues one feature-level review against the exact candidate generation.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: verification/repair blocks only dependent convergence, not unrelated READY BUILD.

## H4 decomposition guidance

- Dispatch lanes for sealed-bundle dependency digest, decision validation, supersession graph/resume resolver, ACCEPT/REJECT/MODIFY behavior, and concurrency-safe publication.
- Use exclusive writers for review_bundle.py, human_decision.py, and gate3/editorial.py. Keep resume resolution pure/read-only except for existing append-only save paths.
- An adversarial lane must build decision forks/cycles/dangling/cross-lineage supersedes and prove fail-closed behavior.
- A separate authority critic checks that principal_kind='human' or a string principal_ref is not treated as evidence-backed production/export authority.

## Task-specific frozen contract

- Review bundles and decisions are append-only sealed artifacts; editing history is new identity, not mutation.
- Human decision evidence class is EDITORIAL_INFERENCE.
- Decision lineage does not create source/temporal measurement evidence.
- A human-shaped principal record is not by itself production/export authority.
- No automatic editorial decision or model QC is permitted.

## Focused TDD / verification hooks

- RED: sealed ReviewBundle round-trip/digest remains stable and cannot be overwritten with a different dependency digest.
- RED: ACCEPT/REJECT/MODIFY exact dispositions; model/tool/synthetic principal cannot enter real-human decision path.
- RED: resume resolver finds one current head, is idempotent on same digest, rejects fork/cycle/dangling/cross-lineage supersedes.
- RED: MODIFY cannot directly build a plan and requires a new review/refinement cycle; REJECT remains planless.
- RED: ACCEPT pins bundle digest, dependency digest, refinement id/evidence digest, source revision/digest, and exact target plan revision.
- RED: concurrent publication cannot clobber a sealed decision artifact.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/unit/test_human_decision.py tests/vip_fvs/integration/test_editorial_resume.py
- git diff --check

Meaningful behavioral RED first; environment/tool absence is not a behavioral RED. Run disjoint lightweight test shards concurrently. Heavy FFmpeg work must use the task's declared resource lease and must not serialize unrelated lightweight work.

## Failure policy

- Unexpected failures use systematic-debugging before repair.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- PARK only affected descendants after bounded exhaustion; unrelated READY work continues.
- Temporal authority, source integrity, human-decision lineage, evidence-class, and receipt-integrity failures fail closed.
- Do not widen to protected media/production/provider/model authority to rescue a test.

## Prohibited scope

- production export, publication, distribution, or any production_eligible/export_eligible grant
- protected/archive-media execution without separate current exact-source authorization
- provider/cloud inference or transport
- model/checkpoint download/change
- semantic/model timestamps used as exact edit boundaries
- seconds × nominal FPS conversion for VFR/frame authority
- source mutation, rewrite, replacement, deletion, or cleanup
- automatic editorial ACCEPT/PASS by model/tool
- fabricated principal authority, policy authority, visual/audio observation, or Gate promotion
- canonical-main integration
- destructive Git operations

## Terminal receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-E02/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim requires exact candidate Git identity plus observed verification evidence.


## Final E01 time-base contract (successor delta)

This successor prepares E02 to consume the exact final E01 refinement contract at commit `fe8bb575866522939d93a535ff1dab132bd25c4f`, tree `63688e31fb063509ad23c64551dee519e2997b14`, with `gate3_refinement` source blob `78d6c3b26ee877e11cfadc94a4ba0643a4ad8044`. These are contract requirements for later separately authorized E02 implementation; this Frozen Core preparation does not claim product behavior has been implemented.

For NEW/current E01-bound ReviewBundle authority:

- Refinement timebase is byte-measured producer evidence. The exact final E01 authority binds `time_base.den` to the `media_timescale` measured from the named source bytes (or its resolved measurement artifact after exact E01 validation). An adapter boolean, probe agreement, or self-consistent fields alone do not establish this authority.
- `refinement.timebase.num` MUST equal `1`. In this E01-bound source/refinement context, `source.timebase.num` MUST also equal `1`, and `source.timebase` MUST exactly equal `refinement.timebase`.
- E02 MUST preserve producer evidence exactly and MUST NOT normalize equivalent rationals. A stored `2/50` is rejected for new binding authority; it is never rewritten as `1/25`.
- Generic shape validation outside this E01-bound context remains a positive-integer rational validator. Do not globally restrict every rational numerator to `1`; `2/50` remains representable where only generic shape validity is required.

## ReviewBundle successor and historical-v1 policy

- Newly created canonical ReviewBundle records use a distinct successor/v2 schema and envelope generation. Historical sealed v1 parsing and digest verification remain version-dispatched and unchanged. This milestone records the requirement only; it does not implement the schema or product behavior.
- Historical sealed v1 bundles remain immutable, readable, and displayable, and MUST NOT be republished or resaved as new current evidence. A canonical historical v1 bundle may enter a NEW decision/plan path only after exact current E01 revalidation succeeds. A noncanonical historical v1 bundle may remain historical/display evidence but gains no new binding or editorial authority if current E01 validation rejects it.
- E02 is a successor producer of `vip_fvs_review_bundle`; it MUST produce a new successor generation because `review_bundle.py` semantics will change. The actual successor fingerprint does not exist yet and MUST NOT be predicted or fabricated. Record it only from the separately authorized, implemented, frozen product candidate. The current E02 consumer fingerprint remains `7224d355e885f7bcedaf82b095e9b3c51f44657d` as historical input evidence.

## E03 boundary

E03 remains `DIRTY_BY_CONTRACT_DELTA`. Before E03 can become READY, a later separately authorized reconciliation must update its old `vip_fvs_review_bundle` consumer fingerprint to the actual verified E02 successor fingerprint, while preserving its hard E02 dependency and historical sealed-v1 compatibility requirements. This successor core does not adopt E03 or change its files.

## Milestone A boundary

This is contract preparation only. It does not implement product code, tests, schemas, Atlas/controller changes, registry or prompt-index changes, overlays, E02 READY/BUILD, or E03 reconciliation. `H3-E02-BOOTSTRAP-001` remains OPEN, and E02 remains `DIRTY_BY_CONTRACT_DELTA` until separately authorized Milestone B completes.
