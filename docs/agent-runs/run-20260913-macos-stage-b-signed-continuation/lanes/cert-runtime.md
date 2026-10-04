# Certifier C — Runtime / Science / Evidence

## Mandatory preflight tuple

| Field | Value |
|---|---|
| run_id | `run-20260913-macos-stage-b-signed-continuation` |
| lane_id | `cert-runtime` |
| model | `gpt-5.6-luna` |
| reasoning | `medium` |
| worktree | `/private/tmp/vip-stageb-cert-runtime` |
| branch | `agent/run-20260913-macos-stage-b-signed-continuation/cert-runtime` |
| base/head at dispatch | `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3` |
| write mode | review-only; this memo only |

## Evidence reviewed

Reviewed the frozen Stage-B terminal report and ledger, the persisted signed
worker receipt at `/private/tmp/vip-stage-b-signed-build5/output/worker-receipt.json`,
the nested Stage-A receipt, the Stage-A Py3.14 receipt, and the Stage-B worker,
contract, and verifier implementation. No production code was modified.

The signed worker receipt contains measured runtime/science evidence:

- CPython `3.14.7`, Darwin `arm64`; interpreter SHA-256
  `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`.
- Dependency lock digest
  `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`.
- SigLIP `google/siglip-base-patch16-224`, revision
  `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256
  `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
- CPU runtime identity is explicitly `device=cpu`; image and text vectors are
  dimension `768`, finite, and non-zero. The measured vector digests are image
  `eab5e4ecbeffd3417836b279c3cf37d3dbf720805101008cc49360ec4acf8bfc` and text
  `5a3471474c5afa180b01ecc9af74ff2c33a8e8019ad1ced0fb07c87d109ba8d8`.
- FFmpeg and ffprobe are native `arm64`, version `9.0.1`, with digests
  `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1` and
  `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`.
- Source-native temporal evidence is present: stream `0`, time base `1/1000`,
  PTS `[0, 200, 400, 600]`. No nominal-FPS frame identity is present in the
  receipt.
- Immutable before/after identities are byte-for-byte equal for Python,
  FFmpeg/ffprobe, synthetic media, and model files.
- Child inheritance is measured as `boundary=APP_SANDBOX`,
  `evidence=WORKER_CHILD`; the signed run exited `0`.

The Stage-A source receipt independently records `pip check` passing and the
same frozen Python/model/tool identities. Existing Stage-A certification records
fresh clean-process repeatability, but that is not a substitute for a
same-signed Stage-B app repeat.

## Deterministic checks run in this lane

```text
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_worker.py tests/gate0/integration/test_macos_stage_b_sandbox.py -q
10 passed in 0.25s
```

The Stage-B terminal report additionally records SwiftPM `8 passed`, the full
Python Gate-0 suite `231 passed`, Python compile, shell syntax, and
`git diff --check` as passing. This review did not treat those historical report
claims as evidence of missing runtime fields.

The persisted worker receipt is intentionally a worker subreceipt, not the
schema-complete Stage-B receipt. Running the fail-closed verifier against it:

```text
PYTHONPATH=src python3 scripts/verify-stage-b-sandbox.py \
  /private/tmp/vip-stage-b-signed-build5/output/worker-receipt.json
```

returns:

```text
BLOCKED:MISSING_REQUIRED_FIELDS:backend_id,bundle,certified_stage_a_candidate_sha,entitlements,ffmpeg,lifecycle,model,network,prohibited_actions,repeatability,runtime_identity,signing
```

## Runtime/science verdict

`NEEDS_WORK`

The measured first signed run is strong enough to PASS the runtime/science
subclaims listed above, including CPU SigLIP, frozen model/tool identity,
FFmpeg PTS/time-base, and child inheritance. It cannot certify Stage-B overall:

1. The preserved controller/worker does not materialize the required five
   network probe records in a schema-complete Stage-B receipt. Consequently the
   runtime evidence for remote TCP, loopback TCP, DNS/UDP, proxy-shaped, and
   provider-shaped denial remains `NOT_OBSERVED` at the required receipt level.
2. No explicit lifecycle/no-orphan record is emitted into the Stage-B receipt.
3. The identical signed app was not run twice with fresh output directories, so
   same-signed-app repeatability is `NOT_OBSERVED`.
4. The fail-closed Stage-B verifier therefore cannot pass; the observed worker
   receipt lacks the required top-level signing, bundle, model/runtime, network,
   lifecycle, repeatability, and policy closure fields.

These are evidence/receipt closure gaps, not a basis for changing the runtime,
loosening entitlements, or claiming a negative scientific result. Under the
strict pass criteria, the overall terminal disposition remains
`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`.

## Scope and safety

No protected or archive media, scored/held-out Gate-0, Issue #17, Gate
promotion, provider/cloud inference, MPS/CUDA, model download/mutation,
private-key export, or production-code edit occurred in this lane.

## Handoff

Status: `NEEDS_WORK`  
Lane: `cert-runtime`  
Base reviewed: `b9d92f6c66f7c38b84bfb4f07c72582d0aa844d3`  
Changed path: this memo only  
Verdict: runtime/science evidence passes its measured subclaims; mandatory
receipt/network/lifecycle/repeatability closure is missing.  
Blockers: schema-complete Stage-B receipt, five OS-boundary network outcomes,
explicit lifecycle/no-orphan evidence, and identical signed-app repeat.
