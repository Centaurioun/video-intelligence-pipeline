from __future__ import annotations

import importlib.util
from pathlib import Path
from dataclasses import replace

from vip_fvs.pilot_index import (
    load_model_free_index_runtime, retrieve_pilot_index, verify_index_preconstruction,
)


def test_r231_signed_model_free_pilot_index_lifecycle(tmp_path):
    helper_path = Path(__file__).resolve().parents[1] / "unit" / "test_pilot_index.py"
    spec = importlib.util.spec_from_file_location("r231_pilot_index_fixture", helper_path)
    helper = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(helper)

    profile, build_authority, retrieval_authority, build, authenticated = helper._setup(tmp_path)
    query = "synthetic query"
    preconstruction = verify_index_preconstruction(build_authority, authenticated, query)
    point_profile = replace(profile, profile_id="r231-integration-point")
    runtime = load_model_free_index_runtime(build_authority, authenticated, preconstruction,
                                            query, (point_profile, profile))
    result = retrieve_pilot_index(authenticated, runtime, query, retrieval_authority)

    assert result.qualifying is False
    assert result.evidence_class == "MEASURED"
    assert result.evidence_scope == "MODEL_FREE_SYNTHETIC_FIXTURE"
    assert result.hits
    assert (result.hits[0].start_pts, result.hits[0].end_pts_exclusive,
            result.hits[0].timebase_num, result.hits[0].timebase_den) == (0, 2, 1, 30)
    assert build.admission_receipt["schema_id"] == "vip07.pilot-video-admission-receipt.v1"
