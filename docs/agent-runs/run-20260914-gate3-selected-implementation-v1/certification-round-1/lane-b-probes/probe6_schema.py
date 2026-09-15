"""Attack 6: schema-subset admissions Appendix A should reject.
"""
import json, pathlib
from gate3.schema_subset import validate

ROOT = pathlib.Path("/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/"
                    "lanes/C-B-adversarial-falsegreen")
def schema(name): return json.loads((ROOT / "schemas/gate3" / f"{name}.json").read_text())

results = {}
mapping = schema("mapping_artifact")
base_map = {"mapping_id": "m1", "artifact_type": "mapping_artifact", "digest": "d",
            "parents": ["p1"], "producer_attempt_id": "a", "retention": "RETAIN",
            "availability": "AVAILABLE", "hop": "source_pts_to_frame", "method": "identity",
            "mapping_form": "affine", "validated_sample": [0, 1], "residual": 0,
            "reconstruction": False}

# (a) Appendix A.8 parents minItems:1, JSON array empty.
results["a_parents_empty_list"] = validate({**base_map, "parents": []}, mapping)
# (b) same violation as a Python tuple (R-13 frozen-record container): isinstance(inst,list) fails.
results["b_parents_empty_tuple"] = validate({**base_map, "parents": ()}, mapping)
# (c) items type check also skipped for tuples: non-string parents admitted.
results["c_parents_tuple_of_ints"] = validate({**base_map, "parents": (1, 2)}, mapping)

# (d) JSON Schema const/enum equality: 0 is not `false`, but Python says 0 != False is False.
ingress = schema("ingress_candidate")
base_ing = {"assertion_id": "a1", "source_revision_id": "rev1", "interval_id": "iv1",
            "stream_index": 0, "time_domain": "source_pts", "origin_description": "x", "start": 0,
            "end": 50, "endpoint_semantics": "half_open", "evidence_assertion_refs": [],
            "producer_attempt_id": "att", "evidence_class": "MEASURED",
            "producer_kind": "deterministic_tool", "invocation_ref": "inv", "precision": "source-pts",
            "uncertainty": "u", "assertion_status": "ACTIVE", "refinement_eligibility": "ELIGIBLE",
            "observation_group_key": "g", "binding_eligible": False,
            "time_base_or_rate": {"num": 1, "den": 25}}
results["d_binding_eligible_false_ok"] = validate(base_ing, ingress)
results["d_binding_eligible_int_0"] = validate({**base_ing, "binding_eligible": 0}, ingress)
fixture = schema("fixture_attestation")
base_fx = {"fixture_id": "f", "fixture_scope": "SYNTHETIC_FIXTURE", "principal_kind": "SYNTHETIC_HUMAN",
           "production_eligible": False, "real_authority_eligible": False,
           "generated_from_recipe_ref": "r", "recipe_digest": "d", "oracle_refs": [],
           "NOT_OBSERVED": []}
results["e_production_eligible_int_0"] = validate({**base_fx, "production_eligible": 0,
                                                   "real_authority_eligible": 0}, fixture)
print(json.dumps(results, indent=2))
