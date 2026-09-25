# C2 payload-closure
BASE_SHA=15679b9d0d64c99026a57794af009beb74fc696f
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=6
ATTEMPTS_TOTAL=453 REJECTED_TYPED=425 ACCEPTED=20 RAW_EXCEPTIONS=8

Method: one genuine run root built with `gate1.control.run_synthetic(spec, root)` (spec helper
from `tests/gate1/integration/test_synthetic_roundtrip.py`), then for every attack the artifact
bytes were rewritten **and** its `artifact_manifest.json` entry digest recomputed (and, where the
attack changes `ranked_outputs.jsonl`, the `evaluation_envelope.json` `ranking_artifact_digest`
was rebound as well), then `gate1.verify.verify_run(root)` was called and its
`Gate1Error.code` recorded. All payloads were re-serialized with the repo's own canonical
encoders, so no attack is refused merely for non-canonical bytes.

## COVERAGE_MATRIX

`TYPED` = every attempt in that family was refused with a typed `Gate1Error`;
`n/a` = family has no such surface for that artifact.

| artifact | top-level key | nested key | wrong type | missing required | malformed row | result |
|---|---|---|---|---|---|---|
| comparison.json | TYPED | TYPED (`treatment`, `pinned_controls`, `pinned_controls.<f>`) | TYPED (5/5 declared props + 6 nested) | TYPED (5/5, + nested `treatment.*`, `present`) | n/a (JSON) | **ACCEPTED** for `arm_ids`/`comparison_id` rewrite (C2-D3) |
| capability_descriptors.jsonl | TYPED | TYPED (`input_modalities[i]`, `provenance_refs[i]`) | TYPED (24/24 declared props) | TYPED (8/8) | TYPED (pos 0, 1, last, non-object, empty stream, blank line, dup keys, CRLF) | **ACCEPTED** for duplicate `capability_id` across rows (C2-D3) |
| source_split.json | TYPED | TYPED (`members[i]`, `byte_identity`, `relations[i]`, `declaration`) | TYPED | TYPED (7/7 + nested) | n/a (JSON) | **RAW `TypeError`** on `evidence_class=[]`/`{}` (C2-D1); whole-membership replacement ACCEPTED but self-consistent (no binding exists — see FALSIFIED_HYPOTHESES F2) |
| frozen_population.json | TYPED | n/a (no nested object) | TYPED | TYPED | n/a (JSON) | TYPED, incl. emptied + re-digested (`UNIT_DISPOSITION_BIJECTION`) and overlapping `quality`/`operational` + re-digested (`FROZEN_POPULATION`) |
| ranking_inputs.jsonl | TYPED | TYPED (`scores.<c>` type, `scores={}`) | TYPED | TYPED | TYPED (all 8 shapes) | TYPED (extra score key alone → `RECOMPUTATION_MISMATCH`); universe is unbound (C2-D4) |
| candidate_outputs.jsonl | TYPED | n/a | TYPED | TYPED | TYPED (all 8 shapes + `null` row) | **ACCEPTED** for a wholesale disjoint candidate universe (C2-D4) |
| arm_outputs.jsonl | TYPED | n/a | TYPED | TYPED | TYPED (all 8 shapes) | **ACCEPTED** for a wholesale foreign arm set (C2-D3) |
| ranked_outputs.jsonl | TYPED | TYPED (`ranking[i]`) | TYPED | TYPED | TYPED (all 8 shapes + scalar last row) | TYPED |
| unit_dispositions.jsonl | TYPED | TYPED (`attempts[i]`) | TYPED | TYPED | TYPED (all 8 shapes) | **RAW `TypeError`** on `evidence_class=[]` (C2-D1) |
| frozen_evaluation_inputs.json | TYPED | TYPED (`labels.<u>` type) | TYPED (6/6) | TYPED (6/6) | n/a (JSON) | TYPED (extra label unit → `FROZEN_DENOMINATOR_MISMATCH`) |
| evaluation_envelope.json | TYPED | TYPED (`ranking_artifact_ref`, `evaluation_input_refs[i]`) | TYPED (28/28 declared props) | TYPED (9/9) | n/a (JSON) | **ACCEPTED** for `arm_id`/`comparison_id`/`protocol_id` rewrite (C2-D3) and for nonexistent typed refs (C2-D5) |
| evaluation_report.json | TYPED | n/a | TYPED (12/12 declared props) | TYPED (12/12) | n/a (JSON) | **ACCEPTED** for a forged `digest` (C2-D2) |
| result.json | TYPED | n/a | TYPED (6/6) | TYPED (6/6) | n/a (JSON) | **RAW `TypeError`** on an added `evidence_class=[]` (C2-D1); every in-contract edit TYPED |
| artifact_manifest.json | TYPED | TYPED (`entries[i]`) | TYPED | TYPED | n/a | all 21 manifest attacks TYPED (extra/missing top key, entry key/producer/kind/schema_version/digest/path, extra + removed + duplicate `entries` element, wrong `registry_digest`/`run_shape`/manifest `schema_version`) |

Cross-cutting document replacement (each JSON artifact replaced by `null` / array / string / bool
/ number, canonical bytes, digest repaired): **all 35 TYPED** (`UNSUPPORTED_SCHEMA_VERSION` for
artifacts with a payload-local `schema_version`, `INVALID_ARTIFACT_PAYLOAD` otherwise).

## FALSIFIED_HYPOTHESES

- **F1 — "some artifact still accepts an undeclared key at some depth" (the J-R3 residual).**
  FALSIFIED at `15679b9d`. Every one of the 14 artifacts refused a re-digested undeclared key at
  top level and at every nested object the schemas close (`treatment`, `pinned_controls`,
  `pinned_controls.<field>`, `input_modalities[i]`, `provenance_refs[i]`, `members[i]`,
  `byte_identity`, `relations[i]`, `relations[i].declaration`, `labels.<unit>`, `entries[i]`,
  `attempts[i]`, `ranking_artifact_ref`, `evaluation_input_refs[i]`). The J-R3 commit message
  claim of full key closure holds for the schema-declared surfaces.
- **F2 — "a re-digested, schema-valid but semantically different artifact is refused by some
  layer."** PARTIALLY FALSIFIED, and deliberately recorded as *not* a payload-closure defect where
  no binding exists. Replacing `source_split.json` membership wholesale (`source-a`/`source-b` →
  `ghost-a`/`ghost-b`, `relations_digest` consistent with `relations: []`) verifies ACCEPTED
  because no other artifact in this run references source occurrence/revision identity at all —
  the substituted document is a different *valid* split, not a contradictory one. Same class:
  renaming one descriptor's `capability_id`. These are representability observations, not
  malformed-payload accepts.
- **F3 — "wrong types for declared fields are accepted somewhere."** FALSIFIED: 100 typed
  wrong-type attempts (top-level/row-level over every declared property of every artifact plus 30
  nested positions) all raised a typed `Gate1Error`, overwhelmingly `INVALID_ARTIFACT_PAYLOAD`
  from the shipped-schema layer.
- **F4 — "missing required fields are accepted / raise raw exceptions."** FALSIFIED: 100 typed
  refusals, including one-at-a-time removal of every `required` property of all 13 non-manifest
  artifacts plus nested required keys.
- **F5 — "empty arrays / empty strings / zero / negative slip through a minimum."** FALSIFIED for
  schema minimums: `arm_ids=[]`, `members=[]`, `treatment.values=[]`, `attempts=[]`,
  `input_modalities=[]`, `provenance_refs=[]`, `labels={}`, `scores={}`, all `minLength:1`
  strings, `accounted_units=-1`, `accounted_units=1.5`, `byte_count=-1`, duplicate
  `quality_unit_ids` → all typed. `accounted_units=0` is schema-legal and is still refused
  semantically (`RECOMPUTATION_MISMATCH`).
- **F6 — "a malformed JSONL row is only caught at position 0."** FALSIFIED: malformed rows at
  positions 0, 1 and last were each refused for every one of the 6 JSONL artifacts; so were an
  empty stream, a stream with only `\n`, a non-object row, a `null`/scalar row, a trailing blank
  line, CRLF line endings, a missing final LF, a trailing space, and duplicate keys inside one
  line (the last three as `NON_CANONICAL_ARTIFACT_BYTES`).
- **F7 — "the manifest itself is the last unvalidated trust anchor" (L04-02 residual).**
  FALSIFIED at this SHA: the manifest is validated against `artifact_manifest.v1` at load
  (`artifacts.py:386-387`) before the hand-written entry checks, so every manifest mutation I
  tried is typed.

## CONFIRMED_DEFECTS

### C2-D1 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:138
- INVARIANT_AT_RISK: every malformed persisted payload must be refused with a named
  `Gate1Error.code` (closed error vocabulary), including on the verifier's *first* payload check;
  a raw Python exception makes the refusal un-machine-readable and makes the entire typed
  schema/closure surface unreachable for that run.
- REPRODUCTION: `/tmp/c2/run_all.py` family `family_evidence_class` and `/tmp/c2/run_fourth`
  probe (see EVIDENCE for a self-contained snippet). In any JSON/JSONL artifact, add a key
  `evidence_class` whose value is a container (`[]`, `{}`), re-serialize canonically, recompute
  the manifest entry digest, call `verify_run`.
- OBSERVED: raw `TypeError: cannot use 'list' as a set element (unhashable type: 'list')`
  (or `'dict'`) escaping `verify_run`. Reproduced from `source_split.json` (relation and
  declaration position), `unit_dispositions.jsonl` row 0, `capability_descriptors.jsonl` row 0 and
  `result.json`. `_verify_evidence_classes` (verify.py:134-139) is called at verify.py:501,
  i.e. *before* `_verify_payload_versions` (502) and `_verify_payload_schemas` (503), so the
  malformed value reaches a `frozenset` membership test with no `isinstance` guard.
  `int`/`bool`/`None` values are refused correctly with `INVALID_EVIDENCE_CLASS`.
- EXPECTED: `Gate1Error(INVALID_EVIDENCE_CLASS)` for any non-string or out-of-vocabulary value.
- SUGGESTED_BOUNDED_FIX: `if not isinstance(item["evidence_class"], str) or item["evidence_class"]
  not in _EVIDENCE_CLASSES: _fail("INVALID_EVIDENCE_CLASS", ...)`.
- PRIOR_ART_OVERLAP: already reported by concurrent lanes `C7-nonclaim-leakage.md`
  (`D-C7-7`, same line and same root cause) and `L07-mode-guards.md` (TypeError table, T4).
  Reported here because it is independently reproduced at `15679b9d` and is still live.

### C2-D2 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:63-67,537-556
- INVARIANT_AT_RISK: `evaluation_report.json.digest` identifies the report content it is stored
  with. It is the only declared digest field in the run that the verifier never recomputes
  (`source_split.relations_digest`, `frozen_population.digest` and
  `evaluation_envelope.ranking_artifact_digest` are all recomputed and reject forgery), so a
  re-digested report can carry a false self-digest.
- REPRODUCTION: `/tmp/c2/run_all.py` `semantic::evaluation_report.digest forged`; rewrite
  `evaluation_report.json["digest"]` to `"0"*64` (or `sha256_hex({"forged": true})`), recompute
  the manifest entry digest, verify.
- OBSERVED: ACCEPTED → `{"execution_status":"SUCCEEDED","validity":"VALID","outcome":"PASS",
  "metric_name":"mean_label","metric_value":0.9,"accounted_units":2,"label_version":"labels-v1"}`.
  `_EVALUATION_REPORT_KEYS` (verify.py:63-67) closes the key set and lines 540-556 cross-check
  `execution_status`, `metric_name`, `metric_value`, `outcome`, `validity`, `conclusion`,
  `threshold`, `comparison`, `label_version`, `accounted_units` — `digest` is never read.
  The producer computes it as `sha256_hex(document)` over the report material excluding
  `conclusion`/`digest` (`evaluation.py:156-180`).
- EXPECTED: `RECOMPUTATION_MISMATCH` when `digest` differs from the recomputed report document.
- SUGGESTED_BOUNDED_FIX: recompute the report preimage from the verifier-derived fields and
  compare, or remove the field from the closed key set; the shipped fixture hardcoding
  `"digest": "a"*64` must be updated in lockstep.
- PRIOR_ART_OVERLAP: `L05-ranking-evaluation.md` D8 (rated MINOR there, at base `187baad5`);
  still live at `15679b9d`.

### C2-D3 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:505-506,517-519 (comparison.py:114-180; descriptors.py:104-120)
- INVARIANT_AT_RISK: the arm identity of a verified run is single-valued. `comparison.json`
  `arm_ids` is the preregistration; it must name exactly the arms the sealed ranking and
  `arm_outputs.jsonl` carry, and the evaluation envelope must not name a third set.
- REPRODUCTION: `/tmp/c2/run_all.py` semantic family + `/tmp/c2/run_extra.py` cross-artifact
  family + `/tmp/c2/results_consistent.json`. Individually re-digested: (a) `comparison.json`
  `arm_ids` → `["ghost-arm-x","ghost-arm-y"]`; (b) `arm_outputs.jsonl` → two foreign arms;
  (c) `evaluation_envelope.json` `arm_id` → `"ghost-arm"`; (d) `evaluation_envelope.json`
  `comparison_id`/`protocol_id` → values matching no other artifact; (e) one descriptor's
  `capability_id` duplicated onto another row; (f) consistently: `ranking_inputs.jsonl` gains an
  arm row and `ranked_outputs.jsonl` gains the matching sealed row while `comparison.json` still
  declares exactly 2 arms (envelope digest rebound).
- OBSERVED: (a)-(e) ACCEPTED, each reaching `PASS`. For (f) the recomputation agrees and the run
  verifies ACCEPTED with a 3-arm sealed ranking under a 2-arm preregistered comparison.
  `_verify_comparison` only checks descriptor *count* against `arm_ids`; `validate_comparison`
  (comparison.py:119-176) compares material projections, never identities; `_recompute_ranking`
  (verify.py:411-435) only compares the two ranking files to each other; nothing compares
  `arm_ids`, `arm_outputs.jsonl` row ids, ranking row `arm_id`s or the envelope `arm_id`.
- EXPECTED: `RECOMPUTATION_MISMATCH` (or `COMPARISON_ARM_COUNT_MISMATCH`) when the sealed
  ranking's arm set, `arm_outputs.jsonl`'s arm set and `comparison.arm_ids` are not identical, and
  when `evaluation_envelope.arm_id`/`comparison_id`/`protocol_id` disagree with `comparison.json`;
  duplicate descriptor `capability_id`s rejected (`INVALID_DESCRIPTOR_IDENTITY`).
- SUGGESTED_BOUNDED_FIX: derive the arm set once (from `comparison.json`) and require
  `{row["arm_id"] for row in ranking_inputs} == {row["arm_id"] for row in ranked_outputs} ==
  {row["arm_id"] for row in arm_outputs} == set(comparison.arm_ids)`, require
  `envelope["arm_id"] in set(comparison.arm_ids)` and
  `envelope["comparison_id"]==comparison["comparison_id"]`; reject duplicate
  `capability_id`/`capability_revision` pairs.
- PRIOR_ART_OVERLAP: `L02-descriptor-semantics.md` H12 observed the `arm_ids` half and recorded
  it as an out-of-scope observation at `187baad5`; this lane confirms it is still live at
  `15679b9d` and extends it to `arm_outputs.jsonl`, the envelope identity fields and duplicate
  descriptor identity.

### C2-D4 | SEVERITY=CRITICAL | FILE=src/gate1/verify.py:38-43,503,513-514,517-519
- INVARIANT_AT_RISK: the sealed ranking covers exactly the declared frozen candidate universe
  (`candidate_outputs.jsonl`) and query grid; plan Review Focus 5 requires a re-digested but
  semantically forged ranking to fail at the recomputation boundary. This is the one channel found
  here that defeats that named invariant: a re-digested sealed ranking whose universe no artifact
  declares passes the recomputation boundary and verifies `PASS`. Severity is rated above L05's
  IMPORTANT because the identical channel survives the J-R3 schema-closure repair and the
  consistent-recomputation variant shows the producer/verifier pair has no universe contract at
  all; the parent may reconcile the two ratings.
- REPRODUCTION: `/tmp/c2/run_all.py` `semantic::candidate_outputs declares a disjoint universe`
  and `/tmp/c2/results_consistent.json` `multi::sealed ranking ranks a candidate absent from
  candidate_outputs.jsonl` / `multi::sealed ranking has a query absent from every declaration`.
  (a) replace `candidate_outputs.jsonl` with `[{"candidate_id":"ghost-1"},{"candidate_id":"ghost-2"}]`
  and repair the digest; (b) add `scores["ghost-cand"]=0.99` to a `ranking_inputs` row and prepend
  `"ghost-cand"` to the matching `ranked_outputs` ranking, rebinding the envelope digest;
  (c) append a `ghost-q` row to both ranking files.
- OBSERVED: all three ACCEPTED → `PASS`. `candidate_outputs.jsonl` and `arm_outputs.jsonl` are
  never read for content anywhere in `verify_run` (they appear only in `_PRE_EVALUATION_ARTIFACTS`
  at verify.py:38-43, schema-validated at 503 and key-walked by the label firewall at 513-514),
  and `_recompute_ranking` only compares the two ranking files against each other, so the
  universe is whatever the ranking rows themselves claim.
- EXPECTED: `RECOMPUTATION_MISMATCH` when a ranking row names a candidate outside
  `candidate_outputs.jsonl` or the candidate set of a row is not the frozen universe.
- SUGGESTED_BOUNDED_FIX: build `declared_candidates = {row["candidate_id"] for row in
  candidate_outputs}` and require every `scores` key and every `ranking` entry to be in it (and
  require the union over queries to equal it); record a declared query universe or state the
  residual explicitly.
- PRIOR_ART_OVERLAP: `L05-ranking-evaluation.md` D5 (IMPORTANT, base `187baad5`) reports the same
  channel including the fixture inconsistency (`test_framework_verifier.py:74`); reproduced here
  at `15679b9d` after the J-R3 schema-closure repair, with the additional
  consistent-recomputation and undeclared-query variants.

### C2-D5 | SEVERITY=MINOR | FILE=src/gate1/descriptors.py:160-163,173-184 (verify.py:507-508)
- INVARIANT_AT_RISK: the evaluation envelope's typed references resolve to real artifacts of the
  run (the registry is the trust anchor).
- REPRODUCTION: `/tmp/c2/run_third.py` `envelope::ranking_artifact_ref.artifact_id = ghost_artifact`
  / `envelope::evaluation_input_refs[0].artifact_id = ghost_input`; rewrite
  `evaluation_envelope.json` accordingly and repair the digest.
- OBSERVED: both ACCEPTED → `PASS`. `validate_envelope` checks only that each ref is a one-key
  object of the right tag with a non-empty string value; nothing resolves `artifact_id`
  against `SYNTHETIC_V1_SPECS`, and `evaluation_input_refs[0].artifact_id = "ghost_input"` is
  accepted too.
- EXPECTED: a dangling reference refused (`DANGLING_ARTIFACT_REFERENCE` /
  `INVALID_SEALED_RANKING_REFERENCE`), and `ranking_artifact_ref.artifact_id` required to be the
  artifact that owns the recomputed digest.
- SUGGESTED_BOUNDED_FIX: resolve `artifact_id` against `registry.expected_paths`/artifact ids in
  `validate_envelope` (or in `verify_run` after the registry is known) and require
  `ranking_artifact_ref.artifact_id == "ranked_outputs"`.
- PRIOR_ART_OVERLAP: `L05-ranking-evaluation.md` `RESIDUAL_RANKING_ARTIFACT_REF` / D10 (MINOR)
  covers `ranking_artifact_ref`; the `evaluation_input_refs` variant is added here.

### C2-D6 | SEVERITY=MINOR | FILE=src/gate1/canonical.py:21-34,55-70 (via artifacts.py:314,427)
- INVARIANT_AT_RISK: a malformed artifact payload must surface as a typed `Gate1Error`; resource
  exhaustion during the re-read must not escape as an untyped crash.
- REPRODUCTION: `/tmp/c2/run_third.py` recursion probes (or
  `raw_write=lambda root, raw: b"["*60000 + b"]"*60000` on any JSON artifact / `+ b"\n"` on any
  JSONL artifact, with the manifest digest repaired).
- OBSERVED: raw `RecursionError: maximum recursion depth exceeded` from
  `verify_run` → `artifacts.load_closed_run:427` → `artifacts._decode:314` →
  `canonical.canonical_json_loads:66` → `canonical_json_bytes:34` → `validate` (canonical.py:21-29).
  `canonical_json_bytes` catches `(TypeError, ValueError, UnicodeError)` (line 42) but
  `RecursionError` is a `RuntimeError`, so it escapes; `json.loads`'s own C scanner survived the
  depth, the canonical round-trip check is what blows the stack.
- EXPECTED: a typed refusal (e.g. `NON_CANONICAL_ARTIFACT_BYTES` or
  `INVALID_ARTIFACT_PAYLOAD`) or a documented depth bound on artifact nesting.
- SUGGESTED_BOUNDED_FIX: bound the structural depth in `canonical_json_bytes`/
  `canonical_json_loads` (explicit iterative walk or a depth counter raising
  `NON_CANONICAL_VALUE`), and add `RecursionError` to the caught exceptions at canonical.py:42
  and canonical.py:69.
- PRIOR_ART_OVERLAP: `L01-label-firewall.md` D4 reports the adjacent untyped-recursion class in
  `lineage.py` (node payloads / `_freeze` / `_parsed_json`); this finding is the separate
  artifact-decode path reached from `verify_run` itself.

## EVIDENCE

- Baseline health at `15679b9d`: `PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest
  tests/gate1 -q` → **500 passed in 1.92s** (exit 0). Every defect below is a live gap in a green
  suite.
- Base run root: `run_synthetic(spec(), /tmp/c2/base)` where `spec()` is copied verbatim from
  `tests/gate1/integration/test_synthetic_roundtrip.py:17-37`; the root verifies with
  `report["outcome"] == "PASS"` before any attack.
- Probe scripts (all outside the repo; each honours `C2_SRC` to pin the import root):
  `/tmp/c2/harness.py` (root copy + canonical rewrite + manifest re-digest + verify),
  `/tmp/c2/run_all.py` (320 attacks), `/tmp/c2/run_extra.py` (58), `/tmp/c2/run_third.py` (53),
  the inline wave-4 probes (17, results in `results_fourth.json`), and
  `/tmp/c2/run_consistent.py` (5 consistently re-digested cross-artifact attacks + 1 no-op control
  that verifies ACCEPTED, proving the rewrite pipeline is sound).
  Re-run e.g. `C2_SRC=/tmp/c2/pristine/src PYTHONPATH=/tmp/c2/pristine/src
  .venv-gate1/bin/python /tmp/c2/run_all.py`.
- Result files: `/tmp/c2/results.json`, `results_extra.json`, `results_third.json`,
  `results_fourth.json`, `results_consistent.json`, `results_multi.json`.
- Totals (control excluded): `REJECTED_TYPED=425 ACCEPTED=20 RAW_EXCEPTIONS=8 ATTEMPTS=453`.
  ACCEPTED breakdown: C2-D2 ×2, C2-D3 ×11, C2-D4 ×3, C2-D5 ×2, plus 2 recorded as
  FALSIFIED_HYPOTHESES F2 (self-consistent source-split / descriptor-identity replacement).
  RAW breakdown: C2-D1 ×6 (list/dict `evidence_class` in `source_split`, `unit_dispositions`,
  `capability_descriptors`, `result`), C2-D6 ×2.
- Self-contained reproduction of the top finding (no harness):

  ```bash
  cd <worktree> && PYTHONPATH=src .venv-gate1/bin/python - <<'PY'
  import hashlib, json, shutil, tempfile
  from pathlib import Path
  from gate1.control import run_synthetic
  from gate1.canonical import canonical_json_bytes
  from gate1.verify import verify_run

  spec = {"mode":"SYNTHETIC","comparison_id":"cmp-1","protocol_id":"proto-1",
          "arm_ids":["arm-a","arm-b"],"query_ids":["q1"],"candidate_ids":["c1"],
          "scores":{"arm-a":{"q1":{"c1":0.9}},"arm-b":{"q1":{"c1":0.1}}},
          "labels":{"u1":0.9},"label_version":"labels-v1","metric_name":"mean_label",
          "threshold":0.5,"comparison":">=","execution_status":"SUCCEEDED"}
  root = Path(tempfile.mkdtemp()) / "run"
  run_synthetic(spec, root)
  doc = json.loads((root / "source_split.json").read_text())
  doc["relations"] = [{"left":"source-a","right":"source-b","relation_class":"MATCHED",
                       "evidence_class":[],"threshold":0.5,"review_rule":"r","declaration":None}]
  raw = canonical_json_bytes(doc)
  (root / "source_split.json").write_bytes(raw)
  m = json.loads((root / "artifact_manifest.json").read_text())
  for e in m["entries"]:
      if e["path"] == "source_split.json":
          e["digest"] = hashlib.sha256(raw).hexdigest()
  (root / "artifact_manifest.json").write_bytes(canonical_json_bytes(m))
  try:
      verify_run(root)
      print("ACCEPTED")
  except Exception as exc:
      print(type(exc).__name__, exc)   # -> TypeError: cannot use 'list' as a set element
  PY
  ```

- No repo file was modified by this lane: `git status --porcelain` shows only this memo (plus the
  untracked memos of concurrent lanes). The only product paths read were `src/**`, `schemas/**`
  and `tests/**`; the only writes were `/tmp/c2/**` plus this lane memo.
- **Blob-pinned re-verification (important, because the shared worktree moved during this lane).**
  All four waves and the consistent-multi-artifact probes were re-run against a pristine copy of
  the committed blobs (`C2_SRC=/tmp/c2/pristine/src PYTHONPATH=/tmp/c2/pristine/src …`, where
  `/tmp/c2/pristine/src` is a copy of `src/` with
  `git show HEAD:src/gate1/schema_validator.py` restored, plus a copy of `schemas/`), and every
  script printed `gate1 root: /tmp/c2/pristine/src/gate1/verify.py` before running. Counts were
  identical to the in-worktree runs: 320/58/53/17/5 with the same ACCEPTED and RAW sets, and each
  named defect (C2-D1..C2-D6) reproduced individually.
- **PROCESS OBSERVATION FOR THE PARENT (not a C2 finding).** At 19:04:54 local — i.e. *after*
  every probe run in this lane — `src/gate1/schema_validator.py` became **modified in the shared
  worktree** (`git status --porcelain` → ` M src/gate1/schema_validator.py`, +12/-1: `integer` now
  accepts a zero-fractional-part float). HEAD is still `15679b9d`, so that change is uncommitted
  and outside this lane's `BASE_SHA` evidence. This matters for every concurrent READ-ONLY lane: a
  lane that re-runs its probes now imports different `schema_validator` semantics than the
  committed contract at `15679b9d`. My evidence is pinned to the committed blobs (see the
  blob-pinned re-verification above); a re-runner must pin the blob the same way or the numbers
  are not reproducible. No C2 finding depends on the changed `integer` rule.
