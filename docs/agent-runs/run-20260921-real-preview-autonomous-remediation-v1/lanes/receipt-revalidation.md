# Lane receipt-revalidation — real preview receipt/QC contract audit

## Identity and scope

```text
run_id=run-20260921-real-preview-autonomous-remediation-v1
lane_id=receipt-revalidation
worktree=/private/tmp/remediation-receipt-revalidation
branch=agent/run-20260921-real-preview-autonomous-remediation-v1/receipt-revalidation
base_sha=e31db3e1a88d5e97ca77e3f48166ee9611d2182a
write_mode=REVIEW_ONLY
intended_effective_model_reasoning=gpt-5.6-luna/medium
```

This lane audited `real_preview_receipt.py`, `real_preview_qc.py`, the
`preview-real` CLI path, and their focused tests. No protected source, real
preview, provider, network, cloud, model, or production/export execution was
used. Only this memo is a candidate write.

## Evidence inspected

- `src/vip_fvs/real_preview_receipt.py`
- `src/vip_fvs/real_preview_qc.py`
- `src/vip_fvs/real_preview_verifier.py`
- `src/vip_fvs/cli.py` (`_preview_real`)
- `schemas/vip_fvs/real_preview_receipt.v1.json`
- `tests/vip_fvs/unit/test_real_preview_receipt.py`
- `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py`
- `tests/vip_fvs/integration/test_real_preview_cli.py`
- Prior diagnostic evidence in `docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/lanes/lane-05-verifier-contract.md`

## Findings

### R1 — self-consistent forged `SUCCEEDED` envelopes are accepted (high, confirmed)

`RealPreviewReceipt.create()` validates required shape, digest syntax, scope,
and the envelope's own canonical digest, but does not enforce the semantic
success implication. A record with `status="SUCCEEDED"` can carry verifier or
technical-QC statuses other than `PASS`; the nested `attempt_id` values are not
required to equal the receipt `attempt_id`. `load_real_preview_receipt()` only
recomputes the envelope digest and calls `create()`, so it cannot repair this
gap after persistence. This allows a digest-valid but non-authoritative success
receipt to remain loadable.

### R2 — receipt builder does not bind evidence refs to persisted bytes (high,
confirmed)

`build_real_preview_receipt()` stores `digest(verifier_record)` and
`digest(qc_record)` while accepting `verifier_ref` and `technical_qc_ref` as
strings. It does not require those paths to exist, read their canonical JSON,
or compare the on-disk bytes to the recorded digest. The CLI happens to write
the two files immediately beforehand, but direct callers and later consumers
can receive a sealed receipt whose referenced evidence is absent or different.
The same issue applies to `preview.output_ref`: receipt creation records the
adapter's measured digest/byte count but does not prove that the referenced
output still exists or matches those values.

### R3 — successful receipt does not establish verifier/QC artifact existence
or attempt coupling on load (high, confirmed)

Even if a receipt was initially built from valid files, deleting or replacing
`verifier.json`/`technical-qc.json` after sealing does not affect
`load_real_preview_receipt()`. A downstream success consumer must therefore
perform authoritative revalidation instead of treating the loader as a proof
of PASS/PASS evidence.

### R4 — failed/refused receipt compatibility must be preserved (medium,
contract decision required)

The builder emits `status="FAILED"` when either nested status is not `PASS`,
and does not require upstream lifecycle files in that branch. This is the
needed failure-retention shape. However, `TechnicalQC.evaluate()` emits
`BLOCKED` while the JSON schema's attestation status enum permits only
`PASS|FAIL|NOT_OBSERVED`; the Python receipt creator currently does not enforce
that enum. Remediation must explicitly choose whether a blocked technical QC
is projected to receipt `FAIL`, whether `BLOCKED` is added to the receipt
schema, or whether failed receipts use a distinct unvalidated diagnostic
status. It must not make failed/refused receipts unloadable merely to close the
success path.

## Minimal RED test set

These tests should be added to the existing unit/adversarial receipt tests;
they are synthetic-only and require no media tools.

1. **`test_succeeded_receipt_requires_pass_pass_and_matching_attempts`**:
   start from `valid_record()`, mutate verifier status to `FAIL`, QC status to
   `PASS` (and separately QC to `BLOCKED`), or mutate either nested attempt ID;
   `RealPreviewReceipt.create()` or the designated authoritative loader must
   reject each record. This is the direct R1 regression oracle.
2. **`test_succeeded_receipt_requires_existing_matching_evidence_files`**:
   create canonical `verifier.json` and `technical-qc.json` fixtures whose
   bytes match the nested digests, then assert the authoritative success
   revalidation passes; delete one, replace one, and alter its attempt/status,
   asserting a stable refusal. This is the R2/R3 oracle.
3. **`test_failed_receipt_remains_loadable_without_upstream_artifacts`**:
   build a failed/refused record with non-PASS nested evidence and unresolved
   upstream refs, save it, and assert it can be loaded as a non-authoritative
   failed/refused receipt. Include the chosen `BLOCKED` projection/schema
   behavior explicitly rather than relying on accidental Python acceptance.
4. **`test_preview_output_ref_digest_and_byte_count_are_bound`** (if output
   coupling is assigned here): build a success fixture, then delete or mutate
   `preview.output_ref`; authoritative revalidation must refuse while a failed
   receipt remains readable.

## Minimal implementation ownership

- **Receipt owner (`real_preview_receipt.py`)**: enforce status implication
  and nested attempt identity in the success path; add a narrow authoritative
  `load_and_verify_real_preview_receipt()` (or equivalent) that re-reads
  verifier/QC JSON, recomputes the same canonical digest, checks existence,
  status, attempt, and referenced output digest/byte count. Keep the existing
  canonical envelope loader usable for diagnostics, but make success consumers
  call the authoritative function.
- **CLI owner (`cli.py`)**: write evidence with the same canonical JSON
  encoding used by the receipt verifier and call the authoritative check before
  returning a PASS result. Do not report PASS from `receipt.record["status"]`
  alone unless the chain has just revalidated all refs.
- **Schema/QC owner (`real_preview_qc.py` plus schema)**: resolve the
  `BLOCKED` versus `FAIL` representation for failed receipts. Preserve
  `TechnicalQCReport.status="BLOCKED"` if that is the technical-QC contract;
  project it deliberately at the receipt boundary or update the receipt
  schema and its tests. Do not weaken existing QC checks.
- **Verifier owner (`real_preview_verifier.py`)**: outside this lane's receipt
  implementation, retain/close artifact-to-plan and authorization digest
  binding identified by the prior verifier-contract memo. Receipt
  revalidation cannot infer those missing producer bindings from arbitrary
  nested JSON alone.

## Verification and limitations

Targeted source inspection and `rg` searches were completed from the declared
base. No code tests were modified or run in this review-only lane, and no
runtime success is claimed. The prior diagnostic lane independently records
the same receipt findings and recommends a strict authoritative verifier while
preserving failed/refused receipt usability.

**Verdict: NEEDS_WORK.** A `SUCCEEDED` receipt must not be consumable until
PASS/PASS, attempt identity, evidence-file existence/digests, and output
coupling are authoritatively revalidated. Failed/refused receipts remain a
required loadable failure-retention surface.
