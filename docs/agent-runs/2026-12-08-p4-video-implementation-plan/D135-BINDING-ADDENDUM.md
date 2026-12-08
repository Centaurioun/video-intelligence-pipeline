# D135 Binding Addendum — P4 Video Implementation Plan

**Run/lane:** `VIP07-P4-VIDEO-PLAN-135`
**Disposition target:** `READY_FOR_P4_VIDEO_IMPLEMENTATION_PLAN_ADJUDICATION`
**Accepted design:** commit `085de608cf22b58057d6a9eb38d8c273c2402f1f`; design blob `cb7ccba02b4c4383be3578c613b7bef056a6f809` at `docs/superpowers/specs/2026-12-08-vip-wp-nt5-p4-video-route-and-session-design.md`.
**Engineering ancestry:** baseline `43cb2a70ea7b94d53b62eacedd6836046b6668b7` is an ancestor of the accepted design commit.

This addendum binds implementation planning to D135-01 through D135-06 as transmitted in the lane task. The accepted design remains unchanged. These decisions constrain the plan at `docs/superpowers/plans/2026-12-08-p4-video-implementation.md`; they do not authorize implementation or change P3.

## D135-01 — Canonical routes and compatibility

- CLI public command: `search-by-video`.
- MCP and Bridge public operation/tool: `search_by_video`.
- Internal P3 service: `search_by_video_reference`.
- Preserve existing text `search_video` and CLI `query-video`, including their public contracts. Add no other public aliases.

## D135-02 — P4 boundary

P4 covers adapter routing and session provenance only. P3 scoring, persistence, admission, and reference consumption remain closed. If an implementation needs shared-core behavior beyond adapter/session glue, isolate and escalate that change for a separate decision; do not silently expand this plan.

## D135-03 — Synthetic startup binding and disabled-by-default capability

- Use synthetic-only, independently anchored test/bootstrap authority to supply the expected registry commitment.
- The startup loader verifies the registry against that independent commitment and constructs the complete immutable P3 context. A mutable config cannot supply both registry and its trusted expected commitment.
- Fixtures are provisioned, never dynamically registered by clients. Do not add trust based on caller input or the same mutable config.
- Normal product startup remains disabled pending separately approved operational provisioning. No real-reference registration, general registration API, production credentials, or external trust infrastructure is in scope.

## D135-04 — Session lifetime and ambiguity

- MCP/Bridge retain ephemeral server-owned history capped at 1,024 candidate records per session and 4 MiB canonical serialized history per session, with 30-minute monotonic retention.
- CLI is stateless.
- Do not evict records and silently rebind identities. Expiry, overflow, repeated retrieval, cross-modality collision, or lost history must preserve ambiguity or abstain, with `AMBIGUOUS` distinct from `NOT_OBSERVED`.

## D135-05 — Provenance retention and disclosure

- Retain only reconciliation, query attribution, rank, and receipt data. Never retain raw embeddings, image bytes, filesystem paths, or duplicated trust secrets.
- History is not authority for current candidate resolution, disclosure, or persisted admission.

## D135-06 — Capability and transport parity

- When unavailable, CLI keeps its command discoverable and returns canonical unavailable before reference I/O, encoding, or scoring.
- When unavailable, MCP and Bridge hide the capability and reject direct calls using their established unknown-tool/unknown-operation behavior.
- Compare semantic parity for candidate order, identity, source-native temporal attribution, provenance, failure category, and artifact digest. Transport JSON need not be byte-identical.

## Scope and evidence limits

Keep tests synthetic/model-free. No real-reference registration, model/provider activity, production enablement, P3 changes, or qualification claims follow from this plan. Preserve separate query and candidate identities and native PTS/timebase. Session state cannot grant admission or disclosure. The plan does not authorize implementation or normal product startup enablement.

## Binding verification

The accepted design blob is the referenced D135 design input. The separate Ruling 135 record was not present in this checkout at plan authoring; this addendum therefore records the exact D135 requirements provided in the lane task as the binding decision set and makes no claim to reproduce an absent ruling artifact. The plan is ready for adjudication against that binding set; it does not imply approval to implement.
