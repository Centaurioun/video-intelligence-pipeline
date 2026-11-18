# VIP Brave–ChatGPT Consultation Bridge — Implementation Plan

> **For agentic workers:** read [the proposed design](../specs/2026-11-17-vip-autonomous-controller-brave-chat-bridge.md). This document is a REVIEW CANDIDATE and grants no implementation, browser permissions, model/media access or service installation.

**Goal:** let the active Codex H0 consult one existing ChatGPT conversation in Brave without repeatedly involving the human Owner for routine technical decisions, while avoiding duplicate/wrong-target messages and preserving evidence in GitHub.

**Architecture:** capability-probe first-party Brave Browser tools in the supported ChatGPT desktop Codex environment; do not assume Codex CLI or the present Chat tool can type. Use strict request/response correlation, one active request, timeout/fallback and a compact Git event ledger. If a safe first-party write tool is unavailable, end the bridge pilot with an honest BLOCKED report rather than building an unofficial browser bypass.

**Tech stack:** current Codex desktop browser capabilities when available, Python standard-library schema validation for optional protocol-only tests, Git/PR state. No new browser packages, credential copies or CDP exposure by default.

**Spec:** `docs/superpowers/specs/2026-11-17-vip-autonomous-controller-brave-chat-bridge.md`

## Global constraints

- The human-supplied full conversation URL remains a **local runtime input**. Do not include it in public repository artifacts. Only send/receive from that exact conversation origin/path; do not navigate other personal tabs.
- No credential extraction, browser-profile duplication, bypass of site permission prompts, security confirmations or forced browser debugging ports.
- User permission to use Brave for this conversation does not grant administrative/Gate/real-media/production authority.
- The assistant's advice is not a substitute for Owner authorization.
- No unattended background service claim; bridge is live while an authorized Codex host session runs.
- Publish only sanitized protocol/capability evidence to GitHub.

## Review focus

1. Browser listed target tab but has no submit tool: report `READ_ONLY_NOT_OPERATIONAL`; never claim connection success.
2. Request submitted but response times out: `SUBMISSION_UNCERTAIN`; do not blindly resubmit or create duplicate decisions.
3. Same user interrupts the chat with a separate question: ignore non-correlating message, don't parse it as controller advice.
4. Response quotes the wrong request ID or stale base SHA: refuse and re-evaluate; never act on it.
5. Browser host asks for permission/sign-in or loses the target tab: require the platform/user flow; don't automate security approvals.

## Task 1: Actual Codex Browser capability preflight (READ-ONLY)

**Owned surfaces:** Codex host run, sanitized observation file `docs/agent-runs/<run-id>/brave-bridge-probe.md`. No source edits.

- [ ] Discover the host (Codex app, CLI or extension), exposed browser tool names and signatures, browser profile availability and actual target conversation tab; do not assume an older API.
- [ ] Determine `READ`, `SELECT_TAB`, `TYPE`, `SUBMIT`, `READ_REPLY` independently. Probe no message side effects.
- [ ] Verify the exact target URL only against the local runtime input; publish a stable SHA-256 of the target locator if needed, never the literal locator.
- [ ] Record `BRIDGE_CAPABILITY=READ_ONLY | TWO_WAY_ELIGIBLE | UNAVAILABLE`, supporting observations, and any required user-granted website access.
- [ ] Stop write-side pilot if `TYPE` or `SUBMIT` unavailable. Do not invent a CDP/Playwright bridge as an automatic fallback.

## Task 2: VIP-CONTROL/1 protocol validation

**Proposed files (freeze exact scope before code work):**
- Create `scripts/vip_controller/bridge_protocol.py` (pure envelope/response validation, NO browser-control code).
- Create `tests/vip_controller/test_bridge_protocol.py`.

**Proposed pure interfaces:**
- `validate_request(payload: dict) -> dict`: check version, known fields, nonempty IDs, monotonic sequence and safe bounded evidence refs.
- `match_response(payload: dict, *, request_id: str, controller_run_id: str, expected_base_sha: str) -> dict`: demand exact correlation and nonempty DECISION/RATIONALE/CONDITIONS/AUTHORITY_LIMIT.
- `redact_for_git(payload: dict) -> dict`: remove conversation locator, user browser session data, secrets and other personal browsing context.

- [ ] RED: malformed/duplicated/stale response, wrong request_id, unexpected owner-authority claim, oversized unsafe payload and leaked locator are rejected.
- [ ] GREEN: smallest schema validator with pure local tests and no UI access.
- [ ] Verify schema version and error codes remain unambiguous, deterministic and testable; preserve full request correlation in the sanitized ledger.
- [ ] Do not claim this validates a ChatGPT browser round trip.

## Task 3: One tagged Brave end-to-end round trip

**Prerequisite:** Task 1 observed safe first-party type/submit/read capabilities and any required user-granted browser access.

- [ ] Acquire the one-per-conversation consultation lease.
- [ ] Prepare a short harmless `VIP-CONTROL/1` consultation containing a random request ID and NO source or private data.
- [ ] Confirm target conversation identity immediately before submitting exactly once through verified browser UI tools.
- [ ] Read assistant output and correlate request_id, run_id, sequence and exact base SHA. Do not treat arbitrary surrounding prose or human messages as a control reply.
- [ ] Record actual submitted/read timestamp observations, duplicate behavior and outcome. If status uncertain, park instead of resending.
- [ ] Produce `BRIDGE_ROUND_TRIP_VERIFIED` only if the real UI interaction was observed. Otherwise `BRIDGE_NOT_OBSERVED` or a precise BLOCKED classification.

## Task 4: Recoverable consultation and fallback

**Owned surfaces:** a sanitized append-only Git ledger in an assigned controller branch, one writer per ledger. No browser screenshots or full chat dumps.

- [ ] Test two unrelated READY nodes: bridge failure must block only the decision-dependent node, not the independent work.
- [ ] Test interrupted submit/read with the same request ID; replay must not create a second browser submission without definitive non-submission evidence.
- [ ] Test stale response after Git branch/base advance; preserve original historical answer but require fresh exact-source review.
- [ ] Ensure ChatGPT advice cannot elevate missing Owner grants. Permanent GitHub requests cannot act as autonomous ChatGPT listeners.

## Task 5: Independent review and publication

- [ ] Have an independent read-only reviewer examine the exact protocol, security boundaries, allowed conversation target and correlation failure cases.
- [ ] Verify focused tests; confirm reported READ_ONLY/TWO_WAY status from observed tools, not prior model claims.
- [ ] Publish sanitized test output, limitations and exact branch/SHA to GitHub under a draft PR; no merge/main promotion.
- [ ] Return one of `BRIDGE_TWO_WAY_VERIFIED`, `BRIDGE_READ_ONLY_BLOCKED`, `BRIDGE_UNAVAILABLE`, `BRIDGE_BLOCKED_SECURITY_PERMISSION`.

**Non-goals:** chatgpt.com as an unofficial stable API; browser automation that scrapes authentication state; changing ChatGPT's account permissions; replacing the human Owner. Further browser automation beyond supported first-party capability requires a separately approved design after the pilot.
