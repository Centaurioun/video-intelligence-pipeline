"""Session-scoped folder alias visibility and management policy checks."""
from __future__ import annotations

from .personal_folder_access import error, folder_rules


def management_allowed(policy: object) -> bool:
    if policy is None:
        return True
    return getattr(policy, "allow_library_management", False) is True


def _is_authorized_item(service: object, policy: object, item: object) -> bool:
    if not policy.allows_library(item.library_id):
        return False
    is_authorized = getattr(service, "is_authorized", None)
    return not callable(is_authorized) or bool(is_authorized(item))


def _authorized_roots(service: object, policy: object, db: object) -> set[str]:
    return {
        item.root_path
        for item in db.libraries()
        if _is_authorized_item(service, policy, item)
    }


def _alias_visible(rule: object, allowed_roots: set[str]) -> bool:
    if not isinstance(rule, dict):
        return False
    path = rule.get("path")
    return isinstance(path, str) and path in allowed_roots


def _filtered_aliases(
    folders: dict[str, dict[str, object]],
    allowed_roots: set[str],
) -> list[str]:
    return sorted(
        alias for alias, rule in folders.items()
        if _alias_visible(rule, allowed_roots)
    )


def visible_folders(
    service: object,
    policy: object,
    db: object,
    folders: dict[str, dict[str, object]],
) -> dict[str, object]:
    if policy is None:
        return error("LIBRARY_SCOPE_DENIED")
    if getattr(policy, "allow_all_registered", False) is True:
        return {"status": "OK", "folders": sorted(folders)}
    allowed_roots = _authorized_roots(service, policy, db)
    return {"status": "OK", "folders": _filtered_aliases(folders, allowed_roots)}


def check_folder_request(
    manager: object,
    db: object,
    operation: str,
) -> tuple[dict[str, object] | None, dict[str, dict[str, object]]]:
    if not management_allowed(manager.policy):
        return error("LIBRARY_SCOPE_DENIED"), {}
    folders = folder_rules(manager.path)
    if operation == "library_folders":
        return visible_folders(manager.service, manager.policy, db, folders), folders
    return None, folders
