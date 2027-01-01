"""Start the signed development pair with a supervised shared model owner."""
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
    with (base / "session.log").open("ab") as log:
        with subprocess.Popen(
            ["/usr/bin/sandbox-exec", "-f", base / "offline.sb", sys.executable,
             "-IB", base / "supervisor.py"], env=dict(env, PATH=env["PATH"] + ":/opt/homebrew/bin:/usr/local/bin"), stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=log,
        ) as supervisor:
            try:
                if not select.select([supervisor.stdout], [], [], 160)[0] or supervisor.stdout.readline() != b"READY\n":
                    raise RuntimeError("Cannot start verified local model service")
                return desktop(base, host, app, env, log, supervisor)
            finally:
                supervisor.stdin.close()


def desktop(base, host, app, env, log, supervisor):
    with subprocess.Popen(
        ["/usr/bin/sandbox-exec", "-f", base / "offline.sb", host],
        env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log,
    ) as service:
        try:
            if not select.select([service.stdout], [], [], 10)[0] or service.stdout.readline() != b"READY\n":
                raise RuntimeError("VIP model endpoint unavailable or already in use.")
            with subprocess.Popen([app / "Contents/MacOS/VIPDesktop"], env=env,
                                  stdout=log, stderr=log, stdin=subprocess.DEVNULL) as ui:
                notified = False
                while ui.poll() is None:
                    if not notified and (supervisor.poll() is not None or service.poll() is not None):
                        notified = True
                        subprocess.run(["/usr/bin/osascript", "-e",
                            'display alert "VIP Discovery" message "Model service unavailable. Save your work and reopen VIP Discovery."'])
                    try:
                        return ui.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        pass
                return ui.returncode
        finally:
            service.stdin.close()


if __name__ == "__main__":
    sys.exit(run())
