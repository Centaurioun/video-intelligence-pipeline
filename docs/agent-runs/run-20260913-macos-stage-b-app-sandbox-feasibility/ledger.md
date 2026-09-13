# Stage-B execution ledger

**Run:** `run-20260913-macos-stage-b-app-sandbox-feasibility`
**Implementation branch:** `implementation/macos-stage-b-app-sandbox-feasibility-20260913`
**Base:** `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`
**Shared contract:** `033ef0370e1367d8736007712ff2a3814f09c9a8`

## Authority and preservation

- Stage-A certified candidate: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428` (ancestor of base).
- Stage-A certification closeout: `95cb7c0458c4acbc1f4c71819db07e1e20aec7c7`.
- `archive/linux-bwrap-pre-macos-pivot-20260913`: `e29af835563bee9a1ca759a2fbeb7d4f1d62f508`.
- `archive/macos-native-pivot-base-20260913`: `755f5b2776921d02332fce55b2c1562dce982969`.
- historical blocked Stage-A: `implementation/macos-stage-a-20260913` at `5cf695b47ba03f96984ac955950d57c012b9cef6`.

## Integrated implementation

The substantive candidate is the current implementation HEAD after the bounded lifecycle-test remediation. Lane work was integrated from the frozen contract epoch and is recorded in the lane memos. The focused implementation surface includes the receipt contract, Foundation runner, lifecycle controller, signing/build scripts, worker/filesystem probes, network sentinels, and fail-closed verifier.

## Measured preflight

- Darwin/arm64 and Swift 6.3.3 observed.
- Certified Stage-A Python 3.14.7/arm64, frozen model revision and weights digest revalidated before implementation.
- FFmpeg/ffprobe 9.0.1 identities observed.
- `security find-identity -p codesigning -v`: **0 valid identities**; no Apple Development identity.
- Build wrapper stopped with `BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY` before signing or execution.
- Therefore no signed App Sandbox run, child inheritance run, filesystem denial run, network denial run, repeatability run, or real Stage-B receipt was claimed.

## Verification

- SwiftPM tests: 8 passed.
- Gate-0 unit and integration tests: 217 passed.
- Python compile and shell syntax checks passed.
- Final disposition: `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_BLOCKED`.
