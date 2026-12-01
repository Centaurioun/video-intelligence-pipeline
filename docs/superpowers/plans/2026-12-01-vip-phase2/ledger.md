# VIP Phase 2 execution ledger

**Canonical baseline:** 3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d  
**Controlled candidate branch:** codex/vip-phase2-continuous-implementation  
**Current disposition:** campaign ACTIVE; terminal stop not approved.

| Area | State | Evidence / next prerequisite |
|---|---|---|
| T0-A canonical identity | VERIFIED | Main exact base/tree were rechecked through GitHub. |
| T0-B local Git/worktree | BLOCKED | Missing config key GIT_CONFIG_KEY_0; no retry or override. Existing checkout status remains unknown and both checkouts remain untouched. |
| T0-C source snapshot | VERIFIED, PARTIAL | Isolated directory now contains exact pinned CLI, retrieval/source and test-support source selections plus the original query_modality baseline preserved separately. Not a worktree or complete dependency closure; manifest records blob IDs. |
| T0-D synthetic runtime | AVAILABLE, LIMITED | System Python 3.14.9 + unittest/py_compile; installed spike venv has pytest but partial snapshot test collection lacks package dependencies. |
| T0-E dependency eligibility | VERIFIED PER SLICE | T7a/T1/T6a add no external dependencies. Full local project environment remains unqualified. |
| T0-F EG2/index compatibility | DEFERRED | No model, protected index or private records accessed. |
| T0-G remote candidate | VERIFIED | Branch starts at exact base; PR #331 remains open/draft/unmerged. Current head to update after this ledger’s eventual publication. |
| T7a terminology | ARCHITECT_ACCEPTED_WITH_LIMITATIONS | Commit 95c78b12fd3ac7c50b3d43d6467fb5f6e5f6dec9; PR #331. Focused 5-test snapshot run and review passed. Architect accepted at VIP-P2-ADR-002. Exact current head e7a60cd2dc7269943a57deb49772d4b074e362a2 has successful M0-M8 synthetic regression, Python synthetic smoke, Gate-0 D1, Gate-2 receipt/report, and Gate-0 broad workflows. Canonical history workflow was skipped. Full local package integration remains unverified. |
| T1 shared discovery | ACCEPTED WITH LIMITATIONS; INTEGRATION ACTIVE | Shared boundary bounds query length (4,096 chars) and public result count, returns opaque context-scoped identity refs, rejects stale/unknown refs after scope changes, and sanitizes typed errors. Current local focused service suite: 15 passed; T3 handler suite: 6 passed; py_compile passed. Independent review closed a stale-scope empty-result race. Hosted CI at exact head ad7de7a passed five synthetic workflow groups; canonical history was skipped. CLI integration now consumes the service only through explicit opt-in `discovery-v1`; default legacy behavior remains. Full package integration still awaits exact-candidate hosted results. |
| T4 quality protocol | GAP ASSESSED, NO EXPERIMENT | B07/B13 supply reusable paired-query, frozen-denominator, metric-hierarchy and inconclusive patterns, but they do not define the Phase 2 comparison's metric/denominator; key gain thresholds remain provisional/Owner-pending and no absolute resource ceilings exist. Record: `05-task-t4-quality-protocol-gap-assessment.md`. No measurement, model or media operation. |
| T5/B1 EG2 | EVIDENCE-BOUNDED | Canonical identity/generation/attestation contracts are reusable and fail closed; spike captures timing/sampling but lacks trustworthy model/processor and per-record identity. Same embedding dimension is insufficient. No EG2 reuse/adaptation/recompute classification or new profile until trustworthy identity evidence exists. |
| T6a preview identity | LOCAL CONTRACT CANDIDATE, REVIEWED | Pure revision/configuration binding and ADMITTED/STALE/MISSING outcomes; 9 stdlib tests and py_compile pass; independent review closed opaque-ref path/URL validation finding. No cache store, resolver, rendering, UI, or package integration. |
| T2 CLI integration | PUBLISHED CANDIDATE, REVIEW PENDING | PR head `520076bfd7c8006f68c07be8ade8ee8a8fa24b3ce` adds opt-in `query-multi --response-version discovery-v1`; legacy remains the default. Local py_compile passes, but CLI import/test is blocked by missing full `gate3` dependency closure. Hosted status lookup returned 404/Ref not found; verify exact-head workflows before claiming integration. Review noted schema-v2 lacks a trusted digest source; the service's typed `GENERATION_ATTESTATION_REQUIRED` refusal is now explicitly asserted locally. See `06-task-t2-cli-discovery-response.md`. |
| T3 MCP handler | SDK-INDEPENDENT HANDLER; PROTOCOL UNQUALIFIED | Current local handler suite: 6 passed and py_compile passed. Candidate refs are context scoped; projection covers attribution refs and sanitized errors. Protocol server, startup, handshake and client interoperability remain unverified because the MCP SDK is unavailable locally and no dependency was installed. |
| T6b–T6e | NOT STARTED | Continue after relevant view-model/framework evidence; no UI stack selected. |
| T7b fusion | DEPENDENCY-GATED | Requires stable shared candidate/result contracts and human judgments for any quality comparison. |

No source/archive media, models, protected indexes, media-derived artifacts or private records were accessed. No dependency was installed. No commit/merge has been made on canonical main. Continue the campaign.
