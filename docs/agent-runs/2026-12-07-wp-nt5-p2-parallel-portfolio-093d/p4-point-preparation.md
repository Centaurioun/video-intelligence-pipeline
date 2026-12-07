# P4-POINT Image-Reference Surface Preparation

Date: 2026-12-07
Task/lane: `093D D1 P4-POINT`
Status: isolated preparation draft; dependent on accepted P2 implementation/interface
Prepared from: `395b795462649033731f7939b2505f514748bd92` (tree `642e4c45f207d78e154146b4cec7ac1c213fb0e3`)

## Purpose and boundary

This draft maps the accepted P2 `PersistentLocalSemanticIndexEngine.query_image_reference(...)` operation to the existing CLI, MCP, and Desktop Bridge surfaces. It is a proposal for follow-on implementation and tests, not an implementation or authorization to activate downstream behavior. Preserve the current image visual-evidence inspection operation: it inspects candidate-bound cached evidence and does not perform image-to-POINT retrieval.

The exact P2 candidate SHA and final public signature are a hard dependency. Before implementation, reconcile this mapping against the accepted P2 commit and its actual types, error/status vocabulary, serialization rules, and evidence receipt. Do not implement against the test-only checkpoint at this preparation base: it records `INTERFACE_RED` because `query_image_reference` is absent here.

## Proposed common surface contract

Add a distinct image query operation with the same logical name across adapters:

| Surface | Proposed name | Client-supplied fields |
| --- | --- | --- |
| CLI | `search-image-reference` | `--reference-id`, optional positive `--top-k` |
| MCP | `search_image_reference` | `reference_id`, optional positive integer `top_k` |
| Desktop Bridge | `search_image_reference` | `reference_id`, optional positive integer `top_k` |

The adapters construct the P2 `ActivatedReferenceQuery` from the opaque registered `reference_id`, require `IMAGE_REFERENCE`, and invoke the P2 engine once. All other arguments in the P2 engine contract are server-owned startup bindings: index root and `GenerationSpec`; `ServerReferenceRegistry`; `TrustedServerStartupContext`; checked runtime; expected generation-attestation digest; verified POINT metadata snapshot and its independent expected digest, scope, and manifest digest. None of these trust-bearing values is accepted from CLI request JSON, MCP arguments, or Bridge request arguments. The selected target is `POINT`; there is no client-selectable representation or fallback.

The image itself must already be admitted/registered under the existing P1 reference-admission and consent flow. These retrieval surfaces accept only the opaque registered identity; they do not accept arbitrary paths, raw image bytes, base64 payloads, URLs, caller-selected registry entries, or filesystem roots. If P2's final `ActivatedReferenceQuery` requires more than a reference identity, the server adapter resolves it solely from the verified registry/startup state and documents that mapping before implementation.

### Output mapping

Serialize the immutable P2 result and candidates without enriching or fusing scores:

- Result: status, `reference_id`, reference digest/revision/provenance, target representation `POINT`, target generation and semantic-space IDs, generation-attestation and metadata-snapshot digests, candidate list, and metadata-filter coverage only if the accepted P2 contract supports it.
- Candidate: rank, canonical exact-search `similarity_score` (surface key may be `dense_score` only if the accepted P2/adapters use that established vocabulary), row ID, `candidate_source_sha256`, source revision/occurrence IDs with their explicit verified/unverified states, selected stream and attribution state, source-native PTS, rational timebase, and provenance reference.
- Keep reference provenance distinct from candidate-source provenance. Never copy the reference digest/revision into candidate identity fields. Preserve unverified attribution as unverified; do not infer a source path or occurrence.
- Do not emit lexical scores, query-text scores, channel ranks, fusion scores, or calibrated probabilities. Where the existing session/evidence schema requires `rrf_score`, serialize `rrf_score: null` for this dense-only operation. Never fill it from a generic `score` field.
- If retrieval history is recorded for later candidate inspection, mark the modality/reference identity explicitly, retain rank and dense score under their own names, and set `rrf_score` to null. Do not represent an image reference as `original_query` text. Preserve existing history identity checks and avoid overwriting a different provenance record under the same point key without an explicit conflict policy.

Return bounded structured errors/unavailable states consistent with each adapter's existing conventions. A missing registered reference, invalid top-k, incompatible target, stale commitment, or P2 refusal must not be converted to an empty successful result. A genuinely empty verified generation may return no candidates only as specified by P2.

## Existing architecture and adapter mapping

### CLI

`src/vip_fvs/cli.py` currently adds `inspect-visual-evidence` with a server visual-RAG config and candidate JSON, then emits a bounded JSON object with image bytes when requested. Add image search as a separate command. Prefer a single opaque reference ID and bounded `top_k`, with trusted engine construction/configuration obtained by the same server-owned startup mechanism used by the product service; do not add a free-form index root, expected digest, runtime identity, or image path option. JSON stdout should serialize the P2 result deterministically; no image bytes are returned by retrieval.

### MCP

`src/vip_fvs/mcp_server.py` declares read-only MCP tools with closed schemas (`additionalProperties: false`) and delegates to handlers built from server context. Add a read-only `search_image_reference` schema with `reference_id` and optional positive `top_k` only. The handler closes over the same startup-verified P2 bindings and invokes the engine. Keep current `search_hybrid` and `inspect_visual_evidence` schemas and behavior intact. Do not allow the caller to opt into a different runtime, generation, registry, metadata snapshot, media source, or filesystem location.

### Desktop Bridge and session provenance

`src/vip_fvs/bridge.py` uses an explicit operation allowlist, per-operation allowed/required fields, and a shared server context. Add the operation to all three checks and dispatch to the same P2-backed handler as MCP; do not create a second search implementation. Preserve protocol version and existing framing. Follow its size/error conventions, but ensure `top_k` is strict `type(value) is int` and positive (a JSON boolean must not pass as an integer).

`src/vip_fvs/mcp_tools.py::_record_session_retrieval_hits` currently maps hybrid candidate `rrf_score`, falling back to `score` when absent, while its ordered-video path records `rrf_score: None` and a separate `dense_score`. Image POINT results need an explicit dense-only tracking path (or a deliberate typed extension of the helper) so the generic fallback cannot turn the exact dense similarity into an RRF score. MCP and Bridge should call the same tracker. `src/vip_fvs/visual_rag_evidence.py` emits trusted retrieval history when a candidate identity matches; verify that an image-origin record either meets its full identity binding contract and discloses `rrf_score: null`, or is reported as history unavailable. Do not weaken identity matching to make the display path succeed.

## Trust and disclosure tests

Tests should use synthetic registered image references and synthetic P2 fixtures only. Assert the adapter cannot override P2's server-owned trust bindings and never reads an arbitrary client path or URL. Keep raw reference material, registry internals, private filesystem paths, image bytes, and unrelated source inventory out of MCP/Bridge responses. Return only the minimum P2 result/provenance needed for useful retrieval; respect existing response-size bounds. Exercise read-only MCP annotations and ensure Bridge operation allowlisting exposes no arbitrary file or shell capability.

## Proposed test matrix

| Area | Suggested test | Required assertion |
| --- | --- | --- |
| CLI contract | `test_search_image_reference_cli_uses_opaque_reference_and_positive_top_k` | Command accepts only the registered reference ID and bounded top-k; bool/zero/negative top-k is rejected; no path, bytes, generation, runtime, digest, or registry override flags exist. |
| CLI result | `test_search_image_reference_cli_serializes_p2_result_without_fusion` | Deterministic structured output preserves separate reference/candidate provenance, PTS/timebase, attribution state, dense score, and `rrf_score: null`; no image bytes or invented text score. |
| MCP schema | `test_search_image_reference_mcp_schema_is_read_only_and_closed` | Tool is read-only; schema has only `reference_id` and optional positive `top_k`, rejects unknown fields, and does not expose server trust fields. |
| MCP binding | `test_search_image_reference_mcp_uses_startup_owned_p2_bindings` | Handler passes the exact server-bound generation, registry, startup context, runtime, attestation, snapshot, scope, and manifest commitments; unregistered IDs fail closed before media read/encoding. |
| Bridge contract | `test_search_image_reference_bridge_allowlist_and_arguments` | Operation is explicitly allowlisted, rejects unknown/missing fields and bool/nonpositive top-k, and uses the same P2 handler and structured result as MCP. |
| Dense-only provenance | `test_image_reference_session_history_keeps_rrf_score_null` | Dense similarity is stored only as dense/similarity score; session retrieval history and candidate inspection never substitute it for RRF. |
| Cross-surface parity | `test_image_reference_cli_mcp_bridge_result_parity` | Same synthetic P2 result maps consistently across all three surfaces, including error and empty-result states. |
| Failure/disclosure | `test_image_reference_surfaces_do_not_disclose_server_paths_or_reference_bytes` | Errors and successful responses omit private paths, raw image bytes, and registry contents; responses obey existing size limits. |
| Backward compatibility | `test_existing_text_hybrid_video_and_visual_inspection_contracts_unchanged` | Existing text/hybrid POINT, ordered-video search, and `inspect_visual_evidence` argument/output contracts remain valid. |
| P2 dependency | `test_surface_adapters_require_accepted_p2_engine_interface` | Adapter cannot silently fall back to text search, schema-v1, precomputed vectors, a later reopened generation, or an unauthenticated empty result when P2 is absent/refuses. |

Run these only after the accepted P2 signature and types are frozen. Use exact existing CLI/MCP/Bridge focused suites plus the frozen P1 reference-consumption regression; no model load, provider request, real media, archive operation, or Gate promotion is part of this surface task.

## P2 dependency and integration gate

P4 implementation is blocked on a single accepted P2 candidate that provides the frozen `query_image_reference` boundary, result records, trusted commitment verification, one-lock-snapshot ranking/attribution behavior, and focused synthetic acceptance evidence. At that handoff:

1. Record accepted P2 SHA/tree and compare its changed paths and public interface to the P2 plan at `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p2-image-point-retrieval-plan.md` and the Ruling 092A checkpoint evidence.
2. Confirm `tests/vip_fvs/unit/test_image_reference_retrieval.py` passes on that exact P2 candidate and that existing P1 acceptance remains unchanged.
3. Reconcile actual P2 status vocabulary, result serialization, strict top-k behavior, empty-generation semantics, and provenance naming with this mapping. If P2 changes any consumed field/contract, update this draft before adapter code or tests.
4. Keep P4 surface work in its separately authorized exclusive paths; do not cherry-pick, integrate, publish to the milestone branch, or activate P5 until the owning Lead explicitly dispositions the P2 dependency and grants the next write scope.

## Scope limits

This document changes no production behavior. It does not authorize P2 implementation, downstream P4 activation, P5 end-to-end work, visual evidence inspection redesign, image registration UX, arbitrary image upload/path access, model/provider/media operations, archive access, canonical-main integration, or publication. All source and Gate evidence remains governed by the existing contracts and the Lead's task grant.
