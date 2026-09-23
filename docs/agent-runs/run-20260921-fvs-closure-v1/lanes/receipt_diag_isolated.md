# Receipt diagnostic lane

## Identity and preflight

```text
run_id=run-20260921-fvs-closure-v1
lane_id=receipt_diag_isolated
task=diagnose coordinator manifest/receipt PASS bypass; recommend minimal fix/tests
repository_root=/Users/yusuf/Repos/fvs-closure-receipt
worktree_path=/Users/yusuf/Repos/fvs-closure-receipt
branch=agent/run-20260921-fvs-closure-v1/receipt-diagnostic
base_sha=3cbf7d89a6637d8eca8ed2e794bcb25f8c06b35f
head_sha=3cbf7d89a6637d8eca8ed2e794bcb25f8c06b35f
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-fvs-closure-v1/lanes/receipt_diag_isolated.md
effective_model=gpt-5.6-luna
effective_reasoning=medium
```

The assigned branch/worktree and starting SHA matched the spawn contract. No
canonical source, test, fixture, or configuration files were changed.

## Evidence inspected

- `src/vip_fvs/coordinator.py:68-188` (`SyntheticVerticalSliceServices.run`).
- `src/gate3/runmanifest.py:146-162,165-260` (authoritative attempt-bound
  manifest and module-execution collection).
- `src/gate3/verify.py:180-200` (`run_verification`, persisted report and
  mandatory-check self-validation).
- `src/gate3/qc.py:86-157` (`QCReport.status` and evidence-consuming PASS
  predicate).
- `src/gate3/receipt.py:296-350` (`build_receipt`, persisted evidence loading,
  manifest identity/inventory re-derivation, suite completeness, and fail-closed
  gate calculation).
- `src/vip_fvs/retrieval_adapter.py`, `refinement_adapter.py`, and
  `editorial_plan.py` for the available bridge boundaries.
- Prior whole-branch review memo
  `docs/agent-runs/run-20260921-functional-vertical-slice-milestone/lanes/WHOLE_REREVIEW.md`.

## Reproduction probes

Environment: `PYTHONPATH=experiments:src:. uv run --with numpy --with Pillow
python`.

1. Patched `gate3.verify.run_verification` and `gate3.receipt.build_receipt`
   with wrappers that record calls, then ran the public coordinator against the
   checked-in synthetic fixture. Observed:

   ```text
   CALLS []
   RESULT True PASS PASS PASS
   MANIFEST_KEYS ['NOT_OBSERVED', 'export_eligible', 'scenario', 'schema', 'source_content_digest']
   ```

   Thus a coordinator run returns three PASS labels while invoking neither
   persisted Gate-3 verifier nor authoritative receipt producer.

2. Fed the coordinator's persisted manifest to `gate3.receipt.build_receipt`
   with intentionally incomplete paths. The authoritative producer returned a
   blocked record (no `receipt_status` field) with:

   ```text
   m3_blocked_by=NO_VERIFIER_REPORT
   evidence_errors includes:
   VERIFIER_REPORT_PATH_MISSING
   CONTAINER_MEASUREMENT_PATH_MISSING
   RESOURCE_EVIDENCE_PATH_MISSING
   CANDIDATE_SHA_UNBOUND
   CANDIDATE_REVISION_IDENTITY_UNBOUND
   RUN_MANIFEST_IDEMPOTENCY_KEY_IDENTITY_INVALID
   RUN_MANIFEST_ATTEMPT_IDENTITY_ABSENT
   RUN_MANIFEST_INVENTORY_ABSENT
   SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT
   B2_EVIDENCE_ATTEMPT_UNBOUND
   ```

   This is direct evidence that the coordinator's hand-written manifest is not
   consumable by the receipt contract, even though the coordinator advertises
   success.

## Root cause

The coordinator has two separate execution paths. Retrieval is now delegated to
`vip_fvs.retrieval_adapter.retrieve` (`coordinator.py:91-96`), but everything
after it is still an ad hoc projection. Lines 97-113 manufacture candidate and
refinement dictionaries and call `gate3.ingress.validate_candidate` on a newly
constructed record rather than using the retrieval hit/refinement adapter. Lines
114-157 call some low-level Gate-3 primitives, but then discard their authoritative
records in favor of hand-built stage summaries. Lines 158-165 call
`build_verifier_attestation_from_re_derivation` directly, not `run_verification`,
so no persisted verification report or mandatory-check result is produced. Lines
167-173 do compute `QCReport.status`, but the result is not consumed by a receipt
authority. Lines 174-180 unconditionally write `receipt_status: "PASS"` and a
minimal schema-only manifest; `all_checks_passed` is then hard-coded true at line
181. No attempt identity, idempotency key, candidate revision identity, load-bearing
artifact inventory, module-execution collection, resource evidence, verifier report,
container measurement, or receipt gate result is bound into the returned outcome.

The failure is therefore architectural, not merely a missing assertion: the public
coordinator treats summaries as authority and never crosses the Gate-3 persisted
evidence consumption boundary. `build_receipt` explicitly states that a caller's
`passed` scalar is insufficient and re-derives identity/inventory/suite completeness
from named files; the coordinator supplies none of those files.

## Exact minimal fix recommendation

Keep the local synthetic media seam and existing public result shape, but replace
the hand-authored post-retrieval PASS path with one attempt-bound evidence chain:

1. Generate one `attempt_id` at the service entry and use it for candidate,
   refinement, verifier, module records, manifest, and receipt. Use a distinct
   stable `idempotency_key`; set `input_revision_refs` to the real logical
   revision/candidate identity, never the idempotency label.
2. Retain the real retrieval result. Project its selected `SearchHit` through
   `vip_fvs.refinement_adapter.refine_candidate` (or a narrowly documented
   synthetic-hit projection that points at the generated BMFF seam), and retain
   the returned admitted candidate/refinement records. Do not copy recipe PTS into
   an authoritative refinement summary.
3. Keep `editorial_plan.editorial_decision` and `build_edit_plan`, but persist their
   owner-produced records. Render through the adapter and retain its artifact and
   mapping evidence.
4. Write the owner-produced measurement and resource evidence, then call
   `gate3.verify.run_verification(evidence_dir=..., subjects=[refinement],
   container_path=..., attempt_id=attempt_id)`. Consume the persisted
   `verification-report.json`, not a directly built attestation.
5. Construct `QCReport` from the verifier attestation and authoritative support
   record; use `qc_report.status` only as an input to evidence, never as the
   receipt verdict.
6. Build/persist `module-execution-records.json` with
   `build_module_execution_records`, then build/persist `run-manifest.json` with
   `build_run_manifest`/`persist_run_manifest`. Include every receipt input in the
   output-artifact inventory and ensure the candidate revision is in
   `input_revision_refs`.
7. Call `gate3.receipt.build_receipt(...)` with all persisted paths, exact
   candidate/attempt bindings, module collection, and `out_dir`. Set the public
   `all_checks_passed` only from the authoritative receipt's absence of blocking
   evidence/errors (and QC/report status), never from a literal or local summary.
   Return the receipt record and its digest; preserve the existing stage summaries
   as projections only.

If the existing descriptor-to-BMFF seam cannot satisfy the adapter's named-path
identity contract, make that seam explicit as a small helper in the coordinator or
refinement adapter. Do not weaken receipt/verifier checks or treat descriptor PTS
as measured media bytes.

## Focused regression tests to add

1. `test_synthetic_service_calls_persisted_gate3_verifier_and_receipt`: monkeypatch
   `gate3.verify.run_verification` and `gate3.receipt.build_receipt` with recording
   wrappers; assert both are called once with the same attempt-bound paths and that
   the returned PASS is their result. This fails on the current implementation
   (probe observed zero calls).
2. `test_coordinator_manifest_is_receipt_consumable`: run the public service, load
   the manifest and receipt, assert required manifest fields (`attempt_id`,
   `idempotency_key`, `input_revision_refs`, `output_artifact_digests`,
   `failures`, `tool_runtime_observations`) and required persisted evidence refs
   exist; independently invoke the receipt verifier/readback and assert the same
   verdict. A minimal schema-only manifest must fail.
3. `test_tampered_manifest_or_verifier_report_fails_closed`: alter one persisted
   manifest artifact digest or verifier observation after the run, independently
   call `build_receipt`, and assert a non-claimable/blocking result with the
   corresponding inventory or verifier error. This protects against regression to
   trusting coordinator summaries.
4. `test_coordinator_does_not_promote_manual_pass`: monkeypatch the authoritative
   receipt builder to return a blocked record (or make verifier evidence disagree)
   and assert `all_checks_passed` is false and the public receipt is blocked. This
   catches any residual `receipt_status: "PASS"`/`all_checks_passed=True` literals.
5. Preserve existing retrieval/refinement/QC tests and add a cross-artifact
   assertion that manifest attempt ID == module collection attempt ID == verifier
   attestation attempt ID == receipt expected attempt binding.

## Verdict

`NEEDS_WORK`: the coordinator's successful PASS is not authoritative. The minimal
repair is to persist a complete attempt-bound Gate-3 evidence chain and derive the
public result from `run_verification` + `QCReport` + `build_receipt`; no receipt or
manifest policy should be weakened.

## Blockers / NOT_OBSERVED

- No blocker to diagnosis; focused probes completed.
- The exact synthetic-hit projection needed by `refinement_adapter` is not yet
  implemented on this base and should be resolved by the candidate-write lane.
- No real-media execution, provider inference, model execution, archive-scale
  readiness, or production export was performed.

## Candidate files changed

Only this lane memo.
