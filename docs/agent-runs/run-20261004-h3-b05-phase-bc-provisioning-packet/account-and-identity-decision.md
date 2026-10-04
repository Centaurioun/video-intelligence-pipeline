# B05 Phase-B Account and Identity Decision

**Task:** `H3-B05-T1-PHASE-BC-PROVISIONING-PACKET-PREPARATION`
**Provisioning-plan HEAD:** `d97ed96078ea5a9ff3f0bb2095be5227594b0b1c`
**Phase-A HEAD:** `2d138a1a19bd3ae68d0d7183294d6a3458143e8f`
**Observed host:** macOS 26.6.2 (25G83), Darwin 25.6.0, arm64
**Disposition:** proposed identifiers selected; no host change performed.

## Proposed exact identifiers

| Role | Proposed value | Read-only collision result |
|---|---|---|
| Service account | `vipb05svc` | No result in `dscacheutil -q user -a name vipb05svc`, local `dscl` exact-name search, or prior bounded B05 identity inventory. |
| Primary group | `vipb05svc` | No result in `dscacheutil -q group -a name vipb05svc` or local `dscl` exact-name search. A same-spelled user and primary group are intentional and must be verified as separate record types. |
| launchd label | `com.centaurioun.video-intelligence-pipeline.b05.supervisor` | No exact string in read-only `launchctl print system`, active `launchctl list`, or `/Library/LaunchDaemons` filename inventory. |
| Mach/XPC service | `com.centaurioun.video-intelligence-pipeline.b05.query` | No exact string in read-only system launchd output or daemon plist filename inventory. The launchd view is a bounded collision probe, not a claim that macOS exposes an exhaustive global Mach-name registry. |

Names use the project owner/domain and B05 role to reduce collisions. Recheck exact names and directory/service state at the beginning of any separately authorized provisioning window. Any match is a stop condition; do not rename or remove the existing resource as part of this task.

## UID/GID strategy

**Selected strategy:** dynamic/managed UID and GID assignment by a separately authorized, supported host provisioning workflow. Do not reserve or invent fixed numeric values in this packet.

The read-only local Directory Services enumeration observed 133 user records with numeric `UniqueID` values from `-2` through `501`, and 163 group records with `PrimaryGroupID` values from `-2` through `702`. This includes system and special negative IDs. It does not establish an Apple-reserved service-account range or the allocation policy of an external MDM/directory source. The interactive caller is UID `501`, primary GID `20` (`staff`), and a member of `admin` (`80`). The chosen strategy therefore leaves numeric selection to the future authorized account manager and makes validation a hard gate.

### Required post-creation validation rule

Before any daemon registration, resolve the exact short name and primary group from the effective Directory Services search policy. Require exactly one account and one group; numeric IDs must be nonnegative, nonzero, not the caller UID/GID, and unique across the effective search policy. Confirm no existing user or group record shares either ID; confirm the account is not in `admin`, `staff`, or any caller-specific supplementary group; and confirm runtime credentials after a staging launch match the account and primary group with no unexpected supplementary groups. If the platform supplies unavoidable universal groups (for example, `everyone`), record the actual baseline and confirm they confer no write access to the protected root. Any unresolved mapping, overlap, or privilege membership blocks Phase C activation.

### Reconsideration trigger

Reopen this decision if the selected managed provisioner requires fixed UID/GID values; if MDM, network directory, or search-policy membership changes; if an ID or name becomes allocated; if `InitGroups=false` does not yield the required runtime group list; or if no supported account mechanism can guarantee the login and credential properties below. A new reviewed decision must precede host mutation.

## Exact intended account properties

- Standard, non-admin account; not a member of `admin` or of the interactive caller's supplementary groups.
- Non-interactive and unavailable for ordinary console, SSH, or password login.
- No usable password for interactive authentication; no password supplied on a command line, saved in shell history, or required for launchd execution.
- SecureToken is not required and must not be enabled just to run this daemon.
- Dedicated primary group, no caller-owned home directory, and no user-writable executable/runtime/state path.
- Use a non-login shell such as `/usr/bin/false` only if the exact account-management interface and target-release behavior are verified. Do not claim this shell alone disables every login path.
- Prefer no home directory. If the supported account service requires a home field, use a root-owned non-caller-writable empty system path only after verifying that exact path and semantics; never create or use a home in the caller's home tree.
- Launchd identity keys are explicitly `UserName=vipb05svc`, `GroupName=vipb05svc`, and `InitGroups=false`; verify effective process UID, GID, and supplementary groups before accepting a staging launch.

## macOS support and command boundary

The target's local `launchd.plist(5)` documents `UserName` and `GroupName` for system-domain services and documents `InitGroups` (default true; ignored without `UserName`). This supports launch-time identity selection and a way to avoid automatic `initgroups(3)` expansion, subject to a staging validation. It does not create the account or establish account authentication policy.

The local host has no `sysadminctl` manual entry. The local `dscl(1)` manual documents generic Directory Services create/change/delete operations, but the manual does not establish a supported, release-specific, one-step procedure for a service-only account with no interactive credential, no SecureToken requirement, no caller groups, and no caller-owned home. Apple's published [local-account setup documentation](https://support.apple.com/en-ie/guide/deployment/depca092ad96/web) addresses accounts created in Setup Assistant and managed administrator accounts; it does not establish this service-account contract for macOS 26.6.2. Therefore full property expressibility through a supported account-management workflow is **NOT_VERIFIED** for this exact host/release. Do not infer it from generic Directory Services keys.

**Future account operation:** `FUTURE_REQUIRES_EXPLICIT_OWNER_AUTHORIZATION`. The exact account/group creation command and credential-disabling mechanism are `PLATFORM_COMMAND_REQUIRES_FINAL_VERIFICATION`. An authorized operator must first identify the supported MDM or installer workflow, inspect its target-release documentation, and demonstrate the exact properties on a disposable staging identity. No `dscl`, `sysadminctl`, account, group, password, or SecureToken write was executed here.

## Evidence commands run read-only

- `/usr/bin/sw_vers`, `/usr/bin/uname -a`, `/usr/bin/id`, `/usr/bin/id -Gn`
- `/usr/bin/dscl . -list /Users UniqueID`, `/usr/bin/dscl . -list /Groups PrimaryGroupID`
- `/usr/bin/dscacheutil -q user -a name vipb05svc`, `/usr/bin/dscacheutil -q group -a name vipb05svc`
- `/bin/launchctl list`, `/bin/launchctl print system`, `/bin/ls -1 /Library/LaunchDaemons`
- `MANPAGER=cat man dscl`, `MANPAGER=cat man sysadminctl` (no manual entry), `MANPAGER=cat man launchd.plist`

All inventory was read-only. The numeric allocation and account-property decision is a proposal, not permission to provision.
