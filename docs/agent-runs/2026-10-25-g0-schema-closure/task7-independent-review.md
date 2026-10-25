# Task-7 independent review — Gate-0 schema/media closure branch

- Reviewer: independent verifier agent (`closure-reviewer`), separate detached review worktree; no commit access to the Lead worktree.
- Reviewed head: `9fe623ccc799c3b9da59cb8fe64d503a65942879` (`implementation/g0-schema-media-closure-20261025` as published in the Lead worktree).
- Frozen base: `d50bc631a4561775cf0bbd332cdde141e169b050` (PR166 tip). Base is an ancestor of the reviewed head; reviewed head is not on `main` or any backup ref.
- Review checkout: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g0-review-20261025`, branch `review/g0-schema-media-closure-20261025` created from detached `9fe623ccc`; clean at review start.
- Environment: Python `/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` = 3.11.9 (pytest, jsonschema); `ffprobe` 9.0.2 at `/opt/homebrew/bin`; `PYTHONPATH=src`.

## Verdict

**PASS-WITH-FINDINGS.**

The two core claims are independently reproducible: payload-schema validation genuinely closes the 13 Gate-0 artifacts (not vacuously), and the generated-media Task-7 evidence is explicitly a **synthetic MEASURED-media / NOT_RUN experiment** boundary, not a Gate-0 experiment PASS. `tests/gate0` is all-green at 740 passed / 0 failed. The frozen experiment configuration and thresholds are untouched, and the D9 `.gitignore`/seal restoration is exact.

However, the branch is not clean against the Owner rulings it cites: the memo's §4.5 **Q1** disposition ("closed representation-kind/registry semantics … applied") is **not implemented** — there is no arm/representation registry, `ranked_candidates` requires `representation_id` from the metadata arm too, and the metadata arm emits a deterministic synthetic `representation_id` that no `run_manifest.representations` record backs (F1). The schema also converts six frozen-`§9.2`-prohibited duplicated candidate fields into **required** fields without a recorded contract-owner disposition (F2). These are contract/claim defects, not test failures; the 13/13 schema-validation claim and the synthetic `NOT_RUN` boundary still hold. My recommendation is therefore: **do not represent the Q1 ruling as implemented, and require an explicit disposition of the ranked-candidate delta before accepting this schema as canonical.** Under a strict "no invented provenance" reading of the acceptance bar, F1 is what a Lead should treat as the blocking item for acceptance, not for the test/verifier results.

## Commands and key output lines

All commands were run in the review worktree unless noted.

```
$ git rev-parse HEAD
9fe623ccc799c3b9da59cb8fe64d503a65942879
$ git status --porcelain
                                            # empty: clean
$ PYTHONPATH=src ../../.venv-gate0/bin/python -m pytest tests/gate0 -q
740 passed in 228.34s (0:03:48)            # exit 0 via `tail`; run repeated independently below
$ PYTHONPATH=src ../../.venv-gate0/bin/python -m pytest tests/gate0 -q
740 passed in 225.27s (0:03:45)            # exact same count; 0 skipped reported
```

Note: pytest was piped through `tail`, so the shell exit code is `tail`'s. The `740 passed` line is the evidence; the run was repeated twice with identical results.

```
$ rm -rf /tmp/g0_review_evidence
$ PYTHONPATH=src ../../.venv-gate0/bin/python \
    docs/agent-runs/2026-10-25-g0-schema-closure/task7_verify_generated_media.py \
    --evidence-dir /tmp/g0_review_evidence
EXIT=0
report_returncode 20
schema_payloads_returncode 0
... all 13 artifacts PASS: source_manifest.json, discovery_authorizations.jsonl,
    policy_decisions.jsonl, split_manifest.json, queries.jsonl, gold_events.jsonl,
    window_judgments.jsonl, window_sample_manifest.jsonl, run_manifest.json,
    ranked_candidates.jsonl, runtime_and_failure_ledger.json, metrics.json, gate_decision.md
schema_payloads=PASS
foreign_keys rc 0: foreign_keys=PASS
artifact_count rc 0: artifact_count=13
run_manifest_boundary:
  status: REPORTED
  corpus_kind: generated_synthetic_media_not_experiment_evidence
  evidence_class: MEASURED
  evidence_class_boundary: {media_sampling: MEASURED, embedding: SYNTHETIC_FIXTURE,
                            ground_truth: SYNTHETIC_FIXTURE, experiment_result: NOT_OBSERVED}
  media_measurement_origin: LOCAL_GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS
  run_decision: {benchmark_status: NOT_RUN, gate_decision: NOT_RUN, stop_reason: NOT_RUN,
                 stop_reason_detail: GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS}
  thresholds: {family_hit_at_10: 3/6, paired_lift: 5/24, semantic_hit_at_10: 20/24}
  synthetic_input_generator: null
  blinding: {access_scope: T08_only, reviewer_ids: [reviewer-1, reviewer-2]}
```

The generated evidence JSON (`/tmp/g0_review_evidence/task7-generated-media-closure.json`) records `head_commit 9fe623ccc…`, `worktree_status_clean true`, `gate_decision_claims_pass false`, and the same 13 dotted metric ids, row counts, and digests as the committed evidence. A second rerun with `--keep` produced identical numbers; its kept run artifacts were used for the representation foreign-key analysis below.

```
$ git diff --stat d50bc631a..HEAD
35 files changed, 7119 insertions(+), 243 deletions(-)
$ git diff --name-status d50bc631a..HEAD -- config schemas/gate0/registry.json requirements
                                            # empty
$ git rev-parse HEAD:.gitignore
048cea2463295818e7fc5df96dda382f5f4f1f6e
$ PYTHONPATH=src ../../.venv-gate0/bin/python -m pytest tests/gate0/unit/test_evidence_seal.py -q
7 passed in 0.12s
$ git merge-base --is-ancestor d50bc631a HEAD && echo BASE_ANCESTOR_OF_HEAD
BASE_ANCESTOR_OF_HEAD
$ git merge-base --is-ancestor 9fe623ccc origin/main || echo HEAD_NOT_IN_MAIN
HEAD_NOT_IN_MAIN
$ git for-each-ref refs/heads/main refs/remotes/origin/main 'refs/remotes/origin/backup/*'
4144733cc… commit refs/heads/main
4144733cc… commit refs/remotes/origin/main
17edacbe64983ae284f09a8386377200bf538ec3 commit refs/remotes/origin/backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe
```

Schema probes (throwaway `/tmp` Python scripts using the pinned `jsonschema`), in addition to reading every `schemas/gate0/*.json` and `scripts/verify-gate0.py`:

- every object schema in `schemas/gate0/` has `additionalProperties: false` (counts 32/13/6/5/4/1 by file; zero `additionalProperties: true` anywhere);
- validate a `.jsonl` artifact with `0` rows → rejected (non-empty enforced);
- validate a metrics payload whose `metric_id` = `totally.made.up.metric` → **0 errors** (F3);
- validate a `window_sample_manifest` record with `record_type: "sample_target"` and a fully valid `typed_interval` payload → **0 errors** (F4);
- validate a metadata-floor `ranked_candidate` without `representation_id` → rejected (field required);
- validate a candidate with `arm_id: "some-unregistered-arm"` → **0 errors** (no closed registry);
- mechanical base-vs-head schema diff (Python walk of `required`/`enum`/`const`): run_manifest root `required` identical at 18 keys; no root required field removed except the intentional source/split document-shape moves into `records`; enums only narrowed (gold `time_domain` canonical 8, ledger `decision`/`outcome`, representation `pooling`/`normalization`/`metric`/`status`), no legacy alias newly accepted.

Media probes (throwaway `/tmp` scripts against `src/gate0/media/source_guard.py`, review-worktree `PYTHONPATH=src`):

- relative locator pointing at a symlink → `SOURCE_SYMLINK`; hardlink → `SOURCE_HARDLINK`; oversized file → `SOURCE_QUOTA_EXCEEDED`; FIFO → `SOURCE_UNREADABLE` (returns promptly, no hang); embedded NUL locator → uncaught `ValueError: embedded null byte` (not a `SourceGuardError`);
- absolute-path entry point `read_path_bytes(<symlink-to-file-outside-root>)` → **follows the leaf symlink and returns the target bytes** (F5); the relative media-locator path used by `measure_revision` is correctly refused;
- provenance loader with a fixture whose bytes do not match the manifest digest → refused (`SOURCE_DIGEST_MISMATCH`); a declarative corpus without a manifest → refused; a self-authored manifest can bind arbitrary bytes (documented sidecar-integrity boundary, no authenticity claim; generator status recorded `UNVERIFIED_DECLARATIVE`).

## Findings

| ID | Severity | Finding | Evidence (file:line) |
| --- | --- | --- | --- |
| F1 | **MAJOR** | Owner Q1's "closed representation-kind/registry semantics" is not implemented, and memo §4.5 Q1 claims it was applied. There is no `representation_kind`, no arm registry (config/schemas/src), `ranked_candidates` requires `representation_id` for the metadata arm too, and the metadata arm synthesizes a `representation_id` that no `run_manifest.representations` entry backs. The `foreign_keys`/validator path does not join candidates to representations. | `schemas/gate0/ranked_candidates.json:95`; `src/gate0/execution.py:446`; `src/gate0/contracts/validator.py:292`; `tests/gate0/unit/test_schema_ranked_candidates.py:112`; `docs/agent-runs/2026-10-25-g0-schema-closure/D1-D8-decision-memo.md:427` |
| F2 | **MAJOR** | The schema makes six fields that frozen §9.2 explicitly prohibits on a ranked candidate (`start`, `end`, `origin`, `time_base`, `mapping_ref`, `input_artifact_refs`) **required**, converting a documented CONTRACT_DELTA into an accepted payload without a recorded contract-owner disposition. The memo's own D1 minimal delta proposed removing them and making `representation_id` conditional; the plan only authorized deferring deletion, not mandating the extension. | `schemas/gate0/ranked_candidates.json:95`; `docs/implementation-spec-v1.1.md:306,326`; `D1-D8-decision-memo.md:110`; `docs/superpowers/plans/2026-10-25-g0-schema-closure-and-generated-media-boundary.md:36,110,133` |
| F3 | MINOR | `metrics.metric_id` is a generic dotted-id pattern, not an enum/closed set: an unknown metric name (`totally.made.up.metric`) validates. Task-7 records the emitted ids but never asserts equality to the frozen T08 set; frozen-id identity is therefore producer/test-level, not verifier-level. My independent check confirms the produced set is exactly the 13 frozen ids. | `schemas/gate0/metrics.json:4`; `docs/agent-runs/2026-10-25-g0-schema-closure/task7_verify_generated_media.py:171`; `tests/gate0/unit/test_schema_metrics_ids.py` |
| F4 | MINOR | `window_sample_manifest` `record_type` is not bound to the `payload` variant: a record declaring `sample_target` with a valid `typed_interval` payload validates (0 errors). The union is strict per branch but undiscriminated. | `schemas/gate0/window_sample_manifest.json:16,30` |
| F5 | MINOR | `source_guard`'s no-follow promise does not hold for the absolute-path entry points: they call `Path.resolve()` first, so a leaf symlink is followed (probe read a file outside the root). Relative media locators are protected. Also an embedded-NUL locator raises a bare `ValueError` instead of a `SourceGuardError` reason code. | `src/gate0/media/source_guard.py:7,176,324` |
| F6 | MINOR | Memo §4.5 Q3 says "keep the transaction-mandated **21-key** required set unchanged"; actual run_manifest `required` is **18** keys both at base and at HEAD (no required key was added/removed). Numeral is inaccurate; substantive split claim holds. | `D1-D8-decision-memo.md:429`; `schemas/gate0/run_manifest.json` |
| F7 | NOTE | `task7_verify_generated_media.py` returns `0` regardless of stage/verifier failure (it records rc's but is not fail-closed); independent readers must inspect the evidence JSON, not the exit code alone. My rerun exercised the success path. | `task7_verify_generated_media.py:180-182` |
| F8 | NOTE | D5c ledger `decision`/`outcome` are enforced via `if EGRESS_BLOCKED then required`, even though memo §5.1 still records DECISION_PENDING with the contract-owner. Plan Task 5 Step 2 explicitly authorized required `decision/outcome` on blocked egress, and the validator enforces `DENY/BLOCKED` + `transmitted_bytes: 0`, so this is plan-sanctioned, not a weakening. | `schemas/gate0/runtime_and_failure_ledger.json` (allOf[0]); `D1-D8-decision-memo.md:439`; plan:109 |
| F9 | NOTE | `run_manifest.windows` remains an optional documented property although memo D2's table lists it REMOVE; Owner Q3-A's provenance-preservation ruling supports keeping it optional, and the producer still emits it. | `schemas/gate0/run_manifest.json:186`; `src/gate0/execution.py:816` |

## Answers to the seven checks

### 1. Full Gate-0 suite — PASS

`PYTHONPATH=src ../../.venv-gate0/bin/python -m pytest tests/gate0 -q` in the review worktree: **740 passed** in 228.34 s; repeated: **740 passed** in 225.27 s. No failures, no skips reported (the host has ffmpeg/ffprobe; tool-gated tests ran). `git rev-parse HEAD` = `9fe623ccc799c3b9da59cb8fe64d503a65942879`; `git status --porcelain` empty. Caveat: pytest output was piped through `tail`, so the shell exit code is `tail`'s; the pass line and the second independent run are the evidence.

### 2. Closure is real, not vacuous — PASS-WITH-FINDINGS

- `validate_schema_payloads` requires the registry artifact list to equal the exact 13 filenames (unique, len 13), the schemas map to cover exactly those 13, and the candidate directory to contain exactly 13 files.
- JSONL artifacts are rejected unless they contain at least one row; each row must be an object with a `payload`; each payload is validated by `Draft202012Validator` against the artifact's payload schema (`{"payload": row["payload"]}`, envelope elided — a documented limitation of this verifier).
- Every object schema in `schemas/gate0/` retains `additionalProperties: false`; there is no `additionalProperties: true` anywhere; no object identity field was removed at a document root; the only required-set changes are the intentional envelope→`records` document-shape moves (source/split manifests) and the required-field additions on `ranked_candidates` (F2).
- Enums were narrowed, not widened: gold `time_domain` now has exactly the canonical 8 and rejects the legacy `NORMALIZED_PTS`/`SOURCE_PTS`-style legacy set; representation `status` `VALID`→`SUCCEEDED`; pooling/normalization/metric are single-value enums.
- No blanket `oneOf`/`anyOf` "accept anything" construct was added; the only union is the two-branch `window_sample_manifest` payload, which is strict per branch but undiscriminated (F4). The metric-id field is pattern-only (F3).

### 3. Independent Task-7 run — PASS

Ran the verifier myself against an empty evidence directory (no network/models; disposable MP4s built locally by the script): exit 0, verifier `schema_payloads` rc 0 with **all 13 artifacts PASS**, `foreign_keys` rc 0 `PASS`, `artifact_count` rc 0 `artifact_count=13`, report rc **20**, boundary `gate_decision: NOT_RUN`, `stop_reason_detail: GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`, thresholds **20/24, 5/24, 3/6** unchanged, `synthetic_input_generator: null`, `blinding.access_scope: T08_only`, row counts 4/48/2/40/256/384/32. I extracted the metric ids from the fresh evidence and compared them by set equality to the frozen 13 T08 dotted ids (`absent_query_diagnostic.*`, `family_hit_at_10.*`, `hit_at_10.*`, `paired_lift.semantic_minus_metadata`) — exact match, unique. Committed evidence differs from mine only in `head_commit` (authored at `7247c080c`) and `worktree_status_clean` (authored dirty); every measured value/digest/threshold is identical.

### 4. D1–D8 adjudication honesty — PARTIAL (3 confirmed, 1 refuted, 1 plan-sanctioned-pending)

- **Confirmed:** Q2 enforcement is real. `load_reviewer_input` enforces the exact envelope, accepts only the whitelisted review fields (`arm_id`/`revision_id` are rejected as "unknown reviewer field"), requires exactly two blind tokens, rejects duplicate keys, and `reviewer_judgments` requires two distinct reviewers, an `ACCEPTED`/`NONE` final status, and a single `adjudication_ref` with identical grades on disagreement; tokens are mapped to arms only after loading. Config blinding uses `reviewer_visible_fields: ["blind_arm_token"]` / `reviewer_hidden_fields: ["arm_id"]` (`config/gate0/default.json:18`).
- **Confirmed (substance), numeral wrong:** Q3's required/optional split is implemented — 18 required keys both at base and HEAD; documented keys are enumerated as optional; unknown root keys rejected by `additionalProperties: false`. The memo's "21-key" numeral does not match the code (F6).
- **Refuted:** Q1's "closed representation-kind/registry semantics" / "metadata arm identified by representation-kind/registry identity" claim (F1). The schema and code instead require a synthetic representation id for the metadata arm and impose no registry or FK constraint; the test only rejects an *uppercase* fake arm id through the generic lowercase-id pattern, so any lowercase arm id validates.
- **Confirmed, contract status still open:** D5c ledger `decision`/`outcome` are required conditionally for `EGRESS_BLOCKED` (F8). The memo honestly keeps §5.1 as DECISION_PENDING; the plan explicitly authorized the required fields. Not a weakening.
- **Confirmed:** D9 `.gitignore` blob (`048cea24…`), the seal test (7 passed) and the D1 adjudication base record are consistent with the stated ruling. The D1 memo's own proposed delta (remove six duplicated fields, conditional `representation_id`) conflicts with what the schema now mandates (F2) — a documented-but-unresolved contract delta rather than an invented requirement.

### 5. Task-6 media integrity — PASS-WITH-FINDINGS

- The relative media-locator path is genuinely defended: component `O_NOFOLLOW` walk from the configured root, regular-file/fstat check, single-link check, pre-read and streaming quota enforcement, SHA-256 + device/inode/size/mode/mtime identity before/after each access, and a post-probe/post-decode `verify_source`. Probes confirmed `SOURCE_SYMLINK`, `SOURCE_HARDLINK`, `SOURCE_QUOTA_EXCEEDED`, prompt refusal of a FIFO, and mutation detection; a swap between snapshot and measurement is caught by digest/inode mismatch.
- The provenance loader refuses a relabeled corpus whose digest is not in the fixture manifest (`SOURCE_DIGEST_MISMATCH`), refuses a declarative corpus with no manifest, and never presents the generator name as authenticated (`UNVERIFIED_DECLARATIVE`; BOUND requires a matching fixture-set digest). Remaining boundary: a self-authored manifest can bind any pre-existing bytes — this is documented sidecar integrity, not content authenticity, and is acceptable for the local synthetic fixture corpus.
- Gaps: F5 (absolute-path leaf-symlink follow with a misleading no-follow docstring; bare `ValueError` for NUL locators). Neither is reachable through the relative media locator used by `measure_revision`, so the Task-6 media measurement path is not defeated.

### 6. Evidence/scope hygiene — PASS

- `git diff --stat d50bc631a..HEAD` = 35 files, +7119/−243. All changed paths are schemas/src/tests/docs/plan inside the authorized lane.
- `git diff --name-status d50bc631a..HEAD -- config schemas/gate0/registry.json requirements` is empty: no config/threshold/registry/lockfile change. `config/gate0/default.json` thresholds are still semantic 20/24, paired 5/24, family 3/6.
- No real/protected media, model weights, or large binaries were added; the only tracked files >200 KB are pre-existing audit/plan documents. No `.mp4/.mov/.mkv/.wav/.mp3/.pt/.safetensors/.onnx/.bin` tracked at HEAD.
- `.gitignore` blob is exactly `048cea2463295818e7fc5df96dda382f5f4f1f6e`; the envelope byte-identity seal test is unchanged and passes (7 passed).
- Refs: base `d50bc631a` is an ancestor of HEAD; HEAD is not in `origin/main` or the backup ref; local/remote `main` remains `4144733cc` and `origin/backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe` remains `17edacbe64983ae284f09a8386377200bf538ec3`; `git fetch --prune origin` reported no ref movement. The lane committed only on its own branch.

### 7. No synthetic→PASS confusion — PASS

No artifact claims the experiment passed. The generated `gate_decision.md` begins `benchmark_status: NOT_RUN`, `gate_decision: NOT_RUN`, `stop_reason: NOT_RUN` with `stop_reason_detail: GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`; the evidence JSON records `gate_decision_claims_pass: false`; the run manifest records `corpus_kind: generated_synthetic_media_not_experiment_evidence`, `evidence_class: MEASURED` with `embedding`/`ground_truth` = `SYNTHETIC_FIXTURE` and `experiment_result: NOT_OBSERVED`; the report exits 20. "13/13 PASS" appears only for payload-schema validation (plan/memo), and both the memo and `task0-baseline.md` explicitly disclaim a Gate-0 PASS.

## Explicit non-claims

- This review did **not** validate a real-archive/protected media corpus, authorized T00–T11 archive data, or any non-synthetic media; it exercised only the generated local fixtures and the script's disposable MP4s.
- It did **not** evaluate models, providers, embeddings, or the ranking experiment; no model/API/network call was made, and no experiment threshold or metric outcome is claimed. The `metrics.json` values in the evidence are synthetic-fixture outputs, not experimental results.
- It did **not** promote or imply any Gate-0 PASS; `gate_decision` remains `NOT_RUN` in both the checked-in and independently generated evidence.
- It is **not** a hostile-media/security audit of the media parser or of ffprobe; only the documented Task-6 envelope (path/link/quota/digest/inode) was probed.
- It did not line-audit all 740 tests; it ran the full suite twice, read the schema/validator/media/provenance code paths and the changed task-7 tests, and reproduced the verifier independently.
- It did not verify the integrity of the review environment beyond Python 3.11.9/`ffprobe 9.0.2`, and did not test on a different OS/filesystem.
- No main/backup ref or Lead worktree file was modified; this memo is the only file written, and it was committed only on the review branch.
