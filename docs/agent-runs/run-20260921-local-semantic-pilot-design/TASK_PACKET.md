# TASK PACKET — Local Semantic Pilot Design v1

**Packet ID:** `VIP-LOCAL-SEMANTIC-PILOT-DESIGN-V1-20260921`  
**Executor:** fresh Codex main orchestrator  
**Mode:** architectural design only; no product implementation  
**Planning branch:** `planning/local-semantic-pilot-v1`  
**Canonical main authority:** `ec2a223cb127852bc3f1f1e1841bc04a9a66e56f`  
**Completed FVS execution branch:** `integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`

---

## 1. Objective

Design the next product milestone after the now-functional local/synthetic FVS.

Target product outcome:

```
authorized developer-local media
-> real local image embedding
-> real local text embedding
-> persistent local semantic index/search
-> useful ranked candidate moments
-> existing FVS source-native refinement
-> explicit editorial decision
-> versioned plan
-> local/synthetic render + verifier/QC + receipt
```

The design should move from deterministic/fake embedding integration toward a genuinely useful **local semantic pilot** without silently widening authorization.

This is NOT Gate-1 winner selection, NOT Gate-2 scale work, NOT production readiness, and NOT protected/archive execution.

---

## 2. Verified starting evidence

### FVS

Remote branch:

`integration/functional-vertical-slice-v1@48d8889e2bc36f808128250bc67e794ff49b43f3`

Reconciled state:

`FVS_MILESTONE_FUNCTIONAL`

See:

`docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md`

The FVS already connects inventory -> retrieval -> measured PTS refinement -> editorial decision -> edit plan -> synthetic render -> verifier/QC -> receipt.

### Persistent local semantic index

Historical source branch:

`experiment/persistent-local-semantic-index-v1@93f5d362091555937bf00ed221bb8dc24d656573`

That branch contains the fuller real-model lineage, including:

- `experiments/persistent_local_index/embedding.py`
- `experiments/persistent_local_index/cli.py`
- persistent generation/index/search/storage code

The integrated FVS intentionally imported only the dependency closure needed for fake-embedder/local synthetic operation, so the historical full test directory currently has deferred missing-module collection references for `cli` / `embedding`.

### Prior real semantic spike

Repository evidence:

`docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`

Historical spike branch:

`experiment/single-video-semantic-spike-v1@0c14fce1fa979d466292fbd5cfd1e876bfacee92`

That experiment recorded a previously downloaded/frozen local model:

- model identity: `google/siglip-base-patch16-224`
- frozen revision: `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- recorded weights SHA-256:
  `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`
- historically recorded local model root:
  `/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`
- historically recorded runtime root:
  `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv`

The same spike recorded:
- corrected SigLIP text preprocessing with `padding="max_length"`;
- MPS semantic equivalence;
- final real-video diagnostic quality 5 STRONG / 2 USEFUL / 0 MISS on seven fixed queries;
- optimized measured RTF ~0.169;
- no provider/cloud use;
- no source mutation.

These are historical observations, not current authorization.

---

## 3. Hard authorization boundaries

This design task may:

- inspect Git/repository evidence;
- inspect local model/runtime existence and metadata read-only;
- hash already-present local model files;
- inspect installed package/runtime versions;
- inspect MPS availability;
- design code/tests/interfaces;
- use synthetic fixtures for design validation.

This design task must NOT:

- download any model;
- call Hugging Face/network/provider/cloud endpoints;
- execute on protected/archive media;
- execute a new real-media semantic retrieval run;
- change model weights;
- install dependencies;
- perform production render/export;
- promote any Gate;
- write product code;
- mutate canonical main;
- perform destructive Git.

If the historically recorded model/runtime no longer exists, record that as `MODEL_ASSETS_NOT_OBSERVED`; do not replace it by downloading anything.

---

## 4. Required Superpowers

Use:
- `brainstorming`
- `dispatching-parallel-agents`
- `verification-before-completion`

Use `systematic-debugging` only if contradictory repository/runtime evidence is discovered.

Do NOT use:
- `writing-plans`
- `test-driven-development`
- `subagent-driven-development`
- `executing-plans`

This Goal writes only the architectural design. Owner review is required before implementation planning.

---

## 5. Orchestration / remote durability

Read and follow:

- `AGENTS.md`
- `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`

Main and all children use GPT-5.6 Luna / Medium.

Main = scheduler / adjudicator / synthesizer / verifier.

Use clean-context children and file-backed detailed scratch.

Because this is a broad design investigation, seek roughly 8–14 genuinely independent analysis lanes initially. More only if useful.

Do not create filler lanes.

---

## 6. Start synchronization

Before substantive analysis:

1. `git fetch --prune origin`;
2. safely synchronize canonical main / origin-main;
3. verify `planning/local-semantic-pilot-v1` against origin;
4. record exact starting SHAs;
5. preserve unknown dirty state.

No child dispatch before synchronized base is known.

---

## 7. Required parallel investigation lanes

Run these concurrently where safe.

### Lane A — current FVS seam

Inspect `48d8889...`.

Map exactly:
- where fake embedder is enforced;
- retrieval adapter inputs/outputs;
- generation/model-space identity handling;
- candidate -> refinement handoff;
- CLI/public API seam that must change for real local embeddings.

Return exact paths/symbols and minimum adapter changes.

### Lane B — historical real embedding implementation

Inspect `93f5d362...`.

Map:
- `embedding.py`;
- `cli.py`;
- model/session loading;
- image/text embedding interfaces;
- device selection;
- weights digest verification;
- preprocessing contract;
- test coverage.

Classify components as:
- `REUSE_AS_IS`
- `ADAPT`
- `EXTRACT_MINIMAL`
- `DEFER`

### Lane C — underlying Gate-0 SigLIP adapter lineage

Find the exact immutable branch/ref containing the historical
`LocalSiglipEmbeddingAdapter` used by the spike/persistent index.

Verify:
- model loading contract;
- CPU/MPS assumptions;
- text padding behavior;
- expected inputs;
- digest checks;
- tests.

Do not assume the current main contains it.

### Lane D — local model inventory

Read-only local inspection.

Check the recorded model root first.

Verify:
- directory exists or not;
- `model.safetensors` exists or not;
- current SHA-256;
- processor/tokenizer/config asset presence;
- disk size;
- no file modification.

Do NOT load/download/repair the model.

Return one state:
- `VERIFIED_PRESENT_MATCHING`
- `PRESENT_DIGEST_MISMATCH`
- `PARTIAL_ASSETS`
- `MODEL_ASSETS_NOT_OBSERVED`

### Lane E — local runtime inventory

Read-only inspection of:
- recorded historical Python environment if present;
- current project Python/uv runtime;
- installed torch/transformers/tokenizers/sentencepiece/safetensors/Pillow/numpy;
- FFmpeg/ffprobe;
- MPS built/available status.

Do not install anything.

Determine whether implementation can reuse current runtime or needs an environment/bootstrap task.

### Lane F — network/offline safety design

Inspect model-loading code and package behavior.

Define exact mechanism ensuring the pilot:
- never downloads;
- never resolves remote model IDs;
- uses an absolute local model root;
- validates weight and processor digests before inference;
- fails closed when assets are missing.

Prefer explicit local-file contracts rather than relying only on ambient environment variables.

### Lane G — developer-local media boundary

Design the first allowed pilot input contract.

Do NOT inspect/run user archive media.

Define:
- what qualifies as an explicitly authorized developer-local media input;
- source immutability checks;
- inventory binding;
- allowed CLI/API surface;
- what requires a future explicit real-media authorization.

### Lane H — semantic usefulness measurement

Using the historical spike only as evidence, design a compact pilot-quality evaluation that does NOT become a Gate-1 winner benchmark.

Define:
- small fixed query set;
- human-observed rough anchors or relevance labels;
- candidate usefulness categories;
- no exact edit-boundary claims;
- transparent metadata/fake baseline if useful;
- what evidence would justify proceeding.

Do not rank/select competing models.

### Lane I — performance/resource surface

Design measurements for:
- cold model load;
- decode/sample extraction;
- image embedding;
- query embedding;
- search latency;
- total RTF;
- CPU/MPS memory if cheaply observable.

This is diagnostic only; do not introduce Gate-2 infrastructure mechanisms.

### Lane J — persistent-index completeness

Determine the minimum missing historical modules/tests that should be restored so the integrated persistent-index package has a coherent real-model CLI/path.

Explicitly address the deferred `cli` / `embedding` collection issue.

Do not wholesale transplant obsolete experiments.

### Lane K — end-to-end pilot acceptance

Design the exact developer-facing milestone scenario from media file through receipt.

Separate:
1. **synthetic verification path** — always executable without authorization;
2. **real developer-local pilot path** — executable only after explicit current authorization if real media is used.

### Lane L — alternatives / architecture critique

Compare at least three approaches:

A. Restore the proven historical SigLIP local path into the current FVS/persistent-index integration.

B. Build a new generic embedding-provider abstraction first.

C. Keep the real embedding CLI separate and bridge only its persisted index into FVS.

Evaluate:
- code reuse;
- risk;
- provenance;
- offline enforceability;
- implementation size;
- future Gate-1 flexibility.

Prefer YAGNI and minimal integration unless evidence favors otherwise.

---

## 8. Required design decisions

The design must answer concretely:

1. Is the historically recorded SigLIP model still present locally?
2. Are its weights digest-identical to the recorded asset?
3. Is a compatible runtime currently usable without installation?
4. What exact code lineage supplies the real embedding implementation?
5. Should real embedding live:
   - inside `vip_fvs`,
   - in `persistent_local_index`,
   - or behind a narrow adapter between them?
6. What becomes the developer-facing CLI?
7. What is the exact model identity / revision / digest contract?
8. How is network/download prohibition enforced?
9. How are index generations kept incompatible across model/preprocessing changes?
10. What evidence differentiates “retrieval works” from “retrieval is useful”?
11. What remains fake/synthetic in the first implementation milestone?
12. What future action specifically requires fresh owner authorization?

---

## 9. Preferred architecture hypothesis

Unless repository/runtime evidence shows a better seam, prefer:

```
local model asset contract
        |
        v
persistent_local_index real embedding seam
        |
        +--> image embeddings during index build
        |
        +--> text embeddings during query
        |
        v
existing deterministic persistent index/search
        |
        v
existing vip_fvs retrieval adapter
        |
        v
existing Gate-3 measured refinement / editorial / plan / render-QC / receipt
```

Avoid putting model loading directly into the FVS coordinator if the persistent-index package already owns the correct semantic-space boundary.

Avoid creating a generic provider abstraction before more than one real local representation is needed.

---

## 10. Design output

Write exactly one durable spec:

`docs/superpowers/specs/2026-09-21-local-semantic-pilot-design.md`

Target roughly 2,000–3,500 words.

Required sections:

1. `Purpose and Success Criterion`
2. `Current Verified Runtime / Model Inventory`
3. `Selected Architecture`
4. `Alternatives Considered`
5. `Immutable Source Lineage and Reuse Map`
6. `Model / Runtime / Offline Contract`
7. `Data Flow and Provenance`
8. `Developer-Facing CLI/API`
9. `Pilot Quality / Performance Evidence`
10. `Synthetic Acceptance Path`
11. `Real Developer-Local Pilot Boundary`
12. `Implementation Units`
13. `Explicitly Deferred / Out of Scope`
14. `Risks and Reconsideration Triggers`
15. `Owner Review Gate`

---

## 11. Implementation-unit shape

The design should identify roughly 5–8 future implementation units, but do NOT write the implementation plan yet.

Each unit should state only:
- purpose;
- primary source lineage;
- expected owned paths;
- dependency relation;
- behavioral acceptance condition.

Possible units may include:
- restore/extract real embedding module;
- restore minimal CLI/runtime contract;
- FVS real-retrieval adapter mode;
- offline/local-model guard;
- synthetic real-embedder seam tests using stubs;
- authorized real-media pilot harness;
- quality/performance report.

Do not inflate to dozens of planning tasks.

---

## 12. Hard invariants

Preserve:

- source media immutable;
- semantic timestamps are candidate evidence only;
- exact refinement uses measured source-native PTS/timebase;
- no VFR seconds × nominal FPS;
- explicit editorial decision before edit-plan authority;
- model-space identity binds model revision + weights digest + processor/preprocessing contract;
- local/offline by default;
- absent model = fail closed;
- no hidden download;
- no provider fallback;
- no Gate promotion;
- no production export.

---

## 13. Self-review

Before committing the design:

- verify every referenced path/ref;
- verify local model/runtime state from fresh read-only observations;
- verify no network access was used;
- ensure the architecture does not require a model download to be considered complete;
- ensure missing local model assets produce a clear authorization boundary rather than a workaround;
- ensure the historical spike is used as prior evidence, not current real-media execution;
- ensure Gate 1/2 remain deferred;
- ensure the first implementation milestone can make substantial progress even if real-media execution remains unauthorized;
- remove placeholders/TODOs;
- keep the spec implementation-focused.

No certification wave.

---

## 14. Branch / remote durability

Work from the primary root:

`/Users/yusuf/Repos/video-intelligence-pipeline`

Use an isolated planning worktree from:

`origin/planning/local-semantic-pilot-v1`

Write only the design spec plus minimal task-local scratch outside tracked repo paths.

Commit and normally push:

`origin/planning/local-semantic-pilot-v1`

Before final response:
- fetch again;
- require local planning HEAD == remote planning HEAD;
- verify canonical main remains unchanged by this Goal.

---

## 15. Terminal envelope

Return only:

```
LOCAL_SEMANTIC_DESIGN_DISPOSITION=<READY_FOR_OWNER_REVIEW|BLOCKED>
DESIGN_BRANCH=planning/local-semantic-pilot-v1
DESIGN_COMMIT=<sha or NONE>
DESIGN_PATH=docs/superpowers/specs/2026-09-21-local-semantic-pilot-design.md
LOCAL_MODEL_STATE=<VERIFIED_PRESENT_MATCHING|PRESENT_DIGEST_MISMATCH|PARTIAL_ASSETS|MODEL_ASSETS_NOT_OBSERVED|UNRESOLVED>
LOCAL_RUNTIME_STATE=<READY|PARTIAL|NOT_READY|UNRESOLVED>
SELECTED_ARCHITECTURE=<compact phrase>
IMPLEMENTATION_UNIT_COUNT=<n or unknown>
MODEL_DOWNLOAD_REQUIRED_FOR_IMPLEMENTATION=<YES|NO|UNRESOLVED>
REAL_MEDIA_AUTH_REQUIRED_FOR_SYNTHETIC_IMPLEMENTATION=<YES|NO>
REAL_MEDIA_AUTH_REQUIRED_FOR_PILOT_EXECUTION=<YES|NO>
GATE1_REQUIRED=NO
GATE2_REQUIRED=NO
TOP_BLOCKERS=<none or concise list>
NEXT_STEP=Owner reviews the pushed design before implementation planning.
```

Do not paste the full design into chat.
