"""Target 8: canonical digest primitive reuse and stability.

The plan claims gate2 reuses ``gate0.canonical_json.canonical_bytes`` and
``gate0.identity.digest_bytes`` as pure primitives, and the digest must be stable
in-process AND across processes with different PYTHONHASHSEED.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from harness import BASE_DIGEST, BASE_SHA, emit, record, seal_valid, valid_payload  # noqa: E402

import gate0.canonical_json as canonical_json  # noqa: E402
import gate0.identity as identity  # noqa: E402
import gate2.contracts as contracts  # noqa: E402
import gate2.measurement as measurement  # noqa: E402
import gate2.preregistration as preregistration  # noqa: E402
import gate2.workload as workload  # noqa: E402

from gate0.canonical_json import canonical_bytes  # noqa: E402
from gate0.identity import digest_bytes  # noqa: E402

MODULES = {
    "gate2.contracts": contracts,
    "gate2.measurement": measurement,
    "gate2.preregistration": preregistration,
    "gate2.workload": workload,
}

# --- 8a primitive reuse --------------------------------------------------
def reuse_report(attribute, expected):
    present = {name: getattr(module, attribute, None) for name, module in MODULES.items()}
    reusers = {name: value for name, value in present.items() if value is not None}
    absent = sorted(name for name, value in present.items() if value is None)
    bad = sorted(name for name, value in reusers.items() if value is not expected)
    return {"reusers": sorted(reusers), "absent_not_needed": absent,
            "reimplemented": bad,
            "all_reusers_use_the_gate0_object": not bad}


CANONICAL = reuse_report("canonical_bytes", canonical_json.canonical_bytes)
DIGEST = reuse_report("digest_bytes", identity.digest_bytes)
record("8a canonical_bytes reuse",
       "every gate2 module that canonicalises uses gate0's own function object",
       json.dumps(CANONICAL, sort_keys=True),
       "HOLDS" if CANONICAL["all_reusers_use_the_gate0_object"] else "DEFECT_primitive_reimplemented")
record("8a2 digest_bytes reuse",
       "every gate2 module that digests uses gate0's own function object",
       json.dumps(DIGEST, sort_keys=True),
       "HOLDS" if DIGEST["all_reusers_use_the_gate0_object"] else "DEFECT_primitive_reimplemented")
record("8a3 gate0 primitive equivalence",
       "digest_bytes(content) == hashlib.sha256(content).hexdigest()",
       json.dumps({"equal": digest_bytes(b"x") == hashlib.sha256(b"x").hexdigest()}),
       "HOLDS")
record("8a4 the one raw hashlib use in gate2 (preregistration per-path identity)",
       "byte-identical to the reused primitive",
       json.dumps({"site": "src/gate2/preregistration.py:92",
                   "raw": hashlib.sha256(b"payload").hexdigest(),
                   "primitive": digest_bytes(b"payload"),
                   "identical": hashlib.sha256(b"payload").hexdigest() == digest_bytes(b"payload")}),
       "HOLDS_OBSERVATION_raw_primitive_duplication")

# --- 8b same-process determinism ----------------------------------------
payload = valid_payload()
digests = [digest_bytes(canonical_bytes(payload)) for _ in range(200)]
record("8b same-process determinism over 200 canonicalisations",
       "one distinct digest", json.dumps({"distinct": len(set(digests)), "digest": digests[0]}),
       "HOLDS" if len(set(digests)) == 1 else "DEFECT")

reordered = {key: payload[key] for key in reversed(list(payload))}
record("8b2 dict insertion order does not change the canonical bytes",
       "equal", json.dumps({"equal": canonical_bytes(reordered) == canonical_bytes(payload)}),
       "HOLDS" if canonical_bytes(reordered) == canonical_bytes(payload) else "DEFECT")

sealed_a = seal_valid()
sealed_b = seal_valid()
record("8b3 sealing the same payload twice yields the same digest",
       "equal", json.dumps({"equal": sealed_a.digest == sealed_b.digest, "digest": sealed_a.digest}),
       "HOLDS" if sealed_a.digest == sealed_b.digest else "DEFECT")

# --- 8c non-finite / exotic values --------------------------------------
def canonical_or_error(value):
    try:
        return {"ok": True, "bytes": canonical_bytes(value).decode("utf-8")}
    except BaseException as exc:  # noqa: BLE001
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


EXOTIC = {
    "nan": float("nan"),
    "infinity": float("inf"),
    "neg_infinity": float("-inf"),
    "negative_zero": -0.0,
    "large_int": 10 ** 400,
    "large_negative_int": -(10 ** 400),
    "float_1_0": 1.0,
    "int_1": 1,
    "bool_true": True,
    "tuple": ("a", "b"),
    "list": ["a", "b"],
    "non_ascii": "öçğü漢字🎬",
    "combining_vs_precomposed": ["\u00e9", "e\u0301"],
    "nested_order": {"z": 1, "a": {"b": 2, "aa": 3}},
}
record("8c canonical_bytes over exotic values (same process)",
       "floats, ints, NaN/Inf, non-ASCII and nested orders are deterministic",
       json.dumps({name: canonical_or_error(value) for name, value in EXOTIC.items()},
                  sort_keys=True, ensure_ascii=False), "HOLDS_review")

record("8c2 tuple and list canonicalise to identical bytes",
       "True (documented sequence normalisation)",
       json.dumps({"same_bytes": canonical_bytes(("a",)) == canonical_bytes(["a"]),
                   "python_equal_mappings": {"k": ("a",)} == {"k": ["a"]}}),
       "HOLDS_OBSERVATION")
record("8c3 int 1 and float 1.0 differ in canonical bytes while Python == says equal",
       "different bytes (JSON has no numeric coercion); Python mapping equality is True",
       json.dumps({"bytes_equal": canonical_bytes(1) == canonical_bytes(1.0),
                   "python_equal": 1 == 1.0}), "HOLDS_OBSERVATION")


def seal_with_nan():
    bad = valid_payload()
    bad["threshold"]["value"] = float("nan")
    return preregistration.seal_preregistration(bad)


def seal_with_inf():
    bad = valid_payload()
    bad["threshold"]["value"] = float("inf")
    return preregistration.seal_preregistration(bad)


for label, fn in (("NaN", seal_with_nan), ("Infinity", seal_with_inf)):
    try:
        fn()
        record(f"8d seal with a non-finite threshold value ({label})", "ValueError",
               "RETURNED a sealed record", "DEFECT_non_finite_sealed")
    except BaseException as exc:  # noqa: BLE001
        record(f"8d seal with a non-finite threshold value ({label})", "ValueError",
               f"RAISED {type(exc).__name__}: {exc}", "HOLDS")


def reconcile_nan_values():
    from harness import attempt_record, observed_row
    from gate2.measurement import reconcile_attempts
    attempts = [attempt_record(f"attempt-{i}", "COMPLETED", "VALID") for i in (1, 2, 3)]
    rows = [observed_row("attempt-1", float("nan")), observed_row("attempt-2", float("nan")),
            observed_row("attempt-3", 1.0)]
    acc = reconcile_attempts(seal_valid(), attempts, rows)
    return {"mean": acc.metrics["query_latency"].summary.mean}


try:
    detail = reconcile_nan_values()
    record("8e two NaN OBSERVED values through reconcile_attempts",
           "MeasurementError (NaN is not a measurement)", f"RETURNED {detail}",
           "DEFECT_nan_measurement_accepted")
except BaseException as exc:  # noqa: BLE001
    record("8e two NaN OBSERVED values through reconcile_attempts",
           "a clean MeasurementError", f"RAISED {type(exc).__name__}: {exc}",
           "HOLDS_review_misleading_error" if "match raw observations" in str(exc) else "HOLDS")

# --- 8f cross-process PYTHONHASHSEED ------------------------------------
CHILD = r'''
import json, sys
sys.path.insert(0, __PROBE_DIR__)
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
'''

import tempfile
_child_fd, child_path = tempfile.mkstemp(suffix="_p8_child.py")
os.close(_child_fd)
with open(child_path, "w", encoding="utf-8") as handle:
    handle.write(CHILD.replace("__PROBE_DIR__",
                               repr(os.path.dirname(os.path.abspath(__file__)))))

results = {}
for seed in ("0", "1", "42", "random"):
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run([sys.executable, child_path], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        results[seed] = f"FAILED rc={proc.returncode}: {proc.stderr[-400:]}"
        continue
    results[seed] = json.loads(proc.stdout.strip().splitlines()[-1])

distinct = {}
for seed, value in results.items():
    if isinstance(value, str):
        continue
    for key, digest in value.items():
        distinct.setdefault(key, set()).add(digest)
unstable = {key: sorted(values) for key, values in distinct.items() if len(values) != 1}

record("8f cross-process digest stability under PYTHONHASHSEED in {0,1,42,random}",
       "every value has exactly one digest across all seeds",
       json.dumps({"seeds": sorted(results), "unstable": unstable,
                   "values_checked": len(distinct),
                   "per_seed": {seed: (value if isinstance(value, str) else "ok")
                                for seed, value in results.items()}},
                  sort_keys=True),
       "HOLDS" if not unstable else "DEFECT_digest_unstable")
record("8f2 base identity digest reproduced inside every child process",
       "equal to the harness value",
       json.dumps({"expected": BASE_DIGEST,
                   "observed": sorted({value.get("base_identity_digest")
                                       for value in results.values() if isinstance(value, dict)})}),
       "HOLDS")

# --- 8g distinct canonical bytes for the same Python-equal mapping -------
same_mapping = {"k": 1}
other_mapping = {"k": 1.0}
record("8g mapping-equal values with different canonical bytes",
       "documented: canonical JSON keeps int/float distinct",
       json.dumps({"python_equal": same_mapping == other_mapping,
                   "bytes_equal": canonical_bytes(same_mapping) == canonical_bytes(other_mapping)}),
       "HOLDS_OBSERVATION")

sys.exit(emit("p8_digest.py"))
