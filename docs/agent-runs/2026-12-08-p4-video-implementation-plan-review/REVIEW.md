# Independent P4 Video Implementation Plan Review

**Run/lane:** `VIP07-P4-VIDEO-PLAN-135-REVIEW`
**Candidate:** `0ca73a9255b1dade0153f2733c7e81b2ca9b4c45`
**Tree:** `f4174fffcafe194799867a82d6b7f13db34af61d`
**Parent:** `085de608cf22b58057d6a9eb38d8c273c2402f1f`
**Disposition:** `NOT READY`

## Verification

- Read-only checkout verification passed: detached `HEAD` is the requested candidate, its tree and parent match the task, and the worktree was clean before this memo was created.
- `git verify-commit HEAD` passed for the candidate signature.
- Candidate changes before this memo were exactly the new P4 implementation plan and D135 binding addendum.
- Engineering baseline `43cb2a70ea7b94d53b62eacedd6836046b6668b7` is an ancestor of the accepted design/candidate; the design blob at the accepted design commit resolves to `cb7ccba02b4c4383be3578c613b7bef056a6f809`.
- No separate Ruling 135 artifact was found in the checkout. The addendum correctly says so and identifies the task-provided D135-01 through D135-06 set as its binding input (`D135-BINDING-ADDENDUM.md:49-51`).

## Findings

### Blocker — MCP session ownership and identity are not implementable from the specified seam

The plan requires history scoped to an adapter transport session and explicitly forbids client-provided session IDs (`2026-12-08-p4-video-implementation.md:19-20,72`). But its MCP tool builder receives one `VideoReferenceSessionHistory` object and its described handler records results without any session identity (`:90-92`). The current MCP server already receives `_request_context` in both list/call handlers but ignores it, and constructs one shared history dictionary for all tool calls (`src/vip_fvs/mcp_server.py:232,237-255`). Neither the plan nor its tests define how a trusted MCP session key is obtained, when it is created/expired, or how calls from distinct MCP sessions are isolated.

This is load-bearing: without an adapter-owned session key derived from the MCP transport context, the new API cannot satisfy per-session isolation and can misattribute another client's retrieval provenance. Amend the interface and Task 3 to specify a supported server-side session identity source (or a safe explicit abstention if unavailable), propagation into `record_search`/`resolve`, and tests that prove isolation across two MCP sessions. Do not substitute a request ID or client argument for a session ID.

The same ownership question should be answered for Bridge. Its current implementation stores one `_session_history` on each `BridgeServer` instance (`src/vip_fvs/bridge.py:69-83`), while the plan calls for session-scoped history and proposes a shared history object (`2026-12-08-p4-video-implementation.md:19,72,90-91,102`). Define whether one Bridge instance is one isolated transport session and ensure reconnect/new-client behavior cannot inherit history; test that lifecycle.

### Blocker — planned video history does not define integration with the existing evidence resolver

The design says search results must bind stable candidate identity and originating retrieval facts into the existing WP-NT-3 session-history seam so `inspect_visual_evidence` can resolve selected candidates (`2026-12-08-vip-wp-nt5-p4-video-route-and-session-design.md:44,72-80`). The existing resolver expects a candidate-keyed mapping with fields such as generation, index revision, video space, profile fingerprint, window fingerprint, occurrence identity, original query, rank, and retrieval scores (`src/vip_fvs/visual_rag_evidence.py:300-325`).

The plan instead introduces a separate `VideoReferenceSessionHistory` API whose `record_search` accepts an untyped `result` mapping and whose `resolve` accepts candidate identity (`2026-12-08-p4-video-implementation.md:71-78`). It does not specify a projection/adapter into the existing `session_history` consumed by `build_visual_evidence_tool`, nor does Task 6 name the relevant MCP/Bridge history-builder changes or define exactly which fields are retained and how lookup outcomes map to the existing resolver's statuses. Task 3 only says to record returned candidate/query attribution (`:90-92`).

As written, implementation can pass the new history object to video search while the existing inspection route still reads the old dict and reports `NOT_OBSERVED`; alternatively, it may create a second provenance store with unclear reconciliation. Specify one canonical session store or a concrete bridge between the new bounded store and the existing inspection seam, enumerate its field projection from P3 output, and assign the owning files/tests. Include an end-to-end synthetic test that searches by video reference then inspects one returned candidate and observes the expected provenance, plus abstention for unknown/expired/cross-session identity.

## Other checks

- D135 addendum headings/order map one-to-one to decisions 01–06 and faithfully preserves the given constraints.
- The plan is test-first and generally granular, includes focused commands and expected outcomes, accurately identifies the existing P3 service signature, keeps implementation and qualification authority out of scope, and expressly forbids the stock `subagent-driven-development` loop (`:1-3,71-97,174-184`). Its dependency/ownership guidance is consistent with the repository throughput-first requirement.
- Route names and disabled capability behavior are correctly stated. CLI parser visibility and pre-I/O disabled dispatch are explicitly assigned tests; client-controlled session identity is prohibited; byte and count/lifetime limits and monotonic time are named.
- No tests were run: this was a read-only plan review, and the plan/candidate were not modified. The memo is the only added file.

## Limits

This is a technical plan review, not implementation approval, qualification, or owner/architect adjudication. No runtime behavior, adapter route, or test outcome was verified. The disposition is `NOT READY` until the two session-history blockers above are resolved and the revised plan is reviewed.
