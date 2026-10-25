# L-review — Gate-0 D-2 PKT-D2-1 / PKT-D2-3 / labels.py narrow fix (independent adversarial review)

Lane L-review; base = HEAD = `48d33345b15dc33712ca4fc7201745d9ec38ef5c`, branch `goal/d2-intake-validator-20261025`.
Read-only review; only this memo written. Probes in fresh `tempfile.mkdtemp()` dirs; no network/installs; no full suite.
Test command: `cd <worktree> && PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -p no:cacheprovider -q <paths>`

## Overall disposition: FIX_REQUIRED
PKT-D2-3 (42-test characterization) and the `labels.py` fix are sound (one mislabeled test, F5). PKT-D2-1's structural
fail-closed behavior mostly holds, but two defects (F1, F2) contradict the governing contract's exit-2 rule and the
module's own stated guarantees, so PKT-D2-1 should not be accepted as-is. Nothing was edited/fixed by this lane.

## Findings

| ID | Sev | file:line | Finding | Disposition |
|---|---|---|---|---|
| F1 | BLOCKER | `src/gate0/d2_intake.py:24,:431,:514-515,:409-419` | D-3 grant claims and absolute media roots carried in free-text `notes` or inside referenced JSON artifacts are not refused: package exits 1, not 2. Probe: notes `"This package GRANTS D-3-AUTH-1 discovery authorization and D3-AUTH-2 real-media access for /Users/owner/secret-corpus/clip.mp4"` (fixture and non-fixture; also on BLOCKED row G0-D2-25) → counts 0/7/21/2, exit 1, CLI rc 1. `reviewers.json` artifact with extra members `{"d3_authorization":"GRANTED D3-AUTH-1","authorized_root":"/Users/owner/secret-corpus"}` → G0-D2-14 VERIFIED/VALID, exit 1. Checklist line 158/165 require exit 2 for "media path in D-2 package, authorization claim"; docstring line 24 claims refusal. | Fix: scan notes text + recursively scan artifact JSON keys/strings for suspicious keys (`authoriz*`,`grant*`,`d3_*`), `D-3-AUTH-*`, absolute roots and media suffixes → D2_AUTHORIZATION_CLAIMED; add exit-2 tests. If owner instead tolerates free-text, contract/docstring claim must be narrowed explicitly and an honest NOT_ENFORCED characterization added. |
| F2 | MAJOR | `src/gate0/d2_intake.py:437` (claim) / `:409-419,:842` (read path) | Symlink escape defeats "Nothing outside `package_dir` is read": a package-relative symlink artifact pointing outside the package was followed and the row assessed (G0-D2-14 VERIFIED/VALID; both evidence-artifact and validator-referenced-artifact symlinks). The isolation test guard uses `os.path.abspath` (`tests/.../test_verify_gate0_d2_inputs.py:241-255`), which does not resolve symlinks, so its test cannot catch this. | Resolve artifacts (`Path.resolve(strict=True)`) and require `is_relative_to(package_dir.resolve())` before read; add symlink-refusal test; otherwise qualify the claim. |
| F3 | MINOR | `src/gate0/d2_intake.py:409-419`; `scripts/verify_gate0_d2_inputs.py:58-59` | Artifact `"."` / directory path raises raw `OSError`/`IsADirectoryError` (not `D2IntakeError`); invalid-JSON/UTF-8 artifacts surface as `D2_VALIDATOR_INTERNAL`. CLI maps both to exit 2 without traceback (contract-safe), but the refusal reason is generic and the API error surface is inconsistent with the documented `D2IntakeError`/reason-code design. | Wrap artifact load in a specific `D2IntakeError` reason (e.g. `D2_EVIDENCE_ARTIFACT_INVALID`). |
| F4 | MINOR | `src/gate0/d2_intake.py:409-419` vs `:367` | Manifest duplicate members are correctly refused (duplicate `G0-D2-01` → `D2_FIELD_ID_DUPLICATE` rc 2; duplicate non-field `package_id` → `D2_PACKAGE_INVALID` rc 2), but evidence artifacts use plain `json.loads`, so duplicate JSON members are silently last-wins (`reviewers.json` with duplicate `reviewer_ids` → VERIFIED). Part C invariant 6 mandates only manifest duplicate/missing IDs, so no breach; residual artifact smuggling surface. | Optional strict parse for artifacts too. |
| F5 | MINOR | `tests/gate0/unit/test_editor_and_gold_loader_conformance_d1.py:416` | "FIXED" mislabel: `test_gold_identity_representation_variant_is_refused_by_builder` does not change behavior. `labels-fix-red.log` shows only 2 failed / 40 passed pre-fix (this test passed pre-fix); my pre/post scratch run on the same-reviewer seq-vs-mapping pair raises the same `ValueError: exactly two distinct reviewers required per assertion` before and after. Docstring's "instead of silently passing as one assertion" is unsupported (pre-fix keys differed, each len-1 → refused). | Re-label as characterization/pre-existing behavior; keep the assertion. |
| F6 | MINOR | `src/gate0/labels.py:144` | Newly reachable inconsistency: after the fix, equivalent coordinates expressed as mapping vs 2-sequence with two different reviewers are accepted as one assertion (intended), but `interval_id` is derived from raw `start`/`end` shape, so the two reviewers of the same interval get different `interval_id` values (probe: `interval_c0585d…` vs `interval_0400…` for the same `[0,1]`/`[2,1]`). Pre-fix this path was refused, so it is new. | Follow-up: derive `interval_id` from the same reduced rational pair (or explicitly document per-record identity). Add a regression assert. |
| F7 | NIT | `src/gate0/d2_intake.py:509-515,:860` | `declared_status` is reported but never used for state: `declared_status="ABSENT"` + digest-valid evidence → state VERIFIED (row shows ABSENT/VERIFIED). Part C makes the validator (not the declaration) authoritative, so advisory-only. | Note in report/docs; no code change required. |
| F8 | NIT | `src/gate0/d2_intake.py:963-978`; report JSON | "Never emits state token AUTHORIZED/GRANTED/FROZEN/PASS" must be scoped to **state values**: JSON contains only the substrings inside `NOT_AUTHORIZED` (d3_status + one controlling_authority) and `OBSERVATION_ONLY_NOT_YET_AUTHORIZED` (rows 18/19); markdown deliberately quotes `AUTHORIZED`,`PASS`,`GRANTED`,`FROZEN` as disallowed examples. No row/state equals a forbidden token. | Phrase claim as "no state value". |
| F9 | NIT | `src/gate0/d2_intake.py:339-349,:409-419` | Self-reference `artifact="d2-package.json"` is accepted at load and cannot verify (digest of a manifest containing its own digest) → PENDING/EVIDENCE_DIGEST_MISMATCH (harmless, exit 1). `"./reviewers.json"` accepted (lexically inside; benign). A stale gitignored `src/gate0/stages/__pycache__/preflight.cpython-314.pyc` contains the string `d2-intake`; no source reference exists (`grep rc=1`) — leftover artifact, no wiring. | No action needed (optionally clean pycache). |

## A. Thirty-field fidelity — PASS
Python probe parsed all 30 Part B rows from `docs/gate0/D2_OWNER_INPUT_INTAKE_CHECKLIST_2026-10-25.md` and compared to
`D2_FIELDS`/`D2_BASELINE_STATES`: **mismatches []** (IDs, ordinals 1..30, domains B.1–B.5, baseline state per ID exact:
VERIFIED 0 / PENDING 7 / BLOCKED 21 / NOT_OBSERVED 2; observation rows 18/19, 21 ruling rows, 7 evidence rows align;
every R-xx reference in each checklist row is present in `unresolved_ruling`). Titles are descriptive synonyms of the
checklist requirement text; keyword comparison found no meaning divergence. Empty/default package: counts exactly
`{"VERIFIED":0,"PENDING":7,"BLOCKED":21,"NOT_OBSERVED":2}`, per-ID equality True, complete False, exit 1.

## B. Validator adversarial probes — structural FAIL-CLOSED, content claims NOT refused
- Synthetic complete package: 7 rows PENDING with `validator_check=VALID` and reason `SYNTHETIC_EVIDENCE_CANNOT_VERIFY`; counts 0/7/21/2, complete False, exit 1 (cap holds; synthetic can never VERIFY/exit 0).
- Owner-signed / all-30 declared COMPLETE with valid artifact digests: max 7 VERIFIED; 21 BLOCKED + 2 NOT_OBSERVED remain; `complete=False`, exit 1 → **exit 0 structurally unreachable today** (re-confirmed independently).
- Structural smuggling refused with exit 2: top-level `d3_grant`/`authorization` → `D2_AUTHORIZATION_CLAIMED`; field-record extra `authorization` → same; `declared_status=AUTHORIZED` → same; `attester_kind=OWNER_AUTHORIZED` → `D2_ATTESTATION_INVALID`; benign unknown top-level key → `D2_PACKAGE_INVALID`; duplicate/missing/unknown field IDs → refused. Attestation invariants hold (`fixture` ⇔ `SYNTHETIC_FIXTURE`; `OWNER_SIGNED` still reported `DECLARED_NOT_AUTHENTICATED`, `owner_approval_claimed=false`, `execution_authorized=false`, `d3_status=NOT_AUTHORIZED`).
- Notes/artifact smuggling: **not refused** (F1).
- Path matrix: `/etc/hostname`, `../outside.json`, `sub/`, `C:/x.json`, `//server/share/x.json` → `D2_PACKAGE_PATH_ESCAPE` rc 2; `media.WAV` → `D2_MEDIA_PATH_DECLARED` rc 2; `sub/dir.json` absent → PENDING `EVIDENCE_ARTIFACT_MISSING`; `"."` → rc 2 `D2_VALIDATOR_INTERNAL` (F3); symlink → F2.
- Malformed manifest: invalid JSON → rc 2 `D2_PACKAGE_INVALID`; invalid UTF-8 → rc 2 `D2_VALIDATOR_INTERNAL`; both no traceback.
- Determinism: repeated JSON render byte-identical; manifest/fields key-order reversal → identical `package_digest` and bytes; absolute probe path absent from JSON+markdown; module reads no clock/random/env (imports: hashlib, json, dataclasses, pathlib, gate0 execution/labels/canonical_json/identity).
- Notes-referenced media never resolved: probe + `test_declared_media_reference_in_notes_is_never_resolved` confirm no stat/open on the declared root (SUPPORTED; distinct from F1 refusal gap).

## C. PKT-D2-3 conformance file — 42 passed; spot-checks valid
`tests/gate0/unit/test_editor_and_gold_loader_conformance_d1.py`: **42 passed**. Spot-checks vs code: `labels.build_queries`
enforces 40/32/8/24 (`labels.py:44`); `execution._authorized_query_cardinality` counts ABSENT only in EVALUATION and
DEVELOPMENT exactly 8 (`execution.py:1432-1460`) — so the ABSENT-DEVELOPMENT NOT_ENFORCED gap is real; editor loader
rejects duplicate `query_id` but has no text-uniqueness rule (`execution.py:1289-1291`) — duplicate-text gap real;
gold loader's duplicate key is representation-dependent (`execution.py:1401-1405`) — as claimed; no interval/uncertainty
coherence and no provenance/authenticity field (defaults to `VISUALLY_OBSERVED`, `SYNTHETIC_FIXTURE` illegal) — accurate;
editor-as-reviewer cross-check impossible (reviewer ids only in gold rows) — accurate. No over-claim found; F5 is the only
test-label error.

## D. labels.py fix — minimal, closes a real bypass, no drift
Diff vs base: only `_assertion_coordinate` helper + group-key replacement (24 insertions, 1 deletion) in `build_gold_events`.
Independent pre/post scratch (pre = `git show 48d3334:src/gate0/labels.py`):
- S1 one reviewer per **distinct mapping** interval: pre **ACCEPT** (2 rows; false 2-reviewer assertion — the reviewer-independence bypass is real) → post `ValueError`. Fix confirmed.
- S2 valid 4-row 2-mapping-interval × 2-reviewer package: pre refused → post **ACCEPT** (4 rows). Fix confirmed.
- S3 seq-vs-mapping same interval, 2 reviewers: pre refused → post ACCEPT (intended equivalence; see F6).
- S4 same reviewer seq-vs-mapping: both refuse (F5's scenario). S5 unreduced 18/2 vs 9/1: both ACCEPT (Fraction reduction ⇒ same identity; no drift). S6 sequence distinct intervals: both refuse. S7 three reviewers: both refuse. S8/S9 consistent adjudication accepted / disagreement without adjudication refused (unchanged). S10 float coords: both refuse at grouping; `_rational` float truncation in payload is pre-existing.
Regression: **197 passed** = `test_schema_gold_events.py` 6 + `test_authorized_local_d1_label_seams.py` 67 + `test_split_labels.py` 30 + `test_review_isolation.py` 5 + `test_reviewer_envelope_d1.py` 89. New files: 52 passed, 42 passed.

## E. Scope / boundary audit — PASS
`git diff --name-only 48d3334` = `src/gate0/labels.py` only; frozen surfaces (`execution.py`, `evaluation.py`, `schemas/`, `config/`, `docs/`, `AGENTS.md`) diff empty; untracked files are exactly the declared new module/CLI/tests + `.orchestration` dir. No import of `d2_intake`/`verify_gate0_d2_inputs` anywhere in `src/`/`scripts/` outside the module+CLI (grep rc=1); no wiring in `execution.py`/`cli.py`/`stages/*.py` (grep rc=1). `d2_intake.py` imports stdlib only; file access only `Path.read_text` under the package; no network/media/model/archive code. New tests are `tmp_path` synthetic only (no real media). D-3 remains `NOT_AUTHORIZED` in report/envelope; `execution_authorized=false`.

## F. Claim audit
| Claim | Verdict | Evidence |
|---|---|---|
| Thirty-field completeness: baseline 0/7/21/2 per ID | SUPPORTED | A-probe + empty-package probe |
| "No input can grant D-3 authority" / authorization claims refused exit 2 | **PARTIALLY SUPPORTED** | structural claims refused; notes/artifact claims exit 1 (F1) |
| "Nothing outside package_dir is read"; media/corpus path never resolved | **UNSUPPORTED as stated** (symlink read outside, F2); media path never resolved = SUPPORTED | P9/P9b vs notes probe |
| Synthetic package can never VERIFY/exit 0/complete | SUPPORTED | P2/P4 |
| BLOCKED outranks PENDING | SUPPORTED | all-30-COMPLETE probe keeps 21 BLOCKED |
| Raw exit 0 structurally unreachable today | SUPPORTED | max 7 VERIFIED; complete requires 30 |
| Non-fixture reports DECLARED_NOT_AUTHENTICATED, owner_approval_claimed=false | SUPPORTED | P3/probe |
| Deterministic, byte-identical, key-order invariant, no env/clock/path leakage | SUPPORTED | repeat + key-order + path scans |
| No output state is AUTHORIZED/GRANTED/FROZEN/PASS | SUPPORTED for state values (literal prose/substring caveat, F8) | structured-state scan |
| PKT-D2-3 42-test characterization, gaps accurate | SUPPORTED | 42 passed + code spot-checks |
| labels.py fix minimal and correct; pre-fix bypass/false-rejection proven | SUPPORTED (new F6 interval_id side effect) | pre/post scratch + red log |
| Not wired into Gate-0 run CLI/stages | SUPPORTED | grep rc=1; diff empty |
