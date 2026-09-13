# Stage-B Signing Identity Root-Cause Diagnostic

**Date:** 2026-09-13  
**Scope:** read-only diagnosis only; Stage-B App Sandbox execution was not resumed.

## Result

Primary category: `BLOCKED_SIGNING_PRIVATE_KEY_ACCESS_CONTROL`

The exact Apple Development identity is visible and valid under the code-signing
policy. A signing-capable private-key record is present in the login keychain and
its application-label/public-key hash matches the target certificate. The keychain
reports `no-timeout`. Entitlement-free signing failed both in the Codex process and
in a normal interactive Terminal session with `errSecInternalComponent`, ruling out
a Codex-only execution-context failure. The smallest next authorized action is a
user-controlled Keychain Access authorization/access-control review for this key;
no ACL, partition list, unlock, certificate, or account mutation was performed.

## Identity and certificate

- Common name: `Apple Development: yiseri@gmail.com (67CW4SFWPM)`
- SHA-1: `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`
- SHA-256: `94C1D4ED57421E3CA9F4BA861F0610A84E0E25EB9210D83631EA04FA86A8D1C2`
- Certificate keychain: `/Users/yusuf/Library/Keychains/login.keychain-db`
- Validity: 2026-09-13 12:19:52 GMT through 2027-09-13 12:19:51 GMT
- Subject OU/team identifier: `VF4LJB772J`
- The `67CW4SFWPM` suffix is the certificate common-name identifier, not the team identifier.

`security find-identity -v -p codesigning` reported the exact SHA-1 and one valid
identity. `security verify-cert -p codeSign` succeeded for the certificate.

## Keychain and private-key evidence

- User search list: `/Users/yusuf/Library/Keychains/login.keychain-db`
- Default keychain: `/Users/yusuf/Library/Keychains/login.keychain-db`
- `security show-keychain-info` reported `no-timeout`.
- `security find-key -s -t private` found a signing-capable private-key record with
  application-label/public-key hash `B3C173C2D43908B412DC24651F21607CE01F92FC`,
  matching the target certificate `hpky`/`skid` metadata.
- No private-key material was displayed or exported.

## Signing probes

The entitlement-free temporary executable was compiled successfully. Its observed
SHA-256 was:

`4719995cce7d24638b08c1d4fd3d23c11864247dc210dda2b37261a10dd38239`

Both probes used the exact target SHA-1 and `--timestamp=none`:

1. Codex process: signing failed with exit code 1 and `errSecInternalComponent`.
2. Interactive Terminal: signing failed with exit code 1 and the same
   `errSecInternalComponent`.

The interactive verification command then reported the binary as valid on disk and
satisfying its designated requirement, but signing itself did not complete. This
does not establish a usable stable signing identity.

## Interpretation and next action

The evidence excludes a missing certificate, wrong keychain search list, locked
keychain, certificate/key mismatch, and Codex-only execution context as the primary
cause. The remaining primary diagnosis is private-key access control/authorization.

Smallest next user-authorized action: inspect the target private key in Keychain
Access and authorize `codesign`/the calling tool if macOS presents an access prompt,
without changing partition lists or broad ACL policy unless a later authorized task
specifically permits that mutation. Do not provide or record a password in the
diagnostic.

## Repository safety

- Base: `a8e012a67cbe8484d955bdf4bfd921233453f2df`
- Stage-B production code was not modified.
- Canonical `main` was not modified.
- No certificate, private key, keychain, ACL, partition list, Apple Developer
  account, or team-membership mutation occurred.
- Stage-B App Sandbox execution was not resumed.
