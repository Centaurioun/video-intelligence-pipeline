# Lane E — Independent local V1 model-asset measurement (Lead lane)

- **Base:** `main@078fd6f4b25cc1f684b16e249700e241b79cbe1c`; harness checked out read-only at `/tmp/vip-base-eaa90f3b` (`eaa90f3b…`); CLI file references below verified identical at base and main.
- **Scope:** hash the model bundle that is **already present** on this host and re-derive the V1 semantic-space identity with repository helpers. **No model load, no import of `torch`/`transformers`, no download, no network, no inference, no protected media.** Only `hashlib` reads.
- **Why this lane exists:** PR #193 §5 states it "re-hashed the local bundle" and matches the 2026-10-11 published identities. Under the review objective, hashes are historical/reported until independently verifiable; this lane makes them independently verifiable **for the local asset only**.

## 1. Bundle and command

Bundle: `~/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed/`
(exact-directory-name rule; there is **no revision sidecar file** in the bundle.)

```bash
cd /tmp/vip-base-eaa90f3b
PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python - <<'PY'
import hashlib, json, pathlib
from persistent_local_index import model_profile as mp, model_space as ms
root = pathlib.Path.home() / ".codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed"
report = {}
for p in sorted(root.iterdir()):
    h = hashlib.sha256()
    n = 0
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk); n += len(chunk)
    report[p.name] = {"sha256": h.hexdigest(), "bytes": n}
print(json.dumps({
  "files": report,
  "total_bytes": sum(v["bytes"] for v in report.values()),
  "digest_processor_assets": ms.digest_processor_assets(str(root)),
  "digest_image_preprocessing_assets": ms.digest_image_preprocessing_assets(str(root)),
}, indent=2))
PY
```

## 2. Measured identities (`MEASURED (local asset)`)

| File | Bytes | SHA-256 | Matches 2026-10-11 published value |
| --- | --- | --- | --- |
| `model.safetensors` | 812672320 | `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` | yes (snapshot `:152`) |
| `config.json` | 432 | `cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688` | reported (unmerged `artifact-identity.json`) |
| `preprocessor_config.json` | 368 | `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a` | yes (`:152`, `owner-review-packet.md:32`) |
| `special_tokens_map.json` | 409 | `2b6a1ff67a27e0df9ac0c7d93250fc0d87431c7b366b3d5669217104f9088a26` | reported (unmerged) |
| `spiece.model` | 798330 | `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec` | reported (unmerged) |
| `tokenizer.json` | 2399357 | `c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920` | reported (unmerged) |
| `tokenizer_config.json` | 711 | `d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb` | reported (unmerged) |
| `README.md` | 4116 | `86c231c4a7bf0ee2435295413ad5c7cf567c9426f00b79711ce8eda884b7a8d3` | n/a (not a claimed identity) |
| `BIG_VISION_LICENSE.txt` | 11356 | `43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1` | n/a (not a claimed identity) |

- Total measured bytes: **815887399**.
- `digest_processor_assets` = `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980` — **MATCH**.
- `digest_image_preprocessing_assets` = `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a` — **MATCH**.
- `semantic_space_id` re-derived from measured digests with `model_identity="google/siglip-base-patch16-224"`, `frozen_revision=7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, `embedding_dim=768`, `output_dtype="float32"`, `normalization="l2"`, `text_preprocessing_contract="padding=max_length"` = `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a` — **MATCH** (row width 3072 = 768 × 4).

## 3. Classification and limits

- Evidence class: **`MEASURED`** for *file bytes present on this host at review time*.
- Explicitly **not** established:
  - upstream chain-of-custody: that these bytes came from the named upstream revision through an authorized acquisition (no download/network was used, so provenance above "present on this host" is `NOT_OBSERVED`);
  - license/redistribution status beyond the `BIG_VISION_LICENSE.txt` file's presence;
  - that the 2026-10-11 pilot run actually used these bytes (the receipt is historical and records identities, not a byte-level read-back);
  - tokenizer-emitted IDs, embedding-table compatibility, or semantic correctness;
  - completion-runtime applicability — **`03_V1_BASELINE_SNAPSHOT.md:154` remains `BLOCKED` and is not discharged here**;
  - any V2 claim.
- Envelope check: reading/hashing a local file is not model acquisition, model load, inference, protected-media access, provider egress, or Gate promotion. No file outside the workspace and this bundle was read; nothing was written to the bundle.
- Consequence for the review: PR #193 §5's *local-asset identity* claims are independently reproducible and CONFIRMED; its five per-file digests not traceable to a base-tree document remain `REPORTED` in provenance terms (see Lane B finding 4) even though they now measure correctly.
