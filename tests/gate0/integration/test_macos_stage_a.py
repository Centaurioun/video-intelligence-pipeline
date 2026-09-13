import json
from gate0.feasibility.macos_stage_a import compare_stage_a_receipts

def test_receipt_comparison_ignores_timing():
    a={"runtime_identity":{"x":1},"model":{},"processor_digest":"p","preprocessing_digest":"q","image":{},"text":{},"synthetic_input":{},"ffmpeg":{},"pts_oracle":{},"resources":{"wall_seconds":1}}
    b=json.loads(json.dumps(a)); b["resources"]["wall_seconds"]=9
    assert compare_stage_a_receipts(a,b)==(True,None)

def test_receipt_comparison_reports_first_identity_difference():
    a={"runtime_identity":1}; b={"runtime_identity":2}
    assert compare_stage_a_receipts(a,b)==(False,"runtime_identity")
