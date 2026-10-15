#!/usr/bin/env python3
"""
Synthetic Verification Reproduction Script
H3-E04 Administrative Re-Attestation and H3-E05 Reconciliation

Executes nonoperative synthetic and cryptographic checks against git storage
and local administrative artifacts to verify the re-attestation evidence packet.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

TARGET_BASE_COMMIT = "caa72046a6a725c5b730a55bd5d3d178708d78eb"
EXPECTED_BASE_TREE = "9ff89389494bc4ce2d7d915ed6a9794229b56edb"
EXPECTED_V101_CORE_SHA = "96aed65d84704a4d585bcb07223656659430b04c63a7bfd1ac6b8225c76f0112"
EXPECTED_V102_CORE_SHA = "52849da72ee0ba33a029b383f2587264725801f2a5e004957849f0f6c94082c9"
EXPECTED_REAL_PLAN_FINGERPRINT = "d1ac6091d9dc17f6491e7d0c7f7436cb69d5c5df"
E03_ACCEPTED_SHA = "50065fd071c17b3d014c5e0990055511716dd374"
E04_CANDIDATE_SHA = "85dff1cdf97c4981b0911b08690a0fdfd2cf6286"
E05_CANDIDATE_SHA = "e52b91d38a9f9c6651a4203eccbe59b03d908905"


def git_cmd(*args: str, cwd: Path | None = None) -> str:
    res = subprocess.run(["git", *args], capture_output=True, text=True, check=True, cwd=cwd)
    return res.stdout.strip()


def run_checks(root: Path) -> dict:
    results = {}

    # Check 1: Target base commit and tree verification
    tree = git_cmd("rev-parse", f"{TARGET_BASE_COMMIT}^{{tree}}", cwd=root)
    assert tree == EXPECTED_BASE_TREE, f"Tree mismatch: {tree} != {EXPECTED_BASE_TREE}"
    results["check_1_target_base_and_tree"] = {
        "status": "PASS",
        "commit": TARGET_BASE_COMMIT,
        "tree": tree,
    }

    # Check 2: E04 v1.0.1 and v1.0.2 core bytes, SHA-256 digests, and exact heading-only diff
    v101_file = root / ".orchestration/remaining-work/prompts/H3-E04/v1.0.1/core.md"
    v102_file = root / ".orchestration/remaining-work/prompts/H3-E04/v1.0.2/core.md"
    v101_bytes = v101_file.read_bytes()
    v102_bytes = v102_file.read_bytes()
    v101_sha = hashlib.sha256(v101_bytes).hexdigest()
    v102_sha = hashlib.sha256(v102_bytes).hexdigest()
    assert v101_sha == EXPECTED_V101_CORE_SHA, f"v1.0.1 SHA mismatch: {v101_sha}"
    assert v102_sha == EXPECTED_V102_CORE_SHA, f"v1.0.2 SHA mismatch: {v102_sha}"

    v101_lines = v101_bytes.decode("utf-8").splitlines(keepends=True)
    v102_lines = v102_bytes.decode("utf-8").splitlines(keepends=True)
    diff = list(difflib.unified_diff(v101_lines, v102_lines, fromfile="v1.0.1/core.md", tofile="v1.0.2/core.md"))
    diff_text = "".join(diff)
    assert len(diff) > 0, "Diff must exist"
    # Verify the only substantive diff line is the heading change
    added_lines = [l for l in diff if l.startswith("+") and not l.startswith("+++")]
    removed_lines = [l for l in diff if l.startswith("-") and not l.startswith("---")]
    assert added_lines == ["+# H3-E04 — Frozen Core h3-e04-core-v1.0.2\n"], f"Unexpected additions: {added_lines}"
    assert removed_lines == ["-# H3-E04 — Frozen Core h3-e04-core-v1.0.0\n"], f"Unexpected removals: {removed_lines}"

    results["check_2_core_digests_and_semantic_equivalence"] = {
        "status": "PASS",
        "v101_sha256": v101_sha,
        "v102_sha256": v102_sha,
        "diff_text": diff_text,
        "is_semantically_equivalent": True,
    }

    # Check 3: E04 v1.0.2 core.json metadata
    meta_path = root / ".orchestration/remaining-work/prompts/H3-E04/v1.0.2/core.json"
    meta_json = json.loads(meta_path.read_text(encoding="utf-8"))
    meta = meta_json["prompt_core"]
    assert meta["sha256"] == EXPECTED_V102_CORE_SHA
    assert meta["version"] == "h3-e04-core-v1.0.2"
    consumed_real_plan = next(c for c in meta["consumed_contracts"] if c["id"] == "vip_fvs_real_plan")
    assert consumed_real_plan["fingerprint"] == EXPECTED_REAL_PLAN_FINGERPRINT
    results["check_3_core_metadata_contracts"] = {
        "status": "PASS",
        "version": meta["version"],
        "sha256": meta["sha256"],
        "consumed_real_plan_fingerprint": consumed_real_plan["fingerprint"],
    }

    # Check 4: Predecessor E03 candidate produced contract matches E04 consumed contract
    e03_real_plan_blob = git_cmd("rev-parse", f"{E03_ACCEPTED_SHA}:src/vip_fvs/real_plan.py", cwd=root)
    assert e03_real_plan_blob == EXPECTED_REAL_PLAN_FINGERPRINT
    e04_real_plan_blob = git_cmd("rev-parse", f"{E04_CANDIDATE_SHA}:src/vip_fvs/real_plan.py", cwd=root)
    assert e04_real_plan_blob == EXPECTED_REAL_PLAN_FINGERPRINT
    results["check_4_predecessor_e03_contract_match"] = {
        "status": "PASS",
        "e03_candidate_sha": E03_ACCEPTED_SHA,
        "e04_candidate_sha": E04_CANDIDATE_SHA,
        "blob_real_plan": e03_real_plan_blob,
        "fingerprints_match": True,
    }

    # Check 5: Historical E04 candidate and verification receipt
    e04_receipt_str = git_cmd("show", f"613ad069a:.orchestration/worker-receipts/E/H3-E04-G17-CANDIDATE-EXACT-VERIFY-20261006-G01/g01.json", cwd=root)
    e04_receipt = json.loads(e04_receipt_str)
    assert e04_receipt["status"] == "VERIFIED_PASS"
    assert e04_receipt["candidate"]["candidate_sha"] == E04_CANDIDATE_SHA
    results["check_5_historical_e04_verification"] = {
        "status": "PASS",
        "receipt_id": e04_receipt["task_packet_id"],
        "status": e04_receipt["status"],
        "candidate_sha": E04_CANDIDATE_SHA,
    }

    # Check 6: E05 candidate ancestry
    res = subprocess.run(
        ["git", "merge-base", "--is-ancestor", E04_CANDIDATE_SHA, E05_CANDIDATE_SHA],
        cwd=root,
        capture_output=True,
    )
    assert res.returncode == 0, "E04 candidate must be ancestor of E05 candidate"
    results["check_6_e05_ancestry"] = {
        "status": "PASS",
        "e04_is_ancestor_of_e05": True,
        "e04_sha": E04_CANDIDATE_SHA,
        "e05_sha": E05_CANDIDATE_SHA,
    }

    # Check 7: Historical E05 candidate and verification receipt
    e05_receipt_str = git_cmd("show", f"62f0c9a3b:.orchestration/worker-receipts/E/H3-E05-G14-EXACT-VERIFICATION-20261006/g14.json", cwd=root)
    e05_receipt = json.loads(e05_receipt_str)
    assert e05_receipt["disposition"] == "VERIFIED_PASS"
    assert e05_receipt["candidate"]["sha"] == E05_CANDIDATE_SHA
    results["check_7_historical_e05_verification"] = {
        "status": "PASS",
        "task_id": e05_receipt["task_id"],
        "disposition": e05_receipt["disposition"],
        "candidate_sha": E05_CANDIDATE_SHA,
    }

    # Check 8: Historical cores immutability
    v100_bytes = (root / ".orchestration/remaining-work/prompts/H3-E04/core.md").read_bytes()
    v100_sha = hashlib.sha256(v100_bytes).hexdigest()
    assert v100_sha == "25533df954bbba6f181940b7ca0e76bb2f00751f56cdd2c1e0b201658a551852"
    results["check_8_historical_cores_immutability"] = {
        "status": "PASS",
        "v100_sha256": v100_sha,
        "v101_sha256": v101_sha,
    }

    # Check 9: Preflight fails closed on DIRTY_BY_CONTRACT_DELTA
    atlas = json.loads((root / ".orchestration/remaining-work/atlas/atlas.json").read_text(encoding="utf-8"))
    e04_node = next(n for n in atlas["nodes"] if n["id"] == "H3-E04")
    assert e04_node["state"] == "DIRTY_BY_CONTRACT_DELTA"

    env = os.environ.copy()
    env["PYTHONPATH"] = f"{root / 'src'}:{root / 'scripts'}"
    preflight_res = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/preflight-remaining-work-launch.py"),
            "--task-id",
            "H3-E04",
            "--overlay",
            ".orchestration/remaining-work/prompts/H3-E04/overlay-successor-002.json",
            "packet",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        env=env,
    )
    assert preflight_res.returncode == 2, f"Expected preflight returncode 2, got {preflight_res.returncode}"
    preflight_json = json.loads(preflight_res.stdout)
    assert preflight_json["recommended_state"] == "BLOCKED"
    assert "task_not_launchable:DIRTY_BY_CONTRACT_DELTA" in preflight_json["problems"]
    results["check_9_preflight_fail_closed"] = {
        "status": "PASS",
        "returncode": preflight_res.returncode,
        "preflight_output": preflight_json,
    }

    # Check 10: Forward-only prompt index successor 20261015-001.json
    idx_path = root / ".orchestration/remaining-work/prompts/index-successor-20261015-001.json"
    assert idx_path.exists(), "Forward-only index successor must exist"
    idx_data = json.loads(idx_path.read_text(encoding="utf-8"))
    assert idx_data["schema_version"] == "remaining-work-prompt-index.v1"
    assert idx_data["generated_at"] == "2026-10-15"
    e04_entry = next(e for e in idx_data["entries"] if e["task_id"] == "H3-E04")
    assert e04_entry["version"] == "h3-e04-core-v1.0.2"
    assert e04_entry["sha256"] == EXPECTED_V102_CORE_SHA
    assert e04_entry["atlas_state"] == "DIRTY_BY_CONTRACT_DELTA"
    assert e04_entry["re_attestation_status"] == "PROPOSED_ADMINISTRATIVE_RE_ATTESTATION"

    e05_entry = next(e for e in idx_data["entries"] if e["task_id"] == "H3-E05")
    assert e05_entry["atlas_state"] == "VERIFIED"
    assert e05_entry["historical_completion_state"] == "VERIFIED"
    assert e05_entry["historical_candidate_sha"] == E05_CANDIDATE_SHA
    assert e05_entry["dependency_eligibility"] == "ELIGIBLE_PENDING_E04_RE_ATTESTATION"
    assert e05_entry["live_launch_eligibility"] == "NOT_LAUNCHABLE_HISTORICAL_VERIFIED"
    results["check_10_forward_only_index_successor"] = {
        "status": "PASS",
        "index_path": str(idx_path.relative_to(root)),
        "e04_entry": e04_entry,
        "e05_entry": e05_entry,
    }

    # Check 11: New administrative re-attestation receipt
    receipt_path = root / ".orchestration/worker-receipts/E/H3-E04-ADMIN-RE-ATTESTATION-v1.0.2-20261015/receipt.json"
    assert receipt_path.exists(), "Administrative receipt must exist"
    receipt_data = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert receipt_data["status"] == "PROPOSED_ADMINISTRATIVE_ACCEPTANCE"
    assert receipt_data["target_prompt_core"]["sha256"] == EXPECTED_V102_CORE_SHA
    assert receipt_data["candidate"]["candidate_sha"] == E04_CANDIDATE_SHA
    assert receipt_data["semantic_equivalence_proof"]["is_semantically_equivalent"] is True
    assert receipt_data["predecessor_e03_and_contracts"]["contracts_match"] is True
    results["check_11_administrative_receipt"] = {
        "status": "PASS",
        "receipt_path": str(receipt_path.relative_to(root)),
        "receipt_status": receipt_data["status"],
        "target_prompt_core_sha": receipt_data["target_prompt_core"]["sha256"],
        "candidate_sha": receipt_data["candidate"]["candidate_sha"],
    }

    # Check 12: Atlas status non-mutation invariant
    # Ensure atlas.json H3-E04 node is still DIRTY_BY_CONTRACT_DELTA
    assert e04_node["state"] == "DIRTY_BY_CONTRACT_DELTA", "Atlas state must NOT be mutated merely because review is staged"
    results["check_12_atlas_status_preserved"] = {
        "status": "PASS",
        "atlas_e04_state": e04_node["state"],
        "invariant_respected": True,
    }

    return results


def main() -> int:
    root = Path(__file__).resolve().parents[3]
    print(f"Executing synthetic verification reproduction from root: {root}")
    results = run_checks(root)
    receipt_path = root / "docs/agent-runs/run-20261015-e04-admin-reattestation-and-e05-reconciliation/synthetic_verification_receipt.json"
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    with open(receipt_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "schema_version": "h3-synthetic-verification-receipt.v1",
                "run_id": "run-20261015-e04-admin-reattestation-and-e05-reconciliation",
                "timestamp": "2026-10-15T06:19:00+03:00",
                "overall_status": "ALL_SYNTHETIC_CHECKS_PASSED",
                "checks_count": len(results),
                "checks": results,
            },
            f,
            indent=2,
        )
        f.write("\n")

    print(json.dumps(results, indent=2))
    print(f"\nALL {len(results)} SYNTHETIC CHECKS PASSED. Receipt written to {receipt_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

