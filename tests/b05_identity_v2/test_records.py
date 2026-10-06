import hashlib
import importlib
import json
import sys
from pathlib import Path

import pytest
from b05_identity_v2.canonical import canonical_json_bytes, record_digest
from b05_identity_v2.schema_validation import validate_instance
from b05_identity_v2.types import PURPOSE

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(Path(__file__).parent))
from test_schema_validation import _sample


def api():
    try: return importlib.import_module("b05_identity_v2.records")
    except ModuleNotFoundError: assert False, "identity record graph is not implemented"


def subject():
    schema=json.loads((ROOT/"schemas/b05-identity-processor-v2/subject-identity.v2.json").read_text())
    value=_sample(schema); value["raw_weights_content_sha256"]="2"*64; value["semantic_space"]["weights_sha256"]="2"*64
    value["semantic_space"]["frozen_revision"]=value["immutable_revision"]
    value["role_assignment"]["runtime_weight"]=["synthetic.bin"]
    value["space_id"]=hashlib.sha256(canonical_json_bytes(value["semantic_space"])).hexdigest()
    return value


def records(subject_digest):
    trust_schema=json.loads((ROOT/"schemas/b05-identity-processor-v2/source-trust-root.v2.json").read_text())
    trust=_sample(trust_schema); trust["subject_identity_sha256"]=subject_digest; trust["purpose"]=PURPOSE
    license_schema=json.loads((ROOT/"schemas/b05-identity-processor-v2/license-disposition.v2.json").read_text())
    license=_sample(license_schema); license["subject_identity_sha256"]=subject_digest; license["purpose"]=PURPOSE
    return trust,license


def final_fixture():
    api_module=api(); sr=api_module.build_subject_identity(subject()); assert sr.status=="VALID"
    trust,license=records(sr.subject_identity_sha256)
    fr=api_module.build_final_identity(sr.subject_identity_sha256,PURPOSE,trust,license)
    assert fr.status=="VALID"
    return fr.record,trust,license


def test_space_id_recomputed():
    assert api().build_subject_identity(subject()).status=="VALID"


def test_space_id_mismatch_refuses():
    value=subject(); value["space_id"]="0"*64
    assert api().build_subject_identity(value).status=="REFUSED"


@pytest.mark.parametrize("field,value",[("model_identity","other-model"),("frozen_revision","other-revision"),("image_preprocessing_digest","f"*64),("processor_digest","f"*64)])
def test_semantic_space_subject_edges_must_match(field,value):
    value_payload=subject(); value_payload["semantic_space"][field]=value
    value_payload["space_id"]=hashlib.sha256(canonical_json_bytes(value_payload["semantic_space"])).hexdigest()
    assert api().build_subject_identity(value_payload).status=="REFUSED"


def test_final_identity_has_exact_five_fields():
    result,_,_=final_fixture()
    assert set(result.record)=={"schema","subject_identity_sha256","purpose","trust_root_record_sha256","license_disposition_record_sha256"}


def test_trust_and_license_bind_subject_and_purpose():
    fr,trust,license=final_fixture(); trust["purpose"]="OTHER"
    assert api().build_final_identity(fr.subject_identity_sha256,PURPOSE,trust,license).status=="REFUSED"


def test_records_exclude_embedded_owner_and_final_identity():
    fr,trust,license=final_fixture(); trust["candidate_identity_sha256"]="a"*64
    assert validate_instance(trust,"h3-b05-source-trust-root-record.v2").status=="INVALID"
    license["owner_disposition"]={}
    assert validate_instance(license,"h3-b05-license-disposition-record.v2").status=="INVALID"


def test_attestation_binds_identity_and_license():
    api_module=api(); fr,_,license=final_fixture()
    schema=json.loads((ROOT/"schemas/b05-identity-processor-v2/owner-attestation.v2.json").read_text())
    item=_sample(schema); item["candidate_identity_sha256"]=fr.candidate_identity_sha256; item["purpose"]=PURPOSE; item["license_disposition_record_sha256"]=fr.license_disposition_record_sha256
    assert api_module.validate_owner_attestation(item,fr,fr.license_disposition_record_sha256)
    item["candidate_identity_sha256"]="f"*64
    assert not api_module.validate_owner_attestation(item,fr,fr.license_disposition_record_sha256)


def test_changed_bytes_create_successor_digest():
    _,trust,_=final_fixture(); before=record_digest("trust",trust); successor=dict(trust); successor["decision_id"]="synthetic-successor"
    assert record_digest("trust",successor)!=before


def test_changed_purpose_changes_final_identity():
    payload={"schema":"b05-admission-candidate-identity.v2","subject_identity_sha256":"a"*64,"purpose":PURPOSE,"trust_root_record_sha256":"b"*64,"license_disposition_record_sha256":"c"*64}
    changed=dict(payload,purpose="OTHER")
    assert record_digest("final_identity",payload)!=record_digest("final_identity",changed)
    assert validate_instance(changed,"b05-admission-candidate-identity.v2").status=="INVALID"


def test_gate_set_requires_four_independent_gates():
    fr,_,_=final_fixture(); api_module=api()
    assert api_module.validate_gate_set([],fr).status=="INVALID"


def _gates(fr):
    checks={"PROCESSOR_BINDING":["subject_processor_binding_digest_matches","manifest_runtime_projection_single_exact_match","all_present_components_closure_complete","all_present_components_authenticated_same_execution","runtime_compatibility_sources_exact","effective_defaults_complete_and_unambiguous","single_raw_semantic_weight","resize_semantics_admissible","semantic_space_recomputed_and_matches"],"MANIFEST_V2":["manifest_schema_supported","release_inventory_closed","role_assignment_exact","file_set_digest_valid","publication_integrity_valid","runtime_component_mapping_available"],"SOURCE_TRUST":["trust_record_schema_supported","subject_and_purpose_match","trust_evidence_complete_for_policy","authority_and_review_state_valid","revocation_state_clear","trust_record_digest_valid"],"LICENSE_USE":["license_record_schema_supported","subject_and_purpose_match","known_restrictions_permit_exact_use","required_notices_fulfilled","training_data_rule_satisfied","authority_boundary_valid","license_record_digest_valid","owner_attestation_valid_and_approved"]}
    return [{"schema":"b05-admission-gate-result.v2","gate_id":k,"status":"PASS","candidate_identity_sha256":fr.candidate_identity_sha256,"purpose":PURPOSE,"evidence_record_sha256":"d"*64,"checks":{c:True for c in vals},"evaluated_at_utc":"2026-01-01T00:00:00Z"} for k,vals in checks.items()]


def test_aggregation_requires_valid_edges():
    fr,_,_=final_fixture(); api_module=api(); gates=api_module.validate_gate_set(_gates(fr),fr)
    assert gates.status=="VALID"
    assert api_module.aggregate_admission(fr,gates,{}).status=="NOT_ADMITTED"


def test_admitted_requires_all_gates_and_approved_attestation():
    fr,_,_=final_fixture(); api_module=api(); gates=api_module.validate_gate_set(_gates(fr),fr)
    schema=json.loads((ROOT/"schemas/b05-identity-processor-v2/owner-attestation.v2.json").read_text())
    attestation=_sample(schema); attestation["candidate_identity_sha256"]=fr.candidate_identity_sha256; attestation["purpose"]=PURPOSE; attestation["license_disposition_record_sha256"]=fr.license_disposition_record_sha256
    assert api_module.aggregate_admission(fr,gates,attestation).status=="ADMITTED"


@pytest.mark.parametrize("mutation",["empty","missing","duplicate","wrong_identity","forged_digest","malformed","errors"])
def test_aggregation_revalidates_gate_set_contents_and_edges(mutation):
    fr,_,_=final_fixture(); api_module=api(); valid=api_module.validate_gate_set(_gates(fr),fr)
    schema=json.loads((ROOT/"schemas/b05-identity-processor-v2/owner-attestation.v2.json").read_text())
    attestation=_sample(schema); attestation["candidate_identity_sha256"]=fr.candidate_identity_sha256; attestation["purpose"]=PURPOSE; attestation["license_disposition_record_sha256"]=fr.license_disposition_record_sha256
    if mutation=="empty": forged=api_module.GateSetResult("VALID",(),{})
    elif mutation=="missing": forged=api_module.GateSetResult("VALID",valid.results[:-1],dict(valid.digests))
    elif mutation=="duplicate": forged=api_module.GateSetResult("VALID",valid.results+(valid.results[0],),dict(valid.digests))
    elif mutation=="wrong_identity":
        changed=[dict(g) for g in valid.results]; changed[0]["candidate_identity_sha256"]="f"*64
        forged=api_module.GateSetResult("VALID",tuple(changed),dict(valid.digests))
    elif mutation=="malformed": forged=api_module.GateSetResult("VALID",("not-a-gate-record",)+valid.results[1:],dict(valid.digests))
    elif mutation=="errors": forged=api_module.GateSetResult("VALID",valid.results,dict(valid.digests),("VALIDATION_ERROR",))
    else: forged=api_module.GateSetResult("VALID",valid.results,{k:"0"*64 for k in valid.digests})
    assert api_module.aggregate_admission(fr,forged,attestation).status=="NOT_ADMITTED"


def test_gate_pass_rejects_false_required_check():
    fr,_,_=final_fixture(); gates=_gates(fr); gates[0]["checks"][next(iter(gates[0]["checks"]))]=False
    assert api().validate_gate_set(gates,fr).status=="INVALID"


def test_gate_pass_rejects_unobserved_required_check():
    fr,_,_=final_fixture(); gates=_gates(fr); gates[0]["checks"][next(iter(gates[0]["checks"]))]=None
    assert api().validate_gate_set(gates,fr).status=="INVALID"


@pytest.mark.parametrize("gate_id,expected",[("PROCESSOR_BINDING",9),("MANIFEST_V2",6),("SOURCE_TRUST",6),("LICENSE_USE",8)])
def test_gate_check_key_sets(gate_id,expected):
    fr,_,_=final_fixture(); gates=_gates(fr); item=next(g for g in gates if g["gate_id"]==gate_id)
    assert len(item["checks"])==expected
    assert validate_instance(item,"b05-admission-gate-result.v2").status=="VALID"


def test_identity_bound_failed_gate_aggregates_not_admitted():
    fr,_,_=final_fixture(); api_module=api(); gates=_gates(fr); gates[0]["status"]="NOT_OBSERVED"
    result=api_module.aggregate_admission(fr,api_module.validate_gate_set(gates,fr),{})
    assert result.status=="NOT_ADMITTED" and result.candidate_identity_sha256==fr.candidate_identity_sha256


def test_v1_source_artifacts_unchanged():
    import subprocess
    import hashlib
    repo=Path("/Users/yusuf/Repos/video-intelligence-pipeline")
    sources=[
      ("cab6a51e9018330012c77d495ddcc9b0955a9e8f","docs/decisions/2026-10-05-h3-b05-local-synthetic-model-trust-license-owner-decision.md","6fcc85bf20f07fdde2026032fdb088b63f3ee731f691ebdd79cfc6c28eb628c1"),
      ("cab6a51e9018330012c77d495ddcc9b0955a9e8f","docs/agent-runs/run-20261005-h3-b05-trust-license-t1-policy-contract/contract-map.json","467c4b9e6474ff6a4aa153b0e1c8e739009febc592f0a4ba1b102e788ce16c6d"),
      ("007049681d9fb24133f9a1d8bd626eef58829053","docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root.schema.json","0ca8b806c7ed572b36d7b1bd56d10dd818825107c921c94f3da11695f78b1553"),
      ("007049681d9fb24133f9a1d8bd626eef58829053","docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root-record.json","d6199b8235854ffd48f9d04d359d300697d4ff3cc22c31be07cce49808d77137"),
      ("67a0a405c436395f9d38e767479d8b8bce3044e2","docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition.schema.json","61fa2a847229d2441430f245b5114f62c45190bbfffa0ac701e21ee69a8d46df"),
      ("67a0a405c436395f9d38e767479d8b8bce3044e2","docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition-record.json","0d56d25b81786e7617ad01e66fe56f0863fcf9d3a937a8e913997b2fc835b001"),
    ]
    for commit,path,expected in sources:
        raw=subprocess.run(["git","-C",str(repo),"show",f"{commit}:{path}"],capture_output=True,check=True).stdout
        assert hashlib.sha256(raw).hexdigest()==expected
    changed=subprocess.run(["git","diff","--name-only","fca324988f201e04ea3c768ac16c4a7864084f17","--","docs/decisions/2026-10-05-h3-b05-local-synthetic-model-trust-license-owner-decision.md","docs/agent-runs/run-20261005-h3-b05-trust-license-t1-policy-contract/contract-map.json","docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root.schema.json","docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/source-trust-root-record.json","docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition.schema.json","docs/agent-runs/run-20261005-h3-b05-trust-license-implementation/license-disposition-record.json"],cwd=str(Path(__file__).resolve().parents[2]),capture_output=True,check=True,text=True)
    assert changed.stdout==""


def _assert_gate_keys(gate_id):
    fr,_,_=final_fixture(); value=next(g for g in _gates(fr) if g["gate_id"]==gate_id)
    assert api().validate_gate_set([value]+[g for g in _gates(fr) if g["gate_id"]!=gate_id],fr).status=="VALID"


def test_processor_binding_gate_requires_exact_check_keys(): _assert_gate_keys("PROCESSOR_BINDING")
def test_manifest_v2_gate_requires_exact_check_keys(): _assert_gate_keys("MANIFEST_V2")
def test_source_trust_gate_requires_exact_check_keys(): _assert_gate_keys("SOURCE_TRUST")
def test_license_use_gate_requires_exact_check_keys(): _assert_gate_keys("LICENSE_USE")


def test_subject_requires_single_raw_weight():
    value=subject(); value["role_assignment"]["runtime_weight"]=[]
    assert api().build_subject_identity(value).status=="REFUSED"


def test_gate_rejects_duplicate_gate_ids():
    fr,_,_=final_fixture(); gates=_gates(fr); gates[-1]=dict(gates[0])
    assert api().validate_gate_set(gates,fr).status=="INVALID"


def test_gate_rejects_mismatched_identity():
    fr,_,_=final_fixture(); gates=_gates(fr); gates[0]["candidate_identity_sha256"]="f"*64
    assert api().validate_gate_set(gates,fr).status=="INVALID"
