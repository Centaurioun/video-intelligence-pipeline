# Scoped recertification memo — recert-a

- Run/lane: `run-20260921-local-semantic-pilot-implementation/recert-a`
- Branch/base: `agent/run-20260921-local-semantic-pilot-implementation/recert-a` / `4ee0d93dc49c033bfe357ec10380d6667471cfc9`
- Scope: review-only recheck of cert-a findings: coordinator real-runtime wiring; CLI frozen identity and validated boundary; processor/revision revalidation.
- Effective executor: `gpt-5.6-luna`, reasoning `medium` (verified by lane assignment).

## Verification

- Focused read-only suite: `43 passed in 2.90s` covering coordinator, local-semantic, CLI acceptance/vertical slice, identity adversarial checks, local-model checks, and persistent-index CLI E2E.
- No model, media, provider, network, or egress execution was performed.
- Current implementation reviewed at `4ee0d93d` (including `db4f1939`, `c1874c28`, and `4ee0d93d`).

## Findings

### BLOCKING_FUNCTIONAL — persists

1. `run_vertical_slice()` now constructs and forwards a checked `local_semantic_runtime` to a configured service (`src/vip_fvs/coordinator.py:394-417`), and `FunctionalVerticalSliceServices` only exposes it in stage context (`src/vip_fvs/coordinator.py:37-60`). However, the built-in real path still has no runnable service: `run_vertical_slice()` raises `CoordinatorNotConfigured` when `_services` is unset for real mode (`src/vip_fvs/coordinator.py:404-408`), and `src/vip_fvs/cli.py` never configures a real service. The concrete `SyntheticVerticalSliceServices` remains explicitly synthetic and does not consume the checked runtime for retrieval (`src/vip_fvs/coordinator.py:77-104`). Therefore the cert-a finding that the real FVS retrieval path cannot complete through the coordinator remains load-bearing. The interface handoff is fixed, but service wiring is not complete.

### FIXED

2. The CLI no longer silently infers real identity or revision. Real mode requires explicit `--model-identity`, `--model-revision`, `--model-root`, `--weights-sha256`, and authorization before entering the coordinator (`src/vip_fvs/cli.py:43-55`); persistent-index index/query also reject missing identity/revision (`experiments/persistent_local_index/cli.py:137-149`, `162-189`). The digest-derived revision fallback is reachable only through the explicitly synthetic compatibility path.

3. The real CLI/FVS runtime factory now crosses `LocalModelSpec` + `open_local_model()` and builds the semantic space from explicit model identity/revision and processor/preprocessing digests (`src/vip_fvs/cli.py:59-76`). Persistent-index helper paths likewise use `_open_validated_session()` and `open_local_model()` (`experiments/persistent_local_index/cli.py:74-87`).

4. `open_local_model()` validates weights, processor assets, and on-disk revision immediately before and after the injected runtime open (`experiments/persistent_local_index/local_model.py:144-159`). The compatibility loader also performs post-open revalidation and exposes `revalidate_local_model()` (`local_model.py:215-277`). The focused local-model tests cover processor/revision mutation and passed.

## Verdict

**NEEDS_WORK / REJECTED for whole-branch certification** pending a concrete, bounded real-service implementation/wiring that consumes the checked runtime through coordinator retrieval. Findings 2–4 are remediated. No claim of real-media execution, provider behavior, or process-level egress denial is made.

