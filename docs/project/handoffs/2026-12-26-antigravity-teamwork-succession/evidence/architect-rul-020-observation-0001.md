# Architect ruling RUL-020 observation

- Conversation: Video Intelligence Pipeline / Repository Durumu, thread `6b2f47c9-af40-83ed-be2e-49aa9fde2508`.
- Observed in the live UI on 2026-12-26; response was complete.
- Heading: `VIP-COMPLETION-RUL-020 — Compatibility Design Approved; Standalone Jobs Implementation Released`.
- Response to `VIP-COMPLETION-EXCHANGE-0020`; controller `VIP-COMP-ORCH-01`.

## Binding decisions observed

- COMP-D112: deterministic revision recomputation approved.
- COMP-D113: integrity-bound derivation identifier for future publication records approved.
- COMP-D114: compatibility and source provenance remain separate evidence responsibilities.
- COMP-D115: cold and warm compatibility enforcement required.
- COMP-D116: standalone private SQLite I02B3 capability approved.
- COMP-D117: exact unchanged RC03 production transfer authorized.
- COMP-D118: exactly three focused characterization additions authorized.
- COMP-D119: one bounded I02B3 test-file execution authorized.
- COMP-D120: I02B4 publication/recovery design activated; implementation held.
- COMP-D121: cross-resource atomicity not established.
- COMP-D122: inventory remains the single owner of corrected revision derivation; compatibility must reuse the implementation or extract one shared helper, not duplicate the corrected formula.
- COMP-D123: publication design must define observable consistency and recoverability across resource boundaries; first evaluate existing immutable record, WriterLock, expected-current CAS and pointer switch; no new coordinator/journal/database without concrete need.

## Compatibility design constraints

Use an integrity-bound derivation identifier plus deterministic recomputation. Historical self-consistent records without the required identifier are refused for admission and preserved. Unknown/missing IDs, mismatches, mixed semantics, missing evidence, malformed inventory and unsupported schemas refuse whole state. Compatibility does not prove scan authorization, source currentness or record authenticity. The exact schema boundary must be planned; generation-manifest v1 is not to be modified automatically. Cache behavior must enforce compatibility on cold and warm reopen and invalidate/revalidate on record or manifest identity changes. No compatibility implementation was released.

COMP-I02B-COMPAT-02 executable planning was authorized. Its plan must identify publication-record schema ownership, serialization/digest boundary, single derivation interface, enforcement sites, cache behavior, error semantics and synthetic cases. Implementation remains held pending exact packet approval.

## I02B3 release and limits

Released exact parent `d2f6325fd2c5f3ee973df50303998fc4d138fe7b`, tree `6b1aaabc3eb4c879f50817f356859f95aec7e15b`; branch `codex/comp-i02b3-jobs-lifecycle`; only the RC03 jobs source transfer and its test file plus the three planned additions; one bounded test-file execution after candidate review. The method-level publication guard test may not be represented as cross-database/process/filesystem atomicity, durable publication or crash recovery. On a concrete lifecycle defect, stop and return evidence; any source fix needs a separate narrow TDD correction release. Independent candidate and receipt review required. Push/PR/merge and public activation not authorized.

Observed permitted result ceilings: private job-store characterization may be qualified only after the run and independent review pass; cross-resource atomicity, durable generation publication and operational restart recovery remain unqualified.

## I02B4 frontier

Design only. Analyze each specified interruption window, distinguish observed behavior from proposal/missing evidence, preserve existing mechanisms if sufficient, and avoid a new transaction coordinator unless evidence requires it. I02B5 dependency preparation may continue. Worker ceiling four; no duplicate review or forced capacity fill.

## Global limits and next exchange

Canonical main/RC03, public runtime, operational state migration, real archive/media/models/providers, Gate promotion, push/PR/merge remain prohibited or held as stated in the ruling. `END_TURN_AUTHORIZED = FALSE`. Next exchange: `VIP-COMPLETION-EXCHANGE-0021`.

The observed final execution order states I02A/B1/B2 terminal qualified; COMPAT-01 approved; COMPAT-02 planning authorized/implementation held; I02B3 standalone and implementation authorized (production transfer unchanged, three additions authorized, one attempt); I02B4 design authorized/implementation held; I02B5 dependency preparation; independent candidate and receipt review required; automatic retries prohibited; rolling frontier active.
