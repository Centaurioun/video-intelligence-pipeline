
import json, sys
sys.path.insert(0, "/tmp/falsify-wave1")
from harness import BASE_DIGEST, BASE_SHA, seal_valid, valid_payload
from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes

values = {
    "nan": float("nan"), "infinity": float("inf"), "negative_zero": -0.0,
    "large_int": 10 ** 400, "float_1_0": 1.0, "int_1": 1, "bool_true": True,
    "tuple": ("a", "b"), "list": ["a", "b"], "non_ascii": "öçğü漢字\U0001F3AC",
    "combining": "e\u0301", "precomposed": "\u00e9",
}
out = {}
for name, value in values.items():
    try:
        out[name] = digest_bytes(canonical_bytes(value))
    except BaseException as exc:
        out[name] = f"{type(exc).__name__}"
nested = {f"k{i}": {"b": i, "a": [i, i + 1]} for i in range(50)}
out["nested_50"] = digest_bytes(canonical_bytes(nested))
out["nested_50_reordered"] = digest_bytes(canonical_bytes(
    {k: nested[k] for k in reversed(list(nested))}))
payload = valid_payload()
out["prereg_payload"] = digest_bytes(canonical_bytes(payload))
out["sealed"] = seal_valid().digest
out["base_identity_digest"] = BASE_DIGEST
print(json.dumps(out, sort_keys=True, ensure_ascii=False))
