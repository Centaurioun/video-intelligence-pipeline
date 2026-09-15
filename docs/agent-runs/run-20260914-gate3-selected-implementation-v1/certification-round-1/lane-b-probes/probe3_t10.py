"""Attack 3: T10 exactness false-GREEN.

Authority R-06.d (root ruling, BINDING on FR-04):
    measured = sum_i | d_i * scale_den - scale_num |   over consecutive sample deltas d_i
    exact  <=> measured == 0 and declared residual == 0.

Two shapes whose measured residual is NON-zero under R-06.d but which the
implementation classifies `exact` and binding-eligible.
"""
import json
from gate3.mapping import MappingArtifact, HOP_SOURCE_PTS_TO_FRAME, validate_hop

def r06d_residual(sample, sn, sd):
    return sum(abs(d * sd - sn) for d in (b - a for a, b in zip(sample, sample[1:])))

SHAPES = [
    # (label, method, params, validated_sample)
    ("A scale_num=2/1 over unit-spaced sample", "affine",
     {"offset": 0, "scale_num": 2, "scale_den": 1}, (0, 1, 2)),
    ("B scale_num=1/2 over even-spaced sample (code's own docstring says non-integral scale ineligible)",
     "affine", {"offset": 0, "scale_num": 1, "scale_den": 2}, (0, 2, 4)),
]

out = []
for label, method, params, sample in SHAPES:
    m = MappingArtifact(
        mapping_id="m-attack", artifact_type="mapping_artifact", digest="d" * 64,
        parents=("p",), retention="RETAIN", availability="AVAILABLE",
        hop=HOP_SOURCE_PTS_TO_FRAME, method=method, params=params,
        validated_sample=sample, residual=0, producer_attempt_id="att",
    )
    rec = m.to_record()
    measured = r06d_residual(sample, params["scale_num"], params["scale_den"])
    out.append({
        "shape": label,
        "computed_exactness": rec["exactness"],
        "may_support_binding": m.may_support_binding(),
        "validate_hop": validate_hop(m),
        "R06d_measured_residual": measured,
        "R06d_required_status": "exact" if measured == 0 else "unverified (declared 0 < measured)",
        "FALSE_GREEN": rec["exactness"] == "exact" and measured != 0,
    })
print(json.dumps(out, indent=2))
