# LANE K — DEAD / DUPLICATE / OBSOLETE PATHS

LANE_ID
`LANE_K_DEAD_DUPLICATE_PATHS`

SUBJECT_SHA
`458960a855800ff915a7ab26f7f511f6dcfbf557` (verified: `git rev-parse HEAD` in worktree root-o returns exactly this)
Review-only. Fresh context: Roots I–N not authored here; no success claim inherited.

REFS/BLOBS VERIFIED

| Input | Expected | Observed | Status |
|---|---|---|---|
| design blob | `bd82a8a878ff28771ff57f98ad617655869c1df7` | `git show 2527dfb9:docs/superpowers/specs/2026-09-25-software-architecture-torrent-completion-design.md \| git hash-object --stdin` → `bd82a8a878ff28771ff57f98ad617655869c1df7` | MATCH |
| Root-N handoff.json | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | `git ls-tree d9533a4f -- .../root-n/` → `e10effb716adb5b461cfccb492460fb7cc9ecdae` | MATCH |
| Root-N PROBLEMS.json | `65c70ff2f0442359561d2eb38002b0fc56450739` | `git ls-tree d9533a4f` → `65c70ff2f0442359561d2eb38002b0fc56450739` | MATCH |
| Root-N REPAIR_EVIDENCE.json | `ec2e1b4d194654b7b06342a4b68c115f056cdc39` | `git ls-tree d9533a4f` → `ec2e1b4d194654b7b06342a4b68c115f056cdc39` | MATCH |
| Root-N MERGE_CHECKPOINTS.json | `d7e6cd0af98a456aa2867f07cb8107549e420fd7` | `git ls-tree d9533a4f` → `d7e6cd0af98a456aa2867f07cb8107549e420fd7` | MATCH |
| Launcher | path-only in task; blob not pinned | `git hash-object` of `ceae63b3:.../ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md` → `3ae9bdac33b3c632fb9fd8d96bc3d9b79b678f8f` | RECORDED |
| Root-N Lane-D adjudication | `6bdc95c6860338930b83cde7d06d8193641f8534` | present only on `origin/planning/software-architecture-torrent-completion-v1`; `git rev-parse <ref>:docs/handoffs/.../ROOT_N_LANE_D_ADJUDICATION.md` → `6bdc95c6860338930b83cde7d06d8193641f8534` | MATCH |

Baseline note (correction to task preamble): canonical main in this checkout resolves to `10d496d723fcee601fe6e274e5325a3591fb74a9`, not `72c71b74…`. `72c71b74` **is an ancestor** of `10d496d7` (`git merge-base --is-ancestor 72c71b74 10d496d7` → exit 0), and `10d496d7` is the Root-L durable head recorded in the Root-N handoff (`frozen_builder_inputs.L.durable_head`). `72c71b74` was used as the comparison baseline for regression attribution below, which is the stricter choice.

Evidence blob hashes for the subject modules:
- `src/gate3/receipt.py` = `ff7cd08fbf11a1e62087bfc0424fdefc9b2a752e`
- `src/gate3/functional_prototype.py` = `0b26b66064002a2110498540c95fb544c33bbf6c`
- `src/gate3/relations.py` = `9d9f9c87f0d1da5bf837664c270f612157ffcc48`

COMMANDS / STATIC EVIDENCE
All commands run from `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o`.
Python: `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (3.14.x, non-Gate-0).
Scratch scripts live under `/tmp/root-o-lane-k/` (per hard rule 2). No repo file other than this memo was written (`git status --porcelain` → only `?? .orchestration/software-architecture-completion-20260925-v1/goals/root-o/`).

1. Reachability proof for the advisory flag — AST call-site census over the whole tree (`/tmp/root-o-lane-k/ast_callsites.py`):
```
$ PYTHONPATH=src:experiments .venv/bin/python /tmp/root-o-lane-k/ast_callsites.py
"scanned_py_files": 292
build_receipt call sites in src/ : src/gate3/functional_prototype.py:867, src/vip_fvs/coordinator.py:614
build_receipt call sites in scripts/ : (none)
"star_unpack": [] at BOTH product call sites
```
Neither product site passes `subject_authority_advisory`; no product site uses `**` unpacking, so the flag cannot be injected indirectly. `authoritative_subject_errors` (the public primitive that also takes `advisory=`) has **zero** callers in `src/`.

2. Empirical demotion proof (`/tmp/root-o-lane-k/advisory_probe.py`):
```
$ PYTHONPATH=src .venv/bin/python /tmp/root-o-lane-k/advisory_probe.py
DIAGNOSIS: {"axes": ["SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"], "present": true, "primitive_bound": false}
VERDICT advisory=False: {"absent": false, "present_invalid": true,  "gating": ["SUBJECT_AUTHORITY_INVALID","SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"], "advisory": []}
VERDICT advisory=True:  {"absent": false, "present_invalid": false, "gating": [], "advisory": ["SUBJECT_AUTHORITY_INVALID","SUBJECT_AUTHORITY_KIND_NOT_ADMITTED"]}
  public authoritative_subject_errors(advisory=False) = ['SUBJECT_AUTHORITY_INVALID', 'SUBJECT_AUTHORITY_KIND_NOT_ADMITTED']
  public authoritative_subject_errors(advisory=True) = []
advisory=True: gate SUBJECT_AUTHORITY_NOT_BOUND passes=True; gate SUBJECT_AUTHORITY_INVALID passes=True; subject_authority_errors=[]
```

3. The suite certifies the demotion (targeted, `-p no:cacheprovider`, no whole-tree run):
```
$ PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest \
    --import-mode=importlib tests/gate3/test_aprime_composition_falsification.py -k advisory -q -p no:cacheprovider
7 passed, 91 deselected in 0.43s
```

4. Target (b) lock + dead-shim lock:
```
$ PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest --import-mode=importlib \
    "tests/gate3/test_receipt_honest_path_preservation.py::test_functional_prototype_receipt_call_stays_diagnostic_only" \
    "tests/vip_fvs/adversarial/test_preview_receipt_adversarial.py::test_v4_strict_artifact_digests_is_present_dead_and_non_relaxing" \
    -q -p no:cacheprovider
2 passed in 0.08s
```

5. Missing-path census (`/tmp/root-o-lane-k/pathrefs.py` — extracts backticked in-repo paths from `src/**`, `tests/**` docstrings/comments and tests existence at the candidate):
```
total_in_repo_path_refs=116  missing=42
MISSING scripts/run-gate3-suite.sh   <- src/gate3/receipt.py:428
MISSING scripts/run-gate3-suite.sh   <- src/gate3/receipt.py:461
MISSING scripts/run-gate3-suite.sh   <- src/gate3/receipt.py:550
MISSING scripts/run-gate3-suite.sh   <- src/gate3/functional_prototype.py:9
MISSING scripts/verify-gate3.py      <- src/gate3/functional_prototype.py:10
MISSING scripts/make-gate3-receipt.py<- src/gate3/functional_prototype.py:10
MISSING scripts/run-gate3-suite.sh   <- src/gate3/functional_prototype.py:506
MISSING scripts/run-gate3-suite.sh   <- src/gate3/functional_prototype.py:828
(remaining 34 are prose/directory tokens such as `src/gate0`, `tests/gate2/`, `src/src/...`, not file citations)
```
`git ls-tree -r --name-only 458960a8 | grep -E "run-gate3|verify-gate3|make-gate3"` → empty. `scripts/` at the candidate contains only `bootstrap-references.py build-reference-pack.py gate0-run.sh reference-sources.json verify-gate0.py verify-workspace.sh`. Same three scripts exist only on the never-merged branch tip `b8af3378` (`git merge-base --is-ancestor b8af3378 72c71b74` → non-zero, i.e. NOT an ancestor of main).

6. Orphan-module census (`/tmp/root-o-lane-k/orphans.py` — AST import graph over 292 non-vendor `.py` files):
```
ORPHAN-MODULE gate3.attestation          src/gate3/attestation.py
ORPHAN-MODULE gate3.prerevision          src/gate3/prerevision.py
ORPHAN-MODULE gate3.presentation         src/gate3/presentation.py
ORPHAN-MODULE gate3.refinement_request   src/gate3/refinement_request.py
ORPHAN-MODULE gate3.relations            src/gate3/relations.py
```
`git grep -n "determine_relations" 458960a8 --` (excluding `.orchestration`) returns **exactly one** line: the definition at `src/gate3/relations.py:185`. No src, scripts, or test caller anywhere.

7. Regression attribution (candidate vs canonical main):
```
IDENTICAL  src/gate3/relations.py            9d9f9c87f0d1da5bf837664c270f612157ffcc48
IDENTICAL  src/gate3/attestation.py          54c32cd7a42f00ac5667daa55e1bd4fc002e8bd8
IDENTICAL  src/gate3/prerevision.py          f521300fb890c59070fa030b617e8a7c7cfd70b8
IDENTICAL  src/gate3/presentation.py         0ffe41840cead9fc7f5fa5726e141943dc8c4d42
IDENTICAL  src/gate3/refinement_request.py   eb0854b0f4c3e8eeb2c7472869ea253d5e61163e
IDENTICAL  src/vip_fvs/pilot_report.py       fd7d27e14c315327d9232b338d24f0ac8f69d158
DIFFERS    src/gate3/receipt.py              main=e009a25a49aed071c45be37f2e72b1b2a4af42e1 cand=ff7cd08fbf11a1e62087bfc0424fdefc9b2a752e
DIFFERS    src/gate3/functional_prototype.py main=ae2d27df265c0d90aeac4298334cf123e898b97f cand=0b26b66064002a2110498540c95fb544c33bbf6c
```

STATIC EVIDENCE

Two divergent receipt shapes claim one schema identity (`src/vip_fvs/coordinator.py`):
- `FunctionalVerticalSliceServices.run` → `coordinator.py:381-385`: `{"schema": "vip_fvs.receipt.v1", "manifest_digest", "manifest_ref", "verification", "qc", "export_eligible", "failures", "all_checks_passed", "scope"}`. Carries **no** `gate3_receipt`, **no** `gate3_claimability_status`, **no** `gate3_non_claimability_reason`, **no** `receipt_status`, **no** `local_slice_status`.
- `SyntheticVerticalSliceServices.run` → `coordinator.py:646-659`: same `"schema": "vip_fvs.receipt.v1"`, but carries `gate3_receipt`, `gate3_claimability_status`, `gate3_non_claimability_reason`, `receipt_status`, `local_slice_status`, `NOT_OBSERVED`.
- Selection is a mutable module global: `_services` (`coordinator.py:669`), written only by `configure_services` (`:670-673`), read at `:732-743`. In-repo product code calls `configure_services` exactly once, at `:736`, and only with `SyntheticVerticalSliceServices()`.
- No schema document: `git ls-tree -r --name-only 458960a8 -- schemas/vip_fvs/` → `human_decision.json`, `real_preview_receipt.v1.json`, `real_receipt.v1.json`, `review_bundle.json`. No `receipt.v1.json`.
- No validator and no consumer: `git grep -n "vip_fvs.receipt.v1" 458960a8 -- src/ scripts/` → only the two producer sites (`coordinator.py:381`, `coordinator.py:646`). Nothing in `src/` or `scripts/` reads either receipt back.
- `FunctionalVerticalSliceServices` is exported (`__all__`, `coordinator.py:751`) and used only by `tests/vip_fvs/unit/test_coordinator.py:77,90,99`, guarded by the autouse restore fixture `_restore_configured_services` (`test_coordinator.py:14-26`).

Default/fail-closed checks that came back SAFE (see REJECTED_FALSE_POSITIVES): `receipt.py:815-830` (advisory split), `repeat.py:266-267` (legacy digest equality), `contracts/validator.py:352-359` (legacy `(filenames, refs)` shape), `real_preview_verifier.py:215-226` (dead `strict_artifact_digests`).

FINDINGS

### K-1 — Owner-prohibited A-prime advisory bypass remains a public, selectable kwarg on the canonical receipt authority
`src/gate3/receipt.py:631` declares `SUBJECT_AUTHORITY_FROZEN_AXES=(SUBJECT_AUTHORITY_NOT_BOUND,SUBJECT_AUTHORITY_INTERVAL_MISMATCH)`. `src/gate3/receipt.py:815-830` moves every **non-frozen** per-cause axis to the advisory list when `advisory=True`; `:849` exposes that as the keyword-only public parameter `subject_authority_advisory=False`; `:904-910` feeds it into the verdict and assigns `subject_authority_errors` from the **gating** list only; `:929` computes `m3_would_be_claimable` from `blocked is None and not module_errs and not subject_authority_errors`.
Result (COMMANDS §2): a `MATCHED` support record — which `receipt.py:653-662` refuses by KIND ADMISSION on purpose — yields `subject_authority_errors == []` and both A-prime gates passing under `advisory=True`. The owner-accepted Root-N Lane-D ruling states `ADVISORY_BYPASS = PROHIBITED` (`ROOT_N_LANE_D_ADJUDICATION.md:119`, blob `6bdc95c6…` verified).
The suite **certifies** this demotion rather than preventing it: 7 advisory nodes pass (COMMANDS §3), and `tests/gate3/test_third_continuation_honest_path.py:866-878` pins `build_receipt`'s signature to *include* `subject_authority_advisory=False`, while `tests/gate3/test_receipt_binding_falsification.py:886-890` re-asserts its presence and `False` default. Removing the kwarg therefore requires a test change.
Compensating control that does exist: `tests/gate3/test_receipt_honest_path_preservation.py:288-308` statically forbids the **functional prototype** from mentioning `authoritative_subject_record` — but no lock forbids a caller from passing `subject_authority_advisory=True`.

### K-2 — Two divergent receipts share the unversioned-vocabulary schema identity `vip_fvs.receipt.v1`, with no schema document and no validator
See STATIC EVIDENCE. A consumer keyed on `schema == "vip_fvs.receipt.v1"` cannot tell the two apart, and the shape-A variant omits both `gate3_claimability_status` and `gate3_non_claimability_reason`; a consumer using `receipt.get("gate3_non_claimability_reason") is None` as its "claimable" test would read shape A as claimable. Shape A is produced only by a publicly exported service that no product path selects.

### K-3 — FR-12 comparability implementation is fully unreachable, and its silent "legacy" default is therefore unselectable — but the MATCHED coordinate-space assertion is declared-only
`src/gate3/relations.py:51-60` (`coordinate_space_key`) returns the constant `"legacy"` whenever a record declares none of `SPACE_KEYS`, and `:175-182` (`_licensing_proof`) returns that shared key when `ka == kb`, i.e. two metadata-absent records are treated as mutually comparable and can become `DUPLICATE`/`OVERLAP` (`:195-202`). This is exactly the "silent default wins" class. It is **unselectable**: `determine_relations` has no caller anywhere (COMMANDS §6).
Related asymmetry: `src/gate3/authority.py:179-181` includes `"coordinate_space_key"` in `_MATCHED_EVIDENCE_FIELDS`, while the live authority `src/gate3/evidence.py:6-7` omits it from `MATCH_EVIDENCE_REQUIRED_FIELDS`, and `src/gate3/evidence.py:22-54` (`matched_support_authority`) never rederives a coordinate space. So a MATCHED record's `coordinate_space_key` is an unrederived caller declaration in the live path, while the only module that would have rederived it is dead.

### K-4 — Live frozen Gate-3 modules cite three "authoritative" runner scripts that do not exist in any ref reachable from canonical main
`src/gate3/functional_prototype.py:9-11` calls `scripts/run-gate3-suite.sh`, `scripts/verify-gate3.py`, `scripts/make-gate3-receipt.py` "the supported executable surfaces"; `:506` and `:828` repeat the runner citation. `src/gate3/receipt.py:428,461,550` cite `scripts/run-gate3-suite.sh:49`/`:8` as "the runner's own invariant" and "the authoritative runner". None of the three paths exists at the candidate, at canonical main `72c71b74`, at the admin commit `bff7ed2a`, or at the launcher commit `ceae63b3`; they exist only at `b8af3378`, which is not an ancestor of main. The citations are byte-identical on main (`git grep -n "run-gate3-suite" 72c71b74 -- src/*` → same 4 sites), so this is inherited debt, not a Root I–N regression.

### K-5 — Five `src/gate3` modules have zero in-repo importers
`gate3.relations`, `gate3.attestation`, `gate3.prerevision`, `gate3.presentation`, `gate3.refinement_request` (COMMANDS §6). `resolve_prerevision` (`prerevision.py:21`) is likewise caller-less. All are byte-identical to canonical main (COMMANDS §7), so inherited, not regressed.

TWO HIGH-VALUE TARGETS — ADJUDICATION
- **(a) `subject_authority_advisory`**: the demotion is REAL and reproduced (COMMANDS §2), and it contradicts the owner-accepted `ADVISORY_BYPASS = PROHIBITED` ruling — but it is **NOT reachable from any product entrypoint** (CLI `run`/`prepare-real`/`resume-real`/`preview-real`/`multisource`, coordinator, vertical slice, preview). It is dead-but-publicly-selectable on the canonical authority, not a live conflicting authority. It is **not** a second authority implementation: there is exactly one `build_receipt` and one `_subject_authority_verdict`; advisory mode is a flag on that authority. **LOAD_BEARING = NO.**
- **(b) `functional_prototype.py`**: **confirmed diagnostic-only and nonclaimable.** Its single `build_receipt` call (`:867-877`) passes **no** authority keyword, so `authoritative_subject_record=None` → `_subject_authority_verdict` returns `gating=[SUBJECT_AUTHORITY_NOT_BOUND]` (`receipt.py:807-809`) → `SUBJECT_AUTHORITY_NOT_BOUND` is the first failing gate (`:916-917`) → `m3_would_be_claimable` is always `False`. It reimplements no receipt semantics (docstring `:16-20`; it imports the canonical module at `:649`). Its stdout `receipt_claimable` (`:1028`) is a **projection** of the canonical receipt's own field, not a second authority. No competing claimability producer was found: `src/vip_fvs/real_receipt.py` (`SCHEMA = "vip_fvs.real_receipt.v1"`) and `src/vip_fvs/real_preview_receipt.py` (`SCHEMA = "vip_fvs.real_preview_receipt.v1"`) each have their own schema file and each actively REFUSE Gate-3/M3/claimability vocabulary (`real_receipt.py:140-152`, `real_preview_receipt.py:24,30`). **NOT_A_FINDING.**

SEVERITY
- K-1: MATERIAL_NONBLOCKING
- K-2: MATERIAL_NONBLOCKING
- K-3: MATERIAL_NONBLOCKING
- K-4: MATERIAL_NONBLOCKING
- K-5: MATERIAL_NONBLOCKING
- Target (a): MATERIAL_NONBLOCKING
- Target (b): NOT_A_FINDING

LOAD_BEARING = NO
For every finding above. Justification per the critical judgement rule: none of K-1…K-5 is reachable or selectable in a real current-charter product path.
- K-1: 0 product call sites pass the flag; 0 `**`-unpacking; no env/config read in `receipt.py`; no CLI flag. Only an explicit out-of-repo caller could select it.
- K-2: the shape-A producer is selected only by an explicit `configure_services(FunctionalVerticalSliceServices(...))`; the sole in-repo product call to `configure_services` (`coordinator.py:736`) uses the canonical synthetic service, and no in-repo consumer reads the schema identity at all.
- K-3: `determine_relations` has zero callers in src, scripts, and tests.
- K-4: the cited paths are comments/docstrings; nothing executes them, and the real suite-completeness derivation is from the persisted run manifest (`receipt.py:877-879`).
- K-5: import-orphaned; nothing selects them.

AFFECTED_PATHS
- K-1: `src/gate3/receipt.py:631,793-830,849,904-910,929`; `tests/gate3/test_aprime_composition_falsification.py:1049-1105,1274`; `tests/gate3/test_receipt_binding_falsification.py:886-890`; `tests/gate3/test_third_continuation_honest_path.py:866-878`
- K-2: `src/vip_fvs/coordinator.py:381-385,646-659,669-673,732-743,751`; absent `schemas/vip_fvs/receipt.v1.json`
- K-3: `src/gate3/relations.py:51-60,175-202`; `src/gate3/authority.py:179-181,230-232`; `src/gate3/evidence.py:6-7,22-54`
- K-4: `src/gate3/receipt.py:428,461,550`; `src/gate3/functional_prototype.py:9-11,506,828`; absent `scripts/run-gate3-suite.sh`, `scripts/verify-gate3.py`, `scripts/make-gate3-receipt.py`
- K-5: `src/gate3/attestation.py`, `src/gate3/prerevision.py:21`, `src/gate3/presentation.py`, `src/gate3/refinement_request.py`, `src/gate3/relations.py`

REPRODUCTION
K-1: `PYTHONPATH=src .venv/bin/python /tmp/root-o-lane-k/advisory_probe.py` (full script inlined in COMMANDS §2 semantics; defines `record={"evidence_class":"MATCHED",...}`, `att={...}`, then calls `R._subject_authority_diagnosis`, `R._subject_authority_verdict(advisory=False|True)`, `R.authoritative_subject_errors(advisory=False|True)`, and prints the two derived gate booleans). Reachability: `PYTHONPATH=src:experiments .venv/bin/python /tmp/root-o-lane-k/ast_callsites.py`.
K-1 suite certification: `PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest --import-mode=importlib tests/gate3/test_aprime_composition_falsification.py -k advisory -q -p no:cacheprovider` → `7 passed, 91 deselected`.
K-2: `git grep -n "vip_fvs.receipt.v1" 458960a8 -- src/ scripts/`; `git ls-tree -r --name-only 458960a8 -- schemas/vip_fvs/`.
K-3/K-5: `PYTHONPATH=src .venv/bin/python /tmp/root-o-lane-k/orphans.py`; `git grep -n "determine_relations" 458960a8 --`.
K-4: `git ls-tree -r --name-only 458960a8 | grep -E "run-gate3|verify-gate3|make-gate3"` → empty; `git merge-base --is-ancestor b8af3378 72c71b74` → exit 1.
Target (b): `PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. .venv/bin/python -m pytest --import-mode=importlib tests/gate3/test_receipt_honest_path_preservation.py::test_functional_prototype_receipt_call_stays_diagnostic_only -q -p no:cacheprovider` → `1 passed`.

REJECTED_FALSE_POSITIVES
1. `src/gate0/repeat.py:254` "`frozen_input_digest_value` is accepted only for backward compatibility" — a legacy-input shim that is fail-closed: `:266-267` raises `ValueError` on any mismatch with the derived digest, and `RepeatObservation` re-derives independently (`:231-238`). A caller-authored digest cannot become measured identity. NOT_A_FINDING.
2. `src/gate0/contracts/validator.py:349` legacy `(filenames, refs)` shape — explicitly rejected: `:356-358` `_fail`s unless `refs` is a typed candidate mapping containing `"artifacts"`. NOT_A_FINDING.
3. `src/vip_fvs/real_preview_verifier.py:215,219` `strict_artifact_digests` — a genuinely dead compatibility parameter (0 uses in the function body; only `cli.py:64` passes `True`), but it is inert and fails SAFE: passing `False` cannot relax any check, since the historical `(strict_artifact_digests or _is_sha256(actual))` bypass no longer exists. Locked dead by two tests (`test_preview_receipt_adversarial.py:335-367`, `test_preview_qc_verifier_binding.py:202-210`). NOT_A_FINDING.
4. `src/vip_fvs/real_receipt.py` / `real_preview_receipt.py` as competing receipt authorities — separate schema identities, each backed by its own `schemas/vip_fvs/*.json`, each with an explicit forbidden-claim scan that rejects `gate3`/`m3`/`synthetic`/`production_eligible` vocabulary. NOT_A_FINDING.
5. `src/vip_fvs/pilot_report.py:36` "Legacy typed observation retained for callers of the original API" — the module has no `src/`, `scripts/`, or product caller (only `tests/vip_fvs/unit/test_pilot_report.py`), so the legacy surface is test-only. NOT_A_FINDING.
6. `prototypes/google-video-analyzer/` — AGENTS.md rule 16 declares it a deliberately preserved snapshot; not treated as a defect. NOT_A_FINDING.
7. Owning a second `build_receipt` — there is exactly one definition (`src/gate3/receipt.py:849`). The advisory flag is a mode on the single authority, not a duplicate authority. NOT_A_FINDING (as a duplicate-authority claim).

DEFERRED_ITEMS
- Full duplicate-ownership mapping for Gate-1 (`src/gate1/**`) and Gate-2 (`src/gate2/**`) was not completed. My orphan census reached those packages but I did not adjudicate their duplicate authority families; Lane E/G own those domains.
- Whole-tree pytest was deliberately not run (hard rule 5). Only targeted nodes were executed. I did not re-derive Root-N's suite counts.
- Subagent delegation is unavailable in this session (`subagent` → `Error: subagent depth 2 exceeds maxDepth 1`). The two planned independent breadth sweeps (duplicate authority; stale shims/obsolete paths) were therefore performed inline by me, so they are **not** independent of my own reasoning. Treated as a coverage limitation, not a verification pass.
- I did not verify whether `src/gate3/relations.py`'s FR-12 contract is required by the current charter; that is a Lane H / Root-O authority question. I report only the static fact that it is unreachable.
- Gate-0 sanctioned (Python 3.11.9) surfaces were not exercised; Lane D owns them.
- No real-archive, provider, or model execution was attempted (out of scope by hard rule 4).

LANE_DISPOSITION
`LANE_K_COMPLETE — NO LOAD_BEARING DEAD/DUPLICATE/OBSOLETE DEFECT FOUND`

Five MATERIAL_NONBLOCKING findings (K-1…K-5) and one NOT_A_FINDING adjudication for target (b). Target (a) is a reproduced, owner-prohibited-but-unreachable advisory bypass (MATERIAL_NONBLOCKING, LOAD_BEARING = NO). Seven candidate findings were rejected as false positives with fail-closed evidence. No finding in this lane requires mutation authority for the current charter, and none blocks `SOFTWARE_ARCHITECTURE_COMPLETE_FOR_CURRENT_CHARTER`; K-1 and K-2 are the two items I recommend the owner fold into a later authorized epoch, because both are enforce-by-convention rather than enforce-by-code.
