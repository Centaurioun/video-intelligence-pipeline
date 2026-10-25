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

## Re-review (task-4) — commit e614783de786217aa426e58ad178ffea83e987d1
Same independent lane; target tree at `e614783` (code/tests committed; only `.orchestration` ledger/evidence uncommitted). Read-only; all probes in fresh `tempfile.mkdtemp()` dirs; only this memo written.
Commands: `git rev-parse HEAD` = `e614783…`; `git diff --name-only 48d3334..HEAD` shows only `src/gate0/d2_intake.py`, `src/gate0/labels.py`, `scripts/verify_gate0_d2_inputs.py`, the two test files + `.orchestration` evidence/ledger — no frozen-surface edits. `PYTHONPATH=src:experiments:scripts <venv>/python -m pytest -p no:cacheprovider -q <files>`.

**Test counts observed:** new suites **106 passed** (`test_verify_gate0_d2_inputs.py` 63 + `test_editor_and_gold_loader_conformance_d1.py` 43); affected existing **197 passed** (6/67/30/5/89); `evidence/review-fix-red.log` = 9 targeted failures pre-fix, green log counts match observed.

| ID | Verdict | Evidence |
|---|---|---|
| F1 | **FAIL (partial)** | Top-level notes and per-field notes now refuse (`D2_PACKAGE_PATH_ESCAPE`/`D2_AUTHORIZATION_CLAIMED`, rc 2, no traceback); artifact values for non-free-text keys and suspicious artifact keys refuse. Residual bypasses: free-text artifact values (`text`/`title`/`rationale`/`description`/`summary`) are exempt from claim-verb scanning, so `{"text":"the owner has granted D-3 execution authorization for the real corpus"}` → rc 1; absolute/media paths used as artifact **mapping keys** (`{"/Users/owner/clip.mp4": true}`) → rc 1; absolute paths glued to other text (`"root=/Users/x/y"`) → rc 1. See N1–N3. |
| F2 | PASS | escaping symlink artifact → rc 2 `D2_PACKAGE_PATH_ESCAPE`, target not read; in-package symlink accepted; `artifact_path` resolves strict + `is_relative_to(root)` + `is_file`. |
| F3 | PASS | directory / invalid-JSON / invalid-UTF-8 artifacts → rc 2 `D2_ARTIFACT_INVALID` (no traceback); genuinely missing artifact stays per-row `PENDING` `EVIDENCE_ARTIFACT_MISSING` exit 1; manifest invalid JSON → `D2_PACKAGE_INVALID` rc 2. |
| F4 | **PASS (partial)** | top-level duplicate members in artifact → rc 2 `D2_ARTIFACT_INVALID`; **nested** duplicate members remain silently last-wins (row VERIFIED, rc 1) — N4. |
| F5 | PASS | conformance test relabelled `CHARACTERIZATION: pre-existing loader asymmetry` (`...:417`), docstring accurate, still asserts the builder refusal; the two genuine pre-fix RED tests remain labelled FIXED. |
| F6 | PASS | mapping-vs-sequence same interval with two reviewers → 2 rows, **one unique `interval_id`** (probe); `interval_id` derives from reduced coordinates (`labels.py:144`). |
| F7 | PASS | `ABSENT` + valid evidence → `PENDING` / `DECLARED_ABSENT_BUT_EVIDENCE_PRESENT`; `COMPLETE`+valid → `VERIFIED`; baseline counts unchanged, exit 1. |
| F8 | PASS | docstring now says "No output state value may ever be …"; report JSON bare-token count 0; markdown's 5 occurrences are the negated warning examples only; no row/state value forbidden. |
| F9 | PASS (accepted, no change) | self-reference remains harmless (`PENDING` `EVIDENCE_DIGEST_MISMATCH`, exit 1); no wiring; stale pyc ignored. |

**New findings**
| ID | Sev | file:line | Finding |
|---|---|---|---|
| N1 | MAJOR | `src/gate0/d2_intake.py:113,:414` (claim docstring `:24-28`) | `_FREE_TEXT_KEYS` exempts free-text artifact values from claim-verb scanning: an explicit D-3 grant claim in `text`/`rationale` (e.g. "the owner has granted D-3 execution authorization for the real corpus") is accepted exit 1, while the module docstring claims authorization claims in referenced artifact values are refused. Fix: context-aware claim scan for free text (grant/approve/authorize near authorization/access/execution/corpus/D-3/media nouns) and add exit-2 tests. |
| N2 | MINOR | `src/gate0/d2_intake.py:397-415` (key check `:406-407`) | Artifact mapping keys are only checked against `_SUSPICIOUS_KEY_FRAGMENTS`; an absolute/media path used as a key (`{"/Users/owner/clip.mp4": true}`) is accepted (rc 1). Fix: run `_scan_text_claims(str(key), …, claim_verbs=True)` on every key. |
| N3 | MINOR | `src/gate0/d2_intake.py:372-377,:380-394` | Absolute-path detection is whitespace-token `startswith` only: `"root=/Users/x/y"` (and similarly glued in artifact values) is accepted (rc 1). Fix: regex-search path-like substrings (`(?:^|[\s=:(])(?:/|~/|[A-Za-z]:[\\/])\S+`) inside text, not just token prefixes. |
| N4 | MINOR | `src/gate0/d2_intake.py:491-503` | Artifact duplicate detection checks only top-level `duplicate_keys`; nested duplicate members are last-wins and can reach VERIFIED. Fix: recursive duplicate scan over `_StrictObject` nodes (same walk as `_load_strict_json`). |
| N5 | NIT | `.orchestration/.../evidence/gate0-full-regression-after-review-fixes.log` | Log is truncated mid-run (689 dots ≈ 54%, no summary line): the "full regression" claim is not verifiable from the artifact; affected suites are independently green. |
| N6 | NIT | `src/gate0/d2_intake.py:380-394` | Claim-verb scan over-refuses benign prose in non-free-text artifact values/notes (e.g. "corpus approved for use", "authorized local corpus declaration" → rc 2). Fail-closed trade-off; document or narrow with context words. |

**Re-checked clean:** synthetic cap (7 rows `PENDING`/`VALID` + `SYNTHETIC_EVIDENCE_CANNOT_VERIFY`; counts 0/7/21/2), all-30-`COMPLETE` owner package max 7 `VERIFIED` + 21 `BLOCKED` + 2 `NOT_OBSERVED` (exit 1; exit 0 still structurally unreachable), byte-identical determinism, non-fixture `DECLARED_NOT_AUTHENTICATED`/`owner_approval_claimed=false`/`execution_authorized=false`/D-3 `NOT_AUTHORIZED`, no frozen-surface edits, `d2_intake` not imported/wired by `execution.py`/`cli.py`/`stages/` (grep rc=1), tests synthetic tmp_path only. Isolation-guard change (ancestors of package root allowed): production code never converts note/declared text into a filesystem path (`notes` only scanned/stored; paths only from lexically-validated artifact names), and the new notes/media-root refusal happens before any filesystem op — so "never resolve a declared media root" is not weakened; the guard is only slightly less strict for ancestor-directory stats required by `Path.resolve`.

**Overall: FIX_REQUIRED** — narrow follow-up: N1 (free-text claim scan) + N2/N3 (key & embedded-path scanning), N4 (recursive artifact duplicate scan), N5 (evidence log). F2/F3/F5/F6/F7/F8/F9 verified fixed; no regression observed (106 + 197 green).

## Round-3 verification (task-5) — commit 78b0805f3690bd53b332f3eda7cfa3ef4f4af4fa
Read-only lane; fresh `tempfile.mkdtemp()` scratch packages; only this memo written. `git diff e614783..HEAD` = `src/gate0/d2_intake.py` (+88/-26), `tests/gate0/unit/test_verify_gate0_d2_inputs.py` (+70) + evidence logs; frozen-surface diff (`execution.py`, `evaluation.py`, `cli.py`, `schemas`, `config`, `docs`, `AGENTS.md`) = 0 files; no `d2_intake`/CLI wiring in `execution.py`/`cli.py`/`stages` (grep 0).

**Test counts observed:** new suites **111 passed**; affected existing **197 passed**; `review-round2-red.log` 5 failures → green matches.

| Item | Verdict | Fresh-probe evidence |
|---|---|---|
| N1 | **PASS** | free-text value, nested value, notes on BLOCKED row, split-line and long-gap notes all refuse `D2_AUTHORIZATION_CLAIMED`/`D2_PACKAGE_PATH_ESCAPE` exit 2; residual heuristic evasions → N9. |
| N2 | **PASS** | absolute/media mapping keys refuse: trailing space, glued `root=/Users/x`, and array-of-mapping keys (`D2_PACKAGE_PATH_ESCAPE`); fullwidth key caught via media suffix. |
| N3 | **PASS** | glued/token paths (`root=`, `prefix=`, `(`) refuse `D2_PACKAGE_PATH_ESCAPE`; fullwidth and single-backslash forms not refused (N9). |
| N4 | **PASS** | nested-object and array-object duplicate members → `D2_ARTIFACT_INVALID` exit 2; top-level unchanged. |
| N6 | **PASS** | pinned benign prose ("corpus approved for use; authorized local corpus declaration"; "authorized visitor approved the room layout") accepted; broader over-refusal → N8. |

**Re-confirmed fixed:** F1 (notes/artifact keys/values refuse exit 2; refusal stdout is clean JSON, stderr empty), F2 (symlink escape refused, target not read), F3 (directory/invalid-JSON artifact → `D2_ARTIFACT_INVALID`; missing artifact stays per-row `PENDING` `EVIDENCE_ARTIFACT_MISSING`), F4 (nested duplicates now refused). Unchanged invariants: synthetic cap 7 `PENDING`/`VALID` + `SYNTHETIC_EVIDENCE_CANNOT_VERIFY` (0/7/21/2), all-30-`COMPLETE` owner max 7 `VERIFIED` + 21 `BLOCKED` + 2 `NOT_OBSERVED` (exit 1; exit 0 unreachable), D-3 `NOT_AUTHORIZED`/`DECLARED_NOT_AUTHENTICATED`/`owner_approval_claimed=false`/`execution_authorized=false`, no frozen-surface edits, no wiring.

**Residual / new findings**
| ID | Sev | file:line | Finding |
|---|---|---|---|
| N7 | MINOR | `src/gate0/d2_intake.py:421-429` | Artifact mapping keys are checked for suspicious fragments/absolute/media but **not** `_D3_CLAIM_TOKEN`/`_is_grant_claim`: `{"d-3-auth-1":"GRANTED"}` accepted exit 1 (package still carries a D-3 token claim). Fix: run the D-3-token + grant-pair scan on `key_text`. |
| N8 | MINOR | `src/gate0/d2_intake.py:109-113,:392-411` | Target nouns too broad for free text: legitimate content refused `D2_AUTHORIZATION_CLAIMED` exit 2 — e.g. editor query text "the authorized stunt coordinator approved the execution of the jump", notes "owner approved the execution environment"/"processing approved by owner". Fail-closed, but valid D-2 query/evidence wording is rejected; narrow target for free-text leaves or document the trade-off. |
| N9 | NIT | `src/gate0/d2_intake.py:121-124,:382-411` | Heuristic evasions accepted exit 1: claim split across newlines ("owner granted\nthe real corpus"), verb synonyms outside `_CLAIM_VERB` ("cleared", "permits"), verb→target gap >~60 chars, spaced token ("D 3 AUTH 2"), fullwidth-slash and single-backslash paths. No real media/root becomes reachable (media suffix still caught); textual-bypass note, not a revocation. |
| N5 | NIT (open) | `.orchestration/.../evidence/gate0-full-regression-after-review-fixes.log` | Still truncated: 744 bytes ending at 54%, no summary line — "full regression" remains unverifiable from the artifact; affected suites green independently. |

**Overall: ACCEPT_WITH_FIXES** — N1/N2/N3/N4/N6 PASS and F1–F4 re-confirmed fixed, no regression (111 + 197 green). Recommend before merge: N7 (D-3 tokens/claim pairs in artifact keys), N8 (free-text target narrowing), append final summary for N5. No safety-critical bypass found: no declared root/media path is read or resolved; every explicit standard grant phrasing refuses exit 2.

## Round-4 final verification (task-6) — commit 62e094e4483057259357d9bff922db6630c6f13e
Scope: read-only; only this memo edited. `git diff 78b0805..HEAD` = `src/gate0/d2_intake.py` (+21/-10), test (+30), evidence/ledger/PR_BODY; frozen-surface diff = 0 files; no wiring (grep 0). **Tests observed: new suites 113 passed; affected existing 197 passed.** Full-regression log now complete: `1199 passed in 206.53s` + `exit=0` (N5 closed).

| Item | Verdict | Evidence |
|---|---|---|
| N7 | **PASS** | Mapping keys now run the full `_scan_text_claims`: `{"d-3-auth-1":"GRANTED"}`, `{"owner granted execution":…}`, `{"d3_authorization":…}` → `D2_AUTHORIZATION_CLAIMED`, absolute key → `D2_PACKAGE_PATH_ESCAPE`, all exit 2, clean JSON stdout / empty stderr. |
| N8 | **PASS** (one caveat) | Stated benign probes accepted: editor text "the authorized stunt coordinator approved the execution of the jump", notes "owner approved the execution environment", "corpus approved for use" (exit 1); genuine claims refuse: "granted execution authorization for the real corpus", "approved corpus access", "approved access to the real corpus", "authorized root", "processing/discovery authorization", "D-3 approved" (exit 2). Caveat: notes "owner approved execution" (bare noun, no "authorization") is **accepted** — not pinned by the new test and belongs to N9's paraphrase residual; the round-4 request's "must still be refused" wording is not met, but the PR body makes no such claim. |
| N9 | **PASS (documented)** | Residual heuristic limitation recorded in `PR_BODY.md:190` (split/synonym/spaced-token/paraphrase evasion; cannot grant authority, no media/root resolution). No safety-relevant new finding. |
| N5 | **PASS (closed)** | Log now 1400 bytes ending `1199 passed in 206.53s` / `exit=0`; full Gate-0 regression verified complete. |

**Invariants re-checked:** synthetic cap 7 `PENDING`/`VALID` + `SYNTHETIC_EVIDENCE_CANNOT_VERIFY` (0/7/21/2); all-30-`COMPLETE` owner max 7 `VERIFIED` + 21 `BLOCKED` + 2 `NOT_OBSERVED` (exit 1; exit 0 unreachable); D-3 `NOT_AUTHORIZED`, `owner_approval_claimed=false`, `execution_authorized=false`; no frozen-surface edits; no execution/cli/stage wiring; F1–F4/N1–N4/N6 no regression.
**Overall: ACCEPT** — N7/N8/N5 verified fixed, N9 documented; no new safety-relevant finding. The only inaccuracy is the round-4 request's claim that "owner approved execution" is still refused: it is accepted (heuristic paraphrase class), which grants nothing and changes no report state.
