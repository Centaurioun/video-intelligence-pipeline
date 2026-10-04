# OS / macOS diagnostic evidence lane

run_id=run-20260913-stage-b-provider-probe-diagnostic  
lane_id=os-diagnostics  
repository_root=/private/tmp/vip-stage-b-provider-probe-diagnostic-lanes/os-diagnostics  
branch=agent/run-20260913-stage-b-provider-probe-diagnostic/os-diagnostics  
base_sha=fbc560f50e2d4a53eda381fa3df90a9475764512  
write_mode=REVIEW_ONLY  
model=gpt-5.6-luna  
reasoning=medium

## Scope and preflight

The lane read the existing Stage-B implementation and closeout receipt, and
inspected the existing signed bundle at:

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-evidence-closure/build/StageBSandboxRunner.app`

The bundle is Apple Development signed (team `VF4LJB772J`), arm64, and has
`com.apple.security.app-sandbox=true`; the inspected entitlements contain no
network client/server/inherit entitlement. `spctl -a -vv` reported `accepted`
with `override=security disabled`. No entitlement or production source was
changed.

The previously recorded signed closeout child was runner PID `40650`, Python
child PID `40651`, around `2026-09-13 18:03:22` to `18:03:23` local time. The
existing receipt reports provider-shaped `errno=8`, zero transmitted bytes,
and `NOT_OBSERVED` / `NOT_OBSERVED`.

For supplemental log capture, I inadvertently launched the already-built
signed app once using its existing synthetic config (no credentials or
application payload; this did not change source, entitlements, contract, or
receipt semantics). That run had runner PID `42177`, Python child PID `42180`,
and began at `2026-09-13 18:18:51.903`. Its process output remained exit 0.
This supplemental run is diagnostic-only and is not a new Stage-B result.

## Commands and exact predicates

Signing inspection:

```text
/usr/bin/codesign -dvvv --entitlements :- <StageBSandboxRunner.app>
/usr/sbin/spctl -a -vv <StageBSandboxRunner.app>
```

Live unified-log capture used this working predicate:

```text
/usr/bin/log stream --style compact --level debug --predicate 'process == "StageBSandboxRunner" OR (eventMessage CONTAINS[c] "sandbox" AND (process == "StageBSandboxRunner" OR senderImagePath CONTAINS[c] "StageBSandboxRunner"))'
```

Post-run child/PID correlation used:

```text
/usr/bin/log show --start '2026-09-13 18:18:51' --end '2026-09-13 18:18:54' --style compact --predicate 'processID == 42177 OR processID == 42180 OR (process == "kernel" AND (eventMessage CONTAINS[c] "42180" OR eventMessage CONTAINS[c] "42177"))'
```

Historical closeout correlation used the equivalent PID/time query for
`40650`/`40651` and `2026-09-13 18:03:22`–`18:03:27`.

## Raw attributable evidence

For the historical signed closeout, unified logging contains:

```text
2026-09-13 18:03:22.375 A StageBSandboxRunner[40650] (libsystem_secinit.dylib) AppSandbox
2026-09-13 18:03:23.008 Df Python[40651] (libsystem_dnssd.dylib) dnssd_clientstub ConnectToServer: connect() failed path:/var/run/mDNSResponder Socket:5 Err:-1 Errno:1 Operation not permitted
2026-09-13 18:03:23.008 E  Python[40651] [com.apple.network:] networkd_settings_read_from_file_locked Sandbox is preventing this process from reading networkd settings file at "/Library/Preferences/com.apple.networkd.plist", please add an exception.
```

For the supplemental run, the kernel reports directly against the actual
Python child PID:

```text
2026-09-13 18:18:51.953 E kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(42180) deny(1) file-read-data /opt/homebrew/etc/openssl@3/openssl.cnf
2026-09-13 18:18:52.638 E kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(42180) deny(1) network-outbound remote:*:443
2026-09-13 18:18:52.638 E kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(42180) deny(1) network-outbound remote:*:56865
2026-09-13 18:18:52.638 E kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(42180) deny(1) network-outbound remote:*:53
2026-09-13 18:18:52.638 E kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(42180) deny(1) network-outbound remote:*:56866
2026-09-13 18:18:52.638 E kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(42180) deny(1) network-outbound /private/var/run/mDNSResponder
2026-09-13 18:18:52.638 Df Python[42180] (libsystem_dnssd.dylib) dnssd_clientstub ConnectToServer() ... Errno:1 Operation not permitted
2026-09-13 18:18:52.638 E kernel [com.apple.sandbox.reporting:violation] Sandbox: Python(42180) deny(1) file-read-data /Library/Preferences/com.apple.networkd.plist
2026-09-13 18:18:52.639 E Python[42180] [com.apple.network:] networkd_settings_read_from_file_locked Sandbox is preventing this process from reading networkd settings file ...
```

The exact OS predicate `(processID == ... OR kernel eventMessage contains the
PID)` works and yields PID-correlated kernel records. A broad predicate over
`eventMessage`, `category`, and sandbox-related processes also works, but it
returns unrelated system denials; process/PID correlation is required.

Host DNS-only control, with no TCP connection or payload, succeeded:

```text
/usr/bin/dscacheutil -q host -a name api.openai.com
name: api.openai.com
ipv4: 162.159.140.245, 172.66.0.243
ipv6: 2a06:98c1:58::f3, 2606:4700:7::f3
```

This control is only resolver evidence; it is not a provider request.

## Interpretation / H1 status

The kernel definitely records App Sandbox denials for the signed child and
identifies the child as `Python(42180)` (and the historical child as
`Python[40651]`). It records denial of the mDNSResponder IPC path and a
networkd settings read, plus generic network-outbound denials. However, the
network records are generic (`remote:*:443`, `remote:*:53`, and mDNSResponder)
and carry no probe name, hostname, or operation sequence. The five probes run
sequentially in one child, with the provider item last, but unified logging
does not provide a deterministic boundary between the earlier numeric
remote/DNS/proxy operations and the provider hostname operation.

Therefore H1 (`APP_SANDBOX_DENIES_PROVIDER_NAME_PATH_BUT_PYTHON_SURFACES_DNS_ERROR`)
is **NOT ESTABLISHED**. There is attributable OS denial evidence for the child
network environment and resolver support path, but no directly attributable
provider-hostname denial record. The historical provider result remains
`errno=8` ordinary resolver failure, not `EPERM`/`EACCES`.

The most defensible explanation is that `socket.connect(("api.openai.com", 443))`
enters hostname resolution before a transport connect can be observed. Python
surfaces the resolver failure; the OS logs show resolver-support denials, but
not a hostname-specific network denial. No evidence demonstrates that the
provider transport `connect` syscall was reached. The numeric remote probe
does not have this preceding resolution stage.

## H2/H3 and smallest evidence conclusion

H2 (`NAME_RESOLUTION_FAILS_WITHOUT_ATTRIBUTABLE_SANDBOX_DENIAL`) is the best
supported diagnostic conclusion, with the qualification that OS logs do show
resolver-support denials that are not attributable to the literal hostname
probe. A DNS-independent numeric transport attempt can produce directly
attributable child network denial, but this OS lane did not relabel or accept
such a method.

H3 (`PER_PROVIDER_DIRECT_DENIAL_REQUIREMENT_IS_REDUNDANT_OR_MIS-SPECIFIED`)
is **not decided here**. Existing DNS/UDP and numeric remote denials support a
composite no-egress inference, but they do not directly observe the hostname
resolution-to-transport path. Any acceptance of composite or provider-intent
numeric evidence requires a separate architecture/contract review.

## Lane handoff

status=REVIEW_COMPLETE  
lane=os-diagnostics  
base_sha=fbc560f50e2d4a53eda381fa3df90a9475764512  
head_sha=PENDING_COMMIT  
memo_path=docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/lanes/os-diagnostics.md  
changed_paths=docs/agent-runs/run-20260913-stage-b-provider-probe-diagnostic/lanes/os-diagnostics.md  
verdict=H1_NOT_ESTABLISHED; PID_CORRELATED_CHILD_DENIALS_OBSERVED_BUT_PROVIDER_HOSTNAME_NOT_ATTRIBUTABLE; H2_BEST_SUPPORTED  
blockers=none_for_review_lane
