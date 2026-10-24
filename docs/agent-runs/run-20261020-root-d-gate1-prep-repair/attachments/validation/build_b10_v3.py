#!/usr/bin/env python3
"""Audit the committed B10 v3 delta against B10 v2.

This replaced an earlier generator that drifted from the committed proposal.
Default mode is a read-only AUDIT (exit 1 on any undocumented drift).
`--emit` writes the v3 document to stdout in canonical-JSON form for inspection.

Usage (from repo worktree root):
  python .../validation/build_b10_v3.py            # audit
  python .../validation/build_b10_v3.py --emit > /tmp/b10v3.json
"""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]  # repo root
V2_PATH = "docs/benchmarks/siglip-three-way/B10_result-schema.json"
V2_COMMIT = "0b312e8e325fa66614a80f64aa7c0a4cf5aa0824"  # authorized r2 base; v2 precedes v3
V3 = ROOT / "docs/agent-runs/run-20261020-root-d-gate1-prep-repair/attachments/B10_result-schema.v3.proposal.json"

DOCUMENTED_TOP_REQUIRED = {
    "digest_algorithm", "canonicalization_version", "sample_plan_artifact_digest",
    "sampling_policy_id", "sampling_policy_digest", "sample_identity_table_digest",
    "frame_extraction_manifest_digest", "judgment_join_digest", "selected_stream_policy_digest",
    "run_manifest_template_version", "run_manifest_template_digest", "embedding_dimension",
    "frame_extraction",
}
DOCUMENTED_HIT_REQUIRED = {"sample_id", "selected_stream", "source_revision_or_digest",
                           "frame_pixel_digest", "relevance_grade_source", "judgment_status"}
DOCUMENTED_QUERY_REQUIRED = {"retrieved_hit_count", "judged_hit_count", "judgment_join_status", "pool_depth"}
NULLABLE_OPERATIONAL = {"warm_query_ms_p90", "warm_query_ms_min", "warm_query_ms_max",
                        "model_load_seconds_min", "model_load_seconds_max", "rows_per_second",
                        "index_seconds_per_source_second", "metadata_storage_bytes"}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit", action="store_true")
    args = ap.parse_args()

    v2 = json.loads(subprocess.run(["git","-C",str(ROOT),"show",f"{V2_COMMIT}:{V2_PATH}"],
                                   check=True, capture_output=True, text=True).stdout)
    v3 = json.loads(V3.read_text())
    if args.emit:
        json.dump(v3, sys.stdout, indent=2, ensure_ascii=False, sort_keys=True)
        sys.stdout.write("\n")
        return 0

    problems: list[str] = []
    committed = json.loads((ROOT / "docs/benchmarks/siglip-three-way/B10_result-schema.json").read_text())
    if committed != v3:
        problems.append("attachment proposal diverges from the committed B10 v3 schema")
    if v3.get("$id") != "urn:vip:siglip-three-way:result-schema:v3":
        problems.append("v3 $id is not result-schema:v3")
    if v3["properties"].get("schema_version", {}).get("const") != 3:
        problems.append("schema_version const is not 3")
    missing_top = DOCUMENTED_TOP_REQUIRED - set(v3.get("required", []))
    if missing_top:
        problems.append(f"missing documented top-level required fields: {sorted(missing_top)}")
    added_top = set(v3.get("required", [])) - set(v2.get("required", []))
    if added_top != DOCUMENTED_TOP_REQUIRED:
        problems.append(f"undocumented top-level required delta: {sorted(added_top ^ DOCUMENTED_TOP_REQUIRED)}")
    hit = v3["$defs"]["hit"]
    if not DOCUMENTED_HIT_REQUIRED.issubset(hit["required"]):
        problems.append("hit required lacks documented identity fields")
    qr = v3["$defs"]["queryResult"]
    if not DOCUMENTED_QUERY_REQUIRED.issubset(qr["required"]):
        problems.append("queryResult required lacks documented join fields")
    for summary in ("qualitySummary", "operationalSummary"):
        if "unmeasured_fields" not in v3["$defs"][summary]["properties"]:
            problems.append(f"{summary} lacks unmeasured_fields")
    for name in NULLABLE_OPERATIONAL:
        node = v3["$defs"]["operationalSummary"]["properties"].get(name, {})
        if "null" not in (node.get("type") if isinstance(node.get("type"), list) else []):
            problems.append(f"operational field {name} is not nullable")
    for name in ("digest_algorithm", "canonicalization_version"):
        if name not in v3["properties"]:
            problems.append(f"missing digest metadata field {name}")
    if not v3.get("x-provisional-owner-decisions"):
        problems.append("missing x-provisional-owner-decisions annotation")
    try:
        from jsonschema import Draft202012Validator
        Draft202012Validator.check_schema(v3)
    except ImportError:
        problems.append("jsonschema not installed (NOT_OBSERVED meta-validation)")
    except Exception as exc:  # noqa: BLE001
        problems.append(f"meta-validation failed: {exc}")
    if problems:
        for p in problems:
            print(f"FAIL {p}", file=sys.stderr)
        return 1
    print("PASS B10 v3 delta audit: documented delta present, no undocumented drift, schema meta-valid")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
