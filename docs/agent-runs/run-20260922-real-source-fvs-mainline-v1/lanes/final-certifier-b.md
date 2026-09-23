# Final certifier B — executable authority, temporal, receipt, and immutability

- run: `run-20260922-real-source-fvs-mainline-v1`
- lane: `final-certifier-b`
- checkout: `/tmp/goal-real-fvs-cert-b`
- branch: `agent/run-20260922-real-source-fvs-mainline-v1/cert-b`
- base reviewed: `d7710c505bbd731407bdec3013a12f9a36a73a56`
- effective executor: Codex `gpt-5.6-luna` / `medium`
- mode: `REVIEW_ONLY`

## Verdict

`BLOCKED`. The focused adversarial/integration/unit FVS suites pass, but the
public verifier and sealed receipt boundaries still accept malformed or
unrevalidated success evidence. These are load-bearing fail-closed defects,
not test-environment exclusions, so this candidate is not independently
certifiable.

## Executed evidence

Using the repository's existing bundled runtime (no installation, network, or
media execution):

```text
PYTHONPATH=.:src:experiments \
  /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python \
  -m pytest -q tests/vip_fvs/adversarial tests/vip_fvs/integration tests/vip_fvs/unit
254 passed in 1.65s
```

The narrower authority/temporal/probe/receipt selection also passed: `62
passed in 0.18s`. This confirms existing regressions but does not cover the
negative cases below.

## Blocking findings

### B-1 — verifier default permits malformed sealed digests (P1)

`src/vip_fvs/real_preview_verifier.py:184` defaults
`strict_artifact_digests=False`. With `plan_artifacts` and `authorization`
present, lines 211–220 compare a producer digest only when
`strict_artifact_digests` is true *or* the producer value already looks like a
SHA-256. Thus `None`, `""`, or a short value bypasses the authority comparison
and can proceed to `PASS`. The production CLI's strict flag does not repair a
public verifier API that is itself an authority seam. Make the comparison
unconditional whenever sealed authority is supplied (or reject malformed
values before comparison), and add direct default-API regressions.

### B-2 — successful receipts accept relative/unverified output refs (P1)

`src/vip_fvs/real_preview_receipt.py:57–82` only revalidates the output file
when `Path(preview["output_ref"]).is_absolute()` is true (line 66). A
`SUCCEEDED` record with the ordinary relative `output_ref: "preview.mp4"`,
absolute verifier/QC refs, and no `preview.mp4` is accepted. Reproduction on
this candidate, using the checked-in `valid_record()` fixture and temporary
verifier/QC files, printed:

```text
ACCEPTED SUCCEEDED
```

The durable receipt loader must reject relative success output refs or resolve
them against a sealed authorized output root and verify existence, size, and
digest. Add missing-relative, mutated-relative, and outside-root regressions.

### B-3 — receipt containment is not bound to owner-authorized output root (P1)

For absolute refs, `_success_artifact_boundary` chooses `verifier.parent` as
the root (lines 61–78) and checks only common-directory containment. The
receipt does not retain or reload the authorization's output-root identity.
An attacker can therefore construct a self-consistent receipt in an
attacker-selected directory, outside the authorized root, with valid output,
verifier, and QC digests. Either bind the authorized output-root digest/path in
the receipt and validate it, or explicitly narrow the contract and prevent
the receipt from being used as an owner-authorized artifact boundary.

### B-4 — malformed mapped timebases are coerced instead of refused (P1)

`real_source_probe._timebase` accepts arbitrary mapping values through
`int(value["num"])`/`int(value["den"])`. Floats such as `1.5` become `1`, and
booleans become `1`, allowing malformed probe evidence to acquire measured
timebase authority. Require non-boolean integers (or a strictly validated
integer-string representation) before conversion and add adversarial mapping
cases.

### B-5 — unscoped `pts_ticks` can become selected-stream authority (P1)

`real_source_service._observed_pts` and
`real_preview_verifier._evidence_facts` ingest top-level `pts_ticks` without a
stream identity, while frame/packet rows are stream-filtered. A contradictory
probe/evidence payload can therefore provide ticks from another stream and
still bind a source interval for the selected stream. Reject unscoped
`pts_ticks` when multiple streams exist, or require a matching stream identity
and filter it before using the ticks. Add a wrong-stream negative control.

## Non-blocking observations

- The measured source probe uses explicit argv, `shell=False`, before/after
  source hashing, and publication-time rehash; the existing source mutation
  tests pass.
- Temporal tests pass for semantic-vs-source PTS separation, measured
  timebase, selected-stream forwarding, and non-integer interval refusal.
- No real/archive media, provider/network request, model download, production
  export, or source mutation was performed in this lane.

## Required disposition

`NEEDS_WORK`: fix B-1/B-2 at minimum before another certification wave; B-3–B-5
must be either fixed or explicitly narrowed with executable negative controls.
No product files were modified in this lane.
