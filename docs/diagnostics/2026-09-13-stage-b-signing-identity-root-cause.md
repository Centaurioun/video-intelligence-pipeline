# Stage-B Signing Identity Root-Cause Diagnostic

**Date:** 2026-09-13  
**Scope:** read-only diagnosis only; Stage-B App Sandbox execution was not resumed.

## Result

Primary category: `SIGNING_IDENTITY_USABLE`

The exact Apple Development identity is visible and valid under the code-signing
policy. A signing-capable private-key record is present in the login keychain and
its application-label/public-key hash matches the target certificate. After the
user corrected certificate trust state through Xcode, the entitlement-free signing
probe succeeded in the interactive Terminal session and strict verification passed.
The identity is therefore usable for local signing. No ACL, partition list, unlock,
certificate, or account mutation was performed by this diagnostic.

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

The initial probes used the exact target SHA-1 and `--timestamp=none`:

1. Codex process: signing failed with exit code 1 and `errSecInternalComponent`.
2. Interactive Terminal before the user’s Xcode trust correction: signing failed
   with exit code 1 and the same `errSecInternalComponent`.

The rerun after the trust correction succeeded:

- `codesign_exit=0`
- `codesign --verify --strict --verbose=4`: exit `0`
- Authority: `Apple Development: yiseri@gmail.com (67CW4SFWPM)`
- TeamIdentifier: `VF4LJB772J`
- Signed Time: `13 Sep 2026 at 16:00:22`

## Interpretation and next action

The successful rerun establishes `SIGNING_IDENTITY_USABLE`. The earlier
`errSecInternalComponent` was transient and was resolved by the user’s Xcode trust
state correction. No further keychain action is authorized or required by this
diagnostic. Do not provide or record a password in the diagnostic.

## Repository safety

- Base: `a8e012a67cbe8484d955bdf4bfd921233453f2df`
- Stage-B production code was not modified.
- Canonical `main` was not modified.
- No certificate, private key, keychain, ACL, partition list, Apple Developer
  account, or team-membership mutation occurred.
- Stage-B App Sandbox execution was not resumed.
