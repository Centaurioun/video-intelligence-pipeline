# H3-B05 T1 Protected Host Provisioning Design

**Status:** `HOST_PROVISIONING_DESIGN_AWAITING_OWNER_APPROVAL`
**Task:** `H3-B05-T1-PROTECTED-HOST-PROVISIONING-DESIGN`
**Design scope:** macOS local deployment architecture for the approved T1 threat model.
**Base / blocked evidence head:** `07389bcbc93636f4c1acc6d59ddc47af03ec2b1b`

## 1. Purpose and boundary

This document proposes the smallest practical local macOS deployment boundary that could make controller-mediated `QUERY_LOCAL` authority credible under T1. It responds to `BLOCKED_TRUST_BOUNDARY` on the observed Codex-shell execution path. That path ran as caller UID 501 and could write the controller state, candidate worktree, Homebrew interpreter, and runtime/package paths. No protected B05 supervisor, current-state or revocation selector, candidate materialization, runtime image, private authority channel, or model artifact selection was established.

The evidence is path-bounded. It supports that those observed locations are not trust roots; it does not prove that no separate host facility exists. The bounded model search likewise means `NOT_OBSERVED` in inspected locations, not host-wide absence.

This is a design only. It does not authorize installation, account creation, file or ACL changes, launchd changes, process/service creation, code signing, model acquisition, provider calls, product implementation, or Gate promotion. The intended post-design disposition is `HOST_PROVISIONING_DESIGN_AWAITING_OWNER_APPROVAL`.

### T1 assumptions

The boundary is intended to resist an ordinary caller process running as the interactive user, including one that controls its own checkout, environment, child processes, and user-level files. The trusted computing base includes the macOS kernel, launchd, the service identity and its protected deployment, and an authorized administrator who provisions that deployment.

It does not claim resistance to root, a hostile administrator with valid elevation, kernel compromise, or an authorized administrator replacing the installed service. The observed interactive account belongs to the `admin` group. If the threat model includes that same user exercising administrator privileges, a local machine under their administrative control cannot provide this boundary by ordinary UID separation alone; an independently administered host or hardware-backed policy boundary would be required. No `sudo` or administrator action was taken for this design.

## 2. Alternatives

| Option | Caller substitution / currentness / revocation | Runtime image / private channel | Assessment for T1 |
|---|---|---|---|
| **A. Dedicated root-owned launchd service** | A system LaunchDaemon can own its executable, state, and candidate store outside caller-writable paths. It can load one current selector and revocations on every start and before each decision. | Root can protect the full image and a launchd-registered IPC endpoint. It can create a supervised child and keep the authority handle out of caller processes. | Can satisfy T1, but running the controller and query worker as root expands impact and makes least privilege harder. Prefer root only for launchd/provisioning and immutable files, not query execution. |
| **B. Separate local OS service account plus launchd daemon** | A non-login, dedicated UID separates the service from UID 501. Root/admin-owned current and revocation snapshots are caller-inaccessible and read-only to the service. Launchd restarts the system daemon; each start reloads the protected selector. | A root-owned, read-only runtime/candidate image and a launchd system service endpoint can isolate code bytes and IPC. The service can spawn the query child itself and retain authority internally. | **Recommended.** This is the least-privilege practical local design. Admin/root provisioning is needed to establish the identity and protected parent; the steady-state controller need not run as root. |
| **C. macOS XPC/service with code-identity requirement** | XPC can authenticate the server/client code identity and audit token, but a code requirement alone does not protect user-owned service code, mutable state, or currentness. A user LaunchAgent running as UID 501 remains within the caller's trust domain. | A system XPC/Mach service can provide a protected service name, peer credentials, code-signing requirement, and structured request protocol. It must reject caller-provided authority context. | Useful IPC layer on top of A or B, not a substitute for a protected service identity, state, and runtime. A signed client identity authorizes who connected; it does not prove the request's authority context is current or prevent a same-user caller from invoking a permissive client. |
| **D. Sandbox, container, or VM-style controller** | App Sandbox or a same-UID container can limit file/network reach but does not by itself create protected current state or an immutable candidate selection against a caller who controls the app/container files. | A VM can make a useful isolation boundary if its hypervisor, boot chain, disk image, state, and host-to-guest channel are controlled by a separate trusted principal. A VM process/config/disk owned by the same interactive user is replaceable or inspectable by that user. | A sandbox alone is insufficient. A properly administered VM could satisfy T1, but is more machinery than a local service and still needs protected host launch, currentness, image and channel. Not the minimum practical option. |
| **E. Caller-owned process plus cryptographic secret/capability** | The caller can alter or replace its process, inspect its memory, substitute its runtime, and reuse or forward a secret/capability available to that process. An unkeyed digest is recomputable; a signature without a protected current selector does not establish currentness or revocation. | A secret in a caller-owned process is not private from that caller. Keychain/Secure Enclave APIs do not by themselves make the caller's chosen code, state, or request current; an OS-enforced code identity and protected service are still needed. | **Cannot satisfy T1** for a hostile same-UID caller. Cryptography can bind records after a protected service exists but cannot manufacture process isolation or secret custody. |

### Lower privilege finding

The controller/query worker does not need root. A dedicated service UID, launchd system-domain lifecycle, caller-inaccessible state, root-installed read-only images, and an authenticated private IPC endpoint can meet the stated T1 boundary. Some administrator-authorized provisioning is still required to establish these controls. A design that stays entirely in the caller's UID and control cannot satisfy T1.

## 3. Recommended architecture

Use a system-domain launchd service registered as a dedicated non-login OS account, with root-owned deployment, current-state, and image directories. An administrator-only publisher atomically installs each new current/revocation snapshot; the query service reads that state but cannot update it. Use XPC (or a launchd-registered Mach service with equivalent peer verification) as the client-facing request channel. The service accepts query data only, selects all authority inputs itself, and runs the query in a child it creates and supervises. It does not return or expose authority context to the caller.

```text
interactive caller (UID 501)
     | XPC/Mach request: query bytes + index request only
     v
launchd system service (dedicated UID; protected executable/runtime)
     | select current snapshot + revocations + exact candidate/model digests
     | create private one-use pipe/socketpair; spawn and bind child
     v
protected query child (dedicated UID; protected read-only candidate/runtime/model)
     | result data only
     v
launchd service -> caller
```

The controller refuses before runtime construction if it cannot read the current selector, revocation state, exact candidate identity, complete image manifests, or approved artifact selection. Direct user CLI `query-local` remains fail-closed. The OS channel authenticates which service is running and which caller connected; the service decision remains the source of authority.

## 4. Required trust objects

### 4.1 Supervisor identity

- A system LaunchDaemon registered under a B05-specific service label, launched and restarted by system launchd.
- The launchd plist, service executable, helper/runtime files, and parent directories installed under a root-owned system location. The interactive caller has no write access to them.
- The daemon runs with a dedicated non-login UID/GID and only the filesystem/device access needed for local query operation. It does not run as UID 501. The privileged installer/admin establishes the service account, launchd registration, protected directory tree, and initial state.
- A system XPC/Mach service name is registered by launchd. The client verifies the service's designated code requirement; the service checks the connecting peer's audit token/code identity and UID according to an explicit client policy. Client identity only gates request access; it is never accepted as query authority.
- A code signature and designated requirement identify the shipped service build. T1 currentness comes from the protected current-state selector, not from the signature alone.

The preferred implementation can use a small signed native launch/XPC shim if the query runtime remains Python. The native shim must not import from the checkout or caller environment. It starts the pinned protected Python/runtime image with a sanitized environment and supervises it. A single native service would further reduce loader/runtime surface but entails a port and is not required by this deployment design.

### 4.2 Current state and revocation

Store authoritative current authority selection and revocation snapshots beneath a system-protected root such as `/Library/Application Support/Video Intelligence Pipeline/B05/state/`. The system parent, snapshot files, and `current` selector are owned by root (or the platform's protected system owner), readable by the dedicated service UID, and not writable by the daemon or interactive caller. Root/admin provisioning owns publication: an administrator-controlled installer/update operation validates an approved new snapshot, writes it into a new versioned file, fsyncs it, and atomically replaces the selector. Routine query requests cannot update state, and the daemon has read-only access. No state is selected from Git refs, the checkout, environment, caller path, or an untrusted request.

The current snapshot binds at minimum: monotonically increasing local generation, authority record/source identity, policy and scope provenance, operation, expiry bounds, selected candidate commit and tree, candidate SHA-256 materialization-manifest digest, runtime image digest, model artifact manifest digest, and current revocation generation/set. Publication uses temp-file + fsync + atomic rename in the protected filesystem; malformed, missing, or partially updated state fails closed. The daemon validates ownership/mode, schema, digest bindings, and generation consistency before use. The root-controlled updater is the only writer for the current selector and revocation snapshot; the query daemon is not an updater. A separate small replay-consumption cache may be daemon-owned mode 0700 because it records one-use invocation IDs, not the authoritative current decision. That cache cannot change selected authority, candidate, runtime, model, or revocation state.

The service reads the authoritative selector and revocation view at startup and again for each new invocation; it does not rely on a cache that could outlive an administrator update. It does not trust a request-supplied generation or a long-lived cached `revoked=false`. New decisions use the newest successfully committed generation. If the root-controlled updater cannot publish a complete next state, the previous complete generation remains selected; if the selector or its referenced snapshot is absent or inconsistent, the daemon fails closed. A hostile admin/root can still replace this state, outside the stated T1 adversary.

### 4.3 Restart and freshness

launchd `KeepAlive`/crash restart restores service availability, not freshness by itself. On every process start the service discards in-memory decisions and reloads the protected current selector and revocation view. It refuses service if either is missing, malformed, inconsistent, or unreadable. Before issuing a new child capability it re-reads or validates the current generation and revocation generation; the decision carries those generations and a short expiry.

The service invalidates all outstanding invocations when it exits. An OS process restart yields a new service instance identity/nonce; a capability from a prior instance cannot be accepted by a new instance. Under T1, caller-inaccessible state and the OS-provided clock protect the current view. T1 does not claim resistance to restoring a full old filesystem snapshot or to an administrator replacing protected state; that is a T2 rollback problem.

### 4.4 Candidate materialization

The protected selector names an exact approved commit, Git tree object, and independently computed SHA-256 materialization-manifest digest. The service obtains objects from a trusted, locally provisioned object source, not from the caller's writable worktree/object alternates. It verifies the commit-to-tree link and every tree/blob object against their selected object IDs, then writes only entries reachable from that tree into a fresh staging directory under the protected deployment root. The canonical manifest binds the sorted relative path set, permitted file type/mode, size, and SHA-256 of every file's bytes; it is protected alongside the selector. Git object identity identifies the source tree, while the SHA-256 manifest binds the bytes actually published for execution.

The materializer accepts only regular files and directories in the defined source format; it rejects symlinks, submodules/gitlinks, special files, path traversal, duplicate/case-colliding paths, and unsupported modes. Thus untracked and ignored files, worktree modifications, checkout hooks, `.git` config, alternates, and injected import files are excluded by construction. It verifies the complete staged path set and file digests against the tree before atomically publishing it. No code executes during materialization.

The published candidate tree is root-owned and read-only (including directories) for the full child lifetime. The service UID and caller cannot modify it. The child receives only the selected candidate root and a fixed import path. Release replacement uses a new versioned directory and atomic protected selector update; an active child retains its immutable version until exit.

### 4.5 Runtime image

The runtime image is separately versioned and identified by a canonical manifest digest over:

- controller/shim and query-controller code;
- interpreter executable and all linked runtime libraries;
- complete standard library;
- site packages and native extensions;
- transitive dynamic-library dependencies and loader/rpath configuration;
- import/bootstrap configuration, fixed entrypoint, and service launch configuration that affects execution.

Prefer a self-contained, pinned Python runtime distribution installed beneath a root-owned, non-caller-writable image directory. Every file and symlink target is checked against the manifest at installation and service startup; writable paths and symlink escapes are rejected. Code-sign verification establishes signer/build identity, while the manifest digest identifies exact bytes. The service launches with a fixed absolute executable, fixed working directory, minimal fixed `PATH`, `PYTHONNOUSERSITE=1`, isolated Python mode (`-I -S` with an explicit protected import list as needed), cleared `PYTHONPATH`/`PYTHONHOME`/virtualenv variables, and sanitized `DYLD_*`/loader environment. The candidate source and site-packages are not merged into one mutable path.

The complete runtime root remains caller-inaccessible and read-only through child exit. `/usr/bin/python3` alone is not a runtime image, and a code signature alone does not make a caller-writable Homebrew environment immutable. Image updates are administrator-installed as new digest-addressed releases; the protected selector advances atomically only after verification. If any file needed for execution is outside the verified closure, refuse the query.

### 4.6 Private authority channel and XPC

The caller's XPC request contains only operation/query/index request fields. It cannot submit a controller snapshot path, authority record, candidate/runtime/model selector, generation, revocation result, child PID, or capability. The service independently selects all of those values. Responses contain result data and stable errors, not a reusable authority token.

XPC is preferred for the public caller-to-service request because launchd owns the Mach service registration, XPC exposes peer audit/code identity for validation, and the server can enforce an explicit designated requirement. A client-side code-sign check of the server helps prevent a fake endpoint; server-side peer checking controls which clients may ask. Neither check is authority context. A user LaunchAgent or same-UID Unix socket is insufficient: the caller can own or replace its endpoint/process and may race or impersonate it. A Unix-domain socket is acceptable only if its parent/socket ownership and service identity are protected by the distinct service domain and peer credentials are checked; socket permissions alone do not authenticate a privileged decision.

For the service-to-child hop, the service creates a fresh pipe/socketpair after selecting current state, marks all unrelated descriptors close-on-exec, and passes only the intended endpoint to a child it directly spawns. The authority envelope is delivered over that private descriptor and is bound to invocation UUID, service instance nonce, selected snapshot/revocation generations, child PID plus process start identity, exact executable/runtime/candidate/model digests, query digest, operation, and a short deadline. The child verifies the envelope and its own launch identity before runtime/inference work.

### 4.7 Handle theft, proxying, reassignment, and replay

The ordinary caller never receives the service-to-child descriptor or authority envelope. It cannot duplicate a descriptor it does not possess; the supervisor does not serialize the capability through XPC or a caller-readable file. The service uses close-on-exec by default and explicitly passes one endpoint only to the child; it closes the parent copy after a successful handoff, inventories/ closes all unrelated inherited descriptors, and rejects any unexpected handle set.

The child is created directly by the trusted service, not by a caller-supplied launcher. The service binds the one-use invocation to the returned PID and process start identity and the exact protected executable identity, starting it by the fixed absolute path from the immutable image (or an equivalent descriptor-based launch supported by the chosen runtime). Before releasing authority data, the service verifies the spawned PID still names the expected image/code identity; if the selected macOS API cannot establish that fact, deployment validation must reject the design variant. The child consumes the envelope once before any query runtime construction; it rejects a mismatched process identity, invocation, digest, generation, or expiry. The supervisor records consumed invocation IDs in protected service state until expiry and treats duplicates as replay. On child exit, timeout, service restart, cancellation, or channel EOF, the invocation is invalidated and all endpoints close.

This prevents duplication/reassignment by the ordinary caller because it has no capability to proxy. The same-UID service child is part of the trusted service boundary and must not accept handles from the caller: only the supervisor creates the private pipe, the target child is selected before spawn, and identity is checked after spawn before accepting the first message. A request from the caller asks the service to perform a query; it does not delegate the capability to the caller's process. If implementation requirements force the capability to cross into an ordinary caller-controlled process, T1 is not met and the operation remains unavailable.

### 4.8 Model artifact selection

No model or checkpoint acquisition is authorized. The protected current snapshot names one exact already-available local model artifact release by semantic model revision and manifest digest. The manifest covers all checkpoint/shard bytes, tokenizer vocabulary/merges/config, model config, processor/preprocessor files, and any runtime-specific metadata used to produce the embedding space. The service resolves only beneath a root-owned, immutable model store, verifies the canonical path set and SHA-256 of every file before load, and checks the resulting model/semantic-space identity against the authorized revision.

The caller cannot select a cache path, symlink, model name alias, tokenizer/config override, or download fallback. Cache lookup is disabled or constrained to the selected immutable release. If no already-available artifact can be found and protected, deployment remains blocked at that separate availability prerequisite; do not download or substitute a model.

### 4.9 Clock and expiry

T1 assumes the host's macOS system clock is trustworthy enough for bounded validity checks and that the ordinary caller cannot change system time without crossing the administrator trust boundary. Use UTC wall-clock time for persisted `not_before`/`not_after` comparisons, reject missing/invalid time, and fail closed when the authorization expires. Use a monotonic clock for in-process timeout and elapsed-duration checks so normal wall-clock adjustments cannot extend a running invocation. Short-lived child capabilities also bind to the service instance and are invalidated on restart.

This is an explicit T1 host assumption, not evidence that the clock was already bound to a B05 controller. Resistance to privileged clock rollback or restored snapshots requires T2's independent anchor.

## 5. T2 status

This design is **T1 only**. It does not claim cryptographic rollback resistance against restoration of an older but internally valid state/runtime/model snapshot, privileged filesystem rollback, or a privileged clock rollback. Signatures, content hashes, monotonic counters stored in the same rollbackable filesystem, Git commit IDs, and service restart do not create a non-rollbackable latest-state oracle. T2 requires a separately designed and independently protected trust anchor (for example, an owner-controlled external monotonic authority or suitable hardware-backed counter with a defined recovery/update protocol). None is selected or provisioned here.

## 6. Future privileged/admin provisioning operations

These are design requirements only; none were performed:

1. Approve threat boundary and deployment owner, including the administrator/root exclusion and the observed account's `admin` membership.
2. Create a dedicated non-login OS service account and group with a stable UID/GID; document ownership and account recovery/removal.
3. Create a root-owned deployment parent and protected subdirectories with explicit owner, group, mode, ACL, flags, and no user-writable ancestor.
4. Install and verify the signed service executable, launch shim, runtime image, current-state schema/initial selector, and service-specific policy using a reviewed package/installer.
5. Create root-owned immutable candidate/runtime/model release directories; provision candidate bytes only from an independently approved exact tree and runtime bytes from an approved digest manifest.
6. Register the system LaunchDaemon and XPC/Mach service name with fixed executable, `UserName` service identity, restrictive environment, working directory, IPC policy, restart policy, and resource limits.
7. Configure and review designated code-signing requirements for server and any permitted client; validate server identity and client audit token at runtime.
8. Provision protected initial current authority and revocation generations; establish the root/admin-only snapshot publisher; verify atomic update, fsync/rename, ownership, and recovery/fail-closed behavior. This privileged publisher also handles subsequent authority/revocation updates; the query daemon receives read-only access.
9. If—and only if—an already-present exact model artifact is separately identified, copy/install it into immutable protected storage and verify every manifest digest. No acquisition step is included.
10. Perform owner-authorized deployment validation: UID/mode/ACL inspection, service identity and launch verification, caller substitution attempts, restart/currentness checks, descriptor custody/replay tests, and exact candidate/runtime/model digest checks. Keep real query disabled until all pass.
11. Document an administrator-only update procedure for signed service/runtime/candidate releases and current/revocation changes, with atomic activation and rollback behavior constrained to T1.

Each item requires a later explicit provisioning/adoption authorization. This design is not that authorization.

## 7. Rollback and removal plan

Future rollback/removal, also not executed:

1. Disable new query admission through the protected current selector and wait for or terminate supervised query children under the approved operator procedure.
2. Stop/unregister the B05 system LaunchDaemon and XPC/Mach service through the approved installer/admin procedure; confirm launchd no longer has a live service instance.
3. Preserve the last state, revocation, release manifests, and deployment logs as audit evidence under administrator-controlled retention before removal.
4. Remove the active service registration and binaries only after confirming no process uses the runtime/candidate/model image. Remove the dedicated account only after file ownership and any service recovery obligations are resolved.
5. Retain or securely dispose of protected state and local model bytes according to the separately approved data-retention decision; do not delete user source media or unrelated files.
6. Verify direct real-mode CLI remains fail-closed and no stale launchd registration or service endpoint remains.

## 8. Owner decision and acceptance gates

The design can meet T1 with a dedicated service identity and protected files; root need not execute query code. It cannot meet T1 in a caller-owned process. The current account's administrator membership must be explicitly reconciled with the intended adversary before deployment. A valid deployment must demonstrate all of the following against the exact deployed identities and digests: supervisor identity, caller-inaccessible live current/revocation state, restart reload, tree-only candidate materialization, immutable complete runtime image, authenticated caller/service and service/child boundaries, child binding and one-use invalidation, and exact already-present model artifact identity. Until then, direct real query remains blocked. T2 remains unsupported.

Independent security review evidence is recorded separately at `docs/agent-runs/run-20261004-h3-b05-protected-host-design/security-review-independent.json`.
