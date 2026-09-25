"""Fail-closed orchestration for the local functional vertical slice."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib, json, subprocess, sys
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol

from . import local_semantic
from .pilot_authorization import load_pilot_authorization, require_pilot_authorization
from .source_adapter import SourceBinding

class CoordinatorNotConfigured(RuntimeError):
    """Invocation before integration services are installed."""

class VerticalSliceServices(Protocol):
    def run(self, source: Path, query: str, index_root: Path, *, fake_embedder: bool,
            scenario: str, run_dir: Path | None,
            local_semantic_runtime: local_semantic.LocalSemanticRuntime | None = None) -> Mapping[str, Any]: ...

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


@dataclass(frozen=True)
class MultiSourceRequest:
    """One deterministic local invocation over a complete authorized binding set."""

    sources: tuple[SourceBinding, ...]
    query: str
    index_root: Path
    invocation_ref: str
    runtime: local_semantic.CheckedLocalSemanticRuntime
    top_k: int = 5
    run_dir: Path | None = None


@dataclass(frozen=True)
class MultiSourceSourceResult:
    revision_id: str
    content_id: str
    source_path: str
    source_sha256: str
    inventory_digest: str
    policy_decision_ref: str
    custody_state: str
    selected_stream_index: int
    selection_source: str
    invocation_ref: str
    generation_id: str
    space_id: str
    disposition: str
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass(frozen=True)
class MultiSourceHit:
    query: str
    rank: int
    score: float
    row_id: int
    source_revision_id: str
    content_id: str
    source_path: str
    source_sha256: str
    inventory_digest: str
    policy_decision_ref: str
    selected_stream_index: int
    selection_source: str
    invocation_ref: str
    generation_id: str
    space_id: str
    pts: int
    timebase_num: int
    timebase_den: int
    semantic_timestamp_status: str
    thumbnail_path: str | None
    thumbnail_status: str

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)


@dataclass(frozen=True)
class MultiSourceResult:
    generation_id: str
    space_id: str
    invocation_ref: str
    complete: bool
    sources: tuple[MultiSourceSourceResult, ...]
    hits: tuple[MultiSourceHit, ...]
    manifest_path: str | None = None
    # Count of persisted hits this invocation deliberately withheld because the
    # row could not be attributed to a requested binding AND named no foreign
    # location -- the retained previous digest of a changed source, or a digest
    # orphaned by a crashed append.  Reported rather than silently dropped so
    # the accounting stays honest.
    excluded_unattributed_hits: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": "vip_fvs.multisource_result.v1",
            "generation_id": self.generation_id,
            "space_id": self.space_id,
            "invocation_ref": self.invocation_ref,
            "complete": self.complete,
            "semantic_timestamps": "CANDIDATE_ONLY",
            "excluded_unattributed_hits": self.excluded_unattributed_hits,
            "sources": [source.to_dict() for source in self.sources],
            "hits": [hit.to_dict() for hit in self.hits],
        }


def run_multi_source(request: MultiSourceRequest) -> MultiSourceResult:
    """Index/resume each authorized source in stable order, then search once.

    The persistent semantic generation remains the resume state.  This layer
    writes only an optional invocation receipt and does not create a second
    index or source truth store.
    """
    from .retrieval_adapter import index_source, search_index
    from .source_adapter import order_source_bindings
    from persistent_local_index.model_space import build_generation_spec
    from persistent_local_index.storage import connect_db, generation_paths

    if not isinstance(request, MultiSourceRequest):
        raise ValueError("INVALID_MULTISOURCE_REQUEST")
    if not isinstance(request.query, str) or not request.query.strip():
        raise ValueError("INVALID_MULTISOURCE_QUERY")
    if not isinstance(request.invocation_ref, str) or not request.invocation_ref.strip():
        raise ValueError("INVALID_INVOCATION_REF")
    if isinstance(request.top_k, bool) or not isinstance(request.top_k, int) or request.top_k < 1:
        raise ValueError("INVALID_TOP_K")
    if not isinstance(request.runtime, local_semantic.CheckedLocalSemanticRuntime):
        raise ValueError("CHECKED_LOCAL_RUNTIME_REQUIRED")

    sources = order_source_bindings(request.sources)
    index_root = Path(request.index_root)
    spec = build_generation_spec(request.runtime.semantic_space)
    persisted_manifest = index_root / "generations" / spec.generation_id / "manifest.json"
    if persisted_manifest.is_file():
        db = connect_db(generation_paths(persisted_manifest.parent), readonly=True)
        try:
            # A generation written before the revision column existed is still
            # resumable.  A read-only open never migrates by contract, so asking
            # for the column unconditionally would replace a stable refusal with
            # a raw sqlite3 error.  An absent column is read as NULL, which the
            # guards below then treat as "no revision recorded".
            columns = {
                row["name"] for row in db.execute("PRAGMA table_info(source_locations)")
            }
            revision_expr = (
                "source_revision_id" if "source_revision_id" in columns else "NULL"
            )
            for binding in sources:
                # (a) Every location already holding this content must agree that
                # it is this exact path and this revision.  A byte-identical
                # alias, or a location rebound to another revision, cannot be
                # attributed and is refused before anything is written.
                rows = db.execute(
                    "SELECT path, " + revision_expr + " AS source_revision_id"
                    " FROM source_locations WHERE source_sha256=?",
                    (binding.source_sha256,),
                ).fetchall()
                if any(
                    row["path"] != str(binding.source_path)
                    or row["source_revision_id"] != binding.revision_id
                    for row in rows
                ):
                    raise ValueError("AMBIGUOUS_PERSISTED_SOURCE_BINDING")
                # (b) The requested logical revision must not already describe
                # DIFFERENT content at a DIFFERENT location.  Guard (a) alone
                # passes for a never-seen digest, so newly presented bytes under
                # an already-used revision at another path would be committed and
                # one revision_id would end up naming two digests -- permanently
                # breaking the identity lookup for this generation.  A content
                # change at the SAME path is a legitimate lifecycle event (the
                # storage layer supersedes the previous digest), so it is not
                # refused here.
                bound = db.execute(
                    "SELECT path, source_sha256 FROM source_locations WHERE "
                    + revision_expr + "=?",
                    (binding.revision_id,),
                ).fetchall()
                if any(
                    row["path"] != str(binding.source_path)
                    and row["source_sha256"] != binding.source_sha256
                    for row in bound
                ):
                    raise ValueError("SOURCE_REVISION_ALREADY_BOUND_TO_OTHER_CONTENT")
        finally:
            db.close()
    outcomes: list[MultiSourceSourceResult] = []
    for binding in sources:
        disposition = "FAILED"
        error: str | None = None
        try:
            # Use-time policy recheck, repeated immediately before this source is
            # consumed.  A single up-front batch check would let an authorization
            # that expires mid-run silently cover every later source.
            from .source_adapter import recheck_source_policy

            recheck_source_policy(binding)
            indexed = index_source(
                binding,
                index_root,
                image_embedder=request.runtime.image_embedder,
                text_embedder=request.runtime.text_embedder,
                semantic_space=request.runtime.semantic_space,
                fake_embedder=request.runtime.fake,
                invocation_ref=request.invocation_ref,
            )
            summary = indexed.summary
            results = tuple(getattr(summary, "results", ()))
            # A source can be honestly INDEXED and still carry a non-fatal
            # defect (a regenerable thumbnail that failed to publish).  Surface
            # that detail instead of dropping it, so the accounting describes the
            # source's real state rather than a spotless one.
            detail = next((row.error for row in results if row.error), None)
            if getattr(summary, "failed", 0):
                failed_rows = [row.error for row in results if row.disposition == "FAILED"]
                error = ";".join(value for value in failed_rows if value) or "SOURCE_INDEX_FAILED"
            elif getattr(summary, "indexed", 0):
                disposition = "INDEXED"
                error = detail
            elif getattr(summary, "skipped", 0):
                disposition = "SKIPPED_UNCHANGED"
                error = detail
            elif getattr(summary, "reused", 0):
                disposition = "REUSED_DUPLICATE"
                error = detail
            else:
                error = "SOURCE_NOT_ACCOUNTED_FOR"
        except Exception as exc:  # preserve a failed source while continuing the batch
            error = f"{type(exc).__name__}:{exc}"
        outcomes.append(MultiSourceSourceResult(
            revision_id=binding.revision_id,
            content_id=binding.revision_ref.content_id,
            source_path=str(binding.source_path),
            source_sha256=binding.source_sha256,
            inventory_digest=binding.inventory.inventory_digest,
            policy_decision_ref=binding.policy_decision_ref,
            custody_state=binding.custody_state,
            selected_stream_index=binding.revision_ref.selected_stream_index,
            selection_source=binding.revision_ref.selection_source,
            invocation_ref=request.invocation_ref,
            generation_id=spec.generation_id,
            space_id=spec.space_id,
            disposition=disposition,
            error=error,
        ))

    for binding in sources:
        try:
            observed = hashlib.sha256(Path(binding.source_path).read_bytes()).hexdigest()
        except OSError as exc:
            raise ValueError(f"SOURCE_UNREADABLE_AFTER_INDEX:{binding.source_path}") from exc
        if observed != binding.source_sha256:
            raise ValueError(f"SOURCE_MUTATED_DURING_MULTISOURCE_RUN:{binding.source_path}")

    # A generation may predate this invocation; if no source succeeded and no
    # persisted generation exists, return visible failures without hiding them
    # behind a missing-index exception.
    manifest = index_root / "generations" / spec.generation_id / "manifest.json"
    raw_hits: tuple[Any, ...] = ()
    if manifest.is_file():
        searched = search_index(
            index_root,
            request.query,
            top_k=request.top_k,
            image_embedder=request.runtime.image_embedder,
            text_embedder=request.runtime.text_embedder,
            semantic_space=request.runtime.semantic_space,
            fake_embedder=request.runtime.fake,
            invocation_ref=request.invocation_ref,
        )
        raw_hits = searched.hits

    by_identity = {
        (binding.revision_id, binding.source_sha256, str(binding.source_path)): binding
        for binding in sources
    }
    bound_paths = {str(binding.source_path) for binding in sources}
    hit_records: list[MultiSourceHit] = []
    excluded_unattributed_hits = 0
    for hit in raw_hits:
        revision_id = getattr(hit, "source_revision_id", None)
        source_path = getattr(hit, "source_path", None)
        key = (str(revision_id or ""), str(hit.source_sha256), str(source_path or ""))
        binding = by_identity.get(key)
        if binding is None:
            # Two persisted states are expected rather than foreign.  The index
            # deliberately retains the PREVIOUS digest of a changed source until
            # the new content commits, and a crashed append can leave a digest
            # with no location row at all.  Neither may abort the whole
            # invocation: aborting there would discard the per-source accounting
            # that the documented per-source failure isolation exists to produce.
            # Withholding the row and counting it keeps both isolation and
            # accounting honest.  A row naming a location that was never
            # requested is genuine foreign provenance and still fails closed.
            if source_path is None or str(source_path) in bound_paths:
                excluded_unattributed_hits += 1
                continue
            raise ValueError("UNKNOWN_PERSISTED_SOURCE_PROVENANCE")
        hit_records.append(MultiSourceHit(
            query=str(hit.query), rank=int(hit.rank), score=float(hit.score), row_id=int(hit.row_id),
            source_revision_id=binding.revision_id, content_id=binding.revision_ref.content_id,
            source_path=str(binding.source_path), source_sha256=binding.source_sha256,
            inventory_digest=binding.inventory.inventory_digest,
            policy_decision_ref=binding.policy_decision_ref,
            selected_stream_index=binding.revision_ref.selected_stream_index,
            selection_source=binding.revision_ref.selection_source,
            invocation_ref=request.invocation_ref, generation_id=spec.generation_id,
            space_id=spec.space_id, pts=int(hit.pts), timebase_num=int(hit.timebase_num),
            timebase_den=int(hit.timebase_den), semantic_timestamp_status="CANDIDATE_ONLY",
            thumbnail_path=hit.thumbnail_path, thumbnail_status=str(hit.thumbnail_status),
        ))

    complete = all(
        outcome.disposition in {"INDEXED", "SKIPPED_UNCHANGED", "REUSED_DUPLICATE"}
        for outcome in outcomes
    )
    provisional = MultiSourceResult(
        generation_id=spec.generation_id, space_id=spec.space_id,
        invocation_ref=request.invocation_ref, complete=complete,
        sources=tuple(outcomes), hits=tuple(hit_records),
        excluded_unattributed_hits=excluded_unattributed_hits,
        manifest_path=str(Path(request.run_dir) / "multisource-result.json") if request.run_dir else None,
    )
    if request.run_dir is not None:
        _write_json(Path(request.run_dir) / "multisource-result.json", provisional.to_dict())
    return provisional

class FunctionalVerticalSliceServices:
    """Compose bounded stages and persist a digest-bound synthetic-only receipt."""
    def __init__(self, stages: Mapping[str, Stage] | None = None) -> None:
        self._stages = dict(stages or {})

    def run(self, source: Path, query: str, index_root: Path, *, fake_embedder: bool,
            scenario: str, run_dir: Path | None,
            local_semantic_runtime: local_semantic.LocalSemanticRuntime | None = None) -> Mapping[str, Any]:
        root = Path(run_dir or (index_root / "runs" / scenario)); root.mkdir(parents=True, exist_ok=True)
        context: dict[str, Any] = {"source": str(source), "query": query, "index_root": str(index_root),
            "scenario": scenario, "fake_embedder": bool(fake_embedder), "network_allowed": False,
            "model_download_allowed": False, "export_eligible": False}
        if local_semantic_runtime is not None:
            # The checked runtime is an input to the real service boundary; it
            # must remain visible to stages rather than being silently dropped.
            context["local_semantic_runtime"] = local_semantic_runtime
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
            scenario: str, run_dir: Path | None,
            local_semantic_runtime: local_semantic.LocalSemanticRuntime | None = None) -> Mapping[str, Any]:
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
        from vip_fvs.retrieval_adapter import retrieve
        retrieval_kwargs: dict[str, Any] = {
            "fake_embedder": fake_embedder,
            "invocation_ref": "fvs:retrieval",
        }
        if local_semantic_runtime is not None:
            # A checked real runtime is authoritative; pass its explicit
            # embedders and semantic-space identity through without allowing
            # the synthetic fallback seam to replace them.
            retrieval_kwargs.update(
                image_embedder=local_semantic_runtime.image_embedder,
                text_embedder=local_semantic_runtime.text_embedder,
                semantic_space=local_semantic_runtime.semantic_space,
                fake_embedder=False,
            )
        retrieval_result = retrieve(binding, query, root / "index", **retrieval_kwargs)
        retrieval = {"generation_id": retrieval_result.generation_id, "space_id": retrieval_result.space_id,
                     "fake_embedder_used": retrieval_result.fake_embedder_used,
                     "hits": [getattr(hit, "__dict__", hit) for hit in retrieval_result.hits]}
        candidate = {"evidence_class": "MATCHED", "time_domain": "semantic_seconds", "binding_eligible": False,
                     "refinement_eligibility": "NOT_ELIGIBLE", "source_content_digest": source_digest}
        refinement = {"time_domain": "source_pts", "precision": "source-pts", "pts_ticks": pts,
                      "pts_deltas_ticks": deltas, "time_base": tb, "nonuniform": nonuniform,
                      "nominal_fps_shortcut_used": False, "source_content_digest": source_digest,
                      "binding_eligible": True, "evidence_class": "MEASURED", "refinement_id": "refinement-1"}
        # Route the candidate through Gate-3 ingress; the JSON recipe is an
        # explicitly synthetic measurement seam, never a real-media claim.
        from gate3.ingress import validate_candidate
        ingress = validate_candidate({"assertion_id":"candidate:1","source_revision_id":revision_id,"interval_id":"interval:1",
            "stream_index":0,"time_domain":"semantic_seconds","origin_description":"synthetic retrieval locator","start":0,"end":1,
            "endpoint_semantics":"half_open","evidence_assertion_refs":[],"producer_attempt_id":"attempt:1","evidence_class":"MATCHED",
            "producer_kind":"model","invocation_ref":"synthetic-query","precision":"semantic-window","uncertainty":"unknown",
            "assertion_status":"ACTIVE","refinement_eligibility":"NOT_ELIGIBLE","binding_eligible":False,
            "method":{"method_kind":"model_scored","tool":"persistent_local_index","derivation":"fake semantic seam","config_digest":"synthetic"}},
            stage_idempotency_key="fvs:synthetic")
        candidate["ingress_disposition"] = ingress["disposition"]
        # Gate-3 C2 owns the authoritative refinement.  The descriptor is the indexed source
        # identity; its local decoder seam materializes a source-native container *under the
        # inventory chain* and the refinement adapter re-hashes/measures that named path.  This
        # is deliberately not a detached ``measured.synthetic.mp4`` artifact.
        from gate3.fixturegen import build_mp4
        native_dir = root / "inventory" / "source-native"
        measured_path = native_dir / "source-native.mp4"
        native_dir.mkdir(parents=True, exist_ok=True)
        sample_deltas = [b - a for a, b in zip(pts, pts[1:])] + [max(1, deltas[-1] if deltas else 1)]
        measured_path.write_bytes(build_mp4(media_timescale=int(tb["den"]), sample_deltas=sample_deltas))
        from gate3.container import parse_iso_bmff_timing
        measured = parse_iso_bmff_timing(measured_path)
        from vip_fvs.refinement_adapter import refine_retrieval_candidate
        native_digest = measured["source_bytes_sha256"]
        native_hit = {"pts": int(measured["pts_ticks"][-1]), "source_path": str(measured_path),
                      "source_sha256": native_digest, "timebase_num": int(tb["num"]),
                      "timebase_den": int(tb["den"]), "invocation_ref": "fvs:source-native"}
        refined = refine_retrieval_candidate(
            native_hit, source_revision_id=revision_id,
            requested_pts=(int(measured["pts_ticks"][0]), int(measured["pts_ticks"][-1])),
            stream_index=0, attempt_id="fvs:refinement", stage_idempotency_key="fvs:source-native",
            tool_identity={"name": "gate3.synthetic", "version": "v1"},
            selected_stream_index=0,
        )
        authoritative = dict(refined.measured_refinement)
        if not refined.binding_eligible:
            raise ValueError(f"Gate-3 refinement did not bind: {authoritative}")
        from gate3 import authority
        authoritative["evidence_digest"] = authority.evidence_digest(authority.RECORD_KIND_REFINEMENT, authoritative)
        refinement["source_native_path"] = str(measured_path)
        refinement["source_native_content_digest"] = native_digest
        refinement["refinement_id"] = authoritative["refinement_id"]
        from vip_fvs.editorial_plan import editorial_decision, build_edit_plan
        decision_obj = editorial_decision(decision_id="decision-1", principal_kind="SYNTHETIC_HUMAN", principal_ref="fixture:synthetic",
                                          refinement_id=authoritative["refinement_id"], plan_revision=1, rationale="bounded local synthetic acceptance decision",
                                          fixture_scope="SYNTHETIC_FIXTURE")
        decision = {"decision_id": decision_obj.decision_id, "principal_kind": decision_obj.principal_kind, "principal_ref": decision_obj.principal_ref,
                    "fixture_scope": "SYNTHETIC_FIXTURE", "rationale": "bounded local synthetic acceptance decision"}
        plan_record = {"plan_id":"plan-1","plan_scope":"SYNTHETIC_FIXTURE","export_eligible":False,
                       "placements":[{"placement_id":"placement-1","timeline_start_ticks":0,"timeline_end_ticks":max(1, pts[-1]),"track_id":"V1"}]}
        edit_plan_obj = build_edit_plan(plan_id="plan-1", plan_revision=1, refinement=authoritative,
                                        decision=decision_obj, placements=[], source_revision_ids=[revision_id])
        edit_plan = {"plan_id": edit_plan_obj.plan_id, "plan_scope": "SYNTHETIC_FIXTURE", "export_plan_structurally_valid": True,
                     "export_eligible": False, "source_revision_ids": [source_stage["revision_id"]],
                     "refinement_evidence_digest": source_digest}
        from gate3.render_adapter import SyntheticRenderAdapter, verify_rendered_output
        render_out = SyntheticRenderAdapter().render(plan_record, out_path=str(root / "render.synthetic"))
        render_artifact = render_out["artifact"]; verify_rendered_output(render_artifact)
        render_path = Path(render_artifact["path"]); render_digest = render_artifact["digest"]
        render = {"path": str(render_path), "digest": render_digest, "production_eligible": False,
                  "production_renderer_selected": False, "attribution_verified": True, "export_eligible": False}
        verification_dir = root / "verification"
        from gate3.verify import run_verification
        persisted_verifier = run_verification(
            evidence_dir=str(verification_dir), subjects=[authoritative],
            container_path=str(measured_path), config_digest="fvs.synthetic", attempt_id="fvs:verify")
        from gate3.receipt import measurement_record
        (verification_dir / "container-measurement.json").write_text(
            json.dumps(measurement_record(measured), sort_keys=True, indent=2) + "\n",
            encoding="utf-8")
        attestation = persisted_verifier["attestation"]
        verifier = {"agreement": attestation["agreement"], "source_content_digest": source_digest,
                    "measured_source_digest": attestation["named_input_digest"], "render_digest": render_digest,
                    "verdict": "PASS" if attestation["agreement"] == "AGREE" else "DISAGREE",
                    "attestation": attestation, "verifier_entry_point_id": attestation["verifier_entry_point_id"],
                    "report_path": str(verification_dir / "verification-report.json")}
        from gate3.qc import QCReport
        qc_report = QCReport("qc-1", render_artifact["artifact_id"], "technical",
                             checks=[{"check": "render_attribution", "result": "PASS", "evidence_class": "MEASURED"}],
                             supporting_evidence_refs=[authoritative["evidence_digest"]],
                             verifier_attestation=attestation, support_records={authoritative["evidence_digest"]: authoritative},
                             source_content_digest=attestation["named_input_digest"])
        technical_qc = {"status": qc_report.status, "source_content_digest": source_digest,
                        "render_digest": render_digest, "report": qc_report.to_record()}
        from gate3.receipt import verify_verifier_report
        verifier_ok, verifier_errors = verify_verifier_report(
            persisted_verifier, subject_ref=authoritative["refinement_id"],
            source_content_digest=attestation["named_input_digest"], stream_index=0,
            expected_verifier_attempt_id="fvs:verify")
        # Consume the persisted Gate-3 evidence through the authoritative receipt builder.  The
        # coordinator used to hand-author a small receipt here, which bypassed the claimability
        # gates (attempt binding, resource substance, discriminating VFR evidence, module records,
        # and complete artifact inventory).  Keep this path synthetic/local and export-ineligible.
        from gate3.discriminating import build_discriminating_report
        from gate3.fixturegen import build_mp4
        from gate3.lease import Lease
        from gate3.receipt import build_receipt, measurement_record
        from gate3.runmanifest import (build_module_execution_records, derive_module_totals,
                                       load_bearing_digests, persist_run_manifest)
        evidence_dir = root / "receipt-evidence"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        axis_dir = evidence_dir / "axis"
        axis_dir.mkdir(parents=True, exist_ok=True)
        # For a CFR candidate, the selected candidate itself is the authoritative control.  This
        # keeps the discriminating axis bound to the measured candidate digest.  A VFR candidate
        # uses a separate synthetic CFR control and therefore remains correctly non-claimable on
        # the candidate-control binding axis.
        if scenario == "cfr_4s_shape":
            control_path = measured_path
        else:
            control_path = axis_dir / "control-cfr.mp4"
            control_path.write_bytes(build_mp4(media_timescale=25, sample_deltas=(13, 12, 13, 12)))
        fixture_path = axis_dir / "fixture-vfr.mp4"
        fixture_path.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 80, 120)))
        disc = build_discriminating_report(control_path=str(control_path), fixture_path=str(fixture_path),
                                           verifier_attempt_id="fvs:verify", out_dir=str(axis_dir))
        resource_lease = Lease(evidence_dir=str(evidence_dir), watched_dir=str(root),
                               attempt_id="fvs:verify", run_id=scenario)
        with resource_lease:
            resource_lease.phase_enter("synthetic-chain")
            resource_lease.sample_disk()
            resource_lease.phase_exit("synthetic-chain")
        # Persist only after release so wall-clock and completion observations are substantive.
        resource_lease.evidence()
        resource_path = evidence_dir / "lease-evidence.json"
        # Lease.evidence writes its own canonical record at this path.
        # Run the repository's concrete synthetic Gate-3 module and derive the persisted
        # execution record from its subprocess result.  The receipt resolves its expected
        # module inventory from the same load-bearing path, so a caller-authored placeholder
        # cannot manufacture suite completeness.  This remains local-only: no network,
        # provider, model, or export path is involved.
        module_entries = sorted({p.split(":", 1)[0] for p in load_bearing_digests(Path.cwd())
                                 if p.split(":", 1)[0].startswith("tests/gate3/test_")})
        module_records = []
        for module_path in module_entries:
            completed = subprocess.run(
                [sys.executable, "-c",
                 "import runpy; runpy.run_path(%r, run_name='__main__')" % module_path],
                cwd=Path.cwd(), capture_output=True, text=True, check=False,
            )
            module_records.append({
                "module": Path(module_path).stem, "phase": "gate3", "executed": True,
                "returncode": completed.returncode,
                "outcome": "PASS" if completed.returncode == 0 else "FAILED",
                "stdout": completed.stdout, "stderr": completed.stderr,
            })
        module_collection = build_module_execution_records(
            run_id=scenario, attempt_id="fvs:verify", idempotency_key="fvs:" + scenario,
            candidate_revision=revision_id, records=module_records)
        module_path = evidence_dir / "module-execution-records.json"
        persist_run_manifest(module_collection, module_path)
        module_totals = derive_module_totals(module_collection)
        manifest = {"schema": "vip_fvs.run_manifest.v1", "scenario": scenario,
                    "attempt_id": "fvs:verify", "idempotency_key": "fvs:" + scenario,
                    "input_revision_refs": [revision_id], "source_content_digest": source_digest,
                    "source_native_content_digest": native_digest,
                    "tool_runtime_observations": {"modules_executed": module_totals["modules_executed"],
                                                   "tests_passed": module_totals["modules_passed"]},
                    "output_artifact_digests": load_bearing_digests(Path.cwd()),
                    "artifact_paths": {"source_native": str(measured_path),
                                       "render": str(render_path),
                                       "verifier_report": str(verification_dir / "verification-report.json")},
                    "failures": [], "export_eligible": False,
                    "NOT_OBSERVED": ["provider inference", "model execution"]}
        from gate3.runmanifest import persist_run_manifest
        manifest_path = root / "run-manifest.json"
        manifest_digest = persist_run_manifest(manifest, manifest_path)
        persisted_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest_ok = (persisted_manifest.get("attempt_id") == "fvs:verify"
                       and persisted_manifest.get("input_revision_refs") == [revision_id]
                       and persisted_manifest.get("source_native_content_digest") == native_digest
                       and Path(measured_path).is_file()
                       and hashlib.sha256(Path(measured_path).read_bytes()).hexdigest() == native_digest)
        gate3_receipt = build_receipt(
            candidate_sha=revision_id, suite_command="synthetic-local-fvs", passed=module_totals["modules_passed"],
            verifier_report_path=str(verification_dir / "verification-report.json"),
            container_measurement_path=str(verification_dir / "container-measurement.json"),
            resource_evidence_path=str(resource_path), subject_ref=authoritative["refinement_id"],
            discriminating_report_path=str(axis_dir / "discriminating-vfr-report.json"),
            expected_verifier_attempt_id="fvs:verify", control_container_path=str(control_path),
            fixture_container_path=str(fixture_path), run_manifest_path=str(manifest_path),
            module_execution_path=str(module_path), out_dir=str(evidence_dir),
            authoritative_subject_record=authoritative)
        # The public synthetic slice has two intentionally distinct outcomes.  CFR is a
        # claimability path and therefore succeeds only when the authoritative receipt says
        # M3 would be claimable.  VFR is a temporal-measurement path: its local slice may pass
        # while Gate-3 remains non-claimable because the discriminating axis is not bound to the
        # selected VFR candidate.  Preserve that blocker explicitly instead of collapsing it
        # into a failed local execution or silently promoting it.
        module_evidence_healthy = (
            module_totals["modules_executed"] > 0
            and module_totals["modules_passed"] == module_totals["modules_executed"]
            and not module_totals["failures"]
            and all(
                record.get("outcome") == "PASS" and not record.get("error")
                for record in module_records
            )
        )
        # Local temporal success is a bounded receipt for the synthetic slice,
        # not an M3 promotion.  M3 remains a separate non-claimability field;
        # local success still requires healthy persisted module evidence.
        local_temporal_pass = (scenario == "vfr_nonuniform" and verifier_ok
                               and technical_qc["status"] == "PASS" and manifest_ok
                               and module_evidence_healthy)
        local_slice_passed = bool(gate3_receipt["m3_would_be_claimable"] or local_temporal_pass)
        receipt = {"schema": "vip_fvs.receipt.v1", "receipt_status": "PASS" if local_slice_passed else "FAIL", "source_content_digest": source_digest,
                   "render_digest": render_digest, "verifier": verifier, "technical_qc": technical_qc,
                   "manifest_ref": str(manifest_path), "verifier_report_ref": str(verification_dir / "verification-report.json"),
                   "export_eligible": False, "scope": "LOCAL_SYNTHETIC_ONLY",
                   "local_slice_status": "PASS" if local_slice_passed else "FAIL",
                   "gate3_claimability_status": "CLAIMABLE" if gate3_receipt["m3_would_be_claimable"] else "NOT_CLAIMABLE",
                   "gate3_non_claimability_reason": (gate3_receipt["m3_blocked_by"] if not gate3_receipt["m3_would_be_claimable"] else None),
                   "NOT_OBSERVED": (["Gate-3 M3 promotion for VFR candidate"] if not gate3_receipt["m3_would_be_claimable"] else []),
                   "gate3_receipt": gate3_receipt,
                   "authoritative_rederivation": {"verifier_report_status": "PASS" if verifier_ok else "FAIL",
                       "verifier_errors": verifier_errors, "qc_status": technical_qc["status"],
                       "manifest_status": "PASS" if manifest_ok else "FAIL",
                       "manifest_digest": manifest_digest}}
        receipt_path = root / "receipt.json"; receipt_path.write_text(json.dumps(receipt, sort_keys=True, indent=2)+"\n", encoding="utf-8"); receipt["path"] = str(receipt_path)
        return {"all_checks_passed": local_slice_passed, "export_eligible": False,
                "artifact_paths": {"render": str(render_path), "receipt": str(receipt_path), "manifest": str(manifest_path)},
                "run_dir": str(root), "manifest": str(manifest_path),
                "fresh_process_readback_ok": json.loads(receipt_path.read_text())["receipt_status"] == "PASS",
                "source": source_stage, "inventory": {**source_stage, "source_native_path": str(measured_path), "source_native_sha256": native_digest}, "retrieval": retrieval, "candidate": candidate,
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
                       scenario: str = "cfr_4s_shape", run_dir: str | Path | None = None,
                       local_semantic_config: Any = None, pilot_authorization: Any = None,
                       output_root: str | Path | None = None) -> dict[str, Any]:
    # Resolve and authorize real-mode inputs before _validate_config checks
    # source existence.  A missing/invalid owner authorization is the outer
    # boundary and must not be masked by a filesystem check (or reach model,
    # decode, or index setup).
    if not bool(fake_embedder):
        source_path = Path(source).expanduser()
        index_path = Path(index_root).expanduser()
        if not str(query).strip():
            raise ValueError("query must not be empty")
        if not str(scenario).strip():
            raise ValueError("scenario must not be empty")
        resolved_output = Path(output_root).expanduser() if output_root is not None else (
            (Path(run_dir).expanduser() if run_dir is not None else index_path / "runs" / str(scenario))
        )
        if isinstance(pilot_authorization, (str, Path)):
            pilot_authorization = load_pilot_authorization(Path(pilot_authorization))
        if local_semantic_config is None:
            # Authorization remains the first gate even when runtime config is
            # absent; derive no model/runtime state before it passes.
            require_pilot_authorization(
                pilot_authorization, source_path=source_path, model_contract=None,
                index_root=index_path, output_root=resolved_output,
            )
        model_contract = (local_semantic_config.get("model_contract")
                          if isinstance(local_semantic_config, Mapping)
                          else getattr(local_semantic_config, "model_contract", local_semantic_config))
        require_pilot_authorization(
            pilot_authorization, source_path=source_path, model_contract=model_contract,
            index_root=index_path, output_root=resolved_output,
        )

    config = _validate_config(source, query, index_root, fake_embedder=fake_embedder, scenario=scenario, run_dir=run_dir)
    runtime = None
    if not config.fake_embedder:
        if local_semantic_config is None:
            raise ValueError("LOCAL_SEMANTIC_CONFIG_REQUIRED")
        if isinstance(local_semantic_config, local_semantic.CheckedLocalSemanticRuntime):
            runtime = local_semantic_config
        else:
            runtime = local_semantic.build_local_semantic_runtime(local_semantic_config)
        if runtime.fake:
            raise ValueError("REAL_RUNTIME_MUST_NOT_BE_FAKE")
    if _services is None:
        if ((config.fake_embedder or runtime is not None)
                and config.scenario in {"cfr_4s_shape", "vfr_nonuniform"}
                and config.source.name.endswith(".source.json")):
            configure_services(SyntheticVerticalSliceServices())
        else:
            raise CoordinatorNotConfigured("vertical-slice services are not configured")
    kwargs: dict[str, Any] = {"fake_embedder": config.fake_embedder, "scenario": config.scenario, "run_dir": config.run_dir}
    if runtime is not None:
        kwargs["local_semantic_runtime"] = runtime
    try:
        result = _services.run(config.source, config.query, config.index_root, **kwargs)
    except TypeError as exc:
        if runtime is None or "local_semantic_runtime" not in str(exc):
            raise
        raise CoordinatorNotConfigured("configured real service must accept local_semantic_runtime") from exc
    if not isinstance(result, Mapping): raise TypeError("vertical-slice service must return a mapping")
    return dict(result)

__all__ = ["CoordinatorConfig", "CoordinatorNotConfigured", "FunctionalVerticalSliceServices", "SyntheticVerticalSliceServices", "STAGE_ORDER",
           "VerticalSliceServices", "configure_services", "run_vertical_slice"]
