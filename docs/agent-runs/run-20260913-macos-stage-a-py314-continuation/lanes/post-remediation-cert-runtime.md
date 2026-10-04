# Post-remediation Stage-A certification — runtime/evidence lane

- Lane: `post-remediation-cert-runtime`
- Effective child model: `gpt-5.6-luna`, reasoning `medium` (assigned repository policy)
- Candidate reviewed: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`
- Worktree HEAD at review: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`
- Verdict: `PASS`

## Lineage and frozen candidate

`8bbb1288` is the substantive post-certification remediation commit. Its
sole changed production path is `src/gate0/feasibility/macos_stage_a.py`,
which adds resource snapshots and captures deterministic processor and
preprocessing digests. `ddc60fd` is its parent. `62ef071` is a descendant
with only documentation changes in the continuation ledger, audit, and
feasibility receipt. `git diff --name-only 8bbb1288 62ef071` returned only
those three documentation paths; no substantive production commit exists
after the candidate in this accepted closeout lineage.

## Runtime and dependency evidence

Fresh exact-candidate preflight observed:

| identity | observed |
|---|---|
| requested Python | `/opt/homebrew/bin/python3` |
| resolved executable | `/opt/homebrew/Cellar/python@3.14/3.14.7/Frameworks/Python.framework/Versions/3.14/bin/python3.14` |
| Python | CPython 3.14.7 |
| architecture/platform | arm64 / `macosx-26.0-arm64` |
| executable SHA-256 | `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634` |
| venv | `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv` |
| lock SHA-256 | `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc` |
| torch / transformers / protobuf | 2.14.0 / 5.17.0 / 7.36.1 |
| device | CPU; no MPS device selected |

`python -m pip check` returned `No broken requirements found.` The lock is a
41-distribution hash-pinned binary closure. The authoritative protobuf wheel
is `protobuf-7.36.1-cp310-abi3-macosx_10_9_universal2.whl` with SHA-256
`3cf2ee25d006cee57294a1196ea43b37feb78e0dcd1e8af5c1aeddb777655aca`.

## Model, native tools, and receipts

The frozen local SigLIP revision and model root were observed unchanged;
`model.safetensors` matched SHA-256
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
All eight acquired model files were hashed and matched the frozen evidence.
FFmpeg and ffprobe were both version 9.0.1, arm64 Mach-O, and matched
respectively `9f5ddd4f8b36eb07b0c5d60ab6ea1e618bedd70bc45feab82b4dc23be1596ad1`
and `0ecd5e1affb1466b129b4f65bee261e9ab625c4d4a2e7c3e9089f63d44808605`.

The post-remediation receipts
`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/evidence/post-remediation-repeat-1.json`
and `post-remediation-repeat-2.json` bind the same runtime, lock, model,
tool, synthetic input, processor, preprocessing, vector, and PTS identities.
Both report image/text dimension 768, finite/non-zero vectors, image digest
`ebc1b4bcd02b11a163de4d27febfd5f3d031eea39cbb6f9f40ccac694e1dd6ae`, text
digest `d7f2f70b6c6b4121c70eb2fe1e5b9cf9a13eacaeec92549f18e648114a10717e`,
processor digest `d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb`,
and preprocessing digest
`d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`.
The receipt comparator returned `(True, None)`. Resource evidence includes
wall time, Python and child `ru_maxrss`, `hw.memsize`, vm_stat, and
vm.swapusage; simultaneous combined peak is correctly `NOT_OBSERVED`.

PTS evidence is stream 0, time base `1/1000`, PTS `[0, 200, 400, 600]`.

## Fresh commands and results

1. `PYTHONPATH=src /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/unit tests/gate0/integration` — **188 passed**, exit 0.
2. `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q tests/gate0` — **202 passed**, exit 0 (preserved baseline environment).
3. `.../scripts/verify-gate0.py --config --digests --schemas --artifact-count 13` — `artifact_count=13`, `schemas=PASS`, exit 0.
4. `.../scripts/verify-gate0.py --repeatability --repeat-comparison-closure --synthetic-only --secrets --redaction --prohibited-artifacts --no-provider` — every requested check `PASS`, exit 0.
5. `git diff --check` — clean, exit 0.
6. High-confidence tracked-secret scan — no findings.
7. Preservation refs — unchanged: Linux `e29af835563bee9a1ca759a2fbeb7d4f1d62f508`, native pivot `755f5b2776921d02332fce55b2c1562dce982969`; frozen planning/acquisition anchor `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`.

No protected/archive media, provider/cloud inference, model download or
mutation, MPS/CUDA execution, or production remediation occurred.

## Final lane verdict

`PASS` — exact post-remediation candidate is runtime/evidence-certifiable;
no substantive blocker was found in this lane.
