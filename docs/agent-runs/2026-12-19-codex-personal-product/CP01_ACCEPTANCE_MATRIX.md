# CP01 Acceptance Matrix (Controller Verification)

**Candidate:** this evidence commit is the frozen CP01 review candidate; its exact commit and tree are recorded in Git and the review handoff.
**Rulings:** VIP-RUL-386 through VIP-RUL-389.
**Evidence level:** controller-run tests and local runtime checks. Architect acceptance is pending. The live-check evidence includes a controller-reported session-cap deviation and is not a compliant qualification exercise.

The original CP01 rulings establish numbered acceptance groups but do not supply individual prose for T01–T17 in the persisted ruling ledger. The first table maps those checks to the approved implementation plan; this is a Controller coverage map, not a replacement Architect contract.

## CP01-T01–T17 — RUL-386 coverage map

| IDs | Coverage | Evidence | Status |
|---|---|---|---|
| T01–T02 | Closed PERSONAL_LOCAL config and explicit mode; conflicts and implicit fallback rejected | `test_personal_local_retrieval_capability.py`, `test_actual_pilot_search_transport.py` | PASS |
| T03–T05 | No query/session/model-load entitlement; 65 queries across each of three sessions with clock advanced beyond 2 hours | `test_personal_session_has_no_cumulative_query_or_restart_entitlement` | PASS (runtime doubles) |
| T06–T07 | Historical pilot policy/release and hardware trust are not required by personal config/session | Closed-config tests; exact C11 personal reader; bounded live config/open | PASS; no current pilot authority supplied |
| T08 | Invalid query/top-k rejected before retrieval | `test_personal_session_preserves_input_validation_and_cancellation` | PASS |
| T09 | Per-operation resource ceiling fails closed and tears down runtime/MPS lock | `test_personal_runtime_resource_ceiling_fails_closed_and_unloads_model` | PASS |
| T10 | Cancellation, emergency stop and shutdown release resources | T31–T37, historical local-policy stop tests | PASS |
| T11–T12 | Shared exclusive MPS lane and offline containment retained | Personal session tests; historical transport tests; live EG2 run with offline environment | PASS for serialized path; concurrent cross-process PERSONAL_LOCAL stress not run |
| T13 | Source and temporal result provenance retained | Live result includes source hash, occurrence binding, stream, integer PTS and rational timebase | OBSERVED_WITH_DEVIATION (live session cap) |
| T14 | Desktop explicitly selects the personal configuration and projects personal result marker | Swift parse; added startup parsing test source | Syntax PASS; XCTest blocked by host toolchain mismatch |
| T15 | Bridge/MCP shares the same session opener | Shared opener test; historical transport suite | PASS at Python boundary; complete MCP integration suite has pre-existing helper import failures (see below) |
| T16–T17 | Integrity, receipts and historical behavior remain unchanged | T18–T30 tests; 131-test focused/historical suite; before/after digest checks | PASS within tested scope |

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

- Focused Python verification, existing compatible Python 3.13 environment: **131 passed** across `test_personal_local_retrieval_capability.py`, `test_open_query_local_policy.py`, `test_actual_pilot_search_transport.py`, and `test_local_policy_authority.py`.
- Exact eight CP03 baseline nodes reproduced before code changes: **8 failures**, recorded separately in `CP02_CP03_PREPARATION.md`; CP03 fixes are not authorized by CP01.
- Swift source syntax parse passed. `swift test` cannot complete under the current host toolchain because its build invocation uses unsupported `-target-arch-variant` and CryptoKit is unavailable; XCTest result is NOT_OBSERVED.
- A broader MCP integration collection attempt had 11 failures in the separate signed personal-library tests due `test_personal_local_search` helper import mismatch (`_completed_receipt` absent), plus duplicate-basename collection conflicts in a combined run. Base-commit reproduction of these test-harness failures is NOT_OBSERVED. No claim of MCP end-to-end XCTest/Python integration qualification is made.
- Live exercise deviation (`CP01-DEV-001`, RUL-390): five session attempts (maximum three), four loaded the model (maximum three), five real text-embedding calls (maximum twelve), three succeeded and two failed. Live dependent cases T13, T21, T29 and T30 are retained as `OBSERVED_WITH_DEVIATION`; they are not compliant live qualification. Other synthetic/static evidence keeps its separate status. Failed session post-close worker/model/lock telemetry is NOT_OBSERVED. No further live sessions will be run.
- Observed functionality in the three successful sessions: existing eight-video EG2 generation returned 3 hits for the repeated query; repeated ordered hit/source/PTS/timebase projections were identical. Successful teardown left zero workers and released the MPS lock. Five generation artifacts were byte-identical before/after the final runs. All 8 original source files matched the preserved owner manifest SHA-256 values.
- Live checks were local, offline, sample-only evidence. They do not establish archive-scale retrieval quality, product usability, concurrent Desktop/MCP execution, or release qualification.
