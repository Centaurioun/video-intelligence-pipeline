# VIP-UI04-D6-RUL-122 — bounded design closure packet

**Disposition:** `T10_A_INTEGRATION_VERIFIED / T10_B0_BLOCKED_BY_ARCHITECTURE / BOUNDED_DESIGN_CLOSURE_COMPLETE / B1_HELD`

**Frozen base:** `d6b3639816c06321733467eeaddf783282206258`

**Frozen tree:** `a8120d919b036a14dc58c55f99d6177ab35e66c2`

**Canonical main:** `8b726fdb38835b808deddf6a654b22575abb3889` (observed unchanged)

This packet consolidates two independent read-only closures. It creates no implementation or runtime authority.

## 1. Worker custody and evidence

- **B-A authority adapter:** existing backend worker `01a27a2d-6931-7660-95fc-c35a8fb22af2`, local host, VIP project, GPT-6 Luna / Medium. Preserved clean branch `codex/vip-ui04-d6-t10-a2-binding-check-20261215` at `d7125e33e744302f174c8c883536cafc6c64c0ae` / tree `935576b31cdcfde4ac68411c9d2de904af492dac`; the frozen base is an ancestor and merge-base is its HEAD. Relevant source/test trees match the frozen base. No rebind, edits, tests, subprocess, authority issuance, fixture creation or runtime operation. Terminal/idle; no lease.
- **B-H host isolation:** existing T6 worker `01a278b6-c6b4-7d93-89e0-07d4ea58cdd4`, local host, VIP project, GPT-6 Luna / Medium. Preserved clean branch `codex/vip-ui04-d6-t10-a1-verify-20261215` at `9d60f59e3ab17ae6c10e88eb7c44719491010e71` / tree `62034ffd58429a733f1f62d8885c2bcf088e91d2`; frozen base is a descendant. The native app subtree is byte-identical to the frozen base. No rebind, edits, launches, fixture creation, TCC/settings inspection or ref mutation. Terminal/idle; no lease.

Both workers were independently bound to the named RUL-122 task, returned their outcomes, and remain preserved. No new worker or worktree was created.

## 2. B-A — minimal test-only consuming-child composition

### Reuse existing seams

The existing integration test `tests/vip_fvs/integration/test_bridge_media_presentation_startup.py` demonstrates signed synthetic grant verification through `_load_synthetic_media_presentation_grant_for_test`, then paired configuration/digest, `bridge._build_server(args, media_presentation_authority=verified_authority)`, and a real `BridgeServer`. A later harness can exercise actual `run_stdio(server)` in a child process while keeping all authority issuance inside that child.

Proposed sequence:

1. A test harness pins the explicitly test-only issuer/trust anchor independently of fixture workload and configuration data. It uses the test verifier to validate the signed grant; workload, config digest, file existence, or arbitrary caller data alone must never mint authority.
2. Inside the consuming child, load and verify the synthetic workload using `load_ordinary_v2_prepared_workload` and expected workload and PTS/timebase digests.
3. Check the exact one-entry catalog against the admitted occurrence/source identity and coverage. Obtain the sealed base authority with `_issue_synthetic_fixture_authority_for_test`; verify/bind the synthetic grant with `_load_synthetic_media_presentation_grant_for_test`.
4. Build canonical media config bytes from the verified values, compute the expected config digest separately, call the actual `_build_server(args, media_presentation_authority=verified_authority)`, and pass the resulting server to existing `run_stdio`.
5. Exchange only bounded serialized fixture inputs and request/response lines across the subprocess boundary. Never serialize a sealed authority. Keep ordinary CLI startup unchanged: `bridge.main()` calls `_build_server(args)` without authority and configured media fails closed.

RUL-010 still applies: user permission, integrity validation, source identity, application capability, and independent read/write permissions are distinct. `REAL` authority remains unavailable. No production CLI issuer/provider, new grant purpose, authority framework, daemon, or custom IPC is proposed.

### Fixture and commitments

Use one synthetic inventory occurrence, one source-native window, one catalog entry and exactly 18 distinct physical PNG samples. Proposed coverage is `[0,18)` at timebase `1/30`, with ordered unique frame IDs and PTS `0…17`. Each locator is rooted under the explicit prepared root. Commit every sample’s frame ID, PTS, decoded-input SHA-256, dimensions and byte length in the workload. Recompute canonical workload and PTS/timebase digests from those exact objects. Independently recompute the one-entry catalog-manifest digest. The issued authority must bind the source/catalog key, all 18 prepared frame IDs, one window fingerprint, separate prepared/cache no-follow root identities (path, device, inode), and startup/completion/terminal/status-snapshot commitments. The config is constructed only after these checks; its canonical digest is integrity binding, not authorization. Expiry remains ≤300 seconds and all current resource and scope bounds remain unchanged.

For read-only qualification, grant only `MEDIA_PRESENTATION_READ`. It may authorize the manifest/summary and derivative-read operations needed by the UI; derivative publication must be denied. Any publication scenario requires the separately authorized publish operation and the contract’s paired read permission when prepared input is consumed. Collection mutation and retention remain separate authority.

### Preventing historical mismatch classes by construction

Construct the workload and catalog once and derive all expected commitments from those same values. Use one fixture-root variable as `index_root`; assert the verifier’s expected output root and generation/revision namespace against that value before building workload records. Do not derive expected paths from a second temp-root variable or mutate the manifest after hashing. The issuer already requires one inventory member, one prepared window and one catalog entry with source/coverage identity and catalog digest agreement. The exact historical failing inputs and attempt logs were not present in the inspected pinned sources, so detailed root causes remain `NOT_OBSERVED`; those attempts must not be replayed.

Negative coverage for a later leased implementation should include: altered workload or PTS digest; catalog occurrence/revision/source/stream mismatch; recomputed-manifest mismatch; wrong expected output root/namespace; altered prepared/cache path or device/inode; mismatched grant issuer/fingerprint/purpose/operation/scope; expiry; read-only grant attempting publication; and fixture issuer presented as REAL authority. Also prove ordinary CLI never invokes the fixture issuer, absent media config preserves ordinary non-media startup, and malformed/partial configured media startup fails before `BridgeServer` construction.

### Candidate later test lease (not active)

If B1 is independently released after isolation is proven, the smallest likely test-only lease is:

- `tests/vip_fvs/integration/test_bridge_media_presentation_startup.py`
- one new uniquely named test harness file only if keeping subprocess composition separate is necessary.

No production source change is needed for this composition if authority stays child-local and the existing builder and stdio path remain usable. Stop and return for a new architecture disposition if Bridge constructor/startup changes, trust machinery expansion, a new grant purpose or any REAL authority becomes necessary. No lease is active now.

## 3. B-H — host isolation result

**Result: `ISOLATION_NOT_ESTABLISHED`.** The current host does not provide an evidenced compliant native qualification environment.

- **Filesystem:** the inspected app bundle is ad-hoc signed and lacks `com.apple.security.app-sandbox`; inspected entitlements only contain `com.apple.security.get-task-allow`. The bundle plist has no sandbox declaration. Configured fixture/index/cache paths are arguments, not OS-enforced access restrictions. Source reference: `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`.
- **Preferences:** mounted `DiscoveryModel` receives `UserDefaults.standard`; `WorkspacePreferenceStore` loads/saves the workspace preference through that object (`VIPDesktopApp.swift:3930-3936`; `WorkspacePresentation.swift:299-317`). The in-memory preference seam exists when no defaults object is supplied, but it alone cannot isolate framework-managed or system-service writes.
- **Child process:** `ProcessBridgeChildController` uses Foundation `Process` with explicit arguments/environment and pipes (`apps/macos/VIPDesktop/Sources/BridgeTransport.swift:199`). Bridge launch config forwards selected `PATH`, `TMPDIR`, `LANG`, `LC_ALL`, and offline variables (`VIPDesktopApp.swift:194-211`). This narrows inherited environment but enforces no filesystem/network/system-service boundary.
- **Network:** offline environment flags are set; no app sandbox or host-level network denial was evidenced. Network isolation is not established.
- **Contacts/system services:** app source and plist declare no Contacts capability. Preserved RUL-120 XCTest output contains CoreData connection attempts to `com.apple.contactsd.persistence` and the user AddressBook store. This is not proof VIPDesktop read or changed Contacts. TCC state was not inspected or changed; service isolation is not established.
- **Retirement:** the controller terminates/waits for its owned Bridge child and `DiscoveryModel.deinit` invokes stop, but this is child lifecycle management, not OS containment. End-to-end native app-plus-child retirement remains unestablished; seven physical Bridge-process tests were skipped in the accepted full Swift run.

Temporary `HOME`/`TMPDIR`, offline variables, a distinct app bundle ID, and in-memory preferences alone are insufficient. A new VM or macOS account, Contacts/TCC/security modifications, and launching then inspecting the current host are outside the release. The exact external prerequisite is an already provisioned and authorized isolated macOS test environment that enforces filesystem, network, and system-service boundaries and has separate disposable app state. None is evidenced. Do not try weaker substitutes.

## 4. Joint implementation and qualification gate

There is no bounded mounted-app implementation packet that is currently executable: B-H failed the mandatory environment gate. Do not implement an app adapter solely to obtain a successful demonstration, and do not run the T10-B1 journey. The B-A child-local test-only design is technically specified but subprocess execution remains held until Architect adjudication and a safe test execution boundary is established. If no compliant environment becomes available, the useful independent fallback is ordinary model-free component testing that does not launch the native application or claim mounted qualification.

If the Architect later releases a bounded implementation/qualification phase, the packet must first state:

- frozen source baseline and exact exclusive test-path lease;
- existing mechanisms reused and minimal changes;
- grant/workload/root/config acceptance checks and negative tests;
- host enforcement evidence and permitted fixture/cache/log roots;
- exact release binary provenance (source, build inputs, toolchain, command, output hash); existing RUL-119 release SHA `9d709acd61913899c06e924cddf77e94a585008af90e007f80290411f45fd894` matched local retained bytes but has no cryptographic build attestation;
- one executable synthetic SOURCE journey plus explicitly non-executable requirements;
- named process ownership, abort conditions and verified retirement procedure.

Stop before fixture generation, authority consumption, subprocess launch, app launch, or any write if the required environment or exact lease is absent. `T10_B1` remains held; no native synthetic qualification or product acceptance is claimed.

## 5. Preserved scope

Canonical main and production source are unchanged. RUL-059/060 remain unresolved historical incidents; neither protected-data harm nor proven absence of historical side effects is inferred. The canceled VM path stays canceled. The 27 historical Gitleaks findings remain `UNTRIAGED` and untouched. The seven Swift physical Bridge skips and three Python deselections remain explicit. Real media, models, providers, protected archives, production activation, Gate promotion and canonical-main changes remain outside authority.
