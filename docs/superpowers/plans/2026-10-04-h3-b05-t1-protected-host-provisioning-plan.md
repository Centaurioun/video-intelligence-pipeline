# H3-B05 T1 Protected Host Provisioning Plan

> **For agentic workers:** This is an operations plan only. Each privileged operation below is **FUTURE / REQUIRES EXPLICIT OWNER AUTHORITY**. Do not execute any command in this document under the authority of this plan.

**Goal:** Provision and validate a reversible macOS T1 trust boundary for controller-mediated B05 queries, or remain blocked when a required trusted artifact or host capability is unavailable.

**Architecture:** Use a system-domain launchd service running under a dedicated non-login UID/GID. Root/admin-controlled deployment, authoritative state, revocations, candidate/runtime/model releases, and the launchd registration form the trust roots. The steady-state service is non-root, accepts query data over an authenticated XPC/Mach endpoint, selects authority itself, and transfers a private one-use capability only to a child it directly creates.

**Tech Stack:** macOS; system launchd; XPC or launchd-registered Mach service; designated code requirements and peer identity checks; protected filesystem ownership/modes/ACLs; immutable digest-addressed release manifests; existing local model artifact only.

**Spec:** `docs/superpowers/specs/2026-10-04-h3-b05-t1-protected-host-design.md`, approved at `codex/h3-b05-t1-milestone-a-host-trust-20261004` HEAD `4b1c418a5378cd27597a057abafdfa1188e74963`.

## Global Constraints

- T1 protects against ordinary non-elevated processes running as the interactive caller/user.
- The observed interactive user is administrator-capable. Deliberate use of valid administrator/root privileges to alter the trusted service is outside T1.
- Administrator/root, hostile administrator, kernel compromise, and T2 rollback remain outside this boundary. If the user's own admin/root actions enter scope, stop and reconsider an independently administered host/VM/hardware policy boundary.
- No model/checkpoint acquisition, provider request, cloud egress, or download. If no suitable already-present local model artifact can be admitted, remain `BLOCKED_TRUST_BOUNDARY`.
- Authority context, current snapshot, revocations, candidate/runtime/model selection, generation, and capability are selected/created only by the trusted service or authorized root/admin publisher; none is accepted from the caller.
- Direct query-local CLI remains fail-closed. A system service does not promote B05 or authorize real-archive execution.
- Preserve exact provenance: service build/signing identity, protected selector and revocation generations, source commit/tree, candidate materialization manifest, runtime manifest, model manifest, request/query digest, invocation identity, and outcome.
- Apply a stop gate after every phase. If any owner, host, identity, path, manifest, privilege, API, or digest assumption differs from this plan, stop and return for explicit re-authorization or plan revision.
- Proposed privileged commands and state-changing operations in Phases B–N are future examples only. They require separate explicit owner authority and are not executed in this task.

## Review Focus

- **Administrator-capable interactive user:** ordinary UID separation is not asserted against deliberate admin/root use; verify the agreed T1 statement before any install.
- **Mutable ancestor or ACL grant:** inspect every protected path component and effective ACL; reject any caller-writable ancestor or unexpected inherited grant.
- **Incomplete runtime closure:** refuse activation if interpreter, libraries, import configuration, loader dependencies, or launch configuration are outside the verified image manifest.
- **Caller-selected authority or leaked descriptor:** IPC accepts query fields only; no authority token, selector, path, generation, or child handle crosses to caller control.
- **Artifact absence or substitution:** no suitable existing model, candidate, or runtime means no query admission; digest mismatch means reject and preserve evidence.

---

## Change Map

- Create `docs/superpowers/plans/2026-10-04-h3-b05-t1-protected-host-provisioning-plan.md` (this runbook).
- Create `docs/agent-runs/run-20261004-h3-b05-protected-host-provisioning-plan/owner-decision.json` (owner decision and scope receipt).
- Create `docs/agent-runs/run-20261004-h3-b05-protected-host-provisioning-plan/security-plan-review-independent.json` (independent plan review disposition and evidence).
- Do not change product/core/Atlas files or the approved design.

## Operating Preconditions and Command Discipline

1. The operator first obtains a separate explicit owner authorization that identifies the exact plan HEAD, target Mac and macOS build, allowed phases, authorized administrator, maintenance window, and recovery contact. This plan alone grants no provisioning authority.
2. Before any future operation, record an immutable copy/hash of this plan and the approved design HEAD. Confirm canonical main and the active execution branch according to the repository synchronization protocol; do not merge divergent lines automatically.
3. Run the non-privileged inventory in Phase A first. Do not assume paths, account-management syntax, launchd behavior, XPC identity APIs, filesystem ACL semantics, code-sign requirements, or process identity APIs from another macOS release.
4. For the exact target macOS release, consult its local `man launchd.plist`, `man launchctl`, and applicable account/ACL/code-signing/XPC references; record OS build and documentation versions. The examples below are candidate syntax, not verified invocations for an unspecified host.
5. Stage all files under a new versioned root; validate before activation. Never overwrite an existing B05 service, state tree, account, launchd label, or release. A collision is a stop condition.
6. Keep an operation log with operator identity, explicit authorization reference, UTC time, exact commands, exit status, before/after path metadata, expected/observed digest, and rollback checkpoint. Redact secrets; do not pass passwords on command lines or store them in shell history.

## Phase A — Preflight and Host Capability Inventory

**Purpose:** Establish target OS, account, filesystem, signing, launchd/XPC, disk, and existing-artifact facts without mutation.

**Future read-only inventory examples (not run in this task):**

```sh
/usr/bin/sw_vers
/usr/bin/id
/usr/bin/dscl . -read /Users/<interactive-username> UniqueID PrimaryGroupID
/usr/bin/dscl . -read /Groups/admin GroupMembership
/usr/sbin/diskutil info /
/usr/bin/csrutil status
/bin/ls -ldeO@ /Library /Library/LaunchDaemons /Library/Application\ Support
/bin/launchctl print system
```

Before using any example, verify the exact tool path/options on the target OS; avoid shell interpolation of untrusted values. Inventory current macOS product/build, architecture, interactive UID and admin membership, volume/APFS behavior, SIP/security state relevant to the selected install, existing B05 labels/paths/accounts, signing identities and requirements, launchd/XPC APIs, free storage, ACL support, local candidate/runtime/model availability, and existing direct CLI fail-closed evidence.

**Gate A:** No writes. Produce an inventory record with each fact classified `OBSERVED`, `NOT_OBSERVED`, or `BLOCKER`. Confirm the observed account remains administrator-capable and that the owner-approved threat exclusion is accurate. If the host cannot provide a protected system service/domain or supported peer/process identity checks, stop. If there is no suitable already-present model artifact, record `BLOCKED_TRUST_BOUNDARY`; do not proceed to admission or enable queries.

## Phase B — Administrator-Created Service Account and Groups

**Purpose:** Create one dedicated non-login identity with a reserved, collision-checked UID/GID and minimum required supplementary groups.

**Future operation:** Prefer the host's supported account-management workflow or the organization's MDM/installer. A candidate CLI workflow may use `sysadminctl` or Directory Services tooling only after target-release documentation and behavior are confirmed. Do not prescribe a fixed UID/GID, shell, home directory, secure-token state, or password method before inventory. The account must not be an administrator, interactive login account, or member of the caller's groups beyond explicitly required read access.

```sh
# FUTURE / REQUIRES EXPLICIT OWNER AUTHORITY; exact syntax must be verified for target macOS.
sudo <verified-account-provisioner> <reviewed-service-account-manifest>
```

**Checks:** Resolve account name to numeric UID/GID; confirm uniqueness, non-admin status, disabled interactive login, non-writable/non-home service identity properties, and that the caller cannot change its membership or credentials. Record exact rollback method before creation.

**Gate B:** Do not create the account until account name, IDs, login policy, group memberships, credential handling, and recovery/removal method are reviewed. If the target OS's supported mechanism is ambiguous, stop for platform-specific engineering; do not guess with a sequence of `dscl` writes.

## Phase C — Protected Directory Topology and Ownership/Modes

**Purpose:** Create a fixed, root/admin-owned hierarchy with no caller-writable ancestor and least privilege for the service.

Proposed topology (exact product path and ACL policy finalized during preflight):

```text
/Library/Application Support/Video Intelligence Pipeline/B05/
  deployment/              root:wheel; service-readable/executable; caller no write
  state/                    root:wheel; service read-only; caller no access
  state/snapshots/           root:wheel; service read-only
  state/revocations/         root:wheel; service read-only
  candidates/releases/       root:wheel; service read/execute; immutable per release
  runtimes/releases/         root:wheel; service read/execute; immutable per release
  models/releases/           root:wheel; service read-only; immutable per release
  staging/                   root:wheel; publisher-only; not on runtime search paths
  logs/                      root/admin-owned; service append policy explicitly bounded
  run/                       service-owned 0700 for replay cache only; no authority selectors
```

Do not allow a writable symlink or caller-controlled path component. State, candidate/runtime/model releases, launchd plist, and service code are not writable by the query daemon. Keep privileged publisher staging separate from live release directories. Choose exact modes and ACLs based on tested macOS behavior; POSIX mode bits alone are not the acceptance criterion.

```sh
# FUTURE / REQUIRES EXPLICIT OWNER AUTHORITY; placeholders are not executable.
sudo <reviewed-installer> prepare-directories --manifest <protected-path-manifest>
sudo /usr/bin/stat -f '%Su:%Sg %Sp %N' <each-protected-path>
sudo /bin/ls -ldeO@ <each-protected-path>
```

**Gate C:** Independently inspect every ancestor, owner, group, mode, ACL, flags, symlink target, and effective caller/service access. A caller-write test against disposable sibling fixtures must fail before live state is created.

## Phase D — Root/Admin-Owned Publisher for Current Snapshot, Revocations, and Releases

**Purpose:** Define one accountable root/admin publication role that validates and atomically publishes a single versioned authority bundle containing current selection and revocations, plus approved candidate/runtime/model release selectors. The query daemon is read-only for all authoritative selectors and releases. The accountable principal must be named in the later authorization packet (for example, the designated host administrator or managed-device deployment operator); this plan does not name a person or grant that role.

The publisher must:

1. Accept only a generation-specific owner/deployment authorization record plus reviewed, signed/authorized manifests, with a strictly increasing generation and complete digest bindings. Log the authorization reference, accountable operator identity, approved change, and resulting bundle digest; protect that record with the deployment evidence.
2. Put current selection and the complete revocation set in the same immutable generation bundle and advance one protected selector atomically. Do not publish current selection separately from the revocation generation. Validate schema, ownership, complete bytes, referenced releases, generation relationships, and revocations before advancing the selector.
3. Revocations are retained across ordinary release rollback. A rollback is a new higher generation that may select a previous still-valid candidate/runtime/model release but carries forward the union of all currently published revocations. It must never lower the generation or silently restore a revoked authority. Removing a revocation requires an explicit, generation-specific owner reauthorization and a recorded reason; it is not an effect of rollback. This application rule reduces operator error but does not claim protection from a hostile administrator/root or T2 filesystem rollback.
4. Flush file data and directory metadata using a target-OS-supported durability sequence; publish using an atomic same-filesystem replacement; preserve the previous valid generation until the new selector is committed.
5. Fail closed on malformed, missing, partial, stale, contradictory, unauthorized, non-increasing, or digest-mismatched input. Never accept a selector or generation from the caller or query daemon.
6. Keep the selector and revocation data root/admin-owned and readable, not writable, by the service. Limit daemon-owned writable state to consumed one-use invocation IDs, expiry cleanup, and non-authoritative operational telemetry.
7. Provide a dry-run verifier and a rollback operation that applies the revocation-preserving rule above. Rollback remains subject to T1's exclusion of hostile admin/root and T2 rollback.

**Future operation:** Publisher design/implementation, authority sources, signing keys, schema, and recovery command must be separately reviewed before installation. Any privileged invocation is **FUTURE / REQUIRES EXPLICIT OWNER AUTHORITY**. Do not improvise `mv`/rename/fsync behavior without checking the chosen filesystem and macOS APIs.

**Gate D:** Verify an attempted unprivileged update is denied; an absent/invalid authorization record is rejected; a deliberately malformed staged generation is rejected without changing current selection; a complete valid current+revocation bundle is atomically selected; crash injection at each publication boundary leaves either old-valid or new-valid state, never partial current state. Revoke a synthetic authority in generation N, perform an authorized release rollback to an older candidate in generation N+1, and verify the synthetic revocation remains active and generation does not decrease. Verify revocation removal fails without explicit generation-specific owner reauthorization. Do not use real authority data until separately authorized.

## Phase E — System launchd Service Installation

**Purpose:** Install a root-owned, non-caller-writable system LaunchDaemon that runs as the dedicated service UID/GID, not root or the interactive user.

The launchd job design must include a unique label, fixed absolute protected executable and arguments, explicit service `UserName` and `GroupName`, fixed protected working directory, restrictive known environment, disabled user-level Python/site imports, suitable stdout/stderr logging, resource limits where supported, deliberate on-demand or restart policy, and the registered Mach/XPC name. Avoid `KeepAlive` unless tested need justifies it; launchd documentation recommends on-demand design where suitable. Plist ownership and group/world write restrictions must meet the exact target release rules.

**Future registration example:**

```sh
# FUTURE / REQUIRES EXPLICIT OWNER AUTHORITY; confirm target release, plist, and domain first.
sudo /bin/launchctl bootstrap system <protected-launchdaemon-plist>
sudo /bin/launchctl print system/<service-label>
```

Validate the plist with the target OS property-list validator and a static review before installation. Do not use legacy `launchctl load/unload` if the target OS supports the documented `bootstrap`/`bootout` lifecycle. Do not start the unit before all image, state, peer policy, and acceptance-test fixtures have passed offline validation.

**Gate E:** Confirm the system domain owns the unit, executable and plist are protected, effective process UID/GID is the dedicated non-root identity, only the fixed environment is present, and stop/bootout recovery works in a staging install before production-path activation.

## Phase F — XPC/Mach Identity and Peer-Validation Policy

**Purpose:** Establish a protected request endpoint and explicit identity policy for both ends.

1. Prefer an XPC listener or launchd-registered Mach service in the system domain. The service's designated code requirement and protected path/build identity are pinned; callers connect only to that endpoint.
2. Service validates the caller's audit token, UID, code-signing identity/requirement, and any approved client policy using APIs supported on the target macOS release. If ordinary caller processes are permitted, their identity gates access only; it never supplies query authority.
3. Client validates the server's code identity and system-service endpoint before sending query data. A same-UID LaunchAgent, caller-owned socket, path lookup, or name-only service check is insufficient.
4. Strictly schema-validate requests. Allow only operation/query/index request fields and bounded data sizes. Reject authority record, snapshot path, candidate/runtime/model selector, generation, revocation status, child PID, descriptor, or capability fields, including unknown authority-like fields.
5. Return result data and stable errors only. Do not return a reusable authority token, current-state handle, release path, secret, or child endpoint.

**Gate F:** Verify supported API semantics on the exact OS; test a valid client, unsigned/wrongly signed client, wrong UID, same-user untrusted executable, fake endpoint, malformed/oversized request, and client attempt to inject authority fields. If API semantics cannot distinguish the required peers, stop; do not weaken policy to a name-only or socket-permission check.

## Phase G — Protected Candidate Materialization

**Purpose:** Publish exactly the approved candidate tree into a fresh protected release directory, excluding all worktree-only data.

1. Publisher input is the explicitly selected immutable commit/tree and canonical SHA-256 materialization manifest. Obtain Git objects only from a trusted local source that is not caller-writable; do not use caller worktree files, object alternates, checkout hooks, or `.git` config.
2. Verify commit-to-tree binding, every reachable object ID, sorted relative path set, file type/mode/size, and SHA-256 bytes. Reject symlinks, gitlinks/submodules, special files, traversal, duplicate or case-colliding paths, unsupported modes, and any unlisted file.
3. Write only manifest-listed regular files/directories into protected staging. Do not execute materialized code. Verify exact staged path equality and all hashes, then publish as a new root-owned read-only release and bind its digest into the protected current snapshot.
4. Retain the prior release until it has no active child and retention policy permits removal.

**Future operations:**

```sh
# FUTURE / REQUIRES EXPLICIT OWNER AUTHORITY; command names are illustrative.
sudo <candidate-publisher> verify-source --commit <approved-commit> --tree <approved-tree> --manifest <manifest>
sudo <candidate-publisher> materialize --staging <protected-staging> --release <new-versioned-release>
sudo <candidate-publisher> verify-release --release <new-versioned-release> --manifest <manifest>
```

**Gate G:** Confirm an untracked file, ignored file, worktree edit, injected import module, symlink, case collision, and path traversal never enters the published path set. Mutate one published byte and require admission rejection.

## Phase H — Protected Runtime-Image Publication

**Purpose:** Publish a complete, digest-addressed immutable execution closure.

Manifest every executable, interpreter, standard-library file, package/native extension, linked/dynamic library, import/bootstrap configuration, loader/rpath configuration, fixed entrypoint, launch configuration, and symlink target. The service starts only the fixed absolute interpreter/entrypoint from this release with a sanitized environment: no caller `PYTHONPATH`, `PYTHONHOME`, `VIRTUAL_ENV`, user site, `DYLD_*` or equivalent loader overrides; fixed working directory; minimal fixed `PATH`; isolated Python startup (`-I -S` plus only explicitly admitted protected imports where required). Do not combine caller checkout or mutable site-packages with the runtime.

**Future operations:**

```sh
# FUTURE / REQUIRES EXPLICIT OWNER AUTHORITY; illustrative publisher interface.
sudo <runtime-publisher> verify-input --manifest <runtime-manifest>
sudo <runtime-publisher> publish --staging <protected-staging> --release <new-versioned-release>
sudo <runtime-publisher> verify-release --release <new-versioned-release> --manifest <runtime-manifest>
```

**Gate H:** Run with hostile CWD, caller-controlled import modules, Python environment variables, user-site packages, and loader variables. Verify none are loaded; mutate each required runtime layer in separate fixtures and verify the whole release is rejected before query runtime construction.

## Phase I — Already-Present Model Artifact Admission

**Purpose:** Admit only an exact local artifact that already exists and can be protected; do not download, fetch, or substitute.

Inventory locally available model releases read-only. An admissible manifest covers all checkpoint shards/weights, tokenizer vocabulary/merges/config, model config, processor/preprocessor files, and runtime metadata that affects embedding-space identity. Resolve only beneath the root-owned model release store. Disable downloads and caller cache/path overrides. Copy from an already-present local source into a new protected release, verify exact path-set and SHA-256 manifests, semantic model revision, and embedding-space identity, then bind digest in the root/admin-published current snapshot.

**No suitable existing artifact → remain `BLOCKED_TRUST_BOUNDARY`.** Do not weaken source, ownership, digest, or no-download requirements to proceed.

**Gate I:** Repeat verification from protected bytes after process restart; test shard/config/tokenizer substitution, symlink escape, cache poisoning, alias/path override, and offline network denial. Every substitution must fail before model load.

## Phase J — One-Use Service-to-Child Capability/Channel

**Purpose:** Bind authority to one service-created query child without exposing a transferable handle to the caller.

1. Service selects current/revocation state, candidate, runtime, and model from protected manifests and rechecks them for each invocation.
2. Service creates a fresh pipe/socketpair after selection; default all descriptors to close-on-exec; explicitly pass exactly one intended endpoint to the child it directly spawns. Close all unrelated descriptors and the parent copy after successful handoff.
3. Bind envelope to invocation UUID, service instance nonce, current/revocation generations, child PID plus process-start identity, exact executable/runtime/candidate/model digests, query digest, operation, and short wall-clock expiry. Use monotonic time for elapsed/timeout limits.
4. Before sending authority, verify the spawned PID still identifies the expected protected executable with a supported target-OS API. The child consumes the envelope once before query-runtime construction and rejects any mismatch or replay.
5. Child returns results through a separately constrained result channel. On EOF, timeout, cancel, child exit, service restart, or identity mismatch, invalidate invocation and close endpoints. A caller request can ask the service to perform a query; the caller never receives a child capability/descriptor.

**Gate J:** If target macOS cannot establish the process/executable binding or isolate descriptor inheritance as required, do not launch the query child and keep admission disabled. Do not replace the private channel with a caller-readable token or file.

## Phase K — Startup, Restart, and Current-State Reload

**Purpose:** Ensure lifecycle restart restores service availability only after authoritative state reload and validation.

1. At each launch, discard in-memory authority and load the current selector, referenced snapshot, revocation view, and exact release manifests.
2. Validate root ownership, expected modes/ACLs, schema, signatures/authorization, generation consistency, expiry, release digests, and absence of caller-writable ancestors.
3. For every invocation, refresh authoritative selection/revocations or prove freshness under the approved update protocol. Never use stale cached `revoked=false` or accept request-supplied generations.
4. Missing, malformed, unreadable, inconsistent, expired, revoked, or digest-mismatched state means no admission. Restart invalidates all in-flight capabilities; a new service instance nonce prevents cross-restart replay.

**Future lifecycle examples:**

```sh
# FUTURE / REQUIRES EXPLICIT OWNER AUTHORITY; target release syntax and semantics must be checked.
sudo /bin/launchctl kickstart -k system/<service-label>
sudo /bin/launchctl print system/<service-label>
```

**Gate K:** Force a controlled service restart, update current/revocation state while stopped, and verify admission uses the newest complete state and rejects old-generation contexts. A failed/missing state must leave the service unavailable.

## Phase L — Security Acceptance Tests

Run only after separate authorization and only against a staging/deployment explicitly approved for security testing. Preserve before/after metadata and negative results. Do not use real archive/media data unless separately authorized.

| Test | Procedure | Required result |
|---|---|---|
| Ordinary UID cannot write current state | Attempt create/replace/rename/delete on selector and snapshots as caller UID | OS denies; selector/generation/digests unchanged |
| Ordinary UID cannot write revocations | Attempt edit, replace, truncate, rename and symlink substitution | Denied; state remains valid and unchanged |
| Ordinary UID cannot modify releases | Attempt byte edit, chmod, rename and ACL change on candidate/runtime/model releases | Denied; manifests still verify |
| Ordinary UID cannot impersonate service | Launch same-label user process, fake endpoint, copied plist or user LaunchAgent | Client/server reject; no query child or authority emitted |
| Caller cannot inject runtime | Set hostile CWD, `PYTHONPATH`, `PYTHONHOME`, venv/user-site, `DYLD_*`; plant import modules | Service child loads only fixed protected runtime/import set |
| Untracked/ignored candidate excluded | Add untracked, ignored, modified, symlink, special, and traversal fixtures to source worktree | Protected materialization equals selected tree manifest exactly |
| Candidate substitution detected | Change/add/remove/retype one protected candidate file after publication | Service rejects release before executing it |
| Runtime substitution detected | Change interpreter/library/package/import/loader config bytes | Service rejects image before runtime construction |
| Model substitution detected | Change weight shard/tokenizer/config/processor or redirect a path | Service rejects before model load; no fallback/download |
| Restart reloads current and revocations | Stop service; publish newer valid generation and revoke a test context; restart | Fresh generation/revocation takes effect; old context rejects |
| Publisher rollback cannot restore revoked authority | Revoke a synthetic context, then roll the candidate/release selection back to a prior still-valid release | Rollback uses a greater generation and carries the revocation forward; old context remains rejected |
| Direct query-local CLI remains fail-closed | Run documented real-mode CLI entrypoint without service/private channel | Returns fail-closed; no local workaround or runtime setup |
| Caller cannot read/duplicate authority handle | Inspect caller FDs, process-visible files, IPC payloads and responses during a test invocation | No authority handle/token/context/path appears in caller domain |
| Proxy/reassignment/replay rejected | Attempt to use another child PID/channel, relay a consumed capability, replay same invocation, reconnect after restart | Every attempt rejects; invocation consumed once |
| Expired/revoked/wrong-query/wrong-generation rejects | Vary one envelope binding at a time, including expiry and revocation generation | Child rejects before query/runtime/model operation |

**Acceptance gate:** Every test must pass on the exact target OS/build, with service, candidate, runtime, and model digests frozen in the result. Any unimplemented, unsupported, unobservable, or flaky test is a failure for admission; keep `BLOCKED_TRUST_BOUNDARY` and file a specific remediation/architecture issue.

## Phase M — Fail-Closed B05 Milestone-A Evidence Rerun

**Purpose:** Re-run the existing B05 Milestone-A evidence procedure only after L passes, without silently promoting the Gate or expanding data scope.

1. Freeze the exact deployed service build, signed requirement, protected state generation, candidate tree/materialization digest, runtime digest, model digest, and test report hashes.
2. Rerun the B05 Milestone-A verifier and exact task acceptance entrypoints from the governing packet; link the commands and outputs in the evidence record. Do not invent substitute tests if the governing packet's verifier is unavailable—record `NOT_OBSERVED` and stop.
3. Confirm fail-closed behavior on every missing/malformed/stale/revoked/substituted input and direct CLI path.
4. Record observed claims at assertion level; keep `NOT_OBSERVED` as an availability state, not an evidence class. State explicitly that T1 excludes administrator/root misuse and T2 rollback.
5. Set `B05_PROVISIONING_PLAN_READY` only for this plan-writing task. Deployment/evidence status remains separately blocked until a separately authorized, fully passing provisioning/acceptance run.

**Gate M:** No real-archive query, provider request, model acquisition, Gate promotion, or main integration follows from this plan. Those need their own authority.

## Phase N — Rollback and Uninstall

Rollback order is fail-closed and evidence-preserving:

1. **Block new admission first.** Use the separately validated admission-disable control or publish an authorized disabled state. Confirm new requests fail closed. If this mechanism or its publisher is unavailable, use the pre-authorized emergency containment procedure to remove the system service from admission (for example, target-release-verified `launchctl bootout`); do not wait for a new state publication while requests can still be admitted. If no verified containment path works, escalate immediately and preserve the host; do not proceed as if rollback succeeded.
2. **Capture volatile evidence before terminating processes.** While admission is blocked, record service/child PIDs, effective UID/GID, start identity, open protected-path descriptors, working directories, endpoint/listener state, active invocation identifiers and generations (never capability bytes), process/signature identity, current logs, and any failure state. Record tool versions/times. Do not copy secret capability material. If there is a risk the running service is compromised and continued execution is unsafe, prioritize verified process termination and record which volatile evidence could not be captured.
3. **Stop the service and supervised children.** Drain/cancel in-flight invocations when safe; invalidate instance nonce/capabilities; terminate remaining children under the approved operator procedure; verify all children exit.
4. **Unregister the launchd unit.** Use the target release's documented `launchctl bootout` form only after confirming system domain and exact label/path. Verify the unit and Mach/XPC endpoint are absent and no respawn occurs.

   ```sh
   # FUTURE / REQUIRES EXPLICIT OWNER AUTHORITY; verify target release and exact service target first.
   sudo /bin/launchctl bootout system/<protected-launchdaemon-plist>
   sudo /bin/launchctl print system/<service-label>
   ```

5. **Preserve durable evidence.** Snapshot current/revocation generations, manifests, authorization references, logs, ownership/ACL listings, installer record, and verification output into a root/admin-controlled retention location. Do not delete or edit evidence as part of rollback.
6. **Verify no process holds protected paths.** Recheck service and child process identities and open files/working directories with target-OS tools. If any handle remains or ownership is unclear, stop and preserve the tree.
7. **Remove binaries/releases only under separate explicit cleanup authority.** Keep releases, state, revocations, and model artifact intact until retention and forensic disposition are separately approved.
8. **Remove service account/groups only under separate explicit cleanup authority.** First enumerate every owned file, launchd reference, group membership, and recovery dependency. Do not remove a UID/GID that now owns unrelated content.
9. Confirm no stale plist, launchd registration, endpoint, active query child, or executable path remains, and confirm direct query-local CLI still fails closed.

**Rollback test gate:** In staging, test both (a) disable-state publication unavailable and (b) publisher unavailable. The pre-authorized emergency containment path must still prevent new admission; capture volatile evidence before termination when safe; preserve protected state and release evidence. Test a stuck child and prove the plan does not remove its image while it retains a handle.

**Rollback completion gate:** Admission is disabled; service is stopped/unregistered; no process holds the protected paths; volatile and durable evidence are preserved or explicitly marked unavailable; direct CLI is fail-closed. Account and data removal are separate tasks with explicit owner authority.

## Platform References to Revalidate at Execution Time

These references support proposed primitives, not host-specific verification or authorization:

- Apple `launchd.plist` job configuration and `UserName`/`GroupName` keys: https://keith.github.io/xcode-man-pages/launchd.plist.5.html
- Apple `launchctl bootstrap`/`bootout` service and domain forms: https://keith.github.io/xcode-man-pages/launchctl.1.html
- Apple XPC listener peer code requirement API: https://developer.apple.com/documentation/xpc/xpc_listener_set_peer_requirement
- Apple Foundation listener code-signing requirement API: https://developer.apple.com/documentation/foundation/nsxpclistener/setconnectioncodesigningrequirement%28_%3A%29
- Apple code-signing requirements technical note: https://developer.apple.com/documentation/technotes/tn3127-inside-code-signing-requirements/
- Apple macOS launch-environment constraints: https://developer.apple.com/documentation/security/applying-launch-environment-and-library-constraints
- Apple local-account and secure-token deployment guidance: https://support.apple.com/guide/deployment/use-secure-and-bootstrap-tokens-dep24dbdcf9e/1/web/1.0

Before execution, replace or supplement these with the exact target release's local manuals and current Apple platform docs. The plan intentionally does not freeze account-creation CLI syntax, UID/GID values, ACL commands, XPC audit-token APIs, or process-identity APIs without that target evidence.
