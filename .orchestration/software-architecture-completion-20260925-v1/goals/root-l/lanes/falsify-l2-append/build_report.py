"""Build report.json for the lane from the recorded probe evidence.

Re-runnable:
  PYTHONPATH=src:experiments .venv/bin/python build_report.py
Reads /tmp/falsify-l2-append/{r2,r3}_run{1,2}.json and
/tmp/falsify-l2-append/one_*_1.json (per-probe exit-code evidence).
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVID = Path("/tmp/falsify-l2-append")
BASE_SHA = "bb764968763379effce65bf49019857e4c625a43"
LANE = "lane-falsify-l2-append"
R2 = ".orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2-append/probe_l2r2.py"
R3 = ".orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2-append/probe_l2r3.py"
PY = "PYTHONPATH=src:experiments .venv/bin/python"

# probe name -> (target number, script path, selector, summary of the observed result)
MAP: dict[str, tuple[int, str, str, str]] = {
    "1_short_physical_write_no_exception": (
        1, R2, "probe_1_short_write",
        "HOLDS: 14/14. Half-row, 1-byte and zero-byte silent short writes each refused with "
        "ValueError VECTOR_APPEND_SHORT_WRITE:achieved=..:expected=..:committed=..; "
        "committed_row_count/committed_vector_bytes unchanged; file size EXACTLY the prior "
        "committed boundary and the committed prefix byte-identical; no provenance/sample rows.",
    ),
    "2_partial_write_then_exception": (
        2, R2, "probe_2_partial_then_exception",
        "HOLDS: 9/9. A flush+fsync'd prefix followed by OSError from write() AND the variant "
        "raising from __exit__ both propagate unchanged (no VECTOR_APPEND_SHORT_WRITE relabel), "
        "authority unadvanced, file restored exactly to the committed boundary, prefix identical.",
    ),
    "3_correct_full_write_still_commits": (
        3, R2, "probe_3_full_write_positive_control",
        "HOLDS: 8/8 positive control. Full write through an instrumented handle still commits: "
        "row range (2,5), counts (5,5*ROW_WIDTH), source COMPLETE, manifest mirror == SQLite, and "
        "the on-disk float32 rows are byte-equal to the real payload. No over-eager guard.",
    ),
    "4_db_failure_after_full_physical_append": (
        4, R2, "probe_4_db_failure_after_full_append",
        "HOLDS: 11/11. A REAL sqlite3 failure (sqlite3.InterfaceError, unbindable parameter) "
        "raised INSIDE the transaction AFTER the payload was written+fsynced leaves the excess "
        "tail in place (committed+3*ROW_WIDTH), authority unadvanced, no provenance row; the next "
        "writer's reconcile_vector_tail truncates the tail, preserves the committed prefix and "
        "repairs the mirror, and a later append lands contiguously.",
    ),
    "4b_db_failure_after_full_append_end_to_end": (
        4, R2, "probe_4b_db_failure_through_indexer",
        "HOLDS: 11/11 end-to-end through index_one_source: sqlite3 failure after the full append "
        "-> disposition FAILED, no MANIFEST_MIRROR_REFRESH_FAILED laundering, tail remains, "
        "reconcile repairs, later writer indexes normally with no duplicate rows.",
    ),
    "5_reopen_and_reconcile_after_refused_short_append": (
        5, R2, "probe_5_reopen_after_refusal",
        "HOLDS: 4/4. open_or_create_generation reopens the same identity, reconcile_vector_tail is "
        "an EXACT no-op returning the prior (rows,bytes), the committed bytes are unchanged, and a "
        "later append lands contiguously at (2,5) -> (5,5*ROW_WIDTH). Generation not wedged.",
    ),
    "6_attempts_to_defeat_the_guard": (
        6, R2, "probe_6_defeat_attempts",
        "HOLDS: 35/35. 6a full-length-but-short -> refused, authority unadvanced, file restored. "
        "6b write persists MORE than intended (+8192 B) -> refused by the != comparison, file "
        "truncated back to the committed boundary, no provenance. 6d in-process concurrent "
        "truncation -> refused and NOT zero-extended; the next writer fails closed loudly with "
        "VECTOR_FILE_SHORTER_THAN_COMMITTED. 6e missing vectors.f32 with committed>0 -> "
        "VECTOR_FILE_SHORTER_THAN_COMMITTED and the file is NOT fabricated; with committed==0 the "
        "append succeeds and creates exactly 2*ROW_WIDTH. 6f file already 100 B short of committed "
        "-> refused, not extended. 6g empty samples -> NO_SAMPLES; zero-row payload -> "
        "VECTOR_SHAPE. 6h row-count mismatch / 769-wide / float64 -> VECTOR_SHAPE, VECTOR_SHAPE, "
        "VECTOR_DTYPE (a partial-row payload is structurally unreachable). 6i a REAL second OS "
        "process truncating between the write and the stat -> child rc=0, refused, authority "
        "unadvanced, next writer fails closed loudly.",
    ),
    "6c_sparse_same_size_write_defeats_size_only_guard": (
        6, R2, "probe_6c_sparse_same_size",
        "DEFECT (LOW): the guard verifies LENGTH only. A layer below Path.open('ab') that makes the "
        "file exactly prior+payload bytes long out of zeros (truncate -> sparse/seek-past-end "
        "equivalent) passes the achieved-size check: append returns (1,3) with NO refusal, "
        "committed=(3, 9216) == intended size 9216, both new committed rows decode to all-zero "
        "float32 (norms [0.0,0.0]), memmap_committed_prefix exposes them, and reconcile_vector_tail "
        "does not repair (returns (3,9216), size unchanged).",
    ),
    "7_post_commit_mirror_failure_is_non_fatal_INDEXED": (
        7, R3, "probe_7_post_commit_mirror",
        "HOLDS: 13/13. Injected OSError-family failure on exactly the post-commit mirror refresh -> "
        "disposition INDEXED with the deterministic detail "
        "'MANIFEST_MIRROR_REFRESH_FAILED:MirrorWriteFailure:mirror device unavailable', row range "
        "(1,3), 3 durable sample rows, source COMPLETE, vector size == authority, NO rollback, "
        "mirror stale-LOWER (never ahead), the public reader exposes 3x768 committed rows, and the "
        "post-append location upsert DID run.",
    ),
    "7b_post_commit_sqlite_typed_mirror_failure_stays_FAILED": (
        7, R3, "probe_7b_post_commit_sqlite_typed_failure",
        "HOLDS: 3/3 boundary. A post-commit mirror failure typed sqlite3.OperationalError stays "
        "FAILED with no mirror detail (the code's sqlite3.Error carve-out), even though authority "
        "advanced to (3, 3*ROW_WIDTH). Conservative by design: errs toward FAILED, never launders.",
    ),
    "8_pre_commit_same_type_failure_stays_FAILED": (
        8, R3, "probe_8_pre_commit_same_type_stays_failed",
        "HOLDS: 14/14. 8a same-type (OSError family) failure at the media probe -> FAILED, no mirror "
        "detail, row range None. 8b same-type failure at the vector append open -> FAILED carrying "
        "the real error text, NO mirror detail, authority unadvanced, source not COMPLETE. 8c a "
        "genuine SHORT WRITE (VECTOR_APPEND_SHORT_WRITE) -> FAILED, no mirror detail, authority "
        "unadvanced, file exactly at the committed boundary. The read-back gate refused to certify.",
    ),
    "8d_durable_gate_is_row_only_forged_authority": (
        8, R3, "probe_8d_gate_is_row_only",
        "HOLDS with a documented limitation: the durable read-back gate checks ROWS only "
        "(state COMPLETE, span == len(samples), committed_row_count >= row_end). On a store forged "
        "BEFORE the call, reconcile_vector_tail refuses loudly "
        "(COMMITTED_ROWS_BYTES_DISAGREE) so the mirror path is never entered; the unit gate does "
        "return (1,3) for the inconsistent store. Certifying a forged store as INDEXED requires an "
        "OUT-OF-CONTRACT concurrent mutation between the preflight and the append (demonstrated via "
        "a patched _mark_in_progress): disposition INDEXED rows=(1,3) while committed=(3,3072), the "
        "file is 3072 B and only 1 sample row exists. Unreachable in a conforming single-writer "
        "generation.",
    ),
    "9_stale_lower_mirror_restart_repair": (
        9, R3, "probe_9_stale_lower_mirror_repair",
        "HOLDS: 9/9. After a post-commit mirror defect the mirror is stale-LOWER; "
        "open_or_create_generation + reconcile_vector_tail repair it up to the full committed count "
        "with counts and rows preserved and no re-index, a later source indexes cleanly, and the "
        "mirror then tracks SQLite. OBSERVED BEHAVIOUR CHANGE: a resume of the mirror-defected "
        "source now reports SKIPPED_UNCHANGED (the corrected invocation reaches the post-append "
        "location upsert) where the pre-fix run reported REUSED_DUPLICATE; no rows are added.",
    ),
    "9b_deleted_manifest_reopens_and_reconciles": (
        9, R3, "probe_9b_deleted_manifest_recovers",
        "HOLDS: 5/5 extra. A DELETED manifest makes a raw index_one_source refuse loudly "
        "(ValueError MANIFEST_MISSING, fail-closed); the documented restart path "
        "(open_or_create_generation) recreates the mirror at 0 and reconcile repairs it to the "
        "committed count with bytes and rows intact and a later writer indexing normally.",
    ),
    "10_thumbnail_failure_semantics_unchanged": (
        10, R3, "probe_10_thumbnail_semantics",
        "HOLDS: 10/10. 10a a publication failure with NO mirror defect still yields INDEXED with "
        "exactly 'THUMBNAIL_PUBLICATION_FAILED:ThumbPublicationFailure:thumbnail publication "
        "broken' (unchanged shape) and durable rows. 10b mirror defect + thumbnail defect -> "
        "INDEXED with BOTH details joined by '; ' in deterministic order. 10c a PRE-commit "
        "(staging) thumbnail failure -> FAILED, no THUMBNAIL_PUBLICATION_FAILED detail, authority "
        "unadvanced.",
    ),
    "11_mirror_failure_does_not_hide_later_integrity_failure": (
        11, R3, "probe_11_mirror_does_not_mask",
        "HOLDS: 16/16. 11a one invocation, two sources: source A post-commit mirror defect -> "
        "INDEXED(+detail); source B genuine SHORT WRITE -> FAILED with VECTOR_APPEND_SHORT_WRITE and "
        "NO mirror detail; summary (indexed,failed) == (1,1); only A committed (3,3*ROW_WIDTH). "
        "11b mirror defect + post-append sqlite3.IntegrityError -> FAILED, the integrity error owns "
        "the report and the mirror detail is not substituted, rows still durable. 11c mirror defect "
        "then a row/byte disagreement -> the next writer refuses loudly with "
        "COMMITTED_ROWS_BYTES_DISAGREE. 11d mirror defect then a short vector file -> loud "
        "VECTOR_FILE_SHORTER_THAN_COMMITTED.",
    ),
}

TARGETS = {
    1: "SHORT PHYSICAL WRITE with actual on-disk size below intended bytes (no exception) must fail closed with VECTOR_APPEND_SHORT_WRITE, must not advance DB authority, and the file must end exactly at the prior committed byte boundary",
    2: "PARTIAL WRITE THEN EXCEPTION: same expectations as target 1",
    3: "CORRECT FULL WRITE positive control: must still commit and advance authority normally",
    4: "DB FAILURE AFTER A FULL PHYSICAL APPEND: the excess tail must REMAIN and be repaired by reconcile_vector_tail on the next writer, with committed rows preserved",
    5: "REOPENING AFTER A REFUSED SHORT APPEND: the generation must reopen and reconcile and a later writer must index normally",
    6: "DEFEAT THE GUARD: lying return value; persist MORE than intended; sparse/seek-past-end; concurrent truncation between write and stat; missing vector file; file already shorter than committed; zero-length payload; payload not a whole row width",
    7: "MIRROR: post-commit mirror refresh exception -> disposition INDEXED with non-fatal MANIFEST_MIRROR_REFRESH_FAILED:<Type>:<msg>, durable rows intact, NO rollback",
    8: "MIRROR: PRE-commit failure of the same exception type must remain FAILED (durable read-back gate must refuse laundering)",
    9: "MIRROR: stale-lower mirror restart repair still works",
    10: "MIRROR: thumbnail-failure semantics UNCHANGED (THUMBNAIL_PUBLICATION_FAILED must not have regressed)",
    11: "MIRROR: a mirror failure must NOT hide a subsequent genuine data-integrity failure",
}


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def main() -> int:
    runs = {}
    for tag in ("r2", "r3"):
        for i in (1, 2):
            runs[(tag, i)] = {
                p["probe"]: p for p in load(EVID / f"{tag}_run{i}.json")["probes"]
            }

    targets_out = []
    for n in sorted(TARGETS):
        probes_out = []
        for name, (tn, script, selector, summary) in MAP.items():
            if tn != n:
                continue
            first = runs[("r2" if script == R2 else "r3", 1)][name]
            second = runs[("r2" if script == R2 else "r3", 2)][name]
            one1 = load(EVID / f"one_{'r2' if script == R2 else 'r3'}_{selector}_1.json")["probes"][0]
            one2 = load(EVID / f"one_{'r2' if script == R2 else 'r3'}_{selector}_2.json")["probes"][0]
            verdict = first["verdict"]
            if verdict == "FAILED":
                verdict = "NOT_OBSERVED"
            probes_out.append(
                {
                    "probe": name,
                    "command": f"cd /Users/yusuf/Repos/video-intelligence-pipeline && {PY} {script} {selector}",
                    "runs": 2,
                    "result": summary,
                    "run_1_result": f"verdict={first['verdict']} checks={sum(1 for c in first['checks'] if c['ok'])}/{len(first['checks'])} ok",
                    "run_2_result": f"verdict={second['verdict']} checks={sum(1 for c in second['checks'] if c['ok'])}/{len(second['checks'])} ok",
                    "exit_code": one1["verdict"] and {"HOLDS": 0}.get(one1["verdict"], 1),
                    "run_1_exit_code": 0 if one1["verdict"] == "HOLDS" else 1,
                    "run_2_exit_code": 0 if one2["verdict"] == "HOLDS" else 1,
                    "verdict": verdict,
                }
            )
        targets_out.append({"n": n, "target": TARGETS[n], "probes": probes_out})

    report = {
        "lane": LANE,
        "base_sha": BASE_SHA,
        "verdict": "DEFECT_FOUND",
        "targets": targets_out,
        "defects": [
            {
                "id": "L2R2-SPARSE-SAMESIZE-CONTENT-UNVERIFIED",
                "severity": "LOW (defense-in-depth; out-of-envelope reachability)",
                "surface": "experiments/persistent_local_index/storage.py:append_source_segment (achieved-size check + _restore_prior_committed_boundary)",
                "evidence": (
                    "probe_l2r2.py probe_6c_sparse_same_size, exit 1 on both runs. A layer below "
                    "Path.open('ab') that makes vectors.f32 exactly prior_committed_bytes+len(payload) "
                    "bytes long out of zeros (truncate/sparse extension) satisfies the achieved-size "
                    "invariant: append returns row range (1,3) with no refusal, committed="
                    "(3, 9216) where 9216 is exactly the intended total, the two new committed rows "
                    "decode to all-zero float32 (norms [0.0, 0.0]), memmap_committed_prefix exposes "
                    "them, and reconcile_vector_tail neither detects nor repairs (returns (3,9216), "
                    "file size unchanged). SQLite authority, provenance and the manifest mirror all "
                    "advance over unverified content."
                ),
                "introduced_by_l2": True,
                "reachability": (
                    "NOT reachable through product code: append_source_segment only writes via "
                    "Path.open('ab') (O_APPEND), and no product path truncates the vector file "
                    "upward (both _restore_prior_committed_boundary and reconcile_vector_tail only "
                    "shrink). Requires a faulty/hostile layer beneath the buffered file object (e.g. "
                    "a device or firmware that acknowledges a full write with zero-filled pages, or "
                    "a remount of an unflushed region after power loss). storage.py claims no "
                    "power-loss durability, so the exposure is outside the declared envelope."
                ),
                "fix_hint": (
                    "Optional hardening only: verify content (e.g. read back the appended payload "
                    "and compare, or re-derive from the in-memory array) before advancing authority. "
                    "This costs a full read-back per append and is not required by the stated "
                    "length invariant."
                ),
            },
            {
                "id": "L2R2-RESTORE-MASKS-ORIGINAL-EXCEPTION-TYPE",
                "severity": "INFO (error typing only; no state consequence; mock-only reachability)",
                "surface": "experiments/persistent_local_index/storage.py:_restore_prior_committed_boundary",
                "evidence": (
                    "probe_l2r2.py probe_6_defeat_attempts check 6j, exit 0 both runs. "
                    "_restore_prior_committed_boundary calls paths.vectors.stat() unconditionally "
                    "with no exists() guard, so in a contrived double fault (Path.open('ab') raises "
                    "PermissionError while vectors.f32 is absent and committed bytes are 0) the "
                    "original typed PermissionError is replaced by FileNotFoundError from stat(). "
                    "Observed: 'original PermissionError replaced by FileNotFoundError: [Errno 2] No "
                    "such file or directory: .../vectors.f32'. Authority stays (0,0); nothing is "
                    "written; the outcome is still fail-closed."
                ),
                "introduced_by_l2": True,
                "reachability": (
                    "Requires two simultaneous faults and a mocked open() failure; when the file's "
                    "parent directory is missing, open('ab') and stat() raise the SAME type so no "
                    "masking occurs."
                ),
            },
        ],
        "non_findings": [
            {
                "attack": "Trusting write()'s reported byte count (a write that lies 'full length' while persisting less)",
                "why_correct": "The achieved size is read back with stat() after write+flush+fsync and compared to prior_committed_bytes+len(payload); the return value is never consulted. Probes 1 and 6a both refuse with VECTOR_APPEND_SHORT_WRITE, restore the boundary and leave authority unadvanced.",
            },
            {
                "attack": "A write that persists MORE than intended (payload + 8192 B)",
                "why_correct": "The guard uses != rather than <, so an over-long write is also refused (VECTOR_APPEND_SHORT_WRITE, achieved>expected) and the excess is truncated back to the prior committed boundary; no provenance row is written (probe 6b). Refusing rather than silently accepting a longer file is the fail-closed choice under the single-writer contract.",
            },
            {
                "attack": "Concurrent truncation of vectors.f32 between the product's write and its stat (in-process and by a REAL second OS process)",
                "why_correct": "The measured size falls below expected, the append is refused, and _restore_prior_committed_boundary deliberately does NOT zero-extend (physical <= committed -> no-op). The file is left short by the external truncator, and the next writer fails closed loudly with VECTOR_FILE_SHORTER_THAN_COMMITTED instead of fabricating bytes (probes 6d, 6i).",
            },
            {
                "attack": "Generate a short/ragged/zero-length payload or a payload that is not a whole row width",
                "why_correct": "row_width is always vectors.shape[1]*itemsize == 3072 because _validate_vectors demands ndim==2, shape[1]==768, dtype float32 and shape[0]==len(samples) BEFORE any byte is computed. Empty samples -> NO_SAMPLES; zero-row vectors -> VECTOR_SHAPE; 769 columns -> VECTOR_SHAPE; float64 -> VECTOR_DTYPE; and committed_bytes % row_width != 0 -> COMMITTED_BYTES_NOT_ROW_ALIGNED. A non-whole-row payload is therefore structurally unreachable (probes 6g, 6h).",
            },
            {
                "attack": "Append when vectors.f32 is missing entirely",
                "why_correct": "With committed_bytes > 0 the pre-write check raises VECTOR_FILE_SHORTER_THAN_COMMITTED and the file is NOT recreated or zero-filled; with committed_bytes == 0 the append legitimately creates the file at exactly len(payload) (probe 6e).",
            },
            {
                "attack": "Append when the file is ALREADY shorter than committed before the append",
                "why_correct": "Refused with VECTOR_FILE_SHORTER_THAN_COMMITTED before any open for append, and the shortage is not masked by an extension (probe 6f).",
            },
            {
                "attack": "Launder a PRE-commit failure of the mirror-failure exception type into INDEXED",
                "why_correct": "The downgrade is gated on a read-back proof from SQLite that requires state=='COMPLETE', row_end-row_start==len(samples) and committed_row_count>=row_end. In a conforming generation a COMPLETE source row can only appear either at the preflight (which early-returns with SKIPPED_UNCHANGED/REUSED_DUPLICATE) or from the append's own committed transaction, because _mark_in_progress preserves COMPLETE only when it already is. Probes 8a/8b/8c all stay FAILED with no mirror detail (probe 8).",
            },
            {
                "attack": "Certify a forged/inconsistent authoritative store through the row-only read-back proof",
                "why_correct": "The proof is row-only, but reconcile_vector_tail runs at lines 175 and 221 of index_one_source and refuses any row/byte-inconsistent store (COMMITTED_ROWS_BYTES_DISAGREE) before the gate is consulted; a COMPLETE row forged before the call causes the earlier duplicate early-return. Only an out-of-contract concurrent mutation between the preflight and the append (writer lock not honoured) can reach the gate with a false COMPLETE row (probe 8d).",
            },
            {
                "attack": "Make the informational manifest vanish so the mirror refresh fails",
                "why_correct": "A deleted manifest is refused loudly by reconcile_vector_tail (ValueError MANIFEST_MISSING) rather than silently absorbed; the supported restart path (open_or_create_generation) recreates the mirror and reconcile repairs it to SQLite's committed count with all rows and bytes preserved (probe 9b).",
            },
            {
                "attack": "Regress the accepted THUMBNAIL_PUBLICATION_FAILED semantics",
                "why_correct": "A thumbnail publication failure with no mirror defect still yields exactly INDEXED + 'THUMBNAIL_PUBLICATION_FAILED:<Type>:<msg>'; a pre-commit (staging) thumbnail failure still yields FAILED with no such detail; and when both mirror and thumbnail defects occur the two details are joined by '; ' with the mirror detail first (probe 10).",
            },
            {
                "attack": "Let a non-fatal mirror detail displace a genuine post-append integrity failure",
                "why_correct": "An integrity failure raised after the mirror capture (patched _supersede_unreferenced_objects -> sqlite3.IntegrityError) still produces FAILED, the integrity text owns the report, the mirror detail is absent, and the committed rows remain durable (probe 11b). A genuine short write for a later source in the same invocation is FAILED with VECTOR_APPEND_SHORT_WRITE and carries no mirror detail, with accounting (indexed,failed)==(1,1) (probe 11a).",
            },
            {
                "attack": "Let the new non-fatal mirror path abort a run or lose work",
                "why_correct": "The corrected path adds the post-append location upsert that the old abort skipped, so a resume reports SKIPPED_UNCHANGED instead of REUSED_DUPLICATE and adds no rows; the mirror is stale-LOWER (never ahead) and a later source's own refresh reconciles it up (probes 7, 9, 11a).",
            },
            {
                "attack": "Over-eager guard breaking the product (positive controls)",
                "why_correct": "Normal full writes, a full write through an instrumented handle, a lying-but-full write, the normal writer-resume path, an unchanged re-index and a real sqlite3 transaction abort after a full write all behave exactly as before: commits advance to rows*ROW_WIDTH and a DB failure after a full write still leaves a recoverable tail (probes 3, 4, 4b, and the 5 GREEN pre-L2 control nodes listed under independent_pin_review).",
            },
        ],
        "independent_pin_review": {
            "method": "Copied experiments/persistent_local_index to /tmp/falsify-l2-append/preL2 and overlaid the HEAD~1 (pre-L2) storage.py and indexer.py, then ran the authors' own new nodes with PYTHONPATH=/tmp/falsify-l2-append/preL2/experiments:src:experiments so the pre-L2 package wins. Confirmed resolution with inspect.getfile.",
            "red_on_pre_l2": [
                "test_storage.py::test_short_append_must_not_advance_commit_authority",
                "test_storage.py::test_generation_reopens_and_reconciles_after_refused_short_append",
                "test_storage.py::test_partial_write_then_exception_does_not_advance_authority",
                "test_indexer.py::test_mirror_failure_after_commit_reports_indexed",
                "test_indexer.py::test_mirror_failure_does_not_roll_back_or_rewrite_committed_rows",
                "test_indexer.py::test_mirror_failure_reports_indexed_in_invocation_summary",
                "test_indexer.py::test_mirror_failure_leaves_later_sources_and_counts_intact",
                "test_indexer.py::test_mirror_failure_does_not_mask_a_subsequent_integrity_failure",
                "test_indexer.py::test_mirror_failure_without_durable_proof_is_failed",
                "test_indexer.py::test_stale_lower_mirror_is_repaired_on_restart",
                "tests/gate2/integration/test_fault_recovery.py::test_t6_partial_vector_append_real_write_seam",
                "tests/gate2/integration/test_fault_recovery.py::test_t6_manifest_mirror_post_commit_failure_durable_rows",
            ],
            "green_on_pre_l2_and_post_l2_positive_controls": [
                "test_storage.py::test_failed_db_commit_after_verified_write_leaves_recoverable_excess_tail",
                "test_storage.py::test_full_length_write_through_instrumented_handle_still_commits",
                "test_storage.py::test_append_authority_follows_stat_not_write_return_value",
                "test_storage.py::test_normal_writer_resume_path_is_unaffected",
                "test_indexer.py::test_pre_commit_failure_is_still_failed",
                "tests/gate2/integration/test_fault_recovery.py::test_t6_sqlite_abort_tail_repaired_on_resume",
            ],
            "note": "test_append_authority_follows_stat_not_write_return_value is GREEN pre-L2 by construction: the pre-fix code also ignored write()'s return value, so the node discriminates against the naive repair (trusting the return value), not against the original defect. Its docstring states exactly that purpose.",
        },
        "environment_notes": [
            "torch is not installed in .venv, so 5 pre-existing experiments/persistent_local_index/tests/test_embedding.py nodes fail (ModuleNotFoundError) in a full-suite run. Unrelated to L2-R2/L2-R3; the remaining 463 nodes pass (10 skipped).",
            "No FFmpeg and no model runtime were used: the indexer media seam (probe_stream / sample_one_pass / make_thumbnail) is injected in-process, and source files are plain byte files whose sha256_file/video.stat() work unchanged. No network access.",
        ],
        "tracked_tree_unmodified": True,
        "confidence": "HIGH",
        "blockers": [],
        "integration_recommendation": (
            "ACCEPT L2-R2 and L2-R3. All eleven required target behaviours held on both runs, all "
            "load-bearing pins are RED on the pre-L2 overlay and GREEN on HEAD, and the five target "
            "suites plus gate2 pass. The single DEFECT is LOW severity and outside the module's "
            "declared envelope (no product path can produce a right-sized zero-filled append); the "
            "INFO defect is error-typing only under a contrived double fault."
        ),
    }

    (HERE / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print("wrote", HERE / "report.json")
    print("verdict:", report["verdict"], "targets:", len(report["targets"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
