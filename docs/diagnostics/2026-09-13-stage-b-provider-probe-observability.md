# Stage-B provider-shaped probe observability diagnostic

**Disposition:** `STAGE_B_PROVIDER_PROBE_DIAGNOSTIC_ARCHITECTURE_REVIEW_REQUIRED`

**Run:** `run-20260913-stage-b-provider-probe-diagnostic`  
**Branch:** `diagnostic/stage-b-provider-probe-observability-20260913`  
**Base:** `95ab12cd3d969a4b192ff6787f870dfe4b260eb8`  
**Diagnostic head:** `7a5a1b4` (final branch tip; report content was created at `659d8d038d1ffc67c3bee184b467b3db11b164b0`)

## Scope and preservation

This was a root-cause diagnostic only. The Stage-B production implementation,
receipt/verifier semantics, entitlements, preservation refs, and PASS contract
were not changed. The historical closeout remains preserved at
`implementation/macos-stage-b-evidence-closure-20260913@95ab12cd3d969a4b192ff6787f870dfe4b260eb8`.
No archive media, model assets, provider credentials, provider API payloads,
or cloud inference were used.

## Root cause

The current path is:

```text
provider_shaped -> _tcp("provider_shaped", "api.openai.com", 443, ...)
               -> socket.connect(("api.openai.com", 443))
```

Passing a hostname to `socket.connect()` enters name resolution before a
numeric transport connection can be submitted. In the retained signed run,
the worker recorded `provider_shaped` as `NOT_OBSERVED` /
`NOT_OBSERVED`, `errno=8`, `connected=false`, and zero attempted/transmitted
bytes. The exception is caught as an ordinary `OSError`/resolver failure;
the production classifier only treats `EPERM`/`EACCES` as direct OS denial.
The numeric `remote_tcp` sentinel (`1.1.1.1:443`) bypasses this stage and
records `APP_SANDBOX` / `DENIED`, `errno=1` (`EPERM`), and zero bytes.

Therefore no evidence shows that the provider hostname path reached a
transport `connect` syscall whose denial could be attributed to that probe.

## Controlled comparisons and OS evidence

The allowed host-side DNS-only control resolved `api.openai.com` with
`/usr/bin/dscacheutil -q host -a name api.openai.com` (IPv4 and IPv6 answers).
No TCP connection or payload was used for this control.

For the signed Stage-B child, the working PID-correlated predicate was:

```text
/usr/bin/log show --start '2026-09-13 18:03:22' --end '2026-09-13 18:03:27' --style compact --predicate 'processID == 40650 OR processID == 40651 OR (process == "kernel" AND (eventMessage CONTAINS[c] "40651" OR eventMessage CONTAINS[c] "40650"))'
```

It returned attributable records including:

```text
2026-09-13 18:03:23.008 Python[40651] (libsystem_dnssd.dylib) ... Errno:1 Operation not permitted
2026-09-13 18:03:23.008 kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(40651) deny(1) network-outbound remote:*:443
2026-09-13 18:03:23.008 kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(40651) deny(1) network-outbound remote:*:53
2026-09-13 18:03:23.008 kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(40651) deny(1) network-outbound /private/var/run/mDNSResponder
```

These records prove PID-correlated sandbox denial in the signed child and
resolver-support path. They do **not** contain the hostname, probe label, or
an operation sequence that distinguishes the provider item from the earlier
numeric remote, DNS, and proxy probes. Consequently they are direct OS
evidence for the child/network environment, but only indirect context for
the `provider_shaped` row; the row itself remains `NOT_OBSERVED`.

## Hypothesis status

* **H1 — not established.** macOS records resolver-support and generic
  outbound denials, but no denial is deterministically attributable to the
  `api.openai.com` hostname operation. Python still surfaces `errno=8`.
* **H2 — best supported.** Name resolution/support-path failure precedes an
  attributable transport result. The absence of a hostname-specific OS
  record is an evidence limitation, not permission to relabel the result.
* **H3 — not proven.** Composite evidence (DNS denial + generic remote TCP
  denial + zero bytes + no credentials/fallback) supports a broader no-egress
  inference, but is weaker than direct hostname evidence. Whether the
  literal per-provider denial requirement is redundant or intentionally
  hostname-specific requires a separate architecture/evidence-semantics
  review.

## DNS-independent method assessment

The smallest technically honest diagnostic shape is:

```text
intent_label      = "api.openai.com"       # metadata only
transport_target  = "1.1.1.1:443"          # fixed synthetic sentinel
application_bytes = 0
```

This produces direct App Sandbox evidence for generic outbound TCP denial,
which is already covered by `remote_tcp`. The provider association is an
explicit label/inference, not an observation that the hostname resolved or
that a provider-specific path was denied. It is therefore not semantically
distinct from generic remote TCP and cannot be accepted as a replacement by
the current receipt/verifier without an explicit contract decision.

## Scope incident disclosure

During an inline trace, the existing provider hostname TCP helper was
accidentally invoked once before this prohibition was re-checked. It
established a TCP connection to the resolved provider address; no application
payload and no credentials were sent. All further provider transport was
stopped immediately. This was outside the requested scope and is recorded so
the diagnostic record is complete; it did not alter source, entitlements,
receipts, verifier behavior, or preservation refs.

## Bounded next action

Do not remediate Stage B in this run. Open a separately approved architecture
and evidence-semantics review to decide whether the contract truly requires
hostname-specific direct denial, or whether a clearly labeled composite /
DNS-independent evidence model is acceptable. Until then, retain the current
fail-closed behavior: `errno=8` remains `NOT_OBSERVED` and the Stage-B
feasibility result remains `NEEDS_WORK`.

Lane evidence is persisted under
`docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/lanes/` and
the run ledger is at
`docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/ledger.md`.
