# Independent adversarial review — G3 temporal-binding wave 3

- Reviewer: `independent-reviewer` (Six-Cycle step 6, shared task-7)
- Worktree reviewed: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-temporal-binding-wave3`
- Branch: `implementation/g3-temporal-binding-wave3-20261025`
- Base: `5439bfcc0624d3cb0ceba81bd54e923f0fe95075`
- HEAD: `30a794013` (`3779cad05` A-9, `b790488aa` IT-2 RED, `6b186644d` v1 baseline, `dc9d44eab` A-3 request, `30a794013` matrix)
- Python: `PYTHONPATH=src:experiments:scripts ../../.venv/bin/python`
- Working tree clean at review time (`git status --porcelain` empty). Write scope of this lane: this file only; no repo source/test/doc edits; no network/models/real media; no git mutation (`git worktree add` used only for a disposable baseline at `/tmp/g3-baseline-review`).

## Commands used (all run from the worktree root)

```
git diff --name-status 5439bfcc..HEAD
git diff 5439bfcc..HEAD -- src/vip_fvs/source_snapshot.py
pytest tests/gate3 tests/vip_fvs -q -p no:cacheprovider            # HEAD
pytest tests/gate3 tests/vip_fvs -q -p no:cacheprovider            # /tmp worktree @ 5439bfcc
pytest tests/gate3 tests/vip_fvs -q -p no:cacheprovider            # /tmp worktree @ 6b186644d
pytest tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py -q          # 6 passed, 2 xfailed
pytest tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py -q            # 28 passed, 1 xfailed
pytest .../test_temporal_vfr_basis_divergence.py --runxfail -q                     # 2 failed, 6 passed
pytest .../test_temporal_evidence_v1_matrix.py --runxfail -q                       # 1 failed, 28 passed
PYTHONPATH=...:/tmp pytest .../test_temporal_evidence_v1_matrix.py -q -p simfix     # simulated corrected refusal
/tmp/independent_probe.py (HEAD and base builds of fixturegen → capture → bind)
/tmp/prefix_probe.py   (base-produced nonzero-origin receipt → HEAD verify_temporal_authority)
```

## Independently measured suite numbers

| Tree / invocation | Result |
|---|---|
| HEAD `30a794013`, `tests/gate3 tests/vip_fvs` | **1150 passed, 3 xfailed in 6.03s** (exit 0) |
| Base `5439bfcc` (clean `git worktree`, same command) | **1109 passed in 6.23s** (0 xfailed) |
| `6b186644d` (pre-matrix HEAD state, same command) | **1122 passed, 2 xfailed in 5.56s** |
| HEAD matrix module alone | **28 passed, 1 xfailed in 0.09s** (29 nodes) |
| HEAD `test_temporal_vfr_basis_divergence.py` alone | **6 passed, 2 xfailed in 0.09s** (matches `it2-red-evidence.md` §9) |
| HEAD three new files together | **41 passed, 3 xfailed in 0.12s** |
| HEAD `tests/vip_fvs` alone | **1149 passed, 3 xfailed in 6.19s** |

Arithmetic checks: base 1109 + 41 new passing nodes = 1150; 6b186644d 1122 + 28 = 1150; new xfailed = 2 (vfr) + 1 (matrix) = 3. All recorded counts are consistent. The `1122 passed, 2 xfailed` figure in `v1-coverage-matrix.md:69` is real, but it is the `6b186644d` working state, **not** the wave base `5439bfcc`; see D4.

## Item verdicts

### 1. A-9 enforcement diff — CONFIRMED

Diff is `src/vip_fvs/source_snapshot.py` `+9/−1` only:

- origin is read from the measured parser result at `src/vip_fvs/source_snapshot.py:591` (`origin = measured.get("presentation_origin_ticks")`);
- strict integer gate appended at `src/vip_fvs/source_snapshot.py:600` (`or type(origin) is not int`), sharing the existing `SNAPSHOT_TEMPORAL_FACTS_INVALID` guard at `:601`. `type(x) is int` rejects `bool` (`type(True) is bool`), matching the neighbouring gates and the `_exact_int` semantics at `src/gate3/container.py:31-33`;
- fail-closed refusal at `src/vip_fvs/source_snapshot.py:602-603` (`if origin != 0: raise _error("EDIT_LIST_ORIGIN_NOT_APPLIED")`), placed **before** the decode-monotonic check (`:604-605`) and the v1 VFR predicate (`:606-607`);
- the evidence body is untouched: still the 13-key v1 body + digest at `:614-628`, no origin field; `verify_temporal_authority` required set remains the same 14 keys at `:653-657`.

Frozen-literal reuse: `EDIT_LIST_ORIGIN_NOT_APPLIED` pre-existed at base in `src/gate3/refinement.py:116-121` (`_resolve_byte_authority` origin block; blanked with the same string at `:118`), and it is the exact code named by authority row A-9 (`docs/agent-runs/2026-10-25-g3-cprime-v1/authority-disposition-matrix.md:31`). No new refusal vocabulary was invented (`SNAPSHOT_TEMPORAL_*` family is left for snapshot-shape failures).

Independently measured behaviour (scratch `/tmp` probe, synthetic `gate3.fixturegen` bytes, `SourceSnapshotStore.capture` → `bind_temporal_authority`):

| Input | Base `5439bfcc` | HEAD `30a794013` |
|---|---|---|
| `elst` media_time = 0 | BOUND (14-key evidence, no origin) | BOUND (byte-identical 14-key evidence, no origin) |
| `elst` media_time = 125/100 | **BOUND silently** | **REFUSED `EDIT_LIST_ORIGIN_NOT_APPLIED`** |
| origin `True` (bool) | **BOUND** | REFUSED `SNAPSHOT_TEMPORAL_FACTS_INVALID` |
| origin missing (monkeypatched parser output) | BOUND | REFUSED `SNAPSHOT_TEMPORAL_FACTS_INVALID` |
| zero-origin `verify_temporal_authority` round-trip | BOUND | BOUND |
| pre-A-9 receipt from a nonzero-origin source, verified on HEAD | n/a | REFUSED `EDIT_LIST_ORIGIN_NOT_APPLIED` (two-phase `/tmp/prefix_probe.py`) |

Privilege direction is **decrease only**: every input that binds at HEAD also bound at base; the three base-accepted holes (nonzero, bool, missing origin) now refuse. No input that previously refused can now bind. The retroactive refusal of pre-fix nonzero-origin receipts is a real compatibility change, but it is fail-closed, disclosed in `v1-evidence-baseline.md` §3.2/§9.2 and `a3-decision-proposal.md` §5.4, and is a direct consequence of the authorized strict-V1 rule. Residual (already-scoped) gap: a v1 receipt still does not *carry* origin-zero, so the receipt cannot prove the rule to a consumer; that is A-3/v2 territory, not this wave. **CONFIRMED — no defect.**

### 2. Forbidden paths — CONFIRMED (clean)

`git diff --name-status 5439bfcc..HEAD`:

```
A  docs/agent-runs/2026-10-25-g3-temporal-binding-wave3/{6 docs}
M  src/vip_fvs/source_snapshot.py
A  tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py
A  tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py
A  tests/vip_fvs/unit/test_source_snapshot_temporal_origin_refusal.py
```

No `src/gate0/**`, no `src/gate3/container.py`, no `src/gate3/refinement.py`, no preview/verifier module, no `SOURCE_*`/`SNAPSHOT_*` assertion weakened (all test changes are new files; no existing test line changed). No source-auth enforcement reinstated (nothing added around authorization). No v2 implementation: `grep -rn bind_temporal_authority_v2 src/` finds nothing; `duration_ts` appears in `src/` only in pre-existing gate0/local_preview code, not in `src/vip_fvs/source_snapshot.py`.

### 3. Claimed suite counts — CONFIRMED (numbers above)

Claim on record `1150 passed, 3 xfailed` vs base `1109 passed` is exact. The coverage-matrix delta claim `+28 passed, +1 xfailed` is arithmetically right against `6b186644d`, but its "pre-existing baseline" wording is imprecise (D4).

### 4. Strict-xfail tripwires — CONFIRMED

Three strict xfails, all corrected-expectation, none passable under current code:

- `tests/vip_fvs/adversarial/test_temporal_vfr_basis_divergence.py:249` — presentation-basis VFR must govern when decode basis is CFR: requires refused `declared_vfr=False` (`:266-272`, `SNAPSHOT_VFR_DECLARATION_MISMATCH`) then accepted `declared_vfr=True` (`:273-279`).
- `.../test_temporal_vfr_basis_divergence.py:282` — symmetric CFR-presentation case.
- `.../test_temporal_evidence_v1_matrix.py:375` — duration-inconsistent source must not bind; green pin at `:342-372` deliberately pins today's defective bind (`duration_ts=999`, `presentation[-1]+tail=160`, `MISMATCH`, 14-key `schema_version: 1` evidence) so the defect and its correction are both visible.

RED proven: `--runxfail` → vfr file `2 failed, 6 passed`; matrix file `1 failed, 28 passed` (combined `3 failed, 34 passed`). Each failure is at the corrected assertion (e.g. "DID NOT RAISE SourceSnapshotError" at `test_temporal_evidence_v1_matrix.py:398`).

Cannot silently absorb a regression: `strict=True` turns any pass into a suite failure (XPASS(strict)). I proved the tripwire fires with a scratch `/tmp` pytest plugin (`-p simfix`) that monkeypatches `bind_temporal_authority` to refuse when the measured `duration_consistency == "MISMATCH"`: matrix run reported `[XPASS(strict)]` and `2 failed` on the two duration tests. (The same coarse patch also broke unrelated stream-refusal tests by parsing before stream validation; that is a property of my simulation, not of the branch.) Verdict CONFIRMED. Minor nit: the matrix xfail asserts only `pytest.raises(SourceSnapshotError)` with no code match because A-12/IT-6 is undecided — lower precision than the vfr xfails, acceptable.

### 5. A-3 decision proposal — CONFIRMED on authority, FALSE-CLAIM on the §6 amendment snippet

Authority: `a3-decision-proposal.md:3-6` is an explicit `DECISION_REQUEST_PENDING` with "This document approves nothing and implements nothing"; §2 separates authorized A-9/A-2 from PENDING A-3/A-7/A-12/A-5/A-6; §8 frames everything as "after A-3 approval". No approval is claimed. No field is invented: all six proposed fields are directly measured by `src/gate3/container.py:155-201` — `duration_ts`/`duration_consistency` (`:190`), `tail_duration_ticks` (`:187,:197`), `presentation_origin_ticks` (`:198`), `stream_handler` (`:199`), `stream_identity_derivation` (`:200`) — and the proposal deliberately drops three design-list fields (`nb_frames`, `composition_offsets`, `has_b_frames`) with stated reasons (§3.2). §5.1's compatibility example is measured-true: I rebuilt the case-C bytes (`build_mp4(media_timescale=1000, sample_deltas=(40,80,40), ctts_offsets=(0,0,-40))`, 526 bytes, sha256 prefix `cfa25a6f`, matching `v1-evidence-baseline.md` §9.1) and v1 binds only `declared_vfr=True` (`pts=(0,40,80)`, `dts=(0,40,120)`); under a presentation-deltas-only basis it becomes CFR and that receipt would flip to refusal. §5.2's measured-gate codes are reproduced (see item 7).

**But §6 is defective as written (`a3-decision-proposal.md:178-201`):**

- `:192` — `assert "measured" in line or "facts" in line or "duration_ts" in "schema", line`. `"duration_ts" in "schema"` is a constant `False` (substring of a literal, unrelated to `line`), so the third escape hatch is dead. The intent was almost certainly `"schema" in line`, but as written the proposed replacement can reject a legitimate v2 line (e.g. `"duration_ts": duration_ts,`) that lacks the words "measured"/"facts".
- Even with the dead clause fixed, the replacement downgrades a hard token ban to a word-substring grep: any v2 author can satisfy it by naming a local `facts`/`measured` variable or by writing a comment. That is not "strictly checkable" (`:197-198`), and it weakens the invariant the brief required to stay strong. The amendment needs AST-level provenance (e.g. the token must appear only in a value bound from the parser result / evidence body), not substring matching.
- Citation range `:180` says `:276-282` asserts the token ban; the actual module-token ban is `tests/vip_fvs/adversarial/test_source_snapshot_temporal_safety.py:278-282` (`:276-277` is the nominal-rate loop), and the ban covers three modules, not only `vip_fvs/source_snapshot.py`.
- §4 cites the v1 VFR basis as `source_snapshot.py:599-600`, which is base numbering; on HEAD the same lines are `:606-607`. No numbering convention is stated (contrast `a3-alternatives-analysis.md`, which states its convention). Cosmetic but two docs disagree on which tree lines point at.
- §6's positive claim "Under A′ no other committed test needs amendment" is CONFIRMED: the bind-signature pin `:181-184` and the VFR-success pin `:187-202` keep their v1 meaning because D-3 keeps v1 creation and adds a new `bind_temporal_authority_v2`.

Net: no authority overreach; one substantive documentation defect (the proposed amendment is weaker/broken as written) that must be fixed before this proposal goes to the A-3 contract owner. It is not a code blocker.

### 6. IT-8 provenance handoff — CONFIRMED central claim; one counting FALSE-CLAIM

Central claim `it8-provenance-handoff.md:13` ("YES for measurement capability, NO for shipping today") is code-supported:

- the three strict-guard facts are already measured/persisted: `source_sha256`, `selected_stream_index`, `{"num":1,"den":timescale}` in the v1 evidence body (`src/vip_fvs/source_snapshot.py:619-623`), and `source_bytes_sha256`/`measured_stream_index`/`media_timescale` in the refinement byte-authority binding (`src/gate3/refinement.py:581-590`) with record-level `source_content_digest`/`stream_index`/`time_base` (`:612-616`);
- v1 evidence therefore supplies the three under different key names, and the consumer verifier prefers the refinement pointer rather than the snapshot binding: `source_evidence_path = refinement.get("source_probe_artifact_ref") or refinement.get("evidence_artifact_ref")` (`src/vip_fvs/real_preview_verifier.py:369`);
- the provenance comparisons are indeed vacuous when keys are absent: `evidence.get("source_bytes_sha256") and ...` (`:373-374`), `evidence.get("stream_index") is not None and ...` (`:375-376`), `evidence.get("media_timescale") is not None and ...` (`:377-378`), with re-probe checks at `:379-388`;
- the fixture chain never captures a snapshot: `_preview_fixture` (`src/vip_fvs/cli.py:202`) parses/writes a source probe (`:247-253`), calls `refine(..., container_path=str(source))` (`:281-293`) and attaches `source_probe_artifact_ref` (`:304`) — no `SourceSnapshotStore`;
- the real chain's parse-in-service blocker (A-1) and namespace blocker (A-7) are as stated; the "no dual-version dispatch" claim is CONFIRMED by `verify_temporal_authority`'s single exact-set gate (`source_snapshot.py:653-660`; relabel `schema_version: 2` measured to fail with `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH`).

Defect: `it8-provenance-handoff.md:146` and `:230` say "Exact 15-key canonical shape" / "requires the exact 15-key set". The v1 evidence object and the verifier set are **14 keys** (`src/vip_fvs/source_snapshot.py:653-657`; body `:614-628` = 13 body keys + `evidence_sha256`). The doc's own JSON block lists 14. Low-severity counting error; the substantive claim ("adding v2 keys makes v1 evidence unverifiable") is correct.

### 7. Refusal-code spot check — CONFIRMED

Each claimed code exists in `src/`, is reached by a real branch (not a dead literal), and was exercised by my probe and/or the green tests:

| Code | Source | Exercised by |
|---|---|---|
| `EDIT_LIST_ORIGIN_NOT_APPLIED` | `src/vip_fvs/source_snapshot.py:603`, `src/gate3/refinement.py:118` | HEAD probe nonzero origin; pre-fix receipt verify; new origin-refusal tests |
| `SNAPSHOT_TEMPORAL_FACTS_INVALID` | `src/vip_fvs/source_snapshot.py:601` | probe bool/missing origin; matrix wrong-type/missing timescale tests |
| `SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID` | `:660` | probe v1 receipt + extra `composition_offsets` |
| `SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH` | `:683` | probe relabel `schema_version: 2` |
| `SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED` | `:581` | matrix non-video/unsupported-stream cases (green) |
| `SNAPSHOT_TEMPORAL_STREAM_MISMATCH` | `:585` | matrix monkeypatched `stream_index` case (green) |
| `TIME_BASE_DOES_NOT_MATCH_NAMED_BYTES` | `src/gate3/refinement.py:113` | matrix R3 case via `recompute_tail` (green) |
| `SNAPSHOT_DIGEST_MISMATCH` / `SNAPSHOT_MANIFEST_DIGEST_MISMATCH` | `:523/:525/:739/:545` | matrix tampered digest/manifest cases (green) |

`SNAPSHOT_TEMPORAL_EVIDENCE_TYPES_INVALID`/`..._DECLARATION_INVALID` (`:672/:674`) are covered by matrix case 12 (green) and the required-set checks. No mismatch between docs and code was found.

### 8. Fabricated "PASSED/GREEN/VERIFIED" claims — no unsupported claim found

The only support claims in the wave docs are the test counts, digests, and probe codes; all were reproduced or independently re-derived above (fixture A `482 B`/`4b3e097d`, case C `526 B`/`cfa25a6f`, vfr file `6 passed, 2 xfailed`, test-file sha256 `3b4aab6e...` exact, matrix module `28 passed, 1 xfailed`, `6b186644d` `1122/2`). `it8-provenance-handoff.md:8` explicitly marks its counts `NOT_OBSERVED` by that lane — honest. Two provenance ambiguities rather than fabrications: the `dc9d44eab` "re-run ... 1150 passed" (`v1-coverage-matrix.md:69`) can only be a working-tree run with the matrix module still untracked (clean `dc9d44eab` is `1122/2`), and the matrix header `:24` says codes were "measured ... (HEAD 6b186644d)" although the file was first committed at `30a794013` — same explanation. `a3-alternatives-analysis.md`'s "52 committed snapshot tests remain green" figure is **NOT_OBSERVED**: the memo does not state the selection, so I could not reproduce that exact number (I measured `tests/vip_fvs` at HEAD = 1149 passed, 3 xfailed and the full `tests/gate3 tests/vip_fvs` = 1150/3).

## Defects, ordered by severity

1. **MEDIUM (documentation, A-3 proposal):** `a3-decision-proposal.md:186-198` proposed replacement for the pinned token invariant contains a dead always-False clause (`"duration_ts" in "schema"`) and, more importantly, replaces a hard token ban with a gameable "measured"/"facts" substring grep. As written it can both reject legitimate v2 lines and let future authors satisfy the provenance check trivially. Fix (AST/structure-based provenance requirement) **before the proposal is submitted to the A-3 contract owner**. No code blocked by this.
2. **LOW:** `it8-provenance-handoff.md:146,:229` say "15-key" v1 evidence; the object and verifier set are 14 keys (`src/vip_fvs/source_snapshot.py:614-628,:653-657`).
3. **LOW:** `v1-evidence-baseline.md` §3 cites the A-9 HEAD lines as `src/vip_fvs/source_snapshot.py:589, :596-598`; actual HEAD lines are `:591` (origin read), `:600` (type gate), `:602-603` (refusal). The `:589` line is `stream_count`; `:596-598` are unrelated guard lines.
4. **LOW:** `v1-coverage-matrix.md:69` says "pre-existing baseline (`1122 passed, 2 xfailed`)" without naming `6b186644d`; the wave base `5439bfcc` is `1109 passed` (0 xfailed), so a reader must not treat 1122 as the base. Likewise the `dc9d44eab` re-run figure is only achievable with the uncommitted matrix module in the working tree; state that explicitly.
5. **LOW:** `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:24` attributes the measured codes to `HEAD 6b186644d`, but the module was committed at `30a794013`; the measurement must have been a working-tree run.
6. **NIT:** matrix xfail `:375` matches any `SourceSnapshotError` rather than a specific code (A-12/IT-6 undecided) — acceptable precision trade-off, but it cannot distinguish "refused for the right reason".
7. **NIT:** `a3-decision-proposal.md:180` cites `test_source_snapshot_temporal_safety.py:276-282` for the token ban; the ban is `:278-282` and covers three modules. §4's `source_snapshot.py:599-600` citation uses base numbering while the document does not say so (HEAD `:606-607`).
8. **NIT:** `v1-evidence-baseline.md:6` "HEAD b790488aa" is stale relative to the review head (`30a794013`) and does not note the later test-only commits; its audit scope is the docs commit, so this is historical, not wrong, but should be dated.

## Scope / authority compliance summary

- A-9 (authorized (b)): implemented fail-closed, minimal, strict-int, literal-reusing; behaviour change is privilege-decreasing only; evidence payload/schema unchanged. **CONFIRMED.**
- A-2/IT-2 (authorized only inside v2/A-3): RED evidence only (two strict xfails + green defect pins), no behaviour change to v1 VFR basis. **CONFIRMED.**
- A-3 (PENDING (c)): decision request only; no v2 implementation, no v2 field emitted, no invented contract; one defective amendment snippet (D1). **No overreach.**
- IT-8 (PARKED_BLOCKED): analysis-only handoff with honest `NOT_OBSERVED` disclaimers and a correct "not unblocked by A-3" conclusion. **CONFIRMED.**
- 12-case matrix: limited to currently-authorized v1 behaviour; case 2 (`BLOCKED-PENDING-A3`) has no test; case 10 pins a real v1 defect with a strict-xfail corrected expectation. **CONFIRMED.**
- No forbidden path, no existing assertion weakened, no source-auth re-enforcement, no seconds×nominal-FPS arithmetic, nonzero elst origins never normalized (refused), unsupported stream mapping refuses. **CONFIRMED.**

## CERTIFICATION DISPOSITION

**CERTIFICATION DISPOSITION: CERTIFIED_WITH_NITS**

Blocking defects: **none** in source or tests. The one item the Lead must fix **before sending the A-3 proposal to the contract owner** (and ideally before opening the PR) is defect 1: `a3-decision-proposal.md:186-198` has a dead clause and a weaker, gameable invariant-replacement; replace it with a structural/AST-checkable provenance rule and correct the `:180` line range. Defects 2-5 are citation/counting fixes that can be handled in the same docs commit; the practical code and the measured evidence are sound.
