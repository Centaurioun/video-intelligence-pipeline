# Independent Review — Frozen Candidate `84dcc3e9b`

Status: `REVIEW_COMPLETE`
Verdict: **`APPROVE_CANDIDATE_PENDING_SOURCE_ADMISSION`**
Date: 2026-10-24T17:15:27+0300 (Europe/Istanbul)
Reviewer lane: `independent-reviewer` (read-only, independent of all four writer lanes)
Shared task: `task-5`

## 1. Frozen subject under review

| item | value |
| --- | --- |
| repository | `Centaurioun/video-intelligence-pipeline` (local worktree) |
| worktree | `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/vip-impl-b-source-gate3` |
| branch | `implementation/deepseek-pr-closure-20261024-source-gate3` |
| candidate commit | `84dcc3e9b646a55580b048918e83a6f8e44e21ee` |
| candidate tree | `351666e037011535e9781c079654ddd59a983833` |
| parent / base `main` | `17edacbe64983ae284f09a8386377200bf538ec3` (tree `2f44c4da3bb7b5fa68d1760d1a01d20988690417`) |
| subject | `feat(vip-fvs): converge PR #121 source snapshot and Gate-3 candidate` |
| author/committer | `Disposable Test <86323645+Centaurioun@users.noreply.github.com>`, `Sat Oct 24 17:06:56 2026 +0300` |
| source PR | #121 head `38ab121f6a6c76458c9ea5fa94eafb3578b1418a` |
| successor temporal lineage | `e17d08f914…` (`fix(vip-fvs): refuse truncated timing boxes`, child of `d6acbba8e4…`) |
| reviewer runtime | Python 3.14.9, pytest 8.3.3, jsonschema 4.26.0; `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments`, `-p no:cacheprovider` |

Review start state: `git status --porcelain` empty; `git rev-parse HEAD` = candidate commit;
`git rev-parse HEAD^{tree}` = candidate tree; `git merge-base --is-ancestor 17edacbe 84dcc3e9b`
passes. Review end state: same (only this memo added; no other working-tree change).

## 2. Verdict and rationale

**`APPROVE_CANDIDATE_PENDING_SOURCE_ADMISSION`.**

The candidate is byte-faithful to its declared composition: 23 non-shared PR #121 paths,
with `src/vip_fvs/source_snapshot.py` and its successor integration test replaced by the
successor temporal lineage, plus 3 test-file repairs and 3 new test files and 6 evidence
docs. No source hardening was invented beyond that composition. The two Root-H shared paths
are byte-untouched. The commit contains no secrets, media, or large binaries. Temporal
authority is measured PTS/timebase only, semantic timestamps stay non-binding, and evidence
classes cannot be upgraded. Verification was reproduced independently: `tests/vip_fvs`
991 passed, `tests/gate3` 1 passed, the 3 repaired test files 8 passed, adjacent suites
green, and the workspace verifier reproduces exactly `exit 1, 49 PASS / 6 FAIL` with the
single candidate-introduced failure being the already-disclosed
`src/vip_fvs/source_snapshot.py` source-admission blocker.

The only blocking condition is the **source admission** of `src/vip_fvs/source_snapshot.py`,
which is a Root-H / owner-authority action outside this lane's ownership and is disclosed in
all three evidence docs. No candidate-fixable blocking defect was found. The candidate must
not be merged on the basis of a verifier PASS claim; no verifier PASS claim exists anywhere
in the evidence set.

## 3. Method

All commands were run from
`/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/vip-impl-b-source-gate3`
with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src:experiments`,
`-p no:cacheprovider`, interpreter
`/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`.
Only read-only git (`git show`, `git diff`, `git rev-parse`, `git cat-file`, `git ls-tree`,
`git status`) was used. The workspace verifier was executed once. No network access, no
package install, no real-media/ffmpeg run on real files, no writing git command. The only
file created by this lane is this memo.

Reproduced command/result pairs are listed in the findings below and summarized in §9.

## 4. Check 1 — commit composition and shared-path non-modification: PASS

`git show --stat 84dcc3e9b` and `git diff --name-status 17edacbe..84dcc3e9b` show exactly
36 changed paths (6287 insertions, 144 deletions):

- 6 added evidence docs: `docs/agent-runs/2026-10-24-deepseek-pr-convergence/B/{AUTHORITY_ANALYSIS,EVIDENCE_LOG,FINAL_REPORT,PR_BODY,SCHEMA_VERSION_POLICY,SIX_CYCLE_REFINEMENT}.md`;
- 3 added schemas: `schemas/vip_fvs/{real_receipt.v2,review_bundle.v3,source_snapshot.v1}.json`;
- 10 modified + 1 added source files: `src/gate3/refinement.py`, `src/vip_fvs/{cli,coordinator,pilot_authorization,real_receipt,real_source_probe,real_source_service,refinement_adapter,review_bundle}.py`, added `src/vip_fvs/source_snapshot.py`;
- 12 modified + 3 added tests (see check 4);
- no other path.

Shared Root-H paths are **not** in the diff and their git blobs are identical at base and
candidate:

```
git ls-tree 17edacbe scripts/verify-workspace.sh tests/scripts/test_verify_workspace_source_authorization.py
git ls-tree 84dcc3e9b scripts/verify-workspace.sh tests/scripts/test_verify_workspace_source_authorization.py
-> 100755 blob 6d4206b36956a0e83ee67da50ad2e4b03f125450  scripts/verify-workspace.sh
-> 100644 blob b2b56969051efbdc56f28a9ce50454564686d982  tests/scripts/test_verify_workspace_source_authorization.py
```

Observed: identical blob IDs at both commits; `git diff --name-only base..candidate --
scripts/verify-workspace.sh tests/scripts/test_verify_workspace_source_authorization.py` is
empty. No claiming, no weakening, no formatting churn on the shared paths.

## 5. Check 2 — source-byte provenance vs R3 decision matrix: PASS (22/23 exact + disclosed successor substitution)

Recomputed `sha256(git cat-file blob <candidate>:<path>)` for every entry in
`/tmp/decision_matrix.json` (`counts.total_paths=25`; 16 `ADOPT_IN_COHERENT_UNIT`,
7 `ADOPT_IN_COHERENT_UNIT_WITH_HARDENING`, 2 `DEFER_TO_SHARED_SECURITY_CONVERGENCE`,
1 successor-dependent). The 2 shared/security paths are excluded by design; of the 23
non-shared paths:

- **22 match** matrix `content_sha256` exactly;
- **1 differs**: `src/vip_fvs/source_snapshot.py`
  - matrix expects `979426002f3fff0ae7c66c9fd4147bb09e1eb4f39153400ee313acc4c1f385d7`
    (PR-head blob `3a7b8f7f3a6db1851825004e1a8045b8c4318e26`, 22175 B / 465 lines);
  - candidate is `8ab9b75881710a5ce6589a9d8dfe7f01c795d44b13bb8adcd1eb5166616200e6`
    (blob `946e20314f3868c8f651656289f60befac7eefb1`, 32544 B / 684 lines),
    **byte-identical to `e17d08f91:src/vip_fvs/source_snapshot.py`**.

This is the disclosed successor substitution (EVIDENCE_LOG §2). Byte identity of the
remaining src/schema paths against PR #121 was verified independently:

```
for f in <9 modified src paths>: git diff --quiet 38ab121f6:$f 84dcc3e9b:$f -> IDENTICAL
for f in <3 added schemas>:      git diff --quiet 38ab121f6:$f 84dcc3e9b:$f -> IDENTICAL
git diff --quiet e17d08f91:src/vip_fvs/source_snapshot.py 84dcc3e9b:src/.../source_snapshot.py -> IDENTICAL
git diff --quiet e17d08f91:tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py 84dcc3e9b:... -> IDENTICAL
```

Observed: no source or schema byte beyond PR #121 or the carried successor; the docs'
"no unreviewed source hardening" claim is accurate.

## 6. Check 3 — test and verifier reproduction: PASS

All executed commands and observed tail lines:

```
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments <venv-python> -m pytest tests/vip_fvs -q -p no:cacheprovider
-> 991 passed in 5.51s

... -m pytest tests/gate3 -q -p no:cacheprovider
-> 1 passed in 0.01s

... -m pytest tests/vip_fvs/adversarial/test_real_cli_isolation.py \
             tests/vip_fvs/adversarial/test_real_prepare_plan_authority_v3.py \
             tests/vip_fvs/integration/test_real_preview_cli.py -q -p no:cacheprovider
-> 8 passed in 0.43s

... -m pytest tests/gate1 -q -p no:cacheprovider
-> 120 passed in 0.65s

... -m pytest tests/gate2 -q -p no:cacheprovider
-> 99 passed in 0.12s

... -m pytest tests/gate0 -q -p no:cacheprovider
-> 477 passed in 169.87s

PYTHONPATH=src:experiments:scripts ... -m pytest tests/scripts -q -p no:cacheprovider
-> 34 failed, 202 passed in 117.01s
   (inherited; includes the shared Root-H test
    tests/scripts/test_verify_workspace_source_authorization.py::test_real_amendment_records_match_manifest_identity)
```

`bash scripts/verify-workspace.sh` was executed once:

```
exit 1
49 PASS, 6 FAIL
final line: "Verification failed with 6 failure(s)."
SOURCE-AUTH current-root-identity=NOT_OBSERVED
SOURCE-AUTH current-write-root=NONE
SOURCE-AUTH unauthorized-count=1
SOURCE-AUTH path="src/vip_fvs/source_snapshot.py" class=UNAUTHORIZED
```

The 6 FAIL lines, verbatim:

1. `local branch is not main`
2. `Python bootstrap or curation script does not compile`
3. `reference-pack source/map integrity check failed`
4. `prototype .env.local is absent or not ignored`
5. `high-confidence secret scan matched file(s): docs/audits/2026-10-08-branch-preservation-recovery-certification.json`
6. `unexpected source file exists outside authorized paths: "src/vip_fvs/source_snapshot.py"`

Inheritance of failures 1–5 was independently established: the candidate diff touches
**none** of `scripts/`, `reference-pack/`, `prototypes/`, `docs/audits/`, `tests/scripts/`
(`git diff --name-only 17edacbe..84dcc3e9b | grep -E '^(scripts/|reference-pack/|prototypes/|docs/audits/|tests/scripts/)'` -> empty), and the secret-scan-matched file
`docs/audits/2026-10-08-branch-preservation-recovery-certification.json` has the identical
blob `b5c1281d9c96bb2c32c241f62c53eecbf0febeb8` at base and candidate. Failure 6 is the
known, disclosed source-admission blocker.

## 7. Check 4 — test-diff review (weakening / skip / xfail / bypass): PASS

- `git diff 17edacbe..84dcc3e9b -- tests/` = 17 files, 487 insertions / 66 deletions. No
  changed or added test line adds `pytest.skip`, `pytest.xfail`, or removes a `pytest.raises`
  guard except the two cases below. No `-k`, `--deselect`, `pytest.ini`/`conftest`
  suppression, or monkeypatch bypass was introduced.
- The only two added `pytest.skip(...)` calls are in the new
  `tests/vip_fvs/unit/test_vip_fvs_schema_conformance.py`
  (`test_jsonschema_backend_is_used_when_available`,
  `test_fallback_and_jsonschema_agree_when_both_available`), both guarded by
  `if not JSONSCHEMA_AVAILABLE`. The environment has jsonschema 4.26.0 and the reproduced
  run reported 341 cases passed with no skip count, so they did not fire.
- Only 2 removed `pytest.raises` lines:
  1. `tests/vip_fvs/integration/test_product_index_query.py`: bare
     `with pytest.raises(ValueError)` became
     `with pytest.raises(ValueError, match="PILOT_AUTHORIZATION_(REVOKED|EXPIRED|EXPIRY_INVALID)")`,
     plus a new early-return branch asserting
     `PILOT_AUTHORIZATION_REVOCATION_FLAG_INVALID` for a non-bool `revoked` — a tightening.
  2. `tests/vip_fvs/unit/test_real_source_service.py`: the base test
     `test_source_mutation_between_measured_probe_and_refinement_is_quarantined`
     (`match="mutation|digest|identity|recheck"`) is replaced by
     `test_source_mutation_after_capture_does_not_change_authoritative_probe_bytes`
     (`match="NO_SEMANTIC_MATCH"`), which mutates the original file after snapshot capture
     and asserts retrieval received the retained snapshot path and the original bytes.
     **Provenance:** this rewrite is PR #121's own change; the candidate file is
     `git diff`-identical to `38ab121f6:tests/vip_fvs/unit/test_real_source_service.py`.
     The candidate's own repair delta is only the 3 repaired files below.
- The candidate's own repair delta (`git diff 38ab121f6..84dcc3e9b` on
  `test_real_cli_isolation.py`, `test_real_prepare_plan_authority_v3.py`,
  `test_real_preview_cli.py`) only: adds required CLI flags
  (`--source-snapshot-root`, `--max-source-bytes`, `--max-store-bytes`); expands `_auth` to
  the exact 23-field `_FIELDS | _PREPARE_FIELDS` envelope with canonical recomputed
  `record_digest`; rebinds probe/retrieval lambdas to the snapshot path. Existing
  assertions are preserved, e.g. `assert calls[0]["requested_pts"] == (40, 80)` and the
  persisted-bundle chain. No weakening.
- Collected counts match the docs: 15 (temporal safety), 8 (provenance hardening), 341
  (schema conformance), 10 (successor integration), 11 (`unit/test_source_snapshot.py`),
  991 (`tests/vip_fvs`), 1 (`tests/gate3`).

## 8. Check 5 — source-diff review: PASS (PR #121 bytes + carried successor, no invented hardening)

Byte-identity results in §5 establish the composition. Reviewed security/temporal logic in
the frozen bytes:

- `src/vip_fvs/source_snapshot.py` (read in full, 684 lines): private 0700 owner-only store
  and 0600 lock; `O_NOFOLLOW` + `fstat` regular-file opens; hard/soft quotas
  (`SOURCE_QUOTA_EXCEEDED`, `STORE_QUOTA_EXCEEDED`); `flock` serialization;
  `(st_dev, st_ino, st_size)` change detection (`SOURCE_CHANGED_DURING_CAPTURE`);
  capture-time digest mismatch (`SOURCE_DIGEST_MISMATCH`); manifest closed-field
  verification and digest (`SNAPSHOT_DIGEST_MISMATCH`,
  `SNAPSHOT_MANIFEST_DIGEST_MISMATCH`, `SNAPSHOT_MANIFEST_MISMATCH`); 0400 files; explicit
  threat-model note that this protects against other users and accidental change, not
  malicious same-user processes.
- `bind_temporal_authority` re-verifies the snapshot, re-measures from the retained bytes
  (`gate3.container.parse_iso_bmff_timing`), validates ISO-BMFF timing-box bounds and
  truncation/duplication (`SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID`), requires strictly
  increasing DTS (`SNAPSHOT_DECODE_TIMESTAMPS_INVALID`), derives durations from DTS deltas
  and tail duration, and records `timebase = {num: 1, den: media_timescale}` with measured
  `pts_ticks`/`dts_ticks`. No nominal frame-rate arithmetic and no caller-supplied PTS are
  accepted on this path.
- `src/vip_fvs/real_source_service.py`: exact authorization-envelope set equality with
  recomputed `record_digest` (`PREPARE_AUTHORIZATION_EXACT_ENVELOPE_REQUIRED`,
  `PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH`), full scope predicates checked before
  bytes open, snapshot quota requirement, preverified-snapshot authorization binding,
  probe bound to the snapshot (not the original), probe/snapshot binding equality, source
  unchanged re-check before/after retrieval, exact MEASURED-only authoritative class
  (`AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH`), and snapshot evidence embedded in
  the bundle source and refinement call.
- `src/vip_fvs/pilot_authorization.py`: non-bool `revoked` refused
  (`PILOT_AUTHORIZATION_REVOCATION_FLAG_INVALID`); tz-aware expiry and revoked checked
  before source-digest verification (`PILOT_AUTHORIZATION_EXPIRED`,
  `PILOT_AUTHORIZATION_EXPIRY_INVALID`); new `require_snapshot_lifecycle` for stage
  gating.
- `src/gate3/refinement.py`: byte authority now verifies the embedded snapshot evidence and
  requires the snapshot path and digest to cover the named byte source.
- `src/vip_fvs/real_receipt.py`, `real_source_probe.py`, `refinement_adapter.py`: v2
  receipt with snapshot fields and validation; probe carries `source_locator` and
  `snapshot_evidence`; adapter threads snapshot evidence into refinement.
- `grep -E 'r_frame_rate|avg_frame_rate|nb_frames|duration_ts|fps|frame_rate'` over the
  source diff -> NONE. No telemetry, no network, no provider calls, no media writes.

## 9. Check 6 — documentation claims vs observed facts: PASS with minor documentation-precision findings

Claims checked against observation (EVIDENCE_LOG, FINAL_REPORT, AUTHORITY_ANALYSIS,
PR_BODY, SIX_CYCLE_REFINEMENT, SCHEMA_VERSION_POLICY):

- 23/23 PR #121 path digests matched when applied, then `source_snapshot.py` replaced by the
  successor — consistent with my 22/23 final matrix match plus byte-identity to
  `e17d08f91` (EVIDENCE_LOG §2).
- Test matrix numbers: 991 / 1 / 99 / 477 / 120 reproduced exactly; `tests/scripts` 34
  failed / 202 passed reproduced exactly, including the named inherited shared test.
- Verifier: pristine 49 PASS / 5 FAIL vs candidate 49 PASS / 6 FAIL reproduced; the only
  introduced failure is the disclosed source-admission blocker. All docs explicitly forbid
  a verifier PASS claim; grep for verifier-PASS implications returns only the prohibitions
  ("No verifier PASS claim", "never report full verifier PASS", "must not be described as
  verifier PASS", "never as verifier PASS"). No overclaim found.
- Model/reasoning: `~/.dsh/profiles/desktop/cordis.patch.yml` shows provider
  `deepseek-official`, model `deepseek-flash`, `reasoningEffort: low`;
  `subagent-model-selection-settings` `enabled: false`, `allowedModels: []` — children
  inherit flash/LOW, matching EVIDENCE_LOG §7 and FINAL_REPORT §7.
- Schema-version policy: `real_receipt.v2.json` const is `vip_fvs.real_receipt.v2`;
  `source_snapshot.v1.json` has no version const (pinned as gap G-series);
  `review_bundle.v3.json` uses `record_schema_version`; `grep "schemas/vip_fvs" src/` shows
  no runtime schema loading, so enforcement is test-only as the policy states.
- Known limitations (no `captured_at`; bundle `created_at` sentinel
  `1970-01-01T00:00:00Z`; conservative reorder detection; TOCTOU residual R-01) are
  disclosed rather than silently fixed.

Minor, non-blocking documentation-precision findings:

1. **Undisclosed PR #121 test-intent rewrite.** The PR #121 bytes carried by this candidate
   replace the base test `test_source_mutation_between_measured_probe_and_refinement_is_quarantined`
   with `test_source_mutation_after_capture_does_not_change_authoritative_probe_bytes`.
   The behavior change is design-consistent (authority moved to the retained snapshot;
   probe-time mutation remains covered by
   `tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py::test_source_mutation_after_probe_is_quarantined`,
   and capture-time mutation by `SOURCE_CHANGED_DURING_CAPTURE` /
   `SOURCE_DIGEST_MISMATCH`), and the candidate is byte-identical to PR #121 there. But
   FINAL_REPORT §4's blanket "No assertion removed, weakened, skipped, or xfailed by this
   candidate" and EVIDENCE_LOG §3's same statement read as if no test intent changed; the
   rewrite should be disclosed in the PR body as a PR #121 change.
2. **PR_BODY numeric slips.** "11 PR #121 test files" (actual PR #121 `tests/vip_fvs` test
   files carried: 10, of which 3 repaired) and "11 source files" (actual non-shared source
   paths: 10 = 9 `vip_fvs` + `gate3/refinement.py`, excluding the successor-only
   `source_snapshot.py` replacement). FINAL_REPORT §3's "24 PR #121 / successor paths +
   3 repaired test files + 4 new safety test files" is consistent.
3. **Model version label.** FINAL_REPORT prose says "DeepSeek v4.1 Flash"; the observable
   profile key is `deepseek-flash`. The "v4.1" label is not independently verifiable here.
4. **`INDEPENDENT_REVIEW.md` listed before it exists.** FINAL_REPORT §3 lists this memo as a
   changed evidence path; the frozen commit does not contain it (it is this review's
   deliverable). Landing it with the review disposition closes the gap.
5. **Historical RED not reproducible from the frozen commit.** The RED evidence
   (`exit 1, 4 failed, 623 passed`, with the 4 named failures) is a historical self-report:
   the frozen candidate is a single commit and no pre-repair commit is preserved, so it
   cannot be re-executed. The named failures are consistent with the repair delta reviewed
   in §7, and the docs present them as recorded RED, not as a re-runnable command.
6. **GitHub readback placeholder.** FINAL_REPORT §10 is unfilled ("populated after
   publication"); no remote branch exists locally and network was out of scope, so remote
   durability/PR identity could not be verified in this lane.

## 10. Check 7 — temporal/safety spot checks: PASS

- Nominal-FPS derivation is refused by test and absent by construction: binding uses only
  re-measured PTS/timebase from the retained snapshot; a nominal 25-fps frame index is
  refused as an endpoint (`{"blocked": "ENDPOINT_NOT_A_PTS_MEMBER"}`); the temporal modules
  are source-scanned for `r_frame_rate`/`avg_frame_rate`/`nb_frames`/`duration_ts` and do
  not consult them.
- VFR and reordering are measured, not assumed: durations `(400, 200, 600, 200)` with
  non-constant deltas; decoded DTS vs presentation PTS compared with
  `declared_reordering is True`; recorded timebase `{num: 1, den: media_timescale}`.
- Semantic timestamps remain non-binding: semantic candidates keep
  `evidence_class == "MATCHED"`, `time_domain == "semantic_seconds"`,
  `binding_eligible is False`, `refinement_eligibility == "NOT_ELIGIBLE"`, and are blocked
  from the measured domain with `UNSUPPORTED_BINDING_DOMAIN`.
- Evidence classes cannot be upgraded: `MEASURED` cannot be relabeled to a weaker class and
  `prepare_real_source` refuses a non-MEASURED authoritative class with
  `AUTHORITATIVE_REFINEMENT_EVIDENCE_CLASS_MISMATCH`.
- Truncated/duplicated ISO-BMFF timing boxes are refused; digest and timebase tampering are
  refused.

## 11. Check 8 — secrets / media / binary audit: PASS

- Every added blob is text or JSON (`file -b` on all added blobs: all text/JSON); largest
  added blob is 60,007 B (`tests/vip_fvs/unit/test_vip_fvs_schema_conformance.py`), followed
  by 32,544 B `src/vip_fvs/source_snapshot.py`; no media/model/archive extensions
  (`png|jpg|webp|mp4|mov|mkv|avi|wav|mp3|flac|m4a|bin|pth|pt|ckpt|onnx|safetensors|zip|tar|gz|whl|so|dylib`).
- Added-line scans for `AKIA`, `ghp_`, `github_pat_`, `BEGIN (RSA|OPENSSH|EC|PGP)`,
  `xox`, `sk-`, `AIza`, `password=` returned no hits; the only "secret" hits are the
  inherited verifier FAIL text and nominal-rate-field variable names.
- No `.env`, credential file, cache, vector store, or working-tree sweep was added. The
  largest files in the worktree are pre-existing inherited docs
  (e.g. 4,042,733 B `docs/audits/2026-10-08-branch-preservation-recovery-certification.json`),
  untouched by this commit.

## 12. Blocking findings

1. **`src/vip_fvs/source_snapshot.py` is `UNAUTHORIZED` for this branch.** This is the
   disclosed source-admission blocker. It is not fixable inside this lane (requires a
   branch-scoped canonical-ref root slot, a same-root packet covering the path, a positive
   owner witness, and canonical-ref delivery as analyzed in `AUTHORITY_ANALYSIS.md`), and
   the candidate correctly does not modify the shared verifier or authorization test to
   bypass it. Candidate disposition must remain "tests green, source admission blocked",
   never verifier PASS.

No other blocking finding was identified.

## 13. Non-blocking findings

1. Disclose the PR #121-era test-intent rewrite in §9 finding 1 in the PR body / final
   report so the "no assertion weakening" statements are precisely scoped to
   candidate-attributable changes.
2. Fix the two PR_BODY path-count slips (`11` -> `10` test files / `10` source files).
3. Qualify the "DeepSeek v4.1 Flash" label or drop the version number.
4. Ensure `INDEPENDENT_REVIEW.md` (this memo) lands with the review disposition and that
   FINAL_REPORT §3's evidence list matches the frozen tree.
5. Label the pre-repair RED numbers explicitly as historical recorded evidence not
   reproducible from the frozen single-commit candidate.
6. Fill FINAL_REPORT §10 GitHub readback after publication; until then, remote durability
   is `NOT_OBSERVED` in this lane.

## 14. Review limitations

- This review is of the frozen candidate as committed; it does not re-review PR #121 as an
  independent code review (PR #121 bytes are verified for identity, not re-derived).
- No network access: remote branch/PR state was not fetched or verified.
- The workspace verifier was run once; its inherited-failure attribution is supported by
  path/blob evidence rather than by running the verifier in a pristine base worktree.
- The pre-repair RED state cannot be re-executed because no pre-repair commit exists.
- No real-media, provider, model-download, or real-archive execution was performed.
- This review covers the candidate's behavior surface, tests, docs, and security/temporal
  logic; it is not a formal certification.

## 15. Reproduced evidence summary

| command | observed |
| --- | --- |
| `git show -s --format=... 84dcc3e9b` | parent `17edacbe`; tree `351666e0…`; subject/author as §1 |
| `git status --porcelain` | empty before and after (memo excluded) |
| `git diff --name-status 17edacbe..84dcc3e9b` | 36 paths, 6287 insertions / 144 deletions |
| shared-path `git ls-tree` base vs candidate | identical blobs `6d4206b3…`, `b2b56969…` |
| matrix sha256 recomputation | 22/23 exact; `source_snapshot.py` = successor `8ab9b758…` blob `946e2031…` |
| `pytest tests/vip_fvs` | 991 passed in 5.51s |
| `pytest tests/gate3` | 1 passed in 0.01s |
| `pytest <3 repaired test files>` | 8 passed in 0.43s |
| `pytest tests/gate1` | 120 passed in 0.65s |
| `pytest tests/gate2` | 99 passed in 0.12s |
| `pytest tests/gate0` | 477 passed in 169.87s |
| `PYTHONPATH=src:experiments:scripts pytest tests/scripts` | 34 failed, 202 passed in 117.01s (inherited) |
| `bash scripts/verify-workspace.sh` | exit 1, 49 PASS / 6 FAIL; only introduced failure: `src/vip_fvs/source_snapshot.py` UNAUTHORIZED |
| added-blob audit | all text/JSON; max 60,007 B; no media/model/archive; no secret patterns |

Disposition recommendation: **admit the candidate to the owner merge decision with the
source-admission blocker recorded**, after the non-blocking documentation corrections
(§13) are applied at the owner's discretion. Do not describe this candidate as verifier
PASS, source-admitted, or verifier-clean.
