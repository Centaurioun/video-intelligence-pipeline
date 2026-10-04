# Stage-B Provider-Shaped Probe — Architecture & Evidence-Semantics Review

**Date:** 2026-09-13
**Run:** `run-20260913-gate0-stage-b-provider-probe-architecture-review`
**Controller:** Gate-0 root controller (`DEEPSEEK_HARNESS`), branch `controller/gate0/portfolio-v1`
**Review base (frozen):** `8afddd32702ccc2ac510e7c393872704651a5425`
**Durable Goal:** `goal-47a021df-4490-4ace-8a4d-f1af901ff020`
**Disposition:** `GOAL_BLOCKED_AUTHORIZATION` —
`STAGE_B_ARCHITECTURE_DESIGN_AWAITING_EXPLICIT_USER_APPROVAL`

This document is an architecture/evidence-semantics review. It implements nothing, changes no
contract, and authorizes nothing. It exists so that a human owner can make one bounded decision.

---

## A. Verified current state

| Item | Value | How verified |
|---|---|---|
| Live `origin/main` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | `git fetch --prune origin`; `git rev-parse origin/main` |
| Live Gate-0 controller head | `8afddd32702ccc2ac510e7c393872704651a5425` (`controller/gate0/portfolio-v1`) | `git rev-parse HEAD`; in sync with `origin/controller/gate0/portfolio-v1` |
| Accepted execution base | `865c55c30147eb5320a80b70344f6201f98332f8` | ancestor of controller HEAD; **not** an ancestor of `origin/main` |
| Stage-B preserved closeout | `95ab12cd3d969a4b192ff6787f870dfe4b260eb8` | ancestor of the execution base |
| Maturity | `M3_SYNTHETIC_READY` | `docs/gates/gate0/COORDINATOR_STATE.md` |
| Stage-B disposition | `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`; `CERTIFIED_CANDIDATE_SHA = NOT_CREATED` | `origin/main:docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md` §4 |
| Terminal evidence state | `STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED` | diagnostic report; `COORDINATOR_STATE.md` |

**Authority-topology observation (not a blocker):** the Gate-0 controller branch and `origin/main`
have diverged (merge-base `805e1e5`; 68 commits on `origin/main` not on the controller branch). The
canonical DeepSeek-Harness portfolio documents exist only on `origin/main`, and
`docs/gates/gate0/COORDINATOR_STATE.md` explicitly points to them there. Every authority read for
this review was therefore pinned to an explicit SHA. `docs/architecture/CANONICAL_CONTRACTS.md` is
byte-identical at both (`c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`), matching the binding recorded in
`COORDINATOR_STATE.md:22`.

## B. Exact security property (normative)

The Gate-0 execution boundary — the signed App-Sandboxed runner together with every inherited child
(Python/PyTorch/Transformers, FFmpeg/ffprobe) — is incapable of performing any network operation: no
remote TCP, no loopback/same-machine TCP, no DNS/UDP, no proxy-shaped and no provider-shaped route,
under no incoming/outgoing network entitlement, with no successful or silent fallback. The property
must hold as a fact of the world enforced by the operating system, not as an assertion by application
code: it must hold when the governed workload actually attempts a connection; the denial must be an
OS-enforced event observed at the App-Sandbox boundary; and zero application payload bytes may be
transmitted.

Authority: `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md:105-122, :266-267`
(blob `928bbe0895d78e7f9b64f7bd8c1e764be71c279`); `docs/architecture/CANONICAL_CONTRACTS.md:130, :144`;
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:138`.

## C. Verified facts vs assumptions

**Verified facts (each independently re-checked by the controller):**

1. The governing Stage-B requirement is stated at **route-class granularity plus evidence kind** —
   "active denial behavior for remote TCP, loopback/same-machine TCP, DNS/UDP, proxy/provider-shaped
   attempts, with observed OS-boundary evidence" (design spec `:116`). It fixes no hostname, no
   syscall stage, and no Python exception class.
2. The approved Stage-B plan (`docs/superpowers/plans/2026-09-13-macos-stage-b-evidence-closure.md`,
   blob `1acd19ea7596f2ea78f46fbbf4dd279bd376133f`, `origin/planning/macos-stage-b-evidence-closure-20260913@869e1e84`)
   makes five **named** rows mandatory for PASS (`:337`, `:563`) and fixes **no destination**
   (grep for `1.1.1.1`, `443`, `hostname`, `api.openai`: zero matches).
3. The literal target `api.openai.com:443` appears **only** in the implementation and its
   schema/verifier/tests/run documents (`macos_stage_b_network.py:113`; `_DENIAL_KEYS`;
   `stage-b-app-sandbox-receipt.schema.json`; `verify-stage-b-sandbox.py`), never in
   `CANONICAL_CONTRACTS.md`, `GATE_0_EXPERIMENT_CONTRACT.md`, `implementation-spec-v1.1(.1)`, the
   native-macOS design spec, or the Stage-B plan. It entered via implementation commit `1047a1e`
   ("add Stage-B active network denial sentinels").
4. The receipt/verifier predicate surface checks only the probe **name**, `boundary`, `outcome`, and
   `transmitted_bytes`; it binds no probe to a syscall, destination, PID, sequence, or stage
   (`macos_stage_b_contract.py:29-40`; `verify-stage-b-sandbox.py:54-61`; `network.py:124-131`).
5. `run_network_probes` executes all five probes inside one child PID, in a fixed order, and stops
   after the first successful route, so the executed probe set is data-dependent
   (`macos_stage_b_network.py:108-121`).
6. The provider-shaped row terminates in ordinary name-resolution failure (`errno=8`) and is
   correctly classified `NOT_OBSERVED`; the fail-closed behaviour is right and must not be relaxed.
7. macOS emitted PID-correlated App-Sandbox denials for the signed child across three distinct rules
   — `network-outbound remote:*:443`, `remote:*:53`, `/private/var/run/mDNSResponder` — with no
   hostname, probe label, or operation sequence in the record.
8. The disclosed diagnostic scope incident established one real TCP connection to a resolved
   provider address, with no payload and no credentials, stopped by human intervention.
9. No resolver-support probe implementation exists anywhere in the tree (grep for
   `resolver|gaierror|getaddrinfo|mDNSResponder` over src/scripts/tests/schemas: zero matches).
10. The Stage-B receipt schema is **not** in `schemas/gate0/registry.json`; its only consumers are the
    Stage-B receipt module, Stage-B scripts, and Stage-B tests. The Stage-B run ledger nonetheless
    declares `033ef0370e1367d8736007712ff2a3814f09c9a8` as that run's "Shared contract".

**Assumptions / not observed (must not be treated as measured):**

- That the committed macOS log excerpts are representative of a fresh run (no live log query was
  performed; prohibited).
- Whether `com.apple.sandbox.reporting` coalesces or defers violation records enough to defeat
  phase separation — `NOT_OBSERVED`.
- Whether macOS can ever emit a destination-bearing `network-outbound` denial — `NOT_OBSERVED`.
- Whether the sandbox profile / entitlements plist contains host- or address-scoped exceptions — the
  plist was not read, so "no host-scoped exception" is `NOT_OBSERVED`.
- Runtime receipts under `/Users/yusuf/.codex/runtime-roots/…` were not re-read; their committed
  summaries were used.
- GitHub issue/PR body text was not readable (network I/O prohibited), so absence of contrary
  authority there is `NOT_OBSERVED`.

## D. Alternatives

| | Security strength | Evidence strength | Operational feasibility | Authorization implications | Principal failure modes | Status |
|---|---|---|---|---|---|---|
| **A** — literal hostname-specific post-DNS transport denial | Nominally strongest (per-destination, name-keyed) | Highest if obtainable | **Not obtainable in-envelope** | None (status quo) | Unreachable by construction; a category error (App Sandbox denies on socket/route, not names); makes PASS a function of DNS availability; exposed to hostname poisoning; rewards the very failure it exists to exclude | **Rejected as a requirement** |
| **B** — loose composite (generic denials + zero bytes while the provider row stays `NOT_OBSERVED`) | Weaker: the provider row is never observed | Converts an editorial composite into a technical security claim | Trivial | **Requires a shared/owner contract amendment** that deletes the observed-OS-denial requirement for that row | Silent weakening at the row boundary; forbidden class promotion; contradicts design spec `:116-122` and spec v1.1 §7 `:240-244` | **Rejected** |
| **C as worded** — staged proof admitting resolver-support *or* transport | Medium | Collapsible | Feasible | Needs contract amendment | Collapses into B: "earliest relevant stage" is always resolver-support for a hostname, and a resolver-support denial is obtainable by a build that can still reach the provider at the transport rule | **Rejected as worded** |
| **C′** — provider-intent **socket-boundary** staged proof with attribution binding (see F) | Equivalent to the governing class-level property | Highest achievable, and strictly stronger than today because it also fixes per-row attribution | Feasible; needs a versioned contract note plus attribution hardening | Owner approval (Gate-0 receipt contract + Stage-B plan); **no cross-Gate shared-contract change required** | Residual: no provider-identity-specific OS evidence exists; the row's marginal value over the measured entitlement state is low | **Recommended direction** |
| **D (Lane F dissent)** — retain the literal requirement; keep fail-closed NEEDS_WORK; escalate as a contract decision | Nominally strongest | Four classes plus entitlement state already measured; provider row stays `NOT_OBSERVED` | Zero work, zero authority | None | Holds Gate-0 promotion at NEEDS_WORK indefinitely over what is plausibly a specification defect | **Preserved alternative** |

## E. Evidence-class ruling

Ruling on the proposed semantic model: **ACCEPT_WITH_MODIFICATION**.

**Must be MEASURED** (as primitive observations / verifier predicates, not as assertion-level
"MEASURED assertions" — the receipt carries no evidence-class field):

- entitlement state: `app_sandbox = true`; `network_client = false`; `network_server = false`;
  `inherit = false`;
- environment-boundary state: no proxy/provider variables present in the child environment;
- per attempted route class: `attempted`, `connected`, `attempted_bytes`, `transmitted_bytes`;
- the OS-enforced App-Sandbox denial event for each attempted route class, **only** when it is
  deterministically attributable to that specific attempt;
- generic companion probe outcomes (remote TCP, loopback TCP, DNS/UDP, proxy-shaped).

**Must remain `NOT_OBSERVED`:** the provider-specific transport-stage denial; the hostname
resolution outcome; every stage not actually reached. `errno=8` stays `NOT_OBSERVED`; a missing field
is never read as a zero count.

**`MATCHED` / `EDITORIAL_INFERENCE` can never substitute for direct technical security evidence.**
`CANONICAL_CONTRACTS.md:64` — `EDITORIAL_INFERENCE` "does not grant … Factual, technical, policy, or
export permission"; `:66-69` — "a review decision may accept an assertion for a named use but does
not promote its class"; `NOT_OBSERVED` "describes missing availability, not a class".

**Overall Stage-B PASS is a deterministic verifier/status decision over the required measured
predicates, not an evidence-class assertion** and not a promotion of a weaker class.

Modifications required by this review:

1. The five evidence classes are assertion-level; probe fields must be described as primitive
   observations and verifier predicates, and any "MEASURED" labelling must be explicit.
2. `_is_sandbox_denial`'s textual fallback ("sandbox violation"/"sandbox deny",
   `macos_stage_b_network.py:54-55`) is a **weaker** attribution than errno `EPERM`/`EACCES` and must
   be recorded as such, never silently treated as equivalent.
3. "Generic companion probe outcomes are MEASURED" is true for the four generic rows and **false**
   for the provider-shaped row, where only zero bytes, host/port intent, and errno are available.

## F. Recommended design (acceptance semantics only — no implementation)

**C′ — provider-intent, socket-boundary, per-attempt-attributable staged proof.**

The provider-shaped row is satisfied only when *all* of the following hold:

1. **Attempt identity.** The child performed one provider-intent outbound transport attempt at a
   socket boundary (`connect`/`sendto`), with the intent label and the fixed destination recorded.
2. **Attribution.** Exactly one network-outbound operation is attributable to the correlated process
   identity within the observation window (single-operation isolation), and the OS-emitted
   App-Sandbox denial is bound to that attempt. Attribution by window/process exclusivity — not by
   assertion, not by temporal adjacency, not by label.
3. **Stage fidelity.** The admitted denial is a **socket-boundary** denial (`TRANSPORT`). A
   resolver-support denial is never admitted as the satisfying predicate, because macOS enforces
   resolution and transport as separate rules and a resolver-support denial is obtainable by a build
   that could still reach the provider at the transport rule. The reached stage is recorded
   explicitly; asserted stage may never exceed observed stage.
4. **DNS independence.** To make a socket-boundary denial reachable without depending on live
   provider infrastructure or entitlement widening, the admitted attempt uses a fixed numeric
   destination. The provider hostname is recorded as intent metadata; a hostname-resolution stage, if
   attempted, is recorded separately and never substitutes for (3).
5. **Zero-egress predicates.** `connected = false`; `transmitted_bytes = 0`; no credentials present;
   no proxy/fallback route; environment boundary clean.
6. **Independent generic controls retained.** Remote TCP, loopback TCP, DNS/UDP, and proxy-shaped
   rows remain independently required, each with an attributable OS-boundary denial and zero bytes.
   No row is exempted and no row's `boundary`/`outcome` is relaxed.
7. **No class promotion.** The provider row's boundary/outcome is `APP_SANDBOX`/`DENIED` only on the
   basis of a measured attributable OS denial. `NOT_OBSERVED` is never relabeled.
8. **Explicit residual, recorded in the contract.** The OS sandbox record wildcards the destination
   (`remote:*:443`), so **no provider-identity-specific OS evidence is claimable**. The bounded claim
   is: "a provider-intent outbound transport attempt was OS-denied at the socket boundary, with zero
   application bytes." That sentence, and no stronger one, is what the row asserts.
9. **Versioned.** These semantics are stated in a versioned security-spec note and a bumped receipt
   schema; previously accepted v1 receipts remain historical and are not rewritten.

**Why this is the smallest change.** It preserves the governing class-level property and every
existing PASS predicate (five classes, OS-boundary denial, zero bytes, no fallback) and adds
attribution binding — which *increases* evidence strength, since today no row is bound to the
operation it claims. It removes only the implementation-discretionary vendor hostname, which the
governing authority never required, and which conflicts with `AGENTS.md §5` provider neutrality.

**Honest residual, stated plainly.** After C′, the provider-shaped row's marginal evidential value
over the measured entitlement state and the four generic denials is low; it cannot fail independently
of them. C′ therefore clarifies and hardens evidence; it does not add a new independent security
signal. If the owner judges that unacceptable, the defensible alternative is **D**: retain the literal
hostname requirement unchanged, keep Stage B at `NEEDS_WORK`, and treat the provider-probe
requirement as a specification defect escalated for versioned property redefinition.

## G. Contract impact (only after approval)

- **Gate-0 receipt contract (owner-approved; no cross-Gate consumer, absent from
  `schemas/gate0/registry.json`):** `src/gate0/feasibility/macos_stage_b_contract.py`
  (`_DENIAL_KEYS`, `_require_denial_probe`, `STAGE_B_SCHEMA_VERSION`, stage predicate);
  `schemas/gate0/stage-b-app-sandbox-receipt.schema.json` (stage property, conditional requirement,
  version/`$id`); `scripts/verify-stage-b-sandbox.py` (`PROBES`, security-evidence predicate).
- **Gate-0 local:** `src/gate0/feasibility/macos_stage_b_network.py`, `macos_stage_b_worker.py`,
  `macos_stage_b_receipt.py`, `scripts/run-stage-b-feasibility.sh`,
  `scripts/stage-b-signed-controller.py`, the five Stage-B test files, and a new (not rewritten) run
  receipt under `docs/gate0/`.
- **Design/authority (owner-approved):** a versioned note to
  `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md` (Stage-B demonstration
  shape) and the approved Stage-B plan's PASS wording.
- **Shared contracts:** `docs/architecture/CANONICAL_CONTRACTS.md` (blob
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`) and `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
  require **no change** under C′; Option B would have required a shared-contract amendment, which is
  one of the reasons it is rejected.
- **Must not change:** all preservation refs (Stage-B closeout `95ab12c`, feasibility `a8e012a`,
  signed continuation `5920844`, provider-probe diagnostic `865c55c3`, archive anchors `e29af83` and
  `755f5b2`), and the historical `docs/gate0/macos-stage-b-*-receipt.md` files.

## H. User-approval gate

Before any remediation begins, the owner must approve exactly one of:

1. **C′** — adopt provider-intent socket-boundary staged proof: the governing property stays
   class-level and unchanged; the rejected predicate is the literal hostname-specific post-DNS
   transport denial; per-attempt attribution binding and explicit stage recording become mandatory;
   the contract records that no provider-identity-specific OS evidence exists. This requires a
   versioned Stage-B receipt-schema change and an updated PASS predicate, and no change to the
   cross-Gate shared contracts.
2. **D** — retain the literal hostname requirement unchanged; accept permanent
   `NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY` for Stage B pending an explicitly authorized environment
   change; record the requirement as a specification defect escalated for versioned redefinition.

**Neither Option B (composite inference) nor Option C as originally worded (resolver-support
admission) may be adopted by any route.** No remediation, re-run, contract edit, entitlement change,
or provider transport is authorized until this decision is recorded.

## I. Subagent receipt

| Lane | Task | Mode | Capability used | Result | Parent verified | Closure |
|---|---|---|---|---|---|---|
| A | Security property / authority history | one-shot | separate-context `subagent` | `IMPLEMENTATION_INCREMENT` | YES — plan blob `1acd19ea…` `:337/:563` re-read; hostname grep re-run | terminated (settled) |
| B | Evidence semantics | one-shot | separate-context `subagent` | `ACCEPT_WITH_MODIFICATION` | YES — canonical blob hash recomputed at HEAD and origin/main | terminated (settled) |
| C | Adversarial security review | one-shot | separate-context `subagent` | O1 unreachable; O3 collapsible; O2 weakening; 13-attack matrix | YES — predicate surface re-read | terminated (settled) |
| D | Observability / attribution feasibility | one-shot | separate-context `subagent` | provider-hostname row `NOT_ACHIEVABLE` in envelope | YES — single-PID/stop-on-success structure re-read | terminated (settled) |
| E | Contract surface / blast radius | one-shot | separate-context `subagent` | B needs shared-contract amendment; C does not | YES — `registry.json` absence and shared-contract SHA re-checked | terminated (settled) |
| F | Strict-option steelman (anti-composite) | one-shot | separate-context `subagent` | rejects A/B/C; recommends Option D (dissent) | PARTIAL — verdict preserved as dissent; its W4 objection is not sustained (see below) | terminated (settled) |

All six lanes were read-only and one-shot; each was bound to the same frozen base
`8afddd32702ccc2ac510e7c393872704651a5425`. The controller worktree fingerprint was identical before
and after the wave (`0d66999a…`, 68 entries, 0 stashes; no tracked modification). Lane memos are at
`docs/agent-runs/run-20260913-gate0-stage-b-provider-probe-architecture-review/lanes/`.

**Disagreement and its resolution.** Lane C, Lane D, and Lane F agree that Option C as *worded*
collapses into Option B through resolver-support admission — resolved by restricting admission to
socket-boundary stages (C′ item 3). Lane F additionally argued that C′ is unsound against
address-scoped egress (its W4) because only one fixed sentinel address is probed. That objection is
**not sustained from authority**: the security property is enforced by the absent network entitlement,
whose state is a required measured predicate (`network_client = false`, etc.), and the OS rules
observed are address-wildcarded (`remote:*:443`, `remote:*:53`). Address-scoped egress is therefore
excluded by measured entitlement state plus wildcard rule records, not by the sentinel address. Lane
F's remaining critique — that the provider row cannot fail independently of the generic controls — is
**accepted and recorded as the explicit residual** in section F.

## J. Harness capability receipt

- **DURABLE_GOAL = VERIFIED_AVAILABLE** — `get_goal` returned `null` before the run; `create_goal`
  returned `goal-47a021df-4490-4ace-8a4d-f1af901ff020`, `phase: active`, `activation: armed`,
  `maxGoalRounds: 4`. Exactly one Gate-0 Goal exists; no competing Goal was created.
- **GOAL_ROUND_CONTINUATION = VERIFIED_AVAILABLE** — the created Goal reports `activation: "armed"`
  from the goal-round driver, and `packages/goal/goal-round-driver` is present in the DeepSeek
  Harness checkout. This was verified separately from durable-Goal availability; no autonomous round
  was claimed on the strength of the Goal alone.
- **SUBAGENT_DELEGATION = VERIFIED_AVAILABLE** — six separate-context one-shot children were actually
  created, executed, and collected; each returned a distinct lane result and each settled.
- **Model identity limitation (recorded, not hidden).** The exposed `subagent` tool carries no
  `model`/`reasoning_effort` override, so children inherit the parent route:
  `~/.dsh/settings.yaml` sets `agent-default-model: deepseek-official / deepseek-v4-flash /
  reasoningEffort: high`, and
  `packages/subagent/subagent/src/child-agent.ts:105-117` (`resolveChildAgentOptions`) copies the
  parent's provider/model/reasoning effort unless overridden. The effective child model is therefore
  **`deepseek-v4-flash` at high reasoning — not `gpt-5.6-luna` medium**, which `AGENTS.md §21`
  requires for *Codex* subagents. Resolution: DeepSeek Harness is the active preferred Gate executor
  (`docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md` §8), whose
  controller profile does not impose the Codex model policy on Harness children, and this task's
  direct human instruction explicitly directs Harness subagent delegation. The deviation is surfaced
  here rather than silently accepted; if the owner intends `AGENTS.md §21` to bind Harness children
  too, that is a policy decision requiring separate resolution.

No capability was inferred from another.

## K. Final frontier disposition

`GOAL_BLOCKED_AUTHORIZATION` — `STAGE_B_ARCHITECTURE_DESIGN_AWAITING_EXPLICIT_USER_APPROVAL`.

No remediation was performed. Stage B remains
`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY` with
`CERTIFIED_CANDIDATE_SHA = NOT_CREATED`. Maturity remains `M3_SYNTHETIC_READY`. Gate 0 was not
promoted, no contract was altered, no entitlement was touched, and no provider transport occurred
during this review.
