# G1.1.4 — Representation Baseline, Design and Task Reconciliation

- **Goal ID:** VIP-WBS-G1-1-4-REPRESENTATION-BASELINE-RECONCILIATION-20261025
- **WBS item:** `G1.1.4 — Baseline, design and task reconciliation [P]`
- **Canonical base:** `eaa90f3b984bae84f97f0cb229521378b24b7717` (`origin/main` at read time;
  `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` reconciliation merge)
- **Execution branch:** `docs/g1-1-4-representation-baseline-reconciliation-20261025`
- **Isolation:** fresh worktree; the parent working checkout was not used as a base and was not modified.
- **Status:** **DOCUMENTATION ONLY — NOT MERGED.** No WBS edit, no `main` edit, no Gate-0 edit,
  no frozen-contract edit, no Owner backup edit, no authentic SigLIP/SigLIP2 execution, no Gate-1
  benchmark claim.

**Citation convention:** line numbers refer to the base commit above. Full paths are used on first mention; a bare `model_profile.py`, `model_space.py`, `storage.py`, `search.py`, `indexer.py`, `siglip2_native.py`, `embedding.py` or `local_model.py` refers to `experiments/persistent_local_index/<name>`; a bare `cli.py`, `local_semantic.py` or `retrieval_adapter.py` refers to `src/vip_fvs/<name>`; bare test filenames refer to the directory given for them in `SOURCE_TEST_MAP.md`. The 40-hex value `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` is a model revision, not a Git commit.

Companion artifacts in this run directory:

| File | Purpose |
| --- | --- |
| `README.md` (this file) | Reconciliation findings, status classification, remaining-work/dependency matrix, dispositions, packet proposals, verification record, six-cycle ledger |
| `SOURCE_TEST_MAP.md` | Exact source/test symbol map with line references at the canonical base |
| `WBS_DELTA.md` | Proposed WBS text deltas (proposal only; WBS is not edited by this PR) |
| `INDEPENDENT_REVIEW.md` | Independent read-only review record, findings and their resolution, and the limits carried into the verdict |

## 1. Objective and method

The task was to finish the evidence-backed Gate-1 baseline reconciliation **without**
re-implementing merged PR #160 work and **without** presenting synthetic, model-free profile
plumbing as authentic model runtime evidence.

Method — read-only, five evidence lanes:

1. Authority/text lane: `AGENTS.md`, `docs/INDEX.md`, WBS, ADR-0002, ADR-0003, migration design
   spec, implementation plan, Gate-1 execution report, Gate-3 CLI handoff.
2. Source lane: V1/V2 representation source at the canonical base.
3. Test lane: existing synthetic/model-free suites, re-run at the canonical base.
4. Provenance lane: Git refs/merge SHAs, preserved-anchor ancestry, local model asset identity.
5. Independent review lane: fresh-context reviewer against the assembled report (see §10).

No model runtime was imported, no checkpoint was loaded for inference, no provider was called, no
protected media was read, and no dependency was installed. The only operations beyond file reads and
`git` were `pytest` on existing model-free tests and SHA-256 hashing of already-present local model
assets.

Evidence classes used in this report: `MEASURED` (commands actually run here), `MATCHED` (code/doc
comparison), `NOT_OBSERVED` (absent/unavailable — a status, not an evidence class).

## 2. Immutable evidence anchors

| Anchor | Value | Role |
| --- | --- | --- |
| `origin/main` | `eaa90f3b984bae84f97f0cb229521378b24b7717` | canonical base of this reconciliation |
| PR #160 merge | `226cd3efa3fba35011d68553914fcb26316fd460` | Gate-1 source-only integration |
| PR #160 commits | `8bfa4b54edc7a82fe9d1c4e344d545b265611d70` (geometry), `4815ff0ce401f9d21d9a02ba92f9e8ad8fd7fff6` (session boundary), `53d2872cd9a56632c337e9af34771311844828d3` (unified invariant), `777798ae640463bb74c20edc6d89d5051c97acb7` (report/handoff), `40ce2594e2267c9acdbfce6e6e11a4c4ab9a1aa3` (review dispositions) | change units |
| PR #160 upstream base | `fe2e5352a284f0ce39012eb42f062cd3a47681e2` | pre-Gate-1 comparison point |
| Preserved V1 ref | `refs/remotes/origin/preservation/vip-v1-post-v2-design-20261009` = `3586eeaa904fc5a2e6a2745078611886f482f3de` (tree `a7fbe1b0dd1aa6c1dbcc14fda77e16b9958e7d0c`) | V1 preservation anchor; ancestor of `main`; no local branch; recorded at `docs/INDEX.md:53` |
| Owner backup ref | `refs/remotes/origin/backup/OWNER-DO-NOT-MODIFY-main-20261024-17edacbe` = `17edacbe64983ae284f09a8386377200bf538ec3` | untouched; not used as evidence source |
| Gate-2 / Gate-3 / Gate-0 merges | `eb4603a0ad9a0409055b4f969d4a00704ecc0b42` / `ab8a0ab3947ddf815e227724c0fa38c4775d5c07` / `f4fe83fdedccd211d23398a7987fec52b193900a` | boundary context for later Gate-1 work |

PR #160 changed exactly 7 paths, `+1311/−32` (`git diff --stat 226cd3efa^1 226cd3efa`), and did **not**
touch `src/vip_fvs/cli.py`, `embedding.py`, `local_model.py`, `local_semantic.py`,
`model_profile.py` or `model_space.py`.

## 3. Actual representation profile inventory

`experiments/persistent_local_index/model_profile.py:16-26` defines exactly three closed profile
identities:

| Profile id | Upstream model | Family | Image / patch | Dim | Row bytes | SemanticSpace id | Identity status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `vip-v1-siglip-base-224` | `google/siglip-base-patch16-224` | `siglip` | 224 / 16 | 768 | 3072 | `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a` | **AUTHENTIC identity `MEASURED`** (recomputed from the real local bundle, §5) |
| `vip-v2-siglip2-base-224` | `google/siglip2-base-patch16-224` | `siglip2` | 224 / 16 | 768 | 3072 | `4e08b5c4e1fc6c00f6a6f1142136c4bac696a2b864aedd9c4e47909c2a0531c7` | **SYNTHETIC placeholder only** (test fixture revision `"1"*40`, weights digest `"c"*64`) |
| `vip-v2-siglip2-so400m-384` | `google/siglip2-so400m-patch14-384` | `siglip2` | 384 / 14 | 1152 | 4608 | `69d73590ea24500695fd839a818f0f80e0600babaa239b311bc93c07ea797374` | **SYNTHETIC placeholder only** (same fixture values) |

Critical reading of the table:

- The two V2 rows are **open contracts with synthetic identity labels**, not authentic model
  identities. `model_profile.py:5` documents this; V2 text contracts are literally
  `"<profile>:text-synthetic:v1"` (`model_profile.py:38-42`); the plan's SO400M checkpoint digest
  `9f4f4a49…` is recorded as `NOT_VERIFIED` and no SO400M bundle exists locally.
- V1 and V2-Base are both 768-D but occupy **different vector spaces**; the space id is a pure
  function of the nine `SemanticSpace` fields (`model_space.py:52-64`, `:139-141`), and
  `experiments/persistent_local_index/tests/test_model_profile.py:127`
  (`test_v1_and_v2_base_768_spaces_never_match`) pins non-equality. Raw cosine across spaces is
  therefore not comparable (ADR-0002 §13).
- `profile_row_width_bytes()` (`model_profile.py:201-204`) derives 3072/4608 bytes from the profile
  dimension; no V2 path hardcodes a width.

## 4. Storage and query geometry (source-only, as merged)

PR #160's source-only scope is present and green at the canonical base:

- Shared invariant `storage.require_committed_geometry(committed_rows, committed_bytes, row_width_bytes)`
  (`experiments/persistent_local_index/storage.py:330-351`) fails closed with
  `COMMITTED_COUNTS_NEGATIVE:…`, `COMMITTED_BYTES_NOT_ROW_ALIGNED:…`, `COMMITTED_ROWS_BYTES_DISAGREE:…`.
  Call sites: `storage.py:369`, `:468`, `:573`, `search.py:457`. Row width is generation-dimension
  derived on every path (`indexer.py:61-66`).
- Query-open integrity is fail-closed at `search.py:457-459`; the live width is derived at `:473-474`;
  the committed prefix is memmapped at the exact shape `(committed_rows, columns)` at `:482-485`;
  the query dimension is re-checked at `:582-585`.
- Tests (all passing at base): `test_read_geometry_refusal.py` 8 nodes covering 768 and 1152
  (`:106`, `:128`, `:152`, `:178`, `:205`, `:227`, `:256`, `:282`), plus `test_storage.py`
  `:534/:551/:568/:588` and `test_indexer.py:76`.

V1 remains reachable and unchanged in behavior; the only V1-visible difference introduced by PR #160
is a refusal on already-corrupt committed read state.

## 5. V1 provenance verification (the previously open half of G1.1.4)

The WBS left `G1.1.4` unchecked because one predicate — "local model/runtime provenance" — had no
recorded evidence. That predicate is now evidence-backed **at provenance-identity scope**, which is
what its wording asks for. This report does **not** claim to discharge the narrower,
still-undispositioned `03_V1_BASELINE_SNAPSHOT.md:154` limit on "exact completion-runtime
applicability" (`BLOCKED`); §5 ends with those residual non-observations, and they are assigned to
`G1.2.3`/`G1.3.2` (`[A]`).

**Preserved reference.** `3586eeaa…` is an ancestor of `origin/main`, exists as a remote-tracking
preservation ref, and is cited by `docs/INDEX.md:53`. No local branch is created for it; no tag exists.

**Preserved V1 source surface.** `docs/migrations/siglip2-post-completion/03_V1_BASELINE_SNAPSHOT.md:150`
records that the migration-surface code/test paths are byte-identical between the task-0 refresh base
(`748818e867ce08ccc2367bad21df7d83eaf51d70`) and the preserved anchor. At the canonical base,
V1 behavioral proofs still hold: `experiments/persistent_local_index/tests` 310 passed / 10 skipped,
`tests/gate1` 211 passed, `tests/vip_fvs` 1217 passed / 1 xfailed; V1 space identity is asserted at
`test_model_profile.py:100` and never-match at `:127`.

**Local model asset identity (`MEASURED` here).** The local V1 bundle at
`~/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed/`
was re-hashed read-only. All seven expected files match the 2026-10-11 published per-file identities
(weights `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, 812,672,320 B; config
`cd85b3d2…`; preprocessor `d11ccb80…`; tokenizer `c6e405cb…`; tokenizer_config `d6423dae…`;
special_tokens_map `2b6a1ff6…`; spiece `1e5036be…`). Recomputed with repo helpers:
`digest_processor_assets` = `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`,
`digest_image_preprocessing_assets` = `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`,
`semantic_space_id` = `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a` — all equal
to the frozen historical values. The bundle carries no revision sidecar; the revision is accepted by
the exact-directory-name rule, which is the documented V1 validation rule.

**Historical runtime receipt.** `docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json`
(on `main`) records an authentic local V1 pilot: model/revision/weights/processor identity as above,
device MPS, 59 rows, 768-D, generation `648dd739…`, space `3840a0f4…`. This is historical provenance,
not a present-day re-run.

**Corroborating receipts (disclosed limitation).** Additional artifacts provide attributable bounded
V1 identity/runtime evidence and are cited on `main` by `03_V1_BASELINE_SNAPSHOT.md:158` (which
cites the three branch **review-tip** commits). Cite the artifact-producing commit for content and the
review-tip commit for disposition:

| Artifact | Producing commit | Review tip | Disposition |
| --- | --- | --- | --- |
| `artifact-identity.json` (seven-file rehash, processor aggregate, space id) | `f8361c9ba39b924d8e41f7653289e9b57e9ff443` | `989c1bc6923833a11cfd11b7b756ef1f4ffbe192` | `ACCEPT` |
| `runtime-evidence.json` (bounded native MPS pass: 1 in-memory synthetic image + 1 synthetic text, `[1,768]` finite/nonzero/L2≈1, no media, no network) | `7356a1ee3ea2778ea1485c6c66f5cc9bc4a60672` | `634bfed47aec8464c8ca61b15c376f2950c21060` | `ACCEPT_WITH_NONBLOCKING_NOTE` |
| `runtime-inventory.json` (current-runtime receipt only) | `e77690b9bd5b792cfac198e58946fa14b756d9b4` | `ce3f570016f3f13e9091fb6989f3a9d3ea783c7d` | `ACCEPT_WITH_NONBLOCKING_NOTE` |

**These artifacts live on `origin/codex/*` evidence branches and their commits are not ancestors of
canonical `main`.** They corroborate; they are not the primary binding chain. The primary chain is on
`main` (the snapshot text, the pilot receipt, the profile fixture) plus this report's reproducible
re-hashing.

**Explicit residual non-observations (not claimed):** no fresh authentic V1 re-execution in this
reconciliation; historical full-environment reconstruction `NOT_OBSERVED`; current MPS capability
`NOT_OBSERVED`; tokenizer-emitted ID semantics and embedding-table compatibility `NOT_OBSERVED`;
present-day production inference `NOT_OBSERVED`. Those belong to `G1.2.3`/`G1.3.2` and require
`[A]` authentic-execution authority.

## 6. V2 runtime and authorization boundary (unchanged, genuinely incomplete)

- `experiments/persistent_local_index/siglip2_native.py` supplies only a guarded source boundary:
  `Siglip2Session` protocol, `open_siglip2_session(profile, model_root, *, device, loader=None)`
  (`:167-229`), injected-session profile check, `authentic=True` double refusal
  (`SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE`, `:223-226`), and the inert eight-item
  `AUTHENTIC_SESSION_REQUIREMENTS` checklist (`:39-48`). There is no default loader
  (`SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE:source_only_loader_required`, `:200-203`); the module
  imports no torch/transformers (`:18-26`).
- Product code contains **no V2 surface**: `grep -rn "siglip2|Siglip2" --include=*.py src/` → 0 hits;
  `open_siglip2_session` has zero non-test callers. The CLI's real-mode branch still constructs only
  the V1 runtime (`src/vip_fvs/cli.py:689-706`), and `--model-profile-json` remains fake-only
  (`:613-615`, flags `:411`, `:431`, `:445`).
- Authentic tokenizer/processor/pooling contract is unspecified and unresolved (BOS/EOS
  `49406`/`49407` exceed the fixture vocabulary range; V2 text contracts are synthetic labels).
- Therefore: **real V2 runtime remains `NOT_OBSERVED`; no authentic SigLIP2 embedding exists;
  synthetic compatibility is not a benchmark result.**

## 7. Status classification against WBS G1.1.4 / G1.2.1–G1.2.4 / ADR-0002

Classification vocabulary: `IMPLEMENTED` (present and green at base), `VERIFIED_NO_CHANGE`
(existing behavior preserved, no edit required), `PENDING` (not implemented, no blocker),
`BLOCKED` (cannot proceed without an authorization/contract decision), `NOT_OBSERVED` (no evidence
anywhere in permitted scope).

| WBS line | Requirement | Classification | Evidence |
| --- | --- | --- | --- |
| `:126` | G1.1.4 reconciliation | **COMPLETE (this report)** | §2–§6; SOURCE_TEST_MAP.md |
| `:127` | V1 behavior + preserved ref + local model/runtime provenance | **IMPLEMENTED (verified)** | §5; `03_…:150` (surface), `:152` (pilot identity), `:158` (post-adoption receipts), `:154` (residual limit); pilot receipt; re-hash here; `test_model_profile.py:100`,`:127` |
| `:128` | Distinguish model-free profiles from incomplete V2 runtime | **VERIFIED_NO_CHANGE** | §3, §6; PR #160 report |
| `:129` | ADR-0002 / Gate-B readiness + plan authority + symbols | **VERIFIED_NO_CHANGE** | §8; ADR-0002 statuses; `INDEX.md:53` |
| `:130` | Exclusive ownership for shared representation/index/FVS interfaces | **VERIFIED_NO_CHANGE** | PR #160 diff has no shared-interface edit; `GATE3_CLI_HANDOFF.md` |
| `G1.2.1 :133-135` | Storage geometry, width-aware, V1 preserved | **IMPLEMENTED** | §4; `storage.py:330-351`; 8 refusal tests; suites green |
| `G1.2.2 :136-137` | Query geometry fail-closed, cross-space refusal | **IMPLEMENTED** | §4; `search.py:457-458`,`:473-474`,`:582`; `test_ranking.py:86` |
| `G1.2.3 :139` | Complete Base+SO400M adapter source | **BLOCKED** | no default loader; native Task-4/5 exception `PROPOSED_NOT_ADOPTED`; Gate B `NO_GO_BLOCKED` |
| `G1.2.3 :140` | Authentic tokenizer/processor/pooling/precision/device contract | **PENDING (partial source seam exists)** | `AUTHENTIC_SESSION_REQUIREMENTS` inert; BOS/EOS unresolved; precision ids exist but unverified |
| `G1.2.3 :141` | No acquisition/load/provider call from source-only task | **IMPLEMENTED** | `siglip2_native.py:18-26`,`:200-203`,`:223-226`; 26 session tests |
| `G1.2.4 :142-143` | Product-facing runtime seam, V1 default unchanged | **PENDING** (synthetic seam present; real V2 branch absent) | `cli.py:580-706`; no `siglip2` in `src/` |
| `G1.2.4 :144` | Source-use policy before authentic open + space isolation | **NOT_OBSERVED** (V2 half; V1 half exists) | `test_rejected_source_does_not_open_v2_model` absent repo-wide; `cli.py:689-706` V1 ordering only |

ADR-0002 cross-check (summary of the detailed matrix in the lane evidence): model identity, frozen
revision, weights digest, processor identity, image preprocessing identity, dimension, dtype and
normalization are representable and enforced **as source contracts**; for V2 they are populated only
by synthetic fixtures, so ADR-0002 §5 is **structurally met, authentically unverified**. §13
(incompatible spaces isolated) is met at source. §14 (benchmark before full-archive reindex) remains
intact and unsatisfied because the benchmark is blocked. §17 invariants are not weakened by this
report.

## 8. Authority state (must not be read as approval)

| Document | Status verbatim / effective | Consequence |
| --- | --- | --- |
| ADR-0002 base | `ACCEPTED — COMMITTED POST-COMPLETION WORK`; "does not authorize that work to begin now" | no automatic execution |
| ADR-0002 Proposed Amendment 1 | `PROPOSED_FOR_EXACT_OWNER_REVIEW — NOT APPROVED — NOT ACTIVE — NOT AUTHORIZED_FOR_EXECUTION` | do not treat Gate A/B two-stage entry as adopted |
| ADR-0002 Adopted Amendment 2 (synthetic T2–T5/T9-SYN) | `OWNER_ACCEPTED — CANONICALLY_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION` | slice grants still required per task |
| ADR-0002 native Task-4/5 source-only exception | `PROPOSED_NOT_ADOPTED — NOT_AUTHORIZED_FOR_EXECUTION` | **blocks** authentic adapter/CLI source work |
| ADR-0002 Proposed Amendment 3 / T9-SYN | governance merged (PR #86 at `dab471b7…`); `NOT_AUTHORIZED_FOR_EXECUTION` | test-only, grant required |
| Gate B / Task-0 receipt | `NO_GO_BLOCKED` | full migration not startable |
| Migration plan | `OWNER_APPROVED_FOR_PLANNING`; implementation not authorized; “pending owner plan review and execution method selection” (`INDEX.md:53`) | every G1.2 packet needs plan/grant disposition |
| ADR-0003 | `DISABLED_BY_OWNER` (verifier must report `DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`) | do not fabricate `AUTHORIZED_CURRENT`/`PASS`/Owner Witness |

## 9. Genuine gaps vs already-complete functionality

Already complete at the canonical base (do not re-implement):

1. Three closed, validated profile identities and profile-derived geometry/width helpers.
2. Width-aware storage writes/reads, generation isolation, SQLite recovery, committed-count
   integrity, and query-open fail-closed behavior — with tests for 768 **and** 1152.
3. V1 preservation: preserved anchor, identical migration surface, unchanged V1 space identity,
   green V1 suites, additive-only CLI changes.
4. Guarded V2 session source boundary with no default loader, no torch/transformers import, and
   explicit refusal semantics.

Genuine remaining gaps:

| # | Gap | Type | Owner/dependency |
| --- | --- | --- | --- |
| G-1 | No authentic V2 loader/adapter implementation | BLOCKED | Owner adoption of native Task-4/5 exception **or** Gate B + plan approval |
| G-2 | Authentic tokenizer/processor/pooling contract unspecified; BOS/EOS unresolved | PENDING | G1.2.3 source work + independent tokenizer verification |
| G-3 | No V2 real-mode CLI/FVS branch (`_real_runtime` V1-only) | PENDING/BLOCKED | T5-SYN grant for synthetic seam; real branch needs G-1 |
| G-4 | Planned refusal test `test_rejected_source_does_not_open_v2_model` has no test definition or file (the identifier appears only as a future-test name in the Gate-3 handoff/migration plan) | PENDING | T5-SYN grant |
| G-5 | No product-path fake-profile coverage for the 1152-D SO400M arm (only V2-Base 768 is exercised through the CLI) | PENDING | T5-SYN / T9-SYN grant |
| G-6 | Gate-1 report cites PRs/README, not immutable SHAs (WBS checkmark policy) | DOC GAP | WBS reconcile packet |
| G-7 | Gate-1 report §9 asserted G1.1.4 "completed" without the provenance evidence now documented | DOC GAP | this report supersedes; WBS reconcile cites SHAs |
| G-8 | Corroborating V1 provenance receipts live only on unmerged `codex/*` branches | GOVERNANCE NOTE | record refs; optionally publish evidence into `main` later |
| G-9 | `AUTHENTIC_SESSION_REQUIREMENTS` is an inert checklist; no enforcement | BY DESIGN (acceptance checklist) | future authentic-acceptance gate |

## 10. Remaining-work and dependency matrix

| Node | Work | Deps | Authorization | Resource | Readiness |
| --- | --- | --- | --- | --- | --- |
| P-C | Docs-only WBS reconcile (apply §WBS_DELTA after Owner/Lead review) | this report merged | doc edit of WBS only | none | READY after merge |
| P-A | T4-SYN mocked V2 adapter contract (source-only) | exact T4-SYN grant + fresh base | synthetic slice grant | none | READY on grant |
| P-B | T9-SYN three-profile synthetic space contract test (test-only) | Amendment-3 disposition + exact grant | synthetic slice grant | none | READY on grant |
| P-D | T5-SYN synthetic CLI seam (serial after P-A) | P-A accepted; T5-SYN grant; `cli.py` single-writer | synthetic slice grant | none | BLOCKED by grant only |
| G1.2.3a | Authentic adapter source | native T4/5 exception adopted **or** Gate B + plan approval | `[A]` | none | BLOCKED |
| G1.2.3b | Authentic tokenizer/precision/device contract acceptance | G1.2.3a + independent verification | `[A]` | model bundle needed | BLOCKED |
| G1.2.4 | Real V2 product seam + source-policy ordering + space isolation | G1.2.3a | `[A]` | model bundle + MPS | BLOCKED |
| G1.3.1 | Exact checkpoint/host readiness | plan approval | `[A]` | download/provisioning authorization | BLOCKED |
| G1.3.2 | Bounded native Base/SO400M evidence | G1.3.1 | `[A]` | GPU/MPS memory (SO400M ≥2 GiB reserve) | BLOCKED |
| G1.4.x | Real three-arm benchmark + decision | valid G0.4 + G1.3 | owner Gate-1 benchmark authority | corpus/media | BLOCKED |

## 11. Frozen-contract dispositions needed (do not silently change)

1. ADR-0002 §1/§13/§14/§17 text — any weakening (e.g. treating raw cross-space cosine as comparable,
   or letting a stronger semantic model gain temporal authority) needs an ADR amendment.
2. `SemanticSpace` nine-field persisted identity shape and validator (`model_space.py:52-64`,
   `:298-334`) — adding/removing an identity-bearing field changes every space id.
3. `TEXT_PREPROCESSING_CONTRACT="padding=max_length"` (`model_space.py:32`) and the V2 synthetic
   mapping (`model_profile.py:38-42`) — authentic V2 text contract is a real decision, not a rename.
4. `storage.require_committed_geometry` invariant and its error-code order (`storage.py:330-351`) —
   consumed by read paths and tests.
5. Gate B / Task-0 `NO_GO_BLOCKED` boundary — cannot be crossed by source-only work.

Merely proposed or rejected items that this report does **not** adopt: Proposed Amendment 1,
Proposed Amendment 3 execution, the native Task-4/5 exception, ADR-0002 §18 deferrals, and rejected
design alternatives A1–A15 (notably A5 "reuse V1 768 embeddings for V2" and A6 "raw cosine").

## 12. Smallest genuinely necessary executable packets

All four are dependency-safe and disjoint; none requires authentic model execution:

- **P-C — docs-only WBS reconcile.** Exclusive write scope: the WBS file. Applies `WBS_DELTA.md`
  after this report merges; cites immutable SHAs; no code change. This is the smallest packet that
  removes the G-6/G-7 documentation debt.
- **P-A — T4-SYN mocked adapter contract.** Exclusive write scope:
  `experiments/persistent_local_index/siglip2_native.py` plus one new focused synthetic test.
  Consumes (does not modify) `model_profile.py`/`model_space.py` contracts. Precondition: exact
  T4-SYN grant and fresh base/interface fingerprint check.
- **P-B — T9-SYN synthetic space contract test.** Exclusive write scope: one new test file
  `tests/vip_fvs/integration/test_three_profile_synthetic_space_contract.py`. Test-only; needs the
  Amendment-3 disposition and an exact grant.
- **P-D — T5-SYN synthetic CLI seam (serial after P-A).** Exclusive write scope:
  `experiments/persistent_local_index/embedding.py`, `src/vip_fvs/cli.py`, and the new
  `tests/vip_fvs/integration/test_native_base_cli_contract.py`. `cli.py` is single-writer: no other
  packet may touch it concurrently. Must preserve V1 default behavior and add the absent refusal
  test G-4.

Do not packetize authentic G1.2.3/G1.2.4 work until the authority in §8 changes.

## 13. Verification performed

- Git: `origin/main` == worktree HEAD == `eaa90f3b9…`; clean tree; PR #160 ancestry verified;
  preserved-anchor ancestry verified; Owner backup untouched; evidence branches confirmed
  non-ancestors of `main`.
- Read-only hashing at base: all seven V1 asset files match published identities; processor,
  image-preprocessing and SemanticSpace digests recomputed equal to frozen values.
- Tests re-run at base (all exit 0): `test_read_geometry_refusal.py` 8, `test_siglip2_session.py` 26,
  `test_siglip2_native.py` 15, `test_model_profile.py` 42, `test_storage.py` 33, `test_search.py` 28,
  `tests/gate1/unit/test_ranking.py` 10, `tests/vip_fvs/integration/test_product_index_query.py` 28.
  Suite context: experiments 310 passed/10 skipped; `tests/gate1` 211 passed; `tests/vip_fvs` 1217
  passed/1 xfailed.
- `scripts/verify-workspace.sh` at the canonical base: exit 1 with exactly the four pre-existing
  FAILs already recorded in the Gate-1 report (E4) — local branch is not `main`, bootstrap/curation
  script compile, reference-pack source/map integrity, prototype `.env.local` — plus
  `high-confidence secret scan has no tracked-file matches` PASS and
  `DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`. This PR adds only Markdown, so those four
  failures are not attributable to it.
- No model import/inference, no download, no provider call, no protected-media access.
- Independent review: a separate read-only reviewer (not the author, no coordination) checked ~55
  citations, PR/ref ancestry, the 190 test nodes, and the load-bearing `:127` claim. Disposition:
  `ACCEPT_WITH_LIMITS` on the whole document and `ACCEPT_WITH_LIMITS` on checking `WBS:127`. Its three
  MAJOR findings (snapshot citation range, overstated `:154` supersession, receipt-commit attribution)
  and its MINOR/NIT findings were all applied before commit; durable record in
  `INDEPENDENT_REVIEW.md`; see Cycle 3 and Cycle 6 below.

## 14. Six-cycle iterative refinement record

| Cycle | Emphasis | Critique found | Disposition / change |
| --- | --- | --- | --- |
| 1 | State, scope, accuracy, traceability | Lane-classified `WBS:127` as BLOCKED by quoting `03:154` without the later `03:158` post-adoption overlay; Gate-1 report's "completed" claim was unsupported | Re-classified §7; added the three-predicate evidence chain in §5; added G-6/G-7 |
| 2 | Completeness and structure | Missing 1152-D product-path coverage disclosure and the missing refusal test | Added gaps G-4/G-5; added 1152-D test inventory |
| 3 | Verification/evidence discipline | Independent review found three MAJOR attribution defects: a snapshot range cited for runtime provenance was the non-claims/refresh block; branch **review-tip** commits were cited as if they were the artifact-bearing receipts; and `:154`'s `BLOCKED` limit was described as superseded | Re-attributed each receipt to producing commit + review tip (`f8361c9b…/989c1bc6…`, `7356a1ee…/634bfed4…`, `e77690b9…/ce3f5700…`); re-pointed snapshot citations to `:150`/`:152`/`:154`/`:158`; restated the `:127` check as provenance-identity scope with the residual `BLOCKED` preserved; re-ran 190 focused tests |
| 4 | Architecture/integration consistency | Unmerged evidence branches could read as canonical evidence | Disclosed non-ancestry in §5; made `main`-tree chain primary; added G-8 |
| 5 | Repo/safety/execution readiness | Packets could collide on `cli.py`; authentic work could look READY | Declared `cli.py` single-writer; marked authentic nodes BLOCKED; §11 frozen-contract list |
| 6 | Strategic refinement/usability | Delta proposal risked being applied blindly; residual non-observations could be dropped; final citation sweep still found two path/scope imprecisions | WBS_DELTA declares proposal-only with per-line evidence and a "do not flip authentic rows" rule; §5 ends with residual non-observations; corrected `src/vip_fvs/semantic_index.py` path, `search.py:482-485`/`:582-585` scopes, and "no test definition exists" wording; final sweep of 41 file refs + all SHAs is clean |

No cycle produced a change that contradicted a prior cycle's evidence; all six are recorded, and the
final verdict is limited to what §13 measured.

## 15. Non-claims

This report does **not** claim: an authentic V2 runtime exists; tokenizer or pooling semantics are
verified; any V2 embedding is authentic or better than V1; Gate-1 benchmark acceptance; Gate B
readiness; production/archive readiness; that synthetic compatibility predicts model quality; that
the unmerged corroborating receipts are canonical-main evidence; or any approval of the proposed
amendments/exceptions listed in §8.
