"""Prepare the staged app from a verified local signed sandbox template."""
import json, plistlib, shutil, subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent
tools = here.parent / "Tools"
repo = here.parents[3]
base = Path(sys.argv[1])
inner = base / "VIP Discovery Sandbox.app/Contents"
resources = inner / "Resources"
def update(path, **values):
    info = plistlib.loads(path.read_bytes()) if path.exists() else {}
    path.write_bytes(plistlib.dumps(dict(info, **values)))
update(base.parent/"Info.plist", CFBundleIdentifier="local.vip.discovery.standalone", CFBundleExecutable="VIPStart", CFBundleName="VIP Discovery Standalone", CFBundlePackageType="APPL",CFBundleVersion="1",CFBundleShortVersionString="0.1.0", LSMinimumSystemVersion="14.0",LSUIElement=True)
update(inner/"Info.plist",VIPDiscoveryWorkspace="@bundle/scope")
(resources/"group.json").write_text(json.dumps(dict(bundle_id="local.vip.ballet.qa3")))
for f in (resources/"application").rglob("*.py"):
    source = repo/f.relative_to(resources/"application")
    if source.is_file():
        shutil.copyfile(source,f)
# A signed template may predate Python modules imported by the new release.
modules = subprocess.check_output(
    ["git", "ls-files", "-z", "src/vip_fvs/*.py"], cwd=repo
).decode().split("\0")
for module in filter(None, modules):
    dest = resources / "application" / module
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo / module, dest)


def render(name,target,edits):
    s=(tools/name).read_text()
    for old,new in edits:
        assert old in s,old
        s=s.replace(old,new)
    (target/name).write_text(s)
render("desktop.py",resources,[('config["source_directory"]','os.environ["VIP_SELECTED_FOLDER"]'),('config["group_directory"]','os.environ["VIP_PRIVATE_GROUP"]')])
shutil.copyfile(here/"offline.sb",base/"offline.sb")
render("launch.py",base,[
('    with (base / "session.log").open("ab") as log:', '''    state = Path.home() / "VIP-Discovery/personal"
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    if state.is_symlink() or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise PermissionError("Private state required")
    env.update(VIP_SELECTED_FOLDER=os.environ["VIP_SELECTED_FOLDER"], VIP_LOCAL_MODEL=os.environ["VIP_LOCAL_MODEL"],
               VIP_PRIVATE_GROUP=subprocess.check_output([host,"--container"],env=env,text=True).strip())
    with os.fdopen(os.open(state/"standalone.log", os.O_NOFOLLOW|os.O_APPEND|os.O_CREAT|os.O_WRONLY,0o600),"ab") as log:'''),
('"/usr/bin/sandbox-exec", "-f"', '"/usr/bin/sandbox-exec", "-D", "SOURCE="+env["VIP_SELECTED_FOLDER"], "-D", "MODEL="+env["VIP_LOCAL_MODEL"], "-f"'),
('dict(env, PATH=env["PATH"] + ":/opt/homebrew/bin:/usr/local/bin")','env')])
s=(tools/"supervisor.py").read_text()
s=s[:s.index("    installed =")]+'''    import ctypes
    import subprocess
    import time
    if ctypes.CDLL(None).sandbox_check(os.getpid(), None, 0) != 1:
        raise RuntimeError("Offline sandbox required")
    contents = Path(__file__).parent / "VIP Discovery Sandbox.app/Contents"
    application = contents / "Resources/application"
    os.environ.update(VIP_FFMPEG=str(contents/"Helpers/ffmpeg"), VIP_FFPROBE=str(contents/"Helpers/ffprobe"))
'''+s[s.index("    os.environ.update(VIP_WORKSPACE"):]
s=s.replace("owner.application_path","application").replace("pd._launch_personal_owner(state)","spawn()")
s=s.replace("    def check():",'''    if sys.argv[1:] == ["owner"]:
        from vip_fvs.personal_production import ProductionConfig
        pd.run_owner(state, ProductionConfig("PERSONAL_LOCAL", Path(os.environ["VIP_LOCAL_MODEL"])))
        return

    def spawn():
        with pd.open_owner_log(state/"owner.log") as log:
            proc = subprocess.Popen([sys.executable,"-IB",__file__,"owner"],cwd=state,
                stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True)
        end = time.monotonic()+130
        while not pd._probe_unix_socket(state/"owner.sock",timeout=1):
            if proc.poll() is not None or time.monotonic() >= end:
                raise RuntimeError("OWNER_START_FAILED")
            time.sleep(.05)

    def check():''')
(base/"supervisor.py").write_text(s)
