from __future__ import annotations

import importlib.util
import hashlib
import json
import os
from pathlib import Path
from dataclasses import replace
import sys
import pytest

from vip_fvs.pilot_authority import _RUN_BUDGETS, _RUN_BUDGETS_LOCK
from vip_fvs.pilot_index import (
    load_model_free_index_runtime, retrieve_pilot_index, verify_index_preconstruction,
)
from vip_fvs.pilot_execution import PilotAttemptError, PilotAttemptRunner
from gate0.canonical_json import canonical_bytes


@pytest.fixture(autouse=True)
def _isolated_pilot_run_registry():
    with _RUN_BUDGETS_LOCK:
        _RUN_BUDGETS.clear()
    yield
    with _RUN_BUDGETS_LOCK:
        _RUN_BUDGETS.clear()


def test_r231_signed_model_free_pilot_index_lifecycle(tmp_path):
    helper_path = Path(__file__).resolve().parents[1] / "unit" / "test_pilot_index.py"
    spec = importlib.util.spec_from_file_location("r231_pilot_index_fixture", helper_path)
    helper = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(helper)

    profile, build_authority, retrieval_authority, build, authenticated, *_ = helper._setup(tmp_path)
    query = "synthetic query"
    preconstruction = verify_index_preconstruction(
        build_authority, authenticated, query, authority_revalidator=lambda authority: authority)
    point_profile = replace(profile, profile_id="r231-integration-point")
    runtime = load_model_free_index_runtime(build_authority, authenticated, preconstruction,
                                            query, (point_profile, profile),
                                            authority_revalidator=lambda authority: authority)
    result = retrieve_pilot_index(authenticated, runtime, query, retrieval_authority,
                                  authority_revalidator=lambda authority: authority)

    assert result.qualifying is False
    assert result.evidence_class == "MEASURED"
    assert result.evidence_scope == "MODEL_FREE_SYNTHETIC_FIXTURE"
    assert result.hits
    assert (result.hits[0].start_pts, result.hits[0].end_pts_exclusive,
            result.hits[0].timebase_num, result.hits[0].timebase_den) == (0, 2, 1, 30)
    assert build.admission_receipt["schema_id"] == "vip07.pilot-video-admission-receipt.v1"


def _child_lifecycle_script(*, sleep_after_seal: bool = False) -> str:
    sleep_code = "import time; time.sleep(30)" if sleep_after_seal else ""
    return f"""
import json, sys
from pathlib import Path
from dataclasses import replace
from test_pilot_index import _setup
from vip_fvs.pilot_index import verify_index_preconstruction, load_model_free_index_runtime, retrieve_pilot_index
profile, build_authority, retrieval_authority, build, authenticated, *_ = _setup(Path(sys.argv[1]))
print('INDEX_SEALED', flush=True)
query = 'synthetic query'
same = lambda authority: authority
token = verify_index_preconstruction(build_authority, authenticated, query, authority_revalidator=same)
point_profile = replace(profile, profile_id='r231-child-point')
runtime = load_model_free_index_runtime(build_authority, authenticated, token, query,
                                        (point_profile, profile), authority_revalidator=same)
{sleep_code}
result = retrieve_pilot_index(authenticated, runtime, query, retrieval_authority,
                              authority_revalidator=same)
print(json.dumps({{'scope': result.evidence_scope, 'qualifying': result.qualifying,
                  'hits': len(result.hits), 'query_invocations': result.budget.query_invocations}}), flush=True)
"""


def test_supervisor_runs_the_model_free_index_lifecycle_in_the_reserved_child(tmp_path):
    from test_pilot_index import _setup

    _profile, build_authority, _retrieval_authority, _build, _authenticated, *_ = _setup(tmp_path / "parent")
    evidence_root = tmp_path / "attempt-evidence"
    runner = PilotAttemptRunner(evidence_root)
    command = [sys.executable, "-c", _child_lifecycle_script(), str(tmp_path / "child-index")]
    config_digest = hashlib.sha256(canonical_bytes({
        "mode": "MODEL_FREE", "query_sha256": hashlib.sha256(b"synthetic query").hexdigest(),
        "top_k": 10,
    })).hexdigest()
    policy_digest = hashlib.sha256(canonical_bytes(dict(build_authority.payload["limits"]))).hexdigest()
    child_env = dict(os.environ)
    child_env["PYTHONPATH"] = os.pathsep.join((
        str(Path(__file__).resolve().parents[1] / "unit"),
        str(Path(__file__).resolve().parents[3] / "src"),
        str(Path(__file__).resolve().parents[3] / "experiments"),
        child_env.get("PYTHONPATH", ""),
    ))

    result = runner.run(
        attempt_id="r232-lifecycle-001", command=command,
        input_sha256=build_authority.digest, config_sha256=config_digest,
        policy_sha256=policy_digest, timeout_seconds=10, cwd=Path(__file__).resolve().parents[3], env=child_env,
    )

    assert result.status == "SUCCEEDED"
    outcome = json.loads(result.stdout.decode().splitlines()[-1])
    assert outcome == {"scope": "MODEL_FREE_SYNTHETIC_FIXTURE", "qualifying": False,
                      "hits": 1, "query_invocations": 1}
    reservation = json.loads(result.reservation_path.read_text())
    assert reservation["input_sha256"] == build_authority.digest
    assert reservation["command_sha256"] == hashlib.sha256(canonical_bytes(command)).hexdigest()
    assert reservation["config_sha256"] == config_digest
    assert reservation["policy_sha256"] == policy_digest
    assert reservation["evidence_root_sha256"] == hashlib.sha256(
        __import__("os").fsencode(str(evidence_root.resolve()))
    ).hexdigest()
    with __import__("pytest").raises(PilotAttemptError, match="ALREADY_RESERVED"):
        PilotAttemptRunner(evidence_root).run(
            attempt_id="r232-lifecycle-001", command=command,
            input_sha256=build_authority.digest, config_sha256=config_digest,
            policy_sha256=policy_digest, timeout_seconds=10, cwd=Path(__file__).resolve().parents[3],
        )


def test_supervised_lifecycle_timeout_preserves_partial_evidence_without_result(tmp_path):
    import pytest
    from test_pilot_index import _setup

    _profile, build_authority, _retrieval_authority, _build, _authenticated, *_ = _setup(tmp_path / "parent")
    evidence_root = tmp_path / "attempt-evidence"
    command = [sys.executable, "-c", _child_lifecycle_script(sleep_after_seal=True),
               str(tmp_path / "child-index")]
    child_env = dict(os.environ)
    child_env["PYTHONPATH"] = os.pathsep.join((
        str(Path(__file__).resolve().parents[1] / "unit"),
        str(Path(__file__).resolve().parents[3] / "src"),
        str(Path(__file__).resolve().parents[3] / "experiments"),
        child_env.get("PYTHONPATH", ""),
    ))
    result = PilotAttemptRunner(evidence_root, termination_grace_seconds=0.1).run(
        attempt_id="r232-lifecycle-timeout-001", command=command,
        input_sha256=build_authority.digest,
        config_sha256=hashlib.sha256(b"model-free-timeout-config").hexdigest(),
        policy_sha256=hashlib.sha256(b"model-free-timeout-policy").hexdigest(),
        timeout_seconds=0.3, cwd=Path(__file__).resolve().parents[3], env=child_env,
    )
    assert result.status == "TIMED_OUT"
    assert b"INDEX_SEALED" in result.stdout
    assert b"MODEL_FREE_SYNTHETIC_FIXTURE" not in result.stdout
    assert json.loads(result.reservation_path.read_text())["status"] == "TIMED_OUT"
    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        PilotAttemptRunner(evidence_root).run(
            attempt_id="r232-lifecycle-timeout-001", command=command,
            input_sha256=build_authority.digest,
            config_sha256=hashlib.sha256(b"model-free-timeout-config").hexdigest(),
            policy_sha256=hashlib.sha256(b"model-free-timeout-policy").hexdigest(),
            timeout_seconds=0.3, cwd=Path(__file__).resolve().parents[3],
        )
