# B05 Phase-B/C Rollback Checklist

**Status:** Review-only prerequisites for future operations. Nothing below authorizes an operation.
**Authorization tag for each privileged operation:** `FUTURE_REQUIRES_EXPLICIT_OWNER_AUTHORIZATION`.

## Before any operation

- [ ] Bind the separate owner authorization to the exact provisioning-plan and Phase-A HEADs, this packet HEAD, target host/build, named operator, operation list, maintenance window, and recovery contact.
- [ ] Confirm the authorization explicitly covers the one operation to run. A service disablement authorization does not authorize account/group removal.
- [ ] Record an immutable before-state: exact account/group lookup results, UID/GID, group memberships, effective process list, launchd label/plist digest and registration state, every root/ancestor owner/group/mode/ACL/flags/symlink, mounted volume identity, and all existing protected-tree paths/digests.
- [ ] Re-run collision checks immediately before each operation. If any target now exists or its identity differs, stop and preserve it.
- [ ] Prepare a tested recovery plan and verify the recovery operator can access the host independently of the service being changed.

## Account/group creation

**Future operation:** `FUTURE_REQUIRES_EXPLICIT_OWNER_AUTHORIZATION` — create `vipb05svc` and its primary group through an exact, supported workflow only after `PLATFORM_COMMAND_REQUIRES_FINAL_VERIFICATION` is resolved.

Rollback prerequisites before creation:

- [ ] Capture a complete record of all pre-existing user/group directory attributes and effective memberships; prove neither proposed record exists.
- [ ] Record the newly allocated UID/GID and verify no record in the effective Directory Services search policy uses either value.
- [ ] Have a documented inverse in the same supported account-management system, with exact record identity and expected effects reviewed by the owner.
- [ ] Confirm no process, file, login item, Keychain/SecureToken material, or other service depends on the new identity.
- [ ] Confirm group removal is independently safe and the group has no members or owned files.
- [ ] Never infer that “account creation failed” because one query path did not find a record; reconcile every directory source before retry.

**Account removal is a separate future operation.** It must never be bundled with launchd disablement, plist removal, service-directory rollback, or group removal. It requires a separate explicit authorization, fresh usage/ownership checks, and its own recovery plan. Do not guess `dscl` or `sysadminctl` deletion syntax.

## Protected directory creation/publication

**Future operation:** `FUTURE_REQUIRES_EXPLICIT_OWNER_AUTHORIZATION` — create the B05 root and entries according to `protected-path-manifest.json`.

Rollback prerequisites before creating a directory or publishing a release:

- [ ] Confirm the exact path is still absent, ancestors are unchanged, no path component is a symlink, and the same APFS Data volume is mounted.
- [ ] Preserve the exact before-state for ACLs, flags, owners, modes, and all pre-existing siblings; do not replace an existing directory.
- [ ] Use a unique fresh staging/release name and verify every staged path/digest before publication.
- [ ] Establish whether any process has an open file or working directory under the subtree before removal or rename.
- [ ] Rollback may remove only entries created by the authorized operation whose ownership, type, path, and digest still match its receipt. Preserve unknown or changed entries for investigation.
- [ ] Authority rollback must preserve the latest revocation set and use a strictly increasing generation; no selector downgrade or restoration of revoked authority.

## Plist installation and service registration

**Future operation 1:** `FUTURE_REQUIRES_EXPLICIT_OWNER_AUTHORIZATION` — install the reviewed plist.
**Future operation 2:** `FUTURE_REQUIRES_EXPLICIT_OWNER_AUTHORIZATION` — register or start the system service.

Rollback prerequisites before installation/registration:

- [ ] Validate plist syntax and all resolved executable, account, group, Mach name, environment, path, ACL, and digest bindings offline.
- [ ] Confirm the exact label has no job and the exact plist path is absent. Capture the reviewed plist digest and expected owner/mode/ACL/flags.
- [ ] Prove executable, runtime, and state inputs already pass their gates; keep activation separate from installation.
- [ ] Confirm the exact job identity before any stop/disable operation: label, program path, UID/GID, Mach name, plist digest, and registration owner.
- [ ] Only stop/unregister a job if it is proven to be the job installed by this authorized operation; if identity differs or another owner has adopted it, stop.
- [ ] Remove the plist only after the service is stopped and the exact file digest/owner/path still match the installation receipt.
- [ ] Do not delete account/group records, releases, authority state, revocations, logs, or run data as part of service disablement. Preserve them until separately authorized and reviewed.

## Required separation and final state

- [ ] Service disablement/bootout is one operation; plist removal is another; tree cleanup is another; group removal is another; account removal is another.
- [ ] Before each operation, renew explicit owner authorization for its exact target and verify no later generation or successor service has taken ownership.
- [ ] Record before/after metadata, exact command or managed workflow, operator, time, result, and recovery reference. Redact credentials.
- [ ] If rollback cannot prove ownership of the target or reversibility, leave state intact, stop, and escalate for a new reviewed plan.

No privileged command or rollback operation was executed while preparing this checklist.
