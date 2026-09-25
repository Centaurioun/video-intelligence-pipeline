"""Run the descendant-symlink escape probe against an arbitrary product tree.
argv: <tree_parent_dir> <rep>   where <tree_parent_dir> contains persistent_local_index/
"""
import json, os, shutil, sys
from pathlib import Path
TREE=Path(sys.argv[1]); rep=sys.argv[2]
sys.path.insert(0,str(TREE)); sys.path.insert(0,"/Users/yusuf/Repos/video-intelligence-pipeline/src")
from persistent_local_index import storage
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
SP=SemanticSpace(model_identity="m",frozen_revision="r",weights_sha256="w",processor_digest="p",
 image_preprocessing_digest="i",text_preprocessing_contract="padding=max_length",embedding_dim=768,
 dtype="float32",normalization="l2")
SPEC=build_generation_spec(SP, sampling_interval_seconds=4.5)
BASE=Path(f"/tmp/falsify-l2r6b/run_tree/r{rep}_{TREE.name}"); shutil.rmtree(BASE,ignore_errors=True)
(root:=BASE/"index_root"/"generations").mkdir(parents=True); ext=BASE/"external"; ext.mkdir()
child=root/SPEC.generation_id; child.mkdir()
os.symlink(str(ext/"escaped.lock"), str(child/"writer.lock"))
os.symlink(str(ext/"escaped.sqlite"), str(child/"index.sqlite"))
try:
    storage.open_or_create_generation(BASE/"index_root", SPEC); res="OK"
except BaseException as e: res=f"{type(e).__name__}: {e}"
print(json.dumps({"tree":str(TREE),"rep":rep,"result":res,
 "external_created":sorted(p.name for p in ext.iterdir()),
 "escaped_lock_created":os.path.lexists(str(ext/"escaped.lock")),
 "escaped_sqlite_created":os.path.lexists(str(ext/"escaped.sqlite"))},sort_keys=True))
