"""Bounded personal search tool."""
from __future__ import annotations

import re
from typing import Callable


def build_personal_local_search_tool(session: object) -> Callable[..., dict[str, object]]:
    """Bind an already-open trusted Personal Local session to query-only MCP search."""
    from .personal_local_search_session import PersonalLocalSearchSession
    from .video_serving import project_personal_local_video_window_search_result

    if type(session) is not PersonalLocalSearchSession:
        raise TypeError("PERSONAL_LOCAL_SEARCH_SESSION_REQUIRED")

    def search_personal_local(query: str, top_k: int = 5) -> dict[str, object]:
        try:
            result, evidence = session.search(query, top_k=top_k)
            projected = project_personal_local_video_window_search_result(result)
            hits = [
                {
                    "rank": hit.rank,
                    "score": float(hit.score),
                    "source_sha256": hit.source_sha256,
                    "stream_index": hit.stream_index,
                    "start_pts": hit.start_pts,
                    "end_pts_exclusive": hit.end_pts_exclusive,
                    "timebase_num": hit.timebase_num,
                    "timebase_den": hit.timebase_den,
                    "occurrence_bindings": [
                        {
                            field: binding[field]
                            for field in (
                                "occurrence_id", "source_revision_id", "temporal_binding_sha256",
                            )
                        }
                        for binding in public_hit["occurrence_bindings"]
                    ],
                    "evidence_class": hit.evidence_class,
                    "binding_eligible": hit.binding_eligible,
                }
                for hit, public_hit in zip(
                    result.hits[:top_k], projected["hits"][:top_k], strict=True,
                )
            ]
            return {
                "status": "OK" if hits else "NO_MATCH",
                "operation": "personal-local-search",
                "target": {
                    "generation_id": result.generation_id,
                    "revision_id": result.revision_id,
                    "video_space_id": result.video_space_id,
                    "profile_fingerprint": result.profile_fingerprint,
                },
                "hits": hits,
                "evidence": {
                    "query_sha256": evidence.query_sha256,
                    "top_k": evidence.top_k,
                    "hit_count": evidence.hit_count,
                },
            }
        except Exception as exc:
            raw = str(exc).partition(":")[0]
            code = (
                raw if re.fullmatch(r"(?:SESSION|PERSONAL_LOCAL_SEARCH)_[A-Z0-9_]+", raw)
                or raw == "VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"
                else "DISCOVERY_FAILED"
            )
            return {"status": "ERROR", "error_code": code, "hits": []}

    return search_personal_local
