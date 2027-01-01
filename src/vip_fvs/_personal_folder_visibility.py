"""Session-scoped folder alias visibility and management policy checks."""
from __future__ import annotations

from typing import Any

from .personal_folder_access import error, folder_rules
from .personal_mcp_cursor import folder_list_page


def management_allowed(policy: object) -> bool:
    if policy is None:
        return True
    return getattr(policy, "allow_library_management", False) is True


def _matches_service_allowed(service: object, item: object) -> bool:
    allowed = getattr(service, "allowed", None)
    return allowed is None or str(item.root_path) == str(allowed)


def _is_authorized_item(service: object, policy: object, item: object) -> bool:
    if not policy.allows_library(item.library_id) or not _matches_service_allowed(service, item):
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


def _filtered_folder_rules(
    folders: dict[str, dict[str, Any]],
    allowed_roots: set[str],
) -> dict[str, dict[str, Any]]:
    return {
        alias: rule
        for alias, rule in folders.items()
        if _alias_visible(rule, allowed_roots)
    }


def visible_folder_rules(
    service: object,
    policy: object,
    db: object,
    folders: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]] | None:
    if policy is None:
        return None
    if (
        getattr(policy, "allow_all_registered", False) is True
        and getattr(service, "allowed", None) is None
    ):
        return folders
    allowed_roots = _authorized_roots(service, policy, db)
    return _filtered_folder_rules(folders, allowed_roots)


def visible_folders_page(
    manager: Any,
    db: object,
    folders: dict[str, dict[str, Any]],
    args: dict[str, Any],
) -> dict[str, Any]:
    visible = visible_folder_rules(manager.service, manager.policy, db, folders)
    if visible is None:
        return error("LIBRARY_SCOPE_DENIED")
    return folder_list_page(manager, db, visible, args)


def check_folder_request(
    manager: Any,
    db: object,
    operation: str,
    args: dict[str, Any],
) -> tuple[dict[str, Any] | None, dict[str, dict[str, Any]]]:
    if not management_allowed(manager.policy):
        return error("LIBRARY_SCOPE_DENIED"), {}
    folders = folder_rules(manager.path)
    if operation == "library_folders":
        return visible_folders_page(manager, db, folders, args), folders
    if manager.policy is None:
        return None, folders
    # Creation cannot depend on a registry row that does not exist yet.
    # Registration still checks the rule, existing bindings and the pinned root.
    root = getattr(manager.service, "allowed", None)
    if (operation == "library_register" and root is not None
            and getattr(manager.policy, "allow_all_registered", False) is True):
        return None, _filtered_folder_rules(folders, {str(root)})
    visible = visible_folder_rules(manager.service, manager.policy, db, folders)
    if visible is None:
        return error("LIBRARY_SCOPE_DENIED"), {}
    return None, visible
