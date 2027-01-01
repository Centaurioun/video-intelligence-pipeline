"""Emit a per-library macOS LaunchAgent for an already paired local vault."""
import argparse
import os
from pathlib import Path

from vip_fvs import _portable_launch_agent as launch_agent


def _validate_vault(vault: Path) -> None:
    fd = os.open(vault, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
    try:
        launch_agent.check_directory_fd(fd, require_private=True)
        launch_agent.check_regular_file(Path("vault"), require_private=True, dir_fd=fd)
    finally:
        os.close(fd)


def _validate_inputs(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    try:
        _validate_vault(args.vault)
        launch_agent.check_directory(args.state, require_private=True)
        launch_agent.check_regular_file(args.key, require_private=True)
    except FileNotFoundError:
        parser.error("Missing vault, state or signing key")
    except (OSError, ValueError):
        parser.error("Vault, state, and signing key must be private non-symlink paths")


def _validate_output_name(parser: argparse.ArgumentParser, output: Path) -> str:
    label = output.stem
    if not label.startswith("local.vip.backup.") or output.suffix != ".plist":
        parser.error("Use local.vip.backup.<library>.plist")
    if output.is_symlink():
        parser.error("Output path must not be a symlink")
    return label


def _validate_output(parser: argparse.ArgumentParser, output: Path) -> str:
    label = _validate_output_name(parser, output)
    try:
        launch_agent.check_directory(output.parent, require_private=False)
    except (OSError, ValueError):
        parser.error("Output parent must be a valid non-symlink directory")
    return label


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("vault", "state", "key", "output"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--workspace", type=Path, default=None)
    parser.add_argument("--release-pin", type=Path, default=None)
    args = parser.parse_args()
    label = _validate_output(parser, args.output)
    _validate_inputs(parser, args)
    state = args.state.absolute()
    workspace = state.parent if args.workspace is None else args.workspace.absolute()
    server = launch_agent.verify_pinned_release(workspace, args.release_pin)
    spec = launch_agent.AgentSpec(
        label=label,
        workspace=workspace,
        vault=args.vault.absolute(),
        state=state,
        key=args.key.absolute(),
    )
    config = launch_agent.build_agent_config(server, spec)
    launch_agent.write_agent_plist(args.output, config)


if __name__ == "__main__":
    main()
