# H3-B05 macOS 26 platform primitive validation

**Task:** `H3-B05-T1-MACOS-26-PROVISIONING-PRIMITIVES-VALIDATION`
**Status:** `B05_PLATFORM_PRIMITIVES_PARTIALLY_UNRESOLVED`
**Validation mode:** read-only local target-OS manual review and read-only command behavior
**Input provisioning plan:** `d97ed96078ea5a9ff3f0bb2095be5227594b0b1c`
**Input Phase A:** `2d138a1a19bd3ae68d0d7183294d6a3458143e8f`
**Input Phase B/C packet:** `bee6a8dae9dfd7080a24696fe80f772b3677e382`

No account, group, plist, directory, launchd service, Mach service, credential, or SecureToken state was created or changed. No command requesting privilege or administrator authentication was executed. The only repository writes are the evidence files in this directory.

## Host and direct observations

Fresh local observations on 2026-10-04:

| Observation | Result |
|---|---|
| `sw_vers -productVersion` | `26.6.2` |
| `sw_vers -buildVersion` | `25G83` |
| `uname -m` | `arm64` |
| `uname -r` | `25.6.0` |
| Tool paths | `/bin/launchctl`, `/usr/bin/dscl`, `/usr/sbin/sysadminctl`, `/usr/sbin/dseditgroup`, `/usr/bin/dscacheutil` |
| Exact proposed user lookup | `dscl . -read /Users/vipb05svc ...` returned `eDSRecordNotFound`; `id vipb05svc` returned `no such user` |
| Exact proposed group lookup | `dscl . -read /Groups/vipb05svc ...` returned `eDSRecordNotFound` |
| Exact launchd service lookup | `launchctl print system/com.centaurioun.video-intelligence-pipeline.b05.supervisor` reported the service not found (exit 113); the command is a query only |

These lookups cover the local Directory Services node and exact system-domain launchd service query. They do not prove absence in every network/MDM search domain or every Mach bootstrap namespace. Recheck names and identifiers immediately before any separately authorized provisioning operation.

## Classification key

- `VERIFIED_SUPPORTED`: exact target-OS manual documents the configuration/command semantics. This does not prove a future deployment or runtime result.
- `SUPPORTED_WITH_CAVEAT`: the manual documents a related primitive, but a required property still needs staging/runtime evidence or an additional trusted component.
- `NOT_OBSERVED`: local documentation or read-only behavior does not establish the required property for this host/release.
- `UNSUPPORTED`: the proposed primitive does not provide the requested behavior under the documented semantics.

## Primitive results

| Needed primitive | Classification | Evidence and limit |
|---|---|---|
| Service/noninteractive account creation mechanism | `NOT_OBSERVED` | Local `dscl(1)` describes general Directory Services record/value create, change, and delete operations, but not a supported macOS 26 one-step service-account workflow with the required authentication, home, shell, group, and token properties. `/usr/sbin/sysadminctl` exists but the host has no `sysadminctl(8)` manual entry. Presence of a binary is not a supported recipe. The approved packet explicitly prohibits guessing a series of `dscl` writes. Select and verify an MDM/installer or other supported host workflow before any account operation. |
| Dynamic UID/GID assignment | `NOT_OBSERVED` | No local target-OS manual found that establishes a dynamic allocator contract for the proposed account and group or a collision-safe policy over the effective Directory Services search policy. Do not assign fixed numbers or infer allocation behavior. Resolve unique numeric IDs after an approved provisioner creates a disposable staging identity. |
| Non-admin and caller-group exclusion | `SUPPORTED_WITH_CAVEAT` | Directory Services read operations can inspect local records; `dseditgroup(8)` documents group read/edit/checkmember operations. These tools do not by themselves prove effective membership across all configured search nodes or runtime credential groups. Recheck effective search policy and staging credentials. The new account/group are absent from the local node at this observation. |
| Disabled interactive authentication / unusable password | `NOT_OBSERVED` | The `dscl(1)` example documents setting `UserShell` to `/usr/bin/false`, but explicitly that is only a shell attribute example. It does not establish that console, SSH, password, or other authentication paths are disabled, nor an approved no-usable-password operation. The packet correctly forbids treating a non-login shell as complete login hardening. |
| Shell and home behavior | `SUPPORTED_WITH_CAVEAT` | The `UserShell` attribute and `/usr/bin/false` example are documented by `dscl(1)`. The target account is absent; the manual does not establish a complete login policy or prove how an empty/no-home field behaves for this service identity. Use no account home if the selected supported provisioner allows it; otherwise first verify the proposed root-owned `/private/var/empty` handling in staging. |
| SecureToken policy | `NOT_OBSERVED` | No local `sysadminctl` manual or target-account record was available to validate SecureToken behavior for this account. Packet intent is “not required; do not enable solely for launchd.” Preserve that as a policy constraint; do not infer that provisioning automatically leaves SecureToken absent. |
| Group membership initialization | `SUPPORTED_WITH_CAVEAT` | `launchd.plist(5)` documents `InitGroups` as controlling `initgroups(3)`, default `true`, ignored if `UserName` is absent; `UserName` is ignored for agents. Thus the proposed system-service keys with `InitGroups=false` are syntactically and semantically documented. The manual does not prove that this yields exactly an empty/specified supplementary-group vector in the target process. Capture and validate effective UID, GID, and supplementary groups in separately authorized staging before admission. |
| launchd system domain | `VERIFIED_SUPPORTED` | `launchctl(1)` documents `system[/service]` as the system domain managing the root Mach bootstrap. Anyone may query it; root is required to modify it. This matches the proposed system LaunchDaemon domain. Read-only exact-service query was run; no B05 service was found. |
| `UserName` / `GroupName` | `VERIFIED_SUPPORTED` | `launchd.plist(5)` documents both as optional keys applicable to services loaded in the privileged system domain. If `UserName` is set and `GroupName` omitted, the primary group is used. The proposed explicit account and group names are valid key values, but the records and numeric resolution do not yet exist. |
| `InitGroups` | `SUPPORTED_WITH_CAVEAT` | Documented syntax/default/conditions above. Exact resulting supplementary groups remain a staging check. |
| `MachServices` | `SUPPORTED_WITH_CAVEAT` | `launchd.plist(5)` documents the `MachServices` dictionary as an advertised launchd service name; its daemon expectations say the process must check in for each advertised Mach service. The proposed name and boolean are structurally consistent with that documented facility. No plist was validated, name was registered, listener built, or peer identity enforced. A registered name is not authentication. |
| `bootstrap` / `bootout` / `print` lifecycle | `VERIFIED_SUPPORTED` for documented forms; no lifecycle operation run | `launchctl(1)` documents `bootstrap | bootout domain-target [service-path ...] | service-target`. The documented candidate forms are `launchctl bootstrap system /path/to/file.plist`, `launchctl bootout system /path/to/file.plist`, or `launchctl bootout system/<label>`; `launchctl print system/<label>` is a read/query form. System-domain modifications require root. The Phase-B/C rollback example `bootout system/<protected-launchdaemon-plist>` conflates a system service target with a path; do not use that form. Pick one documented form in the owner-authorized runbook and confirm the exact path/label before any future mutation. |
| Environment inheritance and scrubbing | `UNSUPPORTED` for plist-only scrubbing; `SUPPORTED_WITH_CAVEAT` for additive variables | `launchd.plist(5)` documents `EnvironmentVariables` as variables to be set before launch; it does not document an inherited-environment clearing key. Therefore `EnvironmentVariables` alone cannot satisfy the packet's clean-environment boundary. The packet's proposed first-executable `b05-envexec` plus protected loader boundary may satisfy it, but that launcher, loader policy, and contaminated-environment staging proof are not implemented or validated. Do not register until proven. |
| `WorkingDirectory` | `VERIFIED_SUPPORTED` | `launchd.plist(5)` documents that this optional key causes `chdir(2)` before execution. The proposed deployment directory does not exist yet; verify ownership, mode, ancestors, and existence in staging before launch. |
| `ProgramArguments` | `VERIFIED_SUPPORTED` for array semantics; `SUPPORTED_WITH_CAVEAT` for the proposed executable chain | `launchd.plist(5)` documents a string array passed as an argument vector and that it is required if `Program` is absent; with no `Program`, its first element is used as the executable. The proposed protected absolute `b05-envexec` path and arguments match that shape, but the file, path protections, signing/loader boundary, and exec behavior do not exist or have not been tested. No shell expansion is implied by a plist array. |
| Service process UID/GID expectations | `SUPPORTED_WITH_CAVEAT` | The manual documents launchd setup of UID/GID and the system-service `UserName`/`GroupName` keys. It does not provide evidence of the future process credentials without an account and staging launch. Verify process UID, primary GID, supplementary groups, executable identity, and start identity before admission. |

No primitive was classified as unconditionally unsupported where local documentation merely lacked evidence. `UNSUPPORTED` is scoped specifically to using launchd plist `EnvironmentVariables` as an inherited-environment scrub mechanism.

## Exact future-operation precondition checklist

Every item below is a hard precondition. None authorizes an operation by itself.

1. Obtain a separate explicit owner authorization naming this exact plan HEAD, approved design HEAD, target host/build, allowed operation set, authorized administrator/provisioner, maintenance window, recovery contact, and rollback authority. The Phase-B/C packet and this validation are not host-mutation authorization.
2. At the operation window, record `/usr/bin/sw_vers`, `/usr/bin/uname -a`, effective identity, current local account/group records, effective search policy, relevant launchd state, and filesystem/path state. Recheck exact user, group, label, Mach name, UID, and GID collisions. Any match or ambiguous lookup is a stop condition.
3. Select a supported macOS 26 account/group provisioning mechanism and retain its exact release-specific documentation and operation manifest. Do not use an inferred `dscl` write sequence. If it cannot establish noninteractive/no-usable-credential properties, stop and revise the reviewed identity decision.
4. Keep UID/GID managed/dynamic as approved. After disposable staging creation, prove exactly one effective account/group mapping, nonzero/nonnegative unique IDs, no duplicate IDs in effective search policy, UID distinct from caller, no `admin` or caller-specific group membership, and no unexpected supplementary groups. Do not continue on an unresolved identity map.
5. Verify the selected account login policy through the supported provisioner. Confirm no usable interactive credential, console/SSH/password paths disabled as required, non-login shell if supported, no caller-owned home, and the intended SecureToken state. Do not treat `/usr/bin/false` alone as sufficient.
6. Validate proposed `UserName=vipb05svc`, `GroupName=vipb05svc`, `InitGroups=false` in a staging plist against the exact local `launchd.plist(5)`. In a separately authorized staging launch, measure effective UID, primary GID, and supplementary groups; block admission on any mismatch.
7. Before installation, prove all plist, executable, interpreter/runtime, working-directory and ancestor paths exist, resolve without symlink substitution, and are non-writable by the account/caller. Validate the plist offline with the target OS property-list tooling and review exact key types/values.
8. Build and review the proposed first executable (`b05-envexec`) and its signing/loader constraints. In a deliberately contaminated staging launch, prove it scrubs inherited variables before any interpreter/import/runtime behavior and passes only the exact allowlist. If the loader boundary or variable allowlist cannot be proven, do not install/register.
9. Verify the Mach service implementation checks in using a supported API and applies independently tested peer authentication. Do not equate `MachServices` registration or name collision checks with peer trust.
10. Bind the approved staging plist to `/Library/LaunchDaemons/com.centaurioun.video-intelligence-pipeline.b05.supervisor.plist`, label `com.centaurioun.video-intelligence-pipeline.b05.supervisor`, and Mach name `com.centaurioun.video-intelligence-pipeline.b05.query`. Confirm the exact label and path immediately before lifecycle commands.
11. Use only a selected, owner-authorized documented lifecycle form: `bootstrap system <plist-path>` and matching `bootout system <plist-path>`, or `bootout system/<label>`. Do not use the packet's mixed `bootout system/<plist-path>` form. Keep `print system/<label>` as a read-only query. System-domain bootstrap/bootout require root; none was run in this task.
12. Before ending the authorized window, capture the prescribed before/after state and command exit evidence, verify stop/bootout behavior in staging, confirm service and Mach endpoint absence after removal, and preserve rollback/recovery evidence. A failed check blocks admission and triggers the approved containment path.

## Final receipt

| Field | Value |
|---|---|
| `TASK` | `H3-B05-T1-MACOS-26-PROVISIONING-PRIMITIVES-VALIDATION` |
| `STATUS` | `B05_PLATFORM_PRIMITIVES_PARTIALLY_UNRESOLVED` |
| `HOST_BUILD` | macOS 26.6.2 / build 25G83 / Darwin 25.6.0 / arm64 |
| `ACCOUNT_PROVISIONING` | `NOT_OBSERVED`; no supported complete service-account recipe in local docs |
| `UID_GID` | `NOT_OBSERVED`; managed/dynamic strategy retained; values unassigned |
| `LOGIN_POLICY` | `NOT_OBSERVED`; shell attribute example is documented, full no-credential policy is not |
| `SECURETOKEN_POLICY` | `NOT_OBSERVED`; packet policy is no token requirement/no enablement solely for launchd |
| `GROUP_POLICY` | `SUPPORTED_WITH_CAVEAT`; local-node exact name absent; effective membership/runtime supplementary groups require authorized staging validation |
| `LAUNCHD_SYSTEM_DOMAIN` | `VERIFIED_SUPPORTED` |
| `USERNAME_GROUPNAME` | `VERIFIED_SUPPORTED` for system-domain keys; future process resolution unobserved |
| `INITGROUPS` | `SUPPORTED_WITH_CAVEAT`; documented semantics, runtime group vector unobserved |
| `MACHSERVICES` | `SUPPORTED_WITH_CAVEAT`; documented registration contract; listener and peer validation unimplemented |
| `ENVIRONMENT_POLICY` | plist-only scrub `UNSUPPORTED`; first-executable scrub design `SUPPORTED_WITH_CAVEAT` pending staging proof |
| `LIFECYCLE_COMMANDS` | Documented candidate forms verified; no bootstrap/bootout executed; exact packet bootout path form rejected |
| `UNRESOLVED_ITEMS` | Account provisioner/credential disablement, dynamic UID/GID allocator, SecureToken state, no-home behavior for chosen provisioner, effective membership and `InitGroups=false` runtime result, launcher/loader scrub proof, service process identity, Mach listener/peer checks |
| `PRIVILEGED_OPERATIONS_EXECUTED` | `false` |
| `CODE_REVIEW` | `PASS` (independent read-only review; memo in `code-review.json`) |
| `PROBLEMS` | `B05-PROVISIONING-ACCOUNT-MECHANISM`; `B05-PROVISIONING-UID-GID-ALLOCATION`; `B05-PROVISIONING-LOGIN-SECURETOKEN`; `B05-PROVISIONING-ENVIRONMENT-SCRUB`; `B05-PROVISIONING-STAGING-IDENTITY` |
| `PUSH_STATUS` | `SUCCESS`; execution branch was pushed non-force; final receipt commit is included in the verified branch push. |
| `NEXT_ACTION` | Resolve the listed platform-specific Problems under a separately authorized staging plan before any host provisioning or service registration. |

## Repository push gate

`git diff --cached --check` passed. The workspace verifier completed with exit 1 and three failures: the local branch is not `main` (this task is intentionally on its requested execution branch), reference-pack source/map integrity, and absent local `prototypes/google-video-analyzer/.env.local`. The other verifier checks passed, including its high-confidence tracked-secret scan. These unrelated workspace conditions were left untouched; detailed result is in `pre-push-verification.json`.

## Evidence provenance

- Local manuals read on the observed host: `/usr/share/man/man1/launchctl.1`, `/usr/share/man/man5/launchd.plist.5`, `/usr/share/man/man1/dscl.1`, `/usr/share/man/man8/dseditgroup.8` (as installed). `sysadminctl` binary exists but no manual entry was available.
- Read-only command transcript and exact outputs are in `host-observations.json`.
- The B05 provisioning plan, Phase-A evidence, and Phase-B/C packet remain the content authorities for intended properties and stop boundaries at the input SHAs listed above; no prior PASS is represented as proof of host behavior.
