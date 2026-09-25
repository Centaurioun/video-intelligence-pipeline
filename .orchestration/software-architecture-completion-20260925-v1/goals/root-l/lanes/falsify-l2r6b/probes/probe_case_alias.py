"""Case-only / NFC-NFD id aliasing on a case-insensitive, normalization-insensitive
volume, for a pre-existing EMPTY generation directory with no manifest/DB yet."""
import json, os, shutil, sys
from pathlib import Path
REPO=Path("/Users/yusuf/Repos/video-intelligence-pipeline")
sys.path.insert(0,str(REPO/"src")); sys.path.insert(0,str(REPO/"experiments"))
from persistent_local_index import storage
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from dataclasses import replace
rep=sys.argv[1]
SP=SemanticSpace(model_identity="m",frozen_revision="r",weights_sha256="w",processor_digest="p",
 image_preprocessing_digest="i",text_preprocessing_contract="padding=max_length",embedding_dim=768,
 dtype="float32",normalization="l2")
SPEC=build_generation_spec(SP, sampling_interval_seconds=4.5)
BASE=Path(f"/tmp/falsify-l2r6b/run_casealias/r{rep}"); shutil.rmtree(BASE,ignore_errors=True)
def snap(root):
    out={}
    for d,_s,fs in os.walk(root):
        for n in fs: out[str(Path(d).relative_to(root)/n)]=str((Path(d)/n).stat().st_size)
    return out
for label, upper, lower in (("case", "ABCDir", "abcdir"), ("nfc_nfd", "caf\u00e9dir", "cafe\u0301dir")):
    root=BASE/label/"index_root"/"generations"; root.mkdir(parents=True)
    (root/upper).mkdir()                      # pre-existing empty dir, NO manifest, NO db
    before=snap(BASE/label)
    try:
        paths=storage.open_or_create_generation(BASE/label/"index_root", replace(SPEC, generation_id=lower)); res="OK"
    except BaseException as e: res=f"{type(e).__name__}: {e}"
    same = os.path.samefile(str(root/upper), str(root/lower)) if (root/lower).exists() else None
    manifest = root/lower/"manifest.json"
    print(json.dumps({"probe":f"case_alias_empty_{label}","rep":rep,"result":res,
      "upper_and_lower_same_inode":same,
      "manifest_generation_id": (json.loads(manifest.read_text())["generation_id"] if manifest.is_file() else None),
      "dir_entries":sorted(os.listdir(root)),
      "outside_new_files":[k for k in snap(BASE/label) if k not in before and not k.startswith("index_root")]},sort_keys=True))
