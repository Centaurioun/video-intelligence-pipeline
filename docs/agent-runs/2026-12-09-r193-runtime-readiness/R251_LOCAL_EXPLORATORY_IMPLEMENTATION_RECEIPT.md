# R251 — Isolated Local Exploratory Implementation Receipt

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R251-ISOLATED-LOCAL-EXPLORATORY-EXECUTION`
**Disposition:** `IMPLEMENTATION_CANDIDATE / READY_FOR_ONE_RUN_STAGE2_AUTHORIZATION_PENDING_ARCHITECT_REVIEW`

## 1. Scope and result

This candidate implements the explicitly separate `LOCAL_EXPLORATORY` path selected by R250. It preserves the existing operational pilot route, qualified model loader, representation implementation, runtime, supervisor, and source-native timebase behavior. It does not create operational trust, an admitted or persistent index, production output, or Gate evidence.

The active execution branch is `codex/vip07-r193-runtime-readiness-20261209`. The accepted code baseline was `66fd84a582d4fe28c6eddca34e23042a7cefcab1` with tree `45a209174e0f03e9689c15080f864d0fb764d1cf`. The signed implementation candidate is commit `2c0a0d53bd46cee6c7523e97910e5943d5290b01`, tree `f503185ded45678145beb760dbe9b41aedca5520`. This receipt is a separate documentation-only descendant; the one-run binding must identify the exact final published receipt `HEAD` and its tree, which are independently recorded in the direct Architect handoff.

## 2. Implemented boundary

- `EG2CandidatePrecallBinding` recognizes a closed, versioned exploratory schema and domain-separated binding digest. The existing signature of `validate_trusted_precall_binding()` and the qualified loader are unchanged.
- `VerifiedLocalExploratoryGrant` can only be minted by the verifier. The closed grant payload binds the complete binding digest, explicit `LOCAL_EXPLORATORY` classification, `test_only=false`, Owner permission reference, exact Architect directive, source/workload/query, attempt, evidence namespace, command/configuration/runtime identity, all six ceilings, and a validity interval.
- The live expected grant SHA-256 must be supplied separately by the Architect's exact directive. A digest computed from an artifact supplied by the same caller is not independent authorization. This is a cooperative Owner-controlled-host boundary, not a signature scheme, PKI, or defense against a malicious administrator or same-user arbitrary code.
- The grant is single-use and checked at scope entry and at the frozen loader pre-call boundary. It is consumed before returning to the unchanged loader; later constructor failure does not refund it. Historical R223 bindings, `test_only` grants, and `LOCAL_EXPLORATORY` authority in `ACTUAL_PILOT` are rejected.
- The parent verifies binding and grant artifacts, exact argument-to-artifact paths, the immutable source commit and tree, repository root, clean checkout, offline child environment, and dedicated private evidence namespace before invoking `PilotAttemptRunner`. The child `PYTHONPATH` is fixed to the bound checkout's `src` and `experiments` directories.
- The child reuses the qualified EG2 loader and existing session accounting. It encodes exactly three ordered windows and one text query, ranks all three in memory with the shared normalized-vector scoring kernel, retains source revision/window fingerprint/stream/PTS/timebase/representation provenance, and writes a single result file with exclusive create semantics. Results are explicitly `LOCAL_EXPLORATORY`, non-admitted, non-production-qualified, `ground_truth=NOT_ESTABLISHED`, and semantic relevance `NOT_OBSERVED`.
- No persistent vectors or searchable index are created. A failed load, encoding, resource check, or attempt is terminal; the supervisor's reservation is one-shot and no automatic retry is added.

## 3. Frozen workload and host-specific ceilings

R250's exact private workload commitment is retained: source `R246-S07`, query `Bale barında egzersiz yapan dansçıyı bul.`, three ordered 1.5-second `VIDEO_WINDOW`s, eight retained frames per window, 24 frames total, stream 0, timebase `1/30000`, and workload SHA-256 `234473059b1cc3332572057ef9acfc1957b971b4b4cd2d314aecd265a6d77df4`. The private manifest and frame paths are intentionally not copied into this repository receipt.

Read-only host metadata observed for planning: Apple arm64; physical memory `25,769,803,776` bytes (24 GiB); runtime filesystem reported `87,788,100` KiB available; pinned safetensors artifact directory reported `1,490,060` KiB. These are metadata/size observations only. No model tensor was opened or loaded. R213's prior synthetic observation (3.43 seconds sampled wall time, 1,408,876,544-byte peak sampled RSS, 2,685,713,408-byte sampled MPS driver allocation, zero sampled temporary bytes) is historical comparison only, not an estimate or a ceiling for the S07 run.

Recommended positive ceilings for the one-run authorization are:

| Ceiling | Recommended value | Basis and enforcement limit |
|---|---:|---|
| `max_model_loads` | 1 | Frozen workload; cumulative session accounting. |
| `max_encoded_inputs` | 4 | Three video windows and one query; cumulative session accounting. |
| `max_wall_clock_seconds` | 180 | Bounded prospective cap, not a runtime prediction; independently enforced by `PilotAttemptRunner`. |
| `max_rss_bytes` | 8,589,934,592 (8 GiB) | Conservative host cap; process peak is sampled at operation boundaries. |
| `max_mps_driver_bytes` | 12,884,901,888 (12 GiB) | Conservative host cap; MPS allocation is sampled at operation boundaries and missing observations fail closed. |
| `max_temp_bytes` | 33,554,432 (32 MiB) | Bounds the dedicated exploratory temp root; does not cover arbitrary out-of-root or transient storage. |

The 8 GiB RSS and 12 GiB MPS values are separately sampled counters and must not be interpreted as disjoint memory pools. Memory/storage checks are sampled, not continuously enforced. The four recommended values are safety ceilings, not performance predictions or actual measurements. The independent Architect grant must freeze the exact six ceilings before any model execution.

## 4. Proposed command and configuration contract

Executable is the already-qualified runtime interpreter:

`/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python`

The exact ordered argument shape is:

```text
<pinned interpreter> -m vip_fvs.local_exploratory \
  --manifest <absolute R250 private workload-manifest path> \
  --binding <absolute one-run binding path> \
  --grant <absolute Architect-grant artifact path> \
  --preflight <absolute accepted model-free preflight path> \
  --receipt <absolute accepted R223 qualification receipt path> \
  --qualification-binding <absolute accepted R223 technical binding path>
```

The six absolute artifact paths are closed by the one-run directive and included in the exact command SHA-256 before grant issuance. The parent rejects any mismatch between command paths and supplied files; the child validates its full `sys.orig_argv` against the immutable binding. The command template is therefore fixed here, while private local path values remain in the restricted grant rather than this repository.

Other fixed configuration: candidate source commit/tree and complete clean tree; pinned local EG2 model revision/inventory/weights; accepted V2 interpreter/environment, processor/tokenizer and direct-modality representation identities; `device=mps`, configured `bfloat16`; offline Hugging Face/Transformers flags; `PYTHONDONTWRITEBYTECODE=1`; `PYTHONPATH=<candidate>/src:<candidate>/experiments`; no provider, download, or network access. The exploratory configuration digest is domain-separated and covers the complete closed binding except its own digest field.

Proposed restricted output namespace: `/Users/yusuf/VIP-Workspace/evidence/vip07_r251/attempt-001`, private mode `0700`, single-use attempt `r251-attempt-001`, no automatic deletion, retention through the exact date set in the one-run authorization. A different namespace, attempt ID, expiry, command, or ceiling requires a newly bound grant and digest.

## 5. Verification

Focused R251 identity, lifecycle, ranking, parent-supervisor and authorization regressions passed: `63 passed` across `test_eg2_candidate_identity.py`, `test_local_exploratory.py`, and `test_r251_local_exploratory.py` after the checkout-dirty regression was added.

The broader relevant regression selection passed: `127 passed, 2 deselected`, covering the identity, runtime, supervisor, video retrieval, exploratory and R248 lifecycle suites. Running all cases produced `127 passed, 2 failed`; both failures were the existing R248 subprocess tests whose explicit child `PYTHONPATH` omits the cached environment's pytest package and terminate with `ModuleNotFoundError: No module named 'pytest'`. These are environment/collection failures, not observed behavioral regressions. No R248 source path was modified and no R248 review campaign was repeated.

`git diff --check` passed. The R251-authorized code/test paths are the only current implementation paths changed. The protected loader, model, representation, operational trust, admission, persistence, and qualification files were byte-identical to the base. No actual model load, inference, S07 manifest/frame read, media inspection, operational trust activation, provider call, persistent index, admission, main integration, or Gate promotion occurred.

## 6. Decision boundary

This receipt prepares R251 for the targeted Architect candidate review and the next exact one-run authorization decision. It does not issue a grant, authorize execution, or satisfy an independent signature/status proof. The next executable operation remains held until the Architect supplies the final binding grant with exact artifact paths, exact six ceilings, the separately supplied expected grant digest, and one-run validity/retention values.

```text
R251_LOCAL_EXPLORATORY_IMPLEMENTATION = PRESENT
R251_FIXTURE_VERIFICATION = 127_PASS / 2_ENVIRONMENT_LIMITED
PROTECTED_IMPLEMENTATION_CHANGED = FALSE
ACTUAL_MODEL_LOAD_AUTHORIZED = FALSE
STAGE2_EXECUTION_AUTHORIZED = FALSE
OPERATIONAL_TRUST_ACTIVATION_AUTHORIZED = FALSE
PERSISTENT_INDEX_CREATION_AUTHORIZED = FALSE
ACTUAL_PILOT_ADMISSION_AUTHORIZED = FALSE
GATE_PROMOTION_AUTHORIZED = FALSE
NEXT_TARGET = READY_FOR_ONE_RUN_STAGE2_AUTHORIZATION
R193_GOAL_COMPLETE = FALSE
CONTINUE_EXECUTION = TRUE
END_TURN_AUTHORIZED = FALSE
```
