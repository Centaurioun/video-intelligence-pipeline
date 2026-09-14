# Gate 3 Sandbox — Builder A Freeze Record

**Status:** `FROZEN`  
**Owned branch:** `experiment/gate3-builder-a-reuse-v1`  
**Candidate A implementation SHA:** `b8af3378da7c9b84a07573f5c71ca03ae86f1087`  
**Implementation parent:** `06b4bf7402fc38b99e4858cd6606e79248e19dcb`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Gate-3 maturity:** `M1_CONTRACTED`

## Freeze relationship

The commit containing this freeze record is required to be the direct, documentation-only child of Candidate A implementation SHA `b8af3378da7c9b84a07573f5c71ca03ae86f1087`. The implementation bytes are frozen at that implementation SHA and are not modified by the freeze-record commit.

## Durable Candidate A surface

- 29 `src/gate3` modules.
- 38 `tests/gate3` test modules.
- Exactly 12 Gate-3 schemas.
- 3 Gate-3 scripts:
  - `scripts/make-gate3-receipt.py`
  - `scripts/run-gate3-suite.sh`
  - `scripts/verify-gate3.py`

### Verified durable tree identities

- `src/gate3`: `38407655e897c9afe884dc707cd35eaba46d859b`
- `tests/gate3`: `f27983a1d622e56cabb2506465990e4211bc2b68`
- `schemas/gate3`: `c305c67ced13a0b81014e02b98ffc6a2eef5dfdd`

The Master Auditor independently verified the durable implementation structure and spot-checked the following Candidate A surfaces before this freeze record was created:

- B2 named-byte remeasurement;
- `TimeBase(1, media_timescale)` semantics;
- M-8 constrained-field validation;
- receipt-side measured `stream_index` binding;
- rational/timescale regression.

## Reuse provenance and included repair surfaces

Candidate A is the reuse-first durable materialization of the existing Gate-3 R&D rather than a fresh redesign. It preserves the previously materialized implementation and the known repair surfaces incorporated before the implementation SHA was created, including B2 byte remeasurement/adversarial coverage, M-8 ingress hardening, source-digest/stream/tail binding, receipt evidence chaining, run-manifest/resource/lease machinery, and the `media_timescale=1000 -> TimeBase(1,1000)` temporal correction.

## Disposable Linux / Python 3.13.5 evidence

The following observations were produced by the disposable predecessor/final candidate tree before durable publication and are recorded here without upgrading them to target-Mac certification:

- Python compile: PASS.
- Strengthened targeted tests: 15/15 PASS.
- Full tests: 79/79 PASS.
- Authoritative serial runner: 38/38 modules executed, 0 failures.
- Total wall time: approximately 21.796 s.
- Lease wall time: approximately 21.234380119 s.
- Peak synthetic artifact footprint: approximately 0.029086 MiB.
- Observed heavy concurrency: 1.
- Receipt:
  - `m3_would_be_claimable=true`
  - `m3_blocked_by=null`
  - `evidence_errors=[]`

This evidence is **not** target-Mac certification and does not promote Gate-3 maturity.

## NOT_OBSERVED / RUNTIME_REVALIDATION_REQUIRED

The following remain `NOT_OBSERVED` / `RUNTIME_REVALIDATION_REQUIRED` for the frozen Candidate A:

- macOS target execution;
- Python 3.14.7 target execution;
- FFmpeg/ffprobe 9.0.1 target validation;
- later selected-candidate integration/runtime validation.

## Sealed independence and ownership

Before Candidate A freeze, Builder A did **not** inspect:

- `experiment/gate3-challenger-b-v1`;
- Candidate B;
- Challenger-B findings;
- Master Auditor reports;
- Cold Auditor reports.

This freeze operation is authorized to write only `experiment/gate3-builder-a-reuse-v1`. No other branch/ref is modified by the freeze operation.

## Maturity

Gate-3 maturity remains exactly `M1_CONTRACTED`. This freeze record makes no Gate-promotion, production-eligibility, protected-media, or real-media execution claim.
