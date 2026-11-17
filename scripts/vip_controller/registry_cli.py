"""Agent-facing commands for the private local registry."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
import subprocess
from typing import Callable, Sequence

from .local_registry import Registry, open_registry, resolve_registry_path


def _add_observation_arguments(command: argparse.ArgumentParser) -> None:
    command.add_argument("--observed-source", required=True)
    command.add_argument("--observed-utc", required=True)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vip-registry")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inventory")
    reconcile_batch = commands.add_parser("reconcile")
    _add_observation_arguments(reconcile_batch)
    import_worktrees = commands.add_parser("import-git-worktrees")
    _add_observation_arguments(import_worktrees)
    listing = commands.add_parser("list")
    listing.add_argument("--status", default=None)

    thread = commands.add_parser("record-thread")
    thread.add_argument("--thread-key", required=True)
    thread.add_argument("--native-id")
    thread.add_argument("--title")
    thread.add_argument("--host")
    _add_observation_arguments(thread)

    response = commands.add_parser("record-create-response")
    response.add_argument("--task-id", required=True)
    response.add_argument("--provisional-client-id", required=True)
    _add_observation_arguments(response)

    reconcile = commands.add_parser("reconcile-native-thread")
    reconcile.add_argument("--provisional-client-id", required=True)
    reconcile.add_argument("--native-id")
    reconcile.add_argument("--title")
    reconcile.add_argument("--host")
    _add_observation_arguments(reconcile)

    intent = commands.add_parser("record-create-intent")
    intent.add_argument("--run-id", required=True)
    intent.add_argument("--task-id", required=True)
    intent.add_argument("--event-id", required=True)

    activity = commands.add_parser("record-activity")
    activity.add_argument("--thread-key", required=True)
    activity.add_argument("--status", choices=("active", "idle", "notLoaded", "unknown"), required=True)
    _add_observation_arguments(activity)

    worktree = commands.add_parser("record-worktree")
    worktree.add_argument("--thread-key", required=True)
    worktree.add_argument("--path", type=Path, required=True)
    worktree.add_argument("--common-dir", type=Path, required=True)
    worktree.add_argument("--branch")
    worktree.add_argument("--base")
    worktree.add_argument("--head")
    _add_observation_arguments(worktree)
    worktree.add_argument("--creation-run-id", required=True)
    worktree.add_argument("--disposable", action="store_true")

    associate = commands.add_parser("associate-thread-worktree")
    associate.add_argument("--thread-key", required=True)
    associate.add_argument("--worktree-id", required=True)
    _add_observation_arguments(associate)

    archive = commands.add_parser("record-archive")
    archive.add_argument("--thread-key", required=True)
    archive.add_argument("--status", choices=("ARCHIVED", "UNARCHIVED", "UNKNOWN"), required=True)
    _add_observation_arguments(archive)

    plan = commands.add_parser("plan-remove")
    plan.add_argument("--completed", action="store_true", required=True)
    plan.add_argument("--plan-id", required=True)
    plan.add_argument("--observed-utc", required=True)
    removal = commands.add_parser("remove")
    removal.add_argument("--approved-plan-id", required=True)
    return parser


def _open_h0_registry(parser: argparse.ArgumentParser) -> Registry:
    path = os.environ.get("VIP_CONTROL_REGISTRY_PATH")
    common_dir = os.environ.get("VIP_CONTROL_GIT_COMMON_DIR")
    if not path or not common_dir:
        parser.error("H0 must supply VIP_CONTROL_REGISTRY_PATH and VIP_CONTROL_GIT_COMMON_DIR")
    try:
        pinned = resolve_registry_path(Path(common_dir), configured_path=Path(path))
        common = Path(common_dir).resolve(strict=True)
        origin_url = subprocess.check_output(
            ["git", "-C", str(common.parent), "remote", "get-url", "origin"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if not Registry.existing_binding_matches(pinned, common, origin_url):
            parser.error("registry repository/origin binding does not match H0 checkout")
        registry = open_registry(pinned)
        if not registry.bind_existing_repository(common, origin_url):
            parser.error("registry repository/origin binding does not match H0 checkout")
        return registry
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


def _inventory(args: argparse.Namespace, registry: Registry) -> int:
    rows = registry.inventory(args.status if args.command == "list" else None)
    print(json.dumps(rows, sort_keys=True))
    return 0


def _reconcile(args: argparse.Namespace, registry: Registry) -> int:
    try:
        observations = json.load(sys.stdin)
        report = registry.reconcile_observations(
            observations, observed_source=args.observed_source, observed_utc=args.observed_utc,
        )
    except (ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(f"reconcile rejected: {exc}") from exc
    print(json.dumps({"threads_observed": report.threads_observed,
                      "worktrees_observed": report.worktrees_observed}, sort_keys=True))
    return 0


def _import_git_worktrees(args: argparse.Namespace, registry: Registry) -> int:
    if registry.source_binding is None:
        raise SystemExit("worktree import requires a bound repository")
    with registry._connect() as db:
        row = db.execute("SELECT git_common_dir FROM repositories WHERE repo_id=?",
                         (registry.source_binding,)).fetchone()
    if row is None:
        raise SystemExit("worktree import repository binding is unavailable")
    common = Path(row[0]).resolve(strict=True)
    output = subprocess.check_output(["git", "-C", str(common.parent), "worktree", "list", "--porcelain"],
                                     text=True, stderr=subprocess.DEVNULL)
    records: list[dict[str, str | None]] = []
    current: dict[str, str | None] = {}
    for line in output.splitlines() + [""]:
        if not line:
            if current:
                records.append(current)
                current = {}
            continue
        key, separator, value = line.partition(" ")
        if not separator and key != "detached":
            raise ValueError("Git returned malformed worktree porcelain")
        if key in current:
            raise ValueError("Git returned duplicate worktree porcelain fields")
        if key in {"worktree", "HEAD", "branch"}:
            current[key] = value
        elif key == "detached":
            current["branch"] = None
        elif key == "prunable":
            current["prunable"] = value or "true"
    prepared: list[tuple[Path, str | None, str, bool]] = []
    for item in records:
        if "worktree" not in item or "HEAD" not in item:
            raise SystemExit("Git returned incomplete worktree metadata")
        path = Path(item["worktree"])
        is_prunable = "prunable" in item
        if not path.is_absolute() or (not is_prunable and path.is_symlink()):
            raise ValueError("worktree path must be absolute and may not be a symlink")
        canonical = path.resolve(strict=not is_prunable)
        if is_prunable:
            head = item["HEAD"]
            if (path.exists() or len(head) not in (40, 64) or
                    any(char not in "0123456789abcdef" for char in head.lower())):
                raise ValueError("malformed prunable worktree metadata")
            branch = item.get("branch")
        else:
            facts = subprocess.check_output(
                ["git", "-C", str(canonical), "rev-parse", "--show-toplevel",
                 "--path-format=absolute", "--git-common-dir", "HEAD"],
                text=True, stderr=subprocess.DEVNULL,
            ).splitlines()
            root, git_common, head = Path(facts[0]).resolve(strict=True), Path(facts[1]).resolve(strict=True), facts[2]
            try:
                branch = subprocess.check_output(
                    ["git", "-C", str(canonical), "symbolic-ref", "-q", "HEAD"],
                    text=True, stderr=subprocess.DEVNULL,
                ).strip() or None
            except subprocess.CalledProcessError:
                branch = None
            if root != canonical or git_common != common or head != item["HEAD"] or branch != item.get("branch"):
                raise ValueError("observed Git worktree metadata does not match the path")
        with registry._connect() as db:
            bound = db.execute("SELECT git_common_dir FROM repositories WHERE repo_id=?",
                                (registry.source_binding,)).fetchone()
            prior = db.execute("SELECT repo_id,git_common_dir FROM worktrees WHERE absolute_canonical_path=?",
                               (str(canonical),)).fetchone()
        if bound is None or bound[0] != str(common):
            raise ValueError("observed Git common dir does not match repository binding")
        if prior is not None and (prior["repo_id"] != registry.source_binding or prior["git_common_dir"] != str(common)):
            raise ValueError("worktree path is already bound to another repository")
        prepared.append((canonical, item.get("branch"), item["HEAD"], is_prunable))
    imported = registry.observe_git_worktree_batch(prepared, common, args.observed_source, args.observed_utc)
    print(json.dumps({"worktrees_observed": len(imported)}, sort_keys=True))
    return 0


def _record_thread(args: argparse.Namespace, registry: Registry) -> int:
    registry.bind_native_thread(
        args.thread_key, args.native_id, args.title, args.host, args.observed_source,
        observed_utc=args.observed_utc,
    )
    return 0


def _record_create_response(args: argparse.Namespace, registry: Registry) -> int:
    registry.record_thread_create_response(
        args.task_id, args.provisional_client_id, args.observed_source,
        observed_utc=args.observed_utc,
    )
    return 0


def _reconcile_native_thread(args: argparse.Namespace, registry: Registry) -> int:
    result = registry.reconcile_native_thread(
        args.provisional_client_id, args.native_id, args.title, args.host,
        args.observed_source, observed_utc=args.observed_utc,
    )
    print(result)
    return 0


def _record_create_intent(args: argparse.Namespace, registry: Registry) -> int:
    registry.record_thread_create_intent(args.run_id, args.task_id, args.event_id)
    return 0


def _record_activity(args: argparse.Namespace, registry: Registry) -> int:
    registry.observe_thread_activity(
        args.thread_key, args.status, args.observed_source,
        observed_utc=args.observed_utc,
    )
    return 0


def _record_worktree(args: argparse.Namespace, registry: Registry) -> int:
    registry.bind_worktree(
        args.thread_key, args.path, args.common_dir, args.branch, args.base, args.head,
        args.disposable, observed_utc=args.observed_utc,
        observed_source=args.observed_source, creation_run_id=args.creation_run_id,
    )
    return 0


def _associate_thread_worktree(args: argparse.Namespace, registry: Registry) -> int:
    registry.associate_thread_worktree(
        args.thread_key, args.worktree_id, args.observed_source, args.observed_utc,
    )
    return 0


def _record_archive(args: argparse.Namespace, registry: Registry) -> int:
    registry.observe_archive(
        args.thread_key, args.observed_source, args.status,
        observed_utc=args.observed_utc,
    )
    return 0


def _plan_remove(args: argparse.Namespace, registry: Registry) -> int:
    candidates = registry.plan_remove_completed(args.plan_id, args.observed_utc)
    print(json.dumps({"plan_id": args.plan_id, "candidates": candidates}, sort_keys=True))
    return 0


_HANDLERS: dict[str, Callable[[argparse.Namespace, Registry], int]] = {
    "reconcile": _reconcile,
    "import-git-worktrees": _import_git_worktrees,
    "inventory": _inventory,
    "list": _inventory,
    "record-thread": _record_thread,
    "record-create-response": _record_create_response,
    "reconcile-native-thread": _reconcile_native_thread,
    "record-create-intent": _record_create_intent,
    "record-activity": _record_activity,
    "record-worktree": _record_worktree,
    "associate-thread-worktree": _associate_thread_worktree,
    "record-archive": _record_archive,
    "plan-remove": _plan_remove,
}


def main(argv: Sequence[str] | None = None, *, registry: Registry | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "remove":
        parser.error("TRUSTED_OWNER_APPROVAL_PROVIDER_UNAVAILABLE: removal is disabled; plan-remove is read-only")
    active_registry = registry if registry is not None else _open_h0_registry(parser)
    return _HANDLERS[args.command](args, active_registry)


if __name__ == "__main__":
    raise SystemExit(main())
