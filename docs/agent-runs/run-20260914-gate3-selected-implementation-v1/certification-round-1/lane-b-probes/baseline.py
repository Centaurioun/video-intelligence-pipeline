import pathlib, re, subprocess, os, sys

ROOT = pathlib.Path("/tmp/certB/tree")
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src") + os.pathsep + str(ROOT)}
mods = sorted(p.stem for p in (ROOT / "tests" / "gate3").glob("test_*.py"))
print("modules:", len(mods))
green, red = [], []
for m in mods:
    r = subprocess.run(["python3", "-m", "unittest", f"tests.gate3.{m}", "-q"],
                       cwd=ROOT, env=ENV, capture_output=True, text=True, timeout=300)
    n = re.search(r"Ran (\d+) tests?", r.stderr)
    n = n.group(1) if n else "?"
    if r.returncode == 0:
        green.append(f"{m}({n})")
    else:
        red.append(f"{m}({n})")
        (ROOT.parent / f"fail_{m}.txt").write_text(r.stdout + "\n===STDERR===\n" + r.stderr)
print("GREEN", len(green), "/", len(mods))
print("RED:", red)
