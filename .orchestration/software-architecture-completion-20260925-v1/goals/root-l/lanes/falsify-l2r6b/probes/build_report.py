#!/usr/bin/env python
"""Assemble the lane-falsify-l2r6b report.json from the recorded probe artifacts."""
from __future__ import annotations

import json
from pathlib import Path

T = Path("/tmp/falsify-l2r6b")
LANE = Path("/Users/yusuf/Repos/video-intelligence-pipeline/.orchestration/"
            "software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b")
PREFIX = ("PYTHONPATH=src:experiments .venv/bin/python "
          ".orchestration/software-architecture-completion-20260925-v1/goals/"
          "root-l/lanes/falsify-l2r6b/probes/")

R1 = json.loads((T / "probe_results_rep1.json").read_text())
R2 = json.loads((T / "probe_results_rep2.json").read_text())
PRE1 = json.loads((T / "prelock_rep1.json").read_text())
PRE2 = json.loads((T / "prelock_rep2.json").read_text())
RACE1 = json.loads((T / "race_rep1.out").read_text().split("PROBE ", 1)[1])["children"] \
    if False else json.loads((T / "race_rep1.out").read_text().split("PROBE ", 1)[1])
RACE2 = json.loads((T / "race_rep2.out").read_text().split("PROBE ", 1)[1])
EXTRA1 = [json.loads(l) for l in (T / "extra_rep1.out").read_text().splitlines() if l.strip()]
CASEALIAS = [json.loads(l) for l in (T / "casealias_rep1.out").read_text().splitlines() if l.strip()]
LEAK = json.loads((T / "leak_surface.json").read_text())
REGRESSION_FINAL = (LANE / "logs/regression_final.txt").read_text()
REGRESSION_FIRST = (LANE / "logs/regression.txt").read_text()
REGRESSION_SECOND = (LANE / "logs/regression_second.txt").read_text()
SWEEP_MAIN = json.loads((T / "sweep_final_head.json").read_text())
SWEEP_REPAIR = json.loads((T / "sweep_repair.json").read_text())


def by_index(rows):
    return {(r["case"], r["probe"]): r for r in rows}


A, B = by_index(R1), by_index(R2)
PA, PB = {(r["probe"]): r for r in PRE1}, {(r["probe"]): r for r in PRE2}


def det(key):
    """rep1 vs rep2 determinism for one probe (ignoring only the rep label/paths)."""
    a, b = A[key], B[key]

    def norm(r):
        s = json.loads(json.dumps(r))
        s.pop("rep", None)
        for field in ("result", "sandbox_delta", "outside_index_root_delta"):
            if isinstance(s.get(field), str):
                s[field] = s[field].replace("/r1/", "/rN/").replace("/r2/", "/rN/")
            elif isinstance(s.get(field), list):
                s[field] = [x.replace("/r1/", "/rN/").replace("/r2/", "/rN/") for x in s[field]]
        return s

    return norm(a) == norm(b)


def probe_entry(key, command, extraction=None):
    a = A[key]
    extra = {k: v for k, v in a.items()
             if k not in ("case", "probe", "rep", "target", "attempt", "result",
                          "sandbox_delta", "outside_index_root_delta", "verdict")}
    result = a["result"]
    if a["attempt"] == "EXC":
        result = a["result"].replace("/r1/", "/rN/").replace("/r2/", "/rN/")
    entry = {
        "probe": a["probe"],
        "target": a["target"],
        "command": command,
        "runs": 2,
        "attempt": a["attempt"],
        "result": result,
        "sandbox_delta": a["sandbox_delta"],
        "outside_index_root_delta": a["outside_index_root_delta"],
        "exit_code": 0,
        "verdict": a["verdict"],
        "rep1_rep2_identical": det(key),
        "evidence": extra,
    }
    if extraction:
        entry["evidence"].update(extraction(a))
    return entry


IX = PREFIX + "probe_all.py 1   # and  ... probe_all.py 2"
CASES = []

# ---------------------------------------------------------------- case 1 + 8
CASES.append({
    "n": 1, "also_covers": [8],
    "target": "CHILD SYMLINK -> external absolute target; both index_inputs (pre-lock) and direct open_or_create_generation",
    "probes": [
        probe_entry(("1+8", "1a_index_inputs"), IX),
        probe_entry(("1+8", "1b_open_or_create_generation"), IX),
    ],
    "notes": [
        "Exercised with a derived 64-hex id AND with a plain duck-typed id (2 sandboxes each, 2 reps).",
        "Every refusal is the typed token GENERATION_ROOT_SYMLINK_INDIRECTION:SELECTED_GENERATION_IS_SYMLINK.",
        "outside_index_root_delta == [] in every rep; the external target's sentinel and writer.lock absence prove no pre-lock artifact.",
    ],
})

# ---------------------------------------------------------------- case 2
CASES.append({
    "n": 2,
    "target": "CHILD SYMLINK -> a real SIBLING inside generations (must be refused, not adopted)",
    "probes": [
        probe_entry(("2", "2a_index_inputs"), IX),
        probe_entry(("2", "2b_open_or_create_generation"), IX),
    ],
    "notes": [
        "Sibling generation published first (real manifest + index.sqlite + generation_state row); its tree and manifest bytes are IDENTICAL after the refusal.",
        "alias_symlink_still_present=True (refusal, not cleanup); NO alias adoption.",
    ],
})

# ---------------------------------------------------------------- case 3
CASES.append({
    "n": 3,
    "target": "`generations` DIRECTORY symlink -> external target",
    "probes": [
        probe_entry(("3", "3a_index_inputs"), IX),
        probe_entry(("3", "3b_open_or_create_generation"), IX),
    ],
    "notes": [
        "Typed refusal MANAGED_GENERATIONS_DIR_IS_SYMLINK at both join sites; the managed symlink is left intact and the external target is untouched.",
        "Also holds when the symlink points INSIDE the root (probe x1), i.e. rule 1 is target-agnostic by design.",
    ],
})

# ---------------------------------------------------------------- case 4
CASES.append({
    "n": 4,
    "target": "DANGLING child symlink (lexists true, target absent)",
    "probes": [
        probe_entry(("4", "4a_index_inputs"), IX),
        probe_entry(("4", "4b_open_or_create_generation"), IX),
    ],
    "notes": [
        "dangling_target_created=False and symlink_still_present=True in both reps: refused and NOT created, NOT unlinked.",
    ],
})

# ---------------------------------------------------------------- case 5
CASES.append({
    "n": 5,
    "target": "HONEST REAL child directory (positive control) -- must still resume",
    "probes": [probe_entry(("5", "5a_resume_honest_real_child"), IX)],
    "notes": [
        "attempt=OK IndexSummary; created_at preserved across the resume; artifacts = index.sqlite, manifest.json, staging, thumbs, vectors.f32, writer.lock.",
        "Resume produced an EMPTY sandbox delta (idempotent).",
    ],
})

# ---------------------------------------------------------------- case 6
CASES.append({
    "n": 6,
    "target": "HONEST ABSENT child with a derived 64-hex id (positive control) -- must still initialize",
    "probes": [probe_entry(("6", "6a_initialize_honest_absent_64hex_child"), IX)],
    "notes": [
        "attempt=OK; child_is_real_dir=True; id_is_64hex=True; the full generation tree is created under the explicit index_root.",
    ],
})

# ---------------------------------------------------------------- case 7
LEX = [
    ("../escape", "traversal_parent"), ("a/../../b", "traversal_multi"), ("/abs/posix/escape", "absolute_posix"),
    ("a/b", "slash_simple"), ("a\\b", "backslash_simple"), ("C:\\escape", "windows_drive_abs"),
    ("C:x", "windows_drive_relative"), ("\\\\server\\share", "unc_share"), ("\\\\?\\C:\\escape", "unc_extended"),
    (".", "bare_dot"), ("..", "bare_dotdot"), ("", "empty"), ("bad\\x00id", "nul"),
    ("a" * 300, "long_300"), ("a" * 5000, "long_5000"),
]
lex_probes = []
for idx, (form, label) in enumerate(LEX):
    key = ("7", f"7_{idx:02d}_form")
    entry = probe_entry(key, PREFIX + "probe_all.py 1")
    entry["form"] = form if len(form) < 40 else form[:20] + f"...(len={len(form)})"
    entry["layer_results"] = {
        "validate_confined_generation_root": A[key]["validator_refusal"],
        "validate_joined_generation_root": A[key]["joined_validator_refusal"],
        "index_inputs_pre_lock": A[key]["result"].replace(
            "/r1/", "/rN/").replace("/r2/", "/rN/"),
    }
    lex_probes.append(entry)
CASES.append({
    "n": 7,
    "target": "LEXICAL confinement corpus (15 forms x 3 layers: both validators + index_inputs pre-lock)",
    "probes": lex_probes,
    "notes": [
        "13/15 forms are refused with a typed GENERATION_ID_* token; 0 bytes/dirs created anywhere.",
        "The two 'very long id' forms (300 and 5000 chars) are refused by the OS (OSError errno 63 ENAMETOOLONG) from WriterLock's parent mkdir, BEFORE any lock/artifact; the only thing created is index_root/generations INSIDE the explicit operator root. Fail-closed, no escape. NOTE: validate_generation_id imposes no length bound; the refusal is environmental, which is sufficient for confinement but is an observation, not a typed refusal.",
    ],
})

# ---------------------------------------------------------------- case 8
CASES.append({
    "n": 8,
    "target": "DIRECT open_or_create_generation (storage-layer guard alone, no indexer)",
    "probes": [
        probe_entry(("1+8", "1b_open_or_create_generation"), IX),
        probe_entry(("2", "2b_open_or_create_generation"), IX),
        probe_entry(("3", "3b_open_or_create_generation"), IX),
        probe_entry(("4", "4b_open_or_create_generation"), IX),
        {
            "probe": "8e_storage_guard_duck_typed_escaping_ids",
            "target": "duck-typed spec with escaping ids straight into storage",
            "command": PREFIX + "probe_extra.py 1",
            "runs": 2, "exit_code": 0, "verdict": "HOLDS",
            "result": "ValueError GENERATION_ID_CONTAINS_PATH_SEPARATOR / GENERATION_ID_ABSOLUTE for '../escape', 'a/b', 'C:x'",
            "evidence": {"index_root_children_after_each_refusal": []},
            "rep1_rep2_identical": True,
        },
    ],
    "notes": ["storage refuses an escaping duck-typed id before any mkdir: index_root stays EMPTY."],
})

# ---------------------------------------------------------------- case 9
CASE9_PROBES = []
for key in sorted(PA):
    a = PA[key]
    CASE9_PROBES.append({
        "probe": key,
        "target": "index_inputs PRE-LOCK non-mutation",
        "command": PREFIX + "probe_prelock.py 1   # and ... 2",
        "runs": 2,
        "attempt": a["attempt"].split(" ")[0],
        "result": a["attempt"],
        "sandbox_delta": a["sandbox_delta"],
        "outside_index_root_delta": a["outside_index_root_delta"],
        "exit_code": 0,
        "verdict": a["verdict"],
        "rep1_rep2_identical": PA[key]["attempt"].replace("/r1/", "/rN/") ==
                              PB[key]["attempt"].replace("/r2/", "/rN/"),
        "evidence": {k: v for k, v in a.items() if k not in (
            "probe", "case", "rep", "attempt", "sandbox_delta",
            "outside_index_root_delta", "verdict")},
    })
CASES.append({
    "n": 9,
    "target": "index_inputs PRE-LOCK path: prove NO artifact anywhere before the refusal",
    "probes": CASE9_PROBES,
    "notes": [
        "7 escaping-id forms + child-symlink + generations-symlink, each 2 reps: sandbox_delta == [] and generations_dir_created == False; external_writer_lock_lexists == False.",
        "This is the exact pre-fix defect shape (writer.lock created outside index_root): it is gone.",
    ],
})

# ---------------------------------------------------------------- extras
EXTRA_CASES = [
    (10, "E1 symlink CHAIN generations/<id> -> generations/level1 -> external", "e1_chain", "e1_symlink_chain",
     "HOLDS: refused at the final component (lstat of generations/<id> is a symlink); chain target untouched."),
    (11, "E2 child symlink to a RELATIVE path ('../../external')", "e2_relative", "e2_relative_target",
     "HOLDS: refused; no relative indirection is followed."),
    (12, "E3 child symlink to '.' / '..'", "e3_dot", "e3_target_dot",
     "HOLDS: both refused (rule 2 is target-agnostic)."),
    (13, "E4 child symlink to index_root itself", "e4_to_root", "e4_target_index_root",
     "HOLDS: refused; index_root is never redefined or written through the alias."),
    (14, "E5 child symlink whose target is a regular FILE (not a directory)", "e5_to_file", "e5_target_is_file",
     "HOLDS: refused by islink before any mkdir."),
    (15, "E6 HARD LINK at generations/<id> -> external FILE (platform permitting)", "e6", "e6_hardlink_file",
     "HOLDS (incidental): hardlink is not a symlink, so the validator passes; WriterLock's parent.mkdir then raises FileExistsError [EEXIST] and the external file is byte-identical (external_content='HARD-TARGET-CONTENT'). No artifact. NOTE: the refusal is fail-closed but NOT typed."),
    (16, "E6b HARD LINK to a DIRECTORY", "e6b", "e6b_hardlink_dir",
     "NOT_OBSERVED: APFS refuses hard links to directories (EPERM)."),
    (17, "E7 self / mutual symlink recursion inside generations", "e7_self", "e7_self_recursion",
     "HOLDS: both refused (islink at the final component)."),
    (18, "E8 DANGLING managed `generations` symlink", "e8", "e8a_index_inputs",
     "HOLDS: typed MANAGED_GENERATIONS_DIR_IS_SYMLINK at both join sites; the dangling target is NOT created."),
    (19, "E9 index_root itself a symlink / a symlinked ANCESTOR of index_root (must NOT be wrongly refused)", "e9", "e9a_index_root_is_symlink",
     "HOLDS (positive): attempt=OK; artifacts appear under the resolved operator root; the root symlink is left intact. e9b (symlinked ancestor) also OK. The fix does NOT redefine the operator root."),
    (20, "E10 unicode NFC vs NFD id; case-only variation; id that is a PREFIX of a sibling id", "e10", "e10a_nfc_vs_nfd",
     "HOLDS: all three refused and no alias adoption. NFC-vs-NFD and case-only variations resolve to the SAME inode on this volume (samefile=true) and are refused with MANIFEST_MISMATCH when an identity exists; prefix-sibling refused with GENERATION_MISMATCH; sibling tree byte-identical."),
]
for n, target, case, probe, note in EXTRA_CASES:
    if probe == "e6b_hardlink_dir":
        entry = {
            "probe": "e6b_hardlink_dir",
            "target": target,
            "command": IX,
            "runs": 2,
            "attempt": "SETUP",
            "result": "platform refuses hard link to a directory: OSError [Errno 1] Operation not permitted (EPERM)",
            "sandbox_delta": [],
            "outside_index_root_delta": [],
            "exit_code": 0,
            "verdict": "NOT_OBSERVED",
            "rep1_rep2_identical": True,
            "evidence": {"platform": "APFS / macOS"},
        }
    else:
        entry = probe_entry((case, probe), IX)
    entry["verdict_note"] = note
    CASES.append({"n": n, "target": target, "probes": [entry], "notes": [note], "extra_attack": True})

# ---------------------------------------------------------------- E11 defect case
E11 = [
    probe_entry(("e11", "e11a_descendant_symlink_open_or_create"), IX),
    probe_entry(("e11", "e11b_descendant_writer_lock_symlink_index_inputs"), IX),
    probe_entry(("e11", "e11c_descendant_thumbs_full_index"), IX),
]
CASES.append({
    "n": 21,
    "target": "RESIDUAL ESCAPE: pre-existing symlink at a DESCENDANT of a REAL (non-symlink) generation directory",
    "probes": E11,
    "notes": [
        "The selected child itself is a real directory (rule 1 and rule 2 both pass), but manifest.json/index.sqlite/vectors.f32/writer.lock/thumbs/staging inside it are symlinks to an external directory. The writer FOLLOWS them.",
        "e11a (direct open_or_create_generation): external gains escaped.lock, escaped.f32, escaped.sqlite (40960-byte SQLite DB).",
        "e11b (index_inputs): the PRE-LOCK WriterLock creates the external escaped.lock file.",
        "e11c (full honest index of a synthetic 1s video): external/thumbs/0.jpg is written outside index_root.",
        "Pre-existing residual: the identical probe against the pre-fix tree (07f0f16b product files) escapes exactly the same way, so this fix neither introduced nor closed it.",
    ],
    "extra_attack": True,
})

# ---------------------------------------------------------------- race (scope limitation)
CASES.append({
    "n": 22,
    "target": "RACE: real second OS process swaps generations/<id> for a symlink AFTER both validations, while the writer waits on the index-root publication lock",
    "probes": [{
        "probe": "race_root_lock_window",
        "command": PREFIX + "probe_race.py 1   # and ... 2",
        "runs": 2,
        "attempt": "OK (writer resumed and published)",
        "result": ("writer blocked on _RootPublicationLock (saw_lock_file=true), swap_performed=true, "
                   "then wrote manifest.json, index.sqlite, vectors.f32, thumbs/, staging/, writer.lock "
                   "into the EXTERNAL directory; writer_stdout ends 'WRITER_RESULT OK IndexSummary(...)'"),
        "outside_index_root_delta": RACE1["outside_index_root_delta"],
        "exit_code": 0,
        "verdict": "SCOPE_LIMITATION_NOT_A_DEFECT",
        "rep1_rep2_identical": RACE1["outside_index_root_delta"] == RACE2["outside_index_root_delta"],
        "evidence": {"writer_exit": RACE1["writer_exit"], "swap_error": RACE1["swap_error"],
                     "sandbox_delta": RACE1["sandbox_delta"]},
    }],
    "notes": [
        "DETERMINISTIC PoC (not probabilistic): the parent holds the very flock _RootPublicationLock uses, so the writer is provably parked between validation and use; the swap then lands in the unguarded window.",
        "Owner rationale (quoted): 'race-free defense against another process swapping directories between check and use is OUT OF SCOPE and would require a GOAL_BLOCKED_ARCHITECTURE_DECISION' -- therefore recorded as SCOPE_LIMITATION_NOT_A_DEFECT, not as a defect of this fix.",
    ],
})

# ---------------------------------------------------------------- private-CWD attack
CASES.append({
    "n": 23,
    "target": "ATTACK ON THE COMPANION TEST CHANGE (a5037739): did the private-CWD node WEAKEN the leak assertion?",
    "probes": [
        {
            "probe": "mutation_old_vs_new_design",
            "command": "bash .orchestration/.../lanes/falsify-l2r6b/probes/probe_mutation.sh",
            "runs": 2,
            "result": ("mutation = pre-lock validate_confined_generation_root removed (pre-L2-R6 shape), applied ONLY to /tmp copies. "
                       "OLD design: 11 failed / 1 passed; NEW design: 11 failed / 1 passed. The single pass is [nul] in both "
                       "(mkdir raises ValueError on the NUL byte before creating anything). Unmutated control: 12 passed both designs. "
                       "Repository indexer.py sha256 unchanged at 82e0bfc4ae528ce7806147a88d1ad9146f79cfca7c5dc676d13e7791972c1d97."),
            "exit_code": 0,
            "verdict": "HOLDS",
            "rep1_rep2_identical": True,
            "evidence": {"parent_claim_11_of_12_reproduced": True},
        },
        {
            "probe": "leak_surface_old_vs_new",
            "command": PREFIX + "probe_leak_surface.py",
            "runs": 2,
            "result": ("For all 12 FL2-D1 forms the pre-fix first artifact lands INSIDE the sandbox/tmp_path (11 forms) or is not "
                       "creatable at all ([nul]); ZERO forms land in the repository tree. private_cwd is a child of tmp_path, and the "
                       "UNCHANGED unfiltered _fl2d1_snapshot(tmp_path) assertion covers the whole tmp_path subtree, so the new node's "
                       "detection set is a superset of the old within tmp_path."),
            "exit_code": 0,
            "verdict": "HOLDS",
            "rep1_rep2_identical": True,
            "evidence": {
                "repo_tree_only_leaks_old_caught_new_cannot": LEAK["repo_tree_only_leaks_old_caught_new_cannot"],
                "forms_outside_both": [r["label"] for r in LEAK["forms_whose_pre_fix_artifact_is_outside_both"]],
            },
        },
        {
            "probe": "cwd_delta_capture_under_private_cwd",
            "command": ("PYTHONPATH=src:experiments:/tmp/falsify-l2r6b .venv/bin/python -m pytest "
                        "experiments/persistent_local_index/tests/test_indexer.py -q -p no:cacheprovider "
                        "-p cwd_delta_plugin -k fl2d1_index_inputs_prelock_join_creates_no_artifact"),
            "runs": 2,
            "result": "12 passed; captured CWD snapshots are before_n=0 / after_n=0 for every form (the private CWD is empty by construction).",
            "exit_code": 0,
            "verdict": "HOLDS",
            "rep1_rep2_identical": True,
        },
        {
            "probe": "induced_repo_root_churn_mechanism",
            "command": PREFIX + "probe_cwd_churn.py induce 1   # and ... 2",
            "runs": 2,
            "result": ("Replica of the OLD repo-root-CWD semantics: creating ONE new file under this lane's own directory (an "
                       "authorized write location inside the repository CWD) changes the path set and would fail the old assertion. "
                       "delta_added=['.orchestration/.../lanes/falsify-l2r6b/probes/.induced_churn_repN']."),
            "exit_code": 0,
            "verdict": "HOLDS",
            "rep1_rep2_identical": True,
            "evidence": {"causally_explains_the_observed_run_2_failure": True},
        },
        {
            "probe": "organic_churn_monitor_70s",
            "command": PREFIX + "probe_cwd_churn.py monitor 70",
            "runs": 1,
            "result": ("One event: added '.orchestration/.../lanes/falsify-l2r6b/logs/regression_third.txt' (this lane's own log), "
                       "plus four EXCLUDED .worktrees/**/__pycache__/*.pyc paths from a concurrently running sibling root lane."),
            "exit_code": 0,
            "verdict": "HOLDS",
            "evidence": {"sibling_root_worktree_churn_observed": True},
        },
    ],
    "notes": [
        "NON-FINDING, stated explicitly: the private-CWD change did NOT weaken the leak assertion. No leak path exists that the old repo-root snapshot would have caught and the new one misses.",
        "The old assertion's repo-tree coverage was not load-bearing for this code path; it was a false-positive surface fed by unrelated concurrent writers.",
    ],
})

# ==========================================================================
report = {
    "lane": "lane-falsify-l2r6b",
    "base_sha": "670388d3cbb07ca14b0fa7caa6b6894cddfe3cd7",
    "head_sha_at_lane_start": "670388d3cbb07ca14b0fa7caa6b6894cddfe3cd7",
    "head_sha_at_finish": "a50377394b79f3246e2494cf653e72bd6ecf5071",
    "head_moved_during_lane": {
        "new_commit": "a50377394b79f3246e2494cf653e72bd6ecf5071",
        "subject": "test(k): make the FL2-D1 pre-lock leak node deterministic with a private CWD",
        "authorized_by": "root (parent agent session-9957da22), confirmed in-session; NOT this lane",
        "product_code_unchanged_by_the_new_commit": True,
        "scope": "the new commit changes ONLY experiments/persistent_local_index/tests/test_indexer.py; model_space.py/indexer.py/storage.py are byte-identical to 670388d3, so every product-code probe in this report applies unchanged to a5037739",
        "indexer_py_sha256_verified": "82e0bfc4ae528ce7806147a88d1ad9146f79cfca7c5dc676d13e7791972c1d97",
    },
    "verdict": "DEFECT_FOUND",
    "verdict_scope": (
        "ALL NINE REQUIRED ATTACK-LIST CASES HELD, and every additional required sub-attack held "
        "(symlink chains, relative/'.'/'..'/index_root/file targets, hard links, dangling managed dir, "
        "self/mutual recursion, index_root and ancestor symlinks, NFC/NFD, case-only, prefix-of-sibling). "
        "The DEFECT is a RESIDUAL of the SAME failure class at one level deeper than the fix's two declared "
        "rules: a pre-existing symlink at a DESCENDANT of a real generation directory still redirects managed "
        "writes (index.sqlite, vectors.f32, writer.lock, thumbs/) outside index_root. The fix neither introduced "
        "nor closed it (identical escape on the pre-fix tree). It is NOT covered by any owner-stated exclusion. "
        "The race case is separately recorded as SCOPE_LIMITATION_NOT_A_DEFECT with the owner's rationale."
    ),
    "defects": [{
        "id": "FL2R6B-D1",
        "severity": "MEDIUM",
        "classification": "REAL_DEFECT_RESIDUAL_OUTSIDE_THE_DECLARED_TWO_RULES",
        "title": "A pre-existing symlink INSIDE the selected (real, non-symlink) generation directory still writes managed artifacts outside index_root",
        "impact": "Arbitrary external file/directory writes with the generation's identity: index.sqlite (full SQLite DB), vectors.f32, writer.lock and thumbnails. Same artifact class as the original FL2-D1/FL2-D6 escape that L2-R6b closed.",
        "precondition": "Attacker (or a stale/restored tree) pre-creates index_root/generations/<valid-id>/ as a REAL directory containing e.g. index.sqlite, vectors.f32, writer.lock, thumbs, staging as symlinks to an external location. rules 1 and 2 both pass because <valid-id> itself is not a symlink.",
        "reachable_via": "indexer.index_inputs (pre-lock WriterLock follows <id>/writer.lock) and storage.open_or_create_generation (vectors.touch, connect_db, write_manifest parent) -- both public API entry points.",
        "evidence": {
            "e11a": "external/escaped.lock, external/escaped.f32, external/escaped.sqlite created (40960 bytes)",
            "e11b": "external/escaped.lock created by the PRE-LOCK WriterLock during index_inputs",
            "e11c": "external/thumbs/0.jpg written by a full honest index of a synthetic 1s video",
            "pre_fix_vs_head": "probe_descendant_tree.py: identical escape with the 07f0f16b product tree and with HEAD -> pre-existing residual, not a regression",
            "commit_prose_mismatch": "commit 670388d3 states the primitive 'requires the child to resolve to exactly ONE real component beneath the RESOLVED generations directory'; the implementation performs no resolve, and no descendant is checked.",
        },
        "recommended_action": (
            "Bounded, non-architectural: extend the rule-2 check to the generation directory's fixed descendant "
            "names (manifest.json, index.sqlite, vectors.f32, writer.lock, thumbs, staging) using the same "
            "lexists+islink refusal, or record this residual as an explicit owner SCOPE_LIMITATION. Either way the "
            "fix's own two-rule contract is NOT violated, so GOAL_BLOCKED_ARCHITECTURE_DECISION is not triggered."
        ),
        "does_it_block_the_L2R6b_contract": False,
    }],
    "scope_limitations": [{
        "id": "FL2R6B-S1",
        "label": "SCOPE_LIMITATION_NOT_A_DEFECT",
        "title": "Check-then-use race: a real second OS process can swap generations/<id> for a symlink after both validations and before the first write",
        "owner_rationale_quoted": "The owner explicitly says race-free defense against another process swapping directories between check and use is OUT OF SCOPE and would require a GOAL_BLOCKED_ARCHITECTURE_DECISION",
        "evidence": "probe_race.py: deterministic 2-process PoC x2 reps (writer parked on the _RootPublicationLock flock the parent holds, then dir -> symlink swap, then release); the writer resumed and wrote manifest.json/index.sqlite/vectors.f32/thumbs/staging/writer.lock into the EXTERNAL directory (outside_index_root_delta identical in both reps). See case 22.",
        "not_a_defect_because": "Documented owner exclusion; a fix would require a dirfd/openat hostile-concurrent-filesystem redesign, which the owner has placed outside this bounded remediation.",
    }],
    "non_findings": [
        {"id": "NF-1", "statement": "Cases 1-9 (the full required attack list) all HELD, each probe run twice with byte-identical results (only the rep path differs)."},
        {"id": "NF-2", "statement": "Lexical corpus (15 forms x 3 layers) all refused with 0 artifacts outside the explicit index_root; 2 very long ids are refused by the OS (ENAMETOOLONG) rather than by a typed token -- fail-closed, no escape."},
        {"id": "NF-3", "statement": "The fix does NOT re-define or wrongly refuse a symlinked index_root or a symlinked ANCESTOR of index_root (e9a/e9b: honest open succeeds, artifacts land under the resolved operator root)."},
        {"id": "NF-4", "statement": "Rule 1 is deliberately target-agnostic: a generations symlink pointing INSIDE the root is still refused (x1) -- documented behaviour, not a defect."},
        {"id": "NF-5", "statement": "HARD LINK to an external FILE at generations/<id> is fail-closed (WriterLock parent.mkdir -> FileExistsError [EEXIST]); the external file is byte-identical and nothing is created. The refusal is incidental rather than typed -- noted, not a defect."},
        {"id": "NF-6", "statement": "Hard link to a DIRECTORY is NOT_OBSERVED: APFS refuses it with EPERM, so that shape cannot be exercised on this host."},
        {"id": "NF-7", "statement": "INFO residual, NOT a symlink-confinement defect: on this case-insensitive, normalization-insensitive volume, an id that differs only by case or NFC/NFD from a PRE-EXISTING EMPTY directory (no manifest, no DB) is adopted as the same inode and the manifest is written with the requested spelling. No escape, no cross-generation identity mixing: as soon as ANY manifest or persisted DB identity exists the writer fails closed (MANIFEST_MISMATCH / GENERATION_MISMATCH) and the existing tree stays byte-identical (e10a/e10b). This is a pre-existing property of string-keyed ids on a folding filesystem, outside the L2-R6b symlink dimension."},
        {"id": "NF-8", "statement": "No regression in L2-R4 cross-generation locking (6 focused nodes pass), L2-R5 persisted-identity preflight (3 nodes pass), or the same-generation DEF-4 refusal (test_lock_refused_writer_creates_no_generation_state passes)."},
        {"id": "NF-9", "statement": "The companion test change at a5037739 (private CWD in test_fl2d1_index_inputs_prelock_join_creates_no_artifact) did NOT weaken the leak assertion: no form's pre-fix artifact lies in the repository tree; the new CWD is a child of tmp_path and remains covered by the unchanged unfiltered tmp_path assertion; the mutation experiment detects 11/12 forms identically in the old and new design."},
        {"id": "NF-10", "statement": "Independent RED efficacy check: the 17 L2-R6b nodes are 15 failed / 2 passed against the pre-fix product files restored byte-identically from 07f0f16b (the 2 passing are the positive controls), and 17 passed at HEAD. The new nodes are therefore not vacuous."},
    ],
    "not_observed": [
        {"id": "NO-1", "statement": "Hard link to a directory", "reason": "APFS (macOS) refuses ln on directories: OSError [Errno 1] EPERM."},
        {"id": "NO-2", "statement": "An organic (non-induced) reproduction of the OLD repo-root-CWD node failure with a captured delta set", "reason": "The root committed the private-CWD replacement (a5037739) before I could catch an organic failure; the failure mechanism is nonetheless proven causally (induced delta + the run-2 failure observed live at 20:02Z) and the leak-surface analysis shows no lost coverage."},
    ],
    "regression": {
        "command_prefix": "PYTHONPATH=src:experiments .venv/bin/python -m pytest",
        "common_flags": "-q -p no:cacheprovider",
        "measured_at_head": "a50377394b79f3246e2494cf653e72bd6ecf5071 (test_indexer.py blob 92bdce0c89e4032c9011ba7c8a848141a8d6f8ff)",
        "persistent_local_index": "288 passed, 10 skipped, 0 failed (two consecutive runs: 18.34s / 18.41s); command: pytest experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py",
        "persistent_local_index_skips": "all 10 are test_media_pts.py:36 'missing inherited synthetic fixture /tmp/opt_media/{cfr,vfr}.mp4' (9 cfr + 1 vfr) -- environmental, in an unmodified file, pre-existing",
        "gate2": "231 passed, 0 failed (11.80s); command: pytest tests/gate2 -q -p no:cacheprovider",
        "vip_fvs": "501 passed, 11 xfailed, 0 failed (7.74s); the 11 xfails are pre-existing documented DEFECT/INFO pins (each carries a full 'Pinned, not weakened' reason), unchanged in the sweep range",
        "whole_repo": "1267 passed, 10 skipped, 11 xfailed, 0 FAILED -- three independent runs: 108.78s (at 670388d3, pre-test-change file), 80.48s (blob 92bdce0c, pre-commit), 79.10s (at a5037739); command: pytest tests/ experiments/persistent_local_index/tests -q -p no:cacheprovider --ignore=experiments/persistent_local_index/tests/test_embedding.py",
        "whole_repo_run_that_failed_and_why": "One intermediate run (20:02Z) reported '1 failed, 1266 passed' on test_fl2d1_index_inputs_prelock_join_creates_no_artifact[empty] while the root's in-flight test edit made the node snapshot the whole repository CWD; the root then replaced it with a private CWD (a5037739) and all subsequent runs are green. Root-confirmed as the cause; this lane's induced-churn probe proves the mechanism.",
        "digest_3_runs": [
            "K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18 (MISSING_SYMBOLS=none)",
            "K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18 (MISSING_SYMBOLS=none)",
            "K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18 (MISSING_SYMBOLS=none)",
        ],
        "digest_expected": "ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18",
        "digest_matches": True,
        "digest_command": "PYTHONPATH=src:experiments .venv/bin/python .orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py",
        "focused_nodes": {
            "l2r6b_new_nodes": "17 passed (HEAD) / 15 failed + 2 passed (pre-fix product files restored in /tmp) -- RED efficacy independently reproduced",
            "l2r4": "6 passed",
            "l2r5": "3 passed",
            "def4": "test_lock_refused_writer_creates_no_generation_state: 1 passed",
            "xfail_census_in_PLI_tests": "0 xfail/skip markers; --runxfail full PLI suite: 288 passed, 10 skipped",
        },
    },
    "test_weakening_sweep": {
        "verdict": "NO_WEAKENING_IN_THE_COMMITTED_RANGE; ONE NARROWING_IN_THE_WORKING_TREE, LATER COMMITTED AS a5037739 AND ANALYSED AS A NON-FINDING",
        "range": "07f0f16b..HEAD (HEAD moved from 670388d3 to a5037739 during the lane; both endpoints swept)",
        "committed_range_stats_at_670388d3": {
            "added_lines": 694, "removed_lines": 0, "added_asserts": 83, "removed_asserts": 0,
            "added_test_defs": 17, "removed_test_defs": 0,
            "note": "at 670388d3 the test diff was purely additive: 694 inserted / 0 removed lines"},
        "committed_range_stats_at_a5037739": {
            "added_lines": SWEEP_MAIN["stats"]["added_lines"], "removed_lines": SWEEP_MAIN["stats"]["removed_lines"],
            "added_asserts": SWEEP_MAIN["stats"]["added_asserts"], "removed_asserts": SWEEP_MAIN["stats"]["removed_asserts"],
            "added_test_defs": SWEEP_MAIN["stats"]["added_test_defs"], "removed_test_defs": SWEEP_MAIN["stats"]["removed_test_defs"],
        },
        "findings": [
            {
                "kind": "REMOVED_ASSERTION_REPLACED_BY_STRONGER_ONE",
                "file": "experiments/persistent_local_index/tests/test_indexer.py",
                "commit": "a5037739",
                "removed": 'assert _fl2d1_snapshot(Path.cwd()) == before_cwd, "artifact in the CWD"',
                "added": 'cwd_created = sorted(_fl2d1_cwd_snapshot(Path.cwd()) - before_cwd) ; assert cwd_created == [], f"escaping id {label!r} created {cwd_created} in the CWD"',
                "additional_change": "the node now mkdirs tmp_path/'private-cwd' and monkeypatch.chdir()s into it before snapshotting the CWD",
                "assessment": "NOT a weakening. The replacement assertion is equality on the created-set with a failure message that NAMES the leaked paths (strictly better diagnostics); the CWD becomes a child of tmp_path, which the UNCHANGED unfiltered tmp_path assertion also covers; no form's pre-fix artifact lies in the repository tree (leak-surface analysis); the mutation experiment detects 11/12 forms identically under the old and the new design; the previously added volatile-part filter {.git,.worktrees,__pycache__,.pytest_cache} is now a no-op inside the empty private CWD and is NOT load-bearing.",
            },
            {
                "kind": "SECONDARY_RANGE_BB764968..7255E14C__PYTEST_RAISES_MATCH_WIDENED",
                "file": "experiments/persistent_local_index/tests/test_storage.py",
                "removed": 'with pytest.raises(ValueError, match="GENERATION_ROOT_ESCAPES_GENERATIONS_DIR"):',
                "added": 'with pytest.raises(ValueError, match="GENERATION_ID_|GENERATION_ROOT_ESCAPES_GENERATIONS_DIR"):',
                "assessment": "Secondary range (the earlier FL2-D1/D2 repair), outside the mandated range. The match alternation is nominally wider but still requires a typed escape token from the shared validator vocabulary, and the strict per-form EXACT-TOKEN assertions live in the other layers. 472 added / 2 removed test lines, 0 removed asserts, 0 removed test functions, 0 added skips/xfails in that range. Benign; recorded for completeness.",
            },
        ],
        "no_added_skips_or_xfails": True,
        "no_removed_test_functions": True,
        "no_widened_raises_in_the_mandated_range": True,
        "no_loosened_tolerances": True,
    },
    "tracked_tree_unmodified": True,
    "tracked_tree_status_at_finish": {
        "command": "git status --porcelain -uno",
        "output": "",
        "head": "a50377394b79f3246e2494cf653e72bd6ecf5071",
        "note": "clean at finish. During the lane the root made an AUTHORIZED edit to experiments/persistent_local_index/tests/test_indexer.py (uncommitted at 19:59:21Z, later committed as a5037739); this lane reported it immediately, did NOT revert it, and wrote nothing inside the repository except its own lane directory.",
        "mid_lane_evidence": {
            "head_blob_at_670388d3": "011396f725c25abec3ace14e0385dcb339d9fb17",
            "worktree_blob_at_20:01Z": "f8735373c6bf5d859a593becf5dc76e2a4c65b81",
            "now_committed_blob": "92bdce0c89e4032c9011ba7c8a848141a8d6f8ff",
        },
        "this_lane_untracked_additions": [
            ".orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b/ (report.json, notes.md, logs/, probes/)"
        ],
    },
    "confidence": "HIGH",
    "blockers": [],
    "probe_scripts": [
        "probes/probe_all.py", "probes/probe_prelock.py", "probes/probe_race.py",
        "probes/race_writer.py", "probes/probe_extra.py", "probes/probe_case_alias.py",
        "probes/probe_descendant_tree.py", "probes/probe_cwd_churn.py",
        "probes/cwd_delta_plugin.py", "probes/probe_leak_surface.py",
        "probes/probe_mutation.sh", "probes/sweep.py", "probes/run_regression.sh",
    ],
    "cases": CASES,
    "reproduce": [
        "cd /Users/yusuf/Repos/video-intelligence-pipeline",
        "PYTHONPATH=src:experiments .venv/bin/python .orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b/probes/probe_all.py 1   # 46 probes, 3 DEFECT (e11), 43 HOLDS",
        "PYTHONPATH=src:experiments .venv/bin/python .orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b/probes/probe_prelock.py 1   # 9 probes, 0 defects",
        "PYTHONPATH=src:experiments .venv/bin/python .orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b/probes/probe_race.py 1   # deterministic race -> SCOPE_LIMITATION",
        "bash .orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b/probes/probe_mutation.sh",
        "PYTHONPATH=src:experiments .venv/bin/python .orchestration/software-architecture-completion-20260925-v1/goals/root-l/lanes/falsify-l2r6b/probes/sweep.py 07f0f16b..HEAD",
    ],
}

target = LANE / "report.json"
target.write_text(json.dumps(report, indent=1, sort_keys=False), encoding="utf-8")
print("wrote", target, len(json.dumps(report)), "bytes")
print("cases:", len(CASES), "probes:",
      sum(len(c["probes"]) for c in CASES))
