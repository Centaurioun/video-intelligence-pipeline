"""Stable orchestration boundary for the functional vertical slice.

The adapters own domain contracts.  This module owns only the sequencing
contract and the public result shape, which lets the later integration lane
wire the already-pinned Gate-0/persistent-index/Gate-3 implementations
without changing callers.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Protocol


class CoordinatorNotConfigured(RuntimeError):
    """Raised when the command is invoked before integration services exist."""


class VerticalSliceServices(Protocol):
    """Internal seam implemented by the integrated coordinator.

    A service implementation must execute the complete local/synthetic chain
    and return a JSON-serialisable result.  It may not silently skip a stage.
    """

    def run(
        self,
        source: Path,
        query: str,
        index_root: Path,
        *,
        fake_embedder: bool,
        scenario: str,
        run_dir: Path | None,
    ) -> Mapping[str, Any]: ...


@dataclass(frozen=True)
class CoordinatorConfig:
    """Validated invocation values passed to the internal service seam."""

    source: Path
    query: str
    index_root: Path
    fake_embedder: bool
    scenario: str
    run_dir: Path | None


_services: VerticalSliceServices | None = None


def configure_services(services: VerticalSliceServices) -> None:
    """Install the concrete orchestration implementation.

    This is intentionally an explicit integration seam rather than an
    implicit import-time fallback.  The coordinator lane can register a
    service composed from the bounded adapters during package initialisation.
    """

    global _services
    if not callable(getattr(services, "run", None)):
        raise TypeError("services must expose callable run(...)")
    _services = services


def _validate_config(
    source: str | Path,
    query: str,
    index_root: str | Path,
    *,
    fake_embedder: bool,
    scenario: str,
    run_dir: str | Path | None,
) -> CoordinatorConfig:
    source_path = Path(source).expanduser()
    index_path = Path(index_root).expanduser()
    run_path = None if run_dir is None else Path(run_dir).expanduser()
    if not str(query).strip():
        raise ValueError("query must not be empty")
    if not str(scenario).strip():
        raise ValueError("scenario must not be empty")
    if not source_path.exists():
        raise FileNotFoundError(source_path)
    if source_path.is_dir():
        raise IsADirectoryError(source_path)
    return CoordinatorConfig(
        source=source_path,
        query=str(query),
        index_root=index_path,
        fake_embedder=bool(fake_embedder),
        scenario=str(scenario),
        run_dir=run_path,
    )


def run_vertical_slice(
    source: str | Path,
    query: str,
    index_root: str | Path,
    *,
    fake_embedder: bool = True,
    scenario: str = "cfr_4s_shape",
    run_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Run one complete local/synthetic vertical slice synchronously.

    The public signature is stable.  The implementation is supplied through
    :func:`configure_services`; invocation before wiring fails closed instead
    of returning a fabricated success or a partially executed result.
    """

    config = _validate_config(
        source,
        query,
        index_root,
        fake_embedder=fake_embedder,
        scenario=scenario,
        run_dir=run_dir,
    )
    if _services is None:
        raise CoordinatorNotConfigured(
            "vertical-slice services are not configured; integrate source, "
            "retrieval, refinement, editorial, render, QC, and receipt stages"
        )
    result = _services.run(
        config.source,
        config.query,
        config.index_root,
        fake_embedder=config.fake_embedder,
        scenario=config.scenario,
        run_dir=config.run_dir,
    )
    if not isinstance(result, Mapping):
        raise TypeError("vertical-slice service must return a mapping")
    return dict(result)


__all__ = [
    "CoordinatorConfig",
    "CoordinatorNotConfigured",
    "VerticalSliceServices",
    "configure_services",
    "run_vertical_slice",
]
