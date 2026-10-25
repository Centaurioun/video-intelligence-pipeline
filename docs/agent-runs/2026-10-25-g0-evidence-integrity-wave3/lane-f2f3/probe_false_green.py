"""Systematic-debugging Phase 1 probe: reproduce current false-green for F2/F3."""
import json, sys
from pathlib import Path
sys.path.insert(0, "src")
from gate0.contracts.validator import ARTIFACT_FILENAMES, ContractError, validate_artifact_set

FIXTURE = Path("tests/gate0/fixtures/semantic-closure")

def candidate():
    out = {}
    for name in ARTIFACT_FILENAMES:
        p = FIXTURE / name
        if name.endswith(".jsonl"):
            out[name] = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        elif name.endswith(".md"):
            out[name] = p.read_text()
        else:
            out[name] = json.loads(p.read_text())
    return out

def ranked(c):
    return [r["payload"] for r in c["ranked_candidates.jsonl"]]

def probe(label, c, expect_fail):
    try:
        validate_artifact_set(c)
        verdict = "ACCEPTED (no ContractError)"
    except ContractError as exc:
        verdict = f"REJECTED: {exc}"
    print(f"{label}: {verdict} | expected_fail={expect_fail}")

# F2 probe: metadata-arm ranked row referring to a window with no sample_target.
c = candidate()
row = ranked(c)[0]
row["arm_id"] = "metadata-floor"
row.pop("representation_id")
row["window_id"] = "window_nonexistent"
probe("F2-a metadata row window_nonexistent", c, True)

# F2 probe: window_judgment referring to a window with no sample_target.
c = candidate()
c["window_judgments.jsonl"][0]["window_id"] = "window_nonexistent"
probe("F2-b judgment window_nonexistent", c, True)

# F2 probe: representation revision not in source_manifest revision inventory.
c = candidate()
c["run_manifest.json"]["representations"][0]["revision_id"] = "rev_unknown"
probe("F2-c representation revision not in source_manifest", c, True)

# F3 probe: both arms declared, ranked rows only for metadata_floor kind.
c = candidate()
row = ranked(c)[0]
row["arm_id"] = "metadata-floor"
row.pop("representation_id")
probe("F3-a both arms declared, metadata-only ranked rows", c, True)

# F3 probe: both arms declared, ranked rows only for embedding kind (current fixture itself).
c = candidate()
probe("F3-b both arms declared, embedding-only ranked rows", c, True)
