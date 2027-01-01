"""Emit a per-library macOS LaunchAgent for an already paired local vault."""
import argparse
import plistlib
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("vault", "state", "key", "output"):
        parser.add_argument("--" + flag, type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    label = args.output.stem
    if not label.startswith("local.vip.backup.") or args.output.suffix != ".plist":
        parser.error("Use local.vip.backup.<library>.plist")
    vault = args.vault.absolute()
    if not (vault / "vault").is_file() or not args.key.is_file() or not args.state.is_dir():
        parser.error("Missing vault, state or signing key")
    config = dict(
        Label=label, RunAtLoad=True, KeepAlive=True, ThrottleInterval=60,
        WorkingDirectory=str(root), ProcessType="Background", Umask=0o077,
        ProgramArguments=[sys.executable, "-B", "-s", "-u", "-m", "vip_fvs.portable_backup",
                          "--vault", str(vault), "watch", "--state", str(args.state.absolute()),
                          "--key", str(args.key.absolute())],
        EnvironmentVariables={"PYTHONPATH": ":".join(str(root / folder)
                                                       for folder in ("src", "experiments", "scripts"))},
    )
    with args.output.open("xb") as stream:
        plistlib.dump(config, stream)


if __name__ == "__main__":
    main()
