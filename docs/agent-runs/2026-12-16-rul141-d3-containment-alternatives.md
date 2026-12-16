# VIP-RUL-141 Track B — D3 macOS/MPS containment decision

**Status:** `DESIGN_ONLY / HOST_CAPABILITIES_NOT_OBSERVED / D3_HELD`  
**Design base:** `9be8dfe6eb1f2346290d889a79c28e45b3fb9d45`  
**Scope:** Static project evidence plus current official Apple documentation. No host inspection, launch, probe, test, model/runtime execution, media access, entitlement/security change, VM/user provisioning, or implementation.

## Decision

The smallest plausible host route is a purpose-built, signed sandboxed app/helper pair, with the Python Bridge launched as a sandbox-inheriting child, no outgoing-client entitlement, app-container-only writes, a read-only model/source grant if needed, and an attempt-private fixed-capacity scratch volume. This is only a proposal: the current VIP app and external Python runtime are not shown to satisfy this design, and none of these controls has been qualified for the current MPS candidate.

A dedicated macOS VM with no virtual network device and no host-shared writable paths is the stronger containment alternative. Apple documents macOS guests and Metal-accelerated paravirtualized graphics, but whether this specific runtime can use MPS in such a guest is `NOT_OBSERVED`. VM creation, image preparation, GPU compatibility testing, and configuration require separate Owner authorization. The previous `sandbox-exec` probe is not a reusable route: the historic record says a restrictive profile blocked even `/usr/bin/true`, so it does not evidence egress denial.

**Recommendation:** decide whether to authorize a bounded, inert feasibility study of (A) the signed app-sandbox helper design or (B) the no-network macOS VM design. If local MPS cannot be established without relaxing the selected boundary, stop and return for a new decision. Do not implement a general sandbox or infer D3 readiness from this design packet.

## Alternatives

| Mechanism | Enforcement and MPS fit | Required authority and unresolved facts | Disposition |
|---|---|---|---|
| macOS App Sandbox, inherited helper | A signed app with an App Sandbox profile is a candidate kernel-enforced file/resource boundary. Omitting the outgoing-client entitlement means the app does not declare that entitlement; it does not by itself prove complete egress denial for this candidate or all child behavior. Apple documents sandbox inheritance for child processes and a signed helper workflow. The Bridge would need a compatible launch path and inherited sandbox. GPU/MPS compatibility under the final entitlement set is `NOT_OBSERVED`. | Requires changing/re-signing app and helper entitlements, selecting an allowed runtime placement, and testing the exact child plus Metal/MPS path. The RUL-129 decision packet summarizes the historical RUL-122 finding that the inspected app was ad hoc signed without `com.apple.security.app-sandbox`; this candidate does not contain the underlying RUL-122 qualification packet, so the historical summary is not revalidated here. | Best host-process candidate if compatibility holds. Current status `NOT_ESTABLISHED`; egress denial remains `NOT_OBSERVED`. |
| App container + fixed-capacity scratch image | App Sandbox confines writes to allowed locations. A separately sized mounted image can impose a filesystem capacity ceiling for scratch; use a fixed-capacity image and keep its backing file inside the app container. Sparse image formats grow with written content, so host free-space behavior and image capacity must be checked separately. | Requires image creation/mount lifecycle, sandbox path verification, capacity exhaustion test, and proof the Bridge cannot write scratch elsewhere. No current attempt-private quota is evidenced. | Candidate building block, not a proven quota. |
| Network Extension content filter | System network content filter can allow or block flows in the network stack. It is not a narrow per-attempt boundary by default and requires the applicable Network Extension capability and filter configuration. | Apple capability/entitlement eligibility and host configuration are `NOT_OBSERVED`; it adds a system-level network component beyond this task. | Reject for this bounded pilot unless a separate Owner decision selects it. |
| PF / host firewall rules | Host firewall rules can filter selected network traffic, but project evidence does not establish a candidate-bound process identity policy, complete loopback/DNS/socket denial, or a rule lifecycle tied to this attempt. | Typically requires privileged host policy changes and broad configuration. Host status `NOT_OBSERVED`; security-setting changes are unauthorized. | Not selected. |
| Dedicated macOS VM, no network device | Guest boundary can omit virtual network and socket devices and avoid shared writable host paths. Stopping the VM ends guest processes. Apple’s Virtualization and ParavirtualizedGraphics frameworks describe macOS guests and Metal-accelerated graphics, but MPS for this exact EG2 runtime remains `NOT_OBSERVED`. | Requires VM entitlement, a disposable guest, image provisioning, no network/shared-write devices, and a separate authorized MPS feasibility check. These operations are not authorized here. | Strongest isolation option if MPS works; higher setup cost and unverified compatibility. |
| Process group/session plus supervisor deadline | Existing `PilotAttemptRunner` provides attempt/deadline/process-group cleanup on timeout; `LocalV2ServingSupervisor` owns its direct child/session. Neither alone proves descendant-empty on normal completion or prevents a descendant from creating a new session. | Require one outer deadline owner, bounded kill/reap, and an explicit group-empty check before success; descendants escaping the process group remain a residual unless the app sandbox or VM is the outer boundary. | Reuse as lifecycle control inside either candidate; not an isolation boundary by itself. |

## Evidence and verification proposal

Project evidence is in `docs/agent-runs/2026-12-16-rul140-concrete-readiness-design.md`, `docs/agent-runs/2026-12-16-rul138-track-b-d3-readiness.md`, `docs/agent-runs/2026-12-16-rul129-discovery-first-decision-packet.md` (historical RUL-122 summary only), `src/vip_fvs/pilot_execution.py`, `src/vip_fvs/local_v2_session.py`, and `src/vip_fvs/eg2_runtime.py`.

After a separate Owner authorization, a minimal inert qualification would bind exact signed app/helper/runtime identities; inspect declared entitlements and inherited child boundary; demonstrate denied outbound and unauthorized filesystem access using inert targets; verify a write succeeds only within the attempt scratch image and fails at the configured capacity; exercise a short-lived child plus descendant, deadline kill/reap, and group-empty success check; then verify the unchanged MPS capability using only an authorized synthetic probe. Any unexpected network reachability, write escape, image overrun, surviving process, MPS fallback, or missing identity evidence aborts. This protocol is proposed only and has not run.

The VM alternative would first require confirmation that the selected VZ configuration exposes no network or host-writable sharing devices; then verify the guest process tree ends when the VM stops and the bounded writable image returns the expected capacity error. Only after that boundary is established would a separate synthetic MPS compatibility check be meaningful.

## Minimum Owner decision

Select one next design path: `APP_SANDBOX_HELPER` or `NO_NETWORK_MACOS_VM`, or keep both held. If authorizing an inert feasibility study, separately name the exact app/runtime artifact identities and approve only the selected isolated test setup and synthetic checks above. No real media, model inference, provider call, source archive, D2, production, Gate, or host-wide security changes are included. If neither path can preserve MPS while enforcing the boundary, D3 remains `NOT_READY`.

## Official Apple references

- [Configuring the macOS App Sandbox](https://developer.apple.com/documentation/xcode/configuring-the-macos-app-sandbox)
- [Embedding a helper tool in a sandboxed app](https://developer.apple.com/documentation/xcode/embedding-a-helper-tool-in-a-sandboxed-app)
- [Accessing files from the macOS App Sandbox](https://developer.apple.com/documentation/security/accessing-files-from-the-macos-app-sandbox)
- [Content filter providers](https://developer.apple.com/documentation/networkextension/content-filter-providers)
- [Create a disk image using Disk Utility](https://support.apple.com/guide/disk-utility/dskutl11888/mac)
- [Virtualization framework](https://developer.apple.com/documentation/virtualization)
- [Paravirtualized Graphics](https://developer.apple.com/documentation/paravirtualizedgraphics)
- [Dispatch process event sources](https://developer.apple.com/documentation/dispatch/dispatch_source_create)

No source above was used to infer current host configuration. `RUL-059/RUL-060` remain unresolved and `T10-B1` remains held.
