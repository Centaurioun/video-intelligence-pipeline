#!/usr/bin/env python3
"""Discover immutable inputs for the Stage-B entitlement renderer.

This is deliberately observation-only.  It never installs, signs, or changes
the discovered executables.  Missing tools are represented as NOT_OBSERVED.
"""
from __future__ import annotations
import argparse, hashlib, json, os, pathlib, re, subprocess
from typing import Any

def sha256(path: pathlib.Path) -> str | None:
    try:
        h = hashlib.sha256()
        with path.open("rb") as f:
            for b in iter(lambda: f.read(1024 * 1024), b""): h.update(b)
        return h.hexdigest()
    except (OSError, ValueError): return None

def resolved(path: str | None) -> pathlib.Path | None:
    if not path: return None
    p = pathlib.Path(path).expanduser()
    try: return p.resolve(strict=True)
    except OSError: return None

def identity() -> dict[str, Any]:
    try: out = subprocess.check_output(["/usr/bin/security", "find-identity", "-p", "codesigning", "-v"], text=True, stderr=subprocess.STDOUT)
    except (OSError, subprocess.CalledProcessError) as e: return {"status":"NOT_OBSERVED", "error":str(e)}
    for line in out.splitlines():
        m = re.search(r"\)\s+([0-9A-Fa-f]{40})\s+\"([^\"]+)\"", line)
        if m and ("Apple Development" in m.group(2) or "Mac Development" in m.group(2)):
            return {"status":"OBSERVED", "sha1":m.group(1).lower(), "common_name":m.group(2)}
    return {"status":"NOT_OBSERVED", "reason":"NO_APPLE_DEVELOPMENT_IDENTITY"}

def tool(path: str | None) -> dict[str, Any]:
    p = resolved(path)
    return {"requested":path, "path":str(p) if p else None, "digest":sha256(p) if p else None, "status":"OBSERVED" if p else "NOT_OBSERVED"}

def tool_root(path: str | None) -> str | None:
    p=resolved(path)
    if not p: return None
    parts=p.parts
    # Preserve only an exact versioned Homebrew formula root when present.
    if "Cellar" in parts:
        i=parts.index("Cellar")
        if len(parts) > i+2: return str(pathlib.Path(*parts[:i+3]))
    return str(p.parent)

def main() -> None:
    ap=argparse.ArgumentParser(); ap.add_argument("--output", required=True); ap.add_argument("--worktree", default=os.getcwd()); ap.add_argument("--python"); ap.add_argument("--ffmpeg"); ap.add_argument("--ffprobe"); ap.add_argument("--swiftc", default="/usr/bin/swiftc"); ap.add_argument("--model-root"); ap.add_argument("--synthetic-root"); ap.add_argument("--output-root"); ap.add_argument("--stage-a-receipt")
    a=ap.parse_args()
    model=a.model_root
    if not model and a.stage_a_receipt:
        try:
            obj=json.loads(pathlib.Path(a.stage_a_receipt).read_text())
            def find(x):
                if isinstance(x,dict):
                    for k,v in x.items():
                        if k in {"model_root","model_path","model_dir"} and isinstance(v,str): return v
                        z=find(v)
                        if z:return z
                elif isinstance(x,list):
                    for v in x:
                        z=find(v)
                        if z:return z
            model=find(obj)
        except (OSError, ValueError, TypeError): pass
    paths={"swiftc":a.swiftc,"python":a.python,"ffmpeg":a.ffmpeg,"ffprobe":a.ffprobe}
    data={"schema_version":"stage-b-host-discovery.v1","signing":identity(),"tools":{k:tool(v) for k,v in paths.items()},"roots":{k:(str(resolved(v)) if resolved(v) else None) for k,v in {"worktree_src":str(pathlib.Path(a.worktree)/"src"),"python":tool_root(a.python),"ffmpeg":tool_root(a.ffmpeg),"ffprobe":tool_root(a.ffprobe),"model":model,"synthetic":a.synthetic_root,"output":a.output_root}.items()},"status":"OBSERVED"}
    out=pathlib.Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
if __name__ == "__main__": main()
