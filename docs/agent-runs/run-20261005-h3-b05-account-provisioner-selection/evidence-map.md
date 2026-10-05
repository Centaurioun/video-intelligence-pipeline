# H3-B05 account provisioner selection evidence map

**Task:** `H3-B05-T1-S1-ACCOUNT-PROVISIONER-SELECTION-GATE`
**Decision:** `ACCOUNT_PROVISIONER_SELECTION_UNRESOLVED`
**Plan authority:** `7ab9d6065ae1c677e7d34b3febf3f1644668fa4d`
**Host observed:** macOS 26.6.2, build 25G83, arm64 (`sw_vers`, `uname -a`, `arch`; 2026-10-05 local host observation)
**Identity proposal:** user `vipb05svc`, primary group `vipb05svc`
**Scope:** read-only source and host inspection. No account, group, profile, or MDM operation was performed.

## Acceptance predicates

A selection must be supported on this exact host and demonstrate all of: managed unique UID and GID across the effective directory search policy; non-admin status; non-interactive operation; no usable interactive password; no caller-owned home; SecureToken not enabled merely for launchd; controlled primary and supplementary groups; documented reversal/removal; and auditable operation. A binary, option list, low-level record-edit capability, or older recipe does not meet this standard.

## Host and enrollment observations

- `sw_vers`: ProductVersion `26.6.2`, BuildVersion `25G83`; `uname -a` identifies Darwin 25.6.0; `arch` is `arm64`.
- `profiles status -type enrollment` returned `Enrolled via DEP: No` and `MDM enrollment: No`.
- `profiles status -type bootstraptoken` returned `Must be running as root`. No privilege escalation was attempted; bootstrap-token state is `NOT_OBSERVED`.
- Local `dscl` is `/usr/bin/dscl`; `sysadminctl` is `/usr/sbin/sysadminctl`. Presence does not establish supported account-provisioning semantics.

## Primary sources, retrieval, and retained excerpt hashes

All web sources below were retrieved read-only on 2026-10-05. The SHA-256 values bind the downloaded source representation or exact local help/man excerpt. Temporary copies were kept under `/tmp/h3b05-*`; the hashes and short relevant excerpts are retained here so the review record does not depend on a moving search-result snippet.

1. **Apple Device Management, Account Configuration** — [Account Configuration command](https://developer.apple.com/documentation/devicemanagement/account-configuration-command?changes=latest_minor). Apple describes it as “Create and configure a local administrator account on a device.” Availability: device channel macOS; requires supervision; not allowed in user enrollment. The endpoint/example concerns managed setup/enrollment. The exact host is not MDM-enrolled and not DEP-enrolled. Also, the documented account type is administrator, contrary to this task.
   - Downloaded Apple documentation JSON for `AccountConfigurationCommand`: `https://developer.apple.com/tutorials/data/documentation/devicemanagement/accountconfigurationcommand.json`
   - SHA-256: `158eb4e5e5bc2fac25b2bc46f44461e3511f1088830221721f5b62718f187fc4`
   - Command schema JSON for `AccountConfigurationCommand.Command`: `https://developer.apple.com/tutorials/data/documentation/devicemanagement/accountconfigurationcommand/command-data.dictionary.json`
   - SHA-256: `145434929301e86758f89a1dd15d37121a5f47ef6b2a0fac0d7fa3ac5169617f`
   - The schema abstract says the command creates and configures “a local administrator account.” The available command reference does not document this as a post-enrollment general service-account allocator.
   - Retained exact excerpt (UTF-8 text SHA-256 `8367a2f1b4cbff0eb4a1369a5b7eabc84b33f200259c10cd08f16be57b124ebc`): “Create and configure a local administrator account on a device.”

2. **Apple Platform Deployment, Set up local macOS accounts** — [Apple Support guide](https://support.apple.com/en-us/guide/deployment/depca092ad96/web). Apple documents setting up local admin/standard user accounts via a device management service during Automated Device Enrollment; a managed administrator account is part of the documented setup. It is not a generic non-admin service-account lifecycle API and does not establish the required UID/GID allocator, no-password/no-home, group, or removal contract.
   - Downloaded source SHA-256: `d8aec524e8b40c0c8a4932bfe32e461f7b74a9a7cebcb6f85127501adcf73f48`
   - The page states that configuration is during Automated Device Enrollment through Apple School Manager or Apple Business. This exact host reports DEP and MDM enrollment `No`.
   - Retained exact excerpt (UTF-8 text SHA-256 `cde8e251e7dffd617f6361fc1d60fa1a8f59a32660822632e7cb6e5451a5e1e4`): “during Automated Device Enrolment through Apple School Manager or Apple Business.”

3. **Apple Platform Deployment, Use secure token, bootstrap token, and volume ownership** — [Apple Support guide](https://support.apple.com/en-euro/guide/deployment/dep24dbdcf9e/1/web/1.0), published September 17, 2026 (as displayed in source on retrieval). Apple says on macOS 26+ enrollment can create a bootstrap token which is then used to grant the first created user a SecureToken. It also gives a specific `dscl` append example for adding `;DisabledTags;SecureToken` before setting a programmatically created user’s password. That is narrow token guidance; it is not a complete, approved provisioning/removal procedure or proof for this non-admin launchd identity. Apple further documents that secure-token status changes with `sysadminctl` require existing secure-token administrator credentials and cautions that last-admin/token-user removal is prevented.
   - Downloaded source SHA-256: `af17141d267e3f3900d122658bd9c6b77a4a7f98154462a40f0ea531f08b4915`
   - Retained exact excerpt (UTF-8 text SHA-256 `afed9eb4ac30b2514558cd01e27106a7db02d5c5dbe24f92d66768f5508334cc`): “On a Mac with macOS 26 or later, it creates a bootstrap token already during device management enrollment.”

4. **Exact-host `dscl(1)` manual** — local command `man dscl | col -b`, collected 2026-10-05. It calls `dscl` a general-purpose Directory Service utility and lists `-create`, `-append`, `-delete`, and related CRUD operations. It warns that command-line passwords can be exposed. This establishes tool scope only; it does not define an Apple-supported managed UID/GID allocation policy, safe no-home/non-login service-account recipe, membership policy, or auditable reversible lifecycle.
   - Rendered manual excerpt SHA-256: `e1e689e5edb48d71b75681d621411758f881d69376f98dcb1037c3b1e9b93171`
   - Retained exact excerpt (UTF-8 text SHA-256 `6c986ce952f5a5502b02ecb420f1acf3fde3ecdc27fb8c71824c002de49dc4b1`): “dscl is a general-purpose utility for operating on Directory Service directory nodes.”

5. **Exact-host `sysadminctl -h` output** — read-only help invocation, collected 2026-10-05. It lists `-addUser`, optional `-UID`, `-GID`, `-shell`, `-home`, `-password`, `-admin`, `-roleAccount`, and `-deleteUser` flags. The same help says role accounts require a name starting with `_` and UID in `450–499`. This makes the proposed `vipb05svc` name ineligible for that described role-account mode, and the help does not establish managed UID/GID allocation, group lifecycle, no-home semantics, exact credential/login behavior, deletion impact, or a signed/auditable organizational workflow. Apple’s token guide discusses `sysadminctl` for token changes and scripted user creation, but does not supply those missing guarantees.
   - Exact-host help output SHA-256: `daad22b5eb410d1930dee03a8fdcf9ad264de8e4d818c95d18f362e8506915f3`
   - `sysadminctl` manual: no manual entry was available (`man sysadminctl` returned “No manual entry”).
   - Retained exact help excerpt (UTF-8 text SHA-256 `a11ee59564124ec61ea56fe6b305bc1ec60db24aa1392be1f03c36b74f6a82ef`): “*Role accounts require name starting with _ and UID in 450-499 range.”

6. **Apple Accounts configuration profile payload** — [Apple Developer documentation](https://developer.apple.com/documentation/devicemanagement/accounts?changes=l_8). It configures guest-account enablement/disablement only; it is not an ordinary service-account creation mechanism.

7. **Apple bootstrap-token support status** — exact-host read-only `profiles status -type bootstraptoken` could not report without root (`Must be running as root`). No token status is inferred. The Apple guide’s general macOS 26 behavior makes an uncontrolled MDM creation path especially unsuitable for assuming SecureToken will remain off.

## Organization-managed evidence availability

No organization MDM or installer identity/configuration was available in the evidence environment. The exact host reports no MDM and no DEP enrollment. No vendor-specific account workflow, managed ID range policy, installer receipt/audit contract, or reversal document was supplied or discoverable from a registered service. This is an evidence gap, not proof that no organization mechanism exists.

## Conclusion

No reviewed mechanism is evidenced to satisfy every predicate on this host. Apple’s MDM mechanism requires supervision/enrollment and creates an administrator; the host is not enrolled. `dscl` and `sysadminctl` afford low-level controls, but available primary documentation and exact-host help do not establish the complete managed, auditable service-account lifecycle required. Therefore no mechanism is selected and no fallback is guessed.
