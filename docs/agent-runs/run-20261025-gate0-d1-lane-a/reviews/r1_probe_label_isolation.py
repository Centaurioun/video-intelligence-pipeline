"""R1 probe: authorized-label seams keep gold out of the ranker and delegate the
frozen cardinality/reviewer rules to gate0.labels without reimplementing them.

Independent of the implementer's tests (R1 own fixtures + assertions).
"""
from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from r1_probe_common import Spy, expect, paths_touching  # noqa: E402

CAND = pathlib.Path("/tmp/g0d1-r1-scratch/cand")
FAMILIES = ("APPEARANCE", "VISIBLE_ACTION", "INTERACTION", "SCENE_COMPOSITION_CAMERA_MOVEMENT")
RESULTS: dict[str, Any] = {}


def declaration_doc() -> dict:
    return {
        "schema_version": "gate0.authorized-corpus.v1",
        "corpus_kind": "authorized_local_corpus_not_experiment_evidence",
        "revisions": [
            {"revision_id": "rev_eval_a", "occurrence_id": "occ_a", "content_id": "content_a",
             "locator": "media/a.mp4", "relation_ids": [], "split": "EVALUATION",
             "window_count": 2, "selected_stream_index": 0,
             "declared_byte_count": None, "declared_content_sha256": None},
            {"revision_id": "rev_eval_b", "occurrence_id": "occ_b", "content_id": "content_b",
             "locator": "media/b.mp4", "relation_ids": [], "split": "EVALUATION",
             "window_count": 2, "selected_stream_index": 0,
             "declared_byte_count": None, "declared_content_sha256": None},
            {"revision_id": "rev_dev_c", "occurrence_id": "occ_c", "content_id": "content_c",
             "locator": "media/c.mp4", "relation_ids": [], "split": "DEVELOPMENT",
             "window_count": 1, "selected_stream_index": 0,
             "declared_byte_count": None, "declared_content_sha256": None},
        ],
        "relations": [],
        "evaluation_revision_ids": ["rev_eval_a", "rev_eval_b"],
        "development_revision_id": "rev_dev_c",
        "provenance": {"declaration_authority": "gate0-owner"},
        "policy": {"local_only": True},
    }


def queries_doc(*, suffix: str = "", drop: int = 0, positives: int = 24) -> dict:
    rows: list[dict] = []
    made_pos = 0
    for family in FAMILIES:
        for index in range(6):
            rows.append({"query_id": f"q_eval_{family.lower()}_{index}",
                         "text": f"editor {family} {index}{suffix}", "family": family,
                         "presence": "POSITIVE" if made_pos < positives else "ABSENT",
                         "split": "EVALUATION"})
            made_pos += 1
    for index in range(8):
        rows.append({"query_id": f"q_eval_absent_{index}", "text": f"absent {index}{suffix}",
                     "family": FAMILIES[index % 4], "presence": "ABSENT", "split": "EVALUATION"})
    for index in range(8):
        rows.append({"query_id": f"q_dev_{index}", "text": f"dev {index}{suffix}",
                     "family": FAMILIES[index % 4], "presence": "POSITIVE", "split": "DEVELOPMENT"})
    assert len(rows) == 40
    return {"schema_version": "gate0.editor-queries.v1", "query_version": "editor-v1", "queries": rows[:40 - drop]}


def gold_event(query_id: str, reviewer: str, revision_id: str = "rev_eval_a", grade: int = 2) -> dict:
    return {"query_id": query_id, "revision_id": revision_id, "reviewer_id": reviewer,
            "grade": grade, "rationale": f"human {reviewer}", "stream_index": 0,
            "start": (0, 1), "end": (2, 1),
            "uncertainty": {"start": {"numerator": 0, "denominator": 1},
                            "end": {"numerator": 2, "denominator": 1}}}


def gold_doc() -> dict:
    events = []
    for query_id in ("q_eval_appearance_0", "q_eval_interaction_1"):
        for reviewer in ("reviewer_a", "reviewer_b"):
            events.append(gold_event(query_id, reviewer))
    return {"schema_version": "gate0.human-gold.v1", "label_version": "human-v1", "events": events}


def main() -> None:
    import gate0.execution as execution
    import gate0.media_experiment as media

    base = pathlib.Path(tempfile.mkdtemp(prefix="r1-label-", dir="/tmp"))
    try:
        decl_path = base / "authorized-corpus.json"
        decl_path.write_text(json.dumps(declaration_doc()))
        decl = media.load_authorized_local_declaration(decl_path)

        def prepare(queries: dict, gold: dict):
            qp = base / "editor-queries.json"
            gp = base / "human-gold.json"
            qp.write_text(json.dumps(queries))
            gp.write_text(json.dumps(gold))
            with Spy():
                projection = execution.prepare_authorized_label_inputs(
                    declaration=decl, editor_queries_path=qp, human_gold_path=gp)
            expect(not paths_touching("media/a.mp4") and not paths_touching("media/b.mp4"),
                   "declared source touched during label prep")
            return projection

        projection = prepare(queries_doc(), gold_doc())
        payloads = [row["payload"] for row in projection["queries"]]
        counts = {
            "total": len(payloads),
            "eval": sum(r["split"] == "EVALUATION" for r in payloads),
            "dev": sum(r["split"] == "DEVELOPMENT" for r in payloads),
            "eval_positive": sum(r["split"] == "EVALUATION" and r["presence"] == "POSITIVE" for r in payloads),
            "eval_absent": sum(r["split"] == "EVALUATION" and r["presence"] == "ABSENT" for r in payloads),
            "gold_events": len(projection["gold_events"]),
            "families": {f: sum(r["split"] == "EVALUATION" and r["presence"] == "POSITIVE" and r["family"] == f for r in payloads) for f in FAMILIES},
        }
        RESULTS["prepared_counts"] = counts
        expect(counts == {"total": 40, "eval": 32, "dev": 8, "eval_positive": 24, "eval_absent": 8,
                          "gold_events": 4, "families": {f: 6 for f in FAMILIES}},
               f"unexpected prepared counts: {counts}")

        # The ranker projection is query text only: the gold firewall.
        ranker = projection["ranker_inputs"]
        expect(set(ranker) == {"queries"}, f"ranker projection keys {set(ranker)}")
        expect(all(set(row) == {"query_id", "text", "query_version", "query_version_digest"}
                   for row in ranker["queries"]), "ranker rows carry extra fields")
        serialized = json.dumps(ranker)
        for forbidden in ("grade", "reviewer", "rationale", "gold", "adjudicat"):
            expect(forbidden not in serialized, f"ranker projection leaks {forbidden}")
        expect(projection["gold_excluded_from_ranker"] is True, "gold_excluded_from_ranker not asserted")
        RESULTS["ranker_firewall"] = {"keys": sorted(ranker), "rows": len(ranker["queries"]),
                                      "gold_excluded_from_ranker": projection["gold_excluded_from_ranker"]}

        # Frozen-builder delegation: cardinality failures surface as labels ValueErrors.
        def raises(queries: dict, gold: dict, tag: str, error_type=ValueError) -> str:
            try:
                prepare(queries, gold)
            except error_type as exc:  # type: ignore[misc]
                return f"{type(exc).__name__}: {exc}"
            raise AssertionError(f"{tag}: no refusal")

        cases = {
            "39_queries": raises(queries_doc(drop=1), gold_doc(), "39 queries"),
            "23_positive": raises(queries_doc(positives=23), gold_doc(), "23 positives"),
            "one_reviewer": raises(queries_doc(), {**gold_doc(), "events": [gold_event("q_eval_appearance_0", "reviewer_a")]}, "one reviewer"),
            "grade_3": raises(queries_doc(), {**gold_doc(), "events": [gold_event("q_eval_appearance_0", "r_a", grade=3), gold_event("q_eval_appearance_0", "r_b", grade=3)]}, "grade 3"),
        }
        RESULTS["frozen_builder_refusals"] = cases

        # Per-family 6/6 rule: is it enforced at preparation time? (evaluation.py:233 enforces it later)
        skewed = queries_doc()
        positive_rows = [r for r in skewed["queries"] if r["presence"] == "POSITIVE" and r["split"] == "EVALUATION"]
        positive_rows[0]["family"] = "APPEARANCE"
        moved = next(r for r in skewed["queries"] if r["query_id"] == "q_eval_visible_action_0")
        moved["family"] = "APPEARANCE"
        try:
            prepare(skewed, gold_doc())
            RESULTS["per_family_6_rule"] = "NOT_ENFORCED_AT_PREP (delegated to evaluation.py:233)"
        except ValueError as exc:
            RESULTS["per_family_6_rule"] = f"enforced: {exc}"

        # Gold on DEVELOPMENT or unknown revisions is refused by the seam itself.
        dev_gold = {**gold_doc(), "events": [gold_event("q_eval_appearance_0", "r_a", revision_id="rev_dev_c"),
                                             gold_event("q_eval_appearance_0", "r_b", revision_id="rev_dev_c")]}
        unknown_gold = {**gold_doc(), "events": [gold_event("q_eval_appearance_0", "r_a", revision_id="rev_nope"),
                                                 gold_event("q_eval_appearance_0", "r_b", revision_id="rev_nope")]}
        seam = {}
        for tag, gold in (("development_revision", dev_gold), ("unknown_revision", unknown_gold)):
            try:
                prepare(queries_doc(), gold)
                seam[tag] = "ACCEPTED"
            except media.AuthorizedLocalError as exc:
                seam[tag] = f"{exc.reason}"
        RESULTS["gold_revision_guard"] = seam
        expect(seam["development_revision"] == "AUTHORIZED_GOLD_REVISION_NOT_EVALUATION", "dev gold not refused")
        expect(seam["unknown_revision"] == "AUTHORIZED_GOLD_REVISION_UNKNOWN", "unknown gold not refused")

        # Edited query text changes the per-row version digest.
        edited = prepare(queries_doc(suffix=" (edited)"), gold_doc())
        before = {r["payload"]["query_id"]: r["payload"]["query_version_digest"] for r in projection["queries"]}
        after = {r["payload"]["query_id"]: r["payload"]["query_version_digest"] for r in edited["queries"]}
        expect(before != after, "edited query text did not change version digest")
        expect(len(set(after.values())) == 40, "query version digests not unique")
        RESULTS["edited_text_digest_rotation"] = "PASS"
    finally:
        RESULTS["tmp_root"] = str(base)
        print(json.dumps(RESULTS, indent=2, sort_keys=True))
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    main()
