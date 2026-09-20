# E2E acceptance lane memo

Run: `run-20260921-local-semantic-pilot-design`  
Lane: `e2e-acceptance`  
Base: `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`  
Mode: review-only; no product code changes

## Finding

The existing FVS is already the correct receipt-producing acceptance shell. Its
public coordinator (`src/vip_fvs/coordinator.py`, FVS ref
`48d8889e2bc36f808128250bc67e794ff49b43f3`) persists inventory, retrieval,
refinement, editorial decision, render, verification, QC, a run manifest, and a
receipt. The synthetic implementation explicitly sets `network_allowed=False`,
`model_download_allowed=False`, and `export_eligible=False`; its receipt scope
is `LOCAL_SYNTHETIC_ONLY`. `run_vertical_slice()` currently rejects the real
path with `real embedder/model path is not configured`, so enabling real local
embedding must be an explicit, separately reviewed seam—not a change of the
meaning of `--fake-embedder`.

The persistent-index lineage supplies the minimum real embedding path:
`experiments/persistent_local_index/embedding.py` loads
`gate0.adapters.siglip_local.LocalSiglipEmbeddingAdapter`, verifies
`model.safetensors` before load, requires an absolute model root, uses
`local_files_only=True`, enforces `padding="max_length"`, and rejects
unavailable MPS without CPU fallback. `experiments/persistent_local_index/cli.py`
already exposes the needed model identity, revision, expected weights digest,
device, index, and query inputs. Generation identity is bound in
`experiments/persistent_local_index/model_space.py` to model/revision/weights,
processor/preprocessing identity, text preprocessing contract, embedding shape,
dtype/normalization, and sampling policy.

Fresh read-only inventory for this lane observed the recorded model root and
all six required processor assets. `model.safetensors` hashes to the recorded
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`. The
recorded Python environment exists with torch 2.14.0, transformers, tokenizers,
sentencepiece, safetensors, Pillow, and NumPy; MPS is built and available;
ffmpeg/ffprobe are present. This is inventory evidence, not authorization for
new real-media inference.

## Required developer-facing milestone scenarios

### Scenario S — always executable synthetic verification

This scenario is the mandatory regression and can run without model assets,
network, provider, or real media:

```text
vip-fvs run \
  --source tests/vip_fvs/fixtures/cfr_4s_shape.source.json \
  --query "the synthetic subject enters frame" \
  --index-root <temporary-index-root> \
  --run-dir <temporary-run-dir> \
  --scenario cfr_4s_shape \
  --fake-embedder
```

The exact fixture path/name is resolved against the FVS branch at implementation
time; the acceptance contract is the command shape and the receipt invariants.
The implementation must also retain the existing `vfr_nonuniform` synthetic
scenario as a temporal-measurement case. Acceptance requires:

1. exit success and JSON summary `all_checks_passed=true`;
2. `receipt.json` and `run-manifest.json` survive a fresh-process readback;
3. every stage is present: inventory, retrieval, refinement, editorial, render,
   verification, QC;
4. receipt scope is `LOCAL_SYNTHETIC_ONLY`, `export_eligible=false`, and the
   render is non-production/non-exportable;
5. manifest and receipt state `network_allowed=false` and
   `model_download_allowed=false`, with model/provider execution remaining
   `NOT_OBSERVED`;
6. the retrieval generation/space identity is present, fake identity is visibly
   synthetic, and no real model claim is emitted;
7. receipt verifier/QC evidence is digest-bound to the named source-native
   artifact and manifest; and
8. a second run is deterministic/readable and does not silently widen scope.

The existing FVS acceptance tests and persistent-index synthetic CLI tests are
the reference behavior: `tests/vip_fvs/integration/test_cli_acceptance.py` and
`experiments/persistent_local_index/tests/test_cli_e2e.py` on the historical FVS
and persistent-index refs. S must remain green even when the real model is
absent.

### Scenario R — explicitly authorized developer-local real-model pilot

R is a future opt-in operation, not part of this design task's execution. It
may begin only after a separate owner authorization names (a) the specific
developer-local media directory/file allowlist, (b) the already-present model
root and expected digest, (c) a permitted device, and (d) the run/output root.
Protected/archive media, provider/cloud calls, model download, and production
export remain out of scope even after that authorization.

The first real invocation should be a single explicit local command (or one
library equivalent) with no hidden defaults:

```text
persistent-local-index index \
  --input <authorized-developer-local-media> \
  --index-root <pilot-index-root> \
  --model-root /Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed \
  --weights-sha256 2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8 \
  --model-identity google/siglip-base-patch16-224 \
  --model-revision 7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed \
  --device cpu|mps

persistent-local-index query \
  --index-root <pilot-index-root> \
  --model-root <same-absolute-root> \
  --weights-sha256 <same-digest> \
  --model-identity google/siglip-base-patch16-224 \
  --model-revision 7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed \
  --query <query> --top-k 5 --device cpu|mps
```

The product-facing wrapper should then pass the ranked hits through the proven
FVS coordinator and produce the same file-to-receipt chain as S. R acceptance is
bounded to one or a small, explicitly named local sample set and must produce:

- source identity/revision/content digest and custody-preserved inventory;
- real image and text embedding identity, device, preprocessing contract, and
  asset digests;
- generation/space IDs matching the persisted manifest;
- ranked hits with semantic time-domain labels, followed by measured source-PTS
  refinement before any edit binding;
- an explicit local editorial decision and versioned plan;
- synthetic/non-exportable render, verifier/QC results, and a digest-bound
  receipt whose scope says developer-local pilot rather than archive or Gate;
- latency/throughput and retrieval utility observations, without calling them
  Gate-1 winner-selection evidence.

R must not be silently reachable by `--fake-embedder`, by omission of model
arguments, by a remote model identifier, or by a fallback from MPS to CPU.

## Fail-closed acceptance matrix for R

Each condition must stop before indexing/query or receipt claimability and emit a
machine-readable failure:

| Condition | Required disposition |
| --- | --- |
| relative/nonexistent model root | `MODEL_PATH_MUST_BE_ABSOLUTE` / `MODEL_ROOT_NOT_FOUND` |
| missing weights or digest mismatch | `MODEL_WEIGHTS_NOT_FOUND` / `MODEL_WEIGHTS_DIGEST_MISMATCH` |
| missing processor/config asset | `PROCESSOR_ASSET_MISSING:<name>` |
| remote ID, network, or download attempt | fail closed; no remote resolution; no fallback |
| requested MPS unavailable | `MPS_REQUESTED_BUT_UNAVAILABLE` |
| generation/space field mismatch | `SEMANTIC_SPACE_MISMATCH:<field>` |
| unapproved or protected/archive source | authorization failure before decode/index |
| provider/cloud transport | prohibited; receipt remains non-claimable |
| real invocation without explicit authorization | blocked, with `NOT_OBSERVED` retained |

An offline test should patch/deny transport and assert no request occurs; this
is a safety test, not evidence that current public documentation is runtime
validation. The model loader must retain `local_files_only=True`,
`trust_remote_code=False`, absolute-path validation, and pre-load digest
verification from the historical path.

## Quality boundary

The pilot's useful-retrieval check should use a small labeled developer-local or
synthetic fixture set with fixed queries and expected coarse temporal regions.
Report hit/rank metrics (for example Recall@K/MRR or a similarly predeclared
utility measure), semantic-to-PTS refinement success, latency/RTF, and repeated
run stability. These observations answer “is the local path useful enough to
continue?” They do not choose a Gate-1 winner, establish archive-scale
reliability, or authorize protected-media execution.

## Recommendation to main

Design the milestone as one shared receipt-producing FVS coordinator with two
explicit modes: S is unconditional local/synthetic verification; R is an
authorization-gated developer-local pilot requiring an absolute, digest-bound
model and source allowlist. Reuse the persistent-index real embedding wrapper
and generation identity rather than introducing a generic provider abstraction
or a separate bridge that would duplicate receipt/refinement ownership. Keep
the implementation seam narrow: real image/text embedder factories and a
validated real-run configuration feed the existing `retrieve()` and FVS stages;
all receipts retain explicit evidence classes, time domains, provenance, and
non-exportable status.
