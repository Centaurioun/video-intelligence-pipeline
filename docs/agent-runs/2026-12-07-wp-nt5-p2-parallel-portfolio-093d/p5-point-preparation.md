# 093D P5-POINT Synthetic Qualification Preparation

**Status:** Isolated draft for lead review; preparation only.
**Base:** `395b795462649033731f7939b2505f514748bd92` (`642e4c45f207d78e154146b4cec7ac1c213fb0e3`).
**Authority boundary:** This document proposes test/fixture design. It does not authorize production behavior, interface activation, integration-branch publication, canonical-main work, model/provider/media operations, or Gate promotion.

## Purpose and scope

Prepare the next model-free synthetic qualification slice for the accepted image-reference-to-POINT path. It should demonstrate one persisted, attested POINT lookup through the reusable engine and the CLI, MCP and desktop Bridge surfaces, with deterministic results and consistent provenance. The qualification should exercise the existing P2 transaction contract, not reimplement it in each surface.

P5 should stay a bounded technical contract qualification. It can show that a trusted synthetic image reference reaches the accepted dense POINT query, returns the same ordered candidates and provenance through each surface, and remains inspectable by the existing visual-evidence path. It cannot establish image-query usefulness, retrieval quality, real-model compatibility, media compatibility, or production readiness.

## Repository evidence at this base

- `tests/vip_fvs/unit/test_image_reference_retrieval.py` is the accepted P2 test-only checkpoint. Its persisted fixture writes a schema-v2 SQLite/vector generation, a verifiable synthetic generation attestation, an independently committed single-revision POINT metadata snapshot, a registered PNG reference, and a deterministic 768-dimensional encoder double. The fixture explicitly invokes generation-attestation and snapshot verification.
- The P2 nodes assert exact float32 scores and tie ordering; pre-read refusal for missing/wrong/stale attestations; actual shared lock coverage through verification, P1 media read, encoding, ranking and attribution; lock release on success and failure; active-row and metadata-filter behavior; single-revision attribution and unknown-state preservation; strict top-k; valid empty versus corrupt generation; schema-v1 refusal; and preservation of existing text/similarity contracts.
- The candidate fixture records native POINT coordinates `PTS = 0, 30, 60`, timebase `1/30`, stream index `2`, and candidate digest separately from the query image digest and revision. This is suitable for exact interface-parity fixtures, but it is a tiny synthetic timeline, not a media decoder test.
- `tests/vip_fvs/integration/test_mcp_shared_parity.py` provides a pattern for comparing direct MCP product handlers with CLI JSON, including candidate order, identity, POINT PTS/timebase, stream, and evidence fields. It currently covers text hybrid and video search, not image-reference POINT search.
- `tests/vip_fvs/integration/test_bridge_discovery.py` exercises the persistent JSON-lines Bridge process and shared discovery. It demonstrates request/response envelopes and candidate references but does not cover image-reference search.
- `tests/vip_fvs/integration/test_siglip2_pts_candidate_contract.py` checks integer source PTS and rational timebase preservation, and distinguishes retrieval/inspection evidence from edit or cut authority. Its generated VFR path is a separate optional ffmpeg/ffprobe test; P5 should not depend on that optional tool for its deterministic core.
- The CLI has generic `--modality image-reference` argument parsing in `src/vip_fvs/cli.py` around lines 850–904, but this is not evidence of an image-to-POINT route. MCP product handlers are built in `src/vip_fvs/mcp_tools.py`; the JSON-lines operation dispatch is in `src/vip_fvs/bridge.py`. No complete image-reference-to-POINT route is present across these three surfaces at the assigned base.
- The accepted P2 plan requires a single lock-held transaction: independently trusted generation and metadata commitments verified before media read/encoding; P1 consumption exactly once; exact ranking against the verified persisted vector snapshot; attribution from the verified single-revision metadata snapshot; release of both shared locks on every exit. The test amendment is test-only and does not establish a production method in `PersistentLocalSemanticIndexEngine`.

## Proposed fixture design

Create a dedicated integration fixture builder for this qualification (proposed location: `tests/vip_fvs/fixtures/image_point_reference.py`) rather than importing private helpers from the P2 unit-test module. It may reuse the P2 builders through later extraction if the implementation owner approves that shared fixture boundary. Keep fixture construction deterministic and local.

The fixture should provide:

1. **Persisted POINT target:** a small schema-v2 generation on disk containing a fixed vector matrix and source metadata. Include several active rows with deliberate score ties, one inactive row, and a stable stream/PTS/timebase mapping. The query vector and expected similarities must be independently specified in the fixture, not derived from returned results.
2. **Independent trust inputs:** a valid synthetic generation attestation, the expected attestation digest supplied independently to the query, a POINT metadata snapshot with its own expected digest/scope/manifest digest, and a registry snapshot commitment. Do not let the route infer expected values from mutable snapshot or request fields.
3. **Image reference:** one fixed synthetic PNG byte string in a synthetic-only registered reference root; record its byte digest and decoded RGB digest separately. The deterministic image encoder double must assert singleton batch input and return a fixed normalized float32 vector. Assert that no model loader, network, provider, archive path, or non-fixture media access occurs.
4. **Three independent route adapters:** use the same authorized semantic request and trusted fixture commitments with a CLI call, the MCP product handler/server tool, and a Bridge JSON-lines request. Each invocation should be a fresh request over the same immutable fixture, with no cross-route mutable result reuse.
5. **Canonical result projection:** compare status, query modality, target representation, target generation and semantic-space IDs, attestation/snapshot commitments, reference ID/digest/revision/provenance, ordered candidate ranks/row IDs/scores, candidate source digest, verified attribution states, PTS/timebase/stream, and metadata-filter coverage. Exclude runtime-only fields such as request IDs and elapsed time from parity equality.

Use an exact expected vector oracle and stable row-ID tie-breaker. Serialize the canonical projection with sorted keys and compact separators; assert identical bytes and SHA-256 across routes. A deterministic digest of output is supplementary evidence: field-level assertions must identify useful mismatches instead of relying only on a digest.

## Qualification checks

### 1. Engine and trust-boundary reuse

- Call the accepted P2 engine method once per surface request; instrument the P1 consumer so the total is exactly one invocation per request.
- Assert image bytes are not read and the encoder is not called when generation attestation, metadata snapshot, scope, registry, or runtime commitments are missing, stale, or inconsistent.
- Assert every route preserves P2's shared-lock boundary and fail-closed behavior by relying on P2 acceptance tests for detailed lock instrumentation. Add only a thin route-level assertion that no candidate result is serialized after a failed engine call.
- Assert schema-v1 targets and unauthenticated precomputed query vectors are refused; do not create a fallback path in a route adapter.

### 2. Deterministic output and cross-surface parity

- Run CLI, MCP and Bridge against the exact same persisted fixture and compare the canonical projections byte-for-byte.
- Check candidate count, order, exact float32 score oracle, top-k boundary tie, inactive-row exclusion and declared filter coverage.
- Check reference identity and provenance are distinct from candidate source digest/revision/occurrence identity. The response must not invent query text, lexical/RRF scores, relevance probabilities, or timestamps derived from display formatting.
- Repeat each route in a fresh process/request context and require the same canonical result. Bridge request IDs and MCP envelopes may differ outside the canonical projection.

### 3. Provenance/session reconciliation

- Verify the returned reference digest equals the registered image bytes, and the candidate digest resolves to the persisted target source row.
- Verify generation attestation digest and metadata snapshot digest are the independently expected values; verify the metadata scope binds the effective generation, `POINT`, semantic space and canonical runtime identity.
- If a route records session retrieval provenance, reconcile it against the same result: query modality is `IMAGE_REFERENCE`, target representation is `POINT`, each candidate rank and dense score match, and `rrf_score` is absent/null for this pure-dense arm. The image reference's provenance must not be projected as candidate-source provenance.
- No synthetic fixture record is to be represented as a human judgment, real-source observation, or confirmatory evidence.

### 4. Native-PTS inspection compatibility

- Pass a returned candidate through the existing visual-evidence inspection adapter using only the candidate reference and trusted retrieval session established by the test fixture.
- Assert the inspection envelope carries the same integer `source_sample_pts`, positive rational timebase, stream attribution state, candidate source digest, and source revision/occurrence state as the search result. Keep reference-image identity out of candidate coordinates.
- Assert retrieval remains `MATCHED` only where the contract permits, and missing/ambiguous attribution stays unverified/`NOT_OBSERVED` as appropriate. Do not synthesize sub-second points from human-readable timestamps or convert POINT evidence into an interval, cut, or frame-accurate edit claim.
- Prefer a deterministic inspection fixture that stubs media rendering/decoder work. If a generated VFR-container test is separately retained, mark it optional and report its ffmpeg/ffprobe dependency distinctly; it is not required for the core parity check.

### 5. Negative route-level controls

At minimum, exercise one invalid image reference and one stale target commitment through each exposed surface. All surfaces must return a safe refusal with no candidates and no path-bearing response. The route must not leak registry paths or raw image bytes. Preserve the lower-level P2 checks for detailed stale-artifact and lock-failure cases rather than duplicating their large matrix at all three entrypoints.

## Suggested test organization (future execution proposal)

- `tests/vip_fvs/fixtures/image_point_reference.py`: shared deterministic persisted fixture builder and canonical output projection.
- `tests/vip_fvs/integration/test_image_point_reference_parity.py`: CLI/MCP handler and Bridge process parity, repeatability, session-provenance reconciliation and refusal parity.
- A focused visual-evidence integration case may live in the parity module if its fixture remains readable; otherwise add a small dedicated test module beside the current visual-evidence integration tests.

These are proposals only. This lane changes no test/source file beyond this preparation draft.

## Dependencies and sequencing

1. **P2 production implementation and acceptance:** the accepted P2 test-only checkpoint at base `395b7954` is the contract dependency, not an available production implementation. A separate authorized implementation must provide the single transaction method/result contract in `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p2-image-point-retrieval-plan.md` and pass its AC91 tests before route qualification can execute.
2. **P1 admitted reference consumption:** P2 depends on P1's accepted `prepare_and_consume_reference_query` behavior, including startup-bound registry/runtime commitments and bounded RGB image admission. P5 must consume that path transitively and must not bypass P1 with bytes or vectors supplied directly by CLI/MCP/Bridge callers.
3. **Shared route contract:** before wiring, the implementation task must define the server-owned configuration needed by the CLI, MCP handler and Bridge process: target generation and independent commitments, startup reference registry, runtime identity, metadata snapshot/scope, and candidate/session provenance store. Do not put filesystem paths, image bytes, expected trust digests, or trust decisions in caller-controlled request fields unless the enclosing local configuration binds and validates them.
4. **Interface adapters:** use the common engine operation once. CLI, MCP and Bridge should be thin adapters over the same service/result projection. The present CLI parser is not evidence that its image route is implemented; MCP/Bridge parity patterns cover other modalities only.
5. **Inspection dependency:** candidate references and retrieval-session provenance must be resolvable by the existing WP-NT-3 inspection path. P5 may qualify compatibility with a deterministic adapter fixture; actual media inspection/rendering remains separate evidence.
6. **Evaluation boundary:** P6 evaluation readiness remains its own dependency/track. Synthetic parity is not image retrieval relevance, cross-source generalization, human-gold evaluation, or authorization to run model inference.

## Minimal evidence inventory for a future qualification run

- Immutable execution identity: exact base/candidate SHA, clean changed-path inventory, test command/runtime version and environment identity.
- Fixture trust manifest: synthetic-only marker; generation/spec and artifact digests; verified generation attestation digest; metadata snapshot digest/scope/manifest digest; registry snapshot digest; reference-byte and decoded-RGB digests; fixed vector oracle.
- Deterministic route receipts: raw sanitized CLI JSON, MCP result projection, Bridge result projection, canonical projection bytes/digest, request/result status, and repeat-run equality.
- Contract assertions: candidate row/rank/score/source digest and attribution states; native PTS/timebase/stream preservation through inspection; reference/candidate provenance separation; filter coverage; refusal/no-output cases; no path or media-byte disclosure.
- Explicit evidence limitations: synthetic fixture only; model/provider/network/archive/media decoding unobserved; no human judgments; no quality/generalization result; no Gate or production qualification.

## Acceptance boundary and non-claims

A successful future run would establish only that, for the named synthetic fixture and accepted P2 engine contract, the three local interfaces produce equivalent deterministic image-reference-to-POINT results and preserve their provenance/PTS contracts through inspection. It would not establish that the image embedding is useful, that EG2 image queries generalize across sources, that scores are calibrated, that real media or protected archives were inspected, or that production interface activation is authorized.
