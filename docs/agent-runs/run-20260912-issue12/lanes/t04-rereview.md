# T04 re-review — preflight/egress fix round

repository_root=/private/tmp/issue12-t04-rereview
worktree_path=/private/tmp/issue12-t04-rereview
branch=agent/run-20260912-issue12/t04-rereview
base_sha=3d2e6e625fe7f682f6f060a417a382f5585d2af0
head_sha=61b2819d07e0a23f9f1d7944d45e21757939df45
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue12/lanes/t04-rereview.md

## Scope and checks

Reviewed the fix range `3d2e6e6..61b2819` against the prior T04 review
blockers and the T04 plan/spec boundaries. No production files were modified.

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_preflight_egress.py -q` — **PASS**, 9 passed.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` — **PASS**, 67 passed.
- Real bwrap/child-process behavior remains **NOT_OBSERVED** on this host; no
  network/provider access was attempted.

## Prior blocker disposition

### 🔴 NOT ADDRESSED — config-bound runtime sandbox attestation

The fix adds `SandboxAttestation.from_mapping()`, `matches()`, and
`observe_sandbox()`, including executable/version/digest and argv/mount-policy
fields. However, no caller in the launcher or stage orchestration invokes
`observe_sandbox()`, compares its result to the canonical config, or records
the attestation in `run_manifest.json`. `preflight()` only performs the
comparison when an optional `sandbox_expected` argument is supplied by a
caller; it does not bind the attestation to `config/gate0/default.json` by
itself. The required launcher/config-bound equality and fail-closed runtime
path therefore remain unimplemented. The new unit-level mismatch assertion
does not establish that boundary.

### 🔴 NOT ADDRESSED — child DNS/proxy/provider/loopback sentinel at process boundary

`EgressGuard.child_network_sentinel()` now emits four typed, zero-byte,
payload-free DENY/BLOCKED receipts, and the focused test verifies their
attempt/policy references. This addresses the in-memory receipt seam only.
The launcher merely exports `GATE0_CHILD_NETWORK_SENTINEL=1`; it does not
invoke a sentinel, attempt injectable child routes, or publish/join those
receipts through the run boundary. There is no callback/injectable probe
surface either: destinations and attempts are hard-coded in the helper.
Consequently the prior process/child-boundary blocker is not addressed (real
runtime denial stays NOT_OBSERVED, as required).

### 🟡 PARTIALLY ADDRESSED / BLOCKER REMAINS — malformed and naive timestamps

`preflight()` now catches `ValueError`/`TypeError` from `require_allow()` and
returns exit 20 with a named `POLICY_DENIED` failure for a naive or malformed
`now`, and the added naive-clock test passes. But malformed `expires_at`
cannot reach `preflight()` because `PolicyDecision.__post_init__` raises
directly, and inconsistent timestamps are projected as `BLOCKED_POLICY` rather
than the plan's `BLOCKED_PREREQUISITE` class for missing/inconsistent control
inputs. No test covers malformed `expires_at` or the required preflight-level
projection. This blocker is therefore not fully closed.

## New breakage

No new test or source regression was found in the fix range. The focused and
Gate-0 suites pass as reported above.

## Verdict

**SPEC: FAIL — prior blockers remain open.** The fix improves object-level
attestation and egress tests but does not connect them to the launcher/config
and run-manifest boundary, does not execute an injectable child sentinel, and
does not fully normalize malformed temporal inputs at preflight.

STATUS: COMPLETE
RUN/LANE: run-20260912-issue12/t04-rereview
BRANCH: agent/run-20260912-issue12/t04-rereview
BASE_SHA: 3d2e6e625fe7f682f6f060a417a382f5585d2af0
HEAD_SHA: 61b2819d07e0a23f9f1d7944d45e21757939df45
MEMO: docs/agent-runs/run-20260912-issue12/lanes/t04-rereview.md
CHANGED_PATHS: docs/agent-runs/run-20260912-issue12/lanes/t04-rereview.md
VERDICT: SPEC FAIL; no new breakage; three prior blockers remain open
BLOCKERS: runtime config-bound attestation/manifest binding; process-boundary child sentinel; malformed timestamp preflight projection
DETAILS_PERSISTED: YES
