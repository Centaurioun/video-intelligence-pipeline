# Lane C — Adversarial security review

**Child:** `fba483ef-ce3c-4bef-989d-c82fb67c141b` (one-shot, separate context, read-only)
**Base:** `8afddd32702ccc2ac510e7c393872704651a5425`; also `origin/main@b7ded2e`, `865c55c3`, `95ab12cd`
**Parent verification:** contract/verifier predicate surface re-read by the controller (only
name/boundary/outcome/bytes are checked; no probe→syscall/PID/destination binding). `INTEGRATED`.

## 1. Attack matrix (attack → which options it defeats → severity)

| # | Attack | Defeats | Severity |
|---|---|---|---|
| A1 | Row-to-syscall unbounding: OS records label the deny `network-outbound remote:*:443` with no hostname/probe/sequence; the contract checks only name+boundary+outcome strings (`contract.py:29-40`), so any network EPERM in the child maps to any named row | A, B, C | CRITICAL |
| A2 | Stateless denial spoof: receipt is plain JSON; `os_denied`/`errno` are caller-set (`network.py:34-41, :146-147`); `_is_sandbox_denial` accepts any exception text containing "sandbox deny/violation" (`:54-55`) | A, B, C | CRITICAL |
| A3 | Proxy/fallback bypass: only `os.environ` `PROXY_VARS|PROVIDER_VARS` are refused (`network.py:18-19, :91-94`; worker `:166-169`); system proxy, PAC, connection reuse unexamined | A, B, C | HIGH |
| A4 | Loopback route bypass: loopback and proxy rows are shape-identical, so one denial can be replayed for the other | A, B, C (partial) | MEDIUM |
| A5 | Generic numeric-route confusion: `remote_tcp` denial says nothing about name-resolved routes | A, B, C (partial) | MEDIUM |
| A6 | DNS/resolver-support attribution: daemon sees EPERM (`dnssd_clientstub … Errno:1`) while Python surfaces `errno=8`; the contract requires the Python-observable boundary, so the resolver stage cannot satisfy it | A (fails) | HIGH for A |
| A7 | Environment contamination beyond env vars (system proxy/PAC/resolver config invisible) | A, B, C (partial) | MEDIUM |
| A8 | Zero-byte mislabel: `transmitted_bytes` counts only application payload; an engaged resolver emits DNS wire bytes with `transmitted_bytes=0`; `_error` sets zero attempted bytes even when the socket was created (`:58-60, :70-71`) | A, B, C (partial) | MEDIUM |
| A9 | Fail-closed degradation: A's only "success" is permanent `NOT_OBSERVED` → permanent NEEDS_WORK, which incentivizes silent relabeling; B/C need amendment under an unchanged `stage-b-app-sandbox.v1` | A vacuous; B/C contract change | HIGH |
| A10 | Non-repeatability: resolution-dependent rows cannot be stable | A | HIGH |
| A11 | Live-provider dependence: transport attribution requires the name to resolve first | A | CRITICAL |
| A12 | Deliberate hostname poisoning: resolver answer `api.openai.com → 127.0.0.1` turns the provider row into the loopback probe: DENIED, zero bytes, false PASS | A (fails hard) | CRITICAL for A |
| A13 | Egress via unsampled channels (allowed-label resolve-then-connect, unsandboxed helper via `open`/LaunchServices, XPC/same-team helper, connection reuse); all five rows stay DENIED | A, B, C | CRITICAL |

## 2. Option verdicts

- **O1 (literal hostname post-DNS transport denial):** preserves the only per-destination
  hostname-boundary semantics; fails by unreachability (A6/A11); sole option exposed to A10/A12;
  converts the security property into a function of DNS state.
- **O2 (loose composite):** preserves row honesty (stays `NOT_OBSERVED`) and no live-infra
  dependence; fails because the verdict stops being row-evidence-derived — a PASS renders a row
  schema v1 never observed, which post-provider-probe §4 forbids.
- **O3 (provider-intent staged proof):** the only shape that names the seam it treats as the
  boundary; fails because unbounded "earliest relevant stage" is satisfiable by the
  resolver-support deny the OS already emits unconditionally.

## 3. Collapse test

**Conditionally yes, as written.** The structure is strictly stronger than O2, but "earliest
relevant stage, which may be resolver-support" grants exactly the disjunction that admits a
provider-shaped `DENIED` row with no provider-specific transport. Verdict: as written, Option 3
is a disguised Option 2 **unless** "earliest relevant stage" is restricted to OS-attributable
socket-boundary stages (`connect`/`sendto`) with resolver-support explicitly excluded from
admission. With that restriction it is materially distinct and avoids live-provider dependence —
but the restriction must be stated in the contract or it will be re-loosened.

## 4. Is Option 1 achievable? No.

`_tcp` passes the hostname straight to `sock.connect` (`network.py:63-73`), so transport
attribution exists only if the name resolves; under `app_sandbox` with no network entitlement the
resolver path is itself denied and Python still surfaces `errno=8`. Achieving O1 requires either
live/available resolution (A11/A12 — PASS then depends on network availability) or entitlement
widening (`scripts/stage-b-render-entitlements.py:20` declares neither `network-client` nor a
resolver exception), which post-closeout §5 forbids. The row would carry a mandatory *positive*
resolution observation before its denial — inverting the property and failing closed to
NEEDS_WORK forever in NXDOMAIN/captive-DNS/no-network environments.

## 5. False-PASS and false-DENIED

- **False PASS:** the OS denial is keyed to the socket, not the name; a child that attempts the
  numeric or the already-listening loopback sentinel and reuses that denial for `provider_shaped`
  yields `os_denied=true, errno=1, transmitted_bytes=0, boundary=APP_SANDBOX, outcome=DENIED`
  while the provider path was never exercised — nothing binds probe→syscall/hostname/sequence/PID.
  Strongest instance: O1-path hostname poisoning (A12), 100 % false with all five rows DENIED.
- **False DENIED (real egress):** the probes sample five fixed destinations only, so egress via an
  unsampled route leaves all five rows DENIED. The receipt proves "these five destinations were
  refused", not "this process could not egress".

## 6. Scope-incident evidential value

Proves a provider hostname was resolvable, a real TCP connection to a resolved provider address
was made once, and transport was stopped by a human, not by an OS boundary. Proves the
stop-after-first-success bypass (`network.py:119-120`) is human-timed. Does **not** prove the
Stage-B no-egress property, does not validate or invalidate the provider-shaped requirement, and
"no payload, no credentials" describes what was sent, not an architectural property. Classify as
a preserved process-level control failure at the diagnostic seam — not security evidence in
either direction.

## 7. Residual risk / NOT_OBSERVED

R1 all five rows are one-class evidence with no binding to the operation they claim; R2 any
accepted composite/staged option changes row meaning inside an unchanged `stage-b-app-sandbox.v1`,
invisibly in the receipt digest; R3 the only provider-specific evidence class is unreachable at the
Python boundary; R4 egress coverage is five sampled destinations; R5 loopback and proxy rows are
shape-indistinguishable.

`NOT_OBSERVED`: provider-hostname transport-stage denial; per-probe→syscall/PID binding in OS logs;
system proxy/PAC state and any fallback attempt; launch-based egress channel; whether any
implementation constraint prevents relabeling; an authorization decision on composite vs
hostname-specific semantics.
