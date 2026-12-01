# T2 — Opt-in CLI discovery response

**State:** BOUNDED REMEDIATION APPLIED; exact-head hosted verification pending.  
**Canonical base:** `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d`.  
**Branch:** `codex/vip-phase2-continuous-implementation`.  
**Consumes:** T1 `DiscoveryExecutionContext`, `DiscoveryRequest` and `discover`.

## Contract

`query-multi` keeps its legacy response as the default. `--response-version discovery-v1` opts into a path-free explicit projection from the shared T1 service. It emits bounded candidates with transient opaque attribution references and typed status/availability/error fields. Raw file paths, hashes, generation IDs and space IDs are not projected.

Schema-v2 discovery remains fail-closed because the CLI has no trusted route to obtain the expected attestation digest. The service's `GENERATION_ATTESTATION_REQUIRED` result is returned as a typed CLI envelope; no caller-controlled attestation override is added. Candidate and attribution refs are ephemeral search references, not durable collection identities.

## Files

- `src/vip_fvs/cli.py`: additive response selector and opt-in shared-service adapter.
- `tests/vip_fvs/integration/test_multi_source_retrieval.py`: retains the legacy deterministic JSON assertion and checks the opt-in response omits source path and hash and preserves typed attestation refusal.

## Verification and limitations

- `python3 -m py_compile` passed for CLI, focused integration test, T1 discovery service and T3 handler in the partial source snapshot.
- T1 discovery service focused suite: 15 passed.
- The focused CLI integration test could not be imported locally: the partial snapshot lacks the full `gate3` and other CLI dependency closure. No CLI behavior is claimed locally verified.
- Root cause of the lost test coverage: the partial source snapshot copied `tests/vip_fvs/integration/test_multi_source_retrieval.py` from canonical baseline blob `42fc2b7a390b72349397464199660e2fd4647623`, not the accepted pre-T2 branch blob `cb8afb883295f6cdc8184d86dea1dd698f2e98be`. The canonical copy was 5,281 bytes shorter and omitted six previously integrated regressions. The CLI source blob was identical on canonical main and the prior branch (`a4d61f02d5d3acc6ceeb1fd75aa7e5a259acf13a`), so no stale-base change was found there.
- Restored the exact pre-T2 integration test file and reapplied T2 checks without replacing the restored tests. The discovery-v1 test now runs the real shared `discover()` boundary with a synthetic retriever, verifies the path-free response and verifies schema-v2 returns typed `GENERATION_ATTESTATION_REQUIRED` before retrieval.
- Local `py_compile` passed. The partial snapshot still cannot import the CLI integration test because its dependency closure lacks `persistent_local_index`; no local CLI execution is claimed. Six restored test names were verified present, and the file contains 16 test functions.
- Earlier head `03e019ac3a222cc32f78e9299de3c8ebb3cedd0e` had all five synthetic workflows pass, with canonical history skipped, but that head is not qualifying evidence because its integration file had lost the six regressions. Run and inspect workflows on the corrected immutable candidate SHA.
- The exact corrected candidate SHA and fresh workflow results remain pending. PR #331 remains draft/unmerged; canonical main is unchanged.
