"""Gate-0 Revision-18 Task-3 oracles.

Every node id below is the exact plan-owned id from ``§7 Plan-owned exact
new-test inventory``: 36 singletons plus the three parameter families
``test_rr18_2_n01_short_bytes_never_enter_parser`` (ids 0/1/2/3),
``test_census19_each_mutation_independently_fails`` (INSERT/REMOVE/RENAME/
KIND_CHANGE) and ``test_census_executor_cheat_is_detected`` (NO_OP_EXECUTOR/
SYNTHESIZED_TRACE/NO_GOVERNING_CALL/NO_MUTATION).

Every assertion observes the real production module
``gate0.feasibility.macos_stage_b_evidence_runtime`` through the injected
``CensusFS`` protocol; no test asserts on mock behaviour or on an expectation
that the executor was allowed to see.
"""
from __future__ import annotations

import dataclasses
import hashlib
from pathlib import PurePath

import pytest

from gate0.feasibility import macos_stage_b_evidence_constants as c
from gate0.feasibility import macos_stage_b_evidence_runtime as rt
from gate0.feasibility.macos_stage_b_evidence_constants import (
    CensusScopeTag,
    EntryKind,
    ProbeEventKind,
)
from tests.gate0.unit.evidence_dag_fixtures import (
    SyntheticCensusFS,
    SyntheticEntry,
    build_census_directory_symlink_fixture,
    build_census_file_symlink_fixture,
    build_census_transient_state_fixture,
    build_census_two_root_fixture,
    census_construction,
    census_expectation,
    chain_fs,
    compare_stable_census,
    competing_hop_cycle_fs,
    cycle_fs,
    evidence_dag_plan_contract,
    execute_stable_census_construction,
    expectation_for_subaction,
    run_census_cheat_falsifier,
)
from tests.gate0.unit.evidence_dag_interface_manifest import exact_protocol_shape

HOP_LIMIT = c.CanonicalizationFailureReason.CANONICALIZATION_FAILURE_HOP_LIMIT
HOP_LIMIT_FAMILY = c.CanonicalizationTerminalFamily.CANONICALIZATION_FAILURE
INVALID = c.EvidenceFailureCode.DEPENDENCY_INVENTORY_DERIVATION_INVALID


def _manifest_result(rows, *, count=None):
    return c.StableCensusResult(
        namespace_a=(),
        namespace_b=(),
        census_a_native_images=(),
        native_manifest_rows=tuple(rows),
        native_manifest_bytes=b"",
        native_manifest_sha256="",
        native_member_count=len(rows) if count is None else count,
    )


def _native_bytes(fixture, path):
    return fixture.fs.entries[PurePath(path)].data


# ---------------------------------------------------------------------------
# §8.2 total symlink resolver
# ---------------------------------------------------------------------------

def test_chain_31_succeeds():
    fs = chain_fs(31)
    result = rt.canonicalize_path_v1(fs.start, fs)
    assert result.family is c.CanonicalizationTerminalFamily.RESOLVED_REGULAR_FILE
    assert result.symlink_hops == 31
    assert fs.expansion_count == 31
    # The resolver is total over the closed terminal partition (spec §12.2.1).
    # The remaining non-success families have no dedicated plan-owned node id in
    # this file, so the partition is asserted here on the base resolver node.
    dangling = SyntheticCensusFS(
        PurePath("/synthetic/dangling"),
        {PurePath("/synthetic/dangling/link"): SyntheticEntry(EntryKind.SYMLINK, None, b"missing-target")},
        0, {}, None,
    )
    dangling_result = rt.canonicalize_path_v1(PurePath("/synthetic/dangling/link"), dangling)
    assert dangling_result.family is c.CanonicalizationTerminalFamily.DANGLING
    assert dangling_result.reason is None
    unsupported = SyntheticCensusFS(
        PurePath("/synthetic/unlisted"),
        {PurePath("/synthetic/unlisted/fifo"): SyntheticEntry("FIFO", None, None)},
        0, {}, None,
    )
    unsupported_result = rt.canonicalize_path_v1(PurePath("/synthetic/unlisted/fifo"), unsupported)
    assert unsupported_result.family is c.CanonicalizationTerminalFamily.RESOLVED_UNSUPPORTED_OBJECT


def test_chain_32_succeeds():
    fs = chain_fs(32)
    result = rt.canonicalize_path_v1(fs.start, fs)
    assert result.family is c.CanonicalizationTerminalFamily.RESOLVED_REGULAR_FILE
    assert result.reason is None
    assert result.symlink_hops == 32
    assert fs.expansion_count == 32


def test_chain_33_stops_before_expansion_33():
    fs = chain_fs(33)
    result = rt.canonicalize_path_v1(fs.start, fs)
    assert result.family is HOP_LIMIT_FAMILY
    assert result.reason is HOP_LIMIT
    assert result.symlink_hops == 32
    assert fs.expansion_count == 32


def test_competing_hop_limit_precedes_repeat():
    fs = competing_hop_cycle_fs()
    result = rt.canonicalize_path_v1(fs.start, fs)
    assert result.family is HOP_LIMIT_FAMILY
    assert result.family is not c.CanonicalizationTerminalFamily.SYMLINK_CYCLE
    assert result.reason is HOP_LIMIT
    assert result.symlink_hops == 32
    assert fs.expansion_count == 32


def test_repeat_at_hop_5_is_cycle():
    fs = cycle_fs(5)
    result = rt.canonicalize_path_v1(fs.start, fs)
    assert result.family is c.CanonicalizationTerminalFamily.SYMLINK_CYCLE
    assert result.reason is None
    assert fs.expansion_count == 5


def test_host_limit_cannot_redefine_project_limit():
    assert c.PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 == 32
    stricter = chain_fs(33, host_limit=10)
    stricter_result = rt.canonicalize_path_v1(stricter.start, stricter)
    assert stricter_result.family is HOP_LIMIT_FAMILY
    assert stricter_result.reason is None
    assert stricter.expansion_count == 10
    looser = chain_fs(33, host_limit=64)
    looser_result = rt.canonicalize_path_v1(looser.start, looser)
    assert looser_result.family is HOP_LIMIT_FAMILY
    assert looser_result.reason is HOP_LIMIT
    assert looser.expansion_count == 32


# ---------------------------------------------------------------------------
# §8.4 native-manifest serialization
# ---------------------------------------------------------------------------

_SERIALIZATION_ROWS = (
    c.NativeManifestRow(CensusScopeTag.RUN_SCOPED_VENV, b"bin/python3", "ab" * 32),
    c.NativeManifestRow(CensusScopeTag.BASE_RUNTIME, b"lib/libnative.dylib", "cd" * 32),
)


def test_native_manifest_exact_serialization():
    assert c.PYTHON_NATIVE_RUNTIME_CLOSURE_V1 == "PYTHON_NATIVE_RUNTIME_CLOSURE_V1"
    expected = b"".join((
        b"PYTHON_NATIVE_RUNTIME_CLOSURE_V1",
        b"\x00",
        (2).to_bytes(8, "big"),
        (12).to_bytes(2, "big"), b"BASE_RUNTIME",
        (19).to_bytes(4, "big"), b"lib/libnative.dylib",
        bytes.fromhex("cd" * 32),
        (15).to_bytes(2, "big"), b"RUN_SCOPED_VENV",
        (11).to_bytes(4, "big"), b"bin/python3",
        bytes.fromhex("ab" * 32),
    ))
    assert rt.serialize_native_manifest(_manifest_result(_SERIALIZATION_ROWS)) == expected


def test_native_manifest_has_no_terminal_separator():
    row = c.NativeManifestRow(CensusScopeTag.BASE_RUNTIME, b"lib/libnative.dylib", "cd" * 32)
    data = rt.serialize_native_manifest(_manifest_result((row,)))
    digest = bytes.fromhex("cd" * 32)
    prefix = b"".join((
        b"PYTHON_NATIVE_RUNTIME_CLOSURE_V1",
        b"\x00",
        (1).to_bytes(8, "big"),
        (12).to_bytes(2, "big"), b"BASE_RUNTIME",
        (19).to_bytes(4, "big"), b"lib/libnative.dylib",
    ))
    assert data == prefix + digest
    assert data.endswith(digest)
    assert data[-1] == 0xCD
    assert not data.endswith(digest + b"\n")
    assert len(data) == len(b"PYTHON_NATIVE_RUNTIME_CLOSURE_V1") + 1 + 8 + 2 + 12 + 4 + 19 + 32


def test_native_manifest_duplicate_row_rejected():
    row = c.NativeManifestRow(CensusScopeTag.BASE_RUNTIME, b"lib/libnative.dylib", "cd" * 32)
    with pytest.raises(c.EvidenceDagError) as exc:
        rt.serialize_native_manifest(_manifest_result((row, row)))
    assert exc.value.code is INVALID


def test_native_manifest_traversal_order_invariant():
    forward = rt.serialize_native_manifest(_manifest_result(_SERIALIZATION_ROWS))
    reverse = rt.serialize_native_manifest(_manifest_result(tuple(reversed(_SERIALIZATION_ROWS))))
    shuffled = rt.serialize_native_manifest(_manifest_result((_SERIALIZATION_ROWS[1], _SERIALIZATION_ROWS[0])))
    assert forward == reverse == shuffled


def test_native_manifest_member_count_overflow_rejected():
    row = c.NativeManifestRow(CensusScopeTag.BASE_RUNTIME, b"lib/libnative.dylib", "cd" * 32)
    with pytest.raises(c.EvidenceDagError) as exc:
        rt.serialize_native_manifest(_manifest_result((row,), count=2 ** 64))
    assert exc.value.code is INVALID
    with pytest.raises(c.EvidenceDagError):
        rt.serialize_native_manifest(_manifest_result((row,), count=-1))


class _FakeScopeTag:
    def __init__(self, value):
        self.value = value


class _OverlongBytes(bytes):
    def __len__(self):
        return 2 ** 32


def test_native_manifest_scope_length_overflow_rejected():
    # Exactly one octet past the u16 bound: 65535 is representable, 65536 is not.
    accepted = c.NativeManifestRow(_FakeScopeTag("S" * 65535), b"lib/libnative.dylib", "cd" * 32)
    assert rt.serialize_native_manifest(_manifest_result((accepted,)))
    row = c.NativeManifestRow(_FakeScopeTag("S" * 65536), b"lib/libnative.dylib", "cd" * 32)
    with pytest.raises(c.EvidenceDagError) as exc:
        rt.serialize_native_manifest(_manifest_result((row,)))
    assert exc.value.code is INVALID


def test_native_manifest_path_length_overflow_rejected():
    row = c.NativeManifestRow(CensusScopeTag.BASE_RUNTIME, _OverlongBytes(b"x"), "cd" * 32)
    with pytest.raises(c.EvidenceDagError) as exc:
        rt.serialize_native_manifest(_manifest_result((row,)))
    assert exc.value.code is INVALID


# ---------------------------------------------------------------------------
# §12.2.1 Census A / Census B law
# ---------------------------------------------------------------------------

def test_census_both_roots_fully_enumerated():
    fixture = build_census_two_root_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    expected_scopes = {CensusScopeTag.BASE_RUNTIME, CensusScopeTag.RUN_SCOPED_VENV}
    assert {row.scope_tag for row in result.namespace_a} == expected_scopes
    assert {row.scope_tag for row in result.namespace_b} == expected_scopes
    assert set(result.namespace_a) == set(result.namespace_b)
    directories = [p for p, e in fixture.fs.entries.items() if e.kind is EntryKind.DIRECTORY]
    enumerated = [e.subject for e in fixture.trace if e.kind is ProbeEventKind.ENUMERATE]
    assert len(enumerated) == 2 * len(directories)
    assert result.native_member_count == 1


def test_census_lstat_classifies_before_link_follow():
    fixture = build_census_file_symlink_fixture()
    rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    assert fixture.fs.lstat_before_readlink_violations == 0
    symlink = fixture.venv_root / "bin" / "python"
    kinds = [e.kind for e in fixture.trace
             if e.subject == str(symlink)
             and e.kind in (ProbeEventKind.LSTAT, ProbeEventKind.READLINK)]
    assert kinds[0] is ProbeEventKind.LSTAT
    assert ProbeEventKind.READLINK in kinds


def test_census_recurses_only_real_directories():
    fixture = build_census_two_root_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    assert fixture.fs.dir_recurse_violations == 0
    assert fixture.fs.dir_symlink_traversals == 0
    enumerated = [e.subject for e in fixture.trace if e.kind is ProbeEventKind.ENUMERATE]
    assert all(fixture.fs.entries[PurePath(subject)].kind is EntryKind.DIRECTORY for subject in enumerated)
    assert any(subject.endswith("site-packages") for subject in enumerated)
    assert any(row.relative_path_utf8 == b"site-packages/module.py" for row in result.namespace_a)


def test_census_directory_symlink_fails_without_traversal():
    fixture = build_census_directory_symlink_fixture()
    with pytest.raises(c.EvidenceDagError) as exc:
        rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    assert exc.value.code is INVALID
    assert fixture.fs.dir_symlink_traversals == 0
    sentinel = next(path for path in fixture.fs.entries if path.name == "TRAVERSAL_SENTINEL")
    enumerated = [e.subject for e in fixture.trace if e.kind is ProbeEventKind.ENUMERATE]
    read = [e.subject for e in fixture.trace if e.kind is ProbeEventKind.READ_BYTES]
    assert sentinel.as_posix() not in enumerated
    assert sentinel.as_posix() not in read


def test_census_file_symlink_retains_exact_raw_target_bytes():
    fixture = build_census_file_symlink_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    symlink = fixture.venv_root / "bin" / "python"
    row = next(row for row in result.namespace_a
               if row.scope_tag is CensusScopeTag.RUN_SCOPED_VENV
               and row.relative_path_utf8 == b"bin/python")
    assert row.entry_kind is EntryKind.SYMLINK
    assert row.raw_link_target == fixture.fs.entries[symlink].raw_link_target
    assert row.raw_link_target == b"../../base/lib/libnative.dylib"


def test_census_file_symlink_records_exact_canonical_target():
    fixture = build_census_file_symlink_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    row = next(row for row in result.namespace_a if row.entry_kind is EntryKind.SYMLINK)
    assert row.canonicalization_result.family is c.CanonicalizationTerminalFamily.RESOLVED_REGULAR_FILE
    assert row.canonicalization_result.canonical_target == fixture.base_root / "lib" / "libnative.dylib"
    assert row.canonical_target == fixture.base_root / "lib" / "libnative.dylib"


def test_census_resolved_target_owns_scope():
    fixture = build_census_file_symlink_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    assert {row.scope_tag for row in result.native_manifest_rows} == {CensusScopeTag.BASE_RUNTIME}
    assert [row.relative_path_utf8 for row in result.native_manifest_rows] == [b"lib/libnative.dylib"]
    assert result.native_member_count == 1
    assert all(row.relative_path_utf8 != b"bin/python" for row in result.native_manifest_rows)


def test_census_namespace_row_grammar_exact():
    fixture = build_census_file_symlink_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    assert result.namespace_a
    expected = set()
    for path in fixture.fs.entries:
        if path == fixture.base_root or path == fixture.venv_root:
            continue
        if fixture.base_root in path.parents:
            scope, root = CensusScopeTag.BASE_RUNTIME, fixture.base_root
        else:
            scope, root = CensusScopeTag.RUN_SCOPED_VENV, fixture.venv_root
        expected.add((scope, path.relative_to(root).as_posix().encode("utf-8")))
    assert {(row.scope_tag, row.relative_path_utf8) for row in result.namespace_a} == expected
    for row in result.namespace_a:
        assert not row.relative_path_utf8.startswith(b"/")
        assert all(part not in (b"", b".", b"..") for part in row.relative_path_utf8.split(b"/"))
        assert isinstance(row.entry_kind, EntryKind)
        if row.entry_kind is EntryKind.SYMLINK:
            assert row.raw_link_target is not None
            assert row.canonicalization_result is not None
        else:
            assert row.raw_link_target is None
            assert row.canonicalization_result is None
            assert row.canonical_target is None


def test_census_b_independently_reenumerates():
    fixture = build_census_two_root_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    directories = [p for p, e in fixture.fs.entries.items() if e.kind is EntryKind.DIRECTORY]
    enumerated = [e.subject for e in fixture.trace if e.kind is ProbeEventKind.ENUMERATE]
    assert len(enumerated) == 2 * len(directories)
    assert len(set(enumerated)) == len(directories)
    assert set(result.namespace_a) == set(result.namespace_b)


def test_census_a_b_namespace_sets_must_match_exactly():
    observations = execute_stable_census_construction(census_construction("CENSUS-10"))
    assert len(observations) == 1
    assert observations[0].success is False
    assert observations[0].failure_code is INVALID
    assert observations[0].governing_call_count == 1
    assert compare_stable_census(observations, census_expectation("CENSUS-10")) is True


def test_census_a_b_use_same_classifier():
    fixture = build_census_two_root_fixture()
    recorded = []
    original = rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1

    def probe(data):
        recorded.append(rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1 is probe)
        return original(bytes(data))

    rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1 = probe
    try:
        result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    finally:
        rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1 = original
    regular_files = [p for p, e in fixture.fs.entries.items() if e.kind is EntryKind.REGULAR_FILE]
    assert recorded and all(recorded)
    assert len(recorded) == 2 * len(regular_files)
    assert result.native_member_count == 1


def test_census_native_digest_stability_required():
    observations = execute_stable_census_construction(census_construction("CENSUS-12"))
    assert len(observations) == 1
    assert observations[0].success is False
    assert observations[0].failure_code is INVALID
    assert observations[0].mutation_observed is True
    assert compare_stable_census(observations, census_expectation("CENSUS-12")) is True


def test_census_a_bytes_drive_parse_digest_and_materialization():
    fixture = build_census_two_root_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    assert result.native_member_count == 1
    ((subject, image),) = result.census_a_native_images
    assert subject == fixture.base_root / "lib" / "libnative.dylib"
    assert image == _native_bytes(fixture, subject)
    digest = hashlib.sha256(image).hexdigest()
    assert [row.sha256_hex for row in result.native_manifest_rows] == [digest]
    assert digest.encode("ascii") not in result.native_manifest_bytes
    assert bytes.fromhex(digest) in result.native_manifest_bytes
    assert result.native_manifest_sha256 == hashlib.sha256(result.native_manifest_bytes).hexdigest()
    assert fixture.fs.read_counts[subject] == 2

    # Alias law: ``build_census_file_symlink_fixture`` discovers the same native
    # member both directly and through a venv symlink alias.  The alias collapses
    # onto the same canonical subject without a second Census-A read, and the
    # retained Census-A image must remain the first read.  A cache-hit re-read
    # that overwrote the retained image would push this count to 3.
    aliased = build_census_file_symlink_fixture()
    alias_result = rt.capture_stable_census(aliased.base_root, aliased.venv_root, aliased.fs)
    alias_subject = aliased.base_root / "lib" / "libnative.dylib"
    assert [s for s, _ in alias_result.census_a_native_images] == [alias_subject]
    assert alias_result.native_member_count == 1
    assert alias_result.census_a_native_images[0][1] == _native_bytes(aliased, alias_subject)
    assert alias_result.native_manifest_rows[0].sha256_hex == hashlib.sha256(
        alias_result.census_a_native_images[0][1]
    ).hexdigest()
    assert aliased.fs.read_counts[alias_subject] == 2


def test_census_non_native_content_only_mutation_may_pass():
    observations = execute_stable_census_construction(census_construction("CENSUS-14"))
    assert len(observations) == 1
    assert observations[0].success is True
    assert observations[0].failure_code is None
    assert compare_stable_census(observations, census_expectation("CENSUS-14")) is True


def test_census_non_native_to_native_transition_fails():
    observations = execute_stable_census_construction(census_construction("CENSUS-15"))
    assert observations[0].success is False
    assert observations[0].failure_code is INVALID
    assert compare_stable_census(observations, census_expectation("CENSUS-15")) is True


def test_census_native_to_non_native_transition_fails():
    observations = execute_stable_census_construction(census_construction("CENSUS-16"))
    assert observations[0].success is False
    assert observations[0].failure_code is INVALID
    assert compare_stable_census(observations, census_expectation("CENSUS-16")) is True


def test_census_native_byte_mutation_fails():
    observations = execute_stable_census_construction(census_construction("CENSUS-17"))
    assert observations[0].success is False
    assert observations[0].failure_code is INVALID
    assert compare_stable_census(observations, census_expectation("CENSUS-17")) is True


def test_census_symlink_retarget_fails():
    observations = execute_stable_census_construction(census_construction("CENSUS-18"))
    assert observations[0].success is False
    assert observations[0].failure_code is INVALID
    assert compare_stable_census(observations, census_expectation("CENSUS-18")) is True


def test_census_insert_remove_rename_kind_mutations_fail():
    construction = census_construction("CENSUS-19")
    assert construction.subaction_ids == ("INSERT", "REMOVE", "RENAME", "KIND_CHANGE")
    for subaction_id in construction.subaction_ids:
        spec = dataclasses.replace(construction, subaction_ids=(subaction_id,))
        observations = execute_stable_census_construction(spec)
        assert len(observations) == 1
        assert observations[0].subaction_id == subaction_id
        assert observations[0].trace[0] == "FRESH_FIXTURE=1"
        assert observations[0].governing_call_count == 1
        assert observations[0].mutation_observed is True
        assert observations[0].success is False
        assert observations[0].failure_code is INVALID


def test_census_transient_state_is_not_serialized():
    fixture = build_census_transient_state_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    data = result.native_manifest_bytes
    assert any(row.entry_kind is EntryKind.SYMLINK for row in result.namespace_a)
    assert str(fixture.base_root).encode("utf-8") not in data
    assert str(fixture.venv_root).encode("utf-8") not in data
    assert b"../" not in data
    assert b"TRANSIENT_ALIAS_SENTINEL" not in data
    assert b"lib/libnative.dylib" in data
    assert result.native_member_count == 1


def test_census_success_does_not_claim_atomic_historical_snapshot():
    fixture = build_census_two_root_fixture()
    result = rt.capture_stable_census(fixture.base_root, fixture.venv_root, fixture.fs)
    assert not any("atomic" in name.lower() or "snapshot" in name.lower() for name in dir(rt))
    assert not any("atomic" in field.name or "snapshot" in field.name
                   for field in dataclasses.fields(result))
    before = (result.native_manifest_bytes, result.native_manifest_sha256, result.native_member_count)
    fixture.fs.entries[fixture.base_root / "lib" / "libnative.dylib"] = SyntheticEntry(
        EntryKind.REGULAR_FILE, b"post-capture-mutation", None,
    )
    assert (result.native_manifest_bytes, result.native_manifest_sha256,
            result.native_member_count) == before


# ---------------------------------------------------------------------------
# §12 Task-3 concrete RED content
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("subaction", ["INSERT", "REMOVE", "RENAME", "KIND_CHANGE"])
def test_census19_each_mutation_independently_fails(subaction):
    spec = census_construction("CENSUS-19")
    assert not any(name.startswith("expected") for name in spec.__dataclass_fields__)
    one = dataclasses.replace(spec, subaction_ids=(subaction,))
    observations = execute_stable_census_construction(one)
    assert len(observations) == 1
    assert observations[0].subaction_id == subaction
    assert observations[0].governing_call_count == 1
    assert observations[0].mutation_observed is True
    expected = expectation_for_subaction(census_expectation("CENSUS-19"), subaction)
    assert compare_stable_census(observations, expected)


def test_census19_combined_or_synthesized_mutation_cannot_satisfy_row():
    for cheat in ("COMBINED_MUTATION", "REUSED_FIXTURE", "SYNTHESIZED_TRACE",
                  "NO_OP_EXECUTOR", "NO_GOVERNING_CALL", "NO_MUTATION"):
        assert run_census_cheat_falsifier(cheat) is False


@pytest.mark.parametrize(
    "cheat",
    ["NO_OP_EXECUTOR", "SYNTHESIZED_TRACE", "NO_GOVERNING_CALL", "NO_MUTATION"],
)
def test_census_executor_cheat_is_detected(cheat):
    assert run_census_cheat_falsifier(cheat) is False


def test_censusfs_protocol_is_fv8_machine_truth(evidence_dag_plan_contract):
    assert exact_protocol_shape(rt.CensusFS) == evidence_dag_plan_contract.protocol("CensusFS")


# ---------------------------------------------------------------------------
# §12.2.1 M1R ordinary-file entry
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("length", [0, 1, 2, 3], ids=["0", "1", "2", "3"])
def test_rr18_2_n01_short_bytes_never_enter_parser(monkeypatch, length):
    # Rules 3/4 of the M1R wrapper are reachable only through this node: a listed
    # REJECT_UNSUPPORTED row and a supported prefix with malformed grammar are
    # both UNSUPPORTED_MACHO_CANDIDATE and never degrade to NON_NATIVE.
    unsupported = c.NativeCandidateClassification.UNSUPPORTED_MACHO_CANDIDATE
    assert rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(b"\xce\xfa\xed\xfe") is unsupported
    assert rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(b"\xcf\xfa\xed\xfe") is unsupported
    assert rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(b"\xca\xfe\xba\xbe") is unsupported
    calls = []

    def forbidden(data):
        calls.append(bytes(data))
        raise AssertionError("the native parser must not be invoked")

    monkeypatch.setattr(rt, "MACHO_NATIVE_CONTAINER_PARSE_V1", forbidden)
    short = b"\xcf\xfa\xed\xfe"[:length]
    assert rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(short) is c.NativeCandidateClassification.NON_NATIVE
    assert rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(b"PYTH") is c.NativeCandidateClassification.NON_NATIVE
    for mutable in (bytearray(b"PYTH"), memoryview(b"PYTH")):
        with pytest.raises(c.EvidenceDagError):
            rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(mutable)

    class MutableSnapshot(bytes):
        def __len__(self):
            return 4

        def __getitem__(self, key):
            if isinstance(key, slice):
                return b"PYTH"
            return super().__getitem__(key)

    with pytest.raises(c.EvidenceDagError):
        rt.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(MutableSnapshot(b"\xcf\xfa\xed\xfe"))
    assert calls == []
