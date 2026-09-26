# LANE_F_SEMANTIC_MULTISOURCE

**LANE_ID**: LANE_F — Semantic / Multi-source
**SUBJECT_SHA**: `458960a855800ff915a7ab26f7f511f6dcfbf557` (verified with `git rev-parse HEAD`; branch
`execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer`; worktree
`/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o`)
**MODE**: REVIEW-ONLY. No product/test/script/schema/config/doc mutation. No commit, no push, no ref update,
no reset/clean/force. No dependency installation. No provider/model/cloud call, no embedding download, no
vector-service network use, no protected/archive media. All inputs synthetic/generated local bytes.
**FRESH-CONTEXT DECLARATION**: I did not author Roots I–N and did not consume the Root-N chat transcript. Every
claim below is reproduced from the frozen candidate at the subject SHA or from the named immutable blobs.

---

## REFS/BLOBS VERIFIED

Independent identity/precondition proof (all commands run in the subject worktree):

| Item | Expected | Observed | Status |
|---|---|---|---|
| `git rev-parse HEAD` | `458960a8…f557` | `458960a855800ff915a7ab26f7f511f6dcfbf557` | MATCH |
| canonical main | `72c71b74…c986` | `72c71b7474968fa2dc88ecf9145489226a4cc986` | MATCH |
| candidate ancestor of `4227eb04…` | YES | `git merge-base --is-ancestor` → YES | MATCH |
| `4227eb04…` ancestor of `d9533a4f…` | YES | YES | MATCH |
| candidate tree unchanged by evidence-only descendants | `src`/`experiments`/`tests` unchanged | `git diff --stat 458960a8… 4227eb04… -- src experiments tests` → EMPTY; same for `…d9533a4f…` → EMPTY | MATCH |
| launcher blob | `ceae63b3…` at `docs/handoffs/.../ROOT_O_COLD_FINAL_SOFTWARE_CLOSURE_LAUNCHER.md` | read | MATCH |
| master design blob | `bd82a8a878ff28771ff57f98ad617655869c1df7` at `2527dfb9…:docs/superpowers/specs/2026-09-25-software-architecture-torrent-completion-design.md` | `git rev-parse` → `bd82a8a8…` | MATCH |
| Root-N handoff | `e10effb716adb5b461cfccb492460fb7cc9ecdae` | `d9533a4f…:.orchestration/…/goals/root-n/handoff.json` → `e10effb7…` | MATCH |
| Root-N VERIFICATION_LEDGER | `9523a8c18c0230072f032b951d0f4da01c2bc9fe` | `d9533a4f…:.orchestration/…/goals/root-n/VERIFICATION_LEDGER.json` → `9523a8c1…` | MATCH |
| Root-N PROBLEMS | `65c70ff2f0442359561d2eb38002b0fc56450739` | `65c70ff2…` | MATCH |
| Root-N REPAIR_EVIDENCE | `ec2e1b4d194654b7b06342a4b68c115f056cdc39` | `ec2e1b4d…` | MATCH |
| Root-N CONTEXT.md | `c7010b6c53ede953eae027625d89319e908bbb84` | `c7010b6c…` | MATCH |

Only difference between the candidate tree and the evidence-only descendants is
`.orchestration/…/goals/root-n/{MERGE_CHECKPOINTS,VERIFICATION_LEDGER,handoff}.json` — no product subtree moved.

---

## COMMANDS

```bash
# identity / ancestry / blob-at-path
git rev-parse HEAD
git merge-base --is-ancestor 458960a855800ff915a7ab26f7f511f6dcfbf557 4227eb0434f022040b68f2dbb1b3a7bc145c5a58
git diff --stat 458960a855800ff915a7ab26f7f511f6dcfbf557 d9533a4f1998717984f5cb1e46e6259da54ec2ef -- src experiments tests
git rev-parse 2527dfb91b80ddd3138ecff14f3bf375c84380b8:docs/superpowers/specs/2026-09-25-software-architecture-torrent-completion-design.md
git rev-parse d9533a4f1998717984f5cb1e46e6259da54ec2ef:.orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json

# K public-interface digest (Python 3.14.7) — 3 consecutive runs
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
  .orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py

# DEF-8 / multisource / index / retrieval / coordinator targeted tests
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib \
  tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py \
  tests/vip_fvs/unit/test_source_adapter.py \
  tests/vip_fvs/adversarial/test_k_multisource_falsify.py \
  tests/vip_fvs/unit/test_retrieval_adapter.py \
  tests/vip_fvs/unit/test_coordinator.py -q -p no:cacheprovider

# persistent semantic/index lifecycle (sanctioned exclusion test_embedding.py NOT run)
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib \
  experiments/persistent_local_index/tests/test_source_lifecycle.py \
  experiments/persistent_local_index/tests/test_storage.py \
  experiments/persistent_local_index/tests/test_model_space.py \
  experiments/persistent_local_index/tests/test_search.py \
  experiments/persistent_local_index/tests/test_search_materialization.py \
  experiments/persistent_local_index/tests/test_indexer.py \
  experiments/persistent_local_index/tests/test_media_pts.py -q -p no:cacheprovider

# full Lane-F-relevant VIP-FVS suite (xfail identities, not just the count)
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib \
  tests/vip_fvs -q -p no:cacheprovider -rx

# Gate-0 sanctioned environment (Python 3.11.9)
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest \
  --import-mode=importlib tests/gate3/test_receipt_authoritative_subject_binding.py tests/gate0 \
  -q -p no:cacheprovider

# turn the three pinned strict-xfails into visible failures
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib \
  tests/vip_fvs/adversarial/test_k_multisource_falsify.py -q -p no:cacheprovider --runxfail

# independent lane probes (written to /tmp, outside the repository)
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/lane_f_probe.py
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/lane_f_probe2.py
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/lane_f_cwd_probe.py
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python /tmp/lane_f_live_probe.py
```

Observed results:

```
K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18
MISSING_SYMBOLS=none
EXIT=0
(identical on runs 1, 2 and 3)
```

```
tests/vip_fvs (full):            726 passed, 11 xfailed in 24.10s
targeted DEF8/multisource batch: 70 passed, 3 xfailed in 0.61s
persistent_local_index batch:    307 passed, 10 skipped in 16.78s
Gate-0 env (gate3 named + gate0): 842 passed in 14.71s
```

---

## STATIC EVIDENCE

### S1 — K public-interface digest reproduced exactly (Python 3.14.7)

Exact command and observed value are above. The digest is derived from
`.orchestration/…/goals/root-k/interface_digest.py` and is **reproduced, not trusted**:
`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`, `MISSING_SYMBOLS=none`, stable over three
consecutive runs. The stored `interface_digest.json` records `"python": "3.14"`, consistent with this recompute.

Two coverage properties of that instrument (see F-005):
* the digested `vip_fvs.source_adapter` surface is `['SourceBinding', 'inventory_source', 'order_source_bindings',
  'recheck_source_policy', 'source_binding_order_key']` — **`bind_prepared_real_source` is absent**
  (`interface_digest.py:56-59`; `grep -n bind_prepared_real_source interface_digest.py` → no match, exit 1);
* `K_WIRE_SCHEMAS` (`interface_digest.py:68-73`) is a literal tuple, so
  `hit.semantic_timestamp_status = CANDIDATE_ONLY` and `source_revision_id` are *asserted by the tool*, not read
  from the modules;
* `payload["python"]` participates in the canonical bytes (`interface_digest.py:159-169`), so the digest is
  Python-minor-version-sensitive and "preservation" is only meaningful under Python 3.14.

### S2 — DEF-8 seam signature matches the approved Root-N API exactly

```
seam signature: (prepared: "'RealSourcePreparationResult'", *, inventory: 'InventoryPayload',
                 policy: 'PolicyDecision', inventory_envelope: 'ArtifactEnvelope | None' = None) -> 'SourceBinding'
```
`dataclasses.fields(SourceBinding)` = `('revision_ref', 'source_path', 'source_sha256', 'inventory',
'policy_decision_ref', 'custody_state', 'inventory_envelope')` — identical to the Root-K surface, which *is*
inside the unchanged digest (so no `SourceBinding` field/method change is possible without breaking the digest).

### S3 — DEF-8 fabricates nothing (independent attack matrix, not the repo's own tests)

All attacks were built by me in `/tmp/lane_f_probe2.py` from generated bytes only:

| Attack | Refusal observed |
|---|---|
| Root-G authorization dict offered as Gate-0 policy | `SOURCE_BINDING_POLICY_INVALID: … a Root-G authorization object is not policy` (`source_adapter.py:457`) |
| duck-typed pseudo `PolicyDecision` with identical fields | `SOURCE_BINDING_POLICY_INVALID` (isinstance gate) |
| 64-hex content digest normalized into a revision id, via a **canonically re-sealed** forged bundle (the seal is canonical-bytes, so it is passable) | `SOURCE_BINDING_REVISION_INVALID: revision must stay a logical identifier and is never normalized from or into a content digest` (`source_adapter.py:393-395`) |
| revision id absent from `policy.revision_scope` | `SOURCE_BINDING_POLICY_INVALID` (`source_adapter.py:466-467`) |
| policy/inventory pairing mismatch | `SOURCE_BINDING_POLICY_REF_MISMATCH` (`source_adapter.py:464-465`) |
| revoked policy | `SOURCE_POLICY_NOT_EFFECTIVE_ALLOW:policy is revoked` — refused **at bind**, because the seam ends in `order_source_bindings((binding,))[0]` → `recheck_source_policy` |
| expired policy | `SOURCE_POLICY_NOT_EFFECTIVE_ALLOW:policy is expired` (same route) |
| envelope not binding the inventory | `SOURCE_BINDING_ENVELOPE_INVALID` |
| self-consistent tampered inventory record (record digest **and** inventory digest recomputed) | `SOURCE_BINDING_INVENTORY_RECORD_MISMATCH` |
| live source bytes swapped after preparation | `SOURCE_BINDING_SOURCE_SHA_MISMATCH` |
| fabricated `revision_ref.content_id` | `SOURCE_BINDING_CONTENT_ID_MISMATCH` |
| custody not `PRESERVED` | `SOURCE_BINDING_CUSTODY_NOT_PRESERVED` |

Inventory minting is structurally impossible in the seam: `grep` of the seam body finds **no** `inventory_source(`
call, and `_recompute_inventory_digest` (`source_adapter.py:342-347`) is byte-for-byte the same construction as
Gate-0's own `inventory.py:109` (`digest_bytes(canonical_bytes({"source_records", "discovery_records",
"policy_decision_id"}))`), so a tampered inventory cannot re-certify itself.

### S4 — Gate-0 authority recheck retained at use time, and genuinely live

* `recheck_source_policy` is called on the batch (`source_adapter.py:152`) **and** immediately before each source
  is consumed (`coordinator.py:213-215`), and again implicitly by any `order_source_bindings` consumer
  (`src/gate2/rootc_observe.py:556-571`).
* The recheck is **not** a cached boolean: `recheck_source_policy` reads `datetime.now(timezone.utc)`
  (`source_adapter.py:103`) and `require_allow` compares it against `decision.expires_at` (`gate0/policy.py:143`)
  and refuses any non-null `revocation_ref` (`gate0/policy.py:141-142`). Reproduced:

```
[ALLOWED]       live_recheck.use1_before_expiry: first use allowed
[True]          live_recheck.effective_at_use_field: the cached boolean stays True; only the clock can change the verdict
[REFUSED_LIVE]  live_recheck.use2_after_expiry: ValueError: SOURCE_POLICY_NOT_EFFECTIVE_ALLOW:policy is expired
[True]          live_recheck.cached_flag_unchanged_after_refusal: field still True while the live verdict is DENY
```

### S5 — Multi-source ordering is deterministic, total and injective

`source_binding_order_key` is `(revision_id.encode("utf-8"), str(source_path).encode("utf-8"))`
(`source_adapter.py:71-73`); `order_source_bindings` sorts, then rejects `DUPLICATE_SOURCE_REVISION`,
`DUPLICATE_SOURCE_LOCATION`, `AMBIGUOUS_DUPLICATE_CONTENT` (`source_adapter.py:124-149`), so an accepted set has
pairwise-distinct keys and therefore no ties. Reproduced over 8 sources × 200 random shuffles → identical order;
4 non-ASCII revision ids reorder-invariant (`['rev-a','rev-z','rev-é','rev-中']`).

### S6 — Semantic score/timestamp non-authority holds structurally

* `search.pts_instant` returns an exact `Fraction`, never `pts/fps` (`search.py:89-96`); `_sort_key` uses
  `-score`, the digest, the exact rational instant, then `row_id` (`search.py:99-106`).
* The sealed ReviewBundle **requires** `candidate.evidence_class == "MATCHED"` **and**
  `candidate.binding_eligible is False` and `presentation.display_only is True`
  (`review_bundle.py:179-184`); `candidate.semantic_interval.time_domain` must be exactly `"semantic_seconds"`
  while `refinement.source_pts_interval.time_domain` must be `"source_pts"` with **integer** ticks
  (`review_bundle.py:61-75`). A semantic window therefore cannot be expressed in the source-PTS domain or
  promoted to binding/measured evidence.
* `MultiSourceHit.semantic_timestamp_status="CANDIDATE_ONLY"` (`coordinator.py:327`) and
  `MultiSourceResult.to_dict()["semantic_timestamps"]="CANDIDATE_ONLY"` (`coordinator.py:119`).

### S7 — Lifecycle state is persisted and re-read, not in-memory

`generation_state` is the SQLite authority (`storage.py:59-71`); it is written by `_ensure_generation_state`
(`storage.py:432-459`), read back by `_read_persisted_identity` (`storage.py:357-407`, `mode=ro`),
`read_committed_counts` (`storage.py:598-606`) and re-validated on the query path
(`search.py:526-539`). `manifest.json` is explicitly the "replaceable human-inspectable mirror"
(`storage.py:345-346`). A pre-migration shape is detected by `PRAGMA table_info` before any use
(`storage.py:475-487`, `coordinator.py:161-166`, `search.py:354/383-388`).

### S8 — Root-N's own reported test count is reproducible

Root-N `VERIFICATION_LEDGER.json:skips_xfails_reconciliation` claims `tests/vip_fvs`: "11 xfailed … 0 xpassed".
My independent run returns exactly `726 passed, 11 xfailed`. The **count** is honest; the **identities** are not
enumerated in `PROBLEMS.json` or `handoff.json` (grep for `F2-D`, `AMBIGUOUS_PERSISTED`,
`SOURCE_UNREADABLE_AFTER_INDEX` in both → 0 matches), so several live multi-source/semantic defects are absorbed
into a bare "pre-existing accepted set".

---

## FINDINGS

### F-LANE-F-001 — CWD-dependent source identity: one logical `revision_id` binds two different byte streams
**SEVERITY**: MATERIAL_NONBLOCKING · **LOAD_BEARING = YES** (source-identity provenance; not an authority escalation)

`src/vip_fvs/cli.py:311`:
```python
source_path = Path(item.get("source_path", "")).expanduser().resolve(strict=True)
```
A **relative** `source_path` in a sources manifest is resolved against the process CWD rather than against the
manifest's own directory. Consequence, reproduced with synthetic FFmpeg colour sources:

```
declared/rel.mp4  sha256 = b6e153f26f15bc9fc1290c95085bb35a87b5cad737f698310db90188515d4ce8
elsewhere/rel.mp4 sha256 = c76054d5a33541b3bbaa01f601cd62cec0ae9c9ffed312c9a8d47ab3fa2ca849
manifest source_path = 'rel.mp4'; revision_id = 'rev-rel'

[CWD=elsewhere] exit=0  -> source_locations = [{path: …/elsewhere/rel.mp4, source_sha256: c76054d5…, source_revision_id: 'rev-rel'}]
[CWD=declared]  exit=0  -> source_locations = [{path: …/declared/rel.mp4,  source_sha256: b6e153f2…, source_revision_id: 'rev-rel'}]

same revision_id across CWDs: {'rev-rel'}
distinct content digests bound to that revision_id: 2
FALSIFIED: one logical revision_id binds two different source byte streams, selected solely by the process CWD.
```
From a CWD that does not contain the file the run fails with an untyped filesystem error rather than a stable
code: `{"all_checks_passed": false, "error": "[Errno 2] No such file or directory: '…/elsewhere/rel.mp4'"}`, exit 1.

Bounding (honest limits): within a **single** index root the second cross-CWD digest is refused —
`SOURCE_REVISION_ALREADY_BOUND_TO_OTHER_CONTENT` (`coordinator.py:192-202`), exit 1. The exposure therefore
requires distinct index roots, which is the documented operator model (one generation per index root,
`storage.py:176-207`). Root-N does not claim CWD-independent resolution in `non_claims`.

### F-LANE-F-002 — Legacy-schema resume is misclassified and the storage migration is unreachable
**SEVERITY**: MATERIAL_NONBLOCKING · **LOAD_BEARING = NO** (fail-closed preserved)

`coordinator.py:156-160` documents the intent: an absent `source_locations.source_revision_id` column "is read as
NULL, which the guards below then treat as 'no revision recorded'". The guard at `coordinator.py:177-182` does the
opposite — `row["source_revision_id"] != binding.revision_id` with a NULL column value is a mismatch, so the run
is refused with a source-identity error code:

```
E  AssertionError: Regex pattern did not match.
E   Regex: 'LEGACY|SCHEMA|MIGRAT'
E   Input: 'AMBIGUOUS_PERSISTED_SOURCE_BINDING'
tests/vip_fvs/adversarial/test_k_multisource_falsify.py:499
src/vip_fvs/coordinator.py:182: ValueError
```
Because this read-only preflight runs **before** any writable `connect_db`, the ALTER-TABLE migration at
`storage.py:478-479` can never be reached through `run_multi_source`; a pre-migration generation is permanently
non-resumable via the coordinator. The pinned xfail `reason` text is **stale** relative to this candidate: it
claims `sqlite3.OperationalError: no such column: source_revision_id`, which does not occur.

Answer to the mission question: an incompatible schema is **detected and refused**, not reused without detection —
the defect is the classification/diagnostic, not a silent open.

### F-LANE-F-003 — Persisted hit provenance is restamped with the resuming authorization
**SEVERITY**: MATERIAL_NONBLOCKING · **LOAD_BEARING = NO** (no authority escalation)

`coordinator.py:317-322` builds hits from the **current request binding**:
```python
inventory_digest=binding.inventory.inventory_digest,
policy_decision_ref=binding.policy_decision_ref,
```
On a `SKIPPED_UNCHANGED` resume the persisted rows were embedded under an earlier decision `P1`, but the emitted
hits carry the resuming decision `P2` and `P2`'s inventory digest:
```
E  AssertionError: assert {'policy_f2_a_reissued'} == {'policy_f2_a'}
tests/vip_fvs/adversarial/test_k_multisource_falsify.py:…
```
Source identity itself (`source_revision_id`, `content_id`, `source_sha256`, `source_path`) is **not** restamped
and remains correct. No escalation is possible, because the resuming policy must still pass the live use-time
recheck (ALLOW/DISCOVER + revision in scope). This is a provenance-record defect under AGENTS.md rule 10, not a
privilege defect.

### F-LANE-F-004 — One source disappearing mid-run discards sibling accounting
**SEVERITY**: MATERIAL_NONBLOCKING · **LOAD_BEARING = NO**

The post-index re-verification loop (`coordinator.py:265-271`) raises before any result is returned:
```
>  raise ValueError(f"SOURCE_UNREADABLE_AFTER_INDEX:{binding.source_path}") from exc
E  ValueError: SOURCE_UNREADABLE_AFTER_INDEX:…/b.mp4
src/vip_fvs/coordinator.py:269: ValueError
```
The documented per-source failure isolation (a failed source must not prevent other sources being accounted for)
is not honoured on this path: the already-computed sibling accounting is discarded instead of being returned with
`complete=False`.

### F-LANE-F-005 — The K public-interface digest does not cover the DEF-8 seam or its wire labels
**SEVERITY**: MATERIAL_NONBLOCKING · **LOAD_BEARING = NO** (evidence-instrument coverage, not runtime behaviour)

`interface_digest.py:56-59` omits `bind_prepared_real_source` from the `vip_fvs.source_adapter` surface, and the
stored `interface_digest.json` confirms the digested name set excludes it
(`bind_prepared_real_source present in digest surface: False`). Additionally `K_WIRE_SCHEMAS`
(`interface_digest.py:68-73`) is a literal tuple, so `CANDIDATE_ONLY` and `source_revision_id` are asserted by the
tool rather than extracted from the modules, and `payload["python"]` is inside the canonical bytes
(`interface_digest.py:159-169`), making the digest Python-minor-version-sensitive.

Consequence for the mission item "K public-interface digest preservation": the recomputed
`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18` **is** an exact match and **does** prove that
the Root-K surface (`SourceBinding` fields/methods, `inventory_source`, `order_source_bindings`,
`source_binding_order_key`, `recheck_source_policy`, `SCHEMA_SQL`, and the coordinator/retrieval/indexer symbols)
is unchanged — but it is **not** evidence that the Root-N DEF-8 seam signature or the `CANDIDATE_ONLY` labels are
unchanged. I verified those two separately by `inspect.signature` (S2) and by direct source read (S6).

---

## SEVERITY

| Finding | Severity |
|---|---|
| F-LANE-F-001 CWD-dependent source identity | MATERIAL_NONBLOCKING |
| F-LANE-F-002 legacy-schema resume misclassified / migration unreachable | MATERIAL_NONBLOCKING |
| F-LANE-F-003 persisted hit provenance restamped | MATERIAL_NONBLOCKING |
| F-LANE-F-004 sibling accounting discarded | MATERIAL_NONBLOCKING |
| F-LANE-F-005 K digest coverage gap for the DEF-8 seam | MATERIAL_NONBLOCKING |

No CRITICAL or GOAL_BLOCKING finding was substantiated. Escalation note for the parent: F-LANE-F-001 becomes
GOAL_BLOCKING **only if** CWD-independent source-identity pinning is an explicit completion criterion; no
authority boundary (Gate-0 policy, custody, K signature, temporal authority) is breached by any finding above.

## LOAD_BEARING = YES|NO

* F-LANE-F-001 → **YES** (source identity/revision→bytes resolution; downstream provenance)
* F-LANE-F-002 → **NO** (fail-closed refusal preserved; wrong code + unreachable migration)
* F-LANE-F-003 → **NO** (provenance record fidelity; no privilege change)
* F-LANE-F-004 → **NO** (accounting completeness; run still fails closed)
* F-LANE-F-005 → **NO** (verification-instrument coverage)

## AFFECTED_PATHS

* `src/vip_fvs/cli.py` (311) — F-001
* `src/vip_fvs/coordinator.py` (156-166 vs 177-182 → F-002; 265-271 → F-004; 317-322 → F-003)
* `src/vip_fvs/source_adapter.py` (71-73, 76-109, 112-179, 342-347, 350-543) — read/verified, not modified
* `experiments/persistent_local_index/{storage.py,indexer.py,search.py,model_space.py}` — read/verified
* `src/gate0/{policy.py,inventory.py,contracts/types.py}` — read/verified (authority behaviour asserted correct)
* `.orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py` (56-59, 68-73,
  159-169) — F-005 (report-only; not modified)
* `tests/vip_fvs/adversarial/test_k_cli_falsify.py` (750-775) — pre-existing strict-xfail pin of F-001
* `tests/vip_fvs/adversarial/test_k_multisource_falsify.py` (466-499, 648-680, 812-850) — pre-existing strict-xfail
  pins of F-002/F-003/F-004
* `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py` (30 tests) — DEF-8 coverage, all green

## REPRODUCTION

1. `cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o`
   and confirm `git rev-parse HEAD` = `458960a855800ff915a7ab26f7f511f6dcfbf557`.
2. K digest: run the `interface_digest.py` command from COMMANDS → expect
   `K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18` /
   `MISSING_SYMBOLS=none`.
3. F-002/F-003/F-004: run the `--runxfail` command → expect `3 failed, 21 passed`, with the exact assertions
   quoted in the findings at `coordinator.py:182`, `coordinator.py:321-322`, `coordinator.py:269`.
4. F-001: write the probe at `/tmp/lane_f_cwd_probe.py` (content reproduced in STATIC EVIDENCE / FINDINGS) and run
   it with `PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:.` → expect two exit-0 runs and
   `distinct content digests bound to that revision_id: 2`. Requires `ffmpeg`/`ffprobe` on PATH; synthetic colour
   clips only.
5. Positive controls: the DEF-8 attack matrix (`/tmp/lane_f_probe2.py`) and the live-recheck/ordering probe
   (`/tmp/lane_f_live_probe.py`) as quoted in S3/S4/S5.

## REJECTED_FALSE_POSITIVES

* **"DEF-8 can be fooled by a forged ReviewBundle."** Rejected. The bundle seal is canonical-bytes only
  (`review_bundle.py:342-345`), so I *did* produce a loadable forged bundle — and the seam still refused it with
  `SOURCE_BINDING_REVISION_INVALID`. Fabricating a loadable bundle also requires passing `_validate_payload`'s
  cross-identity rule (`review_bundle.py:184-187`, refinement revision must equal source revision).
* **"`recheck_source_policy` is a tautology over a cached boolean."** Rejected by measurement (S4): the cached
  `effective_at_use` stays `True` while the live verdict flips to deny after expiry.
* **"Multi-source ordering has ties / is order-sensitive."** Rejected (S5): keys are injective on accepted sets;
  200 shuffles and non-ASCII inputs are order-stable. Duplicate revision/location/content are refused, not merged.
* **"The index is reused across incompatible schema versions without detection."** Rejected: schema/space is
  checked on the writer path (`storage.py:230-263`, `_ensure_generation_state`), the reader path
  (`search.py:516-539`) and the coordinator preflight (`coordinator.py:161-166`). F-002 is a *misclassification*
  of a detected legacy shape, not silent reuse.
* **"Lifecycle state is in-memory only."** Rejected (S7).
* **"A semantic score or model timestamp becomes temporal/evidentiary authority."** Rejected (S6).
* **"`_recompute_inventory_digest` is a weaker reimplementation that lets a tampered inventory self-certify."**
  Rejected: identical construction to `gate0/inventory.py:109`; the self-consistent-tamper attack was refused with
  `SOURCE_BINDING_INVENTORY_RECORD_MISMATCH`.
* **"The three strict-xfail tests are green / the pinned defects are stale test text."** Rejected: all three fail
  product-side under `--runxfail`. Only their `reason` *prose* is stale (F-002 cites an `sqlite3.OperationalError`
  that no longer occurs; the CLI pin cites `cli.py:302` where the live site is `cli.py:311`).

## DEFERRED_ITEMS

* `tests/vip_fvs/adversarial/test_k_semantic_lifecycle_falsify.py::test_unmigrated_legacy_query_fails_with_a_named_module_error`
  still xfails, but for the opposite reason to its text: the legacy query now **succeeds** and honestly reports
  `source_revision_id is None` (`DID NOT RAISE <class 'ValueError'>`, test line 696). This looks like a stale pin
  of desired-behaviour rather than a live defect; independently confirming that requires the test-efficacy lane.
* `test_empty_string_query_text_is_refused` (same file, line 908): an empty query text is embedded and searched
  instead of refused. Self-labelled INFO; no authority boundary in this lane is affected.
* No use-time policy recheck is performed immediately before the single `search_index` call
  (`coordinator.py:278-289`). I could not demonstrate harm: the search step consumes persisted derived vectors,
  not source media, so the DISCOVER/`source_manifest` recheck arguably does not apply. Recorded, not asserted.
* `generation_state.schema_version` is written but never re-verified on read or resume
  (`storage.py:432-459`, `search.py:526-539`, `coordinator.py:161-166` compare only `generation_id`/`space_id`).
  Not exploitable at v1 because `generation_id_for` hashes `schema_version` (`model_space.py:383-394`) and the
  manifest pins `schema_version` (`model_space.py:536`), so a mismatch also changes the generation id. Deferred as
  latent hardening debt, not a demonstrated defect.
* `_source_path_projection`'s legacy fallback (`search.py:345-361`, `ORDER BY path LIMIT 1`) can pair a reported
  `source_path` with a revision that belongs to a different location of the same digest when
  `samples.source_location_path` is NULL and `COUNT(DISTINCT source_revision_id) = 1` over mixed NULL/non-NULL
  rows (`_revision_projection`, `search.py:396-403`). Reachable only for pre-column rows; I did not build a
  reproduction, so this stays a reasoned deferral, not a finding.

## LANE_DISPOSITION

**COMPLETE — falsification attempted; 5 findings, all MATERIAL_NONBLOCKING, none CRITICAL/GOAL_BLOCKING.**

The Lane-F target claims largely **survive** independent attack: the K public-interface digest is exactly
reproduced (`ddcf7ce4…4e18`), the DEF-8 cross-binding seam fabricates no policy, mints no inventory, normalizes no
revision and turns no content digest into a revision (12/12 independent attacks refused, including a canonically
re-sealed forged bundle), the Gate-0 authority recheck is retained *and live* at the moment of use, multi-source
ordering is deterministic/total/injective under reordering, duplication and non-ASCII inputs, and semantic
score/timestamp non-authority is enforced structurally by the sealed ReviewBundle and by exact-rational PTS
handling. Lifecycle state is genuinely persisted to SQLite `generation_state` and re-read.

Four genuinely falsified behaviours remain, all already pinned by strict `xfail` in the frozen candidate's own
adversarial suite and all absorbed into Root-N's bare "11 xfailed (pre-existing accepted set)" without being
enumerated in `PROBLEMS.json`/`handoff.json` — most consequentially that a manifest-relative `source_path` makes
one logical `revision_id` denote two different byte streams depending only on the process CWD. Plus one
verification-instrument coverage gap: the digest that is cited as proving K public-interface preservation does not
cover the Root-N DEF-8 seam at all.

No repair was performed (review-only authority). No file outside
`.orchestration/software-architecture-completion-20260925-v1/goals/root-o/LANE_F_SEMANTIC_MULTISOURCE.md` was
created or modified inside the repository; all probes live in `/tmp`.

**REMEDIATION PROPOSAL (for the integrator; NOT executed here)**:
1. F-001 — resolve a manifest-relative `source_path` against `Path(args.sources).parent` before
   `.resolve(strict=True)` in `src/vip_fvs/cli.py:311`, and refuse an unresolvable/absolute-outside value with a
   stable code instead of a bare `FileNotFoundError`.
2. F-002 — classify the missing `source_locations.source_revision_id` column as an explicit legacy/schema refusal
   (or perform the sanctioned read-only-tolerant resume) instead of `AMBIGUOUS_PERSISTED_SOURCE_BINDING`.
3. F-003 — attribute `MultiSourceHit.policy_decision_ref`/`inventory_digest` from the persisted producing row
   (or refuse a re-issued decision for an already-persisted digest), rather than from the resuming binding.
4. F-004 — record the post-index re-verification failure as a per-source `FAILED` disposition and return the
   partial `MultiSourceResult` with `complete=False`.
5. F-005 — add `bind_prepared_real_source` (and, if they are contractual, extract the `CANDIDATE_ONLY` /
   `source_revision_id` wire labels from the modules) to `K_INTERFACE_SURFACE`, and re-issue the digest as a
   *new* digest rather than claiming preservation of `ddcf7ce4…`.
