from dataclasses import replace
import hashlib
import importlib
import math
import pytest

from b05_identity_v2.types import ArtifactInventoryEntry, ManifestComponent, ManifestRuntimeProjection


def api():
    try:
        return importlib.import_module("b05_identity_v2.processor_binding")
    except ModuleNotFoundError:
        assert False, "processor binding validator is not implemented"


def component(key, presence="ABSENT", **overrides):
    value = {"presence":presence,"package_identity":None,"exact_version":None,"distribution_build_identity":None,"manifest_runtime_revision":None,"implementation_digest":None,"closure_status":"NOT_APPLICABLE" if presence=="ABSENT" else "NOT_OBSERVED","artifact_inventory":[],"execution_evidence":None,"use_state":"NOT_USED" if presence=="ABSENT" else "NOT_OBSERVED","incomplete_reason":None}
    value.update(overrides)
    return value


def payload():
    names=["repository_adapter","preprocessing","normalization","transformers_processor","transformers_image_processor","transformers_tokenizer","tokenizers","sentencepiece","pillow","numpy","torch","torchvision"]
    return {"schema":"h3-b05-processor-binding.v1","schema_version":1,"model_binding":{"model_identity":"synthetic/model","immutable_revision":"r1"},"asset_digest_refs":{"processor_digest":"a"*64,"image_preprocessing_digest":"b"*64},"processor_load_policy":{"local_files_only":True,"trust_remote_code":False},"classes":{k:"Synthetic" for k in ["configured_processor","runtime_processor","configured_image_processor","runtime_image_processor","configured_tokenizer","runtime_tokenizer"]},"tokenizer_contract":{"backend":"python","model_max_length":None,"padding":False,"padding_side":"right","truncation":False,"max_length":None,"add_special_tokens":True,"stride":0,"is_split_into_words":False,"pad_to_multiple_of":None,"return_tensors":None,"return_token_type_ids":True,"return_attention_mask":True,"return_overflowing_tokens":False,"return_special_tokens_mask":False,"return_offsets_mapping":False,"return_length":False,"effective_defaults":{}},"image_contract":{"do_convert_rgb":False,"do_resize":False,"size":None,"resample":"NOT_APPLICABLE","default_to_square":False,"do_center_crop":False,"crop_size":None,"do_rescale":False,"rescale_factor":"NOT_APPLICABLE","do_normalize":False,"image_mean":"NOT_APPLICABLE","image_std":"NOT_APPLICABLE","do_pad":False,"pad_size":None,"input_data_format":None,"data_format":None,"disable_grouping":False,"return_tensors":None,"effective_defaults":{},"resample_vocabulary_status":"NOT_APPLICABLE"},"feature_interface":{"text_method":"text","text_input_keys":["text"],"image_method":"image","image_input_keys":["image"],"tensor_framework":"synthetic"},"runtime_compatibility":{"python":None,"transformers":"1.0","torch":None,"pillow":None,"tokenizers":None,"sentencepiece":None,"torchvision":None},"implementation_closure":{"components":{**{k:component(k) for k in names},"transformers_processor":component("transformers_processor","PRESENT",package_identity="transformers",exact_version="1.0",distribution_build_identity="wheel",manifest_runtime_revision="r",implementation_digest="d"*64,closure_status="NOT_OBSERVED",use_state="USED",incomplete_reason="authenticated execution evidence unavailable")},"manifest_runtime_projection":{"selected_component_id":"transformers_processor","name":"transformers","version":"1.0","revision":"r","implementation_digest":"d"*64}}}


def test_exact_v1_literal_and_integer_version():
    api_module=api(); value=payload()
    assert api_module.validate_processor_binding(value).status == "NOT_OBSERVED"
    value["schema_version"] = True
    assert api_module.validate_processor_binding(value).status == "FAIL"
    value=payload(); value["schema"]="h3-b05-processor-binding.v2"
    assert api_module.validate_processor_binding(value).status == "FAIL"


def test_component_absent_and_present_conditionals():
    api_module=api(); value=payload()
    assert api_module.validate_processor_binding(value).status == "NOT_OBSERVED"
    value["implementation_closure"]["components"]["torch"]=component("torch","PRESENT",package_identity="torch",exact_version="2",distribution_build_identity="wheel",manifest_runtime_revision=None,implementation_digest="d"*64,closure_status="NOT_OBSERVED",use_state="USED",incomplete_reason="authentication unavailable")
    assert api_module.validate_processor_binding(value).status in {"NOT_OBSERVED","FAIL"}


def test_fallback_incomplete_never_passes():
    api_module=api(); value=payload()
    value["implementation_closure"]["components"]["torch"]=component("torch","PRESENT",package_identity="torch",exact_version="2",distribution_build_identity="wheel",implementation_digest="d"*64,closure_status="EXACT_VERSION_FALLBACK_INCOMPLETE",use_state="USED",incomplete_reason="fallback")
    assert api_module.validate_processor_binding(value).status != "PASS"


def test_same_execution_envelope_must_match_component():
    api_module=api(); value=payload()
    c=component("torch","PRESENT",package_identity="torch",exact_version="2",distribution_build_identity="wheel",implementation_digest="d"*64,closure_status="NOT_OBSERVED",use_state="USED",incomplete_reason="authentication unavailable")
    c["execution_evidence"]={"schema":"b05-same-execution-evidence.v1","execution_id":"one","package_identity":"wrong","exact_version":"2","distribution_build_identity":"wheel","artifact_inventory_digest":"e"*64,"use_state":"USED","authenticator":{"scheme":"unknown","key_id":"unknown","signature":"AA"}}
    value["implementation_closure"]["components"]["torch"]=c
    assert api_module.validate_processor_binding(value).status == "FAIL"


def test_present_components_share_execution_id():
    api_module=api(); value=payload()
    empty_digest=hashlib.sha256(b"b05:artifact-inventory:v1\n[]").hexdigest()
    base=value["implementation_closure"]["components"]["transformers_processor"]
    base["execution_evidence"]={"schema":"b05-same-execution-evidence.v1","execution_id":"one","package_identity":"transformers","exact_version":"1.0","distribution_build_identity":"wheel","artifact_inventory_digest":empty_digest,"use_state":"USED","authenticator":{"scheme":"unknown","key_id":"unknown","signature":"AA"}}
    extra=component("torch","PRESENT",package_identity="torch",exact_version="2",distribution_build_identity="wheel",implementation_digest="f"*64,closure_status="NOT_OBSERVED",use_state="USED",incomplete_reason="authentication unavailable")
    envelope={"schema":"b05-same-execution-evidence.v1","execution_id":"two","package_identity":"torch","exact_version":"2","distribution_build_identity":"wheel","artifact_inventory_digest":empty_digest,"use_state":"USED","authenticator":{"scheme":"unknown","key_id":"unknown","signature":"AA"}}
    extra["execution_evidence"]=envelope
    value["implementation_closure"]["components"]["torch"]=extra
    assert api_module.validate_processor_binding(value).status == "FAIL"


def test_envelope_authentication_unavailable_is_not_observed():
    api_module=api()
    assert api_module.validate_processor_binding(payload()).status == "NOT_OBSERVED"


def test_artifact_inventory_digest_domain_formula():
    api_module=api(); entries=[ArtifactInventoryEntry("b.bin",2,"b"*64),ArtifactInventoryEntry("a.bin",1,"a"*64)]
    result=api_module.compute_artifact_inventory_digest(entries)
    reordered=api_module.compute_artifact_inventory_digest(list(reversed(entries)))
    assert result == reordered and len(result)==64
    from b05_identity_v2.canonical import canonical_json_bytes
    import hashlib
    payload=[{"relative_path":"a.bin","byte_size":1,"sha256":"a"*64},{"relative_path":"b.bin","byte_size":2,"sha256":"b"*64}]
    assert result == hashlib.sha256(b"b05:artifact-inventory:v1\n"+canonical_json_bytes(payload)).hexdigest()


def test_manifest_mapping_selects_matching_component_id():
    api_module=api(); items=[ManifestComponent("a","name","1","r1","c"*64)]
    projection=ManifestRuntimeProjection("a","name","1","r1","c"*64)
    assert api_module.map_manifest_runtime_component(items,projection)==items[0]


def test_manifest_mapping_rejects_unknown_component_id():
    api_module=api(); items=[ManifestComponent("a","name","1","r1","c"*64)]
    with pytest.raises(ValueError): api_module.map_manifest_runtime_component(items,ManifestRuntimeProjection("b","name","1","r1","c"*64))


def test_manifest_mapping_rejects_duplicate_component_ids():
    api_module=api(); item=ManifestComponent("a","name","1","r1","c"*64)
    with pytest.raises(ValueError): api_module.map_manifest_runtime_component([item,item],ManifestRuntimeProjection("a","name","1","r1","c"*64))


def test_manifest_mapping_distinguishes_equal_fields_by_component_id():
    api_module=api(); a=ManifestComponent("a","same","1","r1","c"*64); b=ManifestComponent("b","same","1","r1","c"*64)
    assert api_module.map_manifest_runtime_component([a,b],ManifestRuntimeProjection("b","same","1","r1","c"*64))==b


def test_manifest_revision_is_not_model_revision():
    api_module=api(); a=ManifestComponent("a","name","1","manifest-r","c"*64)
    with pytest.raises(ValueError): api_module.map_manifest_runtime_component([a],ManifestRuntimeProjection("a","name","1","model-r","c"*64))


def test_enabled_resize_unresolved_refuses():
    api_module=api(); value=payload(); value["image_contract"].update(do_resize=True,size={"height":224,"width":224},resample="BICUBIC",resample_vocabulary_status="UNRESOLVED")
    assert api_module.validate_processor_binding(value).status == "FAIL"


def test_disabled_rescale_and_padding_null_rules():
    api_module=api(); value=payload(); value["image_contract"]["rescale_factor"]=1.0
    assert api_module.validate_processor_binding(value).status == "FAIL"
    value=payload(); value["tokenizer_contract"]["pad_to_multiple_of"]=8; value["tokenizer_contract"]["padding"]=False
    assert api_module.validate_processor_binding(value).status == "FAIL"


def test_runtime_compatibility_versions_match_components():
    api_module=api(); value=payload(); value["runtime_compatibility"]["python"]="3.14"
    assert api_module.validate_processor_binding(value).status == "FAIL"


def test_manifest_mapping_rejects_tuple_mismatch():
    api_module=api(); item=ManifestComponent("selected","component","1","manifest-r","c"*64)
    projection=ManifestRuntimeProjection("selected","component","2","manifest-r","c"*64)
    with pytest.raises(ValueError): api_module.map_manifest_runtime_component([item],projection)


def test_present_component_runtime_compatibility_mismatch():
    api_module=api(); value=payload(); value["runtime_compatibility"]["transformers"]="2.0"
    assert api_module.validate_processor_binding(value).status=="FAIL"


def test_execution_envelope_inventory_digest_mismatch():
    api_module=api(); value=payload(); component=value["implementation_closure"]["components"]["transformers_processor"]
    component["execution_evidence"]={"schema":"b05-same-execution-evidence.v1","execution_id":"synthetic-execution","package_identity":"transformers","exact_version":"1.0","distribution_build_identity":"wheel","artifact_inventory_digest":"e"*64,"use_state":"USED","authenticator":{"scheme":"synthetic","key_id":"test","signature":"AA"}}
    assert api_module.validate_processor_binding(value).status=="FAIL"
