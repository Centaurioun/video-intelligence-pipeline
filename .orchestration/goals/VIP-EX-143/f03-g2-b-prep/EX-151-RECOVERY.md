# VIP-EX-151 — B-001 disposition and B-002 recovery preregistration

## B-001 terminal disposition

`VIP-F03-G2-B-001` is **CONSUMED / FAILED_HARNESS**. Its one invocation returned exit code 1 after 0.867 s, at 22,792 bytes scratch, with zero retries. The cause is `VERIFIED_STATIC_HARNESS_PARENT_ENVIRONMENT_BINDING_ERROR`: eight expected fixture values were added to the child `StdioServerParameters.env`, but parent assertions then read them from `os.environ`, where they were absent. The exact failure was `KeyError: VIP_G2B_EXPECTED_SNAPSHOT_SHA256`, after the first tool response and before the second refusal call.

Preserved B-001 source and outputs are in `../f03-g2-b-001-evidence/`:

| Evidence | SHA-256 |
|---|---|
| Exact attempted harness | `66c99d7a0b774e7a58d6d3e8eb33ff752ea93f0c9eb6e02530ac131d59e6def0` |
| Attempt log | `8de79213dcf262a6befa178eaf1aa5a2235e00c3e2e927b95d575ae720e2387a` |
| Session retirement receipt | `30ece5b7c572b977fdeec225081fbcd4c831fe136b980c5066ac37b31d6d944e` |
| Supervisor record | `57868bcb5729de8cffc6673a100355f0de03da9d05519c85921cae5099c94545` |

One independent MCP server child started. The first synthetic aggregate query returned success, but complete source-attribution assertions did not finish. The second exhausted-budget query was not executed, so refusal is `NOT_OBSERVED`. The child `_serve()` returned normally; its session was already closed before fallback cleanup; executor calls were 1; ledger events were exactly `RESERVED`, `CONSTRUCTOR_CLAIMED`, `CONSTRUCTOR_COMPLETED`, `OUTCOME`; child PID 96425 retired. No product defect is established. This partial evidence does not qualify G2-B. B-001 is not replenished or relabeled.

## B-002 separately authorized allocation

The Principal Architect issued VIP-EX-151: one final prospective allocation `VIP-F03-G2-B-002`, justified by the verified deterministic harness defect. It is independent of the consumed B-001 allocation. There is no B-003 or incremental harness repair authorized under EX-143.

The sole harness change is to remove the eight `VIP_G2B_EXPECTED_*` child-environment entries and compare the response directly against the already available parent-local `fixture` and `member` values. All other EX-150 assertions and ceilings remain intact. Current corrected candidate: frozen product commit `684ae454e1c036730cb6dd863f03672edad2738c` / tree `31751929dc54881dfc1cf85172c0a389f2148114`; corrected governance harness SHA-256 is recorded in `VIP-PROB-F03-G2-B-002.json`.

### Required checks before B-002 execution

1. Preserve the exact B-001 harness, attempt log, retirement receipt and supervisor record above.
2. Publish B-001 terminal failure status and the new B-002 preregistration before launch.
3. Verify corrected harness has no obsolete expected-environment keys and that every attribution/commitment assertion references parent-local synthetic fixture values.
4. Perform the model-free synthetic-fixture parent-data-flow check without importing/starting the MCP server or starting any process.
5. Preserve every other EX-150 acceptance assertion and verify the corrected hash, frozen source identity, runtime compatibility and canonical scratch containment.
6. Use a new, previously unused owner-only scratch root `/private/tmp/vip-f03-g2-b-002`; do not reuse B-001 session or evidence state. Materialize and hash-check the corrected harness before the prospective launch.

After these predicates pass, B-002 is conditionally released without another routine approval exchange. Exact ceilings: one harness invocation, one MCP child start, one synthetic executor invocation, two tool calls, 120 seconds, 256 MiB aggregate scratch, zero retries. Product/test source changes, models/providers, archive/media activity, VM activity and Gate/canonical-main changes remain prohibited. If B-002 fails, preserve its evidence and stop; no additional incremental recovery is authorized.

### B-002 actual result — executor report, Architect review pending

The single B-002 launch returned exit code 0 after 1.046 s, at 18,389 bytes scratch, with zero retries. Harness assertions passed for sole tool discovery and schema, a successful synthetic aggregate query with exact fixture source/revision/occurrence identity and synthetic PTS/timebase, typed MATCHED response and commitments, `binding_eligible=false`, no scratch-path disclosure, then deterministic exhausted-budget refusal. The session ledger contained exactly one `RESERVED`, one `CONSTRUCTOR_CLAIMED`, one `CONSTRUCTOR_COMPLETED` and one `OUTCOME`; executor invocation count was 1. `_serve()` returned normally and the session was closed before fallback cleanup. Child PID 98220 was independently observed retired. The MCP child exit code is not exposed by the SDK transport and remains `NOT_OBSERVED`; the harness launcher exited 0.

Evidence is preserved in `../f03-g2-b-002-evidence/`. The result is recorded as `F03_G2_B_ACCEPTANCE_READY`, pending the Principal Architect's acceptance. This remains synthetic handler/stdio qualification only; model-backed CLI startup, semantic retrieval quality and real-source usefulness remain unestablished.

## Preserved scope and independent holds

`F03_G2_A` remains accepted, closed and frozen. Historical F03-A/B-success/B-denial records remain `NOT_OBSERVED/UNKNOWN`; EX-151 does not reopen that history. D03 remains blocked on `OA-VIP-D03-STORAGE-001`. G03 remains held on `OA-VIP-G03-CORPUS-001`. Engineering closure remains 22/22; portfolio closure remains 22/27; C03 physical allocation remains 14/14 closed.
