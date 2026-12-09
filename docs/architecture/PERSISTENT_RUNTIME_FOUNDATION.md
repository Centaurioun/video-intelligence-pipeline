# Persistent Runtime Foundation

## Purpose and authority

This document establishes the project-local discovery and recovery entrypoint for the R195/R196 EmbeddingGemma 2 (EG2) model-free runtime profile. It reuses the existing `ENV_ADMIN` and resource-policy-v5 recovery authority; it is not another environment-management authority, an operational trust root, or a product capability qualification.

Owner R195-C grants prospective maintenance authority to discover and inspect project resources, reconstruct isolated project environments, obtain routine Python dependencies from public package distribution, and restore **previously authorized exact model artifacts** when their immutable identities and commitments remain unchanged. That standing scope does not authorize model loading/inference, real or protected media access, indexing/retrieval, provider/cloud calls, arbitrary model acquisition, system-wide changes, production/Gate actions, or canonical-main integration. A new model, revision, family, package source, or artifact identity requires separate adjudication. Model-file acquisition is separate from execution authority.

The tracked identity source is [`eg2-mps-py313-darwin-arm64.json`](../../config/runtime/eg2-mps-py313-darwin-arm64.json); dependency inputs and the exact hash lock are in `requirements/`. Machine-local resolved paths live only in `~/VIP-Workspace/runtime/registry/resources.json`. This local registry is discovery data, never authority: it cannot select identity, revision, hashes, package source/index, destination root, or network URL. The bootstrap accepts only the EG2 revision and PyPI/Hugging Face source constants fixed in its repository code and tracked profile. Never copy machine-specific paths, private evidence, environments, caches, weights, credentials or media into Git.

## States and verification

Run from any worktree with its own checked-out source:

```sh
python scripts/vip-runtime-bootstrap.py
```

The default operation is read-only. It checks host compatibility against the *registered interpreter*, verifies the tracked lock SHA-256, required package versions, model-free imports, MPS availability and dependency consistency; verifies all twelve expected model file sizes and SHA-256 commitments; recomputes the canonical inventory digest from the P1.3 receipt projection; validates registry model/runtime identity and root-contained paths; and imports `vip_fvs` with the invoking worktree's `src` and `experiments` paths, confirming its origin. These imports do not load model weights or execute inference. It returns `READY_MODEL_FREE` only when both resources pass. Otherwise it reports `BLOCKED` and leaves published resources and registry unchanged. A second clean verification repeats these checks without installation or download.

The model digest values and inventory commitment are grounded in the preserved P1.3 qualification receipt and R195 comparison. Where P1.3 recorded only an observed digest, that remains an observed commitment; the receipt did not prove upstream authenticity. The lock's hashes are acceptable distribution hashes, not evidence of which particular wheel archive was installed. Environment package/version checks and the locked reconstruction establish the recorded runtime state, not wheel-level provenance for the original environment. The preserved byte-exact uv lock also retains uv's generated comment containing the historical provisioning machine's absolute staging path; bootstrap does not resolve that comment, but it remains a portability blemish to revisit only if the Architect approves replacing the exact preserved lock. State labels remain distinct: `ARTIFACT_VERIFIED`, `ENV_READY_MODEL_FREE`, and eventual runtime qualification are not interchangeable.

## Controlled recovery

When a routine prerequisite fails, the active Controller initiates the applicable existing recovery ladder automatically, without asking the Owner for routine approval. First use read-only verification and established resource discovery; recover from verified local resources or the persistent cache; rebuild only a new isolated environment from the exact tracked hash lock; then, only for an absent approved model artifact and when local/cache recovery is insufficient, restore from the fixed Hugging Face repository at the exact pinned revision. The Controller records the attempt and result. A recovery command is explicit:

```sh
python scripts/vip-runtime-bootstrap.py --recover --offline
```

If the exact required resources are not present in verified local/cache sources, and the explicit R195-C grant covers the missing artifact, use the same command without `--offline`. This allows routine package recovery only through the fixed PyPI index and model restoration only from the pinned official Hugging Face revision. The registry cannot change these destinations. If an exact artifact or package remains unavailable, the command returns a specific blocked result; do not substitute another version or broaden the request.

Recovery is serialized using `locks/env_admin.lock`. A present artifact with a wrong size/digest, wrong revision, invalid lock digest, incompatible OS/architecture/Python, or an unapproved source fails closed; a mismatch is never repaired in place. For a missing model file, recovery verifies and copies each matching file from the permitted local model source/cache, then fetches only missing allowlisted files from the fixed pinned upstream if online recovery is permitted. It assembles a separate staging candidate, checks all per-file commitments and the canonical inventory, publishes to a new immutable version path by same-volume rename, and atomically updates only the local registry after verification. Incomplete candidates retain an `INCOMPLETE` record; the previous path remains registered. Runtime recovery likewise creates a new environment at its final versioned path, uses the exact SHA-256 lock, checks packages/imports/backend/source binding, and only then updates the registry. Qualified resources are never mutated or garbage-collected automatically. A lock left after an interrupted process is not cleared automatically; investigate its owner before recovery.

Offline mode uses the persistent uv cache and verified local files only. It succeeds when those resources suffice and gives an explicit `OFFLINE_*_UNAVAILABLE` blocker when they do not. No test or verify path downloads, loads weights, executes inference, reads media, or contacts an AI provider. Source is immutable and worker-specific: a shared interpreter must resolve the repository code from the invoking worktree, not another checkout.

## Evidence and next qualification

See [R195 report and resource manifest](../agent-runs/2026-12-09-r193-runtime-readiness/R195_PERSISTENT_RUNTIME_REPORT.md) for original local provisioning evidence and [R196 receipt](../agent-runs/2026-12-09-r193-runtime-readiness/R196_PERSISTENT_RUNTIME_RECEIPT.md) for adoption verification. The manifest is discovery evidence only. Successful bootstrap does not establish model loading, inference, retrieval-route viability, semantic quality, real-media qualification, or pilot authorization. Actual model preflight remains subject to its applicable scoped operational authorization and the Architect's next directive.
