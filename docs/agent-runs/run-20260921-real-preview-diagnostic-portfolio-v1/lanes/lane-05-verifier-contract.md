# Lane 05 — verifier / technical-QC / authorization-contract audit

## Identity and isolation

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-preview-lane-05/video-intelligence-pipeline
branch=diagnostic/real-preview/lane-05
base_sha=a4ca08817dc8c5df07d43166cf6248f746abd681
head_sha=a4ca08817dc8c5df07d43166cf6248f746abd681
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-preview-diagnostic-portfolio-v1/lanes/lane-05-verifier-contract.md
```

Run/lane: `run-20260921-real-preview-diagnostic-portfolio-v1/lane-05`  
Intended effective model/reasoning: `gpt-5.6-luna / medium` (Codex child policy).  
Scope: post-render verifier, Technical QC, receipt coupling, and authorization digest binding. No real source, provider, model, cloud, network, or production execution was attempted.

## Files and evidence inspected

- `src/vip_fvs/real_preview_verifier.py`
- `src/vip_fvs/real_preview_qc.py`
- `src/vip_fvs/real_preview_receipt.py`
- `src/vip_fvs/local_preview.py`
- `src/vip_fvs/cli.py`
- `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py`
- `tests/vip_fvs/unit/test_real_preview_receipt.py`
- `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/RESIDUAL_REMEDIATION_RECEIPT_V2.md`
- `docs/agent-runs/run-20260921-preview-debug-v1/preview-v2-execution-failure.md`

The V2 execution record is a genuine fail-closed result: `RENDER_FAILED`, with no preview, verifier, QC, or receipt artifacts. It therefore does not establish a successful downstream chain.

## Commands and observed results

1. `git status --short --branch && git rev-parse HEAD` — clean lane at expected base, `a4ca08817dc8c5df07d43166cf6248f746abd681`.
2. `python3 -m py_compile src/vip_fvs/real_preview_verifier.py src/vip_fvs/real_preview_qc.py src/vip_fvs/real_preview_receipt.py src/vip_fvs/local_preview.py src/vip_fvs/cli.py` — PASS (stdlib syntax check).
3. `git diff --check` — PASS.
4. `PYTHONPATH=src python3 -m pytest -q tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py tests/vip_fvs/adversarial/test_local_preview_authority.py tests/vip_fvs/integration/test_real_preview_cli.py` — NOT RUN: this lane's `/opt/homebrew/opt/python@3.14/bin/python3.14` has no `pytest` module (`No module named pytest`). No dependency installation was attempted.
5. Targeted `rg`/numbered source inspection — findings below.

## Findings

### F1 — verifier does not bind producer artifact digests to the supplied sealed plan/authorization (high, confirmed)

`verify_preview()` checks caller-provided `expected_*_digest` values only when those optional arguments are non-`None` (lines 184–191). In the normal CLI path, it passes `plan_artifacts=artifacts` and `authorization=authorization`, but does not pass any `expected_*_digest` values (`src/vip_fvs/cli.py:52–58`). `_authority_from_plan()` independently validates the sealed plan, placement, mapping, and authorization preimage (`real_preview_verifier.py:30–68`), but it never compares those resolved digests to `artifact.plan_digest`, `artifact.placement_digest`, `artifact.mapping_digest`, or `artifact.authorization_digest`.

Consequently, a producer artifact with valid source/output bytes and valid interval/tool fields but substituted plan/placement/mapping/authorization digest fields can still reach `PreviewVerification(status="PASS")` when the verifier is called with the plan/authorization objects. The receipt builder then records plan digests from `plan_artifacts` rather than proving that the verified artifact carried the same digest tuple. This is exactly the downstream authorization-digest coupling the residual receipt says must be closed.

Required fail-closed check: when `plan_artifacts`/`authorization` are supplied, require all four artifact digest fields to equal the independently resolved sealed values (and require the authorization record digest to equal `authorization.compute_digest()`, already checked internally). Add adversarial tests mutating each artifact field before verification.

### F2 — receipt loader accepts a self-consistent forged `SUCCEEDED` record (high, confirmed by schema inspection)

`RealPreviewReceipt.create()` validates shape, digest syntax, scope, and the receipt's own canonical digest (lines 65–103), but does not enforce cross-field semantics: `status="SUCCEEDED"` is not required to imply `verifier.status="PASS"` and `technical_qc.status="PASS"`; verifier/QC `attempt_id` is not required to equal the receipt `attempt_id`; and referenced verifier/QC files are not loaded and rehashed. A caller can therefore create a self-consistent receipt envelope that claims success while embedding blocked verifier/QC statuses or arbitrary evidence digests. `build_real_preview_receipt()` is stricter in its ordinary path, but downstream `load_real_preview_receipt()` has no authoritative re-derivation.

Required fail-closed check: on load/create, enforce the successful-status implication, attempt identity, and existence/byte-digest validation of verifier/QC artifacts (or define a separate authoritative receipt verifier and require consumers to call it). Do not weaken the existing canonical receipt digest.

### F3 — receipt builder records verifier/QC digests without verifying the referenced artifact bytes (medium/high, confirmed)

`build_real_preview_receipt()` computes `digest(verifier_record)` and `digest(qc_record)` and stores them with `verifier_ref`/`technical_qc_ref` (lines 226–229), but does not require those paths to exist or compare their bytes. The CLI writes the files immediately before calling the builder, but the public builder is callable independently and unit tests exercise it with only `{"status":"PASS"}` maps. This permits a receipt to claim measured evidence that is not persisted or does not match the referenced file.

Required check: require absolute/local artifact references, read canonical JSON, recompute the same digest, and reject missing/nonmatching files before a `SUCCEEDED` receipt is assembled. Keep refusal/failed receipts explicit and non-authoritative.

### F4 — technical QC's synthetic override is safe only because it is narrow; preserve this boundary (falsified regression hypothesis)

`TechnicalQC.evaluate()` uses `verification.measured_output_streams` unless an explicit `measured_output_streams` override is passed, requires exactly one stream, requires measured timebase/duration, rejects timing contradiction, and always reports production/export eligibility false. Existing adversarial tests cover zero streams, missing timing, and contradiction. No weakening candidate is recommended. The real V2 path did not reach QC, so no runtime PASS is observed.

## Authorization and lifecycle coupling assessment

- Confirmed: `LocalPreviewAdapter` checks authorization digest freshness, revocation/expiry, plan/placement/mapping binding, tool identities, and tool-configuration digest before subprocess execution (`local_preview.py:245–279`).
- Confirmed: `verify_preview()` independently rehashes source/output and tool bytes and independently probes source/output when runners are supplied.
- Confirmed: terminal source intervals are intentionally refused (`STREAM_TAIL_NOT_SUPPORTED`), consistent with V3 evidence.
- Unresolved: because pytest is unavailable and the V2 real attempt failed before output, no end-to-end successful receipt can be independently observed at this SHA. Mark runtime success `NOT_OBSERVED`.

## Candidate approaches (not implemented)

1. Minimal verifier fix: after `_authority_from_plan()`, compare the artifact's four digest fields to resolved plan/placement/mapping/authorization digests; add four mutation tests.
2. Minimal receipt fix: add a strict `load_and_verify_real_preview_receipt()` that loads referenced plan/bundle/decision/verifier/QC artifacts, rehashes them, enforces status/attempt relationships, and is the only success-consumer entry point. If modifying `create()` instead, preserve failed/refused receipt usability without allowing `SUCCEEDED` bypasses.
3. Add a synthetic-only contract fixture that constructs a digest-valid but mismatched artifact and a self-consistent forged success receipt; both must refuse. This is local/synthetic evidence only and does not authorize real media.

## Limitations and evidence status

No production fix or tests were changed. No real media was opened, no provider/model/network/cloud activity occurred, and no external dependency was installed. Runtime and end-to-end success remain `NOT_OBSERVED`; findings F1–F3 are code-contract findings confirmed by direct source inspection, while F4 is a falsified regression hypothesis based on implementation and existing test coverage.

Final verdict: `NEEDS_WORK` for downstream verifier/receipt contract. The V2 render failure is correctly fail-closed, but a future successful render must not be accepted until artifact-to-authorization digest binding and authoritative receipt revalidation are closed.

Base SHA: `a4ca08817dc8c5df07d43166cf6248f746abd681`  
Candidate head before memo commit: `a4ca08817dc8c5df07d43166cf6248f746abd681`
