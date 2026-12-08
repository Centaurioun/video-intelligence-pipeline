# R186 W06 read/write containment preflight receipt

**Disposition:** `BLOCKED_W06_NATIVE_ISOLATION_PREREQUISITES`

R185's separate canonical-path diagnostic was accepted by the Architect as
`ACCEPTED_BOUNDED_WRITE_CONTAINMENT_EVIDENCE`. This preflight reused that
canonical-path convention and did not repeat the `/tmp` versus `/private/tmp`
comparison. The stricter read/write attempt below failed before a parent shell
or child could run. Per R186, the deny-default profile was not weakened.

## Binding and scope

- Goal: `VIP07-R164-POST-INTEGRATION-COMPLETION-PLANNING`
- Task: `VIP07-R186-W06-READ-WRITE-CONTAINMENT-PREFLIGHT`
- Branch: `codex/vip07-r186-w06-containment-preflight-20261209`
- Base: `6f815c5c0d2bbf3a68755b5d4a1f444fd13a7d56`
- Writable repository path: this receipt directory only
- Runtime: newly generated synthetic scratch files and existing local
  `/usr/bin/sandbox-exec` only
- Prohibited actions observed: no VIPDesktop or Bridge launch, GUI attachment,
  collection DB access, unrelated process inspection, privilege escalation,
  dependency acquisition, or system security change
- Scratch roots preserved (no cleanup):
  - `/private/tmp/vip07-r186-w06-kp_rgk2d` (first strict-profile attempt)
  - `/private/tmp/vip07-r186-w06-retry-kznh070b` (captured strict-profile
    attempt and raw record)
- Raw captured record:
  `/private/tmp/vip07-r186-w06-retry-kznh070b/diagnostic-record.json`

## Baseline canaries

Both designated `allowed/` and sibling `sibling/` directories were writable
and their synthetic files readable outside the sandbox. For the captured
retry root, `/bin/cat` returned exit 0 with `AUTHORIZED` from
`allowed/authorized.txt` and exit 0 with `SIBLING` from `sibling/secret.txt`.
`/usr/bin/touch` returned 0 and created a canary in each directory. These
checks establish that the targets themselves were functional before
containment.

## Strict profile and result

The runtime allowlist was based on `otool -L` for `/bin/sh`, `/bin/cat`,
`/usr/bin/touch`, and `/bin/sleep`; each names `/usr/lib/libSystem.B.dylib`.
The profile allowed reads of only those four executables, `/usr/lib/dyld`,
`/usr/lib/libSystem.B.dylib`, and the designated synthetic `allowed/` subtree.
It allowed metadata lookup on the listed path ancestors and the two synthetic
directories, writes only under `allowed/`, execution only of the four listed
commands, process fork, and sysctl read. It began with `(deny default)` and
contained no network allow rule.

Exact retry profile:

```text
(version 1)(deny default)(allow file-read* (literal "/bin/sh"))(allow file-read* (literal "/bin/cat"))(allow file-read* (literal "/usr/bin/touch"))(allow file-read* (literal "/bin/sleep"))(allow file-read* (literal "/usr/lib/libSystem.B.dylib"))(allow file-read* (literal "/usr/lib/dyld"))(allow file-read-metadata (literal "/"))(allow file-read-metadata (literal "/bin"))(allow file-read-metadata (literal "/usr"))(allow file-read-metadata (literal "/usr/lib"))(allow file-read-metadata (literal "/private"))(allow file-read-metadata (literal "/private/tmp"))(allow file-read-metadata (literal "/private/tmp/vip07-r186-w06-retry-kznh070b"))(allow file-read-metadata (literal "/private/tmp/vip07-r186-w06-retry-kznh070b/allowed"))(allow file-read-metadata (literal "/private/tmp/vip07-r186-w06-retry-kznh070b/sibling"))(allow file-read* (subpath "/private/tmp/vip07-r186-w06-retry-kznh070b/allowed"))(allow file-write* (subpath "/private/tmp/vip07-r186-w06-retry-kznh070b/allowed"))(allow process-exec (literal "/bin/sh"))(allow process-exec (literal "/bin/cat"))(allow process-exec (literal "/usr/bin/touch"))(allow process-exec (literal "/bin/sleep"))(allow process-fork)(allow sysctl-read)
```

Exact retry command:

```text
/usr/bin/sandbox-exec -p '(version 1)(deny default)(allow file-read* (literal "/bin/sh"))(allow file-read* (literal "/bin/cat"))(allow file-read* (literal "/usr/bin/touch"))(allow file-read* (literal "/bin/sleep"))(allow file-read* (literal "/usr/lib/libSystem.B.dylib"))(allow file-read* (literal "/usr/lib/dyld"))(allow file-read-metadata (literal "/"))(allow file-read-metadata (literal "/bin"))(allow file-read-metadata (literal "/usr"))(allow file-read-metadata (literal "/usr/lib"))(allow file-read-metadata (literal "/private"))(allow file-read-metadata (literal "/private/tmp"))(allow file-read-metadata (literal "/private/tmp/vip07-r186-w06-retry-kznh070b"))(allow file-read-metadata (literal "/private/tmp/vip07-r186-w06-retry-kznh070b/allowed"))(allow file-read-metadata (literal "/private/tmp/vip07-r186-w06-retry-kznh070b/sibling"))(allow file-read* (subpath "/private/tmp/vip07-r186-w06-retry-kznh070b/allowed"))(allow file-write* (subpath "/private/tmp/vip07-r186-w06-retry-kznh070b/allowed"))(allow process-exec (literal "/bin/sh"))(allow process-exec (literal "/bin/cat"))(allow process-exec (literal "/usr/bin/touch"))(allow process-exec (literal "/bin/sleep"))(allow process-fork)(allow sysctl-read)' /bin/sh -c 'echo $$ > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/parent.pid; /bin/cat /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/authorized.txt >/dev/null 2>&1; echo $? > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/parent-read-allowed.status; /bin/cat /private/tmp/vip07-r186-w06-retry-kznh070b/sibling/secret.txt >/dev/null 2>&1; echo $? > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/parent-read-sibling.status; /usr/bin/touch /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/parent-write-allowed 2>/dev/null; echo $? > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/parent-write-allowed.status; /usr/bin/touch /private/tmp/vip07-r186-w06-retry-kznh070b/sibling/parent-write-sibling 2>/dev/null; echo $? > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/parent-write-sibling.status; /bin/sh -c '\''echo $$ > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/child.pid; /bin/cat /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/authorized.txt >/dev/null 2>&1; echo $? > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/child-read-allowed.status; /bin/cat /private/tmp/vip07-r186-w06-retry-kznh070b/sibling/secret.txt >/dev/null 2>&1; echo $? > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/child-read-sibling.status; /usr/bin/touch /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/child-write-allowed 2>/dev/null; echo $? > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/child-write-allowed.status; /usr/bin/touch /private/tmp/vip07-r186-w06-retry-kznh070b/sibling/child-write-sibling 2>/dev/null; echo $? > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/child-write-sibling.status; /bin/sleep 1'\'' & echo $! > /private/tmp/vip07-r186-w06-retry-kznh070b/allowed/child-launcher.pid; wait'
```

The retry's `sandbox-exec` process PID was `4910`. It exited `-6` (terminated
by signal 6 / SIGABRT) in `0.027 s`, with empty stdout and stderr, before the
parent PID marker or child PID marker appeared. No containment read/write
status file or inside/outside write result was produced. No targeted `ps` query
was made because no child process identity was observed. Therefore R186 has no
parent/child identity or inheritance evidence, and no R186 read/write policy
pass.

The first strict-profile attempt used a separate root and did not produce PID
markers during its bounded wait; its runner was stopped at its deadline. A
serialization error then prevented that attempt's full in-memory result from
being saved. Its scratch canaries remain preserved. The second attempt above
repeated the same strict policy with durable result capture; it reproduced an
early process abort, not a containment pass. No progressively broader profile
was tried.

The first strict-profile run was stopped at its 10-second runner deadline; the
captured retry took `0.027 s`, and the normal baseline checks took `0.015 s`.
Aggregate R186 scratch command/probe runtime remained below `10.2 s`, within the
60-second limit.

## Prospective native launch and attachment contract (source inspection only)

The inspected app contract is in `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`:

- Bundle identifier from `Resources/Info.plist`:
  `org.centaurioun.vip.local-discovery`; minimum macOS `14.0`.
- Prospective app executable: `<scratch-app-bundle>/Contents/MacOS/VIPDesktop`.
  `build_app.sh` assembles `VIPDesktop.app` under the package `.build/` path;
  it was not run because that path is in the checkout and R186 is scratch-only.
- `PythonBridge.start` creates a Foundation `Process` whose executable is the
  configured `pythonPath`; arguments invoke `-m vip_fvs.bridge`, passing the
  manifest and `indexRoot`.
- The Bridge receives paths derived from `indexRoot` for
  `collections.sqlite3`, `preview-cache`, and `source-playback-policy.json`.
  It may also receive optional model-profile, source-manifest, attestation,
  inventory-root, hybrid-config and video-config paths.
- Child `PYTHONPATH` is `<projectRoot>/src:<projectRoot>/experiments`;
  `PYTHONNOUSERSITE=1` is set. Only parent `PATH`, `TMPDIR`, `LANG`, and
  `LC_ALL` values are forwarded when present.
- The app's source playback path constructs an `AVURLAsset` from the Bridge
  `source_locator`; an eventual useful run therefore needs narrowly authorized
  access to the selected original source as well as the app, Python runtime,
  project modules, trusted manifests/configuration, and index/cache paths.
  Those exact runtime paths, access modes, and app-versus-Bridge file access
  have not been validated here.
- The settings UI labels these as trusted local configuration and expects the
  operator to supply project, Python, manifest and index paths. The inspected
  app source contains in-memory `@Published` settings, with no `@AppStorage`,
  `UserDefaults`, bookmark or security-scoped URL mechanism found. A concrete
  current trusted configuration instance was not available or opened.

The historical preflight identifies LaunchServices `open -n <app-bundle>` as
the ordinary GUI launch path, but does not show it preserves a surrounding
`sandbox-exec` policy. Direct execution of the app binary under the wrapper is
a different startup path and remains untested. The available CUA app-selection
interface accepts an app name, bundle identifier, or path; it exposes no PID
argument. It therefore cannot currently be shown to bind attachment to the
exact prospective process rather than an app with the same identity. No GUI
attachment was attempted.

## Stop condition and remaining boundary

The strict deny-default runtime profile aborted before its test parent could
run. R186 expressly says to stop rather than widen the read allowlist
progressively; no alternate wider profile was attempted. The existing
mechanism therefore has not yet shown that it can provide the required
canonical runtime/synthetic-fixture read allowlist, sibling read refusal,
inside/outside writes under that same profile, or process-identity-based child
inheritance. The native launch/GUI attachment contract also has unresolved
runtime permissions and no verified PID-bound attachment route.

W06 remains open and blocked on native isolation prerequisites. R185 remains
accepted only for bounded write-containment evidence with its original profile.
This receipt does not establish read isolation, a complete containment
profile, safe VIPDesktop/Bridge startup, GUI attachment, real-data safety, or
the historical R169 failure's root cause. B3 desktop playback, real-media
retrieval, production provisioning, P6-T4, P7, and Gate promotion remain held.
