# Stage-B Signing Prerequisite Cleared — Independent Reconciliation

**Date:** 2026-09-13  
**Role:** independent reconciliation of the Stage-B signing-identity root-cause diagnostic  
**Canonical main observed before reconciliation:** `9ec0a8848e1b0392ad6a7bd029aa1e7500fb1fc7`  
**Preserved Stage-B implementation:** `implementation/macos-stage-b-app-sandbox-feasibility-20260913@a8e012a67cbe8484d955bdf4bfd921233453f2df`  
**Diagnostic branch:** `diagnostic/stage-b-signing-identity-root-cause-20260913@68c0683ac127ec5bf87cf2c1e1bb73612f803855`

## 1. Independently verified diagnostic state

Fresh GitHub verification confirms the diagnostic branch is remotely durable at `68c0683ac127ec5bf87cf2c1e1bb73612f803855` and the sanitized report is:

`docs/diagnostics/2026-09-13-stage-b-signing-identity-root-cause.md`

blob:

`bb894360fd4a944ae3c7502c634672c3d145aa63`

The durable diagnostic classifies the local signing prerequisite as:

`SIGNING_IDENTITY_USABLE`

The report records the exact Apple Development identity SHA-1 `B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`, certificate SHA-256 `94C1D4ED57421E3CA9F4BA861F0610A84E0E25EB9210D83631EA04FA86A8D1C2`, team identifier `VF4LJB772J`, certificate and matching signing-capable private-key evidence in the login keychain, successful `security verify-cert -p codeSign`, and a fresh entitlement-free signing probe with `codesign_exit=0` followed by strict codesign verification exit `0`.

The report also records that the earlier `errSecInternalComponent` condition disappeared after a user-controlled Xcode trust-state correction. No certificate/private-key export, ACL mutation, partition-list mutation, password capture, or repository production-code mutation was performed by the diagnostic.

Apple's current code-signing documentation is consistent with this evidence: `security find-identity -p codesigning -v` enumerates valid code-signing identities by SHA-1, and `codesign` may use that exact identity hash for signing. The previous warning about inability to build the chain to a trusted root is an established cause of `errSecInternalComponent` in Apple DTS guidance; the successful post-correction sign-and-verify probe is therefore the decisive observed unblock evidence.

## 2. Correct project-state interpretation

The historical Stage-B execution remains valid history:

`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`

with blocker:

`BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY`

That historical result is not rewritten into a PASS.

What changed is the external prerequisite state:

`STAGE_B_STABLE_SIGNING_PREREQUISITE = CLEARED`

The preserved Stage-B implementation at `a8e012a...` has not yet been re-executed under the now-usable signing identity, so all real App Sandbox boundary properties remain `NOT_OBSERVED` until a separate signed continuation run measures them.

No Stage-B `CERTIFIED_CANDIDATE_SHA` exists yet.

## 3. Immediate next action

Do not regenerate Stage-B implementation.

The next bounded task, once explicitly dispatched by the user, is a new signed Stage-B continuation from the preserved closeout `a8e012a67cbe8484d955bdf4bfd921233453f2df`:

1. fresh-verify the usable Apple Development identity and its exact SHA-1/fingerprint/team metadata;
2. revalidate Stage-A runtime/model/tool identities and preservation refs;
3. build and sign the deterministic Stage-B `.app` with the preserved implementation;
4. inspect effective signing identity, entitlements, and designated requirement;
5. execute the real synthetic App Sandbox Python/FFmpeg/filesystem/network/lifecycle probes;
6. run same-signed-app repeatability, regression, and the Stage-B verifier;
7. freeze one substantive candidate and run three independent certifiers;
8. return exactly one Stage-B terminal disposition and stop.

Stage-B PASS is not implied by the signing prerequisite being cleared.

## 4. Scope / preservation

Stage A remains `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_CERTIFIED_PASS`.

Gate-0 maturity remains `M3_SYNTHETIC_READY`.

Issue #17 remains `INACTIVE`.

No Gate promotion occurred.

Preservation refs remain authoritative and must not be mutated:

- `archive/linux-bwrap-pre-macos-pivot-20260913@e29af835563bee9a1ca759a2fbeb7d4f1d62f508`;
- `archive/macos-native-pivot-base-20260913@755f5b2776921d02332fce55b2c1562dce982969`;
- historical blocked Stage-A `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`.

Protected/archive media, held-out/scored Gate-0, MPS/CUDA, provider/cloud inference, Issue #17 activation, Gate promotion, Stage-C work, Network Extension/system filtering, model mutation/download, and destructive Git operations remain outside the authorized Stage-B feasibility boundary.

## 5. Independent disposition

Current canonical interpretation:

`STAGE_B_PREVIOUS_EXECUTION_BLOCKED_SIGNING_PREREQUISITE_CLEARED_CONTINUATION_READY`

This means only that the previously external signing prerequisite is now evidenced as usable. It is not Stage-B feasibility PASS.

## 6. Reconciliation marker

`POST_STAGE_B_SIGNING_DIAGNOSTIC_CONFIRMS_USABLE_IDENTITY_AND_CONTINUATION_READINESS`
