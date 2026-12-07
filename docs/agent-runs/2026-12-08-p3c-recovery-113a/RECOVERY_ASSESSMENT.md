# P3-C Recovery Assessment — VIP07-P3C-RECOVERY-113A

**Disposition:** Core copy is the better preservation candidate for recovery. F116-01 then authorized transplanting its P3-C serving and unit-test files into this exclusive lane and removing only the public registry-commitment projection. The scoped composed acceptance/compatibility suite now passes. This is test evidence for the named paths, not a formal P3 qualification or certification.

## Binding and scope

- Project: Video Intelligence Pipeline.
- Assessment checkout: `/Users/yusuf/.codex/worktrees/c54f/video-intelligence-pipeline`.
- Branch / HEAD / tree: `codex/vip07-p3c-recovery-113a` / `c75affd0e5028fab24b50309df1766c35f6e725b` / `03efc7ab3f0a3a3b80e4d0dcb97de4bb588fb62f`.
- HEAD is a descendant of P1 repair `b5160853ae3d83f3911db61a7b1fe26cc9ca31f8`; ancestry check exit 0. P3-B original commit `a4a905075fe6bb7306c5ccc94d6ea8eb9e9f1297` is not an ancestor; this is permitted by Ruling 114. Its `video_retrieval.py` and unit-test blobs are present at the bound HEAD as `10e1cc84b64e4ec89908534108c573f54feebf26` and `243ccb56b61a6efa47c04cf389539d77c92336e2`, matching the Controller's supplied continuity check.
- Codex metadata for this task reports `gpt-6-luna`, reasoning `medium`.
- At the original comparison checkpoint, the bound checkout was clean except for this assessment path. A later pre-edit status snapshot showed transient source/test modifications; the final recovery lane contains only the F113 integration and F116-authorized P3-C source/unit-test edits described below. Neither quarantined worktree was modified.

## Compared copies and preservation identity

| Copy | Worktree / branch | HEAD / tree | Worktree state |
|---|---|---|---|
| Paused P3-C | `/Users/yusuf/.codex/worktrees/1c20/video-intelligence-pipeline`, `codex/vip07-p3c-serving-109a` | `a67f6a278df59147204371941fc40afe70a51198` / `0a079454593b36b0f7ed8317b6e6f89578bf4c9a` | Two unstaged modifications: serving source and its unit test; no staged paths. |
| P3 core | `/Users/yusuf/.codex/worktrees/p3-core-109a/video-intelligence-pipeline`, `codex/vip07-p3-core-109a` | `c75affd0e5028fab24b50309df1766c35f6e725b` / `03efc7ab3f0a3a3b80e4d0dcb97de4bb588fb62f` | Two unstaged modifications to the same serving source/test plus untracked `docs/agent-runs/2026-12-08-p3-core-109a/`; no staged paths. |

The quarantine copies were read only. SHA-256 identities at comparison time:

| File | Paused copy | Core copy |
|---|---|---|
| `src/vip_fvs/video_serving.py` | `a96d3d19788d617509c8d7ef32ad5d894e2dfad6b5d8301e44893cc0a27e6f57` | `993f323dce3264c90ec22a0ff9b7749d7511be8e2c040dd4cae8b4fd72301d37` |
| `tests/vip_fvs/unit/test_video_serving.py` | `5214dc62aa4dd0f06d5436c7a240b38abfde0a3f594d154bd7682f6953ce77f6` | `6a613ecfd160a82b081220ef6509845b53dca1f3eb703244523a873a69f645d4` |
| Binary unstaged diff, serving source + unit test (`git diff --binary`, SHA-256) | `13d62457a6e493181e5160e76462cf276b324b4b94f59e115795b02af826d22d` | `fe475172c962499dc9c45fd152ecd51094feb624c11bc1694cd2efba7fa5a538` |

The two copies are not byte-identical. Their diff is limited to these identified serving/test changes (49 unified-diff lines in source, 43 in the unit test):

1. Core imports `hashlib` and checks P1's aggregate admitted-media digest against the ordered concatenation of registered frame digests; paused copy instead equates that aggregate directly with the primary frame's digest. The aggregate check is consistent with the documented P1 behavior in the continuation evidence.
2. Core projects the primary registered file digest (`entry.expected_sha256`) as `query_media_sha256` in the query provenance and response, satisfying the frozen P3-A interface expectation while retaining a separate check of P1's aggregate digest. Paused copy exposes P1's aggregate digest at both projection sites.
3. Core removes the temporary `test_video_reference_composed_failure_diagnostic` helper from the unit test. That helper dynamically imports the frozen integration module and deliberately exposes an internal exception; its removal is sound cleanup and is not acceptance weakening. The paused version still contains it.
4. No other source/test delta appeared in direct diffs. The core evidence additionally states that a P3 adapter media-projection adjustment accompanied the recovery. The supplied durable evidence does not include a separate patch receipt for that adjustment, so this assessment does not treat it as an independently verified P3-C source change.

Core preserves P1 F110 repair and frozen P3-A acceptance identities at the bound HEAD. The frozen acceptance test blob is `e57f125b6db9eef92236b75f7fa93e8792f48721` both in the index and working tree; it is unchanged from the recorded frozen blob. P1's `reference_admission.py` and the P3-A test are present in the branch history; `b516...` is an ancestor. The P3-B scorer/test blobs are likewise the expected identities above. The paused copy's code remains quarantined and untouched.

## Approved design / plan comparison

The exact approved design was recovered from commit `238767f0479340d0fd559b539374897fbf3c9b28`, file `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p3-video-reference-consumption-design.md`. The accepted implementation plan was recovered from `32d52c4db39f6b359dcce704949ed05c76ea38ba`, file `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p3-video-reference-consumption-implementation-plan.md`. The current addendum is `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p3-ruling-109-execution-addendum.md` in the bound checkout. Plan/addendum require P3-C to keep serving ownership separate, call the P1 consumer once, read one authenticated persisted snapshot, validate provenance/receipt distinctions, use the private P3-B scorer and preserve text behavior. Ruling 114 permits the c75 continuity path.

The core copy's aggregate-digest verification plus frozen primary-file projection better reconciles P1's documented multi-frame digest semantics with the frozen acceptance contract than the paused copy. It does not change candidate receipt semantics, make the scorer public, reopen source media, or weaken the frozen test. Its correction is therefore the stronger fit to D103-P3-04/07/09 and the plan's immutable-acceptance requirement. Broader satisfaction of all D103-P3-01–10 is not established by this diff review; the architecture explicitly reserves composed persistence/receipt/concurrency qualification for later P3-D.

## Evidence files preserved and inspected

From the core worktree's untracked evidence directory:

| File | SHA-256 |
|---|---|
| `CONTINUATION.md` | `d8c595b5d25146c9dc092ddc59f8684db97ab41a1e02f96bd1b7b3193ce19721` |
| `evidence/p3-composed-and-regressions.txt` | `6cc11af1b8ef3bee56715864371a16434eee7884b4672cca42959123b9f772ed` |
| `evidence/p3-composed-root-cause.txt` | `4c149527022a58063e09b0bf591eaee950aff21f74b0067a6b51961b9ae0595a` |

The continuation records a 131-passed / 1-failed composed/regression run. Failure: frozen `test_admitted_video_reference_uses_one_consumption_and_one_captured_revision` accesses `AdmissionTrustExpectation.expected_admission_receipt_sha256`, while the existing persistence type exposes `admission_receipt_sha256`. The frozen test was not modified and no persistence alias was added. This is an unresolved test-contract mismatch requiring adjudication; the core copy is not green and must not be described as qualified. Evidence also records a prior digest mismatch: P1's video-reference media digest is the hash of concatenated ordered frame file digests, while frozen `query_media_sha256` expects the primary registered file digest. Core's changes address this second mismatch by verifying the aggregate internally and projecting the primary digest.

## Recommendation, confidence, and limits

**Recommendation:** Preserve the P3 core copy as the recovery candidate. It retains the valid paused P3-C serving behavior and adds the necessary aggregate-validation/projection corrections, while dropping only a diagnostic-only test. The Controller integrated the authorized F113-01 admission-digest assertion correction and this lane applied the F116-01 public projection fix. Both are reflected in passing focused/composed runs below. Keep the frozen assertions intact apart from the separately authorized F113-01 correction; do not infer broader P3 qualification from these suites.

**Confidence:** High for checkout identity, file hashes, exact two-copy deltas, the F116 contract interpretation, and the scoped test results; medium for design fit because this is not a formal independent review or certification. The original quarantined worktrees were not edited. The frozen acceptance module received only the separately authorized F113-01 one-line correction; its F116-01 no-leak assertion was not changed.

## F116-01 — public registry commitment projection

The approved design §3 D103-P3-02 requires path-free public refusals; D103-P3-09 separates internally retained registry snapshot commitments from the returned path-free provenance. §9 explicitly excludes trust-secret digests from public output and keeps full identity/receipt reconciliation in trusted internal provenance/session history. Frozen acceptance line 357 checks the returned object representation for absence of the registry commitment. The exposure therefore violates the approved public projection contract; it is not an assertion/design conflict.

The preserved P3-core serving file was brought into the bound recovery branch as the implementation base, and its `query_provenance` projection no longer includes `registry_snapshot_sha256`. Internal commitment verification remains intact in `_validate_prepared_video_reference` (`prepared.expected_registry_snapshot_sha256` is still compared to the trusted startup digest). The code still returns the legitimate primary query-media SHA-256, source attribution, native PTS, and the query preflight processor receipt. It does not expose the admission receipt digest. No serialization trick was used.

Compared with the preserved core implementation, the serving-source delta is exactly removal of that single public mapping member. The unit-test delta adds `test_video_reference_public_projection_hides_trust_commitments`; the full serving/unit implementation copied into this lane is otherwise byte-for-byte the recorded core working copy before F116-01.

The F113-01 checkpoint was integrated locally as commit `9a172007` (original signed checkpoint `4a8b356cc701c425dac600a53621b5d9837ed21`, parent `b5160853ae3d83f3911db61a7b1fe26cc9ca31f8`). Its one-line assertion correction reads the actual `AdmissionTrustExpectation.admission_receipt_sha256` field. Its original `67 passed / 1 failed` red evidence is preserved in `docs/agent-runs/2026-12-08-p3a-f113-01/suite.log`; the failing registry-commitment assertion was not edited.

Focused unit coverage was added in `tests/vip_fvs/unit/test_video_serving.py`. It calls the actual synthetic composed service fixture and asserts that `repr(result)` excludes registry and admission trust commitments and filesystem paths, while keeping query-media digest and preflight receipt provenance.

### Verification evidence

Environment: existing Python 3.13 virtualenv `/Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv`; pytest 8.3.3. No install or provider/model/archive activity.

- Focused serving unit tests: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python -m pytest -p no:cacheprovider --import-mode=importlib --basetemp=/tmp/vip07-p3c-recovery-116-focused-final-20261208 -q tests/vip_fvs/unit/test_video_serving.py` — **17 passed**, exit 0.
- Composed/compatibility subset: same environment and flags, with basetemp `/tmp/vip07-p3c-recovery-116-composed-20261208` and files `tests/vip_fvs/integration/test_video_reference_retrieval.py tests/vip_fvs/integration/test_video_serving.py tests/vip_fvs/integration/test_video_retrieval_persistence.py tests/vip_fvs/integration/test_mcp_shared_parity.py tests/vip_fvs/integration/test_desktop_shared_retrieval.py` — **29 passed**, exit 0.
- Complete F113 acceptance/compatibility command: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python -m pytest -p no:cacheprovider --import-mode=importlib --basetemp=/tmp/vip07-p3c-recovery-116-full-final-20261208 -q tests/vip_fvs/integration/test_video_reference_retrieval.py tests/vip_fvs/integration/test_video_serving.py tests/vip_fvs/integration/test_video_retrieval_persistence.py tests/vip_fvs/integration/test_mcp_shared_parity.py tests/vip_fvs/integration/test_desktop_shared_retrieval.py tests/vip_fvs/unit/test_video_serving.py tests/vip_fvs/unit/test_video_retrieval.py` — **69 passed**, exit 0.

The 67-pass/1-fail run remains as the before-fix red evidence in the integrated F113 evidence file. Its exact failure was `assert fixture["registry_commitment"] not in rendered` at frozen acceptance line 357. This lane did not alter that assertion. The authorized F116 source/test scope is `src/vip_fvs/video_serving.py`, `tests/vip_fvs/unit/test_video_serving.py`, and this assessment receipt. The source/test implementation is the preserved core copy plus only the F116 projection deletion and focused regression addition; the F113 checkpoint is a separate authorized integrated commit. Post-fix file SHA-256 values are `371e395d2b9405b2c10db4da5d38790480e1404a5a42e3caced1dff146fb4270` (`src/vip_fvs/video_serving.py`) and `87187c4080b0ee96dd132c9893d566f957ad2081fb73634581af23240328a6d7` (`tests/vip_fvs/unit/test_video_serving.py`). This receipt does not claim formal P3 qualification, certification, or Gate promotion.

Pre-commit repository verification against parent HEAD `9a17200732595f82fca69dea55ee3afcd67836c5` passed in feature-worktree mode. It reported one `SKIPPED / NOT_OBSERVED` check: reference-pack source/map integrity, because external reference sources are unavailable in the isolated worktree. Development source-authorization enforcement reported `DISABLED_BY_OWNER`. `git diff --check` passed. The staged tracked-secret scan (`gitleaks git --staged --redact`) found no leaks. Final commit-HEAD verification and commit-range secret scanning are recorded in the task handoff.

## Six-cycle proportionate assessment

1. **Authority and ownership:** confirmed Ruling 113 lane, c75 binding, exclusive assessment path, and no source/test edits.
2. **Identity and preservation:** recorded both HEAD/tree/status states, staged/unstaged paths, hashes, P1/P3-B ancestry/continuity, frozen P3-A blob, and evidence-file hashes.
3. **Behavioral delta:** compared both source/test files directly and classified every observed delta; no byte-identical assumption.
4. **Design fidelity:** compared against governing P3 design, accepted plan and Ruling 109 addendum; recorded the frozen digest reconciliation and remaining contract mismatch.
5. **Evidence strength:** distinguished supplied prior test evidence from fresh execution; treated the failing acceptance as unresolved and made no qualification claim.
6. **Release boundary:** recommendation is limited to preservation; no integration, qualification, publication, model/provider/archive activity, or change to either quarantined copy.
