"""Evidence-local adversarial contract probes for candidate d9d37c6."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from vip_fvs import enumeration_contracts as contracts
from vip_fvs.source_scope_view import (
    STABILITY_LEASE_SUPPORTED,
    SourceScopeViewRefused,
    resolve_stable_source_view,
)


def adapter(*, proof_kind="IMMUTABLE_SNAPSHOT", token="snapshot:current", corrupt=False):
    class A:
        def resolve_scope_definition(self, scope):
            return {"source_adapter_id": "synthetic", "definition": {"root": "opaque"}}

        def acquire_stable_source_view(self, scope, scope_digest):
            desc = {"generation": token}
            desc_digest = contracts.source_view_descriptor_digest(desc)
            digest = contracts.source_view_digest(
                source_scope_id=scope,
                scope_definition_digest=scope_digest,
                source_adapter_id="synthetic",
                source_view_ref=token,
                source_view_descriptor_digest=desc_digest,
            )
            return {
                "source_scope_id": scope,
                "scope_definition_digest": scope_digest,
                "source_view_ref": token,
                "source_view_descriptor": desc,
                "source_view_digest": "0" * 64 if corrupt else digest,
                "proof_kind": proof_kind,
                "proof_ref": token,
                "membership_generation_before": "g1",
                "membership_generation_after": "g1",
            }
    return A()


def run():
    results = {}
    # Locator/view reference equality remains a view binding only; no candidate
    # result type carries a source-byte digest or a MEASURED evidence assertion.
    view_source = (ROOT / "src/vip_fvs/source_scope_view.py").read_text()
    policy_source = (ROOT / "src/vip_fvs/scope_enumeration_policy.py").read_text()
    results["stale_locator_cannot_grant_content_authority"] = (
        "source_sha256" not in view_source
        and "MEASURED" not in view_source
        and "source_sha256" not in policy_source
        and "MEASURED" not in policy_source
    )
    # A forged stability lease is rejected even when membership generations match.
    assert STABILITY_LEASE_SUPPORTED is False
    try:
        resolve_stable_source_view(adapter(proof_kind="STABILITY_LEASE"), source_scope_id="scope:a")
    except SourceScopeViewRefused as exc:
        assert exc.code == "UNSTABLE_SOURCE_VIEW"
        results["locator_equality_cannot_imply_stable_lease"] = True
    else:
        results["locator_equality_cannot_imply_stable_lease"] = False
    # Candidate source-view acquisition fails closed on a mismatching view digest.
    try:
        resolve_stable_source_view(adapter(corrupt=True), source_scope_id="scope:a")
    except SourceScopeViewRefused as exc:
        assert exc.code == "SOURCE_VIEW_MISMATCH"
        results["mismatching_view_bytes_fail_closed"] = True
    else:
        results["mismatching_view_bytes_fail_closed"] = False
    # C03 Task3/4 acquire and authorize a view; they expose no byte-consumption
    # API. Missing/mismatching media bytes therefore cannot pass through them as
    # content authority. The core locator contract independently requires fail-closed.
    results["missing_or_mismatching_media_bytes_fail_closed"] = (
        "source_sha256" not in view_source
        and "open(" not in view_source
        and "read_bytes" not in view_source
        and "MEASURED" not in policy_source
    )
    assert all(results.values()), results
    return results


if __name__ == "__main__":
    outcomes = run()
    print(json.dumps({"status": "PASS", "probes": outcomes}, sort_keys=True))
