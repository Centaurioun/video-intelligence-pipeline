import json, os, sys
from pathlib import Path
pkg = os.environ["FALSIFY_PKG"]
sys.path.insert(0, pkg)
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index.storage import open_or_create_generation

def make_spec(**ov):
    base = dict(model_identity="m", frozen_revision="r", weights_sha256="w",
                processor_digest="proc", image_preprocessing_digest="i",
                text_preprocessing_contract="padding=max_length", embedding_dim=768,
                dtype="float32", normalization="l2")
    base.update(ov)
    return build_generation_spec(SemanticSpace(**base))

index_root = Path(sys.argv[1])
spec_a = make_spec()
spec_b = make_spec(processor_digest="other-space")
open_or_create_generation(index_root, spec_a)
b_dir = index_root / "generations" / spec_b.generation_id
try:
    open_or_create_generation(index_root, spec_b)
    out = "OPENED"
except Exception as exc:
    out = f"{type(exc).__name__}:{exc}"
entries = sorted(str(p.relative_to(index_root)) for p in b_dir.rglob("*")) if b_dir.exists() else []
print("RESULT=" + json.dumps({"outcome": out, "rejected_id_dir_exists": b_dir.exists(), "entries": entries}))
