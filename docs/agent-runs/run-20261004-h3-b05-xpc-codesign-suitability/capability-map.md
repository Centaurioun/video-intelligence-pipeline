# H3-B05 T1 XPC Code-Signing Peer-Identity Suitability Audit

**Task:** `H3-B05-T1-XPC-CODESIGN-PEER-IDENTITY-SUITABILITY-AUDIT`

**Status:** `B05_XPC_IDENTITY_POLICY_FEASIBLE`

**Inputs:** Phase A `2d138a1a19bd3ae68d0d7183294d6a3458143e8f`; Phase B/C packet `bee6a8dae9dfd7080a24696fe80f772b3677e382`

**Observed host:** macOS 26.6.2 / build 25G83 / Darwin 25.6.0 / arm64
**Read-only boundary:** no signing, service install/registration, sudo, provider/network/model activity, key export, or private-key access.

## Decision

The target host's documented XPC APIs can enforce a code-signing requirement on the peer of a Mach-service connection, and XPC exposes the peer PID, effective UID, and effective GID. A client can connect to the named launchd Mach service in the privileged/system-service namespace and apply a peer code-signing requirement to the server connection. These mechanisms can distinguish an explicitly approved signed client/server pair from unsigned, wrongly signed, same-user untrusted, and user-domain fake endpoints without relying on process names or socket permissions.

The public XPC headers still expose no raw connection audit-token accessor. However, Security.framework declares `SecCodeCreateWithXPCMessage`, which creates a `SecCode` reference for the process that sent a received XPC message using that message's associated audit token. This supports audit-token-derived code identity validation without exposing/copying the raw token. Raw-token field extraction (for example PID-version or `SecTaskCreateWithAuditToken` entitlement queries) remains `NOT_OBSERVED` because there is no public connection-token getter in the inspected headers. The design can therefore establish the required peer distinction using the connection-bound XPC requirement, message-bound Security code identity, and XPC credentials; it must not claim unavailable raw-token fields.

This is a documentation/header capability finding, not runtime validation. The target host uses Xcode/macOS SDK 27.0 while the installed OS is macOS 26.6.2. No compile, XPC connection, launchd endpoint, or adversarial test was performed. The release-specific code requirements, service/client executable identities, and deployment publisher are not yet frozen.

## Service-side validation

| Check | Supported mechanism | Policy use and limits |
|---|---|---|
| Peer PID | `xpc_connection_get_pid` (macOS 10.7+) | Obtain only from the XPC connection. The SDK warns PID can become stale/reused; do not authenticate by PID or process name alone. |
| Peer EUID / EGID | `xpc_connection_get_euid`, `xpc_connection_get_egid` (macOS 10.7+) | Compare against the frozen client policy. UID/GID alone do not distinguish an untrusted same-user process. |
| Code-signing requirement | `xpc_connection_set_peer_code_signing_requirement` (macOS 12.0+) on the listener connection; SDK says messages failing the requirement are dropped | Require a frozen requirement binding the approved signing identifier and team/developer identity, with an appropriate Apple trust anchor. Treat setter failure, malformed requirement, and peer rejection as closed. Runtime behavior remains untested. |
| Designated requirement | Security.framework `SecRequirementCreateWithString`; `SecCodeCopyDesignatedRequirement`; `SecCodeCheckValidity` | Freeze the actual designated requirement only from the final signed protected binary. No B05 server/client binary exists in this audit, so exact requirement text is `NOT_OBSERVED`. |
| Team/developer identity | Code requirement predicates for certificate/team identity; XPC SDK 27 also declares typed peer team-identity requirement construction (macOS 26.0+) | Pin both expected signing identifier and team identity. Do not accept “same team” alone when the service/client identifier is part of the policy. SDK 27 declarations are not runtime proof on OS 26.6.2. |
| Protected executable identity | OS-enforced connection peer code requirement; for separate process inspection, Security.framework guest-code APIs can validate a PID against a requirement | The connection-bound requirement is the primary peer gate. Any PID-based post-spawn inspection must account for PID reuse and compare process start identity where supported. No process was spawned or inspected. |
| Audit-token-derived identity | Security.framework `SecCodeCreateWithXPCMessage` binds the received XPC message's associated audit token to a `SecCode` reference; BSM token conversion functions and `SecTaskCreateWithAuditToken` also exist | Message-bound code identity validation is available. Raw token extraction and token-field queries requiring `audit_token_t` remain `NOT_OBSERVED`; token types/converters alone do not provide the connection token. |

## Client-side server validation

1. Create an XPC connection to the exact B05 Mach service name using `xpc_connection_create_mach_service` with `XPC_CONNECTION_MACH_SERVICE_PRIVILEGED` so the connection targets the privileged/system service namespace.
2. Before activation, set `xpc_connection_set_peer_code_signing_requirement` to the frozen B05 server designated requirement, binding the expected signing identifier and developer/team identity.
3. If the client needs an affirmative server-identity result before issuing a query, send only a non-sensitive protocol hello with no query inputs or authority fields, then wait for a response covered by the server peer requirement. Treat connection failure, requirement setup failure, peer-code rejection, invalid connection, wrong service name, or unexpected server credentials as denial. Send a query only after that check succeeds.
4. The launchd `MachServices` registration and privileged namespace establish the expected service relationship; the server code requirement authenticates the peer code. Neither a matching Mach name nor a valid signature by itself proves current policy state or authority.
5. A copied user LaunchAgent must not satisfy the privileged/system endpoint selection. A same-named user service, fake endpoint, or unsigned/wrongly signed endpoint must fail closed. The exact target-release routing is an acceptance test, not a result inferred from the header.

## Observed signing identity

A read-only `security find-identity -v -p codesigning` query found one valid identity in the active search scope. Its certificate class is Apple Development and its Team ID is `67CW4SFWPM`. No signing command was run and no private key or key material was read, exported, or copied.

Established suitability facts: an Apple Development signing identity is available in the observed search scope for development-signing workflows; the Team ID can be used as a candidate requirement attribute. Unresolved facts: owner approval for deployment, final publisher/team policy, key custody and access policy, certificate lifecycle/revocation, exact designated requirements, production/distribution certificate class, and whether the planned protected server/client should share this team. Therefore this identity is **not approved for deployment** and is not asserted suitable as the final publisher identity.

## Evidence sources

All paths below are local to the observed Mac. Header availability is from Xcode 27.0 SDK; local target OS manuals were preferred where available.

- XPC peer credentials and requirement semantics: `MacOSX.sdk/usr/include/xpc/connection.h`, especially declarations/comments for `xpc_connection_get_euid`, `get_egid`, `get_pid`, `xpc_connection_set_peer_code_signing_requirement`, and `xpc_connection_create_mach_service`.
- Mach service client routing flags: same `xpc/connection.h`, `XPC_CONNECTION_MACH_SERVICE_PRIVILEGED` comment.
- Listener-specific requirement APIs: `MacOSX.sdk/usr/include/xpc/listener.h` and `xpc/session.h` (newer APIs; declarations in SDK 27.0).
- Team peer requirement APIs: `MacOSX.sdk/usr/include/xpc/peer_requirement.h` (SDK 27.0).
- Designated requirements/validation: `MacOSX.sdk/System/Library/Frameworks/Security.framework/Headers/SecRequirement.h` and `SecCode.h`.
- Audit token type/conversion APIs and message-bound identity: `MacOSX.sdk/usr/include/mach/message.h`, `bsm/libbsm.h`, `Security.framework/Headers/SecTask.h`, and `SecCode.h` (`SecCodeCreateWithXPCMessage`).
- Local man page: `man 3 xpc_connection_create_mach_service`; local `man 1 codesign`. No local man entry exists for `xpc_connection_set_peer_code_signing_requirement`.
- Existing committed Phase A inventory and capability assessment at the supplied Phase A head; the Phase A independent review explicitly records the raw XPC audit-token accessor as not observed.
- Existing Phase B/C `launchd-design.json`, `provisioning-manifest.json`, approved provisioning plan, and protected-host design at the supplied packet head.

## Scope and non-claims

No XPC listener/connection was created. No launchd job was installed or registered. No executable was signed. No application/server binary was inspected. No model, provider, or network operation occurred. This audit determines platform API suitability only; it does not establish implementation correctness, deployment approval, account provisioning, protected filesystem state, query authorization, or readiness for admission.
