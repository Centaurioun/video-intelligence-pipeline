# Protected Host Phase A Capability Assessment

Task: `H3-B05-T1-PROTECTED-HOST-PHASE-A-READONLY-PREFLIGHT`
Plan branch / HEAD: `execution/h3-b05-t1-provisioning-plan-20261004` / `d97ed96078ea5a9ff3f0bb2095be5227594b0b1c`
Approved design: `4b1c418a5378cd27597a057abafdfa1188e74963`
Observed host: macOS 26.6.2 build 25G83, Darwin 25.6.0, arm64; Xcode 27.0 SDK 27.0.
Status: `PHASE_A_INVENTORY_COMPLETE`; model blocker retained. This does not approve provisioning.

## Capability facts

| Required fact | Classification | Local evidence and bounded conclusion |
|---|---|---|
| launchd system domain | `OBSERVED` | Installed `/usr/share/man/man1/launchctl.1` documents system domain operations and states the system domain can be queried by any user. Read-only `/bin/launchctl print system` and `/bin/launchctl list` used; no state-changing subcommand ran. |
| launchd plist semantics | `OBSERVED` | Local `/usr/share/man/man5/launchd.plist.5` documents `Label`, `MachServices`, and system-domain `UserName`/`GroupName`; these identity keys apply to services loaded into the privileged system domain. |
| service-account execution | `OBSERVED` | Same local plist manual documents `UserName` and `GroupName`. This establishes launchd configuration capability only. It does not create/select an account. No account name or UID/GID has been selected. |
| XPC/Mach listener APIs | `OBSERVED` | Selected Xcode SDK header `.../MacOSX.sdk/usr/include/xpc/connection.h` declares `xpc_connection_create_mach_service` (available macOS 10.7). SDK `launchd.plist.5` documents advertising names in `MachServices`. No service registered or started. |
| peer code requirement | `OBSERVED` | Same header declares `xpc_connection_set_peer_code_signing_requirement`, available macOS 12.0; host is macOS 26.6.2. It checks messages against a code-signing requirement. This proves API availability, not a deployed peer check. |
| peer process credentials | `OBSERVED` with caveat | `xpc/connection.h` declares `xpc_connection_get_pid`, `xpc_connection_get_euid`, and `xpc_connection_get_egid`. Public XPC headers do not expose a raw audit-token getter in the selected SDK (`NOT_OBSERVED`). `bsm/libbsm.h` does declare `audit_token_to_euid/pid/pidversion` conversions, but the XPC-connection-to-token accessor was not found. XPC peer code requirement plus PID/UID accessors are available; exact plan wording that XPC exposes raw peer audit token needs implementation-level reconciliation. |
| code-signing requirement support | `OBSERVED` | SDK Security headers declare `SecRequirementCreateWithString` and `SecCodeCheckValidity`; local `/usr/share/man/man1/codesign.1` documents requirement verification (`-R`). `/usr/bin/security find-identity -v -p codesigning` reported one valid Apple Development identity. Subject/fingerprint omitted from shared evidence; no private key read/exported and no binary signed. |
| process identity APIs | `OBSERVED` | SDK `libproc.h` declares `proc_pidinfo` and `proc_pidpath`; `sys/proc_info.h` defines `PROC_PIDTBSDINFO` and `proc_bsdinfo` fields for PID, UID/GID, and process start seconds/microseconds. `bsm/libbsm.h` declares audit-token PID/PID-version accessors. These are declarations, not exercised target-process validation. |
| descriptor inheritance / close-on-exec | `OBSERVED` | SDK `sys/fcntl.h` defines `O_CLOEXEC`, `FD_CLOEXEC`, `F_DUPFD_CLOEXEC`; `sys/spawn.h` defines `POSIX_SPAWN_CLOEXEC_DEFAULT`; SDK spawn manuals describe file actions including `posix_spawn_file_actions_adddup2`. No descriptor/child was created. |
| filesystem ACL/ownership behavior | `OBSERVED` (metadata only) | Current parent paths report root ownership/mode; `ls -leO@` showed no ACL entries for the three inspected parents. SDK `acl(3)` documents ACL APIs and cautions that not all filesystems support ACLs and some require administrator enablement. No effective-access/write test or ACL mutation occurred; inherited ACL and all-ancestor behavior remain `NOT_OBSERVED`. |
| system/data volume behavior | `OBSERVED` | `diskutil info /`, `mount`, `df` show sealed/read-only APFS root snapshot and a separate APFS Data volume mounted read-write (`protect, root data`). SIP reports disabled. No write test or inference from SIP alone. |
| signing identity suitability for protected deployment | `NOT_OBSERVED` | One valid Apple Development identity is present; final publisher identity, distribution policy, key custody, and match to future designated requirement are not frozen. No signing operation occurred. |

## Filesystem and capacity

- `/Library`: `root:wheel`, `drwxr-xr-x`, `sunlnk` flag.
- `/Library/LaunchDaemons`: `root:wheel`, `drwxr-xr-x`.
- `/Library/Application Support`: `root:admin`, `drwxr-xr-x`.
- `ls -ldeO@` printed no ACL entries on these parents. The caller's `admin` membership does not add group write bits in observed `0755` modes. No effective privilege test was performed.
- `df -h /`: 263 GiB available. `df -k`: 274610804 KiB available on the shared root/Data container. `diskutil info /`: 282280087552 bytes APFS container free. Point-in-time only.

## Trust baseline and direct CLI

Prior Milestone-A evidence plus fresh `stat` outputs show the observed checkout/controller-state/Homebrew runtime paths are owned by UID 501 and owner-writable; this supports mutability of those exact paths without a write test. This Phase A confirms the task shell runs as UID 501 inside a caller-owned repository worktree. A B05-specific active supervisor, protected current/revocation source, and private authority channel remain `NOT_OBSERVED`; no exhaustive launchd/process/IPC audit was performed.

`src/vip_fvs/cli.py::_load_query_authorization` statically ends in unconditional `QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE`; caller-generated complete-looking metadata cannot reach query runtime through current direct `query-local`. Existing test source `tests/vip_fvs/integration/test_product_index_query.py::test_query_local_rejects_caller_generated_policy_scope_provenance_before_runtime` asserts runtime/query calls remain untouched, but was inspected and not executed. No model or query engine loaded. This is static source evidence, not a fresh runtime behavioral test.

## Model artifact and stop condition

The bounded inventory enumerated the top-level entries in the existing Hugging Face and LM Studio cache roots and read only six small Hugging Face snapshot `config.json` metadata records (model type/architecture fields). It found no SigLIP-compatible family/configuration or filename in the permitted roots. Other model families were not considered substitutes. No candidate artifact path, completeness manifest, size, or digest is available. Retain `BLOCKED_TRUST_BOUNDARY_MODEL_ARTIFACT_NOT_OBSERVED` for these bounded roots; artifact presence or suitability elsewhere on the host remains `NOT_OBSERVED` and is not claimed absent.

## Limits and Phase B+ boundary

This inventory supports local platform API/documentation availability and observed path metadata only. It does not prove implementation correctness, compile/link/runtime behavior, effective ACL semantics, signing authority for a final publisher, exact XPC service identifier availability, or resistance to deliberate admin/root use. The interactive caller is observed as a member of `admin`, consistent with the approved design’s T1 exclusion; actual current elevation capability remains `NOT_OBSERVED`. No host-side mutation occurred. Any provisioning, publication, installation, service lifecycle change, signing, model load, or later admission requires separate explicit owner authorization.
