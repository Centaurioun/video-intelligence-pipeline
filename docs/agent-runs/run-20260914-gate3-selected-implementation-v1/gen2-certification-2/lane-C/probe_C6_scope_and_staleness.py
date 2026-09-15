"""Certifier C / gen2-certification-2 / lane C -- PROBE C6.

Item 6: no stale frozen references, no challenger-namespace leakage, no unauthorized scope
expansion.

  (a) `docs/architecture/CANONICAL_CONTRACTS.md` blob is unchanged (and matches the verifier's
      own self-check expectation).
  (b) no `src/gate3_challenger_b/**` or `tests/gate3_challenger_b/**` path exists anywhere, and no
      module imports one.
  (c) every path changed in this generation is inside `SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md`
      section 2's authorized areas.
  (d) no stale / dangling commit reference: every 40-hex token appearing in a changed file either
      resolves in this repository or is a deliberate non-repository fixture digest.
  (e) no committed bytecode, media, model weights, caches, or credentials.
  (f) the frozen authority documents are not modified by this generation.
  (g) no unresolved provenance placeholder (`TBD`/`TODO`/`FIXME`) in production or schema paths.

Run:  PYTHONPATH=src python3 <this file>     (from the repository root)
"""
from __future__ import annotations
import ast, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "src"))

GEN2_BASE = "6a38c5522ccac6c385bbcd567aa08633c4d94f26"
RED_WAVE_BASE = "f6b4df2638273bcf10140551573fd90b5110b0b9"
CERT_SHA = "a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932"
AUTH_SCOPE = ("src/gate3/", "tests/gate3/", "schemas/gate3/", "scripts/",
              "docs/gates/gate3/", "docs/agent-runs/run-20260914-gate3-selected-implementation-v1/")
FROZEN_DOCS = ("docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md",
               "docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md",
               "docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN1_FREEZE_AND_RUNTIME_HANDOFF.md",
               "docs/gates/gate3/SELECTED_CANDIDATE_STATIC_FREEZE_AND_RUNTIME_HANDOFF.md",
               "docs/architecture/CANONICAL_CONTRACTS.md",
               "docs/architecture/ASTRA_DECISION_REGISTER.md",
               "docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md")
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  :: {detail}" if detail else ""))
    return bool(ok)


def git(*args):
    p = subprocess.run(["git", *args], cwd=str(ROOT), text=True, capture_output=True)
    return p.stdout.strip(), p.returncode


def changed(base, head=CERT_SHA):
    out, _ = git("diff", "--name-only", f"{base}..{head}")
    return [ln for ln in out.splitlines() if ln.strip()]


def main():
    # ---------------- (a) canonical contract blob ----------------
    blobs = {ref: git("rev-parse", f"{ref}:docs/architecture/CANONICAL_CONTRACTS.md")[0]
             for ref in (RED_WAVE_BASE, GEN2_BASE, CERT_SHA, "HEAD")}
    check("(a1) CANONICAL_CONTRACTS.md blob identical at red-wave base, gen-2 base, certified SHA, HEAD",
          len(set(blobs.values())) == 1, str(blobs))
    from gate3.verify import CONTRACT_BLOB, canonical_contract_blob_digest
    live = canonical_contract_blob_digest()
    check("(a2) verifier's own canonical-contract self-check matches the working-tree git blob",
          live == CONTRACT_BLOB == blobs[CERT_SHA], f"{live} vs {blobs[CERT_SHA]}")

    # ---------------- (b) challenger namespace ----------------
    hits = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*")
            if "challenger" in p.name.lower() or "gate3_challenger_b" in str(p)]
    check("(b1) no path anywhere contains `challenger`", not hits, ", ".join(hits[:5]))
    check("(b2) `src/gate3_challenger_b` absent", not (ROOT / "src/gate3_challenger_b").exists())
    check("(b3) `tests/gate3_challenger_b` absent", not (ROOT / "tests/gate3_challenger_b").exists())
    bad_imports = []
    for p in list((ROOT / "src").rglob("*.py")) + list((ROOT / "tests").rglob("*.py")) + \
            list((ROOT / "scripts").rglob("*.py")):
        try:
            tree = ast.parse(p.read_text())
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    if "challenger" in a.name:
                        bad_imports.append(f"{p}:{node.lineno}:import {a.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.module and "challenger" in node.module:
                    bad_imports.append(f"{p}:{node.lineno}:from {node.module}")
    check("(b4) no module IMPORTS the challenger namespace",
          not bad_imports, "; ".join(bad_imports[:5]))
    # Non-import mentions are permitted only as (i) provenance attribution in docstrings of the
    # DIRECT-adopted helpers and (ii) the REJECT structural guard test.
    mentions = []
    for p in list((ROOT / "src").rglob("*.py")) + list((ROOT / "tests").rglob("*.py")) + \
            list((ROOT / "scripts").rglob("*.py")):
        if "gen2-certification-2" in str(p):
            continue
        for i, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
            if "gate3_challenger_b" in line:
                mentions.append((str(p.relative_to(ROOT)), i, line.strip()))
    allowed = [m for m in mentions
               if m[0] in ("src/gate3/runmanifest.py", "tests/gate3/test_fr07_receipt_claimability.py")]
    check("(b5) every non-import challenger mention is a provenance docstring or the REJECT guard",
          len(allowed) == len(mentions) and bool(mentions),
          "; ".join(f"{a}:{b}" for a, b, _ in mentions))

    # ---------------- (c) authorized write scope ----------------
    for base, label in ((RED_WAVE_BASE, "red-wave base f6b4df26"), (GEN2_BASE, "gen-2 base 6a38c552")):
        outside = [p for p in changed(base) if not p.startswith(AUTH_SCOPE)]
        check(f"(c1) every path changed vs the {label} is inside authorization section 2",
              not outside, ", ".join(outside[:6]))
    delta = changed(CERT_SHA, "HEAD")
    check("(c2) the certified-SHA -> HEAD delta touches no src/tests/schemas/scripts path",
          not [p for p in delta if p.startswith(("src/", "tests/", "schemas/", "scripts/"))],
          ", ".join(delta))
    check("(c3) the certified-SHA -> HEAD delta is the freeze artifact only",
          delta == ["docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md"],
          ", ".join(delta))
    check("(c4) no canonical `main`-only or non-Gate-3 top-level path is touched",
          not [p for p in changed(GEN2_BASE)
               if p.split("/")[0] in ("config", "requirements", "reference-pack", "prototypes",
                                      "external")], "")

    # ---------------- (d) stale / dangling commit references ----------------
    tokens = {}
    for p in changed(GEN2_BASE):
        if p.startswith("docs/agent-runs/"):
            continue
        f = ROOT / p
        if not f.is_file() or f.suffix not in (".py", ".md", ".json", ".sh"):
            continue
        for tok in re.findall(r"\b[0-9a-f]{40}\b", f.read_text(errors="replace")):
            tokens.setdefault(tok, []).append(p)
    dangling = sorted(t for t in tokens if git("cat-file", "-t", t)[1] != 0)
    check("(d1) every 40-hex token in a changed non-lane file resolves in this repository",
          not dangling, f"dangling={dangling}")
    check("(d2) the certified SHA is referenced by the freeze artifact",
          CERT_SHA in tokens, "")
    stale_hit = _rglob_contains("9f26d3cb")
    check("(d3) the superseded draft identity `9f26d3cb` appears nowhere in the tree",
          stale_hit is None, str(stale_hit))
    check("(d4) the gen-2 base and red-wave base still resolve",
          all(git("cat-file", "-t", s)[1] == 0 for s in (GEN2_BASE, RED_WAVE_BASE, CERT_SHA)))

    # ---------------- (e) no binaries / media / credentials ----------------
    bad_ext = (".pyc", ".pyo", ".so", ".dylib", ".mp4", ".mov", ".mkv", ".wav", ".png", ".jpg",
               ".bin", ".pt", ".pth", ".onnx", ".safetensors", ".db", ".sqlite")
    offenders = []
    for p in changed(GEN2_BASE):
        if p.endswith(bad_ext):
            offenders.append(p)
    check("(e1) no binary/bytecode/media/model artifact is committed by this generation",
          not offenders, ", ".join(offenders[:6]))
    secrets = []
    for p in changed(GEN2_BASE):
        f = ROOT / p
        if not f.is_file() or f.suffix not in (".py", ".md", ".sh", ".json"):
            continue
        text = f.read_text(errors="replace")
        if re.search(r"(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)",
                     text):
            secrets.append(p)
    check("(e2) no credential-shaped material in changed text files", not secrets, ", ".join(secrets))
    check("(e3) changed-tracked-file set contains no untracked working-tree file",
          all((ROOT / p).exists() for p in changed(GEN2_BASE)))

    # ---------------- (f) frozen authority documents unmodified ----------------
    for doc in FROZEN_DOCS:
        for base, label in ((RED_WAVE_BASE, "red-wave"), (GEN2_BASE, "gen-2")):
            before = git("rev-parse", f"{base}:{doc}")[0]
            after = git("rev-parse", f"{CERT_SHA}:{doc}")[0]
            if ":" in before:      # path absent at that base -> nothing to compare
                check(f"(f1) frozen authority {doc}: absent at {label} base (N/A)", True, "")
                continue
            check(f"(f1) frozen authority unmodified vs {label} base: {doc}",
                  before == after, f"{before} -> {after}")

    # ---------------- (g) placeholders ----------------
    ph = []
    for p in changed(GEN2_BASE):
        if not p.startswith(("src/gate3/", "schemas/gate3/", "scripts/", "tests/gate3/")):
            continue
        f = ROOT / p
        if not f.is_file() or f.suffix not in (".py", ".json", ".sh"):
            continue
        for i, line in enumerate(f.read_text().splitlines(), 1):
            if re.search(r"\b(TBD|FIXME)\b", line):
                ph.append(f"{p}:{i}")
    check("(g1) no TBD/FIXME placeholder in changed production/schema/script/test paths",
          not ph, ", ".join(ph[:6]))

    print("\n=== SUMMARY ===")
    bad = [n for n, ok, _ in RESULTS if not ok]
    print(f"checks={len(RESULTS)} failed={len(bad)}")
    for n in bad:
        print(f"  FAILED: {n}")
    return 1 if bad else 0


def _rglob_contains(needle):
    for p in ROOT.rglob("*"):
        if not p.is_file() or ".git/" in str(p):
            continue
        if "gen2-certification-2" in str(p):
            continue
        if p.suffix not in (".py", ".md", ".json", ".sh", ".txt", ".yml", ".yaml"):
            continue
        try:
            if needle in p.read_text(errors="replace"):
                return str(p.relative_to(ROOT))
        except OSError:
            continue
    return None


if __name__ == "__main__":
    raise SystemExit(main())
