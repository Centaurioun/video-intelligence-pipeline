# RUL-137 Durable Evidence — Acceptance Reconciliation

**Authority:** RUL-138 Principal Architect directive, 2026-12-16
**Disposition:** RUL-137 regression campaign and D1 static inventory accepted, subject to this durable evidence review before engineering integration.
**Evidence class:** dependency regression tests are synthetic/local test evidence; model/runtime records are static identity matches only.

## Frozen product candidate

- Reviewed product commit: `626c18648c9c066a4aa131735ca743707a378843`
- Reviewed product tree: `1d54be47b914ab9af2c0491bb5e3a43cb2d96578`
- Published candidate tip at RUL-137 execution: `f610ff19fc40feb028e4af141be3bab09352507f`
- Candidate tip tree: `24385b747f86f2082fe79a423a13ec0b4cc70115`
- Candidate product commit and tree were independently checked by the Principal Architect; the product commit signature was verified.

## RUL-137 disposition

| Field | Status |
|---|---|
| `TRACK_A_REGRESSION_STATUS` | `VERIFIED` — 38/38 passed, 0 failed, 0 skipped |
| `TRACK_A_PACKAGE_IDENTITY` | `VERIFIED` — six authorized wheel identities and installed versions matched |
| `TRACK_B_MODEL_INVENTORY_STATUS` | `VERIFIED` — 12/12 declared artifacts matched expected sizes and SHA-256 |
| `TRACK_B_RUNTIME_IDENTITY_STATUS` | `VERIFIED (STATIC ONLY)` — 49/49 static distributions matched the v2 lock |
| `D2_REQUIRED` | `NO` for acquisition based on the matching D1 inventory; no D2 authority follows |
| `D3_READINESS` | `NOT_ESTABLISHED` — no runtime execution, model loading, inference, or MPS qualification occurred |
| `ENGINEERING_INTEGRATION_READINESS` | `HELD` until RUL-138 A1 review and A2/A3 completion |
| `PRODUCT_ACCEPTANCE / GATE_PROMOTION` | `NOT_GRANTED` |

## Independent review

- Track A read-only reviewer: `01a27e48-4b8f-7251-a603-b53a5c46d1ab`. The reviewer checked the exact candidate and isolated environment, all six package versions and wheel hashes, dependency consistency, and reran all four suites together: 38 passed, 0 failed, 0 skipped. The original per-suite execution was separately recorded as 4, 7, 8, and 19 passes.
- Track B read-only reviewer: `01a27e4f-02a8-78f0-b266-834bf201b354`. The reviewer independently matched all 12 artifact sizes and hashes, all 49 installed distribution names/versions, and the lock digest. It did not execute the runtime or model.
- Original local evidence receipts remain preserved outside the repository. This sanitized Git record intentionally omits machine-specific absolute paths and private host details.

## Limitations and unresolved state

- Static identity does not establish upstream artifact authenticity, runtime interpreter patch identity, model compatibility, successful inference, MPS operation, or operational qualification.
- The runtime interpreter entrypoints were symlinks and were not followed or executed during D1.
- No real media, source-media directory, provider, application, or Bridge was accessed or launched.
- Reference-pack integrity is `SKIPPED / NOT_OBSERVED` in the relevant workspace-verifier evidence; RUL-137 did not re-run that check.
- Historical incidents RUL-059 and RUL-060 remain unresolved. T10-B1 remains held.
- No product file, canonical `main`, or engineering ref changed during RUL-137.

Detailed sanitized records:

- [Track A regression and package evidence](TRACK_A_REGRESSION.md)
- [Track B static model and runtime inventory](TRACK_B_STATIC_INVENTORY.md)

## Six-cycle evidence refinement

1. **Identity:** frozen product commit/tree and published candidate tip are stated separately.
2. **Execution:** per-suite outcomes and the independent combined rerun are distinguished.
3. **Dependencies:** downloaded wheel identity, installed package identity, and dependency consistency are separately recorded.
4. **Artifact inventory:** model artifact size/SHA matches are kept separate from upstream authenticity.
5. **Runtime limits:** static package metadata does not become executable runtime or MPS evidence.
6. **Authority:** integration, D3, real-media pilot, product acceptance, and Gate promotion remain separate decisions.
