import hashlib
import json
from pathlib import Path

import pytest
from types import SimpleNamespace

from vip_fvs.real_preview_receipt import (RealPreviewReceipt, build_real_preview_receipt,
                                          load_real_preview_receipt, save_real_preview_receipt)


def valid_record():
    d = "a" * 64
    return {
        "schema": "vip_fvs.real_preview_receipt.v1", "receipt_id": "preview-receipt:a", "run_id": "run:a", "attempt_id": "attempt:a",
        "status": "FAILED", "scope": "LOCAL_REAL_NON_PRODUCTION_PREVIEW",
        "source": {"source_revision_id": "revision:a", "source_sha256": d, "source_byte_count": 10, "selected_stream_index": 0, "timebase": {"num": 1, "den": 1000}},
        "lifecycle": {"review_bundle_ref": "bundle:a", "review_bundle_digest": d, "review_bundle_dependency_digest": d, "decision_ref": "decision:a", "decision_digest": d, "plan_ref": "plan:a", "plan_digest": d, "placement_digest": d, "mapping_digest": d, "refinement_id": "refinement:a", "refinement_evidence_digest": d, "plan_revision": 1},
        "authorization": {"authorization_id": "auth:a", "authorization_digest": d, "policy_identity": "policy:preview", "scope": "NON_PRODUCTION_PREVIEW"},
        "preview": {"output_ref": "preview.mp4", "output_sha256": d, "output_byte_count": 12, "source_sha256_before": d, "source_sha256_after": d, "source_byte_count_before": 10, "source_byte_count_after": 10, "source_start_pts": 0, "source_end_pts": 1000, "preview_digest": d, "producer_attempt_id": "attempt:a:producer"},
        "verifier": {"status": "PASS", "attempt_id": "attempt:a", "digest": d, "artifact_ref": "verifier.json", "evidence_class": "MEASURED"}, "technical_qc": {"status": "PASS", "attempt_id": "attempt:a", "digest": d, "artifact_ref": "technical-qc.json", "evidence_class": "MEASURED"},
        "tooling": {"ffprobe_digest": d, "ffmpeg_digest": d, "configuration_digest": d},
        "production_eligible": False, "export_eligible": False, "NOT_OBSERVED": ["visual inspection", "audio inspection", "production export"],
    }


def test_preview_receipt_is_distinct_digest_sealed_and_idempotent(tmp_path: Path):
    receipt = RealPreviewReceipt.create(valid_record())
    path = save_real_preview_receipt(receipt, tmp_path / "preview-receipt.json")
    assert load_real_preview_receipt(path).record_digest == receipt.record_digest
    assert save_real_preview_receipt(receipt, path) == path
    assert json.loads(path.read_text())["scope"] == "LOCAL_REAL_NON_PRODUCTION_PREVIEW"


def test_preview_receipt_rejects_mutation_and_non_preview_claims(tmp_path: Path):
    receipt = RealPreviewReceipt.create(valid_record())
    path = save_real_preview_receipt(receipt, tmp_path / "preview.json")
    path.write_text(path.read_text().replace("FAILED", "SUCCEEDED"))
    with pytest.raises(ValueError):
        load_real_preview_receipt(path)
    for field in ("gate3_receipt", "M3", "synthetic", "synthetic_suite", "visual_claim", "audio_claim"):
        bad = valid_record(); bad["preview"][field] = "PASS"
        with pytest.raises(ValueError):
            RealPreviewReceipt.create(bad)


def test_preview_receipt_is_closed_and_non_production():
    bad = valid_record(); bad["authorization"]["production_eligible"] = True
    with pytest.raises(ValueError):
        RealPreviewReceipt.create(bad)
    bad = valid_record(); bad["visual_observation"] = "PASS"
    with pytest.raises(ValueError):
        RealPreviewReceipt.create(bad)


def test_preview_schema_validates_sealed_record():
    from gate3.schema_subset import validate
    schema = json.loads(Path("schemas/vip_fvs/real_preview_receipt.v1.json").read_text())
    assert validate(RealPreviewReceipt.create(valid_record()).to_record(), schema) == []


def test_builder_rejects_unresolved_upstream_lifecycle(tmp_path: Path):
    d = "a" * 64
    preview = SimpleNamespace(
        source_revision_id="revision:a", source_sha256_before=d, source_sha256_after=d,
        source_byte_count_before=10, source_byte_count_after=10, selected_stream_index=0,
        source_timebase_num=1, source_timebase_den=1000, output_path=tmp_path / "preview.mp4",
        output_sha256=d, output_bytes=12, source_start_pts=0, source_end_pts=1000,
        ffprobe_tool={"sha256": d}, ffmpeg_tool={"sha256": d}, ffprobe_argv=("probe",),
        ffmpeg_argv=("ffmpeg",),
    )
    authorization = SimpleNamespace(
        authorization_id="auth:a", record_digest=d, policy_identity="policy:preview",
        scope="NON_PRODUCTION_PREVIEW", review_bundle_record_digest=d,
        review_bundle_dependency_digest=d, human_decision_digest=d,
        review_bundle_ref="bundle.json", decision_ref="decision.json",
    )
    artifacts = SimpleNamespace(plan_digest=d, placement_digest=d, mapping_digest=d)
    with pytest.raises(ValueError, match="UPSTREAM_LIFECYCLE_UNRESOLVED"):
        build_real_preview_receipt(plan_artifacts=artifacts, authorization=authorization,
            preview=preview, verifier={"status": "PASS"}, technical_qc={"status": "PASS"},
            run_id="run:a", attempt_id="attempt:a", plan_ref="plan.json")


def test_succeeded_receipt_requires_pass_attempt_agreement_and_artifact_digests(tmp_path: Path):
    verifier = tmp_path / "verifier.json"
    qc = tmp_path / "technical-qc.json"
    output = tmp_path / "preview.mp4"
    verifier.write_bytes(b'{"status":"PASS"}\n')
    qc.write_bytes(b'{"status":"PASS"}\n')
    output.write_bytes(b"preview")
    record = valid_record()
    record["status"] = "SUCCEEDED"
    import hashlib
    record["preview"].update({"output_ref": str(output), "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest(), "output_byte_count": output.stat().st_size})
    record["verifier"].update({"attempt_id": record["attempt_id"], "artifact_ref": str(verifier),
                                "digest": __import__("hashlib").sha256(verifier.read_bytes()).hexdigest()})
    record["technical_qc"].update({"attempt_id": record["attempt_id"], "artifact_ref": str(qc),
                                    "digest": __import__("hashlib").sha256(qc.read_bytes()).hexdigest()})
    with pytest.raises(ValueError, match="authorized_output_root"):
        RealPreviewReceipt.create(record)
    assert RealPreviewReceipt.create(record, authorized_output_root=tmp_path).record["status"] == "SUCCEEDED"
    bad = dict(record); bad["verifier"] = {**record["verifier"], "attempt_id": "other"}
    with pytest.raises(ValueError, match="attempt identity"):
        RealPreviewReceipt.create(bad, authorized_output_root=tmp_path)
    bad = dict(record); bad["technical_qc"] = {**record["technical_qc"], "digest": "a" * 64}
    with pytest.raises(ValueError, match="artifact digest"):
        RealPreviewReceipt.create(bad, authorized_output_root=tmp_path)


def test_succeeded_receipt_revalidates_output_and_root(tmp_path: Path):
    verifier = tmp_path / "verifier.json"; qc = tmp_path / "technical-qc.json"; output = tmp_path / "preview.mp4"
    verifier.write_bytes(b'{"status":"PASS"}\n'); qc.write_bytes(b'{"status":"PASS"}\n'); output.write_bytes(b"preview")
    import hashlib
    record = valid_record(); record["status"] = "SUCCEEDED"
    record["preview"].update({"output_ref": str(output), "output_sha256": hashlib.sha256(b"preview").hexdigest(), "output_byte_count": 7})
    record["verifier"].update({"attempt_id": record["attempt_id"], "artifact_ref": str(verifier), "digest": hashlib.sha256(verifier.read_bytes()).hexdigest()})
    record["technical_qc"].update({"attempt_id": record["attempt_id"], "artifact_ref": str(qc), "digest": hashlib.sha256(qc.read_bytes()).hexdigest()})
    receipt = RealPreviewReceipt.create(record, authorized_output_root=tmp_path)
    assert receipt.record["status"] == "SUCCEEDED"
    output.write_bytes(b"tampered")
    with pytest.raises(ValueError, match="output digest"):
        RealPreviewReceipt.create(record, authorized_output_root=tmp_path)


def test_succeeded_receipt_rejects_relative_output_ref(tmp_path: Path):
    verifier = tmp_path / "verifier.json"; qc = tmp_path / "technical-qc.json"
    verifier.write_bytes(b'{"status":"PASS"}\n'); qc.write_bytes(b'{"status":"PASS"}\n')
    record = valid_record(); record["status"] = "SUCCEEDED"
    digest = __import__("hashlib").sha256
    record["verifier"].update({"attempt_id": record["attempt_id"], "artifact_ref": str(verifier), "digest": digest(verifier.read_bytes()).hexdigest()})
    record["technical_qc"].update({"attempt_id": record["attempt_id"], "artifact_ref": str(qc), "digest": digest(qc.read_bytes()).hexdigest()})
    with pytest.raises(ValueError, match="output_ref"):
        RealPreviewReceipt.create(record)


def test_succeeded_receipt_requires_owner_authorized_output_root(tmp_path: Path):
    owner_root = tmp_path / "owner-output"; attacker_root = tmp_path / "attacker-output"
    owner_root.mkdir(); attacker_root.mkdir()
    verifier = owner_root / "verifier.json"; qc = owner_root / "technical-qc.json"; output = attacker_root / "preview.mp4"
    verifier.write_bytes(b'{"status":"PASS"}\n'); qc.write_bytes(b'{"status":"PASS"}\n'); output.write_bytes(b"preview")
    import hashlib
    record = valid_record(); record["status"] = "SUCCEEDED"
    record["preview"].update({"output_ref": str(output), "output_sha256": hashlib.sha256(b"preview").hexdigest(), "output_byte_count": 7})
    record["verifier"].update({"attempt_id": record["attempt_id"], "artifact_ref": str(verifier), "digest": hashlib.sha256(verifier.read_bytes()).hexdigest()})
    record["technical_qc"].update({"attempt_id": record["attempt_id"], "artifact_ref": str(qc), "digest": hashlib.sha256(qc.read_bytes()).hexdigest()})
    with pytest.raises(ValueError, match="authorized output root"):
        RealPreviewReceipt.create(record, authorized_output_root=owner_root)


@pytest.mark.parametrize("timebase", [{"num": 0, "den": 1000}, {"num": 1, "den": "1000"}, {"num": True, "den": 1000}])
def test_preview_receipt_rejects_malformed_timebase(timebase):
    record = valid_record()
    record["source"]["timebase"] = timebase
    with pytest.raises(ValueError, match="timebase"):
        RealPreviewReceipt.create(record)


@pytest.mark.parametrize("status", ["FAILED", "REFUSED"])
def test_failed_and_refused_receipts_remain_loadable_without_success_artifacts(tmp_path: Path, status: str):
    record = valid_record()
    record["status"] = status
    receipt = RealPreviewReceipt.create(record)
    path = save_real_preview_receipt(receipt, tmp_path / f"{status.lower()}.json")
    assert load_real_preview_receipt(path).record["status"] == status


# ---------------------------------------------------------------------------
# W9: lineage identity provenance binding.
#
# The receipt is the provenance artifact of the non-production preview chain.
# These contracts require it to persist the identity of the refinement/plan/
# attempt it consumed and to refuse a record whose persisted identity
# contradicts the plan artifacts it is checked against.  Every fixture below
# carries a measured ``source_bytes_sha256`` on its evidence artifact so the
# contract integrates with the concurrently tightened verifier.
# ---------------------------------------------------------------------------

def _lineage_chain(tmp_path: Path):
    """Build the sealed bundle -> ACCEPT -> REAL plan + preview authorization chain."""
    from tests.vip_fvs.unit.test_real_plan import _accept, _bundle
    from vip_fvs.human_decision import save_human_decision
    from vip_fvs.local_preview import PreviewAuthorization
    from vip_fvs.real_plan import build_real_edit_plan, load_real_plan, save_real_plan
    from vip_fvs.review_bundle import save_review_bundle

    tmp_path.mkdir(parents=True, exist_ok=True)
    bundle = _bundle()
    decision = _accept(bundle)
    artifacts = build_real_edit_plan(bundle, decision, plan_id="plan-lineage", plan_revision=1)
    bundle_path = save_review_bundle(bundle, tmp_path / "bundle.json")
    decision_path = save_human_decision(decision, tmp_path / "decision.json")
    plan_path = save_real_plan(artifacts, tmp_path / "plan.json")

    sealed_plan = load_real_plan(plan_path)
    refinement_id = sealed_plan.mapping.source_refinement_id
    refinement = sealed_plan.plan.pinned_refinements[refinement_id]

    out_root = tmp_path / "out"
    out_root.mkdir()
    output = out_root / "preview.mp4"
    output.write_bytes(b"non-production-preview-bytes")
    verifier_path = out_root / "verifier.json"
    qc_path = out_root / "technical-qc.json"
    verifier_path.write_bytes(b'{"status":"PASS"}\n')
    qc_path.write_bytes(b'{"status":"PASS"}\n')

    # The pinned refinement owns the measured source identity; the authorization,
    # the producer artifact and the receipt must all agree with it.
    pinned_source_sha = refinement.get("source_content_digest") or bundle.payload["source"]["source_sha256"]
    preview = SimpleNamespace(
        source_revision_id=refinement["source_revision_id"], source_sha256_before=pinned_source_sha,
        source_sha256_after=pinned_source_sha, source_byte_count_before=len(b"source-bytes"),
        source_byte_count_after=len(b"source-bytes"),
        selected_stream_index=refinement["selected_stream_index"],
        source_timebase_num=refinement["timebase"]["num"], source_timebase_den=refinement["timebase"]["den"],
        output_path=output, output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
        output_bytes=output.stat().st_size,
        source_start_pts=refinement["source_pts_interval"]["start"],
        source_end_pts=refinement["source_pts_interval"]["end"],
        ffprobe_tool={"sha256": "b" * 64}, ffmpeg_tool={"sha256": "c" * 64},
        ffprobe_argv=("ffprobe", str(output)), ffmpeg_argv=("ffmpeg", str(output)),
        producer_attempt_id="attempt-lineage:producer",
    )
    authorization = PreviewAuthorization(
        authorization_id="preview-lineage", policy_identity="policy:preview",
        scope="NON_PRODUCTION_PREVIEW", plan_digest=artifacts.plan_digest,
        source_revision_id=refinement["source_revision_id"], source_sha256=pinned_source_sha,
        placement_digest=artifacts.placement_digest, mapping_digest=artifacts.mapping_digest,
        output_root=out_root, ffprobe_tool_digest="b" * 64, ffmpeg_tool_digest="c" * 64,
        tool_config_digest="d" * 64,
        review_bundle_record_digest=bundle.record_digest,
        review_bundle_dependency_digest=bundle.dependency_digest,
        human_decision_digest=decision.record_digest,
        review_bundle_ref=str(bundle_path), decision_ref=str(decision_path),
    )
    return {
        "artifacts": artifacts, "authorization": authorization, "preview": preview,
        "plan_path": plan_path, "verifier_path": verifier_path, "qc_path": qc_path,
        "out_root": out_root, "refinement_id": refinement_id,
        "refinement_evidence_digest": refinement["evidence_digest"],
        "plan_revision": sealed_plan.plan.plan_revision,
        "producer_attempt_id": preview.producer_attempt_id,
        "attempt_id": "attempt-lineage",
    }


def _sealed_lineage_receipt(tmp_path: Path):
    """Return (record_without_record_digest, output root, expected identity, chain)."""
    chain = _lineage_chain(tmp_path)
    receipt = build_real_preview_receipt(
        plan_artifacts=chain["artifacts"], authorization=chain["authorization"],
        preview=chain["preview"], verifier={"status": "PASS"}, technical_qc={"status": "PASS"},
        run_id="run-lineage", attempt_id=chain["attempt_id"], plan_ref=str(chain["plan_path"]),
        verifier_ref=str(chain["verifier_path"]), technical_qc_ref=str(chain["qc_path"]),
    )
    record = receipt.to_record()
    record.pop("record_digest")
    expected = {
        "lifecycle.refinement_id": chain["refinement_id"],
        "lifecycle.refinement_evidence_digest": chain["refinement_evidence_digest"],
        "lifecycle.plan_revision": chain["plan_revision"],
        "preview.producer_attempt_id": chain["producer_attempt_id"],
    }
    return record, chain["out_root"], expected, chain


def test_builder_persists_refinement_plan_and_attempt_identity(tmp_path: Path):
    """RED 1: the built record carries the identity of the plan it consumed."""
    from vip_fvs.real_plan import load_real_plan

    record, _, expected, _ = _sealed_lineage_receipt(tmp_path)
    assert record["status"] == "SUCCEEDED"
    assert record["lifecycle"]["refinement_id"] == expected["lifecycle.refinement_id"]
    assert record["lifecycle"]["refinement_evidence_digest"] == expected["lifecycle.refinement_evidence_digest"]
    assert record["lifecycle"]["plan_revision"] == expected["lifecycle.plan_revision"]
    assert record["preview"]["producer_attempt_id"] == expected["preview.producer_attempt_id"]

    # ... and the persisted values equal the values in the plan/refinement consumed.
    pinned = load_real_plan(tmp_path / "plan.json")
    refinement_id = pinned.mapping.source_refinement_id
    refinement = pinned.plan.pinned_refinements[refinement_id]
    assert record["lifecycle"]["refinement_id"] == refinement_id
    assert record["lifecycle"]["refinement_evidence_digest"] == refinement["evidence_digest"]
    assert record["lifecycle"]["plan_revision"] == pinned.plan.plan_revision
    assert record["preview"]["producer_attempt_id"] == "attempt-lineage:producer"


@pytest.mark.parametrize("pointer, replacement", [
    ("lifecycle.refinement_id", "refinement-forged"),
    ("lifecycle.refinement_evidence_digest", "b" * 64),
    ("lifecycle.plan_revision", 7),
    ("preview.producer_attempt_id", "attempt-forged:producer"),
])
def test_lineage_identity_is_inside_the_record_digest_preimage(tmp_path: Path, pointer: str, replacement):
    """RED 2: altering any identity field changes the sealed record digest."""
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    baseline = RealPreviewReceipt.create(record, authorized_output_root=root).record_digest

    container, field = pointer.split(".")
    mutated = {**record, container: {**record[container], field: replacement}}
    assert mutated[container][field] == replacement, "mutation fixture must apply"
    changed = RealPreviewReceipt.create(mutated, authorized_output_root=root).record_digest
    assert changed != baseline, f"{pointer} is present but outside the digest preimage"


def test_create_refuses_lineage_identity_contradicting_the_plan(tmp_path: Path):
    """RED 3: a record whose persisted lineage contradicts the plan is refused."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    for pointer, replacement in (("lifecycle.refinement_id", "refinement-forged"),
                                 ("lifecycle.refinement_evidence_digest", "b" * 64),
                                 ("lifecycle.plan_revision", 7)):
        container, field = pointer.split(".")
        forged = {**record, container: {**record[container], field: replacement}}
        with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MISMATCH"):
            RealPreviewReceipt.create(forged, authorized_output_root=root, plan_artifacts=chain["artifacts"])


def test_create_refuses_stale_refinement_evidence_digest(tmp_path: Path):
    """RED 5 (negative control): stale/forged refinement evidence digest is refused."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    stale = {**record, "lifecycle": {**record["lifecycle"], "refinement_evidence_digest": "c" * 64}}
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MISMATCH"):
        RealPreviewReceipt.create(stale, authorized_output_root=root, plan_artifacts=chain["artifacts"])


@pytest.mark.parametrize("drop", ["lifecycle.refinement_id", "lifecycle.refinement_evidence_digest",
                                  "lifecycle.plan_revision", "preview.producer_attempt_id"])
def test_create_refuses_absent_lineage_identity_with_named_error(tmp_path: Path, drop: str):
    """RED 4a: a missing lineage identity fails closed with a named error."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    container, field = drop.split(".")
    pruned = {**record, container: {k: v for k, v in record[container].items() if k != field}}
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_REQUIRED"):
        RealPreviewReceipt.create(pruned, authorized_output_root=root, plan_artifacts=chain["artifacts"])


@pytest.mark.parametrize("pointer, replacement", [
    ("lifecycle.refinement_id", ""),
    ("lifecycle.refinement_evidence_digest", "not-a-digest"),
    ("lifecycle.plan_revision", 0),
    ("preview.producer_attempt_id", 17),
])
def test_create_refuses_malformed_lineage_identity_with_named_error(tmp_path: Path, pointer: str, replacement):
    """RED 4b: a malformed lineage identity fails closed with a named error."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    container, field = pointer.split(".")
    malformed = {**record, container: {**record[container], field: replacement}}
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MALFORMED"):
        RealPreviewReceipt.create(malformed, authorized_output_root=root, plan_artifacts=chain["artifacts"])


def test_lineage_identity_is_revalidated_on_load(tmp_path: Path):
    """RED 3b: load re-verifies the persisted lineage against the supplied plan."""
    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    receipt = RealPreviewReceipt.create(record, authorized_output_root=root, plan_artifacts=chain["artifacts"])
    path = save_real_preview_receipt(receipt, tmp_path / "receipt.json", authorized_output_root=root)
    loaded = load_real_preview_receipt(path, authorized_output_root=root, plan_artifacts=chain["artifacts"])
    assert loaded.record["lifecycle"]["refinement_id"] == record["lifecycle"]["refinement_id"]
    assert loaded.record["preview"]["producer_attempt_id"] == record["preview"]["producer_attempt_id"]

    sealed = json.loads(path.read_text())
    sealed["lifecycle"]["refinement_evidence_digest"] = "d" * 64
    forged = {key: value for key, value in sealed.items() if key != "record_digest"}
    # Re-seal the self-digest only; the lineage cross-check is deliberately not
    # applied here, because the forged record must be internally consistent
    # before load can be shown to refuse it.
    forged["record_digest"] = RealPreviewReceipt.create(
        forged, authorized_output_root=root).record_digest
    path.write_text(json.dumps(forged, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_MISMATCH"):
        load_real_preview_receipt(path, authorized_output_root=root, plan_artifacts=chain["artifacts"])


def test_builder_produced_record_schema_and_runtime_field_sets_agree(tmp_path: Path):
    """RED 4c: the schema agrees with a builder-produced record and its runtime field set."""
    from gate3.schema_subset import validate
    from vip_fvs import real_preview_receipt as module

    schema = json.loads(Path("schemas/vip_fvs/real_preview_receipt.v1.json").read_text())
    record, root, _, _ = _sealed_lineage_receipt(tmp_path)
    receipt = RealPreviewReceipt.create(record, authorized_output_root=root)
    assert validate(receipt.to_record(), schema) == []

    lifecycle = schema["$defs"]["digested_refs"]
    assert set(record["lifecycle"]) == set(lifecycle["required"])
    assert set(record["lifecycle"]) <= set(lifecycle["properties"])
    preview = schema["properties"]["preview"]
    assert set(record["preview"]) == set(preview["required"])
    assert set(record["preview"]) <= set(preview["properties"])

    # The schema declares the identity field set the runtime actually enforces.
    assert {"refinement_id", "refinement_evidence_digest", "plan_revision"} <= set(record["lifecycle"])
    assert "producer_attempt_id" in record["preview"]
    assert schema["$defs"]["digested_refs"]["properties"]["plan_revision"]["type"] == "integer"
    assert module._FORBIDDEN.isdisjoint(record["lifecycle"])
    assert module._FORBIDDEN.isdisjoint(record["preview"])


def test_create_refuses_plan_artifacts_without_lineage_identity(tmp_path: Path):
    """RED 4d: plan artifacts that cannot name their refinement fail closed."""
    from types import SimpleNamespace

    record, root, _, chain = _sealed_lineage_receipt(tmp_path)
    orphaned = SimpleNamespace(
        plan=SimpleNamespace(plan_revision=1, pinned_refinements={}),
        mapping=SimpleNamespace(source_refinement_id="refinement-unknown"),
    )
    with pytest.raises(ValueError, match="PREVIEW_LINEAGE_IDENTITY_REQUIRED:refinement_id"):
        RealPreviewReceipt.create(record, authorized_output_root=root, plan_artifacts=orphaned)

    # A caller-supplied artifact is not silently repaired from the record it is
    # supposed to validate; the persisted identity is still the authority.
    assert chain["artifacts"].mapping.source_refinement_id == record["lifecycle"]["refinement_id"]
