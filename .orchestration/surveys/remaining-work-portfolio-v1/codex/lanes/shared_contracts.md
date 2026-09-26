# Shared Contracts Survey — Codex

- **PORTFOLIO_ID:** `remaining-work-portfolio-v1`
- **GOAL_ID:** `codex-remaining-work-survey-v1`
- **LANE_ID:** `shared_contracts`
- **Base / observed HEAD:** `72c71b7474968fa2dc88ecf9145489226a4cc986`
- **Branch:** `planning/remaining-work-survey-codex-v1`
- **Write mode:** one survey report only; no product edits.

## Question

Which current schemas, CLI/public interfaces, configs, dependency manifests, and shared code surfaces are likely to need coordination in future execution-portfolio Goals, and what dependency/parallelism constraints follow?

## Inspected refs/files

- `docs/INDEX.md` (repository reading order; current handoff vs historical evidence distinction).
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` (2026-09-24 execution-portfolio override; 2026-09-21 FVS overlay).
- `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` (bootstrap constraints and model/runtime status).
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` (lane ownership and shared-surface change rules).
- `docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md` (synthetic FVS boundaries and deferred local semantic pilot).
- `docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md` and `docs/agent-runs/run-20260921-real-source-fvs-mainline-integration-v1/accepted-path-manifest.json` (integrated FVS/Gate-3/persistent-index path provenance).
- `src/vip_fvs/cli.py`, `coordinator.py`, `review_bundle.py`, `real_source_service.py`, `real_plan.py`, `human_decision.py`, `local_semantic.py`, `pilot_authorization.py`, `real_receipt.py`, `real_preview_receipt.py`, `real_preview_verifier.py`, `real_preview_qc.py`, `retrieval_adapter.py`, `refinement_adapter.py`.
- `src/gate0/cli.py`, `contracts/types.py`, `contracts/validator.py`, `config.py`; `src/gate3/` public module inventory.
- `schemas/vip_fvs/*.json`, `schemas/gate0/*.json`; `config/gate0/default.json`; `requirements/gate0.lock`.
- Root manifest search: no root `pyproject.toml`, `uv.lock`, `poetry.lock`, `requirements*.txt`, setup config, or product `package.json` observed. Prototype/reference-pack manifests are outside the product package boundary.

## VERIFIED

- **Fact:** The active end-to-end local FVS crosses package boundaries: `vip_fvs` coordinates Gate-0 inventory and persistent local retrieval, Gate-3 measured temporal refinement/render/verifier/QC/receipt contracts, and human editorial/plan decisions. The FVS reconciliation records the chain and its synthetic/local scope. Paths are evidenced in `src/vip_fvs/coordinator.py`, `src/vip_fvs/cli.py`, and the 2026-09-21 FVS reconciliation.
- **Fact:** `vip-fvs` CLI subcommands (`run`, `prepare-real`, `resume-real`, `preview-real`) expose authorization, source/revision, model identity, stream-selection, tool-path, plan, and receipt paths as the user-facing command envelope. `src/vip_fvs/cli.py` implements parsing and dispatch. This parser is a shared interface if CLI and orchestration work are split.
- **Fact:** The current FVS schemas cover human decision, review bundle, real receipt, and real preview receipt (`schemas/vip_fvs/`). Their producers/consumers reside across `human_decision.py`, `review_bundle.py`, `real_receipt.py`, `real_preview_receipt.py`, and verifier/QC modules. Schema and producer/consumer changes should be co-owned or contract-first.
- **Fact:** Gate-0 retains a separate artifact family and command boundary: JSON schemas under `schemas/gate0/`, `config/gate0/default.json`, `requirements/gate0.lock`, and `src/gate0/cli.py`. Gate-0 config/lock is not a general product runtime manifest. The lock contains only `pytest==8.3.3` and labels runtime feasibility `NOT_OBSERVED`.
- **Fact:** There is no root product dependency/package manifest in the searched standard names. `experiments/persistent_local_index/` is a dependency surface inherited by accepted FVS code (per `accepted-path-manifest.json`) but does not have a repository-root environment lock identified by this survey.
- **Fact:** `schemas/gate0/config.json` and `config/gate0/default.json` are coupled configuration-contract surfaces; Gate-0 config parsing/validation lives in `src/gate0/config.py` and its CLI. Changes to schema/default/loader should be coordinated.
- **Fact:** Temporal/provenance authority is a cross-package contract: semantic candidates are distinct from measured source-native PTS/frame evidence; FVS reconciliation explicitly says a VFR local temporal slice can pass while Gate-3 M3 claimability remains `NOT_CLAIMABLE`. Human decision, plan, verifier, QC, and receipt lineage also bind to source/run/attempt identity and authorization.
- **Fact:** Repository lane protocol requires a worker that discovers an unowned interface to record `UNPLANNED_SHARED_SURFACE` and the contract delta; concurrent writers cannot own the same exact path.

## PENDING / NOT_OBSERVED

- **NOT_OBSERVED:** A unified product package/dependency manifest, complete install recipe, or clean-environment reproducibility contract for `vip_fvs + gate0 + gate3 + experiments/persistent_local_index`.
- **NOT_OBSERVED:** A single canonical schema registry/code-generation workflow or a machine-checked map proving each JSON schema is validated by every producer/consumer.
- **NOT_OBSERVED:** Current intended policy for eventually consolidating Gate-0 and FVS dependency locks; no consolidation is implied by the present files.
- **NOT_OBSERVED:** A current active implementation Goal/task packet selecting edits to these surfaces. The product integration reconciliations establish evidence but do not themselves activate future work.
- **NOT_OBSERVED:** Runtime availability or approval for model weights, providers, protected/archive media, or production rendering; these remain outside this survey and current authorized scope.

## Stale / superseded

- **Fact:** `README.md` still states that `src/` is intentionally empty and production implementation absent. This is superseded by accepted `src/gate0`, `src/gate3`, and `src/vip_fvs` code plus the 2026-09-21 reconciliation. Do not use it as current implementation inventory.
- **Fact:** Several old docs describe Gate-0 as the only approved implementation-planning state or prescribe fixed four-Gate worktrees. The current 2026-09-24 execution-portfolio overlay and `docs/INDEX.md` govern routine orchestration. Historical Gate docs remain evidence, not current active topology.
- **Fact:** The FVS functional reconciliation describes the synthetic/local slice and recommends a future Local Semantic Pilot; the later real-source FVS mainline reconciliation supersedes its next-step status by verifying bounded local REAL semantic retrieval and non-production preview. Neither reconciliation authorizes production export, protected archive operation, provider inference, or model acquisition.

## Remaining-work / shared-contract / dependency / parallelism implications

- **Inference:** A useful DAG split is by capability area, but schema/CLI/common temporal identity surfaces must be treated as shared nodes. Gate-0 internals and FVS CLI or receipts can be developed in parallel only when their owners avoid the same schemas/interfaces or first agree a contract delta.
- **Inference:** Likely shared-file hotspots are `src/vip_fvs/cli.py` (public CLI), `src/vip_fvs/coordinator.py` (pipeline composition), `schemas/vip_fvs/*.json` with their producer/consumer modules, `src/gate3/{pts,temporal,plan,receipt,verify,qc}.py`, and Gate-0 config/schema/CLI/lock surfaces. The code boundaries show these are integration seams; this is a scheduling risk assessment, not proof of active conflicts.
- **Recommendation:** Assign one canonical owner for cross-cutting schemas and CLI composition per Goal. Let independent capability workers own exclusive modules/tests (e.g. retrieval vs receipt internals) and require compact contract deltas before interface edits. Run an integration check over the FVS/Gate-0/Gate-3 imported closure after merging cross-boundary changes.
- **Recommendation:** If dependency/reproducibility work is made READY, define the supported local development/test environment and explicit dependency set from imports and test entrypoints first; do not infer that `requirements/gate0.lock` describes FVS/Gate-3 dependencies.
- **Fact:** Heavy local model/FFmpeg execution is serialized under resource policy, and Gate/process authorization bounds still apply; code-level parallelism does not authorize simultaneous heavy runtime work or protected-media/provider activity.

## Open Problem IDs

- None explicitly found in the inspected current handoff, reconciliations, package/schema surfaces, or relevant run ledger excerpts. This is a bounded negative search; it does not assert there are no portfolio-level Problem records elsewhere.

## Follow-up questions

1. Which remaining-work shards are intended to change shared CLI/schema/dependency surfaces, and who will be the single interface owner for each Goal?
2. Is dependency manifest consolidation in scope for the first portfolio, or should the Gate-0 lock remain isolated until a dedicated environment/reproducibility shard is accepted?
3. Which exact tests/import closure should be the required integration gate for changes spanning `vip_fvs`, Gate-0, Gate-3, and persistent local index?

## Status

- **STATUS:** COMPLETE (read-only survey)
- **BASE_SHA:** `72c71b7474968fa2dc88ecf9145489226a4cc986`
- **HEAD_SHA:** `72c71b7474968fa2dc88ecf9145489226a4cc986`
- **Changed paths:** `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/shared_contracts.md` only
- **OPEN_PROBLEM_IDS:** none found in bounded inspected scope
- **Blocker:** none
