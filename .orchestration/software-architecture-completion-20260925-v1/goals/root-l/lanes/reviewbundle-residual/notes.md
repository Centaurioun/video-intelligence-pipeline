# lane-reviewbundle-residual — Root-L analysis notes

BASE SHA: `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` (verified)
WRITE MODE: read-only except this lane's `report.json` + `notes.md`

## 1. Origin of the literal residual string — FOUND

Exhaustive search:

```
git grep -n "REVIEW_BUNDLE_CONFLICT_PARTIAL_ARTIFACT" $(git for-each-ref --format='%(refname)')
```

The literal is **not** on HEAD, `origin/main`, `origin/integration/root-g-h-20260925-v1`, the
`execution/execution-portfolio-20260924-v1/*` refs, or `origin/controller/gate2/portfolio-v1`.
It appears in exactly six places across two refs.

**Authoritative record** (longest form, includes the verified publication order):

- ref: `origin/handoff/chatgpt-continuation-20260925-v2`
- path: `docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_FINAL_TECHNICAL_REVIEW_SCOPE_RATIFICATION_REQUIRED.md`
- blob: `59b6c6289ecf3dfb83417df7675c4993009396c6`, line 146, section
  `## 6. Pre-existing ReviewBundle conflict partial-write residual`

Quoted disposition:

```
REVIEW_BUNDLE_CONFLICT_PARTIAL_ARTIFACT=ACCEPTED_RELIABILITY_RESIDUAL
ROOT_G_BLOCKER=NO
ROUTE=GATE_2_RESTART_RECOVERY_IDEMPOTENCY_STUDY
```

Root G's own publication-order statement:

```
1. validated authoritative refinement artifact may be written;
2. then `save_review_bundle()` attempts exclusive sealed-bundle publication;
3. if a different sealed ReviewBundle already exists at the target path, `save_review_bundle()` raises `ValueError`;
4. the already-written refinement artifact can remain.
```

Supporting occurrences: `ROOT_G_FINAL_CODE_EVIDENCE_BOUNDARY_CLOSURE.md:101` (blob `37ff6766…`),
`outputs/18_ROOT_G_SCOPE_RATIFICATION_AND_FINAL_READ_ONLY_VERIFICATION_PROMPT.md:111` (blob `85dde658…`),
and on `origin/planning/software-architecture-torrent-completion-v1`:
design §8.5 `…design.md:578` (blob `bd82a8a8…`), execution plan `…execution-plan.md:204`
(blob `54a88231…`), and `prompts/ROOT_L_GATE2_RELIABILITY_SOFTWARE_COMPLETION.md:381`
(blob `eb80a5d5…`).

The Root-L prompt's own instruction confirms the decision tree used here:

> If it can be closed entirely by Gate-2-local synthetic/recovery machinery without modifying
> Root G, do so. If closing it requires changing a Root-G protected product surface: do not
> edit G; produce an exact contract delta for N/O; classify whether the residual remains
> fail-closed and non-blocking or becomes a software blocker.

## 2. review_bundle.py public API (360 lines, stdlib-only)

| Symbol | Lines | Behavior |
|---|---|---|
| `RECORD_TYPE` / `SCHEMA_VERSION` / `_RECORD_FIELDS` | 21–23 | `vip_fvs.review_bundle`, `.v1`, exactly 5 envelope fields |
| `_require_keys` | 98–101 | **exact set equality**; missing *and* extra keys raise |
| `_validate_payload` | 104–190 | 13 exact payload keys; `AWAITING_EDITORIAL_DECISION` + `decision is None`; exact nested key sets; candidate `MATCHED` + `binding_eligible is False`; refinement `MEASURED`; `display_only is True`; refinement identity/timebase must match source+generation; rejects non-finite floats |
| `_dependency_projection` | 202–217 | load-bearing identity only; **excludes** `bundle_id`, `run_id`, `created_at`, `presentation`, `probe_artifact_ref`, policy refs, `query.text`, `index_ref`, `evidence_artifact_ref` |
| `dependency_digest` | 220–225 | validates payload, SHA-256 of the projection |
| `record_digest` | 228–232 | SHA-256 over `record_id, record_type, record_schema_version, payload` |
| `ReviewBundle.create` | 252–266 | recomputes dependency digest; accepts incoming value only if equal or `0*64` sentinel, then overwrites |
| `ReviewBundle.from_record` | 268–279 | envelope + record digest + dependency digest recomputation; refuses any mismatch |
| `save_review_bundle` | 295–327 | temp `mkstemp` → write → `flush` → `fsync` → **`os.link` atomic exclusive publish** → unlink temp → fsync dir |
| `load_review_bundle` | 330–346 | canonical parse, lenient retry, full validation, canonicality re-check |
| `find_sealed_bundle` | 349–360 | non-recursive `sorted(root.glob("*.json"))`, skip unparseable, first dependency match |

## 3. Exact failure behavior per candidate meaning (all empirically executed)

1. **Same target path, same dependency / different record digest** →
   `ValueError: sealed ReviewBundle already exists with a different digest`;
   existing bundle preserved byte-for-byte. `save_review_bundle` **310–314**. Fail-closed.
2. **Two distinct files, same dependency / different record digest** →
   `find_sealed_bundle` **silently pick-firsts lexicographically** (`aaa.json` returned
   regardless of write order); no raise, no conflict signal. **353–359**. Not fail-open:
   both candidates pass full validation and share an identical recomputed dependency digest,
   so divergence is confined to non-load-bearing fields. Determinism caveat only.
3. **Truncated / empty / binary / non-canonical JSON** → always `ValueError`
   (`invalid ReviewBundle JSON`, or `ReviewBundle is not canonical sealed JSON` for
   valid-JSON-missing-LF). Never `None`, never partial. **332–340, 342–345**. Fail-closed.
4. **Interrupted save** → no partial target is observable: publication is `os.link` of an
   already-fsynced temp inode. Temp name `.review-bundle.json.<rand>` cannot match
   `*.json` (the random suffix terminates the name), so discovery never sees it — verified:
   `glob('*.json') == []` while `glob('*')` does match the dotfile. **301–327, 353**. Fail-closed.
5. **Partial artifact mis-sealed under a dependency_digest** → impossible twice over:
   discovery is non-recursive top-level only, while the refinement artifact lives in
   `output_root/refinement/`; and a refinement record read directly fails
   `_validate_record_envelope` (`record envelope has exactly five fields`).
   `review_bundle.py:353` is the **only** `glob()` in `src/vip_fvs`. Fail-closed.
6. **The authoritative residual** → `real_source_service.py:497` writes the refinement
   artifact, then `:530` calls `save_review_bundle`, which raises `ValueError`.
   That error is **not** caught or translated (the surrounding `try/except` at 349–381
   covers only probe/retrieve), so it escapes as a **bare `ValueError`** rather than the
   documented `RealSourcePreparationRefusal`. The new refinement artifact stays orphaned.
   Fail-closed (see §5) but a genuine recovery/idempotency wart.

## 4. Decisive empirical proof (zero real-workload evidence)

`review_bundle.py` was loaded directly by path (stdlib-only) and also driven through the real
`prepare_real_source` with `PYTHONPATH=src:experiments` and the repo `.venv`. A fabricated
source file containing `b"generated fixture bytes for integration"` (no media), a monkeypatched
`probe_real_source` / `retrieve_local_semantic` / `refine_retrieval_candidate`, and a tmp
`output_root` reproduce the residual exactly:

```
RUN1 ok. sealed bundle: review-bundle.json 90b742a8c4406eb1
RUN1 refinement files: ['ref-1.json']
RUN2: ValueError (escapes the documented refusal type!): sealed ReviewBundle already exists with a different digest
RUN2 refinement files: ['ref-1.json', 'ref-2.json']      <-- ref-2.json is the orphan partial artifact
pre-existing sealed bundle byte-unchanged: True
source media bytes unchanged: True
RERUN attempt-2 -> ValueError: ... (deterministic re-refusal)
```

Base suite unaffected: `tests/vip_fvs/unit/test_review_bundle.py`,
`tests/vip_fvs/integration/test_review_bundle_persistence.py`,
`tests/vip_fvs/integration/test_real_source_prepare.py` → **23 passed in 0.10s**
(`-p no:cacheprovider`; no repo writes).

This is the same synthetic pattern the checked-in integration test already uses
(`tests/vip_fvs/integration/test_real_source_prepare.py:45–128`), which proves the whole
service path is locally drivable without real media, models, or network.

## 5. Why the orphan artifact is inert (not fail-open)

`src/vip_fvs/real_plan.py:170` and `real_preview_verifier.py:246` reach an evidence artifact
only through a **sealed bundle's** `evidence_artifact_ref`. With publication refused there is
no bundle, so the orphan refinement artifact is unreachable as evidence. No evidence class is
upgraded, no invalid digest is admitted (the bundle's dependency projection pins
`refinement.evidence_digest`), the conflicting bundle is byte-unchanged, and source media is
untouched.

## 6. Gate-2 scoping fact (important for the parent)

`src/gate2/**` and `tests/gate2/**` **do not exist at the frozen base SHA** (nor on
`origin/main`, the handoff ref, or the planning ref). They exist only on
`origin/controller/gate2/portfolio-v1` (`src/gate2`: 17 files, `tests/gate2`: 25 files).

On that branch:

- `src/gate2/faults.py` registers `FaultClass.C_PARTIAL_ARTIFACT` under **`NOT_YET_HARNESSED`**,
  and `inject()` **raises `InjectionError`** for it: *"not yet harnessed; record
  NOT_YET_HARNESSED instead of scoring a pass"*.
- `src/gate2/branch_closure.py:21` records the reason: *"live injection needs the same shim;
  only offline state synthesis exists"*. `C_PARTIAL_ARTIFACT` has no `REPRESENTATIVE_PAYLOADS`
  entry.

So the residual's `ROUTE=GATE_2_RESTART_RECOVERY_IDEMPOTENCY_STUDY` lands on a Gate-2 fault
class that Gate-2's registered harness currently refuses to exercise — and the sanctioned route
stated on that branch *is* offline state synthesis, which is exactly what this lane performed.
Promoting the class to `HARNESSED` would additionally require editing `src/gate2/faults.py`
(a Gate-2 surface, **not** a Root-G surface).

The previously recorded `PLAN-COVERAGE.md:186` B10 bucket self-contradiction appears already
resolved on the current Gate-2 head (the register is now a clean `if/elif` over
`HARNESSED` / `NOT_YET_HARNESSED` / `UNREACHABLE`, and the symbol is `REPRESENTATIVE_PAYLOADS`
with no `C` entry).

## 7. Disposition

```
REMAINS_FAIL_CLOSED_AND_NON_BLOCKING_WITH_RECORDED_CONTRACT_DELTA
```

- **Fail-closed demonstration is fully closeable Gate-2-locally** with zero src edits and zero
  real-workload evidence (proven above).
- **The residual is not closeable *entirely* by synthetic machinery**, because eliminating the
  orphan partial artifact and routing the conflict through `RealSourcePreparationRefusal`
  requires a bounded product change in `src/vip_fvs/real_source_service.py`.
- **`src/vip_fvs/review_bundle.py` requires NO change** and no delta is proposed for it.
- Per the Root-L prompt, the delta is **recorded for N/O, not applied in G** (see
  `produced_contract_delta` in `report.json`).
- No blockers. Root G's `ROOT_G_BLOCKER=NO` is consistent with this finding.
