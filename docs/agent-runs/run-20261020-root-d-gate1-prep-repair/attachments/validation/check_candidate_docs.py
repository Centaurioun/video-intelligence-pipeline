#!/usr/bin/env python3
"""Static verification of the Gate-1 documentation-repair candidate.

Read-only. Exit 0 only when every structural requirement holds.
Run from the repair-candidate worktree root.
"""
from __future__ import annotations
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
PACK = ROOT / "docs/benchmarks/siglip-three-way"
BASE_COMMIT = "0b312e8e325fa66614a80f64aa7c0a4cf5aa0824"

MODIFIED = ["B00_BENCHMARK_CHARTER.md","B01_CORPUS_SELECTION_AND_FREEZE_PROTOCOL.md",
 "B02_corpus-manifest-template.yaml","B03_QUERY_TAXONOMY.md","B05_RELEVANCE_AND_ANNOTATION_GUIDE.md",
 "B06_relevance-judgment-template.csv","B07_METRICS_AND_STATISTICAL_PROTOCOL.md",
 "B08_PERFORMANCE_AND_RESOURCE_PROTOCOL.md","B09_BENCHMARK_EXECUTION_PROTOCOL.md",
 "B10_result-schema.json","B11_benchmark-run-manifest-template.yaml","B12_BENCHMARK_REPORT_TEMPLATE.md",
 "B13_WINNER_DECISION_RULES.md","B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md",
 "B15_BENCHMARK_AUDIT_CHECKLIST.md","B16_PRE_EXECUTION_FREEZE_CHECKLIST.md"]
ADDED = ["B17a_frame-extraction-manifest-template.csv","B18_DIGEST_CANONICALIZATION.md",
 "B11_run-manifest.schema.json"]
B16_IDS = [f"J{i:02d}" for i in range(1,13)] + [f"K{i:02d}" for i in range(1,4)] + \
 ["B08","B09","B10","C07","C08","D08","D09","E08","E09","F02","F09","F10","F11"] + \
 [f"G{i:02d}" for i in range(8,13)] + [f"H{i:02d}" for i in range(8,14)]
B15_IDS = ["C10","C11","C12","D11","D12","E09","E10","E11"]
PROVISIONAL_MAP = {
 "A4":["B01","B02"], "A5":["B01","B02"], "A6":["B01","B02"], "A9":["B01","B03"],
 "N1":["B09","B17a","B18"], "N2":["B09","B17a"], "N3":["B09","B02"],
 "H1":["B01","B02"], "E2":["B13","B07"], "DG1":["B18","B09","B11"],
 "V2":["B08","B13"], "NF1":["B09","B17a"], "M1":["B07","B13"],
 "B1":["B13"], "B2":["B08"],
}

fail: list[str] = []
def need(cond: bool, msg: str) -> None:
    if not cond:
        fail.append(msg)

def short(name: str) -> str:
    m = re.match(r"^(B\d{2}a?|B1[0-9]a?|B\d{2})", name)
    return m.group(1) if m else name

for n in MODIFIED + ADDED:
    need((PACK / n).is_file(), f"missing artifact {n}")

text = {n: (PACK / n).read_text() for n in MODIFIED + ADDED if (PACK / n).suffix != ".json"}
by_short = {short(n): n for n in text}

b16 = text["B16_PRE_EXECUTION_FREEZE_CHECKLIST.md"]
ids16 = re.findall(r"^\s*-\s*\[[ x]\]\s*(?:\*\*)?([A-Z]\d{2})(?:\*\*)?", b16, re.M)
need(len(ids16) == len(set(ids16)), "duplicate B16 predicate IDs")
for i in B16_IDS:
    need(i in ids16, f"B16 missing predicate {i}")
for i in ["A01","B01","C01","D01","E01","F01","G01","H01","I01"]:
    need(i in ids16, f"B16 lost original predicate {i}")
need("BLOCKED_DO_NOT_RUN" in b16, "B16 lost BLOCKED_DO_NOT_RUN decision")
need("- [ ] `FROZEN_AND_READY_FOR_AUTHORIZED_EXECUTION`" in b16, "B16 ready box unexpectedly checked or missing")
need("- [x] `BLOCKED_DO_NOT_RUN`" in b16, "B16 blocked decision box is not recorded")

b15 = text["B15_BENCHMARK_AUDIT_CHECKLIST.md"]
ids15 = re.findall(r"^\s*-\s*\[[ x]\]\s*([A-Z]\d{2})", b15, re.M)
need(len(ids15) == len(set(ids15)), "duplicate B15 predicate IDs")
for i in B15_IDS:
    need(i in ids15, f"B15 missing predicate {i}")
need("B17-compatible sample-plan artifact/digest validates" in b15, "B15 C08 structural predicate was repurposed")
b06 = text["B06_relevance-judgment-template.csv"].splitlines()[1].split(",")
need(b06[2] == "Q001:SMP000001", "B06 exemplar hit_id does not satisfy the derived-alias rule")

for d, mapped in PROVISIONAL_MAP.items():
    files = [by_short[m] for m in mapped if m in by_short]
    need(any("PROVISIONAL_DESIGN" in text[n] for n in files),
         f"provisional decision {d} has no PROVISIONAL_DESIGN label in {mapped}")
    need(any(d in text[n] for n in files),
         f"provisional decision {d} is not identified by ID in {mapped}")

for n, t in text.items():
    if n in ("B02_corpus-manifest-template.yaml", "B16_PRE_EXECUTION_FREEZE_CHECKLIST.md",
             "B11_benchmark-run-manifest-template.yaml"):
        need("SHA256_OR_EQUIVALENT" not in t, f"{n} still contains SHA256_OR_EQUIVALENT token")
    if n.endswith(".md") and not n.startswith("B06") and not n.startswith("B17a"):
        need("NOT_AUTHORIZED_FOR_EXECUTION" in t, f"{n} lost NOT_AUTHORIZED_FOR_EXECUTION")
    if n.endswith(".yaml"):
        need("execution_authorized: false" in t, f"{n} lost execution_authorized: false")

b10 = json.loads((PACK / "B10_result-schema.json").read_text())
need(b10.get("$id") == "urn:vip:siglip-three-way:result-schema:v3", "B10 not v3")
need(b10["properties"]["schema_version"].get("const") == 3, "B10 schema_version not 3")
b11 = text["B11_benchmark-run-manifest-template.yaml"]
need(b11.count("result_schema_version: 3") == 2, "B11 result_schema_version pins not both 3")

# G1-DOCS-CONTRACT-CLOSE: estimand_plan is comparison scope; B07 keeps denominator policy.
PREDECESSOR = "338973ff3fd711c1d137c6003d748fb8a1468dc1"
SCOPE = ["THREE_ARM_FULL", "REDUCED_TWO_ARM"]

def enum_locations(node, key):
    out = []
    if isinstance(node, dict):
        if key in node and isinstance(node[key], dict):
            for branch in [node[key]] + node[key].get("anyOf", []):
                if isinstance(branch, dict) and "enum" in branch:
                    out.append(list(branch["enum"]))
        for v in node.values():
            out.extend(enum_locations(v, key))
    elif isinstance(node, list):
        for v in node:
            out.extend(enum_locations(v, key))
    return out

b11_schema = json.loads((PACK / "B11_run-manifest.schema.json").read_text())
plan_enums = enum_locations(b11_schema, "estimand_plan")
need(len(plan_enums) == 2, f"B11 estimand_plan enum locations != 2: {plan_enums}")
need(all(sorted(e) == sorted(SCOPE) for e in plan_enums), f"B11 estimand_plan enum not scope-only: {plan_enums}")
tpl_plan = [l for l in b11.splitlines() if l.strip().startswith("estimand_plan:")]
need(len(tpl_plan) == 1, "B11 template estimand_plan line missing/duplicated")
if tpl_plan:
    placeholder = tpl_plan[0].split('"')[1]
    need(placeholder.startswith("<") and placeholder.endswith(">"), "B11 estimand_plan placeholder not bracketed")
    need(sorted(placeholder.strip("<>").split("_OR_")) == sorted(SCOPE),
         f"B11 template scope placeholder mismatch: {placeholder}")
need("ITT_FROZEN_DENOM" not in b11, "B11 template still conflates a B07 estimand identity into estimand_plan")

for artifact in ("B12_BENCHMARK_REPORT_TEMPLATE.md", "B13_WINNER_DECISION_RULES.md"):
    need("frame_extraction_digest" not in text[artifact], f"{artifact} still uses non-canonical frame_extraction_digest")
    need("frame_extraction_manifest_digest" in text[artifact], f"{artifact} lost canonical frame_extraction_manifest_digest")
for artifact in ("B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md", "B15_BENCHMARK_AUDIT_CHECKLIST.md"):
    need("judgment_status=MISSING" not in text[artifact], f"{artifact} still asserts undefined judgment_status=MISSING")
    need("judgment_join_status" in text[artifact], f"{artifact} lost B10 judgment_join_status distinction")
b13 = text["B13_WINNER_DECISION_RULES.md"]
need("Recall@5/10" in b13 and "Irrelevant@5" in b13, "B13 secondary hierarchy omits Recall@5/10 or Irrelevant@5")
b15 = text["B15_BENCHMARK_AUDIT_CHECKLIST.md"]
for field in ("sampling_policy_digest", "selected_stream_policy_digest", "run_manifest_template_version"):
    need(field in b15, f"B15 audit receipt omits mirror field {field}")
for preserved in ("B10_result-schema.json",):
    cur = (PACK / preserved).read_bytes()
    old = subprocess.run(["git", "-C", str(ROOT), "show",
                          f"{PREDECESSOR}:docs/benchmarks/siglip-three-way/{preserved}"],
                         capture_output=True).stdout
    need(cur == old, f"{preserved} changed but is outside the authorized repair scope")

# R5 docs-stream repair: B07/B16 are no longer preserved blobs; they must carry the
# repair overlay and the R5-mandated content instead.
for repaired in ("B07_METRICS_AND_STATISTICAL_PROTOCOL.md",
                 "B16_PRE_EXECUTION_FREEZE_CHECKLIST.md"):
    need("Repair overlay:" in text[repaired], f"{repaired} lost the R5 repair overlay line")
    need("REPAIRED_PROPOSED" in text[repaired], f"{repaired} lost REPAIRED_PROPOSED state")
need("Estimand cross-reference" in text["B07_METRICS_AND_STATISTICAL_PROTOCOL.md"],
     "B07 lost the estimand distinctness cross-reference")
need("Metric computation vs outcome selection" in text["B07_METRICS_AND_STATISTICAL_PROTOCOL.md"],
     "B07 lost the M-09 precedence section")
need("Precision Target and Minimum Detectable Effect" in text["B07_METRICS_AND_STATISTICAL_PROTOCOL.md"],
     "B07 lost the MDE precision target")
b16_text = text["B16_PRE_EXECUTION_FREEZE_CHECKLIST.md"]
need("Provisional Owner Decisions (Consolidated Table)" in b16_text,
     "B16 lost the consolidated provisional Owner decision table")
need(b16_text.count("requires Owner decision before B16 freeze") >= 15,
     "B16 provisional decision table does not carry all 15 items")
for token in ("held_out_source_disjointness", "near_duplicate_control_status", "mde_success5",
              "leave_one_query_sensitivity_trigger", "iaa_acceptance_floor",
              "pair_consistency_floor", "annotation_staffing_receipt_digest"):
    need(token in b16_text, f"B16 freeze receipt lost repair field {token}")

need("Implementation reality (authoritative)" in text["B18_DIGEST_CANONICALIZATION.md"],
     "B18 lost the implementation reconciliation section")
need("canonical_json.py" in text["B18_DIGEST_CANONICALIZATION.md"],
     "B18 does not reference the authoritative implementation")
need("IMPLEMENTATION_GAP" in text["B18_DIGEST_CANONICALIZATION.md"],
     "B18 does not record the implementation gap")
need("WITHDRAWN_BY_R5" in text["B00_BENCHMARK_CHARTER.md"],
     "B00 does not record the R5 withdrawn findings")

REPAIRABLE = {"B00_BENCHMARK_CHARTER.md", "B01_CORPUS_SELECTION_AND_FREEZE_PROTOCOL.md",
              "B02_corpus-manifest-template.yaml", "B03_QUERY_TAXONOMY.md",
              "B05_RELEVANCE_AND_ANNOTATION_GUIDE.md", "B07_METRICS_AND_STATISTICAL_PROTOCOL.md",
              "B11_run-manifest.schema.json", "B11_benchmark-run-manifest-template.yaml",
              "B12_BENCHMARK_REPORT_TEMPLATE.md", "B13_WINNER_DECISION_RULES.md",
              "B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md", "B15_BENCHMARK_AUDIT_CHECKLIST.md",
              "B16_PRE_EXECUTION_FREEZE_CHECKLIST.md", "B18_DIGEST_CANONICALIZATION.md"}
status = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--",
                         "docs/benchmarks/siglip-three-way"], capture_output=True, text=True).stdout
for line in status.splitlines():
    changed = line[3:].strip().strip('"')
    need(changed.rsplit("/", 1)[-1] in REPAIRABLE,
         f"benchmark path outside the G1-DOCS-CONTRACT-CLOSE repair scope: {changed}")
b09 = text["B09_BENCHMARK_EXECUTION_PROTOCOL.md"]
need("B10_result-schema.json` v3" in b09, "B09 does not pin result schema v3")
need("B10_result-schema.json` v2" not in b09, "B09 still pins result schema v2")

refs = " ".join(text.values())
for artifact in ("B17a", "B18_DIGEST_CANONICALIZATION", "B11_run-manifest.schema.json"):
    need(artifact in refs, f"no cross-reference to {artifact}")

for unchanged in ("B04_query-set-template.csv", "B17_sample-plan-template.csv"):
    cur = (PACK / unchanged).read_bytes()
    old = subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{BASE_COMMIT}:docs/benchmarks/siglip-three-way/{unchanged}"],
        capture_output=True).stdout
    need(cur == old, f"{unchanged} changed but is outside the authorized write set")

if fail:
    for f in fail:
        print("FAIL", f, file=sys.stderr)
    print(f"FAILED {len(fail)} check(s)", file=sys.stderr)
    sys.exit(1)
print("PASS candidate docs: artifacts present, predicate IDs unique/complete, provisional labels present, "
      "schema pins v3, cross-references present, B04/B17 unchanged, B16 decision blocked")
