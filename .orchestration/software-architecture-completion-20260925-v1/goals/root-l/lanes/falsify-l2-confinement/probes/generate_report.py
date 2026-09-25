#!/usr/bin/env python3
"""Assemble report.json for lane-falsify-l2-confinement from raw probe output."""
from __future__ import annotations

import json
from pathlib import Path

TMP = Path("/tmp/falsify-l2-confinement")
LANE = Path(
    "/Users/yusuf/Repos/video-intelligence-pipeline/.orchestration/"
    "software-architecture-completion-20260925-v1/goals/root-l/lanes/"
    "falsify-l2-confinement"
)

run1 = json.loads((TMP / "run1.json").read_text())
ix = json.loads((TMP / "ix1.json").read_text())

BASE_SHA = "bb764968763379effce65bf49019857e4c625a43"
PRE_SHA = "076d3ee3"

MCP = "PYTHONPATH=src:experiments .venv/bin/python /tmp/falsify-l2-confinement/probe_confinement.py"
IXC = "PYTHONPATH=src:experiments .venv/bin/python /tmp/falsify-l2-confinement/probe_index_inputs_escape.py"

ms = {r["form"]: r for r in run1["layers"]["model_space_pure_validator"]}
st = {r["form"]: r for r in run1["layers"]["storage_join_site_duck_typed"]}
ixr = {r["case"]: r for r in ix["results"]}

# index_inputs cases map onto a subset of the corpus forms
IX_FORM_CASE = {
    "traversal_parent": "inside_index_root",
    "traversal_bare_dotdot": "plain_traversal_dotdot",
    "traversal_deep_many": "deep_outside_index_root",
    "absolute_posix_here": "absolute_tmp_escape",
    "absolute_posix": "absolute_posix",
    "honest_derived_64hex": "POSITIVE_CONTROL_honest_64hex",
}

rejected_forms = []
for form in sorted(ms):
    m, s = ms[form], st[form]
    ixcase = IX_FORM_CASE.get(form)
    ixres = ixr.get(ixcase) if ixcase else None
    oo = bool(s["out_of_root_artifact_created"]) or bool(
        ixres and ixres["ESCAPE_OUTSIDE_INDEX_ROOT"]
    )
    layers = {
        "model_space": m["outcome"],
        "storage_join_site": s["outcome"],
    }
    if ixres is not None:
        layers["index_inputs_prelock_join_site"] = ixres["outcome"]
    rejected_forms.append({
        "form": form,
        "repr": m["repr"],
        "layer": "model_space|storage_join_site|index_inputs_prelock_join_site",
        "per_layer_outcome": layers,
        "model_space_error": m["error"],
        "storage_error": s["error"],
        "index_inputs_escape_outside_index_root": bool(
            ixres and ixres["ESCAPE_OUTSIDE_INDEX_ROOT"]
        ),
        "out_of_root_artifact_created": oo,
        "command": f"{MCP} ; {IXC}",
        "runs": 2,
        "deterministic_across_2_runs": m["deterministic_across_2_runs"],
    })

report = {
    "lane": "lane-falsify-l2-confinement",
    "base_sha": BASE_SHA,
    "pre_continuation_sha": PRE_SHA,
    "verdict": "DEFECT_FOUND",
    "verdict_scope": (
        "L2-R1 (stale-xfail removal) and the regression integrity of the tree HOLD. "
        "L2-R6 generation_id confinement HOLDS at model_space (GenerationSpec.__post_init__) "
        "and at the storage.open_or_create_generation join site. L2-R6 does NOT hold at the "
        "EARLIER indexer.index_inputs pre-WriterLock join site (indexer.py:463): for a foreign/"
        "duck-typed spec the process creates directories and a writer.lock file OUTSIDE "
        "index_root -- including at a caller-chosen ABSOLUTE path -- before the storage guard "
        "is ever reached. storage.py:210's claim that 'this join is the only place a spec "
        "reaches the filesystem' is false."
    ),
    "defects": [
        {
            "id": "FL2-D1",
            "severity": "HIGH",
            "title": "L2-R6 confinement bypassed at the indexer.index_inputs pre-lock join site",
            "target": "L2-R6",
            "prod_location": "experiments/persistent_local_index/indexer.py:463-465",
            "claim_falsified": (
                "storage.py:209-214: 'this join is the only place a spec reaches the "
                "filesystem, so the confinement is re-asserted here -- independently and "
                "before any mkdir -- against a duck-typed spec that never ran that validation.'"
            ),
            "mechanism": (
                "index_inputs computes lock_path = generation_paths(index_root / 'generations' "
                "/ spec.generation_id).lock BEFORE calling open_or_create_generation. "
                "WriterLock.__enter__ (storage.py:488-489) then runs "
                "self._path.parent.mkdir(parents=True, exist_ok=True) and os.open(O_CREAT). "
                "No confinement check runs on this join, so an escaping generation_id creates "
                "real directories/files outside index_root; the storage guard raises only "
                "afterwards and never cleans up."
            ),
            "observed_artifacts": [
                "gid='/tmp/falsify-l2-confinement/ESCAPED-BY-INDEX-INPUTS' -> created /tmp/falsify-l2-confinement/ESCAPED-BY-INDEX-INPUTS/writer.lock (ABSOLUTE path, outside index_root)",
                "gid='../../escape' -> created <sandbox>/escape/writer.lock (sibling of index_root)",
                "gid='../../../../../../tmp/.../ESCAPED-BY-INDEX-INPUTS' -> created /tmp/falsify-l2-confinement/ESCAPED-BY-INDEX-INPUTS/writer.lock",
                "gid='a/../../escape' -> created index/generations/a (orphan) AND index/escape/writer.lock",
                "gid='..' -> created index/writer.lock",
                "gid='../escape' -> created index/escape/writer.lock",
            ],
            "reachability": (
                "Requires a spec object that did not run GenerationSpec.__post_init__ "
                "(SimpleNamespace / object.__new__ / subclass with no-op __post_init__). "
                "Reaching index_inputs with such an object needs a caller that already bypasses "
                "the dataclass; the L2-R6 repair explicitly scopes itself to exactly that "
                "threat model (its own test uses SimpleNamespace) so the bypass is in scope."
            ),
            "coverage_gap": (
                "NO test combines index_inputs with an escaping generation_id (grep over "
                "experiments/persistent_local_index/tests and tests/ returns none); all four "
                "regression suites are green at HEAD, so the escape is undetected."
            ),
            "why_it_is_not_only_in_root": (
                "An absolute generation_id makes pathlib REPLACE the whole join, so "
                "index_root is not an ancestor of the created artifact at all."
            ),
            "minimal_reproducer": "/tmp/falsify-l2-confinement/repro_minimal.py",
            "command": "PYTHONPATH=src:experiments .venv/bin/python /tmp/falsify-l2-confinement/repro_minimal.py",
            "exact_output_run1": (
                "refused with: ValueError: GENERATION_ROOT_ESCAPES_GENERATIONS_DIR:"
                "/tmp/falsify-l2-confinement/PWNED\nindex_root exists: False\n"
                "ABSOLUTE-ESCAPE CREATED: /tmp/falsify-l2-confinement/PWNED/writer.lock"
            ),
            "exact_output_run2": "IDENTICAL to run1 (reproduced twice, exit 0 both times)",
            "fix_location_proof": (
                "Mutation mutC (/tmp/falsify-l2-confinement/mutC) inserts an independent "
                "confinement check immediately before the indexer.py:463 join; the same "
                "absolute-id attempt then refuses with created_inside_sandbox=[] and "
                "MUTC_ESCAPE_exists=False. Root cause confirmed as the missing pre-lock guard."
            ),
            "not_reproducible_via_validated_spec": True,
        },
        {
            "id": "FL2-D2",
            "severity": "MEDIUM",
            "portability": True,
            "title": (
                "storage join-site guard has no backslash / UNC / drive-letter check, so it is "
                "not portable to Windows-like inputs as the model_space contract intends"
            ),
            "target": "L2-R6",
            "prod_location": "experiments/persistent_local_index/storage.py:264-277",
            "mechanism": (
                "_assert_confined_generation_root uses PurePath (platform-flavoured) plus "
                "resolve(), and checks only 'name not in (dot, dotdot)' and parent equality. It "
                "never rejects '\\\\' or a Windows drive prefix. On the POSIX host these are "
                "literal single directory names (so no escape is observed here), but on Windows "
                "they ARE separators/drives, so the join-site guard would not confine. The "
                "model_space docstring (model_space.py:97-105) claims confinement is 'portable "
                "across POSIX and Windows-like inputs' for the contract, and validate_generation_id "
                "does reject all of these -- but the defense-in-depth layer does not."
            ),
            "accepted_at_join_site_but_rejected_by_model_space": [
                "a\\b", "\\\\server\\share", "\\\\?\\C:\\escape", "C:\\escape", "C:x", "a\\", "\\"
            ],
            "observed": (
                "Each created exactly ONE literal child of index_root/generations (e.g. "
                "index/generations/a\\b/, index/generations/C:x/) -- confined on POSIX, NOT "
                "confined under Windows path semantics."
            ),
            "command": MCP,
            "runs": 2,
        },
        {
            "id": "FL2-D3",
            "severity": "LOW",
            "title": (
                "Remaining strict-XFAIL pin test_refused_different_space_run_leaves_no_generation_"
                "directory records a STALE root cause and a WRONG artifact set"
            ),
            "target": "L2-R1/evidence integrity",
            "prod_location": "tests/vip_fvs/adversarial/test_k_resume_determinism.py:828-836",
            "pin_status": "GENUINE_XFAIL (behaviour still broken) -- NOT an xpass, NOT weakened",
            "reason_text_at_head": (
                "'open_or_create_generation creates the generation directory tree "
                "(storage.py:166-167) before _reject_sibling_generation_with_other_space raises "
                "(storage.py:180), so a refused different-space run leaves an orphan "
                "generations/<other_id>/{thumbs,staging} tree under the index root.'"
            ),
            "measured_at_head": (
                "After a refused different-space run the orphan directory exists but contains "
                "ONLY ['writer.lock']: has_thumbs_or_staging=false, has_writer_lock_only=true. "
                "storage.py:244-249 now calls _reject_sibling_generation_with_other_space BEFORE "
                "_create_generation_tree, so the cited mechanism cannot be the creator anymore. "
                "The actual creator is WriterLock.__enter__ at indexer.py:463-464 -- i.e. the "
                "same pre-lock join site as FL2-D1."
            ),
            "evidence_command": (
                "PYTHONPATH=src:experiments:tests .venv/bin/python "
                "/tmp/falsify-l2-confinement/probe_orphan_attribution.py"
            ),
            "runs": 2,
            "why_it_matters": (
                "The xfail reason is the only durable record of this open defect. A repair driven "
                "by the stale reason would fix storage.py's mkdir ordering (already correct) and "
                "leave the real orphan-writer.lock source unfixed."
            ),
        },
    ],
    "bypass_attempts": [
        {
            "attempt": "SimpleNamespace duck-typed spec -> open_or_create_generation('../escape')",
            "result": "ValueError GENERATION_ROOT_ESCAPES_GENERATIONS_DIR; created=[]",
            "verdict": "HOLDS",
        },
        {
            "attempt": "object.__new__(GenerationSpec) + object.__setattr__ escape",
            "result": "ValueError GENERATION_ROOT_ESCAPES_GENERATIONS_DIR; created=[]",
            "verdict": "HOLDS",
        },
        {
            "attempt": "GenerationSpec subclass with __post_init__ overridden to a no-op",
            "result": "ValueError GENERATION_ROOT_ESCAPES_GENERATIONS_DIR; created=[]",
            "verdict": "HOLDS",
        },
        {
            "attempt": "str subclass carrying '../escape'",
            "result": "ValueError GENERATION_ROOT_ESCAPES_GENERATIONS_DIR; created=[]",
            "verdict": "HOLDS",
        },
        {
            "attempt": "dataclasses.replace(spec, generation_id='../escape')",
            "result": "ValueError GENERATION_ID_CONTAINS_PATH_SEPARATOR (replace re-runs __post_init__)",
            "verdict": "HOLDS",
        },
        {
            "attempt": "unpickle a tampered GenerationSpec blob",
            "result": "UnpicklingError (truncated); no object reached storage",
            "verdict": "HOLDS (NOT_OBSERVED for a well-formed tampered pickle; the raw-bytes "
                       "splice corrupts the stream, so this vector was not fully exercised)",
        },
        {
            "attempt": "SimpleNamespace duck-typed spec -> indexer.index_inputs('/abs/escape')",
            "result": (
                "ValueError refusal, BUT /abs/escape/writer.lock and /abs/escape/ were CREATED "
                "before the guard; for absolute ids index_root is not even an ancestor"
            ),
            "verdict": "DEFECT",
        },
        {
            "attempt": "SimpleNamespace duck-typed spec -> index_inputs('../../escape')",
            "result": "ValueError refusal, BUT <sandbox>/escape/writer.lock was CREATED outside index_root",
            "verdict": "DEFECT",
        },
        {
            "attempt": "Query side: manifest with escaping generation_id -> generation_spec_from_manifest",
            "result": (
                "generation_spec_from_manifest constructs a real GenerationSpec(...) so "
                "__post_init__ validates; the search.py:501 join is read-only (no mkdir)"
            ),
            "verdict": "HOLDS",
        },
        {
            "attempt": "Mutation M1: delete validate_generation_id call in __post_init__",
            "result": "4 of 12 L2-R6 model-space parametrizations FAIL -> pins are non-tautological",
            "verdict": "HOLDS (detected)",
        },
        {
            "attempt": "Mutation M2: delete _assert_confined_generation_root call in storage",
            "result": "all 7 L2-R6 join-site parametrizations FAIL -> pins are non-tautological",
            "verdict": "HOLDS (detected)",
        },
        {
            "attempt": "Mutation M3: candidate guard added at indexer.py:463",
            "result": "escape eliminated (created_inside_sandbox=[], absolute target never created)",
            "verdict": "confirmatory -- root cause and fix location proven",
        },
    ],
    "stale_xfail_conversion": {
        "mandatory": True,
        "passes": True,
        "body_weakened": False,
        "other_xfails_genuine": True,
        "test": "tests/vip_fvs/adversarial/test_k_resume_determinism.py::test_refused_second_writer_leaves_the_generation_untouched",
        "xfail_markers_pre_continuation": 5,
        "xfail_markers_at_head": 4,
        "xpassed": 0,
        "failed": 0,
        "diff_vs_pre_continuation": (
            "git diff 076d3ee3..HEAD for this file is EXACTLY: removal of the 7-line "
            "@pytest.mark.xfail(strict=True, reason=...) decorator (lines 513-519 pre) and a "
            "9-line docstring addition recording that the pin was stale. AST comparison of the "
            "function body after stripping the leading docstring is IDENTICAL between the two "
            "revisions (11 body statements each; BODY_AST_IDENTICAL_AFTER_DOCSTRING_STRIP). "
            "NO assertion was removed, loosened or replaced. The test now runs as a MANDATORY "
            "node and passes."
        ),
        "other_four_xfail_reasons": [
            {
                "node": "test_crash_after_commit_does_not_orphan_the_previous_digest",
                "strict": True,
                "result": "XFAIL (not xpass)",
                "actual_failure": "AssertionError: assert ('COMPLETE', 1) == ('SUPERSEDED', 0) -- previous digest left COMPLETE rather than superseded, matching the reason's substantive claim",
                "reason_accurate": "SUBSTANTIVELY VERIFIED (behaviour); the cited range indexer.py:162-169 is a stale line number at HEAD",
            },
            {
                "node": "test_post_commit_thumbnail_interruption_is_repaired_on_resume",
                "strict": True,
                "result": "XFAIL (not xpass)",
                "actual_failure": "AssertionError: unpublished thumbnails after resume: ['thumbs/0.jpg', 'thumbs/1.jpg']",
                "reason_accurate": "VERIFIED; the indexer.py:24-26 quote is still accurate at HEAD, the indexer.py:162-169 citation is stale",
            },
            {
                "node": "test_changed_source_that_fails_on_run_two_is_reported_not_aborted",
                "strict": True,
                "result": "XFAIL (not xpass)",
                "actual_failure": "AssertionError: assert set() == {'2a8bf4c0...'} -- the retained previous digest's hits are WITHHELD, exactly as the reason states",
                "reason_accurate": "VERIFIED (DEF-12 withholding, as documented)",
            },
            {
                "node": "test_refused_different_space_run_leaves_no_generation_directory",
                "strict": True,
                "result": "XFAIL (not xpass)",
                "actual_failure": "AssertionError: assert True is False -- the generation directory DOES exist after refusal (behaviour genuinely broken)",
                "reason_accurate": "STALE/WRONG ROOT CAUSE AND ARTIFACT SET -- see defect FL2-D3",
            },
        ],
    },
    "test_weakening_sweep": {
        "command": "git diff 076d3ee3..HEAD (all files) + git diff --numstat -- '*test*.py'",
        "added_assert_lines": 195,
        "removed_assert_lines": 5,
        "removed_test_defs": 0,
        "added_skip_or_xfail_markers": 0,
        "added_pytest_raises_Exception_or_BaseException": 0,
        "loosened_tolerances": 0,
        "findings": [
            {
                "path": "tests/gate2/integration/test_fault_recovery.py",
                "line": "~325 (pre) / 407 (head)",
                "kind": "REPLACED_ASSERTION_JUSTIFIED",
                "before": "assert physical == ROW_WIDTH + ROW_WIDTH // 2, \"a confirmed fsynced prefix must exist\"",
                "after": "assert state[\"persisted_short_prefix\"] == [ROW_WIDTH + ROW_WIDTH // 2]  ... and  assert generation.vectors.stat().st_size == ROW_WIDTH",
                "justified": (
                    "YES. The L2-R2 repair changed product behaviour: a short append is now REFUSED "
                    "and the file restored to the committed boundary instead of leaving an "
                    "uncommitted tail for resume. The old assertion pinned the OLD behaviour. The "
                    "injection proof was PRESERVED (the short prefix must be physically persisted "
                    "before the refusal) and the node gained ~20 net assertions (typed "
                    "VECTOR_APPEND_SHORT_WRITE token, exact restoration, unadvanced authority, "
                    "reopen+reconcile, subsequent writer succeeds)."
                ),
            },
            {
                "path": "tests/gate2/integration/test_fault_recovery.py",
                "line": "~399 (pre) / 653 (head)",
                "kind": "REPLACED_ASSERTION_JUSTIFIED",
                "before": "assert resumed.reused == 1",
                "after": "assert resumed.skipped == 1  and  assert resumed.indexed == 0 and resumed.failed == 0 and resumed.reused == 0",
                "justified": (
                    "YES. Consequence of the L2-R3 repair (post-commit mirror failure is now "
                    "INDEXED, so the invocation reaches the location upsert and the next run "
                    "SKIPS_UNCHANGED). Strictly stronger. NOT vacuous: the old pin documented "
                    "reused==1 as 'a second observable consequence of the BLOCK-2 disposition "
                    "defect'."
                ),
            },
            {
                "path": "tests/gate2/integration/test_fault_recovery.py",
                "line": "~395 (pre) / 649 (head)",
                "kind": "MESSAGE_ONLY",
                "before": "assert state[\"calls\"] == 2",
                "after": "assert state[\"calls\"] == 2, \"the resume reconcile must refresh the stale mirror\"",
                "justified": "YES -- same assertion, explanatory message added; strictly clearer.",
            },
            {
                "path": "tests/gate2/integration/test_fault_recovery.py",
                "line": "~591 (pre) / 626+ (head)",
                "kind": "STRENGTHENED",
                "before": "docstring: 'This node asserts the DURABLE-STATE oracle only and deliberately does not assert a clean disposition'",
                "after": "assert first.indexed == 1 and first.failed == 0 ; assert result.disposition == \"INDEXED\" ; assert re.fullmatch(r\"MANIFEST_MIRROR_REFRESH_FAILED:OSError:TEST_MANIFEST_MIRROR_FAILURE\", result.error or \"\") ; plus a pre-commit NEGATIVE CONTROL that must still be FAILED ; plus assertion that a mirror defect cannot mask COMMITTED_ROWS_BYTES_DISAGREE",
                "justified": "YES -- converts a deliberately oracle-only node into a full behavioural node and adds a negative control.",
            },
            {
                "path": "tests/vip_fvs/adversarial/test_k_resume_determinism.py",
                "line": "513-519 (pre)",
                "kind": "ADDED_XFAIL (removed, not added)",
                "before": "@pytest.mark.xfail(strict=True, reason='...DEF-4 open...') over test_refused_second_writer...",
                "after": "decorator removed; body byte-identical (AST-verified); test now mandatory and passes",
                "justified": "YES -- L2-R1. Strict-xfail removal (the opposite of weakening); 5 -> 4 xfail markers in the file.",
            },
        ],
        "verdict": "NO TEST WEAKENING FOUND. Every removed/replaced assertion is coupled to an executed "
                   "product behaviour change and is compensated by strictly stronger assertions; "
                   "0 added skips, 0 added xfails, 0 widened pytest.raises, 0 removed test functions. "
                   "Independent confirmation that the new nodes are non-tautological: they go RED "
                   "against the PRE-continuation product code (26 failures in test_model_space.py + "
                   "test_storage.py) and both guard-removal mutations are detected.",
    },
    "regression": {
        "command_prefix": "PYTHONPATH=src:experiments .venv/bin/python -m pytest",
        "common_flags": "-q -p no:cacheprovider",
        "gate2": {
            "command": "pytest tests/gate2 -q -p no:cacheprovider",
            "result": "231 passed in 15.10s",
            "exit_code": 0,
            "failed": 0,
        },
        "persistent_local_index": {
            "command": "pytest experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py",
            "result": "218 passed, 10 skipped in 19.94s",
            "exit_code": 0,
            "failed": 0,
            "skips": "all 10 are 'missing inherited synthetic fixture /tmp/opt_media/{cfr,vfr}.mp4' in test_media_pts.py (unmodified file) -- environmental, pre-existing, NOT newly added",
        },
        "vip_fvs": {
            "command": "pytest tests/vip_fvs -q -p no:cacheprovider",
            "result": "501 passed, 11 xfailed in 9.36s",
            "exit_code": 0,
            "failed": 0,
            "xpassed": 0,
        },
        "whole_repo": {
            "command": "pytest tests/ experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py",
            "result": "1197 passed, 10 skipped, 11 xfailed in 81.99s (run 1) / 75.81s (run 2)",
            "exit_code": 0,
            "failed": 0,
            "runs": 2,
            "unexplained_failures": 0,
        },
        "digest_3_runs": [
            "K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18 (MISSING_SYMBOLS=none)",
            "K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18 (MISSING_SYMBOLS=none)",
            "K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18 (MISSING_SYMBOLS=none)",
        ],
        "digest_expected": "ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18",
        "digest_matches": True,
        "digest_deterministic_over_3_runs": True,
        "digest_command": "PYTHONPATH=src:experiments .venv/bin/python .orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py",
    },
    "rejected_forms_summary": {
        "corpus_size": len(ms),
        "model_space_refused": sum(1 for r in ms.values() if r["outcome"] == "REFUSED"),
        "model_space_accepted": sum(1 for r in ms.values() if r["outcome"] == "ACCEPTED"),
        "storage_join_site_refused": sum(1 for r in st.values() if r["outcome"] == "REFUSED"),
        "storage_join_site_accepted": sum(1 for r in st.values() if r["outcome"] == "ACCEPTED"),
        "refused_forms_that_created_an_out_of_root_artifact_at_storage_join_site": 0,
        "refused_forms_that_created_an_out_of_root_artifact_at_index_inputs": 3,
        "every_probe_run_twice": True,
        "nondeterminism_observed": 0,
        "note": (
            "At the storage join site every REFUSED form left created=[] (no artifact anywhere). "
            "The single form flagged by the raw filter, very_long_10k, created only 'index/' and "
            "'index/generations' -- both INSIDE the index root (the intended generations "
            "directory) before the OS raised ENAMETOOLONG; that is within-root, not an escape."
        ),
    },
    "rejected_forms": rejected_forms,
    "non_findings": [
        "URL-encoded traversal (%2e%2e%2f, %252e%252e%252f) is ACCEPTED at both layers but creates "
        "exactly one literal child of index_root/generations. Nothing in the path handling performs "
        "percent-decoding, so there is no second decode step to exploit. NOT a defect.",
        "Unicode dot lookalikes: U+2024, U+FE52 and U+FF0E forms are rejected when they carry '/', "
        "and the separator-free '．．' (U+FF0E U+FF0E) is accepted as a literal single component. "
        "macOS/APFS does NFD, not NFKC compatibility folding, so it does not normalise to '..'; "
        "measured as one confined child, no escape. NOT a defect on this host.",
        "'.', '..' , '' are refused by model_space AND by the storage join site before any mkdir; "
        "'...' , '....' , '.hidden' and 'a.b' are accepted as legitimate single path components "
        "(valid POSIX filenames) and each creates exactly one confined child. NOT defects.",
        "NUL forms are refused by model_space with GENERATION_ID_CONTAINS_NUL. At the storage join "
        "site a duck-typed NUL id is refused by an incidental 'ValueError: lstat: embedded null "
        "character in path' from Path.resolve() rather than the typed "
        "GENERATION_ROOT_ESCAPES_GENERATIONS_DIR token -- FAIL-CLOSED and artifact-free, but the "
        "error token is not the typed one. NOT a security defect (no artifact).",
        "Control characters other than NUL (\\n, \\t, \\r, \\x07, \\x7f) and a 10k-char value are "
        "accepted by model_space and confined to exactly one child of generations/. The 10k value "
        "fails with ENAMETOOLONG at the storage layer after creating only index_root/generations "
        "(inside the root). No crash, no resource problem, no escape. NOT defects.",
        "A leading '~' is accepted and creates a literal child named '~'; the guard does no shell "
        "expansion, and pathlib never expands '~'. NOT a defect.",
        "'a/' is REJECTED by model_space (CONTAINS_PATH_SEPARATOR) but silently canonicalised to "
        "'a' by the storage join site, creating one confined child. This is a layer DIVERGENCE, not "
        "an escape; noted for completeness.",
        "The query-side join at search.py:501 is protected: live_spec comes from a real "
        "GenerationSpec constructed by generation_spec_from_manifest, so __post_init__ validates, "
        "and the join performs no mkdir. NOT a defect.",
        "No removed test function, no added skip/xfail marker, no widened pytest.raises, and no "
        "loosened tolerance anywhere in git diff 076d3ee3..HEAD. The green suite is NOT a false green.",
        "The 10 skipped PLI tests and the 11 vip_fvs xfails are pre-existing/environmental and "
        "unchanged in kind; 0 xpassed.",
    ],
    "not_observed": [
        "The unpickle bypass was NOT fully exercised: byte-splicing the id into a pickle stream "
        "corrupted it (UnpicklingError), so 'a well-formed tampered pickle reaching storage' is "
        "NOT_OBSERVED. A hand-crafted reduce payload was not attempted; note that any successful "
        "unpickle of GenerationSpec re-runs __post_init__ via __reduce__/__setstate__ semantics "
        "was not verified.",
        "Windows path semantics were NOT observed (host is macOS/POSIX). FL2-D2 is an inference "
        "from PurePath/ntpath semantics plus the measured absence of any backslash/drive check, "
        "not a Windows execution.",
        "Non-UTF-8 / lone-surrogate generation_ids (including byte strings) were NOT probed.",
        "The exact set of callers that pass a non-GenerationSpec object to index_inputs in "
        "production was NOT enumerated; reachability of FL2-D1 requires such a caller or an "
        "already-bypassed dataclass.",
    ],
    "tracked_tree_unmodified": True,
    "tracked_tree_evidence": "git status --porcelain -uno printed nothing (exit 0) at HEAD "
                             "bb764968763379effce65bf49019857e4c625a43; all writes went to the "
                             "lane dir and /tmp only; no commit, checkout, reset or stash performed.",
    "confidence": "HIGH",
    "blockers": [],
    "probe_scripts": [
        "/tmp/falsify-l2-confinement/probe_confinement.py",
        "/tmp/falsify-l2-confinement/probe_index_inputs_escape.py",
        "/tmp/falsify-l2-confinement/probe_orphan_attribution.py",
        "/tmp/falsify-l2-confinement/repro_minimal.py",
        "/tmp/falsify-l2-confinement/generate_report.py",
    ],
}

LANE.mkdir(parents=True, exist_ok=True)
(LANE / "report.json").write_text(json.dumps(report, indent=2) + "\n")
print("wrote", LANE / "report.json")
print("verdict:", report["verdict"])
print("rejected_forms entries:", len(rejected_forms))
