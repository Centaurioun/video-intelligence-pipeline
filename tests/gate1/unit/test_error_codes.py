"""Machine-readable closed error vocabulary (Root-E-internal plan compliance).

The approved plan requires closed error codes (Task 1 Step 3), a named ``Gate1Error``
code (Task 3 Step 1), and a stable failure code (Task 10). These tests assert
``exc.value.code`` itself, not merely a regex match on the detail string.
"""

import re
from pathlib import Path

import pytest

from gate1.accounting import account_units, freeze_population
from gate1.control import require_synthetic_mode
from gate1.descriptors import validate_descriptor
from gate1.errors import ErrorCode, Gate1Error
from gate1.lineage import ArtifactNode, ArtifactRef, ArtifactRegistry, Stage, validate_lineage
from gate1.splits import FrozenSplit, SourceRecord, SourceRelation, validate_split
from gate1.types import ByteIdentity, SourceOccurrenceId, SourceRevisionId, UnitId

SRC_ROOT = Path(__file__).parents[3] / "src" / "gate1"


def descriptor(**updates):
    value = {
        "capability_id": "cap-a",
        "capability_revision": "rev-a",
        "operation": "embed_text",
        "input_modalities": [{"modality": "text", "mode": "query"}],
        "output_modalities": [{"modality": "vector"}],
        "config_digest": "a" * 64,
        "provenance_refs": [{"artifact_id": "prov-a"}],
        "fixture_kind": "SYNTHETIC",
        "runtime_status": "NOT_OBSERVED",
    }
    value.update(updates)
    return value


def test_every_emitted_code_is_a_member_of_the_closed_vocabulary():
    """A literal code missing from ErrorCode raises ValueError, not Gate1Error."""
    emitted = set()
    for module in SRC_ROOT.glob("*.py"):
        emitted.update(re.findall(r'(?:_fail|_invalid)\("([A-Z][A-Z0-9_]+)"', module.read_text()))
    assert emitted, "expected literal named codes in the product surface"
    vocabulary = {member.value for member in ErrorCode}
    assert sorted(code for code in emitted if code not in vocabulary) == []


@pytest.mark.parametrize("code,trigger", [
    ("SYNTHETIC_RESOLUTION_FORBIDDEN",
     lambda: validate_descriptor(descriptor(runtime_status="OBSERVED"))),
    ("MODE_OUT_OF_SCOPE", lambda: require_synthetic_mode("REAL")),
    ("UNIT_DISPOSITION_BIJECTION",
     lambda: account_units(freeze_population([UnitId("u1")], []), [])),
    ("LABEL_FIREWALL_VIOLATION",
     lambda: validate_lineage(
         ArtifactRegistry([
             ArtifactNode("rank-1", Stage.RANKING, input_refs=(ArtifactRef("labels-v1"),)),
             ArtifactNode("labels-v1", Stage.EVALUATION, payload={"values": [1, 0]}),
         ]), ["rank-1"], Stage.RANKING)),
    ("SOURCE_SPLIT_OVERLAP",
     lambda: validate_split(
         FrozenSplit((
             SourceRecord(SourceOccurrenceId("a"), SourceRevisionId("r1"),
                          ByteIdentity("SHA-256", "a" * 64, 4), (), "DEVELOPMENT"),
             SourceRecord(SourceOccurrenceId("b"), SourceRevisionId("r2"),
                          ByteIdentity("SHA-256", "a" * 64, 4), (), "EVALUATION"),
         )), ())),
])
def test_plan_mandated_codes_are_machine_readable(code, trigger):
    with pytest.raises(Gate1Error) as caught:
        trigger()
    assert caught.value.code == ErrorCode(code)
    assert caught.value.code is not ErrorCode.INVALID_DOMAIN_VALUE
    # Human-readable context is retained separately from the machine-readable code.
    assert isinstance(caught.value.detail, str)


def test_plan_mandated_source_split_overlap_name_replaces_the_old_wording():
    assert ErrorCode.SOURCE_SPLIT_OVERLAP.value == "SOURCE_SPLIT_OVERLAP"
    assert "SOURCE_SPLIT_LEAKAGE" not in {member.value for member in ErrorCode}
    assert "SOURCE_SPLIT_LEAKAGE" not in (SRC_ROOT / "splits.py").read_text()
    assert SourceRelation is not None
