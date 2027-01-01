"""Start the signed development pair without activating a second model owner."""
from pathlib import Path
import os
import select
import subprocess
import sys


def run():
    os.umask(0o077)
    base = Path(__file__).resolve().parent
    app = base / "VIP Discovery Sandbox.app"
    host = base / "VIPModelGroup"
    team = (base / "team").read_text().strip()
    if not (team.isascii() and team.isalnum() and len(team) == 10):
        raise RuntimeError("Invalid team")
    env = dict(PATH="/usr/bin:/bin:/usr/sbin:/sbin", HOME=str(Path.home()))
    for item, name in [(host, "local.vip.model.group"), (app, "local.vip.ballet.qa3")]:
        requirement = f'anchor apple generic and identifier "{name}" and certificate leaf[subject.OU] = "{team}"'
        subprocess.run(["/usr/bin/codesign", "--verify", "--strict", "--deep",
                        "-R=" + requirement, item], check=True, env=env)
    owner = Path.home() / "VIP-Discovery/personal/owner.sock"
    if not owner.is_socket():
        raise RuntimeError("Start the local VIP Discovery model service first.")
    with (base / "session.log").open("ab") as log:
        with subprocess.Popen(
            ["/usr/bin/sandbox-exec", "-f", base / "offline.sb", host],
            env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
        ) as service:
            try:
                if not select.select([service.stdout], [], [], 10)[0] or service.stdout.readline() != b"READY\n":
                    raise RuntimeError("VIP model endpoint unavailable or already in use.")
                return subprocess.call([app / "Contents/MacOS/VIPDesktop"], env=env,
                                       stdout=log, stderr=log, stdin=subprocess.DEVNULL)
            finally:
                service.stdin.close()


if __name__ == "__main__":
    sys.exit(run())
