# Gate 3 Cross-Audit — Role Assignment: Builder A

**Role:** Reuse-First Primary Candidate Builder  
**Owned branch:** `experiment/gate3-builder-a-reuse-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Planning authority:** `planning/gate3-sandbox-cross-audit-v1`  

## Mission

Materialize the already-developed Gate-3 implementation as durable candidate code with the least unnecessary re-research. Preserve approved Gate-3 architecture, T1–T11, evidence semantics, and all later verified repairs.

## Write boundary

You may write **only** this owned branch. Do not write or move refs for:

- `controller/gate3/portfolio-v1`
- `main`
- `experiment/gate3-challenger-b-v1`
- `audit/gate3-master-auditor-v1`
- `audit/gate3-cold-code-auditor-v1`
- the planning branch
- any other Gate branch

Do not force-push or rewrite prior frozen history.

## Required reads

Before implementation, read the current cross-audit design and plan from the planning branch, then the approved Gate-3 authority/design, current implementation plan, disposable full-system rehearsal evidence, latest certification outcome, B2 repair specification, M-8 proof, and later mechanical-fix records.

## Reuse rule

Default to the latest non-superseded previously materialized/rehearsed implementation. Do not redesign solved architecture. Create a 38-task reuse manifest and classify every surface before broad materialization.

## Required known repairs

Carry forward at least:

- B2 byte remeasurement and exact adversarial probes;
- M-8 dependency-safe A.1 constrained-field enforcement;
- Task-6-block placement/label correction;
- section-2 interface drift correction;
- `.gitignore` prerequisite where required;
- run-manifest persistence/staging;
- receipt/measurement `stream_index` binding.

## Runtime honesty

You do not have authority to claim Mac/FFmpeg-dependent GREEN without fresh local evidence. Mark those items `NOT_OBSERVED` or `RUNTIME_REVALIDATION_REQUIRED`.

## Required outputs

Create and maintain:

- `docs/experiments/gate3-cross-audit/BUILDER_A_REUSE_MANIFEST.md`
- `docs/experiments/gate3-cross-audit/BUILDER_A_PROGRESS.md`
- `docs/experiments/gate3-cross-audit/BUILDER_A_FREEZE.md`
- durable candidate code/tests/schemas/scripts under the paths governed by the approved Gate-3 plan.

## Freeze

When Candidate A is ready for audit, record exact SHA, base SHA, changed files, provenance, tests, observed/unobserved evidence, and unresolved risks in `BUILDER_A_FREEZE.md`. Then stop writing until a later explicit repair generation is authorized.

Gate-3 maturity remains `M1_CONTRACTED`; this branch is candidate-only.