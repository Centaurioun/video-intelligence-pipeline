from __future__ import annotations
import importlib.util, plistlib
from pathlib import Path
ROOT=Path(__file__).parents[3]
def load(name,file):
    s=importlib.util.spec_from_file_location(name,ROOT/file); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
renderer=load("stage_b_renderer", "scripts/stage-b-render-entitlements.py")
def test_info_plist_identity_and_background_mode():
    p=plistlib.loads((ROOT/"macos/stage_b/Info.plist").read_bytes())
    assert p["CFBundleIdentifier"]=="org.centaurioun.video-intelligence-pipeline.gate0.stageb"
    assert p["CFBundleExecutable"]=="StageBSandboxRunner" and p["LSBackgroundOnly"] is True
def test_entitlements_minimal_and_no_network_or_inherit():
    d={"roots":{"worktree_src":"/tmp/project/src","python":"/tmp/venv","model":"/tmp/model","synthetic":"/tmp/synthetic","ffmpeg":"/opt/homebrew/Cellar/ffmpeg/9.0.1","ffprobe":"/opt/homebrew/Cellar/ffmpeg/9.0.1","output":"/tmp/out"}}
    e=renderer.render(d,"/tmp/out")
    assert e["com.apple.security.app-sandbox"] is True
    assert not any(k in e for k in ("com.apple.security.network.client","com.apple.security.network.server","com.apple.security.inherit"))
    assert e["com.apple.security.temporary-exception.files.absolute-path.read-write"]==[str(Path("/tmp/out").resolve())+"/"]
def test_broad_roots_rejected():
    try: renderer.exact("/Users")
    except ValueError: pass
    else: raise AssertionError("broad root accepted")
