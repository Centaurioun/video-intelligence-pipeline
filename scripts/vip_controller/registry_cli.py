"""Agent-facing commands for the private local registry."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from .local_registry import Registry, open_registry, resolve_registry_path


def main(argv: Sequence[str] | None = None, *, registry: Registry | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vip-registry")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("inventory")
    listing = commands.add_parser("list")
    listing.add_argument("--status", default=None)
    thread = commands.add_parser("record-thread")
    thread.add_argument("--thread-key", required=True)
    thread.add_argument("--native-id")
    thread.add_argument("--title")
    thread.add_argument("--host")
    thread.add_argument("--observed-source", required=True)
    response = commands.add_parser("record-create-response")
    response.add_argument("--task-id", required=True)
    response.add_argument("--provisional-client-id", required=True)
    response.add_argument("--observed-source", required=True)
    reconcile = commands.add_parser("reconcile-native-thread")
    reconcile.add_argument("--provisional-client-id", required=True)
    reconcile.add_argument("--native-id")
    reconcile.add_argument("--title")
    reconcile.add_argument("--host")
    reconcile.add_argument("--observed-source", required=True)
    intent = commands.add_parser("record-create-intent")
    intent.add_argument("--run-id", required=True)
    intent.add_argument("--task-id", required=True)
    intent.add_argument("--event-id", required=True)
    activity = commands.add_parser("record-activity")
    activity.add_argument("--thread-key", required=True)
    activity.add_argument("--status", choices=("active", "idle", "notLoaded", "unknown"), required=True)
    activity.add_argument("--observed-source", required=True)
    worktree = commands.add_parser("record-worktree")
    worktree.add_argument("--thread-key", required=True)
    worktree.add_argument("--path", type=Path, required=True)
    worktree.add_argument("--common-dir", type=Path, required=True)
    worktree.add_argument("--branch")
    worktree.add_argument("--base")
    worktree.add_argument("--head")
    worktree.add_argument("--observed-utc", required=True)
    worktree.add_argument("--creation-run-id", required=True)
    worktree.add_argument("--disposable", action="store_true")
    archive = commands.add_parser("record-archive")
    archive.add_argument("--thread-key", required=True)
    archive.add_argument("--status", choices=("ARCHIVED", "UNARCHIVED", "UNKNOWN"), required=True)
    archive.add_argument("--observed-source", required=True)
    plan = commands.add_parser("plan-remove")
    plan.add_argument("--completed", action="store_true", required=True)
    plan.add_argument("--plan-id", required=True)
    plan.add_argument("--observed-utc", required=True)
    approval = commands.add_parser("approve-remove",
                                   help="H0-only: record a separate explicit Owner instruction for one candidate")
    approval.add_argument("--plan-id", required=True)
    approval.add_argument("--worktree-id", required=True)
    approval.add_argument("--owner-instruction-ref", required=True)
    approval.add_argument("--observed-utc", required=True)
    removal = commands.add_parser("remove")
    removal.add_argument("--approved-plan-id", required=True)
    removal.add_argument("--worktree-id", required=True)
    removal.add_argument("--owner-instruction-ref", required=True)
    removal.add_argument("--managed-root", type=Path, required=True)
    removal.add_argument("--evidence-json", type=Path, required=True)
    args = parser.parse_args(argv)
    if registry is None:
        path = os.environ.get("VIP_CONTROL_REGISTRY_PATH")
        common_dir = os.environ.get("VIP_CONTROL_GIT_COMMON_DIR")
        if not path or not common_dir:
            parser.error("H0 must supply VIP_CONTROL_REGISTRY_PATH and VIP_CONTROL_GIT_COMMON_DIR")
        try:
            pinned = resolve_registry_path(Path(common_dir), configured_path=Path(path))
            registry = open_registry(pinned)
            if not registry.bind_existing_repository(Path(common_dir)):
                parser.error("registry is not bound to the configured H0 admin checkout")
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
    if args.command in {"inventory", "list"}:
        rows = registry.inventory(args.status if args.command == "list" else None)
        print(json.dumps(rows, sort_keys=True))
        return 0
    if args.command == "record-thread":
        registry.bind_native_thread(args.thread_key, args.native_id, args.title, args.host, args.observed_source)
        return 0
    if args.command == "record-create-response":
        registry.record_thread_create_response(args.task_id, args.provisional_client_id, args.observed_source)
        return 0
    if args.command == "reconcile-native-thread":
        print(registry.reconcile_native_thread(args.provisional_client_id, args.native_id,
                                               args.title, args.host, args.observed_source))
        return 0
    if args.command == "record-create-intent":
        registry.record_thread_create_intent(args.run_id, args.task_id, args.event_id)
        return 0
    if args.command == "record-activity":
        registry.observe_thread_activity(args.thread_key, args.status, args.observed_source)
        return 0
    if args.command == "record-worktree":
        registry.bind_worktree(args.thread_key, args.path, args.common_dir, args.branch, args.base, args.head,
                               args.disposable, observed_utc=args.observed_utc,
                               creation_run_id=args.creation_run_id)
        return 0
    if args.command == "record-archive":
        registry.observe_archive(args.thread_key, args.observed_source, args.status)
        return 0
    if args.command == "plan-remove":
        plan_rows = registry.plan_remove_completed(args.plan_id, args.observed_utc)
        print(json.dumps({"plan_id": args.plan_id, "candidates": plan_rows}, sort_keys=True))
        return 0
    if args.command == "approve-remove":
        print(registry.approve_removal(args.plan_id, args.worktree_id,
                                       args.owner_instruction_ref, args.observed_utc))
        return 0
    if args.command == "remove":
        from .worktree_lifecycle import RemovalEvidence

        try:
            payload = json.loads(args.evidence_json.read_text(encoding="utf-8"))
            evidence_data = dict(payload["evidence"])
            for field in ("registered_path", "authorized_path"):
                if evidence_data.get(field) is not None:
                    evidence_data[field] = Path(evidence_data[field])
            evidence = RemovalEvidence(**evidence_data)
            result = registry.remove_approved_worktree(
                args.approved_plan_id, args.worktree_id, args.owner_instruction_ref,
                args.managed_root, evidence, payload["observed_utc"],
                now_utc=datetime.now(timezone.utc).isoformat(),
            )
        except (OSError, KeyError, TypeError, ValueError, PermissionError) as exc:
            parser.error("candidate preserved: " + str(exc))
        print(json.dumps(result, sort_keys=True))
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
