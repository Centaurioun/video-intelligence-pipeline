# Gate-0 SigLIP model acquisition receipt

**Disposition:** `MODEL_ACQUISITION_COMPLETE`

**Scope:** model acquisition and provenance evidence only. This is not Issue #17 activation, runtime installation, host validation, model loading, inference, smoke, or Gate-0 maturity promotion.

## Immutable identity

- Repository: `google/siglip-base-patch16-224`
- Publisher: Google
- Canonical URL: <https://huggingface.co/google/siglip-base-patch16-224>
- Frozen revision: `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- Resolved: 2026-09-13 (Europe/Istanbul)
- Resolution method: official Hugging Face REST model metadata (`sha`) and revision-bound official tree endpoint.
- Revision-bound artifact URL form: `https://huggingface.co/google/siglip-base-patch16-224/resolve/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed/<path>`

The complete remote manifest, object/LFS/Xet identities, allowlist, local digests, and exclusion rationale are in [artifact-manifest.json](artifact-manifest.json). The tree contained 10 files; eight repository files were acquired, one metadata file was excluded, and one duplicate weight format was excluded.

## Acquired allowlist and verification

All transfers used the frozen revision. The run-scoped staging directory is `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` and contains 815,887,399 bytes including the retained external publisher license evidence.

| File | Bytes | Local SHA-256 | Upstream evidence | Result |
|---|---:|---|---|---|
| `model.safetensors` | 812,672,320 | `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` | LFS SHA-256 `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` | `MATCH` |
| `config.json` | 432 | `cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688` | Git blob OID `54bbd19bf5ee8f3dad513be4042dfa5dd9d85f15`; not SHA-256 | size matched; SHA comparison not applicable |
| `preprocessor_config.json` | 368 | `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a` | Git blob OID `3c352ecee4198efe2f6c6ba7446892b86203ed32`; not SHA-256 | size matched; SHA comparison not applicable |
| `tokenizer_config.json` | 711 | `d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb` | Git blob OID `70741c5c1f6d21423ebf51ee77ef2fce868c33f2`; not SHA-256 | size matched; SHA comparison not applicable |
| `special_tokens_map.json` | 409 | `2b6a1ff67a27e0df9ac0c7d93250fc0d87431c7b366b3d5669217104f9088a26` | Git blob OID `6555f2261d409dea394d6b6973129a53b8725803`; not SHA-256 | size matched; SHA comparison not applicable |
| `spiece.model` | 798,330 | `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec` | LFS SHA-256 `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec` | `MATCH` |
| `tokenizer.json` | 2,399,357 | `c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920` | Git blob OID `6d6fd0bd6cc263099dc98e4fa383f90c9baa3521`; not SHA-256 | size matched; SHA comparison not applicable |
| `README.md` | 4,116 | `86c231c4a7bf0ee2435295413ad5c7cf567c9426f00b79711ce8eda884b7a8d3` | Git blob OID `b7218cf52771e4b0137327aeb8a923d3dc48dfdb`; not SHA-256 | size matched; SHA comparison not applicable |
| `BIG_VISION_LICENSE.txt` | 18,673 | `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1` | official Google Research raw license URL; external evidence | retained evidence |

`model.safetensors` is the only large model artifact acquired. No digest mismatch occurred.

## Manifest exclusions

- `.gitattributes` (1,519 bytes): repository attributes only; not needed for offline loading.
- `pytorch_model.bin` (812,762,989 bytes): duplicate/alternative PyTorch weights; deliberately not acquired because `model.safetensors` is the approved format and no explicit need for the duplicate was established.

## License and provenance audit

**`LICENSE_AUDIT_CONDITIONAL`**. The frozen model card declares `apache-2.0`. The official Google Research Big Vision Apache-2.0 license text was retrieved from <https://raw.githubusercontent.com/google-research/big_vision/main/LICENSE> and retained in staging as `BIG_VISION_LICENSE.txt`. The model-card README identifies SigLIP, Google research provenance, WebLI training data, and the Hugging Face model-card disclaimer.

This acquisition does not certify the licenses of Transformers, PyTorch, tokenizers/SentencePiece, Pillow, safetensors, BLAS/OpenMP, or any later runtime dependency. It also does not establish training-data or acceptable-use terms beyond the retained model-card statements. No repository `LICENSE` or `NOTICE` file was present in the frozen tree.

## Remote-code and offline disposition

**`REMOTE_CODE_NOT_REQUIRED` (metadata-only audit).** `config.json` declares `SiglipModel` and contains no `auto_map` or custom-code metadata; no arbitrary repository Python file is present in the complete tree. No code was executed to test this conclusion.

A later, separately authorized runtime must use an explicit local model directory, `local_files_only=True`, `HF_HUB_OFFLINE=1`, a controlled cache path, disabled telemetry/no-egress controls, and the frozen local assets without consulting the revision remotely. Those controls were not run here.

## Remaining prerequisites and non-actions

Unresolved: runtime/package lock and licenses, Python 3.11.9 compatibility, host and sandbox attestation, model load, processor execution, image/text representation dimension at runtime, deterministic repeatability, resource/performance measurements, and any media or corpus policy. The staging location is run-scoped external staging, not an approved durable production cache policy.

No runtime/package was installed; no host/VM/container was provisioned; no model was loaded or executed; no inference or media-free smoke occurred; no protected media was accessed; no provider/cloud inference occurred; no production/runtime behavior was modified; and Issue #17 remained inactive.

## Authority/synchronization note

The planning branch started at `ede27e5134656dce19779520f05f13376e2d8149`. The supplied reconciliation path/blob were not present in this checkout, and the supplied canonical `main` anchor was not an object here; local and origin `main` both resolved to `106926a602665fe2746b970360fe81ce285378cf`. Pre-existing untracked `.agents/` and `video-intelligence-pipeline-prompt.md` were preserved. No canonical `main` mutation was made.
