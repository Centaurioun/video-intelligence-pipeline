"""Delivery-side staging session for binding or discarding indexing previews."""
from __future__ import annotations

import logging


class PreviewStagingSession:
    """Context manager binding staged indexing previews on publish and discarding on abort."""

    def __init__(self, preview_service, library_id: str, job_id: str) -> None:
        self._service = preview_service
        self._library_id = library_id
        self._staging_id = f"pending:{job_id}"
        self._staged = False
        self._published = False

    def make_sink(self):
        if self._service is None:
            return None
        self._staged = True
        return self._service.make_sink(self._library_id, generation_id=self._staging_id)

    def bind_published(self, generation_id: str) -> None:
        self._published = True
        if not self._staged or self._service is None:
            return
        try:
            self._service.bind_generation(self._library_id, self._staging_id, generation_id)
        except Exception:
            logging.warning(
                "Failed to bind staged previews for %s (%s -> %s)",
                self._library_id, self._staging_id, generation_id,
                exc_info=True,
            )
            self._safe_discard()

    def _safe_discard(self) -> None:
        if self._service is None:
            return
        try:
            self._service.discard_generation(self._library_id, self._staging_id)
        except Exception:
            logging.warning(
                "Failed to discard staged previews for %s (%s)",
                self._library_id, self._staging_id,
                exc_info=True,
            )

    def __enter__(self) -> PreviewStagingSession:
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        if self._staged and not self._published:
            self._safe_discard()
