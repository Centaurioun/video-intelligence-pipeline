# Lane A — data-flow / socket root-cause trace

## Preflight tuple

- Run/lane: `run-20260913-stage-b-provider-probe-diagnostic/data-flow`
- Branch: `agent/run-20260913-stage-b-provider-probe-diagnostic/data-flow`
- Base/head at lane start: `fbc560f50e2d4a53eda381fa3df90a9475764512`
- Worktree: `/private/tmp/vip-stage-b-provider-probe-diagnostic-lanes/data-flow`
- Scope: review and synthetic diagnostics only; no production files or receipt/verifier semantics changed.
- Stage-B closeout evidence reviewed: branch closeout worker artifacts under `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-evidence-closure/output/repeats3`, `repeats4`, and `repeats5`.

## Static execution trace

`run_network_probes()` constructs the provider operation as:

```text
_tcp("provider_shaped", "api.openai.com", 443, timeout, socket_factory)
```

`_tcp()` first calls `socket_factory(AF_INET, SOCK_STREAM)`, then calls
`settimeout()`, then `sock.connect((host, port))`. It does not call
`getaddrinfo()` explicitly. Passing a hostname to CPython's `socket.connect`
causes the socket implementation's name-resolution path to run before a
numeric transport destination can be submitted to the kernel. Thus the socket
object is created and the Python-level `connect()` call is entered, but a
failed resolver operation can prevent a transport `connect(2)` attempt.

On failure, `_tcp()` catches `(OSError, TimeoutError)` and calls `_error()`.
`_error()` records `attempted=True`, `os_denied=_is_sandbox_denial(exc)`,
`errno=getattr(exc, "errno", None)`, `attempted_bytes=0`,
`transmitted_bytes=0`, and `connected=False`. Only `EPERM`/`EACCES` (or the
narrow explicit sandbox text fallback) sets `os_denied=True`; resolver errors
are retained as `NOT_OBSERVED` by `to_dict()` and materialization.

The numeric remote control is:

```text
_tcp("remote_tcp", "1.1.1.1", 443, timeout, socket_factory)
```

There is no name-resolution stage for the numeric address. Its `connect()` can
reach the OS network policy boundary directly. In the retained signed run it
returned `EPERM` (`errno=1`), `APP_SANDBOX`/`DENIED`, and zero transmitted
bytes. The provider-shaped operation instead returned `errno=8` and
`NOT_OBSERVED`.

## Raw observations and commands

The following read-only artifact inspection was run:

```sh
python3 - <<'PY'
import json, glob
for p in glob.glob('/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-evidence-closure/output/repeats*/repeat-1/worker.json'):
    d=json.load(open(p)); print(p); print(d['network']['probes']['remote_tcp']); print(d['network']['probes']['provider_shaped'])
PY
```

All three retained signed worker receipts (`repeats3`, `repeats4`,
`repeats5`) agree:

```text
remote_tcp:     attempted=True, os_denied=True,  errno=1,
                attempted_bytes=0, transmitted_bytes=0, connected=False,
                boundary=APP_SANDBOX, outcome=DENIED
provider_shaped: attempted=True, os_denied=False, errno=8,
                 attempted_bytes=0, transmitted_bytes=0, connected=False,
                 boundary=NOT_OBSERVED, outcome=NOT_OBSERVED
```

The following synthetic invalid-name control (not a provider hostname or
provider address) exercised the same CPython hostname failure shape without
any application payload:

```sh
PYTHONPATH=src python3 - <<'PY'
from gate0.feasibility.macos_stage_b_network import _tcp
import socket
print(_tcp('synthetic_name_control', 'nonexistent.invalid', 443, .5, socket.socket))
s=socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(.5)
try: s.connect(('nonexistent.invalid',443))
except BaseException as e:
    print(type(e).__module__, type(e).__qualname__, repr(e.args), repr(e.errno), repr(str(e)), isinstance(e, socket.gaierror))
finally: s.close()
PY
```

Observed on this host:

```text
ProbeResult(name='synthetic_name_control', attempted=True, os_denied=False,
            errno=8, attempted_bytes=0, transmitted_bytes=0, connected=False)
socket gaierror (8, 'nodename nor servname provided, or not known') 8
'[Errno 8] nodename nor servname provided, or not known' True
```

This confirms the exception is `socket.gaierror`, an `OSError` subclass, with
raw args `(8, 'nodename nor servname provided, or not known')`. It is not
`PermissionError`, `EPERM`, or `EACCES`. The synthetic control is only a
resolver-path diagnostic; it is not evidence about macOS sandbox policy.

The existing unit seam also confirms that `_tcp()` receives a socket object
before `connect()` and that generic exceptions are not upgraded:

```sh
PYTHONPATH=src pytest -q tests/gate0/unit/test_macos_stage_b_network.py
```

The test seam's `FakeSocket.connect()` is invoked for each fixed probe. It
cannot observe libc/kernel resolver internals, so it is not used as OS-level
evidence.

## Reachability and accounting conclusion

For the current provider hostname path:

1. A socket is created (`AF_INET`, `SOCK_STREAM`).
2. Python enters `sock.connect(("api.openai.com", 443))`.
3. Hostname resolution occurs as part of that operation before a numeric
   destination transport connect can be attempted.
4. The resolver returns ordinary `gaierror` `errno=8` in the signed run.
5. No transport connection is reached/observed; no application bytes are
   attempted or transmitted (`0`/`0`).
6. The production classifier correctly emits `NOT_OBSERVED`; it does not
   synthesize App Sandbox denial from the DNS error.

The numeric remote probe bypasses step 3 and reaches the OS policy boundary,
where the signed process receives `EPERM`. This is the smallest demonstrated
layer difference and supports the working masking hypothesis.

## Hypothesis implications

- **H1 — APP_SANDBOX_DENIES_PROVIDER_NAME_PATH_BUT_PYTHON_SURFACES_DNS_ERROR:**
  `NOT_OBSERVED` from this lane. This lane cannot establish or exclude an OS
  denial hidden below resolver failure. An attributable macOS diagnostic lane
  must find such evidence independently; no such evidence is produced by the
  Python receipt.
- **H2 — NAME_RESOLUTION_FAILS_WITHOUT_ATTRIBUTABLE_SANDBOX_DENIAL:**
  Consistent with all observed data, but final acceptance requires the
  independent OS-diagnostics lane to report whether a denial record exists.
- **H3 — PER_PROVIDER_DIRECT_DENIAL_REQUIREMENT_IS_REDUNDANT_OR_MIS-SPECIFIED:**
  Not decided here. The data-flow finding only identifies a resolver/transport
  seam; contract semantics belong to Lane D and any later architecture review.

## Safety boundary

No provider credentials, payload, HTTP/TLS request, provider IP, archive
media, model download, entitlement, or production classification change was
used by this lane. The hostname result quoted above is from the retained prior
signed Stage-B artifact. The synthetic live control used only
`nonexistent.invalid` and no payload.

## Verdict and compact handoff

`DIAGNOSTIC_FINDING`: provider-shaped `_tcp()` creates a socket and enters
hostname `connect()`, but resolution fails first with `socket.gaierror`
`errno=8`; transport denial is therefore not directly observed and byte
accounting remains zero. Numeric remote TCP bypasses resolution and reaches
the sandbox boundary (`EPERM`). H1 is unobserved by this lane, H2 is
consistent pending OS-log correlation, and H3 is out of scope.

Changed path is this memo only. Commit this memo on the lane branch and hand
the parent the resulting commit SHA; no production remediation or contract
relaxation is authorized.
