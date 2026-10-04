#!/usr/bin/env python3
"""Publish one already-verified G01 root closure from an explicit pinned input.

The input is a UTF-8 JSON envelope containing ``handoff``, complete ``history``,
``checkpoint_chain``, ``accepted_checkpoint``, ``pinned_checkpoint_ref``, evidence
repository paths, candidate/controller repository paths, the approved target ref,
    plus the frozen approved target identity and ref, and remote CAS fields when assigned-branch push authority exists. This CLI does
not discover roots, infer closure inputs, or publish runtime records implicitly.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from g01_root_candidate_handoff import HandoffPublicationError, canonical_json_bytes, parse_canonical_json, publish_handoff, validate_approved_target_ref


def _load_envelope(path: Path) -> dict[str, Any]:
    value = parse_canonical_json(path.read_bytes())
    if not isinstance(value, dict):
        raise HandoffPublicationError("publisher input must be a canonical JSON object")
    required = {
        "handoff", "history", "accepted_checkpoint", "checkpoint_chain",
        "pinned_checkpoint_ref", "repositories", "candidate_repository",
        "controller_repository", "goal_id", "run_lane_id", "created_at",
        "approved_target_identity", "approved_target_ref", "push_authorized",
    }
    missing = required - value.keys()
    if missing:
        raise HandoffPublicationError(f"publisher input missing required fields: {sorted(missing)}")
    return value


def _history_records(raw_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    records = []
    for record in raw_records:
        item = dict(record)
        source = item.get("bytes")
        if not isinstance(source, str):
            raise HandoffPublicationError("history record bytes must be explicitly supplied as UTF-8 text")
        item["bytes"] = source.encode("utf-8")
        records.append(item)
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="canonical JSON file containing exact pinned closure/history inputs")
    args = parser.parse_args(argv)
    try:
        data = _load_envelope(args.input)
        candidate_repository = Path(data["candidate_repository"]).resolve()
        approved_target_ref = data["approved_target_ref"]
        validate_approved_target_ref(
            candidate_repository, approved_target_ref,
            expected_identity=data["approved_target_identity"],
        )

        def resolve_approved_target() -> str:
            result = subprocess.run(
                ["git", "-C", str(candidate_repository), "rev-parse", "--verify", f"{approved_target_ref}^{{commit}}"],
                capture_output=True, text=True,
            )
            if result.returncode:
                raise HandoffPublicationError("approved integration target could not be resolved")
            return result.stdout.strip()

        history = _history_records(data["history"])
        repositories = {identity: Path(path).resolve() for identity, path in data["repositories"].items()}
        result = publish_handoff(
            data["candidate_repository"], data["handoff"], history,
            accepted_checkpoint=data["accepted_checkpoint"],
            checkpoint_chain=data["checkpoint_chain"],
            pinned_checkpoint_ref=data["pinned_checkpoint_ref"],
            repositories=repositories,
            candidate_repository=data["candidate_repository"],
            controller_repo=data["controller_repository"],
            goal_id=data["goal_id"], run_lane_id=data["run_lane_id"],
            created_at=data["created_at"], approved_target_identity=data["approved_target_identity"],
            approved_target_ref=approved_target_ref,
            resolve_target=resolve_approved_target,
            push_authorized=data["push_authorized"], remote=data.get("remote"),
            remote_ref=data.get("remote_ref"), expected_remote_tip=data.get("expected_remote_tip"),
        )
        sys.stdout.buffer.write(canonical_json_bytes(result) + b"\n")
        return 0
    except (HandoffPublicationError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f"G01_HANDOFF_PUBLICATION_ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
