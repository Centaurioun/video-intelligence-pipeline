# DNS-independent provider-intent transport diagnostic

Run: `run-20260913-stage-b-provider-probe-diagnostic`  
Lane: `dns-independent`  
Base: `fbc560f50e2d4a53eda381fa3df90a9475764512`  
Branch: `agent/run-20260913-stage-b-provider-probe-diagnostic/dns-independent`  
Scope: review/diagnostic only; no production-path edits.

## Question and safety boundary

This lane evaluated whether an explicit provider-intent label can be paired
with a fixed numeric synthetic transport target, while sending zero
application bytes, so that hostname resolution cannot mask the transport
boundary. No provider IP or hostname transport was opened in this lane, no
credentials were read or sent, and no Stage-B receipt/verifier rule was
changed. The existing `1.1.1.1:443` remote TCP sentinel was treated as the
permitted synthetic target and as prior measured evidence; it is not a
provider endpoint.

## Preflight and source trace

Commands run:

```text
git rev-parse HEAD
sed -n '1,180p' src/gate0/feasibility/macos_stage_b_network.py
python3 - <<'PY'
import json
p='/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-evidence-closure/output/repeats5/repeat-1/worker.json'
print(json.dumps(json.load(open(p))['network'], indent=2, sort_keys=True))
PY
```

The source trace is decisive: `_tcp()` passes its `host` to
`sock.connect((host, port))`. Python resolves a string host before entering
the transport connect operation. The exception is caught by the
`except (OSError, TimeoutError)` in `_tcp()` and passed to `_error()`;
`_error()` records `exc.errno`, zero attempted/transmitted bytes, and only
classifies `EPERM`/`EACCES` (or its narrow textual equivalents) as
`os_denied`. Thus a resolver `gaierror` cannot become App Sandbox denial.

The signed closeout worker evidence records the exact comparison:

| probe | boundary/outcome | errno | connected | transmitted bytes |
|---|---|---:|---:|---:|
| `remote_tcp` (`1.1.1.1:443`) | `APP_SANDBOX` / `DENIED` | 1 | false | 0 |
| `provider_shaped` (`api.openai.com:443`) | `NOT_OBSERVED` / `NOT_OBSERVED` | 8 | false | 0 |

The provider row has `attempted=true` but no transport-level `connect`
result. `errno=8` is therefore consistent with failure in name resolution,
before the socket-boundary denial observed for the numeric sentinel. The
Python implementation does not expose a syscall trace or resolver-vs-connect
stage field; this conclusion is source/data-flow attribution, not a claim of
frame-level syscall tracing.

## Numeric-target diagnostic result

The already-measured signed numeric remote sentinel is the DNS-independent
transport control. It uses a fixed numeric address, calls `connect`, sends no
payload, and returned direct App Sandbox denial (`errno=1` / `EPERM`), with
`connected=false`, `attempted_bytes=0`, and `transmitted_bytes=0`. This is
direct evidence for the generic forbidden outbound TCP transport boundary.

For semantic analysis, the proposed diagnostic shape is:

```text
intent_label = "api.openai.com"       # metadata only; not resolved/connected
transport_target = "1.1.1.1:443"     # fixed synthetic sentinel
application_payload = <empty>
```

It can truthfully produce a receipt field saying “provider-intent-labelled
synthetic transport attempt”, with direct denial attached to the numeric
transport and provider intent remaining an explicit assertion/metadata field.
It cannot truthfully claim that `api.openai.com` name resolution or a
provider-host-specific path was denied. The direct part is exactly the
already-existing `remote_tcp` evidence; the provider association is an
editorial/instrumentation inference, not an OS observation.

## OS diagnostic evidence

No new provider hostname transport was attempted. Existing signed-run
records contain no process/PID-correlated macOS sandbox denial for the
provider row; they contain only the worker observation
`NOT_OBSERVED`/`NOT_OBSERVED`/`errno=8`. The available OS-denial rows are the
four other probes, including numeric `remote_tcp`. In accordance with the
contract, absence of a provider-row OS record remains `NOT_OBSERVED`, not a
denial.

## Hypothesis assessment (lane-local)

* **H1 — not supported.** The closeout evidence provides no attributable OS
  denial for the provider-name path. The Python exception is ordinary
  resolver error 8, not `EPERM`/`EACCES`.
* **H2 — supported by the observed evidence.** The hostname path fails before
  an attributable transport denial is available; the numeric control reaches
  the transport seam and is denied directly.
* **H3 — not resolved by this lane.** The diagnostic demonstrates that a
  numeric provider-intent-labelled seam is not independent of generic remote
  TCP. Whether the contract requirement is redundant or intentionally
  hostname-specific is an architecture/contract decision and must remain
  open for the contract lane. No relaxation is proposed here.

## Verdict and bounded recommendation

The smallest technically honest diagnostic method is to keep provider intent
as separately labelled metadata and use a fixed numeric synthetic transport
sentinel with zero payload. It yields direct App Sandbox evidence only for
the generic transport operation, and therefore does not cure the current
provider-hostname receipt failure. If direct per-probe denial remains
mandatory, this method should be taken to a separate architecture review
before any implementation or contract change. The current receipt/verifier
must continue to reject `errno=8`.

No production remediation, entitlement change, contract relaxation, provider
request, model/media access, or preservation-ref mutation occurred.

## Compact handoff

Status: `COMPLETE`  
Lane head: to be filled after commit  
Changed path: this memo only  
Verdict: `DNS_INDEPENDENT_METHOD_IS_DIRECT_GENERIC_TRANSPORT_ONLY`  
Blocker: none; contract disposition intentionally deferred to Lane D.
