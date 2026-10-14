# VIP V2 Successor Code Coordinator Ledger

**Goal:** `vipv2-successor-code-coordinator-20261014-01`
**Authority:** owner-authorized local-first/synthetic engineering continuation; no operational READY, protected media, provider activity, push, or canonical-main changes.
**Integration owner:** this coordinator, exclusively, on `codex/vipv2-control-plane-integration-20261014`.

## Handover and synchronization

- Existing Portfolio: `vip-v2-execution-portfolio-20261009-v1`. Existing historical H0: `2026-10-11-vip-v2-product-execution-portfolio-root`. Neither was recreated.
- Previous Code Coordinator thread `01a132db-804e-7e32-b430-8c2756c7c425` is idle. Its read-only knowledge-transfer reply is turn `01a139a8-fa9f-73a1-9d8e-ebaffb8117a2`. It verified historical A05/B05 overlap and explicitly marked exact old creation arguments `NOT_OBSERVED`.
- Current project ID verified from Codex project/thread inventory: `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`.
- Canonical `main` and `origin/main`: `49da45ed22eaa9e033b28a1882f3bf111a4576e0` (tree `b81f7cc71188fa8979eca5dd6c3aa651f38ae710`), equal after fetch.
- Controlled execution branch began this checkpoint at `c69c7eb40f1d8ab2cd9aa06293788a0365785530` / tree `85c332425c6f0fe13bcb0b2535463cc47f5e14e5`; it now includes the F01 integration below. Remote durability remains local-only.
- The shared checkout `/Users/yusuf/Repos/video-intelligence-pipeline` contains pre-existing tracked and untracked changes; it was not cleaned, staged, or edited by this checkpoint.

## Native orchestration method and evidence

- Use `mcp__codex_app__create_thread` with `target: {type:"project", projectId:"1c15c3b9-5df2-46fb-9d3b-285b8c2189ee", environment:{type:"worktree", startingState:{type:"branch", branchName}}}`, self-contained prompt, `model:"gpt-6-luna"`, `thinking:"medium"`. Resolve any returned `clientThreadId` using `list_threads`; only native IDs go to later thread tools.
- Preflight in a fresh isolated worktree before writes. Verify project, CWD, Git dir/common dir, clean state, HEAD/tree/base ancestry and branch ownership. The app repeatedly supplied detached worktrees. Check branch uniqueness, then bind a unique branch only inside the verified worktree; recheck the exact base and cleanliness before sending a separate write/review admission.
- Create independent roots before waiting. Monitor with `wait_threads`; independently read final handoffs with `read_thread`; verify commits and paths from Git. On a branch/worktree mismatch, stop, report the mismatch, and bind a unique branch only after coordinator verification.
- Four read-only recovery roots A/B/C/D were started before waiting. Their first turns ran from `1791969840`/`1791969841` through completion at `1791969896`, `1791969892`, `1791969872`, and `1791969906`. Peak observed native-root concurrency was **4**, with all four active together from `1791969841` to `1791969872` (31 seconds). These were read-only audits, not parallel BUILD execution. No H4 subagents were created. The earlier reusable dispatch details are in `native-parallel-orchestration-handoff-20261014.md`.
- In this checkpoint, F01 BUILD and exact VERIFY were sequential because the review depended on the finished candidate and other audited lanes had no write-ready work. Do not count these as parallel execution or manufacture another task to fill capacity.

## Recovered stream dispositions

- **A03/A04:** candidate `ba8ef8848e8293b0ccdb9d48a75e465704f32afa` / tree `72bf62f2c78207189d183117b65f40b5e0d1a6d0`, review `18a25e3ee8411343a129ed114496d1c3a06792c6` (`PASS_WITH_LIMITS`). Historical materialization is not current Atlas acceptance; A03 remains `PARKED` on `H3-A03-LAUNCH-LINEAGE-001`; A04 remains dependent.
- **A05:** preserved dirty worktree `/Users/yusuf/.codex/worktrees/90ce/video-intelligence-pipeline`, branch `execution/h3-a05-successor-v1.1.2-20261014`, base `ba8ef8848e8293b0ccdb9d48a75e465704f32afa`, two uncommitted verifier/test files. It remains paused and untouched. Source-origin, receipt-bound verifier profile, fresh lease and safe owner handoff are not established.
- **B05/C05:** B05 candidate `0e3f1763ed6973bfb867934635f56dec6b555342` / tree `6729bd306256ee77f5fd739fc7d1594f9aa16716`, review `ab10252198eaa3659cd9d63c266df4245edb18e0` (`ACCEPT_WITH_LIMITS`; 8 reviewer rerun tests reported). Required exact core ancestry remains absent; B05 is `PARKED`, `H3-B05-DEP-001` open; C05 remains `PLANNED` behind B05. No adoption.
- **E02/E03:** bounded race repair was already integrated on this execution branch by `8565eb5c1408325b7ea3495167e5a3449c0f8164`; its earlier exact candidate/review evidence and limitations remain in the historical Goal ledger. E02 Atlas state is still dirty by contract delta and E03 pinned source fingerprint is stale. The separately reviewed v1.2.3 authority-evidence successor remains design-only (`ACCEPT_WITH_LIMITS`); no real provider/auth implementation or activation is authorized.
- **F01/F02/F03:** F02 candidate remains `4c182bdf1fa0b1addb9961dc4fea6e905a4de633` / tree `018bdfaab51cb5c27b6cdba9f00d9342027af61e`, with synthetic-only limits. The previous F01 candidate review finding is repaired and reviewed below. F03 remains `DIRTY_BY_CONTRACT_DELTA`, `H3-F03-CORE-INPUT-001` open; source inputs/preregistration are stale and the prior HEAVY_CPU lease is expired. No measurement or F03 dispatch occurred.
- At the beginning of this checkpoint, the Atlas had 57 nodes, with no H3 READY node; H0 was `BUILDING`. Exact states and Problems are in the four fresh read-only stream handoffs. The Atlas was not edited here; F01 still points to its historical `cf8567c...` generation and its reconciliation/adoption remains pending.

## F01 exact repair and controlled integration

- The exact reviewed starting candidate was `952871740fb25ac4fb815394672c9ba71d8856d8` / tree `10286843d4572ec14a20e0c102bf68bd70b6793f`, based on `cf8567cbbba321e79059b5e029e58c326dee9d01`.
- Independent review `679768025f5582779848ba7f3cbebceb889e62e9` found `F01-MI-01`: direct `Measurement` construction accepted blank `metric_id`, `unit`, or `derivation`. The first TDD repair commit `716db38720fca7ca32b465733a444fa618e1c74b` added those constructor checks and six rejection cases. A separate exact review `04b6198442b60834a844b4080495c3055fb1c556` identified `F01-MI-01-R1`: padded direct `metric_id` remained schema-invalid although the factories stripped it.
- Second TDD repair candidate: `c58217730e1b07b91969175e24e56419c465cfa0` / tree `3c27fa92f48d0da5c971282a8a6318202656b135`; base `716db38720fca7ca32b465733a444fa618e1c74b`. `__post_init__` now strips the ID on frozen-object initialization. Its test confirms both `Measurement.to_dict()` and `MeasurementSet.to_dict()` emit canonical `duration`. Worker-reported first RED: 1 failed; focused GREEN: 62 passed. No installs.
- Exact independent review commit `facd5ffbe8ec9f4a0d34b582d77cde10749136a7` records `PASS_WITH_SCOPE_LIMITATION`, bound to the candidate commit/tree and source/test/schema/receipt blobs. No reviewer tests were run. The stated limitation is that full metricId schema validation of internal characters and length remains outside this finding; factories share that limitation.
- The review evidence and candidate were merged into the single controlled non-main branch. Integration HEAD: `97bf936e302c62151e040a7cd090dcfc6468fec9`, tree `bbbd2703e4b00e08317c4f9afdf2ce5c71420832`. The Atlas was deliberately not advanced; F01 acceptance/adoption remains `PENDING_RECONCILIATION`.
- Fresh integrated focused verification: `PYTHONPATH=src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q tests/gate2/unit/test_measure.py tests/gate2/unit/test_preregistration.py tests/gate2/integration/test_preregistration_contract.py` — **62 passed**. `git diff --check` and JSON parsing for both repair receipts and both F01 review records passed.

## Current frontier and safe recovery

- `BUILD`: F01 constructor repair is implemented and integrated locally; no other audited stream is currently admitted for source writes.
- `VERIFY`: F01 exact review passed with scope limitation; Atlas adoption remains pending. E02 race repair is source-integrated but Atlas acceptance remains pending. A03/A04/B05 historical reviews do not establish Atlas adoption.
- `REPAIR`: F01 review findings are addressed in current integrated source. A03 lineage, A05 source authority/admission, B05 ancestry, E02/E03 contract reconciliation and F03 inputs remain blocked as described above.
- Re-read current Atlas, overlay/core fingerprints and exact Problems before any further task admission. Preserve the shared dirty checkout and A05 worktree. If a stream becomes READY, assign exclusive paths and a fresh branch/worktree, verify exact binding, then fill available native execution capacity in parallel. No push, protected media, provider use, operational READY, or main mutation has occurred.
