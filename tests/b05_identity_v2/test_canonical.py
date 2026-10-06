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
PAYLOADS = {
    "subject": {"schema":"b05-candidate-subject.v2","model_identity":"synthetic/model","immutable_revision":"a"*40,"manifest_v2_digest":"1"*64,"raw_weights_content_sha256":"2"*64,"semantic_weight_identity_sha256":"2"*64,"processor_binding_digest":"3"*64,"image_preprocessing_digest":"4"*64,"semantic_space":{"model_identity":"synthetic/model","frozen_revision":"a"*40,"weights_sha256":"2"*64,"processor_digest":"5"*64,"image_preprocessing_digest":"4"*64,"text_preprocessing_contract":"nfc? no; keep exact","embedding_dim":3,"dtype":"float32","normalization":"l2"},"space_id":"6"*64,"role_assignment":{"runtime_weight":["weights.bin"],"runtime_processor_tokenizer_asset":["processor.json"],"auxiliary_evidence":[]},"full_release_manifest_digest":"7"*64},
    "trust": {"schema":"h3-b05-source-trust-root-record.v2","schema_version":2,"purpose":"LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION","subject_identity_sha256":"8"*64,"trust_model":"synthetic","record_id":"trust:synthetic"},
    "license": {"schema":"h3-b05-license-disposition-record.v2","purpose":"LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION","subject_identity_sha256":"8"*64,"record_id":"license:synthetic","candidate":{"model_identity":"synthetic/model","immutable_revision":"a"*40}},
    "final_identity": {"schema":"b05-admission-candidate-identity.v2","subject_identity_sha256":"8"*64,"purpose":"LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION","trust_root_record_sha256":"9"*64,"license_disposition_record_sha256":"a"*64},
    "processor_binding": {"schema":"h3-b05-processor-binding.v1","schema_version":1,"model_binding":{"model_identity":"synthetic/model","immutable_revision":"a"*40}},
}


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
    canonical = api.canonical_json_bytes(payload)
    domain = DOMAIN[kind].encode("ascii")
    preimage = domain + b"\x00" + canonical
    expected = hashlib.sha256(preimage).hexdigest()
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
