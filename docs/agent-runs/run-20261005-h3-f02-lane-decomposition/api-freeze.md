# H3-F02 API Freeze Gate

**Plan status:** `F02_PARALLEL_IMPLEMENTATION_PLAN_READY`

**Implementation state:** not dispatched; no BUILD authorization from this artifact

**Core:** `h3-f02-core-v1.0.0` / `59079ef8cdab590c6c0aadb0e421688102fbf6a72b2cd5fa7e4d6c1ba87f8318`

**Prebuild audit review commit:** `58f78abd1a34cef32d22518d639f37dffe60d002`

## Dispatch preconditions

The reviewed audit binds F01 to `cf8567cbbba321e79059b5e029e58c326dee9d01`. C04 and E05 were `PLANNED` with no candidate generation or verification ref, and remain unsatisfied for this task. Before any lane starts, the launch overlay must name exact compatible `BUILD_GREEN` commit/tree heads and verification refs for F01/C04/E05, reconcile every F02 consumed-contract fingerprint, and map current C04/E05 symbols and tests. Otherwise status remains `BLOCKED`; no implementation lane runs.

## Frozen value model

| Value | Owner | Frozen members/meaning |
|---|---|---|
| `WorkloadConfig` | W | Versioned, integer-only config. `source_count` 1–4; `operations_per_source` 1–8; `synthetic_payload_bytes_per_operation` 0–4096; `repetitions` 1–3; explicit generator/config schema version; no host-derived defaults. |
| `FaultEvent`, `FaultSchedule` | F | Event has unique nonnegative `sequence`, `case_id`, `point`, and disposition. Schedule is an immutable sequence in explicit order. A case is PASS-eligible only after deterministic injection and observed assertions; `NOT_YET_HARNESSED` and `UNREACHABLE` never pass. |
| `WorkloadIdentity` | W | Identity schema version; seed; exact F01/C04/E05 dependency commit heads; complete WorkloadConfig; synthetic manifest SHA-256; C04 generation ID; C04 space ID; representation/tool config SHA-256 or explicitly typed synthetic seam identity; full frozen FaultSchedule. |
| `WorkloadBundle` | W | WorkloadIdentity, canonical identity bytes/digest, deterministic synthetic fixture bytes and stable logical operation keys. |
| `RecoveryResult` | R | Workload/dependency/attempt identities, fault outcomes, exact C04 journal and SQLite observations, exact E05 receipt linkage, pre/post state digests, and no-side-effect sentinel counts. It is an observation/result carrier, not a product record. |

## Frozen identity algorithm

Canonical identity JSON uses UTF-8, sorted object keys, compact separators, no floating-point values, and the frozen identity schema. `workload_id` is SHA-256 of those canonical bytes. The payload includes, without omission: `seed`, exact `dependency_heads`, full `config`, `generation_id`, `space_id`, representation/tool config digest or explicit typed synthetic seam identity, and `fault_schedule`; it additionally binds synthetic `manifest_digest` and schema/version identity. The representation/tool identity must be validated and included in known-answer and changed-input examples. Fault events sort by and preserve unique explicit sequence. Fixture bytes and stable operation keys are deterministic functions of the frozen identity. Timing/resource measurements remain outside the payload.

`attempt_ordinal` is a positive integer. `attempt_id` is SHA-256 over canonical JSON containing the frozen `attempt_identity_schema`, `workload_id`, and `attempt_ordinal`. Retrying does not change workload identity; each new ordinal produces a distinct attempt identity.

## Cross-lane call boundary

1. F constructs `FaultSchedule` from `(seed, config, generation_id, space_id)` without importing W or R.
2. The launch overlay supplies `representation_or_tool_config_identity` from the exact dependency-bound candidate/config, or an explicitly typed synthetic seam identity. W constructs `WorkloadBundle` from `(seed, dependency_heads, config, manifest_digest, generation_id, space_id, representation_or_tool_config_identity, fault_schedule)` and computes the canonical identity/digests.
3. R consumes the bundle plus `(attempt_ordinal, exact C04 adapter, exact E05 evidence/adapter)` and returns `RecoveryResult`.

Names above are the plan-level frozen boundary. Before BUILD, the launch API ledger must define concrete type fields, signatures, errors, and adapter methods by citing the exact dependency candidate symbols. No guessed C04/E05 method, response, or receipt field may enter code. If exact candidates require a compatible signature adjustment, revise this API freeze before dispatch; if the change affects a running lane, mark it `STALE_IN_FLIGHT` and reconcile.

## Shared-field ownership

- W owns seed field, configuration and dimensions, workload/generation/space/manifest binding, canonical serializer, workload digest, and attempt-ID derivation.
- The launch overlay supplies exact dependency commit heads and the C04-derived `generation_id` / `space_id`; W binds those inputs and R revalidates them against C04.
- F owns fault event schema, event list, deterministic scheduling and status. W consumes the final schedule and includes it in `workload_id`; R consumes that same immutable schedule.
- R owns attempt ordinal selection per run, checkpoint/restart observations, pre/post digests, and result assembly. It uses W's deterministic attempt-ID function and never rewrites workload identity.
- No lane owns shared types by editing another lane's file. Cross-lane schema changes require a new freeze revision.

## Freeze acceptance checklist

- [ ] Exact compatible F01/C04/E05 heads, trees, verification refs, and consumed fingerprints recorded.
- [ ] Concrete C04 journal/resume/idempotency/SQLite-tail and E05 verifier/QC/receipt symbol mappings recorded.
- [ ] Concrete immutable focused-test entrypoints and environment invocation recorded.
- [ ] Canonical identity and attempt identity known-answer examples recorded, including one changed-input digest case.
- [ ] Three writer/test pairs remain disjoint; aggregator has no authority to rewrite outputs.
- [ ] No unresolved shared-field owner, no placeholder dependency head, and no API/contract delta.

Until all checks pass, W/F/R are `NOT_READY` and no parallel implementation begins.
