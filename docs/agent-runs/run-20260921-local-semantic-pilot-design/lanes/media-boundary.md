# Media-boundary lane memo

**Run/lane:** `run-20260921-local-semantic-pilot-design/media-boundary`  
**Mode:** `REVIEW_ONLY`  
**Base:** `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`  
**Effective executor:** `gpt-5.6-luna / medium`

## Verdict

The first real local semantic pilot should accept exactly one explicitly named
developer-local source revision at a time, after a current processing policy
decision has been issued for that logical revision. Discovery/inventory is a
separate, weaker authorization and must never be treated as permission to
decode, sample, embed, persist thumbnails/vectors, or query derived artifacts.
The existing `SourceBinding` is the right provenance carrier, but the real
path needs an explicit processing authorization and a pre-inference immutable
source revalidation. A directory or glob input, archive root, automatic
recursion, provider fallback, or model-download repair is out of scope.

## Evidence inspected

- `docs/architecture/CANONICAL_CONTRACTS.md:127-143` distinguishes discovery
  authorization (local read-only discovery/hash/probe only) from the exact
  processing policy decision and requires an effective `ALLOW` at dispatch.
- `src/gate0/policy.py` provides `PolicyDecision`, `PolicyUseContext`, and
  `require_allow`; processing must use `operation="PROCESS"`,
  `purpose="PROCESS"`, a matching revision, artifact type, model boundary,
  retention class, and egress-manifest digest.
- `src/gate0/inventory.py` hashes the named locator and emits a
  `RevisionRef`/`InventoryPayload`; it does not grant processing permission.
- `src/vip_fvs/source_adapter.py` creates `SourceBinding` from inventory and
  currently carries only `policy_decision_ref` (the discovery decision). Its
  docstring correctly says source bytes are read-only and never rewritten.
- FVS `retrieve` in the historical FVS ref
  `48d8889e2bc36f808128250bc67e794ff49b43f3` trusts the binding's digest and
  currently has no real-embedder mode. This is an important future seam: real
  retrieval must not silently bypass policy merely because `SourceBinding`
  exists.
- Historical real embedding implementation is isolated at
  `experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`,
  `experiments/persistent_local_index/embedding.py`; it consumes image files
  during index construction, so the processing authorization must cover
  derived image/vector artifacts as well as source reads.

## Current local observations (read-only)

The recorded model root exists:

`/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

It contains `model.safetensors`, config, processor/tokenizer assets, and the
license/readme files. The current `model.safetensors` SHA-256 is
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, matching
the frozen historical record. The observed directory size is approximately
778M. No model was loaded or changed.

The recorded runtime root exists at
`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`.
Its Python is 3.14.7 with torch 2.14.0, transformers 5.17.0, tokenizers 0.23.2,
sentencepiece 0.2.2, safetensors 0.8.0, Pillow 12.3.0, and numpy 2.5.3;
MPS is built and available. `ffmpeg` and `ffprobe` are present on PATH. These
were inventory observations only; no media was opened and no inference run.

## Proposed developer-local input contract

The developer CLI/API should accept a single explicit `--source PATH` plus an
explicit run directory and index root. It must reject directories, globs,
symlinks (unless a future policy explicitly binds the resolved target), path
lists, and implicit parent-directory traversal. The caller supplies a logical
`revision_id` (or the API requires one when the policy scope is not singleton),
an occurrence/custody context, and two policy records:

1. a discovery `ALLOW` used only by inventory/hash/probe; and
2. a processing `ALLOW` whose scope is the same logical revision and whose
   allowed artifact types explicitly include the pilot's derived outputs
   (sampled image/thumbnail, vector/index generation, run manifest/receipt).

The processing decision must identify the local model boundary (for example,
the frozen SigLIP identity), retention class, expiry, and egress-manifest
digest. `provider_model_boundary` must be a local-only value; any provider,
remote endpoint, or unspecified boundary is denied. A policy with only
`source_manifest`/`discovery_authorization` artifacts is insufficient.

Before any decode or embedding, the adapter should:

1. resolve the supplied path without following an unbound symlink;
2. verify it is the exact bound locator and still a regular file;
3. hash it and compare the digest to the inventory's `content_digest` and
   `SourceBinding.source_sha256`;
4. revalidate an unexpired, non-revoked processing `ALLOW` with
   `require_allow`; and
5. record the source revision, occurrence, content digest, policy ID/digest,
   model-space ID, and attempt ID in the index generation/run manifest.

Any mismatch fails closed before opening a decoder or calling the embedding
adapter. The source remains untouched. A changed file requires a new
inventory/policy decision; it must not be silently treated as a new revision.

## Boundary state machine

```text
UNBOUND PATH
  -> DISCOVERY ALLOW + named locator
  -> inventory/hash/probe -> BOUND REVISION (discovery artifacts only)
  -> PROCESS ALLOW for exact revision + local model boundary
  -> immutable revalidation -> EMBEDDING/INDEXING
  -> derived generation and receipt (policy-bound, local, rebuildable)
```

The transition from `BOUND REVISION` to `EMBEDDING/INDEXING` is the future
real-media authorization boundary. Synthetic fixtures may bypass physical
media access through an explicitly synthetic source contract, but they must
use visibly synthetic policy/model-space identities and remain
`export_eligible=false`.

## Minimum implementation seam

Do not place model loading or policy logic in the FVS coordinator. Extend the
source-bound retrieval seam (or its narrow real-mode adapter) so it receives a
validated processing context, then let `persistent_local_index` own the real
image/text embedding and generation identity. The adapter should return a
failure such as `PROCESSING_POLICY_REQUIRED`, `SOURCE_DIGEST_CHANGED`,
`SOURCE_NOT_REGULAR_FILE`, or `PROCESSING_POLICY_MISMATCH` rather than
falling back to fake embeddings or provider execution.

The first developer-facing commands can remain one command with explicit
modes, for example:

```text
vip-fvs pilot-inventory --source /absolute/file --discovery-policy ...
vip-fvs pilot-index --source-binding ... --processing-policy ... --model-root ...
vip-fvs pilot-query --index-root ... --query ...
```

`pilot-index` must require a previously materialized binding/policy pair and a
local model contract. It must not accept a model repository ID, invoke a
resolver, or create policy records from ambient environment variables.

## Future real-media authorization boundary

Owner authorization is required immediately before `pilot-index` is run on
any real developer-local file, even if that file is not a protected archive,
because indexing creates derived pixels/thumbnails/vectors and crosses the
discovery-to-processing boundary. The authorization should name the exact
path/occurrence, logical revision, purpose, retention, model boundary, and
whether derived thumbnails may persist. It should explicitly say whether
real-media quality/performance measurements are allowed. A design or synthetic
test does not imply that authorization.

Protected/archive media, any directory-scale enumeration, any source outside
the exact named path, provider/cloud inference, model download, and production
export require separate later authorization. The historical one-file smoke
record in `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md`
is evidence of an older explicit authorization only; it does not authorize a
new run.

## Acceptance checks for the future pilot

- discovery-only binding cannot call index/embed or read derived caches;
- missing/expired/revoked/mismatched processing policy fails before decoder
  access;
- source digest/locator mutation fails before decoder access;
- exact local model/processor/weights contract is required and no download or
  provider fallback occurs;
- index generation records policy, source revision/digest, model-space and
  attempt identity;
- synthetic path remains executable without real-media authorization;
- a real pilot receipt states the exact authorized source and remains
  export-ineligible.

## Handoff

Status: `COMPLETE`  
Changed path: `docs/agent-runs/run-20260921-local-semantic-pilot-design/lanes/media-boundary.md`  
Verdict: `BOUNDARY_READY_FOR_SYNTHESIS`  
Blockers: none for design; real-media indexing remains authorization-gated.  
No network, download, install, model load, media access, or product-code write
was performed in this lane.
