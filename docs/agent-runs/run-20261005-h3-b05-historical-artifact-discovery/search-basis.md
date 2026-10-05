# H3-B05 Historical SigLIP Artifact Targeted Discovery

Date: 2026-10-05 (Europe/Istanbul)

## Scope

Read-only local inventory for `google/siglip-base-patch16-224` at revision
`7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`. No weights were opened, mapped,
loaded, or hashed. No model runtime or provider was invoked. No download was
performed.

## Repository evidence used to form candidate paths

- `docs/audits/2026-09-13-gate0-model-acquisition-reconciliation.md` records
  the frozen identity/revision and links the historical acquisition receipt
  and manifest.
- Historical Git blobs for that receipt and manifest were read by their exact
  recorded blob IDs (`61723f17a96227a886fe6b5bfe42f1be0c9bf279` and
  `f801383f406fae7aa6a9b4916ad16df4bc245f8c`). The receipt names the exact
  run-scoped staging path; the manifest identifies the retained file set.
- `docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A2-model-identity.md`
  independently repeats the exact local path, model identity, revision, and
  six processor/config asset names.
- `docs/agent-runs/run-20260921-real-source-fvs-acceptance/lanes/source-tooling.md`
  records that same root as a previously observed local model cache path.
- The Hugging Face default cache convention was used only to construct one
  exact revision snapshot candidate under `/Users/yusuf/.cache/huggingface/hub`.

## Bounded search

Repository searches were confined to `/Users/yusuf/Repos/video-intelligence-pipeline/docs`,
`/Users/yusuf/Repos/video-intelligence-pipeline/.orchestration`,
`/Users/yusuf/Repos/video-intelligence-pipeline/tests`,
`/Users/yusuf/Repos/video-intelligence-pipeline/scripts`, and
`/Users/yusuf/Repos/video-intelligence-pipeline/reference-pack` for this
identity, revision, and cache/path terms. The optional
`/Users/yusuf/Repos/video-intelligence-pipeline/configs` search path did not
exist. Historical Git blobs were read only by the exact blob IDs cited above.
Local filesystem inspection was confined to the two exact candidate paths in
`bounded-paths.json`; the candidate directories were not recursively searched.
The `HF_HOME`, `HF_HUB_CACHE`, `HUGGINGFACE_HUB_CACHE`, and
`TRANSFORMERS_CACHE` environment variables were checked by name only; none was
set. No full-home recursive scan was run.

The candidate set and per-candidate result are recorded in
`bounded-paths.json` and `discovery.json`.

## Interpretation boundary

The presence of a local path is inventory evidence only. It does not approve
the model, admit the artifact, establish licensed production use, or release
protected resources. The local license evidence file's observed size differs
from the recovered acquisition manifest, so this discovery does not assert
that the complete historical acquisition bundle is byte-for-byte reconciled.
