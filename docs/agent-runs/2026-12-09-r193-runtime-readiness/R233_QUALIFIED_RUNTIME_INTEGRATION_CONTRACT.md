# R233 Qualified Runtime Integration Contract

## Decision and scope

R233 composes the accepted R223/R228 **technical identity** with the R231/R232 phase-specific **operational authority** in the existing model-free runtime boundary. These are independent proofs: a historical qualification receipt and its candidate binding establish which representation was qualified; current BUILD and RETRIEVAL authorities establish which synthetic workload is permitted. Neither proof substitutes for the other.

The Architect selected this composition in the binding R233 directive. It avoids adding another model loader, retrieval subsystem, registry, or qualification campaign. R233 performs read-only V2 identity reconstruction and deterministic, synthetic-only lifecycle verification. It performs zero actual model loads, inference, media access, provider calls, or downloads.

## Frozen identity and live preflight

The accepted representation is `direct-modality-v2`, pinned EmbeddingGemma 2 on immutable V2 runtime, dimension 768. POINT and VIDEO_WINDOW fingerprints are respectively `92e14dca9cf186049b29ba1964bcd01a5c754720ac550102c4b61aa7eedd2754` and `b2f9f5baa81332b4ced3e859b863496dae1740933e52448ed9f58a5f5832c51f`. The R223 raw and canonical receipt digests are preserved in `R233_LIVE_IDENTITY_PREFLIGHT.json`.

Live checks use the selected V2 interpreter and independently compare the native receipt and historical R223 binding, their evidence-manifest entries, the package set, lock, interpreter and environment identity, artifact inventory, weights, processor, tokenizer, effective modality configuration, both reconstructed profiles, and four qualification implementation source digests. The historical candidate commit/tree identify the qualification implementation; the current R233 application commit/tree identify the pilot integration. They are separate provenance fields. Protected qualification implementation files remain byte-identical.

The V2 runtime bootstrap is used as a model-free readiness check. Its processor preparation is not treated as model inference. The R233 identity preflight does not construct `SentenceTransformer` or load weights.

## Lifecycle composition

1. Independently verify the current BUILD authority and separately issue a sealed `VerifiedEG2TechnicalIdentity` from the accepted R223 receipt, historical binding, expected digests, and live identity observations.
2. Construct the existing deterministic nonqualifying runtime once, before index creation, binding it to the BUILD digest, technical identity digest, frozen query/configuration/workload, and that BUILD authority's shared `PilotRunBudget`.
3. In the supervised child, verify the parent-frozen authority envelope, its expected digest, technical identity digest, config, ordered workload, attempt ID and evidence namespace before startup or index construction. Independently revalidate the signed authority at each existing operation boundary using test-owned trust/status evidence.
4. Build and seal the isolated synthetic VIDEO_WINDOW index using the same verified representation identity and budget. After RETRIEVAL authority verification and authenticated readback, bind that completed snapshot to the already constructed session without reconstructing encoder wrappers or resetting accounting.
5. Before query reservation or encoding, verify authority freshness, exact runtime/snapshot/profile/technical identity compatibility, immutable snapshot commitment, and query scope. Preserve shared VIDEO_WINDOW ranking and source-native synthetic PTS/timebase coordinates.
6. Record only nonqualifying `MEASURED` / `MODEL_FREE_SYNTHETIC_FIXTURE` evidence. Same-run replay remains refused if the attempt ID changes or the launcher is reconstructed.

The model-free runtime's deterministic vectors are contract fixtures, not EG2 embeddings. No synthetic authority or test trust root is a production authorization.

## Actual loader feasibility disposition

The frozen `load_controlled_local_eg2_runtime` can only be called after its mandatory `EG2CandidatePrecallBinding` has passed the campaign-specific trust validator. That validator pins R223's retired `attempt-007`, `SYNTHETIC_ONLY` scope, historical candidate, V2 runtime and original output root; its loader then constructs `SentenceTransformer` and loads weights. Reusing that historical binding cannot authorize a new pilot run, and a separate operational release is not currently accepted by the loader API. R233 therefore keeps the loader byte-identical and does not invoke it. **Safe actual-pilot loader reuse is not feasible through the current interface.** The minimum future change is a separately adjudicated loader boundary that accepts both verified technical identity and current operational release without treating the R223 binding as permission; any change to hashed encoder implementation would require new fingerprint and qualification adjudication. This interface change is outside R233.

## Bounded implementation and verification sequence

1. Persist the model-free live identity record and loader feasibility finding.
2. Add focused failing tests for pre-build unified runtime construction, compatibility-before-encoding, exact supervised commitments, same-workload replay with changed attempt identity, and fresh signed-authority revalidation.
3. Implement only within the R233-authorized pilot runtime, authority, index, retrieval, execution and named test paths. Preserve existing persistence, qualification, model loader, candidate validator, encoder identity and admission code.
4. Run focused unit and R228/R231/R233 integration tests, then the affected pilot/video retrieval suite. Report model-free synthetic results distinctly from actual model and real-video evaluation.
5. Obtain fresh exact-candidate review; apply only bounded in-scope corrections. Verify path scope, protected file digests, signatures, workspace verifier and secret scan before a fast-forward-only execution-branch checkpoint.

## Acceptance record

R233 is ready for Architect review only when the live identity record matches all frozen values; one common runtime-construction boundary serves the receipt and phase lifecycle; BUILD starts before the first sealed index exists; RETRIEVAL carries the same technical identity and budget; compatibility checks precede reservation and encoding; the supervised child consumes the exact parent-frozen authority/workload/attempt/evidence commitments and independently revalidates active status; replay with changed attempt IDs is denied; the full 768-dimensional synthetic lifecycle succeeds as nonqualifying; existing ordinary/provisional behavior passes; frozen-loader feasibility is explicitly dispositioned; and a fresh exact-candidate review is recorded.
