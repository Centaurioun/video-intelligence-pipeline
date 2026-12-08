# R169 W06 isolation preflight

**Disposition:** `BLOCKED_W06_ISOLATION_PREFLIGHT`

**Historical root cause:** `NOT_ESTABLISHED`; **Persistent modifications:** `NOT_OBSERVED`.

This is a documentation-only preflight. VIPDesktop and Bridge were not
launched. No existing process was attached to or inspected, and no host
collection database or process inventory was read. No system security setting,
product source, or dependency was changed or acquired.

## Worktree and permitted test evidence

The task worktree was verified on branch
`codex/vip07-r169-w06-isolation-preflight-20261208`, clean at
`3c98f229f959f83a194f55bab2c2329398fbef55` (tree
`e851118762765c13f00bc60fe985c8c7bd66494b`, parent
`baf7babc22fc514f0560bf00eade78a5638675f6`).

The inspected test bodies are in
`apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`:

* `testLaunchConfigurationBindsStoreRecoveryAndExcludesAmbientAuthority`
  checks the collections database derives from the chosen index root and that
  synthetic recovery and ambient trust/activation/HOME values are not forwarded.
* `testLaunchConfigurationBindsHybridAndVideoConfigsWithoutAmbientForwarding`
  checks trusted hybrid/video paths are explicit arguments and ambient config
  environment values are excluded.
* `testStartupSettingsCarryFullQualifiedTrustContextWithoutAmbientOverride`
  checks source manifests, attestation digest, inventory root, hybrid/video
  paths, and ambient-override rejection.

`swift` resolved first to a separate Swiftly toolchain and failed against the
installed SDK (`unknown argument: -target-arch-variant`). The Xcode-bundled
`xcrun swift` was already available, so the same three-test filter was rerun
with isolated HOME, TMPDIR, module-cache, clang-cache, and SwiftPM scratch paths
under `/tmp`. Result: **3 tests passed, 0 failures**. Package.swift declares no
external package dependencies. The full test suite was not run.

## Existing launch and attachment paths

`apps/macos/VIPDesktop/build_app.sh` builds the Swift package executable and
assembles `VIPDesktop.app` with the repository Info.plist. The ordinary native
GUI launch mechanism is LaunchServices, for example `open -n <app-bundle>`.
That mechanism does not establish that an independently supplied Seatbelt
profile constrains the launched process. A direct executable invocation under
`sandbox-exec` would be a different, unverified GUI startup path. The app source
starts Bridge through Foundation `Process`; its child inherits a macOS sandbox
according to the local `sandbox(7)` manual, but that does not make the parent
process itself constrained.

The currently available GUI control surface is the Codex computer-use CUA API:
select the running app by its name/bundle identity and operate its visible UI.
No CUA app selection or attachment was attempted because no app was launched.
The built app identity in `Resources/Info.plist` is
`org.centaurioun.vip.local-discovery` (display name `VIP Local Discovery`).

`/usr/bin/sandbox-exec` is present. Its local manual labels it **deprecated**.
A disposable profile allowing reads and writes only beneath one synthetic
`allowed/` directory was exercised against `/usr/bin/touch`. The allowed write
was denied with `Operation not permitted`; therefore this test did not establish
that this wrapper/profile can selectively permit the proposed synthetic root.
No application process was involved. The available control cannot presently be
relied on to contain VIPDesktop. `/usr/bin/fs_usage` is also available; its
local manual says filesystem tracing requires root and can be limited to
process IDs or command names. It observes operations but does not prevent
writes. A process-specific capture covering all application startup operations
without enumerating other processes was not validated under this preflight's
scope, so it does not establish the missing write boundary here.

## Synthetic-only configuration plan

For a later bounded probe, allocate a fresh root such as
`/tmp/vip-w06-<random>/` and create all subdirectories before launch. Treat that
entire root as the only synthetic writable root, and do not reuse a previous
run. Planned values (the concrete random root must be recorded before launch):

| Setting | Explicit value |
| --- | --- |
| App bundle | `<root>/app/VIPDesktop.app` |
| Executable | `<root>/app/VIPDesktop.app/Contents/MacOS/VIPDesktop` |
| Bundle identifier | `org.centaurioun.vip.local-discovery` |
| Synthetic project root | repository checkout path, read-only for the probe |
| Synthetic manifest | `<root>/fixtures/manifest.json` |
| Index root | `<root>/index` |
| Collections database | `<root>/index/collections.sqlite3` |
| Preview cache | `<root>/index/preview-cache` |
| Playback policy | `<root>/index/source-playback-policy.json` |
| Model profile | empty; launch configuration selects the fake embedder |
| HOME | `<root>/home` |
| TMPDIR | `<root>/tmp` |
| App caches/support/preferences/logs | explicitly redirected under `<root>/home/Library/{Caches,Application Support,Preferences,Logs}` where the app/OS honors HOME |
| PATH | `/usr/bin:/bin:/usr/sbin:/sbin` |
| LANG / LC_ALL | explicit `en_US.UTF-8` |
| Python executable | an exact already-existing project interpreter path, verified before release; never resolve via ambient PATH |
| Source inputs | generated synthetic fixtures under `<root>/fixtures`; no archive/host paths |

The app's Bridge configuration derives DB, preview-cache, and playback-policy
paths from `indexRoot` (`VIPDesktopApp.swift`). The launch-configuration code
retains PATH/TMPDIR/LANG/LC_ALL only when present in the parent environment and
does not set HOME. Therefore the later probe must use a deliberately minimal
parent environment, then set these four values explicitly and verify the
resolved `BridgeLaunchConfiguration` before starting anything. No inherited
host defaults are acceptable. The three passing tests support these
configuration claims; they do not establish that the GUI app or Bridge is
contained at runtime.

## Candidate next-step procedure (not authorized for execution by this receipt)

After the missing containment control is resolved and a new release is given:

1. Choose a fresh `/tmp/vip-w06-<random>/` root and construct only synthetic
   fixtures there. Build the app with Xcode's existing toolchain into an
   isolated SwiftPM scratch directory, assemble its bundle beneath `<root>/app`
   using the repository Info.plist, and record the executable SHA-256 and bundle
   identifier. Do not use `build_app.sh` unchanged because it writes the package
   `.build` directory in the checkout.
2. Set `HOME`, `TMPDIR`, `PATH`, `LANG`, and `LC_ALL` explicitly to the planned
   values. Use the resolved configuration only after verifying all app,
   Bridge, DB, index, preview, playback-policy, cache, and temporary paths are
   beneath `<root>` and every input is synthetic.
3. Launch the exact `<root>/app/VIPDesktop.app/Contents/MacOS/VIPDesktop`
   executable under the verified containment wrapper/profile. Do not use plain
   LaunchServices `open -n` unless the approved containment control proves that
   it constrains the resulting application process. Attach via CUA by the
   observed running app identity and inspect only the synthetic UI journey.
4. Accept only if the process remains alive for the bounded probe, the UI shows
   the synthetic collection/search state, Bridge is the expected child of that
   launched app, and the OS control denies attempted writes outside `<root>`.
   A pre/post checksum comparison of temp files is not evidence that no writes
   occurred elsewhere. Capture control-denial evidence and app/child identities
   from the launched test session only.
5. Use a hard wall-clock timeout of 60 seconds. Terminate only the exact launched
   app process and its recorded Bridge child by process handle/PID; do not use a
   broad name-based kill. Confirm those recorded PIDs have exited.

## Blocker and smallest closure

No currently evidenced available control both permits writes in the designated
synthetic root and prevents application-owned writes outside it. The available
`sandbox-exec` command is deprecated and the bounded profile probe failed even
its allowed-write check. LaunchServices does not supply this missing guarantee,
and checksums of temporary files cannot prove global absence of writes.

**Smallest proposed closure:** provide or enable an already approved macOS
containment mechanism whose policy allows writes only below the chosen synthetic
root and whose enforcement can be independently observed for the launched app
and inherited Bridge child. Validate that control with a disposable
allow-inside/deny-outside file-write probe first. Then rerun this preflight (or
issue a narrowly scoped follow-on release). Until that control is evidenced,
the required result is `BLOCKED_W06_ISOLATION_PREFLIGHT`.
