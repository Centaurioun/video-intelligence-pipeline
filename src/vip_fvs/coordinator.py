"""Fail-closed orchestration for the local functional vertical slice."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib, json
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol

class CoordinatorNotConfigured(RuntimeError):
    """Invocation before integration services are installed."""

class VerticalSliceServices(Protocol):
    def run(self, source: Path, query: str, index_root: Path, *, fake_embedder: bool,
            scenario: str, run_dir: Path | None) -> Mapping[str, Any]: ...

@dataclass(frozen=True)
class CoordinatorConfig:
    source: Path; query: str; index_root: Path; fake_embedder: bool; scenario: str; run_dir: Path | None

Stage = Callable[[dict[str, Any]], Mapping[str, Any]]
STAGE_ORDER = ("inventory", "retrieval", "refinement", "editorial", "render", "verification", "qc")

def _write_json(path: Path, value: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, sort_keys=True, indent=2, default=str) + "\n"
    path.write_text(payload, encoding="utf-8")
    return hashlib.sha256(payload.encode()).hexdigest()

class FunctionalVerticalSliceServices:
    """Compose bounded stages and persist a digest-bound synthetic-only receipt."""
    def __init__(self, stages: Mapping[str, Stage] | None = None) -> None:
        self._stages = dict(stages or {})

    def run(self, source: Path, query: str, index_root: Path, *, fake_embedder: bool,
            scenario: str, run_dir: Path | None) -> Mapping[str, Any]:
        root = Path(run_dir or (index_root / "runs" / scenario)); root.mkdir(parents=True, exist_ok=True)
        context: dict[str, Any] = {"source": str(source), "query": query, "index_root": str(index_root),
            "scenario": scenario, "fake_embedder": bool(fake_embedder), "network_allowed": False,
            "model_download_allowed": False, "export_eligible": False}
        records: dict[str, Any] = {}; failures: list[str] = []
        for name in STAGE_ORDER:
            fn = self._stages.get(name)
            if fn is None: failures.append(f"STAGE_NOT_CONFIGURED:{name}"); break
            try:
                value = fn(dict(context))
                if not isinstance(value, Mapping): raise TypeError("stage must return a mapping")
                value = dict(value)
                if name == "render" and value.get("export_eligible") is not False:
                    raise ValueError("synthetic render must remain export-ineligible")
                records[name] = value; context[name] = value
            except Exception as exc:
                failures.append(f"{name}:{type(exc).__name__}:{exc}"); break
        artifact_digests = {name: _write_json(root / f"{name}.json", value) for name, value in records.items()}
        manifest = {"schema": "vip_fvs.run_manifest.v1", "scenario": scenario, "source": str(source),
            "query": query, "stages": list(records), "stage_artifact_digests": artifact_digests,
            "failures": failures, "network_allowed": False, "model_download_allowed": False,
            "export_eligible": False, "NOT_OBSERVED": ["provider inference", "model execution"]}
        manifest_digest = _write_json(root / "run-manifest.json", manifest)
        receipt = {"schema": "vip_fvs.receipt.v1", "manifest_digest": manifest_digest,
            "manifest_ref": str(root / "run-manifest.json"), "verification": records.get("verification", {"verdict": "NOT_RUN"}),
            "qc": records.get("qc", {"status": "NOT_RUN"}), "export_eligible": False, "failures": failures,
            "all_checks_passed": not failures and set(records) == set(STAGE_ORDER), "scope": "LOCAL_SYNTHETIC_ONLY"}
        receipt_digest = _write_json(root / "receipt.json", receipt)
        return {"all_checks_passed": receipt["all_checks_passed"], "export_eligible": False,
            "run_dir": str(root), "manifest": str(root / "run-manifest.json"), "manifest_digest": manifest_digest,
            "receipt": str(root / "receipt.json"), "receipt_digest": receipt_digest, "stages": list(records), "failures": failures}

_services: VerticalSliceServices | None = None
def configure_services(services: VerticalSliceServices) -> None:
    global _services
    if not callable(getattr(services, "run", None)): raise TypeError("services must expose callable run(...)")
    _services = services

def _validate_config(source: str | Path, query: str, index_root: str | Path, *, fake_embedder: bool,
                     scenario: str, run_dir: str | Path | None) -> CoordinatorConfig:
    source_path, index_path = Path(source).expanduser(), Path(index_root).expanduser()
    if not str(query).strip(): raise ValueError("query must not be empty")
    if not str(scenario).strip(): raise ValueError("scenario must not be empty")
    if not source_path.is_file():
        if source_path.exists(): raise IsADirectoryError(source_path)
        raise FileNotFoundError(source_path)
    return CoordinatorConfig(source_path, str(query), index_path, bool(fake_embedder), str(scenario),
                             None if run_dir is None else Path(run_dir).expanduser())

def run_vertical_slice(source: str | Path, query: str, index_root: str | Path, *, fake_embedder: bool = True,
                       scenario: str = "cfr_4s_shape", run_dir: str | Path | None = None) -> dict[str, Any]:
    config = _validate_config(source, query, index_root, fake_embedder=fake_embedder, scenario=scenario, run_dir=run_dir)
    if _services is None: raise CoordinatorNotConfigured("vertical-slice services are not configured")
    result = _services.run(config.source, config.query, config.index_root, fake_embedder=config.fake_embedder,
                           scenario=config.scenario, run_dir=config.run_dir)
    if not isinstance(result, Mapping): raise TypeError("vertical-slice service must return a mapping")
    return dict(result)

__all__ = ["CoordinatorConfig", "CoordinatorNotConfigured", "FunctionalVerticalSliceServices", "STAGE_ORDER",
           "VerticalSliceServices", "configure_services", "run_vertical_slice"]
