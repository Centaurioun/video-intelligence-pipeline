"""Synthetic local lease transitions layered on the append-only journal."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from .journal import AppendOnlyJournal


class LeaseRegistryError(ValueError):
    """A lease transition is invalid or conflicts with the current snapshot."""


@dataclass(frozen=True, slots=True)
class LeaseClaim:
    resource_key: str
    lease_id: str
    owner: str
    attempt_id: str

    def as_payload(self) -> dict[str, str]:
        return {
            "attempt_id": self.attempt_id,
            "lease_id": self.lease_id,
            "owner": self.owner,
            "resource_key": self.resource_key,
        }


class LeaseRegistry:
    """Store full lease snapshots in the same journal commit as each event.

    This is a local synthetic registry only. It does not authenticate claims,
    issue grants, create Portfolio READY state, or provide an operational lease.
    """

    def __init__(self, journal: AppendOnlyJournal):
        if not isinstance(journal, AppendOnlyJournal):
            raise TypeError("journal must be an AppendOnlyJournal")
        self._journal = journal

    def _current(self) -> dict[str, dict[str, str]]:
        entries = self._journal.entries()
        leases: dict[str, dict[str, str]] = {}
        for entry in entries:
            payload = entry["payload"]
            if payload.get("kind") in {"lease_transition", "attempt_consumption"}:
                raw = payload.get("leases")
                if not isinstance(raw, dict):
                    raise LeaseRegistryError("journal lease snapshot is invalid")
                leases = {}
                for key, claim in raw.items():
                    if not isinstance(key, str) or not isinstance(claim, dict):
                        raise LeaseRegistryError("journal lease entry is invalid")
                    if any(not isinstance(value, str) or not value for value in claim.values()):
                        raise LeaseRegistryError("journal lease claim fields are invalid")
                    if set(claim) != {"attempt_id", "lease_id", "owner", "resource_key"}:
                        raise LeaseRegistryError("journal lease claim has missing or unknown fields")
                    if key != claim["resource_key"]:
                        raise LeaseRegistryError("journal lease key does not match its claim")
                    leases[key] = dict(claim)
        return leases

    def snapshot(self) -> Mapping[str, Mapping[str, str]]:
        leases = self._current()
        return {key: dict(value) for key, value in leases.items()}

    def acquire(self, claim: LeaseClaim, *, expected_head: str | None) -> str:
        if not isinstance(claim, LeaseClaim):
            raise TypeError("claim must be a LeaseClaim")
        values = claim.as_payload()
        if any(not isinstance(value, str) or not value.strip() for value in values.values()):
            raise LeaseRegistryError("lease claim fields must be non-empty strings")
        leases = self._current()
        if claim.resource_key in leases:
            raise LeaseRegistryError("resource already has an active lease")
        leases[claim.resource_key] = values
        return self._journal.append(
            {
                "kind": "lease_transition",
                "action": "acquire",
                "lease": values,
                "leases": leases,
            },
            expected_head=expected_head,
        )

    def release(self, claim: LeaseClaim, *, expected_head: str | None) -> str:
        if not isinstance(claim, LeaseClaim):
            raise TypeError("claim must be a LeaseClaim")
        leases = self._current()
        if leases.get(claim.resource_key) != claim.as_payload():
            raise LeaseRegistryError("lease release claim does not match the active lease")
        del leases[claim.resource_key]
        return self._journal.append(
            {
                "kind": "lease_transition",
                "action": "release",
                "lease": claim.as_payload(),
                "leases": leases,
            },
            expected_head=expected_head,
        )
