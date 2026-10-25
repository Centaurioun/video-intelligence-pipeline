# Lane D — Tokenizer evidence forensics: `0..31999` vs `256000`

**Lane:** `lane-d-tokenizer-forensics`
**Shared task:** task-4 ("Lane D: 0-31999 vs 256000 tokenizer evidence provenance chain")
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline/.agents/worktrees/docs/siglip2-provisional-tokenizer-contract-20261025`
**Base commit (immutable):** `7b72e2b35716d4877d937c1eaff57cc160bc9c15` (== `origin/main`)
**Date:** 2026-10-25
**Write scope:** this file only. No code, no model asset, no network, no commit.

## Scope, method and authority boundaries

This lane analyses **repository records only**, read at the base commit. It does not treat any
public URL as verification of a local asset, and it does not read, hash, load or inspect model
weights/tokenizer/config files (that prohibition is explicit in this lane's packet; it is also
reflected in repository records, e.g. `docs/migrations/siglip2-post-completion/03_V1_BASELINE_SNAPSHOT.md:158`).
No execution was performed. Method: line-targeted reads, repository-wide `grep`, and `git log -S`
/`git show` over the base commit's own history.

Evidence labels used below:

- **RECORDED** — present verbatim in a repository record at the cited `file:line`.
- **OFFICIAL_EXTERNAL** — the repository's own class for a claim that a public source says something
  (`docs/migrations/siglip2-post-completion/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202`);
  it is *not* a local measurement.
- **NOT_OBSERVED / BLOCKED** — the repository's own status terms for absent evidence.
- **HYPOTHESIS** — my candidate explanation, never promoted to a finding.

---

## 1. Provenance chain for the `0..31999` warning

### 1.1 The one primary in-repository record

`docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md:112` (section
"3.4 Tokenizer/pooling validity is a separate acceptance gate", heading at `:110`):

> The V1 one-video trial initially returned 7/7 MISS while embedding numerical checks still
> succeeded. The actual error was missing max_length text padding; a controlled fix restored
> expected correspondence. SO400M's current diagnostic uses padding=max_length, max_length=64,
> truncation=True, right padding, explicit attention_mask, but reported BOS/EOS IDs **49406/49407**
> exceed tokenizer vocabulary range **0..31999**. Model embedding vocabulary may differ; mere
> non-crash is insufficient.

This is the **only** place in the tree where the literal range `0..31999` originates. Every other
occurrence in `docs/` is downstream of this line (full inventory in §1.5 and Appendix A). The same
section immediately requires independent inspection of the exact checkpoint tokenizer/config/IDs and
**fail closed** on semantic mismatch, and forbids arbitrarily rewriting IDs or pooling
(`...design.md:114`).

The two facts the warning records are therefore:

1. a diagnostic **reported** `BOS/EOS IDs 49406/49407`;
2. that diagnostic's check stated a tokenizer **vocabulary range 0..31999**.

Note what the record does *not* contain: the warning string itself, the name/version of the
validator, the tokenizer class, the vocabulary size the tokenizer object reported, the embedding
table shape, or any session log. It is a prose summary of a diagnostic, not a transcript.

### 1.2 Which session/context produced it, and which profile it was about

- Profile attribution in the primary record: **SO400M** — "SO400M's current diagnostic"
  (`...design.md:112`). SO400M is the V2 1152-D arm `google/siglip2-so400m-patch14-384`, pinned for
  planning at source revision `c65677ac77ca25276518923f7c58cbf5d81ea602`
  (`docs/migrations/siglip2-post-completion/12_V2_BASE_TO_SO400M_RUNBOOK.md:15`).
- Session attribution: the diagnostic belongs to the **external spike repository**, not a VIP local
  session. The plan pins the reference-only code as
  `.../vip-siglip2-so400m-browser-spike/blob/32722b227e81a5595239d46d65b7a52a4504ae94/native/diagnostic.py`
  and `native/tokenization.py`
  (`docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md:120`), and the
  design spec's handoff section names the companion note
  `docs/native/VIP_V2_INTEGRATION_EVIDENCE_HANDOFF_2026-10-09.md` in that same spike repository
  (`...design.md:184`).
- **No copy of that handoff, and no copy of any diagnostic log, exists in this repository.** A
  repository file-name search for `VIP_V2_INTEGRATION_EVIDENCE_HANDOFF` returns nothing outside the
  citation above; the only local carrier of the warning is the sentence at `...design.md:112`.

Consequence: the repository's "primary" provenance for the `0..31999` claim is itself a *secondary
summary of an external diagnostic*. The direct evidence (raw warning, tokenizer object, session
environment) is outside the repository record set and was not available to this lane.

### 1.3 When it entered the repository (no earlier in-repo record)

`git log --reverse -S "49406" -- docs/` at the base commit returns, oldest first:

1. `e67a6ede9` (2026-10-09) — "docs: record eight-round VIP V2 SigLIP2 architecture spec for owner
   review";
2. `6e43d3436` (2026-10-09) — "docs: write gated test-first V1-to-SigLIP2 migration implementation
   plan";
3. the 2026-10-25 Gate-1 documents (`777798ae6`, `3b62824d7`, `b3ca71681`).

`git show e67a6ede9:<design spec>` contains the identical warning sentence at the same position,
i.e. the warning was introduced with the design spec and was not added by a later edit. No earlier
commit in this repository's history mentions `49406`. (The literal substring `31999` also occurs in
one unrelated 64-hex digest in `docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md:152`
— `...edab6473...19319 99...` — which is not a tokenizer record; see Appendix A.)

### 1.4 Downstream restatements (every one traced to `:112`)

| # | Location | What it restates | Profile attribution as written | Class / drift |
|---|---|---|---|---|
| 1 | `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md:131` | Task 4 Step 4: "Explicitly record tokenizer BOS/EOS 49406/49407 warning discrepancy as unresolved until reference evidence proves behavior" | none (Task 4 is V2 native session) | Recorded as unresolved; no drift |
| 2 | `...migration-implementation-plan.md:188` | Task 8 Step 2: "independently explain BOS/EOS 49406/49407 vs tokenizer 0..31999, pad/mask and final-sequence-position pooling behavior" | none (SO400M Task 8) | Restates "0..31999" as the comparator range |
| 3 | `docs/migrations/siglip2-post-completion/12_V2_BASE_TO_SO400M_RUNBOOK.md:17` | "The shared BOS/EOS warning does not establish a shared cause: current public SO400M config reports vocabulary size 256000, while the historical warning reported 0..31999." | profile-neutral ("historical warning") | Explicitly declines to attach a cause/profile |
| 4 | `docs/migrations/siglip2-post-completion/11_V1_TO_V2_BASE_RUNBOOK.md:17` | "The Transformers warning's configuration-level explanation is recorded, but emitted IDs, embedding-table bounds, and text semantic correctness remain `NOT_OBSERVED`." | none | Adds an "explanation is recorded" claim (see tension T1) |
| 5 | `docs/agent-runs/run-20261011-vip-v2-task0-plan-owner-review/step10-step12-assessment.md:18` | "The Transformers token-ID warning is explained as a configuration-field mismatch warning from the recorded loading session; the exact validator, emitted token IDs, embedding-table size, and semantic effect remain `NOT_OBSERVED`." | "the recorded loading session" (unidentified) | Strongest causal phrasing in the record set; no primary log |
| 6 | `docs/migrations/siglip2-post-completion/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202` | "Neither source establishes V1 tokenizer behavior or explains the recorded **V1** warning." | **V1** | **Attribution drift:** primary record says SO400M (see C1) |
| 7 | `experiments/persistent_local_index/siglip2_native.py:41` | Inert checklist item `"text_special_token_ids_resolved_49406_49407_discrepancy"` inside `AUTHENTIC_SESSION_REQUIREMENTS` (`:39-48`) | none | Carries the unresolved state into code as data; no loader exists |
| 8 | `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/README.md:226-232` | Historical design warning records a `0..31999` token range against recorded `vocab_size=256000` | none | Correctly retains "historical warning" |
| 9 | `...reconciliation/README.md:447` (row S-6) | Replaces "fixture vocabulary range" with the precise unresolved-contract statement | none | Corrects PR #193 wording; no new evidence |
| 10 | `...reconciliation/WBS_DELTA.md:142-146` | Tokenizer contract unresolved: recorded special IDs sit against a historical `0..31999` warning | none | No new evidence |
| 11 | `docs/agent-runs/2026-10-25-g1-1-4-draft-193-independent-disposition/DECISION_MATRIX.md:26`, `:28`, `:29`, `:31` | "Recorded evidence is contradictory: design spec `:112` records a historical tokenizer warning about range `0..31999`; public configs ... report `vocab_size=256000`" | none | Correct framing; rejects pinning the IDs as out-of-range (`:31`) |
| 12 | `...draft-193-independent-disposition/README.md:171`, `:173`, `:175`, `:216` | Checklist item inert (`:171`); "fixture vocabulary range" unsupported (`:173`); genuine question = tokenizer family/vocabulary/IDs/pooling (`:175`); S-6 correction (`:216`) | none | Reinforces unresolved status |
| 13 | `...draft-193-independent-disposition/lanes/lane-d-authority.md:60` | Quotes spec `:112` verbatim; "fixture vocabulary range" is IMPRECISE | none | Confirms no fixture vocabulary exists |
| 14 | `...draft-193-independent-disposition/lanes/lane-b-citations.md:106`, `:313` | Citation audit of the same wording | none | No new evidence |
| 15 | `docs/agent-runs/2026-10-25-gate1-v2-representation-execution/README.md:97`, `:162` | Still-open prerequisites: text special-token 49406/49407 discrepancy must be resolved from an authentic tokenizer | none | Recorded as open work |

Every row above is a restatement or a status record; none contains a new observation of a tokenizer,
a config field, an embedding table, or a session log. The `0..31999` claim is therefore exactly
**one** observation (an unnamed external diagnostic, summarised once) plus N restatements.

### 1.5 Recorded status — the warning is NOT resolved

The latest records are explicit that resolution did not happen:

- `12_V2_BASE_TO_SO400M_RUNBOOK.md:17`: "The shared BOS/EOS warning does not establish a shared
  cause … Exact checkpoint tokenizer output, special-token mapping, attention mask, pooling
  position, and text embedding-table size remain unobserved … do not rewrite token IDs by inference."
- `step10-step12-assessment.md:18`: "…exact validator, emitted token IDs, embedding-table size, and
  semantic effect remain `NOT_OBSERVED`."
- `11_V1_TO_V2_BASE_RUNBOOK.md:17`: "…emitted IDs, embedding-table bounds, and text semantic
  correctness remain `NOT_OBSERVED`."
- `03_V1_BASELINE_SNAPSHOT.md:158`: "Tokenizer-emitted IDs, embedding-table compatibility, and
  semantic correctness remain `NOT_OBSERVED`."

**Tension T1 (unresolved in the record set, flagged, not adjudicated):** `step10-step12-assessment.md:18`
and `11_V1_TO_V2_BASE_RUNBOOK.md:17` say the warning "is explained" / a "configuration-level
explanation is recorded", while the later `12_V2_BASE_TO_SO400M_RUNBOOK.md:17` says it "does not
establish a shared cause". Both are repository records; neither carries the raw warning text that
would settle which is right. This lane does **not** treat the configuration-field-mismatch
explanation as a finding.

---

## 2. Provenance chain for the `256000` claim

### 2.1 Every record

| # | Location | Verbatim claim | Attributed upstream | Declared class |
|---|---|---|---|---|
| 1 | `docs/migrations/siglip2-post-completion/20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:83` | "text vocabulary size is 256000;" (Source E04 — SigLIP2 **Base** Config, heading `:75`; URL `:77`) | `google/siglip2-base-patch16-224` `config.json` | OFFICIAL_EXTERNAL |
| 2 | `...20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:116` | "text vocabulary 256000." (Source E06 — SigLIP2 **So400m** Config, heading `:104`; URL `:106`) | `google/siglip2-so400m-patch14-384` `config.json` | OFFICIAL_EXTERNAL ("These are external checkpoint facts, not local runtime measurements." `:118`) |
| 3 | `docs/migrations/siglip2-post-completion/04_MODEL_CONTRACTS.md:123` | "text vocabulary size: 256000;" (V2 SO400M contract block) | SO400M config, via the evidence pack | Derived from OFFICIAL_EXTERNAL |
| 4 | `docs/migrations/siglip2-post-completion/05_model-contracts.yaml:121` | `text_vocab_size: 256000` | SO400M contract record | Derived from OFFICIAL_EXTERNAL |
| 5 | `docs/migrations/siglip2-post-completion/21_source-receipts.yaml:63` | "text vocab_size=256000." (receipt E04, title "google/siglip2-base-patch16-224 config.json" `:56`, authority `:57`) | Base `config.json` | OFFICIAL_MODEL_CONFIG |
| 6 | `21_source-receipts.yaml:95` | "text vocab_size=256000." (receipt E06, `title` SO400M config.json at `:83`) | SO400M `config.json` | OFFICIAL_MODEL_CONFIG |
| 7 | `21_source-receipts.yaml:175` | amendment note: "text vocab_size 256000 and transformers_version 4.49.0.dev0" | re-fetched E04 | OFFICIAL_EXTERNAL refresh |
| 8 | `20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202` | "The refreshed Base and SO400M config pages report text vocab_size=256000; the documentation describes a 32000 Siglip2TextConfig default. Neither source establishes V1 tokenizer behavior or explains the recorded V1 warning. Public sources remain OFFICIAL_EXTERNAL evidence, not local MEASURED evidence." | both config pages, 2026-10-11 re-fetch | OFFICIAL_EXTERNAL, explicitly **not** MEASURED |
| 9 | `...reconciliation/README.md:231` | "(`vocab_size=256000`). The recorded special IDs `49406`/`49407` are in" | prior records | Derivative |
| 10 | `...draft-193-independent-disposition/DECISION_MATRIX.md:28`, `...README.md:173`, `:175` | 256000 cited as the range under which both IDs are in range | prior records | Derivative |

### 2.2 Attribution detail and the revision gap

- The value is attributed to the **serialized `config.json`** of two V2 checkpoints: Base
  (`google/siglip2-base-patch16-224`; `20:75-83`, `21:56-63`) and SO400M
  (`google/siglip2-so400m-patch14-384`; `20:104-116`, `21:83-95`).
- The retrieved sources are **mutable `main` pages**, which the repository itself refuses to treat
  as runtime authority: "The public `main` branch is not the future VIP frozen revision"
  (`20:73`); "Public main is mutable and is not the future frozen VIP model revision"
  (`21:79`); "The existing design's pinned SO400M revision remains untouched; the retrieved mutable
  main page does not freeze its runtime identity" (`20:200`). The refreshed mutable targets were
  Base `75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2` and SO400M
  `e8e487298228002f3d8a82e0cd5c8ea9c567f57f` (`20:200`), whereas the design pin for SO400M is
  `c65677ac77ca25276518923f7c58cbf5d81ea602` (`12_V2_BASE_TO_SO400M_RUNBOOK.md:15`). **The 256000
  value is bound to a mutable `main` config page, not to the pinned revision that a future authentic
  run would freeze.**
- No record attributes 256000 to V1. A repository-wide grep finds no V1 vocabulary-size record at
  all (see §3.1).
- The value is *not* a local measurement: "Public sources remain OFFICIAL_EXTERNAL evidence, not
  local MEASURED evidence" (`20:202`); receipt-level `authority` fields are
  `OFFICIAL_MODEL_CONFIG` (`21:57`, `:84`); local tokenizer emission/embedding-table compatibility
  are `NOT_OBSERVED` (`03:158`; `...draft-193.../README.md:129`; `step10:18`).

### 2.3 The third number: `32000`

`20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202` also records: "the documentation describes a 32000
Siglip2TextConfig default". That is a **library class default documented on a page**, explicitly not
a serialized checkpoint value and not a local measurement. It is the only `32000` tokenizer literal
in the tree (Appendix A). Arithmetic relation: a 32000-entry vocabulary has valid indices
`0..31999` — exactly the range in the warning. Whether the warning's `0..31999` refers to that
documented class default, to a tokenizer object, or to a config field is **not recorded**.

---

## 3. Which number belongs to V1, and where the records cross them

### 3.1 V1 identity records (and the missing V1 vocabulary)

V1 is `google/siglip-base-patch16-224`, revision
`7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights SHA-256 `2c63cb7d…`, processor digest
`4806b21b…`, 768-D float32/L2, SemanticSpace `3840a0f4…`:
`03_V1_BASELINE_SNAPSHOT.md:152`, `11_V1_TO_V2_BASE_RUNBOOK.md:15`,
`step10-step12-assessment.md:12`.

V1 processor assets **currently include `spiece.model`**: `03_V1_BASELINE_SNAPSHOT.md:59`,
`07_MIGRATION_SURFACE_SNAPSHOT.md:29` and `:250` (the latter names
`experiments/persistent_local_index/model_space.py` as the owner of the V1 `PROCESSOR_ASSETS` list
containing `spiece.model`). The V1 local bundle was hashed read-only, without parsing, in
`...draft-193-independent-disposition/README.md:109-110`: `spiece.model` 798330 bytes SHA-256
`1e5036be…`, `tokenizer.json` 2399357 bytes SHA-256 `c6e405cb…` (the review explicitly says this
"Does not establish … any runtime behavior": `:123`).

**No repository record states the V1 tokenizer's vocabulary size, BOS/EOS/pad token IDs, tokenizer
class, padding side, or effective `max_length`.** V1 tooling records only
`TEXT_PREPROCESSING_CONTRACT = "padding=max_length"` (`03:58`, `07:25`) — with no `max_length`
value — and the historical V1 adapter loads `SiglipModel`/`SiglipProcessor` (`07:253`).

Therefore: whether `49406/49407` would be in range for **V1** cannot be evaluated from repository
records at all. V1 vocabulary size = `NOT_OBSERVED`.

### 3.2 Ownership summary

| Number | Profiles the repository attributes it to | Evidence class |
|---|---|---|
| `0..31999` | SO400M (V2) per the primary record `...design.md:112`; called "the historical warning" (`12:17`) and "the recorded V1 warning" (`20:202`) elsewhere | reported in a prose summary of an external diagnostic; direct observation not in repo |
| `256000` | V2 Base `config.json` (`20:83`, `21:63`) **and** V2 SO400M `config.json` (`20:116`, `21:95`, `04:123`, `05:121`) | OFFICIAL_EXTERNAL, mutable main page, explicitly not MEASURED |
| `32000` | documented `Siglip2TextConfig` class default (`20:202`) | OFFICIAL_EXTERNAL documentation default, not a checkpoint |
| V1 vocabulary | **no record** | NOT_OBSERVED |

### 3.3 Conflations and wording drifts (flagged)

- **C1 — the warning's profile is cross-labelled.** Primary record: "SO400M's current diagnostic …
  reported BOS/EOS IDs …" (`...design.md:112`). Later evidence pack calls it "the recorded **V1**
  warning" and discusses it under V1 tokenizer behavior (`20:202`). Neither record reconciles the
  two attributions. `12_V2_BASE_TO_SO400M_RUNBOOK.md:17` avoids a profile ("the historical warning",
  "the shared BOS/EOS warning") instead of correcting either one.
- **C2 — V1 and SO400M are bundled in a single paragraph.** `...design.md:112` places the V1
  one-video 7/7-MISS / missing-`max_length` finding and the SO400M BOS/EOS warning in adjacent
  sentences. A downstream reader can inherit a V1 association that the primary sentence does not
  assert.
- **C3 — session identity is ambiguous.** The primary record places the diagnostic in the external
  SO400M spike diagnostic (`...design.md:112`, code pinned at `...plan.md:120`); `step10:18`
  describes it as "the recorded loading session", which reads as a local session. No record names
  the session, environment, dependency versions, or assets used.
- **C4 — "explained" vs "cause not established"** (T1 above): `step10:18`/`11:17` vs `12:17`.
- **C5 — config value vs documentation default juxtaposed without resolution.** `20:202` puts
  `vocab_size=256000` and the `32000` class default in the same paragraph and states that neither
  explains the warning; `DECISION_MATRIX.md:28` summarises the whole record set as "recorded
  evidence is contradictory". Both are accurate; neither is a resolution.
- **C6 — PR #193's "fixture vocabulary range" wording has no referent** and is rejected by the
  independent disposition (`...README.md:173`, `:216`; `lane-d-authority.md:60`; `lane-b-citations.md:106`).
  It is not evidence of any vocabulary.

---

## 4. Arithmetic and range analysis

Index convention (mechanical): a tokenizer/config with vocabulary size *N* has valid token indices
`0..N-1`.

| Claim | Range | 49406 | 49407 |
|---|---|---|---|
| "0..31999" ⇒ N = 32000 | 0..31999 | **out of range** by 49406 − 31999 = **17407** | **out of range** by **17408** |
| "256000" ⇒ N = 256000 | 0..255999 | **in range** (margin 255999 − 49406 = 206593) | **in range** (margin 206592) |
| documented class default 32000 (`20:202`) | 0..31999 | **out of range** | **out of range** |

Mechanical verdict, stated narrowly:

- **Under `0..31999`, 49406/49407 are out of range** (by 17407/17408).
- **Under `256000`, 49406/49407 are in range** and are ordinary special-token indices.
- The two numbers therefore **cannot both describe the vocabulary of the same tokenizer object
  checked by the same validator at the same moment**. At least one of the following must hold:
  the range check did not measure the tokenizer that produced the IDs; the IDs did not come from
  the tokenizer being checked; the declared range came from a different field/source than the
  tokenizer's actual vocabulary; or the diagnostic/warning text was recorded against a different
  asset set than the one whose `config.json` reports 256000.
- The record set does **not** establish which of those holds (see §1.5, §5, §6). This lane makes
  **no** finding about the cause.
- Additional mechanical consequence of the warning's own wording: the record says the diagnostic
  merely **reported** the IDs ("mere non-crash is insufficient", `...design.md:112`). If the IDs had
  reached an embedding lookup whose table had only 32000 rows, a bounds error would be expected
  mechanically; the record reports a warning rather than a failure. Under the record-only reading,
  this means either the table's row count exceeded 49407, or the IDs never reached the lookup, or
  the warning came from a pure-string/config check with no forward pass. This is a **mechanical
  observation about the record text, not a finding about the diagnostic** (see H4/H6).

---

## 5. Candidate mechanical explanations — each a HYPOTHESIS, not a conclusion

None of these is established. For each: the distinguishing evidence would have to come from the
exact frozen checkpoint bundle (permitted read of `config.json`, `preprocessor_config.json`,
`tokenizer_config.json`, `special_tokens_map.json`, `tokenizer.json`/`spiece.model`/`tokenizer.model`)
plus the raw warning text from the session that produced it — none of which the repository holds.

| ID | HYPOTHESIS | What the repository would need to distinguish it |
|---|---|---|
| H1 | **Config-vocab vs tokenizer-model vocab mismatch.** The check used a declared config value of 32000 (`text_config.vocab_size`, or the documented class default at `20:202`) while the loaded tokenizer's own model vocabulary is larger. | The exact `config.json` `text_config.vocab_size` **and** the tokenizer's reported vocabulary (tokenizer.json `model.vocab` length / `spiece.model` piece count) from the *same* bundle, plus the raw warning string naming the field it compared. No repository record has any of these (`03:158`, `step10:18`). |
| H2 | **Special-token IDs injected/overridden by the tokenizer's special-token configuration rather than derived from the base vocabulary.** `tokenizer_config.json` / `special_tokens_map.json` can carry IDs supplied independently of the base-vocab size. | Byte-level content of `tokenizer_config.json` and `special_tokens_map.json` in the staged bundle (the V1 analogue exists but was hashed only: `...draft-193.../README.md:109-110`); the loader's warning origin. NOT_OBSERVED for V2. |
| H3 | **Wrong tokenizer class/family loaded.** e.g. an `AutoTokenizer` resolution to a different tokenizer family than the one whose config the range check used. The evidence pack itself notes the asset filename changed for V2: "current repository uses `tokenizer.model`, not the V1 preparation pack's historical `spiece.model` filename" (`20:69`), while V1 required `spiece.model` (`03:59`). | The exact tokenizer class name and asset filename recorded by the loading session; `tokenizer.json`'s `model.type`; the warning text's class/validator names. None recorded. This is the hypothesis with the strongest *repository-visible* motive (two different tokenizer asset filenames across profiles) but it remains unproven. NOTE: any claim that 49406/49407 "belongs to" a particular tokenizer family would require a permitted asset read; public knowledge is not admissible here. |
| H4 | **Embedding table resized/differing from declared vocab.** Model embedding rows = 256000 while the tokenizer/config check declares 32000, or the reverse. | `model.get_input_embeddings().weight.shape[0]`, serialized `text_config.vocab_size`, and checkpoint index/weight-map inspection — all `NOT_OBSERVED` (`step10:18`: "embedding-table size … remain NOT_OBSERVED"). |
| H5 | **Pad-token-id ≥ declared vocabulary.** The tokenizer's padding ID lies outside the declared range (a variant of H1/H2 for pad rather than BOS/EOS). | Recorded `pad_token_id` from `tokenizer_config.json` and the range comparator. The warning text names BOS/EOS only (`...design.md:112`), so this hypothesis fits the recorded wording weakly unless the warning was summarised incompletely. |
| H6 | **Stale or mixed asset directory.** The diagnostic loaded assets other than the ones whose `main`-page config reports 256000 (mutable main vs pinned revision; `20:73`, `20:200`, `21:79`). | Session model-root path, per-file digests before/after load, and the pinned revision used. The repository's own requirements demand these for authentic sessions (`siglip2_native.py:39-48`) but no V2 session record exists. |
| H7 | **Processor `max_length`/padding misuse.** (Listed because the packet asks; mechanically weak.) `max_length=64`/`padding=max_length` controls sequence length and mask, not token-ID validity; it cannot by itself make 49406/49407 out of range. | The raw warning text and the exact validator branch. Repository records only that the diagnostic used `padding=max_length, max_length=64, truncation=True, right padding, explicit attention_mask` (`...design.md:112`; `20:46`; `04:29`). |

Weighting, explicitly as **hypothesis ranking only**: H1 and H2 are the explanations most consistent
with the record set's own phrasing ("configuration-field mismatch warning", `step10:18`; "Model
embedding vocabulary may differ", `...design.md:112`) because both reduce to *declared field vs
actual tokenizer object*. That phrase is itself unverified, so no rank is a finding.

---

## 6. Tokenizer-family/revision questions that repository records cannot answer

Each row is an **unresolved question**, with the authentic evidence it needs. "Local asset read"
means a permitted, separately authorised read of the exact frozen bundle (this lane is barred from
it).

### 6.1 V1 — `google/siglip-base-patch16-224` @ `7fd15f06…` (`03:152`)

| # | Unresolved question | Authentic evidence needed |
|---|---|---|
| V1-Q1 | Which tokenizer class/family does the V1 session actually load? The adapter's class choice is recorded (`SiglipModel`/`SiglipProcessor`, `07:253`) but the tokenizer object/class is not. | A model-free tokenizer load from the preserved V1 bundle recording class name. |
| V1-Q2 | What is the V1 tokenizer's vocabulary size (`spiece.model` pieces / tokenizer.json length)? No record exists; assets were hashed only (`...draft-193.../README.md:109-110`). | Parse `spiece.model`/`tokenizer.json` from the preserved bundle. |
| V1-Q3 | What are V1 BOS/EOS/pad/unk IDs, added-token IDs, and padding side? | Same load, printing `bos_token_id`, `eos_token_id`, `pad_token_id`, `added_tokens`. |
| V1-Q4 | What is V1's effective `max_length` under `TEXT_PREPROCESSING_CONTRACT="padding=max_length"` (`03:58`)? No value is recorded. | The V1 processor construction arguments in the preserved source/runtime receipt. |
| V1-Q5 | Is the recorded warning even about V1? (`20:202` labels it V1; `...design.md:112` labels it SO400M.) | The raw warning text plus the session's model path — i.e. the external diagnostic log. |

### 6.2 V2 Base — `google/siglip2-base-patch16-224`

| # | Unresolved question | Authentic evidence needed |
|---|---|---|
| B-Q1 | Which exact revision/digest will be frozen? Currently `NOT_OBSERVED`/not acquired (`04_MODEL_CONTRACTS.md:31-32`; `step10:16` BLOCKED). | Owner-authorised acquisition + revision/hash record. |
| B-Q2 | Which tokenizer family/class and which asset filename does the frozen checkpoint use? Only a mutable `main` listing is recorded (`20:68`: includes model/config/preprocessor/tokenizer assets; `20:69`: `tokenizer.model`). | Frozen bundle file list + tokenizer class. |
| B-Q3 | What is the serialized `config.json` `text_config.vocab_size` at the **frozen** revision? Only the mutable main page reports 256000 (`20:83`, `21:63`); pin mismatch warning at `20:73`. | Read `config.json` from the frozen bundle. |
| B-Q4 | Are 49406/49407 the Base tokenizer's BOS/EOS? Nothing in the record set ties the IDs to Base specifically. | Tokenizer load printing special IDs. |
| B-Q5 | What is Base's padding side / attention-mask convention / `max_length`? Only V2-family defaults from an external docs page (`20:44-47`, `21:35`) and the contract row (`04:29`). | Frozen `preprocessor_config.json`/`tokenizer_config.json` + processor construction. |
| B-Q6 | Is Base's embedding table row count equal to its tokenizer vocabulary? | Embedding weight shape vs tokenizer vocab. |

### 6.3 V2 SO400M — `google/siglip2-so400m-patch14-384` @ pin `c65677ac…` (`12:15`)

| # | Unresolved question | Authentic evidence needed |
|---|---|---|
| S-Q1 | Which tokenizer assets and digests exist at the **pinned** revision? Only planning facts (revision, checkpoint SHA `9f4f4a49…`, 384/14/1152) are recorded (`12:15`); the 256000 comes from the mutable main config page (`20:200`, `:202`). | Frozen bundle file list + digests. |
| S-Q2 | Which tokenizer family/class is it? The evidence pack lists only "current public repository exposes model.safetensors, config, preprocessor and tokenizer assets" (`20:99`). | Tokenizer class + `tokenizer.json` model type. |
| S-Q3 | Which `vocab_size` is serialized at the pinned revision vs documented default 32000 (`20:202`)? | Frozen `config.json` read. |
| S-Q4 | What are SO400M's BOS/EOS/pad IDs, added tokens and padding side? Not recorded anywhere. | Tokenizer load printing IDs and `added_tokens`. |
| S-Q5 | Did the `0..31999` warning come from this checkpoint's diagnostic, and against which assets? | Raw diagnostic log/session record (external handoff, not in repo — §1.2). |
| S-Q6 | Does the checkpoint's embedding table have 256000 rows? (If it does, the 32k range check is mechanically suspect; if it does not, the 256000 config claim is suspect.) | Embedding weight shape from the frozen bundle. |
| S-Q7 | What pooling reduction ("final-sequence-position") and mask semantics does the authentic path require, and how is the final position selected under `padding=max_length, max_length=64, right padding`? Requiring mask-aware last-token selection is recorded as an acceptance gate (`...design.md:114`; `...plan.md:188`; `12:17`) but no algorithm/position is recorded. | Authentic runtime comparison with a supported reference path, or owner-approved provisional contract statement. |

**Meta-question that gates all of the above:** which record is the authority for the warning's
profile (SO400M per `...design.md:112` vs V1 per `20:202`)? Until the raw diagnostic record is
admitted, the provenance chain terminates in a prose summary.

---

## 7. What each number would imply, if true

Purely conditional implications; **neither column is a finding**.

| Aspect | If vocabulary is 32000 (`0..31999`) | If vocabulary is 256000 (`0..255999`) | Recorded evidence status |
|---|---|---|---|
| BOS/EOS | 49406/49407 are **invalid**; the tokenizer that emitted them is not this tokenizer; a special-token contract using them must fail closed | 49406/49407 are **valid** ordinary special indices; a contract *may* use them, but must still be read from the frozen tokenizer | Neither set of IDs is recorded from any V2 tokenizer; both numbers are external/reported only (`20:202`) |
| Padding ID | must be `< 32000`; unknown value | must be `< 256000`; unknown value | No pad ID recorded for V1 or V2 (grep: no `pad_token_id` in the migration docs/spec/plan) |
| Attention mask | mask shape is `(batch, max_length)`; mask is independent of vocab size — 1 for real tokens, 0 for pad, provided the mask is mask-aware | identical; mask semantics not vocabulary-dependent | Only "explicit attention_mask" recorded (`...design.md:112`); mask construction itself `NOT_OBSERVED` (`12:17`) |
| Max length | 64 (`20:46`, `04:29`, `05:76/131`, `21:35`) — independent of vocab | 64 — identical | V2-family only; V1 `max_length` value **not** recorded (V1 records only `padding=max_length`, `03:58`) |
| Pooling final-position selection | must select the last **non-pad** position via the mask; naively taking index 63 under `padding=max_length` right padding would pool a pad token | identical (vocab size does not change the mask/position hazard) | Requirement recorded (`...design.md:114`; `...plan.md:188`; `12:17`); actual reduction/position NOT_OBSERVED |
| Embedding table | must have ≥ 49408 rows for a non-crashing forward with these IDs — otherwise the IDs cannot have reached the embedding lookup | 256000 rows is consistent with the config claim | Embedding-table size `NOT_OBSERVED` (`step10:18`) |
| Downstream numeric risk | treating 49406/49407 as valid would index a 32000-row table out of bounds (hard failure) or, at best, be rejected | treating them as valid is self-consistent; semantic correctness still unverified | Both directions are guarded only by fail-closed requirements (`siglip2_native.py:39-48`; `...plan.md:131`, `:188`) |

A concrete failure mode to flag for the future implementation: `padding=max_length` with right
padding plus a naive "final sequence position" pool is unsafe **independent of the vocabulary
question** — the recorded contract requires mask-aware position selection (`...design.md:114`), and
the diagnostic itself used right padding (`...design.md:112`). This is the one hazard the record set
states clearly enough to fail closed on today.

---

## 8. Fail-closed implications for a future authentic implementation

Directly supported by repository records, no inference:

1. Do not hardcode `49406`/`49407`, `0..31999`, `32000` or `256000` as a tokenizer contract. The
   record set does not establish which belongs to which profile (§3), and the warning is unresolved
   (§1.5).
2. Read the frozen bundle's tokenizer/config assets before opening a session, verify digests
   before/after, and refuse inconsistent declared-vocab vs tokenizer-vocab:
   `siglip2_native.py:39-48` (digest-before-open, special-token resolution, preprocessing binding,
   `local_files_only=True`/`trust_remote_code=False`/`use_safetensors=True`), `...plan.md:131`
   ("record … as unresolved until reference evidence proves behavior; do not claim semantic
   correctness from numerical test"), `...plan.md:188` ("If uncertain, stop at `NOT_VERIFIED`").
3. The only way to close the questions in §6 is (i) an authoritative, frozen V2 identity/revision
   plus a permitted asset read, or (ii) an owner-approved *provisional* contract statement
   explicitly labelled `NOT_OBSERVED` and non-executable — as the independent disposition already
   frames it (`...draft-193.../README.md:175`, `DECISION_MATRIX.md:29`; candidate D-2 at
   `...README.md:248`).
4. This lane makes **no** claim that the warning was resolved, and **no** claim about which
   tokenizer the authentic SigLIP2 arms use.

---

## Appendix A — Occurrence audit at the base commit

`grep -rn` over `docs/` (the `.agents/` worktree dir excluded):

- **`49406`** appears in exactly the records listed in §1.4 (plus the same-tree Gate-1 documents):
  `...integration-design.md:112`; `...plan.md:131`, `:188`; `...12_V2_BASE_TO_SO400M_RUNBOOK.md:17`;
  `...draft-193.../DECISION_MATRIX.md:26,28,29,31`; `...draft-193.../README.md:171,173,175,216`;
  `...draft-193.../lanes/lane-b-citations.md:106,313`; `...draft-193.../lanes/lane-d-authority.md:57,60`;
  `...reconciliation/README.md:231,235,447`; `...reconciliation/WBS_DELTA.md:142`;
  `...gate1-v2-representation-execution/README.md:97,162`; `experiments/persistent_local_index/siglip2_native.py:41`.
- **`31999`** appears only in `...integration-design.md:112` and downstream restatements
  (`12:17`, `step10:18`, `...plan.md:188`, and the Gate-1 review documents), plus one unrelated
  64-hex digest substring in `docs/superpowers/specs/2026-09-25-root-h-workspace-source-authorization-design.md:152`.
- **`32000`** as a tokenizer number appears only at `20:202` (documented class default).
- **No `31999`/`32000` tokenizer literal exists in code, tests or fixtures** (independently recorded
  in `...draft-193.../lanes/lane-d-authority.md:60`: "No fixture vocabulary exists in the repo").
- **`pad_token_id` / `bos_token_id` / `eos_token_id` / `padding_idx`**: grep over
  `docs/migrations/siglip2-post-completion/`, the 2026-10-09 design spec and implementation plan
  returns **no** hits — no numeric special-token ID is recorded for any profile.
