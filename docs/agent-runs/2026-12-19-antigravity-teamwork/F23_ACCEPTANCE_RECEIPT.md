# F23 Combined Engineering Convergence Acceptance Receipt (`VIP-RUL-382` Decision 5)

**Verdict:** `ACCEPTED` (F23 combined engineering convergence on `antigravity/vip-teamwork-completion-20261219`)  
**Verified At (UTC):** `2026-12-19T08:29:13Z`  
**Campaign Branch:** `antigravity/vip-teamwork-completion-20261219`  
**Private Machine-Readable Receipt:** `/Users/yusuf/VIP-Workspace/evidence/2026-12-19-antigravity-teamwork/f23-acceptance/f23-acceptance-receipt.json` (`schema_id: "vip.f23_acceptance_receipt.v1"`)

### Explicit Non-Claims
- This receipt accepts **F23 combined engineering convergence** on the feature execution branch only.
- It does **not** merge into canonical `main` (`4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` remains untouched).
- It does **not** promote any scientific Gate, assert `TW5 C22–C24` human utility (`BLOCKED_HUMAN_EVIDENCE` / `SECOND_JUDGE_AUTHORIZATION`, `0` C12 leakage), or claim 400h archive-scale execution (`NOT_OBSERVED`).
- **`F24` remains reserved for final Owner acceptance.**

---

## 1. Candidate Identity & Ancestry

| Reference | Exact 40-Character SHA | Notes |
|---|---|---|
| **Candidate `HEAD`** | `5294050dc8d4c2566a8a6eb537dd0c86114d1e98` | Track A (`VIP-RUL-382/383` `LOCAL_POLICY` open-query sessions) + Track B (`D24` real-media collections/previews) + post-Gate-2 hardening |
| **Candidate `HEAD^{tree}`** | `823650598f4b9f7193cd984ce373808b18fad71d` | Exact combined tree verified by Gate 1, Gate 2, Track A live, and Track B live |
| **Parent `HEAD^`** | `65b70e8bb9acf5a86b960eea6007079074e91d58` | Pre-Track-A/B A22/B23/D24/E21/F22 real-media delivery record (`VIP-RUL-381`) |
| **B12 Qualification Anchor** | `d8cf5ab9849d2e6b8a0f0f616d303eb7babd52bb` | C1-H target; protected B12 model loader & identity files verified unchanged since this commit |
| **Mandatory Engineering Base** | `79455d74cb4406b74c268c886caa09851762d2ca` | Base for combined-tree convergence (`tree 43d57b6a50bb511650bc0986d7acd096e3d08b6f`) |
| **Canonical `origin/main`** | `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` | **Untouched** |

---

## 2. Combined-Tree Delta & Contract Equivalence

- **Total convergence delta (`79455d74..5294050dc`):** `58 files changed, 18,633 insertions(+), 570 deletions(-)`.
- **Post-B12 delta (`d8cf5ab98..5294050dc`, 11 commits):** `31 files changed, 14,490 insertions(+), 328 deletions(-)`, spanning:
  - `f3299b90f` (`VIP-RUL-373`) & `a03003139` (`VIP-RUL-374`): Option 2B actual-pilot retrieval transport for Desktop and MCP, standalone post-BUILD retrieval reopen, and telemetry enforcement.
  - `936812120` & `794b18285` (`VIP-RUL-377`): `SourceAuthorityHelper` closed 5-domain Family B signing and wrapped-key/`OwnerKeyPin` custody (`native/source-authority/`).
  - `0cf07c7a5` (`VIP-RUL-380`), `a059becf1`, `9fbb51e09` (`VIP-RUL-381`): Option 4 `LOCAL_POLICY` authority (with optional `HARDWARE_SE`), canonical admission, and standalone `direct-modality-v2` CLI reopen.
  - `5294050dc` (`VIP-RUL-382/383`): Track A `LOCAL_POLICY_OPEN_QUERY_SESSION` cross-transport open-query retrieval with canonical ledger enforcement + Track B `D24` actual-pilot collections, real-media previews, and missing-source/reattach playback closure (`11 files changed, 4,927 insertions(+), 300 deletions(-)`).
- **Protected B12 File Immutability:** `git diff --stat d8cf5ab9849d2e6b8a0f0f616d303eb7babd52bb..5294050dc8d4c2566a8a6eb537dd0c86114d1e98` across `src/vip_fvs/local_semantic.py`, `src/vip_fvs/eg2_model_loader.py`, `src/vip_fvs/eg2_qualification.py`, `src/vip_fvs/eg2_candidate_identity.py`, and `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` is **empty (`0` bytes changed)**. All `4/4` frozen B12 SHA-256 digests match `SPEC.md` §1.1:
  - `src/vip_fvs/local_semantic.py`: `68e2d64b59531d231ae1b0ea5003577289449717181a3ee582bcaf7be6b2f095` (**MATCH**)
  - `src/vip_fvs/eg2_model_loader.py`: `331a7f1b54bbbdae55bd4ffca637d6bcdbdd6b34866ac09491e6df85f4f0d500` (**MATCH**)
  - `src/vip_fvs/eg2_qualification.py`: `fe01145a2f52b92fb9a747e0b7ac89ca5f2a2cdd966bb0216406244e025d18c3` (**MATCH**)
  - `src/vip_fvs/eg2_candidate_identity.py`: `32765e1eb55788bf894d7084984a7c846f58b4041f0cf285bb090da868640772` (**MATCH**)
- **Protected `SourceAuthorityHelper` Immutability:** `git diff --stat 794b18285d4c0d8566f60ccd7f1e3655facd6ddf..5294050dc8d4c2566a8a6eb537dd0c86114d1e98 -- native/source-authority/` is **empty (`0` bytes changed)**.
- **Contract Coherence & Hygiene:** Canonical B22 `VIDEO_WINDOW` envelope/keyset vs E12 availability, source-native signed PTS/timebase, bounded `<= 40 KiB` real-media preview custody, Option 2B transport parity, and Option 4 `LOCAL_POLICY` + optional `HARDWARE_SE` remain coherent across Python and Swift. `0` qualification binaries, private fixtures, media files, model weights, or credentials are tracked in Git.

---

## 3. Fresh Combined-Tree Verification Table (Gate 1 on `5294050dc`)

| Check | Exact Command | Exit | Observed Result | Disposition |
|---|---|---|---|---|
| **Targeted Python Convergence Suite** | `TMPDIR=.../gate1-py PYTHONPATH=src:experiments .venv/bin/python -m pytest -v tests/vip_fvs/test_open_query_local_policy.py tests/vip_fvs/test_d24_actual_pilot_collections_and_previews.py tests/test_local_policy_authority.py tests/test_actual_pilot_search_transport.py tests/vip_fvs/unit/test_pilot_authorization.py` | `0` | **`144 passed, 0 failed, 0 skipped`** (`47/47` in `test_open_query_local_policy.py`, including Gate 2 Bug 1 & Bug 2 regression tests) | **PASS** |
| **Full `tests/vip_fvs/` Sweep** | `TMPDIR=.../gate1-py PYTHONPATH=src:experiments:tests/vip_fvs/integration:tests/vip_fvs/unit .venv/bin/python -m pytest --import-mode=importlib -q --tb=no tests/vip_fvs/` | `1` | **`2530 passed, 8 failed, 2 skipped, 1 xfailed`** — **`0` new regressions beyond the 8 documented `d8cf5ab9` baseline exceptions** (enumerated verbatim below) | **PASS (0 new regressions)** |
| **Swift `VIPDesktop` Suite** | `/usr/bin/swift test --package-path apps/macos/VIPDesktop --scratch-path .../gate1-swift-build` | `0` | **`346 executed, 7 skipped, 0 failures`** (`339` passed, `0` unexpected) | **PASS** |
| **Swift `SourceAuthorityHelper` Suite** | Reused from `794b18285d4c0d8566f60ccd7f1e3655facd6ddf` (`0` diff on `native/source-authority/`) | `0` | **`45 passed, 0 failed`** | **REUSED PASS** |
| **Workspace & Secret Audit** | `scripts/verify-workspace.sh --feature-worktree --expected-head 5294050dc8d4c2566a8a6eb537dd0c86114d1e98` | `0` | **PASS** (`1` explicit `SKIPPED / NOT_OBSERVED` for external reference sources in isolated worktree; `0` high-confidence secret matches) | **PASS** |

### Explicit Enumeration of the 8 Documented `d8cf5ab9` Baseline Python Exceptions
The full `tests/vip_fvs/` sweep does **not** have zero failures; it has **`8` pre-existing failures** inherited unchanged from the `d8cf5ab9` baseline (`0` new regressions):
1. `tests/vip_fvs/unit/test_personal_local_search.py::test_search_constructor_gate_is_distinct_from_build_construction_gate`
2. `tests/vip_fvs/unit/test_personal_local_search.py::test_query_execution_gate_checks_constructor_boundaries_and_limits`
3. `tests/vip_fvs/unit/test_personal_local_search.py::test_query_execution_gate_refuses_post_constructor_limit_before_query`
4. `tests/vip_fvs/unit/test_personal_local_search.py::test_query_execution_gate_refuses_after_query_before_success`
5. `tests/vip_fvs/unit/test_personal_local_search.py::test_query_resource_report_marks_unavailable_metrics_not_observed`
6. `tests/vip_fvs/unit/test_personal_local_search.py::test_query_deadline_is_checked_before_constructor`
7. `tests/vip_fvs/unit/test_personal_local_search.py::test_controlled_loader_rejects_incompatible_query_gate_combinations_and_has_valid_control`
8. `tests/vip_fvs/unit/test_semantic_index.py::test_protocol_and_adapter_delegate_without_loading_models`

---

## 4. Operational Evidence Index (Fresh Track A + Track B Live & Reused Immutable Receipts)

### 4.1 Fresh Post-Track-A+B Live Operational Receipts (on `5294050dc`)

| Track | Artifact Path (Private Evidence Root) | Verified SHA-256 | Key Measured Outcome |
|---|---|---|---|
| **Track A — Live Open-Query Parity (`VIP-RUL-382/383`)** | `/Users/yusuf/VIP-Workspace/evidence/2026-12-19-antigravity-teamwork/track-a-open-query-live/open-query-live-parity-receipt.json` | `6975e218824203ddc7a86b3414922737b99a9ff51b75c2019e64879fc005618c` | **PASS** — `5` non-C12 queries (including Turkish multilingual), `100%` bit-for-bit MCP↔Desktop parity (`overall_max_abs_score_diff: 0.0`), `LOCAL_POLICY_OPEN_QUERY_SESSION`, cross-transport canonical ledger (`queries_consumed: 5->10`, `model_loads_consumed: 1->2`), `0` surviving workers, `vectors.f32` (`bf5300f3...`) & `8/8` C11 sources untouched |
| **Track B — Live D24 Real-Media Desktop Acceptance** | `/Users/yusuf/VIP-Workspace/evidence/2026-12-19-antigravity-teamwork/tw4-d24-completion-run/d24-real-media-acceptance-receipt.json` | `aab3c354fc7a7c30fdb7697b9bdb5bc16fd57b93c1aad996580ae02fb3858227` | **PASS** — D24 Checks 1–4 PASS on freshly built `VIPDesktop.app` (`533d8eca...`), `14` visually verified screenshots + AX dumps, `16/16` real-media previews `<= 40 KiB` (max `40,721` bytes), save/reopen across restart, non-destructive missing-source detach & live reattachment, `0` surviving workers, `vectors.f32` & `8/8` C11 sources untouched |

### 4.2 Reused Immutable Operational Evidence (Verified Unchanged)

| Area | Receipt Artifact (under `/Users/yusuf/VIP-Workspace/evidence/`) | Verified SHA-256 |
|---|---|---|
| **TW2 / B12 Physical MPS Qualification** | `.../B12/attempts/b12-rul363-operational-06/evidence/b12-execution-result.json` | `8cbce3acdb855efa72651e41ee359f9af73fa609d2740280c6f2f4165116a869` |
| **TW2 / B12 Outer Observer** | `.../B12/attempts/b12-rul363-operational-06/evidence/outer-observer-result.json` | `2ff30f0130219599d3ed7ae5e0258e6ed66e30eedf4f82a7a50ba84c1af61990` |
| **TW3 Operational Trust (Pre-RUL-377)** | `.../tw3-trust-verification/operational-trust-live-verification-receipt.json` | `090f6703c2537bac67a2003946c1abe0ccdf6f70946243c768f7faa0a4b8f618` |
| **TW3 Operational Trust (Post-RUL-377)** | `.../tw3-trust-verification/operational-trust-live-verification-rul377-receipt.json` | `def0a7f9d4689f7f14c5538b02101c535442f9af4e6ddd5d241248f73cc35386` |
| **TW3 A22 Stage 1 Frozen Decode** | `.../tw3-a22-stage1-decode-attempt2/stage1-frozen-workload-receipt.json` | `10b7d9d42f03bce8258204588295f13942512041218fa5411a7229a60ededc5c` |
| **TW3 A22 Build** | `.../tw3-a22-build/attempt-02/a22-build-receipt.json` | `8163315d8c23b71db5734e9864a7e67cd679c9c64285f9dc1c6edb43c75d321d` |
| **TW3 A22 Independent Inspection** | `.../tw3-a22-build/attempt-02/a22-independent-inspection-receipt.json` | `d02da6923882a531aada26c09c87b2a60fca5ac493209558926038c6a4149c03` |
| **TW3 A22 Attestation** | `.../tw3-a22-build/attempt-02/local-policy-output-attestation.json` | `8696d0211b0400cad08b4365139dc3fe9627d80036b1676896e96d2a11e4df19` |
| **TW3 A22 Canonical Admission** | `.../tw3-a22-build/attempt-02-canonical/canonical-derivation-receipt.json` | `2b886271b1e62847ee4d916426a3ac421f1c0b141ea541f0199b09fd34acc9f1` |
| **TW3 B23 Fixed-Query Retrieval** | `.../tw3-b23-retrieval/b23-retrieval-receipt.json` | `5e61e27342fafb29be5cf3aee201a7a6a94639959e7c5bdc0f6ca4ecd4091278` |
| **TW4 E21 Env Manifest** | `.../e21-env/vip-eg2-v2-mcp-py313.manifest.json` | `fce1fe2ed235c02d30222df02bda0f954e6b309a1ffd44d092d6fa87d2cf6ff0` |
| **TW4 E21 Stdio MCP Receipt** | `.../tw4-e21-mcp-run/e21-mcp-receipt.json` | `3419ef607223137989e6d6be790358213b821f2f2ad5d38a908e27027ff8f5ba` |
| **TW4 D24 Baseline Desktop Receipt** | `.../tw4-d24-gui-run/d24-desktop-receipt.json` | `b112e1b006b17a88da692e510168c424930b9f4709775f66936a83cf16c0f362` |

*(TW5 F21 recovery fix `6eaa90299` / merged `d2bf50776` and F22 measured metrics from A22/B23/E21/D24 receipts remain valid and reused.)*

---

## 5. Consolidated Independent Review (Gate 2) Disposition

- **Reviewed Commit:** `5294050dc8d4c2566a8a6eb537dd0c86114d1e98` (`tree 823650598f4b9f7193cd984ce373808b18fad71d`)
- **Cold-Start Code Reviewer:** **PASS**
- **Empirical Challenger:** **PASS**
- **Overall Gate 2 Verdict:** **PASS** (after post-review hardening of canonical ledger anchoring, MPS lock release on expiry/refusal/crash, and zero wasted model-load on exhausted budget, all verified by Gate 1 regression tests).

---

## 6. Honest Remaining Boundaries

| Boundary | Status | Detail |
|---|---|---|
| **TW5 C22–C24 Human Utility** | `BLOCKED_HUMAN_EVIDENCE` / `SECOND_JUDGE_AUTHORIZATION` | Preserved unexecuted; `0` C12 query/holdout leakage across Track A & Track B live runs |
| **400h Archive Scale** | `NOT_OBSERVED` | All real-media runs are bounded to the 8-video C11 pilot corpus (`generation 7bfcfae2...`) |
| **Canonical `main`** | **Untouched** (`4dda87bdc4e90d2b30cfb23280e91827d7b2ae50`) | No merge or push to canonical `main` performed |
| **F24 Owner Acceptance** | **Reserved** | Held for final Owner review and authorization |
