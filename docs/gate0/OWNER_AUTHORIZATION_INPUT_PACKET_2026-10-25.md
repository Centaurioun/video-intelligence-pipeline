# Gate-0 Owner Authorization / Input Packet (2026-10-25)

**Packet ID:** `VIP-G0-REAL-EXPERIMENT-ENTRY-20261025`
**Base commit:** `cb5468b320f554aa08cc767c5cfe45e63126416a`
**Branch:** `g0-readiness-packet-20261025`
**Status:** `DECISION_READY` — documentation and inspection only.
**This document grants no authorization.** It is the *minimum input list* the Owner must act on to move
Gate 0 from `generated-fixture NOT_RUN` to a legitimate bounded real experiment.

Governing frozen documents (unchanged by this packet):
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, `docs/implementation-spec-v1.1.md`,
`docs/implementation-spec-v1.1.1-erratum.md`, `config/gate0/default.json`,
`schemas/gate0/*`, `src/gate0/**`, all tests, and all frozen thresholds.

---

## 1. Where Gate 0 actually stands

The ten-stage path (`prepare → inventory → split → label → preflight → extract → embed → rank → evaluate →
report`, plus `repeat`) is implemented and verified **only against generated fixtures**.

| Fact | Evidence | Class |
|---|---|---|
| Synthetic end-to-end run reproducible, 13-artifact closure, repeat EQUAL | `docs/agent-runs/2026-10-25-four-gate-first-wave/gate0-diagnostic-execution.md` (509 tests, verify exit 0) | MEASURED (synthetic) |
| Exit is `20` with `benchmark_status=NOT_RUN`, `gate_decision=NOT_RUN`, `stop_reason_detail=SYNTHETIC_FIXTURE_NOT_AUTHORIZED_CORPUS` | same report | MEASURED (synthetic) |
| Real decoder/PTS path works on generated MP4 (CFR/VFR/B-frame), off-grid PTS proven | `docs/agent-runs/2026-10-25-four-gate-wave2/gate0-measured-media-execution.md` | MEASURED (generated media) |
| Sandbox preflight on this dev host exits `20 BLOCKED_PREREQUISITE / SANDBOX_ATTESTATION` | `bash scripts/gate0-run.sh preflight`, `scripts/gate0-run.sh:11-17`, `src/gate0/stages/preflight.py:71-76` | MEASURED (host) |
| Authorized corpus, editor queries, human labels, real weights, host attestation | all four lanes | `NOT_OBSERVED` |

**The gap is not analytical. It is four missing real-world inputs plus one missing code path.**

---

## 2. What is blocking, in one sentence each

1. **No real-corpus input mode exists.** The only executable experiment entries are
   `<input-root>/synthetic-corpus.json` (`execution.py:153-154`) and `<input-root>/media-corpus.json`
   (`:157-159`), and the latter is hard-typed `generated_synthetic_media_not_experiment_evidence`
   (`media_experiment.py:66`) and refuses at measurement unless a generated-fixture manifest is present
   (`media_experiment.py:420-424`, `526-531`). A real 60–120 min corpus is rejected by design, not by luck.
2. **No offline model is reachable from the Gate-0 run.** Embedding is `FakeEmbeddingAdapter`
   (`execution.py:373`, `MODEL_IDENTITY = "SYNTHETIC_FAKE_EMBEDDER_V1"` `:74`). `LocalSiglipEmbeddingAdapter`
   has zero call sites inside Gate 0 (`src/gate0/adapters/siglip_local.py:29,41`); its only real call site is
   outside Gate 0 (`experiments/persistent_local_index/embedding.py:75-77`). `torch`/`transformers` are not
   declared or locked (`requirements/gate0.lock:2` = `pytest==8.3.3` only).
3. **No editor queries or human gold can be loaded.** The label stage always reads
   `synthetic-labels.json` + `synthetic-query-vectors.json` (`execution.py:70-71,182-183`) and enforces exactly
   40 queries (`labels.py:36`), 32/8/24 cardinality (`:45`) and exactly two reviewers (`:95`).
4. **The only implemented real launcher is Linux `bwrap`.** `scripts/gate0-run.sh:11-17` and
   `launcher_attestation.py:12-25` bind a literal `/usr/bin/bwrap … /usr/bin/python3.11` argv. This host has
   neither (`/usr/bin/bwrap` absent; `/usr/bin/python3.11` absent; only `/usr/bin/python3` 3.9.6).
   `GATE_0_EXPERIMENT_CONTRACT.md` never mentions a sandbox — the sandbox is a host-attestation prerequisite,
   not a retrieval-design prerequisite.

---

## 3. Prerequisite ledger

Status vocabulary: `IMPLEMENTED` (code exists, verified on synthetic scope) · `PARTIAL` · `MISSING` ·
`NOT_OBSERVED` (no evidence exists). Class: **PREP** = executable without any real media/model/provider
exposure · **EXEC** = requires fresh Owner operational authorization.

### P-01 — Authorized 60–120 min corpus (G0.1.5)
- Frozen requirement: already-local media, **≥3 recording sessions**, **≥6 source revisions**, 60–120 minutes,
  coverage of available fast action / static / interaction / group-scene content; immutable source bytes;
  manifest records occurrence/revision/content identity, selected stream, locator, byte hash, probe evidence,
  inclusion/exclusion reason, local-only policy reference (`GATE_0_EXPERIMENT_CONTRACT.md:21-23,28-30`).
- Implemented: `inventory(...)` + probe binding (`src/gate0/stages/inventory.py`); relation policy
  `component_frozen` (`config/gate0/default.json` `corpus.relation_policy`); split stage exists.
- **Status:** `NOT_OBSERVED`. The only authorization artifact in the repository is
  `docs/authorizations/2026-09-21-kolaj-1-uzun-local-semantic-pilot.json` — **one file = one revision**, free-text
  purpose, `vip_fvs` stages, none of the Gate-0 policy fields. It cannot serve as the Gate-0 corpus.
- Who: **Owner** (ownership + rights + local-only approval). Editor confirms content coverage.
- Earliest safe action: Owner writes a corpus *declaration* (paths, session/revision inventory, rights basis,
  retention class, local-only assertion) **without** the agent opening any media. Agent then implements the
  real-corpus manifest assembly from that declaration (P-08) and the owner-approved listing.
- Structural constraints already fixed in code: locators must be **relative and inside a single input root**
  (`media_experiment.py:268-274`); there is exactly **one** `development_revision` slot
  (`media_experiment.py:129-130,324-329`) matching the contract's single 10–15 min source-disjoint dev subset.

### P-02 — Source rights + local-only policy / egress manifest
- Frozen requirement: `policy` block carries `egress_manifest_digest`, `provider_model_boundary: local_only`,
  `permitted_artifact_types`, `gate_owner_id`, `reviewer_ids`, `review_input.authorized_root`, `local_only: true`;
  `PolicyDecision` requires 12 fields (`src/gate0/policy.py:18-31`).
- Implemented: PolicyDecision contract + enforcement (`policy.py:78-92`), schema
  (`schemas/gate0/policy_decisions.json`), atomic publisher (`stages/inventory.py:24-42`), pre-publication FK
  (`inventory.py:81,83,86`; `contracts/validator.py:198-231`).
- **Status:** `MISSING` inputs — `policy.egress_manifest_digest` is 64 zeros; `review_input.authorized_root` is
  `tests/gate0/fixtures/review-input`, a repository test path.
- Who: **Owner** supplies the egress/local-only statement (digest of an egress manifest) and the real
  `authorized_root`; approves the config policy block.
- Note: the discovery PDP is **code-emitted** from config (`execution.py:679-694`) — the Owner approves inputs,
  and does not hand-write the decision row.

### P-03 — Non-leaking development/evaluation partition
- Frozen requirement: group exact-byte / transformed / partial-copy / same-session relations first; no group may
  cross dev/eval; dev subset 10–15 min, never in the evaluation denominator (contract `:25-27`).
- Implemented: relation edges + split consistency enforced (`media_experiment.py:324-356`); `split_manifest`
  artifact; partition rule in config.
- **Status:** `PARTIAL` — mechanics exist, real grouping facts `NOT_OBSERVED`.
- Who: **Owner/editor** declares grouping facts; pipeline computes and records them.
- Earliest safe action: include a relation table in the P-01 declaration (e.g. "revision R4 is a transcode of R1").

### P-04 — Editor-frozen 32 evaluation + 8 development queries (G0.2.2)
- Frozen requirement (`contract:38-41`): 24 positive (six per family — appearance, visible action, interaction,
  scene/composition/camera movement) + 8 plausible absent, frozen **before** either arm ranks held-out media;
  8 separate development queries; editor's actual language, no translation/rewrite/model-derived text.
- Implemented: family/presence/split enums and 40-query, 32/8/24 cardinality enforcement
  (`labels.py:9-10,36,45`); per-query digest `query_version_digest` (`:41`); evaluation-time check of exactly
  24 positive and 6 per family (`evaluation.py:231-233`).
- **Status:** `NOT_OBSERVED` — no editor query file exists. Code cannot invent it (WBS G0.2.2: "No AI-invented
  query becomes an evaluation label").
- Who: **Owner + editor**. Editor authors text and family assignment; Owner freezes and versions it.
- Earliest safe action: editor writes the 40 texts; the freeze is a pure text artifact, no media needed.
  This is the cheapest unblock in the whole packet.

### P-05 — Two independent blinded human reviewers + adjudication (G0.2.3)
- Frozen requirement: two humans inspect the **full evaluation corpus**, build an event catalog keyed to source
  revision and semantic candidate intervals, grade 0/1/2, record interval uncertainty, adjudicate disagreements;
  labels are not ranker input; after ranking, audit the blinded union of both arms' top ten; one-person run is
  exploratory only (`contract:44-55`).
- Implemented: exactly-two-reviewer enforcement (`labels.py:95`), two-distinct-records per assertion
  (`:105-106`), disagreement requires `adjudication_ref` + `adjudicated_grade` (`:107-112`), **`uncertainty` is
  required** (`labels.py:74-75` `GOLD_UNCERTAINTY_NOT_DECLARED`), envelope validation
  (`evaluation.py:108-151`), blinding map (`default.json:18`).
- **Status:** `MISSING` — no named humans, no catalog, no gold events.
- Who: **Owner** appoints two reviewers and an adjudicator, and declares their independence from the
  semantic-arm operator. (Whether the query editor may also review is not specified by the contract;
  recommendation: keep editor, reviewers and arm operator distinct.)
- **Workload arithmetic (important, and it is not the full cross-product):** the fixture generator emits
  queries × windows × 2 tokens × 2 reviewers = 115,200–230,400 rows, which is not human-viable. The
  contract-required judgment artifact is the two reviewers' full-corpus event catalog plus the post-ranking
  audit of the blinded top-ten union: **≤1,280 rows (≤640 judgments per reviewer)** for a 60–120 min corpus,
  ≈ **6–12 person-hours** each including viewing, cataloguing and adjudication. A mechanically passing but
  metric-useless envelope is 4 rows; the metric-valid minimum is 32 queries × 2 tokens × 2 reviewers = 128 rows.
- **Gap:** the reviewer-envelope assembly tool does not exist in the repo (only a test fixture generator,
  `tests/gate0/fixtures/synthetic-input/generate.py:297-320`). This is small, media-free PREP work.

### P-06 — Offline model weights + runtime provenance
- Frozen requirement: one offline text-to-image embedding model, selected on the dev subset for declared
  capability/licence/local smoke feasibility; weights, processor, runtime precision, preprocessing, space ID,
  tie rule and config digest frozen before test labels are accessed
  (`contract:72-87`; `config/gate0/default.json` `model` block).
- Implemented: `siglip_local.py` guarded loader with offline flags, absolute-root + `model.safetensors`
  requirement, `MODEL_WEIGHTS_DIGEST_MISMATCH`, `CPU_ONLY`, `SiglipAssetIdentity(..., 768)`
  (`src/gate0/adapters/siglip_local.py:29-73`); config model block frozen and validated
  (`config.py:126-131`).
- **Status:** `NOT_OBSERVED` in config: `model_identity: "NOT_OBSERVED"`, `weights_digest: null`,
  `space_id: "NOT_OBSERVED"`, `dimension: 0`, `processor_digest` zeros. `transformers`/`torch` are not locked.
  Known candidate from the pilot authorization (repo evidence only, on-disk presence **NOT_OBSERVED**):
  `google/siglip-base-patch16-224`, revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`,
  `weights_sha256 2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`,
  dimension 768.
- Who: **Owner** confirms the weights licence and designates the local model root + runtime; approves the
  frozen model/config values. Model download/load requires separate authorization (this packet does neither).
- Constraint found: the `bwrap` read-only mounts are `REPO_ROOT, INPUT_ROOT, /usr, /lib, /lib64`, so the model
  root must live **inside `INPUT_ROOT` or `REPO_ROOT`** (or the mount policy must be Owner-revised).
  A model root under `~/.cache` would be invisible to the sandboxed child.

### P-07 — Host + Stage-B sandbox prerequisite
- Frozen requirement: none in the retrieval contract; the executable preflight requires a sandbox attestation
  or it blocks (`stages/preflight.py:71-76`; `cli.py:52-91`).
- Implemented: full Linux `bwrap` launcher path with digest-bound argv and mount policy
  (`launcher_attestation.py:12-25,102-110`); separate macOS App Sandbox evidence workstream
  (N4a/N5/S8/S9) in `src/gate0/feasibility/macos_stage_b_evidence_*.py`, currently
  `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`
  (`docs/audits/2026-09-13-post-stage-b-evidence-closure-needs-work-reconciliation.md:5`).
- **Status:** `NOT_OBSERVED` — verified failing on this host with exit `20`; Stage-B build inputs
  (`macos/stage_b` Swift package, `scripts/stage-b-discover-host.py`, `scripts/stage-b-render-entitlements.py`,
  `Info.plist`) do not exist in the tree.
- Who: **Owner** picks one:
  - **(a) Linux host** (recommended for the first run): needs `/usr/bin/bwrap`, `/usr/bin/python3.11` (3.11.9),
    `ffmpeg`/`ffprobe` reachable at `/usr/bin` or `/bin` (Homebrew paths are *not* mounted into the child),
    and the model assets inside `INPUT_ROOT`/`REPO_ROOT`. No code change.
  - **(b) macOS App Sandbox launcher**: requires closing Stage-B feasibility first and a code/contract revision —
    a materially longer path and a separate authorization.
- Note: the dev macOS host **does** have `ffprobe`/`ffmpeg` 9.0.2 at `/opt/homebrew/bin`
  (`gate0-measured-media-execution.md`), which is sufficient for non-sandboxed generated-media evidence and
  insufficient for a real Gate-0 run.

### P-08 — Real-corpus execution mode (code) — **the long pole**
- Frozen requirement: a real run must produce the same 13 artifacts with real provenance, without weakening the
  generated-fixture refusal for fixtures.
- What is missing (each a bounded change, all media-free testable):
  1. an `authorized_local` corpus entry point distinct from `synthetic-corpus.json` / `media-corpus.json`, with a
     provenance class and fail-closed default (`cli.py:257`, `execution.py:153-159`);
  2. real-media manifest path (no generated-fixture manifest requirement) with measured `window_count` from
     probe instead of declaration (`media_experiment.py:66,420-424,520-531`);
  3. editor-query loader + human-gold loader replacing `synthetic-labels.json`/`synthetic-query-vectors.json`
     (`execution.py:70-71,182-183`), keeping the 40-query/32-8-24/two-reviewer invariants;
  4. reviewer-envelope assembly tool (see P-05 gap);
  5. `LocalSiglipEmbeddingAdapter` wiring in `_stage_embed`/`_representations` with config model identity,
     model root, weight-digest binding, processor digest, and `BLOCKED_PREREQUISITE` when assets are absent;
  6. `decode_pixels=True` plumbing into `measure_corpus` (`media_experiment.py:592`,
     `media/decode.py:144`; real rgb24 decode already implemented/tested: `media/decode.py:338-345,666-729`,
     `tests/gate0/media/test_real_decode.py:273,308-311`);
  7. `torch`/`transformers` declared and locked, plus CI-safe skip when absent.
- **Status:** `MISSING`. Who: **implementation lane** under an explicit Owner implementation authorization
  (does not authorize real media access or model execution on its own).
- Why this is the long pole: none of the four real-world inputs can be *scored* until this exists, and it can be
  built and tested entirely on generated media + a fail-closed model precondition.

### P-09 — Configuration freeze
- Implemented: strict config validator (frozen 24/8 counts, 4 s windows, 8 ticks, 2 FPS, 2 reviewers/2 tokens;
  `config.py:126-131`), config digest bound into manifests.
- **Status:** `PARTIAL` — placeholders remain: `corpus.source_manifest_digest`, `model.processor_digest`,
  `policy.egress_manifest_digest`, `sandbox.bwrap_digest`, `sandbox.interpreter_digest` (all 64 zeros;
  only the last two are length-checked, `config.py:131`); `blinding.blind_mapping_digest` is derived at runtime
  (`execution.py:616`, `evaluation.py:111-112`).
- Who: **Owner** approves the frozen values; implementation lane computes the digests **before** any scored run.
- Ordering constraint: `corpus.source_manifest_digest` can only be filled after the corpus inventory exists and
  before `extract`/`rank` — i.e. config freeze is a post-inventory, pre-measurement step of the run itself.

### P-10 — Frozen acceptance thresholds — **do not renegotiate**
Restated only, unchanged (`GATE_0_EXPERIMENT_CONTRACT.md:119-120`; `config/gate0/default.json` `thresholds`):

| Threshold | Value | Enforced where |
|---|---|---|
| Semantic grade-2 Hit@10 (query-macro, 24 positives) | **≥ 20/24** | `thresholds.semantic_hit_at_10_num/den` |
| Paired lift over metadata floor | **≥ 5/24** | `paired_lift_num/den` |
| Every positive family | **≥ 3/6** | `family_hit_at_10_num/den` |
| Repeatability | identical candidate identities, coverage, hit count, top-10 order under declared tie rule | `contract:129-133` |
| Warm query p95 | **≤ 5 s** | `contract:131-132` |
| Indexing wall-clock | **≤ 4 h** | `contract:131-132` |
| Peak RSS | **≤ 80% installed RAM** | `contract:131-132` |

Budget comment (design plausibility, `EDITORIAL_INFERENCE`, not measured): 60–120 min at 4 s windows is
900–1,800 windows and 7,200–14,400 decoded targets at 2 FPS; CPU SigLIP-base embedding of that count is
minutes, so the ≤4 h indexing budget is not the binding constraint — decode plus human judgement are.

### P-11 — Real ffprobe/decoder pilot on admitted sources
- **Status:** `NOT_OBSERVED` on real sources; measured only on generated MP4 (`gate0-measured-media-execution.md`).
- Who: implementation lane + one authorized corpus sample, **after** P-01/P-07 authorization.

---

## 4. Preparation vs execution — the separation the Owner must sign

| Can happen with **no** real media/model/provider exposure | Needs **fresh explicit** Owner operational authorization |
|---|---|
| P-08 code (7 bounded changes), tested on generated media + fake adapter + fail-closed model check | Opening any real corpus media (ffprobe/probe/decode of real bytes) |
| P-05 envelope assembly tool, P-04/P-05 file *schemas* filled with the frozen cardinality | Loading licensed model weights / running inference |
| Config-freeze tooling + digest computation (dry-run on fixtures) | Mounting/reading the real `INPUT_ROOT` under `bwrap` |
| Host selection paperwork, Linux `bwrap` host verification with dummy roots | Creating `policy_decisions.jsonl` for real revisions |
| This packet, PR review, WBS updates | Any scored run, any Gate-0 decision, any Gate promotion |

---

## 5. Decision request (minimum; three separate answers)

**D-1 — PREPARATION AUTHORIZATION (recommended first, no real data touched).**
Authorize a bounded implementation lane to close P-08 items 1–7, the P-05 envelope tool, and P-09 digest tooling,
under the existing frozen contract, with acceptance = generated-media + synthetic tests still green (509
baseline) and a documented fail-closed `BLOCKED_PREREQUISITE` when model/corpus/host inputs are absent.
Explicitly **not** authorized by D-1: real media reads, model downloads/loads, provider calls, scored runs.

**D-2 — INPUT SUPPLY (parallel; paperwork and human time only).**
Owner supplies: P-01 corpus declaration + rights/retention basis; P-02 egress/local-only digest and real
`review_input.authorized_root`; P-03 relation/grouping table; P-04 editor's 40 query texts + family/split;
P-05 two named reviewers + adjudicator; P-06 weights licence confirmation + model root + runtime choice;
P-07 host choice (Linux `bwrap` **or** explicit Stage-B-first decision).

**D-3 — EXECUTION AUTHORIZATION (only after D-1/D-2 land).**
One bounded real run on the chosen host, one frozen config, no arm/query/window/threshold changes inside the run,
with `INVALID_PROTOCOL` on identity/provenance/leakage/coverage failure and no promotion without a separate
Gate-0 acceptance decision.

---

## 6. Shortest actual path to the first authorized real Gate-0 run

Critical chain (each step names its real blocker, not optimism):

1. **Owner issues D-1 + D-2** (same day, one written answer). Nothing in the chain can start earlier.
2. **Implementation lane closes P-08 + P-05 tool + P-09 tooling** (parallel with step 3). This is the only
   engineering work on the chain and it is media-free; it ends with generated-media tests green and a
   fail-closed model precondition.
3. **Editor freezes the 40 queries; two reviewers start the event catalog** on the Owner-authorized corpus.
   Human time dominates: ≈6–12 person-hours each. The catalog does not need the semantic arm to exist.
4. **Linux `bwrap` host prepared**: `/usr/bin/bwrap`, `/usr/bin/python3.11` 3.11.9, ffmpeg/ffprobe under
   `/usr/bin` or `/bin`, model + corpus inside `INPUT_ROOT`, and the run verified with dummy roots until the
   sandbox attestation validates.
5. **Owner issues D-3.** One run: `prepare → inventory → split → label → preflight → extract → embed → rank` →
   `evaluate` (envelope under `authorized_root`) → `report` → `repeat` → `verify-gate0.py --artifact-count 13`.
   The metadata floor and the semantic arm are scored in the same frozen run; absent queries reported separately.
6. **Post-run top-ten-union audit** by the two reviewers (≤1,280 rows), then the separate Gate-0 validity/
   quality/operations/safety acceptance and promotion decision.

Fastest honest total: **one Owner decision round, one bounded code lane, human review time, one host, one run.**
The single largest shortening available is starting D-1 and D-2 simultaneously, because they share no files
and no inputs.

---

## 7. What would not count as a real Gate-0 result

- A run from `synthetic-corpus.json`, `media-corpus.json`, or any generated fixture (provenance gate refuses it;
  the synthetic run already demonstrates `18/24` and is explicitly `NOT_RUN`).
- `FakeEmbeddingAdapter` output, or `LocalSiglipEmbeddingAdapter` without a licensed, digest-bound weight set.
- AI-authored query text, translated/rewritten query text, or query text derived from model output.
- One reviewer, or reviewers who saw arm identity or arm output before judging.
- Any window/interstitial timestamp promoted to an exact edit point, or any seconds→frame conversion by FPS.
- Any run with placeholder (all-zero) digests in `corpus`, `model`, `policy`, or `sandbox`.
- Any threshold change inside a frozen run.

---

## 8. NOT_OBSERVED register (this packet)

Authorized corpus existence and content; on-disk presence of the pilot source/model/runtime paths (never
`stat`-ed); any Gate-0 `policy_decision` record; selected embedding weights and runtime; live Stage-B host
attestation; real ffprobe/decode on admitted sources; real embedding inference; any human judgment; any Gate-0
metric on real media; installed RAM on the future Linux host (RSS budget denominator); availability of a Linux
host at all; editor and reviewer identity/availability; the legal rights basis for any candidate corpus.

## 9. Open contract-owner issues (deliberately not amended here)

`DR-F2-c` revision↔window identity affordance; `DR-F2-d` FINITE vs successful-decoded-sample rule;
`DR-F3-judgments` whether judgments require each arm; orphan unranked representation-window FK; declared digest
reference closure vs actual artifact-byte rehash; `D2` typed-interval producer and `D3` gold-event schema
materialization; envelope `assertion.digest` is shape-checked only (`evaluation.py:129`); no query/window
coverage cardinality in the envelope. Each requires contract-owner authority; none blocks D-1/D-2.
