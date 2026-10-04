# Lane A — Security property / authority history

**Child:** `734ea0c6-d045-43d6-8556-de283b5432ca` (one-shot, separate context, read-only)
**Base:** `8afddd32702ccc2ac510e7c393872704651a5425`
**Parent verification:** Stage-B plan blob and its `:337`/`:563` lines re-read by the
controller; hostname-absence grep re-run by the controller. `INTEGRATED`.

## 1. Security property (normative)

The invariant Stage B exists to establish is that the Gate-0 execution boundary — the signed
App-Sandboxed runner plus every inherited child (Python/PyTorch/Transformers, FFmpeg/ffprobe)
— is incapable of performing any network operation: no remote TCP, no loopback/same-machine
TCP, no DNS/UDP, no proxy-shaped and no provider-shaped route, under no incoming/outgoing
network entitlement and with no successful or silent fallback. It must be true of the world
as enforced by the OS, not merely asserted by application code: it must hold even when the
governed workload attempts a connection, the denial must be an OS-enforced event observed at
the App-Sandbox boundary, and zero application payload bytes may be transmitted.

Authority: `docs/architecture/CANONICAL_CONTRACTS.md:130` (blob `c0b665d7…`) — discovery
authorization "cannot permit cloud egress, proxy creation, embedding, transcription, or
long-term derived storage"; `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:138` —
unauthorized egress makes a run `INVALID_PROTOCOL`;
`docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md:105` (blob
`928bbe0895d78e7f9b64f7bd8c1e764be71c279`) — Stage B is the feasibility demonstration that
this invariant stays enforceable natively on macOS without a VM or system-level filtering.

## 2. Invariant vs mechanism vs normative-sounding wording

- **(a) Invariant (world state):** deny-by-default OS boundary + no network entitlements +
  zero application bytes + no fallback across the enumerated route classes —
  design spec `:107, :115, :119`, `:122`, §13 `:263-267`; `CANONICAL_CONTRACTS.md:130, :144`.
- **(b) Mechanism (current increment only):** `src/gate0/feasibility/macos_stage_b_network.py:108-114`
  — five fixed probes; provider row = `_tcp("provider_shaped", "api.openai.com", 443, …)` at
  `:113`; `network_pass :124-131`; classifier `_is_sandbox_denial :44-55`;
  `materialize_network_evidence :134-151` keeps `errno=8` → `NOT_OBSERVED`. Receipt side:
  `macos_stage_b_contract.py:18, 29-40`; `scripts/verify-stage-b-sandbox.py:21, 54-61`;
  `schemas/gate0/stage-b-app-sandbox-receipt.schema.json:19`.
- **(c) Wording that elevates the mechanism:** the approved Stage-B plan
  (`docs/superpowers/plans/2026-09-13-macos-stage-b-evidence-closure.md`, blob
  `1acd19ea7596f2ea78f46fbbf4dd279bd376133f`, `origin/planning/macos-stage-b-evidence-closure-20260913@869e1e84`)
  makes five **named** rows mandatory — `:337` "all five network records are OS-boundary
  `DENIED` with `transmitted_bytes == 0`"; `:563` "PASS requires measured OS-boundary denial
  for all five network classes". It fixes **no destination**: `:148-152` consumes the
  pre-existing `run_network_probes` and `:223` forbids caller-supplied remote/provider hosts.
  Grep for `1.1.1.1`, `443`, `hostname`, `api.openai` in that plan: zero matches.

## 3. Verdict: `IMPLEMENTATION_INCREMENT`

"`api.openai.com:443` must itself return EPERM/EACCES denied at the OS App-Sandbox boundary"
is **not** explicit governing architecture. Decisive citation: design spec `:116` requires only
route **class** + observed OS-boundary evidence — never the hostname, the syscall stage, or the
Python exception class. A provider-shaped **row** is governing (plan `:337/:563` + spec `:116`);
the literal **target** is not. The worktree's own diagnostic lane concurs
(`docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/lanes/contract-semantics.md:84-93`).

## 4. Origin trace

- `7d69ef5` (2026-09-13T12:46:11+03:00) first introduces the requirement as `:113` — class
  granularity only, no hostname.
- `09df2c8` (12:47:06) renumbers it to `:116`; still no hostname.
- `dd6bcee` (12:55:11) records user approval of that design before planning.
- `1047a1e` (15:11:24) "add Stage-B active network denial sentinels" — **first** code binding
  `provider_shaped` to `api.openai.com:443`; ancestor of `95ab12c`. (Near-duplicate `dd559b3`
  is not an ancestor of `95ab12c`.)
- No authority ever granted alternative evidence for the provider-intent row. The recorded
  position is the opposite: diagnostic `:110-117` and `origin/main`
  `docs/audits/2026-09-13-post-provider-probe-diagnostic-reconciliation.md` §4 — "No contract
  relaxation is authorized by this reconciliation."

## 5. Contradictions / open questions

- No substantive contradiction; class → named rows → chosen target is legitimate nesting. The
  hazard is nominal: `provider_shaped` reads normative while the hostname inside it is
  discretionary.
- The five-row key set is hard-required by plan, verifier, and schema, so a DNS-independent
  substitution cannot be made by implementation edit; it needs an explicit contract decision.
- Design spec `:122` mandates STOP-and-return-to-architecture-review on inability to satisfy
  these properties, so `ARCHITECTURE_REVIEW_REQUIRED` is the contracted outcome.
- Governing order: security property → `CANONICAL_CONTRACTS.md` §5 + `GATE_0_EXPERIMENT_CONTRACT.md:138`;
  Stage-B demonstration shape → approved design spec; PASS contract → Stage-B plan + verifier +
  receipt schema; the implementation module is lowest authority and the only place the hostname lives.
- Scope incident (diagnostic `:100-108`): a real TCP connection to a resolved provider address
  was established with no payload/credentials. No positive egress evidence; "no provider
  transport occurred" is `NOT_OBSERVED` for that run.

## 6. NOT_OBSERVED

GitHub issue/PR body text (not tracked, network I/O prohibited); runtime receipts under
`/Users/yusuf/.codex/runtime-roots/…`; any rationale memo justifying the literal
`api.openai.com` choice (none found); untracked/deleted remote refs naming the provider target.
Confirmed negative: the DSH controller profile and `resource-policy-v2.yaml` contain zero
matches for stage-b/provider/egress/sandbox.
