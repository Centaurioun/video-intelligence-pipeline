# Node Register Validation — R3

Subject: `docs/agent-runs/run-20260922-chatgpt-f-synthesis-v1/node-register.json` at `73a65c5f3390ea39d8e0ce069f81f04d6a5d3978`.

## Deterministic method

A deterministic JavaScript validator was run directly over the exact GitHub file content.

Checks:

1. `JSON.parse`;
2. unique node IDs;
3. dependency referential integrity;
4. Kahn topological elimination for dependency-cycle detection;
5. executor-class vocabulary;
6. status vocabulary;
7. COMPLETE-node semantics;
8. OWNER_REQUIRED-node semantics;
9. CODEX_MAC_LOCAL_REQUIRED local truth conditions;
10. semantic dependency completeness against governing authority.

## Mechanical result

- JSON parse: **PASS**
- node count: **56**
- duplicate IDs: **NONE**
- unresolved dependency IDs: **NONE**
- dependency cycles: **NONE**
- executor vocabulary: `CHATGPT_NATIVE`, `CHATGPT_PORTABLE_EXECUTABLE`, `CODEX_MAC_LOCAL_REQUIRED`, `OWNER_REQUIRED`
- unauthorized fifth executor class: **NONE**
- status vocabulary: `COMPLETE`, `READY`, `BLOCKED`, `PARKED`, `CANDIDATE_ONLY`
- READY node with a registered unmet dependency: **NONE**
- BLOCKED node whose registered dependencies are all COMPLETE: **NONE**
- COMPLETE nodes are synthesis-consumption/review nodes; no product/runtime observation is falsely COMPLETE
- inspected OWNER_REQUIRED nodes are owner/governance decisions rather than disguised engineering tasks

Therefore the syntactic/topological structure passes.

## Semantic dependency failures

### R3-B01 — missing explicit Gate-0 implementation-authorization dependency

`G0-P01` depends only on plan approval, although governing authority states that plan approval is not itself implementation authorization.

### R3-B02 — runtime App-Sandbox evidence embedded in a pre-policy node

`G0-M01` includes actual App Sandbox denial behavior but has no `G0-O02` dependency. Its prose caveat is not encoded as a machine edge.

### R3-B03 — Gate-1 provider arm lacks fail-closed comparison closure

`G1-P02` depends only on `G1-M01`. If a provider arm is in the frozen preregistration, no registered dependency forces provider-arm output or preregistered terminal failure before deterministic comparison verification.

### R3-B04 — Gate-2 admission repair is not closed before real measurement

`G2-M01` depends on assessment completion, not on a branch-closure artifact proving one of:

- no repair required;
- bounded repair implemented and verified;
- architecture widening approved/planned/implemented/verified.

An assessment that says "repair required" can therefore still satisfy the registered dependency.

## Result

`STRUCTURAL_JSON_GRAPH_CHECK=PASS`

`NODE_REGISTER_VALIDATION=FAIL`

Reason: a machine-consumable remaining-work graph must encode load-bearing authority and conditional closure as dependencies, not merely mention them in prose.
