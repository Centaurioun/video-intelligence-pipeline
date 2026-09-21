# TASK PACKET — Exact Developer-Local Real Semantic Pilot v1

**Packet ID:** `VIP-LOCAL-SEMANTIC-REAL-PILOT-V1-20260921`  
**Executor:** fresh Codex main orchestrator  
**Primary root:** `/Users/yusuf/Repos/video-intelligence-pipeline`  
**Execution branch:** `experiment/local-semantic-real-pilot-v1`  
**Execution starting ref:** `c74a5206bb234b4168a4058d081a7d7bc6d827cf`  
**Implementation authority:** `integration/local-semantic-pilot-v1@ca3e1785b8a590f0952bf1760260be5f9eeb0866`  
**Control branch:** `control/local-semantic-real-pilot-v1`  
**Canonical main at packet creation:** `ec2a223cb127852bc3f1f1e1841bc04a9a66e56f`

## 1. Owner authorization

On 2026-09-21 the owner explicitly authorized the exact real-media pilot previously proposed in chat.

Authorized source:

`/Users/yusuf/Movies/kolaj-1-uzun.mp4`

Authorization artifact already committed on the execution branch:

`docs/authorizations/2026-09-21-kolaj-1-uzun-local-semantic-pilot.json`

Authorization commit:

`c74a5206bb234b4168a4058d081a7d7bc6d827cf`

The authorization binds the historical source identity:

`3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`

If a fresh preflight SHA-256 differs, STOP with `SOURCE_IDENTITY_CHANGED`; the owner authorized the historical byte identity, not arbitrary bytes now occupying the path.

Authorized purpose:

`bounded developer-local semantic retrieval pilot`

Authorized model:

- identity: `google/siglip-base-patch16-224`
- revision: `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- weights SHA-256: `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`
- model root: `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- runtime root: `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`
- preferred device: `mps` if freshly verified available; otherwise `cpu` is an allowed local fallback only when recorded explicitly in evidence. Never silently fall back.

Authorized local data roots:

- index: `/Users/yusuf/.local/share/video-intelligence-pipeline/pilots/2026-09-21-kolaj-1-uzun/index`
- output: `/Users/yusuf/.local/share/video-intelligence-pipeline/pilots/2026-09-21-kolaj-1-uzun/output`

Authorized stages:

`decode, thumbnail, embed, index, query, refine, report`

No other real source or directory is authorized.

## 2. Explicit non-authorization

This pilot does NOT authorize:

- any sibling or archive media;
- directory-wide media discovery;
- provider/cloud/API calls;
- model download/change/repair;
- dependency installation;
- production render/export;
- Gate promotion;
- Gate-1 winner claims;
- Gate-2 scale expansion;
- canonical-main merge/write;
- destructive Git;
- source mutation.

Source is strictly read-only.

## 3. Pilot question

Using the newly integrated current local-semantic implementation, can the exact authorized source be:

1. indexed once with the frozen local SigLIP representation;
2. queried with the same seven frozen natural-language queries;
3. produce useful ranked candidate moments comparable to the preserved historical observations;
4. carry attributable source SHA + measured integer PTS + source-native timebase;
5. pass selected candidates through deterministic source-native refinement without treating semantic timestamps as edit boundaries;
6. preserve the source bytes exactly;
7. do all of the above locally without provider/cloud/model-download activity?

This is a bounded pilot result, not a Gate promotion or generalization to the archive.

## 4. Required authority/read order

Before execution read:

- `AGENTS.md`
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` if present on the execution lineage
- `docs/superpowers/specs/2026-09-21-local-semantic-pilot-design.md` from `767b0f1b4fdad147ca4314076ca0829772f49a5d`
- `docs/superpowers/plans/2026-09-21-local-semantic-pilot-implementation-plan.md` from `528b3a3a32eb68fa95f8e485a4f3785483dbef4a`
- `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md`
- the exact authorization JSON above.

## 5. Start synchronization

Before real-media access:

1. inspect branch/worktree topology and dirty state;
2. `git fetch --prune origin`;
3. verify canonical `main == origin/main`;
4. synchronize `experiment/local-semantic-real-pilot-v1` non-destructively;
5. preserve unknown dirty state;
6. establish an isolated execution worktree following Superpowers/repository rules;
7. verify the execution branch contains authorization commit `c74a5206...`.

No reset, rebase, force-push, clean, destructive stash, or canonical-main write.

## 6. Main / child orchestration

Main and every child use **GPT-5.6 Luna / Medium**.

Main is scheduler, dispatcher, evidence adjudicator, integrator, checkpoint owner, and verifier.

Use the highest useful dependency-safe concurrency. Do NOT manufacture duplicate work.

This pilot has one intentionally serial expensive operation: the real one-file index build. Do not start duplicate real indexing jobs merely to occupy agents.

Use parallel children aggressively around it for independent preflight, historical-baseline extraction, evidence review, per-query analysis, temporal/refinement review, performance analysis, and final challenge.

Children use clean context, narrow ownership/read-only scopes, file-backed details, compact handoffs, and leave the active schedule when terminal.

## 7. Phase A — parallel preflight frontier

Before any decode/embed/index operation, run these independent lanes concurrently.

### A1 — source identity
Read-only:
- stat exact source;
- compute SHA-256;
- compare to authorized `3834a376...`;
- record size + mtime_ns;
- do not decode.

BLOCK if digest differs.

### A2 — model identity
Read-only:
- verify model root;
- hash `model.safetensors`;
- verify exact recorded digest;
- verify required processor/tokenizer assets;
- do not load model yet.

BLOCK if identity differs.

### A3 — runtime/device
Read-only:
- verify exact Python runtime exists;
- verify required imports without installation;
- verify MPS built/available;
- record versions.

### A4 — authorization contract
Use current `vip_fvs.pilot_authorization` code to load and validate the tracked authorization artifact against:
- exact source;
- exact model contract;
- exact index root;
- exact output root.

Do not proceed if it fails.

### A5 — local data roots
Verify index/output roots are task-owned or absent.

If an authorized root already contains unknown data, do not delete it. Preserve it and choose a child run directory under the already-authorized root, while keeping the authorization root itself unchanged.

### A6 — offline/no-egress guard
Before real model execution:
- set `HF_HUB_OFFLINE=1`;
- set `TRANSFORMERS_OFFLINE=1`;
- retain `local_files_only=True` and `trust_remote_code=False` from implementation;
- confirm no provider/cloud configuration is used.

If `sandbox-exec` is available and a harmless local command proves a temporary `(deny network*)` profile works without privileged/persistent system changes, run the real index/query subprocesses under that temporary profile.

If OS/process-level denial is unavailable, do not modify system firewall state. Continue only with the structural local-only controls above and report `OS_EGRESS_DENIAL=NOT_OBSERVED`; do not overclaim runtime network proof.

### A7 — historical baseline freeze
Extract, without reinterpretation:
- source facts;
- seven exact queries;
- rough anchors;
- prior Top-1 / anchor-rank observations;
- prior quality caveat;
- prior 51.30 s persistent-index wall time;
- prior query times;
- prior generation/space IDs.

### A8 — command rehearsal
On synthetic fixtures or `--help` only:
- verify current CLI argument names;
- verify exact real command construction;
- do not touch the real source.

### A9 — refinement rehearsal
On synthetic/local fixture only:
- verify the procedure for taking a SearchHit integer PTS;
- parse measured source-native PTS;
- choose the next actual measured PTS via `PtsTable.first_strictly_after`;
- call `refine_retrieval_candidate`;
- never generate endpoints with seconds × nominal FPS.

### A10 — report/rubric freeze
Freeze the exact evaluation rubric in the local ledger before seeing new query results.

## 8. Frozen query set

Run these exact strings, unchanged:

1. `two young women taking a selfie inside a shopping mall`
2. `a line of ballet students standing in a dance studio`
3. `a group of dancers rehearsing together in front of mirrors`
4. `a male dance instructor leading a group dance rehearsal`
5. `three women taking a selfie outdoors in front of a historic castle and fountain`
6. `a large Gothic cathedral in a city square`
7. `a poster showing a male ballet dancer leaping through the air`

No post-hoc query rewrite, prompt engineering, template tuning, score threshold tuning, or model change.

Frozen rough human anchors from prior evidence:

- Q1 ~3 s
- Q2 ~57 s
- Q3 ~134 s
- Q4 ~157 s
- Q5 ~174 s
- Q6 ~204 s
- Q7 ~220 s

These are approximate editorial observations, not exact boundaries.

## 9. Frozen pilot-quality rubric

Use a transparent anchor-retrieval rubric for this reproduction pilot:

- `STRONG`: at least one Top-3 hit lies within ±2.25 s of the frozen rough anchor;
- `USEFUL`: otherwise, at least one Top-5 hit lies within ±4.5 s;
- `WEAK`: otherwise, at least one Top-5 hit lies within ±9.0 s;
- `MISS`: no Top-5 hit lies within ±9.0 s;
- `NOT_OBSERVED`: query result unavailable.

This rubric measures recovery of previously human-observed scenes at the frozen 4.5 s sampling density. It is NOT exact-boundary accuracy and NOT a general semantic-quality benchmark.

If the harness genuinely supports direct visual inspection of the produced thumbnails, a separate clean-context visual-review lane may additionally assign `VISUALLY_OBSERVED` relevance notes. If visual inspection is unavailable, do not fabricate it. Anchor-based labels remain the primary frozen pilot rubric.

Proceed signal from the approved design:
- at least 5 of 7 `STRONG + USEFUL`;
- no more than 1 `MISS`;
- explanations for every non-STRONG result.

This is a pilot proceed signal only, not Gate promotion.

## 10. Phase B — exact real-media index

Only after every load-bearing preflight passes:

1. compute and persist source SHA immediately before processing;
2. create task-owned index/output directories under the authorized roots;
3. run exactly one real persistent-index build against the exact file, not its directory;
4. use current `persistent_local_index.cli index`;
5. use:
   - sampling interval fixed by implementation at 4.5 s;
   - Top-K later = 5;
   - explicit frozen identity/revision/digest;
   - MPS when available and selected;
   - no fake embedder;
6. capture stdout/stderr, exit status, wall time, device, generation ID, row range, source digest;
7. after indexing immediately recompute source SHA and compare;
8. verify source size/mtime did not change;
9. verify no other real source was indexed;
10. never commit thumbnails, vectors, model files, SQLite index, or source-derived binary media to Git.

If the index command fails:
- use systematic-debugging;
- fix only within the experimental branch with TDD if it is a code defect inside authorized scope;
- three root-cause-confirmed failed fixes in one load-bearing subsystem => architecture stop.

## 11. Phase C — repeated seven-query real search

After one successful index:

Run one seven-query invocation using the exact query set and `top_k=5`.

Then run a second equivalent seven-query invocation with the same batch shape.

Requirements:
- no source decode;
- no image re-embedding;
- no index mutation;
- no query rewrite;
- text embedding uses current real local SigLIP path.

Use fail-fast FFmpeg/ffprobe PATH traps during query if they can be introduced without altering semantics; any attempted media decode is a failure.

Compare both invocations:
- Top-5 row IDs;
- source SHA;
- integer PTS;
- timebase;
- thumbnail identity;
- ranking;
- scores.

Same-shape repeatability should be exact where the current runtime produces exact output. If only tiny float differences appear, quantify them and preserve ranking comparison rather than hiding them.

## 12. Phase D — parallel query analysis

Once query JSON is frozen, dispatch seven independent read-only lanes, one per query.

Each lane receives only:
- exact frozen query;
- frozen rough anchor;
- Top-5 results;
- historical comparable observations.

Each returns:
- frozen-rubric label;
- best anchor-near rank;
- nearest Top-5 delta in seconds calculated from PTS/timebase;
- Top-1 timestamp/score;
- comparison with historical observation;
- no exact-boundary claim.

Also dispatch independent lanes for:
- generation/semantic-space identity comparison;
- determinism/repeatability;
- performance breakdown;
- provenance/source-identity audit.

## 13. Phase E — deterministic source-native refinement

Semantic hits are candidates only.

For each query Top-1 candidate, refine using the original authorized source bytes:

1. read the hit's **integer** `pts` and source-native timebase;
2. parse source-native timing from the named source;
3. construct the measured PTS table;
4. choose the endpoint as the next **actual measured PTS member** using `first_strictly_after(hit.pts)`;
5. call `vip_fvs.refinement_adapter.refine_retrieval_candidate`;
6. require source digest match;
7. require source hash unchanged before/after refinement;
8. record binding eligibility and measured refinement ID.

If a Top-1 hit has no next measured PTS:
- use only an admissible measured stream-tail path if current Gate-3 code can prove it;
- otherwise record `NOT_OBSERVED` for that refinement rather than inventing an endpoint.

Never use:
- seconds × nominal FPS;
- nominal frame-number arithmetic;
- semantic/provider timestamps as exact cut boundaries.

To avoid needless I/O contention, source-native refinement may use a bounded concurrency of 2–4 lanes rather than saturating all agent slots.

No edit plan, production render, or export is authorized by this pilot.

## 14. Phase F — source immutability and local-only closeout

At the end recompute:
- source SHA-256;
- size;
- mtime_ns.

Require equality with preflight and pre-index state.

Record:
- model digest;
- processor/model-space identity;
- generation ID;
- source SHA;
- sample count;
- query results;
- refinement results;
- timing;
- device;
- offline guard state;
- whether OS-level egress denial was actually observed.

Do not say `NETWORK_EGRESS_DENIED` unless it was actually enforced and evidenced.

## 15. Durable evidence

Commit only compact text/JSON evidence to the experiment branch.

Required tracked artifacts:

- `docs/experiments/2026-09-21-local-semantic-real-pilot-report.md`
- `docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json`
- `docs/agent-runs/run-20260921-local-semantic-real-pilot/ledger.md`

The report must clearly separate:
- fresh MEASURED facts;
- historical comparison;
- anchor-based pilot labels;
- VISUALLY_OBSERVED notes, only if actually observed;
- EDITORIAL_INFERENCE;
- NOT_OBSERVED limitations.

Do not commit:
- source media;
- thumbnails;
- model weights;
- vectors;
- SQLite index;
- temporary logs containing irrelevant local data;
- large binary artifacts.

## 16. Final challenge/review

Use 2–4 clean read-only review lanes in parallel:

1. source/provenance/authorization;
2. temporal/refinement authority;
3. semantic-quality/report truthfulness;
4. offline/no-overclaim + repository hygiene.

Review blockers:
- source changed;
- unauthorized media accessed;
- model/digest mismatch;
- hidden model/provider/network fallback;
- semantic timestamps upgraded to exact authority;
- results/rubric changed after seeing outputs;
- evidence report contradicts raw normalized results.

Fix only evidence/reporting or bounded experimental-code defects supported by root-cause evidence. Do not widen scope.

## 17. Pilot dispositions

### `PASS`

All technical invariants hold AND:
- source unchanged;
- exact authorized source only;
- real index succeeds;
- seven-query search succeeds;
- repeat search is ranking-stable;
- at least 5/7 queries are `STRONG + USEFUL`;
- no more than 1 `MISS`;
- source-native refinement is binding-eligible for at least 5/7 Top-1 candidates, with remaining cases explicitly explained;
- no provider/cloud/model-download activity;
- final review finds no load-bearing contradiction.

### `MIXED`

Technical path works and source/safety invariants hold, but pilot usefulness/refinement proceed signal is not fully met.

### `FAIL`

A reproducible technical or quality failure occurs within the authorized pilot, but evidence is complete and attributable.

### `BLOCKED`

Use only when execution cannot safely proceed, e.g. source identity changed, model assets changed/missing, authorization no longer matches, destructive action would be needed, or remote durability cannot be achieved.

None of PASS/MIXED/FAIL changes Gate maturity.

## 18. Remote durability

After each coherent evidence checkpoint:
- integrate accepted text/code changes;
- run appropriate checks;
- fetch origin;
- push `experiment/local-semantic-real-pilot-v1`;
- fetch and verify remote checkpoint.

Before terminal response:
- persist report/results/ledger;
- verify no forbidden binary artifacts are staged;
- push experiment branch;
- fetch again;
- require local experiment HEAD == remote experiment HEAD;
- verify canonical main == origin/main and unchanged.

## 19. Terminal response

Return only:

```
LOCAL_SEMANTIC_REAL_PILOT_DISPOSITION=<PASS|MIXED|FAIL|BLOCKED>
BRANCH=experiment/local-semantic-real-pilot-v1
HEAD=<sha>
REMOTE_HEAD=<sha>
LOCAL_REMOTE_EQUAL=<YES|NO>
SOURCE_SHA_BEFORE=<sha>
SOURCE_SHA_AFTER=<sha>
SOURCE_IMMUTABLE=<YES|NO>
MODEL_STATE=<state>
RUNTIME_DEVICE=<mps|cpu|unobserved>
GENERATION_ID=<id or unobserved>
SPACE_ID=<id or unobserved>
INDEX_RESULT=<summary>
INDEX_WALL_TIME=<seconds or unobserved>
QUERY_REPEATABILITY=<summary>
QUALITY=STRONG:<n>,USEFUL:<n>,WEAK:<n>,MISS:<n>,NOT_OBSERVED:<n>
PROCEED_SIGNAL=<PASS|FAIL>
REFINEMENT_BINDING=<n>/7
NETWORK_GUARD=<OS_DENY_OBSERVED|STRUCTURAL_LOCAL_ONLY|UNOBSERVED>
PROVIDER_NETWORK_ACTIVITY=<NO_OBSERVED|OBSERVED>
MODEL_DOWNLOAD=NO
UNAUTHORIZED_MEDIA_ACCESS=NO_OBSERVED
FINAL_REVIEW=<PASS or concise blocker>
REPORT=docs/experiments/2026-09-21-local-semantic-real-pilot-report.md
CANONICAL_MAIN_CHANGED=NO
NEXT_STEP=<one sentence grounded in evidence>
```

Do not paste raw Top-5 JSON, thumbnails, full logs, or child transcripts into chat.
