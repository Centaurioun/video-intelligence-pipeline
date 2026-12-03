"""Small synthetic corpus-separation inputs shared by tests."""
from __future__ import annotations

import hashlib

from gate0.identity import opaque_id
from vip_fvs import corpus_separation as cs


def digest(value: object) -> str:
    return hashlib.sha256(cs.canonical_bytes(value)).hexdigest()


def reference() -> dict:
    return {
        "schema_version": "vip_fvs.corpus_separation_ref.v1",
        "artifact_id": "synthetic:evidence-1",
        "artifact_schema_version": "vip_fvs.corpus_separation_evidence.v1",
        "canonical_content_sha256": "0" * 64,
        "authorized_root_id": "synthetic-root",
        "issuer_policy_ref": "synthetic-policy:v1",
    }


def evidence() -> dict:
    inventory = [
        {"revision_id": "eval-a", "source_sha256": "a" * 64, "status": "INCLUDED"},
        {"revision_id": "dev-b", "source_sha256": "b" * 64, "status": "INCLUDED"},
    ]
    nodes = ["eval-a", "dev-b"]
    edges: list[list[str]] = []
    return {
        "schema_version": "vip_fvs.corpus_separation_evidence.v1",
        "artifact_id": "synthetic:evidence-1",
        "evidence_state": "SYNTHETIC_ONLY",
        "issuer_policy_ref": "synthetic-policy:v1",
        "run_id": "synthetic:run-1",
        "corpus_id": "synthetic:candidate-corpus",
        "inventory": {"records": inventory, "digest": digest(inventory), "run_id": "synthetic:run-1", "producer_id": "synthetic:gate0"},
        "relation_inventory": {"nodes": nodes, "edges": edges, "digest": digest({"nodes": nodes, "edges": edges}), "run_id": "synthetic:run-1", "producer_id": "synthetic:gate0"},
        "split": {"allocations": {opaque_id("component", ("eval-a",)): "EVALUATION",
                                   opaque_id("component", ("dev-b",)): "DEVELOPMENT"},
                  "relation_inventory_digest": digest({"nodes": nodes, "edges": edges}), "run_id": "synthetic:run-1", "producer_id": "synthetic:gate0"},
        "evaluation_membership": {"revision_ids": ["eval-a"], "count": 1, "run_id": "synthetic:run-1", "producer_id": "synthetic:gate0"},
        "development_membership": {"revision_ids": ["dev-b"], "count": 1, "run_id": "synthetic:run-1", "producer_id": "synthetic:gate0"},
        "label_version_refs": [{"artifact_id": "synthetic:labels", "digest": "c" * 64, "run_id": "synthetic:run-1", "producer_id": "synthetic:gate0"}],
        "policy_rights_refs": [{"artifact_id": "synthetic:rights", "status": "ALLOW", "run_id": "synthetic:run-1", "producer_id": "synthetic:gate0"}],
        "candidate": {"revision_id": "candidate-c", "source_sha256": "d" * 64},
        "candidate_relation": {"nodes": ["eval-a", "dev-b", "candidate-c"], "edges": [], "claimed_complete": True,
                               "method_ref": "synthetic:method:v1", "authorization_scope_digest": "0" * 64,
                               "run_id": "synthetic:run-1", "producer_id": "synthetic:relations",
                               "inventory_digest": "0" * 64, "split_digest": "0" * 64, "gate0_relation_digest": "0" * 64},
        "trust": {"issuer_ref": "synthetic:issuer", "acceptance_ref": "synthetic:acceptance:v1", "revocation_ref": "synthetic:revocation:v1", "accepted": True, "revoked": False,
                  "accepted_producer_ids": ["synthetic:gate0", "synthetic:relations"]},
    }


def trust_policy(content: dict, ref: dict) -> dict | None:
    """Explicit test-only allowlist bound to exact bytes and provenance."""
    trust = content.get("trust", {})
    accepted = (
        trust.get("issuer_ref") == "synthetic:issuer"
        and trust.get("acceptance_ref") == "synthetic:acceptance:v1"
        and ref.get("issuer_policy_ref") == "synthetic-policy:v1"
        and ref.get("artifact_id") == "synthetic:evidence-1"
        and ref.get("canonical_content_sha256") == digest(content)
        and content.get("run_id") == "synthetic:run-1"
        and trust.get("accepted_producer_ids") == ["synthetic:gate0", "synthetic:relations"]
        and trust.get("accepted") is True
        and trust.get("revoked") is False
    )
    if not accepted:
        return None
    return {"issuer_ref": "synthetic:issuer", "issuer_policy_ref": "synthetic-policy:v1",
            "artifact_id": "synthetic:evidence-1", "canonical_content_sha256": digest(content),
            "run_id": "synthetic:run-1", "accepted_producer_ids": ["synthetic:gate0", "synthetic:relations"],
            "acceptance_ref": "synthetic:acceptance:v1", "revocation_ref": "synthetic:revocation:v1",
            "accepted": True, "revoked": False, "evidence_state": "SYNTHETIC_ONLY"}
