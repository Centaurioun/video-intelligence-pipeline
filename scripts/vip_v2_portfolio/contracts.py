from collections.abc import Mapping
from dataclasses import dataclass
import re


class ControlContractError(ValueError):
    """Raised when a control-plane payload violates its frozen contract."""


@dataclass(frozen=True, slots=True)
class PrepHandoff:
    classification: str
    grant_ref: None
    portfolio_id: str
    h0_id: str
    node_id: str
    source_sha: str
    contract_sha: str
    evidence: tuple[str, ...]
    missing: tuple[str, ...]
    reviewer: str
    stale_triggers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class AdmissionIntent:
    portfolio_id: str
    h0_id: str
    node_id: str
    source_sha: str
    contract_sha: str
    grant_id: str
    attempt_id: str
    requested_paths: tuple[str, ...]
    resource_keys: tuple[str, ...]


_PREP_HANDOFF_KEYS = frozenset(
    {
        "schema",
        "portfolio_id",
        "h0_id",
        "node_id",
        "source_sha",
        "contract_sha",
        "classification",
        "grant_ref",
        "evidence",
        "missing",
        "reviewer",
        "stale_triggers",
    }
)
_HEX_40 = re.compile(r"[0-9a-f]{40}\Z")
_HEX_64 = re.compile(r"[0-9a-f]{64}\Z")


def _required_text(raw: Mapping[str, object], key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ControlContractError(f"{key} must be a non-empty string")
    return value


def _required_text_tuple(raw: Mapping[str, object], key: str) -> tuple[str, ...]:
    value = raw.get(key)
    if not isinstance(value, (list, tuple)) or not value:
        raise ControlContractError(f"{key} must be a non-empty list of strings")
    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise ControlContractError(f"{key} must contain only non-empty strings")
    return tuple(value)


def parse_prep_handoff(
    raw: Mapping[str, object], *, portfolio_id: str, h0_id: str
) -> PrepHandoff:
    if not isinstance(raw, Mapping):
        raise ControlContractError("PREP handoff must be a mapping")
    if set(raw) != _PREP_HANDOFF_KEYS:
        raise ControlContractError("PREP handoff has missing or unknown fields")
    if raw.get("schema") != "PREP_HANDOFF_V1":
        raise ControlContractError("unsupported PREP handoff schema")
    if raw.get("classification") != "PROPOSAL_ONLY":
        raise ControlContractError("PREP handoff must remain PROPOSAL_ONLY")
    if raw.get("grant_ref") is not None:
        raise ControlContractError("PREP handoff cannot carry an owner grant")

    parsed_portfolio_id = _required_text(raw, "portfolio_id")
    parsed_h0_id = _required_text(raw, "h0_id")
    if parsed_portfolio_id != portfolio_id or parsed_h0_id != h0_id:
        raise ControlContractError("PREP handoff Portfolio or H0 identity mismatch")

    source_sha = _required_text(raw, "source_sha")
    contract_sha = _required_text(raw, "contract_sha")
    if _HEX_40.fullmatch(source_sha) is None:
        raise ControlContractError("source_sha must be a 40-character lowercase hex SHA")
    if _HEX_64.fullmatch(contract_sha) is None:
        raise ControlContractError("contract_sha must be a 64-character lowercase hex SHA")

    return PrepHandoff(
        classification="PROPOSAL_ONLY",
        grant_ref=None,
        portfolio_id=parsed_portfolio_id,
        h0_id=parsed_h0_id,
        node_id=_required_text(raw, "node_id"),
        source_sha=source_sha,
        contract_sha=contract_sha,
        evidence=_required_text_tuple(raw, "evidence"),
        missing=_required_text_tuple(raw, "missing"),
        reviewer=_required_text(raw, "reviewer"),
        stale_triggers=_required_text_tuple(raw, "stale_triggers"),
    )
