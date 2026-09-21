# Certification lane B — forged success, receipt coupling, and hard boundaries

## Preflight

```text
repository_root=/private/tmp/remediation-cert-b-final
worktree_path=/private/tmp/remediation-cert-b-final
branch=agent/run-20260921-real-preview-autonomous-remediation-v1/cert-b
base_sha=9e17e628c993286e65fff73282b607e92144d9bc
head_sha=9e17e628c993286e65fff73282b607e92144d9bc
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/lanes/cert-b.md
effective_model_reasoning=gpt-5.6-luna/medium
```

Run/lane: `run-20260921-real-preview-autonomous-remediation-v1/cert-b`.
No real preview, protected source, provider, network, model, export, or
production execution was performed.

## Scope and evidence inspected

Inspected `src/vip_fvs/real_preview_verifier.py`,
`src/vip_fvs/real_preview_receipt.py`, `src/vip_fvs/local_preview.py`,
`src/vip_fvs/cli.py`, `src/vip_fvs/real_preview_qc.py`, the receipt schema,
the focused adversarial/unit/integration tests, and the remediation ledger and
verifier/receipt lane memos.

## Findings

### B1 — BLOCKER: sealed-authority digest binding is bypassable by malformed fields

The new verifier comparison in `verify_preview()` only rejects an artifact
authority digest when `_is_sha256(actual)` is true and the value differs from
the sealed authority. A forged `PreviewArtifact` with `plan_digest`,
`placement_digest`, `mapping_digest`, or `authorization_digest` set to `None`,
an empty string, or any non-64-hex value therefore bypasses the new comparison.
The rest of verification hashes source/output bytes and can still return PASS;
the final artifact identity merely includes the malformed plan value. The
producer normally emits valid strings, but the verifier's contract explicitly
treats the artifact as untrusted and the dataclass does not enforce these four
field types. The existing regression covers only substituted 64-hex strings,
not missing/ill-typed substitutions.

Required disposition: make each authority digest required and exactly equal to
the re-derived sealed value (without an `_is_sha256` conditional bypass), or
reject malformed digest values before comparison. Add synthetic regressions for
`None`, `""`, and a non-hex/short value for each field. This is independent of
the real attempt and should be fixed before certification PASS.

### B2 — BLOCKER: successful receipt does not bind or revalidate preview output

`RealPreviewReceipt.create()` now correctly enforces SUCCEEDED => verifier/QC
PASS, matching receipt attempt IDs, and existing referenced verifier/QC files
whose byte digests match the nested digest fields. However, it does not require
`preview.output_ref` to exist, remain under the authorized output root, or match
`preview.output_sha256` and `preview.output_byte_count`. Consequently a
self-consistent digest-sealed SUCCEEDED receipt can point at a deleted,
unrelated, or tampered preview while still loading as SUCCEEDED. The CLI writes
the output through `LocalPreviewAdapter`, but `save_real_preview_receipt()` and
later `load_real_preview_receipt()` do not independently preserve this hard
boundary. `build_real_preview_receipt()` likewise trusts the adapter object's
output measurements and stores the path without a byte recheck.

Required disposition: add an authoritative success revalidation that reads the
preview output, checks bytes/digest/count, and checks authorized output-root
containment (or make the success constructor perform that check with the typed
authorization). Add delete, mutate, and outside-root synthetic regressions.
Failed/REFUSED records should remain loadable without requiring success
artifacts.

### B3 — HIGH: sealed authority objects are structural, not typed

`_authority_from_plan()` uses `getattr()` and accepts arbitrary objects exposing
the expected fields and a caller-supplied `compute_digest()`. This is enough for
a self-consistent `SimpleNamespace` authority to be treated as sealed. The
focused fixtures intentionally use structural namespaces, so they do not prove
that production verification rejects forged authority object types. If the
boundary is intended to be typed, require `RealPlanArtifacts` and
`PreviewAuthorization` (or an equivalent closed loader) at the verifier entry
point. This is lower priority than B1/B2 but remains an unresolved hard-boundary
question.

### B4 — MEDIUM: failure receipts can violate the published schema

`TechnicalQC.evaluate()` emits `BLOCKED`; failed receipt construction preserves
that nested status, while `schemas/vip_fvs/real_preview_receipt.v1.json` allows
only `PASS`, `FAIL`, or `NOT_OBSERVED` for attestation status. Python receipt
creation/loading currently does not enforce the schema enum, so a failed receipt
can be accepted by Python but fail schema validation. This does not affect the
observed SUCCEEDED v3 receipt, but it weakens the explicit failure-retention
boundary and needs a deliberate projection or schema update.

## Passes / non-findings

- The four intended 64-hex forged substitutions are covered by
  `test_verifier_binds_artifact_digests_to_sealed_authority` and are rejected
  with stable reason codes.
- Source immutability is checked in the adapter before/after rendering and in
  the verifier via `source_sha256_before == source_sha256_after ==` the
  independently re-read source digest plus byte-count equality. Source/output
  collision and output-root/source separation are enforced by the adapter.
- Final publication uses exclusive hard-link creation and does not overwrite a
  pre-existing final artifact; publication concurrency is not a blocker in this
  lane.
- Receipt success status, verifier/QC PASS requirements, attempt coupling, and
  referenced verifier/QC artifact byte-digest checks are implemented.

## Checks run

- `python3 -m compileall -q src/vip_fvs tests/vip_fvs` — PASS.
- `git status --short` before memo write — clean.
- Focused pytest invocation for verifier/receipt tests — BLOCKED because this
  worktree's Python 3.14 environment has no `pytest` module. No dependencies
  were installed and no real execution was attempted.
- No product files were changed.

## Verdict

`NEEDS_WORK`: B1 and B2 are load-bearing forged-success/hard-boundary gaps;
B3 and B4 remain follow-up contract issues. The current implementation is not
certifiable as a closed success chain solely from the receipt and verifier
changes.

candidate_files_changed=NONE
real_media_accessed=NO
provider_network_model_activity=NO
details_persisted=YES
