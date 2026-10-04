# H3-B05 Exact-Host Staging Plan

> **Authority boundary:** Future staging runbook only. It authorizes no host operation. Every privileged action requires a later, separate owner authorization bound to this exact plan revision, host, allowed stages, operator/provisioner, window, and recovery contact. No host mutation was performed while creating this plan.

**Goal:** Resolve the exact macOS host identity, filesystem, launchd, environment, and XPC trust facts needed to stage the B05 supervisor without admitting a real model or real archive work.

**Architecture:** Use a system-domain LaunchDaemon under a dedicated service identity, a protected application-support root, a first-executable native environment scrubber, and mutually authenticated XPC code requirements frozen from the actual signed staging binaries. Exercise trust and filesystem boundaries with synthetic local fixtures and a no-model stub only where the approved B05 architecture permits it. Stop at every failed or ambiguous gate.

**Tech Stack:** macOS 26.6.2 build 25G83 arm64; system launchd; Directory Services through a separately evidenced provisioner; protected filesystem metadata and effective-access checks; native executable signing; XPC peer code-signing requirements; local synthetic test harness.

**Inputs (immutable evidence refs):**

- Provisioning plan: d97ed96078ea5a9ff3f0bb2095be5227594b0b1c
- Phase A: 2d138a1a19bd3ae68d0d7183294d6a3458143e8f
- Phase B/C packet: bee6a8dae9dfd7080a24696fe80f772b3677e382
- macOS platform validation: 6de8a42edef75cc545056a690fd97962cdc65fe6
- XPC/code-sign audit: d5a94d5a0c625579fac2cd9840a45a773dee85fc
- Approved design referenced by the provisioning plan: 4b1c418a5378cd27597a057abafdfa1188e74963

## Global constraints

- Host target is macOS 26.6.2 / build 25G83 / arm64; re-identify it at S0 and stop on any mismatch.
- Current observations are historical evidence, not live collision clearance. Repeat exact-host checks immediately before each authorized write.
- Proposed identity is vipb05svc with primary group vipb05svc; UID/GID remain managed/dynamic and unassigned.
- System label: com.centaurioun.video-intelligence-pipeline.b05.supervisor; Mach service: com.centaurioun.video-intelligence-pipeline.b05.query.
- Protected root: /Library/Application Support/Video Intelligence Pipeline/B05.
- Do not infer a service-account recipe from dscl primitives or the presence of sysadminctl. Their complete supported workflow and required account properties were not established on this host.
- Observed Apple Development identity (Team ID 67CW4SFWPM) is development-only evidence and is not approved deployment authority. Use only a later explicitly approved staging identity.
- Never put private-key material, credentials, or secrets in repository evidence. Record public signing identity facts and requirement strings only.
- A plist cannot clear inherited environment. A root-controlled first-executable scrubber with a proven pre-runtime loader boundary is mandatory.
- No service request may carry authority, selector, generation, path, PID, capability, revocation, or release fields.
- Every denial is fail-closed. No fallback to process name, filesystem path alone, socket/Mach permissions alone, PID alone, or UID/GID alone.
- No model download, model load, provider request, cloud egress, protected/archive media, Gate promotion, or real query. Trust staging may use a synthetic no-model stub only if the approved architecture permits it.
- HOST_TRUST_STAGING_COMPLETE and MODEL_ARTIFACT_ADMITTED are separate states. Host trust staging does not admit a model, authorize real archive access, or promote B05.
- Each stage writes a timestamped, operator-attributed receipt with authorization reference, exact commands/tool versions, exit status, before/after state, digests, and evidence paths. Redact secrets.

## Exact-host staging sequence

Stages are sequential. “Go” permits only the next listed stage within a later authorization’s allowed scope. It never expands authority. The machine-readable form is in docs/agent-runs/run-20261005-h3-b05-host-staging-plan/stage-gates.json.

### S0 — Exact-host preflight and collision recheck

- **Privilege needed:** Read-only; no elevation.
- **Files/state changed:** Evidence receipt only. No account, protected path, plist, launchd, signing, or model state.
- **Steps and exact verification:** Record /usr/bin/sw_vers -productVersion, /usr/bin/sw_vers -buildVersion, /usr/bin/uname -m, operator UID/groups, effective Directory Services search policy, local and effective lookups for proposed account/group, exact service label, protected-root and every ancestor’s existence/type/owner/mode/ACL/flags/symlink resolution, relevant signing identities, and current service/Mach endpoint observations. Use only read/query forms documented on this host (prior evidence used dscl . -read, id, and launchctl print system/<label>). Record query scope and limitations; do not claim exhaustive namespace clearance from a local-node lookup. Recheck all names, paths, IDs, endpoint namespace, and tool/manual versions.
- **Rollback prerequisite:** None; read-only. Preserve the receipt.
- **Stop condition:** OS/build/architecture mismatch; any matching or ambiguous user/group/UID/GID/label/path/endpoint; unexpected ancestor/ACL/flag/symlink/volume state; inability to observe effective search policy or a required trust primitive; or owner threat boundary no longer accurate.
- **Go:** Exact host confirmed and collision/path review is unambiguous for the explicitly recorded scope. This does not authorize S1 writes.

### S1 — Service account and group provisioning

- **Privilege needed:** Specifically authorized account administrator or managed-device provisioner; exact level depends on selected mechanism. No generic sudo recipe is supplied.
- **Files/state changed:** Directory Services identity records and provisioner audit/receipt state; no launchd or protected-root state.
- **ACCOUNT_PROVISIONER_SELECTION_GATE (hard gate):** Before execution, select a supported macOS 26.6.2 workflow from exact-host evidence. Required evidence: (1) primary Apple or organization MDM/installer documentation for this exact OS/build and mechanism; (2) exact approved operation manifest and accountable operator; (3) disposable staging-identity rehearsal or equivalent documented non-production validation showing account/group creation and removal semantics; (4) proof of managed UID/GID allocation and uniqueness over the effective search policy; (5) proof of no usable interactive credentials and disabled applicable login paths; (6) verified shell and no-home behavior; (7) measured SecureToken state and confirmation it is not enabled solely for launchd; (8) primary-group and supplementary-group outcome; (9) recovery/removal method and ownership-impact inventory. Record exact tool/version and source excerpt/hash. A binary’s presence, older macOS recipe, or hand-built dscl writes are not evidence. Current status: UNRESOLVED / no mechanism selected. Candidate category only: exact-host documented and owner-approved MDM/installer managed-account workflow, if all required properties are evidenced. Neither dscl record writes nor sysadminctl is selected.
- **Steps and exact verification:** After the gate passes and authorization names the mechanism, create the service identity with managed unique IDs and primary group. Query effective account/group resolution; require exactly one mapping each, nonzero unique numeric UID/GID, UID different from interactive UID 501, no admin/caller-specific memberships, no unexpected supplementary groups, and the approved non-login/no-usable-credential/no-caller-home/SecureToken policy. Preserve provisioner audit output without secrets.
- **Rollback prerequisite:** Provisioner-supported account/group reversal has been tested or documented; enumerate owned files and consumers first. Do not delete records as ad hoc recovery.
- **Stop condition:** Selection gate incomplete; fixed/unmanaged IDs required without a new decision; collision, duplicate or ambiguous identity; interactive credential, caller-owned home, SecureToken, admin/caller-group membership, or supplementary-group result violates policy; or rollback/record semantics unknown.
- **Go:** Exact account and group resolve consistently and all properties are evidenced. Keep account deletion as a separate final rollback action.

### S2 — Protected-root creation and ownership/mode/ACL validation

- **Privilege needed:** Explicitly authorized host administrator/root through the approved staging mechanism.
- **Files/state changed:** Creates /Library/Application Support/Video Intelligence Pipeline/B05 and reviewed directory manifest beneath it. Proposed classes: root:wheel-controlled deployment, state/snapshots, state/revocations, candidate/runtime/model releases, staging, and evidence/log retention; service-writable run/ limited to non-authoritative replay/cache state. Freeze exact modes and ACLs only after disposable-fixture testing.
- **Steps and exact verification:** Recheck each ancestor with no-follow semantics immediately before creation. Create only manifest paths using the selected reviewed installer/provisioner operation; no inline unreviewed shell recipe. Independently record owner, group, mode, ACL, flags, type, mount, and symlink resolution for every component and ancestor. Run caller- and service-identity access tests on disposable sibling fixtures: caller writes to all protected paths fail; service writes only to approved run/ succeed; service writes to authority, release, deployment, plist, and evidence roots fail. Confirm no component is caller-writable and no ACL inheritance grants unexpected access.
- **Rollback prerequisite:** Capture empty/absent state and verify a non-destructive containment path before creation. Protected state is preserved by default; a separately reviewed recovery/archive location and evidence-retention decision must exist before removal.
- **Stop condition:** Existing target path, unexpected ancestor, symlink substitution, caller-writable ancestor/grant, failed effective-access test, unclear inheritance/flags, or unverified ownership/mode.
- **Go:** Manifest and access tests match exactly. Do not put model artifacts under the root in this task.

### S3 — Staging binary build, approved signing identity, and identity freeze

- **Privilege needed:** Build is non-privileged; writing protected staging uses the authorized staging publisher. Signing requires access to an explicitly approved staging signing service/identity; no key export is permitted.
- **Files/state changed:** Versioned synthetic supervisor/client/scrubber binaries and public manifests under a non-live staging directory. No LaunchDaemon plist install or registration.
- **Steps and exact verification:** Build from recorded source revision with locked toolchain and dependency closure. Use a synthetic no-model handler only if the approved architecture explicitly allows it. Sign with a future owner-approved staging identity; do not reuse the observed Apple Development identity by default. Verify signatures, signing identifier, Team/developer identity, designated requirement, executable hash, build/source revision, entitlements, and runtime closure from actual signed files. Derive each final requirement from the actually signed staging binary’s designated requirement using the exact-host documented signing inspection tool; capture the full requirement string and tool output. Freeze client and server requirement strings, binary hashes, signer identity, OS build, and manifest together before any XPC test. Requirements cannot be guessed from a certificate label or copied from an earlier build.
- **Rollback prerequisite:** Quarantine/disable staged version and preserve its manifest, signature inspection output, and build logs; do not overwrite a prior version.
- **Stop condition:** No explicitly approved staging identity; Apple Development identity treated as deployment approval; missing/invalid signature; requirement or identifier ambiguity; untracked runtime dependency; private key copied/exported; synthetic stub not permitted by approved architecture.
- **Go:** Exact signed client/server/scrubber digests and designated requirements are frozen. This is staging identity only and does not approve production/deployment signing.

### S4 — First-executable environment scrubber validation

- **Privilege needed:** Build is non-privileged; running under launchd-like staging conditions needs only the privilege required for disposable test identity and isolated fixture.
- **Files/state changed:** Staging scrubber test fixtures and evidence only; no live plist or service registration.
- **Requirements and exact verification:** Signed native scrubber is the first executable and root-controlled. Its loader/runtime boundary must prevent environment-controlled code from running before scrub logic. It must not invoke a shell, interpreter, plugin, or runtime selected from mutable inputs. In a deliberately contaminated staging launch, prove the supervisor sees only the exact allowlist frozen from the packet (PATH=/usr/bin:/bin, HOME=/private/var/empty, TMPDIR=<protected-root>/run, LANG=C, LC_ALL=C, PYTHONNOUSERSITE=1, PYTHONDONTWRITEBYTECODE=1) and no other inherited variables. Inject and observe rejection/removal of PATH overrides; DYLD_*; Python/module/site/venv paths; model/cache variables; provider credentials; config overrides; caller-controlled HOME-derived authority; and every additional dangerous variable found by repository search. Verify CWD, argv, file descriptors, runtime/import paths, and actual first instruction/exec chain. Plist EnvironmentVariables is additive setup only and cannot satisfy this test.
- **Rollback prerequisite:** Staging-only fixture can be removed without touching protected live state; preserve failing environment captures with credentials redacted.
- **Stop condition:** Any unreviewed variable reaches service; loader injection can occur before clearing; interpreter/import/runtime is selected by caller input; allowlist differs; or proof depends only on plist configuration.
- **Go:** Independent observation proves the first-executable boundary and exact environment contract on the target build.

### S5 — LaunchDaemon plist preparation and offline validation

- **Privilege needed:** Non-privileged authoring/validation in staging; publication into protected staging uses the authorized publisher.
- **Files/state changed:** One versioned staging plist and its digest/validation receipt. Nothing in /Library/LaunchDaemons; no system registration.
- **Steps and exact verification:** Prepare plist for label com.centaurioun.video-intelligence-pipeline.b05.supervisor, UserName=vipb05svc, GroupName=vipb05svc, InitGroups=false, ProgramArguments beginning with fixed scrubber path, approved fixed working directory, MachServices entry com.centaurioun.video-intelligence-pipeline.b05.query, RunAtLoad=false, KeepAlive=false, ProcessType=Background, and only reviewed additive environment allowlist. Standard input/output/error are /dev/null; use reviewed unified-logging policy. Omit unsupported or unmeasured resource limits. Validate structure/key types with target-release property-list tooling, verify exact launchd manual semantics, then inspect every referenced file/parent/ancestor and staged digest. Confirm plist is root-controlled and not writable by service/caller.
- **Rollback prerequisite:** Staging plist is versioned and can be quarantined independently; no system-domain registration exists.
- **Stop condition:** Validation warning/error, unexpected key, unresolved path, identity mismatch, launchd manual mismatch, first executable is not scrubber, or plist/env configuration substitutes for scrubber proof.
- **Go:** Frozen plist digest and offline validation receipt match exact approved binaries and paths.

### S6 — System-domain registration

- **Privilege needed:** Explicitly authorized root/admin operation.
- **Files/state changed:** Installs frozen plist at /Library/LaunchDaemons/com.centaurioun.video-intelligence-pipeline.b05.supervisor.plist with reviewed root:wheel metadata, then registers exact system-domain service. No boot-time or keepalive start policy.
- **Steps and exact verification:** Re-run S0 collision checks and S2 path/ACL checks; compare installed plist hash to S5; confirm system-domain and UserName/GroupName support from exact local manuals. Use only the locally documented target-release registration form, recorded verbatim in the later authorized run sheet (candidate documented form in supplied evidence: launchctl bootstrap system <plist-path>). Query with launchctl print system/com.centaurioun.video-intelligence-pipeline.b05.supervisor; inspect state and prove no unexpected second label/job/endpoint. Never use invalid mixed bootout system/<plist-path>.
- **Rollback prerequisite:** Exact matching documented bootout form verified for this OS, tested in disposable staging, and immediately available; retain prior absent-state receipt and frozen plist hash.
- **Stop condition:** Collision, digest mismatch, unsupported lifecycle form, plist metadata mismatch, unexpected launch state, or inability to immediately disable/bootout.
- **Go:** Only intended job is registered in system domain; admission remains test-only and no model is loaded.

### S7 — Process UID/GID and supplementary-group verification

- **Privilege needed:** Read-only process observation; service start/registration remains under S6 authorization.
- **Files/state changed:** Process identity and launch evidence only; no identity record changes.
- **Exact verification:** Observe actual supervisor credentials from an independent host-side source and compare numeric EUID, primary EGID, and complete supplementary-group vector to S1. Verify effective user/group resolution, executable hash/designated requirement, parent/launch identity, and startup CWD. Confirm no root, admin, interactive-user or unexpected group membership. Test InitGroups=false behavior rather than infer the vector from plist syntax.
- **Rollback prerequisite:** Verified disable and bootout path; capture process evidence before stop unless continued execution is unsafe.
- **Stop condition:** Unknown/missing/extra group, wrong UID/GID, root execution, mismatched executable, or evidence source cannot establish live process vector.
- **Go:** Actual process identity matches frozen account decision exactly.

### S8 — Mach/XPC listener bring-up

- **Privilege needed:** Authorized staging service start; no extra privilege beyond registered service/operator observation.
- **Files/state changed:** Ephemeral launchd Mach registration, XPC listener/process state, test logs. No protected authority state, model, or production endpoint.
- **Exact verification:** Build/launch real staging listener on advertised Mach service. Confirm launchd check-in and listener readiness on exact build. Verify privileged system Mach-service selection, connection-bound peer requirement setup before accepting requests, message-bound SecCodeCreateWithXPCMessage on received messages, and peer PID/EUID/EGID as connection-derived supplemental facts. Demonstrate listener stop/bootout and endpoint absence. Separately prove a same-name fake user endpoint cannot satisfy client’s server requirement. No query/model construction during hello.
- **Rollback prerequisite:** Capture endpoint/process state and prove bootout/disable path from S6.
- **Stop condition:** Listener/check-in failure, endpoint namespace ambiguity, missing message-bound code evidence, requirement setup failure, fake endpoint accepted, or reliance on name/PID/UID/GID/socket mode alone.
- **Go:** Real listener and fail-closed endpoint behavior pass on exact host; no request or model work is admitted.

### S9 — Client/server code-requirement verification

- **Privilege needed:** Non-privileged test client plus authorized listener; signing operations remain subject to S3.
- **Files/state changed:** Requirement comparison/test receipts only; no signing identity or key mutation.
- **Exact verification:** Re-read requirements from frozen actually signed staging binaries; compare byte-for-byte to S3 frozen designated requirement strings, signing identifiers, and Team/developer identity. Configure client’s expected server requirement and server’s expected client requirement before resume/send/dispatch. Verify setup/compile failure, missing requirement, wrong requirement, or identity lookup failure fails closed. Capture tool/API versions and binary hashes. Requirement values identify these binary signatures, not bundle labels or observed development identity.
- **Rollback prerequisite:** Requirements and binary digests are versioned together and staging version can be disabled without deleting evidence.
- **Stop condition:** Exact string drift, requirement not derived from signed binary, signer approval ambiguity, requirement setter failure, or private-key material requested for evidence.
- **Go:** Both directions enforce frozen requirements on exact signed binaries.

### S10 — XPC adversarial peer and request matrix

- **Privilege needed:** Authorized staging test operator; adversarial fixtures run only in disposable local accounts/processes.
- **Files/state changed:** Test fixtures and machine-readable result evidence; no account cleanup without separate authorization.
- **Exact verification:** Execute every case in adversarial-matrix.json: valid client; wrongly signed client; unsigned client; wrong UID; wrong EGID when EGID is in the frozen caller policy (otherwise record the explicit evidence-only policy and test disposition); same-user untrusted executable; fake endpoint; copied user LaunchAgent; malformed request; authority-field injection; stale PID/reuse; plus authority-state write probes in S11. Every denial must occur before authority lookup, child creation, query/model construction, or release of protected data. Client may send at most a non-sensitive hello before server identity succeeds. Capture exact requirements, build hashes, OS, connection-derived identity and side effects. Repeat stale-PID/reuse with a newly created connection; never authenticate by PID.
- **Rollback prerequisite:** Disable/bootout ready; disposable accounts/fixtures enumerated; logs contain no secrets or capabilities.
- **Stop condition:** Any expected rejection is accepted, any downstream side effect occurs on denial, stale/reused PID authenticates, test is flaky/unobservable, or excluded fallback supplies trust.
- **Go:** Every expected accept/reject and global fail-closed assertion passes; otherwise no admission and preserve failure evidence.

### S11 — Authority-state write-permission attack tests

- **Privilege needed:** Authorized test operator for caller/service identities; root/admin remains trusted publisher and is outside T1 attacker tests.
- **Files/state changed:** Disposable sibling fixtures only; live authority state remains unchanged. Record results and before/after digests.
- **Exact verification:** As ordinary caller, attempt create/replace/truncate/rename/delete/symlink/ACL/mode changes against current selector, snapshots, revocations, deployment code, plist, candidate/runtime/model release directories and manifests; each is denied. As service identity, attempt same operations against every authoritative object and release; each is denied. Prove service can write only designated run/ replay/cache objects, with no authority selectors or capability material. Compare exact pre/post digests, generations, ownership, ACL, flags and symlink targets; authoritative bytes/state remain unchanged. Verify disposable fixture writes do not touch live authority.
- **Rollback prerequisite:** Test against disposable copies/siblings with verified cleanup; preserve live protected state and immutable evidence.
- **Stop condition:** Any write succeeds outside approved non-authoritative run state; authoritative digest/generation changes; access result cannot be attributed; or a test mutates live authority.
- **Go:** All attacks fail without state change, and permitted run-state writes are narrowly verified.

### S12 — Rollback

- **Privilege needed:** Separate explicit rollback authority for each state-changing action; exact level depends on approved host tool. No bundled cleanup.
- **Files/state changed:** Only the specifically authorized layer at a time. See rollback-map.json; protected authority state is preserved by default.
- **Exact verification:** First disable new admission using separately validated control; if unavailable, use pre-authorized emergency system-service containment. Confirm new requests fail closed. Capture volatile process/child identity, open handles, endpoint, invocation/generation metadata (never capability bytes), logs and digests before termination when safe. Stop/drain service and children; verify none retain protected paths. Then, only if separately authorized, boot out exact system-domain service using verified exact-target form; verify job and endpoint absent. Plist removal, staging/runtime/binary removal, protected-state retention/archive/removal, group removal, and account removal are independent decisions with separate evidence and authority. Account deletion is last and separate.
- **Rollback prerequisite:** Before S1, record account restoration/deletion semantics. Before S2, define protected-state retention and recovery custody. Before S3/S5, preserve prior plist/binary absent-state and digests. Before S6/S8, validate emergency disable/bootout and process/child termination. No rollback begins without applicable prerequisite and operator-bound authorization.
- **Stop condition:** Admission cannot be disabled; process identity or handles remain; bootout target ambiguous; evidence would be overwritten; protected-state custody unclear; UID/GID has acquired unrelated ownership; or rollback would silently remove/restore revocation state. Escalate and preserve host state.
- **Go:** HOST_TRUST_STAGING_COMPLETE may be recorded only if all authorized trust stages and rollback exercise pass. MODEL_ARTIFACT_ADMITTED remains independently gated and is not implied.

## Account, signing, environment, and model gates

- **ACCOUNT_PROVISIONER_GATE:** ACCOUNT_PROVISIONER_SELECTION_GATE unresolved until all S1 evidence is filed and independently checked. No creation command is currently approved or supplied.
- **PROTECTED_ROOT_GATE:** S0/S1 pass; S2 path manifest, effective access, and ACL/ancestor checks pass.
- **SIGNING_GATE:** Separate owner-approved staging signing identity is selected; actual signed binaries yield frozen designated requirements; no private key enters repository evidence.
- **ENVIRONMENT_SCRUBBER_GATE:** First-executable loader protection and contaminated-environment proof pass on target build. Plist-only scrubbing fails this gate.
- **LAUNCHD_GATE:** Offline plist validation, protected metadata, exact system-domain lifecycle form, and disable/bootout recovery proof pass.
- **PROCESS_IDENTITY_GATE:** Live UID, primary GID, supplementary groups, executable identity, and CWD match frozen policy.
- **XPC_GATE:** Real listener, both directional peer requirements, message-bound code identity, fake endpoint rejection, request schema, and all adversarial tests pass fail-closed.
- **HOST_TRUST_STAGING_COMPLETE:** Host trust boundary only. No model or archive use is inferred.
- **MODEL_ARTIFACT_ADMITTED:** Separate later authorization and artifact-evidence gate; remains false unless independently granted and verified.

## Rollback order

Actions are deliberately separate and non-destructive by default:

1. Disable new admission and verify denial.
2. Capture volatile evidence when safe; never capture capability bytes.
3. Stop/drain supervisor and children; verify no holders remain.
4. Boot out exact service using host-verified form; verify endpoint/job absent.
5. Remove installed plist only under separate authority.
6. Remove staged binaries/runtime only under separate authority and only after no process holds them.
7. Preserve protected state and evidence. Any archive or deletion requires its own retention decision and authorization.
8. Remove group only under separate authority after checking membership and all file ownership.
9. Remove account last, in a separate authorized action after confirming no remaining process, file, launchd reference, or recovery dependency uses its UID.
10. Verify direct query-local CLI remains fail-closed. No step may restore revoked authority or lower a generation.

See docs/agent-runs/run-20261005-h3-b05-host-staging-plan/rollback-map.json.

## Execution handoff and scope boundary

This plan is ready for owner review only. Future execution must start with a new authorization receipt bound to this exact plan hash and host/build. A change to OS build, provisioner, signing identity, filesystem policy, scrubber, plist, binaries, or peer requirement invalidates dependent gates and requires reconciliation before continuing. This document and its review do not authorize S0–S12 execution.
