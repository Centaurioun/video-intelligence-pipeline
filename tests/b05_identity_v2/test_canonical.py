import importlib
import hashlib
import json

from b05_identity_v2.schema_validation import validate_instance

DOMAIN = {
    "subject": "h3-b05:subject-identity:v2",
    "trust": "h3-b05:trust-root-record:v2",
    "license": "h3-b05:license-disposition-record:v2",
    "final_identity": "h3-b05:admission-candidate-identity:v2",
    "processor_binding": "h3-b05:processor-binding:v1",
}
def _payloads():
    import importlib.util
    import sys
    from pathlib import Path
    from b05_identity_v2.canonical import canonical_json_bytes, record_digest
    from b05_identity_v2.types import PURPOSE
    test_dir=Path(__file__).parent
    sys.path.insert(0,str(test_dir))
    schema_module=importlib.import_module("test_schema_validation")
    def sample(name):
        schema=json.loads((Path(__file__).resolve().parents[2]/"schemas"/"b05-identity-processor-v2"/name).read_text())
        return schema_module._sample(schema)
    subject=sample("subject-identity.v2.json")
    subject["model_identity"]="synthetic/model"
    subject["immutable_revision"]="a"*40
    subject["raw_weights_content_sha256"]="2"*64
    subject["semantic_space"]["model_identity"]="synthetic/model"
    subject["semantic_space"]["frozen_revision"]="a"*40
    subject["semantic_space"]["weights_sha256"]="2"*64
    subject["semantic_space"]["text_preprocessing_contract"]="e\u0301 exact synthetic string"
    subject["space_id"]=hashlib.sha256(canonical_json_bytes(subject["semantic_space"])).hexdigest()
    subject_digest=record_digest("subject",subject)
    trust=sample("source-trust-root.v2.json")
    trust["schema"]="h3-b05-source-trust-root-record.v2"; trust["schema_version"]=2
    trust["purpose"]=PURPOSE; trust["subject_identity_sha256"]=subject_digest
    license=sample("license-disposition.v2.json")
    license["schema"]="h3-b05-license-disposition-record.v2"; license["purpose"]=PURPOSE; license["subject_identity_sha256"]=subject_digest
    trust_digest=record_digest("trust",trust); license_digest=record_digest("license",license)
    final={"schema":"b05-admission-candidate-identity.v2","subject_identity_sha256":subject_digest,"purpose":PURPOSE,"trust_root_record_sha256":trust_digest,"license_disposition_record_sha256":license_digest}
    processor_spec=importlib.util.spec_from_file_location("synthetic_processor_fixture",test_dir/"test_processor_binding.py")
    processor_module=importlib.util.module_from_spec(processor_spec); processor_spec.loader.exec_module(processor_module)
    processor=processor_module.payload()
    for kind,value,schema_id in [("subject",subject,"b05-candidate-subject.v2"),("trust",trust,"h3-b05-source-trust-root-record.v2"),("license",license,"h3-b05-license-disposition-record.v2"),("final_identity",final,"b05-admission-candidate-identity.v2"),("processor_binding",processor,"h3-b05-processor-binding.v1")]:
        assert validate_instance(value,schema_id).status=="VALID", kind
    return {"subject":subject,"trust":trust,"license":license,"final_identity":final,"processor_binding":processor}


PAYLOADS = _payloads()


def canonical_api():
    try:
        module = importlib.import_module("b05_identity_v2.canonical")
    except ModuleNotFoundError:
        assert False, "canonical digest helpers are not implemented"
    return module


def test_canonical_bytes_unicode_sorted_compact_no_lf():
    api = canonical_api()
    assert api.canonical_json_bytes({"z": "é", "a": [1, True, None]}) == '{"a":[1,true,null],"z":"é"}'.encode()
    assert not api.canonical_json_bytes({"a": 1}).endswith(b"\n")


def test_object_key_order_invariant_and_array_order_sensitive():
    api = canonical_api()
    assert api.canonical_json_bytes({"a": 1, "b": 2}) == api.canonical_json_bytes({"b": 2, "a": 1})
    assert api.canonical_json_bytes([1, 2]) != api.canonical_json_bytes([2, 1])


def test_boolean_is_not_integer_in_schema_validation():
    schema = json.loads(open("schemas/b05-identity-processor-v2/processor-binding.v1.json").read())
    value = {"schema_version":1,"schema":"h3-b05-processor-binding.v1","model_binding":{"model_identity":"x","immutable_revision":"x"},"asset_digest_refs":{"processor_digest":"a"*64,"image_preprocessing_digest":"b"*64},"processor_load_policy":{"local_files_only":True,"trust_remote_code":False},"classes":{k:"x" for k in ["configured_processor","runtime_processor","configured_image_processor","runtime_image_processor","configured_tokenizer","runtime_tokenizer"]},"tokenizer_contract":{},"image_contract":{},"feature_interface":{},"runtime_compatibility":{},"implementation_closure":{}}
    value["schema_version"] = True
    assert validate_instance(value, "h3-b05-processor-binding.v1").status == "INVALID"


def _assert_vector(kind):
    api = canonical_api()
    vectors = json.loads(open("docs/agent-runs/run-20261006-b05-identity-trust-authority-reconciliation/v2-golden-vectors.json").read())["vectors"]
    vector = vectors[kind]
    payload = PAYLOADS[kind]
    assert vector["typed_payload"] == payload
    assert vector["source_json_hex"] == vector["source_json_utf8"].encode("utf-8").hex()
    from b05_identity_v2.strict_json import parse_json_bytes
    assert parse_json_bytes(bytes.fromhex(vector["source_json_hex"])) == payload
    canonical = api.canonical_json_bytes(payload)
    domain = DOMAIN[kind].encode("ascii")
    preimage = domain + b"\x00" + canonical
    expected = hashlib.sha256(preimage).hexdigest()
    assert vector["domain"] == DOMAIN[kind]
    assert vector["canonical_utf8"] == canonical.decode()
    assert vector["canonical_hex"] == canonical.hex()
    assert vector["domain_hex"] == domain.hex()
    assert vector["preimage_hex"] == preimage.hex()
    assert vector["expected_sha256"] == expected
    assert api.domain_digest(DOMAIN[kind], payload) == expected
    assert api.record_digest(kind, payload) == expected
    return {"payload":payload,"canonical_utf8":canonical.decode(),"canonical_hex":canonical.hex(),"domain":DOMAIN[kind],"domain_hex":domain.hex(),"preimage_hex":preimage.hex(),"sha256":expected,"field_explanation":"Entire synthetic payload is included; no candidate-specific input."}


def test_subject_digest_vector(): _assert_vector("subject")
def test_trust_digest_vector(): _assert_vector("trust")
def test_license_digest_vector(): _assert_vector("license")
def test_final_identity_digest_vector(): _assert_vector("final_identity")
def test_processor_binding_digest_vector(): _assert_vector("processor_binding")


def test_subject_digest_repeatable():
    api=canonical_api(); value=PAYLOADS["subject"]
    assert api.record_digest("subject",value)==api.record_digest("subject",value)


def test_canonical_rejects_nonfinite_and_unknown_record_kind():
    api=canonical_api()
    import pytest
    with pytest.raises(ValueError): api.canonical_json_bytes({"number":float("inf")})
    with pytest.raises(ValueError): api.record_digest("unknown",{})
