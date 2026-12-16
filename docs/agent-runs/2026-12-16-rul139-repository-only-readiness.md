# VIP-RUL-139 — Repository-only readiness findings

**Status:** `REPOSITORY_ONLY_TRACKS_COMPLETE / OWNER_AUTHORIZATION_AND_CONTAINMENT_BLOCKERS_REMAIN`
**Controller:** `01a27cae-eb8f-72b1-901f-f27eb53a39a7`
**Inspected engineering base:** `d31f593b84ad2ad1866977e025377038f0f62892`, tree `e5f8492594c8be4c2727c9ed9e64fb4617bc2167`.
**Canonical main:** `8b726fdb38835b808deddf6a654b22575abb3889` (`origin/main` matched).
**Scope:** repository-only analysis. No local runtime-root reads, symlink resolution, interpreter execution, package import, model/media operation, network probe, host/security change, or product edit.

## Track A — Runtime identity and current loader compatibility

### Evidence and status

- The committed v2 runtime profile declares Darwin arm64 / Python `3.13.18`; the v2 lock digest is `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`. RUL-137 D1 statically matched 49/49 package metadata records to it.
- D1 observed `bin/python`, `bin/python3`, and `bin/python3.13` as symlinks. They were not resolved or executed. **`RUNTIME_EXECUTABLE_IDENTITY_STATUS=NOT_OBSERVED`.**
- The tracked bootstrap entrypoint is `scripts/vip-runtime-bootstrap.py`; it defaults to profile v1 and must be explicitly selected with `--profile v2`. Its module-level repository path uses `Path(__file__).resolve()`, so invoking/importing it is not an appropriate substitute for read-only identity inspection. Do not use recovery mode for inspection.
- The current EG2 loader statically constructs `SentenceTransformer` with the supplied model root, `device="mps"`, `local_files_only=True`, and BF16 configuration, then uses the associated processor/encoders. This establishes a **static wiring description only**; it does not establish current interpreter identity, package importability, MPS behavior, current-candidate constructor compatibility, or operational qualification.
- R233 documents a historical qualified EG2 model load and a historical model-free v2 identity preflight. It also states that its frozen attempt-007 / `SYNTHETIC_ONLY` authority was campaign-bound and is not reusable for this pilot. **Historical successful execution is not current-candidate compatibility or current execution authority.**
- Relevant records: `config/runtime/eg2-mps-py313-darwin-arm64-v2.json`; `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock`; `scripts/vip-runtime-bootstrap.py`; `src/vip_fvs/eg2_model_loader.py`; `docs/agent-runs/2026-12-09-r193-runtime-readiness/R233_LIVE_IDENTITY_PREFLIGHT.json`; `R233_QUALIFIED_PILOT_IMPLEMENTATION_RECEIPT.md`; `R233_QUALIFIED_RUNTIME_INTEGRATION_CONTRACT.md`.

### Exact Owner authorization request — local inspection only

Authorize a bounded, read-only identity inspection of the previously Owner-authorized runtime root:

`[exact local path supplied in RUL-137; redacted from this repository record]` (runtime environment identity suffix: `eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000`). Before any local inspection, the Owner must confirm the full exact root and the allowed target boundary in the designated Principal Architect coordination conversation; this document alone does not provide an actionable local path. If that confirmation is absent, perform no local path operation.

Allowed entrypoints: only `bin/python`, `bin/python3`, and `bin/python3.13` beneath that root. Requested operations: `lstat` and `readlink` on these entries and the exact path components in their symlink chains; establish the final target path; if and only if the final target remains beneath this exact runtime root, read the target file to record SHA-256, size, file type, and static Mach-O architecture/build metadata. Do not inspect other files or directories. **If any link target escapes this root, stop before reading, hashing, executing, or inspecting the escaped target; return only the observed link text/target path for a new decision.** Reconfirm the repository profile/lock identity before use. No Python invocation, even version-only, is requested or authorized by this packet; any version-only execution requires a separate authorization naming the exact final target and command. No imports, recovery, model files, caches, inference, media, network, or mutations.

### R233 reconciliation

R233’s historical preflight identity and one historical qualified model load are useful prior evidence, but they are tied to a different execution context and bounded attempt. R233 explicitly says its frozen loader binding/attempt-007 authorization does not transfer to a new pilot; R233 did not invoke the loader in that current context. D1’s later static root inventory improves present artifact/lock identity evidence but leaves the interpreter symlink target unobserved. Thus static profile compatibility, executable identity, historical execution, present-candidate executable compatibility, and operational qualification remain distinct; only static profile/lock and artifact inventory matching are verified.

## Track B — D3 containment

| Control | Current evidence | Gap / smallest next step | Authority and verification boundary |
|---|---|---|---|
| Egress denial | Loader local-only flags and offline environment settings exist. A Linux Gate-0 `bwrap --unshare-net` route is a separate path. | No macOS/MPS D3 OS-level deny-egress boundary is evidenced. First identify an already authorized applicable boundary; if none is evidenced, D3 remains blocked. | Repository research only so far. A future harmless synthetic denial check requires separate authorization and must test the selected exact boundary; no probe was run. |
| Watchdog / process tree | `LocalV2ServingSupervisor` has a deadline and terminates/reaps its spawned child. `PilotAttemptRunner` starts a new session and signals a process group. | The former targets its direct serving child; the latter is not established as a compatible D3 wrapper. Bind the exact serving candidate to a total-deadline supervisor that terminates/reaps its process tree, or report NOT_READY. | Any implementation needs a bounded grant. Synthetic child-plus-grandchild timeout/termination test is proposed only. |
| RSS / MPS | EG2 Stage C tracker samples at pre/post model load and before/after encoder calls, latches on observed limit excess, and fails on missing MPS observations. Local V2 serving uses sampled threshold checks and does not fail closed when MPS observation is absent. | Neither gives continuous monitoring during a long operation or an OS memory quota. Use a watchdog/resource monitor for in-flight operations and make missing required MPS evidence fail closed for the selected path. | No new test or runtime action occurred. Synthetic injected threshold/missing-sample and in-flight timeout checks are proposed only. RSS and MPS driver allocations overlap on unified memory. |
| Scratch/cache | Stage C counts regular-file bytes beneath a configured root at operation-bound sample points. | Directory walking is neither write confinement nor a hard quota. Bind every writable cache/scratch location to an attempt-private root and add enforceable quota/write-boundary controls; otherwise abort before D3. | No containment, cache inspection, or write occurred. Synthetic path-escape and over-quota refusal checks are proposed only. |

**D3 readiness remains `NOT_READY`.** Existing offline flags are not OS egress denial; sampled resource accounting is not a watchdog or quota. The proposed RUL-138 numeric envelope is not configured or qualified. No VM/user/Parallels/new generalized subsystem, host setting, entitlement, or firewall change is recommended or authorized here.

## Track C — P3 end-to-end execution contract

| Transition | Existing code/evidence | Classification |
|---|---|---|
| Admitted snapshot → pilot index | `pilot_index.py`; `authenticate_actual_pilot_video_snapshot` in `pilot_retrieval.py`; admission/trust contracts. | `IMPLEMENTED` for components; current study corpus/run `CURRENT_END_TO_END_NOT_OBSERVED`; rights/source authority `MISSING_AUTHORITY`. |
| Frozen query → metadata arm | `StudyQuery` and `rank_metadata_videos` in `retrieval_study_adapter.py`, explicit metadata fields, `MATCHES_ONLY` plus separate `FORCED_TOP_K`. RUL-134 receipt records synthetic component tests. | `COMPONENT_VERIFIED`; approved frozen queries are `MISSING_AUTHORITY`. |
| Local semantic index → retrieval | `pilot_index.py`; `retrieve_actual_pilot_video_windows` in `pilot_retrieval.py`; `search_admitted_ordinary_v2_video_snapshot` and `_score_video_window_snapshot` in `video_retrieval.py`. | `IMPLEMENTED`; bounded historical execution exists in older receipts; current RUL-130B execution is unauthorized and `CURRENT_END_TO_END_NOT_OBSERVED`. |
| Semantic hits / metadata rows → study candidates | `temporal_candidate_from_video_window_hit` and `video_candidates_from_metadata_ranking` in `retrieval_study_adapter.py`. | `COMPONENT_VERIFIED` synthetically. |
| Temporal candidates → moments and blinded judging | `cluster_moments` and `build_judgment_bundles` in `retrieval_study_adapter.py` preserve private resolver/arm mapping separately from the blinded judge bundle. Source-native PTS/timebase fields are carried in candidate contracts. | `COMPONENT_VERIFIED` synthetically; real-source ranked candidate artifact `CURRENT_END_TO_END_NOT_OBSERVED`. |
| Frozen labels → metrics | `recompute_metrics` in `retrieval_study_adapter.py`, with fixed-K denominators, execution states, no-match/abstention handling, and separate video/moment results. | `COMPONENT_VERIFIED` synthetically; current frozen labels/results `CURRENT_END_TO_END_NOT_OBSERVED`. |

### P3 disposition

The components are composable in principle; absence of a current run does **not** establish that retrieval functions are absent. No study-level caller/CLI was observed that takes one admitted corpus and frozen query set, executes both arms, records a completion state (including completed-empty) per query/arm, emits paired ranked result and blinded/private artifacts, then recomputes from frozen labels. This is a missing observed orchestration/evidence contract; exact code absence is not claimed repo-wide without a dedicated exhaustive search. The accepted primary remains video-level `success@5`; absolute semantic moment usefulness is a separate measure. `MATCHES_ONLY` is primary; `FORCED_TOP_K` is sensitivity. No calibrated false-positive assertion claim is introduced; report no-match any-result behavior separately from judged usefulness contradictions.

If a later Architect packet approves implementation, the smallest candidate is a pure study-run orchestrator over existing contracts, with a deterministic per-query/per-arm completion ledger and separate ranked, blinded, private mapping, and frozen-label metric artifacts. Do not change shared ranking code. Candidate ownership would be limited to a new `src/vip_fvs/retrieval_study_run.py` and matching unit tests, only after design adjudication. Synthetic TDD should cover completed-empty vs failed, arm/query pairing, exact provenance propagation, stable blinding without resolver leakage, label-free export, and recomputation determinism; verify with the focused synthetic suite, four RUL-136 regressions, workspace verifier, secret scan, and independent review. This is a proposal, not implementation authority.

## Next decision-ready frontier

1. Owner decides whether to authorize the exact, root-contained symlink/read/hash/static-metadata inspection above. This does not authorize version execution or model execution.
2. In parallel, Architect/Owner decide whether to authorize a bounded design/implementation packet for a D3 watchdog/resource/scratch containment remedy. If an existing macOS egress boundary cannot be evidenced without host probing/configuration, D3 stays held pending a specific external decision.
3. Architect adjudicates whether to issue a narrow P3 orchestration adapter design/implementation packet. No pilot run follows without P0–P2 decisions and a separate RUL-130B grant.

RUL-059/RUL-060 remain unresolved; T10-B1 remains HELD. D2, D3 execution, RUL-130B execution, app/Bridge launch, security mutations, canonical-main mutation, product acceptance and Gate promotion remain unauthorized.

## Lane provenance

- Track A: native thread `01a27e6d-1ed9-79a0-9222-be0e89f8b523`, Luna Medium; read-only, exact base/tree, detached clean worktree. No symlink or local root operation. Two attempted broad source reads failed, then bounded static searches succeeded; findings above use successful tracked evidence only.
- Track B: native thread `01a27e6d-1edc-7f21-8330-fcd6ac9745b7`, Luna Medium; read-only, exact base/tree, detached clean worktree. One overly broad repository search failed; subsequent scoped searches and source reads completed. No runtime/network/host action or write.
- Track C: native thread `01a27e6d-1ef4-7bc2-819a-1890be641e0f`, Luna Medium; read-only, exact base/tree, detached clean worktree. No test, media, index, embedding, retrieval, model or write operation.

## Six-cycle synthesis

1. **Need:** resolve only the three concrete readiness gaps without repeating accepted adapter or D1 work.
2. **Evidence:** tie runtime claims to static profiles/locks and dated R233 receipts; tie D3 controls to the exact code path; trace P3 through actual existing interfaces.
3. **Countercheck:** historical success, component tests, operation-bound sampling, and proposed limits do not prove current execution, continuous containment, or pilot utility.
4. **Authority:** keep interpreter target resolution conditional on Owner approval; keep D3 and real-media execution unauthorized; keep code implementation separate from design.
5. **Failure and privacy:** failed exploratory search commands are disclosed; no local-root or media data was inspected; exact local root is redacted from the repository record.
6. **Decision:** pursue a bounded identity inspection request, a minimal containment remedy only if an existing host boundary is evidenced, and a separately adjudicated P3 orchestration adapter only if the Architect confirms the identified gap.
