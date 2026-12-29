# Personal Discovery model setup for Mac assistants

Scope: personal runtime only. This is a prerequisite check, not a full installer. Do not rewrite historical qualification paths or source identity checks.

1. Read the release's own model revision from `src/vip_fvs/eg2_candidate_identity.py` and its required artifact list from `src/vip_fvs/eg2_model_loader.py`. Check permissions and distribution terms before obtaining weights. Never commit weights or credentials. Do not substitute a newer revision.
2. Prefer an already verified local copy. A user-authorized shared folder can supply a copy if redistribution is permitted. Copy the whole model directory, including tokenizer, processor and module subdirectories, to local storage outside the application release. Keep the publisher's absolute paths out of the recipient configuration.
3. For this release the single models entry in the recipient's private workspace config/runtime.json can be written as follows. Preserve the rest of the locally generated settings. Do not copy grants, authority receipts or Python paths between Macs.

```json
{
  "name": "eg2",
  "revision": "f9972ac22e696a105c482202646979e33e4b5a1e",
  "path": "~/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors"
}
```

4. Resolve under the actual account running the personal service. Require an existing directory. Use the following preflight with the release interpreter and its src and experiments on PYTHONPATH. Pass the local workspace as argv[1]. Do not start model inference or claim MCP readiness from this check alone.

```python
import hashlib
import sys
from pathlib import Path
from persistent_local_index.model_space import canonical_json
from vip_fvs._personal_delivery_jobs import load_production_config_and_settings
from vip_fvs.eg2_candidate_identity import _PINNED_MODEL
from vip_fvs.eg2_model_loader import verify_eg2_artifact_inventory

_, config, _ = load_production_config_and_settings(Path(sys.argv[1]).expanduser())
inventory = verify_eg2_artifact_inventory(config.model_root)
digest = hashlib.sha256(canonical_json(inventory).encode()).hexdigest()
if digest != _PINNED_MODEL["model_inventory_sha256"]:
    raise SystemExit("UNVERIFIED_EG2_INVENTORY")
print("Verified model inventory", len(inventory), _PINNED_MODEL["model_revision"])
```

Stop on mismatch. Restore the exact release assets and retry. Never update expected hashes to fit the files found.
