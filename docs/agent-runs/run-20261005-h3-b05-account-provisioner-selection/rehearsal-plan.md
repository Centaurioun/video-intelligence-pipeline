# Disposable identity rehearsal plan (not authorized or executed)

**Status:** blocked pending a supported mechanism and a separate S0 `GO`.
**Current decision:** `ACCOUNT_PROVISIONER_SELECTION_UNRESOLVED`.
**Hard boundary:** this document is a test design only. It contains no create/remove command and authorizes no account, group, MDM, installer, or privilege operation.

## Entry gate

Do not schedule the rehearsal until all are true:

1. Primary Apple or exact-organization MDM/installer documentation identifies an exact-host supported workflow and covers all required behaviors.
2. A reviewed operation manifest names the exact implementation/tool version, accountable operator, approval, and rollback procedure.
3. A managed UID/GID allocator and effective directory-search-policy collision check are documented.
4. The host remains the approved macOS build and enrollment state is compatible with the selected workflow.
5. The disposable name and group are unique, never `vipb05svc`; a reserved test namespace is explicitly approved.
6. An isolated disposable target exists with recoverable state. Rehearsal does not use the production identity or change launchd state.

## Evidence to capture

Capture timestamp, exact host identity, mechanism/version, source URLs and hashes, operator, approval reference, and before/after snapshots. Redact secrets. Use read-only queries for all checks below. No password value or authentication token may be written into the evidence record.

| Property | Required observation / pass condition |
|---|---|
| Creation | Mechanism’s documented operation receipt identifies only the disposable test identity and group; no unrelated records change. |
| Resolution | Local directory lookup resolves the intended short name and primary group exactly once; record effective search path and resolution origin. |
| UID/GID uniqueness | Resolved UID and GID each have one owner over the entire effective search policy; captured allocator decision and collision query agree. |
| Admin status | Account is not in the effective admin group and has no alternate administrative rights. |
| Shell/login | Record shell and account/login policy. Confirm interactive login pathways are disabled; no test login is attempted. |
| Password | Evidence that no usable interactive password/authentication credential is installed. Do not probe by submitting credentials. |
| Home | Record home path, existence, owner, mode, ACLs and creation behavior. Confirm no caller-owned home is created or assigned. |
| SecureToken | Query token state through an approved read-only method; verify it was not enabled solely to run launchd. If measurement requires unavailable privileges, record `NOT_OBSERVED` and fail the rehearsal. |
| Primary/supplementary groups | Resolve numeric and named primary group; enumerate all supplementary groups and compare to a reviewed allowlist. |
| Removal semantics | Follow only the documented disposable-identity reversal. Capture status/receipt; prove exact identity/group removal and no unrelated identity removal. Do not perform removal unless the separate rehearsal authorization explicitly includes it. |
| Ownership impact | Before removal, inventory files and processes carrying the disposable UID/GID, ACL/group references, launchd references, and other durable dependencies. Pass only if empty or explicitly remediated under the rehearsal approval. |
| Auditability | Preserve before/after evidence, operation result, tool/config/source hashes, error output, and final disposition in a durable receipt. |

## Stop conditions

Stop without cleanup guesses on any duplicate resolution, unexpected UID/GID owner, admin membership, usable login/password path, home under the caller’s ownership, SecureToken enabled/unmeasurable, unreviewed group, missing removal guarantee, non-empty ownership impact, or mismatch between source and observed behavior. Retain evidence, mark the affected result `NOT_OBSERVED` or failed, and return to the selection gate.

## Completion condition

The selection can be reconsidered only after the rehearsal evidence is independently reviewed against every acceptance predicate and the S0 owner gate says `GO`. This plan alone does not select a mechanism or pass S1.
