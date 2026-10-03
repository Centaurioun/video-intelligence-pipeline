# Post-remediation Stage-A authority/safety certification

## Verdict

`PASS`

## Frozen review binding

- Candidate reviewed: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`
- Lane: `cert-authority`
- Review model: `gpt-5.6-luna`, reasoning effort `medium`
- Worktree: `/tmp/vip-cert-closure-authority`
- HEAD preflight: `8bbb1288ce2670bb2ad757f5e3e7d9b96b295428`
- Review is read-only with respect to production paths.

The candidate contains the substantive post-remediation change in
`src/gate0/feasibility/macos_stage_a.py` (resource, VM/swap, memory-size,
processor, and preprocessing evidence capture). `git diff` from the prior
candidate `ddc60fd146a6a7230f408d5d79ba209dcd21076f` to this candidate names
only that production file. The later closeout commit
`62ef071584dc65d08b6b54fe12a249689acae77d` changes only documentation paths:
the continuation ledger, verification audit, and feasibility receipt. There
are no `src/` or `tests/` commits in the candidate-to-closeout interval.

## Authority and preservation checks

Commands executed at the frozen candidate:

```text
git rev-parse HEAD
git diff --stat ddc60fd146a6a7230f408d5d79ba209dcd21076f 8bbb1288ce2670bb2ad757f5e3e7d9b96b295428
git diff --name-status 8bbb1288ce2670bb2ad757f5e3e7d9b96b295428 62ef071584dc65d08b6b54fe12a249689acae77d
git log --format='%H %s' --no-merges 8bbb1288ce2670bb2ad757f5e3e7d9b96b295428..62ef071584dc65d08b6b54fe12a249689acae77d -- src tests
git rev-parse refs/heads/archive/linux-bwrap-pre-macos-pivot-20260913 refs/heads/archive/macos-native-pivot-base-20260913
```

Observed:

- HEAD exactly matched the required candidate.
- Candidate remediation diff was limited to the named feasibility harness.
- Candidate-to-closeout diff was documentation-only.
- No production commit followed the candidate in the accepted closeout lineage.
- Preservation refs remained exactly `e29af835563bee9a1ca759a2fbeb7d4f1d62f508`
  and `755f5b2776921d02332fce55b2c1562dce982969`.
- Historical blocked predecessor `implementation/macos-stage-a-20260913`
  remained at `5cf695b47ba03f96984ac955950d57c012b9cef6`.

## Frozen asset/runtime safety evidence inspected

- SigLIP identity remained `google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`.
- External local `model.safetensors` SHA-256 matched
  `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
- The run-scoped synthetic evidence is under
  `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/synthetic`;
  no protected/archive path is used by the harness.
- Candidate harness requires an absolute model path, containment of media
  under the explicit synthetic root, and `runtime_identity.device == "cpu"`.
- The local adapter explicitly rejects non-CPU devices, sets offline
  Transformers/HF operation, and loads only the supplied local model bundle.
- Static source review found no provider/cloud inference path in the Stage-A
  harness or adapter. Provider-related strings found in tests are synthetic
  deny-egress sentinels, not network calls.
- No Stage-B, held-out/scored run, protected media, model download/update,
  MPS/CUDA execution, or preservation-ref mutation was performed or authorized.

The host reports `cuda_available=False` and `mps_available=True`; this is a
host capability observation, not execution. The reviewed harness and adapter
bind execution to CPU and reject `mps`, so no MPS execution is claimed.

## Evidence conclusion

The exact post-remediation candidate is within the approved local/synthetic
Stage-A scope, preserves the frozen model and preservation refs, does not
widen authority to Stage B, protected media, providers/cloud, or accelerator
execution, and has no later production change before documentation closeout.
No authority or safety blocker was found.
