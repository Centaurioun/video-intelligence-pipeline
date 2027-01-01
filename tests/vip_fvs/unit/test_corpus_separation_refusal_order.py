"""Targeted refusal-code ordering and exception-chaining tests for corpus_separation."""
from __future__ import annotations

from pathlib import Path

import pytest
import test_corpus_separation as base

from vip_fvs import corpus_separation as cs


def _auth(revision_id: object = "candidate-c", source_sha256: str = "d" * 64) -> dict[str, object]:
    return {"source_revision_id": revision_id, "source_sha256": source_sha256}


def test_unexpected_evidence_field_refuses_before_evidence_state_guard() -> None:
    evidence = base._fixture()
    evidence["unexpected_field"] = True
    evidence["evidence_state"] = "NOT_SYNTHETIC"
    with pytest.raises(cs.CorpusSeparationError, match="DECLARATION_INVALID"):
        base._verify(evidence, _auth())


def test_invalid_checked_at_refuses_before_missing_membership_and_chains_cause() -> None:
    evidence = base._fixture()
    evidence.pop("evaluation_membership")
    with pytest.raises(cs.CorpusSeparationError, match="DECLARATION_INVALID") as exc_info:
        base._verify(evidence, _auth(), checked_at="not-a-timestamp")
    assert isinstance(exc_info.value.__cause__, ValueError)

    evidence = base._fixture()
    evidence.pop("evaluation_membership")
    with pytest.raises(cs.CorpusSeparationError, match="DECLARATION_INVALID"):
        base._verify(evidence, _auth(), checked_at="2026-01-01T00:00:00")


def test_attestation_required_precedes_candidate_identity_required() -> None:
    evidence = base._fixture()
    evidence.pop("evaluation_membership")
    evidence.pop("candidate")
    with pytest.raises(cs.CorpusSeparationError, match="ATTESTATION_REQUIRED"):
        base._verify(evidence, _auth())


def test_candidate_identity_required_precedes_other_missing_sections() -> None:
    evidence = base._fixture()
    evidence.pop("candidate")
    evidence.pop("policy_rights_refs")
    with pytest.raises(cs.CorpusSeparationError, match="CANDIDATE_IDENTITY_REQUIRED"):
        base._verify(evidence, _auth())


def test_label_version_unbound_precedes_rights_and_relation_coverage_refusals() -> None:
    evidence = base._fixture()
    evidence["label_version_refs"] = []
    evidence["policy_rights_refs"][0]["status"] = "REVOKED"
    evidence["candidate_relation"]["claimed_complete"] = False
    with pytest.raises(cs.CorpusSeparationError, match="LABEL_VERSION_UNBOUND"):
        base._verify(evidence, _auth())


def test_relation_coverage_precedes_digest_and_group_collisions() -> None:
    evidence = base._fixture()
    evidence["candidate"]["source_sha256"] = "a" * 64
    evidence["candidate_relation"]["nodes"].remove("candidate-c")
    with pytest.raises(cs.CorpusSeparationError, match="RELATION_COVERAGE_UNVERIFIED"):
        base._verify(evidence, _auth(source_sha256="a" * 64))


def test_digest_collision_precedes_group_collision() -> None:
    evidence = base._fixture()
    evidence["candidate"]["source_sha256"] = "a" * 64
    evidence["candidate_relation"]["edges"] = [["eval-a", "candidate-c"]]
    with pytest.raises(cs.CorpusSeparationError, match="DIGEST_COLLISION"):
        base._verify(evidence, _auth(source_sha256="a" * 64))


def test_resolve_artifact_missing_file_chains_oserror_and_rejects_empty_path(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    with pytest.raises(cs.CorpusSeparationError, match="EVIDENCE_INCOMPLETE") as exc_info:
        cs.resolve_artifact(root, "missing.json")
    assert isinstance(exc_info.value.__cause__, OSError)

    with pytest.raises(cs.CorpusSeparationError, match="OUTPUT_PATH_INVALID"):
        cs.resolve_artifact(root, "")


@pytest.mark.parametrize("node_count", [0, -1, True])
def test_validate_node_count_with_both_digests_current(node_count: int) -> None:
    attestation = base._verify(base._fixture(), _auth())
    coverage = attestation["candidate_relation_coverage"]
    coverage["declared_node_count"] = node_count
    # Exercise the count guard independently of either digest mismatch.
    projection = {key: attestation[key] for key in cs._ATTESTATION_INPUT_KEYS}
    projection["candidate_relation_coverage"] = {
        key: coverage[key] for key in (
            "declared_universe_digest", "declared_node_count", "claimed_coverage_status", "method_ref",
        )
    }
    attestation["deterministic_input_digest"] = base._digest(projection)
    body = dict(attestation)
    body.pop("attestation_digest")
    attestation["attestation_digest"] = base._digest(body)
    if node_count == 0:
        cs.validate_attestation(attestation)
        return
    with pytest.raises(cs.CorpusSeparationError, match="ATTESTATION_DIGEST_MISMATCH"):
        cs.validate_attestation(attestation)


def test_validate_attestation_chains_digest_error() -> None:
    bad = base._verify(base._fixture(), _auth())
    bad["corpus_id"] = float("nan")
    with pytest.raises(cs.CorpusSeparationError, match="ATTESTATION_DIGEST_MISMATCH") as exc_info:
        cs.validate_attestation(bad)
    assert isinstance(exc_info.value.__cause__, cs.CorpusSeparationError)
