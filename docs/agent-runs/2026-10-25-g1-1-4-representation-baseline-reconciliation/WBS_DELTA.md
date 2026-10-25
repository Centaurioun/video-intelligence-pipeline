# Proposed WBS Deltas — G1.1.4 Reconciliation

**This file is a proposal only.** The WBS is intentionally **not** edited by this PR. Nothing here
is applied automatically, and none of it changes authority, contracts, or Gate state.

- Target file: `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`
- Target base: `eaa90f3b984bae84f97f0cb229521378b24b7717`
- Governing rule: WBS `:339` — "`[x]` only after verifying the exact outcome on a cited immutable
  commit with relevant test/report/runtime evidence. No automatic checkmark from PR existence or
  agent terminal prose."
- Applying packet: **P-C (docs-only WBS reconcile)**, which may write only the WBS file. It should
  cite this reconciliation's **merge commit** plus the immutable SHAs below. It must not touch
  `main`, Gate-0 files, frozen contracts, or the Owner backup.
- **Live-main re-anchoring (2026-10-25):** the WBS advanced after the target base
  (`d38d5a9f…` at `eaa90f3b…`; blob `c4c0022e…` at `1cf13a3ff…`, `+12/−3` via commits
  `80fdcb774`, `2dc73b675`, `32036d83a`). Gate-1 line offsets at current `main` are **+6**
  (`:126`→`:132`, `:127`→`:133`, `:128`→`:134`, `:129`→`:135`, `:133-135`→`:139-141`,
  `:136-137`→`:142-143`, `:138-141`→`:144-147`, `:142-144`→`:148-150`); the checkmark-policy
  line `:339` is `:348` at main. Apply D1–D10 against the current WBS text, not blind line
  numbers.

**Citation convention:** line numbers refer to the base commit above. Full paths are used on first mention; a bare `model_profile.py`, `model_space.py`, `storage.py`, `search.py`, `indexer.py`, `siglip2_native.py`, `embedding.py` or `local_model.py` refers to `experiments/persistent_local_index/<name>`; a bare `cli.py`, `local_semantic.py` or `retrieval_adapter.py` refers to `src/vip_fvs/<name>`; bare test filenames refer to the directory given for them in `SOURCE_TEST_MAP.md`. The 40-hex value `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` is a model revision, not a Git commit.

## 1. Deltas that the evidence supports

### D1 — `:126` G1.1.4 becomes checked

Current:

```
- [ ] **G1.1.4 — Baseline, design and task reconciliation [P]**
```

Proposed:

```
- [x] **G1.1.4 — Baseline, design and task reconciliation [P]** — Reconciliation complete at
  `eaa90f3b984bae84f97f0cb229521378b24b7717`; report
  `docs/agent-runs/2026-10-25-g1-1-4-representation-baseline-reconciliation/README.md`.
```

Evidence: this PR's merge commit (documents §2–§6 + `SOURCE_TEST_MAP.md`); base SHA `eaa90f3b9…`.

### D2 — `:127` splits into three evidence lines and becomes checked

Current:

```
  - [ ] Verify exact current V1 behavior, preserved ref and local model/runtime provenance.
```

Proposed replacement (three lines, because the current line conjoins three independent predicates):

```
  - [x] Verify exact current V1 behavior. Evidence: migration-surface code/test paths byte-identical
    between task-0 base `748818e867ce08ccc2367bad21df7d83eaf51d70` and preserved anchor
    (`docs/migrations/siglip2-post-completion/03_V1_BASELINE_SNAPSHOT.md:150`); V1 space identity
    `3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a`
    (`experiments/persistent_local_index/tests/test_model_profile.py:100`); V1 suites green at
    `eaa90f3b9` (experiments 310 passed/10 skipped, `tests/gate1` 211 passed, `tests/vip_fvs` 1217
    passed/1 xfailed); CLI still fail-closed (`src/vip_fvs/cli.py:603-686`); PR #160
    `226cd3efa3fba35011d68553914fcb26316fd460` left V1 modules and `src/vip_fvs/cli.py` untouched.
  - [x] Verify preserved ref. Evidence: `refs/remotes/origin/preservation/vip-v1-post-v2-design-20261009`
    = `3586eeaa904fc5a2e6a2745078611886f482f3de` (tree
    `a7fbe1b0dd1aa6c1dbcc14fda77e16b9958e7d0c`), ancestor of `main`, recorded at
    `docs/INDEX.md:53`.
  - [x] Verify local model/runtime provenance at bounded scope. Evidence: pilot receipt
    `docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json` (identity,
    MPS, 59 rows (`index.rows`; the 768-D width is from `model_space.py:34`/`owner-review-packet.md:32`,
    not a field of this JSON), generation `648dd739…`); `03_V1_BASELINE_SNAPSHOT.md:150` (byte-identical
    surface), `:152` (pilot identity), `:158` (post-adoption receipts); artifact-identity content
    `f8361c9ba39b924d8e41f7653289e9b57e9ff443` (review `989c1bc6923833a11cfd11b7b756ef1f4ffbe192`,
    `ACCEPT`) and bounded native runtime content `7356a1ee3ea2778ea1485c6c66f5cc9bc4a60672`
    (review `634bfed47aec8464c8ca61b15c376f2950c21060`, `ACCEPT_WITH_NONBLOCKING_NOTE`) plus
    runtime inventory `e77690b9bd5b792cfac198e58946fa14b756d9b4` (review
    `ce3f570016f3f13e9091fb6989f3a9d3ea783c7d`) — **disclosed as unmerged `origin/codex/*` evidence
    branches, not ancestors of `main`**; read-only re-measurement at `eaa90f3b9` re-matched weights
    `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, processor
    `4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980`, preprocessing
    `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a`, space `3840a0f4…`.
    Scope note: no fresh authentic re-execution in this reconciliation; this checks provenance
    identity only. `03_V1_BASELINE_SNAPSHOT.md:154`'s narrower `BLOCKED` status for "exact
    completion-runtime applicability" is **not lifted or dispositioned here**; historical
    full-environment reconstruction, current MPS capability and tokenizer-emitted ID semantics remain
    NOT_OBSERVED and belong to G1.2.3/G1.3.2.
```

Note: `03_V1_BASELINE_SNAPSHOT.md:158` adds bounded identity/runtime receipts but **does not
override** `:154`'s "BLOCKED pending permitted evidence" statement for completion-runtime
applicability, and no authority document dispositions it. D2 therefore checks the WBS predicate's
provenance wording only, records the residual `BLOCKED`/`NOT_OBSERVED` scope, and does not edit `03`
or upgrade any authenticity claim.

### D3 — `:128` citation hardening

Current ends with: `Evidence: merged PR #160, docs/agent-runs/2026-10-25-gate1-v2-representation-execution/README.md; real V2 remains NOT_OBSERVED.`

Proposed: replace the PR reference with immutable units: PR #160 merge
`226cd3efa3fba35011d68553914fcb26316fd460` (commits `8bfa4b54e…`, `4815ff0ce…`, `53d2872cd…`,
`777798ae6…`, `40ce2594e…`), Gate-1 report at that merge, plus this reconciliation §3/§6.

### D4 — `:129` citation hardening

Current ends with: `Evidence: merged PR #160; native Task 4/5 exception still PROPOSED_NOT_ADOPTED.`

Proposed: cite PR #160 merge `226cd3efa3fba35011d68553914fcb26316fd460` + `GATE3_CLI_HANDOFF.md` at
`4815ff0ce401f9d21d9a02ba92f9e8ad8fd7fff6` + ADR-0002 statuses verbatim (base `ACCEPTED`, Amendment 1
`PROPOSED_…NOT AUTHORIZED`, Adopted Amendment 2 `…NOT_AUTHORIZED_FOR_EXECUTION`, native Task-4/5
exception `PROPOSED_NOT_ADOPTED`, Amendment 3/T9-SYN — a **separate H3 instrument, not part of
Amendment 2** — merged at `dab471b7…` without execution grant and with the pre-adoption
`PREPARED_FOR_EXACT_OWNER_ADOPTION` mismatch explicit) + this report §8.

### D5 — `:133-135` G1.2.1 citation hardening

Current evidence text names `require_committed_geometry()` and "source-only test suites in PR #160".
Proposed: add PR #160 merge `226cd3efa3fba35011d68553914fcb26316fd460`, commits
`8bfa4b54edc7a82fe9d1c4e344d545b265611d70` + `53d2872cd9a56632c337e9af34771311844828d3`, exact
invariant `experiments/persistent_local_index/storage.py:330-351`, callers
`storage.py:369,468,573`/`search.py:457`, tests
`experiments/persistent_local_index/tests/test_read_geometry_refusal.py` (8 nodes, 768 + 1152).

### D6 — `:136-137` G1.2.2 citation hardening

Current evidence text names "existing query code and PR #160 negative tests". Proposed: add
`search.py:421`,`:457-459`,`:473-474`,`:582`; `indexer.py:61-66`; tests
`test_read_geometry_refusal.py:152`,`:178`,`:227`,`:256` and `tests/gate1/unit/test_ranking.py:86`.

### D7 — `:141` citation hardening

Current ends with: `Evidence: PR #160 injected non-authentic session source boundary, authentic=True refusal, no default loader.`

Proposed: add `226cd3efa…` / `4815ff0ce401f9d21d9a02ba92f9e8ad8fd7fff6`;
`experiments/persistent_local_index/siglip2_native.py:18-26` (no torch/transformers import), `:200-203`
(no default loader), `:223-226` (authentic refusal); 26 tests in `test_siglip2_session.py`.

### D8 — `:140` annotate partial status

Current second sub-bullet is `[ ] Specify authentic tokenizer/processor/pooling, model identity,
precision, device and failure semantics.` Proposed: append "PARTIAL — source seams exist
  (`AUTHENTIC_SESSION_REQUIREMENTS`, `siglip2_native.py:39-48`; precision ids
  `model_profile.py:32-37`; device map `siglip2_native.py:28-32`), but the contract is inert and the
  tokenizer contract is unresolved: the recorded special IDs `49406`/`49407` sit against a
  historical `0..31999` warning
  (`docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md:112`) and repository
  records of a 256,000-entry vocabulary (`12_V2_BASE_TO_SO400M_RUNBOOK.md:17` prose; literal
  `vocab_size=256000` at `20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202`;
  `20_EXTERNAL_EVIDENCE_AND_SOURCE_PACK.md:202`); no fixture declares a vocabulary range."

### D9 — `:143` note the existing synthetic seam

Current: `[ ] Bind profile selection into existing FVS/CLI/index/retrieval path with unchanged default
V1 behavior.` Proposed: append "PARTIAL — synthetic-only profile seam exists
(`src/vip_fvs/cli.py:411,431,445`,`:580-600`; `test_product_index_query.py:104,135,156`); the real
V2 branch does not exist (`cli.py:689-706`)."

### D10 — new gap note under G1.2.4 `:144`

Proposed: append "V2 half NOT_OBSERVED: planned refusal test
`test_rejected_source_does_not_open_v2_model` has no test definition or file (the identifier appears
only at `GATE3_CLI_HANDOFF.md:81`,`:98` and the migration plan `:38`,`:145`); V1 source-check
ordering exists at `cli.py:689-706`."

## 2. Deltas that are NOT proposed (evidence does not support a flip)

Do **not** check the G1.2.3 heading `:138` or its unchecked task rows `:139`/`:140`, nor `:142`,
`:143`, `:144`, or any G1.3/G1.4 row:

- `:139` native adapter completion is blocked by the unadopted native Task-4/5 exception and Gate B
  `NO_GO_BLOCKED`.
- `:142-144` product-facing V2 seam is blocked on `:139` and on plan/execution authorization.
- G1.3.x requires `[A]` authentic execution authority; G1.4.x additionally requires a valid Gate-0
  result and benchmark authority.
- No row may cite synthetic compatibility as model/benchmark evidence.

## 3. Additional documentation findings (record, do not silently rewrite)

| # | Finding | Where | Suggested handling |
| --- | --- | --- | --- |
| F-1 | Gate-1 report §9 asserted G1.1.4 "completed" without the provenance evidence now documented | `docs/agent-runs/2026-10-25-gate1-v2-representation-execution/README.md:184` | This reconciliation supersedes; P-C cites SHAs, not prose |
| F-2 | Gate-1 report citations name PRs, not immutable commits | same file, §4–§6, §9 | D3–D7 harden WBS citations; report itself is historical |
| F-3 | Corroborating V1 provenance receipts are on unmerged `codex/*` branches | branches listed in D2 | Disclose (done); optionally publish evidence into `main` in a later docs packet |
| F-4 | WBS header `:22` remains accurate ("No authentic SigLIP2 loader/tokenizer/MPS inference or comparative benchmark has been verified") | WBS `:22` | No change needed |
| F-5 | WBS `:26` ("G1 authentic adapter source/CLI work only after existing ADR-0002/Gate-B decisions") remains binding | WBS `:26` | No change needed |

## 4. Application protocol for P-C

1. Fresh base check: `git rev-parse origin/main` must equal or descend from the merge commit of this
   reconciliation before editing.
2. Edit **only** the WBS file; apply D1–D10 as text; do not reflow unrelated rows.
3. Verify each new `[x]` has at least one immutable SHA plus a repo path; reject any
   PR-number-only citation.
4. Run the workspace verifier and secret audit required by `AGENTS.md` before push.
5. Do not merge canonical `main`; do not force-push.

## 5. Explicit non-claims

These deltas do not assert: authentic V2 runtime availability, tokenizer correctness, benchmark
results, Gate-1 acceptance, Gate B readiness, or approval of any proposed amendment/exception.
