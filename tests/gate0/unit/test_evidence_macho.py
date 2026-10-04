"""Gate-0 Revision-18 Task-2 oracles for the project-owned closed Mach-O parser.

Every parameter id in this module is the exact plan-owned id from
``§7 Plan-owned exact new-test inventory``.  The node ids are therefore a binding
part of the contract: ``test_header64_exact_layout``,
``test_numeric_policy_count_54_and_structure_count_43``,
``test_unknown_command_default_reject``, ``test_external_parser_knowledge_cannot_widen``
plus the five parameter families whose ids come from ``evidence_dag_fixtures``.

The fixture case tables are derived from the production parser's own closed
policy/structural tables, so the case *inventory* cannot drift from the
implementation, and this module asserts the parser's behaviour through its closed
native-parser entry.  A wrong constant inside those tables is therefore not
falsifiable by this suite alone: this module pins the node-id identity and the
table cross-checks, the tables are verified value-for-value against the approved
specification during independent review, and the two count-offset defects found by
that review were confirmed and fixed without adding a node (the plan-owned node-id
set for this file is exactly 222).
"""
from __future__ import annotations

import struct

import pytest

from gate0.feasibility import macos_stage_b_evidence_constants as c
from gate0.feasibility.macos_stage_b_evidence_macho import (
    MACHO_CONTAINER_SLICE_POLICY_V1,
    MACHO_CPU_TYPE_ARM64,
    MACHO_NATIVE_CONTAINER_PARSE_V1,
    MACHO_SUPPORTED_THIN_MAGIC,
    macho_container_slice_disposition,
)
from tests.gate0.unit.evidence_dag_fixtures import (
    ACCEPTED_COMMAND_VALUES,
    FAT_STRUCTURE_CASES,
    HEADER64_CASES,
    REJECTED_COMMAND_VALUES,
    STRUCTURAL_COMMAND_CASES,
    build_minimal_command_fixture,
    build_structural_case_bytes,
    evidence_command_policy_table,
    evidence_command_structure_table,
    execute_fat_structure_case,
    execute_header64_case,
    exercise_command_fixture,
    make_thin_arm64,
)

_FAILURE = c.EvidenceFailureCode.DEPENDENCY_INVENTORY_DERIVATION_INVALID


# --------------------------------------------------------------------------
# Singletons
# --------------------------------------------------------------------------

def test_header64_exact_layout():
    image = make_thin_arm64(ncmds=0, commands=b"")
    parsed = MACHO_NATIVE_CONTAINER_PARSE_V1(image)
    assert parsed.header.magic == 0xFEEDFACF
    assert parsed.selected_slice_length == 32
    assert parsed.selected_slice_offset == 0
    assert parsed.header.cputype == MACHO_CPU_TYPE_ARM64
    assert parsed.header.ncmds == 0
    assert parsed.header.sizeofcmds == 0
    assert parsed.load_commands == ()
    assert parsed.dependency_edges == ()


def test_numeric_policy_count_54_and_structure_count_43():
    policy = evidence_command_policy_table()
    assert len(policy) == 54
    assert len(evidence_command_structure_table()) == 43
    assert len(ACCEPTED_COMMAND_VALUES) == 43
    assert len(REJECTED_COMMAND_VALUES) == 11
    accepted = frozenset(ACCEPTED_COMMAND_VALUES)
    rejected = frozenset(REJECTED_COMMAND_VALUES)
    assert not accepted & rejected
    policy_values = frozenset(value for value, _, _ in policy)
    assert accepted | rejected == policy_values
    assert accepted == frozenset(evidence_command_structure_table())
    for value, _, disposition in policy:
        if value in rejected:
            assert disposition is c.LoadCommandDisposition.REJECT_UNSUPPORTED


def test_unknown_command_default_reject():
    for value in (0x00000000, 0x000000FF, 0xDEADBEEF, 0xFFFFFFFF):
        assert value not in {row[0] for row in evidence_command_policy_table()}
        with pytest.raises(c.EvidenceDagError) as exc:
            exercise_command_fixture(struct.pack("<II", value, 8))
        assert exc.value.code is _FAILURE


def test_external_parser_knowledge_cannot_widen():
    # Only the exact listed first-four-byte encodings are admitted, and exactly one
    # container row is supported for thin images.  A generic parser's willingness to
    # accept extra Mach-O encodings must not widen the closed project table.
    listed = {row[0] for row in MACHO_CONTAINER_SLICE_POLICY_V1}
    assert len(listed) == 8
    assert sum(1 for row in MACHO_CONTAINER_SLICE_POLICY_V1 if row[2] == "SUPPORTED") == 3
    assert macho_container_slice_disposition(MACHO_SUPPORTED_THIN_MAGIC) == (
        "MH_MAGIC_64", "SUPPORTED")
    for extended in (b"\xcf\xfa\xed\xff", b"\xce\xfa\xed\xff", b"\x00\x00\x00\x00",
                     b"\xca\xfe\xba\xc0"):
        assert extended not in listed
        assert macho_container_slice_disposition(extended) == (None, "REJECT_UNSUPPORTED")
    # A supported magic with an unlisted command must still fail closed: parser
    # recognition of a numeric value cannot promote it.
    unlisted = struct.pack("<II", 0x000000FE, 8)
    with pytest.raises(c.EvidenceDagError) as exc:
        exercise_command_fixture(unlisted)
    assert exc.value.code is _FAILURE


# --------------------------------------------------------------------------
# Plan-owned parameter families
# --------------------------------------------------------------------------

@pytest.mark.parametrize(
    "command_value", ACCEPTED_COMMAND_VALUES, ids=lambda v: f"0x{v:08x}")
def test_every_accepted_command_has_executable_minimal_fixture(command_value):
    observed = exercise_command_fixture(build_minimal_command_fixture(command_value))
    assert observed.accepted is True


@pytest.mark.parametrize(
    "command_value", REJECTED_COMMAND_VALUES, ids=lambda v: f"0x{v:08x}")
def test_every_rejected_numeric_policy_row_fails(command_value):
    with pytest.raises(c.EvidenceDagError) as exc:
        exercise_command_fixture(struct.pack("<II", command_value, 8))
    assert exc.value.code is c.EvidenceFailureCode.DEPENDENCY_INVENTORY_DERIVATION_INVALID


@pytest.mark.parametrize("case", STRUCTURAL_COMMAND_CASES, ids=lambda case: case.case_id)
def test_load_command_structure(case):
    observed = exercise_command_fixture(build_structural_case_bytes(case))
    if case.expected_accepted:
        assert observed.accepted is True
    else:
        assert observed.accepted is False
        assert observed.failure_code is _FAILURE


@pytest.mark.parametrize("case", HEADER64_CASES, ids=lambda case: case.case_id)
def test_header64_policy_row(case):
    assert execute_header64_case(case) == case.expected_success


@pytest.mark.parametrize("case", FAT_STRUCTURE_CASES, ids=lambda case: case.case_id)
def test_fat_structure_case(case):
    assert execute_fat_structure_case(case) == case.expected_success
