from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace

import pytest

from vip_v2_portfolio.w24_l1 import ArmVerdict, ParentVerdict, aggregate_m4, validate_arm_h4
from vip_v2_portfolio.w24_schema import (
    EDGE_TRIPLES,
    NODE_IDS,
    ORIGINAL_DAG_SHA,
    ORIGINAL_DAG_PATH,
    ORIGINAL_SOURCE_REF,
    ORIGINAL_SOURCE_REF_HEAD,
    SCHEMA_VERSION,
    W24Contract,
    parse_w24_contract,
)


def _contract() -> W24Contract:
    dependencies: dict[str, list[dict[str, str]]] = {node_id: [] for node_id in NODE_IDS}
    for dependent, prerequisite, edge_type in EDGE_TRIPLES:
        dependencies[dependent].append(
            {"node": prerequisite, "edge": edge_type, "criterion": "synthetic B0 fixture"}
        )
    candidate = {
        "schema_version": SCHEMA_VERSION,
        "source_ref": ORIGINAL_SOURCE_REF,
        "source_ref_head": ORIGINAL_SOURCE_REF_HEAD,
        "dag_path": ORIGINAL_DAG_PATH,
        "dag_git_blob": ORIGINAL_DAG_SHA,
        "nodes": [
            {"id": node_id, "dependencies": dependencies[node_id]} for node_id in NODE_IDS
        ],
    }
    return parse_w24_contract(candidate, original_dag_sha=ORIGINAL_DAG_SHA)


def _evidence(arm: str = "V1", **overrides: object) -> Mapping[str, object]:
    value: dict[str, object] = {
        "status": "FINAL",
        "writer_id": f"writer-{arm}",
        "receipt_id": f"receipt-{arm}",
        "lease_id": f"lease-{arm}",
        "lease_class": "VERIFY:ARM",
        "reviewer_id": f"reviewer-{arm}",
        "source_reviewed": True,
        "unique_paths": (f"scripts/vip_v2_portfolio/{arm.lower()}_result.py",),
        "stale": False,
        "revoked": False,
        "overlap": False,
    }
    value.update(overrides)
    return value


def _verdict(
    arm: str, *, status: str = "FINAL", writer: str | None = None, receipt: str | None = None
) -> ArmVerdict:
    return ArmVerdict(
        arm=arm,
        status=status,
        writer_id=writer or f"writer-{arm}",
        receipt_id=receipt or f"receipt-{arm}",
        lease_id=f"lease-{arm}",
        lease_class="VERIFY:ARM",
        reviewer_id=f"reviewer-{arm}",
        unique_paths=(f"scripts/vip_v2_portfolio/{arm.lower()}_result.py",),
        source_reviewed=True,
        stale=False,
        revoked=False,
        overlap=False,
    )


def test_v1_provisional_while_so_blocked_keeps_m4_parent_not_ready() -> None:
    contract = _contract()
    v1 = validate_arm_h4("V1", _evidence("V1", status="PROVISIONAL"), contract)

    assert v1.status == "PROVISIONAL"
    parent = aggregate_m4(
        {
            "V1": v1,
            "V2": _verdict("V2"),
            "SO400M": _verdict("SO400M"),
        },
        m3_final=True,
        independent_parent_review=True,
    )
    assert parent.status == "NOT_READY"


def test_m4_requires_all_three_independent_arms() -> None:
    parent = aggregate_m4(
        {"V1": _verdict("V1"), "V2": _verdict("V2")},
        m3_final=True,
        independent_parent_review=True,
    )

    assert parent.status == "NOT_READY"


def test_m4_rejects_unsupported_arm_key_even_with_partial_arm_set() -> None:
    with pytest.raises(ValueError, match="unsupported arm"):
        aggregate_m4(
            {"V1": _verdict("V1"), "UNKNOWN": _verdict("UNKNOWN")},
            m3_final=True,
            independent_parent_review=True,
        )


@pytest.mark.parametrize("duplicate", ("writer", "receipt"))
def test_m4_rejects_duplicate_writer_or_same_receipt(duplicate: str) -> None:
    v1 = _verdict("V1")
    v2 = _verdict(
        "V2",
        writer=v1.writer_id if duplicate == "writer" else None,
        receipt=v1.receipt_id if duplicate == "receipt" else None,
    )
    with pytest.raises(ValueError, match="duplicate|same"):
        aggregate_m4(
            {"V1": v1, "V2": v2, "SO400M": _verdict("SO400M")},
            m3_final=True,
            independent_parent_review=True,
        )


def test_m4_rejects_duplicate_arm_lease() -> None:
    v1 = _verdict("V1")
    v2 = replace(_verdict("V2"), lease_id=v1.lease_id)

    with pytest.raises(ValueError, match="duplicate.*lease|lease.*duplicate"):
        aggregate_m4(
            {"V1": v1, "V2": v2, "SO400M": _verdict("SO400M")},
            m3_final=True,
            independent_parent_review=True,
        )


@pytest.mark.parametrize(
    ("m3_final", "independent_parent_review"), ((False, True), (True, False))
)
def test_m4_requires_m3_final_and_independent_parent_review(
    m3_final: bool, independent_parent_review: bool
) -> None:
    with pytest.raises(ValueError, match="M3|FINAL|review"):
        aggregate_m4(
            {arm: _verdict(arm) for arm in ("V1", "V2", "SO400M")},
            m3_final=m3_final,
            independent_parent_review=independent_parent_review,
        )


@pytest.mark.parametrize(
    ("case", "changes", "message"),
    (
        ("source", {"source_reviewed": False}, "review"),
        ("lease", {"lease_id": ""}, "lease"),
        ("wrong_lease_class", {"lease_class": "BUILD:ARM"}, "lease class"),
        ("reviewer", {"reviewer_id": ""}, "review"),
        ("self_review", {"reviewer_id": "writer-V1"}, "independent"),
        ("path", {"unique_paths": ()}, "path"),
        ("absolute_path", {"unique_paths": ("/tmp/result.py",)}, "canonical"),
        ("traversal_path", {"unique_paths": ("scripts/../outside.py",)}, "canonical"),
        ("backslash_path", {"unique_paths": (r"scripts\\outside.py",)}, "canonical"),
        ("alias_path", {"unique_paths": ("scripts//result.py",)}, "canonical"),
        ("stale", {"stale": True}, "stale"),
        ("revoked", {"revoked": True}, "revok"),
        ("overlap", {"overlap": True}, "overlap"),
    ),
)
def test_arm_refuses_unreviewed_unbound_or_invalid_evidence(
    case: str, changes: Mapping[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        validate_arm_h4("V1", _evidence("V1", **changes), _contract())


def test_l1_does_not_assemble_task10_parent() -> None:
    verdict = validate_arm_h4("V1", _evidence("V1"), _contract())

    assert not hasattr(verdict, "task10_parent")
    assert not hasattr(verdict, "assembled_parent")


def test_arm_rejects_malformed_b0_edge_tuple_shape() -> None:
    malformed = replace(_contract(), edge_triples=(("M0-GATE-ROUTE", "wrong-shape"),))

    with pytest.raises(ValueError, match="W24Contract"):
        validate_arm_h4("V1", _evidence("V1"), malformed)


@pytest.mark.parametrize(
    ("mapping", "message"),
    (({"V1": object()}, "ArmVerdict"), ({"V1": _verdict("V2")}, "key")),
)
def test_m4_validates_partial_arm_entries_before_not_ready(
    mapping: Mapping[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        aggregate_m4(
            mapping,  # type: ignore[arg-type]
            m3_final=True,
            independent_parent_review=True,
        )


@pytest.mark.parametrize(
    ("changes", "message"),
    (
        ({"status": "UNKNOWN"}, "status"),
        ({"writer_id": ""}, "writer"),
        ({"receipt_id": ""}, "receipt"),
        ({"lease_id": ""}, "lease"),
        ({"lease_class": "BUILD:ARM"}, "lease class"),
        ({"reviewer_id": ""}, "reviewer"),
        ({"reviewer_id": "writer-V1"}, "independent"),
        ({"unique_paths": ("../outside.py",)}, "canonical"),
        ({"source_reviewed": False}, "source review"),
        ({"stale": True}, "stale"),
        ({"revoked": True}, "revoked"),
        ({"overlap": True}, "overlap"),
    ),
)
def test_m4_revalidates_publicly_constructed_arm_verdicts(
    changes: Mapping[str, object], message: str
) -> None:
    forged_v1 = replace(_verdict("V1"), **changes)

    with pytest.raises(ValueError, match=message):
        aggregate_m4(
            {"V1": forged_v1},
            m3_final=True,
            independent_parent_review=True,
        )


@pytest.mark.parametrize(
    ("paths", "other_paths"),
    (
        (("scripts/vip_v2_portfolio/shared.py",), ("scripts/vip_v2_portfolio/shared.py",)),
        (("scripts/vip_v2_portfolio/shared.py",), ("scripts/vip_v2_portfolio/shared.py/child.py",)),
        (("scripts/vip_v2_portfolio/shared.py/child.py",), ("scripts/vip_v2_portfolio/shared.py",)),
    ),
)
def test_m4_rejects_file_path_and_parent_prefix_overlap(
    paths: tuple[str, ...], other_paths: tuple[str, ...]
) -> None:
    v1 = replace(_verdict("V1"), unique_paths=paths)
    v2 = replace(_verdict("V2"), unique_paths=other_paths)

    with pytest.raises(ValueError, match="overlap"):
        aggregate_m4(
            {"V1": v1, "V2": v2, "SO400M": _verdict("SO400M")},
            m3_final=True,
            independent_parent_review=True,
        )
