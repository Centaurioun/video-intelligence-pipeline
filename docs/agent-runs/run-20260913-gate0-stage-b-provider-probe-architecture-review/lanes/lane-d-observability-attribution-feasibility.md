# Lane D — Observability / attribution feasibility

**Child:** `f5d3c913-1ab2-4ad9-9555-d0e2490bb8db` (one-shot, separate context, read-only)
**Base:** `8afddd32702ccc2ac510e7c393872704651a5425`; also `origin/main@b7ded2e`, `865c55c3`, `95ab12cd`
**Parent verification:** the single-child-PID, stop-after-first-success structure of
`run_network_probes` re-read by the controller. `INTEGRATED`.

## 1. Falsifiable definition of directly attributable OS evidence

An OS-emitted record satisfying all six: (D1) operation identity — denied operation class and
stage (transport connect vs name resolution); (D2) destination identity — hostname or resolved
`IP:port`, not a wildcard; (D3) process identity — PID/audit identity whose observable lifetime
covers exactly one probe; (D4) timestamp ordering — record timestamp inside the single-operation
window with no other candidate network op; (D5) probe/correlation identity shared between the
record and the harness log; (D6) single-operation isolation — exactly one candidate operation, so
assignment is a bijection rather than a choice.

Falsifier: any second candidate operation matching the record's window/PID/destination-class.
Under the current structure (five probes, one PID, wildcard destination, one shared millisecond)
the falsifier is present. Two of the six (D2, D3) are properties of the OS record itself, and the
harness supplies neither per-probe (`network.py:22-30` has no destination/timestamp/id;
`contract.py:12-20` has no correlation field).

## 2. Isolation strategies

| Strategy | Class | Residual uncertainty |
|---|---|---|
| (a) distinct PID per probe | TEMPORAL/PID CONTEXT, STILL INDIRECT | destination still absent (`remote:*:443`); each child still performs resolver-support ops |
| (b) separately bounded probe phase | TEMPORAL/PID CONTEXT, STILL INDIRECT | recorded denials collapse onto one timestamp (all five at `18:18:52.638`); whether `com.apple.sandbox.reporting` coalesces/deferred-emits is `NOT_OBSERVED` |
| (c) unique run/probe identity into the OS surface | GENERIC COMPOSITE INFERENCE unless the OS accepts caller identity | the message derives from the process+operation tuple; no macOS surface accepting a harness correlation id is `NOT_OBSERVED` |
| (d) OS diagnostics scoped to a single operation | DIRECTLY ATTRIBUTABLE OS EVIDENCE if such a record exists | observed form is unscoped and wildcarded |
| (e) process whose only network operation is the provider-intent one | DIRECTLY ATTRIBUTABLE OS EVIDENCE for that isolated process's transport denial | D2 still unmet (wildcard destination); and it helps only if a transport connect is reached — the recorded mode is a resolver abort |

## 3. Observation classification

- `deny(1) network-outbound remote:*:443` in the signed child PID window → DIRECTLY ATTRIBUTABLE
  OS EVIDENCE for the child/network boundary; **TEMPORAL/PID CONTEXT, STILL INDIRECT** when reused
  as per-probe evidence for `provider_shaped` (same PID runs all five probes; a second `:443`
  candidate exists in the window).
- `remote:*:53` + `/private/var/run/mDNSResponder` denials → DIRECTLY ATTRIBUTABLE OS EVIDENCE for
  the child resolver-support path only; says nothing about which name was looked up.
- `dnssd_clientstub … Errno:1` → DIRECTLY ATTRIBUTABLE OS EVIDENCE that dnssd IPC was denied; not
  name-specific.
- `networkd_settings_read_from_file_locked`, `file-read-data …/openssl.cnf` → DIRECTLY ATTRIBUTABLE
  OS EVIDENCE for sandbox file policy; not network.
- Host-side `dscacheutil -q host api.openai.com` → GENERIC COMPOSITE INFERENCE (outside the signed
  boundary).
- The worker `provider_shaped` row (`errno=8`/`NOT_OBSERVED`) → application self-report, not OS
  evidence.
- Zero bytes + no credentials/fallback + four other denials → GENERIC COMPOSITE INFERENCE.

## 4. Can the current PID-correlated `log show` approach attribute the provider row? No.

(i) all five probes run in one worker PID, so PID cannot discriminate; (ii) `provider_shaped` is
last and the loop `break`s on first success, so the executed probe set is data-dependent — the
provider attempt may not occur; (iii) `ProbeResult` carries no timestamp/destination/operation id
and the receipt has no per-probe window or correlation field; (iv) OS records carry no probe
name/hostname and collapse to one timestamp; (v) the provider row aborts in name resolution before
transport. The predicate returns a *set* of candidate denials per PID; assigning a member to
`provider_shaped` needs the unobserved premise "last probe ⇒ last `:443` record". It can yield
direct per-child/per-phase evidence, never per-probe attribution within one PID.

## 5. Minimal conceptual upgrade

The observation must be **single-candidate with stated destination** (D6 + D2). Even then it would
not prove the hostname was attempted or resolved: a transport denial proves only that some outbound
transport op from that identity to that stated destination was policy-denied. Proving hostname
attempt/resolution needs a separate resolver-stage observation not present in the current surface.

## 6. Achievability: `NOT_ACHIEVABLE` for the provider-hostname row

The gap is structural: destination identity is absent from the OS surface even for a numeric
sentinel (`remote:*:443`), all probes share one PID and one timestamp, and no harness correlation id
exists. No permitted action (no provider transport, no entitlement widening, no live provider
infrastructure) adds D2/D5/D6 to records already produced. The one sub-method achievable inside the
envelope — a fixed numeric, provider-intent-labelled zero-payload transport sentinel — yields
direct per-process transport denial only, with provider association as explicit metadata; it is not
hostname evidence and does not close the row. Closing it requires an explicit
architecture/evidence-semantics decision changing the required property, or a newly authorized
observation surface.

## 7. NOT_OBSERVED

Whether macOS can emit a destination-bearing network-outbound denial; whether
`com.apple.sandbox.reporting` coalesces/delays enough to defeat phase separation; whether an
isolated provider-intent child aborts at resolution or reaches a transport denial; whether any OS
surface accepts a caller-supplied correlation id; the actual intra-child probe sequence boundaries
in a signed run; any fresh signed receipt materializing all five denials.
