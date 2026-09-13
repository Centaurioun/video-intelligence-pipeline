# Apple-security lane memo

## Preflight tuple

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/run-20260913-macos-native-transition-codex/apple-security
branch=agent/run-20260913-macos-native-transition-codex/apple-security
base_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
head_sha=805e1e555185c3bde97e7a2cfe2b8efd31718465
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-macos-native-transition-codex/lanes/apple-security.md
```

## Run identity

- Run/lane: `run-20260913-macos-native-transition-codex/apple-security`
- Assigned task: assess Cycle 4 execution-boundary/security proportionality for native CLI versus signed App Sandbox/helper and other supported mechanisms, with official Apple documentation first.
- Effective model/reasoning: `gpt-5.6-luna` / `medium`.

## Evidence and findings

### Official Apple evidence

- [Configuring the macOS App Sandbox](https://developer.apple.com/documentation/xcode/configuring-the-macos-app-sandbox) describes App Sandbox as a kernel-enforced restriction on file system, network, and other resources, with access granted by entitlements. It explicitly lists `com.apple.security.network.client` as the outgoing-connection entitlement and distinguishes user-selected file access from the app container.
- [The network client entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.client) says the entitlement permits outgoing connections. Its important limitation is explicit: for TCP it restricts connection initiation, not data flow; outgoing and incoming connections can both send and receive data. Thus an entitlement setting is a control input, not proof of zero transmitted bytes.
- [Accessing files from the macOS App Sandbox](https://developer.apple.com/documentation/security/accessing-files-from-the-macos-app-sandbox) documents security-scoped bookmarks and passing bookmark data to another process such as a launch agent or XPC service. This is the supported path for user-selected input, but it introduces scope/grant lifecycle and balanced start/stop obligations.
- [Protecting user data with App Sandbox](https://developer.apple.com/documentation/security/protecting-user-data-with-app-sandbox) states that an embedded command-line tool must inherit the containing app's sandbox. [App Sandbox](https://developer.apple.com/documentation/security/app-sandbox) exposes “Embedding a command-line tool in a sandboxed app” as the supported helper pattern.
- [Service Management](https://developer.apple.com/documentation/servicemanagement) documents LoginItems, LaunchAgents, and LaunchDaemons as supported helper mechanisms. It also makes clear that a LaunchDaemon is a separate system-context process and communicates through IPC; it is not a simple strengthening of an in-process/child CLI boundary.

### Boundary comparison

| Option | What it can establish | Main gap for this Gate-0 boundary | Recommendation |
|---|---|---|---|
| Unsandboxed native CLI | Deterministic argv, environment, input/output paths, hashes, and provenance when wrapped by a controller | No OS-enforced read/write or network boundary; a clean run is not no-egress evidence | Suitable only as a local development/diagnostic wrapper, never as the security proof for real Gate-0 execution |
| Signed App Sandbox app + embedded helper | Kernel-enforced entitlement boundary; embedded CLI inherits the app sandbox; container/user-selected file access and helper signing are supported | Must package/sign every executable and native dependency; security-scoped access and runtime child behavior need validation; absent `network.client` is not a measured zero-byte proof; dynamic runtime/cache behavior may exceed a minimal contract | Plausible macOS product architecture, but a separate design/validation task, not a drop-in replacement for the frozen Linux `bwrap` contract |
| Signed app + SMAppService/launch agent | Supported lifecycle and helper registration under the signed bundle | More lifecycle/IPC/identity surface; a LaunchDaemon may run in system context and is disproportionate for a local, one-shot Gate-0 worker | Reserve for a product requirement that actually needs persistence or privilege; do not use to paper over missing runtime evidence |
| Virtualization.framework or equivalent VM boundary | A stronger host/kernel separation and a place to reproduce a Linux-style execution contract | Provisioning, image integrity, resource measurement, and I/O/egress policy are substantial new work; no current evidence it is ready | Possible later host strategy, but not authorized or needed for this Cycle-4 review |

### Security conclusions

1. **Proportional boundary:** the frozen Gate-0 contract names literal Linux `/usr/bin/bwrap`, read-only source/input mounts, output-only writable mount, `--clearenv`, `--unshare-net`, fixed Python, and a child sentinel. A macOS native CLI cannot satisfy that contract by itself. App Sandbox is a supported macOS mechanism, but substituting it would be an architecture revision requiring a new contract and host/runtime evidence.
2. **Outbound denial versus no-egress evidence:** an App Sandbox entitlement configuration can deny an attempted class of operation, but it does not by itself establish `transmitted_bytes=0`, absence of DNS/proxy/loopback attempts, or absence of data flow over an already-open TCP connection. The required evidence remains an observed child-process test with the actual runtime, destination classes, attempted/transmitted byte accounting, and retained `EGRESS_BLOCKED` records. Current macOS planning-host evidence is `NOT_OBSERVED` for that runtime proof.
3. **Source immutability:** App Sandbox can restrict the worker to read-only user-selected/bookmarked sources and a separate writable output/container location, but entitlements do not create the repository's provenance contract. The controller must still record source occurrence/revision/content digests, exact run/attempt/config/tool identity, output digests, and policy decision; helper access must be scoped and released. No source may be rewritten, canonicalized, deleted, or demoted because of a match.
4. **Provenance/cache/environment/output discipline:** the least-risk macOS shape would be a signed app that passes a narrowly scoped, read-only security-scoped bookmark to an embedded helper, gives the helper a freshly created output directory, uses a fixed environment/argv, and stores model/runtime/cache bytes under explicitly inventoried read-only locations (or records them as outputs). Any writable cache must be in the declared output/container area and included in the run manifest. “Runs in the app container” is not sufficient provenance or retention evidence.
5. **App Sandbox and child/runtime/model feasibility:** Apple supports an embedded command-line helper that inherits the containing sandbox, so the mechanism can host a child process in principle. Clean operation is conditional: each executable and nested native library must be correctly packaged/signed, the helper must use the inherited entitlement shape, user-selected sources require security-scoped access, and the model runtime must resolve all libraries/model/cache paths inside allowed locations. No such runtime/model child smoke has been performed here; feasibility is therefore `NOT_OBSERVED`, not `READY`.
6. **Why `sandbox-exec` is excluded:** it is a deprecated, legacy profile launcher rather than the supported App Sandbox app/helper model, and it does not provide a durable contract for this project’s signed-bundle, helper inheritance, provenance, or runtime packaging requirements. It is also not an acceptable substitute for the frozen Linux `bwrap` boundary. A future macOS design should use documented App Sandbox/helper or VM mechanisms, not rely on deprecated `sandbox-exec` behavior.

### Cycle-4 disposition

**PASS WITH BOUNDARY LIMITATION.** The security argument is proportionate only if the native macOS path is classified as an unvalidated development/host option and the current Gate-0 execution claim remains tied to the frozen Linux boundary. Do not claim that App Sandbox or an unsandboxed CLI has established no-egress runtime evidence. A macOS transition would require an explicit contract revision, signed artifact inventory, entitlement/helper design, source-bookmark policy, child/runtime/model smoke, observed egress denial tests, and updated verifier/receipt—not implementation in this lane.

## Commands/checks

- Preflight: `git status --short --branch`; `git rev-parse HEAD`; `git show -s --format='%H%n%P%n%s' HEAD`.
- Repository evidence search: targeted `rg` over `docs/INDEX.md`, current-state handoff, canonical contracts, implementation specification, and cycle/refinement documents for execution boundary, sandbox, egress, provenance, and source-preservation obligations.
- Official documentation lookup: Apple Developer Documentation pages linked above (App Sandbox, network client entitlement, security-scoped files/bookmarks, embedded command-line tools, and Service Management).
- No app implementation, installation, model/media execution, provider/network execution, or external repository ingestion performed.

## Candidate files changed

Only this lane memo.

## Blockers and verdict

- Unobserved: actual macOS signed helper/runtime/model smoke, child inheritance, filesystem/cache behavior, and measured network denial/no-egress bytes.
- **Verdict:** `PASS WITH BOUNDARY LIMITATION`; retain Linux `bwrap` as the current Gate-0 security boundary and treat macOS native/App Sandbox options as future, separately authorized architecture work.
