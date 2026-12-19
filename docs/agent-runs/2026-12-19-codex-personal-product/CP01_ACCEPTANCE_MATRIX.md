# CP01 Acceptance Matrix (Controller Verification)

**Candidate:** this evidence commit is the frozen CP01 review candidate; its exact commit and tree are recorded in Git and the review handoff.
**Rulings:** VIP-RUL-386 through VIP-RUL-391.
**Evidence level:** controller-run tests and local runtime checks. Architect acceptance is pending. The live-check evidence includes a controller-reported session-cap deviation and is not a compliant qualification exercise.

## CP01-T01–T17 — Exact RUL-386 contract

| ID | Original requirement | Evidence | Status |
|---|---|---|---|
| T01 | Explicitly selected and validated personal-mode configuration | Closed schema/config validation and startup ambiguity tests | PASS |
| T02 | More than 64 valid queries without lifetime-quota refusal | 65 queries in each of three synthetic sessions | PASS (runtime doubles) |
| T03 | More than two session restarts without lifetime-session refusal | Three separate synthetic session opens | PASS (runtime doubles) |
| T04 | More than two model-load lifecycle events without cumulative refusal | Three separate synthetic loader invocations; no cumulative entitlement field | PASS (runtime doubles) |
| T05 | Continued use beyond historical session TTL | Synthetic clock advanced beyond two hours while personal sessions remain usable | PASS (runtime doubles) |
| T06 | Continued use beyond historical policy expiry | Personal config/session has no policy dependency; expired pilot state present in generated fixture | PASS (runtime doubles) |
| T07 | Operation without Secure Enclave/helper/trust configuration | Closed personal config, bridge opener test, and reported live startup | PASS (synthetic); OBSERVED_WITH_DEVIATION (live session cap) |
| T08 | Invalid parameters rejected before expensive work | Invalid query/top-k tests assert retriever not called | PASS |
| T09 | Emergency-stop revocation and bounded teardown | T31–T38 marker tests and blocked-child subprocess tests measure stop detection, child exit and lock release. The PERSONAL_LOCAL production opener currently creates no registered model worker; blocked native construction is therefore not proven in the integrated path. | PASS (registered child supervision); NOT_OBSERVED (production path blocked native termination) |
| T10 | Resource-ceiling enforcement | Generated telemetry exceeds configured ceiling and verifies abort, unload and MPS release | PASS |
| T11 | Corrupted or invalid index fails closed | Generated digest, revision, SQLite, vector and model-identity corruption cases | PASS |
| T12 | Historical fixed-query restrictions preserved | Historical LOCAL_POLICY / HARDWARE_SE regression suites | PASS within focused tested scope |
| T13 | Historical hardware-backed behavior preserved | Historical HARDWARE_SE validators and regression tests unchanged in focused runs | PASS within focused tested scope |
| T14 | Mode confusion and invalid fallback rejected | Explicit mode ambiguity, closed dispatch and cross-entrypoint rejection tests | PASS |
| T15 | Desktop/MCP result provenance preserved | Desktop source tests and shared MCP opener/result projection tests; focused Python integration selection and full Swift XCTest | PASS in tested scopes; no live Desktop/MCP session |
| T16 | Source and vector integrity unchanged | Eight source hashes and admitted artifact/receipt hashes were unchanged in the reported live run | OBSERVED_WITH_DEVIATION (live session cap) |
| T17 | Ordinary launch without signing, Touch ID, sudo or privileged setup | Personal mode has no entitlement/signing/helper setup dependency; reported live launch used no privileged action | PASS (static/synthetic); OBSERVED_WITH_DEVIATION (live session cap) |

## CP01-T18–T30 — RUL-388

| ID | Scenario | Evidence | Status |
|---|---|---|---|
| T18 | Admitted generation without active pilot grant | C11 personal reader and live personal startup/query with no pilot authority/release config | PASS |
| T19 | Expired historical release irrelevant when index remains valid | Generated test fixture places expired historical release state beside the personal config; session succeeds without reading it | PASS (runtime double) |
| T20 | Exhausted historical pilot budget irrelevant | Same fixture has zero pilot query/model-load entitlement; personal authority/result have no `run_budget`; 65-query x 3-session synthetic test | PASS (runtime double) |
| T21 | Hardware trust infrastructure not required | Personal startup uses only local pinned identity/config/index/model files; direct opener test + live run | PASS (synthetic); OBSERVED_WITH_DEVIATION (live session cap) |
| T22 | Manifest/seal/admission/artifact digest mismatch rejected | Generated temp fixture anchor mismatch parameterization | PASS |
| T23 | Wrong generation/revision rejected | Generated temp fixture identity mismatch tests | PASS |
| T24 | Corrupt SQLite/vector rejected | Generated temp fixture corruption tests | PASS |
| T25 | Incompatible model/representation identity rejected | Generated fixture model anchor test; closed-config representation validation | PASS |
| T26 | Personal capability cannot enter historical pilot entrypoint | `test_personal_capability_is_rejected_by_pilot_and_cannot_fallback` | PASS |
| T27 | Historical mode failure does not fall back to personal mode | Explicit mutually exclusive startup/config dispatch tests | PASS |
| T28 | Historical receipts unchanged | Exact C11 before/after receipt bytes plus live artifact digest comparison | PASS |
| T29 | Equivalent query yields identical hits and temporal coordinates | Two same-session EG2 live searches; ordered hit/source/PTS/timebase projection identical | OBSERVED_WITH_DEVIATION (live session cap) |
| T30 | Personal provenance explicit; no fabricated pilot authority | Live output marker/receipt and result type assertions | PASS (synthetic); OBSERVED_WITH_DEVIATION (live session cap) |

## CP01-T31–T38 — RUL-389

| ID | Scenario | Evidence | Status |
|---|---|---|---|
| T31 | No marker and no historical policy | Injected temporary marker path absent; personal session constructs and closes | PASS |
| T32 | Marker before startup | Temporary marker blocks session before model loader invocation | PASS |
| T33 | Marker during model construction | Temporary marker appears in loader; returned runtime is closed and search rejected | PASS |
| T34 | Marker during inference | Watcher invokes abort and lock is released; test observed first abort within 1 second of marker creation (bounded timeout 2 seconds) | PASS (test double; native blocked operation not qualified) |
| T35 | Marker during idle residency | Watcher revokes idle session, aborts runtime, prevents reuse | PASS |
| T36 | Marker removed after teardown | Old session remains revoked; fresh session opens without added authorization | PASS |
| T37 | Marker inspection fails | Injected inspection error blocks startup/model loader | PASS |
| T38 | Historic emergency-stop behavior | `test_local_policy_authority.py` and `test_open_query_local_policy.py` | PASS |

## Commands and results

### RUL-392 F02 lifecycle addendum

Initial process-isolated replacement runtime wiring was added after the earlier candidate matrix and is being verified against F02-A through F02-L. Earlier live observations refer to the old in-process runtime and do not qualify the new worker. See [CP01 F02 and CP02 design checkpoint](CP01_F02_AND_CP02_DESIGN.md) for exact evidence and unobserved cases. CP01 remains open pending F02 acceptance review.

- Focused Python verification, existing compatible Python 3.13 environment: **134 passed** across `test_personal_local_retrieval_capability.py`, `test_open_query_local_policy.py`, `test_actual_pilot_search_transport.py`, and `test_local_policy_authority.py` after RUL-391 subprocess-stop and offline-flag tests.
- Exact eight CP03 baseline nodes reproduced before code changes: **8 failures**, recorded separately in `CP02_CP03_PREPARATION.md`; CP03 fixes are not authorized by CP01.
- `swift test` through Swiftly 6.3.3 fails during module emission: the Xcode 27.3 SDK CryptoKit interface requires `-target-arch-variant`, unsupported by the Swiftly compiler; CryptoKit is consequently unimportable. `xcrun swift test` uses selected Xcode Swift 6.4.4 and macOS SDK 27.3 and **passed 347 tests, 7 skipped, 0 failures** with isolated scratch output. This is unit/integration test evidence, not actual app launch verification.
- Toolchain selection: `xcode-select -p` returned `/Applications/Xcode.app/Contents/Developer`; `xcodebuild -version` returned Xcode 27.3; `/usr/bin/env swift` resolved through `/Users/yusuf/.swiftly/bin/swift` to Swiftly 6.3.3, while `xcrun swift --version` resolved Xcode Swift 6.4.4. CryptoKit is present in the selected Xcode SDK; mismatch is compiler/SDK skew, not missing Xcode installation. Use `xcrun swift test` for this project on this host.
- The focused Python personal MCP/session/search/semantic selection passed **68 tests** with `--import-mode=importlib`. The CP00 baseline reproduced **28 failures / 36 passes** on the same selection: 21 helper-import failures plus the seven expired authorization failures; the semantic-index test-double defect had its separate exact 8-node baseline result. Default pytest collection of unit and integration `test_personal_local_mcp.py` fails on duplicate module name. Exact CP03-C findings and narrow helper extraction are documented in `CP02_CP03_PREPARATION.md`. Do not generalize this selection to the complete MCP suite.
- Live exercise deviation (`CP01-DEV-001`, RUL-390): five session attempts (maximum three), four loaded the model (maximum three), five real text-embedding calls (maximum twelve), three succeeded and two failed. Live dependent cases T13, T21, T29 and T30 are retained as `OBSERVED_WITH_DEVIATION`; they are not compliant live qualification. Other synthetic/static evidence keeps its separate status. Failed session post-close worker/model/lock telemetry is NOT_OBSERVED. No further live sessions will be run.
- Observed functionality in the three successful sessions: existing eight-video EG2 generation returned 3 hits for the repeated query; repeated ordered hit/source/PTS/timebase projections were identical. Successful teardown left zero workers and released the MPS lock. Five generation artifacts were byte-identical before/after the final runs. All 8 original source files matched the preserved owner manifest SHA-256 values.
- Personal startup enforces offline-mode environment flags; a generated test shows a missing flag blocks loader entry. The reported live shell supplied all flags. No network-denial monitor or packet-level telemetry was active, so network-level containment is NOT_OBSERVED. Static and synthetic checks establish only process-environment flag enforcement.
- Live checks were local, offline-flagged, sample-only evidence. They do not establish archive-scale retrieval quality, product usability, concurrent Desktop/MCP execution, or release qualification.
