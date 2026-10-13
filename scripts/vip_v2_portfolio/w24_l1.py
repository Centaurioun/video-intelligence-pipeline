from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Final

from .w24_schema import (
    EDGE_TRIPLES,
    NODE_IDS,
    ORIGINAL_DAG_SHA,
    SCHEMA_VERSION,
    W24Contract,
)


_REQUIRED_ARMS: Final[tuple[str, ...]] = ("V1", "V2", "SO400M")
_MISSING: Final[object] = object()


@dataclass(frozen=True)
class ArmVerdict:
    arm: str
    status: str
    writer_id: str
    receipt_id: str
    lease_id: str
    lease_class: str
    reviewer_id: str
    unique_paths: tuple[str, ...]
    source_reviewed: bool
    stale: bool
    revoked: bool
    overlap: bool


@dataclass(frozen=True)
class ParentVerdict:
    status: str
    arm_verdicts: tuple[ArmVerdict, ...]


def validate_arm_h4(
    arm: str, evidence: Mapping[str, object], contract: W24Contract
) -> ArmVerdict:
    """Validate one independent arm using its H4 evidence and accepted contract."""
    _validate_contract(contract)
    if arm not in _REQUIRED_ARMS:
        raise ValueError("unsupported arm identity")
    if not isinstance(evidence, Mapping):
        raise ValueError("arm evidence must be a mapping")

    status = _required_text(evidence, "status")
    if status not in {"FINAL", "PROVISIONAL"}:
        raise ValueError("arm status must be FINAL or PROVISIONAL")
    writer_id = _required_text(evidence, "writer_id")
    receipt_id = _required_text(evidence, "receipt_id")
    lease_id = _required_text(evidence, "lease_id")
    lease_class = _required_text(evidence, "lease_class")
    if lease_class != "VERIFY:ARM":
        raise ValueError("arm lease class must be VERIFY:ARM")
    reviewer_id = _required_text(evidence, "reviewer_id")
    if reviewer_id == writer_id:
        raise ValueError("independent reviewer must differ from arm writer")

    if evidence.get("source_reviewed", _MISSING) is not True:
        raise ValueError("source review is required")
    unique_paths = evidence.get("unique_paths", _MISSING)
    if (
        not isinstance(unique_paths, (tuple, list))
        or not unique_paths
        or any(not _is_canonical_repo_path(path) for path in unique_paths)
        or len(set(unique_paths)) != len(unique_paths)
    ):
        raise ValueError("arm must bind canonical safe unique repository-relative paths")
    for flag in ("stale", "revoked", "overlap"):
        if evidence.get(flag, _MISSING) is not False:
            raise ValueError(f"arm evidence is {flag} or lacks an explicit clear finding")

    return ArmVerdict(
        arm=arm,
        status=status,
        writer_id=writer_id,
        receipt_id=receipt_id,
        lease_id=lease_id,
        lease_class=lease_class,
        reviewer_id=reviewer_id,
        unique_paths=tuple(unique_paths),
        source_reviewed=True,
        stale=False,
        revoked=False,
        overlap=False,
    )


def aggregate_m4(
    arms: Mapping[str, ArmVerdict], *, m3_final: bool, independent_parent_review: bool
) -> ParentVerdict:
    """Aggregate the required independent arms under M4's all-of gate."""
    if not isinstance(arms, Mapping):
        raise ValueError("arm verdicts must be a mapping")
    if m3_final is not True:
        raise ValueError("M3 FINAL eligibility is required for M4")
    if independent_parent_review is not True:
        raise ValueError("independent parent review is required for M4")
    unsupported = set(arms) - set(_REQUIRED_ARMS)
    if unsupported:
        raise ValueError(f"unsupported arm identity: {unsupported!r}")

    for arm, verdict in arms.items():
        if not isinstance(verdict, ArmVerdict):
            raise ValueError("arm mapping contains a non-ArmVerdict value")
        if verdict.arm != arm:
            raise ValueError("arm verdict key does not match its arm identity")
        _validate_verdict(verdict)

    if set(arms) != set(_REQUIRED_ARMS):
        # A partial arm set is an incomplete synthetic result, never an admission.
        ordered_present = tuple(arms[key] for key in _REQUIRED_ARMS if key in arms)
        return ParentVerdict(status="NOT_READY", arm_verdicts=ordered_present)

    ordered: list[ArmVerdict] = []
    for arm in _REQUIRED_ARMS:
        verdict = arms[arm]
        if not isinstance(verdict, ArmVerdict) or verdict.arm != arm:
            raise ValueError("arm mapping key does not match its immutable verdict")
        ordered.append(verdict)

    _require_distinct((v.writer_id for v in ordered), "duplicate arm writer")
    _require_distinct((v.receipt_id for v in ordered), "duplicate arm receipt")
    _require_distinct((v.lease_id for v in ordered), "duplicate arm lease")
    all_paths = tuple(path for verdict in ordered for path in verdict.unique_paths)
    _require_nonoverlapping_paths(all_paths)

    if any(verdict.status != "FINAL" for verdict in ordered):
        return ParentVerdict(status="NOT_READY", arm_verdicts=tuple(ordered))

    # This is a synthetic contract result only. It does not admit work or mark
    # the portfolio, source, or model operationally ready.
    return ParentVerdict(status="SYNTHETIC_ALL_OF_SATISFIED", arm_verdicts=tuple(ordered))


def _validate_contract(contract: W24Contract) -> None:
    if not isinstance(contract, W24Contract):
        raise ValueError("a parsed B0 W24Contract is required")
    if (
        contract.node_count != len(NODE_IDS)
        or contract.edge_count != len(EDGE_TRIPLES)
        or contract.status != "CANDIDATE_NOT_ADOPTED"
        or contract.schema_version != SCHEMA_VERSION
        or contract.original_dag_sha != ORIGINAL_DAG_SHA
        or not isinstance(contract.node_ids, tuple)
        or contract.node_ids != NODE_IDS
        or not isinstance(contract.edge_pairs, tuple)
        or any(not isinstance(edge, tuple) for edge in contract.edge_pairs)
        or len(contract.edge_pairs) != len(EDGE_TRIPLES)
        or set(contract.edge_pairs)
        != {(dependent, prerequisite) for dependent, prerequisite, _ in EDGE_TRIPLES}
        or not isinstance(contract.edge_triples, tuple)
        or any(not isinstance(edge, tuple) for edge in contract.edge_triples)
        or len(contract.edge_triples) != len(EDGE_TRIPLES)
        or set(contract.edge_triples) != set(EDGE_TRIPLES)
    ):
        raise ValueError("W24Contract does not match the accepted B0 contract identity")


def _required_text(evidence: Mapping[str, object], field: str) -> str:
    value = evidence.get(field, _MISSING)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"arm evidence requires a nonempty {field}")
    return value


def _validate_verdict(verdict: ArmVerdict) -> None:
    if verdict.arm not in _REQUIRED_ARMS:
        raise ValueError("unsupported arm identity in verdict")
    if verdict.status not in {"FINAL", "PROVISIONAL"}:
        raise ValueError("unsupported arm verdict status")
    for field in ("writer_id", "receipt_id", "lease_id", "reviewer_id"):
        value = getattr(verdict, field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"arm verdict requires nonempty {field}")
    if verdict.lease_class != "VERIFY:ARM":
        raise ValueError("arm verdict lease class must be VERIFY:ARM")
    if verdict.reviewer_id == verdict.writer_id:
        raise ValueError("independent reviewer must differ from arm writer")
    if not isinstance(verdict.unique_paths, tuple) or not verdict.unique_paths:
        raise ValueError("arm verdict requires immutable canonical unique paths")
    if any(not _is_canonical_repo_path(path) for path in verdict.unique_paths):
        raise ValueError("arm verdict paths must be canonical safe repository-relative paths")
    _require_nonoverlapping_paths(verdict.unique_paths)
    if verdict.source_reviewed is not True:
        raise ValueError("arm verdict source review must be confirmed")
    if verdict.stale is not False:
        raise ValueError("arm verdict must explicitly be non-stale")
    if verdict.revoked is not False:
        raise ValueError("arm verdict must explicitly be non-revoked")
    if verdict.overlap is not False:
        raise ValueError("arm verdict must explicitly be non-overlapping")


def _is_canonical_repo_path(path: object) -> bool:
    if not isinstance(path, str) or not path or "\\" in path or ":" in path or "\x00" in path:
        return False
    if path.startswith("/") or any(part in {"", ".", ".."} for part in path.split("/")):
        return False
    candidate = PurePosixPath(path)
    return not candidate.is_absolute() and candidate.as_posix() == path


def _require_nonoverlapping_paths(paths: tuple[str, ...]) -> None:
    _require_distinct(paths, "overlapping arm paths")
    for index, path in enumerate(paths):
        for other in paths[index + 1 :]:
            if path.startswith(f"{other}/") or other.startswith(f"{path}/"):
                raise ValueError("overlapping arm paths by file/parent prefix")


def _require_distinct(values: object, message: str) -> None:
    materialized = tuple(values)  # type: ignore[arg-type]
    if len(set(materialized)) != len(materialized):
        raise ValueError(message)
