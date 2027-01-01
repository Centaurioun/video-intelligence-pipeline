"""Emit a per-library macOS LaunchAgent for an already paired local vault."""
import argparse
import os
import plistlib
import stat
import sys
import uuid
from pathlib import Path


def _check_directory_nofollow(path, parser, message):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        parser.error(message)
    os.close(fd)


def _check_file_nofollow(path, parser, message, *, dir_fd=None, require_private=False):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=dir_fd)
    except OSError:
        parser.error(message)
    try:
        info = os.fstat(fd)
    finally:
        os.close(fd)
    if not stat.S_ISREG(info.st_mode):
        parser.error(message)
    if require_private and (info.st_uid != os.getuid() or (info.st_mode & 0o077) != 0):
        parser.error(message)


def _check_vault_nofollow(vault, parser):
    try:
        vault_fd = os.open(vault, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        parser.error("Missing vault, state or signing key")
    try:
        _check_file_nofollow("vault", parser, "Missing vault, state or signing key", dir_fd=vault_fd)
    finally:
        os.close(vault_fd)


def _check_output_nofollow(output, parser):
    _check_directory_nofollow(output.parent, parser, "Invalid output directory")
    try:
        info = os.lstat(output)
    except FileNotFoundError:
        return
    if stat.S_ISLNK(info.st_mode):
        parser.error("Output path must not be a symlink")
    raise FileExistsError(output)


def _write_plist_atomic(path, config):
    payload = plistlib.dumps(config)
    tmp_path = path.parent / f".{path.name}.{os.getpid()}.{uuid.uuid4().hex}.tmp"
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
    fd = os.open(tmp_path, flags, 0o600)
    try:
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as stream:
                fd = -1
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
        finally:
            if fd >= 0:
                os.close(fd)
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("vault", "state", "key", "output"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--launcher", type=Path, default=None)
    args = parser.parse_args()
    label = args.output.stem
    if not label.startswith("local.vip.backup.") or args.output.suffix != ".plist":
        parser.error("Use local.vip.backup.<library>.plist")
    vault = args.vault.absolute()
    state = args.state.absolute()
    key = args.key.absolute()
    output = args.output.absolute()
    launcher = (args.launcher if args.launcher is not None else state.parent / "storage/backup_start.py").absolute()
    _check_vault_nofollow(vault, parser)
    _check_directory_nofollow(state, parser, "Missing vault, state or signing key")
    _check_file_nofollow(key, parser, "Missing vault, state or signing key")
    _check_file_nofollow(launcher, parser, "Missing or invalid backup launcher", require_private=True)
    _check_output_nofollow(output, parser)
    config = {
        "Label": label,
        "RunAtLoad": True,
        "KeepAlive": True,
        "ThrottleInterval": 60,
        "WorkingDirectory": str(launcher.parent.parent),
        "ProcessType": "Background",
        "Umask": 0o077,
        "ProgramArguments": [
            sys.executable, "-I", "-B", "-u", str(launcher),
            "--vault", str(vault), "watch", "--state", str(state),
            "--key", str(key),
        ],
        "EnvironmentVariables": {},
    }
    _write_plist_atomic(output, config)


if __name__ == "__main__":
    main()
