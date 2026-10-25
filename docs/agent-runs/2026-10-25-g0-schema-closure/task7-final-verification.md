# Task-7 final verification — Gate-0 generated-media payload/schema closure

Milestone: **VIP-G0-WAVE2-SCHEMA-AND-MEDIA-CLOSURE**
Lane branch: `implementation/g0-schema-media-closure-20261025`
Frozen base: PR #166 tip `d50bc631a4561775cf0bbd332cdde141e169b050`; this branch
adds the plan commit `a2e9886e0` (cherry-pick of PR #168 `e9c2c9904`) and the
work below. `origin/main` (`4144733cc`) and the immutable backup
(`17edacbe…`) were never modified. **Nothing is merged automatically.**

Verification head for the claims in this report: `11132ffee0c20314355ba307ca2781502e70cdca`
(the subsequent commits only add this report and the evidence JSON it cites).

## 1. Result

| Check | Command | Result |
|---|---|---|
| Ten-stage generated-media chain | `python -m gate0.cli <stage>` ×8, `evaluate`, `report` | all stages rc 0; `report` **rc 20** (`benchmark_status NOT_RUN`) |
| Published artifact count | `scripts/verify-gate0.py --artifact-count 13` | **13** (rc 0) |
| Payload schemas | `scripts/verify-gate0.py --schema-payloads` | **13/13 PASS**, `schema_payloads=PASS`, rc 0 |
| Cross-artifact references | `scripts/verify-gate0.py --foreign-keys` | `foreign_keys=PASS`, rc 0 |
| Full Gate-0 suite | `PYTHONPATH=src python -m pytest tests/gate0 -q` | **750 passed, 0 failed** (184.71 s) |
| Gate decision | `gate_decision.md` | `benchmark_status: NOT_RUN`, `gate_decision: NOT_RUN`, `stop_reason: NOT_RUN`, `GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`, `claims_pass=false` |
| Frozen thresholds | `run_manifest.thresholds` | semantic Hit@10 20/24, paired lift 5/24, family 3/6 — unchanged |
| Frozen T08 metric identities | `metrics.json` | exactly the 13 dotted ids, producer unchanged |

Artifacts and their row counts in the regenerated run: 13 files; `gold_events.jsonl`
48 rows, `window_sample_manifest.jsonl` 32, `window_judgments.jsonl` 384,
`ranked_candidates.jsonl` 256, `queries.jsonl` 40, `discovery_authorizations.jsonl`
4, `policy_decisions.jsonl` 2. `decided_at` remains the run-stable
`1970-01-01T00:00:00Z`; `metrics_digest` `d926a770…4952` and `threshold_digest`
`9a463616…4f65` reproduce. The environment is Python 3.11.9 and ffprobe 9.0.2
(Homebrew).

Evidence: `evidence/task7-generated-media-closure.json`, produced by
`task7_verify_generated_media.py` (disposable locally generated MP4s only; no
network, provider, model download, or real/protected media). The script now exits
non-zero if any stage, verifier check, or the `NOT_RUN` decision regresses.

## 2. Baseline → closure

Task 0 reproduced the frozen base exactly: `--schema-payloads` **rc 30 with 8 FAIL
/ 5 PASS**, matching PR #166's contract-owner proposal (`source_manifest.json`,
`split_manifest.json`, `gold_events.jsonl`, `window_sample_manifest.jsonl`,
`run_manifest.json`, `ranked_candidates.jsonl`, `runtime_and_failure_ledger.json`,
`metrics.json`). Baseline pytest was **621 passed, 1 failed**; the failure was the
A05 `.gitignore` byte-identity seal, not a schema defect, and is recorded as D9.
Full details: `task0-baseline.md`, `evidence/task0-baseline-summary.json` (`6ef7d11b1`).

## 3. Owner decisions and how they were implemented

Owner answers are recorded in `D1-D8-decision-memo.md` §4.5; status is summarised
here so the claims cannot drift.

| Decision | Owner answer | Implementation status |
|---|---|---|
| D1/D5 metadata ontology | **A**: explicit `arm_id` + closed representation-kind/registry semantics; never fabricate model descriptors for the metadata baseline | **Partial (honestly labelled).** Explicit required `arm_id`/`window_id` on `ranked_candidate` is implemented. The closed representation-kind/registry half is **not implemented** and is deferred to the contract-owner/D8 decision: the metadata arm still carries a synthesized `representation_id` with no `run_manifest.representations` record and the validator's cross-file check at `src/gate0/contracts/validator.py:292` is tautological. Memo Q1 was corrected to say so; see `task7-review-disposition.md` F1. |
| Blinding scope | **A**: accept `T08_only`, but prove the boundary is enforced | Literal kept; enforcement inspected: `src/gate0/evaluation.py:115,121` reject any reviewer field except the blind token / unknown fields; `config/gate0/default.json` hides `arm_id`, exposes only `blind_arm_token`; `src/gate0/evaluation.py:140-151` requires two distinct reviewers and a single adjudication ref. A manifest declaration alone is not treated as proof. |
| Run-manifest extensions | **A**: enumerate documented fields; require only contract-mandated keys; reject unknown; no invented requirements | All observed root keys are closed properties; the required set stays the 18 tested transaction keys; other documented keys are optional. No provenance was deleted. |
| D9 `.gitignore` | **B**: restore exact A05 blob `048cea2463295818e7fc5df96dda382f5f4f1f6e`; keep the byte-identity test; `git add -f` for new source | Implemented in `8adcd228f`; evidence-seal tests pass; new `src/gate0/media/source_guard.py` and its test were force-added as the Owner instructed. |

## 4. Contract work (D1–D8)

| Item | Change | State |
|---|---|---|
| D1 | `ranked_candidates.json`: governing `record_schema_version` `gate0.v1`, required explicit `arm_id`/`window_id`, optional `interval_ref`, closed payload; duplicated producer coordinates now optional after review F2 | schema closed; duplicate re-emission removal deferred to D8 |
| D2 | `window_sample_manifest.json`: closed `sample_target`/`typed_interval` union, frozen pts/coverage vocabulary, rational time-base, `record_type`↔payload binding (review F4) | closed |
| D3 | `gold_events.json`: exact-rational `{start,end}` uncertainty object; absent = unknown/INVALID_PROTOCOL, never float | closed |
| D4 | `gold_events.json`: canonical eight Section-2 time domains; legacy aliases rejected | closed |
| D5 | `run_manifest.json` / `runtime_and_failure_ledger.json`: 13-filename artifact-type enums, frozen representation vocabulary, egress `decision`/`outcome` required on `EGRESS_BLOCKED`, reviewer identity optional, closed extension projections; ledger if/then fixed so its `additionalProperties:false` guard actually matches | closed |
| D6 | `source_manifest.json` / `split_manifest.json`: `$defs/record` envelope, closed top-level `records` wrapper (plus `revision_ids` for sources) | closed |
| D7 | `metrics.json`: `metric_id` frozen-identity dot grammar `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$`, `maxLength 128`, local to that field; producer ids never renamed; narrowed again after review F3 | closed |
| D8 | Specification §9.2 matrix sync, typed-interval field allocation, ledger field conflict, `records` key naming, time-domain casing | **BLOCKED on contract-owner determination** (memo §5); not silently decided |

Temporal wire vocabulary: `SampleTarget.to_dict()` maps only at the wire boundary
(`SUCCEEDED→SELECTED`, `MISSING_PTS→MISSING`), internal tokens remain for
out-of-scope joins; the golden regenerated with a byte-identical round-trip shows
**only** those 28+5 word changes (`da1a425e2`, `1b542454c`).

## 5. Generated-media source integrity (Task 6)

`src/gate0/media/source_guard.py` bounds every declared media read before probing
or decoding: component-wise `O_NOFOLLOW` walk from an accepted root, `S_ISREG`,
single-link (`st_nlink == 1`, hardlinks refused), size checked **before** reading,
streamed SHA-256 with a running quota (default 256 MiB), fstat identity
before/after (`SOURCE_MUTATED`), and re-verification binding digest + device/inode/
size/mode/mtime. Media is hashed, never mutated. The fixture manifest is
digest-bound; a manually relabelled `media-corpus.json`, a declarative generator
name without a matching fixture manifest, digest mismatches, out-of-root and
symlink locators, byte-identical swaps (same bytes, changed inode) and mtime-only
changes all refuse without publishing incomplete evidence. Absolute-path entry
points were hardened after review F5 (parent resolved, leaf opened `O_NOFOLLOW`).
Residual, stated plainly: the manifest is tamper-**evident**, not authentic — a
writer who controls the whole input root can rewrite digest and body together, and
the declarative generator name stays `UNVERIFIED_DECLARATIVE`.

## 6. Independent review

A fresh reviewer (`closure-reviewer`, own worktree/branch, no Lead history) ran the
suite and the verifier independently at `9fe623ccc`: **PASS-WITH-FINDINGS**, no
blocker to 13/13 or to the `NOT_RUN` boundary. Memo:
`task7-independent-review.md`. Six findings and their Lead disposition are in
`task7-review-disposition.md`:

- **F1 (MAJOR, claim):** withdrawn/corrected — Q1 representation semantics is not
  implemented and is deferred (memo §4.5).
- **F2 (MAJOR, contract):** fixed — the ranked-candidate required set no longer
  freezes six §9.2-unlisted producer duplicates; they stay accepted as optional.
- **F3–F5 (MINOR):** fixed — narrower metric grammar, `record_type`↔payload
  binding, no-follow absolute paths + NUL refusal.
- **F6 (MINOR):** fixed — memo key count corrected to 18; Task-7 script fails
  loudly instead of always returning 0.

## 7. Remaining decisions and dependencies

1. **D8 / contract-owner:** specification §9.2 matrix synchronisation; typed-interval
   field allocation; ledger `decision`/`outcome` conflict; `records`/`revision_ids`
   key naming; time-domain casing; `precision`/`refinement_eligibility` value
   vocabulary. Memo §5 records each with file:line.
2. **Metadata-arm representation semantics** (Q1 second half): whether
   `representation_id` is conditional on arm/representation kind or a declared
   representation kind/registry is added — and the matching cross-file validator
   check (`src/gate0/contracts/validator.py:292`).
3. **Ranked-candidate duplicate coordinate re-emission** in
   `src/gate0/execution.py` — producer change owned by D8, not needed for closure.
4. **`schemas/gate0/registry.json` `required_payload_fields` is stale for
   `ranked_candidates.jsonl`** (no Gate-0 test enforces it; Gate-1 has its own).
   Recorded, not edited in this wave.
5. Later gates (G0.1.5, G0.2, G0.3, G0.4) remain open; this wave closes **schema
   payload validation on generated media**, not a Gate-0 run.

## 8. Non-claims

- **No Gate-0 PASS.** The run is a blocked-prerequisite `NOT_RUN`: generated media
  is `GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`, embeddings/labels are
  `SYNTHETIC_FIXTURE`, `experiment_result` is `NOT_OBSERVED`; no Hit@10/paired-lift/
  family result is claimed.
- **No real or protected archive media** was read or written; no provider/model
  request or download; no cloud egress; no production render/export.
- **No frozen threshold, metric identity, window, FPS, query set, or review-isolation
  semantics were weakened.** Closure validates produced payloads against the closed
  schemas; it does not decide the deferred semantic questions.
- `origin/main` and the immutable backup are untouched; this branch is not merged.

## 9. Reproduction

```bash
cd .worktrees/g0-schema-media-closure-20261025
PYTHONPATH=src ../../.venv-gate0/bin/python -m pytest tests/gate0 -q
PYTHONPATH=src ../../.venv-gate0/bin/python \
  docs/agent-runs/2026-10-25-g0-schema-closure/task7_verify_generated_media.py \
  --evidence-dir /tmp/g0_repro
# baseline (frozen PR166 tip d50bc631a) for comparison:
PYTHONPATH=src ../../.venv-gate0/bin/python \
  docs/agent-runs/2026-10-25-g0-schema-closure/baseline_repro.py --evidence-dir /tmp/g0_base
```
