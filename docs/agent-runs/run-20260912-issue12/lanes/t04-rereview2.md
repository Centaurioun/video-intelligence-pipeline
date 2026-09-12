# T04 final fix re-review

run_id=run-20260912-issue12
lane_id=t04-rereview2
branch=agent/run-20260912-issue12/t04-rereview2
base_sha=61b2819
head_sha=b43f3366bc99c7577212bcc4e738182a914002b5
review_range=61b2819..b43f336
review_mode=SCOPED_FINAL_FIX_REVIEW
model=gpt-5.6-luna
reasoning_effort=medium
write_mode=REVIEW_ONLY

## Verification

- Preflight completed with the repository preflight script from the canonical
  checkout because this linked worktree does not contain the ignored `.agents`
  tree; result was `ok: true`, dirty state clean, and no merge conflicts.
- Focused command:
  `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_preflight_egress.py -q`
  → `12 passed`.
- Gate-0 regression:
  `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q`
  → `70 passed`.
- `git diff --check 61b2819..b43f336` → pass.

## Scoped review

### 🔴 Blocker — canonical sandbox config cannot satisfy attestation comparison

`preflight()` now compares every key in `SandboxAttestation.to_dict()` via
`SandboxAttestation.matches()` (the new `argv_digest` and
`mount_policy_digest` fields included). However, the canonical
`config/gate0/default.json` sandbox object still contains only the original
fields and does not contain either digest. Passing that real config through the
new `sandbox_config`/observer boundary therefore causes `matches()` to raise
`KeyError`, which the broad `except` converts to
`BLOCKED_PREREQUISITE/SANDBOX_ATTESTATION` and drops the observed attestation
from `PreflightResult`.

Reproduction on this head (injecting a valid observer while loading the actual
canonical config):

```text
PreflightResult(stage_status='BLOCKED_PREREQUISITE', exit_code=20,
failure_refs=('SANDBOX_ATTESTATION',), sandbox_attestation=None, ...)
```

This is new breakage in the reviewed range: the added comparison/evidence path
works only when the caller supplies a test-only mapping already extended with
both new fields, as the added test does. The canonical runtime configuration
cannot produce the intended attestation evidence. Either the config contract
must supply these expected fields, or comparison must derive/receive the
canonical argv and mount-policy expectations without requiring absent keys.

### Other scoped checks

- Attestation observer invocation and exact evidence carriage are covered by
  the injected-observer test and work for an extended mapping; no separate
  invocation defect was found.
- The injected child-network sentinel is invoked and publishes four joinable
  DNS, HTTP proxy, provider, and loopback receipts. Receipts are DENY/BLOCKED,
  payload-free, and zero transmitted bytes; no new defect found in this range.
- Malformed `expires_at` supplied as a mapping is normalized at the preflight
  boundary to `BLOCKED_POLICY`, exit 20, with `POLICY_DENIED`; malformed/naive
  clock failures on existing `PolicyDecision` objects also fail closed. No new
  defect found in this range.
- Real bwrap enforcement, child-process DNS/proxy behavior, provider access,
  host runtime/model feasibility, and archive execution remain
  `NOT_OBSERVED`; no network/provider access was attempted.

## Verdict

`NOT ADDRESSED`: one load-bearing blocker remains in the final fix range. The
focused and full synthetic tests are green, but they do not exercise the actual
canonical sandbox configuration path described above.

