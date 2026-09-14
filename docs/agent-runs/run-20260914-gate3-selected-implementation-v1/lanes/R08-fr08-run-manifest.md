# Lane R08-fr08-run-manifest

## 1. Lane identity

- RUN ID: `run-20260914-gate3-selected-implementation-v1`
- LANE ID: `R08-fr08-run-manifest`
- KIND: **RED** (tests only)
- FR: FR-08 (MAJOR) — run-manifest identity, digest inventory, persistence/staging
- EXACT BASE SHA: `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` (verified via `git rev-parse HEAD`)
- BRANCH: `red/R08-fr08-run-manifest`
- WORKTREE: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R08-fr08-run-manifest`
- HEAD SHA after commit: assigned by the commit that adds this file; reported in the lane chat
  handoff (a file cannot contain the SHA of the commit that adds it). Parent verifies with
  `git rev-parse red/R08-fr08-run-manifest`.
- Write mode: RED. Only writable paths: this memo and
  `tests/gate3/test_fr08_run_manifest.py`. No production/schema/script edit; no network; no
  nested delegation.

## 2. Scope and question answered

Author the FR-08 RED module that is observed failing at the exact base SHA for the
authority-derived reasons: repeated runs must carry distinct attempt identity with separate,
stable idempotency identity; the persisted manifest must carry a complete recursive load-bearing
digest inventory that changes or fails on any load-bearing byte mutation and that recompute-verifies
caller-supplied digests; persistence must be atomic; and the durable evidence staging set must be
explicit, deduplicated, manifest-first and resolvable by a fresh process. I did **not** touch
production code, `scripts/run-gate3-suite.sh` (single-writer, R-02.a), or
`schemas/gate3/run_manifest.json` (FR-10-owned), and I authored **no** FR-09 tests.

## 3. Authority read

Read at base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (§1–§7;
   §2 absolute rules, §4 RED acceptance, §6 memo format).
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L06-runmanifest-resource.md`
   (§4.1–4.3 FR-08 observed facts, §5 G1–G5, §6 R-08-1..5 proven RED designs, §7 write
   collisions, §8 Candidate-B verbatim, §9 risks).
3. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4 FR-08, §5 matrix, §6 deps, §8.
4. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L11-candidate-b-extraction.md`
   §5 D1/D2 verbatim (read from the controller checkout at
   `git show disc/L11-candidate-b-extraction:...`; the file is not present in this worktree).
5. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-02-cross-fr-rulings.md`
   R-02.a, R-02.e, R-02.f; `root/R-03-fr10-sequencing-correction.md` R-03.1/R-03.2/R-03.4.
6. `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` §A.12 (lines 8106–8127)
   and §A.13 (lines 8129–8139), to pin the restored schema body.

**FR-08 binding acceptance — verbatim (contract `:96-100`, quoted at base SHA `1ef3d1c8`):**

> ### FR-08 — Run-manifest identity, digest inventory, persistence/staging
> **Severity:** MAJOR
> **Affected:** `runmanifest.py`, `scripts/run-gate3-suite.sh`, run-manifest schema/tests.
> **Required result:** unique attempt identity, separate idempotency, complete load-bearing
> digest inventory, atomic persistence and durable evidence staging.
> **Acceptance:** repeated runs have distinct attempts; any load-bearing mutation changes/fails
> inventory; fresh process recomputes persisted manifest and resolves artifacts.

**Contract §5 DIRECT rows — verbatim (`:158-159`):**

> | atomic run-manifest persistence | DIRECT | add digest-recompute coverage |
> | durable-artifact-path helper | DIRECT | evidence only after authoritative runner consumes it |

**R-02.a — verbatim (`R-02-cross-fr-rulings.md:28-30`):**

> **`scripts/run-gate3-suite.sh` is a single-writer, root-serialized artifact within P3.** FR-08
> lands first; FR-09 branches from the SHA that already contains FR-08's runner changes. Two
> writers must never hold that file simultaneously.

**R-03 — FR-10 restores Appendix A.12** (`R-03-fr10-sequencing-correction.md:35-46`): FR-10-FRONT
restores the twelve schema bodies verbatim from Appendix A.1–A.12. A.12
(`.../2026-09-13-gate3-editing-qc-implementation.md:8106-8127`) declares exactly
`run_id`, `attempt_id`, `idempotency_key`, `input_revision_refs`, `policy_decision_refs`,
`profile_config_digests`, `tool_runtime_observations`, `output_artifact_digests`, `failures`,
`resource_evidence_ref`, `declared_determinism_scope`, `NOT_OBSERVED`, with
`additionalProperties:false`. There is **no** new digest/staging property, so FR-08's inventory
must live in `output_artifact_digests` and its staging primitive must be a resolver/consumer
contract, not a new manifest field. This RED therefore never assumes a schema change.

## 4. Observed facts

All commands run at base SHA `1ef3d1c8` from the lane worktree.

- `src/gate3/runmanifest.py` is 8 lines. `:4` takes `attempt_id`/`idempotency_key` as caller
  keyword arguments; `:5` copies them verbatim; `:7`
  `(d/"run-manifest.json").write_text(json.dumps(m,...))` is a plain truncating write. No
  generator, clock, pid, nonce, digest recomputation, `tempfile.mkstemp`, `os.fsync` or
  `os.replace` appears in the file.
- `scripts/run-gate3-suite.sh:33` is a **top-level non-recursive** glob:
  `outputs=sorted(f'{p.as_posix()}:{sha(p)}' for d in ('src/gate3','tests/gate3','schemas/gate3') for p in pathlib.Path(d).glob('*') if p.is_file())`.
  `Path.glob('*')` excludes every `scripts/*` (incl. the runner itself and
  `scripts/make-gate3-receipt.py`), all `tests/gate3/fixtures/*` (incl. `catalog.json`), and all
  subdirectories of `src/gate3`, `tests/gate3`, `schemas/gate3`.
- `scripts/run-gate3-suite.sh:34` hard-codes `attempt_id='sandbox-linux'` **and**
  `idempotency_key='sandbox-linux'` — one constant for both identities. `:35` writes the same
  manifest a second time to `docs/gate3/run-manifest.json` with the same non-atomic helper.
- `schemas/gate3/run_manifest.json:3` is `"additionalProperties": false`; `:60-70` requires
  `run_id`/`attempt_id`/`idempotency_key` (+6 more). The file already equals Appendix A.12.
- No `persist_run_manifest`, `durable_artifact_paths`, or equivalent atomic-persistence/staging
  resolver exists under `src/gate3` (`grep -rn "persist_run_manifest\|durable_artifact_paths\|mkstemp\|os.replace" src/gate3 scripts` → 0 matches).
- `src/gate3/receipt.py:31,36` consume `verification-report.json`,
  `container-measurement.json`, `lease-evidence.json` and `discriminating-vfr-report.json`
  (`src/gate3/discriminating.py:8` `REPORT_NAME`); `scripts/make-gate3-receipt.py:15,19,21` also
  produces `receipt.json` and `docs/gate3/implementation-receipt.md`. Of these, the manifest names
  only `resource_evidence_ref` (`run-gate3-suite.sh:34`).

**Exact RED command and observed result:**

```
cd /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R08-fr08-run-manifest
PYTHONPATH=src python3 -m unittest tests.gate3.test_fr08_run_manifest -v
```

```
Ran 15 tests in 0.035s
FAILED (failures=13)
```

**Full-suite scope check:**

```
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 94 tests in 0.110s
FAILED (failures=13, skipped=1)
```

`grep -E "^(FAIL|ERROR): " ... | grep -v test_fr08_run_manifest | wc -l` → `0`: every one of the
13 failures is inside the new FR-08 module. The pre-existing 79-test surface is unchanged (the
discover baseline was `Ran 79 tests ... OK (skipped=1)` at the same SHA, observed before the new
module was added).

## 5. Analysis

1. **Identity (FR-08 "repeated runs have distinct attempts").** OBSERVED: `build_run_manifest`
   generates nothing; with `attempt_id=None` two successive runs both carry `attempt_id=null` and
   persist byte-identical manifests. INFER: the builder must own per-execution attempt
   generation, because the only caller (`run-gate3-suite.sh`) is single-writer/root-serialized and
   passes a hard-coded constant. The RED therefore drives `build_run_manifest` directly with
   `attempt_id=None`, which fails today with `AssertionError: unexpectedly None` rather than a
   `TypeError`, so the failure is behavioural and not a signature artefact.
2. **Separate idempotency.** OBSERVED: the two fields exist but the runner assigns the *same*
   constant to both. INFER: "separate" requires (a) attempt identity generated/independent,
   (b) `idempotency_key` preserved verbatim so a retry is recognisable as the same logical run.
   The RED asserts both, plus that an explicit attempt identity is still honoured (so a builder
   that ignores caller-supplied explicit attempts would be non-conforming).
3. **Complete inventory.** OBSERVED: `output_artifact_digests=[]` today yields `[]`, and the
   runner's glob cannot reach `scripts/**` or `tests/gate3/fixtures/**`. INFER: the manifest must
   always carry a complete inventory derived from the declared load-bearing surface, and a
   mutation of any covered byte must change it. The RED asserts coverage of a synthetic tree
   (including a nested `src/gate3/nested/` module and both `scripts/*`) and of the real repository
   (`scripts/run-gate3-suite.sh`, `scripts/make-gate3-receipt.py`,
   `tests/gate3/fixtures/catalog.json`, `src/gate3/runmanifest.py`,
   `schemas/gate3/run_manifest.json`). Entry form is the observed runner form
   `"<posix-relpath>:<sha256-hex>"`, so no schema field is required.
4. **Forged digests.** OBSERVED: `runmanifest.py:5` copies `output_artifact_digests` verbatim, so
   `src/gate3/runmanifest.py:000…0` survives. The RED asserts the forged entry is not present and
   that either the real recomputed digest appears or a failure is recorded (fail-closed accepted).
5. **Atomic persistence.** OBSERVED: `write_text` on the final path leaves unparseable bytes after
   a simulated torn write. The RED injects an OS-level partial write through
   `pathlib.Path.write_text` and requires that the final path either does not exist or parses, and
   that a previously persisted manifest is not damaged. A GREEN that writes a temp file (via any
   primitive) never touches the final path in the injected window, so the test discriminates
   correctly without mandating a specific implementation.
6. **Durable staging.** OBSERVED: no staging resolver exists and the manifest names only
   `resource_evidence_ref`. The RED asserts Candidate-B's `durable_artifact_paths` contract
   (explicit, deduplicated, manifest first, every path resolvable), a fresh-process resolution of
   every staged path plus `resource_evidence_ref`, and — per the §5 DIRECT constraint — that the
   authoritative runner actually consumes the helper and stages
   `verification-report.json`/`container-measurement.json`/discriminating report/`receipt.json`.
7. **Fresh-process recompute.** OBSERVED: the builder returns a dict and publishes no digest, and
   `persist_run_manifest` does not exist, so "fresh process recomputes persisted manifest" has no
   surface today. The RED asserts the DIRECT primitive returns a sha256 equal to the persisted
   bytes, that the digest changes when a byte is tampered, and that a fresh (non-`gate3`-importing)
   interpreter re-parses the file and recomputes the same digest.

## 6. Deliverable detail (RED designs and observed failures)

Module: `tests/gate3/test_fr08_run_manifest.py` — 15 tests; **13 RED**, **2 ALREADY_PASSES**.
Every failure below is `FAIL` (no `ERROR`), i.e. an assertion, not an import/typo/helper crash.

### 6.1 RED failures (observed at `1ef3d1c8`)

| # | Test | Synthetic input/setup | Assertion | Observed failure (verbatim, trimmed) |
| --- | --- | --- | --- | --- |
| R1 | `test_repeated_runs_have_distinct_attempts_with_stable_idempotency` | two `build_run_manifest(attempt_id=None, idempotency_key='logical-fr08-run', …)` calls | `assertIsNotNone(attempt_id)`, then `assertNotEqual(a.attempt_id, b.attempt_id)`, then `assertEqual(idempotency_key,'logical-fr08-run')` | `AssertionError: unexpectedly None : FR-08: build_run_manifest produced no attempt identity; unique attempt identity per execution is required and a caller-supplied None must be generated` |
| R2 | `test_attempt_and_idempotency_identities_are_independently_settable_and_observable` | explicit attempt/key honoured; then `attempt_id=None` twice with the same key | explicit fields honoured; `attempt_id not in (None,'')`; generated attempt ≠ idempotency key; two same-key attempts differ | `AssertionError: None unexpectedly found in (None, '') : FR-08: an omitted attempt identity must be generated, not left empty` |
| R3 | `test_repeated_runs_persist_distinct_manifest_bytes` | two `build_run_manifest(out_dir=…)` runs with the same idempotency key | `assertNotEqual(bytes_a, bytes_b)` | `AssertionError: b'{…"attempt_id": null…}' == b'{…"attempt_id": null…}' : FR-08 acceptance 'repeated runs have distinct attempts': two runs sharing an idempotency key produced byte-identical persisted manifests, so attempt identity is not carried into durable evidence` |
| R4 | `test_inventory_covers_nested_and_script_surfaces` | synthetic repo under `/tmp` with `src/gate3/nested/deep_module.py`, `tests/gate3/fixtures/catalog.json`, `scripts/run-gate3-suite.sh`, `scripts/make-gate3-receipt.py`, …; `build_run_manifest(output_artifact_digests=[])` | `assertEqual(missing, [])` over all 7 load-bearing files | `AssertionError: Lists differ: ['schemas/gate3/run_manifest.json', 'scrip[184 chars].py'] != []` (all 7 missing) |
| R5 | `test_repository_inventory_covers_runner_receipt_and_nested_fixture` | `build_run_manifest(output_artifact_digests=[])` with cwd = repo root | the 5 real load-bearing paths are covered and digests equal `sha256(bytes)` | `AssertionError: Lists differ: ['schemas/gate3/run_manifest.json', 'scrip[116 chars]son'] != []` |
| R6 | `test_load_bearing_byte_mutation_changes_inventory` | build, then rewrite `tests/gate3/fixtures/catalog.json` and `scripts/run-gate3-suite.sh`, rebuild | `assertNotEqual(before, after)` and per-file digest change | `AssertionError: {} == {} : FR-08 acceptance 'any load-bearing mutation changes/fails inventory': mutating a nested fixture and the runner script left the inventory unchanged ({})` |
| R7 | `test_forged_digest_for_a_real_file_is_recomputed_or_rejected` | `output_artifact_digests=['src/gate3/runmanifest.py:' + '0'*64]` | forged entry must not survive verbatim; corrected digest or recorded failure | `AssertionError: True is not false : FR-08 acceptance 'any load-bearing mutation changes/fails inventory': a caller-forged digest for the real file src/gate3/runmanifest.py was accepted verbatim; digests must be recomputed from named bytes (recompute-and-compare), not trusted from the caller` |
| R8 | `test_torn_write_leaves_no_unparseable_manifest_at_final_path` | seed a valid prior `run-manifest.json`; patch `pathlib.Path.write_text` to truncate+write half+raise `OSError`; `build_run_manifest(out_dir=…)` | final path parses (and equals the prior manifest if the injected crash fired) | `AssertionError: FR-08 required result 'atomic persistence': an incomplete write left unparseable manifest bytes at the final path …/evidence/run-manifest.json (JSONDecodeError); raw head=b'{\n  "NOT_OBSERVED": [\n    "real-media execution",\n    "provider inference",\n    '…` |
| R9 | `test_persist_run_manifest_returns_digest_bound_to_persisted_bytes` | `persist_run_manifest(manifest, path)` | returns 64-hex digest == `sha256(path bytes)`; parse-back equals input; tamper changes recomputed digest | `AssertionError: unexpectedly None : FR-08 / contract §5 DIRECT row 'atomic run-manifest persistence \| DIRECT \| add digest-recompute coverage' requires gate3.runmanifest.persist_run_manifest (Candidate-B DIRECT primitive, see L11 §5 D1); no equivalent atomic persistence primitive is present at the base SHA` |
| R10 | `test_fresh_process_recomputes_persisted_manifest` | `persist_run_manifest`, then `python3 -c` fresh interpreter reads/recomputes | fresh digest == returned digest; fresh parse == manifest | same `persist_run_manifest` absence assertion as R9 |
| R11 | `test_staging_set_is_explicit_deduplicated_and_manifest_first` | `durable_artifact_paths(manifest, [5 evidence paths + duplicate + manifest])`, all files present | `staging[0] == manifest path`; no duplicates; all evidence present; all resolve | `AssertionError: unexpectedly None : FR-08 / contract §5 DIRECT row 'durable-artifact-path helper \| DIRECT \| evidence only after authoritative runner consumes it' requires gate3.runmanifest.durable_artifact_paths (Candidate-B DIRECT primitive, see L11 §5 D2); no equivalent staging resolver is present at the base SHA` |
| R12 | `test_fresh_process_resolves_every_staged_evidence_path` | staging fixture + fresh `python3 -c` resolving `resource_evidence_ref` and every staged path | all `True` | same `durable_artifact_paths` absence assertion as R11 |
| R13 | `test_authoritative_runner_consumes_durable_staging_helper` | read `scripts/run-gate3-suite.sh` (static) | text contains `durable_artifact_paths`, `verification-report.json`, `container-measurement.json`, `receipt.json`, `discriminating` | `AssertionError: 'durable_artifact_paths' not found in "#!/usr/bin/env bash\nset -euo pipefail\n…attempt_id='sandbox-linux',idempotency_key='sandbox-linux'…"` |

### 6.2 ALREADY_PASSES (positive controls, must stay green)

| Test | Why it passes at base | What GREEN must not break |
| --- | --- | --- |
| `test_honest_digests_are_preserved_without_digest_failures` | verbatim copy preserves honest `path:sha256` entries; `failures == []` | honest digests must still match after recompute/complete |
| `test_honest_manifest_roundtrips_through_fresh_process` | `build_run_manifest(out_dir=…)` persists parseable JSON; a fresh interpreter reads it back equal | honest build + atomic persist must still round-trip |

## 7. Owned paths actually changed

- `tests/gate3/test_fr08_run_manifest.py` (created)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R08-fr08-run-manifest.md` (this memo)

No other path was written. `scripts/run-gate3-suite.sh`, `src/gate3/**` and
`schemas/gate3/**` are untouched.

## 8. Candidate-B mapping

Per contract §5 / R-02.e, both DIRECT rows are asserted at function level under the adopted names,
as primitives only (not as trust):

- **atomic run-manifest persistence — DIRECT.** `persist_run_manifest(manifest, path) -> str`
  adopted from `src/gate3_challenger_b/runmanifest.py:11-29` at `5a983d14` (verbatim in L11 §5
  D1). The matrix's added constraint "add digest-recompute coverage" is carried by R9/R10:
  returned digest == `sha256(persisted bytes)`, tamper changes the recomputed digest, and a fresh
  process recomputes it. Not landed under the `gate3_challenger_b` namespace (forbidden).
- **durable-artifact-path helper — DIRECT.** `durable_artifact_paths(run_manifest_path,
  evidence_paths) -> list[str]` adopted from `src/gate3_challenger_b/runmanifest.py:32-42`
  (verbatim in L11 §5 D2). The constraint "evidence only after authoritative runner consumes it"
  is carried by R13 plus R11/R12's resolvability requirement.
- **Digest inventory is NOT a Candidate-B contribution** — it is FR-08's own required result.

## 9. Risks / NOT_OBSERVED

**INTERFACE_ASSUMED (GREEN must honour these; recorded here as the packet requires):**

1. `build_run_manifest(attempt_id=None, …)` **generates** a unique per-execution attempt identity;
   an explicit string is honoured verbatim. `idempotency_key` remains caller-supplied and stable.
   *(Existing signature; only the `None` semantics are assumed. Today `None` is passed through.)*
2. `build_run_manifest(…)` always carries a **complete** load-bearing `output_artifact_digests`
   inventory derived from its declared load-bearing surface (code/tests/schemas/scripts/fixture
   metadata), resolved relative to the **process working directory (the repository root)**; a
   partial/empty caller-declared list is completed (not treated as authoritative-empty), and any
   caller-supplied digest for a real file is recompute-verified. Entry form remains the observed
   `"<posix-relpath>:<sha256-hex>"`. *(No schema change; inventory reuses `output_artifact_digests`.)*
3. `gate3.runmanifest.persist_run_manifest(manifest, path) -> str` — atomic temp + fsync +
   `os.replace`, returns the sha256 of the persisted bytes. *(DIRECT name.)*
4. `gate3.runmanifest.durable_artifact_paths(run_manifest_path, evidence_paths) -> list[str]` —
   explicit deduplicated staging set with the manifest first; consumers may pass `str` or `Path`
   and the manifest path itself (dedup).

**Script-side items FR-08 GREEN must change in `scripts/run-gate3-suite.sh`** (I did not edit it —
R-02.a single-writer):

- `:34` stop assigning the same literal to `attempt_id` and `idempotency_key`; source attempt
  identity per execution via the builder (`attempt_id=None`) while keeping a stable logical
  `idempotency_key` for retries.
- `:33` replace/remove the top-level non-recursive glob so the persisted inventory is the complete
  recursive load-bearing set (including `scripts/**`, `tests/gate3/fixtures/**` and nested
  subdirectories); if the builder now completes the inventory, the runner must pass an empty/partial
  declaration rather than an authoritative bad one.
- `:34-35` collapse to one authoritative manifest location written through
  `persist_run_manifest`; do not keep the plain second `write_text` to
  `docs/gate3/run-manifest.json`.
- Add the `durable_artifact_paths` staging call covering `run-manifest.json`,
  `lease-evidence.json`, `verification-report.json`, `container-measurement.json`,
  `discriminating-vfr-report.json`, `receipt.json` (matrix constraint: evidence only after the
  runner consumes it).

**NOT_OBSERVED / risks:**

- `NOT_OBSERVED`: the authoritative runner was never executed in this lane (RED scope). R13's
  consumer proof is static text inspection of `scripts/run-gate3-suite.sh` at the base SHA; no
  end-to-end runner run, timing or staging-on-disk observation was taken.
- `NOT_OBSERVED`: whether FR-10-FRONT's verbatim A.12 restoration introduces any field beyond the
  twelve listed in Appendix A.12 — I read the plan text, not a post-FR-10 schema. This RED assumes
  no schema change is needed; if FR-10 adds an optional staging property, these tests remain valid
  because they never depend on such a field.
- Risk: assumption 2 fixes a policy (complete inventory even when the caller declares none).
  If GREEN instead records an `INCOMPLETE_INVENTORY` failure instead of completing the inventory,
  R4/R5/R6 fail — the acceptance clause "complete load-bearing digest inventory" is read here as
  requiring the inventory to be present, not merely a failure marker.
- Risk: R8's torn-write injection patches `pathlib.Path.write_text`. An atomic implementation that
  writes its temp file through `os.fdopen`/`open` never enters the injected window and passes by
  persisting successfully; an implementation that writes the **final** path through any single
  non-atomic call fails. This is intentional and implementation-agnostic.
- Risk: R13 over-constrains the runner to literally consume `durable_artifact_paths`. This is the
  contract §5 DIRECT constraint, but it is a static-text assertion and would reject a semantically
  equivalent differently-named consumer; GREEN should adopt the DIRECT name.
- No network, no nested delegation, no production/test/schema/script mutation; source media
  untouched.

## 10. Handoff

- Status: RED complete and empirically observed failing at base SHA
  `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`.
- Verdict: **FR-08 RED authored; 13/15 tests fail at base for authority-derived reasons; 2 positive
  controls ALREADY_PASS; no pre-existing test affected.** FR-08 is confirmed repairable/red.
- Focused command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr08_run_manifest -v` →
  `Ran 15 tests ... FAILED (failures=13)` (0 errors).
- Regression command: `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`
  → `Ran 94 tests ... FAILED (failures=13, skipped=1)`; all 13 failures inside the new module.
- Blockers: none. FR-08 GREEN must implement the four INTERFACE_ASSUMED items above and the four
  runner-side changes; FR-09 must branch after FR-08's runner SHA (R-02.a).
- Recommended next action: integrate this RED module, then run FR-08 GREEN against it.
