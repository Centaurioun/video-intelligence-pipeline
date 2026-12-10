from __future__ import annotations

from dataclasses import replace
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

import numpy as np
import pytest

from persistent_local_index.video_persistence import build_video_identity
from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
from vip_fvs.pilot_authority import _RUN_BUDGETS, _RUN_BUDGETS_LOCK
from vip_fvs.pilot_runtime import verify_qualified_technical_identity
from gate0.canonical_json import canonical_bytes

REPO = Path(__file__).resolve().parents[3]
RUN = REPO / "docs/agent-runs/2026-12-09-r193-runtime-readiness"
EVIDENCE = Path(os.environ.get(
    "VIP07_R223_EVIDENCE_ROOT",
    str(Path.home() / "VIP-Workspace/evidence/vip07_r223_shared_retrieval"),
))
PREFLIGHT_SHA = "147becc519797bc7f05e2f4003036de04beb891a199da681bb6ebc36c65768d7"
NOW = "2026-12-10T12:00:00Z"


def _fixture_module():
    path = Path(__file__).resolve().parents[1] / "unit" / "test_pilot_index.py"
    spec = importlib.util.spec_from_file_location("r233_phase_authority_fixture", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _technical():
    return verify_qualified_technical_identity(
        preflight_path=RUN / "R233_LIVE_IDENTITY_PREFLIGHT.json",
        expected_preflight_sha256=PREFLIGHT_SHA,
        receipt_path=EVIDENCE / "attempt-007/eg2_direct_modality_qualification_receipt.json",
        binding_path=EVIDENCE / "attempt-007-actual-binding-corrected.json",
    )


def _workload(technical):
    profile = technical.profiles[1]
    window = OrderedVideoWindow(
        source_sha256="a" * 64, stream_index=0, start_pts=0, end_pts_exclusive=2,
        timebase_num=1, timebase_den=30,
        construction_id=profile.window_construction_id,
        sampling_policy_id=profile.sampling_policy_id,
        sampling_policy_version=profile.sampling_policy_version,
        frames=(OrderedVideoFrame("r233-frame-0", 0, "b" * 64, None),),
    )
    _point, spec, _identity = prepare_direct_modality_index_identities(
        point_profile=technical.profiles[0], video_profile=profile,
        window=window, video_revision_id="123e4567-e89b-42d3-a456-426614174233",
    )
    spec = replace(spec, qualification_mode="SYNTHETIC")
    identity = build_video_identity(spec)
    query = "synthetic pirouette query"
    expected = identity.expected_coverage[0]
    payload = {
        "schema_version": "vip_fvs.pilot_phase_authority.v2", "phase": "BUILD",
        "authority_id": "r233-synthetic-build", "issuer_ref": "r231-test",
        "issuer_fingerprint": "", "issued_at": "2026-12-10T11:00:00Z",
        "expires_at": "2026-12-10T13:00:00Z", "status_ref": "r231-status",
        "operation": "PILOT_BUILD",
        "corpus": {
            "assets": [{k: item[k] for k in ("source_sha256", "source_revision_id", "authorization_ref")}
                       for item in identity.declared_inventory],
            "declared_inventory_sha256": identity.declared_inventory_sha256,
            "rights_evidence_digest": "f" * 64,
        },
        "sampling": {k: spec.policy[k] for k in
                     ("window_construction_id", "sampling_policy_id", "sampling_policy_version")},
        "representation": {"profile_fingerprint": profile.profile_fingerprint,
                           "technical_identity_sha256": technical.sha256},
        "planned_index": {"identity": {
            "generation_id": identity.video_generation_id,
            "revision_id": identity.video_revision_id,
            "space_id": identity.video_space_id,
            "policy_id": identity.video_policy_id,
            "declared_inventory_sha256": identity.declared_inventory_sha256,
            "expected_coverage_sha256": identity.expected_coverage_sha256,
        }, "window_fingerprints": [expected["window_fingerprint"]]},
        "queries": {"query_sha256": hashlib.sha256(query.encode()).hexdigest()},
        "limits": {"max_assets": 1, "max_windows": 1, "max_queries": 1,
                   "max_runtime_seconds": 60},
        "handling": {"retention_until": "2026-12-11T00:00:00Z", "recipients": ["synthetic-test"]},
    }
    fixture = _fixture_module()
    payload["issuer_fingerprint"] = fixture.fingerprint_public_key(fixture._KEY)
    return payload, spec, window, query


def _child_script():
    return r'''
import base64, hashlib, json, os, sys
from pathlib import Path
import numpy as np
from test_r233_qualified_pilot_lifecycle import _technical, _workload, NOW
from test_pilot_index import _sign
from gate0.canonical_json import canonical_bytes
from vip_fvs.eg2_runtime import ProcessorReceipt, ordered_video_window_fingerprint
from vip_fvs.pilot_authority import verify_pilot_build_authority, verify_pilot_retrieval_authority
from vip_fvs.pilot_index import (PilotWindowInput, build_pilot_index, authenticate_pilot_index,
    prepare_model_free_build_runtime, bind_model_free_runtime_to_index, retrieve_pilot_index)
from persistent_local_index.video_persistence import build_video_identity
m=json.loads(base64.urlsafe_b64decode(sys.argv[1].encode())); p=m["payload"]; t=_technical()
env, trust=_sign(p); d=m["build_authority_sha256"]
frozen_envelope=base64.b64decode(m["build_envelope_b64"],validate=True)
if frozen_envelope!=env: raise SystemExit("FROZEN_ENVELOPE_MISMATCH")
env=frozen_envelope
b=verify_pilot_build_authority(env, expected_digest=d, trust_snapshot=trust, now=NOW, expected_payload=p)
if (hashlib.sha256(canonical_bytes(p)).hexdigest()!=d or t.sha256!=m["technical_identity_sha256"]
    or hashlib.sha256(canonical_bytes(m["config"])).hexdigest()!=m["config_sha256"]
    or m["attempt_id"]!=m["config"]["attempt_id"]
    or hashlib.sha256(os.fsencode(str(Path(m["evidence_root"]).resolve()))).hexdigest()!=m["evidence_root_sha256"]):
    raise SystemExit("PARENT_COMMITMENT_MISMATCH")
def check(a):
    x=verify_pilot_build_authority(env, expected_digest=d, trust_snapshot=trust, now=NOW, expected_payload=p)
    if type(a) is not type(x) or a.digest!=x.digest: raise ValueError("BUILD_AUTHORITY_CHANGED")
    return x
session=prepare_model_free_build_runtime(b,t,authority_revalidator=check)
p2,spec,w,q=_workload(t)
if p2!=p or q!=m["config"]["query"]: raise SystemExit("FROZEN_WORKLOAD_MISMATCH")
ident=build_video_identity(spec); item=ident.expected_coverage[0]
receipt=ProcessorReceipt(ordered_video_window_fingerprint(w),("r233-frame-0",),("b"*64,),1,
    ("r233-frame-0",),"preflight",None,None)
v=np.zeros(t.dimension,dtype=np.float32); v[0]=1.0
built=build_pilot_index(b,spec,(PilotWindowInput(w,receipt,tuple(item["occurrence_bindings"]),v),),
    Path(m["evidence_root"])/"video-index",authority_revalidator=check)
rp=dict(p,phase="RETRIEVAL",authority_id="r233-synthetic-retrieval",operation="PILOT_RETRIEVAL",
    build_authority_sha256=b.digest,pilot_admission_receipt_sha256=built.admission_receipt_sha256,
    artifact_inventory=built.admission_receipt["artifact_inventory"],
    sealed_index={**p["planned_index"]["identity"],"immutable_manifest_sha256":ident.immutable_manifest_sha256})
renv,rtrust=_sign(rp); rd=hashlib.sha256(canonical_bytes(rp)).hexdigest()
r=verify_pilot_retrieval_authority(renv,expected_digest=rd,trust_snapshot=rtrust,now=NOW,
    expected_payload=rp,build_authority=b)
def revalidate(a):
    if a is b: return check(a)
    current=check(b)
    x=verify_pilot_retrieval_authority(renv,expected_digest=rd,trust_snapshot=rtrust,now=NOW,
        expected_payload=rp,build_authority=current)
    if a.digest!=x.digest: raise ValueError("RETRIEVAL_AUTHORITY_CHANGED")
    return x
auth=authenticate_pilot_index(built,r,authority_revalidator=revalidate)
runtime=bind_model_free_runtime_to_index(session,auth,r,t,authority_revalidator=revalidate)
if runtime.video_runtime is not session.video_runtime or runtime.point_runtime is not session.point_runtime:
    raise SystemExit("RUNTIME_SESSION_RECONSTRUCTED")
result=retrieve_pilot_index(auth,runtime,q,r,authority_revalidator=revalidate)
print(json.dumps({"status":"SUCCEEDED","evidence_scope":result.evidence_scope,"qualifying":result.qualifying,
    "dimension":t.dimension,"hits":len(result.hits),"query_invocations":result.budget.query_invocations,
    "same_runtime_session":True,
    "pts":[result.hits[0].start_pts,result.hits[0].end_pts_exclusive],
    "timebase":[result.hits[0].timebase_num,result.hits[0].timebase_den]}),flush=True)
'''


def test_r233_supervised_child_consumes_parent_frozen_qualified_lifecycle(tmp_path):
    from vip_fvs.pilot_authority import verify_pilot_build_authority
    from vip_fvs.pilot_execution import PilotAttemptRunner

    with _RUN_BUDGETS_LOCK:
        _RUN_BUDGETS.clear()
    fixture = _fixture_module()
    technical = _technical()
    payload, _spec, _window, query = _workload(technical)
    envelope, trust = fixture._sign(payload)
    authority_digest = hashlib.sha256(canonical_bytes(payload)).hexdigest()
    authority = verify_pilot_build_authority(envelope, expected_digest=authority_digest,
        trust_snapshot=trust, now=NOW, expected_payload=payload)
    root = tmp_path / "r233-attempt"
    config = {"mode": "MODEL_FREE", "query": query, "attempt_id": "r233-attempt-001"}
    config_digest = hashlib.sha256(canonical_bytes(config)).hexdigest()
    material = {
        "payload": payload, "build_envelope_b64": base64.b64encode(envelope).decode(),
        "build_authority_sha256": authority.digest,
        "technical_identity_sha256": technical.sha256, "config": config,
        "config_sha256": config_digest, "attempt_id": config["attempt_id"],
        "evidence_root": str(root),
        "evidence_root_sha256": hashlib.sha256(os.fsencode(str(root.resolve()))).hexdigest(),
    }
    packed = base64.urlsafe_b64encode(json.dumps(material, separators=(",", ":"), sort_keys=True).encode()).decode()
    command = [sys.executable, "-c", _child_script(), packed]
    child_env = dict(os.environ)
    child_env["PYTHONPATH"] = os.pathsep.join((
        str(Path(__file__).resolve().parent),
        str(Path(__file__).resolve().parents[1] / "unit"),
            str(REPO / "src"), str(REPO / "experiments"), child_env.get("PYTHONPATH", ""),
    ))
    result = PilotAttemptRunner(root).run(
        attempt_id=config["attempt_id"], command=command,
        input_sha256=authority.digest, config_sha256=config_digest,
        policy_sha256=hashlib.sha256(canonical_bytes(payload["limits"])).hexdigest(),
        timeout_seconds=20, cwd=REPO, env=child_env,
    )
    assert result.status == "SUCCEEDED", result.stderr.decode(errors="replace")
    outcome = json.loads(result.stdout.decode().splitlines()[-1])
    assert outcome == {
        "status": "SUCCEEDED", "evidence_scope": "MODEL_FREE_SYNTHETIC_FIXTURE",
        "qualifying": False, "dimension": 768, "hits": 1, "query_invocations": 1,
        "same_runtime_session": True,
        "pts": [0, 2], "timebase": [1, 30],
    }


def test_r233_workload_replay_with_changed_attempt_identity_is_refused(tmp_path):
    from vip_fvs.pilot_execution import PilotAttemptError, PilotAttemptRunner

    root = tmp_path / "attempts"
    first = PilotAttemptRunner(root).run(
        attempt_id="run-one", command=[sys.executable, "-c", "pass"],
        input_sha256="a" * 64, config_sha256="b" * 64,
        policy_sha256="c" * 64, timeout_seconds=5,
    )
    assert first.status == "SUCCEEDED"
    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        PilotAttemptRunner(root).run(
            attempt_id="run-two", command=[sys.executable, "-c", "pass"],
            input_sha256="a" * 64, config_sha256="b" * 64,
            policy_sha256="c" * 64, timeout_seconds=5,
        )
    assert not (root / "run-two.json").exists()
