# T2 — Opt-in CLI discovery response

**State:** PUBLISHED CANDIDATE; synthetic hosted workflows passed; Architect review pending.  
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
- The two changed files and typed-refusal assertion were published on the controlled branch by `03e019ac3a222cc32f78e9299de3c8ebb3cedd0e`.
- At exact head `03e019ac3a222cc32f78e9299de3c8ebb3cedd0e`, all five synthetic workflows passed; canonical history was skipped. The status endpoint initially returned `Ref not found`, then the workflow-run endpoint returned the completed results.
- Independent review found that schema-v2 intentionally refuses absent trusted attestation and recommended testing the typed envelope; the assertion now preserves `GENERATION_ATTESTATION_REQUIRED`. No other actionable T2 issue was found. Architect review remains pending.
