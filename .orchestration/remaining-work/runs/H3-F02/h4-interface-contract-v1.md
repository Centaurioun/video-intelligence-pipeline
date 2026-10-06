# H3-F02 H4 Interface Contract v1

Bound to launch overlay SHA-256 `4272dac5e3f6bbce0f1e8fb8c0fdf45f0402937444c3e7ff807514172570e035` and base `3db8266985a900b0a8af562631b6c25f58ea8d0c`. This is an internal test/implementation seam for synthetic apparatus only; it does not modify F01/C04/E05 surfaces. Interface revision 1.1 adds the E05 `validate_receipt` adapter call so stale receipt refusal and verifier ordering are exercised explicitly.

## Workload surface (`gate2.workload`)

- `WorkloadSpec`: explicit integer seed; bounded dimensions `jobs`, `stages`, `artifact_bytes`, `cost_units`, `fault_position`, `concurrency`, `repetitions`; exact dependency identities `f01_sha`, `c04_sha`, `e05_sha`; and a configuration digest.
- `generate(spec) -> SyntheticFixture` derives deterministic fixture bytes and deterministic fault schedule from the entire spec/identity. Fixture exposes `to_bytes()` and `fixture_digest`.
- Same full identity yields byte-for-byte output/digest/schedule; changing any dependency or configuration identity creates a different generation. No clocks, external data, or media inputs.

## Fault surface (`gate2.faults`)

- Preserve the 13 stable fault-class identifiers `a` through `m` and expose exactly `HARNESSED`, `NOT_YET_HARNESSED`, `UNREACHABLE` capability states.
- `capability(fault_class)` is deterministic. `inject(fault_class, payload)` yields a result that can be PASS only for a HARNESSED injector that actually detects the injected condition. Unavailable states remain explicit results, never PASS.
- Duplicate key, synthetic concurrent writer, and referential divergence faults are HARNESSED/detectable. Truly unsupported modes remain NOT_YET_HARNESSED or UNREACHABLE.

## Recovery surface (`gate2.recovery`)

- `RecoveryBinding` binds exact F01/C04/E05 SHA, workload/config digests, previous/current manifest digests, generation ID, semantic space ID, and receipt identity.
- `RecoveryHarness.open(checkpoint_path, binding, adapter)` validates a closed, integrity-checked apparatus checkpoint or creates a new one. Any stale binding or corrupt/partial state fails closed.
- Adapter protocol: `validate_receipt(receipt_identity) -> bool`, `reconcile_sqlite_tail()`, `start_or_resume(binding) -> operations`, `is_complete(operation_id)`, `apply_idempotent(operation_id)`, `mark_complete(operation_id)`, `state_digest()`. `validate_receipt` exercises the E05 verifier/receipt seam through a deterministic fake; invalid identity fails closed before writes. Adapter delegates operation truth and product journal authority to the current C04 journal; SQLite tail reconciliation precedes resume. The harness checkpoint stores only apparatus attempt/checkpoint measurements and pre/post state digests, never a second operation journal or provenance record.
- `run(crash_point=None)` supports `before_action` and `after_side_effect_before_completion` synthetic crash points. Reopening/replaying must converge with idempotent adapter operations and no duplicate canonical writes.
- Report contains deterministic attempt/checkpoint/work/fault measurements and explicit `NOT_OBSERVED` carriers for archive reliability/scale, wall-clock, protected media, and provider/model behavior. It makes no adoption decision.

## Integration-test coordination

`tests/gate2/integration/test_recovery_apparatus.py` is exclusively owned by lane F02-H4-INTEGRATION-TESTS-001. That lane writes the contract-level tests first and must report an assertion-level RED before lane F02-H4-RECOVERY-001 begins editing `recovery.py`. The RED check may assert the missing public module/API through a controlled assertion; it must not fail at collection/import. The workload and fault lanes have independent RED/GREEN cycles and no shared source/test paths.
