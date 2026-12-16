# VIP-RUL-142 — P3 remediation and App Sandbox feasibility packet

**Status:** `READY_FOR_ARCHITECT_ADJUDICATION / OWNER_AUTHORIZATION_PACKET_PREPARED`
**Controller:** `01a27cae-eb8f-72b1-901f-f27eb53a39a7`
**Worktree:** `/Users/yusuf/.codex/worktrees/vip-rul141-study-run-orchestrator-20261216/video-intelligence-pipeline`
**Branch:** `codex/vip-rul141-study-run-orchestrator-20261216`
**Pre-work HEAD:** `86413c543041b699f40e96043d0633f7803b608f`
**Pre-work tree:** `130bdba6d014adafd23acd5daa28ccb5f1b2a811`
**RUL-142 product candidate:** `a1df9e4a5c2dcaf58534f0802a5547bda64ae9c5`
**Candidate tree:** `4ff2600b80142308acdee0d99ee8cb1a4244c705`
**Canonical main observed:** `8b726fdb38835b808deddf6a654b22575abb3889`

## Track A — F10 / F11 contract remediation

### F10 — pair provenance binding

`StudyRunSpec.run_id` is required and validated as nonempty text. Every `PairResult` must bind `study_id`, `run_id`, source snapshot digest, corpus manifest digest, its arm's retrieval configuration digest, and model/tool identity. `run_study` rejects missing provenance and each mismatched identity before accepting pair output. A pair from another run is rejected even when query and arm identifiers match.

Tests cover wrong source snapshot, corpus manifest, arm configuration, model/tool identity, study/run identity, and absent provenance. These checks establish equality with the frozen caller-supplied specification; they do **not** authenticate caller claims, source rights, or actual model execution. Digests alone are not authenticity evidence.

**RED/GREEN evidence:** A two-assertion contract check was run against the frozen pre-remediation implementation at `86413c543041b699f40e96043d0633f7803b608f`. Both assertions failed as expected: the old coordinator accepted pairs without execution provenance, and it did not emit a semantic-versus-forced-top-K paired metric. The final implementation's focused suite passes. The chronological pre-implementation test run was `NOT_OBSERVED` in this turn; the red behavior was reproduced against the immutable base after implementation, so this is comparative baseline evidence, not a claim that the first run preceded the source edit.

### F11 — paired sensitivity comparison

Sensitivity results now add `paired_video_by_query_semantic_vs_forced_top_k`, `paired_video_difference_semantic_vs_forced_top_k`, and `paired_semantic_forced_top_k_coverage` at K=5 and K=10. They use the existing adapter's per-query `video_useful_lower`, `video_useful_upper`, and `video_judgment_incomplete` values. The comparison includes only queries with completed semantic and forced-top-K pairs; uncertain bounds are composed as semantic-lower minus forced-upper and semantic-upper minus forced-lower. Coverage states the frozen query count, completed paired queries, and non-evaluable queries.

Primary semantic-vs-MATCHES_ONLY results remain separate and unchanged. No new adapter or estimator behavior, moment-lift claim, or no-match policy was added. The numerical oracle has primary effect `0/2 = 0` and sensitivity effect `1/2 = 1/2`, proving the effects are independently represented.

### Verification and review

- Command: `PYTHONPATH=src:experiments:scripts /Users/yusuf/.codex/task-envs/vip-rul136-pytest/bin/python -m pytest -q tests/vip_fvs/unit/test_retrieval_study_run.py tests/vip_fvs/unit/test_retrieval_study_adapter.py tests/vip_fvs/unit/test_retrieval_adapter.py tests/vip_fvs/unit/test_pilot_retrieval.py tests/vip_fvs/unit/test_source_snapshot_provenance_hardening.py tests/vip_fvs/unit/test_temporal_handles.py`
- Result: exit `0`; `93 passed` across the study-run, study-adapter, and four designated dependency regression suites.
- `git diff --check`: exit `0`.
- Independent review: `READY`; confirmed required run identity, pair provenance checks, sensitivity coverage, bound direction, primary metric isolation, and no adapter changes. Review was read-only.
- Environment: existing Python `3.14.9` task environment; no packages installed.
- Product changes are confined to `src/vip_fvs/retrieval_study_run.py` and `tests/vip_fvs/unit/test_retrieval_study_run.py`.

## Track B — selected inert feasibility route

`APP_SANDBOX_HELPER` remains the selected design. `NO_NETWORK_MACOS_VM` is not selected. This packet describes a future inert study only; no app or Bridge was built, signed, launched, mounted, or probed, and no host setting was changed.

### Scope and known starting evidence

The existing desktop source is `apps/macos/VIPDesktop/` and its Swift package currently has an executable target without a tracked Xcode app project or entitlement file. `BridgeTransport.swift` launches its configured executable through Foundation `Process`. That establishes a candidate process boundary to investigate; it does not establish sandbox inheritance, safe runtime placement, or a qualified launch.

The future study must use a new, isolated qualification-only app/helper pair under `apps/macos/VIPSandboxQualification/`, with bundle ID `org.centaurioun.vip.sandbox-qualification`. It must not build or launch the production VIP app or its Bridge. The test helper is inert and accepts only synthetic fixture requests. The actual Python runtime identity remains `NOT_OBSERVED` until the separate RUL-140-A root authorization is granted and its exact inspection is completed. No runtime root or symlink inspection is included here.

### Exact proposed artifacts and signed entitlements

Create two isolated targets from the then-authorized source revision:

1. `VIPSandboxQualification.app`, bundle ID `org.centaurioun.vip.sandbox-qualification`, fixed test-only SwiftUI/AppKit launcher.
2. `VIPSandboxQualificationBridge`, a separate executable launched with `Process` and sandbox inheritance. It must not import VIP retrieval, model, media, or provider code.

The app entitlement payload is exactly:

```xml
<dict>
  <key>com.apple.security.app-sandbox</key><true/>
  <key>com.apple.security.files.user-selected.read-only</key><true/>
</dict>
```

The helper entitlement payload is exactly:

```xml
<dict>
  <key>com.apple.security.app-sandbox</key><true/>
  <key>com.apple.security.inherit</key><true/>
</dict>
```

Neither target may include outgoing-client, incoming-server, user-selected read/write, broad filesystem, app-group, debugger (`get-task-allow`), or unrelated entitlements. No signing identity is selected by this packet. Before any future run, record the exact Xcode/SDK/compiler versions, signing mode and identity, app/helper bundle IDs, code-signing flags, source commit/tree, entitlements SHA-256, and signed executable SHA-256. Any signing or entitlement deviation aborts pending renewed adjudication.

The app presents a file picker for the exact runtime directory only after RUL-140-A has authorized inspection. It creates a read-only security-scoped bookmark, resolves it, starts access for the required interval, passes the bookmark to its child, and stops access in a guaranteed cleanup path. The child resolves the bookmark and performs read-only identity/stat operations only; it does not execute the runtime interpreter or import packages. A stale bookmark, write access, path escape, unresolved bookmark, or identity mismatch aborts. Persistent bookmark storage is outside this study.

Apple documents sandbox file access and passing URL bookmarks between processes; the actual inheritance and runtime-directory access must still be tested on these exact artifacts. Omitting the outgoing-client entitlement is not treated as proof of total egress denial.

### Disposable state and exact target classes

Use a unique attempt ID `rul142-inert-<UTC timestamp>-<random UUID>`. The only writable locations are:

- the test app's own disposable container state for logs and attempt metadata;
- one attempt-private fixed-capacity read/write disk image stored inside that container, mounted at a unique `VIPRUL142-<attempt-id>` volume label;
- a private test-result directory inside the image.

The proposed image capacity is **256 MiB**. Before launch, record image path, format, declared capacity and image SHA-256. The test fills the image with deterministic synthetic bytes until the filesystem reports capacity exhaustion, then checks that one additional allocation fails and that the image remains within its declared size. The backing image and all test state are deleted only after a verified detach and a separately recorded preservation check. No user files, source media, model/cache directories, project source, system paths, or other volumes are test inputs or write destinations.

Negative write targets are two pre-created sentinel files in attempt-specific directories outside the app container: one under a dedicated `~/Library/Application Support/VIP-RUL142-denied-target/<attempt-id>/` root and one under `/tmp/VIP-RUL142-denied-target-<attempt-id>/`. The unsandboxed test harness creates and hashes these fixture files before launch; the child attempts only an append of a fixed test byte. Each attempt must be denied and sentinel hashes must remain unchanged. If a target cannot be tested safely and deterministically, mark that case `NOT_OBSERVED` and do not claim filesystem confinement.

### Network and process probes

An unsandboxed, test-only parent harness binds listeners before launching the sandboxed app. The child attempts only bounded local probes against those listeners: IPv4 loopback TCP, IPv6 loopback TCP, and loopback UDP on per-attempt ephemeral ports. The parent records whether any connection or datagram arrives. No external hostname, public IP, provider, cloud endpoint, or internet request is used. Any loopback delivery or successful child connection is a failure. Passing these finite probes is evidence only for those targets and this artifact/configuration; it does not prove universal egress denial.

The bridge fixture creates one direct child and one descendant using synthetic work only. One case keeps the descendant in the original process group; a second attempts a new session to expose process-group escape. Record all PIDs, parent IDs, process groups/sessions, start times, exit codes, and bounded wait/kill/reap outcomes. Success requires no surviving descendant after cleanup. If an escaped descendant cannot be safely identified and terminated within the time budget, abort and retain the exact blocker; process-group emptiness alone is insufficient evidence.

### Minimal synthetic Metal/MPS compatibility probe

The qualification app performs one deterministic 2×2 FP32 `MPSMatrixMultiplication` using synthetic in-memory matrices, reads back the output, and compares it with the exact expected matrix. Require a non-nil Metal device/command queue, successful command completion, finite output, and exact expected values within the declared floating-point tolerance. No EG2 model, Python runtime, weights, media, image encoder, retrieval, or model package is loaded. This proves only this small Metal/MPS operation under the tested entitlements, not EG2 or production compatibility.

### Proposed future command sequence and budgets

No command below was run under RUL-142. After explicit Owner approval and exact artifact/build identities, the proposed bounded sequence is:

```sh
xcodebuild -project apps/macos/VIPSandboxQualification/VIPSandboxQualification.xcodeproj \
  -scheme VIPSandboxQualification -configuration Release -destination 'platform=macOS' \
  CODE_SIGN_ENTITLEMENTS=apps/macos/VIPSandboxQualification/App.entitlements \
  build
codesign --verify --strict --deep --verbose=2 <exact-built-app-path>
codesign -d --entitlements :- <exact-built-app-path>
<exact-built-app-path>/Contents/MacOS/VIPSandboxQualification --attempt-id <attempt-id> --inert-only
```

The helper is built and signed as a target of the same Xcode project with `Helper.entitlements`; its identity and entitlements are independently read back before launch. The exact app path and commands are frozen in the signed task receipt after the project exists and before execution. No wildcard paths or command discovered from environment are accepted.

Budgets: one attempt; at most 180 seconds wall time; one app and one helper; at most two descendants; one 256 MiB scratch image; 32 MiB app-container log/result cap; no model/runtime package execution; no external network; no persistent user state. Abort immediately on identity/entitlement mismatch, unexpected network receipt, unauthorized write success, image overflow, unbounded allocation, timeout, crash, surviving process, non-finite/wrong MPS output, attempt-directory escape, or inability to cleanly detach the image.

### Pass / fail / abort contract

`PASS_INERT_FEASIBILITY_ONLY` requires all artifact identities and effective entitlements to match the frozen packet; read-only bookmark access to the authorized runtime root to succeed in app and child; all unauthorized writes and local loopback deliveries to be denied; only the attempt image/container writes to succeed; the image to enforce its capacity ceiling; all descendants to be absent after cleanup; and the synthetic MPS matrix result to match. Preserve full command, signed binary hashes, effective entitlement output, target outcomes, process observations, image capacity/error evidence, MPS output, exit codes, and cleanup record.

Any policy violation, unexpected reachability/write, process survivor, image overrun, identity mismatch, timeout, crash, missing evidence, or cleanup uncertainty is `FAIL` or `ABORT` with no retry in the same attempt. A successful inert study does not qualify the production app, inherited production Bridge, actual Python runtime behavior, EG2 inference, real media, T10-B1, D3, product acceptance, or any Gate.

### Exact Owner authorization request

Request a staged authorization for **one inert App Sandbox helper feasibility study only**:

1. First authorize preparation/build/sign/readback of the isolated qualification-only app/helper pair at the paths and bundle ID above, with only the exact entitlements and signing evidence listed. This stage may not launch either artifact, inspect the protected runtime roots, modify host security settings, mount an image, or access media/models/providers.
2. After both signed artifact hashes and effective entitlement readbacks are returned, require a second explicit Owner authorization for one ≤180-second inert execution using the exact tests, target classes, paths, 256 MiB cap, and abort rules above. If runtime-root testing is desired, the Owner must separately authorize the exact RUL-140-A roots first; otherwise omit runtime-root access entirely.

The request does not include production app/Bridge launch, D2/D3, model execution/acquisition, RUL-130B, T10-B1, system firewall/Network Extension changes, VM/user provisioning, canonical-main changes, Gate promotion, or resolution of RUL-059/RUL-060.

## Current holds and next adjudication

- RUL-140-A: `AWAITING_OWNER_AUTHORIZATION`; runtime identity remains `NOT_OBSERVED`.
- D2 model acquisition and D3 execution: `HELD`.
- RUL-130B real-media pilot: `HELD`.
- Production app/Bridge launch and T10-B1: `HELD`.
- RUL-059/RUL-060: unresolved historical incidents.
- Engineering integration, canonical-main mutation, product acceptance, and Gate promotion: unauthorized.

**Recommended next directive:** adjudicate the RUL-142 P3 code candidate and the staged APP_SANDBOX_HELPER request; separately decide whether to grant the exact RUL-140-A root inspection. Do not begin RUL-142B or a sandbox study without the corresponding explicit Owner authorization.

## References

- RUL-140 readiness design: `docs/agent-runs/2026-12-16-rul140-concrete-readiness-design.md`.
- RUL-141 App Sandbox/VM alternatives: `docs/agent-runs/2026-12-16-rul141-d3-containment-alternatives.md`.
- RUL-129 historical RUL-122 summary: `docs/agent-runs/2026-12-16-rul129-discovery-first-decision-packet.md`.
- [Apple: Accessing files from the macOS App Sandbox](https://developer.apple.com/documentation/security/accessing-files-from-the-macos-app-sandbox).
- [Apple: App Sandbox inheritance (archived guide)](https://developer.apple.com/library/archive/documentation/Miscellaneous/Reference/EntitlementKeyReference/Chapters/EnablingAppSandbox.html).
- [Apple: outgoing network client entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.security.network.client).
