# T04 final integrated review

- Run/lane: `run-20260912-issue12` / `t04-final-review`
- Branch: `agent/run-20260912-issue12/t04-final-review`
- Base reviewed: `76baba1f8a74bccb77dfad71c6095ea06e2e982d`
- Model/reasoning: `gpt-5.6-luna` / `medium` (verified effective)
- Write mode: review-only; this memo is the only lane write
- Scope: final integrated T00 sandbox alignment plus T04 preflight/egress boundary

## Verification

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_preflight_egress.py -q` -> **12 passed**.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` -> **72 passed**.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py --config --digests` -> exit 0; config digest `feed70df66c830fa25e6ca0022ef4b026ee7e44491650ecc011ee2a867311876`, lock digest matches, Python `3.11.9`, runtime feasibility `NOT_OBSERVED`.
- `git diff --check` -> clean.
- Launcher probe with `INPUT_ROOT=/tmp OUTPUT_ROOT=/tmp/gate0-review RUN_ID=review bash scripts/gate0-run.sh preflight` -> exit 20, `SANDBOX_ATTESTATION`; this host has neither `/usr/bin/bwrap` nor `/usr/bin/python3.11`. Real bwrap/process-boundary behavior remains **NOT_OBSERVED**.
- Repository preflight was attempted, but this linked worktree does not contain the ignored `.agents` tree (`.agents/.../preflight.py` absent); this is an environment/worktree limitation, not a source finding.

## Checks that pass

- T00's canonical sandbox object now has the exact launcher path `/usr/bin/bwrap`, interpreter `/usr/bin/python3.11`, read-only mounts `REPO_ROOT`, `INPUT_ROOT`, `/usr`, `/lib`, `/lib64`, `/etc/ld.so.cache`, and writable mount `OUTPUT_ROOT`; `test_canonical_sandbox_config_matches_literal_launcher_contract` passes.
- `scripts/gate0-run.sh` contains the required bwrap flags (`--die-with-parent`, `--unshare-net`, `--clearenv`), mount split, runtime path, and exact PATH setup. Missing runtime binaries fail closed with exit 20. No fallback or host-network exception is present.
- `SandboxAttestation.from_mapping`, exact field comparison, malformed policy coercion, naive-clock fail-closed handling, and four typed in-memory sentinel receipts are covered by passing tests. Denied receipts redact URL user/password credentials, carry `payload=None`, and have `transmitted_bytes=0`.
- Unsupported verifier flags (`--deny-network`, `--no-provider`, `--secrets`) are a **non-blocking T10-owned scope item** in this review; the current T01 bootstrap verifier correctly rejects them rather than silently claiming checks it does not implement.

## Findings

### 🔴 Blocker — launcher does not invoke or persist the config-bound sandbox attestation

`scripts/gate0-run.sh` checks executable presence and immediately `exec`s bwrap. It does not resolve/record bwrap version and digest, interpreter digest/version, argv digest, mount-policy digest, or child-boundary attestation in `run_manifest.json`, nor does it compare observed values against the validated canonical sandbox config before starting the stage. `observe_sandbox()` exists in `src/gate0/stages/preflight.py`, but only runs when a caller supplies `sandbox_config`; no launcher/stage orchestration caller wires the canonical config or manifest evidence. The plan requires a missing/mismatched attestation to emit one redacted control event and exit 20. Object-level injectable tests do not establish this runtime boundary.

**Recommendation:** wire the launcher/preflight boundary to load the canonical sandbox expectations, observe the literal invocation, perform exact equality validation (including argv/mount digests), and append the attestation/control event to the owning `run_manifest.json` before accepting the run. Keep unavailable runtime behavior fail-closed and `NOT_OBSERVED` on this host.

### 🔴 Blocker — child DNS/proxy/provider/loopback sentinel is not process-bound

`EgressGuard.child_network_sentinel()` emits four deterministic in-memory receipts only when an `EgressGuard` is explicitly injected into `preflight()`. The launcher merely sets `GATE0_CHILD_NETWORK_SENTINEL=1`; it does not start a child probe, route DNS and HTTP proxy/provider/loopback attempts through the boundary, or publish/join those receipts in the run manifest. Therefore the required child denial plus `transmitted_bytes=0` evidence is not connected to the actual bwrap child namespace. Real behavior is correctly left `NOT_OBSERVED`, but the implementation lacks the synthetic process-boundary seam required for T04 acceptance.

**Recommendation:** add an injectable child-probe/receipt publication seam invoked by the launcher/preflight path, with a synthetic oracle for all four routes and fail-closed exit 20 when the child-boundary attestation or zero-byte receipts are absent. Do not add a network fallback.

### 🟡 Suggestion — destination redaction does not cover query/fragment secrets

`_redact_destination()` removes URL user/password but preserves query and fragment text. A destination such as `https://example.invalid/?token=secret` would remain a secret-bearing receipt field. The current test covers only basic-auth credentials. Consider dropping query/fragment or applying a strict secret-safe destination policy before persistence.

## Verdict

- **SPEC: FAIL** — the exact T00 config/launcher literals, fail-closed/no-fallback behavior, policy normalization, and object-level receipt invariants pass, but the two runtime-boundary blockers above remain.
- **QUALITY: FAIL (blocking)** — the passing tests are deterministic and appropriately local-only, but do not prove launcher attestation/manifest binding or child-process sentinel execution.
- No dependency, network, provider, model, archive, or cloud access was used.

## Compact handoff

STATUS: COMPLETE
RUN/LANE: run-20260912-issue12/t04-final-review
BRANCH: agent/run-20260912-issue12/t04-final-review
BASE_SHA: 76baba1f8a74bccb77dfad71c6095ea06e2e982d
MEMO: docs/agent-runs/run-20260912-issue12/lanes/t04-final-review.md
CHANGED_PATHS: docs/agent-runs/run-20260912-issue12/lanes/t04-final-review.md
VERDICT: SPEC FAIL; QUALITY FAIL; two T04 runtime-boundary blockers remain
BLOCKERS: config-bound launcher attestation/run_manifest evidence; process-bound child network sentinel receipts
NONBLOCKING_SCOPE: unsupported --deny-network/--no-provider/--secrets verifier flags are T10-owned
DETAILS_PERSISTED: YES
