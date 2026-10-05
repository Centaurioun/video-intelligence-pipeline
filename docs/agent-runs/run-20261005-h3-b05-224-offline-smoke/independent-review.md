# Independent Review — H3-B05 224 Offline Output Contract Smoke

**Review date:** 2026-10-05
**Reviewed run:** `run-20261005-h3-b05-224-offline-smoke`
**Review scope:** the five smoke JSON receipts, checked against the explicit user task, the B05 benchmark protocol, and the repository semantic-space/embedding procedures. The reviewer did not execute the model or modify the receipts.

## Assessment

**Accept as evidence of the narrowly authorized local CPU output-contract smoke pass.** The direct task authorization covers this exact artifact and smoke; the benchmark protocol’s default prohibition on model execution is superseded only for this bounded run. The receipts do not establish candidate admission, comparative benchmark results, model selection, or deployment.

## Findings

- The processor receipt records `padding=max_length`, the artifact’s 64-token tokenizer/model limit, a 224×224 RGB processor tensor, the actual tensor keys/shapes, and the deterministic synthetic input recipe.
- The embedding receipt distinguishes raw model outputs from the repository’s `persistent_local_index.embedding.l2_normalize` outputs. It records finite float32 outputs of dimension 768, raw norms, normalized norms within `1e-5`, and the canonical semantic-space ID matching the historical value.
- The runtime receipt records the exact local path/revision, verified weight digest, CPU runtime versions, offline controls, zero guarded socket attempts, and no downloads or protected-media use.
- The repeatability receipt reports three total executions of the same text/image input with two repeats; both repeated text and image outputs had zero maximum absolute difference, within the frozen `1e-6` tolerance.
- Resource values are identified as single-process observations and explicitly do not satisfy benchmark repetitions.

## Non-blocking caveat

Transformers emitted and the runtime receipt preserves warnings that its default BOS/EOS IDs (`49406`/`49407`) exceed the artifact tokenizer vocabulary (`32000`). This warning does not contradict the observed shapes, dtypes, finiteness, normalization, or repeatability. The smoke does not establish semantic quality or that those IDs had no effect; keep the warning visible for candidate admission review.

## Scope boundary

These receipts are not the closed artifact-admission package required by the benchmark protocol. They do not establish complete weight-file inventory, source/trust provenance, license/use clearance, chain of custody, or admission preflight. That is expected for this output-contract smoke. Downstream status must remain **eligible to continue toward benchmark admission only**.

**Code review:** `PASS_WITH_NONBLOCKING_CAVEAT`
**Smoke disposition:** `B05_224_OUTPUT_CONTRACT_SMOKE_PASS`
**Reviewer conclusion:** no blocking issue in the receipts for the bounded smoke claim; preserve the special-token warning and admission boundary.
