# Lane W6-fr08-runmanifest

## 1. Lane identity

| Field | Value |
| --- | --- |
| RUN ID | `run-20260914-gate3-selected-implementation-v1` |
| LANE ID | `W6-fr08-runmanifest` |
| KIND | **GREEN** |
| FR | FR-08 (MAJOR) — run-manifest identity, digest inventory, persistence/staging |
| EXACT BASE SHA | `f6b4df2638273bcf10140551573fd90b5110b0b9` (RED freeze) |
| BRANCH | `green/W6-fr08-runmanifest` |
| WORKTREE | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/W6-fr08-runmanifest` |
| HEAD SHA after commit | `ffac4cbfd04033d84c73c558bad8dc49c9760737` (implementation + this memo). A following docs-only commit appends the post-commit static-check evidence; the final lane head is reported in the chat handoff and verified by the root with `git rev-parse green/W6-fr08-runmanifest`. |
| Write mode | GREEN. Writable paths only: `src/gate3/runmanifest.py`, `scripts/run-gate3-suite.sh`, this memo. No network, no nested delegation. |

## 2. Scope and question answered

Implement the minimal production behaviour that makes the integrated FR-08 RED module
(`tests/gate3/test_fr08_run_manifest.py`, 15 tests) green without weakening any assertion:
unique per-execution attempt identity separate from a caller-stable idempotency key; a complete
recursive load-bearing digest inventory with caller digests recompute-verified; atomic
persistence with a persisted-bytes digest; and durable evidence staging that the authoritative
runner actually consumes. The runner's machinery (module execution, failure accounting, exit
code) is preserved and not weakened.

I did **not**: edit any test module; edit `schemas/gate3/run_manifest.json` (W1-owned — no
schema field was needed, see §5.7); edit `src/gate3/receipt.py` (FR-07) or `src/gate3/lease.py`
(W7/FR-09); create `src/gate3_challenger_b/**`; port B's report-level independence logic; run the
network; or spawn subagents. I did not remove or skip a single module from the runner.

## 3. Authority read

Read at base SHA `f6b4df2`:

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` §1–§7
   (§2 absolute rules, §5 GREEN requirements, §6 memo format).
2. `tests/gate3/test_fr08_run_manifest.py` (whole file, incl. the docstring
   `INTERFACE_ASSUMED` list 1–4) + `docs/agent-runs/.../lanes/R08-fr08-run-manifest.md`
   (proven-failure detail; §6.1 R1–R13, §6.2 positive controls, §9 script-side items).
3. `docs/agent-runs/.../lanes/L06-runmanifest-resource.md` §4.1–4.3, §8 (DIRECT primitive provenance).
4. `docs/agent-runs/.../root/R-02-cross-fr-rulings.md` §R-02.a (runner is single-writer; FR-08
   lands first, FR-09 branches after) and §R-02.e (B harvested as verbatim function-level
   primitives into A's files; `gate3_challenger_b/**` forbidden).
5. `docs/agent-runs/.../lanes/L11-candidate-b-extraction.md` §5 D1/D2 — the verbatim
   Candidate-B `persist_run_manifest` and `durable_artifact_paths` bodies.
6. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4 FR-08, §5 matrix, §6, §8.
7. `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`, `schemas/gate3/AGENTS.md`.

**FR-08 binding acceptance — VERBATIM (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:96-100`):**

> ### FR-08 — Run-manifest identity, digest inventory, persistence/staging
> **Severity:** MAJOR
> **Required result:** unique attempt identity, separate idempotency, complete load-bearing
> digest inventory, atomic persistence and durable evidence staging.
> **Acceptance:** repeated runs have distinct attempts; any load-bearing mutation changes/fails
> inventory; fresh process recomputes persisted manifest and resolves artifacts.

**Contract §5 DIRECT rows — VERBATIM (`:158-159`):**

> | atomic run-manifest persistence | DIRECT | add digest-recompute coverage |
> | durable-artifact-path helper | DIRECT | evidence only after authoritative runner consumes it |

**R-02.a — VERBATIM (`R-02-cross-fr-rulings.md:28-30`):**

> **`scripts/run-gate3-suite.sh` is a single-writer, root-serialized artifact within P3.** FR-08
> lands first; FR-09 branches from the SHA that already contains FR-08's runner changes. Two
> writers must never hold that file simultaneously.

**R-02.e — VERBATIM (`:136-138`):**

> - B's `persist_run_manifest` and `durable_artifact_paths` (`src/gate3_challenger_b/runmanifest.py`
>   @ `5a983d14`) are **DIRECT** adoptions into `src/gate3/runmanifest.py`, with digest-recompute
>   coverage added (DIRECT is granted as a primitive, not as trust).

## 4. Observed facts

Every command below was run from the lane worktree unless stated. `docs/gate3/**` is generated
output and was removed before clean comparisons.

- **RED-before (in-place, pre-edit).**
  `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr08_run_manifest` →
  `Ran 15 tests in 0.030s` / `FAILED (failures=13)`; every failure a `FAIL` assertion, none an
  import/typo error. Reconfirmed on a pristine base tree extracted with
  `git archive HEAD | tar -x -C /tmp/w6-base` → `FAILED (failures=13)`.
- **GREEN-after.** `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr08_run_manifest` →
  `Ran 15 tests in 0.132s` / `OK`.
- **Full suite, identical trees.** Base tree (`/tmp/w6-base`, no `docs/gate3`):
  `Ran 317 tests in 0.770s` / `FAILED (failures=191, errors=4, skipped=1)`. Head tree (worktree,
  `docs/gate3` removed): `Ran 317 tests in 0.918s` / `FAILED (failures=178, errors=4, skipped=1)`.
  Set-difference of `FAIL:`/`ERROR:` test ids:
  `comm -23 base head` → exactly the 13 FR-08 tests R1–R13; `comm -13 base head` → **empty**
  (zero regressions, error count unchanged at 4).
- Remaining failing modules after GREEN (14, all other FRs' RED modules):
  `test_fr01_source_authority`, `test_fr02_presentation_ordinal`, `test_fr03_tail_state`,
  `test_fr04_mapping_authority`, `test_fr05_ingress_constrained`, `test_fr06_verifier_attestation`,
  `test_fr07_receipt_claimability`, `test_fr09_resource_recovery`, `test_fr10_appendix_a_conformance`,
  `test_fr11_plan_chain`, `test_fr12_match_comparability`, `test_fr13_no_overlap_invariant`,
  `test_fr14_technical_qc_coverage`, `test_fr15_full_chain`.
- **Runner baseline (pre-edit).** `bash scripts/run-gate3-suite.sh` → exit `1`;
  `modules_executed 53`, `modules_expected 53`, `failure_entries 15` (the 15 FR modules incl.
  `test_fr08_run_manifest`); manifest written **twice** (`docs/gate3/run-manifest.json` and
  `docs/gate3/evidence/run-manifest.json`) by plain `write_text`;
  `attempt_id == idempotency_key == 'sandbox-linux'`; `output_artifact_digests` = 98 top-level
  entries, `scripts/` covered = `[]`, `fixtures` covered = `[]`.
- **Runner after GREEN.** `bash scripts/run-gate3-suite.sh` → exit `1`;
  `modules_executed 53`, `modules_expected 53`, `failure_entries 14` (FR-08 absent; the 14 modules
  listed above); single authoritative manifest `docs/gate3/run-manifest.json`
  (sha256 `f66cd8aec0cf939bb96adf89b4ce822e2e8c2f84270f3572cacb1878ea813992` for that attempt);
  `attempt_id = attempt-20260914T220648Z-64392-e5b855b5b54d99f0`,
  `idempotency_key = gate3-synthetic-implementation-suite`;
  `output_artifact_digests` = 110 entries including all 9 `scripts/*` and both
  `tests/gate3/fixtures/{__init__.py,catalog.json}`.
- **Atomicity — os.replace-boundary injection (`/tmp/w6_fr08_probe.py`, fresh interpreter).**
  A prior valid manifest was seeded, `os.replace` patched to raise `OSError`, then
  `build_run_manifest(out_dir=...)` called:
  `{"crashed": true, "final_path_parses": true, "final_path_equals_prior": true, "temp_residue": []}`.
  The RED module's own injection (patch `pathlib.Path.write_text` to truncate + write half + raise)
  is exercised by `test_torn_write_leaves_no_unparseable_manifest_at_final_path`, which passes.
- **Fresh-process read-back (`/tmp/w6_fr08_probe.py`).** `persist_run_manifest` return digest vs a
  separate `python3 -c` interpreter re-reading the file:
  `{"returncode": 0, "digest_matches_persist_return": true, "manifest_matches": true}`.
  The runner performs the same check itself; `docs/gate3/evidence/staging-set.json` records
  `"fresh_process_readback": {"digest": "f66cd8…3992", "ok": true, "resource_evidence_ref": true, "staged": [true, true]}`.
- **Staging set actually consumed by the runner:**
  `["docs/gate3/run-manifest.json", "docs/gate3/evidence/lease-evidence.json"]`.
  `durable_artifact_paths` is called with the candidate set
  `docs/gate3/evidence/{lease-evidence,verification-report,container-measurement,discriminating-vfr-report,receipt}.json`
  plus `docs/gate3/implementation-receipt.md`, filtered to files that exist at close. Only
  `lease-evidence.json` exists at this base; the other four are produced by FR-06/FR-07/FR-15
  GREEN waves and will be staged automatically once present.
- **Schema.** The persisted manifest validates against the **unchanged**
  `schemas/gate3/run_manifest.json` (`gate3.schema_subset.validate` → `[]` errors); its 12 keys
  are exactly Appendix A.12's twelve. `git status --short` → `?? docs/gate3/` (generated output
  remains untracked, as required).
- **Static checks.**
  `PYTHONPATH=src python3 docs/agent-runs/.../root/checks/gate3_static_checks.py --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check scope,blob,inventory`
  → `[scope] PASS`, `[blob] PASS`, `[inventory] PASS`, `OVERALL: PASS` (exit 0).
  Re-run after commit `ffac4cb` (head `ffac4cb…`, `changed_paths=3`, `integrated paths checked: 3`):
  `[scope] PASS`, `[blob] PASS` (`CANONICAL_CONTRACTS.md` blob
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` MATCH), `[inventory] PASS`
  (recursive 103 vs top-level-glob 98 entries; the omitted 5 are exactly
  `scripts/{run-gate3-suite.sh,make-gate3-receipt.py,verify-gate3.py}` and
  `tests/gate3/fixtures/{__init__.py,catalog.json}`), `OVERALL: PASS`, exit 0.
  `git status --short` after commit → `?? docs/gate3/` only (generated output stays untracked).

## 5. Analysis (per requirement, OBSERVED vs INFER)

1. **Unique attempt identity, separate idempotency.** OBSERVED pre-fix: `attempt_id=None` passed
   through as `null`; two runs byte-identical. OBSERVED post-fix:
   `build_run_manifest(attempt_id=None)` returns a generated
   `attempt-<utc>-<pid>-<16 hex>` and two successive calls differ; an explicit string is honoured
   verbatim; `idempotency_key` survives verbatim and can be changed independently. Implementation:
   `generate_attempt_id()` (time + pid + `secrets.token_hex(8)`), `attempt_id=None` default.
2. **Complete recursive load-bearing inventory.** OBSERVED pre-fix: runner globbed
   `Path.glob('*')` over three top-level dirs (98 entries; no `scripts/**`, no
   `tests/gate3/fixtures/**`). Post-fix: `load_bearing_files(root)` walks
   `src/gate3/**`, `tests/gate3/**`, `schemas/gate3/**`, `scripts/**` recursively (excluding
   `__pycache__`/`*.pyc`, which are not load-bearing deterministic bytes), and
   `build_run_manifest` always completes the inventory from that surface resolved against the
   process working directory. The real persisted manifest now covers all 9 `scripts/*` and both
   fixture files; the synthetic-tree tests cover a nested `src/gate3/nested/deep_module.py`.
   Byte mutation changes the entry (`test_load_bearing_byte_mutation_changes_inventory`).
3. **Caller-forged digests not accepted verbatim.** OBSERVED pre-fix: `output_artifact_digests`
   copied verbatim. Post-fix: `reconcile_output_artifact_digests` recomputes `sha256` for every
   declared path that resolves to a real file, rewrites the entry to the recomputed digest, and
   records a `DIGEST_MISMATCH` failure naming declared vs recomputed. Entries for unresolvable
   paths are dropped with a `DIGEST_UNVERIFIABLE` failure (fail-closed); malformed entries with
   `DIGEST_MALFORMED`. INFER (flagged): dropping rather than retaining an unverifiable digest is
   the more conservative reading of "not accepted verbatim"; the RED module only constrains the
   real-file case.
4. **Atomic persistence + fresh-process read-back.** `persist_run_manifest` is Candidate-B's body
   essentially verbatim (`tempfile.mkstemp` in the destination dir → `os.fdopen(...,"wb")` →
   `flush` → `os.fsync` → `os.replace`, temp unlinked on failure), returning
   `sha256(target.read_bytes())`; `build_run_manifest(out_dir=...)` now writes **only** through it.
   The final path is therefore never truncated in place, and the runner no longer double-writes.
   Coverage added per the DIRECT constraint: returned digest == persisted bytes (R9), one-byte
   tamper changes the recomputed digest (R9), fresh interpreter re-parses and recomputes (R10).
5. **Durable evidence staging consumed by the runner.** `durable_artifact_paths` is Candidate-B's
   body verbatim (manifest first, deduplicated by string). The runner now builds the real staging
   set from the persisted evidence paths, persists `docs/gate3/evidence/staging-set.json`
   (staging list + per-path digests + `run_manifest_sha256` + `fresh_process_readback`), includes
   the staged artifact digests in `output_artifact_digests`, and runs an independent fresh-process
   read-back of the manifest and every staged path. INFER: this is what turns the helper's string
   set into authority per the §5 constraint "evidence only after authoritative runner consumes it".
6. **Runner machinery preserved.** Module enumeration, phase A/B/C execution, timeout/wall-clock/
   disk/concurrency failure recording and `sys.exit(1 if fails else 0)` are unchanged. Only the
   identity/inventory/persistence/staging hunks changed, which is the R-02.a FR-08 ownership slice;
   the FR-09 timing/lease hunks remain untouched and FR-09's RED module is still red by design.
7. **Schema.** OBSERVED: no new manifest property was needed. `attempt_id` is already a required
   string; the inventory reuses `output_artifact_digests`; `resource_evidence_ref`,
   `declared_determinism_scope` and `NOT_OBSERVED` already exist. The digest of the manifest is
   returned as a value / recorded in the sidecar staging record, never inside the manifest, so
   `additionalProperties: false` is not violated. **No schema change raised to the root.**

## 6. Deliverable detail

**Changes (2 files, both lane-owned):**

1. `src/gate3/runmanifest.py` — added `LOAD_BEARING_SURFACES`, `load_bearing_files`,
   `load_bearing_digests`, `generate_attempt_id`, `reconcile_output_artifact_digests`,
   `persist_run_manifest` (DIRECT), `durable_artifact_paths` (DIRECT); `build_run_manifest`
   gains `attempt_id=None` generation, inventory completion + recompute verification, and atomic
   persistence through `persist_run_manifest`. Public field set and the 12-key manifest shape are
   unchanged.
2. `scripts/run-gate3-suite.sh` — imports `load_bearing_digests` / `durable_artifact_paths` /
   `persist_run_manifest`; the top-level non-recursive glob is replaced by
   `load_bearing_digests(ROOT)`; `attempt_id='sandbox-linux'`/`idempotency_key='sandbox-linux'`
   are replaced by a generated per-execution attempt and the stable logical key
   `gate3-synthetic-implementation-suite`; the double `write_text` is replaced by a single
   `persist_run_manifest` to `docs/gate3/run-manifest.json`; the staging set is consumed and
   materialised as `docs/gate3/evidence/staging-set.json`; a fresh-process read-back verifies the
   persisted digest and resolves `resource_evidence_ref` plus every staged path, converting any
   failure into a `MANIFEST_READBACK_FAILED` failure entry before re-persisting.

**Test evidence.**

| Command | Before | After |
| --- | --- | --- |
| `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr08_run_manifest` | `Ran 15 tests … FAILED (failures=13)` | `Ran 15 tests … OK` |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` (no `docs/gate3`) | `Ran 317 tests … FAILED (failures=191, errors=4, skipped=1)` | `Ran 317 tests … FAILED (failures=178, errors=4, skipped=1)` (delta = exactly the 13 FR-08 tests; 0 regressions) |
| `bash scripts/run-gate3-suite.sh` | exit 1; 53/53 modules; 15 failure entries; double non-atomic manifest write; 98-entry top-level inventory | exit 1; 53/53 modules; 14 failure entries (FR-08 absent); single atomic manifest; 110-entry recursive inventory |

The 14 runner failure entries are the other FRs' RED modules (§4 list); no module was weakened,
skipped or removed to change the exit code, and exit 1 is the correct, expected state until those
GREEN waves land.

## 7. Owned paths actually changed

- `src/gate3/runmanifest.py` (modified)
- `scripts/run-gate3-suite.sh` (modified)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/W6-fr08-runmanifest.md` (created)

No other path was written. `docs/gate3/**` is untracked generated output and was not committed.
Scratch probes live only in `/tmp`. `schemas/gate3/**`, `src/gate3/receipt.py`, `src/gate3/lease.py`
and every test module are untouched.

## 8. Candidate-B mapping

Contract §5 matrix, applied as primitives only (R-02.e; DIRECT is granted as a primitive, not as
trust). No `src/gate3_challenger_b/**` path was created or imported, and B's report-level
independence logic was not ported.

| Contribution | Category | Where it landed | Added coverage / adaptation delta |
| --- | --- | --- | --- |
| atomic run-manifest persistence | **DIRECT** | `src/gate3/runmanifest.py::persist_run_manifest` (B `runmanifest.py:11-29` @ `5a983d14`, near-verbatim) | digest-recompute coverage: return == `sha256(persisted bytes)`, one-byte tamper changes it, fresh-process recompute; called by `build_run_manifest(out_dir=...)` and by the runner instead of `write_text` |
| durable-artifact-path helper | **DIRECT** | `src/gate3/runmanifest.py::durable_artifact_paths` (B `runmanifest.py:32-42`, verbatim) | "evidence only after authoritative runner consumes it": the runner builds the real staging set from persisted A evidence paths, materialises `staging-set.json` with digests, includes staged digests in the inventory, and proves fresh-process resolvability |
| complete recursive digest inventory | **not Candidate-B** | `load_bearing_digests` / `reconcile_output_artifact_digests` | FR-08's own required result |
| B report-level verifier independence logic | REJECT | not ported | — |
| B2 parallel authority / B M-8 validator | REJECT | not ported | — |

## 9. Risks / NOT_OBSERVED

- `NOT_OBSERVED`: no real-media, provider, model or production path was exercised; all fixtures
  are synthetic and local. No network was used.
- `NOT_OBSERVED`: `docs/gate3/evidence/{verification-report,container-measurement,discriminating-vfr-report,receipt}.json`
  do not exist at this base, so the runner's live staging set is only
  `[run-manifest.json, lease-evidence.json]`. Their presence in the script is static; the set will
  grow without a script change once FR-06/FR-07/FR-15 materialise them. Recorded, not assumed.
- `NOT_OBSERVED`: FR-09's runner hunks are untouched and `test_fr09_resource_recovery` remains red
  (its `test_runner_keeps_final_phase_inside_authoritative_close` failure text still cites
  "run-gate3-suite.sh:26 closes while phase C runs at :30"). W7 must branch from this lane's SHA
  per R-02.a.
- INFER (flagged) risk: a declared digest for a **non-existent** path is dropped and recorded as
  `DIGEST_UNVERIFIABLE` rather than preserved verbatim. The RED module does not constrain that
  case; the choice is fail-closed.
- RISK: because attempt identity is unique per execution, the persisted manifest digest differs on
  every run **by design**. FR-07 must bind receipts to a specific persisted attempt digest rather
  than to a constant.
- RISK: the runner hashes the full load-bearing surface (plus staged evidence) twice per run
  (`load_bearing_digests` then `build_run_manifest` recompute-verification). Measured cost is
  negligible on this tree; it is the price of "DIRECT as a primitive, not as trust".
- The pre-existing untracked `docs/gate3/**` generated output is intentionally left uncommitted.

## 10. Handoff

- **Status:** GREEN complete. FR-08 RED module 15/15 green; zero regressions across the 317-test
  suite; runner machinery preserved with exit 1 and 14 remaining failure entries owned by other FRs.
- **Verdict:** FR-08 GREEN implemented against the frozen RED, within the assigned two-file scope,
  with both Candidate-B DIRECT primitives adopted and the two §5 constraints covered.
- **Blockers:** none.
- **Recommended next action:** root verifies this memo/commit, then sequences FR-09 (W7) from the
  resulting SHA (R-02.a) and FR-10's trailing schema sync (no FR-08 schema delta is owed).
