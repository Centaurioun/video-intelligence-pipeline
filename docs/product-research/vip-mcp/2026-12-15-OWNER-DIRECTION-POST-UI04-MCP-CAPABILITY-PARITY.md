# VIP MCP — Owner direction for post-UI-04 capability parity and expansion

**Date:** 2026-12-15  
**Status:** OWNER_DIRECTION_RECORDED / DEFERRED_UNTIL_UI04_COMPLETION / DESIGN_AND_IMPLEMENTATION_NOT_ACTIVATED.

## 1. Owner decision

The Owner reviewed the UI-04 Figma work positively and explicitly requested that comprehensive AI-agent operation of VIP through MCP be recorded in a separate pull request. The long-term objective is for an authorized AI agent to be able to perform all meaningful VIP product operations through MCP, with an extensible interface that can support capabilities beyond the graphical application.

This is a separate future workstream, to be undertaken **after completion of the current visual UI/UX work**. It must not expand, delay or become a prerequisite for UI-04 design, implementation or completion. This note records the direction; it does not initiate brainstorming, architecture selection, executable planning or implementation of the future MCP workstream. Positive feedback on the Figma design is recorded as feedback, not inferred as formal D5 approval or operational authorization.

## 2. Meaning of capability parity

Parity means equivalent access to meaningful product capabilities and consistent underlying identity, validation, evidence, outcome and policy semantics, independent of whether the caller is the native application, an authorized AI agent, or another supported client. It does not mean exposing UI buttons or replicating graphical interactions such as window resizing through MCP. MCP can also support agent-oriented workflows that have no direct graphical counterpart.

The future design must aim for comprehensive, progressively extensible capability coverage without requiring the SwiftUI application to be running. Keep the MCP interface independent of the UI lifecycle and avoid coupling the native app to a particular external AI provider. Both use the same authoritative product core and contracts; neither creates a second competing retrieval/index/collection implementation. Actual independent operation depends on supported transport, local runtime availability, admitted data and authorization. Do not promise universal client compatibility.

## 3. Candidate capabilities for later investigation (not an approved backlog)

| Capability family | Desired future agent access, subject to design and authorization |
|---|---|
| Catalog and scope | Inspect declared libraries, source identities, metadata, availability, catalog/index/preview coverage and supported operations. |
| Discovery | Natural-language, hybrid, similarity and admitted reference-media retrieval; inspect exact candidates, raw ranks and provenance. |
| Media inspection | Inspect bounded admitted source and candidate-local visual evidence, ordered samples and context, with explicit local/external disclosure policy. |
| Collections | Where authorized, create and maintain attributable references, retrieve saved context, distinguish historical/current references and preserve POINT/VIDEO_WINDOW semantics. |
| Preparation and indexing | Request and monitor explicitly admitted preview preparation, indexing, recovery and other supported bounded operations; inspect eligibility and effects. |
| Operation lifecycle | Report capability availability, validate requests, expose meaningful progress/outcomes, cancellation and safe recovery according to actual operation ownership and authority. |
| Extensibility | Add future approved product capabilities and agent-specific workflows through versioned, discoverable contracts without requiring GUI automation or a provider-specific integration. |

These examples are Architect interpretations of the Owner's broad goal, not approved tool names, schemas, execution rights, new model requirements or a complete implementation backlog. Future brainstorming must enumerate actual completed product capabilities, their independently justified agent equivalents, constraints and omissions. A shared capability matrix should distinguish implemented, qualified, conditional, denied and deferred operations rather than count tools as evidence of parity.

## 4. Current verified context and relationship to UI-04

- [UI-04 draft PR #378](https://github.com/Centaurioun/video-intelligence-pipeline/pull/378), readback head `232bf44e4d5a364f9b3122d4946201212a9c042d`. [D5 design proposal](https://github.com/Centaurioun/video-intelligence-pipeline/blob/232bf44e4d5a364f9b3122d4946201212a9c042d/docs/product-research/vip-ui-04/2026-12-15-D5-FINAL-DESIGN-AND-NATIVE-TRANSITION.md) explicitly preserves the existing independent read-only MCP behavior and local native visual-presentation work; formal D5 approval remains pending in that record. Keep UI-04's existing MCP nonregression and truthful capability-status commitments; **no new MCP write, media delivery, operation or parity requirements are added to UI-04 by this note**.
- Frozen native product source `2318ab0978d3137244e4f340daa6498453a07a7e`, [mcp_server.py](https://github.com/Centaurioun/video-intelligence-pipeline/blob/2318ab0978d3137244e4f340daa6498453a07a7e/src/vip_fvs/mcp_server.py#L39-L87), [mcp_tools.py](https://github.com/Centaurioun/video-intelligence-pipeline/blob/2318ab0978d3137244e4f340daa6498453a07a7e/src/vip_fvs/mcp_tools.py). Preceding exact-source inspection identified 12 tool definitions: search, search_intelligence, similarity, candidate_detail, search_hybrid, search_video, search_video_v2, search_personal_local, search_personal_local_library, search_by_image, search_by_video, inspect_visual_evidence. Tool presence is not universal enablement or actual end-to-end qualification; active handlers depend on trusted startup, policy and admitted runtime/data. Present design is primarily read-only discovery, not comprehensive agent control.
- Existing operational evidence remains limited: [final G03/D03 closeout](https://github.com/Centaurioun/video-intelligence-pipeline/blob/3c914d2e760be46a855ce36c493197def2b53920/docs/agent-runs/2026-12-14-vip-prob-g03-aggregate-loader-contract-001/FINAL-G03-D03-CLOSEOUT.md). Synthetic MCP qualification and reported real MCP executions do not establish captured real end-to-end results for all tools. Do not revive the closed campaign or assume a new query allowance.
- Canonical main readback before publication: `8b726fdb38835b808deddf6a654b22575abb3889`. Product evidence branch remains `3c914d2e760be46a855ce36c493197def2b53920`; governance `041b2f891b93fb51246619dbaf7aa6503d83f06a`. This separate docs branch is based on main for a clean one-document PR, not a future product implementation base.

## 5. Authority boundaries

Comprehensive capability does not mean unrestricted filesystem, shell, credentials, provider access, hidden background work or automatic authority for mutating operations. Preserve explicit approved scope, source immutability, native PTS/timebase, attribution, assertion-level evidence classes, independent source/cache/index availability and client disclosure. Do not let semantic timestamps become exact edit boundaries. All future write/operation/disclosure capabilities need purpose-specific permissions and validation; the current read-only contract remains intact until separately approved. No archive operation, provider/cloud call, model download, protected media egress, destructive action, real editing/export, production/Gate promotion or canonical merge authorized by this direction.

## 6. Future activation and handoff

After UI-04 completion, reverify the accepted product and current MCP contracts, then use Superpowers brainstorming to define the independent MCP workstream and determine actual capability coverage, transport, shared-core boundaries, authorization, versioning and testing. After approval of that design, use writing-plans. Prefer concrete useful end-to-end agent workflows, not an artificial tool count or a second UI implementation. Do not make completion of the separate future workstream a condition of UI-04 acceptance.

This publication is solely a deferred Owner-direction record. No Figma edit, UI-04 branch change, code modification, local verification run, MCP execution, implementation plan or Codex activation. The new PR remains draft and unmerged; verify remote readback and exact changed-file scope. Local workspace verifier and Gitleaks not run in this connector-only note publication.

```yaml
workstream: VIP_MCP_CAPABILITY_PARITY_AND_EXPANSION
owner_direction: RECORDED
activation: DEFERRED_UNTIL_UI04_COMPLETION
ui04_scope_expansion: false
ui04_completion_dependency: false
existing_mcp_nonregression: PRESERVED
future_design: NOT_STARTED
implementation_authorized: false
new_operational_authority: false
codex_activation: false
main_merge: false
```
