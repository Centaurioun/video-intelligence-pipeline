import json, os, shutil, sys
from pathlib import Path
REPO=Path("/Users/yusuf/Repos/video-intelligence-pipeline")
sys.path.insert(0,str(REPO/"src")); sys.path.insert(0,str(REPO/"experiments"))
from persistent_local_index import indexer, storage
from persistent_local_index.model_space import SemanticSpace, build_generation_spec, GenerationSpec
rep=sys.argv[1]
BASE=Path(f"/tmp/falsify-l2r6b/run_extra/r{rep}"); shutil.rmtree(BASE,ignore_errors=True); BASE.mkdir(parents=True)
SP=SemanticSpace(model_identity="m",frozen_revision="r",weights_sha256="w",processor_digest="p",
 image_preprocessing_digest="i",text_preprocessing_contract="padding=max_length",embedding_dim=768,
 dtype="float32",normalization="l2")
SPEC=build_generation_spec(SP, sampling_interval_seconds=4.5)
# x1: generations symlink pointing INSIDE the root must still be refused (rule 1 is target-agnostic)
r=BASE/"x1"; (r/"index_root"/"realgens").mkdir(parents=True); (r/"input").mkdir(); (r/"cwd").mkdir()
os.symlink(str(r/"index_root"/"realgens"), str(r/"index_root"/"generations"))
try:
    indexer.index_inputs(r/"input", r/"index_root", SPEC, lambda p:None); res="OK"
except BaseException as e: res=f"{type(e).__name__}: {e}"
print(json.dumps({"probe":"x1_generations_symlink_inside_root","rep":rep,"result":res,
 "artifacts_in_target":sorted(p.name for p in (r/"index_root"/"realgens").iterdir()),
 "verdict":"HOLDS" if "MANAGED_GENERATIONS_DIR_IS_SYMLINK" in res else "DEFECT"},sort_keys=True))
# x2: NUL / non-str ids refused at the EARLIEST boundary (GenerationSpec construction)
for bad in ["a\x00b", 7, None, b"abc"]:
    try:
        GenerationSpec(schema_version=1,generation_id=bad,space=SP,space_id="s",
          sampling_policy_id="p",sampling_policy_version=1,sampling_interval_seconds=1.0,
          selected_stream_policy="first-video-stream"); res="CONSTRUCTED"
    except BaseException as e: res=f"{type(e).__name__}: {e}"
    print(json.dumps({"probe":f"x2_earliest_boundary:{type(bad).__name__}:{bad!r}"[:70],"rep":rep,
      "result":res,"verdict":"HOLDS" if res.startswith("ValueError") else "DEFECT"},sort_keys=True))
# x3: open_or_create_generation with a duck-typed ESCAPING id (storage-layer guard alone)
r3=BASE/"x3"; (r3/"index_root").mkdir(parents=True); (r3/"cwd").mkdir(); (r3/"external").mkdir()
import types
for form in ("../escape","a/b","C:x"):
    try:
        storage.open_or_create_generation(r3/"index_root", types.SimpleNamespace(generation_id=form)); res="OK"
    except BaseException as e: res=f"{type(e).__name__}: {e}"
    print(json.dumps({"probe":f"x3_storage_guard_duck:{form!r}","rep":rep,"result":res,
      "index_root_children":sorted(os.listdir(r3/"index_root")),
      "verdict":"HOLDS" if res.startswith("ValueError") and os.listdir(r3/"index_root")==[] else "DEFECT"},sort_keys=True))
