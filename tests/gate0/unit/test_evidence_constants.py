"""Frozen plan-owned interface manifest integrity checks."""
import hashlib
import json

from tests.gate0.unit.evidence_dag_interface_manifest import INTERFACE_MANIFEST


def test_plan_owned_interface_manifest_is_unique_and_complete():
    payload = json.dumps(
        INTERFACE_MANIFEST,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    assert hashlib.sha256(payload).hexdigest() == (
        "99d8170e454b4e55634f91765e27457c9d45b08cd48a5a1f7f0bb3b531b52e21"
    )

    for section in ("enums", "dataclasses", "callables", "protocols"):
        rows = INTERFACE_MANIFEST[section]
        identities = [(row.get("module", ""), row["name"]) for row in rows]
        assert len(identities) == len(set(identities)), section

    for row in INTERFACE_MANIFEST["enums"]:
        assert len(row["values"]) == len(set(row["values"])), row["name"]
