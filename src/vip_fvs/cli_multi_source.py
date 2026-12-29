"""Product CLI adapter for synthetic multi-source indexing."""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
from typing import Any

from .corpus_admission import CorpusAdmissionError


def index_multi_product(args: Any, runtime: Any, engine: Any) -> Mapping[str, Any]:
    if not args.fake_embedder:
        raise ValueError("MULTI_SOURCE_REAL_AUTHORIZATION_NOT_SUPPORTED")
    if not getattr(args, "_synthetic_attestations", None):
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")
    from .multi_source_index import index_multi_source_manifest
    from .source_adapter import load_multi_source_manifest

    manifest = load_multi_source_manifest(Path(args.manifest))
    result = index_multi_source_manifest(
        manifest,
        index_root=Path(args.index_root),
        engine=engine,
        semantic_space=runtime.semantic_space,
        image_embedder=runtime.image_embedder,
        authorize_source=lambda _entry: True,
        synthetic_attestations=args._synthetic_attestations,
        synthetic_authorizations=args._synthetic_authorizations,
    )
    return _index_result_summary(result)


def _index_result_summary(result: Any) -> Mapping[str, Any]:
    dispositions = tuple(item.disposition for item in result.results)
    return {
        "operation": "index-multi",
        "manifest_digest": result.manifest_digest,
        "generation_id": result.generation_id,
        "space_id": result.space_id,
        "indexed": dispositions.count("INDEXED"),
        "skipped": dispositions.count("SKIPPED_UNCHANGED"),
        "reused": dispositions.count("REUSED_DUPLICATE"),
        "failed": dispositions.count("FAILED"),
        "results": [
            {**asdict(item), "source_path": str(item.source_path)}
            for item in result.results
        ],
    }


_OCCURRENCES = {"amber": "red", "amber_copy": "red", "azure": "blue", "jade": "green"}


def _operator_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate and query a synthetic-only multi-source fixture index",
    )
    parser.add_argument("--output-root", required=True, help="new dedicated output directory")
    parser.add_argument("--source-occurrence", action="append", required=True,
                        choices=tuple(_OCCURRENCES), help="explicit generated fixture occurrence; repeat to select")
    parser.add_argument("--query", required=True, help="query text for the synthetic fixture run")
    return parser


def _new_output_root(raw_path: str) -> Path:
    path = Path(raw_path)
    if not path.is_absolute() or ".." in path.parts or path.name in {"", ".", ".."}:
        raise ValueError("OUTPUT_ROOT_MUST_BE_ABSOLUTE_NORMALIZED")
    cursor = Path(path.anchor)
    for component in path.parts[1:-1]:
        cursor /= component
        try:
            info = cursor.lstat()
        except OSError as exc:
            raise ValueError("OUTPUT_ROOT_PARENT_UNAVAILABLE") from exc
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise ValueError("OUTPUT_ROOT_PARENT_UNSAFE")
    try:
        os.mkdir(path, 0o700)
    except FileExistsError as exc:
        raise ValueError("OUTPUT_ROOT_MUST_BE_NEW") from exc
    return path


_CLI_SUBPROCESS_TIMEOUT_SECONDS = 120.0
_FFMPEG_VERSION_TIMEOUT_SECONDS = 15.0
_FFMPEG_GENERATE_TIMEOUT_SECONDS = 60.0


def _run_cli(
    repo_root: Path,
    arguments: list[str],
    *,
    timeout: float | None = None,
) -> subprocess.CompletedProcess[str]:
    effective_timeout = _CLI_SUBPROCESS_TIMEOUT_SECONDS if timeout is None else timeout
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        (str(repo_root / "src"), str(repo_root / "experiments"), env.get("PYTHONPATH", ""))
    ).rstrip(os.pathsep)
    try:
        return subprocess.run(
            [sys.executable, "-m", "vip_fvs.cli", *arguments], cwd=repo_root, env=env,
            capture_output=True, text=True, check=False, timeout=effective_timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("CLI_SUBPROCESS_TIMEOUT") from exc


def _ffmpeg_version_line(ffmpeg: str) -> str:
    try:
        completed = subprocess.run(
            [ffmpeg, "-version"],
            check=True,
            capture_output=True,
            text=True,
            timeout=_FFMPEG_VERSION_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("FFMPEG_VERSION_TIMEOUT") from exc
    lines = completed.stdout.splitlines()
    if not lines:
        raise RuntimeError("FFMPEG_VERSION_UNAVAILABLE")
    return lines[0]


def _generate_synthetic_clip(ffmpeg: str, source: Path, colour: str) -> None:
    try:
        subprocess.run(
            [
                ffmpeg, "-v", "error", "-y", "-f", "lavfi", "-i",
                f"color=c={colour}:s=64x48:d=1:r=4", "-c:v", "libx264",
                "-pix_fmt", "yuv420p", str(source),
            ],
            check=True,
            capture_output=True,
            timeout=_FFMPEG_GENERATE_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        source.unlink(missing_ok=True)
        raise RuntimeError("FFMPEG_FIXTURE_GENERATION_TIMEOUT") from exc


def _synthetic_profile() -> dict[str, object]:
    assets = (("tokenizer.json", "a" * 64),)
    processor_payload = json.dumps(
        {"identity_mapping": "vip-processor-assets-v1",
         "assets": [{"name": name, "sha256": digest} for name, digest in sorted(assets)]},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return {
        "profile_id": "vip-v2-siglip2-base-224", "model_id": "google/siglip2-base-patch16-224",
        "family": "siglip2", "frozen_revision": "1" * 40, "weights_sha256": "c" * 64,
        "processor_asset_digests": [list(item) for item in assets],
        "processor_digest": hashlib.sha256(processor_payload.encode("utf-8")).hexdigest(),
        "image_preprocessing_digest": "b" * 64,
        "text_preprocessing_contract": "vip-v2-siglip2-base-224:text-synthetic:v1",
        "image_size": 224, "patch_size": 16, "embedding_dim": 768,
        "output_dtype": "float32", "normalization": "l2", "loader_kind": "siglip2-auto",
        "device_backend": "pytorch-cpu", "precision_policy_id": "siglip2-fp16-compute-fp32-output",
        "precision_policy_version": 1,
    }


def _digest(value: object) -> str:
    from .corpus_separation import canonical_bytes

    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _synthetic_admission(entry: Any, destination: Path) -> tuple[Path, Path]:
    """Create explicitly synthetic P1 inputs bound to one generated occurrence."""
    from gate0.identity import opaque_id
    from . import corpus_separation as cs

    revision = entry.revision_id
    candidate_digest = entry.source_sha256
    evaluation_id, development_id = f"eval-{revision}", f"dev-{revision}"
    relation = {"nodes": [evaluation_id, development_id], "edges": []}
    inventory = [
        {"revision_id": evaluation_id, "source_sha256": "a" * 64, "status": "INCLUDED"},
        {"revision_id": development_id, "source_sha256": "b" * 64, "status": "INCLUDED"},
    ]
    evidence = {
        "schema_version": "vip_fvs.corpus_separation_evidence.v1",
        "artifact_id": f"synthetic:evidence:{revision}", "evidence_state": "SYNTHETIC_ONLY",
        "issuer_policy_ref": "synthetic-policy:v1", "run_id": f"synthetic:run:{revision}",
        "corpus_id": f"synthetic:candidate-corpus:{revision}",
        "inventory": {"records": inventory, "digest": _digest(inventory),
                      "run_id": f"synthetic:run:{revision}", "producer_id": "synthetic:gate0"},
        "relation_inventory": {**relation, "digest": _digest(relation),
                                "run_id": f"synthetic:run:{revision}", "producer_id": "synthetic:gate0"},
        "split": {"allocations": {opaque_id("component", (evaluation_id,)): "EVALUATION",
                                    opaque_id("component", (development_id,)): "DEVELOPMENT"},
                  "relation_inventory_digest": _digest(relation), "run_id": f"synthetic:run:{revision}",
                  "producer_id": "synthetic:gate0"},
        "evaluation_membership": {"revision_ids": [evaluation_id], "count": 1,
                                  "run_id": f"synthetic:run:{revision}", "producer_id": "synthetic:gate0"},
        "development_membership": {"revision_ids": [development_id], "count": 1,
                                   "run_id": f"synthetic:run:{revision}", "producer_id": "synthetic:gate0"},
        "label_version_refs": [{"artifact_id": "synthetic:labels", "digest": "c" * 64,
                                 "run_id": f"synthetic:run:{revision}", "producer_id": "synthetic:gate0"}],
        "policy_rights_refs": [{"artifact_id": "synthetic:rights", "status": "ALLOW",
                                 "run_id": f"synthetic:run:{revision}", "producer_id": "synthetic:gate0"}],
        "candidate": {"revision_id": revision, "source_sha256": candidate_digest},
        "candidate_relation": {
            "nodes": [evaluation_id, development_id, revision], "edges": [], "claimed_complete": True,
            "method_ref": "synthetic:method:v1", "authorization_scope_digest": "0" * 64,
            "run_id": f"synthetic:run:{revision}", "producer_id": "synthetic:relations",
            "inventory_digest": "0" * 64, "split_digest": "0" * 64, "gate0_relation_digest": "0" * 64,
        },
        "trust": {"issuer_ref": "synthetic:issuer", "acceptance_ref": "synthetic:acceptance:v1",
                  "revocation_ref": "synthetic:revocation:v1", "accepted": True, "revoked": False,
                  "accepted_producer_ids": ["synthetic:gate0", "synthetic:relations"]},
    }
    authorization = {
        "schema_version": "vip_fvs.pilot_authorization.v2", "source_revision_id": revision,
        "source_sha256": candidate_digest,
        "corpus_separation_ref": {
            "schema_version": "vip_fvs.corpus_separation_ref.v1",
            "artifact_id": evidence["artifact_id"],
            "artifact_schema_version": "vip_fvs.corpus_separation_evidence.v1",
            "canonical_content_sha256": "0" * 64, "authorized_root_id": "synthetic-root",
            "issuer_policy_ref": "synthetic-policy:v1",
        },
    }
    candidate_relation = evidence["candidate_relation"]
    candidate_relation["authorization_scope_digest"] = cs.authorization_scope_digest(authorization)
    candidate_relation["inventory_digest"] = evidence["inventory"]["digest"]
    candidate_relation["split_digest"] = _digest(evidence["split"])
    candidate_relation["gate0_relation_digest"] = evidence["relation_inventory"]["digest"]
    reference = authorization["corpus_separation_ref"]
    reference["canonical_content_sha256"] = _digest(evidence)

    def trust_policy(row: Mapping[str, Any], ref: Mapping[str, Any]) -> Mapping[str, Any] | None:
        if (row.get("trust", {}).get("issuer_ref") != "synthetic:issuer"
                or ref.get("canonical_content_sha256") != _digest(row)
                or ref.get("artifact_id") != row.get("artifact_id")):
            return None
        return {
            "issuer_ref": "synthetic:issuer", "issuer_policy_ref": "synthetic-policy:v1",
            "artifact_id": row["artifact_id"], "canonical_content_sha256": _digest(row),
            "run_id": row["run_id"], "accepted_producer_ids": ["synthetic:gate0", "synthetic:relations"],
            "acceptance_ref": "synthetic:acceptance:v1", "revocation_ref": "synthetic:revocation:v1",
            "accepted": True, "revoked": False, "evidence_state": "SYNTHETIC_ONLY",
        }

    attestation = cs.verify_synthetic(
        evidence, reference, authorization=authorization,
        checked_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        trust_policy=trust_policy,
    )
    attest_path, binding_path = destination / f"{revision}-attestation.json", destination / f"{revision}-binding.json"
    attest_path.write_text(json.dumps(attestation, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    binding_path.write_text(json.dumps({
        "revision_id": revision, "source_sha256": candidate_digest,
        "authorization": authorization, "locator": str(entry.source_path),
    }, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    return attest_path, binding_path


def _inventory_generated_occurrences(
    occurrences: tuple[str, ...],
    generated: Mapping[str, Path],
    inventory_root: Path,
    policy_use_time: str,
) -> tuple[Any, ...]:
    from gate0.policy import PolicyDecision

    from .source_adapter import inventory_source

    expected_egress = "a" * 64
    bindings = []
    for name in occurrences:
        revision = f"synthetic_{name}"
        policy = PolicyDecision(
            policy_decision_id=f"synthetic_policy_{name}",
            revision_scope=(revision,),
            purpose="DISCOVER",
            sensitivity_consent="SYNTHETIC",
            allowed_artifact_types=("source_manifest", "discovery_authorization"),
            provider_model_boundary="local_only",
            retention_class="SOURCE_REFERENCE",
            expires_at="2099-01-01T00:00:00Z",
            revocation_ref=None,
            egress_manifest_digest=expected_egress,
            decision="ALLOW",
            effective_at_use=True,
        )
        bindings.append(
            inventory_source(
                generated[name],
                inventory_root / revision,
                policy,
                occurrence_id=f"generated_occurrence_{name}",
                revision_id=revision,
                content_id=f"generated_content_{name}",
                now=policy_use_time,
                expected_egress_manifest_digest=expected_egress,
            )
        )
    return tuple(bindings)


def _run_operator(args: argparse.Namespace) -> Mapping[str, Any]:
    occurrences = tuple(args.source_occurrence)
    if len(set(occurrences)) != len(occurrences):
        raise ValueError("SOURCE_OCCURRENCE_DUPLICATE")
    if not args.query.strip():
        raise ValueError("QUERY_REQUIRED")
    root = _new_output_root(args.output_root)
    repo_root = Path(__file__).resolve().parents[2]
    media = root / "media"
    media.mkdir(mode=0o700)
    generated: dict[str, Path] = {}
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None or shutil.which("ffprobe") is None:
        raise ValueError("FFMPEG_AND_FFPROBE_REQUIRED")
    ffmpeg_version = _ffmpeg_version_line(ffmpeg)
    generated_digests: dict[str, str] = {}
    for name in occurrences:
        source = media / f"{name}.mp4"
        _generate_synthetic_clip(ffmpeg, source, _OCCURRENCES[name])
        info = source.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("GENERATED_SOURCE_IDENTITY_REFUSED")
        generated[name] = source

    selection_dir = root / "selection"
    selection_dir.mkdir(mode=0o700)
    proposal_path = selection_dir / "proposal.json"
    source_pairs = tuple((str(generated[name].parent), generated[name].name) for name in occurrences)
    selected = _run_cli(repo_root, [
        "source-select", *[arg for pair in source_pairs for arg in ("--source", *pair)],
        "--output", str(proposal_path),
    ])
    if selected.returncode:
        raise ValueError("SOURCE_SELECTION_FAILED")
    from .source_selection import load_selection_proposal
    proposal = load_selection_proposal(proposal_path)
    proposal_document = proposal.to_dict()
    if (proposal_document["authority"] != "NONE"
            or proposal_document["status"] != "UNVERIFIED_SELECTION_PROPOSAL"
            or tuple((item.root, item.relative_locator) for item in proposal.entries) != source_pairs):
        raise ValueError("UNTRUSTED_SELECTION_REFUSED")

    for name, source in generated.items():
        info = source.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or source.resolve() != source:
            raise ValueError("GENERATED_SOURCE_IDENTITY_REFUSED")
        generated_digests[name] = hashlib.sha256(source.read_bytes()).hexdigest()
    provenance = {
        "schema_version": "vip_fvs.generated_multi_source_fixture.v1",
        "authority": "SYNTHETIC_ONLY", "source_observation": "MEASURED",
        "generator": {"executable": ffmpeg, "version": ffmpeg_version, "codec": "libx264",
                      "recipe": "color=s=64x48:d=1:r=4;pix_fmt=yuv420p"},
        "occurrences": [
            {"occurrence_id": f"generated_occurrence_{name}", "revision_id": f"synthetic_{name}",
             "locator": str(generated[name]), "color": _OCCURRENCES[name],
             "source_sha256": generated_digests[name], "byte_count": generated[name].stat().st_size}
            for name in occurrences
        ],
    }
    (root / "generated-fixture-provenance.json").write_text(
        json.dumps(provenance, sort_keys=True, separators=(",", ":")), encoding="utf-8",
    )

    from .source_adapter import build_multi_source_manifest, save_multi_source_manifest
    policy_use_time = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    bindings = _inventory_generated_occurrences(
        occurrences, generated, root / "inventory", policy_use_time
    )
    manifest = build_multi_source_manifest(bindings)
    if any(entry.source_sha256 != generated_digests[entry.revision_id.removeprefix("synthetic_")]
           for entry in manifest.entries):
        raise ValueError("GENERATED_SOURCE_DIGEST_MISMATCH")
    manifest_path = root / "manifest.json"
    save_multi_source_manifest(manifest, manifest_path)
    if not manifest.entries or any(entry.custody_state != "PRESERVED" for entry in manifest.entries):
        raise ValueError("GENERATED_MANIFEST_PROVENANCE_REFUSED")

    profile_path = root / "synthetic-profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile(), sort_keys=True, separators=(",", ":")), encoding="utf-8")
    admission_dir = root / "synthetic-admission"
    admission_dir.mkdir(mode=0o700)
    admission_args: list[str] = []
    for entry in manifest.entries:
        attest_path, binding_path = _synthetic_admission(entry, admission_dir)
        admission_args.extend(("--synthetic-attestation", str(attest_path),
                               "--synthetic-binding", str(binding_path)))
    index_root = root / "index"
    indexed = _run_cli(repo_root, [
        "index-multi", "--manifest", str(manifest_path), "--index-root", str(index_root),
        "--fake-embedder", "--model-profile-json", str(profile_path), *admission_args,
    ])
    if indexed.returncode:
        raise ValueError("INDEX_MULTI_FAILED")
    index_result = json.loads(indexed.stdout)
    if index_result.get("failed") or index_result.get("indexed", 0) + index_result.get("reused", 0) != len(manifest.entries):
        raise ValueError("INDEX_MULTI_INCOMPLETE")

    queries: list[bytes] = []
    for number in (1, 2):
        queried = _run_cli(repo_root, [
            "query-multi", "--manifest", str(manifest_path), "--index-root", str(index_root),
            "--query", args.query, "--top-k", "100", "--fake-embedder",
            "--model-profile-json", str(profile_path),
        ])
        if queried.returncode:
            try:
                refusal = json.loads(queried.stdout).get("error")
            except (json.JSONDecodeError, AttributeError):
                refusal = None
            code = refusal if isinstance(refusal, str) and re.fullmatch(r"[A-Z][A-Z0-9_:-]{0,119}", refusal) else "QUERY_MULTI_FAILED"
            raise ValueError(code)
        raw = queried.stdout.encode("utf-8")
        (root / f"query-{number}.json").write_bytes(raw)
        queries.append(raw)
    query_result = json.loads(queries[0])
    if (query_result.get("generation_id") != index_result.get("generation_id")
            or queries[0] != queries[1]):
        raise ValueError("QUERY_MULTI_GENERATION_OR_DETERMINISM_MISMATCH")
    candidates = query_result.get("candidates", [])
    if not candidates or any(
        item.get("candidate_type") != "POINT"
        or isinstance(item.get("source_sample_pts"), bool)
        or not isinstance(item.get("source_sample_pts"), int)
        or isinstance(item.get("source_timebase_num"), bool)
        or not isinstance(item.get("source_timebase_num"), int)
        or item.get("source_timebase_num", 0) <= 0
        or isinstance(item.get("source_timebase_den"), bool)
        or not isinstance(item.get("source_timebase_den"), int)
        or item.get("source_timebase_den", 0) <= 0
        for item in candidates
    ):
        raise ValueError("QUERY_MULTI_POINT_PROVENANCE_REFUSED")
    return {
        "status": "SYNTHETIC_ONLY", "source_occurrences": list(occurrences),
        "manifest_digest": manifest.manifest_digest, "generation_id": index_result["generation_id"],
        "indexed": index_result["indexed"] + index_result["reused"], "query_processes": 2,
        "queries_identical": True, "candidate_types": [item["candidate_type"] for item in candidates],
        "source_bindings": [{"revision_id": entry.revision_id, "source_sha256": entry.source_sha256}
                            for entry in manifest.entries],
        "export_eligible": False,
    }


def main(argv: list[str] | None = None) -> int:
    args = _operator_parser().parse_args(argv)
    try:
        result = _run_operator(args)
    except (OSError, TypeError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        code = str(exc)
        if re.fullmatch(r"[A-Z][A-Z0-9_:-]{0,119}", code) is None:
            code = "MULTI_SOURCE_FIXTURE_FAILED"
        print(json.dumps({"status": "REFUSED", "error": code}, sort_keys=True, separators=(",", ":")))
        return 1
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
