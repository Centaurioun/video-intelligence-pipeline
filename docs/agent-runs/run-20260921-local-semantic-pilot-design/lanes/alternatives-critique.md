# Alternatives critique — local semantic pilot design

Run/lane: `run-20260921-local-semantic-pilot-design/alternatives-critique`

Base: `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`

Scope: review-only comparison of the three packet-required architectures. No
product files were changed.

## Evidence used

The persistent-index implementation at
`experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`
contains a complete real-embedding lineage:

* `experiments/persistent_local_index/embedding.py` loads a local SigLIP
  session, verifies `model.safetensors` before model load, requires an
  absolute model path, rejects unavailable MPS rather than silently falling
  back, and exposes batched image plus text embedding. Text embedding pins
  `padding="max_length"`.
* `experiments/persistent_local_index/cli.py` supplies the minimal `index` /
  `query` command surface and keeps `--fake-embedder` as test/development-only
  plumbing. The real path is local-model-root plus expected weights digest plus
  explicit device.
* `experiments/persistent_local_index/model_space.py` makes processor assets,
  image-preprocessing digest, text-preprocessing contract, model identity,
  revision, weights digest, dimension, dtype, and normalization part of the
  semantic-space/generation identity. A generation change is therefore
  incompatible rather than silently mixed.
* `src/gate0/adapters/siglip_local.py` is the immutable upstream adapter
  lineage. Its `load_cpu()` uses `local_files_only=True`, `trust_remote_code=False`,
  and sets offline environment flags; it verifies the weights digest before
  invoking Transformers. Its unit tests are in
  `tests/gate0/unit/test_siglip_local.py`.

The current FVS integration at
`integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`
retains the persistent index's indexer/search/model-space modules but omits
the historical `embedding.py` and `cli.py` dependency closure. Its
`src/vip_fvs/retrieval_adapter.py` already defines the intended seam: callers
provide `image_embedder`, `text_embedder`, and a `SemanticSpace`; the adapter
builds the generation spec, calls `index_inputs()`, then calls read-only
`query_generation()`. `src/vip_fvs/coordinator.py` currently selects the
synthetic path and records model execution as `NOT_OBSERVED`. This is an
integration seam to fill, not evidence that FVS should own model loading.

The preserved spike record
`docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`
records the frozen local model `google/siglip-base-patch16-224`, revision
`7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, and weights digest
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`. It also
records that the max-length text-padding correction was load-bearing, MPS was
semantically equivalent to CPU in that experiment, and the final diagnostic
was 5 STRONG / 2 USEFUL / 0 MISS on seven fixed queries. Those observations
are prior evidence only, not a new pilot authorization or a basis for model
selection.

## Comparison

### A — restore the proven historical SigLIP path into the current FVS/index

**Shape.** Restore or minimally extract the historical `embedding.py` and
`cli.py` dependency closure into the persistent-index package, preserving the
Gate-0 adapter lineage. Add a narrow FVS construction layer that creates the
real image/text closures and the fully populated `SemanticSpace`; keep
`retrieval_adapter.py` as the orchestration bridge. The persistent index
continues to own model-space identity, generation compatibility, source-native
sample metadata, vectors, and exact search. FVS continues to own source
authorization/inventory, measured refinement, editorial authority, render/QC,
and receipts.

**Reuse.** Highest. The real image/text methods, digest-first loading, device
discipline, max-length padding, tests, and CLI shape already exist in the
historical branch. Existing FVS fake mode and injectable-callable tests remain
usable without a model.

**Risk.** Bounded and visible: the current branch has a deferred missing-module
collection issue, and the historical adapter is CPU-only while the persistent
wrapper adds an explicit MPS move. That should be treated as an adapter
contract decision and covered by tests; it does not justify a new provider
framework. A model load must remain outside the FVS coordinator and must fail
closed on missing/mismatched assets.

**Provenance.** Strongest. One `SemanticSpace` and one generation manifest
bind the model/revision/weights/processor/preprocessing identity to every
vector. The FVS retrieval result already returns `generation_id`, `space_id`,
and invocation reference. Source digest, measured PTS/timebase, and later
refinement remain in their existing owners.

**Offline enforceability.** Strong. Absolute local model root, digest check
before load, `local_files_only=True`, `trust_remote_code=False`, and explicit
offline flags provide defense in depth. The pilot should additionally reject
non-local model identifiers and absent processor assets before constructing a
session. No provider fallback is needed.

**Size/flexibility.** Smallest implementation that produces real retrieval.
The future Gate-1 comparison boundary remains open because the semantic-space
record can later describe another representation, while this pilot does not
pretend to implement a generic provider registry.

### B — build a generic embedding-provider abstraction first

**Shape.** Introduce provider protocols/registries, capability negotiation,
configuration schemas, lifecycle rules, and likely provider-specific adapters
before the pilot has a second representation. SigLIP would be one provider
implementation, and FVS or the index would dispatch through the abstraction.

**Reuse.** Medium to low for this milestone. The existing typed seam already
accepts two callables and a semantic-space value; a registry would duplicate
that boundary and move stable index concerns behind new indirection.

**Risk.** Highest design and testing surface. Provider capability, device,
batching, preprocessing, failure, and provenance semantics become abstractions
that can be wrong before there is comparative evidence. A generic API also
creates pressure to make cloud/provider fallbacks look equivalent to a local
model, contrary to the pilot's offline and authorization boundary.

**Provenance.** Potentially broad but not automatically stronger. Unless every
provider implementation supplies the same complete model-space identity,
abstraction-level provenance can obscure provider-specific preprocessing or
weight identity. It risks making a future Gate-1 abstraction decision by
accident.

**Offline enforceability.** Possible, but the registry is an extra policy
surface and therefore another place to accidentally permit remote resolution.
The current explicit local-file contract is easier to audit.

**Size/flexibility.** Largest now. It may help only after a second real local
representation or provider is explicitly authorized and its evidence requires
comparison. Until then it is speculative architecture and violates YAGNI.

**Verdict.** Defer. Keep the narrow callable/semantic-space seam and record a
reconsideration trigger: a second authorized representation with materially
different loading or input/output capabilities.

### C — separate real-embedding CLI and bridge only the persisted index into FVS

**Shape.** Keep real model execution in an independent CLI/process. It writes a
persistent generation; FVS receives the generation path/manifest and queries
it, without constructing the real image/text embedding path itself.

**Reuse.** Medium. The historical CLI can be restored with little change, but
the FVS retrieval adapter would need a distinct persisted-generation ingress
and query-only contract. The current `retrieve()` path intentionally performs
indexing and query together, so C either duplicates orchestration or adds a
second mode immediately.

**Risk.** Medium to high. Process separation can isolate model failures, but
it introduces lifecycle/version skew between the CLI and FVS, stale-generation
selection, and a larger authorization/provenance handoff. Querying a generation
is safe only if the manifest is revalidated against the requested source and
semantic-space identity; otherwise a valid old index can be attached to the
wrong run.

**Provenance.** Good only with a strict manifest handoff. The generation
manifest already carries space identity and source rows, but the FVS must bind
the consumed generation to the current inventory/source authorization and
invocation. A bridge is not inherently more attributable than A; it creates
another boundary to secure.

**Offline enforceability.** Strong in the embedding process, assuming the same
local-only loader contract. However, the CLI's separate environment can hide
runtime identity and makes end-to-end no-network evidence harder to collect.

**Size/flexibility.** Larger than A for the first milestone. It is justified if
model loading must be operationally isolated, if indexing is long-running, or
if a stable persisted-index interchange contract is required by multiple
clients. None is established by the current FVS evidence.

**Verdict.** Do not select as the primary pilot architecture. Retain a
query-only persisted-generation boundary as a future extraction option; it is
compatible with A if the CLI later becomes a process wrapper around the same
`persistent_local_index` contracts.

## Recommendation

Select **A, narrowed to “restore the historical real embedding seam inside
`persistent_local_index`, then inject it through the existing FVS
`retrieval_adapter`.”** This is not a wholesale transplant and does not put
model loading in `vip_fvs.coordinator`. Restore only the complete dependency
closure needed for real local `index` / `query`, then add explicit FVS wiring
for the local model contract. Keep fake/synthetic mode unchanged and clearly
identified.

The first implementation can therefore make meaningful progress without a
model or real media: module restoration, stubbed embedding seam tests,
generation identity tests, offline fail-closed tests, and synthetic FVS
acceptance all remain executable. Real inference must stop with a clear
`MODEL_ASSETS_NOT_OBSERVED`/authorization boundary if the recorded local
assets are absent; no substitute model, download, or provider fallback is
permitted. The local model inventory lane must independently decide the current
asset state before any real pilot run.

The developer-facing surface should converge on one local command family
(`persistent_local_index.cli index` and `query`, or a thin FVS command that
calls the same functions), with explicit absolute `--model-root`, expected
weights SHA-256, model identity/revision, device, index root, and authorized
input. A future FVS mode may consume those typed callables directly; it should
not infer identity from a directory name or ambient cache.

## Reconsideration triggers

Reconsider B only when a second authorized embedding representation requires a
materially different lifecycle/capability contract. Reconsider C when indexing
must run independently of FVS, multiple clients need a stable generation
interchange, or model execution isolation becomes a demonstrated operational
requirement. Neither trigger is present in the current evidence packet.

## Review verdict

`READY_FOR_SYNTHESIS`: A is the YAGNI choice with the strongest reuse,
provenance, and offline auditability. B is premature abstraction. C is a
reasonable future process boundary but adds a second handoff before the current
single-process seam is exercised.

