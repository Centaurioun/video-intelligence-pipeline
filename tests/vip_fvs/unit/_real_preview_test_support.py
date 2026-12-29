"""Shared synthetic fixtures for Task 9 preview receipt unit tests."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from vip_fvs.real_preview_receipt import (
    FIXTURE_NOT_OBSERVED_REQUIRED,
    FIXTURE_SCHEMA,
    FIXTURE_SCOPE,
    SCHEMA,
    SCOPE,
)

SHA_A = "a" * 64
SHA_B = "b" * 64
SHA_C = "c" * 64


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def make_failed_real_record() -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "receipt_id": "preview-receipt:att-1",
        "run_id": "run-1",
        "attempt_id": "att-1",
        "status": "FAILED",
        "scope": SCOPE,
        "source": {
            "source_revision_id": "rev-1",
            "source_sha256": SHA_A,
            "source_byte_count": 256,
            "selected_stream_index": 0,
            "timebase": {"num": 1001, "den": 30000},
        },
        "lifecycle": {
            "review_bundle_ref": "bundle:1",
            "review_bundle_digest": SHA_A,
            "review_bundle_dependency_digest": SHA_A,
            "decision_ref": "decision:1",
            "decision_digest": SHA_A,
            "plan_ref": "plan:1",
            "plan_digest": SHA_A,
            "placement_digest": SHA_A,
            "mapping_digest": SHA_A,
        },
        "authorization": {
            "authorization_id": "auth-1",
            "authorization_digest": SHA_A,
            "policy_identity": "policy:preview",
            "scope": "NON_PRODUCTION_PREVIEW",
        },
        "preview": {
            "output_ref": "preview.mp4",
            "output_sha256": SHA_B,
            "output_byte_count": 64,
            "source_sha256_before": SHA_A,
            "source_sha256_after": SHA_A,
            "source_byte_count_before": 256,
            "source_byte_count_after": 256,
            "source_start_pts": 1001,
            "source_end_pts": 4004,
            "preview_digest": SHA_C,
        },
        "verifier": {
            "status": "PASS",
            "attempt_id": "att-1",
            "digest": SHA_A,
            "artifact_ref": "verifier.json",
            "evidence_class": "MEASURED",
        },
        "technical_qc": {
            "status": "PASS",
            "attempt_id": "att-1",
            "digest": SHA_A,
            "artifact_ref": "technical-qc.json",
            "evidence_class": "MEASURED",
        },
        "tooling": {
            "ffprobe_digest": SHA_A,
            "ffmpeg_digest": SHA_A,
            "configuration_digest": SHA_A,
        },
        "production_eligible": False,
        "export_eligible": False,
        "NOT_OBSERVED": ["VISUALLY_OBSERVED", "AUDIO_OBSERVED"],
    }


def materialize_succeeded_artifacts(root: Path, attempt_id: str = "att-1") -> dict[str, Any]:
    root.mkdir(parents=True, exist_ok=True)
    output = root / "preview.mp4"
    verifier = root / "verifier.json"
    technical_qc = root / "technical-qc.json"
    output.write_bytes(b"synthetic-preview-mp4")
    v_payload = {
        "status": "PASS",
        "attempt_id": attempt_id,
        "artifact_id": f"verify:{attempt_id}",
        "independent_of_producer": True,
    }
    q_payload = {
        "status": "PASS",
        "attempt_id": attempt_id,
        "verification_artifact_id": f"verify:{attempt_id}",
    }
    verifier.write_bytes(json.dumps(v_payload, sort_keys=True, separators=(",", ":")).encode() + b"\n")
    technical_qc.write_bytes(json.dumps(q_payload, sort_keys=True, separators=(",", ":")).encode() + b"\n")
    return {
        "output": output,
        "verifier": verifier,
        "technical_qc": technical_qc,
        "v_payload": v_payload,
        "q_payload": q_payload,
    }


def make_succeeded_real_record(root: Path) -> dict[str, Any]:
    files = materialize_succeeded_artifacts(root)
    record = make_failed_real_record()
    record["status"] = "SUCCEEDED"
    record["preview"].update({
        "output_ref": str(files["output"]),
        "output_sha256": sha256_bytes(files["output"].read_bytes()),
        "output_byte_count": files["output"].stat().st_size,
    })
    record["verifier"].update({
        "artifact_ref": str(files["verifier"]),
        "digest": sha256_bytes(files["verifier"].read_bytes()),
    })
    record["technical_qc"].update({
        "artifact_ref": str(files["technical_qc"]),
        "digest": sha256_bytes(files["technical_qc"].read_bytes()),
    })
    return record


def make_succeeded_fixture_record(root: Path) -> dict[str, Any]:
    record = make_succeeded_real_record(root)
    record.update({
        "schema": FIXTURE_SCHEMA,
        "receipt_id": "fixture-preview-receipt:att-1",
        "scope": FIXTURE_SCOPE,
        "lifecycle": {
            "decision_digest": "1" * 64,
            "decision_id": "fixture-dec-1",
            "principal_kind": "SYNTHETIC_HUMAN",
            "fixture_scope": "SYNTHETIC_FIXTURE",
            "refinement_id": "ref-1",
            "refinement_evidence_digest": "2" * 64,
            "plan_ref": str(root / "plan.json"),
            "plan_digest": "3" * 64,
            "placement_digest": "4" * 64,
            "mapping_digest": "5" * 64,
            "plan_scope": "SYNTHETIC_FIXTURE",
        },
        "NOT_OBSERVED": list(FIXTURE_NOT_OBSERVED_REQUIRED),
    })
    return record


def make_upstream_build_context(tmp_path: Path) -> dict[str, Any]:
    out = tmp_path / "out"
    files = materialize_succeeded_artifacts(out, attempt_id="att-1")
    plan_path = tmp_path / "plan.json"
    bundle_path = tmp_path / "bundle.json"
    decision_path = tmp_path / "decision.json"
    for item in (plan_path, bundle_path, decision_path):
        item.write_bytes(b"{}\n")

    src_sha, ev_sha = "1" * 64, "2" * 64
    br_sha, bd_sha, dr_sha = "3" * 64, "4" * 64, "5" * 64
    p_sha, pl_sha, m_sha = "6" * 64, "7" * 64, "8" * 64
    return {
        "out": out,
        "files": files,
        "plan_path": str(plan_path),
        "sealed_plan": SimpleNamespace(
            plan_digest=p_sha, placement_digest=pl_sha, mapping_digest=m_sha
        ),
        "bundle": SimpleNamespace(
            record_digest=br_sha,
            dependency_digest=bd_sha,
            payload={
                "source": {
                    "source_revision_id": "rev-1",
                    "source_sha256": src_sha,
                    "selected_stream_index": 0,
                    "timebase": {"num": 1001, "den": 30000},
                },
                "refinement": {"evidence_digest": ev_sha},
            },
        ),
        "decision": SimpleNamespace(
            record_digest=dr_sha,
            payload={
                "decision_id": "dec-1",
                "decision_class": "ACCEPT",
                "disposition": "ACCEPTED_FOR_PLAN",
                "bundle_record_digest": br_sha,
                "bundle_dependency_digest": bd_sha,
                "refinement_id": "ref-1",
                "source_revision_id": "rev-1",
                "source_sha256": src_sha,
                "refinement_evidence_digest": ev_sha,
            },
        ),
        "plan_artifacts": SimpleNamespace(
            plan_digest=p_sha,
            placement_digest=pl_sha,
            mapping_digest=m_sha,
            mapping=SimpleNamespace(source_refinement_id="ref-1"),
            plan=SimpleNamespace(
                pinned_refinements={
                    "ref-1": {
                        "evidence_digest": ev_sha,
                        "source_revision_id": "rev-1",
                        "selected_stream_index": 0,
                        "timebase": {"num": 1001, "den": 30000},
                    }
                }
            ),
            projected_decision=SimpleNamespace(decision_id="dec-1"),
        ),
        "auth": SimpleNamespace(
            authorization_id="auth-1",
            record_digest="9" * 64,
            policy_identity="policy:preview",
            scope="NON_PRODUCTION_PREVIEW",
            review_bundle_record_digest=br_sha,
            review_bundle_dependency_digest=bd_sha,
            human_decision_digest=dr_sha,
            review_bundle_ref=str(bundle_path),
            decision_ref=str(decision_path),
            source_sha256=src_sha,
            output_root=out,
            source_set_digest="b" * 64,
            review_bundle_record_digests=(br_sha,),
            review_bundle_dependency_digests=(bd_sha,),
            human_decision_digests=(dr_sha,),
            placement_set_digest="c" * 64,
            composition_digest="d" * 64,
        ),
        "preview": SimpleNamespace(
            schema_version="v1",
            source_revision_id="rev-1",
            source_sha256_before=src_sha,
            source_sha256_after=src_sha,
            source_byte_count_before=256,
            source_byte_count_after=256,
            selected_stream_index=0,
            source_timebase_num=1001,
            source_timebase_den=30000,
            output_path=files["output"],
            output_sha256=sha256_bytes(files["output"].read_bytes()),
            output_bytes=files["output"].stat().st_size,
            source_start_pts=1001,
            source_end_pts=4004,
            record_digest="e" * 64,
            ffprobe_tool={"sha256": "f" * 64},
            ffmpeg_tool={"sha256": "0" * 64},
            tool_config_digest="a" * 64,
            ffprobe_argv=("ffprobe", "-v", "error"),
            ffmpeg_argv=("ffmpeg", "-v", "error"),
        ),
    }
