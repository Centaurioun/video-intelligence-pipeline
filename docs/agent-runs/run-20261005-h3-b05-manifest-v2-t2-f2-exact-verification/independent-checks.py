"""Independent stdlib digest and refusal checks for exact F2; synthetic inputs only."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "experiments"))
sys.path.insert(0, str(ROOT / "experiments" / "persistent_local_index" / "tests"))
import test_model_release_manifest as fixtures
from persistent_local_index import model_release_manifest as parser
from persistent_local_index.model_space import SemanticSpace, semantic_space_id, canonical_json

H = lambda b: hashlib.sha256(b).hexdigest()
C = lambda obj: json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def vector(name, got, expected):
    print(f"{name}: {'PASS' if got == expected else 'FAIL'} got={got} expected={expected}")
    if got != expected:
        raise SystemExit(1)

raw = b"synthetic model bytes"
raw_digest = H(raw)
vector("synthetic raw bytes", raw_digest, "daa8eac9dcb9959a436b35d5dedd9a516690af96a3db00ca8125c52ef9652358")
one_weight = [{"relative_path":"model.safetensors", "byte_size":1, "sha256":"a"*64}]
weight_projection = [{k:r[k] for k in ("relative_path","byte_size","sha256")} for r in sorted(one_weight,key=lambda x:x["relative_path"].encode())]
vector("one-file weight-set", H(C(weight_projection)), "4fc4c9e6c77a783dba9006509b85cadf7adcb0af3aa230965c9359f3120d2aad")
one_role = [{"relative_path":"model.safetensors", "role":"runtime_weight"}]
vector("role assignment", H(C(one_role)), "d17a7837daaae787a0e95fecfcb51a88278f5c912bfa47f3162d976b0c6ac2d5")
one_set = [{"relative_path":"model.safetensors", "role":"runtime_weight", "byte_size":1, "sha256":"a"*64}]
vector("one-file source/release set", H(C(one_set)), "7ca72229a796243c3c3ed96fff9b3c8221f8b0e1305bf4f95702b75c27b8ee9a")
multi = [
 {"relative_path":"z.bin","role":"auxiliary_evidence","byte_size":2,"sha256":"b"*64},
 {"relative_path":"a.bin","role":"runtime_weight","byte_size":1,"sha256":"a"*64},
]
vector("sorted multi-record source set", H(C(sorted(multi,key=lambda x:x["relative_path"].encode()))), "7956014d63dfd4696d72903f6d0fde35e71e88a229a8c6db4d961aac1c4a6982")
payload = fixtures._valid_v2_payload()
full_projection = dict(payload)
full_projection.pop("full_release_manifest_digest")
vector("full manifest, omit one self field", H(C(full_projection)), "c5b7a3ec9e123d696c5f38d6aeca28f19d8e1b9b0ece838fff284b78552fdd45")
changed = dict(full_projection, publication_generation=2)
vector("generation-change full manifest", H(C(changed)), "71710feda06787d815b096a9ab5579409f687ecfee1343446dca3ccab3143e6e")
historical_raw = "2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8"
historical_set = H(C([{"relative_path":"model.safetensors","byte_size":123,"sha256":historical_raw}]))
vector("historical raw one-file digest", historical_raw, "2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8")
print(f"historical raw distinct from weight-set: {'PASS' if historical_set != historical_raw else 'FAIL'} set={historical_set}")
if historical_set == historical_raw: raise SystemExit(1)
space = SemanticSpace("example/siglip", "1"*40, historical_raw, "e"*64, "f"*64, "padding=max_length", 768, "float32", "l2")
vector("SemanticSpace identity projection", semantic_space_id(space), "2252832543452e1f8d4dd996bce7696be77b4a88f58a693fa68975eacc0966ce")
vector("canonical serializer matches established model-space bytes", parser.canonical_manifest_json({"é":[1,True],"a":{"b":"value"}}), canonical_json({"é":[1,True],"a":{"b":"value"}}).encode("utf-8"))

refusals = [
 (b'{"schema_version":"protected-model-release-manifest.v1","schema_version":"protected-model-release-manifest.v1"}', True, "DUPLICATE_JSON_KEY"),
 (b'{}', True, "MISSING_SCHEMA_VERSION"),
 (b'{"schema_version":null}', True, "MALFORMED_SCHEMA_VERSION"),
 (b'{"schema_version":2}', True, "MALFORMED_SCHEMA_VERSION"),
 (b'{"schema_version":"protected-model-release-manifest.v3"}', True, "UNKNOWN_SCHEMA_VERSION"),
 (b'{"schema_version":"protected-model-release-manifest.v2"}', False, "V2_DISABLED"),
 (b'\xff', True, "INVALID_MANIFEST_UTF8"),
 (b'{', True, "INVALID_MANIFEST_JSON"),
 (b'[]', True, "MANIFEST_NOT_OBJECT"),
 (b'{"schema_version":"protected-model-release-manifest.v2","x":1e999}', True, "SCHEMA_VALIDATION_FAILED"),
 (b'{"schema_version":"protected-model-release-manifest.v2","x":NaN}', True, "NON_FINITE_NUMBER"),
]
for raw_value, enabled, expected in refusals:
    try:
        parser.load_release_manifest(raw_value, enable_v2=enabled)
    except ValueError as exc:
        actual = str(exc)
        ok = actual.startswith(expected)
        print(f"dispatch refusal {expected}: {'PASS' if ok else 'FAIL'} observed={actual}")
        if not ok: raise SystemExit(1)
    else:
        print(f"dispatch refusal {expected}: FAIL accepted")
        raise SystemExit(1)

print("schema pin:", "PASS" if hashlib.sha256((ROOT/"schemas/protected-model-release-manifest.v2.json").read_bytes()).hexdigest() == parser.V2_SCHEMA_SHA256 else "FAIL")

# Schema pin failure is exercised without altering any candidate bytes.
saved_pin = parser.V2_SCHEMA_SHA256
parser.V2_SCHEMA_SHA256 = "0" * 64
try:
    parser.load_v2_manifest(fixtures._encoded(fixtures._valid_v2_payload()))
except ValueError as exc:
    ok = str(exc) == "V2_SCHEMA_CONTRACT_MISMATCH"
    print(f"schema pin mismatch refusal: {'PASS' if ok else 'FAIL'} observed={exc}")
    if not ok: raise SystemExit(1)
else:
    print("schema pin mismatch refusal: FAIL accepted")
    raise SystemExit(1)
finally:
    parser.V2_SCHEMA_SHA256 = saved_pin

api = (
 "load_release_manifest", "load_v1_manifest", "load_v2_manifest", "canonical_manifest_json",
 "compute_raw_weights_content_sha256", "compute_weight_set_manifest_digest",
 "compute_role_assignment_digest", "compute_source_file_set_digest",
 "compute_release_file_set_digest", "compute_full_release_manifest_digest",
)
missing = [name for name in api if not callable(getattr(parser, name, None))]
print(f"public API and digest helpers: {'PASS' if not missing else 'FAIL'} missing={missing}")
if missing: raise SystemExit(1)
