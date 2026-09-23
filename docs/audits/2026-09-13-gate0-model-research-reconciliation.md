# Gate-0 Model Research Reconciliation

**Date:** 2026-09-13
**Role:** independent reconciliation of the public-web/model-license research package
**Canonical anchor before reconciliation:** `main@106926a602665fe2746b970360fe81ce285378cf`
**Planning evidence:** `planning/superpowers-orchestration-v2@ede27e5134656dce19779520f05f13376e2d8149`

## Verified research evidence

The planning branch is durably pushed at `ede27e5134656dce19779520f05f13376e2d8149`.

Research record:

`docs/research/gate0/2026-09-13-model-host-research.md`

Blob:

`5d4fc9847ff1f8ce26ac52551277ba5bc11927d2`

Research verdict:

`PREFERRED_CANDIDATE_SIGLIP_BASE_PENDING_ACQUISITION_AUDIT`

The record selects Google `google/siglip-base-patch16-224` as the preferred candidate, with an immutable Hugging Face revision to be selected and frozen during the separately authorized acquisition step. It keeps Linux x86_64 CPU as the preferred first-smoke host class and preserves CPU performance, resource use, dependency closure, sandbox behavior, and retrieval quality as unobserved.

## Independent corroboration

Primary public sources independently corroborate the important selection facts: the official Hugging Face repository identifies the model as Apache-2.0, exposes a Transformers loading path, reports a 1.63 GB repository snapshot, and includes an 813 MB `model.safetensors`; the current safetensors page exposes SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`. The official processor configuration records 224x224 resize plus rescale/normalize behavior. Official Transformers documentation supports pre-downloaded offline loading using `HF_HUB_OFFLINE=1` and `local_files_only=True`, but those controls do not replace the project's literal sandbox/network-deny evidence.

These facts support selection for a later acquisition audit; they do not establish that the model is locally present, executable, licensed as a complete acquired artifact bundle, or protocol-feasible on an eligible host.

## Reconciled state

Gate-0 remains `M3_SYNTHETIC_READY` and Issue #17 remains inactive.

The host prerequisite remains blocked pending an eligible Linux environment satisfying the frozen literal `/usr/bin/bwrap` and `/usr/bin/python3.11` boundary.

The model-selection uncertainty is narrowed from an unnamed model prerequisite to a named preferred acquisition target:

`google/siglip-base-patch16-224`

The exact immutable revision, complete file manifest, acquired-file SHA-256 digests, processor/tokenizer/config artifacts, license/notice boundaries, and runtime dependency closure are not yet certified. They must be established during acquisition before any installation or smoke.

## Immediate next action

The smallest dependency-safe next authorization is **model acquisition only** for the named SigLIP repository, with acquisition-time provenance/license auditing.

That authorization may permit network transfer only for the explicitly pinned official model-repository artifacts required to create the immutable local evidence bundle. It must not imply or permit runtime/package installation, host/VM/container provisioning, inference, media-free smoke, protected-media access, provider/cloud inference, or Issue #17 activation.

After successful acquisition audit, separately decide runtime/package installation and host provisioning order using the now-measured artifact/runtime requirements. Media-free sandbox/model smoke remains a later independent authorization.

## State impact

- Gate-0 maturity: unchanged (`M3_SYNTHETIC_READY`).
- Issue #17: inactive.
- Orchestration disposition: unchanged (`KEEP_2_CONTROLLERS`).
- Preferred model candidate: `google/siglip-base-patch16-224`, pending acquisition audit.
- Immediate next action: model acquisition only.
- `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`: no architecture update required.

Marker:

`POST_GATE0_MODEL_RESEARCH_RECONCILIATION_CONFIRMS_SIGLIP_ACQUISITION_ONLY_NEXT_ACTION`
