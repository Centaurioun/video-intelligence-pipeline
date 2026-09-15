"""Lane B independent materializer for the Gate-3 plan.

Written from scratch for cert lane B (do NOT reuse the previous generation's rehearse.py).
It reads the plan document at the frozen base SHA, extracts every fenced block in task order
and materialises a disposable tree under /tmp/certB/tree.

Conventions it implements (derived by reading the plan):
  * A ```python block whose first non-blank line is `# src/gate3/x.py` / `# tests/gate3/x.py`
    / `# scripts/x` creates that file.
  * A ```python block preceded by "... (append to `src/gate3/temporal.py`)" APPENDS.
  * A ```json block preceded by a backticked `tests/gate3/fixtures/<name>` path is that fixture.
  * A ```json block under Appendix A `### A.N `schemas/gate3/<name>.json`` is that schema.
  * A.13's python block is tests/gate3/test_schemas.py.
  * A ```bash block that is the run-gate3-suite runner becomes scripts/run-gate3-suite.sh.
"""
from __future__ import annotations

import pathlib
import re
import shutil
import subprocess

REPO = pathlib.Path("/Users/yusuf/Repos/video-intelligence-pipeline-gate3")
PLAN = REPO / "docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md"
ROOT = pathlib.Path("/tmp/certB/tree")


def tasks(text: str) -> dict[int, str]:
    marks = [(int(m.group(1)), m.start()) for m in re.finditer(r"^### Task (\d+):", text, re.M)]
    marks.sort()
    end_of_tasks = text.index("\n## Appendix A")
    out: dict[int, str] = {}
    for i, (n, s) in enumerate(marks):
        e = marks[i + 1][1] if i + 1 < len(marks) else end_of_tasks
        out[n] = text[s:e]
    return out


def apply_segment(seg: str, log: list[str]) -> None:
    for m in re.finditer(r"```python\n(.*?)```", seg, re.S):
        body = m.group(1)
        lines = body.split("\n")
        first = next((ln for ln in lines if ln.strip()), "")
        target = None
        append = False
        if first.startswith("# src/gate3/"):
            target = ROOT / first[2:].split()[0]
        elif first.startswith("# tests/gate3/"):
            target = ROOT / first[2:].split()[0]
        elif first.startswith("# scripts/"):
            target = ROOT / first[2:].split()[0]
        else:
            before = seg[max(0, m.start() - 300):m.start()]
            am = re.search(r"append to `((?:src|tests)/gate3/[A-Za-z0-9_]+\.py)`", before)
            if am:
                target = ROOT / am.group(1)
                append = True
        if target is None:
            continue
        # Drop the leading path-comment line from the written body (it is a marker, not code).
        if first.startswith("# ") and ("/" in first) and first.split()[1].endswith(".py"):
            idx = lines.index(first)
            body = "\n".join(lines[idx + 1:])
        target.parent.mkdir(parents=True, exist_ok=True)
        if append:
            target.write_text(target.read_text() + "\n" + body)
            log.append(f"APPEND {target.relative_to(ROOT)}")
        else:
            target.write_text(body)
            log.append(f"CREATE {target.relative_to(ROOT)}")
    for m in re.finditer(r"```json\n(.*?)```", seg, re.S):
        before = seg[max(0, m.start() - 300):m.start()]
        pm = re.search(r"`(tests/gate3/fixtures/[A-Za-z0-9_.]+)`", before)
        if pm:
            tgt = ROOT / pm.group(1)
            tgt.parent.mkdir(parents=True, exist_ok=True)
            tgt.write_text(m.group(1))
            log.append(f"CREATE {pm.group(1)}")
    for m in re.finditer(r"```bash\n(.*?)```", seg, re.S):
        body = m.group(1)
        if body.lstrip().startswith("#!/usr/bin/env bash") and "run-gate3-suite" in body:
            tgt = ROOT / "scripts" / "run-gate3-suite.sh"
            tgt.parent.mkdir(parents=True, exist_ok=True)
            tgt.write_text(body)
            log.append("CREATE scripts/run-gate3-suite.sh")


def build() -> pathlib.Path:
    text = PLAN.read_text()
    if ROOT.exists():
        shutil.rmtree(ROOT)
    (ROOT / "src" / "gate3").mkdir(parents=True)
    (ROOT / "tests" / "gate3").mkdir(parents=True)
    (ROOT / "tests" / "__init__.py").write_text("")
    (ROOT / "tests" / "gate3" / "__init__.py").write_text("")
    (ROOT / "src" / "gate3" / "__init__.py").write_text('GATE3_PACKAGE_VERSION = "0.1.0"\n')

    secs = tasks(text)
    log: list[str] = []
    # R-15: Task 31's module is imported by Task 30's lazy import; the plan orders 31 before 30.
    order = sorted(secs)
    if 30 in order and 31 in order:
        order.remove(30)
        order.insert(order.index(31) + 1, 30)
    for n in order:
        apply_segment(secs[n], log)

    # Schemas: Appendix A.1..A.12
    a_start = text.index("### A.1 `schemas/gate3/ingress_candidate.json`")
    a_end = text.index("### A.13 Task 26 strengthened test")
    app = text[a_start:a_end]
    names = re.findall(r"### A\.\d+ `schemas/gate3/(\w+)\.json`", app)
    bodies = re.findall(r"```json\n(.*?)```", app, re.S)
    assert len(names) == len(bodies), (len(names), len(bodies))
    (ROOT / "schemas" / "gate3").mkdir(parents=True, exist_ok=True)
    for name, body in zip(names, bodies):
        (ROOT / "schemas" / "gate3" / f"{name}.json").write_text(body)
        log.append(f"CREATE schemas/gate3/{name}.json")

    # A.13 -> tests/gate3/test_schemas.py
    a13 = text[text.index("### A.13 Task 26 strengthened test"):text.index("\n## Appendix B")]
    mm = re.search(r"```python\n(.*?)```", a13, re.S)
    assert mm
    (ROOT / "tests" / "gate3" / "test_schemas.py").write_text(mm.group(1))
    log.append("CREATE tests/gate3/test_schemas.py (A.13)")

    # Authority documents the guard/verifier read.
    for rel in ("docs/architecture/CANONICAL_CONTRACTS.md",
                "docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md",
                "docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md"):
        dst = ROOT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO / rel, dst)
    (ROOT / ".gitignore").write_text("media/\n.gate3-artifacts/\n")

    subprocess.run(["git", "init", "-q"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    subprocess.run(["git", "-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qm", "base"],
                   cwd=ROOT, check=True)
    (ROOT / "MATERIALIZE_LOG.txt").write_text("\n".join(log))
    return ROOT


if __name__ == "__main__":
    root = build()
    print("ROOT", root)
    print("py files", len(list(root.rglob("*.py"))))
    print("schemas", len(list((root / "schemas/gate3").glob("*.json"))))
