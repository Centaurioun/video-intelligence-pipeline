# R274 Terminal Partial Qualification and Evidence Closure

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`\
**Campaign:** `VIP07-R274-OWNER-KEY-LIFECYCLE`\
**Disposition:** `TERMINAL_PARTIAL_QUALIFICATION`\
**Live campaign:** `TERMINATED`\
**Execution base:** `5ccfb5fb0052c4b931e40cad7ee2fd0052615134`

This receipt records partial qualification only. Its filename is retained for continuity and does not imply that the outstanding cancellation control passed. No additional signing or authentication attempt is authorized by this closeout.

## Repository provenance and preserved receipt

- Retained worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Execution branch: `codex/vip07-r193-runtime-readiness-20261209`
- Base HEAD/tree: `5ccfb5fb0052c4b931e40cad7ee2fd0052615134` / `97d1000fc36b066c94964fd6c008c0f3e44615d8`
- Canonical main: `8b726fdb38835b808deddf6a654b22575abb3889` (unchanged)
- The original published R274 receipt remains unchanged at the base: `R274_OWNER_KEY_LIFECYCLE_QUALIFICATION_RECEIPT.md`, blob `6a5c00daa1d747a5c59b2d72b57543ee0a2692ae`, file SHA-256 `31265af394d6d55030e8cbeb8a0e1117ccec59b5cfe2135ac5cd38dd3573b560`.
- The canonical P0 checkout created by ADR-008 remains separate and untouched by this receipt update.
- Only this consolidated receipt is changed by the closeout. Existing unrelated untracked build output, R270 draft, paused R271 plan, and other pre-existing workspace state are preserved.

## Accepted partial qualification

The accepted R269/R273 evidence and original R274 receipt establish the approved helper deployment and identity, Owner Secure Enclave key enrollment and custody pin, public-key continuity across a fresh process, bounded Keychain access-control observations, and a successful non-authorizing diagnostic signing operation. A signature was independently verified against the enrolled public key; an altered message was rejected; and the production closed grant parser refused the incomplete diagnostic before signature verification. These claims remain scoped to their recorded tests and do not activate operational trust or establish real workload authority.

The R271 CryptoKit experiment used a separate disposable, non-authorizing diagnostic key. Yusuf reported cancelling its native authentication prompt during that distinct experiment. It is not evidence of the behavior of the enrolled R274 Owner key and is not used to upgrade R274's cancellation result.

## R274 continuation history

All earlier dispositions are retained as separate events; no failed or incomplete control is relabelled as a pass.

| Directive/control | Recorded outcome |
|---|---|
| Original R274 control B | Yusuf accidentally approved native authentication instead of cancelling. A non-authorizing diagnostic signature resulted; it verified for its message, the modified message was rejected, and the production parser rejected the incomplete grant. Cancellation was not observed. |
| A01 / B2 | A trailing LF made the request noncanonical. The helper returned exit 2 / `INVALID_INPUT` before terminal confirmation or private-key use. No signature or native authentication was observed. |
| A02 / B3 | The manually constructed request omitted required top-level `grant_id`. The helper returned exit 2 / `INVALID_INPUT` before confirmation or private-key use. No signature or native authentication was observed. |
| A03 preflight | The production `MacOSSignatureVerifier.sign` adapter, capture-only closed-request checks, parser refusal and mismatched-pin boundary check passed. The latter returned `OWNER_KEY_PIN_INVALID` without signing. |
| A03 / B4 | One live invocation reached the helper but its terminal SIGN prompt was not seen by Yusuf. The bounded 180-second invocation timed out; native authentication and cancellation were not observed and no signature was recorded. |
| A04 | Yusuf suspended the run after readiness because the launch command had not actually been issued. No B5 invocation occurred; C remained conditional. |
| A05 first Warp run | `run-20261212T000330Z` stopped before helper launch with `UnsupportedOperation: File or stream is not seekable.` B5 attempts: zero. This is the earlier handoff/preflight failure and is preserved. |
| A05 actual downloaded-handoff run | `run-20261212T003008Z` used the downloaded handoff whose SHA-256 is `779ba36b251c4bf16c56a492afe8890c11cf36b731bb9e60f7eb7bc58c2bd403`. One B5 invocation returned a valid diagnostic signature; therefore B5 cancellation failed and C was not eligible. |

The A05 execution report records these additional procedural deviations: an initial broad Python import probe failed because optional NumPy was unavailable, then the lightweight namespace import worked; a Homebrew metadata query downloaded public API metadata while locating Python; and two capture-wrapper attempts failed before launching the helper (one expected an extra challenge return value; the other omitted the `kind` argument to capture validation). No private diagnostic evidence was transferred by the metadata query. These are preserved as execution deviations, not evidence of authentication behavior.

## A05 evidence and independent reconciliation

The actual run directory is restricted local evidence and is intentionally not embedded or linked from this published receipt. Its sanitized report has SHA-256 `21e59fd6fe6cb6522dc8ef5bf061b5c3b4ad9f88f652f5beeed8f3550d20e8c9`; its result JSON has SHA-256 `ceeb792f2815ce7b8995cf8722de514a282f0164ff3c45de3c87efac89e1eb5f`. All 20 entries in that run's `SHA256SUMS.txt` were independently recomputed and matched. The downloaded handoff hash matched the run's handoff binding. The run records the expected installed helper identity, protected path, custody-pin digest, approved public-key fingerprint and public-key digest; capture-only request checks and incomplete-grant parser refusals passed for the B5 and C fixtures.

For B5, the exact request and diagnostic-message SHA-256 values were `bc32f2b37042675d3eb086259cd7c15e70681581743015cedfe913280d908f10` and `af582d272826de0395eda992f64a0dcd39b188b3f56775161c21304d0c99259c`. The process exited 0 and was reaped. Its measured response contained a 71-byte DER-encoded signature (SHA-256 `a9f499e3263adc68088f27d424627675464ccfc3d63aeabce4d6d4d941793f86`) and no refusal code. A fresh local verification using the production verification adapter and the pin-matched public key confirmed that the signature validates for the exact B5 diagnostic and that the altered message is rejected. The production closed grant parser rejected the incomplete diagnostic as `invalid grant: invalid payload fields` before invoking its signature verifier. This signature is non-authorizing diagnostic evidence, not a cancellation result.

For C, the prepared request and message digests are present in the local result packet, but no invocation occurred: attempts `0`, `eligible=false`, `launched=false`, and the live signature, modified-message, parser and authentication predicates are `NOT_OBSERVED`. C was correctly withheld after B5 returned a signature.

### Interaction evidence and root-cause disposition

The launcher source routes the exact request bytes to the helper through subprocess stdin, captures protocol stdout/stderr, and lets the helper use the controlling terminal for its SIGN interaction. It records no terminal keystroke stream or platform-authentication UI event. In this run the helper returned a signature, after which the launcher took its B5 failure branch; the post-call Owner interaction-report routine was not reached. The recorded terminal confirmation is explicitly `INFERRED_FROM_SIGNATURE_RESPONSE`; the Owner-reported native prompt and cancellation are `NOT_OBSERVED`. The available artifacts do not distinguish whether the terminal confirmation was personally entered, supplied by another local interaction mechanism, or whether the native prompt was approved or cancelled before the signature resulted. There is no affirmative evidence that cancellation occurred and was followed by successful signing.

Accordingly: `ROOT_CAUSE_NOT_ESTABLISHED`. A genuine authentication-enforcement defect is neither established nor excluded. The separate R271 disposable-key cancellation report does not resolve this production Owner-key interaction gap.

## Final disposition and reopening condition

```text
R274_LIVE_CAMPAIGN=TERMINATED
R274_QUALIFICATION=PARTIAL
DEPLOYMENT_AND_KEY_CUSTODY=ACCEPTED
CRYPTOGRAPHIC_SIGNING_CAPABILITY=ACCEPTED
NATIVE_CANCELLATION_QUALIFICATION=NOT_ESTABLISHED
B5_CANCELLATION_CONTROL=FAIL
C_DISTINCT_POSITIVE_CONTROL=NOT_OBSERVED
ROOT_CAUSE=NOT_ESTABLISHED
ADDITIONAL_LIVE_ATTEMPTS_AUTHORIZED=FALSE
OPERATIONAL_TRUST_ACTIVATION=HOLD
OPERATIONAL_GRANT_ISSUANCE=HOLD
REAL_MODEL_AND_MEDIA_EXECUTION=HOLD
C4_REMEDIATION=NOT_AUTHORIZED_BY_THIS_CLOSEOUT
CANONICAL_MAIN_INTEGRATION=PROHIBITED
```

Reopening the cancellation qualification requires a separately approved procedure with reliable attribution of the Owner's terminal confirmation and native authentication action, plus independently captured measured helper outcome. This receipt authorizes no new experiment. All operational holds remain in force.
