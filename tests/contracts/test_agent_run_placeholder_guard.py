"""Contract guard blocking unbound <PENDING_*_SHA> tokens in finalized docs/agent-runs/ packets."""
from __future__ import annotations

import fnmatch
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
AGENT_RUNS_ROOT = REPO_ROOT / "docs" / "agent-runs"
PENDING_SHA_PLACEHOLDER_RE = re.compile(r"<PENDING_[A-Z0-9_]+_SHA>")
TEMPLATE_FILENAME_GLOB = "*_TEMPLATE.*"


def _is_scannable_file(path: Path) -> bool:
    return path.is_file() and not fnmatch.fnmatch(path.name, TEMPLATE_FILENAME_GLOB)


def _iter_scannable_files(root: Path) -> list[Path]:
    return [path for path in sorted(root.rglob("*")) if _is_scannable_file(path)]


def _find_line_placeholders(rel_path: str, line_no: int, line: str) -> list[tuple[str, int, str]]:
    return [
        (rel_path, line_no, match.group(0))
        for match in PENDING_SHA_PLACEHOLDER_RE.finditer(line)
    ]


def _scan_file_placeholders(path: Path, rel_path: str) -> list[tuple[str, int, str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    findings: list[tuple[str, int, str]] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        findings.extend(_find_line_placeholders(rel_path, line_no, line))
    return findings


def find_unbound_sha_placeholders(root: Path) -> list[tuple[str, int, str]]:
    """Return (posix_rel_path, line_number, token) for unbound SHA placeholders under root.

    Explicit template filenames matching ``*_TEMPLATE.*`` are skipped so governance
    templates with intentional placeholders remain valid.
    """
    findings: list[tuple[str, int, str]] = []
    for path in _iter_scannable_files(root):
        rel_path = path.relative_to(root).as_posix()
        findings.extend(_scan_file_placeholders(path, rel_path))
    return findings


def test_live_agent_runs_have_no_unbound_sha_placeholders() -> None:
    assert AGENT_RUNS_ROOT.is_dir(), f"Missing agent-runs directory: {AGENT_RUNS_ROOT}"
    findings = find_unbound_sha_placeholders(AGENT_RUNS_ROOT)
    assert not findings, (
        "Found unbound <PENDING_*_SHA> placeholder(s) in finalized docs/agent-runs/ files:\n"
        + "\n".join(
            f"  - docs/agent-runs/{rel_path}:{line_no}: {token}"
            for rel_path, line_no, token in findings
        )
    )


def test_placeholder_guard_flags_unbound_sha_tokens_with_path_and_line(tmp_path: Path) -> None:
    packet = tmp_path / "run-04" / "PACKET.md"
    packet.parent.mkdir(parents=True)
    packet.write_text(
        "# Packet\n"
        "head=<PENDING_OP04_CONVERGENCE_HEAD_SHA>\n"
        "tree=<PENDING_OP04_CONVERGENCE_TREE_SHA>\n",
        encoding="utf-8",
    )

    findings = find_unbound_sha_placeholders(tmp_path)
    assert findings == [
        ("run-04/PACKET.md", 2, "<PENDING_OP04_CONVERGENCE_HEAD_SHA>"),
        ("run-04/PACKET.md", 3, "<PENDING_OP04_CONVERGENCE_TREE_SHA>"),
    ]


def test_placeholder_guard_skips_template_files(tmp_path: Path) -> None:
    yaml_template = tmp_path / "m6-prep" / "C11_CUSTODIAN_ADMISSION_TEMPLATE.yaml"
    md_template = tmp_path / "m6-prep" / "B12_PREFLIGHT_READINESS_TEMPLATE.md"
    yaml_template.parent.mkdir(parents=True)
    yaml_template.write_text(
        'head_sha: "<PENDING_OP04_CONVERGENCE_HEAD_SHA>"\n'
        'corpus_manifest_digest: "<PENDING_64_HEX_SHA256>"\n'
        'decision_id: "<PENDING_C11_DECISION_ID>"\n',
        encoding="utf-8",
    )
    md_template.write_text(
        "Candidate: <PENDING_OP04_CONVERGENCE_HEAD_SHA>\n",
        encoding="utf-8",
    )

    assert find_unbound_sha_placeholders(tmp_path) == []


def test_placeholder_guard_ignores_non_sha_pending_tokens(tmp_path: Path) -> None:
    doc = tmp_path / "run-03" / "NOTES.md"
    doc.parent.mkdir(parents=True)
    doc.write_text(
        "digest=<PENDING_64_HEX_SHA256>\n"
        "decision=<PENDING_C11_DECISION_ID>\n",
        encoding="utf-8",
    )

    assert find_unbound_sha_placeholders(tmp_path) == []
