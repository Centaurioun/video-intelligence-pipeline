#!/usr/bin/env python3
"""Corroborating probe for the index_inputs PRE-LOCK join-site defect.

Root-cause attribution for the orphan generation directory recorded by the
(still genuine) strict XFAIL pin

  tests/vip_fvs/adversarial/test_k_resume_determinism.py::
      test_refused_different_space_run_leaves_no_generation_directory

whose reason text at HEAD claims:

  "open_or_create_generation creates the generation directory tree
   (storage.py:166-167) before _reject_sibling_generation_with_other_space
   raises (storage.py:180), so a refused different-space run leaves an
   orphan generations/<other_id>/{thumbs,staging} tree under the index root."

At HEAD `_reject_sibling_generation_with_other_space` runs BEFORE
`_create_generation_tree` (storage.py:244-249), so that cited mechanism is no
longer the creator.  This probe measures what the orphan directory ACTUALLY
contains at HEAD, which identifies the real creator.

Run:  PYTHONPATH=src:experiments .venv/bin/python -m pytest -q -s this_file
  or: PYTHONPATH=src:experiments:tests .venv/bin/python probe_orphan_attribution.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO = Path("/Users/yusuf/Repos/video-intelligence-pipeline")
sys.path.insert(0, str(REPO / "experiments"))
sys.path.insert(0, str(REPO / "tests"))
sys.path.insert(0, str(REPO / "src"))

import importlib.util  # noqa: E402

from persistent_local_index.tests.conftest import make_semantic_space  # noqa: E402
from vip_fvs.retrieval_adapter import fake_image_embedder  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "k_resume_determinism_probe",
    REPO / "tests/vip_fvs/adversarial/test_k_resume_determinism.py",
)
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)


def main() -> int:
    out = {"runs": []}
    for run_index in (1, 2):
        root = Path(f"/tmp/falsify-l2-confinement/orphan-{run_index}")
        if root.exists():
            shutil.rmtree(root)
        root.mkdir(parents=True)
        index_root = root / "index"

        a = T._binding(root, "a.mp4", "rev-a", colour="red", tag="a")
        first = T.run_multi_source(T._request((a,), index_root, "run-1/attempt-1"))
        assert first.complete is True, first

        other_space = make_semantic_space(
            model_identity="other/local-model", frozen_revision="other-revision"
        )
        other = T.run_multi_source(
            T._request(
                (a,),
                index_root,
                "run-2/attempt-1",
                runtime=T._runtime(fake_image_embedder, other_space),
            )
        )

        orphan = index_root / "generations" / other.generation_id
        contents = sorted(
            str(p.relative_to(orphan)) for p in orphan.rglob("*")
        ) if orphan.exists() else None
        index_root_entries = sorted(p.name for p in index_root.iterdir())
        generations_entries = sorted(
            p.name for p in (index_root / "generations").iterdir()
        )

        out["runs"].append({
            "run": run_index,
            "refusal_error": getattr(other, "detail", None) or getattr(other, "error", None) or str(other),
            "refused_generation_id": other.generation_id,
            "orphan_exists": orphan.exists(),
            "orphan_contents": contents,
            "index_root_entries": index_root_entries,
            "generations_entries": generations_entries,
            "has_thumbs_or_staging": bool(
                contents and any(c in ("thumbs", "staging") for c in contents)
            ),
            "has_writer_lock_only": contents == ["writer.lock"],
        })

    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
