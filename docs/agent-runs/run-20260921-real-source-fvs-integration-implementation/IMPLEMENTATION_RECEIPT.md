# Real-Source FVS Integration Implementation Receipt

- run_id: `run-20260921-real-source-fvs-integration-implementation`
- execution_ref: `integration/real-source-fvs-integration-v1`
- final_local_head_at_receipt: `14cb1586`
- scope: approved Gate-0/Gate-3 real-source FVS integration implementation only
- source/media activity: `SYNTHETIC_GENERATED_INJECTED_ONLY`
- provider/model/network/cloud activity: `NONE`
- dependency installation: `NONE`
- real archive execution: `NOT_OBSERVED`
- export/production eligibility: `FALSE`

## Delivered boundaries

1. Measured local source probe with explicit argv-only ffprobe, source identity
   hashing before/after publication, selected-stream/timebase checks, and
   observed frame/packet PTS evidence.
2. Closed, canonical, immutable ReviewBundle records with dependency digests
   and concurrent no-clobber publication.
3. Local real-source preparation that fails closed on authorization, retrieval,
   source mutation, missing PTS, and fabricated MATCHED evidence.
4. Human editorial decisions with exact bundle/refinement/source/evidence pins,
   same-lineage supersession, and immutable concurrent publication.
5. REAL plan construction with direct source-PTS mapping, one typed V1/order-0
   placement, exact readback digests/cross-links, and `export_eligible=False`.
6. Authorization-gated LocalPreviewAdapter using integer source PTS/rational
   timebase, pinned local tool identities/configuration, argv-only ffprobe/
   ffmpeg, source before/after hashes, output validation, and atomic output.
7. Distinct closed `vip_fvs.real_receipt.v1` plus isolated `prepare-real` and
   `resume-real` CLI paths. Synthetic Gate-3 receipt/render/verifier/QC paths
   remain unreachable from real mode.

## Verification matrix

All commands used the approved Python runtime:

```text
PY=/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python
PYTHONPATH=src:experiments:. $PY -m pytest tests/vip_fvs -q
188 passed

PYTHONPATH=src:experiments:. $PY -m pytest tests/gate0 -q
179 passed

PYTHONPATH=src:experiments:. $PY -m pytest experiments/persistent_local_index/tests -q
179 passed, 10 skipped (optional torch-dependent paths)

PYTHONPATH=src:experiments:. $PY -m pytest tests/gate3 tests/vip_fvs -q
188 passed

git diff --check
passed
```

Focused implementation/certification results: Task 3 probe/service `24
passed`; Task 4 decision/resume `42 passed`; Task 5 plan/bundle/persistence
`37 passed` plus concurrent sealing probes; Task 6 focused authority suite `6
passed`; Task 7 focused receipt/isolation suite `11 passed` after the final
schema-envelope and sealed-digest fix. No real media, provider, model, network, or cloud
execution occurred.

The repository workspace verifier was also run with `--require-pushed`. Its
four failures were recorded rather than hidden: this execution checkout is
intentionally the non-main integration branch; the pre-existing reference-pack
and prototype-environment integrity checks are outside this milestone; and the
verifier's legacy authorized-path allowlist does not yet include the newly
authorized `src/vip_fvs/real_receipt.py`. The verifier's secret scan itself
passed, and no credential or secret was introduced.

## Non-claims and deferred state

This receipt does not claim successful execution on a real archive, provider
quality, model quality, rendered-output mapping, production export authority,
or Gate-3 receipt claimability. Those remain `NOT_OBSERVED`/unauthorized at
this milestone. Tool stdout/stderr caps and richer measured version metadata
remain non-blocking follow-ups recorded by certification.
