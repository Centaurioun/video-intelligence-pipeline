"""Print hashed MCP requirements not already covered by the Mac EG2 lock."""

import re
from pathlib import Path


def _entries(path: Path) -> dict[str, str]:
    """Accept only the two runtime locks' exact pins and SHA-256 continuations."""
    pins: dict[str, str] = {}
    for entry in re.split(r"(?<!\\)\n", path.read_text(encoding="utf-8")):
        if not entry.strip() or entry.lstrip().startswith("#"):
            continue
        if entry.rstrip().endswith("\\"):
            raise ValueError(f"Unfinished continuation in {path.name}")
        pin, *hashes = entry.replace("\\\n", " ").split()
        match = re.fullmatch(r"([a-zA-Z0-9_.-]+)==[a-zA-Z0-9.+!_-]+", pin)
        if not match or not hashes or not all(re.fullmatch(r"--hash=sha256:[0-9a-f]{64}", h) for h in hashes):
            raise ValueError(f"Expected a hashed exact pin in {path.name}")
        name = re.sub(r"[-_.]+", "-", match.group(1)).lower()
        if name in pins:
            raise ValueError(f"Duplicate distribution in {path.name}")
        pins[name] = entry
    if not pins:
        raise ValueError(f"Empty runtime lock {path.name}")
    return pins


def mcp_additions(requirements: Path) -> list[str]:
    eg2 = _entries(requirements / "vip-eg2-mps-py313-darwin-arm64-v2.lock")
    mcp = _entries(requirements / "vip04-mcp.lock")
    return [entry for name, entry in mcp.items() if name not in eg2]


if __name__ == "__main__":
    print("\n".join(mcp_additions(Path(__file__).resolve().parents[1] / "requirements")))
