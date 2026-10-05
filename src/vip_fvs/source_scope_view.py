"""Resolve a stable, exact source view before any source-member enumeration.

The adapter is a trusted composition-root dependency. Its acquisition API must
return a native immutable snapshot token; stability leases remain unsupported
until a reviewed lifetime contract exists. A caller-provided boolean is never
accepted as view evidence.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from . import enumeration_contracts as contracts


_VIEW_SEAL = object()
STABILITY_LEASE_SUPPORTED = False
STABILITY_LEASE_DISPOSITION = "FAIL_CLOSED_PENDING_REVIEWED_LIFETIME_CONTRACT"
_CAPTURE_FIELDS = {
    "source_scope_id",
    "scope_definition_digest",
    "source_view_ref",
    "source_view_descriptor",
    "source_view_digest",
    "proof_kind",
    "proof_ref",
    "membership_generation_before",
    "membership_generation_after",
}


class SourceScopeViewRefused(ValueError):
    """Stable-view acquisition failed closed."""

    def __init__(self, code: str, message: str | None = None) -> None:
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.availability = "NOT_OBSERVED"
        self.completeness = "NOT_OBSERVED"


@dataclass(frozen=True, slots=True, init=False)
class StableSourceView:
    """Ephemeral sealed result of resolving an adapter-owned stable view."""

    source_scope_id: str
    source_adapter_id: str
    scope_definition_digest: str
    source_view_ref: str
    source_view_descriptor_digest: str
    source_view_digest: str
    proof_kind: str

    def __init__(
        self,
        source_scope_id: str,
        source_adapter_id: str,
        scope_definition_digest: str,
        source_view_ref: str,
        source_view_descriptor_digest: str,
        source_view_digest: str,
        proof_kind: str,
        *,
        _seal: object,
    ) -> None:
        if _seal is not _VIEW_SEAL:
            raise TypeError("StableSourceView values must come from source-view resolution")
        object.__setattr__(self, "source_scope_id", source_scope_id)
        object.__setattr__(self, "source_adapter_id", source_adapter_id)
        object.__setattr__(self, "scope_definition_digest", scope_definition_digest)
        object.__setattr__(self, "source_view_ref", source_view_ref)
        object.__setattr__(self, "source_view_descriptor_digest", source_view_descriptor_digest)
        object.__setattr__(self, "source_view_digest", source_view_digest)
        object.__setattr__(self, "proof_kind", proof_kind)


def _closed_mapping(value: Any, expected: set[str], label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise SourceScopeViewRefused("UNSTABLE_SOURCE_VIEW", f"{label} is unresolved")
    if set(value) != expected:
        raise SourceScopeViewRefused("UNSTABLE_SOURCE_VIEW", f"{label} fields are incomplete or unknown")
    return value


def resolve_stable_source_view(
    source_adapter: Any,
    *,
    source_scope_id: str,
    expected_scope_definition_digest: str | None = None,
) -> StableSourceView:
    """Resolve an immutable scope definition and acquire one stable source view.

    This method does not call, expose, or accept a member-enumeration function.
    """
    try:
        definition_record = source_adapter.resolve_scope_definition(source_scope_id)
    except Exception as exc:
        raise SourceScopeViewRefused("SCOPE_DEFINITION_MISMATCH") from exc
    definition_record = _closed_mapping(
        definition_record, {"source_adapter_id", "definition"}, "scope definition"
    )
    adapter_id = definition_record["source_adapter_id"]
    definition = definition_record["definition"]
    if not isinstance(adapter_id, str) or not isinstance(definition, Mapping):
        raise SourceScopeViewRefused("SCOPE_DEFINITION_MISMATCH")
    try:
        adapter_definition_digest = contracts.adapter_definition_digest(definition)
        scope_digest = contracts.scope_definition_digest(
            source_scope_id=source_scope_id,
            source_adapter_id=adapter_id,
            adapter_definition_digest=adapter_definition_digest,
        )
    except (TypeError, ValueError) as exc:
        code = "WILDCARD_SCOPE" if "wildcard" in str(exc).lower() else "SCOPE_DEFINITION_MISMATCH"
        raise SourceScopeViewRefused(code, str(exc)) from exc
    if expected_scope_definition_digest is not None and expected_scope_definition_digest != scope_digest:
        raise SourceScopeViewRefused("SCOPE_DEFINITION_MISMATCH")

    try:
        capture = source_adapter.acquire_stable_source_view(source_scope_id, scope_digest)
    except Exception as exc:
        raise SourceScopeViewRefused("UNSTABLE_SOURCE_VIEW") from exc
    capture = _closed_mapping(capture, _CAPTURE_FIELDS, "source view capture")
    if capture["source_scope_id"] != source_scope_id:
        raise SourceScopeViewRefused("SCOPE_MISMATCH")
    if capture["scope_definition_digest"] != scope_digest:
        raise SourceScopeViewRefused("SCOPE_DEFINITION_MISMATCH")

    view_ref = capture["source_view_ref"]
    descriptor = capture["source_view_descriptor"]
    proof_kind = capture["proof_kind"]
    proof_ref = capture["proof_ref"]
    before = capture["membership_generation_before"]
    after = capture["membership_generation_after"]
    if not isinstance(view_ref, str) or not view_ref or not isinstance(descriptor, Mapping):
        raise SourceScopeViewRefused("UNSTABLE_SOURCE_VIEW")
    if proof_kind == "STABILITY_LEASE":
        raise SourceScopeViewRefused(
            "UNSTABLE_SOURCE_VIEW",
            "stability leases are unsupported pending a reviewed lifetime contract",
        )
    if proof_kind != "IMMUTABLE_SNAPSHOT":
        raise SourceScopeViewRefused("UNSTABLE_SOURCE_VIEW")
    if not isinstance(before, str) or not before or before != after:
        raise SourceScopeViewRefused("UNSTABLE_SOURCE_VIEW", "source membership changed or could not be checked during acquisition")
    if not isinstance(proof_ref, str) or not proof_ref or proof_ref != view_ref:
        raise SourceScopeViewRefused("UNSTABLE_SOURCE_VIEW")

    try:
        descriptor_digest = contracts.source_view_descriptor_digest(descriptor)
        view_digest = contracts.source_view_digest(
            source_scope_id=source_scope_id,
            scope_definition_digest=scope_digest,
            source_adapter_id=adapter_id,
            source_view_ref=view_ref,
            source_view_descriptor_digest=descriptor_digest,
        )
    except (TypeError, ValueError) as exc:
        raise SourceScopeViewRefused("UNSTABLE_SOURCE_VIEW") from exc
    if capture["source_view_digest"] != view_digest:
        raise SourceScopeViewRefused("SOURCE_VIEW_MISMATCH", "source view digest does not match its descriptor")
    return StableSourceView(
        source_scope_id,
        adapter_id,
        scope_digest,
        view_ref,
        descriptor_digest,
        view_digest,
        proof_kind,
        _seal=_VIEW_SEAL,
    )
