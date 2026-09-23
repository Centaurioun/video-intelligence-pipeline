# Run ledger — developer-local real-source FVS prepare acceptance

## Scope and status

- Run: `run-20260921-real-source-fvs-acceptance`
- Phase: `PHASE_A_SAFE_PREFLIGHT`
- Status: `OWNER_AUTHORIZATION_REQUIRED`
- Terminal state permitted after authorization: `AWAITING_EDITORIAL_DECISION`
- Real-media access in this phase: `NO`
- Provider/cloud/network execution in this phase: `NO_OBSERVED`
- Model load/download in this phase: `NO`
- Preview/render/export/REAL plan/editorial decision: `NOT_AUTHORIZED`

## Frozen authority and synchronization evidence

- Expected execution branch: `integration/real-source-fvs-integration-v1`
- Verified execution ref: `63551cd23bf507338256f3af8f01435fa8757769`
- Verified product ref: `150cfa60e77aaca3ccd0c705275f9938d281fbde`
- Verified control packet ref: `62fb520fe46c5505ddb588e4c2edfff783f932ae`
- Verified canonical `main`: `aed09ca6404c20609d6d14bd11e46e8392254fb9`
- Local `main` and `origin/main`: equal at `aed09ca6404c20609d6d14bd11e46e8392254fb9`
- Execution ref and `origin/integration/real-source-fvs-integration-v1`: equal at `63551cd23bf507338256f3af8f01435fa8757769`
- Current checkout was preserved on planning branch `planning/real-source-fvs-integration-implementation-plan-v1`; its pre-existing dirty/untracked state was not cleaned, reset, stashed, or committed.

## Parallelism accounting

- Lanes created: `16`
- Peak active lanes: `16`
- Read-only audit lanes: `16`
- Product/code writer lanes: `0`
- Durable lane memo writers observed: `3` (`probe_tool_identity`, `owner_envelope`, `index_output_policy`); these are supporting evidence only and are not integrated product changes.
- Deferred/blocked lane: real-source execution, blocked by absent current owner authorization.
- Concurrency stopped at the completed no-media frontier; further lanes would duplicate already-covered authority, schema, CLI, provenance, network, receipt, test, and adversarial questions.
- Exact owner-facing request: `OWNER_AUTHORIZATION_REQUEST.md` (local commit `a738317`).

## Preflight conclusions

Positive evidence is limited to the bounded local/synthetic implementation and preserved V5 review records. The frozen base is not real-source acceptance evidence.

Material readiness gaps requiring explicit handling before or during any acceptance run:

1. The checked-in pilot JSON is a base pilot artifact, not a complete strict prepare authorization envelope. There is no dedicated closed `RealSourceAuthorization` record; canonical envelope identity/type/schema fields and shared digest construction are absent.
2. Authorization stage validation is inclusion-based rather than exact; extra stages are accepted.
3. `prepare-real` does not expose a distinct `run_id`; receipt construction currently reuses `attempt_id` for both identities.
4. Output/run paths are not fully attempt-namespaced, so collision and restart policy must be owner-bound.
5. Probe/tool identity and timing provenance have residual gaps; OS-level network isolation for the FVS path is `NOT_OBSERVED`.
6. Probe/refinement publication and final sealing have identified race/staleness risks that must remain explicit in the acceptance record.

## Owner hard gate

No source path may be opened, read, hashed, stat'ed for execution, probed, decoded, indexed, embedded, or refined until the owner supplies and explicitly approves one exact envelope containing:

- source path, expected SHA-256, byte-count/custody attestation, and opaque source revision ID;
- exact natural-language query and query digest;
- model root, identity, revision, weights SHA-256, semantic-space ID, runtime root, and index root/digest;
- output root, run directory, and collision/retention policy;
- selected stream index or explicit measured-stream binding policy;
- authorization ID, purpose, policy/scope digests, future expiry, `local_only=true`, `revoked=false`;
- exactly `decode`, `embed`, `index`, `probe`, `retrieve`, `refine` as allowed stages;
- explicit prohibition of provider/network access and model acquisition.

After approval, the only authorized product path is:

`authorized source -> hash/probe -> local retrieval -> MATCHED candidate -> measured source-native refinement -> rehash -> sealed ReviewBundle -> preparation receipt -> AWAITING_EDITORIAL_DECISION`

No human decision, REAL plan, preview, render, export, production action, or Gate promotion is included.

## Evidence classification

- Synthetic/injected test observations: `MEASURED` only within their fixture scope.
- Historical pilot values: repository orientation evidence, not current authorization.
- Current real-source execution: `NOT_OBSERVED`.
- Protected/archive execution, production/export, archive-wide quality, provider quality, and OS-level egress proof: `NOT_OBSERVED`.
