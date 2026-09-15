# LANE F — RECEIPT / MANIFEST / TERMINAL ARTIFACT

- **Lane id:** `F-receipt-terminal-artifact`
- **Run:** `run-20260915-gate3-functional-acceptance-reconciliation`
- **Role:** second HIGH-IMPORTANCE lane; independent Gate-3 functional acceptance reconciliation
- **Mode:** READ-ONLY on the two candidate trees (functional-v1, video-intelligence-pipeline). No subagents. Scratch under `/tmp` only. Sole write: this memo.
- **Candidate worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-functional-v1`
- **HEAD SHA inspected:** `dadbcfc4be1f397e5966fd8e8d68a079d93c67b1` (docs-only)
- **Code SHA reconciled:** `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` (`FINAL_FUNCTIONAL_CODE_SHA`)
- **Base:** `d36765212ecb34e0aa7565998b47969a2253d67e`
- **Classification vocabulary used:** VERIFIED / PARTIALLY_VERIFIED / NOT_OBSERVED / FAILED
- **Security is out of scope for this lane** (explicitly not a security classification).

---

## 0. Bottom line

The separation is **A — an intentional architectural boundary**, and the chain-scoped receipt is a genuine
terminal artifact for the honest chain on every axis it owns. It is blocked on exactly one gate,
`SUITE_COMPLETENESS_NOT_DERIVED`, and that gate is decided by the **production** module inventory refusing the
harness's own `harness-local:` step records — not by any harness-side count. The authoritative receipt closes
that axis: it was consumed-bound to the same candidate SHA `1eddef9…` and to the authoritative suite
measurement (97 modules) and was `m3_would_be_claimable: true`.

**One workspace-state caveat that the parent must adjudicate** (see §5): during this lane a *concurrent*
`bash scripts/run-gate3-suite.sh` (ROOT lane, §0 of `ROOT-replay.md`, command #10) rebound
`docs/gate3/run-manifest.json` to the docs-only HEAD `dadbcfc…`. My single authorized receipt-CLI re-run then
read that rebound manifest and failed closed with `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`, overwriting the
previously claimable `docs/gate3/evidence/receipt.json`. The claimable artifact is reproducible at a checkout
whose HEAD is `1eddef9` (ROOT lane `#11`/`#12` in a detached `/tmp/g3final`), but it is not reproducible
in-place at `dadbcfc`. Nothing in the code tree or the chain-scoped artifacts was mutated.

---

## 1. Chain-scoped receipt — exact fields, blockers, error vocabulary

Artifact: `.gate3-artifacts/run-20260915-gate3-functional-prototype-v1/F1-real/receipt.json`
sha256 `c41bd0b365b0576a6787a02ce8690dd2cba8d3e6990dac052fd823be8756c639` (identical before and after all my
commands — never mutated).

```
python3 -c "import json;d=json.load(open('<path>'));print(d['m3_would_be_claimable'],d['m3_blocked_by'],len(d['evidence_errors']))"
→ False  SUITE_COMPLETENESS_NOT_DERIVED  108
```

**Gate outcome / error fields (errors, not informational):**

| Field | Value |
| --- | --- |
| `m3_would_be_claimable` | `false` |
| `m3_blocked_by` | `"SUITE_COMPLETENESS_NOT_DERIVED"` — a **single gate name string**, not a list |
| `evidence_errors` | list of **108** strings |
| `module_execution_evidence.errors` | the same 108 strings (`evidence_errors == suite_errors == module_execution_evidence.errors` → `True`, verified by set equality) |
| `suite_completeness_evidence.suite_errors` | the same 108 strings |
| `gate0_suite_executed` | `false` (informational; no Gate-0 axis is a named error) |

**Every error string present** (`collections.Counter` over the 108):

- `MODULE_EXECUTION_RECORD_MISSING:<stem>` × **97** — one per `tests/gate3/test_*.py` module
  (`test_attestation`, `test_fr01_source_authority`, … `test_verify`; full list matches `ls tests/gate3/test_*.py | wc -l` = 97).
- `MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:harness-local:<step>` × **11** — `edit_plan`,
  `editorial_decision`, `placement`, `refinement`, `render`, `rendered_mapping`, `reverse_resolution`,
  `source_identity`, `technical_qc`, `temporal_measurement`, `verifier`.

**Errors vs informational fields, precisely.** The only string-valued failure surface on this receipt is the
suite axis; `evidence_errors` is *exactly* `suite_errors` (no `RESOURCE_*`, `VERIFIER_*`, `MANIFEST_*`,
`DISCRIMINATING_*`, `B2_*` or `MODULE_EXECUTION_EVIDENCE_*` string is present). Informational (non-error)
fields: `candidate_sha`, `suite_command`, `tests_passed: 11`, `maturity_claimed: "M1_CONTRACTED"`,
`claimed_subject_ref`, all `*_ref`/`*_digest` pairs, `verifier_*`, `named_input_digest`,
`suite_completeness_evidence.derived_from/expected_total_tests:null/manifest_failures:[]/modules_executed:11`,
`non_claims` (5), `NOT_OBSERVED` (6), `provenance_scope`, `promotion_requires`, `gate0_suite_executed`.

**Is `SUITE_COMPLETENESS_NOT_DERIVED` the only blocker?** VERIFIED — as a *gate*, yes: `m3_blocked_by` is that
single name and `receipt.py:338` takes the *first* failing gate in order. But the receipt carries **108**
distinct error strings under it; "sole blocker" must therefore be read as "sole blocked axis", not "one error".
Reporting it as a single error would be imprecise.

---

## 2. `receipt.py` — what decides the suite axis, and what refuses `harness-local:`

**Decision site.** `src/gate3/receipt.py:324-326`:
```python
suite_errors=suite_completeness_errors(manifest,att,passed,module_execution=module_execution,
                                       expected_modules=expected_module_inventory(manifest))
cid_errors.extend(suite_errors)
```
Gate/outcome wiring, `src/gate3/receipt.py:337-338` and `:348`:
```python
gates=[...,("SUITE_COMPLETENESS_NOT_DERIVED",not suite_errors),("CANDIDATE_IDENTITY_UNBOUND",not cid_errors),...]
blocked=next((n for n,ok in gates if not ok),None)
...
"m3_would_be_claimable":blocked is None and not module_errs,"m3_blocked_by":blocked,"evidence_errors":errors,...
```

**The derivation** (`src/gate3/receipt.py:118-140`) — the caller's `passed` scalar is never sufficient:
```python
def suite_completeness_errors(manifest,att,passed,*,module_execution=None,expected_modules=None):
    ...
    if module_execution is None:
        return ["SUITE_COMPLETENESS_NOT_DERIVED:MODULE_EXECUTION_EVIDENCE_ABSENT"]
    record_errors=module_execution_errors(module_execution,manifest,
                                          expected_modules=expected_modules if expected_modules is not None else ())
    if record_errors:
        return list(record_errors)
    totals=derive_module_totals(module_execution)
```
Because `record_errors` is non-empty for the chain collection, the function returns at `:140` — the later
cross-checks (`:142-179`, including `PASS_COUNT_NOT_ATTRIBUTABLE`) never execute for this receipt.

**The `harness-local:` refusal** lives in the production manifest library, `src/gate3/runmanifest.py:253-258`:
```python
if isinstance(expected_modules,(set,frozenset,list,tuple)):
    expected_set=set(expected_modules)
    for module in sorted(expected_set-set(seen)):
        errors.append(f"MODULE_EXECUTION_RECORD_MISSING:{module}")
    for module in sorted(set(seen)-expected_set):
        errors.append(f"MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:{module}")
```

**Confirmed: decided by the PRODUCTION inventory, not a harness count.** `expected_modules` is produced by
`receipt.expected_module_inventory` (`src/gate3/receipt.py:272-295`), which reads the **persisted manifest's**
`output_artifact_digests` and keeps the `tests/gate3/test_<stem>.py` entries (`:293-295`). That inventory is
produced by `runmanifest.load_bearing_files` / `load_bearing_digests` over
`LOAD_BEARING_SURFACES=("src/gate3","tests/gate3","schemas/gate3","scripts")` (`src/gate3/runmanifest.py:16,
:30-53`) and completed by `reconcile_output_artifact_digests` inside `build_run_manifest`
(`runmanifest.py:96-98`, `:158`). Both the chain manifest and the authoritative manifest therefore carry the
same 97-entry `tests/gate3/test_*.py` inventory (measured: chain `run-manifest.json` has **163**
`output_artifact_digests`, of which **97** are `tests/gate3/test_*.py`; authoritative has **159** total and the
same 97). The harness's own `modules_executed: 11` never enters this decision: it is only read later at
`receipt.py:158-165`, which is unreachable once `record_errors` fires.

The harness names its own steps deliberately, `src/gate3/functional_prototype.py:465-474`:
```python
# These are the HARNESS's own chain steps, named ``harness-local:`` so they can never be
# mistaken for suite modules. ... the receipt's suite-completeness axis is decided by the
# production inventory cross-check in ``receipt.module_execution_errors`` (which refuses these
# names), and the authoritative suite collection comes from ``scripts/run-gate3-suite.sh``.
steps = ["source_identity", ..., "technical_qc"]
records = [dict(module=f"harness-local:{s}", ..., outcome="PASS", ...) for s in steps]
```
and the authoritative module inventory is exactly `run-gate3-suite.sh:10`
`mods=sorted(p.stem for p in (ROOT/'tests/gate3').glob('test_*.py'))` → 97 modules.

**Classification: VERIFIED.**

---

## 3. Authoritative receipt — fields and digest binding

Artifact (pre-run): `docs/gate3/evidence/receipt.json`
sha256 `1433115767974dbf3a7307ac6aaf812f2c498db19da4e9db633fb790463fbd27`.

| Field | Value |
| --- | --- |
| `m3_would_be_claimable` | **`true`** |
| `m3_blocked_by` | **`null`** |
| `evidence_errors` | **`[]`** |
| `candidate_sha` | `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab` |
| `tests_passed` | `97` |
| `suite_command` | `bash scripts/run-gate3-suite.sh` |
| `suite_completeness_evidence` | `derived_from="persisted_run_manifest"`, `modules_executed=97`, `manifest_failures=[]`, `suite_errors=[]`, `expected_total_tests=null` |
| `maturity_claimed` / `verifier_agreement` / `verifier_independent` / `discriminating_vfr_verified` | `M1_CONTRACTED` / `AGREE` / `true` / `true` |

**Exact artifact digests it binds** (all recomputed by `receipt.py:339-341` `dig()` and carried in the receipt):

| Bound ref | Digest in receipt | Corroboration |
| --- | --- | --- |
| `verifier_report_ref` `docs/gate3/evidence/verification-report.json` | `3716a3e3c8bdb31f89d0e9e789e611bcd32ce508d50df8604c4dbc5426824389` | handoff §6 `3716a3e3…` |
| `container_measurement_ref` `docs/gate3/evidence/container-measurement.json` | `86dd06c502017d826a05ab566bf12f925a1d8b70892d202e29932d5de07fe246` | **equals** `staging-set.json:staged_digests[…container-measurement.json]` |
| `resource_evidence_ref` `docs/gate3/evidence/lease-evidence.json` | `8a8b8b6948569ecacffef66612ac96b8c244faef92411d7af93dc20c862df172` | **equals** `staging-set.json` lease digest |
| `module_execution_ref` `docs/gate3/evidence/module-execution-records.json` | `2a468e304e75f582c218012342a6a2e02f7d2a2f4b7f3bca8dae50e3a9b476a7` | **equals** `staging-set.json` collection digest |
| `discriminating_report_ref` `docs/gate3/evidence/discriminating-vfr-report.json` | `5b64481056e620f24d930e0c1ff2ed7bc99b6d579165b343ad61c44d3881355c` | handoff §6 `5b644810…` (re-derived by the CLI; the earlier suite staging recorded an older `b3e6a4f9…` copy) |
| `container_source_sha256` / `named_input_digest` | `56ab06f32f6975e7d2a2776b6fdf8c300377a63deea9fc87f66a336977fef88a` | the CLI's own `cfr_4s_shape` fixture |

**How it was produced (VERIFIED).** `scripts/make-gate3-receipt.py` takes the manifest from
`<evidence-dir>/../run-manifest.json` (`:29`) and the collection from `<evidence-dir>/module-execution-records.json`
(`:48`), reads the run attempt out of the manifest and never invents one (`:13-23`, `:34-45`, Spec §19.3),
then calls `build_receipt(..., run_manifest_path=str(manifest), module_execution_path=str(collection), out_dir=str(e))`
(`:52`) and prints `m3_would_be_claimable`/`m3_blocked_by`/`evidence_errors` (`:55`). `docs/gate3/evidence/staging-set.json`
names the same authoritative artifacts (`run_manifest: "docs/gate3/run-manifest.json"`, `run_manifest_sha256: 4efcc576…`,
staging list including `docs/gate3/evidence/receipt.json` and `docs/gate3/implementation-receipt.md`) and records
`fresh_process_readback.ok=true` with a digest equal to the manifest sha. So the authoritative receipt was derived
*over the authoritative runner's manifest+collection*, not over the chain's.

**Classification: VERIFIED** (fields, bindings, provenance) — with one timing caveat recorded in §5.

---

## 4. Is the authoritative receipt consumed-bound to `1eddef9` and to the 97-module suite?

**Pre-run manifest** `docs/gate3/run-manifest.json` sha256 `4efcc576d8baf4f7bcf6fd5e2a985fc97bec00ffbae54630becedfb84c40fd4d`:

```
run_id                 = 'gate3-synthetic-implementation'
attempt_id             = 'attempt-20260915T154531Z-69792-5f536469ac465855'
idempotency_key        = 'gate3-synthetic-implementation-suite'
input_revision_refs    = ['1eddef9e31c705f3e07bf55b3de95f8807d1a1ab']
failures               = []
tool_runtime_observations = {"candidate_revision": "1eddef9e31c705f3e07bf55b3de95f8807d1a1ab",
                             "modules_executed": 97, "tests_passed": 97, "platform": "darwin", "python": "3.14.7"}
output_artifact_digests: 159 entries, of which 97 are tests/gate3/test_*.py
```

- **candidate:** `candidate_sha = "1eddef9e31c705f3e07bf55b3de95f8807d1a1ab"` and it is a member of
  `input_revision_refs` — accepted by `receipt.manifest_identity_errors` (`receipt.py:197-201`).
- **attempt:** the manifest's `attempt_id` (`attempt-20260915T154531Z-69792-…`) is read by the CLI
  (`make-gate3-receipt.py:13-23`) and used as `expected_verifier_attempt_id`; `manifest_identity_errors`
  requires `manifest["attempt_id"] == expected_verifier_attempt_id` (`receipt.py:220-223`).
- **subject:** `claimed_subject_ref = "ref_57f4b8c5c80a6d4f"`, `verifier_subject_refs = ["ref_57f4b8c5c80a6d4f"]`.
  This is **not** the chain's subject (`ref_e1db39b46dfd70b8`). It is the receipt CLI's *own* deterministic
  `cfr_4s_shape` fixture refinement (`make-gate3-receipt.py:52`: `generate_fixture → parse_iso_bmff_timing →
  refine → run_verification`), `container_source_sha256 = 56ab06f3…`.
  ⇒ **PARTIALLY_VERIFIED / precision correction:** the authoritative receipt's *subject identity is not the
  authoritative suite measurement either*; it is the CLI's own control fixture. What is bound to the
  authoritative suite is the **suite axis** — `suite_completeness_evidence.modules_executed = 97`,
  `tests_passed = 97`, plus the manifest/collection digests above. The receipt does **not** reproduce the
  chain's subject, and the chain receipt does **not** carry suite completeness: two complementary artifacts,
  neither of which alone holds both axes.
- **97 modules:** `expected_module_inventory(manifest)` → 97 test stems; `derive_module_totals(collection)` on
  the authoritative collection (97 records, `attempt_id=attempt-20260915T154531Z-69792-…`,
  `candidate_revision=1eddef9…`) → `modules_executed=97`, `modules_passed=97`, `failures=[]`; the caller
  scalar `--passed 97` equals the derived value (`receipt.py:146-147`, `:175-177`).

**Classification: VERIFIED** for candidate/attempt/suite binding; **PARTIALLY_VERIFIED** only for the wording
"the subject_ref is the authoritative suite measurement".

---

## 5. Independent re-run of the authoritative receipt CLI — exactly once

**Pre-run digests recorded** (before the command):
```
4efcc576d8baf4f7bcf6fd5e2a985fc97bec00ffbae54630becedfb84c40fd4d  docs/gate3/run-manifest.json
1433115767974dbf3a7307ac6aaf812f2c498db19da4e9db633fb790463fbd27  docs/gate3/evidence/receipt.json
221389e2d8252b17a26d1c9fa8e657d93bff4afa4028b15380ad4ba5cc78b375  docs/gate3/implementation-receipt.md
c41bd0b365b0576a6787a02ce8690dd2cba8d3e6990dac052fd823be8756c639  .gate3-artifacts/.../F1-real/receipt.json
68aa09a7492c1259b8ce136073816e07a2f2a245b5880a4b8552e0295c4c8b6e  .gate3-artifacts/.../F1-real/run-manifest.json
```

**Command (exactly as instructed, run only in the candidate worktree, wrapped in `timeout 120`):**
```
cd /Users/yusuf/Repos/video-intelligence-pipeline-functional-v1 && \
  timeout 120 python3 scripts/make-gate3-receipt.py --candidate-sha 1eddef9e31c705f3e07bf55b3de95f8807d1a1ab --passed 97
```

**Observed (exit code 1, did not hang, completed well inside 120 s):**
```json
{
  "m3_would_be_claimable": false,
  "m3_blocked_by": "CANDIDATE_IDENTITY_UNBOUND",
  "run_manifest": "docs/gate3/run-manifest.json",
  "run_manifest_present": true,
  "module_execution": "docs/gate3/evidence/module-execution-records.json",
  "module_execution_present": true,
  "evidence_errors": ["CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA"]
}
```

**Post-run digests:**
```
7131edbf4806f9110b15c911da862921760c13de5f52162003e70ad7bf5c2681  docs/gate3/run-manifest.json      (CHANGED)
c82aa7daea7e25f6378072eb020f19c9a42aeeb72f2e7acdfcd9b3005c59e513  docs/gate3/evidence/receipt.json  (CHANGED)
dbb527f99ffbf6fc5cee705b5dffc8a56abf5fd3f6ae49a1076eb0a849b08f22  docs/gate3/implementation-receipt.md (CHANGED)
c41bd0b365b0576a6787a02ce8690dd2cba8d3e6990dac052fd823be8756c639  .gate3-artifacts/.../F1-real/receipt.json  (UNCHANGED)
68aa09a7492c1259b8ce136073816e07a2f2a245b5880a4b8552e0295c4c8b6e  .gate3-artifacts/.../F1-real/run-manifest.json  (UNCHANGED)
git status --porcelain → ?? docs/gate3/     (code tree untouched; no tracked file modified)
```

**Root cause of the refusal — a concurrent authoritative suite run, not the CLI.** `run-manifest.json` was
rewritten between my pre-run read and my CLI call, by a *different* process:
```
stat: 18:53:21–22 → docs/gate3/evidence/lease-evidence.json, module-execution-records.json, staging-set.json, run-manifest.json
stat: 18:53:44    → docs/gate3/evidence/receipt.json, verification-report.json,
                    discriminating-vfr-report.json, container-measurement.json, implementation-receipt.md   ← my CLI
new lease-evidence.json: owner_pid=72496, observed_wall_clock_seconds=12.27, observed_peak_disk_mib=2.70, phases=["C"]
new staging-set.json:    run_id='gate3-synthetic-implementation',
                         attempt_id='attempt-20260915T155321Z-72496-aee02b1ed6a4ab72',
                         run_manifest_sha256=7131edbf…,
                         staged_digests['docs/gate3/evidence/receipt.json']=14331157…   ← the then-on-disk claimable receipt
new run-manifest.json:   input_revision_refs=['dadbcfc4be1f397e5966fd8e8d68a079d93c67b1'],
                         obs.candidate_revision='dadbcfc4be1f397e5966fd8e8d68a079d93c67b1', modules_executed=97, tests_passed=97
```
`ROOT-replay.md:33` records command #10 `bash scripts/run-gate3-suite.sh (builder worktree, HEAD=dadbcfc)` with
wall `12.3 s`, peak disk `2.70 MiB`, `candidate_revision=dadbcfc4be…` — the same execution (pid 72496). The
suite runner binds the candidate revision to the *current* HEAD (`scripts/run-gate3-suite.sh:61-62`:
`_revision=subprocess.run(['git','rev-parse','HEAD'],...)`; `candidate_revision=_revision.stdout.strip()`), and
this worktree's HEAD is the docs-only `dadbcfc`. `make-gate3-receipt.py` runs no subprocess and never writes
`run-manifest.json`/the collection/`staging-set.json`, so it cannot be the author of that rewrite.

**Consequences, stated exactly:**
1. The documented invocation now fails closed in this worktree because the persisted manifest names `dadbcfc`
   while `--candidate-sha` names `1eddef9`; `manifest_identity_errors` emits
   `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA` (`receipt.py:200-201`) and the first failing gate is
   `CANDIDATE_IDENTITY_UNBOUND`.
2. My permitted re-run overwrote the previously claimable `docs/gate3/evidence/receipt.json` (`14331157…`) with
   the blocked `c82aa7da…`. Before the CLI ran, that file was already *stale relative to its own named
   manifest* (it claimed `true` while `docs/gate3/run-manifest.json` had become `dadbcfc`-bound): a subsequent
   suite run silently invalidates the receipt without touching it, because `docs/gate3/**` is untracked
   local-only output, the manifest cannot bind the receipt (self-reference cycle, `run-gate3-suite.sh:79-87`),
   and nothing checks the pairing.
3. The *claimable* artifact is still reproducible, but only at a checkout whose HEAD is `1eddef9`:
   `ROOT-replay.md:34-35` records `run-gate3-suite.sh` + `make-gate3-receipt.py --candidate-sha 1eddef9… --passed 97`
   in the detached `/tmp/g3final` at `1eddef9` → exit `0`, `m3_would_be_claimable: true`, `m3_blocked_by: null`,
   `evidence_errors: []`.
4. My re-run did **not** mutate the chain-scoped receipt (byte-identical before/after) and did **not** mutate
   the code tree. It rewrote only the untracked `docs/gate3/**` runtime output, as the task authorized.

**Classification: VERIFIED** (exit 1, exact JSON, root cause, mutation scope). The claimable reproduction
*in this worktree at this HEAD* is **NOT_OBSERVED**; it is observed only in the detached `1eddef9` checkout by
the ROOT lane.

---

## 6. What the chain-scoped receipt does and does not establish

**It DOES establish** (all quoted from the persisted chain receipt / its bound artifacts):

| Axis | Persisted evidence |
| --- | --- |
| candidate identity | `candidate_sha = "1eddef9e31c705f3e07bf55b3de95f8807d1a1ab"`, and the chain manifest `input_revision_refs = ["1eddef9…"]` |
| attempt identity | chain manifest `attempt_id = "att-F1-real"`; lease `attempt_id = "att-F1-real"`; attestation/discriminating report `verifier_attempt_id = "att-F1-real"`; `expected_verifier_attempt_id` bound in `build_receipt` (`functional_prototype.py:516`) |
| subject identity | `claimed_subject_ref = "ref_e1db39b46dfd70b8"` = the chain's own refinement id; `verifier_subject_refs = ["ref_e1db39b46dfd70b8"]`; attestation observation `refinement_id = "ref_e1db39b46dfd70b8"` |
| container identity | `container_source_sha256 = "a9fc788bce0da17b28fa868d30c66e8c302810494f37f725e63fbf182a2600d8"` = F1-real `source.mp4` (handoff §7); `named_input_digest` identical; attestation `source_bytes_match = true`, `stream_identity_matches = true`, `residual = 0`, `tolerance = 0` |
| verifier agreement | `verifier_agreement = "AGREE"`, `verifier_independent = true`, `verifier_entry_point_id = "gate3.verify.run_verification"`, `verifier_attestation_id = "att_c0fda111b53a1dc5"`; report checks all `PASS` (`independent_re_derivation`, `source_stream_and_tail_identity`, `gate3_does_not_import_other_gates`, `canonical_contract_blob_unchanged`) |
| resource evidence | `resource_evidence_digest = "a8a7b83d…"`; lease `ceilings {wall_clock_seconds:300, disk_mib:256, concurrency:1}`, observed `wall_clock/peak_disk/configured_concurrency` present, `resource_failure = null`, `suite_completed = true` |
| discriminating VFR | `discriminating_vfr_verified = true`; `discriminating_report_digest = "2a23386e…"`; report `control_source_sha256 = "a9fc788b…"` (= selected candidate source), `fixture_source_sha256 = "56bbe0b4…"`, `mandatory_checks_passed = true` |

**It does NOT establish:** suite completeness — the sole blocked axis
(`m3_blocked_by = "SUITE_COMPLETENESS_NOT_DERIVED"`, 108 suite-axis error strings, `tests_passed = 11` harness
steps only). It also does not establish real-media frame accuracy, protected-media processing, provider/cloud
inference, model download/change, real human editorial decisions or OTIO/Premiere round-trip precision — those
are the receipt's own `NOT_OBSERVED` list of 6.

**Classification: VERIFIED.**

---

## 7. Does the owner's functional finish line require the chain's OWN receipt to be claimable?

**Owner functional-completion brief: NOT_OBSERVED.** No such brief exists in the candidate worktree. Searches:
```
grep -rln "finish line|functional finish|owner brief|functional-completion" docs/gates/gate3/ docs/agent-runs/   → only the handoff's own two mentions
find docs -iname "*brief*"  → docs/audits/GATE0_IMPLEMENTATION_EXECUTION_ISSUE9_BRIEF.md, docs/audits/ASTRA_ARCHITECTURE_REVIEW_BRIEF.md (neither is the Gate-3 functional-prototype owner brief)
grep -rln "FINAL_FUNCTIONAL_CODE_SHA" docs/  → docs/gates/gate3/SELECTED_CANDIDATE_FUNCTIONAL_PROTOTYPE_HANDOFF.md only
```
The brief is referenced but not persisted: handoff `:58` "The owner brief classifies this as an in-scope
functional gap" and `:65` "The owner brief additionally requires actually decodable source and output media".
No wording about which receipt must be claimable is attributable to the owner.

**Closest persisted statement of the finish line is the handoff's own §8/§9** (VERIFIED quotations):

> §8 "Receipt result — two distinct, both explicit": "**Chain-scoped receipt** … exists; candidate/attempt/subject/container identities all consistent; verifier `AGREE` and independent; discriminating VFR verified; no `RESOURCE`, `VERIFIER`, `MANIFEST` or `DISCRIMINATING` errors. Its sole named blocker is `SUITE_COMPLETENESS_NOT_DERIVED`, decided by the **production** inventory cross-check refusing the `harness-local:` chain-step records. `build_run_manifest` completes `output_artifact_digests` to the repo-wide load-bearing inventory, so the suite-completeness axis requires the full per-module suite collection. That axis belongs to `scripts/run-gate3-suite.sh`; this harness does not fabricate records for modules it never executed." (§8.1)
> "**Authoritative receipt** … over the authoritative runner's manifest and collection: `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []`, exit `0`." (§8.2)
> §9 "Unresolved functional limitations": "The chain runner's own receipt is suite-blocked by construction (§8.1); the authoritative receipt is the shipped CLI's (§8.2)."

**Assessment.** The delivered contract already resolves the finish line as *two explicit artifacts*: the chain
receipt is the honest chain's own terminal artifact, correct-by-construction blocked on the suite axis; the
authoritative receipt is the claimable terminal artifact. Nothing in the persisted record requires the
**chain's own** receipt to be claimable, and requiring it would require the harness to fabricate execution
records for 97 modules it never ran — the exact self-report the FR-07 derivation exists to refuse. **PARTIALLY_VERIFIED**
(no owner brief to cite; the handoff's own normative statement is the best available contract, and it supports
the two-artifact reading). Residual limitation: the finish line is only fully satisfied when the authoritative
receipt is claimable *against a manifest bound to the same candidate*, which is HEAD-dependent as shown in §5.

---

## 8. Verdict

**`acceptable designed separation`** (option A).

**Smallest exact reason:** the suite axis is owned by a different subsystem (`scripts/run-gate3-suite.sh`
over the 97 `tests/gate3/test_*.py` modules), and the chain receipt's single blocked gate
`SUITE_COMPLETENESS_NOT_DERIVED` is the **production** inventory (`receipt.expected_module_inventory` over
`runmanifest.load_bearing_files`) refusing the harness's own `harness-local:` records
(`runmanifest.py:253-258`) — while the authoritative receipt, produced by `make-gate3-receipt.py` over the
authoritative runner's manifest, closes that same axis `m3_would_be_claimable: true` / `m3_blocked_by: null` /
`evidence_errors: []` at the same candidate SHA `1eddef9…` with the 97-module suite.

Not a functional blocker: the honest chain's own terminal artifact is complete and attributable on every axis
it owns (candidate/attempt/subject/container identity, verifier `AGREE` + independent, resource evidence,
discriminating VFR), and claimability is achievable end to end (§5 point 3, ROOT lane `#11`/`#12`).
Not merely a supported limitation: the boundary is explicit in code comments, in the gate design, and in
handoff §8.1/§9, and it is a fail-closed anti-self-report rule rather than a capability the prototype lacks.

**Carried caveat for the integrator (§5):** in the delivered worktree (HEAD `dadbcfc`) the on-disk
`docs/gate3/run-manifest.json` now names `dadbcfc`, the on-disk `docs/gate3/evidence/receipt.json` is the
blocked `c82aa7da…` I produced with the authorized re-run, and the claimable pair exists only in the detached
`1eddef9` checkout. Whether the reconciliation should freeze the `1eddef9` pair back into `docs/gate3/**` (a
write, outside my read-only scope) or record the HEAD-dependence as an accepted durability limitation is the
parent's call.

---

## 9. Per-claim classification summary

| # | Claim | Classification |
| --- | --- | --- |
| 1 | Chain receipt: `m3_would_be_claimable=false`, `m3_blocked_by=SUITE_COMPLETENESS_NOT_DERIVED`, 108 errors = 97 `MODULE_EXECUTION_RECORD_MISSING` + 11 `MODULE_EXECUTION_RECORD_NOT_IN_INVENTORY:harness-local:*`; `evidence_errors == suite_errors` | VERIFIED |
| 2 | `suite_completeness_errors` derives completeness from the persisted collection (`receipt.py:118-140, 324-326`); the `harness-local:` refusal is the production inventory cross-check (`runmanifest.py:253-258`, `receipt.py:272-295`, `runmanifest.py:16/30-53`) | VERIFIED |
| 3 | Authoritative receipt `true`/`null`/`[]` with the six bound digests, produced by `make-gate3-receipt.py` over the runner's manifest+collection | VERIFIED |
| 4 | Authoritative receipt consumed-bound to `1eddef9` + 97 modules (candidate/attempt/suite) | VERIFIED |
| 4b | "subject_ref is the authoritative suite measurement rather than the chain's own" | PARTIALLY_VERIFIED — subject is the CLI's own `cfr_4s_shape` fixture (`ref_57f4b8c5c80a6d4f`, source `56ab06f3…`); the **suite axis**, not the subject, is what binds to the runner |
| 5 | Authorized one-shot CLI re-run: exit 1, `CANDIDATE_IDENTITY_UNBOUND` / `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`; chain receipt + code tree unmutated; `docs/gate3/**` rewritten | VERIFIED |
| 5b | Concurrent suite run (pid 72496, ROOT lane #10) rebound the manifest to `dadbcfc` beforehand | VERIFIED |
| 5c | Claimable reproduction in this worktree at this HEAD | NOT_OBSERVED (reproduced only in the detached `1eddef9` checkout, ROOT #11/#12) |
| 6 | Chain receipt establishes identity/verifier/resource/VFR and not suite completeness | VERIFIED |
| 7 | Owner functional-completion brief in the worktree | NOT_OBSERVED (only referenced by the handoff; no file) |
| 7b | Finish line satisfied by correct-by-construction-blocked chain receipt + claimable authoritative receipt | PARTIALLY_VERIFIED (no owner brief; handoff §8/§9 support the two-artifact reading) |

---

**LANE_F_VERDICT: DESIGNED_SEPARATION** — the chain receipt's only blocked axis, `SUITE_COMPLETENESS_NOT_DERIVED`, is the production 97-module inventory refusing the harness's own `harness-local:` records, while `scripts/run-gate3-suite.sh` + `make-gate3-receipt.py` produce the authoritative claimable receipt (`true`/`null`/`[]`) bound to the same candidate `1eddef9…` and the same 97-module suite; caveat: in this worktree (HEAD `dadbcfc`) the claimable pair now exists only in a detached `1eddef9` checkout.
