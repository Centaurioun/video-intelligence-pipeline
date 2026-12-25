"""Generated-only ReviewBundle v4 to fixture editorial/preview/QC/receipt path."""
from __future__ import annotations

import json
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import pytest

from tests.vip_fvs.integration.test_local_preview_real_tools_generated import (
    FFMPEG, FFPROBE, _authorization, _generated_selection,
)
from gate3.authority import RECORD_KIND_REFINEMENT, evidence_digest as refinement_evidence_digest
from vip_fvs.editorial_plan import editorial_decision, build_fixture_plan_from_review_bundle
from vip_fvs.local_preview import LocalPreviewAdapter
from vip_fvs.refinement_adapter import refine_retrieval_candidate
from vip_fvs.real_plan import load_real_plan, save_real_plan
from vip_fvs.real_preview_qc import TechnicalQC
from vip_fvs.real_preview_receipt import build_fixture_preview_receipt, save_fixture_preview_receipt
from vip_fvs.real_preview_verifier import verify_preview
from vip_fvs.review_bundle import ReviewBundle, load_review_bundle, save_review_bundle
from tests.vip_fvs.integration.test_product_index_query import _v2_base_profile_payload


def _generated_fresh_process_hit(source: Path, tmp_path: Path) -> tuple[dict, dict, str, str]:
    """Index generated media with a synthetic embedder and query the persisted index in a fresh process."""
    import numpy as np
    from persistent_local_index.model_profile import ModelProfile, profile_semantic_space
    from persistent_local_index.siglip2_native import open_siglip2_session
    from vip_fvs.coordinator import index_local_source
    from vip_fvs.local_semantic import checked_runtime
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    payload = _v2_base_profile_payload()
    payload["device_backend"] = "pytorch-cpu"
    profile = ModelProfile(**{**payload, "processor_asset_digests": tuple(map(tuple, payload["processor_asset_digests"]))})
    profile_path = tmp_path / "synthetic-profile.json"
    profile_path.write_text(json.dumps(payload), encoding="utf-8")
    model_root = tmp_path / "synthetic-model-root"
    model_root.mkdir()

    class TestSession:
        runtime_identity = "vip-siglip2-test-session/v1"
        authentic = False

        def __init__(self, bound_profile): self.profile = bound_profile
        @staticmethod
        def _encode(values): return np.full((len(list(values)), 768), 768**-0.5, dtype=np.float32)
        def encode_image_paths(self, paths): return self._encode(map(str, paths))
        def encode_texts(self, texts): return self._encode(texts)

    session = open_siglip2_session(profile, model_root, device="cpu", loader=lambda _r, _d: TestSession(profile))
    space = profile_semantic_space(profile)
    from vip_fvs.retrieval_adapter import EmbedderProvenance, tag_embedder
    runtime = checked_runtime(
        image_embedder=tag_embedder(session.encode_image_paths, EmbedderProvenance.SYNTHETIC_FAKE),
        text_embedder=tag_embedder(session.encode_texts, EmbedderProvenance.SYNTHETIC_FAKE),
        semantic_space=space, provenance=EmbedderProvenance.SYNTHETIC_FAKE, runtime_identity=session.runtime_identity,
    )
    index_root = tmp_path / "retrieval-index"
    engine = PersistentLocalSemanticIndexEngine()
    indexed = index_local_source(source, index_root, runtime=runtime, semantic_space=space, engine=engine)
    assert indexed["indexed"] == 1
    query = "synthetic generated frame"
    code = r'''import json, sys, numpy as np
from persistent_local_index.model_profile import ModelProfile, profile_semantic_space
from persistent_local_index.siglip2_native import open_siglip2_session
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.retrieval_adapter import EmbedderProvenance, tag_embedder
from vip_fvs.coordinator import query_local_index
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
payload=json.load(open(sys.argv[2], encoding="utf-8"))
profile=ModelProfile(**{**payload,"processor_asset_digests":tuple(map(tuple,payload["processor_asset_digests"]))})
class TestSession:
 runtime_identity="vip-siglip2-test-session/v1"; authentic=False
 def __init__(self,p): self.profile=p
 @staticmethod
 def _encode(values): return np.full((len(list(values)),768),768**-0.5,dtype=np.float32)
 def encode_image_paths(self,paths): return self._encode(map(str,paths))
 def encode_texts(self,texts): return self._encode(texts)
session=open_siglip2_session(profile,sys.argv[3],device="cpu",loader=lambda _r,_d:TestSession(profile))
space=profile_semantic_space(profile)
runtime=checked_runtime(image_embedder=tag_embedder(session.encode_image_paths,EmbedderProvenance.SYNTHETIC_FAKE),text_embedder=tag_embedder(session.encode_texts,EmbedderProvenance.SYNTHETIC_FAKE),semantic_space=space,provenance=EmbedderProvenance.SYNTHETIC_FAKE,runtime_identity=session.runtime_identity)
print(json.dumps(query_local_index(sys.argv[1],sys.argv[4],runtime=runtime,semantic_space=space,engine=PersistentLocalSemanticIndexEngine(),top_k=1),sort_keys=True))
'''
    repo = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(repo / "src"), str(repo / "experiments")))
    result = json.loads(subprocess.run([sys.executable, "-c", code, str(index_root), str(profile_path), str(model_root), query],
        cwd=repo, env=env, check=True, capture_output=True, text=True).stdout)
    return result["hits"][0], result, query, str(index_root)


def test_generated_v4_bundle_reaches_fixture_plan_preview_qc_and_receipt(tmp_path: Path):
    selection, source = _generated_selection(tmp_path, "v4-generated", "rev-v4-generated", target_revision=1)
    hit, retrieval, query_text, index_ref = _generated_fresh_process_hit(source, tmp_path)
    requested_pts = (40, 80)
    refinement_result = refine_retrieval_candidate(
        hit, source_path=source, source_revision_id="rev-v4-generated",
        requested_pts=requested_pts, stream_index=hit["stream_index"],
        selected_stream_index=hit["stream_index"], attempt_id="v4-generated-e01",
    )
    refinement = dict(refinement_result.measured_refinement)
    fixture_source = selection.bundle.payload["source"]
    refinement["source_probe_artifact_ref"] = fixture_source["probe_artifact_ref"]
    refinement["source_probe_digest"] = fixture_source["probe_digest"]
    request_identity = next(
        entry["request_identity"] for entry in refinement["validation_results"]
        if isinstance(entry, dict) and "request_identity" in entry
    )
    assert refinement_result.binding_eligible is True
    assert refinement_result.source_digest_before == refinement_result.source_digest_after == hit["source_sha256"]
    assert refinement["source_revision_id"] == "rev-v4-generated"
    assert refinement["stream_index"] == hit["stream_index"]
    assert refinement["time_base"] == {"num": hit["timebase_num"], "den": hit["timebase_den"]}
    assert (refinement["start_ticks"], refinement["end_ticks"]) == requested_pts
    assert hit["pts"] == 0
    assert hit["pts"] not in requested_pts
    refinement_path = tmp_path / "retrieved-hit-refinement.json"
    refinement["source_pts_interval"] = {"start": requested_pts[0], "end": requested_pts[1],
                                         "time_domain": "source_pts", "endpoint_semantics": "half_open"}
    refinement["timebase"] = refinement["time_base"]
    refinement["selected_stream_index"] = hit["stream_index"]
    refinement["evidence_artifact_ref"] = str(refinement_path)
    refinement["evidence_digest"] = refinement_evidence_digest(RECORD_KIND_REFINEMENT, refinement)
    refinement_path.write_text(json.dumps(refinement, sort_keys=True, separators=(",", ":")) + "\n")
    payload = selection.bundle.payload
    payload["refinement"].pop("request_identity", None)
    candidate_id = f"candidate:{retrieval['generation_id']}:{hit['row_id']}"
    candidate_digest = hashlib.sha256(json.dumps({"source_sha256": hit["source_sha256"], "row_id": hit["row_id"],
        "pts": hit["pts"], "timebase_num": hit["timebase_num"], "timebase_den": hit["timebase_den"],
        "stream_index": hit["stream_index"], "query_digest": hashlib.sha256(query_text.encode()).hexdigest()},
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    payload["candidate"].update({"candidate_id": candidate_id, "assertion_digest": candidate_digest,
        "rank": hit["rank"], "score": hit["score"], "evidence_class": "MATCHED", "binding_eligible": False})
    payload["query"].update({"text": query_text, "digest": hashlib.sha256(query_text.encode()).hexdigest()})
    payload["generation"].update({"generation_id": retrieval["generation_id"], "semantic_space_id": retrieval["space_id"],
        "model_identity": _v2_base_profile_payload()["model_id"], "index_ref": index_ref})
    payload["candidate"]["semantic_interval"] = None
    payload["candidate_provenance"] = {
        "schema_id": "vip_fvs.candidate_provenance.point.v1", "location_kind": "POINT",
        "location": {"domain": "source_pts", "pts": hit["pts"],
                     "timebase": {"numerator": hit["timebase_num"], "denominator": hit["timebase_den"]}},
        "candidate_assertion_ref": payload["candidate"]["candidate_id"],
        "candidate_digest": candidate_digest,
        "source_revision_id": payload["source"]["source_revision_id"],
        "source_sha256": payload["source"]["source_sha256"],
        "stream_index": hit["stream_index"],
        "query_digest": payload["query"]["digest"],
        "generation_id": retrieval["generation_id"],
        "model_id": _v2_base_profile_payload()["model_id"],
        "index_generation_id": index_ref,
        "evidence_class": "MATCHED", "binding_eligible": False,
    }
    payload["source"].update({"source_sha256": refinement_result.source_digest_after,
                              "selected_stream_index": refinement["selected_stream_index"],
                              "timebase": refinement["timebase"]})
    payload["generation"]["attempt_id"] = refinement["attempt_id"]
    payload["refinement"].update({
        "refinement_id": refinement["refinement_id"], "status": "MEASURED",
        "source_revision_id": refinement["source_revision_id"],
        "selected_stream_index": refinement["selected_stream_index"],
        "source_pts_interval": refinement["source_pts_interval"], "timebase": refinement["timebase"],
        "attempt_id": refinement["attempt_id"], "evidence_artifact_ref": str(refinement_path),
        "evidence_digest": refinement["evidence_digest"], "evidence_class": "MEASURED",
    })
    payload["dependency_digest"] = "0" * 64
    bundle = ReviewBundle.create(payload, run_id="v4-generated-run", bundle_id="v4-generated-bundle",
                                 created_at="2026-11-18T00:00:00Z")
    bundle_path = save_review_bundle(bundle, tmp_path / "bundle.json")
    reopened = load_review_bundle(bundle_path)
    assert reopened.payload["candidate"]["semantic_interval"] is None
    assert reopened.payload["candidate_provenance"]["location"]["pts"] == hit["pts"]
    assert hit["pts"] not in (40, 80), "retrieval POINT must remain distinct from E01 requested interval"

    provenance_path = tmp_path / "fixture-provenance.json"
    provenance_path.write_text(json.dumps({"source_kind": "synthetic", "sha256": bundle.payload["source"]["source_sha256"],
        "generator": "gate3.generated-testsrc"}, sort_keys=True, separators=(",", ":")) + "\n")
    refinement = bundle.payload["refinement"]
    decision = editorial_decision(decision_id="v4-fixture-decision", principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:synthetic-reviewer", refinement_id=refinement["refinement_id"], plan_revision=1,
        decision_class="ACCEPT", rationale="Explicit synthetic fixture input.", fixture_scope="SYNTHETIC_FIXTURE")
    artifacts = build_fixture_plan_from_review_bundle(bundle_path, fixture_provenance_path=provenance_path,
        decision=decision, plan_id="v4-fixture-plan", plan_revision=1)
    interval = refinement["source_pts_interval"]
    assert interval == {"start": requested_pts[0], "end": requested_pts[1],
                        "time_domain": "source_pts", "endpoint_semantics": "half_open"}
    assert request_identity["request"]["requested_start_pts"] == requested_pts[0]
    assert request_identity["request"]["requested_end_pts"] == requested_pts[1]
    assert reopened.payload["candidate_provenance"]["location"]["pts"] == hit["pts"]
    assert reopened.payload["candidate_provenance"]["location"]["pts"] not in (interval["start"], interval["end"])
    assert reopened.payload["refinement"]["request_identity"]["request"]["requested_start_pts"] == requested_pts[0]
    assert reopened.payload["refinement"]["request_identity"]["request"]["requested_end_pts"] == requested_pts[1]
    assert artifacts.plan.pinned_refinements[refinement["refinement_id"]]["source_pts_interval"] == interval
    assert artifacts.plan.export_eligible is False
    rejected = editorial_decision(decision_id="v4-fixture-rejected", principal_kind="SYNTHETIC_HUMAN",
        principal_ref="fixture:synthetic-reviewer", refinement_id=refinement["refinement_id"], plan_revision=1,
        decision_class="REJECT", rationale="Negative fixture case.", fixture_scope="SYNTHETIC_FIXTURE")
    with pytest.raises(ValueError, match="FIXTURE_DECISION_CLASS_INVALID"):
        build_fixture_plan_from_review_bundle(bundle_path, fixture_provenance_path=provenance_path,
            decision=rejected, plan_id="v4-rejected-plan", plan_revision=1)

    plan_path = save_real_plan(artifacts, tmp_path / "plan.json")
    assert load_real_plan(plan_path).plan_digest == artifacts.plan_digest
    output_root = tmp_path / "preview-output"
    auth = _authorization(artifacts, source, output_root)
    preview = LocalPreviewAdapter().render_preview(artifacts, authorization=auth, source_path=source,
        output_root=output_root, ffprobe_executable=FFPROBE, ffmpeg_executable=FFMPEG,
        producer_attempt_id="v4-preview-producer")
    verification = verify_preview(preview, source_path=source, attempt_id="v4-preview-attempt",
        plan_artifacts=artifacts, authorization=auth, strict_artifact_digests=True,
        probe_runner=subprocess.run, source_probe_runner=subprocess.run)
    qc = TechnicalQC.evaluate(verification, attempt_id="v4-preview-attempt")
    verifier_path, qc_path = output_root / "verifier.json", output_root / "technical-qc.json"
    verifier_path.write_text(json.dumps(verification.to_record(), sort_keys=True, separators=(",", ":")) + "\n")
    qc_path.write_text(json.dumps(qc.to_record(), sort_keys=True, separators=(",", ":")) + "\n")
    receipt = build_fixture_preview_receipt(plan_artifacts=artifacts, authorization=auth, preview=preview,
        verifier=verification.to_record(), technical_qc=qc.to_record(), run_id="v4-generated-run",
        attempt_id="v4-preview-attempt", plan_ref=str(plan_path), verifier_ref=str(verifier_path),
        technical_qc_ref=str(qc_path))
    receipt_path = save_fixture_preview_receipt(receipt, output_root / "receipt.json", authorized_output_root=output_root)
    assert receipt_path.is_file() and verification.status == qc.status == "PASS"
    assert receipt.record["production_eligible"] is False and receipt.record["export_eligible"] is False
    assert reopened.payload["candidate"]["evidence_class"] == "MATCHED"
    assert reopened.payload["candidate"]["binding_eligible"] is False
    preview.output_path.write_bytes(preview.output_path.read_bytes() + b"tampered")
    with pytest.raises(ValueError):
        verify_preview(preview, source_path=source, attempt_id="v4-preview-attempt", plan_artifacts=artifacts,
            authorization=auth, strict_artifact_digests=True, probe_runner=subprocess.run,
            source_probe_runner=subprocess.run)
