# Lane R-offline-analysis — offline/network/cache fallback review

## Identity and preflight

```text
run_id=run-20260921-local-semantic-pilot-implementation
lane_id=R-offline-analysis
task=review network/cache fallback paths and specify adversarial tests
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/R-offline-analysis
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/R-offline-analysis
branch=agent/run-20260921-local-semantic-pilot-implementation/R-offline-analysis
base_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
head_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/R-offline-analysis.md
preflight_result=PASS
```

The branch, worktree, and starting SHA matched the assigned lane exactly. No
canonical source or test file was changed.

## Scope and evidence inspected

Read the Gate-0 reading order and contracts (`docs/INDEX.md`,
`docs/implementation-spec-v1.1.md`, `docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`), the run ledger, and:

- `src/gate0/launcher_attestation.py`, `src/gate0/stages/preflight.py`,
  `src/gate0/egress.py`, `src/gate0/policy.py`, `src/gate0/config.py`;
- `src/gate0/adapters/embedding.py`, `src/gate0/arms/semantic.py`,
  `src/gate0/repeat.py`, and `scripts/gate0-run.sh`;
- existing Gate-0 egress, embedding, repeatability, schema, and verifier tests;
- `config/gate0/default.json`, `requirements/gate0.lock`, and Gate-0 schemas.

## Findings

### F1 — Network boundary is structurally fail-closed, but runtime network denial is not proven (P1 test gap)

The launcher contract is narrow and correctly denies by construction:
`ARGV_TEMPLATE` includes `--unshare-net` and `--clearenv` (`src/gate0/launcher_attestation.py:13-25`),
the launcher validates the exact argument and mount templates before `execv`
(`launcher_attestation.py:115-168`), and `scripts/gate0-run.sh:11-17` refuses to
start when the required binaries are absent. Preflight also requires an
attestation with `clearenv`, `net_unshared`, and `child_network_sentinel` true
(`src/gate0/stages/preflight.py:149-168`). The four typed sentinel records are
DNS, HTTP proxy, provider, and loopback (`src/gate0/egress.py:114-123`), each
with zero transmitted bytes.

However, these sentinels are generated records through `EgressGuard`; they do
not attempt a real child DNS/socket/proxy/provider request. A direct library
call made by a future adapter would bypass `EgressGuard` unless it is actually
run inside the bwrap boundary. The current tests therefore prove template and
ledger behavior, not the OS-level guarantee.

### F2 — Environment-based network/model fallback is prevented by the launcher, but has no adversarial inheritance test (P1 test gap)

`--clearenv` and the explicit PATH/PYTHONNOUSERSITE/PYTHONPATH/sentinel
variables in the launcher template prevent inherited `HTTP_PROXY`,
`HTTPS_PROXY`, `ALL_PROXY`, cloud credentials, and model-cache selectors from
reaching the child. This is the right boundary. The current tests only assert
that the literal script contains `--clearenv` and lacks the word `fallback`
(`tests/gate0/integration/test_preflight_egress.py:149-159`). They do not launch
with poisoned environment variables or verify child observations.

### F3 — No production cache reader or cache fallback exists in the reviewed Gate-0 code (P1 contract/test gap)

`runtime.cache_policy` is fixed to `cleared_between_replays` in
`src/gate0/config.py:34-36`, and policy names include `CACHE_READ` and
`PROJECTION_READ` (`src/gate0/policy.py:10-12`). But the only embedding
implementation is `FakeEmbeddingAdapter`, which returns `MISSING_FAKE_VECTOR`
and never dispatches elsewhere (`src/gate0/adapters/embedding.py:18-34`); no
cache lookup/materializer is present under `src/gate0`. Thus there is currently
no executable cache path to revalidate, clear, or fall back from. This is safe
for the synthetic slice, but it is not evidence that a future local model/cache
adapter will remain offline. Any implementation of a cache reader must make its
policy use explicit and fail closed; a cache miss or corrupt cache must produce
a named failure, never provider/cloud fallback.

### F4 — Policy supports cache/projection purposes but callers need dedicated use tests (P2)

`require_allow` maps every non-discovery operation to
`processing_decision` (`src/gate0/policy.py:70-79`). This can work if callers
pass a CACHE_READ or PROJECTION_READ decision in that slot, but there is no
dedicated cache/projection caller or test demonstrating that expiry, revocation,
scope, artifact, retention, boundary, and egress-digest mismatches deny cache
access. A future cache path must not reuse a PROCESS decision accidentally.

## Exact adversarial tests required before accepting an offline/cache path

These should be added as tests (not implemented in this review lane):

1. **Real child network probe under the launch boundary (integration, P1).**
   Start the validated launcher with a tiny local probe command/fixture that
   attempts `socket.getaddrinfo`, TCP loopback, an HTTP proxy request, and a
   provider URL. Assert every attempt fails before transmission, the child
   exits with the named blocked status, and the persisted ledger has exactly
   DNS/HTTP_PROXY/PROVIDER/LOOPBACK `EGRESS_BLOCKED` events with
   `transmitted_bytes == 0`, `payload is None`, and the same attempt/policy
   IDs. Do not treat the synthetic `EgressGuard.child_network_sentinel()` call
   alone as this test.

2. **Environment poisoning / clearenv (integration, P1).** Set
   `HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY`, `HF_HOME`,
   `TRANSFORMERS_CACHE`, `TORCH_HOME`, `XDG_CACHE_HOME`, and representative
   cloud credential variables in the parent. Have the child dump only an
   allowlisted set of environment keys. Assert none of the poisoned keys are
   present and only the contract-declared variables survive; assert no model
   download/provider attempt is made. This must run through the actual launcher,
   not only `build_bwrap_argv()`.

3. **Launcher tampering matrix (unit/integration, P1).** Mutate each of
   `--unshare-net`, `--clearenv`, the `/usr` or input read-only mount, output
   writable mount, interpreter path, and an extra environment assignment in
   the constructed argv. Assert `validate_launch_policy` or
   `decode_attestation` rejects with `SANDBOX_ATTESTATION`, and no child is
   executed. Include an extra proxy mount and a writable cache mount.

4. **Missing runtime / model cache miss has no fallback (unit, P1).** Inject
   an embedding adapter that returns `FAILED/MISSING_LOCAL_MODEL` or raises a
   local cache-miss exception. Assert the stage emits a status-only failure,
   does not call any provider/network seam, and does not synthesize vectors.
   The existing `provider_calls == 0` test is a useful starting point but does
   not exercise a cache miss or exception.

5. **Cache policy revalidation matrix (unit, P1).** For a hypothetical cache
   artifact, call `require_allow` with `operation=purpose=CACHE_READ` and a
   dedicated cache decision. Test ALLOW, missing decision, wrong purpose
   (PROCESS), expired, revoked, wrong revision, wrong artifact type, wrong
   retention, remote provider boundary, and egress-manifest mismatch. Assert
   every denied case raises `PolicyDenied`; repeat for `PROJECTION_READ`.

6. **Stale/corrupt/local cache cannot alter a repeat (integration, P1).**
   Place a cache entry with a mismatched config/model/processor/weights digest,
   mutate it between two replay attempts, and remove it between attempts. Assert
   cache reads are denied or reported as named failures, no fallback arm/provider
   is invoked, and repeatability is `NOT_EQUAL`/blocked rather than silently
   accepting stale bytes. If `cleared_between_replays` remains the policy,
   assert the second replay sees no first-run cache files.

7. **Subprocess and import escape attempts (integration, P2).** From the child,
   attempt `subprocess` calls to curl/python network helpers and imports of
   optional provider SDKs that could auto-download. Assert network denial and
   no artifact/credential leakage. This guards against future adapters bypassing
   the typed egress seam.

8. **Secret/cache artifact scan (integration, P2).** Seed environment/config,
   locator, and fake cache values containing token-like strings. After a blocked
   attempt, scan run artifacts and logs; assert no credentials, query text,
   cache payload, or request payload is persisted, while the denial event keeps
   destination/protocol/attempted bytes and zero transmitted bytes.

## Commands and observed results

- `git status --short --branch && git rev-parse HEAD`: clean assigned branch at
  `9e421c36f6fca144dd839a87843182a83e74c6d6`.
- `rg` targeted search over `src/gate0`, `tests/gate0`, configs, and schemas:
  found the launcher/egress/policy seams above; no Gate-0 cache reader,
  provider adapter, or fallback implementation was found.
- `PYTHONPATH=src pytest -q tests/gate0/unit/test_arms.py
  tests/gate0/integration/test_preflight_egress.py
  tests/gate0/integration/test_cli_repeatability.py`: could not run because
  `pytest` is not installed (`python3 -m pytest` also reports `No module named
  pytest`). This is an environment limitation, not a test pass.

## Unresolved / NOT_OBSERVED

- `NOT_OBSERVED`: actual `/usr/bin/bwrap` child execution in this lane; the
  current environment lacks the project test runner and the lane is review-only.
- `NOT_OBSERVED`: any real local model weights, cache implementation, cache
  cleanup, or provider SDK behavior; Gate 0 explicitly forbids model downloads
  and provider requests.
- `NOT_OBSERVED`: OS-level proof that direct DNS/socket/subprocess attempts are
  blocked; existing synthetic sentinel records are not a substitute.

## Verdict

**REVIEW_PASS_WITH_TEST_GAPS** — the declared Gate-0 launcher and embedding
seams have no observed provider/cloud fallback, and the boundary is
fail-closed by construction. Acceptance of an actual offline/cache-capable
adapter requires the P1 OS-level network, poisoned-environment, cache-miss,
cache-policy, and stale-cache repeat tests above; no cache implementation is
present to certify today.

candidate_files_changed=NONE
```
