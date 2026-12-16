# VIP-RUL-159 — Consolidated Terminal Checkpoint

**Directive status:** bounded RUL-159 execution complete; controller state `AWAITING_ARCHITECT_RESPONSE`  
**Qualification branch:** `codex/vip-rul145-sandbox-qualification-stage1-20261216`  
**Code candidate reviewed:** `8ef698d2fa6b1be02c989ab7b1c1f4d8c023a3ca` / tree `587648799814f685e9daa09d927d1c1c6c52ceed`  
**Prior published evidence checkpoint:** `ce1ec6aac5987f9589f53397d902ee0e8efac0e3` / tree `2cb1e5eb1d4e2c0c73c8866a69a70e8d1738776c`

## F32 / F33 adjudication and preservation

| Field | Result |
|---|---|
| `F32_AUTHORITY_ADJUDICATION` | `CONFIRMED_DEVIATION`; synthetic setup purpose authorized, `/bin/mkdir` and `/usr/bin/stat` invocation authority insufficient, retrospective authorization not granted |
| `F32_INCIDENT_RECORD_PATH` | `docs/agent-runs/2026-12-17-rul158-f32-incident-record.md`; preserved unchanged |
| `F32_COMPILATION_CHRONOLOGY` | Earlier compile failure details remain `NOT_OBSERVED`; later compound command succeeded; the chronology is not reconstructed by rerun |
| `F32_EXISTING_ARTIFACT_PRESERVATION` | F32 incident binary and all run/build outputs preserved; no cleanup |
| `F33_AUTHORITY_ADJUDICATION` | `CONFIRMED_DEVIATION`; no retrospective authorization; historical evidence corruption/destruction not inferred |
| `F33_INCIDENT_RECORD_PATH` | `docs/agent-runs/2026-12-17-rul159-f33-incident-record.md` |
| `HISTORICAL_EVIDENCE_INTEGRITY_STATUS` | `UNRESOLVED` |
| `HISTORICAL_ARTIFACT_PRESERVATION` | No later access, mutation, restoration, deletion, rename, move or cleanup of either historical root; all known runners and fresh outputs preserved |

The F33 incident record identifies both former root defaults, the reported RUL-155-root writes, the RUL-155 directory listing, and the exact historical runner read: `apps/macos/VIPSandboxQualification/.build/rul155-harness-tests/Stage2ExecutionHarnessTests`, 426,968 bytes, SHA-256 `5409e4eed013dd90aaf1f0c40500f5487608779f0189256a0b328d441256d2b3`. The then-current synthetic-root inspection test performed that listing/read; earlier test functions wrote synthetic markers and fixtures through the old `testRootPath` constant. The run stopped before the later RUL-156 rehearsal test, so RUL-156-root writes remain `NOT_OBSERVED`. The complete set of affected historical output paths is not recorded. No blanket inspection request is made; integrity remains `UNRESOLVED` pending any narrowly authorized path-specific adjudication.

## Isolation correction and verification

| Field | Result |
|---|---|
| `HISTORICAL_ROOT_ACCESS_RECONCILIATION` | Exact former roots and historical runner-read path identified from incident evidence/current source. Other written filenames remain `NOT_OBSERVED`; no historical roots re-inspected |
| `TEST_ROOT_ISOLATION_SOURCE_REVIEW` | `READY` from independent read-only reviewer at exact code candidate `8ef698d2fa6b1be02c989ab7b1c1f4d8c023a3ca` |
| `FAIL_CLOSED_ROOT_ADMISSION_RESULTS` | Focused isolation mode `PASS`; mandatory exact root/run ID, no-follow path traversal, new private child, existing-child rejection, rejected roots, strict startup modes and child argument propagation covered |
| `INDEPENDENT_PRE_EXECUTION_REVIEW` | `READY`; source review only, no test execution by reviewer |
| `PROSPECTIVE_SYNTHETIC_SCOPE_COMPLIANCE` | `PASS` for reviewed and executed synthetic runner scope; writes remain below fresh run-specific children under exact RUL-157 root |
| `EIGHT_SYSTEM_UTILITY_RESTRICTION_COMPLIANCE` | No listed utility was executed or inspected during RUL-159 |

Successful fresh run directories:

- Focused isolation check: `rul159-run-0db54bd2b32f4fdc8ac4af740e0b37a1`.
- Primary full regression: `rul159-run-19ad1c26e5b84b4f8a2b3960d3f1ca21`.
- Independent full-suite reproduction: `rul159-run-5d82a70b13064bd6bf0edfb887dbda13`.

The focused check and both full-suite runs used different fresh run IDs. The independent full-suite reproduction used a separately compiled runner output. Full exact commands and result chronology are in [the isolation execution receipt](2026-12-17-rul159-f33-isolation-execution-receipt.md) and [the independent reproduction record](2026-12-17-rul159-independent-regression-reproduction.md).

`FULL_REGRESSION_RESULTS`: final candidate produced `42 passed, 0 failed, 0 skipped` in the primary run and `42 passed, 0 failed, 0 skipped` in independent reproduction. Earlier failures are retained: an initial isolation check exposed an expected-error/assertion-classification defect; a pre-remediation full run printed 25 passes and failed because RUL-157 fixture dispatch dropped its selector; both were corrected. A separate cwd mistake returned shell exit `127` before the runner started and created no run directory. No failed binary was retried or overwritten.

## RUL-157 F29–F31 status and prior RUL-150 attempt

| Area | Result |
|---|---|
| F29 implementation/synthetic verification | `PASS` for canonical bundle manifest handling and fail-closed system-tool identity validation; full verification of all operational artifact preflight commands is not claimed |
| F29 eight restricted system-tool identities | `NOT_OBSERVED`; missing digests intentionally cause the contract to fail closed, so operational preflight remains `BLOCKED` |
| F30 bounded inert process lifecycle/output | `PASS` in synthetic tests for byte bounds, missing output evidence, long-lived child, termination and direct-child reap; descendant state remains `NOT_OBSERVED` |
| F31 durable admission ordering | `PASS` in synthetic tests for preflight → authority → durable marker → monotonic clock → first mutation; no operational marker was created |
| `STAGE2_ATTEMPT_STATUS` | RUL-150 attempt `rul147-20261216-a`: `FAILED_ABORTED_NO_RETRY`; timeout wrapper rejected literal `${cap}s` with exit 125 before `hdiutil` launch; no image, volume, app/helper/control or MPS operation ran |
| `GLOBAL_DEADLINE_ENFORCEMENT` | `FAILED`; wrapper argument was invalid and the 180-second attempt did not run |
| `FILESYSTEM_DENIAL_EVIDENCE` | `NOT_OBSERVED`; app/helper never launched |
| `LOOPBACK_TCP_DENIAL_EVIDENCE` / `LOOPBACK_UDP_DENIAL_EVIDENCE` | `NOT_OBSERVED`; listeners and probes never started |
| `POSITIVE_CONTROL_STATUS` | `NOT_RUN` |
| `SCRATCH_CAPACITY_EVIDENCE` | `NOT_OBSERVED`; sparse image was absent |
| `PROCESS_TERMINATION_AND_REAP_STATUS` | No app/helper/control child launched; timeout wrapper exited 125; no qualification child required termination or reap |
| `DESCENDANT_STATUS` | `NOT_OBSERVED`; app/helper never launched |
| `NATIVE_MPS_OPERATION_STATUS` | `NOT_RUN` |
| `VOLUME_DETACH_STATUS` | `NOT_APPLICABLE`; no attempt volume was created or mounted |
| External Python executable identity | Static identity `VERIFIED` by RUL-150 at `/Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13`, SHA-256 `747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01`; execution compatibility `NOT_OBSERVED` |
| Accepted app/helper/control artifacts | RUL-150 revalidation reported all frozen digests `MATCHED` and app/helper strict signature checks passed; no rebuild, re-sign or launch occurred |

RUL-150 artifact identities, all `MATCHED` to the frozen authorization:

- App executable: `6c0afc9dc8eab27dfbf3740f2b7797f75ba7bc4fc2edc3106c172f5520992f36`.
- Helper executable: `8f31a7a7f1c0ee0bfd102f9e76750955f95c40220bcd075351d08d2ecd41aac9`.
- Loopback control: `cd1e7297681e28fbce0d6463610fef1e29dd4146a1033a9120c1161b331b0564`.
- Bundle manifest: `1da17c68fde6fa405a90d64ae8525cc87141facfeaf722b444a346dc10006ce4`.
- App entitlements: `266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9`.
- Helper entitlements: `367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568`.

The original attempt `rul147-20261216-a` remains permanently consumed. The proposed attempt `rul156-20261216-b` remains unauthorized. The Stage 2 wrapper failure is not sandbox evidence.

## Git, verification, and remaining authority

- Qualification remote readback: `ce1ec6aac5987f9589f53397d902ee0e8efac0e3`; local HEAD equals fetched remote HEAD (`0` ahead / `0` behind).
- Canonical `main` and `origin/main`: both `8b726fdb38835b808deddf6a654b22575abb3889`; no canonical-main mutation.
- Engineering remote `codex/vip-ui-04-native-visual-media-20261215`: `f0f2238a063a93f9da214907b0abcf28aef00896`.
- Workspace verifier: passed with one `SKIPPED / NOT_OBSERVED` reference-pack source/map integrity check because external reference sources are unavailable in the isolated worktree. Its tracked-file secret scan found no matches. `DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`.
- Commits were signed and published with normal non-force fast-forward to the existing qualification branch only.

`REMAINING_MATERIAL_BLOCKERS`:

1. The eight system utility identity hashes remain `NOT_OBSERVED`; exact Owner/Architect authority is required before inspecting those executables or unexpected symlink targets. Until then, F29 operational preflight stays fail-closed.
2. Stage 2 remains unauthorized. A future attempt requires a new bounded directive; this checkpoint grants none.
3. Historical RUL-155/RUL-156 root integrity remains `UNRESOLVED` because exact changed output paths are unavailable and no historical inspection was authorized.
4. RUL-059 and RUL-060 remain unresolved.
5. No operational qualification, product acceptance, or Gate promotion is established.

`REQUIRED_OWNER_AUTHORIZATIONS`: if the Architect wants to unblock static F29 tool identity collection, authorize only bounded `lstat`/`readlink` and in-process SHA-256/type/size inspection of these exact paths: `/usr/bin/codesign`, `/usr/bin/shasum`, `/bin/mkdir`, `/usr/bin/hdiutil`, `/usr/sbin/diskutil`, `/usr/libexec/PlistBuddy`, `/bin/df`, `/usr/bin/stat`. No execution, network, unrelated path traversal, or external target inspection is requested. Any future Stage 2 execution requires a separate directive.

**Controller state:** `AWAITING_ARCHITECT_RESPONSE`. This is a checkpoint, not termination authorization.
