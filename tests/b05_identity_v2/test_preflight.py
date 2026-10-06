import importlib
from b05_identity_v2.types import PURPOSE


def api():
    try:return importlib.import_module("b05_identity_v2.preflight")
    except ModuleNotFoundError: assert False,"preflight result contract is not implemented"


def test_pre_identity_refusal_has_exact_five_keys():
    value=api().refuse_pre_identity("IDENTITY","REQUIRED_EVIDENCE_NOT_OBSERVED",{"reason":"subject input absent"})
    assert set(value)=={"schema","status","stage","refusal_code","details"}
    assert value["status"]=="REFUSED"


def test_t4_missing_manifest_is_pre_identity_refusal():
    result=api().preflight_t4(None)
    assert result["status"]=="REFUSED" and result["refusal_code"]=="REQUIRED_EVIDENCE_NOT_OBSERVED"
    assert "candidate_identity_sha256" not in result


def test_t5_pre_identity_refusal_is_not_request():
    refusal=api().refuse_pre_identity("IDENTITY","REQUIRED_EVIDENCE_NOT_OBSERVED",{"reason":"missing subject"})
    assert api().preflight_t5(refusal)==refusal


def test_t5_preflight_never_dispatches():
    request={"schema":"b05-admission-request.v2","candidate_identity_sha256":"a"*64,"purpose":PURPOSE,"owner_attestation_sha256":"b"*64,"gate_result_digests":{"PROCESSOR_BINDING":"c"*64,"MANIFEST_V2":"c"*64,"SOURCE_TRUST":"c"*64,"LICENSE_USE":"c"*64}}
    result=api().preflight_t5(request)
    assert result.status=="NOT_ADMITTED" and result.candidate_identity_sha256==request["candidate_identity_sha256"]
    assert not result.dispatch_performed and not hasattr(result,"dispatcher") and not hasattr(result,"refusal")


def test_identity_bound_not_admitted_retains_candidate_identity():
    request={"schema":"b05-admission-request.v2","candidate_identity_sha256":"d"*64,"purpose":PURPOSE,"owner_attestation_sha256":"b"*64,"gate_result_digests":{"PROCESSOR_BINDING":"c"*64,"MANIFEST_V2":"c"*64,"SOURCE_TRUST":"c"*64,"LICENSE_USE":"c"*64}}
    result=api().preflight_t5(request)
    assert result.status=="NOT_ADMITTED" and result.candidate_identity_sha256=="d"*64
