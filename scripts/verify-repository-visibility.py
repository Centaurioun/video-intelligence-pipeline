"""Compare GitHub repository metadata with the versioned Owner policy."""
from __future__ import annotations

import json
from pathlib import Path
import sys


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def matches_policy(policy: object, metadata: object) -> bool:
    if not isinstance(policy, dict) or not isinstance(metadata, dict):
        return False
    if set(policy) != {"schema_version", "repository", "expected_visibility", "decision"}:
        return False
    if type(policy["schema_version"]) is not int or policy["schema_version"] != 1:
        return False
    repository = policy["repository"]
    visibility = policy["expected_visibility"]
    if repository != "Centaurioun/video-intelligence-pipeline" or policy["decision"] != "ADR-0005":
        return False
    if visibility not in ("PUBLIC", "PRIVATE"):
        return False
    return (
        metadata.get("url") == f"https://github.com/{repository}"
        and metadata.get("visibility") == visibility
        and type(metadata.get("isPrivate")) is bool
        and metadata["isPrivate"] is (visibility == "PRIVATE")
    )


def main() -> int:
    try:
        policy = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
        metadata = json.load(sys.stdin, object_pairs_hook=_unique_object)
        if not matches_policy(policy, metadata):
            return 1
        print(policy["expected_visibility"])
        return 0
    except (IndexError, OSError, ValueError, TypeError):
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
