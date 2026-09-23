# V3 certification lane A

status=NEEDS_WORK
base_sha=49b7617de731edc7071e9169ee440c27fb5625b0
scope=read-only certification of Task 3/Task 5/authorization/tail boundaries

## Evidence inspected

- `src/vip_fvs/real_source_service.py` imports and invokes
  `refine_retrieval_candidate`, persists the returned measured record, and
  stores a compact ReviewBundle summary with the artifact path and evidence
  digest. This is directionally correct for Task 3.
- `src/vip_fvs/real_plan.py` resolves the persisted artifact and calls the
  real `gate3.refinement.is_binding_eligible`; the old temporary predicate
  replacement is absent. This is directionally correct for Task 5.
- `src/vip_fvs/real_preview_verifier.py` explicitly refuses a terminal
  interval without a measured Gate-3 tail derivation.
- `src/gate3/plan.py` imports `is_binding_eligible` by value and performs the
  authoritative check during `EditPlanRevision` construction, so the no-
  monkeypatch requirement is meaningful.
- `python3 -m compileall -q src/vip_fvs` and `git diff --check` pass.

## Blocking findings

1. `src/vip_fvs/real_plan.py:200-201` references `ref` in the
   `pinned_evidence_digests` comparison before `ref` is assigned. The code
   now assigns `summary = bp["refinement"]` and `full_ref = ...`, but the
   comparison remains `{rid: ref["evidence_digest"]}`. Any non-`None`
   `pinned_evidence_digests` path raises `UnboundLocalError` instead of
   validating the requested authority pin. Replace this with the authoritative
   full record or the summary digest, then exercise the path.

2. `src/vip_fvs/cli.py:_prepare_real` still treats
   `args.pilot_authorization` as an opaque string and manufactures an in-memory
   authorization dictionary. It does not call `load_pilot_authorization` or
   validate an owner-created, digest-bound authorization artifact carrying the
   required query/model/semantic-space/index/operation/local-only/expiry/
   revocation scope. The service-side mapping checks cannot repair this because
   the CLI itself creates the values (including zero-filled policy/scope
   digests). This violates the exact authorization requirement and must fail
   closed before `_real_runtime()`/source bytes are touched when the supplied
   authorization is missing, malformed, stale, or out of scope.

3. Existing generated integration coverage remains incompatible with the new
   contract: `tests/vip_fvs/integration/test_real_source_prepare.py` passes
   `authorization=object()` and does not inject a refinement adapter, while
   the service now rejects opaque authorization before probing. The V3 RED/GREEN
   record says focused pytest could not execute, so this is not a verified
   regression pass. Update or add a full generated fixture vertical chain that
   reaches prepare -> ACCEPT -> plan without monkeypatching either
   `gate3.refinement.is_binding_eligible` or `_preview_real`, then run it in an
   environment with the test dependencies.

## Non-blocking observations

- The persisted refinement is written canonically with sorted JSON and includes
  source probe references. The code should additionally ensure the artifact
  itself is digest-bound to the exact bytes that the plan resolves; the Gate-3
  predicate currently supplies the byte remeasurement check when the record
  carries `container_path`.
- V3 receipt status is correctly `IMPLEMENTED_PENDING_FULL_RUNTIME_CERTIFICATION`,
  not a completion claim. No real media was accessed by this lane.

## Verdict

NEEDS_WORK. The adapter and predicate-replacement portions are present, but the
undefined variable is a deterministic plan-path defect and CLI authorization is
still opaque/manufactured. Do not issue the V3 READY envelope until both are
fixed and the unmonkeypatched generated vertical chain is executed.
