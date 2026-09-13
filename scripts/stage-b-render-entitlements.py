#!/usr/bin/env python3
"""Render the narrow, deterministic App Sandbox entitlement set."""
from __future__ import annotations
import argparse, json, pathlib, plistlib

FORBIDDEN={"/", "/Users", "/Users/yusuf", "/opt/homebrew", "/usr", "/System"}
def exact(path: str, *, writable=False) -> str:
    p=str(pathlib.Path(path).expanduser().resolve())
    if p in FORBIDDEN or (p.startswith("/Users/") and p.count("/")<=2): raise ValueError("BROAD_ENTITLEMENT_ROOT:"+p)
    if writable and p.endswith("/"): raise ValueError("NON_CANONICAL_WRITE_ROOT")
    return p

def render(discovery: dict, output_root: str) -> dict:
    roots=discovery.get("roots",{})
    read=[roots.get(k) for k in ("worktree","worktree_src","python","python_runtime","model","synthetic","ffmpeg","ffprobe")]
    read.extend(discovery.get("tool_dependency_roots", []))
    read.extend(discovery.get("python_dependency_roots", []))
    read=[exact(x) for x in read if x]
    write=exact(output_root, writable=True)
    return {"com.apple.security.app-sandbox":True,"com.apple.security.temporary-exception.files.absolute-path.read-only":sorted(set(x+"/" for x in read)),"com.apple.security.temporary-exception.files.absolute-path.read-write":[write+"/"]}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--discovery",required=True); ap.add_argument("--output",required=True); ap.add_argument("--output-root")
    a=ap.parse_args(); d=json.loads(pathlib.Path(a.discovery).read_text()); root=a.output_root or d.get("roots",{}).get("output")
    if not root: raise SystemExit("MISSING_OUTPUT_ROOT")
    pathlib.Path(a.output).write_bytes(plistlib.dumps(render(d,root), sort_keys=True))
if __name__=="__main__": main()
