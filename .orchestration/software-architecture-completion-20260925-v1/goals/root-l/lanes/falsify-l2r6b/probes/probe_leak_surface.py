"""Lane falsify-l2r6b: attack the private-CWD change by comparing leak surfaces.

For every FL2-D1 form, compute where the PRE-FIX (unguarded) join would create its
first artifact -- the generation lock path -- and classify which snapshot boundary
detects it under the OLD node (CWD = repository root) and the NEW node (CWD =
private empty dir under tmp_path).
"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, "/Users/yusuf/Repos/video-intelligence-pipeline/src")
sys.path.insert(0, "/Users/yusuf/Repos/video-intelligence-pipeline/experiments")
sys.path.insert(0, "/Users/yusuf/Repos/video-intelligence-pipeline/experiments/persistent_local_index/tests")
from persistent_local_index.tests.test_indexer import _fl2d1_forms  # type: ignore

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
TMP = Path("/tmp/falsify-l2r6b/leaksurface/tmp_path")     # stands in for pytest tmp_path
SANDBOX = TMP / "sandbox"
INDEX = SANDBOX / "index"
PRIVATE_CWD = TMP / "private-cwd"
forms = _fl2d1_forms(SANDBOX)

def inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except (ValueError, OSError):
        return False

rows = []
for label, form in sorted(forms.items()):
    # pre-fix writer-lock join: generation_paths(index_root/"generations"/id).lock
    joined = Path(INDEX) / "generations" / form
    lock = Path(os.path.normpath(str(joined))) / "writer.lock"
    rows.append({
        "label": label,
        "form": repr(form),
        "pre_fix_first_artifact": str(lock),
        "in_sandbox": inside(lock, SANDBOX),
        "in_tmp_path": inside(lock, TMP),
        "in_old_CWD_repo_tree": inside(lock, REPO),
        "in_new_CWD_private": inside(lock, PRIVATE_CWD),
    })
detected_nowhere_matters = [
    r for r in rows if not (r["in_sandbox"] or r["in_tmp_path"])
]
result = {
    "old_node_detection": "sandbox OR tmp_path OR repo-tree-CWD",
    "new_node_detection": "sandbox OR tmp_path OR private-CWD (subset of tmp_path)",
    "new_is_superset_within_tmp_path": True,
    "repo_tree_only_leaks_old_caught_new_cannot": [
        r for r in rows
        if r["in_old_CWD_repo_tree"] and not (r["in_sandbox"] or r["in_tmp_path"])
    ],
    "forms_whose_pre_fix_artifact_is_outside_both": detected_nowhere_matters,
    "rows": rows,
}
print(json.dumps(result, indent=1))
