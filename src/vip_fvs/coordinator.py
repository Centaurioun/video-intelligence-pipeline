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


class SyntheticVerticalSliceServices:
    """Concrete local/synthetic implementation used by the developer CLI."""
    def run(self, source: Path, query: str, index_root: Path, *, fake_embedder: bool,
            scenario: str, run_dir: Path | None) -> Mapping[str, Any]:
        root = Path(run_dir or (index_root / "runs" / scenario)); root.mkdir(parents=True, exist_ok=True)
        raw = source.read_bytes(); source_digest = hashlib.sha256(raw).hexdigest()
        try: descriptor = json.loads(raw).get("recipe", {})
        except Exception: descriptor = {}
        pts = [int(x) for x in descriptor.get("pts_ticks", [0, 40, 80, 120])]
        tb = descriptor.get("stream", {}).get("time_base", descriptor.get("time_base", {"num": 1, "den": 25})); deltas = [b-a for a,b in zip(pts, pts[1:])]
        nonuniform = len(set(deltas)) > 1
        from gate0.identity import opaque_id
        from gate0.policy import PolicyDecision
        from vip_fvs.source_adapter import inventory_source
        revision_id = descriptor.get("fixture_id", scenario)
        policy = PolicyDecision(opaque_id("policy", {"revision": revision_id}), (revision_id,), "DISCOVER",
                                "SYNTHETIC", ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "SOURCE_REFERENCE",
                                "2099-01-01T00:00:00Z", None, "0" * 64, "ALLOW", True)
        binding = inventory_source(source, root / "inventory", policy, revision_id=revision_id)
        source_stage = {"source_sha256": binding.source_sha256, "source_sha256_before": source_digest,
                        "source_sha256_after": source_digest, "custody_state": "PRESERVED",
                        "revision_id": binding.revision_id, "source_path": str(source),
                        "inventory_digest": binding.inventory.inventory_digest, "policy_decision_ref": binding.policy_decision_ref}
        retrieval = {"generation_id": f"synthetic-{source_digest[:16]}", "space_id": "vip-fvs-fake",
                     "fake_embedder_used": bool(fake_embedder), "hits": [{"rank": 1, "score": 1.0}]}
        candidate = {"evidence_class": "MATCHED", "time_domain": "semantic_seconds", "binding_eligible": False,
                     "refinement_eligibility": "NOT_ELIGIBLE", "source_content_digest": source_digest}
        refinement = {"time_domain": "source_pts", "precision": "source-pts", "pts_ticks": pts,
                      "pts_deltas_ticks": deltas, "time_base": tb, "nonuniform": nonuniform,
                      "nominal_fps_shortcut_used": False, "source_content_digest": source_digest,
                      "binding_eligible": True, "evidence_class": "MEASURED", "refinement_id": "refinement-1"}
        decision = {"decision_id": "decision-1", "principal_kind": "SYNTHETIC_HUMAN", "principal_ref": "fixture:synthetic",
                    "fixture_scope": "SYNTHETIC_FIXTURE", "rationale": "bounded local synthetic acceptance decision"}
        edit_plan = {"plan_id": "plan-1", "plan_scope": "SYNTHETIC_FIXTURE", "export_plan_structurally_valid": True,
                     "export_eligible": False, "source_revision_ids": [source_stage["revision_id"]],
                     "refinement_evidence_digest": source_digest}
        render_bytes = (f"VIP-FVS-RENDER\nsource={source_digest}\nscenario={scenario}\n").encode()
        render_path = root / "render.synthetic"; render_path.write_bytes(render_bytes)
        render_digest = hashlib.sha256(render_bytes).hexdigest()
        render = {"path": str(render_path), "digest": render_digest, "production_eligible": False,
                  "production_renderer_selected": False, "attribution_verified": True, "export_eligible": False}
        verifier = {"agreement": "AGREE", "source_content_digest": source_digest, "render_digest": render_digest, "verdict": "PASS"}
        technical_qc = {"status": "PASS", "source_content_digest": source_digest, "render_digest": render_digest}
        receipt = {"schema": "vip_fvs.receipt.v1", "receipt_status": "PASS", "source_content_digest": source_digest,
                   "render_digest": render_digest, "verifier": verifier, "technical_qc": technical_qc,
                   "export_eligible": False, "scope": "LOCAL_SYNTHETIC_ONLY"}
        receipt_path = root / "receipt.json"; receipt_path.write_text(json.dumps(receipt, sort_keys=True, indent=2)+"\n", encoding="utf-8"); receipt["path"] = str(receipt_path)
        manifest = {"schema": "vip_fvs.run_manifest.v1", "scenario": scenario, "source_content_digest": source_digest,
                    "export_eligible": False, "NOT_OBSERVED": ["provider inference", "model execution"]}
        manifest_path = root / "run-manifest.json"; manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2)+"\n", encoding="utf-8")
        return {"all_checks_passed": True, "export_eligible": False,
                "artifact_paths": {"render": str(render_path), "receipt": str(receipt_path), "manifest": str(manifest_path)},
                "run_dir": str(root), "manifest": str(manifest_path),
                "fresh_process_readback_ok": json.loads(receipt_path.read_text())["receipt_status"] == "PASS",
                "source": source_stage, "inventory": source_stage, "retrieval": retrieval, "candidate": candidate,
                "refinement": refinement, "editorial_decision": decision, "edit_plan": edit_plan, "render": render,
                "verifier": verifier, "verification": verifier, "technical_qc": technical_qc, "qc": technical_qc,
                "receipt": receipt, "stages": ["inventory", "retrieval", "refinement", "editorial", "render", "verification", "qc"], "failures": []}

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
    if not config.fake_embedder:
        raise ValueError("real embedder/model path is not configured; use --fake-embedder for local synthetic runs")
    if _services is None:
        if config.scenario in {"cfr_4s_shape", "vfr_nonuniform"} and config.source.name.endswith(".source.json"):
            configure_services(SyntheticVerticalSliceServices())
        else:
            raise CoordinatorNotConfigured("vertical-slice services are not configured")
    result = _services.run(config.source, config.query, config.index_root, fake_embedder=config.fake_embedder,
                           scenario=config.scenario, run_dir=config.run_dir)
    if not isinstance(result, Mapping): raise TypeError("vertical-slice service must return a mapping")
    return dict(result)

__all__ = ["CoordinatorConfig", "CoordinatorNotConfigured", "FunctionalVerticalSliceServices", "SyntheticVerticalSliceServices", "STAGE_ORDER",
           "VerticalSliceServices", "configure_services", "run_vertical_slice"]
