# WP-NT5 P4-VIDEO — Route Integration and Session Provenance Design

**Date:** 2026-12-08
**Run/lane:** `VIP07-P4-VIDEO-DESIGN-PREP-20261208`
**Status:** design proposal for P4-VIDEO adjudication; no implementation plan or implementation authority implied
**Baseline:** `43cb2a70ea7b94d53b62eacedd6836046b6668b7` (tree `e49f62c40f9cc53b47ba4c8b3029e3154854cc45`)
**Governing authority:** Architect Ruling 133, design preparation only

## 1. Purpose and boundary

P3 supplies the composed `VIDEO_REFERENCE → VIDEO_WINDOW` service, startup-owned authority, private deterministic scorer, and separate query/candidate provenance. WP-NT-3 supplies bounded candidate inspection plus session-bound retrieval provenance. P4-VIDEO should connect those existing contracts to the three product adapters (CLI, MCP, Bridge), preserving POINT search and the text-video route.

This proposal is only for route integration and provenance. It does not authorize P5, T4, source changes, runtime/model/provider/media activity, real-media qualification, or production use. Automated cutting, edit plans, rendering, export, and output-QC remain parked under the current product scope.

## 2. Baseline evidence and contract references

### Product and policy

- `AGENTS.md`, “2026-12-01 Owner product-scope override”: source-attributed natural-language discovery, quality-first reusable indexes, AI-first query expansion with local fallback, independent MCP, shared core and visual desktop UI; immutable sources and source-native PTS/timebase remain mandatory; separate read/write and disclosure authority.
- `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md`, §§1–8 and §§10–12: user/product outcomes, direct local fallback, independent MCP, trust and provider boundaries, immutable source and assertion-level evidence requirements.
- `PRODUCT.md`, “Product,” “Constraints,” “Success”: result-focused discovery, local fallback, shared core, independent MCP, visible limits and uncertainty; no generated Reel requirement.
- `docs/project/00_PROJECT_CHARTER.md`, “Current Owner-approved product direction,” “Trust and source integrity,” “Temporal evidence”: immutable source identity and source-native PTS/rational timebase.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`: its historical Gate/project sections do not expand this lane’s Ruling 133 grant.

### P3 and WP-NT-3

- Accepted P3 design, commit `238767f0479340d0fd559b539374897fbf3c9b28`, file `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p3-video-reference-consumption-design.md`, §§1–4, 8–14. It fixes the P3 architecture, D103-P3-01..10 obligations, route names, failure ordering, provenance, acceptance obligations, alternatives, and limitations.
- P3 plan, commit `32d52c4db39f6b359dcce704949ed05c76ea38ba`, file `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p3-video-reference-consumption-implementation-plan.md`; Ruling 109 addendum is present at `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p3-ruling-109-execution-addendum.md` §§C1–C5 and “Execution release.”
- Current integrated implementation: `src/vip_fvs/video_serving.py::search_by_video_reference` composes the startup-bound context, admitted snapshot, P1 reference consumption, private scoring, and public projection. `src/vip_fvs/video_retrieval.py::_score_video_window_snapshot` scores a captured snapshot and orders ties by ordinal and row id. The service’s public query provenance keeps query identity separate from candidate window identity and PTS.
- `docs/superpowers/specs/2026-12-06-vip-wp-nt3-grounded-visual-rag-design.md`, §§D04–D08 and “Six-Cycle Iterative Refinement Summary”: bounded, read-only `inspect_visual_evidence`; candidate identity resolution; explicit retrieval evidence and abstention; transport-specific image bytes; shared structured bundle.
- Current implementation: `src/vip_fvs/visual_rag_evidence.py::_retrieval_evidence_block` uses trusted session history matching full identity and reports unavailable provenance honestly; `inspect_visual_evidence` resolves candidates and applies bounded artifact inspection. `src/vip_fvs/mcp_tools.py::build_visual_evidence_tool` receives MCP session history. `src/vip_fvs/cli.py` exposes `inspect-visual-evidence`; `src/vip_fvs/bridge.py` exposes `inspect_visual_evidence` through a closed operation/field map.
- Evidence limits: `docs/agent-runs/2026-12-08-p3d-qualification-repair/RECEIPT.md` states which D103-P3 claims have only partial synthetic support and records real media/model/provider execution as absent. `docs/agent-runs/2026-12-08-p3-r131-integration-cert/RECEIPT.md` reports its named synthetic compatibility checks, not production qualification.

## 3. Design decision proposed

Keep P3 as the sole serving authority for the video-reference operation. Add adapter-level access to the already existing startup-owned `search_by_video_reference` operation only where Ruling 133 and the P3 public contract permit it. Route adapters must not reconstruct trust, decode reference media, accept vectors/paths/receipts, or score candidates themselves.

Treat search output as a candidate set. When an MCP client asks to inspect selected candidates, pass their stable P3 candidate identity and the originating retrieval facts into the existing WP-NT-3 session-history seam. `inspect_visual_evidence` remains a separate explicit operation. The session binds the retrieval query context to the exact returned candidates, target generation/revision/space/profile, and query/candidate receipts needed for trusted provenance. Inspection resolves only the selected candidate IDs against that session. If a transport/session cannot retain or match the context, it returns `NOT_OBSERVED` retrieval provenance; it must not infer that a candidate came from a prior search based on a score, timestamp, or caller-supplied claim.

The shared semantic result is transport-neutral. MCP may return `ImageContent`; Bridge may return bounded base64; CLI defaults to metadata-only with explicit opt-in for image bytes, following WP-NT-3. Structured candidate identity, temporal attribution, retrieval evidence and grounding constraints must agree across the adapters after removing transport-only image encoding.

## 4. Proposed interaction and provenance flow

```mermaid
sequenceDiagram
    participant U as User or AI client
    participant A as CLI / MCP / Bridge adapter
    participant S as P3 video-serving capability
    participant H as Adapter session history
    participant V as WP-NT-3 evidence resolver

    U->>A: search by opaque VIDEO_REFERENCE id
    A->>S: reference_id, top_k
    S-->>A: ranked VIDEO_WINDOW candidates + query/candidate provenance
    A->>H: bind request identity, target identity, candidate identities, provenance
    A-->>U: bounded ranked candidates
    U->>A: inspect selected candidate identities
    A->>H: resolve selection against originating session
    H-->>A: matched provenance or NOT_OBSERVED
    A->>V: selected identities + matched history + bounded budget
    V-->>A: shared evidence bundle + bounded image bytes
    A-->>U: evidence bundle in transport encoding
```

### Session record obligations

The session record is adapter-owned, ephemeral retrieval context, not an admission credential. It should bind:

1. Session and request identity, route and modality (`VIDEO_REFERENCE`); opaque reference ID only where the P3 privacy projection allows it.
2. Query provenance from P3: reference media digest, source revision, ordered reference frame digests/PTS, manifest digest, target generation/revision/video-space/profile, query preflight processor receipt identity/scope, `dense_score` semantics, and `rrf_score: null`.
3. Each returned candidate’s full identity: generation/revision/space/profile, vector row and expected ordinal, window fingerprint, source digest, occurrence bindings/source revision, stream index, integer half-open PTS interval and rational timebase, persisted candidate receipt, rank and dense score.
4. A bounded lifetime and count/byte policy to prevent unbounded session growth. Expiry or missing records produce `NOT_OBSERVED`, not fallback attribution.
5. A binding digest/opaque internal key adequate to detect stale or mismatched session entries; trust-secret commitments stay internal and out of public output.

Query-source PTS and target-candidate PTS remain distinct coordinate systems. `start_pts`/`end_pts_exclusive` belong to the candidate source and its own stream/timebase; query PTS and query receipts describe the reference source. Neither becomes an exact edit boundary or a continuity claim.

## 5. Route contract and POINT compatibility

| Surface | Proposed video-reference integration | Existing behavior preserved |
|---|---|---|
| CLI | Add/use the P3 `search-by-video` route through the shared service and configured trusted startup context; accept only opaque ID and bounded `top_k`. Add no implicit image bytes to search results. Inspection stays an explicit `inspect-visual-evidence` step. | `query-video` text route and `inspect-visual-evidence` remain unchanged in purpose and public contract. CLI inspection remains metadata-only by default. |
| MCP | Register/use the P3 `search_by_video` tool only when startup-owned capability configuration enables it. Record retrieval context in that MCP server session. Reuse `inspect_visual_evidence` for selected candidates. | `search_video` (text) and POINT tools such as `search_hybrid` keep their names, inputs, result order, and semantics. MCP image transport remains `ImageContent`. |
| Bridge | Add/use the P3 `search_by_video` operation through the same service, closed operation/field allowlist, and Bridge session history. Reuse `inspect_visual_evidence`. | Text `search_video`, POINT search, JSONL error framing, bounded image/base64 transport, and legacy preview operations remain compatible. |

POINT is not a candidate representation fallback for this route. `VIDEO_REFERENCE → VIDEO_WINDOW` remains representation matched. Existing POINT image/text/hybrid routes continue to use their current scorer and provenance contracts. A future request to search video references against POINT candidates, or fuse POINT and VIDEO_WINDOW ranks, needs a separate design decision with representation-matched scoring/evaluation obligations; it is not an adapter convenience.

For each successful request, the adapters expose the same service result and preserve the P3 null-text semantics (`original_query: null`), dedicated query provenance, and separate candidate identity. No transport may drop native timebase or occurrence identity. Text search compatibility is checked independently from reference routing; P3's text regression obligation remains binding.

## 6. Failure semantics and transport parity

- Disabled/unavailable capability: stable fail-closed refusal before reference I/O or encoding. Do not silently omit the route in one adapter while accepting it in another unless startup capability discovery intentionally advertises the difference.
- Invalid ID, modality, or top-K: same public error category across adapters, before media read, snapshot scoring, or query encoding.
- P3 trust, target, registry, admission, profile, runtime, or snapshot refusal: no partial candidates. Keep paths and trust-only commitments private; normalize the public error through each adapter’s existing allowlist.
- Session absent, expired, stale, wrong-session, or candidate not returned by this search: inspection may return a valid artifact bundle only if the resolver can independently resolve the candidate and clearly reports retrieval provenance as `NOT_OBSERVED`; otherwise refuse unknown candidate identity. Never attach unrelated session search provenance.
- Preview missing/stale/unavailable: retain candidate/source attribution and retrieval match where those are independently known; set visual availability/status to unavailable and visual inspection to `NOT_OBSERVED`. No on-demand raw-video decode is added.
- Budget exceeded or malformed transport payload: reject before disclosure. MCP image blocks, Bridge base64, and CLI base64 must obey the same shared total-byte and frame/candidate caps.
- Serialization/transport failure: no partial success bundle. Preserve existing adapter framing and stable public error behavior.

Parity acceptance should compare the normalized semantic envelope: status, query context, candidate order/identity, source attribution, retrieval evidence, artifact digests/PTS/timebase, grounding/abstention fields, and failure category. The adapter-only image representation is excluded from byte identity, but decoded bytes must match the same artifact digest. Session history parity is tested per session-bearing transport; CLI without durable session state must report the corresponding provenance limit honestly.

## 7. Alternatives considered

| Alternative | Disposition | Trade-off |
|---|---|---|
| A — Attach preview images and retrieval history to every search response | Reject. | One round trip, but defeats WP-NT-3's bounded two-tier response, expands routine search payloads, and discloses images without explicit selection. |
| B — Explicit search then selected inspection, session-bound provenance (recommended) | Recommend. | Adds one client step; reuses P3 and WP-NT-3 boundaries, supports bounded inspection and truthful stateless behavior, and keeps visual disclosure explicit. |
| C — Adapter-specific video-reference logic and ranking | Reject. | Risks trust-order drift, divergent failures, duplicate scoring and mismatched candidate provenance. |
| D — Convert VIDEO_REFERENCE to POINT or fuse representations in the adapter | Reject for this scope. | Violates the representation-matched P3 contract and lacks a separately evaluated common score scale. |
| E — Server-side agent loop searches and inspects automatically | Defer. | Couples serving to planner policy, model/API behavior and undisclosed disclosure decisions; conflicts with the established client-side AI-first division. |

## 8. Acceptance obligations for a later authorized plan

1. Each adapter calls the single startup-owned P3 service with only permitted inputs; no caller-supplied path, vector, runtime, trust receipt, or authority flag.
2. Startup capability/trust configuration is loaded once into a server-owned context and is consistent across all active routes. Disabled, malformed, or inconsistent startup authority fails closed before input media processing.
3. A successful search records session-bound provenance for every returned candidate with query/candidate identities and receipts kept distinct. A later selected inspection resolves only the originating result identity.
4. Missing or mismatched history produces explicit `NOT_OBSERVED` retrieval provenance; cross-session, stale-target, and forged-candidate references cannot inherit another search's MATCHED claim.
5. CLI, MCP, and Bridge return semantically equivalent search and evidence envelopes; transport-only image packaging follows established budgets and disclosure controls.
6. POINT and text-video compatibility tests prove their existing schemas, order, failure projection and behavior remain intact.
7. Native source PTS, stream and rational timebase survive all three surfaces; query and candidate coordinate domains remain separate. No semantic timestamp is upgraded to frame-accurate timing.
8. All claims use the five canonical assertion evidence classes; `NOT_OBSERVED` is an availability/provenance status, not an evidence class. Search match alone does not support visual/audio content claims.
9. Failure injection covers unavailable service, disabled capability, invalid request, each P3 trust refusal family, history loss/mismatch, missing previews, budget limit, and serialization failure; every refusal has no partial untrusted hits or unauthorized disclosure.
10. Synthetic/model-free adapter tests establish only route/provenance/contract behavior. They do not qualify real model inference, useful retrieval, human relevance, production serving, archive scale, or provider behavior.

## 9. Risks, open decisions, and reconsideration

### Risks to resolve during adjudication/plan

- Current MCP uses session history, Bridge appears session-oriented, and CLI may be stateless; exact lifecycle/expiry and memory bounds require concrete existing configuration review before implementation.
- The inspection API currently accepts caller-provided candidates plus session history. P4 must ensure route code cannot accidentally supply stale history or let caller provenance override the server's retained record.
- Existing P3 qualification receipts report partial support for some D103 obligations and synthetic-only evidence. This design must not imply all P3 acceptance is production-qualified.
- Bridge’s closed operation/field map and MCP conditional registration need consistent capability visibility, without revealing private roots or creating a route that bypasses startup trust.
- Retaining source and receipt digests in session state may increase sensitive-data exposure. Limit lifetime/scope and ensure public projection excludes trust commitments.

### Open decisions for Architect adjudication

1. Does P4-VIDEO only adapt the already integrated P3 service to CLI/MCP/Bridge, or is any further serving-core change intended? This proposal recommends adapters and session handoff only.
2. Which exact session-expiry and bounded-history policy should be shared by MCP and Bridge, and should CLI expose only stateless `NOT_OBSERVED` provenance or hold an explicitly scoped in-process search session for a chained command?
3. Is capability discovery a startup manifest/tool-registration fact, or should disabled capability be exposed as a stable callable refusal across all transports? Keep the choice consistent and do not disclose configuration internals.
4. Which parts of candidate receipt provenance are safe to retain in memory, and which should be represented by a server-only opaque binding to minimize duplication?
5. Does parity mean normalized semantic JSON equality, as proposed, plus matching artifact digests, or is a stronger canonical serialization required?

### Reconsideration conditions

Return to architecture review if the P3 service contract or accepted Ruling 133 requires input/output fields that conflict with WP-NT-3; if a supported adapter cannot retain session provenance safely; if inspection requires decoding source media or exceeding established budgets; if correct trust ordering cannot be maintained with current startup lifecycle; if parity forces a public contract change to POINT/text search; or if the requested scope expands to cross-representation retrieval, server-side planning, real model execution, source/media access, P5/T4, production use, or Gate promotion.

## 10. Six-Cycle refinement ledger

| Cycle | Challenge and refinement | Disposition |
|---|---|---|
| 1 — Source and authority inventory | Read governing product docs, accepted P3 design/addendum, integrated P3 serving/scorer, WP-NT-3 design/resolver and existing adapters. The accepted P3 spec/plan blobs were read from their exact commits because those files are not present in the current baseline tree. | Sources and evidence limits recorded above; do not imply current-tree document presence. |
| 2 — Boundary and alternatives | Tested whether route adapters should orchestrate admission, attach previews eagerly, or delegate to the P3 service. Only shared service delegation preserves startup-owned trust and route parity. | Recommend P3 service + explicit selected inspection; reject duplicate trust/scoring and eager image attachment. |
| 3 — Identity and representation | Separated reference-source PTS/receipt from target-window PTS/receipt; evaluated POINT fallback/fusion. | Keep `VIDEO_REFERENCE → VIDEO_WINDOW`; do not merge coordinate or score domains. |
| 4 — Session provenance | Challenged whether a score, client-supplied candidate, or stateless request could recover prior MATCHED provenance. None is sufficient without exact server-retained identity. | Bind candidates to the originating server session; absent/mismatch is `NOT_OBSERVED` or unknown-candidate refusal. |
| 5 — Failure and transport adversarial pass | Covered disabled startup, bad IDs/top-K, P3 trust failures, session loss/replay, unavailable preview, budget and serialization failures, and differences among `ImageContent`, base64 and text JSON. | Normalize semantic contract and errors; keep hard budgets and no-partial-result rule. |
| 6 — Scope and acceptance | Checked against Owner product direction, evidence classes, source immutability, PTS/timebase, P3 partial synthetic receipts, and Ruling 133 design-only limit. | Acceptance obligations are future-planning inputs only; no code, tests, P5, T4, runtime/provider/media activity or production claims. |

## 11. Decision requested

Adjudicate this P4-VIDEO route/session design proposal. If accepted, separately authorize an implementation plan and define any open lifecycle/privacy/parity decisions that must be closed before implementation. No implementation or P5/T4 work follows from this proposal alone.
