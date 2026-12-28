"""Session-scoped cursor paging and legacy offset translation for personal_mcp_cli."""
import json

_DEFAULT_COLLECTIONS_PAGE_SIZE = 50
_MAX_CLI_OFFSET = 5000
_MAX_CURSOR_STEP = 100
_MAX_PAGE = 100


async def _call_tool_payload(session, name, args):
    result = await session.call_tool(name, args)
    return result, json.loads(result.content[0].text)


def _offset_step_args(args, remaining, cursor):
    step_args = dict(args, limit=min(_MAX_CURSOR_STEP, remaining))
    if cursor is not None:
        step_args["cursor"] = cursor
    return step_args


def _next_cursor(payload, count):
    return payload.get("next_cursor") if count > 0 else None


def _next_step_state(payload, remaining):
    if payload.get("status") != "OK":
        return None, remaining, payload
    count = len(payload.get("collections", ()))
    cursor = _next_cursor(payload, count)
    if not cursor:
        empty = {"status": "OK", "collections": [], "has_more": False, "total": payload.get("total", 0)}
        return None, remaining - count, empty
    return cursor, remaining - count, None


async def _advance_to_offset(session, name, args, offset):
    cursor = None
    remaining = offset
    while remaining > 0:
        step_args = _offset_step_args(args, remaining, cursor)
        _, payload = await _call_tool_payload(session, name, step_args)
        cursor, remaining, done = _next_step_state(payload, remaining)
        if done is not None:
            return None, done
    return cursor, None


def _strip_next_cursor(payload):
    if payload.get("status") == "OK":
        payload.pop("next_cursor", None)
    return payload


def _valid_offset(offset):
    return type(offset) is int and 0 <= offset <= _MAX_CLI_OFFSET


def _finalize_page_payload(name, result, payload):
    if name == "library_inspect_frame":
        payload["images"] = [image.data for image in result.content[1:]]
    payload.pop("next_cursor", None)
    return payload


def _advance_page_cursor(payload):
    next_cursor = payload.get("next_cursor")
    if not next_cursor:
        return {"status": "ERROR", "error_code": "PAGE_NOT_FOUND"}, None
    return None, next_cursor


def _step_page(name, result, payload, is_last):
    if payload.get("status") != "OK":
        return payload, None
    if is_last:
        return _finalize_page_payload(name, result, payload), None
    return _advance_page_cursor(payload)


async def _walk_pages(session, name, args, page):
    current_args = args
    for index in range(page):
        result, payload = await _call_tool_payload(session, name, current_args)
        done, next_cursor = _step_page(name, result, payload, index + 1 == page)
        if done is not None:
            return done
        current_args = dict(current_args, cursor=next_cursor)


async def fetch_page(session, name, args, page):
    if not 1 <= page <= _MAX_PAGE:
        return {"status": "ERROR", "error_code": "PAGE_OUT_OF_RANGE"}
    return await _walk_pages(session, name, args, page)


async def _fetch_from_offset(session, name, args, offset):
    cursor, done = await _advance_to_offset(session, name, args, offset)
    if done is not None:
        return done
    final_args = dict(args, limit=_DEFAULT_COLLECTIONS_PAGE_SIZE, cursor=cursor)
    _, payload = await _call_tool_payload(session, name, final_args)
    return _strip_next_cursor(payload)


async def fetch_offset(session, name, args, offset):
    if not _valid_offset(offset):
        return {"status": "ERROR", "error_code": "PAGE_OUT_OF_RANGE"}
    if offset == 0:
        return await fetch_page(session, name, args, 1)
    return await _fetch_from_offset(session, name, args, offset)


def _has_paging_conflict(args):
    return "offset" in args and "page" in args


async def fetch_request(session, name, args):
    if _has_paging_conflict(args):
        return {"status": "ERROR", "error_code": "BRIDGE_ARGUMENTS_INVALID"}
    if "offset" in args:
        return await fetch_offset(session, name, args, args.pop("offset"))
    return await fetch_page(session, name, args, args.pop("page", 1))
