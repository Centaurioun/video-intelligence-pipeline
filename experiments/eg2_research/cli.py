"""Deterministic offline CLI entrypoint for eg2_research (M1/M2 prep).

Usage:
    PYTHONPATH=src:experiments python3 -m eg2_research.cli <subcommand> ...
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from fractions import Fraction
import json
from pathlib import Path
import sys
from typing import Any, Mapping, Sequence

import numpy as np

from eg2_research.baselines import (
    R3_1_TEXT_EXPORT_SHA256,
    FrozenVectorReranker,
    LexicalSidecarIndex,
    expand_query_variants,
    rrf_fuse,
)
from eg2_research.contracts import (
    ConceptSpec,
    DatasetBundle,
    JudgmentRecord,
    QuerySpec,
    RightsRecord,
    SampleRecord,
    TripletRecord,
    validate_dataset_bundle,
)
from eg2_research.eval_harness import (
    RankedRow,
    compare_arms,
    evaluate_arm_rankings,
)
from eg2_research.ft0_package import (
    FT0AuthorizationPacket,
    FT0Config,
    run_ft0_dry_run,
)
from eg2_research.provenance import TemporalCoordinate, build_eg2_space


def _require_exact_int(value: Any, field_name: str) -> int:
    if type(value) is not int:
        raise ValueError(f"{field_name} must be an exact int, got {value!r}")
    return value


def _require_bool(value: Any, field_name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{field_name} must be a bool, got {value!r}")
    return value


def _require_str(value: Any, field_name: str) -> str:
    if type(value) is not str:
        raise ValueError(f"{field_name} must be a str, got {value!r}")
    return value


def _parse_temporal(raw: Mapping[str, Any] | None) -> TemporalCoordinate | None:
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise ValueError("temporal must be a mapping or None")
    raw_pts = raw["selected_frame_pts"]
    if not isinstance(raw_pts, (list, tuple)):
        raise ValueError("selected_frame_pts must be a list or tuple")
    return TemporalCoordinate(
        stream_index=_require_exact_int(raw["stream_index"], "temporal.stream_index"),
        timebase_num=_require_exact_int(raw["timebase_num"], "temporal.timebase_num"),
        timebase_den=_require_exact_int(raw["timebase_den"], "temporal.timebase_den"),
        start_pts=_require_exact_int(raw["start_pts"], "temporal.start_pts"),
        end_pts_exclusive=_require_exact_int(raw["end_pts_exclusive"], "temporal.end_pts_exclusive"),
        selected_frame_pts=tuple(
            _require_exact_int(x, "temporal.selected_frame_pts[]") for x in raw_pts
        ),
        allow_duplicate_pts=(
            _require_bool(raw["allow_duplicate_pts"], "temporal.allow_duplicate_pts")
            if "allow_duplicate_pts" in raw
            else False
        ),
        time_domain=(
            _require_str(raw["time_domain"], "temporal.time_domain")
            if "time_domain" in raw
            else "SOURCE_PTS"
        ),
    )


def _parse_rights(raw: Mapping[str, Any]) -> RightsRecord:
    if not isinstance(raw, Mapping):
        raise ValueError("rights must be a mapping")
    derived_artifact_cleared = (
        _require_bool(raw["derived_artifact_cleared"], "rights.derived_artifact_cleared")
        if "derived_artifact_cleared" in raw and raw["derived_artifact_cleared"] is not None
        else None
    )
    retention_deletion_ref: str | None = None
    if "retention_deletion_ref" in raw and raw["retention_deletion_ref"] is not None:
        retention_deletion_ref = _require_str(
            raw["retention_deletion_ref"], "rights.retention_deletion_ref"
        )
        if not retention_deletion_ref.strip():
            raise ValueError("rights.retention_deletion_ref must be a non-empty string")
    return RightsRecord(
        rights_cleared=_require_bool(raw["rights_cleared"], "rights.rights_cleared"),
        training_cleared=_require_bool(raw["training_cleared"], "rights.training_cleared"),
        cloud_transfer_cleared=_require_bool(raw["cloud_transfer_cleared"], "rights.cloud_transfer_cleared"),
        minors_excluded=_require_bool(raw["minors_excluded"], "rights.minors_excluded"),
        license_or_grant_ref=_require_str(raw["license_or_grant_ref"], "rights.license_or_grant_ref"),
        pii_redacted=_require_bool(raw["pii_redacted"], "rights.pii_redacted"),
        derived_artifact_cleared=derived_artifact_cleared,
        retention_deletion_ref=retention_deletion_ref,
    )


def load_dataset_bundle_json(path: Path) -> DatasetBundle:
    """Deserialize a JSON file into a strongly typed ``DatasetBundle``."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ValueError("DatasetBundle JSON root must be an object")

    samples = tuple(
        SampleRecord(
            sample_id=_require_str(s["sample_id"], "sample.sample_id"),
            source_id=_require_str(s["source_id"], "sample.source_id"),
            source_revision_sha256=_require_str(
                s["source_revision_sha256"], "sample.source_revision_sha256"
            ),
            group_id=_require_str(s["group_id"], "sample.group_id"),
            performer_group_id=_require_str(
                s["performer_group_id"], "sample.performer_group_id"
            ),
            session_id=_require_str(s["session_id"], "sample.session_id"),
            derived_from_asset_id=(
                _require_str(s["derived_from_asset_id"], "sample.derived_from_asset_id")
                if s.get("derived_from_asset_id") is not None
                else None
            ),
            modality=s["modality"],
            temporal=_parse_temporal(s.get("temporal")),
            rights=_parse_rights(s["rights"]),
            synthetic_only=_require_bool(s["synthetic_only"], "sample.synthetic_only"),
        )
        for s in payload["samples"]
    )
    concepts = tuple(
        ConceptSpec(
            concept_id=_require_str(c["concept_id"], "concept.concept_id"),
            canonical_fr=_require_str(c["canonical_fr"], "concept.canonical_fr"),
            family=c["family"],
            en_description=_require_str(c["en_description"], "concept.en_description"),
            tr_aliases=tuple(
                _require_str(x, "concept.tr_aliases[]") for x in c["tr_aliases"]
            ),
            required_visible_evidence=_require_str(
                c["required_visible_evidence"], "concept.required_visible_evidence"
            ),
            hard_negatives=tuple(
                _require_str(x, "concept.hard_negatives[]") for x in c["hard_negatives"]
            ),
        )
        for c in payload["concepts"]
    )
    queries = tuple(
        QuerySpec(
            query_id=_require_str(q["query_id"], "query.query_id"),
            text=_require_str(q["text"], "query.text"),
            language=q["language"],
            concept_id=(
                _require_str(q["concept_id"], "query.concept_id")
                if q.get("concept_id") is not None
                else None
            ),
            modality=q["modality"],
            judged_pool_complete=(
                _require_bool(q["judged_pool_complete"], "query.judged_pool_complete")
                if "judged_pool_complete" in q
                else False
            ),
            has_positive=(
                _require_bool(q["has_positive"], "query.has_positive")
                if q.get("has_positive") is not None
                else None
            ),
        )
        for q in payload["queries"]
    )
    judgments = tuple(
        JudgmentRecord(
            query_id=_require_str(j["query_id"], "judgment.query_id"),
            sample_id=_require_str(j["sample_id"], "judgment.sample_id"),
            reviewer_id=_require_str(j["reviewer_id"], "judgment.reviewer_id"),
            relevance_state=_require_str(j["relevance_state"], "judgment.relevance_state"),
            grade=j.get("grade"),
            evidence_class=(
                _require_str(j["evidence_class"], "judgment.evidence_class")
                if j.get("evidence_class") is not None
                else None
            ),
            evidence_status=(
                _require_str(j["evidence_status"], "judgment.evidence_status")
                if "evidence_status" in j
                else "SYNTHETIC_FIXTURE"
            ),
            rubric_version=(
                _require_str(j["rubric_version"], "judgment.rubric_version")
                if "rubric_version" in j
                else "v1"
            ),
            synthetic_only=(
                _require_bool(j["synthetic_only"], "judgment.synthetic_only")
                if "synthetic_only" in j
                else True
            ),
            uncertainty=(
                _require_str(j["uncertainty"], "judgment.uncertainty")
                if "uncertainty" in j and j["uncertainty"] is not None
                else None
            ),
            adjudication_ref=(
                _require_str(j["adjudication_ref"], "judgment.adjudication_ref")
                if "adjudication_ref" in j and j["adjudication_ref"] is not None
                else None
            ),
        )
        for j in payload["judgments"]
    )
    triplets = tuple(
        TripletRecord(
            triplet_id=_require_str(t["triplet_id"], "triplet.triplet_id"),
            anchor_query=_require_str(t["anchor_query"], "triplet.anchor_query"),
            concept_id=_require_str(t["concept_id"], "triplet.concept_id"),
            positive_sample_id=_require_str(
                t["positive_sample_id"], "triplet.positive_sample_id"
            ),
            negative_sample_id=_require_str(
                t["negative_sample_id"], "triplet.negative_sample_id"
            ),
            split=t["split"],
            hard_negative_type=_require_str(
                t["hard_negative_type"], "triplet.hard_negative_type"
            ),
        )
        for t in payload["triplets"]
    )
    split_by_sample_id = {
        _require_str(k, "split_by_sample_id key"): _require_str(
            v, "split_by_sample_id value"
        )
        for k, v in payload["split_by_sample_id"].items()
    }
    return DatasetBundle(
        bundle_id=_require_str(payload["bundle_id"], "bundle_id"),
        samples=samples,
        concepts=concepts,
        queries=queries,
        judgments=judgments,
        triplets=triplets,
        split_by_sample_id=split_by_sample_id,
        synthetic_only=_require_bool(payload["synthetic_only"], "synthetic_only"),
        human_gold_accepted=(
            _require_bool(payload["human_gold_accepted"], "human_gold_accepted")
            if "human_gold_accepted" in payload
            else False
        ),
    )


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Fraction):
        return f"{obj.numerator}/{obj.denominator}"
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def _build_rankings_for_bundle(
    bundle: DatasetBundle,
    *,
    vectors_by_space: Mapping[str, Mapping[str, np.ndarray]] | None,
    lexical_docs: Sequence[Mapping[str, Any]] | None,
    base_space_id: str,
) -> tuple[
    dict[str, list[RankedRow]],
    dict[str, list[RankedRow]],
    dict[str, list[RankedRow]],
]:
    """Produce deterministic offline B0, B1, and R0 rankings on test candidates."""
    test_sample_ids = sorted(
        s.sample_id for s in bundle.samples if bundle.split_by_sample_id.get(s.sample_id) == "test"
    )
    concepts_by_id = {c.concept_id: c for c in bundle.concepts}

    # Build lexical sidecar for B1.
    sidecar = LexicalSidecarIndex(":memory:")
    try:
        gen_id = f"gen-{base_space_id[:12]}"
        if lexical_docs:
            for doc in lexical_docs:
                cid = str(doc["candidate_id"])
                if cid in test_sample_ids:
                    sidecar.add_document(
                        cid,
                        str(doc.get("generation_id", gen_id)),
                        str(doc["text"]),
                        active=bool(doc.get("active", True)),
                    )
        else:
            for s in bundle.samples:
                if s.sample_id in test_sample_ids:
                    sidecar.add_document(
                        s.sample_id,
                        gen_id,
                        f"{s.sample_id} {s.modality} {s.group_id}",
                        active=True,
                    )

        space_vecs = (
            vectors_by_space.get(base_space_id, {})
            if vectors_by_space is not None
            else {}
        )

        # Fit R0 FrozenVectorReranker on synthetic interaction features from train triplets.
        reranker = FrozenVectorReranker()
        train_features: list[list[float]] = []
        train_labels: list[float] = []
        for t in bundle.triplets:
            if t.split != "train":
                continue
            q_vec = space_vecs.get(t.triplet_id)
            if q_vec is None:
                q_vec = space_vecs.get(t.positive_sample_id)
            p_vec = space_vecs.get(t.positive_sample_id)
            n_vec = space_vecs.get(t.negative_sample_id)
            if q_vec is not None and p_vec is not None and n_vec is not None:
                pos_cos = float(np.dot(q_vec, p_vec))
                pos_mad = float(np.mean(np.abs(q_vec - p_vec)))
                neg_cos = float(np.dot(q_vec, n_vec))
                neg_mad = float(np.mean(np.abs(q_vec - n_vec)))
                train_features.append([pos_cos, pos_mad])
                train_labels.append(1.0)
                train_features.append([neg_cos, neg_mad])
                train_labels.append(0.0)
        if not train_features:
            train_features = [[0.9, 0.05], [0.1, 0.40], [0.8, 0.08], [0.2, 0.35]]
            train_labels = [1.0, 0.0, 1.0, 0.0]
        reranker.fit_pairwise_numpy(
            np.asarray(train_features, dtype=np.float64),
            np.asarray(train_labels, dtype=np.float64),
            lr=0.2,
            steps=40,
        )

        b0_rankings: dict[str, list[RankedRow]] = {}
        b1_rankings: dict[str, list[RankedRow]] = {}
        r0_rankings: dict[str, list[RankedRow]] = {}

        for q in bundle.queries:
            # B0 dense ranking using deterministic query vector if available, else sorted order.
            q_vec = space_vecs.get(q.query_id)
            if q_vec is not None and all(cid in space_vecs for cid in test_sample_ids):
                scored_b0 = [
                    (cid, float(np.dot(q_vec, space_vecs[cid])))
                    for cid in test_sample_ids
                ]
                scored_b0.sort(key=lambda item: (-item[1], item[0]))
            else:
                scored_b0 = [
                    (cid, 1.0 / float(idx))
                    for idx, cid in enumerate(test_sample_ids, start=1)
                ]

            b0_rankings[q.query_id] = [
                RankedRow(candidate_id=cid, rank=idx, score=score, space_id=base_space_id)
                for idx, (cid, score) in enumerate(scored_b0, start=1)
            ]

            # B1: bounded query expansion + FTS5 sidecar + pure RRF over dense + lexical arms.
            expansion = expand_query_variants(q.text, max_variants=4)
            ranked_arms: dict[str, list[str]] = {
                "dense_b0": [cid for cid, _ in scored_b0],
            }
            for v_idx, variant in enumerate(expansion.variants):
                lex_hits = sidecar.search(variant, top_k=max(10, len(test_sample_ids)))
                if lex_hits:
                    ranked_arms[f"lex_{v_idx}"] = [hit.candidate_id for hit in lex_hits]
            fused = rrf_fuse(ranked_arms, k=60, top_k=max(10, len(test_sample_ids)))
            fused_ids = {c.candidate_id for c in fused}
            b1_rows = [
                RankedRow(
                    candidate_id=c.candidate_id,
                    rank=c.rank,
                    score=c.rrf_score,
                    space_id=base_space_id,
                )
                for c in fused
            ]
            next_rank = len(b1_rows) + 1
            for cid, _ in scored_b0:
                if cid not in fused_ids:
                    b1_rows.append(
                        RankedRow(
                            candidate_id=cid,
                            rank=next_rank,
                            score=0.0,
                            space_id=base_space_id,
                        )
                    )
                    next_rank += 1
            b1_rankings[q.query_id] = b1_rows

            # R0: frozen-vector reranker over B0 candidates (no base vector mutation).
            if q_vec is not None and all(cid in space_vecs for cid in test_sample_ids):
                feats = np.asarray(
                    [
                        [
                            float(np.dot(q_vec, space_vecs[cid])),
                            float(np.mean(np.abs(q_vec - space_vecs[cid]))),
                        ]
                        for cid, _ in scored_b0
                    ],
                    dtype=np.float64,
                )
                r0_scores = reranker.score_candidates(feats)
                scored_r0 = [
                    (scored_b0[i][0], float(r0_scores[i]))
                    for i in range(len(scored_b0))
                ]
                scored_r0.sort(key=lambda item: (-item[1], item[0]))
            else:
                concept = concepts_by_id.get(q.concept_id) if q.concept_id else None
                concept_boost = 0.05 if concept is not None else 0.0
                scored_r0 = [
                    (cid, score + concept_boost)
                    for cid, score in scored_b0
                ]
                scored_r0.sort(key=lambda item: (-item[1], item[0]))
            r0_rankings[q.query_id] = [
                RankedRow(candidate_id=cid, rank=idx, score=score, space_id=base_space_id)
                for idx, (cid, score) in enumerate(scored_r0, start=1)
            ]

        return b0_rankings, b1_rankings, r0_rankings
    finally:
        sidecar.close()


def _cmd_validate_dataset(args: argparse.Namespace) -> int:
    bundle = load_dataset_bundle_json(Path(args.bundle))
    report = validate_dataset_bundle(
        bundle,
        require_training_rights=bool(args.require_training_rights),
    )
    payload = asdict(report)
    if args.output:
        _write_json(Path(args.output), payload)
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
    return 0 if report.valid else 1


def _cmd_evaluate_arms(args: argparse.Namespace) -> int:
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    vectors_by_space = None
    lexical_docs = None
    if args.bundle:
        bundle = load_dataset_bundle_json(Path(args.bundle))
        base_space = build_eg2_space(
            frozen_revision="offline-bundle-base-v1",
            weights_sha256="0" * 64,
            processor_digest="1" * 64,
            image_preprocessing_digest="2" * 64,
            text_preprocessing_contract="prompt=Retrieval-query",
            arm_id="B0",
            space_role="baseline_frozen",
        )
        base_space_id = base_space.space_id
    else:
        from eg2_research.synthetic_fixtures import build_m2_synthetic_fixture_suite

        suite = build_m2_synthetic_fixture_suite()
        bundle = suite.bundle
        vectors_by_space = suite.vectors_by_space
        lexical_docs = suite.lexical_docs
        base_space_id = suite.base_space.space_id

    b0_rankings, b1_rankings, r0_rankings = _build_rankings_for_bundle(
        bundle,
        vectors_by_space=vectors_by_space,
        lexical_docs=lexical_docs,
        base_space_id=base_space_id,
    )
    b0_report = evaluate_arm_rankings(
        bundle,
        arm_id="B0",
        space_id=base_space_id,
        query_space_id=base_space_id,
        rankings_by_query=b0_rankings,
        split="test",
    )
    b1_report = evaluate_arm_rankings(
        bundle,
        arm_id="B1",
        space_id=base_space_id,
        query_space_id=base_space_id,
        rankings_by_query=b1_rankings,
        split="test",
    )
    r0_report = evaluate_arm_rankings(
        bundle,
        arm_id="R0",
        space_id=base_space_id,
        query_space_id=base_space_id,
        rankings_by_query=r0_rankings,
        split="test",
    )
    b0_vs_b1 = compare_arms(b0_report, b1_report)
    b0_vs_r0 = compare_arms(b0_report, r0_report)

    summary = {
        "synthetic_only": bundle.synthetic_only,
        "dataset_digest": b0_report.dataset_digest,
        "split": "test",
        "arms": {
            "B0": b0_report.to_dict(),
            "B1": b1_report.to_dict(),
            "R0": r0_report.to_dict(),
        },
        "comparisons": {
            "B0_vs_B1": b0_vs_b1.to_dict(),
            "B0_vs_R0": b0_vs_r0.to_dict(),
        },
    }
    summary_path = out_dir / "arm_evaluation_report.json"
    _write_json(summary_path, summary)
    print(json.dumps({"output": str(summary_path), "dataset_digest": b0_report.dataset_digest}, indent=2))
    return 0


def _cmd_ft0_dry_run(args: argparse.Namespace) -> int:
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.bundle:
        bundle = load_dataset_bundle_json(Path(args.bundle))
    else:
        from eg2_research.synthetic_fixtures import build_m2_synthetic_fixture_suite

        full_bundle = build_m2_synthetic_fixture_suite().bundle
        samples_by_id = {s.sample_id: s for s in full_bundle.samples}
        image_triplets = tuple(
            t for t in full_bundle.triplets
            if samples_by_id[t.positive_sample_id].modality == "image"
            and samples_by_id[t.negative_sample_id].modality == "image"
        )
        from dataclasses import replace as _dc_replace
        bundle = _dc_replace(full_bundle, triplets=image_triplets)

    config = FT0Config(
        isolated_output_dir=str(out_dir / "isolated_ft0_checkpoint"),
    )
    auth = FT0AuthorizationPacket(
        r3_1_docs_reconciled=True,
        r3_1_decision_package_sha256=R3_1_TEXT_EXPORT_SHA256["decision_package"],
        r3_1_ft0_checklist_sha256=R3_1_TEXT_EXPORT_SHA256["ft0_checklist"],
        r3_1_text_export_provenance_note=(
            "Substantive text-export reconciliation only; original-byte identity not claimed."
        ),
        stop_conditions=(
            "missing_rights_or_authorization",
            "unspecified_numeric_cap",
            "identity_or_digest_mismatch",
            "unexpected_network_or_egress",
            "data_or_split_leakage",
            "nonfinite_loss_or_gradient",
            "absent_intended_gradient_or_update",
            "frozen_control_mutation",
            "oom_or_cap_breach",
            "baseline_mutation_or_reload_failure",
        ),
    )
    receipt = run_ft0_dry_run(bundle, config, auth, out_dir)
    print(json.dumps(receipt.to_dict(), indent=2, sort_keys=True, ensure_ascii=False))
    return 0


def _cmd_verify_m2_fixtures(args: argparse.Namespace) -> int:
    from eg2_research.synthetic_fixtures import verify_m2_synthetic_suite

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    receipt = verify_m2_synthetic_suite(seed=int(args.seed))
    payload = json.loads(json.dumps(asdict(receipt), default=_json_default))
    receipt_path = out_dir / "m2_verification_receipt.json"
    _write_json(receipt_path, payload)
    print(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False))
    return 0 if receipt.valid and receipt.deterministic_digest_match else 1


def _cmd_ft0_local_harness_smoke(args: argparse.Namespace) -> int:
    from eg2_research.ft0_local_runner import run_synthetic_harness_smoke

    receipt = run_synthetic_harness_smoke(Path(args.output_dir), seed=int(args.seed))
    print(json.dumps(receipt, indent=2, sort_keys=True, ensure_ascii=False))
    return 0 if receipt["status"] == "SYNTHETIC_HARNESS_PASS" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python3 -m eg2_research.cli",
        description="Offline research CLI for EmbeddingGemma 2 multimodal evaluation and FT0 dry-runs.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate-dataset", help="Validate a DatasetBundle JSON file.")
    p_val.add_argument("--bundle", required=True, help="Path to DatasetBundle JSON.")
    p_val.add_argument(
        "--require-training-rights",
        action="store_true",
        help="Enforce training rights & train-only triplets.",
    )
    p_val.add_argument("--output", default=None, help="Optional output JSON path.")
    p_val.set_defaults(func=_cmd_validate_dataset)

    p_eval = sub.add_parser("evaluate-arms", help="Evaluate B0/B1/R0 arms offline.")
    p_eval.add_argument("--bundle", default=None, help="Optional DatasetBundle JSON path.")
    p_eval.add_argument("--output-dir", required=True, help="Directory for evaluation JSON.")
    p_eval.set_defaults(func=_cmd_evaluate_arms)

    p_ft0 = sub.add_parser("ft0-dry-run", help="Run offline FT0 dry-run and emit authorization packet.")
    p_ft0.add_argument("--bundle", default=None, help="Optional DatasetBundle JSON path.")
    p_ft0.add_argument("--output-dir", required=True, help="Directory for dry-run receipt & request.")
    p_ft0.set_defaults(func=_cmd_ft0_dry_run)

    p_m2 = sub.add_parser("verify-m2-fixtures", help="Verify deterministic M2 synthetic fixture suite.")
    p_m2.add_argument("--output-dir", required=True, help="Directory for verification receipt.")
    p_m2.add_argument("--seed", type=int, default=20261204, help="Deterministic fixture seed.")
    p_m2.set_defaults(func=_cmd_verify_m2_fixtures)

    p_smoke = sub.add_parser(
        "ft0-local-harness-smoke",
        help="Run offline synthetic FT0 local harness smoke (zero real weights).",
    )
    p_smoke.add_argument("--output-dir", required=True, help="Directory for synthetic smoke receipt.")
    p_smoke.add_argument("--seed", type=int, default=20261204, help="Deterministic fixture seed.")
    p_smoke.set_defaults(func=_cmd_ft0_local_harness_smoke)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
