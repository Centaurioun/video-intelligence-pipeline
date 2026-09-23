# Gate-0 Model Acquisition Reconciliation

**Date:** 2026-09-13
**Role:** independent reconciliation of the bounded SigLIP acquisition and remote-durability recovery
**Canonical anchor before reconciliation:** `main@8681a922d944e2db11c6f4353a420ca31f493ace`
**Planning evidence:** `planning/superpowers-orchestration-v2@fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`

## Verified acquisition state

The planning branch is durably pushed at `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`.

Acquisition receipt:

`docs/model-acquisition/gate0/siglip-base-patch16-224/acquisition-receipt.md`

Receipt blob:

`61723f17a96227a886fe6b5bfe42f1be0c9bf279`

Artifact manifest:

`docs/model-acquisition/gate0/siglip-base-patch16-224/artifact-manifest.json`

Manifest blob:

`f801383f406fae7aa6a9b4916ad16df4bc245f8c`

The frozen model revision is:

`google/siglip-base-patch16-224@7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

The durable receipt records `MODEL_ACQUISITION_COMPLETE` and binds the acquired `model.safetensors` SHA-256:

`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

The manifest records the complete ten-file remote tree, eight acquired repository files, exclusion of `.gitattributes`, and deliberate exclusion of the duplicate `pytorch_model.bin` checkpoint.

## Evidence interpretation

The acquisition establishes immutable model identity, local byte-level artifact provenance, processor/tokenizer/config assets, and acquisition-time license evidence only.

License disposition remains:

`LICENSE_AUDIT_CONDITIONAL`

Remote-code metadata disposition remains:

`REMOTE_CODE_NOT_REQUIRED`

These are acquisition findings, not runtime execution findings.

The acquisition does **not** establish:

- runtime/package dependency closure;
- Python 3.11.9 compatibility of the full stack;
- an eligible Linux execution host;
- sandbox/network-deny behavior;
- model loading or processor execution;
- representation dimension observed at runtime;
- deterministic media-free smoke;
- resource/performance behavior;
- protected-media compatibility;
- Gate-0 retrieval quality.

## Synchronization correction

The acquisition controller observed a stale local `main`. Independent GitHub verification confirms canonical `main@8681a922d944e2db11c6f4353a420ca31f493ace`; the stale local branch did not alter project authority. The acquisition planning branch is now remotely durable, so the prior durability blocker is closed.

## Dependency-safe next step

Do not install the runtime on the current macOS planning host as evidence for the frozen Gate-0 execution boundary.

The next bounded step is **planning only** for the intended Linux execution environment and runtime installation sequence, using the now-acquired immutable SigLIP artifact envelope. The plan must decide the smallest host class/environment that can satisfy the literal `/usr/bin/bwrap` + `/usr/bin/python3.11` 3.11.9 boundary, FFmpeg/ffprobe resolution, no-egress sandbox, and the selected SigLIP runtime stack before any installation or provisioning occurs.

Runtime installation and host/VM/container provisioning remain separately unauthorized until that plan is reconciled.

## State impact

- Gate-0 maturity remains `M3_SYNTHETIC_READY`.
- Issue #17 remains inactive.
- Orchestration disposition remains `KEEP_2_CONTROLLERS`.
- Model acquisition durability: confirmed.
- Preferred model is now an acquired immutable artifact bundle, not merely a research candidate.
- Current technical blockers: eligible Linux host + runtime/package dependency closure + later smoke.
- Protected-corpus/query/labeler inputs remain deferred.

Marker:

`POST_GATE0_SIGLIP_ACQUISITION_RECONCILIATION_CONFIRMS_DURABLE_MODEL_BUNDLE_AND_HOST_RUNTIME_PLANNING_NEXT`
